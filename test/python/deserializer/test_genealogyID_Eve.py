"""Deserializa models/genealogyId/Eve_test.ser y comprueba sus 4 instancias, con un test por instancia.
"""
from deserializer_support import attributes_of, classes_of, deserialize, links_of, types_of


def test_eve_instance_1():
    """
    Eve_1 (id=1)
    └── spouse: Adam_1 (id=0)
        └── spouse: Eve_1 (ciclo)
    """
    # Arrange
    expected_classes = {"Eve_1": "Eve", "Adam_1": "Adam"}
    expected_attributes = {"Eve_1": {"id": 1}, "Adam_1": {"id": 0}}
    expected_links = [("Adam_1", "spouse", "Eve_1"),
                      ("Eve_1", "spouse", "Adam_1")]

    # Act
    root, object_model = deserialize("genealogyId", "Eve_test.ser", instance=1)

    # Assert
    assert root == "Eve_1"
    assert classes_of(object_model) == expected_classes
    assert attributes_of(object_model) == expected_attributes
    assert types_of(object_model) == {("id", int)}
    assert links_of(object_model) == expected_links


def test_eve_instance_2():
    """
    Eve_1 (id=1)
    ├── parents: Man_1 (id=7)
    │   └── spouse: Woman_1 (id=8)
    │       └── spouse: Man_1 (ciclo)
    └── parents: Woman_1 (ya mostrado)
    """
    # Arrange
    expected_classes = {"Eve_1": "Eve", "Man_1": "Man", "Woman_1": "Woman"}
    expected_attributes = {"Eve_1": {"id": 1}, "Man_1": {"id": 7}, "Woman_1": {"id": 8}}
    expected_links = [("Eve_1", "parents", "Man_1"),
                      ("Eve_1", "parents", "Woman_1"),
                      ("Man_1", "spouse", "Woman_1"),
                      ("Woman_1", "spouse", "Man_1")]

    # Act
    root, object_model = deserialize("genealogyId", "Eve_test.ser", instance=2)

    # Assert
    assert root == "Eve_1"
    assert classes_of(object_model) == expected_classes
    assert attributes_of(object_model) == expected_attributes
    assert types_of(object_model) == {("id", int)}
    assert links_of(object_model) == expected_links


def test_eve_instance_3():
    """
    Eve_1 (id=1)
    ├── parents: Adam_1 (id=0)
    └── spouse: Man_1 (id=9)
        ├── parents: Eve_1 (ciclo)
        └── spouse: Eve_1 (ciclo)
    """
    # Arrange
    expected_classes = {"Eve_1": "Eve", "Adam_1": "Adam", "Man_1": "Man"}
    expected_attributes = {"Eve_1": {"id": 1}, "Adam_1": {"id": 0}, "Man_1": {"id": 9}}
    expected_links = [("Eve_1", "parents", "Adam_1"),
                      ("Eve_1", "spouse", "Man_1"),
                      ("Man_1", "parents", "Eve_1"),
                      ("Man_1", "spouse", "Eve_1")]

    # Act
    root, object_model = deserialize("genealogyId", "Eve_test.ser", instance=3)

    # Assert
    assert root == "Eve_1"
    assert classes_of(object_model) == expected_classes
    assert attributes_of(object_model) == expected_attributes
    assert types_of(object_model) == {("id", int)}
    assert links_of(object_model) == expected_links


def test_eve_instance_4():
    """
    Eve_1 (id=1)
    ├── parents: Eve_2 (id=1)
    │   └── spouse: Man_1 (id=11)
    │       └── spouse: Eve_2 (ciclo)
    └── parents: Woman_1 (id=10)
        └── parents: Eve_2 (ya mostrado)
    """
    # Arrange
    expected_classes = {"Eve_1": "Eve", "Eve_2": "Eve", "Woman_1": "Woman", "Man_1": "Man"}
    expected_attributes = {"Eve_1": {"id": 1}, "Eve_2": {"id": 1}, "Woman_1": {"id": 10}, "Man_1": {"id": 11}}
    expected_links = [("Eve_1", "parents", "Eve_2"),
                      ("Eve_1", "parents", "Woman_1"),
                      ("Eve_2", "spouse", "Man_1"),
                      ("Man_1", "spouse", "Eve_2"),
                      ("Woman_1", "parents", "Eve_2")]

    # Act
    root, object_model = deserialize("genealogyId", "Eve_test.ser", instance=4)

    # Assert
    assert root == "Eve_1"
    assert classes_of(object_model) == expected_classes
    assert attributes_of(object_model) == expected_attributes
    assert types_of(object_model) == {("id", int)}
    assert links_of(object_model) == expected_links
