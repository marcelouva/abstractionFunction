"""Salida de texto: cada instancia, dibujada como un árbol (ver object_tree)."""
from collections import Counter
from typing import List

from .abstraction import Abstraction
from .graph import ObjectGraph, ObjectInstance, ReadError
from .object_tree import ALREADY_SHOWN, CYCLE, format_value, tree_lines
from .writer import ObjectGraphWriter


class TextFormatter:
    """Notación de los objetos en una línea. La usa el informe de --conformance."""

    def __init__(self, abstraction: Abstraction):
        """abstraction: de ella toma la multiplicidad de cada rol, que decide cómo se escribe."""
        self.abstraction = abstraction

    def format_object(self, obj: ObjectInstance) -> str:
        """Un objeto en una línea: Clase_n(atributo=valor, ..., rol=Objeto | rol=[Objetos]).

        El informe de --conformance la usa para mostrar los objetos que violan un invariante. Un objeto que no está en
        la función de abstracción se escribe Clase_n(?)."""
        if not obj.known:
            return f"{obj.oid}(?)"
        parts = [f"{name}={format_value(v)}" for name, v in obj.attributes.items()]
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


class TextWriter(ObjectGraphWriter):
    """Escribe cada instancia como un árbol y al final un resumen."""

    def __init__(self, path: str):
        """path: el .txt a escribir. El archivo se crea recién en open()."""
        self.path = path
        self.file = None
        self.instances = 0
        self.per_class = Counter()
        self.current_source = None

    def open(self, abstraction: Abstraction, source: str = ""):
        """Crea el .txt y escribe el encabezado, que explica la notación."""
        self.file = open(self.path, "w", encoding="utf-8")
        self.file.write(
            f"# Objetos de {source}\n"
            "# Cada instancia es un árbol que empieza en su objeto raíz. Notación: rol: Clase_n (atributo=valor, ...)\n"
            "#   Clase_n numera los objetos dentro de cada instancia; null = sin valor.\n"
            "#   Los roles sin enlaces no se dibujan.\n"
            f"#   {CYCLE} = el objeto está más arriba en la misma rama; la rama se corta ahí.\n"
            f"#   {ALREADY_SHOWN} = el objeto está dibujado en otra rama; la rama se corta ahí.\n"
            "#   ? = la clase no está en la función de abstracción; !error = el getter falló.\n\n")

    def write(self, graph: ObjectGraph):
        """Escribe el bloque de una instancia: un título y su árbol.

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
        self.file.write("\n".join(tree_lines(graph)) + "\n\n")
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
