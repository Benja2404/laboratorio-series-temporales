"""Adaptador de DeepAR de GluonTS para pronósticos puntuales en CPU."""

from collections.abc import Iterator, Mapping
from contextlib import contextmanager
import random
from statistics import mean
from tempfile import TemporaryDirectory
from threading import Lock

import numpy as np
import pandas as pd

from laboratorio.evaluacion.metricas import calcular_metricas
from laboratorio.modelos.contrato import AjusteValidado, CapacidadesModelo, ValorParametro


_rng = Lock()
_CANDIDATOS = ((3, None), (15, None), (30, None), (30, 7))


def ventanas_de_validacion_deepar(filas: int, horizonte: int) -> int:
    """Reserva hasta dos horizontes consecutivos dentro del historial disponible."""
    if horizonte < 1:
        raise ValueError("El horizonte debe ser un entero positivo.")
    minimo_ajuste = max(3, horizonte + 1)
    return max(0, min(2, (filas - minimo_ajuste) // horizonte))


@contextmanager
def _usar_semilla(semilla: int) -> Iterator[None]:
    """Aísla el estado aleatorio de PyTorch, NumPy y Python entre corridas."""
    import torch

    with _rng, torch.random.fork_rng(devices=[]):
        estado_numpy = np.random.get_state()
        estado_python = random.getstate()
        try:
            torch.random.default_generator.manual_seed(semilla)
            np.random.seed(semilla)
            random.seed(semilla)
            yield
        finally:
            np.random.set_state(estado_numpy)
            random.setstate(estado_python)


class DeepAR:
    capacidades = CapacidadesModelo(
        fit_required=True, dependencias=("gluonts", "torch", "lightning"), requiere_horizonte_ajuste=True,
    )

    def fit(
        self,
        entrenamiento: pd.DataFrame,
        *,
        objetivo: str,
        parametros: Mapping[str, ValorParametro],
        horizonte: int,
        rezagos: int | None = None,
    ) -> None:
        from gluonts.dataset.common import ListDataset

        try:
            from gluonts.torch import DeepAREstimator
        except OSError as error:
            if getattr(error, "winerror", None) == 126:
                raise ValueError("PyTorch no pudo cargar una DLL. Verifica el redistribuible de Visual C++ x64.") from error
            raise

        if len(entrenamiento) < max(3, horizonte + 1):
            raise ValueError("DeepAR necesita al menos tres observaciones y un historial mayor que el horizonte.")
        indice = entrenamiento.index.tz_convert("UTC").tz_localize(None)
        frecuencia = pd.infer_freq(indice)
        if frecuencia is None:
            raise ValueError("DeepAR necesita un historial con frecuencia regular.")
        try:
            periodos = indice.to_period()
        except ValueError as error:
            raise ValueError("DeepAR no admite la frecuencia temporal del historial.") from error
        with np.errstate(over="ignore"):
            valores = entrenamiento[objetivo].to_numpy(dtype=np.float32)
        if not np.isfinite(valores).all():
            raise ValueError("DeepAR necesita valores finitos representables con precisión de 32 bits.")

        datos = ListDataset([{"start": periodos[0], "target": valores}], freq=periodos.freqstr)
        semilla = int(parametros["semilla"])
        with _usar_semilla(semilla), TemporaryDirectory(prefix="laboratorio-deepar-") as carpeta:
            estimador = DeepAREstimator(
                freq=periodos.freqstr,
                prediction_length=horizonte,
                hidden_size=int(parametros["neuronas"]),
                lags_seq=list(range(1, rezagos + 1)) if rezagos is not None else None,
                num_batches_per_epoch=10,
                trainer_kwargs={
                    "accelerator": "cpu",
                    "devices": 1,
                    "deterministic": True,
                    "max_epochs": int(parametros["epocas"]),
                    "logger": False,
                    "enable_progress_bar": False,
                    "enable_model_summary": False,
                    "default_root_dir": carpeta,
                },
            )
            self.predictor = estimador.train(datos).to("cpu")
        self.datos = datos
        self.frecuencia = frecuencia
        self.ultimo_periodo = periodos[-1]
        self.ultima_fecha = entrenamiento.index[-1]

    def fit_automatico(
        self, entrenamiento: pd.DataFrame, *, objetivo: str, parametros: Mapping[str, ValorParametro], horizonte: int,
    ) -> AjusteValidado:
        cantidad = ventanas_de_validacion_deepar(len(entrenamiento), horizonte)
        if not cantidad:
            minimo = max(3, horizonte + 1) + horizonte
            raise ValueError(f"El ajuste automático de DeepAR necesita al menos {minimo} observaciones de entrenamiento.")

        primer_inicio = len(entrenamiento) - cantidad * horizonte
        ventanas = [
            (entrenamiento.iloc[:inicio], entrenamiento[objetivo].iloc[inicio:inicio + horizonte])
            for inicio in range(primer_inicio, len(entrenamiento), horizonte)
        ]
        resultados = []
        for epocas, rezagos in _CANDIDATOS:
            candidato = {**parametros, "epocas": epocas}
            errores = []
            for historial, observado in ventanas:
                prueba = DeepAR()
                prueba.fit(historial, objetivo=objetivo, parametros=candidato, horizonte=horizonte, rezagos=rezagos)
                pronostico = prueba.predict(historial, objetivo=objetivo, fechas_futuras=observado.index, parametros=candidato)
                errores.append(calcular_metricas(observado, pronostico).mae)
            resultados.append((mean(errores), epocas, rezagos))

        mae, epocas, rezagos = min(resultados, key=lambda candidato: candidato[0])
        efectivos = {**parametros, "epocas": epocas}
        self.fit(entrenamiento, objetivo=objetivo, parametros=efectivos, horizonte=horizonte, rezagos=rezagos)
        return AjusteValidado(
            tuple({**efectivos, "rezagos_maximos": rezagos}.items()),
            mae,
            tuple((validacion.index[0].isoformat(), validacion.index[-1].isoformat()) for _, validacion in ventanas),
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
        esperadas = pd.date_range(
            start=self.ultima_fecha, freq=self.frecuencia, periods=len(fechas_futuras) + 1,
        )[1:]
        if len(fechas_futuras) != self.predictor.prediction_length or not (esperadas == fechas_futuras).all():
            raise ValueError("Las fechas de prueba deben continuar la frecuencia y el horizonte usados por DeepAR.")

        with _usar_semilla(int(parametros["semilla"])):
            pronostico = next(self.predictor.predict(self.datos))
        if pronostico.start_date != self.ultimo_periodo + 1:
            raise ValueError("DeepAR generó el pronóstico para un origen distinto al esperado.")
        return pd.Series(pronostico.quantile("0.5"), index=fechas_futuras, name=objetivo, dtype=float)
