"""Interfaz de las salidas. Para agregar una salida nueva basta con implementarla: la CLI la trata
igual que a las demás."""
from abc import ABC, abstractmethod
from typing import List

from .abstraction import Abstraction
from .graph import ObjectGraph


class ObjectGraphWriter(ABC):
    """Destino de los grafos leídos del .ser. Ciclo de vida:

        writer.open(abstraction, source)     antes del primer grafo
        writer.write(graph)                  una vez por instancia
        writer.close()                       después del último (siempre, aun si hubo un error)
        writer.summary()                     líneas para el resumen por stderr"""

    def open(self, abstraction: Abstraction, source: str = ""):
        """Se llama una vez, antes del primer grafo, para preparar la salida.

        abstraction: cómo interpretar los grafos. source: de dónde se leen (para encabezados).
        Por defecto no hace nada."""

    @abstractmethod
    def write(self, graph: ObjectGraph):
        """Recibe una instancia: un objeto raíz del .ser con todo lo alcanzable desde él.

        Se llama una vez por instancia, en el orden de lectura. Es el único método obligatorio."""

    def close(self):
        """Se llama después del último grafo, para terminar de escribir y liberar recursos.

        También se llama si hubo un error, incluso si open() no llegó a ejecutarse. Por defecto no hace nada."""

    def summary(self) -> List[str]:
        """Qué escribió, para el resumen final (p.ej. 'texto -> salida.txt'). Se llama después de close()."""
        return []
