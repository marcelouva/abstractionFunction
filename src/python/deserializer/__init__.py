"""deserializer: lectura de los objetos serializados por BEAPI (.ser) y sus salidas.

Módulos, de lo más básico a lo más general:

    errors          SerDumpError: el único error que se informa al usuario
    abstraction     la función de abstracción (qué getter leer para cada atributo y rol)
    graph           ObjectGraph: una instancia leída, sin nada de Java ni de formatos de salida
    java_reader     JavaSerReader: lee los .ser con el ayudante SerDump.java  -> ObjectGraph
    writer          ObjectGraphWriter: interfaz de las salidas (open / write / close / summary)
    object_tree     dibuja una instancia como un árbol de texto (con la librería anytree)
    text_output     TextWriter: el .txt, con un árbol por instancia
    buml_model      ObjectGraph -> ObjectModel de B-UML (lo usan las dos salidas siguientes)
    object_model_writer  ObjectModelWriter: model.py y un modelo de objetos de BESSER por instancia
    besser_path     make_besser_importable: dónde está BESSER (para --buml-project y --conformance)
    bocl            adaptador de B-OCL (sólo se importa con --conformance)
    conformance     ConformanceWriter: evalúa los invariantes OCL de cada instancia y escribe el informe
    cli             la línea de comandos: Options, parse_options, run, main

El punto de entrada es __main__.py: PYTHONPATH=src/python python3 -m deserializer.
"""

