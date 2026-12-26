"""Fișiere stricate, nume ciudate și situații neplăcute."""

import queue
import random
import shutil
import subprocess
import sys
import threading
import time
from pathlib import Path

import pytest

from convertor import settings, video
from convertor.errors import ConversionError
from convertor.formats import kind_of, targets_for
from convertor.jobs import JobQueue

from .conftest import windows_names
from .test_documents import run
from .test_jobs import finish


@pytest.mark.parametrize("seed", range(6))
@pytest.mark.parametrize("kind", ["docx", "pdf", "mp4"])
def test_damaged_files_end_cleanly(tmp_path, docx_file, make_video, kind, seed):
    rng = random.Random(seed)
    if kind == "docx":
        source = docx_file
    elif kind == "pdf":
        source, _ = run(docx_file, "pdf", ["dxpdf"])
    else:
        source = make_video("a.mp4", "-pix_fmt", "yuv420p")
    data = bytearray(source.read_bytes())
    if seed % 2:
        data = data[: rng.randrange(10, len(data))]
    else:
        for _ in range(30):
            data[rng.randrange(len(data))] = rng.randrange(256)
    folder = tmp_path / "stricat"
    folder.mkdir()
    broken = folder / f"stricat.{kind}"
    broken.write_bytes(data)
    events = queue.Queue()
    jobs = JobQueue(events.put, ["dxpdf"])
    jobs.add("1", str(broken), targets_for(kind)[0], None)
    event = finish(events)
    assert event["status"] in ("done", "error")
    if event["status"] == "error":
        assert event["error"]["code"] != "unexpected"
        assert [p.name for p in folder.iterdir()] == [broken.name]


@pytest.mark.parametrize("name", windows_names([
    "-i.docx", "--help.docx", "100%d.docx", "a b  c.docx", "'ghilimele\".docx", "日本語 🎬.docx",
    "RAPORT.DOCX", "a.b.c.docx", "file:x.docx", "&calc&.docx", "$(id).docx", "x" * 245 + ".docx",
]))
def test_strange_names(tmp_path, docx_file, name):
    source = tmp_path / "n" / name
    source.parent.mkdir()
    shutil.copy(docx_file, source)
    events = queue.Queue()
    jobs = JobQueue(events.put, ["dxpdf"])
    jobs.add("1", str(source), "pdf", None)
    jobs.add("2", str(source), "pdf", None)
    assert finish(events)["outputName"] == Path(name).stem + ".pdf"
    assert finish(events)["status"] == "done"


@pytest.mark.parametrize("name", windows_names(
    ["-i.avi", "%03d.avi", "a:b.avi", "concat:x.avi", "日本 🎬.avi"]
))
def test_strange_video_names(make_video, tmp_path, name):
    source = make_video("a.avi")
    renamed = source.with_name(name)
    source.rename(renamed)
    events = queue.Queue()
    jobs = JobQueue(events.put, [])
    jobs.add("1", str(renamed), "mp4", None)
    assert finish(events)["status"] == "done"


def test_unknown_and_missing_extensions():
    for ext in ("", "exe", "zip", "jpg"):
        assert kind_of(ext) is None and targets_for(ext) == []


def test_many_files_in_order(docx_file, tmp_path):
    events = queue.Queue()
    jobs = JobQueue(events.put, ["dxpdf"])
    for number in range(12):
        copy = tmp_path / f"{number}.docx"
        shutil.copy(docx_file, copy)
        jobs.add(str(number), str(copy), "pdf", None)
    assert [finish(events)["outputName"] for _ in range(12)] == [f"{n}.pdf" for n in range(12)]


@pytest.mark.skipif(sys.platform == "win32", reason="folosește comanda ps")
def test_closing_the_app_stops_ffmpeg(make_video, tmp_path):
    source = make_video("lung.avi", seconds=60, size="1280x720")
    events = queue.Queue()
    jobs = JobQueue(events.put, [])
    jobs.add("1", str(source), "webm", None)
    time.sleep(1)
    started = time.monotonic()
    jobs.shutdown()
    assert time.monotonic() - started < 5
    running = subprocess.run(["ps", "-eo", "args"], capture_output=True, text=True).stdout
    assert str(source) not in running
    assert not list(tmp_path.glob(".convertall-*"))


def test_folder_that_disappeared(docx_file, tmp_path):
    events = queue.Queue()
    jobs = JobQueue(events.put, ["dxpdf"])
    jobs.add("1", str(docx_file), "pdf", str(tmp_path / "nu"))
    assert finish(events)["error"]["code"] == "missing_folder"


@pytest.mark.parametrize("text", ["", "{", "[]", "null", '{"language": 5}', "\udcff"])
def test_damaged_settings(monkeypatch, tmp_path, text):
    path = tmp_path / "settings.json"
    path.write_text(text, "utf-8", errors="surrogateescape")
    monkeypatch.setattr(settings, "settings_path", lambda: path)
    assert settings.load() == settings.DEFAULTS


def test_settings_are_remembered(monkeypatch, tmp_path):
    monkeypatch.setattr(settings, "settings_path", lambda: tmp_path / "x" / "settings.json")
    settings.save({"language": "tr"})
    settings.save({"clean_metadata": False})
    assert settings.load() == {"language": "tr", "clean_metadata": False}


def test_rotated_phone_video(make_video, tmp_path):
    source = make_video("a.mp4", "-pix_fmt", "yuv420p")
    rotated = tmp_path / "telefon.mov"
    subprocess.run([video.ffmpeg_path(), "-loglevel", "error", "-display_rotation", "90", "-i",
                    str(source), "-c", "copy", str(rotated)], check=True)
    dest = tmp_path / "x.webm"
    video.convert(rotated, dest, "webm", lambda n: None, lambda w: None, threading.Event())
    result = subprocess.run([video.ffmpeg_path(), "-i", str(dest)], capture_output=True, text=True)
    assert "180x320" in result.stderr


def test_keeps_every_audio_track(make_video, tmp_path):
    source = make_video("a.mkv", "-map", "0:v", "-map", "1:a", "-map", "1:a")
    for target in ("mp4", "avi", "webm"):
        dest = tmp_path / f"x.{target}"
        video.convert(source, dest, target, lambda n: None, lambda w: None, threading.Event())
        assert len(video.probe(dest).audio) == 2


def test_audio_only_file_is_refused(make_video, tmp_path):
    source = make_video("a.mp4", "-map", "1:a")
    with pytest.raises(ConversionError, match="no_video"):
        video.convert(source, tmp_path / "x.avi", "avi", lambda n: None, lambda w: None, threading.Event())
