# 摄影图片批量处理工具

一个基于 PySide6、Pillow、OpenCV 的桌面端图片批量处理工具，适合日常摄影后期批量统一调色、加水印、重命名、压缩和导出。

## 当前功能

- 支持导入整个文件夹，也支持多选添加单张图片文件。
- 支持把图片或文件夹直接拖入右侧待处理队列。
- 待处理队列支持多选删除、清空列表、重复文件自动去重。
- 队列中显示缩略图和文件名，鼠标悬停可查看完整路径。
- 支持曝光、白平衡、对比度、饱和度、色温、色调、锐化、畸变矫正、裁剪和缩放。
- 支持按 1:1、4:5、16:9、3:2 等比例居中批量裁剪。
- 内置多套调色预设，也支持保存和删除自定义预设。
- 支持文字水印和图片水印。
- 支持批量重命名、JPEG/PNG/WebP 格式转换、JPEG/WebP 质量压缩。
- 支持高质量 JPEG、社交平台压缩、WebP 轻量图、PNG 保真等输出模板。
- 支持输出文件重名处理：自动改名、跳过已有文件、覆盖已有文件。
- 支持纯色画布、边框宽度和常用画布比例。
- 支持原图和处理后效果并排预览。
- 批处理在后台线程运行，界面不会被整批任务卡住。
- 开始处理前会弹出确认摘要，避免误处理。
- 批处理结束后生成 CSV 报告；如果有失败项，完成弹窗可直接打开报告。
- 支持从最近报告重新加入失败项，方便修正问题后重试。
- 自动保存上次使用的参数和自定义预设。

## 直接使用 exe

已打包版本位于：

```text
D:\Codex\photo\packaged_dist\BatchPhotoTool\BatchPhotoTool.exe
```

这是 onedir 结构，`BatchPhotoTool.exe` 必须和同目录下的 `_internal` 文件夹放在一起。不要只复制 exe 单个文件。

也可以双击项目根目录下的：

```text
D:\Codex\photo\启动图片处理工具.bat
```

## 从源码运行

在 PowerShell 中进入项目目录：

```powershell
cd D:\Codex\photo
```

创建并安装依赖：

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

启动程序：

```powershell
.\.venv\Scripts\python.exe main.py
```

## 基本使用流程

1. 点击“选择输入文件夹”批量加入一个文件夹里的图片，或点击“添加图片文件”手动多选部分图片。
2. 也可以把图片文件或文件夹拖入右侧待处理队列。
3. 在待处理队列中选中不需要的图片，点击“删除选中”；需要重来时点击“清空列表”。
4. 单击队列中的图片查看原图缩略图、格式和尺寸。
5. 设置输出文件夹、调色预设、输出模板、格式、质量、重命名、重名处理、画布边框和水印参数。
6. 点击“刷新效果预览”查看当前参数下的处理后预览；右侧会并排显示原图和处理后效果，预览不会写入输出目录。
7. 点击“开始批处理”，确认摘要无误后开始处理当前队列中的图片。
8. 处理过程中可以点击“停止”，程序会在当前图片处理完成后停止后续任务。
9. 处理结束后，可以在完成弹窗中打开报告或输出目录，也可以用底部按钮打开最近输出文件和最近报告。
10. 如果报告里有失败项，修正原图或参数后点击“重新加入失败项”，程序会把最近报告中仍然存在的失败原图重新加入队列。

## 批处理报告

每次批处理结束都会在当前输出目录生成报告：

```text
batch_report_YYYYMMDD_HHMMSS.csv
```

报告字段包括：

- 原始文件路径
- 输出文件路径
- 成功或失败状态
- 错误信息
- 单张图片处理耗时

CSV 使用 UTF-8 BOM 编码，Windows 上用 Excel 或 WPS 打开中文不容易乱码。

## 配置和预设

- 程序关闭时会自动保存当前参数到 `user_settings.json`。
- `user_settings.json` 不提交到 Git，适合作为本机个人配置。
- 自动保存不包含待处理图片列表，避免下次打开时引用已经移动或删除的照片。
- 内置预设不能删除；“删除自定义预设”只会删除用户保存的预设。

## 测试

运行全部测试：

```powershell
.\.venv\Scripts\python.exe -m pytest -v
```

语法编译检查：

```powershell
$files = @('main.py') + (Get-ChildItem batch_photo_tool -Filter *.py | ForEach-Object { $_.FullName })
.\.venv\Scripts\python.exe -m py_compile @files
```

离屏启动烟测：

```powershell
$env:QT_QPA_PLATFORM='offscreen'
$env:BATCH_PHOTO_TOOL_SMOKE='1'
.\.venv\Scripts\python.exe main.py
```

## 打包 exe

双击：

```text
build_exe.bat
```

或在 PowerShell 中运行：

```powershell
.\.venv\Scripts\pyinstaller.exe --noconfirm --clean --distpath packaged_dist --workpath packaged_build BatchPhotoTool.spec
```

打包完成后生成：

```text
packaged_dist\BatchPhotoTool\BatchPhotoTool.exe
```

## 生成发布包

先完成 exe 打包，然后双击：

```text
make_release.bat
```

或在 PowerShell 中运行：

```powershell
.\.venv\Scripts\python.exe make_release.py
```

生成目录示例：

```text
release\BatchPhotoTool-YYYYMMDD
```

发布目录会包含：

- `BatchPhotoTool\BatchPhotoTool.exe`
- `BatchPhotoTool\_internal`
- `README.md`
- `使用说明.txt`
- `示例输入`
- `示例输出`

## 常见问题

**双击 exe 没反应**

确认没有只复制 `BatchPhotoTool.exe` 单文件，必须保留同目录下的 `_internal` 文件夹。

**输出目录找不到**

先在界面左侧选择输出文件夹。处理完成后也可以点击“打开输出文件夹”。

**输出文件重名怎么办**

在“重名处理”中选择：自动改名会保留已有文件并追加编号；跳过已有文件会在报告中记录“跳过”；覆盖已有文件会直接写回同名输出文件。

**如何给照片加白边或统一画布比例**

在“画布与边框”中启用画布，选择 1:1、4:5、16:9、3:2 等比例，设置背景颜色和边框宽度。背景颜色使用 `#ffffff` 这类十六进制颜色。

**裁剪比例和画布比例有什么区别**

“裁剪比例”会先裁掉图片边缘，让照片本身变成指定比例；“画布比例”不会裁图，而是给照片外面补背景画布。

**为什么列表里没有某些文件**

程序只导入支持的图片格式：JPG、JPEG、PNG、WebP、BMP、TIFF。

**处理失败怎么看原因**

批处理结束后点击完成弹窗里的“打开”，或点击底部“打开最近报告”，查看 CSV 报告中的错误信息。

**失败文件怎么重新处理**

确认原图还在原路径后，点击底部“重新加入失败项”。程序会读取最近报告，只把失败且仍存在的原图加入队列。

**中文显示乱码**

源码和报告都按 UTF-8 保存。PowerShell 旧编码环境可能显示异常，但程序界面和 CSV 报告应正常。

## 开源借鉴说明

本项目优先使用 Pillow、OpenCV 和 PySide6 的公开 API 实现功能。可以参考开源图片批处理项目的交互和流水线设计，但复制代码时必须确认许可证允许，并在仓库中保留来源与许可证说明。
