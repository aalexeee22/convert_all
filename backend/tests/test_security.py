"""Fișiere făcute special ca să păcălească aplicația."""

import http.server
import json
import subprocess
import threading
import zipfile

import pymupdf
import pytest

from convertor import api, documents, video
from convertor.errors import ConversionError
from convertor.formats import VIDEO_TARGETS, targets_for

from .conftest import windows_names
from .test_documents import needs_libreoffice, pdf_text, run


@pytest.fixture
def spy_server():
    """Un server local care ține minte cine l-a contactat."""
    hits = []

    class Handler(http.server.BaseHTTPRequestHandler):
        def do_GET(self):
            hits.append(self.path)
            self.send_response(404)
            self.end_headers()

        do_HEAD = do_OPTIONS = do_PROPFIND = do_GET

        def log_message(self, *args):
            pass

    server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), Handler)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    yield f"http://127.0.0.1:{server.server_port}", hits
    server.shutdown()


def rewrite_docx(source, dest, changes: dict):
    with zipfile.ZipFile(source) as old, zipfile.ZipFile(dest, "w", zipfile.ZIP_DEFLATED) as new:
        for name in old.namelist():
            data = old.read(name)
            if name in changes:
                data = changes[name](data)
            new.writestr(name, data)
    return dest


@pytest.fixture
def docx_with_remote_image(tmp_path, docx_file, spy_server):
    from docx import Document
    from PIL import Image

    Image.new("RGB", (20, 20), "red").save(tmp_path / "a.png")
    document = Document(docx_file)
    document.add_picture(str(tmp_path / "a.png"))
    local = tmp_path / "local.docx"
    document.save(local)
    url, hits = spy_server

    def externalize(data):
        text = data.decode()
        start = text.index('Target="media/')
        end = text.index('"', start + 8) + 1
        return (text[:start] + f'Target="{url}/urma.png" TargetMode="External"' + text[end:]).encode()

    remote = rewrite_docx(local, tmp_path / "remote.docx",
                          {"word/_rels/document.xml.rels": externalize,
                           "word/document.xml": lambda d: d.replace(b"r:embed=", b"r:link=")})
    return remote, hits


@pytest.mark.parametrize("engine", ["dxpdf", pytest.param("libreoffice", marks=needs_libreoffice)])
def test_document_does_not_contact_the_network(docx_with_remote_image, engine):
    source, hits = docx_with_remote_image
    run(source, "pdf", [engine])
    assert hits == []


PLAYLISTS = {
    "hls": "#EXTM3U\n#EXT-X-TARGETDURATION:5\n#EXTINF:5,\n{target}\n#EXT-X-ENDLIST\n",
    "concat": "ffconcat version 1.0\nfile '{target}'\n",
}


@pytest.mark.parametrize("kind", PLAYLISTS)
@pytest.mark.parametrize("ext", ["mp4", "ts", "avi"])
def test_fake_video_does_not_contact_the_network(tmp_path, spy_server, kind, ext):
    url, hits = spy_server
    source = tmp_path / f"film.{ext}"
    source.write_text(PLAYLISTS[kind].format(target=f"{url}/urma.ts"))
    target = "mkv"
    with pytest.raises(ConversionError):
        video.convert(source, tmp_path / "x.mkv", target, lambda n: None, lambda w: None, threading.Event())
    assert hits == []


@pytest.mark.parametrize("kind", PLAYLISTS)
@pytest.mark.parametrize("ext", ["mp4", "ts", "avi"])
def test_fake_video_does_not_include_other_files(tmp_path, make_video, kind, ext):
    folder = tmp_path / "privat"
    folder.mkdir()
    make_video("privat/secret.ts")
    source = tmp_path / f"film.{ext}"
    source.write_text(PLAYLISTS[kind].format(target="privat/secret.ts"))
    with pytest.raises(ConversionError):
        video.convert(source, tmp_path / "x.mkv", "mkv", lambda n: None, lambda w: None, threading.Event())


def test_xml_entities_do_not_read_files(tmp_path, docx_file):
    secret = tmp_path / "secret.txt"
    secret.write_text("PAROLA-MEA")

    def inject(data):
        text = data.decode()
        head, rest = text.split("?>", 1)
        doctype = f'<!DOCTYPE x [<!ENTITY e SYSTEM "{secret.as_uri()}">]>'
        return (head + "?>" + doctype + rest.replace("Text cu", "&e; Text cu")).encode()

    source = rewrite_docx(docx_file, tmp_path / "xxe.docx", {"word/document.xml": inject})
    for engine in documents.engines_for("docx", "pdf", ["libreoffice", "dxpdf"]):
        try:
            dest, _ = run(source, "pdf", [engine])
        except ConversionError:
            continue
        assert "PAROLA-MEA" not in pdf_text(dest)


@needs_libreoffice
def test_macros_do_not_run(tmp_path):
    marker = tmp_path / "macro_a_rulat.txt"
    office = "urn:oasis:names:tc:opendocument:xmlns:"
    content = f"""<?xml version="1.0"?><office:document-content office:version="1.3"
      xmlns:office="{office}office:1.0" xmlns:text="{office}text:1.0" xmlns:script="{office}script:1.0"
      xmlns:dom="http://www.w3.org/2001/xml-events" xmlns:xlink="http://www.w3.org/1999/xlink">
      <office:scripts><office:event-listeners><script:event-listener script:language="ooo:script"
        script:event-name="dom:load" xlink:type="simple"
        xlink:href="vnd.sun.star.script:Standard.Module1.Main?language=Basic&amp;location=document"/>
      </office:event-listeners></office:scripts>
      <office:body><office:text><text:p>Salut</text:p></office:text></office:body>
      </office:document-content>"""
    ooo = 'xmlns:script="http://openoffice.org/2000/script" xmlns:library="http://openoffice.org/2000/library" xmlns:xlink="http://www.w3.org/1999/xlink"'
    files = {
        "content.xml": content,
        "Basic/script-lc.xml": f'<library:libraries {ooo}><library:library library:name="Standard" library:link="false"/></library:libraries>',
        "Basic/Standard/script-lb.xml": f'<library:library {ooo} library:name="Standard" library:readonly="false" library:passwordprotected="false"><library:element library:name="Module1"/></library:library>',
        "Basic/Standard/Module1.xml": f'<script:module {ooo} script:name="Module1" script:language="StarBasic">Sub Main\nOpen "{marker}" For Output As #1\nPrint #1, "x"\nClose #1\nEnd Sub</script:module>',
    }
    mime = "application/vnd.oasis.opendocument.text"
    entries = "".join(f'<manifest:file-entry manifest:full-path="{n}" manifest:media-type="text/xml"/>' for n in files)
    source = tmp_path / "macro.odt"
    with zipfile.ZipFile(source, "w") as archive:
        archive.writestr("mimetype", mime)
        for name, data in files.items():
            archive.writestr(name, data)
        archive.writestr("META-INF/manifest.xml", f'<manifest:manifest xmlns:manifest="{office}manifest:1.0"><manifest:file-entry manifest:full-path="/" manifest:media-type="{mime}"/>{entries}</manifest:manifest>')
    dest, _ = run(source, "pdf", ["libreoffice"])
    assert "Salut" in pdf_text(dest)
    assert not marker.exists()


@pytest.mark.parametrize("target", ["exe", "../../x", "pdf/../x", "", "PDF", "mp4;rm"])
def test_interface_cannot_ask_for_other_formats(target):
    for ext in ("pdf", "docx", "mp4"):
        assert target not in targets_for(ext)


NASTY_NAMES = windows_names([
    "<img src=x onerror=alert(1)>.docx", "');alert(1);('.docx", "${alert(1)}.docx",
    "\u2028\u2029.docx", "a\nb.docx", "\\'.docx",
])


@pytest.mark.parametrize("name", NASTY_NAMES)
def test_file_name_is_only_text_in_javascript(tmp_path, name):
    path = tmp_path / name
    path.write_bytes(b"x")
    sent = []
    window = type("Window", (), {"run_js": lambda self, code: sent.append(code)})()
    bridge = api.Api()
    bridge._attach(window)
    bridge._on_drop({"dataTransfer": {"files": [{"pywebviewFullPath": str(path)}]}})
    code = sent[0]
    data = code[code.index("{detail: ") + 9:code.rindex("}))")]
    assert json.loads(data)["files"][0]["name"] == name
    assert code.isascii() and "\n" not in code


def test_only_own_results_can_be_opened(tmp_path, monkeypatch):
    launched = []
    monkeypatch.setattr(subprocess, "Popen", lambda *a, **k: launched.append(a))
    other = tmp_path / "program.exe"
    other.write_bytes(b"x")
    bridge = api.Api()
    assert bridge.open_result(str(other)) is False
    assert bridge.reveal_result("/etc/passwd") is False
    assert launched == []


def test_private_methods_are_not_exposed():
    public = {name for name in dir(api.Api) if not name.startswith("_")}
    assert public == {"get_info", "set_language", "set_clean_metadata", "pick_files", "pick_folder", "convert",
                      "merge_images",
                      "cancel", "open_result", "reveal_result"}


@pytest.mark.parametrize("name, data", [
    ("a.pdf", b"MZ" + b"\0" * 500), ("a.docx", b"MZ" + b"\0" * 500), ("a.pdf", b""),
    ("a.docx", b""), ("a.docx", b"PK\x05\x06" + b"\0" * 18),
])
def test_disguised_files_are_refused(tmp_path, name, data):
    source = tmp_path / name
    source.write_bytes(data)
    target = targets_for(name[2:])[0]
    with pytest.raises(ConversionError):
        run(source, target, ["pdf2docx"] if name == "a.pdf" else ["dxpdf"])


def test_pdf_with_javascript_and_links(tmp_path, spy_server):
    url, hits = spy_server
    source = tmp_path / "activ.pdf"
    pdf = pymupdf.open()
    page = pdf.new_page()
    page.insert_text((72, 72), "Salut")
    page.insert_link({"kind": pymupdf.LINK_URI, "from": pymupdf.Rect(70, 60, 200, 80), "uri": url})
    xref = pdf.get_new_xref()
    pdf.update_object(xref, f"<</S/JavaScript/JS(app.launchURL\\('{url}'\\))>>")
    pdf.xref_set_key(pdf.pdf_catalog(), "OpenAction", f"{xref} 0 R")
    pdf.save(source)
    run(source, "docx", ["pdf2docx"])
    assert hits == []


def test_all_targets_are_known_to_ffmpeg():
    assert set(video.ENCODE_VIDEO) == set(video.ENCODE_AUDIO) == set(VIDEO_TARGETS)
