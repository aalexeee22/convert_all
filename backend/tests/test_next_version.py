import importlib.util
import subprocess
from pathlib import Path

import pytest

PATH = Path(__file__).resolve().parents[2] / ".github/next_version.py"
spec = importlib.util.spec_from_file_location("next_version", PATH)
module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(module)


@pytest.mark.parametrize("subjects, expected", [
    (["fix: corectez un mesaj"], "v1.2.4"),
    (["am schimbat o culoare"], "v1.2.4"),
    (["feat: adaug formatul EPUB"], "v1.3.0"),
    (["feat(video): adaug GIF", "fix: x"], "v1.3.0"),
    (["major: interfață nouă"], "v2.0.0"),
    (["fix: x", "feat!: alt format de setări"], "v2.0.0"),
    (["docs: README", "test: x", "ci: x", "chore: x"], None),
    (["docs: README", "fix: x"], "v1.2.4"),
    ([], None),
])
def test_next_version(subjects, expected):
    assert module.next_version("v1.2.3", subjects) == expected


def test_from_a_real_repository(tmp_path, monkeypatch, capsys):
    monkeypatch.chdir(tmp_path)

    def git(*args):
        subprocess.run(["git", "-c", "user.name=t", "-c", "user.email=t@t", *args], check=True,
                       capture_output=True)

    def result():
        module.main()
        return capsys.readouterr().out.strip()

    git("init", "-b", "main")
    git("commit", "--allow-empty", "-m", "Prima versiune")
    assert result() == "v1.0.0"
    git("tag", "v1.0.0")
    git("tag", "alt-tag")
    assert result() == ""
    for number in range(1, 11):
        git("commit", "--allow-empty", "-m", "fix: țintă")
        assert result() == f"v1.0.{number}"
        git("tag", f"v1.0.{number}")
    git("commit", "--allow-empty", "-m", "feat: ceva nou")
    assert result() == "v1.1.0"
