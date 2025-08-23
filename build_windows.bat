
@echo off
REM build_windows.bat - Build a single-file Windows executable with PyInstaller
setlocal
if not exist .venv (
    py -3 -m venv .venv
)
call .venv\Scripts\activate
python -m pip install -U pip
if exist requirements.txt (
    python -m pip install -r requirements.txt
) else (
    python -m pip install pypdf PyPDF2 pyinstaller
)
REM Clean previous builds
rmdir /s /q build 2>nul
rmdir /s /q dist 2>nul
del /q pdfbm_gui.spec 2>nul

REM IMPORTANT: ensure pdfbm.py is bundled
pyinstaller --onefile --noconsole --name pdfbm_gui --hidden-import pdfbm pdfbm_gui.py

if %ERRORLEVEL% NEQ 0 (
    echo Build failed.
    exit /b 1
)
echo.
echo Done. Find your EXE in .\dist\pdfbm_gui.exe
