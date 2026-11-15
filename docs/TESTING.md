# Testing and qualification

> 🌐 Language / Ngôn ngữ: **English** | [Tiếng Việt](TESTING.vi.md)

Create an isolated Python environment and install development dependencies from the repository root. These commands are CPU-only and do not require a GPU.

```bash
python -m venv .venv
source .venv/bin/activate
python -m pip install -e ".[dev]"
python -m pytest -q
python -m ruff check .
python scripts/validate_notebook.py
python scripts/verify_source_checksums.py --check
```

CircleCI is configured to run the Python 3.11–3.13 CPU matrix and a separate PostgreSQL 16 / Redis 7 integration job using isolated Docker services. See [CI configuration](../.circleci/config.yml). Connect your repository to CircleCI, configure push/tag triggers as needed. GitHub Actions is retained as a [manual-only fallback](../.github/workflows/ci.yml) using workflow_dispatch; push and pull request events do not start it. Never use production credentials. The README CI badge identifies the provider, not a successful build.

Real GPU acceptance is a separate controlled test. A single job does not qualify concurrency, high availability or Higgs TTS 3 hosted rights.

See [release evidence](RELEASE_EVIDENCE.md).

## Notebook tests

Run the following CPU-only tests for the checked-in notebook, including quota handling, privacy and recovery.

```bash
python -m pytest -q tests/test_notebook_workflow.py tests/test_notebook_three_examples.py tests/test_notebook_idempotency_recovery.py
```
