# Output Shortcuts Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Add convenient GUI actions to open the current output folder and the latest successfully exported file.

**Architecture:** Keep processing unchanged. Extend `BatchWorker.finished` to include the latest successful output path. Add footer buttons that use Windows shell opening through `os.startfile` after validating paths.

**Tech Stack:** Python 3, PySide6, pytest, PyInstaller.

---

## Tasks

### Task 1: Worker Output Tracking

**Files:**
- Modify: `batch_photo_tool/gui.py`

- [ ] Track latest successful output path in `BatchWorker`.
- [ ] Emit latest output path with the finished signal.
- [ ] Store latest output path in `MainWindow`.

### Task 2: GUI Shortcuts

**Files:**
- Modify: `batch_photo_tool/gui.py`

- [ ] Add “打开输出文件夹” button.
- [ ] Add “打开最近输出文件” button.
- [ ] Validate missing paths and show clear warnings.
- [ ] Include latest output file in completion dialog when present.

### Task 3: Verification

**Files:**
- Modify: `README.md`

- [ ] Document output shortcut buttons.
- [ ] Run full tests and py_compile.
- [ ] Run GUI offscreen smoke.
- [ ] Rebuild exe and run exe smoke.

