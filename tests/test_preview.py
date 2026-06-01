from PIL import Image

from batch_photo_tool.preview import load_preview


def test_load_preview_returns_thumbnail_and_metadata(tmp_path):
    source = tmp_path / "source.jpg"
    Image.new("RGB", (800, 400), (120, 80, 40)).save(source)

    preview = load_preview(source, max_size=(200, 200))

    assert preview.path == source
    assert preview.width == 800
    assert preview.height == 400
    assert preview.format == "JPEG"
    assert preview.thumbnail.size == (200, 100)


def test_load_preview_reports_corrupt_image(tmp_path):
    source = tmp_path / "broken.jpg"
    source.write_text("not an image")

    preview = load_preview(source)

    assert preview.path == source
    assert preview.thumbnail is None
    assert preview.error
