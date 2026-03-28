#!/usr/bin/env python3
import argparse
import logging
import sys

from photo_organizer.config import load_config
from photo_organizer.organizer import Organizer


def main():
    parser = argparse.ArgumentParser(description="Organize photos by EXIF date metadata")
    parser.add_argument("--config", default="config.yaml", help="Path to config file (default: config.yaml)")
    parser.add_argument("--dry-run", action="store_true", help="Show what would be done without copying files")
    parser.add_argument("--reset", action="store_true", help="Clear the progress log and start fresh")
    parser.add_argument("--verbose", action="store_true", help="Enable verbose logging")
    args = parser.parse_args()

    logging.basicConfig(
        level=logging.DEBUG if args.verbose else logging.WARNING,
        format="%(asctime)s %(levelname)s %(message)s",
    )

    try:
        config = load_config(args.config)
    except (FileNotFoundError, KeyError) as e:
        print(f"Error: {e}", file=sys.stderr)
        sys.exit(1)

    if args.reset and config.progress_file.exists():
        config.progress_file.unlink()
        print("Progress log cleared.")

    print(f"Source:  {config.source_dir}")
    print(f"Dest:    {config.dest_dir}")
    print(f"Structure: {config.structure}")
    print(f"Action:  {config.file_action}")
    if args.dry_run:
        print("** DRY RUN — no files will be modified **")
    print()

    organizer = Organizer(config)
    organizer.run(dry_run=args.dry_run)


if __name__ == "__main__":
    main()
