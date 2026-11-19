# Practical TTS examples

**English** | [Tiếng Việt](EXAMPLES.vi.md)

Use the [notebook guide](NOTEBOOK.md) to connect to a gateway. All snippets below are **edits to the first configuration cell**, not extra code cells. Keep all other defaults for a fresh run. These examples preview requests; they do not authorize paid inference.

## 1. Compare models on the same text

```python
DEMO_MODE = "quick"
SELECTED_MODELS = "all"
CONFIRM_PAID_INFERENCE = False
```

Run All to preview one shared prompt per enabled model. This is a useful starting point for listening comparisons. If all three models are enabled, the plan has three jobs.

## 2. Read a custom announcement

```python
DEMO_MODE = "single"
SELECTED_MODELS = ["voxcpm2"]
SINGLE_TEXT = "The library will close at six this evening."
SINGLE_MODEL_OPTIONS = {
    "gender": "female",
    "age": "young",
    "emotion": "cheerful",
}
CONFIRM_PAID_INFERENCE = False
```

The notebook validates the request against the model schema before submission. Voice attributes are best-effort controls, not guaranteed acoustic properties.

## 3. Compare multilingual speech

```python
DEMO_MODE = "multilingual"
SELECTED_MODELS = ["moss-tts-v1.5", "voxcpm2"]
EXPORT_RESULTS = True
CONFIRM_PAID_INFERENCE = False
```

Preview six shared prompts for each selected enabled model (12 jobs when both are enabled). Export is local and private; a dry run does not create WAVs. Check the plan, model terms and costs before explicitly enabling paid inference. Do not reuse these settings to restart an interrupted run.

## Integrate from an application

Start with the [CPU-only HTTP walkthrough](../README.md#local-cpu-only-quick-start) to learn job submission, status polling and WAV download without a GPU. The mock produces silence. For real speech, use your authorized HTTPS gateway and client token, inspect each model schema, submit with an idempotency key and keep that key for the same logical request. Use GET for status and audio. See the [API reference](API.md) for exact request fields, authentication, error handling and retention.

Model terms and speaker consent apply separately from the MIT source license; see [model licenses](../MODEL_LICENSES.md).
