"""Ce știe aplicația să convertească. De aici se adaugă formate noi."""

from pathlib import PurePath

VIDEO_TARGETS = ["mp4", "mkv", "avi", "mov", "webm", "wmv"]
AUDIO_TARGETS = ["mp3", "wav", "m4a", "flac", "ogg", "opus", "wma"]
IMAGE_TARGETS = ["jpg", "png", "webp", "bmp", "tiff", "gif", "heic", "avif"]
# Documente cu text, de la cele mai folosite la cele mai rare.
TEXT_TARGETS = ["docx", "doc", "odt", "rtf", "txt", "html", "md", "epub"]
TABLE_TARGETS = ["xlsx", "csv"]
ARCHIVE_TARGETS = ["zip", "7z", "tar", "tar.gz"]
FOLDER = "folder"  # dezarhivarea
DOUBLE_EXTENSIONS = ("tar.gz", "tar.bz2", "tar.xz")

SOURCES = {
    "pdf": ["pdf"],
    "document": ["docx", "docm", "doc", "rtf", "odt"],
    "text": ["md", "markdown", "txt", "html", "htm", "epub"],
    "sheet": ["xlsx", "xlsm", "xls", "ods", "csv"],
    "slides": ["pptx", "pptm", "ppt", "odp"],
    "image": ["jpg", "jpeg", "jfif", "png", "webp", "bmp", "tif", "tiff", "gif", "heic", "heif", "avif"],
    "audio": [*AUDIO_TARGETS, "aac", "oga", "aiff", "aif", "mka"],
    "video": [*VIDEO_TARGETS, "m4v", "flv", "mpg", "mpeg", "3gp", "ts", "m2ts", "vob", "ogv"],
    "archive": ["zip", "7z", "rar", "tar", *DOUBLE_EXTENSIONS, "tgz", "tbz2", "txz"],
}
TARGETS = {
    "pdf": [*TEXT_TARGETS, *TABLE_TARGETS, "pptx", "jpg", "png", "webp", "tiff"],
    "document": ["pdf", *TEXT_TARGETS, *TABLE_TARGETS, "pptx", "jpg", "png"],
    "text": ["pdf", *TEXT_TARGETS, *TABLE_TARGETS, "pptx", "jpg", "png"],
    "sheet": ["pdf", "xlsx", "xls", "ods", "csv", *TEXT_TARGETS, "jpg", "png"],
    "slides": ["pdf", "pptx", "ppt", "odp", *TEXT_TARGETS, "jpg", "png"],
    "image": [*IMAGE_TARGETS, "pdf", *TEXT_TARGETS, *TABLE_TARGETS, "pptx"],
    "audio": AUDIO_TARGETS,
    "video": [*VIDEO_TARGETS, "gif", *AUDIO_TARGETS],
    "archive": [FOLDER, *ARCHIVE_TARGETS],
}
# Același format, cu altă extensie.
ALIASES = {
    "jpeg": "jpg", "jfif": "jpg", "tif": "tiff", "heif": "heic", "htm": "html", "markdown": "md",
    "oga": "ogg", "tgz": "tar.gz",
}
KINDS = {ext: kind for kind, extensions in SOURCES.items() for ext in extensions}


def split_name(name: str) -> tuple[str, str]:
    """Numele fără extensie și extensia: „poze.tar.gz” devine („poze”, „tar.gz”)."""
    for ext in DOUBLE_EXTENSIONS:
        if name.lower().endswith(f".{ext}") and len(name) > len(ext) + 1:
            return name[: -len(ext) - 1], ext
    path = PurePath(name)
    return path.stem, path.suffix[1:].lower()


def kind_of(ext: str) -> str | None:
    return KINDS.get(ext)


def targets_for(ext: str) -> list[str]:
    targets = TARGETS.get(kind_of(ext), [])
    if ext == "gif":
        targets = [*targets, *VIDEO_TARGETS]
    if ext == "csv":
        targets = ["xlsx", *(target for target in targets if target != "xlsx")]
    return [target for target in targets if target != ALIASES.get(ext, ext)]


def all_extensions() -> list[str]:
    return list(KINDS)
