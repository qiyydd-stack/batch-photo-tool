"""Create a clean redistributable folder for BatchPhotoTool."""

from __future__ import annotations

import shutil
from datetime import datetime
from pathlib import Path


APP_NAME = "BatchPhotoTool"


def create_release_package(project_dir: Path, date_stamp: str | None = None) -> Path:
    """Copy the packaged onedir app and docs into a dated release folder."""

    project_dir = project_dir.resolve()
    source_app_dir = project_dir / "packaged_dist" / APP_NAME
    exe_path = source_app_dir / f"{APP_NAME}.exe"
    internal_dir = source_app_dir / "_internal"
    if not exe_path.exists() or not internal_dir.exists():
        raise FileNotFoundError(
            "未找到已打包的程序。请先运行 build_exe.bat，确认 packaged_dist\\BatchPhotoTool 中存在 exe 和 _internal。"
        )

    stamp = date_stamp or datetime.now().strftime("%Y%m%d")
    release_dir = project_dir / "release" / f"{APP_NAME}-{stamp}"
    if release_dir.exists():
        shutil.rmtree(release_dir)
    release_dir.mkdir(parents=True)

    shutil.copytree(source_app_dir, release_dir / APP_NAME)
    readme_path = project_dir / "README.md"
    if readme_path.exists():
        shutil.copy2(readme_path, release_dir / "README.md")
    _write_quick_start(release_dir / "使用说明.txt")
    (release_dir / "示例输入").mkdir()
    (release_dir / "示例输出").mkdir()
    return release_dir


def _write_quick_start(path: Path) -> None:
    path.write_text(
        "\n".join(
            [
                "摄影图片批量处理工具 - 使用说明",
                "",
                "1. 打开 BatchPhotoTool 文件夹。",
                "2. 双击 BatchPhotoTool.exe 启动程序。",
                "3. 不要只复制单个 exe；BatchPhotoTool.exe 必须和 _internal 文件夹放在一起。",
                "4. 示例输入 文件夹可用于临时放测试照片；示例输出 文件夹可用于测试导出。",
                "5. 更完整说明请查看 README.md。",
                "",
            ]
        ),
        encoding="utf-8",
    )


def main() -> None:
    release_dir = create_release_package(Path(__file__).resolve().parent)
    print(f"发布包已生成：{release_dir}")


if __name__ == "__main__":
    main()
