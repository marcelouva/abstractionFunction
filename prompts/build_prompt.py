#!/usr/bin/env python3
"""Arma el prompt completo para que un LLM genere la función de abstracción.

Reemplaza los marcadores de abstraction_prompt.md por el modelo B-UML y el código Java.

Uso:
    python prompts/build_prompt.py MODELO JAVA_DIR [-f ARCHIVO]

Solo usa la biblioteca estándar de Python: no necesita BESSER."""
import argparse
import sys
from pathlib import Path

TEMPLATE = Path(__file__).resolve().parent / "abstraction_prompt.md"
MODEL_MARKER = "{{BUML_MODEL}}"
JAVA_MARKER = "{{JAVA_FILES}}"
DEFAULT_OUTPUT = "prompt_completo.txt"


class PromptError(Exception):
    """Entrada que no sirve para armar el prompt: se muestra como 'error: ...'."""


def build_prompt(template: str, model: str, java_files: str) -> str:
    """La plantilla con el modelo y el código Java en lugar de los marcadores."""
    for marker in (MODEL_MARKER, JAVA_MARKER):
        if template.count(marker) != 1:
            raise PromptError(f"la plantilla debe tener el marcador {marker} una sola vez")
    # se divide antes de insertar: así no se reemplaza un marcador que aparezca dentro de las entradas
    before_model, after_model = template.split(MODEL_MARKER)
    return (before_model.replace(JAVA_MARKER, java_files) + model
            + after_model.replace(JAVA_MARKER, java_files))


def read_java_files(folder: Path) -> str:
    """Los .java de la carpeta en orden alfabético, cada uno entre <java_file path="..."> y </java_file>."""
    paths = sorted(folder.glob("*.java"))
    if not paths:
        raise PromptError(f"no hay archivos .java en {folder}")
    blocks = []
    for path in paths:
        code = path.read_text(encoding="utf-8").rstrip()
        blocks.append(f'<java_file path="{path.name}">\n{code}\n</java_file>')
    return "\n".join(blocks)


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description="Arma el prompt para generar la función de abstracción con un LLM.")
    parser.add_argument("model", type=Path, help="modelo B-UML (.py)")
    parser.add_argument("java_dir", type=Path, help="carpeta con los .java del modelo")
    parser.add_argument("-f", "--file", default=DEFAULT_OUTPUT,
                        help="archivo de salida; '-' = salida estándar (por defecto %(default)s)")
    args = parser.parse_args(argv)

    try:
        template = TEMPLATE.read_text(encoding="utf-8")
        model = args.model.read_text(encoding="utf-8").rstrip()
        prompt = build_prompt(template, model, read_java_files(args.java_dir))
        if args.file == "-":
            sys.stdout.write(prompt)
            return 0
        Path(args.file).write_text(prompt, encoding="utf-8")
    except (PromptError, OSError, UnicodeDecodeError) as e:
        print(f"error: {e}", file=sys.stderr)
        return 1
    print(f"prompt -> {args.file}", file=sys.stderr)
    return 0


if __name__ == "__main__":
    sys.exit(main())
