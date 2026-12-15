"""Catálogo de manifiestos vinculados a clases registradas en Python."""

from collections import Counter
from collections.abc import Mapping
from dataclasses import dataclass
from importlib.util import find_spec
from pathlib import Path

from laboratorio.modelos.contrato import AdaptadorModelo, CapacidadesModelo
from laboratorio.modelos.darts import ID_ADAPTADOR_DARTS, adaptador_darts, normalizar_modelo_darts
from laboratorio.modelos.kronos import KronosMini, archivos_faltantes_kronos
from laboratorio.modelos.manifiesto import ManifiestoModelo, leer_manifiesto
from laboratorio.modelos.paquetes import (
    CARPETA_PAQUETES, NOMBRE_ADAPTADOR, cargar_adaptador, pesos_del_paquete, rutas_manifiestos,
)
from laboratorio.modelos.registro import ADAPTADORES


@dataclass(frozen=True, slots=True)
class ModeloCatalogado:
    manifiesto: ManifiestoModelo
    adaptador: type[AdaptadorModelo] | None
    capacidades: CapacidadesModelo | None = None
    motivo: str | None = None
    ruta_pesos: Path | None = None
    es_base: bool = False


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
    """Relee los manifiestos y resuelve sus adaptadores incorporados y locales."""
    registro = ADAPTADORES if adaptadores is None else adaptadores
    leidos = []
    incidencias = []
    for ruta in rutas_manifiestos(directorio):
        try:
            leidos.append((ruta, leer_manifiesto(ruta)))
        except (OSError, ValueError) as error:
            incidencias.append(IncidenciaCatalogo(ruta.relative_to(directorio).as_posix(), str(error)))

    repeticiones = Counter(manifiesto.id for _, manifiesto in leidos)
    paquetes = {}
    errores = {}
    if adaptadores is None:
        externos = [entrada for entrada in leidos if entrada[0].parent.parent == directorio / CARPETA_PAQUETES]
        repeticiones_adaptador = Counter(manifiesto.id_adaptador for _, manifiesto in externos)
        for ruta, manifiesto in externos:
            identificador = manifiesto.id_adaptador
            if identificador in registro or repeticiones[manifiesto.id] > 1 or repeticiones_adaptador[identificador] > 1:
                incidencias.append(IncidenciaCatalogo(
                    ruta.relative_to(directorio).as_posix(), f"El paquete tiene un identificador en conflicto ({identificador}).",
                ))
                continue
            try:
                ruta_pesos = pesos_del_paquete(ruta.parent)
                clase = cargar_adaptador(ruta.parent / NOMBRE_ADAPTADOR)
            except (Exception, SystemExit) as error:
                errores[identificador] = f"No se pudo cargar el adaptador: {error}"
            else:
                paquetes[identificador] = (clase, ruta_pesos)

    modelos = []
    for ruta, manifiesto in sorted(leidos, key=lambda entrada: entrada[1].id):
        if repeticiones[manifiesto.id] > 1:
            incidencias.append(IncidenciaCatalogo(
                ruta.relative_to(directorio).as_posix(), f"Identificador duplicado ({manifiesto.id}).",
            ))
            continue
        identificador = manifiesto.id_adaptador
        es_paquete = ruta.parent.parent == directorio / CARPETA_PAQUETES
        if adaptadores is None and (manifiesto.origen is not None or identificador == ID_ADAPTADOR_DARTS):
            try:
                manifiesto = normalizar_modelo_darts(manifiesto)
                clase = adaptador_darts(manifiesto.origen)
            except (OSError, ValueError) as error:
                modelos.append(ModeloCatalogado(manifiesto, None, motivo=str(error)))
            else:
                modelos.append(_vincular_adaptador(manifiesto, clase))
            continue
        if identificador in errores:
            modelos.append(ModeloCatalogado(manifiesto, None, motivo=errores[identificador]))
            continue
        if es_paquete and adaptadores is None and identificador not in paquetes:
            continue
        clase, pesos = paquetes.get(identificador, (registro.get(identificador), None))
        es_base = es_paquete or (identificador in registro and manifiesto.id == identificador)
        modelos.append(_vincular_adaptador(
            manifiesto, clase, pesos, es_base=es_base,
        ))
    return CatalogoModelos(tuple(modelos), tuple(incidencias))


def _vincular_adaptador(
    manifiesto: ManifiestoModelo, adaptador: type[AdaptadorModelo] | None,
    ruta_pesos: Path | None = None, *, es_base: bool = False,
) -> ModeloCatalogado:
    if adaptador is None:
        return ModeloCatalogado(manifiesto, None, motivo=f"Adaptador sin registrar ({manifiesto.id_adaptador}).")

    capacidades = getattr(adaptador, "capacidades", None)
    if not isinstance(capacidades, CapacidadesModelo):
        return ModeloCatalogado(manifiesto, None, motivo="El adaptador debe declarar sus capacidades.")
    if ruta_pesos is not None and not capacidades.usa_pesos_preentrenados:
        return ModeloCatalogado(manifiesto, None, capacidades, "El adaptador debe declarar que utiliza pesos preentrenados.")
    faltantes = [dependencia for dependencia in capacidades.dependencias if not _disponible(dependencia)]
    if faltantes:
        motivo = f"Dependencias no instaladas ({', '.join(faltantes)})."
        return ModeloCatalogado(manifiesto, None, capacidades, motivo)
    if adaptador is KronosMini and archivos_faltantes_kronos():
        motivo = "Faltan los archivos del predictor o del tokenizador en data/modelos/kronos-mini. Consulta el README."
        return ModeloCatalogado(manifiesto, None, capacidades, motivo)

    if not callable(getattr(adaptador, "predict", None)):
        return ModeloCatalogado(manifiesto, None, capacidades, "El adaptador debe implementar predict.")
    if capacidades.fit_required and not callable(getattr(adaptador, "fit", None)):
        return ModeloCatalogado(manifiesto, None, capacidades, "El adaptador de ajuste debe implementar fit.")
    return ModeloCatalogado(manifiesto, adaptador, capacidades, ruta_pesos=ruta_pesos, es_base=es_base)


def _disponible(modulo: str) -> bool:
    try:
        return find_spec(modulo) is not None
    except (ModuleNotFoundError, ValueError):
        return False
