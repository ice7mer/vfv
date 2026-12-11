"""Extras for MediaPlayer.py: themes, screenshot, split, GIF, subtitles, drag and drop,
Arabic/English, settings, round-cassette audio player and rendering tweaks.

Hooked up in MediaPlayer.py by `install_extras(mp)`. Screenshot (full size), Split and GIF need
ffmpeg: on PATH, next to this file, or `pip install imageio-ffmpeg`.
Run `python player_extras.py` for a self-check of the subtitle parser.
"""
import bisect
import glob
import os
import re
import shutil
import sys

from PyQt5.QtCore import *
from PyQt5.QtGui import *
from PyQt5.QtMultimedia import QMediaMetaData, QMediaPlayer
from PyQt5.QtWidgets import *

import vfv_settings as S
from vfv_cassette import CassettePlayer
from vfv_i18n import is_rtl, set_language, tr
from vfv_icon import app_icon, draw_icon

AUDIO_EXTS = {".mp3", ".wav", ".wma", ".flac", ".m4a", ".aac", ".ogg", ".oga", ".opus"}
VIDEO_EXTS = {".mp4", ".3gp", ".mkv", ".avi", ".mov", ".wmv", ".3g2", ".m4v", ".asf", ".3gpp", ".flv",
              ".webm", ".mpg", ".mpeg", ".ts"}
MEDIA_EXTS = AUDIO_EXTS | VIDEO_EXTS
SUB_EXTS = {".srt", ".vtt"}
COMPACT = QSize(500, 600)   # window size while the audio player is shown


def _use_system_gstreamer():
    """Linux packaged builds can lose GStreamer's plugin dir ('no element "identity"'); point it at the system one."""
    if not sys.platform.startswith("linux"):
        return
    cur = os.environ.get("GST_PLUGIN_SYSTEM_PATH_1_0", "")
    if os.path.isfile(os.path.join(cur, "libgstcoreelements.so")):
        return
    for d in glob.glob("/usr/lib/*/gstreamer-1.0") + ["/usr/lib/gstreamer-1.0"]:
        if os.path.isfile(os.path.join(d, "libgstcoreelements.so")):
            os.environ["GST_PLUGIN_SYSTEM_PATH_1_0"] = os.environ["GST_PLUGIN_PATH_1_0"] = d
            for sc in glob.glob("/usr/lib/*/gstreamer1.0/gstreamer-1.0/gst-plugin-scanner"):
                os.environ["GST_PLUGIN_SCANNER"] = sc
            return


_use_system_gstreamer()  # runs at import, before MediaPlayer.py creates QMediaPlayer

# ---------------------------------------------------------------- themes ---
THEMES = {
    "Dark":          dict(win="#101010", base="#191919", alt="#353535", text="#ffffff", btn="#414141", acc="#2a82da"),
    "Light":         dict(win="#f2f2f2", base="#ffffff", alt="#e2e2e2", text="#202020", btn="#cfcfcf", acc="#1a73e8"),
    "Midnight Blue": dict(win="#0b1426", base="#101c33", alt="#1a2a4a", text="#e6edf7", btn="#1f3560", acc="#4da3ff"),
    "Purple Night":  dict(win="#150f24", base="#1d1533", alt="#2b2048", text="#f0e9ff", btn="#3a2a66", acc="#b074ff"),
    "Forest":        dict(win="#0e1a14", base="#13241b", alt="#1d3528", text="#e5f5ea", btn="#24503a", acc="#3ddc84"),
    "Sunset":        dict(win="#1f1210", base="#2a1815", alt="#3d2420", text="#fff0e8", btn="#5a3029", acc="#ff7a45"),
    "High Contrast": dict(win="#000000", base="#000000", alt="#1a1a1a", text="#ffffff", btn="#000000", acc="#ffe600"),
}

ENCODINGS = [("Auto", "auto"), ("UTF-8", "utf-8-sig"), ("Arabic (Windows-1256)", "cp1256"),
             ("Western (Windows-1252)", "cp1252"), ("Cyrillic (Windows-1251)", "cp1251"),
             ("Turkish (Windows-1254)", "cp1254")]


def _on(color):
    """Black or white, whichever reads better on `color`."""
    return "#000000" if QColor(color).lightness() > 128 else "#ffffff"


def _rgba(color, alpha):
    c = QColor(color)
    return f"rgba({c.red()},{c.green()},{c.blue()},{alpha})"


# ------------------------------------------------------------- subtitles ---
_CUE = re.compile(r"((?:\d+:)?\d{1,2}:\d{2}[,.]\d{1,3})\s*-->\s*((?:\d+:)?\d{1,2}:\d{2}[,.]\d{1,3})")


def _ms(stamp):
    p = re.split(r"[:,.]", stamp)  # [h,] m, s, ms
    h = int(p[-4]) if len(p) == 4 else 0
    return ((h * 60 + int(p[-3])) * 60 + int(p[-2])) * 1000 + int(p[-1].ljust(3, "0"))


def parse_subs(text):
    """SRT or WebVTT text -> sorted [(start_ms, end_ms, html)]."""
    cues = []
    for block in re.split(r"\n\s*\n", text.replace("\r\n", "\n").replace("\r", "\n")):
        lines = block.strip("\n").split("\n")
        for i, line in enumerate(lines):
            m = _CUE.search(line)
            if not m:
                continue
            body = re.sub(r"\{[^}]*\}", "", "\n".join(lines[i + 1:]))   # {\an8} style tags
            body = re.sub(r"<(?!/?(?:i|b|u)\b)[^>]*>", "", body)        # keep only <i> <b> <u>
            body = body.strip().replace("&", "&amp;").replace("\n", "<br>")
            if body:
                cues.append((_ms(m.group(1)), _ms(m.group(2)), body))
            break
    return sorted(cues)


def read_text(path, enc="auto"):
    with open(path, "rb") as f:
        data = f.read()
    if enc != "auto":
        return data.decode(enc, errors="replace")
    if data[:2] in (b"\xff\xfe", b"\xfe\xff"):
        return data.decode("utf-16")
    try:
        return data.decode("utf-8-sig")
    except UnicodeDecodeError:
        # shortcut: guesses Arabic (cp1256); other languages pick Subtitles > Encoding
        return data.decode("cp1256", errors="replace")


def text_at(cues, starts, ms):
    i = bisect.bisect_right(starts, ms)
    return "<br>".join(c[2] for c in cues[max(0, i - 3):i] if c[0] <= ms < c[1])


class SubtitleItem(QGraphicsTextItem):
    """Centered text with a translucent box, drawn on top of the video."""
    def __init__(self):
        super().__init__()
        self.bg_alpha, self.bold = 150, True
        self.setZValue(10)
        self.setDefaultTextColor(QColor("white"))
        self.setAcceptedMouseButtons(Qt.NoButton)
        opt = self.document().defaultTextOption()
        opt.setAlignment(Qt.AlignCenter)
        opt.setTextDirection(Qt.LayoutDirectionAuto)  # Arabic lines render right-to-left
        self.document().setDefaultTextOption(opt)

    def paint(self, painter, option, widget=None):
        if self.bg_alpha:
            painter.setPen(Qt.NoPen)
            painter.setBrush(QColor(0, 0, 0, self.bg_alpha))
            painter.drawRoundedRect(self.boundingRect(), 6, 6)
        super().paint(painter, option, widget)


# ---------------------------------------------------------------- ffmpeg ---
def find_ffmpeg():
    here = [os.path.dirname(os.path.abspath(__file__)), getattr(sys, "_MEIPASS", "")]
    for d in here:
        for name in ("ffmpeg.exe", "ffmpeg"):
            p = os.path.join(d, name)
            if d and os.path.isfile(p):
                return p
    exe = shutil.which("ffmpeg")
    if exe:
        return exe
    try:
        import imageio_ffmpeg
        return imageio_ffmpeg.get_ffmpeg_exe()
    except Exception:
        return None


class FfmpegJob(QObject):
    """Runs ffmpeg argument lists one after another, then calls done(ok, message)."""
    def __init__(self, ffmpeg, cmds, done, parent, progress_text=None):
        super().__init__(parent)
        self.ffmpeg, self.cmds, self.done, self.over = ffmpeg, list(cmds), done, False
        self.proc = QProcess(self)
        self.proc.setProcessChannelMode(QProcess.MergedChannels)
        self.proc.finished.connect(self.on_finished)
        self.proc.errorOccurred.connect(self.on_error)
        self.dlg = None
        if progress_text:
            self.dlg = QProgressDialog(progress_text, tr("Cancel"), 0, 0, parent)
            self.dlg.setWindowModality(Qt.WindowModal)
            self.dlg.setAutoClose(False)
            self.dlg.setAutoReset(False)
            self.dlg.setMinimumDuration(0)
            self.dlg.canceled.connect(self.cancel)
            self.dlg.show()
        self.start_next()

    def start_next(self):
        if not self.cmds:
            return self.finish(True, "")
        self.proc.start(self.ffmpeg, ["-hide_banner", "-loglevel", "error", "-nostdin", "-y"] + self.cmds.pop(0))

    def on_finished(self, code, status):
        if self.over:
            return
        if code != 0:
            out = bytes(self.proc.readAll()).decode(errors="replace")[-600:] or "ffmpeg failed"
            return self.finish(False, out)
        self.start_next()

    def on_error(self, err):
        if self.over:
            return
        if err == QProcess.FailedToStart:
            self.finish(False, "Could not start ffmpeg")

    def cancel(self):
        if self.over:
            return
        try:
            if self.proc.state() != QProcess.NotRunning:
                self.proc.kill()
                self.proc.waitForFinished(1500)
        except Exception:
            pass
        self.finish(False, "Cancelled")

    def finish(self, ok, msg):
        if self.over:
            return
        self.over = True
        if self.dlg:
            try:
                self.dlg.canceled.disconnect(self.cancel)
            except Exception:
                pass
            self.dlg.hide()
            self.dlg.deleteLater()
            self.dlg = None
        cb = self.done
        self.done = None
        if cb:
            cb(ok, msg)
        self.deleteLater()

    def start_next(self):
        if not self.cmds:
            return self.finish(True, "")
        self.proc.start(self.ffmpeg, ["-hide_banner", "-loglevel", "error", "-nostdin", "-y"] + self.cmds.pop(0))

    def on_finished(self, code, status):
        if self.over:
            return
        if code != 0:
            return self.finish(False, bytes(self.proc.readAll()).decode(errors="replace")[-600:] or "ffmpeg failed")
        self.start_next()

    def on_error(self, err):
        if err == QProcess.FailedToStart:
            self.finish(False, "Could not start ffmpeg")

    def cancel(self):
        self.proc.kill()
        self.finish(False, "Cancelled")

    def finish(self, ok, msg):
        if self.over:
            return
        self.over = True
        if self.dlg:
            self.dlg.canceled.disconnect()  # close() would emit it again
            self.dlg.close()
        self.done(ok, msg)
        self.deleteLater()


def stamp(sec):
    sec = int(sec)
    return "%02d-%02d-%02d" % (sec // 3600, sec % 3600 // 60, sec % 60)


def stem(path):
    return os.path.splitext(os.path.basename(path))[0]


def folder_cover(path):
    """cover.jpg / folder.png / <track name>.jpg next to an audio file."""
    folder = os.path.dirname(path)
    try:
        files = {f.lower(): f for f in os.listdir(folder)}
    except OSError:
        return None
    for name in (stem(path), "cover", "folder", "front", "album", "albumart"):
        for ext in (".jpg", ".jpeg", ".png"):
            hit = files.get((name + ext).lower())
            if hit:
                img = QImage(os.path.join(folder, hit))
                if not img.isNull():
                    return img
    return None


def gl_available():
    try:
        ctx = QOpenGLContext()
        if not ctx.create():
            return False
        surface = QOffscreenSurface()
        surface.setFormat(ctx.format())
        surface.create()
        if not surface.isValid():
            return False
        ok = ctx.makeCurrent(surface)
        ctx.doneCurrent()
        surface.destroy()
        return bool(ok)
    except Exception:
        return False


# ---------------------------------------------------------------- extras ---
class Extras(QObject):
    def __init__(self, w):
        super().__init__(w)
        self.w = w
        self._tr = []                     # (setter, English text): re-applied when the language changes
        self.job, self.qt_tr = None, None
        self.cues, self.starts, self.sub_path = [], [], None
        self.shift, self.scale, self.margin, self.enc, self.key = 0, 1.0, 0.04, S.get("sub_encoding"), None
        self.audio_mode, self.full_size, self.gl_on, self.cover_cache = False, None, False, (None, None)

        icon = app_icon()
        w.setWindowIcon(icon)
        QApplication.instance().setWindowIcon(icon)
        QApplication.setDesktopFileName("vfv")

        scene = w.videoItem.scene()
        scene.setBackgroundBrush(Qt.black)  # letterbox bars stay black in light themes
        self.item = SubtitleItem()
        scene.addItem(self.item)
        self.item.hide()

        self.cassette = CassettePlayer()
        w.stack.addWidget(self.cassette)    # page 2: shown instead of the video for audio files

        self.toast = QLabel(w)
        self.toast.setStyleSheet("background: rgba(0,0,0,190); color: white; padding: 8px 14px; border-radius: 8px;")
        self.toast.hide()
        self.toast_timer = QTimer(self, singleShot=True, interval=3000)
        self.toast_timer.timeout.connect(self.toast.hide)

        self.build_menus()

        # drag and drop: the window takes drops; scroll areas would swallow them otherwise
        w.setAcceptDrops(True)
        for area in w.findChildren(QAbstractScrollArea):
            area.setAcceptDrops(False)
            area.viewport().setAcceptDrops(False)
        w.installEventFilter(self)

        mp = w.mediaPlayer
        w.playlist.currentMediaChanged.connect(self.on_media)
        mp.stateChanged.connect(lambda st: self.cassette.set_playing(st == QMediaPlayer.PlayingState))
        mp.playbackRateChanged.connect(self.cassette.set_rate)
        mp.mediaStatusChanged.connect(self.on_status)
        mp.videoAvailableChanged.connect(self.on_video_available)
        mp.metaDataChanged.connect(self.refresh_meta)
        mp.error.connect(lambda *_: QMessageBox.warning(w, tr("Playback error"), mp.errorString()))
        QTimer.singleShot(500, self.check_backend)

        self.timer = QTimer(self, interval=100)
        self.timer.timeout.connect(self.refresh)
        self.timer.start()

        self.apply_settings()
        self.apply_shortcuts()
        w.volume_slider.valueChanged.connect(lambda v: S.get("remember_volume") and S.put("volume", v))

    def check_backend(self):
        if not self.w.mediaPlayer.isAvailable():
            QMessageBox.warning(self.w, tr("No multimedia backend"),
                tr("Qt could not load a media backend, so no video can play.\n"
                   "In a packaged build this usually means the Qt 'mediaservice' plugins "
                   "were not included (Windows) or GStreamer is missing (Linux)."))
       def apply_shortcuts(self):
           sc = S.get_shortcuts()
            w = self.w
            w.shortcuts = sc
        # تحديث اختصارات القوائم إن وُجدت
           if hasattr(self, "menu_actions"):
               mapping = {
                "speed_up": "speed_up",
                "speed_down": "speed_down",
                "speed_reset": "speed_reset",
                "screenshot": "screenshot",
                "split": "split",
                "gif": "gif",
                "load_subs": "load_subs",
                "sub_later": "sub_later",
                "sub_earlier": "sub_earlier",
                "settings": "settings",
            }
            for action_key, act in self.menu_actions.items():
                if action_key in mapping:
                    act.setShortcut(QKeySequence(sc.get(action_key, "")))
    # ---- helpers ----
    def T(self, setter, text):
        setter(tr(text))
        self._tr.append((setter, text))

    def eventFilter(self, obj, ev):
        if obj is self.w:
            t = ev.type()
            if t == QEvent.Resize:
                QTimer.singleShot(0, self.refresh)
            elif t in (QEvent.DragEnter, QEvent.DragMove) and ev.mimeData().hasUrls():
                ev.acceptProposedAction()
                return True
            elif t == QEvent.Drop and ev.mimeData().hasUrls():
                paths = [u.toLocalFile() for u in ev.mimeData().urls() if u.isLocalFile()]
                ev.acceptProposedAction()
                QTimer.singleShot(0, lambda: self.open_dropped(paths))  # let the file manager finish its drop first
                return True
        return False

    def say(self, msg):
        self.toast.setText(msg)
        self.toast.adjustSize()
        self.toast.move((self.w.width() - self.toast.width()) // 2, 40)
        self.toast.show()
        self.toast.raise_()
        self.toast_timer.start()

    def media_path(self):
        return self.w.mediaPlayer.currentMedia().canonicalUrl().toLocalFile()

    def pos_s(self):
        return self.w.mediaPlayer.position() / 1000

    def dur_s(self):
        return self.w.mediaPlayer.duration() / 1000

    def current_video(self):
        src = self.media_path()
        if not src:
            QMessageBox.information(self.w, tr("No video"), tr("Open a local video file first."))
        return src

    def theme_names(self):
        return list(THEMES)

    def encodings(self):
        return ENCODINGS

    def run(self, cmds, ok_msg, progress=None):
        exe = find_ffmpeg()
        if not exe:
            return QMessageBox.warning(self.w, tr("ffmpeg not found"),
                tr("Screenshot (full size), Split and GIF need ffmpeg.\n\nInstall it "
                   "(Windows: winget install ffmpeg, Linux: sudo apt install ffmpeg) or run:\n"
                   "    pip install imageio-ffmpeg"))

        def done(ok, msg):
            if ok or msg == "Cancelled":
                self.say(ok_msg if ok else tr("Cancelled"))
            else:
                QMessageBox.warning(self.w, tr("ffmpeg error"), msg)
        self.job = FfmpegJob(exe, cmds, done, self.w, progress)

def time_row(self, value, timeline_slider=None):
        sp = QDoubleSpinBox()
        sp.setDecimals(1)
        max_s = self.dur_s() or 86400.0
        sp.setRange(0, max_s)
        sp.setSuffix(tr(" sec"))
        sp.setValue(min(max_s, max(0.0, float(value))))

        btn_pos = QPushButton(tr("Current position"))
        btn_pos.clicked.connect(lambda: sp.setValue(self.pos_s()))

        row = QHBoxLayout()
        row.addWidget(sp)
        row.addWidget(btn_pos)

        if timeline_slider is not None:
            btn_tl = QPushButton(tr("Set from timeline"))
            btn_tl.clicked.connect(lambda: sp.setValue(timeline_slider.value() / 1000.0))
            row.addWidget(btn_tl)

        return sp, row

    def dialog(self, title, layout):
        d = QDialog(self.w)
        d.setWindowTitle(title)
        d.setLayout(layout)
        bb = QDialogButtonBox(QDialogButtonBox.Ok | QDialogButtonBox.Cancel)
        bb.button(QDialogButtonBox.Ok).setText(tr("OK"))
        bb.button(QDialogButtonBox.Cancel).setText(tr("Cancel"))
        bb.accepted.connect(d.accept)
        bb.rejected.connect(d.reject)
        layout.addWidget(bb)
        return d

    # ---- menus ----
    def build_menus(self):
        mb = self.w.menuBar()  # not the File menu: the host connects every File action to open_file

        def add(menu, text, fn, key=None):
            a = menu.addAction("")
            self.T(a.setText, text)
            if key:
                a.setShortcut(key)
            a.triggered.connect(lambda _=False: fn())
            return a

        def menu_(text, parent=None):
            m = (parent or mb).addMenu("")
            self.T(m.setTitle, text)
            return m

        play = menu_("Playback")
        add(play, "Faster", lambda: self.speed_by(S.get("speed_step")), "]")
        add(play, "Slower", lambda: self.speed_by(-S.get("speed_step")), "[")
        add(play, "Normal speed", lambda: self.w.set_speed(1.0), "Backspace")

        theme_menu = menu_("Theme", menu_("View"))
        group = QActionGroup(self)
        for name in THEMES:
            a = theme_menu.addAction("")
            self.T(a.setText, name)
            a.setCheckable(True)
            a.setActionGroup(group)
            a.triggered.connect(lambda _=False, n=name: self.pick_theme(n))
        self.theme_actions = {n: a for n, a in zip(THEMES, group.actions())}

        tools = menu_("Tools")
        add(tools, "Screenshot...", self.screenshot, "Ctrl+S")
        add(tools, "Split Video...", self.split, "Ctrl+Shift+S")
        add(tools, "Create GIF...", self.gif, "Ctrl+G")

        subs = menu_("Subtitles")
        add(subs, "Load Subtitle File...", self.load_dialog, "Ctrl+T")
        add(subs, "Remove Subtitles", self.clear_subs)
        subs.addSeparator()
        add(subs, "Show Later (+0.5 s)", lambda: self.shift_by(500), "H")
        add(subs, "Show Earlier (-0.5 s)", lambda: self.shift_by(-500), "G")
        add(subs, "Reset Timing", lambda: self.shift_by(None))
        subs.addSeparator()
        add(subs, "Larger Text", lambda: self.resize_text(1.1))
        add(subs, "Smaller Text", lambda: self.resize_text(1 / 1.1))
        enc_menu = menu_("Encoding", subs)
        egroup = QActionGroup(self)
        self.enc_actions = {}
        for label, enc in ENCODINGS:
            a = enc_menu.addAction("")
            self.T(a.setText, label)
            a.setCheckable(True)
            a.setActionGroup(egroup)
            a.triggered.connect(lambda _=False, e=enc: self.set_encoding(e))
            self.enc_actions[enc] = a

        sett = menu_("Settings")
        add(sett, "Preferences...", self.open_settings, "Ctrl+,")
        add(sett, "About vfv", self.about)

    # ---- settings ----
    def open_settings(self):
        page = 0
        while True:
            d = S.SettingsDialog(self, page)
            d.exec_()
            if not d.reopen:
                break
            page = d.page_index   # language changed: rebuild the dialog in the new language

    def about(self):
        box = QMessageBox(self.w)
        box.setWindowTitle(tr("About vfv"))
        box.setIconPixmap(QPixmap.fromImage(draw_icon(96)))
        box.setTextFormat(Qt.RichText)
        box.setText("<h2>vfv</h2>" + tr("Video and audio player") + "<br>" + tr("Version") + f" {S.VERSION}"
                    + "<br><br><b>" + tr("Developer") + ": ice7mer</b>")
        box.exec_()

    def apply_settings(self, changed=None):
        """changed=None applies everything (startup); otherwise only what the dialog changed."""
        w = self.w

        def has(*keys):
            return changed is None or any(k in changed for k in keys)

        if has("language"):
            self.apply_language()
        if has("theme", "accent"):
            self.apply_theme()
        if has("skip_seconds", "volume_step"):
            w.skip_ms = S.get("skip_seconds") * 1000
            w.volume_step = S.get("volume_step")
            w.retranslate_ui()
        if has("volume"):
            w.volume_slider.setValue(S.get("volume"))
        if changed is None and S.get("start_muted") and not w.mediaPlayer.isMuted():
            w.mute_fn()
        if has("aspect_keep"):
            w.aspr.setChecked(S.get("aspect_keep"))
        if has("speed_default"):
            w.set_speed(S.get("speed_default"))
        if has("audio_player"):
            self.pick_mode(self.media_path())
        if has("cassette_spin"):
            self.cassette.set_spin_enabled(S.get("cassette_spin"))
            self.cassette.set_playing(w.mediaPlayer.state() == QMediaPlayer.PlayingState)
        if has("sub_scale", "sub_color", "sub_bold", "sub_bg_opacity", "sub_margin"):
            self.apply_subtitle_style()
        if has("sub_encoding"):
            self.enc_actions.get(S.get("sub_encoding"), self.enc_actions["auto"]).setChecked(True)
            if changed is not None:
                self.set_encoding(S.get("sub_encoding"))
        if has("render_fast", "render_opengl", "notify_ms"):
            self.apply_render()

    def apply_language(self):
        app = QApplication.instance()
        set_language(S.get("language"))
        if self.qt_tr:
            app.removeTranslator(self.qt_tr)
            self.qt_tr = None
        if is_rtl():  # Qt's own dialog texts (colour picker, file dialog buttons)
            t = QTranslator()
            if t.load("qtbase_ar", QLibraryInfo.location(QLibraryInfo.TranslationsPath)):
                app.installTranslator(t)
                self.qt_tr = t
        app.setLayoutDirection(Qt.RightToLeft if is_rtl() else Qt.LeftToRight)
        self.w.centralWidget().setLayoutDirection(Qt.LeftToRight)  # transport controls keep their usual order
        self.w.retranslate_ui()
        for setter, text in self._tr:
            setter(tr(text))

def apply_render(self):
        w, v = self.w, self.w.graphicsView
        want_gl = S.get("render_opengl")
        if want_gl != self.gl_on:
            if want_gl and not gl_available():
                S.put("render_opengl", False)
                self.say(tr("OpenGL is not available on this computer"))
            else:
                if want_gl and not isinstance(v.viewport(), QOpenGLWidget):
                    gl_vp = QOpenGLWidget()
                    fmt = QSurfaceFormat()
                    fmt.setSwapBehavior(QSurfaceFormat.DoubleBuffer)
                    gl_vp.setFormat(fmt)
                    v.setViewport(gl_vp)
                elif not want_gl and isinstance(v.viewport(), QOpenGLWidget):
                    v.setViewport(QWidget())
                v.viewport().setAcceptDrops(False)
                self.gl_on = want_gl
        fast = S.get("render_fast")
        v.setViewportUpdateMode(QGraphicsView.FullViewportUpdate if fast else QGraphicsView.MinimalViewportUpdate)
        flags = QGraphicsView.DontSavePainterState
        v.setOptimizationFlags(flags if fast else QGraphicsView.OptimizationFlags())
        v.setCacheMode(QGraphicsView.CacheNone)
        v.viewport().setAttribute(Qt.WA_OpaquePaintEvent, fast)
        v.scene().setItemIndexMethod(QGraphicsScene.NoIndex if fast else QGraphicsScene.BspTreeIndex)
        w.mediaPlayer.setNotifyInterval(S.get("notify_ms"))

    # ---- themes ----
    def pick_theme(self, name):
        S.put("theme", name)
        self.apply_theme()

    def apply_theme(self):
        name = S.get("theme")
        if name not in THEMES:
            name = "Dark"
        t = dict(THEMES[name])
        t["acc"] = S.get("accent") or t["acc"]
        c = {k: QColor(v) for k, v in t.items()}
        p = QPalette()
        for role, col in ((QPalette.Window, "win"), (QPalette.WindowText, "text"), (QPalette.Base, "base"),
                          (QPalette.AlternateBase, "alt"), (QPalette.Text, "text"), (QPalette.Button, "btn"),
                          (QPalette.ButtonText, "text"), (QPalette.Link, "acc"), (QPalette.Highlight, "acc"),
                          (QPalette.ToolTipBase, "acc")):
            p.setColor(role, c[col])
        p.setColor(QPalette.HighlightedText, QColor(_on(t["acc"])))
        p.setColor(QPalette.ToolTipText, QColor(_on(t["acc"])))
        p.setColor(QPalette.BrightText, Qt.red)
        for role in (QPalette.WindowText, QPalette.Text, QPalette.ButtonText):
            p.setColor(QPalette.Disabled, role, QColor(128, 128, 128))
        app = QApplication.instance()
        app.setPalette(p)
        app.setStyleSheet(
            f"QToolTip {{ color: {_on(t['acc'])}; background-color: {t['acc']}; border: 1px solid silver; }}"
            f"QSlider::groove:horizontal {{ height: 4px; background: {t['alt']}; border-radius: 2px; }}"
            f"QSlider::sub-page:horizontal {{ background: {t['acc']}; border-radius: 2px; }}"
            f"QSlider::handle:horizontal {{ background: {t['acc']}; width: 12px; margin: -5px 0; border-radius: 6px; }}")
        # the host sets inline styles on these widgets, which would override the theme
        w = self.w
        w.gb.setStyleSheet(f"border-radius: 10px; background-color: {_rgba(t['alt'], 90)}")
        w.p_play.setStyleSheet(f"background-color: {t['btn']}")
        w.rm.setStyleSheet(f"background-color: {t['btn']}")
        w.aspr.setStyleSheet(f"border-radius: 5px; background-color: {c['btn'].lighter(130).name()}")
        w.playback_Label.setStyleSheet(
            f"color: {t['text']}; border-style: solid; border-width: 1px; "
            f"border-color: {_rgba(t['acc'], 140)}; border-radius: 10px")
        self.cassette.set_colors(t["acc"], t["text"])
        self.theme_actions[name].setChecked(True)

    # ---- drag and drop ----
    def open_dropped(self, paths):
        media, subs = [], []
        for p in paths:
            ext = os.path.splitext(p)[1].lower()
            if os.path.isdir(p):                      # a dropped folder adds every media file in it
                for root, dirs, files in os.walk(p):
                    dirs.sort()
                    media += [os.path.join(root, f) for f in sorted(files, key=str.lower)
                              if os.path.splitext(f)[1].lower() in MEDIA_EXTS]
            elif ext in MEDIA_EXTS:
                media.append(p)
            elif ext in SUB_EXTS:
                subs.append(p)
        media = media[:500]
        if media:
            self.w.add_files(media, play_new=True)    # the first dropped file starts playing
            self.say(tr("Added {n} file(s)", n=len(media)))
        if subs:
            if self.media_path():
                self.load_subs(subs[0])
            else:
                self.say(tr("Open a video first"))
        if not media and not subs:
            self.say(tr("Unsupported file"))

    # ---- speed ----
    def speed_by(self, delta):
        self.w.set_speed(round((self.w.speed + delta) / 0.05) * 0.05)
        self.say(tr("Speed") + " %gx" % self.w.speed)

    # ---- audio player (round cassette) ----
    def on_media(self, media):
        self.clear_subs()
        path = media.canonicalUrl().toLocalFile()
        if not path:
            return
        if S.get("sub_autoload"):
            base = os.path.splitext(path)[0]
            for ext in (".srt", ".vtt"):              # same name next to the video loads by itself
                if os.path.isfile(base + ext):
                    self.load_subs(base + ext, quiet=True)
                    break
        if not S.get("speed_remember"):
            self.w.set_speed(S.get("speed_default"))
        self.cassette.set_track(stem(path), "", folder_cover(path) if self.is_audio(path) else None)
        self.pick_mode(path)

    @staticmethod
    def is_audio(path):
        return os.path.splitext(path)[1].lower() in AUDIO_EXTS

    def pick_mode(self, path):
        self.set_audio_mode(bool(path) and self.is_audio(path))

    def on_status(self, status):
        if status in (QMediaPlayer.LoadedMedia, QMediaPlayer.BufferedMedia):
            self.w.mediaPlayer.setPlaybackRate(self.w.speed)  # the chosen speed survives track changes
            self.refresh_meta()
            if not self.audio_mode:
                QTimer.singleShot(700, self.check_audio_only)

    def on_video_available(self, ok):
        # a late "video available" from the previous file must not switch an audio file to the video page
        if ok and not self.is_audio(self.media_path()):
            self.set_audio_mode(False)

    def check_audio_only(self):
        # an .mp4/.mkv/... that turns out to have no picture is shown as audio too
        if self.media_path() and not self.w.mediaPlayer.isVideoAvailable():
            self.set_audio_mode(True)

    def refresh_meta(self, *_):
        path = self.media_path()
        if not path or not self.audio_mode and not self.is_audio(path):
            return
        mp = self.w.mediaPlayer

        def meta(key):
            try:
                return mp.metaData(key)
            except Exception:
                return None
        title = meta(QMediaMetaData.Title) or stem(path)
        artist = meta(QMediaMetaData.ContributingArtist) or meta(QMediaMetaData.AlbumArtist) \
            or meta(QMediaMetaData.Author) or ""
        if isinstance(artist, (list, tuple)):
            artist = ", ".join(map(str, artist))
        cover = meta(QMediaMetaData.CoverArtImage)
        if not isinstance(cover, QImage):
            cover = meta(QMediaMetaData.ThumbnailImage)
        if not isinstance(cover, QImage):
            if self.cover_cache[0] != path:
                self.cover_cache = (path, folder_cover(path))
            cover = self.cover_cache[1]
        self.cassette.set_track(str(title), str(artist), cover)

    def set_audio_mode(self, on):
        on = bool(on) and S.get("audio_player")
        if on == self.audio_mode:
            return
        w = self.w
        self.audio_mode = on
        w.home_index = 2 if on else 0
        if w.stack.currentIndex() != 1:               # stay on the playlist if the user is looking at it
            w.stack.setCurrentIndex(w.home_index)
        w.set_compact(on)
        if on:
            self.refresh_meta()
        if w.isMaximized() or w.isFullScreen():
            return
        if on:
            self.full_size = w.size()
            QTimer.singleShot(60, self.shrink)
        elif self.full_size:
            w.resize(self.full_size)
            self.full_size = None

    def shrink(self, tries=6):
        # Qt only updates the window's minimum size a moment after the layout changes, so retry briefly
        w = self.w
        if not self.audio_mode or w.isMaximized() or w.isFullScreen():
            return
        goal = max(COMPACT.width(), w.minimumSizeHint().width())
        w.resize(goal, COMPACT.height())
        if w.width() > goal and tries:
            QTimer.singleShot(60, lambda: self.shrink(tries - 1))

    # ---- screenshot ----
    def screenshot(self):
        src = self.current_video()
        if not src:
            return
        if not self.w.mediaPlayer.isVideoAvailable():
            return QMessageBox.information(self.w, tr("No picture"), tr("The current file has no video."))
        pos, fmt = self.pos_s(), S.get("shot_format")
        pictures = QStandardPaths.writableLocation(QStandardPaths.PicturesLocation)
        name = f"{stem(src)}_{stamp(pos)}.{fmt}"
        mode = S.get("shot_folder_mode")
        folder = {"pictures": pictures, "same": os.path.dirname(src), "custom": S.get("shot_folder")}.get(mode, "")
        if mode == "ask" or not os.path.isdir(folder):
            path, _ = QFileDialog.getSaveFileName(self.w, tr("Save screenshot"), os.path.join(pictures, name),
                                                  "PNG (*.png);;JPEG (*.jpg)")
            if not path:
                return
        else:
            path = os.path.join(folder, name)
        quality = S.get("shot_quality")
        jpeg = path.lower().endswith((".jpg", ".jpeg"))
        saved = tr("Saved: {name}", name=os.path.basename(path))
        if find_ffmpeg():  # original resolution, exact frame
            args = ["-ss", f"{pos:.3f}", "-i", src, "-frames:v", "1"]
            if jpeg:
                args += ["-q:v", str(round(31 - quality * 0.29))]
            return self.run([args + [path]], saved)
        # shortcut: without ffmpeg this is the on-screen size, not the video's own size
        vi = self.w.videoItem
        rect = vi.sceneBoundingRect()
        img = QImage(rect.size().toSize(), QImage.Format_RGB32)
        painter = QPainter(img)
        was = self.item.isVisible()
        self.item.hide()
        vi.scene().render(painter, QRectF(img.rect()), rect)
        painter.end()
        self.item.setVisible(was)
        self.say(saved if img.save(path, None, quality if jpeg else -1) else tr("Could not save the screenshot"))

    # ---- GIF ----
    def gif(self):
        src = self.current_video()
        if not src:
            return
        pos, dur = self.pos_s(), self.dur_s()
        max_s = dur if dur > 0 else max(pos + 60.0, 60.0)
        end_default = min(pos + S.get("gif_length"), max_s)

        tl = QSlider(Qt.Horizontal)
        tl.setRange(0, int(max_s * 1000))
        tl.setValue(int(pos * 1000))
        tl_lbl = QLabel(f"{tr('Timeline position')}: {pos:.1f} {tr(' sec').strip()}")
        tl.valueChanged.connect(lambda v: tl_lbl.setText(f"{tr('Timeline position')}: {v / 1000.0:.1f} {tr(' sec').strip()}"))

        start, row1 = self.time_row(pos, tl)
        end, row2 = self.time_row(end_default, tl)
        fps, width = QSpinBox(), QSpinBox()
        fps.setRange(1, 30)
        fps.setValue(S.get("gif_fps"))
        width.setRange(64, 1920)
        width.setValue(S.get("gif_width"))
        width.setSuffix(" px")
        form = QFormLayout()
        form.addRow(tl_lbl, tl)
        form.addRow(tr("Start"), row1)
        form.addRow(tr("End"), row2)
        form.addRow(tr("Frames per second"), fps)
        form.addRow(tr("Width"), width)
        if self.dialog(tr("Create GIF"), form).exec_() != QDialog.Accepted:
            return
        length = end.value() - start.value()
        if length <= 0:
            return QMessageBox.warning(self.w, tr("Create GIF"), tr("End must be after Start."))
        limit = S.get("gif_warn_over")
        if length > limit and QMessageBox.question(
                self.w, tr("Create GIF"), tr("GIFs longer than {n} s get very large. Continue?", n=limit)) != QMessageBox.Yes:
            return
        path, _ = QFileDialog.getSaveFileName(self.w, tr("Save GIF"), os.path.splitext(src)[0] + ".gif", "GIF (*.gif)")
        if not path:
            return
        if not path.lower().endswith(".gif"):
            path += ".gif"
        vf = (f"fps={fps.value()},scale={width.value()}:-1:flags=lanczos,"
              "split[a][b];[a]palettegen[p];[b][p]paletteuse")
        loop = "0" if S.get("gif_loop") else "-1"
        full_out = os.path.abspath(path)
        self.run(
            [["-ss", f"{start.value():.3f}", "-t", f"{length:.3f}", "-i", src, "-vf", vf, "-loop", loop, full_out]],
            tr("Saved to: {path}", path=full_out),
            tr("Creating GIF..."),
        )
    # ---- split ----
   def split(self):
        src = self.current_video()
        if not src:
            return
        pos, dur = self.pos_s(), self.dur_s()
        max_s = dur if dur > 0 else max(pos + 60.0, 60.0)
        mode = S.get("split_mode")
        r_two = QRadioButton(tr("Two parts, cut at the current position ({t})", t=stamp(pos)))
        r_every = QRadioButton(tr("Equal parts of"))
        r_clip = QRadioButton(tr("Extract one segment"))
        {"two": r_two, "every": r_every, "clip": r_clip}.get(mode, r_two).setChecked(True)
        every = QSpinBox()
        every.setRange(1, 100000)
        every.setValue(S.get("split_every"))
        unit = QComboBox()
        unit.addItems([tr("seconds"), tr("minutes")])
        unit.setCurrentIndex(1 if S.get("split_unit") == "minutes" else 0)

        tl = QSlider(Qt.Horizontal)
        tl.setRange(0, int(max_s * 1000))
        tl.setValue(int(pos * 1000))
        tl_lbl = QLabel(f"{tr('Timeline position')}: {pos:.1f} {tr(' sec').strip()}")
        tl.valueChanged.connect(lambda v: tl_lbl.setText(f"{tr('Timeline position')}: {v / 1000.0:.1f} {tr(' sec').strip()}"))

        start, row1 = self.time_row(pos, tl)
        end, row2 = self.time_row(min(pos + 30, max_s), tl)
        exact = QCheckBox(tr("Accurate cuts (re-encodes to MP4, slower)") + "\n"
                          + tr("Off = fast copy, cuts snap to the nearest keyframe"))
        exact.setChecked(S.get("split_exact"))

        lay = QVBoxLayout()
        lay.addWidget(r_two)
        h = QHBoxLayout()
        for x in (r_every, every, unit):
            h.addWidget(x)
        h.addStretch()
        lay.addLayout(h)
        lay.addWidget(r_clip)
        form = QFormLayout()
        form.addRow(tl_lbl, tl)
        form.addRow(tr("Start"), row1)
        form.addRow(tr("End"), row2)
        lay.addLayout(form)
        lay.addWidget(exact)
        if self.dialog(tr("Split Video"), lay).exec_() != QDialog.Accepted:
            return

        seg = every.value() * (60 if unit.currentIndex() else 1)
        if r_two.isChecked() and not 0 < pos < (dur or pos + 1):
            return QMessageBox.warning(self.w, tr("Split Video"), tr("Move the video to the point where you want to cut."))
        if r_clip.isChecked() and end.value() <= start.value():
            return QMessageBox.warning(self.w, tr("Split Video"), tr("End must be after Start."))
        fmode, fixed = S.get("split_folder_mode"), S.get("split_folder")
        if fmode == "same":
            folder = os.path.dirname(src)
        elif fmode == "custom" and os.path.isdir(fixed):
            folder = fixed
        else:
            folder = QFileDialog.getExistingDirectory(self.w, tr("Save the parts in"), os.path.dirname(src))
        if not folder:
            return
        folder = os.path.abspath(folder)
        name, ext = stem(src), os.path.splitext(src)[1]
        if exact.isChecked():
            ext = ".mp4"
            enc = ["-c:v", "libx264", "-preset", "veryfast", "-crf", "20", "-c:a", "aac"]
        else:
            enc = ["-c", "copy", "-avoid_negative_ts", "make_zero"]
        maps = ["-map", "0:v?", "-map", "0:a?"]
        out = lambda tag: os.path.join(folder, f"{name}_{tag}{ext}")
        if (glob.glob(os.path.join(glob.escape(folder), glob.escape(name) + "_part*"))
                or os.path.exists(out("clip"))) and QMessageBox.question(
                self.w, tr("Split Video"), tr("Files from an earlier split exist in that folder. Overwrite them?")
        ) != QMessageBox.Yes:
            return

        if r_two.isChecked():
            cmds = [["-i", src, "-t", f"{pos:.3f}", *maps, *enc, out("part1")],
                    ["-ss", f"{pos:.3f}", "-i", src, *maps, *enc, out("part2")]]
        elif r_every.isChecked():
            keys = ["-force_key_frames", f"expr:gte(t,n_forced*{seg})"] if exact.isChecked() else []
            cmds = [["-i", src, *maps, *keys, *enc, "-f", "segment", "-segment_time", str(seg),
                     "-reset_timestamps", "1", os.path.join(folder, f"{name}_part%03d{ext}")]]
        else:
            cmds = [["-ss", f"{start.value():.3f}", "-i", src, "-t", f"{end.value() - start.value():.3f}",
                     *maps, *enc, out("clip")]]
        self.run(cmds, tr("Done. Saved in {folder}", folder=folder), tr("Splitting video..."))
    # ---- subtitles ----
    def load_dialog(self):
        path, _ = QFileDialog.getOpenFileName(self.w, tr("Open Subtitle"), os.path.dirname(self.media_path()),
                                              tr("Subtitles") + " (*.srt *.vtt);;" + tr("All files") + " (*)")
        if path:
            self.load_subs(path)

    def load_subs(self, path, quiet=False):
        try:
            cues = parse_subs(read_text(path, self.enc))
        except OSError as e:
            return None if quiet else QMessageBox.warning(self.w, tr("Subtitles"), str(e))
        if not cues:
            return None if quiet else QMessageBox.warning(self.w, tr("Subtitles"), tr("No subtitles found in that file."))
        self.cues, self.starts, self.sub_path, self.key = cues, [c[0] for c in cues], path, None
        self.say(tr("Subtitles") + f": {os.path.basename(path)}")

    def clear_subs(self):
        self.cues, self.starts, self.sub_path, self.key = [], [], None, None
        self.shift = 0
        self.item.hide()

    def set_encoding(self, enc):
        self.enc = enc
        S.put("sub_encoding", enc)
        self.enc_actions[enc].setChecked(True)
        if self.sub_path:
            self.load_subs(self.sub_path)

    def shift_by(self, ms):
        self.shift = 0 if ms is None else self.shift + ms
        self.key = None
        self.say(tr("Subtitle timing") + ": %+.1f s" % (self.shift / 1000))

    def resize_text(self, factor):
        self.scale = min(3.0, max(0.4, self.scale * factor))
        S.put("sub_scale", int(round(self.scale * 100)))
        self.key = None

    def apply_subtitle_style(self):
        self.scale = S.get("sub_scale") / 100
        self.margin = S.get("sub_margin") / 100
        self.item.setDefaultTextColor(QColor(S.get("sub_color")))
        self.item.bold = S.get("sub_bold")
        self.item.bg_alpha = int(255 * S.get("sub_bg_opacity") / 100)
        self.key = None

    def refresh(self):
        if not self.cues:
            return
        text = text_at(self.cues, self.starts, self.w.mediaPlayer.position() - self.shift)
        r = self.w.videoItem.sceneBoundingRect()
        key = (text, r.getRect(), self.scale, self.margin)
        if key == self.key:
            return
        self.key = key
        if not text:
            return self.item.hide()
        font = self.item.font()
        font.setBold(self.item.bold)
        font.setPixelSize(max(12, int(r.height() / 20 * self.scale)))
        self.item.setFont(font)
        self.item.setHtml(f'<div align="center">{text}</div>')
        self.item.setTextWidth(r.width() * 0.9)
        self.item.setPos(r.center().x() - self.item.textWidth() / 2,
                         r.bottom() - self.item.boundingRect().height() - r.height() * self.margin)
        self.item.show()


def install_extras(window):
    window._extras = Extras(window)  # keep a Python reference
    return window._extras


# ------------------------------------------------------------ self-check ---
def _selftest():
    srt = "1\r\n00:00:01,000 --> 00:00:03,500\r\n<i>مرحبا</i> & hi\r\nline2\r\n\r\n2\r\n00:01:02,5 --> 00:01:04,000\r\n{\\an8}Second\r\n"
    vtt = "WEBVTT\n\nNOTE x\n\n00:05.000 --> 00:06.000 align:start\n<c.red>Hello</c>\n"
    cues = parse_subs(srt)
    starts = [c[0] for c in cues]
    assert [c[:2] for c in cues] == [(1000, 3500), (62500, 64000)], cues
    assert text_at(cues, starts, 999) == "" and text_at(cues, starts, 3500) == ""
    assert text_at(cues, starts, 2000) == "<i>مرحبا</i> &amp; hi<br>line2"
    assert text_at(cues, starts, 63000) == "Second"
    assert parse_subs(vtt) == [(5000, 6000, "Hello")], parse_subs(vtt)
    assert parse_subs("") == []
    arabic = "1\n00:00:01,000 --> 00:00:02,000\nمرحبا\n".encode("cp1256")
    import tempfile
    with tempfile.NamedTemporaryFile(delete=False) as f:
        f.write(arabic)
    assert "مرحبا" in read_text(f.name)  # not valid UTF-8 -> falls back to cp1256
    os.unlink(f.name)
    print("self-check OK")


if __name__ == "__main__":
    _selftest()
