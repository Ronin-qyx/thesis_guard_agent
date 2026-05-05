from __future__ import annotations

import zipfile
from pathlib import Path
from typing import Iterable


class ArchiveError(RuntimeError):
    pass


def _is_unsafe_path(name: str) -> bool:
    p = Path(name)
    return p.is_absolute() or ".." in p.parts


def extract_zip_safely(zip_path: Path, target_dir: Path) -> Path:
    """Extract a zip file while preventing path traversal."""
    target_dir.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(zip_path, "r") as zf:
        for member in zf.namelist():
            if _is_unsafe_path(member):
                raise ArchiveError(f"Unsafe path in zip: {member}")
        zf.extractall(target_dir)

    children = [p for p in target_dir.iterdir() if p.name not in {"__MACOSX", ".DS_Store"}]
    if len(children) == 1 and children[0].is_dir():
        return children[0]
    return target_dir


def list_files(root: Path, skip_dirs: Iterable[str]) -> Iterable[Path]:
    skip_set = set(skip_dirs)
    for path in root.rglob("*"):
        if any(part in skip_set for part in path.parts):
            continue
        if path.is_file():
            yield path
