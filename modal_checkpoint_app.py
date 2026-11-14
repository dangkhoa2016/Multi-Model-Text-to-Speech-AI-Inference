"""CPU-only access checks and checkpoint preparation for the TTS deployment."""

import modal

app = modal.App("text-to-speech-checkpoint-preparation")

moss_tts_model_weights_volume = modal.Volume.from_name("text-to-speech-moss-tts-v1-5-model-weights", create_if_missing=True)
moss_audio_tokenizer_volume = modal.Volume.from_name(
    "text-to-speech-moss-audio-tokenizer-weights", create_if_missing=True
)
MOSS_AUDIO_TOKENIZER_REPOSITORY = "OpenMOSS-Team/MOSS-Audio-Tokenizer"
MOSS_AUDIO_TOKENIZER_REVISION = "3cd226ba2947efa357ef453bcad111b6eafba782"
MOSS_AUDIO_TOKENIZER_EXPECTED_FILE_COUNT = 14
MOSS_AUDIO_TOKENIZER_EXPECTED_BYTES = 7_101_115_998
higgs_tts_3_model_weights_volume = modal.Volume.from_name("text-to-speech-higgs-tts-3-model-weights", create_if_missing=True)
voxcpm2_model_weights_volume = modal.Volume.from_name("text-to-speech-voxcpm2-model-weights", create_if_missing=True)

model_download_image = (
    modal.Image.debian_slim(python_version="3.12")
    .pip_install("huggingface_hub>=0.33,<2", "hf_xet>=1.7,<2", "pydantic>=2.10,<3")
)


higgs_tts_3_model_download_image = model_download_image.add_local_python_source("tts_inference")
model_download_image = model_download_image.add_local_python_source("tts_inference")


# Read access uses a dedicated Secret only in CPU-only download/preflight jobs.
# No Hugging Face credentials are passed to the public gateway or GPU workers.
HUGGING_FACE_AUTHENTICATION_SECRET = modal.Secret.from_name(
    "text-to-speech-hugging-face-authentication",
    # Either HUGGING_FACE_READ_TOKEN or HF_TOKEN is accepted by the CPU functions.
)


def download_model_checkpoint(repository_id: str, model_weights_volume: modal.Volume):
    """Authorize and pin a revision before downloading into one private Volume."""
    from huggingface_hub import HfApi, snapshot_download

    from tts_inference.hugging_face_access import (
        check_model_download_access,
        resolve_hugging_face_token,
    )

    hugging_face_token = resolve_hugging_face_token()
    access = check_model_download_access(
        repository_id, hugging_face_token=hugging_face_token
    )
    print(f"Verified access to {repository_id} at revision {access.revision_sha}")
    upstream_information = HfApi().model_info(
        repo_id=repository_id,
        revision=access.revision_sha,
        files_metadata=True,
        token=hugging_face_token,
    )
    if upstream_information.sha != access.revision_sha:
        raise RuntimeError("Checkpoint upstream revision mismatch")
    upstream_files = list(upstream_information.siblings or [])
    snapshot_download(
        repo_id=repository_id,
        revision=access.revision_sha,
        local_dir="/weights",
        token=hugging_face_token,
        max_workers=4,
    )
    from tts_inference.checkpoint_integrity import record_checkpoint_integrity

    record_checkpoint_integrity(
        "/weights", repository_id=repository_id,
        revision_sha=access.revision_sha,
        expected_paths=[item.rfilename for item in upstream_files],
        upstream_files=upstream_files,
    )
    model_weights_volume.commit()
    print(f"Committed the verified checkpoint for {repository_id} to its Modal Volume")


@app.function(
    image=model_download_image,
    secrets=[HUGGING_FACE_AUTHENTICATION_SECRET],
    cpu=1,
    memory=512,
    timeout=180,
)
def check_hugging_face_model_access(model_id: str = "all"):
    """CPU-only access check; never downloads checkpoint files or launches GPU."""
    from tts_inference.contracts import CHECKPOINTS
    from tts_inference.hugging_face_access import (
        check_model_download_access,
        resolve_hugging_face_token,
    )

    selected_repositories = {
        model.value: repository for model, repository in CHECKPOINTS.items()
    }
    if model_id == "all":
        requested_models = selected_repositories
    elif model_id in selected_repositories:
        requested_models = {model_id: selected_repositories[model_id]}
    else:
        raise ValueError(
            "Unknown model ID. Choose moss-tts-v1.5, higgs-tts-3, voxcpm2 or all."
        )
    for selected_model, repository_id in requested_models.items():
        access = check_model_download_access(
            repository_id,
            hugging_face_token=resolve_hugging_face_token(),
        )
        print(f"ACCESS OK: {selected_model} — {repository_id} at {access.revision_sha}")


@app.function(
    image=model_download_image, secrets=[HUGGING_FACE_AUTHENTICATION_SECRET],
    volumes={"/weights": moss_tts_model_weights_volume}, cpu=4, memory=8192, timeout=7200,
)
def download_moss_tts_model():
    """Explicit CPU-only download for OpenMOSS-Team/MOSS-TTS-v1.5."""
    download_model_checkpoint("OpenMOSS-Team/MOSS-TTS-v1.5", moss_tts_model_weights_volume)


@app.function(
    image=model_download_image, cpu=4, memory=8192, timeout=7200,
    volumes={"/weights": moss_audio_tokenizer_volume},
)
def download_moss_audio_tokenizer():
    """Explicit CPU-only download of pinned MOSS audio tokenizer checkpoint."""
    from huggingface_hub import HfApi, snapshot_download

    from tts_inference.checkpoint_integrity import record_checkpoint_integrity

    information = HfApi().model_info(
        repo_id=MOSS_AUDIO_TOKENIZER_REPOSITORY,
        revision=MOSS_AUDIO_TOKENIZER_REVISION, files_metadata=True,
    )
    if information.sha != MOSS_AUDIO_TOKENIZER_REVISION:
        raise RuntimeError("Codec revision mismatch")
    upstream = {item.rfilename: item for item in information.siblings}
    if len(upstream) != MOSS_AUDIO_TOKENIZER_EXPECTED_FILE_COUNT:
        raise RuntimeError("Codec file count mismatch")
    if (any(item.size is None for item in upstream.values()) or sum(item.size or 0 for item in upstream.values()) != MOSS_AUDIO_TOKENIZER_EXPECTED_BYTES):
        raise RuntimeError("Codec snapshot size mismatch")
    snapshot_download(
        repo_id=MOSS_AUDIO_TOKENIZER_REPOSITORY,
        revision=MOSS_AUDIO_TOKENIZER_REVISION,
        local_dir="/weights", max_workers=4,
    )
    record_checkpoint_integrity(
        "/weights", repository_id=MOSS_AUDIO_TOKENIZER_REPOSITORY,
        revision_sha=MOSS_AUDIO_TOKENIZER_REVISION,
        expected_paths=sorted(upstream),
        upstream_files=list(upstream.values()),
    )
    moss_audio_tokenizer_volume.commit()
    print("Verified MOSS codec checkpoint committed to Modal Volume")


@app.function(
    image=model_download_image, secrets=[HUGGING_FACE_AUTHENTICATION_SECRET],
    volumes={"/weights": voxcpm2_model_weights_volume}, cpu=4, memory=8192, timeout=7200,
)
def download_voxcpm2_model():
    """Explicit CPU-only download for openbmb/VoxCPM2."""
    download_model_checkpoint("openbmb/VoxCPM2", voxcpm2_model_weights_volume)


@app.function(
    image=higgs_tts_3_model_download_image, secrets=[HUGGING_FACE_AUTHENTICATION_SECRET],
    volumes={"/weights": higgs_tts_3_model_weights_volume}, cpu=4, memory=8192, timeout=7200,
)
def download_higgs_tts_3_model():
    """Explicit CPU checkpoint preparation; respect upstream model usage terms."""
    download_model_checkpoint("bosonai/higgs-tts-3-4b", higgs_tts_3_model_weights_volume)
