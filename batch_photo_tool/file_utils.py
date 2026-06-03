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


def expand_input_paths(paths: list[Path]) -> tuple[list[Path], int]:
    """Expand mixed file/folder inputs into supported image paths plus ignored count."""

    images: list[Path] = []
    ignored_count = 0
    for path in paths:
        if path.is_dir():
            folder_images = discover_images(path)
            ignored_count += _count_ignored_files(path)
            images.extend(folder_images)
        elif path.is_file() and path.suffix.lower() in SUPPORTED_INPUT_EXTENSIONS:
            images.append(path.resolve())
        else:
            ignored_count += 1
    return images, ignored_count


def merge_unique_images(existing: list[Path], candidates: list[Path]) -> list[Path]:
    """Append supported image candidates while preserving order and removing duplicates."""

    merged = [path.resolve() for path in existing if path.suffix.lower() in SUPPORTED_INPUT_EXTENSIONS]
    seen = {_dedupe_key(path) for path in merged}
    for candidate in candidates:
        resolved = candidate.resolve()
        if resolved.suffix.lower() not in SUPPORTED_INPUT_EXTENSIONS:
            continue
        key = _dedupe_key(resolved)
        if key in seen:
            continue
        merged.append(resolved)
        seen.add(key)
    return merged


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
    conflict_strategy: str = "rename",
) -> Path:
    """Build an output path for one processed image using the configured conflict strategy."""

    suffix = SUPPORTED_OUTPUT_FORMATS[output_format.upper()]
    stem_prefix = safe_filename(prefix, source_path.stem)
    base_name = f"{stem_prefix}_{sequence:0{max(digits, 1)}d}"
    candidate = output_dir / f"{base_name}{suffix}"
    if conflict_strategy in {"skip", "overwrite"}:
        return candidate
    collision = 1
    while candidate.exists():
        candidate = output_dir / f"{base_name}_{collision}{suffix}"
        collision += 1
    return candidate


def _dedupe_key(path: Path) -> str:
    return str(path).casefold()


def _count_ignored_files(folder: Path) -> int:
    return sum(
        1
        for path in folder.rglob("*")
        if path.is_file() and path.suffix.lower() not in SUPPORTED_INPUT_EXTENSIONS
    )
