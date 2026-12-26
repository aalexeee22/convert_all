# Convert All

[Română](README_ro.md) · [English](README_en.md) · [Français](README_fr.md) · [Italiano](README_it.md) · **Türkçe**

İnternet olmadan dosya dönüştüren bir masaüstü uygulaması. Pencereye bir dosya bırakıldığında uygulama uzantısını okur ve olası biçimleri gösterir.

| Kaynak | Hedef |
|---|---|
| PDF | belgeler, tablolar, PPTX, resimler (JPG, PNG, WEBP, TIFF) |
| Belgeler: DOCX, DOCM, DOC, RTF, ODT, MD, TXT, HTML, EPUB | kendi aralarında, PDF, tablolar, PPTX, JPG, PNG |
| Tablolar: XLSX, XLSM, XLS, ODS, CSV | kendi aralarında, PDF, belgeler, JPG, PNG |
| Sunumlar: PPTX, PPTM, PPT, ODP | kendi aralarında, PDF, belgeler, JPG, PNG |
| Resimler: JPG, PNG, WEBP, BMP, TIFF, GIF, HEIC, AVIF | kendi aralarında, PDF, belgeler, tablolar, PPTX; GIF ayrıca videoya |
| Ses: MP3, WAV, M4A, FLAC, OGG, OPUS, WMA, AAC, AIFF, MKA | MP3, WAV, M4A, FLAC, OGG, OPUS, WMA |
| Video: MP4, MKV, AVI, MOV, WEBM, WMV, M4V, FLV, MPG, 3GP, TS, VOB ve diğerleri | MP4, MKV, AVI, MOV, WEBM, WMV, GIF ve ses |
| Arşivler: ZIP, 7Z, RAR, TAR, TAR.GZ, TAR.BZ2, TAR.XZ | klasöre çıkarma, ZIP, 7Z, TAR, TAR.GZ |

DOC, XLS, PPT, ODS ve ODP ile PowerPoint’ten PDF’ye dönüştürme için Microsoft Office, LibreOffice veya WPS gerekir. Geri kalanı bunlar olmadan çalışır. Tam liste `backend/convertor/formats.py` dosyasındadır.

Kullanım kılavuzu Rumence olarak [user_manual.md](user_manual.md) dosyasındadır.

## Windows’ta çalıştırma

Python 3.11 veya üzeri ile Node.js 22.12 veya üzeri gerekir. İnternet yalnızca paketleri yüklemek için gereklidir.

- **`start.bat`** uygulamayı kaynak koddan başlatır. Geliştirme sırasında kullanışlıdır.
- **`build.bat`** son uygulamayı `dist\ConvertAll` klasöründe oluşturur ve simgesini masaüstüne koyar.

Başka bir bilgisayar için `dist\ConvertAll` klasörünün tamamını kopyalayın ve orada `Create desktop shortcut.bat` dosyasını açın. O bilgisayarda Python veya Node.js gerekmez.

**Gereksinimler:** 64 bit Windows 10 sürüm 1709 veya üzeri, [.NET Framework 4.7.2](https://dotnet.microsoft.com/download/dotnet-framework/net48) veya üzeri ve [Microsoft Edge WebView2](https://developer.microsoft.com/microsoft-edge/webview2/). Windows 11 bunların hepsini içerir. Eski bir Windows 10’da uygulama, açılışta neyin eksik olduğunu bildirir ve indirme sayfasını açar.

Uygulama dijital olarak imzalı değildir, bu nedenle Windows ilk açılışta uyarı gösterebilir: “More info”, ardından “Run anyway”.

## Linux ve Mac’te çalıştırma

`./build.sh`, çalıştığı sistem için paketi oluşturur. Mac paketi bir Mac’te oluşturulmalıdır. Uygulama Mac’te test edilmemiştir; orada Word’ü değil, yalnızca LibreOffice’i arar.

## Nasıl çalışır

```
Arayüz (React, TypeScript, Ant Design)
        |  pywebview: pencere ve iki taraf arasındaki bağlantı
Python: dönüştürme kuyruğu
        |
        +-- ses, video, GIF ....... FFmpeg
        +-- resimler .............. Pillow, pillow-heif
        +-- PDF’den Word’e ........ pdf2docx
        +-- resimlerdeki metin .... Tesseract, PyMuPDF içinde
        +-- Excel, CSV ............ openpyxl
        +-- arşivler .............. zipfile, py7zr, tarfile, unrar
        +-- metin ve belgeler ..... Pandoc
        +-- Office dosyaları ...... Microsoft Office > LibreOffice > WPS > dxpdf
```

1. Dosya pencereye bırakılır. Python dosyanın yolunu alır; uzantıyı, boyutu ve olası biçimleri arayüze gönderir.
2. “Dönüştür” düğmesinden sonra dönüştürme kuyruğa girer. Dosyalar sırayla işlenir.
3. Sonuç geçici bir dosyaya yazılır ve yalnızca her şey başarılı olursa son adını alır. Var olan dosyaların üzerine yazılmaz.
4. Python, ilerlemeyi ve sonucu arayüze geri gönderir.

**Birkaç adımlı dönüştürmeler:** yolu `router.py` seçer. Örneğin bir fotoğraf Excel’e önce PDF, sonra Word üzerinden ulaşır. Böylece yeni bir biçim diğerlerinin tümüne kolayca bağlanır.

**Office dosyaları:** uygulama açılışta yüklü programları arar ve yukarıdaki sırayla dener. Biri hata verirse sonrakine geçer ve bir uyarı gösterir. dxpdf yalnızca DOCX dosyalarını PDF’ye dönüştürür. Office yoksa Pandoc daha sade ODT ve RTF dosyaları oluşturur.

**Ayrı süreç:** bağımsız programlar olan FFmpeg, Pandoc ve LibreOffice dışında dönüştürmeler ayrı bir süreçte çalışır. İstenildiği an durdurulabilir ve bozuk bir belge uygulamayı kapatmaz. Zaten açık olan Office programları kapatılmaz.

**Markdown ve HTML:** bilgisayardaki resimler belgeye eklenir, internettekiler bağlantıya dönüşür; böylece uygulama hiçbir yere bağlanmaz. Betikler kaldırılır.

**Birden çok sayfa:** sonuç birden çok dosyadan oluşuyorsa, örneğin PDF’den JPG’ye veya birkaç sayfalı Excel’den CSV’ye, dosyalar bir klasöre konur. TIFF tüm sayfaları tek dosyada tutar.

**Resimlerdeki metin (OCR):** metin içermeyen sayfalar, uygulamanın dilinde ve İngilizce olarak otomatik okunur. 5 dilin verileri `convertor/tessdata` klasöründedir, [tessdata_fast](https://github.com/tesseract-ocr/tessdata_fast) projesinden gelir ve 15 MB yer kaplar.

**Video:** videonun iç biçimi zaten uygunsa yalnızca yeniden paketlenir; bu hızlı ve kayıpsızdır. Değilse yeniden kodlanır. Altyazılar, biçim izin verdiğinde korunur. Konum, tarih ve başlık varsayılan olarak video ve fotoğraflardan silinir; uygulamadaki bir onay kutusu bunları korur.

**Arşivler:** RAR yalnızca okunabilir, çünkü biçim tescillidir. Parola uygulamada istenir ve yeni arşivlerde parola yoktur. Klasörün dışına çıkan yollar ve bağlantılar atlanır, Windows’ta izin verilmeyen adlar değiştirilir. 1 GB’ı aşan ve 200 kattan fazla büyüyen veya 200.000’den fazla öge içeren bir arşiv onay ister. Arşivin bildirdiği değil, gerçekten yazılan veri sayılır ve diskte her zaman 300 MB boş kalır. Windows’ta çıkarılan dosyalar “internetten indirildi” işaretini korur.

**PDF’den Word’e:** dönüştürmeyi pdf2docx yapar, `pdf.py` ise onun işleyemediklerini düzeltir: listeler, bağlantılar, çizgisiz tablolar, üst ve alt bilgiler ve başlıklar.

## Yapı

```
convert_all/
  start.bat, build.bat, build.sh
  backend/
    main.py              pencereyi açar
    convertor/
      formats.py         neyin neye dönüştürülebildiği
      api.py             arayüzün çağırdığı işlevler
      jobs.py            dönüştürme kuyruğu
      router.py          her dönüştürmenin adımları
      documents.py       her adımın motorunu seçer ve başlatır
      worker.py          ayrı süreç: Office, dxpdf ve aşağıdaki modüller
      pdf.py             PDF’den DOCX’e
      ocr.py             taranmış sayfalardaki metin; veriler tessdata/ içinde
      images.py          resimler, PDF’ye ve PDF’den dönüştürme dahil
      tables.py          Excel, CSV ve belgelerdeki tablolar
      pandoc.py          Pandoc: clean.lua belgeyi temizler, from_pdf.lua PDF’deki listeleri yeniden oluşturur
      reference.docx     Pandoc ile oluşturulan Word belgelerinin stili
      video.py           FFmpeg: video, ses ve GIF
      archives.py        arşivler: çıkarma, oluşturma, güvenlik sınırları
      rar.py             RAR arşivlerini okuma
      processes.py       dış programları başlatma ve durdurma
      settings.py        dil ve gizli veri onay kutusu
      errors.py          arayüzde çevrilen kodlar olarak hatalar
    tests/
  frontend/src/
    Root.tsx, App.tsx    ana sayfa
    FileCard.tsx         listedeki bir dosya
    HelpDrawer.tsx       “Yardım” paneli
    i18n.ts              5 dilde tüm metinler
    api.ts               Python bağlantısı
  installer/             PyInstaller tarifi ve simgeler
```

Tercihler `%APPDATA%\ConvertAll\settings.json` dosyasında saklanır. Uygulama internete hiçbir şey göndermez.

## Uygulamayı değiştirme

- **Bir metin veya çeviri:** `frontend/src/i18n.ts`. Bir dilde metin eksikse TypeScript hata verir.
- **Yeni bir dil:** metinler ve dilin adı `i18n.ts` dosyasında, Ant Design dili `Root.tsx` dosyasında, metin tanıma verileri ise `tessdata` ve `ocr.py` içindedir.
- **Yeni bir video biçimi:** `formats.py` içindeki liste ve `video.py` içindeki FFmpeg ayarları.
- **Değişikliklerin hemen göründüğü arayüz:** `frontend` içinde `npm run dev`, ardından `backend` içinde `.venv\Scripts\python.exe main.py --dev`.

Testler, `backend` klasöründen: `.venv\Scripts\python.exe -m pip install -r requirements-dev.txt`, ardından `.venv\Scripts\python.exe -m pytest`.

## Sürümler

`main` dalına yapılan her push’ta GitHub Actions testleri Windows’ta çalıştırır, sürüm numarasını seçer ve uygulama arşivini Releases bölümünde yayımlar. İlk sürüm v1.0.0’dır. Sonrasında commit mesajının başlangıcı belirleyicidir:

| Değişiklik | Commit mesajı | Örnek |
|---|---|---|
| Küçük: bir düzeltme | `fix: PDF hata mesajı` | v1.0.0 → v1.0.1 |
| Orta: yeni bir özellik | `feat: GIF dönüştürme` | v1.0.1 → v1.1.0 |
| Büyük: uygulama çok değişir | `major: yeni arayüz` | v1.1.0 → v2.0.0 |
| Yeni sürüm yok | `docs:`, `test:`, `ci:` veya `chore:` | aynı kalır |

Ön eki olmayan bir mesaj küçük değişiklik sayılır. Birden çok commit birlikte gönderilirse en büyük değişiklik geçerlidir. Bir test başarısız olursa hiçbir şey yayımlanmaz. Kural `.github/next_version.py` dosyasındadır.
