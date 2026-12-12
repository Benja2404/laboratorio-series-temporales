"""Ejecución de modelos sobre una partición compartida de corte único."""

from dataclasses import dataclass, replace
from platform import machine, processor, system
from time import perf_counter
from types import MappingProxyType
from typing import Literal, cast

import pandas as pd

from laboratorio.evaluacion.configuracion import ConfiguracionExperimento, ModeloConfigurado
from laboratorio.evaluacion.metricas import MetricasPronostico, calcular_metricas
from laboratorio.evaluacion.optimizacion import ajustar_ar_con_optuna
from laboratorio.fuentes.binance import calendario_btcusdt_t01
from laboratorio.fuentes.lectura import LecturaTabla
from laboratorio.fuentes.preparacion import ParticionTemporal, particionar_serie
from laboratorio.fuentes.validacion import validar_serie
from laboratorio.modelos.catalogo import CatalogoModelos, ModeloCatalogado
from laboratorio.modelos.contrato import AdaptadorEntrenable, AdaptadorEntrenableConHorizonte, AjusteValidado
from laboratorio.modelos.referencia import AutorregresionLineal


@dataclass(frozen=True, slots=True)
class TiemposModelo:
    preparacion_segundos: float
    ajuste_segundos: float | None = None
    inferencia_segundos: float | None = None


@dataclass(frozen=True, slots=True)
class ResultadoModelo:
    modelo: ModeloConfigurado
    estado: Literal["success", "failed", "skipped"]
    tiempos: TiemposModelo
    pronostico: pd.Series | None = None
    metricas: MetricasPronostico | None = None
    motivo: str | None = None
    ajuste_validado: AjusteValidado | None = None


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


def ejecutar_experimento(
    configuracion: ConfiguracionExperimento, lectura: LecturaTabla, catalogo: CatalogoModelos,
) -> ResultadoExperimento:
    """Evalúa una selección confirmada. Los adaptadores solo reciben historial y fechas futuras."""
    inicio = perf_counter()
    ids = [modelo.manifiesto.id for modelo in configuracion.modelos]
    if not ids or len(set(ids)) != len(ids):
        raise ValueError("Selecciona al menos un modelo y evita identificadores repetidos.")
    if (configuracion.sha256, configuracion.nombre, configuracion.formato, configuracion.opciones_lectura) != (
        lectura.sha256, lectura.nombre, lectura.formato, lectura.opciones,
    ):
        raise ValueError("Los datos o sus opciones cambiaron. Vuelve a preparar el experimento.")
    if configuracion.fuente not in {"archivo", "btcusdt_t01"}:
        raise ValueError("La fuente configurada no es compatible con el motor.")
    if not isinstance(configuracion.corte_utc, pd.Timestamp) or configuracion.corte_utc.tz is None:
        raise ValueError("Confirma un corte con fecha y zona horaria antes de ejecutar.")

    calendario = calendario_btcusdt_t01() if configuracion.fuente == "btcusdt_t01" else None
    validacion = validar_serie(
        lectura.tabla, columna_fecha=configuracion.columna_fecha, columna_objetivo=configuracion.columna_objetivo,
        formato_fecha=configuracion.formato_fecha, unidad_fecha=configuracion.unidad_fecha, calendario=calendario,
    )
    if validacion.tabla is None:
        raise ValueError(" ".join(incidencia.mensaje for incidencia in validacion.incidencias))
    particion = particionar_serie(
        validacion.tabla, columna_fecha=configuracion.columna_fecha, columna_objetivo=configuracion.columna_objetivo,
        horizonte=configuracion.horizonte, corte=configuracion.corte_utc, columnas_contexto=configuracion.columnas_contexto,
    )
    preparacion_datos = perf_counter() - inicio

    disponibles = {entrada.manifiesto.id: entrada for entrada in catalogo.modelos}
    resultados = tuple(
        _ejecutar_modelo(modelo, disponibles.get(modelo.manifiesto.id), particion, configuracion.columna_objetivo)
        for modelo in configuracion.modelos
    )
    configuracion_efectiva = replace(configuracion, modelos=tuple(resultado.modelo for resultado in resultados))
    return ResultadoExperimento(
        configuracion=configuracion_efectiva, observado=particion.observado, modelos=resultados,
        filas_entrenamiento=len(particion.entrenamiento), preparacion_datos_segundos=preparacion_datos,
        sistema_operativo=system(), arquitectura=machine(), procesador=processor() or machine(),
    )


def _copiar_historial(tabla: pd.DataFrame) -> pd.DataFrame:
    copia = tabla.copy(deep=True)
    copia.index = tabla.index.copy(deep=True)
    return copia


def _ejecutar_modelo(
    modelo: ModeloConfigurado, entrada: ModeloCatalogado | None, particion: ParticionTemporal, objetivo: str,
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
            pronostico = adaptador.predict(contexto, objetivo=objetivo, fechas_futuras=fechas, parametros=parametros)
        finally:
            inferencia = perf_counter() - inicio_inferencia

        etapa = "Evaluación"
        metricas = calcular_metricas(particion.observado, pronostico)
    except Exception as error:
        detalle = str(error) if isinstance(error, ValueError) else type(error).__name__
        tiempos = TiemposModelo(preparacion if preparacion is not None else perf_counter() - inicio, ajuste, inferencia)
        return ResultadoModelo(modelo, "failed", tiempos, motivo=f"{etapa}. {detalle}")

    return ResultadoModelo(
        modelo, "success", TiemposModelo(preparacion, ajuste, inferencia), pronostico.copy(), metricas,
        ajuste_validado=ajuste_validado,
    )
