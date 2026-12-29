"""Grafo de objetos de una instancia: lo que produce el lector y consumen las salidas.
No sabe nada de Java ni de formatos de salida."""
from dataclasses import dataclass
from typing import Any, Dict, List, Optional, Union


@dataclass(frozen=True)
class EnumValue:
    """Valor de una enumeración del modelo: su nombre y el del literal."""

    enumeration: str
    literal: str

    def __str__(self):
        """Enumeracion.literal (p.ej. BookingStatus.confirmed): así se escribe en el .txt."""
        return f"{self.enumeration}.{self.literal}"


@dataclass(frozen=True)
class OpaqueValue:
    """Valor de un tipo que no es del modelo ni primitivo (se guarda su toString())."""
    java_class: str
    text: str


@dataclass(frozen=True)
class ReadError:
    """El getter no existe o lanzó una excepción."""
    message: str


Links = Union[List[str], ReadError]        # oids de los objetos enlazados, o el error del getter


@dataclass
class ObjectInstance:
    """Un objeto leído del .ser, con los valores de sus atributos y los nombres de los objetos enlazados."""

    oid: str                                # nombre del objeto: Clase_n
    class_name: str                         # clase dinámica (p.ej. Employee aunque el rol sea Person)
    spec_class: Optional[str]               # clase de la abstracción que lo describe: la suya o el ancestro
                                            # más cercano; None si no está en la función de abstracción
    attributes: Dict[str, Any]              # atributo -> int/float/bool/str/date/EnumValue/None/...
    links: Dict[str, Links]                 # rol -> lista de oid (o ReadError)

    @property
    def known(self) -> bool:
        """True si la función de abstracción describe al objeto (su clase o un ancestro).

        De un objeto desconocido no se leyó nada: el .txt lo escribe como Clase_n(?) y B-UML lo omite."""
        return self.spec_class is not None


@dataclass
class ObjectGraph:
    """Un objeto raíz del .ser y todo lo alcanzable desde él por las asociaciones."""
    index: int                              # número de instancia (desde 1); con una carpeta, sigue entre archivos
    root: str                               # oid del objeto raíz
    objects: Dict[str, ObjectInstance]      # en orden de recorrido (el raíz primero)
    source: str = ""                        # con una carpeta: nombre del .ser del que se leyó
    source_index: int = 0                   # con una carpeta: posición dentro de ese .ser (desde 1)
