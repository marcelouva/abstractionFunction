"""Comprueba lo que da el checker en los invariantes de Woman, en las instancias de models/genealogyId/.

Los valores esperados son los correctos según OCL: si B-OCL se equivoca, el test falla.
Quien no tiene cónyuge (self.spouse es null) cumple el invariante.
"""
from checker_support import evaluate


def test_woman_married_to_a_man():
    """self.spouse.oclIsKindOf(Man)"""
    # Arrange
    expected = {
        "instance_847_Person": "PASS",
        "instance_357_Adam": "PASS",
        "instance_399_Person": "PASS",
        "instance_74_Adam": "PASS",
        "instance_185_Eve": "VIOLATED",     # Eve_1 y Woman_1 están casadas entre sí
    }

    # Act
    results = evaluate("genealogyId", "woman_married_to_a_man")

    # Assert
    assert results == expected
