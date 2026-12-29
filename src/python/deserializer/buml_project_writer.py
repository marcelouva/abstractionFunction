"""Salida B-UML: por cada .ser, un proyecto de BESSER (.py) que se importa en el editor web.

El proyecto contiene el modelo de clases y un modelo de objetos por instancia. El archivo lo escribe BESSER
(project_to_code), así que tiene el mismo formato que los proyectos que exporta el editor."""
import os
from typing import List

from .abstraction import Abstraction
from .buml_model import build_object_model
from .errors import SerDumpError
from .graph import ObjectGraph
from .writer import ObjectGraphWriter


def ser_name(ser: str) -> str:
    """Nombre del .ser sin carpeta, paquete ni extensión: serializedObjects/paquete.Man.ser -> Man.

    Con archivos de BEAPI es el nombre de la clase: la CLI lo usa para elegir los .ser del modelo y este
    módulo, para nombrar los proyectos y sus diagramas."""
    return os.path.splitext(os.path.basename(ser))[0].rsplit(".", 1)[-1]


def project_path(folder: str, ser: str) -> str:
    """Archivo del proyecto de un .ser: Man.ser -> <folder>/Man_project.py.

    La CLI lo usa para comprobar que no pise una entrada, y BumlProjectWriter para escribirlo."""
    return os.path.join(folder, f"{ser_name(ser)}_project.py")


class BumlProjectWriter(ObjectGraphWriter):
    """Escribe <carpeta>/<nombre del .ser>_project.py cuando termina de recibir las instancias de ese .ser."""

    def __init__(self, folder: str, domain, default_source: str):
        """domain: el DomainModel. default_source: el .ser de los grafos sin source (cuando se lee uno solo)."""
        self.folder = folder
        self.domain = domain
        self.default_source = default_source
        self.current_ser = None                 # el .ser cuyas instancias se están recibiendo
        self.object_models = []                 # los de current_ser
        self.written: List[str] = []            # líneas del resumen
        self.omitted_count = 0

    def open(self, abstraction: Abstraction, source: str = ""):
        """Guarda la función de abstracción, necesaria para convertir cada grafo. Todavía no escribe nada."""
        self.abstraction = abstraction

    def write(self, graph: ObjectGraph):
        """Convierte la instancia en un modelo de objetos y lo acumula para el proyecto de su .ser.

        Las instancias llegan ordenadas por archivo: cuando cambia el .ser, el anterior está completo y se escribe
        su proyecto."""
        ser = graph.source or self.default_source
        if ser != self.current_ser:
            self._write_project()
            self.current_ser = ser
        name = f"{ser_name(ser)}_instance_{graph.source_index or graph.index}"
        object_model, omitted = build_object_model(graph, self.abstraction, self.domain, name)
        self.object_models.append(object_model)
        self.omitted_count += len(omitted)

    def close(self):
        """Escribe el proyecto del último .ser, que no tiene un archivo siguiente que lo dispare."""
        self._write_project()

    def summary(self) -> List[str]:
        """Los proyectos escritos y, si hubo, cuántos valores no se pudieron representar en B-UML."""
        lines = [f"proyecto BESSER -> {line}" for line in self.written]
        if self.omitted_count:
            lines.append(f"aviso: {self.omitted_count} valores no se pueden representar en B-UML y se omitieron")
        return lines

    def _write_project(self):
        """Escribe con BESSER el proyecto de current_ser (modelo de clases y modelos de objetos acumulados) y vacía
        la lista para el siguiente. No hace nada si no hay instancias acumuladas."""
        if not self.object_models:
            return
        from besser.BUML.metamodel.project import Project
        from besser.utilities.buml_code_builder.project_builder import project_to_code
        path = project_path(self.folder, self.current_ser)
        project = Project(name=ser_name(self.current_ser), models=[self.domain, *self.object_models])
        try:
            project_to_code(project, path)
        except (OSError, ValueError) as e:
            raise SerDumpError(f"no se puede escribir el proyecto {path}: {e}")
        self.written.append(f"{path} ({len(self.object_models)} diagramas de objetos)")
        self.object_models = []
