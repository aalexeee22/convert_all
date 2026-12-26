import threading

import pytest
from docx import Document
from PIL import Image

from convertor import router
from convertor.router import PANDOC_TARGETS

from .test_documents import needs_libreoffice, pdf_text
from .test_security import spy_server  # noqa: F401

TEXT = """# Ședință

Text **îngroșat** cu diacritice: ăâîșț ĂÂÎȘȚ.

| Produs | Preț |
|---|---|
| Mere | 25 lei |

![poza](poza.png)
"""


def run(source, target, engines=("dxpdf",)):
    dest = source.with_name(f"rezultat.{target}")
    router.convert(source, dest, target, lambda n: None, lambda w: None, threading.Event(),
                   list(engines))
    return dest


@pytest.fixture
def md_file(tmp_path):
    Image.new("RGB", (40, 20), "red").save(tmp_path / "poza.png")
    path = tmp_path / "notițe.md"
    path.write_text(TEXT, "utf-8")
    return path


@pytest.mark.parametrize("target", ["pdf", "pptx", *(t for t in PANDOC_TARGETS if t != "md")])
def test_every_target(md_file, target):
    dest = run(md_file, target)
    assert dest.stat().st_size > 0
    if target == "pdf":
        text = pdf_text(dest)
        assert "ăâîșț ĂÂÎȘȚ" in text and "25 lei" in text
    elif target == "docx":
        document = Document(dest)
        assert document.paragraphs[0].style.name == "Heading 1"
        assert document.tables[0].cell(1, 1).text == "25 lei"
        assert len(document.inline_shapes) == 1
        assert round(document.sections[0].page_width.mm) == 210
    elif target in ("txt", "html"):
        text = dest.read_text("utf-8")
        assert "ăâîșț ĂÂÎȘȚ" in text and "**" not in text
        assert target == "txt" or "data:image/png" in text


@needs_libreoffice
@pytest.mark.parametrize("target", ["rtf", "odt"])
def test_rtf_and_odt_open_in_office(md_file, target):
    from convertor import documents

    dest = run(md_file, target)
    pdf = dest.with_suffix(".pdf")
    documents.convert(dest, pdf, "pdf", lambda n: None, lambda w: None, threading.Event(),
                      ["libreoffice"])
    assert "ăâîșț" in pdf_text(pdf)


@pytest.mark.parametrize("encoding", ["utf-8", "utf-8-sig", "utf-16", "cp1250"])
def test_windows_encodings(tmp_path, encoding):
    source = tmp_path / "a.md"
    source.write_text("Pâine şi ţară", encoding)
    assert run(source, "txt").read_text("utf-8").strip() == "Pâine şi ţară"


@pytest.mark.parametrize("target", ["pdf", "pptx", *(t for t in PANDOC_TARGETS if t != "md")])
def test_does_not_contact_the_network(tmp_path, spy_server, target):  # noqa: F811
    url, hits = spy_server
    source = tmp_path / "a.md"
    source.write_text(f"""---
title: Test
css: {url}/a.css
header-includes: '<link rel="stylesheet" href="{url}/b.css">'
---
![poza]({url}/a.png)

<img src="{url}/b.png">

![ref][x]

[x]: {url}/c.png
""", "utf-8")
    run(source, target)
    assert hits == []


def test_html_has_no_active_code(tmp_path):
    source = tmp_path / "a.md"
    source.write_text("""---
title: '<script>alert(0)</script>'
header-includes: '<script>alert(1)</script>'
---
<script>alert(2)</script>

text <img src=x onerror=alert(3)> [link](javascript:alert(4)) [link](JaVaScRiPt:alert(5))

[link](<java&#115;cript:alert(6)>) [link](<java&#9;script:alert(9)>) [link](data:text/html,<script>alert(7)</script>)

```{=html}
<script>alert(8)</script>
```
""", "utf-8")
    html = run(source, "html").read_text("utf-8").lower()
    assert "<script" not in html and "onerror=" not in html
    assert "script:" not in html and "data:text" not in html


def test_other_files_are_not_included(tmp_path):
    secret = tmp_path / "secret.txt"
    secret.write_text("PAROLA-MEA")
    source = tmp_path / "a.md"
    source.write_text(f"![x](secret.txt) ![y]({secret}) ![z]({secret.as_uri()}) ![w](secret.txt#.png) "
                      "![v](secret.txt?.png) ![u](secret.txt%23.png) ![t](secret.txt%3F.png)")
    html = run(source, "html").read_text("utf-8")
    assert "PAROLA" not in html and "UEFST0xB" not in html


def test_missing_picture_is_not_an_error(tmp_path):
    source = tmp_path / "a.md"
    source.write_text("Salut ![lipsa](nu_exista.png)")
    for target in ["pdf", "pptx", *(t for t in PANDOC_TARGETS if t != "md")]:
        assert run(source, target).stat().st_size > 0


def test_empty_file(tmp_path):
    source = tmp_path / "gol.md"
    source.write_bytes(b"")
    for target in ("docx", "pdf", "html"):
        assert run(source, target).stat().st_size > 0
