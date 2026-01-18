# tests/__init__.py
"""
Test package for the project.

This file makes the `tests` directory importable as a Python package so that pytest
can load shared fixtures via the plugin mechanism (e.g., `pytest_plugins =
("tests.fixtures",)` in `tests/conftest.py`).

The test suite is organized under `tests/` by domain (e.g., `tests/lib`,
`tests/courses`) and by test type (e.g., `unit`, `integration`).
"""
