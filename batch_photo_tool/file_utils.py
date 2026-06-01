"""File discovery and output naming helpers."""

from __future__ import annotations

import re
from pathlib import Path

from .models import SUPPORTED_INPUT_EXTENSIONS, SUPPORTED_OUTPUT_FORMATS


def discover_images(folder: Path) -> list[Path]:
    """Find supported images below a folder in stable name order."""

    return sorted(
        (path for path in folder.rglob("*") if path.is_file() and path.suffix.lower() in SUPPORTED_INPUT_EXTENSIONS),
        key=lambda item: str(item).lower(),
    )


def safe_filename(value: str, fallback: str = "photo") -> str:
    """Return a Windows-safe filename stem."""

    cleaned = re.sub(r'[<>:"/\\|?*\x00-\x1f]+', "_", value.strip())
    cleaned = cleaned.strip(" ._")
    return cleaned or fallback


def build_output_path(
    output_dir: Path,
    source_path: Path,
    output_format: str,
    prefix: str,
    sequence: int,
    digits: int,
) -> Path:
    """Build a collision-safe output path for one processed image."""

    suffix = SUPPORTED_OUTPUT_FORMATS[output_format.upper()]
    stem_prefix = safe_filename(prefix, source_path.stem)
    base_name = f"{stem_prefix}_{sequence:0{max(digits, 1)}d}"
    candidate = output_dir / f"{base_name}{suffix}"
    collision = 1
    while candidate.exists():
        candidate = output_dir / f"{base_name}_{collision}{suffix}"
        collision += 1
    return candidate

