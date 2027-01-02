"""Adaptador de B-OCL, el evaluador de OCL de BESSER. BESSER se importa recién al crear un Bocl.

Cómo evalúa B-OCL (bocl.OCLWrapper + bocl.evaluator.Evaluator):
  1. el invariante se parsea con la gramática ANTLR de BESSER (BOCLLexer/BOCLParser) y BOCLVisitorImpl
     construye un AST con los elementos del modelo de dominio (Property, OperationCallExpression, ...);
  2. Evaluator recorre el AST para CADA objeto de la clase de contexto y arma una expresión Python
     reemplazando self.atributo por su valor en ese objeto; une las de todos los objetos con 'and';
  3. evalúa esa expresión con eval(): True = se cumple, False = se viola, excepción = no evaluable.

El adaptador no corrige a B-OCL: los resultados son los que da B-OCL, también donde se equivoca."""
from typing import List, Tuple

from deserializer.besser_path import make_besser_importable
from deserializer.errors import SerDumpError


class Bocl:
    """Operaciones de BESSER/B-OCL que usa InstanceChecker, con nombre y tipos claros."""

    def __init__(self):
        """Importa BESSER y B-OCL y guarda las clases que usan los demás métodos.

        Se crea antes de evaluar la primera instancia, así que si falta una dependencia se informa al empezar."""
        make_besser_importable()
        try:
            from antlr4 import CommonTokenStream, InputStream
            from besser.BUML.notations.ocl.BOCLLexer import BOCLLexer
            from besser.BUML.notations.ocl.BOCLParser import BOCLParser
            from besser.BUML.notations.ocl.error_handling import BOCLErrorListener, BOCLSyntaxError
            from besser.BUML.notations.ocl.visitor import BOCLVisitorImpl
            from bocl.evaluator import Evaluator
        except ModuleNotFoundError as e:
            raise SerDumpError(f"falta el módulo '{e.name}'. Use el python del entorno virtual "
                               f"de BESSER (p.ej. ../venv/bin/python -m checker ...) o instale sus dependencias "
                               f"(pip install -r <BESSER>/requirements.txt)")
        self._CommonTokenStream, self._InputStream = CommonTokenStream, InputStream
        self._BOCLLexer, self._BOCLParser, self._BOCLVisitorImpl = BOCLLexer, BOCLParser, BOCLVisitorImpl
        self._BOCLErrorListener, self._BOCLSyntaxError = BOCLErrorListener, BOCLSyntaxError
        self._Evaluator = Evaluator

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

    def context_objects(self, om, context_name) -> List[object]:
        """Los objetos en los que B-OCL evalúa un invariante: los de la clase exacta, sin los de sus subclases."""
        return self._Evaluator().get_valid_objects(context_name, om)

    def evaluate(self, ast, om, context_name) -> bool:
        """Resultado del invariante en el modelo de objetos (todos los objetos de contexto juntos).

        Pasos 2 y 3 de la evaluación. Si da False, evaluate_object permite saber qué objetos son la causa."""
        return bool(self._Evaluator().evaluate(ast, om, context_name))

    def evaluate_object(self, ast, om, context_name, obj) -> Tuple[bool, str]:
        """(resultado, expresión Python) para UN objeto de contexto: el mismo cálculo que evaluate, sin la
        conjunción sobre todos los objetos. Sirve para saber qué objeto viola el invariante.

        La expresión se muestra en el informe: permite reconocer un resultado falso de B-OCL."""
        ev = self._Evaluator()
        ev.om, ev.context_name = om, context_name
        expression = [""]
        ev.update_logical_exp(ast, expression, obj)
        ev._preprocess(expression)
        return bool(eval(expression[0])), expression[0].strip()


def object_name(obj) -> str:
    """Nombre del objeto B-UML (Booking_1, Person_1, ...), el mismo que tiene en instances_objects.txt.

    Object.name devuelve el atributo 'name' si la clase tiene uno (p.ej. Person, Author): el nombre del objeto
    está en name_."""
    return getattr(obj, "name_", None) or obj.name


def object_order(obj) -> tuple:
    """Clave para ordenar objetos: por clase y después por número (Man_2 antes que Man_10).

    ObjectModel.objects es un set: sin ordenarlo, los archivos cambiarían de una ejecución a otra."""
    class_name, _, number = object_name(obj).rpartition("_")
    return class_name, int(number) if number.isdigit() else 0, object_name(obj)
