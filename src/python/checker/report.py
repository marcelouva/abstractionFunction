"""El informe de conformidad: un solo archivo, con el resumen y un ejemplo de cada problema (en inglés básico)."""
import os
from typing import Dict, List, Tuple

from deserializer.errors import SerDumpError

from .model_loader import Instance
from .outcomes import NOT_EVALUATED, VIOLATED, InvariantOutcome
from .summary import Summary

REPORT_FILE = "conformance_report.txt"
PROBLEMS = (VIOLATED, NOT_EVALUATED)                    # los resultados que se detallan, con un ejemplo

LEGEND = """\
What the results mean:
  PASS           the invariant is true in the instance.
  VIOLATED       the invariant is false in the instance.
  NOT EVALUATED  the result is unknown: B-OCL could not evaluate the invariant, or the
                 instance has missing values. It is not counted as a violation.
  NO OBJECTS     the instance has no object of exactly the context class (subclasses
                 do not count), so B-OCL has nothing to evaluate."""


class Report:
    """Reúne los resultados de todas las instancias. De las instancias guarda sólo las que sirven de ejemplo."""

    def __init__(self, source: str, invariants: list, unsupported: Dict[str, List[str]]):
        """source: la carpeta de las instancias, para el encabezado. invariants y unsupported: los de InstanceChecker."""
        self.source = source
        self.invariants = invariants
        self.summary = Summary(invariants, unsupported)
        # (invariante, resultado) -> la instancia con menos objetos que lo tiene, y ese resultado
        self.examples: Dict[Tuple[str, str], Tuple[Instance, InvariantOutcome]] = {}

    def add(self, instance: Instance, outcomes: List[InvariantOutcome]):
        """Suma los resultados de una instancia y la toma como ejemplo donde sea la más chica hasta ahora."""
        self.summary.add(outcomes)
        for outcome in outcomes:
            if outcome.result not in PROBLEMS:
                continue
            key = (outcome.constraint.name, outcome.result)
            if key not in self.examples or instance.size < self.examples[key][0].size:
                self.examples[key] = (instance, outcome)

    def write(self, folder: str) -> str:
        """Escribe el informe en la carpeta, que crea si no existe, y devuelve su ruta. Reemplaza el anterior."""
        path = os.path.join(folder, REPORT_FILE)
        try:
            os.makedirs(folder, exist_ok=True)
            with open(path, "w", encoding="utf-8") as f:
                f.write("\n".join(self.lines()) + "\n")
        except OSError as e:
            raise SerDumpError(f"no se puede escribir {path}: {e.strerror}")
        return path

    def lines(self) -> List[str]:
        """El informe completo, línea por línea."""
        lines = ["OCL CONFORMANCE REPORT (B-OCL)", "",
                 f"Models:      {self.source}",
                 f"Checked:     {self.summary.total} instances",
                 f"Invariants:  {len(self.invariants)}", "",
                 *LEGEND.splitlines(), "",
                 "=== SUMMARY ===", "", *self.summary.lines(), "",
                 "=== PROBLEMS, WITH ONE EXAMPLE EACH ==="]
        if not self.examples:
            return [*lines, "", "None."]
        for invariant in self.invariants:
            for result in PROBLEMS:
                if (invariant.name, result) in self.examples:
                    lines += ["", *self._problem_lines(invariant, result)]
        return lines

    def _problem_lines(self, invariant, result: str) -> List[str]:
        """Un problema: en cuántas instancias aparece, la expresión OCL y el ejemplo."""
        instance, outcome = self.examples[invariant.name, result]
        count = self.summary.by_invariant[invariant.name][result]
        lines = [f"{invariant.name}: {result} in {count} of {self.summary.total} instances",
                 f"  {' '.join(invariant.expression.split())}",
                 f"  Example:     {instance.name}"]
        lines += [f"  Violated by: {name}   (B-OCL evaluated: {expression})"
                  for name, expression in outcome.violators.items()]
        lines += [f"  {note}" for note in outcome.notes]
        if result == VIOLATED:
            lines += [f"    {line}" for line in instance.tree]
        return lines
