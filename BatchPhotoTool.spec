# -*- mode: python ; coding: utf-8 -*-

from PyInstaller.utils.hooks import collect_dynamic_libs, collect_submodules


block_cipher = None

hiddenimports = []
hiddenimports += collect_submodules("cv2")

binaries = []
binaries += collect_dynamic_libs("cv2")

datas = [
    ("README.md", "."),
]

a = Analysis(
    ["main.py"],
    pathex=[],
    binaries=binaries,
    datas=datas,
    hiddenimports=hiddenimports,
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=[],
    win_no_prefer_redirects=False,
    win_private_assemblies=False,
    cipher=block_cipher,
    noarchive=False,
)

# The Conda-provided ucrtbase.dll can fail to overwrite during COLLECT on some
# Windows setups. Windows 10/11 already provides the UCRT runtime, so keep it
# out of the bundled internal folder.
a.binaries = TOC(
    entry for entry in a.binaries
    if entry[0].lower() != "ucrtbase.dll"
)

pyz = PYZ(a.pure, a.zipped_data, cipher=block_cipher)

exe = EXE(
    pyz,
    a.scripts,
    [],
    exclude_binaries=True,
    name="BatchPhotoTool",
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=True,
    console=False,
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
)

coll = COLLECT(
    exe,
    a.binaries,
    a.zipfiles,
    a.datas,
    strip=False,
    upx=True,
    upx_exclude=[],
    name="BatchPhotoTool",
)
