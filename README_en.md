# Convert All

[Română](README_ro.md) · **English** · [Français](README_fr.md) · [Italiano](README_it.md) · [Türkçe](README_tr.md)

A desktop application that converts files without internet. Drop a file into the window, and the application reads its extension and shows the possible formats.

| From | To |
|---|---|
| PDF | documents, tables, PPTX, images (JPG, PNG, WEBP, TIFF) |
| Documents: DOCX, DOCM, DOC, RTF, ODT, MD, TXT, HTML, EPUB | each other, PDF, tables, PPTX, JPG, PNG |
| Tables: XLSX, XLSM, XLS, ODS, CSV | each other, PDF, documents, JPG, PNG |
| Presentations: PPTX, PPTM, PPT, ODP | each other, PDF, documents, JPG, PNG |
| Images: JPG, PNG, WEBP, BMP, TIFF, GIF, HEIC, AVIF | each other, PDF, documents, tables, PPTX; GIF also to video |
| Audio: MP3, WAV, M4A, FLAC, OGG, OPUS, WMA, AAC, AIFF, MKA | MP3, WAV, M4A, FLAC, OGG, OPUS, WMA |
| Video: MP4, MKV, AVI, MOV, WEBM, WMV, M4V, FLV, MPG, 3GP, TS, VOB and more | MP4, MKV, AVI, MOV, WEBM, WMV, GIF and audio |
| Archives: ZIP, 7Z, RAR, TAR, TAR.GZ, TAR.BZ2, TAR.XZ | extraction to a folder, ZIP, 7Z, TAR, TAR.GZ |

DOC, XLS, PPT, ODS and ODP, as well as PowerPoint to PDF, require Microsoft Office, LibreOffice or WPS. Everything else works without them. The exact list is in `backend/convertor/formats.py`.

The user manual is in [user_manual.md](user_manual.md), in Romanian.

## Running on Windows

Python 3.11 or newer and Node.js 22.12 or newer are required. Internet is needed only to install the packages.

- **`start.bat`** starts the application from source. It is useful during development.
- **`build.bat`** builds the final application in `dist\ConvertAll` and places its icon on the desktop.

For another computer, copy the whole `dist\ConvertAll` folder and open `Create desktop shortcut.bat` there. That computer does not need Python or Node.js.

**Requirements:** 64-bit Windows 10 version 1709 or newer, [.NET Framework 4.7.2](https://dotnet.microsoft.com/download/dotnet-framework/net48) or newer and [Microsoft Edge WebView2](https://developer.microsoft.com/microsoft-edge/webview2/). Windows 11 includes all of them. On an old Windows 10, the application says at startup what is missing and opens the download page.

The application is not digitally signed, so Windows may show a warning on first start: “More info”, then “Run anyway”.

## Running on Linux and Mac

`./build.sh` builds the package for the system it runs on. The Mac package must be built on a Mac. The application has not been tested on Mac, where it looks only for LibreOffice, not Word.

## How it works

```
Interface (React, TypeScript, Ant Design)
        |  pywebview: the window and the link between the two
Python: the conversion queue
        |
        +-- audio, video, GIF ..... FFmpeg
        +-- images ................ Pillow, pillow-heif
        +-- PDF to Word ........... pdf2docx
        +-- text from images ...... Tesseract, from PyMuPDF
        +-- Excel, CSV ............ openpyxl
        +-- archives .............. zipfile, py7zr, tarfile, unrar
        +-- text and documents .... Pandoc
        +-- Office files .......... Microsoft Office > LibreOffice > WPS > dxpdf
```

1. A file is dropped into the window. Python receives its path and sends the extension, size and possible formats to the interface.
2. After “Convert”, the conversion enters the queue. Files are processed one at a time.
3. The result is written to a temporary file and gets its final name only if everything succeeded. Existing files are not overwritten.
4. Python sends the progress and the result back to the interface.

**Conversions in several steps:** `router.py` chooses the route. For example, a photo reaches Excel through PDF, then Word. This makes it easy to connect a new format to all the others.

**Office files:** at startup, the application looks for the installed programs and tries them in the order above. If one fails, it moves on to the next and shows a warning. dxpdf handles only DOCX to PDF. Without Office, Pandoc produces simpler ODT and RTF files.

**Separate process:** apart from FFmpeg, Pandoc and LibreOffice, which are standalone programs, conversions run in a separate process. They can be stopped at any time, and a damaged document does not close the application. Office programs that are already open are not closed.

**Markdown and HTML:** images on the computer are included in the document, while images on the internet become links, so the application does not connect anywhere. Scripts are removed.

**Several pages or sheets:** when a result has several files, for example PDF to JPG, they are placed in a folder. TIFF keeps all pages in one file.

**Text from images (OCR):** pages without text are read automatically, in the application language and in English. The data for the 5 languages is in `convertor/tessdata`, comes from the [tessdata_fast](https://github.com/tesseract-ocr/tessdata_fast) project and takes 15 MB.

**Video:** if the video already has a suitable internal format, it is only repackaged, quickly and without loss. Otherwise it is re-encoded. Subtitles are kept where the format allows. Location, date and title are removed by default from videos and photos, and a checkbox in the application keeps them.

**Archives:** RAR can only be read, because the format is proprietary. The password is requested in the application, and new archives have no password. Paths that leave the folder and links are skipped, and names not allowed on Windows are changed. An archive that exceeds 1 GB and expands more than 200 times, or has over 200,000 entries, requires confirmation. What counts is the data actually written, not what the archive declares, and 300 MB always stay free on the disk. On Windows, extracted files keep the “downloaded from the internet” mark.

**PDF to Word:** pdf2docx does the conversion, and `pdf.py` repairs what it does not handle: lists, links, tables without lines, headers, footers and headings.

## Structure

```
convert_all/
  start.bat, build.bat, build.sh
  backend/
    main.py              starts the window
    convertor/
      formats.py         what can be converted to what
      api.py             the functions called by the interface
      jobs.py            the conversion queue
      router.py          the steps of each conversion
      documents.py       chooses and starts the engine for each step
      worker.py          the separate process: Office, dxpdf and the modules below
      pdf.py             PDF to DOCX
      ocr.py             text from scanned pages; the data is in tessdata/
      images.py          images, including to PDF and from PDF
      tables.py          Excel, CSV and tables from documents
      pandoc.py          Pandoc: clean.lua cleans the document, from_pdf.lua rebuilds lists from PDF
      reference.docx     the style of Word documents made with Pandoc
      video.py           FFmpeg: video, audio and GIF
      archives.py        archives: extraction, creation, safety limits
      rar.py             reading RAR archives
      processes.py       starting and stopping external programs
      settings.py        the language and the hidden data checkbox
      errors.py          errors, as codes translated in the interface
    tests/
  frontend/src/
    Root.tsx, App.tsx    the main page
    FileCard.tsx         a file in the list
    HelpDrawer.tsx       the “Help” panel
    i18n.ts              all the texts, in 5 languages
    api.ts               the link with Python
  installer/             the PyInstaller recipe and the icons
```

Preferences are stored in `%APPDATA%\ConvertAll\settings.json`. The application sends nothing over the internet.

## Changing the application

- **A text or a translation:** `frontend/src/i18n.ts`. TypeScript reports an error if a text is missing in a language.
- **A new language:** the texts and the language name in `i18n.ts`, the Ant Design language in `Root.tsx`, and the text recognition data in `tessdata` and `ocr.py`.
- **A new video format:** the list in `formats.py` and the FFmpeg settings in `video.py`.
- **The interface, with changes visible immediately:** `npm run dev` in `frontend`, then `.venv\Scripts\python.exe main.py --dev` in `backend`.

Tests, from `backend`: `.venv\Scripts\python.exe -m pip install -r requirements-dev.txt`, then `.venv\Scripts\python.exe -m pytest`.

## Versions

On every push to `main`, GitHub Actions runs the tests on Windows, chooses the version number and publishes the application archive under Releases. The first version is v1.0.0. After that, the start of the commit message decides:

| Change | Commit message | Example |
|---|---|---|
| Small: a fix | `fix: PDF error message` | v1.0.0 → v1.0.1 |
| Medium: something new | `feat: GIF conversion` | v1.0.1 → v1.1.0 |
| Major: the application changes a lot | `major: new interface` | v1.1.0 → v2.0.0 |
| No new version | `docs:`, `test:`, `ci:` or `chore:` | stays the same |

A message without a prefix counts as a small change. When several commits are pushed together, the largest change counts. If a test fails, nothing is published. The rule is in `.github/next_version.py`.
