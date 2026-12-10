"""Métricas de pronóstico sobre observaciones y fechas coincidentes."""

from dataclasses import dataclass
from math import sqrt

import numpy as np
import pandas as pd
from pandas.api.types import is_integer_dtype

from laboratorio.fuentes.preparacion import validar_indice_temporal, validar_objetivo_numerico


@dataclass(frozen=True, slots=True)
class MetricasPronostico:
    mae: float
    rmse: float


def calcular_metricas(observado: pd.Series, pronostico: pd.Series) -> MetricasPronostico:
    """Calcula MAE y RMSE en escala original, después de comprobar la alineación exacta."""
    if not isinstance(observado, pd.Series) or not isinstance(pronostico, pd.Series):
        raise ValueError("Las observaciones y los pronósticos deben ser series fechadas de pandas.")
    if observado.empty or pronostico.empty:
        raise ValueError("Se necesita al menos una observación y su pronóstico.")
    if len(observado) != len(pronostico):
        raise ValueError("La cantidad de pronósticos debe coincidir con el horizonte.")

    fechas = validar_indice_temporal(observado.index)
    if not fechas.equals(validar_indice_temporal(pronostico.index)):
        raise ValueError("Las fechas pronosticadas deben coincidir exactamente con las fechas de prueba.")
    validar_objetivo_numerico(observado)
    validar_objetivo_numerico(pronostico)

    # Restar enteros antes de convertirlos a float evita perder diferencias pequeñas con valores grandes.
    tipo = object if is_integer_dtype(observado.dtype) and is_integer_dtype(pronostico.dtype) else np.float64
    try:
        with np.errstate(over="raise", invalid="raise"):
            errores = np.abs(observado.to_numpy(dtype=tipo) - pronostico.to_numpy(dtype=tipo)).astype(np.float64)
    except (FloatingPointError, OverflowError) as error:
        raise ValueError("La diferencia entre los valores excede el rango numérico para evaluar.") from error

    mayor = float(errores.max())
    if mayor == 0:
        return MetricasPronostico(0.0, 0.0)
    # Evaluar sobre magnitudes proporcionales evita desbordar al elevar los errores al cuadrado.
    relativos = errores / mayor
    return MetricasPronostico(float(relativos.mean()) * mayor, sqrt(float(np.square(relativos).mean())) * mayor)
