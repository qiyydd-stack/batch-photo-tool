# Preview and Background Processing Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Add selected-image preview and move batch processing off the GUI thread.

**Architecture:** Add a small preview helper that creates safe thumbnails and metadata from image paths. Add a PySide6 `BatchWorker` object that runs in `QThread`, emits progress/log/finish signals, and supports cooperative cancellation.

**Tech Stack:** Python 3, PySide6, Pillow, pytest.

---

## File Structure

- `batch_photo_tool/preview.py`: thumbnail and metadata helper independent of Qt.
- `batch_photo_tool/gui.py`: preview widgets and threaded batch processing.
- `tests/test_preview.py`: tests preview helper behavior.
- `README.md`: usage notes for preview and stop behavior.

## Tasks

### Task 1: Preview Helper

**Files:**
- Create: `tests/test_preview.py`
- Create: `batch_photo_tool/preview.py`

- [ ] Write failing tests for generating a thumbnail and reporting corrupt preview errors.
- [ ] Run `.\.venv\Scripts\python.exe -m pytest tests/test_preview.py -v` and confirm import failure.
- [ ] Implement `ImagePreview` and `load_preview`.
- [ ] Run focused preview tests and confirm they pass.

### Task 2: GUI Preview

**Files:**
- Modify: `batch_photo_tool/gui.py`

- [ ] Add preview labels to the right panel.
- [ ] Connect file-list selection changes to preview loading.
- [ ] Display thumbnail, filename, format, and dimensions.
- [ ] Display a non-blocking preview error when loading fails.

### Task 3: Background Worker

**Files:**
- Modify: `batch_photo_tool/gui.py`

- [ ] Add `BatchWorker(QObject)` with `progress`, `log`, `finished`, and `failed` signals.
- [ ] Move batch loop out of `MainWindow.start_processing`.
- [ ] Run the worker in a `QThread`.
- [ ] Make the stop button call `worker.request_stop`.
- [ ] Disable start during processing and re-enable on finish.

### Task 4: Verification

**Files:**
- Modify: `README.md`

- [ ] Update README with preview and background processing behavior.
- [ ] Run `.\.venv\Scripts\python.exe -m pytest -v`.
- [ ] Run `.\.venv\Scripts\python.exe -m py_compile main.py batch_photo_tool/*.py`.
- [ ] Run offscreen GUI smoke test.

