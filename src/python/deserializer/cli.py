"""Línea de comandos de python -m deserializer (la ayuda completa está en el docstring de deserializer/__main__.py).

    main(argv)
     ├─ parse_options(argv) -> Options      argumentos, validaciones y valores por defecto
     └─ run(options)
         ├─ load_abstraction                 función de abstracción
         ├─ build_writers                    las dos salidas: el texto y los modelos de objetos
         ├─ prepare_output_folder            crea la carpeta y borra lo generado por la ejecución anterior
         ├─ dump                             lee los .ser una vez y entrega cada instancia a cada writer
         └─ print_summary                    resumen por stderr
"""
import argparse
import os
import re
import sys
from contextlib import closing
from dataclasses import dataclass, replace
from typing import Iterable, List, Optional

from .abstraction import Abstraction, load_abstraction
from .buml_model import load_domain_model
from .errors import SerDumpError
from .graph import ObjectGraph
from .java_reader import JavaSerReader
from .object_model_writer import MODEL_FILE, ObjectModelWriter, check_distinct_names, ser_name
from .text_output import TextWriter
from .writer import ObjectGraphWriter

DESCRIPTION = "Lee los objetos serializados por BEAPI (.ser) y escribe cada instancia como texto y como modelo de BESSER."

DEFAULT_OUTPUT = "output"
TEXT_FILE = "instances_objects.txt"
MODELS_FOLDER = "objectModels"
# Lo que se borra de la ejecución anterior: subcarpeta de la salida -> nombres de archivo. Los resultados del checker
# también, porque ya no corresponden a los modelos nuevos.
GENERATED_FILES = {MODELS_FOLDER: re.compile(r"instance_\d+_.+\.py"),
                   # result_*: los que escribía el checker antes de tener un único informe
                   "results": re.compile(r"conformance_report\.txt|result_.+_instance_\d+\.txt")}


@dataclass(frozen=True)
class Options:
    """Qué hacer, ya validado y con los valores por defecto resueltos."""
    ser: str                                # argumento tal como se dio (archivo .ser o carpeta)
    ser_files: List[str]                    # los .ser a leer, en orden
    from_folder: bool
    abstraction: str
    model: str                              # modelo B-UML (.py)
    classpath: str
    java_home: Optional[str]
    output_folder: str

    @property
    def text_path(self) -> str:
        """El archivo de texto con todas las instancias."""
        return os.path.join(self.output_folder, TEXT_FILE)

    @property
    def models_folder(self) -> str:
        """La carpeta de model.py y los modelos de objetos."""
        return os.path.join(self.output_folder, MODELS_FOLDER)


def main(argv: Optional[List[str]] = None) -> int:
    """Punto de entrada del proceso: interpreta los argumentos, ejecuta la lectura y devuelve el código de salida.

    Es el único lugar que captura SerDumpError: lo muestra como 'error: ...' por stderr y devuelve 1; si todo
    sale bien devuelve 0. argv: los argumentos (None = los de la línea de comandos)."""
    try:
        run(parse_options(argv))
        return 0
    except SerDumpError as e:
        print(f"error: {e}", file=sys.stderr)
        return 1


def run(options: Options):
    """Coordina el proceso completo, con las opciones ya validadas.

    Carga la función de abstracción, descarta los .ser que no son de clases del modelo (sólo al leer una
    carpeta), crea las salidas, les entrega las instancias leídas y muestra el resumen. El lector y su JVM se
    cierran siempre, aun si hay un error.

    La carpeta de salida se prepara al final, cuando ya se cargaron la abstracción, el modelo y Java: si algo de
    eso falla, no se pierde la salida anterior."""
    abstraction = load_abstraction(options.abstraction)
    if options.from_folder:
        options = replace(options, ser_files=model_class_files(options.ser_files, abstraction))
    check_distinct_names(options.ser_files)
    writers = build_writers(options)
    with JavaSerReader(abstraction, options.classpath, options.java_home) as reader, \
            closing(reader.read_all(options.ser_files)) as graphs:
        prepare_output_folder(options.output_folder)
        count = dump(graphs, writers, abstraction, describe_source(options))
    print_summary(options, count, reader.counts, writers)


# =============================================================================== opciones
def parse_options(argv: Optional[List[str]] = None) -> Options:
    """Primer paso del proceso: convierte los argumentos en Options.

    Resuelve los valores por defecto y rechaza con SerDumpError las salidas que pisarían una entrada, antes de
    leer ningún .ser."""
    args = _parser().parse_args(argv)
    files = ser_files(args.ser)
    # .ser suelto: bin/ en su carpeta; carpeta de .ser: bin/ junto a ella (ambos casos: el padre de args.ser)
    classpath = args.classpath or os.path.join(os.path.dirname(os.path.abspath(args.ser.rstrip(os.sep))), "bin")
    if not args.classpath and not os.path.isdir(classpath):
        raise SerDumpError(f"no existe {classpath}: indique con -cp dónde están los .class del modelo")
    options = Options(
        ser=args.ser, ser_files=files, from_folder=os.path.isdir(args.ser), abstraction=args.abstraction,
        model=args.model, classpath=classpath, java_home=args.java_home, output_folder=args.output)
    inputs = [*files, args.abstraction, args.model]
    check_not_an_input(options.text_path, inputs)
    check_not_an_input(os.path.join(options.models_folder, MODEL_FILE), inputs)
    return options


def check_not_an_input(output: str, inputs: List[str]):
    """Comprueba que una salida no sea también una entrada: escribirla la destruiría.

    La usa parse_options con los archivos de nombre fijo que se van a escribir."""
    for path in inputs:
        if os.path.exists(path) and os.path.exists(output) and os.path.samefile(path, output):
            raise SerDumpError(f"{output} es un archivo de entrada y se perdería: elija otra carpeta con -o")


def _parser() -> argparse.ArgumentParser:
    """Define los argumentos de la línea de comandos y su ayuda (-h). Lo usa parse_options, que hace después las
    validaciones que argparse no puede expresar."""
    parser = argparse.ArgumentParser(description=DESCRIPTION)
    parser.add_argument("ser", help="archivo .ser escrito por BEAPI, o la carpeta con los .ser "
                                    "(p.ej. serializedObjects/): se leen todos")
    parser.add_argument("-a", "--abstraction", required=True,
                        help="función de abstracción (.json generado con python -m abstraction)")
    parser.add_argument("--model", metavar="MODELO.py", required=True,
                        help="modelo de clases B-UML exportado de BESSER, con sus invariantes OCL")
    parser.add_argument("-cp", "--classpath", help="clases Java del modelo (por defecto bin/ junto al .ser "
                                                   "o junto a la carpeta)")
    parser.add_argument("-o", "--output", metavar="CARPETA", default=DEFAULT_OUTPUT,
                        help="carpeta de salida; si no existe, se crea (por defecto, output/ en la carpeta actual)")
    parser.add_argument("--java-home", help="JDK a usar (por defecto JAVA_HOME o el del PATH)")
    return parser


def ser_files(path: str) -> List[str]:
    """Los archivos a leer: el .ser indicado o, si path es una carpeta, todos sus .ser.

    Los de una carpeta van en orden alfabético, para que la numeración de las instancias sea reproducible.
    Es un error que path no exista o que la carpeta no tenga ninguno."""
    if os.path.isfile(path):
        return [path]
    if not os.path.isdir(path):
        raise SerDumpError(f"no existe {path}")
    files = sorted(os.path.join(path, name) for name in os.listdir(path) if name.endswith(".ser"))
    if not files:
        raise SerDumpError(f"no hay archivos .ser en {path}")
    return files


def model_class_files(files: List[str], abstraction: Abstraction) -> List[str]:
    """De una carpeta de BEAPI, sólo los <Clase>.ser de clases de la función de abstracción.

    BEAPI escribe un .ser por cada clase de prueba, y algunas se agregan sólo para construir valores
    (enumeraciones como Genre, java.time.LocalDate): sus objetos raíz son valores, no instancias del
    modelo, y se omiten. Es un filtro previo a la lectura: run lo aplica antes de iniciar la JVM, y avisa por
    stderr qué archivos se omiten."""
    kept, skipped = [], []
    for path in files:
        (kept if ser_name(path) in abstraction.classes else skipped).append(os.path.basename(path))
    if skipped:
        print(f"se omiten {', '.join(skipped)}: no son clases de la función de abstracción", file=sys.stderr)
    if not kept:
        raise SerDumpError("ningún .ser corresponde a una clase de la función de abstracción")
    return [p for p in files if os.path.basename(p) not in skipped]


# ================================================================================= ejecución
def build_writers(options: Options) -> List[ObjectGraphWriter]:
    """Crea las dos salidas, que después dump alimenta con cada instancia: el texto y los modelos de objetos."""
    domain = load_domain_model(options.model)
    return [TextWriter(options.text_path), ObjectModelWriter(options.models_folder, domain)]


def prepare_output_folder(folder: str):
    """Crea la carpeta de salida, si no existe, y borra los archivos que generó la ejecución anterior.

    Sólo borra los de GENERATED_FILES: cualquier otro archivo que haya en la carpeta se conserva."""
    try:
        os.makedirs(folder, exist_ok=True)
        for subfolder, generated_name in GENERATED_FILES.items():
            path = os.path.join(folder, subfolder)
            if not os.path.isdir(path):
                continue
            for name in os.listdir(path):
                if generated_name.fullmatch(name):
                    os.remove(os.path.join(path, name))
    except OSError as e:
        raise SerDumpError(f"no se puede preparar la carpeta de salida {folder}: {e.strerror}")


def describe_source(options: Options) -> str:
    """De dónde se leen los objetos: 'x.ser' o 'carpeta/ (a.ser, b.ser)'.

    run se lo pasa a dump, y cada writer lo recibe en open() para su encabezado (lo usa el .txt)."""
    source = os.path.basename(options.ser.rstrip(os.sep))
    if options.from_folder:
        source += "/ (" + ", ".join(os.path.basename(f) for f in options.ser_files) + ")"
    return source


def dump(graphs: Iterable[ObjectGraph], writers: List[ObjectGraphWriter], abstraction: Abstraction,
         source: str) -> int:
    """Núcleo del proceso: entrega cada instancia leída a todos los writers y devuelve cuántas fueron.

    graphs es un iterador, así que las instancias se leen a medida que se escriben y el .ser se recorre una
    sola vez. Los writers se cierran siempre, aun si hay un error: el .txt queda con lo leído hasta ese momento."""
    count = 0
    try:
        for writer in writers:
            writer.open(abstraction, source)
        for graph in graphs:
            count += 1
            for writer in writers:
                writer.write(graph)
    finally:
        for writer in writers:
            writer.close()
    return count


def print_summary(options: Options, count: int, per_file, writers: List[ObjectGraphWriter]):
    """Último paso del proceso: muestra por stderr cuántas instancias se leyeron y qué escribió cada writer.

    per_file (nombre del .ser -> instancias) sólo se muestra al leer una carpeta."""
    print(f"{count} instancias leídas de {options.ser}", file=sys.stderr)
    if options.from_folder:
        for name, n in per_file.items():
            print(f"  {name}: {n}", file=sys.stderr)
    for writer in writers:
        for line in writer.summary():
            print(f"  {line}", file=sys.stderr)
