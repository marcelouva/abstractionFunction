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

    def __init__(self, folder: str, domain, default_source: str):
        """domain: el DomainModel. default_source: el .ser de los grafos sin source (cuando se lee uno solo)."""
        self.folder = folder
        self.domain = domain
        self.default_source = default_source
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
        ser = graph.source or self.default_source
        name = f"instance_{graph.source_index or graph.index}_{ser_name(ser)}"
        object_model, omitted = build_object_model(graph, self.abstraction, self.domain, name)
        self._write_instance(os.path.join(self.folder, f"{name}.py"), object_model, omitted)
        self.instances += 1
        self.omitted_count += len(omitted)

    def summary(self) -> List[str]:
        """La carpeta escrita y, si hubo, cuántos valores no se pudieron representar en B-UML."""
        lines = [f"modelos de objetos -> {self.folder or '.'} ({MODEL_FILE} y {self.instances} instancias)"]
        if self.omitted_count:
            lines.append(f"aviso: {self.omitted_count} valores no se pueden representar en B-UML y se omitieron")
        return lines

    @staticmethod
    def _write_instance(path: str, object_model, omitted: List[OmittedValue]):
        """Escribe el modelo de objetos con BESSER y le agrega la importación de model.py y los valores omitidos."""
        from besser.utilities.buml_code_builder.domain_model_builder import object_model_to_code
        try:
            object_model_to_code(object_model, path)
            with open(path, encoding="utf-8") as f:
                code = f.read()
            with open(path, "w", encoding="utf-8") as f:
                f.write(IMPORT_MODEL + code + omitted_comments(omitted))
        except (OSError, ValueError) as e:
            raise SerDumpError(f"no se puede escribir el modelo de objetos {path}: {e}")


def omitted_comments(omitted: List[OmittedValue]) -> str:
    """Comentarios con los valores que B-UML no puede representar, p. ej.

        # OMITTED Booking_1.check_in: java.time.LocalDate

    Quien verifique la instancia los necesita: sin esos valores, el resultado de un invariante podría ser falso.
    Los getters que fallaron no se anotan, porque --conformance tampoco los tiene en cuenta."""
    lines = [f"{OMITTED_MARK} {item.oid}.{item.name}: {item.value.java_class}\n"
             for item in omitted if isinstance(item.value, OpaqueValue)]
    return "\n" + "".join(lines) if lines else ""
