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
