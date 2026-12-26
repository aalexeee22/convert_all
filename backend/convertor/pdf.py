"""PDF în DOCX cu pdf2docx, plus ce nu știe el: liste, antete și subsoluri."""

import logging
import re
from collections import Counter
from contextlib import suppress
from copy import deepcopy
from dataclasses import dataclass

import pymupdf
from docx import Document
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Pt
from docx.text.paragraph import Paragraph
from pdf2docx import Converter
from pdf2docx.layout import Blocks as layout_blocks
from pdf2docx.text.Lines import Lines

from . import ocr
from .errors import ConversionError

# Buline din fonturile Symbol și Wingdings, care altfel apar ca pătrățele.
BULLETS = {
    "\uf0b7": "•", "\uf0a7": "▪", "\uf0d8": "➢", "\uf0fc": "✓", "\uf076": "❖", "\uf0a8": "◻",
}
LIST_MARKER = re.compile(
    rf"\s*(?:[{''.join(BULLETS)}•◦▪●○■□➢✓❖◻‣⁃–—*o-]|\(?(?:\d{{1,3}}|[a-zA-Z]|[ivxIVX]{{1,5}})[.)])\s*"
)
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
            if len(table) > 1:
                result.append(Lines([line for cells in table for line in cells]))
            table = []
    return result


layout_blocks.Blocks.collect_stream_lines = _collect_table_lines


# --- Antet și subsol ---------------------------------------------------------


@dataclass
class Repeated:
    """Un rând care apare pe toate paginile, eventual cu numărul paginii în el."""

    template: str  # {page} și {total} țin locul numerelor
    alignment: WD_ALIGN_PARAGRAPH
    size: float
    distance: float  # de la marginea paginii


def _edge_lines(page, top: bool) -> list[tuple[str, pymupdf.Rect, float]]:
    height = page.rect.height
    found = []
    for block in page.get_text("dict")["blocks"]:
        for line in block.get("lines", []):
            text = "".join(span["text"] for span in line["spans"]).strip()
            box = pymupdf.Rect(line["bbox"])
            inside = box.y1 < height * MARGIN if top else box.y0 > height * (1 - MARGIN)
            if text and inside:
                found.append((text, box, line["spans"][0]["size"]))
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


def extract_repeated(document, top: bool) -> list[Repeated]:
    """Găsește rândurile repetate, le scoate din pagini și le întoarce."""
    total = len(document)
    if total < 2 or len({(round(p.rect.width), round(p.rect.height)) for p in document}) > 1:
        return []
    pages = [_edge_lines(page, top) for page in document]
    counts = Counter()
    for number, lines in enumerate(pages, 1):
        counts.update(set().union(*(_templates(text, number, total) for text, _, _ in lines)))
    common = {template for template, count in counts.items() if count == total}

    chosen: list[Repeated] = []
    for text, box, size in pages[0]:
        # Varianta cu cele mai multe numere înlocuite este cea mai utilă.
        options = sorted(_templates(text, 1, total) & common, key=lambda t: -t.count("{"))
        if options:
            distance = box.y0 if top else document[0].rect.height - box.y1
            chosen.append(Repeated(options[0], _alignment(box, document[0].rect.width), size, distance))
    if not chosen:
        return []

    templates = {item.template for item in chosen}
    for number, page in enumerate(document, 1):
        for text, box, _ in pages[number - 1]:
            if _templates(text, number, total) & templates:
                page.add_redact_annot(box)
        page.apply_redactions(
            images=pymupdf.PDF_REDACT_IMAGE_NONE, graphics=pymupdf.PDF_REDACT_LINE_ART_NONE
        )
    return chosen


def _add_field(paragraph, code: str, size) -> None:
    for kind in ("begin", code, "end"):
        run = paragraph.add_run()
        run.font.size = size
        if kind == code:
            element = OxmlElement("w:instrText")
            element.text = code
        else:
            element = OxmlElement("w:fldChar")
            element.set(qn("w:fldCharType"), kind)
        run._r.append(element)


def _write_repeated(part, items: list[Repeated]) -> None:
    part.is_linked_to_previous = False
    for number, item in enumerate(items):
        paragraph = part.paragraphs[0] if number == 0 else part.add_paragraph()
        paragraph.alignment = item.alignment
        paragraph.paragraph_format.space_after = Pt(0)
        size = Pt(round(item.size * 2) / 2)
        for piece in re.split(r"(\{page\}|\{total\})", item.template):
            if piece in ("{page}", "{total}"):
                _add_field(paragraph, "PAGE" if piece == "{page}" else "NUMPAGES", size)
            elif piece:
                paragraph.add_run(piece).font.size = size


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
        header = footer = []
        with suppress(Exception):  # fără ele, documentul rămâne corect, doar mai simplu
            header, footer = extract_repeated(pdf, top=True), extract_repeated(pdf, top=False)
        converter.convert(dest)
    finally:
        converter.close()

    document = Document(dest)
    _fix_bullets(document)
    _fix_links(document)
    _fix_colors(document)
    _mark_headings(document)
    # Celelalte secțiuni moștenesc antetul și subsolul primeia.
    first = document.sections[0]
    if header:
        _write_repeated(first.header, header)
    if footer:
        _write_repeated(first.footer, footer)
    for section in document.sections:
        if header:
            section.header_distance = Pt(min(item.distance for item in header))
        if footer:
            section.footer_distance = Pt(min(item.distance for item in footer))
    # Altfel, autorul ar fi „python-docx”.
    document.core_properties.author = document.core_properties.comments = ""
    document.save(dest)
    if progress.failed_pages:
        pages = ", ".join(map(str, sorted(progress.failed_pages)))
        on_warning({"code": "pages_failed", "params": {"pages": pages}})
