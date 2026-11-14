"""Offline notebook flow tests: no default POST, retry, resume and bounded polling."""

import hashlib
import json
import os
import time
import uuid
from pathlib import Path

import pytest
import requests

NOTEBOOK = Path(__file__).resolve().parents[1] / "notebooks" / "tts_api_demo.ipynb"

EXTERNAL_CONFIG_KEYS = (
    "TTS_DISPLAY_LANGUAGE",
    "TTS_DEMO_MODE",
    "TTS_SELECTED_MODELS",
    "TTS_CONFIRM_PAID_INFERENCE",
    "TTS_EXPORT_RESULTS",
    "TTS_PREVIEW_PRIVATE_INPUTS",
    "TTS_SINGLE_TEXT",
    "TTS_SINGLE_MODEL_OPTIONS",
    "TTS_FULL_SCHEMA_MODEL_ID",
    "TTS_CLASSIC_TEXTS",
    "TTS_SHOWCASE_OPTIONS",
    "TTS_MAX_ADMISSION_WAIT_SECONDS",
    "TTS_POLL_TIMEOUT_SECONDS",
    "TTS_POLL_INTERVAL_SECONDS",
    "TTS_REQUEST_GENERATION",
    "TTS_SHOWCASE_GENERATION",
    "TTS_SHOWCASE_RUN_ID",
    "TTS_SHOWCASE_RESTORED_SCOPE",
    "TTS_SHOWCASE_RECOVERED_JOB_IDS",
    "TTS_SHOWCASE_CONFIRMED_UNSUBMITTED_STAGES",
    "TTS_RETRY_UNCERTAIN_ADMISSION",
    "TEXT_TO_SPEECH_EXISTING_JOB_ID",
    "TEXT_TO_SPEECH_REQUEST_ID",
    "TEXT_TO_SPEECH_REQUEST_SCOPE",
    "TTS_INSTALL_DEPENDENCIES",
)


_ISOLATED_SETTINGS = {'tts-connect-code': {'DISPLAY_LANGUAGE': 'DISPLAY_LANGUAGE = "en"'},
 'tts-models-code': {'FULL_SCHEMA_MODEL_ID': 'FULL_SCHEMA_MODEL_ID = ""'},
 'tts-prepare-code': {'SELECTED_MODEL_ID': 'SELECTED_MODEL_ID = "auto"',
                      'TEXT_TO_SYNTHESIZE': 'TEXT_TO_SYNTHESIZE = "Xin chào! Đây là một ví dụ tổng '
                                            'hợp giọng nói bằng trí tuệ nhân tạo."',
                      'MODEL_INFERENCE_OPTIONS': 'MODEL_INFERENCE_OPTIONS = None',
                      'RESUME_EXISTING_JOB_ID': 'RESUME_EXISTING_JOB_ID = '
                                                'os.getenv("TEXT_TO_SPEECH_EXISTING_JOB_ID", '
                                                '"").strip()',
                      'REQUEST_GENERATION': 'REQUEST_GENERATION = 1',
                      'RESTORED_REQUEST_ID': 'RESTORED_REQUEST_ID = '
                                             'os.getenv("TEXT_TO_SPEECH_REQUEST_ID", "").strip()',
                      'RESTORED_REQUEST_SCOPE': 'RESTORED_REQUEST_SCOPE = '
                                                'os.getenv("TEXT_TO_SPEECH_REQUEST_SCOPE", '
                                                '"").strip()'},
 'tts-submit-code': {'SUBMIT_PAID_INFERENCE_JOB': 'SUBMIT_PAID_INFERENCE_JOB = False'},
 'tts-poll-code': {'POLL_TIMEOUT_SECONDS': 'POLL_TIMEOUT_SECONDS = 1200',
                   'POLL_INTERVAL_SECONDS': 'POLL_INTERVAL_SECONDS = 5'},
 'showcase-mode-code': {'SHOWCASE_MODE': 'SHOWCASE_MODE = "quick"'},
 'three-tests-code': {'SHOWCASE_RECOVERED_JOB_IDS': 'SHOWCASE_RECOVERED_JOB_IDS = {}',
                      'SHOWCASE_INPUT_TEXTS': 'SHOWCASE_INPUT_TEXTS = [\n'
                                              '    "Xin chào! Chúc bạn một ngày thật tốt lành.",\n'
                                              '    "Vào buổi sáng, các thành viên trong nhóm gặp '
                                              'nhau tại thư viện để chuẩn bị cho buổi thuyết '
                                              'trình. Họ kiểm tra nội dung, thảo luận về cách '
                                              'trình bày và thống nhất thời gian luyện tập.",\n'
                                              '    "Khi mặt trời xuất hiện sau những dãy núi, thị '
                                              'trấn dần thức giấc. Người bán hàng mở cửa tiệm, các '
                                              'em học sinh chuẩn bị đến trường và một vài người '
                                              'chạy bộ dọc bờ sông. Hôm ấy, nhóm tình nguyện viên '
                                              'tổ chức trồng cây tại công viên. Mọi người chuẩn bị '
                                              'đất, đặt từng cây non vào hố và tưới nước cẩn thận. '
                                              'Trước khi ra về, họ cùng trao đổi cách chăm sóc cây '
                                              'trong những tuần tiếp theo để cây có thể phát triển '
                                              'khỏe mạnh.",\n'
                                              ']',
                      'SHOWCASE_MODEL_IDS': 'SHOWCASE_MODEL_IDS = (\n'
                                            '    [] if SHOWCASE_RECOVERED_JOB_IDS else\n'
                                            '    [item["id"] for item in '
                                            'model_catalog_response.json()["data"] if '
                                            'item["enabled"]]\n'
                                            '    if "model_catalog_response" in globals() else []\n'
                                            ')',
                      'SHOWCASE_MODEL_CONFIGS': 'SHOWCASE_MODEL_CONFIGS = {model: {} for model in '
                                                'SHOWCASE_MODEL_IDS}',
                      'SUBMIT_SHOWCASE_JOBS': 'SUBMIT_SHOWCASE_JOBS = False',
                      'SHOWCASE_RUN_ID': 'SHOWCASE_RUN_ID = "auto"',
                      'SHOWCASE_RESTORED_SCOPE': 'SHOWCASE_RESTORED_SCOPE = ""',
                      'SHOWCASE_POLL_TIMEOUT': 'SHOWCASE_POLL_TIMEOUT = 1200',
                      'SHOWCASE_POLL_INTERVAL': 'SHOWCASE_POLL_INTERVAL = 5'},
 'showcase-export-code': {'EXPORT_SHOWCASE': 'EXPORT_SHOWCASE = False'}}


def isolated_cell_source(cell):
    """Inject explicit fixture settings for isolated cell tests.

    The exact Run All tests exercise the untouched notebook, including dispatch.
    """
    import ast
    import textwrap

    source = "".join(cell["source"])
    cid = cell["id"]
    tree = ast.parse(source) if cell["cell_type"] == "code" else None
    if tree is None:
        return source
    if (len(tree.body) == 1 and isinstance(tree.body[0], ast.If)
            and "_TTS_CONFIG['mode']" in ast.unparse(tree.body[0].test)):
        branch = tree.body[0].body
        source = textwrap.dedent("\n".join(source.splitlines()[1:branch[-1].end_lineno]))
    settings = _ISOLATED_SETTINGS.get(cid, {})
    for node in reversed(ast.parse(source).body):
        if (isinstance(node, ast.Assign) and isinstance(node.targets[0], ast.Name)
                and node.targets[0].id in settings):
            old = ast.get_source_segment(source, node)
            source = source.replace(old, settings[node.targets[0].id], 1)
    if cid == "tts-connect-code":
        validation = next(c for c in json.loads(NOTEBOOK.read_text())["cells"]
                          if c["id"] == "tts-config-validation-code")
        validation_source = "".join(validation["source"])
        reader = next(node for node in ast.parse(validation_source).body
                      if isinstance(node, ast.FunctionDef) and node.name == "_read_private_setting")
        source = "import os\n" + ast.get_source_segment(validation_source, reader) + "\n" + source
    if cid == "tts-models-code":
        # This fixture tests public catalog rendering; actual protected GET is tested separately.
        source = 'CLIENT_BEARER_TOKEN = ""\n' + source
    return source


def isolated_config(variables, mode="single"):
    """Seed a deliberately authorized, non-production fixture for isolated HTTP tests."""
    variables.setdefault("DISPLAY_LANGUAGE", "en")
    variables.setdefault("_TTS_CONFIG", {
        "mode": mode, "confirm": True, "retry_uncertain": True,
        "export": False, "showcase_recovered": {},
        "single_recovery": {"job_id": ""}, "showcase_generation": 1,
        "language": variables.get("DISPLAY_LANGUAGE", "en"),
    })
    variables.setdefault("_TTS_AUTH_SCOPE", variables.get("model_catalog_scope"))
    return variables

def cell_source(step):
    """Locate an isolated executable step by stable cell ID."""
    identifiers = {
        "connect": "tts-connect-code", "catalog": "tts-models-code",
        "prepare": "tts-prepare-code", "submit": "tts-submit-code", "poll": "tts-poll-code",
    }
    cells = json.loads(NOTEBOOK.read_text())["cells"]
    return isolated_cell_source(next(cell for cell in cells if cell["id"] == identifiers[step]))


class FakeResponse:
    def __init__(self, *, status_code=200, data=None, headers=None):
        self.status_code = status_code
        self.data = data or {}
        self.headers = headers or {}

    def raise_for_status(self):
        if self.status_code >= 400:
            raise requests.HTTPError(f"HTTP {self.status_code}", response=self)

    def json(self):
        return self.data


class FakeRequests:
    RequestException = requests.RequestException
    HTTPError = requests.HTTPError

    def __init__(self, *, status="running", rate_limited=False, submission_status=200):
        self.submission_status = submission_status
        self.posts = []
        self.gets = []
        self.status = status
        self.rate_limited = rate_limited

    def post(self, url, *, headers, json, timeout, allow_redirects=False):
        assert allow_redirects is False
        self.posts.append((url, headers, json, timeout))
        return FakeResponse(
            status_code=self.submission_status,
            data={"job_id": "0123456789abcdef0123456789abcdef", "reused": len(self.posts) > 1},
        )

    def get(self, url, *, headers, timeout, allow_redirects=False):
        assert allow_redirects is False
        self.gets.append(url)
        if self.rate_limited:
            return FakeResponse(status_code=429, headers={"Retry-After": "7"})
        return FakeResponse(data={"job_id": url.rsplit("/", 1)[-1], "model": "voxcpm2", "status": self.status})


class FakeClock:
    def __init__(self):
        self.elapsed = 0
        self.sleeps = []

    def monotonic(self):
        return self.elapsed

    def sleep(self, seconds):
        self.sleeps.append(seconds)
        self.elapsed += max(0, seconds)


def context(fake_requests):
    return {
        "os": os, "hashlib": hashlib, "json": json, "uuid": uuid,
        "requests": fake_requests, "time": time,
        "_TTS_CONNECTION_READY": True,
        "TEXT_TO_SPEECH_GATEWAY_URL": "http://127.0.0.1:8765",
        "AUTHENTICATED_REQUEST_HEADERS": {"Authorization": "Bearer example"},
        "model_catalog_scope": hashlib.sha256(json.dumps(["http://127.0.0.1:8765", "Bearer example"], separators=(",", ":")).encode()).hexdigest(),
        "model_catalog_response": FakeResponse(data={"data": [
            {"id": "voxcpm2", "enabled": True, "model_config_schema": {
                "type": "object", "properties": {
                    "inference_timesteps": {"type": "integer", "minimum": 4, "maximum": 30},
                }}},
            {"id": "moss-tts-v1.5", "enabled": True, "model_config_schema": {"type": "object"}},
            {"id": "higgs-tts-3", "enabled": True, "model_config_schema": {"type": "object"}},
        ]}),
    }


def execute_checked_in_cell(source, variables):
    # Execute only the static notebook committed in this repository, never user input.
    isolated_config(variables)
    if "_tr" not in variables:
        cells = json.loads(NOTEBOOK.read_text())["cells"]
        for language in ("en", "vi", "helper"):
            locale = next(c for c in cells if c["id"] == f"tts-locale-{language}-code")
            exec("".join(locale["source"]), variables)  # noqa: S102
    exec(source, variables)  # noqa: S102


def test_submission_is_opt_in_and_rerun_uses_the_acknowledged_job(monkeypatch):
    monkeypatch.delenv("TEXT_TO_SPEECH_REQUEST_ID", raising=False)
    monkeypatch.delenv("TEXT_TO_SPEECH_EXISTING_JOB_ID", raising=False)
    fake = FakeRequests()
    variables = context(fake)
    source = cell_source("prepare")
    execute_checked_in_cell(source, variables)
    assert not fake.posts
    assert variables["SUBMITTED_JOB_ID"] is None
    opt_in_source = cell_source("submit").replace(
        "SUBMIT_PAID_INFERENCE_JOB = False", "SUBMIT_PAID_INFERENCE_JOB = True", 1
    )
    execute_checked_in_cell(opt_in_source, variables)
    job_id = variables["SUBMITTED_JOB_ID"]
    execute_checked_in_cell(opt_in_source, variables)
    assert len(fake.posts) == 1
    assert variables["SUBMITTED_JOB_ID"] == job_id


@pytest.mark.parametrize("failure", ["invalid_text", "stale_catalog"])
def test_failed_prepare_blocks_submission_of_previous_draft(monkeypatch, failure):
    for name in ("TEXT_TO_SPEECH_REQUEST_ID", "TEXT_TO_SPEECH_REQUEST_SCOPE",
                 "TEXT_TO_SPEECH_EXISTING_JOB_ID"):
        monkeypatch.delenv(name, raising=False)
    fake = FakeRequests()
    variables = context(fake)
    prepare = cell_source("prepare")
    submit = cell_source("submit").replace(
        "SUBMIT_PAID_INFERENCE_JOB = False", "SUBMIT_PAID_INFERENCE_JOB = True", 1
    )
    execute_checked_in_cell(prepare, variables)
    original_scope = variables["model_catalog_scope"]
    if failure == "invalid_text":
        original_text = variables["TEXT_TO_SYNTHESIZE"]
        invalid_prepare = prepare.replace(json.dumps(original_text, ensure_ascii=False), '""', 1)
    else:
        variables["model_catalog_scope"] = None
        invalid_prepare = prepare

    with pytest.raises(ValueError):
        execute_checked_in_cell(invalid_prepare, variables)
    with pytest.raises(ValueError, match="Step 3"):
        execute_checked_in_cell(submit, variables)
    assert fake.posts == []

    variables["model_catalog_scope"] = original_scope
    execute_checked_in_cell(prepare, variables)
    execute_checked_in_cell(submit, variables)
    assert len(fake.posts) == 1


def test_rejected_retry_cannot_clear_an_earlier_uncertain_attempt(monkeypatch):
    monkeypatch.delenv("TEXT_TO_SPEECH_REQUEST_ID", raising=False)
    monkeypatch.delenv("TEXT_TO_SPEECH_EXISTING_JOB_ID", raising=False)
    fake = FakeRequests(submission_status=500)
    variables = context(fake)
    prepare = cell_source("prepare")
    submit = cell_source("submit").replace(
        "SUBMIT_PAID_INFERENCE_JOB = False", "SUBMIT_PAID_INFERENCE_JOB = True", 1
    )
    execute_checked_in_cell(prepare, variables)
    with pytest.raises(requests.HTTPError):
        execute_checked_in_cell(submit, variables)
    fake.submission_status = 403
    with pytest.raises(requests.HTTPError):
        execute_checked_in_cell(submit, variables)
    revised = prepare.replace("REQUEST_GENERATION = 1", "REQUEST_GENERATION = 2", 1)
    with pytest.raises(ValueError, match="Prior POST outcome uncertain"):
        execute_checked_in_cell(revised, variables)


def test_resume_existing_job_does_not_post(monkeypatch):
    monkeypatch.setenv("TEXT_TO_SPEECH_EXISTING_JOB_ID", "0123456789abcdef0123456789abcdef")
    fake = FakeRequests()
    variables = context(fake)
    execute_checked_in_cell(cell_source("prepare"), variables)
    assert variables["SUBMITTED_JOB_ID"] == "0123456789abcdef0123456789abcdef"
    assert not fake.posts


@pytest.mark.parametrize("changed", ["gateway", "token", "job_id", "payload"])
def test_step_5_rejects_mutation_after_accepted_post_before_get(monkeypatch, changed):
    """Run Steps 3, 4 and 5 independently, mutating one variable before Step 5."""
    for key in ("TEXT_TO_SPEECH_EXISTING_JOB_ID", "TEXT_TO_SPEECH_REQUEST_ID",
                "TEXT_TO_SPEECH_REQUEST_SCOPE"):
        monkeypatch.delenv(key, raising=False)
    fake = FakeRequests(status="failed")
    variables = context(fake)
    execute_checked_in_cell(cell_source("prepare"), variables)
    execute_checked_in_cell(
        cell_source("submit").replace("SUBMIT_PAID_INFERENCE_JOB = False",
                                      "SUBMIT_PAID_INFERENCE_JOB = True", 1),
        variables,
    )
    assert len(fake.posts) == 1 and not fake.gets
    if changed == "gateway":
        variables["TEXT_TO_SPEECH_GATEWAY_URL"] = "https://different.example"
    elif changed == "token":
        variables["AUTHENTICATED_REQUEST_HEADERS"]["Authorization"] = "Bearer changed"
    elif changed == "job_id":
        variables["SUBMITTED_JOB_ID"] = "f" * 32
    else:
        variables["_PREPARED_TTS_REQUEST"]["payload"]["input"] = "Changed payload"
    with pytest.raises(ValueError, match="[Ss]cope|job ID"):
        execute_checked_in_cell(cell_source("poll"), variables)
    assert not fake.gets and len(fake.posts) == 1


def test_step_5_accepted_job_polls_original_gateway_without_post(monkeypatch):
    for key in ("TEXT_TO_SPEECH_EXISTING_JOB_ID", "TEXT_TO_SPEECH_REQUEST_ID",
                "TEXT_TO_SPEECH_REQUEST_SCOPE"):
        monkeypatch.delenv(key, raising=False)
    fake = FakeRequests(status="failed")
    variables = context(fake)
    execute_checked_in_cell(cell_source("prepare"), variables)
    execute_checked_in_cell(
        cell_source("submit").replace("SUBMIT_PAID_INFERENCE_JOB = False",
                                      "SUBMIT_PAID_INFERENCE_JOB = True", 1),
        variables,
    )
    execute_checked_in_cell(cell_source("poll"), variables)
    assert len(fake.gets) == 1 and len(fake.posts) == 1
    assert fake.gets[0] == "http://127.0.0.1:8765/v1/audio/jobs/0123456789abcdef0123456789abcdef"


def test_step_5_explicit_recovery_downloads_wav_without_post(monkeypatch, capsys):
    import sys
    import types
    monkeypatch.setenv("TEXT_TO_SPEECH_EXISTING_JOB_ID", "0123456789abcdef0123456789abcdef")
    monkeypatch.delenv("TEXT_TO_SPEECH_REQUEST_ID", raising=False)
    monkeypatch.delenv("TEXT_TO_SPEECH_REQUEST_SCOPE", raising=False)

    class CompletedFake(FakeRequests):
        def get(self, url, *, headers, timeout, allow_redirects=False):
            assert allow_redirects is False
            self.gets.append(url)
            if url.endswith("/audio"):
                response = FakeResponse()
                response.content = b"RIFF-mocked-audio"
                return response
            return FakeResponse(data={
                "job_id": url.rsplit("/", 1)[-1], "model": "voxcpm2",
                "status": "completed",
                "audio_url": "/v1/audio/jobs/0123456789abcdef0123456789abcdef/audio",
                "audio": {"duration_seconds": 1},
                "timing": {"inference_ms": 123},
                "usage": {"input_characters": 42, "realtime_factor": 0.123},
                "audio_quality": {"clipped_samples": 0},
            })

    displays = []
    display_module = types.ModuleType("IPython.display")
    display_module.Audio = lambda **kwargs: kwargs
    display_module.Markdown = lambda value: value
    display_module.display = displays.append
    monkeypatch.setitem(sys.modules, "IPython.display", display_module)
    fake = CompletedFake()
    variables = context(fake)
    variables["TEXT_TO_SPEECH_GATEWAY_URL"] = "https://operator-selected.example"
    execute_checked_in_cell(cell_source("prepare"), variables)
    execute_checked_in_cell(cell_source("submit"), variables)
    execute_checked_in_cell(cell_source("poll"), variables)
    assert fake.posts == []
    assert fake.gets == [
        "https://operator-selected.example/v1/audio/jobs/0123456789abcdef0123456789abcdef",
        "https://operator-selected.example/v1/audio/jobs/0123456789abcdef0123456789abcdef/audio",
    ]
    assert displays[0] == {"data": b"RIFF-mocked-audio", "autoplay": False}
    assert len(displays) == 2
    table = displays[1]
    assert "| Inference (ms) | 123 |" in table
    assert "| Input characters | 42 |" in table
    assert "| Queue wait (ms) | N/A |" in table
    assert "| Near-clip samples | 0 |" in table


def test_retry_key_survives_kernel_reset_via_explicit_restore(monkeypatch):
    monkeypatch.delenv("TEXT_TO_SPEECH_REQUEST_ID", raising=False)
    monkeypatch.delenv("TEXT_TO_SPEECH_REQUEST_SCOPE", raising=False)
    monkeypatch.delenv("TEXT_TO_SPEECH_EXISTING_JOB_ID", raising=False)
    prepare = cell_source("prepare")
    initial = context(FakeRequests())
    execute_checked_in_cell(prepare, initial)
    saved = initial["_PREPARED_TTS_REQUEST"]
    monkeypatch.setenv("TEXT_TO_SPEECH_REQUEST_ID", saved["key"])
    monkeypatch.setenv("TEXT_TO_SPEECH_REQUEST_SCOPE", saved["scope"])
    variables = context(FakeRequests())
    source = cell_source("submit").replace(
        "SUBMIT_PAID_INFERENCE_JOB = False", "SUBMIT_PAID_INFERENCE_JOB = True", 1
    )
    execute_checked_in_cell(prepare, variables)
    execute_checked_in_cell(source, variables)
    assert variables["requests"].posts[0][1]["Idempotency-Key"] == saved["key"]

    for changed_context in (
        {"TEXT_TO_SPEECH_GATEWAY_URL": "https://different.example"},
        {"AUTHENTICATED_REQUEST_HEADERS": {"Authorization": "Bearer another-token"}},
    ):
        changed = context(FakeRequests()) | changed_context
        with pytest.raises(ValueError, match="original request scope"):
            execute_checked_in_cell(prepare, changed)
    with pytest.raises(ValueError, match="original request scope"):
        execute_checked_in_cell(
            prepare.replace('"gender": "female"', '"gender": "male"', 1),
            context(FakeRequests()),
        )


def test_restored_key_requires_original_request_scope(monkeypatch):
    monkeypatch.setenv("TEXT_TO_SPEECH_REQUEST_ID", "nb-previous-request")
    monkeypatch.delenv("TEXT_TO_SPEECH_REQUEST_SCOPE", raising=False)
    monkeypatch.delenv("TEXT_TO_SPEECH_EXISTING_JOB_ID", raising=False)
    fake = FakeRequests()
    with pytest.raises(ValueError, match="original request scope"):
        execute_checked_in_cell(cell_source("prepare"), context(fake))
    assert not fake.posts


def test_bounded_polling_allows_resume_without_post(capsys, monkeypatch):
    fake = FakeRequests(status="running")
    clock = FakeClock()
    variables = context(fake)
    monkeypatch.setenv("TEXT_TO_SPEECH_EXISTING_JOB_ID", "0123456789abcdef0123456789abcdef")
    execute_checked_in_cell(cell_source("prepare"), variables)
    variables["time"] = clock
    execute_checked_in_cell(cell_source("poll"), variables)
    assert fake.gets
    assert not fake.posts
    assert "Restore with:" in capsys.readouterr().out


def test_polling_honors_retry_after_without_post(capsys, monkeypatch):
    fake = FakeRequests(rate_limited=True)
    clock = FakeClock()
    variables = context(fake)
    monkeypatch.setenv("TEXT_TO_SPEECH_EXISTING_JOB_ID", "0123456789abcdef0123456789abcdef")
    execute_checked_in_cell(cell_source("prepare"), variables)
    variables["time"] = clock
    execute_checked_in_cell(cell_source("poll"), variables)
    assert len(fake.gets) > 1
    assert 7 in clock.sleeps
    assert not fake.posts
    assert "Restore with:" in capsys.readouterr().out


def test_resume_after_kernel_reset_uses_existing_id_and_get_only(monkeypatch, capsys):
    monkeypatch.setenv("TEXT_TO_SPEECH_EXISTING_JOB_ID", "0123456789abcdef0123456789abcdef")
    fake = FakeRequests(status="running")
    variables = context(fake)
    variables["time"] = FakeClock()
    execute_checked_in_cell(cell_source("prepare"), variables)
    execute_checked_in_cell(cell_source("submit"), variables)
    execute_checked_in_cell(cell_source("poll"), variables)
    assert variables["SUBMITTED_JOB_ID"] == "0123456789abcdef0123456789abcdef"
    assert fake.gets and not fake.posts
    assert 'RESUME_EXISTING_JOB_ID =' in capsys.readouterr().out


def test_new_generation_rejects_stale_restored_request_id(monkeypatch):
    monkeypatch.delenv("TEXT_TO_SPEECH_REQUEST_ID", raising=False)
    monkeypatch.delenv("TEXT_TO_SPEECH_REQUEST_SCOPE", raising=False)
    monkeypatch.delenv("TEXT_TO_SPEECH_EXISTING_JOB_ID", raising=False)
    fake = FakeRequests()
    variables = context(fake)
    execute_checked_in_cell(cell_source("prepare"), variables)
    saved = variables["_PREPARED_TTS_REQUEST"]
    monkeypatch.setenv("TEXT_TO_SPEECH_REQUEST_ID", saved["key"])
    monkeypatch.setenv("TEXT_TO_SPEECH_REQUEST_SCOPE", saved["scope"])
    next_request = cell_source("prepare").replace("REQUEST_GENERATION = 1", "REQUEST_GENERATION = 2")
    with pytest.raises(ValueError, match="Clear RESTORED_REQUEST_ID"):
        execute_checked_in_cell(next_request, variables)
    assert not fake.posts


def test_edit_before_post_reprepares_draft_without_generation_increment(monkeypatch):
    for name in ("TEXT_TO_SPEECH_REQUEST_ID", "TEXT_TO_SPEECH_REQUEST_SCOPE",
                 "TEXT_TO_SPEECH_EXISTING_JOB_ID"):
        monkeypatch.delenv(name, raising=False)
    fake = FakeRequests()
    variables = context(fake)
    prepare = cell_source("prepare")
    execute_checked_in_cell(prepare, variables)
    first = variables["_PREPARED_TTS_REQUEST"].copy()

    edited = prepare.replace("Xin chào! Đây là", "Xin chào! Đã sửa", 1).replace(
        '"cfg_value": 2.0', '"cfg_value": 1.5', 1
    )
    execute_checked_in_cell(edited, variables)
    next_draft = variables["_PREPARED_TTS_REQUEST"]
    assert next_draft["acknowledgement"] == "not_submitted"
    assert next_draft["generation"] == 1
    assert next_draft["key"] != first["key"]
    assert next_draft["fingerprint"] != first["fingerprint"]
    assert next_draft["payload"]["model_config"]["cfg_value"] == 1.5
    assert fake.posts == []

    unchanged_key = next_draft["key"]
    execute_checked_in_cell(edited, variables)
    assert variables["_PREPARED_TTS_REQUEST"]["key"] == unchanged_key
    assert fake.posts == []


def test_reconnect_before_post_reprepares_draft(monkeypatch):
    for name in ("TEXT_TO_SPEECH_REQUEST_ID", "TEXT_TO_SPEECH_REQUEST_SCOPE",
                 "TEXT_TO_SPEECH_EXISTING_JOB_ID"):
        monkeypatch.delenv(name, raising=False)
    fake = FakeRequests()
    variables = context(fake)
    prepare = cell_source("prepare")
    execute_checked_in_cell(prepare, variables)
    first_key = variables["_PREPARED_TTS_REQUEST"]["key"]
    variables["TEXT_TO_SPEECH_GATEWAY_URL"] = "https://replacement-gateway.example"
    with pytest.raises(ValueError, match="rerun Step 2"):
        execute_checked_in_cell(prepare, variables)
    assert variables["_PREPARED_TTS_REQUEST"]["key"] == first_key
    # Simulate a successful Step 2 catalog refresh after switching gateways.
    variables["model_catalog_scope"] = hashlib.sha256(json.dumps([
        variables["TEXT_TO_SPEECH_GATEWAY_URL"],
        variables["AUTHENTICATED_REQUEST_HEADERS"]["Authorization"],
    ], separators=(",", ":")).encode()).hexdigest()
    execute_checked_in_cell(prepare, variables)
    assert variables["_PREPARED_TTS_REQUEST"]["key"] != first_key
    assert variables["_PREPARED_TTS_REQUEST"]["acknowledgement"] == "not_submitted"
    assert fake.posts == []


@pytest.mark.parametrize("status", [200, 500])
def test_edit_after_accepted_or_uncertain_post_is_rejected(monkeypatch, status):
    for name in ("TEXT_TO_SPEECH_REQUEST_ID", "TEXT_TO_SPEECH_REQUEST_SCOPE",
                 "TEXT_TO_SPEECH_EXISTING_JOB_ID"):
        monkeypatch.delenv(name, raising=False)
    fake = FakeRequests(submission_status=status)
    variables = context(fake)
    prepare = cell_source("prepare")
    execute_checked_in_cell(prepare, variables)
    submit = cell_source("submit").replace(
        "SUBMIT_PAID_INFERENCE_JOB = False", "SUBMIT_PAID_INFERENCE_JOB = True", 1
    )
    if status == 500:
        with pytest.raises(requests.HTTPError):
            execute_checked_in_cell(submit, variables)
        assert variables["_PREPARED_TTS_REQUEST"]["acknowledgement"] == "uncertain"
    else:
        execute_checked_in_cell(submit, variables)
        assert variables["_PREPARED_TTS_REQUEST"]["acknowledgement"] == "accepted"

    first_key = variables["_PREPARED_TTS_REQUEST"]["key"]
    edited = prepare.replace('"cfg_value": 2.0', '"cfg_value": 1.5', 1)
    with pytest.raises(ValueError, match="Payload changed"):
        execute_checked_in_cell(edited, variables)
    assert variables["_PREPARED_TTS_REQUEST"]["key"] == first_key
    assert len(fake.posts) == 1


@pytest.mark.parametrize(
    ("schema", "bad_value"),
    [
        ({"type": "integer", "minimum": 4}, 2),
        ({"type": "integer", "minimum": 4}, "ten"),
        ({"type": "integer", "maximum": 30}, 31),
        ({"type": "integer", "enum": [5, 10]}, 15),
    ],
)
def test_step3_rejects_invalid_live_schema_values_before_post(
    monkeypatch, schema, bad_value,
):
    monkeypatch.delenv("TEXT_TO_SPEECH_EXISTING_JOB_ID", raising=False)
    monkeypatch.delenv("TEXT_TO_SPEECH_REQUEST_ID", raising=False)
    monkeypatch.delenv("TEXT_TO_SPEECH_REQUEST_SCOPE", raising=False)
    fake = FakeRequests()
    variables = context(fake)
    variables["model_catalog_response"].data["data"][0]["model_config_schema"] = {
        "type": "object", "properties": {"inference_timesteps": schema},
    }
    source = cell_source("prepare")
    original = '"cfg_value": 2.0, "inference_timesteps": 10,'
    assert source.count(original) == 1
    source = source.replace(
        original, f'"cfg_value": 2.0, "inference_timesteps": {bad_value!r},', 1
    )
    with pytest.raises(ValueError, match="Invalid model options"):
        execute_checked_in_cell(source, variables)
    assert fake.posts == []


def test_step3_uses_nested_catalog_schema_before_post(monkeypatch):
    monkeypatch.delenv("TEXT_TO_SPEECH_EXISTING_JOB_ID", raising=False)
    monkeypatch.delenv("TEXT_TO_SPEECH_REQUEST_ID", raising=False)
    fake = FakeRequests()
    variables = context(fake)
    variables["model_catalog_response"].data["data"][0]["model_config_schema"] = {
        "type": "object", "properties": {
            "gender": {"type": "object", "properties": {
                "style": {"enum": ["neutral"]},
            }},
        },
    }
    source = cell_source("prepare").replace(
        '"gender": "female"', '"gender": {"style": "unsupported"}', 1
    )
    with pytest.raises(ValueError, match="Invalid model options"):
        execute_checked_in_cell(source, variables)
    assert fake.posts == []


def test_step3_known_job_recovery_does_not_need_current_catalog(monkeypatch):
    fake = FakeRequests()
    variables = context(fake)
    variables.pop("model_catalog_response")
    monkeypatch.setenv("TEXT_TO_SPEECH_EXISTING_JOB_ID", "a" * 32)
    execute_checked_in_cell(cell_source("prepare"), variables)
    assert variables["SUBMITTED_JOB_ID"] == "a" * 32
    assert fake.posts == []


@pytest.mark.parametrize("recovery_text", ["", "   ", None])
def test_known_job_resume_skips_input_and_catalog_checks(monkeypatch, recovery_text):
    monkeypatch.setenv("TEXT_TO_SPEECH_EXISTING_JOB_ID", "b" * 32)
    monkeypatch.delenv("TEXT_TO_SPEECH_REQUEST_ID", raising=False)
    monkeypatch.delenv("TEXT_TO_SPEECH_REQUEST_SCOPE", raising=False)
    fake = FakeRequests()
    variables = context(fake)
    variables.pop("model_catalog_response")
    source = cell_source("prepare")
    input_line = next(line for line in source.splitlines() if line.startswith("TEXT_TO_SYNTHESIZE = "))
    source = source.replace(input_line, f"TEXT_TO_SYNTHESIZE = {recovery_text!r}", 1)
    execute_checked_in_cell(source, variables)
    assert variables["SUBMITTED_JOB_ID"] == "b" * 32
    # Even a deliberate opt-in cannot turn recovery into a new POST.
    submit = cell_source("submit").replace(
        "SUBMIT_PAID_INFERENCE_JOB = False", "SUBMIT_PAID_INFERENCE_JOB = True", 1
    )
    execute_checked_in_cell(submit, variables)
    assert fake.posts == []


def test_step3_rejects_disabled_model_before_new_draft(monkeypatch):
    monkeypatch.delenv("TEXT_TO_SPEECH_EXISTING_JOB_ID", raising=False)
    monkeypatch.delenv("TEXT_TO_SPEECH_REQUEST_ID", raising=False)
    monkeypatch.delenv("TEXT_TO_SPEECH_REQUEST_SCOPE", raising=False)
    fake = FakeRequests()
    variables = context(fake)
    variables["model_catalog_response"].data["data"][0]["enabled"] = False
    with pytest.raises(ValueError, match="Model disabled by deployment operator"):
        execute_checked_in_cell(
            cell_source("prepare").replace('SELECTED_MODEL_ID = "auto"', 'SELECTED_MODEL_ID = "voxcpm2"'),
            variables,
        )
    assert "_PREPARED_TTS_REQUEST" not in variables
    assert fake.posts == []


@pytest.mark.parametrize("submission_status", [200, 500])
def test_step3_recovery_ignores_disabled_model_after_attempt(
    monkeypatch, submission_status,
):
    monkeypatch.delenv("TEXT_TO_SPEECH_EXISTING_JOB_ID", raising=False)
    monkeypatch.delenv("TEXT_TO_SPEECH_REQUEST_ID", raising=False)
    monkeypatch.delenv("TEXT_TO_SPEECH_REQUEST_SCOPE", raising=False)
    fake = FakeRequests(submission_status=submission_status)
    variables = context(fake)
    prepare = cell_source("prepare")
    submit = cell_source("submit").replace(
        "SUBMIT_PAID_INFERENCE_JOB = False", "SUBMIT_PAID_INFERENCE_JOB = True", 1
    )
    execute_checked_in_cell(prepare, variables)
    if submission_status == 500:
        with pytest.raises(requests.HTTPError):
            execute_checked_in_cell(submit, variables)
        expected = "uncertain"
    else:
        execute_checked_in_cell(submit, variables)
        expected = "accepted"
    prepared = variables["_PREPARED_TTS_REQUEST"]
    saved_key = prepared["key"]
    variables["model_catalog_response"].data["data"][0]["enabled"] = False
    execute_checked_in_cell(prepare, variables)
    assert variables["_PREPARED_TTS_REQUEST"]["acknowledgement"] == expected
    assert variables["_PREPARED_TTS_REQUEST"]["key"] == saved_key
    assert len(fake.posts) == 1


@pytest.mark.parametrize("changed_field", ["gateway", "credential"])
def test_step3_rejects_catalog_from_different_connection_before_post(
    monkeypatch, changed_field,
):
    for name in ("TEXT_TO_SPEECH_EXISTING_JOB_ID", "TEXT_TO_SPEECH_REQUEST_ID",
                 "TEXT_TO_SPEECH_REQUEST_SCOPE"):
        monkeypatch.delenv(name, raising=False)
    fake = FakeRequests()
    variables = context(fake)
    if changed_field == "gateway":
        variables["TEXT_TO_SPEECH_GATEWAY_URL"] = "https://another.example.test"
    else:
        variables["AUTHENTICATED_REQUEST_HEADERS"]["Authorization"] = "Bearer another-client"
    with pytest.raises(ValueError, match="rerun Step 2"):
        execute_checked_in_cell(cell_source("prepare"), variables)
    assert not fake.posts


def test_step1_invalidates_catalog_only_on_connection_change(monkeypatch):
    fake = FakeRequests()
    variables = context(fake)
    saved_job = {"acknowledgement": "accepted", "job_id": "a" * 32}
    variables["_PREPARED_TTS_REQUEST"] = saved_job
    monkeypatch.setenv("TEXT_TO_SPEECH_API_BASE_URL", "http://127.0.0.1:8765")
    monkeypatch.setenv("TEXT_TO_SPEECH_API_BEARER_TOKEN", "example")
    execute_checked_in_cell(cell_source("connect"), variables)
    assert "model_catalog_response" in variables
    monkeypatch.setenv("TEXT_TO_SPEECH_API_BEARER_TOKEN", "another-client")
    execute_checked_in_cell(cell_source("connect"), variables)
    assert "model_catalog_response" not in variables
    assert "model_catalog_scope" not in variables
    assert variables["_PREPARED_TTS_REQUEST"] is saved_job
    assert not fake.posts


def test_step3_known_job_recovery_ignores_stale_catalog_scope(monkeypatch):
    fake = FakeRequests()
    variables = context(fake)
    variables["TEXT_TO_SPEECH_GATEWAY_URL"] = "https://different.example.test"
    monkeypatch.setenv("TEXT_TO_SPEECH_EXISTING_JOB_ID", "b" * 32)
    execute_checked_in_cell(cell_source("prepare"), variables)
    assert variables["SUBMITTED_JOB_ID"] == "b" * 32
    assert not fake.posts



@pytest.mark.parametrize("language", ["en", "vi"])
def test_live_catalog_nested_enum_and_full_schema(language, capsys):
    """Step 2 discovers enums and entire JSON Schema dynamically, GET only."""
    from tts_inference.contracts import HiggsTts3Options

    schema = HiggsTts3Options.model_json_schema()

    class CatalogRequests(FakeRequests):
        def get(self, url, *, headers, timeout, allow_redirects=False):
            assert allow_redirects is False
            self.gets.append(url)
            return FakeResponse(data={"data": [{
                "id": "higgs-tts-3", "enabled": True, "checkpoint": "test-checkpoint",
                "model_config_schema": schema,
            }]})

    fake = CatalogRequests()
    variables = context(fake)
    variables["DISPLAY_LANGUAGE"] = language
    source = cell_source("catalog")
    assert 'FULL_SCHEMA_MODEL_ID = ""' in source
    execute_checked_in_cell(source, variables)
    short_output = capsys.readouterr().out
    assert "elation" in short_output and "helplessness" in short_output
    assert "Complete JSON Schema for:" not in short_output
    assert "JSON Schema đầy đủ cho:" not in short_output
    assert fake.posts == []

    detailed = source.replace(
        'FULL_SCHEMA_MODEL_ID = ""', 'FULL_SCHEMA_MODEL_ID = "higgs-tts-3"', 1
    )
    execute_checked_in_cell(detailed, variables)
    detail_output = capsys.readouterr().out
    assert '"emotion"' in detail_output and '"anyOf"' in detail_output
    assert '"helplessness"' in detail_output
    assert fake.posts == []
    assert len(fake.gets) == 2


@pytest.mark.parametrize("model_id", ["moss-tts-v1.5", "voxcpm2"])
def test_notebook_schema_preflight_respects_server_cross_field_authority(model_id):
    """Actual server validators may be stricter than JSON Schema; docs must say so."""
    from jsonschema import Draft202012Validator
    from pydantic import ValidationError

    from tts_inference.contracts import MossTtsOptions, VoxCPM2Options

    option_class, payload = {
        "moss-tts-v1.5": (MossTtsOptions, {"duration_tokens": 2048, "max_new_tokens": 64}),
        "voxcpm2": (VoxCPM2Options, {"min_len": 100, "max_len": 64}),
    }[model_id]
    Draft202012Validator(option_class.model_json_schema()).validate(payload)
    with pytest.raises(ValidationError):
        option_class.model_validate(payload)

    cells = {cell["id"]: "".join(cell["source"])
             for cell in json.loads(NOTEBOOK.read_text())["cells"]}
    for cell_id in ("tts-prepare-guide", "three-tests-guide"):
        guide = cells[cell_id]
        assert "HTTP 422" in guide
        assert "cross-field" in guide
        assert "giữa các trường" in cells[cell_id + "-vi"]


@pytest.mark.parametrize("failure", ["http", "token", "interrupted"])
def test_failed_reconnect_blocks_all_network_cells_and_preserves_jobs(monkeypatch, failure):
    variables = context(FakeRequests())
    monkeypatch.setenv("TEXT_TO_SPEECH_API_BASE_URL", "https://original.example.test")
    monkeypatch.setenv("TEXT_TO_SPEECH_API_BEARER_TOKEN", "synthetic-token")
    execute_checked_in_cell(cell_source("connect"), variables)
    saved = {"acknowledgement": "accepted", "job_id": "a" * 32}
    variables["_PREPARED_TTS_REQUEST"] = saved
    if failure == "http":
        monkeypatch.setenv("TEXT_TO_SPEECH_API_BASE_URL", "http://remote.example.test")
    elif failure == "token":
        monkeypatch.setenv("TEXT_TO_SPEECH_API_BEARER_TOKEN", "invalid token")
    else:
        monkeypatch.delenv("TEXT_TO_SPEECH_API_BEARER_TOKEN", raising=False)
        def interrupted(*args, **kwargs):
            raise KeyboardInterrupt
        monkeypatch.setattr("getpass.getpass", interrupted)
        _mock_input_frontend(monkeypatch, allow_stdin=True)
    with pytest.raises((ValueError, KeyboardInterrupt)):
        execute_checked_in_cell(cell_source("connect"), variables)
    assert not variables["_TTS_CONNECTION_READY"]
    assert variables["TEXT_TO_SPEECH_GATEWAY_URL"] == "https://original.example.test"
    assert variables["_PREPARED_TTS_REQUEST"] is saved
    fake = FakeRequests()
    variables["requests"] = fake
    cells = {c["id"]: isolated_cell_source(c) for c in json.loads(NOTEBOOK.read_text())["cells"]}
    for cell_id in ("tts-models-code", "tts-prepare-code", "tts-submit-code",
                    "tts-poll-code", "three-tests-code", "three-tests-run-code"):
        with pytest.raises(ValueError, match="Run Step 1 successfully"):
            execute_checked_in_cell(cells[cell_id], variables)
    assert fake.posts == fake.gets == []
    monkeypatch.setenv("TEXT_TO_SPEECH_API_BASE_URL", "https://original.example.test")
    monkeypatch.setenv("TEXT_TO_SPEECH_API_BEARER_TOKEN", "synthetic-token")
    execute_checked_in_cell(cell_source("connect"), variables)
    assert variables["_TTS_CONNECTION_READY"]
    assert variables["_PREPARED_TTS_REQUEST"] is saved


@pytest.mark.parametrize("change", [
    {"TEXT_TO_SPEECH_GATEWAY_URL": "https://other.example.test"},
    {"AUTHENTICATED_REQUEST_HEADERS": {"Authorization": "Bearer other"}},
])
def test_get_only_recovery_scope_blocks_changed_connection(monkeypatch, change):
    monkeypatch.setenv("TEXT_TO_SPEECH_EXISTING_JOB_ID", "a" * 32)
    fake = FakeRequests(status="failed")
    variables = context(fake)
    execute_checked_in_cell(cell_source("prepare"), variables)
    variables.update(change)
    with pytest.raises(ValueError, match="Recovery scope changed"):
        execute_checked_in_cell(cell_source("poll"), variables)
    assert fake.gets == fake.posts == []
    execute_checked_in_cell(cell_source("prepare"), variables)
    execute_checked_in_cell(cell_source("poll"), variables)
    assert len(fake.gets) == 1
    assert fake.posts == []


@pytest.mark.parametrize("status", ["failed", "indeterminate"])
def test_terminal_recovery_displays_safe_diagnostics(monkeypatch, capsys, status):
    monkeypatch.setenv("TEXT_TO_SPEECH_EXISTING_JOB_ID", "a" * 32)

    class TerminalRequests(FakeRequests):
        def get(self, url, *, headers, timeout, allow_redirects=False):
            assert allow_redirects is False
            self.gets.append(url)
            return FakeResponse(data={"job_id": url.rsplit("/", 1)[-1], "model": "voxcpm2", "status": status, "diagnostics": {
                "error_code": "gpu_outcome_unknown", "events": [{"category": "job_claimed"}],
                "warnings": ["safe-warning"], "private_raw_error": "must-not-print",
            }})

    fake = TerminalRequests()
    variables = context(fake)
    execute_checked_in_cell(cell_source("prepare"), variables)
    execute_checked_in_cell(cell_source("poll"), variables)
    output = capsys.readouterr().out
    assert "gpu_outcome_unknown" in output and "job_claimed" in output
    assert "safe-warning" in output and "must-not-print" not in output
    assert len(fake.gets) == 1 and not fake.posts

@pytest.mark.parametrize("invalid_id", ["../../models", "a" * 31, "A" * 32, "a" * 32 + "/audio"])
def test_recovery_rejects_invalid_job_id_before_network(monkeypatch, invalid_id):
    monkeypatch.setenv("TEXT_TO_SPEECH_EXISTING_JOB_ID", invalid_id)
    fake = FakeRequests()
    ctx = context(fake)
    with pytest.raises(ValueError, match="Invalid recovery job ID"):
        execute_checked_in_cell(cell_source("prepare"), ctx)
    assert ctx["_TTS_REQUEST_READY"] is False
    assert fake.posts == fake.gets == []


@pytest.mark.parametrize("bad_id", [None, "../../models", 123, "a" * 31])
def test_invalid_acknowledgement_keeps_original_key(monkeypatch, bad_id):
    monkeypatch.delenv("TEXT_TO_SPEECH_EXISTING_JOB_ID", raising=False)

    class BadAck(FakeRequests):
        def post(self, url, *, headers, json, timeout, allow_redirects=False):
            assert allow_redirects is False
            self.posts.append((url, headers, json, timeout))
            return FakeResponse(data={"job_id": bad_id})

    fake = BadAck()
    ctx = context(fake)
    execute_checked_in_cell(cell_source("prepare"), ctx)
    original_key = ctx["_PREPARED_TTS_REQUEST"]["key"]
    with pytest.raises(ValueError, match="Invalid acknowledgement job ID"):
        execute_checked_in_cell(cell_source("submit").replace(
            "SUBMIT_PAID_INFERENCE_JOB = False", "SUBMIT_PAID_INFERENCE_JOB = True", 1
        ), ctx)
    assert ctx["_PREPARED_TTS_REQUEST"]["acknowledgement"] == "uncertain"
    assert ctx["_PREPARED_TTS_REQUEST"]["key"] == original_key
    assert ctx["SUBMITTED_JOB_ID"] is None
    assert len(fake.posts) == 1 and not fake.gets


@pytest.mark.parametrize("status", [301, 302, 307, 308])
def test_redirected_submission_is_uncertain_without_following(monkeypatch, status):
    monkeypatch.delenv("TEXT_TO_SPEECH_EXISTING_JOB_ID", raising=False)
    fake = FakeRequests(submission_status=status)
    ctx = context(fake)
    execute_checked_in_cell(cell_source("prepare"), ctx)
    key = ctx["_PREPARED_TTS_REQUEST"]["key"]
    with pytest.raises(requests.HTTPError, match="Redirect refused"):
        execute_checked_in_cell(cell_source("submit").replace(
            "SUBMIT_PAID_INFERENCE_JOB = False", "SUBMIT_PAID_INFERENCE_JOB = True", 1
        ), ctx)
    assert len(fake.posts) == 1 and fake.gets == []
    assert ctx["_PREPARED_TTS_REQUEST"]["acknowledgement"] == "uncertain"
    assert ctx["_PREPARED_TTS_REQUEST"]["key"] == key


def test_all_notebook_authenticated_calls_explicitly_disable_redirects():
    import ast
    cells = json.loads(NOTEBOOK.read_text())["cells"]
    calls = []
    for cell in cells:
        if cell["cell_type"] != "code":
            continue
        for node in ast.walk(ast.parse("".join(cell["source"]))):
            if (isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute)
                    and isinstance(node.func.value, ast.Name)
                    and node.func.value.id == "requests" and node.func.attr in ("get", "post")):
                calls.append(node)
                flag = next((k.value for k in node.keywords if k.arg == "allow_redirects"), None)
                assert isinstance(flag, ast.Constant) and flag.value is False
    assert len(calls) == 7  # Single and batch share one POST helper.


def test_catalog_redirect_invalidates_catalog_scope():
    class RedirectedCatalog(FakeRequests):
        def get(self, url, *, headers, timeout, allow_redirects=False):
            assert allow_redirects is False
            self.gets.append(url)
            return FakeResponse(status_code=307, headers={"Location": "https://other.example"})

    fake = RedirectedCatalog()
    ctx = context(fake)
    with pytest.raises(requests.HTTPError, match="Redirect refused"):
        execute_checked_in_cell(cell_source("catalog"), ctx)
    assert "model_catalog_scope" not in ctx
    assert len(fake.gets) == 1 and fake.posts == []


@pytest.mark.parametrize("language", ["en", "vi"])
@pytest.mark.parametrize("body", [{}, [], None, "not-json"])
def test_single_malformed_ack_retains_key(monkeypatch, language, body):
    monkeypatch.delenv("TEXT_TO_SPEECH_EXISTING_JOB_ID", raising=False)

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
    execute_checked_in_cell(cell_source("prepare"), ctx)
    key = ctx["_PREPARED_TTS_REQUEST"]["key"]
    with pytest.raises(ValueError, match="Invalid acknowledgement job ID|Job ID phản hồi không hợp lệ"):
        execute_checked_in_cell(cell_source("submit").replace(
            "SUBMIT_PAID_INFERENCE_JOB = False", "SUBMIT_PAID_INFERENCE_JOB = True", 1
        ), ctx)
    assert ctx["_PREPARED_TTS_REQUEST"]["acknowledgement"] == "uncertain"
    assert ctx["_PREPARED_TTS_REQUEST"]["key"] == key
    assert ctx["SUBMITTED_JOB_ID"] is None
    assert len(fake.posts) == 1 and not fake.gets


@pytest.mark.parametrize("timeout,expected", [(1200, [900, 300]), (300, [300])])
def test_single_respects_long_retry_after(monkeypatch, timeout, expected):
    monkeypatch.setenv("TEXT_TO_SPEECH_EXISTING_JOB_ID", "a" * 32)

    class Limited(FakeRequests):
        def get(self, url, *, headers, timeout, allow_redirects=False):
            self.gets.append(url)
            return FakeResponse(status_code=429, headers={"Retry-After": "900"})

    fake = Limited()
    ctx = context(fake)
    clock = FakeClock()
    ctx["time"] = clock
    execute_checked_in_cell(cell_source("prepare"), ctx)
    execute_checked_in_cell(cell_source("poll").replace(
        "POLL_TIMEOUT_SECONDS = 1200", f"POLL_TIMEOUT_SECONDS = {timeout}", 1
    ), ctx)
    assert clock.sleeps == expected
    assert len(fake.gets) == len(expected) and not fake.posts


@pytest.mark.parametrize("change", [{"job_id": "b" * 32}, {"model": "higgs-tts-3"}, {"job_id": None}])
def test_single_rejects_wrong_status_identity_before_audio(monkeypatch, change):
    monkeypatch.delenv("TEXT_TO_SPEECH_EXISTING_JOB_ID", raising=False)

    class WrongIdentity(FakeRequests):
        def get(self, url, *, headers, timeout, allow_redirects=False):
            assert not url.endswith("/audio")
            self.gets.append(url)
            return FakeResponse(data={"job_id": url.rsplit("/", 1)[-1],
                                      "model": "voxcpm2", "status": "completed", **change})

    fake = WrongIdentity()
    ctx = context(fake)
    execute_checked_in_cell(cell_source("prepare"), ctx)
    execute_checked_in_cell(cell_source("submit").replace(
        "SUBMIT_PAID_INFERENCE_JOB = False", "SUBMIT_PAID_INFERENCE_JOB = True", 1
    ), ctx)
    with pytest.raises(ValueError, match="Job response identity mismatch"):
        execute_checked_in_cell(cell_source("poll"), ctx)
    assert len(fake.posts) == len(fake.gets) == 1


@pytest.mark.parametrize("enabled", ["moss-tts-v1.5", "higgs-tts-3"])
def test_auto_model_uses_enabled_catalog_and_compatible_defaults(monkeypatch, enabled):
    for name in ("TEXT_TO_SPEECH_REQUEST_ID", "TEXT_TO_SPEECH_REQUEST_SCOPE",
                 "TEXT_TO_SPEECH_EXISTING_JOB_ID"):
        monkeypatch.delenv(name, raising=False)
    fake = FakeRequests()
    variables = context(fake)
    for row in variables["model_catalog_response"].data["data"]:
        row["enabled"] = row["id"] == enabled
        row["model_config_schema"] = {"type": "object", "additionalProperties": False}
    execute_checked_in_cell(cell_source("prepare"), variables)
    assert variables["SELECTED_MODEL_ID"] == enabled
    assert variables["_PREPARED_TTS_REQUEST"]["payload"]["model_config"] == {}
    assert not fake.posts


def test_auto_model_rejects_empty_catalog_before_submission(monkeypatch):
    for name in ("TEXT_TO_SPEECH_REQUEST_ID", "TEXT_TO_SPEECH_REQUEST_SCOPE",
                 "TEXT_TO_SPEECH_EXISTING_JOB_ID"):
        monkeypatch.delenv(name, raising=False)
    fake = FakeRequests()
    variables = context(fake)
    for row in variables["model_catalog_response"].data["data"]:
        row["enabled"] = False
    with pytest.raises(ValueError):
        execute_checked_in_cell(cell_source("prepare"), variables)
    assert not variables["_TTS_REQUEST_READY"]
    assert not fake.posts



@pytest.fixture
def run_all_client(monkeypatch, tmp_path):
    """Run the checked-in notebook; only first-cell settings may be overridden."""
    import ast
    import sys
    import types

    from fastapi.testclient import TestClient

    from tts_inference.gateway import create_gateway
    from tts_inference.mock import MockDispatcher
    from tts_inference.security import InProcessGuard

    cells = [cell for cell in json.loads(NOTEBOOK.read_text())["cells"]
             if cell["cell_type"] == "code"]
    assert cells[0]["id"] == "tts-config-code"
    token = "local-demo-key-of-32-plus-characters"
    base = "http://127.0.0.1:8765"
    guard = InProcessGuard(job_limit=100)
    app = create_gateway(MockDispatcher(), client_keys={"local": token}, guard=guard)
    state = {"posts": [], "gets": [], "audio": [], "display": [], "failure": None,
             "lose_ack": False, "catalog_override": None, "contexts": [], "guard": guard, "post_override": None}
    for key in ("TEXT_TO_SPEECH_EXISTING_JOB_ID", "TEXT_TO_SPEECH_REQUEST_ID",
                "TEXT_TO_SPEECH_REQUEST_SCOPE"):
        monkeypatch.delenv(key, raising=False)
    for key in EXTERNAL_CONFIG_KEYS:
        monkeypatch.delenv(key, raising=False)
    monkeypatch.setitem(sys.modules, "kaggle_secrets", None)
    monkeypatch.setenv("TEXT_TO_SPEECH_API_BASE_URL", base)
    monkeypatch.setenv("TEXT_TO_SPEECH_API_BEARER_TOKEN", token)
    monkeypatch.chdir(tmp_path)
    display = types.ModuleType("IPython.display")
    display.Audio = lambda **kwargs: state["audio"].append(kwargs["data"]) or kwargs
    display.Markdown = lambda value: value
    display.display = state["display"].append
    monkeypatch.setitem(sys.modules, "IPython.display", display)
    monkeypatch.setitem(sys.modules, "matplotlib.pyplot", None)

    with TestClient(app) as client:
        def adapt(method, url, *, headers, timeout, allow_redirects, **kwargs):
            assert url.startswith(base + "/v1/") and allow_redirects is False
            path = url[len(base):]
            if method == "POST":
                assert any(p.startswith("/v1/models/") for p in state["gets"])
                state["posts"].append((path, headers.get("Idempotency-Key"), kwargs["json"]))
            else:
                state["gets"].append(path)
            failure = state["failure"]
            if failure is not None and path.startswith("/v1/models/"):
                if failure == "timeout":
                    raise requests.Timeout("mock protected GET timeout")
                response = requests.Response()
                response.status_code = failure
                response._content = b"{}"
                return response
            if method == "POST" and state["post_override"] is not None:
                overridden = state["post_override"](len(state["posts"]))
                if overridden is not None:
                    response = requests.Response()
                    response.status_code, body, response.headers = overridden
                    response._content = json.dumps(body).encode()
                    return response
            result = client.request(method, path, headers=headers, follow_redirects=False, **kwargs)
            response = requests.Response()
            response.status_code = result.status_code
            response._content = result.content
            response.headers.update(result.headers)
            if path == "/v1/models" and state["catalog_override"] is not None:
                response._content = json.dumps(state["catalog_override"](result.json())).encode()
            if method == "POST" and state["lose_ack"]:
                state["lose_ack"] = False
                raise requests.Timeout("mock lost POST acknowledgement")
            return response

        def blocked_network(*args, **kwargs):
            raise AssertionError("Unexpected outbound network access")

        monkeypatch.setattr(requests, "get", lambda *a, **kw: adapt("GET", *a, **kw))
        monkeypatch.setattr(requests, "post", lambda *a, **kw: adapt("POST", *a, **kw))
        monkeypatch.setattr(requests.sessions.Session, "request", blocked_network)

        def execute(context=None, **settings):
            if context is None:
                context = {}
            state["contexts"].append(context)
            for cell in cells:
                source = "".join(cell["source"])
                if cell["id"] == "tts-config-code":
                    names = set()
                    for node in reversed(ast.parse(source).body):
                        if (isinstance(node, ast.Assign)
                                and isinstance(node.targets[0], ast.Name)
                                and node.targets[0].id in settings):
                            name = node.targets[0].id
                            names.add(name)
                            source = source.replace(ast.get_source_segment(source, node),
                                                    f"{name} = {settings[name]!r}", 1)
                    assert names == set(settings), "Test tried to edit an implementation setting"
                exec(compile(source, cell["id"], "exec"), context)  # noqa: S102
            return context

        yield execute, state


@pytest.mark.parametrize(("mode", "count"), [
    ("discovery", 0), ("single", 1), ("quick", 3),
    ("multilingual", 18), ("full", 24), ("classic", 9),
])
def test_run_all_selected_mode_exact_jobs(run_all_client, mode, count):
    execute, state = run_all_client
    ctx = execute(DEMO_MODE=mode, CONFIRM_PAID_INFERENCE=True)
    assert len(state["posts"]) == count
    assert len(state["audio"]) == count
    assert all(wav.startswith(b"RIFF") for wav in state["audio"])
    if mode in ("single", "quick"):
        execute(ctx, DEMO_MODE=mode, CONFIRM_PAID_INFERENCE=True)
        assert len(state["posts"]) == count


def test_run_all_default_and_private_export_skip(run_all_client, tmp_path):
    execute, state = run_all_client
    execute(EXPORT_RESULTS=True)
    assert not state["posts"] and not state["audio"]
    assert not list(tmp_path.iterdir())


def test_run_all_subset_and_disabled_selection(run_all_client):
    execute, state = run_all_client
    state["catalog_override"] = lambda data: {"data": [
        {**row, "enabled": row["id"] == "voxcpm2"} for row in data["data"]
    ]}
    execute(CONFIRM_PAID_INFERENCE=True)
    assert len(state["posts"]) == 1
    assert state["posts"][0][2]["model"] == "voxcpm2"
    with pytest.raises(ValueError):
        execute(CONFIRM_PAID_INFERENCE=True, SELECTED_MODELS=["higgs-tts-3"])
    assert len(state["posts"]) == 1


@pytest.mark.parametrize("failure", [401, 403, 429, 302, "timeout"])
def test_run_all_authentication_failure_never_posts(run_all_client, failure):
    execute, state = run_all_client
    state["failure"] = failure
    with pytest.raises(requests.RequestException):
        execute(CONFIRM_PAID_INFERENCE=True)
    assert not state["posts"]
    assert state["contexts"][-1].get("_TTS_AUTH_SCOPE") is None


@pytest.mark.parametrize("mode", ["single", "quick"])
def test_run_all_uncertain_admission_requires_explicit_original_retry(run_all_client, mode):
    execute, state = run_all_client
    settings = {"DEMO_MODE": mode, "CONFIRM_PAID_INFERENCE": True}
    state["lose_ack"] = True
    with pytest.raises(requests.Timeout):
        execute(**settings)
    ctx = state["contexts"][-1]
    original = state["posts"][0]
    with pytest.raises(ValueError):
        execute(ctx, **settings)
    assert len(state["posts"]) == 1
    other = "quick" if mode == "single" else "single"
    with pytest.raises(ValueError):
        execute(ctx, DEMO_MODE=other, CONFIRM_PAID_INFERENCE=True)
    assert len(state["posts"]) == 1
    execute(ctx, **settings, RETRY_UNCERTAIN_ADMISSION=True)
    assert state["posts"][1] == original
    assert len(state["posts"]) == (2 if mode == "single" else 4)


@pytest.mark.parametrize("settings", [
    {"DEMO_MODE": "invalid"},
    {"CONFIRM_PAID_INFERENCE": "yes"},
    {"SELECTED_MODELS": []},
    {"SELECTED_MODELS": ["voxcpm2", "voxcpm2"]},
    {"POLL_TIMEOUT_SECONDS": 0},
])
def test_run_all_invalid_config_never_posts(run_all_client, settings):
    execute, state = run_all_client
    with pytest.raises(ValueError):
        execute(**settings)
    assert not state["posts"] and not state["gets"]



def test_run_all_kaggle_secrets_without_interactive_prompts(run_all_client, monkeypatch):
    import sys
    import types

    execute, state = run_all_client
    names = ["TEXT_TO_SPEECH_API_BASE_URL", "TEXT_TO_SPEECH_API_BEARER_TOKEN"]
    values = {name: os.environ[name] for name in names}
    requested = []
    for name in names:
        monkeypatch.delenv(name)

    class UserSecretsClient:
        def get_secret(self, name):
            requested.append(name)
            return values[name]

    module = types.ModuleType("kaggle_secrets")
    module.UserSecretsClient = UserSecretsClient
    monkeypatch.setitem(sys.modules, "kaggle_secrets", module)

    def unexpected_prompt(*args, **kwargs):
        raise AssertionError("Unexpected interactive prompt")

    monkeypatch.setattr("builtins.input", unexpected_prompt)
    monkeypatch.setattr("getpass.getpass", unexpected_prompt)
    execute()
    assert requested == names
    assert not state["posts"]
    assert any(path.startswith("/v1/models/") for path in state["gets"])


@pytest.mark.parametrize("mode", ["quick", "discovery"])
def test_run_all_missing_token_fails_closed_or_public_discovery(run_all_client, monkeypatch, mode):
    import sys

    execute, state = run_all_client
    monkeypatch.delenv("TEXT_TO_SPEECH_API_BEARER_TOKEN")
    monkeypatch.setitem(sys.modules, "kaggle_secrets", None)
    monkeypatch.setenv("KAGGLE_KERNEL_RUN_TYPE", "Batch")
    if mode == "quick":
        with pytest.raises(ValueError, match="TEXT_TO_SPEECH_API_BEARER_TOKEN"):
            execute(DEMO_MODE=mode, CONFIRM_PAID_INFERENCE=True)
        assert not state["gets"]
    else:
        execute(DEMO_MODE=mode)
        assert state["gets"] == ["/v1/models"]
    assert not state["posts"]


def test_run_all_catalog_growth_cannot_expand_paid_quick_plan(run_all_client):
    execute, state = run_all_client
    state["catalog_override"] = lambda data: {"data": [
        *data["data"], {**data["data"][0], "id": "unexpected-fourth-model", "enabled": True}
    ]}
    with pytest.raises(ValueError, match="exceeds the documented job count"):
        execute(CONFIRM_PAID_INFERENCE=True)
    assert not state["posts"]


def test_run_all_private_preview_requires_explicit_opt_in(run_all_client, capsys):
    execute, state = run_all_client
    samples = ["private-a", "private-b", "private-c"]
    execute(DEMO_MODE="classic", CLASSIC_TEXTS=samples)
    output = capsys.readouterr().out
    assert all(text not in output for text in samples)
    execute(DEMO_MODE="classic", CLASSIC_TEXTS=samples, PREVIEW_PRIVATE_INPUTS=True)
    output = capsys.readouterr().out
    assert all(text in output for text in samples)
    assert not state["posts"]


def test_run_all_new_generation_after_completion_is_explicit(run_all_client):
    execute, state = run_all_client
    ctx = execute(CONFIRM_PAID_INFERENCE=True)
    assert len(state["posts"]) == 3
    first = [post[1] for post in state["posts"]]
    execute(ctx, CONFIRM_PAID_INFERENCE=True)
    assert len(state["posts"]) == 3
    execute(ctx, CONFIRM_PAID_INFERENCE=True, SHOWCASE_GENERATION=2)
    assert len(state["posts"]) == 6
    assert set(first).isdisjoint(post[1] for post in state["posts"][3:])

@pytest.mark.parametrize(("mode", "count"), [("multilingual", 18), ("full", 24)])
def test_run_all_default_admission_quota_waits_with_same_key(run_all_client, monkeypatch, mode, count):
    """Exercise real CPU mock quota without a real five-minute sleep."""
    execute, state = run_all_client
    guard = state["guard"]
    guard.job_limit = 12
    waits = []

    def advance_quota_window(seconds):
        waits.append(seconds)
        with guard.lock:
            for events in guard.counters.values():
                for index in range(len(events)):
                    events[index] -= seconds + 1

    monkeypatch.setattr(time, "sleep", advance_quota_window)
    execute(DEMO_MODE=mode, CONFIRM_PAID_INFERENCE=True)
    assert len(state["posts"]) == count + 1
    assert state["posts"][12] == state["posts"][13]
    assert len({post[1] for post in state["posts"]}) == count
    assert len(state["audio"]) == count
    assert len(waits) == 1 and 1 <= waits[0] <= 300


def test_run_all_bounded_quota_rejection_preserves_partial_results(run_all_client, monkeypatch):
    execute, state = run_all_client
    state["guard"].job_limit = 12
    with pytest.raises(requests.HTTPError) as error:
        execute(DEMO_MODE="multilingual", CONFIRM_PAID_INFERENCE=True, MAX_ADMISSION_WAIT_SECONDS=0)
    assert error.value.response.status_code == 429
    ctx = state["contexts"][-1]
    assert len(ctx["showcase_results"]) == 12
    assert len(ctx["showcase_audio"]) == 12
    assert len(state["audio"]) == 12
    assert list(ctx["_TTS_SHOWCASE_BATCH"]["ack"].values()).count("rejected") == 1
    first = state["posts"][12]
    with state["guard"].lock:
        state["guard"].counters.clear()
    execute(ctx, DEMO_MODE="multilingual", CONFIRM_PAID_INFERENCE=True, MAX_ADMISSION_WAIT_SECONDS=0)
    assert state["posts"][13] == first
    assert len({post[1] for post in state["posts"]}) == 18


@pytest.mark.parametrize("mode", ["single", "quick"])
def test_run_all_unknown_429_stays_uncertain(run_all_client, mode):
    execute, state = run_all_client
    state["post_override"] = lambda count: (429, {"detail": "Unrecognized upstream response"}, {"Retry-After": "1"})
    with pytest.raises(requests.HTTPError):
        execute(DEMO_MODE=mode, CONFIRM_PAID_INFERENCE=True)
    ctx = state["contexts"][-1]
    assert len(state["posts"]) == 1
    with pytest.raises(ValueError):
        execute(ctx, DEMO_MODE=mode, CONFIRM_PAID_INFERENCE=True)
    assert len(state["posts"]) == 1


@pytest.mark.parametrize("show_private", [False, True])
def test_run_all_single_private_preview(run_all_client, capsys, show_private):
    execute, state = run_all_client
    marker = "REVIEW_PRIVATE_OPTION"
    execute(DEMO_MODE="single", SINGLE_MODEL_OPTIONS={"voice_description": marker},
            PREVIEW_PRIVATE_INPUTS=show_private)
    assert (marker in capsys.readouterr().out) is show_private
    assert not state["posts"]


def test_run_all_disabled_model_dry_run_fails_before_post(run_all_client):
    execute, state = run_all_client
    state["catalog_override"] = lambda data: {"data": [
        {**row, "enabled": row["id"] == "voxcpm2"} for row in data["data"]
    ]}
    with pytest.raises(ValueError):
        execute(SELECTED_MODELS=["higgs-tts-3"])
    assert not state["posts"]


def test_rerunning_first_configuration_cell_invalidates_previous_authorization(run_all_client):
    execute, state = run_all_client
    ctx = execute(DEMO_MODE="quick", CONFIRM_PAID_INFERENCE=True)
    cells = {cell["id"]: cell for cell in json.loads(NOTEBOOK.read_text())["cells"]}
    assert len(state["posts"]) == 3
    exec("".join(cells["tts-config-code"]["source"]), ctx)  # noqa: S102
    assert ctx["_TTS_CONFIG"] is None
    assert not ctx["_TTS_CONNECTION_READY"] and ctx["_TTS_AUTH_SCOPE"] is None
    assert not ctx["_TTS_REQUEST_READY"] and not ctx["_TTS_SHOWCASE_BATCH_READY"]
    with pytest.raises(ValueError):
        exec("".join(cells["tts-connect-code"]["source"]), ctx)  # noqa: S102
    assert len(state["posts"]) == 3

def _mock_input_frontend(monkeypatch, *, allow_stdin):
    """Model the input capability of the current execute request."""
    import sys
    from types import ModuleType, SimpleNamespace

    monkeypatch.delenv("CI", raising=False)
    monkeypatch.setenv("KAGGLE_KERNEL_RUN_TYPE", "Interactive")
    kernel = SimpleNamespace(get_parent=lambda: {"content": {"allow_stdin": allow_stdin}})
    module = ModuleType("IPython")
    module.get_ipython = lambda: SimpleNamespace(kernel=kernel)
    monkeypatch.setitem(sys.modules, "IPython", module)


@pytest.mark.parametrize("missing", ["url", "token", "both"])
def test_run_all_interactive_missing_settings_prompt_only_as_needed(run_all_client, monkeypatch, missing):
    import sys

    execute, state = run_all_client
    base = os.environ["TEXT_TO_SPEECH_API_BASE_URL"]
    token = os.environ["TEXT_TO_SPEECH_API_BEARER_TOKEN"]
    monkeypatch.setitem(sys.modules, "kaggle_secrets", None)
    _mock_input_frontend(monkeypatch, allow_stdin=True)
    if missing in ("url", "both"):
        monkeypatch.setenv("TEXT_TO_SPEECH_API_BASE_URL", "  ")
    if missing in ("token", "both"):
        monkeypatch.delenv("TEXT_TO_SPEECH_API_BEARER_TOKEN")
    prompts = []
    monkeypatch.setattr("builtins.input", lambda _: prompts.append("url") or base)
    monkeypatch.setattr("getpass.getpass", lambda _: prompts.append("token") or token)
    execute()
    assert prompts == {"url": ["url"], "token": ["token"], "both": ["url", "token"]}[missing]
    assert state["gets"] and not state["posts"]


@pytest.mark.parametrize("run_type,allow_stdin,missing", [
    ("Batch", True, "url"), ("Batch", True, "token"),
    ("Interactive", False, "url"), ("Interactive", False, "token"),
    ("Unknown", True, "url"),
])
def test_run_all_background_never_prompts(run_all_client, monkeypatch, run_type, allow_stdin, missing):
    import sys

    execute, state = run_all_client
    _mock_input_frontend(monkeypatch, allow_stdin=allow_stdin)
    monkeypatch.setenv("KAGGLE_KERNEL_RUN_TYPE", run_type)
    monkeypatch.setitem(sys.modules, "kaggle_secrets", None)
    name = {"url": "TEXT_TO_SPEECH_API_BASE_URL", "token": "TEXT_TO_SPEECH_API_BEARER_TOKEN"}[missing]
    monkeypatch.delenv(name)

    def unexpected(*args):
        raise AssertionError("Background execution requested stdin")

    monkeypatch.setattr("builtins.input", unexpected)
    monkeypatch.setattr("getpass.getpass", unexpected)
    with pytest.raises(ValueError, match=name):
        execute(CONFIRM_PAID_INFERENCE=True)
    assert not state["gets"] and not state["posts"]


def test_run_all_interactive_discovery_never_prompts_for_token(run_all_client, monkeypatch):
    import sys

    execute, state = run_all_client
    _mock_input_frontend(monkeypatch, allow_stdin=True)
    monkeypatch.setitem(sys.modules, "kaggle_secrets", None)
    monkeypatch.delenv("TEXT_TO_SPEECH_API_BEARER_TOKEN")

    def unexpected(*args):
        raise AssertionError("Discovery requested a token")

    monkeypatch.setattr("getpass.getpass", unexpected)
    execute(DEMO_MODE="discovery")
    assert state["gets"] == ["/v1/models"] and not state["posts"]


@pytest.mark.parametrize("failure", ["eof", "unsupported", "unsafe_echo", "empty"])
def test_run_all_interactive_token_input_failure_is_safe(run_all_client, monkeypatch, failure):
    import getpass
    import sys
    import warnings

    execute, state = run_all_client
    _mock_input_frontend(monkeypatch, allow_stdin=True)
    monkeypatch.setitem(sys.modules, "kaggle_secrets", None)
    monkeypatch.delenv("TEXT_TO_SPEECH_API_BEARER_TOKEN")

    def prompt(*args):
        if failure == "eof":
            raise EOFError
        if failure == "unsupported":
            raise NotImplementedError
        if failure == "unsafe_echo":
            warnings.warn("Cannot hide input", getpass.GetPassWarning, stacklevel=2)
        return ""

    monkeypatch.setattr("getpass.getpass", prompt)
    with pytest.raises(ValueError, match="TEXT_TO_SPEECH_API_BEARER_TOKEN"):
        execute(CONFIRM_PAID_INFERENCE=True)
    assert not state["gets"] and not state["posts"]


@pytest.mark.parametrize("frontend", ["ci", "no_kernel", "unknown_stdin"])
def test_run_all_unknown_or_ci_input_is_not_requested(run_all_client, monkeypatch, frontend):
    import sys
    from types import ModuleType, SimpleNamespace

    execute, state = run_all_client
    _mock_input_frontend(monkeypatch, allow_stdin=True)
    if frontend == "ci":
        monkeypatch.setenv("CI", "true")
    else:
        monkeypatch.delenv("KAGGLE_KERNEL_RUN_TYPE")
        module = ModuleType("IPython")
        kernel = None if frontend == "no_kernel" else SimpleNamespace(get_parent=dict)
        module.get_ipython = lambda: SimpleNamespace(kernel=kernel)
        monkeypatch.setitem(sys.modules, "IPython", module)
        monkeypatch.setattr(sys, "stdin", SimpleNamespace(isatty=lambda: False))
    monkeypatch.setitem(sys.modules, "kaggle_secrets", None)
    monkeypatch.delenv("TEXT_TO_SPEECH_API_BASE_URL")

    def unexpected(*args):
        raise AssertionError("Unsupported frontend requested stdin")

    monkeypatch.setattr("builtins.input", unexpected)
    monkeypatch.setattr("getpass.getpass", unexpected)
    with pytest.raises(ValueError, match="TEXT_TO_SPEECH_API_BASE_URL"):
        execute(CONFIRM_PAID_INFERENCE=True)
    assert not state["gets"] and not state["posts"]

@pytest.mark.parametrize(("language", "models", "expected"), [
    ("en", "all", "3 jobs"),
    ("en", ["moss-tts-v1.5"], "1 job"),
    ("vi", "all", "3 tác vụ"),
    ("vi", ["moss-tts-v1.5"], "1 tác vụ"),
])
def test_run_all_localized_preview_job_count(run_all_client, capsys, language, models, expected):
    execute, state = run_all_client
    execute(DISPLAY_LANGUAGE=language, SELECTED_MODELS=models)
    output = capsys.readouterr().out
    assert any(line.endswith("| " + expected) for line in output.splitlines())
    assert not state["posts"]


@pytest.fixture
def zero_edit_config(monkeypatch):
    """Execute the original configuration cells, without editing their sources."""
    import sys
    import types

    for key in list(os.environ):
        if key.startswith("TTS_") or key in (
            "TEXT_TO_SPEECH_EXISTING_JOB_ID", "TEXT_TO_SPEECH_REQUEST_ID",
            "TEXT_TO_SPEECH_REQUEST_SCOPE",
        ):
            monkeypatch.delenv(key)
    secrets = {}
    module = types.ModuleType("kaggle_secrets")

    class UserSecretsClient:
        def get_secret(self, name):
            return secrets[name]

    module.UserSecretsClient = UserSecretsClient
    monkeypatch.setitem(sys.modules, "kaggle_secrets", module)
    cells = {c["id"]: "".join(c["source"]) for c in json.loads(NOTEBOOK.read_text())["cells"]}
    variables = {}
    exec(cells["tts-config-code"], variables)  # noqa: S102

    def validate():
        exec(cells["tts-config-validation-code"], variables)  # noqa: S102
        return variables["_TTS_CONFIG"]

    return validate, variables, secrets


def test_first_cell_overrides_legacy_environment_and_secrets(zero_edit_config, monkeypatch):
    validate, variables, secrets = zero_edit_config
    for key in EXTERNAL_CONFIG_KEYS:
        monkeypatch.setenv(key, "invalid-legacy-value")
        secrets[key] = "true"
    assert validate()["confirm"] is False
    assert validate()["mode"] == "quick"
    variables.update(DEMO_MODE="full", CONFIRM_PAID_INFERENCE=True,
                     EXPORT_RESULTS=True, DISPLAY_LANGUAGE="vi")
    config = validate()
    assert (config["mode"], config["confirm"], config["export"], config["language"]) == (
        "full", True, True, "vi",
    )
    variables["CONFIRM_PAID_INFERENCE"] = False
    assert validate()["confirm"] is False


@pytest.mark.parametrize(("name", "value"), [
    ("CONFIRM_PAID_INFERENCE", ""), ("CONFIRM_PAID_INFERENCE", "yes"),
    ("EXPORT_RESULTS", 1), ("DEMO_MODE", "unsupported"),
    ("SELECTED_MODELS", ["voxcpm2", "voxcpm2"]),
    ("SELECTED_MODELS", {}), ("CLASSIC_TEXTS", [123]),
    ("SINGLE_MODEL_OPTIONS", []), ("SHOWCASE_OPTIONS", None),
    ("POLL_TIMEOUT_SECONDS", -1), ("MAX_ADMISSION_WAIT_SECONDS", 301),
    ("INSTALL_DEPENDENCIES", "true"),
    ("RESUME_EXISTING_JOB_ID", 123),
])
def test_first_cell_invalid_settings_fail_closed(zero_edit_config, name, value):
    validate, variables, _ = zero_edit_config
    variables[name] = value
    with pytest.raises(ValueError):
        validate()
    assert variables["_TTS_CONFIG"] is None
    assert variables["_TTS_CONNECTION_READY"] is False


def test_first_cell_custom_single(zero_edit_config):
    validate, variables, _ = zero_edit_config
    variables.update(DEMO_MODE="single", SELECTED_MODELS=["voxcpm2"],
                     SINGLE_TEXT="Synthetic test text",
                     SINGLE_MODEL_OPTIONS={"inference_timesteps": 12})
    config = validate()
    assert config["models"] == ["voxcpm2"]
    assert config["single_text"] == "Synthetic test text"
    assert config["single_options"] == {"inference_timesteps": 12}
    assert config["confirm"] is False


def test_first_cell_full_mock_archive(run_all_client, tmp_path):
    """Full workload uses only first-cell settings and a strictly local mock."""
    import zipfile
    from collections import Counter

    execute, state = run_all_client
    execute(DEMO_MODE="full", EXPORT_RESULTS=True)
    assert not state["posts"]
    ctx = execute(DEMO_MODE="full", EXPORT_RESULTS=True, CONFIRM_PAID_INFERENCE=True)
    assert len(state["posts"]) == len(state["audio"]) == 24
    assert Counter(payload["model"] for _, _, payload in state["posts"]) == {
        "moss-tts-v1.5": 8, "higgs-tts-3": 8, "voxcpm2": 8,
    }
    assert len({key for _, key, _ in state["posts"]}) == 24
    assert len(ctx["showcase_results"]) == 24
    directory, = [p for p in tmp_path.iterdir() if p.is_dir()]
    archive = directory.with_suffix(".zip")
    assert archive.is_file()
    manifest = json.loads((directory / "manifest.json").read_text())
    assert manifest == {"schema_version": 1, "partial": False,
                        "record_count": 24, "completed_count": 24, "wav_count": 24,
                        "mock_result_count": 24, "non_speech_count": 24,
                        "unknown_mock_flag_count": 0, "unknown_speech_flag_count": 0}
    with zipfile.ZipFile(archive) as z:
        assert z.testzip() is None
        assert set(z.namelist()) == {p.name for p in directory.iterdir()}
        assert len(z.namelist()) == 28
        for name in z.namelist():
            assert z.read(name) == (directory / name).read_bytes()
    assert Counter(p.read_bytes() for p in directory.glob("*.wav")) == Counter(state["audio"])
    for line in (directory / "SHA256SUMS.txt").read_text().splitlines():
        digest, name = line.split(maxsplit=1)
        assert hashlib.sha256((directory / name).read_bytes()).hexdigest() == digest


@pytest.mark.parametrize(("missing", "installed_version", "opt_in"), [
    (True, "", False),
    (False, "3.0.0", False),
    (False, "3.0.0", True),
])
def test_dependency_preflight_blocks_unsafe_runtime(zero_edit_config, monkeypatch,
                                                    missing, installed_version, opt_in):
    import importlib.metadata
    import subprocess

    validate, variables, _ = zero_edit_config
    original = importlib.metadata.version

    def version(name):
        if name == "requests":
            if missing:
                raise importlib.metadata.PackageNotFoundError(name)
            return installed_version
        return original(name)

    def forbidden_install(*args, **kwargs):
        pytest.fail("Unexpected package installation")

    monkeypatch.setattr(importlib.metadata, "version", version)
    monkeypatch.setattr(subprocess, "run", forbidden_install)
    variables["INSTALL_DEPENDENCIES"] = opt_in
    with pytest.raises(ValueError, match="Client dependencies required"):
        validate()
    assert variables["_TTS_CONFIG"] is None
    assert variables["_TTS_CONNECTION_READY"] is False


@pytest.mark.parametrize("success", [False, True])
def test_dependency_install_only_missing_on_explicit_opt_in(zero_edit_config, monkeypatch, success):
    import importlib.metadata
    import subprocess
    from types import SimpleNamespace

    validate, variables, _ = zero_edit_config
    original = importlib.metadata.version
    calls = []

    def version(name):
        if name == "requests" and not (success and calls):
            raise importlib.metadata.PackageNotFoundError(name)
        return original(name)

    def install(args, **kwargs):
        calls.append(args)
        assert args[-1:] == ["requests>=2.31,<3"]
        assert kwargs["capture_output"] is True
        assert kwargs["timeout"] == 120
        return SimpleNamespace(returncode=0 if success else 1)

    monkeypatch.setattr(importlib.metadata, "version", version)
    monkeypatch.setattr(subprocess, "run", install)
    variables["INSTALL_DEPENDENCIES"] = True
    if success:
        assert validate()["confirm"] is False
    else:
        with pytest.raises(ValueError, match="Dependency installation failed"):
            validate()
        assert variables["_TTS_CONFIG"] is None
    assert len(calls) == 1


def test_first_cell_private_recovery(zero_edit_config):
    validate, variables, _ = zero_edit_config
    variables.update(DEMO_MODE="single", RESUME_EXISTING_JOB_ID="a" * 32,
                     REQUEST_GENERATION=2)
    config = validate()
    assert config["single_recovery"]["job_id"] == "a" * 32
    assert config["generation"] == 2
    assert config["confirm"] is False and config["retry_uncertain"] is False
    variables.update(DEMO_MODE="full", RESUME_EXISTING_JOB_ID="",
                     SHOWCASE_RECOVERED_JOB_IDS={"voxcpm2:1": "b" * 32})
    config = validate()
    assert config["showcase_recovered"] == {"voxcpm2:1": "b" * 32}
    assert config["confirm"] is False and config["retry_uncertain"] is False


def test_effective_settings_report(zero_edit_config, capsys):
    validate, variables, _ = zero_edit_config
    variables.update(DEMO_MODE="full", SINGLE_TEXT="synthetic-test-marker")
    validate()
    output = capsys.readouterr().out
    assert "DEMO_MODE=full [configuration cell]" in output
    assert "CONFIRM_PAID_INFERENCE=False" in output
    assert "synthetic-test-marker" not in output


def test_run_all_first_cell_known_single_job_recovers_without_post(run_all_client):
    execute, state = run_all_client
    original = execute(DEMO_MODE="single", CONFIRM_PAID_INFERENCE=True)
    job_id = original["SUBMITTED_JOB_ID"]
    assert job_id and len(state["posts"]) == 1
    restored = execute(DEMO_MODE="single", RESUME_EXISTING_JOB_ID=job_id)
    assert restored["SUBMITTED_JOB_ID"] == job_id
    assert len(state["posts"]) == 1


def test_run_all_legacy_paid_overrides_cannot_submit(run_all_client, monkeypatch):
    execute, state = run_all_client
    monkeypatch.setenv("TTS_DEMO_MODE", "full")
    monkeypatch.setenv("TTS_CONFIRM_PAID_INFERENCE", "true")
    monkeypatch.setenv("TTS_RETRY_UNCERTAIN_ADMISSION", "true")
    ctx = execute()
    assert ctx["_TTS_CONFIG"]["mode"] == "quick"
    assert not ctx["_TTS_CONFIG"]["retry_uncertain"]
    assert not state["posts"]


def test_chart_runtime_error_does_not_block_export(run_all_client, monkeypatch, tmp_path):
    import sys
    import types

    execute, state = run_all_client
    pyplot = types.ModuleType("matplotlib.pyplot")

    def fail(*args, **kwargs):
        raise RuntimeError("optional plotting failure")

    pyplot.subplots = fail
    monkeypatch.setitem(sys.modules, "matplotlib.pyplot", pyplot)
    execute(CONFIRM_PAID_INFERENCE=True, EXPORT_RESULTS=True)
    assert len(state["posts"]) == 3
    assert len(state["audio"]) == 3
    assert len(list(tmp_path.glob("*.zip"))) == 1


@pytest.mark.parametrize("observed", ["queued", "running", "throttled", "wrong_identity", "wrong_model"])
def test_first_batch_observation_failure_preserves_get_only_recovery(
    run_all_client, monkeypatch, tmp_path, capsys, observed,
):
    """A first accepted job is recoverable even with zero terminal rows or WAVs."""
    import hashlib
    import zipfile

    execute, state = run_all_client
    original_get = requests.get

    def intercept(url, **kwargs):
        reply = original_get(url, **kwargs)
        if "/v1/audio/jobs/" not in url or url.endswith("/audio"):
            return reply
        if observed == "throttled":
            reply.status_code = 429
            reply.headers["Retry-After"] = "60"
            return reply
        body = reply.json()
        if observed == "wrong_identity":
            body["job_id"] = "f" * 32
        elif observed == "wrong_model":
            body["model"] = "not-the-requested-model"
        else:
            body["status"] = observed
        reply._content = json.dumps(body).encode()
        return reply

    monkeypatch.setattr(requests, "get", intercept)
    expected = ValueError if observed.startswith("wrong_") else RuntimeError
    with pytest.raises(expected):
        execute(DEMO_MODE="full", SELECTED_MODELS=["moss-tts-v1.5"],
                CONFIRM_PAID_INFERENCE=True, EXPORT_RESULTS=True,
                POLL_TIMEOUT_SECONDS=1, POLL_INTERVAL_SECONDS=1)
    assert len(state["posts"]) == 1
    assert not any(path.endswith("/audio") for path in state["gets"])
    archive, = tmp_path.glob("tts-showcase-*.zip")
    with zipfile.ZipFile(archive) as bundle:
        manifest = json.loads(bundle.read("manifest.json"))
        recovery = json.loads(bundle.read("recovery.private.json"))
        assert json.loads(bundle.read("results.json")) == []
        assert manifest == {"schema_version": 1, "partial": True, "record_count": 0,
                            "completed_count": 0, "wav_count": 0,
                            "mock_result_count": 0, "non_speech_count": 0,
                            "unknown_mock_flag_count": 0, "unknown_speech_flag_count": 0}
        assert not any(name.endswith(".wav") for name in bundle.namelist())
        checksums = dict(line.split("  ", 1)[::-1] for line in
                         bundle.read("SHA256SUMS.txt").decode().splitlines())
        assert checksums["recovery.private.json"] == hashlib.sha256(
            bundle.read("recovery.private.json")).hexdigest()
        assert b"local-demo-key-of-32-plus-characters" not in bundle.read("recovery.private.json")
    assert recovery["recovery_only"] is True
    jobs = recovery["SHOWCASE_RECOVERED_JOB_IDS"]
    assert list(jobs) == ["moss-tts-v1.5:1"]
    assert len(recovery["original_scope"]) == 64
    snapshot = recovery["observations"]["moss-tts-v1.5:1"]
    assert snapshot["server_status"] == (observed if observed in ("queued", "running") else None)
    assert snapshot["local_outcome"] == (
        "observation_interrupted" if observed.startswith("wrong_") else "polling_timeout")
    output = capsys.readouterr().out
    if observed in ("queued", "running"):
        assert "Polling progress" in output and observed in output
    if observed == "throttled":
        assert snapshot["poll_count"] == 1
        assert "Polling rate limited" in output

    # New kernel context, only first-cell settings; the original mock job is complete.
    monkeypatch.setattr(requests, "get", original_get)
    ctx = execute(DEMO_MODE="full", SELECTED_MODELS=["moss-tts-v1.5"],
                  CONFIRM_PAID_INFERENCE=False, SHOWCASE_RECOVERED_JOB_IDS=jobs)
    assert len(state["posts"]) == 1
    assert len(ctx["showcase_results"]) == 1
    assert ctx["showcase_results"][0]["status"] == "completed"
    assert ctx["showcase_results"][0]["job_id"] == jobs["moss-tts-v1.5:1"]


@pytest.fixture
def continuation_seed(run_all_client):
    """Seed exactly one completed mock job under the original full-run key."""
    execute, state = run_all_client
    ctx = execute(DEMO_MODE="full")
    run_id = "tts-offline-continuation-fixture"
    stage = "moss-tts-v1.5:1"
    key = "nb-" + hashlib.sha256(f"{run_id}:{stage}".encode()).hexdigest()[:48]
    reply = requests.post(
        ctx["TEXT_TO_SPEECH_GATEWAY_URL"] + "/v1/audio/jobs",
        headers={**ctx["AUTHENTICATED_REQUEST_HEADERS"], "Idempotency-Key": key},
        json={"model": "moss-tts-v1.5", "input": ctx["SHOWCASE_INPUT_TEXTS"][0],
              "model_config": ctx["_case_options"]("moss-tts-v1.5", 1)},
        timeout=30, allow_redirects=False,
    )
    reply.raise_for_status()
    settings = {
        "DEMO_MODE": "full", "CONFIRM_PAID_INFERENCE": True, "EXPORT_RESULTS": True,
        "SHOWCASE_RUN_ID": run_id, "SHOWCASE_RESTORED_SCOPE": ctx["_showcase_scope"](run_id),
        "SHOWCASE_RECOVERED_JOB_IDS": {stage: reply.json()["job_id"]},
        "SHOWCASE_CONFIRMED_UNSUBMITTED_STAGES": ["voxcpm2:1"],
    }
    return execute, state, settings


def test_continuation_exact_subset_and_idempotency(continuation_seed, tmp_path):
    import zipfile

    execute, state, settings = continuation_seed
    ctx = execute(**settings)
    assert len(state["posts"]) == 2
    assert state["posts"][1][2]["model"] == "voxcpm2"
    key = "nb-" + hashlib.sha256(
        f"{settings['SHOWCASE_RUN_ID']}:voxcpm2:1".encode()
    ).hexdigest()[:48]
    assert state["posts"][1][1] == key
    assert [row["model"] for row in ctx["showcase_results"]] == ["moss-tts-v1.5", "voxcpm2"]
    archive, = tmp_path.glob("tts-showcase-*.zip")
    with zipfile.ZipFile(archive) as bundle:
        manifest = json.loads(bundle.read("manifest.json"))
        assert manifest["partial"] is True and manifest["wav_count"] == 2
        recovery = json.loads(bundle.read("recovery.private.json"))
        assert set(recovery["SHOWCASE_RECOVERED_JOB_IDS"]) == {"moss-tts-v1.5:1", "voxcpm2:1"}
    execute(ctx, **settings)
    assert len(state["posts"]) == 2
    with pytest.raises(ValueError):
        execute(**settings)
    assert len(state["posts"]) == 2


@pytest.mark.parametrize("override", [
    {"CONFIRM_PAID_INFERENCE": False},
    {"EXPORT_RESULTS": False},
    {"RETRY_UNCERTAIN_ADMISSION": True},
    {"SHOWCASE_RUN_ID": "auto"},
    {"SHOWCASE_RESTORED_SCOPE": "0" * 64},
    {"SHOWCASE_RECOVERED_JOB_IDS": {}},
    {"SHOWCASE_CONFIRMED_UNSUBMITTED_STAGES": ["moss-tts-v1.5:1"]},
    {"SHOWCASE_CONFIRMED_UNSUBMITTED_STAGES": ["higgs-tts-3:8"]},
    {"SHOWCASE_CONFIRMED_UNSUBMITTED_STAGES": ["voxcpm2:1", "voxcpm2:1"]},
    {"SHOWCASE_RECOVERED_JOB_IDS": {"moss-tts-v1.5:1": "invalid"}},
    {"SHOWCASE_RECOVERED_JOB_IDS": {"moss-tts-v1.5:1": "a" * 32,
                                    "moss-tts-v1.5:2": "a" * 32}},
])
def test_continuation_rejects_invalid_authorization(continuation_seed, override):
    execute, state, settings = continuation_seed
    with pytest.raises(ValueError):
        execute(**{**settings, **override})
    assert len(state["posts"]) == 1


def test_continuation_known_wrong_model_stops_before_post(continuation_seed):
    execute, state, settings = continuation_seed
    job = next(iter(settings["SHOWCASE_RECOVERED_JOB_IDS"].values()))
    settings["SHOWCASE_RECOVERED_JOB_IDS"] = {"higgs-tts-3:1": job}
    with pytest.raises(ValueError):
        execute(**settings)
    assert len(state["posts"]) == 1


def test_continuation_lost_ack_blocks_fresh_kernel_and_other_stages(continuation_seed, tmp_path):
    execute, state, settings = continuation_seed
    state["lose_ack"] = True
    with pytest.raises(requests.Timeout):
        execute(**settings)
    assert len(state["posts"]) == 2
    assert len(list((tmp_path / ".tts-continuation-journal").iterdir())) == 1
    with pytest.raises(ValueError):
        execute(**settings)
    with pytest.raises(ValueError):
        execute(**{**settings, "SHOWCASE_CONFIRMED_UNSUBMITTED_STAGES": ["higgs-tts-3:1"]})
    assert len(state["posts"]) == 2


def test_continuation_failed_known_job_never_submits(continuation_seed, monkeypatch):
    execute, state, settings = continuation_seed
    original_get = requests.get

    def failed_job(url, **kwargs):
        reply = original_get(url, **kwargs)
        if "/v1/audio/jobs/" in url and not url.endswith("/audio"):
            body = reply.json()
            body["status"] = "failed"
            reply._content = json.dumps(body).encode()
        return reply

    monkeypatch.setattr(requests, "get", failed_job)
    with pytest.raises(RuntimeError):
        execute(**settings)
    assert len(state["posts"]) == 1


def test_continuation_cannot_omit_previously_accepted_job(continuation_seed):
    execute, state, settings = continuation_seed
    ctx = execute(**settings)
    with pytest.raises(ValueError):
        execute(ctx, **{**settings, "SHOWCASE_CONFIRMED_UNSUBMITTED_STAGES": ["higgs-tts-3:1"]})
    assert len(state["posts"]) == 2


@pytest.mark.parametrize("language", ["en", "vi"])
def test_run_all_mock_provenance_survives_presentation_and_export(
    run_all_client, tmp_path, capsys, language
):
    """Mock audio must not become unlabeled benchmark evidence after export."""
    import csv
    import zipfile

    execute, state = run_all_client
    ctx = execute(
        DEMO_MODE="quick", DISPLAY_LANGUAGE=language,
        CONFIRM_PAID_INFERENCE=True, EXPORT_RESULTS=True,
    )
    assert len(state["posts"]) == len(state["audio"]) == 3
    records = ctx["showcase_results"]
    assert len(records) == 3
    assert all(
        r["is_mock_result"] is True and r["audio_is_speech"] is False
        for r in records
    )
    captured = capsys.readouterr().out
    assert captured.count("CPU MOCK") == 3
    table = next(
        d for d in state["display"] if isinstance(d, str) and "| CPU MOCK" in d
    )
    assert table.count("CPU MOCK") == 3
    archive, = tmp_path.glob("tts-showcase-*.zip")
    with zipfile.ZipFile(archive) as z:
        assert z.testzip() is None
        rows = json.loads(z.read("results.json"))
        assert len(rows) == 3
        assert all(
            r["is_mock_result"] is True and r["audio_is_speech"] is False
            for r in rows
        )
        csv_rows = list(csv.DictReader(z.read("results.csv").decode().splitlines()))
        assert len(csv_rows) == 3
        assert all(
            r["is_mock_result"] == "True" and r["audio_is_speech"] == "False"
            for r in csv_rows
        )
        manifest = json.loads(z.read("manifest.json"))
        assert manifest["mock_result_count"] == manifest["non_speech_count"] == 3
        assert manifest["unknown_mock_flag_count"] == manifest["unknown_speech_flag_count"] == 0
        for row in rows:
            assert hashlib.sha256(z.read(row["wav_file"])).hexdigest() == row["wav_sha256"]


@pytest.mark.parametrize("language", ["en", "vi"])
def test_run_all_single_mock_provenance_is_visible(run_all_client, capsys, language):
    execute, state = run_all_client
    execute(DEMO_MODE="single", DISPLAY_LANGUAGE=language, CONFIRM_PAID_INFERENCE=True)
    assert len(state["posts"]) == len(state["audio"]) == 1
    assert "CPU MOCK" in capsys.readouterr().out


@pytest.mark.parametrize(("raw", "flags", "expected_en"), [
    ({}, (None, None), "Audio provenance not reported"),
    ({"is_mock_result": 1, "audio_is_speech": "true"},
     (None, None), "Audio provenance not reported"),
    ({"is_mock_result": False, "audio_is_speech": True},
     (False, True), "Speech (as reported by API)"),
    ({"is_mock_result": True, "audio_is_speech": False},
     (True, False), "CPU MOCK"),
    ({"audio_is_speech": False}, (None, False), "Audio is not speech"),
])
def test_audio_provenance_does_not_infer_missing_flags(raw, flags, expected_en):
    variables = {"DISPLAY_LANGUAGE": "en"}
    execute_checked_in_cell("", variables)
    assert variables["_result_provenance"](raw) == dict(
        zip(("is_mock_result", "audio_is_speech"), flags)
    )
    assert expected_en in variables["_provenance_label"](raw)
