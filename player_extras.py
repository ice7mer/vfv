"""Extras for MediaPlayer.py: themes, screenshot, split video, GIF export, subtitles.

Hook it up in MediaPlayer.py with two lines (see main()):
    from player_extras import install_extras
    ...
    mp = Window()
    install_extras(mp)

Screenshot (full size), Split and GIF need ffmpeg: on PATH, next to this file,
or `pip install imageio-ffmpeg`. Run `python player_extras.py` for a self-check.
"""
import bisect
import glob
import os
import re
import shutil
import sys

from PyQt5.QtCore import *
from PyQt5.QtGui import *
from PyQt5.QtWidgets import *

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
        self.setZValue(10)
        self.setDefaultTextColor(QColor("white"))
        self.setAcceptedMouseButtons(Qt.NoButton)
        opt = self.document().defaultTextOption()
        opt.setAlignment(Qt.AlignCenter)
        opt.setTextDirection(Qt.LayoutDirectionAuto)  # Arabic lines render right-to-left
        self.document().setDefaultTextOption(opt)

    def paint(self, painter, option, widget=None):
        painter.setPen(Qt.NoPen)
        painter.setBrush(QColor(0, 0, 0, 150))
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
            self.dlg = QProgressDialog(progress_text, "Cancel", 0, 0, parent)  # busy indicator
            self.dlg.setWindowModality(Qt.WindowModal)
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


# ---------------------------------------------------------------- extras ---
class Extras(QObject):
    def __init__(self, w):
        super().__init__(w)
        self.w = w
        self.settings = QSettings("MediaPlayerExtras", "MediaPlayer")
        self.job = None
        self.cues, self.starts, self.sub_path = [], [], None
        self.shift, self.scale, self.enc, self.key = 0, 1.0, "auto", None

        scene = w.videoItem.scene()
        scene.setBackgroundBrush(Qt.black)  # letterbox bars stay black in light themes
        self.item = SubtitleItem()
        scene.addItem(self.item)
        self.item.hide()

        self.toast = QLabel(w)
        self.toast.setStyleSheet("background: rgba(0,0,0,190); color: white; padding: 8px 14px; border-radius: 8px;")
        self.toast.hide()
        self.toast_timer = QTimer(self, singleShot=True, interval=3000)
        self.toast_timer.timeout.connect(self.toast.hide)

        self.build_menus()
        w.playlist.currentMediaChanged.connect(self.on_media)
        w.installEventFilter(self)  # re-place subtitles after the window is resized
        self.timer = QTimer(self, interval=100)
        self.timer.timeout.connect(self.refresh)
        self.timer.start()
        self.apply_theme(self.settings.value("theme", "Dark"))
        w.mediaPlayer.error.connect(lambda *_: QMessageBox.warning(w, "Playback error", w.mediaPlayer.errorString()))
        QTimer.singleShot(500, self.check_backend)

    def check_backend(self):
        if not self.w.mediaPlayer.isAvailable():
            QMessageBox.warning(self.w, "No multimedia backend",
                "Qt could not load a media backend, so no video can play.\n"
                "In a packaged build this usually means the Qt 'mediaservice' plugins "
                "were not included (Windows) or GStreamer is missing (Linux).")

    # ---- helpers ----
    def eventFilter(self, obj, ev):
        if ev.type() == QEvent.Resize:
            QTimer.singleShot(0, self.refresh)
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
            QMessageBox.information(self.w, "No video", "Open a local video file first.")
        return src

    def run(self, cmds, ok_msg, progress=None):
        exe = find_ffmpeg()
        if not exe:
            return QMessageBox.warning(self.w, "ffmpeg not found",
                "Screenshot (full size), Split and GIF need ffmpeg.\n\nInstall it "
                "(Windows: winget install ffmpeg, Linux: sudo apt install ffmpeg) or run:\n    pip install imageio-ffmpeg")

        def done(ok, msg):
            if ok or msg == "Cancelled":
                self.say(ok_msg if ok else msg)
            else:
                QMessageBox.warning(self.w, "ffmpeg error", msg)
        self.job = FfmpegJob(exe, cmds, done, self.w, progress)

    def time_row(self, value):
        sp = QDoubleSpinBox()
        sp.setDecimals(1)
        sp.setRange(0, self.dur_s() or 86400)
        sp.setSuffix(" s")
        sp.setValue(value)
        btn = QPushButton("Current position")
        btn.clicked.connect(lambda: sp.setValue(self.pos_s()))
        row = QHBoxLayout()
        row.addWidget(sp)
        row.addWidget(btn)
        return sp, row

    def dialog(self, title, layout):
        d = QDialog(self.w)
        d.setWindowTitle(title)
        d.setLayout(layout)
        bb = QDialogButtonBox(QDialogButtonBox.Ok | QDialogButtonBox.Cancel)
        bb.accepted.connect(d.accept)
        bb.rejected.connect(d.reject)
        layout.addWidget(bb)
        return d

    # ---- menus ----
    def build_menus(self):
        mb = self.w.menuBar()  # not the File menu: the host connects every File action to open_file

        def add(menu, text, fn, key=None):
            a = menu.addAction(text)
            if key:
                a.setShortcut(key)
            a.triggered.connect(lambda _=False: fn())
            return a

        theme_menu = mb.addMenu("View").addMenu("Theme")
        group = QActionGroup(self)
        for name in THEMES:
            a = theme_menu.addAction(name)
            a.setCheckable(True)
            a.setActionGroup(group)
            a.triggered.connect(lambda _=False, n=name: self.apply_theme(n))
        self.theme_actions = {a.text(): a for a in group.actions()}

        tools = mb.addMenu("Tools")
        add(tools, "Screenshot...", self.screenshot, "Ctrl+S")
        add(tools, "Split Video...", self.split, "Ctrl+Shift+S")
        add(tools, "Create GIF...", self.gif, "Ctrl+G")

        subs = mb.addMenu("Subtitles")
        add(subs, "Load Subtitle File...", self.load_dialog, "Ctrl+T")
        add(subs, "Remove Subtitles", self.clear_subs)
        subs.addSeparator()
        add(subs, "Show Later (+0.5 s)", lambda: self.shift_by(500), "H")
        add(subs, "Show Earlier (-0.5 s)", lambda: self.shift_by(-500), "G")
        add(subs, "Reset Timing", lambda: self.shift_by(None))
        subs.addSeparator()
        add(subs, "Larger Text", lambda: self.resize_text(1.1))
        add(subs, "Smaller Text", lambda: self.resize_text(1 / 1.1))
        enc_menu = subs.addMenu("Encoding")
        egroup = QActionGroup(self)
        for label, enc in ENCODINGS:
            a = enc_menu.addAction(label)
            a.setCheckable(True)
            a.setChecked(enc == "auto")
            a.setActionGroup(egroup)
            a.triggered.connect(lambda _=False, e=enc: self.set_encoding(e))

    # ---- themes ----
    def apply_theme(self, name):
        if name not in THEMES:
            name = "Dark"
        c = {k: QColor(v) for k, v in THEMES[name].items()}
        t = THEMES[name]
        p = QPalette()
        for role, col in ((QPalette.Window, "win"), (QPalette.WindowText, "text"), (QPalette.Base, "base"),
                          (QPalette.AlternateBase, "alt"), (QPalette.Text, "text"), (QPalette.Button, "btn"),
                          (QPalette.ButtonText, "text"), (QPalette.Link, "acc"), (QPalette.Highlight, "acc"),
                          (QPalette.ToolTipBase, "acc"), (QPalette.ToolTipText, "acc")):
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
        w.gb.setStyleSheet(f"border-radius: 10px; background-color: rgba({c['alt'].red()},{c['alt'].green()},{c['alt'].blue()},90)")
        w.p_play.setStyleSheet(f"background-color: {t['btn']}")
        w.rm.setStyleSheet(f"background-color: {t['btn']}")
        w.aspr.setStyleSheet(f"border-radius: 5px; background-color: {c['btn'].lighter(130).name()}")
        w.playback_Label.setStyleSheet(
            f"color: {t['text']}; border-style: solid; border-width: 1px; "
            f"border-color: rgba({c['acc'].red()},{c['acc'].green()},{c['acc'].blue()},140); border-radius: 10px")
        self.theme_actions[name].setChecked(True)
        self.settings.setValue("theme", name)

    # ---- screenshot ----
    def screenshot(self):
        src = self.current_video()
        if not src:
            return
        if not self.w.mediaPlayer.isVideoAvailable():
            return QMessageBox.information(self.w, "No picture", "The current file has no video.")
        pos = self.pos_s()
        start = os.path.join(QStandardPaths.writableLocation(QStandardPaths.PicturesLocation),
                             f"{os.path.splitext(os.path.basename(src))[0]}_{stamp(pos)}.png")
        path, _ = QFileDialog.getSaveFileName(self.w, "Save screenshot", start, "PNG (*.png);;JPEG (*.jpg)")
        if not path:
            return
        if find_ffmpeg():  # original resolution, exact frame
            return self.run([["-ss", f"{pos:.3f}", "-i", src, "-frames:v", "1", "-q:v", "2", path]],
                            f"Saved: {os.path.basename(path)}")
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
        self.say(f"Saved: {os.path.basename(path)}" if img.save(path) else "Could not save the screenshot")

    # ---- GIF ----
    def gif(self):
        src = self.current_video()
        if not src:
            return
        pos, dur = self.pos_s(), self.dur_s()
        start, row1 = self.time_row(pos)
        end, row2 = self.time_row(min(pos + 5, dur) if dur else pos + 5)
        fps, width = QSpinBox(), QSpinBox()
        fps.setRange(1, 30)
        fps.setValue(12)
        width.setRange(64, 1920)
        width.setValue(480)
        width.setSuffix(" px")
        form = QFormLayout()
        form.addRow("Start", row1)
        form.addRow("End", row2)
        form.addRow("Frames per second", fps)
        form.addRow("Width", width)
        if self.dialog("Create GIF", form).exec_() != QDialog.Accepted:
            return
        length = end.value() - start.value()
        if length <= 0:
            return QMessageBox.warning(self.w, "Create GIF", "End must be after Start.")
        if length > 30 and QMessageBox.question(self.w, "Create GIF",
                                                "GIFs longer than 30 s get very large. Continue?") != QMessageBox.Yes:
            return
        path, _ = QFileDialog.getSaveFileName(self.w, "Save GIF", os.path.splitext(src)[0] + ".gif", "GIF (*.gif)")
        if not path:
            return
        if not path.lower().endswith(".gif"):
            path += ".gif"
        vf = (f"fps={fps.value()},scale={width.value()}:-1:flags=lanczos,"
              "split[a][b];[a]palettegen[p];[b][p]paletteuse")
        self.run([["-ss", f"{start.value():.3f}", "-t", f"{length:.3f}", "-i", src, "-vf", vf, "-loop", "0", path]],
                 f"Saved: {os.path.basename(path)}", "Creating GIF...")

    # ---- split ----
    def split(self):
        src = self.current_video()
        if not src:
            return
        pos, dur = self.pos_s(), self.dur_s()
        r_two = QRadioButton(f"Two parts, cut at the current position ({stamp(pos)})")
        r_two.setChecked(True)
        r_every = QRadioButton("Equal parts of")
        every = QSpinBox()
        every.setRange(1, 100000)
        every.setValue(60)
        unit = QComboBox()
        unit.addItems(["seconds", "minutes"])
        r_clip = QRadioButton("Extract one segment")
        start, row1 = self.time_row(pos)
        end, row2 = self.time_row(min(pos + 30, dur) if dur else pos + 30)
        exact = QCheckBox("Accurate cuts (re-encodes to MP4, slower)\nOff = fast copy, cuts snap to the nearest keyframe")

        lay = QVBoxLayout()
        lay.addWidget(r_two)
        h = QHBoxLayout()
        for x in (r_every, every, unit):
            h.addWidget(x)
        h.addStretch()
        lay.addLayout(h)
        lay.addWidget(r_clip)
        form = QFormLayout()
        form.addRow("Start", row1)
        form.addRow("End", row2)
        lay.addLayout(form)
        lay.addWidget(exact)
        if self.dialog("Split Video", lay).exec_() != QDialog.Accepted:
            return

        seg = every.value() * (60 if unit.currentIndex() else 1)
        if r_two.isChecked() and not 0 < pos < (dur or pos + 1):
            return QMessageBox.warning(self.w, "Split Video", "Move the video to the point where you want to cut.")
        if r_clip.isChecked() and end.value() <= start.value():
            return QMessageBox.warning(self.w, "Split Video", "End must be after Start.")
        folder = QFileDialog.getExistingDirectory(self.w, "Save the parts in", os.path.dirname(src))
        if not folder:
            return
        stem, ext = os.path.splitext(os.path.basename(src))
        if exact.isChecked():
            ext = ".mp4"
            enc = ["-c:v", "libx264", "-preset", "veryfast", "-crf", "20", "-c:a", "aac"]
        else:
            enc = ["-c", "copy", "-avoid_negative_ts", "make_zero"]
        maps = ["-map", "0:v?", "-map", "0:a?"]
        out = lambda tag: os.path.join(folder, f"{stem}_{tag}{ext}")
        if (glob.glob(os.path.join(glob.escape(folder), glob.escape(stem) + "_part*"))
                or os.path.exists(out("clip"))) and QMessageBox.question(
                self.w, "Split Video", "Files from an earlier split exist in that folder. Overwrite them?") != QMessageBox.Yes:
            return

        if r_two.isChecked():
            cmds = [["-i", src, "-t", f"{pos:.3f}", *maps, *enc, out("part1")],
                    ["-ss", f"{pos:.3f}", "-i", src, *maps, *enc, out("part2")]]
        elif r_every.isChecked():
            keys = ["-force_key_frames", f"expr:gte(t,n_forced*{seg})"] if exact.isChecked() else []
            cmds = [["-i", src, *maps, *keys, *enc, "-f", "segment", "-segment_time", str(seg),
                     "-reset_timestamps", "1", os.path.join(folder, f"{stem}_part%03d{ext}")]]
        else:
            cmds = [["-ss", f"{start.value():.3f}", "-i", src, "-t", f"{end.value() - start.value():.3f}",
                     *maps, *enc, out("clip")]]
        self.run(cmds, f"Done. Saved in {folder}", "Splitting video...")

    # ---- subtitles ----
    def load_dialog(self):
        path, _ = QFileDialog.getOpenFileName(self.w, "Open Subtitle", os.path.dirname(self.media_path()),
                                              "Subtitles (*.srt *.vtt);;All Files (*)")
        if path:
            self.load_subs(path)

    def load_subs(self, path, quiet=False):
        try:
            cues = parse_subs(read_text(path, self.enc))
        except OSError as e:
            return None if quiet else QMessageBox.warning(self.w, "Subtitles", str(e))
        if not cues:
            return None if quiet else QMessageBox.warning(self.w, "Subtitles", "No subtitles found in that file.")
        self.cues, self.starts, self.sub_path, self.key = cues, [c[0] for c in cues], path, None
        self.say(f"Subtitles: {os.path.basename(path)}")

    def clear_subs(self):
        self.cues, self.starts, self.sub_path, self.key = [], [], None, None
        self.shift = 0
        self.item.hide()

    def on_media(self, media):
        self.clear_subs()
        base = os.path.splitext(media.canonicalUrl().toLocalFile())[0]
        for ext in (".srt", ".vtt"):  # same name next to the video loads by itself
            if base and os.path.isfile(base + ext):
                self.load_subs(base + ext, quiet=True)
                break

    def set_encoding(self, enc):
        self.enc = enc
        if self.sub_path:
            self.load_subs(self.sub_path)

    def shift_by(self, ms):
        self.shift = 0 if ms is None else self.shift + ms
        self.key = None
        self.say("Subtitle timing: %+.1f s" % (self.shift / 1000))

    def resize_text(self, factor):
        self.scale = min(3.0, max(0.4, self.scale * factor))
        self.key = None

    def refresh(self):
        if not self.cues:
            return
        text = text_at(self.cues, self.starts, self.w.mediaPlayer.position() - self.shift)
        r = self.w.videoItem.sceneBoundingRect()
        key = (text, r.getRect(), self.scale)
        if key == self.key:
            return
        self.key = key
        if not text:
            return self.item.hide()
        font = self.item.font()
        font.setBold(True)
        font.setPixelSize(max(12, int(r.height() / 20 * self.scale)))
        self.item.setFont(font)
        self.item.setHtml(f'<div align="center">{text}</div>')
        self.item.setTextWidth(r.width() * 0.9)
        self.item.setPos(r.center().x() - self.item.textWidth() / 2,
                         r.bottom() - self.item.boundingRect().height() - r.height() * 0.04)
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
