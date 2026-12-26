"""PDF în DOCX cu pdf2docx, plus ce nu știe el: liste, antete și subsoluri."""

import logging
import re
from collections import Counter
from contextlib import suppress
from copy import deepcopy
from dataclasses import dataclass

import pymupdf
from docx import Document
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_TAB_ALIGNMENT
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Pt, RGBColor
from docx.text.paragraph import Paragraph
from pdf2docx import Converter
from pdf2docx.layout import Blocks as layout_blocks
from pdf2docx.text.Lines import Lines

from . import ocr, pdf_layout
from .errors import ConversionError

# Buline din fonturile Symbol și Wingdings, care altfel apar ca pătrățele.
BULLETS = {
    "\uf0b7": "•", "\uf0a7": "▪", "\uf0d8": "➢", "\uf0fc": "✓", "\uf076": "❖", "\uf0a8": "◻",
}
LIST_MARKER = re.compile(
    rf"\s*(?:[{''.join(BULLETS)}•◦▪●○■□➢✓❖◻‣⁃–—*o-]|\(?(?:\d{{1,3}}|[a-zA-Z]|[ivxIVX]{{1,5}})[.)])\s*"
)
# Numele din PDF pe care Word nu le găsește printre fonturile instalate.
FONT_NAMES = {
    "ArialMT": "Arial", "Helvetica": "Arial", "ArialNarrow": "Arial Narrow",
    "TimesNewRomanPSMT": "Times New Roman", "TimesNewRomanPS": "Times New Roman",
    "TimesNewRoman": "Times New Roman", "Times": "Times New Roman",
    "CourierNewPSMT": "Courier New", "CourierNewPS": "Courier New", "CourierNew": "Courier New",
    "Courier": "Courier New", "SymbolMT": "Symbol", "ComicSansMS": "Comic Sans MS",
    "TrebuchetMS": "Trebuchet MS", "BookAntiqua": "Book Antiqua", "SegoeUI": "Segoe UI",
    "CenturyGothic": "Century Gothic", "PalatinoLinotype": "Palatino Linotype",
    "BookmanOldStyle": "Bookman Old Style",
}
# Antetul și subsolul se caută doar în această parte de sus și de jos a paginii.
MARGIN = 0.12


# --- Tabele fără linii -------------------------------------------------------
# pdf2docx (versiune fixată în requirements.txt) ia listele numerotate drept tabele.


def _rows(lines) -> list[list]:
    rows: list[list] = []
    bottom = None
    for line in sorted(lines, key=lambda line: line.bbox.y0):
        middle = (line.bbox.y0 + line.bbox.y1) / 2
        if bottom is None or middle > bottom:
            rows.append([])
            bottom = line.bbox.y1
        rows[-1].append(line)
        bottom = max(bottom, line.bbox.y1)
    return [sorted(row, key=lambda line: line.bbox.x0) for row in rows]


def _is_list_row(row) -> bool:
    return len(row) == 2 and bool(LIST_MARKER.fullmatch(row[0].text))


_collect_stream_lines = layout_blocks.Blocks.collect_stream_lines


def _collect_table_lines(self, *args, **kwargs):
    """Scoate listele dintre tabele. Un singur rând aliniat nu este încă un tabel."""
    kwargs["list_not_table"] = False
    result = []
    for group in _collect_stream_lines(self, *args, **kwargs):
        table: list[list] = []
        for row in [*_rows(group), None]:
            if row is not None and not _is_list_row(row):
                table.append(row)
                continue
            # Rândurile apropiate vin uneori împreună, deși doar unul are bucăți alăturate.
            if len(table) > 1 and sum(len(cells) > 1 for cells in table) != 1:
                result.append(Lines([line for cells in table for line in cells]))
            table = []
    return result


layout_blocks.Blocks.collect_stream_lines = _collect_table_lines
pdf_layout.install()


# --- Antet și subsol ---------------------------------------------------------


@dataclass
class Repeated:
    """Un text care apare pe toate paginile, eventual cu numărul paginii în el."""

    template: str  # {page} și {total} țin locul numerelor
    box: pymupdf.Rect
    span: dict  # prima bucată de text, pentru font


@dataclass
class Band:
    """Antetul sau subsolul: textele lui și liniile dintre ele și restul paginii."""

    items: list[Repeated]
    borders: dict  # „top” sau „bottom”, ca în pdf_layout.write_borders
    page: pymupdf.Rect

    @property
    def rows(self) -> list[list[Repeated]]:
        rows: list[list[Repeated]] = []
        for item in sorted(self.items, key=lambda item: item.box.y0):
            if rows and (item.box.y0 + item.box.y1) / 2 < rows[-1][0].box.y1:
                rows[-1].append(item)
            else:
                rows.append([item])
        return [sorted(row, key=lambda item: item.box.x0) for row in rows]


def _edge_lines(page, top: bool) -> list[tuple[str, pymupdf.Rect, dict]]:
    height = page.rect.height
    found = []
    for block in page.get_text("rawdict")["blocks"]:
        for line in block.get("lines", []):
            text = "".join(c["c"] for span in line["spans"] for c in span["chars"]).strip()
            box = pymupdf.Rect(line["bbox"])
            inside = box.y1 < height * MARGIN if top else box.y0 > height * (1 - MARGIN)
            if text and inside:
                found.append((text, box, line["spans"][0]))
    return found


def _templates(text: str, page: int, total: int) -> set[str]:
    """Textul și variantele lui în care numărul paginii este înlocuit."""
    result = {text}
    for match in re.finditer(r"\d+", text):
        if int(match[0]) != page:
            continue
        head, tail = text[: match.start()], text[match.end():]
        result.add(f"{head}{{page}}{tail}")
        with_total = re.sub(rf"^(\s*(?:/|din|of|sur|di)\s*){total}\b", r"\1{total}", tail)
        result.add(f"{head}{{page}}{with_total}")
    return result


def _alignment(box: pymupdf.Rect, width: float) -> WD_ALIGN_PARAGRAPH:
    left, right = box.x0, width - box.x1
    if abs(left - right) < width * 0.04:
        return WD_ALIGN_PARAGRAPH.CENTER
    return WD_ALIGN_PARAGRAPH.LEFT if left < right else WD_ALIGN_PARAGRAPH.RIGHT


def _color(parts) -> int:
    red, green, blue = (round(part * 255) for part in (parts if len(parts) == 3 else (0, 0, 0)))
    return red << 16 | green << 8 | blue


def _take_rule(page, items: list[Repeated], top: bool) -> dict:
    """Linia dintre antet sau subsol și text. O scoate din pagină."""
    edge = max(i.box.y1 for i in items) if top else min(i.box.y0 for i in items)
    for drawing in page.get_drawings():
        box = drawing["rect"]
        distance = box.y0 - edge if top else edge - box.y1
        if box.height > 3 or box.width < page.rect.width * 0.4 or not -4 < distance < 12:
            continue
        page.add_redact_annot(box + (-1, -0.5, 1, 0.5))
        page.apply_redactions(
            images=pymupdf.PDF_REDACT_IMAGE_NONE, text=pymupdf.PDF_REDACT_TEXT_NONE,
            graphics=pymupdf.PDF_REDACT_LINE_ART_REMOVE_IF_COVERED,
        )
        color = drawing.get("fill") or drawing.get("color") or (0, 0, 0)
        width = max(box.height, drawing.get("width") or 0, 0.5)
        return {"bottom" if top else "top": (max(distance, 0), width, _color(color))}
    return {}


def extract_repeated(document, top: bool) -> Band | None:
    """Găsește rândurile repetate, le scoate din pagini și le întoarce."""
    total = len(document)
    if total < 2 or len({(round(p.rect.width), round(p.rect.height)) for p in document}) > 1:
        return None
    pages = [_edge_lines(page, top) for page in document]
    counts = Counter()
    for number, lines in enumerate(pages, 1):
        counts.update(set().union(*(_templates(text, number, total) for text, *_ in lines)))
    common = {template for template, count in counts.items() if count == total}

    chosen: list[Repeated] = []
    for text, box, span in pages[0]:
        # Varianta cu cele mai multe numere înlocuite este cea mai utilă.
        options = sorted(_templates(text, 1, total) & common, key=lambda t: -t.count("{"))
        if options:
            chosen.append(Repeated(options[0], box, span))
    if not chosen:
        return None

    borders = {}
    templates = {item.template for item in chosen}
    for number, page in enumerate(document, 1):
        for text, box, _ in pages[number - 1]:
            if _templates(text, number, total) & templates:
                page.add_redact_annot(box)
        page.apply_redactions(
            images=pymupdf.PDF_REDACT_IMAGE_NONE, graphics=pymupdf.PDF_REDACT_LINE_ART_NONE
        )
        borders = _take_rule(page, chosen, top) or borders
    return Band(chosen, borders, document[0].rect)


def _add_field(paragraph, code: str) -> list:
    runs = []
    for kind in ("begin", code, "end"):
        run = paragraph.add_run()
        if kind == code:
            element = OxmlElement("w:instrText")
            element.text = code
        else:
            element = OxmlElement("w:fldChar")
            element.set(qn("w:fldCharType"), kind)
        run._r.append(element)
        runs.append(run)
    return runs


def _write_item(paragraph, item: Repeated) -> None:
    runs = []
    for piece in re.split(r"(\{page\}|\{total\})", item.template):
        if piece in ("{page}", "{total}"):
            runs += _add_field(paragraph, "PAGE" if piece == "{page}" else "NUMPAGES")
        elif piece:
            runs.append(paragraph.add_run(piece))
    name = re.split(r"[-,]", item.span["font"].split("+")[-1])[0]
    chars = [(c["c"], c["origin"][0], c["bbox"][2]) for c in item.span["chars"]]
    spacing = pdf_layout.char_spacing(chars, item.span["size"])
    for run in runs:
        if spacing:
            pdf_layout.write_char_spacing(run, spacing)
        run.font.size = Pt(round(item.span["size"] * 2) / 2)
        run.font.name = name
        run.font.bold = bool(item.span["flags"] & pymupdf.TEXT_FONT_BOLD)
        run.font.italic = bool(item.span["flags"] & pymupdf.TEXT_FONT_ITALIC)
        run.font.color.rgb = RGBColor.from_string(f"{item.span['color']:06X}")


def _write_band(part, band: Band, left_margin: float) -> None:
    part.is_linked_to_previous = False
    rows = band.rows
    for number, row in enumerate(rows):
        paragraph = part.paragraphs[0] if number == 0 else part.add_paragraph()
        form = paragraph.paragraph_format
        form.space_before = form.space_after = Pt(0)
        form.line_spacing = Pt(round(max(item.span["size"] for item in row) * 1.17, 1))
        if len(row) == 1:
            form.alignment = _alignment(row[0].box, band.page.width)
        else:
            form.alignment = WD_ALIGN_PARAGRAPH.LEFT
        if form.alignment == WD_ALIGN_PARAGRAPH.LEFT:
            form.left_indent = Pt(max(row[0].box.x0 - left_margin, 0))
        for index, item in enumerate(row):
            if index:
                paragraph.add_run().add_tab()
                centre = (item.box.x0 + item.box.x1) / 2
                if abs(centre - band.page.width / 2) < band.page.width * 0.04:
                    position, kind = centre, WD_TAB_ALIGNMENT.CENTER
                elif index == len(row) - 1:
                    position, kind = item.box.x1, WD_TAB_ALIGNMENT.RIGHT
                else:
                    position, kind = item.box.x0, WD_TAB_ALIGNMENT.LEFT
                form.tab_stops.add_tab_stop(Pt(position - left_margin), kind)
            _write_item(paragraph, item)
        sides = {"top"} if number == 0 else set()
        sides |= {"bottom"} if number == len(rows) - 1 else set()
        pdf_layout.write_borders(
            paragraph, {side: value for side, value in band.borders.items() if side in sides}
        )


# --- Conversia ---------------------------------------------------------------


def _fix_bullets(document) -> None:
    table = str.maketrans(BULLETS)

    def visit(container):
        for paragraph in container.paragraphs:
            for run in paragraph.runs:
                # Doar textul, ca să nu atingem rândurile cu imagini.
                for node in run._r.t_lst:
                    fixed = (node.text or "").translate(table)
                    if fixed != node.text:
                        node.text = fixed
                        run.font.name = "Arial"
        for inner in container.tables:
            for cell in inner._cells:
                visit(cell)

    visit(document)


def _fix_fonts(document) -> None:
    # Antetul se atinge doar dacă există: altfel python-docx creează unul gol, care ocupă loc.
    first = document.sections[0]
    bands = [band._element for band in (first.header, first.footer) if not band.is_linked_to_previous]
    for part in (document.element.body, *bands):
        for fonts in part.iter(qn("w:rFonts")):
            for key, name in fonts.attrib.items():
                fonts.set(key, FONT_NAMES.get(name, name))


def _join_section_breaks(document) -> None:
    """Sfârșitul de secțiune ocupă un rând gol. Trece în paragraful de dinaintea lui."""
    for section in document.element.body.xpath("./w:p/w:pPr/w:sectPr"):
        paragraph = section.getparent().getparent()
        before = paragraph.getprevious()
        form = Paragraph(paragraph, document).paragraph_format
        if len(paragraph) > 1 or form.space_after:
            continue
        if before is not None and before.tag == qn("w:p") and not before.xpath("./w:pPr/w:sectPr"):
            before.get_or_add_pPr().append(section)
            paragraph.getparent().remove(paragraph)
        else:
            form.space_before = form.space_after = Pt(0)
            form.line_spacing = Pt(1)


def _fix_colors(document) -> None:
    """pdf2docx scrie culoarea liniilor ca în HTML, iar motorul inclus nu o acceptă."""
    for name in ("color", "fill"):
        for element in document.element.body.xpath(f"//*[starts-with(@w:{name}, '#')]"):
            element.set(qn(f"w:{name}"), element.get(qn(f"w:{name}"))[1:])


def _run_size(run) -> tuple[int, int]:
    """Mărimea literelor, în jumătăți de punct, și câte litere sunt."""
    size = run.find(f"{qn('w:rPr')}/{qn('w:sz')}")
    text = "".join(node.text or "" for node in run.iter(qn("w:t"))).strip()
    return (int(float(size.get(qn("w:val")))), len(text)) if size is not None else (0, 0)


def _split_title(paragraph, limit: float) -> None:
    """pdf2docx poate lipi un titlu de textul de sub el. Le desparte după mărimea literelor."""
    children = [child for child in paragraph if child.tag != qn("w:pPr")]
    letters = 0
    for index, child in enumerate(children):
        size, count = _run_size(child) if child.tag == qn("w:r") else (0, 1)
        if count and size < limit:
            break
        letters += count
    else:
        return
    if not 3 <= letters <= 150:
        return
    title = OxmlElement("w:p")
    if paragraph.pPr is not None:
        title.append(deepcopy(paragraph.pPr))
    for child in children[:index]:
        title.append(child)
    paragraph.addprevious(title)
    for br in list(title.iter(qn("w:br"))):
        if not any(node.text for node in br.itersiblings(qn("w:t"))) and br.getparent() is title[-1]:
            br.getparent().remove(br)


def _mark_headings(document) -> None:
    """Rândurile scurte, cu litere mai mari decât restul, devin titluri. Aspectul nu se schimbă."""
    amounts = Counter()
    for run in document.element.body.iter(qn("w:r")):
        size, count = _run_size(run)
        if count:
            amounts[size] += count
    if not amounts:
        return
    body = amounts.most_common(1)[0][0]
    # Doar paragrafele din pagină, nu și cele din tabele.
    for paragraph in document.element.body.findall(qn("w:p")):
        _split_title(paragraph, body * 1.15)
    candidates = []
    for paragraph in document.element.body.findall(qn("w:p")):
        sizes = [size for size, count in map(_run_size, paragraph.iter(qn("w:r"))) if count]
        if sizes:
            candidates.append((Paragraph(paragraph, document), min(sizes)))
    found = [
        (paragraph, size) for paragraph, size in candidates
        if size >= body * 1.15 and len(paragraph.text) <= 150
        and any(letter.isalpha() for letter in paragraph.text)
        and paragraph._p.find(f".//{qn('w:drawing')}") is None
    ]
    levels: dict[int, int] = {}
    biggest = level = 0
    for size in sorted({size for _, size in found}, reverse=True):
        if size < biggest * 0.9 or not level:  # diferențele mici nu înseamnă alt nivel
            biggest, level = size, min(level + 1, 4)
        levels[size] = level
    for paragraph, size in found:
        style = document.styles[f"Heading {levels[size]}"]
        # Fără culorile și spațierile stilului: documentul arată ca PDF-ul.
        for properties in (style.element.rPr, style.element.pPr):
            for child in list(properties if properties is not None else []):
                if child.tag != qn("w:outlineLvl"):
                    properties.remove(child)
        paragraph.style = style


def _fix_links(document) -> None:
    """pdf2docx pune linkurile unde Word și LibreOffice nu le văd, iar textul lor dispare."""
    for link in list(document.element.body.iter(qn("w:hyperlink"))):
        outer = link.getparent()
        if outer.tag != qn("w:r"):
            continue
        outer.addprevious(link)
        for run in link.iter(qn("w:r")):
            properties = run.get_or_add_rPr()
            for name, value in (("w:color", "0563C1"), ("w:u", "single")):
                element = OxmlElement(name)
                element.set(qn("w:val"), value)
                properties.append(element)
        # Linkul ia fontul textului de lângă el.
        neighbour = outer.getnext() if outer.getnext() is not None else link.getprevious()
        fonts = neighbour.find(f"{qn('w:rPr')}/{qn('w:rFonts')}") if neighbour is not None else None
        size = neighbour.find(f"{qn('w:rPr')}/{qn('w:sz')}") if neighbour is not None else None
        for run in link.iter(qn("w:r")):
            properties = run.get_or_add_rPr()
            if fonts is not None:
                properties.find(qn("w:rStyle")).addnext(deepcopy(fonts))
            if size is not None:
                properties.find(qn("w:u")).addprevious(deepcopy(size))
        outer.getparent().remove(outer)


class _Progress(logging.Handler):
    """pdf2docx anunță progresul și paginile sărite doar prin jurnal."""

    def __init__(self, on_progress):
        super().__init__()
        self.on_progress = on_progress
        self.phase = 0
        self.failed_pages: set[int] = set()

    def emit(self, record):
        text = record.getMessage()
        if "[3/4]" in text:
            self.phase = 0
        elif "[4/4]" in text:
            self.phase = 50
        if match := re.match(r"\((\d+)/(\d+)\) Page", text):
            done, total = int(match[1]) - 1, int(match[2])
            self.on_progress(self.phase + round(done / total * 50))
        elif match := re.match(r"Ignore page (\d+)", text):
            self.failed_pages.add(int(match[1]))


def convert(source: str, dest: str, on_progress, on_warning) -> None:
    progress = _Progress(on_progress)
    root = logging.getLogger()
    root.handlers = [progress]
    root.setLevel(logging.INFO)

    converter = Converter(source)
    try:
        pdf = converter.fitz_doc
        if pdf.needs_pass:
            raise ConversionError("password_pdf")
        recognised, _ = ocr.recognise(pdf, on_progress)
        if recognised:
            on_warning({"code": "ocr", "params": {}})
        elif not any(page.get_text().strip() for page in pdf):
            on_warning({"code": "scanned", "params": {}})
        header = footer = None
        with suppress(Exception):  # fără ele, documentul rămâne corect, doar mai simplu
            header, footer = extract_repeated(pdf, top=True), extract_repeated(pdf, top=False)
        # Cu antet, textul începe exact unde începea, altfel Word îl împinge mai jos.
        converter.convert(dest, page_margin_factor_top=1.0 if header else 0.5)
    finally:
        converter.close()

    document = Document(dest)
    _fix_bullets(document)
    _fix_links(document)
    _fix_colors(document)
    _join_section_breaks(document)
    _mark_headings(document)
    # Celelalte secțiuni moștenesc antetul și subsolul primeia.
    first = document.sections[0]
    left = first.left_margin.pt
    if header:
        _write_band(first.header, header, left)
    if footer:
        _write_band(first.footer, footer, left)
    for section in document.sections:
        if header:
            section.header_distance = Pt(min(item.box.y0 for item in header.items))
        if footer:
            lowest = max(item.box.y1 for item in footer.items)
            section.footer_distance = Pt(max(footer.page.height - lowest, 0))
    _fix_fonts(document)
    # Altfel, autorul ar fi „python-docx”.
    document.core_properties.author = document.core_properties.comments = ""
    document.save(dest)
    if progress.failed_pages:
        pages = ", ".join(map(str, sorted(progress.failed_pages)))
        on_warning({"code": "pages_failed", "params": {"pages": pages}})
