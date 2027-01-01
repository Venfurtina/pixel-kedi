"""Sprite atlasını yükler; kareleri istenen ölçekte, keskin piksellerle hazırlar."""
import json
import sys
from collections import OrderedDict
from pathlib import Path

from PySide6.QtCore import Qt
from PySide6.QtGui import QColor, QImage, QPainter, QPixmap

ASSETS = Path(getattr(sys, "_MEIPASS", Path(__file__).resolve().parent.parent)) / "assets"


_RENK_VERISI = None


def renk_verisi():
    """assets/renkler.json: yer tutucu renklerin yuvaları ve her renk şemasının yuvalara verdiği renkler."""
    global _RENK_VERISI
    if _RENK_VERISI is None:
        _RENK_VERISI = json.loads((ASSETS / "renkler.json").read_text("utf8"))
    return _RENK_VERISI


def renkler():
    """{renk adı: görünen ad}"""
    return {ad: v["ad"] for ad, v in renk_verisi()["renkler"].items()}


def _resim(yol):
    """Atlaslar paletli PNG'dir; çizim ve kırpma için tam renkli biçime çevrilir."""
    return QImage(str(yol)).convertToFormat(QImage.Format_ARGB32_Premultiplied)


def _tablolu(yol):
    """Paletli PNG'yi ve renk tablosunu (32 bit ARGB tam sayıları) döndürür."""
    resim = QImage(str(yol))
    if resim.format() != QImage.Format_Indexed8:
        resim = resim.convertToFormat(QImage.Format_Indexed8)
    return resim, [c & 0xFFFFFFFF for c in resim.colorTable()]


def _boya(tablo, renk):
    """Renk tablosundaki yer tutucu renkleri verilen renk şemasının renkleriyle değiştirir."""
    veri = renk_verisi()
    sema = veri["renkler"].get(renk) or next(iter(veri["renkler"].values()))
    yeni = []
    for c in tablo:
        yuva = veri["yuvalar"].get(f"#{c & 0xFFFFFF:06x}")
        if yuva is not None and c >> 24:
            c = (c & 0xFF000000) | int(sema[yuva][1:], 16)
        yeni.append(c)
    return yeni


def boyali(yol, renk, farklar=()):
    """Renkten bağımsız çizilmiş (yer tutucu renkli) ana atlası yükler, verilen renk şemasına boyar ve
    üstüne verilen farkları sırayla bindirir.

    Atlas paletli olduğundan boyamak, paletteki yer tutucuları şemanın renkleriyle değiştirmektir.
    Fark dosyasında yalnızca değişen pikseller vardır; "sil" rengi o pikselin boşaldığını söyler:
    önce farkın dokunduğu bütün pikseller temizlenir, sonra yeni renkleri üstüne çizilir."""
    resim, tablo = _tablolu(yol)
    resim.setColorTable(_boya(tablo, renk))
    resim = resim.convertToFormat(QImage.Format_ARGB32_Premultiplied)
    if farklar:
        sil = int(renk_verisi()["sil"][1:], 16)
        p = QPainter(resim)
        for fark in farklar:
            f, tablo = _tablolu(fark)
            silinecek = f.copy()
            silinecek.setColorTable([0xFF000000 if c >> 24 else 0 for c in tablo])
            f.setColorTable([0 if c & 0xFFFFFF == sil else c for c in _boya(tablo, renk)])
            p.setCompositionMode(QPainter.CompositionMode_DestinationOut)
            p.drawImage(0, 0, silinecek.convertToFormat(QImage.Format_ARGB32_Premultiplied))
            p.setCompositionMode(QPainter.CompositionMode_SourceOver)
            p.drawImage(0, 0, f.convertToFormat(QImage.Format_ARGB32_Premultiplied))
        p.end()
    return resim


OZELLIKLER = ("goz", "kuyruk", "kulak")          # avatarın renk ve yaştan sonraki seçimleri, bu sırayla
ANA_GORUNUS = ("cift", "kuyruklu", "cift")       # tam atlası duran görünüş (öbürleri ona göre farktır)


def dosyalar(avatar, kilo=0):
    """Avatarın (renk, yaş, göz, kuyruk, kulak) çizim dosyaları: (kare bilgisi, ana atlas, [farklar]).

    Renk dosya adına girmez. Ana görünüşten farklı her özellik için bir fark dosyası vardır; farklar
    üst üste binince tam tutmayan görünüşlerin ayrıca bir düzeltme dosyası olur (adı bilgi dosyasındaki
    "duzeltme" listesindedir). Kilolu çizimi yoksa normaliyle idare eder."""
    yas, gorunus = avatar[1], tuple(avatar[2:])
    ad = yas + (f"_k{kilo}" if kilo else "")
    if not (ASSETS / f"{ad}.json").exists():
        ad = yas
    farklar = [ASSETS / f"{ad}.{oz}_{sec}.png" for oz, sec, ana in zip(OZELLIKLER, gorunus, ANA_GORUNUS) if sec != ana]
    if len(farklar) > 1:
        tam = "_".join(gorunus)
        if tam in json.loads((ASSETS / f"{ad}.json").read_text("utf8")).get("duzeltme", ()):
            farklar.append(ASSETS / f"{ad}.ek_{tam}.png")
    return ASSETS / f"{ad}.json", ASSETS / f"{ad}.png", farklar


def daralt(meta, atlas):
    """Kare kutularını bu görünüşün dolu alanına daraltır.

    Bilgi dosyasındaki kutular bütün görünüşlerin birleşimidir (kuyruksuz kedinin karesinde kuyruğun,
    küçük kulaklının karesinde büyük kulağın yeri de vardır). Kedinin üstüne gelme alanı, ad etiketinin
    yeri ve pencerenin tıklanabilir bölgesi bu kutulardan hesaplandığından, görünüş kurulduktan sonra
    her kutu gerçekten dolu olan piksellere indirilir."""
    veri = bytes(atlas.constBits())
    satir = atlas.bytesPerLine()
    alfa_yeri = 3 if sys.byteorder == "little" else 0   # ARGB32: küçük uçlu makinede baytlar B, G, R, A
    for anim in meta["anim"].values():
        for kare in anim["kareler"]:
            x, y, w, h, ox, oy = kare
            ust = alt = None
            sol, sag = w, 0
            for j in range(h):
                bas = (y + j) * satir + x * 4 + alfa_yeri
                alfa = veri[bas:bas + w * 4:4]
                dolu = alfa.lstrip(b"\0")
                if dolu:
                    if ust is None:
                        ust = j
                    alt = j
                    sol = min(sol, w - len(dolu))
                    sag = max(sag, len(alfa.rstrip(b"\0")))
            if ust is not None:
                kare[:] = [x + sol, y + ust, sag - sol, alt - ust + 1, ox + sol, oy + ust]


def yukle(avatar, kilo=0):
    """Avatarın kare bilgisi ve seçilen renge boyanmış, görünüşü kurulmuş atlası."""
    bilgi, ana, farklar = dosyalar(avatar, kilo)
    meta = json.loads(bilgi.read_text("utf8"))
    meta["kor"] = avatar[2] == "kor"                    # görmeyen kedinin mizacı farklıdır (kedi/beyin.py)
    atlas = boyali(ana, avatar[0], farklar)
    daralt(meta, atlas)
    return meta, atlas


ONBELLEK_BUTCESI = 64 << 20     # hazır çizimlerin bellekte tutabileceği en çok piksel verisi (bayt)


class _Onbellek(OrderedDict):
    """Hazır (büyütülmüş, boyanmış) çizimlerin önbelleği. En son kullanılanlar tutulur; bütçe aşılınca en uzun
    süredir kullanılmayanlar atılır. (Sınırsız olsaydı, şöminenin ışık katmanlarıyla birlikte saatler içinde yüzlerce
    megabayta büyüyebilirdi.)"""

    def __init__(self, butce):
        super().__init__()
        self.butce, self.boy, self._boylar = butce, 0, {}

    @staticmethod
    def _olc(deger):
        toplam = 0
        for x in (deger if isinstance(deger, tuple) else (deger,)):
            if isinstance(x, (QPixmap, QImage)):
                toplam += x.width() * x.height() * 4
        return toplam

    def __getitem__(self, anahtar):
        deger = super().__getitem__(anahtar)
        self.move_to_end(anahtar)
        return deger

    def __setitem__(self, anahtar, deger):
        if anahtar in self:
            self.boy -= self._boylar.pop(anahtar, 0)
        super().__setitem__(anahtar, deger)
        self._boylar[anahtar] = boy = self._olc(deger)
        self.boy += boy
        while self.boy > self.butce and len(self) > 1:
            eski = next(iter(self))
            super().__delitem__(eski)
            self.boy -= self._boylar.pop(eski, 0)


class Sprite:
    def __init__(self, avatar, k, dpr, kilo=0):
        """avatar: (renk, yaş, göz, kuyruk, kulak). k: bir sprite pikselinin kaç ekran pikseli olduğu (tam
        sayı). kilo: 0 normal .. 4 en şişman."""
        self.avatar, self.k, self.dpr, self.kilo = tuple(avatar), k, dpr, kilo
        self.meta, self.atlas = yukle(self.avatar, kilo)
        self.efekt_yer = json.loads((ASSETS / "efektler.json").read_text("utf8"))
        self.efekt_atlas = _resim(ASSETS / "efektler.png")
        self._hazir = _Onbellek(ONBELLEK_BUTCESI)

    def _buyut(self, resim, ayna=False):
        if ayna:
            resim = resim.flipped(Qt.Horizontal) if hasattr(resim, "flipped") else resim.mirrored(True, False)
        resim = resim.scaled(resim.width() * self.k, resim.height() * self.k,
                             Qt.IgnoreAspectRatio, Qt.FastTransformation)
        pm = QPixmap.fromImage(resim)
        pm.setDevicePixelRatio(self.dpr)
        return pm

    def kare(self, anim, i, yon):
        """(pixmap, tuvaldeki x, y, genişlik, yükseklik) — sprite pikseli cinsinden."""
        a = (anim, i, yon)
        if a not in self._hazir:
            x, y, w, h, ox, oy = self.meta["anim"][anim]["kareler"][i]
            if yon < 0:
                ox = 2 * self.meta["merkez"] - ox - w
            self._hazir[a] = (self._buyut(self.atlas.copy(x, y, w, h), yon < 0), ox, oy, w, h)
        return self._hazir[a]

    def isik(self, anim, i, yon, taraf):
        """Ateşin kediye vurduğu ışık: karenin üstüne çizilecek dört katman (geniş, orta ve dar sıcak
        bantlar, öbür yanda gölge). taraf: ateş ekranda kedinin sağındaysa +1, solundaysa -1.
        Bantlar silüetin ateşe bakan kenarını izler; pikseller karenin pikselleriyle birebir örtüşür."""
        a = ("isik", anim, i, yon, taraf)
        if a not in self._hazir:
            x, y, w, h, _, _ = self.meta["anim"][anim]["kareler"][i]
            r = self.atlas.copy(x, y, w, h)
            if yon < 0:
                r = r.flipped(Qt.Horizontal) if hasattr(r, "flipped") else r.mirrored(True, False)
            self._hazir[a] = self._isik_katmanlari(r, taraf)
        return self._hazir[a]

    def efekt_isik(self, ad, taraf, ayna=False):
        """Aynı ışık katmanları, bir eşyanın çizimi için (şömineye yakın koltuk, yastık, kutu...)."""
        a = ("eisik", ad, taraf, ayna)
        if a not in self._hazir:
            x, y, w, h = self.efekt_yer[ad]
            r = self.efekt_atlas.copy(x, y, w, h)
            if ayna:
                r = r.flipped(Qt.Horizontal) if hasattr(r, "flipped") else r.mirrored(True, False)
            self._hazir[a] = self._isik_katmanlari(r, taraf)
        return self._hazir[a]

    def _isik_katmanlari(self, r, taraf):
        """(gölge, geniş bant, orta bant, dar parlak kenar): bu sırayla üst üste çizilir."""
        return tuple(self._buyut(self._bant(r, n, t, renk)) for n, t, renk in (
            (5, -taraf, QColor(20, 14, 44)), (9, taraf, QColor(255, 150, 60)),
            (5, taraf, QColor(255, 186, 86)), (2, taraf, QColor(255, 232, 160))))

    @staticmethod
    def _bant(resim, n, taraf, renk):
        """Silüetin 'taraf' yönüne bakan kenarındaki n piksellik bant, tek renge boyanmış."""
        b = resim.copy()
        p = QPainter(b)
        p.setCompositionMode(QPainter.CompositionMode_DestinationOut)       # taraf yönünde n piksel sonrası
        p.drawImage(-n * taraf, 0, resim)                                   # doluysa bu piksel kenarda değildir
        p.setCompositionMode(QPainter.CompositionMode_SourceIn)
        p.fillRect(b.rect(), renk)
        p.end()
        return b

    def ikon(self, ad, kat=2, siluet=False):
        """Menü simgesi: (pixmap, genişlik, yükseklik) — mantıksal piksel, tam sayı katıyla büyütülmüş.
        siluet: yalnızca koyu gölgesi (mağazada henüz açılmamış ögeler)."""
        a = ("ikon", ad, kat, siluet)
        if a not in self._hazir:
            x, y, w, h = self.efekt_yer[ad]
            self._hazir[a] = self._ikon(self._golge(self.efekt_atlas.copy(x, y, w, h), siluet), kat)
        return self._hazir[a]

    def kafa_ikonu(self, avatar, kat=2, siluet=False):
        """Bir avatarın kafası (oturan kareden kırpılır)."""
        avatar = tuple(avatar)
        a = ("kafa", avatar, kat, siluet)
        if a not in self._hazir:
            if avatar == self.avatar and not self.kilo:
                meta, atlas = self.meta, self.atlas
            else:
                meta, atlas = yukle(avatar)
            x, y, w, h, _, _ = meta["anim"]["otur"]["kareler"][0]
            self._hazir[a] = self._ikon(self._golge(atlas.copy(x + w - 26, y, 26, 26), siluet), kat)
        return self._hazir[a]

    @staticmethod
    def _golge(resim, siluet):
        if siluet:
            resim = resim.convertToFormat(QImage.Format_ARGB32_Premultiplied)
            p = QPainter(resim)
            p.setCompositionMode(QPainter.CompositionMode_SourceIn)
            p.fillRect(resim.rect(), QColor(13, 15, 23))
            p.end()
        return resim

    def _ikon(self, resim, kat):
        k = max(1, round(kat * self.dpr))
        pm = QPixmap.fromImage(resim.scaled(resim.width() * k, resim.height() * k,
                                            Qt.IgnoreAspectRatio, Qt.FastTransformation))
        pm.setDevicePixelRatio(self.dpr)
        return pm, resim.width() * k / self.dpr, resim.height() * k / self.dpr

    def efekt(self, ad, ayna=False):
        a = ("efekt", ad, ayna)
        if a not in self._hazir:
            x, y, w, h = self.efekt_yer[ad]
            self._hazir[a] = (self._buyut(self.efekt_atlas.copy(x, y, w, h), ayna), w, h)
        return self._hazir[a]
