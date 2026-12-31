"""Deserializa models/genealogyId/Adam_test.ser y comprueba sus 4 instancias, con un test por instancia.
"""
from deserializer_support import attributes_of, classes_of, deserialize, links_of, types_of


def test_adam_instance_1():
    """
    Adam_1 (id=0)
    └── spouse: Eve_1 (id=1)
        └── spouse: Adam_1 (ciclo)
    """
    # Arrange
    expected_classes = {"Adam_1": "Adam", "Eve_1": "Eve"}
    expected_attributes = {"Adam_1": {"id": 0}, "Eve_1": {"id": 1}}
    expected_links = [("Adam_1", "spouse", "Eve_1"),
                      ("Eve_1", "spouse", "Adam_1")]

    # Act
    root, object_model = deserialize("genealogyId", "Adam_test.ser", instance=1)

    # Assert
    assert root == "Adam_1"
    assert classes_of(object_model) == expected_classes
    assert attributes_of(object_model) == expected_attributes
    assert types_of(object_model) == {("id", int)}
    assert links_of(object_model) == expected_links


def test_adam_instance_2():
    """
    Adam_1 (id=0)
    ├── parents: Man_1 (id=2)
    │   └── spouse: Woman_1 (id=3)
    │       └── spouse: Man_1 (ciclo)
    └── parents: Woman_1 (ya mostrado)
    """
    # Arrange
    expected_classes = {"Adam_1": "Adam", "Man_1": "Man", "Woman_1": "Woman"}
    expected_attributes = {"Adam_1": {"id": 0}, "Man_1": {"id": 2}, "Woman_1": {"id": 3}}
    expected_links = [("Adam_1", "parents", "Man_1"),
                      ("Adam_1", "parents", "Woman_1"),
                      ("Man_1", "spouse", "Woman_1"),
                      ("Woman_1", "spouse", "Man_1")]

    # Act
    root, object_model = deserialize("genealogyId", "Adam_test.ser", instance=2)

    # Assert
    assert root == "Adam_1"
    assert classes_of(object_model) == expected_classes
    assert attributes_of(object_model) == expected_attributes
    assert types_of(object_model) == {("id", int)}
    assert links_of(object_model) == expected_links


def test_adam_instance_3():
    """
    Adam_1 (id=0)
    ├── parents: Eve_1 (id=1)
    └── spouse: Woman_1 (id=4)
        ├── parents: Man_1 (id=5)
        └── spouse: Adam_1 (ciclo)
    """
    # Arrange
    expected_classes = {"Adam_1": "Adam", "Eve_1": "Eve", "Woman_1": "Woman", "Man_1": "Man"}
    expected_attributes = {"Adam_1": {"id": 0}, "Eve_1": {"id": 1}, "Woman_1": {"id": 4}, "Man_1": {"id": 5}}
    expected_links = [("Adam_1", "parents", "Eve_1"),
                      ("Adam_1", "spouse", "Woman_1"),
                      ("Woman_1", "parents", "Man_1"),
                      ("Woman_1", "spouse", "Adam_1")]

    # Act
    root, object_model = deserialize("genealogyId", "Adam_test.ser", instance=3)

    # Assert
    assert root == "Adam_1"
    assert classes_of(object_model) == expected_classes
    assert attributes_of(object_model) == expected_attributes
    assert types_of(object_model) == {("id", int)}
    assert links_of(object_model) == expected_links


def test_adam_instance_4():
    """
    Adam_1 (id=0)
    ├── parents: Woman_1 (id=6)
    │   ├── parents: Adam_1 (ciclo)
    │   └── spouse: Adam_2 (id=0)
    │       └── spouse: Woman_1 (ciclo)
    └── parents: Adam_2 (ya mostrado)
    """
    # Arrange
    expected_classes = {"Adam_1": "Adam", "Woman_1": "Woman", "Adam_2": "Adam"}
    expected_attributes = {"Adam_1": {"id": 0}, "Woman_1": {"id": 6}, "Adam_2": {"id": 0}}
    expected_links = [("Adam_1", "parents", "Adam_2"),
                      ("Adam_1", "parents", "Woman_1"),
                      ("Adam_2", "spouse", "Woman_1"),
                      ("Woman_1", "parents", "Adam_1"),
                      ("Woman_1", "spouse", "Adam_2")]

    # Act
    root, object_model = deserialize("genealogyId", "Adam_test.ser", instance=4)

    # Assert
    assert root == "Adam_1"
    assert classes_of(object_model) == expected_classes
    assert attributes_of(object_model) == expected_attributes
    assert types_of(object_model) == {("id", int)}
    assert links_of(object_model) == expected_links
