"""Lectores tabulares y metadatos del archivo recibido."""

from dataclasses import dataclass
from hashlib import sha256
from io import BytesIO
from xml.etree.ElementTree import ParseError
from zipfile import BadZipFile

import pandas as pd
from openpyxl.utils.exceptions import InvalidFileException


class ErrorLectura(ValueError):
    """El archivo o las opciones impiden obtener una tabla válida."""


@dataclass(frozen=True, slots=True)
class OpcionesLectura:
    separador: str = ","
    codificacion: str = "utf-8-sig"
    decimal: str = "."
    hoja: str | int = 0
    columnas_sin_encabezado: tuple[str, ...] | None = None


@dataclass(frozen=True, slots=True)
class LecturaTabla:
    tabla: pd.DataFrame
    formato: str
    sha256: str
    opciones: OpcionesLectura
    nombre: str | None


def leer_tabla(
    contenido: bytes,
    formato: str,
    opciones: OpcionesLectura | None = None,
    *,
    nombre: str | None = None,
) -> LecturaTabla:
    """Lee los bytes sin modificarlos. El formato se declara como CSV, TXT o XLSX."""
    formato = formato.lower().removeprefix(".")
    if formato not in {"csv", "txt", "xlsx"}:
        raise ErrorLectura("Formato no admitido. Usa CSV, TXT delimitado o XLSX.")
    if not contenido:
        raise ErrorLectura("El archivo está vacío.")

    opciones = opciones if opciones is not None else OpcionesLectura()
    try:
        if formato == "xlsx":
            tabla = _leer_excel(contenido, opciones)
        else:
            tabla = _leer_delimitado(contenido, opciones)
    except ErrorLectura:
        raise
    except pd.errors.EmptyDataError as error:
        raise ErrorLectura("El archivo está vacío.") from error
    except UnicodeDecodeError as error:
        raise ErrorLectura("El contenido no coincide con la codificación indicada.") from error
    except (ValueError, LookupError, BadZipFile, InvalidFileException, ParseError) as error:
        raise ErrorLectura(f"No se pudo leer el archivo {formato.upper()}. {error}") from error

    if tabla.empty:
        raise ErrorLectura("La tabla debe contener al menos una fila de datos.")
    return LecturaTabla(tabla, formato, sha256(contenido).hexdigest(), opciones, nombre)


def listar_hojas_excel(contenido: bytes) -> tuple[str, ...]:
    """Devuelve las hojas del XLSX sin cargar sus tablas."""
    try:
        with pd.ExcelFile(BytesIO(contenido), engine="openpyxl") as libro:
            return tuple(libro.sheet_names)
    except (ValueError, LookupError, BadZipFile, InvalidFileException, ParseError) as error:
        raise ErrorLectura(f"No se pudo abrir el libro XLSX. {error}") from error


def _leer_delimitado(contenido: bytes, opciones: OpcionesLectura) -> pd.DataFrame:
    if len(opciones.separador) != 1 or opciones.separador == opciones.decimal:
        raise ErrorLectura("El separador debe ser un carácter distinto del decimal.")

    archivo = BytesIO(contenido)
    columnas = opciones.columnas_sin_encabezado
    con_encabezado = columnas is None
    if columnas is None:
        primera_fila = pd.read_csv(
            archivo, sep=opciones.separador, encoding=opciones.codificacion,
            header=None, nrows=1, dtype=str, keep_default_na=False,
        )
        columnas = _nombres_de_encabezado(primera_fila)
        archivo.seek(0)
    _validar_nombres(columnas)

    tabla = pd.read_csv(
        archivo, sep=opciones.separador, encoding=opciones.codificacion,
        decimal=opciones.decimal, header=0 if con_encabezado else None,
    )
    if not isinstance(tabla.index, pd.RangeIndex):
        raise ErrorLectura("Hay filas con más campos que el encabezado del archivo.")
    return _asignar_columnas(tabla, columnas)


def _leer_excel(contenido: bytes, opciones: OpcionesLectura) -> pd.DataFrame:
    with pd.ExcelFile(BytesIO(contenido), engine="openpyxl") as libro:
        columnas = opciones.columnas_sin_encabezado
        con_encabezado = columnas is None
        if columnas is None:
            primera_fila = pd.read_excel(
                libro, sheet_name=opciones.hoja, header=None, nrows=1, dtype=str, keep_default_na=False,
            )
            columnas = _nombres_de_encabezado(primera_fila)
        _validar_nombres(columnas)
        tabla = pd.read_excel(
            libro, sheet_name=opciones.hoja, header=0 if con_encabezado else None, decimal=opciones.decimal,
        )
    return _asignar_columnas(tabla, columnas)


def _nombres_de_encabezado(primera_fila: pd.DataFrame) -> tuple[str, ...]:
    if primera_fila.empty:
        raise ErrorLectura("No se encontró un encabezado en la tabla.")
    return tuple(primera_fila.iloc[0])


def _validar_nombres(columnas: tuple[str, ...]) -> None:
    nombres = tuple(columna.strip() for columna in columnas)
    if not nombres or any(not nombre for nombre in nombres):
        raise ErrorLectura("Todas las columnas deben tener un nombre.")
    if len(set(nombres)) != len(nombres):
        raise ErrorLectura("Hay nombres de columnas duplicados.")


def _asignar_columnas(tabla: pd.DataFrame, columnas: tuple[str, ...]) -> pd.DataFrame:
    if len(tabla.columns) != len(columnas):
        raise ErrorLectura("La cantidad de campos no coincide con las columnas declaradas.")
    tabla.columns = list(columnas)
    return tabla
