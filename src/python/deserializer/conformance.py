"""--conformance: evalúa con B-OCL los invariantes OCL del modelo B-UML (.py) sobre cada instancia, identifica
qué objetos los violan y escribe un informe (en inglés básico).

    ConformanceWriter     la salida: evalúa cada instancia al recibirla y escribe el informe al cerrar
    ConformanceChecker    calcula: acumula los resultados en un ConformanceResult
    ConformanceReport     da formato al resultado"""
import re
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional, Tuple

from .abstraction import Abstraction
from .bocl import Bocl, is_kind_of, object_name
from .buml_model import build_object_model
from .graph import ObjectGraph, OpaqueValue, ReadError
from .text_output import TextFormatter
from .writer import ObjectGraphWriter

# resultado de un invariante en una instancia
PASS, VIOLATED, NOT_EVALUATED, NO_OBJECTS = "PASS", "VIOLATED", "NOT EVALUATED", "NO OBJECTS"
RESULTS = (PASS, VIOLATED, NOT_EVALUATED, NO_OBJECTS)

# operaciones OCL (x->op(...) o x.op(...)) que bocl.evaluator.Evaluator sabe traducir; cualquier otra
# (isEmpty, notEmpty, sum, matches, first, ...) cae en una rama genérica que no emite nada útil: la expresión
# Python queda incompleta (SyntaxError) o, como en matches(), se reduce a un string que siempre vale True.
BOCL_SUPPORTED_CALLS = {"size", "includes", "excludes", "forAll", "exists", "select", "reject", "collect",
                        "allInstances", "oclIsTypeOf", "today", "addDays"}
BOCL_CALL_HINTS = {
    "isEmpty": "write '->size() = 0' instead of '->isEmpty()'",
    "notEmpty": "write '->size() > 0' instead of '->notEmpty()'",
    "matches": "B-OCL ignores matches(): it always takes it as true",
}


# ===================================================================================== resultados
@dataclass
class ViolationGroup:
    """Instancias en las que un invariante lo violan los mismos objetos."""
    instances: List[int]                    # en orden
    linked: List[str]                       # objetos enlazados a los culpables, en la primera instancia


@dataclass
class InvariantResult:
    """Resultados de un invariante en todas las instancias: en cuáles dio cada resultado, por qué no se pudo
    evaluar y qué objetos lo violan."""

    constraint: Any                         # restricción de B-UML (name, expression, context)
    instances: Dict[str, List[int]] = field(default_factory=lambda: {r: [] for r in RESULTS})
    errors: Dict[Tuple[str, ...], List[int]] = field(default_factory=dict)       # error (líneas) -> instancias
    violations: Dict[Tuple[str, ...], ViolationGroup] = field(default_factory=dict)  # culpables -> grupo

    @property
    def name(self) -> str:
        """Nombre del invariante en el modelo; identifica su renglón en el resumen."""
        return self.constraint.name


@dataclass
class ConformanceResult:
    """Todo lo que calcula ConformanceChecker y muestra ConformanceReport."""

    domain_name: str
    invariants: List[InvariantResult]       # por nombre
    total: int = 0                          # instancias evaluadas
    # PASS / VIOLATED / NOT EVALUATED -> instancias (todos los invariantes)
    instances: Dict[str, int] = field(default_factory=lambda: {PASS: 0, VIOLATED: 0, NOT_EVALUATED: 0})


# ========================================================================================= cálculo
class ConformanceChecker:
    """Evalúa los invariantes y, cuando uno se viola, repite la evaluación objeto por objeto para saber
    QUÉ objetos lo violan; los escribe con la notación del .txt (TextFormatter)."""

    def __init__(self, bocl: Bocl, domain, abstraction: Abstraction):
        """Toma del modelo las restricciones que son invariantes ('inv'), ordenadas por nombre, y prepara un
        resultado vacío para cada una."""
        self.bocl = bocl
        self.abstraction = abstraction
        self.formatter = TextFormatter(abstraction)
        self.domain = domain
        constraints = sorted((c for c in self.domain.constraints if re.search(r"\binv\b", c.expression)),
                             key=lambda c: c.name or "")
        self.result = ConformanceResult(self.domain.name, [InvariantResult(c) for c in constraints])

    def check(self, graph: ObjectGraph):
        """Evalúa todos los invariantes en una instancia y los anota en self.result.

        ConformanceWriter la llama con cada grafo leído. Convierte la instancia a B-UML una sola vez, y la
        clasifica según el peor resultado: VIOLATED, después NOT EVALUATED y, si no, PASS."""
        result = self.result
        result.total += 1
        try:
            om = self._object_model(graph)
        except Exception as e:
            # B-UML no puede representar la instancia (p.ej. una fecha de año <= 0, que Java admite y
            # el tipo date de Python no): ningún invariante se puede evaluar en ella.
            reason = error_lines("converting the instance to a B-UML object model (BESSER)", e)
            for r in result.invariants:
                r.instances[NOT_EVALUATED].append(graph.index)
                r.errors.setdefault(reason, []).append(graph.index)
            result.instances[NOT_EVALUATED] += 1
            return
        outcomes = [self._check_one(r, graph, om) for r in result.invariants]
        if VIOLATED in outcomes:
            result.instances[VIOLATED] += 1
        elif NOT_EVALUATED in outcomes:
            result.instances[NOT_EVALUATED] += 1
        else:
            result.instances[PASS] += 1

    def _object_model(self, graph: ObjectGraph):
        """El modelo de objetos de B-UML de la instancia, sobre el que check evalúa los invariantes.

        Lanza ValueError si hay un valor que B-UML no puede representar: check marca entonces la instancia como
        NOT EVALUATED."""
        om, omitted = build_object_model(graph, self.abstraction, self.domain, f"instance_{graph.index}")
        for item in omitted:
            if isinstance(item.value, OpaqueValue):     # sin ese valor, el resultado podría ser falso
                raise ValueError(f"a value of type {item.value.java_class} cannot be represented in B-UML")
        return om

    def _check_one(self, r: InvariantResult, graph: ObjectGraph, om) -> str:
        """Evalúa un invariante en una instancia, lo anota en r y devuelve el resultado.

        Los pasos son: buscar objetos de la clase de contexto, parsear, evaluar y, si se viola, averiguar qué
        objetos son la causa. Un error de B-OCL no corta el proceso: se anota como NOT EVALUATED."""
        c = r.constraint
        context_objects = self._context_objects(om, c.context.name, graph)
        if not context_objects:
            r.instances[NO_OBJECTS].append(graph.index)
            return NO_OBJECTS
        stage = "parsing the constraint (B-OCL)"
        try:
            ast, context_name = self.bocl.parse(c, self.domain, om)
            stage = "evaluating the constraint (B-OCL)"
            ok = self.bocl.evaluate(ast, om, context_name)
        except Exception as e:
            r.instances[NOT_EVALUATED].append(graph.index)
            r.errors.setdefault(error_lines(stage, e), []).append(graph.index)
            return NOT_EVALUATED
        if ok:
            r.instances[PASS].append(graph.index)
            return PASS
        r.instances[VIOLATED].append(graph.index)
        culprits, linked = self.violation_detail(graph, ast, om, context_name, context_objects)
        r.violations.setdefault(culprits, ViolationGroup([], linked)).instances.append(graph.index)
        return VIOLATED

    @staticmethod
    def _context_objects(om, class_name: str, graph: ObjectGraph) -> list:
        """Objetos de la clase de contexto, en el orden del grafo (om.objects es un set: su orden depende
        de la memoria y cambiaría el informe de una corrida a otra).

        Si no hay ninguno, _check_one da NO OBJECTS sin llamar a B-OCL."""
        order = {oid: i for i, oid in enumerate(graph.objects)}
        return sorted((o for o in om.objects if is_kind_of(o.classifier, class_name)),
                      key=lambda o: order.get(object_name(o), len(order)))

    def violation_detail(self, graph: ObjectGraph, ast, om, context_name, context_objects):
        """Para un invariante violado en una instancia: (líneas con los objetos que lo violan, cada uno con la
        expresión que evaluó B-OCL y su tupla, como clave de agrupación; tuplas de los objetos enlazados a ellos).

        Repite la evaluación objeto por objeto, porque el resultado de B-OCL es uno solo para toda la instancia.
        _check_one agrupa con la clave las instancias en las que fallan los mismos objetos."""
        lines, culprits = [], []
        for obj in context_objects:
            name = object_name(obj)
            try:
                ok, expression = self.bocl.evaluate_object(ast, om, context_name, obj)
            except Exception as e:
                lines.append(f"{name}: B-OCL could not evaluate it on its own ({type(e).__name__}: {e})")
                continue
            if not ok:
                culprits.append(name)
                lines.append(f"{name}   (B-OCL evaluated: {expression})")
                if name in graph.objects:
                    lines.append(f"    {self.formatter.format_object(graph.objects[name])}")
        if not culprits:
            lines.append("No single object fails on its own: the invariant fails only when all objects are "
                         "evaluated together.")
        linked = [self.formatter.format_object(graph.objects[name]) for name in linked_objects(graph, culprits)]
        return tuple(lines), linked


def linked_objects(graph: ObjectGraph, names: List[str]) -> List[str]:
    """Objetos enlazados (en cualquier dirección) a los objetos `names`, en el orden del grafo.

    violation_detail los agrega al informe como contexto de los objetos que violan el invariante."""
    wanted = set(names)
    linked = set()
    for oid, obj in graph.objects.items():
        for targets in obj.links.values():
            if isinstance(targets, ReadError):
                continue
            if oid in wanted:
                linked.update(targets)
            elif wanted.intersection(targets):
                linked.add(oid)
    return [oid for oid in graph.objects if oid in linked and oid not in wanted]


def error_lines(stage: str, exc: Exception) -> Tuple[str, ...]:
    """El error que lanzó BESSER/B-OCL: en qué paso ocurrió, tipo y mensaje.
    Es la clave que agrupa instancias: no lleva datos de los objetos para que el mismo error no se parta.

    Un SyntaxError lleva un mensaje fijo. Viene de la expresión Python que arma B-OCL, que puede incluir la
    hora en que se creó cada objeto: con el mensaje de Python, el informe cambiaría según la hora."""
    if isinstance(exc, SyntaxError):
        message = "B-OCL generated an invalid Python expression"
    else:
        message = " ".join(str(exc).split())
    return f"Error while {stage}:", f"{type(exc).__name__}: {message}"


def unsupported_calls(expression: str) -> List[str]:
    """Operaciones OCL de la expresión que B-OCL no soporta, en orden de aparición.

    El informe las usa para advertir que un PASS de ese invariante puede ser falso."""
    found = []
    for name in re.findall(r"(?:->|\.)\s*([A-Za-z_]\w*)\s*\(", expression):
        if name not in BOCL_SUPPORTED_CALLS and name not in found:
            found.append(name)
    return found


def unsupported_note(calls: List[str]) -> List[str]:
    """Líneas del informe que explican las operaciones no soportadas y cómo evitarlas.

    calls es lo que devuelve unsupported_calls; sin operaciones, no hay líneas."""
    if not calls:
        return []
    lines = ["It uses OCL operations that B-OCL does not support: " + ", ".join(f"{c}()" for c in calls) + "."]
    lines += [f"Tip: {BOCL_CALL_HINTS[c]}." for c in calls if c in BOCL_CALL_HINTS]
    return lines


# ========================================================================================= informe
class ConformanceReport:
    """El informe de un ConformanceResult: resumen (tabla por invariante) y detalle por invariante (por qué
    no se pudo evaluar y qué objetos lo violan, con las instancias de los mismos objetos juntas).
    max_groups limita los grupos de violaciones que se muestran por invariante (0 = todos)."""

    def __init__(self, result: ConformanceResult, model_path: str = "", max_groups: int = 10):
        """result: lo que calculó ConformanceChecker. model_path: el .py del modelo, para el encabezado."""
        self.result = result
        self.model_path = model_path
        self.max_groups = max_groups

    def write(self, path: str):
        """Escribe el informe en path. Lo llama ConformanceWriter.close() cuando ya se evaluaron las instancias."""
        with open(path, "w", encoding="utf-8") as f:
            f.write("\n".join(self.lines()) + "\n")

    def lines(self) -> List[str]:
        """El informe completo, línea por línea: encabezado, significado de los resultados, resumen y detalle."""
        res = self.result
        lines = ["OCL CONFORMANCE REPORT (B-OCL)",
                 "",
                 f"Model:        {self.model_path}",
                 f"Domain model: {res.domain_name}",
                 f"Checked:      {res.total} instances",
                 f"Invariants:   {len(res.invariants)}",
                 "",
                 "What the results mean:",
                 "  PASS           the invariant is true in the instance.",
                 "  VIOLATED       the invariant is false in the instance.",
                 "  NOT EVALUATED  B-OCL could not evaluate the invariant, so the result is unknown.",
                 "                 It is not counted as a violation.",
                 "  NO OBJECTS     the instance has no object of the context class,",
                 "                 so the invariant is true.",
                 "",
                 "=== SUMMARY ===",
                 ""] + self.summary_lines()
        lines += ["", "=== DETAILS BY INVARIANT ==="]
        for n, r in enumerate(res.invariants, 1):
            lines += [""] + self.invariant_detail(n, r)
        return lines

    def summary_lines(self) -> List[str]:
        """Tabla con un renglón por invariante y el resultado de las instancias con todos juntos.

        Se usa dos veces: en el informe y en el resumen que la CLI muestra por stderr. Marca con * los invariantes
        cuyos PASS pueden ser falsos."""
        res = self.result
        width = max([len("Invariant")] + [len(r.name) + 2 for r in res.invariants])
        lines = ["Invariant".ljust(width) + "".join(f"  {r}" for r in RESULTS),
                 "-" * width + "".join("  " + "-" * len(r) for r in RESULTS)]
        warned = False
        for r in res.invariants:
            mark = " *" if r.instances[PASS] and unsupported_calls(r.constraint.expression) else ""
            warned = warned or bool(mark)
            lines.append((r.name + mark).ljust(width)
                         + "".join(f"  {len(r.instances[x]):>{len(x)}}" for x in RESULTS))
        if warned:
            lines += ["", "* B-OCL does not support some operations of this invariant: its PASS results",
                      "  may be wrong (see the details)."]
        total = res.total
        lines += ["",
                  "Instances (all invariants together):",
                  f"  {res.instances[PASS]} of {total} pass every invariant.",
                  f"  {res.instances[VIOLATED]} of {total} violate at least one invariant.",
                  f"  {res.instances[NOT_EVALUATED]} of {total} have no violation, but some invariant could not be "
                  f"evaluated."]
        return lines

    def invariant_detail(self, n: int, r: InvariantResult) -> List[str]:
        """Bloque de un invariante: resultados, por qué no se pudo evaluar y qué objetos lo violan.

        n: número del invariante en el informe. Muestra a lo sumo max_groups grupos de violaciones."""
        c, total = r.constraint, self.result.total
        lines = [f"[{n}] {c.name}", f"    {' '.join(c.expression.split())}"]
        present = [x for x in RESULTS if r.instances[x]]
        if len(present) == 1:
            lines.append(f"    Result: {present[0]} in all {total} instances.")
        else:
            lines.append("    Result:")
            lines += [f"      {x:<13} {len(r.instances[x]):>5} instances: {compact_ranges(r.instances[x])}"
                      for x in present]

        calls = unsupported_calls(c.expression)
        if r.instances[PASS] and calls:
            lines += ["", "    Warning: B-OCL may report PASS even if the invariant is false."]
            lines += [f"    {line}" for line in unsupported_note(calls)]

        for explanation, idx in r.errors.items():
            where = "all instances" if len(idx) == total else f"instances {compact_ranges(idx)}"
            lines += ["", f"    Why it could not be evaluated ({where}):"]
            lines += [f"      {line}" for line in explanation]

        if r.violations:
            groups = sorted(r.violations.items(), key=lambda kv: kv[1].instances[0])   # por primera instancia
            lines += ["", "    Objects that violate it (instances with the same objects are shown together):"]
            shown = groups if self.max_groups <= 0 else groups[:self.max_groups]
            for culprits, group in shown:
                idx = group.instances
                title = f"Instance {idx[0]}" if len(idx) == 1 else \
                    f"Instances {compact_ranges(idx)} ({len(idx)} instances)"
                lines += ["", f"      {title}:"]
                lines += [f"        {line}" for line in culprits]
                if group.linked:
                    lines.append(f"        Linked objects (instance {idx[0]}):")
                    lines += [f"            {line}" for line in group.linked]
            if len(shown) < len(groups):
                rest = groups[len(shown):]
                lines += ["", f"      ... and {len(rest)} more groups "
                              f"({sum(len(g.instances) for _, g in rest)} instances). "
                              f"Use --conformance-groups 0 to see all of them."]
        return lines


def compact_ranges(numbers: List[int]) -> str:
    """[1, 2, 3, 7, 9, 10] -> '1-3, 7, 9-10'. Abrevia las listas de instancias en el informe."""
    parts, numbers = [], sorted(numbers)
    i = 0
    while i < len(numbers):
        j = i
        while j + 1 < len(numbers) and numbers[j + 1] == numbers[j] + 1:
            j += 1
        parts.append(str(numbers[i]) if i == j else f"{numbers[i]}-{numbers[j]}")
        i = j + 1
    return ", ".join(parts)


# ========================================================================================== salida
class ConformanceWriter(ObjectGraphWriter):
    """Evalúa cada instancia y escribe el informe en close(): si la lectura se corta, con lo evaluado."""

    def __init__(self, path: str, domain, model_path: str, max_groups: int = 10):
        """path: el informe a escribir. domain y model_path: el modelo B-UML ya cargado y su archivo.
        max_groups: grupos de violaciones que se muestran por invariante (0 = todos)."""
        self.path = path
        self.domain = domain
        self.model_path = model_path
        self.max_groups = max_groups
        self.bocl = Bocl()                      # importa BESSER: si falta, falla antes de leer los .ser
        self.checker: Optional[ConformanceChecker] = None
        self.report: Optional[ConformanceReport] = None

    def open(self, abstraction: Abstraction, source: str = ""):
        """Crea el ConformanceChecker, que necesita la función de abstracción para convertir los grafos."""
        self.checker = ConformanceChecker(self.bocl, self.domain, abstraction)

    def write(self, graph: ObjectGraph):
        """Evalúa los invariantes en la instancia. Los resultados se acumulan hasta close()."""
        self.checker.check(graph)

    def close(self):
        """Escribe el informe con todo lo evaluado. Si no se evaluó ninguna instancia, no lo crea."""
        if self.checker is None or self.checker.result.total == 0:
            return
        self.report = ConformanceReport(self.checker.result, self.model_path, self.max_groups)
        self.report.write(self.path)

    def summary(self) -> List[str]:
        """Qué BESSER se usó, dónde quedó el informe y su tabla de resultados."""
        if self.report is None:
            return ["conformidad: no hay instancias para evaluar"]
        return [f"BESSER: {self.bocl.besser_folder}", f"conformidad -> {self.path}",
                *(f"  {line}" for line in self.report.summary_lines())]
