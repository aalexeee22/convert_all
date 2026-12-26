"""Citirea arhivelor RAR, prin biblioteca oficială unrar. Formatul nu poate fi și scris."""

from pathlib import Path

from unrar.cffi.unrarlib import RAROpenArchiveDataEx, ffi
from unrar.cffi._unrarlib.lib import (
    PyUNRARCALLBACKStub,
    RARCloseArchive,
    RAROpenArchiveEx,
    RARProcessFileW,
    RARReadHeaderEx,
    RARSetCallbackPtr,
)

from .errors import ConversionError

# Valorile din documentația unrar.dll.
OPEN_EXTRACT, SKIP, TEST = 1, 0, 1
END, NO_MEMORY, UNKNOWN_FORMAT, MISSING_PASSWORD, BAD_PASSWORD = 10, 11, 14, 22, 24
VOLUME, DATA, VOLUME_WIDE, PASSWORD_WIDE = 0, 1, 3, 4
SPLIT_BEFORE, ENCRYPTED, DIRECTORY = 1, 4, 32
ENCRYPTED_NAMES = 0x80
HARD_LINK, FILE_COPY = 4, 5
LINK_NAME_LENGTH = 1024


def _check(code: int, password: str | None, locked: bool = False) -> None:
    if code == 0:
        return
    if code in (MISSING_PASSWORD, BAD_PASSWORD):
        raise ConversionError("wrong_password" if password else "password_archive")
    if code == NO_MEMORY:
        raise ConversionError("too_large")
    if code == UNKNOWN_FORMAT:
        raise ConversionError("archive_method")
    # La arhivele vechi, o parolă greșită se vede doar prin date stricate.
    raise ConversionError("wrong_password" if password and locked else "bad_archive")


def _modified(header) -> float | None:
    ticks = header.MtimeHigh << 32 | header.MtimeLow
    return ticks / 10_000_000 - 11_644_473_600 if ticks else None


def read(source: Path, password: str | None, out) -> bool:
    """Trimite conținutul spre `out` (Extraction). Întoarce True dacă arhiva avea parolă."""
    opened = RAROpenArchiveDataEx(source, OPEN_EXTRACT)
    handle = RAROpenArchiveEx(opened.value)
    if opened.value.OpenResult != 0 or handle == ffi.NULL:
        _check(opened.value.OpenResult or 1, password)
    output = None
    problem: list[BaseException] = []

    def callback(message, first, second):
        if message == DATA:
            try:
                if output is not None:
                    output.write(bytes(ffi.buffer(ffi.cast("char *", first), second)))
            except BaseException as error:
                # O excepție nu poate trece prin codul C. Îl oprim și o ridicăm după aceea.
                problem.append(error)
                return -1
            return 1
        if message == PASSWORD_WIDE:
            if not password or len(password) >= second:
                return -1
            target = ffi.cast("wchar_t *", first)
            target[0 : len(password) + 1] = password + "\0"
            return 1
        if message in (VOLUME, VOLUME_WIDE):
            return 1 if second == 1 else -1  # 0 înseamnă că volumul următor lipsește
        return 0

    user_data = ffi.new_handle(callback)
    RARSetCallbackPtr(handle, PyUNRARCALLBACKStub, user_data)
    locked = bool(opened.value.Flags & ENCRYPTED_NAMES)
    try:
        while True:
            header = ffi.new("struct RARHeaderDataEx *")
            link = ffi.new(f"wchar_t[{LINK_NAME_LENGTH}]")
            header.RedirName, header.RedirNameSize = link, LINK_NAME_LENGTH
            code = RARReadHeaderEx(handle, header)
            if code == END:
                return locked
            _check(code, password, locked)
            if header.Flags & SPLIT_BEFORE:
                raise ConversionError("bad_archive")  # lipsește primul volum
            name, modified = ffi.string(header.FileNameW), _modified(header)
            action = SKIP
            if header.Flags & DIRECTORY and not header.RedirType:
                out.folder(name)
            elif header.RedirType in (HARD_LINK, FILE_COPY):
                out.copy(ffi.string(link), name, modified)
            elif header.RedirType:
                out.skip()
            else:
                locked = locked or bool(header.Flags & ENCRYPTED)
                output, action = out.file(name, modified), TEST
            code = RARProcessFileW(handle, action, ffi.NULL, ffi.NULL)
            if output is not None:
                output.close()
                output = None
            if problem:
                raise problem[0]
            _check(code, password, locked)
    finally:
        if output is not None:
            output.close()
        RARCloseArchive(handle)
