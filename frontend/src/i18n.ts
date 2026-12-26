/** Toate textele aplicației. Româna este limba implicită. */
const ro = {
  tagline: 'Trage un fișier și alege în ce îl transformi. Totul rămâne pe calculatorul tău.',
  formats: 'PDF, Word (DOCX, DOC, RTF, ODT), Markdown și video (MP4, MKV, AVI, MOV, WEBM, WMV și altele)',
  dropHere: 'Dă drumul aici',
  dropOrClick: 'Trage fișiere aici sau apasă ca să alegi',
  supportedFiles: 'Documente și video',
  allFiles: 'Toate fișierele',
  foldersSkipped: 'Folderele nu pot fi adăugate. Trage direct fișierele din ele.',
  language: 'Limba',
  to: 'în',
  newFormat: 'Format nou pentru {name}',
  convert: 'Convertește',
  convertAll: 'Convertește toate ({count})',
  stop: 'Oprește',
  remove: 'Scoate din listă',
  removeFile: 'Scoate {name} din listă',
  waiting: 'În așteptare…',
  working: 'Lucrez…',
  cancelled: 'Conversia a fost oprită.',
  unknownType: 'Încă nu știu să convertesc acest tip de fișier.',
  ready: 'Gata:',
  open: 'Deschide',
  showInFolder: 'Arată în folder',
  resultMissing: 'Fișierul a fost mutat sau șters.',
  saveNextTo: 'Salvez lângă fișierul original',
  saveIn: 'Salvez în {folder}',
  change: 'Schimbă',
  nextToOriginal: 'Lângă original',
  engineUsed: 'Pentru documente Word folosesc {engine}.',
  noOffice:
    'Nu am găsit Word, LibreOffice sau WPS. DOCX în PDF merge cu motorul inclus, dar DOC, RTF și ODT nu.',
  builtInEngine: 'motorul inclus',
  help: 'Ajutor',
  helpSteps: 'Cum folosesc aplicația',
  helpStep1: 'Trage unul sau mai multe fișiere în fereastră sau apasă pe zona de sus ca să le alegi.',
  helpStep2: 'Alege formatul nou din lista de lângă fișier.',
  helpStep3: 'Apasă „Convertește” și așteaptă până apare mesajul verde.',
  helpStep4: 'Apasă „Deschide” sau „Arată în folder”. Fișierul original rămâne neschimbat.',
  helpProblems: 'Am o problemă',
  helpThis: 'Ce pot face?',
  helpPrivacy: 'Aplicația merge fără internet. Fișierele tale nu sunt trimise nicăieri.',
  faqLookQ: 'Documentul convertit arată puțin diferit',
  faqLookA:
    'Un PDF nu păstrează structura documentului, așa că Word-ul rezultat este o reconstrucție. Verifică listele, tabelele și antetele. Pentru Word în PDF, cel mai fidel rezultat îl obții dacă ai Microsoft Word instalat.',
  faqScannedQ: 'Nu pot edita textul din Word-ul rezultat',
  faqScannedA:
    'PDF-ul este probabil scanat, adică are poze cu text. Aplicația nu recunoaște textul din poze, deci pagina rămâne imagine.',
  faqPasswordQ: 'Fișierul este protejat cu parolă',
  faqPasswordA:
    'Deschide fișierul în programul lui, introdu parola, salvează o copie fără parolă, apoi convertește copia.',
  faqOfficeQ: 'Fișierele DOC, RTF sau ODT nu se convertesc',
  faqOfficeA:
    'Pentru ele este nevoie de Microsoft Word, LibreOffice sau WPS Office pe calculator. LibreOffice este gratuit. După instalare, închide și deschide din nou aplicația.',
  faqSaveQ: 'Aplicația nu poate salva fișierul',
  faqSaveA:
    'Verifică dacă ai loc pe disc și dacă ai voie să scrii în folder. Poți alege alt folder cu „Schimbă”, din josul ferestrei.',
  faqBrokenQ: 'Conversia dă eroare',
  faqBrokenA:
    'Verifică întâi dacă fișierul original se deschide normal. Dacă nu se deschide, este deteriorat. Dacă se deschide, închide-l în celelalte programe și încearcă din nou.',
  faqSlowQ: 'Conversia video durează mult',
  faqSlowA:
    'Este normal pentru filme lungi. Fișierele se convertesc pe rând. Poți folosi calculatorul între timp, dar nu închide aplicația.',
  err_no_video: 'Nu am găsit niciun video în fișier. Poate este deteriorat.',
  err_disk_full: 'Nu mai este loc pe disc.',
  err_video_failed: 'Conversia video nu a reușit. {detail}',
  err_password_pdf: 'PDF-ul este protejat cu parolă.',
  err_password_document: 'Documentul este protejat cu parolă.',
  err_needs_office: 'Pentru fișiere {ext} este nevoie de Word, LibreOffice sau WPS instalat.',
  err_engine_missing: 'Programul nu mai este instalat.',
  err_engine_failed: 'Programul a dat eroare: {detail}',
  err_timeout: 'Conversia a durat prea mult.',
  err_cannot_open: 'Documentul nu a putut fi deschis.',
  err_crashed: 'Conversia s-a oprit neașteptat.',
  err_no_output: 'Nu a rezultat niciun fișier.',
  err_failed: 'Conversia nu a reușit. {reasons}',
  err_missing_source: 'Fișierul nu mai există.',
  err_missing_folder: 'Folderul în care trebuia salvat nu mai există.',
  err_unsupported: 'Nu pot converti {source} în {target}.',
  err_permission: 'Nu am voie să citesc fișierul sau să salvez în folderul ales.',
  err_unexpected: 'Eroare neașteptată: {detail}',
  warn_scanned: 'PDF-ul pare scanat, deci textul a rămas imagine și nu poate fi editat.',
  warn_pages_failed: 'Nu am putut converti paginile: {pages}.',
  warn_fallback: 'Am folosit {engine}, pentru că altceva nu a mers. {reasons}',
  cleanMetadata: 'Șterge datele ascunse din video (locație, dată, titlu)',
  progress: 'Progresul conversiei pentru {name}',
  err_too_large:
    'Documentul este neobișnuit de mare după dezarhivare și ar putea bloca calculatorul.',
  warn_subtitles_lost: 'Unele subtitrări nu au putut fi păstrate în acest format. Încearcă MKV.',
}

export type TextKey = keyof typeof ro
type Texts = Record<TextKey, string>

const en: Texts = {
  tagline: 'Drop a file and choose what to turn it into. Everything stays on your computer.',
  formats: 'PDF, Word (DOCX, DOC, RTF, ODT), Markdown and video (MP4, MKV, AVI, MOV, WEBM, WMV and more)',
  dropHere: 'Drop it here',
  dropOrClick: 'Drop files here or click to choose',
  supportedFiles: 'Documents and video',
  allFiles: 'All files',
  foldersSkipped: 'Folders cannot be added. Drop the files inside them instead.',
  language: 'Language',
  to: 'to',
  newFormat: 'New format for {name}',
  convert: 'Convert',
  convertAll: 'Convert all ({count})',
  stop: 'Stop',
  remove: 'Remove from list',
  removeFile: 'Remove {name} from list',
  waiting: 'Waiting…',
  working: 'Working…',
  cancelled: 'The conversion was stopped.',
  unknownType: 'This type of file cannot be converted yet.',
  ready: 'Done:',
  open: 'Open',
  showInFolder: 'Show in folder',
  resultMissing: 'The file was moved or deleted.',
  saveNextTo: 'Saving next to the original file',
  saveIn: 'Saving in {folder}',
  change: 'Change',
  nextToOriginal: 'Next to original',
  engineUsed: 'Word documents are converted with {engine}.',
  noOffice:
    'Word, LibreOffice or WPS was not found. DOCX to PDF works with the built-in engine, but DOC, RTF and ODT do not.',
  builtInEngine: 'the built-in engine',
  help: 'Help',
  helpSteps: 'How to use the app',
  helpStep1: 'Drop one or more files into the window, or click the area at the top to choose them.',
  helpStep2: 'Pick the new format from the list next to the file.',
  helpStep3: 'Click “Convert” and wait for the green message.',
  helpStep4: 'Click “Open” or “Show in folder”. The original file is not changed.',
  helpProblems: 'I have a problem',
  helpThis: 'What can I do?',
  helpPrivacy: 'The app works without internet. Your files are not sent anywhere.',
  faqLookQ: 'The converted document looks a little different',
  faqLookA:
    'A PDF does not keep the structure of the document, so the Word file is a reconstruction. Check lists, tables and headers. For Word to PDF, you get the most faithful result with Microsoft Word installed.',
  faqScannedQ: 'I cannot edit the text in the resulting Word file',
  faqScannedA:
    'The PDF is probably scanned, which means it contains pictures of text. The app does not recognise text in pictures, so the page stays an image.',
  faqPasswordQ: 'The file is protected with a password',
  faqPasswordA:
    'Open the file in its own program, enter the password, save a copy without a password, then convert the copy.',
  faqOfficeQ: 'DOC, RTF or ODT files are not converted',
  faqOfficeA:
    'They need Microsoft Word, LibreOffice or WPS Office on the computer. LibreOffice is free. After installing it, close and reopen the app.',
  faqSaveQ: 'The app cannot save the file',
  faqSaveA:
    'Check that there is free disk space and that you are allowed to write in the folder. You can pick another folder with “Change” at the bottom of the window.',
  faqBrokenQ: 'The conversion shows an error',
  faqBrokenA:
    'First check that the original file opens normally. If it does not, it is damaged. If it does, close it in other programs and try again.',
  faqSlowQ: 'Video conversion takes a long time',
  faqSlowA:
    'This is normal for long videos. Files are converted one at a time. You can keep using the computer, but do not close the app.',
  err_no_video: 'No video was found in the file. It may be damaged.',
  err_disk_full: 'The disk is full.',
  err_video_failed: 'The video could not be converted. {detail}',
  err_password_pdf: 'The PDF is protected with a password.',
  err_password_document: 'The document is protected with a password.',
  err_needs_office: '{ext} files need Word, LibreOffice or WPS installed.',
  err_engine_missing: 'The program is no longer installed.',
  err_engine_failed: 'The program reported an error: {detail}',
  err_timeout: 'The conversion took too long.',
  err_cannot_open: 'The document could not be opened.',
  err_crashed: 'The conversion stopped unexpectedly.',
  err_no_output: 'No file was produced.',
  err_failed: 'The conversion failed. {reasons}',
  err_missing_source: 'The file no longer exists.',
  err_missing_folder: 'The folder to save in no longer exists.',
  err_unsupported: '{source} cannot be converted to {target}.',
  err_permission: 'The file cannot be read, or the chosen folder does not allow saving.',
  err_unexpected: 'Unexpected error: {detail}',
  warn_scanned: 'The PDF looks scanned, so the text stayed an image and cannot be edited.',
  warn_pages_failed: 'These pages could not be converted: {pages}.',
  warn_fallback: 'Used {engine}, because something else did not work. {reasons}',
  cleanMetadata: 'Remove hidden data from videos (location, date, title)',
  progress: 'Conversion progress for {name}',
  err_too_large: 'The document is unusually large once unpacked and could freeze the computer.',
  warn_subtitles_lost: 'Some subtitles could not be kept in this format. Try MKV.',
}

const fr: Texts = {
  tagline: 'Déposez un fichier et choisissez son nouveau format. Tout reste sur votre ordinateur.',
  formats: 'PDF, Word (DOCX, DOC, RTF, ODT), Markdown et vidéo (MP4, MKV, AVI, MOV, WEBM, WMV et autres)',
  dropHere: 'Déposez ici',
  dropOrClick: 'Déposez des fichiers ici ou cliquez pour choisir',
  supportedFiles: 'Documents et vidéos',
  allFiles: 'Tous les fichiers',
  foldersSkipped: 'Les dossiers ne peuvent pas être ajoutés. Déposez directement leurs fichiers.',
  language: 'Langue',
  to: 'en',
  newFormat: 'Nouveau format pour {name}',
  convert: 'Convertir',
  convertAll: 'Tout convertir ({count})',
  stop: 'Arrêter',
  remove: 'Retirer de la liste',
  removeFile: 'Retirer {name} de la liste',
  waiting: 'En attente…',
  working: 'En cours…',
  cancelled: 'La conversion a été arrêtée.',
  unknownType: 'Ce type de fichier ne peut pas encore être converti.',
  ready: 'Terminé :',
  open: 'Ouvrir',
  showInFolder: 'Afficher dans le dossier',
  resultMissing: 'Le fichier a été déplacé ou supprimé.',
  saveNextTo: 'Enregistrement à côté du fichier d’origine',
  saveIn: 'Enregistrement dans {folder}',
  change: 'Changer',
  nextToOriginal: 'À côté de l’original',
  engineUsed: 'Les documents Word sont convertis avec {engine}.',
  noOffice:
    'Word, LibreOffice ou WPS est introuvable. DOCX vers PDF fonctionne avec le moteur intégré, mais pas DOC, RTF ni ODT.',
  builtInEngine: 'le moteur intégré',
  help: 'Aide',
  helpSteps: 'Comment utiliser l’application',
  helpStep1: 'Déposez un ou plusieurs fichiers dans la fenêtre, ou cliquez sur la zone du haut pour les choisir.',
  helpStep2: 'Choisissez le nouveau format dans la liste à côté du fichier.',
  helpStep3: 'Cliquez sur « Convertir » et attendez le message vert.',
  helpStep4: 'Cliquez sur « Ouvrir » ou « Afficher dans le dossier ». Le fichier d’origine n’est pas modifié.',
  helpProblems: 'J’ai un problème',
  helpThis: 'Que faire ?',
  helpPrivacy: 'L’application fonctionne sans internet. Vos fichiers ne sont envoyés nulle part.',
  faqLookQ: 'Le document converti est un peu différent',
  faqLookA:
    'Un PDF ne conserve pas la structure du document, le fichier Word est donc une reconstruction. Vérifiez les listes, les tableaux et les en-têtes. Pour Word vers PDF, le résultat le plus fidèle s’obtient avec Microsoft Word installé.',
  faqScannedQ: 'Je ne peux pas modifier le texte du fichier Word obtenu',
  faqScannedA:
    'Le PDF est probablement scanné, c’est-à-dire composé d’images de texte. L’application ne reconnaît pas le texte des images, la page reste donc une image.',
  faqPasswordQ: 'Le fichier est protégé par un mot de passe',
  faqPasswordA:
    'Ouvrez le fichier dans son programme, saisissez le mot de passe, enregistrez une copie sans mot de passe, puis convertissez la copie.',
  faqOfficeQ: 'Les fichiers DOC, RTF ou ODT ne sont pas convertis',
  faqOfficeA:
    'Ils nécessitent Microsoft Word, LibreOffice ou WPS Office sur l’ordinateur. LibreOffice est gratuit. Après l’installation, fermez puis rouvrez l’application.',
  faqSaveQ: 'L’application ne peut pas enregistrer le fichier',
  faqSaveA:
    'Vérifiez l’espace disque et votre droit d’écrire dans le dossier. Vous pouvez choisir un autre dossier avec « Changer », en bas de la fenêtre.',
  faqBrokenQ: 'La conversion affiche une erreur',
  faqBrokenA:
    'Vérifiez d’abord que le fichier d’origine s’ouvre normalement. Sinon, il est endommagé. S’il s’ouvre, fermez-le dans les autres programmes et réessayez.',
  faqSlowQ: 'La conversion vidéo est longue',
  faqSlowA:
    'C’est normal pour les longues vidéos. Les fichiers sont convertis un par un. Vous pouvez continuer à utiliser l’ordinateur, mais ne fermez pas l’application.',
  err_no_video: 'Aucune vidéo trouvée dans le fichier. Il est peut-être endommagé.',
  err_disk_full: 'Le disque est plein.',
  err_video_failed: 'La vidéo n’a pas pu être convertie. {detail}',
  err_password_pdf: 'Le PDF est protégé par un mot de passe.',
  err_password_document: 'Le document est protégé par un mot de passe.',
  err_needs_office: 'Les fichiers {ext} nécessitent Word, LibreOffice ou WPS.',
  err_engine_missing: 'Le programme n’est plus installé.',
  err_engine_failed: 'Le programme a signalé une erreur : {detail}',
  err_timeout: 'La conversion a pris trop de temps.',
  err_cannot_open: 'Le document n’a pas pu être ouvert.',
  err_crashed: 'La conversion s’est arrêtée de façon inattendue.',
  err_no_output: 'Aucun fichier n’a été produit.',
  err_failed: 'La conversion a échoué. {reasons}',
  err_missing_source: 'Le fichier n’existe plus.',
  err_missing_folder: 'Le dossier d’enregistrement n’existe plus.',
  err_unsupported: 'Impossible de convertir {source} en {target}.',
  err_permission: 'Le fichier est illisible ou le dossier choisi n’autorise pas l’enregistrement.',
  err_unexpected: 'Erreur inattendue : {detail}',
  warn_scanned: 'Le PDF semble scanné : le texte est resté une image et n’est pas modifiable.',
  warn_pages_failed: 'Ces pages n’ont pas pu être converties : {pages}.',
  warn_fallback: 'Conversion faite avec {engine}, car autre chose n’a pas fonctionné. {reasons}',
  cleanMetadata: 'Supprimer les données cachées des vidéos (lieu, date, titre)',
  progress: 'Progression de la conversion de {name}',
  err_too_large:
    'Le document est anormalement volumineux une fois décompressé et pourrait bloquer l’ordinateur.',
  warn_subtitles_lost:
    'Certains sous-titres n’ont pas pu être conservés dans ce format. Essayez MKV.',
}

const it: Texts = {
  tagline: 'Trascina un file e scegli in cosa trasformarlo. Tutto resta sul tuo computer.',
  formats: 'PDF, Word (DOCX, DOC, RTF, ODT), Markdown e video (MP4, MKV, AVI, MOV, WEBM, WMV e altri)',
  dropHere: 'Rilascia qui',
  dropOrClick: 'Trascina qui i file o fai clic per sceglierli',
  supportedFiles: 'Documenti e video',
  allFiles: 'Tutti i file',
  foldersSkipped: 'Non è possibile aggiungere cartelle. Trascina direttamente i file che contengono.',
  language: 'Lingua',
  to: 'in',
  newFormat: 'Nuovo formato per {name}',
  convert: 'Converti',
  convertAll: 'Converti tutti ({count})',
  stop: 'Interrompi',
  remove: 'Togli dall’elenco',
  removeFile: 'Togli {name} dall’elenco',
  waiting: 'In attesa…',
  working: 'In corso…',
  cancelled: 'La conversione è stata interrotta.',
  unknownType: 'Questo tipo di file non può ancora essere convertito.',
  ready: 'Pronto:',
  open: 'Apri',
  showInFolder: 'Mostra nella cartella',
  resultMissing: 'Il file è stato spostato o eliminato.',
  saveNextTo: 'Salvataggio accanto al file originale',
  saveIn: 'Salvataggio in {folder}',
  change: 'Cambia',
  nextToOriginal: 'Accanto all’originale',
  engineUsed: 'I documenti Word vengono convertiti con {engine}.',
  noOffice:
    'Word, LibreOffice o WPS non trovato. Da DOCX a PDF funziona con il motore integrato, ma DOC, RTF e ODT no.',
  builtInEngine: 'il motore integrato',
  help: 'Aiuto',
  helpSteps: 'Come usare l’app',
  helpStep1: 'Trascina uno o più file nella finestra, oppure fai clic sull’area in alto per sceglierli.',
  helpStep2: 'Scegli il nuovo formato dall’elenco accanto al file.',
  helpStep3: 'Fai clic su “Converti” e aspetta il messaggio verde.',
  helpStep4: 'Fai clic su “Apri” o “Mostra nella cartella”. Il file originale non viene modificato.',
  helpProblems: 'Ho un problema',
  helpThis: 'Cosa posso fare?',
  helpPrivacy: 'L’app funziona senza internet. I tuoi file non vengono inviati da nessuna parte.',
  faqLookQ: 'Il documento convertito è un po’ diverso',
  faqLookA:
    'Un PDF non conserva la struttura del documento, quindi il file Word è una ricostruzione. Controlla elenchi, tabelle e intestazioni. Da Word a PDF il risultato più fedele si ottiene con Microsoft Word installato.',
  faqScannedQ: 'Non riesco a modificare il testo del file Word ottenuto',
  faqScannedA:
    'Probabilmente il PDF è scansionato, cioè contiene immagini di testo. L’app non riconosce il testo nelle immagini, quindi la pagina resta un’immagine.',
  faqPasswordQ: 'Il file è protetto da password',
  faqPasswordA:
    'Apri il file nel suo programma, inserisci la password, salva una copia senza password, poi converti la copia.',
  faqOfficeQ: 'I file DOC, RTF o ODT non vengono convertiti',
  faqOfficeA:
    'Richiedono Microsoft Word, LibreOffice o WPS Office sul computer. LibreOffice è gratuito. Dopo l’installazione, chiudi e riapri l’app.',
  faqSaveQ: 'L’app non riesce a salvare il file',
  faqSaveA:
    'Controlla che ci sia spazio su disco e di poter scrivere nella cartella. Puoi scegliere un’altra cartella con “Cambia”, in fondo alla finestra.',
  faqBrokenQ: 'La conversione dà errore',
  faqBrokenA:
    'Controlla prima che il file originale si apra normalmente. Se non si apre, è danneggiato. Se si apre, chiudilo negli altri programmi e riprova.',
  faqSlowQ: 'La conversione video richiede molto tempo',
  faqSlowA:
    'È normale per i video lunghi. I file vengono convertiti uno alla volta. Puoi continuare a usare il computer, ma non chiudere l’app.',
  err_no_video: 'Nessun video trovato nel file. Potrebbe essere danneggiato.',
  err_disk_full: 'Il disco è pieno.',
  err_video_failed: 'Impossibile convertire il video. {detail}',
  err_password_pdf: 'Il PDF è protetto da password.',
  err_password_document: 'Il documento è protetto da password.',
  err_needs_office: 'Per i file {ext} serve Word, LibreOffice o WPS installato.',
  err_engine_missing: 'Il programma non è più installato.',
  err_engine_failed: 'Il programma ha segnalato un errore: {detail}',
  err_timeout: 'La conversione ha richiesto troppo tempo.',
  err_cannot_open: 'Impossibile aprire il documento.',
  err_crashed: 'La conversione si è interrotta in modo imprevisto.',
  err_no_output: 'Non è stato prodotto alcun file.',
  err_failed: 'La conversione non è riuscita. {reasons}',
  err_missing_source: 'Il file non esiste più.',
  err_missing_folder: 'La cartella in cui salvare non esiste più.',
  err_unsupported: 'Impossibile convertire {source} in {target}.',
  err_permission: 'Impossibile leggere il file o salvare nella cartella scelta.',
  err_unexpected: 'Errore imprevisto: {detail}',
  warn_scanned: 'Il PDF sembra scansionato: il testo è rimasto un’immagine e non è modificabile.',
  warn_pages_failed: 'Impossibile convertire queste pagine: {pages}.',
  warn_fallback: 'Usato {engine}, perché altro non ha funzionato. {reasons}',
  cleanMetadata: 'Elimina i dati nascosti dai video (posizione, data, titolo)',
  progress: 'Avanzamento della conversione di {name}',
  err_too_large:
    'Il documento è insolitamente grande una volta decompresso e potrebbe bloccare il computer.',
  warn_subtitles_lost:
    'Alcuni sottotitoli non possono essere mantenuti in questo formato. Prova MKV.',
}

const tr: Texts = {
  tagline: 'Bir dosya bırakın ve neye dönüştürüleceğini seçin. Her şey bilgisayarınızda kalır.',
  formats: 'PDF, Word (DOCX, DOC, RTF, ODT), Markdown ve video (MP4, MKV, AVI, MOV, WEBM, WMV ve diğerleri)',
  dropHere: 'Buraya bırakın',
  dropOrClick: 'Dosyaları buraya bırakın veya seçmek için tıklayın',
  supportedFiles: 'Belgeler ve videolar',
  allFiles: 'Tüm dosyalar',
  foldersSkipped: 'Klasörler eklenemez. İçindeki dosyaları doğrudan bırakın.',
  language: 'Dil',
  to: '→',
  newFormat: '{name} için yeni biçim',
  convert: 'Dönüştür',
  convertAll: 'Tümünü dönüştür ({count})',
  stop: 'Durdur',
  remove: 'Listeden çıkar',
  removeFile: '{name} dosyasını listeden çıkar',
  waiting: 'Bekliyor…',
  working: 'Çalışıyor…',
  cancelled: 'Dönüştürme durduruldu.',
  unknownType: 'Bu dosya türü henüz dönüştürülemiyor.',
  ready: 'Hazır:',
  open: 'Aç',
  showInFolder: 'Klasörde göster',
  resultMissing: 'Dosya taşınmış veya silinmiş.',
  saveNextTo: 'Özgün dosyanın yanına kaydediliyor',
  saveIn: 'Kayıt yeri: {folder}',
  change: 'Değiştir',
  nextToOriginal: 'Özgün dosyanın yanı',
  engineUsed: 'Word belgeleri için kullanılan program: {engine}.',
  noOffice:
    'Word, LibreOffice veya WPS bulunamadı. DOCX dosyaları yerleşik motorla PDF’ye dönüştürülür, ancak DOC, RTF ve ODT dönüştürülemez.',
  builtInEngine: 'yerleşik motor',
  help: 'Yardım',
  helpSteps: 'Uygulama nasıl kullanılır',
  helpStep1: 'Pencereye bir veya daha fazla dosya bırakın ya da seçmek için üstteki alana tıklayın.',
  helpStep2: 'Dosyanın yanındaki listeden yeni biçimi seçin.',
  helpStep3: '“Dönüştür” düğmesine tıklayın ve yeşil mesajı bekleyin.',
  helpStep4: '“Aç” veya “Klasörde göster” düğmesine tıklayın. Özgün dosya değişmez.',
  helpProblems: 'Bir sorunum var',
  helpThis: 'Ne yapabilirim?',
  helpPrivacy: 'Uygulama internetsiz çalışır. Dosyalarınız hiçbir yere gönderilmez.',
  faqLookQ: 'Dönüştürülen belge biraz farklı görünüyor',
  faqLookA:
    'PDF, belgenin yapısını saklamaz; bu yüzden Word dosyası yeniden oluşturulur. Listeleri, tabloları ve üst bilgileri kontrol edin. Word’den PDF’ye en doğru sonuç, Microsoft Word yüklüyken alınır.',
  faqScannedQ: 'Oluşan Word dosyasındaki metni düzenleyemiyorum',
  faqScannedA:
    'PDF büyük olasılıkla taranmıştır, yani metnin resimlerini içerir. Uygulama resimlerdeki metni tanımaz, bu yüzden sayfa resim olarak kalır.',
  faqPasswordQ: 'Dosya parola korumalı',
  faqPasswordA:
    'Dosyayı kendi programında açın, parolayı girin, parolasız bir kopya kaydedin ve kopyayı dönüştürün.',
  faqOfficeQ: 'DOC, RTF veya ODT dosyaları dönüştürülmüyor',
  faqOfficeA:
    'Bunlar için bilgisayarda Microsoft Word, LibreOffice veya WPS Office gerekir. LibreOffice ücretsizdir. Yükledikten sonra uygulamayı kapatıp yeniden açın.',
  faqSaveQ: 'Uygulama dosyayı kaydedemiyor',
  faqSaveA:
    'Diskte yer olduğunu ve klasöre yazma izniniz olduğunu kontrol edin. Pencerenin altındaki “Değiştir” ile başka bir klasör seçebilirsiniz.',
  faqBrokenQ: 'Dönüştürme hata veriyor',
  faqBrokenA:
    'Önce özgün dosyanın normal açıldığını kontrol edin. Açılmıyorsa dosya bozuktur. Açılıyorsa diğer programlarda kapatıp yeniden deneyin.',
  faqSlowQ: 'Video dönüştürme uzun sürüyor',
  faqSlowA:
    'Uzun videolarda bu normaldir. Dosyalar sırayla dönüştürülür. Bu sırada bilgisayarı kullanabilirsiniz, ancak uygulamayı kapatmayın.',
  err_no_video: 'Dosyada video bulunamadı. Dosya bozuk olabilir.',
  err_disk_full: 'Disk dolu.',
  err_video_failed: 'Video dönüştürülemedi. {detail}',
  err_password_pdf: 'PDF parola korumalı.',
  err_password_document: 'Belge parola korumalı.',
  err_needs_office: '{ext} dosyaları için Word, LibreOffice veya WPS yüklü olmalıdır.',
  err_engine_missing: 'Program artık yüklü değil.',
  err_engine_failed: 'Program hata verdi: {detail}',
  err_timeout: 'Dönüştürme çok uzun sürdü.',
  err_cannot_open: 'Belge açılamadı.',
  err_crashed: 'Dönüştürme beklenmedik şekilde durdu.',
  err_no_output: 'Dosya oluşturulamadı.',
  err_failed: 'Dönüştürme başarısız oldu. {reasons}',
  err_missing_source: 'Dosya artık yok.',
  err_missing_folder: 'Kayıt klasörü artık yok.',
  err_unsupported: '{source} dosyası {target} biçimine dönüştürülemez.',
  err_permission: 'Dosya okunamıyor veya seçilen klasöre kaydedilemiyor.',
  err_unexpected: 'Beklenmeyen hata: {detail}',
  warn_scanned: 'PDF taranmış görünüyor; metin resim olarak kaldı ve düzenlenemez.',
  warn_pages_failed: 'Şu sayfalar dönüştürülemedi: {pages}.',
  warn_fallback: 'Başka bir yöntem çalışmadığı için {engine} kullanıldı. {reasons}',
  cleanMetadata: 'Videolardaki gizli verileri sil (konum, tarih, başlık)',
  progress: '{name} için dönüştürme ilerlemesi',
  err_too_large: 'Belge açıldığında olağan dışı büyük ve bilgisayarı dondurabilir.',
  warn_subtitles_lost: 'Bazı altyazılar bu biçimde korunamadı. MKV’yi deneyin.',
}

export const LANGUAGES = {
  ro: 'Română',
  en: 'English',
  fr: 'Français',
  it: 'Italiano',
  tr: 'Türkçe',
}
export type Language = keyof typeof LANGUAGES

const TEXTS: Record<Language, Texts> = { ro, en, fr, it, tr }

export function isLanguage(value: string): value is Language {
  return Object.hasOwn(LANGUAGES, value)
}

export interface Problem {
  code: string
  params: Record<string, unknown>
}

interface Reason extends Problem {
  engine: string
}

export type Translate = (key: TextKey, params?: Record<string, unknown>) => string

export function translator(language: Language): Translate {
  const texts = TEXTS[language]
  return (key, params = {}) =>
    texts[key].replace(/\{(\w+)\}/g, (_, name: string) => String(params[name] ?? '')).trim()
}

const ENGINE_NAMES: Record<string, string> = {
  word: 'Microsoft Word',
  libreoffice: 'LibreOffice',
  wps: 'WPS Office',
  pdf2docx: 'pdf2docx',
}

export function engineName(t: Translate, engine: string): string {
  return ENGINE_NAMES[engine] ?? t('builtInEngine')
}

/** Transformă o eroare sau un avertisment din Python într-un text în limba aleasă. */
export function describeProblem(t: Translate, prefix: 'err' | 'warn', problem: Problem): string {
  const params = { ...problem.params }
  if (typeof params.engine === 'string') params.engine = engineName(t, params.engine)
  if (Array.isArray(params.reasons)) {
    params.reasons = (params.reasons as Reason[])
      .map((reason) => `${engineName(t, reason.engine)}: ${describeProblem(t, 'err', reason)}`)
      .join(' ')
  }
  return t(`${prefix}_${problem.code}` as TextKey, params)
}

export const FAQ = ['Look', 'Scanned', 'Password', 'Office', 'Save', 'Broken', 'Slow'] as const
export type Topic = (typeof FAQ)[number]

/** Ce întrebare din Ajutor explică problema. */
export function topicFor(problem: Problem): Topic {
  switch (problem.code) {
    case 'password_pdf':
    case 'password_document':
      return 'Password'
    case 'needs_office':
    case 'engine_missing':
      return 'Office'
    case 'permission':
    case 'disk_full':
    case 'missing_folder':
      return 'Save'
    case 'scanned':
      return 'Scanned'
    case 'fallback':
      return 'Look'
    default:
      return 'Broken'
  }
}
