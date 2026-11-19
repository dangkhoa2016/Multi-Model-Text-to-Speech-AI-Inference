# Multi-Model Text-to-Speech AI Inference

🌐 Language / Ngôn ngữ: **English** | [Tiếng Việt](README.vi.md)

[![CI provider: CircleCI](https://img.shields.io/badge/CI-CircleCI-343434?logo=circleci)](https://github.com/dangkhoa2016/Multi-Model-Text-to-Speech-AI-Inference/commits/main/)

[![Source License: MIT](https://img.shields.io/badge/Source%20License-MIT-green.svg)](LICENSE) [![Version](https://img.shields.io/badge/version-1.0.0-blue.svg)](pyproject.toml) [![Python](https://img.shields.io/badge/Python-3.11--3.13-blue.svg)](pyproject.toml)
[![Release](https://img.shields.io/badge/GitHub-release%20v1.0.0-blue)](https://github.com/dangkhoa2016/Multi-Model-Text-to-Speech-AI-Inference/releases/tag/v1.0.0) [![FastAPI](https://img.shields.io/badge/API-FastAPI-009688)](docs/API.md) [![Modal](https://img.shields.io/badge/Deploy-Modal-111827)](docs/DEPLOYMENT.md)

**An open-source, self-hosted multi-model text-to-speech inference gateway for Modal.** A unified API, independent GPU workers, asynchronous jobs and security controls support reproducible inference examples in your own workspace. This repository provides source code and deployment guidance, not a hosted TTS service.

[Run the CPU demo](#local-cpu-only-quick-start) · [Open the notebook](notebooks/tts_api_demo.ipynb) · [Deploy on Modal](#deploy-to-your-modal-workspace) · [Generate your first audio](#generate-your-first-audio-after-deployment)

Use the README and notebook that match your checkout. See [verification and scope](docs/RELEASE_EVIDENCE.md) to select a deployment configuration and check release-specific CI results.

## Why use this project?

- Integrate three TTS models through one HTTP API instead of maintaining separate client integrations.
- Compare the same prompts across enabled models while retaining model-specific voice controls.
- Allocate GPU resources independently, scale idle workers down and control paid submissions.
- Use durable encrypted jobs and explicit recovery to handle asynchronous inference safely.
- Explore multilingual speech, listen to WAVs and inspect measured API metrics in the notebook.

| Model / exact checkpoint | Per-request controls | Worker isolation |
| --- | --- | --- |
| [OpenMOSS-Team/MOSS-TTS-v1.5](https://huggingface.co/OpenMOSS-Team/MOSS-TTS-v1.5) | Language, custom voice/reference, pronunciation, duration, sampling | Dedicated GPU + Volume |
| [bosonai/higgs-tts-3-4b](https://huggingface.co/bosonai/higgs-tts-3-4b) | Emotion, whisper/sing/shout style, pitch, speed, reference, sampling | Dedicated GPU + Volume; **restricted model license** |
| [openbmb/VoxCPM2](https://huggingface.co/openbmb/VoxCPM2) | Natural-language voice design (age/gender/tone/pace), cloning, sampling | Dedicated GPU + Volume |

These are **API-supported controls**. Audio samples and runtime measurements demonstrate system functionality; users can independently evaluate speech quality and model suitability for their use cases. Results depend on the checkpoint and selected configuration.

The **source code** is MIT licensed; the checkpoint licenses and upstream runtime terms are separate. In particular, Higgs TTS 3 may require commercial/hosted permission. See [Model licenses](MODEL_LICENSES.md).

> The CPU mock returns **0.5 seconds of silence**. See the [verification results and validated deployment configurations](docs/RELEASE_EVIDENCE.md) before selecting models to deploy.

## Local CPU-only quick start

Python 3.11–3.13, no cloud credentials required. The commands below use **Bash** (Linux/macOS or Windows WSL), not PowerShell syntax. On Windows PowerShell, the virtual environment activation is `.venv\Scripts\Activate.ps1`; run the `JOB_RESPONSE` and `curl` shell-variable examples in Bash (or adapt them for PowerShell). See [Deployment](docs/DEPLOYMENT.md).

```bash
git clone https://github.com/dangkhoa2016/Multi-Model-Text-to-Speech-AI-Inference.git
cd Multi-Model-Text-to-Speech-AI-Inference
python -m venv .venv
source .venv/bin/activate
python -m pip install -e '.[dev]'
python scripts/local_demo.py
```

Open a second Bash terminal in the repository root and activate the same virtual environment before calling the mock server:

```bash
source .venv/bin/activate
JOB_RESPONSE="$(curl -fsS -X POST http://127.0.0.1:8765/v1/audio/jobs \
  -H 'Authorization: Bearer local-demo-key-of-32-plus-characters' \
  -H 'Idempotency-Key: example-tts-en-0001' \
  -H 'Content-Type: application/json' \
  -d '{"model":"voxcpm2","input":"Hello!","model_config":{"gender":"female","age":"young","emotion":"cheerful"}}' )"
```

### Retrieve a completed mock job

The POST above returns HTTP 202 and a response like `{"job_id":"<32-hex-id>","model":"voxcpm2","status":"queued","reused":false}`. The `JOB_RESPONSE` shell variable contains the JSON response. Extract its `job_id` in this same terminal (shell variables are local):

```bash
printf 'Response: %s\n' "$JOB_RESPONSE"
JOB_ID="$(python -c 'import json,sys;print(json.loads(sys.argv[1])["job_id"])' "$JOB_RESPONSE")"
curl -fsS -H 'Authorization: Bearer local-demo-key-of-32-plus-characters' "http://127.0.0.1:8765/v1/audio/jobs/$JOB_ID"
curl -fsS -H 'Authorization: Bearer local-demo-key-of-32-plus-characters' "http://127.0.0.1:8765/v1/audio/jobs/$JOB_ID/audio" -o cpu-mock-result.wav
```

**Mock vs production:** POST returns `queued`, but GET may immediately show `completed` (silent WAV). The mock reuses client/key/payload only within its running process; different payload returns HTTP 409. Production instead uses durable PostgreSQL idempotency, distributed Redis limits and GPU workers.

**Notebook:** Open the [EN/VI API demo](notebooks/tts_api_demo.ipynb) in VS Code with the Jupyter extension or in JupyterLab. In `.venv`, run `python -m pip install -e '.[dev,notebook]'` for the CPU mock or `python -m pip install -e '.[notebook]'` for an existing HTTPS gateway. Select the Python interpreter in `.venv` as the kernel. For a fresh JupyterLab setup, install it with `python -m pip install jupyterlab` and run `jupyter lab notebooks/tts_api_demo.ipynb`. For the mock, use `http://127.0.0.1:8765` and the token from the example above.

## Listen and compare models

Open the [guided bilingual notebook](notebooks/tts_api_demo.ipynb) on a CPU runtime with your own deployed HTTPS gateway. The first code cell controls the language, selected models, demo mode and paid-inference confirmation. Start with quick (three jobs when all models are enabled); multilingual and full add shared multilingual/mixed-language prompts and model-specific listening cases. The default Run All previews the plan without POST. See [measured GPU/API results](docs/RELEASE_EVIDENCE.md) and [the walkthrough](#generate-your-first-audio-after-deployment).

## Architecture

```mermaid
flowchart TB
    Client[Trusted API client] --> API[Authenticated CPU FastAPI gateway]
    API --> Rate[(Redis/Valkey: shared rate limits and lockout)]
    API --> DB[(PostgreSQL: encrypted jobs, WAV and audit)]
    API --> Runner[CPU dispatcher]
    Sweep[Scheduled CPU-only queue sweep] --> Runner
    Runner --> DB
    Runner --> Moss[MOSS GPU]
    Runner --> Higgs[Higgs GPU]
    Runner --> Vox[VoxCPM2 GPU]
    Moss --- MVol[(MOSS Volume)]
    Higgs --- HVol[(Higgs Volume)]
    Vox --- VVol[(VoxCPM2 Volume)]
```

Each client uses a distinct Bearer token and can access only its own jobs. The operator uses a separate owner credential for operational metrics. The gateway checks hash-based authentication **before reading the body**, uses atomic Redis/Valkey limits and commits a job in PostgreSQL before waking a CPU coordinator. Job creation is idempotent by the optional, recommended `Idempotency-Key` header. PostgreSQL is the durable source of truth: job state, admission caps, encrypted prompts/reference audio, encrypted completed WAV and metadata. Worker classes are independently scaled to zero when idle; **the gateway has no GPU or model Volume**. Each model's options are validated against an independently published JSON Schema.

State machine: `queued` → `running` → `completed` or `indeterminate`; an operator may close a confirmed-stopped job as `failed`. An uncertain GPU outcome is **never** automatically retried and continues to reserve that model's execution slot until an operator confirms it has stopped. A CPU scheduler can safely wake only still-queued jobs. No exactly-once inference guarantees are claimed across remote GPU failures. See [Architecture](docs/ARCHITECTURE.md).

## HTTP endpoints

| Method | Path | Purpose |
| --- | --- | --- |
| `GET` | `/` | Static bilingual EN/VI landing page (`/?lang=vi`), no GPU activation |
| `GET` | `/v1/health` | Minimal public CPU liveness (never a GPU readiness probe) |
| `GET` | `/v1/models` | Public list with individual JSON Schema controls |
| `GET` | `/v1/models/{model_id}` | Capabilities, license and validated per-model options (Bearer) |
| `POST` | `/v1/audio/jobs` | Durable asynchronous enqueue, optional idempotency key, HTTP 202 |
| `GET` | `/v1/audio/jobs/{job_id}` | Owner-scoped timing, usage, safe lifecycle diagnostics and WAV metadata |
| `GET` | `/v1/audio/jobs/{job_id}/audio` | Authenticated WAV download after completion |
| `GET` | `/v1/ops/metrics` | Owner-only aggregate DB state counts |

The public `/` landing page serves bilingual, self-contained HTML/CSS. It never opens a GPU, loads remote assets or reads deployment secrets. The language switch is `/?lang=vi` or `/?lang=en`; health and the model catalog are public; inference stays Bearer-protected. Job responses retain `inference_ms` and include owner-scoped `timing`, `usage`, redacted `diagnostics`, and `audio_quality` (RMS/peak dBFS and near-clipping sample counts). Quality warnings never discard a valid WAV or modify its waveform. Unsupported token counts and model-load timing are `null`, not estimates. See [API reference](docs/API.md).

Example VoxCPM2 job body:

```json
{
  "model": "voxcpm2",
  "input": "Welcome to our podcast.",
  "model_config": {
    "voice_description": "Warm, clear narrator",
    "gender": "female", "age": "adult", "emotion": "cheerful",
    "pace": "slow", "cfg_value": 2.0, "inference_timesteps": 10
  }
}
```

The API also supports authorized reference PCM WAV in `reference_audio_base64` with `reference_consent: true`. This **self-reported flag is not proof of consent**; the deployment operator must independently implement appropriate controls. Unsupported model options return 422 before GPU inference. Audio outputs are Fernet encrypted in PostgreSQL and completed and operator-confirmed failed jobs are purged after a configurable retention period; queued, running and indeterminate jobs are retained for processing or reconciliation. See [API](docs/API.md).

## Deploy to your Modal workspace

Clone the repository, enter its root directory and create/activate the Python virtual environment as in the CPU quick start. You do not need to start the CPU mock.

**Minimal path:** Install Modal, select your workspace/environment, create the four required Secrets (hashed API tokens, PostgreSQL + Fernet key, TLS Redis, Hugging Face read token), and migrate your database once. The [deployment guide](docs/DEPLOYMENT.md) explains how to generate and configure your own secret values and apply the migration.

**Example deployment with two selected models (MOSS and VoxCPM2):**

```bash
python -m pip install -e '.[modal,dev]'
modal setup
export MODAL_ENVIRONMENT="your-modal-environment"
# After configuring Secrets and migrating PostgreSQL, download chosen weights:
# Verify checkpoint access before downloading weights (see the deployment guide).
modal run --env "$MODAL_ENVIRONMENT" modal_checkpoint_app.py::check_hugging_face_model_access --model-id moss-tts-v1.5
modal run --env "$MODAL_ENVIRONMENT" modal_checkpoint_app.py::check_hugging_face_model_access --model-id voxcpm2

modal run --env "$MODAL_ENVIRONMENT" modal_checkpoint_app.py::download_moss_tts_model
modal run --env "$MODAL_ENVIRONMENT" modal_checkpoint_app.py::download_moss_audio_tokenizer
modal run --env "$MODAL_ENVIRONMENT" modal_checkpoint_app.py::download_voxcpm2_model

# Optional subset of two models; this overrides the default three-model catalog.
TEXT_TO_SPEECH_ENABLED_MODELS=moss-tts-v1.5,voxcpm2 \
  modal deploy --env "$MODAL_ENVIRONMENT" modal_app.py
```

By default **all three catalog models are selected**. Override `TEXT_TO_SPEECH_ENABLED_MODELS` to select a subset or set it to an empty string to disable all models. Discover supported per-request settings and defaults with public `GET /v1/models` before choosing `model` and `model_config`. Workers verify checkpoint integrity at startup.

Each worker accepts an optional GPU selector: `MOSS_TTS_GPU_TYPE`, `HIGGS_TTS_3_GPU_TYPE`, or `VOXCPM2_GPU_TYPE`. All default to `L40S` when unset. Set them before deployment; validate runtime compatibility and memory before selecting another GPU. See [GPU configuration](docs/NAMING_CONVENTIONS.md#3-gpu-worker-configuration).

**Higgs deployment and licensing.** Deployment requires an immutable SGLang OCI image reference verified by the operator. The [Boson license](MODEL_LICENSES.md) permits eligible private research and benchmarking subject to the license terms. Commercial model use and third-party hosted inference require separate rights.

Authenticated HTTPS WAV synthesis has been demonstrated for all three models on L40S in individually validated configurations. Higgs uses eager mode without CUDA Graph. The optional `TEXT_TO_SPEECH_SGLANG_OMNI_STARTUP_ARGS` passes upstream CLI options to the Higgs worker; when unset, SGLang defaults remain unchanged. See [verification and scope](docs/RELEASE_EVIDENCE.md) and validate your own deployment.

For all three models, follow the [full deployment guide](docs/DEPLOYMENT.md), including the separate Higgs checkpoint download after confirming usage rights.

## Generate your first audio after deployment

Complete the [deployment guide](docs/DEPLOYMENT.md), then open the [bilingual API demo notebook](notebooks/tts_api_demo.ipynb) on a CPU runtime with internet access as needed. The local CPU mock generates silence, not speech.

1. **Connect:** provide your own HTTPS gateway URL and raw Bearer token through environment variables or Kaggle Secrets: `TEXT_TO_SPEECH_API_BASE_URL` and `TEXT_TO_SPEECH_API_BEARER_TOKEN`. Interactive sessions prompt for missing required settings (token entry is hidden). Kaggle API/Batch and other non-interactive runs must provide them in advance; missing settings stop execution without prompting. Never publish credentials in notebook source or output.
2. **Dry run:** edit only the first code cell, Demo Configuration. Keep `DEMO_MODE = "quick"`, `SELECTED_MODELS = "all"` and `CONFIRM_PAID_INFERENCE = False`, then Run All. The notebook discovers enabled models, checks authentication with a protected GET and previews the plan without submitting jobs.
3. **Listen:** if you accept the GPU costs, set `CONFIRM_PAID_INFERENCE = True` in that cell and Run All. Quick mode submits one job per selected enabled model (three if all are enabled). Completed WAVs, results and available API measurements appear in the notebook.

### More notebook modes and recovery

| Demo mode | Jobs with all three models enabled |
| --- | ---: |
| discovery | 0 |
| single | 1 |
| quick (recommended first) | 3 |
| multilingual | 18 |
| full | 24 |
| classic | 9 |

Discovery works without credentials for public catalog access. Full includes six common prompts and two targeted experiments per model; classic uses three custom texts. No widgets or interactive forms are needed. Optional private export saves WAV, JSON and CSV locally.

Larger runs may reach the default quota of 12 new jobs per client per 300 seconds. For a confirmed gateway job-rate rejection only, the notebook waits within `MAX_ADMISSION_WAIT_SECONDS` (default 300; at most two retries per job) using the original key. After an interruption, retain the original connection, payload and run identity; known jobs can be read without POST. Do not resubmit an uncertain outcome or change the generation to bypass quotas. See [API errors and recovery](docs/API.md), [operations](docs/OPERATIONS.md) and the notebook's recovery instructions for `RETRY_UNCERTAIN_ADMISSION` and generation controls. Partial results remain in the kernel. Enabled models are not proof of GPU readiness; language and voice experiments are not quality certifications.

## Audio verification and how to listen

The notebook has also demonstrated Quick (3/3 jobs) and Multilingual (18/18 jobs) synthesis with all 21 embedded WAV instances verified. Interactive and Kaggle Batch dry runs validate connection and planning without submitting paid jobs; missing required credentials stop background execution without prompting. Full measurement tables and input texts are in the [verification guide](docs/RELEASE_EVIDENCE.md).

| Model | Accepted WAV (mono PCM16) | GPU configuration |
| --- | --- | --- |
| MOSS-TTS-v1.5 | 12.24 s · 24 kHz | L40S |
| VoxCPM2 | 3.04 s · 48 kHz | L40S |
| Higgs TTS 3 | 3.88 s · 24 kHz | L40S · eager mode |

The authenticated MOSS/VoxCPM2 configuration passed 19/19 API checks; the separate Higgs HTTPS test includes timing ratios, and both Higgs WAVs have verified SHA-256 and signal measurements. See [the detailed measured results and WAV integrity](docs/RELEASE_EVIDENCE.md) for the separate scopes and unavailable measurements. These WAV examples demonstrate synthesis in validated configurations, not a quality ranking or certification of the current release snapshot. To listen to real speech, use your own authorized HTTPS gateway and the selected Run All mode in the [notebook](notebooks/tts_api_demo.ipynb); new submissions may incur GPU charges. The CPU mock produces silence.

## Security and operations

The production gateway requires PostgreSQL, TLS-enabled Redis/Valkey, and Modal Secrets. Reference-voice requests are rejected before admission by default. Operators must enable the feature and grant access per client through the [reference cloning settings](docs/DEPLOYMENT.md), then verify speaker permission separately. See [Security](docs/SECURITY.md) for encrypted storage and quotas, and [Operations](docs/OPERATIONS.md) for reconciling uncertain jobs and managing costs.

## Documentation

[Engineering guide index](docs/README.md) · [API](docs/API.md) · [Deployment](docs/DEPLOYMENT.md) · [Model licenses](MODEL_LICENSES.md) · [Contributing](.github/CONTRIBUTING.md) · [Code of conduct](.github/CODE_OF_CONDUCT.md)
