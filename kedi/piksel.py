"""Uygulamanın piksel görünüşlü pencere parçaları: çerçeve, düğme, başlık çubuğu, pencere.

Sistem çerçevesi ve hazır düğmeler kullanılmaz; hepsi burada çizilir (köşesi kırpık kalın çerçeve,
sert gölge, basınca çöken düğme). Yazılar piksel yazı tipiyledir (kedi/yazi.py)."""
from PySide6.QtCore import QRect, QSize, Qt
from PySide6.QtGui import QColor, QFontMetrics, QGuiApplication, QPainter
from PySide6.QtWidgets import QAbstractButton, QDialog, QHBoxLayout, QLabel, QSizePolicy, QVBoxLayout, QWidget

from . import yazi

PX = 2                   # çerçevelerin bir "pikseli" (mantıksal piksel)

# renkler halka menüyle aynı ailedendir
KONTUR = QColor("#0d0e14")
ZEMIN = QColor("#20232f")
CUBUK = QColor("#15171f")
KREM = QColor("#f4ead8")
SOLUK = QColor("#aab0c2")
SARI = QColor("#ffd84a")
YESIL = QColor("#8ad06a")
# düğme türleri: (yüz, üstündeyken yüz, ışık alan kenar, gölgede kalan kenar, yazı)
DUGME = {
    "ana":     ("#4f9a45", "#5eb152", "#8fd67c", "#346d2e", "#ffffff"),      # Tamam
    "ikincil": ("#3d4358", "#4e566e", "#6c7594", "#272b39", "#f4ead8"),      # Vazgeç
    "kapat":   ("#3d4358", "#d8503f", "#6c7594", "#272b39", "#f4ead8"),      # başlık çubuğundaki çarpı
}


def kutu(p, r, renk):
    """Köşeleri bir piksel kırpılmış dolu dikdörtgen (piksel çizimdeki 'yuvarlak' köşe)."""
    p.fillRect(r.adjusted(PX, 0, -PX, 0), renk)
    p.fillRect(r.adjusted(0, PX, 0, -PX), renk)


def cerceve(p, r, yuz, isik, golge, kontur=KONTUR):
    """Piksel düğme / panel: koyu dış çizgi, üst ve solda ışık, alt ve sağda gölge."""
    kutu(p, r, kontur)
    ic = r.adjusted(PX, PX, -PX, -PX)
    p.fillRect(ic, yuz)
    p.fillRect(QRect(ic.left(), ic.top(), ic.width(), PX), isik)
    p.fillRect(QRect(ic.left(), ic.top(), PX, ic.height()), isik)
    p.fillRect(QRect(ic.left(), ic.bottom() - PX + 1, ic.width(), PX), golge)
    p.fillRect(QRect(ic.right() - PX + 1, ic.top(), PX, ic.height()), golge)


class PikselDugme(QAbstractButton):
    """Piksel çizimli düğme. Sert bir gölgenin üstünde durur; basılınca (ya da seçiliyken) gölgenin
    üstüne çöker. ikon: (pixmap, genişlik, yükseklik); ustte: simge yazının üstünde durur."""

    def __init__(self, metin="", tur="ikincil", ikon=None, ustte=False, golge=2 * PX, pay=(12, 6)):
        super().__init__()
        self.tur, self._ikon, self._ustte, self._golge, self._pay = tur, ikon, ustte, golge, pay
        self.setText(metin)
        self.setFont(yazi.tip())
        self.setCursor(Qt.PointingHandCursor)
        self.setFocusPolicy(Qt.NoFocus)                  # klavye penceredeki ok düzenine aittir
        self.setAttribute(Qt.WA_Hover)
        self.setSizePolicy(QSizePolicy.Preferred, QSizePolicy.Fixed)

    def ikon_ata(self, ikon):
        self._ikon = ikon
        self.updateGeometry()
        self.update()

    def _olculer(self):
        m = QFontMetrics(self.font())
        yw, yh = (m.horizontalAdvance(self.text()), m.height()) if self.text() else (0, 0)
        iw, ih = (round(self._ikon[1]), round(self._ikon[2])) if self._ikon else (0, 0)
        return yw, yh, iw, ih

    def sizeHint(self):
        yw, yh, iw, ih = self._olculer()
        if self._ustte:
            w, h = max(yw, iw), ih + (yh + 3 if yh else 0)
        else:
            w, h = yw + iw + (7 if yw and iw else 0), max(yh, ih)
        return QSize(w + 2 * self._pay[0] + 4 * PX, h + 2 * self._pay[1] + 4 * PX + self._golge)

    minimumSizeHint = sizeHint

    def paintEvent(self, _):
        p = QPainter(self)
        cokuk = self.isDown()
        yuz, uzeri, isik, golge, yazi_rengi = (QColor(c) for c in DUGME[self.tur])
        if self.underMouse() and not self.isDown():
            yuz = uzeri
        r = QRect(0, self._golge if cokuk else 0, self.width(), self.height() - self._golge)
        if self._golge and not cokuk:                    # sert gölge: düğme yerden yüksekte durur
            kutu(p, r.translated(0, self._golge), KONTUR)
        cerceve(p, r, yuz, isik, golge)
        yw, yh, iw, ih = self._olculer()
        p.setFont(self.font())
        if self._ustte:
            toplam = ih + (yh + 3 if yh else 0)
            ust = r.top() + (r.height() - toplam) // 2
            if self._ikon:
                p.drawPixmap(r.left() + (r.width() - iw) // 2, ust, self._ikon[0])
            yazi_kutu = QRect(r.left(), ust + ih + 3, r.width(), yh)
        else:
            toplam = yw + iw + (7 if yw and iw else 0)
            sol = r.left() + (r.width() - toplam) // 2
            if self._ikon:
                p.drawPixmap(sol, r.top() + (r.height() - ih) // 2, self._ikon[0])
            yazi_kutu = QRect(sol + iw + (7 if iw else 0), r.top(), yw + 2, r.height())
        if self.text():
            hiza = Qt.AlignHCenter | Qt.AlignVCenter if self._ustte else Qt.AlignLeft | Qt.AlignVCenter
            p.setPen(golge)                              # yazının bir kare altında sert gölge
            p.drawText(yazi_kutu.translated(0, PX), hiza, self.text())
            p.setPen(yazi_rengi)
            p.drawText(yazi_kutu, hiza, self.text())
        p.end()


class Baslik(QWidget):
    """Pencerenin kendi başlık çubuğu: kedi simgesi, başlık, kapatma çarpısı. Tutulup sürüklenir."""

    def __init__(self, metin, kapat):
        super().__init__()
        self.setFixedHeight(34)
        self.simge = QLabel()
        self.yazi = QLabel(metin)
        self.yazi.setFont(yazi.tip())
        self.yazi.setStyleSheet("color: #f4ead8;")
        self.kapat = PikselDugme("", "kapat", golge=0, pay=(3, 2))
        self.kapat.setSizePolicy(QSizePolicy.Fixed, QSizePolicy.Fixed)
        self.kapat.clicked.connect(kapat)
        d = QHBoxLayout(self)
        d.setContentsMargins(10, 2 * PX, 3 * PX, PX)
        d.setSpacing(8)
        d.addWidget(self.simge)
        d.addWidget(self.yazi)
        d.addStretch(1)
        d.addWidget(self.kapat)
        self._tut = None

    def paintEvent(self, _):
        p = QPainter(self)
        p.fillRect(self.rect(), CUBUK)
        p.fillRect(QRect(0, self.height() - PX, self.width(), PX), KONTUR)
        p.end()

    def mousePressEvent(self, e):
        if e.button() == Qt.LeftButton:
            pencere = self.window().windowHandle()
            if pencere is None or not pencere.startSystemMove():        # işletim sistemi taşıyamazsa elle
                self._tut = e.globalPosition().toPoint() - self.window().pos()

    def mouseMoveEvent(self, e):
        if self._tut is not None:
            self.window().move(e.globalPosition().toPoint() - self._tut)

    def mouseReleaseEvent(self, _):
        self._tut = None


AD_ZEMIN = QColor(24, 22, 34, 172)       # kedinin ad etiketi: yarı saydam koyu zemin (arkası hafifçe görünür)
AD_YAZI = QColor("#fff6e4")
AD_GOLGE = QColor(16, 13, 24, 210)       # yazının bir piksel altındaki gölge: saydam zeminde de okunur


def ad_etiketi(p, kutu, metin, tip):
    """Kedinin ad etiketini çizer: köşeleri bir piksel kırpık, yarı saydam zemin; açık yazı, altında ince gölge.
    kutu: QRect (çizim pikseli). Uygulamadaki etiket de düzenleyicinin önizlemesi de bunu kullanır."""
    x, y, w, h = kutu.x(), kutu.y(), kutu.width(), kutu.height()
    p.fillRect(QRect(x + 1, y, w - 2, h), AD_ZEMIN)      # (parçalar üst üste binmez: saydam renk koyulaşmasın)
    p.fillRect(QRect(x, y + 1, 1, h - 2), AD_ZEMIN)
    p.fillRect(QRect(x + w - 1, y + 1, 1, h - 2), AD_ZEMIN)
    p.setFont(tip)
    p.setPen(AD_GOLGE)
    p.drawText(kutu.translated(0, 1), Qt.AlignCenter, metin)
    p.setPen(AD_YAZI)
    p.drawText(kutu, Qt.AlignCenter, metin)


def etiket(metin, renk=KREM, sar=False):
    e = QLabel(metin)
    e.setFont(yazi.tip())
    e.setStyleSheet(f"color: {renk.name()};")
    e.setWordWrap(sar)
    return e


class PikselPencere(QDialog):
    """Çerçevesiz, piksel çerçeveli pencere: kendi başlık çubuğu (tutulup sürüklenir) ve gövdesi (`self.govde`).
    Açılınca ekranın ortasına gelir. Esc kapatır."""

    def __init__(self, baslik):
        super().__init__()
        self.setWindowFlags(Qt.Dialog | Qt.FramelessWindowHint | Qt.WindowStaysOnTopHint)
        self.setWindowTitle("Pixel Kedi")
        dis = QVBoxLayout(self)
        dis.setContentsMargins(2 * PX, 2 * PX, 2 * PX, 2 * PX)         # pencerenin piksel çerçevesi için pay
        dis.setSpacing(0)
        self.baslik = Baslik(baslik, self.reject)
        dis.addWidget(self.baslik)
        self.govde = QVBoxLayout()
        self.govde.setContentsMargins(16, 12, 16, 14)
        self.govde.setSpacing(8)
        dis.addLayout(self.govde)

    def paintEvent(self, _):
        p = QPainter(self)
        p.fillRect(self.rect(), KONTUR)                  # kalın dış çizgi
        p.fillRect(self.rect().adjusted(PX, PX, -PX, -PX), QColor("#4d556d"))      # ışık alan iç çizgi
        p.fillRect(self.rect().adjusted(2 * PX, 2 * PX, -2 * PX, -2 * PX), ZEMIN)
        p.end()

    def showEvent(self, e):
        super().showEvent(e)
        # Çerçevesiz pencere ekranın ortasına gelir. DİKKAT: burada self.screen() KULLANILMAZ. PySide6 o
        # çağrının döndürdüğü ekran nesnesini pencereye bağlar; pencere silinince aynı ekran nesnesini tutan
        # her yer (uygulamanın kendisi dahil) "nesne silinmiş" hatası verir ve kedi donar.
        ekran = QGuiApplication.primaryScreen().availableGeometry()
        self.move(ekran.center() - self.rect().center())


class PikselOnay(QAbstractButton):
    """Piksel çizimli onay kutusu: içe çökük küçük kutu, işaretliyken içinde onay simgesi, yanında yazı."""
    KUTU = 9 * PX

    def __init__(self, metin, ikon=None):
        super().__init__()
        self._ikon = ikon                                # (pixmap, genişlik, yükseklik): işaretliyken çizilen onay
        self.setText(metin)
        self.setFont(yazi.tip())
        self.setCheckable(True)
        self.setCursor(Qt.PointingHandCursor)
        self.setFocusPolicy(Qt.NoFocus)
        self.setSizePolicy(QSizePolicy.Preferred, QSizePolicy.Fixed)

    def sizeHint(self):
        m = QFontMetrics(self.font())
        return QSize(self.KUTU + 8 + m.horizontalAdvance(self.text()) + 2, max(self.KUTU, m.height()) + 2)

    minimumSizeHint = sizeHint

    def paintEvent(self, _):
        p = QPainter(self)
        k = QRect(0, (self.height() - self.KUTU) // 2, self.KUTU, self.KUTU)
        cerceve(p, k, QColor("#12131a"), QColor("#07080c"), QColor("#2c3040"), SARI if self.underMouse() else KONTUR)
        if self.isChecked():
            if self._ikon:
                p.drawPixmap(k.left() + (k.width() - round(self._ikon[1])) // 2,
                             k.top() + (k.height() - round(self._ikon[2])) // 2, self._ikon[0])
            else:
                p.fillRect(k.adjusted(2 * PX, 2 * PX, -2 * PX, -2 * PX), YESIL)
        p.setFont(self.font())
        p.setPen(KREM)
        p.drawText(QRect(self.KUTU + 8, 0, self.width() - self.KUTU - 8, self.height()), Qt.AlignLeft | Qt.AlignVCenter,
                   self.text())
        p.end()
