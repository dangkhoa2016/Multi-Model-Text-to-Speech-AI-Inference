"""Validate notebook schema, safe defaults and Python cells without GPU access."""

import ast
import re
from pathlib import Path
from string import Formatter

import nbformat

NOTEBOOK_PATH = Path(__file__).resolve().parents[1] / "notebooks" / "tts_api_demo.ipynb"


def validate_notebook(path: Path = NOTEBOOK_PATH) -> None:
    notebook = nbformat.read(path, as_version=4)
    nbformat.validate(notebook)
    assert notebook.cells and notebook.cells[0].cell_type == "markdown"
    assert notebook.metadata.kernelspec.name, "A usable kernel name is required"
    code_cells = []
    cells = notebook.cells
    seen = set()
    for index, cell in enumerate(cells):
        assert cell.id not in seen, "Duplicate cell ID"
        seen.add(cell.id)
        if cell.cell_type == "markdown":
            role = cell.metadata.get("tts_role")
            if role == "heading":
                assert len(cell.source.strip().splitlines()) == 1
                assert cell.source.startswith("#") and " / " in cell.source
                assert index + 2 < len(cells)
                en, vi = cells[index + 1:index + 3]
                assert en.cell_type == vi.cell_type == "markdown"
                assert en.metadata.get("tts_language") == "en", "Missing English guide"
                assert vi.metadata.get("tts_language") == "vi", "Missing Vietnamese guide"
                assert en.source.startswith("### English\n"), "Missing English guide"
                assert vi.source.startswith("### Tiếng Việt\n"), "Missing Vietnamese guide"
            else:
                assert role == "guide"
                lang = cell.metadata.get("tts_language")
                assert lang in ("en", "vi")
                assert cell.source.startswith("### English\n" if lang == "en" else "### Tiếng Việt\n")
                assert ("### Tiếng Việt" if lang == "en" else "### English") not in cell.source
                if lang == "en":
                    assert not re.search(r"[\u0100-\u01ff\u1ea0-\u1eff]", cell.source), "Mixed-language English guide"
                assert not any(" / " in line for line in cell.source.splitlines()
                               if line.startswith(("- ", "**", "###"))), "Mixed-language guide line"
        if cell.cell_type == "code":
            assert index >= 3 and all(c.cell_type == "markdown" for c in cells[index - 3:index]), (
                "Each code cell needs its immediately preceding bilingual guide group"
            )
            en, vi = cells[index - 2:index]
            assert en.metadata.get("tts_language") == "en" and vi.metadata.get("tts_language") == "vi"
            assert "#### Expected result" in en.source and "#### Kết quả cần thấy" in vi.source
            compile(cell.source, f"{path.name}:cell{index}", "exec")
            assert cell.execution_count is None, "Public notebook must not contain execution counts"
            assert not cell.outputs, "Public notebook must not contain captured output"
            code_cells.append(cell.source)
    catalogs = {}
    for language in ("en", "vi"):
        locale = next((cell for cell in cells if cell.id == f"tts-locale-{language}-code"), None)
        assert locale is not None, f"Missing {language} message catalog"
        tree = ast.parse(locale.source)
        assert len(tree.body) == 1 and isinstance(tree.body[0], ast.Assign)
        assignment = tree.body[0]
        assert len(assignment.targets) == 1 and isinstance(assignment.targets[0], ast.Name)
        assert assignment.targets[0].id == f"_TTS_{language.upper()}_MESSAGES"
        assert isinstance(assignment.value, ast.Dict), "Message catalog must use named keys"
        keys = [ast.literal_eval(key) for key in assignment.value.keys]
        assert all(isinstance(key, str) and re.fullmatch(r"[a-z][a-z0-9_]*\.[a-z][a-z0-9_]*", key)
                   for key in keys), "Message keys must be semantic names"
        assert len(set(keys)) == len(keys), "Duplicate message key"
        catalogs[language] = ast.literal_eval(assignment.value)
    en, vi = catalogs["en"], catalogs["vi"]
    assert en.keys() == vi.keys(), "Message catalogs must have identical keys"
    for key, value in en.items():
        translated = vi[key]
        assert type(value) is type(translated), f"Message value type mismatch: {key}"
        if isinstance(value, (tuple, list)):
            assert len(value) == len(translated), f"Message sequence length mismatch: {key}"
            pairs = zip(value, translated)
        else:
            pairs = [(value, translated)]
        for english, vietnamese in pairs:
            assert isinstance(english, str) and isinstance(vietnamese, str)
            def fields(message):
                return [(field, spec, conversion) for _, field, spec, conversion
                        in Formatter().parse(message) if field is not None]
            assert fields(english) == fields(vietnamese), f"Message format mismatch: {key}"
    showcase = next(cell for cell in cells if cell.id == "showcase-mode-code")
    case_assignment = next(
        node for node in ast.parse(showcase.source).body
        if isinstance(node, ast.Assign) and isinstance(node.targets[0], ast.Name)
        and node.targets[0].id == "SHOWCASE_CASES"
    )
    cases = ast.literal_eval(case_assignment.value)
    case_keys = set()
    case_ids = set()
    for case in cases:
        assert set(case) == {"id", "title_key", "language", "text", "target_model", "model_config"}
        assert case["id"] not in case_ids, "Duplicate showcase case ID"
        assert case["title_key"] == "showcase." + case["id"], "Invalid showcase title key"
        assert case["title_key"] in en, "Undefined message key"
        assert isinstance(case["model_config"], dict)
        case_keys.add(case["title_key"])
        case_ids.add(case["id"])
    used = set(case_keys)
    for source in code_cells:
        for node in ast.walk(ast.parse(source)):
            key_node = None
            if (isinstance(node, ast.Subscript) and isinstance(node.value, ast.Name)
                    and node.value.id in ("_TTS_EN_MESSAGES", "_TTS_VI_MESSAGES")):
                key_node = node.slice
            if isinstance(node, ast.Call) and isinstance(node.func, ast.Name):
                assert node.func.id != "_demo_message", "Legacy translation helper"
                if node.func.id == "_tr":
                    assert node.args, "Missing message key"
                    key_node = node.args[0]
            if key_node is not None:
                # Only the two validated named-case lookups may resolve a dynamic title.
                if ast.unparse(key_node) in (
                    "SHOWCASE_CASES[index - 1]['title_key']", "case['title_key']"
                ):
                    continue
                assert isinstance(key_node, ast.Constant) and isinstance(key_node.value, str), (
                    "Message references must use named keys"
                )
                assert key_node.value in en, "Undefined message key"
                used.add(key_node.value)
    assert used == set(en), "Unused message key"
    code = "\n".join(code_cells)
    assert 'job_status_data["status"]' in code
    assert 'job_status_data["job_status_response"]' not in code
    first_code = next(cell for cell in cells if cell.cell_type == "code")
    assert first_code.id == "tts-config-code", "First code cell must centralize configuration"
    settings = {node.targets[0].id: node.value for node in ast.parse(first_code.source).body
                if isinstance(node, ast.Assign) and isinstance(node.targets[0], ast.Name)}
    for name in ("CONFIRM_PAID_INFERENCE", "EXPORT_RESULTS", "RETRY_UNCERTAIN_ADMISSION"):
        assert ast.literal_eval(settings[name]) is False, f"Unsafe default: {name}"
    assert ast.literal_eval(settings["DEMO_MODE"]) == "quick"
    assert ast.literal_eval(settings["SELECTED_MODELS"]) == "all"
    assert "SUBMIT_PAID_INFERENCE_JOB = _TTS_CONFIG" in code
    assert "SUBMIT_SHOWCASE_JOBS = _TTS_CONFIG" in code
    assert "_require_authenticated_submission()" in code
    assert not any(marker in code for marker in ("ipywidgets", "#@param", "Javascript("))
    assert "RESUME_EXISTING_JOB_ID" in code
    assert "STABLE_REQUEST_ID" in code
    assert "Retry-After" in code


if __name__ == "__main__":
    validate_notebook()
    print("Notebook schema, safe defaults and Python cells valid; no GPU activity")
