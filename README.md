# Convert All

Aplicație desktop care convertește fișiere fără internet. Tragi un fișier în fereastră, aplicația îi citește extensia și îți arată formatele posibile.

| Din | În |
|---|---|
| PDF | DOCX |
| DOCX, DOCM | PDF |
| DOC, RTF, ODT | PDF, DOCX (cu Word, LibreOffice sau WPS instalat) |
| MD (Markdown) | PDF, DOCX, TXT, HTML, RTF, ODT |
| MP4, MKV, AVI, MOV, WEBM, WMV, M4V, FLV, MPG, MPEG, 3GP, TS, M2TS, VOB, OGV | MP4, MKV, AVI, MOV, WEBM, WMV |

Pentru cine doar folosește aplicația există [user_manual.md](user_manual.md). Rezultatele testelor sunt în [result_testing.md](result_testing.md).

## Pornire pe Windows

Ai nevoie de Python 3.11 sau mai nou și de Node.js 22.12 sau mai nou. Internetul este necesar doar pentru instalarea pachetelor.

- **`porneste.bat`** pornește aplicația din cod. Folosește-l cât lucrezi la ea.
- **`impacheteaza.bat`** face aplicația finală în `pachet\ConvertAll` și îi pune iconița pe desktop.

Pentru alt laptop, copiază tot folderul `pachet\ConvertAll` și deschide acolo `Pune iconita pe desktop.bat`. Pe acel laptop nu trebuie instalat Python sau Node.js. Fereastra folosește Microsoft Edge WebView2, care vine cu Windows 11 și există pe majoritatea calculatoarelor cu Windows 10.

Aplicația nu este semnată digital, deci Windows poate afișa un avertisment la prima pornire: „More info”, apoi „Run anyway”.

## Pornire pe Linux și Mac

`./impacheteaza.sh` face pachetul pentru sistemul pe care rulează. Pachetul de Mac trebuie făcut pe un Mac. Pe Mac nu am testat nimic, iar acolo aplicația caută doar LibreOffice, nu și Word.

## Cum funcționează

```
Interfața (React, TypeScript, Ant Design)
        |  pywebview: fereastra și legătura dintre cele două
Python: coada de conversii
        |
        +-- video ............ FFmpeg, inclus
        +-- PDF în DOCX ...... pdf2docx, inclus
        +-- Markdown ......... Pandoc, inclus (PDF-ul trece prin DOCX)
        +-- documente Word ... Word > LibreOffice > WPS > dxpdf, inclus
```

1. Tragi un fișier. Python primește calea lui și trimite interfeței extensia, mărimea și formatele posibile.
2. Apeși „Convertește”. Conversia intră în coadă, iar fișierele se procesează pe rând.
3. Rezultatul se scrie într-un fișier temporar și primește numele final doar dacă totul a mers. Fișierele existente nu sunt suprascrise.
4. Python trimite progresul și rezultatul înapoi în interfață.

**Documentele Word:** la pornire, aplicația caută programele instalate. Le încearcă în ordinea de mai sus, iar dacă unul dă eroare trece la următorul și te anunță. dxpdf știe doar DOCX în PDF.

**PDF, dxpdf, Word și WPS** rulează într-un proces separat. Așa pot fi oprite, iar un document stricat nu închide aplicația. Dacă Word este deja deschis, aplicația nu îl închide.

**Markdown:** imaginile de pe calculator intră în document, iar cele de pe internet devin linkuri, ca aplicația să nu se conecteze nicăieri. Codul HTML din fișier este scos.

**Video:** dacă filmul are deja un format intern potrivit, este doar reambalat, rapid și fără pierderi. Altfel este recodat. Subtitrările se păstrează unde formatul permite. Locația, data și titlul se șterg implicit, iar o bifă din aplicație le păstrează.

**PDF în Word:** pdf2docx face conversia, iar `pdf.py` repară ce nu știe el: liste, linkuri, tabele fără linii, antet și subsol.

## Structura

```
convert_all/
  porneste.bat, impacheteaza.bat, impacheteaza.sh
  backend/
    main.py              pornește fereastra
    convertor/
      formats.py         ce se poate converti în ce
      api.py             funcțiile apelate din interfață
      jobs.py            coada de conversii
      documents.py       alege și pornește motorul pentru documente
      worker.py          Word, WPS, dxpdf și pdf2docx, în proces separat
      pdf.py             PDF în DOCX
      markdown.py        Pandoc, cu filtrul de siguranță markdown.lua
      reference.docx     stilul documentelor făcute din Markdown
      video.py           FFmpeg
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
  impachetare/           rețeta PyInstaller și iconițele
```

Preferințele se păstrează în `%APPDATA%\ConvertAll\settings.json`. Aplicația nu trimite nimic pe internet.

## Cum schimbi ceva

- **Un text sau o traducere:** `frontend/src/i18n.ts`. TypeScript dă eroare dacă lipsește un text într-o limbă.
- **O limbă nouă:** textele și numele limbii în `i18n.ts`, plus limba pentru Ant Design în `Root.tsx`.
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

Un mesaj fără prefix se numără ca modificare mică. Dacă trimiți mai multe commituri deodată, contează cea mai mare modificare. Dacă un test pică, nu se publică nimic. Regula este în `.github/versiune.py`.
