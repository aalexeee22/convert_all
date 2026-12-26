# Convert All

**Română** · [English](README_en.md) · [Français](README_fr.md) · [Italiano](README_it.md) · [Türkçe](README_tr.md)

Aplicație desktop care convertește fișiere fără internet. Trageți un fișier în fereastră, iar aplicația îi citește extensia și afișează formatele posibile.

| Din | În |
|---|---|
| PDF | documente, tabele, PPTX, imagini (JPG, PNG, WEBP, TIFF) |
| Documente: DOCX, DOCM, DOC, RTF, ODT, MD, TXT, HTML, EPUB | între ele, PDF, tabele, PPTX, JPG, PNG |
| Tabele: XLSX, XLSM, XLS, ODS, CSV | între ele, PDF, documente, JPG, PNG |
| Prezentări: PPTX, PPTM, PPT, ODP | între ele, PDF, documente, JPG, PNG |
| Imagini: JPG, PNG, WEBP, BMP, TIFF, GIF, HEIC, AVIF | între ele, PDF, documente, tabele, PPTX; GIF și în video |
| Audio: MP3, WAV, M4A, FLAC, OGG, OPUS, WMA, AAC, AIFF, MKA | MP3, WAV, M4A, FLAC, OGG, OPUS, WMA |
| Video: MP4, MKV, AVI, MOV, WEBM, WMV, M4V, FLV, MPG, 3GP, TS, VOB și altele | MP4, MKV, AVI, MOV, WEBM, WMV, GIF și audio |
| Arhive: ZIP, 7Z, RAR, TAR, TAR.GZ, TAR.BZ2, TAR.XZ | dezarhivare în folder, ZIP, 7Z, TAR, TAR.GZ |

DOC, XLS, PPT, ODS și ODP, plus PowerPoint în PDF, cer Microsoft Office, LibreOffice sau WPS instalat. Restul merge fără ele. Lista exactă este în `backend/convertor/formats.py`.

Pentru cine doar folosește aplicația există [user_manual.md](user_manual.md).

## Pornire pe Windows

Sunt necesare Python 3.11 sau mai nou și Node.js 22.12 sau mai nou. Internetul este necesar doar pentru instalarea pachetelor.

- **`start.bat`** pornește aplicația din cod. Este util în timpul dezvoltării.
- **`build.bat`** face aplicația finală în `dist\ConvertAll` și îi pune iconița pe desktop.

Pentru alt calculator, copiați tot folderul `dist\ConvertAll` și deschideți acolo `Create desktop shortcut.bat`. Pe acel calculator nu trebuie instalat Python sau Node.js.

**Cerințe:** Windows 10 versiunea 1709 sau mai nou, pe 64 de biți, [.NET Framework 4.7.2](https://dotnet.microsoft.com/download/dotnet-framework/net48) sau mai nou și [Microsoft Edge WebView2](https://developer.microsoft.com/microsoft-edge/webview2/). Windows 11 le are pe toate. Pe un Windows 10 vechi, aplicația spune la pornire ce lipsește și deschide pagina de descărcare.

Aplicația nu este semnată digital, deci Windows poate afișa un avertisment la prima pornire: „More info”, apoi „Run anyway”.

## Pornire pe Linux și Mac

`./build.sh` face pachetul pentru sistemul pe care rulează. Pachetul de Mac trebuie făcut pe un Mac. Pe Mac aplicația nu a fost testată și caută doar LibreOffice, nu și Word.

## Cum funcționează

```
Interfața (React, TypeScript, Ant Design)
        |  pywebview: fereastra și legătura dintre cele două
Python: coada de conversii
        |
        +-- audio, video, GIF ... FFmpeg
        +-- imagini ............. Pillow, pillow-heif
        +-- PDF în Word ......... pdf2docx
        +-- text din imagini .... Tesseract, din PyMuPDF
        +-- Excel, CSV .......... openpyxl
        +-- arhive .............. zipfile, py7zr, tarfile, unrar
        +-- text și documente ... Pandoc
        +-- fișiere Office ...... Microsoft Office > LibreOffice > WPS > dxpdf
```

1. Fișierul este tras în fereastră. Python primește calea lui și trimite interfeței extensia, mărimea și formatele posibile.
2. După „Convertire”, conversia intră în coadă, iar fișierele se procesează pe rând.
3. Rezultatul se scrie într-un fișier temporar și primește numele final doar dacă totul a mers. Fișierele existente nu sunt suprascrise.
4. Python trimite progresul și rezultatul înapoi în interfață.

**Conversiile în mai mulți pași:** `router.py` alege drumul. De exemplu, o poză ajunge în Excel prin PDF, apoi Word. Așa, un format nou se leagă ușor de toate celelalte.

**Fișierele Office:** la pornire, aplicația caută programele instalate și le încearcă în ordinea de mai sus. Dacă unul dă eroare, trece la următorul și afișează un avertisment. dxpdf știe doar DOCX în PDF. Fără Office, Pandoc face ODT și RTF mai simple.

**Proces separat:** în afară de FFmpeg, Pandoc și LibreOffice, care sunt programe de sine stătătoare, conversiile rulează într-un proces separat. Așa pot fi oprite, iar un document stricat nu închide aplicația. Programele Office deja deschise nu sunt închise.

**Markdown și HTML:** imaginile de pe calculator intră în document, iar cele de pe internet devin linkuri, ca aplicația să nu se conecteze nicăieri. Scripturile sunt scoase.

**Mai multe pagini sau foi:** când rezultatul are mai multe fișiere, de exemplu PDF în JPG, ele ajung într-un folder. TIFF păstrează toate paginile într-un singur fișier.

**Text din imagini (OCR):** paginile fără text sunt citite automat, în limba aplicației și în engleză. Datele pentru cele 5 limbi stau în `convertor/tessdata`, vin din proiectul [tessdata_fast](https://github.com/tesseract-ocr/tessdata_fast) și au 15 MB.

**Video:** dacă filmul are deja un format intern potrivit, este doar reambalat, rapid și fără pierderi. Altfel este recodat. Subtitrările se păstrează unde formatul permite. Locația, data și titlul se șterg implicit, la video și la poze, iar o bifă din aplicație le păstrează.

**Arhive:** RAR poate fi doar citit, pentru că formatul este proprietar. Parola se cere în aplicație, iar arhivele noi nu au parolă. Căile care ies din folder și linkurile sunt omise, iar numele nepermise pe Windows sunt schimbate. O arhivă care depășește 1 GB și se extinde de peste 200 de ori, sau are peste 200 000 de elemente, cere confirmare. Se numără ce se scrie efectiv, nu ce declară arhiva, iar pe disc rămân mereu liberi 300 MB. Pe Windows, fișierele extrase păstrează semnul „descărcat de pe internet”.

**PDF în Word:** pdf2docx face conversia, iar `pdf.py` repară ce nu știe el: liste, linkuri, tabele fără linii, antet, subsol și titluri.

## Structura

```
convert_all/
  start.bat, build.bat, build.sh
  backend/
    main.py              pornește fereastra
    convertor/
      formats.py         ce se poate converti în ce
      api.py             funcțiile apelate din interfață
      jobs.py            coada de conversii
      router.py          pașii fiecărei conversii
      documents.py       alege și pornește motorul fiecărui pas
      worker.py          procesul separat: Office, dxpdf și modulele de mai jos
      pdf.py             PDF în DOCX
      ocr.py             textul din paginile scanate; datele sunt în tessdata/
      images.py          imagini, inclusiv în PDF și din PDF
      tables.py          Excel, CSV și tabelele din documente
      pandoc.py          Pandoc: clean.lua curăță documentul, from_pdf.lua reface listele din PDF
      reference.docx     stilul documentelor Word făcute cu Pandoc
      video.py           FFmpeg: video, audio și GIF
      archives.py        arhive: dezarhivare, arhivare, limite de siguranță
      rar.py             citirea arhivelor RAR
      processes.py       pornirea și oprirea programelor externe
      settings.py        limba și bifa pentru datele ascunse
      errors.py          erorile, ca niște coduri traduse în interfață
    tests/
  frontend/src/
    Root.tsx, App.tsx    pagina principală
    FileCard.tsx         un fișier din listă
    HelpDrawer.tsx       punctul de informare „Ajutor”
    i18n.ts              toate textele, în 5 limbi
    api.ts               legătura cu Python
  installer/             rețeta PyInstaller și iconițele
```

Preferințele se păstrează în `%APPDATA%\ConvertAll\settings.json`. Aplicația nu trimite nimic pe internet.

## Modificarea aplicației

- **Un text sau o traducere:** `frontend/src/i18n.ts`. TypeScript dă eroare dacă lipsește un text într-o limbă.
- **O limbă nouă:** textele și numele limbii în `i18n.ts`, limba pentru Ant Design în `Root.tsx` și datele pentru recunoașterea textului, în `tessdata` și `ocr.py`.
- **Un format video nou:** lista din `formats.py` și setările FFmpeg din `video.py`.
- **Interfața, cu modificări văzute imediat:** `npm run dev` în `frontend`, apoi `.venv\Scripts\python.exe main.py --dev` în `backend`.

Teste, din `backend`: `.venv\Scripts\python.exe -m pip install -r requirements-dev.txt`, apoi `.venv\Scripts\python.exe -m pytest`.

## Versiuni

La fiecare push pe `main`, GitHub Actions rulează testele pe Windows, alege numărul versiunii și publică la Releases arhiva cu aplicația. Prima versiune este v1.0.0. Mai departe, contează cum începe mesajul de commit:

| Modificare | Mesajul de commit | Exemplu |
|---|---|---|
| Mică: o reparație | `fix: mesajul de eroare la PDF` | v1.0.0 → v1.0.1 |
| Medie: ceva nou | `feat: conversie în GIF` | v1.0.1 → v1.1.0 |
| Majoră: schimbă mult aplicația | `major: interfață nouă` | v1.1.0 → v2.0.0 |
| Fără versiune nouă | `docs:`, `test:`, `ci:` sau `chore:` | rămâne la fel |

Un mesaj fără prefix se numără ca modificare mică. La mai multe commituri trimise deodată, contează cea mai mare modificare. Dacă un test pică, nu se publică nimic. Regula este în `.github/next_version.py`.
