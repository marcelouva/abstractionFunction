"""Salida de texto: Clase_n(atributo=valor, ..., rol=Objeto | rol=[Objetos])."""
import datetime
import json
from collections import Counter
from typing import List

from .abstraction import Abstraction
from .graph import ObjectGraph, ObjectInstance, OpaqueValue, ReadError
from .writer import ObjectGraphWriter


class TextFormatter:
    """Notación de texto de los objetos. La usan TextWriter y el informe de --conformance."""

    def __init__(self, abstraction: Abstraction):
        """abstraction: de ella toma la multiplicidad de cada rol, que decide cómo se escribe."""
        self.abstraction = abstraction

    def format_graph(self, graph: ObjectGraph) -> List[str]:
        """Una línea por cada objeto de la instancia, en el orden de recorrido. Es el bloque que escribe TextWriter."""
        return [self.format_object(obj) for obj in graph.objects.values()]

    def format_object(self, obj: ObjectInstance) -> str:
        """Un objeto en una línea: Clase_n(atributo=valor, ..., rol=Objeto | rol=[Objetos]).

        La usan format_graph para el .txt y el informe de --conformance para mostrar los objetos que violan un
        invariante. Un objeto que no está en la función de abstracción se escribe Clase_n(?)."""
        if not obj.known:
            return f"{obj.oid}(?)"
        parts = [f"{name}={self.format_value(v)}" for name, v in obj.attributes.items()]
        spec = self.abstraction.classes[obj.spec_class]
        for role, targets in obj.links.items():
            end = spec.association(role)
            if isinstance(targets, ReadError):
                parts.append(f"{role}=!error({targets.message})")
            elif end is not None and end.many:
                parts.append(f"{role}=[{', '.join(targets)}]")
            else:
                # un rol simple con más de un objeto es una anomalía del código Java: se deja a la vista
                parts.append(f"{role}={targets[0] if targets else 'null'}"
                             + (f" +{len(targets) - 1}" if len(targets) > 1 else ""))
        return f"{obj.oid}({', '.join(parts)})"

    @staticmethod
    def format_value(v) -> str:
        """El valor de un atributo en la notación del .txt: null, true/false, textos entre comillas, fechas ISO,
        !error(...) si el getter falló y <clase: texto> si el tipo no es del modelo."""
        if v is None:
            return "null"
        if isinstance(v, bool):
            return "true" if v else "false"
        if isinstance(v, str):
            return json.dumps(v, ensure_ascii=False)
        if isinstance(v, (datetime.date, datetime.time)):
            return v.isoformat()
        if isinstance(v, ReadError):
            return f"!error({v.message})"
        if isinstance(v, OpaqueValue):
            return f"<{v.java_class}: {v.text}>"
        return str(v)                                   # int, float, EnumValue


class TextWriter(ObjectGraphWriter):
    """Escribe cada instancia como un bloque de líneas, una por objeto, y al final un resumen."""

    def __init__(self, path: str):
        """path: el .txt a escribir. El archivo se crea recién en open()."""
        self.path = path
        self.file = None
        self.instances = 0
        self.per_class = Counter()
        self.current_source = None

    def open(self, abstraction: Abstraction, source: str = ""):
        """Crea el .txt y escribe el encabezado, que explica la notación."""
        self.formatter = TextFormatter(abstraction)
        self.file = open(self.path, "w", encoding="utf-8")
        self.file.write(
            f"# Objetos de {source}\n"
            "# Notación: Clase_n(atributo=valor, ..., rol=Objeto | rol=[Objetos])\n"
            "#   Clase_n numera los objetos dentro de cada instancia; null = sin valor; [] = sin enlaces.\n"
            "#   ? = la clase no está en la función de abstracción; !error = el getter falló.\n\n")

    def write(self, graph: ObjectGraph):
        """Escribe el bloque de una instancia: un título y una línea por objeto.

        Al leer una carpeta, agrega una sección cada vez que cambia el .ser de origen. También cuenta los objetos
        por clase para el total de close()."""
        self.instances += 1
        origin = ""
        if graph.source:
            if graph.source != self.current_source:
                self.current_source = graph.source
                self.file.write(f"# ===== {graph.source} =====\n\n")
            origin = f"{graph.source} #{graph.source_index}, "
        self.file.write(f"## Instancia {graph.index}  ({origin}raíz {graph.root}, {len(graph.objects)} objetos)\n")
        for obj in graph.objects.values():
            self.per_class[obj.class_name] += 1
        self.file.write("\n".join(self.formatter.format_graph(graph)) + "\n\n")
        self.file.flush()                               # si el proceso se corta, lo escrito queda en disco

    def close(self):
        """Escribe la línea de totales y cierra el .txt. No hace nada si no llegó a abrirse o ya se cerró."""
        if self.file is None:
            return
        summary = ", ".join(f"{name}={n}" for name, n in sorted(self.per_class.items()))
        self.file.write(f"# Total: {self.instances} instancias; objetos por clase: {summary or '-'}\n")
        self.file.close()
        self.file = None

    def summary(self) -> List[str]:
        """Indica dónde quedó el .txt."""
        return [f"texto -> {self.path}"]
