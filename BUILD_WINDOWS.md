
# Windows Build Instructions

1) Put these files **in the same folder** as `pdfbm.py`:
   - pdfbm_gui.py
   - build_windows.bat
   - pdfbm_gui.spec (optional, advanced)
   - requirements.txt

2) Open **Command Prompt** in that folder and run:

   build_windows.bat

3) Find your executable at:

   dist\pdfbm_gui.exe

## Troubleshooting

- **"Could not import pdfbm"**: Make sure `pdfbm.py` is in the same folder when building. The build uses `--hidden-import pdfbm` to bundle it.
- **Nothing happens on double-click**: Run from `cmd` to see errors: `dist\pdfbm_gui.exe`. If an AV product blocks it, whitelist or sign the EXE.
- **Missing Python**: The script creates a local `.venv`; you need a Python 3.x install with `py` launcher (`py -3`).
- **Large EXE**: Normal for PyInstaller one-file builds.
