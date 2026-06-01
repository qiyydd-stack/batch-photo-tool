# Batch Photo Tool Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Build a runnable PySide6 desktop batch photo processor using Pillow and OpenCV.

**Architecture:** Keep GUI and processing separate. The GUI builds typed option objects, then the processing layer scans files, transforms images through a deterministic pipeline, saves outputs, and reports per-file results.

**Tech Stack:** Python 3, PySide6, Pillow, OpenCV, pytest.

---

## File Structure

- `requirements.txt`: runtime and test dependencies.
- `README.md`: setup, run, and feature notes.
- `main.py`: starts the PySide6 application.
- `batch_photo_tool/__init__.py`: package marker.
- `batch_photo_tool/models.py`: dataclasses and supported format constants.
- `batch_photo_tool/presets.py`: built-in preset values.
- `batch_photo_tool/file_utils.py`: file scanning, safe names, and output naming.
- `batch_photo_tool/watermark.py`: text and image watermark helpers.
- `batch_photo_tool/image_processor.py`: batch and single-image processing.
- `batch_photo_tool/gui.py`: PySide6 desktop interface.
- `tests/test_processing_smoke.py`: smoke tests for core non-GUI behavior.

## Tasks

### Task 1: Test Public Processing API

**Files:**
- Create: `tests/test_processing_smoke.py`
- Create: `batch_photo_tool/models.py`
- Create: `batch_photo_tool/presets.py`
- Create: `batch_photo_tool/file_utils.py`
- Create: `batch_photo_tool/image_processor.py`

- [ ] Write tests for preset lookup, safe output naming, and one generated image processed to JPEG.
- [ ] Run `python -m pytest tests/test_processing_smoke.py -v` and confirm it fails because modules do not exist.
- [ ] Implement minimal models, presets, file utilities, and processor behavior.
- [ ] Run `python -m pytest tests/test_processing_smoke.py -v` and confirm it passes.

### Task 2: Add Watermark and Batch Error Handling

**Files:**
- Modify: `tests/test_processing_smoke.py`
- Create: `batch_photo_tool/watermark.py`
- Modify: `batch_photo_tool/image_processor.py`

- [ ] Add tests that text watermark processing creates an output and missing files are reported as failed results.
- [ ] Run the focused tests and confirm they fail because behavior is absent.
- [ ] Implement text/image watermark helpers and per-file exception capture.
- [ ] Run the focused tests and confirm they pass.

### Task 3: Build PySide6 GUI

**Files:**
- Create: `main.py`
- Create: `batch_photo_tool/gui.py`
- Modify: `requirements.txt`
- Modify: `README.md`

- [ ] Create the PySide6 main window with folder selectors, controls, progress bar, file list, and log panel.
- [ ] Wire the start button to build `ProcessingOptions` and call the batch processor.
- [ ] Show validation errors with message boxes and per-file results in the log.
- [ ] Verify with `python -m py_compile main.py batch_photo_tool/*.py`.

### Task 4: Final Verification

**Files:**
- Modify as needed from verification findings.

- [ ] Run `python -m pytest -v`.
- [ ] Run `python -m py_compile main.py batch_photo_tool/*.py`.
- [ ] Run a CLI smoke invocation through the processor with generated images if GUI dependencies are installed.
- [ ] Review `git diff --stat` and `git status --short`.

