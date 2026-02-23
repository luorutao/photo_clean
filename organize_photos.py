#!/usr/bin/env python3
"""
organize_photos.py
------------------
1. Finds duplicate photos (by MD5 hash) and moves them to a _duplicates folder.
2. Organizes remaining photos into monthly subfolders (YYYYMM) based on EXIF
   creation time, falling back to the file's modification time.

Usage:
    python organize_photos.py /path/to/your/OneDrive/photos

Requirements:
    pip install Pillow
"""

import argparse
import hashlib
import shutil
import sys
from datetime import datetime
from pathlib import Path

try:
    from PIL import Image
    from PIL.ExifTags import TAGS
except ImportError:
    print("Error: Pillow is not installed. Run:  pip install Pillow")
    sys.exit(1)

# File extensions treated as photos
PHOTO_EXTENSIONS = {
    ".jpg", ".jpeg", ".png", ".gif", ".bmp", ".tiff", ".tif",
    ".heic", ".heif", ".webp", ".raw", ".cr2", ".nef", ".arw",
    ".dng", ".orf", ".rw2",
}


def md5(path: Path, chunk: int = 1 << 20) -> str:
    h = hashlib.md5()
    with path.open("rb") as f:
        while data := f.read(chunk):
            h.update(data)
    return h.hexdigest()


def exif_creation_time(path: Path) -> datetime | None:
    """Return the EXIF DateTimeOriginal (or DateTime) if available."""
    try:
        with Image.open(path) as img:
            exif_data = img._getexif()
            if not exif_data:
                return None
        tag_map = {v: k for k, v in TAGS.items()}
        for tag_name in ("DateTimeOriginal", "DateTimeDigitized", "DateTime"):
            tag_id = tag_map.get(tag_name)
            if tag_id and tag_id in exif_data:
                return datetime.strptime(exif_data[tag_id], "%Y:%m:%d %H:%M:%S")
    except Exception:
        pass
    return None


def photo_date(path: Path) -> datetime:
    """Best-effort creation date: EXIF first, then mtime."""
    dt = exif_creation_time(path)
    if dt:
        return dt
    return datetime.fromtimestamp(path.stat().st_mtime)


def safe_move(src: Path, dst_dir: Path) -> Path:
    """Move src into dst_dir, appending _2/_3/… if a name collision occurs."""
    dst_dir.mkdir(parents=True, exist_ok=True)
    dst = dst_dir / src.name
    if dst.exists() and dst != src:
        stem, suffix = src.stem, src.suffix
        counter = 2
        while dst.exists():
            dst = dst_dir / f"{stem}_{counter}{suffix}"
            counter += 1
    shutil.move(str(src), dst)
    return dst


def deduplicate(folder: Path) -> tuple[int, int]:
    """
    Walk *folder* (non-recursively at the top level first, then subfolders),
    collecting all photo files. For each group of identical files (same MD5)
    keep the first seen and move the rest to <folder>/_duplicates.

    Returns (total_photos, duplicates_moved).
    """
    duplicates_dir = folder / "_duplicates"
    seen: dict[str, Path] = {}
    all_photos: list[Path] = []

    for p in sorted(folder.rglob("*")):
        if p.is_file() and p.suffix.lower() in PHOTO_EXTENSIONS:
            # Don't process files already inside _duplicates or monthly folders
            if "_duplicates" in p.parts:
                continue
            all_photos.append(p)

    duplicates_moved = 0
    for p in all_photos:
        digest = md5(p)
        if digest in seen:
            dst = safe_move(p, duplicates_dir)
            print(f"  [dup]  {p.relative_to(folder)}  →  _duplicates/{dst.name}")
            duplicates_moved += 1
        else:
            seen[digest] = p

    return len(all_photos), duplicates_moved


def organize(folder: Path) -> tuple[int, int]:
    """
    Move each (non-duplicate) photo into a YYYYMM subfolder.
    Returns (moved, skipped_already_in_place).
    """
    moved = skipped = 0

    photos = [
        p for p in folder.rglob("*")
        if p.is_file()
        and p.suffix.lower() in PHOTO_EXTENSIONS
        and "_duplicates" not in p.parts
    ]

    for p in photos:
        dt = photo_date(p)
        target_dir = folder / dt.strftime("%Y%m")

        # Already in the correct monthly folder?
        if p.parent == target_dir:
            skipped += 1
            continue

        dst = safe_move(p, target_dir)
        print(f"  [move] {p.relative_to(folder)}  →  {target_dir.name}/{dst.name}")
        moved += 1

    return moved, skipped


def main():
    parser = argparse.ArgumentParser(description="Deduplicate and organise photos by month.")
    parser.add_argument("folder", help="Path to the OneDrive photos folder")
    parser.add_argument(
        "--dry-run", action="store_true",
        help="Print what would happen without moving any files"
    )
    args = parser.parse_args()

    folder = Path(args.folder).expanduser().resolve()
    if not folder.is_dir():
        print(f"Error: '{folder}' is not a directory.")
        sys.exit(1)

    if args.dry_run:
        print("DRY RUN — no files will be moved.\n")

    print(f"Folder: {folder}\n")

    # ── Step 1: deduplicate ──────────────────────────────────────────────────
    print("=== Step 1: Finding duplicates ===")
    if not args.dry_run:
        total, dups = deduplicate(folder)
        print(f"  Scanned {total} photos, moved {dups} duplicate(s) to _duplicates/\n")
    else:
        print("  (skipped in dry-run mode)\n")

    # ── Step 2: organise by month ────────────────────────────────────────────
    print("=== Step 2: Organising by month ===")
    if not args.dry_run:
        moved, skipped = organize(folder)
        print(f"\n  Moved {moved} photo(s), {skipped} already in correct folder.\n")
    else:
        # Dry-run: just preview dates
        photos = [
            p for p in folder.rglob("*")
            if p.is_file() and p.suffix.lower() in PHOTO_EXTENSIONS
        ]
        for p in photos:
            dt = photo_date(p)
            print(f"  {p.name}  →  {dt.strftime('%Y%m')}/")
        print()

    print("Done.")


if __name__ == "__main__":
    main()
