import os
import sys
from pathlib import Path

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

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
