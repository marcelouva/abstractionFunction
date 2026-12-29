"""Adaptador de B-OCL, el evaluador de OCL de BESSER. Lo importa sólo al crear un Bocl (con --conformance).

Cómo evalúa B-OCL (bocl.OCLWrapper + bocl.evaluator.Evaluator):
  1. el invariante se parsea con la gramática ANTLR de BESSER (BOCLLexer/BOCLParser) y BOCLVisitorImpl
     construye un AST con los elementos del modelo de dominio (Property, OperationCallExpression, ...);
  2. Evaluator recorre el AST para CADA objeto de la clase de contexto y arma una expresión Python
     reemplazando self.atributo por su valor en ese objeto; une las de todos los objetos con 'and';
  3. evalúa esa expresión con eval(): True = se cumple, False = se viola, excepción = no evaluable."""
import os
from typing import Tuple

from .besser_path import make_besser_importable
from .errors import SerDumpError


class Bocl:
    """Operaciones de BESSER/B-OCL que usa la conformidad, con nombre y tipos claros."""

    def __init__(self):
        """Importa BESSER y B-OCL y guarda las clases que usan los demás métodos.

        Se ejecuta al crear ConformanceWriter, así que si falta una dependencia se informa antes de leer los .ser."""
        make_besser_importable()
        try:
            import besser
            from antlr4 import CommonTokenStream, InputStream
            from besser.BUML.notations.ocl.BOCLLexer import BOCLLexer
            from besser.BUML.notations.ocl.BOCLParser import BOCLParser
            from besser.BUML.notations.ocl.error_handling import BOCLErrorListener, BOCLSyntaxError
            from besser.BUML.notations.ocl.visitor import BOCLVisitorImpl
            from bocl.evaluator import Evaluator
        except ModuleNotFoundError as e:
            raise SerDumpError(f"--conformance: falta el módulo '{e.name}'. Use el python del entorno virtual "
                               f"de BESSER (p.ej. ../venv/bin/python -m deserializer ...) o instale sus dependencias "
                               f"(pip install -r <BESSER>/requirements.txt)")
        self._CommonTokenStream, self._InputStream = CommonTokenStream, InputStream
        self._BOCLLexer, self._BOCLParser, self._BOCLVisitorImpl = BOCLLexer, BOCLParser, BOCLVisitorImpl
        self._BOCLErrorListener, self._BOCLSyntaxError = BOCLErrorListener, BOCLSyntaxError
        self._Evaluator = _kind_of_evaluator(Evaluator)
        self.besser_folder = os.path.dirname(os.path.dirname(os.path.abspath(besser.__file__)))

    # ------------------------------------------------------------------------- invariantes
    def parse(self, constraint, domain, om) -> Tuple[object, str]:
        """(AST del invariante, nombre de la clase de contexto), como bocl.OCLWrapper.evaluate.

        Paso 1 de la evaluación; el AST se pasa después a evaluate y evaluate_object. constraint: la restricción
        de B-UML; domain: el modelo de clases; om: el modelo de objetos de la instancia. Si la expresión no
        respeta la gramática, lanza el BOCLSyntaxError de BESSER."""
        listener = self._BOCLErrorListener()
        lexer = self._BOCLLexer(self._InputStream(constraint.expression))
        lexer.removeErrorListeners()
        lexer.addErrorListener(listener)
        parser = self._BOCLParser(self._CommonTokenStream(lexer))
        parser.removeErrorListeners()
        parser.addErrorListener(listener)
        tree = parser.oclFile()
        if listener.has_errors():
            raise self._BOCLSyntaxError(listener.errors)
        visitor = self._BOCLVisitorImpl(domain, om, constraint.context)
        return visitor.visit(tree), visitor.context_name

    def evaluate(self, ast, om, context_name) -> bool:
        """Resultado del invariante en el modelo de objetos (todos los objetos de contexto juntos).

        Pasos 2 y 3 de la evaluación. Si da False, evaluate_object permite saber qué objetos son la causa."""
        return bool(self._Evaluator().evaluate(ast, om, context_name))

    def evaluate_object(self, ast, om, context_name, obj) -> Tuple[bool, str]:
        """(resultado, expresión Python) para UN objeto de contexto: el mismo cálculo que evaluate, sin la
        conjunción sobre todos los objetos. Sirve para saber qué objeto viola el invariante.

        La usa ConformanceChecker.violation_detail; la expresión se muestra en el informe."""
        ev = self._Evaluator()
        ev.om, ev.context_name = om, context_name
        expression = [""]
        ev.update_logical_exp(ast, expression, obj)
        ev._preprocess(expression)
        return bool(eval(expression[0])), expression[0].strip()

    def is_syntax_error(self, exc: Exception) -> bool:
        """True si exc es el error de sintaxis OCL que lanza parse, para reconocerlo sin importar BESSER."""
        return isinstance(exc, self._BOCLSyntaxError)


def object_name(obj) -> str:
    """Nombre del objeto B-UML (Booking_1, Person_1, ...), que es su oid en el ObjectGraph: permite volver del
    objeto que evaluó B-OCL al que se leyó del .ser.

    Object.name devuelve el atributo 'name' si la clase tiene uno (p.ej. Person, Author): el nombre del objeto
    está en name_."""
    return getattr(obj, "name_", None) or obj.name


def is_kind_of(classifier, class_name: str) -> bool:
    """El objeto de esta clase es instancia de class_name (ella misma o una superclase), como en OCL.

    Elige los objetos de contexto de un invariante, tanto en ConformanceChecker como en KindOfEvaluator."""
    if classifier.name == class_name:
        return True
    parents = getattr(classifier, "all_parents", None)          # los tipos primitivos no tienen herencia
    return parents is not None and any(p.name == class_name for p in parents())


def _kind_of_evaluator(Evaluator):
    """Evaluator de B-OCL con dos correcciones: la herencia y las asociaciones reflexivas.

    Devuelve una subclase, que Bocl usa en lugar de la original. Se define dentro de una función porque su
    clase base sólo existe después de importar B-OCL.

    Herencia: elige los objetos por 'es de la clase o de una subclase'.
    B-OCL compara el nombre exacto de la clase al elegir los objetos de contexto, en allInstances() y
    en los iteradores (closure, forAll, ...). Con herencia (Person <- Man <- Adam) un invariante de
    Person no veía a ningún Man ni Woman.

    Asociaciones reflexivas: al navegar un rol, B-OCL devuelve el objeto de ese extremo en todos los links
    del objeto, aunque sea él mismo. Si Adam tiene de progenitora a Eve, Eve.parents daba [Eve] y no []."""
    from bocl.evaluator import LoopExp

    class KindOfEvaluator(Evaluator):
        """Evaluator con las correcciones descritas en _kind_of_evaluator."""

        def get_valid_objects(self, context_name, objs):
            """Los objetos de la clase context_name o de una subclase (B-OCL sólo toma los de la clase exacta)."""
            return [o for o in objs.instances if is_kind_of(o.classifier, context_name)]

        def check_in_link_ends(self, obj, source):
            """Objetos enlazados a obj por el rol source: obj tiene que estar en el otro extremo del link."""
            return [end.object for link in obj.links for end in link.connections
                    if end.association_end.name == source.name
                    and any(other is not end and other.object is obj for other in link.connections)]

        def update_logical_exp(self, tree, logical_exp, obj):
            """Traduce un nodo del AST a Python y lo agrega a logical_exp, para el objeto obj.

            Sólo cambia el caso de un iterador (forAll, exists, ...) cuando obj es de una subclase de la clase de
            contexto: lo trata como a un objeto de esa clase. El resto lo resuelve B-OCL."""
            if isinstance(tree, LoopExp) and obj is not None and hasattr(obj, "classifier") \
                    and obj.classifier.name != self.context_name and is_kind_of(obj.classifier, self.context_name):
                self._handle_loop(tree, obj, logical_exp, tree.source)
                return
            super().update_logical_exp(tree, logical_exp, obj)

    return KindOfEvaluator
