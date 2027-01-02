"""Línea de comandos de python -m checker (la ayuda completa está en el docstring de checker/__main__.py)."""
import argparse
import os
import sys
from typing import List, Optional

from deserializer.errors import SerDumpError

from .bocl import Bocl
from .conformance import InstanceChecker
from .model_loader import ModelLoader
from .report import Report

DESCRIPTION = "Evalúa con B-OCL los invariantes OCL en cada instancia que escribió deserializer."
DEFAULT_MODELS = os.path.join("output", "objectModels")
RESULTS_FOLDER = "results"


def main(argv: Optional[List[str]] = None) -> int:
    """Punto de entrada del proceso. Es el único lugar que captura SerDumpError: lo muestra como 'error: ...' por
    stderr y devuelve 1; si todo sale bien devuelve 0, haya o no invariantes violados."""
    parser = argparse.ArgumentParser(description=DESCRIPTION)
    parser.add_argument("models", metavar="CARPETA", nargs="?", default=DEFAULT_MODELS,
                        help=f"la carpeta objectModels que escribió deserializer (por defecto {DEFAULT_MODELS}); el "
                             f"informe va a {RESULTS_FOLDER}/, junto a ella")
    try:
        run(parser.parse_args(argv).models)
        return 0
    except SerDumpError as e:
        print(f"error: {e}", file=sys.stderr)
        return 1


def run(models_folder: str):
    """Evalúa las instancias de a una, escribe el informe y muestra el resumen.

    El informe se escribe al final: si algo falla antes, el de la ejecución anterior no se pierde."""
    loader = ModelLoader(models_folder)
    checker = InstanceChecker(Bocl(), loader.domain)
    report = Report(models_folder, checker.invariants, checker.unsupported)
    print(f"evaluando {len(loader.files)} instancias de {models_folder} ...", file=sys.stderr)
    for file in loader.files:
        instance = loader.load(file)
        report.add(instance, checker.check(instance))
    path = report.write(os.path.join(os.path.dirname(os.path.normpath(models_folder)), RESULTS_FOLDER))
    print("\n".join(report.summary.lines()))
    print(f"informe -> {path}", file=sys.stderr)
