"""La tabla que se muestra al terminar: cuántas instancias dieron cada resultado, por invariante."""
from collections import Counter
from typing import Dict, List

from .conformance import NOT_EVALUATED, PASS, RESULTS, VIOLATED, InvariantOutcome, instance_result


class Summary:
    """Cuenta los resultados de todas las instancias. No guarda las instancias."""

    def __init__(self, invariants: list, unsupported: Dict[str, List[str]]):
        """invariants: los de InstanceChecker, que son las filas de la tabla. unsupported: lo que B-OCL no evalúa bien
        en cada uno."""
        self.unsupported = unsupported
        self.invariants = invariants
        self.by_invariant: Dict[str, Counter] = {invariant.name: Counter() for invariant in invariants}
        self.by_instance: Counter = Counter()

    def add(self, outcomes: List[InvariantOutcome]):
        """Suma los resultados de una instancia."""
        for outcome in outcomes:
            self.by_invariant[outcome.constraint.name][outcome.result] += 1
        self.by_instance[instance_result(outcomes)] += 1

    def lines(self) -> List[str]:
        """La tabla, los totales y lo que B-OCL no soporta. Marca con * los invariantes con resultados dudosos."""
        width = max([len("Invariante")] + [len(invariant.name) + 2 for invariant in self.invariants])
        lines = ["Invariante".ljust(width) + "".join(f"  {result}" for result in RESULTS),
                 "-" * width + "".join("  " + "-" * len(result) for result in RESULTS)]
        for invariant in self.invariants:
            counts = self.by_invariant[invariant.name]
            name = invariant.name
            if self.unsupported[name]:
                name += " *"
            lines.append(name.ljust(width) + "".join(f"  {counts[result]:>{len(result)}}" for result in RESULTS))
        total = sum(self.by_instance.values())
        lines += ["",
                  f"De {total} instancias:",
                  f"  {self.by_instance[PASS]} cumplen todos los invariantes",
                  f"  {self.by_instance[VIOLATED]} violan al menos uno",
                  f"  {self.by_instance[NOT_EVALUATED]} no violan ninguno, pero alguno no se pudo evaluar"]
        affected = {name: operations for name, operations in self.unsupported.items() if operations}
        if affected:
            lines += ["", "* B-OCL no soporta estas operaciones, así que sus PASS y VIOLATED pueden ser falsos:"]
            lines += [f"  {name}: {', '.join(operations)}" for name, operations in affected.items()]
        return lines
