# Windows Exe Packaging Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Package the desktop app as a Windows executable with a repeatable PyInstaller build.

**Architecture:** Use PyInstaller onedir output for PySide6/OpenCV reliability. Keep generated build artifacts ignored, provide `build_exe.bat`, and add an application smoke mode for automated exe verification.

**Tech Stack:** Python 3, PyInstaller, PySide6, OpenCV, Pillow.

---

## Tasks

### Task 1: Frozen Runtime Safety

**Files:**
- Modify: `batch_photo_tool/settings.py`
- Modify: `tests/test_settings.py`

- [ ] Make settings path resolve next to the executable when frozen.
- [ ] Add a test for frozen settings path behavior.

### Task 2: Build Files

**Files:**
- Create: `BatchPhotoTool.spec`
- Create: `build_exe.bat`
- Modify: `.gitignore`
- Modify: `requirements.txt`

- [ ] Add PyInstaller dependency.
- [ ] Add repeatable onedir spec.
- [ ] Add Windows build script.
- [ ] Ignore generated package directories.

### Task 3: Verification

**Files:**
- Modify: `main.py`
- Modify: `README.md`

- [ ] Add `BATCH_PHOTO_TOOL_SMOKE=1` mode.
- [ ] Run source tests and py_compile.
- [ ] Build exe.
- [ ] Run packaged exe smoke test.

