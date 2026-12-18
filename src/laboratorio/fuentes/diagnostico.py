"""Diagnósticos descriptivos sobre un historial que ya fue autorizado al origen."""

from importlib.util import find_spec
from warnings import catch_warnings, simplefilter

import numpy as np
import pandas as pd

from laboratorio.fuentes.preparacion import frecuencia_inferida


def diagnosticar_historial(serie: pd.Series, *, periodo: int | None = None, pruebas: bool = True) -> dict:
    if periodo is not None and (type(periodo) is not int or periodo < 2):
        raise ValueError("El período diagnóstico debe ser un entero de al menos dos observaciones.")
    if not isinstance(serie.index, pd.DatetimeIndex) or serie.index.tz is None:
        raise ValueError("El diagnóstico requiere un historial fechado con zona horaria.")
    valores = pd.to_numeric(serie, errors="coerce").to_numpy(dtype=float, na_value=np.nan)
    finitos = np.isfinite(valores)
    x = valores[finitos]
    fechas = serie.index
    duplicadas = int(fechas.duplicated().sum())
    frecuencia = frecuencia_inferida(fechas) if fechas.is_unique and fechas.is_monotonic_increasing else None
    avisos = []
    if duplicadas:
        avisos.append("Hay observaciones duplicadas en el eje temporal.")
    if not fechas.is_monotonic_increasing:
        avisos.append("El historial no está en orden cronológico.")
    if frecuencia is None:
        avisos.append("Hay intervalos distintos o no hay suficientes fechas para inferir el calendario.")
    if not finitos.all():
        avisos.append("Hay datos no numéricos, faltantes o no finitos.")
    resultado = {
        "filas": len(serie), "filas_utiles": len(x), "frecuencia": frecuencia, "duplicadas": duplicadas,
        "ceros": int((x == 0).sum()), "negativos": int((x < 0).sum()), "avisos": avisos,
        "intervalos": {str(k): int(v) for k, v in fechas.to_series().diff().dropna().value_counts().items()},
    }
    constante = bool(len(x) and x.min() == x.max())
    resultado["constante"] = constante
    if len(x):
        resultado.update(rango=[float(x.min()), float(x.max())], desviacion=float(x.std()),
                         cuantiles={str(q): float(np.quantile(x, q)) for q in (.05, .25, .5, .75, .95)})
        mediana = np.median(x)
        mad = float(np.median(np.abs(x - mediana)))
        resultado["mad"] = mad
        resultado["atipicos"] = [t.isoformat() for t, valor in zip(fechas[finitos], x, strict=True)
                                 if mad > 0 and abs(valor - mediana) > 3.5 * 1.4826 * mad]
        if mad == 0:
            avisos.append("MAD cero. El umbral robusto queda indefinido.")
    ancho = min(len(x) // 2, periodo or 6)
    if ancho >= 3 and finitos.all() and fechas.is_monotonic_increasing:
        anterior, ultimo = x[-2 * ancho:-ancho], x[-ancho:]
        resultado["cambio_local"] = {
            "filas_por_ventana": ancho, "diferencia_media": float(ultimo.mean() - anterior.mean()),
            "diferencia_desviacion": float(ultimo.std() - anterior.std()),
        }
    motivo = None
    if not pruebas:
        motivo = "Pruebas estadísticas desactivadas."
    elif len(x) < 8 or constante:
        motivo = "Serie constante o menos de ocho observaciones útiles."
    elif not frecuencia or not finitos.all():
        motivo = "Las pruebas requieren un historial regular, ordenado, sin duplicados y completo."
    elif find_spec("statsmodels") is None:
        motivo = "Las pruebas estadísticas requieren statsmodels del perfil CPU."
    if motivo:
        resultado["estadistica"] = {"motivo": motivo}
    else:
        resultado["estadistica"] = _estadistica(x, periodo)
    return resultado


def _estadistica(valores: np.ndarray, periodo: int | None) -> dict:
    from statsmodels.tsa.seasonal import STL
    from statsmodels.tsa.stattools import acf, adfuller, kpss, pacf

    rezagos = min(24, len(valores) // 2 - 1)
    resultados = {}
    calculos = {
        "acf": lambda: acf(valores, nlags=rezagos).tolist(),
        "pacf": lambda: pacf(valores, nlags=rezagos, method="ywm").tolist(),
        "adf": lambda: _prueba_adf(adfuller(valores, regression="c", autolag="AIC")),
        "kpss": lambda: _prueba_kpss(kpss(valores, regression="c", nlags="auto")),
    }
    if periodo is not None and len(valores) >= 2 * periodo:
        calculos["stl"] = lambda: _resumir_stl(STL(valores, period=periodo, robust=True).fit(), periodo)
    else:
        resultados["stl"] = {"motivo": "Declara un período y aporta al menos dos ciclos completos."}
    for nombre, calcular in calculos.items():
        with catch_warnings(record=True) as advertencias:
            simplefilter("always")
            try:
                dato = calcular()
                resultados[nombre] = dato if isinstance(dato, dict) else {"valores": dato, "rezagos": rezagos}
            except (ValueError, ArithmeticError, np.linalg.LinAlgError) as error:
                resultados[nombre] = {"motivo": f"Diagnóstico indefinido. {error}"}
        resultados[nombre]["avisos"] = [str(aviso.message) for aviso in advertencias]
    return resultados


def _prueba_adf(salida) -> dict:
    return {"nula": "Raíz unitaria", "variante": "Constante, rezagos por AIC",
            "estadistico": float(salida[0]), "p_valor": float(salida[1]), "rezagos": int(salida[2])}


def _prueba_kpss(salida) -> dict:
    return {"nula": "Estacionariedad de nivel", "variante": "Constante, ventana automática",
            "estadistico": float(salida[0]), "p_valor": float(salida[1]), "rezagos": int(salida[2])}


def _resumir_stl(salida, periodo: int) -> dict:
    return {"periodo": periodo, "ciclos": len(salida.trend) // periodo, "tendencia": salida.trend.tolist(),
            "estacional": salida.seasonal.tolist(), "residuo": salida.resid.tolist()}
