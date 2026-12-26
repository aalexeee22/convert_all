"""Verificările de dinaintea ferestrei, pe Windows. Registrul este imitat, ca testele să meargă oriunde."""

import sys
from types import SimpleNamespace

import pytest

import windows

NET48 = 528040


class Registry:
    HKEY_LOCAL_MACHINE, HKEY_CURRENT_USER = "HKLM", "HKCU"

    def __init__(self, values):
        self.values = values

    def OpenKey(self, root, key):
        if (root, key) not in self.values:
            raise FileNotFoundError(key)
        return Key(self.values[root, key])


class Key(SimpleNamespace):
    def __init__(self, value):
        super().__init__(value=value)

    def __enter__(self):
        return self

    def __exit__(self, *error):
        return False


@pytest.fixture
def computer(monkeypatch):
    """Un calculator cu versiunile date de .NET și WebView2. Întoarce mesajele și paginile deschise."""

    def make(dotnet=NET48, webview="120.0.1.1", root="HKLM", loads=True, answer=6, language="ro"):
        values = {}
        if dotnet:
            values["HKLM", windows.DOTNET_KEY] = dotnet
        if webview is not None:
            node = "WOW6432Node\\" if root == "HKLM" else ""
            values[root, rf"SOFTWARE\{node}{windows.WEBVIEW_ID}"] = webview
        registry = Registry(values)
        registry.QueryValueEx = lambda key, name: (key.value, 1)
        seen = SimpleNamespace(messages=[], pages=[])
        monkeypatch.setattr(windows, "winreg", registry, raising=False)
        monkeypatch.setattr(windows, "loads_dotnet", lambda: loads)
        monkeypatch.setattr(windows, "_ask", lambda text, buttons: seen.messages.append(text) or answer)
        monkeypatch.setattr(windows.webbrowser, "open", seen.pages.append)
        monkeypatch.setattr(windows.settings, "load", lambda: {"language": language})
        return seen

    return make


@pytest.mark.parametrize("root", ["HKLM", "HKCU"])
def test_nothing_is_shown_when_all_is_installed(computer, root):
    seen = computer(root=root)
    assert windows.is_ready() and not seen.messages


@pytest.mark.parametrize("dotnet", [None, 394802, 461310])
def test_old_dotnet(computer, dotnet):
    seen = computer(dotnet=dotnet)
    assert not windows.is_ready()
    assert ".NET Framework 4.8" in seen.messages[0] and seen.pages == [windows.LINKS["dotnet"]]


@pytest.mark.parametrize("version", [None, "", "0.0.0.0"])
def test_missing_webview(computer, version):
    seen = computer(webview=version)
    assert not windows.is_ready()
    assert "WebView2" in seen.messages[0] and seen.pages == [windows.LINKS["webview"]]


def test_page_opens_only_if_accepted(computer):
    seen = computer(dotnet=None, answer=7)
    assert not windows.is_ready() and seen.messages and not seen.pages


def test_blocked_files(computer):
    seen = computer(loads=False)
    assert not windows.is_ready() and seen.messages == [windows.BLOCKED["ro"]]


@pytest.mark.parametrize("language", ["ro", "en", "fr", "it", "tr", None, "xx"])
def test_every_language(computer, language):
    seen = computer(dotnet=None, language=language)
    windows.is_ready()
    expected = windows.MISSING.get(language, windows.MISSING["ro"])
    assert seen.messages == [expected.format(name=windows.NAMES["dotnet"])]
    assert set(windows.MISSING) == set(windows.BLOCKED) == {"ro", "en", "fr", "it", "tr"}


@pytest.mark.skipif(sys.platform != "win32", reason="semnul există doar pe Windows")
def test_unblock(tmp_path):
    for name in ("pythonnet/runtime/a.dll", "altceva/b.dll"):
        path = tmp_path / name
        path.parent.mkdir(parents=True)
        path.write_bytes(b"x")
        with open(f"{path}:Zone.Identifier", "w") as stream:
            stream.write("[ZoneTransfer]\nZoneId=3\n")
    windows.unblock(tmp_path)
    with pytest.raises(OSError):
        open(f"{tmp_path / 'pythonnet/runtime/a.dll'}:Zone.Identifier")
    assert (tmp_path / "pythonnet/runtime/a.dll").read_bytes() == b"x"
    assert open(f"{tmp_path / 'altceva/b.dll'}:Zone.Identifier").read()


@pytest.mark.skipif(sys.platform != "win32", reason=".NET Framework există doar pe Windows")
def test_dotnet_loads():
    assert windows.loads_dotnet()
