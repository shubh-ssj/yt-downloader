#!/usr/bin/env python3
"""
YT Downloader — PyQt6 GUI wrapper for yt-dlp
Install deps: pip install PyQt6
"""

import sys
import os
import re
import shutil
import subprocess
from pathlib import Path

from PyQt6.QtWidgets import (
    QApplication, QMainWindow, QWidget, QVBoxLayout, QHBoxLayout,
    QLabel, QLineEdit, QPushButton, QTextEdit, QFrame, QDialog,
    QGridLayout, QProgressBar, QSizePolicy, QGraphicsOpacityEffect,
    QMenu, QWidgetAction,
)
from PyQt6.QtCore import (
    Qt, QThread, pyqtSignal, QTimer, QPropertyAnimation,
    QEasingCurve, QRect, pyqtProperty,
)
from PyQt6.QtGui import (
    QTextCursor, QFont, QColor, QPainter, QPen, QLinearGradient,
    QPalette, QBrush,
)


# ─── Resolve yt-dlp executable ───────────────────────────────────────────────
def _find_ytdlp():
    # 1. Look next to the script itself (installed location)
    script_dir = Path(__file__).parent
    local = script_dir / "yt-dlp.exe"
    if local.exists():
        return str(local)
    # 2. Standard PATH lookup
    found = shutil.which("yt-dlp") or shutil.which("yt-dlp.exe")
    if found:
        return found
    # 3. Common Windows install locations
    candidates = [
        Path.home() / "AppData" / "Local" / "Programs" / "Python" / "Scripts" / "yt-dlp.exe",
        Path.home() / "AppData" / "Roaming" / "Python" / "Scripts" / "yt-dlp.exe",
        Path.home() / "scoop" / "shims" / "yt-dlp.exe",
        Path("C:/yt-dlp/yt-dlp.exe"),
        Path("C:/ProgramData/chocolatey/bin/yt-dlp.exe"),
    ]
    scripts_root = Path.home() / "AppData" / "Local" / "Programs" / "Python"
    if scripts_root.exists():
        for sub in scripts_root.iterdir():
            candidates.append(sub / "Scripts" / "yt-dlp.exe")
    for c in candidates:
        if c.exists():
            return str(c)
    return None

YTDLP = _find_ytdlp()
if not YTDLP:
    import tkinter.messagebox as _mb
    _mb.showerror("yt-dlp not found",
        "yt-dlp was not found.\n"
        "Install it from: https://github.com/yt-dlp/yt-dlp/releases\n"
        "Then restart this app.")
    sys.exit(1)

FFMPEG_DIR = str(Path(YTDLP).parent)
BASE_FLAGS = ["--ffmpeg-location", FFMPEG_DIR]

BASE     = Path.home() / "Downloads" / "YT DL"
VIDDIR   = BASE / "Videos"
MUSICDIR = BASE / "Music"
PLAYDIR  = BASE / "Playlists"
THUMBDIR = BASE / "Thumbnails"
SUBDIR   = BASE / "Subtitles"
CLIPDIR  = BASE / "Clips"

for _d in [VIDDIR, MUSICDIR, PLAYDIR, THUMBDIR, SUBDIR, CLIPDIR]:
    _d.mkdir(parents=True, exist_ok=True)

ARCHIVE = BASE / "archive.txt"  # yt-dlp download archive for playlist deduplication


# ─── Colors ───────────────────────────────────────────────────────────────────
BG      = "#080810"
BG2     = "#0e0e1a"
BG3     = "#141428"
CYAN    = "#00e5ff"
CYAN2   = "#0099bb"
MAGENTA = "#e040fb"
AMBER   = "#ffab40"
RED     = "#ff3355"
GREEN   = "#00e676"
YELLOW  = "#ffd740"
TEXT    = "#c8c8e0"
DIM     = "#404060"
DIM2    = "#282840"


# ─── Stylesheet ───────────────────────────────────────────────────────────────
STYLE = f"""
QWidget {{
    background-color: {BG};
    color: {TEXT};
    font-family: 'Consolas', 'Courier New', monospace;
    font-size: 13px;
}}
QMainWindow {{
    background-color: {BG};
}}

/* ── URL Input ── */
QLineEdit {{
    background-color: {BG3};
    color: {CYAN};
    border: 1px solid {DIM};
    border-radius: 6px;
    padding: 9px 14px;
    font-size: 13px;
    selection-background-color: {CYAN};
    selection-color: {BG};
}}
QLineEdit:focus {{
    border: 1px solid {CYAN};
    background-color: #0c0c22;
}}
QLineEdit:hover {{
    border: 1px solid {CYAN2};
}}

/* ── Option Buttons ── */
QPushButton {{
    background-color: {BG2};
    color: {TEXT};
    border: 1px solid {DIM2};
    border-left: 3px solid {DIM};
    border-radius: 5px;
    padding: 11px 16px;
    font-size: 12px;
    text-align: left;
}}
QPushButton:hover {{
    background-color: {BG3};
    color: #ffffff;
    border: 1px solid {DIM};
    border-left: 3px solid {CYAN};
}}
QPushButton:pressed {{
    background-color: #080818;
    border-left: 3px solid {CYAN2};
}}
QPushButton:disabled {{
    color: {DIM};
    border: 1px solid #1a1a2c;
    border-left: 3px solid #1a1a2c;
    background-color: #0a0a14;
}}

/* ── Go Button ── */
QPushButton#goBtn {{
    background-color: {BG3};
    border: 1px solid {CYAN};
    border-left: 1px solid {CYAN};
    border-radius: 6px;
    color: {CYAN};
    font-size: 18px;
    padding: 0px;
    text-align: center;
}}
QPushButton#goBtn:hover {{
    background-color: #0c1c2c;
    color: #ffffff;
}}
QPushButton#goBtn:pressed {{
    background-color: #060e18;
}}

/* ── Small Utility Buttons ── */
QPushButton#openBtn {{
    background-color: transparent;
    border: 1px solid {GREEN};
    border-left: 1px solid {GREEN};
    color: {GREEN};
    border-radius: 4px;
    padding: 3px 10px;
    font-size: 11px;
    text-align: center;
}}
QPushButton#openBtn:hover {{
    background-color: #042010;
    color: #ffffff;
}}
QPushButton#clearBtn {{
    background-color: transparent;
    border: 1px solid {DIM};
    border-left: 1px solid {DIM};
    color: {DIM};
    border-radius: 4px;
    padding: 3px 10px;
    font-size: 11px;
    text-align: center;
}}
QPushButton#clearBtn:hover {{
    border-color: {TEXT};
    color: {TEXT};
    background-color: #14142a;
}}

/* ── Dialog Buttons ── */
QPushButton#dialogOk {{
    background-color: {BG3};
    border: 1px solid {CYAN};
    border-left: 1px solid {CYAN};
    color: {CYAN};
    padding: 9px 24px;
    border-radius: 5px;
    text-align: center;
}}
QPushButton#dialogOk:hover {{
    background-color: #0c1c2c;
    color: #ffffff;
}}
QPushButton#dialogCancel {{
    background-color: transparent;
    border: 1px solid {DIM};
    border-left: 1px solid {DIM};
    color: {DIM};
    padding: 9px 24px;
    border-radius: 5px;
    text-align: center;
}}
QPushButton#dialogCancel:hover {{
    border-color: {TEXT};
    color: {TEXT};
    background-color: #14142a;
}}

/* ── Log ── */
QTextEdit {{
    background-color: {BG2};
    color: {TEXT};
    border: 1px solid {DIM2};
    border-radius: 5px;
    padding: 10px;
    font-family: 'Consolas', 'Courier New', monospace;
    font-size: 12px;
    line-height: 1.5;
}}

/* ── Progress Bar ── */
QProgressBar {{
    background-color: {BG3};
    border: 1px solid {DIM2};
    border-radius: 6px;
    height: 12px;
    text-align: center;
    font-size: 0px;
}}
QProgressBar::chunk {{
    background: qlineargradient(x1:0, y1:0, x2:1, y2:0,
        stop:0 {CYAN2}, stop:1 {CYAN});
    border-radius: 6px;
}}

/* ── Scrollbar ── */
QScrollBar:vertical {{
    background: {BG2};
    width: 6px;
    border-radius: 3px;
    margin: 0;
}}
QScrollBar::handle:vertical {{
    background: {DIM2};
    border-radius: 3px;
    min-height: 20px;
}}
QScrollBar::handle:vertical:hover {{
    background: {CYAN};
}}
QScrollBar::add-line:vertical,
QScrollBar::sub-line:vertical {{
    height: 0px;
}}
QScrollBar:horizontal {{ height: 0px; }}

/* ── Frames ── */
QFrame#divider {{
    background-color: {DIM2};
    border: none;
    max-height: 1px;
}}
QFrame#topAccent {{
    background: qlineargradient(x1:0, y1:0, x2:1, y2:0,
        stop:0 transparent, stop:0.2 {CYAN}, stop:0.8 {CYAN}, stop:1 transparent);
    border: none;
    max-height: 2px;
    min-height: 2px;
}}
QDialog {{
    background-color: {BG};
}}
"""


# ─── Accent colors per button ─────────────────────────────────────────────────
BTN_ACCENTS = ["#00e5ff", "#ff3355", "#ff69b4", "#ffd740", "#00e676", "#448aff", "#e040fb", "#ff6d00"]


# ─── Animated Button ──────────────────────────────────────────────────────────
class AnimButton(QPushButton):
    """Button with a left-to-right hover wash animation and press ripple."""

    def __init__(self, label, accent=CYAN, parent=None):
        super().__init__(label, parent)
        self._accent   = accent
        self._wash     = 0.0     # 0.0 → 1.0 fill progress
        self._timer    = QTimer(self)
        self._timer.setInterval(12)
        self._timer.timeout.connect(self._tick)
        self._entering = False
        self._base_bg  = QColor(BG2)
        self._hover_bg = QColor(BG3)
        self._acc_col  = QColor(accent)
        self.setCursor(Qt.CursorShape.PointingHandCursor)

    def enterEvent(self, e):
        self._entering = True
        self._timer.start()
        super().enterEvent(e)

    def leaveEvent(self, e):
        self._entering = False
        self._timer.start()
        super().leaveEvent(e)

    def _tick(self):
        step = 0.07
        if self._entering:
            self._wash = min(1.0, self._wash + step)
        else:
            self._wash = max(0.0, self._wash - step)
        self.update()
        if self._wash in (0.0, 1.0):
            self._timer.stop()

    def paintEvent(self, event):
        super().paintEvent(event)
        if self._wash <= 0.0 or not self.isEnabled():
            return
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        r = self.rect()
        # Subtle left-to-right color wash overlay
        grad = QLinearGradient(0, 0, r.width(), 0)
        c = QColor(self._acc_col)
        c.setAlphaF(0.18 * self._wash)
        c2 = QColor(self._acc_col)
        c2.setAlphaF(0.05 * self._wash)
        grad.setColorAt(0.0, c)
        grad.setColorAt(1.0, c2)
        p.fillRect(r, grad)
        p.end()


# ─── Glow Progress Bar ────────────────────────────────────────────────────────
class GlowProgressBar(QProgressBar):
    """Progress bar with a animated glow bloom while active."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self._glow      = 0.0
        self._glow_dir  = 1
        self._glow_timer = QTimer(self)
        self._glow_timer.setInterval(40)
        self._glow_timer.timeout.connect(self._tick_glow)
        self._active = False

    def start_glow(self):
        self._active = True
        self._glow_timer.start()

    def stop_glow(self):
        self._active = False
        self._glow_timer.stop()
        self._glow = 0.0
        self.update()

    def _tick_glow(self):
        self._glow += 0.04 * self._glow_dir
        if self._glow >= 1.0:
            self._glow_dir = -1
        if self._glow <= 0.0:
            self._glow_dir = 1
        self.update()

    def paintEvent(self, event):
        super().paintEvent(event)
        if not self._active or self._glow <= 0.0:
            return
        val   = self.value()
        total = self.maximum()
        if total == 0:
            return
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        filled = int(self.width() * val / total)
        glow_c = QColor(CYAN)
        glow_c.setAlphaF(0.35 * self._glow)
        pen = QPen(glow_c, 4)
        pen.setCapStyle(Qt.PenCapStyle.RoundCap)
        p.setPen(pen)
        y = self.height() // 2
        p.drawLine(2, y, max(2, filled - 2), y)
        p.end()


# ─── Download Worker ──────────────────────────────────────────────────────────
class DownloadWorker(QThread):
    output   = pyqtSignal(str, str, bool)
    progress = pyqtSignal(int)
    finished = pyqtSignal(bool, str)

    _PCT_RE   = re.compile(r"\[download\]\s+([\d.]+)%")
    _TIME_RE  = re.compile(r"time=(\d+):(\d+):(\d+)\.(\d+)")
    _SPLIT_RE = re.compile(r"[\r\n]+")
    _NOISE_RE = re.compile(
        r"^(input #|output #|metadata:|stream #|stream mapping|"
        r"major_brand|minor_version|compatible_brands|creation_time|"
        r"handler_name|encoder :|press \[q\]|\[mp4 @|\[out#|"
        r"global headers|muxing overhead|track 1:)",
        re.IGNORECASE
    )
    _NOISE_MID = re.compile(
        r"(sar \d|dar \d|start: \d|bitrate: \d|video:\s+\d|audio:\s+\d|subtitle:\s+\d)",
        re.IGNORECASE
    )

    def __init__(self, cmd, outdir="", clip_duration=0.0):
        super().__init__()
        self.cmd           = cmd
        self.outdir        = outdir
        self.clip_duration = clip_duration

    @staticmethod
    def _to_secs(h, m, s, cs):
        return int(h)*3600 + int(m)*60 + int(s) + int(cs)/100

    def run(self):
        try:
            flags = subprocess.CREATE_NO_WINDOW if sys.platform == "win32" else 0
            proc  = subprocess.Popen(
                self.cmd,
                stdout=subprocess.PIPE,
                stderr=subprocess.STDOUT,
                text=True,
                encoding="utf-8",
                errors="replace",
                creationflags=flags,
            )
            for raw in proc.stdout:
                for line in self._SPLIT_RE.split(raw):
                    line = line.strip()
                    if not line:
                        continue
                    lo = line.lower()

                    if self._NOISE_RE.match(lo) or self._NOISE_MID.search(lo):
                        continue

                    is_progress = (
                        (line.startswith("[download]") and "%" in line and "ETA" in line) or
                        (line.startswith("frame=") and "fps=" in line)
                    )

                    if line.startswith("[download]") and "%" in line and "ETA" in line:
                        m = self._PCT_RE.search(line)
                        if m:
                            self.progress.emit(int(float(m.group(1))))
                    elif line.startswith("frame=") and self.clip_duration > 0:
                        m = self._TIME_RE.search(line)
                        if m:
                            elapsed = self._to_secs(*m.groups())
                            self.progress.emit(min(99, int(elapsed / self.clip_duration * 100)))

                    if any(x in lo for x in ["error", "failed"]):
                        color = RED
                    elif "already been downloaded" in lo:
                        color = YELLOW
                    elif "100%" in line and "[download]" in line:
                        color = GREEN
                    elif line.startswith("[download]"):
                        color = CYAN
                    elif line.startswith("frame="):
                        color = DIM
                    elif line.startswith("[info]") or line.startswith("[youtube]"):
                        color = DIM
                    elif line.startswith("[merger]") or line.startswith("[thumbnailsconvertor]"):
                        color = AMBER
                    else:
                        color = TEXT

                    self.output.emit(line, color, is_progress)
            proc.wait()
            self.finished.emit(proc.returncode == 0, self.outdir)
        except Exception as e:
            self.output.emit(f"Error: {e}", RED, False)
            self.finished.emit(False, "")


# ─── Format Picker Dialog ─────────────────────────────────────────────────────
class FormatDialog(QDialog):
    def __init__(self, heading, options, parent=None):
        super().__init__(parent)
        self.setWindowTitle(heading)
        self.setFixedWidth(300)
        self.setStyleSheet(STYLE)
        self._choice = None

        lay = QVBoxLayout(self)
        lay.setSpacing(6)
        lay.setContentsMargins(20, 20, 20, 20)

        lbl = QLabel(heading.upper())
        lbl.setStyleSheet(f"color: {CYAN}; font-size: 11px; letter-spacing: 2px; margin-bottom: 4px;")
        lay.addWidget(lbl)
        lay.addWidget(self._divider())
        lay.addSpacing(4)

        for i, (label, value) in enumerate(options):
            btn = QPushButton(label)
            btn.setMinimumHeight(42)
            accent = BTN_ACCENTS[i % len(BTN_ACCENTS)]
            btn.setStyleSheet(f"""
                QPushButton {{
                    background-color: {BG2};
                    color: {TEXT};
                    border: 1px solid {DIM2};
                    border-left: 3px solid {accent};
                    border-radius: 5px;
                    padding: 10px 14px;
                    text-align: left;
                }}
                QPushButton:hover {{
                    background-color: {BG3};
                    color: #ffffff;
                    border: 1px solid {DIM};
                    border-left: 3px solid {accent};
                }}
            """)
            btn.clicked.connect(lambda _, v=value: self._pick(v))
            lay.addWidget(btn)

        lay.addSpacing(6)
        cancel = QPushButton("Cancel")
        cancel.setObjectName("dialogCancel")
        cancel.clicked.connect(self.reject)
        lay.addWidget(cancel)

    def _divider(self):
        f = QFrame()
        f.setObjectName("divider")
        f.setFrameShape(QFrame.Shape.HLine)
        return f

    def _pick(self, value):
        self._choice = value
        self.accept()

    def choice(self):
        return self._choice


# ─── Clip Dialog ──────────────────────────────────────────────────────────────
class TimeSegment(QLineEdit):
    full    = pyqtSignal()
    prev    = pyqtSignal()
    focused = pyqtSignal()
    blurred = pyqtSignal()

    _CSS = """
        QLineEdit {
            background: qlineargradient(x1:0, y1:0, x2:0, y2:1,
                stop:0 #1e1530, stop:1 #150e24);
            color: #d4b8ff;
            border: 1px solid #4a2d7a;
            border-bottom: 2px solid #9b6dff;
            border-radius: 6px;
            font-size: 22px;
            font-weight: bold;
            font-family: 'Consolas', monospace;
            padding: 0px;
        }
        QLineEdit:focus {
            background: qlineargradient(x1:0, y1:0, x2:0, y2:1,
                stop:0 #2a1a45, stop:1 #1c1035);
            border: 1px solid #9b6dff;
            border-bottom: 2px solid #c9a0ff;
            color: #ede0ff;
        }
    """

    def __init__(self, max_val=59, parent=None):
        super().__init__(parent)
        self._max_val    = max_val
        self._updating   = False
        self._nav_back   = False  # suppress 00-fill when leaving backwards
        self.setMaxLength(2)
        self.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.setFixedSize(52, 48)
        self.setStyleSheet(self._CSS)
        self.textChanged.connect(self._on_change)

    def focusInEvent(self, e):
        super().focusInEvent(e)
        self.focused.emit()

    def focusOutEvent(self, e):
        super().focusOutEvent(e)
        if not self._nav_back:
            t = self.text().strip()
            if not t:
                self._updating = True
                self.setText("00")
                self._updating = False
            elif len(t) == 1:
                self._updating = True
                self.setText(t.zfill(2))
                self._updating = False
        self._nav_back = False
        self.blurred.emit()

    def _on_change(self, text):
        if self._updating:
            return
        clean = re.sub(r'\D', '', text)
        if clean != text:
            self._updating = True
            self.setText(clean)
            self._updating = False
            return
        if len(clean) == 2:
            if int(clean) > self._max_val:
                self._updating = True
                self.setText(f"{self._max_val:02d}")
                self._updating = False
            else:
                self.full.emit()

    def keyPressEvent(self, e):
        if e.key() in (Qt.Key.Key_Return, Qt.Key.Key_Enter):
            e.accept()
            return
        if e.key() == Qt.Key.Key_Right:
            t = self.text().strip()
            if not t:
                self._updating = True
                self.setText("00")
                self._updating = False
            elif len(t) == 1:
                self._updating = True
                self.setText(t.zfill(2))
                self._updating = False
            self.full.emit()
            e.accept()
            return
        if e.key() == Qt.Key.Key_Left:
            self._nav_back = True
            self.prev.emit()
            e.accept()
            return
        if e.key() == Qt.Key.Key_Backspace and not self.text():
            self._nav_back = True
            self.prev.emit()
            e.accept()
            return
        super().keyPressEvent(e)

    def value(self):
        t = self.text().strip()
        return t.zfill(2) if t else "00"


class TimeInput(QWidget):
    done      = pyqtSignal()
    focused   = pyqtSignal()
    blurred   = pyqtSignal()
    prev_card = pyqtSignal()
    next_card = pyqtSignal()

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        row = QHBoxLayout(self)
        row.setContentsMargins(0, 0, 0, 0)
        row.setSpacing(6)
        self.hh = TimeSegment(max_val=23)
        self.mm = TimeSegment(max_val=59)
        self.ss = TimeSegment(max_val=59)
        sep_css = (
            "color: #5a3a8a; font-size: 20px; font-weight: bold; "
            "background: transparent; padding-bottom: 2px;"
        )
        sep1, sep2 = QLabel(":"), QLabel(":")
        sep1.setStyleSheet(sep_css)
        sep2.setStyleSheet(sep_css)
        row.addStretch()
        for w in (self.hh, sep1, self.mm, sep2, self.ss):
            row.addWidget(w)
        row.addStretch()
        self.hh.full.connect(lambda: self.mm.setFocus())
        self.mm.full.connect(lambda: self.ss.setFocus())
        self.ss.full.connect(self.done.emit)
        self.mm.prev.connect(lambda: self.hh.setFocus())
        self.ss.prev.connect(lambda: self.mm.setFocus())
        # hh.prev and ss.full bubble up to allow cross-card navigation
        self.hh.prev.connect(self.prev_card.emit)
        self.ss.full.connect(self.next_card.emit)
        # Bubble focus signals up from any segment
        for seg in (self.hh, self.mm, self.ss):
            seg.focused.connect(self.focused.emit)
            seg.blurred.connect(self.blurred.emit)

    def focus_first(self):
        self.hh.setFocus()

    def value(self):
        return f"{self.hh.value()}:{self.mm.value()}:{self.ss.value()}"

    def is_valid(self):
        return bool(re.match(r"^\d{2}:\d{2}:\d{2}$", self.value()))


class ClipDialog(QDialog):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Download Clip")
        self.setFixedWidth(370)
        self.setStyleSheet(STYLE)

        lay = QVBoxLayout(self)
        lay.setSpacing(10)
        lay.setContentsMargins(20, 20, 20, 20)

        title = QLabel("✂  CLIP TIME RANGE")
        title.setStyleSheet(
            "color: #c9a0ff; font-size: 11px; letter-spacing: 3px; font-family: Consolas;"
        )
        lay.addWidget(title)

        div = QFrame()
        div.setFrameShape(QFrame.Shape.HLine)
        div.setStyleSheet("background-color: #2e1a4e; max-height: 1px; border: none;")
        lay.addWidget(div)
        lay.addSpacing(4)

        self.start = self._make_card(lay, "START")
        lay.addSpacing(6)
        self.end   = self._make_card(lay, "END")

        self.err_lbl = QLabel("")
        self.err_lbl.setStyleSheet(f"color: {RED}; font-size: 11px; min-height: 16px;")
        lay.addWidget(self.err_lbl)
        lay.addSpacing(4)

        row = QHBoxLayout()
        row.setSpacing(8)
        cancel = QPushButton("Cancel")
        cancel.setObjectName("dialogCancel")
        cancel.setDefault(False)
        cancel.setAutoDefault(False)
        cancel.clicked.connect(self.reject)
        ok = QPushButton("Download Clip")
        ok.setStyleSheet("""
            QPushButton {
                background: qlineargradient(x1:0, y1:0, x2:1, y2:0,
                    stop:0 #7b3fbf, stop:1 #a060e0);
                color: #f0e6ff;
                border: none;
                border-radius: 5px;
                padding: 10px 24px;
                font-size: 12px;
                font-weight: bold;
                font-family: Consolas;
            }
            QPushButton:hover {
                background: qlineargradient(x1:0, y1:0, x2:1, y2:0,
                    stop:0 #9050d0, stop:1 #b878f0);
            }
            QPushButton:pressed {
                background: qlineargradient(x1:0, y1:0, x2:1, y2:0,
                    stop:0 #5a2a90, stop:1 #7840b0);
            }
        """)
        ok.setDefault(False)
        ok.setAutoDefault(False)
        ok.clicked.connect(self._validate)
        row.addWidget(cancel)
        row.addWidget(ok)
        lay.addLayout(row)

        self.start.done.connect(lambda: self.end.focus_first())
        self.start.next_card.connect(lambda: self.end.focus_first())
        self.end.prev_card.connect(lambda: self.start.ss.setFocus())

    def _make_card(self, lay, label):
        card = QWidget()
        card.setStyleSheet("""
            QWidget {
                background: qlineargradient(x1:0, y1:0, x2:0, y2:1,
                    stop:0 #1a1030, stop:1 #110a22);
                border: 1px solid #3a2060;
                border-radius: 10px;
            }
        """)
        cl = QVBoxLayout(card)
        cl.setContentsMargins(16, 10, 16, 14)
        cl.setSpacing(8)
        lbl = QLabel(label)
        lbl.setStyleSheet(
            "color: #7a50a0; font-size: 9px; letter-spacing: 3px; "
            "font-family: Consolas; border: none; background: transparent;"
        )
        cl.addWidget(lbl)
        time_input = TimeInput()
        cl.addWidget(time_input)
        lay.addWidget(card)

        _dim_css = """
            QWidget {
                background: qlineargradient(x1:0, y1:0, x2:0, y2:1,
                    stop:0 #1a1030, stop:1 #110a22);
                border: 1px solid #3a2060;
                border-radius: 10px;
            }
        """
        _glow_css = """
            QWidget {
                background: qlineargradient(x1:0, y1:0, x2:0, y2:1,
                    stop:0 #241540, stop:1 #180f30);
                border: 1px solid #8855cc;
                border-radius: 10px;
            }
        """
        time_input.focused.connect(lambda: card.setStyleSheet(_glow_css))
        time_input.blurred.connect(lambda: card.setStyleSheet(_dim_css))
        return time_input

    def showEvent(self, e):
        super().showEvent(e)
        self.start.focus_first()

    def _validate(self):
        if not self.start.is_valid():
            self.err_lbl.setText("Enter a valid start time.")
            return
        if not self.end.is_valid():
            self.err_lbl.setText("Enter a valid end time.")
            return
        if self.start.value() >= self.end.value():
            self.err_lbl.setText("End time must be after start time.")
            return
        self.accept()

    def values(self):
        return self.start.value(), self.end.value()


# ─── Pulsing Dot Widget ───────────────────────────────────────────────────────
class PulseDot(QWidget):
    def __init__(self, color=CYAN, parent=None):
        super().__init__(parent)
        self.setFixedSize(10, 10)
        self._color  = QColor(color)
        self._alpha  = 255
        self._timer  = QTimer(self)
        self._timer.timeout.connect(self._tick)
        self._step   = -8
        self._active = False

    def start(self):
        self._active = True
        self._timer.start(40)
        self.update()

    def stop(self):
        self._active = False
        self._timer.stop()
        self._alpha = 80
        self.update()

    def _tick(self):
        self._alpha += self._step
        if self._alpha <= 60:
            self._step = 8
        if self._alpha >= 255:
            self._step = -8
        self.update()

    def paintEvent(self, event):
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        c = QColor(self._color)
        c.setAlpha(self._alpha)
        p.setBrush(c)
        p.setPen(Qt.PenStyle.NoPen)
        p.drawEllipse(1, 1, 8, 8)


# ─── Dot Grid Background ─────────────────────────────────────────────────────
class DotGrid(QWidget):
    """Paints a subtle dot-grid pattern across the entire background."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents)
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        self.lower()

    def paintEvent(self, event):
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        dot = QColor(CYAN)
        dot.setAlpha(18)
        p.setBrush(dot)
        p.setPen(Qt.PenStyle.NoPen)
        spacing = 28
        for x in range(0, self.width() + spacing, spacing):
            for y in range(0, self.height() + spacing, spacing):
                p.drawEllipse(x - 1, y - 1, 2, 2)
        p.end()



# ─── Section Panel ────────────────────────────────────────────────────────────
class SectionPanel(QWidget):
    """Subtle framed panel for grouping UI sections."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)

    def paintEvent(self, event):
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        r = self.rect().adjusted(1, 1, -1, -1)
        # Very subtle background
        bg = QColor(14, 14, 26, 180)
        p.setBrush(bg)
        p.setPen(Qt.PenStyle.NoPen)
        p.drawRoundedRect(r, 8, 8)
        # Border
        border = QColor(CYAN)
        border.setAlpha(28)
        p.setPen(QPen(border, 1))
        p.setBrush(Qt.BrushStyle.NoBrush)
        p.drawRoundedRect(r, 8, 8)
        p.end()





# ─── Update Worker ────────────────────────────────────────────────────────────
class UpdateWorker(QThread):
    output   = pyqtSignal(str, str)   # (line, color)
    finished = pyqtSignal(bool, str)  # (updated, new_version)

    def run(self):
        try:
            flags = subprocess.CREATE_NO_WINDOW if sys.platform == "win32" else 0
            proc = subprocess.Popen(
                [YTDLP, "-U"],
                stdout=subprocess.PIPE,
                stderr=subprocess.STDOUT,
                text=True,
                encoding="utf-8",
                errors="replace",
                creationflags=flags,
            )
            updated = False
            version = ""
            for line in proc.stdout:
                line = line.rstrip()
                if not line:
                    continue
                lo = line.lower()
                if "up to date" in lo or "latest" in lo:
                    color = CYAN
                    updated = False
                elif "updated" in lo or "downloading" in lo:
                    color = GREEN
                    updated = True
                elif "error" in lo:
                    color = RED
                else:
                    color = DIM
                if "yt-dlp" in lo and any(c.isdigit() for c in line):
                    version = line.strip()
                self.output.emit(line, color)
            proc.wait()
            self.finished.emit(updated, version)
        except Exception as e:
            self.output.emit(f"Update error: {e}", RED)
            self.finished.emit(False, "")


class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("YT Downloader")
        self.setMinimumSize(760, 740)
        self.resize(820, 800)
        self.setStyleSheet(STYLE)
        self.worker             = None
        self._update_worker     = None
        self._last_outdir       = ""
        self._last_was_progress = False
        self._build_ui()
        # Fade in on launch
        self._opacity_effect = QGraphicsOpacityEffect(self)
        self.centralWidget().setGraphicsEffect(self._opacity_effect)
        self._fade_anim = QPropertyAnimation(self._opacity_effect, b"opacity")
        self._fade_anim.setDuration(400)
        self._fade_anim.setStartValue(0.0)
        self._fade_anim.setEndValue(1.0)
        self._fade_anim.setEasingCurve(QEasingCurve.Type.OutCubic)
        self._fade_anim.start()

    # ── UI Construction ───────────────────────────────────────────────────────

    def _build_ui(self):
        root = QWidget()
        self.setCentralWidget(root)
        main = QVBoxLayout(root)
        main.setSpacing(0)
        main.setContentsMargins(0, 0, 0, 0)

        # ── Dot grid background (sits behind everything)
        self._dot_grid = DotGrid(root)
        self._dot_grid.setGeometry(root.rect())
        self._dot_grid.lower()

        def _root_resize(e, _orig=root.resizeEvent):
            _orig(e)
            self._dot_grid.setGeometry(root.rect())
        root.resizeEvent = _root_resize

        # ── Top accent line
        accent_line = QFrame()
        accent_line.setObjectName("topAccent")
        accent_line.setFixedHeight(2)
        main.addWidget(accent_line)

        # ── Inner content with padding
        inner = QWidget()
        inner_lay = QVBoxLayout(inner)
        inner_lay.setContentsMargins(28, 20, 28, 20)
        inner_lay.setSpacing(0)
        main.addWidget(inner)

        # ── Header — clean title with glow underline
        hdr_widget = QWidget()
        hdr_widget.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        hdr_lay = QVBoxLayout(hdr_widget)
        hdr_lay.setContentsMargins(0, 8, 0, 8)
        hdr_lay.setSpacing(6)

        title = QLabel("YT  DOWNLOADER")
        title.setAlignment(Qt.AlignmentFlag.AlignCenter)
        title.setStyleSheet(
            f"color: {CYAN}; font-size: 26px; font-weight: bold; "
            f"letter-spacing: 8px; background: transparent; padding: 0px;"
        )
        hdr_lay.addWidget(title)

        # Glow underline
        glow_line = QFrame()
        glow_line.setObjectName("topAccent")
        glow_line.setFixedHeight(2)
        hdr_lay.addWidget(glow_line)

        # ── Header action buttons row
        hdr_btn_row = QHBoxLayout()
        hdr_btn_row.setSpacing(6)
        hdr_btn_row.addStretch()

        self.update_btn = QPushButton("↑  Update yt-dlp")
        self.update_btn.setFixedHeight(26)
        self.update_btn.setStyleSheet(f"""
            QPushButton {{
                background: transparent;
                border: 1px solid {DIM};
                border-radius: 4px;
                color: {DIM};
                font-size: 11px;
                padding: 2px 10px;
            }}
            QPushButton:hover {{
                border-color: {GREEN};
                color: {GREEN};
            }}
        """)
        self.update_btn.clicked.connect(self._manual_update)
        hdr_btn_row.addWidget(self.update_btn)

        about_btn = QPushButton("ℹ  About")
        about_btn.setFixedHeight(26)
        about_btn.setStyleSheet(f"""
            QPushButton {{
                background: transparent;
                border: 1px solid {DIM};
                border-radius: 4px;
                color: {DIM};
                font-size: 11px;
                padding: 2px 10px;
            }}
            QPushButton:hover {{
                border-color: {CYAN};
                color: {CYAN};
            }}
        """)
        about_btn.clicked.connect(self._show_about)
        hdr_btn_row.addWidget(about_btn)
        hdr_lay.addLayout(hdr_btn_row)

        inner_lay.addWidget(hdr_widget)
        inner_lay.addSpacing(14)

        # ── URL row
        url_row = QHBoxLayout()
        url_row.setSpacing(8)
        self.url_input = QLineEdit()
        self.url_input.setPlaceholderText("  Paste YouTube URL here...")
        self.url_input.setMinimumHeight(42)
        self.url_input.returnPressed.connect(self._on_url_enter)
        go = QPushButton("▶")
        go.setObjectName("goBtn")
        go.setFixedSize(46, 42)
        go.setToolTip("Download")
        go.clicked.connect(self._on_url_enter)
        url_row.addWidget(self.url_input)
        url_row.addWidget(go)
        inner_lay.addLayout(url_row)
        inner_lay.addSpacing(18)

        # ── Divider
        inner_lay.addWidget(self._divider())
        inner_lay.addSpacing(14)

        # ── Section label
        sec_lbl = QLabel("DOWNLOAD OPTIONS")
        sec_lbl.setStyleSheet(f"color: {DIM}; font-size: 10px; letter-spacing: 2px; margin-bottom: 6px;")
        inner_lay.addWidget(sec_lbl)
        inner_lay.addSpacing(6)

        # ── Buttons section panel
        btn_panel = SectionPanel()
        btn_panel_lay = QVBoxLayout(btn_panel)
        btn_panel_lay.setContentsMargins(10, 10, 10, 10)
        btn_panel_lay.setSpacing(0)

        # ── Option buttons — 2-column grid
        OPTS = [
            ("▶   Download Video",            self._dl_video),
            ("♪   Download Audio (MP3)",       self._dl_mp3),
            ("☰   Download Playlist",          self._dl_playlist),
            ("⊡   Download Thumbnail",         self._dl_thumb),
            ("≡   Download Subtitles",         self._dl_subs),
            ("≋   Export Chapter Timestamps",  self._dl_chapters),
            ("✂   Download Clip",              self._dl_clip),
            ("⊕   Download Native Audio",      self._dl_native),
        ]
        grid = QGridLayout()
        grid.setSpacing(7)
        grid.setColumnStretch(0, 1)
        grid.setColumnStretch(1, 1)
        self.opt_buttons = []
        for i, (label, slot) in enumerate(OPTS):
            accent = BTN_ACCENTS[i]
            btn = AnimButton(label, accent=accent)
            btn.setMinimumHeight(52)
            btn.setStyleSheet(f"""
                QPushButton {{
                    background-color: {BG2};
                    color: {TEXT};
                    border: 1px solid {DIM2};
                    border-left: 3px solid {accent};
                    border-radius: 5px;
                    padding: 11px 14px;
                    font-size: 12px;
                    text-align: left;
                }}
                QPushButton:hover {{
                    background-color: {BG3};
                    color: #ffffff;
                    border: 1px solid {DIM};
                    border-left: 3px solid {accent};
                }}
                QPushButton:pressed {{
                    background-color: #080818;
                }}
                QPushButton:disabled {{
                    color: {DIM};
                    border: 1px solid {DIM2};
                    border-left: 3px solid {DIM2};
                    background-color: #0a0a14;
                }}
            """)
            btn.clicked.connect(slot)
            grid.addWidget(btn, i // 2, i % 2)
            self.opt_buttons.append(btn)

        btn_panel_lay.addLayout(grid)
        inner_lay.addWidget(btn_panel)
        inner_lay.addSpacing(10)

        # ── Progress bar
        self.progress_bar = GlowProgressBar()
        self.progress_bar.setRange(0, 100)
        self.progress_bar.setValue(0)
        self.progress_bar.setFixedHeight(12)
        self.progress_bar.hide()
        inner_lay.addWidget(self.progress_bar)
        inner_lay.addSpacing(8)

        # ── Log section panel
        log_panel = SectionPanel()
        log_panel_lay = QVBoxLayout(log_panel)
        log_panel_lay.setContentsMargins(10, 10, 10, 10)
        log_panel_lay.setSpacing(6)

        # ── Log output
        self.log = QTextEdit()
        self.log.setReadOnly(True)
        self.log.setMinimumHeight(260)

        # ── Log header row
        log_hdr = QHBoxLayout()
        log_hdr.setSpacing(6)

        self.pulse_dot = PulseDot(CYAN)
        log_hdr.addWidget(self.pulse_dot)

        log_tag = QLabel("OUTPUT LOG")
        log_tag.setStyleSheet(f"color: {DIM}; font-size: 10px; letter-spacing: 2px;")
        log_hdr.addWidget(log_tag)
        log_hdr.addStretch()

        self.status_lbl = QLabel("idle")
        self.status_lbl.setStyleSheet(f"color: {DIM}; font-size: 11px;")
        log_hdr.addWidget(self.status_lbl)
        log_hdr.addSpacing(6)

        self.open_btn = QPushButton("⊡  Open Folder")
        self.open_btn.setObjectName("openBtn")
        self.open_btn.setFixedHeight(24)
        self.open_btn.hide()
        self.open_btn.clicked.connect(self._open_folder)
        log_hdr.addWidget(self.open_btn)

        clear_btn = QPushButton("✕  Clear")
        clear_btn.setObjectName("clearBtn")
        clear_btn.setFixedHeight(24)
        clear_btn.clicked.connect(self.log.clear)
        log_hdr.addWidget(clear_btn)

        log_panel_lay.addLayout(log_hdr)
        log_panel_lay.addWidget(self.log)
        inner_lay.addWidget(log_panel)

        self._log("Ready.  Paste a URL above or choose a download option.", CYAN)

    def _divider(self):
        f = QFrame()
        f.setObjectName("divider")
        f.setFrameShape(QFrame.Shape.HLine)
        return f

    # ── Logging ───────────────────────────────────────────────────────────────

    def _log(self, text, color=TEXT, is_progress=False):
        safe = text.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
        html = (
            f'<span style="color:{color};font-family:Consolas,monospace;'
            f'font-size:12px;line-height:1.6;">{safe}</span>'
        )
        cursor = self.log.textCursor()
        if is_progress and self._last_was_progress:
            cursor.movePosition(QTextCursor.MoveOperation.End)
            cursor.movePosition(QTextCursor.MoveOperation.StartOfLine,
                                QTextCursor.MoveMode.KeepAnchor)
            cursor.removeSelectedText()
            cursor.insertHtml(html)
        else:
            cursor.movePosition(QTextCursor.MoveOperation.End)
            if is_progress or self._last_was_progress:
                cursor.insertHtml('<br>' + html)
            else:
                cursor.insertHtml(html + '<br>')
            # Subtle flash on the log border for important lines
            if not is_progress and color in (GREEN, RED, CYAN):
                self._flash_log(color)
        self._last_was_progress = is_progress
        self.log.setTextCursor(cursor)
        self.log.moveCursor(QTextCursor.MoveOperation.End)

    def _flash_log(self, color):
        """Briefly light up the log border in the line's color then fade back."""
        steps  = [(color, 80), (color, 40), (DIM2, 0)]
        delays = [0, 120, 260]
        for (c, _), delay in zip(steps, delays):
            QTimer.singleShot(delay, lambda col=c: self.log.setStyleSheet(
                f"QTextEdit {{ background-color: {BG2}; color: {TEXT}; "
                f"border: 1px solid {col}; border-radius: 5px; "
                f"padding: 10px; font-family: Consolas, monospace; font-size: 12px; }}"
            ))

    # ── State ─────────────────────────────────────────────────────────────────

    def _set_busy(self, busy):
        for b in self.opt_buttons:
            b.setEnabled(not busy)
        self.url_input.setEnabled(not busy)
        if busy:
            self.status_lbl.setText("running")
            self.status_lbl.setStyleSheet(f"color: {CYAN}; font-size: 11px;")
            self.open_btn.hide()
            self.progress_bar.setValue(0)
            self.progress_bar.show()
            self.progress_bar.start_glow()
            self.pulse_dot.start()
        else:
            self.status_lbl.setText("idle")
            self.status_lbl.setStyleSheet(f"color: {DIM}; font-size: 11px;")
            self.progress_bar.stop_glow()
            self.pulse_dot.stop()

    def _get_url(self):
        url = self.url_input.text().strip()
        if not url:
            self._log("[!] Paste a URL first.", RED)
            return None
        if "youtube.com" not in url and "youtu.be" not in url:
            self._log("[!] Not a YouTube URL.", RED)
            return None
        return url

    def _open_folder(self):
        if self._last_outdir:
            os.startfile(self._last_outdir)

    # ── Run worker ────────────────────────────────────────────────────────────

    def _run(self, cmd, outdir=""):
        self._set_busy(True)
        self._last_was_progress = False
        self._log("\n[ Connecting... ]", CYAN)
        self.worker = DownloadWorker(cmd, str(outdir))
        self.worker.output.connect(lambda t, c, p: self._log(t, c, p))
        self.worker.progress.connect(self.progress_bar.setValue)
        self.worker.finished.connect(self._on_done)
        self.worker.start()

    def _on_done(self, success, outdir):
        self._set_busy(False)
        if success:
            self.progress_bar.setValue(100)
            self._log("\n[+] Done.", GREEN)
            self._last_outdir = outdir
            if outdir:
                self.open_btn.show()
        else:
            self.progress_bar.hide()
            self._log("\n[!] Failed — check the log above.", RED)

    # ── URL paste handler ─────────────────────────────────────────────────────

    def _on_url_enter(self):
        url = self._get_url()
        if not url:
            return
        dlg = FormatDialog("Download as...", [
            ("▶   Video",        "video"),
            ("♪   MP3",          "mp3"),
            ("⊕   Native Audio", "native"),
            ("☰   Playlist",     "playlist"),
        ], self)
        if dlg.exec() and dlg.choice():
            {
                "video":    self._dl_video,
                "mp3":      self._dl_mp3,
                "native":   self._dl_native,
                "playlist": self._dl_playlist,
            }[dlg.choice()]()

    # ── Download actions ──────────────────────────────────────────────────────

    def _dl_video(self):
        url = self._get_url()
        if not url: return
        self._run([YTDLP] + BASE_FLAGS + [
            "--no-playlist", "--no-write-thumbnail",
            "-P", str(VIDDIR), url,
        ], VIDDIR)

    def _dl_mp3(self):
        url = self._get_url()
        if not url: return
        self._run([YTDLP] + BASE_FLAGS + [
            "--no-playlist",
            "-x", "--audio-format", "mp3", "--audio-quality", "0",
            "--no-write-thumbnail", "--embed-thumbnail",
            "-o", str(MUSICDIR / "%(title)s.%(ext)s"), url,
        ], MUSICDIR)

    def _dl_playlist(self):
        url = self._get_url()
        if not url: return
        dlg = FormatDialog("Playlist format", [
            ("▶   Video", "video"),
            ("♪   MP3",   "mp3"),
        ], self)
        if not dlg.exec() or not dlg.choice(): return
        if dlg.choice() == "video":
            self._run([YTDLP] + BASE_FLAGS + [
                "--ignore-errors", "--no-write-thumbnail",
                "--download-archive", str(ARCHIVE),
                "-P", str(PLAYDIR), url,
            ], PLAYDIR)
        else:
            self._run([YTDLP] + BASE_FLAGS + [
                "--ignore-errors",
                "-x", "--audio-format", "mp3", "--audio-quality", "0",
                "--no-write-thumbnail", "--embed-thumbnail",
                "--download-archive", str(ARCHIVE),
                "-o", str(PLAYDIR / "%(title)s.%(ext)s"), url,
            ], PLAYDIR)

    def _dl_thumb(self):
        url = self._get_url()
        if not url: return
        self._run([YTDLP] + BASE_FLAGS + [
            "--no-playlist", "--skip-download",
            "--write-thumbnail", "--convert-thumbnails", "jpg",
            "-o", str(THUMBDIR / "%(title)s.%(ext)s"), url,
        ], THUMBDIR)

    def _dl_subs(self):
        url = self._get_url()
        if not url: return
        self._run([YTDLP] + BASE_FLAGS + [
            "--no-playlist", "--skip-download", "--no-write-thumbnail",
            "--write-subs", "--write-auto-subs",
            "--sub-langs", "en", "--convert-subs", "srt",
            "-o", str(SUBDIR / "%(title)s.%(ext)s"), url,
        ], SUBDIR)

    def _dl_chapters(self):
        import json
        url = self._get_url()
        if not url: return
        self._log("\n[ Exporting chapters... ]", CYAN)
        flags = subprocess.CREATE_NO_WINDOW if sys.platform == "win32" else 0
        try:
            result = subprocess.run(
                [YTDLP] + BASE_FLAGS + [
                    "--no-playlist", "--skip-download", "--no-write-thumbnail",
                    "--print", "%(title)s",
                    "--print", "%(chapters)j",
                    url,
                ],
                capture_output=True, text=True,
                encoding="utf-8", errors="replace",
                creationflags=flags,
            )
            output_lines = result.stdout.strip().splitlines()
            title   = output_lines[0].strip() if output_lines else ""
            content = output_lines[1].strip() if len(output_lines) >= 2 else ""
            safe_title = re.sub(r'[\\/*?:"<>|]', "", title).strip() or "chapters"

            if not content or content == "None":
                self._log("[!] This video has no chapters.", YELLOW)
                return

            data = json.loads(content)
            chapters = data.get("chapters") if isinstance(data, dict) else (data if isinstance(data, list) else [])

            if not chapters:
                self._log("[!] No chapters found in the response.", YELLOW)
                return

            def fmt_time(secs):
                s = int(secs)
                return f"{s//3600:02d}:{(s%3600)//60:02d}:{s%60:02d}"

            lines = [f"{fmt_time(c['start_time'])} - {c['title']}" for c in chapters]
            out = BASE / f"{safe_title}_chapters.txt"
            out.write_text("\n".join(lines), encoding="utf-8")
            self._log(f"[+] Saved {len(lines)} chapters to: {out}", GREEN)
            for line in lines:
                self._log(f"    {line}", DIM)
            self._last_outdir = str(BASE)
            self.open_btn.show()
        except Exception as e:
            self._log(f"[!] {e}", RED)

    def _dl_clip(self):
        url = self._get_url()
        if not url: return
        dlg = ClipDialog(self)
        if not dlg.exec(): return
        start, end = dlg.values()
        start_safe = start.replace(":", ".")
        end_safe   = end.replace(":", ".")

        def ts(t):
            h, m, s = t.split(":")
            return int(h)*3600 + int(m)*60 + int(s)
        clip_duration = max(1.0, ts(end) - ts(start))

        self._set_busy(True)
        self._last_was_progress = False
        self._log("\n[ Connecting... ]", CYAN)
        cmd = [YTDLP] + BASE_FLAGS + [
            "--no-playlist", "--no-write-thumbnail", "--no-embed-thumbnail",
            "--no-config",
            "--js-runtimes", "node",
            "-f", "bestvideo[height<=1080]+bestaudio/best[height<=1080]",
            "--download-sections", f"*{start}-{end}",
            "--merge-output-format", "mp4",
            "--windows-filenames",
            "-P", str(CLIPDIR),
            "-o", f"%(title)s [{start_safe} to {end_safe}].%(ext)s",
            url,
        ]
        self.worker = DownloadWorker(cmd, str(CLIPDIR), clip_duration=clip_duration)
        self.worker.output.connect(lambda t, c, p: self._log(t, c, p))
        self.worker.progress.connect(self.progress_bar.setValue)
        self.worker.finished.connect(self._on_done)
        self.worker.start()

    def _dl_native(self):
        url = self._get_url()
        if not url: return
        self._run([YTDLP] + BASE_FLAGS + [
            "--no-playlist", "-f", "bestaudio",
            "--no-write-thumbnail", "--no-embed-thumbnail",
            "-o", str(MUSICDIR / "%(title)s.%(ext)s"), url,
        ], MUSICDIR)

    # ── yt-dlp Update ─────────────────────────────────────────────────────────

    def _show_about(self):
        menu = QMenu(self)
        menu.setStyleSheet(f"""
            QMenu {{
                background-color: {BG2};
                border: 1px solid {DIM};
                border-radius: 6px;
                padding: 8px 0px;
                font-family: Consolas, monospace;
                font-size: 12px;
                color: {TEXT};
            }}
            QMenu::item {{
                padding: 4px 20px;
                background: transparent;
            }}
            QMenu::separator {{
                height: 1px;
                background: {DIM2};
                margin: 4px 8px;
            }}
        """)

        def _add_label(text, color):
            lbl = QLabel(text)
            lbl.setStyleSheet(
                f"color: {color}; font-family: Consolas, monospace; "
                f"font-size: 12px; padding: 4px 20px; background: transparent;"
            )
            lbl.setContentsMargins(0, 0, 0, 0)
            wa = QWidgetAction(menu)
            wa.setDefaultWidget(lbl)
            menu.addAction(wa)

        _add_label("YT Downloader  v1.0", CYAN)
        menu.addSeparator()
        _add_label("Developer:   SSJ", TEXT)
        _add_label("Email:   magnusshadowmend@gmail.com", CYAN)
        _add_label("GitHub:   github.com/shubh-ssj", CYAN)
        menu.addSeparator()
        _add_label("Built with yt-dlp + PyQt6", DIM)

        btn = self.sender()
        menu.exec(btn.mapToGlobal(btn.rect().bottomLeft()))

    def _manual_update(self):
        if self._update_worker and self._update_worker.isRunning():
            return
        self.update_btn.setEnabled(False)
        self._log("\n[ Checking for yt-dlp updates... ]", CYAN)
        self._update_worker = UpdateWorker()
        self._update_worker.output.connect(lambda t, c: self._log(t, c))
        self._update_worker.finished.connect(self._on_manual_update_done)
        self._update_worker.start()

    def _on_manual_update_done(self, updated, version):
        self.update_btn.setEnabled(True)
        if updated:
            self._log(f"\n[+] yt-dlp updated successfully. {version}".strip(), GREEN)
        else:
            self._log(f"\n[✓] yt-dlp is up to date. {version}".strip(), CYAN)


# ─── Entry Point ──────────────────────────────────────────────────────────────
if __name__ == "__main__":
    app = QApplication(sys.argv)
    app.setStyle("Fusion")
    # Resolve correct base path whether running frozen (PyInstaller) or as script
    if getattr(sys, 'frozen', False):
        base_path = Path(sys.executable).parent
    else:
        base_path = Path(__file__).parent
    icon_path = base_path / "yt_downloader.ico"
    if icon_path.exists():
        from PyQt6.QtGui import QIcon
        app.setWindowIcon(QIcon(str(icon_path)))
    win = MainWindow()
    win.show()
    sys.exit(app.exec())
