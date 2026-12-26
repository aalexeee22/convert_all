"""Recunoaște textul din paginile scanate, cu Tesseract, inclus în PyMuPDF."""

import re
import statistics
from pathlib import Path

import pymupdf

from . import settings

LANGUAGE_DATA = Path(__file__).resolve().parent / "tessdata"
LANGUAGES = {"ro": "ron", "en": "eng", "fr": "fra", "it": "ita", "tr": "tur"}
DPI = 300
DESCENDERS = set("gjpqyșțşţç,;()[]{}|Q")


def is_scanned(page) -> bool:
    """O pagină fără text sau cu o imagine mare și doar câteva cuvinte, de exemplu ștampila scanerului."""
    letters = len("".join(page.get_text().split()))
    if letters == 0:
        return bool(page.get_images() or page.get_drawings())
    if letters > 60:
        return False
    area = abs(page.rect)
    return any(abs(pymupdf.Rect(item["bbox"]) & page.rect) > area * 0.7 for item in page.get_image_info())


def languages() -> str:
    chosen = LANGUAGES.get(settings.load()["language"], "eng")
    return chosen if chosen == "eng" else f"{chosen}+eng"


def _lines(page, language: str) -> list[tuple[str, pymupdf.Rect]]:
    scale = min(DPI / 72, (25_000_000 / max(1, page.rect.width * page.rect.height)) ** 0.5)
    pixmap = page.get_pixmap(matrix=pymupdf.Matrix(scale, scale), alpha=False)
    pixmap.set_dpi(round(scale * 72), round(scale * 72))
    data = pixmap.pdfocr_tobytes(language=language, tessdata=str(LANGUAGE_DATA))
    result = []
    with pymupdf.open("pdf", data) as recognised:
        for block in recognised[0].get_text("dict")["blocks"]:
            for line in block.get("lines", []):
                text = "".join(span["text"] for span in line["spans"]).strip()
                if text:
                    result.append((text, pymupdf.Rect(line["bbox"])))
    return result


def _clean(text: str, language: str) -> str:
    if language.startswith("ron"):
        text = text.translate(str.maketrans("şţŞŢ", "șțȘȚ"))
    # Bulinele sunt citite des ca steluțe.
    return "•" + text[1:] if text[0] in "*®»" and text[1:2] in ("", " ") else text


def _is_text(lines: list[tuple[str, pymupdf.Rect]], font: pymupdf.Font) -> bool:
    """Într-o fotografie se „citesc” semne la întâmplare, nu cuvinte."""
    words = " ".join(text for text, _ in lines).split()
    real = [word for word in words if re.fullmatch(r"\W*(?:[^\W\d_]{3,}|\d[\d.,/:-]*\d)\W*", word)]
    if not real or sum(map(len, real)) < sum(map(len, words)) * 0.6:
        return False
    # Literele adevărate au cam aceleași proporții pe toată pagina, petele dintr-o poză nu.
    shapes = [box.height * font.text_length(text, 1) / max(0.1, box.width)
              for text, box in lines for _ in text]
    usual = statistics.median(shapes)
    alike = sum(usual * 0.65 < shape < usual * 1.5 for shape in shapes)
    return alike >= len(shapes) * 0.85


def _join_bullets(lines: list) -> list:
    """Bulina și textul ei sunt citite separat, chiar dacă stau pe același rând."""
    result = []
    for text, box in lines:
        if result and result[-1][0] == "•" and abs(result[-1][1].y0 - box.y0) < box.height:
            text = f"• {text}"
            box = pymupdf.Rect(result.pop()[1].x0, box.y0, box.x1, box.y1)
        result.append((text, box))
    return result


def recognise(document, on_progress) -> tuple[int, int]:
    """Înlocuiește paginile scanate cu textul lor. Întoarce câte au text și câte nu."""
    scanned = [page.number for page in document if is_scanned(page)]
    language = languages()
    font = pymupdf.Font("helv")
    done = 0
    for index, number in enumerate(scanned):
        on_progress(round(index / len(scanned) * 100))
        page = document[number]
        lines = _lines(page, language)
        if not _is_text(lines, font):
            continue
        lines = _join_bullets([(_clean(text, language), box) for text, box in lines])
        # Lățimea rândului spune mai bine decât înălțimea lui cât de mari sunt literele.
        sizes = [box.width / max(0.1, font.text_length(text, 1)) for text, box in lines]
        usual = statistics.median(
            size for size, (text, _) in zip(sizes, lines) for _ in range(len(text))
        )
        width, height = page.rect.width, page.rect.height
        document.delete_page(number)
        page = document.new_page(number, width=width, height=height)
        writer = pymupdf.TextWriter(page.rect)
        for (text, box), size in zip(lines, sizes):
            if len(text) <= 3 or abs(size - usual) < usual * 0.2:
                size = usual
            below = size * 0.2 if DESCENDERS.intersection(text) else 0
            writer.append((box.x0, box.y1 - below), text, font=font, fontsize=size)
        writer.write_text(page)
        done += 1
    return done, len(scanned) - done
