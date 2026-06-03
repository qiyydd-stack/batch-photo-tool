"""PySide6 user interface for the batch photo tool."""

from __future__ import annotations

from io import BytesIO
import os
from pathlib import Path
import time

from PIL import Image
from PySide6.QtCore import QObject, QSize, QThread, Qt, Signal, Slot
from PySide6.QtGui import QIcon, QPixmap
from PySide6.QtWidgets import (
    QApplication,
    QCheckBox,
    QComboBox,
    QFileDialog,
    QFormLayout,
    QGridLayout,
    QGroupBox,
    QHBoxLayout,
    QInputDialog,
    QLabel,
    QLineEdit,
    QListWidget,
    QListWidgetItem,
    QMainWindow,
    QMessageBox,
    QPlainTextEdit,
    QProgressBar,
    QPushButton,
    QSpinBox,
    QDoubleSpinBox,
    QSplitter,
    QVBoxLayout,
    QWidget,
)

from .file_utils import expand_input_paths, merge_unique_images
from .image_processor import process_image, render_processed_preview
from .models import ProcessingOptions, WatermarkOptions
from .presets import list_presets
from .preview import load_preview
from .reporting import BatchReportRow, build_report_path, read_failed_source_paths, write_batch_report
from .settings import AppSettings, adjustment_preset_from_options, load_settings, save_settings


OUTPUT_TEMPLATES = {
    "手动设置": None,
    "高质量 JPEG": {"format": "JPEG", "quality": 92, "max_edge": 0, "prefix": "photo"},
    "社交平台压缩": {"format": "JPEG", "quality": 82, "max_edge": 2048, "prefix": "share"},
    "WebP 轻量图": {"format": "WEBP", "quality": 78, "max_edge": 1920, "prefix": "web"},
    "PNG 保真": {"format": "PNG", "quality": 100, "max_edge": 0, "prefix": "png"},
}

CONFLICT_STRATEGIES = {
    "自动改名": "rename",
    "跳过已有文件": "skip",
    "覆盖已有文件": "overwrite",
}


class BatchWorker(QObject):
    """Run batch processing away from the GUI thread."""

    progress = Signal(int, int)
    log = Signal(str)
    finished = Signal(int, int, bool, str, str, str)

    def __init__(self, paths: list[Path], options: ProcessingOptions) -> None:
        super().__init__()
        self.paths = paths
        self.options = options
        self._stop_requested = False

    @Slot()
    def run(self) -> None:
        success_count = 0
        failed_count = 0
        stopped = False
        latest_output_path = ""
        report_rows: list[BatchReportRow] = []
        for offset, path in enumerate(self.paths):
            if self._stop_requested:
                stopped = True
                self.log.emit("用户停止了批处理。")
                break
            sequence = self.options.rename_start + offset
            started_at = time.perf_counter()
            try:
                result = process_image(path, self.options, sequence)
            except Exception as exc:
                failed_count += 1
                error = str(exc)
                report_rows.append(
                    BatchReportRow(
                        source_path=path,
                        output_path=None,
                        status="失败",
                        error=error,
                        duration_seconds=time.perf_counter() - started_at,
                    )
                )
                self.log.emit(f"失败: {path.name} - {error}")
            else:
                if result.skipped:
                    report_rows.append(
                        BatchReportRow(
                            source_path=path,
                            output_path=result.output_path,
                            status="跳过",
                            error=result.error,
                            duration_seconds=time.perf_counter() - started_at,
                        )
                    )
                    self.log.emit(f"跳过: {path.name} - 输出文件已存在")
                elif result.success and result.output_path:
                    success_count += 1
                    latest_output_path = str(result.output_path)
                    report_rows.append(
                        BatchReportRow(
                            source_path=path,
                            output_path=result.output_path,
                            status="成功",
                            error="",
                            duration_seconds=time.perf_counter() - started_at,
                        )
                    )
                    self.log.emit(f"完成: {path.name} -> {result.output_path.name}")
                else:
                    failed_count += 1
                    report_rows.append(
                        BatchReportRow(
                            source_path=path,
                            output_path=result.output_path,
                            status="失败",
                            error=result.error,
                            duration_seconds=time.perf_counter() - started_at,
                        )
                    )
                    self.log.emit(f"失败: {path.name} - {result.error}")
            self.progress.emit(offset + 1, len(self.paths))
        report_path = build_report_path(self.options.output_dir)
        write_batch_report(report_path, report_rows)
        self.finished.emit(
            success_count,
            failed_count,
            stopped,
            str(self.options.output_dir),
            str(report_path),
            latest_output_path,
        )

    def request_stop(self) -> None:
        self._stop_requested = True


class DroppableListWidget(QListWidget):
    """Queue list that accepts dragged image files and folders."""

    pathsDropped = Signal(list)

    def __init__(self) -> None:
        super().__init__()
        self.setAcceptDrops(True)

    def dragEnterEvent(self, event) -> None:  # noqa: N802 - Qt event names are camelCase.
        if event.mimeData().hasUrls():
            event.acceptProposedAction()
            return
        super().dragEnterEvent(event)

    def dragMoveEvent(self, event) -> None:  # noqa: N802 - Qt event names are camelCase.
        if event.mimeData().hasUrls():
            event.acceptProposedAction()
            return
        super().dragMoveEvent(event)

    def dropEvent(self, event) -> None:  # noqa: N802 - Qt event names are camelCase.
        paths = [Path(url.toLocalFile()) for url in event.mimeData().urls() if url.isLocalFile()]
        if paths:
            self.pathsDropped.emit(paths)
            event.acceptProposedAction()
            return
        super().dropEvent(event)


class MainWindow(QMainWindow):
    """Main desktop window for folder-based batch processing."""

    def __init__(self) -> None:
        super().__init__()
        self.setWindowTitle("摄影图片批量处理工具")
        self.resize(1180, 760)
        self.input_files: list[Path] = []
        self.stop_requested = False
        self.worker_thread: QThread | None = None
        self.worker: BatchWorker | None = None
        self.latest_report_path: Path | None = None
        self.latest_output_path: Path | None = None
        self.builtin_preset_names = {preset.name for preset in list_presets()}
        self.custom_presets = {}
        self._build_ui()
        self._load_app_settings()

    def _build_ui(self) -> None:
        root = QWidget()
        layout = QVBoxLayout(root)
        layout.addWidget(self._build_folder_bar())

        splitter = QSplitter(Qt.Orientation.Horizontal)
        splitter.addWidget(self._build_controls())
        splitter.addWidget(self._build_file_and_log_panel())
        splitter.setSizes([390, 790])
        layout.addWidget(splitter, 1)
        layout.addWidget(self._build_footer())
        self.setCentralWidget(root)

    def _build_folder_bar(self) -> QWidget:
        panel = QWidget()
        grid = QGridLayout(panel)
        self.input_edit = QLineEdit()
        self.output_edit = QLineEdit()
        input_button = QPushButton("选择输入文件夹")
        add_files_button = QPushButton("添加图片文件")
        output_button = QPushButton("选择输出文件夹")
        input_button.clicked.connect(self.choose_input_folder)
        add_files_button.clicked.connect(self.choose_image_files)
        output_button.clicked.connect(self.choose_output_folder)
        grid.addWidget(QLabel("输入"), 0, 0)
        grid.addWidget(self.input_edit, 0, 1)
        grid.addWidget(input_button, 0, 2)
        grid.addWidget(add_files_button, 0, 3)
        grid.addWidget(QLabel("输出"), 1, 0)
        grid.addWidget(self.output_edit, 1, 1)
        grid.addWidget(output_button, 1, 2, 1, 2)
        return panel

    def _build_controls(self) -> QWidget:
        panel = QWidget()
        layout = QVBoxLayout(panel)
        layout.addWidget(self._build_adjustment_group())
        layout.addWidget(self._build_output_group())
        layout.addWidget(self._build_canvas_group())
        layout.addWidget(self._build_watermark_group())
        layout.addStretch(1)
        return panel

    def _build_adjustment_group(self) -> QGroupBox:
        group = QGroupBox("调整与预设")
        form = QFormLayout(group)
        self.preset_combo = QComboBox()
        self._refresh_preset_combo()
        self.exposure_spin = _double_spin(-2.0, 2.0, 0.05, 0.0)
        self.contrast_spin = _double_spin(0.1, 3.0, 0.05, 1.0)
        self.saturation_spin = _double_spin(0.0, 3.0, 0.05, 1.0)
        self.warmth_spin = _double_spin(-1.0, 1.0, 0.05, 0.0)
        self.tint_spin = _double_spin(-1.0, 1.0, 0.05, 0.0)
        self.sharpness_spin = _double_spin(0.0, 3.0, 0.05, 1.0)
        self.auto_wb_check = QCheckBox("启用自动白平衡")
        self.distortion_spin = _double_spin(-1.0, 1.0, 0.05, 0.0)
        self.crop_ratio_combo = QComboBox()
        self.crop_ratio_combo.addItems(["不裁剪", "1:1", "4:5", "16:9", "3:2"])
        self.crop_w_spin = _int_spin(0, 12000, 0)
        self.crop_h_spin = _int_spin(0, 12000, 0)
        self.max_edge_spin = _int_spin(0, 12000, 0)
        form.addRow("调色预设", self.preset_combo)
        form.addRow("曝光", self.exposure_spin)
        form.addRow("对比度", self.contrast_spin)
        form.addRow("饱和度", self.saturation_spin)
        form.addRow("色温", self.warmth_spin)
        form.addRow("色调", self.tint_spin)
        form.addRow("锐化", self.sharpness_spin)
        form.addRow("", self.auto_wb_check)
        form.addRow("畸变矫正", self.distortion_spin)
        form.addRow("裁剪比例", self.crop_ratio_combo)
        form.addRow("裁剪宽度", self.crop_w_spin)
        form.addRow("裁剪高度", self.crop_h_spin)
        form.addRow("最大边缩放", self.max_edge_spin)
        preset_buttons = QWidget()
        preset_button_layout = QHBoxLayout(preset_buttons)
        preset_button_layout.setContentsMargins(0, 0, 0, 0)
        save_preset_button = QPushButton("保存为预设")
        delete_preset_button = QPushButton("删除自定义预设")
        save_preset_button.clicked.connect(self.save_custom_preset)
        delete_preset_button.clicked.connect(self.delete_custom_preset)
        preset_button_layout.addWidget(save_preset_button)
        preset_button_layout.addWidget(delete_preset_button)
        form.addRow("", preset_buttons)
        self.preset_combo.currentTextChanged.connect(self._on_preset_changed)
        return group

    def _build_output_group(self) -> QGroupBox:
        group = QGroupBox("输出")
        form = QFormLayout(group)
        self.output_template_combo = QComboBox()
        self.output_template_combo.addItems(list(OUTPUT_TEMPLATES))
        self.format_combo = QComboBox()
        self.format_combo.addItems(["JPEG", "PNG", "WEBP"])
        self.quality_spin = _int_spin(1, 100, 88)
        self.prefix_edit = QLineEdit("photo")
        self.start_spin = _int_spin(0, 999999, 1)
        self.digits_spin = _int_spin(1, 8, 3)
        self.conflict_strategy_combo = QComboBox()
        self.conflict_strategy_combo.addItems(list(CONFLICT_STRATEGIES))
        form.addRow("输出模板", self.output_template_combo)
        form.addRow("格式", self.format_combo)
        form.addRow("质量/压缩", self.quality_spin)
        form.addRow("文件前缀", self.prefix_edit)
        form.addRow("起始序号", self.start_spin)
        form.addRow("序号位数", self.digits_spin)
        form.addRow("重名处理", self.conflict_strategy_combo)
        self.output_template_combo.currentTextChanged.connect(self._on_output_template_changed)
        return group

    def _on_output_template_changed(self, name: str) -> None:
        template = OUTPUT_TEMPLATES.get(name)
        if template is None:
            return
        _set_combo_text(self.format_combo, template["format"])
        self.quality_spin.setValue(template["quality"])
        self.max_edge_spin.setValue(template["max_edge"])
        self.prefix_edit.setText(template["prefix"])

    def _build_canvas_group(self) -> QGroupBox:
        group = QGroupBox("画布与边框")
        form = QFormLayout(group)
        self.canvas_enabled_check = QCheckBox("启用画布")
        self.canvas_ratio_combo = QComboBox()
        self.canvas_ratio_combo.addItems(["原图", "1:1", "4:5", "16:9", "3:2"])
        self.canvas_background_edit = QLineEdit("#ffffff")
        self.border_width_spin = _int_spin(0, 2000, 0)
        form.addRow("", self.canvas_enabled_check)
        form.addRow("目标比例", self.canvas_ratio_combo)
        form.addRow("背景颜色", self.canvas_background_edit)
        form.addRow("边框宽度", self.border_width_spin)
        return group

    def _build_watermark_group(self) -> QGroupBox:
        group = QGroupBox("水印")
        form = QFormLayout(group)
        self.watermark_check = QCheckBox("启用水印")
        self.watermark_text = QLineEdit()
        self.watermark_image = QLineEdit()
        image_button = QPushButton("选择图片水印")
        image_button.clicked.connect(self.choose_watermark_image)
        row = QWidget()
        row_layout = QHBoxLayout(row)
        row_layout.setContentsMargins(0, 0, 0, 0)
        row_layout.addWidget(self.watermark_image)
        row_layout.addWidget(image_button)
        self.watermark_position = QComboBox()
        self.watermark_position.addItems(["bottom-right", "bottom-left", "top-right", "top-left", "center"])
        self.watermark_opacity = _double_spin(0.0, 1.0, 0.05, 0.45)
        self.watermark_size = _double_spin(0.03, 0.5, 0.01, 0.12)
        form.addRow("", self.watermark_check)
        form.addRow("文字", self.watermark_text)
        form.addRow("图片", row)
        form.addRow("位置", self.watermark_position)
        form.addRow("透明度", self.watermark_opacity)
        form.addRow("尺寸比例", self.watermark_size)
        return group

    def _build_file_and_log_panel(self) -> QWidget:
        panel = QWidget()
        layout = QVBoxLayout(panel)
        layout.setSpacing(8)
        self.count_label = QLabel("未导入图片")
        self.file_list = DroppableListWidget()
        self.file_list.setSelectionMode(QListWidget.SelectionMode.ExtendedSelection)
        self.file_list.setIconSize(QSize(72, 72))
        self.file_list.setSpacing(4)
        self.file_list.pathsDropped.connect(self._add_input_paths)
        self.file_list.itemSelectionChanged.connect(self.update_preview)
        self.log = QPlainTextEdit()
        self.log.setReadOnly(True)
        self.original_preview_image = self._build_preview_image_label("选择一张图片进行预览")
        self.processed_preview_image = self._build_preview_image_label("点击刷新效果预览")
        self.preview_image = self.original_preview_image
        self.original_preview_meta = QLabel("未选择图片")
        self.original_preview_meta.setWordWrap(True)
        self.processed_preview_meta = QLabel("未生成效果预览")
        self.processed_preview_meta.setWordWrap(True)
        self.preview_meta = self.original_preview_meta
        buttons = QWidget()
        button_layout = QHBoxLayout(buttons)
        button_layout.setContentsMargins(0, 0, 0, 0)
        remove_button = QPushButton("删除选中")
        clear_button = QPushButton("清空列表")
        remove_button.clicked.connect(self.remove_selected_files)
        clear_button.clicked.connect(self.clear_file_queue)
        button_layout.addWidget(remove_button)
        button_layout.addWidget(clear_button)
        button_layout.addStretch(1)
        layout.addWidget(self._section_label("待处理队列"))
        layout.addWidget(self.count_label)
        layout.addWidget(buttons)
        layout.addWidget(self.file_list, 4)
        layout.addWidget(self._section_label("预览"))
        preview_panel = QWidget()
        preview_layout = QHBoxLayout(preview_panel)
        preview_layout.setContentsMargins(0, 0, 0, 0)
        preview_layout.setSpacing(8)
        original_panel = self._build_preview_panel("原图", self.original_preview_image, self.original_preview_meta)
        processed_panel = self._build_preview_panel("处理后", self.processed_preview_image, self.processed_preview_meta)
        preview_layout.addWidget(original_panel, 1)
        preview_layout.addWidget(processed_panel, 1)
        layout.addWidget(preview_panel, 3)
        preview_buttons = QWidget()
        preview_button_layout = QHBoxLayout(preview_buttons)
        preview_button_layout.setContentsMargins(0, 0, 0, 0)
        original_preview_button = QPushButton("原图预览")
        processed_preview_button = QPushButton("刷新效果预览")
        original_preview_button.clicked.connect(self.update_preview)
        processed_preview_button.clicked.connect(self.update_processed_preview)
        preview_button_layout.addWidget(original_preview_button)
        preview_button_layout.addWidget(processed_preview_button)
        preview_button_layout.addStretch(1)
        layout.addWidget(preview_buttons)
        layout.addWidget(self._section_label("处理日志"))
        layout.addWidget(self.log, 1)
        return panel

    def _build_preview_image_label(self, text: str) -> QLabel:
        label = QLabel(text)
        label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        label.setMinimumHeight(260)
        label.setStyleSheet("QLabel { border: 1px solid #b8b8b8; background: #f4f4f4; }")
        return label

    def _build_preview_panel(self, title: str, image_label: QLabel, meta_label: QLabel) -> QWidget:
        panel = QWidget()
        layout = QVBoxLayout(panel)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(4)
        layout.addWidget(self._section_label(title))
        layout.addWidget(image_label, 1)
        layout.addWidget(meta_label)
        return panel

    def _section_label(self, text: str) -> QLabel:
        label = QLabel(text)
        label.setStyleSheet("QLabel { font-weight: 600; }")
        return label

    def _build_footer(self) -> QWidget:
        panel = QWidget()
        layout = QHBoxLayout(panel)
        layout.setSpacing(10)
        self.progress = QProgressBar()
        self.status_label = QLabel("就绪")
        self.status_label.setMinimumWidth(220)
        self.start_button = QPushButton("开始批处理")
        self.stop_button = QPushButton("停止")
        self.open_output_folder_button = QPushButton("打开输出文件夹")
        self.open_latest_output_button = QPushButton("打开最近输出文件")
        self.open_report_button = QPushButton("打开最近报告")
        self.retry_failed_button = QPushButton("重新加入失败项")
        self.stop_button.setEnabled(False)
        self.open_latest_output_button.setEnabled(False)
        self.open_report_button.setEnabled(False)
        self.retry_failed_button.setEnabled(False)
        self.start_button.clicked.connect(self.start_processing)
        self.stop_button.clicked.connect(self.request_stop)
        self.open_output_folder_button.clicked.connect(self.open_output_folder)
        self.open_latest_output_button.clicked.connect(self.open_latest_output_file)
        self.open_report_button.clicked.connect(self.open_latest_report)
        self.retry_failed_button.clicked.connect(self.retry_failed_from_latest_report)
        self.processing_actions_panel = QWidget()
        processing_layout = QHBoxLayout(self.processing_actions_panel)
        processing_layout.setContentsMargins(0, 0, 0, 0)
        processing_layout.setSpacing(6)
        processing_layout.addWidget(self.start_button)
        processing_layout.addWidget(self.stop_button)
        self.output_shortcuts_panel = QWidget()
        output_layout = QHBoxLayout(self.output_shortcuts_panel)
        output_layout.setContentsMargins(0, 0, 0, 0)
        output_layout.setSpacing(6)
        output_layout.addWidget(self.open_output_folder_button)
        output_layout.addWidget(self.open_latest_output_button)
        output_layout.addWidget(self.open_report_button)
        output_layout.addWidget(self.retry_failed_button)
        layout.addWidget(self.progress, 1)
        layout.addWidget(self.status_label)
        layout.addWidget(self.processing_actions_panel)
        layout.addSpacing(8)
        layout.addWidget(self.output_shortcuts_panel)
        return panel

    def choose_input_folder(self) -> None:
        folder = QFileDialog.getExistingDirectory(self, "选择输入文件夹")
        if not folder:
            return
        self.input_edit.setText(folder)
        self._add_input_paths([Path(folder)])
        if not self.output_edit.text().strip():
            self.output_edit.setText(str(Path(folder) / "processed"))

    def choose_image_files(self) -> None:
        paths, _ = QFileDialog.getOpenFileNames(
            self,
            "添加图片文件",
            "",
            "Images (*.jpg *.jpeg *.png *.webp *.bmp *.tif *.tiff)",
        )
        if not paths:
            return
        self._add_input_paths([Path(path) for path in paths])
        if not self.input_edit.text().strip() and paths:
            self.input_edit.setText(str(Path(paths[0]).parent))
        if not self.output_edit.text().strip() and paths:
            self.output_edit.setText(str(Path(paths[0]).parent / "processed"))

    def choose_output_folder(self) -> None:
        folder = QFileDialog.getExistingDirectory(self, "选择输出文件夹")
        if folder:
            self.output_edit.setText(folder)

    def choose_watermark_image(self) -> None:
        path, _ = QFileDialog.getOpenFileName(self, "选择图片水印", "", "Images (*.png *.jpg *.jpeg *.webp *.bmp)")
        if path:
            self.watermark_image.setText(path)

    def save_custom_preset(self) -> None:
        name, accepted = QInputDialog.getText(self, "保存为预设", "预设名称")
        name = name.strip()
        if not accepted or not name:
            return
        if name in self.builtin_preset_names:
            QMessageBox.warning(self, "名称不可用", "不能覆盖内置预设，请换一个名称。")
            return
        try:
            options = self._collect_options(allow_missing_output=True, validate_watermark=False)
        except ValueError as exc:
            QMessageBox.warning(self, "参数错误", str(exc))
            return
        self.custom_presets[name] = adjustment_preset_from_options(name, options)
        self._refresh_preset_combo(name)
        self._save_app_settings()
        QMessageBox.information(self, "已保存", f"已保存自定义预设：{name}")

    def delete_custom_preset(self) -> None:
        name = self.preset_combo.currentText()
        if name not in self.custom_presets:
            QMessageBox.warning(self, "无法删除", "只能删除自定义预设，不能删除内置预设。")
            return
        del self.custom_presets[name]
        self._refresh_preset_combo("自然增强")
        self._save_app_settings()
        QMessageBox.information(self, "已删除", f"已删除自定义预设：{name}")

    def _on_preset_changed(self, name: str) -> None:
        preset = self.custom_presets.get(name)
        if preset is None:
            return
        self.exposure_spin.setValue(preset.exposure)
        self.contrast_spin.setValue(preset.contrast)
        self.saturation_spin.setValue(preset.saturation)
        self.warmth_spin.setValue(preset.warmth)
        self.tint_spin.setValue(preset.tint)
        self.sharpness_spin.setValue(preset.sharpness)

    def _refresh_preset_combo(self, selected_name: str | None = None) -> None:
        selected_name = selected_name or (self.preset_combo.currentText() if hasattr(self, "preset_combo") else "")
        self.preset_combo.blockSignals(True)
        self.preset_combo.clear()
        for preset in list_presets():
            self.preset_combo.addItem(preset.name)
        for name in sorted(self.custom_presets):
            self.preset_combo.addItem(name)
        if selected_name:
            index = self.preset_combo.findText(selected_name)
            if index >= 0:
                self.preset_combo.setCurrentIndex(index)
        self.preset_combo.blockSignals(False)

    def update_preview(self) -> None:
        path = self._selected_preview_path()
        if path is None:
            self.original_preview_image.setPixmap(QPixmap())
            self.original_preview_image.setText("选择一张图片进行预览")
            self.original_preview_meta.setText("未选择图片")
            self.processed_preview_image.setPixmap(QPixmap())
            self.processed_preview_image.setText("点击刷新效果预览")
            self.processed_preview_meta.setText("未生成效果预览")
            return

        preview = load_preview(path)
        if preview.error or preview.thumbnail is None:
            self.original_preview_image.setPixmap(QPixmap())
            self.original_preview_image.setText("无法预览")
            self.original_preview_meta.setText(f"{path.name}\n{preview.error}")
            self.processed_preview_image.setPixmap(QPixmap())
            self.processed_preview_image.setText("点击刷新效果预览")
            self.processed_preview_meta.setText("未生成效果预览")
            return

        self.original_preview_image.setText("")
        self.original_preview_image.setPixmap(_pil_to_pixmap(preview.thumbnail))
        self.original_preview_meta.setText(
            f"{path.name}\n格式: {preview.format or '未知'}    尺寸: {preview.width} x {preview.height}"
        )
        self.processed_preview_image.setPixmap(QPixmap())
        self.processed_preview_image.setText("点击刷新效果预览")
        self.processed_preview_meta.setText("未生成效果预览")

    def update_processed_preview(self) -> None:
        path = self._selected_preview_path()
        if path is None:
            self.processed_preview_image.setPixmap(QPixmap())
            self.processed_preview_image.setText("选择一张图片进行预览")
            self.processed_preview_meta.setText("未选择图片")
            return
        try:
            options = self._collect_options()
            image = render_processed_preview(path, options)
        except Exception as exc:
            self.processed_preview_image.setPixmap(QPixmap())
            self.processed_preview_image.setText("无法生成效果预览")
            self.processed_preview_meta.setText(f"{path.name}\n{exc}")
            return

        self.processed_preview_image.setText("")
        self.processed_preview_image.setPixmap(_pil_to_pixmap(image))
        self.processed_preview_meta.setText(f"{path.name}\n效果预览    尺寸: {image.width} x {image.height}")

    def _selected_preview_path(self) -> Path | None:
        selected = self.file_list.selectedItems()
        if not selected:
            return None
        value = selected[0].data(Qt.ItemDataRole.UserRole)
        return Path(value) if value else None

    def request_stop(self) -> None:
        if self.worker is not None:
            self.worker.request_stop()
        self.stop_requested = True
        self.status_label.setText("正在停止...")

    def remove_selected_files(self) -> None:
        selected_paths = {
            Path(item.data(Qt.ItemDataRole.UserRole)).resolve()
            for item in self.file_list.selectedItems()
            if item.data(Qt.ItemDataRole.UserRole)
        }
        if not selected_paths:
            return
        self._set_file_queue([path for path in self.input_files if path.resolve() not in selected_paths])

    def clear_file_queue(self) -> None:
        self._set_file_queue([])

    def _add_input_paths(self, paths: list[Path]) -> None:
        images, ignored_count = expand_input_paths(paths)
        before_count = len(self.input_files)
        self._set_file_queue(merge_unique_images(self.input_files, images))
        added_count = len(self.input_files) - before_count
        if added_count:
            self._append_log(f"已加入 {added_count} 张图片。")
        if ignored_count:
            self._append_log(f"已忽略 {ignored_count} 个非图片或不可用项目。")

    def start_processing(self) -> None:
        try:
            options = self._collect_options()
        except ValueError as exc:
            QMessageBox.warning(self, "参数错误", str(exc))
            return
        if not self.input_files:
            QMessageBox.warning(self, "没有图片", "请选择包含受支持图片的输入文件夹。")
            return
        if not self._confirm_batch_start(options, len(self.input_files)):
            return

        self.stop_requested = False
        self.progress.setRange(0, len(self.input_files))
        self.progress.setValue(0)
        self.log.clear()
        self.start_button.setEnabled(False)
        self.stop_button.setEnabled(True)
        self._set_processing_status(0, len(self.input_files))

        self.worker_thread = QThread(self)
        self.worker = BatchWorker(list(self.input_files), options)
        self.worker.moveToThread(self.worker_thread)
        self.worker_thread.started.connect(self.worker.run)
        self.worker.progress.connect(self._on_worker_progress)
        self.worker.log.connect(self._append_log)
        self.worker.finished.connect(self._on_worker_finished)
        self.worker.finished.connect(self.worker_thread.quit)
        self.worker.finished.connect(self.worker.deleteLater)
        self.worker_thread.finished.connect(self.worker_thread.deleteLater)
        self.worker_thread.start()

    @Slot(int, int)
    def _on_worker_progress(self, current: int, total: int) -> None:
        self.progress.setValue(current)
        self._set_processing_status(current, total)

    def _set_processing_status(self, current: int, total: int) -> None:
        self.status_label.setText(f"正在处理 {current}/{total}")

    def _confirm_batch_start(self, options: ProcessingOptions, file_count: int) -> bool:
        answer = QMessageBox.question(
            self,
            "确认开始批处理",
            self._build_batch_confirmation_message(options, file_count),
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
            QMessageBox.StandardButton.No,
        )
        return answer == QMessageBox.StandardButton.Yes

    def _build_batch_confirmation_message(self, options: ProcessingOptions, file_count: int) -> str:
        return "\n".join(
            [
                "即将开始批处理，请确认以下设置：",
                "",
                f"图片数量：{file_count}",
                f"输出目录：{options.output_dir}",
                f"输出格式：{options.output_format}",
                f"质量/压缩：{options.quality}",
                f"重名处理：{_conflict_strategy_label(options.conflict_strategy)}",
                f"裁剪比例：{options.crop_aspect_ratio}",
                f"画布：{self._canvas_summary(options)}",
                f"调色预设：{options.preset_name}",
                f"重命名：{options.rename_prefix}_{options.rename_start:0{options.rename_digits}d} 起",
                f"水印：{self._watermark_summary(options.watermark)}",
                "",
                "确认后将开始处理当前列表中的图片。",
            ]
        )

    def _watermark_summary(self, watermark: WatermarkOptions) -> str:
        if not watermark.enabled:
            return "关闭"
        parts = []
        if watermark.text.strip():
            parts.append(f"文字：{watermark.text.strip()}")
        if watermark.image_path:
            parts.append(f"图片：{watermark.image_path.name}")
        return "，".join(parts) if parts else "已启用"

    def _canvas_summary(self, options: ProcessingOptions) -> str:
        if not options.canvas_enabled and options.border_width == 0:
            return "关闭"
        return f"{options.canvas_aspect_ratio}，背景 {options.canvas_background}，边框 {options.border_width}px"

    @Slot(int, int, bool, str, str, str)
    def _on_worker_finished(
        self,
        success_count: int,
        failed_count: int,
        stopped: bool,
        output_dir: str,
        report_path: str,
        latest_output_path: str,
    ) -> None:
        self.start_button.setEnabled(True)
        self.stop_button.setEnabled(False)
        self.worker = None
        self.worker_thread = None
        self.latest_report_path = Path(report_path) if report_path else None
        self.latest_output_path = Path(latest_output_path) if latest_output_path else None
        self.open_report_button.setEnabled(bool(self.latest_report_path and self.latest_report_path.exists()))
        self.retry_failed_button.setEnabled(bool(self.latest_report_path and self.latest_report_path.exists()))
        self.open_latest_output_button.setEnabled(bool(self.latest_output_path and self.latest_output_path.exists()))
        status_prefix = "已停止" if stopped else "处理完成"
        self.status_label.setText(f"{status_prefix}，输出目录：{Path(output_dir)}")
        self._show_batch_finished_summary(
            success_count=success_count,
            failed_count=failed_count,
            stopped=stopped,
            output_dir=output_dir,
            report_path=report_path,
            latest_output_name=self.latest_output_path.name if self.latest_output_path else "",
        )

    def _show_batch_finished_summary(
        self,
        success_count: int,
        failed_count: int,
        stopped: bool,
        output_dir: str,
        report_path: str,
        latest_output_name: str,
    ) -> None:
        title = "处理已停止" if stopped else ("处理完成，有失败项" if failed_count else "处理完成")
        latest_line = f"\n最近输出：{latest_output_name}" if latest_output_name else ""
        failure_line = "\n有失败项，请打开报告查看具体文件和错误信息。" if failed_count else "\n可以打开输出目录查看成品。"
        message = (
            f"成功 {success_count} 张，失败 {failed_count} 张。"
            f"\n输出目录：{output_dir}"
            f"\n报告：{report_path}"
            f"{latest_line}"
            f"{failure_line}"
        )
        answer = QMessageBox.question(
            self,
            title,
            message,
            QMessageBox.StandardButton.Open | QMessageBox.StandardButton.Ok,
            QMessageBox.StandardButton.Ok,
        )
        if answer != QMessageBox.StandardButton.Open:
            return
        report = Path(report_path) if report_path else None
        if failed_count and report and report.exists():
            os.startfile(report)
            return
        output = Path(output_dir)
        if output.exists():
            os.startfile(output)

    def open_output_folder(self) -> None:
        try:
            output_dir = self._collect_options(allow_missing_output=True, validate_watermark=False).output_dir
        except ValueError as exc:
            QMessageBox.warning(self, "无法打开", str(exc))
            return
        if not output_dir.exists():
            QMessageBox.warning(self, "输出目录不存在", f"输出目录不存在：{output_dir}")
            return
        os.startfile(output_dir)

    def open_latest_output_file(self) -> None:
        if not self.latest_output_path or not self.latest_output_path.exists():
            QMessageBox.warning(self, "没有输出文件", "还没有可打开的最近输出文件。")
            return
        os.startfile(self.latest_output_path)

    def open_latest_report(self) -> None:
        if not self.latest_report_path or not self.latest_report_path.exists():
            QMessageBox.warning(self, "没有报告", "还没有可打开的批处理报告。")
            return
        os.startfile(self.latest_report_path)

    def retry_failed_from_latest_report(self) -> None:
        if not self.latest_report_path or not self.latest_report_path.exists():
            QMessageBox.warning(self, "没有报告", "还没有可读取的批处理报告。")
            return
        try:
            failed_paths = read_failed_source_paths(self.latest_report_path)
        except Exception as exc:
            QMessageBox.warning(self, "读取报告失败", str(exc))
            return
        if not failed_paths:
            QMessageBox.information(self, "没有失败项", "最近报告中没有失败项。")
            return
        existing_paths = [path.resolve() for path in failed_paths if path.exists()]
        missing_count = len(failed_paths) - len(existing_paths)
        if not existing_paths:
            QMessageBox.warning(self, "原图不存在", "报告中的失败原图都已不存在，无法重新加入。")
            return
        before_count = len(self.input_files)
        self._set_file_queue(merge_unique_images(self.input_files, existing_paths))
        added_count = len(self.input_files) - before_count
        self._append_log(f"已从最近报告重新加入 {added_count} 个失败项。")
        message = f"已重新加入 {added_count} 个失败项。"
        if missing_count:
            message += f"\n有 {missing_count} 个失败项的原图已不存在，已跳过。"
        QMessageBox.information(self, "已加入失败项", message)

    def _collect_options(self, allow_missing_output: bool = False, validate_watermark: bool = True) -> ProcessingOptions:
        output_text = self.output_edit.text().strip()
        if not output_text:
            if not allow_missing_output:
                raise ValueError("请选择输出文件夹。")
            output_text = "processed"
        output_dir = Path(output_text)
        watermark_image = Path(self.watermark_image.text().strip()) if self.watermark_image.text().strip() else None
        if validate_watermark and watermark_image and not watermark_image.exists():
            raise ValueError("图片水印文件不存在。")
        crop_w = self.crop_w_spin.value()
        crop_h = self.crop_h_spin.value()
        if (crop_w == 0) ^ (crop_h == 0):
            raise ValueError("裁剪宽度和高度必须同时填写，或同时为 0。")
        return ProcessingOptions(
            output_dir=output_dir,
            output_format=self.format_combo.currentText(),
            quality=self.quality_spin.value(),
            preset_name=self.preset_combo.currentText(),
            exposure=self.exposure_spin.value(),
            contrast=self.contrast_spin.value(),
            saturation=self.saturation_spin.value(),
            warmth=self.warmth_spin.value(),
            tint=self.tint_spin.value(),
            sharpness=self.sharpness_spin.value(),
            auto_white_balance=self.auto_wb_check.isChecked(),
            distortion=self.distortion_spin.value(),
            crop_aspect_ratio=self.crop_ratio_combo.currentText(),
            crop_width=crop_w,
            crop_height=crop_h,
            max_edge=self.max_edge_spin.value(),
            rename_prefix=self.prefix_edit.text().strip() or "photo",
            rename_start=self.start_spin.value(),
            rename_digits=self.digits_spin.value(),
            conflict_strategy=CONFLICT_STRATEGIES.get(self.conflict_strategy_combo.currentText(), "rename"),
            canvas_enabled=self.canvas_enabled_check.isChecked(),
            canvas_aspect_ratio=self.canvas_ratio_combo.currentText(),
            canvas_background=self.canvas_background_edit.text().strip() or "#ffffff",
            border_width=self.border_width_spin.value(),
            watermark=WatermarkOptions(
                enabled=self.watermark_check.isChecked(),
                text=self.watermark_text.text(),
                image_path=watermark_image,
                position=self.watermark_position.currentText(),
                opacity=self.watermark_opacity.value(),
                size_percent=self.watermark_size.value(),
            ),
        )

    def _load_app_settings(self) -> None:
        settings = load_settings()
        self.custom_presets = dict(settings.custom_presets or {})
        self._refresh_preset_combo(settings.options.preset_name if settings.options else "自然增强")
        if settings.options is not None:
            self._apply_options_to_controls(settings.options)

    def _save_app_settings(self) -> None:
        try:
            options = self._collect_options(allow_missing_output=True, validate_watermark=False)
        except ValueError:
            options = None
        save_settings(settings=AppSettings(options=options, custom_presets=self.custom_presets))

    def _apply_options_to_controls(self, options: ProcessingOptions) -> None:
        self.output_edit.setText(str(options.output_dir))
        _set_combo_text(self.format_combo, options.output_format)
        _set_combo_text(self.preset_combo, options.preset_name)
        self.quality_spin.setValue(options.quality)
        self.exposure_spin.setValue(options.exposure)
        self.contrast_spin.setValue(options.contrast)
        self.saturation_spin.setValue(options.saturation)
        self.warmth_spin.setValue(options.warmth)
        self.tint_spin.setValue(options.tint)
        self.sharpness_spin.setValue(options.sharpness)
        self.auto_wb_check.setChecked(options.auto_white_balance)
        self.distortion_spin.setValue(options.distortion)
        _set_combo_text(self.crop_ratio_combo, options.crop_aspect_ratio)
        self.crop_w_spin.setValue(options.crop_width)
        self.crop_h_spin.setValue(options.crop_height)
        self.max_edge_spin.setValue(options.max_edge)
        self.prefix_edit.setText(options.rename_prefix)
        self.start_spin.setValue(options.rename_start)
        self.digits_spin.setValue(options.rename_digits)
        _set_combo_text(self.conflict_strategy_combo, _conflict_strategy_label(options.conflict_strategy))
        self.canvas_enabled_check.setChecked(options.canvas_enabled)
        _set_combo_text(self.canvas_ratio_combo, options.canvas_aspect_ratio)
        self.canvas_background_edit.setText(options.canvas_background)
        self.border_width_spin.setValue(options.border_width)
        self.watermark_check.setChecked(options.watermark.enabled)
        self.watermark_text.setText(options.watermark.text)
        self.watermark_image.setText(str(options.watermark.image_path) if options.watermark.image_path else "")
        _set_combo_text(self.watermark_position, options.watermark.position)
        self.watermark_opacity.setValue(options.watermark.opacity)
        self.watermark_size.setValue(options.watermark.size_percent)

    def closeEvent(self, event) -> None:  # noqa: N802 - Qt uses camelCase event names.
        self._save_app_settings()
        super().closeEvent(event)

    def _append_log(self, message: str) -> None:
        self.log.appendPlainText(message)

    def _set_file_queue(self, paths: list[Path]) -> None:
        self.input_files = paths
        self.file_list.clear()
        for path in self.input_files:
            item = QListWidgetItem(path.name)
            item.setToolTip(str(path))
            item.setData(Qt.ItemDataRole.UserRole, str(path))
            item.setSizeHint(QSize(260, 82))
            icon = _thumbnail_icon(path)
            if icon is not None:
                item.setIcon(icon)
            self.file_list.addItem(item)
        self.count_label.setText(f"待处理 {len(self.input_files)} 张图片" if self.input_files else "未导入图片")


def _double_spin(minimum: float, maximum: float, step: float, value: float) -> QDoubleSpinBox:
    spin = QDoubleSpinBox()
    spin.setRange(minimum, maximum)
    spin.setSingleStep(step)
    spin.setDecimals(2)
    spin.setValue(value)
    return spin


def _int_spin(minimum: int, maximum: int, value: int) -> QSpinBox:
    spin = QSpinBox()
    spin.setRange(minimum, maximum)
    spin.setValue(value)
    return spin


def _set_combo_text(combo: QComboBox, value: str) -> None:
    index = combo.findText(value)
    if index >= 0:
        combo.setCurrentIndex(index)


def _conflict_strategy_label(value: str) -> str:
    for label, strategy in CONFLICT_STRATEGIES.items():
        if strategy == value:
            return label
    return "自动改名"


def _thumbnail_icon(path: Path) -> QIcon | None:
    preview = load_preview(path, max_size=(72, 72))
    if preview.thumbnail is None:
        return None
    return QIcon(_pil_to_pixmap(preview.thumbnail))


def _pil_to_pixmap(image: Image.Image) -> QPixmap:
    buffer = BytesIO()
    image.save(buffer, format="PNG")
    pixmap = QPixmap()
    pixmap.loadFromData(buffer.getvalue(), "PNG")
    return pixmap
