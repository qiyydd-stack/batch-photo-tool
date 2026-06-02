from pathlib import Path

from batch_photo_tool.reporting import BatchReportRow, build_report_path, write_batch_report


def test_build_report_path_uses_timestamped_csv_name(tmp_path):
    report_path = build_report_path(tmp_path, timestamp="20260602_153000")

    assert report_path == tmp_path / "batch_report_20260602_153000.csv"


def test_write_batch_report_writes_utf8_bom_csv_content(tmp_path):
    report_path = tmp_path / "report.csv"
    rows = [
        BatchReportRow(
            source_path=Path("input/a.jpg"),
            output_path=Path("out/a.jpg"),
            status="成功",
            error="",
            duration_seconds=1.234,
        ),
        BatchReportRow(
            source_path=Path("input/b.jpg"),
            output_path=None,
            status="失败",
            error="broken image",
            duration_seconds=0.2,
        ),
    ]

    write_batch_report(report_path, rows)

    raw = report_path.read_bytes()
    assert raw.startswith(b"\xef\xbb\xbf")
    text = report_path.read_text(encoding="utf-8-sig")
    assert "source_path,output_path,status,error,duration_seconds" in text
    assert f"{Path('input/a.jpg')},{Path('out/a.jpg')},成功,,1.234" in text
    assert f"{Path('input/b.jpg')},,失败,broken image,0.200" in text
