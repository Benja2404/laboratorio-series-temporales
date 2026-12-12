"""Activación local de paquetes de modelos con un adaptador Python de confianza."""

from collections import Counter
from collections.abc import Mapping
from functools import lru_cache
from hashlib import file_digest, sha256
from io import BytesIO
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
from threading import Lock
from types import ModuleType
from zipfile import BadZipFile, ZipFile

from laboratorio.modelos.darts import ID_ADAPTADOR_DARTS
from laboratorio.modelos.manifiesto import (
    ErrorManifiesto, ManifiestoModelo, leer_json_manifiesto, leer_manifiesto, manifiesto_json,
)
from laboratorio.modelos.registro import ADAPTADORES


CARPETA_PAQUETES = "paquetes"
NOMBRE_MANIFIESTO = "modelo.json"
NOMBRE_ADAPTADOR = "adaptador.py"
NOMBRE_PESOS = "pesos.safetensors"
HUELLA_ADAPTADOR = "sha256-adaptador.txt"
HUELLA_PESOS = "sha256-pesos.txt"
BLOQUE = 1024 * 1024
LIMITES = {NOMBRE_MANIFIESTO: BLOQUE, NOMBRE_ADAPTADOR: BLOQUE, NOMBRE_PESOS: 2 * 1024 * BLOQUE}
bloqueo_alta = Lock()
_carga = Lock()


def rutas_manifiestos(directorio: Path) -> list[Path]:
    sueltos = [ruta for ruta in directorio.iterdir() if ruta.suffix.lower() == ".json" and ruta.is_file()]
    paquetes = (directorio / CARPETA_PAQUETES).glob(f"*/{NOMBRE_MANIFIESTO}")
    return sorted([*sueltos, *paquetes])


def manifiestos_validos(directorio: Path) -> list[tuple[Path, ManifiestoModelo]]:
    leidos = []
    for ruta in rutas_manifiestos(directorio):
        try:
            leidos.append((ruta, leer_manifiesto(ruta)))
        except (OSError, ValueError):
            continue
    return leidos


def describir_paquete(contenido: bytes) -> tuple[ManifiestoModelo, bool]:
    """Lee el manifiesto y detecta el checkpoint sin cargar el adaptador."""
    try:
        with ZipFile(BytesIO(contenido)) as archivo:
            manifiesto = _manifiesto_paquete(archivo)
            return manifiesto, NOMBRE_PESOS in archivo.namelist()
    except (BadZipFile, RuntimeError, NotImplementedError) as error:
        raise ErrorManifiesto("No se pudo leer el paquete ZIP. Revisa que esté íntegro y sin cifrado.") from error


def instalar_paquete(
    contenido: bytes, directorio: Path, *, valores: Mapping[str, object] | None = None,
) -> tuple[ManifiestoModelo, Path]:
    """Publica los archivos en conjunto. El catálogo cargará el Python al resolver el adaptador."""
    try:
        with ZipFile(BytesIO(contenido)) as archivo:
            manifiesto = _manifiesto_paquete(archivo)
            if valores is not None:
                manifiesto = manifiesto.con_parametros(valores)
            adaptador = archivo.read(NOMBRE_ADAPTADOR)
            compile(adaptador, NOMBRE_ADAPTADOR, "exec", dont_inherit=True)
            with bloqueo_alta:
                destino = _publicar_paquete(archivo, manifiesto, adaptador, directorio)
    except (BadZipFile, RuntimeError, NotImplementedError) as error:
        raise ErrorManifiesto("No se pudo leer el paquete ZIP. Revisa que esté íntegro y sin cifrado.") from error
    except SyntaxError as error:
        raise ErrorManifiesto(f"El adaptador tiene un error de sintaxis en la línea {error.lineno}.") from error
    return manifiesto, destino / NOMBRE_MANIFIESTO


def _manifiesto_paquete(archivo: ZipFile) -> ManifiestoModelo:
    _validar_contenido(archivo)
    manifiesto = leer_json_manifiesto(archivo.read(NOMBRE_MANIFIESTO))
    if manifiesto.origen is not None or manifiesto.id_adaptador == ID_ADAPTADOR_DARTS:
        raise ErrorManifiesto("La referencia a un modelo de biblioteca se importa como JSON independiente.")
    return manifiesto


def _validar_contenido(archivo: ZipFile) -> None:
    nombres = Counter(archivo.namelist())
    if not {NOMBRE_MANIFIESTO, NOMBRE_ADAPTADOR} <= nombres.keys() or nombres.keys() - LIMITES.keys():
        raise ErrorManifiesto("Incluye modelo.json y adaptador.py en la raíz del ZIP. Puedes incluir pesos.safetensors.")
    if any(cantidad != 1 for cantidad in nombres.values()):
        raise ErrorManifiesto("El ZIP contiene archivos duplicados.")
    for entrada in archivo.infolist():
        if not 0 < entrada.file_size <= LIMITES[entrada.filename]:
            raise ErrorManifiesto(f"El tamaño de '{entrada.filename}' está fuera del límite admitido.")


def _publicar_paquete(
    archivo: ZipFile, manifiesto: ManifiestoModelo, adaptador: bytes, directorio: Path,
) -> Path:
    if manifiesto.id_adaptador in ADAPTADORES:
        raise ErrorManifiesto(f"Ya existe un adaptador incorporado con el identificador '{manifiesto.id_adaptador}'.")
    for ruta, existente in manifiestos_validos(directorio):
        if existente.id == manifiesto.id:
            raise ErrorManifiesto(f"Ya existe un modelo con el identificador '{manifiesto.id}'.")
        if ruta.parent.parent == directorio / CARPETA_PAQUETES and existente.id_adaptador == manifiesto.id_adaptador:
            raise ErrorManifiesto(f"Ya hay un paquete para el adaptador '{manifiesto.id_adaptador}'.")

    paquetes = directorio / CARPETA_PAQUETES
    paquetes.mkdir(exist_ok=True)
    destino = paquetes / sha256(manifiesto.id_adaptador.encode("utf-8")).hexdigest()[:24]
    with TemporaryDirectory(dir=paquetes, prefix=".alta-") as temporal:
        origen = Path(temporal) / "contenido"
        origen.mkdir()
        datos = json.dumps(manifiesto_json(manifiesto), ensure_ascii=False, indent=2, allow_nan=False)
        (origen / NOMBRE_MANIFIESTO).write_text(datos + "\n", encoding="utf-8")
        (origen / NOMBRE_ADAPTADOR).write_bytes(adaptador)
        (origen / HUELLA_ADAPTADOR).write_text(sha256(adaptador).hexdigest(), encoding="ascii")
        if NOMBRE_PESOS in archivo.namelist():
            huella = sha256()
            with archivo.open(NOMBRE_PESOS) as entrada, (origen / NOMBRE_PESOS).open("wb") as salida:
                while bloque := entrada.read(BLOQUE):
                    salida.write(bloque)
                    huella.update(bloque)
            (origen / HUELLA_PESOS).write_text(huella.hexdigest(), encoding="ascii")
        if destino.exists():
            raise ErrorManifiesto(f"Ya existe una carpeta para el adaptador '{manifiesto.id_adaptador}'.")
        origen.rename(destino)
    return destino


def cargar_adaptador(ruta: Path) -> type:
    """Carga una versión de un adaptador activado y la reutiliza entre recargas del catálogo."""
    fuente = ruta.read_bytes()
    aprobada = ruta.with_name(HUELLA_ADAPTADOR).read_text(encoding="ascii").strip()
    if sha256(fuente).hexdigest() != aprobada:
        raise ErrorManifiesto("El código cambió después de activar el paquete. Vuelve a importarlo.")
    huella = sha256(str(ruta.resolve()).encode("utf-8") + b"\0" + fuente).hexdigest()
    nombre = f"_laboratorio_adaptador_{huella}"
    with _carga:
        if nombre in sys.modules:
            return sys.modules[nombre].Adaptador
        modulo = ModuleType(nombre)
        modulo.__file__ = str(ruta.resolve())
        sys.modules[nombre] = modulo
        try:
            exec(compile(fuente, modulo.__file__, "exec", dont_inherit=True), modulo.__dict__)
            adaptador = getattr(modulo, "Adaptador", None)
            if not isinstance(adaptador, type):
                raise ErrorManifiesto("Exporta una clase Adaptador en adaptador.py.")
        except BaseException:
            sys.modules.pop(nombre, None)
            raise
    return adaptador


def pesos_del_paquete(directorio: Path) -> Path | None:
    recibo = directorio / HUELLA_PESOS
    ruta = directorio / NOMBRE_PESOS
    if not recibo.exists() and not ruta.exists():
        return None
    if not recibo.is_file() or not ruta.is_file():
        raise ErrorManifiesto("Faltan los pesos del paquete o su huella de instalación.")
    estado = ruta.stat()
    huella = _huella_archivo(ruta, estado.st_size, estado.st_mtime_ns, estado.st_ctime_ns)
    if huella != recibo.read_text(encoding="ascii").strip():
        raise ErrorManifiesto("Los pesos cambiaron después de activar el paquete. Vuelve a importarlo.")
    return ruta


@lru_cache(maxsize=16)
def _huella_archivo(ruta: Path, tamano: int, modificacion: int, creacion: int) -> str:
    # El estado del archivo invalida el resultado cuando cambia el checkpoint.
    with ruta.open("rb") as archivo:
        return file_digest(archivo, "sha256").hexdigest()
