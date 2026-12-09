"""Catálogo de manifiestos vinculados a clases registradas en Python."""

from collections import Counter
from collections.abc import Mapping
from dataclasses import dataclass
from importlib.util import find_spec
from pathlib import Path

from laboratorio.modelos.contrato import AdaptadorModelo, CapacidadesModelo
from laboratorio.modelos.manifiesto import ManifiestoModelo, leer_manifiesto
from laboratorio.modelos.registro import ADAPTADORES


@dataclass(frozen=True, slots=True)
class ModeloCatalogado:
    manifiesto: ManifiestoModelo
    adaptador: type[AdaptadorModelo] | None
    capacidades: CapacidadesModelo | None = None
    motivo: str | None = None


@dataclass(frozen=True, slots=True)
class IncidenciaCatalogo:
    archivo: str
    mensaje: str


@dataclass(frozen=True, slots=True)
class CatalogoModelos:
    modelos: tuple[ModeloCatalogado, ...]
    incidencias: tuple[IncidenciaCatalogo, ...]


def cargar_catalogo(
    directorio: Path, adaptadores: Mapping[str, type[AdaptadorModelo]] | None = None,
) -> CatalogoModelos:
    """Relee los JSON del directorio y resuelve los adaptadores contra el registro dado."""
    registro = ADAPTADORES if adaptadores is None else adaptadores
    leidos = []
    incidencias = []
    for ruta in sorted(directorio.iterdir(), key=lambda archivo: archivo.name):
        if ruta.suffix.lower() != ".json" or not ruta.is_file():
            continue
        try:
            leidos.append((ruta, leer_manifiesto(ruta)))
        except (OSError, ValueError) as error:
            incidencias.append(IncidenciaCatalogo(ruta.name, str(error)))

    repeticiones = Counter(manifiesto.id for _, manifiesto in leidos)
    modelos = []
    for ruta, manifiesto in sorted(leidos, key=lambda entrada: entrada[1].id):
        if repeticiones[manifiesto.id] > 1:
            incidencias.append(IncidenciaCatalogo(ruta.name, f"Identificador duplicado ({manifiesto.id})."))
            continue
        modelos.append(_vincular_adaptador(manifiesto, registro.get(manifiesto.id_adaptador)))
    return CatalogoModelos(tuple(modelos), tuple(incidencias))


def _vincular_adaptador(
    manifiesto: ManifiestoModelo, adaptador: type[AdaptadorModelo] | None,
) -> ModeloCatalogado:
    if adaptador is None:
        return ModeloCatalogado(manifiesto, None, motivo=f"Adaptador sin registrar ({manifiesto.id_adaptador}).")

    capacidades = getattr(adaptador, "capacidades", None)
    if not isinstance(capacidades, CapacidadesModelo):
        return ModeloCatalogado(manifiesto, None, motivo="El adaptador debe declarar sus capacidades.")
    faltantes = [dependencia for dependencia in capacidades.dependencias if not _disponible(dependencia)]
    if faltantes:
        motivo = f"Dependencias no instaladas ({', '.join(faltantes)})."
        return ModeloCatalogado(manifiesto, None, capacidades, motivo)

    if not callable(getattr(adaptador, "predict", None)):
        return ModeloCatalogado(manifiesto, None, capacidades, "El adaptador debe implementar predict.")
    if capacidades.fit_required and not callable(getattr(adaptador, "fit", None)):
        return ModeloCatalogado(manifiesto, None, capacidades, "El adaptador de ajuste debe implementar fit.")
    return ModeloCatalogado(manifiesto, adaptador, capacidades)


def _disponible(modulo: str) -> bool:
    try:
        return find_spec(modulo) is not None
    except (ModuleNotFoundError, ValueError):
        return False
