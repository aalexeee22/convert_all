"""Ce trebuie să existe pe Windows înainte de a deschide fereastra.

Fereastra are nevoie de .NET Framework și de Microsoft Edge WebView2. Fără ele, pywebview se
oprește cu o eroare de neînțeles sau folosește Internet Explorer, unde interfața nu apare.
"""

import ctypes
import logging
import os
import sys
import webbrowser
from contextlib import suppress
from pathlib import Path

from convertor import settings

if sys.platform == "win32":
    import winreg

DOTNET_4_7_2 = 461808  # prima versiune acceptată de pythonnet
DOTNET_KEY = r"SOFTWARE\Microsoft\NET Framework Setup\NDP\v4\Full"
WEBVIEW_ID = r"Microsoft\EdgeUpdate\Clients\{F3017226-FE2A-4295-8BDF-00C3A9A7E4C5}"

LINKS = {
    "dotnet": "https://dotnet.microsoft.com/download/dotnet-framework/net48",
    "webview": "https://developer.microsoft.com/microsoft-edge/webview2/",
}
NAMES = {"dotnet": "Microsoft .NET Framework 4.8", "webview": "Microsoft Edge WebView2 Runtime"}
MISSING = {
    "ro": "Pe acest calculator lipsește {name}, necesar pentru Convert All.\n\n"
          "Deschideți pagina de descărcare? După instalare, reporniți calculatorul.",
    "en": "This computer does not have {name}, which Convert All requires.\n\n"
          "Open the download page? After installation, restart the computer.",
    "fr": "{name}, nécessaire à Convert All, est absent de cet ordinateur.\n\n"
          "Ouvrir la page de téléchargement ? Après l’installation, redémarrez l’ordinateur.",
    "it": "Su questo computer manca {name}, necessario per Convert All.\n\n"
          "Aprire la pagina di download? Dopo l’installazione, riavviare il computer.",
    "tr": "Bu bilgisayarda Convert All için gerekli olan {name} yok.\n\n"
          "İndirme sayfası açılsın mı? Kurulumdan sonra bilgisayarı yeniden başlatın.",
}
BLOCKED = {
    "ro": "Windows nu permite încărcarea fișierelor aplicației.\n\nCopiați folderul ConvertAll pe "
          "discul calculatorului, de exemplu în Documente, și porniți aplicația de acolo.",
    "en": "Windows does not allow the application files to load.\n\nCopy the ConvertAll folder to "
          "the computer’s own disk, for example to Documents, and start the application from there.",
    "fr": "Windows ne permet pas de charger les fichiers de l’application.\n\nCopiez le dossier "
          "ConvertAll sur le disque de l’ordinateur, par exemple dans Documents, et démarrez "
          "l’application à partir de là.",
    "it": "Windows non permette di caricare i file dell’applicazione.\n\nCopiare la cartella "
          "ConvertAll sul disco del computer, per esempio in Documenti, e avviare l’applicazione da lì.",
    "tr": "Windows, uygulama dosyalarının yüklenmesine izin vermiyor.\n\nConvertAll klasörünü "
          "bilgisayarın kendi diskine, örneğin Belgeler’e kopyalayın ve uygulamayı oradan başlatın.",
}


def _read(root, key: str, name: str):
    with suppress(OSError), winreg.OpenKey(root, key) as opened:
        return winreg.QueryValueEx(opened, name)[0]
    return None


def missing_component() -> str | None:
    release = _read(winreg.HKEY_LOCAL_MACHINE, DOTNET_KEY, "Release")
    if not isinstance(release, int) or release < DOTNET_4_7_2:
        return "dotnet"
    versions = (
        _read(winreg.HKEY_LOCAL_MACHINE, rf"SOFTWARE\WOW6432Node\{WEBVIEW_ID}", "pv"),
        _read(winreg.HKEY_LOCAL_MACHINE, rf"SOFTWARE\{WEBVIEW_ID}", "pv"),
        _read(winreg.HKEY_CURRENT_USER, rf"SOFTWARE\{WEBVIEW_ID}", "pv"),
    )
    return None if any(version not in (None, "", "0.0.0.0") for version in versions) else "webview"


def unblock(folder: Path) -> None:
    """Scoate semnul „descărcat de pe internet” de pe fișierele .NET ale aplicației."""
    for path in folder.rglob("*.dll"):
        if {"pythonnet", "clr_loader", "webview"} & set(path.relative_to(folder).parts):
            with suppress(OSError):  # nu are semnul sau folderul este doar pentru citire
                os.remove(f"{path}:Zone.Identifier")


def loads_dotnet() -> bool:
    if getattr(sys, "frozen", False):
        unblock(Path(sys._MEIPASS))
    try:
        import clr  # noqa: F401
    except Exception:
        logging.exception(".NET nu poate fi încărcat")
        return False
    return True


def _ask(text: str, buttons: int) -> int:
    return ctypes.windll.user32.MessageBoxW(None, text, "Convert All", buttons)


def is_ready() -> bool:
    """Spune dacă fereastra se poate deschide. Dacă nu, explică utilizatorului ce lipsește."""
    language = settings.load().get("language")
    language = language if language in MISSING else "ro"
    if component := missing_component():
        yes_no_warning, yes = 0x04 | 0x30, 6
        if _ask(MISSING[language].format(name=NAMES[component]), yes_no_warning) == yes:
            webbrowser.open(LINKS[component])
        return False
    if not loads_dotnet():
        _ask(BLOCKED[language], 0x10)
        return False
    return True
