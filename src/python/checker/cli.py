"""Línea de comandos de python -m checker (la ayuda completa está en el docstring de checker/__main__.py)."""
import argparse
import os
import sys
from typing import List, Optional

from deserializer.errors import SerDumpError

from .bocl import Bocl
from .conformance import InstanceChecker
from .model_loader import ModelLoader
from .result_writer import ResultWriter
from .summary import Summary

DESCRIPTION = "Evalúa con B-OCL los invariantes OCL en cada instancia que escribió deserializer."
DEFAULT_MODELS = os.path.join("output", "objectModels")
RESULTS_FOLDER = "results"


def main(argv: Optional[List[str]] = None) -> int:
    """Punto de entrada del proceso. Es el único lugar que captura SerDumpError: lo muestra como 'error: ...' por
    stderr y devuelve 1; si todo sale bien devuelve 0, haya o no invariantes violados."""
    parser = argparse.ArgumentParser(description=DESCRIPTION)
    parser.add_argument("models", metavar="CARPETA", nargs="?", default=DEFAULT_MODELS,
                        help=f"la carpeta objectModels que escribió deserializer (por defecto {DEFAULT_MODELS}); los "
                             f"resultados van a {RESULTS_FOLDER}/, junto a ella")
    try:
        run(parser.parse_args(argv).models)
        return 0
    except SerDumpError as e:
        print(f"error: {e}", file=sys.stderr)
        return 1


def run(models_folder: str):
    """Evalúa las instancias de a una: la levanta, la evalúa y escribe su resultado. Al final muestra la tabla.

    Los resultados anteriores se borran al crear ResultWriter, cuando ya se cargaron B-OCL y model.py: si algo de
    eso falla, no se pierden."""
    loader = ModelLoader(models_folder)
    checker = InstanceChecker(Bocl(), loader.domain)
    writer = ResultWriter(os.path.join(os.path.dirname(os.path.normpath(models_folder)), RESULTS_FOLDER))
    summary = Summary(checker.invariants, checker.unsupported)
    print(f"evaluando {len(loader.files)} instancias de {models_folder} ...", file=sys.stderr)
    for file in loader.files:
        instance = loader.load(file)
        outcomes = checker.check(instance)
        writer.write(instance, outcomes)
        summary.add(outcomes)
    print("\n".join(summary.lines()))
    print(f"resultados -> {writer.folder}", file=sys.stderr)
