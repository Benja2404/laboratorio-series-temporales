"""Ejecución de modelos sobre una partición compartida de corte único."""

from dataclasses import dataclass, field, replace
from platform import machine, processor, system
from time import perf_counter
from types import MappingProxyType
from typing import Literal, cast

import pandas as pd

from laboratorio.evaluacion.configuracion import ConfiguracionExperimento, ModeloConfigurado
from laboratorio.evaluacion.metricas import (
    POLITICA_ACIERTO, TOLERANCIA_PREDETERMINADA_PCT, MetricasPronostico, calcular_metricas,
)
from laboratorio.evaluacion.optimizacion import ErrorAjusteOptuna, ajustar_ar_con_optuna
from laboratorio.evaluacion.seleccion_temporal import ErrorBusqueda, pliegues_internos, seleccionar_parametros
from laboratorio.fuentes.binance import calendario_btcusdt_t01
from laboratorio.fuentes.lectura import LecturaTabla
from laboratorio.fuentes.preparacion import ParticionTemporal, particionar_serie
from laboratorio.fuentes.validacion import validar_serie
from laboratorio.modelos.catalogo import CatalogoModelos, ModeloCatalogado
from laboratorio.modelos.contrato import AdaptadorEntrenable, AdaptadorEntrenableConHorizonte, AjusteValidado, EnsayoOptuna
from laboratorio.modelos.kronos import KronosMini
from laboratorio.modelos.referencia import AutorregresionLineal


@dataclass(frozen=True, slots=True)
class TiemposModelo:
    preparacion_segundos: float
    ajuste_segundos: float | None = None
    inferencia_segundos: float | None = None
    carga_pesos_segundos: float | None = None
    busqueda_segundos: float | None = None


@dataclass(frozen=True, slots=True)
class ResultadoModelo:
    modelo: ModeloConfigurado
    estado: Literal["success", "failed", "skipped"]
    tiempos: TiemposModelo
    pronostico: pd.Series | None = None
    metricas: MetricasPronostico | None = None
    motivo: str | None = None
    ajuste_validado: AjusteValidado | None = None
    diagnostico: dict = field(default_factory=dict)
    ensayos_fallidos: tuple[EnsayoOptuna, ...] = ()


@dataclass(frozen=True, slots=True)
class ResultadoExperimento:
    configuracion: ConfiguracionExperimento
    observado: pd.Series
    modelos: tuple[ResultadoModelo, ...]
    filas_entrenamiento: int
    preparacion_datos_segundos: float
    sistema_operativo: str
    arquitectura: str
    procesador: str
    dispositivo: Literal["CPU"] = "CPU"
    politica_acierto: str | None = POLITICA_ACIERTO
    tolerancia_inicial_pct: float = TOLERANCIA_PREDETERMINADA_PCT


def ejecutar_experimento(
    configuracion: ConfiguracionExperimento, lectura: LecturaTabla, catalogo: CatalogoModelos,
) -> ResultadoExperimento:
    """Evalúa una selección confirmada. Los adaptadores solo reciben historial y fechas futuras."""
    inicio = perf_counter()
    ids = [modelo.manifiesto.id for modelo in configuracion.modelos]
    if not ids or len(set(ids)) != len(ids):
        raise ValueError("Selecciona al menos un modelo y evita identificadores repetidos.")
    if configuracion.fuente not in {"archivo", "btcusdt_t01"}:
        raise ValueError("La fuente configurada no es compatible con el motor.")
    if not isinstance(configuracion.corte_utc, pd.Timestamp) or configuracion.corte_utc.tz is None:
        raise ValueError("Confirma un corte con fecha y zona horaria antes de ejecutar.")

    tabla = validar_lectura_experimento(configuracion, lectura)
    particion = particionar_configuracion(configuracion, tabla)
    return ejecutar_particion(configuracion, particion, catalogo, perf_counter() - inicio)


def validar_lectura_experimento(configuracion: ConfiguracionExperimento, lectura: LecturaTabla) -> pd.DataFrame:
    if (configuracion.sha256, configuracion.nombre, configuracion.formato, configuracion.opciones_lectura) != (
        lectura.sha256, lectura.nombre, lectura.formato, lectura.opciones,
    ):
        raise ValueError("Los datos o sus opciones cambiaron. Vuelve a preparar el experimento.")
    calendario = calendario_btcusdt_t01() if configuracion.fuente == "btcusdt_t01" else None
    validacion = validar_serie(
        lectura.tabla, columna_fecha=configuracion.columna_fecha, columna_objetivo=configuracion.columna_objetivo,
        formato_fecha=configuracion.formato_fecha, unidad_fecha=configuracion.unidad_fecha, calendario=calendario,
        usar_tramo_regular=configuracion.usar_tramo_regular,
    )
    if validacion.tabla is None:
        raise ValueError(" ".join(incidencia.mensaje for incidencia in validacion.incidencias))
    return validacion.tabla


def particionar_configuracion(configuracion: ConfiguracionExperimento, tabla: pd.DataFrame) -> ParticionTemporal:
    particion = particionar_serie(
        tabla, columna_fecha=configuracion.columna_fecha, columna_objetivo=configuracion.columna_objetivo,
        horizonte=configuracion.horizonte, corte=configuracion.corte_utc, columnas_contexto=configuracion.columnas_contexto,
    )
    filas = configuracion.filas_historial
    if filas is not None:
        if type(filas) is not int or filas < 1:
            raise ValueError("El tamaño de la ventana móvil debe ser un entero positivo.")
        particion = replace(particion, entrenamiento=particion.entrenamiento.iloc[-filas:].copy())
    return particion


def ejecutar_particion(
    configuracion: ConfiguracionExperimento, particion: ParticionTemporal,
    catalogo: CatalogoModelos, preparacion_datos: float, *, limite_global: float | None = None,
) -> ResultadoExperimento:
    disponibles = {entrada.manifiesto.id: entrada for entrada in catalogo.modelos}
    excluidos = dict(configuracion.exclusiones)
    resultados = []
    for modelo in configuracion.modelos:
        motivo = excluidos.get(modelo.manifiesto.id)
        if motivo is None and limite_global is not None and perf_counter() >= limite_global:
            motivo = "Presupuesto acumulado agotado antes de ejecutar el modelo."
        if motivo is not None:
            resultados.append(ResultadoModelo(modelo, "skipped", TiemposModelo(0), motivo=motivo))
        else:
            resultados.append(_ejecutar_modelo(modelo, disponibles.get(modelo.manifiesto.id), particion,
                                              configuracion.columna_objetivo, limite_global=limite_global))
    exclusiones = dict(configuracion.exclusiones)
    exclusiones.update((r.modelo.manifiesto.id, r.motivo) for r in resultados
                       if r.estado == "skipped" and r.motivo and r.motivo.startswith("Presupuesto acumulado"))
    configuracion_efectiva = replace(configuracion, modelos=tuple(r.modelo for r in resultados),
                                     exclusiones=tuple(exclusiones.items()))
    return ResultadoExperimento(
        configuracion=configuracion_efectiva, observado=particion.observado, modelos=tuple(resultados),
        filas_entrenamiento=len(particion.entrenamiento), preparacion_datos_segundos=preparacion_datos,
        sistema_operativo=system(), arquitectura=machine(), procesador=processor() or machine(),
    )


def _copiar_historial(tabla: pd.DataFrame) -> pd.DataFrame:
    copia = tabla.copy(deep=True)
    copia.index = tabla.index.copy(deep=True)
    return copia


def _ejecutar_modelo(
    modelo: ModeloConfigurado, entrada: ModeloCatalogado | None, particion: ParticionTemporal, objetivo: str,
    *, limite_global: float | None = None,
) -> ResultadoModelo:
    inicio = perf_counter()
    if entrada is None or entrada.manifiesto != modelo.manifiesto:
        motivo = "El manifiesto del modelo cambió o ya no está en el catálogo."
    elif entrada.adaptador is None or entrada.capacidades is None:
        motivo = entrada.motivo or "El adaptador no está disponible."
    else:
        motivo = None
    if motivo is not None:
        return ResultadoModelo(modelo, "skipped", TiemposModelo(perf_counter() - inicio), motivo=motivo)
    if modelo.busqueda_temporal is not None:
        return _ejecutar_con_busqueda(modelo, entrada, particion, objetivo, limite_global)

    ajuste = inferencia = preparacion = None
    ajuste_validado = None
    etapa = "Preparación"
    try:
        valores = dict(modelo.parametros)
        if len(valores) != len(modelo.parametros):
            raise ValueError("La configuración tiene parámetros repetidos.")
        parametros = MappingProxyType(entrada.manifiesto.validar_parametros(valores))
        modelo = replace(modelo, parametros=tuple(parametros.items()))
        adaptador = entrada.adaptador()
        ajustar_automatico = getattr(adaptador, "fit_automatico", None)
        entrenable = entrada.capacidades.fit_required
        if modelo.ajuste_automatico and (not entrenable or not callable(ajustar_automatico)):
            raise ValueError("El adaptador de este modelo no admite ajuste automático.")
        if modelo.optuna is not None and not isinstance(adaptador, AutorregresionLineal):
            raise ValueError("El ajuste con Optuna está disponible para la autorregresión lineal.")
        historial = particion.entrenamiento if entrada.capacidades.exogenous else particion.entrenamiento[[objetivo]]
        contexto = _copiar_historial(historial)
        entrenamiento = _copiar_historial(historial) if entrenable else None
        fechas = particion.fechas_futuras.copy(deep=True)
        preparacion = perf_counter() - inicio

        if entrenamiento is not None:
            etapa = "Ajuste"
            inicio_ajuste = perf_counter()
            try:
                if modelo.optuna is not None and isinstance(adaptador, AutorregresionLineal):
                    ajuste_validado = ajustar_ar_con_optuna(
                        adaptador, entrenamiento, objetivo=objetivo, horizonte=len(fechas), configuracion=modelo.optuna,
                    )
                    parametros = MappingProxyType(dict(ajuste_validado.parametros))
                elif modelo.ajuste_automatico:
                    ajuste_validado = ajustar_automatico(
                        entrenamiento, objetivo=objetivo, parametros=parametros, horizonte=len(fechas),
                    )
                    if not isinstance(ajuste_validado, AjusteValidado):
                        raise ValueError("El adaptador debe devolver la configuración elegida y su validación.")
                elif entrada.capacidades.requiere_horizonte_ajuste:
                    cast(AdaptadorEntrenableConHorizonte, adaptador).fit(
                        entrenamiento, objetivo=objetivo, parametros=parametros, horizonte=len(fechas),
                    )
                else:
                    cast(AdaptadorEntrenable, adaptador).fit(entrenamiento, objetivo=objetivo, parametros=parametros)
            finally:
                ajuste = perf_counter() - inicio_ajuste

        etapa = "Inferencia"
        inicio_inferencia = perf_counter()
        try:
            if modelo.columnas_asignadas:
                if not isinstance(adaptador, KronosMini):
                    raise ValueError("La asignación de campos está disponible para Kronos-mini.")
                pronostico = adaptador.predict(
                    contexto, objetivo=objetivo, fechas_futuras=fechas, parametros=parametros,
                    columnas_asignadas=dict(modelo.columnas_asignadas),
                )
            else:
                pronostico = adaptador.predict(contexto, objetivo=objetivo, fechas_futuras=fechas, parametros=parametros)
        finally:
            inferencia = perf_counter() - inicio_inferencia

        etapa = "Evaluación"
        metricas = calcular_metricas(particion.observado, pronostico)
        diagnostico = {}
        if entrada.manifiesto.id_adaptador in {
            "timesfm_2_5", "kronos_mini", "deepar_gluonts", "darts", "suavizamiento_darts",
            "ar_ridge", "ridge_variables", "mlp_temporal", "xgboost_temporal", "sarima_escalar", "recurrente_darts",
        }:
            diagnostico = getattr(adaptador, "diagnostico_laboratorio", {})
    except Exception as error:
        detalle = str(error) if isinstance(error, ValueError) else type(error).__name__
        tiempos = TiemposModelo(preparacion if preparacion is not None else perf_counter() - inicio, ajuste, inferencia)
        return ResultadoModelo(modelo, "failed", tiempos, motivo=f"{etapa}. {detalle}",
                               ensayos_fallidos=error.ensayos if isinstance(error, ErrorAjusteOptuna) else ())

    return ResultadoModelo(
        modelo, "success", TiemposModelo(preparacion, ajuste, inferencia, diagnostico.get("carga_pesos_segundos")),
        pronostico.copy(), metricas, ajuste_validado=ajuste_validado, diagnostico=diagnostico,
    )


def _ejecutar_con_busqueda(modelo, entrada, particion, objetivo, limite_global) -> ResultadoModelo:
    inicio = perf_counter()
    busqueda = modelo.busqueda_temporal
    manual = replace(modelo, busqueda_temporal=None)

    def puntuar(parametros, pliegue):
        candidato = replace(manual, parametros=tuple(parametros.items()))
        evaluado = _ejecutar_modelo(candidato, entrada, pliegue, objetivo)
        return evaluado.metricas.mae if evaluado.metricas else None, evaluado.motivo

    try:
        pliegues = pliegues_internos(particion.entrenamiento, objetivo, len(particion.observado), busqueda.pliegues)
        parametros, mae, ventanas, diagnostico = seleccionar_parametros(modelo, busqueda, pliegues, puntuar,
                                                                        limite_global=limite_global)
    except (ValueError, ImportError) as error:
        detalle = {"seleccion_temporal": error.diagnostico} if isinstance(error, ErrorBusqueda) else {}
        return ResultadoModelo(modelo, "failed", TiemposModelo(0., busqueda_segundos=perf_counter() - inicio),
                               motivo=f"Selección temporal. {error}", diagnostico=detalle)
    if limite_global is not None and perf_counter() >= limite_global:
        return ResultadoModelo(modelo, "skipped", TiemposModelo(0., busqueda_segundos=diagnostico["segundos"]),
                               motivo="Presupuesto acumulado agotado antes del reajuste final.",
                               diagnostico={"seleccion_temporal": diagnostico})
    final = _ejecutar_modelo(replace(manual, parametros=tuple(parametros.items())), entrada, particion, objetivo)
    return replace(
        final, modelo=modelo, tiempos=replace(final.tiempos, busqueda_segundos=diagnostico["segundos"]),
        ajuste_validado=AjusteValidado(tuple(parametros.items()), mae, ventanas) if final.estado == "success" else None,
        diagnostico={**final.diagnostico, "seleccion_temporal": diagnostico},
    )
