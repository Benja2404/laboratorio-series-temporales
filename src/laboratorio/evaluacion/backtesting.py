"""Evaluación por orígenes, usando el mismo motor y los mismos adaptadores del corte único."""

from collections import defaultdict
from collections.abc import Callable
from dataclasses import asdict, dataclass, replace
from math import isclose, isfinite
from statistics import mean, pstdev
from time import perf_counter

import numpy as np

from laboratorio.evaluacion.metricas import calcular_aciertos, calcular_metricas, resumir_errores_absolutos
from laboratorio.evaluacion.motor import ResultadoExperimento, ejecutar_particion, validar_lectura_experimento
from laboratorio.evaluacion.protocolo import CortePlanificado, PlanEvaluacion, preparar_cortes
from laboratorio.fuentes.lectura import LecturaTabla
from laboratorio.modelos.catalogo import CatalogoModelos


@dataclass(frozen=True, slots=True)
class PasoEvaluado:
    modelo_id: str
    origen_utc: str
    h: int
    fecha_utc: str
    observado: int | float
    pronostico: int | float | None
    error_absoluto: float | None
    error_firmado: float | None
    acierto: bool | None
    escala_mase: float | None
    estado: str


@dataclass(frozen=True, slots=True)
class EvaluacionTemporal:
    plan: PlanEvaluacion
    pasos: tuple[PasoEvaluado, ...]
    cortes: tuple[dict, ...]
    modelos: tuple[dict, ...]
    horizontes: tuple[dict, ...]
    ajustes_previstos: int
    segundos: float
    run_id: str | None = None


def ajustes_registrados(corte: dict) -> int | None:
    seleccion = corte.get("diagnostico", {}).get("seleccion_temporal")
    if seleccion:
        return (sum(len(e["mae_pliegues"]) + (e["estado"] == "fallido") for e in seleccion["ensayos"]
                    if e["estado"] != "repetido") + int(corte["estado"] == "success"))
    if corte["tiempos"]["ajuste_segundos"] is None:
        return 0
    epocas = corte.get("diagnostico", {}).get("seleccion_epoca")
    if epocas:
        return len(epocas["mae_por_epoca"]) + 1
    ajuste = corte.get("ajuste_validado") or {}
    ensayos = ajuste.get("ensayos_optuna") or corte.get("ensayos_fallidos")
    if ensayos:
        ajustados = sum(len(e["mae_por_ventana"]) + (e.get("estado") == "failed") for e in ensayos)
        return ajustados + int(corte["estado"] == "success") if ajuste else None
    candidatos = ajuste.get("candidatos_deepar")
    if candidatos:
        return sum(len(c["mae_por_ventana"]) for c in candidatos) + 1
    return 1 if corte["estado"] == "success" else None


def evaluar_cortes(
    plan: PlanEvaluacion, lectura: LecturaTabla, catalogo: CatalogoModelos,
    *, guardar_hijo: Callable[[ResultadoExperimento], str] | None = None,
) -> EvaluacionTemporal:
    """Ejecuta un plan exploratorio. La confirmación usa la entrada sellada del registro."""
    if plan.modo != "exploratorio":
        raise ValueError("Primero sella la reserva con ejecutar_backtest para ejecutar una confirmación.")
    return _evaluar(plan, lectura, catalogo, guardar_hijo)


def _evaluar(
    plan: PlanEvaluacion, lectura: LecturaTabla, catalogo: CatalogoModelos,
    guardar_hijo: Callable[[ResultadoExperimento], str] | None, *, limite_global: float | None = None,
) -> EvaluacionTemporal:
    inicio = perf_counter()
    tabla = validar_lectura_experimento(plan.configuracion, lectura)
    cortes = preparar_cortes(plan, tabla, catalogo)
    preparacion = (perf_counter() - inicio) / len(cortes)
    pasos = []
    detalle = []
    for corte in cortes:
        resultado = ejecutar_particion(corte.configuracion, corte.particion, catalogo, preparacion,
                                       limite_global=limite_global)
        run_id = guardar_hijo(replace(resultado, tolerancia_inicial_pct=plan.tolerancia_pct)) if guardar_hijo else None
        escala, motivo_mase = _escala(corte, plan.periodo_mase)
        filas = _evaluar_pasos(plan, resultado, escala)
        pasos.extend(filas)
        detalle.extend(_detalle_corte(corte, resultado, filas, motivo_mase, run_id))
    modelos, horizontes = resumir_pasos(tuple(pasos))
    return EvaluacionTemporal(plan, tuple(pasos), tuple(detalle), modelos, horizontes,
                              sum(corte.ajustes for corte in cortes), perf_counter() - inicio)


def _escala(corte: CortePlanificado, periodo: int) -> tuple[float | None, str | None]:
    historial = corte.particion.entrenamiento[corte.configuracion.columna_objetivo]
    if len(historial) <= periodo:
        return None, "Historial insuficiente para el período MASE."
    real = historial.iloc[periodo:]
    naive = historial.iloc[:-periodo].set_axis(real.index)
    denominador = calcular_metricas(real, naive).mae
    if denominador == 0:
        return None, "La escala MASE del historial es cero."
    return denominador, None


def _evaluar_pasos(
    plan: PlanEvaluacion, resultado: ResultadoExperimento, escala: float | None,
) -> tuple[PasoEvaluado, ...]:
    origen = resultado.configuracion.corte_utc.isoformat()
    filas = []
    for modelo in resultado.modelos:
        aciertos = None
        predicciones = [None] * len(resultado.observado)
        if modelo.pronostico is not None:
            predicciones = modelo.pronostico.tolist()
            aciertos = calcular_aciertos(resultado.observado, modelo.pronostico, plan.tolerancia_pct)
        pares = zip(resultado.observado.index, resultado.observado.tolist(), predicciones, strict=True)
        for i, (fecha, real, predicho) in enumerate(pares):
            filas.append(PasoEvaluado(
                modelo.modelo.manifiesto.id, origen, i + 1, fecha.isoformat(), real, predicho,
                float(aciertos.error_absoluto.iat[i]) if aciertos else None,
                float(predicho - real) if predicho is not None else None,
                bool(aciertos.dentro_de_tolerancia.iat[i]) if aciertos else None,
                escala, modelo.estado,
            ))
    return tuple(filas)


def _detalle_corte(
    corte: CortePlanificado, resultado: ResultadoExperimento, filas: tuple[PasoEvaluado, ...],
    motivo_mase: str | None, run_id: str | None,
) -> list[dict]:
    por_modelo = _agrupar(filas, lambda p: p.modelo_id)
    resumenes = []
    for resultado_modelo in resultado.modelos:
        modelo = resultado_modelo.modelo
        m = modelo.manifiesto.id
        ajuste = resultado_modelo.ajuste_validado
        efectivos = dict(ajuste.parametros if ajuste else modelo.parametros)
        seleccion_epoca = resultado_modelo.diagnostico.get("seleccion_epoca")
        if seleccion_epoca:
            efectivos["epocas"] = seleccion_epoca["epocas_elegidas"]
        propios = por_modelo[m]
        resumenes.append({
            "modelo_id": m, "modelo": modelo.manifiesto.nombre, "origen_utc": propios[0].origen_utc,
            "filas_entrenamiento": resultado.filas_entrenamiento, "frecuencia": corte.configuracion.frecuencia,
            "run_id": run_id, "estado": resultado_modelo.estado, "motivo": resultado_modelo.motivo,
            "parametros_iniciales": dict(modelo.parametros),
            "parametros_efectivos": efectivos,
            "semilla_optuna": modelo.optuna.semilla if modelo.optuna else None,
            "ajuste_validado": asdict(ajuste) if ajuste else None, "tiempos": asdict(resultado_modelo.tiempos),
            "diagnostico": resultado_modelo.diagnostico,
            "ensayos_fallidos": [asdict(e) for e in resultado_modelo.ensayos_fallidos],
            "avisos": corte.avisos, "mase_motivo": motivo_mase,
            **_metricas(propios), **_comparar_naive(propios, por_modelo["naive"]),
        })
    return resumenes


def _agrupar(filas, clave):
    grupos = defaultdict(list)
    for fila in filas:
        grupos[clave(fila)].append(fila)
    return grupos


def _metricas(filas: list[PasoEvaluado]) -> dict:
    validas = [p for p in filas if p.estado == "success"]
    metricas = resumir_errores_absolutos(np.asarray([p.error_absoluto for p in validas])) if validas else None
    mase = [p.error_absoluto / p.escala_mase for p in validas if p.escala_mase is not None]
    return {
        "mae": metricas.mae if metricas else None, "rmse": metricas.rmse if metricas else None,
        "sesgo": mean(p.error_firmado for p in validas) if validas else None,
        "mase": mean(mase) if mase and len(mase) == len(validas) and all(map(isfinite, mase)) else None,
        "max_error_absoluto": max((p.error_absoluto for p in validas), default=None),
        "aciertos": sum(p.acierto for p in validas), "evaluados": len(validas), "previstos": len(filas),
    }


def _clave(paso: PasoEvaluado) -> tuple[str, int, str]:
    return paso.origen_utc, paso.h, paso.fecha_utc


def _comparar_naive(filas: list[PasoEvaluado], naive: list[PasoEvaluado]) -> dict:
    referencia = {_clave(p): p for p in naive if p.estado == "success"}
    interseccion = [(p, referencia[_clave(p)]) for p in filas if p.estado == "success" and _clave(p) in referencia]
    if any(p.observado != ref.observado for p, ref in interseccion):
        raise ValueError("La referencia tiene valores observados distintos en los pares comparados.")
    mae_m = mean(p.error_absoluto for p, _ in interseccion) if interseccion else None
    mae_n = mean(p.error_absoluto for _, p in interseccion) if interseccion else None
    reduccion = 100 * (1 - mae_m / mae_n) if mae_n else None
    return {
        "pares_naive": len(interseccion), "excluidos_naive": len(filas) - len(interseccion),
        "mae_modelo_pareado": mae_m, "mae_naive_pareado": mae_n,
        "reduccion_mae_pct": reduccion if reduccion is not None and isfinite(reduccion) else None,
        "diferencia_mae": mae_m - mae_n if mae_n is not None else None,
    }


def resumir_pasos(pasos: tuple[PasoEvaluado, ...]) -> tuple[tuple[dict, ...], tuple[dict, ...]]:
    if len({(p.modelo_id, _clave(p)) for p in pasos}) != len(pasos):
        raise ValueError("Hay pasos de evaluación duplicados.")
    por_modelo = _agrupar(pasos, lambda p: p.modelo_id)
    referencia = por_modelo["naive"]
    observados = {_clave(p): p.observado for p in referencia}
    por_origen_naive = _agrupar(referencia, lambda p: p.origen_utc)
    modelos, horizontes = [], []
    for modelo_id, filas in por_modelo.items():
        if {_clave(p): p.observado for p in filas} != observados:
            raise ValueError("Los modelos deben compartir exactamente las fechas y los valores observados.")
        por_origen = _agrupar(filas, lambda p: p.origen_utc)
        resumen = _metricas(filas)
        diferencias = []
        errores_corte = []
        for origen, grupo in por_origen.items():
            comparacion = _comparar_naive(grupo, por_origen_naive[origen])
            if comparacion["pares_naive"] == len(grupo):
                diferencias.append(comparacion["diferencia_mae"])
            if all(p.estado == "success" for p in grupo):
                errores_corte.append(mean(p.error_absoluto for p in grupo))
        empates = [isclose(d, 0, abs_tol=1e-12) for d in diferencias]
        modelos.append({
            "modelo_id": modelo_id, **resumen, **_comparar_naive(filas, referencia),
            "clasificable": resumen["evaluados"] == resumen["previstos"] > 0
            and all(p.estado == "success" for p in referencia),
            "dispersion_mae_corte": pstdev(errores_corte) if errores_corte else None,
            "victorias": sum(d < 0 and not empate for d, empate in zip(diferencias, empates, strict=True)),
            "empates": sum(empates),
            "derrotas": sum(d > 0 and not empate for d, empate in zip(diferencias, empates, strict=True)),
        })
        for h, grupo in _agrupar(filas, lambda p: p.h).items():
            horizontes.append({"modelo_id": modelo_id, "h": h, **_metricas(grupo)})
    return tuple(modelos), tuple(horizontes)
