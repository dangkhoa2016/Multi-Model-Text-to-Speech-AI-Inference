# Testing and qualification

> 🌐 Language / Ngôn ngữ: **English** | [Tiếng Việt](TESTING.vi.md)

CPU suite: python -m pytest -q; Ruff: ruff check .; notebook validator: python scripts/validate_notebook.py; checksum check: python scripts/verify_source_checksums.py --check.

CircleCI is configured to run the Python 3.11–3.13 CPU matrix and a separate PostgreSQL 16 / Redis 7 integration job using isolated Docker services. See [CI configuration](../.circleci/config.yml). Connect your repository to CircleCI, configure push/tag triggers as needed, and disable GitHub Actions to avoid duplicate CI. Never use production credentials. The README CI badge identifies the provider, not a successful build.

Real GPU acceptance is a separate controlled test. A single job does not qualify concurrency, high availability or Higgs TTS 3 hosted rights.

See [release evidence](RELEASE_EVIDENCE.md).
