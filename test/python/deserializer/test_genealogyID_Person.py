"""Deserializa models/genealogyId/Person_test.ser y comprueba sus 4 instancias, con un test por instancia.
"""
from deserializer_support import attributes_of, classes_of, deserialize, links_of, types_of


def test_person_instance_1():
    """
    Man_1 (id=22)
    ├── parents: Adam_1 (id=0)
    │   └── spouse: Eve_1 (id=1)
    │       └── spouse: Adam_1 (ciclo)
    └── parents: Eve_1 (ya mostrado)
    """
    # Arrange
    expected_classes = {"Man_1": "Man", "Adam_1": "Adam", "Eve_1": "Eve"}
    expected_attributes = {"Man_1": {"id": 22}, "Adam_1": {"id": 0}, "Eve_1": {"id": 1}}
    expected_links = [("Adam_1", "spouse", "Eve_1"),
                      ("Eve_1", "spouse", "Adam_1"),
                      ("Man_1", "parents", "Adam_1"),
                      ("Man_1", "parents", "Eve_1")]

    # Act
    root, object_model = deserialize("genealogyId", "Person_test.ser", instance=1)

    # Assert
    assert root == "Man_1"
    assert classes_of(object_model) == expected_classes
    assert attributes_of(object_model) == expected_attributes
    assert types_of(object_model) == {("id", int)}
    assert links_of(object_model) == expected_links


def test_person_instance_2():
    """
    Woman_1 (id=23)
    └── spouse: Man_1 (id=24)
        ├── parents: Woman_2 (id=25)
        └── spouse: Woman_1 (ciclo)
    """
    # Arrange
    expected_classes = {"Woman_1": "Woman", "Man_1": "Man", "Woman_2": "Woman"}
    expected_attributes = {"Woman_1": {"id": 23}, "Man_1": {"id": 24}, "Woman_2": {"id": 25}}
    expected_links = [("Man_1", "parents", "Woman_2"),
                      ("Man_1", "spouse", "Woman_1"),
                      ("Woman_1", "spouse", "Man_1")]

    # Act
    root, object_model = deserialize("genealogyId", "Person_test.ser", instance=2)

    # Assert
    assert root == "Woman_1"
    assert classes_of(object_model) == expected_classes
    assert attributes_of(object_model) == expected_attributes
    assert types_of(object_model) == {("id", int)}
    assert links_of(object_model) == expected_links


def test_person_instance_3():
    """
    Adam_1 (id=0)
    ├── parents: Man_1 (id=26)
    │   └── parents: Woman_1 (id=27)
    │       └── spouse: Adam_1 (ciclo)
    └── spouse: Woman_1 (ya mostrado)
    """
    # Arrange
    expected_classes = {"Adam_1": "Adam", "Man_1": "Man", "Woman_1": "Woman"}
    expected_attributes = {"Adam_1": {"id": 0}, "Man_1": {"id": 26}, "Woman_1": {"id": 27}}
    expected_links = [("Adam_1", "parents", "Man_1"),
                      ("Adam_1", "spouse", "Woman_1"),
                      ("Man_1", "parents", "Woman_1"),
                      ("Woman_1", "spouse", "Adam_1")]

    # Act
    root, object_model = deserialize("genealogyId", "Person_test.ser", instance=3)

    # Assert
    assert root == "Adam_1"
    assert classes_of(object_model) == expected_classes
    assert attributes_of(object_model) == expected_attributes
    assert types_of(object_model) == {("id", int)}
    assert links_of(object_model) == expected_links


def test_person_instance_4():
    """
    Eve_1 (id=1)
    ├── parents: Eve_2 (id=1)
    ├── parents: Man_1 (id=28)
    │   └── spouse: Eve_1 (ciclo)
    └── spouse: Man_1 (ya mostrado)
    """
    # Arrange
    expected_classes = {"Eve_1": "Eve", "Eve_2": "Eve", "Man_1": "Man"}
    expected_attributes = {"Eve_1": {"id": 1}, "Eve_2": {"id": 1}, "Man_1": {"id": 28}}
    expected_links = [("Eve_1", "parents", "Eve_2"),
                      ("Eve_1", "parents", "Man_1"),
                      ("Eve_1", "spouse", "Man_1"),
                      ("Man_1", "spouse", "Eve_1")]

    # Act
    root, object_model = deserialize("genealogyId", "Person_test.ser", instance=4)

    # Assert
    assert root == "Eve_1"
    assert classes_of(object_model) == expected_classes
    assert attributes_of(object_model) == expected_attributes
    assert types_of(object_model) == {("id", int)}
    assert links_of(object_model) == expected_links
