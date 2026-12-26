/** Toate textele aplicației. Româna este limba implicită. */
const ro = {
  tagline:
    'Trageți un fișier în fereastră și alegeți noul format. Toate datele rămân pe calculator.',
  formats: 'PDF, Word, Excel, PowerPoint, text, imagini, audio, video și arhive',
  dropHere: 'Eliberați fișierele aici',
  dropOrClick: 'Trageți fișiere aici sau faceți clic pentru selectare',
  supportedFiles: 'Fișiere acceptate',
  allFiles: 'Toate fișierele',
  foldersSkipped: 'Folderele nu pot fi adăugate. Trageți direct fișierele din ele.',
  language: 'Limba',
  to: 'în',
  newFormat: 'Format nou pentru {name}',
  convert: 'Convertire',
  convertAll: 'Convertire toate ({count})',
  stop: 'Oprire',
  remove: 'Eliminare din listă',
  removeFile: 'Eliminare din listă: {name}',
  waiting: 'În așteptare…',
  working: 'În lucru…',
  cancelled: 'Conversia a fost oprită.',
  unknownType: 'Acest tip de fișier nu este acceptat.',
  ready: 'Finalizat:',
  open: 'Deschidere',
  showInFolder: 'Afișare în folder',
  resultMissing: 'Fișierul a fost mutat sau șters.',
  saveNextTo: 'Salvare lângă fișierul original',
  saveIn: 'Salvare în {folder}',
  change: 'Modificare',
  nextToOriginal: 'Lângă original',
  engineUsed: 'Pentru documente Word se folosește {engine}.',
  noOffice:
    'Nu a fost găsit Microsoft Office, LibreOffice sau WPS. Majoritatea conversiilor funcționează, dar DOC, XLS, PPT, ODS și ODP nu sunt disponibile, iar PowerPoint nu poate fi convertit în PDF sau imagini.',
  builtInEngine: 'motorul inclus',
  help: 'Ajutor',
  helpSteps: 'Utilizarea aplicației',
  helpStep1:
    'Trageți unul sau mai multe fișiere în fereastră ori faceți clic pe zona de sus pentru a le selecta.',
  helpStep2: 'Alegeți noul format din lista de lângă fișier.',
  helpStep3: 'Apăsați „Convertire” și așteptați mesajul verde.',
  helpStep4: 'Apăsați „Deschidere” sau „Afișare în folder”. Fișierul original rămâne neschimbat.',
  helpProblems: 'Probleme frecvente',
  helpThis: 'Detalii',
  helpPrivacy: 'Aplicația funcționează fără internet. Fișierele nu sunt trimise nicăieri.',
  faqLookQ: 'Documentul convertit arată puțin diferit',
  faqLookA:
    'Un PDF nu păstrează structura documentului, așa că rezultatul este o reconstrucție. Verificați listele, tabelele și antetele. TXT și MD păstrează doar textul, fără imagini. În Excel și CSV ajung doar tabelele. Un GIF cuprinde primele 30 de secunde din video. Pentru documente Office, rezultatul cel mai fidel se obține cu Microsoft Office instalat.',
  faqScannedQ: 'Textul din PDF scanat sau din imagini are greșeli',
  faqScannedA:
    'Textul din imagini este recunoscut automat, în limba aleasă în aplicație și în engleză. Pentru un document în altă limbă, schimbați întâi limba aplicației. O imagine clară și dreaptă dă rezultate mai bune. Scrisul de mână nu este recunoscut.',
  faqPasswordQ: 'Fișierul este protejat cu parolă',
  faqPasswordA:
    'Deschideți fișierul în programul lui, introduceți parola, salvați o copie fără parolă, apoi convertiți copia. La arhive, parola se introduce direct în aplicație.',
  faqOfficeQ: 'Unele formate Office nu sunt disponibile',
  faqOfficeA:
    'Pentru DOC, XLS, PPT, ODS și ODP și pentru PowerPoint în PDF este necesar Microsoft Office, LibreOffice sau WPS Office. LibreOffice este gratuit. După instalare, închideți și redeschideți aplicația.',
  faqSaveQ: 'Fișierul nu poate fi salvat',
  faqSaveA:
    'Verificați spațiul liber pe disc și dreptul de scriere în folder. Alt folder se poate alege cu „Modificare”, în partea de jos a ferestrei.',
  faqBrokenQ: 'Conversia afișează o eroare',
  faqBrokenA:
    'Verificați întâi dacă fișierul original se deschide normal. Dacă nu se deschide, este deteriorat. Dacă se deschide, închideți-l în celelalte programe și încercați din nou.',
  faqSlowQ: 'Conversia video durează mult',
  faqSlowA:
    'Este normal pentru filme lungi. Fișierele se convertesc pe rând. Calculatorul poate fi folosit între timp, dar aplicația trebuie să rămână deschisă.',
  err_no_video: 'Fișierul nu conține video sau este deteriorat.',
  err_disk_full: 'Spațiul de pe disc este insuficient.',
  err_video_failed: 'Conversia video nu a reușit. {detail}',
  err_password_pdf: 'PDF-ul este protejat cu parolă.',
  err_password_document: 'Documentul este protejat cu parolă.',
  err_needs_office: 'Pentru formatul {ext} este necesar Microsoft Office, LibreOffice sau WPS.',
  err_engine_missing: 'Programul nu mai este instalat.',
  err_engine_failed: 'Programul a raportat o eroare: {detail}',
  err_timeout: 'Conversia a durat prea mult.',
  err_cannot_open: 'Documentul nu a putut fi deschis.',
  err_crashed: 'Conversia s-a oprit neașteptat.',
  err_no_output: 'Nu a fost creat niciun fișier.',
  err_failed: 'Conversia nu a reușit. {reasons}',
  err_missing_source: 'Fișierul nu mai există.',
  err_missing_folder: 'Folderul de salvare nu mai există.',
  err_unsupported: 'Conversia din {source} în {target} nu este acceptată.',
  err_permission: 'Fișierul nu poate fi citit sau folderul ales nu permite salvarea.',
  err_unexpected: 'Eroare neașteptată: {detail}',
  warn_scanned: 'PDF-ul pare scanat, dar textul nu a putut fi recunoscut, deci a rămas imagine.',
  warn_pages_failed: 'Paginile următoare nu au putut fi convertite: {pages}.',
  warn_fallback:
    'Conversia a fost făcută cu {engine}, pentru că altă metodă nu a funcționat. {reasons}',
  cleanMetadata: 'Ștergerea datelor ascunse din video și imagini (locație, dată, titlu)',
  progress: 'Progresul conversiei pentru {name}',
  err_too_large: 'Fișierul este neobișnuit de mare și ar putea bloca calculatorul.',
  warn_subtitles_lost:
    'Unele subtitrări nu au putut fi păstrate în acest format. Se recomandă MKV.',
  err_no_text: 'PDF-ul nu conține text sau textul din imagini nu a putut fi recunoscut.',
  warn_pictures_lost: 'Imaginile nu au fost păstrate, pentru că formatul MD conține doar text.',
  groupDocuments: 'Documente',
  groupTables: 'Tabele',
  groupSlides: 'Prezentări',
  groupImages: 'Imagini',
  groupVideo: 'Video',
  groupAudio: 'Audio',
  mergeImages: 'Un singur PDF din imagini ({count})',
  mergedName: 'Imagini',
  mergedFrom: 'Din: {names}',
  err_no_audio: 'Fișierul nu are sunet.',
  err_no_tables: 'Documentul nu conține tabele.',
  err_image_too_big: 'Imaginea este prea mare pentru formatul {target}.',
  warn_ocr: 'Textul a fost recunoscut automat din imagini. Se recomandă verificarea lui.',
  warn_first_frame: 'Imaginea este animată, iar formatul ales păstrează doar primul cadru.',
  warn_gif_shortened: 'GIF-ul cuprinde doar primele {seconds} de secunde.',
  extract: 'Dezarhivare',
  folder: 'Folder',
  pack: 'Arhivare',
  groupArchives: 'Arhive',
  packFiles: 'O singură arhivă ({count})',
  packedName: 'Arhivă',
  password: 'Parola arhivei',
  passwordFor: 'Parola pentru {name}',
  continue: 'Continuare',
  continueAnyway: 'Continuare oricum',
  faqArchiveQ: 'Arhive: dezarhivare, RAR și avertismente',
  faqArchiveA:
    '„Dezarhivare” creează un folder nou, cu numele arhivei. Arhivele RAR pot fi citite, dar nu și create, pentru că formatul aparține WinRAR. Arhivele noi nu au parolă. Dacă o arhivă mică se extinde neobișnuit de mult, aplicația cere confirmarea: continuați doar dacă aveți încredere în sursa ei. Linkurile și fișierele care ar ajunge în afara folderului ales sunt omise.',
  err_password_archive: 'Arhiva este protejată cu parolă. Introduceți parola pentru a continua.',
  err_wrong_password: 'Parola nu este corectă sau arhiva este deteriorată.',
  err_bad_archive: 'Arhiva este deteriorată sau incompletă.',
  err_archive_method: 'Arhiva folosește o metodă de comprimare care nu este acceptată.',
  err_suspicious_archive:
    'Arhiva are un conținut neobișnuit de mare față de dimensiunea ei și ar putea umple discul. Continuați doar dacă aveți încredere în sursa ei.',
  warn_entries_skipped: 'Elemente omise din motive de siguranță: {count}.',
  warn_password_removed: 'Rezultatul nu mai este protejat cu parolă.',
}

export type TextKey = keyof typeof ro
type Texts = Record<TextKey, string>

const en: Texts = {
  tagline: 'Drop a file and choose the new format. All data stays on the computer.',
  formats: 'PDF, Word, Excel, PowerPoint, text, images, audio, video and archives',
  dropHere: 'Drop it here',
  dropOrClick: 'Drop files here or click to choose',
  supportedFiles: 'Supported files',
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
  unknownType: 'This type of file is not supported.',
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
    'Microsoft Office, LibreOffice or WPS was not found. Most conversions work, but DOC, XLS, PPT, ODS and ODP are not available, and PowerPoint cannot be converted to PDF or images.',
  builtInEngine: 'the built-in engine',
  help: 'Help',
  helpSteps: 'Using the application',
  helpStep1: 'Drop one or more files into the window, or click the area at the top to choose them.',
  helpStep2: 'Select the new format from the list next to the file.',
  helpStep3: 'Click “Convert” and wait for the green message.',
  helpStep4: 'Click “Open” or “Show in folder”. The original file is not changed.',
  helpProblems: 'Common problems',
  helpThis: 'Details',
  helpPrivacy: 'The application works without internet. Files are not sent anywhere.',
  faqLookQ: 'The converted document looks slightly different',
  faqLookA:
    'A PDF does not keep the structure of the document, so the result is a reconstruction. Check lists, tables and headers. TXT and MD keep only the text, without images. Excel and CSV receive only the tables. A GIF contains the first 30 seconds of the video. For Office documents, the most faithful result is obtained with Microsoft Office installed.',
  faqScannedQ: 'The text from a scanned PDF or an image has mistakes',
  faqScannedA:
    'Text in images is recognised automatically, in the language selected in the application and in English. For a document in another language, change the application language first. A clear, straight image gives better results. Handwriting is not recognised.',
  faqPasswordQ: 'The file is protected with a password',
  faqPasswordA:
    'Open the file in its own program, enter the password, save a copy without a password, then convert the copy. For archives, the password is entered directly in the application.',
  faqOfficeQ: 'Some Office formats are not available',
  faqOfficeA:
    'DOC, XLS, PPT, ODS and ODP, and PowerPoint to PDF, require Microsoft Office, LibreOffice or WPS Office. LibreOffice is free. After installing it, close and reopen the application.',
  faqSaveQ: 'The file cannot be saved',
  faqSaveA:
    'Check the free disk space and the permission to write in the folder. Another folder can be selected with “Change” at the bottom of the window.',
  faqBrokenQ: 'The conversion shows an error',
  faqBrokenA:
    'First check that the original file opens normally. If it does not, it is damaged. If it does, close it in other programs and try again.',
  faqSlowQ: 'Video conversion takes a long time',
  faqSlowA:
    'This is normal for long videos. Files are converted one at a time. The computer can be used in the meantime, but the application must stay open.',
  err_no_video: 'No video was found in the file. It may be damaged.',
  err_disk_full: 'The disk is full.',
  err_video_failed: 'The video could not be converted. {detail}',
  err_password_pdf: 'The PDF is protected with a password.',
  err_password_document: 'The document is protected with a password.',
  err_needs_office: 'The {ext} format requires Microsoft Office, LibreOffice or WPS.',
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
  warn_scanned:
    'The PDF looks scanned, but its text could not be recognised, so it stayed an image.',
  warn_pages_failed: 'These pages could not be converted: {pages}.',
  warn_fallback:
    'The conversion was done with {engine}, because another method did not work. {reasons}',
  cleanMetadata: 'Remove hidden data from videos and images (location, date, title)',
  progress: 'Conversion progress for {name}',
  err_too_large: 'The file is unusually large and could freeze the computer.',
  warn_subtitles_lost: 'Some subtitles could not be kept in this format. MKV is recommended.',
  err_no_text: 'The PDF contains no text, or the text in its images could not be recognised.',
  warn_pictures_lost: 'Images were not kept, because the MD format contains only text.',
  groupDocuments: 'Documents',
  groupTables: 'Tables',
  groupSlides: 'Presentations',
  groupImages: 'Images',
  groupVideo: 'Video',
  groupAudio: 'Audio',
  mergeImages: 'One PDF from images ({count})',
  mergedName: 'Images',
  mergedFrom: 'From: {names}',
  err_no_audio: 'The file has no sound.',
  err_no_tables: 'The document contains no tables.',
  err_image_too_big: 'The image is too large for the {target} format.',
  warn_ocr: 'The text was recognised automatically from images. Checking it is recommended.',
  warn_first_frame: 'The image is animated, and the chosen format keeps only the first frame.',
  warn_gif_shortened: 'The GIF contains only the first {seconds} seconds.',
  extract: 'Extract',
  folder: 'Folder',
  pack: 'Create archive',
  groupArchives: 'Archives',
  packFiles: 'One archive ({count})',
  packedName: 'Archive',
  password: 'Archive password',
  passwordFor: 'Password for {name}',
  continue: 'Continue',
  continueAnyway: 'Continue anyway',
  faqArchiveQ: 'Archives: extraction, RAR and warnings',
  faqArchiveA:
    '“Extract” creates a new folder with the name of the archive. RAR archives can be read but not created, because the format belongs to WinRAR. New archives have no password. If a small archive expands unusually much, the application asks for confirmation: continue only if its source is trusted. Links and files that would end up outside the chosen folder are skipped.',
  err_password_archive:
    'The archive is protected with a password. Enter the password to continue.',
  err_wrong_password: 'The password is not correct, or the archive is damaged.',
  err_bad_archive: 'The archive is damaged or incomplete.',
  err_archive_method: 'The archive uses a compression method that is not supported.',
  err_suspicious_archive:
    'The contents of the archive are unusually large for its size and could fill the disk. Continue only if its source is trusted.',
  warn_entries_skipped: 'Items skipped for safety: {count}.',
  warn_password_removed: 'The result is no longer protected with a password.',
}

const fr: Texts = {
  tagline:
    'Déposez un fichier et choisissez son nouveau format. Toutes les données restent sur l’ordinateur.',
  formats: 'PDF, Word, Excel, PowerPoint, texte, images, audio, vidéo et archives',
  dropHere: 'Déposez ici',
  dropOrClick: 'Déposez des fichiers ici ou cliquez pour choisir',
  supportedFiles: 'Fichiers pris en charge',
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
  unknownType: 'Ce type de fichier n’est pas pris en charge.',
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
    'Microsoft Office, LibreOffice ou WPS est introuvable. La plupart des conversions fonctionnent, mais DOC, XLS, PPT, ODS et ODP ne sont pas disponibles et PowerPoint ne peut pas être converti en PDF ou en images.',
  builtInEngine: 'le moteur intégré',
  help: 'Aide',
  helpSteps: 'Utilisation de l’application',
  helpStep1: 'Déposez un ou plusieurs fichiers dans la fenêtre, ou cliquez sur la zone du haut pour les choisir.',
  helpStep2: 'Choisissez le nouveau format dans la liste à côté du fichier.',
  helpStep3: 'Cliquez sur « Convertir » et attendez le message vert.',
  helpStep4: 'Cliquez sur « Ouvrir » ou « Afficher dans le dossier ». Le fichier d’origine n’est pas modifié.',
  helpProblems: 'Problèmes fréquents',
  helpThis: 'Détails',
  helpPrivacy: 'L’application fonctionne sans internet. Les fichiers ne sont envoyés nulle part.',
  faqLookQ: 'Le document converti est légèrement différent',
  faqLookA:
    'Un PDF ne conserve pas la structure du document, le résultat est donc une reconstruction. Vérifiez les listes, les tableaux et les en-têtes. TXT et MD ne gardent que le texte, sans images. Excel et CSV ne reçoivent que les tableaux. Un GIF contient les 30 premières secondes de la vidéo. Pour les documents Office, le résultat le plus fidèle s’obtient avec Microsoft Office installé.',
  faqScannedQ: 'Le texte d’un PDF scanné ou d’une image contient des erreurs',
  faqScannedA:
    'Le texte des images est reconnu automatiquement, dans la langue choisie dans l’application et en anglais. Pour un document dans une autre langue, changez d’abord la langue de l’application. Une image nette et droite donne de meilleurs résultats. L’écriture manuscrite n’est pas reconnue.',
  faqPasswordQ: 'Le fichier est protégé par un mot de passe',
  faqPasswordA:
    'Ouvrez le fichier dans son programme, saisissez le mot de passe, enregistrez une copie sans mot de passe, puis convertissez la copie. Pour les archives, le mot de passe se saisit directement dans l’application.',
  faqOfficeQ: 'Certains formats Office ne sont pas disponibles',
  faqOfficeA:
    'DOC, XLS, PPT, ODS et ODP, ainsi que PowerPoint vers PDF, nécessitent Microsoft Office, LibreOffice ou WPS Office. LibreOffice est gratuit. Après l’installation, fermez puis rouvrez l’application.',
  faqSaveQ: 'Le fichier ne peut pas être enregistré',
  faqSaveA:
    'Vérifiez l’espace disque et votre droit d’écrire dans le dossier. Vous pouvez choisir un autre dossier avec « Changer », en bas de la fenêtre.',
  faqBrokenQ: 'La conversion affiche une erreur',
  faqBrokenA:
    'Vérifiez d’abord que le fichier d’origine s’ouvre normalement. Sinon, il est endommagé. S’il s’ouvre, fermez-le dans les autres programmes et réessayez.',
  faqSlowQ: 'La conversion vidéo est longue',
  faqSlowA:
    'C’est normal pour les longues vidéos. Les fichiers sont convertis un par un. L’ordinateur reste utilisable, mais l’application doit rester ouverte.',
  err_no_video: 'Aucune vidéo trouvée dans le fichier. Il est peut-être endommagé.',
  err_disk_full: 'Le disque est plein.',
  err_video_failed: 'La vidéo n’a pas pu être convertie. {detail}',
  err_password_pdf: 'Le PDF est protégé par un mot de passe.',
  err_password_document: 'Le document est protégé par un mot de passe.',
  err_needs_office: 'Le format {ext} nécessite Microsoft Office, LibreOffice ou WPS.',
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
  warn_scanned:
    'Le PDF semble scanné, mais son texte n’a pas pu être reconnu. Il est donc resté une image.',
  warn_pages_failed: 'Ces pages n’ont pas pu être converties : {pages}.',
  warn_fallback:
    'Conversion effectuée avec {engine}, car une autre méthode n’a pas fonctionné. {reasons}',
  cleanMetadata: 'Supprimer les données cachées des vidéos et des images (lieu, date, titre)',
  progress: 'Progression de la conversion de {name}',
  err_too_large: 'Le fichier est anormalement volumineux et pourrait bloquer l’ordinateur.',
  warn_subtitles_lost:
    'Certains sous-titres n’ont pas pu être conservés dans ce format. MKV est recommandé.',
  err_no_text: 'Le PDF ne contient pas de texte, ou le texte des images n’a pas pu être reconnu.',
  warn_pictures_lost:
    'Les images n’ont pas été conservées, car le format MD ne contient que du texte.',
  groupDocuments: 'Documents',
  groupTables: 'Tableaux',
  groupSlides: 'Présentations',
  groupImages: 'Images',
  groupVideo: 'Vidéo',
  groupAudio: 'Audio',
  mergeImages: 'Un seul PDF avec les images ({count})',
  mergedName: 'Images',
  mergedFrom: 'À partir de : {names}',
  err_no_audio: 'Le fichier n’a pas de son.',
  err_no_tables: 'Le document ne contient pas de tableaux.',
  err_image_too_big: 'L’image est trop grande pour le format {target}.',
  warn_ocr:
    'Le texte a été reconnu automatiquement à partir d’images. Une vérification est recommandée.',
  warn_first_frame: 'L’image est animée et le format choisi ne garde que la première image.',
  warn_gif_shortened: 'Le GIF ne contient que les {seconds} premières secondes.',
  extract: 'Extraire',
  folder: 'Dossier',
  pack: 'Archiver',
  groupArchives: 'Archives',
  packFiles: 'Une seule archive ({count})',
  packedName: 'Archive',
  password: 'Mot de passe de l’archive',
  passwordFor: 'Mot de passe pour {name}',
  continue: 'Continuer',
  continueAnyway: 'Continuer quand même',
  faqArchiveQ: 'Archives : extraction, RAR et avertissements',
  faqArchiveA:
    '« Extraire » crée un nouveau dossier portant le nom de l’archive. Les archives RAR peuvent être lues, mais pas créées, car le format appartient à WinRAR. Les nouvelles archives n’ont pas de mot de passe. Si une petite archive occupe une place inhabituelle une fois extraite, l’application demande une confirmation : continuez uniquement si sa source est fiable. Les liens et les fichiers qui sortiraient du dossier choisi sont ignorés.',
  err_password_archive:
    'L’archive est protégée par un mot de passe. Saisissez-le pour continuer.',
  err_wrong_password: 'Le mot de passe est incorrect ou l’archive est endommagée.',
  err_bad_archive: 'L’archive est endommagée ou incomplète.',
  err_archive_method: 'L’archive utilise une méthode de compression non prise en charge.',
  err_suspicious_archive:
    'Le contenu de l’archive est anormalement volumineux par rapport à sa taille et pourrait remplir le disque. Continuez uniquement si sa source est fiable.',
  warn_entries_skipped: 'Éléments ignorés par sécurité : {count}.',
  warn_password_removed: 'Le résultat n’est plus protégé par un mot de passe.',
}

const it: Texts = {
  tagline: 'Trascinare un file e scegliere il nuovo formato. Tutti i dati restano sul computer.',
  formats: 'PDF, Word, Excel, PowerPoint, testo, immagini, audio, video e archivi',
  dropHere: 'Rilasciare qui',
  dropOrClick: 'Trascinare qui i file o fare clic per sceglierli',
  supportedFiles: 'File supportati',
  allFiles: 'Tutti i file',
  foldersSkipped:
    'Non è possibile aggiungere cartelle. Trascinare direttamente i file che contengono.',
  language: 'Lingua',
  to: 'in',
  newFormat: 'Nuovo formato per {name}',
  convert: 'Converti',
  convertAll: 'Converti tutti ({count})',
  stop: 'Interrompi',
  remove: 'Rimuovi dall’elenco',
  removeFile: 'Rimuovi {name} dall’elenco',
  waiting: 'In attesa…',
  working: 'In corso…',
  cancelled: 'La conversione è stata interrotta.',
  unknownType: 'Questo tipo di file non è supportato.',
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
    'Microsoft Office, LibreOffice o WPS non trovato. La maggior parte delle conversioni funziona, ma DOC, XLS, PPT, ODS e ODP non sono disponibili e PowerPoint non può essere convertito in PDF o immagini.',
  builtInEngine: 'il motore integrato',
  help: 'Aiuto',
  helpSteps: 'Utilizzo dell’applicazione',
  helpStep1:
    'Trascinare uno o più file nella finestra, oppure fare clic sull’area in alto per sceglierli.',
  helpStep2: 'Scegliere il nuovo formato dall’elenco accanto al file.',
  helpStep3: 'Fare clic su “Converti” e attendere il messaggio verde.',
  helpStep4:
    'Fare clic su “Apri” o “Mostra nella cartella”. Il file originale non viene modificato.',
  helpProblems: 'Problemi frequenti',
  helpThis: 'Dettagli',
  helpPrivacy:
    'L’applicazione funziona senza internet. I file non vengono inviati da nessuna parte.',
  faqLookQ: 'Il documento convertito è leggermente diverso',
  faqLookA:
    'Un PDF non conserva la struttura del documento, quindi il risultato è una ricostruzione. Controllare elenchi, tabelle e intestazioni. TXT e MD conservano solo il testo, senza immagini. In Excel e CSV arrivano solo le tabelle. Una GIF contiene i primi 30 secondi del video. Per i documenti Office il risultato più fedele si ottiene con Microsoft Office installato.',
  faqScannedQ: 'Il testo di un PDF scansionato o di un’immagine contiene errori',
  faqScannedA:
    'Il testo nelle immagini viene riconosciuto automaticamente, nella lingua scelta nell’applicazione e in inglese. Per un documento in un’altra lingua, cambiare prima la lingua dell’applicazione. Un’immagine nitida e dritta dà risultati migliori. La scrittura a mano non viene riconosciuta.',
  faqPasswordQ: 'Il file è protetto da password',
  faqPasswordA:
    'Aprire il file nel suo programma, inserire la password, salvare una copia senza password, poi convertire la copia. Per gli archivi, la password si inserisce direttamente nell’applicazione.',
  faqOfficeQ: 'Alcuni formati Office non sono disponibili',
  faqOfficeA:
    'DOC, XLS, PPT, ODS e ODP, e la conversione da PowerPoint a PDF, richiedono Microsoft Office, LibreOffice o WPS Office. LibreOffice è gratuito. Dopo l’installazione, chiudere e riaprire l’applicazione.',
  faqSaveQ: 'Il file non può essere salvato',
  faqSaveA:
    'Controllare lo spazio libero su disco e il permesso di scrittura nella cartella. Un’altra cartella si può scegliere con “Cambia”, in fondo alla finestra.',
  faqBrokenQ: 'La conversione mostra un errore',
  faqBrokenA:
    'Controllare prima che il file originale si apra normalmente. Se non si apre, è danneggiato. Se si apre, chiuderlo negli altri programmi e riprovare.',
  faqSlowQ: 'La conversione video richiede molto tempo',
  faqSlowA:
    'È normale per i video lunghi. I file vengono convertiti uno alla volta. Il computer può essere usato nel frattempo, ma l’applicazione deve restare aperta.',
  err_no_video: 'Nessun video trovato nel file. Potrebbe essere danneggiato.',
  err_disk_full: 'Il disco è pieno.',
  err_video_failed: 'Impossibile convertire il video. {detail}',
  err_password_pdf: 'Il PDF è protetto da password.',
  err_password_document: 'Il documento è protetto da password.',
  err_needs_office: 'Il formato {ext} richiede Microsoft Office, LibreOffice o WPS.',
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
  warn_scanned:
    'Il PDF sembra scansionato, ma il testo non è stato riconosciuto ed è rimasto un’immagine.',
  warn_pages_failed: 'Impossibile convertire queste pagine: {pages}.',
  warn_fallback:
    'Conversione eseguita con {engine}, perché un altro metodo non ha funzionato. {reasons}',
  cleanMetadata: 'Elimina i dati nascosti da video e immagini (posizione, data, titolo)',
  progress: 'Avanzamento della conversione di {name}',
  err_too_large: 'Il file è insolitamente grande e potrebbe bloccare il computer.',
  warn_subtitles_lost:
    'Alcuni sottotitoli non possono essere mantenuti in questo formato. Si consiglia MKV.',
  err_no_text:
    'Il PDF non contiene testo, oppure il testo nelle immagini non è stato riconosciuto.',
  warn_pictures_lost:
    'Le immagini non sono state conservate, perché il formato MD contiene solo testo.',
  groupDocuments: 'Documenti',
  groupTables: 'Tabelle',
  groupSlides: 'Presentazioni',
  groupImages: 'Immagini',
  groupVideo: 'Video',
  groupAudio: 'Audio',
  mergeImages: 'Un solo PDF dalle immagini ({count})',
  mergedName: 'Immagini',
  mergedFrom: 'Da: {names}',
  err_no_audio: 'Il file non ha audio.',
  err_no_tables: 'Il documento non contiene tabelle.',
  err_image_too_big: 'L’immagine è troppo grande per il formato {target}.',
  warn_ocr:
    'Il testo è stato riconosciuto automaticamente dalle immagini. Si consiglia di verificarlo.',
  warn_first_frame: 'L’immagine è animata e il formato scelto conserva solo il primo fotogramma.',
  warn_gif_shortened: 'La GIF contiene solo i primi {seconds} secondi.',
  extract: 'Estrai',
  folder: 'Cartella',
  pack: 'Crea archivio',
  groupArchives: 'Archivi',
  packFiles: 'Un solo archivio ({count})',
  packedName: 'Archivio',
  password: 'Password dell’archivio',
  passwordFor: 'Password per {name}',
  continue: 'Continua',
  continueAnyway: 'Continua comunque',
  faqArchiveQ: 'Archivi: estrazione, RAR e avvisi',
  faqArchiveA:
    '“Estrai” crea una nuova cartella con il nome dell’archivio. Gli archivi RAR possono essere letti ma non creati, perché il formato appartiene a WinRAR. I nuovi archivi non hanno password. Se un archivio piccolo si espande in modo insolito, l’applicazione chiede conferma: continuare solo se la fonte è affidabile. I collegamenti e i file che finirebbero fuori dalla cartella scelta vengono ignorati.',
  err_password_archive: 'L’archivio è protetto da password. Inserire la password per continuare.',
  err_wrong_password: 'La password non è corretta o l’archivio è danneggiato.',
  err_bad_archive: 'L’archivio è danneggiato o incompleto.',
  err_archive_method: 'L’archivio usa un metodo di compressione non supportato.',
  err_suspicious_archive:
    'Il contenuto dell’archivio è insolitamente grande rispetto alla sua dimensione e potrebbe riempire il disco. Continuare solo se la fonte è affidabile.',
  warn_entries_skipped: 'Elementi ignorati per sicurezza: {count}.',
  warn_password_removed: 'Il risultato non è più protetto da password.',
}

const tr: Texts = {
  tagline: 'Bir dosya bırakın ve yeni biçimi seçin. Tüm veriler bilgisayarda kalır.',
  formats: 'PDF, Word, Excel, PowerPoint, metin, resim, ses, video ve arşivler',
  dropHere: 'Buraya bırakın',
  dropOrClick: 'Dosyaları buraya bırakın veya seçmek için tıklayın',
  supportedFiles: 'Desteklenen dosyalar',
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
  working: 'İşleniyor…',
  cancelled: 'Dönüştürme durduruldu.',
  unknownType: 'Bu dosya türü desteklenmiyor.',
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
    'Microsoft Office, LibreOffice veya WPS bulunamadı. Dönüştürmelerin çoğu çalışır, ancak DOC, XLS, PPT, ODS ve ODP kullanılamaz ve PowerPoint, PDF’ye veya resme dönüştürülemez.',
  builtInEngine: 'yerleşik motor',
  help: 'Yardım',
  helpSteps: 'Uygulamanın kullanımı',
  helpStep1: 'Pencereye bir veya daha fazla dosya bırakın ya da seçmek için üstteki alana tıklayın.',
  helpStep2: 'Dosyanın yanındaki listeden yeni biçimi seçin.',
  helpStep3: '“Dönüştür” düğmesine tıklayın ve yeşil mesajı bekleyin.',
  helpStep4: '“Aç” veya “Klasörde göster” düğmesine tıklayın. Özgün dosya değişmez.',
  helpProblems: 'Sık karşılaşılan sorunlar',
  helpThis: 'Ayrıntılar',
  helpPrivacy: 'Uygulama internetsiz çalışır. Dosyalar hiçbir yere gönderilmez.',
  faqLookQ: 'Dönüştürülen belge biraz farklı görünüyor',
  faqLookA:
    'PDF, belgenin yapısını saklamaz; bu yüzden sonuç yeniden oluşturulmuş bir belgedir. Listeleri, tabloları ve üst bilgileri kontrol edin. TXT ve MD yalnızca metni korur, resimleri korumaz. Excel ve CSV’ye yalnızca tablolar aktarılır. GIF, videonun ilk 30 saniyesini içerir. Office belgelerinde en doğru sonuç, Microsoft Office yüklüyken alınır.',
  faqScannedQ: 'Taranmış PDF veya resimden alınan metinde hatalar var',
  faqScannedA:
    'Resimlerdeki metin, uygulamada seçilen dilde ve İngilizce olarak otomatik tanınır. Başka dildeki bir belge için önce uygulamanın dilini değiştirin. Net ve düz bir resim daha iyi sonuç verir. El yazısı tanınmaz.',
  faqPasswordQ: 'Dosya parola korumalı',
  faqPasswordA:
    'Dosyayı kendi programında açın, parolayı girin, parolasız bir kopya kaydedin ve kopyayı dönüştürün. Arşivlerde parola doğrudan uygulamaya girilir.',
  faqOfficeQ: 'Bazı Office biçimleri kullanılamıyor',
  faqOfficeA:
    'DOC, XLS, PPT, ODS ve ODP ile PowerPoint’ten PDF’ye dönüştürme için Microsoft Office, LibreOffice veya WPS Office gerekir. LibreOffice ücretsizdir. Yükledikten sonra uygulamayı kapatıp yeniden açın.',
  faqSaveQ: 'Dosya kaydedilemiyor',
  faqSaveA:
    'Diskte yer olduğunu ve klasöre yazma izniniz olduğunu kontrol edin. Pencerenin altındaki “Değiştir” ile başka bir klasör seçebilirsiniz.',
  faqBrokenQ: 'Dönüştürme hata veriyor',
  faqBrokenA:
    'Önce özgün dosyanın normal açıldığını kontrol edin. Açılmıyorsa dosya bozuktur. Açılıyorsa diğer programlarda kapatıp yeniden deneyin.',
  faqSlowQ: 'Video dönüştürme uzun sürüyor',
  faqSlowA:
    'Uzun videolarda bu normaldir. Dosyalar sırayla dönüştürülür. Bu sırada bilgisayar kullanılabilir, ancak uygulama açık kalmalıdır.',
  err_no_video: 'Dosyada video bulunamadı. Dosya bozuk olabilir.',
  err_disk_full: 'Disk dolu.',
  err_video_failed: 'Video dönüştürülemedi. {detail}',
  err_password_pdf: 'PDF parola korumalı.',
  err_password_document: 'Belge parola korumalı.',
  err_needs_office: '{ext} biçimi için Microsoft Office, LibreOffice veya WPS gerekir.',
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
  warn_scanned: 'PDF taranmış görünüyor, ancak metni tanınamadı ve resim olarak kaldı.',
  warn_pages_failed: 'Şu sayfalar dönüştürülemedi: {pages}.',
  warn_fallback: 'Başka bir yöntem çalışmadığı için {engine} kullanıldı. {reasons}',
  cleanMetadata: 'Video ve resimlerdeki gizli verileri sil (konum, tarih, başlık)',
  progress: '{name} için dönüştürme ilerlemesi',
  err_too_large: 'Dosya olağan dışı büyük ve bilgisayarı dondurabilir.',
  warn_subtitles_lost: 'Bazı altyazılar bu biçimde korunamadı. MKV önerilir.',
  err_no_text: 'PDF metin içermiyor veya resimlerdeki metin tanınamadı.',
  warn_pictures_lost: 'MD biçimi yalnızca metin içerdiği için resimler korunmadı.',
  groupDocuments: 'Belgeler',
  groupTables: 'Tablolar',
  groupSlides: 'Sunumlar',
  groupImages: 'Resimler',
  groupVideo: 'Video',
  groupAudio: 'Ses',
  mergeImages: 'Resimlerden tek PDF ({count})',
  mergedName: 'Resimler',
  mergedFrom: 'Kaynak: {names}',
  err_no_audio: 'Dosyada ses yok.',
  err_no_tables: 'Belgede tablo yok.',
  err_image_too_big: 'Resim, {target} biçimi için çok büyük.',
  warn_ocr: 'Metin, resimlerden otomatik olarak tanındı. Kontrol edilmesi önerilir.',
  warn_first_frame: 'Resim hareketli, ancak seçilen biçim yalnızca ilk kareyi korur.',
  warn_gif_shortened: 'GIF yalnızca ilk {seconds} saniyeyi içerir.',
  extract: 'Arşivden çıkar',
  folder: 'Klasör',
  pack: 'Arşivle',
  groupArchives: 'Arşivler',
  packFiles: 'Tek arşiv ({count})',
  packedName: 'Arşiv',
  password: 'Arşiv parolası',
  passwordFor: '{name} için parola',
  continue: 'Devam',
  continueAnyway: 'Yine de devam et',
  faqArchiveQ: 'Arşivler: çıkarma, RAR ve uyarılar',
  faqArchiveA:
    '“Arşivden çıkar”, arşivin adıyla yeni bir klasör oluşturur. RAR arşivleri okunabilir ancak oluşturulamaz, çünkü biçim WinRAR’a aittir. Yeni arşivlerde parola yoktur. Küçük bir arşiv olağan dışı ölçüde büyürse uygulama onay ister: yalnızca kaynağına güveniyorsanız devam edin. Bağlantılar ve seçilen klasörün dışına çıkacak dosyalar atlanır.',
  err_password_archive: 'Arşiv parola korumalı. Devam etmek için parolayı girin.',
  err_wrong_password: 'Parola yanlış veya arşiv hasarlı.',
  err_bad_archive: 'Arşiv hasarlı veya eksik.',
  err_archive_method: 'Arşiv, desteklenmeyen bir sıkıştırma yöntemi kullanıyor.',
  err_suspicious_archive:
    'Arşivin içeriği, boyutuna göre olağan dışı büyük ve diski doldurabilir. Yalnızca kaynağına güveniyorsanız devam edin.',
  warn_entries_skipped: 'Güvenlik nedeniyle atlanan ögeler: {count}.',
  warn_password_removed: 'Sonuç artık parola korumalı değil.',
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
  excel: 'Microsoft Excel',
  powerpoint: 'Microsoft PowerPoint',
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

export const FAQ = ['Look', 'Scanned', 'Password', 'Archive', 'Office', 'Save', 'Broken', 'Slow'] as const
export type Topic = (typeof FAQ)[number]

/** Ce întrebare din Ajutor explică problema. */
export function topicFor(problem: Problem): Topic {
  switch (problem.code) {
    case 'password_pdf':
    case 'password_document':
    case 'password_archive':
    case 'wrong_password':
      return 'Password'
    case 'archive_method':
    case 'suspicious_archive':
    case 'entries_skipped':
    case 'password_removed':
      return 'Archive'
    case 'needs_office':
    case 'engine_missing':
      return 'Office'
    case 'permission':
    case 'disk_full':
    case 'missing_folder':
      return 'Save'
    case 'scanned':
    case 'no_text':
    case 'ocr':
      return 'Scanned'
    case 'first_frame':
    case 'gif_shortened':
    case 'fallback':
    case 'pictures_lost':
    case 'no_tables':
      return 'Look'
    default:
      return 'Broken'
  }
}
