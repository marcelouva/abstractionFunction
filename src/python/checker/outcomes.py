"""Los resultados de evaluar los invariantes. No depende del evaluador: los usan InstanceChecker y los informes."""
from dataclasses import dataclass, field
from typing import Any, Dict, List

# resultado de un invariante en una instancia
PASS, VIOLATED, NOT_EVALUATED, NO_OBJECTS = "PASS", "VIOLATED", "NOT EVALUATED", "NO OBJECTS"
RESULTS = (PASS, VIOLATED, NOT_EVALUATED, NO_OBJECTS)


@dataclass
class InvariantOutcome:
    """Resultado de un invariante en una instancia."""
    constraint: Any                                     # restricción de B-UML (name, expression, context)
    result: str                                         # uno de RESULTS
    # con VIOLATED: los objetos que lo violan -> la expresión que calculó el evaluador en cada uno
    violators: Dict[str, str] = field(default_factory=dict)
    notes: List[str] = field(default_factory=list)      # por qué no se pudo evaluar el invariante o algún objeto


def instance_result(outcomes: List[InvariantOutcome]) -> str:
    """El resultado de la instancia completa, según el peor de sus invariantes: VIOLATED, después NOT EVALUATED y,
    si no hay ninguno de esos, PASS."""
    results = {outcome.result for outcome in outcomes}
    if VIOLATED in results:
        return VIOLATED
    if NOT_EVALUATED in results:
        return NOT_EVALUATED
    return PASS
