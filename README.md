# Photo Organizer

A Python CLI tool that organizes photos into a date-based folder structure using EXIF metadata. Built to handle large libraries (70k+ files) with resumability and batch processing.

## Prerequisites

- **Python 3.10+**
- **exiftool** — handles EXIF extraction for all photo/video formats (JPEG, HEIC, RAW, MP4, etc.)

```bash
# macOS
brew install exiftool

# Linux
sudo apt install libimage-exiftool-perl
```

## Setup

```bash
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
```

## Configuration

Edit `config.yaml` to set your source folder, destination, and preferences:

```yaml
source_dir: ~/Photos/Unsorted
dest_dir: ~/Photos/Organized
structure: "{year}/{month}/{day}/{filename}"

extensions:
  - jpg
  - jpeg
  - png
  - heic
  - heif
  - cr2
  - cr3
  - nef
  - arw
  - dng
  - mp4
  - mov

file_action: "copy"       # "copy", "move", or "both" (copy + verify + delete original)
no_date_folder: "_no_date"
no_date_fallback: "mtime"  # "mtime" = use file modification time, "folder" = put in no_date_folder
progress_file: "progress.log"
batch_size: 500
```

### Structure examples

```yaml
# Year and month folders
structure: "{year}/{month}/{filename}"
# → 2024/03/IMG_1234.jpg

# Year, month, and day folders
structure: "{year}/{month}/{day}/{filename}"
# → 2024/03/15/IMG_1234.jpg

# Rename files with date prefix
structure: "{year}/{month}/{day}/{year}-{month}-{day}_{original_name}.{ext}"
# → 2024/03/15/2024-03-15_IMG_1234.jpg

# Month name in folder
structure: "{year}/{month}-{day}/{filename}"
# → 2024/03-15/IMG_1234.jpg
```

### Template variables

Use these in the `structure` field:

| Variable | Example | Description |
|---|---|---|
| `{year}` | `2024` | 4-digit year |
| `{month}` | `03` | 2-digit month |
| `{day}` | `15` | 2-digit day |
| `{filename}` | `IMG_1234.jpg` | Original filename with extension |
| `{ext}` | `jpg` | Extension without dot, lowercase |
| `{original_name}` | `IMG_1234` | Filename without extension |

### File actions

| Action | Behavior |
|---|---|
| `copy` | Copies files to destination. Originals are untouched. (default) |
| `move` | Moves files to destination. Originals are removed. |
| `both` | Copies to destination, verifies file size matches, then deletes the original. |

## Usage

```bash
# Preview what will happen (no files modified)
python organize.py --dry-run

# Run the organizer
python organize.py

# Use a different config file
python organize.py --config my_config.yaml

# Clear progress log and start fresh
python organize.py --reset

# Enable verbose logging
python organize.py --verbose
```

## Resumability

The tool is designed for large libraries that may take a long time to process:

- **Progress log** — tracks every processed file in `progress.log`. If interrupted (Ctrl+C, crash, etc.), re-running picks up where it left off.
- **Duplicate detection** — files are compared by size and MD5 hash. If identical content already exists at the destination, the file is skipped rather than creating a `_1` copy.
- **Batch processing** — metadata is extracted in batches of 500 files via exiftool for performance. Progress is saved after each batch.

## How it works

1. Scans the source directory recursively for files matching the configured extensions
2. Filters out files already recorded in the progress log
3. Extracts EXIF dates in batches using exiftool (DateTimeOriginal > DateTimeDigitized > CreateDate > file mtime)
4. Copies/moves each file to the destination using the configured folder structure
5. Detects duplicates by comparing file size and MD5 hash — skips files that already exist with identical content
6. For filename collisions with different content, appends `_1`, `_2`, etc.
7. Appends processed files to the progress log after each batch

## Project structure

```
photo-organizer/
  config.yaml                # User configuration
  requirements.txt           # Python dependencies (PyYAML, tqdm)
  organize.py                # CLI entry point
  photo_organizer/
    __init__.py
    config.py                # YAML config loader and validation
    metadata.py              # Batch EXIF extraction via exiftool
    organizer.py             # Core scan/copy/progress loop
    utils.py                 # Path template rendering, duplicate handling
```
