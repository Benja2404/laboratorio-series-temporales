"""Lectura y validación de los manifiestos JSON de modelos."""

import json
from collections.abc import Mapping
from dataclasses import dataclass, replace
from math import isfinite
from pathlib import Path
from typing import cast

from laboratorio.modelos.contrato import ValorParametro


class ErrorManifiesto(ValueError):
    """El manifiesto o la parametrización incumplen el contrato del catálogo."""


@dataclass(frozen=True, slots=True)
class ParametroModelo:
    nombre: str
    tipo: str
    predeterminado: ValorParametro
    minimo: int | float | None = None
    maximo: int | float | None = None
    opciones: tuple[str, ...] = ()
    admite_nulo: bool = False
    requerido: bool = False

    def validar(self, valor: object) -> ValorParametro:
        campo = f"El parámetro '{self.nombre}'"
        if valor is None and self.requerido:
            raise ErrorManifiesto(f"{campo} requiere un valor.")
        if valor is None and self.admite_nulo:
            return None
        if self.tipo in {"int", "float"}:
            numero = _numero(valor, self.tipo, campo)
            if self.minimo is not None and numero < self.minimo:
                raise ErrorManifiesto(f"{campo} debe ser mayor o igual a {self.minimo}.")
            if self.maximo is not None and numero > self.maximo:
                raise ErrorManifiesto(f"{campo} debe ser menor o igual a {self.maximo}.")
            return numero
        if self.tipo == "bool" and isinstance(valor, bool):
            return valor
        if self.tipo == "str" and isinstance(valor, str):
            return valor
        if self.tipo == "enum":
            if isinstance(valor, str) and valor in self.opciones:
                return valor
            raise ErrorManifiesto(f"{campo} debe ser una de estas opciones ({', '.join(self.opciones)}).")
        raise ErrorManifiesto(f"{campo} debe tener tipo {self.tipo}.")


@dataclass(frozen=True, slots=True)
class OrigenBiblioteca:
    biblioteca: str
    clase: str
    version: str


@dataclass(frozen=True, slots=True)
class ManifiestoModelo:
    version: int
    id: str
    nombre: str
    id_adaptador: str
    parametros: tuple[ParametroModelo, ...]
    origen: OrigenBiblioteca | None = None

    def validar_parametros(self, valores: Mapping[str, object] | None = None) -> dict[str, ValorParametro]:
        """Valida los valores explícitos y completa los demás con sus predeterminados."""
        valores = {} if valores is None else valores
        desconocidos = valores.keys() - {parametro.nombre for parametro in self.parametros}
        if desconocidos:
            nombres = ", ".join(sorted(str(nombre) for nombre in desconocidos))
            raise ErrorManifiesto(f"Parámetros desconocidos para '{self.id}' ({nombres}).")
        return {
            parametro.nombre: parametro.validar(valores.get(parametro.nombre, parametro.predeterminado))
            for parametro in self.parametros
        }

    def con_parametros(self, valores: Mapping[str, object]) -> "ManifiestoModelo":
        """Guarda los valores elegidos como predeterminados del manifiesto."""
        efectivos = self.validar_parametros(valores)
        parametros = tuple(
            replace(parametro, predeterminado=efectivos[parametro.nombre], requerido=False)
            for parametro in self.parametros
        )
        return replace(self, parametros=parametros)


def manifiesto_json(manifiesto: ManifiestoModelo) -> dict:
    """Representa una configuración con el esquema JSON del catálogo."""
    parametros = []
    for parametro in manifiesto.parametros:
        datos = {"name": parametro.nombre, "type": parametro.tipo}
        if not parametro.requerido:
            datos["default"] = parametro.predeterminado
        if parametro.admite_nulo:
            datos["nullable"] = True
        if parametro.minimo is not None:
            datos["min"] = parametro.minimo
        if parametro.maximo is not None:
            datos["max"] = parametro.maximo
        if parametro.opciones:
            datos["options"] = list(parametro.opciones)
        parametros.append(datos)
    datos = {"schema_version": manifiesto.version, "id": manifiesto.id, "name": manifiesto.nombre,
             "adapter_id": manifiesto.id_adaptador, "parameters": parametros}
    if origen := manifiesto.origen:
        datos["source"] = {"library": origen.biblioteca, "class": origen.clase, "version": origen.version}
    return datos


def leer_manifiesto(ruta: Path) -> ManifiestoModelo:
    return leer_json_manifiesto(ruta.read_bytes())


def leer_json_manifiesto(datos: bytes) -> ManifiestoModelo:
    try:
        contenido = json.loads(
            datos.decode("utf-8-sig"), object_pairs_hook=_objeto_sin_claves_repetidas,
            parse_constant=_rechazar_constante,
        )
    except RecursionError as error:
        raise ErrorManifiesto("El manifiesto contiene demasiados niveles de anidamiento.") from error
    return interpretar_manifiesto(contenido)


def interpretar_manifiesto(contenido: object) -> ManifiestoModelo:
    """Valida un manifiesto leído del catálogo o del registro de una ejecución."""
    datos = _campos(contenido, {"schema_version", "id", "name", "adapter_id"}, {"parameters", "source"}, "Manifiesto")
    version = datos["schema_version"]
    if type(version) is not int or version not in (1, 2):
        raise ErrorManifiesto("Las versiones admitidas del esquema son 1 y 2 (schema_version).")
    origen = None
    if version == 2:
        fuente = _campos(datos.get("source"), {"library", "class", "version"}, set(), "Origen del modelo")
        origen = OrigenBiblioteca(
            _texto(fuente["library"], "library"), _texto(fuente["class"], "class"), _texto(fuente["version"], "version"),
        )
    elif "source" in datos:
        raise ErrorManifiesto("El origen de biblioteca requiere la versión 2 del manifiesto.")

    lista = datos.get("parameters", [])
    if not isinstance(lista, list):
        raise ErrorManifiesto("El campo 'parameters' debe ser una lista.")
    parametros = tuple(_leer_parametro(parametro, version) for parametro in lista)
    if len({parametro.nombre for parametro in parametros}) != len(parametros):
        raise ErrorManifiesto("Hay nombres de parámetros duplicados.")
    return ManifiestoModelo(
        version, _texto(datos["id"], "id"), _texto(datos["name"], "name"),
        _texto(datos["adapter_id"], "adapter_id"), parametros, origen,
    )


def _leer_parametro(objeto: object, version: int) -> ParametroModelo:
    requeridos = {"name", "type", "default"} if version == 1 else {"name", "type"}
    opcionales = {"min", "max", "options"}
    if version == 2:
        opcionales.update({"default", "nullable"})
    datos = _campos(objeto, requeridos, opcionales, "Parámetro")
    nombre = _texto(datos["name"], "name")
    tipo = _texto(datos["type"], "type")
    if tipo not in {"int", "float", "bool", "str", "enum"}:
        raise ErrorManifiesto(f"Tipo de parámetro desconocido para '{nombre}' ({tipo}).")
    if tipo not in {"int", "float"} and ("min" in datos or "max" in datos):
        raise ErrorManifiesto(f"Los límites de '{nombre}' requieren un parámetro numérico.")
    if tipo != "enum" and "options" in datos:
        raise ErrorManifiesto(f"Las opciones de '{nombre}' requieren un parámetro enum.")

    minimo = _numero(datos["min"], tipo, f"Mínimo de '{nombre}'") if "min" in datos else None
    maximo = _numero(datos["max"], tipo, f"Máximo de '{nombre}'") if "max" in datos else None
    if minimo is not None and maximo is not None and minimo > maximo:
        raise ErrorManifiesto(f"El mínimo de '{nombre}' supera el máximo.")

    opciones: tuple[str, ...] = ()
    if tipo == "enum":
        valores = datos.get("options")
        if not isinstance(valores, list) or not valores:
            raise ErrorManifiesto(f"El parámetro '{nombre}' debe declarar una lista de opciones.")
        opciones = tuple(_texto(valor, f"Opción de '{nombre}'") for valor in valores)
        if len(set(opciones)) != len(opciones):
            raise ErrorManifiesto(f"El parámetro '{nombre}' tiene opciones duplicadas.")

    admite_nulo = datos.get("nullable", False)
    if not isinstance(admite_nulo, bool):
        raise ErrorManifiesto(f"El campo 'nullable' de '{nombre}' debe ser booleano.")
    requerido = "default" not in datos
    parametro = ParametroModelo(
        nombre, tipo, cast(ValorParametro, datos.get("default")), minimo, maximo, opciones, admite_nulo, requerido,
    )
    if requerido:
        return parametro
    return replace(parametro, predeterminado=parametro.validar(parametro.predeterminado))


def _numero(valor: object, tipo: str, campo: str) -> int | float:
    if tipo == "int" and type(valor) is int:
        return valor
    if tipo == "float" and isinstance(valor, (int, float)) and not isinstance(valor, bool):
        try:
            decimal = float(valor)
        except OverflowError:
            decimal = float("inf")
        if isfinite(decimal):
            return decimal
    requerido = "un entero" if tipo == "int" else "un número finito"
    raise ErrorManifiesto(f"{campo} debe ser {requerido}.")


def _texto(valor: object, campo: str) -> str:
    if not isinstance(valor, str) or not valor.strip():
        raise ErrorManifiesto(f"El campo '{campo}' debe contener texto.")
    return valor.strip()


def _campos(objeto: object, requeridos: set[str], opcionales: set[str], contexto: str) -> dict[str, object]:
    if not isinstance(objeto, dict):
        raise ErrorManifiesto(f"{contexto} debe ser un objeto JSON.")
    faltan = requeridos - objeto.keys()
    sobran = objeto.keys() - requeridos - opcionales
    if faltan:
        raise ErrorManifiesto(f"{contexto} requiere estos campos ({', '.join(sorted(faltan))}).")
    if sobran:
        raise ErrorManifiesto(f"{contexto} contiene campos desconocidos ({', '.join(sorted(sobran))}).")
    return objeto


def _objeto_sin_claves_repetidas(pares: list[tuple[str, object]]) -> dict[str, object]:
    objeto = dict(pares)
    if len(objeto) != len(pares):
        raise ErrorManifiesto("El JSON contiene claves repetidas.")
    return objeto


def _rechazar_constante(valor: str) -> None:
    raise ErrorManifiesto(f"El valor {valor} no es un número JSON finito.")
