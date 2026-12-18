"""Adaptadores disponibles para los manifiestos mantenidos en el repositorio."""

from collections.abc import Mapping
from types import MappingProxyType

from laboratorio.modelos.contrato import AdaptadorModelo
from laboratorio.modelos.darts import RecurrenteDarts, SuavizamientoExponencial
from laboratorio.modelos.deepar import DeepAR
from laboratorio.modelos.kronos import KronosMini
from laboratorio.modelos.referencia import AutorregresionLineal, Deriva, Naive, NaiveEstacional
from laboratorio.modelos.sarima import SARIMA
from laboratorio.modelos.tabulares import ARRidge, MLPTemporal, RegresorTemporal, XGBoostTemporal
from laboratorio.modelos.timesfm import TimesFM

ADAPTADORES: Mapping[str, type[AdaptadorModelo]] = MappingProxyType({
    "naive": Naive,
    "naive_estacional": NaiveEstacional,
    "deriva": Deriva,
    "ar_lineal": AutorregresionLineal,
    "ar_ridge": ARRidge,
    "ridge_variables": RegresorTemporal,
    "sarima_escalar": SARIMA,
    "xgboost_temporal": XGBoostTemporal,
    "mlp_temporal": MLPTemporal,
    "recurrente_darts": RecurrenteDarts,
    "suavizamiento_darts": SuavizamientoExponencial,
    "deepar_gluonts": DeepAR,
    "kronos_mini": KronosMini,
    "timesfm_2_5": TimesFM,
})
