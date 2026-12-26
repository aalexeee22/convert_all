"""PDF în celelalte formate de document."""

import re
import shutil
import threading
import zipfile

import pymupdf
import pytest

from convertor import documents, router
from convertor.api import describe
from convertor.errors import Cancelled, ConversionError
from convertor.formats import targets_for
from convertor.pandoc import pandoc_path
from convertor.processes import run_program
from convertor.router import PANDOC_TARGETS

FONT = pymupdf.Font("cjk").buffer
SIGNATURES = {
    "docx": b"PK", "odt": b"PK", "epub": b"PK", "rtf": b"{\\rtf", "doc": b"\xd0\xcf\x11\xe0",
    "html": b"<!DOCTYPE html>",
}
needs_libreoffice = pytest.mark.skipif(
    documents.find_libreoffice() is None, reason="LibreOffice nu este instalat"
)


@pytest.fixture
def source(tmp_path):
    document = pymupdf.open()
    page = document.new_page()
    page.insert_font(fontname="F", fontbuffer=FONT)

    def write(x, y, text, size=11):
        page.insert_text((x, y), text, fontname="F", fontsize=size)

    write(60, 80, "Raport anual", 24)
    write(60, 140, "Text cu diacritice ăâî, <script>alert(1)</script> și *stele*.")
    for index, text in enumerate(("primul", "al doilea")):
        write(60, 200 + index * 18, "•")
        write(80, 200 + index * 18, text)
    write(60, 280, "apasă aici")
    page.insert_link({"kind": pymupdf.LINK_URI, "uri": "javascript:alert(1)",
                      "from": page.search_for("aici")[0]})
    for index, row in enumerate((("Produs", "Preț"), ("Mere", "25 lei"), ("Pere", "9 lei"))):
        write(60, 400 + index * 20, row[0])
        write(300, 400 + index * 20, row[1])
        for left, right in ((55, 290), (290, 450)):
            page.draw_rect(pymupdf.Rect(left, 385 + index * 20, right, 405 + index * 20))
    page.insert_image(pymupdf.Rect(60, 500, 160, 550), pixmap=pymupdf.Pixmap(
        pymupdf.csRGB, pymupdf.IRect(0, 0, 40, 20), False))
    path = tmp_path / "raport țintă.pdf"
    document.save(path)
    return path


@pytest.fixture
def scanned(tmp_path):
    document = pymupdf.open()
    page = document.new_page()
    picture = pymupdf.Pixmap(pymupdf.csRGB, pymupdf.IRect(0, 0, 40, 40), False)
    picture.clear_with(200)
    page.insert_image(page.rect, pixmap=picture)
    path = tmp_path / "scan.pdf"
    document.save(path)
    return path


def export(source, target, installed=("dxpdf",), cancel=None):
    dest = source.with_name(f"rezultat.{target}")
    warnings = []
    router.convert(source, dest, target, lambda n: None, warnings.append,
                       cancel or threading.Event(), list(installed))
    return dest, [warning["code"] for warning in warnings]


def as_text(path):
    reader = path.suffix[1:]
    code, output = run_program(
        [pandoc_path(), str(path), "--from", reader, "--to", "plain", "--wrap=none"], threading.Event()
    )
    assert code == 0, output
    return output


@pytest.mark.parametrize("target", PANDOC_TARGETS)
def test_every_format_without_office(source, target):
    dest, _ = export(source, target)
    if target in SIGNATURES:
        assert dest.read_bytes().startswith(SIGNATURES[target])
    text = dest.read_text("utf-8") if target in ("txt", "md") else as_text(dest)
    for expected in ("Raport anual", "ăâî", "al doilea", "aici", "25 lei"):
        assert expected in text
    assert [path.name for path in source.parent.iterdir() if path not in (source, dest)] == []


@needs_libreoffice
@pytest.mark.parametrize("target", ["doc", "odt", "rtf"])
def test_with_libreoffice(source, target):
    dest, warnings = export(source, target, ["libreoffice", "dxpdf"])
    assert dest.read_bytes().startswith(SIGNATURES[target])
    assert "fallback" not in warnings


def test_doc_needs_office(source):
    with pytest.raises(ConversionError) as error:
        export(source, "doc")
    assert error.value.as_dict() == {"code": "needs_office", "params": {"ext": "DOC"}}


def test_engines():
    installed = ["word", "excel", "powerpoint", "libreoffice", "wps", "dxpdf"]
    assert documents.engines_for("docx", "doc", installed) == ["word", "libreoffice", "wps"]
    assert documents.engines_for("docx", "odt", installed) == ["word", "libreoffice", "pandoc"]
    assert documents.engines_for("docx", "rtf", installed) == ["word", "libreoffice", "wps", "pandoc"]
    assert documents.engines_for("docx", "html", installed) == ["pandoc"]
    assert targets_for("pdf")[0] == "docx"


def test_office_failure_falls_back_to_pandoc(source, monkeypatch):
    def broken(*args):
        raise ConversionError("cannot_open")

    monkeypatch.setattr(documents, "_run_libreoffice", broken)
    dest, warnings = export(source, "odt", ["libreoffice", "dxpdf"])
    assert warnings == ["fallback"]
    assert "Raport anual" in as_text(dest)


def test_markdown_structure(source):
    dest, warnings = export(source, "md")
    text = dest.read_text("utf-8")
    assert text.startswith("# Raport anual\n")
    assert re.search(r"^- primul\n- al doilea$", text, re.M)
    assert re.search(r"^\| *Mere *\| *25 lei *\|$", text, re.M)
    assert "\\<script" in text and "\\*stele\\*" in text
    assert warnings == ["pictures_lost"] and "![" not in text and "<img" not in text


def test_html_is_safe_and_self_contained(source):
    text = export(source, "html")[0].read_text("utf-8")
    assert "<h1" in text and "<title>raport țintă</title>" in text
    assert 'src="data:image/' in text
    assert "<script" not in text and "javascript:" not in text
    assert not re.search(r'(?:src|href)="(?!data:|#)', text)


def test_epub_has_title_and_no_script(source):
    with zipfile.ZipFile(export(source, "epub")[0]) as book:
        pages = "".join(book.read(n).decode() for n in book.namelist() if n.endswith((".xhtml", ".opf")))
    assert "raport țintă" in pages
    assert "<script" not in pages and "javascript:" not in pages


@pytest.mark.parametrize("target", ["txt", "md"])
def test_scanned_has_no_text(scanned, target):
    with pytest.raises(ConversionError) as error:
        export(scanned, target)
    assert error.value.code == "no_text"


def test_scanned_keeps_the_picture(scanned):
    dest, warnings = export(scanned, "html")
    assert warnings == ["scanned"] and "data:image/" in dest.read_text("utf-8")


def test_password(source):
    locked = source.with_name("parola.pdf")
    pymupdf.open(source).save(locked, encryption=pymupdf.PDF_ENCRYPT_AES_256, user_pw="x")
    with pytest.raises(ConversionError) as error:
        export(locked, "txt")
    assert error.value.code == "password_pdf"


def test_cancel(source):
    cancel = threading.Event()
    cancel.set()
    with pytest.raises(Cancelled):
        export(source, "html", cancel=cancel)


@pytest.mark.parametrize("name", ["-o alt.pdf", "a" * 180 + ".pdf", "...pdf.pdf", "100% & 'gata'.pdf"])
def test_strange_names(source, name):
    path = source.with_name(name)
    shutil.copy(source, path)
    assert "Raport anual" in export(path, "txt")[0].read_text("utf-8")


def test_heading_style_does_not_change_the_look(source):
    from docx import Document

    document = Document(export(source, "docx")[0])
    heading = next(p for p in document.paragraphs if p.style.name == "Heading 1")
    assert heading.text.strip() == "Raport anual"
    assert heading.style.font.color.rgb is None and heading.style.font.size is None
    assert heading.style.paragraph_format.space_before is None


def test_same_name_in_two_folders(tmp_path):
    paths = [tmp_path / folder / "a.pdf" for folder in ("unu", "doi")]
    for path in paths:
        path.parent.mkdir()
        path.write_bytes(b"%PDF")
    first, second = (describe(str(path)) for path in paths)
    assert first["name"] == second["name"] and first["folder"] != second["folder"]
    assert first["folder"] == str(paths[0].parent)


def test_title_is_split_from_text(tmp_path):
    document = pymupdf.open()
    page = document.new_page()
    page.insert_text((60, 80), "Titlu mare", fontsize=22)
    page.insert_text((60, 104), "Un rand obisnuit, lipit de titlu.", fontsize=11)
    source = tmp_path / "a.pdf"
    document.save(source)
    assert export(source, "md")[0].read_text("utf-8").split("\n")[:3] == [
        "# Titlu mare", "", "Un rand obisnuit, lipit de titlu."]
