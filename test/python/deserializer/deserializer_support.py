"""Funciones comunes a los tests del deserializador, para cualquier caso de estudio.

Cada caso tiene una carpeta models/<caso>/ con todo lo que necesita el deserializador:

    <caso>.py       modelo de clases B-UML
    *.json          función de abstracción (una sola)
    *.class         clases Java del modelo
    *_test.ser      objetos serializados
"""
import functools
import runpy
import sys
import tempfile
from pathlib import Path

import pytest

PROJECT_ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(PROJECT_ROOT / "src" / "python"))

from deserializer.cli import main

MODELS = Path(__file__).parent / "models"
ROOT_MARK = "# ROOT "                       # comentario con el que el deserializador anota el objeto raíz

# Marca para los tests de instancias con enlaces que en Java están de un solo lado: BESSER siempre muestra los dos.
# strict: si el test llega a pasar, pytest lo informa como error, para que se quite la marca.
one_sided_links = pytest.mark.xfail(raises=AssertionError, strict=True,
                                    reason="el código Java no actualiza los dos extremos de la asociación")


# ========================================================================= deserialización
def deserialize(case, ser_name, instance):
    """Aplica el deserializador a models/<case>/<ser_name> y devuelve una de sus instancias.

    instance: su posición en el .ser, desde 1. Devuelve el nombre del objeto raíz y el ObjectModel de BESSER, que es
    compartido entre los tests: no hay que modificarlo."""
    return deserialize_file(case, ser_name)[instance]


@functools.cache                            # cada llamada compila el ayudante Java: una sola por .ser
def deserialize_file(case, ser_name):
    """Todas las instancias de un .ser: posición -> (raíz, ObjectModel)."""
    case_folder = MODELS / case
    (abstraction,) = case_folder.glob("*.json")
    with tempfile.TemporaryDirectory() as output:
        exit_code = main([str(case_folder / ser_name),
                          "--abstraction", str(abstraction),
                          "--model", str(case_folder / f"{case}.py"),
                          "--classpath", str(case_folder),
                          "--output", output])
        assert exit_code == 0, "el deserializador falló: ver el mensaje de error en stderr"

        instances = {}
        for path in Path(output, "objectModels").glob("instance_*.py"):
            position = int(path.name.split("_")[1])     # instance_<posición>_<nombre del .ser>.py
            instances[position] = load_instance(path)
        return instances


def load_instance(path):
    """Ejecuta un instance_*.py generado y devuelve su raíz y su ObjectModel."""
    sys.path.insert(0, str(path.parent))                # el archivo empieza con 'from model import *'
    try:
        object_model = runpy.run_path(str(path))["object_model"]
    finally:
        sys.path.remove(str(path.parent))
        sys.modules.pop("model", None)                  # cada .ser tiene su propio model.py

    lines = path.read_text(encoding="utf-8").splitlines()
    (root,) = [line.removeprefix(ROOT_MARK) for line in lines if line.startswith(ROOT_MARK)]
    return root, object_model


# ============================================================= lectura del modelo de BESSER
# El nombre de un objeto se lee con name_: si su clase tiene un atributo 'name', obj.name devuelve ese atributo.
def classes_of(object_model):
    """La clase de cada objeto: {"Adam_1": "Adam"}."""
    return {obj.name_: obj.classifier.name for obj in object_model.objects}


def attributes_of(object_model):
    """Los atributos de cada objeto, con sus valores: {"Adam_1": {"id": 0}}.

    Un literal de enumeración se devuelve como texto: "Genre.Fantasy"."""
    attributes = {}
    for obj in object_model.objects:
        attributes[obj.name_] = {slot.attribute.name: readable_value(slot.value.value) for slot in obj.slots}
    return attributes


def types_of(object_model):
    """Los tipos de los valores de cada atributo: {("id", int), ("genre", "Genre")}.

    Es el tipo de Python o, si el valor es un literal, el nombre de su enumeración. Complementa a attributes_of, porque
    en Python 1 == True y 1 == 1.0."""
    return {(slot.attribute.name, value_type(slot.value.value)) for obj in object_model.objects for slot in obj.slots}


def readable_value(value):
    """El valor de un atributo, fácil de comparar: los literales de enumeración de BESSER pasan a texto."""
    return f"{value.owner.name}.{value.name}" if is_enumeration_literal(value) else value


def value_type(value):
    """El tipo de Python del valor o, si es un literal, el nombre de su enumeración."""
    return value.owner.name if is_enumeration_literal(value) else type(value)


def is_enumeration_literal(value):
    from besser.BUML.metamodel.structural import EnumerationLiteral     # BESSER se puede importar después de deserializar
    return isinstance(value, EnumerationLiteral)


def links_of(object_model):
    """Los enlaces, ordenados: ("Adam_1", "spouse", "Eve_1") es Adam_1.spouse = Eve_1.

    Sólo por los roles navegables del modelo. Si una asociación es navegable en los dos sentidos, da un elemento por
    cada uno."""
    links = []
    for link in object_model.links:
        first, second = link.connections
        for source, target in ((first, second), (second, first)):
            if target.association_end.is_navigable:
                links.append((source.object.name_, target.association_end.name, target.object.name_))
    return sorted(links)
