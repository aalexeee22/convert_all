# Convert All

[Română](README_ro.md) · [English](README_en.md) · [Français](README_fr.md) · **Italiano** · [Türkçe](README_tr.md)

Un’applicazione desktop che converte file senza internet. Trascinando un file nella finestra, l’applicazione ne legge l’estensione e mostra i formati possibili.

| Da | A |
|---|---|
| PDF | documenti, tabelle, PPTX, immagini (JPG, PNG, WEBP, TIFF) |
| Documenti: DOCX, DOCM, DOC, RTF, ODT, MD, TXT, HTML, EPUB | tra loro, PDF, tabelle, PPTX, JPG, PNG |
| Tabelle: XLSX, XLSM, XLS, ODS, CSV | tra loro, PDF, documenti, JPG, PNG |
| Presentazioni: PPTX, PPTM, PPT, ODP | tra loro, PDF, documenti, JPG, PNG |
| Immagini: JPG, PNG, WEBP, BMP, TIFF, GIF, HEIC, AVIF | tra loro, PDF, documenti, tabelle, PPTX; GIF anche in video |
| Audio: MP3, WAV, M4A, FLAC, OGG, OPUS, WMA, AAC, AIFF, MKA | MP3, WAV, M4A, FLAC, OGG, OPUS, WMA |
| Video: MP4, MKV, AVI, MOV, WEBM, WMV, M4V, FLV, MPG, 3GP, TS, VOB e altri | MP4, MKV, AVI, MOV, WEBM, WMV, GIF e audio |
| Archivi: ZIP, 7Z, RAR, TAR, TAR.GZ, TAR.BZ2, TAR.XZ | estrazione in una cartella, ZIP, 7Z, TAR, TAR.GZ |

DOC, XLS, PPT, ODS e ODP, e la conversione da PowerPoint a PDF, richiedono Microsoft Office, LibreOffice o WPS. Tutto il resto funziona senza. L’elenco esatto è in `backend/convertor/formats.py`.

Il manuale d’uso è in [user_manual.md](user_manual.md), in rumeno.

## Avvio su Windows

Sono necessari Python 3.11 o più recente e Node.js 22.12 o più recente. Internet serve solo per installare i pacchetti.

- **`start.bat`** avvia l’applicazione dal codice. È utile durante lo sviluppo.
- **`build.bat`** crea l’applicazione finale in `dist\ConvertAll` e ne mette l’icona sul desktop.

Per un altro computer, copiare tutta la cartella `dist\ConvertAll` e aprire lì `Create desktop shortcut.bat`. Su quel computer non servono Python o Node.js.

**Requisiti:** Windows 10 versione 1709 o più recente, a 64 bit, [.NET Framework 4.7.2](https://dotnet.microsoft.com/download/dotnet-framework/net48) o più recente e [Microsoft Edge WebView2](https://developer.microsoft.com/microsoft-edge/webview2/). Windows 11 li include tutti. Su un vecchio Windows 10, l’applicazione indica all’avvio che cosa manca e apre la pagina di download.

L’applicazione non è firmata digitalmente, quindi Windows può mostrare un avviso al primo avvio: “More info”, poi “Run anyway”.

## Avvio su Linux e Mac

`./build.sh` crea il pacchetto per il sistema su cui viene eseguito. Il pacchetto per Mac va creato su un Mac. L’applicazione non è stata testata su Mac, dove cerca solo LibreOffice, non Word.

## Come funziona

```
Interfaccia (React, TypeScript, Ant Design)
        |  pywebview: la finestra e il collegamento tra le due parti
Python: la coda delle conversioni
        |
        +-- audio, video, GIF ....... FFmpeg
        +-- immagini ................ Pillow, pillow-heif
        +-- da PDF a Word ........... pdf2docx
        +-- testo dalle immagini .... Tesseract, incluso in PyMuPDF
        +-- Excel, CSV .............. openpyxl
        +-- archivi ................. zipfile, py7zr, tarfile, unrar
        +-- testo e documenti ....... Pandoc
        +-- file Office ............. Microsoft Office > LibreOffice > WPS > dxpdf
```

1. Un file viene trascinato nella finestra. Python ne riceve il percorso e invia all’interfaccia l’estensione, la dimensione e i formati possibili.
2. Dopo “Converti”, la conversione entra nella coda. I file vengono elaborati uno alla volta.
3. Il risultato viene scritto in un file temporaneo e riceve il nome finale solo se tutto è riuscito. I file esistenti non vengono sovrascritti.
4. Python invia l’avanzamento e il risultato all’interfaccia.

**Conversioni in più passaggi:** `router.py` sceglie il percorso. Per esempio, una foto arriva in Excel passando per PDF e poi Word. Così un nuovo formato si collega facilmente a tutti gli altri.

**File Office:** all’avvio, l’applicazione cerca i programmi installati e li prova nell’ordine indicato sopra. Se uno non riesce, passa al successivo e mostra un avviso. dxpdf gestisce solo la conversione da DOCX a PDF. Senza Office, Pandoc crea file ODT e RTF più semplici.

**Processo separato:** a parte FFmpeg, Pandoc e LibreOffice, che sono programmi autonomi, le conversioni vengono eseguite in un processo separato. Possono essere interrotte in qualsiasi momento e un documento danneggiato non chiude l’applicazione. I programmi Office già aperti non vengono chiusi.

**Markdown e HTML:** le immagini presenti sul computer entrano nel documento, mentre quelle su internet diventano link, così l’applicazione non si collega da nessuna parte. Gli script vengono rimossi.

**Più pagine o fogli:** quando il risultato è composto da più file, per esempio da PDF a JPG, questi vengono messi in una cartella. TIFF conserva tutte le pagine in un solo file.

**Testo dalle immagini (OCR):** le pagine senza testo vengono lette automaticamente, nella lingua dell’applicazione e in inglese. I dati per le 5 lingue sono in `convertor/tessdata`, provengono dal progetto [tessdata_fast](https://github.com/tesseract-ocr/tessdata_fast) e occupano 15 MB.

**Video:** se il video ha già un formato interno adatto, viene solo riconfezionato, rapidamente e senza perdite. Altrimenti viene ricodificato. I sottotitoli vengono conservati dove il formato lo permette. Posizione, data e titolo vengono eliminati da video e foto come impostazione predefinita; una casella nell’applicazione permette di conservarli.

**Archivi:** RAR può essere solo letto, perché il formato è proprietario. La password viene chiesta nell’applicazione e i nuovi archivi non hanno password. I percorsi che escono dalla cartella e i collegamenti vengono ignorati, e i nomi non ammessi su Windows vengono modificati. Un archivio che supera 1 GB e si espande più di 200 volte, o che contiene oltre 200 000 elementi, richiede una conferma. Contano i dati scritti realmente, non quelli dichiarati dall’archivio, e sul disco restano sempre liberi 300 MB. Su Windows, i file estratti mantengono il contrassegno “scaricato da internet”.

**Da PDF a Word:** pdf2docx esegue la conversione e `pdf.py` corregge ciò che non gestisce: elenchi, link, tabelle senza linee, intestazioni, piè di pagina e titoli.

## Struttura

```
convert_all/
  start.bat, build.bat, build.sh
  backend/
    main.py              apre la finestra
    convertor/
      formats.py         che cosa si può convertire e in che cosa
      api.py             le funzioni chiamate dall’interfaccia
      jobs.py            la coda delle conversioni
      router.py          i passaggi di ogni conversione
      documents.py       sceglie e avvia il motore di ogni passaggio
      worker.py          il processo separato: Office, dxpdf e i moduli seguenti
      pdf.py             da PDF a DOCX
      ocr.py             il testo delle pagine scansionate; i dati sono in tessdata/
      images.py          immagini, anche verso PDF e da PDF
      tables.py          Excel, CSV e tabelle dei documenti
      pandoc.py          Pandoc: clean.lua pulisce il documento, from_pdf.lua ricostruisce gli elenchi del PDF
      reference.docx     lo stile dei documenti Word creati con Pandoc
      video.py           FFmpeg: video, audio e GIF
      archives.py        archivi: estrazione, creazione, limiti di sicurezza
      rar.py             lettura degli archivi RAR
      processes.py       avvio e arresto dei programmi esterni
      settings.py        la lingua e la casella dei dati nascosti
      errors.py          gli errori, come codici tradotti nell’interfaccia
    tests/
  frontend/src/
    Root.tsx, App.tsx    la pagina principale
    FileCard.tsx         un file dell’elenco
    HelpDrawer.tsx       il pannello “Aiuto”
    i18n.ts              tutti i testi, in 5 lingue
    api.ts               il collegamento con Python
  installer/             la ricetta PyInstaller e le icone
```

Le preferenze sono salvate in `%APPDATA%\ConvertAll\settings.json`. L’applicazione non invia nulla su internet.

## Modificare l’applicazione

- **Un testo o una traduzione:** `frontend/src/i18n.ts`. TypeScript segnala un errore se manca un testo in una lingua.
- **Una nuova lingua:** i testi e il nome della lingua in `i18n.ts`, la lingua di Ant Design in `Root.tsx` e i dati per il riconoscimento del testo in `tessdata` e `ocr.py`.
- **Un nuovo formato video:** l’elenco in `formats.py` e le impostazioni FFmpeg in `video.py`.
- **L’interfaccia, con modifiche visibili subito:** `npm run dev` in `frontend`, poi `.venv\Scripts\python.exe main.py --dev` in `backend`.

Test, da `backend`: `.venv\Scripts\python.exe -m pip install -r requirements-dev.txt`, poi `.venv\Scripts\python.exe -m pytest`.

## Versioni

A ogni push su `main`, GitHub Actions esegue i test su Windows, sceglie il numero di versione e pubblica in Releases l’archivio con l’applicazione. La prima versione è v1.0.0. In seguito decide l’inizio del messaggio di commit:

| Modifica | Messaggio di commit | Esempio |
|---|---|---|
| Piccola: una correzione | `fix: messaggio di errore PDF` | v1.0.0 → v1.0.1 |
| Media: una novità | `feat: conversione in GIF` | v1.0.1 → v1.1.0 |
| Grande: l’applicazione cambia molto | `major: nuova interfaccia` | v1.1.0 → v2.0.0 |
| Nessuna nuova versione | `docs:`, `test:`, `ci:` o `chore:` | resta uguale |

Un messaggio senza prefisso conta come modifica piccola. Se vengono inviati più commit insieme, conta la modifica più grande. Se un test non riesce, non viene pubblicato nulla. La regola è in `.github/next_version.py`.
