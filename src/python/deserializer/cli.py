"""Línea de comandos de python -m deserializer (la ayuda completa está en el docstring de deserializer/__main__.py).

    main(argv)
     ├─ parse_options(argv) -> Options      argumentos, validaciones y valores por defecto
     └─ run(options)
         ├─ load_abstraction                 función de abstracción
         ├─ build_writers                    las salidas pedidas: .txt, proyectos e informe de invariantes
         ├─ dump                             lee los .ser una vez y entrega cada instancia a cada writer
         └─ print_summary                    resumen por stderr
"""
import argparse
import os
import sys
from contextlib import closing
from dataclasses import dataclass, replace
from typing import Iterable, List, Optional

from .abstraction import Abstraction, load_abstraction
from .buml_model import load_domain_model
from .buml_project_writer import BumlProjectWriter, project_path, ser_name
from .errors import SerDumpError
from .graph import ObjectGraph
from .java_reader import JavaSerReader
from .text_output import TextWriter
from .writer import ObjectGraphWriter

DESCRIPTION = "Lee los objetos serializados por BEAPI (.ser) y los escribe en forma legible."


@dataclass(frozen=True)
class Options:
    """Qué hacer, ya validado y con los valores por defecto resueltos."""
    ser: str                                # argumento tal como se dio (archivo .ser o carpeta)
    ser_files: List[str]                    # los .ser a leer, en orden
    from_folder: bool
    abstraction: str
    classpath: str
    java_home: Optional[str]
    max_instances: Optional[int]
    text_output: Optional[str]              # None = --no-txt
    model: Optional[str]                    # modelo B-UML (.py); lo necesitan --buml-project y --conformance
    project_folder: Optional[str]           # dónde escribir los proyectos de BESSER; None = sin --buml-project
    conformance_output: Optional[str]       # informe de invariantes; None = sin --conformance
    conformance_groups: int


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
    carpeta), crea las salidas pedidas, les entrega las instancias leídas y muestra el resumen. El lector y
    su JVM se cierran siempre, aun si hay un error."""
    abstraction = load_abstraction(options.abstraction)
    if options.from_folder:
        options = replace(options, ser_files=model_class_files(options.ser_files, abstraction))
    writers = build_writers(options)
    with JavaSerReader(abstraction, options.classpath, options.java_home) as reader, \
            closing(reader.read_all(options.ser_files, options.max_instances, options.from_folder)) as graphs:
        count = dump(graphs, writers, abstraction, describe_source(options))
    print_summary(options, count, reader.counts, writers)


# =============================================================================== opciones
def parse_options(argv: Optional[List[str]] = None) -> Options:
    """Primer paso del proceso: convierte los argumentos en Options.

    Resuelve los valores por defecto (classpath, nombres de las salidas) y rechaza con SerDumpError las
    combinaciones de opciones sin sentido y las salidas que pisarían una entrada, antes de leer ningún .ser."""
    args = _parser().parse_args(argv)
    from_folder = os.path.isdir(args.ser)
    files = ser_files(args.ser)
    # .ser suelto: bin/ en su carpeta; carpeta de .ser: bin/ junto a ella (ambos casos: el padre de args.ser)
    classpath = args.classpath or os.path.join(os.path.dirname(os.path.abspath(args.ser.rstrip(os.sep))), "bin")
    if not args.classpath and not os.path.isdir(classpath):
        raise SerDumpError(f"no existe {classpath}: indique con -cp dónde están los .class del modelo")
    needs_model = args.buml_project or args.conformance
    if args.no_txt and not needs_model:
        raise SerDumpError("--no-txt solo tiene sentido con --buml-project o --conformance")
    if needs_model and not args.model:
        raise SerDumpError("--buml-project y --conformance necesitan --model MODELO.py (el modelo B-UML)")
    if args.model and not needs_model:
        raise SerDumpError("--model solo tiene sentido con --buml-project o --conformance")
    if args.buml_project_output and not args.buml_project:
        raise SerDumpError("--buml-project-output necesita --buml-project")
    base = args.ser.rstrip(os.sep) if from_folder else os.path.splitext(args.ser)[0]
    output = args.output or base + ".txt"
    text_output = None if args.no_txt else output
    conformance_output = os.path.splitext(output)[0] + "_conformance.txt" if args.conformance else None
    project_folder = None
    if args.buml_project:
        project_folder = args.buml_project_output or (args.ser if from_folder else os.path.dirname(args.ser))
    inputs = [*files, args.abstraction, args.model]
    check_not_an_input("-o", text_output, inputs)
    check_not_an_input("--conformance", conformance_output, inputs)
    if project_folder is not None:
        for ser in files:
            check_not_an_input("--buml-project", project_path(project_folder, ser), inputs)
    return Options(
        ser=args.ser, ser_files=files, from_folder=from_folder,
        abstraction=args.abstraction, classpath=classpath, java_home=args.java_home, max_instances=args.max,
        text_output=text_output, model=args.model, project_folder=project_folder,
        conformance_output=conformance_output, conformance_groups=args.conformance_groups)


def check_not_an_input(option: str, output: Optional[str], inputs: List[Optional[str]]):
    """Comprueba que una salida no sea también una entrada: escribirla la destruiría.

    La usa parse_options con cada archivo a escribir. option es el nombre de la opción, para el mensaje de
    error; output puede ser None (salida no pedida) y entonces no hay nada que comprobar."""
    if output is None:
        return
    if output.endswith(".ser"):
        raise SerDumpError(f"{option} {output}: es un archivo de salida y no puede terminar en .ser; "
                           "el .ser a leer va sin opción (python -m deserializer objects.ser -a ...)")
    for path in inputs:
        if path and os.path.exists(path) and os.path.exists(output) and os.path.samefile(path, output):
            raise SerDumpError(f"{option} {output}: es un archivo de entrada y se perdería; elija otro nombre")


def _parser() -> argparse.ArgumentParser:
    """Define los argumentos de la línea de comandos y su ayuda (-h). Lo usa parse_options, que hace después las
    validaciones que argparse no puede expresar."""
    parser = argparse.ArgumentParser(description=DESCRIPTION, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("ser", help="archivo .ser escrito por BEAPI, o la carpeta con los .ser "
                                    "(p.ej. serializedObjects/): se leen todos y se escribe un solo .txt")
    parser.add_argument("-a", "--abstraction", required=True,
                        help="función de abstracción (.json generado con python -m abstraction)")
    parser.add_argument("-cp", "--classpath", help="clases Java del modelo (por defecto bin/ junto al .ser "
                                                   "o junto a la carpeta)")
    parser.add_argument("-o", "--output", help="archivo de salida (por defecto <ser>.txt, o <carpeta>.txt)")
    parser.add_argument("--max", type=int, help="escribir solo las primeras N instancias (en total)")
    parser.add_argument("--java-home", help="JDK a usar (por defecto JAVA_HOME o el del PATH)")
    buml = parser.add_argument_group("salidas con el modelo B-UML")
    buml.add_argument("--buml-project", action="store_true",
                      help="por cada .ser, un proyecto de BESSER con el modelo de clases y un diagrama de objetos por "
                           "instancia: <nombre del .ser>_project.py. Se importa en el editor web (necesita --model y "
                           "el python de BESSER)")
    buml.add_argument("--model", metavar="MODELO.py",
                      help="modelo B-UML exportado de BESSER, con sus invariantes OCL (lo necesitan --buml-project "
                           "y --conformance)")
    buml.add_argument("--buml-project-output", metavar="CARPETA",
                      help="carpeta donde escribir los proyectos; si no existe, se crea (por defecto, la de los .ser)")
    buml.add_argument("--no-txt", action="store_true", help="no escribir el .txt (solo con --buml-project o "
                                                              "--conformance)")
    buml.add_argument("--conformance", action="store_true",
                      help="evaluar con B-OCL los invariantes del modelo en cada instancia; el informe va a "
                           "<salida>_conformance.txt, junto al .txt (necesita --model y el python de BESSER)")
    buml.add_argument("--conformance-groups", type=int, default=10, metavar="N",
                      help="grupos de objetos que violan cada invariante que se muestran en el informe "
                           "(por defecto 10; 0 = todos)")
    return parser


def ser_files(path: str) -> List[str]:
    """Los archivos a leer: el .ser indicado o, si path es una carpeta, todos sus .ser.

    Los de una carpeta van en orden alfabético, para que la numeración de las instancias sea reproducible.
    Es un error que la carpeta no tenga ninguno."""
    if not os.path.isdir(path):
        return [path]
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
    """Crea las salidas pedidas, que después dump alimenta con cada instancia.

    El modelo B-UML se carga una sola vez y lo comparten --buml-project y --conformance. Los módulos que
    necesitan BESSER sólo se usan si se pidió alguna de esas dos."""
    writers: List[ObjectGraphWriter] = []
    if options.text_output:
        writers.append(TextWriter(options.text_output))
    if options.model:                                   # sólo estas salidas necesitan BESSER
        domain = load_domain_model(options.model)
        if options.project_folder is not None:
            writers.append(BumlProjectWriter(options.project_folder, domain, options.ser))
        if options.conformance_output:
            from .conformance import ConformanceWriter
            writers.append(ConformanceWriter(options.conformance_output, domain, options.model,
                                             options.conformance_groups))
    return writers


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
