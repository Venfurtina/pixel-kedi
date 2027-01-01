"""Pencereler: kedi, oyuncak, eşyalar, ışık halesi ve olta; her biri küçük, saydam, hep üstte duran
bir penceredir. (Uygulamanın kendisi, yani bunları yöneten sınıf kedi/uygulama.py içindedir.)

Çizim bilerek GPU'suz yapılır: Qt'nin yazılım (raster) çizicisi küçük bir pencereye hazır
büyütülmüş kareyi kopyalar. İçeriği değişmeyen pencere yeniden çizilmez.
"""
import math
import sys
import time

from PySide6.QtCore import QPointF, QRect, QRectF, Qt
from PySide6.QtGui import QColor, QCursor, QFontMetricsF, QImage, QPainter, QPen, QRegion
from PySide6.QtWidgets import QWidget

from . import dil, yazi
from .dunya import gorunus
from .piksel import ad_etiketi

TUVAL = (100, 96)        # kedi penceresinin boyu (sprite pikseli); üstte efektler için boşluk var
AYAK = (50, 94)          # kedinin ayak ucunun penceredeki yeri
KAYMA = (4, 16)          # 96x80'lik sprite tuvalinin pencere içindeki konumu
OY_TUVAL = 36            # oyuncak penceresi (kare)
OLTA_TUVAL = 156         # olta penceresi: ortasında imleç, çevresinde ipin sallanıp süneceği kadar yer
# ışık katmanlarının en parlak andaki opaklığı: gölge, geniş, orta, dar (bkz. Sprite._isik_katmanlari)
ISIK_OPAK = (.30, .20, .26, .42)
PUF_FPS, PUF_KARE = 14, 6
X11 = sys.platform.startswith("linux")
KIRINTI = ("#efe9da", "#bdb6a6", "#8d8678", "#5d584f")     # törpülenen yerden dökülen parçaların tonları
AD_ARASI = 60.           # kedinin adı bu kadar saniyede bir görünür...
AD_GORUNME = 10.         # ...ve bu kadar saniye kalır (fare üstüne gelince görünmez)


def isik_ciz(p, yer, katmanlar, duzey):
    """Ateşin ışığını bir çizimin üstüne bindirir. duzey: 0..8."""
    for kat, opak in zip(katmanlar, ISIK_OPAK):
        p.setOpacity(opak * duzey / 8)
        p.drawPixmap(yer, kat)
    p.setOpacity(1.)


class Katman(QWidget):
    """Çerçevesiz, saydam, hep üstte duran ve görev çubuğunda görünmeyen pencere."""

    def __init__(self, app, w, h, girdisiz=False):
        bayrak = Qt.FramelessWindowHint | Qt.WindowStaysOnTopHint | Qt.Tool | Qt.NoDropShadowWindowHint
        if X11:
            bayrak |= Qt.X11BypassWindowManagerHint
        if girdisiz:                           # fare olaylarını hiç almaz
            bayrak |= Qt.WindowTransparentForInput
        super().__init__(None, bayrak)
        self.app = app
        self.setAttribute(Qt.WA_TranslucentBackground)
        self.setAttribute(Qt.WA_NoSystemBackground)
        self.setAttribute(Qt.WA_ShowWithoutActivating)
        self.setCursor(Qt.OpenHandCursor)
        self._tuval = (w, h)
        self._yer = None
        self._imza = None
        self.boyutla()

    def boyutla(self):
        s = self.app.s
        self.setFixedSize(math.ceil(self._tuval[0] * s), math.ceil(self._tuval[1] * s))
        self._imza = None

    def tasi(self, x, y):
        """x, y: pencerenin sol üst köşesi, sprite pikseli."""
        s = self.app.s
        yer = (round(x * s), round(y * s))
        if yer != self._yer:
            self._yer = yer
            self.move(*yer)

    def ciz(self, imza, kutular=()):
        """İçerik değiştiyse yeniden çizdir. kutular: dolu bölgeler (x, y, w, h; sprite pikseli)."""
        if imza == self._imza:
            return
        self._imza = imza
        if X11:           # X11'de pencere dolu bölgelere kırpılır ki tıklamalar boş yerden alta geçsin
            s, bolge = self.app.s, QRegion()   # (Windows'ta saydam pikseller zaten tıklamayı geçirir)
            for x, y, w, h in kutular:
                bolge += QRect(int(x * s), int(y * s), math.ceil(w * s) + 1, math.ceil(h * s) + 1)
            self.setMask(bolge)
        self.update()

    def temizle(self, p):
        p.setCompositionMode(QPainter.CompositionMode_Source)
        p.fillRect(self.rect(), Qt.transparent)
        p.setCompositionMode(QPainter.CompositionMode_SourceOver)


class KediPenceresi(Katman):
    def __init__(self, app, kayit):
        """kayit: bu pencerenin çizdiği kedinin kaydı (beyni ve çizimi; bkz. uygulama.KediKaydi)."""
        self.kayit = kayit
        super().__init__(app, *TUVAL)
        self.basili = False
        self.tutuldu = False
        self._bas = (0., None)
        self._isik = (0, 0)                # ateşten aldığı ışık: (taraf, düzey)
        self._ad_bitis = 0.                # ad etiketi bu ana kadar görünür
        self._ad_sonraki = time.perf_counter() + 6.     # adın kendiliğinden bir sonraki görünme anı
        self._ad_kutu = None               # etiketin penceredeki yeri (sprite pikseli) ya da None
        self._ad_metin = ""                # etikette yazan ad (sığmıyorsa kısaltılmış)

    def ad_goster(self, sure=AD_GORUNME):
        """Kedinin adını başının üstünde bir süre gösterir (dakikada bir; bir de ad değiştirilince)."""
        self._ad_bitis = max(self._ad_bitis, time.perf_counter() + sure)
        self._imza = None

    def _ad_yazi(self):
        return yazi.tip(self.app.ekran.devicePixelRatio())      # piksel yazı tipi (kedi/yazi.py)

    @property
    def kedi(self):
        return self.kayit.kedi

    @property
    def sprite(self):
        return self.kayit.sprite

    def guncelle(self):
        k = self.kedi
        ad, i = k.kare()
        self.tasi(k.x - AYAK[0], k.y - AYAK[1])
        _, ox, oy, w, h = self.sprite.kare(ad, i, k.cizim_yonu())
        kutular = [] if k.gorunmez else [(ox + KAYMA[0], oy + KAYMA[1], w, h)]
        kutular += [self._efekt_yeri(e) for e in k.efektler]
        if k.kirinti:
            xs, ys = [AYAK[0] + p[0] for p in k.kirinti], [AYAK[1] + p[1] for p in k.kirinti]
            kutular.append((int(min(xs)) - 1, int(min(ys)) - 1, int(max(xs) - min(xs)) + 5, int(max(ys) - min(ys)) + 5))
        self._isik = (0, 0) if k.gorunmez else self.app.ates_isigi(k)
        isim = self.kayit.al("ad")
        if isim and time.perf_counter() >= self._ad_sonraki:      # her dakika bir kez ad kendiliğinden görünür
            self._ad_sonraki = time.perf_counter() + AD_ARASI
            self.ad_goster()
        self._ad_kutu = None
        if isim and not k.gorunmez and time.perf_counter() < self._ad_bitis:
            s = self.app.s
            m = QFontMetricsF(self._ad_yazi())
            isim = m.elidedText(isim, Qt.ElideRight, (TUVAL[0] - 6) * s)      # pencereye sığmayan ad kısaltılır
            gw, gh = m.horizontalAdvance(isim) / s + 5, m.height() / s + 1
            gx = min(max(AYAK[0] - gw / 2, 0), TUVAL[0] - gw)
            self._ad_kutu = (gx, max(0, oy + KAYMA[1] - gh - 2), gw, gh)
            self._ad_metin = isim
            kutular.append(self._ad_kutu)
        self.ciz((ad, i, k.cizim_yonu(), k.gorunmez, self._isik, isim if self._ad_kutu else None,
                  tuple((e[0], round(e[1]), round(e[2]), int(e[4] * 15)) for e in k.efektler),
                  tuple((round(p[0]), round(p[1])) for p in k.kirinti)), kutular)

    def _efekt_adi(self, e):
        if e[0] == "bpuf":                           # büyük puf bulutu: kare kare oynar
            return f"bpuf{min(int(e[4] * PUF_FPS), PUF_KARE - 1)}"
        return dil.efekt(e[0])

    def _efekt_yeri(self, e):
        _, w, h = self.sprite.efekt(self._efekt_adi(e))
        x = min(max(AYAK[0] + e[1] - w / 2, 0), TUVAL[0] - w)
        return round(x), round(max(AYAK[1] + e[2] - h, 0)), w, h

    def paintEvent(self, _):
        k, s = self.kedi, self.app.s
        p = QPainter(self)
        self.temizle(p)
        if not k.gorunmez:
            ad, i = k.kare()
            pm, ox, oy, _, _ = self.sprite.kare(ad, i, k.cizim_yonu())
            yer = QPointF((ox + KAYMA[0]) * s, (oy + KAYMA[1]) * s)
            p.drawPixmap(yer, pm)
            taraf, duzey = self._isik
            if duzey:                                # şöminenin ışığı: ateşe bakan kenar sıcak, öbür yan gölgeli
                isik_ciz(p, yer, self.sprite.isik(ad, i, k.cizim_yonu(), taraf), duzey)
        for dx, dy, _, _, yas, omur, ton, boy in k.kirinti:      # tırnak törpülerken dökülen parçalar
            p.setOpacity(max(0., min(1., (omur - yas) / .2)))
            p.fillRect(QRectF(round(AYAK[0] + dx) * s, round(AYAK[1] + dy) * s, boy * s, boy * s), QColor(KIRINTI[ton]))
        for e in k.efektler:
            pm, _, _ = self.sprite.efekt(self._efekt_adi(e))
            x, y, _, _ = self._efekt_yeri(e)
            p.setOpacity(1. if e[0] == "bpuf" else max(0., min(1., e[4] / .12, (e[5] - e[4]) / .45)))
            p.drawPixmap(QPointF(x * s, y * s), pm)
        if self._ad_kutu is not None:                # ad etiketi: yarı saydam zemin üstünde açık yazı
            gx, gy, gw, gh = self._ad_kutu
            p.setOpacity(1.)
            p.setRenderHint(QPainter.Antialiasing, False)
            ad_etiketi(p, QRect(round(gx * s), round(gy * s), round(gw * s), round(gh * s)), self._ad_metin, self._ad_yazi())
        p.end()

    # --- fare: basılı tutup sürükleyince enseden yakalar, tek tık miyavlatır, çift tık oyuncak atar
    def mousePressEvent(self, e):
        if e.button() == Qt.LeftButton:
            self.basili, self.tutuldu = True, False
            self._bas = (time.perf_counter(), e.globalPosition())

    def mouseMoveEvent(self, e):
        if self.basili and not self.tutuldu:
            d = e.globalPosition() - self._bas[1]
            if abs(d.x()) + abs(d.y()) > 4:
                self._tut()

    def kontrol(self, simdi):
        if self.basili and not self.tutuldu and simdi - self._bas[0] > .18:
            self._tut()

    def _tut(self):
        self.tutuldu = True
        self.setCursor(Qt.ClosedHandCursor)
        self.kedi.tut()

    def mouseReleaseEvent(self, e):
        if e.button() != Qt.LeftButton or not self.basili:
            return
        self.basili = False
        if self.tutuldu:
            self.tutuldu = False
            self.setCursor(Qt.OpenHandCursor)
            self.kedi.birak()
        else:
            self.kedi.durt()

    def tutmayi_birak(self):
        """Fare tuşunun bırakıldığı bu pencereye hiç ulaşmayabilir (kedi tutulurken pencere gizlendi ya da menü
        açıldı). O zaman kedi imlece yapışık kalırdı: tutma burada sonlandırılır (tık sayılmaz)."""
        if self.basili:
            self.basili = False
            if self.tutuldu:
                self.tutuldu = False
                self.setCursor(Qt.OpenHandCursor)
                self.kedi.birak(0., 0.)

    def hideEvent(self, e):
        self.tutmayi_birak()
        super().hideEvent(e)

    def mouseDoubleClickEvent(self, e):
        if e.button() == Qt.LeftButton:
            self.app.oyuncak_firlat()

    def contextMenuEvent(self, e):
        self.app.halka_ac(self.kedi)


class OyuncakPenceresi(Katman):
    def __init__(self, app):
        super().__init__(app, OY_TUVAL, OY_TUVAL)
        self.belir = None             # yeni fırlatılan oyuncağın çıktığı puf bulutunda geçen süre

    def guncelle(self, dt=0.):
        a = self.app
        oy, puf = a.oyuncak, a.puf
        if self.belir is not None:
            self.belir += dt
            if oy is None or self.belir * PUF_FPS >= PUF_KARE:
                self.belir = None
        if oy is None and puf is None:
            if self.isVisible():
                self.hide()
            return
        if oy is not None:
            self.tasi(oy.x - OY_TUVAL / 2, oy.y - OY_TUVAL / 2)
            if self.belir is not None:
                self.ciz((oy.tur, oy.kare(), oy.yon, int(self.belir * PUF_FPS)), [(0, 0, OY_TUVAL, OY_TUVAL)])
            else:
                self.ciz((oy.tur, oy.kare(), oy.yon), [(OY_TUVAL / 2 - 9, OY_TUVAL / 2 - 9, 18, 18)])
        else:
            self.tasi(puf[0] - OY_TUVAL / 2, puf[1] - OY_TUVAL / 2)
            self.ciz(("puf", int(puf[2] * PUF_FPS)), [(0, 0, OY_TUVAL, OY_TUVAL)])
        if not self.isVisible():
            self.show()
            self.raise_()

    def paintEvent(self, _):
        a, s = self.app, self.app.s
        p = QPainter(self)
        self.temizle(p)
        oy, puf = a.oyuncak, a.puf
        if oy is not None:
            pm, w, h = a.sprite.efekt(f"{oy.tur}{oy.kare()}", oy.tur == "fare" and oy.yon < 0)
        elif puf is not None:
            pm, w, h = a.sprite.efekt(f"puf{min(int(puf[2] * PUF_FPS), PUF_KARE - 1)}")
        else:
            p.end()
            return
        p.drawPixmap(QPointF(round(OY_TUVAL / 2 - w / 2) * s, round(OY_TUVAL / 2 - h / 2) * s), pm)
        if oy is not None and self.belir is not None:
            pm, w, h = a.sprite.efekt(f"puf{min(int(self.belir * PUF_FPS), PUF_KARE - 1)}")
            p.drawPixmap(QPointF(round(OY_TUVAL / 2 - w / 2) * s, round(OY_TUVAL / 2 - h / 2) * s), pm)
        p.end()

    def mousePressEvent(self, e):                 # oyuncağı tut...
        oy = self.app.oyuncak
        if e.button() == Qt.LeftButton and oy is not None and not oy.kedide:
            oy.tutulan = True
            self.setCursor(Qt.ClosedHandCursor)

    def mouseReleaseEvent(self, e):               # ...ve fırlat
        oy = self.app.oyuncak
        self.setCursor(Qt.OpenHandCursor)
        if e.button() == Qt.LeftButton and oy is not None and oy.tutulan:
            oy.tutulan = False
            vx, vy = self.app.kedi.imlec_v
            oy.vur(max(-900., min(900., vx)), max(-900., min(900., vy)))

    def contextMenuEvent(self, e):
        self.app.halka_ac()


class Suruklenir:
    """Yere yerleştirilen nesneler (kutu, ağaç, mama otomatı, otomatik tuvalet) için ortak davranış:
    fareyle tutup zemin boyunca sürüklenir, bırakıldığı yerde kalır ve yeri hatırlanır. Fare üstünde
    bir süre kıpırdamadan durursa köşesinde bir çarpı belirir; çarpıya tıklanınca nesne kaldırılır."""
    yer_adi = None                    # ayarlardaki adı ("kutu", "agac"...); None ise sürüklenmez
    _tut = None
    carpi = False                     # kaldırma çarpısı görünüyor mu
    _durgun = 0.
    _son_imlec = None

    def carpi_yeri(self):
        """Çarpının pencere içindeki sol üst köşesi (sprite pikseli)."""
        raise NotImplementedError

    def carpi_guncelle(self, dt):
        if self.yer_adi is None:
            return
        p = QCursor.pos()
        icinde = self.isVisible() and self._tut is None and self.geometry().contains(p)
        # Beklemeye başlamak için fare nesnenin kendisinde olmalı; çarpı çıktıktan sonra pencerenin
        # içinde kaldıkça durur (Windows'ta saydam pikseller fareyi "üstünde" saymaz, çarpıya giderken
        # boşluktan geçince kaybolmasın).
        if icinde and (self.underMouse() or self.carpi):
            e = self._son_imlec
            if self.carpi or (e is not None and abs(p.x() - e[0]) + abs(p.y() - e[1]) <= 4):
                self._durgun += dt                       # kıpırdamadan duruyor
            else:
                self._durgun, self._son_imlec = 0., (p.x(), p.y())
        else:
            self._durgun, self._son_imlec = 0., None
        gorunur = self._durgun > 1.3
        if gorunur != self.carpi:
            self.carpi = gorunur
            self._imza = None

    def carpi_ciz(self, p):
        if self.carpi:
            pm, _, _ = self.app.sprite.efekt("carpi")
            x, y = self.carpi_yeri()
            p.drawPixmap(QPointF(x * self.app.s, y * self.app.s), pm)

    def mousePressEvent(self, e):
        x = self.app.nesne_x(self.yer_adi) if self.yer_adi else None
        if e.button() != Qt.LeftButton or x is None:
            return
        if self.carpi:                                   # çarpıya tıklandıysa kaldır
            s = self.app.s
            cx, cy = self.carpi_yeri()
            if cx - 2 <= e.position().x() / s <= cx + 13 and cy - 2 <= e.position().y() / s <= cy + 13:
                self.carpi, self._durgun = False, 0.
                self.app.kaldir(self.yer_adi)
                return
        self._tut = e.globalPosition().x() / self.app.s - x
        self.setCursor(Qt.ClosedHandCursor)

    def mouseMoveEvent(self, e):
        if self._tut is not None:
            self.app.yerlestir(self.yer_adi, e.globalPosition().x() / self.app.s - self._tut)

    def mouseReleaseEvent(self, e):
        if e.button() == Qt.LeftButton and self._tut is not None:
            self._tut = None
            self.setCursor(Qt.OpenHandCursor)
            self.app.yer_kaydet()

    def contextMenuEvent(self, e):
        self.app.halka_ac()


class NesnePenceresi(Suruklenir, Katman):
    """Yerde duran bir nesne (mama kabı, karton kutu). Belirirken ve kaybolurken yerinde bir puf çıkar."""

    def __init__(self, app, al, tuval=OY_TUVAL, yer_adi=None, arkada=False):
        """al(): nesne varsa (x, y, çizim adı), yoksa None döndürür. (x, y) tabanının ortasıdır.
        arkada: kedilerin arkasında durur (mobilya)."""
        super().__init__(app, tuval, tuval)
        self.yer_adi = yer_adi
        self.arkada = arkada
        self.setCursor(Qt.OpenHandCursor if yer_adi else Qt.ArrowCursor)
        self.al, self.t = al, tuval
        self.puf = None               # kaybolma animasyonunda geçen süre
        self.belir = None             # belirme pufunda geçen süre
        self._son = None
        self._ayna = False            # çizim yatay çevrilmiş mi (sağ kenardaki çapraz görünüş)
        self._isik = (0, 0)           # şömineden aldığı ışık: (taraf, düzey)

    def mesgul(self):
        return self.puf is not None or self.belir is not None

    def carpi_yeri(self):
        _, w, h = self.app.sprite.efekt(self._son[2])
        return min(self.t - 11, round(self.t / 2 + w / 2 - 8)), max(0, self.t - h - 4)

    def guncelle(self, dt):
        n = self.al()
        self.carpi_guncelle(dt)
        if n is not None:
            if self._son is None or self.puf is not None:           # yeni belirdi: puf bulutuyla gelir
                self.belir = 0.
            elif self.belir is not None:
                self.belir += dt
                if self.belir * PUF_FPS >= PUF_KARE:
                    self.belir = None
            self._son, self.puf = n, None
            self._ayna = len(n) > 3 and bool(n[3])
            self._isik = (0, 0) if self.yer_adi == "somine" else self.app.esya_isigi(n[0])
            if self.carpi or self.belir is not None:
                kutular = [(0, 0, self.t, self.t)]
            else:                                    # yalnızca çizimin kendisi tıklamayı tutar
                _, w, h = self.app.sprite.efekt(n[2])
                kutular = [(round(self.t / 2 - w / 2), self.t - h, w, h)]
            self.ciz((n[2], self._ayna, self.carpi, self._isik,
                      None if self.belir is None else int(self.belir * PUF_FPS)), kutular)
        elif self._son is not None:
            self.belir = None
            self.puf = 0. if self.puf is None else self.puf + dt
            if self.puf * PUF_FPS >= PUF_KARE:
                self._son = self.puf = None
            else:
                self.ciz(("puf", int(self.puf * PUF_FPS)), [(0, 0, self.t, self.t)])
        if self._son is None:
            if self.isVisible():
                self.hide()
            return
        self.tasi(self._son[0] - self.t / 2, self._son[1] - self.t)
        if not self.isVisible():
            self.show()
            if self.arkada:
                self.app.kedileri_one_al()
            else:
                self.raise_()

    def paintEvent(self, _):
        a, s = self.app, self.app.s
        p = QPainter(self)
        self.temizle(p)

        def koy(ad, isik=(0, 0), ayna=False):
            pm, w, h = a.sprite.efekt(ad, ayna)
            yer = QPointF(round(self.t / 2 - w / 2) * s, (self.t - h) * s)
            p.drawPixmap(yer, pm)
            if isik[1]:                              # şömineye yakınsa ateşe bakan kenarı aydınlanır
                isik_ciz(p, yer, a.sprite.efekt_isik(ad, isik[0], ayna), isik[1])

        if self._son is not None:
            if self.puf is None:
                koy(self._son[2], self._isik, self._ayna)
                self.carpi_ciz(p)
            sure = self.puf if self.puf is not None else self.belir
            if sure is not None:
                koy(f"puf{min(int(sure * PUF_FPS), PUF_KARE - 1)}")
        p.end()


class KumPenceresi(Katman):
    """Kedi kumu, içindeki kaka ve yanındaki çöp kutusu. Kakaya tıklanınca çöpe uçar ve XP kazanılır."""
    G, Y = 86, 48
    UCUS = .55                                   # kakanın çöpe uçma süresi (saniye)

    def __init__(self, app):
        super().__init__(app, self.G, self.Y)
        self.setCursor(Qt.ArrowCursor)
        self.ucus = None                         # 0..1: kaka havada
        self.xp = None                           # "+15 XP" yazısının yaşı
        self._son = None                         # (x, y, ayna, durum)

    def mesgul(self):
        return self.ucus is not None or self.xp is not None

    def guncelle(self, dt):
        a = self.app
        k, d = a.kedi.kum, a.dunya
        if self.ucus is not None:
            self.ucus += dt / self.UCUS
            if self.ucus >= 1:                   # çöpe girdi
                self.ucus = None
                a.kedi.kaka_temizle()
        if self.xp is not None:
            self.xp += dt
            if self.xp > 1.5:
                self.xp = None
        if k is not None:
            self._son = (k["x"], k["y"], k["x"] > (d.sol + d.sag) / 2, k["durum"])
        elif self.mesgul() and self._son is not None:
            self._son = self._son[:3] + ("temiz",)
        else:
            self._son = None
        if self._son is None or a._gizli:
            if self.isVisible():
                self.hide()
            return
        x, y, ayna, durum = self._son
        self.setCursor(Qt.PointingHandCursor if durum == "kaka" and self.ucus is None else Qt.ArrowCursor)
        self.tasi(x - (self.G - 24 if ayna else 24), y - self.Y)
        self.ciz((durum, None if self.ucus is None else round(self.ucus, 2), None if self.xp is None else round(self.xp, 2)),
                 [(0, 0, self.G, self.Y)])
        if not self.isVisible():
            self.show()
            self.raise_()

    def _yerler(self):
        """(kumun ortası, çöpün ortası) — pencere içinde, sprite pikseli. Çöp her zaman ekranın iç tarafındadır."""
        ayna = self._son[2]
        return (self.G - 24, 16) if ayna else (24, self.G - 16)

    def paintEvent(self, _):
        a, s = self.app, self.app.s
        p = QPainter(self)
        self.temizle(p)
        if self._son is not None:
            durum = self._son[3]
            kx, cx = self._yerler()

            def koy(ad, x, alt, opak=1.):
                pm, w, h = a.sprite.efekt(ad)
                p.setOpacity(opak)
                p.drawPixmap(QPointF(round(x - w / 2) * s, round(alt - h) * s), pm)
                p.setOpacity(1.)

            if durum != "bos" or self.mesgul():                     # çöp kutusu kaka olunca belirir
                koy("cop_acik" if self.ucus is not None else "cop", cx, self.Y)
            koy("kum", kx, self.Y)
            if self.ucus is not None:                               # kaka yay çizerek çöpe uçar
                u = self.ucus
                koy("kaka", kx + (cx - kx) * u, self.Y - 13 - (9 * u) - math.sin(u * math.pi) * 16)
            elif durum == "kaka":
                koy("kaka", kx, self.Y - 13)
            if self.xp is not None:
                koy(f"xp{a.son_xp}", min(max(cx, 16), self.G - 16), self.Y - 24 - self.xp * 9,
                    max(0., min(1., self.xp / .15, (1.5 - self.xp) / .5)))
        p.end()

    def mousePressEvent(self, e):
        if (e.button() == Qt.LeftButton and self._son is not None and self._son[3] == "kaka"
                and self.ucus is None):
            self.ucus = 0.

    def contextMenuEvent(self, e):
        self.app.halka_ac()


class AgacPenceresi(Suruklenir, Katman):
    """Kedi ağacı: kedinin arkasında durur; rafları dünyaya basılabilir yer olarak eklenir.
    Sürüklenip zemin boyunca istenen yere yerleştirilebilir."""
    yer_adi = "agac"
    _isik = (0, 0)

    def __init__(self, app):
        super().__init__(app, 76, 104)
        self.setCursor(Qt.OpenHandCursor)
        self.belir = None             # belirme pufunda geçen süre

    def mesgul(self):
        return self.belir is not None

    def carpi_yeri(self):
        return 63, 3

    def guncelle(self, dt=0.):
        a = self.app
        self.carpi_guncelle(dt)
        if a.agac_x is None or a._gizli:
            if self.isVisible():
                self.hide()
            return
        if not self.isVisible():
            self.belir = 0.                       # puf bulutuyla belirir
        elif self.belir is not None:
            self.belir += dt
            if self.belir * PUF_FPS >= PUF_KARE:
                self.belir = None
        self.tasi(a.agac_x - 38, a.dunya.alt - 102)
        self._isik = a.esya_isigi(a.agac_x)
        self.ciz(("agac", self.carpi, self._isik, None if self.belir is None else int(self.belir * PUF_FPS)),
                 [(0, 0, 76, 104)])
        if not self.isVisible():
            self.show()
            a.kedileri_one_al()                   # kediler ağacın önünde dursun

    def paintEvent(self, _):
        a, s = self.app, self.app.s
        p = QPainter(self)
        self.temizle(p)
        pm, _, _ = a.sprite.efekt("agac")
        p.drawPixmap(QPointF(s, s), pm)
        if self._isik[1]:
            isik_ciz(p, QPointF(s, s), a.sprite.efekt_isik("agac", self._isik[0]), self._isik[1])
        self.carpi_ciz(p)
        if self.belir is not None:
            pm, w, h = a.sprite.efekt(f"bpuf{min(int(self.belir * PUF_FPS), PUF_KARE - 1)}")
            p.drawPixmap(QPointF(round(38 - w / 2) * s, (103 - h) * s), pm)
        p.end()


class IsikPenceresi(Katman):
    """Şöminenin çevresine yaydığı sıcak ışık: alevle birlikte titreşen yarı saydam bir hale.
    Fare olaylarını hiç almaz; altındaki her şeye olduğu gibi tıklanır."""
    W, H = 230, 100

    def __init__(self, app):
        super().__init__(app, self.W, self.H, girdisiz=True)
        self._hazir = {}
        self._duzey = 8

    def _hale(self, duzey):
        sp = self.app.sprite
        a = (duzey, sp.k, sp.dpr)
        if a not in self._hazir:                     # küçük çizilip büyütülür: iri piksellerle basamaklı ışık
            r = QImage(self.W, self.H, QImage.Format_ARGB32_Premultiplied)
            r.fill(Qt.transparent)
            p = QPainter(r)
            p.setPen(Qt.NoPen)
            buyume = .88 + .12 * duzey / 8
            cx, cy = self.W / 2, self.H - 15.
            for yari, alfa in ((110, 6), (90, 8), (70, 11), (52, 14), (36, 17), (22, 20)):
                p.setBrush(QColor(255, 168, 70, alfa))
                p.drawEllipse(QPointF(cx, cy), yari * buyume, yari * buyume * .66)
            for yari, alfa in ((96, 10), (60, 14)):  # yere vuran ışık
                p.setBrush(QColor(255, 196, 104, alfa))
                p.drawEllipse(QPointF(cx, self.H - 1.), yari * buyume, 4.5)
            p.end()
            self._hazir[a] = sp._buyut(r)
        return self._hazir[a]

    def guncelle(self):
        a = self.app
        x = a.yerler.get("somine")
        if x is None or a._gizli or not a.sw.isVisible() or a.sw.mesgul():
            if self.isVisible():
                self.hide()
            return
        d = a.dunya
        kay = {"sol": 3, "orta": 0, "sag": -3, "sol_kenar": 12, "sag_kenar": -12}[gorunus(x, d.sol, d.sag)]  # ocağın ağzı
        self.tasi(x + kay - self.W / 2, d.alt - self.H)
        self._duzey = round(a.ates * 8)
        self.ciz(("hale", self._duzey), [(0, 0, self.W, self.H)])
        if not self.isVisible():
            self.show()
            a.sw.raise_()                            # şömine halenin önünde,
            a.kedileri_one_al()                      # kediler de hepsinin önünde

    def paintEvent(self, _):
        p = QPainter(self)
        self.temizle(p)
        p.drawPixmap(0, 0, self._hale(self._duzey))
        p.end()


class OltaPenceresi(Katman):
    """Tüylü olta: imleçten sarkan ip ve tüy. Tıklamaları hiç tutmaz, alttaki pencereye geçirir."""

    def __init__(self, app):
        super().__init__(app, OLTA_TUVAL, OLTA_TUVAL, girdisiz=True)
        self._kose = (0., 0.)
        self._sayac = 0

    def guncelle(self):
        ol = self.app.olta
        if ol is None:
            if self.isVisible():
                self.hide()
            return
        self._kose = (ol.p[0][0] - OLTA_TUVAL / 2, ol.p[0][1] - OLTA_TUVAL / 2)
        self.tasi(*self._kose)
        self._sayac += 1                          # ip her adımda kıpırdar: her adımda çiz
        self.ciz(self._sayac, [(0, 0, OLTA_TUVAL, OLTA_TUVAL)])
        if not self.isVisible():
            self.show()
            self.raise_()

    def paintEvent(self, _):
        a, s = self.app, self.app.s
        p = QPainter(self)
        self.temizle(p)
        ol = a.olta
        if ol is not None:
            ox, oy = self._kose
            m = OLTA_TUVAL / 2
            for renk, kalin in (("#3a2a1c", 4), ("#b5803f", 2)):         # sap: imleç oltanın ucudur
                p.setPen(QPen(QColor(renk), kalin * s, Qt.SolidLine, Qt.RoundCap))
                p.drawLine(QPointF(m * s, m * s), QPointF((m + 10) * s, (m + 15) * s))
            ip = [QPointF((x - ox) * s, (y - oy) * s) for x, y in ol.p]
            for renk, kalin in (("#2a2636", 2.2), ("#f4ead8", 1)):       # ip
                p.setPen(QPen(QColor(renk), kalin * s, Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin))
                p.drawPolyline(ip)
            pm, w, h = a.sprite.efekt(f"tuy{ol.kare()}")
            p.drawPixmap(QPointF(round(ol.x - ox - w / 2) * s, round(ol.y - oy - h / 2) * s), pm)
        p.end()
