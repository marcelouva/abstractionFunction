"""Detecta las operaciones OCL que B-OCL no sabe evaluar.

B-OCL no avisa: cuando no conoce una operación, la ignora. A veces eso termina en un error de Python y a veces en un
resultado falso. Pero al parsear el invariante sí la reconoce, y queda en el AST: aquí se recorre ese AST y se
comparan sus nodos con los que bocl.evaluator.Evaluator traduce bien.

Las reglas salen de leer el evaluador y de probar cada operación con B-OCL 1.0.1. Si se actualiza B-OCL, hay que
revisarlas. Los textos están en inglés básico, porque se escriben en los archivos de resultados."""
import re
from typing import Iterator, List

# nombre de la operación en el AST -> nombre en OCL. Las que no figuran se llaman igual en los dos lados.
OCL_NAMES = {
    "IsEmpty": "isEmpty", "NotEmpty": "notEmpty", "Sum": "sum", "First": "first", "Last": "last", "ASSET": "asSet",
    "INCLUDES": "includes", "EXCLUDES": "excludes", "UNION": "union", "INTERSECTION": "intersection",
    "ISUNIQUE": "isUnique", "PREPEND": "prepend", "APPEND": "append", "SYMMETRICDIFFERENCE": "symmetricDifference",
    "SUBSEQUENCE": "subSequence", "SUBORDEREDSET": "subOrderedSet", "OCLISKINDOF": "oclIsKindOf",
    "OCLASTYPE": "oclAsType", "OCLISTYPEOF": "oclIsTypeOf", "ALLInstances": "allInstances",
}
LOGICAL_OPERATIONS = {"AND_BINARY", "OR_BINARY", "IMPLIES_BINARY", "unary_not"}
TEMPORAL_TYPES = {"date", "datetime", "time"}

HINTS = {
    "isEmpty()": "write '->size() = 0' instead of '->isEmpty()'",
    "notEmpty()": "write '->size() > 0' instead of '->notEmpty()'",
}


def unsupported_operations(ast, expression: str) -> List[str]:
    """Lo que B-OCL no evalúa bien en un invariante, sin repetir: ['closure()', 'excludes()'].

    ast: el que devuelve Bocl.parse. expression: el texto del invariante, para lo que el AST no conserva."""
    found = list(_find(ast))
    if _uses_self_in_iterator(expression):
        found.append("'self' inside an iterator")
    return list(dict.fromkeys(found))


# Los nodos se reconocen por el nombre de su clase, para no importar BESSER antes de saber dónde está.
def _kind(node) -> str:
    return type(node).__name__


def _find(node, in_iterator: bool = False) -> Iterator[str]:
    """Recorre el AST y devuelve lo que B-OCL no evalúa bien. in_iterator: el nodo está en el cuerpo de un iterador."""
    kind = _kind(node)
    if kind == "list":                                      # un contexto con varios invariantes
        for child in node:
            yield from _find(child, in_iterator)
    elif kind == "LoopExp":
        yield from _find_in_iterator(node, in_iterator)
    elif kind == "IfExp":
        for child in (node.ifCondition, node.thenExpression, node.elseCondition):
            yield from _find(child, in_iterator)
    elif kind == "OperationCallExpression":
        yield from _find_in_operation(node, in_iterator)
    elif kind == "PropertyCallExpression":                  # navegación: la operación puede estar antes, en first().id
        yield from _find(node.source, in_iterator)


def _find_in_iterator(node, in_iterator: bool, under_size: bool = False) -> Iterator[str]:
    """forAll, exists, select, reject, collect y closure."""
    if node.name in ("closure", "collect"):
        yield f"{node.name}()"
    elif node.name in ("select", "reject") and not under_size:
        yield f"{node.name}() without size()"
    if len(node.get_iterator) > 1:
        yield f"{node.name}() with more than one variable"
    if in_iterator:
        yield "an iterator inside another iterator"
    source = node.source
    if _kind(source) == "PropertyCallExpression":
        yield f"{node.name}() on a chained navigation (a.b)"
    elif not _is_all_instances(source):                     # allInstances() sólo funciona aquí
        yield from _find(source, in_iterator)
    for body in node.get_body:
        yield from _find(body, in_iterator=True)


def _find_in_operation(node, in_iterator: bool) -> Iterator[str]:
    """Operaciones lógicas, comparaciones, cuentas y llamadas."""
    source = getattr(node, "source", None)
    if node.name == "Operation":                            # comparaciones y cuentas
        for argument in node.arguments:
            yield from _find_in_operand(argument)
    elif node.name == "XOR_BINARY":
        yield "xor"
    elif node.name == "Size":
        yield from _find_in_size(source, in_iterator)
        return
    elif node.name == "OCLISTYPEOF":
        if _kind(source) != "Property" or _is_class(source.type):
            yield "oclIsTypeOf() on objects"
    elif node.name not in LOGICAL_OPERATIONS:
        yield f"{OCL_NAMES.get(node.name, node.name)}()"
    for child in (source, *node.arguments):
        yield from _find(child, in_iterator)


def _find_in_size(source, in_iterator: bool) -> Iterator[str]:
    """size() funciona con un rol del objeto (self.parents) y con el resultado de select o reject."""
    if _kind(source) == "LoopExp":
        yield from _find_in_iterator(source, in_iterator, under_size=True)
    elif _kind(source) == "PropertyCallExpression":
        yield "size() on a chained navigation (a.b)"
    elif _kind(source) == "Property" and not _is_class(source.type):
        yield "size() on an attribute"
    elif _is_all_instances(source):
        yield "allInstances()->size()"
    else:
        yield from _find(source, in_iterator)


def _find_in_operand(operand) -> Iterator[str]:
    """Un lado de una comparación o de una cuenta: B-OCL sólo maneja números, textos y booleanos."""
    kind = _kind(operand)
    if operand is None:                                     # así deja el parser a null
        yield "null"
    elif kind == "VariableExp":
        yield f"'{operand.name}' as a value"
    elif kind == "EnumLiteralExpression":
        yield "enumeration literals"
    elif kind in ("Property", "PropertyCallExpression"):
        operand_type = operand.type if kind == "Property" else operand.property.type
        if _is_class(operand_type):
            yield "comparison of objects"
        elif operand_type.name in TEMPORAL_TYPES:
            yield "comparison of dates"


def _is_all_instances(node) -> bool:
    return _kind(node) == "OperationCallExpression" and node.name == "ALLInstances"


def _is_class(node_type) -> bool:
    """True si el tipo es una clase del modelo, y no un tipo primitivo o una enumeración."""
    return hasattr(node_type, "all_attributes")


def _uses_self_in_iterator(expression: str) -> bool:
    """True si el cuerpo de un iterador nombra a self, como en self.children->forAll(c | c.age < self.age).

    B-OCL lee self.age en el objeto que recorre y no en self. En el AST los dos quedan iguales, así que se busca en el
    texto: self después de una barra y dentro del mismo paréntesis."""
    without_strings = re.sub(r"'[^']*'", "''", expression)
    after_bar = []                                          # por cada paréntesis abierto: si ya pasó la barra
    for token in re.findall(r"[()|]|\bself\b", without_strings):
        if token == "(":
            after_bar.append(False)
        elif token == ")":
            if after_bar:
                after_bar.pop()
        elif token == "|":
            if after_bar:
                after_bar[-1] = True
        elif any(after_bar):
            return True
    return False
