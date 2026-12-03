# PyInstaller spec for vfv. Build with:  pyinstaller --noconfirm vfv.spec
import os
import re
import sys

# ffmpeg for screenshot / split / GIF: shipped by the imageio-ffmpeg package when it is installed
try:
    from PyInstaller.utils.hooks import collect_data_files
    ffmpeg_files = collect_data_files('imageio_ffmpeg')
except Exception:
    ffmpeg_files = []

a = Analysis(
    ['MediaPlayer.py'],
    pathex=[],
    binaries=[],
    datas=ffmpeg_files,
    hiddenimports=['PyQt5.QtMultimediaWidgets'],
    hookspath=[],
    runtime_hooks=[],
    excludes=[],
)

if sys.platform.startswith('linux'):
    # Qt's GStreamer backend must use the *system* GStreamer/GLib. Copies bundled from the
    # build machine don't match the user's plugins and give: no element "identity".
    # Qt's own plugins (libgstmediaplayer.so ...) have no "-1.0" in the name and stay.
    SYSTEM_LIBS = re.compile(r'^(libgst.*-1\.0\.so|libglib-2|libgobject-2|libgmodule-2|libgio-2|'
                             r'libgthread-2|libpulse|liborc)')
    a.binaries = [b for b in a.binaries if not SYSTEM_LIBS.match(os.path.basename(b[0]))]

pyz = PYZ(a.pure)
exe = EXE(pyz, a.scripts, [], exclude_binaries=True, name='vfv', console=False)
coll = COLLECT(exe, a.binaries, a.datas, name='vfv')
