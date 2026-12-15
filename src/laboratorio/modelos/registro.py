"""Adaptadores disponibles para los manifiestos mantenidos en el repositorio."""

from collections.abc import Mapping
from types import MappingProxyType

from laboratorio.modelos.contrato import AdaptadorModelo
from laboratorio.modelos.darts import SuavizamientoExponencial
from laboratorio.modelos.deepar import DeepAR
from laboratorio.modelos.kronos import KronosMini
from laboratorio.modelos.referencia import AutorregresionLineal, Naive
from laboratorio.modelos.timesfm import TimesFM

ADAPTADORES: Mapping[str, type[AdaptadorModelo]] = MappingProxyType({
    "naive": Naive,
    "ar_lineal": AutorregresionLineal,
    "suavizamiento_darts": SuavizamientoExponencial,
    "deepar_gluonts": DeepAR,
    "kronos_mini": KronosMini,
    "timesfm_2_5": TimesFM,
})
