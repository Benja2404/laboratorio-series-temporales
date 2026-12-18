"""Registro local de evaluaciones temporales y acceso explícito a sus reservas."""

from collections.abc import Callable
from dataclasses import asdict, replace
from datetime import UTC, datetime
from hashlib import sha256
from pathlib import Path

from laboratorio.evaluacion.backtesting import EvaluacionTemporal, PasoEvaluado, _evaluar, resumir_pasos
from laboratorio.evaluacion.protocolo import PlanEvaluacion, plan_json, reconstruir_plan
from laboratorio.evaluacion.registro import (
    ErrorRegistro, _json, _leer_json, _publicar_json_atomico, _reservar_carpeta, _validar_id, guardar_ejecucion,
)
from laboratorio.fuentes.lectura import LecturaTabla
from laboratorio.modelos.catalogo import CatalogoModelos

RUTA_BACKTESTS = Path("data/backtests")
ARTEFACTOS = ("plan.json", "pasos.json", "resultados.json")


def ejecutar_backtest(
    plan: PlanEvaluacion, lectura: LecturaTabla | Callable[[], LecturaTabla], catalogo: CatalogoModelos,
    directorio: Path, *, raiz_proyecto: Path, control_reserva: tuple[Path, dict] | None = None,
    limite_global: float | None = None,
) -> EvaluacionTemporal:
    """Registra el padre y deja las corridas hijas en un directorio propio.

    En modo confirmatorio recibe un lector diferido de bytes inéditos. Antes de
    llamarlo conserva el plan y registra el primer acceso a esa fuente y reserva.
    """
    if plan.modo == "confirmatorio" and not callable(lectura):
        raise ValueError("La confirmación exige un lector diferido de la reserva.")
    if control_reserva is not None and plan.modo != "confirmatorio":
        raise ValueError("El control común de reservas se usa en modo confirmatorio.")
    directorio.mkdir(parents=True, exist_ok=True)
    run_id, carpeta = _reservar_carpeta(directorio)
    manifiesto = {
        "schema_version": 1, "run_id": run_id, "estado": "incomplete",
        "sha256_plan": plan.huella, "creada_utc": datetime.now(UTC).isoformat(),
    }
    if control_reserva is not None:
        manifiesto["confirmacion"] = control_reserva[1]
    try:
        _publicar_json_atomico(carpeta / "manifest.json", manifiesto)
        _publicar_json_atomico(carpeta / "plan.json", plan_json(plan))
        if plan.modo == "confirmatorio":
            _registrar_acceso(directorio, run_id, plan, control_reserva)
        datos = lectura() if callable(lectura) else lectura
        resultados = _evaluar(
            plan, datos, catalogo,
            lambda hijo: guardar_ejecucion(hijo, carpeta / "hijos", raiz_proyecto=raiz_proyecto).run_id,
            limite_global=limite_global,
        )
        _publicar_json_atomico(carpeta / "pasos.json", {"pasos": [asdict(p) for p in resultados.pasos]})
        _publicar_json_atomico(carpeta / "resultados.json", {
            "cortes": resultados.cortes, "ajustes_previstos": resultados.ajustes_previstos,
            "segundos": resultados.segundos,
        })
        manifiesto["artefactos"] = {n: sha256((carpeta / n).read_bytes()).hexdigest() for n in ARTEFACTOS}
        manifiesto["estado"] = "complete"
        _publicar_json_atomico(carpeta / "manifest.json", manifiesto)
    except OSError as error:
        raise ErrorRegistro("No se pudo guardar la evaluación temporal.") from error
    return replace(resultados, run_id=run_id)


def _registrar_acceso(
    directorio: Path, run_id: str, plan: PlanEvaluacion, control_reserva: tuple[Path, dict] | None = None,
) -> None:
    datos = {"fuente": plan.configuracion.sha256, "reserva_utc": plan_json(plan)["reserva_utc"]}
    accesos = directorio / "reservas"
    if control_reserva is not None:
        accesos, metadata = control_reserva
        datos["fuente"] = metadata["serie_id"]
    identificador = sha256(_json(datos)).hexdigest()
    accesos.mkdir(parents=True, exist_ok=True)
    try:
        with (accesos / f"{identificador}.json").open("xb") as archivo:
            archivo.write(_json({**datos, "run_id": run_id, "sha256_plan": plan.huella,
                                 "acceso_utc": datetime.now(UTC).isoformat(), "evento": "apertura_reserva"}))
    except FileExistsError as error:
        raise ValueError("Esta reserva ya fue abierta. Los nuevos ensayos corresponden a desarrollo.") from error


def cargar_backtest(run_id: str, directorio: Path) -> EvaluacionTemporal:
    _validar_id(run_id)
    carpeta = directorio / run_id
    try:
        manifiesto = _leer_json((carpeta / "manifest.json").read_bytes())
        if (manifiesto["estado"], manifiesto["run_id"], manifiesto["schema_version"]) != ("complete", run_id, 1):
            raise ValueError("El registro no está completo o su versión es incompatible.")
        if set(manifiesto["artefactos"]) != set(ARTEFACTOS):
            raise ValueError("El registro no contiene los artefactos esperados.")
        datos = {}
        for nombre in ARTEFACTOS:
            contenido = (carpeta / nombre).read_bytes()
            if sha256(contenido).hexdigest() != manifiesto["artefactos"][nombre]:
                raise ValueError(f"El artefacto {nombre} cambió después de guardar el resultado.")
            datos[nombre] = _leer_json(contenido)
        plan = reconstruir_plan(datos["plan.json"])
        if plan.huella != manifiesto["sha256_plan"]:
            raise ValueError("El plan no coincide con la huella congelada.")
        pasos = tuple(PasoEvaluado(**fila) for fila in datos["pasos.json"]["pasos"])
        modelos, horizontes = resumir_pasos(pasos)
        resultados = datos["resultados.json"]
        return EvaluacionTemporal(plan, pasos, tuple(resultados["cortes"]), modelos, horizontes,
                                  resultados["ajustes_previstos"], resultados["segundos"], run_id)
    except (OSError, KeyError, TypeError, ValueError) as error:
        raise ErrorRegistro(f"No se pudo recuperar la evaluación temporal. {error}") from error


def listar_backtests(directorio: Path) -> dict[str, str]:
    resultados = {}
    for ruta in directorio.glob("*/manifest.json"):
        try:
            resumen = _leer_json(ruta.read_bytes())
            _validar_id(ruta.parent.name)
            if (resumen["estado"], resumen["run_id"], resumen["schema_version"]) != ("complete", ruta.parent.name, 1):
                continue
            resultados[ruta.parent.name] = f"{resumen['creada_utc'][:16].replace('T', ' ')} UTC · {ruta.parent.name}"
        except (OSError, ValueError, KeyError, TypeError):
            continue
    return dict(sorted(resultados.items(), key=lambda entrada: entrada[1], reverse=True))
