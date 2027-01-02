# Reporte técnico: `abstraction`, `deserializer` y `checker`

Este documento detalla la funcionalidad de  los tres módulos. Los comandos, las opciones y los formatos de salida están en el [README](README.md).

Contenido: [Visión general](#1-visión-general) · [`abstraction`](#2-módulo-abstraction) ·
[`deserializer`](#3-módulo-deserializer) · [`checker`](#4-módulo-checker) ·
[Cómo hacer cambios frecuentes](#5-cómo-hacer-cambios-frecuentes) · [Limitaciones del código](#6-limitaciones-del-código)

## 1. Visión general

Los módulos se ejecutan por separado y se comunican solo por archivos:

```
modelo B-UML (.py)
   │
   ▼
abstraction ──> <modelo>.abstraction.json     qué getter de Java lee cada atributo y cada rol
                     │
.ser + .class ──┐    │    ┌── modelo B-UML
                ▼    ▼    ▼
               deserializer ──> instances_objects.txt     un árbol de texto por instancia
                     │
                     └────────> objectModels/             model.py y un instance_<i>_<ser>.py por instancia
                                     │
                                     ▼
                                  checker ──> results/conformance_report.txt
```

`abstraction` no importa nada de los otros dos, y `deserializer` tampoco. `checker` usa de `deserializer` la búsqueda de BESSER,
la clase de error y las constantes que definen el formato de `objectModels/`.

Términos que se usan en todo el código:

| Término | Significado |
|---|---|
| instancia | un objeto raíz del `.ser` con todo lo que se alcanza desde él |
| `oid` | nombre de un objeto dentro de su instancia: `Book_1`, `Book_2` |
| rol | nombre de un extremo de asociación, como `books` o `authors` |
| dominio | el `DomainModel` de BESSER: clases, asociaciones, enumeraciones e invariantes |
| modelo de objetos | el `ObjectModel` de BESSER: los objetos de una instancia, con sus valores y enlaces |

### Un dato de punta a punta

Así pasa por los módulos el atributo `price` del libro de la primera instancia de `Library_test.ser`:

| Etapa | Lo escribe | Forma del dato |
|---|---|---|
| función de abstracción | `abstraction` | `"price": {"type": "float", "getter": "getPrice"}` |
| `spec.tsv`, para la JVM | `spec_lines` | `A  Book  price  getPrice` (separado con tabuladores) |
| línea JSON | `SerDump.java` | `"attributes": {"price": 19.5, ...}` |
| grafo en memoria | `graph_from_json` | `ObjectInstance("Book_1", ..., attributes={"price": 19.5, ...})` |
| modelo de objetos | `ObjectModelWriter` | `Book("Book_1").attributes(price=19.5, ...)` |
| expresión que evalúa B-OCL | `Bocl.evaluate_object` | `19.5 >= 0`, para el invariante `self.price >= 0` |

## 2. Módulo `abstraction`

Recorre el modelo B-UML y genera un diccionario que se guarda como JSON. No mira el código Java: deduce los nombres de los
getters con la misma regla que usa BESSER para generar Java.

```
__main__.main(argv)
 ├─ load_model(ruta)                  .py -> DomainModel
 ├─ abstraction(modelo)               DomainModel -> dict
 │   ├─ owned_ends                    qué roles puede leer cada clase
 │   │   └─ realized_java_ends        qué roles son un campo en Java
 │   ├─ enumeration_abstraction       por cada enumeración
 │   └─ class_abstraction             por cada clase
 │       ├─ ancestors
 │       └─ getter_name, java_file_name, multiplicity
 ├─ to_json(dict)                     dict -> texto
 └─ default_output(ruta)              nombre del archivo, si no se usó -f
```

### `__main__.py`

**`main(argv)`** lee los argumentos, genera el texto y lo escribe en el archivo o en pantalla (`-f -`). Importa
`abstraction_function` dentro de la función, porque ese import falla si no está BESSER: así puede mostrar el error y devolver 1.

### `abstraction_function.py`

El formato completo del JSON está en el docstring de
[abstraction_function.py](src/python/abstraction/abstraction_function.py).

| Función o clase | Qué hace |
|---|---|
| `AbstractionError` | el modelo no se puede leer; `main` la muestra como `error: ...` |
| `_make_besser_importable()` | agrega `BESSER_HOME` a `sys.path` o comprueba que BESSER esté instalado. Se ejecuta al importar el archivo |
| `load_model(path)` | ejecuta el `.py` con `runpy` y devuelve el primer `DomainModel` que define |
| `getter_name(name)` | `"get"` y el nombre con la primera letra en mayúscula: `web_page` → `getWeb_page` |
| `java_file_name(name)` | `Book` → `Book.java` |
| `multiplicity(prop)` | la multiplicidad como texto: `1`, `0..1`, `1..*` |
| `enumeration_abstraction(enumeration)` | el archivo Java de la enumeración y sus literales, ordenados |
| `abstraction(model)` | función principal: arma las secciones `enumerations` y `classes`, ordenadas por nombre |
| `to_json(data)` | el texto del archivo, con sangría de 2 espacios y sin escapar los acentos |
| `default_output(model_path)` | `<modelo>.abstraction.json` |

Las funciones con más lógica:

**`realized_java_ends(model)`** decide qué clase Java tiene un campo para cada extremo de asociación. Devuelve
`{(asociación, extremo): clase}`. Recorre las asociaciones binarias de cada clase:

- si une dos clases distintas, la clase tiene el extremo opuesto, siempre que sea navegable. Por ejemplo, `Library` tiene `books`;
- si une una clase consigo misma, la clase tiene todos los extremos navegables. `processed_self` evita procesarla dos veces.

**`owned_ends(model)`** reagrupa ese resultado por clase: `{clase: [(asociación, extremo, opuesto)]}`. Los extremos no
navegables quedan afuera, porque ningún getter los devuelve.

**`ancestors(cls)`** devuelve la clase, sus padres, los padres de sus padres, y así por niveles. Cada nivel va en orden
alfabético para que el resultado sea siempre el mismo.

**`class_abstraction(cls, owned)`** arma la entrada de una clase:

1. Recorre la clase y sus ancestros, en el orden de `ancestors`.
2. Agrega los atributos y roles de cada uno con `setdefault`. Como la propia clase va primero, lo suyo tapa lo heredado con el
   mismo nombre.
3. En los roles heredados, guarda en `inherited_from` el ancestro del que vienen.
4. Ordena los atributos y los roles por nombre.

## 3. Módulo `deserializer`

Python no puede leer objetos Java serializados. Por eso el módulo compila un programa auxiliar, `SerDump.java`, y lo ejecuta
con las clases del modelo. Ese programa lee los objetos y los escribe como JSON. Python convierte cada línea en un
`ObjectGraph` y lo entrega a las dos salidas.

```
cli.main(argv)
 ├─ parse_options(argv) -> Options
 └─ run(options)
     ├─ load_abstraction                         .json -> Abstraction
     ├─ model_class_files                        solo si se lee una carpeta
     ├─ check_distinct_names
     ├─ build_writers                            TextWriter y ObjectModelWriter
     ├─ JavaSerReader(...)                       busca java y javac
     ├─ prepare_output_folder                    borra lo generado por la ejecución anterior
     ├─ dump
     │   ├─ writer.open                          cada writer
     │   ├─ por cada grafo de reader.read_all:
     │   │   └─ writer.write(grafo)              cada writer
     │   └─ writer.close                         cada writer, aunque haya un error
     └─ print_summary
```

Las instancias se procesan de a una: `read_all` es un generador y cada grafo se descarta después de escribirlo. Por eso el
tamaño del `.ser` no afecta la memoria de Python.

### `cli.py`: opciones y coordinación

[cli.py](src/python/deserializer/cli.py). `__main__.py` solo llama a `main` y contiene la ayuda completa.

| Función o clase | Qué hace |
|---|---|
| `Options` | las opciones ya validadas. Las propiedades `text_path` y `models_folder` arman las rutas de salida |
| `main(argv)` | ejecuta todo y devuelve el código de salida. Es el único lugar que captura `SerDumpError` |
| `run(options)` | coordina el proceso, en el orden del esquema anterior |
| `parse_options(argv)` | lee los argumentos, busca los `.ser` y resuelve el classpath (`bin/` si no se indicó `-cp`) |
| `_parser()` | define los argumentos de `argparse` |
| `check_not_an_input(output, inputs)` | error si una salida es también un archivo de entrada, porque se perdería |
| `ser_files(path)` | el `.ser` indicado o todos los de la carpeta, en orden alfabético |
| `model_class_files(files, abstraction)` | al leer una carpeta, conserva solo los `.ser` que se llaman como una clase del modelo |
| `build_writers(options)` | carga el dominio y crea las dos salidas |
| `prepare_output_folder(folder)` | crea la carpeta y borra solo los archivos que coinciden con `GENERATED_FILES` |
| `describe_source(options)` | texto con el origen de los datos, para el encabezado del `.txt` |
| `dump(graphs, writers, ...)` | bucle principal: entrega cada grafo a todas las salidas y devuelve cuántos fueron |
| `print_summary(...)` | muestra por stderr cuántas instancias se leyeron y qué escribió cada salida |

`run` prepara la carpeta de salida recién cuando ya cargó la abstracción y el modelo y encontró el JDK. Si algo de eso falla, la
salida anterior se conserva. En cambio, la compilación de `SerDump.java` y la lectura de los `.ser` ocurren después del borrado.

### `abstraction.py`: lectura de la función de abstracción

[abstraction.py](src/python/deserializer/abstraction.py) convierte el JSON en clases de Python. No confundir con el módulo
`abstraction`, que lo genera.

| Función o clase | Qué hace |
|---|---|
| `Abstraction` | el archivo completo: `enumerations` y `classes` |
| `ClassSpec` | una clase, con sus atributos y roles. `association(role)` busca un rol por nombre |
| `AttributeSpec` | nombre, tipo y getter de un atributo |
| `AssociationSpec` | rol, tipo, multiplicidad, getter, opuesto y asociación. `many` indica si admite más de un objeto |
| `load_abstraction(path)` | abre el archivo y comprueba que sea JSON |
| `abstraction_from_json(data, path)` | arma el `Abstraction`. Si falta una clave, su función interna `get` indica cuál y dónde |

### `java_reader.py`: el lado Python de la lectura

[java_reader.py](src/python/deserializer/java_reader.py).

| Función o clase | Qué hace |
|---|---|
| `JavaSerReader` | lector de archivos `.ser`. Se usa con `with`: `__enter__` y `__exit__` aseguran que se llame a `close` |
| `JavaSerReader.close()` | borra la carpeta temporal del programa auxiliar |
| `JavaSerReader.read_all(files)` | lee todos los `.ser` como un solo flujo. Numera las instancias de corrido y anota de qué archivo salió cada una |
| `JavaSerReader.read(ser_path)` | lee un `.ser` (pasos abajo) |
| `JavaSerReader._prepare()` | la primera vez, compila `SerDump.java` y escribe `spec.tsv` en una carpeta temporal |
| `find_jdk_tool(name, java_home)` | busca `java` o `javac` en `--java-home`, `JAVA_HOME` o el `PATH`, en ese orden |
| `compile_helper(javac, workdir)` | compila con `--release 8`. Si falla, reintenta sin esa opción, que `javac` 8 no conoce |
| `spec_lines(abstraction)` | la función de abstracción reducida a lo que necesita la JVM (formato abajo) |
| `graph_from_json(data)` | una línea JSON de `SerDump` → `ObjectGraph` |
| `decode_value(v)` | el valor de un atributo en JSON → valor de Python |

**`read(ser_path)`**:

1. Ejecuta `java SerDump spec.tsv archivo.ser`. Los errores de la JVM van a un archivo temporal.
2. Por cada línea de la salida, devuelve un `ObjectGraph`.
3. Si quien lo usa deja de leer antes del final, termina la JVM.
4. Si la JVM falló, lanza `SerDumpError` con sus mensajes. Si solo dio avisos, los muestra por stderr.

**`spec.tsv`** tiene una línea por dato, con los campos separados por tabuladores:

```
C  Book                      la clase existe
A  Book  title    getTitle   atributo y su getter
L  Book  authors  getAuthors rol y su getter
```

### `SerDump.java`: el lado Java de la lectura

[SerDump.java](src/python/deserializer/SerDump.java) no usa librerías externas.

| Método | Qué hace |
|---|---|
| `main(args)` | lee `spec.tsv`, deserializa los objetos raíz uno por uno y escribe una línea JSON por cada uno |
| `list(map, key)` | la lista de getters de una clase; la crea si no existe |
| `specClass(c)` | la clase de la abstracción que describe a un objeto: la suya o el ancestro más cercano. `null` si no hay |
| `dump(index, root)` | la línea JSON de una instancia (pasos abajo) |
| `id(o, ...)` | el nombre del objeto (`Book_1`). La primera vez lo numera y lo pone en la cola |
| `call(o, getter)` | llama al getter por reflection |
| `error(sb, t)` | escribe `{"error": mensaje}` en lugar del valor que no se pudo leer |
| `value(sb, v)` | escribe el valor de un atributo (tabla abajo) |
| `str(sb, s)` | escribe un texto JSON, con los caracteres especiales escapados |

**`dump(index, root)`** recorre los objetos en anchura:

1. Nombra al objeto raíz y lo pone en la cola `pending`.
2. Saca un objeto de la cola y escribe sus atributos, llamando a cada getter.
3. Por cada rol, llama al getter y escribe los nombres de los objetos que devuelve. `id` pone en la cola los que son nuevos.
4. Repite desde el paso 2 hasta que la cola queda vacía.

Los objetos se comparan por identidad (`IdentityHashMap`) y no con `equals`. Así, cada uno se escribe una sola vez aunque haya
ciclos, y dos objetos distintos con los mismos valores no se confunden. Si un getter falla, se escribe el error en ese lugar y el
recorrido sigue.

`value` y `decode_value` son las dos mitades de un mismo formato: si cambia una, hay que cambiar la otra.

| Valor en Java | JSON que escribe `value` | Valor que devuelve `decode_value` |
|---|---|---|
| número, booleano, texto o `null` | el valor | el mismo valor |
| `NaN` o infinito | `{"special": "NaN"}` | `float` |
| enumeración | `{"enum": "Genre", "literal": "Fantasy"}` | `EnumValue` |
| `LocalDate`, `LocalDateTime`, `LocalTime` | `{"temporal": "LocalDate", "text": "1944-01-01"}` | `date`, `datetime` o `time` |
| otro tipo, o una fecha que Python no admite | `{"other": clase, "text": ...}`; la fecha, como `temporal` | `OpaqueValue` |
| el getter falló | `{"error": mensaje}` | `ReadError` |

### `graph.py`: los datos leídos

[graph.py](src/python/deserializer/graph.py) define las clases que comunican la lectura con las salidas. No dependen de Java, de
BESSER ni de ningún formato.

| Clase | Qué representa |
|---|---|
| `ObjectGraph` | una instancia: el objeto raíz, todos los objetos y de qué `.ser` salió |
| `ObjectInstance` | un objeto: nombre, clase, atributos y enlaces (rol → lista de `oid`). `known` es falso si su clase no está en la abstracción |
| `EnumValue` | un literal de enumeración. `__str__` lo muestra como `Genre.Fantasy` |
| `OpaqueValue` | un valor de un tipo que no se puede interpretar: guarda la clase y su `toString()` |
| `ReadError` | el mensaje de un getter que falló |

### `writer.py`, `text_output.py` y `object_tree.py`: la salida de texto

[writer.py](src/python/deserializer/writer.py) define `ObjectGraphWriter`, la interfaz de todas las salidas: `open` antes del
primer grafo, `write` por cada grafo, `close` al final y `summary` para el resumen. Solo `write` es obligatorio.

[text_output.py](src/python/deserializer/text_output.py) la implementa con `TextWriter`:

| Método | Qué hace |
|---|---|
| `open` | crea `instances_objects.txt` y escribe el encabezado |
| `write` | escribe el título y el árbol de la instancia, y cuenta sus objetos por clase |
| `close` | escribe los totales y cierra el archivo |
| `summary` | informa la ruta del archivo |

[object_tree.py](src/python/deserializer/object_tree.py) dibuja el árbol con la librería `anytree`:

| Función | Qué hace |
|---|---|
| `tree_lines(graph)` | las líneas del árbol. La usan las dos salidas |
| `_TreeBuilder.build()` | arma el árbol desde el objeto raíz |
| `_TreeBuilder._add_object(oid, ...)` | agrega un objeto y, de forma recursiva, sus enlaces |
| `describe_object(obj)` | `Book_1 (pages=224, ...)`, o `Foo_1 (?)` si su clase no está en la abstracción |
| `format_value(v)` | un valor como texto: `null`, `true`, `"texto"`, `1944-01-01`, `!error(...)` |

`_add_object` usa dos conjuntos para cortar las ramas: `branch`, con los objetos entre la raíz y el actual, y `shown`, con los ya
dibujados. Si el objeto está en `branch`, escribe `(ciclo)`; si está solo en `shown`, `(ya mostrado)`.

### `buml_model.py`: del grafo al modelo de objetos

[buml_model.py](src/python/deserializer/buml_model.py).

| Función o clase | Qué hace |
|---|---|
| `load_domain_model(path)` | ejecuta el `.py` del modelo y devuelve su `DomainModel`. Es un error que no haya exactamente uno |
| `build_object_model(graph, abstraction, domain, name)` | convierte un grafo en un `ObjectModel` (pasos abajo) |
| `buml_value(value, buml_type, literals)` | adapta un valor: el literal de una enumeración, o `float` si Java devolvió un entero |
| `unique_links(graph, abstraction)` | los enlaces del grafo, sin repetir |
| `GraphLink` | un enlace: asociación, los dos objetos y los dos roles |
| `OmittedValue` | un atributo o rol que no se pudo pasar a B-UML |

**`build_object_model`**:

1. Crea un `Object` de BESSER por cada objeto conocido y le asigna sus atributos. Los `null` no se asignan.
2. Anota en `omitted` los datos que faltan: los `OpaqueValue`, que B-UML no puede representar, y los `ReadError`, de los getters
   que fallaron.
3. Crea un `Link` por cada enlace de `unique_links`, con sus dos extremos.
4. Devuelve el `ObjectModel` y la lista `omitted`.

**`unique_links`** hace falta porque el grafo puede tener el mismo enlace visto desde sus dos lados: `Library_1.books → Book_1` y
`Book_1.library → Library_1`. Los reconoce con una clave que no depende del lado: la asociación y el conjunto de los dos pares
(rol, objeto). En cambio, `A.spouse → B` y `B.spouse → A` son dos enlaces distintos, porque usan el mismo rol.

### `object_model_writer.py`: los archivos de `objectModels/`

[object_model_writer.py](src/python/deserializer/object_model_writer.py). El código Python lo genera BESSER; este archivo le agrega
lo que necesita el checker.

| Función | Qué hace |
|---|---|
| `ser_name(ser)` | nombre del `.ser` sin carpeta, paquete ni extensión: `paquete.Man.ser` → `Man` |
| `check_distinct_names(ser_files)` | error si dos `.ser` generarían archivos con el mismo nombre |
| `ObjectModelWriter.open` | escribe `model.py` |
| `ObjectModelWriter.write` | convierte el grafo con `build_object_model` y escribe `instance_<i>_<ser>.py` |
| `ObjectModelWriter._write_instance` | genera el código con BESSER y le agrega el docstring, `from model import *` y los comentarios |
| `ObjectModelWriter.summary` | informa la carpeta y cuántos valores se omitieron |
| `tree_docstring(graph)` | el árbol de la instancia, como docstring del archivo |
| `instance_comments(root, omitted)` | los comentarios finales: `# ROOT` y un `# OMITTED` por cada dato que falta |
| `omission_reason(value)` | el motivo que sigue a `# OMITTED`, en una línea: el error del getter o la clase Java del valor |

### `besser_path.py` y `errors.py`

- **`make_besser_importable()`** busca BESSER en `BESSER_HOME`, entre los paquetes instalados y en las carpetas superiores, en ese
  orden. Hay que llamarla antes de importar `besser`: por eso esos imports están dentro de las funciones.
- **`SerDumpError`** es el único error que se muestra al usuario. El código lanza la excepción y solo `main` decide cómo terminar.

## 4. Módulo `checker`

Carga los archivos de `objectModels/`, evalúa cada invariante con B-OCL y resume los resultados.

```
cli.main(argv)
 └─ run(carpeta)
     ├─ ModelLoader(carpeta)                     busca las instancias y carga model.py
     ├─ InstanceChecker(Bocl(), dominio)         toma los invariantes y detecta lo no soportado
     ├─ Report(...)
     ├─ por cada archivo:
     │   ├─ loader.load(archivo) -> Instance
     │   ├─ checker.check(instancia) -> [InvariantOutcome]
     │   │   ├─ Bocl.context_objects             ¿hay objetos de la clase?
     │   │   ├─ Bocl.parse                       OCL -> AST
     │   │   ├─ Bocl.evaluate                    resultado para toda la instancia
     │   │   └─ Bocl.evaluate_object             solo si no se cumple: qué objetos lo violan
     │   └─ report.add(instancia, resultados)
     ├─ report.write(results/)
     └─ report.summary.lines()                   el resumen, en pantalla
```

### `cli.py`

[cli.py](src/python/checker/cli.py). **`main(argv)`** lee el argumento y captura `SerDumpError`. Devuelve 0 aunque haya invariantes
violados, porque eso no es un error del programa. **`run(models_folder)`** es el bucle del esquema. Escribe el informe al final: si
algo falla antes, el informe anterior se conserva.

### `model_loader.py`: carga de los archivos

[model_loader.py](src/python/checker/model_loader.py).

| Función o clase | Qué hace |
|---|---|
| `InstanceFile` | un archivo todavía sin ejecutar: ruta, nombre del `.ser` y posición |
| `Instance` | una instancia cargada: nombre, `ObjectModel`, árbol y valores omitidos. `size` es su cantidad de objetos |
| `find_instance_files(folder)` | comprueba que estén la carpeta, `model.py` y al menos una instancia. Ordena por `.ser` y posición |
| `ModelLoader.__init__` | busca los archivos y carga el dominio |
| `ModelLoader._load_domain()` | importa `model.py` una sola vez y deja su carpeta en `sys.path` |
| `ModelLoader.load(file)` | ejecuta el archivo y toma `object_model`, el árbol (su docstring) y los `# OMITTED` |
| `marked_values(lines, mark)` | el texto que sigue a una marca: `# OMITTED x` → `x` |

El `from model import *` de cada instancia usa el `model.py` ya importado. Así, todas comparten las mismas clases.

### `bocl.py`: adaptador de B-OCL

[bocl.py](src/python/checker/bocl.py) es el único archivo que llama a B-OCL. No corrige sus resultados.

B-OCL recorre el árbol sintáctico (AST) del invariante por cada objeto de la clase de contexto, arma una expresión de Python con los
valores del objeto y la ejecuta con `eval`. Por ejemplo, `self.books->size() > 0` en una biblioteca con un libro se convierte en
`1 > 0`.

| Función | Qué hace |
|---|---|
| `Bocl.__init__` | importa BESSER y B-OCL. Si falta alguna dependencia, el error aparece antes de empezar |
| `Bocl.parse(constraint, domain, om)` | texto OCL → (AST, clase de contexto). Lanza `BOCLSyntaxError` si la sintaxis es inválida |
| `Bocl.context_objects(om, context_name)` | los objetos de la clase exacta, sin los de sus subclases |
| `Bocl.evaluate(ast, om, context_name)` | un solo resultado para todos los objetos de contexto, unidos con `and` |
| `Bocl.evaluate_object(ast, om, context_name, obj)` | el resultado de un solo objeto y la expresión evaluada, que se muestra en el informe |
| `object_name(obj)` | el `oid`. Lo lee de `name_`, porque `name` puede ser un atributo del modelo |
| `object_order(obj)` | clave para ordenar por clase y número: `Man_2` antes que `Man_10` |

### `outcomes.py`: los resultados

[outcomes.py](src/python/checker/outcomes.py) define los cuatro resultados (`PASS`, `VIOLATED`, `NOT_EVALUATED`, `NO_OBJECTS`) y:

- **`InvariantOutcome`**: el resultado de un invariante en una instancia, con los objetos que lo violan y las aclaraciones.
- **`instance_result(outcomes)`**: el resultado de toda la instancia. Gana `VIOLATED`, después `NOT EVALUATED` y, si no, `PASS`.

### `conformance.py`: evaluación de una instancia

[conformance.py](src/python/checker/conformance.py).

| Función | Qué hace |
|---|---|
| `InstanceChecker.__init__` | toma las restricciones del dominio que son invariantes (`inv`) y las ordena por nombre |
| `InstanceChecker._find_unsupported(constraint)` | qué operaciones del invariante no soporta B-OCL. Se calcula una vez por invariante |
| `InstanceChecker.check(instance)` | el resultado de cada invariante. Si faltan datos, todos dan `NOT EVALUATED` (abajo) |
| `InstanceChecker._check_invariant(constraint, object_model)` | evalúa un invariante (pasos abajo) |
| `InstanceChecker._find_violators(...)` | repite la evaluación objeto por objeto para saber cuáles lo violan |
| `describe_error(exc)` | tipo y mensaje del error. Los `SyntaxError` llevan un mensaje fijo, para que no cambie en cada ejecución |

**`_check_invariant`**:

1. Busca los objetos de contexto. Si no hay, el resultado es `NO OBJECTS`.
2. Parsea y evalúa el invariante. Si B-OCL lanza una excepción, el resultado es `NOT EVALUATED`, con el motivo.
3. Si se cumple, el resultado es `PASS`.
4. Si no, llama a `_find_violators` y el resultado es `VIOLATED`.

#### Datos que faltan en una instancia

`check` no llama a `_check_invariant` si la instancia tiene datos que faltan. El modelo de objetos no distingue entre "la biblioteca
no tiene libros" y "no se pudieron leer los libros": en los dos casos no hay enlaces, y B-OCL evaluaría `0 > 0`. Para no informar
una violación falsa, la marca `# OMITTED` lleva esa información desde la lectura hasta el informe:

| Paso | Función | Dato, si falla el getter de `books` |
|---|---|---|
| 1 | `SerDump.error` | `"books": {"error": "no existe el getter Library.getMissing()"}` |
| 2 | `graph_from_json` | `ReadError` en `links["books"]` |
| 3 | `build_object_model` | `Library_1` sin enlaces, y un `OmittedValue` en la lista `omitted` |
| 4 | `instance_comments` | `# OMITTED Library_1.books: getter failed: no existe el getter...` |
| 5 | `ModelLoader.load` | el texto que sigue a la marca, en `Instance.omitted` |
| 6 | `InstanceChecker.check` | `NOT EVALUATED` en todos los invariantes, con ese texto en `notes` |
| 7 | `Report._problem_lines` | el motivo, debajo de la instancia de ejemplo |

Un valor que B-UML no puede representar sigue el mismo camino, pero en los pasos 1 y 2 llega como `OpaqueValue`. Un `null` no se
marca, porque no es un dato que falta.

No se evalúa ningún invariante, ni siquiera los que no usan el dato que falta. Es una decisión para mantener el código simple:
distinguirlos exigiría analizar qué atributos y roles usa cada expresión.

### `unsupported.py`: operaciones que B-OCL no soporta

[unsupported.py](src/python/checker/unsupported.py). B-OCL ignora sin avisar las operaciones que no conoce, pero estas sí quedan en
el AST. Este archivo lo recorre y las busca. No cambia los resultados: solo genera la advertencia.

| Función | Qué hace |
|---|---|
| `unsupported_operations(ast, expression)` | función principal: la lista de problemas, sin repetir |
| `_find(node, in_iterator)` | recorre el AST y elige la función que corresponde a cada tipo de nodo |
| `_find_in_iterator(...)` | `closure`, `collect`, `select` sin `size()`, iteradores anidados o con varias variables |
| `_find_in_operation(...)` | comparaciones, `xor`, `oclIsTypeOf` y las operaciones desconocidas |
| `_find_in_size(...)` | `size()` sobre un atributo, `allInstances()` o una navegación encadenada |
| `_find_in_operand(operand)` | los lados de una comparación: `null`, objetos, fechas y literales |
| `_uses_self_in_iterator(expression)` | busca `self` dentro de un iterador. Usa el texto, porque en el AST no se distingue |
| `_kind(node)` | el nombre de la clase del nodo: permite reconocerlo sin importar BESSER |
| `_is_all_instances(node)` | si el nodo es `allInstances()` |
| `_is_class(node_type)` | si el tipo es una clase del modelo |

Un ejemplo de por qué hace falta: para `self.title.size() > 0` con el título `Ficciones`, B-OCL evalúa `11 > 0`. El título tiene 9
letras, pero B-OCL cuenta también las comillas. Con un título vacío daría `2 > 0`, un `PASS` falso.

### `summary.py` y `report.py`: el informe

[summary.py](src/python/checker/summary.py) cuenta los resultados, sin guardar las instancias:

| Método de `Summary` | Qué hace |
|---|---|
| `add(outcomes)` | suma los resultados de una instancia, por invariante y en total |
| `total` | cuántas instancias se contaron |
| `lines()` | el resumen completo, que se usa en pantalla y en el informe |
| `_table()` | una fila por invariante, con `*` si usa algo que B-OCL no soporta |
| `_totals()` | cuántas instancias quedaron en cada estado |
| `_unsupported_warning()` | la advertencia al pie de la tabla |

[report.py](src/python/checker/report.py) arma `conformance_report.txt`:

| Método de `Report` | Qué hace |
|---|---|
| `add(instance, outcomes)` | pasa los resultados a `Summary` y guarda la instancia como ejemplo si es la más chica con ese problema |
| `write(folder)` | escribe el archivo y devuelve su ruta |
| `lines()` | el informe completo: encabezado, resumen y problemas |
| `_problem_lines(invariant, result)` | un problema: cantidad de instancias, expresión OCL, ejemplo y objetos que lo violan |

## 5. Cómo hacer cambios frecuentes

| Cambio | Dónde |
|---|---|
| Otra regla para los nombres de los getters | `getter_name`, en `abstraction_function.py` |
| Un dato nuevo en la función de abstracción | `class_abstraction`, y para leerlo, `AttributeSpec` o `AssociationSpec` y `abstraction_from_json` |
| Soportar otro tipo de Java, p. ej. `BigDecimal` | `value` en `SerDump.java` y `decode_value`; si no es un tipo básico de Python, también `format_value` y `buml_value` |
| Una salida nueva del deserializador | una clase que implemente `ObjectGraphWriter`, agregada en `build_writers`. Si escribe en una subcarpeta, también `GENERATED_FILES` |
| El formato de `instance_*.py` | `object_model_writer.py` y `ModelLoader.load`, que lo lee |
| Actualizar B-OCL | revisar las reglas de `unsupported.py` y que `bocl.py` siga usando métodos que existen en `Evaluator` |
| El formato del informe | `report.py` o `summary.py`, y las funciones que lo leen en `test/python/checker/checker_support.py` |

Cómo ejecutar los tests y qué fallos son esperados está en la [sección 7 del README](README.md#7-tests).

## 6. Limitaciones del código

Los errores propios de B-OCL están en el [README](README.md#errores-conocidos-de-b-ocl). Estas limitaciones son de los módulos:

- **Un objeto de una clase desconocida no se informa al checker.** Si un objeto enlazado es de una clase que no está en la función de
  abstracción, se omite con sus enlaces y no se anota con `# OMITTED`. Solo hay un aviso por stderr y un `(?)` en el árbol. El
  resultado de un invariante que use ese enlace puede ser falso.
- **Enlaces de un solo lado.** Si en Java solo un objeto conoce al otro, el modelo de BESSER muestra igual los dos sentidos. El árbol
  muestra lo que tiene Java.
- **Invariantes con el mismo nombre.** `checker` los identifica por nombre, así que sus resultados se sumarían juntos.
- **Un solo `ModelLoader` por proceso.** `model.py` se importa con el nombre `model`. Para cargar otra carpeta hay que quitarlo antes
  de `sys.modules`, como hace `unload_model` en los tests.
- **Recursión.** `_add_object` es recursiva: una cadena muy larga de objetos enlazados supera el límite de Python.
- **Los archivos `.py` se ejecutan.** Tanto los modelos como las instancias se cargan ejecutándolos. Hay que usar solo archivos
  confiables.
- **Dos búsquedas de BESSER.** `abstraction` y `deserializer` tienen cada uno la suya, y solo la segunda busca en las carpetas
  superiores. Además, si un archivo define varios modelos, `load_model` toma el primero y `load_domain_model` da error.
- **Código sin uso.** Ninguna función usa `AssociationSpec.many`. Su docstring dice que la usa el `.txt`, pero ya no es así.
