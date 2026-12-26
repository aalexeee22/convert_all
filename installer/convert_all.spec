# Rețeta de împachetare. Se rulează prin build.bat sau build.sh.
import importlib.util
import shutil
import sys
from pathlib import Path

from PyInstaller.utils.hooks import collect_data_files

root = Path(SPECPATH).parent
icon = str(root / "installer" / ("icon.icns" if sys.platform == "darwin" else "icon.ico"))

pandoc = "pandoc.exe" if sys.platform == "win32" else "pandoc"
pandoc_dir = Path(importlib.util.find_spec("pypandoc").origin).parent / "files"

analysis = Analysis(
    [str(root / "backend" / "main.py")],
    pathex=[str(root / "backend")],
    binaries=[(str(pandoc_dir / pandoc), "pypandoc/files")],
    datas=[
        (str(root / "frontend" / "dist"), "interface"),
        # Cu fișierele .py, ca să existe folderul docx/parts, prin care python-docx își caută șabloanele.
        *collect_data_files("docx", include_py_files=True),
        (str(root / "backend/convertor/clean.lua"), "convertor"),
        (str(root / "backend/convertor/from_pdf.lua"), "convertor"),
        (str(root / "backend/convertor/reference.docx"), "convertor"),
        # Datele pentru recunoașterea textului, câte un fișier pentru fiecare limbă.
        (str(root / "backend/convertor/tessdata"), "convertor/tessdata"),
        *collect_data_files("pptx"),
    ],
    # Importate doar când e nevoie de ele, în procesul separat de conversie.
    hiddenimports=["dxpdf", "pdf2docx", "docx", "pptx", "openpyxl", "pillow_heif", "_cffi_backend"]
    + (["win32com.client", "pythoncom", "pywintypes"] if sys.platform == "win32" else []),
    excludes=["tkinter", "pytest"],
)
exe = EXE(
    PYZ(analysis.pure),
    analysis.scripts,
    exclude_binaries=True,
    name="ConvertAll",
    icon=icon,
    console=False,
)
bundle = COLLECT(exe, analysis.binaries, analysis.datas, name="ConvertAll")
if sys.platform == "win32":
    shutil.copy(root / "installer" / "ConvertAll.exe.config", Path(DISTPATH) / "ConvertAll")
if sys.platform == "darwin":
    BUNDLE(bundle, name="Convert All.app", icon=icon, bundle_identifier="local.convertall")
