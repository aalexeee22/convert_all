"""Tabele: CSV, Excel și tabelele din documente. Rulează în procesul separat de conversie."""

import csv
import datetime
import html
import re
import sys
from pathlib import Path

from openpyxl import Workbook, load_workbook
from openpyxl.cell import WriteOnlyCell
from openpyxl.utils.exceptions import InvalidFileException

from .errors import ConversionError
from .pandoc import read_text

MAX_ROWS = 1_048_576  # limita Excel
MAX_CELL = 32_767
CONTROL = re.compile(r"[\x00-\x08\x0b\x0c\x0e-\x1f]")


def _windows_separators() -> tuple[str, str]:
    """Separatorul de coloane și cel zecimal din Windows, altfel Excel ar citi greșit fișierul."""
    if sys.platform != "win32":
        return ",", "."
    import winreg

    try:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, r"Control Panel\International") as key:
            columns = winreg.QueryValueEx(key, "sList")[0]
            decimal = winreg.QueryValueEx(key, "sDecimal")[0]
    except OSError:
        return ",", "."
    if len(columns) != 1 or columns == decimal:
        columns = ";" if decimal == "," else ","
    return columns, decimal if decimal in (",", ".") else "."


def parse_value(text: str, decimal: str | None = None):
    """Numerele devin numere. Codurile, telefoanele și ce este neclar rămân text."""
    text = text.strip()
    if re.fullmatch(r"-?(0|[1-9]\d{0,14})", text):
        return int(text)
    match = re.fullmatch(r"-?(?:0|[1-9]\d{0,12})([.,])(\d{1,10})", text)
    if match and (match[1] == decimal or decimal is None and len(match[2]) != 3):
        return float(text.replace(",", "."))
    return text


def format_value(cell, decimal: str) -> str:
    value = cell.value
    if value is None:
        return ""
    if isinstance(value, bool):
        return "TRUE" if value else "FALSE"
    if isinstance(value, datetime.datetime):
        if value.time() == datetime.time():
            return value.date().isoformat()
        return value.isoformat(" ", "seconds")
    if isinstance(value, (datetime.date, datetime.time)):
        return value.isoformat()
    if isinstance(value, (int, float)):
        percent = "%" in (cell.number_format or "")
        return f"{value * 100 if percent else value:.15g}".replace(".", decimal) + ("%" if percent else "")
    return str(value)


def _write(sheet, rows) -> None:
    for number, row in enumerate(rows):
        if number >= MAX_ROWS:
            raise ConversionError("too_large")
        cells = []
        for value in row:
            if isinstance(value, str):
                value = CONTROL.sub("", value)[:MAX_CELL]
            cell = WriteOnlyCell(sheet, value=value)
            if isinstance(value, str):
                cell.data_type = "s"  # altfel, textul care începe cu = ar deveni formulă
            cells.append(cell)
        sheet.append(cells)


def _delimiter(text: str) -> str:
    lines = [line for line in text[:100_000].splitlines() if line.strip()][:20]
    best, score = ",", 0
    for candidate in (";", "\t", ",", "|"):
        counts = [len(row) - 1 for row in csv.reader(lines, delimiter=candidate)]
        # Separatorul bun apare de același număr de ori pe fiecare rând.
        common = max(set(counts), key=counts.count, default=0)
        points = counts.count(common) * 100 + common if common else 0
        if points > score:
            best, score = candidate, points
    return best


def csv_to_xlsx(source: str, dest: str) -> None:
    text = read_text(Path(source))
    first, _, rest = text.partition("\n")
    if re.fullmatch(r"sep=.\r?", first):
        delimiter, text = first[4], rest
    else:
        delimiter = _delimiter(text)
    decimal = "," if delimiter == ";" else "."
    csv.field_size_limit(10_000_000)
    book = Workbook(write_only=True)
    try:
        rows = csv.reader(text.splitlines(keepends=True), delimiter=delimiter)
        _write(book.create_sheet("Date"), ([parse_value(value, decimal) for value in row] for row in rows))
    except csv.Error:
        raise ConversionError("cannot_open") from None
    book.save(dest)


def _open(source: str, **options):
    try:
        return load_workbook(source, **options)
    except (InvalidFileException, KeyError, ValueError, TypeError, AttributeError, SyntaxError):
        raise ConversionError("cannot_open") from None


def _sheets(source: str, decimal: str):
    """Foile care au ceva scris, ca texte, fără rândurile și coloanele goale de la final."""
    book = _open(source, read_only=True, data_only=True)
    for sheet in book.worksheets:
        # Unele programe scriu greșit dimensiunea foii.
        sheet.reset_dimensions()
        rows = []
        for row in sheet.iter_rows():
            values = [format_value(cell, decimal) for cell in row]
            while values and not values[-1]:
                values.pop()
            rows.append(values)
        while rows and not rows[-1]:
            rows.pop()
        if rows:
            yield sheet.title, rows


def xlsx_to_csv(source: str, dest: str) -> None:
    delimiter, decimal = _windows_separators()
    sheets = list(_sheets(source, decimal)) or [("", [])]
    if len(sheets) == 1:
        files = [Path(dest)]
    else:
        folder = Path(dest)
        folder.mkdir()
        files = [
            folder / f"{number} - {re.sub(r'[<>:"/\\|?*\x00-\x1f]', '_', title).strip(' .')}.csv"
            for number, (title, _) in enumerate(sheets, 1)
        ]
    for path, (_, rows) in zip(files, sheets):
        # Semnul de la început îi spune lui Excel că textul are diacritice.
        with path.open("w", encoding="utf-8-sig", newline="") as file:
            csv.writer(file, delimiter=delimiter).writerows(rows)


def xlsx_to_html(source: str, dest: str) -> None:
    title = html.escape(Path(source).stem)
    sheets = list(_sheets(source, "."))
    with open(dest, "w", encoding="utf-8") as file:
        file.write(
            f'<!DOCTYPE html>\n<html lang="ro">\n<head>\n<meta charset="utf-8">\n<title>{title}</title>\n'
            "<style>body{font-family:sans-serif}table{border-collapse:collapse}"
            "td,th{border:1px solid #bbb;padding:4px 8px;text-align:left}</style>\n</head>\n<body>\n"
        )
        for name, rows in sheets:
            if len(sheets) > 1:
                file.write(f"<h2>{html.escape(name)}</h2>\n")
            width = max(map(len, rows))
            file.write("<table>\n")
            for number, row in enumerate(rows):
                tag = "td" if number else "th"
                cells = "".join(f"<{tag}>{html.escape(value)}</{tag}>"
                                for value in [*row, *[""] * (width - len(row))])
                file.write(f"<tr>{cells}</tr>\n")
            file.write("</table>\n")
        file.write("</body>\n</html>\n")


def docx_to_xlsx(source: str, dest: str) -> None:
    from docx import Document

    book = Workbook(write_only=True)
    for number, table in enumerate(Document(source).tables, 1):
        rows = []
        for row in table.rows:
            values, previous = [], None
            for cell in row.cells:
                # Celulele unite apar de mai multe ori; textul lor se scrie o dată.
                values.append(None if cell._tc is previous else parse_value(cell.text))
                previous = cell._tc
            rows.append(values)
        _write(book.create_sheet(f"Tabel {number}"), rows)
    if not book.worksheets:
        raise ConversionError("no_tables")
    book.save(dest)


def convert(source: str, dest: str, target: str) -> None:
    ext = Path(source).suffix[1:].lower()
    if ext == "csv":
        csv_to_xlsx(source, dest)
    elif ext == "docx":
        docx_to_xlsx(source, dest)
    elif target == "csv":
        xlsx_to_csv(source, dest)
    elif target == "html":
        xlsx_to_html(source, dest)
    else:
        _open(source, keep_vba=False).save(dest)
