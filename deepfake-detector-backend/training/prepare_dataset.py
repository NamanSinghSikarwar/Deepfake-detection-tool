"""
training/prepare_dataset.py
════════════════════════════════════════════════════════════════════
Organises your labeled images into the folder structure that
train_model.py expects, and produces a summary report.

STEP 1 — Collect images
───────────────────────
Put images into these two folders (create them if they don't exist):

    training/data/real/          ← photos you KNOW are real
    training/data/ai_generated/  ← images you KNOW are AI-generated

Accepted formats: .jpg  .jpeg  .png  .webp  .bmp

Minimum recommended:  30 images per class  (60 total)
Good accuracy target: 100+ images per class (200+ total)
Excellent:            500+ images per class

Where to get labeled data fast
───────────────────────────────
REAL images:
  • Your own phone camera roll
  • Unsplash (https://unsplash.com) — download originals
  • Wikimedia Commons — labelled photography

AI-GENERATED images:
  • ThisPersonDoesNotExist.com — GAN faces (save with right-click)
  • Lexica.art — Stable Diffusion images (free download)
  • Adobe Firefly / Midjourney — anything you generated yourself
  • The images your app incorrectly classified as Real (rename + move here)

STEP 2 — Run this script
────────────────────────
  python training/prepare_dataset.py

It will:
  1. Scan both folders and report image counts
  2. Flag any corrupt files
  3. Warn if the class balance is too skewed (>3:1 ratio)
  4. Print a readiness verdict for training
════════════════════════════════════════════════════════════════════
"""

import os
import sys
from pathlib import Path
from PIL import Image

# ── Paths ─────────────────────────────────────────────────────────
SCRIPT_DIR   = Path(__file__).parent
DATA_DIR     = SCRIPT_DIR / "data"
REAL_DIR     = DATA_DIR / "real"
FAKE_DIR     = DATA_DIR / "ai_generated"
VALID_EXT    = {".jpg", ".jpeg", ".png", ".webp", ".bmp"}

def scan_folder(folder: Path, label: str) -> list[Path]:
    """Return list of valid image paths, printing issues as found."""
    if not folder.exists():
        print(f"  ✗ Folder missing: {folder}")
        print(f"    Create it and add {label} images.")
        return []

    all_files  = [f for f in folder.iterdir() if f.is_file()]
    valid      = []
    corrupt    = []
    wrong_ext  = []

    for f in all_files:
        if f.suffix.lower() not in VALID_EXT:
            wrong_ext.append(f.name)
            continue
        try:
            with Image.open(f) as img:
                img.verify()
            valid.append(f)
        except Exception:
            corrupt.append(f.name)

    print(f"\n  [{label}]  →  {folder}")
    print(f"    Valid images : {len(valid)}")

    if wrong_ext:
        print(f"    Skipped (wrong extension) : {len(wrong_ext)}")
        for name in wrong_ext[:5]:
            print(f"      • {name}")
        if len(wrong_ext) > 5:
            print(f"      … and {len(wrong_ext)-5} more")

    if corrupt:
        print(f"    ✗ Corrupt / unreadable    : {len(corrupt)}")
        for name in corrupt:
            print(f"      • {name}")

    return valid


def main():
    print("=" * 60)
    print("  VerifyAI — Dataset Preparation Check")
    print("=" * 60)

    real_images = scan_folder(REAL_DIR, "REAL")
    fake_images = scan_folder(FAKE_DIR, "AI-GENERATED")

    total = len(real_images) + len(fake_images)

    print("\n" + "─" * 60)
    print(f"  Total usable images : {total}")
    print(f"  Real                : {len(real_images)}")
    print(f"  AI-Generated        : {len(fake_images)}")

    # ── Class balance check ──────────────────────────────────────
    issues = []

    if len(real_images) == 0 or len(fake_images) == 0:
        issues.append("✗ One class has 0 images — training cannot start.")
    else:
        ratio = max(len(real_images), len(fake_images)) / \
                min(len(real_images), len(fake_images))
        if ratio > 3:
            issues.append(
                f"⚠ Class imbalance ratio is {ratio:.1f}:1  (ideal < 3:1). "
                "The minority class will be under-represented."
            )
        if min(len(real_images), len(fake_images)) < 20:
            issues.append(
                "⚠ Fewer than 20 images in one class. "
                "Add more data for reliable fine-tuning."
            )
        if total < 60:
            issues.append(
                f"⚠ Only {total} total images. "
                "60+ recommended; 200+ preferred."
            )

    print()
    if issues:
        for issue in issues:
            print(f"  {issue}")
    else:
        print("  ✓ Dataset looks good — ready to train!")
        print()
        print("  Next step:")
        print("    python training/train_model.py")

    print()
    print("  Add the misclassified images from your app to the correct folder:")
    print(f"    Real photos  →  {REAL_DIR}")
    print(f"    AI images    →  {FAKE_DIR}")
    print("=" * 60)


if __name__ == "__main__":
    main()
