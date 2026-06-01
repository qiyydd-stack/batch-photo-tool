"""Image preview helpers independent of the Qt user interface."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

from PIL import Image, ImageOps


@dataclass
class ImagePreview:
    """Thumbnail and metadata for one image preview request."""

    path: Path
    width: int = 0
    height: int = 0
    format: str = ""
    thumbnail: Image.Image | None = None
    error: str = ""


def load_preview(path: Path, max_size: tuple[int, int] = (420, 320)) -> ImagePreview:
    """Load a small thumbnail plus metadata, returning errors instead of raising."""

    try:
        with Image.open(path) as opened:
            image_format = opened.format or ""
            width, height = opened.size
            thumbnail = ImageOps.exif_transpose(opened).convert("RGB")
            thumbnail.thumbnail(max_size, Image.Resampling.LANCZOS)
            thumbnail.load()
        return ImagePreview(path=path, width=width, height=height, format=image_format, thumbnail=thumbnail)
    except Exception as exc:
        return ImagePreview(path=path, error=str(exc))
