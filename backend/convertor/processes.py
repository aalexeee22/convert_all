"""Pornirea și oprirea programelor externe, la fel pe Windows, Linux și Mac."""

import os
import signal
import subprocess
import sys
import tempfile
import threading
import time

from .errors import Cancelled, ConversionError

IS_WINDOWS = sys.platform == "win32"
# După atâta timp considerăm că programul s-a blocat.
TIMEOUT_SECONDS = 15 * 60


def system_tool(name: str) -> str:
    """Calea completă a unui program din Windows, ca să nu pornim altul cu același nume."""
    folder = os.environ.get("SystemRoot", r"C:\Windows")
    return os.path.join(folder, "explorer.exe" if name == "explorer" else rf"System32\{name}.exe")


def popen_options() -> dict:
    """Fără fereastră neagră pe Windows; grup propriu de procese în rest, ca să poată fi oprit tot."""
    if IS_WINDOWS:
        return {"creationflags": subprocess.CREATE_NO_WINDOW}
    return {"start_new_session": True}


def kill_tree(pid: int) -> None:
    if IS_WINDOWS:
        subprocess.run(
            [system_tool("taskkill"), "/PID", str(pid), "/T", "/F"], capture_output=True, **popen_options()
        )
        return
    try:
        os.killpg(pid, signal.SIGKILL)
    except (ProcessLookupError, PermissionError):
        pass


def run_program(command: list[str], cancel: threading.Event) -> tuple[int, str]:
    """Așteaptă un program care poate fi oprit. Întoarce codul de ieșire și ce a afișat."""
    with tempfile.TemporaryFile() as log:
        process = subprocess.Popen(
            command, stdin=subprocess.DEVNULL, stdout=log, stderr=log, **popen_options()
        )
        deadline = time.monotonic() + TIMEOUT_SECONDS
        while process.poll() is None:
            if cancel.wait(0.1) or time.monotonic() > deadline:
                kill_tree(process.pid)
                process.wait()
                if cancel.is_set():
                    raise Cancelled
                raise ConversionError("timeout")
        log.seek(0)
        return process.returncode, log.read().decode("utf-8", "replace").strip()
