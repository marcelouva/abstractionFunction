"""Comprueba lo que da el checker en los invariantes de Eve, en las instancias de models/genealogyId/.

Los valores esperados son los correctos según OCL: si B-OCL se equivoca, el test falla.
"""
from checker_support import evaluate


def test_eve_inv_16_1():
    """self.id=1"""
    # Arrange
    expected = {
        "instance_847_Person": "PASS",
        "instance_357_Adam": "PASS",
        "instance_399_Person": "PASS",
        "instance_74_Adam": "NO OBJECTS",   # no hay ninguna Eve
        "instance_185_Eve": "PASS",
    }

    # Act
    results = evaluate("genealogyId", "Eve_inv_16_1")

    # Assert
    assert results == expected


def test_eve_has_no_parents():
    """self.parents->size()=0"""
    # Arrange
    expected = {
        "instance_847_Person": "PASS",
        "instance_357_Adam": "VIOLATED",    # Eve_1 tiene padre: Man_1
        "instance_399_Person": "PASS",
        "instance_74_Adam": "NO OBJECTS",   # no hay ninguna Eve
        "instance_185_Eve": "VIOLATED",     # Eve_1 y Eve_2 tienen un padre o una madre
    }

    # Act
    results = evaluate("genealogyId", "eve_has_no_parents")

    # Assert
    assert results == expected


def test_eve_married_to_adam():
    """self.spouse->forAll(p | p.id=0 ) and self.spouse->size() = 1"""
    # Arrange
    expected = {
        "instance_847_Person": "VIOLATED",  # el cónyuge de Eve_1 es Man_1
        "instance_357_Adam": "PASS",
        "instance_399_Person": "VIOLATED",  # Eve_1 no tiene cónyuge
        "instance_74_Adam": "NO OBJECTS",   # no hay ninguna Eve
        "instance_185_Eve": "VIOLATED",     # el cónyuge de Eve_1 es Woman_1; Eve_2 no tiene
    }

    # Act
    results = evaluate("genealogyId", "eve_married_to_adam")

    # Assert
    assert results == expected


def test_one_eve():
    """Eve::allInstances()->size() = 1"""
    # Arrange
    expected = {
        "instance_847_Person": "PASS",
        "instance_357_Adam": "PASS",
        "instance_399_Person": "VIOLATED",  # Eve_1 y Eve_2
        "instance_74_Adam": "NO OBJECTS",   # no hay ninguna Eve
        "instance_185_Eve": "VIOLATED",     # Eve_1 y Eve_2
    }

    # Act
    results = evaluate("genealogyId", "one_eve")

    # Assert
    assert results == expected
