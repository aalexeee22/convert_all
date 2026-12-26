"""Paragrafele unui PDF: unde încep, cum sunt aliniate și cât de strâns sunt scrise.

Un PDF ține doar litere cu poziții. pdf2docx (versiune fixată în requirements.txt) lipește
paragrafele apropiate și pierde liniile orizontale, așa că pașii aceștia sunt înlocuiți aici.
Textul vertical și rândurile cu imagini rămân în grija lui pdf2docx.
"""

import math
import re
from statistics import median

from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_TAB_ALIGNMENT
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Pt
from pdf2docx.common import docx
from pdf2docx.common.Collection import Collection
from pdf2docx.common.constants import MIN_LINE_SPACING
from pdf2docx.common.docx import reset_paragraph_format, set_columns
from pdf2docx.common.share import RectType
from pdf2docx.layout.Blocks import Blocks
from pdf2docx.layout.Section import Section
from pdf2docx.page.RawPage import RawPage
from pdf2docx.table.Cell import Cell
from pdf2docx.text.TextBlock import TextBlock
from pdf2docx.text.TextSpan import TextSpan

BULLET_START = re.compile(r"\s*[•◦▪●○■□➢✓❖◻‣⁃\uf0b7\uf0a7\uf0d8\uf0fc\uf076\uf0a8]")
# Pot fi și în mijlocul unei fraze, deci contează și cum se termină rândul de dinainte.
MARKER_START = re.compile(r"\s*(?:[–—*-]|\(?(?:\d{1,3}|[a-zA-Z]|[ivxIVX]{1,5})[.)])(?:\s|$)")
FULL_STOP = tuple(".;:!?…")
SENTENCE_END = (*FULL_STOP, ",")
CJK = re.compile(r"[\u2e80-\u9fff\uac00-\ud7af\uf900-\ufaff\uff00-\uffef]")

# Ce urmează după w:spacing în proprietățile unei bucăți de text.
AFTER_SPACING = (
    "w:w", "w:kern", "w:position", "w:sz", "w:szCs", "w:highlight", "w:u", "w:effect", "w:bdr",
    "w:shd", "w:fitText", "w:vertAlign", "w:rtl", "w:cs", "w:em", "w:lang", "w:eastAsianLayout",
    "w:specVanish", "w:oMath",
)

EDGE = 3.0  # puncte: atât de aproape de margine înseamnă lipit de ea
INDENT = 6.0  # puncte: de aici în sus este un alineat, nu o abatere
MAX_BORDER_SPACE = 30.0  # puncte: Word acceptă cel mult 31


# --- Rânduri -----------------------------------------------------------------


class Row:
    """Un rând din pagină, format din una sau mai multe bucăți de text."""

    def __init__(self, pieces):
        self.pieces = sorted(pieces, key=lambda line: line.bbox.x0)
        self.x0 = self.pieces[0].bbox.x0
        self.x1 = max(line.bbox.x1 for line in self.pieces)
        self.y0 = min(line.bbox.y0 for line in self.pieces)
        self.y1 = max(line.bbox.y1 for line in self.pieces)
        self.text = "".join(line.text for line in self.pieces)
        spans = [span for line in self.pieces for span in line.spans]
        self.size = max(spans, key=lambda span: len(span.text.strip())).size
        # Spațiul de la capătul rândului nu se vede.
        blank = _trailing_blank(self.pieces[-1])
        self.x1 -= blank
        self.gaps = [
            after.bbox.x0 - before.bbox.x1 + _trailing_blank(before)
            for before, after in zip(self.pieces, self.pieces[1:])
        ]

    @property
    def width(self):
        return self.x1 - self.x0

    @property
    def has_tab(self) -> bool:
        """Un gol mare între bucăți, dar nu golurile egale ale unui rând întins."""
        wide = [gap for gap in self.gaps if gap >= max(15, 1.5 * self.size)]
        if len(wide) >= 2 and max(self.gaps) - min(self.gaps) < 1:
            return len(self.text.split()) > len(self.pieces)
        return bool(wide)

    def first_word(self) -> float:
        width = 0.0
        for span in self.pieces[0].spans:
            for char in span.chars:
                if char.c.isspace():
                    if width:
                        return width
                    continue
                width += char.bbox.width
        return width


def _trailing_blank(line) -> float:
    span = line.spans[-1]
    if not isinstance(span, TextSpan) or not span.text.strip():
        return 0.0
    end = next(char for char in reversed(span.chars) if char.c.strip())
    return max(span.bbox.x1 - end.bbox.x1, 0.0)


def _is_plain(block) -> bool:
    """Text orizontal, fără imagini: singurul fel de bloc de care se ocupă modulul."""
    return (
        block.is_text_block and block.is_horizontal_text
        and all(line.spans and all(isinstance(span, TextSpan) and span.chars for span in line.spans)
                for line in block.lines)
    )


def _rows(block) -> list[Row]:
    return [Row(row) for row in block.lines.group_by_physical_rows()]


# --- Împărțirea în paragrafe -------------------------------------------------


def _shared_edge(rows: list[Row], right: float) -> float:
    """Marginea din dreapta a textului. Un citat poate fi mai îngust decât pagina."""
    edges = [row.x1 for row in rows if not row.has_tab]
    if any(edge > right - EDGE for edge in edges):
        return right
    for edge in sorted(edges, reverse=True):
        if sum(abs(other - edge) < 1 for other in edges) >= 3:
            return edge
    return right


def _is_wrapped(row: Row, after: Row, left: float, right: float) -> bool:
    """Rândul s-a oprit din lipsă de loc: primul cuvânt de dedesubt nu mai încăpea."""
    needed = after.first_word() + 0.2 * row.size
    centred = abs((row.x0 - left) - (right - row.x1)) < 2 * EDGE and row.x0 > left + INDENT
    free = right - left - row.width if centred else right - row.x1
    if free < needed:
        return True
    # Marginea poate fi greșită, dar o frază neterminată continuă pe rândul următor.
    return (
        after.text.lstrip()[:1].islower()
        and not row.text.rstrip().endswith(SENTENCE_END)
        and row.width > 0.6 * (right - left)
    )


def _starts_paragraph(current: list[Row], row: Row, after: Row | None, left, right) -> bool:
    last = current[-1]
    if last.has_tab or not _is_wrapped(last, row, left, right):
        return True
    if not 0.88 < row.size / last.size < 1.14:
        return True
    if BULLET_START.match(row.text):
        return True
    if MARKER_START.match(row.text) and last.text.rstrip().endswith(SENTENCE_END):
        return True
    if row.x0 > last.x0 + INDENT:
        # Alineat nou, dacă rândul este plin și cel de sub el revine la margine.
        if last.x0 > left + INDENT and row.x1 > right - EDGE and last.x1 > right - EDGE:
            return True  # aliniat la dreapta
        return (
            after is not None and after.x0 < row.x0 - INDENT
            and not BULLET_START.match(last.text) and not MARKER_START.match(last.text)
            and _is_wrapped(row, after, left, right)
        )
    if row.x0 < last.x0 - INDENT:
        aligned_right = row.x0 > left + INDENT and row.x1 > right - EDGE and last.x1 > right - EDGE
        centred = abs((row.x0 + row.x1) - (last.x0 + last.x1)) < 2 * EDGE
        return aligned_right or (len(current) > 1 and not centred)
    # Două alineate la rând: primul are un singur rând, plin până la margine.
    return (
        len(current) == 1 and row.x0 > left + INDENT and abs(row.x0 - last.x0) < 1
        and last.text.rstrip().endswith(FULL_STOP)
        and after is not None and after.x0 < row.x0 - INDENT
    )


def _split(rows: list[Row], left: float, right: float, rules: list[float]) -> list[list[Row]]:
    right = _shared_edge(rows, right)
    result = [[rows[0]]]
    for index, row in enumerate(rows[1:], 1):
        after = rows[index + 1] if index + 1 < len(rows) else None
        middle = (rows[index - 1].y0 + rows[index - 1].y1) / 2
        ruled = any(middle < y < (row.y0 + row.y1) / 2 for y in rules)
        if ruled or _starts_paragraph(result[-1], row, after, left, right):
            result.append([row])
        else:
            result[-1].append(row)
    return result


def _add_missing_spaces(rows: list[Row]) -> None:
    """pdf2docx aruncă spațiile scrise separat, iar la capăt de rând spațiul lipsește des."""
    spans = [(number, span) for number, row in enumerate(rows)
             for line in row.pieces for span in line.spans]
    for (number, before), (other, after) in zip(spans, spans[1:]):
        end, start = before.text[-1:], after.text[:1]
        if not end.strip() or not start.strip():
            continue
        if number == other:
            missing = after.bbox.x0 - before.bbox.x1 > 0.15 * before.size
        else:
            missing = end not in "-\u00ad" and not (CJK.match(end) and CJK.match(start))
        if missing:
            before.chars[-1].c += " "
    last = spans[-1][1]
    while len(last.chars) > 1 and last.chars[-1].c.isspace():
        last.chars.pop()


# --- Linii orizontale --------------------------------------------------------


def _rules(shapes, blocks) -> list:
    """Liniile care despart textul. Cele cât textul de deasupra sunt sublinieri."""
    result = []
    for shape in shapes:
        box = shape.bbox
        if shape.is_determined or box.height > 3 or box.width < 60:
            continue
        covered = [
            line.bbox for block in blocks if block.is_text_block for line in block.lines
            if line.bbox.y0 < box.y0 < line.bbox.y1 + 3
        ]
        inside = sum(max(min(line.x1, box.x1) - max(line.x0, box.x0), 0) for line in covered)
        if inside < 0.85 * box.width:
            result.append(shape)
    return result


def _attach_rules(blocks, rules) -> None:
    """O linie devine marginea de jos a paragrafului de deasupra sau cea de sus a celui de sub ea."""
    plain = [block for block in blocks if getattr(block, "rows", None)]
    for shape in rules:
        y = shape.bbox.y0
        overlapping = [b for b in plain if b.bbox.x0 < shape.bbox.x1 and b.bbox.x1 > shape.bbox.x0]
        above = [b for b in overlapping if (b.rows[-1].y0 + b.rows[-1].y1) / 2 < y]
        below = [b for b in overlapping if (b.rows[0].y0 + b.rows[0].y1) / 2 > y]
        block = max(above, key=lambda b: b.bbox.y1, default=None)
        side = "bottom"
        distance = y - block.bbox.y1 if block else math.inf
        if distance > MAX_BORDER_SPACE:
            block, side = min(below, key=lambda b: b.bbox.y0, default=None), "top"
            distance = block.bbox.y0 - shape.bbox.y1 if block else math.inf
        if distance <= MAX_BORDER_SPACE and side not in block.borders:
            block.borders[side] = (max(distance, 0), max(shape.bbox.height, 0.5), shape.color)
            shape.type = RectType.BORDER


# --- Aliniere ----------------------------------------------------------------


def _set_alignment(block, box) -> None:
    rows, left, right = block.rows, box.x0, box.x1
    first, last = rows[0], rows[-1]
    body = rows[1:] or rows
    start = min(row.x0 for row in body)
    end = max(row.x1 for row in rows)
    block.left_space = max(start - left, 0.0)
    block.first_line_space = first.x0 - start
    # Până unde ajunge textul, cu o rezervă: altfel un rând plin poate să nu mai încapă.
    slack = right - block.text_right - 1.5
    block.right_space = slack if len(rows) > 1 or block.borders else 0.0
    block.alignment = WD_ALIGN_PARAGRAPH.LEFT
    tabbed = any(row.has_tab for row in rows)
    margins = first.x0 - left, right - first.x1

    if len(rows) == 1:
        if tabbed or margins[0] < INDENT:
            return
        if abs(margins[0] - margins[1]) < 2 * EDGE:
            block.alignment = WD_ALIGN_PARAGRAPH.CENTER
        elif margins[1] < EDGE + 1 and margins[0] > 0.25 * box.width:
            block.alignment = WD_ALIGN_PARAGRAPH.RIGHT
        else:
            return
        block.left_space = 0.0
        return

    centres = [row.x0 + row.x1 for row in rows]
    starts = [row.x0 for row in rows]
    if not tabbed and max(centres) - min(centres) < 2 * EDGE and max(starts) - min(starts) > EDGE:
        block.alignment = WD_ALIGN_PARAGRAPH.CENTER
        block.first_line_space = 0.0
        # Marginile egale țin rândurile la fel de late ca în PDF.
        side = max(min(min(starts) - left, right - end) - EDGE, 0.0)
        offset = (min(starts) + end) / 2 - (left + right) / 2
        block.left_space = side + max(offset * 2, 0.0) if abs(offset) > EDGE else side
        block.right_space = side + max(-offset * 2, 0.0) if abs(offset) > EDGE else side
        return

    full = [row.x1 for row in rows[:-1]]
    if max(full) - min(full) < 2 and (
        len(rows) > 2 or _is_stretched(first)
        or block.justified_page and full[0] > block.text_right - 1.5
    ):
        block.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    if right - end > INDENT and (len(rows) > 2 or last.x1 > end - EDGE):
        block.right_space = right - end - EDGE


def _is_stretched(row: Row) -> bool:
    """Spațiile dintre cuvinte sunt mai late decât în font: rândul este întins până la margine."""
    extra = [
        after.origin[0] - blank.bbox.x1
        for line in row.pieces for span in line.spans
        for blank, after in zip(span.chars, span.chars[1:])
        if blank.c == " " and after.c.strip() and blank.origin and after.origin
    ]
    letters = max((span.char_spacing for line in row.pieces for span in line.spans), default=0)
    return bool(extra) and median(extra) > letters + 0.2


def _set_tabs(block, box) -> None:
    block.tabs = {}
    edge = max(row.x1 for row in block.rows)
    for number, row in enumerate(block.rows):
        for line in row.pieces:
            line.tab_stop = line.line_break = 0
        final = number == len(block.rows) - 1
        for index, (line, gap) in enumerate(zip(row.pieces[1:], row.gaps), 1):
            at_edge = index == len(row.pieces) - 1 and row.x1 > max(edge, box.x1 - EDGE) - EDGE
            wide = row.has_tab and gap >= max(15, 1.5 * row.size)
            marker = index == 1 and number == 0 and _is_marker(row.pieces[0].text)
            if marker and gap > 2:
                position, kind = line.bbox.x0, WD_TAB_ALIGNMENT.LEFT
            elif at_edge and final and gap >= 5 and (wide or block.alignment != WD_ALIGN_PARAGRAPH.JUSTIFY
                                                     or len(block.rows) > 1):
                position, kind = row.x1, WD_TAB_ALIGNMENT.RIGHT
            elif wide:
                position, kind = line.bbox.x0, WD_TAB_ALIGNMENT.LEFT
            else:
                continue
            line.tab_stop = 1
            block.tabs[round(position - box.x0, 1)] = kind


def _is_marker(text: str) -> bool:
    text = text.strip()
    return len(text) <= 6 and bool(BULLET_START.match(text) or MARKER_START.match(text) or text == "o")


def char_spacing(chars, size: float) -> float:
    """Cât sunt literele înghesuite sau rărite, în puncte. `chars`: (literă, început, sfârșit)."""
    gaps = [
        after[1] - before[2] for before, after in zip(chars, chars[1:])
        if before[0].strip() and after[0].strip()
    ]
    # Word lucrează cu douăzecimi de punct. Rotunjit în jos, rândul încape sigur.
    spacing = math.floor(median(gaps) * 20 + 0.2) / 20 if len(gaps) >= 3 else 0.0
    return spacing if 0.05 <= abs(spacing) <= 0.4 * size else 0.0


def write_char_spacing(run, spacing: float) -> None:
    """pdf2docx scrie valoarea cu zecimale și în alt loc decât cere formatul DOCX."""
    element = OxmlElement("w:spacing")
    element.set(qn("w:val"), str(round(spacing * 20)))
    run._r.get_or_add_rPr().insert_element_before(element, *AFTER_SPACING)


def write_char_scaling(run, scale: float) -> None:
    element = OxmlElement("w:w")
    element.set(qn("w:val"), str(round(scale * 100)))
    run._r.get_or_add_rPr().insert_element_before(element, *AFTER_SPACING[1:])


def _set_char_spacing(block) -> None:
    """Fără spațierea din PDF, textul ar ocupa mai multe rânduri decât în original."""
    for row in block.rows:
        for line in row.pieces:
            for span in line.spans:
                chars = [(char.c, char.origin[0], char.bbox.x1) for char in span.chars if char.origin]
                span.char_spacing = char_spacing(chars, span.size)


# --- Legătura cu pdf2docx ----------------------------------------------------


def _parse_block(self, max_line_spacing_ratio, *ratios):
    self.sort_in_reading_order_plus()
    blocks = self._join_lines_vertically(max_line_spacing_ratio)
    box = self.parent.working_bbox
    shapes = _rules(self.parent.shapes, blocks)
    rules = [shape.bbox.y0 for shape in shapes]
    rows = {id(block): _rows(block) for block in blocks if _is_plain(block)}
    left, right = box.x0, box.x1 - 5
    if not isinstance(self.parent, Cell):
        left = min((row.x0 for group in rows.values() for row in group), default=left)
        right = max((row.x1 for group in rows.values() for row in group), default=right)

    result = []
    justified = False
    for block in blocks:
        if id(block) not in rows:
            result.extend(self._split_text_block_vertically([block], *ratios))
            continue
        for group in _split(rows[id(block)], left, right, rules):
            _add_missing_spaces(group)
            paragraph = TextBlock()
            paragraph.add([line for row in group for line in row.pieces])
            paragraph.rows, paragraph.borders, paragraph.text_right = group, {}, right
            edges = [row.x1 for row in group[:-1]]
            justified |= len(edges) > 1 and min(edges) > right - 1.5
            result.append(paragraph)
    for block in result:
        block.justified_page = justified
    _attach_rules(result, shapes)
    self.reset(result)


_parse_horizontal = TextBlock.parse_horizontal_spacing
_parse_vertical = Blocks._parse_block_vertical_spacing
_make_docx = TextBlock.make_docx


def _parse_horizontal_spacing(self, bbox, *args):
    if not getattr(self, "rows", None):
        return _parse_horizontal(self, bbox, *args)
    _set_char_spacing(self)
    _set_alignment(self, bbox)
    _set_tabs(self, bbox)


def _parse_vertical_spacing(self):
    _parse_vertical(self)
    # Marginile paragrafelor ocupă și ele loc, scăzut din spațiul dintre paragrafe.
    before = 0.0
    for block in self:
        borders = getattr(block, "borders", {})
        top, bottom = (sum(borders[side][:2]) if side in borders else 0.0 for side in ("top", "bottom"))
        if block.is_text_block and before + top:
            block.before_space = max(block.before_space - before - top, 0.0)
        before = bottom


def _write_paragraph(self, p):
    if not getattr(self, "rows", None):
        return _make_docx(self, p)
    pf = reset_paragraph_format(p)
    pf.space_before = Pt(max(round(self.before_space, 1), 0.0))
    pf.space_after = Pt(max(round(self.after_space, 1), 0.0))
    exact = self.line_space_type == 0
    pf.line_spacing = Pt(round(self.line_space, 1)) if exact else round(self.line_space, 2)
    pf.alignment = self.alignment
    pf.left_indent = Pt(self.left_space)
    pf.right_indent = Pt(self.right_space)
    pf.first_line_indent = Pt(self.first_line_space)
    for position, kind in sorted(self.tabs.items()):
        pf.tab_stops.add_tab_stop(Pt(position), kind)
    write_borders(p, self.borders)
    for line in self.lines:
        line.make_docx(p)
    return p


def write_borders(paragraph, borders: dict) -> None:
    """`borders`: pentru „top” și „bottom”, distanța până la text, grosimea și culoarea."""
    if not borders:
        return
    element = OxmlElement("w:pBdr")
    for side in ("top", "bottom"):
        if side not in borders:
            continue
        distance, width, color = borders[side]
        border = OxmlElement(f"w:{side}")
        for name, value in (
            ("val", "single"), ("sz", max(round(width * 8), 2)), ("space", round(distance)),
            ("color", f"{color:06X}"),
        ):
            border.set(qn(f"w:{name}"), str(value))
        element.append(border)
    paragraph._p.get_or_add_pPr().insert_element_before(
        element, "w:shd", "w:tabs", "w:suppressAutoHyphens", "w:kinsoku", "w:wordWrap",
        "w:overflowPunct", "w:topLinePunct", "w:autoSpaceDE", "w:autoSpaceDN", "w:bidi",
        "w:adjustRightInd", "w:snapToGrid", "w:spacing", "w:ind", "w:contextualSpacing",
        "w:mirrorIndents", "w:suppressOverlap", "w:jc", "w:textDirection", "w:textAlignment",
        "w:textboxTightWrap", "w:outlineLvl", "w:divId", "w:cnfStyle", "w:rPr", "w:sectPr",
        "w:pPrChange",
    )


def _write_section(self, doc) -> None:
    """Coloanele, despărțite cu un sfârșit de coloană, pe care îl înțelege și LibreOffice."""
    widths = [column.bbox[2] - column.bbox[0] for column in self]
    set_columns(doc.sections[-1], widths, self.space)
    for number, column in enumerate(self):
        count = len(doc.element.body)
        column.make_docx(doc)
        added = list(doc.element.body)[count - 1:-1]  # ultimul element este secțiunea
        if number and added:
            if added[0].tag != qn("w:p"):
                paragraph = doc.add_paragraph()
                reset_paragraph_format(paragraph, Pt(MIN_LINE_SPACING))
                added[0].addprevious(paragraph._p)
                added.insert(0, paragraph._p)
            run, br = OxmlElement("w:r"), OxmlElement("w:br")
            br.set(qn("w:type"), "column")
            run.append(br)
            properties = added[0].find(qn("w:pPr"))
            if properties is None:
                added[0].insert(0, run)
            else:
                properties.addnext(run)


_parse_section = RawPage.parse_section


def _join_column_sections(self, **settings):
    """Un rând scurt în mijlocul coloanelor nu le întrerupe."""
    sections = _parse_section(self, **settings) or []
    result = []
    index = 0
    while index < len(sections):
        section = sections[index]
        index += 1
        while section.num_cols == 2:
            following = sections[index:index + 2]
            size = 1 if following and following[0].num_cols == 2 else 2
            group = following[:size]
            if len(group) < size or group[-1].num_cols != 2 or any(s.before_space > 20 for s in group):
                break
            left, right = (_elements([column]) for column in section)
            others = _elements([column for other in group for column in other])
            if not left or not right:
                break
            edges = max(e.bbox.x1 for e in left), min(e.bbox.x0 for e in right)
            middle = sum(edges) / 2
            if edges[0] > edges[1] or any(e.bbox.x0 < middle < e.bbox.x1 for e in others):
                break
            box = self.working_bbox
            joined = self._create_section(2, Collection(left + right + others), (box[0], box[2]), 0)
            joined.before_space = section.before_space
            section = joined
            index += size
        result.append(section)
    return result


def _elements(columns) -> list:
    return [element for column in columns for element in (*column.blocks, *column.shapes)]


def install() -> None:
    RawPage.parse_section = _join_column_sections
    Section.make_docx = _write_section
    Blocks.parse_block = _parse_block
    Blocks._parse_block_vertical_spacing = _parse_vertical_spacing
    TextBlock.parse_horizontal_spacing = _parse_horizontal_spacing
    TextBlock.make_docx = _write_paragraph
    docx.set_char_spacing = write_char_spacing
    docx.set_char_scaling = write_char_scaling
