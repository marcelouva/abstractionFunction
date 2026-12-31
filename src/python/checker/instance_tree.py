"""Dibuja los objetos de una instancia con el mismo formato que instances_objects.txt: el árbol de deserializer.object_tree.

Para eso vuelve del modelo de objetos de BESSER al ObjectGraph que ese módulo sabe dibujar."""
from typing import Dict, List

from deserializer.graph import EnumValue, ObjectGraph, ObjectInstance
from deserializer.object_tree import tree_lines

from .bocl import object_name, object_order
from .model_loader import Instance


def instance_tree(instance: Instance) -> List[str]:
    """Las líneas del árbol, desde el objeto raíz de la instancia."""
    objects = {object_name(obj): _to_object_instance(obj)
               for obj in sorted(instance.object_model.objects, key=object_order)}
    if instance.root not in objects:                        # B-UML no tiene la clase del objeto raíz
        return ["(no objects)"]
    return tree_lines(ObjectGraph(instance.index, instance.root, objects))


def _to_object_instance(obj) -> ObjectInstance:
    """Un objeto de BESSER, con sus atributos y enlaces, como lo guarda un ObjectGraph."""
    attributes = {slot.attribute.name: _to_graph_value(slot.value.value) for slot in obj.slots}
    class_name = obj.classifier.name
    return ObjectInstance(object_name(obj), class_name, class_name, attributes, _navigable_links(obj))


def _to_graph_value(value):
    """El valor de un atributo. Sólo cambian los literales de enumeración; el resto ya es un valor de Python."""
    if hasattr(value, "owner"):
        return EnumValue(value.owner.name, value.name)
    return value


def _navigable_links(obj) -> Dict[str, List[str]]:
    """Los objetos enlazados a obj, por rol, en orden alfabético.

    BESSER recorre los enlaces en los dos sentidos. Se toman sólo los roles navegables del modelo, que son los que lee
    el deserializador: parents, y no su opuesto children."""
    targets_by_role: Dict[str, set] = {}
    for link in obj.links:
        first, second = link.connections
        for own_end, other_end in ((first, second), (second, first)):
            if own_end.object is obj and other_end.association_end.is_navigable:
                targets_by_role.setdefault(other_end.association_end.name, set()).add(other_end.object)
    return {role: [object_name(target) for target in sorted(targets, key=object_order)]
            for role, targets in sorted(targets_by_role.items())}
