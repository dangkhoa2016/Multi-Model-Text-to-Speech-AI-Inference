# Release verification and scope

> 🌐 Language / Ngôn ngữ: **English** | [Tiếng Việt](RELEASE_EVIDENCE.vi.md)

This document explains what the project validates, how to reproduce the checks, and which results depend on your deployment.

## GPU inference

Authenticated HTTPS synthesis and WAV retrieval have been demonstrated on Modal L40S for all three models in individually validated configurations. These measurements describe the configurations used for those runs; they do not certify GPU execution on every subsequent source revision or dependency set. Verify the deployed configuration independently before submitting inference jobs.

| Model | Runtime / GPU | Duration | Sample rate | Format | WAV bytes | Result |
| --- | --- | ---: | ---: | --- | ---: | --- |
| MOSS-TTS-v1.5 | Pinned runtime · L40S | 12.24 s | 24,000 Hz | PCM16 mono | 587,564 | PASS |
| VoxCPM2 | Pinned runtime · L40S | 3.04 s | 48,000 Hz | PCM16 mono | 291,884 | PASS |
| Higgs TTS 3 | SGLang-Omni immutable image · L40S · eager | 3.88 s | 24,000 Hz | PCM16 mono | 186,284 | PASS |

### WAV integrity

The WAV files from these individual runs are not public download assets. Recorded SHA-256 values are omitted because readers do not have the corresponding files to independently verify them.


### Additional MOSS WAV sample

A separate authenticated MOSS-TTS-v1.5 synthesis on Modal L40S produced a 9.68-second PCM16 mono WAV at 24,000 Hz (464,684 bytes). This is a separate output, not a repeat of the 12.24-second sample or a latency measurement.

The Higgs HTTPS WAV and the standalone WAV below were rehashed directly from retained artifacts. The MOSS and VoxCPM2 hashes are recorded values; their original WAV files are unavailable for rehashing.

### Higgs TTS 3 timing and standalone inference

The HTTPS run on L40S with eager startup recorded the following timings for the 3.88-second WAV:

| Metric | Value |
| --- | ---: |
| Queue wait | 4,573 ms |
| Worker wall time | 145,346 ms |
| Inference time | 38,070 ms |
| Total time | 150,087 ms |
| Inference real-time factor (RTF) | 9.81 |
| Worker wall RTF | 37.46 |
| End-to-end RTF | 38.68 |

RTF is the respective processing time divided by audio duration; lower values indicate faster processing relative to the output length. Worker wall time includes inference, so these times must not be added together. Total time includes more than model inference. The API computes `usage.realtime_factor` as `timing.inference_ms / (audio_duration_seconds * 1000)` (rounded to four decimal places). For this sample the derived API-equivalent ratio is 9.8119; the worker wall ratio uses 145,346 ms instead, and the end-to-end ratio uses 150,087 ms. These are derived ratios, not additional recorded API fields.

A separate standalone Higgs run on L40S passed CUDA kernel and checkpoint checks and produced a 4.32-second, 24,000 Hz PCM16 mono WAV (207,404 bytes). This is isolated runtime evidence, not another HTTPS gateway test.

### Higgs WAV signal measurements

| Sample | Peak (dBFS) | RMS (dBFS) | Near-clipping samples | Total samples |
| --- | ---: | ---: | ---: | ---: |
| HTTPS | -4.36 | -18.91 | 0 | 93,120 |
| Standalone | -9.38 | -23.44 | 0 | 103,680 |

These values were recomputed from the retained WAVs using [the API WAV analyzer](../tts_inference/wav.py), with 32768 as full scale. The API field `clipped_samples` counts samples at or within one quantization step of the PCM16 endpoints (at least 32766 or at most -32767); both samples have a clipped fraction of zero. Levels are rounded to two decimal places, as in the API. They describe signal amplitude, not perceived loudness, absence of all distortion, or speech quality.

### API acceptance results

The MOSS and VoxCPM2 configuration passed **19/19 API checks**: completed job status, authenticated WAV retrieval, WAV metadata and SHA-256, idempotent replay (HTTP 202, reused), changed payload with the same key (HTTP 409), client/owner isolation, and rejection of a disabled model (HTTP 503). The result applies to that configuration, not to all models or notebook modes.

The separate Higgs HTTPS test also verified authenticated audio retrieval (HTTP 200), unauthenticated audio rejection (HTTP 401), and idempotent replay (HTTP 202, reused, same job ID). These checks are not included in the MOSS/VoxCPM2 count.

Matching input/options and timing records for MOSS and VoxCPM2 are unavailable, as are standalone Higgs timing and peak GPU memory measurements for these samples. Missing measurements are not estimated. Audio duration is not inference latency; these samples are not a controlled performance comparison.

The Higgs configuration uses `--tts_engine.engine.disable_cuda_graph true` through `TEXT_TO_SPEECH_SGLANG_OMNI_STARTUP_ARGS`. Default CUDA Graph startup is not covered by this result. Model-specific licensing requirements apply.

These measurements describe individual synthesis runs and WAV files, not a controlled comparison of latency, throughput or voice quality. GPU results apply only to the validated configurations; they do not certify the current release snapshot, every model option or another deployment. The underlying reports and WAV files are not distributed with the source.

## Kaggle notebook verification

Interactive and Batch dry runs with valid credentials verified protected GET, three enabled models and a three-job plan without POST. Separate Batch runs with a missing URL or missing Bearer token stopped with the corresponding configuration error and no interactive prompt. The missing-credential runs used CPU with Internet disabled.

Two authenticated gateway runs completed 3/3 Quick jobs and 18/18 Multilingual jobs. All 21 embedded WAV instances were verified; they are not 21 distinct WAVs. Both modes used default inference options (model_config = {}). All WAVs are mono PCM16; MOSS and Higgs use 24 kHz and VoxCPM2 uses 48 kHz.

### Input texts

Quick uses example 1; Multilingual uses all six examples for each model.

**1. Natural Vietnamese (148 characters)**

> Xin chào! Hôm nay là một ngày tuyệt vời để bắt đầu một hành trình mới. Hãy cùng nhau khám phá những điều thú vị mà trí tuệ nhân tạo có thể mang lại.

**2. English introduction (157 characters)**

> Welcome to the next generation of artificial intelligence. With just a few lines of code, you can transform ordinary text into natural and expressive speech.

**3. Vietnamese-English code-switching (181 characters)**

> Xin chào các bạn! Today, we're going to explore the power of artificial intelligence. Với công nghệ Text-to-Speech, chúng ta có thể biến văn bản thành giọng nói. Isn't that amazing?

**4. International greeting (92 characters)**

> Hello, everyone! 大家好，欢迎来到人工智能的世界。こんにちは、皆さん。Welcome to our multilingual speech demonstration.

**5. Numbers and technical terms (146 characters)**

> Hệ thống sử dụng FastAPI, PostgreSQL và Redis. Phiên bản 1.0.0 hỗ trợ 3 AI models. Ví dụ giả định: chi phí 12,50 USD, thời gian phản hồi 2,5 giây.

**6. Storytelling (423 characters)**

> Ngày xửa ngày xưa, tại một ngôi làng nhỏ dưới chân núi, có một cậu bé luôn mơ ước khám phá thế giới. Một buổi sáng, khi tia nắng đầu tiên xuyên qua khung cửa sổ, cậu nghe tiếng nhạc kỳ lạ từ khu rừng. Cậu bước ra ngoài, men theo con đường nhỏ và nhìn thấy một chú chim đang đậu trên cành cây. Chú chim khẽ nghiêng đầu, như muốn mời cậu đi cùng. Cậu mỉm cười, quay về lấy chiếc túi nhỏ rồi bắt đầu chuyến phiêu lưu của mình.

The 21 original Quick and Multilingual WAV samples are included in the [v1.0.0 release assets](https://github.com/dangkhoa2016/Multi-Model-Text-to-Speech-AI-Inference/releases/tag/v1.0.0), with matching prompts, timing measurements, bilingual listening guides and SHA-256 checksums. Readers can inspect the audio and verify file integrity independently. The samples are provided for non-commercial research and education under the included NOTICE.txt terms. The tables below report recorded measurements, not controlled rankings of speech quality or inference performance.

### Quick

| Model | Example | Audio (s) | WAV (B) | Inference (ms) | RTF | Queue (ms) | Worker (ms) | E2E (ms) |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| MOSS | 1 | 9.28 | 445484 | 50736 | 5.4672 | 4692 | 176608 | 181540 |
| Higgs | 1 | 8.00 | 384044 | 47306 | 5.9132 | 655 | 227030 | 227894 |
| VoxCPM2 | 1 | 10.56 | 1013804 | 6569 | 0.6221 | 694 | 253474 | 254529 |

| Model | Example | RMS (dBFS) | Peak (dBFS) | Near-clip |
| --- | --- | --- | --- | --- |
| MOSS | 1 | -29.02 | -7.14 | 0 |
| Higgs | 1 | -22.26 | -6.95 | 0 |
| VoxCPM2 | 1 | -18.90 | -0.10 | 0 |

### Multilingual

| Model | Example | Audio (s) | WAV (B) | Inference (ms) | RTF | Queue (ms) | Worker (ms) | E2E (ms) |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| MOSS | 1 | 8.32 | 399404 | 43889 | 5.2751 | 3820 | 155358 | 159382 |
| MOSS | 2 | 10.16 | 487724 | 3871 | 0.3810 | 963 | 3994 | 5165 |
| MOSS | 3 | 13.52 | 649004 | 4881 | 0.3610 | 771 | 4989 | 5991 |
| MOSS | 4 | 8.00 | 384044 | 3208 | 0.4010 | 781 | 3300 | 4268 |
| MOSS | 5 | 14.48 | 695084 | 5290 | 0.3653 | 843 | 5454 | 6545 |
| MOSS | 6 | 29.44 | 1413164 | 9888 | 0.3359 | 752 | 10079 | 11190 |
| Higgs | 1 | 8.00 | 384044 | 48469 | 6.0586 | 812 | 153489 | 154491 |
| Higgs | 2 | 11.64 | 558764 | 7506 | 0.6448 | 987 | 7597 | 8803 |
| Higgs | 3 | 11.56 | 554924 | 7525 | 0.6510 | 803 | 7618 | 8636 |
| Higgs | 4 | 11.88 | 570284 | 7672 | 0.6458 | 777 | 7752 | 8744 |
| Higgs | 5 | 13.84 | 664364 | 8711 | 0.6294 | 849 | 8808 | 9904 |
| Higgs | 6 | 27.32 | 1311404 | 16726 | 0.6122 | 806 | 16857 | 18013 |
| VoxCPM2 | 1 | 8.32 | 798764 | 5096 | 0.6125 | 874 | 33520 | 34659 |
| VoxCPM2 | 2 | 9.76 | 937004 | 4922 | 0.5043 | 862 | 5045 | 6208 |
| VoxCPM2 | 3 | 10.08 | 967724 | 5081 | 0.5041 | 799 | 5206 | 6287 |
| VoxCPM2 | 4 | 9.60 | 921644 | 4801 | 0.5001 | 805 | 4929 | 6011 |
| VoxCPM2 | 5 | 13.12 | 1259564 | 6755 | 0.5149 | 836 | 6909 | 8086 |
| VoxCPM2 | 6 | 26.40 | 2534444 | 13761 | 0.5212 | 829 | 14767 | 16140 |

| Model | Example | RMS (dBFS) | Peak (dBFS) | Near-clip |
| --- | --- | --- | --- | --- |
| MOSS | 1 | -26.84 | -10.10 | 0 |
| MOSS | 2 | -21.19 | -2.50 | 0 |
| MOSS | 3 | -16.32 | -0.00 | 17 |
| MOSS | 4 | -19.44 | -2.68 | 0 |
| MOSS | 5 | -17.14 | -2.19 | 0 |
| MOSS | 6 | -24.03 | -4.64 | 0 |
| Higgs | 1 | -22.26 | -6.95 | 0 |
| Higgs | 2 | -16.71 | -2.28 | 0 |
| Higgs | 3 | -16.63 | -2.19 | 0 |
| Higgs | 4 | -19.60 | -5.56 | 0 |
| Higgs | 5 | -20.42 | -5.24 | 0 |
| Higgs | 6 | -14.29 | -0.00 | 19 |
| VoxCPM2 | 1 | -16.16 | -1.27 | 0 |
| VoxCPM2 | 2 | -22.67 | -1.41 | 0 |
| VoxCPM2 | 3 | -20.58 | -3.04 | 0 |
| VoxCPM2 | 4 | -22.99 | -4.21 | 0 |
| VoxCPM2 | 5 | -21.03 | -3.32 | 0 |
| VoxCPM2 | 6 | -17.08 | -4.94 | 0 |

### Measurement scope

Multilingual produced 245.44 seconds of audio and 15,491,352 WAV bytes, with 16/18 inference RTFs below 1. Summed per-job times are not notebook elapsed time; worker wall includes inference. Notebook telemetry does not establish cold/warm start, GPU type, peak VRAM, cost or deployed backend SHA.

SHA-256 and signal measurements were verified against decoded embedded WAV bytes, not independently exported files. Two Multilingual samples contain near-clips (MOSS example 3: 17; Higgs example 6: 19, including 18 exact PCM16 boundary samples); this does not establish audible distortion. Raw WAVs were preserved without normalization or post-processing. Users independently assess speech quality. These are operational demonstrations, not exact-release-SHA GPU certification or a controlled speed/quality ranking.

## Unchanged-source notebook execution verification

> Historical results preceding the first-cell-only configuration design; not current-source results.

| Scope | Result |
| --- | --- |
| CPU tests | 513 passed, 3 skipped |
| Jupyter, Full dry run | 17/17 code cells, 0 POST |
| Jupyter, Full CPU mock | 17/17 code cells, 24/24 jobs (8/model) |
| Mock WAVs | 24/24 embedded and exported outputs byte-identical |
| Mock ZIP | 28/28 files, 27/27 checksums |
| External configuration | Settings provenance, paid submissions blocked if the mode cannot be read, private values not printed |
| Optional charts | Plotting errors do not block result export |

The Jupyter runs used the unchanged notebook, external configuration and a CPU mock gateway on the same machine. Mock WAVs are silence; these results verify the client workflow, not speech quality or GPU execution. The GPU measurements above apply to their recorded configurations.

## API and CPU verification

The CPU suite checks model contracts, authentication, client isolation, durable job processing, idempotency, rate limits, safe recovery and notebook workflows. CircleCI runs Python 3.11–3.13 and PostgreSQL/Redis integration checks. See the [CI configuration](../.circleci/config.yml) and [release](https://github.com/dangkhoa2016/Multi-Model-Text-to-Speech-AI-Inference/releases/tag/v1.0.0) for release-specific results.

## Reproduce the checks

- Follow the [testing guide](TESTING.md) for local CPU checks. The CPU mock produces silence rather than synthesized speech.
- Follow the [deployment guide](DEPLOYMENT.md) to configure your own gateway, model workers and checkpoint integrity checks.
- Use the [API demo notebook](../notebooks/tts_api_demo.ipynb) to submit an explicitly authorized synthesis job, retrieve its WAV and inspect measured API metrics. GPU execution may incur charges.

## Scope and limitations

The project does not certify subjective speech quality, voice-cloning consistency, throughput, high availability or an always-on service. Reference-voice workflows require appropriate consent and operator authorization. Review the [model licenses](../MODEL_LICENSES.md) before use.

## Identify the source version

Use the README and notebook that match your checkout. Run `git rev-parse 'v1.0.0^{commit}'` for the release or `git rev-parse HEAD` for your working tree. Compare the commit with the associated CI checks and independently verify your own deployed GPU configuration.
