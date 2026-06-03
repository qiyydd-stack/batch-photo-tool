import os
import sys
from pathlib import Path

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from PIL import Image  # noqa: E402
from PySide6.QtWidgets import QApplication  # noqa: E402

import batch_photo_tool.gui as gui_module  # noqa: E402
from batch_photo_tool.gui import MainWindow  # noqa: E402


def get_app():
    app = QApplication.instance()
    if app is None:
        app = QApplication(sys.argv)
    return app


def test_footer_groups_processing_and_output_shortcuts():
    get_app()
    window = MainWindow()

    assert window.processing_actions_panel.layout().count() == 2
    assert window.output_shortcuts_panel.layout().count() == 3


def test_status_text_reports_progress_and_output_directory(tmp_path, monkeypatch):
    get_app()
    window = MainWindow()
    monkeypatch.setattr(
        gui_module.QMessageBox,
        "question",
        lambda *args, **kwargs: gui_module.QMessageBox.StandardButton.Ok,
    )

    window.input_files = [tmp_path / "first.jpg", tmp_path / "second.jpg"]
    window.progress.setRange(0, len(window.input_files))
    window._set_processing_status(0, len(window.input_files))

    assert window.status_label.text() == "正在处理 0/2"

    window._on_worker_progress(1, 2)

    assert window.status_label.text() == "正在处理 1/2"

    output_dir = tmp_path / "out"
    report_path = output_dir / "batch_report.csv"
    latest_output = output_dir / "edited.jpg"
    window._on_worker_finished(
        1,
        0,
        False,
        str(output_dir),
        str(report_path),
        str(latest_output),
    )

    assert window.status_label.text() == f"处理完成，输出目录：{Path(output_dir)}"

    window._on_worker_finished(1, 0, True, str(output_dir), "", "")

    assert window.status_label.text() == f"已停止，输出目录：{Path(output_dir)}"


def test_preview_panel_shows_original_and_processed_side_by_side(tmp_path):
    get_app()
    window = MainWindow()
    source = tmp_path / "source.jpg"
    Image.new("RGB", (160, 80), (90, 120, 150)).save(source)
    window.output_edit.setText(str(tmp_path / "out"))
    window._set_file_queue([source])
    window.file_list.setCurrentRow(0)

    window.update_preview()

    assert window.original_preview_image.pixmap() is not None
    assert not window.original_preview_image.pixmap().isNull()
    assert "source.jpg" in window.original_preview_meta.text()
    assert window.processed_preview_image.text()

    window.update_processed_preview()

    assert window.processed_preview_image.pixmap() is not None
    assert not window.processed_preview_image.pixmap().isNull()
    assert "source.jpg" in window.processed_preview_meta.text()
