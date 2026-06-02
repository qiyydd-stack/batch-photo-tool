# GUI Layout Polish Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Make the main window easier to scan by grouping footer actions, clarifying right-panel sections, and showing more useful batch status text.

**Architecture:** Keep the existing PySide6 `MainWindow` structure and only adjust widget composition and labels in `batch_photo_tool/gui.py`. Add one focused GUI smoke test that instantiates the window offscreen and verifies the new status behavior.

**Tech Stack:** Python, PySide6, pytest, Pillow/OpenCV project runtime.

---

### Task 1: GUI Layout and Status Text

**Files:**
- Modify: `batch_photo_tool/gui.py`
- Test: `tests/test_gui_layout.py`

- [ ] **Step 1: Write the failing GUI test**

Create `tests/test_gui_layout.py` with a Qt application fixture, instantiate `MainWindow`, and assert that the footer exposes processing and output shortcut containers plus precise status text updates.

- [ ] **Step 2: Run the GUI test and verify it fails**

Run: `$env:QT_QPA_PLATFORM='offscreen'; .\.venv\Scripts\python.exe -m pytest tests\test_gui_layout.py -v`

Expected: FAIL because the footer group widgets and final status text are not implemented yet.

- [ ] **Step 3: Update the GUI**

In `batch_photo_tool/gui.py`, add a section-label helper, increase the queue/preview/log layout clarity, group start/stop separately from output-opening buttons, and change status text to:
- `正在处理 0/N` at start
- `正在处理 X/N` during progress
- `已停止，输出目录：...` when stopped
- `处理完成，输出目录：...` when finished

- [ ] **Step 4: Run focused and full verification**

Run:
- `$env:QT_QPA_PLATFORM='offscreen'; .\.venv\Scripts\python.exe -m pytest tests\test_gui_layout.py -v`
- `.\.venv\Scripts\python.exe -m pytest -v`
- `$env:QT_QPA_PLATFORM='offscreen'; $env:BATCH_PHOTO_TOOL_SMOKE='1'; .\.venv\Scripts\python.exe main.py`

- [ ] **Step 5: Rebuild the Windows executable**

Run: `.\.venv\Scripts\pyinstaller.exe --noconfirm --clean --distpath packaged_dist --workpath packaged_build BatchPhotoTool.spec`

- [ ] **Step 6: Commit**

Commit message: `Polish GUI layout and status text`
