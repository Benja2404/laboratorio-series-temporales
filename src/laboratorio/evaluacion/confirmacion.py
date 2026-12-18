"""Entrada confirmatoria con congelación y registro común al proyecto."""

from collections.abc import Callable
from dataclasses import dataclass
from importlib.metadata import PackageNotFoundError, version
from pathlib import Path
from platform import python_version

from laboratorio.evaluacion.backtesting import EvaluacionTemporal
from laboratorio.evaluacion.protocolo import PlanEvaluacion
from laboratorio.evaluacion.registro_temporal import ejecutar_backtest
from laboratorio.evaluacion.trazabilidad import _huella_codigo
from laboratorio.fuentes.lectura import LecturaTabla
from laboratorio.modelos.catalogo import CatalogoModelos


@dataclass(frozen=True, slots=True)
class Confirmacion:
    serie_id: str
    candidato: str
    preset_vigente: str
    disponibilidad_documentada: str


def ejecutar_confirmacion(
    plan: PlanEvaluacion, declaracion: Confirmacion, leer: Callable[[], LecturaTabla],
    catalogo: CatalogoModelos, directorio: Path, *, raiz_proyecto: Path,
) -> EvaluacionTemporal:
    if plan.modo != "confirmatorio" or not callable(leer):
        raise ValueError("Se requiere un plan confirmatorio y una lectura diferida.")
    if not declaracion.serie_id.strip() or not declaracion.disponibilidad_documentada.strip():
        raise ValueError("Declara una identidad estable de la serie y cómo se conoce su disponibilidad.")
    if not plan.configuracion.unidad_objetivo or plan.presupuesto_ajustes is None:
        raise ValueError("Declara la unidad y el presupuesto antes de abrir la reserva.")
    ids = {m.manifiesto.id for m in plan.configuracion.modelos}
    if declaracion.candidato in {"naive", declaracion.preset_vigente} or ids != {
        "naive", declaracion.candidato, declaracion.preset_vigente,
    }:
        raise ValueError("Congela un candidato, Naive y el preset vigente para confirmar.")
    versiones = {}
    for paquete in ("numpy", "pandas", "optuna", "darts", "statsmodels", "scikit-learn", "xgboost",
                    "torch", "timesfm", "gluonts"):
        try:
            versiones[paquete] = version(paquete)
        except PackageNotFoundError:
            continue
    return ejecutar_backtest(
        plan, leer, catalogo, directorio, raiz_proyecto=raiz_proyecto,
        control_reserva=(raiz_proyecto / "data" / "implementacion" / "p5" / "reservas", {
            "serie_id": declaracion.serie_id.strip().casefold(), "candidato": declaracion.candidato,
            "preset_vigente": declaracion.preset_vigente,
            "disponibilidad_documentada": declaracion.disponibilidad_documentada,
            "refit": "historial autorizado por origen; receta congelada por modelo",
            "cobertura": "completa", "versiones": {"python": python_version(), **versiones},
            "sha256_codigo": _huella_codigo(raiz_proyecto),
        }),
    )
