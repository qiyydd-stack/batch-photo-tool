# 摄影图片批量处理工具

一个基于 PySide6、Pillow、OpenCV 的桌面端图片批量处理工具，适合日常摄影后期批量统一调整。

## 功能

- 批量导入文件夹中的 JPG、PNG、WebP、BMP、TIFF 图片，也支持直接多选添加图片文件。
- 待处理列表支持多选删除、清空列表和重复文件自动去重。
- 支持曝光、白平衡、对比度、饱和度、锐化、畸变矫正、裁剪和缩放。
- 内置自然增强、暖色人像、冷调城市、高对比风光、柔和日系、黑白纪实预设。
- 支持文字水印和图片水印。
- 支持批量重命名、JPEG/PNG/WebP 格式转换、JPEG/WebP 质量压缩。
- 选中待处理图片后显示原图缩略图、格式和尺寸。
- 支持按当前参数手动刷新处理后效果预览，预览不保存到输出目录。
- 自动保存上次使用的处理参数，下次启动自动恢复。
- 支持把当前调色参数保存为自定义预设，也支持删除自定义预设。
- 批处理在后台线程运行，界面不会被整批任务卡住，支持停止后续任务。
- GUI 内置参数校验、错误弹窗、进度条和逐文件处理日志。

## 安装

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

## 运行

```powershell
.\.venv\Scripts\python.exe main.py
```

也可以直接双击 `启动图片处理工具.bat`。

## 基本使用

1. 点击“选择输入文件夹”批量加入一个文件夹内的图片，或点击“添加图片文件”手动多选部分图片。
2. 在右侧待处理列表中选择不需要的图片，点击“删除选中”；需要重来时点击“清空列表”。
3. 单击列表中的图片查看原图缩略图、格式和尺寸。
4. 选择输出文件夹、调色预设、输出格式、质量、重命名和水印参数。
5. 点击“刷新效果预览”查看当前参数下的处理后缩略图；这个动作不会写入输出目录。
6. 调好一套风格后，可以点击“保存为预设”，下次从调色预设下拉框直接选择。
7. 点击“开始批处理”，工具只会处理当前待处理列表中保留的图片。
8. 批处理过程中可以点击“停止”，工具会在当前图片处理完成后停止后续任务。

## 配置和预设

- 程序关闭时会自动保存当前参数到 `user_settings.json`。
- `user_settings.json` 不会提交到 Git，适合作为本机个人配置。
- 自动保存不包含待处理图片列表，避免下次打开时引用已经移动或删除的照片。
- 内置预设不能删除；“删除自定义预设”只会删除用户保存的预设。

## 测试

```powershell
.\.venv\Scripts\python.exe -m pytest -v
$files = @('main.py') + (Get-ChildItem batch_photo_tool -Filter *.py | ForEach-Object { $_.FullName })
.\.venv\Scripts\python.exe -m py_compile @files
```

## 打包 exe

双击 `build_exe.bat`，或在 PowerShell 中运行：

```powershell
.\build_exe.bat
```

打包成功后，exe 位于：

```text
packaged_dist\BatchPhotoTool\BatchPhotoTool.exe
```

这是 onedir 结构，`BatchPhotoTool.exe` 需要和同目录下的 `_internal` 文件夹放在一起使用。

## 开源借鉴说明

本项目优先使用 Pillow、OpenCV 和 PySide6 的公开 API 实现功能。可以参考开源图片批处理项目的交互和流水线设计，但复制代码时必须确认许可证允许，并在仓库中保留来源与许可证说明。
