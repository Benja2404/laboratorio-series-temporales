"""SARIMA con órdenes escalares y comprobación del calendario de pronóstico."""

import numpy as np
import pandas as pd

from laboratorio.fuentes.preparacion import frecuencia_inferida
from laboratorio.modelos.contrato import CapacidadesModelo
from laboratorio.modelos.referencia import _preparar_pronostico, _seleccionar_objetivo


class SARIMA:
    capacidades = CapacidadesModelo(fit_required=True, dependencias=("statsmodels",))

    @staticmethod
    def ordenes(parametros):
        orden = tuple(int(parametros[k]) for k in ("p", "d", "q"))
        estacional = tuple(int(parametros[k]) for k in ("P", "D", "Q", "m"))
        if any(estacional[:3]) and estacional[3] < 2:
            raise ValueError("El orden estacional requiere un período m mayor o igual a dos.")
        return orden, estacional if any(estacional[:3]) else (0, 0, 0, 0)

    @classmethod
    def minimo_historial(cls, parametros, horizonte):
        orden, estacional = cls.ordenes(parametros)
        return max(12, 2 * estacional[3], sum(orden) + sum(estacional[:3]) + 3)

    def fit(self, entrenamiento, *, objetivo, parametros):
        from statsmodels.tsa.statespace.sarimax import SARIMAX

        orden, estacional = self.ordenes(parametros)
        historia = _seleccionar_objetivo(entrenamiento, objetivo)
        self.frecuencia = frecuencia_inferida(historia.index)
        if self.frecuencia is None:
            raise ValueError("SARIMA necesita un historial de frecuencia regular.")
        minimo = self.minimo_historial(parametros, 1)
        if len(historia) < minimo:
            raise ValueError(f"SARIMA necesita al menos {minimo} observaciones para los órdenes estacionales.")
        modelo = SARIMAX(historia.to_numpy(dtype=float), order=orden, seasonal_order=estacional,
                         trend="n" if orden[1] or estacional[1] else "c")
        self.ajuste = modelo.fit(disp=False, maxiter=int(parametros["iteraciones"]))
        self.parametros = dict(parametros)
        self.corte = historia.index[-1]
        self.objetivo = objetivo
        convergio = bool(self.ajuste.mle_retvals.get("converged", False))
        self.diagnostico_laboratorio = {"orden": list(modelo.order), "orden_estacional": list(modelo.seasonal_order),
                                       "convergencia": convergio,
                                       "avisos": [] if convergio else ["SARIMA terminó sin convergencia declarada."]}

    def predict(self, contexto, *, objetivo, fechas_futuras, parametros, exogenas_futuras=None):
        historia = _preparar_pronostico(contexto, objetivo, fechas_futuras, exogenas_futuras)
        if historia.index[-1] != self.corte or dict(parametros) != self.parametros or objetivo != self.objetivo:
            raise ValueError("El origen, objetivo y parámetros deben coincidir con el ajuste SARIMA.")
        esperadas = pd.date_range(self.corte, periods=len(fechas_futuras) + 1, freq=self.frecuencia)[1:]
        if not (esperadas == fechas_futuras).all():
            raise ValueError("Las fechas de prueba no continúan el calendario de SARIMA.")
        valores = np.asarray(self.ajuste.forecast(steps=len(fechas_futuras)))
        return pd.Series(valores, index=fechas_futuras, name=objetivo)
