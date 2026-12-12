"""Publicación local de ejecuciones guardadas en MLflow Tracking."""

from __future__ import annotations

from os import environ
from pathlib import Path
from threading import Lock
from typing import TYPE_CHECKING
from uuid import UUID

from laboratorio.evaluacion.registro import EjecucionRegistrada

if TYPE_CHECKING:
    from mlflow import MlflowClient
    from mlflow.entities import Run


NOMBRE_EXPERIMENTO = "Laboratorio de series temporales"
RUTA_MLFLOW = Path("data/mlflow")
URL_MLFLOW = "http://127.0.0.1:5000"
_publicacion = Lock()


class ErrorSeguimiento(ValueError):
    """MLflow no pudo consultar o registrar la ejecución."""


def _buscar_publicada(cliente: MlflowClient, experiment_id: str, run_id: str) -> Run | None:
    corridas = cliente.search_runs(
        [experiment_id], f"tags.`laboratorio.run_id` = '{run_id}' AND attributes.status = 'FINISHED'", max_results=1,
    )
    return corridas[0] if corridas else None


def enlace_publicacion(run_id: str, directorio: Path) -> str | None:
    """Devuelve la página de MLflow de una corrida publicada."""
    base = directorio.resolve() / "tracking.db"
    if not base.is_file():
        return None

    environ.setdefault("MLFLOW_DISABLE_TELEMETRY", "true")
    try:
        from mlflow import MlflowClient
        from mlflow.exceptions import MlflowException
        from sqlalchemy.exc import SQLAlchemyError
    except ImportError:
        return None

    try:
        cliente = MlflowClient(tracking_uri=f"sqlite:///{base.as_posix()}")
        experimento = cliente.get_experiment_by_name(NOMBRE_EXPERIMENTO)
        publicada = _buscar_publicada(cliente, experimento.experiment_id, UUID(run_id).hex) if experimento else None
    except (OSError, ValueError, MlflowException, SQLAlchemyError) as error:
        raise ErrorSeguimiento("No se pudo consultar la publicación en MLflow.") from error

    if publicada is None:
        return None
    info = publicada.info
    return f"{URL_MLFLOW}/#/experiments/{info.experiment_id}/runs/{info.run_id}"


def publicar_ejecucion(ejecucion: EjecucionRegistrada, directorio: Path) -> str:
    """Publica una corrida local y devuelve su identificador en MLflow."""
    environ.setdefault("MLFLOW_DISABLE_TELEMETRY", "true")
    try:
        from mlflow import MlflowClient
        from mlflow.entities import Metric, Param
        from mlflow.exceptions import MlflowException
        from sqlalchemy.exc import SQLAlchemyError
    except ImportError as error:
        raise ErrorSeguimiento("Instala la dependencia opcional de MLflow para publicar la ejecución.") from error

    try:
        run_id = UUID(ejecucion.run_id).hex
    except ValueError as error:
        raise ErrorSeguimiento("El identificador de la ejecución local es inválido.") from error

    resultado = ejecucion.resultado
    configuracion = resultado.configuracion
    parametros = {
        "fuente": configuracion.fuente,
        "datos_sha256": configuracion.sha256,
        "objetivo": configuracion.columna_objetivo,
        "corte_utc": configuracion.corte_utc.isoformat(),
        "horizonte": configuracion.horizonte,
        "filas_entrenamiento": resultado.filas_entrenamiento,
    }
    etiquetas = {"laboratorio.run_id": run_id}
    if ejecucion.parent_run_id is not None:
        etiquetas["laboratorio.parent_run_id"] = ejecucion.parent_run_id

    valores = {"preparacion_datos_segundos": resultado.preparacion_datos_segundos}
    for modelo in resultado.modelos:
        prefijo = modelo.modelo.manifiesto.id
        etiquetas[f"{prefijo}.estado"] = modelo.estado
        efectivos = dict(modelo.modelo.parametros)
        if modelo.ajuste_validado is not None:
            efectivos.update(dict(modelo.ajuste_validado.parametros))
            etiquetas[f"{prefijo}.ajuste"] = "automatico"
            valores[f"{prefijo}.mae_validacion"] = modelo.ajuste_validado.mae_validacion
        if modelo.modelo.optuna is not None:
            etiquetas[f"{prefijo}.ajuste"] = "optuna"
            parametros[f"{prefijo}.optuna_estrategia"] = modelo.modelo.optuna.estrategia
            if modelo.ajuste_validado is not None:
                valores[f"{prefijo}.optuna_ensayos"] = len(modelo.ajuste_validado.ensayos_optuna)
        parametros.update({f"{prefijo}.{clave}": valor for clave, valor in efectivos.items()})
        if modelo.metricas is not None:
            valores[f"{prefijo}.mae"] = modelo.metricas.mae
            valores[f"{prefijo}.rmse"] = modelo.metricas.rmse
        for nombre in ("ajuste_segundos", "inferencia_segundos"):
            tiempo = getattr(modelo.tiempos, nombre)
            if tiempo is not None:
                valores[f"{prefijo}.{nombre}"] = tiempo

    try:
        with _publicacion:
            directorio = directorio.resolve()
            directorio.mkdir(parents=True, exist_ok=True)
            cliente = MlflowClient(tracking_uri=f"sqlite:///{(directorio / 'tracking.db').as_posix()}")
            experimento = cliente.get_experiment_by_name(NOMBRE_EXPERIMENTO)
            experiment_id = (
                experimento.experiment_id if experimento is not None
                else cliente.create_experiment(NOMBRE_EXPERIMENTO, artifact_location=(directorio / "artefactos").as_uri())
            )
            publicada = _buscar_publicada(cliente, experiment_id, run_id)
            if publicada is not None:
                return publicada.info.run_id

            corrida = cliente.create_run(experiment_id, tags=etiquetas, run_name=run_id)
            mlflow_id = corrida.info.run_id
            try:
                cliente.log_batch(
                    mlflow_id,
                    params=[Param(nombre, str(valor)) for nombre, valor in parametros.items()],
                    metrics=[Metric(nombre, valor, corrida.info.start_time, 0) for nombre, valor in valores.items()],
                )
            except (MlflowException, SQLAlchemyError):
                cliente.set_terminated(mlflow_id, status="FAILED")
                raise
            cliente.set_terminated(mlflow_id)
            return mlflow_id
    except (OSError, MlflowException, SQLAlchemyError) as error:
        raise ErrorSeguimiento("No se pudo publicar la ejecución en el registro local de MLflow.") from error
