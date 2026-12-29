"""prompts/build_prompt.py: el prompt completo contiene el modelo y todos los .java."""
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "prompts"))

from build_prompt import build_prompt, main  # noqa: E402

CASE = ROOT / "examples" / "genealogyId"


def test_prompt_contains_the_model_and_every_java_file(tmp_path):
    output = tmp_path / "prompt.txt"
    assert main([str(CASE / "genealogyId.py"), str(CASE / "java_class"), "-f", str(output)]) == 0
    prompt = output.read_text(encoding="utf-8")

    assert (CASE / "genealogyId.py").read_text(encoding="utf-8").rstrip() in prompt
    for path in (CASE / "java_class").glob("*.java"):
        code = path.read_text(encoding="utf-8").rstrip()
        assert f'<java_file path="{path.name}">\n{code}\n</java_file>' in prompt
    assert "{{" not in prompt


def test_markers_inside_the_inputs_are_not_replaced():
    template = "modelo: {{BUML_MODEL}} java: {{JAVA_FILES}}"
    prompt = build_prompt(template, model="usa {{JAVA_FILES}}", java_files="usa {{BUML_MODEL}}")
    assert prompt == "modelo: usa {{JAVA_FILES}} java: usa {{BUML_MODEL}}"


@pytest.mark.parametrize("model, java_dir", [
    ("no_existe.py", "java_class"),
    ("genealogyId.py", "no_existe"),
    ("genealogyId.py", "serializedObjects"),            # existe, pero no tiene .java
])
def test_invalid_inputs_are_an_error(tmp_path, capsys, model, java_dir):
    output = tmp_path / "prompt.txt"
    assert main([str(CASE / model), str(CASE / java_dir), "-f", str(output)]) == 1
    assert capsys.readouterr().err.startswith("error: ")
    assert not output.exists()
