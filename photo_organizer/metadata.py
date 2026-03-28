import json
import logging
import shutil
import subprocess
import tempfile
from datetime import datetime
from pathlib import Path

logger = logging.getLogger(__name__)

EXIFTOOL = shutil.which("exiftool")
if EXIFTOOL is None:
    raise RuntimeError(
        "exiftool is not installed. Install it with:\n"
        "  macOS:  brew install exiftool\n"
        "  Linux:  sudo apt install libimage-exiftool-perl\n"
    )

DATE_TAGS = ["DateTimeOriginal", "DateTimeDigitized", "CreateDate"]
DATE_FORMATS = ["%Y:%m:%d %H:%M:%S", "%Y:%m:%d %H:%M:%S%z"]


def _parse_date(value: str) -> datetime | None:
    if not value or value.startswith("0000"):
        return None
    # Strip sub-second portion if present (e.g. "2024:03:15 14:30:22.123")
    base = value.split(".")[0].strip()
    for fmt in DATE_FORMATS:
        try:
            return datetime.strptime(base, fmt)
        except ValueError:
            continue
    return None


def _run_exiftool(file_paths: list[str]) -> list[dict]:
    cmd = [EXIFTOOL, "-j", "-s", "-DateTimeOriginal", "-DateTimeDigitized", "-CreateDate", "-FileModifyDate"]
    try:
        result = subprocess.run(
            cmd + file_paths,
            capture_output=True,
            text=True,
            timeout=300,
        )
    except OSError:
        # Likely ARG_MAX exceeded — fall back to argfile
        with tempfile.NamedTemporaryFile(mode="w", suffix=".txt", delete=False) as f:
            f.write("\n".join(file_paths))
            argfile = f.name
        result = subprocess.run(
            cmd + ["-@", argfile],
            capture_output=True,
            text=True,
            timeout=300,
        )
        Path(argfile).unlink(missing_ok=True)

    if result.returncode not in (0, 1):  # exiftool returns 1 for minor warnings
        logger.warning("exiftool stderr: %s", result.stderr[:500])

    try:
        return json.loads(result.stdout) if result.stdout.strip() else []
    except json.JSONDecodeError:
        logger.error("Failed to parse exiftool JSON output")
        return []


def extract_dates_batch(
    file_paths: list[Path],
    use_mtime_fallback: bool = True,
) -> dict[str, datetime | None]:
    str_paths = [str(p) for p in file_paths]
    records = _run_exiftool(str_paths)

    results: dict[str, datetime | None] = {}
    for record in records:
        source_file = record.get("SourceFile", "")

        date = None
        for tag in DATE_TAGS:
            val = record.get(tag)
            if val:
                date = _parse_date(str(val))
                if date:
                    break

        if date is None and use_mtime_fallback:
            val = record.get("FileModifyDate")
            if val:
                date = _parse_date(str(val).split("+")[0].split("-")[0] if "+" in str(val) or str(val).count("-") > 2 else str(val))

        results[source_file] = date

    # Ensure all input paths are in the result
    for p in str_paths:
        if p not in results:
            results[p] = None

    return results
