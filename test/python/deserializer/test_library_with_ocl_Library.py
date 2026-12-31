"""Deserializa models/library_with_ocl/Library_test.ser y comprueba sus 4 instancias, con un test por instancia.

El docstring de cada test dibuja los objetos que se serializaron. (ciclo) indica que el objeto está más arriba en la misma
rama, y (ya mostrado), que está dibujado en otra.

Los enlaces esperados son los que tiene Java. El código Java no actualiza los dos extremos de una asociación, y el modelo
de BESSER siempre muestra los dos: por eso se espera que fallen los tests marcados con one_sided_links, cuyo docstring
indica qué enlaces faltan en Java."""
from deserializer_support import attributes_of, classes_of, deserialize, links_of, one_sided_links, types_of
from library_objects import (
    AUTHOR_TYPES, BOOK_TYPES, BORGES, CENTRAL, CORTAZAR, FICCIONES, LIBRARY_TYPES, POPULAR, RAYUELA)


def test_library_instance_1():
    """Una biblioteca y su libro, enlazados en los dos sentidos.

    Construcción: central.addBook(ficciones); ficciones.addLibrary(central)

    Library_1 (address="San Martin 100", name="Central", telephone="358-4600000", web_page="www.central.org")
    └── books: Book_1 (genre=Genre.Fantasy, pages=224, price=19.5, release=1944-01-01, stock=5, title="Ficciones")
        └── library: Library_1 (ciclo)
    """
    # Arrange
    expected_classes = {"Library_1": "Library", "Book_1": "Book"}
    expected_attributes = {"Library_1": CENTRAL, "Book_1": FICCIONES}
    expected_types = BOOK_TYPES | LIBRARY_TYPES
    expected_links = [("Book_1", "library", "Library_1"),
                      ("Library_1", "books", "Book_1")]

    # Act
    root, object_model = deserialize("library_with_ocl", "Library_test.ser", instance=1)

    # Assert
    assert root == "Library_1"
    assert classes_of(object_model) == expected_classes
    assert attributes_of(object_model) == expected_attributes
    assert types_of(object_model) == expected_types
    assert links_of(object_model) == expected_links


@one_sided_links
def test_library_instance_2():
    """Una biblioteca con dos libros, cada uno con su autor, y todos los enlaces de un solo lado.

    Construcción: popular.addBook(ficciones); popular.addBook(rayuela); ficciones.addAuthor(borges);
    rayuela.addAuthor(cortazar)

    Faltan en Java: Author_1.books = Book_1, Author_2.books = Book_2, Book_1.library = Library_1, Book_2.library = Library_1.

    Library_1 (address="Belgrano 200", name="Popular", telephone="358-4700000", web_page="www.popular.org")
    ├── books: Book_1 (genre=Genre.Fantasy, pages=224, price=19.5, release=1944-01-01, stock=5, title="Ficciones")
    │   └── authors: Author_1 (birth=1899-08-24, name="Borges")
    └── books: Book_2 (genre=Genre.Romance, pages=736, price=25.25, release=1963-06-28, stock=0, title="Rayuela")
        └── authors: Author_2 (birth=1914-08-26, name="Cortazar")
    """
    # Arrange
    expected_classes = {"Library_1": "Library", "Book_1": "Book", "Book_2": "Book", "Author_1": "Author",
                        "Author_2": "Author"}
    expected_attributes = {"Library_1": POPULAR, "Book_1": FICCIONES, "Book_2": RAYUELA, "Author_1": BORGES,
                           "Author_2": CORTAZAR}
    expected_types = AUTHOR_TYPES | BOOK_TYPES | LIBRARY_TYPES
    expected_links = [("Book_1", "authors", "Author_1"),
                      ("Book_2", "authors", "Author_2"),
                      ("Library_1", "books", "Book_1"),
                      ("Library_1", "books", "Book_2")]

    # Act
    root, object_model = deserialize("library_with_ocl", "Library_test.ser", instance=2)

    # Assert
    assert root == "Library_1"
    assert classes_of(object_model) == expected_classes
    assert attributes_of(object_model) == expected_attributes
    assert types_of(object_model) == expected_types
    assert links_of(object_model) == expected_links


@one_sided_links
def test_library_instance_3():
    """Un libro en dos bibliotecas: la segunda tiene además otro libro, que no la tiene a ella.

    Construcción: central.addBook(rayuela); rayuela.addLibrary(central); rayuela.addLibrary(popular);
    popular.addBook(rayuela); popular.addBook(ficciones)

    Faltan en Java: Book_2.library = Library_2.

    Library_1 (address="San Martin 100", name="Central", telephone="358-4600000", web_page="www.central.org")
    └── books: Book_1 (genre=Genre.Romance, pages=736, price=25.25, release=1963-06-28, stock=0, title="Rayuela")
        ├── library: Library_1 (ciclo)
        └── library: Library_2 (address="Belgrano 200", name="Popular", telephone="358-4700000", web_page="www.popular.org")
            ├── books: Book_1 (ciclo)
            └── books: Book_2 (genre=Genre.Fantasy, pages=224, price=19.5, release=1944-01-01, stock=5, title="Ficciones")
    """
    # Arrange
    expected_classes = {"Library_1": "Library", "Book_1": "Book", "Library_2": "Library", "Book_2": "Book"}
    expected_attributes = {"Library_1": CENTRAL, "Book_1": RAYUELA, "Library_2": POPULAR, "Book_2": FICCIONES}
    expected_types = BOOK_TYPES | LIBRARY_TYPES
    expected_links = [("Book_1", "library", "Library_1"),
                      ("Book_1", "library", "Library_2"),
                      ("Library_1", "books", "Book_1"),
                      ("Library_2", "books", "Book_1"),
                      ("Library_2", "books", "Book_2")]

    # Act
    root, object_model = deserialize("library_with_ocl", "Library_test.ser", instance=3)

    # Assert
    assert root == "Library_1"
    assert classes_of(object_model) == expected_classes
    assert attributes_of(object_model) == expected_attributes
    assert types_of(object_model) == expected_types
    assert links_of(object_model) == expected_links


@one_sided_links
def test_library_instance_4():
    """Una biblioteca con dos libros del mismo autor: los libros no tienen a la biblioteca.

    Construcción: central.addBook(ficciones); central.addBook(rayuela); ficciones.addAuthor(borges);
    rayuela.addAuthor(borges); borges.addBook(ficciones); borges.addBook(rayuela)

    Faltan en Java: Book_1.library = Library_1, Book_2.library = Library_1.

    Library_1 (address="San Martin 100", name="Central", telephone="358-4600000", web_page="www.central.org")
    ├── books: Book_1 (genre=Genre.Fantasy, pages=224, price=19.5, release=1944-01-01, stock=5, title="Ficciones")
    │   └── authors: Author_1 (birth=1899-08-24, name="Borges")
    │       ├── books: Book_1 (ciclo)
    │       └── books: Book_2 (genre=Genre.Romance, pages=736, price=25.25, release=1963-06-28, stock=0, title="Rayuela")
    │           └── authors: Author_1 (ciclo)
    └── books: Book_2 (ya mostrado)
    """
    # Arrange
    expected_classes = {"Library_1": "Library", "Book_1": "Book", "Book_2": "Book", "Author_1": "Author"}
    expected_attributes = {"Library_1": CENTRAL, "Book_1": FICCIONES, "Book_2": RAYUELA, "Author_1": BORGES}
    expected_types = AUTHOR_TYPES | BOOK_TYPES | LIBRARY_TYPES
    expected_links = [("Author_1", "books", "Book_1"),
                      ("Author_1", "books", "Book_2"),
                      ("Book_1", "authors", "Author_1"),
                      ("Book_2", "authors", "Author_1"),
                      ("Library_1", "books", "Book_1"),
                      ("Library_1", "books", "Book_2")]

    # Act
    root, object_model = deserialize("library_with_ocl", "Library_test.ser", instance=4)

    # Assert
    assert root == "Library_1"
    assert classes_of(object_model) == expected_classes
    assert attributes_of(object_model) == expected_attributes
    assert types_of(object_model) == expected_types
    assert links_of(object_model) == expected_links
