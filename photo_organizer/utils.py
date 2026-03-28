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


def handle_duplicate(dest: Path) -> Path:
    if not dest.exists():
        return dest

    stem = dest.stem
    suffix = dest.suffix
    parent = dest.parent
    counter = 1

    while True:
        candidate = parent / f"{stem}_{counter}{suffix}"
        if not candidate.exists():
            return candidate
        counter += 1
