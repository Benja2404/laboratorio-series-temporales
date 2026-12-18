"""Adaptador de DeepAR de GluonTS para pronósticos puntuales en CPU."""

from collections.abc import Mapping
from statistics import mean
from tempfile import TemporaryDirectory

import numpy as np
import pandas as pd

from laboratorio.evaluacion.metricas import calcular_metricas
from laboratorio.modelos.aleatoriedad import usar_semilla
from laboratorio.modelos.contrato import AjusteValidado, CandidatoDeepAR, CapacidadesModelo, ValorParametro


_CANDIDATOS = ((3, None), (15, None), (30, None), (30, 7))


def _minimo_ajuste(horizonte: int) -> int:
    if horizonte < 1:
        raise ValueError("El horizonte debe ser un entero positivo.")
    return max(3, horizonte + 1)


def ventanas_de_validacion_deepar(filas: int, horizonte: int) -> int:
    """Reserva hasta dos horizontes consecutivos dentro del historial disponible."""
    return max(0, min(2, (filas - _minimo_ajuste(horizonte)) // horizonte))


def validar_historial_deepar(filas: int, horizonte: int, *, automatico: bool = False) -> None:
    minimo = _minimo_ajuste(horizonte) + (horizonte if automatico else 0)
    if filas < minimo:
        modo = "automático" if automatico else "manual"
        raise ValueError(
            f"El ajuste {modo} de DeepAR requiere al menos {minimo} observaciones de entrenamiento "
            f"para un horizonte de {horizonte}. La ventana actual tiene {filas}. "
            "Reduce el horizonte o elige un corte con más historial."
        )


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
        validar_historial_deepar(len(entrenamiento), horizonte)
        from gluonts.dataset.common import ListDataset
        from gluonts.time_feature import get_lags_for_frequency

        try:
            from gluonts.torch import DeepAREstimator
        except OSError as error:
            if getattr(error, "winerror", None) == 126:
                raise ValueError("PyTorch no pudo cargar una DLL. Verifica el redistribuible de Visual C++ x64.") from error
            raise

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
        if rezagos is None:
            rezagos = int(parametros.get("rezagos_maximos") or 0) or None
        rezagos_configurados = list(range(1, rezagos + 1)) if rezagos is not None else None
        with usar_semilla(semilla), TemporaryDirectory(prefix="laboratorio-deepar-") as carpeta:
            estimador = DeepAREstimator(
                freq=periodos.freqstr,
                prediction_length=horizonte,
                context_length=horizonte * int(parametros["contexto_h"]) if "contexto_h" in parametros else None,
                hidden_size=int(parametros["neuronas"]),
                lags_seq=rezagos_configurados,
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
        rezagos_reales = rezagos_configurados or get_lags_for_frequency(freq_str=periodos.freqstr)
        pasado = estimador.context_length + max(rezagos_reales) - 1
        self.diagnostico_laboratorio = {
            "rezagos": [int(lag) for lag in rezagos_reales], "contexto": estimador.context_length,
            "pasado_esperado": pasado, "relleno_minimo_al_pronosticar": max(0, pasado - len(entrenamiento)),
            "fraccion_relleno_minimo": max(0, pasado - len(entrenamiento)) / pasado,
            "lotes_por_epoca": estimador.num_batches_per_epoch, "batch_size": estimador.batch_size, "semilla": semilla,
        }
        self.datos = datos
        self.frecuencia = frecuencia
        self.ultimo_periodo = periodos[-1]
        self.ultima_fecha = entrenamiento.index[-1]

    def fit_automatico(
        self, entrenamiento: pd.DataFrame, *, objetivo: str, parametros: Mapping[str, ValorParametro], horizonte: int,
    ) -> AjusteValidado:
        validar_historial_deepar(len(entrenamiento), horizonte, automatico=True)
        cantidad = ventanas_de_validacion_deepar(len(entrenamiento), horizonte)

        primer_inicio = len(entrenamiento) - cantidad * horizonte
        ventanas = [
            (entrenamiento.iloc[:inicio], entrenamiento[objetivo].iloc[inicio:inicio + horizonte])
            for inicio in range(primer_inicio, len(entrenamiento), horizonte)
        ]
        resultados = []
        for epocas, rezagos in _CANDIDATOS:
            candidato = {**parametros, "epocas": epocas, "rezagos_maximos": rezagos}
            errores = []
            diagnosticos = []
            for historial, observado in ventanas:
                prueba = DeepAR()
                prueba.fit(historial, objetivo=objetivo, parametros=candidato, horizonte=horizonte, rezagos=rezagos)
                pronostico = prueba.predict(historial, objetivo=objetivo, fechas_futuras=observado.index, parametros=candidato)
                errores.append(calcular_metricas(observado, pronostico).mae)
                diagnosticos.append(prueba.diagnostico_laboratorio)
            resultados.append(CandidatoDeepAR(epocas, rezagos, tuple(errores), tuple(diagnosticos)))

        ganador = min(resultados, key=lambda candidato: mean(candidato.mae_por_ventana))
        efectivos = {**parametros, "epocas": ganador.epocas, "rezagos_maximos": ganador.rezagos_maximos}
        self.fit(entrenamiento, objetivo=objetivo, parametros=efectivos, horizonte=horizonte)
        return AjusteValidado(
            tuple(efectivos.items()),
            mean(ganador.mae_por_ventana),
            tuple((validacion.index[0].isoformat(), validacion.index[-1].isoformat()) for _, validacion in ventanas),
            candidatos_deepar=tuple(resultados),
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

        with usar_semilla(int(parametros["semilla"])):
            pronostico = next(self.predictor.predict(self.datos))
        if pronostico.start_date != self.ultimo_periodo + 1:
            raise ValueError("DeepAR generó el pronóstico para un origen distinto al esperado.")
        self.diagnostico_laboratorio["cuantiles"] = {
            nivel: np.asarray(pronostico.quantile(nivel), dtype=float).tolist()
            for nivel in ("0.1", "0.5", "0.9")
        }
        return pd.Series(self.diagnostico_laboratorio["cuantiles"]["0.5"],
                         index=fechas_futuras, name=objetivo, dtype=float)
