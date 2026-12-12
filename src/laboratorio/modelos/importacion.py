"""Conversión de configuraciones tabulares a manifiestos JSON del catálogo."""

from collections.abc import Mapping
from csv import Error as ErrorCSV, reader
from dataclasses import replace
from hashlib import sha256
from io import BytesIO, StringIO
import json
from os import link
from pathlib import Path
import re
from tempfile import NamedTemporaryFile
from xml.etree.ElementTree import ParseError
from zipfile import BadZipFile

from openpyxl import load_workbook
from openpyxl.utils.exceptions import InvalidFileException

from laboratorio.fuentes.lectura import ErrorLectura, detectar_codificacion, detectar_separador
from laboratorio.modelos.darts import ID_ADAPTADOR_DARTS, preparar_modelo_darts
from laboratorio.modelos.manifiesto import (
    ErrorManifiesto, ManifiestoModelo, interpretar_manifiesto, manifiesto_json,
)
from laboratorio.modelos.paquetes import CARPETA_PAQUETES, bloqueo_alta, manifiestos_validos
from laboratorio.modelos.registro import ADAPTADORES


FORMATOS_IMPORTACION = ("txt", "csv", "xlsx")
CAMPOS_MODELO = ("schema_version", "id", "name", "adapter_id")
CAMPOS_PARAMETRO = ("parameter", "type", "default", "min", "max", "options")


def describir_modelo_tabular(contenido: bytes, formato: str) -> ManifiestoModelo:
    return _interpretar_tabla(_leer_filas(contenido, formato))


def importar_modelo(
    contenido: bytes, formato: str, directorio: Path, *, valores: Mapping[str, object] | None = None,
) -> tuple[ManifiestoModelo, Path]:
    """Valida un archivo tabular y publica su JSON sin sobrescribir modelos del catálogo."""
    manifiesto = describir_modelo_tabular(contenido, formato)
    if valores:
        manifiesto = preparar_configuracion(manifiesto, directorio).con_parametros(valores)
    return guardar_configuracion(manifiesto, directorio, prefijo="importado")


def guardar_variante(
    base: ManifiestoModelo, identificador: str, nombre: str, valores: Mapping[str, object], directorio: Path,
    *, prefijo: str = "manual",
) -> tuple[ManifiestoModelo, Path]:
    """Guarda los valores elegidos para el adaptador con los tipos y límites de su manifiesto."""
    manifiesto = replace(base.con_parametros(valores), id=identificador, nombre=nombre)
    return guardar_configuracion(manifiesto, directorio, prefijo=prefijo)


def guardar_configuracion(
    manifiesto: ManifiestoModelo, directorio: Path, *, prefijo: str,
) -> tuple[ManifiestoModelo, Path]:
    manifiesto = interpretar_manifiesto(manifiesto_json(manifiesto))
    nombre = re.sub(r"[^a-zA-Z0-9_-]", "-", manifiesto.id)[:48]
    huella = sha256(manifiesto.id.encode("utf-8")).hexdigest()[:12]
    destino = directorio / f"{prefijo}-{nombre}-{huella}.json"

    with bloqueo_alta:
        existentes = manifiestos_validos(directorio)
        manifiesto = _preparar_configuracion(manifiesto, directorio, existentes)
        manifiesto.validar_parametros()
        if any(existente.id == manifiesto.id for _, existente in existentes):
            raise ErrorManifiesto(f"Ya existe un modelo con el identificador '{manifiesto.id}'.")
        _publicar_json(manifiesto, destino)
    return manifiesto, destino


def preparar_configuracion(manifiesto: ManifiestoModelo, directorio: Path) -> ManifiestoModelo:
    return _preparar_configuracion(manifiesto, directorio, manifiestos_validos(directorio))


def _preparar_configuracion(
    manifiesto: ManifiestoModelo, directorio: Path, existentes: list[tuple[Path, ManifiestoModelo]],
) -> ManifiestoModelo:
    identificador = manifiesto.id_adaptador
    if manifiesto.origen is not None or identificador == ID_ADAPTADOR_DARTS:
        return preparar_modelo_darts(manifiesto)

    incorporado = identificador in ADAPTADORES
    bases = [
        existente for ruta, existente in existentes
        if existente.id_adaptador == identificador
        and (existente.id == identificador and incorporado or ruta.parent.parent == directorio / CARPETA_PAQUETES)
    ]
    if not incorporado and not bases:
        raise ErrorManifiesto(f"El adaptador '{identificador}' no está registrado en el laboratorio.")
    if len(bases) > 1:
        raise ErrorManifiesto(f"Hay más de un manifiesto base para '{identificador}'.")
    return _completar_parametros(manifiesto, bases[0]) if bases else manifiesto


def _completar_parametros(manifiesto: ManifiestoModelo, base: ManifiestoModelo) -> ManifiestoModelo:
    parametros = {parametro.nombre: parametro for parametro in base.parametros}
    for parametro in manifiesto.parametros:
        nombre = parametro.nombre
        original = parametros.get(nombre)
        if original is None:
            raise ErrorManifiesto(f"El adaptador '{base.id_adaptador}' no declara el parámetro '{nombre}'.")
        if original.tipo != parametro.tipo:
            raise ErrorManifiesto(f"El parámetro '{nombre}' del adaptador requiere tipo {original.tipo}.")
        original.validar(parametro.predeterminado)
        if parametro.minimo is not None:
            original.validar(parametro.minimo)
        if parametro.maximo is not None:
            original.validar(parametro.maximo)
        opciones = parametro.opciones
        for opcion in opciones:
            original.validar(opcion)
        parametros[nombre] = replace(
            parametro,
            minimo=parametro.minimo if parametro.minimo is not None else original.minimo,
            maximo=parametro.maximo if parametro.maximo is not None else original.maximo,
        )
    return interpretar_manifiesto(manifiesto_json(replace(manifiesto, parametros=tuple(parametros.values()))))


def _leer_filas(contenido: bytes, formato: str) -> list[list[str]]:
    formato = formato.lower().removeprefix(".")
    if formato not in FORMATOS_IMPORTACION:
        raise ErrorManifiesto("Usa una configuración en TXT delimitado, CSV o XLSX.")
    if not contenido:
        raise ErrorManifiesto("El archivo de configuración está vacío.")

    if formato == "xlsx":
        try:
            libro = load_workbook(BytesIO(contenido), read_only=True, keep_links=False)
            try:
                filas = []
                for fila in libro.worksheets[0].iter_rows():
                    if any(celda.data_type == "f" for celda in fila):
                        raise ErrorManifiesto("La configuración Excel debe contener valores de celda en vez de fórmulas.")
                    filas.append(["" if celda.value is None else str(celda.value) for celda in fila])
                return filas
            finally:
                libro.close()
        except (OSError, LookupError, BadZipFile, InvalidFileException, ParseError) as error:
            raise ErrorManifiesto("No se pudo leer la primera hoja del archivo XLSX.") from error

    codificacion = detectar_codificacion(contenido)
    try:
        separador = detectar_separador(contenido, (",", ";", "\t", "|"), codificacion=codificacion)
    except ErrorLectura as error:
        raise ErrorManifiesto("Revisa que el archivo use un solo delimitador y conserve el encabezado en todas las filas.") from error
    try:
        filas = reader(StringIO(contenido.decode(codificacion), newline=""), delimiter=separador, strict=True)
        return list(filas)
    except (UnicodeError, ErrorCSV) as error:
        raise ErrorManifiesto("No se pudo leer el archivo delimitado. Revisa los separadores y las comillas.") from error


def _interpretar_tabla(filas: list[list[str]]) -> ManifiestoModelo:
    filas = [fila for fila in filas if any(celda.strip() for celda in fila)]
    if len(filas) < 2:
        raise ErrorManifiesto("El archivo debe incluir un encabezado y al menos una fila de configuración.")

    columnas = [celda.strip().lower() for celda in filas[0]]
    while columnas and not columnas[-1]:
        columnas.pop()
    faltan = set(CAMPOS_MODELO) - set(columnas)
    if faltan:
        raise ErrorManifiesto(f"Faltan columnas de modelo ({', '.join(sorted(faltan))}).")
    if len(set(columnas)) != len(columnas) or set(columnas) - set((*CAMPOS_MODELO, *CAMPOS_PARAMETRO)):
        raise ErrorManifiesto("El encabezado contiene columnas repetidas, vacías o desconocidas.")

    datos = {clave: "" for clave in CAMPOS_MODELO}
    parametros = []
    for numero, fila in enumerate(filas[1:], start=2):
        if any(celda.strip() for celda in fila[len(columnas):]):
            raise ErrorManifiesto(f"La fila {numero} contiene valores sin encabezado.")
        celdas = {clave: fila[i] if i < len(fila) else "" for i, clave in enumerate(columnas)}
        for clave in CAMPOS_MODELO:
            valor = celdas[clave].strip()
            if valor and datos[clave] and valor != datos[clave]:
                raise ErrorManifiesto(f"La fila {numero} cambia '{clave}'. Usa un archivo por modelo.")
            datos[clave] = valor or datos[clave]
        if any(celdas.get(clave, "").strip() for clave in CAMPOS_PARAMETRO):
            parametros.append(_parametro(celdas, numero))

    try:
        version = int(datos["schema_version"])
    except ValueError as error:
        raise ErrorManifiesto("La columna 'schema_version' debe indicar la versión 1.") from error
    return interpretar_manifiesto({**datos, "schema_version": version, "parameters": parametros})


def _parametro(celdas: dict[str, str], fila: int) -> dict:
    faltan = {"parameter", "type", "default"} - celdas.keys()
    if faltan:
        raise ErrorManifiesto(f"Faltan columnas de parámetro ({', '.join(sorted(faltan))}).")
    nombre, tipo = celdas["parameter"].strip(), celdas["type"].strip().lower()
    try:
        parametro = {"name": nombre, "type": tipo, "default": _valor(celdas["default"], tipo)}
        for limite in ("min", "max"):
            if valor := celdas.get(limite, "").strip():
                parametro[limite] = _valor(valor, tipo)
        if opciones := celdas.get("options", "").strip():
            parametro["options"] = json.loads(opciones)
    except (ValueError, RecursionError) as error:
        raise ErrorManifiesto(f"Revisa los valores del parámetro '{nombre}' en la fila {fila}. {error}") from error
    return parametro


def _valor(valor: str, tipo: str) -> str | bool | int | float:
    if tipo == "int":
        return int(valor)
    if tipo == "float":
        return float(valor.replace(",", "."))
    if tipo == "bool":
        booleanos = {"true": True, "false": False, "verdadero": True, "falso": False, "1": True, "0": False}
        try:
            return booleanos[valor.strip().lower()]
        except KeyError as error:
            raise ValueError("El valor booleano debe ser verdadero o falso.") from error
    return valor if tipo == "str" else valor.strip()


def _publicar_json(manifiesto: ManifiestoModelo, destino: Path) -> None:
    temporal = None
    try:
        with NamedTemporaryFile(mode="w", encoding="utf-8", dir=destino.parent, suffix=".tmp", delete=False) as archivo:
            temporal = Path(archivo.name)
            json.dump(manifiesto_json(manifiesto), archivo, ensure_ascii=False, indent=2, allow_nan=False)
            archivo.write("\n")
        link(temporal, destino)
    except FileExistsError as error:
        raise ErrorManifiesto(f"Ya existe un archivo para el identificador '{manifiesto.id}'.") from error
    finally:
        if temporal is not None:
            temporal.unlink(missing_ok=True)
