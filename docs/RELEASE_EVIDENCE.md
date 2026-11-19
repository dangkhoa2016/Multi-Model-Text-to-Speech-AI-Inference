# Release evidence and limitations

> 🌐 Language / Ngôn ngữ: **English** | [Tiếng Việt](RELEASE_EVIDENCE.vi.md)

The earlier source SHA 0d4f5a3d932b8acaceb2ded29a41fcc63fd5a977 passed Python 3.11, 3.12, 3.13 and PostgreSQL 16 / Redis 7 in [GitHub Actions run 44481659149](https://github.com/dangkhoa2016/Multi-Model-Text-to-Speech-AI-Inference/actions/runs/44481659149).

The earlier controlled MOSS-TTS-v1.5 GPU canary used deployed source SHA b2f97b6869ff6c4cf74e64e165dc93b047310ef4, completed one authenticated HTTPS job, and returned a 24 kHz mono PCM16 WAV of 464,684 bytes (9.68 seconds). WAV SHA-256: f30497bb3d54545abd99cada06d55a603794ebfb74a62e145de0654f4f94acce.

VoxCPM2 had isolated GPU WAV acceptance; Higgs TTS 3 was disabled. The earlier MOSS deployment was stopped after the demo.

The rewritten compressed-lock source was not part of the earlier MOSS deployment. This statement concerns that historical canary only; later MOSS/Vox GPU evidence is below. CPU tests and exact lock reconstruction alone do not prove GPU inference. No multi-replica, HA or always-on API claims are made. Internal credentials, WAV and evidence archives remain outside GitHub Release.

See [testing](TESTING.md), [licenses](../MODEL_LICENSES.md).


## MOSS-TTS-v1.5 and VoxCPM2 HTTPS GPU acceptance — 21 November 2026

The 21 November 2026 acceptance report records the reviewed source snapshot f438860898f996b3013687c050f32ec7bb03502d. The isolated canary's modal_app.py matches that snapshot except for the application name and authentication Secret reference; this equivalence was verified by direct file comparison. The operator selected MOSS-TTS-v1.5 and VoxCPM2 through TEXT_TO_SPEECH_ENABLED_MODELS. Higgs was disabled. Manual GPU_ACCEPTED/CODEC_READY flags were not required.

- **VoxCPM2:** authenticated HTTPS -> CPU gateway -> L40S GPU -> WAV, mono 48,000 Hz, 3.04 seconds, 291,884 bytes. SHA-256: 8e3cb530aef6b8108cdf7508c1f68576c23f4b84efebf74566028ab9edbda9ac.
- **MOSS-TTS-v1.5:** authenticated HTTPS -> CPU gateway -> L40S GPU -> WAV, mono 24,000 Hz, 12.24 seconds, 587,564 bytes. SHA-256: 37c0b21b782040ce34efd8e8f1611d2bd61998411ee444f33de6303aec5743cf.
- **Final API acceptance: 19/19 aggregate checks PASS across two separate jobs in one canary** for completed job states, authenticated WAV downloads, WAV hashes and metadata, replay with HTTP 202 reused, conflicting payload with HTTP 409, owner/client isolation, and rejected disabled Higgs with HTTP 503.
- [GitHub Actions run 44866848762 on main](https://github.com/dangkhoa2016/Multi-Model-Text-to-Speech-AI-Inference/actions/runs/44866848762): Python 3.11/3.12/3.13 and PostgreSQL 16/Redis 7 integration PASS. CPU tests: 225 passed, 3 skipped. Source checksums: 113 verified.
- Canary stopped, **0 running tasks**. WAV, JSON and report evidence were archived separately from the repository (verified archive SHA-256: 767378a5e0856b87f94f3f8194f973ecba2d0913ebd1785ccecc82982fcbdda2).

**Limitations:** These are bounded results for two models in the tested 21 November MOSS/Vox canary configuration, not guarantees for every operator, GPU, option, throughput or multi-replica deployment. At the time, Higgs hosted inference was unverified and separately licensed; the later, independently scoped private HTTPS E2E result is documented below. Subsequent documentation, CI and Higgs deployment-validation ordering changes do not constitute another GPU canary. The later validation-order change is covered by CPU regression tests only.

## Higgs TTS 3 standalone GPU inference — 22 November 2026

A separate private Modal L40S inference run used an audited immutable
SGLang-Omni OCI image, pinned source, and an existing Higgs checkpoint Volume.
CUDA, checkpoint integrity, server health and a one-shot WAV inference passed.
The verified output was **4.32 seconds, 24 kHz, mono PCM16, 207,404 bytes**,
SHA-256: `71a9dcb3fd8f3511a74e4cd5cfb797accca0105beb8b947e9e083d099547e143`.
The WAV was confirmed from the retained artifact, without new GPU allocation.

This evidence confirms WAV generation using the tested isolated runtime.
It does **not** claim authenticated HTTPS gateway E2E acceptance for Higgs,
or GPU throughput results. Evaluating voice quality or voice cloning
consistency is outside this project's acceptance scope; users choose
their own model settings.

## Higgs TTS 3 authenticated HTTPS E2E — 22 November 2026

An isolated private Modal L40S canary used source checkout
`4d6baf2b943caf34af42c6d15fbb4d5e2e18ac2a`, with canary-only
app name, ephemeral hash-only authentication and operator-selected startup
argument pass-through. Existing checkpoint Volumes, PostgreSQL and Redis
were reused. The main repository and production app were not changed.

- HTTPS: landing/health 200; unauthorized model catalog and WAV GET 401;
  authorized catalog and WAV GET 200. Only Higgs TTS 3 enabled.
- Inference: POST 202, then completed job
  `570c1168e0834ba49f85b1210c75943e`.
  The real GPU command included `--tts_engine.engine.disable_cuda_graph true`.
- Timing: queue wait 4,573 ms; worker wall 145,346 ms; inference
  38,070 ms; total 150,087 ms (not a pure model-latency benchmark).
- WAV: 24 kHz mono PCM16, 3.88 seconds, 186,284 bytes; SHA-256
  `5b672c5916f48cbe9151b23c18acb1527d1fda1d2ccb116f9ae76e1926633032`.
- Idempotency replay: HTTP 202, reused=true and identical job ID.
- A previous default CUDA Graph canary was stopped during long capture
  (5/12 batches after over six minutes), without accepted WAV. After
  confirming GPU shutdown, the indeterminate job was manually closed as
  failed; there was no automatic inference retry.
- Cleanup: canary stopped, zero active containers. Test token deleted;
  report and WAV kept privately outside Git.

**Scope:** Higgs HTTPS E2E passed with operator-selected eager mode.
This does not validate CUDA Graph default startup, throughput or subjective
voice/cloning quality. The later repository change enabling the same startup
option is CPU-tested, not itself a new GPU deployment.

## Identify the source version

**Provenance and dates:** This repository preserves the original Git author/committer timestamps, including documentation commits dated 19 November 2026 that were subsequently updated with acceptance records from 21–22 November. Those commit timestamps do **not** date the GPU experiments or prove when this evidence was created. Use the dated canary reports, recorded source checkouts, WAV SHA-256 values and CI run IDs to establish evidence provenance.

Use the README and `notebooks/tts_api_demo.ipynb` from the source version you plan to run.

| Source | How to identify it |
| --- | --- |
| Release `v1.0.0` | Run `git rev-parse 'v1.0.0^{commit}'`. Use the README and notebook from that tag. The GitHub Release and annotated tag record the release commit. |
| `main` or another checkout | Run `git rev-parse HEAD`. Follow the README and open the notebook in that checkout. |
| GPU acceptance | Use the dated canary source and configuration above, including `f438860898f996b3013687c050f32ec7bb03502d` for MOSS/Vox and `4d6baf2b943caf34af42c6d15fbb4d5e2e18ac2a` for Higgs HTTPS E2E. |

Verify your clone's release ref with `git rev-parse 'v1.0.0^{commit}'`. The release tag previously pointed to `cc431401081314590eaf79ce81b414988ed15003`. Historical canary commits may be absent from rewritten Git history. Compare your source and configuration with the recorded canary before citing its results. GitHub Release and Actions links may require repository access. The operator holds the WAVs and supporting archive.

**CI provider:** Current CI configuration uses CircleCI. GitHub Actions links above are historical evidence for their recorded source snapshots, not CircleCI results. Verify a CircleCI run on the current release separately.
