"""Plan reproducible y diagnóstico previo a ejecutar orígenes cronológicos."""

from dataclasses import dataclass, replace
from hashlib import sha256
from importlib.util import find_spec
from json import dumps
from typing import Literal

import pandas as pd

from laboratorio.evaluacion.configuracion import ConfiguracionExperimento, ModeloConfigurado
from laboratorio.evaluacion.metricas import (
    POLITICA_ACIERTO, TOLERANCIA_PREDETERMINADA_PCT, validar_tolerancia_porcentual,
)
from laboratorio.evaluacion.motor import particionar_configuracion
from laboratorio.evaluacion.optimizacion import limite_rezagos_optuna, ventanas_optuna
from laboratorio.evaluacion.serializacion import configuracion_json, reconstruir_configuracion
from laboratorio.evaluacion.seleccion_temporal import pliegues_internos
from laboratorio.fuentes.preparacion import ParticionTemporal, frecuencia_inferida, validar_indice_temporal
from laboratorio.modelos.catalogo import CatalogoModelos, ModeloCatalogado
from laboratorio.modelos.deepar import DeepAR, validar_historial_deepar, ventanas_de_validacion_deepar
from laboratorio.modelos.kronos import KronosMini, columnas_kronos, validar_asignacion_kronos
from laboratorio.modelos.referencia import AutorregresionLineal, Deriva, Naive, NaiveEstacional, validar_historial_autorregresivo
from laboratorio.modelos.timesfm import TimesFM, dimensiones_timesfm

VERSION_PLAN = 1


@dataclass(frozen=True, slots=True)
class PlanEvaluacion:
    configuracion: ConfiguracionExperimento
    origenes_utc: tuple[pd.Timestamp, ...]
    paso: int
    calendario: Literal["regular", "filas"] = "regular"
    frecuencia: str | None = None
    modo: Literal["exploratorio", "confirmatorio"] = "exploratorio"
    reserva_utc: tuple[pd.Timestamp, pd.Timestamp] | None = None
    escenario: Literal["univariado", "ohlc", "contexto_historico"] = "univariado"
    periodo_mase: int = 1
    tolerancia_pct: float = TOLERANCIA_PREDETERMINADA_PCT
    presupuesto_ajustes: int | None = None
    columna_disponibilidad: str | None = None
    publicacion_fuente: str | None = None
    revision_fuente: str | None = None

    def __post_init__(self) -> None:
        if not isinstance(self.origenes_utc, tuple) or not self.origenes_utc:
            raise ValueError("Define al menos un origen cronológico explícito.")
        for fecha in (*self.origenes_utc, *(self.reserva_utc or ())):
            if not isinstance(fecha, pd.Timestamp) or pd.isna(fecha) or fecha.tz is None:
                raise ValueError("Los orígenes y los límites de reserva necesitan zona horaria.")
        validar_indice_temporal(pd.DatetimeIndex(self.origenes_utc))
        if self.modo not in {"exploratorio", "confirmatorio"} or self.calendario not in {"regular", "filas"}:
            raise ValueError("El modo o el calendario del plan es inválido.")
        if self.escenario not in {"univariado", "ohlc", "contexto_historico"}:
            raise ValueError("El escenario del plan es inválido.")
        for numero in (self.paso, self.periodo_mase, self.configuracion.horizonte):
            if type(numero) is not int or numero < 1:
                raise ValueError("El paso, el período MASE y el horizonte deben ser enteros positivos.")
        if self.paso < self.configuracion.horizonte:
            raise ValueError("El paso debe cubrir el horizonte para evitar bloques de prueba solapados.")
        if self.presupuesto_ajustes is not None and (
            type(self.presupuesto_ajustes) is not int or self.presupuesto_ajustes < 0
        ):
            raise ValueError("El presupuesto de ajustes debe ser un entero no negativo.")
        validar_tolerancia_porcentual(self.tolerancia_pct)
        if self.frecuencia is not None:
            pd.tseries.frequencies.to_offset(self.frecuencia)
        if self.reserva_utc is not None:
            if len(self.reserva_utc) != 2 or self.reserva_utc[0] > self.reserva_utc[1]:
                raise ValueError("La reserva debe tener inicio y fin ordenados.")
        if self.modo == "confirmatorio" and self.reserva_utc is None:
            raise ValueError("La evaluación confirmatoria exige una reserva declarada.")
        if self.modo == "confirmatorio" and self.calendario == "regular" and self.frecuencia is None:
            raise ValueError("La evaluación confirmatoria exige declarar la frecuencia antes de abrir la reserva.")
        if self.reserva_utc and self.origenes_utc[-1] >= self.reserva_utc[0]:
            raise ValueError("Los orígenes de ajuste deben preceder al inicio de la reserva.")
        if self.escenario == "univariado" and self.configuracion.columnas_contexto:
            raise ValueError("Declara un escenario con contexto para las columnas históricas adicionales.")
        modelos = self.configuracion.modelos
        ids = [m.manifiesto.id for m in modelos]
        if len(ids) != len(set(ids)) or "naive" not in ids:
            raise ValueError("El plan requiere Naive y modelos con identificadores únicos.")

    @property
    def huella(self) -> str:
        return sha256(dumps(plan_json(self), sort_keys=True, separators=(",", ":"), allow_nan=False).encode()).hexdigest()


def plan_json(plan: PlanEvaluacion) -> dict:
    config = replace(plan.configuracion, corte_utc=plan.configuracion.corte_utc.tz_convert("UTC"))
    return {
        "version": VERSION_PLAN, "configuracion": configuracion_json(config),
        "origenes_utc": [x.tz_convert("UTC").isoformat() for x in plan.origenes_utc],
        "paso": plan.paso, "calendario": plan.calendario, "frecuencia": plan.frecuencia, "modo": plan.modo,
        "reserva_utc": [x.tz_convert("UTC").isoformat() for x in plan.reserva_utc] if plan.reserva_utc else None,
        "escenario": plan.escenario, "periodo_mase": plan.periodo_mase, "tolerancia_pct": plan.tolerancia_pct,
        "presupuesto_ajustes": plan.presupuesto_ajustes, "columna_disponibilidad": plan.columna_disponibilidad,
        "publicacion_fuente": plan.publicacion_fuente, "revision_fuente": plan.revision_fuente,
        "metrica_primaria": "MAE", "politica_acierto": POLITICA_ACIERTO, "zona_horaria": "UTC",
    }


def reconstruir_plan(datos: dict) -> PlanEvaluacion:
    campos = dict(datos)
    for clave, valor in (("version", VERSION_PLAN), ("metrica_primaria", "MAE"),
                         ("politica_acierto", POLITICA_ACIERTO), ("zona_horaria", "UTC")):
        if campos.pop(clave) != valor:
            raise ValueError(f"El plan tiene un valor incompatible para {clave}.")
    campos["configuracion"] = reconstruir_configuracion(campos["configuracion"])
    campos["origenes_utc"] = tuple(pd.Timestamp(fecha) for fecha in campos["origenes_utc"])
    if campos["reserva_utc"]:
        campos["reserva_utc"] = tuple(pd.Timestamp(fecha) for fecha in campos["reserva_utc"])
    return PlanEvaluacion(**campos)


def origenes_equiespaciados(
    fechas: pd.DatetimeIndex, ultimo: pd.Timestamp, cantidad: int, paso: int, horizonte: int,
) -> tuple[pd.Timestamp, ...]:
    """Devuelve orígenes inclusivos separados según las posiciones de la serie."""
    if type(cantidad) is not int or cantidad < 1 or paso < horizonte:
        raise ValueError("El número de cortes y la separación temporal son inválidos.")
    final = int(fechas.get_loc(ultimo))
    primero = final - (cantidad - 1) * paso
    if primero < 0 or final + horizonte >= len(fechas):
        raise ValueError("El archivo no cubre todos los cortes y horizontes solicitados.")
    return tuple(fechas[i] for i in range(primero, final + 1, paso))


def con_referencias(
    configuracion: ConfiguracionExperimento, catalogo: CatalogoModelos, *, periodo: int | None = None,
    deriva: bool = False,
) -> ConfiguracionExperimento:
    disponibles = {m.manifiesto.id: m.manifiesto for m in catalogo.modelos}
    modelos = {m.manifiesto.id: m for m in configuracion.modelos}
    requeridas = {"naive": {}}
    if periodo is not None:
        requeridas["naive_estacional"] = {"periodo": periodo}
    if deriva:
        requeridas["deriva"] = {}
    for identificador, parametros in requeridas.items():
        manifiesto = disponibles.get(identificador)
        if manifiesto is None or manifiesto.id_adaptador != identificador:
            raise ValueError(f"El catálogo debe contener la referencia incorporada {identificador}.")
        if identificador not in modelos or parametros:
            modelos[identificador] = ModeloConfigurado(manifiesto, tuple(manifiesto.validar_parametros(parametros).items()))
    return replace(configuracion, modelos=tuple(modelos.values()))


@dataclass(frozen=True, slots=True)
class CortePlanificado:
    configuracion: ConfiguracionExperimento
    particion: ParticionTemporal
    ajustes: int
    avisos: tuple[str, ...]


def preparar_cortes(plan: PlanEvaluacion, tabla: pd.DataFrame, catalogo: CatalogoModelos) -> tuple[CortePlanificado, ...]:
    """Inspecciona disponibilidad, calendario y mínimos sin ajustar modelos."""
    config = plan.configuracion
    fechas = pd.DatetimeIndex(tabla[config.columna_fecha])
    origenes = fechas.get_indexer(plan.origenes_utc)
    if (origenes < 0).any() or any(b - a != plan.paso for a, b in zip(origenes, origenes[1:])):
        raise ValueError("Los orígenes no existen en la serie o no respetan el paso declarado.")
    frecuencia = plan.frecuencia or frecuencia_inferida(fechas)
    disponibilidades = None
    if plan.columna_disponibilidad:
        if plan.columna_disponibilidad not in tabla:
            raise ValueError("La columna de disponibilidad declarada no existe.")
        disponibilidades = pd.Series(
            pd.to_datetime(tabla[plan.columna_disponibilidad], format="ISO8601", utc=True, errors="raise").array,
            index=fechas,
        )
        if disponibilidades.isna().any():
            raise ValueError("Hay observaciones sin fecha de disponibilidad.")

    disponibles = {m.manifiesto.id: m for m in catalogo.modelos}
    cortes = []
    for origen in plan.origenes_utc:
        configuracion = replace(config, corte_utc=origen, frecuencia=frecuencia)
        particion = particionar_configuracion(configuracion, tabla)
        prueba = particion.fechas_futuras
        _validar_reserva(plan, prueba)
        eje = particion.entrenamiento.index.append(prueba)
        regular = frecuencia is not None and (pd.date_range(eje[0], periods=len(eje), freq=frecuencia) == eje).all()
        avisos = []
        if not regular:
            avisos.append("Intervalos irregulares o frecuencia indeterminada. No se imputan fechas.")
        atraso = disponibilidades is not None and (disponibilidades.loc[particion.entrenamiento.index] > origen).any()
        general = "Hay datos de entrenamiento cuya publicación es posterior al origen." if atraso else None
        if plan.calendario == "regular" and not regular and general is None:
            general = "El historial y el horizonte no siguen el calendario regular declarado."
        exclusiones = []
        ajustes = 0
        for modelo in config.modelos:
            identificador = modelo.manifiesto.id
            try:
                if general:
                    raise ValueError(general)
                cantidad = _verificar_modelo(plan, modelo, disponibles.get(identificador), particion)
                if disponibilidades is not None:
                    _validar_disponibilidad_interna(modelo, particion, config, disponibilidades)
                ajustes += cantidad
            except ValueError as error:
                exclusiones.append((identificador, str(error)))
        cortes.append(CortePlanificado(replace(configuracion, exclusiones=tuple(exclusiones)),
                                       particion, ajustes, tuple(avisos)))
    if plan.presupuesto_ajustes is not None and sum(c.ajustes for c in cortes) > plan.presupuesto_ajustes:
        raise ValueError("El número de ajustes previstos supera el presupuesto declarado.")
    return tuple(cortes)


def _validar_disponibilidad_interna(modelo, particion, config, disponibilidades) -> None:
    h, n = config.horizonte, len(particion.entrenamiento)
    if modelo.busqueda_temporal:
        cantidad = modelo.busqueda_temporal.pliegues
    elif modelo.optuna:
        cantidad = ventanas_optuna(n, h)
    elif modelo.ajuste_automatico and modelo.manifiesto.id_adaptador == "deepar_gluonts":
        cantidad = ventanas_de_validacion_deepar(n, h)
    else:
        cantidad = 0
    internos = ()
    if cantidad:
        internos = pliegues_internos(particion.entrenamiento, config.columna_objetivo, h, cantidad)
        if any((disponibilidades.loc[p.entrenamiento.index] > p.corte).any() for p in internos):
            raise ValueError("Hay observaciones publicadas después de un origen interno.")
    if dict(modelo.parametros).get("epoca_cronologica") or (
        modelo.busqueda_temporal and any(dict(c).get("epoca_cronologica") for c in modelo.busqueda_temporal.candidatos)
    ):
        for ventana in (*internos, particion):
            prefijo = ventana.entrenamiento.index[:-h]
            if len(prefijo) and (disponibilidades.loc[prefijo] > prefijo[-1]).any():
                raise ValueError("Hay datos publicados después del origen de validación de épocas.")


def _validar_reserva(plan: PlanEvaluacion, prueba: pd.DatetimeIndex) -> None:
    if plan.reserva_utc is None:
        return
    inicio, fin = plan.reserva_utc
    if plan.modo == "exploratorio" and prueba[-1] >= inicio:
        raise ValueError("Un bloque exploratorio alcanza la reserva.")
    if plan.modo == "confirmatorio" and not inicio <= prueba[0] <= prueba[-1] <= fin:
        raise ValueError("El bloque confirmatorio debe quedar íntegramente dentro de la reserva.")


def _verificar_modelo(
    plan: PlanEvaluacion, modelo: ModeloConfigurado, disponible: ModeloCatalogado | None, particion: ParticionTemporal,
) -> int:
    if disponible is None or disponible.manifiesto != modelo.manifiesto:
        raise ValueError("La variante no está en el catálogo vigente o su manifiesto cambió.")
    clase, capacidades = disponible.adaptador, disponible.capacidades
    if clase is None or capacidades is None:
        raise ValueError(disponible.motivo or "Adaptador o dependencia no disponible.")
    if capacidades.exogenous and plan.escenario == "univariado":
        raise ValueError("El adaptador usa canales históricos adicionales.")
    if clase is KronosMini and plan.escenario != "ohlc":
        raise ValueError("Kronos requiere un escenario de velas OHLC reales.")
    if plan.calendario == "filas" and clase not in {Naive, AutorregresionLineal, Deriva}:
        raise ValueError("El adaptador requiere un calendario regular de períodos.")

    n, h = len(particion.entrenamiento), plan.configuracion.horizonte
    parametros = modelo.manifiesto.validar_parametros(dict(modelo.parametros))
    minimo = getattr(clase, "minimo_historial", None)
    busqueda = modelo.busqueda_temporal
    if busqueda:
        corto = n - busqueda.pliegues * h
        if corto < 1:
            raise ValueError("El primer prefijo no existe para los pliegues declarados.")
        if busqueda.estrategia == "tpe" and find_spec("optuna") is None:
            raise ValueError("El perfil no tiene Optuna para la búsqueda TPE.")
        if minimo is not None:
            minima = min(minimo(modelo.manifiesto.validar_parametros({**parametros, **dict(c)}), h)
                         for c in busqueda.candidatos)
            if corto < minima:
                raise ValueError(f"El prefijo interno de {corto} filas no admite ningún candidato; mínimo {minima}.")
        cantidad = min(len(busqueda.candidatos), busqueda.ensayos) if busqueda.estrategia == "grilla" else busqueda.ensayos
        costo = 4 if parametros.get("epoca_cronologica") else 1
        return (cantidad * busqueda.pliegues + 1) * costo
    if minimo is not None and n < (requerido := minimo(parametros, h)):
        raise ValueError(f"Se necesitan {requerido} observaciones de historial; disponibles {n}.")
    if parametros.get("epoca_cronologica"):
        return 4
    if clase is AutorregresionLineal:
        if modelo.optuna is None:
            validar_historial_autorregresivo(n, parametros)
        else:
            if find_spec("optuna") is None:
                raise ValueError("El perfil no tiene Optuna.")
            if modelo.optuna.max_rezagos > limite_rezagos_optuna(n, h):
                raise ValueError("El primer prefijo interno no admite los rezagos de Optuna declarados.")
            return (modelo.optuna.ensayos or modelo.optuna.max_rezagos) * ventanas_optuna(n, h) + 1
    if clase is DeepAR:
        validar_historial_deepar(n, h, automatico=modelo.ajuste_automatico)
        if modelo.ajuste_automatico:
            return 4 * ventanas_de_validacion_deepar(n, h) + 1
    if clase is NaiveEstacional and n < 2 * int(parametros["periodo"]):
        raise ValueError("Naive estacional requiere dos ciclos completos.")
    if clase is Deriva and n < 2:
        raise ValueError("Deriva requiere dos observaciones históricas.")
    if clase is KronosMini:
        if n < 3 or h > int(parametros["ventana_contexto"]):
            raise ValueError("Kronos requiere tres velas históricas y un horizonte dentro del contexto.")
        if modelo.columnas_asignadas:
            validar_asignacion_kronos(dict(modelo.columnas_asignadas), particion.entrenamiento.columns,
                                      plan.configuracion.columna_objetivo)
        else:
            columnas_kronos(particion.entrenamiento.columns, plan.configuracion.columna_objetivo)
    if clase is TimesFM:
        dimensiones_timesfm(min(n, int(parametros["ventana_contexto"])), h)
    if n < 3 and (modelo.manifiesto.origen is not None or modelo.manifiesto.id_adaptador == "suavizamiento_darts"):
        raise ValueError("Darts requiere al menos tres observaciones históricas.")
    return int(capacidades.fit_required)
