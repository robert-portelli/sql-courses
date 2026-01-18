"""
Project path helpers.

This module defines a small, immutable "paths object" that centralizes filesystem
locations for a course/project layout.

Design goals:
- Compute paths relative to this module's location (via __file__).
- Validate required directories at construction time (fail fast).
- Expose paths as read-only attributes suitable for dot-notation access.

Expected repository layout at the computed project root:

    <project_root>/
      courses/
      lib/
      courses/<course_name>/data/

If your project layout differs, adjust the validation and directory assembly.
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True, slots=True)
class Paths:
    """
    Immutable project path registry.

    Fields:
    - num_parents: How many parent directories to walk up from this file to reach
      the project root.
    - course_name: Course identifier (whitespace is stripped during initialization).
    - base_dir: Computed project root directory.
    - data_dir: Computed course data directory.
    """

    # User-provided inputs
    course_name: str
    num_parents: int = 1  # paths computed from this lib/paths.py

    # Computed outputs (populated in __post_init__)
    # Defaults are placeholders required for dataclass field definition; they are
    # replaced during __post_init__.
    base_dir: Path = Path()
    data_dir: Path = Path()

    def __post_init__(self) -> None:
        """
        Validate inputs and compute derived paths.

        Because the dataclass is frozen, we use object.__setattr__ to set computed
        fields during post-initialization.
        """
        # Normalize and validate inputs
        course = self.course_name.strip()
        if self.num_parents < 0:
            raise ValueError("num_parents must be >= 0")
        if not course:
            raise ValueError("course_name must be non-empty")

        # Compute the project root relative to this module location
        base = Path(__file__).resolve().parents[self.num_parents]
        if not base.is_dir():
            raise FileNotFoundError(base)

        # Validate that the expected repository structure exists at the root
        if not (base / "courses").is_dir() or not (base / "lib").is_dir():
            raise ValueError(
                f"{base} does not look like a project root (missing courses/ or lib/)",
            )

        # Compute and validate the course data directory
        data = base / "courses" / course / "data"
        if not data.is_dir():
            raise FileNotFoundError(data)

        # Commit normalized/computed values to this frozen instance
        object.__setattr__(self, "course_name", course)
        object.__setattr__(self, "base_dir", base)
        object.__setattr__(self, "data_dir", data)
