"""Dashboard model admission never expands the deployment runtime set."""

import pytest

from test_modal_deployment_contract import load_mocked_modal_deployment


@pytest.fixture
def model_control(monkeypatch):
    monkeypatch.setenv("TEXT_TO_SPEECH_ENABLED_MODELS", "moss-tts-v1.5,voxcpm2")
    monkeypatch.setenv("_TTS_DEPLOYED_MODELS", "moss-tts-v1.5,voxcpm2")
    monkeypatch.setenv("TEXT_TO_SPEECH_MOSS_TTS_ENABLED", "1")
    monkeypatch.setenv("TEXT_TO_SPEECH_HIGGS_TTS_3_ENABLED", "0")
    monkeypatch.setenv("TEXT_TO_SPEECH_VOXCPM2_ENABLED", "1")
    monkeypatch.delenv("TEXT_TO_SPEECH_ENABLED_MODELS", raising=False)
    return load_mocked_modal_deployment(monkeypatch)


@pytest.mark.parametrize(("selection", "expected"), [
    ("moss-tts-v1.5", {"moss-tts-v1.5"}),
    ("voxcpm2,higgs-tts-3", {"voxcpm2"}),
    ("", set()),
    ("unknown", set()),
    ("voxcpm2,voxcpm2", set()),
])
def test_dashboard_selection_only_narrows_deployed_models(monkeypatch, model_control, selection, expected):
    monkeypatch.setenv("TEXT_TO_SPEECH_ENABLED_MODELS", selection)
    assert model_control.enabled_model_ids_from_runtime_image() == expected


def test_configured_secret_missing_value_fails_closed(monkeypatch, model_control):
    monkeypatch.delenv("TEXT_TO_SPEECH_ENABLED_MODELS", raising=False)
    assert model_control.enabled_model_ids_from_runtime_image() == set()


def test_without_control_secret_keeps_existing_admission(monkeypatch):
    monkeypatch.delenv("_TTS_DEPLOYED_MODELS", raising=False)
    monkeypatch.delenv("TEXT_TO_SPEECH_ENABLED_MODELS", raising=False)
    monkeypatch.setenv("TEXT_TO_SPEECH_MOSS_TTS_ENABLED", "1")
    monkeypatch.setenv("TEXT_TO_SPEECH_HIGGS_TTS_3_ENABLED", "0")
    monkeypatch.setenv("TEXT_TO_SPEECH_VOXCPM2_ENABLED", "0")
    module = load_mocked_modal_deployment(monkeypatch)
    assert module.enabled_model_ids_from_runtime_image() == {"moss-tts-v1.5"}


def test_control_secret_cpu_only_and_recovery_default_off(monkeypatch, model_control):
    monkeypatch.delenv("TEXT_TO_SPEECH_QUEUE_RECOVERY_SCHEDULE", raising=False)
    secret, = model_control.MODEL_CONTROL_SECRETS
    assert secret["required_keys"] == ["TEXT_TO_SPEECH_ENABLED_MODELS"]
    declarations = model_control.app.declarations
    cpu_control = [d for kind, d in declarations if secret in d.get("secrets", [])]
    assert len(cpu_control) == 3
    assert all(not d.get("gpu") for d in cpu_control)
    assert all(secret not in d.get("secrets", []) for kind, d in declarations if kind == "class")
    recovery = next(d for d in cpu_control if d.get("timeout") == 120)
    assert recovery["schedule"] is None


def test_queue_recovery_can_be_explicitly_enabled(monkeypatch):
    monkeypatch.setenv("TEXT_TO_SPEECH_QUEUE_RECOVERY_SCHEDULE", "minute")
    module = load_mocked_modal_deployment(monkeypatch)
    assert any(d.get("schedule") == {"minutes": 1} for kind, d in module.app.declarations)


def test_invalid_queue_recovery_schedule_rejected(monkeypatch):
    monkeypatch.setenv("TEXT_TO_SPEECH_QUEUE_RECOVERY_SCHEDULE", "always")
    with pytest.raises(ValueError, match="Queue recovery schedule"):
        load_mocked_modal_deployment(monkeypatch)
