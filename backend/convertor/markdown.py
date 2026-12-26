"""Conversii din Markdown cu Pandoc, inclus prin pachetul pypandoc_binary."""

import tempfile
import threading
from pathlib import Path

import pypandoc

from . import documents
from .errors import ConversionError, storage_problem
from .processes import IS_WINDOWS, run_program

HERE = Path(__file__).resolve().parent
# Markdown ca pe GitHub, plus titlul și autorul din antet.
READER = "gfm+yaml_metadata_block"
WRITERS = {"docx": "docx", "txt": "plain", "html": "html", "rtf": "rtf", "odt": "odt"}


def pandoc_path() -> str:
    name = "pandoc.exe" if IS_WINDOWS else "pandoc"
    return str(Path(pypandoc.__file__).resolve().parent / "files" / name)


def read_text(source: Path) -> str:
    """Pandoc acceptă doar UTF-8, dar fișierele vechi din Windows pot avea alt format."""
    data = source.read_bytes()
    if data.startswith((b"\xff\xfe", b"\xfe\xff")):
        return data.decode("utf-16", "replace")
    try:
        return data.decode("utf-8-sig")
    except UnicodeDecodeError:
        return data.decode("cp1250", "replace")


def _run_pandoc(source: Path, dest: Path, target: str, folder: Path, cancel: threading.Event) -> None:
    text = folder / "text.md"
    text.write_text(read_text(source), "utf-8")
    command = [
        pandoc_path(), "+RTS", "-M2G", "-RTS", str(text), "--from", READER, "--to", WRITERS[target], "--output", str(dest),
        "--standalone", "--lua-filter", str(HERE / "markdown.lua"),
        "--resource-path", str(source.parent), "--metadata", "lang=ro",
    ]
    if target == "html":
        # Titlul paginii este obligatoriu în HTML.
        command += ["--embed-resources", "--mathml", "--variable", f"pagetitle={source.stem}"]
    if target == "docx":
        command += ["--reference-doc", str(HERE / "reference.docx")]
    code, output = run_program(command, cancel)
    if code != 0:
        raise storage_problem(output) or ConversionError("engine_failed", detail=output)


def convert(source: Path, dest: Path, target: str, on_progress, on_warning,
            cancel: threading.Event, engines: list[str]) -> None:
    with tempfile.TemporaryDirectory(prefix="convertall-", ignore_cleanup_errors=True) as name:
        folder = Path(name)
        if target != "pdf":
            _run_pandoc(source, dest, target, folder, cancel)
            return
        # PDF-ul se face din DOCX, cu același motor ca documentele Word.
        document = folder / "document.docx"
        _run_pandoc(source, document, "docx", folder, cancel)
        documents.convert(document, dest, "pdf", on_progress, on_warning, cancel, engines)
