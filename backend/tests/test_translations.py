"""Fiecare mesaj trimis de Python trebuie să aibă text în toate limbile."""

import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
I18N = (ROOT / "frontend/src/i18n.ts").read_text("utf-8")
LANGUAGES = ["ro", "en", "fr", "it", "tr"]


def texts(language):
    block = re.search(rf"^const {language}\b[^\n]*= \{{\n(.*?)^\}}", I18N, re.M | re.S).group(1)
    return dict(re.findall(r"^  (\w+):\s*\n?\s*'(.*)',$", block, re.M))


def test_same_keys_and_placeholders_everywhere():
    romanian = texts("ro")
    assert len(romanian) > 60
    for language in LANGUAGES[1:]:
        other = texts(language)
        assert other.keys() == romanian.keys()
        for key, text in romanian.items():
            names = re.findall(r"\{\w+\}", text)
            assert sorted(re.findall(r"\{\w+\}", other[key])) == sorted(names), (language, key)
            assert other[key].strip()


def test_python_codes_have_texts():
    code = "".join(p.read_text("utf-8") for p in (ROOT / "backend/convertor").glob("*.py"))
    errors = set(re.findall(r'ConversionError\("(\w+)"', code))
    warnings = set(re.findall(r'"code": "(\w+)"', code))
    romanian = texts("ro")
    assert errors and not [c for c in errors if f"err_{c}" not in romanian]
    assert warnings and not [c for c in warnings if f"warn_{c}" not in romanian]
