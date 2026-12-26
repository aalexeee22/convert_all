"""Conversiile care rulează într-un proces separat.

Așa pot fi oprite oricând, iar un document stricat nu închide aplicația.
Fiecare funcție trimite prin `conn`: ("progress", n), ("owned_pid", pid),
("warning", mesaj), apoi ("ok", None) sau ("error", mesaj), unde mesajul are
forma {"code": ..., "params": ...}.
"""

import re
import subprocess

from .errors import ConversionError, storage_problem
from .formats import kind_of
from .processes import popen_options, system_tool

# Identificatorul din registru și procesul fiecărui program Microsoft.
MICROSOFT = {
    "word": ("{000209FF-0000-0000-C000-000000000046}", "WINWORD.EXE"),
    "excel": ("{00024500-0000-0000-C000-000000000046}", "EXCEL.EXE"),
    "powerpoint": ("{91493441-5A91-11CF-8700-00AA0060263B}", "POWERPNT.EXE"),
}
WPS = {
    "word": ("KWPS.Application", "wps.exe"),
    "excel": ("KET.Application", "et.exe"),
    "powerpoint": ("KWPP.Application", "wpp.exe"),
}
# Numerele prin care fiecare program știe în ce format să salveze.
SAVE_FORMATS = {
    "word": {"docx": 16, "doc": 0, "odt": 23, "rtf": 6},
    "excel": {"xlsx": 51, "xls": 56, "ods": 60},
    "powerpoint": {"pdf": 32, "pptx": 24, "ppt": 1, "odp": 35},
}
DOCUMENTS = {"word": "Documents", "excel": "Workbooks", "powerpoint": "Presentations"}
WRONG_PASSWORD = "-"


def run(engine: str, conn, source: str | list[str] | dict, dest: str, target: str) -> None:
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


def _open(app, program: str, source: str):
    """Deschide doar pentru citire. Parola inutilă dă o eroare în loc de o fereastră ascunsă."""
    documents = getattr(app, DOCUMENTS[program])
    if program == "word":
        return documents.Open(source, ConfirmConversions=False, ReadOnly=True,
                              AddToRecentFiles=False, PasswordDocument=WRONG_PASSWORD)
    if program == "excel":
        return documents.Open(source, UpdateLinks=0, ReadOnly=True, Password=WRONG_PASSWORD,
                              IgnoreReadOnlyRecommended=True, AddToMru=False)
    return documents.Open(source, True, False, False)  # doar citire, fără fereastră


def _save(document, program: str, dest: str, target: str) -> None:
    if program == "word" and target == "pdf":
        document.ExportAsFixedFormat(dest, 17)
    elif program == "excel" and target == "pdf":
        document.ExportAsFixedFormat(0, dest)
    elif program == "word":
        document.SaveAs2(dest, FileFormat=SAVE_FORMATS[program][target])
    elif program == "excel":
        document.SaveAs(dest, FileFormat=SAVE_FORMATS[program][target])
    else:
        document.SaveAs(dest, SAVE_FORMATS[program][target])


def _com(conn, source, dest, target, program: str, progid: str, image: str, is_wps: bool = False):
    import pythoncom
    import win32com.client

    pythoncom.CoInitialize()
    before = _pids(image)
    app = win32com.client.DispatchEx(progid)
    started = _pids(image) - before
    # Dacă am primit o fereastră deja deschisă de utilizator, nu o ascundem și nu o închidem.
    owned = bool(started) and getattr(app, DOCUMENTS[program]).Count == 0
    alerts = app.DisplayAlerts
    document = None
    try:
        if owned:
            if len(started) == 1:
                conn.send(("owned_pid", started.pop()))
            if program != "powerpoint":  # PowerPoint nu acceptă să fie ascuns
                app.Visible = False
        app.DisplayAlerts = 1 if program == "powerpoint" else 0  # la PowerPoint, 1 înseamnă fără mesaje
        try:
            app.AutomationSecurity = 3  # nu rula macrocomenzi
        except Exception:
            if not is_wps:
                raise
        document = _open(app, program, source)
        _save(document, program, dest, target)
    finally:
        if document is not None:
            if program == "powerpoint":
                document.Close()
            else:
                document.Close(0)
        if owned:
            app.Quit()
        else:
            app.DisplayAlerts = alerts


def _microsoft(program: str):
    return lambda *args: _com(*args, program, *MICROSOFT[program])


def _wps(conn, source, dest, target):
    program = {"document": "word", "sheet": "excel", "slides": "powerpoint"}[
        kind_of(source.rpartition(".")[2].lower())
    ]
    _com(conn, source, dest, target, program, *WPS[program], is_wps=True)


def _images(conn, source, dest, target):
    from . import images

    images.convert(source, dest, target, lambda value: conn.send(("progress", value)),
                   lambda warning: conn.send(("warning", warning)))


def _tables(conn, source, dest, target):
    from . import tables

    tables.convert(source, dest, target)


def _archives(conn, source, dest, target):
    from . import archives

    archives.convert(source, dest, target, lambda value: conn.send(("progress", value)),
                     lambda warning: conn.send(("warning", warning)))


ENGINES = {
    "dxpdf": _dxpdf,
    "pdf2docx": _pdf2docx,
    "images": _images,
    "tables": _tables,
    "archives": _archives,
    "wps": _wps,
    **{program: _microsoft(program) for program in MICROSOFT},
}
