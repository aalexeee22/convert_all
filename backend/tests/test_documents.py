import os
import stat
import sys
import threading
import types
import zipfile
from pathlib import Path

import pymupdf
import pytest
from docx import Document

from convertor import documents, processes, worker
from convertor.errors import ConversionError, storage_problem

needs_libreoffice = pytest.mark.skipif(
    documents.find_libreoffice() is None, reason="LibreOffice nu este instalat"
)


def run(source, target, engines, warnings=None):
    dest = source.with_name(f"rezultat.{target}")
    warnings = warnings if warnings is not None else []
    name = documents.convert(source, dest, target, lambda n: None, warnings.append,
                             threading.Event(), engines)
    return dest, name


def pdf_text(path):
    with pymupdf.open(path) as pdf:
        return " ".join(page.get_text() for page in pdf)


@pytest.mark.parametrize("engine", [
    "dxpdf", pytest.param("libreoffice", marks=needs_libreoffice),
])
def test_docx_to_pdf(docx_file, engine):
    dest, _ = run(docx_file, "pdf", [engine])
    text = pdf_text(dest)
    assert "ăâîșț ĂÂÎȘȚ" in text and "25 lei" in text


def test_pdf_to_docx_keeps_text_and_table(docx_file):
    pdf, _ = run(docx_file, "pdf", ["dxpdf"])
    dest, _ = run(pdf, "docx", ["pdf2docx"])
    document = Document(dest)
    assert "ăâîșț ĂÂÎȘȚ" in " ".join(p.text for p in document.paragraphs)
    assert [c.text.strip() for c in document.tables[0].rows[0].cells] == ["Mere", "25 lei"]


@needs_libreoffice
@pytest.mark.parametrize("ext", ["doc", "rtf", "odt"])
def test_old_formats(docx_file, ext):
    old = docx_file.with_suffix(f".{ext}")
    documents._run_libreoffice(docx_file, old, ext, threading.Event())
    pdf, _ = run(old, "pdf", ["libreoffice"])
    assert "ăâîșț" in pdf_text(pdf)
    docx, _ = run(old, "docx", ["libreoffice"])
    assert "ăâîșț" in " ".join(p.text for p in Document(docx).paragraphs)


def test_falls_back_to_next_engine(docx_file):
    warnings = []
    _, name = run(docx_file, "pdf", ["word", "dxpdf"], warnings)  # pe Linux, Word dă eroare
    assert name == "dxpdf"
    assert warnings[0]["code"] == "fallback"
    assert warnings[0]["params"]["reasons"][0]["engine"] == "word"


def test_folder_result_is_accepted_on_windows(monkeypatch, tmp_path):
    source = tmp_path / "a.xlsx"
    source.write_bytes(b"x")

    def worker(engine, source, dest, *args):
        dest.mkdir()
        (dest / "1.csv").write_text("a")

    real = Path.stat

    def windows_stat(path, **options):
        result = real(path, **options)
        if stat.S_ISDIR(result.st_mode):
            result = os.stat_result((*result[:6], 0, *result[7:]))  # NTFS spune 0 la foldere
        return result

    monkeypatch.setattr(documents, "run_worker", worker)
    monkeypatch.setattr(Path, "stat", windows_stat)
    dest, _ = run(source, "csv", ["tables"])
    assert (dest / "1.csv").is_file()


def test_empty_results_are_refused(tmp_path):
    assert documents.is_empty(tmp_path / "lipsa")
    (tmp_path / "gol.csv").touch()
    assert documents.is_empty(tmp_path / "gol.csv")
    (tmp_path / "folder").mkdir()
    assert documents.is_empty(tmp_path / "folder")


def test_old_formats_need_an_office(tmp_path):
    source = tmp_path / "a.doc"
    source.write_bytes(b"x")
    assert documents.engines_for("doc", "pdf", ["dxpdf"]) == []
    with pytest.raises(ConversionError, match="needs_office"):
        run(source, "pdf", [])


def test_passwords_are_explained(tmp_path):
    source = tmp_path / "secret.docx"
    source.write_bytes(b"\xd0\xcf\x11\xe0rest")
    with pytest.raises(ConversionError, match="password_document"):
        run(source, "pdf", ["dxpdf"])

    locked = tmp_path / "secret.pdf"
    pdf = pymupdf.open()
    pdf.new_page()
    pdf.save(locked, encryption=pymupdf.PDF_ENCRYPT_AES_256, user_pw="x", owner_pw="y")
    with pytest.raises(ConversionError, match="password_pdf"):
        run(locked, "docx", ["pdf2docx"])


def test_scanned_pdf_warns(tmp_path):
    source = tmp_path / "scan.pdf"
    pdf = pymupdf.open()
    pdf.new_page()
    pdf.save(source)
    warnings = []
    run(source, "docx", ["pdf2docx"], warnings)
    assert warnings == [{"code": "scanned", "params": {}}]


class FakeApp:
    def __init__(self, open_documents):
        self.calls = []
        self.DisplayAlerts = -1
        self.Documents = types.SimpleNamespace(Count=open_documents, Open=self._open)

    def _open(self, path, **options):
        assert options["ReadOnly"] is True
        return types.SimpleNamespace(
            ExportAsFixedFormat=lambda dest, _: Path(dest).write_bytes(b"%PDF"),
            Close=lambda save: self.calls.append("close"),
        )

    def Quit(self):
        self.calls.append("quit")


@pytest.mark.parametrize("started, open_documents, expected, alerts", [
    ({7}, 0, ["close", "quit"], 0),   # Word pornit de noi: îl închidem
    (set(), 2, ["close"], -1),        # Word deschis de utilizator: rămâne cum era
])
def test_word_of_the_user_is_never_closed(monkeypatch, tmp_path, started, open_documents,
                                          expected, alerts):
    app = FakeApp(open_documents)
    client = types.SimpleNamespace(DispatchEx=lambda progid: app)
    monkeypatch.setitem(sys.modules, "pythoncom", types.SimpleNamespace(CoInitialize=lambda: None))
    monkeypatch.setitem(sys.modules, "win32com", types.SimpleNamespace(client=client))
    monkeypatch.setitem(sys.modules, "win32com.client", client)
    pids = iter([{1}, {1} | started])
    monkeypatch.setattr(worker, "_pids", lambda image: next(pids))
    conn = types.SimpleNamespace(send=lambda item: None)
    worker.ENGINES["word"](conn, "a.docx", str(tmp_path / "a.pdf"), "pdf")
    assert app.calls == expected
    assert app.DisplayAlerts == alerts


def test_huge_document_is_refused(docx_file, tmp_path):
    source = tmp_path / "bomba.docx"
    with zipfile.ZipFile(docx_file) as old, zipfile.ZipFile(source, "w", zipfile.ZIP_DEFLATED) as new:
        for name in old.namelist():
            new.writestr(name, old.read(name))
        with new.open("word/umplutura.xml", "w") as file:
            for _ in range(101):
                file.write(b" " * 1024**2)
    assert source.stat().st_size < 1024**2
    with pytest.raises(ConversionError, match="too_large"):
        run(source, "pdf", ["dxpdf"])


@pytest.mark.parametrize("error, code", [
    (OSError(28, "No space left on device"), "disk_full"),
    ("Failed to write a.pdf: (os error 112)", "disk_full"),
    (OSError(30, "Read-only file system"), "permission"),
    (PermissionError(13, "Permission denied"), "permission"),
    ("altceva", None),
])
def test_storage_problems_are_recognised(error, code):
    problem = storage_problem(error)
    assert (problem.code if problem else None) == code


def test_windows_never_searches_by_name(monkeypatch):
    monkeypatch.setitem(sys.modules, "winreg", types.SimpleNamespace(HKEY_LOCAL_MACHINE=0))
    monkeypatch.setattr(documents, "IS_WINDOWS", True)
    monkeypatch.setattr(documents, "_registry_value", lambda *args: None)
    monkeypatch.setattr(documents.shutil, "which", lambda name: pytest.fail("a căutat după nume"))
    documents.find_libreoffice()
    assert processes.system_tool("taskkill").endswith(r"System32\taskkill.exe")
