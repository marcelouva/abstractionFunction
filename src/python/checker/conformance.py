"""Evalúa los invariantes OCL del modelo de clases en una instancia e identifica qué objetos los violan.

Los mensajes están en inglés básico, porque se escriben en el informe."""
import re
from typing import Dict, List, Tuple

from .bocl import Bocl, object_name, object_order
from .model_loader import Instance
from .outcomes import NO_OBJECTS, NOT_EVALUATED, PASS, VIOLATED, InvariantOutcome
from .unsupported import unsupported_operations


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

        Si deserializer omitió algún valor, no se evalúa ninguno: el resultado podría ser falso."""
        if instance.omitted:
            reason = ["The instance has missing values (the getter failed or B-UML cannot represent them):", *instance.omitted]
            return [InvariantOutcome(constraint, NOT_EVALUATED, notes=reason) for constraint in self.invariants]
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
        stage = "parsing the constraint (B-OCL)"
        try:
            ast, context_name = self.bocl.parse(constraint, self.domain, object_model)
            stage = "evaluating the constraint (B-OCL)"
            holds = self.bocl.evaluate(ast, object_model, context_name)
        except Exception as e:
            return InvariantOutcome(constraint, NOT_EVALUATED, notes=[f"Error while {stage}:", describe_error(e)])
        if holds:
            return InvariantOutcome(constraint, PASS)
        violators, notes = self._find_violators(ast, object_model, context_name, context_objects)
        return InvariantOutcome(constraint, VIOLATED, violators, notes)

    def _find_violators(self, ast, object_model, context_name, context_objects) -> Tuple[Dict[str, str], List[str]]:
        """(los objetos que violan el invariante, con la expresión que evaluó B-OCL; aclaraciones si no se los pudo identificar).

        Repite la evaluación objeto por objeto, porque el resultado de B-OCL es uno solo para toda la instancia."""
        violators, notes = {}, []
        for obj in context_objects:
            name = object_name(obj)
            try:
                holds, expression = self.bocl.evaluate_object(ast, object_model, context_name, obj)
            except Exception as e:
                notes.append(f"{name}: B-OCL could not evaluate it on its own ({describe_error(e)})")
                continue
            if not holds:
                violators[name] = expression
        if not violators:
            notes.append("No single object fails on its own: the invariant fails only when all objects are "
                         "evaluated together.")
        return violators, notes


def describe_error(exc: Exception) -> str:
    """Tipo y mensaje del error de B-OCL.

    Un SyntaxError lleva un mensaje fijo. Viene de la expresión Python que arma B-OCL, que puede incluir la
    hora en que se creó cada objeto: con el mensaje de Python, el resultado cambiaría según la hora."""
    if isinstance(exc, SyntaxError):
        message = "B-OCL generated an invalid Python expression"
    else:
        message = " ".join(str(exc).split())
    return f"{type(exc).__name__}: {message}"
