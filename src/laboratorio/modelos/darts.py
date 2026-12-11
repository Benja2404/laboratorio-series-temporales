"""Adaptador de suavizamiento exponencial mediante Darts."""

from collections.abc import Mapping

import pandas as pd

from laboratorio.modelos.contrato import CapacidadesModelo, ValorParametro


class SuavizamientoExponencial:
    capacidades = CapacidadesModelo(fit_required=True, dependencias=("darts",))

    def fit(
        self,
        entrenamiento: pd.DataFrame,
        *,
        objetivo: str,
        parametros: Mapping[str, ValorParametro],
    ) -> None:
        from darts import TimeSeries
        from darts.models import ExponentialSmoothing
        from darts.utils.utils import ModelMode, SeasonalityMode

        if len(entrenamiento) < 3:
            raise ValueError("Darts necesita al menos tres observaciones de entrenamiento.")
        serie = entrenamiento[objetivo].copy()
        serie.index = serie.index.tz_convert("UTC").tz_localize(None)
        frecuencia = pd.infer_freq(serie.index)
        if frecuencia is None:
            raise ValueError("Darts necesita un historial con frecuencia regular.")

        tendencia = ModelMode.ADDITIVE if parametros["tendencia"] else ModelMode.NONE
        modelo = ExponentialSmoothing(trend=tendencia, seasonal=SeasonalityMode.NONE)
        self.modelo = modelo.fit(TimeSeries.from_series(serie, freq=frecuencia))

    def predict(
        self,
        contexto: pd.DataFrame,
        *,
        objetivo: str,
        fechas_futuras: pd.DatetimeIndex,
        parametros: Mapping[str, ValorParametro],
        exogenas_futuras: pd.DataFrame | None = None,
    ) -> pd.Series:
        pronostico = self.modelo.predict(len(fechas_futuras))
        fechas = fechas_futuras.tz_convert("UTC").tz_localize(None)
        if len(pronostico) != len(fechas) or not (pronostico.time_index == fechas).all():
            raise ValueError("Las fechas de prueba deben continuar la frecuencia del historial.")
        return pd.Series(pronostico.univariate_values(), index=fechas_futuras, name=objetivo)
