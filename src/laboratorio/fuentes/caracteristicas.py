"""Predictores causales indexados por el último instante observado t."""

from collections.abc import Callable
from dataclasses import dataclass
from typing import Literal

import numpy as np
import pandas as pd

from laboratorio.fuentes.preparacion import validar_indice_temporal, validar_objetivo_numerico


@dataclass(frozen=True, slots=True)
class VariablesTemporales:
    grupo: Literal["F0", "F1", "F2", "F3"]
    frecuencia: Literal["mensual", "diaria"]
    diferencia: bool = False

    def __post_init__(self) -> None:
        if self.grupo not in {"F0", "F1", "F2", "F3"} or self.frecuencia not in {"mensual", "diaria"}:
            raise ValueError("Grupo o frecuencia de variables desconocidos.")

    @property
    def rezagos(self) -> tuple[int, ...]:
        return (0, 1, 2, 3) + (
            ((6, 12) if self.frecuencia == "mensual" else (7, 14, 28)) if self.grupo != "F0" else ()
        )

    @property
    def ventanas(self) -> tuple[int, ...]:
        if self.grupo in {"F0", "F1"}:
            return ()
        return (3, 6, 12) if self.frecuencia == "mensual" else (7, 14, 28)

    @property
    def calentamiento(self) -> int:
        return max(*self.rezagos, *(v - 1 for v in self.ventanas))


@dataclass(frozen=True, slots=True)
class MatrizSupervisada:
    variables: pd.DataFrame
    objetivo: pd.Series
    fecha_objetivo: pd.Series
    informacion_maxima: pd.DatetimeIndex
    descartadas_inicio: int
    descartadas_fin: int


def _variables(serie: pd.Series, plan: VariablesTemporales) -> pd.DataFrame:
    historial = serie.astype(float)
    datos = {f"lag_{lag}": historial.shift(lag) for lag in plan.rezagos}
    for ventana in plan.ventanas:
        estadisticas = historial.rolling(ventana, min_periods=ventana)
        datos[f"media_{ventana}"] = estadisticas.mean()
        datos[f"desv_{ventana}"] = estadisticas.std(ddof=0)
    if plan.ventanas:
        anterior = historial.shift(1)
        diferencia = historial - anterior
        datos["diferencia_1"] = diferencia
        datos["variacion_1"] = diferencia.div(anterior.abs().where(anterior.ne(0))).where(anterior.ne(0), 0.)
        datos["variacion_1_definida"] = anterior.ne(0).astype(float)
    if plan.grupo == "F3":
        indice = historial.index
        posicion, ciclo = (indice.month - 1, 12) if plan.frecuencia == "mensual" else (indice.dayofweek, 7)
        angulo = (2 * np.pi / ciclo) * posicion
        datos["calendario_seno"], datos["calendario_coseno"] = np.sin(angulo), np.cos(angulo)
    return pd.DataFrame(datos, index=historial.index)


def construir_supervisada(serie: pd.Series, plan: VariablesTemporales, *, h: int = 1) -> MatrizSupervisada:
    """Crea x[t] y etiqueta y[t+h] dentro de la serie permitida; no recibe la prueba exterior."""
    if type(h) is not int or h < 1 or len(serie) <= plan.calentamiento + h:
        raise ValueError("El prefijo no cubre el calentamiento y el horizonte de la etiqueta.")
    validar_indice_temporal(serie.index)
    validar_objetivo_numerico(serie)
    inicio = plan.calentamiento
    variables = _variables(serie, plan).iloc[inicio:-h]
    etiquetas = serie.iloc[inicio + h:].astype(float).set_axis(variables.index)
    if plan.diferencia:
        etiquetas = etiquetas - serie.iloc[inicio:-h].astype(float)
    fechas_objetivo = pd.Series(serie.index[inicio + h:], index=variables.index)
    if not np.isfinite(variables.to_numpy()).all() or not np.isfinite(etiquetas.to_numpy()).all():
        raise ValueError("Las variables o la transformación produjeron valores no finitos.")
    return MatrizSupervisada(variables, etiquetas, fechas_objetivo, variables.index, inicio, h)


def pronosticar_recursivo(
    historial: pd.Series, fechas: pd.DatetimeIndex, plan: VariablesTemporales,
    predecir: Callable[[pd.DataFrame], float],
) -> pd.Series:
    """Cada paso realimenta el pronóstico anterior en escala original."""
    validar_indice_temporal(historial.index)
    validar_indice_temporal(fechas)
    validar_objetivo_numerico(historial)
    if len(historial) <= plan.calentamiento or fechas.empty or fechas[0] <= historial.index[-1]:
        raise ValueError("La recursión necesita historia suficiente y fechas posteriores al corte.")
    cola = historial.iloc[-plan.calentamiento - 1:].astype(float)
    salida = []
    for fecha in fechas:
        vector = _variables(cola, plan).iloc[[-1]]
        if not np.isfinite(vector.to_numpy()).all():
            raise ValueError("La recursión generó variables no finitas.")
        prediccion = float(predecir(vector))
        if plan.diferencia:
            prediccion += float(cola.iloc[-1])
        if not np.isfinite(prediccion):
            raise ValueError("La recursión produjo un pronóstico no finito.")
        salida.append(prediccion)
        cola = pd.concat((cola.iloc[1:], pd.Series([prediccion], index=pd.DatetimeIndex([fecha]))))
    return pd.Series(salida, index=fechas, name=historial.name)
