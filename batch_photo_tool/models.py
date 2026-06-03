"""Shared data models for batch photo processing."""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path


SUPPORTED_INPUT_EXTENSIONS = {".jpg", ".jpeg", ".png", ".webp", ".bmp", ".tif", ".tiff"}
SUPPORTED_OUTPUT_FORMATS = {"JPEG": ".jpg", "PNG": ".png", "WEBP": ".webp"}


@dataclass(frozen=True)
class ColorPreset:
    """A named set of visual adjustment defaults."""

    name: str
    exposure: float = 0.0
    contrast: float = 1.0
    saturation: float = 1.0
    warmth: float = 0.0
    tint: float = 0.0
    sharpness: float = 1.0
    grayscale: bool = False


@dataclass
class WatermarkOptions:
    """Options for text or image watermark rendering."""

    enabled: bool = False
    text: str = ""
    image_path: Path | None = None
    position: str = "bottom-right"
    opacity: float = 0.45
    size_percent: float = 0.12
    margin: int = 24


@dataclass
class ProcessingOptions:
    """All options needed to process one batch of images."""

    output_dir: Path
    output_format: str = "JPEG"
    quality: int = 88
    preset_name: str = "自然增强"
    exposure: float = 0.0
    contrast: float = 1.0
    saturation: float = 1.0
    warmth: float = 0.0
    tint: float = 0.0
    sharpness: float = 1.0
    auto_white_balance: bool = False
    distortion: float = 0.0
    crop_aspect_ratio: str = "不裁剪"
    crop_width: int = 0
    crop_height: int = 0
    max_edge: int = 0
    rename_prefix: str = "photo"
    rename_start: int = 1
    rename_digits: int = 3
    conflict_strategy: str = "rename"
    canvas_enabled: bool = False
    canvas_aspect_ratio: str = "原图"
    canvas_background: str = "#ffffff"
    border_width: int = 0
    watermark: WatermarkOptions = field(default_factory=WatermarkOptions)


@dataclass
class ProcessingResult:
    """Result for one source file."""

    source_path: Path
    success: bool
    output_path: Path | None = None
    error: str = ""
    skipped: bool = False
