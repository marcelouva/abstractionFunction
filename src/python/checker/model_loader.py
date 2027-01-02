"""Levanta los archivos de objectModels/: model.py, una sola vez, y el modelo de objetos de cada instancia."""
import importlib
import os
import re
import runpy
import sys
from dataclasses import dataclass
from typing import Any, List

from deserializer.besser_path import make_besser_importable
from deserializer.errors import SerDumpError
from deserializer.object_model_writer import MODEL_FILE, OMITTED_MARK

INSTANCE_FILE = re.compile(r"instance_(?P<index>\d+)_(?P<ser>.+)\.py")


@dataclass(frozen=True)
class InstanceFile:
    """Un instance_<index>_<ser>.py, todavía sin ejecutar."""
    path: str
    ser: str
    index: int                      # posición de la instancia dentro de su .ser, desde 1


@dataclass(frozen=True)
class Instance:
    """Una instancia lista para evaluar."""
    name: str                       # el de su archivo: instance_3_Man
    object_model: Any               # ObjectModel de BESSER
    tree: List[str]                 # sus objetos, como los dibujó deserializer en instances_objects.txt
    omitted: List[str]              # valores que faltan, con el motivo: 'Booking_1.check_in: java.time.LocalDate'

    @property
    def size(self) -> int:
        """Cuántos objetos tiene."""
        return len(self.object_model.objects)


class ModelLoader:
    """Lee una carpeta objectModels. Al crearlo carga model.py, que comparten todas las instancias."""

    def __init__(self, folder: str):
        """Comprueba que la carpeta esté completa y carga el modelo de clases en self.domain."""
        self.folder = folder
        self.files = find_instance_files(folder)
        make_besser_importable()
        self.domain = self._load_domain()

    def load(self, file: InstanceFile) -> Instance:
        """Ejecuta el archivo de una instancia: su 'from model import *' usa el model.py ya cargado.

        El árbol de objetos es el docstring del archivo."""
        try:
            variables = runpy.run_path(file.path)
            object_model = variables["object_model"]
            with open(file.path, encoding="utf-8") as f:
                lines = f.read().splitlines()
        except Exception as e:
            raise SerDumpError(f"no se puede cargar la instancia {file.path}: {type(e).__name__}: {e}")
        if not variables["__doc__"]:
            raise SerDumpError(f"{file.path} no tiene el árbol de objetos: vuelva a ejecutar deserializer")
        name = os.path.splitext(os.path.basename(file.path))[0]
        tree = variables["__doc__"].strip("\n").split("\n")
        return Instance(name, object_model, tree, marked_values(lines, OMITTED_MARK))

    def _load_domain(self):
        """El DomainModel de model.py. Deja la carpeta en sys.path, para que las instancias puedan importarlo."""
        path = os.path.join(self.folder, MODEL_FILE)
        sys.path.insert(0, os.path.abspath(self.folder))
        write_bytecode, sys.dont_write_bytecode = sys.dont_write_bytecode, True     # sin __pycache__ en la salida
        try:
            return importlib.import_module(os.path.splitext(MODEL_FILE)[0]).domain_model
        except Exception as e:
            raise SerDumpError(f"no se puede cargar el modelo de clases {path}: {type(e).__name__}: {e}")
        finally:
            sys.dont_write_bytecode = write_bytecode


def marked_values(lines: List[str], mark: str) -> List[str]:
    """Lo que sigue a la marca en los comentarios que agregó deserializer: '# OMITTED x' -> 'x'."""
    return [line[len(mark):].strip() for line in lines if line.startswith(mark + " ")]


def find_instance_files(folder: str) -> List[InstanceFile]:
    """Los archivos de las instancias, ordenados por .ser y posición. Es un error que falte model.py o que no haya
    ninguna instancia."""
    if not os.path.isdir(folder):
        raise SerDumpError(f"no existe la carpeta {folder}: genérela con python -m deserializer")
    if not os.path.isfile(os.path.join(folder, MODEL_FILE)):
        raise SerDumpError(f"falta {MODEL_FILE} en {folder}: indique la carpeta objectModels que escribió deserializer")
    files = []
    for name in os.listdir(folder):
        match = INSTANCE_FILE.fullmatch(name)
        if match:
            files.append(InstanceFile(os.path.join(folder, name), match["ser"], int(match["index"])))
    if not files:
        raise SerDumpError(f"no hay instancias (instance_<i>_<nombre>.py) en {folder}")
    return sorted(files, key=lambda file: (file.ser, file.index))
