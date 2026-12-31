# Readme - Función de Abstracción - Deserializador - Checker


- **Función de abstracción (`abstraction`).** Vincula el modelo con el código Java. A partir del diagrama de
  clases B-UML, genera un archivo JSON que indica qué getter de Java devuelve cada atributo y cada rol del modelo.
- **Deserializador (`deserializer`).** Lee los objetos Java que BEAPI guardó en archivos `.ser`, usando la función
  de abstracción para saber qué getters llamar. Con ellos genera un texto legible y un modelo de objetos de BESSER por
  instancia.
- **Checker (`checker`).** Evalúa con B-OCL los invariantes del modelo en cada una de esas instancias.

Se usan en ese orden, porque cada uno necesita los archivos que genera el anterior:

```
modelo.py ──> abstraction ──> modelo.abstraction.json ──┐
                                                        ├──> deserializer ──> texto y modelos de objetos ──> checker ──> resultados
objetos .ser + clases .class ───────────────────────────┘
```

Contenido: [Requisitos](#1-requisitos) · [Configuración](#2-configuración) ·
[Función de abstracción](#3-módulo-abstraction) · [Deserializador](#4-módulo-deserializer) ·
[Checker](#5-módulo-checker) · [Problemas frecuentes](#6-problemas-frecuentes) · [Tests](#7-tests) ·
[Estructura del proyecto](#8-estructura-del-proyecto)

## 1. Requisitos

| Requisito | `abstraction` | `deserializer` | `checker` | Tests |
|---|---|---|---|---|
| Python 3 (probado con 3.12) | sí | sí | sí | sí |
| BESSER, con su entorno virtual (probado con 9.0.0) | sí | sí | sí | todos menos los de `prompts` |
| B-OCL (`bocl`, probado con 1.0.1) | no | no | sí | no |
| JDK 8 o posterior (`java` y `javac`) | no | sí | no | solo los de `deserializer` |
| [`anytree`](https://anytree.readthedocs.io) (probado con 2.13.0) | no | sí | sí | solo los de `deserializer` |
| `pytest` | no | no | no | sí |
| [`jmespath`](https://jmespath.org) | no | no | no | solo los de `abstraction` |

Archivos de entrada:

| Archivo | Cómo se obtiene | Lo usa |
|---|---|---|
| modelo B-UML (`.py`) | exportado del editor web de BESSER | `abstraction` y `deserializer` |
| función de abstracción (`.json`) | con el módulo `abstraction` o con un LLM (sección 3) | `deserializer` |
| `.ser`, o una carpeta con varios | los escribe BEAPI | `deserializer` |
| `.class` del modelo Java | compilando el código Java del modelo | `deserializer` |

Los `.class` deben ser los mismos con los que se generaron los `.ser`.

## 2. Configuración

Una vez por terminal, desde la raíz de este proyecto:

```bash
export BESSER_HOME=/ruta/a/BESSER
source $BESSER_HOME/venv/bin/activate
export PYTHONPATH=src/python
```

`BESSER_HOME` es la raíz del repositorio BESSER. No hace falta definirla si BESSER está instalado como paquete.

La primera vez, instalar en ese entorno `anytree`, que usan el deserializador y el checker, y las dependencias de los tests:

```bash
pip install anytree pytest jmespath
```

Todos los comandos que siguen se ejecutan desde la raíz, con esta configuración. Los ejemplos usan el caso
`genealogyId`, incluido en `examples/`.

## 3. Módulo `abstraction`

La función de abstracción es un archivo JSON. Se puede generar de dos maneras, y las dos dan el mismo formato:

| | [3.1 Con el módulo](#31-generarla-con-el-módulo) | [3.2 Con un LLM](#32-generarla-con-un-llm) |
|---|---|---|
| Entrada | modelo B-UML | modelo B-UML y código Java (`.java`) |
| Nombre de los getters | supone `get<Nombre>` | los busca en el código Java |
| Resultado | siempre el mismo | puede variar: hay que revisarlo |
| Cuándo usarla | el código Java sigue la convención `get<Nombre>` | los getters tienen otros nombres, p. ej. `isPaid()` |

El formato del JSON está documentado al principio de
[abstraction_function.py](src/python/abstraction/abstraction_function.py).

### 3.1 Generarla con el módulo

```bash
python -m abstraction MODELO.py [-f ARCHIVO]
```

`MODELO.py` es un archivo B-UML que define un `DomainModel`.

| Opción | Resultado |
|---|---|
| sin `-f` | escribe `<modelo>.abstraction.json` en el directorio actual |
| `-f`, `--file ARCHIVO` | escribe en `ARCHIVO` |
| `-f -` | muestra el resultado en pantalla |
| `-h`, `--help` | muestra la ayuda |

Ejemplo:

```bash
python -m abstraction examples/genealogyId/genealogyId.py -f -
```

El módulo no mira el código Java, así que no comprueba que los getters existan.

### 3.2 Generarla con un LLM

El prompt [abstraction_prompt.md](prompts/abstraction_prompt.md) le pide a un LLM que genere el mismo JSON. El modelo
decide las clases, los atributos y los roles; el código Java decide qué getter lee cada uno.

**Paso 1.** Armar el prompt completo con el script [build_prompt.py](prompts/build_prompt.py), que inserta en el
prompt el modelo y el código Java:

```bash
python prompts/build_prompt.py MODELO.py CARPETA_JAVA [-f ARCHIVO]
```

| Argumento | Significado |
|---|---|
| `MODELO.py` | modelo B-UML |
| `CARPETA_JAVA` | carpeta con los `.java` del modelo; se incluyen todos, pero no los de sus subcarpetas |
| `-f`, `--file ARCHIVO` | archivo de salida; por defecto, `prompt_completo.txt` en el directorio actual. Con `-f -` se muestra en pantalla |
| `-h`, `--help` | muestra la ayuda |

Ejemplo:

```bash
python prompts/build_prompt.py examples/genealogyId/genealogyId.py examples/genealogyId/java_class
```

El script no necesita BESSER ni un JDK.

**Paso 2.** Enviar el contenido de `prompt_completo.txt` al LLM y guardar su respuesta, que es solo el JSON, en
`llm.abstraction.json`.

**Paso 3.** Revisar el resultado. El primer comando comprueba que sea un JSON válido y el segundo muestra las
diferencias con lo que genera el módulo:

```bash
python -m json.tool llm.abstraction.json > /dev/null && echo "JSON válido"
python -m abstraction examples/genealogyId/genealogyId.py -f - | diff - llm.abstraction.json && echo "igual al módulo"
```

Cómo interpretar las diferencias:

- **En `getter` o `implemented_by` (el archivo Java de cada clase): son esperables.** El módulo supone los nombres y
  el LLM los busca en el código. Por ejemplo, para el atributo `paid` el módulo escribe `getPaid`, y el LLM
  `isPaid` si ese es el método que existe.
- **En cualquier otro dato: es un error del LLM.** Clases, atributos, roles y multiplicidades salen del modelo, que
  es el mismo en los dos casos.
- **Un `null`:** el LLM no encontró un getter o un archivo válido. Si es un getter, hay que agregarlo al código Java
  o corregir el JSON; si no, el deserializador no puede leer ese dato.

Además, hay que comprobar que cada getter exista en el código y devuelva el dato correcto: el LLM puede equivocarse.

El archivo se usa igual que el del módulo, con la opción `-a` del deserializador.

## 4. Módulo `deserializer`

```bash
python -m deserializer SER -a ABSTRACCION.json --model MODELO.py [-o CARPETA] [opciones]
```

`SER` es un archivo `.ser` o una carpeta con varios, y va sin opción. Una *instancia* es un objeto raíz del `.ser`
con todo lo que se alcanza desde él.

Ejemplo:

```bash
python -m deserializer examples/genealogyId/serializedObjects \
    -a examples/genealogyId/genealogyId.abstraction.json \
    --model examples/genealogyId/genealogyId.py \
    -o examples/genealogyId/output
```

Siempre escribe todas las instancias, en dos formatos:

```
output/
├── instances_objects.txt     cada instancia, dibujada como un árbol
└── objectModels/
    ├── model.py              el modelo de clases con sus invariantes, una sola vez
    ├── instance_1_Man.py     un modelo de objetos de BESSER por instancia
    └── ...
```

Cada ejecución reemplaza la anterior: borra los `instance_*.py` de `objectModels/` y los `result_*.txt` de `results/`,
que son los resultados del checker. Los demás archivos de la carpeta se conservan.

### Opciones

| Opción | Significado |
|---|---|
| `-h`, `--help` | mostrar la ayuda |
| `-a`, `--abstraction ARCHIVO` | función de abstracción (obligatoria) |
| `--model MODELO.py` | modelo de clases B-UML (obligatorio) |
| `-cp`, `--classpath CARPETA` | los `.class`; por defecto, `bin/` junto al `.ser` o junto a la carpeta |
| `-o`, `--output CARPETA` | carpeta de salida; si no existe, se crea. Por defecto, `output/` en la carpeta actual |
| `--java-home CARPETA` | JDK a usar; por defecto, `JAVA_HOME` o el del `PATH` |

### Clases Java

Los `.class` se buscan en una carpeta `bin/` junto al `.ser`, o junto a la carpeta si se leen varios. Si están en
otro lugar, se indican con `-cp`. Para compilarlos:

```bash
javac -d examples/genealogyId/bin examples/genealogyId/java_class/*.java
```

### Texto: `instances_objects.txt`

Cada instancia se dibuja como un árbol, al estilo del comando `tree`: empieza en el objeto raíz y cada rama lleva el
nombre del rol. Los roles sin enlaces no se dibujan.

```
## Instancia 3  (Adam.ser #3, raíz Adam_1, 2 objetos)
Adam_1 (id=0)
└── parents: Eve_1 (id=1)
```

Cada objeto se dibuja completo una sola vez. Si vuelve a aparecer, la rama se corta y se indica por qué:

- `(ciclo)`: el objeto está más arriba en la misma rama;
- `(ya mostrado)`: el objeto está dibujado en otra rama.

```
## Instancia 1507  (Man.ser #161, raíz Adam_1, 4 objetos)
Adam_1 (id=0)
├── parents: Adam_2 (id=0)
│   └── spouse: Adam_4 (id=0)
│       └── spouse: Adam_2 (ciclo)
└── spouse: Adam_3 (id=0)
    └── spouse: Adam_1 (ciclo)
```

### Modelos de objetos de BESSER: `objectModels/`

Cada archivo se llama `instance_<i>_<nombre del .ser>.py`, donde `<i>` es la posición de la instancia dentro de su
`.ser`. Tiene solo los objetos: las clases y los invariantes están en `model.py`, que importa en la primera línea. Por
eso los archivos deben quedar juntos.

La instancia del primer ejemplo de texto, en `instance_3_Adam.py`:

```python
from model import *
from besser.BUML.metamodel.object import ObjectModel
import datetime

################
# OBJECT MODEL #
################
adam_1_obj = Adam("Adam_1").attributes(id=0).build()
eve_1_obj = Eve("Eve_1").attributes(id=1).build()

eve_1_obj.children = adam_1_obj

# Object Model instance
object_model: ObjectModel = ObjectModel(
    name="instance_3_Adam",
    objects={adam_1_obj, eve_1_obj}
)

# ROOT Adam_1
```

El enlace aparece como `children` y no como `parents` porque en BESSER se recorre en los dos sentidos.

**Enlaces de un solo lado.** Si una asociación es navegable en los dos sentidos, puede pasar que en Java un objeto tenga al
otro y no al revés. El modelo de BESSER muestra igual los dos sentidos, y por ahora el deserializador no lo advierte. El
texto sí muestra solo lo que tiene Java.

Al final, `# ROOT` indica el objeto raíz de la instancia. Si B-UML no puede representar un valor, se omite y queda
anotado con `# OMITTED`. El checker usa los dos datos.

## 5. Módulo `checker`

Evalúa con B-OCL, el evaluador de OCL de BESSER, los invariantes del modelo en cada instancia que escribió el
deserializador. Levanta `model.py` junto a cada instancia, así que no necesita los `.ser`, la función de abstracción ni
Java.

```bash
python -m checker [CARPETA]
```

`CARPETA` es la carpeta `objectModels`; por defecto, `output/objectModels`. Ejemplo, después de ejecutar el
deserializador:

```bash
python -m checker examples/genealogyId/output/objectModels
```

Escribe un archivo por instancia en `results/`, junto a `objectModels/`, y borra los resultados anteriores. El de
`instance_3_Man.py` es `result_Man_instance_3.txt`. Este es su comienzo:

```
Instance: instance_3_Man
Result:   VIOLATED
Warning:  1 of 16 invariants use operations that B-OCL does not support (see each one)

Objects:
Adam_1 (id=0)
└── parents: Adam_2 (id=0)

Invariants:

[1] Adam_inv_15_1: PASS
    context Adam inv Adam_inv_15_1 : self.id=0

[2] Eve_inv_16_1: NO OBJECTS
    context Eve inv Eve_inv_16_1 : self.id=1

[3] adam_has_no_parents: VIOLATED
    context Adam inv adam_has_no_parents: self.parents->size()=0
    Adam_1 violates it   (B-OCL evaluated: 1 == 0)
    Adam_2 violates it   (B-OCL evaluated: 1 == 0)
```

Los objetos se dibujan con el mismo formato que en `instances_objects.txt`. Puede cambiar el orden de las ramas de un mismo rol,
porque BESSER no guarda el orden de los enlaces.

| Resultado | Significado |
|---|---|
| `PASS` | el invariante se cumple |
| `VIOLATED` | no se cumple; se indica qué objetos lo violan |
| `NOT EVALUATED` | B-OCL no pudo evaluarlo, así que no se sabe si se cumple. No cuenta como violación |
| `NO OBJECTS` | la instancia no tiene objetos de esa clase exacta, así que B-OCL no tiene nada que evaluar |

El `Result` de la instancia es el peor de sus invariantes.

### Operaciones que B-OCL no soporta

B-OCL no avisa cuando no soporta una operación: la ignora. A veces eso termina en `NOT EVALUATED`, pero otras da un `PASS`
o un `VIOLATED` falso. El checker analiza cada invariante y lo advierte en el archivo:

```
[11] one_adam: NOT EVALUATED
    context Adam inv one_adam: Adam::allInstances()->size() = 1
    Error while evaluating the constraint (B-OCL):
    SyntaxError: B-OCL generated an invalid Python expression
    Warning: B-OCL does not support: allInstances()->size().
```

Con B-OCL 1.0.1, detecta:

- `closure`, `collect`, `isEmpty`, `notEmpty`, `includes`, `excludes`, `union`, `intersection`, `sum`, `first`, `last`,
  `asSet`, `oclIsKindOf`, `oclAsType`, `matches`, `xor` y cualquier otra operación que B-OCL no conozca;
- `oclIsTypeOf` sobre objetos, `allInstances()->size()`, `size()` sobre un atributo y `select` o `reject` sin `size()`;
- `size()` o un iterador sobre una navegación encadenada, como `self.spouse.parents->size()`;
- iteradores con más de una variable, uno dentro de otro, o que nombran a `self`;
- comparaciones de objetos, fechas, `null` y literales de enumeración.

Las reglas están en [unsupported.py](src/python/checker/unsupported.py). Si se actualiza B-OCL, hay que revisarlas.

`forAll` sobre una colección vacía es un caso aparte: debería cumplirse, pero B-OCL lo da por falso y el checker no lo
advierte.

### Errores conocidos de B-OCL

El checker da los mismos resultados que B-OCL, sin corregirlos. Con B-OCL 1.0.1 hay que tener en cuenta dos errores, que
el checker no advierte:

- **Herencia:** un invariante se evalúa solo en los objetos de la clase exacta. En `genealogyId`, los de `Person` no se
  evalúan en ningún `Man`, `Woman`, `Adam` ni `Eve`, y siempre dan `NO OBJECTS`.
- **Asociaciones de una clase consigo misma:** al navegar un rol, el objeto puede aparecer entre sus propios enlazados. En
  el ejemplo de arriba, `Adam_2` no tiene padres, pero B-OCL cuenta uno.

Están descriptos, con un ejemplo para reproducirlos, en la sección 7 de [memoria.txt](memoria.txt).

### Resumen en pantalla

Al terminar, muestra una tabla con cuántas instancias dieron cada resultado, por invariante, y qué operaciones no soporta
B-OCL. Evaluar las 6730 instancias de `genealogyId` tarda entre 10 y 25 segundos, según la computadora.

El checker ejecuta los `.py` de la carpeta: usarlo solo con archivos generados por el deserializador.

## 6. Problemas frecuentes

| Mensaje o síntoma | Solución |
|---|---|
| `No module named abstraction`, `deserializer` o `checker` | ejecutar desde la raíz del proyecto, con `PYTHONPATH=src/python` |
| `No module named 'anytree'` | instalarla en el entorno virtual: `pip install anytree` |
| `falta model.py` o `no existe la carpeta` en el checker | ejecutar antes el deserializador e indicar su carpeta `objectModels` |
| `no se encuentra BESSER` | activar el entorno virtual de BESSER y definir `BESSER_HOME` |
| `no se encuentra java` o `javac` | instalar un JDK o usar `--java-home` |
| `no existe .../bin` | indicar con `-cp` la carpeta de los `.class` |
| `the following arguments are required: ser` | indicar el `.ser` sin opción, no con `-o` |
| `no se puede preparar la carpeta de salida` | `-o` debe ser una carpeta, no un archivo, y tener permiso de escritura |
| `valores no se pueden representar en B-UML` | se omiten del modelo de objetos, p. ej. una fecha de año menor que 1 |

## 7. Tests

Todos:

```bash
python -m pytest test/python -v
```

De una sola carpeta o archivo:

```bash
python -m pytest test/python/abstraction -v
python -m pytest test/python/deserializer -v
python -m pytest test/python/prompts -v
python -m pytest test/python/abstraction/test_genealogyId.py -v
```

### Tests de `abstraction`

Comparan el JSON generado para varios modelos con el esperado. Si falta BESSER, se omiten.

### Tests de `deserializer`

Leen archivos `.ser` y comprueban los objetos obtenidos: el objeto raíz, los nombres, las clases, los atributos y los
enlaces. Para ejecutar los de un solo caso:

```bash
python -m pytest test/python/deserializer -k genealogyID -v
python -m pytest test/python/deserializer -k library_with_ocl -v
```

| Caso | Tests | Resultado |
|---|---|---|
| `genealogyId` | 20 | pasan todos |
| `library_with_ocl` | 12 | 4 pasan y 8 son fallos esperados (`xfailed`) |

Hay un archivo por `.ser` y un test por instancia, con el patrón AAA (Arrange, Act, Assert). El docstring de cada test
dibuja los objetos que se serializaron.

**Fallos esperados.** El código Java de `library_with_ocl` no actualiza los dos extremos de una asociación, y el modelo de
BESSER siempre muestra los dos ([enlaces de un solo lado](#modelos-de-objetos-de-besser-objectmodels)). Los tests comparan con
los enlaces que tiene Java, y el docstring de cada uno indica cuáles faltan. Con `-rx` en lugar de `-v`, pytest muestra el
motivo de cada fallo esperado. Si alguno llega a pasar, pytest da error: hay que quitarle la marca `one_sided_links`.

**Agregar un caso.** Crear la carpeta `test/python/deserializer/models/<caso>/` con `<caso>.py` (el modelo), un solo `.json`
(la función de abstracción), los `.class` y los `.ser`.

### Tests de `prompts`

Comprueban que el prompt completo contenga el modelo y todos los `.java`. No necesitan BESSER ni el JDK.

## 8. Estructura del proyecto

```
src/python/        código de los tres módulos
test/python/       tests, con una carpeta por módulo y otra para prompts/
examples/          casos de ejemplo
docs/              informe de deserializer y checker, y registro de interacciones
prompts/           prompt para generar la función de abstracción con un LLM y script que lo completa
```

### Código y tests

| Módulo | Código | Tests |
|---|---|---|
| `abstraction` | `src/python/abstraction/` | `test/python/abstraction/`; los modelos que usan están en `models/` |
| `deserializer` | `src/python/deserializer/` | `test/python/deserializer/`; en `models/<caso>/` están los archivos de cada caso, en `deserializer_support.py`, las funciones comunes, y en `library_objects.py`, los datos esperados de `library_with_ocl` |
| `checker` | `src/python/checker/` | por ahora no tiene |

El script `prompts/build_prompt.py` tiene sus tests en `test/python/prompts/`.

En los tres módulos, `__main__.py` es el punto de entrada. En `deserializer`, `SerDump.java` es el programa que lee
los `.ser` en la JVM. El funcionamiento interno de `deserializer` y `checker` está en [docs/informe.txt](docs/informe.txt).

### Ejemplos

`examples/` tiene una carpeta por caso:

| Caso | Modelo | Archivos `.ser` en `examples/` |
|---|---|---|
| `genealogyId` | personas, con padres y cónyuge; cada persona tiene un `id` | sí |
| `genealogy` | las mismas clases, sin el atributo `id` y con algunos invariantes distintos | no |
| `booking` | reservas de un hotel | no |
| `library_with_ocl` | bibliotecas, con libros y autores | no; hay algunos de prueba en `test/python/deserializer/models/` |

Los cuatro modelos incluyen restricciones OCL. Todas las carpetas se ordenan igual:

```
examples/<caso>/
├── <caso>.py                              modelo B-UML
├── java_class/                            código Java de las clases del modelo
└── abstraction/
    ├── from_abstract_function_generated/  función de abstracción generada con el módulo abstraction
    └── LLM_generated/                     para las generadas con un LLM (hoy, vacía)
```

`genealogyId` es el único caso de `examples/` que trae los `.ser` y los `.class`, necesarios para ejecutar el deserializador.
Tiene además:

```
examples/genealogyId/
├── serializedObjects/                     los .ser que escribió BEAPI, uno por clase
├── bin/                                   los .class compilados
├── conformance_reference/                 resultados de los invariantes con la herencia y los roles corregidos; ya no coinciden con los del checker
├── genealogyId.abstraction.json           función de abstracción que usan los comandos de este README
├── abstraction_genealogyId_LLM_*.json     funciones de abstracción generadas con distintos LLM
├── output/                                lo que generan el deserializador y el checker; no está en git
└── genealogyId.json                       el modelo en el formato JSON del editor; no lo usa ningún módulo
```