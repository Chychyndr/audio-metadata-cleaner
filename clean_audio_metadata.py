from __future__ import annotations

import argparse
import shutil
from pathlib import Path

from mutagen import File as MutagenFile


AUDIO_EXTENSIONS = {
    ".mp3", ".flac", ".m4a", ".mp4", ".aac",
    ".ogg", ".opus", ".wav", ".aiff", ".aif", ".wma",
}


def find_audio_files(target: Path, recursive: bool):
    if target.is_file():
        if target.suffix.lower() in AUDIO_EXTENSIONS:
            yield target
        return

    files = target.rglob("*") if recursive else target.iterdir()

    for file in files:
        if file.is_file() and file.suffix.lower() in AUDIO_EXTENSIONS:
            yield file


def get_tags_count(audio) -> int:
    tags = getattr(audio, "tags", None)

    if tags is None:
        return 0

    try:
        return len(tags)
    except TypeError:
        return 1


def backup_file(file: Path, root: Path, backup_dir: Path):
    relative_path = file.relative_to(root)
    backup_path = backup_dir / relative_path

    backup_path.parent.mkdir(parents=True, exist_ok=True)

    if not backup_path.exists():
        shutil.copy2(file, backup_path)


def clean_metadata(file: Path, root: Path, backup_dir: Path | None, dry_run: bool) -> tuple[str, str]:
    try:
        audio = MutagenFile(str(file))

        if audio is None:
            return "SKIP", "unrecognized format"

        tags_count = get_tags_count(audio)

        if tags_count == 0:
            return "SKIP", "no metadata found"

        if dry_run:
            return "DRY", f"tags found: {tags_count}"

        if backup_dir is not None:
            backup_file(file, root, backup_dir)

        audio.delete()

        return "OK", "metadata removed"

    except PermissionError:
        return "ERR", "file is in use by another application"

    except Exception as error:
        return "ERR", str(error)


def main():
    parser = argparse.ArgumentParser(
        description="Remove metadata from audio files, including title, artist, album and cover art."
    )

    parser.add_argument(
        "path",
        help="Path to a folder or audio file"
    )

    parser.add_argument(
        "-r", "--recursive",
        action="store_true",
        help="Process subfolders"
    )

    parser.add_argument(
        "--backup",
        action="store_true",
        help="Back up files before cleaning"
    )

    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Show which files would be processed without modifying them"
    )

    args = parser.parse_args()

    target = Path(args.path).expanduser().resolve()

    if not target.exists():
        print(f"[ERR] Path not found: {target}")
        return

    root = target if target.is_dir() else target.parent

    backup_dir = None
    if args.backup and not args.dry_run:
        backup_dir = root.parent / f"{root.name}_metadata_backup"
        backup_dir.mkdir(parents=True, exist_ok=True)
        print(f"[INFO] Backups will be saved to: {backup_dir}")

    files = list(find_audio_files(target, args.recursive))

    if not files:
        print("[INFO] No audio files found.")
        return

    print(f"[INFO] Audio files found: {len(files)}")
    print()

    stats = {
        "OK": 0,
        "SKIP": 0,
        "DRY": 0,
        "ERR": 0,
    }

    for file in files:
        status, message = clean_metadata(file, root, backup_dir, args.dry_run)
        stats[status] += 1

        print(f"[{status}] {file.name} — {message}")

    print()
    print("Done.")
    print(f"OK:   {stats['OK']}")
    print(f"SKIP: {stats['SKIP']}")
    print(f"DRY:  {stats['DRY']}")
    print(f"ERR:  {stats['ERR']}")


if __name__ == "__main__":
    main()