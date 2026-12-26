"""Arhive: conversii, parole și arhive făcute special ca să facă rău."""

import io
import os
import queue
import struct
import tarfile
import threading
import zipfile
import zlib
from pathlib import Path

import py7zr
import pytest
import pyzipper

from convertor import archives
from convertor.archives import safe_parts
from convertor.errors import ConversionError
from convertor.formats import ARCHIVE_TARGETS, split_name, targets_for
from convertor.jobs import JobQueue

DATA = Path(__file__).parent / "data"
FILES = {"raport țintă.txt": "ăâîșț".encode(), "sub/poză.bin": os.urandom(3_000_000), "sub/gol.txt": b""}


@pytest.fixture
def jobs():
    events = queue.Queue()
    job_queue = JobQueue(events.put, [])

    def finish():
        while (event := events.get(timeout=60))["status"] == "running":
            pass
        return event

    job_queue.finish = finish
    yield job_queue
    job_queue.shutdown()


def content(folder) -> dict[str, bytes]:
    folder = Path(folder)
    return {p.relative_to(folder).as_posix(): p.read_bytes() for p in folder.rglob("*") if p.is_file()}


@pytest.fixture
def tree(tmp_path):
    root = tmp_path / "sursa"
    for name, data in FILES.items():
        (root / name).parent.mkdir(parents=True, exist_ok=True)
        (root / name).write_bytes(data)
    (root / "folder gol").mkdir()
    return root


def make(tree, dest, target):
    archives.pack(archives._tree(tree), dest, target, lambda value: None)
    return dest


def unpack(source, tmp_path, password=None, force=False):
    warnings = []
    out = tmp_path / "iesire"
    archives.extract(source, out, password, force, lambda value: None, warnings.append)
    return out, [w["code"] for w in warnings]


def fails(code, *args, **kwargs):
    with pytest.raises(ConversionError) as error:
        unpack(*args, **kwargs)
    assert error.value.code == code


@pytest.mark.parametrize("target", ["folder", *ARCHIVE_TARGETS])
@pytest.mark.parametrize("source", ARCHIVE_TARGETS)
def test_every_direction(tree, tmp_path, jobs, source, target):
    path = make(tree, tmp_path / f"arhiva.{source}", source)
    if source == target:
        assert target not in targets_for(source)
        return
    jobs.add("1", str(path), target, None)
    event = jobs.finish()
    assert event["status"] == "done" and not event["warnings"], event
    output = Path(event["output"])
    if target != "folder":
        assert output.name == f"arhiva.{target}"
        output, _ = unpack(output, tmp_path)
    else:
        assert output.name == "arhiva"
    assert content(output) == FILES
    assert (output / "folder gol").is_dir()
    assert not list(tmp_path.glob(".convertall-*"))


@pytest.mark.parametrize("mode, ext", [("w:bz2", "tar.bz2"), ("w:xz", "txz"), ("w:gz", "tgz")])
def test_other_tar_types(tree, tmp_path, jobs, mode, ext):
    with tarfile.open(tmp_path / f"a.{ext}", mode) as archive:
        archive.add(tree, ".")
    jobs.add("1", str(tmp_path / f"a.{ext}"), "folder", None)
    event = jobs.finish()
    assert content(event["output"]) == FILES and not event["warnings"]


def test_single_folder_is_not_doubled(tree, tmp_path, jobs):
    with zipfile.ZipFile(tmp_path / "poze.zip", "w") as archive:
        archive.writestr("poze/a.txt", "a")
        archive.writestr("poze/poze/b.txt", "b")
    jobs.add("1", str(tmp_path / "poze.zip"), "folder", None)
    assert content(jobs.finish()["output"]) == {"a.txt": b"a", "poze/b.txt": b"b"}


@pytest.mark.parametrize("target", ARCHIVE_TARGETS)
def test_pack_files_with_same_name(tmp_path, jobs, target):
    paths = []
    for folder in "ab":
        (tmp_path / folder).mkdir()
        paths.append(tmp_path / folder / "raport.docx")
        paths[-1].write_text(folder)
    other = tmp_path / "necunoscut.xyz"
    other.write_text("x")
    jobs.merge("1", [str(p) for p in [*paths, other]], "Arhivă", None, target)
    event = jobs.finish()
    assert event["outputName"] == f"Arhivă.{target}"
    out, _ = unpack(Path(event["output"]), tmp_path)
    assert content(out) == {"raport.docx": b"a", "raport (1).docx": b"b", "necunoscut.xyz": b"x"}


def test_times_and_owner(tree, tmp_path):
    os.utime(tree / "raport țintă.txt", (1_500_000_000, 1_500_000_000))
    for target in ARCHIVE_TARGETS:
        path = make(tree, tmp_path / f"t.{target}", target)
        archives.extract(path, tmp_path / target, None, False, lambda v: None, print)
        assert abs((tmp_path / target / "raport țintă.txt").stat().st_mtime - 1_500_000_000) <= 2
    with tarfile.open(tmp_path / "t.tar") as archive:
        assert {(m.uid, m.uname, m.gname) for m in archive} == {(0, "", "")}


# --- Parole ---

def locked_zip(path, aes):
    with pyzipper.AESZipFile(path, "w", encryption=pyzipper.WZ_AES if aes else None) as archive:
        archive.setpassword("parolă".encode())
        archive.writestr("a.txt", "secret" * 100)
    return path


def locked_7z(path, names):
    with py7zr.SevenZipFile(path, "w", password="parolă", header_encryption=names) as archive:
        archive.writestr("secret" * 100, "a.txt")
    return path


@pytest.mark.parametrize("make_locked", [
    lambda folder: locked_zip(folder / "a.zip", True),
    lambda folder: locked_7z(folder / "a.7z", False),
    lambda folder: locked_7z(folder / "b.7z", True),
])
def test_password(tmp_path, jobs, make_locked):
    source = make_locked(tmp_path)
    jobs.add("1", str(source), "folder", None)
    assert jobs.finish()["error"]["code"] == "password_archive"
    jobs.add("2", str(source), "folder", None, "greșită")
    assert jobs.finish()["error"]["code"] == "wrong_password"
    jobs.add("3", str(source), "tar", None, "parolă")
    event = jobs.finish()
    assert [w["code"] for w in event["warnings"]] == ["password_removed"]
    assert content(unpack(Path(event["output"]), tmp_path)[0]) == {"a.txt": b"secret" * 100}
    assert not list(tmp_path.glob(".convertall-*"))


@pytest.mark.parametrize("name", ["password.rar", "password-names.rar", "password-old.rar"])
def test_rar_password(tmp_path, name):
    for folder in "xy":
        (tmp_path / folder).mkdir()
    fails("password_archive", DATA / name, tmp_path / "x")
    fails("wrong_password", DATA / name, tmp_path / "y", password="greșită")
    out, warnings = unpack(DATA / name, tmp_path, password="password")
    assert len(content(out)) == 2 and warnings == ["password_removed"]


# --- RAR ---

@pytest.mark.parametrize("name, count, skipped", [
    ("folders.rar", 4, False), ("solid-old.rar", 2, False), ("hardlink.rar", 3, False),
    ("unicode.rar", 2, False), ("link-outside.rar", 1, True),
])
def test_rar(tmp_path, jobs, name, count, skipped):
    jobs.add("1", str(DATA / name), "zip", str(tmp_path))
    event = jobs.finish()
    assert event["status"] == "done", event
    assert bool(event["warnings"]) == skipped
    out, _ = unpack(Path(event["output"]), tmp_path)
    assert len(content(out)) == count
    assert not any(p.is_symlink() for p in out.rglob("*"))


def test_rar_cannot_be_created(tmp_path, jobs):
    assert "rar" not in targets_for("zip")
    (tmp_path / "a.txt").touch()
    jobs.merge("1", [str(tmp_path / "a.txt")], "x", None, "rar")
    assert jobs.finish()["error"]["code"] == "unsupported"


# --- Arhive care încearcă să facă rău ---

EVIL = ["../afara.txt", "a/../../afara.txt", "/tmp/afara.txt", "C:\\afara.txt", "..\\afara.txt", "\\\\server\\x\\y"]


@pytest.mark.parametrize("name", EVIL)
def test_paths_outside_are_skipped(tmp_path, name):
    with zipfile.ZipFile(tmp_path / "a.zip", "w") as archive:
        info = zipfile.ZipInfo("x")
        info.filename = name
        archive.writestr(info, "rau")
        archive.writestr("bun.txt", "bun")
    with tarfile.open(tmp_path / "a.tar", "w") as archive:
        for entry, data in ((name, b"rau"), ("bun.txt", b"bun")):
            info = tarfile.TarInfo(entry)
            info.size = 3
            archive.addfile(info, io.BytesIO(data))
    for number, source in enumerate(("a.zip", "a.tar")):
        folder = tmp_path / str(number)
        folder.mkdir()
        out, warnings = unpack(tmp_path / source, folder)
        assert content(out) == {"bun.txt": b"bun"} and warnings == ["entries_skipped"]
        assert content(folder) == {"iesire/bun.txt": b"bun"}


def test_7z_path_outside(tmp_path):
    with py7zr.SevenZipFile(tmp_path / "a.7z", "w") as archive:
        archive.writestr("bun", "bun.txt")
        archive.writestr("rau", "xx/afara.txt")
        for entry in archive.header.files_info.files:
            entry["filename"] = entry["filename"].replace("xx/", "../")
    out, warnings = unpack(tmp_path / "a.7z", tmp_path)
    assert content(out) == {"bun.txt": b"bun"} and warnings == ["entries_skipped"]
    assert not (tmp_path / "afara.txt").exists()


def test_link_then_file_through_it(tmp_path):
    outside = tmp_path / "afara"
    outside.mkdir()
    with tarfile.open(tmp_path / "a.tar", "w") as archive:
        link = tarfile.TarInfo("usa")
        link.type, link.linkname = tarfile.SYMTYPE, str(outside)
        archive.addfile(link)
        info = tarfile.TarInfo("usa/rau.txt")
        info.size = 3
        archive.addfile(info, io.BytesIO(b"rau"))
        hard = tarfile.TarInfo("furat.txt")
        hard.type, hard.linkname = tarfile.LNKTYPE, "/etc/hostname"
        archive.addfile(hard)
        pipe = tarfile.TarInfo("pipe")
        pipe.type = tarfile.FIFOTYPE
        archive.addfile(pipe)
    out, warnings = unpack(tmp_path / "a.tar", tmp_path)
    assert not any(outside.iterdir())
    assert content(out) == {"usa/rau.txt": b"rau"} and warnings == ["entries_skipped"]


def test_windows_names():
    assert safe_parts("a/CON", True) == ["a", "_CON"]
    assert safe_parts("nul.txt", True) == ["_nul.txt"]
    assert safe_parts("a.txt:ascuns", True) == ["a.txt_ascuns"]
    assert safe_parts("a. /b...", True) == ["a", "b"]
    assert safe_parts(".. /x", True) == ["_", "x"]
    assert safe_parts("consola.txt", True) == ["consola.txt"]
    assert safe_parts("", True) is None and safe_parts("x" * 300, True) is None


def test_duplicate_and_conflicting_names(tmp_path):
    with zipfile.ZipFile(tmp_path / "a.zip", "w") as archive:
        archive.writestr("a.txt", "1")
        with pytest.warns(UserWarning):
            archive.writestr("a.txt", "2")
        archive.writestr("a.txt/b.txt", "3")
    out, warnings = unpack(tmp_path / "a.zip", tmp_path)
    assert content(out) == {"a.txt": b"1", "a (1).txt": b"2"} and warnings == ["entries_skipped"]


@pytest.fixture
def small_limits(monkeypatch):
    monkeypatch.setattr(archives, "SUSPICIOUS_BYTES", 10_000_000)


def test_bomb_needs_confirmation(tmp_path, small_limits):
    with zipfile.ZipFile(tmp_path / "a.zip", "w", zipfile.ZIP_DEFLATED) as archive:
        archive.writestr("zero", bytes(30_000_000))
    fails("suspicious_archive", tmp_path / "a.zip", tmp_path)
    assert not content(tmp_path / "iesire")
    (tmp_path / "da").mkdir()
    out, _ = unpack(tmp_path / "a.zip", tmp_path / "da", force=True)
    assert (out / "zero").stat().st_size == 30_000_000


def test_bomb_that_hides_its_size(tmp_path, small_limits):
    # Un tar.gz nu spune dinainte cât ocupă, deci contează doar ce se scrie.
    with tarfile.open(tmp_path / "a.tar.gz", "w:gz") as archive:
        info = tarfile.TarInfo("zero")
        info.size = 60_000_000
        archive.addfile(info, io.BytesIO(bytes(info.size)))
    fails("suspicious_archive", tmp_path / "a.tar.gz", tmp_path)
    assert sum(map(len, content(tmp_path / "iesire").values())) < 15_000_000


def test_large_ordinary_archive_needs_nothing(tmp_path, small_limits):
    with zipfile.ZipFile(tmp_path / "a.zip", "w", zipfile.ZIP_DEFLATED) as archive:
        archive.writestr("film", os.urandom(20_000_000))
    assert unpack(tmp_path / "a.zip", tmp_path)[1] == []


def test_too_many_files(tmp_path, monkeypatch):
    monkeypatch.setattr(archives, "SUSPICIOUS_ENTRIES", 50)
    with zipfile.ZipFile(tmp_path / "a.zip", "w") as archive:
        for number in range(60):
            archive.writestr(str(number), "")
    fails("suspicious_archive", tmp_path / "a.zip", tmp_path)


def test_disk_space_is_kept(tmp_path, monkeypatch):
    with zipfile.ZipFile(tmp_path / "a.zip", "w") as archive:
        archive.writestr("a", b"x" * 1000)
    monkeypatch.setattr(archives, "FREE_BYTES", 10**18)
    fails("disk_full", tmp_path / "a.zip", tmp_path, force=True)
    with tarfile.open(tmp_path / "a.tar", "w") as archive:
        info = tarfile.TarInfo("a")
        info.size = 1000
        archive.addfile(info, io.BytesIO(bytes(1000)))
    (tmp_path / "t").mkdir()
    fails("disk_full", tmp_path / "a.tar", tmp_path / "t")


# --- Arhive stricate sau neobișnuite ---

@pytest.mark.parametrize("ext", ["zip", "7z", "rar", "tar", "tar.gz", "tgz"])
@pytest.mark.parametrize("data", [b"", b"nu sunt arhiva" * 100])
def test_not_an_archive(tmp_path, jobs, ext, data):
    path = tmp_path / f"a.{ext}"
    path.write_bytes(data)
    jobs.add("1", str(path), "folder", None)
    event = jobs.finish()
    assert event["error"]["code"] == "bad_archive", event
    assert [p.name for p in tmp_path.iterdir()] == [path.name]


@pytest.mark.parametrize("ext", [*ARCHIVE_TARGETS, "rar"])
def test_truncated_and_damaged(tree, tmp_path, ext):
    source = DATA / "folders.rar" if ext == "rar" else make(tree, tmp_path / f"a.{ext}", ext)
    data = bytearray(source.read_bytes())
    half = tmp_path / f"jumatate.{ext}"
    half.write_bytes(data[: len(data) // 2])
    fails("bad_archive", half, tmp_path)
    if ext in ("tar", "rar"):
        return  # un tar simplu nu are cum să observe un octet schimbat
    data[len(data) // 2] ^= 0xFF
    (tmp_path / "x").mkdir()
    (tmp_path / f"stricat.{ext}").write_bytes(data)
    fails("bad_archive", tmp_path / f"stricat.{ext}", tmp_path / "x")


def test_damaged_header_is_not_ignored(tree, tmp_path):
    data = bytearray(make(tree, tmp_path / "a.tar", "tar").read_bytes())
    with tarfile.open(tmp_path / "a.tar") as archive:
        data[archive.getmembers()[2].offset + 3] ^= 0xFF
    (tmp_path / "a.tar").write_bytes(data)
    fails("bad_archive", tmp_path / "a.tar", tmp_path)


def test_wrong_extension(tree, tmp_path):
    make(tree, tmp_path / "a.zip", "zip").rename(tmp_path / "a.rar")
    assert content(unpack(tmp_path / "a.rar", tmp_path)[0]) == FILES


def test_empty_zip(tmp_path, jobs):
    zipfile.ZipFile(tmp_path / "a.zip", "w").close()
    for target in ("7z", "tar.gz", "folder"):
        jobs.add("1", str(tmp_path / "a.zip"), target, None)
        assert jobs.finish()["status"] == "done"
    assert content(unpack(tmp_path / "a.7z", tmp_path)[0]) == {}


def test_names_without_utf8_flag(tmp_path):
    with zipfile.ZipFile(tmp_path / "a.zip", "w") as archive:
        archive.writestr("poză.txt", "x")
    data = bytearray((tmp_path / "a.zip").read_bytes())
    data[7] &= ~0x08
    directory = data.index(b"PK\1\2")
    data[directory + 9] &= ~0x08
    (tmp_path / "a.zip").write_bytes(data)
    assert content(unpack(tmp_path / "a.zip", tmp_path)[0]) == {"poză.txt": b"x"}


def test_deflate64(tmp_path):
    """Metoda folosită de Windows Explorer la fișiere mari."""
    from inflate64 import Deflater

    original = b"Convert All " * 50_000
    deflater = Deflater()
    packed = deflater.deflate(original) + deflater.flush()
    name, crc = b"mare.txt", zlib.crc32(original)
    common = struct.pack("<HHHHHIIIHH", 45, 0, 9, 0, 0x5A21, crc, len(packed), len(original), len(name), 0)
    local = b"PK\3\4" + common + name + packed
    central = b"PK\1\2" + struct.pack("<H", 45) + common + struct.pack("<HHHII", 0, 0, 0, 0, 0) + name
    end = b"PK\5\6" + struct.pack("<HHHHIIH", 0, 0, 1, 1, len(central), len(local), 0)
    (tmp_path / "a.zip").write_bytes(local + central + end)
    assert content(unpack(tmp_path / "a.zip", tmp_path)[0]) == {"mare.txt": original}
    (tmp_path / "a.zip").write_bytes((local + central + end).replace(struct.pack("<I", crc), b"abcd"))
    (tmp_path / "x").mkdir()
    fails("bad_archive", tmp_path / "a.zip", tmp_path / "x")


def test_unknown_method(tmp_path):
    with zipfile.ZipFile(tmp_path / "a.zip", "w") as archive:
        archive.writestr("a.txt", "x")
    data = (tmp_path / "a.zip").read_bytes()
    data = bytearray(data)
    data[8] = 98
    data[data.index(b"PK\1\2") + 10] = 98
    (tmp_path / "a.zip").write_bytes(data)
    fails("archive_method", tmp_path / "a.zip", tmp_path)


def test_cancel_leaves_nothing(tmp_path, jobs):
    with zipfile.ZipFile(tmp_path / "a.zip", "w") as archive:
        archive.writestr("mare", os.urandom(80_000_000))
    jobs.add("1", str(tmp_path / "a.zip"), "7z", None)
    threading.Timer(2, jobs.cancel, ["1"]).start()
    assert jobs.finish()["status"] == "cancelled"
    assert [p.name for p in tmp_path.iterdir()] == ["a.zip"]


def test_split_name():
    assert split_name("poze.2024.TAR.GZ") == ("poze.2024", "tar.gz")
    assert split_name("a.b.docx") == ("a.b", "docx")
    assert split_name("fara") == ("fara", "")
    assert split_name(".tar.gz") == (".tar", "gz")
