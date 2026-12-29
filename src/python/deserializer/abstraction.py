"""La función de abstracción: para cada clase del modelo, qué getter devuelve cada atributo y cada
extremo de asociación. Se lee del .json que escribe el paquete abstraction (python -m abstraction);
el formato está documentado en abstraction/abstraction_function.py."""
import json
from dataclasses import dataclass, field
from typing import Dict, List, Optional

from .errors import SerDumpError


@dataclass(frozen=True)
class AttributeSpec:
    """Cómo leer un atributo de una clase: su nombre y tipo en el modelo y el getter Java que lo devuelve."""

    name: str
    type: str                       # tipo B-UML: int, str, date, una enumeración...
    getter: str


@dataclass(frozen=True)
class AssociationSpec:
    """Cómo leer un extremo de asociación de una clase: su rol, el getter Java y los datos de la asociación que
    necesitan las salidas para mostrar sus enlaces."""

    role: str                       # nombre del extremo navegable
    type: str                       # clase del otro lado
    multiplicity: str               # '1', '0..1', '0..*', ...
    getter: str
    opposite: Optional[str]         # rol del extremo opuesto
    association: str
    inherited_from: Optional[str] = None

    @property
    def many(self) -> bool:
        """True si el extremo admite más de un objeto (límite superior * o mayor que 1).

        Con esto el .txt decide si escribe el rol como lista ([...]) o como un solo objeto."""
        upper = self.multiplicity.split("..")[-1]
        return upper == "*" or int(upper) > 1


@dataclass
class ClassSpec:
    """Una clase del modelo: qué atributos y extremos de asociación se leen de sus objetos."""

    name: str
    abstract: bool = False
    extends: List[str] = field(default_factory=list)
    attributes: List[AttributeSpec] = field(default_factory=list)      # propios y heredados
    associations: List[AssociationSpec] = field(default_factory=list)  # propios y heredados

    def association(self, role: str) -> Optional[AssociationSpec]:
        """El extremo de asociación con ese rol, o None si la clase no lo tiene.

        Las salidas lo usan para conocer la multiplicidad y la asociación de los enlaces leídos."""
        return next((e for e in self.associations if e.role == role), None)


@dataclass
class Abstraction:
    """La función de abstracción completa. Guía todo el proceso: el lector toma de ella los getters a invocar, y
    las salidas, cómo interpretar lo leído."""

    enumerations: Dict[str, List[str]]                  # enumeración -> literales
    classes: Dict[str, ClassSpec]


def load_abstraction(path: str) -> Abstraction:
    """Lee la función de abstracción (.json). Es lo primero que hace cli.run.

    Se ocupa del archivo y de que sea un JSON válido; abstraction_from_json interpreta el contenido. Los dos
    informan los problemas con SerDumpError."""
    try:
        with open(path, encoding="utf-8") as f:
            data = json.load(f)
    except OSError as e:
        raise SerDumpError(f"no se puede leer la función de abstracción {path}: {e.strerror}")
    except json.JSONDecodeError as e:
        raise SerDumpError(f"{path}: la función de abstracción no es un JSON válido "
                           f"(línea {e.lineno}, columna {e.colno}): {e.msg}")
    return abstraction_from_json(data, path)


def abstraction_from_json(data: dict, path: str = "") -> Abstraction:
    """Abstraction del dict leído del .json. Una clave que falta es un error que dice dónde.

    Segunda mitad de load_abstraction. path sólo se usa en los mensajes de error."""
    where = f"{path}: " if path else ""
    if not isinstance(data, dict):
        raise SerDumpError(f"{where}la función de abstracción no es un objeto JSON: "
                           f"regenérela con 'python -m abstraction MODELO'")

    def get(obj: dict, key: str, context: str):
        """obj[key], o un SerDumpError que dice qué clave falta y en qué parte del .json (context)."""
        if key not in obj:
            raise SerDumpError(f"{where}falta la clave '{key}' en {context}")
        return obj[key]

    classes = {}
    for name, c in get(data, "classes", "la función de abstracción").items():
        context = f"la clase {name}"
        classes[name] = ClassSpec(
            name, bool(get(c, "abstract", context)), list(get(c, "extends", context)),
            [AttributeSpec(attr, get(a, "type", f"{context}, atributo {attr}"),
                           get(a, "getter", f"{context}, atributo {attr}"))
             for attr, a in get(c, "attributes", context).items()],
            [AssociationSpec(role, *(get(e, key, f"{context}, rol {role}")
                                     for key in ("type", "multiplicity", "getter", "opposite", "association",
                                                 "inherited_from")))
             for role, e in get(c, "associations", context).items()])
    enumerations = {}
    for name, enumeration in get(data, "enumerations", "la función de abstracción").items():
        if isinstance(enumeration, list):               # archivos anteriores: directamente los literales
            enumerations[name] = enumeration
        else:
            enumerations[name] = list(get(enumeration, "literals", f"la enumeración {name}"))
    return Abstraction(enumerations, classes)
