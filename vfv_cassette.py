"""Round cassette shown instead of the video when an audio file plays.

The cover art sits inside the cassette disc; the disc spins while playing and eases to a stop
on pause. Everything is painted in code (no image files).
"""
from PyQt5.QtCore import *
from PyQt5.QtGui import *
from PyQt5.QtWidgets import *

SIGNATURE = "vfv  \u00b7  ice7mer"
DEGREES_PER_TICK = 4.0  # at 1x speed: about 120 degrees per second


def default_art(side, accent):
    """Cover used when the file has none: accent gradient with a music note."""
    img = QImage(side, side, QImage.Format_ARGB32)
    p = QPainter(img)
    p.setRenderHint(QPainter.Antialiasing)
    g = QLinearGradient(0, 0, side, side)
    g.setColorAt(0, accent.lighter(135))
    g.setColorAt(1, accent.darker(170))
    p.fillRect(img.rect(), g)
    s = float(side)
    p.setPen(Qt.NoPen)
    p.setBrush(QColor(255, 255, 255, 235))
    p.save()
    p.translate(s * 0.40, s * 0.69)
    p.rotate(-20)
    p.drawEllipse(QPointF(0, 0), s * 0.13, s * 0.095)
    p.restore()
    p.drawRect(QRectF(s * 0.505, s * 0.24, s * 0.05, s * 0.45))
    flag = QPainterPath(QPointF(s * 0.555, s * 0.24))
    flag.cubicTo(QPointF(s * 0.60, s * 0.38), QPointF(s * 0.78, s * 0.36), QPointF(s * 0.76, s * 0.52))
    flag.cubicTo(QPointF(s * 0.72, s * 0.44), QPointF(s * 0.62, s * 0.46), QPointF(s * 0.555, s * 0.40))
    p.drawPath(flag)
    p.end()
    return img


class CassettePlayer(QWidget):
    def __init__(self):
        super().__init__()
        self.title, self.artist, self.cover = "", "", None   # cover: QImage or None
        self.angle, self.speed, self.target, self.rate = 0.0, 0.0, 0.0, 1.0
        self.spin_enabled = True
        self.acc, self.fg = QColor("#2a82da"), QColor("#ffffff")
        self._art, self._art_key = None, None
        self.timer = QTimer(self, interval=33)
        self.timer.timeout.connect(self.tick)
        self.setMinimumSize(240, 280)

    # ---- state ----
    def set_track(self, title, artist, cover):
        self.title, self.artist = title or "", artist or ""
        self.cover = cover if isinstance(cover, QImage) and not cover.isNull() else None
        self._art_key = None
        self.update()

    def set_colors(self, accent, fg):
        self.acc, self.fg = QColor(accent), QColor(fg)
        self._art_key = None
        self.update()

    def set_playing(self, playing):
        self.target = DEGREES_PER_TICK if playing and self.spin_enabled else 0.0
        self.kick()

    def set_rate(self, rate):
        self.rate = max(0.25, float(rate))

    def set_spin_enabled(self, on):
        self.spin_enabled = on
        if not on:
            self.target = 0.0

    def kick(self):
        if self.isVisible() and not self.timer.isActive():
            self.timer.start()

    def showEvent(self, ev):
        super().showEvent(ev)
        if self.target:
            self.timer.start()

    def hideEvent(self, ev):
        super().hideEvent(ev)
        self.timer.stop()  # no work while the video page is shown

    def tick(self):
        goal = self.target * self.rate
        self.speed += (goal - self.speed) * 0.12   # ease in and out
        self.angle = (self.angle + self.speed) % 360
        if goal == 0 and self.speed < 0.02:
            self.speed = 0.0
            self.timer.stop()
        self.update()

    # ---- painting ----
    def art_pixmap(self, side):
        key = (side, self.cover.cacheKey() if self.cover else None, self.acc.name())
        if key != self._art_key:
            src = self.cover if self.cover else default_art(side, self.acc)
            scaled = src.scaled(side, side, Qt.KeepAspectRatioByExpanding, Qt.SmoothTransformation)
            x, y = (scaled.width() - side) // 2, (scaled.height() - side) // 2
            self._art = QPixmap.fromImage(scaled.copy(x, y, side, side))
            self._art_key = key
        return self._art

    def paintEvent(self, ev):
        p = QPainter(self)
        p.setRenderHints(QPainter.Antialiasing | QPainter.SmoothPixmapTransform | QPainter.TextAntialiasing)
        W, H = self.width(), self.height()
        text_h = 78
        R = max(60.0, min(W - 36, H - text_h - 28) / 2)
        c = QPointF(W / 2, 14 + R)

        # shadow
        sh = QRadialGradient(QPointF(c.x(), c.y() + R * 0.07), R * 1.14)
        sh.setColorAt(0.80, QColor(0, 0, 0, 110))
        sh.setColorAt(1.0, QColor(0, 0, 0, 0))
        p.setPen(Qt.NoPen)
        p.setBrush(sh)
        p.drawEllipse(c, R * 1.14, R * 1.14)

        # spinning part
        p.save()
        p.translate(c)
        p.rotate(self.angle)
        body = QRadialGradient(QPointF(0, 0), R)
        body.setColorAt(0.0, QColor(40, 40, 44))
        body.setColorAt(1.0, QColor(14, 14, 16))
        p.setBrush(body)
        p.setPen(QPen(QColor(255, 255, 255, 50), 2))
        p.drawEllipse(QPointF(0, 0), R, R)
        p.setBrush(Qt.NoBrush)                       # tape wound on the reel
        for i in range(7):
            r = R * (0.975 - i * 0.042)
            p.setPen(QPen(QColor(150, 98, 60, 105 - i * 8), 1.4))
            p.drawEllipse(QPointF(0, 0), r, r)
        p.setPen(QPen(self.acc, max(2.0, R * 0.04)))  # accent ring around the cover
        p.drawEllipse(QPointF(0, 0), R * 0.665, R * 0.665)

        art_r = R * 0.62
        side = int(art_r * 2)
        brush = QBrush(self.art_pixmap(side))     # a textured brush keeps the circle's edge smooth
        brush.setTransform(QTransform.fromTranslate(-art_r, -art_r))
        p.setPen(Qt.NoPen)
        p.setBrush(brush)
        p.drawEllipse(QPointF(0, 0), art_r, art_r)
        p.setBrush(Qt.NoBrush)
        p.setPen(QPen(QColor(0, 0, 0, 120), 2))
        p.drawEllipse(QPointF(0, 0), art_r, art_r)

        hub = R * 0.17                               # cassette hub with six teeth
        p.setPen(QPen(self.acc, 2))
        p.setBrush(QColor(18, 18, 20))
        p.drawEllipse(QPointF(0, 0), hub, hub)
        p.setPen(Qt.NoPen)
        p.setBrush(QColor(235, 235, 235))
        for k in range(6):
            p.save()
            p.rotate(k * 60)
            p.drawRect(QRectF(-R * 0.017, -hub * 0.92, R * 0.034, hub * 0.46))
            p.restore()
        p.setBrush(QColor(8, 8, 9))
        p.drawEllipse(QPointF(0, 0), hub * 0.36, hub * 0.36)
        p.restore()

        # gloss stays still while the disc turns
        p.setBrush(Qt.NoBrush)
        p.setPen(QPen(QColor(255, 255, 255, 75), R * 0.05, Qt.SolidLine, Qt.RoundCap))
        p.drawArc(QRectF(c.x() - R * 0.9, c.y() - R * 0.9, R * 1.8, R * 1.8), 105 * 16, 70 * 16)

        # text
        y = c.y() + R + 12
        f = QFont(self.font())
        f.setBold(True)
        f.setPointSizeF(max(10.0, f.pointSizeF() * 1.25))
        p.setFont(f)
        p.setPen(self.fg)
        p.drawText(QRectF(18, y, W - 36, 26), Qt.AlignCenter,
                   QFontMetrics(f).elidedText(self.title, Qt.ElideRight, W - 36))
        if self.artist:
            f.setBold(False)
            f.setPointSizeF(max(9.0, f.pointSizeF() * 0.82))
            p.setFont(f)
            sub = QColor(self.fg)
            sub.setAlpha(170)
            p.setPen(sub)
            p.drawText(QRectF(18, y + 25, W - 36, 22), Qt.AlignCenter,
                       QFontMetrics(f).elidedText(self.artist, Qt.ElideRight, W - 36))
        f.setBold(True)
        f.setPointSizeF(max(8.0, self.font().pointSizeF() * 0.85))
        f.setLetterSpacing(QFont.AbsoluteSpacing, 1.2)
        p.setFont(f)
        sig = QColor(self.acc)
        sig.setAlpha(190)
        p.setPen(sig)
        p.drawText(QRectF(0, H - 24, W, 20), Qt.AlignCenter, SIGNATURE)
