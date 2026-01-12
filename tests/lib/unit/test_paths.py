# tests/test_paths.py
from __future__ import annotations

from dataclasses import FrozenInstanceError
from pathlib import Path

import pytest

# Adjust this import to match your project.
# Example: from lib.paths import Paths
from lib.paths import Paths


def _make_repo_layout(
    root: Path,
    *,
    course: str,
    with_courses: bool = True,
    with_lib: bool = True,
    with_data: bool = True,
) -> None:
    if with_courses:
        (root / "courses").mkdir(parents=True, exist_ok=True)
    if with_lib:
        (root / "lib").mkdir(parents=True, exist_ok=True)
    if with_data:
        (root / "courses" / course / "data").mkdir(parents=True, exist_ok=True)


def _place_module_file_under(root: Path, *, depth_under_root: int = 2) -> Path:
    """
    Create a dummy path like:
      <root>/a/b/paths.py   (depth_under_root=2)
    Returns that file path.
    """
    d = root
    for i in range(depth_under_root):
        d = d / f"lvl{i}"
    d.mkdir(parents=True, exist_ok=True)
    module_file = d / "paths.py"
    module_file.write_text(
        "# dummy module file for __file__ resolution\n",
        encoding="utf-8",
    )
    return module_file


def test_paths_happy_path(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    repo_root = tmp_path / "repo"
    repo_root.mkdir()
    _make_repo_layout(repo_root, course="intermediate_sql")
    module_file = _place_module_file_under(repo_root, depth_under_root=2)

    # Paths uses Path(__file__) from its defining module; patch that module's __file__
    import lib.paths as paths_module

    monkeypatch.setattr(paths_module, "__file__", str(module_file))

    p = Paths(num_parents=2, course_name="intermediate_sql")

    assert p.base_dir == repo_root
    assert p.data_dir == repo_root / "courses" / "intermediate_sql" / "data"


def test_course_name_is_stripped(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    repo_root = tmp_path / "repo"
    repo_root.mkdir()
    _make_repo_layout(repo_root, course="intermediate_sql")
    module_file = _place_module_file_under(repo_root, depth_under_root=1)

    import lib.paths as paths_module

    monkeypatch.setattr(paths_module, "__file__", str(module_file))

    p = Paths(num_parents=1, course_name="  intermediate_sql  ")

    assert p.course_name == "intermediate_sql"
    assert p.data_dir == repo_root / "courses" / "intermediate_sql" / "data"


@pytest.mark.parametrize("num_parents", [-1, -5])
def test_num_parents_must_be_non_negative(num_parents: int) -> None:
    with pytest.raises(ValueError, match=r"num_parents must be >= 0"):
        Paths(num_parents=num_parents, course_name="intermediate_sql")


@pytest.mark.parametrize("course_name", ["", "   ", "\n\t"])
def test_course_name_must_be_non_empty(course_name: str) -> None:
    with pytest.raises(ValueError, match=r"course_name must be non-empty"):
        Paths(num_parents=0, course_name=course_name)


def test_missing_project_root_dir_raises(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    # Construct a module_file whose computed base_dir is NOT a directory:
    # base_dir = Path(__file__).resolve().parents[num_parents]
    # If we set __file__ to something like <tmp>/notadir/paths.py but don't create notadir,
    # base_dir will be <tmp>/notadir (missing), and FileNotFoundError should raise.
    missing_root = tmp_path / "missing_root"
    module_file = missing_root / "lvl0" / "paths.py"  # don't create directories

    import lib.paths as paths_module

    monkeypatch.setattr(paths_module, "__file__", str(module_file))

    with pytest.raises(FileNotFoundError):
        Paths(num_parents=1, course_name="intermediate_sql")


@pytest.mark.parametrize(
    "with_courses, with_lib",
    [
        (False, True),
        (True, False),
        (False, False),
    ],
)
def test_missing_courses_or_lib_dirs_raises_value_error(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    with_courses: bool,
    with_lib: bool,
) -> None:
    repo_root = tmp_path / "repo"
    repo_root.mkdir()
    _make_repo_layout(
        repo_root,
        course="intermediate_sql",
        with_courses=with_courses,
        with_lib=with_lib,
        with_data=False,
    )
    module_file = _place_module_file_under(repo_root, depth_under_root=1)

    import lib.paths as paths_module

    monkeypatch.setattr(paths_module, "__file__", str(module_file))

    with pytest.raises(ValueError, match=r"does not look like a project root"):
        Paths(num_parents=1, course_name="intermediate_sql")


def test_missing_data_dir_raises_file_not_found(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    repo_root = tmp_path / "repo"
    repo_root.mkdir()
    _make_repo_layout(repo_root, course="intermediate_sql", with_data=False)
    module_file = _place_module_file_under(repo_root, depth_under_root=1)

    import lib.paths as paths_module

    monkeypatch.setattr(paths_module, "__file__", str(module_file))

    with pytest.raises(FileNotFoundError):
        Paths(num_parents=1, course_name="intermediate_sql")


def test_frozen_dataclass_is_read_only(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    repo_root = tmp_path / "repo"
    repo_root.mkdir()
    _make_repo_layout(repo_root, course="intermediate_sql")
    module_file = _place_module_file_under(repo_root, depth_under_root=1)

    import lib.paths as paths_module

    monkeypatch.setattr(paths_module, "__file__", str(module_file))

    p = Paths(num_parents=1, course_name="intermediate_sql")

    with pytest.raises(FrozenInstanceError):
        p.course_name = "other"  # type: ignore[misc]
