"""Descargas CSV de resultados guardados, con campos de texto seguros para hojas de cálculo."""

from collections.abc import Iterable
from csv import QUOTE_NONNUMERIC, writer
from io import StringIO
from unicodedata import normalize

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


def _unidad(ejecucion: EjecucionRegistrada) -> str:
    config = ejecucion.resultado.configuracion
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
    unidad = _unidad(ejecucion)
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
    unidad = _unidad(ejecucion)
    filas = (
        (ejecucion.run_id, config.corte_utc.isoformat(), config.horizonte, modelo.modelo.manifiesto.id,
         modelo.modelo.manifiesto.nombre, modelo.estado, config.columna_objetivo, unidad,
         modelo.metricas.mae if modelo.metricas else None, modelo.metricas.rmse if modelo.metricas else None,
         modelo.tiempos.preparacion_segundos, modelo.tiempos.ajuste_segundos, modelo.tiempos.inferencia_segundos,
         modelo.motivo)
        for modelo in ejecucion.resultado.modelos
    )
    return _csv(("run_id", "corte_utc", "horizonte", "modelo_id", "modelo", "estado", "objetivo", "unidad",
                 "mae", "rmse", "preparacion_s", "ajuste_s", "inferencia_s", "motivo"), filas)
