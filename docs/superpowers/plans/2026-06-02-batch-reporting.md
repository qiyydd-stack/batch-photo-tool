# Batch Reporting Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Generate a CSV report for each batch run and let users open the latest report from the GUI.

**Architecture:** Add a Qt-independent reporting module that writes UTF-8 BOM CSV files. The background worker records per-file results and durations, writes the report at the end of the batch, and emits the report path to the GUI.

**Tech Stack:** Python 3, csv, PySide6, pytest.

---

## Tasks

### Task 1: Reporting Module

**Files:**
- Create: `tests/test_reporting.py`
- Create: `batch_photo_tool/reporting.py`

- [ ] Add failing tests for report path generation and CSV content.
- [ ] Implement `BatchReportRow`, `build_report_path`, and `write_batch_report`.
- [ ] Run focused reporting tests.

### Task 2: Worker Integration

**Files:**
- Modify: `batch_photo_tool/gui.py`

- [ ] Track start/end duration per image in `BatchWorker`.
- [ ] Write CSV report at worker finish.
- [ ] Emit report path in `finished` signal.

### Task 3: GUI Report Access

**Files:**
- Modify: `batch_photo_tool/gui.py`

- [ ] Add “打开最近报告” button.
- [ ] Disable it until a report exists.
- [ ] Open report path with `os.startfile` on Windows.
- [ ] Include report path in completion dialog.

### Task 4: Verification

**Files:**
- Modify: `README.md`

- [ ] Document generated CSV reports.
- [ ] Run full tests and py_compile.
- [ ] Run GUI offscreen smoke.
- [ ] Rebuild exe and run exe smoke.

