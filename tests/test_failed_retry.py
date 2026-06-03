from pathlib import Path

import os
import sys

from PIL import Image
from PySide6.QtWidgets import QApplication

import batch_photo_tool.gui as gui_module
from batch_photo_tool.gui import MainWindow
from batch_photo_tool.reporting import BatchReportRow, read_failed_source_paths, write_batch_report

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")


def get_app():
    app = QApplication.instance()
    if app is None:
        app = QApplication(sys.argv)
    return app


def test_read_failed_source_paths_returns_failed_rows_only(tmp_path):
    success = tmp_path / "success.jpg"
    failed = tmp_path / "failed.jpg"
    skipped = tmp_path / "skipped.jpg"
    report_path = tmp_path / "batch_report.csv"
    write_batch_report(
        report_path,
        [
            BatchReportRow(success, tmp_path / "out.jpg", "success", "", 0.1),
            BatchReportRow(failed, None, "failed", "broken", 0.2),
            BatchReportRow(skipped, None, "skipped", "exists", 0.0),
        ],
    )

    assert read_failed_source_paths(report_path) == [failed]


def test_read_failed_source_paths_accepts_chinese_failed_status(tmp_path):
    failed = tmp_path / "failed.jpg"
    report_path = tmp_path / "batch_report.csv"
    write_batch_report(report_path, [BatchReportRow(failed, None, "失败", "broken", 0.2)])

    assert read_failed_source_paths(report_path) == [failed]


def test_retry_failed_from_latest_report_adds_existing_failed_sources(tmp_path, monkeypatch):
    get_app()
    window = MainWindow()
    existing_failed = tmp_path / "existing_failed.jpg"
    missing_failed = tmp_path / "missing_failed.jpg"
    Image.new("RGB", (20, 20), (100, 120, 140)).save(existing_failed)
    report_path = tmp_path / "batch_report.csv"
    write_batch_report(
        report_path,
        [
            BatchReportRow(existing_failed, None, "failed", "broken", 0.2),
            BatchReportRow(missing_failed, None, "failed", "missing", 0.0),
        ],
    )
    messages = []
    monkeypatch.setattr(gui_module.QMessageBox, "information", lambda *args: messages.append(args))
    window.latest_report_path = report_path

    window.retry_failed_from_latest_report()

    assert window.input_files == [existing_failed.resolve()]
    assert "existing_failed.jpg" in window.file_list.item(0).text()
    assert messages
