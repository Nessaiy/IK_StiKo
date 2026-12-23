# IK_StiKo 0.0.10

Programm für die Dokumentation der **stichprobenhaften Kontrolle** (§ 68 Abs. 3 BauO NRW) und der anschließenden **Freigabe**.


## Zwei Arten: Stichprobenhafte Kontrolle oder allgemeiner Baustellentermin

Beim Anlegen („＋ Neu…“ im Programm bzw. die zwei Knöpfe oben in der Handy-App) wird gewählt:

| | Stichprobenhafte Kontrolle | Allgemeiner Baustellentermin |
|---|---|---|
| Deckblatt | „Stichprobenhafte Kontrolle“, § 68 Abs. 3 BauO NRW | „Baustellentermin“ – Notizen |
| Nummer | Kontroll-Nr. (K01 …) | Termin-Nr. (T01 …) |
| Abschnitte | Kontrollierter Bauzustand, Feststellungen, Mängel aus statischer Sicht | Anlass / Besprochene Bauteile, Notizen / Feststellungen, Mängel aus statischer Sicht |
| Hinweise | Text zur stichprobenhaften Kontrolle | Hinweis: Notizen, keine Abnahme, keine Bauleitung |
| Freigabe | ja (Deckblatt + Schritt 4) | nein (Schritt 4 ausgeblendet) |
| Formblatt | `vorlagen/Kontrollblatt_leer.pdf` | `vorlagen/Terminblatt_leer.pdf` |
| PDF-Name | `Kontrolle_…` | `Baustellentermin_…` |

Mangel / Prüfen / Behoben / Doku, Fotos, Sprache und 360° funktionieren bei beiden gleich. Die Art lässt sich auf
Seite 1 jederzeit umstellen. Das Handy-Paket bringt die Art mit (ZIP `StiKo_…` bzw. `Termin_…`); in eine leere Datei
eingelesen, wird sie übernommen. Beide Formblätter haben QR-Codes und werden beim Einlesen automatisch erkannt.

## Zwei PDFs

**PDF der Kontrolle** (Schritt 3)

| Seite | Inhalt |
|---|---|
| 1 | Formular „Stichprobenhafte Kontrolle“ – getippt, Projektdaten aus Access. Gelb markierte Fotos erscheinen automatisch unter „Feststellungen“, rot markierte unter „Mängel aus statischer Sicht“. Unten: **Freigabe erteilt** (+ Freitext) oder **Freigabe nicht erteilt** (Standardtext, änderbar). |
| 2 (+3) | Foto vom handschriftlichen Kontrollblatt, seitengroß (Blatt 1, ggf. Blatt 2) |
| 3 ff. | Fotos, 2 / 4 / 6 pro Seite, fortlaufend nummeriert mit Datum und Uhrzeit, farbiger Rahmen + Kennzeichen |
| zuletzt | je 360°-Aufnahme eine Seite: Panorama + Vorn, Rechts, Hinten, Links, Oben, Unten |

**Freigabe-PDF** (Schritt 4)

| Seite | Inhalt |
|---|---|
| 1 | Freigabe: Projektdaten, Tabelle „Punkte aus der Kontrolle“ (gelb/rot) mit Erledigung, Art der Freigabe, Unterschrift |
| danach | Bezugsbilder aus der Kontrolle (optional), Nachweisfotos (WhatsApp, E-Mail …) |

## Handy-App (IK StiKo Handy 0.0.9)

Das Paket der Handy-App wird in ProVer eingelesen. Die ältere Einzelfassung von IK_StiKo liest es weiterhin.

Web-App für das iPhone im Ordner `webapp` – ohne App Store und ohne Apple-Entwicklerkonto.

**Auf der Baustelle:** App öffnen → Projekt-Nr. aus ProVer eintragen → „Kontrolle starten“. Die Kontroll-Nr. kann leer bleiben, dann vergibt ProVer die nächste.
Eine vergessene oder falsche Projekt-Nr. lässt sich später mit ✎ ändern, vor dem Weitergeben fragt die App danach.
Ton wird **nur auf Knopfdruck** aufgenommen: 🎙 unten rechts = Start, nochmal = Stopp (rot = Aufnahme läuft, oben
läuft die Zeit mit). Das Mikrofon ist nur während der Aufnahme geöffnet. Jede Aufnahme von Start bis Stopp wird eine
eigene Datei mit genauer Startzeit; IK_StiKo ordnet jede Datei über diese Zeit den Fotos zu.
Vor dem Foto mit dem Daumen den Modus wählen – er bleibt, bis ein anderer gewählt wird:

| Knopf | Wirkung |
|---|---|
| Doku | Fotos ohne Kennzeichnung |
| ✕ Mangel | neue Stelle mit Mangel (M1, M2 …), folgende Fotos rot: M1.1, M1.2 … – bis erneut auf Mangel getippt wird, dann M2.1 … |
| ? Prüfen | neue Stelle mit Abweichung (P1, P2 …), folgende Fotos gelb: P1.1, P1.2 … – erneut tippen = P2.1 … |
| ✓ Behoben | Auswahl, was behoben wurde: ein Mangel (M…) oder eine Abweichung (P…) – folgende Fotos grün als Nachher-Fotos dazu; oder „Neu“ = eigener Befund B1 … ohne Vorher-Foto |

Eine neue Nummer wird erst mit dem ersten Foto vergeben – versehentliches Tippen zählt nicht.
Mehrere Fotos derselben Stelle (M1.1, M1.2 …) gelten als ein Befund; im Bericht steht M1 mit allen Texten.
**Zoom:** Knöpfe 0,5× / 1× / 2× / 5× unten im Kamerabild oder mit zwei Fingern. 0,5× gibt es nur bei iPhones mit
Ultraweitwinkel; kann das Gerät keinen Zoom, fehlen die Knöpfe. Jede neue Kontrolle beginnt mit 1×.
Der Rahmen um das Kamerabild zeigt den aktuellen Modus, darunter steht die nächste Bildnummer. Auf ein Vorschaubild tippen = Foto löschen.

**Sprechen: erst Foto, dann sprechen.** Was nach einem Foto gesagt wird, gehört zu genau diesem Foto (z. B. M1.2),
bis das nächste Foto gemacht wird; im Bericht werden die Texte je Befund zusammengefasst (M1.1: … M1.2: …). Allgemeines: das Kontrollblatt fotografieren und danach sprechen –
das landet unter „Feststellungen“. Ebenso alles vor dem ersten Foto und alles, was mehr als 90 s nach einem Foto
beginnt (ununterbrochenes Weitersprechen bleibt beim Foto).

**Sicherung / Fallback**
- Jedes Foto wird beim Auslösen sofort auf dem iPhone gespeichert, der Ton alle 4 Sekunden. Stürzt die App ab oder ist
  der Akku leer, ist höchstens das letzte Tonstück weg; die Kontrolle steht weiter in der Liste („Fortsetzen“ / „Teilen“).
- Nach „Ende“: „Fotos zusätzlich in Fotos sichern“ → im Teilen-Menü „Bilder sichern“ legt Kopien in der Mediathek ab.
  Die Fotos tragen die Aufnahmezeit (EXIF), IK_StiKo kann sie also auch einzeln richtig einordnen.
- Ist der Speicher voll, meldet die App sofort, dass ein Foto oder der Ton nicht gespeichert wurde.
- Kontrollen werden nie automatisch gelöscht. Achtung: Wird die App vom Home-Bildschirm entfernt oder in den
  iPhone-Einstellungen „Verlauf und Websitedaten löschen“ gewählt, sind nicht geteilte Kontrollen weg.
- Notfall ohne App: normale Kamera-App + Sprachmemos-App. IK_StiKo liest beides (Zeit aus EXIF bzw. aus der Aufnahme),
  nur die Farben müssen dann im Büro gesetzt werden.
- Während einer Tonaufnahme muss die App im Vordergrund bleiben (Bildschirm bleibt an). Ein Anruf oder das Wechseln in
  eine andere App unterbricht den Ton; lief die Aufnahme, geht sie beim Zurückkehren automatisch als neue Datei weiter.
„Ende“ → **„Per E-Mail ans Büro“**: Die App packt eine ZIP-Datei mit verkleinerten Fotos (lange Seite 2200 px,
reicht für den Bericht; Aufnahmezeit bleibt erhalten) plus Tonaufnahmen und öffnet das Teilen-Menü → „Mail“.
Betreff und Text sind vorbereitet, die Projekt-Nr. steht als `[6500]` im Betreff, daran erkennt der Posteingang von ProVer das Projekt.
Dauert das Packen lange, erscheint „Paket ist fertig“ → „Jetzt senden“. Die Büro-Adresse wird einmal unter „Einstellungen“ auf der Startseite eingetragen
(nur auf dem iPhone gespeichert, nicht im Programmcode) und beim Versand in die Zwischenablage kopiert → in Mail bei
„An“ einsetzen. Ist die Datei größer als das Mail-Limit (meist 20 MB), bietet Mail automatisch **Mail Drop** an
(Download-Link über iCloud, 30 Tage gültig; setzt eine Anmeldung bei iCloud auf dem iPhone voraus).
„Teilen in Originalgröße“ gibt die Fotos in voller Auflösung weiter (z. B. in die Dateien-App oder per AirDrop).

**Im Büro:** ZIP-Datei speichern, dann in ProVer „StiKo“ → Reiter „Alle Kontrollen“ → „Handy-Paket einlesen …“. ProVer legt die Kontrolle beim Projekt an; Farben, Befund-Nummern, Aufnahmezeiten
und die Tonaufnahme (mit exakter Startzeit) werden übernommen, Projekt-Nr. / Kontroll-Nr. / Bauvorhaben ebenfalls.

**Daten:** Fotos und Ton bleiben auf dem iPhone, bis sie geteilt werden. Nach dem Teilen kann die Kontrolle in der App
gelöscht werden (vor dem Teilen fragt die App ausdrücklich nach). Fotos stammen aus dem Kamerabild der App –
die Auflösung steht unten links im Bild.

**Bereitstellen (einmalig) über GitHub Pages** – kostenlos, die Seite braucht `https://`, sonst gibt das iPhone Kamera
und Mikrofon nicht frei. Die Handy-App liegt im selben Repository wie IK_StiKo, veröffentlicht wird nur der Ordner
`webapp` (über einen kleinen Veröffentlichungs-Ablauf, Vorlage `tools/github_handy-app.yml`).
1. Den ganzen Ordner IK_StiKo als **öffentliches** Repository auf GitHub stellen (z. B. mit GitHub Desktop).
   Mit kostenlosem GitHub-Konto geht Pages nur bei öffentlichen Repositories – öffentlich ist dann der Programmcode,
   nie Fotos oder Kontrollen (Kontroll-Ordner also nicht in diesen Ordner legen).
2. Ablauf für die Veröffentlichung anlegen: auf GitHub „Actions“ → „set up a workflow yourself“ → Dateiname
   `handy-app.yml` → Inhalt von `tools/github_handy-app.yml` hineinkopieren → „Commit changes“.
   (Alternativ lokal: Ordner `.github\workflows` anlegen und die Datei als `handy-app.yml` hineinlegen.)
3. „Settings → Pages“ → Source **„GitHub Actions“** wählen. Unter „Actions“ läuft „Handy-App veroeffentlichen“
   (sonst dort einmal „Run workflow“ drücken).
4. Danach ist die App erreichbar unter `https://<benutzername>.github.io/<repository-name>/`.
5. Auf dem iPhone in **Safari** öffnen → Teilen-Symbol → „Zum Home-Bildschirm“. Beim ersten Start Kamera und
   Mikrofon erlauben.

**Aktualisieren:** Änderungen im Ordner `webapp` hochladen (pushen) – die Seite wird automatisch neu veröffentlicht. Damit iPhones die neue Version laden, wird in `sw.js` die
Zeile `const CACHE = "ikstiko-v…"` hochgezählt (mache ich bei jeder Änderung).

**Am PC ausprobieren:** `webapp_lokal_testen.bat` startet die App im Browser mit der PC-Kamera.

## Kontrollblatt für die Baustelle (mit QR-Code)

**Seitenleiste → „Formblatt drucken…“** erzeugt das Kontroll- bzw. Terminblatt (je nach Art) als PDF mit den Angaben aus Schritt 1 (Projekt-Nr.,
Kontroll-Nr., Bauvorhaben, Bauherrschaft, Firma, qTWP) – z. B. direkt nach dem Access-Import. Ein leeres Blatt liegt
als `vorlagen/Kontrollblatt_leer.pdf` bei (wird beim Bauen der EXE neu erzeugt).

- **Blatt 1:** Kopfdaten, Kontrollierter Bauzustand, Feststellungen (Abweichungen – Prüfung / Nachrechnung),
  **Mängel aus statischer Sicht**, Hinweise, Unterschrift, Freigabe, Kästchen „Fortsetzung auf Blatt 2“.
- **Blatt 2 (Fortsetzung):** weitere Zeilen für Feststellungen und Mängel aus statischer Sicht, Feld für eine Skizze.
- Auf beiden Blättern der Hinweis, dass Nachweise / Korrekturen an **info@kuhlmann-ing.de** geschickt werden sollen.
- Oben rechts steht ein QR-Code (Blatt 1 und Blatt 2 verschieden). Wird das ausgefüllte Blatt fotografiert (Handy-App
  im Modus Doku oder normale Kamera), setzt IK_StiKo das Foto beim Einlesen automatisch als „Protokoll vor Ort“
  Blatt 1 bzw. Blatt 2 ein (rechts auf Seite 1 „Kontrolle“). Ist dort schon ein Foto, bleibt ein weiteres als normales
  Foto in der Liste.
- Was nach dem Foto vom Kontrollblatt gesprochen wird, landet unter „Feststellungen“.

Die Kennzeichnung der Fotos (Mangel / Prüfen / Behoben) läuft über die Knöpfe der Handy-App. Von Hand gesetzte Farben
im Programm bekommen ebenfalls Befund-Nummern; „Befunde neu nummerieren“ vergibt sie nach Reihenfolge neu.

## Sprache (Sprachmemo)

1. Auf der Baustelle zu Beginn eine **Sprachmemo** starten (iPhone „Sprachmemos“), Handy in die Tasche, beim Prüfen reden.
2. Sprachmemo (`.m4a`) zusammen mit den Fotos in den StiKo-Ordner legen und ins Programm ziehen.
3. Das Programm wandelt die Aufnahme **lokal** in Text um (kein Internet) und ordnet jeden Satz über die Uhrzeit dem
   zeitlich nächsten Foto zu (bis 60 s Abstand), bei Befunden dem ersten Foto des Befunds. Weiter entfernte Sätze
   landen unter „Feststellungen“.
4. Kontrolle: **▶ Anhören** spielt den zugeordneten Ausschnitt ab. Unsicher erkannte Wörter werden gelb angezeigt,
   bis der Text bearbeitet wurde.
5. Werden später Fotos ergänzt, ordnet das Programm die Sprache automatisch neu zu („Sprache neu zuordnen“ geht auch
   von Hand). Von Hand geschriebene Texte bleiben erhalten.

### Einrichtung der Spracherkennung

1. **Modell holen:** `modell_laden.bat` ausführen → lädt ca. 1,6 GB nach `modell\whisper-large-v3-turbo`
   (oder in einen anderen Ordner, z. B. außerhalb von Dropbox). Der Ordner `modell` wird nicht mit ins Git-Repo übernommen.
2. **EXE bauen:** `build_exe.bat` installiert die Spracherkennung (faster-whisper) mit und baut sie ein.
3. **Im Programm:** Einstellungen → Modellordner wählen → „Spracherkennung testen“.
   Die Einstellung wird in `IK_StiKo.ini` neben der EXE gespeichert (gilt dann für alle Benutzer); ist der Ordner nicht
   beschreibbar, pro Benutzer.
4. Ohne Eintrag sucht das Programm selbst im Ordner `modell` neben der EXE und in `%LOCALAPPDATA%\IK_Modelle`.
5. **Grafikkarte (Terminalserver):** Liegt neben der EXE ein Ordner `cuda` mit den NVIDIA-Bibliotheken (cuBLAS,
   cuDNN 9 für CUDA 12), wird die Grafikkarte genutzt, sonst der Prozessor (langsamer, aber gleiches Ergebnis).

Zum Ausprobieren ohne Programm: `tools\sprachtest.bat` (zeigt eine Zeitleiste Foto / Sprache).

### Spracherkennung auf der Grafikkarte

`cuda_laden.bat` lädt die NVIDIA-Bibliotheken (cuBLAS 12, cuDNN 9, NVRTC; ca. 1,8 GB, ohne Admin) in einen Ordner
`cuda`. IK_StiKo sucht ihn in dieser Reihenfolge:
1. Ordner aus den Einstellungen („Grafikkarten-Dateien“),
2. `cuda` neben der EXE,
3. `cuda` neben dem Modellordner – z. B. `D:\08 Programme\cuda` bei `D:\08 Programme\whisper-large-v3-turbo`,
4. `%LOCALAPPDATA%\IK_Modelle\cuda`.

Modell und Grafikkarten-Dateien können also an einer gemeinsamen Stelle liegen und von mehreren Programmen genutzt
werden. Voraussetzung auf dem Rechner: aktueller NVIDIA-Treiber. Unter Einstellungen → „Spracherkennung testen“
steht dann „Rechenwerk: Grafikkarte“; sonst wird der Grund angezeigt und über den Prozessor gerechnet. Die Grafikkarte
wird nur genutzt, wenn der Ordner vollständig ist (fehlt cuDNN, bräche die Umwandlung sonst mittendrin ab).

## Ablauf

1. **Vor Ort:** Zettel ausfüllen, Fotos und 360°-Aufnahmen machen, zum Schluss den Zettel abfotografieren.
2. **Access:** Im Projekt auf „Stichprobenkontrolle“ klicken → IK_StiKo startet mit den Projektdaten.
3. **1 Kontrolle:** Feststellungen eintragen, Foto vom Zettel in das Feld rechts ziehen.
4. **2 Fotos:** Handy-Paket (ZIP) bzw. StiKo-Ordner (Fotos + Sprachmemo) ins Fenster ziehen. Sprache wird ausgewertet;
   Texte prüfen (▶ Anhören), ggf. ergänzen oder Farben von Hand setzen.
   Unten „Freigabe erteilt“ oder „Freigabe nicht erteilt“ wählen.
5. **3 PDF Kontrolle:** PDF erstellen und an den Bauleiter schicken. Daneben wird eine `.stiko`-Datei gespeichert.
6. **Später – 4 Freigabe:** `.stiko` öffnen, Nachweisfotos hineinziehen bzw. mit Strg+V einfügen,
   je offenem Punkt die Erledigung eintragen, Freigabe ausfüllen, **Freigabe-PDF erstellen**.

### Nachweise aus WhatsApp und E-Mail

- **WhatsApp Desktop / Web:** Bild anklicken → *Kopieren* → in IK_StiKo **Strg+V**. Das Bild wird als JPG im Ordner
  der Kontrolle abgelegt (siehe „Ordner je Kontrolle“).
- **WhatsApp-Dateien** (z. B. `IMG-20261205-WA0003.jpg`, `WhatsApp Image 2026-12-05 at 10.41.23.jpeg`):
  WhatsApp entfernt die Kameradaten; das Programm liest Datum bzw. Uhrzeit daher aus dem Dateinamen.
- **E-Mail (Outlook):** Anhänge speichern (*Alle Anlagen speichern*) und die Dateien oder den Ordner hineinziehen.
  Direktes Ziehen aus Outlook wird nicht unterstützt.

### Neue Kontrolle

„Neue Kontrolle…“ fragt immer nach. Bei ungespeicherten Änderungen: *Speichern und neu*, *Verwerfen und neu* oder
*Abbrechen* (Standard). Der Knopf ist bewusst von „Speichern“ abgesetzt.

## Ordner je Kontrolle

Je Kontrolle ein eigener Ordner, z. B. `…\Projekt 414\StiKo1`, `StiKo2` …: Darin liegen die Bilder, das PDF und die `.stiko`-Datei.

- PDF und `.stiko` werden standardmäßig im Ordner der Bilder gespeichert.
- Mit Strg+V eingefügte Bilder landen im selben Ordner (`Foto_eingefuegt_…jpg` bzw. `Nachweis_eingefuegt_…jpg`).
  Ist noch kein Bild und keine `.stiko` vorhanden, fragt das Programm einmal nach dem Ordner.
- Bilder in diesem Ordner (auch in Unterordnern) werden in der `.stiko` **relativ** gespeichert. Der Ordner kann daher
  verschoben oder auf einem anderen Rechner mit anderem Dropbox-Pfad geöffnet werden.

## Dateigröße

Unter **3 PDF Kontrolle → Max. Dateigröße** (gilt auch für die Freigabe): ohne Begrenzung, 10, 15, 20 (Standard) oder 25 MB.

- Normalqualität: Fotos bei 4 pro Seite max. 1400 Pixel an der langen Seite, JPEG-Qualität 85
  (ca. 0,2–0,5 MB je Foto), Zettel-Foto 2400 Pixel, 360°-Seite ca. 1–2 MB.
- Liegt das PDF über der Grenze, werden alle Bilder stufenweise verkleinert (bis ca. 30 % Maßstab / Qualität 55),
  bis es passt. Die erreichte Größe steht nach dem Erstellen unter dem Knopf.
- Hinweis E-Mail: Anhänge werden beim Versand um ca. ein Drittel größer. Bei einem Postfach-Limit von 20 MB
  daher besser **15 MB** einstellen.

## Insta360

Die Originaldateien `.insp` / `.insv` sind nicht direkt verwendbar. In der Insta360-App bzw. in Insta360 Studio
als **360°-Foto (JPG)** exportieren und diese Datei hineinziehen. „Vorn“ ist die Bildmitte des Panoramas.

## Bauen der EXE

Voraussetzung: Python 3.11 oder neuer.

1. `build_exe.bat` doppelklicken (Bibliotheken nur für den eigenen Benutzer, keine Admin-Rechte nötig).
2. Ergebnis: `dist\IK_StiKo\IK_StiKo.exe` – den ganzen Ordner `dist\IK_StiKo` kopieren.
3. Die Titelleiste zeigt Version und Build-Uhrzeit.

Zum Ausprobieren ohne EXE: `start_ohne_exe.bat`.

## Access-Anbindung

`access\modStikoExport.bas` in Access importieren (VBA-Editor → Datei → Datei importieren),
`STIKO_EXE` auf den Pfad der EXE anpassen und im Projektformular aufrufen:

```vba
StikoStarten Me!ProjektNr, Me!Bauvorhaben, Me!Bauherr, Me!Firma
```

### Importformat (.txt oder .json)

```json
{
  "projekt_nr": "2026-148",
  "bauvorhaben": "Neubau Lagerhalle, Am Hafen 12, 40221 Düsseldorf",
  "bauherrschaft": "Müller & Söhne Logistik GmbH",
  "firma": "Bau Schmitz GmbH",
  "kontroll_nr": "K02",
  "qtwp": "M. Tary"
}
```

Feldnamen werden tolerant erkannt (`Projekt-Nr`, `Bauherr`, `Ausführende Firma` …). Statt JSON geht auch eine Zeile
je Feld (`Projekt-Nr: 2026-148`). UTF-8 und ANSI werden gelesen.

## Dateien

| Datei | Zweck |
|---|---|
| `run.py` | Startdatei |
| `stiko_doku/main.py` | Oberfläche |
| `stiko_doku/model.py` | Daten, Aufnahmezeit (EXIF / Dateiname), 360°-Erkennung, Import, Speichern |
| `stiko_doku/pdf_export.py` | PDF der Kontrolle und Freigabe-PDF, Größenbegrenzung |
| `stiko_doku/karten.py` | QR-Erkennung Kontrollblatt, Befund-Nummern |
| `stiko_doku/formular.py` | Kontrollblatt für die Baustelle (Blatt 1 + 2) |
| `stiko_doku/sprache.py` | Sprachmemo → Text (lokal), Zuordnung über die Uhrzeit |
| `tools/kontrollblatt_erstellen.py` | erzeugt `vorlagen/Kontrollblatt_leer.pdf` und `vorlagen/Terminblatt_leer.pdf` |
| `modell_laden.bat`, `tools/modell_laden.py` | lädt das Sprachmodell |
| `tools/sprachtest.bat` | Test der Spracherkennung ohne Programm |
| `cuda_laden.bat` | Grafikkarten-Dateien für die Spracherkennung laden (Ordner `cuda`) |
| `webapp/` | Handy-App (index.html, sw.js, manifest.json, Symbole) – auf GitHub Pages hochladen |
| `webapp_lokal_testen.bat` | Handy-App am PC im Browser testen |
| `vorlagen/` | leeres Kontrollblatt (PDF) mit QR-Codes |
| `stiko_doku/pano.py` | Umrechnung 360°-Panorama → 6 Blickrichtungen |
| `stiko_doku/resources.py` | Version, Fußzeile, Hinweistext |
| `assets/` | Logo, Programmsymbol |
| `access/` | VBA-Modul und Beispiel-Importdatei |

## Aktualisieren

Den Inhalt der ZIP-Datei **direkt** in den Ordner `IK_StiKo` entpacken (vorhandene Dateien überschreiben),
dann `build_exe.bat` ausführen. In der Titelleiste muss die neue Versionsnummer stehen.

Kontrollen aus Version 0.0.1 lassen sich weiter öffnen; „Beanstandung“ wird dabei zu „rot“.
