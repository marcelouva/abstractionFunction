"""Salida B-UML: el diagrama de clases en model.py y un modelo de objetos de BESSER por instancia.

    <carpeta>/model.py              clases, asociaciones e invariantes, una sola vez
    <carpeta>/instance_3_Man.py     los objetos de la tercera instancia de Man.ser

El código lo escribe BESSER. Cada instancia empieza con el árbol de sus objetos, en el docstring, y sigue con
'from model import *', que define las clases que usa: por eso
se puede ejecutar sola, siempre que model.py esté a su lado."""
import os
from typing import Dict, List

from .abstraction import Abstraction
from .buml_model import OmittedValue, build_object_model
from .errors import SerDumpError
from .graph import ObjectGraph, ReadError
from .object_tree import tree_lines
from .writer import ObjectGraphWriter

MODEL_FILE = "model.py"
IMPORT_MODEL = "from model import *\n"
ROOT_MARK = "# ROOT"
OMITTED_MARK = "# OMITTED"


def ser_name(ser: str) -> str:
    """Nombre del .ser sin carpeta, paquete ni extensión: serializedObjects/paquete.Man.ser -> Man.

    Con archivos de BEAPI es el nombre de la clase: la CLI lo usa para elegir los .ser del modelo y este
    módulo, para nombrar las instancias."""
    return os.path.splitext(os.path.basename(ser))[0].rsplit(".", 1)[-1]


def check_distinct_names(ser_files: List[str]):
    """Comprueba que no haya dos .ser con el mismo nombre, como a.Man.ser y b.Man.ser: las instancias de uno
    pisarían las del otro. La CLI la llama antes de leer."""
    file_by_name: Dict[str, str] = {}
    for path in ser_files:
        name = ser_name(path)
        if name in file_by_name:
            raise SerDumpError(f"{file_by_name[name]} y {path} generarían los mismos archivos "
                               f"(instance_<i>_{name}.py): léalos por separado, en carpetas de salida distintas")
        file_by_name[name] = path


class ObjectModelWriter(ObjectGraphWriter):
    """Escribe model.py al abrir y un archivo por cada instancia que recibe. No acumula instancias en memoria."""

    def __init__(self, folder: str, domain):
        """folder: dónde escribir; si no existe, se crea. domain: el DomainModel del modelo de clases."""
        self.folder = folder
        self.domain = domain
        self.instances = 0
        self.omitted_count = 0

    def open(self, abstraction: Abstraction, source: str = ""):
        """Escribe model.py. Guarda la función de abstracción, necesaria para convertir cada grafo."""
        from besser.utilities.buml_code_builder.domain_model_builder import domain_model_to_code
        self.abstraction = abstraction
        path = os.path.join(self.folder, MODEL_FILE)
        try:
            domain_model_to_code(self.domain, path)
        except (OSError, ValueError) as e:
            raise SerDumpError(f"no se puede escribir el modelo de clases {path}: {e}")

    def write(self, graph: ObjectGraph):
        """Convierte la instancia en un modelo de objetos y lo escribe en instance_<i>_<nombre del .ser>.py.

        <i> es la posición de la instancia dentro de su .ser, desde 1."""
        name = f"instance_{graph.source_index}_{ser_name(graph.source)}"
        object_model, omitted = build_object_model(graph, self.abstraction, self.domain, name)
        self._write_instance(os.path.join(self.folder, f"{name}.py"), object_model, tree_docstring(graph),
                             instance_comments(graph.root, omitted))
        self.instances += 1
        self.omitted_count += len(omitted)

    def summary(self) -> List[str]:
        """La carpeta escrita y, si hubo, cuántos valores se omitieron."""
        lines = [f"modelos de objetos -> {self.folder} ({MODEL_FILE} y {self.instances} instancias)"]
        if self.omitted_count:
            lines.append(f"aviso: {self.omitted_count} valores se omitieron, porque falló su getter o B-UML no los "
                         "puede representar")
        return lines

    @staticmethod
    def _write_instance(path: str, object_model, docstring: str, comments: str):
        """Escribe el modelo de objetos con BESSER y le agrega el docstring, la importación de model.py y los
        comentarios."""
        from besser.utilities.buml_code_builder.domain_model_builder import object_model_to_code
        try:
            object_model_to_code(object_model, path)
            with open(path, encoding="utf-8") as f:
                code = f.read()
            with open(path, "w", encoding="utf-8") as f:
                f.write(docstring + IMPORT_MODEL + code + comments)
        except (OSError, ValueError) as e:
            raise SerDumpError(f"no se puede escribir el modelo de objetos {path}: {e}")


def tree_docstring(graph: ObjectGraph) -> str:
    """El árbol de la instancia, el mismo de instances_objects.txt, como docstring de su archivo. Lo usa el checker.

    Los valores pueden tener cualquier texto: se escapa lo que no puede ir tal cual en un docstring."""
    tree = "\n".join(tree_lines(graph))
    tree = tree.replace("\\", "\\\\").replace('"""', '\\"\\"\\"').replace("\0", "\\x00")
    return f'"""\n{tree}\n"""\n'


def instance_comments(root: str, omitted: List[OmittedValue]) -> str:
    """Datos de la instancia que no entran en un modelo de objetos, como comentarios al final del archivo:

        # ROOT Booking_1
        # OMITTED Booking_1.check_in: java.time.LocalDate
        # OMITTED Booking_1.rooms: getter failed: no existe el getter Booking.getRooms()

    ROOT es el objeto raíz. OMITTED, un atributo o rol que no está en el modelo de objetos, con el motivo: B-UML no puede
    representar su valor o falló su getter. Quien verifique la instancia lo necesita, porque sin ese dato el resultado de
    un invariante podría ser falso."""
    lines = [f"{ROOT_MARK} {root}\n"]
    for item in omitted:
        lines.append(f"{OMITTED_MARK} {item.oid}.{item.name}: {omission_reason(item.value)}\n")
    return "\n" + "".join(lines)


def omission_reason(value) -> str:
    """Por qué se omitió un valor, en una sola línea, porque se escribe en un comentario.

    De un ReadError, el mensaje del getter; de un OpaqueValue, su clase Java."""
    if isinstance(value, ReadError):
        return "getter failed: " + " ".join(value.message.split())
    return value.java_class
