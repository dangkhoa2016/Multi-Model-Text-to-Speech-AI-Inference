"""Regression coverage for optional three-example TTS notebook flow (offline mocks only)."""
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

NOTEBOOK = Path(__file__).resolve().parents[1] / "notebooks/tts_api_demo.ipynb"

def batch_code():
    cells = json.loads(NOTEBOOK.read_text())["cells"]
    identifiers = ("three-tests-code", "three-tests-run-code", "three-tests-results-code")
    by_id = {cell["id"]: cell for cell in cells if cell["cell_type"] == "code"}
    assert all(identifier in by_id for identifier in identifiers)
    joined = "\n".join("".join(by_id[identifier]["source"]) for identifier in identifiers)
    assert joined.count("RUN_THREE_EXAMPLES = False") == 1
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
    def post(self, url, *, headers, json, timeout):
        self.posts.append((url, headers, json, timeout))
        if self.fail_first:
            self.fail_first = False
            raise requests.Timeout("lost ACK")
        return Response(status_code=202, data={"job_id": f"{len(self.posts):032x}"})
    def get(self, url, *, headers, timeout):
        self.gets.append(url)
        if url.endswith("/audio"):
            return Response(content=b"mock-wav")
        job_index = int(url.rsplit("/", 1)[-1], 16) - 1
        model = self.posts[job_index][2]["model"] if 0 <= job_index < len(self.posts) else self.recovered_model
        return Response(data={
            "model": model, "status": "completed", "audio": {"duration_seconds": 1},
            "timing": {"inference_ms": 120}, "usage": {"realtime_factor": 0.12},
            "audio_quality": {"rms_dbfs": -20, "peak_dbfs": -3, "clipped_samples": 0},
        })

def context(fake):
    return {
        "hashlib": hashlib, "json": json, "uuid": uuid, "requests": fake,
        "time": time, "DISPLAY_LANGUAGE": "vi", "SELECTED_MODEL_ID": "voxcpm2",
        "TEXT_TO_SPEECH_GATEWAY_URL": "https://example.test",
        "AUTHENTICATED_REQUEST_HEADERS": {"Authorization": "Bearer test"},
        "THREE_EXAMPLE_TEXTS": ["Xin chào.", "Đây là đoạn vừa để kiểm thử.", "Đây là đoạn dài hơn để kiểm thử ba ví dụ TTS."],
        "THREE_EXAMPLE_MODELS": ["voxcpm2"],
        "THREE_EXAMPLE_CONFIGS": {"voxcpm2": {}},
        "model_catalog_scope": hashlib.sha256(json.dumps(["https://example.test", "Bearer test"], separators=(",", ":")).encode()).hexdigest(),
        "model_catalog_response": Response(data={"data": [
            {"id": "voxcpm2", "enabled": True, "model_config_schema": {"properties": {}}},
        ]}),
    }

def config_source_for_test(src, ctx):
    """Model edits to Step 6A's visible settings, not stale Step 3 globals."""
    lines = src.splitlines(keepends=True)
    for node in reversed(ast.parse(src).body):
        if isinstance(node, ast.Assign) and len(node.targets) == 1:
            target = node.targets[0]
            if isinstance(target, ast.Name) and target.id in (
                "THREE_EXAMPLE_TEXTS", "THREE_EXAMPLE_MODELS", "THREE_EXAMPLE_CONFIGS"
            ) and target.id in ctx:
                lines[node.lineno - 1:node.end_lineno] = [f"{target.id} = {ctx[target.id]!r}\n"]
    return "".join(lines)


def run(ctx, *, submit=False, recovered=None, run_id=None, restored_scope=None):
    src = config_source_for_test(batch_code(), ctx)
    if submit:
        src = src.replace("RUN_THREE_EXAMPLES = False", "RUN_THREE_EXAMPLES = True", 1)
    if recovered is not None:
        src = src.replace("THREE_RECOVERED_JOB_IDS = {}", f"THREE_RECOVERED_JOB_IDS = {recovered!r}", 1)
    if run_id is not None:
        src = src.replace('THREE_RUN_ID = "auto"', f"THREE_RUN_ID = {run_id!r}", 1)
    if restored_scope is not None:
        src = src.replace('THREE_RESTORED_SCOPE = ""', f"THREE_RESTORED_SCOPE = {restored_scope!r}", 1)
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

def test_batch_settings_are_configured_in_step_6a():
    import json
    cells = json.loads(NOTEBOOK.read_text())["cells"]
    by_id = {c["id"]: "".join(c["source"]) for c in cells}
    for name in ("THREE_EXAMPLE_TEXTS", "THREE_EXAMPLE_MODELS", "THREE_EXAMPLE_CONFIGS"):
        assert name + " =" in by_id["three-tests-code"]
        assert name + " =" not in by_id["tts-prepare-code"]


def test_advanced_batch_has_three_guided_offline_steps():
    cells = json.loads(NOTEBOOK.read_text())["cells"]
    identifiers = ("three-tests-code", "three-tests-run-code", "three-tests-results-code")
    for identifier in identifiers:
        positions = [i for i, cell in enumerate(cells) if cell.get("id") == identifier]
        assert len(positions) == 1
        index = positions[0]
        assert cells[index]["cell_type"] == "code"
        assert cells[index - 1]["cell_type"] == "markdown"
        guide = "".join(cells[index - 1]["source"])
        assert "### English" in guide and "### Tiếng Việt" in guide
        assert "### Expected result / Kết quả cần thấy" in guide
        assert len("".join(cells[index]["source"]).splitlines()) < 140
        assert cells[index]["outputs"] == []


def test_step_6b_rerun_alone_polls_accepted_jobs_without_post(mock_audio):
    """Jupyter reruns 6B alone; 6A's old job list is intentionally not refreshed."""
    cells = json.loads(NOTEBOOK.read_text())["cells"]
    by_id = {cell["id"]: "".join(cell["source"]) for cell in cells}
    setup = by_id["three-tests-code"].replace(
        "RUN_THREE_EXAMPLES = False", "RUN_THREE_EXAMPLES = True", 1
    )
    runner = by_id["three-tests-run-code"]
    summary = by_id["three-tests-results-code"]
    fake = FakeRequests()
    ctx = context(fake)
    exec(setup, ctx)  # noqa: S102
    assert fake.posts == []
    exec(runner, ctx)  # noqa: S102
    assert len(fake.posts) == 3
    assert len(ctx["three_example_results"]) == 3
    assert all(job_id is None for _, _, _, job_id in ctx["example_jobs"])
    exec(runner, ctx)  # noqa: S102
    assert len(fake.posts) == 3  # Critical: zero extra POST when 6A was not rerun.
    assert len(ctx["three_example_results"]) == 3
    assert len(ctx["_TTS_THREE_BATCH"]["jobs"]) == 3
    exec(summary, ctx)  # noqa: S102
    assert mock_audio


def test_step_6b_partial_batch_interruption_reuses_prior_acknowledgement(mock_audio):
    """A failed second POST must not resubmit the already accepted first job."""
    class FailSecondPost(FakeRequests):
        def post(self, url, *, headers, json, timeout):
            if len(self.posts) == 1:
                self.posts.append((url, headers, json, timeout))
                raise requests.Timeout("lost second acknowledgement")
            return super().post(url, headers=headers, json=json, timeout=timeout)

    cells = json.loads(NOTEBOOK.read_text())["cells"]
    by_id = {cell["id"]: "".join(cell["source"]) for cell in cells}
    setup = by_id["three-tests-code"].replace(
        "RUN_THREE_EXAMPLES = False", "RUN_THREE_EXAMPLES = True", 1
    )
    runner = by_id["three-tests-run-code"]
    fake = FailSecondPost()
    ctx = context(fake)
    exec(setup, ctx)  # noqa: S102
    with pytest.raises(requests.Timeout):
        exec(runner, ctx)  # noqa: S102
    assert len(fake.posts) == 2
    assert len(ctx["_TTS_THREE_BATCH"]["jobs"]) == 1
    exec(runner, ctx)  # noqa: S102
    assert len(fake.posts) == 4  # 1 accepted, 1 uncertain, 1 retry, 1 new.
    assert fake.posts[1][1]["Idempotency-Key"] == fake.posts[2][1]["Idempotency-Key"]
    assert len(ctx["_TTS_THREE_BATCH"]["jobs"]) == 3
    assert len(ctx["three_example_results"]) == 3


@pytest.mark.parametrize("changed", [
    "text", "config", "gateway", "token", "run_id", "model_list",
])
def test_step_6b_rejects_post_setup_scope_drift_before_network(mock_audio, changed):
    """Run 6A, mutate one live variable, then execute 6B separately."""
    cells = json.loads(NOTEBOOK.read_text())["cells"]
    by_id = {cell["id"]: "".join(cell["source"]) for cell in cells}
    setup = by_id["three-tests-code"].replace(
        "RUN_THREE_EXAMPLES = False", "RUN_THREE_EXAMPLES = True", 1
    )
    fake = FakeRequests()
    ctx = context(fake)
    exec(setup, ctx)  # noqa: S102
    assert fake.posts == fake.gets == []

    if changed == "text":
        ctx["THREE_EXAMPLE_TEXTS"][0] = "Nội dung đã chỉnh sửa"
    elif changed == "config":
        ctx["THREE_EXAMPLE_CONFIGS"]["voxcpm2"]["new_option"] = 0.5
    elif changed == "gateway":
        ctx["TEXT_TO_SPEECH_GATEWAY_URL"] = "https://different.example"
    elif changed == "token":
        ctx["AUTHENTICATED_REQUEST_HEADERS"]["Authorization"] = "Bearer changed"
    elif changed == "run_id":
        ctx["THREE_RUN_ID"] = "new-run-id-valid"
    elif changed == "model_list":
        ctx["THREE_EXAMPLE_MODELS"].append("moss-tts-v1.5")

    with pytest.raises(ValueError, match="[Ss]cope"):
        exec(by_id["three-tests-run-code"], ctx)  # noqa: S102
    assert fake.posts == fake.gets == []


def test_step_6b_accepted_jobs_drift_blocks_poll_to_changed_gateway(mock_audio):
    cells = json.loads(NOTEBOOK.read_text())["cells"]
    by_id = {cell["id"]: "".join(cell["source"]) for cell in cells}
    setup = by_id["three-tests-code"].replace(
        "RUN_THREE_EXAMPLES = False", "RUN_THREE_EXAMPLES = True", 1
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
    by_id = {cell["id"]: "".join(cell["source"]) for cell in cells}
    setup = by_id["three-tests-code"].replace(
        "RUN_THREE_EXAMPLES = False", "RUN_THREE_EXAMPLES = True", 1
    )
    fake = FakeRequests()
    ctx = context(fake)
    exec(setup, ctx)  # noqa: S102
    ctx["RUN_THREE_EXAMPLES"] = False
    ctx["TEXT_TO_SPEECH_GATEWAY_URL"] = "https://changed.example"
    with pytest.raises(ValueError, match="[Ss]cope"):
        exec(by_id["three-tests-run-code"], ctx)  # noqa: S102
    assert fake.posts == fake.gets == []


def test_step_6b_get_only_recovery_still_has_no_post(mock_audio):
    """A recovery-only run works even without a saved batch state."""
    cells = json.loads(NOTEBOOK.read_text())["cells"]
    by_id = {cell["id"]: "".join(cell["source"]) for cell in cells}
    setup = by_id["three-tests-code"].replace(
        "THREE_RECOVERED_JOB_IDS = {}",
        "THREE_RECOVERED_JOB_IDS = {'voxcpm2:1': '00000000000000000000000000000001'}",
        1,
    )
    fake = FakeRequests()
    ctx = context(fake)
    exec(setup, ctx)  # noqa: S102
    exec(by_id["three-tests-run-code"], ctx)  # noqa: S102
    assert fake.posts == []
    assert len(ctx["three_example_results"]) == 1


def test_default_is_three_example_dry_run_with_zero_posts(capsys):
    fake = FakeRequests()
    ctx = context(fake)
    run(ctx)
    assert not fake.posts and not fake.gets
    assert ctx["three_example_results"] == []
    assert len(ctx["THREE_EXAMPLE_TEXTS"]) == 3
    output = capsys.readouterr().out
    assert all(sample not in output for sample in ctx["THREE_EXAMPLE_TEXTS"])


def test_batch_defaults_to_enabled_catalog_models(monkeypatch):
    for name in ("TEXT_TO_SPEECH_EXISTING_JOB_ID", "TEXT_TO_SPEECH_REQUEST_ID", "TEXT_TO_SPEECH_REQUEST_SCOPE"):
        monkeypatch.delenv(name, raising=False)
    fake = FakeRequests()
    ctx = context(fake)
    ctx["os"] = os
    ctx["model_catalog_response"].data["data"].append(
        {"id": "higgs-tts-3", "enabled": False, "model_config_schema": {"properties": {}}},
    )
    for name in ("THREE_EXAMPLE_TEXTS", "THREE_EXAMPLE_MODELS", "THREE_EXAMPLE_CONFIGS"):
        ctx.pop(name, None)
    run(ctx)
    assert ctx["THREE_EXAMPLE_MODELS"] == ["voxcpm2"]

def test_three_distinct_jobs_and_safe_replay(mock_audio):
    fake = FakeRequests()
    ctx = context(fake)
    run(ctx, submit=True)
    assert len(fake.posts) == 3
    assert len({p[1]["Idempotency-Key"] for p in fake.posts}) == 3
    assert [p[2]["input"] for p in fake.posts] == ctx["THREE_EXAMPLE_TEXTS"]
    assert len(ctx["three_example_results"]) == 3
    run(ctx, submit=True)
    assert len(fake.posts) == 3
    assert len(ctx["three_example_results"]) == 3

def test_too_long_is_rejected_before_any_post(mock_audio):
    fake = FakeRequests()
    ctx = context(fake)
    ctx["THREE_EXAMPLE_TEXTS"][2] = "x" * 10000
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
    ctx["THREE_EXAMPLE_MODELS"] = []
    run(ctx, submit=True, recovered={"voxcpm2:1": f"{1:032x}"})
    assert not fake.posts
    assert len(ctx["three_example_results"]) == 1


def test_recovery_rejects_mismatched_model_before_downloading_audio(mock_audio):
    fake = FakeRequests(recovered_model="higgs-tts-3")
    ctx = context(fake)
    with pytest.raises(ValueError, match="moss-tts-v1.5.*higgs-tts-3"):
        run(ctx, recovered={"moss-tts-v1.5:1": f"{1:032x}"})
    assert fake.posts == []
    assert len(fake.gets) == 1 and not fake.gets[0].endswith("/audio")
    assert ctx["three_example_results"] == []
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
    original = initial["_TTS_THREE_BATCH"]
    with pytest.raises(ValueError, match="scope"):
        run(context(fake), submit=True, run_id=original["id"])
    for drift in (
        {"TEXT_TO_SPEECH_GATEWAY_URL": "https://different.example"},
        {"AUTHENTICATED_REQUEST_HEADERS": {"Authorization": "Bearer another-client"}},
        {"THREE_EXAMPLE_TEXTS": ["changed", "two", "three"]},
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
    ctx["THREE_EXAMPLE_TEXTS"][0] = "Một nội dung mới"
    run(ctx, submit=True)
    assert fake.posts[0][2]["input"] == "Một nội dung mới"


def test_batch_can_replace_opted_in_draft_before_step_6b(mock_audio):
    fake = FakeRequests()
    ctx = context(fake)
    cells = json.loads(NOTEBOOK.read_text())["cells"]
    by_id = {cell["id"]: "".join(cell["source"]) for cell in cells}
    setup = by_id["three-tests-code"].replace("RUN_THREE_EXAMPLES = False", "RUN_THREE_EXAMPLES = True")
    exec(config_source_for_test(setup, ctx), ctx)  # noqa: S102
    first_id = ctx["THREE_RUN_ID"]

    ctx["THREE_EXAMPLE_TEXTS"][0] = "Bản nháp mới trước lần gửi đầu tiên."
    exec(config_source_for_test(setup, ctx), ctx)  # noqa: S102
    assert fake.posts == []
    assert ctx["THREE_RUN_ID"] != first_id

    exec(by_id["three-tests-run-code"], ctx)  # noqa: S102
    assert len(fake.posts) == 3
    assert fake.posts[0][2]["input"] == "Bản nháp mới trước lần gửi đầu tiên."


@pytest.mark.parametrize("mode", ["submission", "recovery"])
def test_failed_step_6a_blocks_stale_step_6b(mock_audio, mode):
    fake = FakeRequests()
    ctx = context(fake)
    cells = json.loads(NOTEBOOK.read_text())["cells"]
    by_id = {cell["id"]: "".join(cell["source"]) for cell in cells}
    setup = by_id["three-tests-code"]
    if mode == "submission":
        setup = setup.replace("RUN_THREE_EXAMPLES = False", "RUN_THREE_EXAMPLES = True", 1)
    else:
        setup = setup.replace(
            "THREE_RECOVERED_JOB_IDS = {}",
            'THREE_RECOVERED_JOB_IDS = {"voxcpm2:1": "a" * 32}',
            1,
        )
    setup = config_source_for_test(setup, ctx)
    exec(setup, ctx)  # noqa: S102
    assert ctx["example_jobs"]
    assert ctx["_TTS_THREE_BATCH_READY"]
    if mode == "submission":
        setup = setup.replace('THREE_RUN_ID = "auto"', f'THREE_RUN_ID = {ctx["THREE_RUN_ID"]!r}', 1)
        scope = ctx["_TTS_THREE_BATCH"]["scope"]
        setup = setup.replace('THREE_RESTORED_SCOPE = ""', f"THREE_RESTORED_SCOPE = {scope!r}", 1)
    invalid = setup.replace("THREE_POLL_TIMEOUT = 300", "THREE_POLL_TIMEOUT = 0", 1)
    with pytest.raises(ValueError):
        exec(invalid, ctx)  # noqa: S102
    with pytest.raises(ValueError, match="Step 6A"):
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
    ctx["THREE_EXAMPLE_MODELS"] = ["voxcpm2", "moss-tts-v1.5"]
    ctx["THREE_EXAMPLE_CONFIGS"] = {"voxcpm2": {}, "moss-tts-v1.5": {}}
    ctx["model_catalog_response"] = Response(data={"data": [
        {"id": "voxcpm2", "enabled": True, "model_config_schema": {"properties": {}}},
        {"id": "moss-tts-v1.5", "enabled": True, "model_config_schema": {"properties": {}}},
    ]})
    run(ctx, submit=True)
    assert len(fake.posts) == 6
    assert len({post[1]["Idempotency-Key"] for post in fake.posts}) == 6
    assert [p[2]["input"] for p in fake.posts[:3]] == ctx["THREE_EXAMPLE_TEXTS"]
    assert [p[2]["input"] for p in fake.posts[3:]] == ctx["THREE_EXAMPLE_TEXTS"]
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
    ctx["THREE_EXAMPLE_CONFIGS"] = {"voxcpm2": options}
    ctx["model_catalog_response"].data["data"][0]["model_config_schema"] = {
        "type": "object", "properties": schema
    }
    with pytest.raises(ValueError, match="Tham số model không hợp lệ"):
        run(ctx, submit=True)
    assert fake.posts == []


def test_step6a_accepts_valid_catalog_schema_options(mock_audio):
    fake = FakeRequests()
    ctx = context(fake)
    ctx["THREE_EXAMPLE_CONFIGS"] = {"voxcpm2": {"inference_timesteps": 10}}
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
    assert len(ctx["three_example_results"]) == 1



@pytest.mark.parametrize("terminal_status", ["failed", "indeterminate"])
def test_step_6c_reports_noncompleted_batch_without_network(mock_audio, terminal_status):
    """A terminal job failure must remain reportable without more network calls."""
    cells = json.loads(NOTEBOOK.read_text())["cells"]
    by_id = {cell["id"]: "".join(cell["source"]) for cell in cells}

    class TerminalStatusRequests(FakeRequests):
        def get(self, url, *, headers, timeout):
            if url.endswith("/audio"):
                raise AssertionError("Noncompleted jobs must not download audio")
            self.gets.append(url)
            return Response(data={"model": "voxcpm2", "status": terminal_status})

    fake = TerminalStatusRequests()
    ctx = context(fake)
    setup = by_id["three-tests-code"].replace(
        "RUN_THREE_EXAMPLES = False", "RUN_THREE_EXAMPLES = True", 1
    )
    exec(setup, ctx)  # noqa: S102
    with pytest.raises(RuntimeError, match="Job lỗi|Failed or indeterminate"):
        exec(by_id["three-tests-run-code"], ctx)  # noqa: S102

    assert len(fake.posts) == 1
    assert len(ctx["three_example_results"]) == 1
    previous_network_calls = (len(fake.posts), len(fake.gets))
    exec(by_id["three-tests-results-code"], ctx)  # noqa: S102
    assert previous_network_calls == (len(fake.posts), len(fake.gets))
    assert mock_audio
    summary = mock_audio[-1]
    assert f"| {terminal_status} |" in summary
    assert "N/A" in summary
