"""Descubrimiento y ejecución de modelos de pronóstico de Darts."""

from collections.abc import Mapping
from dataclasses import dataclass, replace
from enum import Enum
from functools import lru_cache
from inspect import Parameter, isabstract, signature
from tempfile import TemporaryDirectory
from types import UnionType
from typing import Literal, Union, get_args, get_origin, get_type_hints

import pandas as pd

from laboratorio.modelos.contrato import CapacidadesModelo, ValorParametro
from laboratorio.modelos.aleatoriedad import usar_semilla
from laboratorio.modelos.manifiesto import ErrorManifiesto, ManifiestoModelo, OrigenBiblioteca, ParametroModelo


ID_ADAPTADOR_DARTS = "darts"
_TIPOS = {int: "int", float: "float", bool: "bool", str: "str"}
_OPCIONES_NO_COMPATIBLES = {
    "lags_past_covariates", "lags_future_covariates", "add_encoders", "output_chunk_shift", "use_static_covariates",
}


@dataclass(frozen=True, slots=True)
class FichaDarts:
    manifiesto: ManifiestoModelo
    clase: type
    enumeraciones: tuple[tuple[str, type[Enum]], ...]
    opciones_avanzadas: tuple[str, ...]


def listar_modelos_darts() -> tuple[str, ...]:
    """Lista las clases públicas sin importar las dependencias de cada modelo."""
    try:
        from darts.models import __all__ as modelos
    except (ImportError, OSError) as error:
        raise ErrorManifiesto("Darts no está disponible en este entorno.") from error
    return tuple(sorted(modelos, key=str.casefold))


@lru_cache(maxsize=64)
def describir_modelo_darts(nombre: str) -> FichaDarts:
    """Resuelve una clase publicada por la biblioteca instalada y lee su constructor."""
    if nombre not in listar_modelos_darts():
        raise ErrorManifiesto(f"Darts no publica una clase llamada '{nombre}' en este entorno.")
    try:
        import darts
        from darts import models
        from darts.models.forecasting.forecasting_model import ForecastingModel
        from darts.models.forecasting.sklearn_model import SKLearnClassifierModel, SKLearnModel

        clase = getattr(models, nombre)
    except (ImportError, OSError) as error:
        raise ErrorManifiesto(f"No se pudo cargar '{nombre}' de Darts. {error}") from error
    if not isinstance(clase, type) or not issubclass(clase, ForecastingModel) or isabstract(clase):
        raise ErrorManifiesto(f"'{nombre}' no es un modelo de pronóstico disponible en el entorno.")
    if issubclass(clase, SKLearnClassifierModel):
        raise ErrorManifiesto(f"'{nombre}' es un clasificador. El laboratorio evalúa pronósticos numéricos.")
    if any(base.__module__ == "darts.models.forecasting.foundation_model" for base in clase.__mro__):
        raise ErrorManifiesto(f"'{nombre}' requiere una integración de modelo preentrenado.")

    try:
        firma = signature(clase.__init__)
    except (TypeError, ValueError) as error:
        raise ErrorManifiesto(f"No se pudo leer el constructor de '{nombre}'.") from error
    try:
        anotaciones = get_type_hints(clase.__init__)
    except (NameError, TypeError, AttributeError):
        anotaciones = {}

    parametros = []
    enumeraciones = []
    avanzados = []
    for arg in firma.parameters.values():
        if arg.name == "self" or arg.kind == Parameter.VAR_POSITIONAL:
            continue
        if arg.kind == Parameter.VAR_KEYWORD or arg.name in _OPCIONES_NO_COMPATIBLES:
            avanzados.append(arg.name)
            continue
        parametro, enumeracion = _describir_parametro(arg, anotaciones.get(arg.name, arg.annotation))
        if arg.name == "lags" and issubclass(clase, SKLearnModel) and parametro is not None:
            # En modo univariado no hay rezagos de covariables que sustituyan los del objetivo.
            parametro = replace(parametro, predeterminado=None, requerido=True, admite_nulo=False, minimo=1)
        if parametro is None or arg.kind == Parameter.POSITIONAL_ONLY:
            if arg.default is Parameter.empty:
                raise ErrorManifiesto(f"'{nombre}' requiere definir '{arg.name}' en un adaptador propio.")
            avanzados.append(arg.name)
            continue
        parametros.append(parametro)
        if enumeracion is not None:
            enumeraciones.append((arg.name, enumeracion))

    origen = OrigenBiblioteca(ID_ADAPTADOR_DARTS, nombre, darts.__version__)
    manifiesto = ManifiestoModelo(2, nombre, nombre, ID_ADAPTADOR_DARTS, tuple(parametros), origen)
    return FichaDarts(manifiesto, clase, tuple(enumeraciones), tuple(avanzados))


def _describir_parametro(arg: Parameter, anotacion: object) -> tuple[ParametroModelo | None, type[Enum] | None]:
    requerido = arg.default is Parameter.empty
    valor = None if requerido else arg.default
    alternativas = get_args(anotacion) if get_origin(anotacion) in (Union, UnionType) else (anotacion,)
    admite_nulo = not requerido and (valor is None or type(None) in alternativas)
    tipos = [tipo for tipo in alternativas if tipo in _TIPOS]

    enumeracion = next((tipo for tipo in alternativas if isinstance(tipo, type) and issubclass(tipo, Enum)), None)
    if enumeracion is None and isinstance(valor, Enum):
        enumeracion = type(valor)
    if enumeracion is not None:
        return ParametroModelo(
            arg.name, "enum", valor.name if isinstance(valor, enumeracion) else valor,
            opciones=tuple(opcion.name for opcion in enumeracion), admite_nulo=admite_nulo, requerido=requerido,
        ), enumeracion
    if get_origin(anotacion) is Literal:
        opciones = get_args(anotacion)
        if opciones and all(isinstance(opcion, str) for opcion in opciones):
            return ParametroModelo(arg.name, "enum", valor, opciones=opciones, requerido=requerido), None
        return None, None

    if type(valor) in _TIPOS:
        tipo = float if type(valor) is int and float in tipos and int not in tipos else type(valor)
    elif valor is None and len(tipos) == 1:
        tipo, = tipos
    else:
        return None, None
    return ParametroModelo(arg.name, _TIPOS[tipo], valor, admite_nulo=admite_nulo, requerido=requerido), None


def ficha_para_origen_darts(origen: OrigenBiblioteca) -> FichaDarts:
    if origen.biblioteca != ID_ADAPTADOR_DARTS:
        raise ErrorManifiesto(f"La biblioteca '{origen.biblioteca}' aún no está integrada.")
    ficha = describir_modelo_darts(origen.clase)
    if origen != ficha.manifiesto.origen:
        raise ErrorManifiesto(f"'{origen.clase}' requiere Darts {origen.version}. El entorno usa {ficha.manifiesto.origen.version}.")
    return ficha


def preparar_modelo_darts(manifiesto: ManifiestoModelo) -> ManifiestoModelo:
    """Completa el formulario con los parámetros publicados por el constructor."""
    if manifiesto.origen is None:
        raise ErrorManifiesto("Indica la clase y versión de Darts en el origen del modelo.")
    base = ficha_para_origen_darts(manifiesto.origen).manifiesto
    if manifiesto.id_adaptador != ID_ADAPTADOR_DARTS:
        raise ErrorManifiesto("Los modelos descubiertos en Darts usan 'darts' como adapter_id.")
    recibidos = {parametro.nombre: parametro for parametro in manifiesto.parametros}
    desconocidos = recibidos.keys() - {parametro.nombre for parametro in base.parametros}
    if desconocidos:
        nombres = ", ".join(sorted(desconocidos))
        raise ErrorManifiesto(f"Parámetros desconocidos para '{manifiesto.origen.clase}' ({nombres}).")

    parametros = []
    for parametro in base.parametros:
        recibido = recibidos.get(parametro.nombre)
        if recibido is not None and not recibido.requerido:
            valor = parametro.validar(recibido.predeterminado)
            parametro = replace(parametro, predeterminado=valor, requerido=False)
        parametros.append(parametro)
    return replace(manifiesto, parametros=tuple(parametros))


def normalizar_modelo_darts(manifiesto: ManifiestoModelo) -> ManifiestoModelo:
    preparado = preparar_modelo_darts(manifiesto)
    preparado.validar_parametros()
    return preparado


def _serie_darts(entrenamiento: pd.DataFrame, objetivo: str):
    from darts import TimeSeries

    if len(entrenamiento) < 3:
        raise ValueError("Darts necesita al menos tres observaciones de entrenamiento.")
    serie = entrenamiento[objetivo].copy()
    serie.index = serie.index.tz_convert("UTC").tz_localize(None)
    frecuencia = pd.infer_freq(serie.index)
    if frecuencia is None:
        raise ValueError("Darts necesita un historial con frecuencia regular.")
    return TimeSeries.from_series(serie, freq=frecuencia)


class _PronosticoDarts:
    capacidades = CapacidadesModelo(fit_required=True, dependencias=("darts",))

    @property
    def diagnostico_laboratorio(self) -> dict:
        ajuste = getattr(self.modelo, "model", None)
        retorno = getattr(ajuste, "mle_retvals", None)
        if retorno is None:
            return {}
        if not hasattr(retorno, "get"):
            return {}
        convergio = retorno.get("converged", retorno.get("success"))
        if convergio is None:
            return {}
        return {"convergencia": bool(convergio),
                "avisos": [] if convergio else ["El optimizador estadístico no declaró convergencia."]}

    def predict(
        self,
        contexto: pd.DataFrame,
        *,
        objetivo: str,
        fechas_futuras: pd.DatetimeIndex,
        parametros: Mapping[str, ValorParametro],
        exogenas_futuras: pd.DataFrame | None = None,
    ) -> pd.Series:
        pronostico = self.modelo.predict(len(fechas_futuras))
        fechas = fechas_futuras.tz_convert("UTC").tz_localize(None)
        if len(pronostico) != len(fechas) or not (pronostico.time_index == fechas).all():
            raise ValueError("Las fechas de prueba deben continuar la frecuencia del historial.")
        return pd.Series(pronostico.univariate_values(), index=fechas_futuras, name=objetivo)


class SuavizamientoExponencial(_PronosticoDarts):
    def fit(
        self, entrenamiento: pd.DataFrame, *, objetivo: str, parametros: Mapping[str, ValorParametro],
    ) -> None:
        from darts.models import ExponentialSmoothing
        from darts.utils.utils import ModelMode, SeasonalityMode

        serie = _serie_darts(entrenamiento, objetivo)
        tendencia = ModelMode.ADDITIVE if parametros["tendencia"] else ModelMode.NONE
        self.modelo = ExponentialSmoothing(trend=tendencia, seasonal=SeasonalityMode.NONE).fit(serie)


class RecurrenteDarts(_PronosticoDarts):
    capacidades = CapacidadesModelo(fit_required=True, dependencias=("darts", "torch", "lightning"))

    @staticmethod
    def minimo_historial(parametros, horizonte):
        entrada, entrenamiento = int(parametros["entrada"]), int(parametros["longitud_entrenamiento"])
        if entrenamiento < entrada:
            raise ValueError("Darts requiere longitud de entrenamiento mayor o igual a la ventana de entrada.")
        return entrenamiento + 1

    def fit(self, entrenamiento, *, objetivo, parametros):
        from darts.models import RNNModel

        minimo = self.minimo_historial(parametros, 1)
        if len(entrenamiento) < minimo:
            raise ValueError(f"La red recurrente requiere al menos {minimo} observaciones.")
        serie = _serie_darts(entrenamiento, objetivo)
        semilla = int(parametros["semilla"])
        with usar_semilla(semilla), TemporaryDirectory(prefix="laboratorio-recurrente-") as carpeta:
            self.modelo = RNNModel(
                model=str(parametros["celda"]), hidden_dim=int(parametros["unidades"]),
                n_rnn_layers=int(parametros["capas"]), input_chunk_length=int(parametros["entrada"]),
                training_length=int(parametros["longitud_entrenamiento"]), n_epochs=int(parametros["epocas"]),
                batch_size=int(parametros["lote"]), optimizer_kwargs={"lr": float(parametros["tasa"])},
                random_state=semilla, work_dir=carpeta, save_checkpoints=False, force_reset=True,
                pl_trainer_kwargs={"accelerator": "cpu", "devices": 1, "deterministic": True, "logger": False,
                                   "enable_progress_bar": False, "enable_model_summary": False},
            )
            self.modelo.fit(serie, verbose=False)

    @property
    def diagnostico_laboratorio(self) -> dict:
        parametros = self.modelo.model_params
        return {
            "celda": parametros["model"], "entrada": self.modelo.input_chunk_length,
            "longitud_entrenamiento": self.modelo.training_length, "epocas": self.modelo.n_epochs,
            "lote": self.modelo.batch_size, "tasa": parametros["optimizer_kwargs"]["lr"],
            "semilla": parametros["random_state"], "estrategia": "recursiva Darts con salida de un paso",
        }


@lru_cache(maxsize=64)
def adaptador_darts(origen: OrigenBiblioteca) -> type:
    ficha = ficha_para_origen_darts(origen)
    enumeraciones = dict(ficha.enumeraciones)

    class AdaptadorDarts(_PronosticoDarts):
        def fit(
            self, entrenamiento: pd.DataFrame, *, objetivo: str, parametros: Mapping[str, ValorParametro],
        ) -> None:
            serie = _serie_darts(entrenamiento, objetivo)
            argumentos = {
                nombre: enumeraciones[nombre][valor] if nombre in enumeraciones and valor is not None else valor
                for nombre, valor in parametros.items()
            }
            self.modelo = ficha.clase(**argumentos).fit(serie)

    return AdaptadorDarts
