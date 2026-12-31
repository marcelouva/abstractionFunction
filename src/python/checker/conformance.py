"""Evalúa los invariantes OCL del modelo de clases en una instancia e identifica qué objetos los violan.

Los mensajes están en inglés básico, porque se escriben en los archivos de resultados."""
import re
from dataclasses import dataclass, field
from typing import Any, Dict, List

from .bocl import Bocl, object_name, object_order
from .model_loader import Instance
from .unsupported import unsupported_operations

# resultado de un invariante en una instancia
PASS, VIOLATED, NOT_EVALUATED, NO_OBJECTS = "PASS", "VIOLATED", "NOT EVALUATED", "NO OBJECTS"
RESULTS = (PASS, VIOLATED, NOT_EVALUATED, NO_OBJECTS)


@dataclass
class InvariantOutcome:
    """Resultado de un invariante en una instancia."""
    constraint: Any                                     # restricción de B-UML (name, expression, context)
    result: str                                         # uno de RESULTS
    details: List[str] = field(default_factory=list)    # qué objetos lo violan, o por qué no se pudo evaluar
    # lo que B-OCL no evalúa bien en este invariante. Vacío con NO OBJECTS: no se evaluó nada
    unsupported: List[str] = field(default_factory=list)


class InstanceChecker:
    """Evalúa los invariantes del modelo de clases. Se crea una vez y se usa con todas las instancias."""

    def __init__(self, bocl: Bocl, domain):
        """Toma del modelo las restricciones que son invariantes ('inv'), ordenadas por nombre."""
        self.bocl = bocl
        self.domain = domain
        self.invariants = sorted((c for c in domain.constraints if re.search(r"\binv\b", c.expression)),
                                 key=lambda c: c.name or "")
        # invariante -> lo que B-OCL no evalúa bien; depende sólo de la expresión, así que se calcula una vez
        self.unsupported: Dict[str, List[str]] = {c.name: self._find_unsupported(c) for c in self.invariants}

    def check(self, instance: Instance) -> List[InvariantOutcome]:
        """El resultado de cada invariante en la instancia, en el orden de self.invariants.

        Si faltan valores que B-UML no puede representar, no se evalúa ninguno: el resultado podría ser falso."""
        if instance.omitted:
            reason = ["The instance has values that B-UML cannot represent:", *instance.omitted]
            return [InvariantOutcome(constraint, NOT_EVALUATED, reason) for constraint in self.invariants]
        return [self._check_invariant(constraint, instance.object_model) for constraint in self.invariants]

    def _find_unsupported(self, constraint) -> List[str]:
        """Lo que B-OCL no evalúa bien en un invariante. Si no se puede parsear, nada: check informa ese error."""
        try:
            ast, _ = self.bocl.parse(constraint, self.domain, None)
        except Exception:
            return []
        return unsupported_operations(ast, constraint.expression)

    def _check_invariant(self, constraint, object_model) -> InvariantOutcome:
        """Evalúa un invariante. Un error de B-OCL no corta el proceso: el resultado es NOT EVALUATED."""
        context_objects = sorted(self.bocl.context_objects(object_model, constraint.context.name), key=object_order)
        if not context_objects:
            return InvariantOutcome(constraint, NO_OBJECTS)
        unsupported = self.unsupported[constraint.name]
        stage = "parsing the constraint (B-OCL)"
        try:
            ast, context_name = self.bocl.parse(constraint, self.domain, object_model)
            stage = "evaluating the constraint (B-OCL)"
            holds = self.bocl.evaluate(ast, object_model, context_name)
        except Exception as e:
            return InvariantOutcome(constraint, NOT_EVALUATED, [f"Error while {stage}:", describe_error(e)],
                                    unsupported)
        if holds:
            return InvariantOutcome(constraint, PASS, unsupported=unsupported)
        return InvariantOutcome(constraint, VIOLATED,
                                self._violation_details(ast, object_model, context_name, context_objects),
                                unsupported)

    def _violation_details(self, ast, object_model, context_name, context_objects) -> List[str]:
        """Los objetos que violan el invariante, con la expresión que evaluó B-OCL.

        Repite la evaluación objeto por objeto, porque el resultado de B-OCL es uno solo para toda la instancia."""
        details = []
        found = False
        for obj in context_objects:
            name = object_name(obj)
            try:
                holds, expression = self.bocl.evaluate_object(ast, object_model, context_name, obj)
            except Exception as e:
                details.append(f"{name}: B-OCL could not evaluate it on its own ({type(e).__name__}: {e})")
                continue
            if not holds:
                found = True
                details.append(f"{name} violates it   (B-OCL evaluated: {expression})")
        if not found:
            details.append("No single object fails on its own: the invariant fails only when all objects are "
                           "evaluated together.")
        return details


def instance_result(outcomes: List[InvariantOutcome]) -> str:
    """El resultado de la instancia completa, según el peor de sus invariantes: VIOLATED, después NOT EVALUATED y,
    si no hay ninguno de esos, PASS."""
    results = {outcome.result for outcome in outcomes}
    if VIOLATED in results:
        return VIOLATED
    if NOT_EVALUATED in results:
        return NOT_EVALUATED
    return PASS


def describe_error(exc: Exception) -> str:
    """Tipo y mensaje del error de B-OCL.

    Un SyntaxError lleva un mensaje fijo. Viene de la expresión Python que arma B-OCL, que puede incluir la
    hora en que se creó cada objeto: con el mensaje de Python, el resultado cambiaría según la hora."""
    if isinstance(exc, SyntaxError):
        message = "B-OCL generated an invalid Python expression"
    else:
        message = " ".join(str(exc).split())
    return f"{type(exc).__name__}: {message}"
