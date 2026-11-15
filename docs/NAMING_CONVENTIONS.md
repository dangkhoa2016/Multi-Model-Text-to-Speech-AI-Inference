# Naming conventions for contributors

> 🌐 Language / Ngôn ngữ: **English** | [Tiếng Việt](NAMING_CONVENTIONS.vi.md)

## 1. Naming principles

Use meaningful, searchable English identifiers that describe the resource, its purpose and its scope. Prefer clarity over unnecessary abbreviations. Keep official model names and established technical terms unchanged.

## 2. Environment variables

Use uppercase snake case for environment variables. The following table explains the naming families used by the project; it is not a complete configuration reference.

| Naming family | Example | Scope |
| --- | --- | --- |
| `TEXT_TO_SPEECH_*` | `TEXT_TO_SPEECH_POSTGRESQL_DATABASE_URL` | Project settings, including gateway, persistence, security and model configuration |
| `MOSS_TTS_GPU_TYPE` | `MOSS_TTS_GPU_TYPE=L40S` | MOSS-TTS GPU worker |
| `HIGGS_TTS_3_GPU_TYPE` | `HIGGS_TTS_3_GPU_TYPE=L40S` | Higgs TTS 3 GPU worker |
| `VOXCPM2_GPU_TYPE` | `VOXCPM2_GPU_TYPE=L40S` | VoxCPM2 GPU worker |
| Hugging Face authentication | `HUGGING_FACE_READ_TOKEN`, `HF_TOKEN` | CPU-only checkpoint access |

Prefer the `TEXT_TO_SPEECH_` prefix for new project-owned settings. The three GPU selectors are existing model-specific setting names and are intentionally documented as they are accepted by the application. Do not assume that adding a project prefix to an existing setting creates a supported alias. Preserve upstream environment variable names when integrating an external runtime.

See [the environment template](../.env.example) and [deployment guide](DEPLOYMENT.md) for configuration values and usage.

## 3. GPU worker configuration

Each model has an independent GPU selector in [modal_app.py](../modal_app.py). Modal uses the selected GPU type for the corresponding worker when the application is deployed.

| Model | Environment variable | Default |
| --- | --- | --- |
| MOSS-TTS-v1.5 | `MOSS_TTS_GPU_TYPE` | `L40S` |
| Higgs TTS 3 | `HIGGS_TTS_3_GPU_TYPE` | `L40S` |
| VoxCPM2 | `VOXCPM2_GPU_TYPE` | `L40S` |

These settings are optional: an unset selector defaults to `L40S`. They allow independent resource allocation without changing Python code. They do not enable models, select the GPU for the notebook, or allocate a GPU to the CPU gateway. An alternative GPU must be validated for memory capacity and runtime compatibility; a configurable selector does not certify every GPU type. Apply changes through deployment, not through an inference request.

## 4. Python identifiers

| Identifier | Convention | Example |
| --- | --- | --- |
| Class | PascalCase; retain meaningful model names | `MossTtsWorker`, `HiggsTts3Worker`, `VoxCPM2Worker` |
| Function | snake_case with a descriptive action | `download_voxcpm2_model` |
| Variable | snake_case with a descriptive purpose | `selected_model_id` |
| Constant | UPPER_SNAKE_CASE | `MODAL_APPLICATION_NAME` |
| Internal helper | Leading underscore and snake_case | `_tr` |

## 5. Modal resources

Use descriptive lowercase kebab-case names with the `text-to-speech-` prefix for project-owned Modal resources.

| Resource | Example |
| --- | --- |
| Application | `text-to-speech-ai-inference` |
| Secret | `text-to-speech-job-database` |
| Model weights Volume | `text-to-speech-higgs-tts-3-model-weights` |
| Checkpoint preparation application | `text-to-speech-checkpoint-preparation` |

Name resources by their purpose and access boundary. Distinguish checkpoint weights, tokenizer assets, job storage and audio artifacts. Resource names identify external objects; a rename is not merely a cosmetic code change.

## 6. Model identifiers and API fields

Preserve official checkpoint names and public API model IDs as distinct identifiers.

| Official checkpoint | API model ID |
| --- | --- |
| `OpenMOSS-Team/MOSS-TTS-v1.5` | `moss-tts-v1.5` |
| `bosonai/higgs-tts-3-4b` | `higgs-tts-3` |
| `openbmb/VoxCPM2` | `voxcpm2` |

Preserve public fields such as `model_config` and upstream inference parameters such as `top_p`, `cfg_value` and `max_new_tokens`. Do not invent aliases for these identifiers. CPU, GPU, API, HTTPS, JSON, WAV, Redis, SHA-256 and TTS are conventional technical abbreviations; explain them where useful. See [API reference](API.md).

## 7. Security and credential naming

Use descriptive names for separate Modal Secrets: `text-to-speech-api-authentication`, `text-to-speech-job-database`, `text-to-speech-rate-limiting` and `text-to-speech-hugging-face-authentication`. Use placeholders in examples, never real credentials. The CPU-only checkpoint functions accept `HUGGING_FACE_READ_TOKEN` or `HF_TOKEN`; the former takes precedence when both are set. Never share the Hugging Face token with the gateway or GPU workers. See [security guide](SECURITY.md) and [deployment guide](DEPLOYMENT.md).

## 8. Configuration compatibility

Treat public setting names, API identifiers and Modal resource names as compatibility contracts. When a change is necessary, update the applicable code, environment template, bilingual documentation, notebook, tests and CI together. Renaming a Modal Volume or Secret does not migrate its data or permissions automatically. Plan and verify migration and access before removing an existing resource.

## 9. Contributor checklist

- Use meaningful names consistent with the relevant naming family.
- Confirm that documented settings are actually consumed by the code.
- Preserve public identifiers and official upstream names unless a compatibility change is intentional.
- Keep English and Vietnamese documentation and message catalogs consistent.
- Validate configuration changes and update relevant tests and checksums.
- Never include real credentials or private operational data in examples.
