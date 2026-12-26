"""Legăturile dintre categorii: imagini, tabele, prezentări, audio, GIF și text recunoscut."""

import csv
import datetime
import io
import subprocess
import threading

import numpy
import pymupdf
import pytest
from docx import Document
from openpyxl import Workbook, load_workbook
from PIL import Image, ImageCms, ImageDraw
from pptx import Presentation

from convertor import documents, images, ocr, router, settings, tables, video
from convertor.errors import ConversionError
from convertor.formats import KINDS, VIDEO_TARGETS, kind_of, targets_for
from convertor.jobs import JobQueue

from .test_documents import needs_libreoffice, pdf_text
from .test_jobs import finish
from .test_security import spy_server  # noqa: F401

EVERYTHING = ["word", "excel", "powerpoint", "libreoffice", "wps", "dxpdf"]


def run(source, target, installed=("dxpdf",)):
    dest = source.with_name(f"rezultat-{source.suffix[1:]}.{target}")
    warnings = []
    router.convert(source, dest, target, lambda n: None, warnings.append, threading.Event(),
                   list(installed))
    return dest, [warning["code"] for warning in warnings]


def failure(source, target, installed=("dxpdf",)):
    with pytest.raises(ConversionError) as error:
        run(source, target, installed)
    return error.value.code


# --- Drumurile ---------------------------------------------------------------


def test_every_offered_conversion_has_a_way():
    for ext, kind in KINDS.items():
        for target in targets_for(ext):
            if kind in ("audio", "video", "archive") or ext == "gif" and target in VIDEO_TARGETS:
                continue
            route = router.steps(ext, target, EVERYTHING)
            assert len(route) <= 4
            assert all(documents.engines_for(*step, EVERYTHING) for step in route), (ext, target)


def test_only_office_formats_are_missing_without_office():
    def possible(ext, target):
        return all(documents.engines_for(*step, ["dxpdf"]) for step in router.steps(ext, target, ["dxpdf"]))

    for ext, kind in KINDS.items():
        if kind in ("audio", "video", "archive") or ext in router.OFFICE_ONLY and ext != "odt" or kind == "slides":
            continue
        for target in targets_for(ext):
            if ext == "gif" and target in VIDEO_TARGETS:
                continue
            assert possible(ext, target) == (target not in router.OFFICE_ONLY), (ext, target)


def test_no_format_is_offered_twice_or_to_itself():
    for ext in KINDS:
        targets = targets_for(ext)
        assert len(targets) == len(set(targets)) and ext not in targets
    assert "jpg" not in targets_for("jpeg") and "tiff" not in targets_for("tif")


# --- Imagini -----------------------------------------------------------------


@pytest.fixture
def photo(tmp_path):
    """O poză de telefon: ținută vertical, cu locația în ea."""
    image = Image.new("RGB", (120, 60), "blue")
    ImageDraw.Draw(image).rectangle((0, 0, 59, 59), fill="red")
    exif = Image.Exif()
    exif[0x0112] = 6
    exif[0x010F] = "MarcaTelefon"
    exif.get_ifd(0x8825)[1] = "N"
    path = tmp_path / "poză.jpg"
    image.save(path, exif=exif.tobytes(), quality=95)
    return path


@pytest.mark.parametrize("target", [t for t in targets_for("jpg") if kind_of(t) == "image"])
def test_image_to_every_image(photo, target):
    dest, _ = run(photo, target)
    result = Image.open(dest)
    assert result.size == (60, 120)
    top, bottom = (result.convert("RGB").getpixel((30, y)) for y in (20, 100))
    assert top[0] > 200 > top[2] and bottom[2] > 200 > bottom[0]
    back, _ = run(dest, "jpg")
    assert Image.open(back).size == (60, 120)


@pytest.mark.parametrize("target", ["png", "webp", "heic", "avif"])
def test_hidden_data_in_photos(photo, target, monkeypatch, tmp_path):
    # Conversia rulează în alt proces, care citește preferințele din fișier.
    monkeypatch.setenv("APPDATA", str(tmp_path / "setari"))
    monkeypatch.setenv("XDG_CONFIG_HOME", str(tmp_path / "setari"))
    assert b"MarcaTelefon" not in run(photo, target)[0].read_bytes()
    settings.save({"clean_metadata": False})
    kept = Image.open(run(photo, target)[0])
    assert kept.getexif()[0x010F] == "MarcaTelefon" and kept.size == (60, 120)


@pytest.mark.parametrize("mode", ["1", "L", "LA", "P", "RGBA", "CMYK", "I;16", "F"])
@pytest.mark.parametrize("target", ["jpg", "png", "webp", "bmp", "gif", "pdf"])
def test_every_color_mode(tmp_path, mode, target):
    source = tmp_path / "a.tiff"
    image = Image.new("L", (40, 20), 128)
    image = Image.new("I;16", (40, 20), 32896) if mode == "I;16" else image.convert(mode)
    image.save(source)
    dest, _ = run(source, target)
    if target == "pdf":
        assert len(pymupdf.open(dest)) == 1
    elif mode != "1":
        color = Image.open(dest)
        color = color.convert("RGB").getpixel((5, 5)) if color.mode != "I;16" else (128,)
        assert all(abs(channel - 128) < 12 for channel in color)


def test_transparent_becomes_white(tmp_path):
    source = tmp_path / "a.png"
    Image.new("RGBA", (20, 20), (0, 0, 0, 0)).save(source)
    assert Image.open(run(source, "jpg")[0]).getpixel((5, 5)) == (255, 255, 255)


def test_color_profile_is_kept_or_applied(tmp_path):
    source = tmp_path / "a.png"
    profile = ImageCms.ImageCmsProfile(ImageCms.createProfile("sRGB")).tobytes()
    Image.new("RGB", (20, 20), "red").save(source, icc_profile=profile)
    assert Image.open(run(source, "jpg")[0]).info["icc_profile"]
    assert "icc_profile" not in Image.open(run(source, "bmp")[0]).info


@pytest.fixture
def animation(tmp_path):
    frames = [Image.new("RGB", (101, 61), color) for color in ("red", "green", "blue")]
    path = tmp_path / "a.gif"
    frames[0].save(path, save_all=True, append_images=frames[1:], duration=300)
    return path


def test_animation(animation):
    webp, warnings = run(animation, "webp")
    assert Image.open(webp).n_frames == 3 and warnings == []
    assert run(animation, "png")[1] == ["first_frame"]
    assert video.probe(run(animation, "mp4")[0]).video == "h264"


def test_pages(tmp_path):
    source = tmp_path / "scan.tiff"
    pages = [Image.new("RGB", (50, 70), color) for color in ("red", "green", "blue")]
    pages[0].save(source, save_all=True, append_images=pages[1:])
    folder, _ = run(source, "png")
    assert sorted(p.name for p in folder.iterdir()) == ["scan - 1.png", "scan - 2.png", "scan - 3.png"]
    pdf, _ = run(source, "pdf")
    assert len(pymupdf.open(pdf)) == 3
    folder, _ = run(pdf, "jpg")
    assert len(list(folder.iterdir())) == 3
    assert Image.open(run(pdf, "tiff")[0]).n_frames == 3
    assert len(Presentation(run(pdf, "pptx")[0]).slides) == 3


@pytest.mark.parametrize("ext", ["jpg", "png", "gif", "heic", "webp", "tiff"])
@pytest.mark.parametrize("data", [b"", b"MZ" + b"\0" * 300, b"\x89PNG\r\n\x1a\n\0\0", b"%!PS\n(x) run"])
def test_broken_images(tmp_path, ext, data):
    source = tmp_path / f"a.{ext}"
    source.write_bytes(data)
    assert failure(source, "bmp") == "cannot_open"


def test_truncated_photo(photo):
    photo.write_bytes(photo.read_bytes()[:-300])
    assert failure(photo, "png") == "cannot_open"


def test_image_bomb(tmp_path):
    source = tmp_path / "a.png"
    Image.new("1", (20_000, 20_000)).save(source)
    assert source.stat().st_size < 100_000
    assert failure(source, "jpg") == "too_large"


def test_webp_size_limit(tmp_path):
    source = tmp_path / "a.png"
    Image.new("L", (17_000, 10)).save(source)
    assert failure(source, "webp") == "image_too_big"


def test_merge_and_folder_results(photo, tmp_path, animation):
    events = finish_queue(lambda jobs: (
        jobs.merge("1", [str(photo), str(animation)], "../Imagini: 2026", None),
        jobs.merge("2", [str(photo), str(tmp_path / "lipsa.jpg")], "x", None),
    ), 2)
    assert events[0]["outputName"] == "_Imagini_ 2026.pdf" and len(pymupdf.open(events[0]["output"])) == 2
    assert events[1]["error"]["code"] == "missing_source"
    events = finish_queue(lambda jobs: (jobs.add("1", events[0]["output"], "jpg", None),
                                        jobs.add("2", events[0]["output"], "jpg", None)), 2)
    assert [event["outputName"] for event in events] == ["_Imagini_ 2026", "_Imagini_ 2026 (1)"]
    assert not list(tmp_path.glob(".convertall-*"))


def finish_queue(start, count):
    import queue

    events = queue.Queue()
    jobs = JobQueue(events.put, ["dxpdf"])
    start(jobs)
    results = [finish(events) for _ in range(count)]
    jobs.shutdown()
    return results


def test_merge_accepts_only_images(docx_file):
    event = finish_queue(lambda jobs: jobs.merge("1", [str(docx_file)], "x", None), 1)[0]
    assert event["error"]["code"] == "unsupported"


# --- Text din imagini --------------------------------------------------------


@pytest.fixture
def scan(tmp_path):
    document = pymupdf.open()
    page = document.new_page()
    font = pymupdf.Font("helv")
    writer = pymupdf.TextWriter(page.rect)
    writer.append((60, 90), "Contract de vânzare", font=font, fontsize=26)
    writer.append((60, 140), "Părțile au stabilit prețul și termenul de livrare.", font=font, fontsize=12)
    writer.append((60, 160), "Plata se face în două rate egale.", font=font, fontsize=12)
    writer.write_text(page)
    path = tmp_path / "scan.png"
    page.get_pixmap(dpi=200).save(path)
    return path


@pytest.mark.parametrize("target", ["docx", "txt", "md"])
def test_text_from_image(scan, target):
    dest, warnings = run(scan, target)
    text = "\n".join(p.text for p in Document(dest).paragraphs) if target == "docx" else dest.read_text("utf-8")
    assert "Părțile au stabilit prețul" in text and "două rate egale" in text
    assert warnings == ["ocr"]
    if target == "md":
        assert text.startswith("# Contract de vânzare\n")


def test_mixed_pdf_keeps_page_order(scan, tmp_path):
    document = pymupdf.open()
    document.new_page().insert_text((60, 90), "Prima pagina are text normal")
    page = document.new_page()
    page.insert_image(page.rect, filename=str(scan))
    page.insert_text((400, 830), "scanner app")
    document.new_page().insert_text((60, 90), "Ultima pagina are text normal")
    source = tmp_path / "mixt.pdf"
    document.save(source)
    dest, warnings = run(source, "txt")
    text = dest.read_text("utf-8")
    assert text.index("Prima") < text.index("Plata se face") < text.index("Ultima")
    assert warnings == ["ocr"]


def test_photo_without_text(photo):
    assert failure(photo, "txt") == "no_text"
    assert run(photo, "docx")[1] == ["scanned"]


def test_noise_is_rarely_read_as_text():
    # Generatorul propriu dă aceleași poze pe orice sistem, spre deosebire de Image.effect_noise.
    random = numpy.random.default_rng(1)
    font, mistakes = pymupdf.Font("helv"), 0
    for _ in range(20):
        noise = random.normal(128, 90, (45, 60)).clip(0, 255).astype("uint8")
        data = io.BytesIO()
        Image.fromarray(noise).resize((800, 600)).save(data, "PNG")
        page = pymupdf.open().new_page(width=842, height=631)
        page.insert_image(page.rect, stream=data.getvalue())
        mistakes += ocr._is_text(ocr._lines(page, "ron+eng"), font)
    assert mistakes <= 6


def test_language_files_exist(monkeypatch):
    for language in ("ro", "en", "fr", "it", "tr"):
        monkeypatch.setattr(ocr.settings, "load", lambda language=language: {"language": language})
        assert all((ocr.LANGUAGE_DATA / f"{name}.traineddata").is_file() for name in ocr.languages().split("+"))


# --- Tabele ------------------------------------------------------------------


def test_csv_to_excel(tmp_path):
    source = tmp_path / "a.csv"
    source.write_bytes("Nume;Preţ;Telefon;CNP;F\nŞtefan;12,5;0712345678;1234567890123456;=1+1\n".encode("cp1250"))
    rows = list(load_workbook(run(source, "xlsx")[0]).active.iter_rows())
    assert [cell.value for cell in rows[0]][:2] == ["Nume", "Preţ"]
    assert [cell.value for cell in rows[1]] == ["Ştefan", 12.5, "0712345678", "1234567890123456", "=1+1"]
    assert rows[1][4].data_type != "f" or load_workbook(
        run(source, "xlsx")[0], data_only=True).active["E2"].value == "=1+1"


@pytest.mark.parametrize("text, decimal, expected", [
    ("12", None, 12), ("-3", None, -3), ("007", None, "007"), ("1.5", None, 1.5), ("1,5", None, 1.5),
    ("1,234", None, "1,234"), ("1,234", ",", 1.234), ("1.5", ",", "1.5"), ("1e5", None, "1e5"),
    ("+40712", None, "+40712"), ("25 lei", None, "25 lei"), ("", None, ""),
])
def test_values(text, decimal, expected):
    result = tables.parse_value(text, decimal)
    assert result == expected and type(result) is type(expected)


@pytest.mark.parametrize("delimiter", [",", ";", "\t", "|"])
def test_delimiters(delimiter):
    lines = [["a", "text, cu virgula", "c"], ["d", "e; f", "g"]]
    text = "\n".join(delimiter.join(f'"{v}"' for v in line) for line in lines)
    assert tables._delimiter(text) == delimiter


@pytest.fixture
def book(tmp_path):
    book = Workbook()
    sheet = book.active
    sheet.title = "Vânzări"
    sheet.append(["Produs", "Preț", "Data", "Reducere"])
    sheet.append(["Mere <b>", 0.1 + 0.2, datetime.date(2026, 1, 5), 0.25])
    sheet["D2"].number_format = "0%"
    book.create_sheet("Goală")
    book.create_sheet("A doua").append(["x", "0712"])
    path = tmp_path / "raport.xlsx"
    book.save(path)
    return path


def test_excel_to_csv(book):
    folder, _ = run(book, "csv")
    assert sorted(p.name for p in folder.iterdir()) == ["1 - Vânzări.csv", "2 - A doua.csv"]
    rows = list(csv.reader((folder / "1 - Vânzări.csv").open(encoding="utf-8-sig", newline="")))
    assert rows[1] == ["Mere <b>", "0.3", "2026-01-05", "25%"]


def test_excel_to_documents(book):
    page = run(book, "html")[0].read_text("utf-8")
    assert "Mere &lt;b&gt;" in page and "<h2>A doua</h2>" in page and "Goală" not in page
    assert len(Document(run(book, "docx")[0]).tables) == 2
    assert "2026-01-05" in pdf_text(run(book, "pdf")[0])


def test_tables_from_word(docx_file):
    sheet = load_workbook(run(docx_file, "xlsx")[0]).active
    assert [cell.value for cell in sheet[1]] == ["Mere", "25 lei"]
    assert "Mere" in run(docx_file, "csv")[0].read_text("utf-8-sig")


def test_document_without_tables(tmp_path):
    source = tmp_path / "a.txt"
    source.write_text("Doar text")
    assert failure(source, "xlsx") == "no_tables"


@pytest.mark.parametrize("name", ["a.xlsx", "a.csv", "a.pptx", "a.epub", "a.odt"])
def test_disguised_office_files(tmp_path, name):
    source = tmp_path / name
    source.write_bytes(b"MZ" + bytes(range(256)) * 4)
    if name == "a.csv":
        run(source, "xlsx")  # orice text este un CSV, dar nu trebuie să se blocheze
    else:
        failure(source, "docx")


@needs_libreoffice
@pytest.mark.parametrize("target", ["pdf", "xls", "ods"])
def test_excel_with_libreoffice(book, target):
    dest, warnings = run(book, target, ["libreoffice", "dxpdf"])
    assert warnings == []
    if target != "pdf":
        back, _ = run(dest, "html", ["libreoffice", "dxpdf"])
        assert "2026-01-05" in back.read_text("utf-8")


# --- Prezentări și text ------------------------------------------------------


@pytest.fixture
def slides(tmp_path):
    presentation = Presentation()
    for number in (1, 2):
        slide = presentation.slides.add_slide(presentation.slide_layouts[1])
        slide.shapes.title.text = f"Slide {number} ășț"
        slide.placeholders[1].text = "primul\nal doilea"
    path = tmp_path / "prezentare.pptx"
    presentation.save(path)
    return path


def test_slides_without_office(slides):
    assert "Slide 2 ășț" in run(slides, "md")[0].read_text("utf-8")
    assert "al doilea" in "\n".join(p.text for p in Document(run(slides, "docx")[0]).paragraphs)
    assert failure(slides, "pdf") == "needs_office"


@needs_libreoffice
def test_slides_with_libreoffice(slides):
    office = ["libreoffice", "dxpdf"]
    assert len(pymupdf.open(run(slides, "pdf", office)[0])) == 2
    assert len(list(run(slides, "png", office)[0].iterdir())) == 2
    old, _ = run(slides, "ppt", office)
    assert "Slide 1" in run(old, "txt", office)[0].read_text("utf-8")


def test_plain_text(tmp_path):
    source = tmp_path / "a.txt"
    source.write_bytes("Prima <b>linie</b>\r\n# a doua\r\n\r\nParagraf ăș".encode())
    paragraphs = [p.text for p in Document(run(source, "docx")[0]).paragraphs]
    assert paragraphs == ["Prima <b>linie</b>\n# a doua", "Paragraf ăș"]
    assert "Paragraf ăș" in pdf_text(run(source, "pdf")[0])


@pytest.mark.parametrize("target", ["docx", "epub", "html", "md"])
def test_web_page_is_isolated(tmp_path, spy_server, target):  # noqa: F811
    url, hits = spy_server
    (tmp_path / "secret.html").write_text("<p>PAROLA-MEA</p>")
    (tmp_path / "secret.txt").write_text("PAROLA-MEA")
    source = tmp_path / "a.html"
    source.write_text(f"""<title>Pagina</title><p>Salut</p><script>alert(1)</script>
        <iframe src="secret.html"></iframe><iframe src="{url}"></iframe><img src="{url}">
        <img src="secret.txt"><img src="secret.txt#.png"><object data="secret.html"></object>
        <link rel="stylesheet" href="{url}"><a href="javascript:alert(1)">x</a>""")
    dest, _ = run(source, target)
    data = dest.read_bytes()
    if target in ("docx", "epub"):
        import zipfile

        with zipfile.ZipFile(dest) as archive:
            data = b"".join(archive.read(name) for name in archive.namelist())
    assert b"Salut" in data and hits == []
    assert b"PAROLA-MEA" not in data and b"UEFST0xB" not in data  # nici în base64
    assert b"javascript:" not in data and b"alert(1)" not in data


def test_epub_round_trip(docx_file):
    book, _ = run(docx_file, "epub")
    assert "25 lei" in run(book, "txt")[0].read_text("utf-8")


def test_pictures_do_not_fit_in_markdown(photo, tmp_path):
    source = tmp_path / "a.docx"
    document = Document()
    document.add_paragraph("Text")
    document.add_picture(str(photo))
    document.save(source)
    dest, warnings = run(source, "md")
    assert warnings == ["pictures_lost"] and "![" not in dest.read_text("utf-8")


# --- Audio și GIF ------------------------------------------------------------


@pytest.mark.parametrize("target", targets_for("mp4")[-7:])
def test_sound_of_a_video(make_video, target):
    source = make_video("a.mp4", "-metadata", "title=Secret")
    info = video.probe(run(source, target)[0])
    assert info.video is None and len(info.audio) == 1 and 0.8 < info.duration < 1.3


@pytest.fixture
def song(tmp_path):
    cover = tmp_path / "c.png"
    Image.new("RGB", (30, 30), "red").save(cover)
    path = tmp_path / "a.mp3"
    subprocess.run([video.ffmpeg_path(), "-loglevel", "error", "-f", "lavfi", "-i", "sine=duration=1",
                    "-i", str(cover), "-map", "0", "-map", "1", "-c:v", "copy", "-metadata", "title=Cântec",
                    "-disposition:v", "attached_pic", str(path)], check=True)
    return path


@pytest.mark.parametrize("target", targets_for("mp3"))
def test_song_keeps_title_and_cover(song, target):
    dest, _ = run(song, target)
    text = subprocess.run([video.ffmpeg_path(), "-i", str(dest)], capture_output=True).stderr.decode()
    assert "Cântec" in text
    assert video.probe(dest).cover == (target in video.WITH_COVER)
    assert len(video.probe(run(dest, "mp3")[0]).audio) == 1


def test_surround_and_high_rate(tmp_path):
    source = tmp_path / "a.flac"
    subprocess.run([video.ffmpeg_path(), "-loglevel", "error", "-f", "lavfi", "-i",
                    "anullsrc=channel_layout=5.1(side):sample_rate=96000", "-t", "1", str(source)], check=True)
    for target in targets_for("flac"):
        assert video.probe(run(source, target)[0]).audio


def test_video_without_sound(make_video):
    assert failure(make_video("a.mp4", "-an"), "mp3") == "no_audio"


def test_long_video_to_gif(make_video):
    dest, warnings = run(make_video("a.mp4", seconds=32, size="640x361"), "gif")
    image = Image.open(dest)
    assert max(image.size) == 480 and warnings == ["gif_shortened"]
    assert image.n_frames == video.GIF_SECONDS * 12
    small, warnings = run(make_video("b.mp4"), "gif")
    assert Image.open(small).size == (320, 180) and warnings == []


def test_fake_audio_does_not_include_other_files(tmp_path, make_video):
    make_video("secret.mp3", "-vn")
    source = tmp_path / "a.mp3"
    source.write_text("ffconcat version 1.0\nfile secret.mp3\n")
    assert failure(source, "wav") == "no_audio"


def test_pillow_is_limited_to_image_formats():
    assert not {"EPS", "PDF", "FPX", "WMF"} & set(images.SAFE_INPUT)
