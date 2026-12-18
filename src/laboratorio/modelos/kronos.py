"""Adaptador de Kronos-mini para pronosticar precios con velas históricas."""

from collections.abc import Iterable, Mapping
from hashlib import sha256
import json
from pathlib import Path
from time import perf_counter

import numpy as np
import pandas as pd

from laboratorio.fuentes.preparacion import validar_indice_temporal
from laboratorio.modelos.aleatoriedad import usar_semilla
from laboratorio.modelos.contrato import CapacidadesModelo, ValorParametro


RUTA_KRONOS = Path(__file__).resolve().parents[3] / "data" / "modelos" / "kronos-mini"
CAMPOS_PRECIO = ("open", "high", "low", "close")
CAMPOS_VELA = (*CAMPOS_PRECIO, "volume", "amount")
HUELLAS_KRONOS = {
    "mini/config.json": "70daca2cb11e3a979dd6b8ac12ee08e2aace877acf28f5b8dfb4fe5609736201",
    "mini/model.safetensors": "a7d5f37e2e9fbd9891f7d7d4f72574512dd1f704fee14223e0a8cd0fbf54197c",
    "tokenizador/config.json": "0b30a443affb03e05a876a083857de9164f899feb7b4d261da02c485c9a3e3b6",
    "tokenizador/model.safetensors": "b97ec46b3b72160509e289183eaf7bdf5f0dac5bb9b49522f6d46638a99a8717",
}


def archivos_faltantes_kronos() -> tuple[str, ...]:
    return tuple(nombre for nombre in HUELLAS_KRONOS if not (RUTA_KRONOS / nombre).is_file())


def columnas_kronos(columnas: Iterable[str], objetivo: str) -> tuple[str, ...]:
    """Resuelve las columnas cuando la ejecución no registra una asignación."""
    disponibles = {campo: [] for campo in CAMPOS_VELA}
    for columna in columnas:
        campo = columna.strip().casefold()
        if campo in disponibles:
            disponibles[campo].append(columna)
    faltan = [campo for campo in CAMPOS_PRECIO if not disponibles[campo]]
    if faltan:
        raise ValueError(
            "Requiere datos de apertura, máximo, mínimo y cierre por período. "
            f"Faltan las columnas {', '.join(faltan)}."
        )
    if any(len(nombres) > 1 for nombres in disponibles.values()):
        raise ValueError("Requiere un único nombre por campo de la vela.")
    if objetivo.strip().casefold() != "close":
        raise ValueError(f"Selecciona la columna de cierre ({disponibles['close'][0]}) como variable objetivo.")
    return tuple(nombres[0] for nombres in disponibles.values() if nombres)


def validar_asignacion_kronos(asignacion: Mapping[str, str], columnas: Iterable[str], objetivo: str) -> str:
    """Valida los campos elegidos y devuelve el campo que se debe pronosticar."""
    if set(CAMPOS_PRECIO) - asignacion.keys():
        raise ValueError("Asigna las columnas de apertura, máximo, mínimo y cierre de Kronos-mini.")
    if asignacion.keys() - set(CAMPOS_VELA) or set(asignacion.values()) - set(columnas):
        raise ValueError("La asignación de Kronos-mini contiene campos o columnas desconocidos.")
    if len(set(asignacion.values())) != len(asignacion):
        raise ValueError("Asigna una columna distinta a cada campo de Kronos-mini.")
    campo_objetivo = next((campo for campo in CAMPOS_PRECIO if asignacion[campo] == objetivo), None)
    if campo_objetivo is None:
        raise ValueError("La variable objetivo debe corresponder a apertura, máximo, mínimo o cierre.")
    return campo_objetivo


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
        columnas_asignadas: Mapping[str, str] | None = None,
    ) -> pd.Series:
        if columnas_asignadas is None:
            columnas = columnas_kronos(contexto.columns, objetivo)
            asignacion = {columna.strip().casefold(): columna for columna in columnas}
            campo_objetivo = "close"
        else:
            asignacion = columnas_asignadas
            campo_objetivo = validar_asignacion_kronos(asignacion, contexto.columns, objetivo)
        ventana = int(parametros["ventana_contexto"])
        if not 3 <= ventana <= 512:
            raise ValueError("La ventana de Kronos-mini admite de 3 a 512 velas.")
        if exogenas_futuras is not None:
            raise ValueError("Kronos-mini usa las velas históricas y las fechas de pronóstico.")
        if len(contexto) < 3 or fechas_futuras.empty:
            raise ValueError("Kronos-mini requiere al menos tres velas históricas y una fecha futura.")
        if len(fechas_futuras) > ventana:
            raise ValueError("El horizonte de Kronos-mini debe caber en la ventana máxima de contexto.")

        historial = contexto.loc[:, list(asignacion.values())].tail(ventana).copy()
        historial.columns = list(asignacion)
        if "amount" in historial and "volume" not in historial:
            # Conserva el monto observado al aplicar el valor por defecto del volumen.
            historial["volume"] = 0.0
        historial.index = validar_indice_temporal(historial.index).tz_convert("UTC")
        fechas_utc = validar_indice_temporal(fechas_futuras).tz_convert("UTC")
        fechas = historial.index.append(fechas_utc)
        if fechas_utc[0] <= historial.index[-1] or pd.infer_freq(fechas) is None:
            raise ValueError("Las fechas de pronóstico deben continuar la frecuencia regular de las velas.")
        historial = historial.apply(pd.to_numeric, errors="coerce")
        with np.errstate(over="ignore"):
            valores = historial.to_numpy(dtype=np.float32)
        if not np.isfinite(valores).all():
            raise ValueError("Kronos-mini requiere valores numéricos y finitos en los campos de la vela.")
        if columnas_asignadas is not None:
            precios = historial.loc[:, list(CAMPOS_PRECIO)]
            if (precios.min(axis=1) < historial["low"]).any() or (precios.max(axis=1) > historial["high"]).any():
                raise ValueError("Revisa la asignación de precios. El mínimo y el máximo deben contener la apertura y el cierre.")

        import torch

        trayectorias = int(parametros.get("trayectorias", 16))
        if not 1 <= trayectorias <= 64:
            raise ValueError("Kronos-mini admite entre 1 y 64 trayectorias.")
        with usar_semilla(int(parametros["semilla"])), torch.inference_mode():
            inicio_carga = perf_counter()
            predictor = _cargar_predictor(ventana)
            self.diagnostico_laboratorio = {
                "contexto_solicitado": ventana, "observaciones_reales": len(historial),
                "observaciones_truncadas": len(contexto) - len(historial), "trayectorias": trayectorias,
                "campo_pronosticado": campo_objetivo, "mapeo": dict(asignacion),
                "carga_pesos_segundos": perf_counter() - inicio_carga, "sha256_archivos": dict(HUELLAS_KRONOS),
            }
            estimaciones = predictor.predict(
                df=historial, x_timestamp=pd.Series(historial.index), y_timestamp=pd.Series(fechas_utc),
                pred_len=len(fechas_utc), T=1.0, top_k=0, top_p=0.9, sample_count=trayectorias, verbose=False,
            )
        if not estimaciones.index.equals(fechas_utc):
            raise ValueError("Kronos-mini devolvió fechas distintas de las solicitadas.")
        return pd.Series(estimaciones[campo_objetivo].to_numpy(dtype=float), index=fechas_futuras, name=objetivo)
