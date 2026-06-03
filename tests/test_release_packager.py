from pathlib import Path

from make_release import create_release_package


def test_create_release_package_builds_clean_release_folder(tmp_path):
    app_dir = tmp_path / "packaged_dist" / "BatchPhotoTool"
    internal_dir = app_dir / "_internal"
    internal_dir.mkdir(parents=True)
    (app_dir / "BatchPhotoTool.exe").write_bytes(b"exe")
    (internal_dir / "runtime.dll").write_bytes(b"dll")
    (tmp_path / "README.md").write_text("# Guide", encoding="utf-8")

    release_dir = create_release_package(tmp_path, date_stamp="20260603")

    assert release_dir == tmp_path / "release" / "BatchPhotoTool-20260603"
    assert (release_dir / "BatchPhotoTool" / "BatchPhotoTool.exe").exists()
    assert (release_dir / "BatchPhotoTool" / "_internal" / "runtime.dll").exists()
    assert (release_dir / "README.md").read_text(encoding="utf-8") == "# Guide"
    assert (release_dir / "使用说明.txt").exists()
    assert (release_dir / "示例输入").is_dir()
    assert (release_dir / "示例输出").is_dir()
