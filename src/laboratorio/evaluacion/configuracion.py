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
class ConfiguracionOptuna:
    estrategia: Literal["grilla", "tpe"]
    max_rezagos: int
    ensayos: int | None = None
    semilla: int = 42

    def __post_init__(self) -> None:
        if self.estrategia not in ("grilla", "tpe"):
            raise ValueError("Elige grilla o TPE para la búsqueda con Optuna.")
        if type(self.max_rezagos) is not int or self.max_rezagos < 1:
            raise ValueError("El máximo de rezagos debe ser un entero positivo.")
        if type(self.semilla) is not int or not 0 <= self.semilla < 2**32:
            raise ValueError("La semilla de Optuna debe ser un entero de 32 bits sin signo.")
        if self.estrategia == "grilla" and self.ensayos is not None:
            raise ValueError("La grilla evalúa todos los rezagos del rango seleccionado.")
        if self.estrategia == "tpe" and (type(self.ensayos) is not int or self.ensayos < 1):
            raise ValueError("El número de ensayos de TPE debe ser un entero positivo.")


@dataclass(frozen=True, slots=True)
class ModeloConfigurado:
    manifiesto: ManifiestoModelo
    parametros: tuple[tuple[str, ValorParametro], ...]
    ajuste_automatico: bool = False
    optuna: ConfiguracionOptuna | None = None

    def __post_init__(self) -> None:
        if type(self.ajuste_automatico) is not bool:
            raise ValueError("El ajuste automático debe ser verdadero o falso.")
        if self.optuna is not None and (not isinstance(self.optuna, ConfiguracionOptuna) or self.ajuste_automatico):
            raise ValueError("Elige un solo método de ajuste válido para el modelo.")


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
