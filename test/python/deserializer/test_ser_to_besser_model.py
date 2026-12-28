"""De cada .ser se leen sus ObjectGraph, y todos quedan bien mapeados en su proyecto de BESSER (--buml-project).

    Man.ser --> [ObjectGraph, ...] --> Man_project.py --> se ejecuta y se compara con los ObjectGraph

Cada test corre una vez por cada .ser del ejemplo. Necesita Java y BESSER (ver README.md)."""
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
    return request.param


@pytest.fixture(scope="module")
def graphs(ser_name):
    """Los ObjectGraph del .ser: uno por cada objeto raíz."""
    with JavaSerReader(ABSTRACTION, str(CASE / "bin")) as reader:
        return list(reader.read(str(CASE / "serializedObjects" / f"{ser_name}.ser")))


@pytest.fixture(scope="module")
def project(ser_name, graphs, tmp_path_factory):
    """El proyecto de BESSER: se escribe el .py de esos ObjectGraph y se ejecuta."""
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
    """{nombre: (clase, valores)}. Un atributo null no se escribe en el modelo."""
    objects = {}
    for obj in graph.objects.values():
        values = {name: value for name, value in obj.attributes.items() if value is not None}
        objects[obj.oid] = (obj.class_name, values)
    return objects


def model_objects(model):
    """{nombre: (clase, valores)}."""
    objects = {}
    for obj in model.objects:
        values = {slot.attribute.name: slot.value.value for slot in obj.slots}
        objects[obj.name_] = (obj.classifier.name, values)
    return objects


def graph_links(graph):
    """{(objeto, rol, objeto enlazado)}, p. ej. ("Man_1", "parents", "Eve_1")."""
    links = set()
    for obj in graph.objects.values():
        for role, targets in obj.links.items():
            for target in targets:
                links.add((obj.oid, role, target))
    return links


def model_links(model, roles):
    """{(objeto, rol, objeto enlazado)}, sólo de esos roles. En BESSER, un enlace se recorre en los dos sentidos,
    así que también tiene roles que el objeto Java no guarda (children)."""
    links = set()
    for link in model.links:
        first, second = link.connections
        links.add((first.object.name_, second.association_end.name, second.object.name_))
        links.add((second.object.name_, first.association_end.name, first.object.name_))
    return {link for link in links if link[1] in roles}


# ------------------------------------------------------------------------------ tests
def test_ser_is_read_as_graphs(ser_name, graphs):
    expected_count, root_classes = SER_FILES[ser_name]
    assert len(graphs) == expected_count
    assert {graph.objects[graph.root].class_name for graph in graphs} == root_classes


def test_project_has_the_class_model_and_one_object_model_per_graph(ser_name, graphs, project):
    domain, *object_models = project.models
    assert {cls.name for cls in domain.get_classes()} == set(ABSTRACTION.classes)
    assert [model.name for model in object_models] == [f"{ser_name}_instance_{graph.index}" for graph in graphs]


def test_every_graph_is_mapped_to_its_object_model(graphs, project):
    _, *object_models = project.models
    assert len(object_models) == len(graphs)
    for graph, model in zip(graphs, object_models):
        assert model_objects(model) == graph_objects(graph), f"objetos de la instancia {graph.index}"
        assert graph_links(graph) == model_links(model, {"parents", "spouse"}), f"enlaces de {graph.index}"
