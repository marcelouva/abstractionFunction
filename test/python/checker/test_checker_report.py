"""Comprueba que el checker genere el informe que corresponde a cada modelo de models/genealogyId/.

Cada test hace lo mismo, con una instancia distinta:

    Arrange    escribe, línea por línea, los problemas que debe detallar el informe
    Act        ejecuta el checker con esa sola instancia, como desde la línea de comandos, y lee conformance_report.txt
    Assert     compara los problemas del informe con los esperados

El docstring de cada test dibuja los objetos del modelo y explica por qué aparece cada violación. Algunas son errores de
B-OCL 1.0.1 y están igual en lo esperado: aquí se comprueba el informe, no la evaluación.

En cada problema, el informe muestra:

    <invariante>: <resultado> in <en cuántas instancias pasa> of <instancias evaluadas> instances
      <expresión OCL>
      Example:     <instancia que sirve de ejemplo>
      Violated by: <objeto que lo viola>   (B-OCL evaluated: <lo que calculó B-OCL en ese objeto>)
        <los objetos de la instancia, como un árbol>

Si B-OCL no pudo evaluar el invariante (NOT EVALUATED), en lugar de los objetos está el error.

Cuando B-OCL compara dos objetos, el orden puede cambiar entre ejecuciones; problem_lines los deja siempre en el mismo.

La tabla del comienzo, con los invariantes que se cumplen, se comprueba en test_checker_report_genealogyID.py.
"""
from types import SimpleNamespace

from checker_support import examples_in, problem_lines, read_report

from checker.model_loader import Instance
from checker.outcomes import PASS, VIOLATED, InvariantOutcome
from checker.report import Report


# ======================================================== el informe de cada modelo de genealogyId
def test_report_of_instance_847_person():
    """El informe de instance_847_Person: una hija de Adam_1 y Man_1, y Man_1 casado con Eve_1.

        Woman_1 (id=6713)
        ├── parents: Adam_1 (id=0)
        └── parents: Man_1 (id=6714)
            └── spouse: Eve_1 (id=1)
                └── spouse: Man_1 (ciclo)

    Invariantes violados:

    - adam_has_no_parents: Adam_1. Es un error de B-OCL: Adam_1 no tiene padres, pero cuenta uno (1 == 0).
    - adam_married_to_eve: Adam_1, que no tiene cónyuge.
    - eve_married_to_adam: Eve_1, cuyo cónyuge es Man_1.

    Los demás problemas son invariantes que B-OCL no pudo evaluar.
    """
    # Arrange
    expected_problems = """
adam_has_no_parents: VIOLATED in 1 of 1 instances
  context Adam inv adam_has_no_parents: self.parents->size()=0
  Example:     instance_847_Person
  Violated by: Adam_1   (B-OCL evaluated: 1 == 0)
    Woman_1 (id=6713)
    ├── parents: Adam_1 (id=0)
    └── parents: Man_1 (id=6714)
        └── spouse: Eve_1 (id=1)
            └── spouse: Man_1 (ciclo)

adam_married_to_eve: VIOLATED in 1 of 1 instances
  context Adam inv adam_married_to_eve: self.spouse->forAll(p | p.id=1 ) and self.spouse->size() = 1
  Example:     instance_847_Person
  Violated by: Adam_1   (B-OCL evaluated: ( ( ) and 0 == 1))
    Woman_1 (id=6713)
    ├── parents: Adam_1 (id=0)
    └── parents: Man_1 (id=6714)
        └── spouse: Eve_1 (id=1)
            └── spouse: Man_1 (ciclo)

eve_married_to_adam: VIOLATED in 1 of 1 instances
  context Eve inv eve_married_to_adam: self.spouse->forAll(p | p.id=0 ) and self.spouse->size() = 1
  Example:     instance_847_Person
  Violated by: Eve_1   (B-OCL evaluated: ( (1 == 0 and 6714 == 0 ) and 2 == 1))
    Woman_1 (id=6713)
    ├── parents: Adam_1 (id=0)
    └── parents: Man_1 (id=6714)
        └── spouse: Eve_1 (id=1)
            └── spouse: Man_1 (ciclo)

man_married_to_a_woman: NOT EVALUATED in 1 of 1 instances
  context Man inv man_married_to_a_woman: self.spouse.oclIsKindOf(Woman)
  Example:     instance_847_Person
  Error while evaluating the constraint (B-OCL):
  TypeError: __str__ returned non-string (type NoneType)

one_adam: NOT EVALUATED in 1 of 1 instances
  context Adam inv one_adam: Adam::allInstances()->size() = 1
  Example:     instance_847_Person
  Error while evaluating the constraint (B-OCL):
  SyntaxError: B-OCL generated an invalid Python expression

one_eve: NOT EVALUATED in 1 of 1 instances
  context Eve inv one_eve: Eve::allInstances()->size() = 1
  Example:     instance_847_Person
  Error while evaluating the constraint (B-OCL):
  SyntaxError: B-OCL generated an invalid Python expression

woman_married_to_a_man: NOT EVALUATED in 1 of 1 instances
  context Woman inv woman_married_to_a_man: self.spouse.oclIsKindOf(Man)
  Example:     instance_847_Person
  Error while evaluating the constraint (B-OCL):
  TypeError: __str__ returned non-string (type NoneType)
""".strip().splitlines()

    # Act
    report = read_report("genealogyId", "instance_847_Person")

    # Assert
    assert problem_lines(report) == expected_problems


def test_report_of_instance_357_adam():
    """El informe de instance_357_Adam: Adam_1 es hijo de Adam_2 y está casado con Eve_1, que es hija de Man_1.

        Adam_1 (id=0)
        ├── parents: Adam_2 (id=0)
        └── spouse: Eve_1 (id=1)
            ├── parents: Man_1 (id=23065)
            └── spouse: Adam_1 (ciclo)

    Invariantes violados:

    - adam_has_no_parents: Adam_1, hijo de Adam_2. Adam_2 es un error de B-OCL: no tiene padres, pero cuenta uno.
    - adam_married_to_eve: Adam_2, que no tiene cónyuge. Adam_1 es un error de B-OCL: está casado con Eve_1, pero cuenta
      dos cónyuges (2 == 1).
    - eve_has_no_parents: Eve_1, hija de Man_1.
    - eve_married_to_adam: Eve_1. Es un error de B-OCL, el mismo que con Adam_1.

    Los demás problemas son invariantes que B-OCL no pudo evaluar.
    """
    # Arrange
    expected_problems = """
adam_has_no_parents: VIOLATED in 1 of 1 instances
  context Adam inv adam_has_no_parents: self.parents->size()=0
  Example:     instance_357_Adam
  Violated by: Adam_1   (B-OCL evaluated: 1 == 0)
  Violated by: Adam_2   (B-OCL evaluated: 1 == 0)
    Adam_1 (id=0)
    ├── parents: Adam_2 (id=0)
    └── spouse: Eve_1 (id=1)
        ├── parents: Man_1 (id=23065)
        └── spouse: Adam_1 (ciclo)

adam_married_to_eve: VIOLATED in 1 of 1 instances
  context Adam inv adam_married_to_eve: self.spouse->forAll(p | p.id=1 ) and self.spouse->size() = 1
  Example:     instance_357_Adam
  Violated by: Adam_1   (B-OCL evaluated: ( (0 == 1 and 1 == 1 ) and 2 == 1))
  Violated by: Adam_2   (B-OCL evaluated: ( ( ) and 0 == 1))
    Adam_1 (id=0)
    ├── parents: Adam_2 (id=0)
    └── spouse: Eve_1 (id=1)
        ├── parents: Man_1 (id=23065)
        └── spouse: Adam_1 (ciclo)

eve_has_no_parents: VIOLATED in 1 of 1 instances
  context Eve inv eve_has_no_parents: self.parents->size()=0
  Example:     instance_357_Adam
  Violated by: Eve_1   (B-OCL evaluated: 1 == 0)
    Adam_1 (id=0)
    ├── parents: Adam_2 (id=0)
    └── spouse: Eve_1 (id=1)
        ├── parents: Man_1 (id=23065)
        └── spouse: Adam_1 (ciclo)

eve_married_to_adam: VIOLATED in 1 of 1 instances
  context Eve inv eve_married_to_adam: self.spouse->forAll(p | p.id=0 ) and self.spouse->size() = 1
  Example:     instance_357_Adam
  Violated by: Eve_1   (B-OCL evaluated: ( (0 == 0 and 1 == 0 ) and 2 == 1))
    Adam_1 (id=0)
    ├── parents: Adam_2 (id=0)
    └── spouse: Eve_1 (id=1)
        ├── parents: Man_1 (id=23065)
        └── spouse: Adam_1 (ciclo)

man_married_to_a_woman: NOT EVALUATED in 1 of 1 instances
  context Man inv man_married_to_a_woman: self.spouse.oclIsKindOf(Woman)
  Example:     instance_357_Adam
  Error while evaluating the constraint (B-OCL):
  TypeError: __str__ returned non-string (type NoneType)

one_adam: NOT EVALUATED in 1 of 1 instances
  context Adam inv one_adam: Adam::allInstances()->size() = 1
  Example:     instance_357_Adam
  Error while evaluating the constraint (B-OCL):
  SyntaxError: B-OCL generated an invalid Python expression

one_eve: NOT EVALUATED in 1 of 1 instances
  context Eve inv one_eve: Eve::allInstances()->size() = 1
  Example:     instance_357_Adam
  Error while evaluating the constraint (B-OCL):
  SyntaxError: B-OCL generated an invalid Python expression
""".strip().splitlines()

    # Act
    report = read_report("genealogyId", "instance_357_Adam")

    # Assert
    assert problem_lines(report) == expected_problems


def test_report_of_instance_399_person():
    """El informe de instance_399_Person: una hija de Eve_1 y Eve_2, y Eve_2 casada con Adam_1.

        Woman_1 (id=2105)
        ├── parents: Eve_1 (id=1)
        └── parents: Eve_2 (id=1)
            └── spouse: Adam_1 (id=0)
                └── spouse: Eve_2 (ciclo)

    Invariantes violados:

    - adam_married_to_eve: Adam_1. Es un error de B-OCL: está casado con Eve_2, pero cuenta dos cónyuges (2 == 1).
    - eve_has_no_parents: Eve_1 y Eve_2. Es un error de B-OCL: no tienen padres, pero cuenta uno en cada una.
    - eve_married_to_adam: Eve_1, que no tiene cónyuge. Eve_2 es un error de B-OCL, el mismo que con Adam_1.

    Los demás problemas son invariantes que B-OCL no pudo evaluar.
    """
    # Arrange
    expected_problems = """
adam_married_to_eve: VIOLATED in 1 of 1 instances
  context Adam inv adam_married_to_eve: self.spouse->forAll(p | p.id=1 ) and self.spouse->size() = 1
  Example:     instance_399_Person
  Violated by: Adam_1   (B-OCL evaluated: ( (0 == 1 and 1 == 1 ) and 2 == 1))
    Woman_1 (id=2105)
    ├── parents: Eve_1 (id=1)
    └── parents: Eve_2 (id=1)
        └── spouse: Adam_1 (id=0)
            └── spouse: Eve_2 (ciclo)

eve_has_no_parents: VIOLATED in 1 of 1 instances
  context Eve inv eve_has_no_parents: self.parents->size()=0
  Example:     instance_399_Person
  Violated by: Eve_1   (B-OCL evaluated: 1 == 0)
  Violated by: Eve_2   (B-OCL evaluated: 1 == 0)
    Woman_1 (id=2105)
    ├── parents: Eve_1 (id=1)
    └── parents: Eve_2 (id=1)
        └── spouse: Adam_1 (id=0)
            └── spouse: Eve_2 (ciclo)

eve_married_to_adam: VIOLATED in 1 of 1 instances
  context Eve inv eve_married_to_adam: self.spouse->forAll(p | p.id=0 ) and self.spouse->size() = 1
  Example:     instance_399_Person
  Violated by: Eve_1   (B-OCL evaluated: ( ( ) and 0 == 1))
  Violated by: Eve_2   (B-OCL evaluated: ( (0 == 0 and 1 == 0 ) and 2 == 1))
    Woman_1 (id=2105)
    ├── parents: Eve_1 (id=1)
    └── parents: Eve_2 (id=1)
        └── spouse: Adam_1 (id=0)
            └── spouse: Eve_2 (ciclo)

one_adam: NOT EVALUATED in 1 of 1 instances
  context Adam inv one_adam: Adam::allInstances()->size() = 1
  Example:     instance_399_Person
  Error while evaluating the constraint (B-OCL):
  SyntaxError: B-OCL generated an invalid Python expression

one_eve: NOT EVALUATED in 1 of 1 instances
  context Eve inv one_eve: Eve::allInstances()->size() = 1
  Example:     instance_399_Person
  Error while evaluating the constraint (B-OCL):
  SyntaxError: B-OCL generated an invalid Python expression

woman_married_to_a_man: NOT EVALUATED in 1 of 1 instances
  context Woman inv woman_married_to_a_man: self.spouse.oclIsKindOf(Man)
  Example:     instance_399_Person
  Error while evaluating the constraint (B-OCL):
  TypeError: __str__ returned non-string (type NoneType)
""".strip().splitlines()

    # Act
    report = read_report("genealogyId", "instance_399_Person")

    # Assert
    assert problem_lines(report) == expected_problems


def test_report_of_instance_74_adam():
    """El informe de instance_74_Adam: Adam_1 es hijo de Adam_2, hijo de Woman_1, y está casado con Man_1.

        Adam_1 (id=0)
        ├── parents: Adam_2 (id=0)
        │   └── parents: Woman_1 (id=1254)
        └── spouse: Man_1 (id=1253)
            └── spouse: Adam_1 (ciclo)

    Invariantes violados:

    - adam_has_no_parents: Adam_1, hijo de Adam_2, y Adam_2, hijo de Woman_1.
    - adam_married_to_eve: Adam_1, casado con Man_1, y Adam_2, que no tiene cónyuge.

    Los demás problemas son invariantes que B-OCL no pudo evaluar.
    """
    # Arrange
    expected_problems = """
adam_has_no_parents: VIOLATED in 1 of 1 instances
  context Adam inv adam_has_no_parents: self.parents->size()=0
  Example:     instance_74_Adam
  Violated by: Adam_1   (B-OCL evaluated: 1 == 0)
  Violated by: Adam_2   (B-OCL evaluated: 2 == 0)
    Adam_1 (id=0)
    ├── parents: Adam_2 (id=0)
    │   └── parents: Woman_1 (id=1254)
    └── spouse: Man_1 (id=1253)
        └── spouse: Adam_1 (ciclo)

adam_married_to_eve: VIOLATED in 1 of 1 instances
  context Adam inv adam_married_to_eve: self.spouse->forAll(p | p.id=1 ) and self.spouse->size() = 1
  Example:     instance_74_Adam
  Violated by: Adam_1   (B-OCL evaluated: ( (0 == 1 and 1253 == 1 ) and 2 == 1))
  Violated by: Adam_2   (B-OCL evaluated: ( ( ) and 0 == 1))
    Adam_1 (id=0)
    ├── parents: Adam_2 (id=0)
    │   └── parents: Woman_1 (id=1254)
    └── spouse: Man_1 (id=1253)
        └── spouse: Adam_1 (ciclo)

man_married_to_a_woman: NOT EVALUATED in 1 of 1 instances
  context Man inv man_married_to_a_woman: self.spouse.oclIsKindOf(Woman)
  Example:     instance_74_Adam
  Error while evaluating the constraint (B-OCL):
  TypeError: __str__ returned non-string (type NoneType)

one_adam: NOT EVALUATED in 1 of 1 instances
  context Adam inv one_adam: Adam::allInstances()->size() = 1
  Example:     instance_74_Adam
  Error while evaluating the constraint (B-OCL):
  SyntaxError: B-OCL generated an invalid Python expression

woman_married_to_a_man: NOT EVALUATED in 1 of 1 instances
  context Woman inv woman_married_to_a_man: self.spouse.oclIsKindOf(Man)
  Example:     instance_74_Adam
  Error while evaluating the constraint (B-OCL):
  TypeError: __str__ returned non-string (type NoneType)
""".strip().splitlines()

    # Act
    report = read_report("genealogyId", "instance_74_Adam")

    # Assert
    assert problem_lines(report) == expected_problems


def test_report_of_instance_185_eve():
    """El informe de instance_185_Eve: Eve_1 es hija de Eve_2, hija de Man_1, y está casada con Woman_1.

        Eve_1 (id=1)
        ├── parents: Eve_2 (id=1)
        │   └── parents: Man_1 (id=5498)
        └── spouse: Woman_1 (id=5497)
            └── spouse: Eve_1 (ciclo)

    Invariantes violados:

    - eve_has_no_parents: Eve_1, hija de Eve_2, y Eve_2, hija de Man_1.
    - eve_married_to_adam: Eve_1, casada con Woman_1, y Eve_2, que no tiene cónyuge.

    Los demás problemas son invariantes que B-OCL no pudo evaluar.
    """
    # Arrange
    expected_problems = """
eve_has_no_parents: VIOLATED in 1 of 1 instances
  context Eve inv eve_has_no_parents: self.parents->size()=0
  Example:     instance_185_Eve
  Violated by: Eve_1   (B-OCL evaluated: 1 == 0)
  Violated by: Eve_2   (B-OCL evaluated: 2 == 0)
    Eve_1 (id=1)
    ├── parents: Eve_2 (id=1)
    │   └── parents: Man_1 (id=5498)
    └── spouse: Woman_1 (id=5497)
        └── spouse: Eve_1 (ciclo)

eve_married_to_adam: VIOLATED in 1 of 1 instances
  context Eve inv eve_married_to_adam: self.spouse->forAll(p | p.id=0 ) and self.spouse->size() = 1
  Example:     instance_185_Eve
  Violated by: Eve_1   (B-OCL evaluated: ( (1 == 0 and 5497 == 0 ) and 2 == 1))
  Violated by: Eve_2   (B-OCL evaluated: ( ( ) and 0 == 1))
    Eve_1 (id=1)
    ├── parents: Eve_2 (id=1)
    │   └── parents: Man_1 (id=5498)
    └── spouse: Woman_1 (id=5497)
        └── spouse: Eve_1 (ciclo)

man_married_to_a_woman: NOT EVALUATED in 1 of 1 instances
  context Man inv man_married_to_a_woman: self.spouse.oclIsKindOf(Woman)
  Example:     instance_185_Eve
  Error while evaluating the constraint (B-OCL):
  TypeError: __str__ returned non-string (type NoneType)

one_eve: NOT EVALUATED in 1 of 1 instances
  context Eve inv one_eve: Eve::allInstances()->size() = 1
  Example:     instance_185_Eve
  Error while evaluating the constraint (B-OCL):
  SyntaxError: B-OCL generated an invalid Python expression

woman_married_to_a_man: NOT EVALUATED in 1 of 1 instances
  context Woman inv woman_married_to_a_man: self.spouse.oclIsKindOf(Man)
  Example:     instance_185_Eve
  Error while evaluating the constraint (B-OCL):
  TypeError: __str__ returned non-string (type NoneType)
""".strip().splitlines()

    # Act
    report = read_report("genealogyId", "instance_185_Eve")

    # Assert
    assert problem_lines(report) == expected_problems


# ================================================================= qué ejemplo elige el informe
# Los modelos de genealogyId tienen todos 4 objetos y algún problema, así que no sirven para estos dos casos. Se usan un
# invariante y resultados escritos a mano, sin ejecutar B-OCL.
INVARIANT = SimpleNamespace(name="inv_1", expression="context Person inv inv_1: self.id = 0")


def instance_with(name, objects):
    """Una instancia inventada, con ese nombre y esa cantidad de objetos."""
    return Instance(name, SimpleNamespace(objects=range(objects)), ["Person_1"], [])


def test_the_example_is_the_smallest_instance():
    """Si varias instancias violan un invariante, el ejemplo es la que tiene menos objetos, la más fácil de leer.

    Aquí lo violan tres, con 3, 2 y 4 objetos: el ejemplo debe ser la segunda.
    """
    # Arrange
    report = Report("models", [INVARIANT], {"inv_1": []})
    violated = InvariantOutcome(INVARIANT, VIOLATED, {"Person_1": "1 == 0"})

    # Act
    report.add(instance_with("instance_1_Person", objects=3), [violated])
    report.add(instance_with("instance_2_Person", objects=2), [violated])
    report.add(instance_with("instance_3_Person", objects=4), [violated])

    # Assert
    assert examples_in(report.lines()) == {("inv_1", "VIOLATED"): "instance_2_Person"}


def test_a_report_without_problems_has_no_examples():
    """Si todos los invariantes se cumplen, no hay nada que detallar: la sección de problemas dice "None."."""
    # Arrange
    report = Report("models", [INVARIANT], {"inv_1": []})
    passed = InvariantOutcome(INVARIANT, PASS)

    # Act
    report.add(instance_with("instance_1_Person", objects=1), [passed])

    # Assert
    assert problem_lines(report.lines()) == ["None."]
