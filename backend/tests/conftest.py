import subprocess
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from convertor import video  # noqa: E402


def windows_names(names: list[str]) -> list[str]:
    """Pe Windows, scoate numele pe care sistemul nu le permite."""
    if sys.platform != "win32":
        return names
    return [name for name in names if not set(name) & set('<>:"/\\|?*\n') and len(name) < 200]


@pytest.fixture
def make_video(tmp_path):
    def make(name: str, *codec_args: str, seconds: int = 1, size: str = "320x180") -> Path:
        path = tmp_path / name
        subprocess.run(
            [video.ffmpeg_path(), "-y", "-loglevel", "error",
             "-f", "lavfi", "-i", f"testsrc=duration={seconds}:size={size}:rate=25",
             "-f", "lavfi", "-i", f"sine=duration={seconds}",
             *codec_args, str(path)],
            check=True,
        )
        return path

    return make


@pytest.fixture
def docx_file(tmp_path):
    from docx import Document

    document = Document()
    document.add_heading("Raport", 1)
    document.add_paragraph("Text cu diacritice: ăâîșț ĂÂÎȘȚ")
    table = document.add_table(rows=1, cols=2, style="Table Grid")
    table.cell(0, 0).text = "Mere"
    table.cell(0, 1).text = "25 lei"
    path = tmp_path / "raport țintă.docx"
    document.save(path)
    return path
