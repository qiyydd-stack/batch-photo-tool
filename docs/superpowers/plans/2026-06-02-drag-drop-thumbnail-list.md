# Drag Drop and Thumbnail List Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Let users drag image files/folders into the queue and show thumbnail list items instead of plain full paths.

**Architecture:** Keep path expansion in `file_utils.py` so it can be tested without Qt. Add a small `DroppableListWidget` subclass for Qt drag/drop URL handling. Reuse existing preview thumbnail loading to set queue item icons.

**Tech Stack:** Python 3, PySide6, Pillow, pytest.

---

## Tasks

### Task 1: Path Expansion Helper

**Files:**
- Modify: `tests/test_processing_smoke.py`
- Modify: `batch_photo_tool/file_utils.py`

- [ ] Add failing test for expanding mixed file/folder drag inputs.
- [ ] Implement `expand_input_paths`.
- [ ] Run focused test and confirm pass.

### Task 2: Droppable Queue Widget

**Files:**
- Modify: `batch_photo_tool/gui.py`

- [ ] Add `DroppableListWidget`.
- [ ] Wire dropped paths into existing queue merge logic.
- [ ] Log ignored non-image drag inputs.

### Task 3: Thumbnail Queue Items

**Files:**
- Modify: `batch_photo_tool/gui.py`

- [ ] Set list icon size.
- [ ] Display filename text instead of full path.
- [ ] Set tooltip to full path.
- [ ] Use preview thumbnail as icon when available.

### Task 4: Verification

**Files:**
- Modify: `README.md`

- [ ] Document drag/drop and thumbnail list behavior.
- [ ] Run full pytest and py_compile.
- [ ] Run GUI offscreen smoke.

