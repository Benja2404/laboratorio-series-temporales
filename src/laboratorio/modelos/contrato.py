"""Interfaz de los adaptadores de pronóstico registrados en el laboratorio."""

from collections.abc import Mapping
from dataclasses import dataclass
from typing import ClassVar, Literal, Protocol

import pandas as pd

type ValorParametro = bool | int | float | str | None


@dataclass(frozen=True, slots=True)
class EnsayoOptuna:
    numero: int
    rezagos: int
    mae: float | None
    mae_por_ventana: tuple[float, ...]
    estado: Literal["complete", "failed"] = "complete"
    motivo: str | None = None


@dataclass(frozen=True, slots=True)
class CandidatoDeepAR:
    epocas: int
    rezagos_maximos: int | None
    mae_por_ventana: tuple[float, ...]
    diagnostico_por_ventana: tuple[dict, ...]


@dataclass(frozen=True, slots=True)
class AjusteValidado:
    parametros: tuple[tuple[str, ValorParametro], ...]
    mae_validacion: float
    ventanas_utc: tuple[tuple[str, str], ...]
    ensayos_optuna: tuple[EnsayoOptuna, ...] = ()
    candidatos_deepar: tuple[CandidatoDeepAR, ...] = ()


@dataclass(frozen=True, slots=True)
class CapacidadesModelo:
    fit_required: bool
    exogenous: bool = False
    dependencias: tuple[str, ...] = ()
    requiere_horizonte_ajuste: bool = False
    usa_pesos_preentrenados: bool = False


class AdaptadorModelo(Protocol):
    capacidades: ClassVar[CapacidadesModelo]

    def predict(
        self,
        contexto: pd.DataFrame,
        *,
        objetivo: str,
        fechas_futuras: pd.DatetimeIndex,
        parametros: Mapping[str, ValorParametro],
        exogenas_futuras: pd.DataFrame | None = None,
    ) -> pd.Series:
        """Pronostica desde el historial disponible al corte, indexado por fecha.

        El horizonte es la longitud de fechas_futuras. Devuelve un valor finito por
        cada fecha, en el mismo orden. Las exógenas futuras deben conocerse al corte.
        """
        ...


class AdaptadorEntrenable(AdaptadorModelo, Protocol):
    def fit(
        self,
        entrenamiento: pd.DataFrame,
        *,
        objetivo: str,
        parametros: Mapping[str, ValorParametro],
    ) -> None:
        """Ajusta una instancia con la partición de entrenamiento indexada por fecha."""
        ...


class AdaptadorEntrenableConHorizonte(AdaptadorModelo, Protocol):
    def fit(
        self,
        entrenamiento: pd.DataFrame,
        *,
        objetivo: str,
        parametros: Mapping[str, ValorParametro],
        horizonte: int,
    ) -> None: ...
