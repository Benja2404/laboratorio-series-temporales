"""Identidad del entorno y del código que ejecutaron una comparación."""

from dataclasses import dataclass, fields
from hashlib import sha256
from importlib.metadata import distributions
from pathlib import Path
from platform import python_version
import subprocess

from laboratorio.evaluacion.motor import ResultadoExperimento


@dataclass(frozen=True, slots=True)
class EntornoEjecucion:
    python: str
    dependencias: tuple[tuple[str, str], ...]
    sistema_operativo: str
    arquitectura: str
    procesador: str
    dispositivo: str
    git_commit: str | None
    git_modificado: bool | None
    sha256_codigo: str | None


def capturar_entorno(raiz: Path, resultado: ResultadoExperimento) -> EntornoEjecucion:
    paquetes = ((distribucion.metadata["Name"], distribucion.version) for distribucion in distributions())
    versiones = tuple(sorted({(nombre, version) for nombre, version in paquetes if nombre and version}))
    commit = _git(raiz, "rev-parse", "HEAD")
    estado = _git(raiz, "status", "--porcelain", "--untracked-files=normal") if commit else None
    return EntornoEjecucion(
        python=python_version(), dependencias=versiones, sistema_operativo=resultado.sistema_operativo,
        arquitectura=resultado.arquitectura, procesador=resultado.procesador, dispositivo=resultado.dispositivo,
        git_commit=commit, git_modificado=bool(estado) if estado is not None else None,
        sha256_codigo=_huella_codigo(raiz),
    )


def diferencias_entorno(original: EntornoEjecucion, actual: EntornoEjecucion) -> tuple[str, ...]:
    return tuple(campo.name for campo in fields(original) if getattr(original, campo.name) != getattr(actual, campo.name))


def _git(raiz: Path, *argumentos: str) -> str | None:
    try:
        proceso = subprocess.run(
            ("git", "--no-optional-locks", "-C", str(raiz), *argumentos), check=True,
            stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
            encoding="utf-8", errors="replace", timeout=5, creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
        )
    except (OSError, subprocess.SubprocessError):
        return None
    return proceso.stdout.strip()


def _huella_codigo(raiz: Path) -> str | None:
    archivos = sorted((
        *raiz.glob("src/laboratorio/**/*.py"), *raiz.glob("app/*.py"), *raiz.glob("configuraciones/modelos/*.json"),
        *raiz.glob("configuraciones/modelos/historicos/*.json"),
        *raiz.glob("configuraciones/modelos/paquetes/*/modelo.json"),
        *raiz.glob("configuraciones/modelos/paquetes/*/adaptador.py"),
        *raiz.glob("configuraciones/modelos/paquetes/*/sha256-pesos.txt"),
        *raiz.glob("entornos/*/pyproject.toml"), *raiz.glob("entornos/*/uv.lock"),
        *(raiz / nombre for nombre in ("pyproject.toml", "uv.lock", ".python-version") if (raiz / nombre).is_file()),
    ))
    if not archivos:
        return None
    huella = sha256()
    try:
        for archivo in archivos:
            huella.update(archivo.relative_to(raiz).as_posix().encode("utf-8") + b"\0")
            huella.update(sha256(archivo.read_bytes()).digest())
    except OSError:
        return None
    return huella.hexdigest()
