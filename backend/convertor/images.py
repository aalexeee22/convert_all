"""Imagini: între formate, în PDF și din PDF. Rulează în procesul separat de conversie."""

import io
from pathlib import Path

import numpy
import pillow_heif
import pymupdf
from PIL import Image, ImageCms, ImageOps, ImageSequence, UnidentifiedImageError

from . import settings
from .errors import ConversionError
from .formats import kind_of

pillow_heif.register_heif_opener()

# Doar formate de imagine. Pillow știe și altele, care pornesc programe externe.
SAFE_INPUT = ["JPEG", "PNG", "WEBP", "BMP", "DIB", "TIFF", "GIF", "HEIF", "AVIF"]
MAX_PIXELS = 250_000_000
Image.MAX_IMAGE_PIXELS = MAX_PIXELS // 2  # Pillow refuză de la dublul acestei valori

FORMATS = {
    "jpg": ("JPEG", {"quality": 92}),
    "png": ("PNG", {}),
    "webp": ("WEBP", {"quality": 90}),
    "bmp": ("BMP", {}),
    "tiff": ("TIFF", {"compression": "tiff_lzw"}),
    "gif": ("GIF", {}),
    "heic": ("HEIF", {"quality": 90}),
    "avif": ("AVIF", {"quality": 80}),
}
TRANSPARENT = {"png", "webp", "tiff", "gif", "heic", "avif"}
WITH_PROFILE = {"jpg", "png", "webp", "tiff", "heic", "avif"}
ANIMATED = {"gif", "webp"}
PAGE_DPI = 200
SLIDE_DPI = 150
A4_LONG_SIDE = 842


def open_image(path: str) -> Image.Image:
    try:
        image = Image.open(path, formats=SAFE_INPUT)
        image.load()
        return image
    except Image.DecompressionBombError:
        raise ConversionError("too_large") from None
    except (UnidentifiedImageError, SyntaxError, ValueError, EOFError):
        raise ConversionError("cannot_open") from None
    except OSError as error:
        if error.errno is None:  # fișier deteriorat, nu o problemă de disc
            raise ConversionError("cannot_open") from None
        raise


def _to_srgb(image: Image.Image) -> Image.Image:
    """Pentru formatele fără profil de culoare, altfel pozele de telefon ies șterse."""
    profile = image.info.get("icc_profile")
    if profile:
        try:
            source = ImageCms.ImageCmsProfile(io.BytesIO(profile))
            image = ImageCms.profileToProfile(
                image, source, ImageCms.createProfile("sRGB"),
                outputMode="RGBA" if image.mode == "RGBA" else "RGB",
            )
        except (ImageCms.PyCMSError, OSError, ValueError):
            pass
        image.info.pop("icc_profile", None)
    return image


def prepare(image: Image.Image, target: str) -> Image.Image:
    """Rotește poza cum trebuie și o aduce la culorile pe care le știe formatul nou."""
    image = ImageOps.exif_transpose(image)
    if image.mode.startswith("I") or image.mode == "F":
        pixels = numpy.asarray(image)
        if image.mode != "F" and target in ("png", "tiff"):
            return image
        # 16 biți pe pixel, aduși la 8.
        pixels = pixels / (257 if image.mode != "F" else 1)
        image = Image.fromarray(pixels.clip(0, 255).astype("uint8"))
    profile = image.info.get("icc_profile")
    if image.mode in ("P", "PA") or "transparency" in image.info:
        image = image.convert("RGBA")
    elif image.mode == "LA":
        image = image.convert("RGBA")
        profile = None  # era un profil pentru alb-negru
    if image.mode not in ("RGB", "RGBA", "L", "CMYK", "LAB"):
        image = image.convert("L" if image.mode == "1" else "RGB")
    if image.mode in ("CMYK", "LAB") or target not in WITH_PROFILE:
        image = _to_srgb(image)
        profile = None
    if image.mode in ("CMYK", "LAB"):
        image = image.convert("RGB")
    if image.mode == "RGBA" and target not in TRANSPARENT:
        background = Image.new("RGB", image.size, "white")
        background.paste(image, mask=image.getchannel("A"))
        image = background
    if profile:
        image.info["icc_profile"] = profile
    return image


def save(image: Image.Image, dest, target: str, clean: bool = True) -> None:
    exif = None if clean else image.getexif()
    image = prepare(image, target)
    name, options = FORMATS[target]
    options = dict(options)
    if target in WITH_PROFILE and image.info.get("icc_profile"):
        options["icc_profile"] = image.info["icc_profile"]
    if exif and target in ("jpg", "png", "webp", "heic", "avif"):
        exif.pop(0x0112, None)  # imaginea este deja rotită
        options["exif"] = exif.tobytes()
    if target == "webp" and max(image.size) > 16383:
        raise ConversionError("image_too_big", target="WEBP")
    if target == "jpg" and max(image.size) > 65535:
        raise ConversionError("image_too_big", target="JPG")
    # O imagine nouă, altfel datele ascunse din fișierul original s-ar scrie singure.
    fresh = Image.new(image.mode, image.size)
    fresh.paste(image)
    fresh.save(dest, format=name, **options)


def _save_animation(image: Image.Image, dest: str, target: str) -> None:
    durations = []

    def frames():
        for frame in ImageSequence.Iterator(image):
            durations.append(frame.info.get("duration", 100) or 100)
            yield frame.convert("RGBA")

    pictures = list(frames())
    options = {"quality": 85} if target == "webp" else {"disposal": 2}
    pictures[0].save(dest, format=FORMATS[target][0], save_all=True, append_images=pictures[1:],
                     duration=durations, loop=image.info.get("loop", 0), **options)


def _save_pages(count: int, page, dest: str, target: str, name: str, on_progress) -> None:
    """O pagină devine un fișier, mai multe devin un folder. TIFF le ține pe toate la un loc."""
    if target == "tiff" and count > 1:
        def others():
            for number in range(1, count):
                on_progress(round(number / count * 100))
                yield prepare(page(number), target)

        prepare(page(0), target).save(dest, format="TIFF", save_all=True, append_images=others(),
                                      compression="tiff_lzw", dpi=(PAGE_DPI, PAGE_DPI))
        return
    if count == 1:
        save(page(0), dest, target)
        return
    folder = Path(dest)
    folder.mkdir()
    for number in range(count):
        on_progress(round(number / count * 100))
        save(page(number), folder / f"{name} - {number + 1:0{len(str(count))}}.{target}", target)


def _page_picture(page, dpi: int) -> Image.Image:
    # Planșele foarte mari ar umple memoria.
    scale = min(dpi / 72, (40_000_000 / max(1, page.rect.width * page.rect.height)) ** 0.5)
    pixmap = page.get_pixmap(matrix=pymupdf.Matrix(scale, scale), alpha=False)
    return Image.frombytes("RGB", (pixmap.width, pixmap.height), pixmap.samples)


def _open_pdf(source: str):
    try:
        document = pymupdf.open(source, filetype="pdf")
    except pymupdf.FileDataError:
        raise ConversionError("cannot_open") from None
    if document.needs_pass:
        raise ConversionError("password_pdf")
    if not document.is_pdf or len(document) == 0:
        raise ConversionError("cannot_open")
    return document


def from_pdf(source: str, dest: str, target: str, on_progress) -> None:
    document = _open_pdf(source)
    _save_pages(len(document), lambda number: _page_picture(document[number], PAGE_DPI),
                dest, target, Path(source).stem[:80], on_progress)


def pdf_to_slides(source: str, dest: str, on_progress) -> None:
    """Fiecare pagină devine un slide cu imaginea ei, ca să arate exact ca în PDF."""
    from pptx import Presentation
    from pptx.util import Pt

    document = _open_pdf(source)
    slides = Presentation()
    slides.core_properties.author = ""
    # PowerPoint acceptă între 1 și 56 de inci.
    first = document[0].rect
    scale = min(4000 / max(first.width, first.height), max(1, 72 / min(first.width, first.height)))
    width, height = first.width * scale, first.height * scale
    slides.slide_width, slides.slide_height = Pt(width), Pt(height)
    for number, page in enumerate(document):
        on_progress(round(number / len(document) * 100))
        data = io.BytesIO()
        save(_page_picture(page, SLIDE_DPI), data, "jpg")
        fit = min(width / page.rect.width, height / page.rect.height)
        size = page.rect.width * fit, page.rect.height * fit
        slide = slides.slides.add_slide(slides.slide_layouts[6])
        slide.shapes.add_picture(data, Pt((width - size[0]) / 2), Pt((height - size[1]) / 2),
                                 Pt(size[0]), Pt(size[1]))
    slides.save(dest)


def to_pdf(sources: list[str], dest: str, on_progress) -> None:
    document = pymupdf.open()
    for number, source in enumerate(sources):
        on_progress(round(number / len(sources) * 100))
        image = open_image(source)
        # Un TIFF scanat poate avea mai multe pagini; dintr-o animație intră doar prima imagine.
        count = getattr(image, "n_frames", 1) if image.format == "TIFF" else 1
        lossless = image.format in ("PNG", "BMP", "GIF", "TIFF")
        for frame in range(count):
            if frame:
                image.seek(frame)
            picture = _to_srgb(prepare(image, "bmp"))
            data = io.BytesIO()
            save(picture, data, "png" if lossless else "jpg")
            scale = A4_LONG_SIDE / max(picture.size)
            page = document.new_page(width=max(3, picture.width * scale),
                                     height=max(3, picture.height * scale))
            page.insert_image(page.rect, stream=data.getvalue(), keep_proportion=False)
    document.save(dest, deflate=True)


def convert(source: str | list[str], dest: str, target: str, on_progress, on_warning) -> None:
    if isinstance(source, list):
        to_pdf(source, dest, on_progress)
        return
    if kind_of(Path(source).suffix[1:].lower()) == "pdf":
        if target == "pptx":
            pdf_to_slides(source, dest, on_progress)
        else:
            from_pdf(source, dest, target, on_progress)
        return
    if target == "pdf":
        to_pdf([source], dest, on_progress)
        return

    image = open_image(source)
    frames = getattr(image, "n_frames", 1)
    if frames > 1 and image.format == "TIFF":
        def page(number: int) -> Image.Image:
            image.seek(number)
            return image.copy()

        _save_pages(frames, page, dest, target, Path(source).stem[:80], on_progress)
        return
    if frames > 1 and image.format in ("GIF", "WEBP"):
        if target in ANIMATED:
            _save_animation(image, dest, target)
            return
        on_warning({"code": "first_frame", "params": {}})
        image.seek(0)
    save(image, dest, target, clean=settings.load()["clean_metadata"])
