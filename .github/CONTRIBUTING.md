# Contributing

> 🌐 Language / Ngôn ngữ: **English** | [Tiếng Việt](CONTRIBUTING.vi.md)

All participants must follow our [Code of Conduct](CODE_OF_CONDUCT.md) ([Tiếng Việt](CODE_OF_CONDUCT.vi.md)). For conduct concerns, use the private reporting route described there; report software vulnerabilities using the separate [Security Policy](SECURITY.md).

Please review the bilingual README, API documentation, and security guides before contributing. Preserve model-specific settings and licenses. Run the CPU test suite and Ruff lint before submitting changes. Use the pull request template; keep sensitive data out of commits. After changing source files, run `python scripts/verify_source_checksums.py --write` and `python scripts/verify_source_checksums.py --check`. Dependency metadata (`pyproject.toml`) and CI workflow files are intentionally excluded from the checksum manifest, so an upgrade PR does not need a checksum refresh commit. Review model runtime compatibility and dependency licenses before upgrading packages.

## Notebook localization

In the [demo notebook](../notebooks/tts_api_demo.ipynb), keep English and Vietnamese message catalogs separate in `_TTS_EN_MESSAGES` and `_TTS_VI_MESSAGES`. Both catalogs must have identical semantic keys, such as `connection.bearer_token_prompt` and `batch.example_label`. Use descriptive dotted keys rather than numeric indices. Keep matching format placeholders and value types in both languages. Use `_tr("batch.example_label", 7)` for localized interface messages; keep synthesis input text separate from interface localization. Keep language-specific prose in separate guide cells, with shared executable logic. Run the notebook validator and regression tests when editing catalogs.
