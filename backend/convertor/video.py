"""Conversii video cu FFmpeg, inclus prin pachetul imageio-ffmpeg."""

import re
import subprocess
import threading
from collections import deque
from dataclasses import dataclass, field
from pathlib import Path

import imageio_ffmpeg

from .errors import Cancelled, ConversionError, storage_problem
from .processes import kill_tree, popen_options

# Codecurile care pot fi copiate direct (rapid, fără pierderi) în fiecare format.
# None înseamnă orice codec.
COPY_VIDEO = {"mp4": {"h264"}, "mov": {"h264"}, "mkv": None, "webm": {"vp8", "vp9", "av1"}}
COPY_AUDIO = {"mp4": {"aac", "mp3"}, "mov": {"aac", "mp3"}, "mkv": None, "webm": {"opus", "vorbis"}}

H264 = ["-c:v", "libx264", "-preset", "veryfast", "-crf", "20", "-pix_fmt", "yuv420p"]
AAC = ["-c:a", "aac", "-b:a", "192k"]
ENCODE_VIDEO = {
    "mp4": H264,
    "mov": H264,
    "mkv": H264,
    "webm": ["-c:v", "libvpx-vp9", "-crf", "32", "-b:v", "0", "-deadline", "realtime",
             "-cpu-used", "5", "-row-mt", "1", "-pix_fmt", "yuv420p"],
    "avi": ["-c:v", "mpeg4", "-vtag", "xvid", "-q:v", "3", "-pix_fmt", "yuv420p"],
    "wmv": ["-c:v", "wmv2", "-q:v", "3", "-pix_fmt", "yuv420p"],
}
ENCODE_AUDIO = {
    "mp4": AAC,
    "mov": AAC,
    "mkv": AAC,
    "webm": ["-c:a", "libopus", "-b:a", "128k", "-ac", "2"],
    "avi": ["-c:a", "libmp3lame", "-b:a", "192k", "-ac", "2"],
    "wmv": ["-c:a", "wmav2", "-b:a", "192k", "-ac", "2"],
}
# Doar formate video, audio și GIF adevărate. Listele de redare ar putea include alte fișiere de pe calculator.
SAFE_INPUT = [
    "-protocol_whitelist", "file",
    "-format_whitelist",
    "mov,mp4,m4a,3gp,3g2,mj2,matroska,webm,avi,asf,flv,mpeg,mpegts,mpegvideo,m4v,h264,hevc,vc1,ogg,"
    "gif,mp3,wav,w64,flac,aac,aiff",
]
# Codecurile audio care se copiază fără pierderi și cum se recodează restul.
COPY_SOUND = {"mp3": "mp3", "m4a": "aac", "flac": "flac", "ogg": "vorbis", "opus": "opus", "wma": "wmav2"}
ENCODE_SOUND = {
    "mp3": ["-c:a", "libmp3lame", "-b:a", "256k", "-ac", "2"],
    "wav": ["-c:a", "pcm_s16le"],
    "m4a": ["-c:a", "aac", "-b:a", "256k", "-ac", "2"],
    "flac": ["-c:a", "flac"],
    "ogg": ["-c:a", "libvorbis", "-q:a", "6", "-ac", "2"],
    "opus": ["-c:a", "libopus", "-b:a", "160k", "-ac", "2"],
    "wma": ["-c:a", "wmav2", "-b:a", "192k", "-ac", "2", "-ar", "44100"],
}
WITH_COVER = ("mp3", "m4a", "flac")
GIF_SECONDS = 30
GIF_FILTER = (
    "fps=12,scale='min(480,iw)':'min(480,ih)':force_original_aspect_ratio=decrease:flags=lanczos,"
    "split[a][b];[a]palettegen[p];[b][p]paletteuse"
)
# Subtitrările text pot fi transformate, cele făcute din imagini încap doar în MKV.
TEXT_SUBTITLES = {"subrip", "srt", "ass", "ssa", "mov_text", "webvtt", "text"}
SUBTITLE_CODEC = {"mp4": "mov_text", "mov": "mov_text", "webm": "webvtt", "mkv": "copy"}
# Multe codecuri cer dimensiuni pare.
EVEN_SIZE = ["-vf", "scale=trunc(iw/2)*2:trunc(ih/2)*2"]


@dataclass
class MediaInfo:
    duration: float | None = None
    video: str | None = None
    pixel_format: str | None = None
    cover: bool = False
    audio: list[str] = field(default_factory=list)
    subtitles: list[str] = field(default_factory=list)
    audio_languages: list[str] = field(default_factory=list)
    subtitle_languages: list[str] = field(default_factory=list)


def ffmpeg_path() -> str:
    return imageio_ffmpeg.get_ffmpeg_exe()


def parse_info(text: str) -> MediaInfo:
    info = MediaInfo()
    match = re.search(r"Duration: (\d+):(\d+):(\d+(?:\.\d+)?)", text)
    if match:
        hours, minutes, seconds = match.groups()
        info.duration = int(hours) * 3600 + int(minutes) * 60 + float(seconds)
    for line in text.splitlines():
        match = re.search(r"Stream #\d+:\d+(?:\[\w+\])?(?:\((\w+)\))?.*?: (Video|Audio|Subtitle): (\w+)(.*)", line)
        if not match:
            continue
        language, kind, codec, rest = match.groups()
        if kind == "Audio":
            info.audio.append(codec)
            info.audio_languages.append(language or "und")
        elif kind == "Subtitle":
            info.subtitles.append(codec)
            info.subtitle_languages.append(language or "und")
        elif "(attached pic)" in rest:
            info.cover = True
        elif info.video is None:
            info.video = codec
            pixel = re.search(r", ((?:yuv|yuvj|rgb|bgr|gray|nv|gbr|pal)\w*)", rest)
            info.pixel_format = pixel.group(1) if pixel else None
    return info


def probe(source: Path) -> MediaInfo:
    result = subprocess.run(
        [ffmpeg_path(), "-hide_banner", *SAFE_INPUT, "-i", str(source)],
        capture_output=True, stdin=subprocess.DEVNULL, **popen_options(),
    )
    return parse_info(result.stderr.decode("utf-8", "replace"))


def build_args(info: MediaInfo, target: str, allow_copy: bool = True) -> tuple[list[str], bool]:
    """Întoarce argumentele FFmpeg și dacă ceva este copiat fără recodare."""
    video_codecs = COPY_VIDEO.get(target, set())
    copy_video = allow_copy and (video_codecs is None or info.video in video_codecs)
    if copy_video and target in ("mp4", "mov"):
        # H.264 pe 10 biți nu este redat de multe playere.
        copy_video = info.pixel_format in ("yuv420p", "yuvj420p")
    audio_codecs = COPY_AUDIO.get(target, set())
    copy_audio = allow_copy and (audio_codecs is None or all(a in audio_codecs for a in info.audio))

    args = ["-map", "0:V:0", "-map", "0:a?"]
    args += ["-c:v", "copy"] if copy_video else [*ENCODE_VIDEO[target], *EVEN_SIZE]
    if info.audio:
        args += ["-c:a", "copy"] if copy_audio else ENCODE_AUDIO[target]
    if target in ("mp4", "mov"):
        args += ["-movflags", "+faststart"]
    return args, copy_video or (copy_audio and bool(info.audio))


def subtitle_args(info: MediaInfo, target: str) -> tuple[list[str], int]:
    """Argumentele pentru subtitrări și câte dintre ele nu încap în formatul ales."""
    args, kept = [], 0
    for index, codec in enumerate(info.subtitles):
        if target not in SUBTITLE_CODEC or (target != "mkv" and codec not in TEXT_SUBTITLES):
            continue
        chosen = "srt" if target == "mkv" and codec == "mov_text" else SUBTITLE_CODEC[target]
        args += ["-map", f"0:s:{index}", f"-c:s:{kept}", chosen,
                 f"-metadata:s:s:{kept}", f"language={info.subtitle_languages[index]}"]
        kept += 1
    return args, len(info.subtitles) - kept


def metadata_args(info: MediaInfo, clean: bool) -> list[str]:
    """Titlul, data și locația filmării se pot șterge. Limba pistelor rămâne."""
    if not clean:
        return []
    args = ["-map_metadata", "-1"]
    for index, language in enumerate(info.audio_languages):
        args += [f"-metadata:s:a:{index}", f"language={language}"]
    return args


def _run(source: Path, dest: Path, args: list[str], duration: float | None,
         on_progress, cancel: threading.Event) -> tuple[int, str]:
    command = [ffmpeg_path(), "-hide_banner", "-nostdin", "-y", "-loglevel", "error",
               *SAFE_INPUT, "-i", str(source), *args, "-progress", "pipe:1", "-nostats", str(dest)]
    process = subprocess.Popen(command, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE,
                               stderr=subprocess.PIPE, **popen_options())
    errors: deque[str] = deque(maxlen=20)

    def read_errors():
        for raw in process.stderr:
            errors.append(raw.decode("utf-8", "replace").strip())

    def watch_cancel():
        while process.poll() is None:
            if cancel.wait(0.2):
                kill_tree(process.pid)
                return

    reader = threading.Thread(target=read_errors, daemon=True)
    reader.start()
    threading.Thread(target=watch_cancel, daemon=True).start()
    for raw in process.stdout:
        key, _, value = raw.decode("ascii", "replace").strip().partition("=")
        if key == "out_time_us" and duration and value.lstrip("-").isdigit():
            on_progress(max(0, min(99, round(int(value) / 1_000_000 / duration * 100))))
    code = process.wait()
    reader.join(2)
    if cancel.is_set():
        raise Cancelled
    return code, "\n".join(errors)


def _explain(details: str) -> ConversionError:
    return storage_problem(details) or ConversionError("video_failed", detail=details.splitlines()[-1] if details else "")


def convert(source: Path, dest: Path, target: str, on_progress, on_warning,
            cancel: threading.Event, clean_metadata: bool = True) -> None:
    info = probe(source)
    if info.video is None:
        raise ConversionError("no_video")
    subtitles, lost = subtitle_args(info, target)
    # Întâi cu tot ce se poate copia, apoi recodat, apoi fără subtitrări, dacă ele sunt stricate.
    attempts = [(True, subtitles)]
    if build_args(info, target)[1]:
        attempts.append((False, subtitles))
    if subtitles:
        attempts.append((False, []))
    for allow_copy, chosen in attempts:
        args = [*build_args(info, target, allow_copy)[0], *chosen, *metadata_args(info, clean_metadata)]
        code, details = _run(source, dest, args, info.duration, on_progress, cancel)
        if code == 0:
            if lost or chosen != subtitles:
                on_warning({"code": "subtitles_lost", "params": {}})
            return
        problem = _explain(details)
        if problem.code != "video_failed":
            break
    raise problem


def to_gif(source: Path, dest: Path, on_progress, on_warning, cancel: threading.Event) -> None:
    """GIF-urile lungi ar fi uriașe, deci intră doar primele secunde."""
    info = probe(source)
    if info.video is None:
        raise ConversionError("no_video")
    duration = min(info.duration or GIF_SECONDS, GIF_SECONDS)
    args = ["-map", "0:V:0", "-t", str(GIF_SECONDS), "-vf", GIF_FILTER, "-loop", "0"]
    code, details = _run(source, dest, args, duration, on_progress, cancel)
    if code != 0:
        raise _explain(details)
    if info.duration and info.duration > GIF_SECONDS + 0.5:
        on_warning({"code": "gif_shortened", "params": {"seconds": GIF_SECONDS}})


def extract_audio(source: Path, dest: Path, target: str, on_progress, cancel: threading.Event,
                  clean_metadata: bool = True) -> None:
    """Prima pistă audio. Melodiile își păstrează titlul, artistul și coperta."""
    info = probe(source)
    if not info.audio:
        raise ConversionError("no_audio")
    sound = ["-map", "0:a:0"]
    encode = ENCODE_SOUND[target]
    attempts = [[*sound, *encode]]
    if info.audio[0] == COPY_SOUND.get(target):
        attempts.insert(0, [*sound, "-c:a", "copy"])
    if info.video is None and info.cover and target in WITH_COVER:
        cover = ["-map", "0:v:0", "-c:v", "copy", "-disposition:v:0", "attached_pic"]
        attempts = [[*args, *cover] for args in attempts] + attempts[-1:]
    if info.video and clean_metadata:
        attempts = [[*args, "-map_metadata", "-1"] for args in attempts]
    for args in attempts:
        code, details = _run(source, dest, args, info.duration, on_progress, cancel)
        if code == 0:
            return
        problem = _explain(details)
        if problem.code != "video_failed":
            break
    raise problem
