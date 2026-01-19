# tests/fixtures.py
from __future__ import annotations

import uuid
from pathlib import Path
from typing import Callable

import pytest


@pytest.fixture
def fx_unique_suffix() -> str:
    return uuid.uuid4().hex


@pytest.fixture
def fx_make_table_name(fx_unique_suffix: str) -> Callable[[str], str]:
    def _mk(prefix: str = "_test") -> str:
        return f"{prefix}_{fx_unique_suffix}"

    return _mk


@pytest.fixture
def fx_table_name(fx_make_table_name: Callable[[str], str]) -> str:
    return fx_make_table_name("_test")


@pytest.fixture
def fx_repo_root(tmp_path: Path) -> Path:
    root = tmp_path / "repo"
    root.mkdir()
    return root


@pytest.fixture
def fx_paths_module_file(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    root = tmp_path / "repo"
    root.mkdir()
    module_file = root / "lvl0" / "paths.py"
    module_file.parent.mkdir(parents=True, exist_ok=True)
    module_file.write_text("# dummy\n", encoding="utf-8")

    import lib.paths as paths_module

    monkeypatch.setattr(paths_module, "__file__", str(module_file))
    return root
