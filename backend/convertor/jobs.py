"""Coada de conversii. Fișierele se convertesc pe rând, în fundal."""

import logging
import os
import queue
import threading
import uuid
from contextlib import suppress
from pathlib import Path

from . import documents, markdown, settings, video
from .errors import Cancelled, ConversionError, storage_problem
from .formats import kind_of, targets_for

log = logging.getLogger(__name__)


def free_path(folder: Path, stem: str, ext: str) -> Path:
    """Un nume liber: raport.pdf, apoi raport (1).pdf și tot așa."""
    path = folder / f"{stem}.{ext}"
    number = 1
    while path.exists():
        path = folder / f"{stem} ({number}).{ext}"
        number += 1
    return path


class JobQueue:
    def __init__(self, on_event, engines: list[str]):
        self._on_event = on_event
        self._engines = engines
        self._queue: queue.Queue = queue.Queue()
        self._cancels: dict[str, threading.Event] = {}
        self.outputs: set[str] = set()
        self._thread = threading.Thread(target=self._loop, daemon=True)
        self._thread.start()

    def add(self, job_id: str, source: str, target: str, folder: str | None) -> None:
        self._cancels[job_id] = threading.Event()
        self._queue.put((job_id, Path(source), target, Path(folder) if folder else None))

    def cancel(self, job_id: str) -> None:
        event = self._cancels.get(job_id)
        if event:
            event.set()

    def shutdown(self) -> None:
        """Oprește tot și așteaptă puțin, ca să nu rămână programe pornite în fundal."""
        for event in list(self._cancels.values()):
            event.set()
        self._queue.put(None)
        self._thread.join(10)

    def _loop(self) -> None:
        while True:
            job = self._queue.get()
            if job is None:
                return
            job_id, source, target, folder = job
            cancel = self._cancels[job_id]
            try:
                self._run(job_id, source, target, folder, cancel)
            except Cancelled:
                self._emit(job_id, status="cancelled")
            except ConversionError as error:
                self._emit(job_id, status="error", error=error.as_dict())
            except Exception as error:
                problem = storage_problem(error) if isinstance(error, OSError) else None
                if problem is None:
                    log.exception("Eroare neașteptată")
                    problem = ConversionError("unexpected", detail=str(error))
                self._emit(job_id, status="error", error=problem.as_dict())
            finally:
                self._cancels.pop(job_id, None)

    def _emit(self, job_id: str, **data) -> None:
        self._on_event({"jobId": job_id, **data})

    def _run(self, job_id, source: Path, target: str, folder: Path | None, cancel) -> None:
        if cancel.is_set():
            raise Cancelled
        if not source.is_file():
            raise ConversionError("missing_source")
        ext = source.suffix[1:].lower()
        if target not in targets_for(ext):
            raise ConversionError("unsupported", source=ext.upper(), target=target.upper())
        folder = folder or source.parent
        if not folder.is_dir():
            raise ConversionError("missing_folder")

        self._emit(job_id, status="running", progress=None)
        last = None
        warnings: list[dict] = []

        def on_progress(value: int) -> None:
            nonlocal last
            if value != last:
                last = value
                self._emit(job_id, status="running", progress=value)

        # Scriem întâi într-un fișier temporar, ca să nu rămână rezultate pe jumătate.
        partial = folder / f".convertall-{uuid.uuid4().hex}.{target}"
        try:
            # Aflăm din start dacă putem scrie în folder.
            partial.touch()
            partial.unlink()
            if kind_of(ext) == "video":
                video.convert(source, partial, target, on_progress, warnings.append, cancel,
                              clean_metadata=settings.load()["clean_metadata"])
            elif kind_of(ext) == "markdown":
                markdown.convert(source, partial, target, on_progress, warnings.append, cancel,
                                 self._engines)
            else:
                documents.convert(
                    source, partial, target, on_progress, warnings.append, cancel,
                    documents.engines_for(ext, target, self._engines),
                )
            output = free_path(folder, source.stem, target)
            os.rename(partial, output)
        finally:
            with suppress(OSError):  # de exemplu, un disc blocat la scriere
                partial.unlink(missing_ok=True)
        self.outputs.add(str(output))
        self._emit(job_id, status="done", output=str(output), outputName=output.name,
                   warnings=warnings)
