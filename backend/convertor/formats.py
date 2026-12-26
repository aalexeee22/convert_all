"""Ce știe aplicația să convertească. De aici se adaugă formate noi."""

VIDEO_TARGETS = ["mp4", "mkv", "avi", "mov", "webm", "wmv"]
VIDEO_SOURCES = VIDEO_TARGETS + ["m4v", "flv", "mpg", "mpeg", "3gp", "ts", "m2ts", "vob", "ogv"]

DOCUMENT_TARGETS = {
    "docx": ["pdf"],
    "docm": ["pdf"],
    "doc": ["pdf", "docx"],
    "rtf": ["pdf", "docx"],
    "odt": ["pdf", "docx"],
}

MARKDOWN_SOURCES = ["md", "markdown"]
MARKDOWN_TARGETS = ["pdf", "docx", "txt", "html", "rtf", "odt"]


def kind_of(ext: str) -> str | None:
    if ext == "pdf":
        return "pdf"
    if ext in DOCUMENT_TARGETS:
        return "document"
    if ext in MARKDOWN_SOURCES:
        return "markdown"
    if ext in VIDEO_SOURCES:
        return "video"
    return None


def targets_for(ext: str) -> list[str]:
    kind = kind_of(ext)
    if kind == "pdf":
        return ["docx"]
    if kind == "document":
        return DOCUMENT_TARGETS[ext]
    if kind == "markdown":
        return MARKDOWN_TARGETS
    if kind == "video":
        return [t for t in VIDEO_TARGETS if t != ext]
    return []


def all_extensions() -> list[str]:
    return ["pdf", *DOCUMENT_TARGETS, *MARKDOWN_SOURCES, *VIDEO_SOURCES]
