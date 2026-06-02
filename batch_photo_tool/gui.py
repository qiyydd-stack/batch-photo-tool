"""PySide6 user interface for the batch photo tool."""

from __future__ import annotations

from io import BytesIO
from pathlib import Path

from PIL import Image
from PySide6.QtCore import QObject, QThread, Qt, Signal, Slot
from PySide6.QtGui import QPixmap
from PySide6.QtWidgets import (
    QApplication,
    QCheckBox,
    QComboBox,
    QFileDialog,
    QFormLayout,
    QGridLayout,
    QGroupBox,
    QHBoxLayout,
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

from .file_utils import discover_images, merge_unique_images
from .image_processor import process_image, render_processed_preview
from .models import ProcessingOptions, WatermarkOptions
from .presets import list_presets
from .preview import load_preview


class BatchWorker(QObject):
    """Run batch processing away from the GUI thread."""

    progress = Signal(int, int)
    log = Signal(str)
    finished = Signal(int, int, bool, str)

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
        for offset, path in enumerate(self.paths):
            if self._stop_requested:
                stopped = True
                self.log.emit("用户停止了批处理。")
                break
            sequence = self.options.rename_start + offset
            try:
                result = process_image(path, self.options, sequence)
            except Exception as exc:
                failed_count += 1
                self.log.emit(f"失败: {path.name} - {exc}")
            else:
                if result.success and result.output_path:
                    success_count += 1
                    self.log.emit(f"完成: {path.name} -> {result.output_path.name}")
                else:
                    failed_count += 1
                    self.log.emit(f"失败: {path.name} - {result.error}")
            self.progress.emit(offset + 1, len(self.paths))
        self.finished.emit(success_count, failed_count, stopped, str(self.options.output_dir))

    def request_stop(self) -> None:
        self._stop_requested = True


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
        self._build_ui()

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
        layout.addWidget(self._build_watermark_group())
        layout.addStretch(1)
        return panel

    def _build_adjustment_group(self) -> QGroupBox:
        group = QGroupBox("调整与预设")
        form = QFormLayout(group)
        self.preset_combo = QComboBox()
        for preset in list_presets():
            self.preset_combo.addItem(preset.name)
        self.exposure_spin = _double_spin(-2.0, 2.0, 0.05, 0.0)
        self.contrast_spin = _double_spin(0.1, 3.0, 0.05, 1.0)
        self.saturation_spin = _double_spin(0.0, 3.0, 0.05, 1.0)
        self.warmth_spin = _double_spin(-1.0, 1.0, 0.05, 0.0)
        self.tint_spin = _double_spin(-1.0, 1.0, 0.05, 0.0)
        self.sharpness_spin = _double_spin(0.0, 3.0, 0.05, 1.0)
        self.auto_wb_check = QCheckBox("启用自动白平衡")
        self.distortion_spin = _double_spin(-1.0, 1.0, 0.05, 0.0)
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
        form.addRow("裁剪宽度", self.crop_w_spin)
        form.addRow("裁剪高度", self.crop_h_spin)
        form.addRow("最大边缩放", self.max_edge_spin)
        return group

    def _build_output_group(self) -> QGroupBox:
        group = QGroupBox("输出")
        form = QFormLayout(group)
        self.format_combo = QComboBox()
        self.format_combo.addItems(["JPEG", "PNG", "WEBP"])
        self.quality_spin = _int_spin(1, 100, 88)
        self.prefix_edit = QLineEdit("photo")
        self.start_spin = _int_spin(0, 999999, 1)
        self.digits_spin = _int_spin(1, 8, 3)
        form.addRow("格式", self.format_combo)
        form.addRow("质量/压缩", self.quality_spin)
        form.addRow("文件前缀", self.prefix_edit)
        form.addRow("起始序号", self.start_spin)
        form.addRow("序号位数", self.digits_spin)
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
        self.count_label = QLabel("未导入图片")
        self.file_list = QListWidget()
        self.file_list.setSelectionMode(QListWidget.SelectionMode.ExtendedSelection)
        self.file_list.itemSelectionChanged.connect(self.update_preview)
        self.log = QPlainTextEdit()
        self.log.setReadOnly(True)
        self.preview_image = QLabel("选择一张图片进行预览")
        self.preview_image.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.preview_image.setMinimumHeight(260)
        self.preview_image.setStyleSheet("QLabel { border: 1px solid #b8b8b8; background: #f4f4f4; }")
        self.preview_meta = QLabel("未选择图片")
        self.preview_meta.setWordWrap(True)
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
        layout.addWidget(self.count_label)
        layout.addWidget(buttons)
        layout.addWidget(self.file_list, 3)
        layout.addWidget(QLabel("图片预览"))
        layout.addWidget(self.preview_image, 2)
        layout.addWidget(self.preview_meta)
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
        layout.addWidget(QLabel("处理日志"))
        layout.addWidget(self.log, 2)
        return panel

    def _build_footer(self) -> QWidget:
        panel = QWidget()
        layout = QHBoxLayout(panel)
        self.progress = QProgressBar()
        self.status_label = QLabel("就绪")
        self.start_button = QPushButton("开始批处理")
        self.stop_button = QPushButton("停止")
        self.stop_button.setEnabled(False)
        self.start_button.clicked.connect(self.start_processing)
        self.stop_button.clicked.connect(self.request_stop)
        layout.addWidget(self.progress, 1)
        layout.addWidget(self.status_label)
        layout.addWidget(self.start_button)
        layout.addWidget(self.stop_button)
        return panel

    def choose_input_folder(self) -> None:
        folder = QFileDialog.getExistingDirectory(self, "选择输入文件夹")
        if not folder:
            return
        self.input_edit.setText(folder)
        self._set_file_queue(merge_unique_images(self.input_files, discover_images(Path(folder))))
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
        self._set_file_queue(merge_unique_images(self.input_files, [Path(path) for path in paths]))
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

    def update_preview(self) -> None:
        path = self._selected_preview_path()
        if path is None:
            self.preview_image.setText("选择一张图片进行预览")
            self.preview_image.setPixmap(QPixmap())
            self.preview_meta.setText("未选择图片")
            return

        preview = load_preview(path)
        if preview.error or preview.thumbnail is None:
            self.preview_image.setText("无法预览")
            self.preview_image.setPixmap(QPixmap())
            self.preview_meta.setText(f"{path.name}\n{preview.error}")
            return

        self.preview_image.setText("")
        self.preview_image.setPixmap(_pil_to_pixmap(preview.thumbnail))
        self.preview_meta.setText(
            f"{path.name}\n格式: {preview.format or '未知'}    尺寸: {preview.width} x {preview.height}"
        )

    def update_processed_preview(self) -> None:
        path = self._selected_preview_path()
        if path is None:
            self.preview_image.setText("选择一张图片进行预览")
            self.preview_image.setPixmap(QPixmap())
            self.preview_meta.setText("未选择图片")
            return
        try:
            options = self._collect_options()
            image = render_processed_preview(path, options)
        except Exception as exc:
            self.preview_image.setText("无法生成效果预览")
            self.preview_image.setPixmap(QPixmap())
            self.preview_meta.setText(f"{path.name}\n{exc}")
            return

        self.preview_image.setText("")
        self.preview_image.setPixmap(_pil_to_pixmap(image))
        self.preview_meta.setText(f"{path.name}\n效果预览    尺寸: {image.width} x {image.height}")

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

    def start_processing(self) -> None:
        try:
            options = self._collect_options()
        except ValueError as exc:
            QMessageBox.warning(self, "参数错误", str(exc))
            return
        if not self.input_files:
            QMessageBox.warning(self, "没有图片", "请选择包含受支持图片的输入文件夹。")
            return

        self.stop_requested = False
        self.progress.setRange(0, len(self.input_files))
        self.progress.setValue(0)
        self.log.clear()
        self.start_button.setEnabled(False)
        self.stop_button.setEnabled(True)
        self.status_label.setText("正在处理...")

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
        self.status_label.setText(f"完成 {current}/{total}")

    @Slot(int, int, bool, str)
    def _on_worker_finished(self, success_count: int, failed_count: int, stopped: bool, output_dir: str) -> None:
        self.start_button.setEnabled(True)
        self.stop_button.setEnabled(False)
        self.worker = None
        self.worker_thread = None
        self.status_label.setText("就绪")
        title = "处理已停止" if stopped else "处理完成"
        QMessageBox.information(self, title, f"成功 {success_count} 张，失败 {failed_count} 张。\n输出目录：{output_dir}")

    def _collect_options(self) -> ProcessingOptions:
        output_text = self.output_edit.text().strip()
        if not output_text:
            raise ValueError("请选择输出文件夹。")
        output_dir = Path(output_text)
        watermark_image = Path(self.watermark_image.text().strip()) if self.watermark_image.text().strip() else None
        if watermark_image and not watermark_image.exists():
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
            crop_width=crop_w,
            crop_height=crop_h,
            max_edge=self.max_edge_spin.value(),
            rename_prefix=self.prefix_edit.text().strip() or "photo",
            rename_start=self.start_spin.value(),
            rename_digits=self.digits_spin.value(),
            watermark=WatermarkOptions(
                enabled=self.watermark_check.isChecked(),
                text=self.watermark_text.text(),
                image_path=watermark_image,
                position=self.watermark_position.currentText(),
                opacity=self.watermark_opacity.value(),
                size_percent=self.watermark_size.value(),
            ),
        )

    def _append_log(self, message: str) -> None:
        self.log.appendPlainText(message)

    def _set_file_queue(self, paths: list[Path]) -> None:
        self.input_files = paths
        self.file_list.clear()
        for path in self.input_files:
            item = QListWidgetItem(str(path))
            item.setData(Qt.ItemDataRole.UserRole, str(path))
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


def _pil_to_pixmap(image: Image.Image) -> QPixmap:
    buffer = BytesIO()
    image.save(buffer, format="PNG")
    pixmap = QPixmap()
    pixmap.loadFromData(buffer.getvalue(), "PNG")
    return pixmap
