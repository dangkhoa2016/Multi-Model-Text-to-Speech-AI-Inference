"""Regression coverage for custom and multilingual showcase batches (offline mocks only)."""
import ast
import hashlib
import json
import os
import sys
import time
import types
import uuid
from pathlib import Path

import pytest
import requests
from test_notebook_workflow import isolated_cell_source, isolated_config

NOTEBOOK = Path(__file__).resolve().parents[1] / "notebooks/tts_api_demo.ipynb"

def batch_code():
    cells = json.loads(NOTEBOOK.read_text())["cells"]
    identifiers = ("three-tests-code", "three-tests-run-code", "three-tests-results-code")
    by_id = {cell["id"]: cell for cell in cells if cell["cell_type"] == "code"}
    assert all(identifier in by_id for identifier in identifiers)
    joined = "\n".join(isolated_cell_source(by_id[identifier]) for identifier in identifiers)
    assert joined.count("SUBMIT_SHOWCASE_JOBS = False") == 1
    return joined

class Response:
    def __init__(self, status_code=200, data=None, content=b"RIFF"):
        self.status_code = status_code
        self.data = data or {}
        self.content = content
        self.headers = {}
    def raise_for_status(self):
        if self.status_code >= 400:
            raise requests.HTTPError(f"HTTP {self.status_code}", response=self)
    def json(self):
        return self.data

class FakeRequests:
    HTTPError = requests.HTTPError
    RequestException = requests.RequestException
    def __init__(self, fail_first=False, recovered_model="voxcpm2"):
        self.posts = []
        self.gets = []
        self.fail_first = fail_first
        self.recovered_model = recovered_model
    def post(self, url, *, headers, json, timeout, allow_redirects=False):
        assert allow_redirects is False
        self.posts.append((url, headers, json, timeout))
        if self.fail_first:
            self.fail_first = False
            raise requests.Timeout("lost ACK")
        return Response(status_code=202, data={"job_id": f"{len(self.posts):032x}"})
    def get(self, url, *, headers, timeout, allow_redirects=False):
        assert allow_redirects is False
        self.gets.append(url)
        if url.endswith("/audio"):
            return Response(content=b"mock-wav")
        job_index = int(url.rsplit("/", 1)[-1], 16) - 1
        model = self.posts[job_index][2]["model"] if 0 <= job_index < len(self.posts) else self.recovered_model
        return Response(data={
            "job_id": url.rsplit("/", 1)[-1], "model": model, "status": "completed", "audio": {"duration_seconds": 1},
            "timing": {"inference_ms": 120}, "usage": {"realtime_factor": 0.12},
            "audio_quality": {"rms_dbfs": -20, "peak_dbfs": -3, "clipped_samples": 0},
        })

def context(fake):
    variables = {
        "hashlib": hashlib, "json": json, "uuid": uuid, "requests": fake,
        "time": time, "DISPLAY_LANGUAGE": "vi", "SELECTED_MODEL_ID": "voxcpm2",
        "_TTS_CONNECTION_READY": True,
        "TEXT_TO_SPEECH_GATEWAY_URL": "https://example.test",
        "AUTHENTICATED_REQUEST_HEADERS": {"Authorization": "Bearer test"},
        "SHOWCASE_INPUT_TEXTS": ["Xin chào.", "Đây là đoạn vừa để kiểm thử.", "Đây là đoạn dài hơn để kiểm thử ba ví dụ TTS."],
        "SHOWCASE_MODEL_IDS": ["voxcpm2"],
        "SHOWCASE_MODEL_CONFIGS": {"voxcpm2": {}},
        "model_catalog_scope": hashlib.sha256(json.dumps(["https://example.test", "Bearer test"], separators=(",", ":")).encode()).hexdigest(),
        "model_catalog_response": Response(data={"data": [
            {"id": "voxcpm2", "enabled": True, "model_config_schema": {"properties": {}}},
        ]}),
    }
    cells = json.loads(NOTEBOOK.read_text())["cells"]
    for language in ("en", "vi", "helper"):
        locale = next(c for c in cells if c["id"] == f"tts-locale-{language}-code")
        exec("".join(locale["source"]), variables)  # noqa: S102
    scope_cell = next(c for c in cells if c["id"] == "showcase-scope-code")
    exec("".join(scope_cell["source"]), variables)  # noqa: S102
    return isolated_config(variables, mode="classic")

def config_source_for_test(src, ctx):
    """Model edits to Step 6A's visible settings, not stale Step 3 globals."""
    lines = src.splitlines(keepends=True)
    for node in reversed(ast.parse(src).body):
        if isinstance(node, ast.Assign) and len(node.targets) == 1:
            target = node.targets[0]
            if isinstance(target, ast.Name) and target.id in (
                "SHOWCASE_INPUT_TEXTS", "SHOWCASE_MODEL_IDS", "SHOWCASE_MODEL_CONFIGS"
            ) and target.id in ctx:
                lines[node.lineno - 1:node.end_lineno] = [f"{target.id} = {ctx[target.id]!r}\n"]
    return "".join(lines)


def run(ctx, *, submit=False, recovered=None, run_id=None, restored_scope=None):
    src = config_source_for_test(batch_code(), ctx)
    if submit:
        src = src.replace("SUBMIT_SHOWCASE_JOBS = False", "SUBMIT_SHOWCASE_JOBS = True", 1)
    if recovered is not None:
        src = src.replace("SHOWCASE_RECOVERED_JOB_IDS = {}", f"SHOWCASE_RECOVERED_JOB_IDS = {recovered!r}", 1)
    if run_id is not None:
        src = src.replace('SHOWCASE_RUN_ID = "auto"', f"SHOWCASE_RUN_ID = {run_id!r}", 1)
    if restored_scope is not None:
        src = src.replace('SHOWCASE_RESTORED_SCOPE = ""', f"SHOWCASE_RESTORED_SCOPE = {restored_scope!r}", 1)
    scope_cell = next(c for c in json.loads(NOTEBOOK.read_text())["cells"] if c["id"] == "showcase-scope-code")
    exec("".join(scope_cell["source"]), ctx)  # noqa: S102
    exec(src, ctx)  # noqa: S102

@pytest.fixture
def mock_audio(monkeypatch):
    display = types.ModuleType("IPython.display")
    display.Audio = lambda **kwargs: kwargs
    display.Markdown = lambda text: text
    outputs = []
    display.display = outputs.append
    monkeypatch.setitem(sys.modules, "IPython.display", display)
    return outputs

def test_batch_settings_are_centralized():
    cells = json.loads(NOTEBOOK.read_text())["cells"]
    by_id = {cell["id"]: "".join(cell["source"]) for cell in cells}
    config = by_id["tts-config-code"]
    for name in ("CLASSIC_TEXTS", "SELECTED_MODELS", "SHOWCASE_OPTIONS"):
        assert name + " =" in config
    assert 'SHOWCASE_INPUT_TEXTS = copy.deepcopy(_TTS_CONFIG["classic_texts"])' in by_id["three-tests-code"]
    assert 'SHOWCASE_MODEL_CONFIGS = copy.deepcopy(_TTS_CONFIG["showcase_options"])' in by_id["three-tests-code"]


def test_advanced_batch_has_three_guided_offline_steps():
    cells = json.loads(NOTEBOOK.read_text())["cells"]
    identifiers = ("three-tests-code", "three-tests-run-code", "three-tests-results-code")
    for identifier in identifiers:
        positions = [i for i, cell in enumerate(cells) if cell.get("id") == identifier]
        assert len(positions) == 1
        index = positions[0]
        assert cells[index]["cell_type"] == "code"
        assert cells[index - 1]["cell_type"] == "markdown"
        en = "".join(cells[index - 2]["source"])
        vi = "".join(cells[index - 1]["source"])
        assert "### English" in en and "### Tiếng Việt" not in en
        assert "### Tiếng Việt" in vi and "### English" not in vi
        assert "#### Expected result" in en and "#### Kết quả cần thấy" in vi
        assert len("".join(cells[index]["source"]).splitlines()) < 180
        assert cells[index]["outputs"] == []


def test_step_6b_rerun_alone_polls_accepted_jobs_without_post(mock_audio):
    """Jupyter reruns 6B alone; 6A's old job list is intentionally not refreshed."""
    cells = json.loads(NOTEBOOK.read_text())["cells"]
    by_id = {cell["id"]: isolated_cell_source(cell) for cell in cells}
    setup = by_id["three-tests-code"].replace(
        "SUBMIT_SHOWCASE_JOBS = False", "SUBMIT_SHOWCASE_JOBS = True", 1
    )
    runner = by_id["three-tests-run-code"]
    summary = by_id["three-tests-results-code"]
    fake = FakeRequests()
    ctx = context(fake)
    exec(setup, ctx)  # noqa: S102
    assert fake.posts == []
    exec(runner, ctx)  # noqa: S102
    assert len(fake.posts) == 3
    assert len(ctx["showcase_results"]) == 3
    assert all(job_id is None for _, _, _, job_id in ctx["example_jobs"])
    exec(runner, ctx)  # noqa: S102
    assert len(fake.posts) == 3  # Critical: zero extra POST when 6A was not rerun.
    assert len(ctx["showcase_results"]) == 3
    assert len(ctx["_TTS_SHOWCASE_BATCH"]["jobs"]) == 3
    exec(summary, ctx)  # noqa: S102
    assert mock_audio


def test_step_6b_partial_batch_interruption_reuses_prior_acknowledgement(mock_audio, tmp_path, monkeypatch):
    """A failed second POST must not resubmit the already accepted first job."""
    class FailSecondPost(FakeRequests):
        def post(self, url, *, headers, json, timeout, allow_redirects=False):
            assert allow_redirects is False
            if len(self.posts) == 1:
                self.posts.append((url, headers, json, timeout))
                raise requests.Timeout("lost second acknowledgement")
            return super().post(url, headers=headers, json=json, timeout=timeout)

    cells = json.loads(NOTEBOOK.read_text())["cells"]
    by_id = {cell["id"]: isolated_cell_source(cell) for cell in cells}
    setup = by_id["three-tests-code"].replace(
        "SUBMIT_SHOWCASE_JOBS = False", "SUBMIT_SHOWCASE_JOBS = True", 1
    )
    runner = by_id["three-tests-run-code"]
    fake = FailSecondPost()
    ctx = context(fake)
    ctx["_TTS_CONFIG"]["export"] = True
    monkeypatch.chdir(tmp_path)
    exec(setup, ctx)  # noqa: S102
    with pytest.raises(requests.Timeout):
        exec(runner, ctx)  # noqa: S102
    assert len(fake.posts) == 2
    directory, = (path for path in tmp_path.iterdir() if path.is_dir())
    manifest = json.loads((directory / "manifest.json").read_text())
    assert manifest == {"schema_version": 1, "partial": True, "record_count": 1,
                        "completed_count": 1, "wav_count": 1,
                        "mock_result_count": 0, "non_speech_count": 0,
                        "unknown_mock_flag_count": 1, "unknown_speech_flag_count": 1}
    entries = json.loads((directory / "results.json").read_text())
    assert "job_id" not in entries[0]
    assert (directory / entries[0]["wav_file"]).read_bytes() == b"mock-wav"
    assert len(ctx["_TTS_SHOWCASE_BATCH"]["jobs"]) == 1
    exec(runner, ctx)  # noqa: S102
    assert len(fake.posts) == 4  # 1 accepted, 1 uncertain, 1 retry, 1 new.
    assert fake.posts[1][1]["Idempotency-Key"] == fake.posts[2][1]["Idempotency-Key"]
    assert len(ctx["_TTS_SHOWCASE_BATCH"]["jobs"]) == 3
    assert len(ctx["showcase_results"]) == 3


@pytest.mark.parametrize("changed", [
    "text", "config", "gateway", "token", "run_id", "model_list",
])
def test_step_6b_rejects_post_setup_scope_drift_before_network(mock_audio, changed):
    """Run 6A, mutate one live variable, then execute 6B separately."""
    cells = json.loads(NOTEBOOK.read_text())["cells"]
    by_id = {cell["id"]: isolated_cell_source(cell) for cell in cells}
    setup = by_id["three-tests-code"].replace(
        "SUBMIT_SHOWCASE_JOBS = False", "SUBMIT_SHOWCASE_JOBS = True", 1
    )
    fake = FakeRequests()
    ctx = context(fake)
    exec(setup, ctx)  # noqa: S102
    assert fake.posts == fake.gets == []

    if changed == "text":
        ctx["SHOWCASE_INPUT_TEXTS"][0] = "Nội dung đã chỉnh sửa"
    elif changed == "config":
        ctx["SHOWCASE_MODEL_CONFIGS"]["voxcpm2"]["new_option"] = 0.5
    elif changed == "gateway":
        ctx["TEXT_TO_SPEECH_GATEWAY_URL"] = "https://different.example"
    elif changed == "token":
        ctx["AUTHENTICATED_REQUEST_HEADERS"]["Authorization"] = "Bearer changed"
    elif changed == "run_id":
        ctx["SHOWCASE_RUN_ID"] = "new-run-id-valid"
    elif changed == "model_list":
        ctx["SHOWCASE_MODEL_IDS"].append("moss-tts-v1.5")

    with pytest.raises(ValueError, match="[Ss]cope"):
        exec(by_id["three-tests-run-code"], ctx)  # noqa: S102
    assert fake.posts == fake.gets == []


def test_step_6b_accepted_jobs_drift_blocks_poll_to_changed_gateway(mock_audio):
    cells = json.loads(NOTEBOOK.read_text())["cells"]
    by_id = {cell["id"]: isolated_cell_source(cell) for cell in cells}
    setup = by_id["three-tests-code"].replace(
        "SUBMIT_SHOWCASE_JOBS = False", "SUBMIT_SHOWCASE_JOBS = True", 1
    )
    fake = FakeRequests()
    ctx = context(fake)
    exec(setup, ctx)  # noqa: S102
    exec(by_id["three-tests-run-code"], ctx)  # noqa: S102
    assert len(fake.posts) == 3
    prior_gets = len(fake.gets)
    ctx["TEXT_TO_SPEECH_GATEWAY_URL"] = "https://other.example"
    with pytest.raises(ValueError, match="[Ss]cope"):
        exec(by_id["three-tests-run-code"], ctx)  # noqa: S102
    assert len(fake.posts) == 3 and len(fake.gets) == prior_gets


def test_step_6b_guard_still_applies_if_submit_flag_is_toggled_off(mock_audio):
    cells = json.loads(NOTEBOOK.read_text())["cells"]
    by_id = {cell["id"]: isolated_cell_source(cell) for cell in cells}
    setup = by_id["three-tests-code"].replace(
        "SUBMIT_SHOWCASE_JOBS = False", "SUBMIT_SHOWCASE_JOBS = True", 1
    )
    fake = FakeRequests()
    ctx = context(fake)
    exec(setup, ctx)  # noqa: S102
    ctx["SUBMIT_SHOWCASE_JOBS"] = False
    ctx["TEXT_TO_SPEECH_GATEWAY_URL"] = "https://changed.example"
    with pytest.raises(ValueError, match="[Ss]cope"):
        exec(by_id["three-tests-run-code"], ctx)  # noqa: S102
    assert fake.posts == fake.gets == []


def test_step_6b_get_only_recovery_still_has_no_post(mock_audio):
    """A recovery-only run works even without a saved batch state."""
    cells = json.loads(NOTEBOOK.read_text())["cells"]
    by_id = {cell["id"]: isolated_cell_source(cell) for cell in cells}
    setup = by_id["three-tests-code"].replace(
        "SHOWCASE_RECOVERED_JOB_IDS = {}",
        "SHOWCASE_RECOVERED_JOB_IDS = {'voxcpm2:1': '00000000000000000000000000000001'}",
        1,
    )
    fake = FakeRequests()
    ctx = context(fake)
    exec(setup, ctx)  # noqa: S102
    exec(by_id["three-tests-run-code"], ctx)  # noqa: S102
    assert fake.posts == []
    assert len(ctx["showcase_results"]) == 1


def test_default_is_three_example_dry_run_with_zero_posts(capsys):
    fake = FakeRequests()
    ctx = context(fake)
    run(ctx)
    assert not fake.posts and not fake.gets
    assert ctx["showcase_results"] == []
    assert len(ctx["SHOWCASE_INPUT_TEXTS"]) == 3
    output = capsys.readouterr().out
    assert all(sample not in output for sample in ctx["SHOWCASE_INPUT_TEXTS"])


def test_batch_defaults_to_enabled_catalog_models(monkeypatch):
    for name in ("TEXT_TO_SPEECH_EXISTING_JOB_ID", "TEXT_TO_SPEECH_REQUEST_ID", "TEXT_TO_SPEECH_REQUEST_SCOPE"):
        monkeypatch.delenv(name, raising=False)
    fake = FakeRequests()
    ctx = context(fake)
    ctx["os"] = os
    ctx["model_catalog_response"].data["data"].append(
        {"id": "higgs-tts-3", "enabled": False, "model_config_schema": {"properties": {}}},
    )
    for name in ("SHOWCASE_INPUT_TEXTS", "SHOWCASE_MODEL_IDS", "SHOWCASE_MODEL_CONFIGS"):
        ctx.pop(name, None)
    run(ctx)
    assert ctx["SHOWCASE_MODEL_IDS"] == ["voxcpm2"]

def test_three_distinct_jobs_and_safe_replay(mock_audio):
    fake = FakeRequests()
    ctx = context(fake)
    run(ctx, submit=True)
    assert len(fake.posts) == 3
    assert len({p[1]["Idempotency-Key"] for p in fake.posts}) == 3
    assert [p[2]["input"] for p in fake.posts] == ctx["SHOWCASE_INPUT_TEXTS"]
    assert len(ctx["showcase_results"]) == 3
    run(ctx, submit=True)
    assert len(fake.posts) == 3
    assert len(ctx["showcase_results"]) == 3

def test_too_long_is_rejected_before_any_post(mock_audio):
    fake = FakeRequests()
    ctx = context(fake)
    ctx["SHOWCASE_INPUT_TEXTS"][2] = "x" * 10000
    with pytest.raises(ValueError, match="1–1.500"):
        run(ctx, submit=True)
    assert fake.posts == []

def test_lost_ack_uses_same_idempotency_key(mock_audio):
    fake = FakeRequests(fail_first=True)
    ctx = context(fake)
    with pytest.raises(requests.Timeout):
        run(ctx, submit=True)
    key = fake.posts[0][1]["Idempotency-Key"]
    run(ctx, submit=True)
    assert len(fake.posts) == 4
    assert fake.posts[1][1]["Idempotency-Key"] == key

def test_recovery_never_posts(mock_audio):
    fake = FakeRequests()
    ctx = context(fake)
    ctx["SHOWCASE_MODEL_IDS"] = []
    run(ctx, submit=True, recovered={"voxcpm2:1": f"{1:032x}"})
    assert not fake.posts
    assert len(ctx["showcase_results"]) == 1


def test_recovery_rejects_mismatched_model_before_downloading_audio(mock_audio):
    fake = FakeRequests(recovered_model="higgs-tts-3")
    ctx = context(fake)
    with pytest.raises(ValueError, match="moss-tts-v1.5.*higgs-tts-3"):
        run(ctx, recovered={"moss-tts-v1.5:1": f"{1:032x}"})
    assert fake.posts == []
    assert len(fake.gets) == 1 and not fake.gets[0].endswith("/audio")
    assert ctx["showcase_results"] == []
    assert mock_audio == []


def test_batch_summary_uses_server_timing_and_audio_quality(mock_audio):
    run(context(FakeRequests()), recovered={"voxcpm2:1": f"{1:032x}"})
    assert "| 120 | 0.12 | -20 | -3 | 0 |" in mock_audio[-1]


@pytest.mark.parametrize("submit", [False, True])
def test_recovery_rejects_missing_job_id_before_network_io(mock_audio, submit):
    fake = FakeRequests()
    with pytest.raises(ValueError, match="job ID"):
        run(context(fake), submit=submit, recovered={"voxcpm2:1": f"{1:032x}", "voxcpm2:2": None})
    assert fake.posts == fake.gets == []


def test_restored_batch_requires_matching_scope_before_post(mock_audio):
    fake = FakeRequests(fail_first=True)
    initial = context(fake)
    with pytest.raises(requests.Timeout):
        run(initial, submit=True)
    original = initial["_TTS_SHOWCASE_BATCH"]
    with pytest.raises(ValueError, match="scope"):
        run(context(fake), submit=True, run_id=original["id"])
    for drift in (
        {"TEXT_TO_SPEECH_GATEWAY_URL": "https://different.example"},
        {"AUTHENTICATED_REQUEST_HEADERS": {"Authorization": "Bearer another-client"}},
        {"SHOWCASE_INPUT_TEXTS": ["changed", "two", "three"]},
    ):
        with pytest.raises(ValueError, match="scope"):
            run(context(fake) | drift, submit=True, run_id=original["id"], restored_scope=original["scope"])
    assert len(fake.posts) == 1
    run(context(fake), submit=True, run_id=original["id"], restored_scope=original["scope"])
    assert fake.posts[0][1]["Idempotency-Key"] == fake.posts[1][1]["Idempotency-Key"]


def test_batch_preview_can_be_edited_before_first_submission(mock_audio):
    fake = FakeRequests()
    ctx = context(fake)
    run(ctx)
    ctx["SHOWCASE_INPUT_TEXTS"][0] = "Một nội dung mới"
    run(ctx, submit=True)
    assert fake.posts[0][2]["input"] == "Một nội dung mới"


def test_batch_can_replace_opted_in_draft_before_step_6b(mock_audio):
    fake = FakeRequests()
    ctx = context(fake)
    cells = json.loads(NOTEBOOK.read_text())["cells"]
    by_id = {cell["id"]: isolated_cell_source(cell) for cell in cells}
    setup = by_id["three-tests-code"].replace("SUBMIT_SHOWCASE_JOBS = False", "SUBMIT_SHOWCASE_JOBS = True")
    exec(config_source_for_test(setup, ctx), ctx)  # noqa: S102
    first_id = ctx["SHOWCASE_RUN_ID"]

    ctx["SHOWCASE_INPUT_TEXTS"][0] = "Bản nháp mới trước lần gửi đầu tiên."
    exec(config_source_for_test(setup, ctx), ctx)  # noqa: S102
    assert fake.posts == []
    assert ctx["SHOWCASE_RUN_ID"] != first_id

    exec(by_id["three-tests-run-code"], ctx)  # noqa: S102
    assert len(fake.posts) == 3
    assert fake.posts[0][2]["input"] == "Bản nháp mới trước lần gửi đầu tiên."


@pytest.mark.parametrize("mode", ["submission", "recovery"])
def test_failed_step_6a_blocks_stale_step_6b(mock_audio, mode):
    fake = FakeRequests()
    ctx = context(fake)
    cells = json.loads(NOTEBOOK.read_text())["cells"]
    by_id = {cell["id"]: isolated_cell_source(cell) for cell in cells}
    setup = by_id["three-tests-code"]
    if mode == "submission":
        setup = setup.replace("SUBMIT_SHOWCASE_JOBS = False", "SUBMIT_SHOWCASE_JOBS = True", 1)
    else:
        setup = setup.replace(
            "SHOWCASE_RECOVERED_JOB_IDS = {}",
            'SHOWCASE_RECOVERED_JOB_IDS = {"voxcpm2:1": "a" * 32}',
            1,
        )
    setup = config_source_for_test(setup, ctx)
    exec(setup, ctx)  # noqa: S102
    assert ctx["example_jobs"]
    assert ctx["_TTS_SHOWCASE_BATCH_READY"]
    if mode == "submission":
        setup = setup.replace('SHOWCASE_RUN_ID = "auto"', f'SHOWCASE_RUN_ID = {ctx["SHOWCASE_RUN_ID"]!r}', 1)
        scope = ctx["_TTS_SHOWCASE_BATCH"]["scope"]
        setup = setup.replace('SHOWCASE_RESTORED_SCOPE = ""', f"SHOWCASE_RESTORED_SCOPE = {scope!r}", 1)
    invalid = setup.replace("SHOWCASE_POLL_TIMEOUT = 1200", "SHOWCASE_POLL_TIMEOUT = 0", 1)
    with pytest.raises(ValueError):
        exec(invalid, ctx)  # noqa: S102
    with pytest.raises(ValueError, match="Bước 6A"):
        exec(by_id["three-tests-run-code"], ctx)  # noqa: S102
    assert fake.posts == []
    assert fake.gets == []
    exec(setup, ctx)  # noqa: S102
    exec(by_id["three-tests-run-code"], ctx)  # noqa: S102
    assert len(fake.posts) == (3 if mode == "submission" else 0)
    assert fake.gets


def test_two_models_receive_same_three_texts_without_extra_posts(mock_audio):
    fake = FakeRequests()
    ctx = context(fake)
    ctx["SHOWCASE_MODEL_IDS"] = ["voxcpm2", "moss-tts-v1.5"]
    ctx["SHOWCASE_MODEL_CONFIGS"] = {"voxcpm2": {}, "moss-tts-v1.5": {}}
    ctx["model_catalog_response"] = Response(data={"data": [
        {"id": "voxcpm2", "enabled": True, "model_config_schema": {"properties": {}}},
        {"id": "moss-tts-v1.5", "enabled": True, "model_config_schema": {"properties": {}}},
    ]})
    run(ctx, submit=True)
    assert len(fake.posts) == 6
    assert len({post[1]["Idempotency-Key"] for post in fake.posts}) == 6
    assert [p[2]["input"] for p in fake.posts[:3]] == ctx["SHOWCASE_INPUT_TEXTS"]
    assert [p[2]["input"] for p in fake.posts[3:]] == ctx["SHOWCASE_INPUT_TEXTS"]
    run(ctx, submit=True)
    assert len(fake.posts) == 6


@pytest.mark.parametrize(
    ("schema", "options"),
    [
        ({"inference_timesteps": {"type": "integer", "minimum": 4, "maximum": 30}},
         {"inference_timesteps": 2}),
        ({"inference_timesteps": {"type": "integer", "minimum": 4, "maximum": 30}},
         {"inference_timesteps": "ten"}),
        ({"voice_description": {"type": "string", "enum": ["neutral", "bright"]}},
         {"voice_description": "unsupported"}),
        ({"speaker": {"type": "object", "properties": {"style": {
            "type": "string", "enum": ["neutral", "bright"]}}, "required": ["style"]}},
         {"speaker": {"style": "unsupported"}}),
    ],
)
def test_step6a_rejects_invalid_catalog_schema_options_before_post(schema, options):
    fake = FakeRequests()
    ctx = context(fake)
    ctx["SHOWCASE_MODEL_CONFIGS"] = {"voxcpm2": options}
    ctx["model_catalog_response"].data["data"][0]["model_config_schema"] = {
        "type": "object", "properties": schema
    }
    with pytest.raises(ValueError, match="Tham số model không hợp lệ"):
        run(ctx, submit=True)
    assert fake.posts == []


def test_step6a_accepts_valid_catalog_schema_options(mock_audio):
    fake = FakeRequests()
    ctx = context(fake)
    ctx["SHOWCASE_MODEL_CONFIGS"] = {"voxcpm2": {"inference_timesteps": 10}}
    ctx["model_catalog_response"].data["data"][0]["model_config_schema"] = {
        "type": "object",
        "properties": {"inference_timesteps": {"type": "integer", "minimum": 4, "maximum": 30}},
    }
    run(ctx)
    assert fake.posts == []


@pytest.mark.parametrize("changed_field", ["gateway", "credential"])
def test_optional_batch_requires_catalog_from_current_connection(
    mock_audio, changed_field,
):
    fake = FakeRequests()
    ctx = context(fake)
    if changed_field == "gateway":
        ctx["TEXT_TO_SPEECH_GATEWAY_URL"] = "https://different.example.test"
    else:
        ctx["AUTHENTICATED_REQUEST_HEADERS"]["Authorization"] = "Bearer different"
    with pytest.raises(ValueError, match="scope"):
        run(ctx, submit=True)
    assert fake.posts == []


def test_optional_batch_get_only_recovery_allows_stale_catalog_scope(mock_audio):
    fake = FakeRequests()
    ctx = context(fake)
    ctx["TEXT_TO_SPEECH_GATEWAY_URL"] = "https://different.example.test"
    run(ctx, recovered={"voxcpm2:1": "0" * 31 + "1"})
    assert fake.posts == []
    assert len(ctx["showcase_results"]) == 1



@pytest.mark.parametrize("terminal_status", ["failed", "indeterminate"])
def test_step_6c_reports_noncompleted_batch_without_network(mock_audio, terminal_status):
    """A terminal job failure must remain reportable without more network calls."""
    cells = json.loads(NOTEBOOK.read_text())["cells"]
    by_id = {cell["id"]: isolated_cell_source(cell) for cell in cells}

    class TerminalStatusRequests(FakeRequests):
        def get(self, url, *, headers, timeout, allow_redirects=False):
            assert allow_redirects is False
            if url.endswith("/audio"):
                raise AssertionError("Noncompleted jobs must not download audio")
            self.gets.append(url)
            return Response(data={"job_id": url.rsplit("/", 1)[-1], "model": "voxcpm2", "status": terminal_status})

    fake = TerminalStatusRequests()
    ctx = context(fake)
    setup = by_id["three-tests-code"].replace(
        "SUBMIT_SHOWCASE_JOBS = False", "SUBMIT_SHOWCASE_JOBS = True", 1
    )
    exec(setup, ctx)  # noqa: S102
    with pytest.raises(RuntimeError, match="Job lỗi|Failed or indeterminate"):
        exec(by_id["three-tests-run-code"], ctx)  # noqa: S102

    assert len(fake.posts) == 1
    assert len(ctx["showcase_results"]) == 1
    previous_network_calls = (len(fake.posts), len(fake.gets))
    exec(by_id["three-tests-results-code"], ctx)  # noqa: S102
    assert previous_network_calls == (len(fake.posts), len(fake.gets))
    assert mock_audio
    summary = mock_audio[-1]
    assert f"| {terminal_status} |" in summary
    assert "N/A" in summary


def test_get_only_recovery_continues_after_noncompleted_jobs(mock_audio):
    class RecoveryRequests(FakeRequests):
        def get(self, url, *, headers, timeout, allow_redirects=False):
            assert allow_redirects is False
            self.gets.append(url)
            status = "failed" if url.endswith("1") else "indeterminate"
            return Response(data={"job_id": url.rsplit("/", 1)[-1], "model": "voxcpm2", "status": status})

    fake = RecoveryRequests()
    ctx = context(fake)
    run(ctx, recovered={"voxcpm2:1": "0" * 31 + "1",
                        "voxcpm2:2": "0" * 31 + "2"})
    assert fake.posts == []
    assert len(fake.gets) == 2
    assert [entry["status"] for entry in ctx["showcase_results"]] == [
        "failed", "indeterminate",
    ]


@pytest.mark.parametrize("change", [
    {"TEXT_TO_SPEECH_GATEWAY_URL": "https://other.example.test"},
    {"AUTHENTICATED_REQUEST_HEADERS": {"Authorization": "Bearer other"}},
])
def test_fresh_kernel_batch_recovery_binds_connection(mock_audio, change):
    cells = {c["id"]: isolated_cell_source(c) for c in json.loads(NOTEBOOK.read_text())["cells"]}
    setup = cells["three-tests-code"].replace(
        "SHOWCASE_RECOVERED_JOB_IDS = {}", "SHOWCASE_RECOVERED_JOB_IDS = {'voxcpm2:1': '" + "a" * 32 + "'}", 1
    )
    fake = FakeRequests()
    ctx = context(fake)
    for name in ("SELECTED_MODEL_ID", "model_catalog_response", "model_catalog_scope",
                 "SHOWCASE_INPUT_TEXTS", "SHOWCASE_MODEL_IDS", "SHOWCASE_MODEL_CONFIGS"):
        ctx.pop(name, None)
    exec(setup, ctx)  # noqa: S102
    assert fake.gets == fake.posts == []
    ctx.update(change)
    with pytest.raises(ValueError, match="[Ss]cope"):
        exec(cells["three-tests-run-code"], ctx)  # noqa: S102
    assert fake.gets == fake.posts == []
    exec(setup, ctx)  # noqa: S102
    exec(cells["three-tests-run-code"], ctx)  # noqa: S102
    assert fake.posts == []
    assert len(fake.gets) == 2
    assert ctx["showcase_results"][0]["status"] == "completed"

@pytest.mark.parametrize("stage", ["post", "poll", "audio"])
def test_batch_redirect_is_not_followed(mock_audio, stage):
    class Redirected(FakeRequests):
        def post(self, url, *, headers, json, timeout, allow_redirects=False):
            assert allow_redirects is False
            if stage == "post":
                self.posts.append((url, headers, json, timeout))
                return Response(status_code=307)
            return super().post(url, headers=headers, json=json, timeout=timeout)

        def get(self, url, *, headers, timeout, allow_redirects=False):
            assert allow_redirects is False
            if (stage == "audio" and url.endswith("/audio")) or (
                stage == "poll" and not url.endswith("/audio")
            ):
                self.gets.append(url)
                return Response(status_code=308)
            return super().get(url, headers=headers, timeout=timeout)

    fake = Redirected()
    ctx = context(fake)
    with pytest.raises(requests.HTTPError, match="Đã từ chối chuyển hướng"):
        run(ctx, submit=True)
    assert len(fake.posts) == 1
    assert len(fake.gets) == {"post": 0, "poll": 1, "audio": 2}[stage]
    assert mock_audio == []
    assert ctx["_TTS_SHOWCASE_BATCH"]["ack"]["voxcpm2:1"] == (
        "uncertain" if stage == "post" else "accepted"
    )


def test_batch_summary_keeps_timing_and_safe_terminal_diagnostics(mock_audio, capsys):
    class Terminal(FakeRequests):
        def get(self, url, *, headers, timeout, allow_redirects=False):
            assert allow_redirects is False
            self.gets.append(url)
            return Response(data={
                "job_id": url.rsplit("/", 1)[-1], "model": "voxcpm2", "status": "failed",
                "timing": {"queue_wait_ms": 0, "worker_wall_ms": 50, "total_ms": 51},
                "usage": {"input_characters": 12},
                "diagnostics": {"error_code": "worker_error", "events": [{"category": "job_claimed"}],
                                "warnings": [], "raw_exception": "SECRET-NOT-DISPLAYED"},
            })

    fake = Terminal()
    run(context(fake), recovered={"voxcpm2:1": "a" * 32})
    assert fake.posts == [] and len(fake.gets) == 1
    assert "| voxcpm2 | 1 | 12 | 0 | 50 | 51 | worker_error |" in mock_audio[-1]
    out = capsys.readouterr().out
    assert "job_claimed" in out and "worker_error" in out
    assert "SECRET-NOT-DISPLAYED" not in out


@pytest.mark.parametrize(("language", "message"), [
    ("en", "Unexpected acknowledgement; retain original key and run ID"),
    ("vi", "Phản hồi xác nhận không hợp lệ; giữ key và run ID ban đầu"),
])
def test_batch_invalid_acknowledgement_is_localized_and_retains_key(language, message):
    class InvalidAck(FakeRequests):
        def post(self, url, *, headers, json, timeout, allow_redirects=False):
            super().post(url, headers=headers, json=json, timeout=timeout,
                         allow_redirects=allow_redirects)
            return Response(status_code=202, data={"job_id": "invalid"})

    fake = InvalidAck()
    ctx = context(fake)
    ctx["DISPLAY_LANGUAGE"] = language
    with pytest.raises(ValueError, match=message):
        run(ctx, submit=True)
    saved = ctx["_TTS_SHOWCASE_BATCH"]
    assert saved["ack"] == {"voxcpm2:1": "uncertain"}
    assert not saved["jobs"]
    assert len(fake.posts) == 1 and not fake.gets
    key = fake.posts[0][1]["Idempotency-Key"]
    assert key == "nb-" + hashlib.sha256(
        f"{saved['id']}:voxcpm2:1".encode()
    ).hexdigest()[:48]


@pytest.mark.parametrize("language", ["en", "vi"])
@pytest.mark.parametrize("body", [{}, [], None, "not-json"])
def test_batch_malformed_ack_retains_key(language, body):
    class Malformed(FakeRequests):
        def post(self, url, *, headers, json, timeout, allow_redirects=False):
            response = super().post(url, headers=headers, json=json, timeout=timeout,
                                    allow_redirects=allow_redirects)
            response.data = body
            if body == "not-json":
                def invalid():
                    raise ValueError("invalid JSON")
                response.json = invalid
            return response

    fake = Malformed()
    ctx = context(fake)
    ctx["DISPLAY_LANGUAGE"] = language
    with pytest.raises(ValueError, match="Unexpected acknowledgement|Phản hồi xác nhận không hợp lệ"):
        run(ctx, submit=True)
    saved = ctx["_TTS_SHOWCASE_BATCH"]
    assert saved["ack"] == {"voxcpm2:1": "uncertain"} and not saved["jobs"]
    assert len(fake.posts) == 1 and not fake.gets
    assert fake.posts[0][1]["Idempotency-Key"] == "nb-" + hashlib.sha256(
        f"{saved['id']}:voxcpm2:1".encode()
    ).hexdigest()[:48]


@pytest.mark.parametrize("timeout,expected", [(1200, [900, 300]), (300, [300])])
def test_batch_respects_long_retry_after(timeout, expected):
    class Limited(FakeRequests):
        def get(self, url, *, headers, timeout, allow_redirects=False):
            self.gets.append(url)
            response = Response(status_code=429)
            response.headers = {"Retry-After": "900"}
            return response

    class Clock:
        def __init__(self):
            self.sleeps = []
        def monotonic(self):
            return sum(self.sleeps)
        def sleep(self, seconds):
            self.sleeps.append(seconds)

    fake = Limited()
    ctx = context(fake)
    clock = Clock()
    ctx["time"] = clock
    src = config_source_for_test(batch_code(), ctx).replace(
        "SHOWCASE_RECOVERED_JOB_IDS = {}", 'SHOWCASE_RECOVERED_JOB_IDS = {"voxcpm2:1": "' + "a" * 32 + '"}', 1
    ).replace("SHOWCASE_POLL_TIMEOUT = 1200", f"SHOWCASE_POLL_TIMEOUT = {timeout}", 1)
    with pytest.raises(RuntimeError, match="Hết thời gian poll"):
        exec(src, ctx)  # noqa: S102
    assert clock.sleeps == expected
    assert len(fake.gets) == len(expected) and not fake.posts


@pytest.mark.parametrize("wrong_id", ["b" * 32, None])
def test_batch_rejects_wrong_status_identity_before_audio(wrong_id):
    class WrongIdentity(FakeRequests):
        def get(self, url, *, headers, timeout, allow_redirects=False):
            assert not url.endswith("/audio")
            self.gets.append(url)
            return Response(data={"job_id": wrong_id, "model": "voxcpm2", "status": "completed"})

    fake = WrongIdentity()
    ctx = context(fake)
    with pytest.raises(ValueError, match="Danh tính job"):
        run(ctx, recovered={"voxcpm2:1": "a" * 32})
    assert len(fake.gets) == 1 and not fake.posts


@pytest.mark.parametrize(("language", "message"), [
    ("en", "Options supplied for unselected model IDs"),
    ("vi", "Có cấu hình cho model ID chưa được chọn"),
])
@pytest.mark.parametrize("unselected", ["voxcmp2", "moss-tts-v1.5"])
@pytest.mark.parametrize("submit", [False, True])
def test_batch_rejects_unselected_model_config_before_network(language, message, unselected, submit):
    fake = FakeRequests()
    ctx = context(fake)
    ctx["DISPLAY_LANGUAGE"] = language
    ctx["SHOWCASE_MODEL_CONFIGS"] = {unselected: {"cfg_value": 3.0}}
    ctx["model_catalog_response"].data["data"].append(
        {"id": "moss-tts-v1.5", "enabled": True, "model_config_schema": {"properties": {}}}
    )
    with pytest.raises(ValueError, match=message):
        run(ctx, submit=submit)
    assert not ctx["_TTS_SHOWCASE_BATCH_READY"]
    assert fake.posts == [] and fake.gets == []

def showcase_context(fake, mode="full", disabled=()):
    from tts_inference.contracts import ModelID, model_manifest

    ctx = context(fake)
    for name in ("SHOWCASE_INPUT_TEXTS", "SHOWCASE_MODEL_IDS", "SHOWCASE_MODEL_CONFIGS"):
        ctx.pop(name, None)
    ctx["model_catalog_response"] = Response(data={"data": [
        dict(model_manifest(model), enabled=model.value not in disabled) for model in ModelID
    ]})
    cells = json.loads(NOTEBOOK.read_text())["cells"]
    by_id = {cell["id"]: isolated_cell_source(cell) for cell in cells}
    exec(by_id["showcase-mode-code"], ctx)  # noqa: S102
    ctx["SHOWCASE_MODE"] = mode
    return ctx, by_id


@pytest.mark.parametrize(("mode", "count"), [("quick", 3), ("multilingual", 18), ("full", 24)])
def test_showcase_modes_exact_plan_and_safe_replay(mock_audio, mode, count):
    fake = FakeRequests()
    ctx, _ = showcase_context(fake, mode)
    run(ctx)
    assert not fake.posts and not fake.gets
    assert len(ctx["SHOWCASE_JOB_PLAN"]) == count
    run(ctx, submit=True)
    assert len(fake.posts) == len(ctx["showcase_results"]) == count
    assert len(ctx["showcase_audio"]) == count
    assert len({post[1]["Idempotency-Key"] for post in fake.posts}) == count
    run(ctx, submit=True)
    assert len(fake.posts) == count
    if mode == "full":
        for model in ctx["SHOWCASE_MODEL_IDS"]:
            posts = [post[2] for post in fake.posts if post[2]["model"] == model]
            assert len(posts) == 8
            assert [p["input"] for p in posts[:6]] == [c["text"] for c in ctx["SHOWCASE_CASES"][:6]]
            assert posts[6]["input"] == posts[7]["input"]
            assert posts[6]["model_config"] != posts[7]["model_config"]


def test_showcase_disabled_model_omits_shared_and_targeted_cases(mock_audio):
    fake = FakeRequests()
    ctx, _ = showcase_context(fake, disabled=("higgs-tts-3",))
    run(ctx, submit=True)
    assert len(fake.posts) == 16
    assert all(post[2]["model"] != "higgs-tts-3" for post in fake.posts)


def test_showcase_invalid_targeted_option_rejected_before_post():
    fake = FakeRequests()
    ctx, _ = showcase_context(fake)
    ctx["SHOWCASE_CASES"][8]["model_config"]["emotion"] = "unsupported"
    with pytest.raises(ValueError, match="Tham số ví dụ không hợp lệ"):
        run(ctx, submit=True)
    assert fake.posts == fake.gets == []


def test_showcase_case_scope_drift_blocks_network():
    fake = FakeRequests()
    ctx, by_id = showcase_context(fake)
    exec(by_id["three-tests-code"].replace("SUBMIT_SHOWCASE_JOBS = False", "SUBMIT_SHOWCASE_JOBS = True"), ctx)  # noqa: S102
    ctx["SHOWCASE_CASES"][8]["model_config"]["emotion"] = "sadness"
    with pytest.raises(ValueError, match="[Ss]cope"):
        exec(by_id["three-tests-run-code"], ctx)  # noqa: S102
    assert fake.posts == fake.gets == []


def test_showcase_known_case_12_recovery_is_get_only(mock_audio):
    fake = FakeRequests()
    ctx, _ = showcase_context(fake, "quick")
    run(ctx, recovered={"voxcpm2:12": "0" * 31 + "1"})
    assert not fake.posts
    assert len(ctx["showcase_results"]) == 1
    assert "input" not in ctx["showcase_results"][0]


def test_showcase_export_is_opt_in_and_excludes_job_ids(mock_audio, tmp_path, monkeypatch):
    fake = FakeRequests()
    ctx, by_id = showcase_context(fake, "quick")
    run(ctx, submit=True)
    monkeypatch.chdir(tmp_path)
    exec(by_id["showcase-export-code"], ctx)  # noqa: S102
    assert not list(tmp_path.iterdir())
    exec(by_id["showcase-export-code"].replace("EXPORT_SHOWCASE = False", "EXPORT_SHOWCASE = True"), ctx)  # noqa: S102
    directory, = (path for path in tmp_path.iterdir() if path.is_dir())
    entries = json.loads((directory / "results.json").read_text())
    assert len(entries) == 3
    assert all("job_id" not in row for row in entries)
    for entry in entries:
        raw = (directory / entry["wav_file"]).read_bytes()
        assert raw == b"mock-wav"
        assert hashlib.sha256(raw).hexdigest() == entry["wav_sha256"]
    assert (directory / "results.csv").is_file()
    manifest = json.loads((directory / "manifest.json").read_text())
    assert manifest == {"schema_version": 1, "partial": False, "record_count": 3,
                        "completed_count": 3, "wav_count": 3,
                        "mock_result_count": 0, "non_speech_count": 0,
                        "unknown_mock_flag_count": 3, "unknown_speech_flag_count": 3}
    import zipfile

    archive = directory.with_suffix(".zip")
    assert archive.is_file()
    with zipfile.ZipFile(archive) as bundle:
        assert bundle.testzip() is None
        assert set(bundle.namelist()) == {path.name for path in directory.iterdir()}
        for name in bundle.namelist():
            assert bundle.read(name) == (directory / name).read_bytes()
    hashes = (directory / "SHA256SUMS.txt").read_text().splitlines()
    assert len(hashes) == 6
    for line in hashes:
        digest, name = line.split("  ", 1)
        assert hashlib.sha256((directory / name).read_bytes()).hexdigest() == digest

def test_classic_scope_is_backward_compatible(mock_audio):
    fake = FakeRequests()
    ctx = context(fake)
    run(ctx, submit=True)
    original_values = [
        ctx["TEXT_TO_SPEECH_GATEWAY_URL"], ctx["AUTHENTICATED_REQUEST_HEADERS"]["Authorization"],
        ctx["SHOWCASE_RUN_ID"], ctx["SHOWCASE_MODEL_IDS"], ctx["SHOWCASE_INPUT_TEXTS"],
        ctx["SHOWCASE_MODEL_CONFIGS"],
    ]
    expected = hashlib.sha256(json.dumps(original_values, ensure_ascii=False, sort_keys=True).encode()).hexdigest()
    assert ctx["_TTS_SHOWCASE_BATCH"]["scope"] == expected


def test_showcase_gallery_groups_three_models_per_prompt(mock_audio, monkeypatch):
    fake = FakeRequests()
    ctx, by_id = showcase_context(fake, "multilingual")
    run(ctx, submit=True)
    mock_audio.clear()
    monkeypatch.setitem(sys.modules, "matplotlib", None)
    exec(by_id["showcase-gallery-code"], ctx)  # noqa: S102
    headings = [item for item in mock_audio if isinstance(item, str) and item.startswith("### ")]
    assert len(headings) == 6
    assert headings[0].startswith("### 01") and headings[-1].startswith("### 06")
    players = [item for item in mock_audio if isinstance(item, dict) and "data" in item]
    assert len(players) == 18
    assert all(player["data"] == b"mock-wav" and player["autoplay"] is False for player in players)


def test_showcase_plan_tampering_blocks_post(mock_audio):
    fake = FakeRequests()
    ctx, by_id = showcase_context(fake)
    exec(by_id["three-tests-code"].replace("SUBMIT_SHOWCASE_JOBS = False", "SUBMIT_SHOWCASE_JOBS = True"), ctx)  # noqa: S102
    ctx["example_jobs"].append(("voxcpm2:99", "voxcpm2", 99, None))
    with pytest.raises(ValueError, match="Kế hoạch batch đã đổi"):
        exec(by_id["three-tests-run-code"], ctx)  # noqa: S102
    assert fake.posts == fake.gets == []


def test_restore_positional_showcase_scope_from_original_notebook(mock_audio):
    fake = FakeRequests()
    ctx, _ = showcase_context(fake, "quick")
    old_scope = "0f5c17814205997207fffd3c485b51e8ab7f283daad055841f2d5b6458d66cf1"
    run(ctx, submit=True, run_id="legacy-showcase-run", restored_scope=old_scope)
    assert ctx["_legacy_showcase_scope"]("legacy-showcase-run") == old_scope
    assert ctx["_TTS_SHOWCASE_BATCH"]["scope"] != old_scope
    assert len(fake.posts) == 3
    for (model, index), post in zip(ctx["SHOWCASE_JOB_PLAN"], fake.posts):
        expected = "nb-" + hashlib.sha256(
            f"legacy-showcase-run:{model}:{index}".encode()
        ).hexdigest()[:48]
        assert post[1]["Idempotency-Key"] == expected


def test_showcase_translation_changes_preserve_identity(mock_audio):
    fake = FakeRequests()
    ctx, by_id = showcase_context(fake, "quick")
    setup = by_id["three-tests-code"].replace(
        "SUBMIT_SHOWCASE_JOBS = False", "SUBMIT_SHOWCASE_JOBS = True"
    )
    exec(setup, ctx)  # noqa: S102
    scope = ctx["_TTS_SHOWCASE_BATCH"]["scope"]
    ctx["_TTS_EN_MESSAGES"]["showcase.natural_vietnamese"] = "A revised title"
    ctx["_TTS_VI_MESSAGES"]["showcase.natural_vietnamese"] = "Tiêu đề mới"
    ctx["DISPLAY_LANGUAGE"] = "en"
    assert ctx["_showcase_scope"](ctx["SHOWCASE_RUN_ID"]) == scope
    exec(by_id["three-tests-run-code"], ctx)  # noqa: S102
    assert len(fake.posts) == 3


def test_legacy_scope_rejects_changed_synthesis_text_before_post():
    fake = FakeRequests()
    ctx, _ = showcase_context(fake, "quick")
    ctx["SHOWCASE_CASES"][0]["text"] = "A different input."
    with pytest.raises(ValueError, match="scope"):
        run(ctx, submit=True, run_id="legacy-showcase-run", restored_scope=(
            "0f5c17814205997207fffd3c485b51e8ab7f283daad055841f2d5b6458d66cf1"
        ))
    assert fake.posts == fake.gets == []

def test_classic_preserves_known_prompt_and_options(mock_audio, tmp_path, monkeypatch, capsys):
    import csv

    fake = FakeRequests()
    ctx = context(fake)
    options = {"gender": "female"}
    ctx["SHOWCASE_MODEL_CONFIGS"] = {"voxcpm2": options}
    ctx["model_catalog_response"].data["data"][0]["model_config_schema"] = {
        "properties": {"gender": {"type": "string", "enum": ["female"]}},
    }
    run(ctx, submit=True)
    entries = ctx["showcase_results"]
    assert len(entries) == len(fake.posts) == 3
    for entry, post in zip(entries, fake.posts, strict=True):
        assert entry["input"] == post[2]["input"]
        assert entry["model_config"] == post[2]["model_config"] == options
        assert "language" not in entry
    by_id = {cell["id"]: isolated_cell_source(cell) for cell in json.loads(NOTEBOOK.read_text())["cells"]}
    monkeypatch.setitem(sys.modules, "matplotlib", None)
    exec(by_id["showcase-gallery-code"], ctx)  # noqa: S102
    captured = capsys.readouterr().out
    for entry in entries:
        assert entry["input"] in captured
    monkeypatch.chdir(tmp_path)
    exec(by_id["showcase-export-code"].replace("EXPORT_SHOWCASE = False", "EXPORT_SHOWCASE = True"), ctx)  # noqa: S102
    directory, = (path for path in tmp_path.iterdir() if path.is_dir())
    exported = json.loads((directory / "results.json").read_text())
    with (directory / "results.csv").open(newline="", encoding="utf-8") as handle:
        rows = list(csv.DictReader(handle))
    assert len(exported) == len(rows) == 3
    for entry, item, row in zip(entries, exported, rows, strict=True):
        assert item["input"] == row["input"] == entry["input"]
        assert item["model_config"] == json.loads(row["model_config"]) == options
        assert "job_id" not in item and "job_id" not in row


def test_classic_known_job_recovery_does_not_invent_prompt_or_options(mock_audio):
    fake = FakeRequests()
    ctx = context(fake)
    run(ctx, recovered={"voxcpm2:1": "0" * 31 + "1"})
    assert not fake.posts
    entry, = ctx["showcase_results"]
    assert not {"input", "model_config", "language"} & entry.keys()
