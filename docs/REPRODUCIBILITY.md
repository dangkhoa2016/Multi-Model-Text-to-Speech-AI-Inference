# Reproducibility

> 🌐 Language / Ngôn ngữ: **English** | [Tiếng Việt](REPRODUCIBILITY.vi.md)

## Record a reproducible experiment

For each authorized GPU acceptance, retain the source commit, model/checkpoint revision, dependency lock and runtime image digest, CUDA version, GPU type, input language/text (only when permitted), request options, queue/inference/worker/total timing, WAV duration/format/size and SHA-256. Record missing measurements as unavailable. Keep credentials, private prompts and reference audio out of public artifacts. A WAV hash verifies byte identity, not deterministic generation.

## Verify source and runtime integrity

Generated MOSS and VoxCPM2 dependencies are distributed as XZ-compressed binary lock archives. The runtime verifier restores byte-identical original requirement text and checks its original SHA-256 before Modal or uv may use it. Per-wheel hashes are required; corruption causes safe refusal.

From the repository root with the development environment prepared as in [testing](TESTING.md):

```bash
git rev-parse HEAD
python scripts/verify_source_checksums.py --check
python -m pytest -q
```

CPU CI does not validate GPU inference. Use the [deployment guide](DEPLOYMENT.md) for separately authorized GPU acceptance and [release evidence](RELEASE_EVIDENCE.md) for the scope of measured results. Do not automatically retry indeterminate GPU requests.
