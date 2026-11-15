# Model and runtime licenses

> 🌐 Language / Ngôn ngữ: **English** | [Tiếng Việt](MODEL_LICENSES.vi.md)

The [MIT project license](LICENSE) covers only this repository's original source, examples and documentation. It does **not** relicense third-party checkpoints, dependencies or generated media. Review the actual license text and acceptable use conditions for every upstream release you deploy.


| Model | Upstream | Model license | Deployment note |
|---|---|---|---|
| MOSS-TTS-v1.5 | [OpenMOSS-Team/MOSS-TTS-v1.5](https://huggingface.co/OpenMOSS-Team/MOSS-TTS-v1.5) | Apache-2.0 | Observe Apache notices and acceptable-use conditions |
| Higgs TTS 3 | [bosonai/higgs-tts-3-4b](https://huggingface.co/bosonai/higgs-tts-3-4b) | **Boson Higgs TTS 3 Research and Non-Commercial License** | Eligible research/benchmarking is permitted; hosting the model for third parties requires a separate written commercial license |
| VoxCPM2 | [openbmb/VoxCPM2](https://huggingface.co/openbmb/VoxCPM2) | Apache-2.0 | Observe upstream terms and avoid impersonation |

Runtime dependencies such as [SGLang-Omni](https://github.com/sgl-project/sglang-omni), VoxCPM, PyTorch, codecs and other bundled packages have independent licenses; audit the resolved dependency tree and container layers before redistributing a built image.

The Boson Higgs TTS 3 license expressly permits eligible research,
benchmarking and non-commercial evaluation. A rented GPU alone does not
turn such evaluation into commercial use. Making the model available to third parties through a hosted API or
product requires a separate written commercial license under the Boson terms;
a configuration flag cannot grant those rights. The separate [Creator Use Grant](https://huggingface.co/bosonai/higgs-tts-3-4b/blob/main/LICENSE) can cover eligible creator content, including monetized creative output subject to attribution and other terms, but **does not license a model-backed API, app or hosted inference service made available to third parties**.

Voice cloning requires consent and any required rights to the referenced recording and voice. `reference_consent` is a caller declaration, not independent verification of the speaker’s consent. Do not use the service for impersonation, fraud, deceptive elections or other unlawful conduct.
