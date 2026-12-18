"""Sugerencias de formato y variables a partir de una muestra tabular."""

import re

import pandas as pd

from laboratorio.fuentes.validacion import UnidadFecha, convertir_fechas

FORMATOS_FECHA = {
    "ISO 8601": "ISO8601",
    "DD/MM/AAAA": "%d/%m/%Y",
    "MM/DD/AAAA": "%m/%d/%Y",
    "AAAA/MM/DD": "%Y/%m/%d",
}
PATRONES_FECHA = {
    "ISO8601": r"\d{4}-\d{2}-\d{2}(?:[T ].+)?",
    "%d/%m/%Y": r"\d{1,2}/\d{1,2}/\d{4}",
    "%m/%d/%Y": r"\d{1,2}/\d{1,2}/\d{4}",
    "%Y/%m/%d": r"\d{4}/\d{1,2}/\d{1,2}",
}
NOMBRES_FECHA = (
    "fecha", "date", "datetime", "timestamp", "time", "fecha_hora", "fecha_utc", "open_time", "fecha_epoch", "timestamp_ms",
)
NOMBRES_OBJETIVO = ("close", "cierre", "objetivo", "target", "valor", "value", "y")
PATRON_NUMERO = re.compile(r"[+-]?(?:\d+(?:[.,]\d+)?|[.,]\d+)(?:[eE][+-]?\d+)?")
LONGITUDES_EPOCH: dict[int, UnidadFecha] = {10: "s", 13: "ms", 16: "us", 19: "ns"}


def formatos_fecha_probables(serie: pd.Series) -> tuple[str, ...]:
    """Devuelve los formatos que explican más fechas, incluido un posible empate."""
    valores = serie.dropna().astype("string").str.strip()
    valores = valores[valores.ne("")]
    puntajes = {}
    for formato, patron in PATRONES_FECHA.items():
        coincidencias = valores[valores.str.fullmatch(patron)]
        if not coincidencias.empty:
            puntaje = convertir_fechas(coincidencias, formato, None).notna().sum()
            if puntaje and puntaje * 2 >= len(valores):
                puntajes[formato] = puntaje
    if not puntajes:
        return ()
    mejor = max(puntajes.values())
    return tuple(formato for formato, puntaje in puntajes.items() if puntaje == mejor)


def unidad_epoch_probable(serie: pd.Series) -> UnidadFecha | None:
    valores = serie.dropna().astype("string").str.strip()
    if valores.empty or not valores.str.fullmatch(r"\d+").all():
        return None
    longitudes = valores.str.len().unique()
    if len(longitudes) == 1:
        return LONGITUDES_EPOCH.get(longitudes[0])
    return None


def simbolos_decimales(muestra: pd.DataFrame) -> set[str]:
    simbolos = set()
    for valor in muestra.to_numpy().flat:
        texto = str(valor).strip()
        if PATRON_NUMERO.fullmatch(texto):
            simbolos.update(simbolo for simbolo in (".", ",") if simbolo in texto)
    return simbolos


def columna_numerica(serie: pd.Series) -> bool:
    valores = serie.dropna().astype("string").str.strip()
    valores = valores[valores.ne("")]
    return not valores.empty and bool(valores.str.fullmatch(PATRON_NUMERO).all())


def tiene_encabezado(muestra: pd.DataFrame) -> bool:
    """Conserva la primera fila como dato cuando ya tiene fecha y medición."""
    if muestra.empty:
        return True
    primera = muestra.iloc[:1]
    fechas = [columna for columna in primera if formatos_fecha_probables(primera[columna])]
    if not fechas:
        return True
    return not any(columna not in fechas and columna_numerica(primera[columna]) for columna in primera)


def contiene_serie_temporal(muestra: pd.DataFrame) -> bool:
    """Comprueba si la muestra tiene una columna de fechas y otra numérica."""
    datos = muestra.iloc[1:] if tiene_encabezado(muestra) else muestra
    fechas = {columna for columna in datos if formatos_fecha_probables(datos[columna])}
    return bool(fechas) and any(columna not in fechas and columna_numerica(datos[columna]) for columna in datos)


def primera_hoja_de_serie(hojas: dict[str, pd.DataFrame]) -> str:
    """Prioriza la primera hoja con una columna temporal y otra numérica."""
    for nombre, muestra in hojas.items():
        if contiene_serie_temporal(muestra):
            return nombre
    return next(iter(hojas))
