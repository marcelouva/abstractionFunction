"""Deserializa models/genealogyId/Man_test.ser y comprueba sus 4 instancias, con un test por instancia.
"""
from deserializer_support import attributes_of, classes_of, deserialize, links_of, types_of


def test_man_instance_1():
    """
    Man_1 (id=12)
    ├── parents: Adam_1 (id=0)
    │   └── spouse: Eve_1 (id=1)
    │       └── spouse: Adam_1 (ciclo)
    └── parents: Eve_1 (ya mostrado)
    """
    # Arrange
    expected_classes = {"Man_1": "Man", "Adam_1": "Adam", "Eve_1": "Eve"}
    expected_attributes = {"Man_1": {"id": 12}, "Adam_1": {"id": 0}, "Eve_1": {"id": 1}}
    expected_links = [("Adam_1", "spouse", "Eve_1"),
                      ("Eve_1", "spouse", "Adam_1"),
                      ("Man_1", "parents", "Adam_1"),
                      ("Man_1", "parents", "Eve_1")]

    # Act
    root, object_model = deserialize("genealogyId", "Man_test.ser", instance=1)

    # Assert
    assert root == "Man_1"
    assert classes_of(object_model) == expected_classes
    assert attributes_of(object_model) == expected_attributes
    assert types_of(object_model) == {("id", int)}
    assert links_of(object_model) == expected_links


def test_man_instance_2():
    """
    Man_1 (id=13)
    └── spouse: Woman_1 (id=14)
        ├── parents: Man_2 (id=15)
        │   └── spouse: Woman_2 (id=16)
        │       └── spouse: Man_2 (ciclo)
        ├── parents: Woman_2 (ya mostrado)
        └── spouse: Man_1 (ciclo)
    """
    # Arrange
    expected_classes = {"Man_1": "Man", "Woman_1": "Woman", "Man_2": "Man", "Woman_2": "Woman"}
    expected_attributes = {"Man_1": {"id": 13}, "Woman_1": {"id": 14}, "Man_2": {"id": 15}, "Woman_2": {"id": 16}}
    expected_links = [("Man_1", "spouse", "Woman_1"),
                      ("Man_2", "spouse", "Woman_2"),
                      ("Woman_1", "parents", "Man_2"),
                      ("Woman_1", "parents", "Woman_2"),
                      ("Woman_1", "spouse", "Man_1"),
                      ("Woman_2", "spouse", "Man_2")]

    # Act
    root, object_model = deserialize("genealogyId", "Man_test.ser", instance=2)

    # Assert
    assert root == "Man_1"
    assert classes_of(object_model) == expected_classes
    assert attributes_of(object_model) == expected_attributes
    assert types_of(object_model) == {("id", int)}
    assert links_of(object_model) == expected_links


def test_man_instance_3():
    """
    Man_1 (id=17)
    ├── parents: Man_2 (id=18)
    │   └── parents: Man_3 (id=19)
    │       └── spouse: Man_1 (ciclo)
    └── spouse: Man_3 (ya mostrado)
    """
    # Arrange
    expected_classes = {"Man_1": "Man", "Man_2": "Man", "Man_3": "Man"}
    expected_attributes = {"Man_1": {"id": 17}, "Man_2": {"id": 18}, "Man_3": {"id": 19}}
    expected_links = [("Man_1", "parents", "Man_2"),
                      ("Man_1", "spouse", "Man_3"),
                      ("Man_2", "parents", "Man_3"),
                      ("Man_3", "spouse", "Man_1")]

    # Act
    root, object_model = deserialize("genealogyId", "Man_test.ser", instance=3)

    # Assert
    assert root == "Man_1"
    assert classes_of(object_model) == expected_classes
    assert attributes_of(object_model) == expected_attributes
    assert types_of(object_model) == {("id", int)}
    assert links_of(object_model) == expected_links


def test_man_instance_4():
    """
    Adam_1 (id=0)
    ├── parents: Woman_1 (id=21)
    └── spouse: Man_1 (id=20)
        └── spouse: Adam_1 (ciclo)
    """
    # Arrange
    expected_classes = {"Adam_1": "Adam", "Woman_1": "Woman", "Man_1": "Man"}
    expected_attributes = {"Adam_1": {"id": 0}, "Woman_1": {"id": 21}, "Man_1": {"id": 20}}
    expected_links = [("Adam_1", "parents", "Woman_1"),
                      ("Adam_1", "spouse", "Man_1"),
                      ("Man_1", "spouse", "Adam_1")]

    # Act
    root, object_model = deserialize("genealogyId", "Man_test.ser", instance=4)

    # Assert
    assert root == "Adam_1"
    assert classes_of(object_model) == expected_classes
    assert attributes_of(object_model) == expected_attributes
    assert types_of(object_model) == {("id", int)}
    assert links_of(object_model) == expected_links
