"""Kediye sağ tıklayınca açılan halka menü.

Yuvarlak düğmeler kedinin çevresine dizilir; üzerine gelinen düğmenin ne olduğu ve o anki
durumu ortada yazar. Oyuncak, kedi ve ayarlar düğmeleri ikinci bir halka açar; ortaya
tıklamak bir geri götürür (ana halkadaysa kapatır).
"""
import math

from PySide6.QtCore import QTimer, QPointF, QRect, QRectF, Qt
from PySide6.QtGui import QColor, QPainter, QPen
from PySide6.QtWidgets import QWidget

from . import acilis, ayarlar, dil, guncelle, magaza, yazi
from .oyuncak import TURLER as OYUNCAKLAR

CAP = 304           # pencerenin kenarı (mantıksal piksel)
YARICAP = 102       # düğmelerin dizildiği çemberin yarıçapı
DUGME = 29          # düğme yarıçapı
ORTA = 56           # ortadaki yazı alanının yarıçapı
GIZLI = "???"       # açılmamış ögelerin adı gösterilmez: yalnızca gölgeleri ve gereken XP görünür
UST = {"oyuncak": "ana", "magaza": "ana", "magaza2": "ana", "magaza3": "ana", "ayarlar": "ana",
       "dil": "ayarlar"}                                                   # geri gidilecek halka
MAGAZA = ("magaza", "magaza2", "magaza3")                                  # mağazanın sayfaları
IKON = {"yumak": ("yumak0", 2), "top": ("top0", 2), "fare": ("fare0", 2),               # (çizim, büyütme katı)
        "olta": ("tuy0", 1), "kutu": ("kutu", 1), "agac": ("ik_agac", 2),
        "otomat": ("otomat", 1), "oto_kum": ("oto_kum", 1), "cimen": ("cimen", 1),
        "yastik": ("yastik", 1), "hali": ("ik_hali", 1), "koltuk": ("ik_koltuk", 1), "somine": ("ik_somine", 1)}


ACIK_KALMA_MS = 25000        # menü bu kadar süre dokunulmazsa kendiliğinden kapanır


class HalkaMenu(QWidget):
    def __init__(self, app):
        super().__init__(None, Qt.Popup | Qt.FramelessWindowHint | Qt.NoDropShadowWindowHint)
        self.app = app
        self.setAttribute(Qt.WA_TranslucentBackground)
        self.setMouseTracking(True)
        self.setFixedSize(CAP, CAP)
        self.duzey = "ana"
        self.ogeler = []
        self.uzerinde = None          # düğme sırası, "orta" ya da None
        # Menü açıkken kediler olduğu yerde bekler. Menü açık unutulursa kedi donmuş gibi görünürdü: bir süre
        # dokunulmazsa kendiliğinden kapanır (üstünde fare gezdikçe süre yenilenir).
        self._bosta = QTimer(self)
        self._bosta.setSingleShot(True)
        self._bosta.timeout.connect(self.hide)

    def ac(self, merkez):
        """merkez: halkanın ortalanacağı ekran noktası (QPoint)."""
        self.duzey, self.uzerinde = "ana", None
        self._doldur()
        self._bosta.start(ACIK_KALMA_MS)
        g = self.app.ekran.availableGeometry()
        x = min(max(merkez.x() - CAP // 2, g.x()), g.x() + g.width() - CAP)
        y = min(max(merkez.y() - CAP // 2, g.y()), g.y() + g.height() - CAP)
        self.move(x, y)
        self.show()
        self.raise_()

    # ------------------------------------------------------------ içerik
    def _doldur(self):
        a, T = self.app, dil.t
        s, ay = a.sprite, a.ayar

        def acik(v):
            return T("acik") if v else T("kapali")

        xp = f"XP {ay['xp']}"
        kedi = a.menu_kedisi                    # menü hangi kediye sağ tıklanarak açıldıysa onun
        avatar = a.menu_kaydi.avatar()
        if self.duzey == "ana":
            self.ogeler = [
                dict(ikon=s.ikon(f"{ay['oyuncak']}0"), ad=T("oyuncak"), durum=T(ay["oyuncak"]), alt="oyuncak"),
                dict(ikon=s.kafa_ikonu(avatar), ad=T("avatar"), durum=a.menu_kaydi.al("ad") or T("avatar_baslik"),
                     kapat=True, eylem=a.avatar_ac),
                dict(ikon=s.ikon("mama0", 1), ad=T("mama_ver"), durum=T("ac") if a.kedi.ac_mi() else T("tok"),
                     eylem=a.mama_ver, kapat=True),
                dict(ikon=s.ikon("ik_magaza"), ad=T("magaza"), durum=xp, alt="magaza"),
                dict(ikon=s.ikon("ik_uyku"), ad=T("uyandir") if kedi.uyuyor else T("uyut"),
                     eylem=a.uyut_uyandir, kapat=True),
                dict(ikon=s.ikon("ik_ayar"), ad=T("ayarlar"), alt="ayarlar"),
                dict(ikon=s.ikon("ik_cikis"), ad=T("cikis"), eylem=a.cik, kapat=True),
            ]
        elif self.duzey == "ayarlar":
            self.ogeler = [
                dict(ikon=s.ikon("ik_av"), ad=T("kovala"), durum=acik(ay["kovala"]), acik=ay["kovala"],
                     eylem=lambda: a.ayarla("kovala", not ay["kovala"])),
                dict(ikon=s.ikon("ik_ses"), ad=T("ses"), durum=acik(ay["ses"]), acik=ay["ses"],
                     eylem=lambda: a.ses_ayarla(not ay["ses"])),
                dict(ikon=s.ikon("ik_boyut"), ad=T("boyut"), durum=T("buyuk") if ay["olcek"] == 2 else T("kucuk"),
                     eylem=lambda: a.olcek_sec(1 if ay["olcek"] == 2 else 2), kapat=True),
                dict(ikon=s.ikon("ik_dil"), ad=T("dil"), durum=dil.DILLER[dil.secili()], alt="dil"),
                dict(ikon=s.ikon("ik_tamekran"), ad=T("tam_ekran"), durum=acik(ay["tam_ekran_gizle"]),
                     acik=ay["tam_ekran_gizle"],
                     eylem=lambda: a.ayarla("tam_ekran_gizle", not ay["tam_ekran_gizle"])),
            ]
            kip = ay["guncelleme"]                    # güncelleme kipi: tıkladıkça sıradakine geçer
            sonraki = guncelle.KIPLER[(guncelle.KIPLER.index(kip) + 1) % len(guncelle.KIPLER)]
            self.ogeler.append(dict(ikon=s.ikon("ik_guncelle"), ad=T("guncelleme"), durum=T("guncelleme_" + kip),
                                    acik=kip != "kapali", eylem=lambda: a.guncelleme_kipi(sonraki)))
            if acilis.destekli():
                ac = acilis.acik()
                self.ogeler.append(dict(ikon=s.ikon("ik_acilis"), ad=T("acilis"), durum=acik(ac), acik=ac,
                                        eylem=lambda: a.acilis_ayarla(not ac)))
        elif self.duzey == "oyuncak":      # açılmamış ögeler yalnızca gölge olarak görünür; tıklayınca mağazaya gider
            def oge(ad, eylem, secili=False, durum=None):
                cizim, kat = IKON[ad]
                if magaza.acik_mi(ay, ad):
                    return dict(ikon=s.ikon(cizim, kat), ad=T(ad), durum=durum, secili=secili, eylem=eylem, kapat=True)
                return dict(ikon=s.ikon(cizim, kat, True), kilit=True, ad=GIZLI,     # ne olduğu açılana kadar sır
                            durum=f"{T('kilitli')} · {magaza.FIYAT[ad]} XP", alt="magaza")

            self.ogeler = [oge(k, lambda k=k: (a.ayarla("oyuncak", k), a.oyuncak_firlat()), k == ay["oyuncak"])
                           for k in OYUNCAKLAR]
            self.ogeler += [oge("olta", a.olta_ac_kapa, a.olta is not None, acik(a.olta is not None)),
                            oge("kutu", a.kutu_ac_kapa, ay["kutu"], acik(ay["kutu"])),
                            oge("agac", a.agac_ac_kapa, ay["agac"], acik(ay["agac"]))]
        elif self.duzey in MAGAZA:
            sayfa = MAGAZA.index(self.duzey)
            sonraki = (sayfa + 1) % len(MAGAZA)
            self.ogeler = []
            for ad in magaza.SAYFALAR[sayfa]:
                fiyat = magaza.FIYAT[ad]

                def ikon(siluet=False, ad=ad):
                    if ad == "kedi2":                   # ikinci kedinin simgesi kendi kafası
                        return s.kafa_ikonu(tuple(ay[k + "2"] for k in ayarlar.AVATAR), 2, siluet)
                    return s.ikon(*IKON[ad], siluet)

                if magaza.acik_mi(ay, ad):              # açık öge: tıklayınca masaüstünde puf diye belirir
                    o = dict(ikon=ikon(), ad=T(ad), secili=True, kapat=True, eylem=lambda ad=ad: a.oge_getir(ad),
                             durum=T("gonder") if ad == "kedi2" and ay["kedi2"] else T("getir"))
                elif magaza.acilabilir(ay, ad):         # yeterli XP var: tıklayınca açılır
                    o = dict(ikon=ikon(True), kilit=True, hazir=True, ad=GIZLI,
                             durum=T("ac_tikla").format(n=fiyat), eylem=lambda ad=ad: a.magaza_ac(ad))
                else:
                    o = dict(ikon=ikon(True), kilit=True, ad=GIZLI,
                             durum=f"{T('xp_gerekli').format(n=fiyat)} ({xp})")
                self.ogeler.append(o)
            self.ogeler.append(dict(ikon=s.ikon("ik_sayfa"), ad=T("sayfa"), durum=T(f"sayfa{sonraki + 1}"),
                                    alt=MAGAZA[sonraki]))                         # sıradaki sayfaya geçiş oku
        elif self.duzey == "dil":
            self.ogeler = [dict(yazi=k.upper(), ad=ad, secili=(k == dil.secili()), geri=True,
                                eylem=lambda k=k: a.dil_sec(k))
                           for k, ad in dil.DILLER.items()]

    def _yer(self, i):
        aci = -math.pi / 2 + i * math.tau / len(self.ogeler)
        return CAP / 2 + YARICAP * math.cos(aci), CAP / 2 + YARICAP * math.sin(aci)

    def _hangi(self, p):
        for i in range(len(self.ogeler)):
            x, y = self._yer(i)
            if math.hypot(p.x() - x, p.y() - y) <= DUGME + 4:
                return i
        uz = math.hypot(p.x() - CAP / 2, p.y() - CAP / 2)
        return "orta" if uz <= ORTA else None if uz <= CAP / 2 else "dis"

    # ------------------------------------------------------------ fare ve klavye
    def mouseMoveEvent(self, e):
        h = self._hangi(e.position())
        h = None if h == "dis" else h
        if h != self.uzerinde:
            self.uzerinde = h
            self.update()
        self._bosta.start(ACIK_KALMA_MS)                 # (üstünde fare geziyor: açık kalsın)

    def leaveEvent(self, _):
        if self.uzerinde is not None:
            self.uzerinde = None
            self.update()

    def mousePressEvent(self, e):
        if e.button() != Qt.LeftButton:          # sağ tık menüyü kapatır
            self.hide()

    def mouseReleaseEvent(self, e):
        # Yalnızca sol tık seçer. (Menüyü açan sağ tıkın bırakılması bazı sistemlerde
        # buraya düşer; onu yok sayıyoruz.)
        if e.button() != Qt.LeftButton:
            return
        h = self._hangi(e.position())
        if h == "dis":
            self.hide()
        elif h == "orta":
            if self.duzey == "ana":
                self.hide()
            else:
                self.duzey = UST[self.duzey]
                self._doldur()
                self.update()
        elif h is not None:
            self._tikla(self.ogeler[h])

    def keyPressEvent(self, e):
        if e.key() == Qt.Key_Escape:
            self.hide()

    def _tikla(self, o):
        if o.get("alt"):
            self.duzey, self.uzerinde = o["alt"], None
            self._doldur()
            self.update()
            return
        if "eylem" not in o:                 # yalnızca bilgi veren öge (zaten açık / XP yetmiyor)
            return
        if o.get("kapat"):
            self.hide()
        o["eylem"]()
        if not o.get("kapat"):
            if o.get("geri"):
                self.duzey = UST[self.duzey]
            self._doldur()
            self.update()

    # ------------------------------------------------------------ çizim
    @staticmethod
    def orta_kutu(ust):
        """Ortadaki yazı alanı: üstte ögenin adı (en çok iki satır), altta durumu (en çok iki satır)."""
        c = CAP // 2
        return QRect(c - ORTA + 5, c - 36, 2 * ORTA - 10, 37) if ust else QRect(c - ORTA + 5, c + 5, 2 * ORTA - 10, 37)

    def paintEvent(self, _):
        T = dil.t
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        c = CAP / 2
        p.setPen(QPen(QColor(255, 255, 255, 46), 1.5))
        p.setBrush(QColor(24, 26, 36, 218))
        p.drawEllipse(QPointF(c, c), c - 2, c - 2)
        p.setPen(Qt.NoPen)
        p.setBrush(QColor(58, 64, 84, 240) if self.uzerinde == "orta" else QColor(40, 44, 58, 240))
        p.drawEllipse(QPointF(c, c), ORTA, ORTA)
        p.setFont(yazi.tip(self.devicePixelRatioF()))       # piksel yazı tipi: tek boy, vurgu renkle verilir
        for i, o in enumerate(self.ogeler):
            x, y = self._yer(i)
            uz = i == self.uzerinde
            isaretli = bool(o.get("acik") or o.get("secili"))
            hazir = bool(o.get("hazir"))            # mağazada açılmayı bekleyen öge sarı çerçeveyle parlar
            kenar = (QColor("#ffd84a") if (uz or hazir) else QColor("#8ad06a") if isaretli
                     else QColor(255, 255, 255, 56))
            cizgi = QPen(kenar, 2.6 if (uz or isaretli or hazir) else 1.2)
            p.setPen(Qt.NoPen)
            p.setBrush(QColor(78, 86, 110) if uz else QColor(47, 52, 68))
            r = DUGME + (3 if uz else 0)
            p.drawEllipse(QPointF(x, y), r, r)
            p.setOpacity(.35 if o.get("acik") is False else 1.)       # kapalı ayar soluk görünür
            if o.get("ikon") is not None:
                pm, w, h = o["ikon"]
                p.drawPixmap(QPointF(round(x - w / 2), round(y - h / 2)), pm)
            else:
                p.setPen(QColor("#f4ead8"))
                p.drawText(QRectF(x - r, y - r, 2 * r, 2 * r), Qt.AlignCenter, o["yazi"])
            p.setOpacity(1.)
            if o.get("kilit"):                   # kilitli: gölgenin köşesinde küçük bir kilit
                pm, w, h = self.app.sprite.ikon("ik_kilit", 2)
                p.drawPixmap(QPointF(round(x + r * .32), round(y + r * .2)), pm)
            p.setPen(cizgi)                      # çerçeve simgenin üstünde kalsın
            p.setBrush(Qt.NoBrush)
            p.drawEllipse(QPointF(x, y), r, r)
        # ortadaki açıklama
        if isinstance(self.uzerinde, int) and self.uzerinde < len(self.ogeler):
            o = self.ogeler[self.uzerinde]
            ust, alt = o["ad"], o.get("durum") or ""
        elif self.duzey in MAGAZA:
            ust, alt = T(f"sayfa{MAGAZA.index(self.duzey) + 1}"), f"XP {self.app.ayar['xp']}"
        elif self.duzey != "ana":
            ust, alt = T(self.duzey), "‹ " + T("geri")
        else:                                   # kedinin adı varsa ortada o yazar
            ust, alt = self.app.menu_kaydi.al("ad") or "Pixel Kedi", f"XP {self.app.ayar['xp']}"
        p.setPen(QColor("#ffffff"))
        p.drawText(self.orta_kutu(True), Qt.AlignHCenter | Qt.AlignBottom | Qt.TextWordWrap, ust)
        p.setPen(QColor("#ffd84a") if alt and (isinstance(self.uzerinde, int) or alt.startswith("XP "))
                 else QColor(200, 206, 220))
        p.drawText(self.orta_kutu(False), Qt.AlignHCenter | Qt.AlignTop | Qt.TextWordWrap, alt)
        p.end()
