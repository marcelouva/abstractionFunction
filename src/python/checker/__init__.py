"""checker: evalúa con B-OCL los invariantes de las instancias que escribió deserializer.

Módulos, de lo más básico a lo más general:

    bocl            adaptador de B-OCL, el evaluador de OCL de BESSER
    model_loader    ModelLoader: levanta model.py y cada instance_*.py  -> Instance
    unsupported     qué operaciones de un invariante no evalúa bien B-OCL
    conformance     InstanceChecker: evalúa los invariantes en una instancia  -> InvariantOutcome
    instance_tree   los objetos de una instancia como árbol, igual que en instances_objects.txt
    result_writer   el archivo de texto con el resultado de una instancia
    summary         la tabla que se muestra al terminar, con todas las instancias
    cli             la línea de comandos: run, main

Sólo lee los archivos de objectModels/: no necesita los .ser, la función de abstracción ni Java.

El punto de entrada es __main__.py: PYTHONPATH=src/python python3 -m checker.
"""
