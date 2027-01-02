#!/usr/bin/env python3
"""Evalúa con B-OCL los invariantes OCL en cada instancia que escribió deserializer.

Uso:
    PYTHONPATH=src/python python3 -m checker [CARPETA]

    CARPETA      la carpeta objectModels que escribió deserializer: model.py, con las clases y los invariantes, y
                 un instance_<i>_<nombre del .ser>.py por instancia (por defecto, output/objectModels)

Salida, en la carpeta results/ que está junto a objectModels/:
    results/conformance_report.txt      el resumen y, por cada invariante con problemas, la instancia más chica que
                                        sirve de ejemplo

Cada ejecución reemplaza el informe anterior. Al terminar muestra en pantalla el resumen: cuántas instancias dieron cada
resultado, por invariante.

Resultados posibles de un invariante:
    PASS           se cumple
    VIOLATED       no se cumple; se indica qué objetos lo violan
    NOT EVALUATED  no se sabe: B-OCL no pudo evaluarlo, o a la instancia le faltan valores (# OMITTED) porque falló un
                   getter o B-UML no los puede representar. No cuenta como violación
    NO OBJECTS     la instancia no tiene objetos de esa clase exacta, así que B-OCL no tiene nada que evaluar. No
                   cuenta los de las subclases: un invariante de Person no se evalúa en un objeto Man

B-OCL no avisa cuando no soporta una operación: la ignora, y el resultado puede ser falso. El checker las detecta y lo
advierte al pie de la tabla.

Ejemplo:
    PYTHONPATH=src/python python3 -m checker examples/genealogyId/output/objectModels

Ejecuta los .py de la carpeta: usarlo sólo con archivos generados por deserializer. Necesita BESSER, B-OCL y anytree. Los
errores se informan como 'error: ...' y terminan con código 1. Que haya invariantes violados no es un error.
"""
import sys

from checker.cli import main

if __name__ == "__main__":
    sys.exit(main())
