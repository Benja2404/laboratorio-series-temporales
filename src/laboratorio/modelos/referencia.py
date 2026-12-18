"""Adaptadores univariados de referencia para el protocolo del laboratorio."""

from collections import deque
from collections.abc import Mapping
from dataclasses import dataclass
from math import isfinite

import numpy as np
import pandas as pd
from numpy.typing import NDArray

from laboratorio.fuentes.preparacion import (
    construir_rezagos,
    frecuencia_inferida,
    validar_indice_temporal,
    validar_objetivo_numerico,
)
from laboratorio.modelos.contrato import CapacidadesModelo, ValorParametro


class Naive:
    capacidades = CapacidadesModelo(fit_required=False)

    def predict(
        self,
        contexto: pd.DataFrame,
        *,
        objetivo: str,
        fechas_futuras: pd.DatetimeIndex,
        parametros: Mapping[str, ValorParametro],
        exogenas_futuras: pd.DataFrame | None = None,
    ) -> pd.Series:
        if parametros:
            raise ValueError("Naive no usa parámetros ajustables.")
        historial = _preparar_pronostico(contexto, objetivo, fechas_futuras, exogenas_futuras)
        return pd.Series(historial.iat[-1], index=fechas_futuras, name=objetivo, dtype=historial.dtype)


class NaiveEstacional:
    capacidades = CapacidadesModelo(fit_required=False)

    def predict(
        self, contexto: pd.DataFrame, *, objetivo: str, fechas_futuras: pd.DatetimeIndex,
        parametros: Mapping[str, ValorParametro], exogenas_futuras: pd.DataFrame | None = None,
    ) -> pd.Series:
        historial = _preparar_pronostico(contexto, objetivo, fechas_futuras, exogenas_futuras)
        periodo = parametros.get("periodo")
        if type(periodo) is not int or periodo < 2 or len(historial) < 2 * periodo:
            raise ValueError("Naive estacional requiere un período de al menos dos y dos ciclos completos.")
        eje = historial.index.append(fechas_futuras)
        if frecuencia_inferida(eje) is None:
            raise ValueError("Naive estacional exige un calendario regular.")
        ciclo = historial.iloc[-periodo:].tolist()
        return pd.Series([ciclo[h % periodo] for h in range(len(fechas_futuras))],
                         index=fechas_futuras, name=objetivo, dtype=historial.dtype)


class Deriva:
    capacidades = CapacidadesModelo(fit_required=False)

    def predict(
        self, contexto: pd.DataFrame, *, objetivo: str, fechas_futuras: pd.DatetimeIndex,
        parametros: Mapping[str, ValorParametro], exogenas_futuras: pd.DataFrame | None = None,
    ) -> pd.Series:
        historial = _preparar_pronostico(contexto, objetivo, fechas_futuras, exogenas_futuras)
        if parametros or len(historial) < 2:
            raise ValueError("Deriva usa al menos dos observaciones y no tiene parámetros.")
        anterior, ultimo = historial.iloc[[0, -1]].tolist()
        pendiente = (ultimo - anterior) / (len(historial) - 1)
        return pd.Series([ultimo + h * pendiente for h in range(1, len(fechas_futuras) + 1)],
                         index=fechas_futuras, name=objetivo)


@dataclass(frozen=True, slots=True)
class _AjusteLineal:
    objetivo: str
    corte: pd.Timestamp
    intercepto: float
    coeficientes: NDArray[np.float64]


class AutorregresionLineal:
    capacidades = CapacidadesModelo(fit_required=True)

    def __init__(self) -> None:
        self._ajuste: _AjusteLineal | None = None

    def fit(
        self,
        entrenamiento: pd.DataFrame,
        *,
        objetivo: str,
        parametros: Mapping[str, ValorParametro],
    ) -> None:
        self._ajuste = None
        serie = _seleccionar_objetivo(entrenamiento, objetivo)
        rezagos = validar_historial_autorregresivo(len(serie), parametros)

        entradas, respuestas = construir_rezagos(serie, rezagos=rezagos)
        x = entradas.to_numpy(dtype=np.float64)
        y = respuestas.to_numpy(dtype=np.float64)
        try:
            with np.errstate(over="raise", invalid="raise"):
                media_x = x.mean(axis=0)
                media_y = y.mean()
                # Centrar las entradas permite resolver las pendientes y recuperar el intercepto.
                coeficientes, _, _, _ = np.linalg.lstsq(x - media_x, y - media_y, rcond=None)
                intercepto = float(media_y - media_x @ coeficientes)
        except (FloatingPointError, np.linalg.LinAlgError) as error:
            raise ValueError("No se pudo resolver el ajuste autorregresivo.") from error
        if not isfinite(intercepto) or not np.isfinite(coeficientes).all():
            raise ValueError("El ajuste autorregresivo produjo coeficientes no finitos.")

        self._ajuste = _AjusteLineal(objetivo, serie.index[-1], intercepto, coeficientes)

    def predict(
        self,
        contexto: pd.DataFrame,
        *,
        objetivo: str,
        fechas_futuras: pd.DatetimeIndex,
        parametros: Mapping[str, ValorParametro],
        exogenas_futuras: pd.DataFrame | None = None,
    ) -> pd.Series:
        ajuste = self._ajuste
        if ajuste is None:
            raise ValueError("Ajusta la autorregresión antes de pronosticar.")
        rezagos = _rezagos(parametros)
        if objetivo != ajuste.objetivo or rezagos != len(ajuste.coeficientes):
            raise ValueError("El objetivo y los rezagos deben coincidir con los del ajuste.")

        historial = _preparar_pronostico(contexto, objetivo, fechas_futuras, exogenas_futuras)
        if len(historial) < rezagos:
            raise ValueError("El contexto no contiene suficientes observaciones para los rezagos.")
        if historial.index[-1] < ajuste.corte:
            raise ValueError("El origen del pronóstico es anterior al corte de entrenamiento.")

        ventana = deque(reversed(historial.iloc[-rezagos:].to_numpy(dtype=np.float64)), maxlen=rezagos)
        valores = []
        with np.errstate(over="ignore", invalid="ignore"):
            for _ in fechas_futuras:
                prediccion = float(ajuste.intercepto + ajuste.coeficientes @ np.asarray(ventana))
                if not isfinite(prediccion):
                    raise ValueError("La autorregresión produjo un pronóstico no finito.")
                valores.append(prediccion)
                ventana.appendleft(prediccion)
        return pd.Series(valores, index=fechas_futuras, name=objetivo, dtype=float)


def validar_historial_autorregresivo(filas: int, parametros: Mapping[str, ValorParametro]) -> int:
    """Comprueba el mínimo necesario para ajustar p pendientes y un intercepto."""
    rezagos = _rezagos(parametros)
    minimo = 2 * rezagos + 1
    if filas < minimo:
        raise ValueError(f"AR({rezagos}) requiere al menos {minimo} observaciones de entrenamiento.")
    return rezagos


def _rezagos(parametros: Mapping[str, ValorParametro]) -> int:
    if parametros.keys() != {"rezagos"}:
        raise ValueError("La autorregresión requiere el parámetro 'rezagos'.")
    rezagos = parametros["rezagos"]
    if type(rezagos) is not int or rezagos < 1:
        raise ValueError("Los rezagos deben ser un entero positivo.")
    return rezagos


def _seleccionar_objetivo(tabla: pd.DataFrame, objetivo: str) -> pd.Series:
    if tabla.empty or not tabla.columns.is_unique or objetivo not in tabla.columns:
        raise ValueError("El historial debe contener una columna objetivo única y al menos una observación.")
    return tabla[objetivo]


def _preparar_pronostico(
    contexto: pd.DataFrame,
    objetivo: str,
    fechas_futuras: pd.DatetimeIndex,
    exogenas_futuras: pd.DataFrame | None,
) -> pd.Series:
    if exogenas_futuras is not None:
        raise ValueError("Los modelos de referencia son univariados y no admiten exógenas futuras.")
    historial = _seleccionar_objetivo(contexto, objetivo)
    fechas_historial = validar_indice_temporal(historial.index)
    validar_objetivo_numerico(historial)
    if fechas_futuras.empty:
        raise ValueError("El horizonte debe contener al menos una fecha futura.")
    horizonte = validar_indice_temporal(fechas_futuras)
    if horizonte[0] <= fechas_historial[-1]:
        raise ValueError("Las fechas de pronóstico deben ser posteriores al origen.")
    return historial
