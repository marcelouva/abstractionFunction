"""Comprueba lo que da el checker en los invariantes de Man, en las instancias de models/genealogyId/.

Los valores esperados son los correctos según OCL: si B-OCL se equivoca, el test falla.
Quien no tiene cónyuge (self.spouse es null) cumple el invariante.
"""
from checker_support import evaluate


def test_man_married_to_a_woman():
    """self.spouse.oclIsKindOf(Woman)"""
    # Arrange
    expected = {
        "instance_847_Person": "PASS",
        "instance_357_Adam": "PASS",
        "instance_399_Person": "PASS",
        "instance_74_Adam": "VIOLATED",     # Adam_1 y Man_1 están casados entre sí
        "instance_185_Eve": "PASS",
    }

    # Act
    results = evaluate("genealogyId", "man_married_to_a_woman")

    # Assert
    assert results == expected
