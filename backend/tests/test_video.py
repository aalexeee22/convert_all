import subprocess
import threading

import pytest

from convertor import video
from convertor.errors import Cancelled, ConversionError
from convertor.formats import VIDEO_TARGETS

CODECS = {
    "mp4": "h264", "mov": "h264", "mkv": "mpeg4", "webm": "vp9", "avi": "mpeg4", "wmv": "wmv2",
}


def run(source, target, cancel=None):
    dest = source.with_name(f"rezultat.{target}")
    progress = []
    video.convert(source, dest, target, progress.append, lambda w: None,
                  cancel or threading.Event())
    return video.probe(dest), progress


@pytest.mark.parametrize("target", VIDEO_TARGETS)
def test_every_target(make_video, target):
    source = make_video("vechi.avi", "-c:v", "mpeg4", "-c:a", "libmp3lame", seconds=2)
    info, _ = run(source, target)
    assert info.video == CODECS[target]
    assert len(info.audio) == 1
    assert info.duration == pytest.approx(2, abs=0.3)


@pytest.mark.parametrize("name", [
    "a.mp4", "a.mkv", "a.mov", "a.webm", "a.wmv", "a.m4v", "a.flv", "a.mpg", "a.mpeg", "a.3gp",
    "a.ts", "a.m2ts", "a.vob", "a.ogv",
])
def test_every_source(make_video, name):
    extra = ["-ar", "8000", "-ac", "1", "-s", "352x288"] if name.endswith("3gp") else []
    source = make_video(name, *extra)
    target = "avi" if name.endswith("mp4") else "mp4"
    info, _ = run(source, target)
    assert info.video == CODECS[target]
    assert len(info.audio) == 1


def test_odd_size_and_10_bit(make_video):
    source = make_video("a.mkv", "-c:v", "ffv1", "-pix_fmt", "yuv420p10le",
                        size="321x181")
    info, _ = run(source, "mp4")
    assert (info.video, info.pixel_format) == ("h264", "yuv420p")


def test_compatible_file_is_copied():
    info = video.MediaInfo(video="h264", pixel_format="yuv420p", audio=["aac"])
    args, copied = video.build_args(info, "mp4")
    assert copied and args.count("copy") == 2


def test_video_without_sound(make_video):
    info, _ = run(make_video("a.mkv", "-an"), "webm")
    assert info.video == "vp9" and info.audio == []


def test_cancel_stops_quickly(make_video):
    source = make_video("a.avi", seconds=60, size="1280x720")
    cancel = threading.Event()
    threading.Timer(0.5, cancel.set).start()
    with pytest.raises(Cancelled):
        run(source, "webm", cancel)


def test_broken_file(tmp_path):
    source = tmp_path / "stricat.mp4"
    source.write_bytes(b"nu sunt video")
    with pytest.raises(ConversionError, match="no_video"):
        run(source, "mkv")


SRT = "1\n00:00:00,000 --> 00:00:01,000\nSalut, ședință\n"


@pytest.fixture
def subtitled(make_video, tmp_path):
    (tmp_path / "s.srt").write_text(SRT, "utf-8")

    def make(name, codec):
        return make_video(name, "-i", str(tmp_path / "s.srt"), "-map", "0:v", "-map", "1:a",
                          "-map", "2:s", "-c:s", codec)

    return make


@pytest.mark.parametrize("source_codec", ["srt", "ass"])
@pytest.mark.parametrize("target", ["mp4", "mov", "webm"])
def test_text_subtitles_are_kept(subtitled, tmp_path, source_codec, target):
    source = subtitled("a.mkv", source_codec)
    dest = tmp_path / f"x.{target}"
    warnings = []
    video.convert(source, dest, target, lambda n: None, warnings.append, threading.Event())
    assert len(video.probe(dest).subtitles) == 1 and warnings == []
    text = subprocess.run([video.ffmpeg_path(), "-loglevel", "error", "-i", str(dest), "-f", "srt",
                           "-"], capture_output=True).stdout.decode("utf-8")
    assert "Salut, ședință" in text


def test_mp4_subtitles_to_mkv(subtitled, tmp_path):
    dest = tmp_path / "x.mkv"
    video.convert(subtitled("a.mp4", "mov_text"), dest, "mkv", lambda n: None, lambda w: None,
                  threading.Event())
    assert video.probe(dest).subtitles == ["subrip"]


@pytest.mark.parametrize("codec, target", [("dvdsub", "mp4"), ("srt", "avi"), ("srt", "wmv")])
def test_lost_subtitles_are_announced(subtitled, make_video, tmp_path, codec, target):
    if codec == "dvdsub":
        info = video.MediaInfo(video="h264", subtitles=["dvd_subtitle"], subtitle_languages=["ron"])
        assert video.subtitle_args(info, target) == ([], 1)
        assert video.subtitle_args(info, "mkv") == (
            ["-map", "0:s:0", "-c:s:0", "copy", "-metadata:s:s:0", "language=ron"], 0)
        return
    warnings = []
    video.convert(subtitled("a.mkv", codec), tmp_path / f"x.{target}", target, lambda n: None,
                  warnings.append, threading.Event())
    assert warnings == [{"code": "subtitles_lost", "params": {}}]


@pytest.mark.parametrize("clean", [True, False])
@pytest.mark.parametrize("target", ["mp4", "mkv", "avi"])
def test_hidden_data(make_video, tmp_path, target, clean):
    source = make_video(
        "a.mov", "-pix_fmt", "yuv420p", "-metadata", "title=Acasa",
        "-metadata", "location=+44.4268+026.1025/", "-metadata", "creation_time=2026-05-01T10:00:00Z",
        "-metadata:s:a:0", "language=ron", "-movflags", "use_metadata_tags",
    )
    dest = tmp_path / f"x.{target}"
    video.convert(source, dest, target, lambda n: None, lambda w: None, threading.Event(),
                  clean_metadata=clean)
    text = subprocess.run([video.ffmpeg_path(), "-i", str(dest)], capture_output=True).stderr.decode()
    if clean:
        assert "44.4" not in text and "Acasa" not in text and "2026-05" not in text
        assert b"44.4268" not in dest.read_bytes()
    else:
        assert "Acasa" in text
    if target != "avi":
        assert "ron" in text or "rum" in text
