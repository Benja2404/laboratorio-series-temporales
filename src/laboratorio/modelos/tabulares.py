"""Regresión con variables causales, ajuste local y pronóstico recursivo."""

from collections.abc import Mapping
from time import perf_counter

import numpy as np
import pandas as pd

from laboratorio.evaluacion.metricas import calcular_metricas
from laboratorio.fuentes.caracteristicas import VariablesTemporales, construir_supervisada, pronosticar_recursivo
from laboratorio.fuentes.preparacion import frecuencia_inferida
from laboratorio.modelos.contrato import CapacidadesModelo, ValorParametro
from laboratorio.modelos.referencia import AutorregresionLineal, _preparar_pronostico, _seleccionar_objetivo, validar_historial_autorregresivo


class RidgeEstandar:
    def fit(self, x, y, alpha: float) -> None:
        if not np.isfinite(alpha) or alpha < 0:
            raise ValueError("La penalización Ridge debe ser finita y no negativa.")
        x, y = np.asarray(x, dtype=float), np.asarray(y, dtype=float)
        self.media = x.mean(axis=0)
        dispersion = x.std(axis=0)
        self.escala = np.where(dispersion == 0., 1., dispersion)
        z = (x - self.media) / self.escala
        self.intercepto = float(y.mean())
        objetivo = y - self.intercepto
        rango = int(np.linalg.matrix_rank(z))
        condicion = np.linalg.cond(z) if rango == z.shape[1] else np.inf
        self.diagnostico = {"rango_diseno": rango, "columnas": z.shape[1],
                            "condicion_diseno": float(condicion) if np.isfinite(condicion) else None}
        if alpha:
            z = np.vstack((z, np.sqrt(alpha) * np.eye(z.shape[1])))
            objetivo = np.concatenate((objetivo, np.zeros(z.shape[1])))
        self.coeficientes = np.linalg.lstsq(z, objetivo, rcond=None)[0]

    def predict(self, x):
        return self.intercepto + (np.asarray(x, dtype=float) - self.media) / self.escala @ self.coeficientes


class ARRidge:
    capacidades = CapacidadesModelo(fit_required=True)

    @staticmethod
    def minimo_historial(parametros, horizonte):
        return 2 * int(parametros["rezagos"]) + 1

    def fit(self, entrenamiento, *, objetivo, parametros):
        from laboratorio.fuentes.preparacion import construir_rezagos

        self.parametros = dict(parametros)
        p = validar_historial_autorregresivo(len(entrenamiento), {"rezagos": parametros["rezagos"]})
        serie = _seleccionar_objetivo(entrenamiento, objetivo)
        self.corte = serie.index[-1]
        self.objetivo = objetivo
        self.alpha = float(parametros["alpha"])
        x, y = construir_rezagos(serie, rezagos=p)
        self.estimador = RidgeEstandar()
        self.estimador.fit(x, y, self.alpha)
        self.diagnostico_laboratorio = {**self.estimador.diagnostico, "alpha": self.alpha, "filas_utiles": len(y),
                                       "estrategia": "recursiva", "perdida_inicial": p}
        if self.alpha == 0:
            self.control = AutorregresionLineal()
            self.control.fit(entrenamiento, objetivo=objetivo, parametros={"rezagos": p})

    def predict(self, contexto, *, objetivo, fechas_futuras, parametros, exogenas_futuras=None):
        valores = _preparar_pronostico(contexto, objetivo, fechas_futuras, exogenas_futuras)
        if valores.index[-1] != self.corte or dict(parametros) != self.parametros or objetivo != self.objetivo:
            raise ValueError("El origen, objetivo y parámetros deben coincidir con el ajuste de Ridge.")
        p = int(parametros["rezagos"])
        if self.alpha == 0:
            return self.control.predict(contexto, objetivo=objetivo, fechas_futuras=fechas_futuras,
                                        parametros={"rezagos": p})
        cola = list(reversed(valores.iloc[-p:].astype(float).tolist()))
        resultado = []
        for _ in fechas_futuras:
            pronostico = float(self.estimador.predict([cola])[0])
            if not np.isfinite(pronostico):
                raise ValueError("AR Ridge produjo un pronóstico no finito.")
            resultado.append(pronostico)
            cola = [pronostico, *cola[:-1]]
        return pd.Series(resultado, index=fechas_futuras, name=objetivo)


def plan_variables(parametros: Mapping[str, ValorParametro]) -> VariablesTemporales:
    return VariablesTemporales(parametros["grupo"], parametros["frecuencia"], bool(parametros["diferencia"]))


class RegresorTemporal:
    capacidades = CapacidadesModelo(fit_required=True)

    @classmethod
    def ejemplos_minimos(cls, parametros):
        return 8

    @classmethod
    def minimo_historial(cls, parametros, horizonte):
        return plan_variables(parametros).calentamiento + 1 + cls.ejemplos_minimos(parametros)

    def fit(self, entrenamiento, *, objetivo, parametros):
        historia = _seleccionar_objetivo(entrenamiento, objetivo)
        plan = plan_variables(parametros)
        self._validar_calendario(historia.index, plan.frecuencia)
        if len(historia) < self.minimo_historial(parametros, 1):
            raise ValueError(f"Se necesitan {self.minimo_historial(parametros, 1)} observaciones históricas para estas variables.")
        datos = construir_supervisada(historia, plan)
        self.estimador, detalle = self._ajustar(datos.variables, datos.objetivo, parametros)
        self.plan = plan
        self.corte = historia.index[-1]
        self.objetivo = objetivo
        self.parametros = dict(parametros)
        self.diagnostico_laboratorio = {
            **detalle, "variables": list(datos.variables.columns), "grupo_variables": plan.grupo,
            "transformacion_objetivo": "diferencia" if plan.diferencia else "nivel", "estrategia": "recursiva",
            "informacion_maxima": datos.informacion_maxima[-1].isoformat(),
            "ultima_etiqueta": datos.fecha_objetivo.iloc[-1].isoformat(),
            "filas_utiles": len(datos.objetivo), "perdida_inicial": datos.descartadas_inicio,
            "perdida_por_etiqueta": datos.descartadas_fin,
        }

    @staticmethod
    def _validar_calendario(fechas, tipo):
        inferida = frecuencia_inferida(fechas)
        offset = pd.tseries.frequencies.to_offset(inferida) if inferida else None
        clases = (pd.offsets.MonthBegin, pd.offsets.MonthEnd) if tipo == "mensual" else (pd.offsets.Day, pd.offsets.BusinessDay)
        if not isinstance(offset, clases) or offset.n != 1:
            raise ValueError(f"Las variables requieren un calendario {tipo} regular.")

    def _ajustar(self, x, y, parametros):
        estimador = RidgeEstandar()
        estimador.fit(x, y, float(parametros["alpha"]))
        return estimador, estimador.diagnostico

    def predict(self, contexto, *, objetivo, fechas_futuras, parametros, exogenas_futuras=None):
        historia = _preparar_pronostico(contexto, objetivo, fechas_futuras, exogenas_futuras)
        if historia.index[-1] != self.corte or objetivo != self.objetivo or dict(parametros) != self.parametros:
            raise ValueError("El origen, objetivo y parámetros deben coincidir con el ajuste tabular.")
        self._validar_calendario(historia.index.append(fechas_futuras), self.plan.frecuencia)
        return pronosticar_recursivo(historia, fechas_futuras, self.plan,
                                     lambda vector: self.estimador.predict(vector)[0])


class XGBoostTemporal(RegresorTemporal):
    capacidades = CapacidadesModelo(fit_required=True, dependencias=("xgboost",))

    def _ajustar(self, x, y, parametros):
        from xgboost import XGBRegressor

        estimador = XGBRegressor(
            objective="reg:squarederror", tree_method="hist", device="cpu", n_jobs=1,
            max_depth=int(parametros["profundidad"]), learning_rate=float(parametros["tasa"]),
            n_estimators=int(parametros["arboles"]), reg_lambda=float(parametros["l2"]),
            random_state=int(parametros["semilla"]),
        ).fit(x, y)
        return estimador, {"hilos": estimador.n_jobs, "semilla": estimador.random_state,
                           "arboles": estimador.n_estimators, "profundidad": estimador.max_depth,
                           "tasa": estimador.learning_rate, "l2": estimador.reg_lambda}


class MLPTemporal(RegresorTemporal):
    capacidades = CapacidadesModelo(fit_required=True, dependencias=("sklearn",), requiere_horizonte_ajuste=True)

    @classmethod
    def minimo_historial(cls, parametros, horizonte):
        minimo = super().minimo_historial(parametros, horizonte)
        return minimo + horizonte if parametros.get("epoca_cronologica") else minimo

    def fit(self, entrenamiento, *, objetivo, parametros, horizonte=7):
        if not parametros.get("epoca_cronologica"):
            super().fit(entrenamiento, objetivo=objetivo, parametros=parametros)
            return
        minimo = self.minimo_historial(parametros, horizonte)
        if len(entrenamiento) < minimo:
            raise ValueError(f"La selección cronológica de épocas necesita al menos {minimo} observaciones.")
        prefijo = entrenamiento.iloc[:-horizonte]
        validacion = entrenamiento[objetivo].iloc[-horizonte:]
        maximo = int(parametros["epocas"])
        evaluados = {}
        inicio = perf_counter()
        for epocas in sorted({max(1, maximo // 3), max(1, 2 * maximo // 3), maximo}):
            control = MLPTemporal()
            manual = {**parametros, "epoca_cronologica": False, "epocas": epocas}
            control.fit(prefijo, objetivo=objetivo, parametros=manual)
            pred = control.predict(prefijo, objetivo=objetivo, parametros=manual, fechas_futuras=validacion.index)
            evaluados[epocas] = calcular_metricas(validacion, pred).mae
        ganador = min(evaluados, key=lambda epoca: (evaluados[epoca], epoca))
        seleccion_segundos = perf_counter() - inicio
        inicio_refit = perf_counter()
        super().fit(entrenamiento, objetivo=objetivo,
                    parametros={**parametros, "epoca_cronologica": False, "epocas": ganador})
        self.parametros = dict(parametros)
        self.diagnostico_laboratorio["seleccion_epoca"] = {
            "epocas_elegidas": ganador, "mae_por_epoca": {str(k): v for k, v in evaluados.items()},
            "inicio_utc": validacion.index[0].isoformat(), "fin_utc": validacion.index[-1].isoformat(),
            "filas_prefijo": len(prefijo), "filas_refit": len(entrenamiento),
            "seleccion_segundos": seleccion_segundos, "refit_segundos": perf_counter() - inicio_refit,
        }

    @classmethod
    def ejemplos_minimos(cls, parametros):
        return max(16, int(parametros["lote"]))

    def _ajustar(self, x, y, parametros):
        from sklearn.compose import TransformedTargetRegressor
        from sklearn.neural_network import MLPRegressor
        from sklearn.pipeline import make_pipeline
        from sklearn.preprocessing import StandardScaler

        red = MLPRegressor(
            hidden_layer_sizes=(int(parametros["unidades"]),), max_iter=int(parametros["epocas"]),
            learning_rate_init=float(parametros["tasa"]), batch_size=int(parametros["lote"]),
            alpha=float(parametros["alpha"]), early_stopping=False, shuffle=False,
            random_state=int(parametros["semilla"]),
        )
        estimador = TransformedTargetRegressor(regressor=make_pipeline(StandardScaler(), red),
                                              transformer=StandardScaler()).fit(x, y)
        ajustada = estimador.regressor_.steps[-1][1]
        return estimador, {
            "epocas_realizadas": ajustada.n_iter_, "semilla": ajustada.random_state,
            "lote": ajustada.batch_size, "tasa": ajustada.learning_rate_init,
            "termino_antes_del_maximo": ajustada.n_iter_ < ajustada.max_iter,
            "avisos": ["MLP alcanzó el máximo de iteraciones."] if ajustada.n_iter_ >= ajustada.max_iter else [],
        }
