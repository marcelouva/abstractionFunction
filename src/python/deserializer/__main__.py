#!/usr/bin/env python3
"""Lee los objetos serializados por BEAPI (.ser) y los escribe en forma legible.
De cada objeto se lee qué atributos y asociaciones se quieren mostrar, según la función de abstracción.
La función de abstracción define qué información de cada objeto se desea visualizar: el .json que
genera el paquete abstraction (python -m abstraction) dice qué getter devuelve cada atributo y cada
extremo de asociación.
Los getters se invocan por reflection en la JVM, así que el código Java del modelo (.class) tiene que 
estar en el classpath.

Uso:
    PYTHONPATH=src/python python3 -m deserializer SER -a ABSTRACCION --model MODELO [-cp CLASSPATH] [-o CARPETA]
                                                  [--java-home DIR]

    SER          archivo .ser escrito por BEAPI, o la carpeta donde BEAPI deja un .ser por clase
                 (la carpeta que recibe --serialize-objects, p.ej. serializedObjects/). Con una carpeta se leen
                 todos sus .ser en orden alfabético
    -a           función de abstracción (.json generado con python -m abstraction)
    --model      modelo de clases B-UML (.py) exportado de BESSER, con sus invariantes OCL
    -cp          clases Java compiladas del modelo (por defecto, la carpeta bin/ junto al .ser o a la carpeta)
    -o           carpeta de salida; si no existe, se crea (por defecto, output/ en la carpeta actual)
    --java-home  JDK a usar (por defecto JAVA_HOME, o java/javac del PATH)

Salida, siempre con todas las instancias:
    output/instances_objects.txt                            cada instancia, dibujada como un árbol
    output/objectModels/model.py                            el modelo de clases con sus invariantes
    output/objectModels/instance_<i>_<nombre del .ser>.py   un modelo de objetos de BESSER por instancia, con
                                                            su árbol en el docstring, que
                                                            importa model.py; <i> es su posición en el .ser

Cada ejecución reemplaza la anterior: borra los instance_*.py de objectModels/ y el informe del checker, en
results/. No borra ningún otro archivo.

Ejemplo:
    PYTHONPATH=src/python python3 -m deserializer examples/genealogyId/serializedObjects \\
        -a examples/genealogyId/abstraction/from_abstract_function_generated/genealogyId.abstraction.json \\
        --model examples/genealogyId/genealogyId.py \\
        -o examples/genealogyId/output

Notación de la salida, un árbol por instancia (un objeto raíz del .ser):
    Booking_1 (id=1, check_in=2000-01-02, booking_status=BookingStatus.confirmed)
    ├── booking_contact: Employee_1 (name="Ana")
    └── rooms: Room_1 (number=5)
Cada objeto recibe un nombre Clase_n, numerado dentro de su instancia, y cada rama lleva el nombre del rol. Si un
objeto vuelve a aparecer, la rama se corta: (ciclo) si está más arriba en la misma rama, (ya mostrado) si está en otra.

Estructura: el código está en el paquete deserializer/ (ver deserializer/__init__.py); este archivo es sólo el
punto de entrada.

    abstraction.Abstraction      función de abstracción leída del .json
         |
    java_reader.JavaSerReader    deserializa el .ser en la JVM (deserializer/SerDump.java) y llama a los getters
         |                         -> graph.ObjectGraph (un grafo por objeto raíz, sin nada de Java)
    writer.ObjectGraphWriter     interfaz de salida: open(abstraction) / write(graph) / close() / summary()
         +-- text_output.TextWriter          escribe el .txt, con los árboles de object_tree
         +-- object_model_writer.ObjectModelWriter   escribe model.py y un modelo de objetos por instancia

El .ser se lee una sola vez para las dos salidas. Necesita BESSER, la librería anytree y un JDK (javac y java), 8 o
posterior. Los errores se informan como 'error: ...' y terminan con código 1.
"""
import sys

from deserializer.cli import main

if __name__ == "__main__":
    sys.exit(main())

