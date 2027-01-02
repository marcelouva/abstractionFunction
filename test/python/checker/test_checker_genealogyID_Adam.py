"""Comprueba lo que da el checker en los invariantes de Adam, en las instancias de models/genealogyId/.

Los valores esperados son los correctos según OCL: si B-OCL se equivoca, el test falla.
"""
from checker_support import evaluate


def test_adam_inv_15_1():
    """self.id=0"""
    # Arrange
    expected = {
        "instance_847_Person": "PASS",
        "instance_357_Adam": "PASS",
        "instance_399_Person": "PASS",
        "instance_74_Adam": "PASS",
        "instance_185_Eve": "NO OBJECTS",   # no hay ningún Adam
    }

    # Act
    results = evaluate("genealogyId", "Adam_inv_15_1")

    # Assert
    assert results == expected


def test_adam_has_no_parents():
    """self.parents->size()=0"""
    # Arrange
    expected = {
        "instance_847_Person": "PASS",
        "instance_357_Adam": "VIOLATED",    # Adam_1 tiene padre: Adam_2
        "instance_399_Person": "PASS",
        "instance_74_Adam": "VIOLATED",     # Adam_1 y Adam_2 tienen un padre o una madre
        "instance_185_Eve": "NO OBJECTS",   # no hay ningún Adam
    }

    # Act
    results = evaluate("genealogyId", "adam_has_no_parents")

    # Assert
    assert results == expected


def test_adam_married_to_eve():
    """self.spouse->forAll(p | p.id=1 ) and self.spouse->size() = 1"""
    # Arrange
    expected = {
        "instance_847_Person": "VIOLATED",  # Adam_1 no tiene cónyuge
        "instance_357_Adam": "VIOLATED",    # Adam_2 no tiene cónyuge
        "instance_399_Person": "PASS",
        "instance_74_Adam": "VIOLATED",     # el cónyuge de Adam_1 es Man_1; Adam_2 no tiene
        "instance_185_Eve": "NO OBJECTS",   # no hay ningún Adam
    }

    # Act
    results = evaluate("genealogyId", "adam_married_to_eve")

    # Assert
    assert results == expected


def test_one_adam():
    """Adam::allInstances()->size() = 1"""
    # Arrange
    expected = {
        "instance_847_Person": "PASS",
        "instance_357_Adam": "VIOLATED",    # Adam_1 y Adam_2
        "instance_399_Person": "PASS",
        "instance_74_Adam": "VIOLATED",     # Adam_1 y Adam_2
        "instance_185_Eve": "NO OBJECTS",   # no hay ningún Adam
    }

    # Act
    results = evaluate("genealogyId", "one_adam")

    # Assert
    assert results == expected
