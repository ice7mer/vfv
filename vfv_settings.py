"""vfv settings: one table of defaults, typed get/put, and the Settings dialog."""
import json
from PyQt5.QtCore import *
from PyQt5.QtGui import *
from PyQt5.QtWidgets import *

from vfv_i18n import tr
from vfv_icon import draw_icon

ORG, APP = "MediaPlayerExtras", "MediaPlayer"
VERSION = "1.1"

DEFAULT_SHORTCUTS = {
    "play_pause": "Space",
    "stop": "S",
    "skip_back": "A",
    "skip_forward": "D",
    "vol_up": "+",
    "vol_down": "-",
    "mute": "M",
    "playlist": "P",
    "prev_track": "V",
    "next_track": "N",
    "aspect_keep": "1",
    "aspect_stretch": "2",
    "speed_up": "]",
    "speed_down": "[",
    "speed_reset": "Backspace",
    "screenshot": "Ctrl+S",
    "split": "Ctrl+Shift+S",
    "gif": "Ctrl+G",
    "load_subs": "Ctrl+T",
    "sub_later": "H",
    "sub_earlier": "G",
    "settings": "Ctrl+,",
}

SHORTCUT_LABELS = {
    "play_pause": "Play / Pause",
    "stop": "Stop playback",
    "skip_back": "Skip backward",
    "skip_forward": "Skip forward",
    "vol_up": "Volume up",
    "vol_down": "Volume down",
    "mute": "Toggle mute",
    "playlist": "Toggle playlist",
    "prev_track": "Previous track",
    "next_track": "Next track",
    "aspect_keep": "Keep aspect ratio",
    "aspect_stretch": "Stretch aspect ratio",
    "speed_up": "Speed up",
    "speed_down": "Slow down",
    "speed_reset": "Reset speed",
    "screenshot": "Screenshot",
    "split": "Split video",
    "gif": "Create GIF",
    "load_subs": "Load subtitles",
    "sub_later": "Subtitles later",
    "sub_earlier": "Subtitles earlier",
    "settings": "Open settings",
}

DEFAULTS = {
    # video & audio
    "remember_volume": True, "volume": 50, "start_muted": False, "volume_step": 2,
    "skip_seconds": 5, "aspect_keep": True, "audio_player": True, "cassette_spin": True,
    # cut / GIF / screenshot
    "split_mode": "two", "split_every": 60, "split_unit": "seconds", "split_exact": False,
    "split_folder_mode": "ask", "split_folder": "",
    "gif_fps": 12, "gif_width": 480, "gif_length": 5, "gif_warn_over": 30, "gif_loop": True,
    "shot_format": "png", "shot_quality": 90, "shot_folder_mode": "ask", "shot_folder": "",
    # theme, language
    "theme": "Dark", "accent": "", "language": "ar",
    # subtitles
    "sub_autoload": True, "sub_encoding": "auto", "sub_scale": 100, "sub_color": "#ffffff",
    "sub_bg_opacity": 60, "sub_margin": 4, "sub_bold": True,
    # playback speed
    "speed_default": 1.0, "speed_remember": True, "speed_step": 0.25,
    # performance
    "render_fast": True, "render_opengl": False, "notify_ms": 200,
    # shortcuts
    "shortcuts": json.dumps(DEFAULT_SHORTCUTS),
}

_q = QSettings(ORG, APP)


def get(key):
    default = DEFAULTS[key]
    return _q.value(key, default, type=type(default))


def put(key, value):
    _q.setValue(key, value)


def get_shortcuts():
    raw = get("shortcuts")
    try:
        data = json.loads(raw) if isinstance(raw, str) else dict(raw)
        if isinstance(data, dict):
            merged = dict(DEFAULT_SHORTCUTS)
            for k, v in data.items():
                if k in merged and isinstance(v, str):
                    merged[k] = v
            return merged
    except Exception:
        pass
    return dict(DEFAULT_SHORTCUTS)


def put_shortcuts(mapping):
    merged = dict(DEFAULT_SHORTCUTS)
    merged.update({k: v for k, v in mapping.items() if k in merged})
    put("shortcuts", json.dumps(merged))


class ColorButton(QWidget):
    def __init__(self, allow_reset=False):
        super().__init__()
        self.value = ""
        lay = QHBoxLayout(self)
        lay.setContentsMargins(0, 0, 0, 0)
        self.btn = QPushButton()
        self.btn.clicked.connect(self.pick)
        lay.addWidget(self.btn)
        if allow_reset:
            reset = QPushButton(tr("Default"))
            reset.clicked.connect(lambda: self.set(""))
            lay.addWidget(reset)
        lay.addStretch()

    def set(self, value):
        self.value = value
        self.btn.setText(value or tr("Default"))
        if value:
            fg = "#000000" if QColor(value).lightness() > 128 else "#ffffff"
            self.btn.setStyleSheet(f"background-color: {value}; color: {fg};")
        else:
            self.btn.setStyleSheet("")

    def get(self):
        return self.value

    def pick(self):
        c = QColorDialog.getColor(QColor(self.value or "#2a82da"), self, tr("Choose a color"))
        if c.isValid():
            self.set(c.name())


class ShortcutCapture(QWidget):
    def __init__(self, key_name, current_seq, all_getters):
        super().__init__()
        self.key_name = key_name
        self.all_getters = all_getters
        self.seq = QKeySequence(current_seq).toString(QKeySequence.PortableText)
        lay = QHBoxLayout(self)
        lay.setContentsMargins(0, 0, 0, 0)
        self.edit = QLineEdit(self.seq)
        self.edit.setReadOnly(True)
        self.edit.setPlaceholderText(tr("Press a key combination..."))
        self.edit.installEventFilter(self)
        btn_clear = QPushButton(tr("Clear"))
        btn_reset = QPushButton(tr("Reset shortcut"))
        btn_clear.clicked.connect(lambda: self.set_seq(""))
        btn_reset.clicked.connect(lambda: self.set_seq(DEFAULT_SHORTCUTS[self.key_name]))
        lay.addWidget(self.edit, 1)
        lay.addWidget(btn_clear)
        lay.addWidget(btn_reset)

    def set_seq(self, seq_str):
        norm = QKeySequence(seq_str).toString(QKeySequence.PortableText) if seq_str else ""
        if norm:
            for other_key, getter in self.all_getters.items():
                if other_key != self.key_name and getter() == norm:
                    ans = QMessageBox.question(
                        self,
                        tr("Shortcut in use"),
                        tr("This shortcut is already used by \"{action}\". Replace it?",
                           action=tr(SHORTCUT_LABELS[other_key])),
                    )
                    if ans != QMessageBox.Yes:
                        return
        self.seq = norm
        self.edit.setText(self.seq)

    def get_seq(self):
        return self.seq

    def eventFilter(self, obj, ev):
        if obj is self.edit and ev.type() == QEvent.KeyPress:
            key = ev.key()
            if key in (Qt.Key_unknown, Qt.Key_Shift, Qt.Key_Control, Qt.Key_Alt, Qt.Key_Meta):
                return True
            mods = int(ev.modifiers()) & (Qt.ShiftModifier | Qt.ControlModifier | Qt.AltModifier | Qt.MetaModifier)
            seq = QKeySequence(mods | key).toString(QKeySequence.PortableText)
            self.set_seq(seq)
            return True
        return super().eventFilter(obj, ev)


class SettingsDialog(QDialog):
    def __init__(self, ex, page=0):
        super().__init__(ex.w)
        self.ex, self.reopen, self.page_index, self.fields = ex, False, page, {}
        self.setWindowTitle(tr("Settings"))
        self.resize(800, 560)

        self.nav = QListWidget()
        self.nav.setFixedWidth(210)
        self.pages = QStackedWidget()
        for title, build in (("Video & Audio", self.page_video), ("Cut, GIF & Screenshot", self.page_cut),
                             ("Theme", self.page_theme), ("Language", self.page_language),
                             ("Subtitles", self.page_subs), ("Playback speed", self.page_speed),
                             ("Performance", self.page_perf), ("Shortcuts", self.page_shortcuts),
                             ("About", self.page_about)):
            self.nav.addItem(tr(title))
            area = QScrollArea()
            area.setWidgetResizable(True)
            area.setFrameShape(QFrame.NoFrame)
            area.setWidget(build())
            self.pages.addWidget(area)
        self.nav.currentRowChanged.connect(self.pages.setCurrentIndex)
        self.nav.setCurrentRow(page)

        bb = QDialogButtonBox(QDialogButtonBox.Ok | QDialogButtonBox.Apply |
                              QDialogButtonBox.Cancel | QDialogButtonBox.RestoreDefaults)
        for role, text in ((QDialogButtonBox.Ok, "OK"), (QDialogButtonBox.Apply, "Apply"),
                           (QDialogButtonBox.Cancel, "Cancel"), (QDialogButtonBox.RestoreDefaults, "Restore defaults")):
            bb.button(role).setText(tr(text))
        bb.accepted.connect(self.on_ok)
        bb.rejected.connect(self.reject)
        bb.button(QDialogButtonBox.Apply).clicked.connect(self.on_apply)
        bb.button(QDialogButtonBox.RestoreDefaults).clicked.connect(self.restore)

        body = QHBoxLayout()
        body.addWidget(self.nav)
        body.addWidget(self.pages, 1)
        lay = QVBoxLayout(self)
        lay.addLayout(body)
        lay.addWidget(bb)

    # ---- apply / restore ----
    def collect(self):
        return {k: g() for k, (g, _) in self.fields.items()}

    def save(self):
        values = self.collect()
        sc_new = get_shortcuts()
        sc_changed = False
        normal_values = {}
        for k, v in values.items():
            if k.startswith("shortcut_"):
                sk = k[len("shortcut_"):]
                if sc_new.get(sk) != v:
                    sc_new[sk] = v
                    sc_changed = True
            else:
                normal_values[k] = v
        changed = {k for k, v in normal_values.items() if v != get(k)}
        for k in changed:
            put(k, normal_values[k])
        if sc_changed:
            put_shortcuts(sc_new)
            changed.add("shortcuts")
        self.ex.apply_settings(changed)
        return changed

    def on_ok(self):
        self.reopen = "language" in self.save()
        self.page_index = self.nav.currentRow()
        self.accept()

    def on_apply(self):
        if "language" in self.save():       # the dialog itself must be rebuilt in the new language
            self.reopen = True
            self.page_index = self.nav.currentRow()
            self.accept()

    def restore(self):
        for k, (_, setter) in self.fields.items():
            if k.startswith("shortcut_"):
                sk = k[len("shortcut_"):]
                setter(DEFAULT_SHORTCUTS[sk])
            else:
                setter(DEFAULTS[k])

    # ---- field helpers: each one registers (getter, setter) under its settings key ----
    def reg(self, key, widget, getter, setter):
        self.fields[key] = (getter, setter)
        setter(get(key) if key in DEFAULTS else getter())
        return widget

    def spin(self, key, lo, hi, suffix=""):
        w = QSpinBox()
        w.setRange(lo, hi)
        w.setSuffix(tr(suffix) if suffix else "")
        return self.reg(key, w, w.value, w.setValue)

    def dspin(self, key, lo, hi, step, suffix=""):
        w = QDoubleSpinBox()
        w.setRange(lo, hi)
        w.setSingleStep(step)
        w.setDecimals(2)
        w.setSuffix(suffix)
        return self.reg(key, w, w.value, w.setValue)

    def check(self, key, text):
        w = QCheckBox(tr(text))
        return self.reg(key, w, w.isChecked, w.setChecked)

    def combo(self, key, items):
        w = QComboBox()
        for label, value in items:
            w.addItem(label, value)
        return self.reg(key, w, w.currentData, lambda v: w.setCurrentIndex(max(0, w.findData(v))))

    def color(self, key, allow_reset=False):
        b = ColorButton(allow_reset)
        return self.reg(key, b, b.get, b.set)

    def folder(self, key, mode_combo):
        edit, browse = QLineEdit(), QPushButton(tr("Browse..."))
        row = QWidget()
        h = QHBoxLayout(row)
        h.setContentsMargins(0, 0, 0, 0)
        h.addWidget(edit)
        h.addWidget(browse)

        def pick():
            d = QFileDialog.getExistingDirectory(self, tr("Choose a folder"), edit.text())
            if d:
                edit.setText(d)
        browse.clicked.connect(pick)
        sync = lambda: row.setEnabled(mode_combo.currentData() == "custom")
        mode_combo.currentIndexChanged.connect(sync)
        self.reg(key, row, edit.text, edit.setText)
        sync()
        return row

    def page(self, *groups):
        w = QWidget()
        lay = QVBoxLayout(w)
        for title, form in groups:
            box = QGroupBox(tr(title) if title else "")
            box.setLayout(form)
            lay.addWidget(box)
        lay.addStretch()
        return w

    @staticmethod
    def form(*rows):
        f = QFormLayout()
        for row in rows:
            if isinstance(row, tuple):
                f.addRow(tr(row[0]), row[1])
            else:
                f.addRow(row)
        return f

    # ---- pages ----
    def page_video(self):
        return self.page(
            ("Volume", self.form(
                self.check("remember_volume", "Remember the last volume"),
                ("Startup volume", self.spin("volume", 0, 100, " %")),
                self.check("start_muted", "Start muted"),
                ("Volume step (+ and - keys)", self.spin("volume_step", 1, 20, " %")))),
            ("Navigation", self.form(
                ("Skip step (buttons and A / D keys)", self.spin("skip_seconds", 1, 120, " sec")))),
            ("Picture", self.form(self.check("aspect_keep", "Keep the video's aspect ratio"))),
            ("Audio player", self.form(
                self.check("audio_player", "Show the spinning cassette when an audio file plays"),
                self.check("cassette_spin", "Spin the cassette while playing"))))

    def page_cut(self):
        split_mode = self.combo("split_mode", [(tr("Two parts at the current position"), "two"),
                                               (tr("Equal parts"), "every"),
                                               (tr("Extract one segment"), "clip")])
        every = QWidget()
        h = QHBoxLayout(every)
        h.setContentsMargins(0, 0, 0, 0)
        h.addWidget(self.spin("split_every", 1, 100000))
        h.addWidget(self.combo("split_unit", [(tr("seconds"), "seconds"), (tr("minutes"), "minutes")]))
        h.addStretch()
        split_folder = self.combo("split_folder_mode", [(tr("Ask every time"), "ask"),
                                                        (tr("Same folder as the video"), "same"),
                                                        (tr("A fixed folder"), "custom")])
        shot_folder = self.combo("shot_folder_mode", [(tr("Ask every time"), "ask"),
                                                      (tr("Pictures folder"), "pictures"),
                                                      (tr("Same folder as the video"), "same"),
                                                      (tr("A fixed folder"), "custom")])
        return self.page(
            ("Split video", self.form(
                ("Default mode", split_mode),
                ("Equal parts of", every),
                self.check("split_exact", "Accurate cuts (re-encode to MP4, slower)"),
                ("Save the parts", split_folder),
                ("Folder", self.folder("split_folder", split_folder)))),
            ("GIF", self.form(
                ("Frames per second", self.spin("gif_fps", 1, 30)),
                ("Width", self.spin("gif_width", 64, 1920, " px")),
                ("Default length", self.spin("gif_length", 1, 120, " sec")),
                ("Warn when longer than", self.spin("gif_warn_over", 5, 600, " sec")),
                self.check("gif_loop", "Loop forever"))),
            ("Screenshot", self.form(
                ("Format", self.combo("shot_format", [("PNG", "png"), ("JPEG", "jpg")])),
                ("JPEG quality", self.spin("shot_quality", 1, 100, " %")),
                ("Save the picture", shot_folder),
                ("Folder", self.folder("shot_folder", shot_folder)))))

    def page_theme(self):
        return self.page(
            ("Theme", self.form(
                ("Color theme", self.combo("theme", [(tr(n), n) for n in self.ex.theme_names()])),
                ("Custom accent color", self.color("accent", allow_reset=True)))))

    def page_language(self):
        note = QLabel(tr("The language changes immediately; menus and dialogs switch direction automatically."))
        note.setWordWrap(True)
        return self.page(("Language", self.form(
            ("Interface language", self.combo("language", [("العربية", "ar"), ("English", "en")])), note)))

    def page_subs(self):
        return self.page(
            ("Subtitles", self.form(
                self.check("sub_autoload", "Load a subtitle file with the same name automatically"),
                ("Default encoding", self.combo("sub_encoding", [(tr(l), v) for l, v in self.ex.encodings()])))),
            ("Appearance", self.form(
                ("Text size", self.spin("sub_scale", 40, 300, " %")),
                ("Text color", self.color("sub_color")),
                self.check("sub_bold", "Bold text"),
                ("Background opacity", self.spin("sub_bg_opacity", 0, 100, " %")),
                ("Distance from the bottom", self.spin("sub_margin", 0, 30, " %")))))

    def page_speed(self):
        return self.page(("Playback speed", self.form(
            ("Default speed", self.dspin("speed_default", 0.25, 4.0, 0.05, "x")),
            self.check("speed_remember", "Keep the chosen speed for the next files"),
            ("Step for the [ and ] keys", self.dspin("speed_step", 0.05, 1.0, 0.05, "x")))))

    def page_perf(self):
        note = QLabel(tr("If playback is slow or choppy, keep optimized rendering on. "
                         "OpenGL moves drawing to the graphics card; turn it off again if the picture turns black."))
        note.setWordWrap(True)
        return self.page(("Performance", self.form(
            self.check("render_fast", "Optimized video rendering (recommended)"),
            self.check("render_opengl", "Use OpenGL (graphics card) rendering"),
            ("Time and position update interval", self.spin("notify_ms", 50, 1000, " ms")),
            note)))

    def page_shortcuts(self):
        current = get_shortcuts()
        getters = {}
        rows = []
        for action_key, label_en in SHORTCUT_LABELS.items():
            cap = ShortcutCapture(action_key, current.get(action_key, ""), getters)
            getters[action_key] = cap.get_seq
            self.reg(f"shortcut_{action_key}", cap, cap.get_seq, cap.set_seq)
            rows.append((label_en, cap))
        return self.page(("Keyboard shortcuts", self.form(*rows)))

    def page_about(self):
        w = QWidget()
        lay = QVBoxLayout(w)
        icon = QLabel()
        icon.setPixmap(QPixmap.fromImage(draw_icon(112)))
        icon.setAlignment(Qt.AlignCenter)
        name = QLabel("<h1>vfv</h1>")
        name.setAlignment(Qt.AlignCenter)
        info = QLabel(tr("Video and audio player") + "<br>" + tr("Version") + f" {VERSION}"
                      + "<br><br><b>" + tr("Developer") + ": ice7mer</b>")
        info.setAlignment(Qt.AlignCenter)
        sc = get_shortcuts()
        keys = [
            (sc.get("play_pause", "Space"), "Play / pause"),
            (f"{sc.get('skip_back', 'A')} / {sc.get('skip_forward', 'D')}", "Skip back / forward"),
            (sc.get("stop", "S"), "Stop"),
            (sc.get("mute", "M"), "Mute"),
            (f"{sc.get('vol_up', '+')} / {sc.get('vol_down', '-')}", "Volume"),
            (f"{sc.get('prev_track', 'V')} / {sc.get('next_track', 'N')}", "Previous / next"),
            (sc.get("playlist", "P"), "Playlist"),
            (f"{sc.get('aspect_keep', '1')} / {sc.get('aspect_stretch', '2')}", "Aspect ratio"),
            (f"{sc.get('speed_down', '[')} / {sc.get('speed_up', ']')}", "Slower / faster"),
            (sc.get("speed_reset", "Backspace"), "Normal speed"),
            (sc.get("screenshot", "Ctrl+S"), "Screenshot"),
            (sc.get("gif", "Ctrl+G"), "Create GIF"),
            (sc.get("split", "Ctrl+Shift+S"), "Split video"),
            (sc.get("load_subs", "Ctrl+T"), "Load subtitles"),
            (f"{sc.get('sub_later', 'H')} / {sc.get('sub_earlier', 'G')}", "Subtitles later / earlier"),
            (sc.get("settings", "Ctrl+,"), "Settings"),
        ]
        table = QLabel("<table cellspacing='6'>" + "".join(
            f"<tr><td><b>{k}</b></td><td>&nbsp;&nbsp;{tr(d)}</td></tr>" for k, d in keys if k) + "</table>")
        lay.addWidget(icon)
        lay.addWidget(name)
        lay.addWidget(info)
        lay.addSpacing(10)
        lay.addWidget(table, 0, Qt.AlignHCenter)
        lay.addStretch()
        return w
