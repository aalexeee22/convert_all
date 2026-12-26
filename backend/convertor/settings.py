"""Preferințele utilizatorului, păstrate într-un fișier JSON."""

import json
import os
import sys
from pathlib import Path


def settings_path() -> Path:
    if sys.platform == "win32":
        base = Path(os.environ.get("APPDATA") or Path.home())
    elif sys.platform == "darwin":
        base = Path.home() / "Library/Application Support"
    else:
        base = Path(os.environ.get("XDG_CONFIG_HOME") or Path.home() / ".config")
    return base / "ConvertAll" / "settings.json"


DEFAULTS = {"language": "ro", "clean_metadata": True}


def load() -> dict:
    """Preferințele salvate. Ce lipsește sau este greșit ia valoarea implicită."""
    try:
        data = json.loads(settings_path().read_text("utf-8"))
    except (OSError, ValueError):
        data = {}
    if not isinstance(data, dict):
        data = {}
    return {
        name: data[name] if isinstance(data.get(name), type(default)) else default
        for name, default in DEFAULTS.items()
    }


def save(changes: dict) -> None:
    data = {**load(), **changes}
    path = settings_path()
    try:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(data), "utf-8")
    except OSError:
        pass  # aplicația merge și fără preferințe salvate
