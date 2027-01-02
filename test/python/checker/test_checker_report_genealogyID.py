"""Comprueba que el informe del checker se corresponda con las instancias de models/genealogyId/.

Hay un test por instancia, con el informe de esa sola instancia, y otros con el informe de las cinco. Los objetos se
comparan con el árbol que está en el docstring de cada instancia.

Los resultados esperados son los que da B-OCL 1.0.1, también donde se equivoca: aquí se comprueba el informe, no la
evaluación. Si B-OCL evalúa bien cada invariante lo comprueban los test_checker_genealogyID_<clase>.py.
"""
from checker_support import (counts_in, examples_in, expressions_in, invariants_with, read_report, run_checker,
                             tree_of_model, trees_in, violations_in)

# B-OCL no evalúa los invariantes de Person en los objetos de sus subclases, y ninguna instancia tiene un Person
PERSON_INVARIANTS = [
    "marriage_is_symmetric",
    "not_married_to_a_parent",
    "not_own_ancestor",
    "spouses_share_no_parent",
    "two_parents_are_a_woman_and_a_man",
    "two_parents_except_adam_and_eve",
]


def test_report_instance_847_person():
    """Adam, Eve, Man y Woman: hay un objeto de cada clase."""
    # Arrange
    expected_tree = tree_of_model("genealogyId", "instance_847_Person")
    expected_pass = ["Adam_inv_15_1", "Eve_inv_16_1", "eve_has_no_parents"]
    expected_violations = {
        "adam_has_no_parents": ["Adam_1"],
        "adam_married_to_eve": ["Adam_1"],
        "eve_married_to_adam": ["Eve_1"],
    }
    expected_not_evaluated = ["man_married_to_a_woman", "one_adam", "one_eve", "woman_married_to_a_man"]
    expected_no_objects = PERSON_INVARIANTS

    # Act
    report = read_report("genealogyId", "instance_847_Person")

    # Assert
    assert invariants_with(report, "PASS") == expected_pass
    assert violations_in(report) == expected_violations
    assert invariants_with(report, "NOT EVALUATED") == expected_not_evaluated
    assert sorted(invariants_with(report, "NO OBJECTS")) == sorted(expected_no_objects)
    assert set(examples_in(report).values()) == {"instance_847_Person"}
    for tree in trees_in(report).values():
        assert tree == expected_tree


def test_report_instance_357_adam():
    """Dos Adam, una Eve y un Man; ninguna Woman."""
    # Arrange
    expected_tree = tree_of_model("genealogyId", "instance_357_Adam")
    expected_pass = ["Adam_inv_15_1", "Eve_inv_16_1"]
    expected_violations = {
        "adam_has_no_parents": ["Adam_1", "Adam_2"],
        "adam_married_to_eve": ["Adam_1", "Adam_2"],
        "eve_has_no_parents": ["Eve_1"],
        "eve_married_to_adam": ["Eve_1"],
    }
    expected_not_evaluated = ["man_married_to_a_woman", "one_adam", "one_eve"]
    expected_no_objects = ["woman_married_to_a_man"] + PERSON_INVARIANTS

    # Act
    report = read_report("genealogyId", "instance_357_Adam")

    # Assert
    assert invariants_with(report, "PASS") == expected_pass
    assert violations_in(report) == expected_violations
    assert invariants_with(report, "NOT EVALUATED") == expected_not_evaluated
    assert sorted(invariants_with(report, "NO OBJECTS")) == sorted(expected_no_objects)
    assert set(examples_in(report).values()) == {"instance_357_Adam"}
    for tree in trees_in(report).values():
        assert tree == expected_tree


def test_report_instance_399_person():
    """Un Adam, dos Eve y una Woman; ningún Man."""
    # Arrange
    expected_tree = tree_of_model("genealogyId", "instance_399_Person")
    expected_pass = ["Adam_inv_15_1", "Eve_inv_16_1", "adam_has_no_parents"]
    expected_violations = {
        "adam_married_to_eve": ["Adam_1"],
        "eve_has_no_parents": ["Eve_1", "Eve_2"],
        "eve_married_to_adam": ["Eve_1", "Eve_2"],
    }
    expected_not_evaluated = ["one_adam", "one_eve", "woman_married_to_a_man"]
    expected_no_objects = ["man_married_to_a_woman"] + PERSON_INVARIANTS

    # Act
    report = read_report("genealogyId", "instance_399_Person")

    # Assert
    assert invariants_with(report, "PASS") == expected_pass
    assert violations_in(report) == expected_violations
    assert invariants_with(report, "NOT EVALUATED") == expected_not_evaluated
    assert sorted(invariants_with(report, "NO OBJECTS")) == sorted(expected_no_objects)
    assert set(examples_in(report).values()) == {"instance_399_Person"}
    for tree in trees_in(report).values():
        assert tree == expected_tree


def test_report_instance_74_adam():
    """Dos Adam, un Man y una Woman; ninguna Eve."""
    # Arrange
    expected_tree = tree_of_model("genealogyId", "instance_74_Adam")
    expected_pass = ["Adam_inv_15_1"]
    expected_violations = {
        "adam_has_no_parents": ["Adam_1", "Adam_2"],
        "adam_married_to_eve": ["Adam_1", "Adam_2"],
    }
    expected_not_evaluated = ["man_married_to_a_woman", "one_adam", "woman_married_to_a_man"]
    expected_no_objects = ["Eve_inv_16_1", "eve_has_no_parents", "eve_married_to_adam", "one_eve"] + PERSON_INVARIANTS

    # Act
    report = read_report("genealogyId", "instance_74_Adam")

    # Assert
    assert invariants_with(report, "PASS") == expected_pass
    assert violations_in(report) == expected_violations
    assert invariants_with(report, "NOT EVALUATED") == expected_not_evaluated
    assert sorted(invariants_with(report, "NO OBJECTS")) == sorted(expected_no_objects)
    assert set(examples_in(report).values()) == {"instance_74_Adam"}
    for tree in trees_in(report).values():
        assert tree == expected_tree


def test_report_instance_185_eve():
    """Dos Eve, un Man y una Woman; ningún Adam."""
    # Arrange
    expected_tree = tree_of_model("genealogyId", "instance_185_Eve")
    expected_pass = ["Eve_inv_16_1"]
    expected_violations = {
        "eve_has_no_parents": ["Eve_1", "Eve_2"],
        "eve_married_to_adam": ["Eve_1", "Eve_2"],
    }
    expected_not_evaluated = ["man_married_to_a_woman", "one_eve", "woman_married_to_a_man"]
    expected_no_objects = [
        "Adam_inv_15_1", "adam_has_no_parents", "adam_married_to_eve", "one_adam",
    ] + PERSON_INVARIANTS

    # Act
    report = read_report("genealogyId", "instance_185_Eve")

    # Assert
    assert invariants_with(report, "PASS") == expected_pass
    assert violations_in(report) == expected_violations
    assert invariants_with(report, "NOT EVALUATED") == expected_not_evaluated
    assert sorted(invariants_with(report, "NO OBJECTS")) == sorted(expected_no_objects)
    assert set(examples_in(report).values()) == {"instance_185_Eve"}
    for tree in trees_in(report).values():
        assert tree == expected_tree


def test_report_summary():
    """La tabla cuenta las 5 instancias."""
    # Arrange
    expected_counts = {                     # PASS, VIOLATED, NOT EVALUATED, NO OBJECTS
        "Adam_inv_15_1": [4, 0, 0, 1],
        "Eve_inv_16_1": [4, 0, 0, 1],
        "adam_has_no_parents": [1, 3, 0, 1],
        "adam_married_to_eve": [0, 4, 0, 1],
        "eve_has_no_parents": [1, 3, 0, 1],
        "eve_married_to_adam": [0, 4, 0, 1],
        "man_married_to_a_woman": [0, 0, 4, 1],
        "marriage_is_symmetric": [0, 0, 0, 5],
        "not_married_to_a_parent": [0, 0, 0, 5],
        "not_own_ancestor": [0, 0, 0, 5],
        "one_adam": [0, 0, 4, 1],
        "one_eve": [0, 0, 4, 1],
        "spouses_share_no_parent": [0, 0, 0, 5],
        "two_parents_are_a_woman_and_a_man": [0, 0, 0, 5],
        "two_parents_except_adam_and_eve": [0, 0, 0, 5],
        "woman_married_to_a_man": [0, 0, 4, 1],
    }
    expected_totals = [
        "Instances (all invariants together):",
        "  0 of 5 have no violation and no evaluation problem",
        "  5 of 5 violate at least one invariant",
        "  0 of 5 have no violation, but some invariant could not be evaluated",
    ]

    # Act
    report = read_report("genealogyId")

    # Assert
    assert counts_in(report) == expected_counts
    start = report.index(expected_totals[0])
    assert report[start:start + 4] == expected_totals


def test_report_examples():
    """Cada problema lleva el nombre de una instancia de ejemplo: si tienen la misma cantidad de objetos, la primera."""
    # Arrange
    expected_examples = {
        ("adam_has_no_parents", "VIOLATED"): "instance_74_Adam",
        ("adam_married_to_eve", "VIOLATED"): "instance_74_Adam",
        ("eve_has_no_parents", "VIOLATED"): "instance_357_Adam",            # en 74_Adam no hay ninguna Eve
        ("eve_married_to_adam", "VIOLATED"): "instance_357_Adam",
        ("man_married_to_a_woman", "NOT EVALUATED"): "instance_74_Adam",
        ("one_adam", "NOT EVALUATED"): "instance_74_Adam",
        ("one_eve", "NOT EVALUATED"): "instance_357_Adam",
        ("woman_married_to_a_man", "NOT EVALUATED"): "instance_74_Adam",
    }

    # Act
    report = read_report("genealogyId")

    # Assert
    assert examples_in(report) == expected_examples
    for (invariant, result), instance in expected_examples.items():
        if result == "VIOLATED":
            assert trees_in(report)[invariant] == tree_of_model("genealogyId", instance)


def test_report_shows_what_bocl_evaluated():
    """La expresión deja ver los errores de B-OCL: Adam_2 tiene un padre o una madre, pero B-OCL cuenta dos."""
    # Arrange
    expected_expressions = {"Adam_1": "1 == 0", "Adam_2": "2 == 0"}

    # Act
    report = read_report("genealogyId", "instance_74_Adam")

    # Assert
    assert expressions_in(report)["adam_has_no_parents"] == expected_expressions


def test_screen_shows_the_summary_of_the_report():
    """En pantalla se muestra el mismo resumen que en el informe."""
    # Arrange
    title = "=== SUMMARY ==="

    # Act
    report, screen = run_checker("genealogyId", "instance_*.py")

    # Assert
    start = report.index(title) + 2
    assert screen == report[start:start + len(screen)]
