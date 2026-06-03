from pathlib import Path

from PIL import Image

from batch_photo_tool.file_utils import build_output_path, expand_input_paths, merge_unique_images
from batch_photo_tool.image_processor import process_batch, process_image, render_processed_preview
from batch_photo_tool.models import ProcessingOptions, WatermarkOptions
from batch_photo_tool.presets import get_preset, list_presets


def test_builtin_presets_include_natural_enhance():
    names = [preset.name for preset in list_presets()]

    assert "自然增强" in names
    assert get_preset("自然增强").exposure == 0.08


def test_unknown_preset_is_neutral_for_custom_gui_presets():
    preset = get_preset("My Custom Preset")

    assert preset.exposure == 0.0
    assert preset.contrast == 1.0
    assert preset.saturation == 1.0


def test_output_path_uses_prefix_sequence_and_format(tmp_path):
    existing = tmp_path / "photo_001.jpg"
    existing.write_bytes(b"existing")

    output = build_output_path(
        output_dir=tmp_path,
        source_path=Path("input.png"),
        output_format="JPEG",
        prefix="photo",
        sequence=1,
        digits=3,
    )

    assert output.name == "photo_001_1.jpg"


def test_output_path_respects_skip_existing_strategy(tmp_path):
    existing = tmp_path / "photo_001.jpg"
    existing.write_bytes(b"existing")

    output = build_output_path(
        output_dir=tmp_path,
        source_path=Path("input.png"),
        output_format="JPEG",
        prefix="photo",
        sequence=1,
        digits=3,
        conflict_strategy="skip",
    )

    assert output == existing


def test_output_path_respects_overwrite_strategy(tmp_path):
    existing = tmp_path / "photo_001.jpg"
    existing.write_bytes(b"existing")

    output = build_output_path(
        output_dir=tmp_path,
        source_path=Path("input.png"),
        output_format="JPEG",
        prefix="photo",
        sequence=1,
        digits=3,
        conflict_strategy="overwrite",
    )

    assert output == existing


def test_merge_unique_images_keeps_order_and_deduplicates_supported_files(tmp_path):
    first = tmp_path / "first.jpg"
    second = tmp_path / "second.png"
    duplicate = tmp_path / "FIRST.jpg"
    ignored = tmp_path / "notes.txt"
    for path in [first, second, duplicate, ignored]:
        path.write_text("x")

    merged = merge_unique_images([first], [second, duplicate, ignored, first])

    assert merged == [first.resolve(), second.resolve()]


def test_expand_input_paths_accepts_files_and_folders_with_ignored_count(tmp_path):
    folder = tmp_path / "folder"
    folder.mkdir()
    direct = tmp_path / "direct.jpg"
    nested = folder / "nested.png"
    ignored_file = tmp_path / "notes.txt"
    ignored_nested = folder / "notes.doc"
    for path in [direct, nested, ignored_file, ignored_nested]:
        path.write_text("x")
    missing = tmp_path / "missing.jpg"

    images, ignored_count = expand_input_paths([direct, folder, ignored_file, missing])

    assert images == [direct.resolve(), nested.resolve()]
    assert ignored_count == 3


def test_process_image_saves_generated_image_as_jpeg(tmp_path):
    source = tmp_path / "source.png"
    target_dir = tmp_path / "out"
    Image.new("RGB", (80, 60), (120, 100, 80)).save(source)

    options = ProcessingOptions(
        output_dir=target_dir,
        output_format="JPEG",
        quality=82,
        preset_name="暖色人像",
        exposure=0.05,
        contrast=1.1,
        saturation=1.2,
        max_edge=40,
        rename_prefix="edited",
    )

    result = process_image(source, options, sequence=7)

    assert result.success is True
    assert result.output_path is not None
    assert result.output_path.exists()
    assert result.output_path.suffix == ".jpg"
    with Image.open(result.output_path) as saved:
        assert max(saved.size) == 40


def test_process_image_skips_existing_output_when_strategy_is_skip(tmp_path):
    source = tmp_path / "source.jpg"
    output_dir = tmp_path / "out"
    output_dir.mkdir()
    existing = output_dir / "photo_001.jpg"
    Image.new("RGB", (80, 60), (120, 100, 80)).save(source)
    existing.write_bytes(b"keep-me")
    options = ProcessingOptions(
        output_dir=output_dir,
        output_format="JPEG",
        rename_prefix="photo",
        rename_start=1,
        rename_digits=3,
        conflict_strategy="skip",
    )

    result = process_image(source, options, sequence=1)

    assert result.success is False
    assert result.output_path == existing
    assert result.skipped is True
    assert existing.read_bytes() == b"keep-me"


def test_process_image_adds_square_canvas_and_border(tmp_path):
    source = tmp_path / "source.png"
    Image.new("RGB", (100, 50), (20, 80, 140)).save(source)
    options = ProcessingOptions(
        output_dir=tmp_path / "out",
        output_format="PNG",
        preset_name="Neutral",
        canvas_enabled=True,
        canvas_aspect_ratio="1:1",
        canvas_background="#ffffff",
        border_width=10,
    )

    result = process_image(source, options, sequence=1)

    assert result.success is True
    assert result.output_path is not None
    with Image.open(result.output_path) as saved:
        assert saved.size == (120, 120)
        assert saved.getpixel((0, 0)) == (255, 255, 255)
        assert saved.getpixel((60, 60)) == (20, 80, 140)


def test_process_image_crops_to_aspect_ratio(tmp_path):
    source = tmp_path / "source.png"
    Image.new("RGB", (200, 100), (50, 90, 130)).save(source)
    options = ProcessingOptions(
        output_dir=tmp_path / "out",
        output_format="PNG",
        preset_name="Neutral",
        crop_aspect_ratio="1:1",
    )

    result = process_image(source, options, sequence=1)

    assert result.success is True
    assert result.output_path is not None
    with Image.open(result.output_path) as saved:
        assert saved.size == (100, 100)


def test_render_processed_preview_returns_thumbnail_without_saving_output(tmp_path):
    source = tmp_path / "source.jpg"
    output_dir = tmp_path / "out"
    Image.new("RGB", (600, 300), (80, 120, 160)).save(source)
    options = ProcessingOptions(
        output_dir=output_dir,
        preset_name="高对比风光",
        exposure=0.1,
        saturation=1.15,
        max_edge=120,
        watermark=WatermarkOptions(enabled=True, text="Preview"),
    )

    preview = render_processed_preview(source, options, max_size=(200, 200))

    assert preview.size == (120, 60)
    assert preview.mode == "RGB"
    assert not output_dir.exists()


def test_process_batch_reports_missing_file_as_failure(tmp_path):
    options = ProcessingOptions(output_dir=tmp_path / "out")

    results = process_batch([tmp_path / "missing.jpg"], options)

    assert len(results) == 1
    assert results[0].success is False
    assert "missing.jpg" in results[0].source_path.name
    assert results[0].error


def test_text_watermark_processing_creates_output(tmp_path):
    source = tmp_path / "source.jpg"
    Image.new("RGB", (120, 80), (30, 80, 120)).save(source)
    options = ProcessingOptions(
        output_dir=tmp_path / "out",
        watermark=WatermarkOptions(enabled=True, text="Studio", opacity=0.6),
    )

    result = process_image(source, options, sequence=1)

    assert result.success is True
    assert result.output_path is not None
    assert result.output_path.exists()
