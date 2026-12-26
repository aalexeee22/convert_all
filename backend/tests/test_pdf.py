"""PDF în Word: tabele fără linii, liste, linkuri, antet și subsol."""

import pymupdf
import pytest
from docx import Document

from convertor import pdf

ROWS = [("Produs", "Cantitate", "Valoare"), ("Mere", "10", "25 lei"), ("Pâine", "2", "9 lei")]
FONT = pymupdf.Font("cjk").buffer


def convert(source, warnings=None):
    dest = source.with_suffix(".docx")
    pdf.convert(str(source), str(dest), lambda n: None, (warnings or []).append)
    return Document(dest)


@pytest.fixture
def make_pdf(tmp_path):
    def make(pages, draw):
        document = pymupdf.open()
        for number in range(1, pages + 1):
            page = document.new_page()
            page.insert_font(fontname="F", fontbuffer=FONT)
            draw(page, number, lambda x, y, text: page.insert_text((x, y), text, fontname="F"))
        path = tmp_path / "a.pdf"
        document.save(path)
        return path

    return make


def draw_table(write, y=300, first=""):
    for index, row in enumerate(ROWS):
        for x, text in zip((60, 250, 400), (f"{first}{row[0]}", *row[1:])):
            write(x, y + index * 20, text)


def all_text(document):
    return "\n".join(t.text or "" for t in document.element.body.iter(
        "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}t"))


def test_table_without_lines(make_pdf):
    document = convert(make_pdf(1, lambda page, n, write: draw_table(write)))
    cells = [tuple(cell.text.strip() for cell in row.cells) for row in document.tables[0].rows]
    assert cells == ROWS


@pytest.mark.parametrize("markers", ["••", "--", "\uf0b7\uf0b7", ("1.", "2."), ("a)", "b)"), ("i.", "ii.")])
def test_lists_do_not_become_tables(make_pdf, markers):
    def draw(page, number, write):
        for index, marker in enumerate(markers):
            write(60, 300 + index * 20, marker)
            write(80, 300 + index * 20, f"punctul {index}")

    document = convert(make_pdf(1, draw))
    assert document.tables == []
    assert "punctul 1" in all_text(document)


def test_list_next_to_table(make_pdf):
    def draw(page, number, write):
        write(60, 280, "1.")
        write(80, 280, "un punct")
        draw_table(write)

    document = convert(make_pdf(1, draw))
    assert len(document.tables) == 1 and len(document.tables[0].rows) == 3
    assert "un punct" in all_text(document)


def test_link_text_is_kept(make_pdf):
    def draw(page, number, write):
        write(60, 300, "Vezi pagina oficială acum")
        page.insert_link({"kind": pymupdf.LINK_URI, "uri": "https://example.com/",
                          "from": pymupdf.Rect(page.search_for("pagina oficială")[0])})

    document = convert(make_pdf(1, draw))
    links = [link for p in document.paragraphs for link in p.hyperlinks]
    assert [link.address for link in links] == ["https://example.com/"]
    assert "pagina oficială" in links[0].text
    assert "Vezi" in all_text(document) and "acum" in all_text(document)


def footer_xml(document):
    return document.sections[0].footer._element.xml


def test_header_and_page_numbers(make_pdf):
    def draw(page, number, write):
        write(60, 40, "Raport anual")
        write(60, 300, f"Textul din pagina {number}")
        write(280, 810, f"Pagina {number} din 3")

    document = convert(make_pdf(3, draw))
    assert document.sections[0].header.paragraphs[0].text == "Raport anual"
    assert "PAGE" in footer_xml(document) and "NUMPAGES" in footer_xml(document)
    body = all_text(document)
    assert "Raport anual" not in body and "din 3" not in body
    assert all(f"Textul din pagina {n}" in body for n in (1, 2, 3))


def test_different_headers_stay_in_text(make_pdf):
    def draw(page, number, write):
        write(60, 40, f"Capitolul {'ABC'[number - 1]}")
        write(60, 300, "Text")

    document = convert(make_pdf(3, draw))
    assert document.sections[0].header.paragraphs[0].text == ""
    assert "Capitolul B" in all_text(document)


def test_single_page_keeps_everything(make_pdf):
    document = convert(make_pdf(1, lambda page, n, write: write(60, 40, "Titlu")))
    assert "Titlu" in all_text(document)


def test_picture_behind_header_is_kept(make_pdf):
    def draw(page, number, write):
        page.insert_image(pymupdf.Rect(300, 20, 340, 60), pixmap=pymupdf.Pixmap(
            pymupdf.csRGB, pymupdf.IRect(0, 0, 40, 40), False))
        write(60, 40, "Antet")
        write(60, 300, f"Text {number}")

    document = convert(make_pdf(2, draw))
    assert document.element.xml.count("<pic:pic") == 2
