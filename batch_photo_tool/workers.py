"""Background workers for batch photo processing."""

from __future__ import annotations

from pathlib import Path
import time

from PySide6.QtCore import QObject, Signal, Slot

from .image_processor import process_image
from .models import ProcessingOptions
from .reporting import BatchReportRow, build_report_path, write_batch_report


class BatchWorker(QObject):
    """Run batch processing away from the GUI thread."""

    progress = Signal(int, int)
    log = Signal(str)
    finished = Signal(int, int, bool, str, str, str)

    def __init__(self, paths: list[Path], options: ProcessingOptions) -> None:
        super().__init__()
        self.paths = paths
        self.options = options
        self._stop_requested = False

    @Slot()
    def run(self) -> None:
        success_count = 0
        failed_count = 0
        stopped = False
        latest_output_path = ""
        report_rows: list[BatchReportRow] = []
        for offset, path in enumerate(self.paths):
            if self._stop_requested:
                stopped = True
                self.log.emit("用户停止了批处理。")
                break
            sequence = self.options.rename_start + offset
            started_at = time.perf_counter()
            try:
                result = process_image(path, self.options, sequence)
            except Exception as exc:
                failed_count += 1
                error = str(exc)
                report_rows.append(
                    BatchReportRow(
                        source_path=path,
                        output_path=None,
                        status="失败",
                        error=error,
                        duration_seconds=time.perf_counter() - started_at,
                    )
                )
                self.log.emit(f"失败: {path.name} - {error}")
            else:
                if result.skipped:
                    report_rows.append(
                        BatchReportRow(
                            source_path=path,
                            output_path=result.output_path,
                            status="跳过",
                            error=result.error,
                            duration_seconds=time.perf_counter() - started_at,
                        )
                    )
                    self.log.emit(f"跳过: {path.name} - 输出文件已存在")
                elif result.success and result.output_path:
                    success_count += 1
                    latest_output_path = str(result.output_path)
                    report_rows.append(
                        BatchReportRow(
                            source_path=path,
                            output_path=result.output_path,
                            status="成功",
                            error="",
                            duration_seconds=time.perf_counter() - started_at,
                        )
                    )
                    self.log.emit(f"完成: {path.name} -> {result.output_path.name}")
                else:
                    failed_count += 1
                    report_rows.append(
                        BatchReportRow(
                            source_path=path,
                            output_path=result.output_path,
                            status="失败",
                            error=result.error,
                            duration_seconds=time.perf_counter() - started_at,
                        )
                    )
                    self.log.emit(f"失败: {path.name} - {result.error}")
            self.progress.emit(offset + 1, len(self.paths))
        report_path = build_report_path(self.options.output_dir)
        write_batch_report(report_path, report_rows)
        self.finished.emit(
            success_count,
            failed_count,
            stopped,
            str(self.options.output_dir),
            str(report_path),
            latest_output_path,
        )

    def request_stop(self) -> None:
        self._stop_requested = True
