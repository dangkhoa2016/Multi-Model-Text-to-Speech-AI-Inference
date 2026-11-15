"""Modal deployment: one CPU gateway, three isolated GPU pools and weight Volumes.

NO GPU launches on import, CI, or `python -m compileall`.
Downloading is only performed by explicitly invoking the download_* functions.
"""

import asyncio
import json
import logging
import os
import re
import shlex
import subprocess
import tempfile
import time
from pathlib import Path

import modal

from modal_checkpoint_app import (
    HUGGING_FACE_AUTHENTICATION_SECRET,
    MOSS_AUDIO_TOKENIZER_EXPECTED_BYTES,
    MOSS_AUDIO_TOKENIZER_EXPECTED_FILE_COUNT,
    MOSS_AUDIO_TOKENIZER_REPOSITORY,
    MOSS_AUDIO_TOKENIZER_REVISION,
    check_hugging_face_model_access,
    download_higgs_tts_3_model,
    download_model_checkpoint,
    download_moss_audio_tokenizer,
    download_moss_tts_model,
    download_voxcpm2_model,
    higgs_tts_3_model_download_image,
    higgs_tts_3_model_weights_volume,
    model_download_image,
    moss_audio_tokenizer_volume,
    moss_tts_model_weights_volume,
    voxcpm2_model_weights_volume,
)
from tts_inference.adapters import higgs_tts_3_payload, moss_tts_payload, voxcpm2_payload
from tts_inference.contracts import ModelID
from tts_inference.runtime_locks import (
    AUDITED_PYTHON_VERSION,
    AUDITED_UV_VERSION,
    GATEWAY_LOCK,
    GATEWAY_SHA256,
    MOSS_LOCK,
    MOSS_SHA256,
    VOXCPM2_LOCK,
    VOXCPM2_SHA256,
    VOXCPM_PACKAGE_VERSION,
    verified_lockfile,
)
from tts_inference.wav import wave_metadata

# Keep legacy explicit Python imports; CPU checkpoint jobs use a separate Modal app.
__all__ = [
    "HUGGING_FACE_AUTHENTICATION_SECRET",
    "MOSS_AUDIO_TOKENIZER_EXPECTED_BYTES",
    "MOSS_AUDIO_TOKENIZER_EXPECTED_FILE_COUNT",
    "app",
    "check_hugging_face_model_access",
    "download_higgs_tts_3_model",
    "download_model_checkpoint",
    "download_moss_audio_tokenizer",
    "download_moss_tts_model",
    "download_voxcpm2_model",
    "higgs_tts_3_model_download_image",
    "model_download_image",
]

logger = logging.getLogger(__name__)

MODAL_APPLICATION_NAME = "text-to-speech-ai-inference"
SGLANG_LOOPBACK_URL = "http://127.0.0.1:8000"
GPU_IDLE_SECONDS = 180
GPU_TIMEOUT_SECONDS = 900
TTS_RUNTIME_ROOT = "/opt/text-to-speech"
MOSS_CONFIGURATION_PATH = f"{TTS_RUNTIME_ROOT}/configs/moss_tts.yaml"
app = modal.App(MODAL_APPLICATION_NAME)

SUPPORTED_DEPLOYMENT_MODELS = frozenset(model.value for model in ModelID)


def parse_enabled_models(raw: str | None) -> frozenset[str]:
    """Absent selection selects all catalog models; explicit empty disables all."""
    if raw is None:
        return SUPPORTED_DEPLOYMENT_MODELS
    if not raw.strip():
        return frozenset()
    names = [name.strip() for name in raw.split(",")]
    if any(not name for name in names) or len(names) != len(set(names)):
        raise ValueError("TEXT_TO_SPEECH_ENABLED_MODELS requires unique, nonempty model IDs")
    unknown = set(names) - SUPPORTED_DEPLOYMENT_MODELS
    if unknown:
        raise ValueError(f"Unknown model IDs: {sorted(unknown)}")
    return frozenset(names)


# The image pins the deployment graph independently of the runtime Secret.
# Operators configure only TEXT_TO_SPEECH_ENABLED_MODELS.
operator_enabled_models = parse_enabled_models(
    os.getenv("_TTS_DEPLOYED_MODELS", os.getenv("TEXT_TO_SPEECH_ENABLED_MODELS"))
)
deployed_model_ids = ",".join(sorted(operator_enabled_models))
model_selection_environment = {
    "_TTS_DEPLOYED_MODELS": deployed_model_ids,
    "TEXT_TO_SPEECH_ENABLED_MODELS": deployed_model_ids,
}

# The externally pinned SGLang image remains limited to the separately
# licensed Higgs runtime. MOSS uses Python 3.12 with hash-enforced dependencies.
# Never pull a mutable registry tag in a paid GPU deployment.
sglang_container_reference = os.getenv("TEXT_TO_SPEECH_SGLANG_OMNI_IMAGE_REF", "")
# Deploy operators select and audit an immutable OCI repository, not one publisher.
# The model-license permission and GPU compatibility remain separate gates.
OCI_DIGEST_REFERENCE_PATTERN = (
    r"(?:[a-z0-9]+(?:[._-][a-z0-9]+)*(?::[0-9]{1,5})?/)?"
    r"[a-z0-9]+(?:[._-][a-z0-9]+)*/"
    r"[a-z0-9]+(?:[._-][a-z0-9]+)*"
    r"(?:/[a-z0-9]+(?:[._-][a-z0-9]+)*)*"
    r"@sha256:[0-9a-f]{64}"
)
if sglang_container_reference and (
    len(sglang_container_reference) > 512
    or not re.fullmatch(OCI_DIGEST_REFERENCE_PATTERN, sglang_container_reference)
):
    raise ValueError("SGLang-Omni image must be an audited immutable OCI SHA-256 digest")
# The separately licensed Higgs image is built only when selected.
higgs_runtime_selected = "higgs-tts-3" in operator_enabled_models
# Model usage remains subject to the upstream license. Do not confuse
# private research/benchmarking with commercial hosted deployment.
# An immutable OCI digest is a runtime dependency, not a license approval flag.
if higgs_runtime_selected and not sglang_container_reference:
    raise ValueError("Selected Higgs TTS 3 requires an audited immutable SGLang image digest")
# Each deployment image re-imports this module to reconstruct the app graph.
deployment_graph_environment = dict(model_selection_environment)
queue_recovery_schedule_mode = os.getenv("TEXT_TO_SPEECH_QUEUE_RECOVERY_SCHEDULE", "off")
if queue_recovery_schedule_mode not in {"off", "minute"}:
    raise ValueError("Queue recovery schedule must be 'off' or 'minute'")
deployment_graph_environment["TEXT_TO_SPEECH_QUEUE_RECOVERY_SCHEDULE"] = queue_recovery_schedule_mode
if higgs_runtime_selected:
    deployment_graph_environment["TEXT_TO_SPEECH_SGLANG_OMNI_IMAGE_REF"] = sglang_container_reference
# Optional operator-supplied upstream CLI flags for the Higgs worker only.
# Keep this separate from the shared gateway/MOSS deployment environment.
higgs_startup_environment = {}
if higgs_runtime_selected:
    higgs_startup_args = os.getenv("TEXT_TO_SPEECH_SGLANG_OMNI_STARTUP_ARGS")
    if higgs_startup_args is not None:
        higgs_startup_environment["TEXT_TO_SPEECH_SGLANG_OMNI_STARTUP_ARGS"] = higgs_startup_args
# Pin the SGLang-Omni Python source as well as its operator-audited OCI base.
# Upstream's entrypoint otherwise clones a mutable branch on every startup.
# Keep the image's prebuilt CUDA/SGLang/PyTorch stack intact.
SGLANG_OMNI_SOURCE_SHA = "eabad718896b2f5a5b853ae9d8e2e1475a01e746"
sglang_base_image = (
    modal.Image.from_registry(sglang_container_reference).env(
        {"SGLANG_OMNI_AUTO_CLONE": "0"}
    )
    if higgs_runtime_selected else modal.Image.debian_slim(python_version="3.12")
)
if higgs_runtime_selected:
    sglang_base_image = sglang_base_image.pip_install(
        "sglang-omni @ git+https://github.com/sgl-project/sglang-omni.git@"
        + SGLANG_OMNI_SOURCE_SHA,
        extra_options="--no-deps",
    )
sglang_omni_worker_base_image = sglang_base_image.env({
    **deployment_graph_environment,
    **higgs_startup_environment,
    "HF_HUB_OFFLINE": "1", "TRANSFORMERS_OFFLINE": "1",
    "TEXT_TO_SPEECH_MOSS_TTS_REVISION_SHA": os.getenv(
        "TEXT_TO_SPEECH_MOSS_TTS_REVISION_SHA", ""
    ),
    "TEXT_TO_SPEECH_HIGGS_TTS_3_REVISION_SHA": os.getenv(
        "TEXT_TO_SPEECH_HIGGS_TTS_3_REVISION_SHA", ""
    ),
})

# Validate the committed lockfiles before any Modal image is constructed.
gateway_requirements = verified_lockfile(GATEWAY_LOCK, GATEWAY_SHA256)
moss_requirements = verified_lockfile(MOSS_LOCK, MOSS_SHA256)
voxcpm_requirements = verified_lockfile(VOXCPM2_LOCK, VOXCPM2_SHA256)


# The module is imported once more inside each Modal container. Include all
# audited manifests at their expected absolute paths before attaching source
# mounts, so import-time SHA-256 verification also works in remote containers.
def attach_audited_runtime_lockfiles(image: modal.Image) -> modal.Image:
    return (
        image.add_local_file(GATEWAY_LOCK, "/root/" + GATEWAY_LOCK, copy=True)
        .add_local_file(MOSS_LOCK, "/root/" + MOSS_LOCK, copy=True)
        .add_local_file(VOXCPM2_LOCK, "/root/" + VOXCPM2_LOCK, copy=True)
    )


# Build selected GPU runtimes using committed hash-locked dependencies.
moss_build_audited_image = "moss-tts-v1.5" in operator_enabled_models
voxcpm_package_version = (
    VOXCPM_PACKAGE_VERSION if "voxcpm2" in operator_enabled_models else ""
)
voxcpm_base_image = (
    modal.Image.debian_slim(python_version=AUDITED_PYTHON_VERSION)
    .apt_install("ffmpeg", "libsndfile1")
)
if voxcpm_package_version:
    voxcpm_base_image = voxcpm_base_image.uv_pip_install(
        requirements=[voxcpm_requirements],
        uv_version=AUDITED_UV_VERSION, extra_options="--require-hashes",
    )
voxcpm2_worker_image = voxcpm_base_image.env({
    **deployment_graph_environment,
    "TEXT_TO_SPEECH_VOXCPM2_REVISION_SHA": os.getenv(
        "TEXT_TO_SPEECH_VOXCPM2_REVISION_SHA", ""
    ),
})
gateway_and_dispatcher_image = (
    modal.Image.debian_slim(python_version="3.12")
    .uv_pip_install(
        requirements=[gateway_requirements], uv_version=AUDITED_UV_VERSION,
        extra_options="--require-hashes --only-binary :all:",
    )
)
# CPU admission is deployment intent; worker setup verifies actual checkpoints.
runtime_model_enablement_environment = {
    "TEXT_TO_SPEECH_MOSS_TTS_ENABLED": "1" if moss_build_audited_image else "0",
    "TEXT_TO_SPEECH_HIGGS_TTS_3_ENABLED": (
        "1" if "higgs-tts-3" in operator_enabled_models else "0"
    ),
    "TEXT_TO_SPEECH_VOXCPM2_ENABLED": "1" if voxcpm_package_version else "0",
}
# A deploy-time, non-secret operator opt-in. Explicitly embed the decision
# in the CPU image: local deploy shell variables are not inherited at runtime.
# Without this value the production gateway rejects reference cloning (403).
raw_reference_client_ids = os.getenv(
    "TEXT_TO_SPEECH_REFERENCE_VOICE_CLONING_CLIENT_IDS_JSON", "[]"
)
try:
    reference_client_ids = json.loads(raw_reference_client_ids)
except (TypeError, ValueError) as error:
    raise ValueError("Invalid reference cloning client allowlist") from error
if (not isinstance(reference_client_ids, list) or len(reference_client_ids) > 100
        or any(not isinstance(value, str)
               or not re.fullmatch(r"[A-Za-z0-9_-]{1,64}", value)
               for value in reference_client_ids)):
    raise ValueError("Reference cloning client IDs must be valid and bounded")
gateway_runtime_policy_environment = {
    "TEXT_TO_SPEECH_ENABLE_REFERENCE_VOICE_CLONING": (
        "1" if os.getenv("TEXT_TO_SPEECH_ENABLE_REFERENCE_VOICE_CLONING") == "1" else "0"
    ),
    "TEXT_TO_SPEECH_REFERENCE_VOICE_CLONING_CLIENT_IDS_JSON": json.dumps(
        sorted(set(reference_client_ids))
    ),
}
gateway_and_dispatcher_image = (
    attach_audited_runtime_lockfiles(gateway_and_dispatcher_image.env({
        **deployment_graph_environment,
        **runtime_model_enablement_environment,
        **gateway_runtime_policy_environment,
    }))
    .add_local_python_source("tts_inference", "modal_checkpoint_app")
)
voxcpm2_worker_image = attach_audited_runtime_lockfiles(
    voxcpm2_worker_image
).add_local_python_source("tts_inference", "modal_checkpoint_app")
# Build MOSS in one Python environment. The old upstream OCI image
# contains a different Python/SGLang stack and is not used by MOSS.
moss_worker_base_image = (
    modal.Image.debian_slim(python_version=AUDITED_PYTHON_VERSION)
    .apt_install("ffmpeg", "libsndfile1", "sox", "build-essential")
)
if moss_build_audited_image:
    moss_worker_base_image = moss_worker_base_image.uv_pip_install(
        requirements=[moss_requirements], uv_version=AUDITED_UV_VERSION,
        pre=True, extra_options="--require-hashes",
    )
moss_worker_base_image = moss_worker_base_image.env({
    **deployment_graph_environment,
    "HF_HUB_OFFLINE": "1", "TRANSFORMERS_OFFLINE": "1",
    "TEXT_TO_SPEECH_MOSS_TTS_REVISION_SHA": os.getenv(
        "TEXT_TO_SPEECH_MOSS_TTS_REVISION_SHA", ""
    ),
})
# Source-hash-guarded patches apply only to pinned MOSS, not Higgs.
if moss_build_audited_image:
    moss_worker_base_image = (
        moss_worker_base_image
        .add_local_file(
            "scripts/sglang_moss_sampling_compat.py",
            f"{TTS_RUNTIME_ROOT}/sglang_moss_sampling_compat.py", copy=True,
        )
        .run_commands(f"python {TTS_RUNTIME_ROOT}/sglang_moss_sampling_compat.py")
        .add_local_file(
            "scripts/sglang_moss_languages_compat.py",
            f"{TTS_RUNTIME_ROOT}/sglang_moss_languages_compat.py", copy=True,
        )
        .run_commands(f"python {TTS_RUNTIME_ROOT}/sglang_moss_languages_compat.py")
        .add_local_file(
            "scripts/moss_cuda_toolchain_preflight.py",
            f"{TTS_RUNTIME_ROOT}/moss_cuda_toolchain_preflight.py", copy=True,
        )
        .run_commands(f"python {TTS_RUNTIME_ROOT}/moss_cuda_toolchain_preflight.py")
        .add_local_file(
            "scripts/moss_cuda_linker_preflight.py",
            f"{TTS_RUNTIME_ROOT}/moss_cuda_linker_preflight.py", copy=True,
        )
        .run_commands(f"python {TTS_RUNTIME_ROOT}/moss_cuda_linker_preflight.py")
    )

sglang_omni_worker_image = (
    attach_audited_runtime_lockfiles(moss_worker_base_image)
    .add_local_file(
        "configs/moss_tts.yaml", MOSS_CONFIGURATION_PATH
    )
    .add_local_python_source("tts_inference", "modal_checkpoint_app")
)
higgs_tts_3_worker_image = (
    attach_audited_runtime_lockfiles(sglang_omni_worker_base_image)
    .add_local_file(
        "configs/moss_tts.yaml", MOSS_CONFIGURATION_PATH
    )
    .add_local_python_source("tts_inference", "modal_checkpoint_app")
)


class _SGLangSpeechServer:
    """Runs a private HTTP serving process within ONE GPU class container."""

    def start(self, *, model_configuration_path: str | None = None, startup_args: str = ""):
        import httpx

        reference_dir = Path("/tmp/tts_refs")
        reference_dir.mkdir(parents=True, exist_ok=True, mode=0o700)
        reference_dir.chmod(0o700)
        command = [
            "sgl-omni", "serve", "--model-path", "/weights",
            "--allowed-local-media-path", str(reference_dir), "--host", "127.0.0.1", "--port", "8000",
        ]
        if model_configuration_path is not None:
            configuration_file = Path(model_configuration_path)
            if not configuration_file.is_file():
                raise RuntimeError("SGLang-Omni model configuration file is missing")
            command.extend(["--config", str(configuration_file)])
        # Parse as CLI arguments, never through a shell. The operator chooses
        # upstream flags; no project default is injected.
        command.extend(shlex.split(startup_args))
        # The child process requires this file handle until stop(); a with-block
        # would close it before the lifetime of the speech server ends.
        self.log = open("/tmp/sglang-omni.log", "ab", buffering=0)  # noqa: SIM115
        try:
            self.server = subprocess.Popen(command, stdout=self.log, stderr=subprocess.STDOUT)
            deadline = time.monotonic() + 780
            while time.monotonic() < deadline:
                if self.server.poll() is not None:
                    raise RuntimeError("SGLang-Omni exited during startup. See Modal container logs")
                try:
                    response = httpx.get(f"{SGLANG_LOOPBACK_URL}/health", timeout=3)
                    if response.status_code == 200:
                        # Resolve the served id rather than assuming the Hub repository id.
                        self.served_model_id = "/weights"
                        try:
                            listing = httpx.get(f"{SGLANG_LOOPBACK_URL}/v1/models", timeout=3)
                            listing.raise_for_status()
                            self.served_model_id = listing.json()["data"][0]["id"]
                        except (httpx.HTTPError, KeyError, IndexError, TypeError, ValueError):
                            pass
                        return
                except httpx.HTTPError:
                    pass
                time.sleep(3)
            raise TimeoutError("SGLang-Omni startup timeout")
        except Exception:
            self.stop()  # Release the process/log after a failed startup.
            raise

    def stop(self):
        if getattr(self, "server", None) and self.server.poll() is None:
            self.server.terminate()
            try:
                self.server.wait(timeout=15)
            except subprocess.TimeoutExpired:
                self.server.kill()
        if getattr(self, "log", None):
            self.log.close()

    def synthesize_speech(self, job: dict, model_adapter):
        import httpx

        start = time.monotonic()
        reference_directory = Path("/tmp/tts_refs")
        reference_directory.mkdir(parents=True, exist_ok=True, mode=0o700)
        reference_directory.chmod(0o700)
        with tempfile.TemporaryDirectory(dir=str(reference_directory)) as temporary_directory:
            reference = None
            if job.get("reference_audio"):
                reference = str(Path(temporary_directory) / "consented-reference.wav")
                Path(reference).write_bytes(job["reference_audio"])
            payload = model_adapter(job, reference)
            payload["model"] = self.served_model_id
            with httpx.Client(timeout=600) as client:
                response = client.post(f"{SGLANG_LOOPBACK_URL}/v1/audio/speech", json=payload)
                if model_adapter is moss_tts_payload:
                    from tts_inference.moss_runtime_diagnostics import raise_for_moss_speech_status

                    raise_for_moss_speech_status(response, logger)
                else:
                    response.raise_for_status()
                wav = response.content
        if not wav or len(wav) > 32_000_000:
            raise ValueError("Empty or oversized generated WAV (maximum 32 MB)")
        return {"audio": wav, "metadata": wave_metadata(wav), "inference_ms": round(1000 * (time.monotonic() - start), 1)}


@app.cls(
    image=sglang_omni_worker_image, gpu=os.getenv("MOSS_TTS_GPU_TYPE", "L40S"),
    volumes={
        "/weights": moss_tts_model_weights_volume,
        "/codec": moss_audio_tokenizer_volume,
    }, max_containers=1,
    min_containers=0, scaledown_window=GPU_IDLE_SECONDS, timeout=GPU_TIMEOUT_SECONDS, startup_timeout=GPU_TIMEOUT_SECONDS,
)
class MossTtsWorker(_SGLangSpeechServer):
    @modal.enter()
    def setup(self):
        # MOSS uses a model-specific pipeline topology; never silently start
        # with the generic SGLang-Omni layout if the audited config is missing.
        if "moss-tts-v1.5" not in operator_enabled_models:
            raise RuntimeError("MOSS-TTS-v1.5 is not selected for this deployment")
        from tts_inference.checkpoint_integrity import verify_checkpoint_integrity

        verify_checkpoint_integrity(
            "/weights", repository_id="OpenMOSS-Team/MOSS-TTS-v1.5",
            expected_revision_sha=os.getenv("TEXT_TO_SPEECH_MOSS_TTS_REVISION_SHA") or None,
        )
        verify_checkpoint_integrity(
            "/codec", repository_id=MOSS_AUDIO_TOKENIZER_REPOSITORY,
            expected_revision_sha=MOSS_AUDIO_TOKENIZER_REVISION,
        )
        self.start(model_configuration_path=MOSS_CONFIGURATION_PATH)

    @modal.exit()
    def teardown(self):
        self.stop()

    @modal.method()
    def generate(self, job: dict) -> dict:
        return self.synthesize_speech(job, moss_tts_payload)


@app.cls(
    image=higgs_tts_3_worker_image, gpu=os.getenv("HIGGS_TTS_3_GPU_TYPE", "L40S"),
    volumes={"/weights": higgs_tts_3_model_weights_volume}, max_containers=1,
    min_containers=0, scaledown_window=GPU_IDLE_SECONDS, timeout=GPU_TIMEOUT_SECONDS, startup_timeout=GPU_TIMEOUT_SECONDS,
)
class HiggsTts3Worker(_SGLangSpeechServer):
    @modal.enter()
    def setup(self):
        if "higgs-tts-3" not in operator_enabled_models:
            raise RuntimeError("Higgs TTS 3 is not selected for this deployment")
        if not sglang_container_reference:
            raise RuntimeError("Audited SGLang-Omni SHA-256 image digest is required")
        from tts_inference.checkpoint_integrity import verify_checkpoint_integrity

        verify_checkpoint_integrity(
            "/weights", repository_id="bosonai/higgs-tts-3-4b",
            expected_revision_sha=os.getenv("TEXT_TO_SPEECH_HIGGS_TTS_3_REVISION_SHA") or None,
        )
        self.start(startup_args=os.getenv("TEXT_TO_SPEECH_SGLANG_OMNI_STARTUP_ARGS", ""))

    @modal.exit()
    def teardown(self):
        self.stop()

    @modal.method()
    def generate(self, job: dict) -> dict:
        return self.synthesize_speech(job, higgs_tts_3_payload)


@app.cls(
    image=voxcpm2_worker_image, gpu=os.getenv("VOXCPM2_GPU_TYPE", "L40S"),
    volumes={"/weights": voxcpm2_model_weights_volume}, max_containers=1,
    min_containers=0, scaledown_window=GPU_IDLE_SECONDS, timeout=GPU_TIMEOUT_SECONDS, startup_timeout=GPU_TIMEOUT_SECONDS,
)
class VoxCPM2Worker:
    @modal.enter()
    def setup(self):
        if "voxcpm2" not in operator_enabled_models:
            raise RuntimeError("VoxCPM2 is not selected for this deployment")
        from tts_inference.checkpoint_integrity import verify_checkpoint_integrity

        verify_checkpoint_integrity(
            "/weights", repository_id="openbmb/VoxCPM2",
            expected_revision_sha=os.getenv("TEXT_TO_SPEECH_VOXCPM2_REVISION_SHA") or None,
        )
        from voxcpm import VoxCPM

        # Local-only weights: a download is a separate explicit operator action.
        self.model = VoxCPM.from_pretrained(
            "/weights", load_denoiser=False, optimize=False,
            local_files_only=True, device="cuda",
        )

    @modal.method()
    def generate(self, job: dict) -> dict:
        import io

        import soundfile

        model_options = job["model_config"]
        if model_options["denoise"]:
            raise ValueError("denoise requires an optional VoxCPM denoiser; disabled in this deployment")
        start = time.monotonic()
        with tempfile.TemporaryDirectory() as temporary_directory:
            reference = None
            if job.get("reference_audio"):
                reference = str(Path(temporary_directory) / "consented-reference.wav")
                Path(reference).write_bytes(job["reference_audio"])
            model_generation_parameters = voxcpm2_payload(job, reference)
            samples = self.model.generate(**model_generation_parameters)
        sink = io.BytesIO()
        soundfile.write(sink, samples, self.model.tts_model.sample_rate, format="WAV", subtype="PCM_16")
        wav = sink.getvalue()
        if not wav or len(wav) > 32_000_000:
            raise ValueError("Empty or oversized generated WAV (maximum 32 MB)")
        return {"audio": wav, "metadata": wave_metadata(wav), "inference_ms": round(1000 * (time.monotonic() - start), 1)}


# The gateway and CPU queue coordinator share PostgreSQL, but only the HTTP
# gateway receives authentication and Redis credentials. GPUs receive none.
JOB_DATABASE_SECRET = modal.Secret.from_name("text-to-speech-job-database")
API_AUTHENTICATION_SECRET = modal.Secret.from_name("text-to-speech-api-authentication")
RATE_LIMITING_SECRET = modal.Secret.from_name("text-to-speech-rate-limiting")
# The same setting is injected only into CPU admission/dispatch. A CPU-only
# deployment has no prepared GPU runtime and needs no model-control Secret.
MODEL_CONTROL_SECRETS = (
    [modal.Secret.from_name("text-to-speech-model-control", required_keys=["TEXT_TO_SPEECH_ENABLED_MODELS"])]
    if operator_enabled_models else []
)


def enabled_model_ids_from_runtime_image() -> set[str]:
    """Runtime admission can only narrow the deployment-pinned model set."""
    deployed = {
        model_id
        for model_id, environment_name in (
            ("moss-tts-v1.5", "TEXT_TO_SPEECH_MOSS_TTS_ENABLED"),
            ("higgs-tts-3", "TEXT_TO_SPEECH_HIGGS_TTS_3_ENABLED"),
            ("voxcpm2", "TEXT_TO_SPEECH_VOXCPM2_ENABLED"),
        )
        if os.getenv(environment_name) == "1"
    }
    # The private graph marker is populated by the image, never by the operator.
    if "_TTS_DEPLOYED_MODELS" not in os.environ:
        return deployed
    selection = os.getenv("TEXT_TO_SPEECH_ENABLED_MODELS")
    if selection is None:
        return set()
    try:
        return deployed.intersection(operator_enabled_models, parse_enabled_models(selection))
    except ValueError:
        logger.warning("tts_invalid_runtime_model_selection")
        return set()


def create_job_store():
    from tts_inference.gpu_budget import parse_estimated_gpu_budget
    from tts_inference.persistence import JobStore

    per_job_estimate, maximum_daily_estimate = parse_estimated_gpu_budget(
        os.getenv("TEXT_TO_SPEECH_ESTIMATED_GPU_USD_PER_JOB"),
        os.getenv("TEXT_TO_SPEECH_MAX_ESTIMATED_GPU_USD_PER_DAY"),
    )
    store = JobStore(
        os.environ["TEXT_TO_SPEECH_POSTGRESQL_DATABASE_URL"], os.environ["TEXT_TO_SPEECH_FERNET_ENCRYPTION_KEY"],
        max_pending_per_owner=int(os.getenv("TEXT_TO_SPEECH_MAX_PENDING_JOBS_PER_CLIENT", "20")),
        max_pending_per_model=int(os.getenv("TEXT_TO_SPEECH_MAX_PENDING_JOBS_PER_MODEL", "20")),
        max_running_per_model=1, stale_after_seconds=180,
        estimated_gpu_micro_usd_per_job=per_job_estimate,
        maximum_estimated_gpu_micro_usd_per_day=maximum_daily_estimate,
    )
    store.migrate_legacy_payload_fingerprints()
    return store


async def maintain_job_heartbeat(job_store, job_id: str, stop_event: asyncio.Event):
    # Join this task BEFORE the terminal result write so it cannot overwrite it.
    while not stop_event.is_set():
        try:
            await asyncio.wait_for(stop_event.wait(), timeout=30)
        except TimeoutError:
            try:
                await asyncio.to_thread(job_store.heartbeat, job_id)
            except Exception:  # noqa: BLE001 - preserve uncertain GPU outcome.
                # No raw database error, request content or secret in logs.
                logger.warning("tts_heartbeat_persist_failed")


@app.function(
    image=gateway_and_dispatcher_image, secrets=[JOB_DATABASE_SECRET, *MODEL_CONTROL_SECRETS], cpu=1, memory=1024,
    max_containers=6, min_containers=0, timeout=1800,
)
async def dispatch_text_to_speech_job(job_id: str):
    """Durable CPU-only dispatcher; calls exactly one selected GPU worker.

    A claim is made once under the PostgreSQL admission lock. An uncertain
    remote GPU outcome is NEVER auto-retried. Manual review required.
    """
    store = create_job_store()
    enabled_models = enabled_model_ids_from_runtime_image()
    claimed = await asyncio.to_thread(store.claim, job_id, enabled_models=enabled_models)
    if not claimed:
        return  # Duplicate wake or per-model concurrency already occupied.
    job, model = claimed
    worker_classes = {
        "moss-tts-v1.5": MossTtsWorker, "higgs-tts-3": HiggsTts3Worker,
        "voxcpm2": VoxCPM2Worker,
    }
    stop = asyncio.Event()
    heartbeat_task = asyncio.create_task(maintain_job_heartbeat(store, job_id, stop))
    outcome_unknown = False
    try:
        worker_start = time.monotonic()
        generated_audio_result = await worker_classes[model]().generate.remote.aio(job)
        worker_wall_ms = (time.monotonic() - worker_start) * 1000
        # This is a real WAV from the GPU worker, never a mock-generated file.
        from tts_inference.wav import wave_metadata
        audio = generated_audio_result["audio"]
        validation_start = time.monotonic()
        verified = wave_metadata(audio)
        audio_validation_ms = (time.monotonic() - validation_start) * 1000
    except Exception:  # noqa: BLE001 - a remote GPU outcome may be unknown.
        logger.warning("tts_worker_result_unknown")
        outcome_unknown = True
    finally:
        stop.set()
        await heartbeat_task  # No heartbeat write can overtake a terminal-state write.

    if outcome_unknown:
        # Lost Modal acknowledgement may mean the GPU is STILL running.
        # Retain per-model admission slot pending operator reconciliation.
        await asyncio.to_thread(store.uncertain, job_id)
    else:
        try:
            await asyncio.to_thread(
                store.complete, job_id, audio, verified, generated_audio_result["inference_ms"],
                worker_wall_ms=worker_wall_ms, audio_validation_ms=audio_validation_ms,
            )
        except Exception:  # noqa: BLE001 - failed commit cannot trigger retry.
            logger.error("tts_completed_audio_commit_failed")
            # A failed commit must not authorize rerunning the paid GPU call.
            try:
                await asyncio.to_thread(store.uncertain, job_id, code="output_commit_unknown")
            except Exception:  # noqa: BLE001 - keep slot until manual review.
                logger.error("tts_uncertain_state_persist_failed")

    # Advance the durable queue without starting a different model's GPU.
    for next_id in await asyncio.to_thread(store.queued_ids, 1, model):
        await dispatch_text_to_speech_job.spawn.aio(next_id)


@app.function(
    image=gateway_and_dispatcher_image, secrets=[JOB_DATABASE_SECRET, *MODEL_CONTROL_SECRETS], cpu=1, memory=512,
    schedule=modal.Period(minutes=1) if queue_recovery_schedule_mode == "minute" else None,
    min_containers=0, timeout=120,
)
async def resume_queued_text_to_speech_jobs():
    """CPU-only backstop for accepted jobs whose initial wake acknowledgement was lost."""
    store = create_job_store()
    enabled_models = enabled_model_ids_from_runtime_image()
    ready_job_ids = await asyncio.to_thread(
        store.queued_ids_with_available_model_slots, enabled_models,
    )
    for job_id in ready_job_ids:
        await dispatch_text_to_speech_job.spawn.aio(job_id)
    # Does not retry RUNNING or INDETERMINATE jobs.
    await asyncio.to_thread(store.delete_expired_terminal, int(os.getenv("TEXT_TO_SPEECH_COMPLETED_JOB_RETENTION_DAYS", "7")))


def _operations_monitor_schedule():
    """Opt-in CPU-only hourly monitoring; no scheduled cost by default."""
    mode = os.getenv("TEXT_TO_SPEECH_OPERATIONS_MONITOR_SCHEDULE", "off")
    if mode not in {"off", "hourly"}:
        raise ValueError("Operations monitor schedule must be 'off' or 'hourly'")
    return modal.Period(minutes=60) if mode == "hourly" else None


@app.function(
    image=gateway_and_dispatcher_image, secrets=[JOB_DATABASE_SECRET],
    cpu=1, memory=512, min_containers=0, timeout=120,
    schedule=_operations_monitor_schedule(),
)
def text_to_speech_operations_safety_monitor():
    """Read-only aggregate state; raises a Modal alert without retrying GPU."""
    from tts_inference.operations import collect_operations_snapshot
    from tts_inference.persistence import JobStore

    store = JobStore(
        os.environ["TEXT_TO_SPEECH_POSTGRESQL_DATABASE_URL"],
        os.environ["TEXT_TO_SPEECH_FERNET_ENCRYPTION_KEY"],
    )
    snapshot = collect_operations_snapshot(store)
    print(json.dumps(snapshot, sort_keys=True))
    if snapshot["status"] != "ok":
        raise RuntimeError("TTS operations monitor found unresolved workloads")
    return snapshot


@app.function(
    image=gateway_and_dispatcher_image, cpu=1, memory=1024, max_containers=2,
    min_containers=0, secrets=[API_AUTHENTICATION_SECRET, JOB_DATABASE_SECRET, RATE_LIMITING_SECRET, *MODEL_CONTROL_SECRETS],
)
@modal.asgi_app()
def text_to_speech_api():
    import redis.asyncio as redis

    from tts_inference.contracts import ModelID
    from tts_inference.gateway import create_gateway
    from tts_inference.security import RatePolicy, RedisGuard

    store = create_job_store()
    if not store.check_ready():
        raise RuntimeError("Database migrations must be applied before deployment")
    redis_url = os.environ["TEXT_TO_SPEECH_REDIS_CONNECTION_URL"]
    if not redis_url.startswith("rediss://"):
        raise RuntimeError("Production Redis must use rediss:// (TLS)")
    guard = RedisGuard(
        redis.from_url(redis_url, decode_responses=True),
        namespace=os.getenv("TEXT_TO_SPEECH_REDIS_RATE_LIMIT_NAMESPACE", "tts-v1"),
        policy=RatePolicy.from_env(),
    )

    async def wake(job_id: str):
        await dispatch_text_to_speech_job.spawn.aio(job_id)

    enabled_models = {
        ModelID(model_id) for model_id in enabled_model_ids_from_runtime_image()
    }
    return create_gateway(
        job_store=store, guard=guard, wake_job=wake, production=True,
        enabled_models=enabled_models,
    )
