"""Salida B-UML: el diagrama de clases en model.py y un modelo de objetos de BESSER por instancia.

    <carpeta>/model.py              clases, asociaciones e invariantes, una sola vez
    <carpeta>/instance_3_Man.py     los objetos de la tercera instancia de Man.ser

El código lo escribe BESSER. Cada instancia empieza con 'from model import *', que define las clases que usa: por eso
se puede ejecutar sola, siempre que model.py esté a su lado."""
import os
from typing import Dict, List

from .abstraction import Abstraction
from .buml_model import OmittedValue, build_object_model
from .errors import SerDumpError
from .graph import ObjectGraph, OpaqueValue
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
        self._write_instance(os.path.join(self.folder, f"{name}.py"), object_model, instance_comments(graph.root, omitted))
        self.instances += 1
        self.omitted_count += len(omitted)

    def summary(self) -> List[str]:
        """La carpeta escrita y, si hubo, cuántos valores no se pudieron representar en B-UML."""
        lines = [f"modelos de objetos -> {self.folder} ({MODEL_FILE} y {self.instances} instancias)"]
        if self.omitted_count:
            lines.append(f"aviso: {self.omitted_count} valores no se pueden representar en B-UML y se omitieron")
        return lines

    @staticmethod
    def _write_instance(path: str, object_model, comments: str):
        """Escribe el modelo de objetos con BESSER y le agrega la importación de model.py y los comentarios."""
        from besser.utilities.buml_code_builder.domain_model_builder import object_model_to_code
        try:
            object_model_to_code(object_model, path)
            with open(path, encoding="utf-8") as f:
                code = f.read()
            with open(path, "w", encoding="utf-8") as f:
                f.write(IMPORT_MODEL + code + comments)
        except (OSError, ValueError) as e:
            raise SerDumpError(f"no se puede escribir el modelo de objetos {path}: {e}")


def instance_comments(root: str, omitted: List[OmittedValue]) -> str:
    """Datos de la instancia que no entran en un modelo de objetos, como comentarios al final del archivo:

        # ROOT Booking_1
        # OMITTED Booking_1.check_in: java.time.LocalDate

    ROOT es el objeto raíz, donde empieza el árbol. OMITTED, un valor que B-UML no puede representar: quien verifique
    la instancia lo necesita, porque sin él el resultado de un invariante podría ser falso. Los getters que fallaron
    no se anotan: se ven en el texto, como !error."""
    lines = [f"{ROOT_MARK} {root}\n"]
    for item in omitted:
        if isinstance(item.value, OpaqueValue):
            lines.append(f"{OMITTED_MARK} {item.oid}.{item.name}: {item.value.java_class}\n")
    return "\n" + "".join(lines)
