"""vfv icon: drawn in code, so it is sharp at every size and needs no data files.

`python vfv_icon.py` writes vfv.png (256 px) and vfv.ico (16-256 px) next to this file;
the .ico is for the PyInstaller exe and the Inno Setup installer, the .png for the Linux package.
"""
import math
import os
import struct
import sys

from PyQt5.QtCore import *
from PyQt5.QtGui import *

ICO_SIZES = (16, 24, 32, 48, 64, 128, 256)


def draw_icon(size):
    """A violet-to-teal tile with a tape reel (media) and a play triangle (video)."""
    s = float(size)
    img = QImage(size, size, QImage.Format_ARGB32)
    img.fill(Qt.transparent)
    p = QPainter(img)
    p.setRenderHints(QPainter.Antialiasing | QPainter.SmoothPixmapTransform)

    tile = QRectF(s * 0.04, s * 0.04, s * 0.92, s * 0.92)
    bg = QLinearGradient(tile.topLeft(), tile.bottomRight())
    bg.setColorAt(0.0, QColor("#6a35e6"))
    bg.setColorAt(0.55, QColor("#2f6fe8"))
    bg.setColorAt(1.0, QColor("#12c9b4"))
    p.setPen(Qt.NoPen)
    p.setBrush(bg)
    p.drawRoundedRect(tile, s * 0.22, s * 0.22)

    # soft light from the top-left corner, kept inside the tile
    clip = QPainterPath()
    clip.addRoundedRect(tile, s * 0.22, s * 0.22)
    p.setClipPath(clip)
    glow = QRadialGradient(QPointF(s * 0.28, s * 0.18), s * 0.7)
    glow.setColorAt(0.0, QColor(255, 255, 255, 90))
    glow.setColorAt(1.0, QColor(255, 255, 255, 0))
    p.setBrush(glow)
    p.drawRect(tile)
    p.setClipping(False)

    c = QPointF(s / 2, s / 2)
    R = s * 0.335

    # reel: translucent disc, bright rim, six teeth
    p.setBrush(QColor(255, 255, 255, 38))
    p.setPen(QPen(QColor(255, 255, 255, 235), max(1.0, s * 0.032)))
    p.drawEllipse(c, R, R)
    p.setPen(Qt.NoPen)
    p.setBrush(QColor(255, 255, 255, 215))
    for k in range(6):
        p.save()
        p.translate(c)
        p.rotate(k * 60 + 30)
        p.drawRoundedRect(QRectF(-s * 0.019, -R * 0.93, s * 0.038, R * 0.2), s * 0.01, s * 0.01)
        p.restore()

    # hub with the play triangle
    r2 = R * 0.66
    p.setBrush(QColor("#ffffff"))
    p.drawEllipse(c, r2, r2)
    tri = QPolygonF([QPointF(c.x() - r2 * 0.27, c.y() - r2 * 0.5),
                     QPointF(c.x() - r2 * 0.27, c.y() + r2 * 0.5),
                     QPointF(c.x() + r2 * 0.58, c.y())])
    fill = QLinearGradient(tri.boundingRect().topLeft(), tri.boundingRect().bottomRight())
    fill.setColorAt(0.0, QColor("#6a35e6"))
    fill.setColorAt(1.0, QColor("#2f6fe8"))
    p.setBrush(fill)
    p.setPen(QPen(fill, max(1.0, s * 0.026), Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin))
    p.drawPolygon(tri)
    p.end()
    return img


def app_icon():
    icon = QIcon()
    for size in (16, 24, 32, 48, 64, 128, 256):
        icon.addPixmap(QPixmap.fromImage(draw_icon(size)))
    return icon


def _png_bytes(img):
    data = QByteArray()
    buf = QBuffer(data)
    buf.open(QIODevice.WriteOnly)
    img.save(buf, "PNG")
    return bytes(data)


def write_files(folder):
    """vfv.png and a multi-size vfv.ico (PNG-compressed entries, supported since Windows Vista)."""
    draw_icon(256).save(os.path.join(folder, "vfv.png"), "PNG")
    pngs = [(n, _png_bytes(draw_icon(n))) for n in ICO_SIZES]
    out = struct.pack("<HHH", 0, 1, len(pngs))
    offset = 6 + 16 * len(pngs)
    for n, data in pngs:
        out += struct.pack("<BBBBHHII", n % 256, n % 256, 0, 0, 1, 32, len(data), offset)
        offset += len(data)
    with open(os.path.join(folder, "vfv.ico"), "wb") as f:
        f.write(out + b"".join(data for _, data in pngs))


if __name__ == "__main__":
    app = QGuiApplication(sys.argv)
    write_files(os.path.dirname(os.path.abspath(__file__)))
    print("wrote vfv.png and vfv.ico")
