"""Escribe el resultado de cada instancia en results/result_<nombre del .ser>_instance_<i>.txt (en inglés básico)."""
import os
import re
from typing import List

from deserializer.errors import SerDumpError

from .conformance import NOT_EVALUATED, InvariantOutcome, instance_result
from .instance_tree import instance_tree
from .model_loader import Instance
from .unsupported import HINTS

RESULT_FILE = re.compile(r"result_.+_instance_\d+\.txt")


class ResultWriter:
    """Escribe los archivos de results/. Al crearlo borra los de la ejecución anterior, y ningún otro."""

    def __init__(self, folder: str):
        """folder: dónde escribir; si no existe, se crea."""
        self.folder = folder
        try:
            os.makedirs(folder, exist_ok=True)
            for name in os.listdir(folder):
                if RESULT_FILE.fullmatch(name):
                    os.remove(os.path.join(folder, name))
        except OSError as e:
            raise SerDumpError(f"no se puede preparar la carpeta de resultados {folder}: {e.strerror}")

    def write(self, instance: Instance, outcomes: List[InvariantOutcome]):
        """Escribe el resultado de una instancia."""
        path = os.path.join(self.folder, f"result_{instance.ser}_instance_{instance.index}.txt")
        try:
            with open(path, "w", encoding="utf-8") as f:
                f.write("\n".join(result_lines(instance, outcomes)) + "\n")
        except OSError as e:
            raise SerDumpError(f"no se puede escribir {path}: {e.strerror}")


def result_lines(instance: Instance, outcomes: List[InvariantOutcome]) -> List[str]:
    """El archivo de una instancia, línea por línea: resultado general, sus objetos y cada invariante."""
    lines = [f"Instance: {instance.object_model.name}",
             f"Result:   {instance_result(outcomes)}"]
    affected = sum(1 for outcome in outcomes if outcome.unsupported)
    if affected:
        lines.append(f"Warning:  {affected} of {len(outcomes)} invariants use operations that B-OCL does not support "
                     "(see each one)")
    lines += ["", "Objects:", *instance_tree(instance), "", "Invariants:"]
    for number, outcome in enumerate(outcomes, 1):
        lines += ["", *invariant_lines(number, outcome)]
    return lines


def invariant_lines(number: int, outcome: InvariantOutcome) -> List[str]:
    """El bloque de un invariante: resultado, expresión OCL, detalle y advertencias."""
    expression = " ".join(outcome.constraint.expression.split())
    lines = [f"[{number}] {outcome.constraint.name}: {outcome.result}", f"    {expression}"]
    lines += [f"    {line}" for line in (*outcome.details, *unsupported_warning(outcome))]
    return lines


def unsupported_warning(outcome: InvariantOutcome) -> List[str]:
    """Advertencia de que B-OCL no evalúa bien alguna operación del invariante. Sin operaciones así, no hay líneas."""
    if not outcome.unsupported:
        return []
    lines = [f"Warning: B-OCL does not support: {', '.join(outcome.unsupported)}."]
    if outcome.result != NOT_EVALUATED:
        lines[0] += f" This {outcome.result} may be wrong."
    lines += [f"Tip: {HINTS[operation]}." for operation in outcome.unsupported if operation in HINTS]
    return lines
