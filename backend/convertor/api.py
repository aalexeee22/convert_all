"""Legătura dintre interfață și conversii. Metodele publice pot fi apelate din React."""

import json
import os
import subprocess
import sys
from pathlib import Path

import webview

from . import documents, settings
from .formats import all_extensions, kind_of, split_name, targets_for
from .jobs import JobQueue
from .processes import system_tool


def describe(path: str) -> dict:
    file = Path(path)
    ext = split_name(file.name)[1]
    return {
        "path": str(file),
        "name": file.name,
        "folder": str(file.parent),
        "ext": ext,
        "size": file.stat().st_size,
        "kind": kind_of(ext),
        "targets": targets_for(ext),
    }


class Api:
    def __init__(self):
        # Numele cu _ nu sunt vizibile din interfață.
        self._window = None
        self._engines = documents.installed_engines()
        self._jobs = JobQueue(self._send_job, self._engines)

    def _attach(self, window) -> None:
        self._window = window

    def _send(self, name: str, data) -> None:
        if self._window:
            self._window.run_js(
                f"window.dispatchEvent(new CustomEvent({json.dumps(name)}, {{detail: {json.dumps(data)}}}))"
            )

    def _send_job(self, data: dict) -> None:
        self._send("convertall:job", data)

    def _on_drop(self, event: dict) -> None:
        dropped = event.get("dataTransfer", {}).get("files", [])
        paths = [file.get("pywebviewFullPath") for file in dropped]
        files = [describe(path) for path in paths if path and os.path.isfile(path)]
        self._send("convertall:files", {"files": files, "skipped": len(dropped) - len(files)})

    def get_info(self) -> dict:
        return {"engines": self._engines, **settings.load()}

    def set_language(self, language: str) -> None:
        settings.save({"language": language})

    def set_clean_metadata(self, clean: bool) -> None:
        settings.save({"clean_metadata": clean})

    def pick_files(self, supported_label: str, all_label: str) -> list[dict]:
        # Fereastra de alegere nu acceptă extensii duble, de exemplu tar.gz.
        endings = dict.fromkeys(ext.rpartition(".")[2] for ext in all_extensions())
        patterns = ";".join(f"*.{ext}" for ext in endings)
        paths = self._window.create_file_dialog(
            webview.FileDialog.OPEN, allow_multiple=True,
            file_types=(f"{supported_label} ({patterns})", f"{all_label} (*.*)"),
        )
        return [describe(path) for path in paths or []]

    def pick_folder(self) -> str | None:
        paths = self._window.create_file_dialog(webview.FileDialog.FOLDER)
        return paths[0] if paths else None

    def convert(self, job_id: str, path: str, target: str, folder: str | None = None,
                password: str | None = None, force: bool = False) -> None:
        self._jobs.add(job_id, path, target, folder, password, force)

    def merge_images(self, job_id: str, paths: list[str], name: str, folder: str | None = None) -> None:
        if paths:
            self._jobs.merge(job_id, [str(path) for path in paths], str(name), folder)

    def pack(self, job_id: str, paths: list[str], target: str, name: str, folder: str | None = None) -> None:
        if paths:
            self._jobs.merge(job_id, [str(path) for path in paths], str(name), folder, target)

    def cancel(self, job_id: str) -> None:
        self._jobs.cancel(job_id)

    def open_result(self, path: str) -> bool:
        return self._launch(path, reveal=False)

    def reveal_result(self, path: str) -> bool:
        return self._launch(path, reveal=True)

    def _launch(self, path: str, reveal: bool) -> bool:
        # Deschidem doar fișiere create de aplicație.
        if path not in self._jobs.outputs or not os.path.exists(path):
            return False
        if sys.platform == "win32":
            if reveal:
                subprocess.Popen(f'"{system_tool("explorer")}" /select,"{path}"')
            else:
                os.startfile(path)
        elif sys.platform == "darwin":
            subprocess.Popen(["open", "-R", path] if reveal else ["open", path])
        else:
            subprocess.Popen(["xdg-open", os.path.dirname(path) if reveal else path])
        return True
