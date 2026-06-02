from pathlib import Path

import sys

from batch_photo_tool.models import ColorPreset, ProcessingOptions, WatermarkOptions
from batch_photo_tool.settings import AppSettings, default_settings_path, load_settings, save_settings


def test_settings_round_trip_processing_options_and_custom_presets(tmp_path):
    settings_path = tmp_path / "settings.json"
    options = ProcessingOptions(
        output_dir=tmp_path / "out",
        output_format="WEBP",
        quality=76,
        preset_name="My Look",
        exposure=0.25,
        contrast=1.2,
        saturation=0.9,
        warmth=0.1,
        tint=-0.05,
        sharpness=1.3,
        auto_white_balance=True,
        distortion=0.2,
        crop_width=1200,
        crop_height=800,
        max_edge=1600,
        rename_prefix="trip",
        rename_start=12,
        rename_digits=4,
        watermark=WatermarkOptions(enabled=True, text="Studio", position="top-left", opacity=0.7),
    )
    settings = AppSettings(
        options=options,
        custom_presets={
            "My Look": ColorPreset(
                "My Look",
                exposure=0.25,
                contrast=1.2,
                saturation=0.9,
                warmth=0.1,
                tint=-0.05,
                sharpness=1.3,
            )
        },
    )

    save_settings(settings_path, settings)
    loaded = load_settings(settings_path)

    assert loaded.options is not None
    assert loaded.options.output_dir == tmp_path / "out"
    assert loaded.options.output_format == "WEBP"
    assert loaded.options.watermark.enabled is True
    assert loaded.options.watermark.text == "Studio"
    assert loaded.custom_presets["My Look"].contrast == 1.2


def test_load_settings_returns_empty_settings_for_missing_or_corrupt_file(tmp_path):
    missing = load_settings(tmp_path / "missing.json")
    assert missing.options is None
    assert missing.custom_presets == {}

    corrupt_path = tmp_path / "settings.json"
    corrupt_path.write_text("{not valid json", encoding="utf-8")
    corrupt = load_settings(corrupt_path)

    assert corrupt.options is None
    assert corrupt.custom_presets == {}


def test_default_settings_path_uses_exe_directory_when_frozen(monkeypatch, tmp_path):
    executable = tmp_path / "BatchPhotoTool.exe"
    monkeypatch.setattr(sys, "frozen", True, raising=False)
    monkeypatch.setattr(sys, "executable", str(executable))

    assert default_settings_path() == tmp_path / "user_settings.json"
