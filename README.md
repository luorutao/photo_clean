# photo_clean

A Python script that cleans and organizes a photo folder in two steps:

1. **Deduplication** — detects exact duplicate photos using MD5 hashing and moves them to a `_duplicates/` subfolder for safe review.
2. **Monthly organization** — moves each photo into a `YYYYMM/` subfolder (e.g. `202504/`) based on its EXIF creation date, falling back to the file's modification time if no EXIF data is present.

Originally designed for use with OneDrive photo folders, but works with any local directory.

---

## Requirements

- Python 3.10+
- [Pillow](https://pillow.readthedocs.io/)

```bash
pip install Pillow
```

---

## Usage

```bash
python organize_photos.py <path-to-folder> [--dry-run]
```

### Arguments

| Argument | Description |
|---|---|
| `<path-to-folder>` | Path to the folder containing your photos |
| `--dry-run` | Preview what would happen without moving any files |

### Examples

**Preview only (no files moved):**
```bash
python organize_photos.py ~/OneDrive/Photos --dry-run
```

**Run for real:**
```bash
python organize_photos.py ~/OneDrive/Photos
```

**Using a full path:**
```bash
python organize_photos.py "/Users/yourname/Library/CloudStorage/OneDrive-Personal/Photos"
```

---

## How It Works

### Step 1 — Duplicate Detection

The script recursively scans the folder and computes an **MD5 hash** of every photo file. Files with identical hashes are exact duplicates regardless of filename.

- The **first occurrence** of each file is kept in place.
- All subsequent duplicates are moved to a `_duplicates/` subfolder inside your photos folder.
- Nothing is permanently deleted — you can review `_duplicates/` and remove them manually when you're confident.

### Step 2 — Monthly Organization

Each remaining photo is moved into a subfolder named `YYYYMM` (e.g. `202504` for April 2025).

The date is determined in the following priority order:

| Priority | Source | Description |
|---|---|---|
| 1st | `DateTimeOriginal` | EXIF tag set by the camera at capture time |
| 2nd | `DateTimeDigitized` | EXIF tag set when the image was digitized |
| 3rd | `DateTime` | General EXIF date tag |
| 4th | File modification time | Used when no EXIF data is available |

If the target monthly folder does not exist, it is created automatically. If a filename collision occurs in the destination, the script appends `_2`, `_3`, etc. to avoid overwriting files.

---

## Supported File Types

| Category | Extensions |
|---|---|
| Common | `.jpg`, `.jpeg`, `.png`, `.gif`, `.bmp`, `.webp` |
| TIFF | `.tiff`, `.tif` |
| Apple | `.heic`, `.heif` |
| RAW | `.raw`, `.cr2` (Canon), `.nef` (Nikon), `.arw` (Sony), `.dng`, `.orf` (Olympus), `.rw2` (Panasonic) |

---

## Output Structure

Before running:
```
Photos/
├── IMG_001.jpg
├── IMG_001_copy.jpg     ← duplicate of IMG_001.jpg
├── IMG_002.heic
├── vacation.png
└── old_scan.tiff
```

After running:
```
Photos/
├── _duplicates/
│   └── IMG_001_copy.jpg
├── 202504/
│   ├── IMG_001.jpg
│   └── IMG_002.heic
├── 202308/
│   └── vacation.png
└── 202001/
    └── old_scan.tiff
```

---

## Notes

- **Non-destructive by default** — duplicates are moved, not deleted.
- **Safe moves** — filename collisions are resolved automatically; no files are ever silently overwritten.
- **OneDrive compatible** — since changes are made to the local synced folder, OneDrive will automatically reflect them in the cloud.
- The `_duplicates/` folder itself is excluded from all processing to prevent re-scanning.

---

## License

MIT
