# 摄影图片批量处理工具

一个基于 PySide6、Pillow、OpenCV 的桌面端图片批量处理工具，适合日常摄影后期批量统一调整。

## 功能

- 批量导入文件夹中的 JPG、PNG、WebP、BMP、TIFF 图片，也支持直接多选添加图片文件。
- 待处理列表支持多选删除、清空列表和重复文件自动去重。
- 支持曝光、白平衡、对比度、饱和度、锐化、畸变矫正、裁剪和缩放。
- 内置自然增强、暖色人像、冷调城市、高对比风光、柔和日系、黑白纪实预设。
- 支持文字水印和图片水印。
- 支持批量重命名、JPEG/PNG/WebP 格式转换、JPEG/WebP 质量压缩。
- GUI 内置参数校验、错误弹窗、进度条和逐文件处理日志。

## 安装

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

## 运行

```powershell
python main.py
```

## 基本使用

1. 点击“选择输入文件夹”批量加入一个文件夹内的图片，或点击“添加图片文件”手动多选部分图片。
2. 在右侧待处理列表中选择不需要的图片，点击“删除选中”；需要重来时点击“清空列表”。
3. 选择输出文件夹、调色预设、输出格式、质量、重命名和水印参数。
4. 点击“开始批处理”，工具只会处理当前待处理列表中保留的图片。

## 测试

```powershell
python -m pytest -v
python -m py_compile main.py batch_photo_tool/*.py
```

## 开源借鉴说明

本项目优先使用 Pillow、OpenCV 和 PySide6 的公开 API 实现功能。可以参考开源图片批处理项目的交互和流水线设计，但复制代码时必须确认许可证允许，并在仓库中保留来源与许可证说明。
