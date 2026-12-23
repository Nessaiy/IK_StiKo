"""IK_StiKo – Oberfläche.

Schritt 1 Kontrolle (Formular, Access-Import, Foto vom Zettel)
Schritt 2 Fotos (Drag & Drop, Sortierung, Ampel grün/gelb/rot, Ergänzung, 360°)
Schritt 3 PDF der Kontrolle
Schritt 4 Freigabe (offene Punkte, Nachweisfotos aus WhatsApp/E-Mail, Freigabe-PDF)
"""
from __future__ import annotations

import datetime as dt
import os
import re
import sys
import tempfile
import traceback

from PySide6.QtCore import (QObject, QRunnable, QSettings, QSize, Qt, QThread, QThreadPool, QTimer, Slot,
                            QUrl, Signal)
from PySide6.QtGui import QColor, QDesktopServices, QIcon, QImage, QKeySequence, QPainter, QPixmap, QShortcut
from PySide6.QtWidgets import (QAbstractItemView, QApplication, QButtonGroup, QCheckBox, QComboBox, QDialog,
                               QDialogButtonBox, QFileDialog,
                               QFrame, QGridLayout, QGroupBox, QHBoxLayout, QLabel, QLineEdit, QListWidget,
                               QListWidgetItem, QMainWindow, QMenu, QMessageBox, QPlainTextEdit, QProgressDialog,
                               QPushButton, QRadioButton, QScrollArea, QSizePolicy, QSplitter, QStackedWidget, QToolButton,
                               QVBoxLayout, QWidget)

from .model import (FORM_FIELDS, FREIGABE_OPTIONEN, IMAGE_EXT, PROJECT_EXT, STATUS, Photo, Projekt, classify_files,
                    entpacke_handy_zip, ist_handy_zip, lese_handy,
                    load_image, make_photo, read_import_file)
from . import sprache
from .karten import BLATT_MIN_ANTEIL, PREFIX, bilde_befunde, blatt_im_bild, erkennung_verfuegbar, naechste_nummer
from .formular import export_formular
from .pdf_export import PhotoPage, export_freigabe_pdf, export_pdf
from .resources import ARTEN, BUILD, NICHT_ERTEILT_TEXT, VERSION, art_texte, asset

APP_NAME = "IK_StiKo"
NAVY, GOLD = "#1A2B47", "#C8990A"
GREEN, YELLOW, RED = STATUS["ok"][2], STATUS["pruefen"][2], STATUS["mangel"][2]
STATUS_UI = {"": "#1A2B47", "ok": GREEN, "pruefen": "#9A7300", "mangel": RED, "behoben": GREEN}

STYLE = f"""
QMainWindow, QWidget#content {{ background: #F4F6F9; }}
QWidget {{ font-family: 'Segoe UI', Arial; font-size: 10pt; color: #1F2A3D; }}
QFrame#sidebar {{ background: {NAVY}; }}
QFrame#sidebar QLabel {{ color: #C9D3E3; }}
QLabel#logoCard {{ background: white; border-radius: 6px; padding: 8px; }}
QPushButton#nav {{ color: white; background: transparent; border: none; border-left: 4px solid transparent;
                   text-align: left; padding: 11px 14px; font-size: 11pt; }}
QPushButton#nav:hover {{ background: #24385A; }}
QPushButton#nav:checked {{ background: #2A4166; border-left: 4px solid {GOLD}; font-weight: 600; }}
QPushButton#side {{ color: #E4EAF3; background: #24385A; border: 1px solid #34507D; border-radius: 4px;
                    padding: 7px 10px; text-align: left; }}
QPushButton#side:hover {{ background: #2F4870; }}
QPushButton#sideNew {{ color: #E4EAF3; background: transparent; border: 1px dashed #4A6490; border-radius: 4px;
                       padding: 7px 10px; text-align: left; }}
QPushButton#sideNew:hover {{ background: #3A2730; border-color: #C26B6B; }}
QLabel#pageTitle {{ font-size: 16pt; font-weight: 600; color: {NAVY}; }}
QLabel#hint {{ color: #6B7585; }}
QLabel#fieldLabel {{ color: {NAVY}; font-weight: 600; }}
QFrame#card, QGroupBox {{ background: white; border: 1px solid #D8DDE5; border-radius: 6px; }}
QGroupBox {{ margin-top: 14px; padding: 14px 10px 10px 10px; font-weight: 600; color: {NAVY}; }}
QGroupBox::title {{ subcontrol-origin: margin; left: 10px; padding: 0 4px; }}
QLineEdit, QPlainTextEdit, QComboBox {{ background: white; border: 1px solid #C3CAD5; border-radius: 4px; padding: 4px 6px; }}
QLineEdit:focus, QPlainTextEdit:focus {{ border: 1px solid #2E6DA4; }}
QPushButton {{ background: white; border: 1px solid #C3CAD5; border-radius: 4px; padding: 6px 12px; }}
QPushButton:hover {{ background: #EEF2F7; }}
QPushButton#primary {{ background: {NAVY}; color: white; border: none; padding: 10px 22px; font-weight: 600; font-size: 11pt; }}
QPushButton#primary:hover {{ background: #26406A; }}
QFrame#row, QFrame#openRow {{ background: white; border: 1px solid #D8DDE5; border-radius: 6px; }}
QFrame#row[status="ok"] {{ background: #F3FAF3; border: 2px solid {GREEN}; }}
QFrame#row[status="pruefen"] {{ background: #FFFAE8; border: 2px solid {YELLOW}; }}
QFrame#row[status="mangel"] {{ background: #FFF5F5; border: 2px solid {RED}; }}
QFrame#row[status="behoben"] {{ background: #F3FAF3; border: 2px solid {GREEN}; }}
QLineEdit#befund {{ font-weight: 700; padding: 2px 4px; }}
QLabel#unsicher {{ color: #9A7300; }}
QLabel#rowTitle {{ font-weight: 700; font-size: 11pt; }}
QLabel#handle {{ color: #A7AFBC; font-size: 14pt; }}
QListWidget {{ background: transparent; border: none; outline: none; }}
QListWidget::item {{ background: transparent; border: none; }}
QListWidget::item:selected {{ background: transparent; }}
QToolButton {{ background: white; border: 1px solid #C3CAD5; border-radius: 4px; padding: 3px 6px; min-width: 22px; }}
QToolButton:hover {{ background: #EEF2F7; }}
QToolButton#st_ok:checked {{ background: {GREEN}; color: white; border-color: {GREEN}; font-weight: 700; }}
QToolButton#st_pruefen:checked {{ background: {YELLOW}; color: #2B2300; border-color: {YELLOW}; font-weight: 700; }}
QToolButton#st_mangel:checked {{ background: {RED}; color: white; border-color: {RED}; font-weight: 700; }}
QToolButton#st_behoben:checked {{ background: {GREEN}; color: white; border-color: {GREEN}; font-weight: 700; }}
QToolButton#st_none:checked {{ background: #DDE2EA; font-weight: 700; }}
QScrollBar:vertical {{ background: #E6EAF0; width: 12px; margin: 0; border-radius: 6px; }}
QScrollBar::handle:vertical {{ background: #AEB7C5; min-height: 30px; border-radius: 6px; }}
QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {{ height: 0; }}
QScrollBar::add-page:vertical, QScrollBar::sub-page:vertical {{ background: transparent; }}
QLabel#zettel {{ background: white; border: 2px dashed #AEB7C5; border-radius: 8px; color: #6B7585; }}
"""

STATUS_BUTTONS = [
    ("", "–", "Ohne Kennzeichnung – reine Dokumentation"),
    ("mangel", "✕ Mangel", "Rot: Mangel – Ausbesserung erforderlich"),
    ("pruefen", "? Prüfen", "Gelb: abweichend – muss noch geprüft bzw. nachgerechnet werden"),
    ("behoben", "✓ Behoben", "Grün: Mangel oder Abweichung vor Ort behoben (Nachher-Foto)"),
]


# ---------------------------------------------------------------------------
# Vorschaubilder im Hintergrund
# ---------------------------------------------------------------------------

class ThumbSignals(QObject):
    done = Signal(str, QImage)


class ThumbJob(QRunnable):
    def __init__(self, key, path, rotation, size, signals):
        super().__init__()
        self.key, self.path, self.rotation, self.size, self.signals = key, path, rotation, size, signals

    def run(self):
        try:
            im = load_image(self.path, self.rotation, self.size)
            qi = QImage(im.tobytes("raw", "RGB"), im.width, im.height, 3 * im.width, QImage.Format_RGB888).copy()
        except Exception:
            qi = QImage()
        self.signals.done.emit(self.key, qi)


def thumb_key(p: Photo) -> str:
    return f"{p.id}:{0 if p.is360 else p.rotation}"


# ---------------------------------------------------------------------------
# PDF-Erstellung im Hintergrund
# ---------------------------------------------------------------------------

class ImportWorker(QObject):
    """Liest Bilder ein (Aufnahmezeit, 360°) und erkennt Fotos vom Kontrollblatt (QR-Code)."""
    progress = Signal(int, int, str)
    finished = Signal(object)
    failed = Signal(str)

    def __init__(self, paths, nachweis, karten, handy=None):
        super().__init__()
        self.paths, self.nachweis, self.karten, self.handy = paths, nachweis, karten, handy or {}

    def run(self):
        try:
            out, n = [], len(self.paths)
            for i, pfad in enumerate(self.paths, 1):
                self.progress.emit(i, n, f"Bild {i} von {n} wird eingelesen …")
                ph = make_photo(pfad, nachweis=self.nachweis)
                e = self.handy.get(os.path.normcase(os.path.abspath(pfad)))
                if e and not self.nachweis:  # Angaben aus der Handy-App haben Vorrang
                    ph.taken, ph.zeitquelle = e.get("zeit") or ph.taken, "handy"
                    if e.get("status"):
                        ph.status, ph.befund, ph.karte = e["status"], e.get("befund", ""), "handy"
                if self.karten and not ph.is360 and not ph.karte:
                    try:
                        st, anteil = blatt_im_bild(load_image(pfad))
                    except Exception:
                        st, anteil = None, 0.0
                    # Foto vom Kontrollblatt (QR-Code Blatt 1 / 2) – nur, wenn das Blatt überwiegend im Bild ist
                    if st in ("zettel", "zettel2") and anteil >= BLATT_MIN_ANTEIL:
                        ph.karte = st
                        ph.blatt_anteil = anteil
                out.append(ph)
            self.finished.emit(out)
        except Exception:
            self.failed.emit(traceback.format_exc())


class SpracheWorker(QObject):
    """Wandelt Sprachmemos in Text um (lokal)."""
    progress = Signal(int, int, str)
    finished = Signal(object)
    failed = Signal(str)

    def __init__(self, modell, dateien, startzeiten=None):
        super().__init__()
        self.modell, self.dateien, self.startzeiten = modell, dateien, startzeiten or {}

    def run(self):
        try:
            res, n = [], len(self.dateien)
            for i, f in enumerate(self.dateien, 1):
                start, dauer, quelle = sprache.aufnahme_info(f)
                bekannt = self.startzeiten.get(os.path.normcase(os.path.abspath(f)))
                if bekannt:
                    start, quelle = bekannt, "Handy"
                self.progress.emit(0, 0, f"Sprachmemo {i} von {n}: Modell wird geladen …")
                segs, geraet = sprache.transkribiere(
                    self.modell, f,
                    lambda x, i=i: self.progress.emit(int(x * 100), 100, f"Sprachmemo {i} von {n} wird umgewandelt …"))
                res.append((f, start, quelle, segs, geraet))
            self.finished.emit(res)
        except Exception:
            self.failed.emit(traceback.format_exc())


class ModellTestWorker(QObject):
    progress = Signal(int, int, str)
    finished = Signal(object)
    failed = Signal(str)

    def __init__(self, modell):
        super().__init__()
        self.modell = modell

    def run(self):
        import time
        try:
            self.progress.emit(0, 0, "Modell wird geladen …")
            t = time.time()
            _m, geraet = sprache.lade_modell(self.modell)
            self.finished.emit((geraet, time.time() - t))
        except Exception:
            self.failed.emit(traceback.format_exc())


class _Auftrag(QObject):
    """Verbindet einen Hintergrund-Worker mit Fortschrittsanzeige und Ergebnis im Hauptthread."""

    def __init__(self, win, worker, titel, fertig):
        super().__init__(win)
        self.win, self.worker, self.fertig = win, worker, fertig
        self.dlg = QProgressDialog(titel, None, 0, 0, win)
        self.dlg.setWindowTitle(APP_NAME)
        self.dlg.setWindowModality(Qt.WindowModal)
        self.dlg.setMinimumDuration(300)
        self.dlg.setAutoClose(False)
        self.dlg.setMinimumWidth(380)
        self.thread = QThread()
        worker.moveToThread(self.thread)
        self.thread.started.connect(worker.run)
        worker.progress.connect(self.prog)
        worker.finished.connect(self.ok)
        worker.failed.connect(self.fehler)

    def start(self):
        self.thread.start()

    @Slot(int, int, str)
    def prog(self, i, n, text):
        self.dlg.setMaximum(max(n, 0))
        if n > 0:
            self.dlg.setValue(i)
        self.dlg.setLabelText(text)

    def _ende(self):
        self.dlg.close()
        self.thread.quit()
        self.thread.wait()
        if self in getattr(self.win, "_jobs", []):
            self.win._jobs.remove(self)

    @Slot(object)
    def ok(self, res):
        self._ende()
        self.fertig(res)

    @Slot(str)
    def fehler(self, msg):
        self._ende()
        QMessageBox.critical(self.win, APP_NAME, "Fehler:\n\n" + msg[-1500:])


class ExportWorker(QObject):
    progress = Signal(int, int, str)
    finished = Signal(str, object)
    failed = Signal(str)

    def __init__(self, fn, path, **kwargs):
        super().__init__()
        self.fn, self.path, self.kwargs = fn, path, kwargs

    def run(self):
        try:
            res = self.fn(out_path=self.path, progress=self.progress.emit, **self.kwargs)
            self.finished.emit(self.path, res)
        except PermissionError:
            self.failed.emit("Die PDF-Datei ist vermutlich noch geöffnet (z. B. im PDF-Viewer).\n"
                             "Bitte schließen und erneut versuchen.")
        except Exception:
            self.failed.emit(traceback.format_exc())


# ---------------------------------------------------------------------------
# Eine Zeile in einer Bildliste
# ---------------------------------------------------------------------------

class ElideLabel(QLabel):
    """Label, das zu lange Texte in der Mitte mit … kürzt."""

    def __init__(self, text):
        super().__init__()
        self._full = text
        self.setSizePolicy(QSizePolicy.Ignored, QSizePolicy.Preferred)
        self.setAlignment(Qt.AlignRight | Qt.AlignVCenter)

    def resizeEvent(self, e):
        self.setText(self.fontMetrics().elidedText(self._full, Qt.ElideMiddle, max(10, self.width() - 4)))
        super().resizeEvent(e)


class PhotoRow(QFrame):
    def __init__(self, win: "MainWindow", photo: Photo, title: str, compact: bool = False):
        super().__init__()
        self.win, self.photo, self.compact = win, photo, compact
        self.setObjectName("row")
        pano = photo.is360
        lay = QHBoxLayout(self)
        lay.setContentsMargins(8, 8, 8, 8)
        lay.setSpacing(10)

        handle = QLabel("⋮⋮")
        handle.setObjectName("handle")
        handle.setToolTip("Zum Umsortieren die Zeile (Griff oder Vorschaubild) mit der Maus ziehen")
        lay.addWidget(handle)

        self.thumb = QLabel()
        self.thumb_size = QSize(240, 120) if pano else (QSize(120, 90) if compact else QSize(160, 120))
        self.thumb.setFixedSize(self.thumb_size)
        self.thumb.setAlignment(Qt.AlignCenter)
        self.thumb.setStyleSheet("background:#E9EDF3; border-radius:4px;")
        self.thumb.setToolTip(f"{photo.path}\nDoppelklick: Bild öffnen · Ziehen: umsortieren")
        lay.addWidget(self.thumb)

        mid = QVBoxLayout()
        mid.setSpacing(4)
        top = QHBoxLayout()
        self.title = QLabel(title)
        self.title.setObjectName("rowTitle")
        top.addWidget(self.title)
        self.befund_edit = None
        if not compact:
            self.befund_edit = QLineEdit(photo.befund)
            self.befund_edit.setObjectName("befund")
            self.befund_edit.setFixedWidth(46)
            self.befund_edit.setPlaceholderText("Nr.")
            self.befund_edit.setToolTip("Befund-Nummer (M = Mangel, P = Prüfen, B = behoben).\n"
                                        "Fotos mit gleicher Nummer gehören zu einem Befund.\n"
                                        "Grünes Foto mit der Nummer eines Mangels oder einer Abweichung (z. B. M1, P2) = behoben.")
            self.befund_edit.editingFinished.connect(self._befund)
            top.addWidget(self.befund_edit)
            self.teil_lbl = QLabel()
            self.teil_lbl.setObjectName("hint")
            self.teil_lbl.setToolTip("Bildnummer innerhalb des Befunds (M1.1, M1.2 … = mehrere Fotos derselben Stelle)")
            top.addWidget(self.teil_lbl)
            self._teil_zeigen()
        zeit = QLabel(photo.label_zeit() or "ohne Aufnahmezeit")
        zeit.setObjectName("hint")
        zeit.setToolTip({"exif": "Aufnahmezeit aus den Kameradaten (EXIF)",
                         "name": "Aufnahmezeit aus dem Dateinamen (z. B. WhatsApp)",
                         "name_datum": "Nur Datum aus dem Dateinamen bekannt (WhatsApp)",
                         "datei": "Keine Aufnahmezeit gespeichert – Datum der Datei"}.get(photo.zeitquelle, ""))
        top.addWidget(zeit)
        name = ElideLabel(photo.name)
        name.setObjectName("hint")
        name.setToolTip(photo.path)
        top.addSpacing(8)
        top.addWidget(name, 1)
        mid.addLayout(top)

        st = QHBoxLayout()
        st.setSpacing(4)
        self.st_group = QButtonGroup(self)
        self.st_group.setExclusive(True)
        for key, txt, tip in STATUS_BUTTONS:
            b = QToolButton()
            b.setText(txt)
            b.setToolTip(tip)
            b.setCheckable(True)
            b.setObjectName(f"st_{key or 'none'}")
            b.setSizePolicy(QSizePolicy.Fixed, QSizePolicy.Fixed)
            b.setChecked(photo.status == key)
            b.clicked.connect(lambda _=False, k=key: self._set_status(k))
            self.st_group.addButton(b)
            st.addWidget(b)
        if photo.karte == "handy":
            k = QLabel("📱 am Handy markiert")
            k.setObjectName("hint")
            k.setToolTip("Status wurde in der Handy-App gesetzt")
            st.addWidget(k)
        st.addStretch(1)
        if photo.audio:
            play = QToolButton()
            play.setText("▶ Anhören")
            play.setToolTip("Den zugeordneten Ausschnitt der Sprachmemo abspielen")
            play.clicked.connect(lambda: self.win.play_audio(self.photo))
            st.addWidget(play)
        mid.addLayout(st)
        self.unsicher = QLabel()
        self.unsicher.setObjectName("unsicher")
        self.unsicher.setWordWrap(True)
        mid.addWidget(self.unsicher)
        self._zeige_unsicher()

        self.text = QPlainTextEdit(photo.text)
        self.text.setPlaceholderText("Ergänzung (optional), z. B. „Betondeckung gemessen 4,5 cm“")
        self.text.setToolTip("Steht im PDF unter dem Bild. Kann leer bleiben.")
        self.text.setFixedHeight(50)
        self.text.textChanged.connect(self._text)
        mid.addWidget(self.text)
        lay.addLayout(mid, 1)

        btns = QVBoxLayout()
        btns.setSpacing(4)
        if not pano:
            for sym, deg, tip in (("⟲", -90, "Gegen den Uhrzeigersinn drehen"), ("⟳", 90, "Im Uhrzeigersinn drehen")):
                b = QToolButton()
                b.setText(sym)
                b.setToolTip(tip)
                b.clicked.connect(lambda _=False, d=deg: self.win.rotate_photo(self.photo, d))
                btns.addWidget(b)
        rm = QToolButton()
        rm.setText("✕")
        rm.setToolTip("Bild aus der Dokumentation entfernen (die Datei bleibt erhalten)")
        rm.clicked.connect(lambda: self.win.remove_photo(self.photo))
        btns.addWidget(rm)
        btns.addStretch(1)
        lay.addLayout(btns)
        self._apply_style()

    def mouseDoubleClickEvent(self, e):
        QDesktopServices.openUrl(QUrl.fromLocalFile(self.photo.path))

    def set_thumb(self, pix: QPixmap):
        self.thumb.setPixmap(pix.scaled(self.thumb_size, Qt.KeepAspectRatio, Qt.SmoothTransformation))

    def _zeige_unsicher(self):
        if self.photo.unsicher:
            self.unsicher.setText("⚠ Unsicher erkannt: " + ", ".join(self.photo.unsicher)
                                  + " – bitte mit ▶ nachhören und Text prüfen")
            self.unsicher.show()
        else:
            self.unsicher.hide()

    def _set_status(self, key):
        self.photo.status = key
        if not self.compact:
            if key in PREFIX:
                nr = self.photo.befund
                passt = nr[:1] == PREFIX[key] or (key == "behoben" and nr[:1] in ("M", "P"))
                if not nr or not passt:
                    p = self.win.projekt
                    self.photo.befund = naechste_nummer(p.photos + p.panos, key)
            else:
                self.photo.befund = ""
            if self.befund_edit:
                self.befund_edit.setText(self.photo.befund)
                self._teil_zeigen()
        self._apply_style()
        self.win.set_dirty()

    def _teil_zeigen(self):
        if getattr(self, "teil_lbl", None) is not None:
            nr = self.win.projekt.teilnummer(self.photo) if self.photo.befund else ""
            self.teil_lbl.setText(f"→ {nr}  " if nr else "")

    def _befund(self):
        self.photo.befund = self.befund_edit.text().strip().upper()
        self.befund_edit.setText(self.photo.befund)
        self._teil_zeigen()
        self.win.set_dirty()

    def _text(self):
        self.photo.text = self.text.toPlainText()
        if self.photo.unsicher:  # Text wurde angesehen/bearbeitet
            self.photo.unsicher = []
            self._zeige_unsicher()
        self.win.set_dirty()

    def _apply_style(self):
        self.setProperty("status", self.photo.status)
        self.style().unpolish(self)
        self.style().polish(self)
        self.title.setStyleSheet(f"color: {STATUS_UI.get(self.photo.status, NAVY)};")


class OpenRow(QFrame):
    """Offener Punkt (gelb/rot) aus der Kontrolle mit Feld für die Erledigung."""

    def __init__(self, win: "MainWindow", label: str, photo: Photo):
        super().__init__()
        self.photo = photo
        self.setObjectName("openRow")
        lay = QHBoxLayout(self)
        lay.setContentsMargins(8, 6, 8, 6)
        self.thumb = QLabel()
        self.thumb.setFixedSize(96, 72)
        self.thumb.setAlignment(Qt.AlignCenter)
        self.thumb.setStyleSheet("background:#E9EDF3; border-radius:4px;")
        lay.addWidget(self.thumb)
        v = QVBoxLayout()
        v.setSpacing(3)
        farbe = STATUS_UI[photo.status]
        t = QLabel(f"<b style='color:{farbe}'>{label} – {STATUS[photo.status][0]}</b>")
        t.setWordWrap(True)
        t.setSizePolicy(QSizePolicy.Ignored, QSizePolicy.Preferred)
        v.addWidget(t)
        if photo.text.strip():
            d = QLabel(photo.text.strip())
            d.setObjectName("hint")
            d.setWordWrap(True)
            d.setSizePolicy(QSizePolicy.Ignored, QSizePolicy.Preferred)
            v.addWidget(d)
        self.edit = QLineEdit(photo.erledigung)
        self.edit.setPlaceholderText("Erledigung / Nachweis, z. B. „Zulage nachgelegt, siehe Nachweis 1“")
        self.edit.setToolTip("Erscheint im Freigabe-PDF in der Tabelle „Punkte aus der Kontrolle“")
        self.edit.textChanged.connect(lambda txt: (setattr(photo, "erledigung", txt), win.set_dirty()))
        v.addWidget(self.edit)
        lay.addLayout(v, 1)

    def set_thumb(self, pix: QPixmap):
        self.thumb.setPixmap(pix.scaled(self.thumb.size(), Qt.KeepAspectRatio, Qt.SmoothTransformation))


class PhotoList(QListWidget):
    def __init__(self, win: "MainWindow", kind: str, placeholder: str):
        super().__init__()
        self.win, self.kind, self.placeholder = win, kind, placeholder
        self.setDragDropMode(QAbstractItemView.InternalMove)
        self.setDefaultDropAction(Qt.MoveAction)
        self.setDropIndicatorShown(True)
        self.setSelectionMode(QAbstractItemView.SingleSelection)
        self.setVerticalScrollMode(QAbstractItemView.ScrollPerPixel)
        self.setSpacing(3)
        self.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        self.setResizeMode(QListWidget.Adjust)
        self.setAcceptDrops(True)
        self.setContextMenuPolicy(Qt.CustomContextMenu)
        self.customContextMenuRequested.connect(self._menu)

    @property
    def target(self):
        return "nachweise" if self.kind == "nachweise" else "kontrolle"

    def dragEnterEvent(self, e):
        if e.mimeData().hasUrls():
            e.acceptProposedAction()
        else:
            super().dragEnterEvent(e)

    def dragMoveEvent(self, e):
        if e.mimeData().hasUrls():
            e.acceptProposedAction()
        else:
            super().dragMoveEvent(e)

    def dropEvent(self, e):
        if e.mimeData().hasUrls() and e.source() is not self:
            self.win.add_files([u.toLocalFile() for u in e.mimeData().urls() if u.isLocalFile()], self.target)
            e.acceptProposedAction()
            return
        super().dropEvent(e)
        QTimer.singleShot(0, lambda: self.win.reorder_from_list(self.kind))

    def paintEvent(self, e):
        super().paintEvent(e)
        if self.count() == 0:
            p = QPainter(self.viewport())
            r = self.viewport().rect().adjusted(6, 6, -6, -6)
            pen = p.pen()
            pen.setColor(QColor("#AEB7C5"))
            pen.setStyle(Qt.DashLine)
            pen.setWidth(2)
            p.setPen(pen)
            p.drawRoundedRect(r, 8, 8)
            p.setPen(QColor("#6B7585"))
            f = p.font()
            f.setPointSize(11)
            p.setFont(f)
            p.drawText(r, Qt.AlignCenter | Qt.TextWordWrap, self.placeholder)
            p.end()

    def _menu(self, pos):
        item = self.itemAt(pos)
        if not item:
            return
        photo = self.win.find_photo(item.data(Qt.UserRole))
        if not photo:
            return
        m = QMenu(self)
        a_z = a_z2 = a_mv = None
        if self.kind != "nachweise":
            a_z = m.addAction("Als Foto vom Formblatt – Blatt 1 verwenden (seitengroß)")
            a_z2 = m.addAction("Als Foto vom Formblatt – Blatt 2 verwenden (seitengroß)")
            a_mv = m.addAction("Zu den Fotos verschieben" if photo.is360 else "Als 360°-Aufnahme behandeln")
        a_open = m.addAction("Bild öffnen")
        m.addSeparator()
        a_rm = m.addAction("Entfernen")
        act = m.exec(self.viewport().mapToGlobal(pos))
        if act is None:
            return
        if act in (a_z, a_z2):
            self.win.photo_to_zettel(photo, 1 if act == a_z else 2)
        elif act == a_mv:
            self.win.toggle_360(photo)
        elif act == a_open:
            QDesktopServices.openUrl(QUrl.fromLocalFile(photo.path))
        elif act == a_rm:
            self.win.remove_photo(photo)


class ZettelField(QLabel):
    def __init__(self, win: "MainWindow", blatt: int = 1):
        super().__init__()
        self.win, self.blatt = win, blatt
        self.setObjectName("zettel")
        self.setAcceptDrops(True)
        self.setAlignment(Qt.AlignCenter)
        self.setWordWrap(True)
        self.setFixedSize(270, 300 if blatt == 1 else 150)
        self.setCursor(Qt.PointingHandCursor)
        self.setToolTip(f"Foto vom ausgefüllten Kontroll- bzw. Terminblatt (Blatt {blatt}) hierher ziehen oder anklicken.\n"
                        "Es erscheint im PDF seitengroß direkt nach Seite 1.\n"
                        "Fotos mit dem QR-Code des Formblatts werden beim Einlesen automatisch hier eingesetzt.")
        self.show_empty()

    def show_empty(self):
        self.setPixmap(QPixmap())
        self.setText("Foto Formblatt – Blatt 1\n\nhierher ziehen\noder klicken" if self.blatt == 1
                     else "Blatt 2 (falls benutzt)\nhierher ziehen oder klicken")

    def mousePressEvent(self, e):
        self.win.choose_zettel(self.blatt)

    def dragEnterEvent(self, e):
        if e.mimeData().hasUrls():
            e.acceptProposedAction()

    def dropEvent(self, e):
        paths = [u.toLocalFile() for u in e.mimeData().urls() if u.isLocalFile()]
        imgs = [p for p in paths if os.path.splitext(p)[1].lower() in IMAGE_EXT]
        if any(p.lower().endswith(".zip") for p in paths):  # Handy-Paket auf das Zettel-Feld gezogen
            self.win.add_files(paths, "kontrolle")
            e.acceptProposedAction()
        elif imgs:
            self.win.set_zettel(imgs[0], self.blatt)
            e.acceptProposedAction()


# ---------------------------------------------------------------------------
# Hauptfenster
# ---------------------------------------------------------------------------

PAGE_KONTROLLE, PAGE_FOTOS, PAGE_PDF, PAGE_FREIGABE = range(4)
MAX_MB_OPTIONEN = [("ohne Begrenzung", 0), ("10 MB", 10), ("15 MB", 15), ("20 MB", 20), ("25 MB", 25)]


class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.settings = QSettings("Ingenieurbuero Kuhlmann", APP_NAME)
        self.projekt = Projekt()
        self.project_path: str | None = None
        self.dirty = False
        self.thumbs: dict[str, QPixmap] = {}
        self.pending: set[str] = set()
        self.rows: dict[str, PhotoRow] = {}
        self.open_rows: dict[str, OpenRow] = {}
        self.pool = QThreadPool.globalInstance()
        self.tsig = ThumbSignals()
        self.tsig.done.connect(self._thumb_done)
        self.fields: dict[str, QWidget] = {}
        self.fg_checks: dict[str, QCheckBox] = {}

        self.setWindowIcon(QIcon(asset("icon.ico")))
        self.setAcceptDrops(True)
        self.resize(1320, 880)
        self._build_ui()
        self.new_project(ask=False)

    # ---------- Aufbau ----------
    def _build_ui(self):
        root = QWidget()
        h = QHBoxLayout(root)
        h.setContentsMargins(0, 0, 0, 0)
        h.setSpacing(0)

        side = QFrame()
        side.setObjectName("sidebar")
        side.setFixedWidth(230)
        sv = QVBoxLayout(side)
        sv.setContentsMargins(14, 16, 14, 14)
        sv.setSpacing(6)
        logo = QLabel()
        logo.setObjectName("logoCard")
        logo.setPixmap(QPixmap(asset("logo.png")).scaledToWidth(186, Qt.SmoothTransformation))
        logo.setAlignment(Qt.AlignCenter)
        sv.addWidget(logo)
        sub = QLabel("Stichprobenhafte Kontrolle\nFotodokumentation")
        sub.setAlignment(Qt.AlignCenter)
        self.side_sub = sub
        sv.addWidget(sub)
        sv.addSpacing(14)

        self.nav = QButtonGroup(self)
        for i, (txt, tip) in enumerate([
            ("1   Kontrolle", "Projektdaten, Feststellungen und Foto vom Stiko-Zettel"),
            ("2   Fotos", "Fotos und 360°-Aufnahmen per Drag & Drop, grün/gelb/rot kennzeichnen"),
            ("3   PDF Kontrolle", "PDF der Kontrolle für den Bauleiter erzeugen"),
            ("4   Freigabe", "Nachweise (WhatsApp, E-Mail …) sammeln und Freigabe-PDF erzeugen"),
        ]):
            b = QPushButton(txt)
            b.setObjectName("nav")
            b.setCheckable(True)
            b.setToolTip(tip)
            b.clicked.connect(lambda _=False, k=i: self.go(k))
            self.nav.addButton(b, i)
            sv.addWidget(b)
        sv.addStretch(1)

        self.counts = QLabel()
        self.counts.setWordWrap(True)
        self.counts.setTextFormat(Qt.RichText)
        sv.addWidget(self.counts)
        sv.addSpacing(8)
        for txt, tip, fn in [
            ("⤓  Aus Access importieren…", "Projektdaten aus dem Access-Export (.txt/.json) übernehmen", self.import_dialog),
            ("📂  Öffnen…", "Gespeicherte Kontrolle (.stiko) öffnen, z. B. für die spätere Freigabe", self.open_dialog),
            ("💾  Speichern", "Kontrolle als .stiko-Datei speichern (Strg+S)", self.save),
            ("🖨  Formblatt drucken…", "Formblatt für die Baustelle (Blatt 1 + Blatt 2) als PDF öffnen –\n"
             "Kontrollblatt bzw. Terminblatt, je nach gewählter Art.\n"
             "Projekt-Nr., Bauvorhaben usw. aus Schritt 1 werden eingedruckt.\n"
             "Der QR-Code oben rechts sorgt dafür, dass das Foto vom ausgefüllten Blatt automatisch erkannt wird.",
             self.formular_drucken),
            ("⚙  Einstellungen…", "Spracherkennung (Modellordner)", self.einstellungen),
        ]:
            b = QPushButton(txt)
            b.setObjectName("side")
            b.setToolTip(tip)
            b.clicked.connect(fn)
            sv.addWidget(b)
        sv.addSpacing(18)  # Abstand, damit man nicht versehentlich „Neu“ statt „Speichern“ erwischt
        b_new = QPushButton("＋  Neu…")
        b_new.setObjectName("sideNew")
        b_new.setToolTip("Alles leeren und neu beginnen: stichprobenhafte Kontrolle oder allgemeiner Baustellentermin\n"
                         "(mit Sicherheitsabfrage)")
        b_new.clicked.connect(lambda: self.new_project(ask=True))
        sv.addWidget(b_new)
        ver = QLabel(f"Version {VERSION} · Build {BUILD}")
        ver.setStyleSheet("color:#7F8DA6; font-size:8pt;")
        sv.addSpacing(6)
        sv.addWidget(ver)
        h.addWidget(side)

        self.stack = QStackedWidget()
        self.stack.setObjectName("content")
        self.stack.addWidget(self._page_kontrolle())
        self.stack.addWidget(self._page_fotos())
        self.stack.addWidget(self._page_pdf())
        self.stack.addWidget(self._page_freigabe())
        h.addWidget(self.stack, 1)
        self.setCentralWidget(root)

        QShortcut(QKeySequence.Save, self, activated=self.save)
        QShortcut(QKeySequence.Open, self, activated=self.open_dialog)
        QShortcut(QKeySequence.Paste, self, activated=self.paste)
        self.nav.button(0).setChecked(True)

    def _title(self, text, hint=""):
        w = QWidget()
        v = QVBoxLayout(w)
        v.setContentsMargins(0, 0, 0, 0)
        v.setSpacing(2)
        t = QLabel(text)
        t.setObjectName("pageTitle")
        v.addWidget(t)
        if hint:
            hl = QLabel(hint)
            hl.setObjectName("hint")
            hl.setWordWrap(True)
            v.addWidget(hl)
        return w

    def _lbl(self, t):
        l = QLabel(t)
        l.setObjectName("fieldLabel")
        return l

    def _le(self, key, tip, ph=""):
        w = QLineEdit()
        w.setToolTip(tip)
        w.setPlaceholderText(ph)
        w.textChanged.connect(lambda txt, k=key: self._field_changed(k, txt))
        self.fields[key] = w
        return w

    def _te(self, key, tip, ph, height=78):
        w = QPlainTextEdit()
        w.setToolTip(tip)
        w.setPlaceholderText(ph)
        w.setFixedHeight(height)
        w.textChanged.connect(lambda k=key, ww=w: self._field_changed(k, ww.toPlainText()))
        self.fields[key] = w
        return w

    def _page_kontrolle(self):
        page = QWidget()
        page.setObjectName("content")
        outer = QVBoxLayout(page)
        outer.setContentsMargins(24, 20, 24, 20)
        titel_w = self._title(
            "Kontrolle",
            "Diese Angaben ergeben Seite 1 des PDF. Projektdaten lassen sich aus Access übernehmen "
            "(Knopf links oder .txt-Datei ins Fenster ziehen).")
        self.page1_title = titel_w.findChild(QLabel, "pageTitle")
        outer.addWidget(titel_w)
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.NoFrame)
        scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        inner = QWidget()
        inner.setObjectName("content")
        hl = QHBoxLayout(inner)
        hl.setContentsMargins(0, 10, 6, 0)
        hl.setSpacing(18)

        left = QVBoxLayout()
        left.setSpacing(10)
        artcard = QFrame()
        artcard.setObjectName("card")
        ah = QHBoxLayout(artcard)
        ah.setContentsMargins(14, 10, 14, 10)
        ah.addWidget(self._lbl("Art"))
        ah.addSpacing(10)
        self.art_buttons = {}
        self.art_group = QButtonGroup(self)
        for key, tip in (("stiko", "Stichprobenhafte Kontrolle nach § 68 Abs. 3 BauO NRW – mit Freigabe"),
                         ("termin", "Allgemeiner Baustellentermin – Notizen, ohne Freigabe")):
            rb = QRadioButton(ARTEN[key]["name"])
            rb.setToolTip(tip)
            self.art_group.addButton(rb)
            self.art_buttons[key] = rb
            rb.toggled.connect(lambda on, k=key: on and self._art_gewaehlt(k))
            ah.addWidget(rb)
            ah.addSpacing(18)
        ah.addStretch(1)
        left.addWidget(artcard)

        card = QFrame()
        card.setObjectName("card")
        g = QGridLayout(card)
        g.setContentsMargins(14, 14, 14, 14)
        g.setHorizontalSpacing(10)
        g.setVerticalSpacing(8)
        le, lbl = self._le, self._lbl
        g.addWidget(lbl("Projekt-Nr."), 0, 0)
        g.addWidget(le("projekt_nr", "Projektnummer (wird beim Access-Import gefüllt)"), 0, 1)
        self.lbl_nr = lbl("Kontroll-Nr.")
        g.addWidget(self.lbl_nr, 0, 2)
        g.addWidget(le("kontroll_nr", "Laufende Nummer der Kontrolle in diesem Projekt", "z. B. K01"), 0, 3)
        g.addWidget(lbl("Bauvorhaben"), 1, 0)
        g.addWidget(le("bauvorhaben", "Bezeichnung und Adresse des Bauvorhabens"), 1, 1, 1, 3)
        g.addWidget(lbl("Bauherrschaft"), 2, 0)
        g.addWidget(le("bauherrschaft", "Bauherr / Bauherrin"), 2, 1, 1, 3)
        g.addWidget(lbl("Ausführende Firma"), 3, 0)
        g.addWidget(le("firma", "Ausführendes Bauunternehmen"), 3, 1, 1, 3)
        g.addWidget(lbl("Datum"), 4, 0)
        g.addWidget(le("datum", "Wird automatisch aus dem ersten Foto übernommen, wenn leer", "TT.MM.JJJJ"), 4, 1)
        g.addWidget(lbl("Uhrzeit"), 4, 2)
        g.addWidget(le("uhrzeit", "Wird automatisch aus erstem und letztem Foto übernommen, wenn leer"), 4, 3)
        g.setColumnStretch(1, 1)
        g.setColumnStretch(3, 1)
        left.addWidget(card)

        self.lbl_text = {}
        for key, title, ph in [
            ("bauzustand", "Kontrollierter Bauzustand / Bauteile", "z. B. Bewehrung Bodenplatte vor dem Betonieren"),
            ("feststellungen", "Feststellungen",
             "Was wurde geprüft / gemessen? Gelb markierte Fotos werden automatisch ergänzt."),
            ("beanstandungen", "Mängel aus statischer Sicht", "Freitext. Rot markierte Fotos werden automatisch ergänzt."),
        ]:
            self.lbl_text[key] = lbl(title)
            left.addWidget(self.lbl_text[key])
            left.addWidget(self._te(key, f"{title} – jede Zeile wird im PDF als eigene Zeile gesetzt", ph))

        sig = QFrame()
        sig.setObjectName("card")
        sg = QGridLayout(sig)
        sg.setContentsMargins(14, 12, 14, 12)
        sg.addWidget(lbl("Ort / Datum"), 0, 0)
        sg.addWidget(le("ort_datum", "Erscheint über der Unterschriftslinie"), 0, 1)
        self.lbl_qtwp = lbl("qTWP / Berechtigte Person")
        sg.addWidget(self.lbl_qtwp, 0, 2)
        sg.addWidget(le("qtwp", "Name des qualifizierten Tragwerksplaners bzw. der berechtigten Person "
                                "(wird für die nächste Kontrolle gemerkt)"), 0, 3)
        sg.setColumnStretch(1, 1)
        sg.setColumnStretch(3, 1)
        left.addWidget(sig)

        fr = QFrame()
        fr.setObjectName("card")
        self.freigabe_card = fr
        fg = QGridLayout(fr)
        fg.setContentsMargins(14, 12, 14, 12)
        fg.addWidget(lbl("Freigabe"), 0, 0)
        rh = QHBoxLayout()
        self.rb_erteilt = QRadioButton("Freigabe erteilt")
        self.rb_erteilt.setToolTip("Erscheint auf dem Deckblatt angekreuzt (grün), darunter der Freitext")
        self.rb_nicht = QRadioButton("Freigabe nicht erteilt")
        self.rb_nicht.setToolTip("Erscheint angekreuzt (rot). Der Standardtext wird vorgeschlagen und kann geändert werden.")
        self.rb_group = QButtonGroup(self)
        for rb in (self.rb_erteilt, self.rb_nicht):
            self.rb_group.addButton(rb)
            rb.toggled.connect(lambda on: on and self._entscheidung_changed())
            rh.addWidget(rb)
            rh.addSpacing(16)
        self.entscheidung_hint = QLabel()
        self.entscheidung_hint.setStyleSheet("color:#9A7300;")
        rh.addWidget(self.entscheidung_hint, 1)
        fg.addLayout(rh, 0, 1)
        fg.addWidget(self._te("entscheidung_text", "Steht auf dem Deckblatt unter der Freigabe-Entscheidung",
                              "Freitext (optional). Bei „nicht erteilt“ wird der Standardtext vorgeschlagen.", 54),
                     1, 0, 1, 2)
        fg.setColumnStretch(1, 1)
        left.addWidget(fr)
        left.addStretch(1)
        hl.addLayout(left, 1)

        right_w = QWidget()
        right_w.setFixedWidth(280)
        right = QVBoxLayout(right_w)
        right.setContentsMargins(0, 0, 0, 0)
        right.addWidget(lbl("Foto vom Formblatt – Blatt 1"))
        self.zettel_fields = {}
        for blatt in (1, 2):
            if blatt == 2:
                right.addSpacing(6)
                right.addWidget(lbl("Blatt 2 (Fortsetzung, falls benutzt)"))
            fld = ZettelField(self, blatt)
            self.zettel_fields[blatt] = fld
            right.addWidget(fld)
            zb = QHBoxLayout()
            for txt, tip, fn in [("⟲", "Gegen den Uhrzeigersinn drehen", lambda _=False, b=blatt: self.rotate_zettel(-90, b)),
                                 ("⟳", "Im Uhrzeigersinn drehen", lambda _=False, b=blatt: self.rotate_zettel(90, b)),
                                 ("Entfernen", f"Foto von Blatt {blatt} entfernen", lambda _=False, b=blatt: self.clear_zettel(b))]:
                b = QPushButton(txt)
                b.setToolTip(tip)
                b.clicked.connect(fn)
                zb.addWidget(b)
            right.addLayout(zb)
        note = QLabel("Wird im PDF nach Seite 1 seitengroß eingefügt. Fotos mit dem QR-Code des Formblatts "
                      "werden automatisch erkannt.\n"
                      "Tipp: Ein Foto aus der Fotoliste lässt sich auch per Rechtsklick hierher übernehmen.")
        note.setObjectName("hint")
        note.setWordWrap(True)
        right.addWidget(note)
        right.addStretch(1)
        hl.addWidget(right_w, 0, Qt.AlignTop)

        scroll.setWidget(inner)
        outer.addWidget(scroll, 1)
        return page

    def _page_fotos(self):
        page = QWidget()
        page.setObjectName("content")
        v = QVBoxLayout(page)
        v.setContentsMargins(24, 20, 24, 20)
        top = QHBoxLayout()
        top.addWidget(self._title(
            "Fotos",
            "Handy-Paket (ZIP), Fotos, Sprachmemo oder ganzen StiKo-Ordner hineinziehen. "
            "Fotos vom Kontroll- bzw. Terminblatt werden am QR-Code erkannt."), 1)
        b_add = QPushButton("Bilder hinzufügen…")
        b_add.setToolTip("Bilder über den Dateidialog auswählen")
        b_add.clicked.connect(lambda: self.add_dialog("kontrolle"))
        b_sort = QPushButton("Nach Aufnahmezeit sortieren")
        b_sort.setToolTip("Manuelle Reihenfolge verwerfen und wieder nach Aufnahmezeit ordnen")
        b_sort.clicked.connect(self.sort_time)
        b_nr = QPushButton("Befunde neu nummerieren")
        b_nr.setToolTip("M1, M2 … / P1 … / B1 … anhand von Farbe und Aufnahmezeit neu vergeben")
        b_nr.clicked.connect(self.befunde_neu)
        b_sp = QPushButton("Sprache neu zuordnen")
        b_sp.setToolTip("Bereits umgewandelte Sprachmemos noch einmal den Fotos zuordnen\n"
                        "(z. B. nachdem Fotos ergänzt wurden). Von Hand geschriebene Texte bleiben erhalten.")
        b_sp.clicked.connect(self.sprache_neu_zuordnen)
        for b in (b_add, b_sort, b_nr, b_sp):
            top.addWidget(b, 0, Qt.AlignBottom)
        v.addLayout(top)

        split = QSplitter(Qt.Vertical)
        split.setChildrenCollapsible(False)
        self.list_photos = PhotoList(self, "photos", "Fotos hierher ziehen\n(JPG, HEIC, PNG – auch ganze Ordner)")
        self.list_panos = PhotoList(self, "panos", "360°-Aufnahmen hierher ziehen\n"
                                                   "(Insta360: in der App bzw. Insta360 Studio als 360°-JPG exportieren)")
        for lst, attr in ((self.list_photos, "lbl_photos"), (self.list_panos, "lbl_panos")):
            w = QWidget()
            l = QVBoxLayout(w)
            l.setContentsMargins(0, 8, 0, 0)
            lab = QLabel()
            lab.setObjectName("fieldLabel")
            setattr(self, attr, lab)
            l.addWidget(lab)
            l.addWidget(lst, 1)
            split.addWidget(w)
        split.setSizes([620, 220])
        v.addWidget(split, 1)
        return page

    def _page_pdf(self):
        page = QWidget()
        page.setObjectName("content")
        v = QVBoxLayout(page)
        v.setContentsMargins(24, 20, 24, 20)
        v.addWidget(self._title("PDF der Kontrolle",
                                "Eine Datei für den Bauleiter: Formular, Zettel-Foto, Fotos, 360°."))
        card = QFrame()
        card.setObjectName("card")
        g = QGridLayout(card)
        g.setContentsMargins(18, 16, 18, 16)
        g.setVerticalSpacing(12)
        g.addWidget(QLabel("Fotos pro Seite"), 0, 0)
        self.per_page = QComboBox()
        for n in PhotoPage.LAYOUT:
            self.per_page.addItem(f"{n} Fotos", n)
        self.per_page.setToolTip("2 = groß für Details, 4 = Standard, 6 = kompakt (gilt auch für die Freigabe)")
        self.per_page.setCurrentIndex(max(0, self.per_page.findData(int(self.settings.value("per_page", 4)))))
        self.per_page.currentIndexChanged.connect(self._update_summary)
        g.addWidget(self.per_page, 0, 1)
        g.addWidget(QLabel("Max. Dateigröße"), 1, 0)
        self.max_mb = QComboBox()
        for txt, val in MAX_MB_OPTIONEN:
            self.max_mb.addItem(txt, val)
        self.max_mb.setToolTip("Ist das PDF größer, werden die Bilder automatisch stufenweise verkleinert.\n"
                               "Beim E-Mail-Versand wird ein Anhang um ca. ein Drittel größer – bei einem "
                               "Postfach-Limit von 20 MB daher besser 15 MB wählen.")
        self.max_mb.setCurrentIndex(max(0, self.max_mb.findData(int(self.settings.value("max_mb", 20)))))
        g.addWidget(self.max_mb, 1, 1)
        self.cb_open = QCheckBox("PDF nach dem Erstellen öffnen")
        self.cb_open.setChecked(self.settings.value("open_pdf", "true") == "true")
        g.addWidget(self.cb_open, 2, 0, 1, 2)
        self.cb_save = QCheckBox("Kontrolle zusätzlich als .stiko speichern (für Freigabe oder Korrekturen)")
        self.cb_save.setChecked(self.settings.value("save_project", "true") == "true")
        g.addWidget(self.cb_save, 3, 0, 1, 2)
        g.setColumnStretch(2, 1)
        v.addSpacing(10)
        v.addWidget(card)

        self.summary = QLabel()
        self.summary.setObjectName("hint")
        self.summary.setWordWrap(True)
        self.summary.setTextFormat(Qt.RichText)
        v.addSpacing(10)
        v.addWidget(self.summary)

        b = QPushButton("PDF der Kontrolle erstellen…")
        b.setObjectName("primary")
        b.setToolTip("Speicherort wählen und PDF erzeugen")
        b.clicked.connect(lambda: self.export("kontrolle"))
        v.addSpacing(14)
        v.addWidget(b, 0, Qt.AlignLeft)
        self.last_result = QLabel()
        self.last_result.setObjectName("hint")
        self.last_result.setWordWrap(True)
        v.addWidget(self.last_result)
        v.addStretch(1)
        return page

    def _page_freigabe(self):
        page = QWidget()
        page.setObjectName("content")
        v = QVBoxLayout(page)
        v.setContentsMargins(24, 20, 24, 20)
        top = QHBoxLayout()
        top.addWidget(self._title(
            "Freigabe",
            "Nachweise vom Bauleiter (WhatsApp, E-Mail) rechts hineinziehen oder mit Strg+V einfügen. "
            "Ergibt ein eigenes Freigabe-PDF. Fotos pro Seite und max. Dateigröße wie unter „3 PDF Kontrolle“."), 1)
        b = QPushButton("Freigabe-PDF erstellen…")
        b.setObjectName("primary")
        b.clicked.connect(lambda: self.export("freigabe"))
        top.addWidget(b, 0, Qt.AlignBottom)
        v.addLayout(top)

        split = QSplitter(Qt.Horizontal)
        split.setChildrenCollapsible(False)

        # links: Angaben + offene Punkte
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.NoFrame)
        scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        inner = QWidget()
        inner.setObjectName("content")
        lv = QVBoxLayout(inner)
        lv.setContentsMargins(0, 6, 10, 0)

        fg = QGroupBox("Freigabe")
        fl = QGridLayout(fg)
        fl.addWidget(QLabel("Erteilt am"), 0, 0)
        fl.addWidget(self._le("fg_datum", "Datum der Freigabe", "TT.MM.JJJJ"), 0, 1)
        fl.addWidget(QLabel("Nachweis durch"), 1, 0)
        fl.addWidget(self._le("fg_nachweis", "Z. B. „Fotos des Bauleiters per WhatsApp vom 05.12.2026“"), 1, 1)
        fl.addWidget(QLabel("Erteilt per"), 2, 0, Qt.AlignTop)
        ch = QGridLayout()
        ch.setContentsMargins(0, 0, 0, 0)
        for i, o in enumerate(FREIGABE_OPTIONEN):
            c = QCheckBox(o)
            c.toggled.connect(self._fg_changed)
            self.fg_checks[o] = c
            ch.addWidget(c, i // 2, i % 2)
        fl.addLayout(ch, 2, 1)
        fl.addWidget(QLabel("qTWP / Person"), 3, 0)
        fl.addWidget(self._le("fg_person", "qTWP / berechtigte Person, die freigibt"), 3, 1)
        fl.addWidget(QLabel("Bemerkung"), 4, 0, Qt.AlignTop)
        fl.addWidget(self._te("fg_bemerkung", "Erscheint im Freigabe-PDF", "optional", 60), 4, 1)
        fl.setColumnStretch(1, 1)
        lv.addWidget(fg)

        self.open_box = QGroupBox("Punkte aus der Kontrolle (gelb / rot)")
        self.open_layout = QVBoxLayout(self.open_box)
        self.open_layout.setSpacing(6)
        lv.addWidget(self.open_box)
        self.cb_vergleich = QCheckBox("Bezugsbilder aus der Kontrolle (gelb/rot) im Freigabe-PDF beifügen")
        self.cb_vergleich.setToolTip("Zeigt vor den Nachweisfotos die beanstandeten Bilder der Kontrolle zum Vergleich")
        self.cb_vergleich.setChecked(self.settings.value("vergleich", "true") == "true")
        lv.addWidget(self.cb_vergleich)
        lv.addStretch(1)
        scroll.setWidget(inner)
        split.addWidget(scroll)

        # rechts: Nachweisfotos
        rw = QWidget()
        rv = QVBoxLayout(rw)
        rv.setContentsMargins(10, 6, 0, 0)
        rh = QHBoxLayout()
        self.lbl_nachweise = QLabel()
        self.lbl_nachweise.setObjectName("fieldLabel")
        rh.addWidget(self.lbl_nachweise, 1)
        b_add = QPushButton("Bilder hinzufügen…")
        b_add.clicked.connect(lambda: self.add_dialog("nachweise"))
        b_paste = QPushButton("Einfügen (Strg+V)")
        b_paste.setToolTip("Bild aus der Zwischenablage einfügen, z. B. in WhatsApp Desktop „Kopieren“")
        b_paste.clicked.connect(lambda: self.paste("nachweise"))
        rh.addWidget(b_add)
        rh.addWidget(b_paste)
        rv.addLayout(rh)
        self.list_nachweise = PhotoList(
            self, "nachweise",
            "Nachweisfotos hierher ziehen\n\nWhatsApp: Bilder speichern oder in WhatsApp Desktop kopieren → Strg+V\n"
            "E-Mail: Anhänge speichern, dann Dateien oder Ordner hierher ziehen")
        rv.addWidget(self.list_nachweise, 1)
        split.addWidget(rw)
        split.setSizes([470, 610])
        v.addWidget(split, 1)
        return page

    # ---------- Navigation / Status ----------
    def go(self, i):
        self.stack.setCurrentIndex(i)
        self.nav.button(i).setChecked(True)
        if i == PAGE_PDF:
            self._update_summary()
        if i == PAGE_FREIGABE:
            self._rebuild_open_points()

    def set_dirty(self, on=True):
        self.dirty = on
        self._update_title()
        self._update_counts()

    def _update_title(self):
        name = os.path.basename(self.project_path) if self.project_path else \
            f"Neu: {art_texte(self.projekt.art)['name']}"
        self.setWindowTitle(f"{APP_NAME} {VERSION} (Build {BUILD}) – {name}{' *' if self.dirty else ''}")

    def _update_counts(self):
        p = self.projekt
        bilder = p.photos + p.panos
        txt = f"{len(p.photos)} Fotos · {len(p.panos)} × 360°"
        n = {k: sum(1 for x in bilder if x.status == k) for k in STATUS}
        if any(n.values()):
            txt += (f"<br><span style='color:#F07B7B'>✕ {n['mangel']}</span> &nbsp; "
                    f"<span style='color:#F2C94C'>? {n['pruefen']}</span> &nbsp; "
                    f"<span style='color:#7BC47F'>✓ {n['behoben']}</span>")
            offen = len(p.befunde(nur_offen=True))
            txt += f"<br>Offene Befunde: {offen}" if offen else "<br>Keine offenen Befunde"
        unsicher = sum(1 for x in bilder if x.unsicher)
        if unsicher:
            txt += f"<br><span style='color:#F2C94C'>⚠ {unsicher} Text(e) prüfen</span>"
        txt += "<br>Foto Formblatt: " + ({0: "–", 1: "Blatt 1", 2: "Blatt 1 + 2"}[len(p.zettel_fotos())]
                                              if p.zettel or not p.zettel2 else "Blatt 2")
        if p.nachweise:
            txt += f"<br>Nachweisfotos: {len(p.nachweise)}"
        self.counts.setText(txt)
        offen = p.befunde(nur_offen=True)
        if offen:
            self.entscheidung_hint.setText("Hinweis: offen " + ", ".join(b["nr"] or b["bilder"] for b in offen))
        else:
            self.entscheidung_hint.setText("")
        self.lbl_photos.setText(f"Fotos ({len(p.photos)})")
        self.lbl_panos.setText(f"360°-Aufnahmen ({len(p.panos)})")
        self.lbl_nachweise.setText(f"Nachweisfotos ({len(p.nachweise)})")

    def _update_summary(self):
        p = self.projekt
        n = self.per_page.currentData() or 4
        t = art_texte(p.art)
        lines = ["<b>Seitenaufbau</b>", f"Seite 1: Formular „{t['name']}“"]
        page = 2
        for z, blatt in ((p.zettel, "Blatt 1"), (p.zettel2, "Blatt 2")):
            if z:
                lines.append(f"Seite {page}: Foto vom Formblatt – {blatt} (seitengroß)")
                page += 1
        if p.photos:
            k = -(-len(p.photos) // n)
            lines.append(f"Seite {page}–{page + k - 1}: {len(p.photos)} Fotos, je {n} pro Seite" if k > 1
                         else f"Seite {page}: {len(p.photos)} Foto(s)")
            page += k
        if p.panos:
            lines.append(f"Seite {page}–{page + len(p.panos) - 1}: 360°-Aufnahmen (je eine Seite)"
                         if len(p.panos) > 1 else f"Seite {page}: 360°-Aufnahme")
            page += len(p.panos)
        lines.append(f"<b>Insgesamt ca. {page - 1} Seiten</b>")
        fehlt = [lbl for k, lbl in (("projekt_nr", "Projekt-Nr."), ("bauvorhaben", "Bauvorhaben"),
                                    ("kontroll_nr", t["nr"])) if not p.form.get(k, "").strip()]
        if t["freigabe"] and not p.form.get("entscheidung"):
            fehlt.append("Freigabe erteilt / nicht erteilt")
        if fehlt:
            lines.append(f"<span style='color:{RED}'>Noch leer: {', '.join(fehlt)}</span>")
        unsicher = [p.bildname(x) for x in p.photos + p.panos if x.unsicher]
        if unsicher:
            lines.append(f"<span style='color:#9A7300'>Unsicher erkannte Sprache prüfen: {', '.join(unsicher)}</span>")
        self.summary.setText("<br>".join(lines))

    # ---------- Art: stichprobenhafte Kontrolle / allgemeiner Baustellentermin ----------
    def _art_gewaehlt(self, art):
        if getattr(self, "_loading", False) or art == self.projekt.art:
            return
        self.projekt.art = art
        self._apply_art()
        self.set_dirty()

    def _apply_art(self):
        """Beschriftungen, Freigabe-Bereich und Seitenleiste an die Art anpassen."""
        t = art_texte(self.projekt.art)
        stiko = t["freigabe"]
        self._loading = True
        try:
            self.art_buttons[self.projekt.art if self.projekt.art in ARTEN else "stiko"].setChecked(True)
        finally:
            self._loading = False
        self.side_sub.setText(f"{t['name']}\nFotodokumentation")
        self.page1_title.setText(t["kurz"])
        self.nav.button(0).setText(f"1   {t['kurz']}")
        self.nav.button(2).setText(f"3   PDF {t['kurz']}")
        self.nav.button(3).setVisible(stiko)
        self.lbl_nr.setText(t["nr"])
        self.fields["kontroll_nr"].setToolTip(t["nr_hint"])
        self.fields["kontroll_nr"].setPlaceholderText(t["nr_beispiel"])
        self.lbl_text["bauzustand"].setText(t["bauzustand"])
        self.fields["bauzustand"].setPlaceholderText(t["bauzustand_ph"])
        self.lbl_text["feststellungen"].setText(t["feststellungen"])
        self.fields["feststellungen"].setPlaceholderText(
            "Was wurde geprüft / gemessen? Gelb markierte Fotos werden automatisch ergänzt." if stiko
            else "Notizen zum Termin. Gelb markierte Fotos werden automatisch ergänzt.")
        self.lbl_qtwp.setText(t["unterschrift"])
        self.freigabe_card.setVisible(stiko)
        if not stiko and self.stack.currentIndex() == PAGE_FREIGABE:
            self.go(PAGE_KONTROLLE)
        self._update_title()

    def _frage_art(self) -> str | None:
        """Zu Beginn: Was wird angelegt?"""
        box = QMessageBox(self)
        box.setWindowTitle(APP_NAME)
        box.setIcon(QMessageBox.Question)
        box.setText("<b>Was möchten Sie anlegen?</b>")
        box.setInformativeText("Stichprobenhafte Kontrolle: Kontrolle nach § 68 Abs. 3 BauO NRW mit Freigabe.\n"
                               "Allgemeiner Baustellentermin: nur Notizen und Fotos, keine Freigabe.\n\n"
                               "Die Art lässt sich später auf Seite 1 noch ändern.")
        knoepfe = {box.addButton(ARTEN[k]["name"], QMessageBox.AcceptRole): k for k in ("stiko", "termin")}
        abbr = box.addButton("Abbrechen", QMessageBox.RejectRole)
        vorher = self.settings.value("art", "stiko")
        for b, k in knoepfe.items():
            if k == vorher:
                box.setDefaultButton(b)
        box.exec()
        if box.clickedButton() == abbr:
            return None
        art = knoepfe.get(box.clickedButton())
        if art:
            self.settings.setValue("art", art)
        return art

    # ---------- Formular ----------
    def _field_changed(self, key, text):
        if getattr(self, "_loading", False):
            return
        self.projekt.form[key] = text
        self.set_dirty()

    def _fg_changed(self):
        if getattr(self, "_loading", False):
            return
        self.projekt.fg_per = [o for o, c in self.fg_checks.items() if c.isChecked()]
        self.set_dirty()

    def _entscheidung_changed(self):
        if getattr(self, "_loading", False):
            return
        key = "erteilt" if self.rb_erteilt.isChecked() else "nicht_erteilt" if self.rb_nicht.isChecked() else ""
        self.projekt.form["entscheidung"] = key
        text = self.projekt.form.get("entscheidung_text", "").strip()
        if key == "nicht_erteilt" and not text:
            self._set_field("entscheidung_text", NICHT_ERTEILT_TEXT)
        elif key == "erteilt" and text == NICHT_ERTEILT_TEXT:
            self._set_field("entscheidung_text", "")
        self.set_dirty()

    def _load_form(self):
        self._loading = True
        try:
            e = self.projekt.form.get("entscheidung", "")
            self.rb_group.setExclusive(False)
            self.rb_erteilt.setChecked(e == "erteilt")
            self.rb_nicht.setChecked(e == "nicht_erteilt")
            self.rb_group.setExclusive(True)
            for k, w in self.fields.items():
                v = self.projekt.form.get(k, "")
                if isinstance(w, QLineEdit):
                    w.setText(v)
                else:
                    w.setPlainText(v)
            for o, c in self.fg_checks.items():
                c.setChecked(o in self.projekt.fg_per)
        finally:
            self._loading = False

    def _set_field(self, key, value):
        w = self.fields[key]
        if isinstance(w, QLineEdit):
            w.setText(value)
        else:
            w.setPlainText(value)

    def autofill_zeit(self):
        zr = self.projekt.zeitraum()
        if not zr:
            return
        a, b = zr
        if not self.projekt.form.get("datum", "").strip():
            self._set_field("datum", a.strftime("%d.%m.%Y"))
        if not self.projekt.form.get("uhrzeit", "").strip():
            t = a.strftime("%H:%M") if a.strftime("%H:%M") == b.strftime("%H:%M") or a.date() != b.date() \
                else f"{a:%H:%M} – {b:%H:%M}"
            self._set_field("uhrzeit", t + " Uhr")

    # ---------- Projekt ----------
    def _ask_save(self) -> bool:
        if not self.dirty:
            return True
        r = QMessageBox.question(self, APP_NAME, "Die aktuelle Kontrolle wurde geändert. Speichern?",
                                 QMessageBox.Save | QMessageBox.Discard | QMessageBox.Cancel, QMessageBox.Cancel)
        if r == QMessageBox.Save:
            return self.save()
        return r == QMessageBox.Discard

    def _confirm_new(self) -> bool:
        box = QMessageBox(self)
        box.setWindowTitle(APP_NAME)
        box.setIcon(QMessageBox.Warning if self.dirty else QMessageBox.Question)
        if self.dirty:
            box.setText("<b>Neu beginnen?</b>")
            box.setInformativeText("Die aktuelle Datei hat <b>ungespeicherte Änderungen</b>.\n"
                                   "Ohne Speichern gehen Eingaben, Markierungen und Bildzuordnungen verloren.")
            b_save = box.addButton("Speichern und neu", QMessageBox.AcceptRole)
            b_drop = box.addButton("Verwerfen und neu", QMessageBox.DestructiveRole)
            b_cancel = box.addButton("Abbrechen", QMessageBox.RejectRole)
            box.setDefaultButton(b_cancel)
            box.exec()
            if box.clickedButton() == b_save:
                return self.save()
            return box.clickedButton() == b_drop
        box.setText("<b>Neu beginnen?</b>")
        box.setInformativeText("Die aktuelle Kontrolle bzw. der aktuelle Termin wird aus dem Fenster entfernt. "
                               "Gespeicherte Dateien und PDFs bleiben erhalten.")
        b_ok = box.addButton("Neu beginnen", QMessageBox.AcceptRole)
        b_cancel = box.addButton("Abbrechen", QMessageBox.RejectRole)
        box.setDefaultButton(b_cancel)
        box.exec()
        return box.clickedButton() == b_ok

    def new_project(self, ask=True):
        if ask and not self._confirm_new():
            return
        art = self._frage_art() if ask else (self.settings.value("art", "stiko") or "stiko")
        if art is None:
            return
        self.projekt = Projekt()
        self.projekt.art = art
        ort = self.settings.value("ort", "Düsseldorf")
        self.projekt.form["ort_datum"] = f"{ort}, {dt.date.today():%d.%m.%Y}"
        self.projekt.form["qtwp"] = self.settings.value("qtwp", "")
        self.projekt.form["fg_person"] = self.settings.value("qtwp", "")
        self.project_path = None
        self._load_form()
        self._apply_art()
        for fld in self.zettel_fields.values():
            fld.show_empty()
        self.rebuild_lists()
        self.last_result.setText("")
        self.set_dirty(False)
        self.go(PAGE_KONTROLLE)

    def open_dialog(self):
        if not self._ask_save():
            return
        path, _ = QFileDialog.getOpenFileName(self, "Kontrolle öffnen", self.settings.value("dir_project", ""),
                                              f"StiKo-Kontrolle (*{PROJECT_EXT})")
        if path:
            self.open_project(path)

    def open_project(self, path):
        try:
            pr, fehlend = Projekt.load(path)
        except Exception as e:
            QMessageBox.warning(self, APP_NAME, f"Die Datei konnte nicht geöffnet werden:\n{e}")
            return
        self.projekt = pr
        self.project_path = path
        self.settings.setValue("dir_project", os.path.dirname(path))
        self._load_form()
        self._apply_art()
        self._refresh_zettel()
        self.rebuild_lists()
        self.last_result.setText("")
        self.set_dirty(False)
        if self.stack.currentIndex() == PAGE_FREIGABE:
            self._rebuild_open_points()
        if fehlend:
            QMessageBox.warning(self, APP_NAME, "Diese Bilder wurden nicht mehr gefunden und fehlen:\n\n"
                                + "\n".join(fehlend[:15]) + ("\n…" if len(fehlend) > 15 else ""))

    def _default_name(self, art, ext):
        f = self.projekt.form
        teile = [art] + [f.get(k, "").strip() for k in ("projekt_nr", "kontroll_nr") if f.get(k, "").strip()]
        if art == "Freigabe":
            teile.append(dt.date.today().isoformat())
        else:
            d = self.projekt.zeitraum()
            teile.append((d[0].date() if d else dt.date.today()).isoformat())
        name = "_".join(teile)
        name = "".join(ch if ch.isalnum() or ch in "-_. " else "-" for ch in name)
        return name + ext

    def _default_dir(self):
        return self._arbeitsordner(fragen=False) or self.settings.value("dir_pdf", "")

    def save(self) -> bool:
        if not self.project_path:
            path, _ = QFileDialog.getSaveFileName(
                self, "Kontrolle speichern",
                os.path.join(self._default_dir(), self._default_name("Kontrolle", PROJECT_EXT)),
                f"StiKo-Kontrolle (*{PROJECT_EXT})")
            if not path:
                return False
            self.project_path = path
        try:
            self.projekt.save(self.project_path)
        except Exception as e:
            QMessageBox.warning(self, APP_NAME, f"Speichern fehlgeschlagen:\n{e}")
            return False
        self._remember()
        self.set_dirty(False)
        self.statusBar().showMessage(f"Gespeichert: {self.project_path}", 5000)
        return True

    def _remember(self):
        f = self.projekt.form
        if f.get("qtwp", "").strip():
            self.settings.setValue("qtwp", f["qtwp"].strip())
        ort = f.get("ort_datum", "").split(",")[0].strip()
        if ort and not ort[0].isdigit():
            self.settings.setValue("ort", ort)

    # ---------- Import ----------
    def import_dialog(self):
        path, _ = QFileDialog.getOpenFileName(self, "Access-Export importieren", self.settings.value("dir_import", ""),
                                              "Access-Export (*.txt *.json);;Alle Dateien (*)")
        if path:
            self.settings.setValue("dir_import", os.path.dirname(path))
            self.do_import(path)

    def do_import(self, path):
        try:
            data = read_import_file(path)
        except Exception as e:
            QMessageBox.warning(self, APP_NAME, f"Import fehlgeschlagen:\n{e}")
            return
        if not data:
            QMessageBox.warning(self, APP_NAME, "In der Datei wurden keine bekannten Felder gefunden.\n\n"
                                "Erwartet wird z. B.:\n{ \"projekt_nr\": \"2026-148\", \"bauvorhaben\": \"…\" }")
            return
        for k, v in data.items():
            if k in self.fields:
                self._set_field(k, v)
        self.statusBar().showMessage("Aus Access übernommen: " + ", ".join(FORM_FIELDS[k] for k in data), 8000)
        self.go(PAGE_KONTROLLE)

    # ---------- Bilder ----------
    def dragEnterEvent(self, e):
        if e.mimeData().hasUrls():
            e.acceptProposedAction()

    def dropEvent(self, e):
        self.add_files([u.toLocalFile() for u in e.mimeData().urls() if u.isLocalFile()])

    def _target(self, target):
        if target == "auto":
            return "nachweise" if self.stack.currentIndex() == PAGE_FREIGABE else "kontrolle"
        return target

    def add_dialog(self, target="auto"):
        exts = " ".join(f"*{x}" for x in sorted(IMAGE_EXT))
        paths, _ = QFileDialog.getOpenFileNames(self, "Bilder hinzufügen", self.settings.value("dir_img", ""),
                                                f"Bilder und Handy-Paket ({exts} *.zip);;Handy-Paket (*.zip);;"
                                                f"Bilder ({exts});;Alle Dateien (*)")
        if paths:
            self.settings.setValue("dir_img", os.path.dirname(paths[0]))
            self.add_files(paths, target)

    def _arbeitsordner(self, fragen=True) -> str | None:
        """Ordner der Kontrolle (z. B. StiKo1): dort liegen Bilder, PDF und .stiko.

        Reihenfolge: Ordner der .stiko-Datei, sonst Ordner der ersten Bilder, sonst nachfragen."""
        if self.project_path:
            return os.path.dirname(self.project_path)
        p = self.projekt
        for ph in p.photos + p.panos + p.zettel_fotos() + p.nachweise:
            return os.path.dirname(ph.path)
        if not fragen:
            return None
        d = QFileDialog.getExistingDirectory(
            self, "Ordner der Kontrolle wählen (z. B. StiKo1) – dort werden Bilder, PDF und .stiko abgelegt",
            self.settings.value("dir_img", ""))
        return d or None

    def paste(self, target="auto"):
        """Strg+V: Bilddateien oder ein kopiertes Bild (z. B. aus WhatsApp Desktop) einfügen."""
        target = self._target(target)
        cb = QApplication.clipboard()
        md = cb.mimeData()
        if md is not None and md.hasUrls():
            paths = [u.toLocalFile() for u in md.urls() if u.isLocalFile()]
            if paths:
                self.add_files(paths, target)
                return
        img = cb.image()
        if img.isNull():
            self.statusBar().showMessage("In der Zwischenablage ist kein Bild.", 5000)
            return
        ordner = self._arbeitsordner()
        if not ordner:
            return
        self.settings.setValue("dir_img", ordner)
        prefix = "Nachweis" if target == "nachweise" else "Foto"
        path = os.path.join(ordner, f"{prefix}_eingefuegt_{dt.datetime.now():%Y%m%d_%H%M%S}.jpg")
        if not img.save(path, "JPG", 92):
            QMessageBox.warning(self, APP_NAME, f"Das Bild konnte nicht gespeichert werden:\n{path}")
            return
        self.add_files([path], target)
        self.statusBar().showMessage(f"Bild eingefügt und gespeichert unter {path}", 8000)

    def add_files(self, paths, target="auto"):
        if not paths:
            return
        target = self._target(target)
        ausgepackt = []
        for z in [p for p in paths if p.lower().endswith(".zip")]:
            paths = [p for p in paths if p != z]
            if ist_handy_zip(z):
                try:
                    ausgepackt.append(entpacke_handy_zip(z))
                except Exception as e:
                    QMessageBox.warning(self, APP_NAME, f"ZIP konnte nicht entpackt werden:\n{z}\n{e}")
            else:
                QMessageBox.information(self, APP_NAME, f"Diese ZIP-Datei stammt nicht aus der IK-StiKo-Handy-App:\n{z}")
        paths = paths + ausgepackt
        c = classify_files(paths)
        handy = {}
        self._audio_start = getattr(self, "_audio_start", {})
        for j in c["handy"]:
            try:
                h = lese_handy(j)
            except Exception as e:
                QMessageBox.warning(self, APP_NAME, f"Handy-Paket nicht lesbar:\n{j}\n{e}")
                continue
            handy.update(h["fotos"])
            self._audio_start.update(h["audio"])
            if h.get("art") and h["art"] != self.projekt.art:
                if not (self.projekt.photos or self.projekt.panos or self.projekt.zettel_fotos()):
                    self.projekt.art = h["art"]
                    self._apply_art()
                else:
                    QMessageBox.information(self, APP_NAME, f"Das Handy-Paket ist als „{art_texte(h['art'])['name']}“ "
                                            f"angelegt, die geöffnete Datei als „{art_texte(self.projekt.art)['name']}“.\n"
                                            "Die Art bleibt unverändert – sie lässt sich auf Seite 1 umstellen.")
            for k, v in h["form"].items():
                if not self.projekt.form.get(k, "").strip():
                    self._set_field(k, v)
        if c["projekt"]:
            if self._ask_save():
                self.open_project(c["projekt"][0])
            return
        for imp in c["import"]:
            self.do_import(imp)
        nachweis = target == "nachweise"
        known = self.projekt.known_paths(nachweise=nachweis)
        neu = [p for p in c["bilder"] if os.path.normcase(os.path.abspath(p)) not in known]
        bekannt_audio = {os.path.normcase(os.path.abspath(x["datei"])) for x in self.projekt.sprache}
        audios = [] if nachweis else [a for a in c["audio"]
                                      if os.path.normcase(os.path.abspath(a)) not in bekannt_audio]
        if c["insta_raw"]:
            QMessageBox.information(
                self, APP_NAME,
                "Insta360-Originaldateien (.insp/.insv) können nicht direkt verwendet werden.\n\n"
                "Bitte in der Insta360-App oder in Insta360 Studio als 360°-Foto (JPG) exportieren "
                "und die exportierte Datei hierher ziehen.\n\nBetroffen:\n"
                + "\n".join(os.path.basename(p) for p in c["insta_raw"][:10]))
        if neu:
            karten = not nachweis and erkennung_verfuegbar()
            self._starte(ImportWorker(neu, nachweis, karten, handy), "Bilder werden eingelesen …",
                         lambda photos: self._bilder_fertig(photos, nachweis, audios))
        elif audios:
            self._sprache_starten(audios)
        elif c["bilder"] or c["audio"]:
            self.statusBar().showMessage("Diese Dateien sind schon enthalten.", 5000)

    def _bilder_fertig(self, photos, nachweis, audios):
        zettel_neu = False
        # mehrere Fotos mit dem QR-Code: das nehmen, auf dem das Blatt am vollständigsten zu sehen ist
        kandidaten = sorted([p for p in photos if p.karte in ("zettel", "zettel2")],
                            key=lambda p: -getattr(p, "blatt_anteil", 0.0))
        for p in kandidaten:
            attr = p.karte
            p.karte = ""
            if not nachweis and getattr(self.projekt, attr) is None:  # Foto vom Kontrollblatt -> Protokoll-Seite
                photos.remove(p)
                p.status = ""
                setattr(self.projekt, attr, p)
                zettel_neu = True
        if zettel_neu:
            self._refresh_zettel()
        normal = [p for p in photos if not p.is360]
        panos = [p for p in photos if p.is360]
        key = lambda p: (p.taken, p.name.lower())
        if nachweis:
            self.projekt.nachweise += sorted(normal, key=key)
            if not self.projekt.manuell_sortiert:
                self.projekt.nachweise.sort(key=key)
        elif self.projekt.manuell_sortiert:
            self.projekt.photos += sorted(normal, key=key)
            self.projekt.panos += sorted(panos, key=key)
        else:
            self.projekt.photos += normal
            self.projekt.panos += panos
            self.projekt.sort_by_time()
        vom_handy = sum(1 for p in photos if p.zeitquelle == "handy")
        if not nachweis:
            self.autofill_zeit()
            if self.projekt.sprache:
                self._sprache_zuordnen_alle()
        self.rebuild_lists()
        self.set_dirty()
        if nachweis:
            self.go(PAGE_FREIGABE)
            self.statusBar().showMessage(f"{len(normal)} Nachweisfoto(s) hinzugefügt", 6000)
        else:
            self.go(PAGE_FOTOS)
            msg = f"{len(normal)} Foto(s) und {len(panos)} 360°-Aufnahme(n) hinzugefügt"
            if vom_handy:
                msg += f", {vom_handy} aus der Handy-App"
            if zettel_neu:
                msg += ", Formblatt erkannt"
            self.statusBar().showMessage(msg, 8000)
        if audios:
            self._sprache_starten(audios)

    # ---------- Hintergrund-Aufgaben ----------
    def _starte(self, worker, titel, fertig):
        """Führt worker.run() in einem eigenen Thread aus; Fortschritt und Ergebnis kommen im Hauptthread an."""
        auftrag = _Auftrag(self, worker, titel, fertig)
        self._jobs = getattr(self, "_jobs", [])
        self._jobs.append(auftrag)
        auftrag.start()

    # ---------- Befunde ----------
    def _befunde_bilden(self):
        alle = sorted(self.projekt.photos + self.projekt.panos, key=lambda p: (p.taken or "", p.name.lower()))
        bilde_befunde(alle)

    def befunde_neu(self):
        self._befunde_bilden()
        self.rebuild_lists()
        self.set_dirty()
        self.statusBar().showMessage("Befunde neu nummeriert.", 5000)

    # ---------- Sprache ----------
    def _prog_settings(self) -> QSettings:
        return QSettings(os.path.join(sprache.programmordner(), "IK_StiKo.ini"), QSettings.IniFormat)

    def _modellordner(self) -> str | None:
        wert = self._prog_settings().value("modell", "") or self.settings.value("modell", "")
        gef = sprache.modell_ordner_finden(wert)
        sprache.setze_cuda(self._prog_settings().value("cuda", "") or self.settings.value("cuda", ""), gef or "")
        return gef

    def _sprache_starten(self, audios):
        import importlib.util
        modell = self._modellordner()
        if not modell or importlib.util.find_spec("faster_whisper") is None:
            QMessageBox.information(
                self, APP_NAME,
                "Die Spracherkennung ist noch nicht eingerichtet.\n\n"
                "Bitte unter „Einstellungen“ den Modellordner angeben (Modell mit modell_laden.bat holen).\n"
                "Die Sprachmemo wird übersprungen – die Fotos sind trotzdem eingelesen.")
            return
        self._starte(SpracheWorker(modell, audios, getattr(self, "_audio_start", {})),
                     "Sprachmemo wird umgewandelt …", self._sprache_fertig)

    def _sprache_fertig(self, res):
        zu_foto = allgemein = 0
        warnungen, geraet = [], ""
        for datei, start, quelle, segs, geraet in res:
            r = sprache.ordne_zu(self.projekt, datei, start, segs)
            zu_foto += r["zu_foto"]
            allgemein += r["allgemein"]
            if quelle not in ("Aufnahme", "Handy"):
                warnungen.append(os.path.basename(datei))
        self._set_field("feststellungen", self.projekt.form.get("feststellungen", ""))
        self.rebuild_lists()
        self.set_dirty()
        self.go(PAGE_FOTOS)
        msg = (f"Sprache umgewandelt ({geraet}): {zu_foto} Abschnitt(e) den Fotos zugeordnet, "
               f"{allgemein} unter „Feststellungen“. Texte bitte prüfen – ▶ zum Nachhören.")
        if warnungen:
            msg += ("\n\nAchtung: Bei " + ", ".join(warnungen) + " fehlt die Startzeit in der Datei. "
                    "Die Zuordnung zu den Fotos kann daneben liegen.")
        QMessageBox.information(self, APP_NAME, msg)

    def _sprache_zuordnen_alle(self):
        """Gespeicherte Sprachabschnitte neu verteilen (ohne erneute Umwandlung)."""
        alte = list(self.projekt.sprache)
        for x in alte:
            for seg in x.get("segmente", []):
                t = seg.get("text", "").strip()
                if not t:
                    continue
                for p in self.projekt.photos + self.projekt.panos:
                    if t in p.text:
                        p.text = " ".join(p.text.replace(t, "", 1).split())
                f = self.projekt.form.get("feststellungen", "")
                if t in f:
                    self.projekt.form["feststellungen"] = f.replace(t, "", 1).strip()
        for p in self.projekt.photos + self.projekt.panos:
            p.audio, p.unsicher = [], []
        self.projekt.sprache = []
        for x in alte:
            start = dt.datetime.fromisoformat(x["start"])
            sprache.ordne_zu(self.projekt, x["datei"], start, x.get("segmente", []))
        self._set_field("feststellungen", self.projekt.form.get("feststellungen", ""))

    def sprache_neu_zuordnen(self):
        if not self.projekt.sprache:
            QMessageBox.information(self, APP_NAME, "Es wurde noch keine Sprachmemo eingelesen.")
            return
        self._sprache_zuordnen_alle()
        self.rebuild_lists()
        self.set_dirty()
        self.statusBar().showMessage("Sprache neu zugeordnet.", 5000)

    def play_audio(self, photo):
        try:
            from PySide6.QtMultimedia import QAudioOutput, QMediaPlayer
        except Exception:
            QMessageBox.warning(self, APP_NAME, "Wiedergabe ist auf diesem Rechner nicht verfügbar.")
            return
        if not photo.audio:
            return
        datei = photo.audio[0][0]
        if not os.path.exists(datei):
            QMessageBox.warning(self, APP_NAME, f"Sprachmemo nicht gefunden:\n{datei}")
            return
        teile = [a for a in photo.audio if a[0] == datei]
        von, bis = min(a[1] for a in teile), max(a[2] for a in teile)
        if not hasattr(self, "player"):
            self.player = QMediaPlayer(self)
            self.audio_out = QAudioOutput(self)
            self.player.setAudioOutput(self.audio_out)
            self.player.positionChanged.connect(self._audio_pos)
            self.player.mediaStatusChanged.connect(self._audio_status)
            self._QMP = QMediaPlayer
        self._audio_bereich = (max(0, int(von * 1000) - 400), int(bis * 1000) + 600)
        url = QUrl.fromLocalFile(datei)
        if self.player.source() == url:
            self.player.setPosition(self._audio_bereich[0])
            self.player.play()
        else:
            self._audio_warte = True
            self.player.setSource(url)

    def _audio_status(self, st):
        if getattr(self, "_audio_warte", False) and st in (self._QMP.LoadedMedia, self._QMP.BufferedMedia):
            self._audio_warte = False
            self.player.setPosition(self._audio_bereich[0])
            self.player.play()

    def _audio_pos(self, pos):
        b = getattr(self, "_audio_bereich", None)
        if b and pos >= b[1]:
            self.player.pause()
            self._audio_bereich = None

    # ---------- Einstellungen / Kontrollblatt ----------
    def formular_drucken(self):
        """Kontrollblatt für die Baustelle mit den bekannten Angaben aus Schritt 1 erzeugen und öffnen."""
        f = self.projekt.form
        name = art_texte(self.projekt.art)["blatt"]
        for k in ("projekt_nr", "kontroll_nr"):
            if f.get(k, "").strip():
                name += "_" + re.sub(r"[^\w\-]+", "-", f[k].strip())
        ziel = os.path.join(tempfile.gettempdir(), "IK_StiKo", name + ".pdf")
        os.makedirs(os.path.dirname(ziel), exist_ok=True)
        try:
            export_formular(self.projekt, ziel)
        except PermissionError:
            QMessageBox.warning(self, APP_NAME, "Das Formblatt ist noch in einem anderen Programm geöffnet.\n"
                                "Bitte dort schließen und erneut versuchen.")
            return
        except Exception:
            QMessageBox.critical(self, APP_NAME, "Fehler beim Erstellen:\n\n" + traceback.format_exc())
            return
        QDesktopServices.openUrl(QUrl.fromLocalFile(ziel))
        self.statusBar().showMessage(f"{name.split('_')[0]} geöffnet – bitte doppelseitig oder 2 Blätter drucken.", 8000)

    def einstellungen(self):
        dlg = QDialog(self)
        dlg.setWindowTitle(f"{APP_NAME} – Einstellungen")
        dlg.setMinimumWidth(620)
        v = QVBoxLayout(dlg)
        v.addWidget(self._lbl("Spracherkennung – Modellordner"))
        h = QHBoxLayout()
        ed = QLineEdit(self._prog_settings().value("modell", "") or self.settings.value("modell", ""))
        ed.setPlaceholderText("leer = automatisch (Ordner „modell“ neben dem Programm)")
        ed.setToolTip("Ordner, der die Datei model.bin enthält (bzw. dessen übergeordneter Ordner)")
        h.addWidget(ed, 1)
        b = QPushButton("Wählen…")
        b.clicked.connect(lambda: ed.setText(QFileDialog.getExistingDirectory(dlg, "Modellordner", ed.text()) or ed.text()))
        h.addWidget(b)
        v.addLayout(h)
        v.addSpacing(6)
        v.addWidget(self._lbl("Grafikkarten-Dateien (Ordner „cuda“, optional)"))
        hc = QHBoxLayout()
        ed_cuda = QLineEdit(self._prog_settings().value("cuda", "") or self.settings.value("cuda", ""))
        ed_cuda.setPlaceholderText("leer = automatisch („cuda“ neben dem Programm oder neben dem Modellordner)")
        ed_cuda.setToolTip("Ordner mit den NVIDIA-Dateien (cublas64_12.dll, cudnn64_9.dll …), angelegt mit cuda_laden.bat.\n"
                           "Kann an einer gemeinsamen Stelle liegen und von mehreren Programmen genutzt werden.")
        hc.addWidget(ed_cuda, 1)
        bc = QPushButton("Wählen…")
        bc.clicked.connect(lambda: ed_cuda.setText(
            QFileDialog.getExistingDirectory(dlg, "Ordner mit den Grafikkarten-Dateien", ed_cuda.text()) or ed_cuda.text()))
        hc.addWidget(bc)
        v.addLayout(hc)
        info = QLabel()
        info.setObjectName("hint")
        info.setWordWrap(True)
        v.addWidget(info)

        def pruefen():
            gef = sprache.modell_ordner_finden(ed.text().strip())
            import importlib.util
            motor = importlib.util.find_spec("faster_whisper") is not None
            sprache.setze_cuda(ed_cuda.text(), gef or "")
            cuda = sprache.cuda_status()[0]
            info.setText(
                ("✓ Modell gefunden: " + gef if gef else "✗ Kein Modell gefunden (Datei model.bin fehlt)") + "<br>"
                + ("✓ Spracherkennung eingebaut" if motor else "✗ Spracherkennung fehlt im Programm (faster-whisper)")
                + "<br>" + ("✓ " + sprache.cuda_status()[1] + " – Umwandlung über die Grafikkarte" if cuda
                            else "Grafikkarte: " + sprache.cuda_status()[1] + " – Umwandlung über den Prozessor")
                + "<br>" + ("✓ Erkennung Formblatt (QR-Code) verfügbar" if erkennung_verfuegbar()
                            else "✗ Erkennung Formblatt nicht verfügbar (zxing-cpp fehlt)"))
            info.setTextFormat(Qt.RichText)
            return gef

        ed.textChanged.connect(lambda _t: pruefen())
        ed_cuda.textChanged.connect(lambda _t: pruefen())
        pruefen()
        bt = QPushButton("Spracherkennung testen (Modell laden)")

        def test():
            gef = pruefen()
            if not gef:
                return
            self._starte(ModellTestWorker(gef), "Modell wird geladen …",
                         lambda r: QMessageBox.information(
                             dlg, APP_NAME, f"Spracherkennung bereit.\nRechenwerk: {r[0]}\nLadezeit: {r[1]:.0f} s"))
        bt.clicked.connect(test)
        v.addWidget(bt, 0, Qt.AlignLeft)
        bb = QDialogButtonBox(QDialogButtonBox.Ok | QDialogButtonBox.Cancel)
        bb.accepted.connect(dlg.accept)
        bb.rejected.connect(dlg.reject)
        v.addWidget(bb)
        if dlg.exec() == QDialog.Accepted:
            wert = ed.text().strip()
            ps = self._prog_settings()
            ps.setValue("modell", wert)
            ps.setValue("cuda", ed_cuda.text().strip())
            ps.sync()
            if ps.status() != QSettings.NoError:  # Programmordner nicht beschreibbar -> pro Benutzer
                self.settings.setValue("modell", wert)
                self.settings.setValue("cuda", ed_cuda.text().strip())
        self._modellordner()  # gültige Einstellungen übernehmen

    def sort_time(self):
        self.projekt.sort_by_time()
        self.rebuild_lists()
        self.set_dirty()

    def find_photo(self, pid) -> Photo | None:
        for p in self.projekt.photos + self.projekt.panos + self.projekt.nachweise:
            if p.id == pid:
                return p
        return None

    def remove_photo(self, photo: Photo):
        for lst in (self.projekt.photos, self.projekt.panos, self.projekt.nachweise):
            if photo in lst:
                lst.remove(photo)
        self.rebuild_lists()
        self.set_dirty()

    def rotate_photo(self, photo: Photo, deg):
        photo.rotation = (photo.rotation + deg) % 360
        row = self.rows.get(photo.id)
        if row:
            self._request_thumb(photo)
        self.set_dirty()

    def toggle_360(self, photo: Photo):
        if photo.is360:
            self.projekt.panos.remove(photo)
            photo.is360 = False
            self.projekt.photos.append(photo)
        else:
            self.projekt.photos.remove(photo)
            photo.is360 = True
            photo.rotation = 0
            self.projekt.panos.append(photo)
        if not self.projekt.manuell_sortiert:
            self.projekt.sort_by_time()
        self.rebuild_lists()
        self.set_dirty()

    def _list(self, kind):
        return {"photos": (self.list_photos, self.projekt.photos),
                "panos": (self.list_panos, self.projekt.panos),
                "nachweise": (self.list_nachweise, self.projekt.nachweise)}[kind]

    def reorder_from_list(self, kind):
        lst, src = self._list(kind)
        ids = [lst.item(i).data(Qt.UserRole) for i in range(lst.count())]
        by_id = {p.id: p for p in src}
        neu = [by_id[i] for i in ids if i in by_id]
        neu += [p for p in src if p not in neu]
        src[:] = neu
        self.projekt.manuell_sortiert = True
        self.rebuild_lists()
        self.set_dirty()

    def rebuild_lists(self):
        self.rows.clear()
        for kind, prefix in (("photos", "Bild"), ("panos", "360°-Aufnahme"), ("nachweise", "Nachweis")):
            lst, items = self._list(kind)
            pos = lst.verticalScrollBar().value()
            lst.clear()
            for nr, p in enumerate(items, 1):
                row = PhotoRow(self, p, f"{prefix} {nr}", compact=(kind == "nachweise"))
                it = QListWidgetItem()
                it.setData(Qt.UserRole, p.id)
                it.setSizeHint(QSize(200, row.sizeHint().height()))  # Breite folgt dem Fenster
                lst.addItem(it)
                lst.setItemWidget(it, row)
                self.rows[p.id] = row
                self._request_thumb(p)
            QTimer.singleShot(0, lambda l=lst, v=pos: l.verticalScrollBar().setValue(v))
        self._update_counts()

    def _rebuild_open_points(self):
        while self.open_layout.count():
            w = self.open_layout.takeAt(0).widget()
            if w:
                w.hide()
                w.setParent(None)
                w.deleteLater()
        self.open_rows.clear()
        punkte = self.projekt.offene_punkte()
        if not punkte:
            l = QLabel("Keine gelb oder rot markierten Fotos in der Kontrolle.")
            l.setObjectName("hint")
            self.open_layout.addWidget(l)
            return
        for lbl, p in punkte:
            r = OpenRow(self, lbl, p)
            self.open_layout.addWidget(r)
            self.open_rows[p.id] = r
            self._request_thumb(p)

    # ---------- Kontrollblatt (Zettel) ----------
    @staticmethod
    def _zattr(blatt):
        return "zettel" if blatt == 1 else "zettel2"

    def choose_zettel(self, blatt=1):
        exts = " ".join(f"*{x}" for x in sorted(IMAGE_EXT))
        path, _ = QFileDialog.getOpenFileName(self, f"Foto vom Formblatt – Blatt {blatt}",
                                              self.settings.value("dir_img", ""), f"Bilder ({exts})")
        if path:
            self.set_zettel(path, blatt)

    def set_zettel(self, path, blatt=1):
        ph = make_photo(path)
        ph.is360 = False
        setattr(self.projekt, self._zattr(blatt), ph)
        self._refresh_zettel()
        self.set_dirty()

    def photo_to_zettel(self, photo: Photo, blatt=1):
        for lst in (self.projekt.photos, self.projekt.panos):
            if photo in lst:
                lst.remove(photo)
        photo.is360 = False
        photo.status = ""
        setattr(self.projekt, self._zattr(blatt), photo)
        self._refresh_zettel()
        self.rebuild_lists()
        self.set_dirty()
        self.statusBar().showMessage(f"Als Foto vom Formblatt (Blatt {blatt}) übernommen.", 6000)

    def rotate_zettel(self, deg, blatt=1):
        z = getattr(self.projekt, self._zattr(blatt))
        if z:
            z.rotation = (z.rotation + deg) % 360
            self._refresh_zettel()
            self.set_dirty()

    def clear_zettel(self, blatt=1):
        setattr(self.projekt, self._zattr(blatt), None)
        self._refresh_zettel()
        self.set_dirty()

    def _refresh_zettel(self):
        for blatt, fld in self.zettel_fields.items():
            z = getattr(self.projekt, self._zattr(blatt))
            if not z:
                fld.show_empty()
                continue
            fld.setText("wird geladen …")
            self._request_thumb(z, size=700)

    # ---------- Vorschaubilder ----------
    def _request_thumb(self, photo: Photo, size=None):
        key = thumb_key(photo)
        if key in self.thumbs:
            self._apply_thumb(key)
            return
        if key in self.pending:
            return
        self.pending.add(key)
        size = size or (480 if photo.is360 else 320)
        self.pool.start(ThumbJob(key, photo.path, 0 if photo.is360 else photo.rotation, size, self.tsig))

    def _thumb_done(self, key, qimage):
        self.pending.discard(key)
        if qimage.isNull():
            return
        self.thumbs[key] = QPixmap.fromImage(qimage)
        self._apply_thumb(key)

    def _apply_thumb(self, key):
        pix = self.thumbs[key]
        pid = key.split(":")[0]
        for rows in (self.rows, self.open_rows):
            row = rows.get(pid)
            if row and thumb_key(row.photo) == key:
                row.set_thumb(pix)
        for blatt, fld in self.zettel_fields.items():
            z = getattr(self.projekt, self._zattr(blatt))
            if z and thumb_key(z) == key:
                fld.setText("")
                fld.setPixmap(pix.scaled(fld.size() - QSize(12, 12), Qt.KeepAspectRatio, Qt.SmoothTransformation))

    # ---------- Export ----------
    def export(self, art="kontrolle"):
        p = self.projekt
        if art == "kontrolle":
            if not (p.photos or p.panos or p.zettel_fotos() or any(v.strip() for v in p.form.values())):
                QMessageBox.information(self, APP_NAME, "Es ist noch nichts eingetragen.")
                return
            offen = [b for b in p.befunde(nur_offen=True) if b["status"] == "mangel"]
            e = p.form.get("entscheidung", "")
            if not art_texte(p.art)["freigabe"]:
                pass  # Baustellentermin: keine Freigabe-Entscheidung
            elif not e:
                r = QMessageBox.question(self, APP_NAME, "Auf dem Deckblatt ist weder „Freigabe erteilt“ noch "
                                         "„Freigabe nicht erteilt“ gewählt (siehe Zettel, Schritt 1).\n\n"
                                         "Trotzdem erstellen?", QMessageBox.Yes | QMessageBox.No, QMessageBox.No)
                if r != QMessageBox.Yes:
                    return
            elif e == "erteilt" and offen:
                r = QMessageBox.warning(self, APP_NAME, "„Freigabe erteilt“ ist gewählt, aber es gibt offene Mängel: "
                                        + ", ".join(b["nr"] or b["bilder"] for b in offen) + ".\n\nTrotzdem erstellen?",
                                        QMessageBox.Yes | QMessageBox.No, QMessageBox.No)
                if r != QMessageBox.Yes:
                    return
            name = art_texte(p.art)["kurz"]
            titel = f"PDF {name} speichern"
        else:
            if not (p.nachweise or p.form.get("fg_datum", "").strip() or p.fg_per):
                QMessageBox.information(self, APP_NAME, "Für die Freigabe ist noch nichts eingetragen "
                                        "(Datum, Art der Freigabe oder Nachweisfotos).")
                return
            name, titel = "Freigabe", "Freigabe-PDF speichern"
        start = os.path.join(self._default_dir(), self._default_name(name, ".pdf"))
        path, _ = QFileDialog.getSaveFileName(self, titel, start, "PDF (*.pdf)")
        if not path:
            return
        if not path.lower().endswith(".pdf"):
            path += ".pdf"
        per_page = self.per_page.currentData() or 4
        max_mb = self.max_mb.currentData() or 0
        self.settings.setValue("per_page", per_page)
        self.settings.setValue("max_mb", max_mb)
        self.settings.setValue("open_pdf", "true" if self.cb_open.isChecked() else "false")
        self.settings.setValue("save_project", "true" if self.cb_save.isChecked() else "false")
        self.settings.setValue("vergleich", "true" if self.cb_vergleich.isChecked() else "false")
        self.settings.setValue("dir_pdf", os.path.dirname(path))
        self._remember()

        self.prog = QProgressDialog("PDF wird erstellt …", None, 0, 0, self)
        self.prog.setWindowTitle(APP_NAME)
        self.prog.setWindowModality(Qt.WindowModal)
        self.prog.setMinimumDuration(0)
        self.prog.setAutoClose(False)
        self.prog.setMinimumWidth(360)

        if art == "kontrolle":
            worker = ExportWorker(export_pdf, path, projekt=p, per_page=per_page, max_mb=max_mb)
        else:
            worker = ExportWorker(export_freigabe_pdf, path, projekt=p, per_page=per_page, max_mb=max_mb,
                                  vergleich=self.cb_vergleich.isChecked())
        self.thread = QThread()
        self.worker = worker
        worker.moveToThread(self.thread)
        self.thread.started.connect(worker.run)
        worker.progress.connect(self._export_progress)
        worker.finished.connect(self._export_done)
        worker.failed.connect(self._export_failed)
        worker.finished.connect(self.thread.quit)
        worker.failed.connect(self.thread.quit)
        self.thread.start()

    def _export_progress(self, i, n, text):
        if i >= 0 and n > 0:
            self.prog.setMaximum(n)
            self.prog.setValue(i)
        else:
            self.prog.setMaximum(0)  # laufender Balken
        self.prog.setLabelText(text)

    def _export_done(self, path, res):
        self.prog.close()
        if self.cb_save.isChecked():
            if not self.project_path:
                self.project_path = os.path.splitext(path)[0] + PROJECT_EXT
            try:
                self.projekt.save(self.project_path)
                self.set_dirty(False)
            except Exception as e:
                QMessageBox.warning(self, APP_NAME, f"Projektdatei konnte nicht gespeichert werden:\n{e}")
        mb = res["bytes"] / 1024 / 1024
        info = f"PDF erstellt: {res['pages']} Seiten, {mb:.1f} MB".replace(".", ",")
        if res["level"]:
            info += f" (Bilder verkleinert, Stufe {res['level']})"
        self.statusBar().showMessage(info + f" – {path}", 12000)
        self.last_result.setText(info + f"<br>{path}")
        if not res["limit_ok"]:
            QMessageBox.warning(self, APP_NAME,
                                f"Die eingestellte Obergrenze wurde trotz stärkster Verkleinerung nicht erreicht "
                                f"({mb:.1f} MB).\n\nTipp: 6 Fotos pro Seite wählen oder weniger Bilder aufnehmen.")
        if self.cb_open.isChecked():
            QDesktopServices.openUrl(QUrl.fromLocalFile(path))

    def _export_failed(self, msg):
        self.prog.close()
        QMessageBox.critical(self, APP_NAME, "Das PDF konnte nicht erstellt werden.\n\n" + msg[-1500:])

    def closeEvent(self, e):
        if getattr(self, "_jobs", []):
            QMessageBox.information(self, APP_NAME, "Bitte warten, bis die laufende Verarbeitung fertig ist.")
            e.ignore()
            return
        if self._ask_save():
            e.accept()
        else:
            e.ignore()


def _excepthook(exc_type, exc, tb):
    msg = "".join(traceback.format_exception(exc_type, exc, tb))
    try:
        QMessageBox.critical(None, APP_NAME, "Unerwarteter Fehler:\n\n" + msg[-2000:])
    except Exception:
        print(msg, file=sys.stderr)


def selbsttest() -> str:
    """Prüft die eingebauten Bausteine. Aufruf: IK_StiKo.exe --selbsttest (schreibt IK_StiKo_selbsttest.txt)."""
    import importlib
    zeilen = [f"{APP_NAME} {VERSION} (Build {BUILD})", f"Programmordner: {sprache.programmordner()}"]
    for mod in ("zxingcpp", "cv2", "faster_whisper", "ctranslate2", "av", "onnxruntime", "pillow_heif"):
        try:
            importlib.import_module(mod)
            zeilen.append(f"OK    {mod}")
        except Exception as e:
            zeilen.append(f"FEHLT {mod} ({type(e).__name__})")
    zeilen.append(f"Erkennung Kontrollblatt (QR): {'ja' if erkennung_verfuegbar() else 'nein'}")
    try:  # Kontrollblatt (QR-Codes) und Bericht-PDF einmal probeweise erzeugen
        import tempfile as _tf
        pr = Projekt()
        pr.form["projekt_nr"] = "TEST"
        with _tf.TemporaryDirectory() as tmp:
            for art in ("stiko", "termin"):
                pr.art = art
                export_formular(pr, os.path.join(tmp, f"blatt_{art}.pdf"))
                export_pdf(pr, os.path.join(tmp, f"bericht_{art}.pdf"), 4, 20)
        zeilen.append("OK    PDF Formblätter + Berichte (Kontrolle und Baustellentermin)")
    except Exception as e:
        zeilen.append(f"FEHLER PDF: {type(e).__name__}: {e}")
    m = sprache.modell_ordner_finden(QSettings(os.path.join(sprache.programmordner(), "IK_StiKo.ini"),
                                              QSettings.IniFormat).value("modell", ""))
    zeilen.append(f"Sprachmodell: {m or 'nicht gefunden'}")
    text = "\n".join(zeilen)
    try:
        with open(os.path.join(sprache.programmordner(), "IK_StiKo_selbsttest.txt"), "w", encoding="utf-8") as f:
            f.write(text + "\n")
    except OSError:
        pass
    return text


def main():
    if "--selbsttest" in sys.argv:
        print(selbsttest())
        return
    sys.excepthook = _excepthook
    app = QApplication(sys.argv)
    app.setApplicationName(APP_NAME)
    app.setStyleSheet(STYLE)
    win = MainWindow()
    win.show()
    args = [a for a in sys.argv[1:] if os.path.exists(a)]
    if args:
        QTimer.singleShot(0, lambda: win.add_files(args))
    sys.exit(app.exec())


if __name__ == "__main__":
    main()
