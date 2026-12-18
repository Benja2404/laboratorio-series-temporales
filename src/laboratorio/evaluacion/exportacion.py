"""Descargas CSV de resultados guardados, con campos de texto seguros para hojas de cálculo."""

from collections.abc import Iterable
from csv import QUOTE_NONNUMERIC, writer
from io import StringIO
from json import dumps
from unicodedata import normalize

from laboratorio.evaluacion.backtesting import EvaluacionTemporal
from laboratorio.evaluacion.configuracion import ConfiguracionExperimento
from laboratorio.evaluacion.registro import EjecucionRegistrada
from laboratorio.evaluacion.serializacion import filas_pronosticos


def _celda(valor: object) -> object:
    if isinstance(valor, str):
        comienzo = normalize("NFKC", valor).lstrip().lstrip("\ufeff").lstrip()
        if valor.startswith(("\t", "\r", "\n")) or comienzo.startswith(("=", "+", "-", "@")):
            return "'" + valor
    return valor


def _csv(columnas: tuple[str, ...], filas: Iterable[tuple[object, ...]]) -> bytes:
    archivo = StringIO(newline="")
    salida = writer(archivo, quoting=QUOTE_NONNUMERIC)
    salida.writerow(columnas)
    salida.writerows(tuple(_celda(valor) for valor in fila) for fila in filas)
    return archivo.getvalue().encode("utf-8-sig")


def unidad_objetivo(config: ConfiguracionExperimento) -> str:
    if config.unidad_objetivo:
        return config.unidad_objetivo
    if config.fuente == "btcusdt_t01":
        if config.columna_objetivo in {"open", "high", "low", "close", "amount"}:
            return "USDT"
        if config.columna_objetivo == "volume":
            return "BTC"
    return ""


def exportar_pronosticos_csv(ejecucion: EjecucionRegistrada) -> bytes:
    """Exporta los datos de prueba de una ejecución, con su contexto e identidad."""
    resultado = ejecucion.resultado
    config = resultado.configuracion
    modelos = {modelo.modelo.manifiesto.id: modelo for modelo in resultado.modelos}
    unidad = unidad_objetivo(config)
    filas = (
        (ejecucion.run_id, fecha, id_modelo, modelos[id_modelo].modelo.manifiesto.nombre,
         modelos[id_modelo].estado, config.columna_objetivo, unidad, observado, pronostico)
        for fecha, id_modelo, observado, pronostico in filas_pronosticos(resultado)
    )
    return _csv(("run_id", "fecha_utc", "modelo_id", "modelo", "estado", "objetivo", "unidad", "observado", "pronostico"),
                filas)


def exportar_metricas_csv(ejecucion: EjecucionRegistrada) -> bytes:
    """Exporta las métricas y los tiempos ya calculados por el motor."""
    config = ejecucion.resultado.configuracion
    unidad = unidad_objetivo(config)
    filas = (
        (ejecucion.run_id, config.corte_utc.isoformat(), config.horizonte, modelo.modelo.manifiesto.id,
         modelo.modelo.manifiesto.nombre, modelo.estado, config.columna_objetivo, unidad,
         modelo.metricas.mae if modelo.metricas else None, modelo.metricas.rmse if modelo.metricas else None,
         modelo.tiempos.preparacion_segundos, modelo.tiempos.ajuste_segundos, modelo.tiempos.inferencia_segundos,
         modelo.motivo, dumps(dict(modelo.modelo.parametros), ensure_ascii=False),
         dumps(dict(modelo.ajuste_validado.parametros if modelo.ajuste_validado else modelo.modelo.parametros),
               ensure_ascii=False), ejecucion.resultado.politica_acierto)
        for modelo in ejecucion.resultado.modelos
    )
    return _csv(("run_id", "corte_utc", "horizonte", "modelo_id", "modelo", "estado", "objetivo", "unidad",
                 "mae", "rmse", "preparacion_s", "ajuste_s", "inferencia_s", "motivo",
                 "parametros_iniciales", "parametros_efectivos", "politica_acierto"), filas)


def exportar_pasos_csv(evaluacion: EvaluacionTemporal) -> bytes:
    plan = evaluacion.plan
    config = plan.configuracion
    cortes = {(c["modelo_id"], c["origen_utc"]): c for c in evaluacion.cortes}
    filas = []
    for paso in evaluacion.pasos:
        corte = cortes[paso.modelo_id, paso.origen_utc]
        filas.append((
            evaluacion.run_id, plan.huella, config.nombre, config.columna_objetivo, unidad_objetivo(config),
            corte["frecuencia"], plan.escenario, plan.modo, paso.modelo_id, paso.origen_utc, paso.h, paso.fecha_utc,
            paso.observado, paso.pronostico, paso.error_absoluto, paso.error_firmado, paso.acierto, plan.tolerancia_pct,
            paso.escala_mase, paso.estado, corte["motivo"], corte["run_id"],
            dumps(corte["parametros_iniciales"], ensure_ascii=False),
            dumps(corte["parametros_efectivos"], ensure_ascii=False), corte["semilla_optuna"],
            corte["parametros_efectivos"].get("semilla"),
            *(corte["tiempos"][campo] for campo in ("preparacion_segundos", "ajuste_segundos", "inferencia_segundos")),
        ))
    return _csv(("run_id", "sha256_plan", "dataset", "objetivo", "unidad", "frecuencia", "escenario", "modo",
                 "modelo_id", "origen_utc", "h", "fecha_utc", "observado", "pronostico", "error_absoluto",
                 "error_firmado", "acierto", "margen_pct", "escala_mase", "estado", "motivo", "run_id_hijo",
                 "parametros_iniciales", "parametros_efectivos", "semilla_optuna", "semilla",
                 "preparacion_s", "ajuste_s", "inferencia_s"), filas)
