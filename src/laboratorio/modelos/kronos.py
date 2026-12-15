"""Adaptador de Kronos-mini para inferencia del cierre con velas históricas."""

from collections.abc import Iterable, Mapping
from hashlib import sha256
import json
from pathlib import Path

import numpy as np
import pandas as pd

from laboratorio.fuentes.preparacion import validar_indice_temporal
from laboratorio.modelos.aleatoriedad import usar_semilla
from laboratorio.modelos.contrato import CapacidadesModelo, ValorParametro


RUTA_KRONOS = Path(__file__).resolve().parents[3] / "data" / "modelos" / "kronos-mini"
CAMPOS_VELA = ("open", "high", "low", "close", "volume", "amount")
HUELLAS_KRONOS = {
    "mini/config.json": "70daca2cb11e3a979dd6b8ac12ee08e2aace877acf28f5b8dfb4fe5609736201",
    "mini/model.safetensors": "a7d5f37e2e9fbd9891f7d7d4f72574512dd1f704fee14223e0a8cd0fbf54197c",
    "tokenizador/config.json": "0b30a443affb03e05a876a083857de9164f899feb7b4d261da02c485c9a3e3b6",
    "tokenizador/model.safetensors": "b97ec46b3b72160509e289183eaf7bdf5f0dac5bb9b49522f6d46638a99a8717",
}


def archivos_faltantes_kronos() -> tuple[str, ...]:
    return tuple(nombre for nombre in HUELLAS_KRONOS if not (RUTA_KRONOS / nombre).is_file())


def columnas_kronos(columnas: Iterable[str], objetivo: str) -> tuple[str, ...]:
    """Resuelve los nombres del archivo en el orden OHLC, volumen y monto."""
    if objetivo.strip().casefold() != "close":
        raise ValueError("Kronos-mini requiere seleccionar Close como variable objetivo.")
    disponibles = {campo: [] for campo in CAMPOS_VELA}
    for columna in columnas:
        campo = columna.strip().casefold()
        if campo in disponibles:
            disponibles[campo].append(columna)
    faltan = [campo for campo, nombres in disponibles.items() if not nombres]
    if faltan:
        raise ValueError(f"Kronos-mini requiere las columnas {', '.join(faltan)}.")
    if any(len(nombres) > 1 for nombres in disponibles.values()):
        raise ValueError("Kronos-mini requiere un único nombre por campo de la vela.")
    return tuple(nombres[0] for nombres in disponibles.values())


def _leer_archivo(nombre: str) -> bytes:
    try:
        datos = (RUTA_KRONOS / nombre).read_bytes()
    except OSError as error:
        raise ValueError(f"No se pudo leer el archivo de Kronos-mini {nombre}. Consulta el README.") from error
    if sha256(datos).hexdigest() != HUELLAS_KRONOS[nombre]:
        raise ValueError(f"El SHA-256 de Kronos-mini {nombre} difiere de la revisión oficial.")
    return datos


def _cargar_predictor(ventana_contexto: int):
    from safetensors.torch import load

    from laboratorio.modelos._kronos.kronos import Kronos, KronosPredictor, KronosTokenizer

    modelo = Kronos(**json.loads(_leer_archivo("mini/config.json")))
    modelo.load_state_dict(load(_leer_archivo("mini/model.safetensors")), strict=True)
    tokenizador = KronosTokenizer(**json.loads(_leer_archivo("tokenizador/config.json")))
    tokenizador.load_state_dict(load(_leer_archivo("tokenizador/model.safetensors")), strict=True)
    return KronosPredictor(modelo.eval(), tokenizador.eval(), device="cpu", max_context=ventana_contexto)


class KronosMini:
    capacidades = CapacidadesModelo(
        fit_required=False, exogenous=True, usa_pesos_preentrenados=True,
        dependencias=("torch", "einops", "huggingface_hub", "safetensors", "tqdm"),
    )

    def predict(
        self,
        contexto: pd.DataFrame,
        *,
        objetivo: str,
        fechas_futuras: pd.DatetimeIndex,
        parametros: Mapping[str, ValorParametro],
        exogenas_futuras: pd.DataFrame | None = None,
    ) -> pd.Series:
        columnas = columnas_kronos(contexto.columns, objetivo)
        ventana = int(parametros["ventana_contexto"])
        if not 3 <= ventana <= 512:
            raise ValueError("La ventana de Kronos-mini admite de 3 a 512 velas.")
        if exogenas_futuras is not None:
            raise ValueError("Kronos-mini usa las velas históricas y las fechas de pronóstico.")
        if len(contexto) < 3 or fechas_futuras.empty:
            raise ValueError("Kronos-mini requiere al menos tres velas históricas y una fecha futura.")
        if len(fechas_futuras) > ventana:
            raise ValueError("El horizonte de Kronos-mini debe caber en la ventana máxima de contexto.")

        historial = contexto.loc[:, list(columnas)].tail(ventana).copy()
        historial.columns = list(CAMPOS_VELA)
        historial.index = validar_indice_temporal(historial.index).tz_convert("UTC")
        fechas_utc = validar_indice_temporal(fechas_futuras).tz_convert("UTC")
        fechas = historial.index.append(fechas_utc)
        if fechas_utc[0] <= historial.index[-1] or pd.infer_freq(fechas) is None:
            raise ValueError("Las fechas de pronóstico deben continuar la frecuencia regular de las velas.")
        historial = historial.apply(pd.to_numeric, errors="coerce")
        with np.errstate(over="ignore"):
            valores = historial.to_numpy(dtype=np.float32)
        if not np.isfinite(valores).all():
            raise ValueError("Kronos-mini requiere velas con los seis campos numéricos y finitos.")

        import torch

        with usar_semilla(int(parametros["semilla"])), torch.inference_mode():
            predictor = _cargar_predictor(ventana)
            estimaciones = predictor.predict(
                df=historial, x_timestamp=pd.Series(historial.index), y_timestamp=pd.Series(fechas_utc),
                pred_len=len(fechas_utc), T=1.0, top_k=0, top_p=0.9, sample_count=16, verbose=False,
            )
        if not estimaciones.index.equals(fechas_utc):
            raise ValueError("Kronos-mini devolvió fechas distintas de las solicitadas.")
        return pd.Series(estimaciones["close"].to_numpy(dtype=float), index=fechas_futuras, name=objetivo)
