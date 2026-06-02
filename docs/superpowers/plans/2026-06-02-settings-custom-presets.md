# Settings and Custom Presets Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Persist the last-used GUI settings and allow users to save/delete custom adjustment presets.

**Architecture:** Add a JSON-backed settings module independent of Qt. The GUI loads settings at startup, saves settings on close, merges built-in and user presets in the preset combo, and stores custom presets separately from output/watermark settings.

**Tech Stack:** Python 3, JSON, dataclasses, PySide6, pytest.

---

## Tasks

### Task 1: Settings Module

**Files:**
- Create: `tests/test_settings.py`
- Create: `batch_photo_tool/settings.py`
- Modify: `.gitignore`

- [ ] Write failing tests for round-tripping `ProcessingOptions`, user presets, and corrupt settings fallback.
- [ ] Implement JSON serialization and deserialization.
- [ ] Add `user_settings.json` to `.gitignore`.
- [ ] Run focused settings tests.

### Task 2: GUI Load and Save

**Files:**
- Modify: `batch_photo_tool/gui.py`

- [ ] Load settings in `MainWindow.__init__` after widgets are built.
- [ ] Save current options and custom presets in `closeEvent`.
- [ ] Keep queued image files out of persisted settings.

### Task 3: Custom Preset Controls

**Files:**
- Modify: `batch_photo_tool/gui.py`

- [ ] Add “保存为预设” and “删除自定义预设” buttons in the adjustment group.
- [ ] Save current adjustment values as a named custom preset.
- [ ] Prevent overriding built-in presets.
- [ ] Delete only custom presets.
- [ ] Apply selected custom presets to adjustment controls.

### Task 4: Verification

**Files:**
- Modify: `README.md`

- [ ] Document automatic settings and custom presets.
- [ ] Run `.\.venv\Scripts\python.exe -m pytest -v`.
- [ ] Run `.\.venv\Scripts\python.exe -m py_compile @files`.
- [ ] Run offscreen GUI smoke test.

