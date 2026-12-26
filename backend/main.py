"""Pornește aplicația: python main.py (sau python main.py --dev, cu Vite pornit)."""

import multiprocessing
import sys
from pathlib import Path

import webview
from webview.dom import DOMEventHandler

from convertor.api import Api

APP_NAME = "Convert All"
DEV_URL = "http://localhost:5173"


def interface_path() -> Path:
    if getattr(sys, "frozen", False):
        return Path(sys._MEIPASS) / "interfata" / "index.html"
    return Path(__file__).resolve().parent.parent / "frontend" / "dist" / "index.html"


def main() -> None:
    dev = "--dev" in sys.argv
    page = interface_path()
    if not dev and not page.is_file():
        sys.exit("Interfata nu este construita. Ruleaza porneste.bat sau: cd frontend && npm install && npm run build")

    api = Api()
    window = webview.create_window(
        APP_NAME, DEV_URL if dev else str(page), js_api=api,
        width=960, height=720, min_size=(640, 520), background_color="#f5f7fb",
    )
    api._attach(window)

    def listen_for_drops():
        # Calea completă a fișierelor trase în fereastră este disponibilă doar din Python.
        window.dom.document.events.drop += DOMEventHandler(api._on_drop, prevent_default=True)

    window.events.loaded += listen_for_drops
    webview.start(debug=dev)
    api._jobs.shutdown()


if __name__ == "__main__":
    multiprocessing.freeze_support()
    main()
