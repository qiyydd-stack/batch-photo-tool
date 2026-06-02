@echo off
setlocal
cd /d "%~dp0"
if not exist ".venv\Scripts\python.exe" (
    echo Missing .venv\Scripts\python.exe
    echo Run: python -m venv .venv
    echo Then run: .venv\Scripts\python.exe -m pip install -r requirements.txt
    pause
    exit /b 1
)
".venv\Scripts\python.exe" -m pip install -r requirements.txt
if errorlevel 1 pause & exit /b 1
".venv\Scripts\pyinstaller.exe" --noconfirm --clean --distpath packaged_dist --workpath packaged_build BatchPhotoTool.spec
if errorlevel 1 pause & exit /b 1
echo Built: packaged_dist\BatchPhotoTool\BatchPhotoTool.exe
pause
