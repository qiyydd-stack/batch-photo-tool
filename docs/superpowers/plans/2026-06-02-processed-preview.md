# Processed Preview Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Add a manual processed-preview action for the selected image using current adjustment settings.

**Architecture:** The processing layer exposes a thumbnail-only preview function that reuses the same adjustment pipeline as final output. The GUI adds a button that calls this function for the selected queue item and displays the resulting image without saving it.

**Tech Stack:** Python 3, Pillow, OpenCV, PySide6, pytest.

---

## Tasks

### Task 1: Processing Preview Function

**Files:**
- Modify: `tests/test_processing_smoke.py`
- Modify: `batch_photo_tool/image_processor.py`

- [ ] Add a failing test for `render_processed_preview`.
- [ ] Implement `render_processed_preview(path, options, max_size)`.
- [ ] Run focused test and confirm it passes.

### Task 2: GUI Button

**Files:**
- Modify: `batch_photo_tool/gui.py`

- [ ] Add a “刷新效果预览” button under the preview pane.
- [ ] Add a slot that validates one selected image and current options.
- [ ] Render the processed thumbnail and update preview metadata.
- [ ] Show non-blocking errors in the preview panel.

### Task 3: Verification

**Files:**
- Modify: `README.md`

- [ ] Document original preview and processed preview behavior.
- [ ] Run `.\.venv\Scripts\python.exe -m pytest -v`.
- [ ] Run `.\.venv\Scripts\python.exe -m py_compile @files`.
- [ ] Run offscreen GUI smoke test.

