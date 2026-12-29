"""Dibuja una instancia como un árbol de texto, al estilo del comando tree de Linux.

    Adam_1 (id=0)
    ├── parents: Adam_2 (id=0)
    │   └── spouse: Adam_4 (id=0)
    │       └── spouse: Adam_2 (ciclo)
    └── spouse: Adam_3 (id=0)
        └── spouse: Adam_1 (ciclo)

La raíz es el objeto raíz de la instancia y cada rama lleva el nombre del rol. Un grafo puede tener ciclos y objetos
compartidos, así que cada objeto se dibuja completo una sola vez: cuando vuelve a aparecer, la rama se corta."""
import datetime
import json
from typing import List, Optional, Set

from anytree import ContStyle, Node, RenderTree

from .graph import ObjectGraph, ObjectInstance, OpaqueValue, ReadError

CYCLE = "(ciclo)"                       # el objeto está más arriba en la misma rama
ALREADY_SHOWN = "(ya mostrado)"         # el objeto está dibujado en otra rama


def tree_lines(graph: ObjectGraph) -> List[str]:
    """Las líneas del árbol de una instancia. Es el bloque que escribe TextWriter."""
    root = _TreeBuilder(graph).build()
    return [f"{branch}{node.name}" for branch, _, node in RenderTree(root, style=ContStyle())]


class _TreeBuilder:
    """Convierte un ObjectGraph en un árbol de anytree, recorriendo los enlaces desde el objeto raíz."""

    def __init__(self, graph: ObjectGraph):
        self.graph = graph
        self.shown: Set[str] = set()            # objetos ya dibujados
        self.branch: Set[str] = set()           # objetos entre la raíz y el que se está dibujando

    def build(self) -> Node:
        """El nodo raíz, con todo el árbol debajo."""
        return self._add_object(self.graph.root, "", None)

    def _add_object(self, oid: str, role_label: str, parent: Optional[Node]) -> Node:
        """Agrega un objeto y sus enlaces debajo de parent. Si el objeto ya apareció, agrega sólo la marca."""
        if oid in self.branch:
            return Node(f"{role_label}{oid} {CYCLE}", parent=parent)
        if oid in self.shown:
            return Node(f"{role_label}{oid} {ALREADY_SHOWN}", parent=parent)

        obj = self.graph.objects[oid]
        node = Node(role_label + describe_object(obj), parent=parent)
        self.shown.add(oid)
        self.branch.add(oid)
        for role, targets in obj.links.items():
            if isinstance(targets, ReadError):
                Node(f"{role}: {format_value(targets)}", parent=node)
                continue
            for target in targets:
                self._add_object(target, f"{role}: ", node)
        self.branch.remove(oid)
        return node


def describe_object(obj: ObjectInstance) -> str:
    """Un objeto sin sus enlaces: Clase_n (atributo=valor, ...), o Clase_n (?) si no está en la función de abstracción."""
    if not obj.known:
        return f"{obj.oid} (?)"
    if not obj.attributes:
        return obj.oid
    attributes = ", ".join(f"{name}={format_value(value)}" for name, value in obj.attributes.items())
    return f"{obj.oid} ({attributes})"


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
