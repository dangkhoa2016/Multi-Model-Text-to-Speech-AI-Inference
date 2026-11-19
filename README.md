# Multi-Model Text-to-Speech AI Inference

🌐 Language / Ngôn ngữ: **English** | [Tiếng Việt](README.vi.md)

[![CI provider: CircleCI](https://img.shields.io/badge/CI-CircleCI-343434?logo=circleci)](https://github.com/dangkhoa2016/Multi-Model-Text-to-Speech-AI-Inference/commits/main/)

[![Source License: MIT](https://img.shields.io/badge/Source%20License-MIT-green.svg)](LICENSE) [![Version](https://img.shields.io/badge/version-1.0.0-blue.svg)](pyproject.toml) [![Python](https://img.shields.io/badge/Python-3.11--3.13-blue.svg)](pyproject.toml)
[![Release](https://img.shields.io/badge/GitHub-release%20v1.0.0-blue)](https://github.com/dangkhoa2016/Multi-Model-Text-to-Speech-AI-Inference/releases/tag/v1.0.0) [![FastAPI](https://img.shields.io/badge/API-FastAPI-009688)](docs/API.md) [![Modal](https://img.shields.io/badge/Deploy-Modal-111827)](docs/DEPLOYMENT.md)

**A self-hosted, multi-model text-to-speech API for Modal.** Generate speech, compare models and integrate TTS into your applications through one API. Independent GPU workers, asynchronous jobs and security controls support reproducible experiments in your own workspace. This repository provides source code and deployment guidance, not a hosted TTS service.

[Run the CPU demo](#local-cpu-only-quick-start) · [Open the notebook](notebooks/tts_api_demo.ipynb) · [Deploy on Modal](#deploy-to-your-modal-workspace) · [Generate your first audio](#generate-your-first-audio-after-deployment) · [Run on Kaggle](#run-on-kaggle) · [Download v1.0.0 notebook](https://raw.githubusercontent.com/dangkhoa2016/Multi-Model-Text-to-Speech-AI-Inference/v1.0.0/notebooks/tts_api_demo.ipynb)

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

## Listen to audio samples

| Collection | Content | Download |
| --- | --- | --- |
| Quick | 3 WAVs, same Vietnamese text | [ZIP](https://github.com/dangkhoa2016/Multi-Model-Text-to-Speech-AI-Inference/releases/download/v1.0.0/tts-benchmark-quick.zip) |
| Multilingual | 18 WAVs, varied languages | [ZIP](https://github.com/dangkhoa2016/Multi-Model-Text-to-Speech-AI-Inference/releases/download/v1.0.0/tts-benchmark-multilingual.zip) |

[SHA-256](https://github.com/dangkhoa2016/Multi-Model-Text-to-Speech-AI-Inference/releases/download/v1.0.0/tts-benchmark-SHA256SUMS.txt) · [Release page](https://github.com/dangkhoa2016/Multi-Model-Text-to-Speech-AI-Inference/releases/tag/v1.0.0). Extract the ZIPs to listen and read the guides. These historical functional samples are not quality rankings or GPU certification for the current commit.

## Choose how to get started

| Goal | Path |
| --- | --- |
| Listen first | Download WAVs; no deployment |
| Learn the API without GPUs | Run the CPU mock below; WAVs are silence |
| Generate real speech | Use an authorized gateway or deploy on Modal; GPU costs may apply |

## Local CPU-only quick start

Python 3.11–3.13, no cloud credentials required. The commands below use **Bash** (Linux/macOS or Windows WSL), not PowerShell syntax. On Windows PowerShell, the virtual environment activation is `.venv\Scripts\Activate.ps1`; run the `JOB_RESPONSE` and `curl` shell-variable examples in Bash (or adapt them for PowerShell). See [Deployment](docs/DEPLOYMENT.md).

```bash
git clone --branch v1.0.0 https://github.com/dangkhoa2016/Multi-Model-Text-to-Speech-AI-Inference.git
cd Multi-Model-Text-to-Speech-AI-Inference
python -m venv .venv
source .venv/bin/activate
python -m pip install -e . 'uvicorn>=0.30,<1'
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

## Run the notebook with an existing gateway

Already have an HTTPS gateway and client Bearer token? Download the [v1.0.0 notebook](https://raw.githubusercontent.com/dangkhoa2016/Multi-Model-Text-to-Speech-AI-Inference/v1.0.0/notebooks/tts_api_demo.ipynb), import it into a private Kaggle notebook, select CPU, enable Internet and grant access to Secrets `TEXT_TO_SPEECH_API_BASE_URL` and `TEXT_TO_SPEECH_API_BEARER_TOKEN`. Run All to preview the default plan without POST. Check effective settings; set `DEMO_MODE="quick"` and `CONFIRM_PAID_INFERENCE=True` in the first configuration cell only when accepting costs.

For local Jupyter (Bash, after preparing the Python environment below):

```bash
export TEXT_TO_SPEECH_API_BASE_URL="https://your-gateway.example"
read -rs -p "Bearer token: " TEXT_TO_SPEECH_API_BEARER_TOKEN; echo
export TEXT_TO_SPEECH_API_BEARER_TOKEN
python -m pip install -e '.[notebook]' jupyterlab
jupyter lab notebooks/tts_api_demo.ipynb
```

See [modes and recovery](#more-notebook-modes-and-recovery). Never place tokens in shell history or public notebooks.

## Generate your first audio after deployment

Use your own deployed gateway or one you are authorized to access. For your first real synthesis:

1. Open the [notebook](notebooks/tts_api_demo.ipynb) and configure the gateway credentials as described above.
2. In the first configuration cell, keep `DEMO_MODE = "quick"` and `CONFIRM_PAID_INFERENCE = False`. Run All to review the plan.
3. If you accept the GPU costs and model terms, set confirmation to `True` in that cell and Run All. Listen to the resulting WAVs and compare the measured timings.

### Run on Kaggle

Use a private CPU notebook with Internet enabled and the two gateway Secrets. No GPU or repository checkout is needed on Kaggle. See the [Notebook guide](docs/NOTEBOOK.md) for local Jupyter, Kaggle, Colab and troubleshooting.

### More notebook modes and recovery

| Mode | Planned jobs with all three models enabled |
| --- | ---: |
| discovery | 0 |
| single | 1 |
| quick | 3 |
| multilingual | 18 |
| full | 24 |
| classic | 9 |

Only the first configuration cell controls run settings. Optional export saves WAV, JSON, CSV and checksums in a private ZIP. If a job times out, recover known jobs using GET rather than submitting again. For explicit continuation, private recovery and polling limits, follow the [Notebook guide](docs/NOTEBOOK.md).

## Architecture

```mermaid
flowchart TB
    Client["Trusted API client"] --> API["Authenticated CPU FastAPI gateway"]
    API --> Rate[("Redis/Valkey: shared rate limits and lockout")]
    API --> DB[("PostgreSQL: encrypted jobs, WAV and audit")]
    API --> Runner["CPU dispatcher"]
    Sweep["Scheduled queue sweep (CPU)"] --> Runner
    Runner --> DB
    Runner --> Moss["MOSS GPU"]
    Runner --> Higgs["Higgs GPU"]
    Runner --> Vox["VoxCPM2 GPU"]
    Moss --- MVol[("MOSS model weights")]
    Moss --- MCodec[("MOSS audio tokenizer")]
    Higgs --- HVol[("Higgs model weights")]
    Vox --- VVol[("VoxCPM2 model weights")]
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
| `GET` | `/v1/audio/jobs/{job_id}` | Client-scoped timing, usage, safe lifecycle diagnostics and WAV metadata |
| `GET` | `/v1/audio/jobs/{job_id}/audio` | Authenticated WAV download after completion |
| `GET` | `/v1/ops/metrics` | Owner-only aggregate DB state counts |

The public `/` landing page serves bilingual, self-contained HTML/CSS. It never opens a GPU, loads remote assets or reads deployment secrets. The language switch is `/?lang=vi` or `/?lang=en`; health and the model catalog are public; inference stays Bearer-protected. Job responses retain `inference_ms` and include client-scoped `timing`, `usage`, redacted `diagnostics`, and `audio_quality` (RMS/peak dBFS and near-clipping sample counts). Quality warnings never discard a valid WAV or modify its waveform. Unsupported token counts and model-load timing are `null`, not estimates. See [API reference](docs/API.md).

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

## Requirements

| Component | CPU mock | Modal deployment |
| --- | --- | --- |
| Python 3.11–3.13 | Yes | Yes |
| Modal and GPU resources | No | Yes |
| PostgreSQL and TLS Redis/Valkey | No | Yes |
| Hugging Face access and checkpoint Volumes | No | Yes |

## Deploy to your Modal workspace

Follow the [deployment guide](docs/DEPLOYMENT.md) to configure Modal, Secrets, PostgreSQL, Redis/Valkey, checkpoints and GPU workers. Select your models and verify GET endpoints before submitting paid jobs. The default GPU is L40S; validate compatibility before changing it. Higgs TTS 3 requires an operator-verified immutable OCI image and is restricted to eligible non-commercial research without separate rights. See [model licenses](MODEL_LICENSES.md).

## Security and operations

The production gateway requires PostgreSQL, TLS-enabled Redis/Valkey, and Modal Secrets. Reference-voice requests are rejected before admission by default. Operators must enable the feature and grant access per client through the [reference cloning settings](docs/DEPLOYMENT.md), then verify speaker permission separately. See [Security](docs/SECURITY.md) for encrypted storage and quotas, and [Operations](docs/OPERATIONS.md) for reconciling uncertain jobs and managing costs.

## Verified capabilities

The historical Quick and Multilingual collections contain 3 and 18 integrity-verified WAVs. See [verification and measurements](docs/RELEASE_EVIDENCE.md) for release-specific CPU/CI results, configuration and limitations. These are functional examples, not speech-quality rankings; inference time excludes some end-to-end latency.

## Documentation

Start with the [Notebook guide](docs/NOTEBOOK.md) and [practical examples](docs/EXAMPLES.md). For integration and deployment details:

[Engineering guide index](docs/README.md) · [API](docs/API.md) · [Deployment](docs/DEPLOYMENT.md) · [Model licenses](MODEL_LICENSES.md) · [Contributing](.github/CONTRIBUTING.md) · [Code of conduct](.github/CODE_OF_CONDUCT.md)
