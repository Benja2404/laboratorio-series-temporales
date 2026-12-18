"""Ensamble de pronósticos alineados y aprendizaje opcional sobre pliegues internos."""

from dataclasses import replace
from math import isclose, isfinite
from statistics import mean, median

import pandas as pd

from laboratorio.evaluacion.backtesting import PasoEvaluado
from laboratorio.evaluacion.metricas import calcular_aciertos


def _alinear(pasos: tuple[PasoEvaluado, ...], integrantes: tuple[str, ...]):
    if len(integrantes) < 2 or len(set(integrantes)) != len(integrantes):
        raise ValueError("El ensamble necesita al menos dos integrantes distintos.")
    grupos = {m: {} for m in integrantes}
    for p in pasos:
        if p.modelo_id not in grupos:
            continue
        clave = p.origen_utc, p.h, p.fecha_utc
        if clave in grupos[p.modelo_id]:
            raise ValueError("Hay pronósticos duplicados para el mismo origen y paso.")
        grupos[p.modelo_id][clave] = p
    union = sorted(set().union(*(set(g) for g in grupos.values())))
    if not union:
        raise ValueError("El ensamble no tiene fechas candidatas.")
    for clave in union:
        filas = tuple(grupos[m].get(clave) for m in integrantes)
        presentes = [p for p in filas if p is not None]
        if len({p.observado for p in presentes}) != 1:
            raise ValueError("Los integrantes deben corresponder al mismo observado.")
        yield presentes[0], filas


def aprender_pesos_dos(
    pasos_internos: tuple[PasoEvaluado, ...], integrantes: tuple[str, str], corte_exterior: pd.Timestamp,
) -> tuple[float, float]:
    pares = list(_alinear(pasos_internos, integrantes))
    if len({p.origen_utc for p, _ in pares}) < 3:
        raise ValueError("El ensamble ponderado requiere al menos tres orígenes internos fuera de muestra.")
    if len({p.fecha_utc for p, _ in pares}) != len(pares):
        raise ValueError("Los bloques internos del ensamble deben evaluar fechas no solapadas.")
    if any(not pd.Timestamp(p.origen_utc) < pd.Timestamp(p.fecha_utc) <= corte_exterior for p, _ in pares):
        raise ValueError("Los pares de aprendizaje deben preceder a la prueba exterior.")
    if any(any(f is None or f.estado != "success" or f.pronostico is None or not isfinite(f.pronostico)
               for f in filas) for _, filas in pares):
        raise ValueError("El aprendizaje requiere cobertura completa de ambos integrantes.")
    pesos = (i / 20 for i in range(21))
    peso = min(pesos, key=lambda w: (
        mean(abs(p.observado - (w * a.pronostico + (1 - w) * b.pronostico)) for p, (a, b) in pares),
        abs(w - .5), w,
    ))
    return peso, 1 - peso


def combinar_pasos(
    pasos: tuple[PasoEvaluado, ...], integrantes: tuple[str, ...], *, metodo: str = "media",
    pesos: tuple[float, ...] | None = None, tolerancia_pct: float = 1., identificador: str | None = None,
) -> tuple[PasoEvaluado, ...]:
    if metodo not in {"media", "mediana", "ponderado"}:
        raise ValueError("Método de ensamble no reconocido.")
    if metodo == "ponderado" and (pesos is None or len(pesos) != len(integrantes)
                                or any(not isfinite(p) or p < 0 for p in pesos) or not isclose(sum(pesos), 1.)):
        raise ValueError("El ensamble ponderado necesita pesos no negativos fijados que sumen uno.")
    resultado = []
    for plantilla, filas in _alinear(pasos, integrantes):
        base = replace(plantilla, modelo_id=identificador or f"ensamble_{metodo}", pronostico=None,
                       error_absoluto=None, error_firmado=None, acierto=None, estado="skipped")
        if any(p is None or p.estado != "success" or p.pronostico is None for p in filas):
            resultado.append(base)
            continue
        valores = [p.pronostico for p in filas]
        if metodo == "ponderado":
            prediccion = sum(p * v for p, v in zip(pesos, valores, strict=True))
        else:
            prediccion = mean(valores) if metodo == "media" else median(valores)
        eje = pd.DatetimeIndex([plantilla.fecha_utc])
        acierto = calcular_aciertos(pd.Series([plantilla.observado], index=eje),
                                   pd.Series([prediccion], index=eje), tolerancia_pct)
        resultado.append(replace(base, pronostico=prediccion, error_absoluto=float(acierto.error_absoluto.iat[0]),
                                 error_firmado=float(prediccion - plantilla.observado),
                                 acierto=bool(acierto.dentro_de_tolerancia.iat[0]), estado="success"))
    return tuple(resultado)
