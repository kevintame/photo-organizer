from dataclasses import dataclass, field
from pathlib import Path

import yaml


@dataclass
class Config:
    source_dir: Path
    dest_dir: Path
    structure: str
    extensions: set[str]
    file_action: str
    no_date_folder: str
    no_date_fallback: str
    progress_file: Path
    batch_size: int


def load_config(config_path: str = "config.yaml") -> Config:
    path = Path(config_path)
    if not path.exists():
        raise FileNotFoundError(f"Config file not found: {config_path}")

    with open(path) as f:
        data = yaml.safe_load(f)

    source_dir = Path(data["source_dir"]).expanduser().resolve()
    dest_dir = Path(data["dest_dir"]).expanduser().resolve()

    if not source_dir.exists():
        raise FileNotFoundError(f"Source directory does not exist: {source_dir}")

    dest_dir.mkdir(parents=True, exist_ok=True)

    extensions = {ext.lower().lstrip(".") for ext in data.get("extensions", ["jpg", "jpeg", "png"])}

    progress_file = Path(data.get("progress_file", "progress.log"))

    file_action = data.get("file_action", "copy").lower()
    if file_action not in ("copy", "move", "both"):
        raise ValueError(f"Invalid file_action: '{file_action}'. Must be 'copy', 'move', or 'both'.")

    return Config(
        source_dir=source_dir,
        dest_dir=dest_dir,
        structure=data.get("structure", "{year}/{month}/{filename}"),
        extensions=extensions,
        file_action=file_action,
        no_date_folder=data.get("no_date_folder", "_no_date"),
        no_date_fallback=data.get("no_date_fallback", "mtime"),
        progress_file=progress_file,
        batch_size=data.get("batch_size", 500),
    )
