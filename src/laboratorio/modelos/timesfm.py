"""Adaptador del checkpoint oficial de TimesFM 2.5 para inferencia en CPU."""

from collections.abc import Mapping
from hashlib import file_digest
from pathlib import Path
from time import perf_counter

import numpy as np
import pandas as pd

from laboratorio.modelos.contrato import CapacidadesModelo, ValorParametro


RUTA_PESOS = Path("data/modelos/timesfm-2.5/model.safetensors")
SHA256_PESOS = "2f776efe6245e42b24bc4153ffdf61810140210e4bd3b01fb21f7aa779ab6ce8"
LIMITE_PASOS = 16_384
PARCHE_CONTEXTO = 32
PARCHE_HORIZONTE = 128


def dimensiones_timesfm(filas: int, horizonte: int) -> tuple[int, int]:
    max_context = ((filas + PARCHE_CONTEXTO - 1) // PARCHE_CONTEXTO) * PARCHE_CONTEXTO
    max_horizon = ((horizonte + PARCHE_HORIZONTE - 1) // PARCHE_HORIZONTE) * PARCHE_HORIZONTE
    if max_context + max_horizon > LIMITE_PASOS:
        raise ValueError("El contexto y el horizonte de TimesFM superan el límite combinado de 16 384 pasos.")
    return max_context, max_horizon


class TimesFM:
    capacidades = CapacidadesModelo(
        fit_required=False, dependencias=("timesfm", "torch"), usa_pesos_preentrenados=True,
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
        historial = contexto[objetivo].tail(int(parametros["ventana_contexto"]))
        horizonte = len(fechas_futuras)
        if historial.empty or not horizonte:
            raise ValueError("TimesFM necesita al menos una observación histórica y un paso de pronóstico.")

        fechas = contexto.index.append(fechas_futuras)
        if len(fechas) >= 3 and pd.infer_freq(fechas) is None:
            raise ValueError("TimesFM necesita fechas regulares en el historial y el horizonte de prueba.")

        max_context, max_horizon = dimensiones_timesfm(len(historial), horizonte)

        with np.errstate(over="ignore"):
            valores = historial.to_numpy(dtype=np.float32)
        if not np.isfinite(valores).all():
            raise ValueError("TimesFM necesita valores finitos representables en precisión de 32 bits.")

        ruta = Path(__file__).resolve().parents[3] / RUTA_PESOS
        inicio_carga = perf_counter()
        try:
            with ruta.open("rb") as archivo:
                sha256 = file_digest(archivo, "sha256").hexdigest()
        except FileNotFoundError as error:
            raise ValueError(f"Faltan los pesos de TimesFM 2.5 en {RUTA_PESOS.as_posix()}. Consulta el README.") from error
        except OSError as error:
            raise ValueError("No se pudieron leer los pesos de TimesFM 2.5.") from error
        if sha256 != SHA256_PESOS:
            raise ValueError("La huella SHA-256 de los pesos de TimesFM 2.5 no coincide con el checkpoint oficial.")

        import torch
        from timesfm import ForecastConfig, TimesFM_2p5_200M_torch

        modelo = TimesFM_2p5_200M_torch(torch_compile=False)
        modelo.model.device = torch.device("cpu")
        modelo.model.device_count = 1
        modelo.load_checkpoint(str(ruta))
        self.diagnostico_laboratorio = {
            "contexto_solicitado": int(parametros["ventana_contexto"]),
            "observaciones_reales": len(historial),
            "observaciones_truncadas": len(contexto) - len(historial),
            "contexto_compilado": max_context, "horizonte_compilado": max_horizon,
            "carga_pesos_segundos": perf_counter() - inicio_carga, "sha256_pesos": SHA256_PESOS,
        }
        modelo.compile(ForecastConfig(max_context=max_context, max_horizon=max_horizon, normalize_inputs=True))
        puntos, _ = modelo.forecast(horizon=horizonte, inputs=[valores])
        return pd.Series(puntos[0], index=fechas_futuras, name=objetivo, dtype=float)
