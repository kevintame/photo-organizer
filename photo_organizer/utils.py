import hashlib
from datetime import datetime
from pathlib import Path


def render_path(template: str, date: datetime | None, file_path: Path, no_date_folder: str) -> str:
    filename = file_path.name
    ext = file_path.suffix.lstrip(".").lower()
    original_name = file_path.stem

    if date is None:
        return f"{no_date_folder}/{filename}"

    return template.format(
        year=f"{date.year:04d}",
        month=f"{date.month:02d}",
        day=f"{date.day:02d}",
        filename=filename,
        ext=ext,
        original_name=original_name,
    )


def file_hash(path: Path) -> str:
    h = hashlib.md5()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(8192), b""):
            h.update(chunk)
    return h.hexdigest()


def is_duplicate(source: Path, dest: Path) -> bool:
    if not dest.exists():
        return False
    if source.stat().st_size != dest.stat().st_size:
        return False
    return file_hash(source) == file_hash(dest)


def handle_duplicate(dest: Path, source: Path) -> Path | None:
    """Returns the destination path to use, or None if the file is a duplicate."""
    if not dest.exists():
        return dest

    # Same content already at destination — skip
    if is_duplicate(source, dest):
        return None

    # Different file, same name — append counter
    stem = dest.stem
    suffix = dest.suffix
    parent = dest.parent
    counter = 1

    while True:
        candidate = parent / f"{stem}_{counter}{suffix}"
        if not candidate.exists():
            return candidate
        if is_duplicate(source, candidate):
            return None
        counter += 1
