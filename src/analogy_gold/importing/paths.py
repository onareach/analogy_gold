"""Locate a retained source file from its stored path."""

from __future__ import annotations

from pathlib import Path, PurePosixPath


class StoredPathError(Exception):
    """The stored path does not name a file inside the retained-files folder."""


def resolve_stored_path(raw_dir: Path, stored_path: str) -> Path:
    """Return the file that `stored_path` names inside `raw_dir`.

    The database rejects a stored path that begins with "/". It cannot tell
    whether a relative path climbs out of the folder, so that is checked here:
    the path may not contain "..", and after following any links the file must
    still lie inside the folder.
    """
    parts = PurePosixPath(stored_path).parts
    if not stored_path or stored_path.startswith("/") or ".." in parts:
        raise StoredPathError(
            f"stored path {stored_path!r} must be relative and may not contain '..'"
        )
    root = raw_dir.resolve()
    target = (root / stored_path).resolve()
    if not target.is_relative_to(root):
        raise StoredPathError(f"stored path {stored_path!r} leads outside {root}")
    if not target.is_file():
        raise StoredPathError(f"no file at {stored_path!r} in {root}")
    return target
