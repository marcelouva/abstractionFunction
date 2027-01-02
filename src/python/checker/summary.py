"""El resumen de todas las instancias: cuántas dieron cada resultado, por invariante, y qué no soporta B-OCL.

Es el comienzo del informe y lo que se muestra en pantalla al terminar. Está en inglés básico, como el informe."""
from collections import Counter
from typing import Dict, List

from .outcomes import NOT_EVALUATED, PASS, RESULTS, VIOLATED, InvariantOutcome, instance_result
from .unsupported import HINTS


class Summary:
    """Cuenta los resultados de todas las instancias. No guarda las instancias."""

    def __init__(self, invariants: list, unsupported: Dict[str, List[str]]):
        """invariants: los de InstanceChecker, que son las filas de la tabla. unsupported: lo que B-OCL no evalúa bien
        en cada uno."""
        self.invariants = invariants
        self.unsupported = unsupported
        self.by_invariant: Dict[str, Counter] = {invariant.name: Counter() for invariant in invariants}
        self.by_instance: Counter = Counter()

    @property
    def total(self) -> int:
        """Cuántas instancias se contaron."""
        return sum(self.by_instance.values())

    def add(self, outcomes: List[InvariantOutcome]):
        """Suma los resultados de una instancia."""
        for outcome in outcomes:
            self.by_invariant[outcome.constraint.name][outcome.result] += 1
        self.by_instance[instance_result(outcomes)] += 1

    def lines(self) -> List[str]:
        """La tabla, los totales y la advertencia sobre B-OCL."""
        return [*self._table(), "", *self._totals(), *self._unsupported_warning()]

    def _table(self) -> List[str]:
        """Una fila por invariante. Marca con * los que tienen resultados dudosos."""
        width = max([len("Invariant")] + [len(invariant.name) + 2 for invariant in self.invariants])
        lines = ["Invariant".ljust(width) + "".join(f"  {result}" for result in RESULTS),
                 "-" * width + "".join("  " + "-" * len(result) for result in RESULTS)]
        for invariant in self.invariants:
            counts = self.by_invariant[invariant.name]
            name = invariant.name
            if self.unsupported[name]:
                name += " *"
            lines.append(name.ljust(width) + "".join(f"  {counts[result]:>{len(result)}}" for result in RESULTS))
        return lines

    def _totals(self) -> List[str]:
        return ["Instances (all invariants together):",
                f"  {self.by_instance[PASS]} of {self.total} have no violation and no evaluation problem",
                f"  {self.by_instance[VIOLATED]} of {self.total} violate at least one invariant",
                f"  {self.by_instance[NOT_EVALUATED]} of {self.total} have no violation, but some invariant could not be "
                "evaluated"]

    def _unsupported_warning(self) -> List[str]:
        """Lo que B-OCL no evalúa bien en cada invariante. Si no hay nada, no hay líneas."""
        affected = {name: operations for name, operations in self.unsupported.items() if operations}
        if not affected:
            return []
        lines = ["", "* B-OCL does not support these operations, so PASS and VIOLATED may be wrong:"]
        lines += [f"  {name}: {', '.join(operations)}" for name, operations in affected.items()]
        found = {operation for operations in affected.values() for operation in operations}
        lines += [f"  Tip: {hint}." for operation, hint in HINTS.items() if operation in found]
        return lines
