"""Avatar düzenleyici: kedinin adını ve görünüşünü (renk, yaş, göz, kuyruk, kulak) seçtiren pencere.

İlk açılışta bir kez kendiliğinden açılır; sonra kedinin halka menüsündeki "Avatar" düğmesinden ya da
saatin yanındaki simgenin menüsünden açılır.

Kedi ortada durur; altında her özelliğin bir satırı vardır: ‹ seçenek ›. Seçenekler yalnızca sol ve
sağ oklarla (düğmeler ya da klavye) değişir, değiştikçe ortadaki kedi de değişir. Klavyede ↑ ↓ özelliği
seçer, ← → seçeneğini değiştirir.

Pencere uygulamanın piksel görünüşüne uyar (kedi/piksel.py); yazılar piksel yazı tipiyledir (kedi/yazi.py)."""
from PySide6.QtCore import QRect, Qt, QTimer
from PySide6.QtGui import QColor, QFontMetrics, QPainter
from PySide6.QtWidgets import QGridLayout, QHBoxLayout, QLineEdit, QSizePolicy, QWidget

from . import ayarlar, dil, yazi
from .piksel import KONTUR, KREM, PX, SARI, SOLUK, PikselDugme, PikselPencere, cerceve
from .piksel import etiket as yazi_etiketi
from .sprite import Sprite, renkler

BUYUTME = 3              # önizlemede bir sprite pikseli kaç mantıksal piksel
UST_KES = 17             # önizlemede tuvalin üstünden atılan boş satırlar (sprite pikseli)
# etkin özelliğe göre önizlemedeki duruş: ilgili yer iyi görünsün (göz ve kulak için oturur, kuyruk için yürür)
DURUS = {"goz": "otur", "kulak": "otur", "kuyruk": "yuru"}

class AdGirdisi(QWidget):
    """Ad kutusu: içe çökük piksel çerçeve; içine yazılırken çerçevesi sarıya döner."""

    def __init__(self, metin, ipucu, odaklandi):
        super().__init__()
        self._odaklandi = odaklandi
        self.girdi = QLineEdit(metin)
        self.girdi.setMaxLength(ayarlar.AD_UZUNLUK)
        self.girdi.setPlaceholderText(ipucu)
        self.girdi.setFont(yazi.tip())
        self.girdi.setFrame(False)
        self.girdi.setStyleSheet("QLineEdit { background: transparent; color: #ffffff; border: none;"
                                 " selection-background-color: #4f9a45; selection-color: #ffffff; }")
        self.girdi.installEventFilter(self)
        d = QHBoxLayout(self)
        d.setContentsMargins(4 * PX + 2, 3 * PX + 1, 4 * PX, 3 * PX)
        d.addWidget(self.girdi)

    def eventFilter(self, nesne, olay):
        if olay.type() in (olay.Type.FocusIn, olay.Type.FocusOut):
            self.update()
            if olay.type() == olay.Type.FocusIn:
                self._odaklandi()
        return False

    def paintEvent(self, _):
        p = QPainter(self)
        cerceve(p, self.rect(), QColor("#12131a"), QColor("#07080c"), QColor("#2c3040"),
                SARI if self.girdi.hasFocus() else KONTUR)
        p.end()


class DegerKutusu(QWidget):
    """Bir özelliğin o an seçili seçeneği: içe çökük kutu, ortasında adı, altında kaçıncı seçenek olduğunu
    gösteren noktalar. Satır etkinken çerçevesi sarıdır."""

    def __init__(self, tiklandi):
        super().__init__()
        self.metin, self.sayi, self.sira, self.etkin, self.ikon = "", 1, 0, False, None
        self._tiklandi = tiklandi
        self.setFont(yazi.tip())
        self.setMinimumWidth(206)
        self.setFixedHeight(34)

    def goster(self, metin, sira, sayi, ikon=None):
        self.metin, self.sira, self.sayi, self.ikon = metin, sira, sayi, ikon
        self.update()

    def mousePressEvent(self, _):
        self._tiklandi()

    def paintEvent(self, _):
        p = QPainter(self)
        r = self.rect()
        cerceve(p, r, QColor("#12131a"), QColor("#07080c"), QColor("#2c3040"), SARI if self.etkin else KONTUR)
        p.setFont(self.font())
        m = QFontMetrics(self.font())
        yw = m.horizontalAdvance(self.metin)
        iw, ih = (round(self.ikon[1]), round(self.ikon[2])) if self.ikon else (0, 0)
        sol = r.left() + (r.width() - yw - iw - (6 if iw else 0)) // 2
        if self.ikon:
            p.drawPixmap(sol, r.top() + (r.height() - ih) // 2 - 1, self.ikon[0])
        p.setPen(QColor("#ffffff") if self.etkin else KREM)
        p.drawText(QRect(sol + iw + (6 if iw else 0), r.top() + 2 * PX, yw + 2, r.height() - 6 * PX),
                   Qt.AlignLeft | Qt.AlignVCenter, self.metin)
        nokta, ara = 2 * PX, 2 * PX                      # kaçıncı seçenek: küçük kareler
        x = r.left() + (r.width() - self.sayi * nokta - (self.sayi - 1) * ara) // 2
        for i in range(self.sayi):
            p.fillRect(QRect(x + i * (nokta + ara), r.bottom() - 3 * PX - 1, nokta, PX),
                       SARI if i == self.sira else QColor("#3d4358"))
        p.end()


class Onizleme(QWidget):
    """Kedinin canlı önizlemesi: pencerenin ortasında, duvarın önünde zeminde durur; adı başının üstünde.
    durus: "otur", "yuru" ya da None (bir süre oturur, bir süre yürür)."""

    def __init__(self):
        super().__init__()
        self.sprite, self.ad, self.durus, self._kare = None, "", None, 0
        self.setMinimumWidth(96 * BUYUTME + 4 * PX)
        self.setFixedHeight((80 - UST_KES + 4) * BUYUTME + 4 * PX)

    def goster(self, sprite, ad, durus):
        if durus != self.durus:
            self._kare = 0
        self.sprite, self.ad, self.durus = sprite, ad, durus
        self.update()

    def ilerle(self):
        self._kare += 1
        self.update()

    def paintEvent(self, _):
        p = QPainter(self)
        r = self.rect()
        cerceve(p, r, QColor("#7f96a8"), QColor("#566a7a"), QColor("#a9bccb"))
        ic = r.adjusted(2 * PX, 2 * PX, -2 * PX, -2 * PX)
        if self.sprite is None:
            return
        s = self.sprite
        b = s.k / s.dpr                                    # bir sprite pikseli kaç mantıksal piksel
        zemin = ic.top() + round((s.meta["zemin"] - UST_KES) * b)
        p.fillRect(QRect(ic.left(), zemin, ic.width(), ic.bottom() - zemin + 1), QColor("#5d7183"))
        p.fillRect(QRect(ic.left(), zemin, ic.width(), PX), QColor("#93a8b8"))      # zeminin ışık alan kenarı
        for i, x in enumerate(range(ic.left() + 10, ic.right() - 8, 46)):           # zemin taşlarının derzleri
            p.fillRect(QRect(x + (14 if i % 2 else 0), zemin + PX + 3, 3 * PX, PX), QColor("#4f6274"))
        tur = self._kare % 44
        anim = self.durus or ("otur" if tur < 28 else "yuru")
        kareler = s.meta["anim"][anim]["kareler"]
        pm, ox, oy, w, h = s.kare(anim, self._kare % len(kareler), 1)
        x0 = ic.left() + (ic.width() - 96 * b) / 2
        p.setClipRect(ic)
        p.drawPixmap(round(x0 + ox * b), round(ic.top() + (oy - UST_KES) * b), pm)
        if self.ad:                                        # ad etiketi: uygulamadaki görünüşüyle
            f = yazi.tip()
            m = QFontMetrics(f)
            gw, gh = m.horizontalAdvance(self.ad) + 10, m.height() + 2
            gx = round(min(max(x0 + (ox + w / 2) * b - gw / 2, ic.left() + 2), ic.right() - gw - 1))
            gy = max(ic.top() + 2, round(ic.top() + (oy - UST_KES) * b) - gh - 3)
            kutu_ = QRect(gx, gy, gw, gh)
            p.fillRect(kutu_, QColor(28, 24, 36, 235))
            p.setPen(QColor(120, 110, 140))
            p.drawRect(kutu_.adjusted(0, 0, -1, -1))
            p.setFont(f)
            p.setPen(QColor("#fff6e4"))
            p.drawText(kutu_, Qt.AlignCenter, self.ad)
        p.end()


class AvatarPenceresi(PikselPencere):
    def __init__(self, avatar, ad="", ilk=False):
        """avatar: (renk, yaş, göz, kuyruk, kulak). ilk: ilk açılıştaki karşılama (başlık ve açıklama buna göre)."""
        T = dil.t
        super().__init__(T("avatar_ilk") if ilk else T("avatar_baslik"))
        self.setFocusPolicy(Qt.StrongFocus)
        self.secim = dict(zip(ayarlar.AVATAR, avatar))
        self.ozellikler = list(ayarlar.AVATAR)           # satırların sırası: renk, yaş, göz, kuyruk, kulak
        self._ilk, self._sprite = ilk, None
        self._etkin = -1 if ilk else 0                   # etkin satır; -1: ad kutusu
        self._renk_adlari = {r: T(r, a) for r, a in renkler().items()}

        ana = self.govde

        self.onizleme = Onizleme()                       # kedi ortada, en üstte
        ana.addWidget(self.onizleme)

        tablo = QGridLayout()
        tablo.setVerticalSpacing(5)
        tablo.setHorizontalSpacing(6)
        tablo.setColumnStretch(2, 1)
        self.ad_etiketi = self._etiket(T("avatar_ad"))
        tablo.addWidget(self.ad_etiketi, 0, 0)
        self.ad_kutusu = AdGirdisi(ad, T("avatar_ad_ipucu"), lambda: self._etkin_yap(-1, odak=False))
        self.ad = self.ad_kutusu.girdi
        self.ad.textChanged.connect(lambda _: self._ciz())
        tablo.addWidget(self.ad_kutusu, 0, 1, 1, 3)
        self.satirlar = []                               # (etiket, sol ok, değer kutusu, sağ ok)
        for i, anahtar in enumerate(self.ozellikler):
            etiket = self._etiket(T("avatar_" + anahtar))
            sol = PikselDugme("", "ikincil", pay=(6, 2))
            sag = PikselDugme("", "ikincil", pay=(6, 2))
            for ok, yon, ipucu in ((sol, -1, "avatar_onceki"), (sag, 1, "avatar_sonraki")):
                ok.setSizePolicy(QSizePolicy.Fixed, QSizePolicy.Fixed)
                ok.setToolTip(T(ipucu))
                ok.clicked.connect(lambda _=False, s=i, y=yon: self._degistir(s, y))
            kutu_ = DegerKutusu(lambda s=i: self._etkin_yap(s))
            tablo.addWidget(etiket, i + 1, 0)
            tablo.addWidget(sol, i + 1, 1)
            tablo.addWidget(kutu_, i + 1, 2)
            tablo.addWidget(sag, i + 1, 3)
            self.satirlar.append((etiket, sol, kutu_, sag))
        tablo.setColumnMinimumWidth(0, 62)
        ana.addLayout(tablo)

        self.not_ = self._etiket("", SOLUK, sar=True)
        self.not_.setFixedHeight(2 * QFontMetrics(self.not_.font()).lineSpacing() + 2)
        self.not_.setAlignment(Qt.AlignLeft | Qt.AlignTop)
        self.not_.setSizePolicy(QSizePolicy.Ignored, QSizePolicy.Fixed)      # (uzun not pencereyi genişletmesin)
        ana.addWidget(self.not_)

        alt = QHBoxLayout()
        alt.setSpacing(10)
        self.tamam = PikselDugme(T("avatar_tamam"), "ana", pay=(16, 6))
        self.vazgec = PikselDugme(T("avatar_vazgec"), "ikincil", pay=(14, 6))
        self.tamam.clicked.connect(self.accept)
        self.vazgec.clicked.connect(self.reject)
        alt.addWidget(self.tamam, 1)
        alt.addWidget(self.vazgec, 1)
        ana.addLayout(alt)

        self._saat = QTimer(self)
        self._saat.timeout.connect(self.onizleme.ilerle)
        self._saat.start(140)
        self._yenile()
        self.setFixedSize(self.sizeHint())

    _etiket = staticmethod(yazi_etiketi)

    # ------------------------------------------------------------ pencere
    def showEvent(self, e):
        super().showEvent(e)
        self._etkin_yap(self._etkin)

    def keyPressEvent(self, e):
        """Ok düzeni: ↑ ↓ özelliği seçer, ← → seçeneğini değiştirir. Enter: Tamam, Esc: Vazgeç.
        (Ad kutusundayken ← → yazının içinde gezinir; o tuşlar buraya gelmez.)"""
        t = e.key()
        if t in (Qt.Key_Return, Qt.Key_Enter):
            self.accept()
        elif t in (Qt.Key_Up, Qt.Key_Down):
            self._gez(1 if t == Qt.Key_Down else -1)
        elif t in (Qt.Key_Left, Qt.Key_Right) and self._etkin >= 0:
            self._degistir(self._etkin, 1 if t == Qt.Key_Right else -1)
        else:
            super().keyPressEvent(e)

    def focusNextPrevChild(self, ileri):                 # Tab / Shift+Tab da satırlar arasında gezer
        self._gez(1 if ileri else -1)
        return True

    def _gez(self, yon):
        n = len(self.satirlar) + 1                       # ad kutusu + özellik satırları
        self._etkin_yap((self._etkin + 1 + yon) % n - 1)

    def _etkin_yap(self, sira, odak=True):
        """Etkin satırı değiştirir: -1 ad kutusu, 0.. özellik satırları."""
        self._etkin = sira
        if odak:
            (self.ad if sira < 0 else self).setFocus()
        self._yenile()

    # ------------------------------------------------------------ seçim ve önizleme
    @property
    def avatar(self):
        return tuple(self.secim[k] for k in ayarlar.AVATAR)

    def ad_metni(self):
        return " ".join(self.ad.text().split())[:ayarlar.AD_UZUNLUK]

    def _sec(self, anahtar, deger):
        self.secim[anahtar] = deger
        self._yenile()

    def _degistir(self, sira, yon):
        """Satırdaki özelliğin bir önceki (-1) ya da bir sonraki (+1) seçeneğine geçer; sondan başa döner."""
        anahtar = self.ozellikler[sira]
        secenekler = ayarlar.AVATAR[anahtar]
        self.secim[anahtar] = secenekler[(secenekler.index(self.secim[anahtar]) + yon) % len(secenekler)]
        self._etkin_yap(sira)

    def _secenek_adi(self, anahtar, deger):
        return self._renk_adlari.get(deger, deger) if anahtar == "renk" else dil.t(f"{anahtar}_{deger}")

    def _yenile(self):
        """Seçim ya da etkin satır değişti: önizlemeyi, satırları, simgeleri ve alttaki notu günceller."""
        T = dil.t
        dpr = self.devicePixelRatioF()
        yeni = (self.avatar, max(1, round(BUYUTME * dpr)), dpr)
        if self._sprite is None or (self._sprite.avatar, self._sprite.k, self._sprite.dpr) != yeni:
            self._sprite = Sprite(*yeni)
        s = self._sprite
        if self.tamam._ikon is None:
            self.tamam.ikon_ata(s.ikon("ik_tamam", 2))
            self.vazgec.ikon_ata(s.ikon("ik_vazgec", 2))
            self.baslik.kapat.ikon_ata(s.ikon("ik_vazgec", 1))
            for _, sol, _, sag in self.satirlar:
                sol.ikon_ata(s.ikon("ik_sol", 2))
                sag.ikon_ata(s.ikon("ik_sag", 2))
        kafa = s.kafa_ikonu(self.avatar, 1)              # başlık çubuğunda ve renk satırında: kedinin kendi kafası
        self.baslik.simge.setPixmap(kafa[0])
        self.ad_etiketi.setStyleSheet(f"color: {(SARI if self._etkin < 0 else KREM).name()};")
        for i, (anahtar, (etiket, _, kutu_, _)) in enumerate(zip(self.ozellikler, self.satirlar)):
            secenekler = ayarlar.AVATAR[anahtar]
            etiket.setStyleSheet(f"color: {(SARI if i == self._etkin else KREM).name()};")
            kutu_.etkin = i == self._etkin
            kutu_.goster(self._secenek_adi(anahtar, self.secim[anahtar]), secenekler.index(self.secim[anahtar]),
                         len(secenekler), kafa if anahtar == "renk" else None)
        # alttaki not: etkin özelliğin seçeneğiyle ilgili bilgi; yoksa genel ipucu
        notlar = {"yas": "not_yavru" if self.secim["yas"] == "yavru" else None,
                  "goz": "not_kor" if self.secim["goz"] == "kor" else None}
        etkin = self.ozellikler[self._etkin] if self._etkin >= 0 else None
        secili = notlar.get(etkin) or next((n for n in notlar.values() if n and etkin is None), None)
        self.not_.setText(T(secili) if secili else T("avatar_aciklama") if self._ilk and self._etkin < 0
                          else T("avatar_ipucu"))
        self._ciz()

    def _ciz(self):
        etkin = self.ozellikler[self._etkin] if self._etkin >= 0 else None
        self.onizleme.goster(self._sprite, self.ad_metni(), DURUS.get(etkin))
