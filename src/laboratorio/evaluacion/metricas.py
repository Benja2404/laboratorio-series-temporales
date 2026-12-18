"""Métricas de pronóstico sobre observaciones y fechas coincidentes."""

from dataclasses import dataclass
from fractions import Fraction
from math import isfinite, sqrt

import numpy as np
import pandas as pd
from pandas.api.types import is_integer_dtype

from laboratorio.fuentes.preparacion import validar_indice_temporal, validar_objetivo_numerico

POLITICA_ACIERTO = "relativo-decimal-v2"
POLITICA_ACIERTO_HISTORICA = "relativo-binario-v1"
TOLERANCIA_PREDETERMINADA_PCT = 10.0
TOLERANCIA_HISTORICA_PCT = 1.0

@dataclass(frozen=True, slots=True)
class MetricasPronostico:
    mae: float
    rmse: float


@dataclass(frozen=True, slots=True)
class AciertosPronostico:
    error_absoluto: pd.Series
    error_porcentual: pd.Series
    dentro_de_tolerancia: pd.Series

    @property
    def aciertos(self) -> int:
        return int(self.dentro_de_tolerancia.sum())

    @property
    def total(self) -> int:
        return len(self.dentro_de_tolerancia)

    @property
    def porcentaje(self) -> float:
        return 100 * self.aciertos / self.total


def _errores_absolutos(observado: pd.Series, pronostico: pd.Series) -> np.ndarray:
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
            return np.abs(observado.to_numpy(dtype=tipo) - pronostico.to_numpy(dtype=tipo)).astype(np.float64)
    except (FloatingPointError, OverflowError) as error:
        raise ValueError("La diferencia entre los valores excede el rango numérico para evaluar.") from error


def calcular_metricas(observado: pd.Series, pronostico: pd.Series) -> MetricasPronostico:
    """Calcula MAE y RMSE en escala original, después de comprobar la alineación exacta."""
    return resumir_errores_absolutos(_errores_absolutos(observado, pronostico))


def resumir_errores_absolutos(errores: np.ndarray) -> MetricasPronostico:
    mayor = float(errores.max())
    if mayor == 0:
        return MetricasPronostico(0.0, 0.0)
    # Evaluar sobre magnitudes proporcionales evita desbordar al elevar los errores al cuadrado.
    relativos = errores / mayor
    return MetricasPronostico(float(relativos.mean()) * mayor, sqrt(float(np.square(relativos).mean())) * mayor)


def validar_tolerancia_porcentual(tolerancia: object) -> float:
    if type(tolerancia) not in {int, float}:
        raise ValueError("La tolerancia debe ser un porcentaje numérico.")
    try:
        porcentaje = float(tolerancia)
    except OverflowError as error:
        raise ValueError("La tolerancia debe ser un porcentaje finito.") from error
    if not isfinite(porcentaje) or porcentaje < 0:
        raise ValueError("La tolerancia debe ser un porcentaje finito mayor o igual a cero.")
    return porcentaje


def calcular_aciertos(observado: pd.Series, pronostico: pd.Series, tolerancia_pct: float) -> AciertosPronostico:
    """Cuenta pronósticos dentro del margen relativo a la magnitud del valor observado."""
    tolerancia = validar_tolerancia_porcentual(tolerancia_pct)
    errores = _errores_absolutos(observado, pronostico)
    magnitud = np.abs(observado.to_numpy(dtype=np.float64))
    relativos = np.full(len(errores), np.inf)
    son_cero = magnitud == 0
    with np.errstate(over="ignore", under="ignore"):
        np.divide(errores, magnitud, out=relativos, where=~son_cero)
        porcentuales = relativos * 100
    porcentuales[son_cero] = np.nan
    margen = Fraction(str(tolerancia)) / 100
    # Convertir cada dato por separado conserva su representación decimal y los enteros exactos.
    dentro = []
    for valor_real, valor_predicho in zip(observado.array, pronostico.array, strict=True):
        real, predicho = Fraction(str(valor_real)), Fraction(str(valor_predicho))
        dentro.append(abs(real - predicho) <= margen * abs(real))
    return AciertosPronostico(
        pd.Series(errores, index=observado.index),
        pd.Series(porcentuales, index=observado.index),
        pd.Series(dentro, index=observado.index),
    )
