#!/usr/bin/env python3
"""Lee los objetos serializados por BEAPI (.ser) y los escribe en forma legible.
De cada objeto se lee qué atributos y asociaciones se quieren mostrar, según la función de abstracción.
La función de abstracción define qué información de cada objeto se desea visualizar: el .json que
genera el paquete abstraction (python -m abstraction) dice qué getter devuelve cada atributo y cada
extremo de asociación.
Los getters se invocan por reflection en la JVM, así que el código Java del modelo (.class) tiene que 
estar en el classpath.

Uso:
    PYTHONPATH=src/python python3 -m deserializer SER -a ABSTRACCION [-cp CLASSPATH] [-o SALIDA] [--max N] [--java-home DIR]

    SER          archivo .ser escrito por BEAPI, o la carpeta donde BEAPI deja un .ser por clase
                 (la carpeta que recibe --serialize-objects, p.ej. serializedObjects/). Con una carpeta se leen
                 todos sus .ser en orden alfabético y se escribe un solo .txt: una sección por archivo
                 ("# ===== Adam.ser =====") y las instancias numeradas de corrido
                 ("## Instancia 12  (Adam.ser #3, raíz ...)").
    -a           función de abstracción (.json generado con python -m abstraction)
    -cp          clases Java compiladas del modelo (por defecto, la carpeta bin/ junto al .ser o a la carpeta)
    -o           archivo de salida (por defecto, el .ser con extensión .txt; con una carpeta, <carpeta>.txt)
    --max        escribir solo las primeras N instancias (en total)
    --java-home  JDK a usar (por defecto JAVA_HOME, o java/javac del PATH)

  Salida:
    --buml-project         por cada .ser, un proyecto de BESSER (<nombre del .ser>_project.py) con el modelo de
                           clases y un diagrama de objetos por instancia. Se importa en el editor web.
                           Necesita --model y BESSER
    --buml-project-output  carpeta donde escribirlos; si no existe, se crea (por defecto, la de los .ser)
    --model MODELO.py      modelo B-UML exportado de BESSER: va en los proyectos y de él toma los invariantes
                           --conformance
    --no-txt               no escribir el .txt
    --conformance          evalúa con B-OCL los invariantes OCL del modelo en cada instancia y escribe
                           <salida>_conformance.txt, junto al .txt: por invariante, cuántas
                           instancias dan PASS / VIOLATED / NOT EVALUATED / NO OBJECTS, el error de B-OCL
                           cuando no pudo evaluarlo y qué objetos lo violan.
                           Necesita --model, BESSER y B-OCL: ejecutar con el python del entorno virtual de BESSER.
    --conformance-groups N grupos de objetos violadores que se muestran por invariante (10; 0 = todos)

Ejemplos (desde bounded-exhaustive-api-master):
    PYTHONPATH=src/python python3 -m deserializer caseStudies/genealogy/serializedObjects \\
        -a caseStudies/genealogy/genealogy.abstraction.json      # -> caseStudies/genealogy/serializedObjects.txt

    PYTHONPATH=src/python python3 -m deserializer caseStudies/nuevo_booking/booking_obj.ser \\
        -a caseStudies/nuevo_booking/nuevo_booking.abstraction.json

    PYTHONPATH=src/python python3 -m deserializer caseStudies/nuevo_booking/booking_obj.ser \\
        -a caseStudies/nuevo_booking/nuevo_booking.abstraction.json \\
        --model caseStudies/nuevo_booking/nuevo_booking.py --conformance --max 20

Notación de la salida, una instancia (un objeto raíz del .ser) por bloque:
    Booking_1(id=1, check_in=2000-01-02, booking_status=BookingStatus.confirmed,
              booking_contact=Employee_1, rooms=[Room_1])
Cada objeto recibe un nombre Clase_n, numerado dentro de su instancia; los
atributos se escriben como valores y las asociaciones con los nombres de los
objetos enlazados ([...] si el extremo es múltiple).

Estructura: el código está en el paquete deserializer/ (ver deserializer/__init__.py); este archivo es sólo el
punto de entrada.

    abstraction.Abstraction      función de abstracción leída del .json
         |
    java_reader.JavaSerReader    deserializa el .ser en la JVM (deserializer/SerDump.java) y llama a los getters
         |                         -> graph.ObjectGraph (un grafo por objeto raíz, sin nada de Java)
    writer.ObjectGraphWriter     interfaz de salida: open(abstraction) / write(graph) / close() / summary()
         +-- text_output.TextWriter          escribe el .txt
         +-- buml_project_writer.BumlProjectWriter   escribe un proyecto de BESSER por .ser
         +-- conformance.ConformanceWriter   (--conformance) evalúa los invariantes y escribe el informe

Se pueden usar varios writers a la vez: el .ser se lee una sola vez.
Sin --buml-project ni --conformance solo usa la biblioteca estándar de Python (no necesita BESSER instalado); necesita un JDK
(javac y java), 8 o posterior. Los errores se informan como 'error: ...' y terminan con código 1.
"""
import sys

from deserializer.cli import main

if __name__ == "__main__":
    sys.exit(main())

