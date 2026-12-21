"""Source checksum manifest must ignore dependency-managed configuration."""

from __future__ import annotations

import importlib.util
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]


def _load_checksum_module():
    script = PROJECT_ROOT / "scripts" / "verify_source_checksums.py"
    spec = importlib.util.spec_from_file_location("verify_source_checksums", script)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_dependency_managed_paths_are_not_checksummed():
    module = _load_checksum_module()
    tracked = module.list_source_paths(include_untracked=False)

    assert "pyproject.toml" not in tracked
    assert not any(path.startswith(".github/workflows/") for path in tracked)


def test_manifest_does_not_record_dependency_managed_paths():
    module = _load_checksum_module()
    recorded = module.read_checksums()

    assert "pyproject.toml" not in recorded
    assert not any(path.startswith(".github/workflows/") for path in recorded)
