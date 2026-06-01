"""Watermark rendering helpers."""

from __future__ import annotations

from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

from .models import WatermarkOptions


def apply_watermark(image: Image.Image, options: WatermarkOptions) -> Image.Image:
    """Apply text or image watermark to an image and return a new image."""

    if not options.enabled:
        return image

    base = image.convert("RGBA")
    overlay = Image.new("RGBA", base.size, (0, 0, 0, 0))
    if options.image_path:
        _draw_image_watermark(overlay, Path(options.image_path), options)
    elif options.text.strip():
        _draw_text_watermark(overlay, options)
    else:
        return image
    combined = Image.alpha_composite(base, overlay)
    return combined.convert(image.mode if image.mode in {"RGB", "RGBA"} else "RGB")


def _draw_text_watermark(overlay: Image.Image, options: WatermarkOptions) -> None:
    draw = ImageDraw.Draw(overlay)
    font_size = max(12, int(min(overlay.size) * options.size_percent))
    try:
        font = ImageFont.truetype("arial.ttf", font_size)
    except OSError:
        font = ImageFont.load_default()
    text = options.text.strip()
    box = draw.textbbox((0, 0), text, font=font)
    width = box[2] - box[0]
    height = box[3] - box[1]
    x, y = _position_for(overlay.size, (width, height), options.position, options.margin)
    alpha = int(255 * max(0.0, min(options.opacity, 1.0)))
    draw.text((x, y), text, fill=(255, 255, 255, alpha), font=font)


def _draw_image_watermark(overlay: Image.Image, image_path: Path, options: WatermarkOptions) -> None:
    if not image_path.exists():
        raise FileNotFoundError(f"Watermark image not found: {image_path}")
    mark = Image.open(image_path).convert("RGBA")
    target_width = max(1, int(overlay.width * options.size_percent))
    ratio = target_width / mark.width
    mark = mark.resize((target_width, max(1, int(mark.height * ratio))), Image.Resampling.LANCZOS)
    alpha = mark.getchannel("A").point(lambda value: int(value * max(0.0, min(options.opacity, 1.0))))
    mark.putalpha(alpha)
    x, y = _position_for(overlay.size, mark.size, options.position, options.margin)
    overlay.alpha_composite(mark, (x, y))


def _position_for(canvas: tuple[int, int], item: tuple[int, int], position: str, margin: int) -> tuple[int, int]:
    canvas_w, canvas_h = canvas
    item_w, item_h = item
    positions = {
        "top-left": (margin, margin),
        "top-right": (canvas_w - item_w - margin, margin),
        "bottom-left": (margin, canvas_h - item_h - margin),
        "center": ((canvas_w - item_w) // 2, (canvas_h - item_h) // 2),
        "bottom-right": (canvas_w - item_w - margin, canvas_h - item_h - margin),
    }
    x, y = positions.get(position, positions["bottom-right"])
    return max(0, x), max(0, y)

