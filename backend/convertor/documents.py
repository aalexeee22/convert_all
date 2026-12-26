"""Conversii de documente și căutarea programelor Office instalate."""

import multiprocessing
import os
import shutil
import sys
import tempfile
import threading
import time
import zipfile
from pathlib import Path

from . import worker
from .errors import Cancelled, ConversionError
from .processes import IS_WINDOWS, TIMEOUT_SECONDS, kill_tree, run_program


# Mult peste orice document obișnuit: textul fără poze, apoi tot conținutul.
MAX_TEXT_BYTES = 100 * 1024**2
MAX_TOTAL_BYTES = 2 * 1024**3


def _registry_value(root, path: str, name: str | None = None) -> str | None:
    import winreg

    for view in (winreg.KEY_WOW64_64KEY, winreg.KEY_WOW64_32KEY):
        try:
            with winreg.OpenKey(root, path, 0, winreg.KEY_READ | view) as key:
                return str(winreg.QueryValueEx(key, name)[0])
        except OSError:
            continue
    return None


def _has_word() -> bool:
    if not IS_WINDOWS:
        return False
    import winreg

    # WPS se poate înregistra în locul lui Word, deci verificăm ce program pornește de fapt.
    server = _registry_value(winreg.HKEY_CLASSES_ROOT, rf"CLSID\{worker.WORD_CLSID}\LocalServer32")
    return bool(server) and "winword" in server.lower()


def _has_wps() -> bool:
    if not IS_WINDOWS:
        return False
    import winreg

    return _registry_value(winreg.HKEY_CLASSES_ROOT, r"KWPS.Application\CLSID") is not None


def find_libreoffice() -> str | None:
    candidates = []
    if IS_WINDOWS:
        import winreg

        folder = _registry_value(winreg.HKEY_LOCAL_MACHINE, r"SOFTWARE\LibreOffice\UNO\InstallPath")
        if folder:
            candidates.append(Path(folder) / "soffice.exe")
        for variable in ("ProgramFiles", "ProgramFiles(x86)"):
            if os.environ.get(variable):
                candidates.append(Path(os.environ[variable]) / "LibreOffice/program/soffice.exe")
    elif sys.platform == "darwin":
        candidates.append(Path("/Applications/LibreOffice.app/Contents/MacOS/soffice"))
    if not IS_WINDOWS:
        # Pe Windows, căutarea după nume ar începe cu folderul curent.
        found = shutil.which("soffice") or shutil.which("libreoffice")
        if found:
            candidates.append(Path(found))
    return next((str(path) for path in candidates if path.is_file()), None)


def installed_engines() -> list[str]:
    """Motoarele pentru documente Word, în ordinea în care le încercăm."""
    engines = []
    if _has_word():
        engines.append("word")
    if find_libreoffice():
        engines.append("libreoffice")
    if _has_wps():
        engines.append("wps")
    engines.append("dxpdf")
    return engines


def engines_for(ext: str, target: str, installed: list[str]) -> list[str]:
    if ext == "pdf":
        return ["pdf2docx"]
    if ext == "docx" and target == "pdf":
        return installed
    return [engine for engine in installed if engine != "dxpdf"]


def _run_libreoffice(source: Path, dest: Path, target: str, cancel: threading.Event) -> None:
    executable = find_libreoffice()
    if executable is None:
        raise ConversionError("engine_missing")
    with tempfile.TemporaryDirectory(prefix="convertall-", ignore_cleanup_errors=True) as folder:
        # Profil separat, ca să meargă și când LibreOffice este deja deschis.
        profile = (Path(folder) / "profil").as_uri()
        output = Path(folder) / "rezultat"
        run_program(
            [executable, f"-env:UserInstallation={profile}", "--headless", "--norestore",
             "--convert-to", target, "--outdir", str(output), str(source)],
            cancel,
        )
        result = output / f"{source.stem}.{target}"
        if not result.is_file():
            raise ConversionError("cannot_open")
        shutil.move(result, dest)


def _run_worker(engine: str, source: Path, dest: Path, target: str,
                on_progress, on_warning, cancel: threading.Event) -> None:
    context = multiprocessing.get_context("spawn")
    receiver, sender = context.Pipe(duplex=False)
    process = context.Process(
        target=worker.run, args=(engine, sender, str(source), str(dest), target), daemon=True
    )
    process.start()
    sender.close()
    owned_pid = None
    outcome = None
    deadline = time.monotonic() + TIMEOUT_SECONDS
    try:
        while outcome is None:
            if cancel.is_set():
                raise Cancelled
            if time.monotonic() > deadline:
                raise ConversionError("timeout")
            if not receiver.poll(0.2):
                continue
            try:
                kind, value = receiver.recv()
            except EOFError:
                raise ConversionError("crashed") from None
            if kind == "progress":
                on_progress(value)
            elif kind == "warning":
                on_warning(value)
            elif kind == "owned_pid":
                owned_pid = value
            else:
                outcome = (kind, value)
    except BaseException:
        process.kill()
        if owned_pid:
            kill_tree(owned_pid)
        process.join(5)
        raise
    finally:
        receiver.close()
    process.join(10)
    if outcome[0] == "error":
        raise ConversionError(outcome[1]["code"], **outcome[1]["params"])


def _is_encrypted(source: Path) -> bool:
    """Un docx cu parolă nu mai este o arhivă zip, ci un fișier OLE."""
    if source.suffix.lower() not in (".docx", ".docm"):
        return False
    with source.open("rb") as file:
        return file.read(4) == b"\xd0\xcf\x11\xe0"


def _check_size(source: Path) -> None:
    """Un document mic se poate dezarhiva la mărimi care umplu memoria calculatorului."""
    if not zipfile.is_zipfile(source):
        return
    try:
        with zipfile.ZipFile(source) as archive:
            files = archive.infolist()
    except (zipfile.BadZipFile, NotImplementedError):
        raise ConversionError("cannot_open") from None
    text = sum(file.file_size for file in files if file.filename.endswith((".xml", ".rels")))
    total = sum(file.file_size for file in files)
    if text > MAX_TEXT_BYTES or total > MAX_TOTAL_BYTES:
        raise ConversionError("too_large")


def convert(source: Path, dest: Path, target: str, on_progress, on_warning,
            cancel: threading.Event, engines: list[str]) -> str:
    """Încearcă motoarele pe rând și întoarce numele celui care a reușit."""
    if _is_encrypted(source):
        raise ConversionError("password_document")
    _check_size(source)
    if not engines:
        raise ConversionError("needs_office", ext=source.suffix[1:].upper())
    failures = []
    for engine in engines:
        try:
            if engine == "libreoffice":
                _run_libreoffice(source, dest, target, cancel)
            else:
                _run_worker(engine, source, dest, target, on_progress, on_warning, cancel)
            if not dest.is_file() or dest.stat().st_size == 0:
                raise ConversionError("no_output")
        except ConversionError as error:
            dest.unlink(missing_ok=True)
            if error.code in ("disk_full", "permission"):
                raise  # alt motor ar avea aceeași problemă
            failures.append({"engine": engine, **error.as_dict()})
            continue
        if failures:
            on_warning({"code": "fallback", "params": {"engine": engine, "reasons": failures}})
        return engine
    if len(engines) == 1 and failures[0]["code"] != "engine_failed":
        raise ConversionError(failures[0]["code"], **failures[0]["params"])
    raise ConversionError("failed", reasons=failures)
