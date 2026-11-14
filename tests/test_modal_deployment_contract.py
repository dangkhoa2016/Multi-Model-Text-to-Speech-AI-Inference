"""Import and inspect Modal declarations without installing Modal or starting workers."""

import importlib.util
import json
import os
import sys
import types
from pathlib import Path

import pytest

from tts_inference.contracts import SpeechRequest, prepare_request
from tts_inference.mock import mock_wav


def load_mocked_modal_deployment(monkeypatch, registry_calls=None, *, use_catalog_default=False,
                                 module_name="modal_app"):
    # Existing tests exercise the explicitly empty selection, while new tests
    # independently exercise absent-variable all-model defaults.
    if not use_catalog_default and os.getenv("TEXT_TO_SPEECH_ENABLED_MODELS") is None:
        monkeypatch.setenv("TEXT_TO_SPEECH_ENABLED_MODELS", "")

    class Fluent:
        def __init__(self, name=""):
            self.name = name
            self.secrets = []
            self.mounts = []
            self.local_sources = []
            self.environment = {}
            self.installed_packages = []
            self.pip_install_calls = []

        def clone(self):
            image = Fluent(self.name)
            image.secrets = self.secrets.copy()
            image.mounts = self.mounts.copy()
            image.local_sources = self.local_sources.copy()
            image.environment = self.environment.copy()
            image.installed_packages = self.installed_packages.copy()
            image.pip_install_calls = self.pip_install_calls.copy()
            return image

        def pip_install(self, *args, **kwargs):
            image = self.clone()
            image.installed_packages.extend(args)
            image.pip_install_calls.append((args, kwargs))
            return image

        def apt_install(self, *args, **kwargs):
            return self.clone()

        def uv_pip_install(self, *args, **kwargs):
            image = self.clone()
            image.installed_packages.append(
                ("uv", tuple(kwargs.get("requirements", ())),
                 kwargs.get("uv_version"), kwargs.get("extra_options"),
                 kwargs.get("pre", False))
            )
            return image

        def add_local_file(self, local_path, remote_path, **kwargs):
            image = self.clone()
            image.mounts.append((local_path, remote_path))
            return image

        def run_commands(self, *commands):
            image = self.clone()
            return image

        def add_local_python_source(self, *sources):
            image = self.clone()
            image.local_sources.extend(sources)
            return image

        def env(self, variables):
            if self.mounts or self.local_sources:
                raise AssertionError(
                    "Modal image build steps must precede add_local_* source mounts"
                )
            image = self.clone()
            image.environment.update(variables)
            return image

    class FakeImage:
        @staticmethod
        def debian_slim(**kwargs):
            return Fluent("debian")

        @staticmethod
        def from_registry(image):
            if registry_calls is not None:
                registry_calls.append(image)
            return Fluent(image)

    class FakeSecret:
        @staticmethod
        def from_name(name, **kwargs):
            return {"name": name, "required_keys": kwargs.get("required_keys", [])}

    class FakeVolume:
        @staticmethod
        def from_name(name, **kwargs):
            return {"name": name}

    class FakeApp:
        def __init__(self, name):
            self.name = name
            self.declarations = []

        def function(self, **kwargs):
            self.declarations.append(("function", kwargs))
            return lambda function: function

        def cls(self, **kwargs):
            self.declarations.append(("class", kwargs))
            return lambda cls: cls

        def include(self, other):
            self.declarations.extend(other.declarations)
            return self

    modal_stub = types.ModuleType("modal")
    modal_stub.App = FakeApp
    modal_stub.Image = FakeImage
    modal_stub.Secret = FakeSecret
    modal_stub.Volume = FakeVolume
    modal_stub.Period = lambda **kwargs: kwargs
    modal_stub.asgi_app = lambda: lambda function: function
    modal_stub.enter = lambda: lambda function: function
    modal_stub.exit = lambda: lambda function: function
    modal_stub.method = lambda: lambda function: function

    monkeypatch.setitem(sys.modules, "modal", modal_stub)
    root = Path(__file__).resolve().parents[1]
    if module_name == "modal_app":
        checkpoint_spec = importlib.util.spec_from_file_location(
            "modal_checkpoint_app", root / "modal_checkpoint_app.py",
        )
        checkpoint_module = importlib.util.module_from_spec(checkpoint_spec)
        monkeypatch.setitem(sys.modules, "modal_checkpoint_app", checkpoint_module)
        checkpoint_spec.loader.exec_module(checkpoint_module)
    module_path = root / f"{module_name}.py"
    specification = importlib.util.spec_from_file_location("mocked_modal_deployment", module_path)
    module = importlib.util.module_from_spec(specification)
    specification.loader.exec_module(module)
    return module


def test_modal_image_source_mounts_are_last_without_manual_license_flag(monkeypatch):
    """The Modal mock detects image build steps after source mounts."""
    module = load_mocked_modal_deployment(monkeypatch)
    images = (
        module.gateway_and_dispatcher_image,
        module.model_download_image,
        module.higgs_tts_3_model_download_image,
        module.voxcpm2_worker_image,
        module.sglang_omni_worker_image,
        module.higgs_tts_3_worker_image,
    )
    assert all("tts_inference" in image.local_sources for image in images)
    assert all(
        "HIGGS_TTS_3_LICENSE_CONFIRMED" not in image.environment
        for image in images
    )
    assert module.higgs_tts_3_worker_image.mounts == module.sglang_omni_worker_image.mounts


def test_higgs_oci_source_is_pinned_without_runtime_clone_or_dependency_downgrades(
    monkeypatch,
):
    """Higgs source is immutable and the OCI image owns CUDA dependencies."""
    monkeypatch.setenv("TEXT_TO_SPEECH_ENABLED_MODELS", "higgs-tts-3")
    monkeypatch.setenv(
        "TEXT_TO_SPEECH_SGLANG_OMNI_IMAGE_REF",
        "hongccc/sglang-omni@sha256:" + "a" * 64,
    )
    module = load_mocked_modal_deployment(monkeypatch)
    assert len(module.SGLANG_OMNI_SOURCE_SHA) == 40
    assert all(char in "0123456789abcdef" for char in module.SGLANG_OMNI_SOURCE_SHA)
    assert module.sglang_base_image.environment["SGLANG_OMNI_AUTO_CLONE"] == "0"
    assert module.higgs_tts_3_worker_image.environment["SGLANG_OMNI_AUTO_CLONE"] == "0"
    assert module.sglang_base_image.pip_install_calls == [
        ((
            "sglang-omni @ git+https://github.com/sgl-project/sglang-omni.git@"
            + module.SGLANG_OMNI_SOURCE_SHA,
        ), {"extra_options": "--no-deps"})
    ]
    assert "SGLANG_OMNI_AUTO_CLONE" not in module.voxcpm2_worker_image.environment


def test_unselected_higgs_does_not_build_external_runtime(monkeypatch):
    monkeypatch.setenv("TEXT_TO_SPEECH_ENABLED_MODELS", "voxcpm2")
    module = load_mocked_modal_deployment(monkeypatch)
    assert not module.sglang_base_image.pip_install_calls
    assert "SGLANG_OMNI_AUTO_CLONE" not in module.sglang_base_image.environment


def test_all_modal_runtime_images_ship_verified_dependency_lockfiles(monkeypatch):
    """Deployment images import modal_app.py and both lockfiles."""
    from tts_inference.runtime_locks import MOSS_LOCK, VOXCPM2_LOCK

    module = load_mocked_modal_deployment(monkeypatch)
    required_mounts = {
        (MOSS_LOCK, "/root/" + MOSS_LOCK),
        (VOXCPM2_LOCK, "/root/" + VOXCPM2_LOCK),
    }
    images = (
        module.gateway_and_dispatcher_image,
        module.voxcpm2_worker_image,
        module.sglang_omni_worker_image,
        module.higgs_tts_3_worker_image,
    )
    for image in images:
        assert required_mounts.issubset(set(image.mounts))
        assert "modal_checkpoint_app" in image.local_sources
    for image in (module.model_download_image, module.higgs_tts_3_model_download_image):
        assert not required_mounts.intersection(image.mounts)


def test_modal_declarations_resolve_without_running_gpu(monkeypatch):
    module = load_mocked_modal_deployment(monkeypatch)
    assert module.app.name == "text-to-speech-ai-inference"
    assert "tts_inference" in module.model_download_image.local_sources
    assert module.HUGGING_FACE_AUTHENTICATION_SECRET["required_keys"] == []
    assert "hf_xet>=1.7,<2" in module.model_download_image.installed_packages
    assert module.moss_tts_model_weights_volume["name"].startswith("text-to-speech-moss")
    assert module.higgs_tts_3_model_weights_volume["name"].startswith("text-to-speech-higgs")
    assert module.voxcpm2_model_weights_volume["name"].startswith("text-to-speech-voxcpm2")
    assert callable(module.download_moss_tts_model)
    assert callable(module.download_moss_audio_tokenizer)
    assert module.moss_audio_tokenizer_volume["name"] == "text-to-speech-moss-audio-tokenizer-weights"
    assert module.MOSS_AUDIO_TOKENIZER_REVISION == "3cd226ba2947efa357ef453bcad111b6eafba782"
    assert callable(module.download_higgs_tts_3_model)
    assert callable(module.download_voxcpm2_model)
    assert callable(module.check_hugging_face_model_access)
    assert callable(module.dispatch_text_to_speech_job)
    assert callable(module.resume_queued_text_to_speech_jobs)
    assert callable(module.text_to_speech_api)

    gpu_classes = [value for label, value in module.app.declarations if label == "class"]
    assert len(gpu_classes) == 3
    assert all(declaration["min_containers"] == 0 for declaration in gpu_classes)
    assert all(not declaration.get("secrets") for declaration in gpu_classes)
    preflight_configuration = next(
        declaration
        for label, declaration in sys.modules["modal_checkpoint_app"].app.declarations
        if label == "function" and module.HUGGING_FACE_AUTHENTICATION_SECRET in declaration.get("secrets", [])
    )
    assert "gpu" not in preflight_configuration


@pytest.mark.parametrize(
    ("sglang", "voxcpm", "higgs_license", "expected_models"),
    [
        (False, False, False, set()),
        (True, False, False, {"moss-tts-v1.5"}),
        (False, True, False, {"voxcpm2"}),
        (True, True, False, {"moss-tts-v1.5", "voxcpm2"}),
        (True, True, True, {"moss-tts-v1.5", "higgs-tts-3", "voxcpm2"}),
        (False, True, True, {"voxcpm2"}),
    ],
)
def test_cpu_admission_requires_audited_runtime_before_gpu(
    monkeypatch, sglang, voxcpm, higgs_license, expected_models,
):
    """Absent runtime artifacts disable model admission before any paid GPU work."""
    monkeypatch.setenv(
        "TEXT_TO_SPEECH_SGLANG_OMNI_IMAGE_REF",
        "lmsysorg/sglang-omni@sha256:" + "a" * 64 if sglang else "",
    )
    monkeypatch.setenv("TEXT_TO_SPEECH_ENABLED_MODELS", ",".join(sorted(expected_models)))
    for name in (
        "TEXT_TO_SPEECH_MOSS_TTS_ENABLED",
        "TEXT_TO_SPEECH_HIGGS_TTS_3_ENABLED",
        "TEXT_TO_SPEECH_VOXCPM2_ENABLED",
    ):
        monkeypatch.delenv(name, raising=False)

    module = load_mocked_modal_deployment(monkeypatch)
    flags = module.runtime_model_enablement_environment
    assert module.gateway_and_dispatcher_image.environment == {
        **module.deployment_graph_environment,
        **flags, **module.gateway_runtime_policy_environment,
    }
    assert module.sglang_omni_worker_image.environment["TEXT_TO_SPEECH_ENABLED_MODELS"] == (
        module.model_selection_environment["TEXT_TO_SPEECH_ENABLED_MODELS"]
    )
    assert module.voxcpm2_worker_image.environment["TEXT_TO_SPEECH_ENABLED_MODELS"] == (
        module.model_selection_environment["TEXT_TO_SPEECH_ENABLED_MODELS"]
    )
    for name, enabled in flags.items():
        monkeypatch.setenv(name, enabled)
    assert module.enabled_model_ids_from_runtime_image() == expected_models


@pytest.mark.parametrize("model_id", ["moss-tts-v1.5", "higgs-tts-3"])
def test_sglang_reference_audio_is_read_then_removed_without_gpu(monkeypatch, tmp_path, model_id):
    """Mock the HTTP speech server and check private reference-file lifetime."""
    module = load_mocked_modal_deployment(monkeypatch)
    import httpx

    sample = mock_wav()
    sent_paths = []
    reference_root = tmp_path / "tts_refs"
    # The worker uses this fixed private path, redirected only in the test.
    original_path = module.Path

    def remap_path(value):
        if value == "/tmp/tts_refs":
            return reference_root
        return original_path(value)

    monkeypatch.setattr(module, "Path", remap_path)

    class FakeResponse:
        content = sample

        def raise_for_status(self):
            pass

    class FakeClient:
        def __init__(self, **_kwargs):
            pass

        def __enter__(self):
            return self

        def __exit__(self, *_args):
            pass

        def post(self, url, json):
            assert url == "http://127.0.0.1:8000/v1/audio/speech"
            reference = json["references"][0]["audio_path"]
            sent_paths.append(reference)
            assert Path(reference).read_bytes() == sample
            assert json["references"][0]["text"] == "Authorized recording"
            assert json["model"] == "/weights"
            return FakeResponse()

    monkeypatch.setattr(httpx, "Client", FakeClient)
    from tts_inference.adapters import higgs_tts_3_payload, moss_tts_payload

    request = SpeechRequest.model_validate({
        "model": model_id, "input": "Read this sentence",
        "reference_audio_base64": __import__("base64").b64encode(sample).decode(),
        "reference_text": "Authorized recording", "reference_consent": True,
    })
    job = prepare_request(request)
    worker = module._SGLangSpeechServer()
    worker.served_model_id = "/weights"
    adapter = moss_tts_payload if model_id == "moss-tts-v1.5" else higgs_tts_3_payload
    result = worker.synthesize_speech(job, adapter)
    assert result["audio"] == sample
    assert result["metadata"]["sample_rate"] > 0
    assert len(sent_paths) == 1
    assert not Path(sent_paths[0]).exists()
    assert list(reference_root.iterdir()) == []


def test_moss_pipeline_configuration_is_bundled_and_required(monkeypatch, tmp_path):
    module = load_mocked_modal_deployment(monkeypatch)
    assert ("configs/moss_tts.yaml", "/opt/text-to-speech/configs/moss_tts.yaml") in module.sglang_omni_worker_image.mounts
    assert "config_cls: MossTTSSingleProcessPipelineConfig" in (Path(__file__).parents[1] / "configs/moss_tts.yaml").read_text()
    configuration = (Path(__file__).parents[1] / "configs/moss_tts.yaml").read_text()
    assert configuration.count("codec_model_path: /codec") == 2
    gpu_classes = [
        entry for kind, entry in module.app.declarations
        if kind == "class" and entry["image"] is module.sglang_omni_worker_image
    ]
    assert len(gpu_classes) == 1
    assert gpu_classes[0]["volumes"]["/codec"] is module.moss_audio_tokenizer_volume
    assert module.sglang_omni_worker_image.environment["HF_HUB_OFFLINE"] == "1"
    worker = module._SGLangSpeechServer()
    with pytest.raises(RuntimeError, match="configuration file is missing"):
        worker.start(model_configuration_path=str(tmp_path / "not-there.yaml"))


def test_higgs_worker_requires_selection_and_verified_checkpoint(monkeypatch):
    monkeypatch.setenv("TEXT_TO_SPEECH_ENABLED_MODELS", "voxcpm2")
    module = load_mocked_modal_deployment(monkeypatch)
    with pytest.raises(RuntimeError, match="not selected"):
        module.HiggsTts3Worker().setup()

    monkeypatch.setenv("TEXT_TO_SPEECH_ENABLED_MODELS", "higgs-tts-3")
    monkeypatch.setenv("TEXT_TO_SPEECH_SGLANG_OMNI_IMAGE_REF",
                       "lmsysorg/sglang-omni@sha256:" + "a" * 64)
    module = load_mocked_modal_deployment(monkeypatch)
    from tts_inference import checkpoint_integrity
    checked = []
    monkeypatch.setattr(
        checkpoint_integrity, "verify_checkpoint_integrity",
        lambda *args, **kwargs: checked.append((args, kwargs)),
    )
    worker = module.HiggsTts3Worker()
    started = []
    monkeypatch.setattr(worker, "start", lambda **kwargs: started.append(kwargs))
    worker.setup()
    assert checked[0][1]["repository_id"] == "bosonai/higgs-tts-3-4b"
    assert started == [{"startup_args": ""}]


def test_higgs_operator_startup_args_are_isolated_from_other_images(monkeypatch):
    key = "TEXT_TO_SPEECH_SGLANG_OMNI_STARTUP_ARGS"
    monkeypatch.setenv("TEXT_TO_SPEECH_ENABLED_MODELS", "higgs-tts-3,moss-tts-v1.5")
    monkeypatch.setenv("TEXT_TO_SPEECH_SGLANG_OMNI_IMAGE_REF", "repo/model@sha256:" + "a" * 64)
    monkeypatch.delenv(key, raising=False)
    defaults = load_mocked_modal_deployment(monkeypatch)
    assert key not in defaults.higgs_tts_3_worker_image.environment
    arguments = '--tts_engine.engine.disable_cuda_graph true --option "two words"'
    monkeypatch.setenv(key, arguments)
    selected = load_mocked_modal_deployment(monkeypatch)
    assert selected.higgs_tts_3_worker_image.environment[key] == arguments
    for image in (
        selected.sglang_omni_worker_image, selected.voxcpm2_worker_image,
        selected.gateway_and_dispatcher_image,
    ):
        assert key not in image.environment

    from tts_inference import checkpoint_integrity
    monkeypatch.setattr(
        checkpoint_integrity, "verify_checkpoint_integrity", lambda *args, **kwargs: None,
    )
    received = []
    worker = selected.HiggsTts3Worker()
    monkeypatch.setattr(worker, "start", lambda **kwargs: received.append(kwargs))
    worker.setup()
    assert received == [{"startup_args": arguments}]


def test_sglang_startup_uses_config_and_releases_failed_process(monkeypatch, tmp_path):
    module = load_mocked_modal_deployment(monkeypatch)
    import httpx

    commands = []
    processes = []

    class FakeProcess:
        def __init__(self, command, **_kwargs):
            commands.append(command)
            processes.append(self)
            self.terminated = False

        def poll(self):
            return None

        def terminate(self):
            self.terminated = True

        def wait(self, timeout):
            return 0

    monkeypatch.setattr(module.subprocess, "Popen", FakeProcess)
    monkeypatch.setattr(module.time, "sleep", lambda _delay: None)
    original_path = module.Path
    reference_root = tmp_path / "reference"
    monkeypatch.setattr(module, "Path", lambda value: reference_root if value == "/tmp/tts_refs" else original_path(value))
    configuration = tmp_path / "moss.yaml"
    configuration.write_text("config_cls: MossTTSPipelineConfig\nmodel_path: /weights\n")

    class SuccessResponse:
        status_code = 200

        def raise_for_status(self):
            pass

        def json(self):
            return {"data": [{"id": "served-model"}]}

    monkeypatch.setattr(httpx, "get", lambda *_args, **_kwargs: SuccessResponse())
    worker = module._SGLangSpeechServer()
    worker.start(model_configuration_path=str(configuration))
    assert commands[0][-2:] == ["--config", str(configuration)]
    assert worker.served_model_id == "served-model"
    worker.stop()
    assert processes[0].terminated
    assert worker.log.closed

    selected = module._SGLangSpeechServer()
    selected.start(startup_args='--tts_engine.engine.disable_cuda_graph true --option "two words"')
    assert commands[1][-4:] == [
        "--tts_engine.engine.disable_cuda_graph", "true", "--option", "two words",
    ]
    selected.stop()
    assert processes[1].terminated
    assert selected.log.closed
    with pytest.raises(ValueError, match="No closing quotation"):
        module._SGLangSpeechServer().start(startup_args='"unterminated')
    assert len(processes) == 2

    def server_unavailable(*_args, **_kwargs):
        raise RuntimeError("unexpected initialization failure")

    monkeypatch.setattr(httpx, "get", server_unavailable)
    second = module._SGLangSpeechServer()
    with pytest.raises(RuntimeError, match="unexpected initialization failure"):
        second.start(model_configuration_path=str(configuration))
    assert processes[2].terminated
    assert second.log.closed


def test_worker_inference_timer_includes_payload_preparation(monkeypatch):
    """The legacy metric measures worker processing, not only the HTTP RPC."""
    module = load_mocked_modal_deployment(monkeypatch)
    import httpx

    clock = [0.0]
    monkeypatch.setattr(
        module, "time", types.SimpleNamespace(monotonic=lambda: clock[0])
    )

    class FakeResponse:
        content = mock_wav()

        def raise_for_status(self):
            pass

    class FakeClient:
        def __init__(self, **_kwargs):
            pass

        def __enter__(self):
            return self

        def __exit__(self, *_args):
            pass

        def post(self, _url, *, json):
            assert json["model"] == "cpu-simulated-model"
            return FakeResponse()

    monkeypatch.setattr(httpx, "Client", FakeClient)
    worker = module._SGLangSpeechServer()
    worker.served_model_id = "cpu-simulated-model"

    def slow_adapter(_job, _reference):
        clock[0] += 2.0
        return {"input": "synthetic CPU test"}

    result = worker.synthesize_speech(
        {"reference_audio": None}, slow_adapter
    )
    assert result["inference_ms"] == 2000.0
    assert result["audio"] == FakeResponse.content


@pytest.mark.parametrize("allowed", [False, True])
def test_cloning_operator_policy_is_captured_in_cpu_image(monkeypatch, allowed):
    monkeypatch.setenv(
        "TEXT_TO_SPEECH_ENABLE_REFERENCE_VOICE_CLONING", "1" if allowed else "0"
    )
    module = load_mocked_modal_deployment(monkeypatch)
    expected = "1" if allowed else "0"
    assert module.gateway_runtime_policy_environment == {
        "TEXT_TO_SPEECH_ENABLE_REFERENCE_VOICE_CLONING": expected,
        "TEXT_TO_SPEECH_REFERENCE_VOICE_CLONING_CLIENT_IDS_JSON": "[]",
    }
    assert module.gateway_and_dispatcher_image.environment[
        "TEXT_TO_SPEECH_ENABLE_REFERENCE_VOICE_CLONING"
    ] == expected
    # Cloning policy does not implicitly enable unconfigured GPU models.
    assert not module.enabled_model_ids_from_runtime_image()


def test_hugging_face_token_secret_stays_on_cpu_only(monkeypatch):
    module = load_mocked_modal_deployment(monkeypatch)
    secret = module.HUGGING_FACE_AUTHENTICATION_SECRET
    checkpoint_app = sys.modules["modal_checkpoint_app"].app
    cpu_functions = [
        declaration for kind, declaration in checkpoint_app.declarations
        if kind == "function" and secret in declaration.get("secrets", [])
    ]
    assert len(cpu_functions) == 4  # access preflight and three CPU-only downloads
    assert all(not declaration.get("gpu") for declaration in cpu_functions)
    gpu_classes = [
        declaration for kind, declaration in module.app.declarations if kind == "class"
    ]
    assert len(gpu_classes) == 3
    assert all(not declaration.get("secrets") for declaration in gpu_classes)
    gateway_functions = [
        declaration for kind, declaration in module.app.declarations
        if kind == "function"
        and declaration.get("image") is module.gateway_and_dispatcher_image
    ]
    assert gateway_functions
    assert all(secret not in item.get("secrets", []) for item in gateway_functions)


def test_moss_gpu_setup_rejects_unverified_codec_without_starting_server(monkeypatch):
    monkeypatch.setenv("TEXT_TO_SPEECH_ENABLED_MODELS", "moss-tts-v1.5")
    module = load_mocked_modal_deployment(monkeypatch)
    import tts_inference.checkpoint_integrity as integrity

    checked = []
    started = []
    def verify(root, *, repository_id, expected_revision_sha=None):
        checked.append((root, repository_id, expected_revision_sha))
        if root == "/codec":
            raise integrity.CheckpointIntegrityError("Codec checkpoint unavailable")
        return {"files": []}

    monkeypatch.setattr(integrity, "verify_checkpoint_integrity", verify)
    worker = module.MossTtsWorker()
    monkeypatch.setattr(worker, "start", lambda **kwargs: started.append(kwargs))
    with pytest.raises(integrity.CheckpointIntegrityError, match="Codec checkpoint"):
        worker.setup()

    assert [entry[0] for entry in checked] == ["/weights", "/codec"]
    assert checked[-1][1] == "OpenMOSS-Team/MOSS-Audio-Tokenizer"
    assert checked[-1][2] == module.MOSS_AUDIO_TOKENIZER_REVISION
    assert started == []


def test_codec_download_is_explicit_cpu_only_and_moss_patch_does_not_reach_higgs(monkeypatch):
    monkeypatch.setenv("TEXT_TO_SPEECH_ENABLED_MODELS", "moss-tts-v1.5")
    module = load_mocked_modal_deployment(monkeypatch)
    cpu_codec_jobs = [
        declaration for kind, declaration in sys.modules["modal_checkpoint_app"].app.declarations
        if kind == "function"
        and declaration.get("volumes") == {"/weights": module.moss_audio_tokenizer_volume}
    ]
    assert len(cpu_codec_jobs) == 1
    assert not cpu_codec_jobs[0].get("gpu")
    assert not cpu_codec_jobs[0].get("secrets")
    moss_mounts = module.sglang_omni_worker_image.mounts
    assert ("scripts/sglang_moss_sampling_compat.py",
            "/opt/text-to-speech/sglang_moss_sampling_compat.py") in moss_mounts
    assert ("scripts/sglang_moss_languages_compat.py",
            "/opt/text-to-speech/sglang_moss_languages_compat.py") in moss_mounts
    assert ("scripts/sglang_moss_sampling_compat.py",
            "/opt/text-to-speech/sglang_moss_sampling_compat.py") not in (
                module.higgs_tts_3_worker_image.mounts
            )



def test_moss_selection_requires_real_codec_manifest_not_manual_flag(monkeypatch):
    monkeypatch.setenv("TEXT_TO_SPEECH_ENABLED_MODELS", "moss-tts-v1.5")
    monkeypatch.delenv("TEXT_TO_SPEECH_MOSS_CODEC_READY", raising=False)
    module = load_mocked_modal_deployment(monkeypatch)
    assert module.runtime_model_enablement_environment["TEXT_TO_SPEECH_MOSS_TTS_ENABLED"] == "1"
    assert "TEXT_TO_SPEECH_MOSS_CODEC_READY" not in module.sglang_omni_worker_image.environment


@pytest.mark.parametrize("invalid", ["moss-tts-v1.5,,voxcpm2", "voxcpm2,voxcpm2", "unknown", "voxcpm2,unknown"])
def test_invalid_model_selection_fails_fast(monkeypatch, invalid):
    monkeypatch.setenv("TEXT_TO_SPEECH_ENABLED_MODELS", invalid)
    with pytest.raises(ValueError, match="model"):
        load_mocked_modal_deployment(monkeypatch)


@pytest.mark.parametrize(
    ("digest", "error"),
    [
        ("", "digest"),
        ("lmsysorg/sglang-omni:latest", "immutable"),
    ],
)
def test_higgs_requires_an_immutable_oci_not_a_manual_license_flag(
    monkeypatch, digest, error
):
    monkeypatch.setenv("TEXT_TO_SPEECH_ENABLED_MODELS", "higgs-tts-3")
    monkeypatch.delenv("HIGGS_TTS_3_LICENSE_CONFIRMED", raising=False)
    monkeypatch.setenv("TEXT_TO_SPEECH_SGLANG_OMNI_IMAGE_REF", digest)
    registry_calls = []
    with pytest.raises(ValueError, match=error):
        load_mocked_modal_deployment(monkeypatch, registry_calls=registry_calls)
    assert registry_calls == []


def test_default_selects_every_catalog_model_without_operator_override(monkeypatch):
    from tts_inference.contracts import ModelID

    monkeypatch.delenv("TEXT_TO_SPEECH_ENABLED_MODELS", raising=False)
    monkeypatch.setenv("TEXT_TO_SPEECH_SGLANG_OMNI_IMAGE_REF",
                       "lmsysorg/sglang-omni@sha256:" + "a" * 64)
    module = load_mocked_modal_deployment(monkeypatch, use_catalog_default=True)
    assert module.SUPPORTED_DEPLOYMENT_MODELS == {model.value for model in ModelID}
    assert module.operator_enabled_models == module.SUPPORTED_DEPLOYMENT_MODELS
    for name, flag in module.runtime_model_enablement_environment.items():
        monkeypatch.setenv(name, flag)
    assert module.enabled_model_ids_from_runtime_image() == set(module.SUPPORTED_DEPLOYMENT_MODELS)


def test_default_all_models_require_audited_oci_but_not_manual_license_flag(monkeypatch):
    monkeypatch.delenv("TEXT_TO_SPEECH_ENABLED_MODELS", raising=False)
    monkeypatch.delenv("HIGGS_TTS_3_LICENSE_CONFIRMED", raising=False)
    monkeypatch.delenv("TEXT_TO_SPEECH_SGLANG_OMNI_IMAGE_REF", raising=False)
    with pytest.raises(ValueError, match="digest"):
        load_mocked_modal_deployment(monkeypatch, use_catalog_default=True)
    monkeypatch.setenv(
        "TEXT_TO_SPEECH_SGLANG_OMNI_IMAGE_REF",
        "lmsysorg/sglang-omni@sha256:" + "a" * 64,
    )
    module = load_mocked_modal_deployment(monkeypatch, use_catalog_default=True)
    assert "higgs-tts-3" in module.operator_enabled_models
    assert "HIGGS_TTS_3_LICENSE_CONFIRMED" not in module.deployment_graph_environment


def test_explicit_empty_disables_all_models(monkeypatch):
    monkeypatch.setenv("TEXT_TO_SPEECH_ENABLED_MODELS", "")
    module = load_mocked_modal_deployment(monkeypatch)
    assert module.operator_enabled_models == frozenset()


def test_checkpoint_app_imports_without_deployment_configuration(monkeypatch):
    for variable in (
        "TEXT_TO_SPEECH_ENABLED_MODELS",
        "TEXT_TO_SPEECH_SGLANG_OMNI_IMAGE_REF",
    ):
        monkeypatch.delenv(variable, raising=False)
    registry_calls = []
    module = load_mocked_modal_deployment(
        monkeypatch, registry_calls, use_catalog_default=True, module_name="modal_checkpoint_app",
    )
    assert registry_calls == []
    assert len(module.app.declarations) == 5
    assert all(kind == "function" and not spec.get("gpu") for kind, spec in module.app.declarations)
    downloaded = []
    monkeypatch.setattr(
        module, "download_model_checkpoint",
        lambda repo, volume: downloaded.append((repo, volume)),
    )
    module.download_higgs_tts_3_model()
    assert downloaded == [
        ("bosonai/higgs-tts-3-4b", module.higgs_tts_3_model_weights_volume)
    ]


def test_model_images_can_reimport_with_only_their_embedded_configuration(monkeypatch):
    variables = (
        "TEXT_TO_SPEECH_ENABLED_MODELS",
        "TEXT_TO_SPEECH_SGLANG_OMNI_IMAGE_REF",
    )
    monkeypatch.delenv(variables[0], raising=False)
    monkeypatch.setenv(variables[1], "lmsysorg/sglang-omni@sha256:" + "a" * 64)
    module = load_mocked_modal_deployment(monkeypatch, use_catalog_default=True)
    for name, expected in [
        ("gateway_and_dispatcher_image", module.SUPPORTED_DEPLOYMENT_MODELS),
        ("sglang_omni_worker_image", module.SUPPORTED_DEPLOYMENT_MODELS),
        ("voxcpm2_worker_image", module.SUPPORTED_DEPLOYMENT_MODELS),
        ("higgs_tts_3_worker_image", module.SUPPORTED_DEPLOYMENT_MODELS),
    ]:
        with monkeypatch.context() as runtime:
            for key in variables:
                runtime.delenv(key, raising=False)
            for key, value in getattr(module, name).environment.items():
                runtime.setenv(key, value)
            imported = load_mocked_modal_deployment(runtime, use_catalog_default=True)
            assert imported.operator_enabled_models == expected, name



def test_gateway_app_excludes_checkpoint_functions_and_exports_app(monkeypatch):
    """CPU checkpoint tasks belong to a separate Modal app."""
    module = load_mocked_modal_deployment(monkeypatch)
    checkpoint = sys.modules["modal_checkpoint_app"]
    assert "app" in module.__all__
    assert module.app.name == "text-to-speech-ai-inference"
    assert checkpoint.app.name == "text-to-speech-checkpoint-preparation"
    assert len(checkpoint.app.declarations) == 5
    assert all(declaration not in module.app.declarations
               for declaration in checkpoint.app.declarations)
    assert callable(module.download_moss_tts_model)  # Explicit Python compatibility


@pytest.mark.parametrize("filename", ["docs/DEPLOYMENT.md", "docs/DEPLOYMENT.vi.md"])
def test_all_models_deploy_uses_catalog_default_instead_of_repeated_ids(filename):
    root = Path(__file__).resolve().parents[1]
    doc = (root / filename).read_text(encoding="utf-8")
    assert "unset TEXT_TO_SPEECH_ENABLED_MODELS" in doc
    assert "TEXT_TO_SPEECH_ENABLED_MODELS=moss-tts-v1.5,voxcpm2,higgs-tts-3" not in doc
    assert "HIGGS_TTS_3_LICENSE_CONFIRMED" not in doc
    assert "TEXT_TO_SPEECH_SGLANG_OMNI_IMAGE_REF" in doc



@pytest.mark.parametrize("repository", [
    "lmsysorg/sglang-omni",
    "hongccc/sglang-omni",
    "docker.io/hongccc/sglang-omni",
    "ghcr.io/example/tts-runtime",
    "registry.example.com:5000/team/omni-runtime",
])
def test_higgs_accepts_operator_audited_immutable_oci_repository(monkeypatch, repository):
    digest = repository + "@sha256:" + "a" * 64
    monkeypatch.setenv("TEXT_TO_SPEECH_ENABLED_MODELS", "higgs-tts-3")
    monkeypatch.setenv("TEXT_TO_SPEECH_SGLANG_OMNI_IMAGE_REF", digest)
    module = load_mocked_modal_deployment(monkeypatch)
    assert module.sglang_container_reference == digest
    assert module.deployment_graph_environment["TEXT_TO_SPEECH_SGLANG_OMNI_IMAGE_REF"] == digest


@pytest.mark.parametrize("invalid_reference", [
    "hongccc/sglang-omni:dev",
    "hongccc/sglang-omni:latest",
    "hongccc/sglang-omni@sha256:" + "A" * 64,
    "hongccc/sglang-omni@sha256:" + "g" * 64,
    "https://registry.example.com/team/runtime@sha256:" + "a" * 64,
    "standalone-image@sha256:" + "a" * 64,
])
def test_higgs_rejects_mutable_malformed_or_noncanonical_oci_reference(
    monkeypatch, invalid_reference,
):
    monkeypatch.setenv("TEXT_TO_SPEECH_ENABLED_MODELS", "higgs-tts-3")
    monkeypatch.setenv("TEXT_TO_SPEECH_SGLANG_OMNI_IMAGE_REF", invalid_reference)
    with pytest.raises(ValueError, match="immutable"):
        load_mocked_modal_deployment(monkeypatch)


@pytest.mark.parametrize("language", ["", ".vi"])
def test_sglang_deployment_documentation_and_api_examples(language):
    root = Path(__file__).resolve().parents[1]
    deployment = (root / "docs" / f"DEPLOYMENT{language}.md").read_text()
    api = (root / "docs" / f"API{language}.md").read_text()
    example = (root / ".env.example").read_text()
    variable = "TEXT_TO_SPEECH_SGLANG_OMNI_STARTUP_ARGS"
    assert variable in example and variable in deployment and variable in api
    assert "--tts_engine.engine.disable_cuda_graph true" in deployment

    blocks = [part.split("```", 1)[0].strip() for part in api.split("```json")[1:]]
    payloads = [json.loads(block) for block in blocks]
    for model in ("moss-tts-v1.5", "higgs-tts-3", "voxcpm2"):
        example_payload = next(
            value for value in payloads
            if isinstance(value, dict) and value.get("model") == model
            and "input" in value and "model_config" in value
        )
        assert SpeechRequest.model_validate(example_payload).model.value == model


@pytest.mark.parametrize("language", ["", ".vi"])
def test_sglang_https_acceptance_evidence(language):
    root = Path(__file__).resolve().parents[1]
    evidence = (root / "docs" / f"RELEASE_EVIDENCE{language}.md").read_text()
    assert "--tts_engine.engine.disable_cuda_graph true" in evidence
    assert "TEXT_TO_SPEECH_SGLANG_OMNI_STARTUP_ARGS" in evidence
    assert "CUDA Graph" in evidence
    assert "L40S" in evidence
    assert all(model in evidence for model in ("MOSS-TTS-v1.5", "VoxCPM2", "Higgs TTS 3"))
    assert all(link in evidence for link in ("../.circleci/config.yml", "../notebooks/tts_api_demo.ipynb"))
    assert "/actions/runs/" not in evidence
    assert "2026" not in evidence
    assert "current release snapshot" in evidence if not language else "mã nguồn bản phát hành hiện tại" in evidence
