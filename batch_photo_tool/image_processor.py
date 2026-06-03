"""Core image processing pipeline."""

from __future__ import annotations

from pathlib import Path

import cv2
import numpy as np
from PIL import Image, ImageEnhance, ImageOps

from .file_utils import build_output_path
from .models import ProcessingOptions, ProcessingResult, SUPPORTED_OUTPUT_FORMATS
from .presets import get_preset
from .watermark import apply_watermark


def process_batch(paths: list[Path], options: ProcessingOptions) -> list[ProcessingResult]:
    """Process many images and capture per-file failures."""

    results: list[ProcessingResult] = []
    for index, path in enumerate(paths, start=options.rename_start):
        try:
            results.append(process_image(path, options, index))
        except Exception as exc:
            results.append(ProcessingResult(source_path=path, success=False, error=str(exc)))
    return results


def process_image(path: Path, options: ProcessingOptions, sequence: int) -> ProcessingResult:
    """Process one image and save it to the configured output directory."""

    options.output_dir.mkdir(parents=True, exist_ok=True)
    output_format = options.output_format.upper()
    if output_format not in SUPPORTED_OUTPUT_FORMATS:
        raise ValueError(f"Unsupported output format: {options.output_format}")

    image = _process_image_in_memory(path, options)
    output_path = build_output_path(
        output_dir=options.output_dir,
        source_path=path,
        output_format=output_format,
        prefix=options.rename_prefix,
        sequence=sequence,
        digits=options.rename_digits,
        conflict_strategy=options.conflict_strategy,
    )
    if options.conflict_strategy == "skip" and output_path.exists():
        return ProcessingResult(
            source_path=path,
            success=False,
            output_path=output_path,
            error="Output exists; skipped by conflict strategy.",
            skipped=True,
        )
    save_kwargs = _save_kwargs(output_format, options.quality)
    image.save(output_path, format=output_format, **save_kwargs)
    return ProcessingResult(source_path=path, success=True, output_path=output_path)


def render_processed_preview(
    path: Path, options: ProcessingOptions, max_size: tuple[int, int] = (420, 320)
) -> Image.Image:
    """Render a processed thumbnail in memory without writing output files."""

    image = _process_image_in_memory(path, options)
    image.thumbnail(max_size, Image.Resampling.LANCZOS)
    return image.copy()


def _process_image_in_memory(path: Path, options: ProcessingOptions) -> Image.Image:
    if not path.exists():
        raise FileNotFoundError(f"Source image not found: {path}")

    with Image.open(path) as opened:
        image = ImageOps.exif_transpose(opened).convert("RGB")

    image = _apply_color_pipeline(image, options)
    if abs(options.distortion) > 0.001:
        image = _correct_distortion(image, options.distortion)
    image = _crop_and_resize(image, options.crop_width, options.crop_height, options.max_edge)
    return apply_watermark(image, options.watermark).convert("RGB")


def _apply_color_pipeline(image: Image.Image, options: ProcessingOptions) -> Image.Image:
    preset = get_preset(options.preset_name)
    exposure = preset.exposure + options.exposure
    contrast = preset.contrast * options.contrast
    saturation = preset.saturation * options.saturation
    warmth = preset.warmth + options.warmth
    tint = preset.tint + options.tint
    sharpness = preset.sharpness * options.sharpness

    if options.auto_white_balance:
        image = _auto_white_balance(image)
    image = _apply_exposure(image, exposure)
    image = _apply_channel_balance(image, warmth, tint)
    image = ImageEnhance.Contrast(image).enhance(max(0.05, contrast))
    image = ImageEnhance.Color(image).enhance(max(0.0, saturation))
    image = ImageEnhance.Sharpness(image).enhance(max(0.0, sharpness))
    if preset.grayscale:
        image = ImageOps.grayscale(image).convert("RGB")
    return image


def _apply_exposure(image: Image.Image, exposure: float) -> Image.Image:
    factor = 2 ** exposure
    return ImageEnhance.Brightness(image).enhance(max(0.05, factor))


def _apply_channel_balance(image: Image.Image, warmth: float, tint: float) -> Image.Image:
    arr = np.asarray(image).astype(np.float32)
    arr[:, :, 0] *= 1.0 + warmth
    arr[:, :, 2] *= 1.0 - warmth
    arr[:, :, 1] *= 1.0 + tint
    return Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8), "RGB")


def _auto_white_balance(image: Image.Image) -> Image.Image:
    arr = np.asarray(image).astype(np.float32)
    means = arr.reshape(-1, 3).mean(axis=0)
    gray = means.mean()
    gains = gray / np.maximum(means, 1.0)
    balanced = arr * gains
    return Image.fromarray(np.clip(balanced, 0, 255).astype(np.uint8), "RGB")


def _correct_distortion(image: Image.Image, strength: float) -> Image.Image:
    arr = cv2.cvtColor(np.asarray(image), cv2.COLOR_RGB2BGR)
    height, width = arr.shape[:2]
    camera = np.array([[width, 0, width / 2], [0, width, height / 2], [0, 0, 1]], dtype=np.float32)
    distortion = np.array([strength * -0.35, strength * 0.12, 0, 0], dtype=np.float32)
    corrected = cv2.undistort(arr, camera, distortion)
    return Image.fromarray(cv2.cvtColor(corrected, cv2.COLOR_BGR2RGB))


def _crop_and_resize(image: Image.Image, crop_width: int, crop_height: int, max_edge: int) -> Image.Image:
    if crop_width > 0 and crop_height > 0:
        image = ImageOps.fit(image, (crop_width, crop_height), Image.Resampling.LANCZOS, centering=(0.5, 0.5))
    if max_edge > 0 and max(image.size) > max_edge:
        image.thumbnail((max_edge, max_edge), Image.Resampling.LANCZOS)
    return image


def _save_kwargs(output_format: str, quality: int) -> dict[str, object]:
    quality = max(1, min(int(quality), 100))
    if output_format == "JPEG":
        return {"quality": quality, "optimize": True, "progressive": True}
    if output_format == "WEBP":
        return {"quality": quality, "method": 6}
    if output_format == "PNG":
        return {"optimize": True, "compress_level": 9}
    return {}
