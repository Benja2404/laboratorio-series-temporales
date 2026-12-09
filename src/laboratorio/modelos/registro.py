"""Adaptadores disponibles para los manifiestos mantenidos en el repositorio."""

from collections.abc import Mapping
from types import MappingProxyType

from laboratorio.modelos.contrato import AdaptadorModelo
from laboratorio.modelos.referencia import AutorregresionLineal, Naive

ADAPTADORES: Mapping[str, type[AdaptadorModelo]] = MappingProxyType({
    "naive": Naive,
    "ar_lineal": AutorregresionLineal,
})
