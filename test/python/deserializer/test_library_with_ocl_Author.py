"""Deserializa models/library_with_ocl/Author_test.ser y comprueba sus 4 instancias, con un test por instancia.
"""
from deserializer_support import attributes_of, classes_of, deserialize, links_of, one_sided_links, types_of
from library_objects import (
    AUTHOR_TYPES, BOOK_TYPES, BORGES, CENTRAL, CORTAZAR, FICCIONES, LIBRARY_TYPES, POPULAR, RAYUELA)


def test_author_instance_1():
    """
    Author_1 (birth=1899-08-24, name="Borges")
    └── books: Book_1 (genre=Genre.Fantasy, pages=224, price=19.5, release=1944-01-01, stock=5, title="Ficciones")
        └── authors: Author_1 (ciclo)
    """
    # Arrange
    expected_classes = {"Author_1": "Author", "Book_1": "Book"}
    expected_attributes = {"Author_1": BORGES, "Book_1": FICCIONES}
    expected_types = AUTHOR_TYPES | BOOK_TYPES
    expected_links = [("Author_1", "books", "Book_1"),
                      ("Book_1", "authors", "Author_1")]

    # Act
    root, object_model = deserialize("library_with_ocl", "Author_test.ser", instance=1)

    # Assert
    assert root == "Author_1"
    assert classes_of(object_model) == expected_classes
    assert attributes_of(object_model) == expected_attributes
    assert types_of(object_model) == expected_types
    assert links_of(object_model) == expected_links


@one_sided_links
def test_author_instance_2():
    """Un autor con dos libros que no lo tienen como autor.

    Construcción: cortazar.addBook(rayuela); cortazar.addBook(ficciones)

    Faltan en Java: Book_1.authors = Author_1, Book_2.authors = Author_1.

    Author_1 (birth=1914-08-26, name="Cortazar")
    ├── books: Book_1 (genre=Genre.Romance, pages=736, price=25.25, release=1963-06-28, stock=0, title="Rayuela")
    └── books: Book_2 (genre=Genre.Fantasy, pages=224, price=19.5, release=1944-01-01, stock=5, title="Ficciones")
    """
    # Arrange
    expected_classes = {"Author_1": "Author", "Book_1": "Book", "Book_2": "Book"}
    expected_attributes = {"Author_1": CORTAZAR, "Book_1": RAYUELA, "Book_2": FICCIONES}
    expected_types = AUTHOR_TYPES | BOOK_TYPES
    expected_links = [("Author_1", "books", "Book_1"),
                      ("Author_1", "books", "Book_2")]

    # Act
    root, object_model = deserialize("library_with_ocl", "Author_test.ser", instance=2)

    # Assert
    assert root == "Author_1"
    assert classes_of(object_model) == expected_classes
    assert attributes_of(object_model) == expected_attributes
    assert types_of(object_model) == expected_types
    assert links_of(object_model) == expected_links


@one_sided_links
def test_author_instance_3():
    """Un libro con dos autores: el segundo no tiene al libro.

    Faltan en Java: Author_2.books = Book_1.

    Author_1 (birth=1899-08-24, name="Borges")
    └── books: Book_1 (genre=Genre.Fantasy, pages=224, price=19.5, release=1944-01-01, stock=5, title="Ficciones")
        ├── authors: Author_1 (ciclo)
        ├── authors: Author_2 (birth=1914-08-26, name="Cortazar")
        └── library: Library_1 (address="San Martin 100", name="Central", telephone="358-4600000", web_page="www.central.org")
            └── books: Book_1 (ciclo)
    """
    # Arrange
    expected_classes = {"Author_1": "Author", "Book_1": "Book", "Author_2": "Author", "Library_1": "Library"}
    expected_attributes = {"Author_1": BORGES, "Book_1": FICCIONES, "Author_2": CORTAZAR, "Library_1": CENTRAL}
    expected_types = AUTHOR_TYPES | BOOK_TYPES | LIBRARY_TYPES
    expected_links = [("Author_1", "books", "Book_1"),
                      ("Book_1", "authors", "Author_1"),
                      ("Book_1", "authors", "Author_2"),
                      ("Book_1", "library", "Library_1"),
                      ("Library_1", "books", "Book_1")]

    # Act
    root, object_model = deserialize("library_with_ocl", "Author_test.ser", instance=3)

    # Assert
    assert root == "Author_1"
    assert classes_of(object_model) == expected_classes
    assert attributes_of(object_model) == expected_attributes
    assert types_of(object_model) == expected_types
    assert links_of(object_model) == expected_links


@one_sided_links
def test_author_instance_4():
    """Un libro en dos bibliotecas: la primera no tiene al libro.

    Faltan en Java: Library_1.books = Book_1.

    Author_1 (birth=1914-08-26, name="Cortazar")
    └── books: Book_1 (genre=Genre.Romance, pages=736, price=25.25, release=1963-06-28, stock=0, title="Rayuela")
        ├── authors: Author_1 (ciclo)
        ├── library: Library_1 (address="San Martin 100", name="Central", telephone="358-4600000", web_page="www.central.org")
        └── library: Library_2 (address="Belgrano 200", name="Popular", telephone="358-4700000", web_page="www.popular.org")
            └── books: Book_1 (ciclo)
    """
    # Arrange
    expected_classes = {"Author_1": "Author", "Book_1": "Book", "Library_1": "Library", "Library_2": "Library"}
    expected_attributes = {"Author_1": CORTAZAR, "Book_1": RAYUELA, "Library_1": CENTRAL, "Library_2": POPULAR}
    expected_types = AUTHOR_TYPES | BOOK_TYPES | LIBRARY_TYPES
    expected_links = [("Author_1", "books", "Book_1"),
                      ("Book_1", "authors", "Author_1"),
                      ("Book_1", "library", "Library_1"),
                      ("Book_1", "library", "Library_2"),
                      ("Library_2", "books", "Book_1")]

    # Act
    root, object_model = deserialize("library_with_ocl", "Author_test.ser", instance=4)

    # Assert
    assert root == "Author_1"
    assert classes_of(object_model) == expected_classes
    assert attributes_of(object_model) == expected_attributes
    assert types_of(object_model) == expected_types
    assert links_of(object_model) == expected_links
