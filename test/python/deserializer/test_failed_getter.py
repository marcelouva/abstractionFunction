"""Comprueba que un getter que falla quede anotado en la instancia con # OMITTED.

Sin esa marca, el checker evaluaría la instancia como si el objeto no tuviera el dato, y podría informar una violación
falsa."""
from deserializer_support import MODELS, main

from deserializer.buml_model import OmittedValue
from deserializer.graph import OpaqueValue, ReadError
from deserializer.object_model_writer import instance_comments

CASE = MODELS / "library_with_ocl"


def test_a_missing_getter_is_written_as_omitted(tmp_path):
    """La función de abstracción indica getMissing() para leer books, y la clase Library no tiene ese método."""
    # Arrange
    correct = (CASE / "library_with_ocl.abstraction.json").read_text(encoding="utf-8")
    abstraction = tmp_path / "wrong.abstraction.json"
    abstraction.write_text(correct.replace("getBooks", "getMissing"), encoding="utf-8")

    # Act
    exit_code = main([str(CASE / "Library_test.ser"), "--abstraction", str(abstraction),
                      "--model", str(CASE / "library_with_ocl.py"), "--classpath", str(CASE),
                      "--output", str(tmp_path / "output")])

    # Assert
    assert exit_code == 0
    instance = tmp_path / "output" / "objectModels" / "instance_1_Library_test.py"
    assert "# OMITTED Library_1.books: getter failed: no existe el getter Library.getMissing()" in \
        instance.read_text(encoding="utf-8").splitlines()


def test_each_omitted_value_takes_one_line():
    """El mensaje de una excepción de Java puede tener varias líneas: en el comentario debe quedar en una sola."""
    # Arrange
    omitted = [OmittedValue("Book_1", "price", ReadError("java.lang.Exception: first\nsecond")),
               OmittedValue("Book_1", "release", OpaqueValue("java.time.LocalDate", "-0001-01-01"))]

    # Act
    comments = instance_comments("Book_1", omitted)

    # Assert
    assert comments.strip().splitlines() == [
        "# ROOT Book_1",
        "# OMITTED Book_1.price: getter failed: java.lang.Exception: first second",
        "# OMITTED Book_1.release: java.time.LocalDate"]
