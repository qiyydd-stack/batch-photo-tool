"""CSV report generation for batch processing runs."""

from __future__ import annotations

import csv
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path


@dataclass
class BatchReportRow:
    """One processed file entry in a batch report."""

    source_path: Path
    output_path: Path | None
    status: str
    error: str
    duration_seconds: float


def build_report_path(output_dir: Path, timestamp: str | None = None) -> Path:
    """Build a timestamped report path inside the output directory."""

    timestamp = timestamp or datetime.now().strftime("%Y%m%d_%H%M%S")
    return output_dir / f"batch_report_{timestamp}.csv"


def write_batch_report(path: Path, rows: list[BatchReportRow]) -> None:
    """Write a UTF-8 BOM CSV report for Windows spreadsheet apps."""

    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8-sig", newline="") as handle:
        writer = csv.writer(handle)
        writer.writerow(["source_path", "output_path", "status", "error", "duration_seconds"])
        for row in rows:
            writer.writerow(
                [
                    str(row.source_path),
                    str(row.output_path) if row.output_path else "",
                    row.status,
                    row.error,
                    f"{row.duration_seconds:.3f}",
                ]
            )


def read_failed_source_paths(path: Path) -> list[Path]:
    """Read failed source image paths from a generated batch CSV report."""

    failed_paths: list[Path] = []
    with path.open("r", encoding="utf-8-sig", newline="") as handle:
        reader = csv.DictReader(handle)
        for row in reader:
            status = (row.get("status") or "").strip().lower()
            source_path = (row.get("source_path") or "").strip()
            if source_path and status in {"failed", "失败"}:
                failed_paths.append(Path(source_path))
    return failed_paths
