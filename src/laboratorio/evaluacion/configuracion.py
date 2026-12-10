"""Selección confirmada para una comparación temporal."""

from dataclasses import dataclass
from typing import Literal

import pandas as pd

from laboratorio.fuentes.lectura import OpcionesLectura
from laboratorio.fuentes.validacion import UnidadFecha
from laboratorio.modelos.contrato import ValorParametro
from laboratorio.modelos.manifiesto import ManifiestoModelo

type FuenteExperimento = Literal["archivo", "btcusdt_t01"]


@dataclass(frozen=True, slots=True)
class ModeloConfigurado:
    manifiesto: ManifiestoModelo
    parametros: tuple[tuple[str, ValorParametro], ...]


@dataclass(frozen=True, slots=True)
class ConfiguracionExperimento:
    fuente: FuenteExperimento
    nombre: str | None
    sha256: str
    formato: str
    opciones_lectura: OpcionesLectura
    columna_fecha: str
    formato_fecha: str
    unidad_fecha: UnidadFecha | None
    columna_objetivo: str
    columnas_contexto: tuple[str, ...]
    corte_utc: pd.Timestamp
    horizonte: int
    modelos: tuple[ModeloConfigurado, ...]
