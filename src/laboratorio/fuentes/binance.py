"""Fuente local de las velas BTCUSDT aprobadas en T01."""

from hashlib import sha256
from io import BytesIO
from pathlib import Path
from zipfile import BadZipFile, ZipFile

import pandas as pd

from laboratorio.fuentes.lectura import ErrorLectura, LecturaTabla, OpcionesLectura, leer_tabla

RUTA_BTCUSDT_T01 = Path("data/binance-vision/btcusdt-1d-2025-11_2026-10")
SHA256_MANIFIESTO_T01 = "f0e8756324deeaa63bfe86a7b3dd170a12027b50d15302c72c110608fef91508"
COLUMNAS_VELAS = (
    "fecha", "open", "high", "low", "close", "volume", "fecha_cierre", "amount",
    "operaciones", "volumen_compras", "monto_compras", "ignorar",
)


def calendario_btcusdt_t01() -> pd.DatetimeIndex:
    return pd.date_range("2025-11-01", "2026-10-31", freq="D", tz="UTC")


def leer_btcusdt_t01(directorio: Path) -> LecturaTabla:
    """Verifica los originales y concatena sus CSV en orden, en memoria."""
    try:
        manifiesto = (directorio / "SHA256SUMS").read_bytes()
        if sha256(manifiesto).hexdigest() != SHA256_MANIFIESTO_T01:
            raise ErrorLectura("SHA256SUMS no coincide con el manifiesto de BTCUSDT aprobado en T01.")

        meses = []
        for linea in manifiesto.decode("ascii").splitlines():
            esperado, nombre = linea.split()
            contenido = (directorio / nombre).read_bytes()
            if sha256(contenido).hexdigest() != esperado:
                raise ErrorLectura(f"{nombre} no coincide con su SHA-256 de T01.")
            with ZipFile(BytesIO(contenido)) as archivo:
                meses.append(archivo.read(f"{Path(nombre).stem}.csv").rstrip(b"\r\n"))
    except (OSError, BadZipFile, KeyError) as error:
        raise ErrorLectura(f"No se pudieron leer los archivos locales de BTCUSDT. {error}") from error

    return leer_tabla(
        b"\n".join(meses) + b"\n", "csv", OpcionesLectura(columnas_sin_encabezado=COLUMNAS_VELAS),
        nombre="BTCUSDT · Binance Vision Spot · T01",
    )
