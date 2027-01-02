"""Comprueba lo que da el checker en los invariantes de Person, en las instancias de models/genealogyId/.

Los valores esperados son los correctos según OCL: si B-OCL se equivoca, el test falla.
Se evalúan en todos los objetos, porque Adam, Eve, Man y Woman son subclases de Person. Quien no tiene cónyuge cumple
spouses_share_no_parent: no hay padres que comparar.
"""
from checker_support import evaluate


def test_marriage_is_symmetric():
    """(self.spouse <> null) implies (self = self.spouse.spouse)"""
    # Arrange
    expected = {
        "instance_847_Person": "PASS",
        "instance_357_Adam": "PASS",
        "instance_399_Person": "PASS",
        "instance_74_Adam": "PASS",
        "instance_185_Eve": "PASS",
    }

    # Act
    results = evaluate("genealogyId", "marriage_is_symmetric")

    # Assert
    assert results == expected


def test_not_married_to_a_parent():
    """self.parents->intersection(self.spouse)->size()=0"""
    # Arrange
    expected = {
        "instance_847_Person": "PASS",
        "instance_357_Adam": "PASS",
        "instance_399_Person": "PASS",
        "instance_74_Adam": "PASS",
        "instance_185_Eve": "PASS",
    }

    # Act
    results = evaluate("genealogyId", "not_married_to_a_parent")

    # Assert
    assert results == expected


def test_not_own_ancestor():
    """self.parents->closure(parents)->excludes(self)"""
    # Arrange
    expected = {
        "instance_847_Person": "PASS",
        "instance_357_Adam": "PASS",
        "instance_399_Person": "PASS",
        "instance_74_Adam": "PASS",
        "instance_185_Eve": "PASS",
    }

    # Act
    results = evaluate("genealogyId", "not_own_ancestor")

    # Assert
    assert results == expected


def test_spouses_share_no_parent():
    """self.spouse.parents->intersection(self.parents)->isEmpty()"""
    # Arrange
    expected = {
        "instance_847_Person": "PASS",
        "instance_357_Adam": "PASS",
        "instance_399_Person": "PASS",
        "instance_74_Adam": "PASS",
        "instance_185_Eve": "PASS",
    }

    # Act
    results = evaluate("genealogyId", "spouses_share_no_parent")

    # Assert
    assert results == expected


def test_two_parents_are_a_woman_and_a_man():
    """self.parents->size() = 2 implies
    self.parents->exists(p, q: Person | p.oclIsKindOf(Woman) and q.oclIsKindOf(Man))"""
    # Arrange
    expected = {
        "instance_847_Person": "VIOLATED",  # los padres de Woman_1 son dos hombres
        "instance_357_Adam": "PASS",
        "instance_399_Person": "VIOLATED",  # los padres de Woman_1 son dos mujeres
        "instance_74_Adam": "PASS",
        "instance_185_Eve": "PASS",
    }

    # Act
    results = evaluate("genealogyId", "two_parents_are_a_woman_and_a_man")

    # Assert
    assert results == expected


def test_two_parents_except_adam_and_eve():
    """not (self.oclIsTypeOf(Adam) or self.oclIsTypeOf(Eve)) implies (self.parents->size() = 2)"""
    # Arrange
    expected = {
        "instance_847_Person": "VIOLATED",  # Man_1 no tiene padres
        "instance_357_Adam": "VIOLATED",    # Man_1 no tiene padres
        "instance_399_Person": "PASS",
        "instance_74_Adam": "VIOLATED",     # Man_1 y Woman_1 no tienen padres
        "instance_185_Eve": "VIOLATED",     # Man_1 y Woman_1 no tienen padres
    }

    # Act
    results = evaluate("genealogyId", "two_parents_except_adam_and_eve")

    # Assert
    assert results == expected
