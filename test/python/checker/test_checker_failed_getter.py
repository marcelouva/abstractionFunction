"""Comprueba que el checker no evalúe una instancia a la que le faltan datos porque falló un getter.

models/failed_getter/ tiene una biblioteca que escribió el deserializador con una función de abstracción errónea: para leer
books indica getMissing(), que no existe. En Java la biblioteca tiene un libro, pero no se pudo leer:

    Library_1 (address="San Martin 100", name="Central", telephone="358-4600000", web_page="www.central.org")
    └── books: !error(no existe el getter Library.getMissing())
"""
from checker_support import counts_in, problems_in, read_report


def test_no_invariant_is_evaluated_if_a_getter_failed():
    """library_has_books exige al menos un libro. No se sabe si se cumple: no debe dar VIOLATED, sino NOT EVALUATED.

    Los demás invariantes tampoco se evalúan, aunque no usen books."""
    # Arrange
    only_not_evaluated = [0, 0, 1, 0]                   # PASS, VIOLATED, NOT EVALUATED, NO OBJECTS

    # Act
    report = read_report("failed_getter")

    # Assert
    counts = counts_in(report)
    assert "library_has_books" in counts
    assert all(invariant_counts == only_not_evaluated for invariant_counts in counts.values())


def test_the_report_names_the_getter_that_failed():
    """El informe explica el motivo, para que se pueda corregir la función de abstracción."""
    # Arrange
    expected_details = [
        "  context Library inv library_has_books: self.books->size() > 0",
        "  Example:     instance_1_Library_test",
        "  The instance has missing values (the getter failed or B-UML cannot represent them):",
        "  Library_1.books: getter failed: no existe el getter Library.getMissing()"]

    # Act
    report = read_report("failed_getter")

    # Assert
    assert problems_in(report)["library_has_books", "NOT EVALUATED"] == expected_details
