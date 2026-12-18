"""Validación de esquema y calendario de una serie temporal."""

from dataclasses import dataclass
from typing import Literal
from zoneinfo import ZoneInfo

import pandas as pd
from pandas.api.types import is_bool_dtype, is_complex_dtype

from laboratorio.fuentes.preparacion import frecuencia_inferida

type UnidadFecha = Literal["s", "ms", "us", "ns"]


@dataclass(frozen=True, slots=True)
class Incidencia:
    codigo: str
    mensaje: str
    cantidad: int
    ejemplos: tuple[str, ...] = ()


@dataclass(frozen=True, slots=True)
class ValidacionSerie:
    tabla: pd.DataFrame | None
    filas: int
    incidencias: tuple[Incidencia, ...] = ()
    reordenada: bool = False
    calendario_verificado: bool = False
    filas_omitidas: int = 0


def validar_serie(
    tabla: pd.DataFrame,
    *,
    columna_fecha: str,
    columna_objetivo: str,
    formato_fecha: str = "ISO8601",
    unidad_fecha: UnidadFecha | None = None,
    zona_horaria: str = "UTC",
    calendario: pd.DatetimeIndex | None = None,
    usar_tramo_regular: bool = False,
) -> ValidacionSerie:
    """Devuelve una copia ordenada en UTC si el esquema y el calendario son válidos."""
    if tabla.empty:
        return ValidacionSerie(None, len(tabla), (Incidencia("tabla_vacia", "La tabla está vacía.", 0),))
    if not tabla.columns.is_unique:
        return ValidacionSerie(None, len(tabla), (Incidencia(
            "columnas_duplicadas", "Los nombres de columna deben ser únicos.",
            int(tabla.columns.duplicated().sum()),
        ),))
    if columna_fecha == columna_objetivo:
        return ValidacionSerie(None, len(tabla), (Incidencia(
            "seleccion_invalida", "La fecha y el objetivo deben provenir de columnas distintas.", 1,
        ),))
    faltan = [columna for columna in (columna_fecha, columna_objetivo) if columna not in tabla.columns]
    if faltan:
        return ValidacionSerie(None, len(tabla), (Incidencia(
            "columnas_ausentes", f"Columnas ausentes ({', '.join(faltan)}).", len(faltan),
        ),))

    fechas = convertir_fechas(tabla[columna_fecha], formato_fecha, unidad_fecha, zona_horaria)
    objetivo = pd.to_numeric(tabla[columna_objetivo], errors="coerce")
    fechas_invalidas = fechas.isna()
    if is_bool_dtype(objetivo.dtype) or is_complex_dtype(objetivo.dtype):
        objetivo_invalido = pd.Series(True, index=objetivo.index)
    else:
        objetivo_invalido = ~(objetivo.notna() & objetivo.between(float("-inf"), float("inf"), inclusive="neither"))
    fechas_presentes = pd.DatetimeIndex(fechas.dropna())
    duplicadas = fechas_presentes[fechas_presentes.duplicated()]
    incidencias = [
        Incidencia("fechas_invalidas", "Hay fechas vacías o inválidas.",
                   int(fechas_invalidas.sum()), _filas_de_ejemplo(fechas_invalidas)),
        Incidencia("objetivo_invalido", "Hay valores objetivo sin un número finito.",
                   int(objetivo_invalido.sum()), _filas_de_ejemplo(objetivo_invalido)),
        Incidencia("fechas_duplicadas", "Hay observaciones con la misma fecha.",
                   len(duplicadas), _fechas_de_ejemplo(duplicadas.unique())),
    ]
    if calendario is not None:
        incidencias.extend(_validar_calendario(fechas_presentes, calendario))

    errores = tuple(incidencia for incidencia in incidencias if incidencia.cantidad)
    recuperable = usar_tramo_regular and calendario is None and all(e.codigo == "objetivo_invalido" for e in errores)
    if errores and not recuperable:
        return ValidacionSerie(None, len(tabla), errores, calendario_verificado=calendario is not None)

    ordenada = tabla.copy()
    ordenada[columna_fecha] = fechas
    ordenada[columna_objetivo] = objetivo
    reordenada = not fechas.is_monotonic_increasing
    orden = fechas.argsort()
    ordenada = ordenada.iloc[orden].reset_index(drop=True)
    if recuperable:
        tramo = _tramo_regular_reciente(pd.DatetimeIndex(ordenada[columna_fecha]), ~objetivo_invalido.iloc[orden])
        if tramo is None:
            return ValidacionSerie(None, len(tabla), (*errores, Incidencia(
                "tramo_regular_insuficiente", "Se necesitan al menos tres mediciones consecutivas con frecuencia regular.", 1,
            )))
        ordenada = ordenada.iloc[tramo].reset_index(drop=True)
    return ValidacionSerie(
        ordenada, len(tabla), reordenada=reordenada, calendario_verificado=calendario is not None,
        filas_omitidas=len(tabla) - len(ordenada),
    )


def _tramo_regular_reciente(fechas: pd.DatetimeIndex, objetivo_valido: pd.Series) -> slice | None:
    validos = objetivo_valido.to_numpy(dtype=bool, na_value=False)
    posiciones = validos.nonzero()[0]
    if len(posiciones) < 3:
        return None
    fin = int(posiciones[-1]) + 1
    frecuencia = frecuencia_inferida(fechas)
    if frecuencia is None:
        # Usa una ventana reciente si el calendario completo contiene huecos.
        frecuencia = next((f for n in (32, 8, 3) if (f := frecuencia_inferida(fechas[max(0, fin - n):fin]))), None)
    if frecuencia is None:
        return None

    paso = pd.tseries.frequencies.to_offset(frecuencia)
    inicio = fin - 1
    while inicio > 0 and validos[inicio - 1] and fechas[inicio] - paso == fechas[inicio - 1]:
        inicio -= 1
    return slice(inicio, fin) if fin - inicio >= 3 else None


def convertir_fechas(
    columna: pd.Series,
    formato: str,
    unidad: UnidadFecha | None,
    zona_horaria: str = "UTC",
) -> pd.Series:
    """Interpreta fechas con el formato indicado y las convierte a UTC."""
    if unidad is not None:
        instantes = pd.to_numeric(columna, errors="coerce", dtype_backend="numpy_nullable")
        return pd.to_datetime(instantes, unit=unidad, errors="coerce", utc=True)

    texto = columna.astype("string")
    if zona_horaria == "UTC":
        return pd.to_datetime(texto, format=formato, errors="coerce", utc=True)

    fechas = pd.to_datetime(texto, format=formato, errors="coerce")
    if fechas.dt.tz is None:
        fechas = fechas.dt.tz_localize(ZoneInfo(zona_horaria), ambiguous="NaT", nonexistent="NaT")
    return fechas.dt.tz_convert("UTC")


def _validar_calendario(
    fechas: pd.DatetimeIndex, calendario: pd.DatetimeIndex,
) -> tuple[Incidencia, Incidencia]:
    if calendario.tz is None or calendario.hasnans or not calendario.is_unique:
        raise ValueError("El calendario debe tener zona horaria y fechas válidas y únicas.")
    esperadas = calendario.tz_convert("UTC")
    faltantes = esperadas.difference(fechas)
    sobrantes = fechas.difference(esperadas)
    return (
        Incidencia("fechas_faltantes", "Faltan fechas del calendario esperado.",
                   len(faltantes), _fechas_de_ejemplo(faltantes)),
        Incidencia("fuera_calendario", "Hay fechas fuera del calendario esperado.",
                   len(sobrantes), _fechas_de_ejemplo(sobrantes)),
    )


def _filas_de_ejemplo(mascara: pd.Series) -> tuple[str, ...]:
    """Identifica hasta cinco filas de datos, numeradas desde uno."""
    posiciones = mascara.to_numpy(dtype=bool, na_value=False).nonzero()[0]
    return tuple(str(posicion + 1) for posicion in posiciones[:5])


def _fechas_de_ejemplo(fechas: pd.DatetimeIndex) -> tuple[str, ...]:
    return tuple(fecha.isoformat() for fecha in fechas[:5])
