"""
Centralized logging utilities for the `sql_courses` repository.

This module provides a single public function, `get_logger()`, which returns a
configured `logging.Logger` for consistent output across:

- shared libraries under `sql_courses/lib/`
- per-course entry points under `sql_courses/courses/<course>/`
- one-off scripts and automation tasks (setup, load, reset, checks)

Design goals
------------
1) Consistent, readable logs
   Logs include timestamp, severity, logger name, and message:

       2026-01-10 01:23:45 [INFO] sql_courses.courses.course_02.entrypoint: Setup complete

2) Docker-friendly output
   Logs are emitted to stdout via a `StreamHandler`, which:
   - shows up naturally in interactive terminals
   - is captured by Docker/Compose logging (`docker compose logs ...`)

3) No duplicate handlers
   Modules commonly call `get_logger(__name__)`. During import chains and repeated
   calls, this function ensures handlers are attached only once, preventing
   duplicated log lines.

4) Runtime-configurable verbosity
   The log level is controlled by the `LOG_LEVEL` environment variable, with a
   default of INFO:

       LOG_LEVEL=DEBUG python -m sql_courses.courses.course_02.entrypoint setup

   This allows you to keep course workflows quiet by default while enabling
   detailed debugging output when needed.

Behavior and conventions
------------------------
- A logger is created (or retrieved) using `logging.getLogger(name)`.
- If the logger has no handlers, this function installs a single StreamHandler
  with a standard formatter.
- Propagation is disabled (`logger.propagate = False`) to prevent double-logging
  if the root logger is configured elsewhere (common in test runners or notebooks).
- The logger's level is set on every call so that changing `LOG_LEVEL` affects
  subsequent runs without needing code changes.

Usage
-----
Typical module-level usage:

    from sql_courses.lib.logger import get_logger
    logger = get_logger(__name__)

    def main():
        logger.info("Setting up course schema")
        logger.debug("SQL dir: %s", sql_dir)

Recommended in entry points:

    if __name__ == "__main__":
        logger = get_logger(__name__)
        logger.info("Starting course entry point")

Environment variables
---------------------
LOG_LEVEL
    Controls log verbosity. Supported values are the standard Python logging
    levels (DEBUG, INFO, WARNING, ERROR, CRITICAL). Unknown values fall back to INFO.

Notes
-----
- This module intentionally avoids third-party logging frameworks to keep the
  repository lightweight and compatible with minimal Docker images.
- This logger configuration is intended for application and scripting output,
  not structured JSON logging. If you later need structured logs, introduce a
  separate module to avoid breaking existing course workflows.
"""

from __future__ import annotations

import logging
import os


def get_logger(name: str = "sql_courses") -> logging.Logger:
    """
    Return a configured `logging.Logger` with standardized formatting.

    The logger writes to stdout, avoids duplicate handlers, and uses the log
    level specified by the `LOG_LEVEL` environment variable (default: INFO).

    Args:
        name: Logger name (typically `__name__`).

    Returns:
        A configured `logging.Logger` instance.
    """
    logger = logging.getLogger(name)

    level_name = os.getenv("LOG_LEVEL", "INFO").upper()
    level = getattr(logging, level_name, logging.INFO)

    if not logger.handlers:
        handler = logging.StreamHandler()
        handler.setLevel(level)

        formatter = logging.Formatter(
            "%(asctime)s [%(levelname)s] %(name)s: %(message)s",
        )
        handler.setFormatter(formatter)

        logger.addHandler(handler)
        logger.propagate = False

    logger.setLevel(level)
    return logger
