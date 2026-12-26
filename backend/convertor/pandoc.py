"""Conversii cu Pandoc, inclus prin pachetul pypandoc_binary."""

import html
import re
import tempfile
import threading
from pathlib import Path

import pypandoc

from .errors import ConversionError, storage_problem
from .processes import IS_WINDOWS, run_program

HERE = Path(__file__).resolve().parent
READERS = {
    # Markdown ca pe GitHub, plus titlul și autorul din antet.
    "md": "gfm+yaml_metadata_block", "markdown": "gfm+yaml_metadata_block",
    "txt": "html", "html": "html", "htm": "html", "epub": "epub",
    "docx": "docx", "docm": "docx", "odt": "odt", "rtf": "rtf", "pptx": "pptx", "pptm": "pptx",
}
WRITERS = {
    "docx": "docx", "txt": "plain", "html": "html", "rtf": "rtf", "odt": "odt",
    "md": "gfm", "epub": "epub", "pptx": "pptx",
}
PICTURES_LOST = "convertall: pictures lost"  # scris de clean.lua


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


def text_to_html(text: str) -> str:
    """Rândurile goale despart paragrafele, iar celelalte rânduri se păstrează."""
    paragraphs = re.split(r"\n\s*\n", text.replace("\r\n", "\n").replace("\r", "\n"))
    return "\n".join(
        "<p>" + html.escape(paragraph.strip("\n")).replace("\n", "<br>") + "</p>"
        for paragraph in paragraphs if paragraph.strip()
    )


def _run(arguments: list[str], cancel: threading.Event) -> str:
    code, output = run_program([pandoc_path(), "+RTS", "-M2G", "-RTS", *arguments], cancel)
    if code != 0:
        raise storage_problem(output) or ConversionError("engine_failed", detail=output)
    return output


def convert(source: Path, dest: Path, target: str, on_warning, cancel: threading.Event,
            from_pdf: bool = False, title: str = "") -> None:
    ext = source.suffix[1:].lower()
    reader = READERS[ext]
    title = title or source.stem
    options = ["--lua-filter", str(HERE / "clean.lua")]
    if from_pdf:
        options += ["--lua-filter", str(HERE / "from_pdf.lua")]
    if target == "md" or from_pdf and target == "txt":
        options.append("--wrap=none")
    if target != "md":
        # Pentru MD ar adăuga un antet cu limba.
        options += ["--standalone", "--metadata", "lang=ro"]
    if target == "html":
        # Titlul paginii este obligatoriu în HTML.
        options += ["--embed-resources", "--mathml", "--variable", f"pagetitle={title}"]
    if target == "epub":
        options += ["--metadata", f"title={title}"]
    if target == "docx" and not from_pdf:
        options += ["--reference-doc", str(HERE / "reference.docx")]

    with tempfile.TemporaryDirectory(prefix="convertall-", ignore_cleanup_errors=True) as name:
        folder = Path(name)
        if reader == "html":
            text = read_text(source)
            page = folder / "text.html"
            options += ["--resource-path", str(source.parent)]
            page.write_text(text_to_html(text) if ext == "txt" else text, "utf-8")
            # Citit izolat, pentru că un <iframe> ar putea aduce alte fișiere de pe calculator.
            source, reader = folder / "text.json", "json"
            _run(["--sandbox", str(page), "--from", "html", "--to", "json", "--output", str(source)], cancel)
        elif reader.startswith("gfm"):
            text = folder / "text.md"
            text.write_text(read_text(source), "utf-8")
            options += ["--resource-path", str(source.parent)]
            source = text
        else:
            options.append("--sandbox")
        output = _run([str(source), "--from", reader, "--to", WRITERS[target], "--output", str(dest),
                       *options], cancel)
    if target == "md" and PICTURES_LOST in output:
        on_warning({"code": "pictures_lost", "params": {}})
