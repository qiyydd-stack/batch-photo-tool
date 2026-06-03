import os
import sys

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from PySide6.QtWidgets import QApplication  # noqa: E402

import batch_photo_tool.gui as gui_module  # noqa: E402
from batch_photo_tool.gui import MainWindow  # noqa: E402


def get_app():
    app = QApplication.instance()
    if app is None:
        app = QApplication(sys.argv)
    return app


def test_batch_confirmation_message_summarizes_key_options(tmp_path):
    get_app()
    window = MainWindow()
    output_dir = tmp_path / "out"
    window.output_edit.setText(str(output_dir))
    window.format_combo.setCurrentText("WEBP")
    window.quality_spin.setValue(82)
    window.prefix_edit.setText("studio")
    window.start_spin.setValue(5)
    window.digits_spin.setValue(4)
    window.watermark_check.setChecked(True)
    window.watermark_text.setText("Brand")
    options = window._collect_options()

    message = window._build_batch_confirmation_message(options, file_count=12)

    assert "12" in message
    assert str(output_dir) in message
    assert "WEBP" in message
    assert "82" in message
    assert window.preset_combo.currentText() in message
    assert "studio" in message
    assert "5" in message
    assert "Brand" in message


def test_start_processing_stops_when_confirmation_is_cancelled(tmp_path, monkeypatch):
    get_app()
    window = MainWindow()
    window.input_files = [tmp_path / "first.jpg"]
    window.output_edit.setText(str(tmp_path / "out"))
    window.progress.setRange(0, 1)
    window.progress.setValue(0)
    monkeypatch.setattr(
        gui_module.QMessageBox,
        "question",
        lambda *args, **kwargs: gui_module.QMessageBox.StandardButton.No,
    )

    window.start_processing()

    assert window.worker is None
    assert window.start_button.isEnabled()
    assert not window.stop_button.isEnabled()
    assert window.progress.value() == 0


def test_output_template_applies_common_export_settings():
    get_app()
    window = MainWindow()

    window.output_template_combo.setCurrentText("WebP 轻量图")

    assert window.format_combo.currentText() == "WEBP"
    assert window.quality_spin.value() == 78
    assert window.max_edge_spin.value() == 1920
    assert window.prefix_edit.text() == "web"

    window.output_template_combo.setCurrentText("社交平台压缩")

    assert window.format_combo.currentText() == "JPEG"
    assert window.quality_spin.value() == 82
    assert window.max_edge_spin.value() == 2048
    assert window.prefix_edit.text() == "share"


def test_collect_options_includes_conflict_strategy(tmp_path):
    get_app()
    window = MainWindow()
    window.output_edit.setText(str(tmp_path / "out"))
    window.conflict_strategy_combo.setCurrentText("跳过已有文件")

    options = window._collect_options()

    assert options.conflict_strategy == "skip"


def test_collect_options_includes_canvas_settings(tmp_path):
    get_app()
    window = MainWindow()
    window.output_edit.setText(str(tmp_path / "out"))
    window.canvas_enabled_check.setChecked(True)
    window.canvas_ratio_combo.setCurrentText("4:5")
    window.canvas_background_edit.setText("#eeeeee")
    window.border_width_spin.setValue(24)

    options = window._collect_options()

    assert options.canvas_enabled is True
    assert options.canvas_aspect_ratio == "4:5"
    assert options.canvas_background == "#eeeeee"
    assert options.border_width == 24


def test_collect_options_includes_crop_aspect_ratio(tmp_path):
    get_app()
    window = MainWindow()
    window.output_edit.setText(str(tmp_path / "out"))
    window.crop_ratio_combo.setCurrentText("4:5")

    options = window._collect_options()

    assert options.crop_aspect_ratio == "4:5"


def test_finished_summary_opens_report_when_batch_has_failures(tmp_path, monkeypatch):
    get_app()
    window = MainWindow()
    report_path = tmp_path / "batch_report.csv"
    report_path.write_text("status,error", encoding="utf-8")
    opened_paths = []
    monkeypatch.setattr(
        gui_module.QMessageBox,
        "question",
        lambda *args, **kwargs: gui_module.QMessageBox.StandardButton.Open,
    )
    monkeypatch.setattr(gui_module.os, "startfile", lambda path: opened_paths.append(path))

    window._show_batch_finished_summary(
        success_count=2,
        failed_count=1,
        stopped=False,
        output_dir=str(tmp_path),
        report_path=str(report_path),
        latest_output_name="edited.jpg",
    )

    assert opened_paths == [report_path]


def test_finished_summary_opens_output_folder_when_batch_has_no_failures(tmp_path, monkeypatch):
    get_app()
    window = MainWindow()
    report_path = tmp_path / "batch_report.csv"
    report_path.write_text("status,error", encoding="utf-8")
    opened_paths = []
    monkeypatch.setattr(
        gui_module.QMessageBox,
        "question",
        lambda *args, **kwargs: gui_module.QMessageBox.StandardButton.Open,
    )
    monkeypatch.setattr(gui_module.os, "startfile", lambda path: opened_paths.append(path))

    window._show_batch_finished_summary(
        success_count=3,
        failed_count=0,
        stopped=False,
        output_dir=str(tmp_path),
        report_path=str(report_path),
        latest_output_name="edited.jpg",
    )

    assert opened_paths == [tmp_path]
