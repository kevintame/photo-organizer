# CLAUDE.md

## Project overview

Photo Organizer is a Python CLI tool that organizes photos into a date-based folder structure using EXIF metadata extracted via exiftool. It handles 70k+ file libraries with batch processing and resumability.

## Key commands

```bash
# Setup
python3 -m venv venv && source venv/bin/activate && pip install -r requirements.txt

# Run
python organize.py                    # Run organizer
python organize.py --dry-run          # Preview without modifying files
python organize.py --config other.yaml # Use alternate config
python organize.py --reset            # Clear progress log
python organize.py --verbose          # Debug logging
```

## Architecture

- `organize.py` — CLI entry point (argparse)
- `photo_organizer/config.py` — loads `config.yaml`, returns `Config` dataclass
- `photo_organizer/metadata.py` — batch EXIF date extraction via `exiftool -j -s` subprocess calls
- `photo_organizer/organizer.py` — core loop: scan source, extract dates in batches, copy/move files, track progress
- `photo_organizer/utils.py` — `render_path()` for template variables, `handle_duplicate()` for filename collisions, `is_duplicate()` / `file_hash()` for content-based duplicate detection

## Key design decisions

- **exiftool (not Pillow)** for metadata — supports HEIC, RAW, video, 400+ formats
- **Batch exiftool calls** (default 500 files per call) to avoid per-file subprocess overhead
- **Append-only progress log** (`progress.log`) — loaded into a `set` on startup for O(1) lookups, appended after each batch
- **Three file actions**: `copy` (default), `move`, `both` (copy + verify + delete original)
- **Duplicate detection** via file size + MD5 hash — skips files with identical content already at destination
- **No database** — plain text progress log is sufficient and human-readable

## Code style

- Python 3.10+ (uses `X | Y` union types)
- No Pillow dependency — all metadata via exiftool subprocess
- Minimal dependencies: PyYAML, tqdm
