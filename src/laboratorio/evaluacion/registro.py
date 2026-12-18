"""Registro local de ejecuciones y repetición con verificación de datos."""

from csv import Error as ErrorCSV
from dataclasses import asdict, dataclass, replace
from datetime import UTC, datetime
from hashlib import sha256
import json
from pathlib import Path
from tempfile import NamedTemporaryFile
from uuid import UUID, uuid4

from laboratorio.evaluacion.metricas import (
    POLITICA_ACIERTO, POLITICA_ACIERTO_HISTORICA, TOLERANCIA_HISTORICA_PCT,
    MetricasPronostico, calcular_aciertos, validar_tolerancia_porcentual,
)
from laboratorio.evaluacion.motor import ResultadoExperimento, ResultadoModelo, TiemposModelo, ejecutar_experimento
from laboratorio.evaluacion.serializacion import (
    configuracion_json, pronosticos_csv, reconstruir_configuracion, reconstruir_series,
)
from laboratorio.evaluacion.trazabilidad import EntornoEjecucion, capturar_entorno, diferencias_entorno
from laboratorio.fuentes.binance import RUTA_BTCUSDT_T01, leer_btcusdt_t01
from laboratorio.fuentes.lectura import leer_tabla
from laboratorio.modelos.catalogo import CatalogoModelos, cargar_catalogo
from laboratorio.modelos.contrato import AjusteValidado, CandidatoDeepAR, EnsayoOptuna

RUTA_EJECUCIONES = Path("data/ejecuciones")
VERSION_ESQUEMA = 2
ARTEFACTOS = ("config.json", "environment.json", "predictions.csv", "results.json")


class ErrorRegistro(ValueError):
    """La ejecución no pudo guardarse, cargarse o reconstruirse."""


@dataclass(frozen=True, slots=True)
class EjecucionRegistrada:
    run_id: str
    parent_run_id: str | None
    creada_utc: str
    resultado: ResultadoExperimento
    entorno: EntornoEjecucion
    cambios_entorno: tuple[str, ...] = ()


@dataclass(frozen=True, slots=True)
class ResumenEjecucion:
    run_id: str
    creada_utc: datetime | None
    estado: str


@dataclass(frozen=True, slots=True)
class ResultadoAciertoGuardado:
    run_id: str
    modelo_id: str
    tolerancia_pct: float
    aciertos: int
    total: int
    politica: str = POLITICA_ACIERTO


def guardar_resultado_acierto(
    ejecucion: EjecucionRegistrada, modelo_id: str, tolerancia_pct: float, directorio: Path,
) -> ResultadoAciertoGuardado:
    modelo = next((item for item in ejecucion.resultado.modelos if item.modelo.manifiesto.id == modelo_id), None)
    if modelo is None or modelo.estado != "success" or modelo.pronostico is None:
        raise ErrorRegistro("El modelo seleccionado no tiene un pronóstico evaluado en esta ejecución.")
    tolerancia = validar_tolerancia_porcentual(tolerancia_pct)
    aciertos = calcular_aciertos(ejecucion.resultado.observado, modelo.pronostico, tolerancia)
    informe = ResultadoAciertoGuardado(ejecucion.run_id, modelo_id, tolerancia, aciertos.aciertos, aciertos.total)
    ruta = _ruta_resultado_acierto(directorio, ejecucion.run_id, modelo_id)
    try:
        _publicar_json_atomico(ruta, {"schema_version": 2, **asdict(informe)})
    except OSError as error:
        raise ErrorRegistro("No se pudo guardar el resultado de acierto para esta ejecución.") from error
    return informe


def cargar_resultado_acierto(run_id: str, modelo_id: str, directorio: Path) -> ResultadoAciertoGuardado | None:
    ruta = _ruta_resultado_acierto(directorio, run_id, modelo_id)
    try:
        datos = _leer_json(ruta.read_bytes())
        version = datos.pop("schema_version")
        if type(version) is not int or version not in {1, 2}:
            raise ValueError("Versión de resultado incompatible.")
        if version == 1:
            datos["politica"] = POLITICA_ACIERTO_HISTORICA
        elif datos["politica"] != POLITICA_ACIERTO:
            raise ValueError("Política de acierto incompatible.")
        informe = ResultadoAciertoGuardado(**datos)
        if (informe.run_id, informe.modelo_id) != (run_id, modelo_id):
            raise ValueError("El resultado no pertenece a la ejecución y al modelo seleccionados.")
        validar_tolerancia_porcentual(informe.tolerancia_pct)
        if (type(informe.aciertos) is not int or type(informe.total) is not int
                or informe.total < 1 or not 0 <= informe.aciertos <= informe.total):
            raise ValueError("Cantidad de aciertos inválida.")
    except FileNotFoundError:
        return None
    except (OSError, ValueError, KeyError, TypeError) as error:
        raise ErrorRegistro("El resultado de acierto guardado no se pudo leer.") from error
    return informe


def _ruta_resultado_acierto(directorio: Path, run_id: str, modelo_id: str) -> Path:
    _validar_id(run_id)
    huella_modelo = sha256(modelo_id.encode("utf-8")).hexdigest()
    return directorio / run_id / f"acierto-{huella_modelo}.json"


def listar_ejecuciones(directorio: Path) -> tuple[ResumenEjecucion, ...]:
    """Lee los manifiestos locales y ordena las ejecuciones de más reciente a más antigua."""
    try:
        carpetas = list(directorio.iterdir())
    except FileNotFoundError:
        return ()
    except OSError as error:
        raise ErrorRegistro("No se pudo leer el historial local de ejecuciones.") from error

    ejecuciones = []
    for carpeta in carpetas:
        if not carpeta.is_dir():
            continue
        try:
            _validar_id(carpeta.name)
        except ErrorRegistro:
            continue
        ejecuciones.append(_resumir_ejecucion(carpeta))
    sin_fecha = datetime.min.replace(tzinfo=UTC)
    return tuple(sorted(ejecuciones, key=lambda ejecucion: (ejecucion.creada_utc or sin_fecha, ejecucion.run_id), reverse=True))


def _resumir_ejecucion(carpeta: Path) -> ResumenEjecucion:
    try:
        manifiesto = _leer_manifiesto(carpeta)
        fecha = datetime.fromisoformat(manifiesto["creada_utc"])
        estado = manifiesto["estado"]
        if fecha.tzinfo is None or estado not in ("complete", "incomplete"):
            raise ValueError("Fecha o estado inválido.")
        return ResumenEjecucion(carpeta.name, fecha.astimezone(UTC), estado)
    except FileNotFoundError:
        return ResumenEjecucion(carpeta.name, None, "incomplete")
    except (OSError, ValueError, KeyError, TypeError):
        return ResumenEjecucion(carpeta.name, None, "unavailable")


def guardar_ejecucion(resultado: ResultadoExperimento, directorio: Path, *, raiz_proyecto: Path) -> EjecucionRegistrada:
    """Conserva el resultado y su procedencia en una carpeta local con ID propio."""
    return _guardar(resultado, directorio, capturar_entorno(raiz_proyecto, resultado))


def _guardar(
    resultado: ResultadoExperimento, directorio: Path, entorno: EntornoEjecucion,
    *, parent_run_id: str | None = None, cambios_entorno: tuple[str, ...] = (),
) -> EjecucionRegistrada:
    try:
        directorio.mkdir(parents=True, exist_ok=True)
        run_id, carpeta = _reservar_carpeta(directorio)
    except OSError as error:
        raise ErrorRegistro("No se pudo crear la carpeta del registro local de ejecuciones.") from error

    creada = datetime.now(UTC).isoformat()
    manifiesto = {"schema_version": VERSION_ESQUEMA, "run_id": run_id, "parent_run_id": parent_run_id,
                  "creada_utc": creada, "estado": "incomplete", "cambios_entorno": cambios_entorno, "artefactos": {}}
    try:
        _publicar_manifiesto(carpeta, manifiesto)
        artefactos = {
            "config.json": _json(configuracion_json(resultado.configuracion)),
            "environment.json": _json(asdict(entorno)),
            "predictions.csv": pronosticos_csv(resultado),
            "results.json": _json(_resultados_json(resultado)),
        }
        hashes = {}
        for nombre, contenido in artefactos.items():
            (carpeta / nombre).write_bytes(contenido)
            hashes[nombre] = sha256(contenido).hexdigest()
        _publicar_manifiesto(carpeta, {**manifiesto, "estado": "complete", "artefactos": hashes})
    except (OSError, ValueError, TypeError) as error:
        raise ErrorRegistro(f"El registro de {run_id} quedó incompleto.") from error
    return EjecucionRegistrada(run_id, parent_run_id, creada, resultado, entorno, cambios_entorno)


def _reservar_carpeta(directorio: Path) -> tuple[str, Path]:
    for _ in range(8):
        run_id = uuid4().hex
        carpeta = directorio / run_id
        try:
            carpeta.mkdir()
        except FileExistsError:
            continue
        return run_id, carpeta
    raise ErrorRegistro("No se pudo reservar un identificador nuevo para la ejecución.")


def _json(datos: dict) -> bytes:
    return (json.dumps(datos, ensure_ascii=False, indent=2, allow_nan=False) + "\n").encode("utf-8")


def _publicar_manifiesto(carpeta: Path, manifiesto: dict) -> None:
    _publicar_json_atomico(carpeta / "manifest.json", manifiesto)


def _publicar_json_atomico(destino: Path, datos: dict) -> None:
    contenido = _json(datos)
    archivo = NamedTemporaryFile(dir=destino.parent, prefix="registro-", suffix=".tmp", delete=False)
    temporal = Path(archivo.name)
    try:
        with archivo:
            archivo.write(contenido)
        temporal.replace(destino)
    finally:
        temporal.unlink(missing_ok=True)


def _resultados_json(resultado: ResultadoExperimento) -> dict:
    return {
        "politica_acierto": resultado.politica_acierto,
        "tolerancia_inicial_pct": resultado.tolerancia_inicial_pct,
        "filas_entrenamiento": resultado.filas_entrenamiento,
        "preparacion_datos_segundos": resultado.preparacion_datos_segundos,
        "modelos": [
            {"id": modelo.modelo.manifiesto.id, "estado": modelo.estado, "motivo": modelo.motivo,
             "metricas": asdict(modelo.metricas) if modelo.metricas else None, "tiempos": asdict(modelo.tiempos),
             "diagnostico": modelo.diagnostico, "ensayos_fallidos": [asdict(e) for e in modelo.ensayos_fallidos],
             **({"ajuste_validado": asdict(modelo.ajuste_validado)} if modelo.ajuste_validado else {})}
            for modelo in resultado.modelos
        ],
    }


def _validar_id(run_id: str) -> None:
    try:
        valido = UUID(run_id).hex == run_id
    except (TypeError, ValueError, AttributeError):
        valido = False
    if not valido:
        raise ErrorRegistro("El identificador de ejecución no es válido.")


def _rechazar_constante(texto: str) -> None:
    raise ValueError(f"El registro contiene un número no finito ({texto}).")


def _leer_json(contenido: bytes) -> dict:
    datos = json.loads(contenido, parse_constant=_rechazar_constante)
    if not isinstance(datos, dict):
        raise ValueError("Se esperaba un objeto JSON.")
    return datos


def _leer_manifiesto(carpeta: Path) -> dict:
    manifiesto = _leer_json((carpeta / "manifest.json").read_bytes())
    version = manifiesto["schema_version"]
    if manifiesto["run_id"] != carpeta.name or type(version) is not int or version not in {1, VERSION_ESQUEMA}:
        raise ErrorRegistro("El identificador o la versión de esquema del registro es incompatible.")
    return manifiesto


def cargar_ejecucion(run_id: str, directorio: Path) -> EjecucionRegistrada:
    """Recupera una corrida completa después de verificar su esquema y sus archivos."""
    _validar_id(run_id)
    carpeta = directorio / run_id
    try:
        manifiesto = _leer_manifiesto(carpeta)
        if manifiesto["estado"] != "complete":
            raise ErrorRegistro("La ejecución tiene un registro incompleto.")
        padre = manifiesto["parent_run_id"]
        if padre is not None:
            _validar_id(padre)
        hashes = manifiesto["artefactos"]
        if set(hashes) != set(ARTEFACTOS):
            raise ErrorRegistro("El registro no contiene los artefactos esperados.")
        artefactos = {}
        for nombre in ARTEFACTOS:
            contenido = (carpeta / nombre).read_bytes()
            if sha256(contenido).hexdigest() != hashes[nombre]:
                raise ErrorRegistro(f"El archivo {nombre} fue alterado o está dañado.")
            artefactos[nombre] = contenido
        entorno_json = _leer_json(artefactos["environment.json"])
        entorno_json["dependencias"] = tuple(tuple(par) for par in entorno_json["dependencias"])
        entorno = EntornoEjecucion(**entorno_json)
        resultado = _cargar_resultado(artefactos, entorno)
        return EjecucionRegistrada(run_id, padre, manifiesto["creada_utc"], resultado, entorno,
                                   tuple(manifiesto["cambios_entorno"]))
    except ErrorRegistro:
        raise
    except FileNotFoundError as error:
        raise ErrorRegistro("La ejecución no existe o falta uno de sus archivos.") from error
    except (OSError, ValueError, KeyError, TypeError, AttributeError, ErrorCSV) as error:
        raise ErrorRegistro("El registro está dañado o no cumple el esquema de la ejecución.") from error


def _reconstruir_ensayos(datos: list[dict] | tuple) -> tuple[EnsayoOptuna, ...]:
    return tuple(EnsayoOptuna(
        ensayo["numero"], ensayo["rezagos"], ensayo["mae"], tuple(ensayo["mae_por_ventana"]),
        ensayo.get("estado", "complete"), ensayo.get("motivo"),
    ) for ensayo in datos)


def _cargar_resultado(artefactos: dict[str, bytes], entorno: EntornoEjecucion) -> ResultadoExperimento:
    configuracion = reconstruir_configuracion(_leer_json(artefactos["config.json"]))
    observado, pronosticos = reconstruir_series(artefactos["predictions.csv"], configuracion)
    datos = _leer_json(artefactos["results.json"])
    if [fila["id"] for fila in datos["modelos"]] != [modelo.manifiesto.id for modelo in configuracion.modelos]:
        raise ValueError("Los resultados no coinciden con los modelos configurados.")
    modelos = []
    for fila, modelo in zip(datos["modelos"], configuracion.modelos, strict=True):
        estado = fila["estado"]
        if estado not in {"success", "failed", "skipped"}:
            raise ValueError("Estado de modelo inválido.")
        pronostico = pronosticos[fila["id"]]
        metricas = MetricasPronostico(**fila["metricas"]) if fila["metricas"] is not None else None
        if (pronostico is not None, metricas is not None) != (estado == "success", estado == "success"):
            raise ValueError("Los pronósticos y métricas no coinciden con el estado del modelo.")
        ajuste = fila.get("ajuste_validado")
        ajuste_esperado = estado == "success" and (
            modelo.ajuste_automatico or modelo.optuna is not None or modelo.busqueda_temporal is not None
        )
        if (ajuste is not None) != ajuste_esperado:
            raise ValueError("El ajuste automático registrado no coincide con el estado del modelo.")
        ensayos = _reconstruir_ensayos(ajuste.get("ensayos_optuna", ())) if ajuste is not None else ()
        if bool(ensayos) != (estado == "success" and modelo.optuna is not None):
            raise ValueError("Los ensayos de Optuna no coinciden con la configuración registrada.")
        validado = AjusteValidado(
            tuple((nombre, valor) for nombre, valor in ajuste["parametros"]),
            ajuste["mae_validacion"],
            tuple((inicio, fin) for inicio, fin in ajuste["ventanas_utc"]),
            ensayos,
            tuple(CandidatoDeepAR(
                candidato["epocas"], candidato["rezagos_maximos"], tuple(candidato["mae_por_ventana"]),
                tuple(candidato["diagnostico_por_ventana"]),
            ) for candidato in ajuste.get("candidatos_deepar", ())),
        ) if ajuste is not None else None
        modelos.append(ResultadoModelo(
            modelo, estado, TiemposModelo(**fila["tiempos"]), pronostico, metricas, fila["motivo"], validado,
            fila.get("diagnostico", {}), _reconstruir_ensayos(fila.get("ensayos_fallidos", ())),
        ))
    return ResultadoExperimento(
        configuracion=configuracion, observado=observado, modelos=tuple(modelos),
        filas_entrenamiento=datos["filas_entrenamiento"], preparacion_datos_segundos=datos["preparacion_datos_segundos"],
        politica_acierto=datos.get("politica_acierto"),
        tolerancia_inicial_pct=validar_tolerancia_porcentual(
            datos.get("tolerancia_inicial_pct", TOLERANCIA_HISTORICA_PCT),
        ),
        sistema_operativo=entorno.sistema_operativo, arquitectura=entorno.arquitectura,
        procesador=entorno.procesador, dispositivo=entorno.dispositivo,
    )


def repetir_ejecucion(
    run_id: str, directorio: Path, *, raiz_proyecto: Path, archivo_original: bytes | None = None,
    catalogo: CatalogoModelos | None = None,
) -> EjecucionRegistrada:
    """Verifica los originales y llama al mismo motor antes de registrar la nueva corrida."""
    anterior = cargar_ejecucion(run_id, directorio)
    configuracion = anterior.resultado.configuracion
    try:
        if configuracion.fuente == "btcusdt_t01":
            lectura = leer_btcusdt_t01(raiz_proyecto / RUTA_BTCUSDT_T01)
        else:
            if archivo_original is None:
                raise ErrorRegistro("Adjunta el archivo original para repetir esta ejecución.")
            if sha256(archivo_original).hexdigest() != configuracion.sha256:
                raise ErrorRegistro("El archivo adjunto no coincide con el SHA-256 del original.")
            lectura = leer_tabla(archivo_original, configuracion.formato, configuracion.opciones_lectura,
                                 nombre=configuracion.nombre)
        if catalogo is None:
            ruta_catalogo = raiz_proyecto / "configuraciones" / "modelos"
            catalogo = cargar_catalogo(ruta_catalogo)
            ids_archivados = {m.manifiesto.id for m in configuracion.modelos}
            ids_activos = {m.manifiesto.id for m in catalogo.modelos}
            faltantes = ids_archivados - ids_activos
            ruta_historicos = ruta_catalogo / "historicos"
            if faltantes and ruta_historicos.is_dir():
                historicos = cargar_catalogo(ruta_historicos)
                modelos = tuple(m for m in historicos.modelos if m.manifiesto.id in faltantes)
                catalogo = replace(catalogo, modelos=(*catalogo.modelos, *modelos))
        resultado = replace(ejecutar_experimento(configuracion, lectura, catalogo),
                            tolerancia_inicial_pct=anterior.resultado.tolerancia_inicial_pct)
    except ErrorRegistro:
        raise
    except (OSError, ValueError) as error:
        raise ErrorRegistro(f"No se pudo repetir la ejecución. {error}") from error
    entorno = capturar_entorno(raiz_proyecto, resultado)
    cambios = diferencias_entorno(anterior.entorno, entorno)
    return _guardar(resultado, directorio, entorno, parent_run_id=run_id, cambios_entorno=cambios)
