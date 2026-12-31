"""Los objetos con que se construyeron los .ser de library_with_ocl: sus atributos y los tipos de cada clase.

Son siempre los mismos dos autores, dos libros y dos bibliotecas; en cada instancia cambian los enlaces."""
from datetime import date

BORGES = {"name": "Borges", "birth": date(1899, 8, 24)}
CORTAZAR = {"name": "Cortazar", "birth": date(1914, 8, 26)}

FICCIONES = {"title": "Ficciones", "pages": 224, "stock": 5, "price": 19.5, "release": date(1944, 1, 1),
             "genre": "Genre.Fantasy"}
RAYUELA = {"title": "Rayuela", "pages": 736, "stock": 0, "price": 25.25, "release": date(1963, 6, 28),
           "genre": "Genre.Romance"}

CENTRAL = {"name": "Central", "address": "San Martin 100", "telephone": "358-4600000", "web_page": "www.central.org"}
POPULAR = {"name": "Popular", "address": "Belgrano 200", "telephone": "358-4700000", "web_page": "www.popular.org"}

AUTHOR_TYPES = {("name", str), ("birth", date)}
BOOK_TYPES = {("title", str), ("pages", int), ("stock", int), ("price", float), ("release", date), ("genre", "Genre")}
LIBRARY_TYPES = {("name", str), ("address", str), ("telephone", str), ("web_page", str)}
