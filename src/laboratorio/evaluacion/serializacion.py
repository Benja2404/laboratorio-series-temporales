"""Representación JSON de la configuración y CSV de las series evaluadas."""

from collections import defaultdict
from csv import DictReader, writer
from dataclasses import asdict
from io import StringIO
from math import isfinite
import re

import pandas as pd

from laboratorio.evaluacion.configuracion import ConfiguracionExperimento, ModeloConfigurado
from laboratorio.evaluacion.motor import ResultadoExperimento
from laboratorio.fuentes.binance import RUTA_BTCUSDT_T01
from laboratorio.fuentes.lectura import OpcionesLectura
from laboratorio.modelos.manifiesto import ManifiestoModelo, interpretar_manifiesto

CAMPOS_CSV = ("fecha_utc", "modelo_id", "observado", "pronostico")
TRANSFORMACION = {"zona_horaria": "UTC", "escalado": None, "particion": "corte_unico"}


def _referencia(configuracion: ConfiguracionExperimento) -> dict[str, str | None]:
    if configuracion.fuente == "btcusdt_t01":
        return {"tipo": "btc_originales", "ruta_relativa": RUTA_BTCUSDT_T01.as_posix(), "sha256": configuracion.sha256}
    return {"tipo": "archivo_original", "nombre": configuracion.nombre, "sha256": configuracion.sha256}


def _manifiesto_json(manifiesto: ManifiestoModelo) -> dict:
    parametros = []
    for parametro in manifiesto.parametros:
        datos = {"name": parametro.nombre, "type": parametro.tipo, "default": parametro.predeterminado}
        if parametro.minimo is not None:
            datos["min"] = parametro.minimo
        if parametro.maximo is not None:
            datos["max"] = parametro.maximo
        if parametro.opciones:
            datos["options"] = list(parametro.opciones)
        parametros.append(datos)
    return {"schema_version": manifiesto.version, "id": manifiesto.id, "name": manifiesto.nombre,
            "adapter_id": manifiesto.id_adaptador, "parameters": parametros}


def configuracion_json(configuracion: ConfiguracionExperimento) -> dict:
    datos = asdict(configuracion)
    datos["corte_utc"] = configuracion.corte_utc.isoformat()
    datos["modelos"] = [{"manifiesto": _manifiesto_json(modelo.manifiesto), "parametros": modelo.parametros}
                        for modelo in configuracion.modelos]
    datos["referencia_datos"] = _referencia(configuracion)
    datos["transformacion"] = dict(TRANSFORMACION)
    datos["semilla"] = None
    return datos


def reconstruir_configuracion(datos: dict) -> ConfiguracionExperimento:
    campos = dict(datos)
    referencia = campos.pop("referencia_datos")
    if campos.pop("transformacion") != TRANSFORMACION or campos.pop("semilla") is not None:
        raise ValueError("La transformación o la semilla no corresponden al protocolo de corte único.")

    fecha = pd.Timestamp(campos["corte_utc"])
    if not isinstance(fecha, pd.Timestamp) or fecha.tz is None:
        raise ValueError("El registro debe contener el corte con zona horaria.")
    campos["corte_utc"] = fecha.tz_convert("UTC")
    campos["columnas_contexto"] = tuple(campos["columnas_contexto"])
    lectura = dict(campos["opciones_lectura"])
    if lectura["columnas_sin_encabezado"] is not None:
        lectura["columnas_sin_encabezado"] = tuple(lectura["columnas_sin_encabezado"])
    campos["opciones_lectura"] = OpcionesLectura(**lectura)
    campos["modelos"] = tuple(
        ModeloConfigurado(interpretar_manifiesto(modelo["manifiesto"]),
                          tuple((nombre, valor) for nombre, valor in modelo["parametros"]))
        for modelo in campos["modelos"]
    )
    configuracion = ConfiguracionExperimento(**campos)
    if configuracion.fuente not in {"archivo", "btcusdt_t01"} or referencia != _referencia(configuracion):
        raise ValueError("La referencia a los datos originales no coincide con la configuración.")
    if re.fullmatch("[0-9a-f]{64}", configuracion.sha256) is None:
        raise ValueError("El SHA-256 de los datos es inválido.")
    if type(configuracion.horizonte) is not int or configuracion.horizonte < 1:
        raise ValueError("El horizonte registrado debe ser un entero positivo.")
    ids = [modelo.manifiesto.id for modelo in configuracion.modelos]
    if not ids or len(ids) != len(set(ids)):
        raise ValueError("El registro debe contener modelos con identificadores únicos.")
    return configuracion


def pronosticos_csv(resultado: ResultadoExperimento) -> bytes:
    archivo = StringIO(newline="")
    lineas = writer(archivo, lineterminator="\n")
    lineas.writerow(CAMPOS_CSV)
    fechas = tuple(fecha.isoformat() for fecha in resultado.observado.index)
    reales = resultado.observado.tolist()
    for modelo in resultado.modelos:
        if modelo.pronostico is None:
            predicciones = [None] * len(reales)
        else:
            if not resultado.observado.index.equals(modelo.pronostico.index):
                raise ValueError("El índice de un pronóstico no coincide con los datos observados.")
            predicciones = modelo.pronostico.tolist()
        for fecha, real, prediccion in zip(fechas, reales, predicciones, strict=True):
            lineas.writerow((fecha, modelo.modelo.manifiesto.id, real, prediccion))
    return archivo.getvalue().encode("utf-8")


def _valor(texto: str) -> int | float:
    if re.fullmatch(r"[+-]?\d+", texto):
        return int(texto)
    valor = float(texto)
    if not isfinite(valor):
        raise ValueError("El archivo de pronósticos contiene valores no finitos.")
    return valor


def reconstruir_series(
    contenido: bytes, configuracion: ConfiguracionExperimento,
) -> tuple[pd.Series, dict[str, pd.Series | None]]:
    filas = DictReader(StringIO(contenido.decode("utf-8"), newline=""), strict=True)
    if tuple(filas.fieldnames or ()) != CAMPOS_CSV:
        raise ValueError("Las columnas del CSV de pronósticos no coinciden con el esquema.")
    grupos = defaultdict(list)
    for fila in filas:
        if None in fila or any(valor is None for valor in fila.values()):
            raise ValueError("Hay filas incompletas en el CSV de pronósticos.")
        grupos[fila["modelo_id"]].append(fila)
    if set(grupos) != {modelo.manifiesto.id for modelo in configuracion.modelos}:
        raise ValueError("Los modelos del CSV no coinciden con la configuración.")

    observado = None
    pronosticos = {}
    for modelo, grupo in grupos.items():
        fechas = pd.to_datetime([fila["fecha_utc"] for fila in grupo], format="ISO8601", utc=True)
        fechas = fechas.rename(configuracion.columna_fecha)
        if (len(fechas) != configuracion.horizonte or fechas.hasnans or not fechas.is_unique
                or not fechas.is_monotonic_increasing or fechas[0] <= configuracion.corte_utc):
            raise ValueError("Las fechas del CSV no coinciden con el horizonte y el corte registrados.")
        reales = pd.Series([_valor(fila["observado"]) for fila in grupo], index=fechas, name=configuracion.columna_objetivo)
        if observado is None:
            observado = reales
        elif not observado.equals(reales):
            raise ValueError("Los modelos deben compartir los mismos valores y fechas observados.")
        valores = [fila["pronostico"] for fila in grupo]
        if any(valores) and not all(valores):
            raise ValueError("El CSV contiene un pronóstico parcial para un modelo.")
        pronosticos[modelo] = pd.Series([_valor(valor) for valor in valores], index=fechas,
                                       name=configuracion.columna_objetivo) if all(valores) else None
    return observado, pronosticos
