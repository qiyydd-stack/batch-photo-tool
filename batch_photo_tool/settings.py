"""JSON-backed app settings and custom preset storage."""

from __future__ import annotations

import json
import sys
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from .models import ColorPreset, ProcessingOptions, WatermarkOptions


SETTINGS_FILENAME = "user_settings.json"


@dataclass
class AppSettings:
    """Persisted application settings."""

    options: ProcessingOptions | None = None
    custom_presets: dict[str, ColorPreset] | None = None

    def __post_init__(self) -> None:
        if self.custom_presets is None:
            self.custom_presets = {}


def default_settings_path() -> Path:
    """Return a writable settings path for source and frozen builds."""

    if getattr(sys, "frozen", False):
        return Path(sys.executable).resolve().parent / SETTINGS_FILENAME
    return Path(__file__).resolve().parents[1] / SETTINGS_FILENAME


def load_settings(path: Path | None = None) -> AppSettings:
    """Load settings from JSON, returning empty settings on missing/corrupt files."""

    path = path or default_settings_path()
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return AppSettings()

    if not isinstance(data, dict):
        return AppSettings()

    return AppSettings(
        options=_options_from_dict(data.get("options")),
        custom_presets=_presets_from_dict(data.get("custom_presets")),
    )


def save_settings(path: Path | None = None, settings: AppSettings | None = None) -> None:
    """Save settings to JSON."""

    path = path or default_settings_path()
    settings = settings or AppSettings()
    payload = {
        "options": _options_to_dict(settings.options) if settings.options else None,
        "custom_presets": {
            name: _preset_to_dict(preset) for name, preset in (settings.custom_presets or {}).items()
        },
    }
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")


def adjustment_preset_from_options(name: str, options: ProcessingOptions) -> ColorPreset:
    """Create a reusable adjustment preset from current processing options."""

    return ColorPreset(
        name=name,
        exposure=options.exposure,
        contrast=options.contrast,
        saturation=options.saturation,
        warmth=options.warmth,
        tint=options.tint,
        sharpness=options.sharpness,
    )


def _options_to_dict(options: ProcessingOptions) -> dict[str, Any]:
    return {
        "output_dir": str(options.output_dir),
        "output_format": options.output_format,
        "quality": options.quality,
        "preset_name": options.preset_name,
        "exposure": options.exposure,
        "contrast": options.contrast,
        "saturation": options.saturation,
        "warmth": options.warmth,
        "tint": options.tint,
        "sharpness": options.sharpness,
        "auto_white_balance": options.auto_white_balance,
        "distortion": options.distortion,
        "crop_width": options.crop_width,
        "crop_height": options.crop_height,
        "max_edge": options.max_edge,
        "rename_prefix": options.rename_prefix,
        "rename_start": options.rename_start,
        "rename_digits": options.rename_digits,
        "watermark": _watermark_to_dict(options.watermark),
    }


def _options_from_dict(data: Any) -> ProcessingOptions | None:
    if not isinstance(data, dict):
        return None
    watermark = _watermark_from_dict(data.get("watermark"))
    return ProcessingOptions(
        output_dir=Path(str(data.get("output_dir") or "processed")),
        output_format=str(data.get("output_format") or "JPEG"),
        quality=int(data.get("quality") or 88),
        preset_name=str(data.get("preset_name") or "自然增强"),
        exposure=float(data.get("exposure") or 0.0),
        contrast=float(data.get("contrast") or 1.0),
        saturation=float(data.get("saturation") or 1.0),
        warmth=float(data.get("warmth") or 0.0),
        tint=float(data.get("tint") or 0.0),
        sharpness=float(data.get("sharpness") or 1.0),
        auto_white_balance=bool(data.get("auto_white_balance") or False),
        distortion=float(data.get("distortion") or 0.0),
        crop_width=int(data.get("crop_width") or 0),
        crop_height=int(data.get("crop_height") or 0),
        max_edge=int(data.get("max_edge") or 0),
        rename_prefix=str(data.get("rename_prefix") or "photo"),
        rename_start=int(data.get("rename_start") or 1),
        rename_digits=int(data.get("rename_digits") or 3),
        watermark=watermark,
    )


def _watermark_to_dict(options: WatermarkOptions) -> dict[str, Any]:
    return {
        "enabled": options.enabled,
        "text": options.text,
        "image_path": str(options.image_path) if options.image_path else "",
        "position": options.position,
        "opacity": options.opacity,
        "size_percent": options.size_percent,
        "margin": options.margin,
    }


def _watermark_from_dict(data: Any) -> WatermarkOptions:
    if not isinstance(data, dict):
        return WatermarkOptions()
    image_path = data.get("image_path")
    return WatermarkOptions(
        enabled=bool(data.get("enabled") or False),
        text=str(data.get("text") or ""),
        image_path=Path(str(image_path)) if image_path else None,
        position=str(data.get("position") or "bottom-right"),
        opacity=float(data.get("opacity") or 0.45),
        size_percent=float(data.get("size_percent") or 0.12),
        margin=int(data.get("margin") or 24),
    )


def _preset_to_dict(preset: ColorPreset) -> dict[str, Any]:
    return {
        "name": preset.name,
        "exposure": preset.exposure,
        "contrast": preset.contrast,
        "saturation": preset.saturation,
        "warmth": preset.warmth,
        "tint": preset.tint,
        "sharpness": preset.sharpness,
        "grayscale": preset.grayscale,
    }


def _presets_from_dict(data: Any) -> dict[str, ColorPreset]:
    if not isinstance(data, dict):
        return {}
    presets: dict[str, ColorPreset] = {}
    for name, value in data.items():
        if not isinstance(value, dict):
            continue
        preset_name = str(value.get("name") or name)
        presets[preset_name] = ColorPreset(
            name=preset_name,
            exposure=float(value.get("exposure") or 0.0),
            contrast=float(value.get("contrast") or 1.0),
            saturation=float(value.get("saturation") or 1.0),
            warmth=float(value.get("warmth") or 0.0),
            tint=float(value.get("tint") or 0.0),
            sharpness=float(value.get("sharpness") or 1.0),
            grayscale=bool(value.get("grayscale") or False),
        )
    return presets
