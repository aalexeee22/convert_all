"""Alege pașii unei conversii. De exemplu, o imagine ajunge în Word prin PDF."""

import math
import tempfile
import threading
from pathlib import Path

from . import documents, settings, video
from .errors import ConversionError
from .formats import ARCHIVE_TARGETS, AUDIO_TARGETS, IMAGE_TARGETS, TEXT_TARGETS, VIDEO_TARGETS, kind_of, split_name
from .processes import long_path

OFFICE_ONLY = ("doc", "xls", "ods", "ppt", "odp")
PANDOC_TARGETS = [target for target in TEXT_TARGETS if target != "doc"]


def next_format(ext: str, target: str, installed: list[str]) -> str:
    """Următorul format de pe drum. Dacă este chiar `target`, conversia se face direct."""
    kind = kind_of(ext)
    if kind == "image":
        return target if target in (*IMAGE_TARGETS, *VIDEO_TARGETS, "pdf") else "pdf"
    if kind in ("audio", "video"):
        return target
    if kind == "pdf":
        return target if target in (*IMAGE_TARGETS, "pptx") else "docx"
    if target in IMAGE_TARGETS:
        target = "pdf"  # imaginile se fac din paginile PDF-ului
    if target == "pdf" and documents.engines_for(ext, "pdf", installed):
        return "pdf"

    if kind == "sheet":
        if ext not in ("xlsx", "xlsm"):
            return "xlsx"
        return target if target in ("xlsx", "xls", "ods", "csv", "html") else "html"
    if kind == "slides":
        if target in ("pdf", "pptx", "ppt", "odp") or ext in ("pptx", "pptm") and target != "doc":
            return target
        return "docx" if ext in ("pptx", "pptm") else "pptx"
    # Documente și text.
    if ext == "docx":
        return "xlsx" if target == "csv" else target
    if ext == "doc":
        return target if documents.engines_for(ext, target, installed) else "docx"
    return target if target in (*PANDOC_TARGETS, "pptx") else "docx"


def steps(ext: str, target: str, installed: list[str]) -> list[tuple[str, str]]:
    result = []
    while True:
        following = next_format(ext, target, installed)
        result.append((ext, following))
        if following == target:
            return result
        ext = following


def convert(source: Path, dest: Path, target: str, on_progress, on_warning,
            cancel: threading.Event, installed: list[str], password: str | None = None,
            force: bool = False) -> None:
    stem, ext = split_name(source.name)
    if kind_of(ext) == "archive":
        job = {"sources": [str(source)], "name": stem, "password": password, "force": force}
        # Conținutul stă un timp lângă rezultat, pentru că acolo este ales locul cu spațiu.
        # Folderul este șters de aici, ca să dispară și când procesul este oprit.
        with tempfile.TemporaryDirectory(prefix=".convertall-", dir=long_path(dest.parent),
                                         ignore_cleanup_errors=True) as work:
            _run_archives({**job, "work": work}, dest, target, on_progress, on_warning, cancel)
        return
    if kind_of(ext) in ("audio", "video") or ext == "gif" and target in VIDEO_TARGETS:
        clean_metadata = settings.load()["clean_metadata"]
        if target in AUDIO_TARGETS:
            video.extract_audio(source, dest, target, on_progress, cancel, clean_metadata)
        elif target == "gif":
            video.to_gif(source, dest, on_progress, on_warning, cancel)
        else:
            video.convert(source, dest, target, on_progress, on_warning, cancel, clean_metadata)
        return

    route = steps(ext, target, installed)
    plan = [(start, end, documents.engines_for(start, end, installed)) for start, end in route]
    for start, end, engines in plan:
        if not engines:
            # Aflăm de la început, nu după câteva minute de lucru.
            raise ConversionError("needs_office", ext=(end if end in OFFICE_ONLY else start).upper())

    warnings: list[dict] = []
    # Doar documentele refăcute din PDF au nevoie de listele și titlurile ghicite.
    from_pdf = False
    with tempfile.TemporaryDirectory(prefix="convertall-", ignore_cleanup_errors=True) as folder:
        # Numele devine titlul paginii. Este scurtat, pentru că Windows limitează lungimea căii.
        stem = source.stem[:80].rstrip(" .") or "document"
        current = source
        for number, (start, end, engines) in enumerate(plan):
            last = number == len(plan) - 1
            result = dest if last else Path(folder) / str(number) / f"{stem}.{end}"
            result.parent.mkdir(exist_ok=True)
            from_pdf = from_pdf or start == "pdf"

            def progress(value: int, number=number) -> None:
                on_progress(round((number * 100 + value) / len(plan)))

            documents.convert(current, result, end, progress, warnings.append, cancel, engines,
                              from_pdf=from_pdf, title=source.stem)
            if from_pdf and target in ("txt", "md") and any(w["code"] == "scanned" for w in warnings):
                raise ConversionError("no_text")
            current = result
    for warning in warnings:
        on_warning(warning)


def _run_archives(job: dict, dest: Path, target: str, on_progress, on_warning,
                  cancel: threading.Event) -> None:
    # Fără limită de timp: o arhivă mare și sănătoasă poate dura mult, iar progresul se vede.
    documents.run_worker("archives", job, dest, target, on_progress, on_warning, cancel, timeout=math.inf)


def merge(sources: list[Path], dest: Path, target: str, on_progress, on_warning,
          cancel: threading.Event) -> None:
    """Mai multe fișiere într-unul singur: imagini într-un PDF sau orice într-o arhivă."""
    if target in ARCHIVE_TARGETS:
        job = {"sources": [str(path) for path in sources], "pack": True}
        _run_archives(job, dest, target, on_progress, on_warning, cancel)
        return
    documents.run_worker("images", [str(path) for path in sources], dest, "pdf",
                         on_progress, on_warning, cancel)
