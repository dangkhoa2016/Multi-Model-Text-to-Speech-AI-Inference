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


def cell_source(step):
    """Locate an executable notebook step by stable code identity, not cell index."""
    markers = {
        "connect": "TEXT_TO_SPEECH_GATEWAY_URL = (",
        "catalog": "model_catalog_response = requests.get(",
        "prepare": "SELECTED_MODEL_ID =",
        "submit": "SUBMIT_PAID_INFERENCE_JOB = False",
        "poll": "POLL_TIMEOUT_SECONDS =",
    }
    marker = markers[step]
    matches = [
        "".join(cell["source"])
        for cell in json.loads(NOTEBOOK.read_text())["cells"]
        if cell["cell_type"] == "code" and marker in "".join(cell["source"])
    ]
    assert len(matches) == 1, f"Missing or duplicate code cell: {step}"
    return matches[0]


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

    def post(self, url, *, headers, json, timeout):
        self.posts.append((url, headers, json, timeout))
        return FakeResponse(
            status_code=self.submission_status,
            data={"job_id": "existing-job-id", "reused": len(self.posts) > 1},
        )

    def get(self, url, *, headers, timeout):
        self.gets.append(url)
        if self.rate_limited:
            return FakeResponse(status_code=429, headers={"Retry-After": "7"})
        return FakeResponse(data={"status": self.status})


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
    monkeypatch.setenv("TEXT_TO_SPEECH_EXISTING_JOB_ID", "existing-job-id")
    fake = FakeRequests()
    variables = context(fake)
    execute_checked_in_cell(cell_source("prepare"), variables)
    assert variables["SUBMITTED_JOB_ID"] == "existing-job-id"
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
        variables["SUBMITTED_JOB_ID"] = "different-accepted-id"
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
    assert fake.gets[0] == "http://127.0.0.1:8765/v1/audio/jobs/existing-job-id"


def test_step_5_explicit_recovery_downloads_wav_without_post(monkeypatch):
    import sys
    import types
    monkeypatch.setenv("TEXT_TO_SPEECH_EXISTING_JOB_ID", "existing-job-id")
    monkeypatch.delenv("TEXT_TO_SPEECH_REQUEST_ID", raising=False)
    monkeypatch.delenv("TEXT_TO_SPEECH_REQUEST_SCOPE", raising=False)

    class CompletedFake(FakeRequests):
        def get(self, url, *, headers, timeout):
            self.gets.append(url)
            if url.endswith("/audio"):
                response = FakeResponse()
                response.content = b"RIFF-mocked-audio"
                return response
            return FakeResponse(data={
                "status": "completed",
                "audio_url": "/v1/audio/jobs/existing-job-id/audio",
                "audio": {"duration_seconds": 1},
            })

    displays = []
    display_module = types.ModuleType("IPython.display")
    display_module.Audio = lambda **kwargs: kwargs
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
        "https://operator-selected.example/v1/audio/jobs/existing-job-id",
        "https://operator-selected.example/v1/audio/jobs/existing-job-id/audio",
    ]
    assert displays == [{"data": b"RIFF-mocked-audio", "autoplay": False}]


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


def test_bounded_polling_allows_resume_without_post(capsys):
    fake = FakeRequests(status="running")
    clock = FakeClock()
    variables = context(fake)
    variables.update({"SUBMITTED_JOB_ID": "existing-job-id", "RESUME_EXISTING_JOB_ID": "existing-job-id", "time": clock})
    execute_checked_in_cell(cell_source("poll"), variables)
    assert fake.gets
    assert not fake.posts
    assert "Restore with:" in capsys.readouterr().out


def test_polling_honors_retry_after_without_post(capsys):
    fake = FakeRequests(rate_limited=True)
    clock = FakeClock()
    variables = context(fake)
    variables.update({"SUBMITTED_JOB_ID": "existing-job-id", "RESUME_EXISTING_JOB_ID": "existing-job-id", "time": clock})
    execute_checked_in_cell(cell_source("poll"), variables)
    assert len(fake.gets) > 1
    assert 7 in clock.sleeps
    assert not fake.posts
    assert "Restore with:" in capsys.readouterr().out


def test_resume_after_kernel_reset_uses_existing_id_and_get_only(monkeypatch, capsys):
    monkeypatch.setenv("TEXT_TO_SPEECH_EXISTING_JOB_ID", "existing-job-id")
    fake = FakeRequests(status="running")
    variables = context(fake)
    variables["time"] = FakeClock()
    execute_checked_in_cell(cell_source("prepare"), variables)
    execute_checked_in_cell(cell_source("submit"), variables)
    execute_checked_in_cell(cell_source("poll"), variables)
    assert variables["SUBMITTED_JOB_ID"] == "existing-job-id"
    assert fake.gets and not fake.posts
    assert 'os.environ["TEXT_TO_SPEECH_EXISTING_JOB_ID"]' in capsys.readouterr().out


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
    with pytest.raises(ValueError, match="Clear TEXT_TO_SPEECH_REQUEST_ID"):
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
        execute_checked_in_cell(cell_source("prepare"), variables)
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
        def get(self, url, *, headers, timeout):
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
        assert "giữa các trường" in guide
