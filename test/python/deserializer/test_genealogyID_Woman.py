"""Deserializa models/genealogyId/Woman_test.ser y comprueba sus 4 instancias, con un test por instancia.

El docstring de cada test dibuja los objetos que se serializaron. (ciclo) indica que el objeto está más arriba en la misma
rama, y (ya mostrado), que está dibujado en otra."""
from deserializer_support import attributes_of, classes_of, deserialize, links_of, types_of


def test_woman_instance_1():
    """Una mujer hija de Adam y Eve, y casada.

    Construcción: woman.setSpouse(man); woman.addToParents(adam); woman.addToParents(eve)

    Woman_1 (id=29)
    ├── parents: Adam_1 (id=0)
    ├── parents: Eve_1 (id=1)
    └── spouse: Man_1 (id=30)
        └── spouse: Woman_1 (ciclo)
    """
    # Arrange
    expected_classes = {"Woman_1": "Woman", "Adam_1": "Adam", "Eve_1": "Eve", "Man_1": "Man"}
    expected_attributes = {"Woman_1": {"id": 29}, "Adam_1": {"id": 0}, "Eve_1": {"id": 1}, "Man_1": {"id": 30}}
    expected_links = [("Man_1", "spouse", "Woman_1"),
                      ("Woman_1", "parents", "Adam_1"),
                      ("Woman_1", "parents", "Eve_1"),
                      ("Woman_1", "spouse", "Man_1")]

    # Act
    root, object_model = deserialize("genealogyId", "Woman_test.ser", instance=1)

    # Assert
    assert root == "Woman_1"
    assert classes_of(object_model) == expected_classes
    assert attributes_of(object_model) == expected_attributes
    assert types_of(object_model) == {("id", int)}
    assert links_of(object_model) == expected_links


def test_woman_instance_2():
    """Tres generaciones de mujeres: la mayor está casada.

    Construcción: woman.addToParents(woman2); woman2.addToParents(woman3); woman3.setSpouse(man)

    Woman_1 (id=31)
    └── parents: Woman_2 (id=32)
        └── parents: Woman_3 (id=33)
            └── spouse: Man_1 (id=34)
                └── spouse: Woman_3 (ciclo)
    """
    # Arrange
    expected_classes = {"Woman_1": "Woman", "Woman_2": "Woman", "Woman_3": "Woman", "Man_1": "Man"}
    expected_attributes = {"Woman_1": {"id": 31}, "Woman_2": {"id": 32}, "Woman_3": {"id": 33}, "Man_1": {"id": 34}}
    expected_links = [("Man_1", "spouse", "Woman_3"),
                      ("Woman_1", "parents", "Woman_2"),
                      ("Woman_2", "parents", "Woman_3"),
                      ("Woman_3", "spouse", "Man_1")]

    # Act
    root, object_model = deserialize("genealogyId", "Woman_test.ser", instance=2)

    # Assert
    assert root == "Woman_1"
    assert classes_of(object_model) == expected_classes
    assert attributes_of(object_model) == expected_attributes
    assert types_of(object_model) == {("id", int)}
    assert links_of(object_model) == expected_links


def test_woman_instance_3():
    """Ciclo de parents entre Woman_1 y Woman_2, y los padres de Woman_1 casados entre sí.

    Construcción: woman.addToParents(man); woman.addToParents(woman2); woman2.addToParents(woman); man.setSpouse(woman2)

    Woman_1 (id=35)
    ├── parents: Man_1 (id=36)
    │   └── spouse: Woman_2 (id=37)
    │       ├── parents: Woman_1 (ciclo)
    │       └── spouse: Man_1 (ciclo)
    └── parents: Woman_2 (ya mostrado)
    """
    # Arrange
    expected_classes = {"Woman_1": "Woman", "Man_1": "Man", "Woman_2": "Woman"}
    expected_attributes = {"Woman_1": {"id": 35}, "Man_1": {"id": 36}, "Woman_2": {"id": 37}}
    expected_links = [("Man_1", "spouse", "Woman_2"),
                      ("Woman_1", "parents", "Man_1"),
                      ("Woman_1", "parents", "Woman_2"),
                      ("Woman_2", "parents", "Woman_1"),
                      ("Woman_2", "spouse", "Man_1")]

    # Act
    root, object_model = deserialize("genealogyId", "Woman_test.ser", instance=3)

    # Assert
    assert root == "Woman_1"
    assert classes_of(object_model) == expected_classes
    assert attributes_of(object_model) == expected_attributes
    assert types_of(object_model) == {("id", int)}
    assert links_of(object_model) == expected_links


def test_woman_instance_4():
    """La raíz es una Eve, subclase de Woman, casada con Adam e hija de una mujer.

    Construcción: eve.setSpouse(adam); eve.addToParents(woman)

    Eve_1 (id=1)
    ├── parents: Woman_1 (id=38)
    └── spouse: Adam_1 (id=0)
        └── spouse: Eve_1 (ciclo)
    """
    # Arrange
    expected_classes = {"Eve_1": "Eve", "Woman_1": "Woman", "Adam_1": "Adam"}
    expected_attributes = {"Eve_1": {"id": 1}, "Woman_1": {"id": 38}, "Adam_1": {"id": 0}}
    expected_links = [("Adam_1", "spouse", "Eve_1"),
                      ("Eve_1", "parents", "Woman_1"),
                      ("Eve_1", "spouse", "Adam_1")]

    # Act
    root, object_model = deserialize("genealogyId", "Woman_test.ser", instance=4)

    # Assert
    assert root == "Eve_1"
    assert classes_of(object_model) == expected_classes
    assert attributes_of(object_model) == expected_attributes
    assert types_of(object_model) == {("id", int)}
    assert links_of(object_model) == expected_links
