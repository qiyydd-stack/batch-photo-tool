# Batch Photo Desktop Tool Design

## Goal

Build a Python desktop application for daily photography batch post-processing. The app should let users import a folder of images, apply unified visual adjustments and presets, correct basic distortion, crop or resize, add custom watermarks, rename files, convert formats, compress outputs, and see clear error messages when processing fails.

## Technology Choices

- GUI: PySide6.
- Image processing: Pillow plus OpenCV.
- Packaging target: directly runnable from source with `python main.py`.
- Supported input formats: JPG, JPEG, PNG, WebP, BMP, TIF, TIFF.
- Supported output formats: JPEG, PNG, WebP.

## Open Source Reuse Strategy

The implementation should borrow from open source projects in a controlled way:

- Prefer using maintained libraries through their public APIs instead of copying implementation code.
- Study open source batch image tools for workflow ideas such as queue handling, error reporting, preset organization, and output naming.
- Copy code only when the license permits it, the copied portion is small and necessary, and the source plus license are recorded in the repository.
- Avoid copying GPL-only application code into this project unless the whole project is intentionally made GPL-compatible.
- Keep custom processing logic simple and readable when using Pillow and OpenCV is enough.

This keeps the project practical while avoiding hidden license or maintenance problems.

## Application Structure

The project will use a small modular structure:

- `main.py`: application entry point.
- `batch_photo_tool/gui.py`: PySide6 main window, widgets, signals, progress, and error dialogs.
- `batch_photo_tool/models.py`: dataclasses for processing options, watermark options, and file results.
- `batch_photo_tool/presets.py`: built-in color presets and preset lookup.
- `batch_photo_tool/image_processor.py`: image loading, adjustment pipeline, format conversion, compression, and saving.
- `batch_photo_tool/watermark.py`: text and image watermark rendering.
- `batch_photo_tool/file_utils.py`: image discovery, output path generation, renaming, and safe filename handling.
- `tests/test_processing_smoke.py`: minimal smoke tests for presets and processing one generated test image.

## User Interface

The main window uses a practical desktop layout:

- Top area: input folder selector, output folder selector, and file count.
- Left panel: processing controls.
- Right panel: imported file list and processing log.
- Bottom area: progress bar, start button, stop button, and status text.

Controls include:

- Preset selector with built-in looks: natural enhance, warm portrait, cool city, high contrast landscape, soft Japanese style, black and white documentary.
- Manual controls for exposure, contrast, saturation, white balance temperature/tint, sharpness, distortion correction strength, crop width, crop height, maximum output edge, output format, and output quality.
- Watermark controls for enabling watermark, text content, optional image watermark path, position, opacity, and size.
- Rename controls for prefix, start number, and digit padding.

## Processing Pipeline

For each image:

1. Discover and validate the input file.
2. Load with Pillow and apply EXIF orientation.
3. Convert to RGB or RGBA as needed.
4. Apply selected preset values.
5. Apply manual exposure, contrast, saturation, sharpness, and white balance adjustments.
6. Apply OpenCV-based approximate lens distortion correction when enabled.
7. Apply centered crop and optional maximum-edge resize.
8. Apply text or image watermark.
9. Generate output filename using rename settings.
10. Save as JPEG, PNG, or WebP with selected quality and compression settings.
11. Report success or record the exception for the log.

One failed image must not stop the whole batch.

## Error Handling

The GUI must show:

- Blocking message boxes for invalid input or output folder selections.
- Per-file errors in the log area.
- Final summary with processed count, failed count, and output folder.

Common handled cases:

- No supported images found.
- Output folder missing or not writable.
- Corrupt or unsupported image.
- Invalid crop dimensions.
- Watermark file missing or unsupported.
- Save failure due to permissions or invalid format.

## Testing

The first version should include smoke-level tests:

- Built-in presets can be loaded.
- `ProcessingOptions` can be created with defaults.
- A generated test image can be processed and saved as JPEG/WebP.
- Output path generation avoids collisions.

Manual verification:

- Launch the PySide6 app.
- Import a folder with several images.
- Apply a preset, watermark, rename rule, and conversion.
- Confirm progress, output files, and error log behavior.

## Out of Scope for First Version

- RAW photo processing.
- GPU acceleration.
- Advanced camera calibration profiles.
- Non-destructive editing sidecar files.
- AI-based retouching.
- Multi-language UI.

