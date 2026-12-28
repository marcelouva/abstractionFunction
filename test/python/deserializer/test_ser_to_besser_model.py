"""De cada .ser se leen sus ObjectGraph, y todos quedan bien mapeados en su proyecto de BESSER (--buml-project).

    Man.ser --> [ObjectGraph, ...] --> Man_project.py --> se ejecuta y se compara con los ObjectGraph

Cada test corre una vez por cada .ser del ejemplo. Necesita Java y BESSER (ver README.md).

Para revisar a la vista cada comparación, ejecutar con -s (sin esa opción, pytest sólo la muestra si el test falla):

    python -m pytest test/python/deserializer -s -k "mapped and Adam"
"""
import runpy
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "src" / "python"))

from deserializer.abstraction import load_abstraction  # noqa: E402
from deserializer.buml_model import load_domain_model  # noqa: E402
from deserializer.buml_project_writer import BumlProjectWriter  # noqa: E402
from deserializer.java_reader import JavaSerReader  # noqa: E402

CASE = ROOT / "examples" / "genealogyId"
ABSTRACTION = load_abstraction(str(CASE / "genealogyId.abstraction.json"))

# nombre del .ser: (instancias que contiene, clases que pueden tener sus objetos raíz)
SER_FILES = {
    "Adam": (673, {"Adam"}),
    "Eve": (673, {"Eve"}),
    "Man": (1346, {"Man", "Adam"}),
    "Woman": (1346, {"Woman", "Eve"}),
    "Person": (2692, {"Man", "Adam", "Woman", "Eve"}),
}


@pytest.fixture(scope="module", params=SER_FILES)
def ser_name(request):
    """Nombre del .ser que se prueba, sin extensión (p. ej. "Man").

    Está parametrizada con SER_FILES: por eso todos los tests que la usan, directamente o a través de graphs y
    project, corren una vez por cada .ser."""
    return request.param


@pytest.fixture(scope="module")
def graphs(ser_name):
    """Lista con los ObjectGraph del .ser: uno por cada objeto raíz, en el orden del archivo.

    Cada uno tiene el objeto raíz y todos los que se alcanzan desde él por parents y spouse. Los lee el código que
    se prueba (JavaSerReader), con los .class de bin/. Se leen una sola vez por .ser, porque iniciar Java es lento."""
    with JavaSerReader(ABSTRACTION, str(CASE / "bin")) as reader:
        return list(reader.read(str(CASE / "serializedObjects" / f"{ser_name}.ser")))


@pytest.fixture(scope="module")
def project(ser_name, graphs, tmp_path_factory):
    """El proyecto de BESSER (Project) que se obtiene a partir de graphs.

    BumlProjectWriter escribe <ser_name>_project.py en una carpeta temporal y luego se ejecuta ese archivo. Así se
    comprueba lo que contiene el .py generado, y no los objetos que el writer tenía en memoria.

    project.models tiene primero el modelo de clases y después un modelo de objetos por cada ObjectGraph."""
    folder = tmp_path_factory.mktemp(ser_name)
    domain = load_domain_model(str(CASE / "genealogyId.py"))
    writer = BumlProjectWriter(str(folder), domain, f"{ser_name}.ser")
    writer.open(ABSTRACTION)
    for graph in graphs:
        writer.write(graph)
    writer.close()
    return runpy.run_path(str(folder / f"{ser_name}_project.py"))["project"]


# ------------------------------- los mismos datos, vistos en el ObjectGraph y en el modelo
def graph_objects(graph):
    """Objetos de un ObjectGraph: {nombre: (clase, {atributo: valor})}.

    Ejemplo: {"Man_1": ("Man", {"id": 3})}. Se omiten los atributos null, porque tampoco se escriben en el modelo."""
    objects = {}
    for obj in graph.objects.values():
        values = {name: value for name, value in obj.attributes.items() if value is not None}
        objects[obj.oid] = (obj.class_name, values)
    return objects


def model_objects(model):
    """Objetos de un modelo de objetos de BESSER, con el mismo formato que graph_objects para poder compararlos.

    La clase es el classifier del objeto y los valores salen de sus slots."""
    objects = {}
    for obj in model.objects:
        values = {slot.attribute.name: slot.value.value for slot in obj.slots}
        objects[obj.name_] = (obj.classifier.name, values)
    return objects


def graph_links(graph):
    """Enlaces de un ObjectGraph: {(objeto, rol, objeto enlazado)}.

    Ejemplo: ("Man_1", "parents", "Eve_1") significa que Eve_1 está en los parents de Man_1. Es un conjunto porque
    el orden de los enlaces no importa."""
    links = set()
    for obj in graph.objects.values():
        for role, targets in obj.links.items():
            for target in targets:
                links.add((obj.oid, role, target))
    return links


def model_links(model, roles):
    """Enlaces de un modelo de objetos de BESSER, con el mismo formato que graph_links para poder compararlos.

    En BESSER, un enlace se recorre en los dos sentidos, así que cada uno da dos tuplas: una por cada extremo.
    Algunas usan roles que el objeto Java no guarda (children); por eso se devuelven sólo las de roles."""
    links = set()
    for link in model.links:
        first, second = link.connections
        links.add((first.object.name_, second.association_end.name, second.object.name_))
        links.add((second.object.name_, first.association_end.name, first.object.name_))
    return {link for link in links if link[1] in roles}


# --------------------------------------------------- las comparaciones, en pantalla
def object_lines(objects):
    """{nombre: texto} de los objetos de graph_objects o model_objects, p. ej. {"Man_1": "Man_1: Man(id=3)"}."""
    lines = {}
    for name, (class_name, values) in objects.items():
        values_text = ", ".join(f"{attribute}={value!r}" for attribute, value in sorted(values.items()))
        lines[name] = f"{name}: {class_name}({values_text})"
    return lines


def link_lines(links):
    """{enlace: texto} de los enlaces de graph_links o model_links, p. ej. "Man_1 --parents--> Eve_1"."""
    return {link: f"{link[0]} --{link[1]}--> {link[2]}" for link in links}


def print_side_by_side(title, graph_lines, model_lines):
    """Imprime una tabla con el ObjectGraph a la izquierda y el modelo de BESSER a la derecha.

    Cada fila tiene el mismo objeto o enlace en los dos lados. Empieza con "ok" si son iguales o con "DIF" si son
    distintos; "(falta)" indica que ese lado no lo tiene."""
    print(f"  {title}: {len(graph_lines)} en el ObjectGraph, {len(model_lines)} en el modelo")
    keys = sorted(graph_lines.keys() | model_lines.keys())
    width = max((len(line) for line in graph_lines.values()), default=0)
    width = max(width, len("ObjectGraph"))
    print(f"         {'ObjectGraph':<{width}} | modelo de BESSER")
    for key in keys:
        left = graph_lines.get(key, "(falta)")
        right = model_lines.get(key, "(falta)")
        mark = "ok" if left == right else "DIF"
        print(f"    {mark:<3}  {left:<{width}} | {right}")


# ------------------------------------------------------------------------------ tests
def test_ser_is_read_as_graphs(ser_name, graphs):
    """El .ser se lee completo y con las clases correctas.

    Comprueba, contra SER_FILES, que:
      - haya un ObjectGraph por cada instancia del .ser;
      - las clases de los objetos raíz sean exactamente las esperadas. Man.ser, por ejemplo, también tiene objetos
        Adam, porque Adam es subclase de Man."""
    expected_count, root_classes = SER_FILES[ser_name]
    assert len(graphs) == expected_count
    assert {graph.objects[graph.root].class_name for graph in graphs} == root_classes


def test_project_has_the_class_model_and_one_object_model_per_graph(ser_name, graphs, project):
    """El proyecto generado tiene la estructura esperada, sin mirar todavía el contenido de cada modelo.

    Comprueba que:
      - el primer modelo sea el de clases, con las mismas clases que la función de abstracción;
      - los demás sean los modelos de objetos: uno por ObjectGraph, en el mismo orden y con el nombre
        <ser_name>_instance_<número de instancia>."""
    domain, *object_models = project.models
    assert {cls.name for cls in domain.get_classes()} == set(ABSTRACTION.classes)
    assert [model.name for model in object_models] == [f"{ser_name}_instance_{graph.index}" for graph in graphs]


def test_every_graph_is_mapped_to_its_object_model(ser_name, graphs, project):
    """Cada ObjectGraph tiene el mismo contenido que su modelo de objetos de BESSER.

    Comprueba que haya tantos modelos de objetos como ObjectGraph y, para cada par, que coincidan:
      - los objetos: nombre, clase y valores de los atributos (sin los null);
      - los enlaces de los roles parents y spouse.

    Antes de comparar cada par, imprime los dos contenidos lado a lado (ver print_side_by_side). Se ven con -s."""
    _, *object_models = project.models
    assert len(object_models) == len(graphs)
    for graph, model in zip(graphs, object_models):
        expected_objects, actual_objects = graph_objects(graph), model_objects(model)
        expected_links, actual_links = graph_links(graph), model_links(model, {"parents", "spouse"})

        print(f"\n=== {ser_name}.ser, instancia {graph.index} (raíz {graph.root}) <-> {model.name} ===")
        print_side_by_side("Objetos", object_lines(expected_objects), object_lines(actual_objects))
        print_side_by_side("Enlaces", link_lines(expected_links), link_lines(actual_links))

        assert actual_objects == expected_objects, f"objetos de la instancia {graph.index}"
        assert expected_links == actual_links, f"enlaces de {graph.index}"
