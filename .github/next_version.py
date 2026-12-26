"""Calculează următoarea versiune din mesajele de commit.

    major: ... sau tip!: ...        v1.2.3 -> v2.0.0
    feat: ...                       v1.2.3 -> v1.3.0
    docs: test: ci: chore:          fără versiune nouă
    fix: ... sau orice alt mesaj    v1.2.3 -> v1.2.4

Dintre toate commiturile de la ultima versiune contează cea mai mare schimbare.
Afișează versiunea nouă sau nimic, dacă nu este nevoie de una.
"""

import re
import subprocess

FIRST = "v1.0.0"
NO_RELEASE = {"docs", "test", "ci", "chore"}


def git(*args: str) -> str:
    return subprocess.run(
        ["git", *args], check=True, capture_output=True, encoding="utf-8"
    ).stdout.strip()


def level(subject: str) -> int:
    """0 = fără versiune, 1 = mică, 2 = medie, 3 = majoră."""
    match = re.match(r"(\w+)(?:\([^)]*\))?(!?):", subject)
    if not match:
        return 1
    kind = match[1].lower()
    if match[2] or kind == "major":
        return 3
    if kind == "feat":
        return 2
    return 0 if kind in NO_RELEASE else 1


def next_version(current: str, subjects: list[str]) -> str | None:
    change = max(map(level, subjects), default=0)
    major, minor, patch = map(int, current[1:].split("."))
    return {
        0: None,
        1: f"v{major}.{minor}.{patch + 1}",
        2: f"v{major}.{minor + 1}.0",
        3: f"v{major + 1}.0.0",
    }[change]


def main() -> None:
    tags = git("tag", "--merged", "HEAD", "--sort=-v:refname").splitlines()
    current = next((tag for tag in tags if re.fullmatch(r"v\d+\.\d+\.\d+", tag)), None)
    if current is None:
        print(FIRST)
        return
    subjects = git("log", "--no-merges", "--format=%s", f"{current}..HEAD").splitlines()
    print(next_version(current, subjects) or "")


if __name__ == "__main__":
    main()
