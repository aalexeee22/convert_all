"""Coada de conversii. Fișierele se convertesc pe rând, în fundal."""

import logging
import queue
import re
import threading
import uuid
from contextlib import suppress
from pathlib import Path

from . import documents, router
from .errors import Cancelled, ConversionError, storage_problem
from .formats import ARCHIVE_TARGETS, kind_of, split_name, targets_for
from .processes import rename

log = logging.getLogger(__name__)


def free_path(folder: Path, stem: str, ext: str) -> Path:
    """Un nume liber: raport.pdf, apoi raport (1).pdf și tot așa. Folderele nu au extensie."""
    ending = f".{ext}" if ext else ""
    path = folder / f"{stem}{ending}"
    number = 1
    while path.exists():
        path = folder / f"{stem} ({number}){ending}"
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

    def add(self, job_id: str, source: str, target: str, folder: str | None,
            password: str | None = None, force: bool = False) -> None:
        self._put(job_id, [source], target, folder, None, password, force)

    def merge(self, job_id: str, sources: list[str], name: str, folder: str | None,
              target: str = "pdf") -> None:
        """Mai multe imagini într-un singur PDF sau mai multe fișiere într-o arhivă."""
        self._put(job_id, sources, target, folder, name)

    def _put(self, job_id, sources: list[str], target: str, folder: str | None, name: str | None,
             password: str | None = None, force: bool = False) -> None:
        self._cancels[job_id] = threading.Event()
        paths = [Path(source) for source in sources]
        self._queue.put((job_id, paths, target, Path(folder) if folder else None, name, password, force))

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
            job_id, *details = job
            cancel = self._cancels[job_id]
            try:
                self._run(job_id, *details, cancel)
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

    def _run(self, job_id, sources: list[Path], target: str, folder: Path | None,
             name: str | None, password: str | None, force: bool, cancel) -> None:
        if cancel.is_set():
            raise Cancelled
        merged = name is not None
        source = sources[0]
        for path in sources:
            if not path.is_file():
                raise ConversionError("missing_source")
            ext = split_name(path.name)[1]
            if merged:
                allowed = target in ARCHIVE_TARGETS or target == "pdf" and kind_of(ext) == "image"
            else:
                allowed = target in targets_for(ext)
            if not allowed:
                raise ConversionError("unsupported", source=ext.upper(), target=target.upper())
        if merged:
            name = re.sub(r'[<>:"/\\|?*\x00-\x1f]', "_", name).strip(" .")[:80] or target.upper()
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
            if merged:
                router.merge(sources, partial, target, on_progress, warnings.append, cancel)
            else:
                router.convert(source, partial, target, on_progress, warnings.append, cancel,
                               self._engines, password, force)
            # Mai multe pagini sau foi ajung într-un folder.
            output = free_path(folder, name or split_name(source.name)[0], "" if partial.is_dir() else target)
            rename(partial, output)
        finally:
            with suppress(OSError):  # de exemplu, un disc blocat la scriere
                documents.remove(partial)
        self.outputs.add(str(output))
        self._emit(job_id, status="done", output=str(output), outputName=output.name,
                   warnings=warnings)
