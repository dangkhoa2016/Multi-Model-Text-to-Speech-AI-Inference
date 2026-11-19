# Notebook guide

**English** | [Tiếng Việt](NOTEBOOK.vi.md)

The CPU notebook calls your gateway; edit only the first configuration cell. Modes discovery/single/quick/multilingual/full/classic plan 0/1/3/18/24/9 jobs with all three models enabled. Mock audio is silence.

Pure GET-only recovery: known job mapping, empty new-stage list, paid confirmation False. Explicit continuation may POST only confirmed-unsubmitted stages, with original run ID/scope, paid confirmation and export; keep uncertain retry False. The local journal is not an exactly-once guarantee.

## Run the notebook

- **Kaggle:** import the repository notebook into a private CPU session, enable Internet, create the two gateway Secrets and grant access.
- **Colab:** upload the notebook, select CPU and use the interactive prompts for missing URL and token. Do not save credentials in source.
- **Local Jupyter:** from the repository root, activate a Python 3.11–3.13 virtual environment, then run:

```bash
python -m pip install -e '.[notebook]' jupyterlab
jupyter lab notebooks/tts_api_demo.ipynb
```

Use a local CPU mock or an authorized HTTPS gateway. The mock needs a separate terminal running `python scripts/local_demo.py` after the [CPU quick start](../README.md#local-cpu-only-quick-start). Its WAVs contain silence, not synthesized speech. With a real gateway, a dry run is the safe first step.

See [practical examples](EXAMPLES.md) for single-text and model-comparison configurations.

## Configuration / Cấu hình

### English

Edit only the first configuration cell. Invalid values stop execution. Set the private gateway URL and token in environment variables or Kaggle Secrets named `TEXT_TO_SPEECH_API_BASE_URL` and `TEXT_TO_SPEECH_API_BEARER_TOKEN`. Interactive sessions prompt for missing settings; background runs require them in advance. Do not save credentials in a public notebook.

Quick previews one prompt per enabled model. Settings in the first configuration cell (Python values):

| Configuration variable | Type | Default | Example |
| --- | --- | --- | --- |
| `DEMO_MODE` | `enum` | `quick` | `full` |
| `DISPLAY_LANGUAGE` | `enum` | `en` | `vi` |
| `SELECTED_MODELS` | `string / Python list` | `all` | `["voxcpm2"]` |
| `CONFIRM_PAID_INFERENCE` | `boolean` | `False` | `True` |
| `EXPORT_RESULTS` | `boolean` | `False` | `True` |
| `INSTALL_DEPENDENCIES` | `boolean` | `False` | `True` |
| `PREVIEW_PRIVATE_INPUTS` | `boolean` | `False` | `True` |
| `SINGLE_TEXT` | `string` | `built-in` | `Hello!` |
| `SINGLE_MODEL_OPTIONS` | `dict / None` | `None` | `{}` |
| `CLASSIC_TEXTS` | `Python list` | `3 built-in texts` | `["Hello!", "Good morning!", "Welcome!"]` |
| `SHOWCASE_OPTIONS` | `dict` | `{}` | `{}` |
| `FULL_SCHEMA_MODEL_ID` | `string` | `""` | `voxcpm2` |
| `MAX_ADMISSION_WAIT_SECONDS` | `integer` | `300` | `0–300` |
| `POLL_TIMEOUT_SECONDS` | `integer` | `1200` | `1800` |
| `POLL_INTERVAL_SECONDS` | `integer` | `5` | `10` |
| `REQUEST_GENERATION` | `integer` | `1` | `1` |
| `SHOWCASE_GENERATION` | `integer` | `1` | `1` |
| `SHOWCASE_RUN_ID` | `string` | `auto` | `auto` |
| `SHOWCASE_RESTORED_SCOPE` | `string` | `""` | `private scope` |
| `SHOWCASE_RECOVERED_JOB_IDS` | `dict` | `{}` | `{}` |
| `SHOWCASE_CONFIRMED_UNSUBMITTED_STAGES` | `Python list` | `[]` | `["voxcpm2:2"]` |
| `RETRY_UNCERTAIN_ADMISSION` | `boolean` | `False` | `False` |
| `RESUME_EXISTING_JOB_ID` | `string` | `""` | `private job ID` |
| `RESTORED_REQUEST_ID` | `string` | `""` | `private request ID` |
| `RESTORED_REQUEST_SCOPE` | `string` | `""` | `private scope` |

Full example: set DEMO_MODE="full", SELECTED_MODELS="all", EXPORT_RESULTS=True; keep CONFIRM_PAID_INFERENCE=False for the preview.

Keep paid confirmation False for the first Run All; review the plan, then set True only if you accept costs. Reset it to False after the run. Leave uncertain-admission retry False unless explicitly retrying the original key after reconciliation.

Keep `PREVIEW_PRIVATE_INPUTS=False` unless you explicitly want full input and options printed in the preview. Saved notebook outputs may contain private data. After confirmed inference, the listening gallery displays inputs and options; do not publish those outputs. MAX_ADMISSION_WAIT_SECONDS limits automatic waits for explicit gateway job-quota rejections; other uncertain admissions require reconciliation.

A polling timeout is a client-side wait limit, not evidence that the GPU stopped. Recover acknowledged jobs using GET; do not create a new run solely because polling timed out. Abrupt kernel loss can destroy in-memory recovery state; preserve private run identity and acknowledgements separately.

Review the effective configuration before submission. Only the first cell controls paid inference and mode.

#### Expected result

The chosen settings apply to the entire run. No interactive forms or widgets are required.

Legacy run-setting environment variables and Secrets are ignored. Move recovery values into this cell before resuming; keep the notebook and its outputs private.

Explicit continuation: provide the original run ID and exact scope, known job mapping, a nonempty list of stages independently confirmed never submitted, paid confirmation and export. Keep uncertain retry False. Known jobs are read first; omitted stages are not submitted. Preserve the private .tts-continuation-journal directory across kernel restarts; a missing journal on another machine is not evidence that a stage was never submitted. Do not publish the mapping or journal.

## Recover after an interruption

A local timeout is not a failed server job. For a known batch job, set its stage-to-job mapping in SHOWCASE_RECOVERED_JOB_IDS, leave SHOWCASE_CONFIRMED_UNSUBMITTED_STAGES empty and CONFIRM_PAID_INFERENCE=False. Preserve the matching mode and selected models. For a single known job use RESUME_EXISTING_JOB_ID with paid confirmation disabled. Read the status rather than submitting again.

Explicit continuation is different: it can submit selected new stages. Only proceed with the original run identity, exact scope, known-job mapping and independently confirmed unsubmitted stages. It requires export and explicit paid confirmation. Preserve the journal and private recovery snapshot. See [Operations](OPERATIONS.md) before retrying an uncertain admission.

The default polling timeout is 1,200 seconds per job. The default 300-second admission-wait limit applies only to explicit job-quota rejection (at most two retries with the original key); it does not authorize retrying an unknown GPU outcome.
