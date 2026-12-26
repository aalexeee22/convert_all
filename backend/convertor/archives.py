"""Arhive: dezarhivare, arhivare și trecerea dintr-un format în altul.

O arhivă primită de la altcineva nu este de încredere. De aceea tot ce iese din ea trece
prin `Extraction`, care hotărăște unde se scrie și cât. Linkurile nu se refac niciodată.
"""

import lzma
import os
import re
import shutil
import sys
import tarfile
import time
import zipfile
import zlib
from contextlib import suppress
from datetime import datetime
from pathlib import Path

import py7zr
import py7zr.exceptions
import pyzipper
from inflate64 import Inflater
from py7zr.callbacks import ArchiveCallback
from py7zr.io import Py7zIO, WriterFactory

from .errors import ConversionError, storage_problem
from .processes import long_path, rename

CHUNK = 1024 * 1024
# Peste aceste valori cerem confirmarea utilizatorului. Arhivele mari obișnuite nu ajung aici.
SUSPICIOUS_BYTES = 1024**3
SUSPICIOUS_RATIO = 200
SUSPICIOUS_ENTRIES = 200_000
# Atât spațiu rămâne mereu liber pe disc.
FREE_BYTES = 300 * 1024**2
CHECK_EVERY = 64 * CHUNK

WINDOWS_RESERVED = re.compile(r"(CON|PRN|AUX|NUL|COM[0-9¹²³]|LPT[0-9¹²³]|CONIN\$|CONOUT\$)\s*(\.|$)", re.IGNORECASE)
DEFLATE64 = 9
TAR_MODES = {"tar": "w", "tar.gz": "w:gz"}
# Greșelile pe care le dau bibliotecile când datele sunt stricate sau parola nu se potrivește.
BROKEN = (
    zipfile.BadZipFile, pyzipper.BadZipFile, py7zr.exceptions.ArchiveError, tarfile.TarError, zlib.error,
    lzma.LZMAError, EOFError, ValueError, RuntimeError, KeyError, IndexError, TypeError, AssertionError,
)
UNSUPPORTED = (NotImplementedError, py7zr.exceptions.UnsupportedCompressionMethodError)


def safe_parts(name: str, windows: bool) -> list[str] | None:
    """Bucățile căii din arhivă sau None, dacă ar ieși din folderul ales."""
    # Unele arhive țin caracterele rare în două jumătăți, pe care Linux nu le poate scrie.
    name = name.encode("utf-16", "surrogatepass").decode("utf-16", "replace").replace("\\", "/")
    if name.startswith("/") or re.match(r"[A-Za-z]:", name) or "\0" in name:
        return None
    parts = [part for part in name.split("/") if part not in ("", ".")]
    if not parts or ".." in parts:
        return None
    if windows:
        parts = [re.sub(r'[<>:"|?*\x00-\x1f]', "_", part).rstrip(" .") or "_" for part in parts]
        parts = [f"_{part}" if WINDOWS_RESERVED.match(part) else part for part in parts]
    return None if any(len(os.fsencode(part)) > 240 for part in parts) else parts


class Extraction:
    """Folderul în care se scrie conținutul unei arhive, cu toate verificările."""

    def __init__(self, root: Path, source: Path, force: bool, on_progress):
        self.root = root
        self.skipped = 0
        self.total = 0  # mărimea anunțată de arhivă, dacă se știe
        self._source_size = max(source.stat().st_size, 1)
        self._force = force
        self._on_progress = on_progress
        self._written = 0
        self._next_check = 0
        self._entries = 0
        self._numbers: dict[Path, int] = {}
        self._places: dict[str, Path] = {}
        self._mark = _internet_mark(source)
        root.mkdir()

    def announce(self, total: int) -> None:
        """Oprește din start o arhivă care spune singură că nu încape sau că este suspectă."""
        self.total = total
        self._check_ratio(total)
        if total + FREE_BYTES > shutil.disk_usage(self.root).free:
            raise ConversionError("disk_full")

    def _check_ratio(self, size: int) -> None:
        if not self._force and size > SUSPICIOUS_BYTES and size > self._source_size * SUSPICIOUS_RATIO:
            raise ConversionError("suspicious_archive")

    def _place(self, name: str) -> Path | None:
        self._entries += 1
        if self._entries > SUSPICIOUS_ENTRIES and not self._force:
            raise ConversionError("suspicious_archive")
        parts = safe_parts(name, sys.platform == "win32")
        if parts is None:
            self.skipped += 1
            return None
        return self.root.joinpath(*parts)

    def folder(self, name: str) -> None:
        if name.replace("\\", "/").strip("./") == "":
            return  # „./” este chiar folderul arhivei
        path = self._place(name)
        if path:
            try:
                path.mkdir(parents=True, exist_ok=True)
            except (FileExistsError, NotADirectoryError):
                self.skipped += 1

    def file(self, name: str, modified: float | None = None, runnable: bool = False) -> "Output":
        path = self._place(name)
        if path is None:
            return Output(self, None)
        try:
            path.parent.mkdir(parents=True, exist_ok=True)
        except (FileExistsError, NotADirectoryError):
            self.skipped += 1
            return Output(self, None)
        # Două fișiere cu același nume rămân amândouă, inclusiv „A.txt” și „a.txt” pe Windows.
        free = path
        while os.path.lexists(free):
            self._numbers[path] = self._numbers.get(path, 0) + 1
            free = path.with_name(f"{path.stem} ({self._numbers[path]}){path.suffix}")
        self._places[name] = free
        return Output(self, free, modified, runnable)

    def copy(self, original: str, name: str, modified: float | None = None) -> None:
        """Un fișier păstrat în arhivă doar ca trimitere la altul, identic."""
        place = self._places.get(original)
        if place is None:
            self.skipped += 1
            return
        with place.open("rb") as file, self.file(name, modified) as output:
            shutil.copyfileobj(file, output, CHUNK)

    def skip(self) -> None:
        self.skipped += 1

    def progress(self, value: float) -> None:
        self._on_progress(min(99, int(value * 100)))

    def count(self, size: int) -> None:
        # Numărăm ce se scrie cu adevărat, pentru că arhiva poate minți despre mărime.
        self._written += size
        self._check_ratio(self._written)
        if self._written >= self._next_check:
            self._next_check = self._written + CHECK_EVERY
            if shutil.disk_usage(self.root).free < FREE_BYTES:
                raise ConversionError("disk_full")
        if self.total:
            self.progress(self._written / self.total)


class Output:
    """Un fișier care se scrie. Cele sărite (fără cale) sunt doar numărate."""

    def __init__(self, extraction: Extraction, path: Path | None, modified=None, runnable=False):
        self._extraction = extraction
        self._path = path
        self._modified = modified
        self._runnable = runnable
        self._file = path.open("xb") if path else None

    def write(self, data) -> int:
        self._extraction.count(len(data))
        if self._file:
            self._file.write(data)
        return len(data)

    def close(self) -> None:
        if self._file is None or self._file.closed:
            return
        self._file.close()
        if self._extraction._mark:
            with suppress(OSError):
                Path(f"{self._path}:Zone.Identifier").write_bytes(self._extraction._mark)
        if self._runnable and os.name == "posix":
            self._path.chmod(self._path.stat().st_mode | 0o100)
        if self._modified:
            with suppress(OSError, OverflowError, ValueError):
                os.utime(self._path, (self._modified, self._modified))

    def __enter__(self):
        return self

    def __exit__(self, *_):
        self.close()


def _internet_mark(source: Path) -> bytes | None:
    """Semnul pus de Windows pe fișierele descărcate. Îl păstrăm, ca să avertizeze și la ce iese din arhivă."""
    if sys.platform != "win32":
        return None
    try:
        return Path(f"{source}:Zone.Identifier").read_bytes()
    except OSError:
        return None


def _zip_name(info) -> str:
    """Multe programe vechi nu spun cu ce alfabet au scris numele."""
    if info.flag_bits & 0x800:
        return info.filename
    try:
        raw = info.filename.encode("cp437")
    except UnicodeEncodeError:
        return info.filename
    for encoding in ("utf-8", "oem") if sys.platform == "win32" else ("utf-8",):
        with suppress(UnicodeDecodeError):
            return raw.decode(encoding)
    return info.filename


def _deflate64(archive, info, output: Output) -> None:
    """Metoda folosită de Windows Explorer la fișiere mari, pe care Python nu o știe."""
    file = archive.fp
    file.seek(info.header_offset)
    header = file.read(30)
    if len(header) < 30 or header[:4] != b"PK\3\4":
        raise zipfile.BadZipFile
    file.seek(int.from_bytes(header[26:28], "little") + int.from_bytes(header[28:30], "little"), 1)
    inflater, left, crc, size = Inflater(), info.compress_size, 0, 0
    while left > 0:
        data = file.read(min(64 * 1024, left))
        if not data:
            raise EOFError
        left -= len(data)
        result = inflater.inflate(data)
        crc = zlib.crc32(result, crc)
        size += len(result)
        output.write(result)
    if crc != info.CRC or size != info.file_size:
        raise zipfile.BadZipFile


def _read_zip(source: Path, password: str | None, out: Extraction) -> bool:
    with pyzipper.AESZipFile(source) as archive:
        entries = archive.infolist()
        locked = any(info.flag_bits & 1 for info in entries)
        if locked and not password:
            raise ConversionError("password_archive")
        out.announce(sum(info.file_size for info in entries))
        # Parolele cu diacritice sunt scrise în UTF-8 de programele noi.
        secret = password.encode("utf-8") if password else None
        for info in entries:
            name = _zip_name(info)
            mode = info.external_attr >> 16 if info.create_system == 3 else 0
            if name.endswith(("/", "\\")):
                out.folder(name)
                continue
            if mode & 0o170000 == 0o120000:
                out.skip()  # link
                continue
            try:
                modified = datetime(*info.date_time).timestamp()
            except (ValueError, OSError, OverflowError):
                modified = None
            with out.file(name, modified, bool(mode & 0o100)) as output:
                if info.compress_type == DEFLATE64 and not info.flag_bits & 1:
                    _deflate64(archive, info, output)
                    continue
                with archive.open(info, pwd=secret if info.flag_bits & 1 else None) as file:
                    shutil.copyfileobj(file, output, CHUNK)
    return locked


class _SevenZipOutput(Py7zIO):
    def __init__(self, output: Output):
        self._output = output
        self._size = 0

    def write(self, s) -> int:
        self._size += len(s)
        return self._output.write(s)

    def size(self) -> int:
        return self._size

    def close(self) -> None:
        self._output.close()

    def read(self, size=None) -> bytes:
        return b""

    def seek(self, offset, whence=0) -> int:
        return 0

    def flush(self) -> None:
        pass


class _SevenZipFactory(WriterFactory):
    def __init__(self, outputs):
        self._outputs = outputs

    def create(self, filename: str) -> Py7zIO:
        return _SevenZipOutput(self._outputs(int(filename.rpartition("/")[2])))


def _read_7z(source: Path, password: str | None, out: Extraction) -> bool:
    try:
        # Prin fișierul deschis de noi, py7zr lucrează pe un singur fir.
        with source.open("rb") as raw, py7zr.SevenZipFile(raw, password=password) as archive:
            entries = list(archive.files)
            out.announce(sum(entry.uncompressed or 0 for entry in entries))
            wanted, names = [], {}
            for number, entry in enumerate(entries):
                name = entry.filename
                if entry.is_symlink or entry.is_junction or entry.is_socket:
                    out.skip()
                elif entry.is_directory:
                    out.folder(name)
                else:
                    names[number] = (name, entry.lastwritetime)
                    wanted.append(str(number))
                # Numele adevărate trec doar prin verificările noastre, iar py7zr vede numere.
                entry._file_info["filename"] = str(number)

            def output(number: int) -> Output:
                name, modified = names[number]
                return out.file(name, modified.totimestamp() if modified else None)

            locked = archive.needs_password() and bool(entries)
            if wanted:
                archive.extract(targets=wanted, factory=_SevenZipFactory(output))
            return locked and password is not None
    except py7zr.exceptions.PasswordRequired:
        raise ConversionError("password_archive") from None


def _read_tar(source: Path, password: str | None, out: Extraction) -> bool:
    size = max(source.stat().st_size, 1)
    with source.open("rb") as raw, tarfile.open(fileobj=raw, mode="r:*") as archive:
        for entry in archive:
            out.progress(raw.tell() / size)
            if entry.isdir():
                out.folder(entry.name)
            elif entry.isfile():
                with out.file(entry.name, entry.mtime, bool(entry.mode & 0o100)) as output:
                    file = archive.extractfile(entry)
                    while data := file.read(CHUNK):
                        output.write(data)
                        out.progress(raw.tell() / size)
            elif entry.islnk():
                out.copy(entry.linkname, entry.name, entry.mtime)
            else:
                out.skip()
        # tarfile se oprește fără eroare la primul antet stricat, iar suma de control a unui
        # tar.gz se verifică abia la capăt. După ultimul fișier trebuie să urmeze doar zerouri.
        while rest := archive.fileobj.read(CHUNK):
            if rest.strip(b"\0"):
                raise tarfile.ReadError("date după sfârșitul arhivei")
    return False


def _read_rar(source: Path, password: str | None, out: Extraction) -> bool:
    from . import rar

    return rar.read(source, password, out)


def _reader(source: Path):
    """După conținut, nu după extensie: multe fișiere .rar sunt de fapt zip și invers."""
    with source.open("rb") as file:
        start = file.read(8)
    if start.startswith(b"7z\xbc\xaf\x27\x1c"):
        return _read_7z
    if start.startswith(b"Rar!\x1a\x07"):
        return _read_rar
    if start.startswith(b"PK") or zipfile.is_zipfile(source):
        return _read_zip
    return _read_tar


def extract(source: Path, root: Path, password: str | None, force: bool, on_progress, on_warning) -> None:
    out = Extraction(root, source, force, on_progress)
    try:
        locked = _reader(source)(source, password, out)
    except ConversionError:
        raise
    except MemoryError:
        raise ConversionError("too_large") from None
    except UNSUPPORTED:
        raise ConversionError("archive_method") from None
    except BROKEN as error:
        if storage_problem(error):
            raise
        # Cu o parolă greșită, datele descifrate arată ca o arhivă stricată.
        raise ConversionError("wrong_password" if password else "bad_archive") from None
    except OSError as error:
        # Un gz stricat dă tot o eroare de fișier, dar fără număr.
        if error.errno is not None:
            raise
        raise ConversionError("bad_archive") from None
    if out.skipped:
        on_warning({"code": "entries_skipped", "params": {"count": out.skipped}})
    if locked:
        on_warning({"code": "password_removed", "params": {}})


def _unwrap(root: Path, name: str) -> None:
    """Arhiva „poze.zip” cu un singur folder „poze” ar da poze/poze."""
    children = list(root.iterdir())
    if len(children) != 1 or children[0].name != name or not children[0].is_dir():
        return
    inner = root / f"{name}.convertall"
    rename(children[0], inner)
    for child in inner.iterdir():
        child.rename(root / child.name)
    inner.rmdir()


def _tree(root: Path) -> list[tuple[Path, str]]:
    """Tot ce este într-un folder, cu calea din arhivă. Folderele goale rămân și ele."""
    result = []
    for folder, _, files in os.walk(root):
        here = Path(folder)
        if here != root:
            result.append((here, here.relative_to(root).as_posix()))
        result += [(here / name, (here / name).relative_to(root).as_posix()) for name in sorted(files)]
    return result


def _unique_names(paths: list[Path]) -> list[tuple[Path, str]]:
    """Fișierele cu același nume, din foldere diferite, primesc un număr."""
    used, result = set(), []
    for path in paths:
        name, number = path.name, 0
        while name.lower() in used:
            number += 1
            name = f"{path.stem} ({number}){path.suffix}"
        used.add(name.lower())
        result.append((path, name))
    return result


class _Counter(ArchiveCallback):
    """Adună octeții citiți și anunță progresul."""

    def __init__(self, total: int, on_progress):
        self._total = max(total, 1)
        self._done = 0
        self._on_progress = on_progress

    def add(self, size: int) -> None:
        self._done += size
        self._on_progress(min(99, self._done * 100 // self._total))

    def report_update(self, decompressed_bytes) -> None:
        self.add(int(decompressed_bytes))

    def _nothing(self, *_) -> None:
        pass

    report_start_preparation = report_start = report_end = report_warning = report_postprocess = _nothing


class _Counted:
    """Un fișier care anunță cât s-a citit din el."""

    def __init__(self, file, counter: _Counter):
        self._file = file
        self._counter = counter

    def read(self, size: int = -1) -> bytes:
        data = self._file.read(size)
        self._counter.add(len(data))
        return data


def _write_zip(files, dest: Path, counter: _Counter) -> None:
    with zipfile.ZipFile(dest, "w", zipfile.ZIP_DEFLATED, strict_timestamps=False) as archive:
        for path, name in files:
            if path.is_dir():
                archive.write(path, name)
                continue
            info = zipfile.ZipInfo.from_file(path, name, strict_timestamps=False)
            info.compress_type = zipfile.ZIP_DEFLATED
            with path.open("rb") as file, archive.open(info, "w") as output:
                shutil.copyfileobj(_Counted(file, counter), output, CHUNK)


def _write_7z(files, dest: Path, counter: _Counter) -> None:
    # Treptele mai mari sunt de câteva ori mai lente, pentru un câștig mic.
    filters = [{"id": py7zr.FILTER_LZMA2, "preset": 3}]
    with py7zr.SevenZipFile(dest, "w", filters=filters) as archive:
        for path, name in files:
            archive.write(path, name, callback=counter)


def _write_tar(files, dest: Path, counter: _Counter, mode: str) -> None:
    with tarfile.open(dest, mode) as archive:
        for path, name in files:
            info = archive.gettarinfo(path, name)
            # Numele contului de pe acest calculator nu are ce căuta în arhivă.
            info.uid = info.gid = 0
            info.uname = info.gname = ""
            if info.isdir():
                archive.addfile(info)
                continue
            # Două nume ale aceluiași fișier de pe disc se scriu amândouă.
            info.type, info.linkname, info.size = tarfile.REGTYPE, "", path.stat().st_size
            with path.open("rb") as file:
                archive.addfile(info, _Counted(file, counter))


def pack(files: list[tuple[Path, str]], dest: Path, target: str, on_progress) -> None:
    counter = _Counter(sum(path.stat().st_size for path, _ in files if path.is_file()), on_progress)
    if target == "zip":
        _write_zip(files, dest, counter)
    elif target == "7z":
        _write_7z(files, dest, counter)
    else:
        _write_tar(files, dest, counter, TAR_MODES[target])


def convert(job: dict, dest: str, target: str, on_progress, on_warning) -> None:
    """`job` are "sources" și, la o singură arhivă, "name", "password", "force" și "work"."""
    # Forma lungă a căii doar unde este nevoie, pentru că nu toate bibliotecile o știu.
    sources = [long_path(path) if len(path) > 240 else Path(path) for path in job["sources"]]
    result = long_path(dest)
    if job.get("pack"):
        pack(_unique_names(sources), result, target, on_progress)
        return
    password, force = job.get("password"), bool(job.get("force"))
    if target == "folder":
        extract(sources[0], result, password, force, on_progress, on_warning)
        _unwrap(result, job["name"])
        return
    content = long_path(job["work"]) / "content"
    extract(sources[0], content, password, force, lambda value: on_progress(value // 2), on_warning)
    pack(_tree(content), result, target, lambda value: on_progress(50 + value // 2))
