# Readme - Función de Abstracción - Deserializador


- **Función de abstracción (`abstraction`).** Vincula el modelo con el código Java. A partir del diagrama de
  clases B-UML, genera un archivo JSON que indica qué getter de Java devuelve cada atributo y cada rol del modelo.
- **Deserializador (`deserializer`).** Lee los objetos Java que BEAPI guardó en archivos `.ser`, usando la función
  de abstracción para saber qué getters llamar. Con ellos genera modelos de objetos de BESSER, un
  texto legible o un informe de los invariantes OCL.

Se usan en ese orden, porque el deserializador necesita el archivo que genera el primero:

```
modelo.py ──> abstraction ──> modelo.abstraction.json ──┐
                                                        ├──> deserializer ──> modelos, texto, informe
objetos .ser + clases .class ───────────────────────────┘
```

Contenido: [Requisitos](#1-requisitos) · [Configuración](#2-configuración) ·
[Función de abstracción](#3-módulo-abstraction) · [Deserializador](#4-módulo-deserializer) ·
[Problemas frecuentes](#5-problemas-frecuentes) · [Tests](#6-tests) · [Estructura del proyecto](#7-estructura-del-proyecto)

## 1. Requisitos

| Requisito | `abstraction` | `deserializer` | Tests |
|---|---|---|---|
| Python 3 (probado con 3.12) | sí | sí | sí |
| BESSER, con su entorno virtual (probado con 9.0.0) | sí | solo para `--buml-project` y `--conformance` | sí |
| JDK 8 o posterior (`java` y `javac`) | no | sí | no |
| [`anytree`](https://anytree.readthedocs.io) (probado con 2.13.0) | no | sí | no |
| `pytest` | no | no | sí |
| [`jmespath`](https://jmespath.org) | no | no | solo los de `abstraction` |

Archivos de entrada:

| Archivo | Cómo se obtiene | Lo usa |
|---|---|---|
| modelo B-UML (`.py`) | exportado del editor web de BESSER | `abstraction`; `deserializer` con `--buml-project` o `--conformance` |
| función de abstracción (`.json`) | con el módulo `abstraction` | `deserializer` |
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

La primera vez, instalar en ese entorno `anytree`, que usa el deserializador, y las dependencias de los tests:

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
python -m deserializer SER -a ABSTRACCION.json [opciones]
```

`SER` es un archivo `.ser` o una carpeta con varios, y va sin opción. Una *instancia* es un objeto raíz del `.ser`
con todo lo que se alcanza desde él.

Hay tres salidas. Se pueden pedir juntas en un mismo comando, y el `.ser` se lee una sola vez:

| Salida | Opción | Archivo |
|---|---|---|
| texto | por defecto; se quita con `--no-txt` | `<ser>.txt`, o el de `-o` |
| modelos de objetos de BESSER | `--buml-project` | `model.py` y un `instance_<i>_<nombre del .ser>.py` por instancia |
| informe de invariantes OCL | `--conformance` | `<salida>_conformance.txt` |

### Clases Java

Los `.class` se buscan en una carpeta `bin/` junto al `.ser`, o junto a la carpeta si se leen varios. Si están en
otro lugar, se indican con `-cp`. Para compilarlos:

```bash
javac -d examples/genealogyId/bin examples/genealogyId/java_class/*.java
```

### Texto

```bash
python -m deserializer examples/genealogyId/serializedObjects \
    -a examples/genealogyId/genealogyId.abstraction.json -o salida.txt
```

Con una carpeta se leen todos los `.ser` de clases del modelo. Cada instancia se dibuja como un árbol, al estilo del
comando `tree`: empieza en el objeto raíz y cada rama lleva el nombre del rol. Los roles sin enlaces no se dibujan.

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

### Modelos de objetos de BESSER

```bash
python -m deserializer examples/genealogyId/serializedObjects/Man.ser \
    -cp examples/genealogyId/bin \
    -a examples/genealogyId/genealogyId.abstraction.json \
    --buml-project --model examples/genealogyId/genealogyId.py \
    --buml-project-output salida --no-txt --max 5
```

Escribe en `salida/`:

- `model.py`: el modelo de clases con sus invariantes, una sola vez;
- `instance_1_Man.py`, `instance_2_Man.py`, ...: un modelo de objetos por instancia. El número es la posición de la
  instancia dentro de su `.ser`.

Cada instancia tiene solo sus objetos e importa las clases de `model.py`, así que los archivos deben quedar juntos.
Por ejemplo, `instance_3_Man.py`:

```python
from model import *
from besser.BUML.metamodel.object import ObjectModel
import datetime

################
# OBJECT MODEL #
################
adam_1_obj = Adam("Adam_1").attributes(id=0).build()
adam_2_obj = Adam("Adam_2").attributes(id=0).build()

adam_2_obj.children = adam_1_obj

# Object Model instance
object_model: ObjectModel = ObjectModel(
    name="instance_3_Man",
    objects={adam_1_obj, adam_2_obj}
)
```

Si B-UML no puede representar un valor, se omite y queda anotado al final del archivo con `# OMITTED`.

Con una carpeta en lugar de `Man.ser` se escriben las instancias de todos sus `.ser`. Ahí `--max` cuenta las
instancias en total, no por archivo.

### Informe de invariantes OCL

```bash
python -m deserializer examples/genealogyId/serializedObjects \
    -a examples/genealogyId/genealogyId.abstraction.json --max 60 -o salida.txt \
    --model examples/genealogyId/genealogyId.py --conformance
```

Escribe `salida.txt` y `salida_conformance.txt`, con el resultado de cada invariante del modelo y los objetos que
lo violan. Con `--no-txt` se escribe solo el informe. `NOT EVALUATED` significa que B-OCL, el evaluador de OCL de
BESSER, no pudo evaluar el invariante; no significa que se viole.

### Opciones

| Opción | Significado |
|---|---|
| `-h`, `--help` | mostrar la ayuda |
| `-a`, `--abstraction ARCHIVO` | función de abstracción (obligatoria) |
| `-cp`, `--classpath CARPETA` | los `.class`; por defecto, `bin/` junto al `.ser` o junto a la carpeta |
| `-o`, `--output ARCHIVO` | archivo de texto; por defecto, `<ser>.txt` o `<carpeta>.txt`. Su carpeta debe existir |
| `--no-txt` | no escribir el texto (con `--buml-project` o `--conformance`) |
| `--max N` | solo las primeras N instancias, en total |
| `--java-home CARPETA` | JDK a usar; por defecto, `JAVA_HOME` o el del `PATH` |
| `--model MODELO.py` | modelo B-UML; obligatorio con `--buml-project` y `--conformance` |
| `--buml-project` | escribir `model.py` y un modelo de objetos de BESSER por instancia |
| `--buml-project-output CARPETA` | carpeta de esos modelos; si no existe, se crea. Por defecto, la de los `.ser` |
| `--conformance` | escribir el informe de invariantes, `<salida>_conformance.txt`; `<salida>` es el nombre de `-o` sin extensión |
| `--conformance-groups N` | grupos de objetos que se muestran por invariante violado (10; `0` = todos) |


## 4. Problemas frecuentes

| Mensaje o síntoma | Solución |
|---|---|
| `No module named abstraction` o `deserializer` | ejecutar desde la raíz del proyecto, con `PYTHONPATH=src/python` |
| `No module named 'anytree'` | instalarla en el entorno virtual: `pip install anytree` |
| `no se encuentra BESSER` | activar el entorno virtual de BESSER y definir `BESSER_HOME` |
| `no se encuentra java` o `javac` | instalar un JDK o usar `--java-home` |
| `no existe .../bin` | indicar con `-cp` la carpeta de los `.class` |
| `the following arguments are required: ser` | indicar el `.ser` sin opción, no con `-o` |
| `FileNotFoundError` al usar `-o` | crear antes la carpeta de salida |
| `valores no se pueden representar en B-UML` | se omiten del modelo de objetos, p. ej. una fecha de año menor que 1 |

## 5. Tests

Todos:

```bash
python -m pytest test/python -v
```

De una sola carpeta o archivo:

```bash
python -m pytest test/python/abstraction -v
python -m pytest test/python/prompts -v
python -m pytest test/python/abstraction/test_genealogyId.py -v
```

- **`abstraction`:** comparan el JSON generado para varios modelos con el esperado. Si falta BESSER, se omiten.
- **`prompts`:** comprueban que el prompt completo contenga el modelo y todos los `.java`.

## 6. Estructura del proyecto

```
src/python/        código de los dos módulos
test/python/       tests, con una carpeta por módulo y otra para prompts/
examples/          casos de ejemplo
prompts/           prompt para generar la función de abstracción con un LLM y script que lo completa
```

### Código y tests

| Módulo | Código | Tests |
|---|---|---|
| `abstraction` | `src/python/abstraction/` | `test/python/abstraction/`; los modelos que usan están en `models/` |
| `deserializer` | `src/python/deserializer/` | por ahora no tiene |

El script `prompts/build_prompt.py` tiene sus tests en `test/python/prompts/`.

En los dos módulos, `__main__.py` es el punto de entrada. En `deserializer`, `SerDump.java` es el programa que lee
los `.ser` en la JVM. Su funcionamiento interno está en [docs/informe.txt](docs/informe.txt).

### Ejemplos

`examples/` tiene una carpeta por caso:

| Caso | Modelo | Archivos `.ser` |
|---|---|---|
| `genealogyId` | personas, con padres y cónyuge; cada persona tiene un `id` | sí |
| `genealogy` | las mismas clases, sin el atributo `id` y con algunos invariantes distintos | no |
| `booking` | reservas de un hotel | no |
| `library_with_ocl` | biblioteca con libros y autores | no |

Los cuatro modelos incluyen restricciones OCL. Todas las carpetas se ordenan igual:

```
examples/<caso>/
├── <caso>.py                              modelo B-UML
├── java_class/                            código Java de las clases del modelo
└── abstraction/
    ├── from_abstract_function_generated/  función de abstracción generada con el módulo abstraction
    └── LLM_generated/                     para las generadas con un LLM (hoy, vacía)
```

`genealogyId` es el único caso con el que se puede ejecutar el deserializador. Tiene además:

```
examples/genealogyId/
├── serializedObjects/                     los .ser que escribió BEAPI, uno por clase
├── bin/                                   los .class compilados
├── conformance_reference/                 informes de --conformance de cada .ser, para comparar tras la refactorización
├── genealogyId.abstraction.json           función de abstracción que usan los comandos de este README
├── abstraction_genealogyId_LLM_*.json     funciones de abstracción generadas con distintos LLM
└── genealogyId.json                       el modelo en el formato JSON del editor; no lo usa ningún módulo
```