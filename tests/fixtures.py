# tests/fixtures.py
from __future__ import annotations

import uuid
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
