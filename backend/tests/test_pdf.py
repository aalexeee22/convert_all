"""PDF în Word: tabele fără linii, liste, linkuri, antet și subsol."""

import re

import pymupdf
import pytest
from docx import Document
from docx.enum.text import WD_TAB_ALIGNMENT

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


# --- Paragrafe, spații și linii ----------------------------------------------

POEM = ["Sunt zece ani. Ce curios îmi pare", "Aspectul lucrurilor vechi, uitate!",
        "Ca dintr-un somn, deodată tulburate,", "Parcă privesc c-un aer de mirare..."]
PROSE = ("Scrisoarea lui Radu ne-a delectat prin umorul ei dens, un obicei luat de la tata care îi "
         "relata pe larg întâmplările de peste zi. ") * 3


def typeset(tmp_path, body, pages=1, css=""):
    """Un PDF așezat în pagină ca de un editor de text."""
    path = tmp_path / "t.pdf"
    story = pymupdf.Story(f"<body>{body * pages}</body>", user_css=f"* {{font-family: serif}} {css}")
    writer = pymupdf.DocumentWriter(str(path))
    more = True
    while more:
        device = writer.begin_page(pymupdf.Rect(0, 0, 595, 842))
        more, _ = story.place(pymupdf.Rect(60, 80, 535, 760))
        story.draw(device)
        writer.end_page()
    writer.close()
    return path


def texts(document):
    return [" ".join(p.text.split()) for p in document.paragraphs if p.text.strip()]


@pytest.mark.parametrize("css", ["", "p {text-align: justify}", "p {text-indent: 30px}"])
def test_paragraphs_are_kept_whole(tmp_path, css):
    source = [" ".join(PROSE.split()), "Un rând scurt.", " ".join(PROSE.split()[:40]) + "."]
    path = typeset(tmp_path, "".join(f"<p>{text}</p>" for text in source), css="p {margin: 0}" + css)
    assert texts(convert(path)) == source


def test_every_verse_is_a_paragraph(make_pdf):
    def draw(page, number, write):
        write(60, 200, "x" * 80)
        for index, verse in enumerate(POEM):
            write(60, 300 + index * 14, verse)

    document = convert(make_pdf(1, draw))
    assert texts(document)[1:] == POEM
    # Nimic nu îngustează rândul, deci versul nu se poate rupe.
    assert all((p.paragraph_format.right_indent or 0) <= 0 for p in document.paragraphs[-4:])


def test_points_stay_at_the_right_edge(make_pdf):
    start = "2. Menționează două domenii artistice în care se manifestă talentul"

    def draw(page, number, write):
        write(60, 300, start.replace("ț", "ţ"))
        write(60, 314, "personajului din text.")
        write(480, 314, "6 puncte")
        write(60, 328, "3. Explică un motiv.")

    document = convert(make_pdf(1, draw))
    assert texts(document)[1:] == ["3. Explică un motiv."]
    assert texts(document)[0].endswith("talentul personajului din text. 6 puncte")
    stops = document.paragraphs[-2].paragraph_format.tab_stops
    assert [stop.alignment for stop in stops] == [WD_TAB_ALIGNMENT.RIGHT]


def test_line_under_text_becomes_border(make_pdf):
    def draw(page, number, write):
        write(60, 300, "SUBIECTUL I")
        page.draw_line((60, 305), (500, 305))
        write(60, 330, "Textul de sub linie")

    document = convert(make_pdf(1, draw))
    ruled = [p.text.strip() for p in document.paragraphs if p._p.xpath("./w:pPr/w:pBdr/w:bottom")]
    assert ruled == ["SUBIECTUL I"]


def test_condensed_letters(tmp_path):
    document = pymupdf.open()
    page = document.new_page()
    x = 60
    for letter in "Litere mai apropiate decat in font":
        page.insert_text((x, 300), letter, fontname="helv", fontsize=12)
        x += pymupdf.get_text_length(letter, "helv", 12) - 0.5
    document.save(tmp_path / "a.pdf")
    xml = convert(tmp_path / "a.pdf").element.xml
    values = re.findall(r'<w:rPr>.*?<w:spacing w:val="(-?\d+)"/>.*?</w:rPr>', xml, re.S)
    assert values and all(-12 <= int(value) <= -9 for value in values)


def test_installed_font_names(tmp_path):
    document = pymupdf.open()
    document.new_page().insert_text((60, 300), "Text simplu", fontname="helv")
    document.save(tmp_path / "a.pdf")
    xml = convert(tmp_path / "a.pdf").element.xml
    assert 'w:ascii="Arial"' in xml and "Helvetica" not in xml


def test_header_in_two_parts_with_line(make_pdf):
    def draw(page, number, write):
        write(60, 40, "Limba română")
        write(480, 40, "Model")
        page.draw_line((60, 46), (530, 46))
        write(60, 300, f"Text {number}")

    document = convert(make_pdf(2, draw))
    header = document.sections[0].header
    assert [p.text for p in header.paragraphs] == ["Limba română\tModel"]
    assert header._element.xpath(".//w:pBdr/w:bottom")
    assert not document.element.body.xpath(".//w:pBdr")


def test_two_columns(make_pdf):
    left = [f"Rândul {n} din coloana din stânga a paginii" for n in range(8)]
    right = [f"Rândul {n} din coloana din dreapta aici" for n in range(4)]

    def draw(page, number, write):
        for x, rows in ((50, left), (320, right)):
            for index, text in enumerate(rows):
                write(x, 200 + index * 14, text)

    document = convert(make_pdf(1, draw))
    assert " ".join(texts(document)) == " ".join(left + right)
    assert document.element.xml.count('<w:br w:type="column"/>') == 1
    assert "nextColumn" not in document.element.xml


def test_no_empty_header_is_added(make_pdf):
    document = convert(make_pdf(1, lambda page, n, write: write(60, 300, "Text")))
    assert "headerReference" not in document.element.xml
