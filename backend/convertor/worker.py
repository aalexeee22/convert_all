"""Conversiile care rulează într-un proces separat.

Așa pot fi oprite oricând, iar un document stricat nu închide aplicația.
Fiecare funcție trimite prin `conn`: ("progress", n), ("owned_pid", pid),
("warning", mesaj), apoi ("ok", None) sau ("error", mesaj), unde mesajul are
forma {"code": ..., "params": ...}.
"""

import re
import subprocess

from .errors import ConversionError, storage_problem
from .processes import popen_options, system_tool

WORD_CLSID = "{000209FF-0000-0000-C000-000000000046}"
PDF_FORMAT = 17
DOCX_FORMAT = 16


def run(engine: str, conn, source: str, dest: str, target: str) -> None:
    try:
        ENGINES[engine](conn, source, dest, target)
        conn.send(("ok", None))
    except ConversionError as error:
        conn.send(("error", error.as_dict()))
    except Exception as error:
        problem = storage_problem(error) or ConversionError(
            "engine_failed", detail=str(error) or type(error).__name__
        )
        conn.send(("error", problem.as_dict()))
    finally:
        conn.close()


def _dxpdf(conn, source, dest, target):
    import dxpdf

    dxpdf.convert_file(source, dest)


def _pdf2docx(conn, source, dest, target):
    from . import pdf

    pdf.convert(source, dest, lambda value: conn.send(("progress", value)),
                lambda warning: conn.send(("warning", warning)))


def _pids(image: str) -> set[int]:
    output = subprocess.run(
        [system_tool("tasklist"), "/FI", f"IMAGENAME eq {image}", "/FO", "CSV", "/NH"],
        capture_output=True, **popen_options(),
    ).stdout.decode("ascii", "replace")
    return {int(pid) for pid in re.findall(r'^"[^"]+","(\d+)"', output, re.MULTILINE)}


def _com(conn, source, dest, target, progid: str, image: str, is_wps: bool):
    import pythoncom
    import win32com.client

    pythoncom.CoInitialize()
    before = _pids(image)
    app = win32com.client.DispatchEx(progid)
    started = _pids(image) - before
    # Dacă am primit o fereastră deja deschisă de utilizator, nu o ascundem și nu o închidem.
    owned = bool(started) and app.Documents.Count == 0
    alerts = app.DisplayAlerts
    document = None
    try:
        if owned:
            if len(started) == 1:
                conn.send(("owned_pid", started.pop()))
            app.Visible = False
        app.DisplayAlerts = 0
        try:
            app.AutomationSecurity = 3  # nu rula macrocomenzi
        except Exception:
            if not is_wps:
                raise
        # Parola inutilă dă o eroare la documentele protejate, în loc de o fereastră ascunsă.
        document = app.Documents.Open(
            source, ConfirmConversions=False, ReadOnly=True, AddToRecentFiles=False,
            PasswordDocument="-",
        )
        if target == "pdf":
            document.ExportAsFixedFormat(dest, PDF_FORMAT)
        else:
            document.SaveAs2(dest, FileFormat=DOCX_FORMAT)
    finally:
        if document is not None:
            document.Close(0)
        if owned:
            app.Quit()
        else:
            app.DisplayAlerts = alerts


def _word(conn, source, dest, target):
    _com(conn, source, dest, target, WORD_CLSID, "WINWORD.EXE", is_wps=False)


def _wps(conn, source, dest, target):
    _com(conn, source, dest, target, "KWPS.Application", "wps.exe", is_wps=True)


ENGINES = {"dxpdf": _dxpdf, "pdf2docx": _pdf2docx, "word": _word, "wps": _wps}
