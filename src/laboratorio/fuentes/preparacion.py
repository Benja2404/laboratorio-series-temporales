"""Partición temporal y rezagos construidos a partir del entrenamiento."""

from dataclasses import dataclass
from warnings import catch_warnings, filterwarnings

import pandas as pd
from pandas.api.types import is_bool_dtype, is_complex_dtype, is_integer_dtype, is_numeric_dtype


def frecuencia_inferida(fechas: pd.DatetimeIndex) -> str | None:
    """Normaliza la frecuencia entre las versiones de pandas de ambos perfiles."""
    with catch_warnings():
        filterwarnings("ignore", message="A future version of pandas will return a BaseOffset.*")
        frecuencia = fechas.inferred_freq
    return getattr(frecuencia, "freqstr", frecuencia)


@dataclass(frozen=True, slots=True)
class ParticionTemporal:
    entrenamiento: pd.DataFrame
    observado: pd.Series
    corte: pd.Timestamp

    @property
    def fechas_futuras(self) -> pd.DatetimeIndex:
        """Fechas del horizonte para el adaptador, separadas de los valores reales."""
        return pd.DatetimeIndex(self.observado.index)


def particionar_serie(
    tabla: pd.DataFrame,
    *,
    columna_fecha: str,
    columna_objetivo: str,
    horizonte: int,
    corte: pd.Timestamp | None = None,
    columnas_contexto: tuple[str, ...] = (),
) -> ParticionTemporal:
    """Parte una tabla validada y ordenada. El corte incluye su observación."""
    if type(horizonte) is not int or horizonte < 1:
        raise ValueError("El horizonte debe ser un entero positivo.")

    columnas = (columna_objetivo, *columnas_contexto)
    if columna_fecha in columnas or len(set(columnas)) != len(columnas):
        raise ValueError("Selecciona columnas distintas para la fecha, el objetivo y el contexto.")
    if not tabla.columns.is_unique:
        raise ValueError("La tabla debe tener nombres de columna únicos.")
    faltantes = [columna for columna in (columna_fecha, *columnas) if columna not in tabla.columns]
    if faltantes:
        raise ValueError(f"Faltan las columnas declaradas ({', '.join(faltantes)}).")

    fechas = validar_indice_temporal(pd.Index(tabla[columna_fecha])).tz_convert("UTC")
    objetivo = tabla[columna_objetivo]
    validar_objetivo_numerico(objetivo)

    inicio_prueba = len(fechas) - horizonte
    if corte is not None:
        if not isinstance(corte, pd.Timestamp) or corte.tz is None:
            raise ValueError("El corte debe ser un timestamp con zona horaria.")
        try:
            inicio_prueba = int(fechas.get_loc(corte.tz_convert("UTC"))) + 1
        except KeyError as error:
            raise ValueError("El corte debe coincidir con una fecha de la serie.") from error

    fin_prueba = inicio_prueba + horizonte
    if inicio_prueba < 1 or fin_prueba > len(fechas):
        raise ValueError("Se necesita historial de entrenamiento y todo el horizonte posterior al corte.")

    entrenamiento = tabla.iloc[:inicio_prueba].loc[:, list(columnas)].copy()
    entrenamiento.index = fechas[:inicio_prueba]
    observado = objetivo.iloc[inicio_prueba:fin_prueba].copy()
    observado.index = fechas[inicio_prueba:fin_prueba]
    return ParticionTemporal(entrenamiento, observado, fechas[inicio_prueba - 1])


def construir_rezagos(
    entrenamiento: pd.Series, *, rezagos: int,
) -> tuple[pd.DataFrame, pd.Series]:
    """Alinea cada objetivo de entrenamiento con sus p observaciones anteriores."""
    if type(rezagos) is not int or rezagos < 1:
        raise ValueError("Los rezagos deben ser un entero positivo.")
    if len(entrenamiento) <= rezagos:
        raise ValueError("El entrenamiento debe tener más observaciones que rezagos.")

    validar_indice_temporal(entrenamiento.index)
    validar_objetivo_numerico(entrenamiento)
    # El tipo entero anulable conserva la precisión con los huecos iniciales de shift.
    serie = entrenamiento.convert_dtypes() if is_integer_dtype(entrenamiento.dtype) else entrenamiento
    matriz = pd.DataFrame({f"rezago_{paso}": serie.shift(paso) for paso in range(1, rezagos + 1)})
    return matriz.iloc[rezagos:].copy(), entrenamiento.iloc[rezagos:].copy()


def validar_indice_temporal(indice: pd.Index) -> pd.DatetimeIndex:
    if not isinstance(indice, pd.DatetimeIndex) or indice.tz is None:
        raise ValueError("Las fechas deben estar convertidas y tener zona horaria.")
    if indice.hasnans or not indice.is_unique or not indice.is_monotonic_increasing:
        raise ValueError("Las fechas deben ser válidas, únicas y estar en orden cronológico.")
    return indice


def validar_objetivo_numerico(objetivo: pd.Series) -> None:
    tipo = objetivo.dtype
    if not is_numeric_dtype(tipo) or is_bool_dtype(tipo) or is_complex_dtype(tipo):
        raise ValueError("La columna objetivo debe contener números reales.")
    if objetivo.isna().any() or not objetivo.between(float("-inf"), float("inf"), inclusive="neither").all():
        raise ValueError("La columna objetivo debe contener valores finitos.")
