import filecmp
import logging
import os
import shutil
from pathlib import Path

from tqdm import tqdm

from .config import Config
from .metadata import extract_dates_batch
from .utils import handle_duplicate, render_path

logger = logging.getLogger(__name__)


def _chunked(lst: list, n: int):
    for i in range(0, len(lst), n):
        yield lst[i : i + n]


class Organizer:
    def __init__(self, config: Config):
        self.config = config
        self.processed: set[str] = self._load_progress()
        self.stats = {"copied": 0, "skipped": 0, "duplicates": 0, "errors": 0}

    def _load_progress(self) -> set[str]:
        if not self.config.progress_file.exists():
            return set()
        entries = set()
        with open(self.config.progress_file) as f:
            for line in f:
                line = line.strip()
                if line:
                    entries.add(line)
        logger.info("Loaded %d entries from progress log", len(entries))
        return entries

    def _append_progress(self, paths: list[str]):
        with open(self.config.progress_file, "a") as f:
            for p in paths:
                f.write(p + "\n")

    def _scan_source(self) -> list[Path]:
        files = []
        for item in self.config.source_dir.rglob("*"):
            if item.is_file() and item.suffix.lstrip(".").lower() in self.config.extensions:
                files.append(item)
        return files

    def run(self, dry_run: bool = False):
        print(f"Scanning {self.config.source_dir} ...")
        all_files = self._scan_source()
        print(f"Found {len(all_files)} files matching extensions")

        pending = [f for f in all_files if str(f) not in self.processed]
        print(f"{len(pending)} files to process ({len(all_files) - len(pending)} already in progress log)")

        if not pending:
            print("Nothing to do.")
            return

        use_mtime = self.config.no_date_fallback == "mtime"

        try:
            with tqdm(total=len(pending), desc="Organizing", unit="file") as pbar:
                for batch in _chunked(pending, self.config.batch_size):
                    dates = extract_dates_batch(batch, use_mtime_fallback=use_mtime)

                    newly_processed = []
                    for file_path in batch:
                        try:
                            date = dates.get(str(file_path))
                            rel_path = render_path(
                                self.config.structure,
                                date,
                                file_path,
                                self.config.no_date_folder,
                            )
                            dest = self.config.dest_dir / rel_path
                            dest = handle_duplicate(dest, file_path)

                            if dest is None:
                                newly_processed.append(str(file_path))
                                self.stats["duplicates"] += 1
                                pbar.update(1)
                                continue

                            action = self.config.file_action

                            if dry_run:
                                label = {"copy": "COPY", "move": "MOVE", "both": "COPY+DELETE"}[action]
                                tqdm.write(f"  [{label}] {file_path} -> {dest}")
                            else:
                                dest.parent.mkdir(parents=True, exist_ok=True)
                                if action == "move":
                                    shutil.move(file_path, dest)
                                else:
                                    shutil.copy2(file_path, dest)
                                    if action == "both":
                                        if dest.stat().st_size == file_path.stat().st_size:
                                            file_path.unlink()
                                        else:
                                            logger.warning("Size mismatch after copy, kept original: %s", file_path)

                            newly_processed.append(str(file_path))
                            self.stats["copied"] += 1
                        except Exception as e:
                            logger.error("Failed to process %s: %s", file_path, e)
                            self.stats["errors"] += 1
                        pbar.update(1)

                    if not dry_run and newly_processed:
                        self._append_progress(newly_processed)
                        self.processed.update(newly_processed)

        except KeyboardInterrupt:
            print("\nInterrupted! Progress has been saved.")

        self._print_summary(dry_run)

    def _print_summary(self, dry_run: bool):
        action_labels = {"copy": "Copied", "move": "Moved", "both": "Copied+deleted"}
        if dry_run:
            action_labels = {"copy": "Would copy", "move": "Would move", "both": "Would copy+delete"}
        label = action_labels.get(self.config.file_action, "Processed")
        print(f"\n{'=' * 40}")
        print(f"  {label}: {self.stats['copied']}")
        print(f"  Duplicates skipped: {self.stats['duplicates']}")
        print(f"  Skipped (already done): {self.stats['skipped']}")
        print(f"  Errors: {self.stats['errors']}")
        print(f"{'=' * 40}")
