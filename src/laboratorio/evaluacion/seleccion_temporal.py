"""Selección por MAE en prefijos expansivos del entrenamiento exterior."""

from collections.abc import Callable
from math import isfinite
from statistics import mean
from time import perf_counter

import pandas as pd

from laboratorio.evaluacion.configuracion import BusquedaTemporal, ModeloConfigurado
from laboratorio.fuentes.preparacion import ParticionTemporal


class ErrorBusqueda(ValueError):
    def __init__(self, mensaje: str, diagnostico: dict) -> None:
        super().__init__(mensaje)
        self.diagnostico = diagnostico


def pliegues_internos(
    historial: pd.DataFrame, objetivo: str, horizonte: int, cantidad: int,
) -> tuple[ParticionTemporal, ...]:
    primer = len(historial) - horizonte * cantidad
    if primer < 1:
        raise ValueError("La historia no alcanza para el número de pliegues fijado.")
    return tuple(ParticionTemporal(historial.iloc[:i], historial[objetivo].iloc[i:i + horizonte],
                                   historial.index[i - 1])
                 for i in range(primer, len(historial), horizonte))


def seleccionar_parametros(
    modelo: ModeloConfigurado, busqueda: BusquedaTemporal, pliegues: tuple[ParticionTemporal, ...],
    puntuar: Callable[[dict, ParticionTemporal], tuple[float | None, str | None]],
    *, limite_global: float | None = None,
) -> tuple[dict, float, tuple[tuple[str, str], ...], dict]:
    inicio = perf_counter()
    presupuesto = min(busqueda.segundos, max(0., limite_global - inicio)) if limite_global is not None else busqueda.segundos
    candidatos = tuple(modelo.manifiesto.validar_parametros({**dict(modelo.parametros), **dict(fila)})
                       for fila in busqueda.candidatos)
    ensayos = []
    vistos = {}

    def evaluar(i: int) -> float | None:
        parametros = candidatos[i]
        clave = tuple(parametros.items())
        if modelo.manifiesto.id_adaptador == "timesfm_2_5":
            contexto = int(parametros["ventana_contexto"])
            prefijos = [len(p.entrenamiento) for p in pliegues]
            prefijos.append(prefijos[-1] + len(pliegues[-1].observado))
            clave = ("contextos_utiles", *(min(n, contexto) for n in prefijos))
        registro = {"indice": i, "parametros": parametros, "mae_pliegues": []}
        if clave in vistos:
            registro.update(estado="repetido", mae=vistos[clave]["mae"], motivo="Configuración efectiva ya evaluada.")
        else:
            motivo = None
            for pliegue in pliegues:
                error, detalle = puntuar(parametros, pliegue)
                if error is None or not isfinite(error):
                    motivo = detalle or "Paso interno fallido o MAE no finito."
                    break
                registro["mae_pliegues"].append(error)
            registro.update(estado="fallido" if motivo else "completo", motivo=motivo,
                            mae=None if motivo else mean(registro["mae_pliegues"]))
            vistos[clave] = registro
        ensayos.append(registro)
        return registro["mae"]

    if busqueda.estrategia == "grilla":
        previstos = min(len(candidatos), busqueda.ensayos)
        for i in range(previstos):
            if perf_counter() - inicio >= presupuesto:
                break
            evaluar(i)
    else:
        import optuna

        previstos = busqueda.ensayos
        estudio = optuna.create_study(direction="minimize", pruner=optuna.pruners.NopPruner(),
                                       sampler=optuna.samplers.TPESampler(seed=busqueda.semilla, n_startup_trials=5))

        def objetivo(trial):
            indice = trial.suggest_categorical("candidato", list(range(len(candidatos))))
            puntuacion = evaluar(indice)
            if puntuacion is None:
                raise ValueError("Candidato sin cobertura interna completa.")
            return puntuacion

        if presupuesto > 0:
            estudio.optimize(objetivo, n_trials=previstos, timeout=presupuesto, n_jobs=1, catch=(ValueError,))
    diagnostico = {"ensayos": ensayos, "previstos": previstos, "pliegues": len(pliegues),
                   "segundos": perf_counter() - inicio, "limite_segundos": busqueda.segundos,
                   "estrategia": busqueda.estrategia, "semilla": busqueda.semilla,
                   "interrumpido": len(ensayos) < previstos}
    completos = [r for r in ensayos if r["estado"] == "completo"]
    if not completos:
        raise ErrorBusqueda("La búsqueda no produjo candidatos con cobertura interna completa.", diagnostico)
    ganador = min(completos, key=lambda r: (r["mae"], r["indice"]))
    ventanas = tuple((p.observado.index[0].isoformat(), p.observado.index[-1].isoformat()) for p in pliegues)
    return ganador["parametros"], ganador["mae"], ventanas, diagnostico
