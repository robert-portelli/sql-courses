# tests/conftest.py

"""
Pytest configuration and global fixture registration.

This project centralizes fixture definitions in `tests/fixtures.py`. Pytest loads
those fixtures for the entire test suite by treating `tests.fixtures` as a plugin
module via `pytest_plugins`.

Only pytest configuration and plugin/fixture registration should live here.
"""

from __future__ import annotations

pytest_plugins = ("tests.fixtures",)
