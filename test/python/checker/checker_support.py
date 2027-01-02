"""Funciones comunes a los tests del checker, para cualquier caso de estudio.

Cada caso tiene una carpeta models/<caso>/ con archivos que escribió el deserializador:

    model.py                    clases e invariantes OCL
    instance_<i>_<ser>.py       una instancia, con el árbol de sus objetos al comienzo
"""
import ast
import contextlib
import functools
import io
import re
import shutil
import sys
import tempfile
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(PROJECT_ROOT / "src" / "python"))

from checker.bocl import Bocl
from checker.cli import main
from checker.conformance import InstanceChecker
from checker.model_loader import ModelLoader

MODELS = Path(__file__).parent / "models"

# líneas del informe que leen los tests: si cambia el formato, se ajusta sólo esto
RESULTS = ("PASS", "VIOLATED", "NOT EVALUATED", "NO OBJECTS")       # las columnas de la tabla
SUMMARY_LINE = re.compile(r"(?P<invariant>\w+)(?: \*)?\s+(?P<counts>\d+\s+\d+\s+\d+\s+\d+)")
PROBLEMS_TITLE = "=== PROBLEMS, WITH ONE EXAMPLE EACH ==="
PROBLEM_LINE = re.compile(r"(?P<invariant>\w+): (?P<result>VIOLATED|NOT EVALUATED) in (?P<count>\d+) of \d+ instances")
EXAMPLE = "  Example:     "
VIOLATED_BY = re.compile(r"  Violated by: (?P<object>\w+)   \(B-OCL evaluated: (?P<expression>.+)\)")
TREE_INDENT = "    "
TWO_COMPARISONS = re.compile(r"(\d+ == \d+) and (\d+ == \d+) \)")      # lo que arma forAll con dos objetos


# ============================================================================== evaluación
def evaluate(case, invariant):
    """El resultado que da el checker a un invariante en cada instancia: {"instance_357_Adam": "VIOLATED"}."""
    return {instance: results[invariant] for instance, results in check_case(case).items()}


@functools.cache                            # las instancias se evalúan una sola vez por caso
def check_case(case):
    """Todos los resultados de models/<case>/: instancia -> {invariante: resultado}."""
    folder = MODELS / case
    try:
        loader = ModelLoader(str(folder))
        checker = InstanceChecker(Bocl(), loader.domain)
        results = {}
        for file in loader.files:
            outcomes = checker.check(loader.load(file))
            results[Path(file.path).stem] = {outcome.constraint.name: outcome.result for outcome in outcomes}
        return results
    finally:
        unload_model(folder)


def unload_model(folder):
    """Quita el model.py que deja cargado ModelLoader, para que otros tests no lo usen por error."""
    sys.modules.pop("model", None)
    if str(folder) in sys.path:
        sys.path.remove(str(folder))


# ================================================================================= informe
def read_report(case, instance=None):
    """El informe que escribe el checker, como lista de líneas.

    instance: para evaluar una sola ("instance_357_Adam"); por defecto, todas las de models/<case>/."""
    report, _ = run_checker(case, f"{instance or 'instance_*'}.py")
    return report


@functools.cache
def run_checker(case, instances):
    """Ejecuta el checker como desde la línea de comandos, en una copia temporal de models/<case>/.

    instances: patrón con los archivos de las instancias. Devuelve las líneas del informe y las de la pantalla."""
    with tempfile.TemporaryDirectory() as temporary:
        folder = Path(temporary, "objectModels")
        folder.mkdir()
        for path in [MODELS / case / "model.py", *(MODELS / case).glob(instances)]:
            shutil.copy(path, folder)

        screen = io.StringIO()
        try:
            with contextlib.redirect_stdout(screen):
                exit_code = main([str(folder)])
        finally:
            unload_model(folder)
        assert exit_code == 0, "el checker falló: ver el mensaje de error en stderr"

        report = Path(temporary, "results", "conformance_report.txt").read_text(encoding="utf-8")
        return report.splitlines(), screen.getvalue().splitlines()


def counts_in(report):
    """Las filas de la tabla: {"one_adam": [PASS, VIOLATED, NOT EVALUATED, NO OBJECTS]}."""
    matches = [SUMMARY_LINE.fullmatch(line) for line in report]
    return {match["invariant"]: [int(count) for count in match["counts"].split()] for match in matches if match}


def invariants_with(report, result):
    """Los invariantes que tienen ese resultado en alguna instancia, en orden: ["Adam_inv_15_1", "Eve_inv_16_1"]."""
    column = RESULTS.index(result)
    return [invariant for invariant, counts in counts_in(report).items() if counts[column] > 0]


def problem_lines(report):
    """La última sección del informe, la que detalla los problemas, sin su título: una lista de líneas.

    BESSER guarda los enlaces en un set, así que las comparaciones que arma forAll pueden salir en cualquier orden:
    "0 == 1 and 1 == 1" o "1 == 1 and 0 == 1". Aquí se ordenan, para que los tests no dependan de eso."""
    start = report.index(PROBLEMS_TITLE) + 2            # después del título hay una línea vacía
    return [TWO_COMPARISONS.sub(sort_comparisons, line) for line in report[start:]]


def sort_comparisons(match):
    """Las dos comparaciones que encontró TWO_COMPARISONS, en orden alfabético."""
    first, second = sorted(match.groups())
    return f"{first} and {second} )"


def problems_in(report):
    """Los problemas que detalla el informe: {("one_adam", "NOT EVALUATED"): líneas del detalle}."""
    problems = {}
    for line in problem_lines(report):
        if match := PROBLEM_LINE.fullmatch(line):
            details = problems[match["invariant"], match["result"]] = []
        elif line:
            details.append(line)
    return problems


def examples_in(report):
    """La instancia de ejemplo de cada problema: {("one_adam", "NOT EVALUATED"): "instance_74_Adam"}."""
    return {problem: value_of(EXAMPLE, details) for problem, details in problems_in(report).items()}


def violations_in(report):
    """Los objetos que violan cada invariante en su ejemplo: {"adam_has_no_parents": ["Adam_1", "Adam_2"]}."""
    return {invariant: list(expressions) for invariant, expressions in expressions_in(report).items()}


def expressions_in(report):
    """Lo que evaluó B-OCL en cada objeto que viola un invariante: {"adam_has_no_parents": {"Adam_1": "1 == 0"}}."""
    expressions = {}
    for (invariant, result), details in problems_in(report).items():
        if result == "VIOLATED":
            matches = [VIOLATED_BY.fullmatch(line) for line in details]
            expressions[invariant] = {match["object"]: match["expression"] for match in matches if match}
    return expressions


def trees_in(report):
    """El árbol de objetos del ejemplo de cada invariante violado: {"adam_has_no_parents": líneas del árbol}."""
    trees = {}
    for (invariant, result), details in problems_in(report).items():
        if result == "VIOLATED":
            trees[invariant] = [line.removeprefix(TREE_INDENT) for line in details if line.startswith(TREE_INDENT)]
    return trees


def value_of(label, details):
    """Lo que sigue a una etiqueta, que debe aparecer una sola vez."""
    (value,) = [line.removeprefix(label) for line in details if line.startswith(label)]
    return value


def tree_of_model(case, instance):
    """El árbol de objetos del docstring de models/<case>/<instance>.py."""
    code = (MODELS / case / f"{instance}.py").read_text(encoding="utf-8")
    return ast.get_docstring(ast.parse(code)).splitlines()
