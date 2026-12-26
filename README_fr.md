# Convert All

[Română](README_ro.md) · [English](README_en.md) · **Français** · [Italiano](README_it.md) · [Türkçe](README_tr.md)

Une application de bureau qui convertit des fichiers sans internet. Déposez un fichier dans la fenêtre : l’application lit son extension et affiche les formats possibles.

| De | Vers |
|---|---|
| PDF | documents, tableaux, PPTX, images (JPG, PNG, WEBP, TIFF) |
| Documents : DOCX, DOCM, DOC, RTF, ODT, MD, TXT, HTML, EPUB | entre eux, PDF, tableaux, PPTX, JPG, PNG |
| Tableaux : XLSX, XLSM, XLS, ODS, CSV | entre eux, PDF, documents, JPG, PNG |
| Présentations : PPTX, PPTM, PPT, ODP | entre elles, PDF, documents, JPG, PNG |
| Images : JPG, PNG, WEBP, BMP, TIFF, GIF, HEIC, AVIF | entre elles, PDF, documents, tableaux, PPTX ; GIF aussi en vidéo |
| Audio : MP3, WAV, M4A, FLAC, OGG, OPUS, WMA, AAC, AIFF, MKA | MP3, WAV, M4A, FLAC, OGG, OPUS, WMA |
| Vidéo : MP4, MKV, AVI, MOV, WEBM, WMV, M4V, FLV, MPG, 3GP, TS, VOB et autres | MP4, MKV, AVI, MOV, WEBM, WMV, GIF et audio |
| Archives : ZIP, 7Z, RAR, TAR, TAR.GZ, TAR.BZ2, TAR.XZ | extraction dans un dossier, ZIP, 7Z, TAR, TAR.GZ |

DOC, XLS, PPT, ODS et ODP, ainsi que PowerPoint vers PDF, nécessitent Microsoft Office, LibreOffice ou WPS. Le reste fonctionne sans eux. La liste exacte se trouve dans `backend/convertor/formats.py`.

Le manuel d’utilisation est dans [user_manual.md](user_manual.md), en roumain.

## Démarrage sous Windows

Python 3.11 ou plus récent et Node.js 22.12 ou plus récent sont nécessaires. Internet ne sert qu’à installer les paquets.

- **`start.bat`** démarre l’application à partir du code. Il est utile pendant le développement.
- **`build.bat`** crée l’application finale dans `dist\ConvertAll` et place son icône sur le bureau.

Pour un autre ordinateur, copiez tout le dossier `dist\ConvertAll` et ouvrez-y `Create desktop shortcut.bat`. Cet ordinateur n’a pas besoin de Python ni de Node.js.

**Configuration requise :** Windows 10 version 1709 ou plus récent, 64 bits, [.NET Framework 4.7.2](https://dotnet.microsoft.com/download/dotnet-framework/net48) ou plus récent et [Microsoft Edge WebView2](https://developer.microsoft.com/microsoft-edge/webview2/). Windows 11 les inclut tous. Sur un ancien Windows 10, l’application indique au démarrage ce qui manque et ouvre la page de téléchargement.

L’application n’est pas signée numériquement. Windows peut donc afficher un avertissement au premier démarrage : « More info », puis « Run anyway ».

## Démarrage sous Linux et Mac

`./build.sh` crée le paquet pour le système sur lequel il s’exécute. Le paquet Mac doit être créé sur un Mac. L’application n’a pas été testée sur Mac, où elle cherche seulement LibreOffice, pas Word.

## Fonctionnement

```
Interface (React, TypeScript, Ant Design)
        |  pywebview : la fenêtre et le lien entre les deux
Python : la file des conversions
        |
        +-- audio, vidéo, GIF ..... FFmpeg
        +-- images ................ Pillow, pillow-heif
        +-- PDF vers Word ......... pdf2docx
        +-- texte des images ...... Tesseract, inclus dans PyMuPDF
        +-- Excel, CSV ............ openpyxl
        +-- archives .............. zipfile, py7zr, tarfile, unrar
        +-- texte et documents .... Pandoc
        +-- fichiers Office ....... Microsoft Office > LibreOffice > WPS > dxpdf
```

1. Un fichier est déposé dans la fenêtre. Python reçoit son chemin et envoie à l’interface l’extension, la taille et les formats possibles.
2. Après « Convertir », la conversion entre dans la file. Les fichiers sont traités un par un.
3. Le résultat est écrit dans un fichier temporaire et ne reçoit son nom final que si tout a réussi. Les fichiers existants ne sont pas écrasés.
4. Python renvoie la progression et le résultat à l’interface.

**Conversions en plusieurs étapes :** `router.py` choisit le chemin. Par exemple, une photo arrive dans Excel en passant par PDF, puis Word. Un nouveau format se relie ainsi facilement à tous les autres.

**Fichiers Office :** au démarrage, l’application cherche les programmes installés et les essaie dans l’ordre ci-dessus. Si l’un échoue, elle passe au suivant et affiche un avertissement. dxpdf ne sait faire que DOCX vers PDF. Sans Office, Pandoc produit des fichiers ODT et RTF plus simples.

**Processus séparé :** à part FFmpeg, Pandoc et LibreOffice, qui sont des programmes autonomes, les conversions s’exécutent dans un processus séparé. Elles peuvent être arrêtées à tout moment, et un document endommagé ne ferme pas l’application. Les programmes Office déjà ouverts ne sont pas fermés.

**Markdown et HTML :** les images présentes sur l’ordinateur sont incluses dans le document, celles d’internet deviennent des liens, afin que l’application ne se connecte nulle part. Les scripts sont supprimés.

**Plusieurs pages ou feuilles :** quand le résultat comporte plusieurs fichiers, par exemple PDF vers JPG, ils sont placés dans un dossier. TIFF garde toutes les pages dans un seul fichier.

**Texte des images (OCR) :** les pages sans texte sont lues automatiquement, dans la langue de l’application et en anglais. Les données des 5 langues sont dans `convertor/tessdata`, proviennent du projet [tessdata_fast](https://github.com/tesseract-ocr/tessdata_fast) et occupent 15 Mo.

**Vidéo :** si la vidéo a déjà un format interne adapté, elle est seulement réemballée, rapidement et sans perte. Sinon, elle est réencodée. Les sous-titres sont conservés quand le format le permet. Le lieu, la date et le titre sont supprimés par défaut des vidéos et des photos ; une case dans l’application permet de les garder.

**Archives :** RAR peut seulement être lu, car le format est propriétaire. Le mot de passe est demandé dans l’application et les nouvelles archives n’en ont pas. Les chemins qui sortent du dossier et les liens sont ignorés, et les noms interdits sous Windows sont modifiés. Une archive qui dépasse 1 Go et s’étend plus de 200 fois, ou qui contient plus de 200 000 éléments, demande une confirmation. Seules comptent les données réellement écrites, pas ce que déclare l’archive, et 300 Mo restent toujours libres sur le disque. Sous Windows, les fichiers extraits gardent la marque « téléchargé depuis internet ».

**PDF vers Word :** pdf2docx fait la conversion et `pdf.py` corrige ce qu’il ne gère pas : listes, liens, tableaux sans lignes, en-têtes, pieds de page et titres.

## Structure

```
convert_all/
  start.bat, build.bat, build.sh
  backend/
    main.py              ouvre la fenêtre
    convertor/
      formats.py         ce qui peut être converti, et en quoi
      api.py             les fonctions appelées par l’interface
      jobs.py            la file des conversions
      router.py          les étapes de chaque conversion
      documents.py       choisit et lance le moteur de chaque étape
      worker.py          le processus séparé : Office, dxpdf et les modules ci-dessous
      pdf.py             PDF vers DOCX
      ocr.py             le texte des pages scannées ; les données sont dans tessdata/
      images.py          images, y compris vers PDF et depuis PDF
      tables.py          Excel, CSV et tableaux des documents
      pandoc.py          Pandoc : clean.lua nettoie le document, from_pdf.lua reconstruit les listes du PDF
      reference.docx     le style des documents Word créés avec Pandoc
      video.py           FFmpeg : vidéo, audio et GIF
      archives.py        archives : extraction, création, limites de sécurité
      rar.py             lecture des archives RAR
      processes.py       démarrage et arrêt des programmes externes
      settings.py        la langue et la case des données cachées
      errors.py          les erreurs, sous forme de codes traduits dans l’interface
    tests/
  frontend/src/
    Root.tsx, App.tsx    la page principale
    FileCard.tsx         un fichier de la liste
    HelpDrawer.tsx       le panneau « Aide »
    i18n.ts              tous les textes, en 5 langues
    api.ts               le lien avec Python
  installer/             la recette PyInstaller et les icônes
```

Les préférences sont conservées dans `%APPDATA%\ConvertAll\settings.json`. L’application n’envoie rien sur internet.

## Modifier l’application

- **Un texte ou une traduction :** `frontend/src/i18n.ts`. TypeScript signale une erreur si un texte manque dans une langue.
- **Une nouvelle langue :** les textes et le nom de la langue dans `i18n.ts`, la langue d’Ant Design dans `Root.tsx` et les données de reconnaissance du texte dans `tessdata` et `ocr.py`.
- **Un nouveau format vidéo :** la liste de `formats.py` et les réglages FFmpeg de `video.py`.
- **L’interface, avec des modifications visibles aussitôt :** `npm run dev` dans `frontend`, puis `.venv\Scripts\python.exe main.py --dev` dans `backend`.

Tests, depuis `backend` : `.venv\Scripts\python.exe -m pip install -r requirements-dev.txt`, puis `.venv\Scripts\python.exe -m pytest`.

## Versions

À chaque push sur `main`, GitHub Actions exécute les tests sous Windows, choisit le numéro de version et publie l’archive de l’application dans Releases. La première version est v1.0.0. Ensuite, le début du message de commit décide :

| Modification | Message de commit | Exemple |
|---|---|---|
| Petite : une correction | `fix: message d’erreur PDF` | v1.0.0 → v1.0.1 |
| Moyenne : une nouveauté | `feat: conversion en GIF` | v1.0.1 → v1.1.0 |
| Majeure : l’application change beaucoup | `major: nouvelle interface` | v1.1.0 → v2.0.0 |
| Pas de nouvelle version | `docs:`, `test:`, `ci:` ou `chore:` | reste identique |

Un message sans préfixe compte comme une petite modification. Si plusieurs commits sont envoyés ensemble, la modification la plus importante compte. Si un test échoue, rien n’est publié. La règle est dans `.github/next_version.py`.
