"""ObjectGraph -> ObjectModel de B-UML. Lo usan el proyecto de BESSER (--buml-project) y --conformance.

BESSER se importa dentro de las funciones: sin esas opciones, el paquete usa sólo la biblioteca estándar."""
import runpy
from dataclasses import dataclass
from typing import Any, Iterator, List, Optional

from .abstraction import Abstraction
from .besser_path import make_besser_importable
from .errors import SerDumpError
from .graph import EnumValue, ObjectGraph, OpaqueValue, ReadError


def load_domain_model(path: str):
    """El DomainModel que define el .py del modelo, exportado de BESSER. Ejecuta ese archivo.

    Lo llama build_writers una vez, antes de leer los .ser. El modelo aporta las clases y asociaciones con las
    que se construyen los objetos, y los invariantes de --conformance."""
    make_besser_importable()
    try:
        from besser.BUML.metamodel.structural import DomainModel
        variables = runpy.run_path(path)
    except Exception as e:
        raise SerDumpError(f"no se puede ejecutar el modelo {path}: {type(e).__name__}: {e}")
    models = [value for value in variables.values() if isinstance(value, DomainModel)]
    if len(models) != 1:
        raise SerDumpError(f"{path} debe definir un solo DomainModel (define {len(models)})")
    return models[0]


# ------------------------------------------------------------------------------- objetos
@dataclass(frozen=True)
class OmittedValue:
    """Un atributo o rol que no se pudo pasar a B-UML."""
    oid: str
    name: str
    value: Any                      # OpaqueValue o ReadError


def build_object_model(graph: ObjectGraph, abstraction: Abstraction, domain, name: str):
    """Convierte una instancia leída en un modelo de objetos de B-UML: (ObjectModel, [OmittedValue]).

    Es el paso común a --buml-project, que lo escribe en el proyecto, y a --conformance, que evalúa los
    invariantes en él. Primero crea los objetos con sus atributos y después los enlaces entre ellos.

    Se omiten los objetos que no están en la función de abstracción, y los valores que B-UML no puede
    representar o que el getter no pudo leer; estos valores se devuelven en la lista, para que cada salida
    decida qué hacer."""
    from besser.BUML.metamodel.object import Link, LinkEnd, Object, ObjectModel
    classes = {c.name: c for c in domain.get_classes()}
    literals = {(e.name, literal.name): literal for e in domain.get_enumerations() for literal in e.literals}
    associations = {a.name: a for a in domain.associations}

    objects = {}
    omitted: List[OmittedValue] = []
    for obj in graph.objects.values():
        if not obj.known:
            continue
        buml_object = Object(name=obj.oid, classifier=classes[obj.spec_class])
        objects[obj.oid] = buml_object
        types = {a.name: a.type for a in abstraction.classes[obj.spec_class].attributes}
        for attribute, value in obj.attributes.items():
            if value is None:
                continue                        # en B-UML, un atributo sin valor no tiene slot
            if isinstance(value, (OpaqueValue, ReadError)):
                omitted.append(OmittedValue(obj.oid, attribute, value))
            else:
                setattr(buml_object, attribute, buml_value(value, types.get(attribute), literals))
        for role, targets in obj.links.items():
            if isinstance(targets, ReadError):
                omitted.append(OmittedValue(obj.oid, role, targets))

    for link in unique_links(graph, abstraction):
        if link.opposite is None:
            raise SerDumpError(f"la función de abstracción no indica el rol opuesto de '{link.role}' "
                               f"(asociación {link.association})")
        association = associations[link.association]
        ends = {end.name: end for end in association.ends}
        # el extremo de cada rol apunta al objeto que se obtiene al navegarlo
        Link(name=link.association, association=association, connections=[
            LinkEnd(name=link.role, association_end=ends[link.role], object=objects[link.target]),
            LinkEnd(name=link.opposite, association_end=ends[link.opposite], object=objects[link.source])])
    return ObjectModel(name=name, objects=set(objects.values())), omitted


def buml_value(value: Any, buml_type: Optional[str], literals: dict):
    """El valor leído como lo espera BESSER. Lo usa build_object_model al asignar cada atributo.

    literals: (enumeración, literal) -> literal del modelo."""
    if isinstance(value, EnumValue):
        return literals[value.enumeration, value.literal]
    if buml_type == "float" and isinstance(value, int) and not isinstance(value, bool):
        return float(value)                     # getter int de un atributo float: BESSER exige float
    return value


# ------------------------------------------------------------------------------- enlaces
@dataclass(frozen=True)
class GraphLink:
    """Un enlace del grafo, contado una sola vez: source.role contiene a target; target.opposite contiene a source."""
    association: str
    source: str                     # oid
    role: str
    target: str                     # oid
    opposite: Optional[str]


def unique_links(graph: ObjectGraph, abstraction: Abstraction) -> Iterator[GraphLink]:
    """Los enlaces de la instancia sin repetir, para que build_object_model cree un Link por cada uno.

    El grafo tiene cada enlace visto desde sus dos extremos: A.rol -> B y B.opuesto -> A son un solo enlace,
    pero A.rol -> B y B.rol -> A son dos (p.ej. spouse entre dos personas). Se omiten los enlaces con objetos
    que no están en la función de abstracción."""
    seen = set()
    for obj in graph.objects.values():
        if not obj.known:
            continue
        spec = abstraction.classes[obj.spec_class]
        for role, targets in obj.links.items():
            end = spec.association(role)
            if isinstance(targets, ReadError) or end is None:
                continue
            for target in targets:
                key = (end.association, frozenset(((role, target), (end.opposite, obj.oid))))
                if key in seen or not graph.objects[target].known:
                    continue
                seen.add(key)
                yield GraphLink(end.association, obj.oid, role, target, end.opposite)
