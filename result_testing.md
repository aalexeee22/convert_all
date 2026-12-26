# Rezultatele testelor

Data: 26 decembrie 2026. Versiunea testată: cea cu imagini, audio, Excel, PowerPoint și recunoașterea textului.

**Pe scurt:** toate cele 387 de teste automate trec. Problemele din prima rundă sunt rezolvate. La retestare am găsit încă două probleme și le-am rezolvat.

**Important:** testele au rulat pe Linux. Pe Windows știu doar că împachetarea a mers pe calculatorul tău. Lista cu ce rămâne de încercat acolo este mai jos.

## Ce s-a rezolvat

| Nr. | Problema | Cum este acum |
|---|---|---|
| 1 | Un „video” fals putea include alte videouri | Se acceptă doar formate video adevărate. Listele sunt refuzate. |
| 2 | Un DOCX putea umple memoria | Documentele cu peste 100 MB de text sau 2 GB în total, după dezarhivare, sunt refuzate imediat, cu mesaj. |
| 3 | Mesaj neclar la disc plin sau folder fără scriere | Același mesaj clar la toate conversiile, cu trimitere la Ajutor. |
| 4 | Subtitrările dispăreau | Cele text se păstrează în MP4, MOV, WEBM și MKV, iar cele din imagini în MKV. Dacă nu încap, apare un avertisment. |
| 5 | Locația și data rămâneau în video | Se șterg implicit. O bifă din josul ferestrei le păstrează. |
| 6 | Tabelele fără linii deveneau text | Devin tabele Word, iar listele rămân liste. |
| 7 | Antetul și subsolul deveneau text obișnuit | Devin antet și subsol Word, cu numere de pagină automate, dacă se repetă pe toate paginile. |
| 8 | Contrast și etichete | Testul axe nu mai găsește nicio problemă, în toate cele 5 limbi. |
| 9 | Căutarea LibreOffice putea porni un program străin | Pe Windows, aplicația caută doar în locurile de instalare și pornește programele de sistem cu calea completă. |
| 10 | Interfața nu avea politică de securitate | Pagina poate încărca doar propriile fișiere. |

### Găsite la retestare

- **Textul linkurilor dispărea la PDF în Word.** Greșeala era în biblioteca pdf2docx și exista și în prima versiune. Acum linkurile apar și funcționează.
- **PDF în Word nu mergea în aplicația împachetată pentru Linux**, când documentul avea antet. A apărut odată cu punctul 7 și am reparat-o în rețeta de împachetare.

## Limite cunoscute

- **PDF în Word este o reconstrucție.** Listele lipite una de alta se pot amesteca pe rânduri, iar o pagină cu două coloane se poate întinde pe două pagini.
- **Antetul diferit** de la o pagină la alta, de exemplu cu numele capitolului, rămâne text obișnuit.
- **Textul din scanări** poate avea greșeli, iar paginile recunoscute își pierd imaginile și liniile tabelelor. O fotografie foarte detaliată poate da câteva litere la întâmplare. Durează cam 1,5 secunde pe pagină.
- **În Excel și CSV** ajung doar tabelele din documente. Formulele din Excel devin valorile lor, cele salvate ultima dată de Excel.
- **PDF în PowerPoint** pune fiecare pagină ca imagine, deci textul nu se poate edita.
- **PowerPoint în documente** păstrează textul, nu și așezarea în slide.
- **HEIC, WEBP, JPG și AVIF** pierd puțină calitate la fiecare conversie. PNG, TIFF și BMP nu.
- **PDF în TXT, MD, HTML și EPUB** pierde așezarea în pagină, antetul și subsolul. TXT și MD pierd și imaginile.
- **PDF în ODT și RTF** fără Word sau LibreOffice arată mai simplu, de exemplu fără coloane.
- **Titlurile din PDF** sunt recunoscute după mărimea literelor. Un titlu doar îngroșat rămâne text obișnuit, la fel unul lipit de textul de sub el.
- **Tabelele cu două coloane fără linii** pot deveni text obișnuit.
- **Motorul inclus** nu arată linia de la textul tăiat. Cu LibreOffice apare corect.
- **Bifa pentru date ascunse** se aplică la video și imagini, nu și la autorul din documente. Melodiile își păstrează titlul și coperta.
- **Subtitrările** pierd stilul special, de exemplu culorile, când trec din MKV în MP4.

## Ce am testat

| Zona | Teste | Ce acoperă |
|---|---|---|
| Securitate | 37 | videouri și documente false, scripturi, nume de fișiere cu cod, macrocomenzi, fișiere străine, acces la rețea |
| Video | 41 | toate formatele, subtitrări, date ascunse, pistele audio, oprirea conversiei |
| Rezistență | 49 | fișiere stricate, nume ciudate, multe fișiere, setări stricate, închiderea aplicației |
| Markdown | 22 | toate cele 6 formate, diacritice, poze, fișiere vechi din Windows |
| PDF în Word | 13 | tabele, liste, linkuri, antet, subsol, numere de pagină |
| PDF în restul formatelor | 28 | toate formatele, cu și fără Office, titluri, liste, tabele, linkuri periculoase, scanat, parolă, oprire |
| Imagini, tabele, prezentări, audio, GIF, OCR | 158 | toate drumurile dintre formate, culori, poze rotite, date ascunse, fișiere false sau uriașe, pagini web care încearcă să citească alte fișiere |
| Documente, coadă, traduceri, versiuni | 35 | motoarele, trecerea la următorul motor, parole, disc plin, texte în 5 limbi, regula pentru versiuni |

În plus, în afara testelor automate:

- Aplicația împachetată pentru Linux a făcut 18 conversii din toate categoriile, inclusiv text din scanare și HEIC în JPG.
- Interfața încape la cea mai mică dimensiune a ferestrei, în toate limbile.
- Discul plin și folderul blocat la scriere au fost încercate pe un disc real de test.
- pip-audit găsește o singură vulnerabilitate, în Pillow (CVE-2026-137940), încă fără reparație. Este în ImageMath, pe care aplicația nu îl folosește. Bibliotecile interfeței nu s-au schimbat de la ultima verificare, care nu a găsit nimic.

Macrocomanda dintr-un ODT nu a rulat în LibreOffice, dar nici cu protecția oprită, deci testul acela nu dovedește singur că protecția funcționează.

## De încercat pe Windows

1. Tragerea unui fișier din Explorer în fereastră.
2. DOCX în PDF cu Microsoft Word, inclusiv când Word este deja deschis cu un document nesalvat. Codul nu ar trebui să-l închidă.
3. DOCX în PDF cu WPS Office. Aici sunt cel mai puțin sigur.
4. DOCX cu parolă și DOCM cu macrocomenzi, deschise prin Word.
5. Document cu imagini de pe internet, deschis prin Word. Word s-ar putea conecta la rețea.
6. Excel și PowerPoint în PDF, cu programele Microsoft, inclusiv când sunt deja deschise. Codul este nou și nu a rulat niciodată pe Windows.
7. HEIC în JPG, un PDF scanat în Word și un CSV deschis în Excel.
8. Markdown în PDF și DOCX, apoi PDF în DOC, ODT și RTF, care pe Windows trec prin Word.
9. Un video cu subtitrare și unul făcut cu telefonul.
10. „Deschidere” și „Afișare în folder”.
11. Iconița de pe desktop și aplicația copiată pe alt laptop, fără internet.

Pe Mac nu s-a testat nimic.

## Cum rulezi testele

Din folderul `backend`:

```
.venv\Scripts\python.exe -m pip install -r requirements-dev.txt
.venv\Scripts\python.exe -m pytest
```

Numele de fișiere pe care Windows nu le permite sunt sărite automat. Nu am rulat încă testele pe Windows, deci trimite-mi rezultatul dacă pică vreunul.
