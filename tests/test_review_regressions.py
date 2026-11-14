"""CPU-only regressions for independent repository review (R1, R5, R7)."""

import ast
import subprocess
from pathlib import Path

import nbformat
import pytest
from fastapi.testclient import TestClient

from scripts.validate_notebook import validate_notebook
from tts_inference.gateway import create_gateway
from tts_inference.mock import MockDispatcher

ROOT = Path(__file__).resolve().parents[1]
AUTH = {"Authorization": "Bearer review-cpu-token-32-characters-long"}


def test_preflight_image_declares_pydantic_runtime_dependency():
    tree = ast.parse((ROOT / "modal_checkpoint_app.py").read_text())
    image = next(
        node.value for node in tree.body
        if isinstance(node, ast.Assign)
        and any(isinstance(target, ast.Name) and target.id == "model_download_image"
                for target in node.targets)
    )
    packages = [
        argument.value for call in ast.walk(image)
        if isinstance(call, ast.Call) and isinstance(call.func, ast.Attribute)
        and call.func.attr == "pip_install"
        for argument in call.args
        if isinstance(argument, ast.Constant) and isinstance(argument.value, str)
    ]
    assert any(item.startswith("pydantic") for item in packages)
    assert any(item.startswith("huggingface_hub") for item in packages)


def test_mock_reuses_request_id_and_rejects_changed_payload():
    client = TestClient(create_gateway(MockDispatcher(), client_keys={
        "local": "review-cpu-token-32-characters-long",
    }))
    models = client.get("/v1/models", headers=AUTH).json()["data"]
    assert next(item for item in models if item["id"] == "higgs-tts-3")["enabled"] is True
    payload = {"model": "voxcpm2", "input": "Hello", "model_config": {"gender": "female"}}
    headers = {**AUTH, "Idempotency-Key": "review-request-key-123"}
    first = client.post("/v1/audio/jobs", headers=headers, json=payload)
    second = client.post("/v1/audio/jobs", headers=headers, json=payload)
    assert first.status_code == second.status_code == 202
    assert first.json()["status"] == second.json()["status"] == "queued"
    assert not first.json()["reused"] and second.json()["reused"]
    assert first.json()["job_id"] == second.json()["job_id"]
    assert client.post(
        "/v1/audio/jobs", headers=headers, json={**payload, "input": "Changed"}
    ).status_code == 409
    assert client.post(
        "/v1/audio/jobs", headers=AUTH, json={"model": "higgs-tts-3", "input": "Hi"}
    ).status_code == 202


def test_standard_notebook_schema_rejects_missing_kernel_name(tmp_path):
    path = ROOT / "notebooks" / "tts_api_demo.ipynb"
    validate_notebook(path)
    notebook = nbformat.read(path, as_version=4)
    del notebook.metadata.kernelspec["name"]
    altered = tmp_path / "invalid.ipynb"
    nbformat.write(notebook, altered)
    with pytest.raises(nbformat.ValidationError):
        validate_notebook(altered)


def test_notebook_rejects_saved_output(tmp_path):
    notebook = nbformat.read(ROOT / "notebooks" / "tts_api_demo.ipynb", as_version=4)
    cell = next(cell for cell in notebook.cells if cell.cell_type == "code")
    cell.outputs = [nbformat.v4.new_output("stream", text="private output")]
    altered = tmp_path / "leaked.ipynb"
    nbformat.write(notebook, altered)
    with pytest.raises(AssertionError, match="captured output"):
        validate_notebook(altered)


def test_notebook_rejects_missing_vietnamese_guidance(tmp_path):
    notebook = nbformat.read(ROOT / "notebooks" / "tts_api_demo.ipynb", as_version=4)
    guide = next(cell for cell in notebook.cells if cell.id == "tts-submit-guide-vi")
    guide.source = guide.source.replace("### Tiếng Việt", "### Missing translation", 1)
    altered = tmp_path / "missing-vi.ipynb"
    nbformat.write(notebook, altered)
    with pytest.raises(AssertionError, match="Vietnamese"):
        validate_notebook(altered)


def test_notebook_rejects_mixed_language_english_guide(tmp_path):
    notebook = nbformat.read(ROOT / "notebooks" / "tts_api_demo.ipynb", as_version=4)
    guide = next(cell for cell in notebook.cells if cell.id == "tts-models-guide")
    guide.source += "\nĐây là nội dung tiếng Việt."
    altered = tmp_path / "mixed-language.ipynb"
    nbformat.write(notebook, altered)
    with pytest.raises(AssertionError, match="Mixed-language English guide"):
        validate_notebook(altered)


def test_notebook_rejects_undocumented_code_cell(tmp_path):
    notebook = nbformat.read(ROOT / "notebooks" / "tts_api_demo.ipynb", as_version=4)
    index = next(i for i, cell in enumerate(notebook.cells) if cell.id == "tts-submit-code")
    notebook.cells.insert(index + 1, nbformat.v4.new_code_cell("print('unexplained')"))
    altered = tmp_path / "missing-code-guide.ipynb"
    nbformat.write(notebook, altered)
    with pytest.raises(AssertionError, match="immediately preceding"):
        validate_notebook(altered)


@pytest.mark.parametrize("filename", ["README.md", "README.vi.md"])
def test_readme_quickstart_extracts_real_job_id_without_jq(filename):
    """Execute the exact documented shell parser with a representative POST ACK."""
    source = (ROOT / filename).read_text()
    assert 'source .venv/bin/activate\nJOB_RESPONSE="$(curl -fsS -X POST' in source
    statement = next(line for line in source.splitlines() if line.startswith('JOB_ID="$(python -c '))
    expected = "a" * 32
    script = "JOB_RESPONSE='{" + '"job_id":"' + expected + '"}' + "'\n" + statement + "\nprintf '%s\n' \"$JOB_ID\""
    result = subprocess.run(["bash", "-c", script], capture_output=True, text=True, check=True)
    assert result.stdout.strip() == expected


def test_documentation_operations_links_match_destinations():
    from pathlib import Path

    root = Path(__file__).resolve().parents[1] / "docs"
    assert "[Operations](OPERATIONS.md)" in (root / "SECURITY.md").read_text()
    assert "[operations](OPERATIONS.md)" in (root / "API.md").read_text()
    for name in ("SECURITY.vi.md", "API.vi.md"):
        assert "[Vận hành](OPERATIONS.vi.md)" in (root / name).read_text()



def test_vietnamese_voice_clone_example_matches_api_contract():
    import json
    import re

    from tts_inference.contracts import SpeechRequest

    english = (ROOT / "docs/API.md").read_text().split("## Voice cloning", 1)[1].split(
        "## Model-specific controls", 1
    )[0]
    vietnamese = (ROOT / "docs/API.vi.md").read_text().split("## Clone giọng", 1)[1].split(
        "## Tham số theo model", 1
    )[0]
    marker = r"```json\n(.*?)\n```"
    en_match, vi_match = re.search(marker, english, re.DOTALL), re.search(marker, vietnamese, re.DOTALL)
    assert en_match and vi_match
    en, vi = json.loads(en_match.group(1)), json.loads(vi_match.group(1))
    assert set(vi) == set(en)
    assert vi["model"] == "voxcpm2"
    assert vi["model_config"] == {"cloning_mode": "continuation"}
    assert vi["reference_consent"] is True
    assert vi["reference_text"] and vi["reference_audio_base64"].startswith("<")
    # Examples are intentionally placeholders; the request cannot be accepted as real audio.
    request = SpeechRequest.model_validate(vi)
    assert request.reference_consent is True


@pytest.mark.parametrize("filename,guide", [
    ("README.md", "docs/DEPLOYMENT.md"),
    ("README.vi.md", "docs/DEPLOYMENT.vi.md"),
])
def test_readme_quickstart_explicitly_identifies_bash_and_powershell(filename, guide):
    text = (ROOT / filename).read_text()
    before_commands = text.split("python -m venv .venv", 1)[0]
    assert "**Bash**" in before_commands
    assert r".venv\Scripts\Activate.ps1" in before_commands
    assert "JOB_RESPONSE" in before_commands
    assert guide in before_commands

@pytest.mark.parametrize(
    ("replacement", "error"),
    [
        ('_tr(2)', "Message references must use named keys"),
        ('_tr("connection.nonexistent")', "Undefined message key"),
    ],
)
def test_notebook_rejects_invalid_translation_references(tmp_path, replacement, error):
    notebook = nbformat.read(ROOT / "notebooks" / "tts_api_demo.ipynb", as_version=4)
    cell = next(cell for cell in notebook.cells if cell.id == "tts-connect-code")
    original = '_tr("connection.bearer_token_prompt")'
    assert original in cell.source
    cell.source = cell.source.replace(original, replacement, 1)
    altered = tmp_path / "invalid-translation.ipynb"
    nbformat.write(notebook, altered)
    with pytest.raises(AssertionError, match=error):
        validate_notebook(altered)


@pytest.mark.parametrize("language", ["en", "vi"])
@pytest.mark.parametrize(
    ("mutation", "error"),
    [
        ("missing", "Message catalogs must have identical keys"),
        ("extra", "Message catalogs must have identical keys"),
        ("duplicate", "Duplicate message key"),
        ("format", "Message format mismatch"),
    ],
)
def test_notebook_rejects_inconsistent_catalogs(tmp_path, language, mutation, error):
    notebook = nbformat.read(ROOT / "notebooks" / "tts_api_demo.ipynb", as_version=4)
    cell = next(cell for cell in notebook.cells if cell.id == f"tts-locale-{language}-code")
    lines = cell.source.splitlines()
    prompt = next(line for line in lines if '"connection.bearer_token_prompt":' in line)
    if mutation == "missing":
        lines.remove(prompt)
    elif mutation == "extra":
        lines.insert(-1, '    "connection.extra": "Extra",')
    elif mutation == "duplicate":
        lines.insert(-1, prompt)
    else:
        index = next(i for i, line in enumerate(lines) if '"batch.model_mismatch":' in line)
        lines[index] = lines[index].replace("{2}", "{3}")
    cell.source = "\n".join(lines)
    altered = tmp_path / "invalid-catalog.ipynb"
    nbformat.write(notebook, altered)
    with pytest.raises(AssertionError, match=error):
        validate_notebook(altered)


@pytest.mark.parametrize(
    ("language", "prompt", "example", "header"),
    [
        ("en", "Bearer token (hidden): ", "Example 7:", "Example"),
        ("vi", "Bearer token (nhập ẩn): ", "Ví dụ 7:", "Ví dụ"),
    ],
)
def test_notebook_selects_localized_messages(language, prompt, example, header):
    notebook = nbformat.read(ROOT / "notebooks" / "tts_api_demo.ipynb", as_version=4)
    variables = {"DISPLAY_LANGUAGE": language}
    for resource in ("en", "vi", "helper"):
        cell = next(cell for cell in notebook.cells if cell.id == f"tts-locale-{resource}-code")
        exec(cell.source, variables)  # noqa: S102
    translate = variables["_tr"]
    assert translate("connection.bearer_token_prompt") == prompt
    assert translate("batch.example_label", 7) == example
    assert translate("batch.summary_headers")[1] == header
    with pytest.raises(KeyError):
        translate("connection.unknown")
