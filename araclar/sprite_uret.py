"""Kedi karelerini üretir -> assets/<tür>.png + assets/<tür>.json

Uygulama çalışırken bu dosya KULLANILMAZ; yalnızca çizimleri değiştirmek ya da
yeni bir kedi türü eklemek istediğinde çalıştırılır:

    pip install numpy pillow
    python araclar/sprite_uret.py

Yöntem: kedinin her parçası (gövde, bacak, kuyruk, kafa...) piksel ızgarasında
matematiksel şekil olarak çizilir, ışığa göre sınırlı bir paletten renk alır ve
en son bir piksellik koyu kontur eklenir. Yüz ayrıntıları tek tek piksel konur.
"""
import json
import math
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

W, H = 96, 80          # bir karenin boyu (sprite pikseli)
G = 77                 # ayakların bastığı satırın altı
CX = 46                # kedinin yatay merkezi
YY, XX = np.mgrid[0:H, 0:W].astype(float)
XX += .5
YY += .5
XX0, YY0 = XX, YY      # asıl piksel ızgarası (XX, YY yavru kedide küçültülmüş ızgaraya çevrilir)
TAU = math.tau

# Kilo: 0 normal, 1-4 giderek şişman. KS: gövdeye eklenen kalınlık (sprite pikseli).
KILO_EK = (0., 1.3, 2.5, 3.8, 6.2)
KILO = 0
KS = 0.
# Boy: 1 yetişkin. Yavru kedide gövde (CX, G) çevresinde küçülür, kafa ise neredeyse aynı kalır.
OLCEK = 1.
KABAR = 0.             # küçültülmüş gövde çöp gibi kalmasın diye eklenen dolgunluk


def izgara(f, kabar=0.):
    """Gövde parçalarının örneklendiği ızgarayı kurar: f < 1 ise çizilen her şey ayak tabanı
    sabit kalacak biçimde f oranında küçülür."""
    global XX, YY, OLCEK, KABAR
    OLCEK, KABAR = f, kabar
    if f == 1.:
        XX, YY = XX0, YY0
    else:
        XX, YY = CX + (XX0 - CX) / f, G + (YY0 - G) / f


def kucult(x, y):
    """Poz koordinatını (küçültülmüş gövdede) tuval pikseline çevirir."""
    return CX + (x - CX) * OLCEK, G + (y - G) * OLCEK


def hexc(s):
    s = s.lstrip("#")
    return tuple(int(s[i:i + 2], 16) for i in (0, 2, 4))


# Her ton listesi: parlak, açık, ana, gölge, derin gölge
# Renk şemaları. Çizimler renkten bağımsız üretilir (her renk yuvası için bir yer tutucu renkle);
# uygulama, seçilen şemanın renklerini açılışta atlasın paletine yazar (kedi/sprite.py).
RENKLER = {
    "turuncu_tekir": dict(
        ad="Turuncu tekir",
        kurk=["#ffcf87", "#fbb35c", "#ee9140", "#cf6e2d", "#a64f24"],
        cizgi=["#d98236", "#cc6f2c", "#b95a25", "#9c4620", "#7d351b"],
        beyaz=["#fffaf0", "#fbeed8", "#efd6b4", "#d6b08c", "#b1866a"],
        kontur="#43201a", ic="#8a3f20",
        goz=["#b9e36b", "#6fae3f"], goz_koyu="#1d1420",
        burun="#e8788a", kulak="#f2a0a0", dil="#f0708a",
        biyik="#fbeed8", popo="#5f3015",                  # turuncuda koyu kahve
        yanak="#f6a5b8", yara="#ffe0d0", yara_golge="#a85a30",
    ),
    "gri_tekir": dict(
        ad="Gri tekir",
        kurk=["#dfe3ea", "#bcc3cf", "#929bac", "#6d7689", "#4d5468"],
        cizgi=["#8a92a3", "#6c7486", "#535a6d", "#3f4558", "#2e3244"],
        beyaz=["#ffffff", "#f1f2f6", "#d9dce6", "#b3b8c8", "#8a90a4"],
        kontur="#23232f", ic="#4d5468",
        goz=["#ffd45e", "#d9952b"], goz_koyu="#17131c",
        burun="#e8788a", kulak="#f0a6ae", dil="#f0708a",
        biyik="#f1f2f6", popo="#3a3442",
        yanak="#f6a5b8", yara="#ffd6d6", yara_golge="#565b6e",
    ),
    "smokin": dict(
        ad="Smokin",
        kurk=["#737386", "#4f4f62", "#363643", "#272731", "#1a1a22"],
        cizgi=["#737386", "#4f4f62", "#363643", "#272731", "#1a1a22"],
        beyaz=["#ffffff", "#f3f1f4", "#dcd8e0", "#b6b0be", "#8d8798"],
        kontur="#0b0b10", ic="#6b5560",
        goz=["#c5ea6f", "#6fae3f"], goz_koyu="#08080c",
        burun="#e8788a", kulak="#c98a96", dil="#f0708a",
        koyu=True, biyik="#f3f1f4", yanak="#f6a5b8", popo="#e08a9a",
        yara="#e9a9b4", yara_golge="#6a4050",
    ),
    "siyah": dict(
        ad="Siyah",
        kurk=["#737386", "#4f4f62", "#363643", "#272731", "#1a1a22"],
        cizgi=["#737386", "#4f4f62", "#363643", "#272731", "#1a1a22"],
        beyaz=["#737386", "#4f4f62", "#363643", "#272731", "#1a1a22"],
        kontur="#0b0b10", ic="#8a8aa0",
        goz=["#a6e25c", "#5aa238"], goz_koyu="#08080c",
        burun="#8a6a78", kulak="#7a5a68", dil="#f0708a",
        koyu=True, biyik="#c8c8d6", yanak="#9a5570", popo="#e08a9a",
        yara="#e9a9b4", yara_golge="#6a4050",
    ),
    "beyaz": dict(
        ad="Beyaz",
        kurk=["#ffffff", "#f7f4f0", "#e8e2dc", "#cbc2bd", "#a89d9c"],
        cizgi=["#ffffff", "#f7f4f0", "#e8e2dc", "#cbc2bd", "#a89d9c"],
        beyaz=["#ffffff", "#f7f4f0", "#e8e2dc", "#cbc2bd", "#a89d9c"],
        kontur="#4b4048", ic="#9a8a8c",
        goz=["#8fd6ff", "#3f8fd0"], goz_koyu="#1d1420",
        burun="#f08a9c", kulak="#f7b4bc", dil="#f0708a",
        biyik="#ffffff", popo="#a0566a",
        yanak="#f6a5b8", yara="#f0a0aa", yara_golge="#cdbcc0",
    ),
    "kahve_tekir": dict(
        ad="Kahverengi tekir",
        kurk=["#e3c7a0", "#c4a078", "#a07c58", "#7b5c40", "#5a412d"],
        cizgi=["#8a6444", "#745238", "#5e412c", "#493221", "#362418"],
        beyaz=["#fff7e8", "#f6e8cf", "#e3cdaa", "#c4a884", "#9e8264"],
        kontur="#2a1a12", ic="#5a3a26",
        goz=["#ffd45e", "#d9952b"], goz_koyu="#17110c",
        burun="#c9707a", kulak="#d99a94", dil="#f0708a",
        biyik="#f6e8cf", popo="#3a2416",
        yanak="#c79274", yara="#ffd2c6", yara_golge="#8a4a3c",
    ),
    "krem": dict(
        ad="Krem",
        kurk=["#fff4dc", "#fde3b8", "#f5c98e", "#dea66a", "#b98450"],
        cizgi=["#f3c284", "#e8ae6c", "#d69858", "#b87d46", "#976238"],
        beyaz=["#ffffff", "#fdf6ea", "#f0e2cc", "#d6c0a4", "#b39c82"],
        kontur="#4a2c1e", ic="#9a5a38",
        goz=["#9fdcff", "#4a9ad8"], goz_koyu="#1d1420",
        burun="#f08a9c", kulak="#f7b4bc", dil="#f0708a",
        biyik="#ffffff", popo="#7a4628",
        yanak="#f6a5b8", yara="#f4a8a0", yara_golge="#c9906a",
    ),
}

# Biçimler: renkten bağımsız çizilen görünüş seçenekleri. Her birleşimi için ayrı atlas üretilir.
YASLAR = {
    "yetiskin": dict(),
    # yavru: küçük gövde, koca kafa; daha oyuncudur (bkz. kedi/beyin.py)
    "yavru": dict(olcek=.72, kabar=.55, kr=.92, kafa_dy=1., oyuncu=2.6),
}
GOZLER = {
    "cift": dict(),
    "tek": dict(tek_goz=True),                         # bir gözünü kaybetmiş: kapanmış kapak, üstünde yara izi
    "kor": dict(kor=True),                             # iki gözü de görmüyor: göz kapakları hep kapalı
}
KUYRUKLAR = {
    "kuyruklu": dict(),
    "kuyruksuz": dict(kuyruksuz=True),                 # kuyruk yerine küçük bir çıkıntı
}
KULAKLAR = {
    "cift": dict(),
    "buyuk": dict(kulak_boy=1.36, kulak_en=1.16),      # büyük, sivri kulaklar
    "kucuk": dict(kulak_boy=.56, kulak_en=.84),        # küçük kulaklar
    "yarali": dict(yirtik_kulak=True),                 # kavgada yırtılmış: bir kulağında çentik, ucu kopuk
    "tek": dict(kulaksiz=1),                           # bir kulağı yok: yerinde küçük bir kök kalmış
    "yok": dict(kulaksiz=2),                           # iki kulağı da yok
}
# Bir yaşın bütün görünüş seçenekleri. İlki "ana" görünüştür; öbürleri ona göre fark olarak saklanır.
VARYANTLAR = [(g, q, k) for g in GOZLER for q in KUYRUKLAR for k in KULAKLAR]
OZELLIKLER = (("goz", GOZLER), ("kuyruk", KUYRUKLAR), ("kulak", KULAKLAR))      # görünüşün sırası: göz, kuyruk, kulak
SIL = "#01fe02"            # fark dosyasında: "bu piksel ana çizimde dolu, bu görünüşte boş"

# Renk yuvaları: çizimde renk yerine bu sırayla birer yer tutucu renk kullanılır.
YUVALAR = ([f"{k}{i}" for k in ("kurk", "cizgi", "beyaz") for i in range(5)]
           + ["kontur", "ic", "goz0", "goz1", "goz_koyu", "goz_cevre", "goz_cizgi", "burun", "kulak", "dil",
              "biyik", "yanak", "popo", "yara", "yara_golge", "yara_koyu", "cukur", "cukur_koyu", "cukur_isik"])
YER_TUTUCU = {y: f"#fa{i:02x}fb" for i, y in enumerate(YUVALAR)}


def renk_yuvalari(renk):
    """Bir renk şemasının her yuvaya verdiği renk: {yuva: "#rrggbb"}."""
    r = RENKLER[renk]
    koyu = r.get("koyu")
    y = {f"{k}{i}": r[k][i] for k in ("kurk", "cizgi", "beyaz") for i in range(5)}
    y.update({k: r[k] for k in ("kontur", "ic", "goz_koyu", "burun", "kulak", "dil", "biyik", "yanak", "popo",
                                "yara", "yara_golge")})
    y.update(goz0=r["goz"][0], goz1=r["goz"][1],
             goz_cevre=r["goz"][1] if koyu else r["goz_koyu"],        # koyu kedide göz çevresi irisin gölgesidir
             goz_cizgi=r["kurk"][0] if koyu else r["goz_koyu"])       # kapalı göz çizgisi koyu kürkte açık renktir
    y["yara_koyu"] = y["goz_cizgi"]
    # görmeyen gözün çukuru: kürkün kendi tonlarının koyusu (içi, gölgede kalan üst kenarı, ışık alan alt kenarı).
    # Koyu kürkte tonlar birbirine yakın olduğundan bir basamak daha açılır: içi en derin gölge, kenarı kontur.
    y.update(cukur=r["kurk"][4] if koyu else r["kurk"][3], cukur_koyu=r["kontur"] if koyu else r["kurk"][4],
             cukur_isik=r["kurk"][0] if koyu else r["kurk"][1])
    assert set(y) == set(YUVALAR)
    return y


def palet(renk=None, **bicim):
    """Çizim paleti. renk None ise yer tutucu renklerle (renkten bağımsız) çizilir."""
    y = YER_TUTUCU if renk is None else renk_yuvalari(renk)
    p = {k: [y[f"{k}{i}"] for i in range(5)] for k in ("kurk", "cizgi", "beyaz")}
    p.update({k: y[k] for k in YUVALAR if k[-1] not in "01234" or k in ("goz0", "goz1")})
    p.update(goz=[y["goz0"], y["goz1"]], desen=True)
    p.update(bicim)
    return p


def boya(resim, renk):
    """Yer tutucu renklerle çizilmiş bir resmi verilen renk şemasına boyar (önizlemeler ve denemeler için)."""
    y = renk_yuvalari(renk)
    a = np.asarray(resim.convert("RGBA")).copy()
    for yuva, tutucu in YER_TUTUCU.items():
        m = (a[..., :3] == np.array(hexc(tutucu), np.uint8)).all(-1)
        a[m, :3] = hexc(y[yuva])
    return Image.fromarray(a, "RGBA")


def varyant_adi(goz, kuyruk, kulak):
    return f"{goz}_{kuyruk}_{kulak}"


def bicim_paleti(yas, goz, kuyruk, kulak="cift", renk=None):
    return palet(renk, **YASLAR[yas], **GOZLER[goz], **KUYRUKLAR[kuyruk], **KULAKLAR[kulak])


P = None  # seçili palet


# ---------------------------------------------------------------- şekiller
def smin(a, b, k):
    h = np.clip(.5 + .5 * (b - a) / k, 0, 1)
    return b * (1 - h) + a * h - k * h * (1 - h)


def chain(pts, radii, k=3.):
    """Yarıçapı değişen boru. (uzaklık, boyuna konum, enine konum) döndürür."""
    d = u = v = best = None
    acc = 0.
    for (x0, y0), (x1, y1), r0, r1 in zip(pts, pts[1:], radii, radii[1:]):
        dx, dy = x1 - x0, y1 - y0
        L = math.hypot(dx, dy) or 1e-6
        t = np.clip(((XX - x0) * dx + (YY - y0) * dy) / L ** 2, 0, 1)
        dd = np.hypot(XX - x0 - t * dx, YY - y0 - t * dy) - (r0 + (r1 - r0) * t)
        uu, vv = acc + t * L, ((XX - x0) * dy - (YY - y0) * dx) / L
        if d is None:
            d, u, v, best = dd, uu, vv, dd
        else:
            m = dd < best
            u, v, best = np.where(m, uu, u), np.where(m, vv, v), np.minimum(best, dd)
            d = smin(d, dd, k)
        acc += L
    return d, u, v


def ell(cx, cy, rx, ry, rot=0.):
    c, s = math.cos(rot), math.sin(rot)
    x, y = (XX - cx) * c + (YY - cy) * s, -(XX - cx) * s + (YY - cy) * c
    q = np.sqrt((x / rx) ** 2 + (y / ry) ** 2)
    return (q - 1) * min(rx, ry)


def poly(pts):
    """Dışbükey çokgen."""
    a = sum(x0 * y1 - x1 * y0 for (x0, y0), (x1, y1) in zip(pts, pts[1:] + pts[:1]))
    s = 1 if a > 0 else -1
    d = None
    for (x0, y0), (x1, y1) in zip(pts, pts[1:] + pts[:1]):
        L = math.hypot(x1 - x0, y1 - y0)
        e = s * ((XX - x0) * (y1 - y0) - (YY - y0) * (x1 - x0)) / L
        d = e if d is None else np.maximum(d, e)
    return d


def bez(p0, p1, p2, p3, n=12):
    r = []
    for i in range(n + 1):
        t = i / n
        a, b, c, e = (1 - t) ** 3, 3 * t * (1 - t) ** 2, 3 * t * t * (1 - t), t ** 3
        r.append((a * p0[0] + b * p1[0] + c * p2[0] + e * p3[0],
                  a * p0[1] + b * p1[1] + c * p2[1] + e * p3[1]))
    return r


def komsu(m):
    o = np.zeros_like(m)
    o[1:] |= m[:-1]; o[:-1] |= m[1:]; o[:, 1:] |= m[:, :-1]; o[:, :-1] |= m[:, 1:]
    return o


class Tuval:
    """Parçalar tek bir gövdede eritilir: hepsi ortak bir uzaklık alanına katılır ve
    ışık bu ortak alandan bir kez hesaplanır. Böylece bacak, kafa, kuyruk ayrı ayrı
    parlayıp "eklemli" görünmez; üst üste binen parçalar yalnızca gölge tarafına
    düşen bir ton koyuluk ile ayrışır."""
    R = 7.                   # kenar gölgesinin derinliği
    TON = dict(kurk=0, cizgi=1, beyaz=2)

    def __init__(self):
        self.D = np.full((H, W), 99.)            # ortak uzaklık alanı
        self.pal = np.zeros((H, W), np.int8)     # hangi ton listesi
        self.kof = np.zeros((H, W), np.int8)     # arkada kalan uzuvlar için koyuluk
        self.sh = np.zeros((H, W), np.int8)      # düşen gölge
        self.fix = np.zeros((H, W, 3), np.uint8)  # ışıktan etkilenmeyen pikseller (yüz)
        self.fixm = np.zeros((H, W), bool)
        self.son = []        # konturdan sonra konacak pikseller

    def parca(self, d, ton="kurk", R=None, koyu=0, cizgi=None, beyaz=None, hat=True):
        """Bir parçayı gövdeye katar. cizgi/beyaz: ek ton maskeleri.
        hat: alttaki parçanın üzerine yumuşak gölge düşürsün mü."""
        if OLCEK != 1.:               # küçültülmüş ızgara: uzaklıkları piksele çevir, biraz dolgunlaştır
            d = d * OLCEK - KABAR
        m = d < 0
        if not m.any():
            return m
        var = self.D < 0
        if hat:                       # ışık sol üstten: gölge sağa ve alta düşer
            g = np.zeros_like(m)
            g[:, 1:] |= m[:, :-1]
            g[1:] |= m[:-1]
            self.sh[g & ~m & var] = 1
        yeni = smin(self.D, d, 2.)
        m2 = m | ((yeni < 0) & ~var)
        p = np.full((H, W), self.TON[ton], np.int8)
        if beyaz is not None:
            p[beyaz] = 2
        if cizgi is not None and P["desen"]:
            p[cizgi] = 1
        self.pal[m2] = p[m2]
        self.kof[m2] = koyu
        self.sh[m2] = 0
        self.fixm[m2] = False
        self.D = yeni
        return m

    def sabit(self, m, renk):
        m = m & (self.D < 0)
        self.fix[m] = hexc(renk)
        self.fixm |= m

    def px(self, x, y, renk, son=False, ham=False):
        """ham: koordinat zaten tuval pikseli (küçültme uygulanmaz)."""
        if OLCEK != 1. and not ham:
            x, y = kucult(x, y)
        if son:
            self.son.append((int(x), int(y), renk))
        elif 0 <= x < W and 0 <= y < H:
            self.fix[int(y), int(x)] = hexc(P.get(renk, renk) if isinstance(renk, str) else renk)
            self.fixm[int(y), int(x)] = True

    def harita(self, x, y, satirlar, renkler, son=False):
        if OLCEK != 1.:               # desenin yeri küçülür, pikselleri küçülmez
            x, y = (round(v) for v in kucult(x, y))
        for j, s in enumerate(satirlar):
            for i, ch in enumerate(s):
                if ch in renkler:
                    self.px(x + i, y + j, renkler[ch], son, ham=True)

    def bitir(self):
        D = self.D
        a = (D < 0) | self.fixm
        # tek başına kalmış pikselleri temizle
        n = np.zeros((H, W), int)
        n[1:] += a[:-1]; n[:-1] += a[1:]; n[:, 1:] += a[:, :-1]; n[:, :-1] += a[:, 1:]
        a &= n >= 2
        gy, gx = np.gradient(D)
        t = np.clip(-D / self.R, 0, 1)
        lam = (np.clip(gx, -1, 1) * -.38 + np.clip(gy, -1, 1) * -.80) * (1 - t) + .5 * np.sqrt(1 - (1 - t) ** 2)
        idx = np.full(D.shape, 2)
        idx[lam > .56] = 1
        idx[lam > .80] = 0
        idx[lam < .10] = 3
        idx[lam < -.42] = 4
        idx = np.clip(idx + self.kof + self.sh, 0, 4)
        tonlar = np.array([[hexc(x) for x in P[k]] for k in ("kurk", "cizgi", "beyaz")], np.uint8)
        col = tonlar[self.pal, idx]
        col[self.fixm] = self.fix[self.fixm]
        e = komsu(a) & ~a
        out = np.zeros((H, W, 4), np.uint8)
        out[a, :3] = col[a]
        out[e, :3] = hexc(P["kontur"])
        out[..., 3] = np.where(a | e, 255, 0)
        for x, y, r in self.son:
            if 0 <= x < W and 0 <= y < H and not a[y, x]:      # bıyık gövdenin üstüne taşmasın
                out[y, x] = (*hexc(P.get(r, r)), 255)
        return Image.fromarray(out, "RGBA")


# ---------------------------------------------------------------- vücut parçaları
def kuyruk(c, pts, koyu=0):
    if P.get("kuyruksuz"):                           # kuyruk yerine küçük bir çıkıntı
        (x0, y0), (x1, y1) = pts[0], pts[min(2, len(pts) - 1)]
        u = math.hypot(x1 - x0, y1 - y0) or 1.
        c.parca(chain([(x0, y0), (x0 + (x1 - x0) / u * 3.4, y0 + (y1 - y0) / u * 3.4)], [3.0, 2.5], 1.)[0],
                R=3, koyu=koyu)
        return
    n = len(pts)
    rr = [3.0 - .9 * (i / (n - 1)) for i in range(n)]
    d, u, v = chain(pts, rr, 1.)
    top = u.max()
    c.parca(d, R=3, koyu=koyu, cizgi=((u % 6.5) > 3.9) & (u > 5) | (u > top - 4.5))


def sisir(pts, radii):
    """Kiloya göre gövdeyi şişirir. Yere yakın uçlar daha çok kalınlaşır (armut biçimi); göbek
    sarkar ama yerin altına inmez: yere değen yerlerde kalınlık yukarı doğru birikir."""
    if not KS:
        return pts, radii
    ys = [y for _, y in pts]
    alt, aralik = max(ys), max(ys) - min(ys)
    p2, r2 = [], []
    for (x, y), r in zip(pts, radii):
        w = 1. if aralik < 6 else 1 - .55 * (alt - y) / aralik
        taban = G - .8 if y + r > G - 5 else G - 3.4      # yatıyorsa yere değer; ayaktaysa bacaklar bodur da olsa görünür
        r += KS * w
        p2.append((x, min(y + KS * .5 * w, taban - r)))
        r2.append(r)
    return p2, r2


def govde(c, pts, radii, karin=True, desen=True, R=9., koyu=0, ofs=0.):
    pts, radii = sisir(pts, radii)
    d, u, v = chain(pts, radii, 5.)
    r = max(radii)
    by = (v < -r * .55) if karin else None
    # sırttan aşağı inen, uca doğru incelen tekir çizgileri
    f = ((u + ofs + v * .18) % 7.)
    st = (v > -1) & (f < 1.3 + np.clip(v, 0, r) * .22)
    st |= (v > r - 2.6) & (d < 0)
    c.parca(d, R=R, cizgi=st if desen else None, beyaz=by, koyu=koyu)
    return d


def bacak(c, pts, radii, koyu=0, pati=(3.6, 2.5), corap=5., pyon=1, desen=False, prot=0.):
    if KS:                                # kilolu kedinin bacakları da tombul (ve gövde sarktığı için bodur)
        radii = [r + KS * .13 for r in radii]
    d, u, v = chain(pts, radii, 2.)
    px, py = pts[-1]
    p = ell(px + pyon * 1.1, py, pati[0], pati[1], prot)
    d2 = smin(d, p, 1.5)
    top = u.max()
    b = (u > top - corap) | (p < .3)
    st = ((u % 5.) < 1.7) & (u > 4) & ~b
    c.parca(d2, R=3.5, koyu=koyu, beyaz=b, cizgi=st if desen else None)
    if not koyu and prot == 0:            # parmak çizgileri
        for o in (0, 2):
            c.px(px + pyon * (1.1 + o), py + 1, P["beyaz"][3])


def ik(a, b, l1, l2, yon):
    """İki kemikli bacak için diz noktası."""
    dx, dy = b[0] - a[0], b[1] - a[1]
    D = max(1e-3, min(math.hypot(dx, dy), l1 + l2 - .01))
    x = (l1 * l1 - l2 * l2 + D * D) / (2 * D)
    h = math.sqrt(max(0, l1 * l1 - x * x)) * yon
    ux, uy = dx / D, dy / D
    return a[0] + ux * x - uy * h, a[1] + uy * x + ux * h


def on_bacak(c, omuz, pati, koyu=0):
    k = ik(omuz, pati, 9, 9, 1)
    bacak(c, [omuz, k, pati], [4.2, 3.1, 2.6], koyu)


def arka_bacak(c, kalca, pati, koyu=0):
    topuk = (pati[0] - 3.2, pati[1] - 5.5)
    k = ik(kalca, topuk, 8.5, 8, -1)
    bacak(c, [kalca, k, topuk, pati], [6.4, 4.8, 2.8, 2.5], koyu)


GOZ = {
    # k: göz çevresi, K: göz bebeği, y: iris, z: iris gölgesi, w: parıltı, l: kapalı göz çizgisi
    # Normalde göz bebeği ince bir çizgidir; "koca" yalnızca av, oyun ve delilik anlarında kullanılır.
    "acik": [".kkk.", "kwKyk", "kyKyk", "kzKzk", ".kkk."],
    "yarim": [".....", "lllll", "kyKyk", "kzKzk", ".kkk."],
    "kapali": [".....", ".....", "l...l", ".lll.", "....."],
    "mutlu": [".....", ".lll.", "l...l", ".....", "....."],
    "sik": [".....", "ll...", "..lll", "ll...", "....."],
    # "sersem0..7" (baş dönmesi) aşağıda üretilir: beyaz gözün içinde dönen göz bebeği
    "koca": [".kkkk.", "kwwKKk", "kwwKKk", "kKKKKk", "kKKKwk", ".kkkk."],
    # delilik nöbeti (zoomies): iris tamamen kaybolur, göz simsiyah bir bilye olur
    "deli": [".KKKK.", "KwwKKK", "KwwKKK", "KKKKKK", "KKKKwK", ".KKKK."],
    "saskin": [".kkkk.", "kywyyk", "kyKKyk", "kyKKyk", "kzyyzk", ".kkkk."],
}


for _i, (_dx, _dy) in enumerate([(0, -1), (1, -1), (1, 0), (1, 1), (0, 1), (-1, 1), (-1, 0), (-1, -1)]):
    _ic = [["w"] * 3 for _ in range(3)]
    _ic[1 + _dy][1 + _dx] = "K"
    GOZ[f"sersem{_i}"] = [".kkk."] + ["k" + "".join(r) + "k" for r in _ic] + [".kkk."]


# Yüz stilleri. "klasik": gerçekçi kedi yüzü (ince göz bebeği). Diğerleri daha sevimli:
# uzun, parıltılı gözler aşağıda ve ayrık durur; burun küçülür, ağız "w" olur, yanaklar pembeleşir.
TATLI_GOZ = {
    "acik": [".kk.", "kwKk", "kKKk", "kKKk", "kyyk", ".kk."],
    "yarim": ["....", "llll", "kKKk", "kyyk", ".kk."],
    "kapali": ["....", "....", "l..l", ".ll.", "...."],
    "mutlu": ["....", ".ll.", "l..l", "....", "...."],
    "sik": ["....", "ll..", "..ll", "ll..", "...."],
}
# Görmeyen kedinin gözü: gözün olması gereken yerde hafif bir çukur. Kürkün kendi tonlarının koyusuyla
# çizilir (d: gölgede kalan üst kenar ve yanlar, s: çukurun içi, i: ışık alan alt kenar); göz gibi
# parlamaz, kapalı göz çizgisiyle de karışmaz.
KOR_GOZ = ["....", ".dd.", "dssd", "dssd", "dssd", ".ii."]
YUZLER = {
    "klasik": dict(kr=1., goz_dy=0, ara=0, gozler={}, w_agiz=False, yanak=False),
    "tatli": dict(kr=1., goz_dy=1, ara=0, gozler=TATLI_GOZ, w_agiz=True, yanak=True),
    "minnos": dict(kr=1.14, goz_dy=1, ara=1, gozler=TATLI_GOZ, w_agiz=True, yanak=True),
}
YUZ = YUZLER["tatli"]              # seçilen yüz: tatlı gözler


def kafa(c, x, y, **kw):
    """Kafayı çizer. Yavru kedide gövde küçültülmüş ızgarada çizilir; kafa ise yeri küçültülüp
    kendisi asıl ızgarada (yalnızca YUZ["kr"] kadar küçük) çizilir: koca kafalı yavru."""
    f, kabar = OLCEK, KABAR
    if f == 1.:
        return _kafa(c, x, y, **kw)
    x, y = kucult(x, y)
    y = min(y + P.get("kafa_dy", 0.), G - 8.4 * YUZ["kr"])       # koca kafa yerin altına girmesin
    izgara(1.)
    try:
        return _kafa(c, x, y, **kw)
    finally:
        izgara(f, kabar)


def _kafa(c, x, y, goz="acik", bak=(0, 0), agiz="", kulak=0, on=True, arkadan=False, egik=0, aci=0):
    """x,y: kafa merkezi. bak: yüzün kafa üzerindeki kayması (yöne bakma hissi).
    kulak: 0 dik, 1 yana yatık, -1 dikkat kesilmiş.
    aci: kafanın saat yönünde dönüşü (0, 90, 180, 270). Sırtüstü yatarken 90: tepesi sağa, çenesi gövdeye bakar.

    Her şey kafanın kendi eksenlerinde (u sağa, v aşağı) tanımlanır, sonra tuvale döndürülerek aktarılır."""
    x, y = round(x), round(y)
    co, si = {0: (1, 0), 90: (0, 1), 180: (-1, 0), 270: (0, -1)}[aci]
    U = co * (XX - x) + si * (YY - y)
    V = -si * (XX - x) + co * (YY - y)

    def T(u, v):
        return x + co * u - si * v, y + si * u + co * v

    def el(cu, cv, ru, rv):
        return (np.sqrt(((U - cu) / ru) ** 2 + ((V - cv) / rv) ** 2) - 1) * min(ru, rv)

    def ucgen(*pts):
        return poly([T(*p) for p in pts])

    def nokta(u, v, renk, son=False):
        cx, cy = T(u + .5, v + .5)
        c.px(math.floor(cx), math.floor(cy), renk, son)

    def harita(u0, v0, satirlar, renkler):
        for j, s in enumerate(satirlar):
            for i, ch in enumerate(s):
                if ch in renkler:
                    nokta(u0 + i, v0 + j, renkler[ch])

    bx, by = bak
    kr = YUZ["kr"]
    for s in (-1, 1):                                # kulaklar
        acik = {0: 0, 1: 4, -1: -.5}[kulak]
        boy = {0: 0, 1: -4, -1: 1.5}[kulak]
        ku = s * 6.6 * kr + bx * -.25
        yan = egik * s
        eksik = P.get("kulaksiz", 0)
        if eksik == 2 or (eksik == 1 and s < 0):     # bu kulak yok: yerinde küçük, yuvarlak bir kök kalmış
            c.parca(el(ku, -6.6 * kr + yan, 3.0 * kr, 2.4 * kr), R=3)
            continue
        eb, ee = P.get("kulak_boy", 1.), P.get("kulak_en", 1.)      # kulağın boyu ve eni (büyük / küçük kulak)
        uc = -(4.0 + 10.2 * eb) * kr - boy + yan
        kd = ucgen((ku - 4.4 * ee * kr, -4.0 * kr + yan), (ku + 4.4 * ee * kr, -4.0 * kr + yan),
                   (ku + s * (2.0 + acik) * ee, uc)) - .6
        yirtik = s < 0 and P.get("yirtik_kulak")
        if yirtik:                                   # kavgada yırtılmış kulak: dış kenarında çentik, ucu kopuk
            kd = np.maximum(kd, -ucgen((ku - 6.5, -7.0 * kr + yan), (ku - 6.5, -11.2 * kr - boy * .5 + yan),
                                       (ku - .4, -9.0 * kr - boy * .3 + yan)))
            kd = np.maximum(kd, uc + 2.6 - V)
        c.parca(kd, R=3, cizgi=V < -(4.0 + 7.8 * eb) * kr - boy + yan)
        if not arkadan:
            ic = ucgen((ku - 2.0 * ee * kr, -4.5 * kr + yan), (ku + 2.2 * ee * kr, -4.5 * kr + yan),
                       (ku + s * (1.5 + acik * .8) * ee, -(4.5 + 6.5 * eb) * kr - boy + yan)) < 0
            c.sabit(ic & (kd < -.9) if yirtik else ic, P["kulak"])
    d = smin(el(0, -.5, 10.6 * kr, 8.6 * kr), el(bx * .4, 2.8, 11.2 * kr, 5.9 * kr), 2.5)
    X, Y = U - bx, V - by
    st = np.zeros((H, W), bool)
    if arkadan:
        st = (np.abs(U) % 5 < 1.9) & (V < 1)
        c.parca(d, R=8, cizgi=st)
        return
    ax = np.abs(X)
    st |= (Y < -4.2 * kr) & (ax < .9)                               # alın çizgileri
    st |= (Y < -5 * kr) & (np.abs(ax - 3.6) < .95)
    st |= (ax > 8.2 * kr) & (np.abs(Y + .2) < .6)
    st |= (ax > 7.7 * kr) & (np.abs(Y - 2.9) < .6)
    by_ = el(bx, by + 5.0, 5.7, 3.9) < 0
    by_ |= (ax < 1.1) & (Y > -1.5) & (Y < 4)
    c.parca(d, R=8, cizgi=st & ~by_, beyaz=by_)
    fx, fy = bx, by                                  # yüzün kafa içindeki yeri (yerel)
    cift = goz if isinstance(goz, tuple) else (goz, goz)      # (sol göz, sağ göz)
    if P.get("kor"):                                 # görmeyen kedi: iki göz kapağı da hep kapalıdır
        cift = ("kor", "kor")
    goz = cift[0]
    gozler = {**GOZ, **YUZ["gozler"], "kor": KOR_GOZ}
    g = gozler[goz]
    renk = dict(K="goz_koyu", y=P["goz"][0], z=P["goz"][1], w="#ffffff", k="goz_cevre", l="goz_cizgi",
                d="cukur_koyu", s="cukur", i="cukur_isik")               # (görmeyen gözün çukuru)
    gw, ara = len(g[0]), YUZ["ara"]
    ty = fy - len(g) // 2 + (YUZ["goz_dy"] if len(g) <= 6 and gw < 6 else 0)
    if P.get("tek_goz"):                             # kaybedilmiş göz: kapanmış kapak, üstünden geçen yara izi
        yy = fy - 3 + YUZ["goz_dy"]
        harita(fx - 2 - ara - 5, yy - 2, [".s....",
                                           ".gs...",
                                           "..gs..",
                                           "lllsll",
                                           "...gs.",
                                           "....gs",
                                           ".....s"], dict(s=P["yara"], g=P["yara_golge"], l=P["yara_koyu"]))
    else:
        harita(fx - 2 - ara - gw, ty, g, renk)
    harita(fx + 2 + ara, ty, [r[::-1] for r in g] if goz == "sik" else gozler[cift[1]], renk)
    tatli = YUZ["w_agiz"]
    if YUZ["yanak"]:                                 # pembe yanaklar
        for i in (0, 1):
            nokta(fx + 6 + ara + i, fy + 4, P["yanak"])
            nokta(fx - 7 - ara - i, fy + 4, P["yanak"])
    if tatli:
        harita(fx - 1, fy + 3, ["nn"], dict(n="burun"))
    else:
        harita(fx - 2, fy + 3, ["nnnn", ".nn."], dict(n="burun"))
    k = "ic"
    if agiz == "":
        if tatli:
            harita(fx - 3, fy + 4, ["k.kk.k", ".k..k."], dict(k=k))
        else:
            harita(fx - 3, fy + 5, ["..kk..", "kk..kk"], dict(k=k))
    elif agiz == "ac":                               # miyav
        harita(fx - 2, fy + 5, ["kkkk", "kddk", ".kk."], dict(k="kontur", d="dil"))
    elif agiz == "esne":
        harita(fx - 3, fy + 5, [".kkkk.", "kwkkwk", "kkddkk", "kddddk", ".kddk.", "..kk.."],
               dict(k="kontur", d="dil", w="#ffffff"))
    elif agiz == "dil":
        harita(fx - 3, fy + 5, ["..kk..", "kkddkk", "..dd..", "..dd.."], dict(k=k, d="dil"))
    elif agiz == "dil2":
        harita(fx - 3, fy + 5, ["..kk..", "kkddkk"], dict(k=k, d="dil"))
    if on:                                            # bıyıklar
        b0 = round(11 * kr)
        for s in (-1, 1):
            for i in range(4):
                nokta(s * (b0 + i) - (s < 0), by + 3 - (i > 1), P["biyik"], True)
                nokta(s * (b0 + i) - (s < 0), by + 6 + (i > 1), P["biyik"], True)


# ---------------------------------------------------------------- pozlar
def s_(t, f=1, p=0.):
    return math.sin(TAU * (t * f + p))


def popo(c, x, y):
    """Kuyruğun altındaki küçük x."""
    c.harita(round(x), round(y), ["x.x", ".x.", "x.x"], dict(x=P["popo"]))


def yuru(t, goz="acik", kos=False, bak=(3, 0), alcak=0, agiz="", kulak=0, kafay=0, ark=False):
    c = Tuval()
    bob = abs(s_(t, 1)) * (1.2 if not kos else 0) + alcak
    if not kos:
        ky, oy = G - 21 + bob, G - 22 + bob
        rump, om = (32, ky), (55, oy)

        def ayak(f, x0, gen=7, kal=5):
            f %= 1
            if f < .6:
                return x0 + gen - 2 * gen * f / .6, G - 2.5
            q = (f - .6) / .4
            return x0 - gen + 2 * gen * q, G - 2.5 - math.sin(q * math.pi) * kal
        fa = dict(sol_a=ayak(t, 33), sag_o=ayak(t + .25, 56), sag_a=ayak(t + .5, 33), sol_o=ayak(t + .75, 56))
        govp = [rump, (44, ky + .5), om]
        kp = (65, oy - 11 + kafay)
        kuy = bez((29, ky - 2), (20, ky - 1), (15, ky - 8), (17 + s_(t) * 2, ky - 22), 12)
    else:
        a = s_(t)                       # 1: açılmış, -1: toplanmış
        ky, oy = G - 21 - max(0, a) * 4 + 1, G - 21 - max(0, a) * 4 - (a < 0) * a * 1.
        rump, om = (32 - a * 2, ky), (54 + a * 3, oy)

        def ay(f, x0, gen):
            q = s_(t, 1, f)
            z = max(0, math.cos(TAU * (t + f))) * 5
            return x0 + gen * q, G - 2.5 - z - max(0, a) * 3
        fa = dict(sol_a=ay(.5, 34, 11), sag_a=ay(.44, 33, 11), sol_o=ay(0, 57, 12), sag_o=ay(-.07, 58, 12))
        govp = [rump, (43, (ky + oy) / 2 - 1 + a * 1.5 - (a < 0) * 2), om]
        kp = (65 + a * 2, oy - 8 + kafay)
        kuy = bez((29 - a * 2, ky - 2), (20 - a * 2, ky - 8), (13 - a, ky - 4), (5 - a * 2, ky - 9 + a * 3), 12)
    kuyruk(c, kuy)
    arka_bacak(c, (rump[0] + 2, rump[1] + 2), fa["sag_a"], 1)
    on_bacak(c, (om[0] + 1, om[1] + 3), fa["sag_o"], 1)
    govde(c, govp, [8.2, 8, 8.4])
    arka_bacak(c, (rump[0], rump[1] + 1), fa["sol_a"])
    on_bacak(c, (om[0] - 1, om[1] + 3), fa["sol_o"])
    kafa(c, *kp, goz=goz, bak=bak, agiz=agiz, kulak=kulak, arkadan=ark)
    if ark:                                           # arkası bize dönükken kuyruğun altı görünür
        popo(c, rump[0] - 7, rump[1] - 1)
    return c


def otur(t, goz="acik", bak=(2, 0), agiz="", kulak=0, kafad=(0, 0), pati=None, kuy=None,
         arka=None, egik=0, nefes=True, kafa_ark=False, govx=0):
    """Oturan kedi. pati: kaldırılan ön pati noktaları; arka: kaldırılan arka bacak noktaları."""
    c = Tuval()
    n = (s_(t) * .5 if nefes else 0)
    if kuy is None:
        w = s_(t) * 2.5
        kuy = bez((34, G - 5), (22, G - 1), (16, G - 4), (13, G - 11 - w), 10)
    kuyruk(c, kuy)
    if not (pati and pati[0] == "uzak"):
        bacak(c, [(55, G - 20), (57, G - 10), (57.5, G - 2.5)], [4, 3, 2.7], 1)
    else:
        bacak(c, pati[1], [4, 3.2, 2.7], 1, pyon=0, prot=.1)
    pts = [(38, G - 10), (44 + govx * .5, G - 17 - n), (51 + govx, G - 24 - n)]
    govde(c, pts, [9.3, 9.2, 7.6 + n * .4])
    # göğüsteki beyaz önlük
    g = ell(55.5 + govx, G - 21 - n, 5, 8.5)
    c.parca(np.maximum(g, chain(pts, [9.3, 9.2, 7.6], 5.)[0] + .5), ton="beyaz", R=6, hat=False)
    if not (pati and pati[0] == "yakin"):
        bacak(c, [(51 + govx, G - 19), (52, G - 10), (52.5, G - 2.5)], [4.2, 3.1, 2.7])
    if arka is None:
        d = ell(39, G - 9, 8.6, 8.2)
        c.parca(d, R=8, cizgi=((XX + YY * .4) % 6.5 < 2.2) & (YY < G - 7) & (XX < 42))
        bacak(c, [(40, G - 3), (46, G - 2.5)], [2.7, 2.5], desen=False)
    kd = (57 + kafad[0], G - 38 - n + kafad[1])
    if arka and arka[0] == "on":
        kafa(c, *kd, goz=goz, bak=bak, agiz=agiz, kulak=kulak, egik=egik, arkadan=kafa_ark)
        bacak(c, arka[1], [7, 4.6, 2.9, 2.6], pyon=0, prot=.1)
    else:
        if arka:
            bacak(c, arka[1], [7, 4.6, 2.9, 2.6], pyon=0, prot=.1)
        kafa(c, *kd, goz=goz, bak=bak, agiz=agiz, kulak=kulak, egik=egik, arkadan=kafa_ark)
    if pati and pati[0] == "yakin":
        bacak(c, pati[1], [4.2, 3.3, 2.8], pyon=0, prot=.1)
    return c


def somun(t, goz="yarim", bak=(2, 0), alcal=0., agiz="", kulak=0):
    """Patileri altına toplamış 'somun ekmek' duruşu."""
    c = Tuval()
    n = s_(t) * .5
    kuyruk(c, bez((30, G - 5), (24, G - 1), (32, G - 2), (43, G - 2.5), 10))
    govde(c, [(36, G - 10 - n), (45, G - 10.5 - n), (54, G - 10)], [9.2, 9.3 + n * .3, 8.6])
    c.parca(ell(37, G - 8, 8, 7.2), R=8, cizgi=((XX + YY * .3) % 6.5 < 2.2) & (YY < G - 7))
    kuyruk(c, bez((28, G - 5), (30, G - 1), (38, G - 2), (47, G - 2.6), 10))
    c.parca(ell(59, G - 2.6, 4.2, 2.3), ton="beyaz", R=3)
    kafa(c, 60, G - 20 - n + alcal, goz=goz, bak=bak, agiz=agiz, kulak=kulak)
    return c


def uyu(t):
    """Kıvrılmış uyku."""
    c = Tuval()
    n = s_(t) * .8
    d = ell(45, G - 10 - n * .6 - KS, 18 + KS * 1.1, 10.4 + n * .6 + KS)
    c.parca(d, R=11, cizgi=(((XX - 45) * .9 + np.abs(YY - (G - 8)) * .35) % 7 < 2.4) & (YY < G - 9),
            beyaz=None)
    c.parca(ell(33.5 - KS * .6, G - 8.5 - KS * .4, 8.5 + KS * .4, 7.9 + KS * .4), R=8,
            cizgi=((XX + YY * .3) % 6.5 < 2.2) & (YY < G - 7))
    kafa(c, 56, G - 9, goz="kapali", bak=(1, 1), on=False)
    kuyruk(c, bez((26, G - 6), (26, G + 1), (42, G - 2), (57, G - 2.6), 14))
    return c


def yan_yat(t, goz="mutlu", bak=(0, 0), patiler=0., agiz="", kuyr=1.):
    """Yan yatıp kendini sevdiren kedi; ön patiler yoğurur gibi hareket eder."""
    c = Tuval()
    n = s_(t) * .5
    w = s_(t) * 4 * kuyr
    kuyruk(c, bez((26, G - 6), (17, G - 1), (12, G - 4), (7, G - 9 - w), 10))
    bacak(c, [(33, G - 8), (40, G - 14 - n), (48, G - 14 + s_(t, 1, .3) * patiler)], [5, 3.6, 2.7], 1, pyon=0, prot=.1)
    pts = [(31, G - 9), (43, G - 9.6 - n), (56, G - 9)]
    govde(c, pts, [8.6, 9 + n * .4, 8.2], karin=False)
    c.parca(np.maximum(ell(46, G - 5.5, 15, 5.4), chain(pts, [8.6, 9, 8.2], 5.)[0] + .6), ton="beyaz", R=7, hat=False)
    bacak(c, [(31, G - 8), (38, G - 5.5), (46, G - 3.0 + s_(t, 1, .1) * patiler * .3)], [6.5, 4., 2.7], pyon=0, prot=.1)
    a, b = s_(t) * patiler, s_(t, 1, .5) * patiler
    # Ön patiler göğsün önünde, karna doğru kıvrık durur (sırttan çıkıyormuş gibi görünmesin);
    # sevilirken sırayla açılıp kapanarak "yoğurur".
    bacak(c, [(56, G - 11.5), (52.5, G - 12.5), (49 - a * .7, G - 11.5 + a * .5)], [3.6, 3., 2.6], pyon=0, prot=.1)
    kafa(c, 67, G - 11 + s_(t, 1, .2) * .6, goz=goz, bak=bak, agiz=agiz, egik=1)
    bacak(c, [(55, G - 7), (51.5, G - 5), (48 - b * .7, G - 3.4 - max(0, b) * .5)], [3.8, 3.1, 2.7], pyon=0, prot=.1)
    return c


def sirtustu(t, oyuncak=False):
    """Sırtüstü: sırt yerde, karın yukarıda. Arka bacaklar kalçadan, ön patiler omuzdan çıkıp havada
    bükülü durur; kafa gövdenin devamında yana yatmıştır (tepesi öne, çenesi göğse bakar), yüzü bize dönüktür."""
    c = Tuval()
    a, b = s_(t), s_(t, 1, .25)
    kuyruk(c, bez((26, G - 6), (17, G - 2), (11, G - 4), (7, G - 9 - a * 3), 10))
    pts = [(33, G - 10), (44, G - 10.5), (54, G - 10)]
    # uzak taraftaki bacaklar
    bacak(c, [(36, G - 15), (34, G - 25), (40, G - 30 - a * 2)], [5.2, 3.8, 2.7], 1, pyon=0, prot=.1)
    bacak(c, [(56, G - 15), (57, G - 25), (62, G - 27 - b * 2)], [3.8, 3.1, 2.7], 1, pyon=0, prot=.1)
    govde(c, pts, [8.6, 9., 8.2], karin=False)
    c.parca(np.maximum(ell(44, G - 15, 14, 5.4), chain(pts, [8.6, 9., 8.2], 5.)[0] + .6), ton="beyaz", hat=False)
    # yakın taraf: arka bacağın dizi yukarıda, patisi sarkık; ön patinin bileği bükülü
    bacak(c, [(32, G - 14), (28, G - 23), (34, G - 27 + a * 2)], [6., 4.2, 2.7], pyon=0, prot=.1)
    kafa(c, 67, G - 10, goz="koca" if oyuncak else "mutlu", aci=90, on=False)
    bacak(c, [(53, G - 14), (52, G - 23), (57, G - 25 + b * 2)], [3.8, 3.1, 2.7], pyon=0, prot=.1)
    return c


def cok(t, goz="koca", salla=1., alcal=0., kulak=-1, bak=(3, 1), kuyy=0, agiz=""):
    """Avına sinen kedi: göğüs yerde, popo yukarıda sallanıyor."""
    c = Tuval()
    w = s_(t) * 1.8 * salla
    ky = G - 16
    kuyruk(c, bez((27 + w, ky - 3), (18, ky - 4), (12, ky - 2), (7, ky - 9 + s_(t, 1, .25) * 4 + kuyy), 12))
    arka_bacak(c, (33 + w, ky + 2), (36, G - 2.5), 1)
    bacak(c, [(56, G - 9), (62, G - 4), (67, G - 2.6)], [4, 3, 2.6], 1)
    govde(c, [(31 + w, ky), (43 + w * .5, G - 13), (56, G - 11)], [8.6, 8, 7.8])
    arka_bacak(c, (31 + w, ky + 2), (34, G - 2.5))
    bacak(c, [(54, G - 8), (59, G - 3.5), (64, G - 2.6)], [4, 3, 2.7])
    kafa(c, 65, G - 18 + alcal, goz=goz, bak=bak, kulak=kulak, agiz=agiz)
    return c


def ger(t):
    """Öne esneme (yoga köpeği değil, yoga kedisi)."""
    k = math.sin(min(1, t * 1.25) * math.pi)
    c = Tuval()
    ky = G - 21 - 2 * k
    oy = G - 21 + 12 * k
    kuyruk(c, bez((29, ky - 3), (22, ky - 9), (18, ky - 14), (21 + s_(t, 2) * 2, ky - 22), 12))
    arka_bacak(c, (34, ky + 3), (36, G - 2.5), 1)
    bacak(c, [(55, oy + 3), (57 + 6 * k, G - 7 + 2 * k), (58 + 13 * k, G - 2.5)], [4, 3, 2.6], 1)
    govde(c, [(33, ky), (43, (ky + oy) / 2 + 2 * k), (54, oy)], [8.4, 7.8, 8])
    arka_bacak(c, (32, ky + 2), (33, G - 2.5))
    bacak(c, [(53, oy + 3), (54 + 6 * k, G - 7 + 3 * k), (55 + 14 * k, G - 2.5)], [4.2, 3.1, 2.7])
    kafa(c, 64 + k, oy - 10 + 1.5 * k, goz="kapali" if k > .4 else "yarim", bak=(3, 0),
         agiz="esne" if k > .85 else "", kulak=1 if k > .6 else 0)
    return c


def kambur(t):
    """Ürkünce sırtını kamburlaştırma."""
    c = Tuval()
    z = s_(t) * .6
    kuyruk(c, bez((33, G - 20), (24, G - 24), (22, G - 34), (26 + z, G - 44), 12))
    on_bacak(c, (54, G - 17), (53, G - 2.5), 1)
    arka_bacak(c, (37, G - 16), (42, G - 2.5), 1)
    govde(c, [(35, G - 19), (44, G - 28 - z), (54, G - 21)], [7.6, 7.8, 7.6])
    arka_bacak(c, (35, G - 16), (38, G - 2.5))
    on_bacak(c, (53, G - 17), (57, G - 2.5))
    kafa(c, 63, G - 26, goz="saskin", bak=(2, 0), agiz="ac", kulak=1)
    return c


def zipla(a, goz="koca", kulak=-1):
    """Havadaki kedi. a: 1 yükseliş, 0 tepe, -1 düşüş."""
    c = Tuval()
    e = a * 7
    ky, oy = G - 26 + e, G - 26 - e
    kuyruk(c, bez((29, ky - 2), (20, ky + 3 * a), (13, ky + 5 * a), (7, ky + 9 * a - 3), 12))
    if a >= 0:
        ar, ar2 = (25, ky + 16), (28, ky + 17)
        on, on2 = (68, oy + 6), (70, oy + 3)
    else:
        ar, ar2 = (31, ky + 17), (35, ky + 17)
        on, on2 = (66, oy + 14), (69, oy + 12)
    arka_bacak(c, (34, ky + 2), ar2, 1)
    bacak(c, [(56, oy + 3), ((57 + on2[0]) / 2, (oy + on2[1]) / 2 + 4), on2], [4, 3, 2.7], 1)
    govde(c, [(32, ky), (43, (ky + oy) / 2 - 1), (55, oy)], [8.2, 7.8, 8])
    arka_bacak(c, (32, ky + 1), ar)
    bacak(c, [(54, oy + 3), ((55 + on[0]) / 2, (oy + on[1]) / 2 + 4), on], [4.2, 3.1, 2.7])
    kafa(c, 66, oy - 7, goz=goz, bak=(3, -1 if a > 0 else 1), kulak=kulak)
    return c


def konus(k):
    """Yere inişte ezilme."""
    return cok(0, goz="acik", salla=0, alcal=2 * k, kulak=0)


def asili(t, goz="saskin"):
    """Enseden tutulmuş: gövde sarkar, patiler öne toplanır."""
    c = Tuval()
    w = s_(t) * 2.2
    y0 = 25
    kuyruk(c, bez((47 + w, y0 + 29), (48 + w, y0 + 41), (57 + w, y0 + 43), (58 + w * 2, y0 + 34), 12))
    bacak(c, [(50 + w * .6, y0 + 29), (56 + w, y0 + 33), (55 + w * 1.3, y0 + 41)], [5, 3.6, 2.6], 1)
    bacak(c, [(51, y0 + 11), (57 + w * .3, y0 + 14), (59 + w * .5, y0 + 20)], [3.6, 3, 2.6], 1)
    pts = [(46, y0 + 6), (45.5 + w * .4, y0 + 18), (46 + w * .8, y0 + 28)]
    govde(c, pts, [7, 7.8, 8.4], karin=False)
    c.parca(np.maximum(ell(51 + w * .5, y0 + 19, 4.4, 13), chain(pts, [7, 7.8, 8.4], 5.)[0] + .6), ton="beyaz", R=6, hat=False)
    bacak(c, [(46 + w * .6, y0 + 29), (50 + w, y0 + 35), (48 + w * 1.4, y0 + 43)], [6, 4, 2.7])
    bacak(c, [(47, y0 + 11), (51 + w * .3, y0 + 15), (52 + w * .6, y0 + 22)], [3.8, 3.1, 2.7])
    kafa(c, 49, y0 + 1, goz=goz, bak=(1, 1), kulak=1 if goz == "saskin" else 0)
    return c


def sarki(t):
    """Tüye tutunmuş: ön patiler başının üstünde tüyü kavrar, gövde aşağı sarkar. Ayaklar yere değerken
    uzanmış, havadayken asılı durur. Patilerin tuttuğu nokta ayak ucunun 3.5 sağında, 62 üstündedir."""
    c = Tuval()
    w = s_(t) * 1.6
    y0 = 31
    kuyruk(c, bez((47 + w, y0 + 29), (48 + w, y0 + 40), (56 + w, y0 + 42), (58 + w * 2, y0 + 34), 12))
    bacak(c, [(50 + w * .6, y0 + 29), (53 + w, y0 + 36), (53 + w * 1.2, y0 + 43.5)], [5, 3.6, 2.6], 1)
    bacak(c, [(51, y0 + 9), (53.5, y0 - 2), (51, y0 - 13)], [3.6, 3, 2.6], 1, pyon=0, prot=.1)
    pts = [(46, y0 + 6), (45.5 + w * .4, y0 + 18), (46 + w * .8, y0 + 28)]
    govde(c, pts, [7, 7.8, 8.4], karin=False)
    c.parca(np.maximum(ell(51 + w * .5, y0 + 19, 4.4, 13), chain(pts, [7, 7.8, 8.4], 5.)[0] + .6),
            ton="beyaz", R=6, hat=False)
    bacak(c, [(46 + w * .6, y0 + 29), (48 + w, y0 + 36), (47 + w * 1.2, y0 + 43.5)], [6, 4, 2.7])
    kafa(c, 49, y0 + 1, goz="deli", bak=(0, -2), kulak=1, on=False)
    bacak(c, [(47, y0 + 9), (45.5, y0 - 2), (48.5, y0 - 13)], [3.8, 3.1, 2.7], pyon=0, prot=.1)
    return c


def tirman(t, goz="acik", bak=(2, -1), dur=False):
    """Sağdaki duvara tırmanma. Duvar x = 68 çizgisinde."""
    c = Tuval()
    a = 0 if dur else s_(t)
    b = 0 if dur else s_(t, 1, .5)
    x = 53
    top = 34
    sw = s_(t) * 3
    kuyruk(c, bez((x - 1, top + 26), (x - 8, top + 34), (x - 12, top + 38), (x - 14 + sw, top + 45 if not dur else top + 43), 12))
    bacak(c, [(x + 3, top + 3), (x + 9, top + 1 - b * 3), (66, top - 4 - b * 5)], [4, 3, 2.6], 1, pyon=0, prot=.1)
    bacak(c, [(x + 2, top + 22), (x + 9, top + 22 - a * 3), (65.5, top + 28 - a * 5)], [5.5, 3.6, 2.6], 1, pyon=0, prot=.1)
    pts = [(x - KS * .5, top + 24), (x + .5 - KS * .5, top + 12), (x + 1.5 - KS * .2, top)]
    d, u, v = chain(pts, [8.2 + KS, 7.8 + KS, 7.6 + KS * .5], 5.)
    c.parca(d, R=9, cizgi=((u % 7) < 2.6) & (XX < x + 1), beyaz=XX > x + 5)
    bacak(c, [(x + 1, top + 23), (x + 8, top + 21 - b * 3), (65.5, top + 26 - b * 5)], [6.4, 4, 2.7], pyon=0, prot=.1)
    kafa(c, x + 3, top - 9, goz=goz, bak=bak)
    bacak(c, [(x + 2, top + 5), (x + 8, top + 2 - a * 3), (66, top - 2 - a * 5)], [4.2, 3.2, 2.7], pyon=0, prot=.1)
    return c


def uzan(t, goz="koca"):
    """Arka ayakları üzerinde dikilip yukarıya pati atma."""
    c = Tuval()
    a, b = s_(t), s_(t, 1, .5)
    kuyruk(c, bez((35, G - 9), (24, G - 5), (17, G - 6), (13, G - 14 - a * 2), 12))
    arka_bacak(c, (43, G - 14), (47, G - 2.5), 1)
    bacak(c, [(51, G - 32), (57, G - 39 - a * 3), (59, G - 48 - a * 6)], [4, 3.2, 2.8], 1, pyon=0, prot=.1)
    pts = [(40, G - 14), (45, G - 24), (49, G - 33)]
    govde(c, pts, [8.8, 8.2, 7.2], karin=False)
    c.parca(np.maximum(ell(51, G - 23, 5, 13, .35), chain(pts, [8.8, 8.2, 7.2], 5.)[0] + .6), ton="beyaz", R=6, hat=False)
    arka_bacak(c, (39, G - 13), (42, G - 2.5))
    kafa(c, 52, G - 45, goz=goz, bak=(2, -2), kulak=-1)
    bacak(c, [(48, G - 31), (56, G - 34 - b * 3), (63, G - 42 - b * 6)], [4.2, 3.3, 2.8], pyon=0, prot=.1)
    return c


def asagi_bak(t, goz="acik"):
    """Kenardan aşağı bakma: ön patiler kenarda, kafa sarkık."""
    c = Tuval()
    w = s_(t)
    ky = G - 19
    kuyruk(c, bez((28, ky - 3), (19, ky - 5), (15, ky - 12), (17 + w * 3, ky - 21), 12))
    arka_bacak(c, (33, ky + 3), (36, G - 2.5), 1)
    bacak(c, [(56, G - 10), (61, G - 6), (63, G - 2.6)], [4, 3, 2.6], 1)
    govde(c, [(31, ky), (43, G - 16), (55, G - 13)], [8.4, 8, 7.8])
    arka_bacak(c, (31, ky + 2), (34, G - 2.5))
    bacak(c, [(54, G - 9), (58, G - 5), (60, G - 2.6)], [4, 3, 2.7])
    kafa(c, 67, G - 12 + w * .7, goz=goz, bak=(2, 2))
    return c


def insan_otur(t, mod="bos", goz="acik"):
    """Çok şişman kedi insan gibi poposunun üstünde oturur: gövde dik, göbek kat kat, arka ayaklar önde
    açık, bir ön patisi arkada yere dayanıp gövdeyi dik tutar. mod: bos (oturuyor), pati (patisini
    yalıyor), yuz (yüzünü yıkıyor), bacak (göbeğini / bacağını yalıyor), sirt (omzunu yalıyor)."""
    c = Tuval()
    a = s_(t)
    n = s_(t) * .5 if mod == "bos" else 0.
    k = KS
    kuyruk(c, bez((33, G - 4), (24, G - 1), (18, G - 3), (13, G - 9 - (s_(t) * 1.5 if mod == "bos" else a)), 10))
    kalk = 2.5 + a * 1.5 if mod == "bacak" else 0.
    # uzaktaki arka bacak: havada, dışa açık
    bacak(c, [(54, G - 10), (63, G - 12 - kalk * .4), (70, G - 16 - kalk)], [5.4, 4.2, 3.], 1, pati=(2.7, 3.9), pyon=0)
    seritler = ((YY + XX * .35) % 6.5 < 2.2) & (XX < 40)
    # göbek katları: sırt dik durur, katlar öne doğru taşar. Önce alt kat çizilir; üstüne binen her kat
    # alttakine gölge düşürür ve önde bir çentik bırakır (kat izi).
    ry0 = 10.4 + k * .1
    rx0 = 12.6 + k * .5
    c.parca(ell(33.5 + rx0, G - .6 - ry0, rx0, ry0), R=10, cizgi=seritler,
            beyaz=ell(56, G - 10, 7.5 + k * .3, 7.5) < 0)
    rx1 = 9.6 + k * .42
    c.parca(ell(34.5 + rx1, G - 21 - k * .3 - n * .5, rx1, 7.4 + k * .12), R=9, cizgi=seritler,
            beyaz=ell(53 + k * .3, G - 21 - k * .3, 5.2 + k * .25, 5.6) < 0)
    c.parca(ell(42.5, G - 30.5 - k * .45 - n, 7.8 + k * .12, 6.6), R=8, cizgi=seritler,
            beyaz=ell(48.5, G - 30 - k * .45, 3.6, 4.6) < 0)
    # kat izleri: üstteki katın alt kenarı boyunca, önde, koyu bir çizgi
    for cx_, cy_, rx_, ry_, a0, a1 in ((34.5 + rx1, G - 21 - k * .3 - n * .5, rx1, 7.4 + k * .12, 18, 80),
                                       (42.5, G - 30.5 - k * .45 - n, 7.8 + k * .12, 6.6, 25, 75)):
        for derece in range(a0, a1, 4):
            q = math.radians(derece)
            x_, y_ = cx_ + math.cos(q) * (rx_ + .4), cy_ + math.sin(q) * (ry_ + .4)
            beyaz_mi = (x_ - 55) ** 2 / (8 + k * .3) ** 2 + (y_ - (G - 16)) ** 2 / 144 < 1
            c.px(x_, y_, P["beyaz"][3] if beyaz_mi else P["kurk"][4])
    ky = G - 41.5 - k * .5 - n                                     # kafanın yüksekliği
    oy = G - 30 - k * .45 - n                                      # omuz
    # yakındaki arka bacak: yerde öne uzanmış, tabanı bize dönük
    if mod == "bacak":
        ayak = (69, G - 12 - kalk * 1.6)
        bacak(c, [(56, G - 7), (64, G - 8 - kalk * .6), ayak], [5.6, 4.4, 3.2], pati=(2.9, 4.1), pyon=0)
    else:
        ayak = (70.5, G - 5.6)
        bacak(c, [(56, G - 6), (64, G - 4.8), ayak], [5.6, 4.4, 3.2], pati=(2.9, 4.1), pyon=0)
    for dx, dy in ((0, -2), (-1, 0), (1, 0), (0, 2)):              # patik yastıkçıkları
        c.px(ayak[0] + dx, ayak[1] + dy, P["burun"])
    # yere dayanan ön pati: gövdeyi dik tutan "el"
    bacak(c, [(38, oy + 2), (31 - k * .25, G - 14), (28.5 - k * .45, G - 2.6)], [4., 3.2, 2.7], pyon=-1)
    el = {"bos": [(46, oy + 1), (54, oy + 5), (57 + k * .45, oy + 10 + n)],         # göbeğinin üstünde duruyor
          "bacak": [(46, oy + 1), (54, oy + 5), (57 + k * .45, oy + 10)],
          "sirt": [(46, oy + 1), (54, oy + 5), (57 + k * .45, oy + 10)],
          "pati": [(46, oy), (56, oy - 1), (58, oy - 9 - a * .8)],                 # ağzına götürmüş
          "yuz": [(46, oy), (58, oy - 4), (59 - max(0, -a), oy - 16 - a * 4)]}[mod]
    if mod == "bos":
        kafa(c, 46, ky, goz=goz, bak=(3, 0))
    elif mod == "pati":
        kafa(c, 47, ky + 2 + a, goz="kapali", bak=(3, 1), agiz="dil" if a > 0 else "dil2")
    elif mod == "yuz":
        kafa(c, 47, ky + 2 + a * .6, goz="kapali", bak=(1, 1), kulak=0, egik=1 if a > 0 else 0)
    elif mod == "bacak":
        kafa(c, 52 + a * .8, ky + 6 + a * 1.5, goz="kapali", bak=(4, 2), agiz="dil" if a > 0 else "dil2", egik=1)
    else:
        kafa(c, 37, ky + 6 + a * 2, goz="kapali", bak=(-4, 2), agiz="dil" if a > 0 else "dil2", egik=-1)
    bacak(c, el, [4., 3.2, 2.8], pyon=0, prot=.1)
    return c


def otur_bos(t, goz):
    """Boşta oturma: en şişman aşamada insan gibi oturur."""
    return insan_otur(t, "bos", goz) if KILO >= 4 else otur(t, goz=goz)


def arka_ayak(f):
    """Yalanırken havaya kaldırılan arka bacak."""
    return [(41, G - 9), (50, G - 14), (57, G - 24 + f), (61, G - 34 + f)]


def yala_bacak(t):
    if KILO >= 3:
        return insan_otur(t, "bacak")
    a = s_(t)
    c = Tuval()
    kuyruk(c, bez((33, G - 4), (22, G - 1), (15, G - 3), (10, G - 8 - a), 10))
    # popo üstünde oturup bacağını dikmiş, kafası bacağa eğik
    bacak(c, [(38, G - 14), (32, G - 8), (30, G - 2.6)], [4, 3, 2.6], 1, pyon=-1)
    pts = [(44, G - 9), (40, G - 17), (41, G - 24)]
    govde(c, pts, [9.6, 9, 7.4], karin=False)
    c.parca(np.maximum(ell(48, G - 14, 5.2, 9), chain(pts, [9.6, 9, 7.4], 5.)[0] + .6), ton="beyaz", R=6, hat=False)
    bacak(c, [(47, G - 6), (56, G - 3.6), (63, G - 3)], [5.4, 3.4, 2.6], pyon=1)
    bacak(c, [(47, G - 9), (56, G - 17), (62, G - 28), (65, G - 38)], [7, 4.6, 3., 2.7], pyon=0, prot=.1)
    popo(c, 51, G - 6)                                # bacak kalkınca görünen yer
    kafa(c, 49 + a * .8, G - 28 + a * 2, goz="kapali", bak=(4, 2), agiz="dil" if a > 0 else "dil2", kulak=0, egik=1)
    return c


def yala_pati(t):
    if KILO >= 3:
        return insan_otur(t, "pati")
    a = s_(t)
    return otur(0, goz="kapali", bak=(3, 1), agiz="dil" if a > 0 else "dil2", kafad=(0, 2 + a), nefes=False,
                pati=("yakin", [(52, G - 20), (61, G - 20), (63, G - 28 - a * .8)]))


def yuz_yika(t):
    if KILO >= 3:
        return insan_otur(t, "yuz")
    a = s_(t)
    return otur(0, goz="kapali", bak=(1, 1), kafad=(0, 2 + a * .6), nefes=False, egik=1 if a > 0 else 0,
                kulak=0, pati=("yakin", [(52, G - 20), (64, G - 25), (65 - max(0, -a), G - 38 - a * 5)]))


def yala_sirt(t):
    """Kafasını ensesinin arkasına çevirip sırtını yalama."""
    if KILO >= 3:
        return insan_otur(t, "sirt")
    a = s_(t)
    return otur(0, goz="kapali", bak=(-4, 2), agiz="dil" if a > 0 else "dil2", kafad=(-16, 7 + a * 2), nefes=False,
                egik=-1)


def kasin(t):
    a = s_(t)
    return otur(0, goz="sik" if a > 0 else "kapali", bak=(1, 1), kafad=(-1, 3 + a * .7), nefes=False, egik=1, kulak=0,
                arka=("on", [(41, G - 9), (49, G - 13), (61, G - 17 + a * 2), (66, G - 29 + a * 4)]))


def pati_at(t, goz="koca"):
    k = max(0, s_(t, 1, -.05))
    return otur(0, goz=goz, bak=(3, 1), kafad=(2, 3), nefes=False, kulak=-1,
                pati=("yakin", [(52, G - 20), (60, G - 20 - k * 4), (66 + k * 3, G - 8 - k * 16)]))


def yogur(t):
    a, b = max(0, s_(t)), max(0, s_(t, 1, .5))
    c = Tuval()
    kuyruk(c, bez((31, G - 5), (21, G - 1), (14, G - 5), (12, G - 13 - s_(t) * 2), 10))
    bacak(c, [(57, G - 15), (61, G - 8 - b * 3), (64, G - 2.5 - b * 5)], [4, 3, 2.7], 1)
    govde(c, [(37, G - 10), (46, G - 14), (54, G - 18)], [9.2, 8.8, 8])
    c.parca(ell(38, G - 9, 8.4, 8), R=8, cizgi=((XX + YY * .4) % 6.5 < 2.2) & (YY < G - 7) & (XX < 42))
    bacak(c, [(39, G - 3), (45, G - 2.5)], [2.7, 2.5], desen=False)
    bacak(c, [(54, G - 14), (57, G - 8 - a * 3), (59, G - 2.5 - a * 5)], [4.2, 3.1, 2.8])
    kafa(c, 61, G - 30 + s_(t, 2) * .5, goz="mutlu", bak=(2, 1))
    return c


def esne(t):
    k = math.sin(t * math.pi)
    a = "esne" if k > .55 else ("ac" if k > .3 else "")
    return otur(0, goz="sik" if k > .55 else "yarim", bak=(2, -1 if k > .5 else 0), agiz=a, kafad=(0, -k),
                kulak=1 if k > .55 else 0, nefes=False)


def sersem(i, t):
    """Başı dönmüş: gözler ayrı yönlere döner, kafa sallanır, tepesinde yıldızlar uçuşur."""
    a = s_(t)
    c = otur(0, goz=(f"sersem{i % 8}", f"sersem{(i + 4) % 8}"), bak=(2, 0), kafad=(a * 2.5, abs(a) * 1.2),
             egik=1 if a > .3 else -1 if a < -.3 else 0, kulak=1, nefes=False, agiz="ac" if i % 4 == 0 else "",
             kuy=bez((34, G - 5), (22, G - 1), (16, G - 4), (13 + a * 2, G - 9), 10))
    mx, my = 57 + a * 2.5, G - 57
    for k in range(3):
        aci = TAU * (t + k / 3)
        x, y = round(mx + 12 * math.cos(aci)), round(my + 3 * math.sin(aci))
        if math.sin(aci) >= 0:                   # öndeki yıldız: artı biçiminde
            for dx, dy in ((0, 0), (1, 0), (-1, 0), (0, 1), (0, -1)):
                c.px(x + dx, y + dy, "#fff6c0" if (dx, dy) == (0, 0) else "#ffd84a", True)
        else:
            c.px(x, y, "#d9a520", True)
    return c


def ye(t):
    """Mama yerken: göğüs yerde, kafa kabın içinde, çiğniyor."""
    a = s_(t, 2)
    return cok(t, goz="kapali", salla=0, alcal=7 + a * 1.3, kulak=0, bak=(3, 2), agiz="ac" if a > 0 else "")


def kazi(t):
    """Tırnak törpüleme: göğüs alçakta, popo havada, ön patiler sırayla yeri kazır."""
    a, b = s_(t), s_(t, 1, .5)
    k = .75
    c = Tuval()
    ky, oy = G - 21 - 2 * k, G - 21 + 12 * k
    kuyruk(c, bez((29, ky - 3), (22, ky - 9), (18, ky - 14), (21 + s_(t, .5) * 3, ky - 22), 12))
    arka_bacak(c, (34, ky + 3), (36, G - 2.5), 1)
    bacak(c, [(55, oy + 3), (60, G - 6.5), (66 + a * 4.5, G - 2.5)], [4, 3, 2.6], 1)
    govde(c, [(33, ky), (43, (ky + oy) / 2 + 2 * k), (54, oy)], [8.4, 7.8, 8])
    arka_bacak(c, (32, ky + 2), (33, G - 2.5))
    bacak(c, [(53, oy + 3), (58, G - 6.5), (64 + b * 4.5, G - 2.5)], [4.2, 3.1, 2.7])
    kafa(c, 62, oy - 10 + abs(a) * .8, goz="yarim", bak=(3, 1), kulak=0)
    return c


def top_don(t):
    """Top gibi yuvarlanmış, kendi çevresinde dönen kedi: açılışta ve kapanışta."""
    c = Tuval()
    r = 12. + KS * .6
    cx, cy = 46., G - 7. - r               # kulak ve kuyruk dönerken yerin altına girmesin
    a = TAU * t
    kuyruk(c, [(cx + math.cos(a + math.pi + .22 * k) * (r - 2 + k * 1.3),
                cy + math.sin(a + math.pi + .22 * k) * (r - 2 + k * 1.3)) for k in range(6)])
    for s in (-.4, .4):                              # kulaklar topla birlikte döner
        eksik = P.get("kulaksiz", 0)
        if eksik == 2 or (eksik == 1 and s < 0):
            continue
        ea = a + s
        eb, ee = P.get("kulak_boy", 1.), P.get("kulak_en", 1.)
        tx, ty = cx + math.cos(ea) * (r - 2), cy + math.sin(ea) * (r - 2)
        ux, uy = cx + math.cos(ea) * (r - 2 + 8.5 * eb), cy + math.sin(ea) * (r - 2 + 8.5 * eb)
        yx, yy_ = math.cos(ea + math.pi / 2) * 3.4 * ee, math.sin(ea + math.pi / 2) * 3.4 * ee
        c.parca(poly([(tx - yx, ty - yy_), (tx + yx, ty + yy_), (ux, uy)]) - .5, hat=False)
    X, Y = XX - cx, YY - cy
    sarmal = ((np.arctan2(Y, X) - a + np.hypot(X, Y) * .3) % (TAU / 3)) < .55
    c.parca(ell(cx, cy, r, r), cizgi=sarmal, hat=False)
    return c


def on_otur(bak=(0, 0), goz="koca", kulak=-1):
    """Önden görünüş: imleç tepesinden ya da altından geçerken kedi dönüyormuş gibi görünsün diye."""
    c = Tuval()
    kuyruk(c, bez((52, G - 5), (61, G - 1), (67, G - 5), (66, G - 13), 10))
    c.parca(ell(38.5 - KS * .9, G - 6.5, 5.6, 6.2), hat=False)          # arka bacaklar iki yanda
    c.parca(ell(53.5 + KS * .9, G - 6.5, 5.6, 6.2), hat=False)
    d = smin(ell(46, G - 11 - KS * .3, 10.2 + KS * 1.2, 10.5 + KS * .3), ell(46, G - 21, 7.6 + KS * .6, 9), 4.)
    ax = np.abs(XX - 46)
    c.parca(d, beyaz=ell(46, G - 18, 4.6, 8.5) < 0, cizgi=(ax > 5.5) & ((YY + ax * .5) % 6 < 2.2), hat=False)
    for x in (42.5, 49.5):
        bacak(c, [(x, G - 15), (x, G - 8), (x, G - 2.5)], [3.4, 3., 2.6], pyon=0)
    kafa(c, 46, G - 36, goz=goz, bak=bak, kulak=kulak)
    return c


def on_ayakta(goz="acik", arkadan=False):
    """Ayakta, tam karşıdan (ya da arkadan) görünüş: yön değiştirirken araya giren kare."""
    c = Tuval()
    if not arkadan:
        kuyruk(c, bez((48, G - 20), (55, G - 24), (58, G - 32), (56, G - 40), 10))     # kuyruk arkada, dik
    for x in (40.5, 51.5):                                   # arkadaki bacak çifti
        bacak(c, [(x, G - 13), (x, G - 7), (x, G - 2.5)], [3.6, 3., 2.6], 1, pyon=0)
    ax = np.abs(XX - 46)
    c.parca(ell(46, G - 16.5 + KS * .3, 8.8 + KS * 1.1, 8.2 + KS * .6),
            beyaz=None if arkadan else ell(46, G - 15, 4.4, 6.5) < 0,
            cizgi=(ax > 5) & ((YY + ax * .5) % 6 < 2.2), hat=False)
    for x in (42.5, 49.5):                                   # öndeki bacak çifti
        bacak(c, [(x, G - 13), (x, G - 7), (x, G - 2.5)], [3.4, 3., 2.6], pyon=0)
    if arkadan:
        kafa(c, 46, G - 29, arkadan=True)
        kuyruk(c, bez((46, G - 18), (45, G - 26), (48, G - 33), (47, G - 41), 10))     # kuyruk bize yakın, dik
        popo(c, 45, G - 14)
    else:
        kafa(c, 46, G - 29, goz=goz)
    return c


def donus(i, goz="acik", arkadan=False):
    """Yön değiştirme: 0 çapraz (gövde yandan, kafa bize ya da öteye dönük), 1 tam karşıdan / arkadan."""
    if i == 0:
        return yuru(.1, goz=goz, bak=(0, 0), ark=arkadan, kafay=1)
    return on_ayakta(goz, arkadan)


def don(i):
    """İmleci izleyerek dönme: 9 kare, tepeden (0) yana (4) ve alta (8). Sol yarı bunların aynasıdır."""
    if i in (0, 1):
        return on_otur(bak=((0, -3), (2, -3))[i])
    if i in (7, 8):
        return on_otur(bak=((2, 2), (0, 3))[i - 7])
    bak, kafad = {2: ((3, -2), (1, -1)), 3: ((4, -1), (1, 0)), 4: ((4, 0), (2, 1)),
                  5: ((4, 1), (2, 2)), 6: ((3, 2), (2, 3))}[i]
    return otur(0, goz="koca", bak=bak, kulak=-1, kafad=kafad, nefes=False)


def kaka(i, t):
    """Kumda: çömelmiş, kuyruk dik havada, yüz ciddi; arada bir ıkınır."""
    a = s_(t, 2)
    return otur(0, goz="sik" if i % 4 in (1, 2) else "kapali", bak=(2, 1), kafad=(0, 1.5 + a * .7), nefes=False,
                kulak=1 if i % 4 in (1, 2) else 0,
                kuy=bez((34, G - 7), (27, G - 12), (26, G - 22), (29 + a * .6, G - 31), 10))


def goz_kirp(i, n, normal="acik"):
    return {n - 2: "yarim", n - 1: "kapali"}.get(i, normal)


# ad: (kare sayısı, fps, tekrar, kare fonksiyonu(i, t))
ANIM = {
    "otur": (12, 7, True, lambda i, t: otur_bos(t, goz_kirp(i, 12))),
    "etrafa_bak": (12, 4, True, lambda i, t: otur(t, bak=[(2, 0), (4, 0), (4, 0), (4, -1), (2, -1), (0, -1), (-3, -1),
                   (-4, 0), (-4, 0), (-4, 1), (-1, 1), (1, 0)][i], kulak=-1 if i in (3, 4, 7, 8) else 0)),
    "yuru": (8, 11, True, lambda i, t: yuru(t)),
    "kos": (6, 15, True, lambda i, t: yuru(t, kos=True)),
    "av_kos": (6, 16, True, lambda i, t: yuru(t, kos=True, goz="koca", kulak=-1)),
    "deli_kos": (6, 17, True, lambda i, t: yuru(t, kos=True, goz="deli", kulak=-1)),
    "deli_sin": (6, 15, True, lambda i, t: cok(t, goz="deli")),
    "deli_atla": (1, 1, True, lambda i, t: zipla(.55, goz="deli")),
    "av_farket": (4, 8, True, lambda i, t: otur(t, goz="acik", bak=(3, 0), kulak=-1)),
    "av_sin": (6, 13, True, lambda i, t: cok(t)),
    "av_atla": (1, 1, True, lambda i, t: zipla(.55)),
    "av_uzan": (6, 13, True, lambda i, t: uzan(t)),
    "pati_at": (6, 13, True, lambda i, t: pati_at(t)),
    "zipla": (1, 1, True, lambda i, t: zipla(1, goz="acik", kulak=0)),
    "havada": (1, 1, True, lambda i, t: zipla(0, goz="acik", kulak=0)),
    "dus": (1, 1, True, lambda i, t: zipla(-1, goz="saskin", kulak=0)),
    "kon": (3, 12, False, lambda i, t: konus([1, 1.5, .5][i])),
    "somun": (8, 4, True, lambda i, t: somun(t, goz=goz_kirp(i, 8, "yarim" if i > 3 else "acik"))),
    "uyukla": (8, 4, True, lambda i, t: somun(t, goz="kapali", alcal=1.5)),
    "uyu": (6, 3, True, lambda i, t: uyu(t)),
    "yan_yat": (8, 5, True, lambda i, t: yan_yat(t, goz=goz_kirp(i, 8, "yarim"), bak=(1, 0))),
    "sevil": (8, 8, True, lambda i, t: yan_yat(t, patiler=2.2)),
    "yuvarlan": (6, 7, True, lambda i, t: sirtustu(t)),
    "tekmele": (6, 14, True, lambda i, t: sirtustu(t, True)),
    "yala_pati": (6, 8, True, lambda i, t: yala_pati(t)),
    "yuz_yika": (6, 8, True, lambda i, t: yuz_yika(t)),
    "yala_bacak": (6, 8, True, lambda i, t: yala_bacak(t)),
    "yala_sirt": (6, 8, True, lambda i, t: yala_sirt(t)),
    "kasin": (4, 16, True, lambda i, t: kasin(t)),
    "ger": (12, 8, False, lambda i, t: ger(t)),
    "esne": (10, 7, False, lambda i, t: esne((i + .5) / 10)),
    "yogur": (8, 8, True, lambda i, t: yogur(t)),
    "kambur": (4, 10, True, lambda i, t: kambur(t)),
    "miyav": (6, 7, False, lambda i, t: otur(0, agiz="ac" if 0 < i < 5 else "", bak=(2, -1), nefes=False)),
    "asili": (6, 7, True, lambda i, t: asili(t)),
    "asili_sakin": (6, 4, True, lambda i, t: asili(t, goz="yarim")),
    "tirman": (6, 10, True, lambda i, t: tirman(t)),
    "tutun": (6, 4, True, lambda i, t: tirman(t, dur=True, bak=(-3, 1), goz=goz_kirp(i, 6))),
    "tirmala": (6, 12, True, lambda i, t: uzan(t, goz="yarim")),
    "asagi_bak": (8, 5, True, lambda i, t: asagi_bak(t, goz=goz_kirp(i, 8))),
    "sersem": (8, 9, True, sersem),
    "ye": (6, 7, True, lambda i, t: ye(t)),
    "kazi": (6, 13, True, lambda i, t: kazi(t)),
    "don": (9, 1, True, lambda i, t: don(i)),
    "kaka": (8, 6, True, kaka),
    "sarki": (6, 6, True, lambda i, t: sarki(t)),
    "donus_on": (2, 1, True, lambda i, t: donus(i)),
    "donus_on_av": (2, 1, True, lambda i, t: donus(i, "koca")),
    "donus_on_deli": (2, 1, True, lambda i, t: donus(i, "deli")),
    "donus_arka": (2, 1, True, lambda i, t: donus(i, arkadan=True)),
    "deli_uzan": (6, 15, True, lambda i, t: uzan(t, goz="deli")),
    "deli_pati": (6, 15, True, lambda i, t: pati_at(t, goz="deli")),
    "top_don": (8, 18, True, lambda i, t: top_don(t)),
}

# ---------------------------------------------------------------- efektler ve oyuncak
YAZI = {
    "g": [".....", ".....", ".###.", "#..#.", "#..#.", ".###.", "...#.", ".##.."],
    "r": [".....", ".....", "#.##.", "##...", "#....", "#....", ".....", "....."],
    "m": [".....", ".....", "####.", "#.#.#", "#.#.#", "#.#.#", ".....", "....."],
    "i": ["#", ".", "#", "#", "#", "#", ".", "."],
    "y": [".....", ".....", "#..#.", "#..#.", "#..#.", ".###.", "...#.", ".##.."],
    "a": [".....", ".....", ".###.", "#..#.", "#..#.", ".####", ".....", "....."],
    "v": [".....", ".....", "#...#", "#...#", ".#.#.", "..#..", ".....", "....."],
    "z": [".....", ".....", "####.", "..#..", ".#...", "####.", ".....", "....."],
    "Z": ["#####", "...#.", "..#..", ".#...", "#####", ".....", ".....", "....."],
    "p": [".....", ".....", "###..", "#..#.", "#..#.", "###..", "#....", "#...."],
    "u": [".....", ".....", "#..#.", "#..#.", "#..#.", ".###.", ".....", "....."],
    "e": [".....", ".....", ".##..", "####.", "#....", ".###.", ".....", "....."],
    "o": [".....", ".....", ".##..", "#..#.", "#..#.", ".##..", ".....", "....."],
    "w": [".....", ".....", "#...#", "#.#.#", "#.#.#", ".#.#.", ".....", "....."],
    "s": [".....", ".....", ".###.", "##...", "..##.", "###..", ".....", "....."],
    "c": [".....", ".....", ".###.", "#....", "#....", ".###.", ".....", "....."],
    "h": ["#....", "#....", "###..", "#..#.", "#..#.", "#..#.", ".....", "....."],
    "n": [".....", ".....", "###..", "#..#.", "#..#.", "#..#.", ".....", "....."],
    "k": ["#....", "#....", "#..#.", "###..", "#.#..", "#..#.", ".....", "....."],
    "l": ["#", "#", "#", "#", "#", "#", ".", "."],
    ".": [".", ".", ".", ".", ".", "#", ".", "."],
    "x": [".....", ".....", "#..#.", ".##..", ".##..", "#..#.", ".....", "....."],
    "+": [".....", "..#..", "..#..", "#####", "..#..", "..#..", ".....", "....."],
    "-": [".....", ".....", ".....", "####.", ".....", ".....", ".....", "....."],
    "0": [".##..", "#..#.", "#..#.", "#..#.", "#..#.", ".##..", ".....", "....."],
    "1": [".#...", "##...", ".#...", ".#...", ".#...", "###..", ".....", "....."],
    "2": ["###..", "...#.", "..#..", ".#...", "#....", "####.", ".....", "....."],
    "5": ["####.", "#....", "###..", "...#.", "...#.", "###..", ".....", "....."],
    "!": ["##", "##", "##", "##", "..", "##", "..", ".."],
    "?": [".###.", "#...#", "...#.", "..#..", ".....", "..#..", ".....", "....."],
    " ": ["..."] * 8,
}


def yazi(s, renk="#fff6e4", kontur="#43201a"):
    satir = [""] * 8
    for ch in s:
        for i, r in enumerate(YAZI[ch]):
            satir[i] += r.rstrip() .ljust(len(r), ".") + ("." if not r.endswith(".") or ch == " " else "")
        w = max(map(len, satir))
        satir = [r.ljust(w, ".") for r in satir]
    m = np.array([[ch == "#" for ch in r] for r in satir])
    return konturla(m, lambda x, y: renk, kontur)


def konturla(m, renk, kontur, kose=True):
    m = np.pad(m, 1)
    e = komsu(m)
    if kose:
        e = komsu(e) & (np.roll(m, (1, 1), (0, 1)) | np.roll(m, (1, -1), (0, 1)) | np.roll(m, (-1, 1), (0, 1))
                        | np.roll(m, (-1, -1), (0, 1))) | e
    out = np.zeros((*m.shape, 4), np.uint8)
    out[e] = (*hexc(kontur), 255)
    for y, x in zip(*np.nonzero(m)):
        out[y, x] = (*hexc(renk(x, y)), 255)
    return Image.fromarray(out, "RGBA")


def kalp():
    r = [".##.##.", "#######", "#######", ".#####.", "..###..", "...#..."]
    m = np.array([[ch == "#" for ch in s] for s in r])
    return konturla(m, lambda x, y: "#ffb3c0" if (x, y) in ((2, 2), (3, 2), (2, 3)) else "#f0607c", "#5a1a2c")


def puf(i, kat=1.):
    """Puf bulutu, 6 kare. kat=1: oyuncak için 32x32; daha büyüğü kedinin gelip gitmesi için."""
    B = int(32 * kat)
    m = B / 2
    r0 = [5, 9, 11, 13, 14, 15][i] * kat
    r1 = [6, 5.5, 5, 4, 2.6, 1.3][i] * kat
    yy, xx = np.mgrid[0:B, 0:B] + .5
    d = np.full((B, B), 99.)
    if i < 2:
        d = np.hypot(xx - m, yy - m) - (7 + i) * kat
    for k in range(7):
        a = TAU * (k / 7 + i * .02)
        d = np.minimum(d, np.hypot(xx - m - math.cos(a) * (r0 - r1 * .5),
                                   yy - m - math.sin(a) * (r0 - r1 * .5) * .85) - r1)
    out = np.zeros((B, B, 4), np.uint8)
    out[d < 0] = (*hexc("#b9b3c6"), 255)
    out[d < -.9] = (*hexc("#e6e2ee"), 255)
    out[(d < -1.8) & (yy < (18 + i) * kat)] = (*hexc("#ffffff"), 255)
    return Image.fromarray(out, "RGBA")


def yumak(i):
    """Yün yumağı, 8 dönme karesi, 16x16."""
    a = TAU * i / 8
    yy, xx = np.mgrid[0:16, 0:16] + .5 - 8
    r = np.hypot(xx, yy)
    x, y = xx * math.cos(a) + yy * math.sin(a), -xx * math.sin(a) + yy * math.cos(a)
    out = np.zeros((16, 16, 4), np.uint8)
    out[r < 7.6] = (*hexc("#4a1836"), 255)
    ic = r < 6.7
    isik = -xx * .5 - yy * .8
    ton = np.where(isik > 2.6, 0, np.where(isik > -2.4, 1, 2))
    pal = np.array([hexc("#ff9db8"), hexc("#ea5f8b"), hexc("#bf3d70")], np.uint8)
    # iki yönde sarılmış iplikler
    g1 = (x > 0) & ((np.hypot(x + 6, y) % 3) < 1.)
    g2 = (x <= 0) & (((y + x * .4) % 3) < 1.)
    out[ic, :3] = pal[ton][ic]
    kk = ic & (g1 | g2)
    out[kk, :3] = pal[np.minimum(ton + 1, 2)][kk]
    kk &= ton == 2
    out[kk, :3] = hexc("#96295a")
    out[ic, 3] = 255
    return Image.fromarray(out, "RGBA")


def top(i):
    """Renkli top, 8 dönme karesi, 16x16."""
    a = TAU * i / 8
    yy, xx = np.mgrid[0:16, 0:16] + .5 - 8
    r = np.hypot(xx, yy)
    dil = ((np.arctan2(yy, xx) - a) % TAU / (TAU / 6)).astype(int)
    isik = -xx * .5 - yy * .8
    pal = np.array([[hexc("#7fd4ff"), hexc("#3aa0e8"), hexc("#2470b8")],
                    [hexc("#fff3a0"), hexc("#ffd23f"), hexc("#d99a1c")],
                    [hexc("#ff9a8a"), hexc("#ee5a4a"), hexc("#b93a34")]], np.uint8)
    ton = np.where(isik > 2.6, 0, np.where(isik > -2.4, 1, 2))
    out = np.zeros((16, 16, 4), np.uint8)
    out[r < 7.6] = (*hexc("#1d2a4a"), 255)
    ic = r < 6.7
    out[ic, :3] = pal[dil % 3, ton][ic]
    out[r < 1.6, :3] = hexc("#ffffff")
    return Image.fromarray(out, "RGBA")


def fare(i):
    """Oyuncak fare, 2 kare, sağa bakar."""
    r = ["...............",
         ".......pp......",
         "......pPPg.....",
         "....gggPPggg...",
         "...gGGGggGGGg..",
         "..gGGGGGGGGkGg.",
         "t.gGGGGGGGGGGGn",
         ".tgGGGGGGGGGGg.",
         "..tggggggggg...",
         "..............."]
    if i:
        r[6], r[7], r[8] = ".tgGGGGGGGGGGGn", "t.gGGGGGGGGGGg.", "...ggggggggg..."
    renk = dict(g="#7d8496", G="#aab1c2", p="#c96a80", P="#f2a0b0", k="#17131c", n="#f08a9c", t="#f2a0b0")
    out = np.zeros((10, 15, 4), np.uint8)
    m = np.zeros((10, 15), bool)
    for y, s in enumerate(r):
        for x, ch in enumerate(s):
            if ch in renk:
                out[y, x] = (*hexc(renk[ch]), 255)
                m[y, x] = True
    im = konturla(m, lambda x, y: "#000000", "#2a2636", kose=False)
    im.paste(Image.fromarray(out, "RGBA"), (1, 1), Image.fromarray(out, "RGBA"))
    return im


def mama(durum):
    """Mama kabı: 0 dolu, 1 yarım, 2 boş. 22x11."""
    satir = [
        "......................",
        "......................",
        "......................",
        ".kkkkkkkkkkkkkkkkkkkk.",
        ".kAAAAAAAAAAAAAAAAAAk.",
        "..kBBBBBBBBBBBBBBBBk..",
        "..kBBBBwwBBBBwwBBBBk..",
        "..kBBBBBwwwwwwBBBBBk..",
        "...kCCCCCCCCCCCCCCk...",
        "...kCCCCCCCCCCCCCCk...",
        "....kkkkkkkkkkkkkk....",
    ]
    yem = {0: ["......ffFff.fFf.......", "....fFffffFfffFff.....", "...fffFfffffFffffF...."],
           1: ["......................", "......................", ".....fFfffFffffFf....."],
           2: ["......................", "......................", "......................"]}[durum]
    satir[0:3] = yem
    renk = dict(k="#3a1620", A="#ff8f7a", B="#e8564a", C="#b93a34", w="#fff3e0", f="#a86a3c", F="#c98a50")
    if durum == 2:
        satir[4] = ".kDDDDDDDDDDDDDDDDDDk."
        renk["D"] = "#8a2a2a"
    out = np.zeros((11, 22, 4), np.uint8)
    for y, s in enumerate(satir):
        for x, ch in enumerate(s):
            if ch in renk:
                out[y, x] = (*hexc(renk[ch]), 255)
    m = out[..., 3] > 0
    im = konturla(m, lambda x, y: "#000000", "#3a1620", kose=False)
    im.paste(Image.fromarray(out, "RGBA"), (1, 1), Image.fromarray(out, "RGBA"))
    return im


IKON_RENK = dict(k="#2a2636", w="#f4ead8", y="#ffd84a", r="#ee5a4a", b="#7fd4ff", B="#3a8fd0", g="#8ad06a")
IKONLAR = {
    "ik_ses": [
        "............",
        "......w.....",
        ".....ww..y..",
        ".wwwwww...y.",
        ".wwwwww.y.y.",
        ".wwwwww.y.y.",
        ".wwwwww.y.y.",
        ".wwwwww...y.",
        ".....ww..y..",
        "......w.....",
        "............",
    ],
    "ik_uyku": [
        "............",
        ".bbbbbb.....",
        "....bb......",
        "...bb.......",
        "..bb...bbbb.",
        ".bbbbbb..b..",
        "........b...",
        ".......bbbb.",
        "............",
    ],
    "ik_av": [
        ".w..........",
        ".ww.........",
        ".www........",
        ".wwww.......",
        ".wwwww......",
        ".wwwwww.....",
        ".wwwwwww....",
        ".wwwwwwww...",
        ".wwwww......",
        ".ww.www.....",
        ".w...www....",
        "......ww....",
    ],
    "ik_boyut": [
        "............",
        ".....wwwwww.",
        ".....wwwwww.",
        ".....wwwwww.",
        ".....wwwwww.",
        ".yyy.wwwwww.",
        ".yyy.wwwwww.",
        ".yyy.wwwwww.",
        "............",
    ],
    "ik_dil": [
        "...bbbbbb...",
        "..bbwbbwbb..",
        ".bbbwbbwbbb.",
        ".wwwwwwwwww.",
        ".bbwbbbbwbb.",
        ".bbwbbbbwbb.",
        ".wwwwwwwwww.",
        ".bbbwbbwbbb.",
        "..bbwbbwbb..",
        "...bbbbbb...",
    ],
    "ik_cikis": [
        ".....rr.....",
        ".....rr.....",
        "..rr.rr.rr..",
        ".rr..rr..rr.",
        ".rr..rr..rr.",
        ".rr......rr.",
        ".rr......rr.",
        "..rr....rr..",
        "...rrrrrr...",
        "....rrrr....",
    ],
    "ik_ayar": [
        "....www....",
        ".ww.www.ww.",
        ".wwwwwwwww.",
        "..www.www..",
        "www.....www",
        "www.....www",
        "www.....www",
        "..www.www..",
        ".wwwwwwwww.",
        ".ww.www.ww.",
        "....www....",
    ],
    "ik_tamekran": [
        "www.....www",
        "w.........w",
        "w..bbbbb..w",
        "...bbbbb...",
        "...bbbbb...",
        "w..bbbbb..w",
        "w.........w",
        "www.....www",
    ],
    "ik_acilis": [
        "wwwwwwwwwww",
        "wBBBBBBBBBw",
        "w.........w",
        "w...g.....w",
        "w...ggg...w",
        "w...ggggg.w",
        "w...ggg...w",
        "w...g.....w",
        "wwwwwwwwwww",
    ],
    "ik_geri": [
        "............",
        ".....w......",
        "....ww......",
        "...www......",
        "..wwwwwwwww.",
        ".wwwwwwwwww.",
        "..wwwwwwwww.",
        "...www......",
        "....ww......",
        ".....w......",
    ],
}


def ikon(satirlar):
    h, w = len(satirlar), max(map(len, satirlar))
    out = np.zeros((h, w, 4), np.uint8)
    for y, s in enumerate(satirlar):
        for x, ch in enumerate(s):
            if ch in IKON_RENK:
                out[y, x] = (*hexc(IKON_RENK[ch]), 255)
    im = konturla(out[..., 3] > 0, lambda x, y: "#000000", IKON_RENK["k"], kose=False)
    im.paste(Image.fromarray(out, "RGBA"), (1, 1), Image.fromarray(out, "RGBA"))
    return im


def tuy(i):
    """Tüylü oltanın ucundaki oyuncak: boncuk ve üç tüy. 8 kare: 0 aşağı sarkar, her kare 45 derece döner
    (1: sağ-aşağı, 2: sağ, ...). İpin bağlandığı boncuk karenin tam ortasındadır."""
    satir = [
        ".....yYy.....",
        "......y......",
        ".....ptm.....",
        "....pPtTm....",
        "....pPtTmM...",
        "...pP.tT.mM..",
        "...pP.tT.mM..",
        "..pP..tT..mM.",
        "..pP..tT..mM.",
        "..p...tT...m.",
        "......tT.....",
        "......t......",
    ]
    renk = dict(y="#ffd84a", Y="#fff6c0", p="#ff7aa8", P="#ffb3cc", t="#3ecfc0", T="#a6f0e4", m="#a070e8", M="#cdb0ff")
    B = 27
    out = np.zeros((B, B, 4), np.uint8)
    for y, s in enumerate(satir):
        for x, ch in enumerate(s):
            if ch in renk:
                out[y + 13, x + 7] = (*hexc(renk[ch]), 255)
    im = Image.fromarray(out, "RGBA").rotate(45 * i, resample=Image.NEAREST, center=(13.5, 13.5))
    cerceve = konturla(np.asarray(im)[..., 3] > 0, lambda x, y: "#000000", "#2a2636", kose=False)
    cerceve.paste(im, (1, 1), im)
    return cerceve


def _cercevele(im, renk="#3a2a1c"):
    cerceve = konturla(np.asarray(im)[..., 3] > 0, lambda x, y: "#000000", renk, kose=False)
    cerceve.paste(im, (1, 1), im)
    return cerceve


def kutu():
    """Karton kutunun ön yüzü (40x26). Kedi bunun arkasında durur; kutu onun önüne çizilir."""
    im = Image.new("RGBA", (40, 26))
    d = ImageDraw.Draw(im)
    d.polygon([(3, 9), (10, 9), (5, 1), (0, 3)], fill="#d9ad73")           # açık kapaklar
    d.polygon([(36, 9), (29, 9), (34, 1), (39, 3)], fill="#b98a55")
    d.rectangle((3, 9, 36, 25), fill="#c99a62")                            # gövde
    d.rectangle((32, 9, 36, 25), fill="#b08350")
    d.line((3, 9, 36, 9), fill="#e6c08a")
    d.line((3, 25, 36, 25), fill="#a2743f")
    d.rectangle((18, 9, 21, 15), fill="#ead7a8")                           # koli bandı
    for x, y in ((11, 18), (13, 17), (15, 18), (12, 20), (13, 20), (14, 20), (13, 21)):    # pati damgası
        d.point((x, y), fill="#8a5a34")
    return _cercevele(im)


def agac():
    """Kedi ağacı (72x100): halat sarılı direk, ortada raf, tepede yastıklı yatak, sarkan ponpon.
    Tabanın ortası (36, 99). Rafların üst kenarları kedinin bastığı yerlerdir (kedi/uygulama.py: AGAC_RAFLARI)."""
    im = Image.new("RGBA", (72, 100))
    d = ImageDraw.Draw(im)
    hali, hali_a, hali_k = "#8fb7c9", "#b7d5e2", "#6a93a6"
    d.rectangle((14, 94, 58, 99), fill=hali)                               # taban
    d.line((14, 94, 58, 94), fill=hali_a)
    d.line((14, 99, 58, 99), fill=hali_k)
    for y in range(12, 94):                                                # halat sarılı direk
        d.line((32, y, 40, y), fill="#e3cfa4" if y % 4 < 2 else "#cdb485")
    d.line((32, 12, 32, 93), fill="#b89c6c")
    d.line((40, 12, 40, 93), fill="#a88c5e")
    d.rectangle((6, 53, 42, 57), fill=hali)                                # orta raf
    d.line((6, 53, 42, 53), fill=hali_a)
    d.line((6, 57, 42, 57), fill=hali_k)
    d.polygon([(26, 58), (32, 58), (32, 64)], fill="#a88c5e")              # raf desteği
    d.rectangle((28, 11, 66, 15), fill=hali)                               # tepe yatağı
    d.line((28, 15, 66, 15), fill=hali_k)
    d.rectangle((28, 7, 30, 11), fill=hali)
    d.rectangle((64, 7, 66, 11), fill=hali)
    d.rectangle((31, 9, 63, 11), fill="#f2a0b0")                           # yastık
    d.line((31, 9, 63, 9), fill="#ffc2cc")
    d.line((61, 16, 61, 26), fill="#f4ead8")                               # sarkan ponpon
    d.ellipse((58, 26, 64, 32), fill="#ffd84a")
    d.point((60, 28), fill="#fff6c0")
    return _cercevele(im, "#2f3d46")


def agac_ikonu():
    im = Image.new("RGBA", (13, 15))
    d = ImageDraw.Draw(im)
    d.rectangle((2, 13, 11, 14), fill="#8fb7c9")
    d.rectangle((5, 3, 7, 12), fill="#e3cfa4")
    d.rectangle((0, 7, 7, 8), fill="#8fb7c9")
    d.rectangle((5, 1, 12, 2), fill="#8fb7c9")
    d.rectangle((6, 0, 11, 0), fill="#f2a0b0")
    return _cercevele(im, "#2a2636")


def kum_kabi():
    """Kedi kumu (46x15): içi kum dolu tekne. Kedi içindeyken ön kenarı patilerinin önüne çizilir."""
    im = Image.new("RGBA", (46, 15))
    d = ImageDraw.Draw(im)
    d.polygon([(1, 4), (44, 4), (41, 14), (4, 14)], fill="#6aa6c8")            # tekne
    d.polygon([(38, 4), (44, 4), (41, 14), (37, 14)], fill="#4f87a8")
    d.line((0, 3, 45, 3), fill="#a9d4ea")                                       # kenar
    d.line((0, 4, 45, 4), fill="#8fc2dc")
    d.line((4, 14, 41, 14), fill="#3f6f8c")
    for x in range(3, 43):                                                       # kum yüzeyi
        y = 2 - (1 if (x * 7) % 11 < 4 else 0)
        d.line((x, y, x, 3), fill="#ecdcab")
    for x, y in ((8, 1), (15, 2), (23, 1), (29, 2), (36, 1), (19, 2)):
        d.point((x, y), fill="#cdb983")
    return _cercevele(im, "#24465a")


def kaka_cizimi():
    satir = ["...k...",
             "..kKk..",
             ".kKKKk.",
             ".kKwKk.",
             "kKKKKKk",
             "kkkkkkk"]
    renk = dict(k="#5a3a22", K="#8a5a34", w="#c89a6a")
    out = np.zeros((6, 7, 4), np.uint8)
    for y, s in enumerate(satir):
        for x, ch in enumerate(s):
            if ch in renk:
                out[y, x] = (*hexc(renk[ch]), 255)
    return _cercevele(Image.fromarray(out, "RGBA"), "#2e1c10")


def cop_kutusu(acik):
    """Çöp kutusu (14x19). acik: kapağı kalkmış."""
    im = Image.new("RGBA", (16, 21))
    d = ImageDraw.Draw(im)
    d.polygon([(2, 7), (13, 7), (12, 20), (3, 20)], fill="#9aa3b2")
    d.polygon([(10, 7), (13, 7), (12, 20), (10, 20)], fill="#778092")
    for x in (5, 8):
        d.line((x, 9, x, 18), fill="#6b7486")
    if acik:
        d.polygon([(1, 5), (12, 0), (13, 2), (2, 7)], fill="#b9c1ce")
    else:
        d.rectangle((1, 4, 14, 6), fill="#b9c1ce")
        d.rectangle((6, 2, 9, 3), fill="#8891a2")
    return _cercevele(im, "#2c3340")


def mama_otomati(dolu):
    """Mama otomatı (40x30): ortada mama haznesi, iki yanda kedinin yiyebileceği tabla."""
    im = Image.new("RGBA", (40, 30))
    d = ImageDraw.Draw(im)
    d.rectangle((1, 25, 38, 29), fill="#e8564a")                  # tabla
    d.line((1, 25, 38, 25), fill="#ff8f7a")
    d.line((1, 29, 38, 29), fill="#b93a34")
    for x in ((3, 13), (26, 36)):                                 # iki yandaki yemlikler
        d.rectangle((x[0], 23, x[1], 25), fill="#3a1620")
        if dolu:
            d.line((x[0] + 1, 23, x[1] - 1, 23), fill="#c98a50")
            d.line((x[0] + 2, 22, x[1] - 2, 22), fill="#a86a3c")
    d.rectangle((14, 3, 25, 25), fill="#f4ead8")                  # hazne
    d.rectangle((23, 3, 25, 25), fill="#d6c8b0")
    d.rectangle((13, 0, 26, 3), fill="#e8564a")                   # kapak
    d.line((13, 0, 26, 0), fill="#ff8f7a")
    d.rectangle((16, 6, 22, 17), fill="#7fd4ff")                  # pencere: içindeki mama görünür
    d.rectangle((16, 10, 22, 17), fill="#a86a3c")
    for x, y in ((17, 11), (20, 12), (18, 14), (21, 15), (17, 16)):
        d.point((x, y), fill="#c98a50")
    d.rectangle((17, 20, 21, 22), fill="#3a1620")                 # ağız
    return _cercevele(im, "#3a1620")


def oto_tuvalet(isik):
    """Otomatik kedi tuvaleti (50x24): önü kapalı gövde, üstte kum, köşede durum ışığı.
    Kedi bunun arkasında durur. isik: 0 bekliyor (yeşil), 1 temizliyor (sarı, tarak ortada)."""
    im = Image.new("RGBA", (50, 24))
    d = ImageDraw.Draw(im)
    d.rounded_rectangle((1, 6, 48, 23), radius=4, fill="#dfe6ee")          # gövde
    d.rounded_rectangle((38, 6, 48, 23), radius=4, fill="#bcc7d4")
    d.rectangle((38, 8, 42, 21), fill="#bcc7d4")
    d.line((3, 23, 46, 23), fill="#9aa8b8")
    d.rectangle((4, 3, 45, 6), fill="#ecdcab")                             # kum
    for x in range(6, 44, 5):
        d.point((x, 4), fill="#cdb983")
    d.line((2, 6, 47, 6), fill="#ffffff")
    d.rectangle((6, 11, 30, 18), fill="#6aa6c8")                           # ön panel
    d.line((6, 11, 30, 11), fill="#a9d4ea")
    for x in (10, 15, 20, 25):                                             # ızgara
        d.line((x, 13, x, 16), fill="#4f87a8")
    d.ellipse((35, 11, 41, 17), fill="#8ad06a" if not isik else "#ffd84a")  # durum ışığı
    d.point((37, 13), fill="#ffffff")
    if isik:                                                               # temizlik tarağı kumun üstünde
        d.rectangle((18, 0, 30, 2), fill="#778092")
        for x in range(19, 31, 3):
            d.line((x, 2, x, 4), fill="#778092")
    return _cercevele(im, "#2c3340")


SOMINE_KARE = 6


def _alev(d, cx, taban, boy, gen, sal, renk):
    """Aşağıdan yukarı incelen, ucu yana salınan piksel alev dili."""
    for y in range(int(boy)):
        t = y / max(1., boy - 1)
        g = gen * (1 - t) ** .75
        x = cx + sal * t * t * 3.2
        d.line((round(x - g), taban - y, round(x + g), taban - y), fill=renk)


def _izo(c, taban):
    """Çapraz görünüş için izdüşüm: u ekseni sağa ve geriye (4 pikselde 1 yukarı), v ekseni sola ve
    geriye (2 pikselde 1 yukarı, yarı boyda), z yukarı. Yakın köşe (c, taban) noktasındadır.
    v = 0 düzlemi sağa (ekranın ortasına) dönük yüzdür; u = 0 düzlemi sol yan yüzdür."""
    def P(u, v, z):
        return c + u - v * .5, taban - z - u * .25 - v * .25
    return P


def _izo_kutu(d, P, u0, u1, v0, v1, z0, z1, on, yan, ust):
    """Kutu: sola bakan yan yüzü, sağa dönük ön yüzü ve üst yüzü çizilir."""
    d.polygon([P(u0, v0, z0), P(u0, v1, z0), P(u0, v1, z1), P(u0, v0, z1)], fill=yan)
    d.polygon([P(u0, v0, z0), P(u1, v0, z0), P(u1, v0, z1), P(u0, v0, z1)], fill=on)
    d.polygon([P(u0, v0, z1), P(u1, v0, z1), P(u1, v1, z1), P(u0, v1, z1)], fill=ust)


def somine(i):
    """Şömine, çapraz görünüş: ateşli ön yüzü sağa (ekranın ortasına) dönüktür, solda tuğla yan duvarı
    görünür. Ekranın sağına konduğunda bu çizimin aynası kullanılır. i: alev karesi."""
    im = Image.new("RGBA", (62, 66))
    d = ImageDraw.Draw(im)
    P = _izo(17, 63)
    G_, D_ = 38, 24                                                      # ön yüzün genişliği, gövdenin derinliği
    _izo_kutu(d, P, -2, G_ + 2, -2, D_ + 2, 0, 3, "#5e5c68", "#4a4854", "#8d8b99")              # taban taşı
    _izo_kutu(d, P, 0, G_, 0, D_, 3, 41, "#9c5c4a", "#7c4638", "#7c4638")                       # tuğla gövde
    for sira, z in enumerate(range(3, 41, 4)):                           # derzler: iki yüzde de derinliği izler
        d.line((*P(0, 0, z), *P(G_, 0, z)), fill="#7a4438")
        d.line((*P(0, 0, z), *P(0, D_, z)), fill="#5e3229")
        for u in range(0 if sira % 2 else 5, G_, 10):
            d.line((*P(u, 0, z), *P(u, 0, z + 4)), fill="#7a4438")
        for v in range(4 if sira % 2 else 12, D_, 14):
            d.line((*P(0, v, z), *P(0, v, z + 4)), fill="#5e3229")
    d.line((*P(0, 0, 3), *P(0, 0, 41)), fill="#b97a66")                  # iki yüzün birleştiği yakın köşe
    # ocak ağzı: ön yüzde kemerli açıklık
    def kemer(pay, ust):
        u0, u1 = 9 - pay, 29 + pay
        return [P(u, 0, z) for u, z in ((u0, 3), (u0, ust - 6), (u0 + 2, ust - 2), (u0 + 6, ust), (u1 - 6, ust),
                                        (u1 - 2, ust - 2), (u1, ust - 6), (u1, 3))]
    d.polygon(kemer(2, 31), fill="#6a3a2e")                              # taş kemer
    ic = Image.new("RGBA", im.size)                                      # ocağın içi: ayrı çizilip açıklıktan görünür
    e = ImageDraw.Draw(ic)
    e.rectangle((0, 0, im.width, im.height), fill="#170e0c")
    sicak = (24, 30, 22, 28, 32, 26)[i % SOMINE_KARE]                    # alevin iç duvarlara vuran ışığı
    e.polygon([P(9, 9, 3), P(29, 9, 3), P(29, 9, 26), P(9, 9, 26)], fill=(52 + sicak, 22 + sicak // 3, 14))     # arka duvar
    e.polygon([P(29, 0, 3), P(29, 9, 3), P(29, 9, 26), P(29, 0, 29)], fill=(96 + sicak * 2, 46 + sicak, 26))    # uzak iç duvar
    e.polygon([P(9, 0, 3), P(29, 0, 3), P(29, 9, 3), P(9, 9, 3)], fill="#2a1814")                               # ocağın tabanı
    ox, oy = P(19, 4, 3)                                                 # odunların ve alevin ortası
    e.rounded_rectangle((ox - 9, oy - 5, ox + 9, oy - 1), radius=1, fill="#5a3a22")
    e.line((ox - 8, oy - 5, ox + 8, oy - 5), fill="#7a5232")
    e.ellipse((ox - 11, oy - 6, ox - 6, oy - 1), fill="#c9a070")
    e.rounded_rectangle((ox - 4, oy - 8, ox + 10, oy - 4), radius=1, fill="#4a2e1a")
    e.ellipse((ox + 7, oy - 9, ox + 12, oy - 4), fill="#b88c5c")
    boy = ((13, 17, 11), (15, 15, 13), (11, 18, 12), (14, 14, 16), (16, 17, 11), (12, 16, 14))[i % SOMINE_KARE]
    sal = ((-1, 1, 1), (1, -1, 0), (0, 1, -1), (-1, 0, 1), (1, 1, -1), (0, -1, 1))[i % SOMINE_KARE]
    for renk, kb, kg in (("#e2482a", 1., 1.), ("#ff8a2a", .78, .68), ("#ffd257", .55, .42), ("#fff3c4", .3, .2)):
        for dx, b_, s_ in zip((-5, 0, 5), boy, sal):
            _alev(e, ox + dx, oy - 6 - dx * .25, b_ * kb, 3.8 * kg, s_, renk)
    for dx, dy in (((-6, 17), (6, 20)), ((3, 21), (-4, 15)), ((7, 16), (-5, 20)),
                   ((-1, 22), (5, 14)), ((-6, 19), (4, 22)), ((6, 18), (-3, 21)))[i % SOMINE_KARE]:
        e.point((ox + dx, oy - dy - 4), fill="#ffd257")                  # kıvılcımlar
    maske = Image.new("L", im.size, 0)
    ImageDraw.Draw(maske).polygon(kemer(0, 29), fill=255)
    im.paste(ic, (0, 0), maske)
    d = ImageDraw.Draw(im)
    # ahşap raf: üst yüzü açık, öne bakan kenarı orta, yan kenarı koyu
    _izo_kutu(d, P, -3, G_ + 3, -3, D_ + 3, 41, 45, "#6e4528", "#4a2c18", "#a8733f")
    d.line((*P(-3, -3, 45), *P(G_ + 3, -3, 45)), fill="#c08a52")
    x, y = P(8, 14, 45)                                                  # rafın üstünde bir çerçeve
    d.rectangle((x, y - 6, x + 7, y), fill="#e8d8b0")
    d.rectangle((x + 1, y - 5, x + 6, y - 1), fill="#7fb8d8")
    d.line((x + 1, y - 2, x + 6, y - 2), fill="#62c046")
    x, y = P(30, 10, 45)                                                 # ve bir saksı
    d.rectangle((x, y - 3, x + 4, y), fill="#d8704a")
    d.line((x + 1, y - 6, x + 1, y - 4), fill="#62c046")
    d.line((x + 3, y - 7, x + 3, y - 4), fill="#7ed957")
    return _cercevele(im, "#2a1a14")


def somine_on(i):
    """Şöminenin tam karşıdan (iki boyutlu) görünüşü: ekranın ortasına konduğunda kullanılır."""
    im = Image.new("RGBA", (62, 54))
    d = ImageDraw.Draw(im)
    d.rectangle((4, 9, 57, 53), fill="#9c5c4a")                          # tuğla gövde
    for sira, y in enumerate(range(9, 53, 4)):                           # derzler
        d.line((4, y, 57, y), fill="#7a4438")
        for x in range(4 + (0 if sira % 2 else 5), 58, 10):
            d.line((x, y, x, y + 4), fill="#7a4438")
    d.line((4, 10, 4, 53), fill="#b97a66")
    d.line((57, 10, 57, 53), fill="#84493c")
    d.rectangle((0, 4, 61, 9), fill="#6e4528")                           # ahşap raf
    d.line((0, 4, 61, 4), fill="#a8733f")
    d.line((0, 5, 61, 5), fill="#93653c")
    d.line((0, 9, 61, 9), fill="#4a2c18")
    d.rectangle((8, 0, 15, 3), fill="#e8d8b0")                           # rafta küçük bir çerçeve
    d.rectangle((9, 1, 14, 2), fill="#7fb8d8")
    d.rectangle((47, 1, 51, 3), fill="#d8704a")                          # ve bir saksı
    d.line((48, 0, 50, 0), fill="#62c046")
    d.rounded_rectangle((13, 19, 48, 53), radius=8, fill="#6a3a2e")      # ocak ağzının taş kemeri
    d.rounded_rectangle((15, 21, 46, 53), radius=7, fill="#170e0c")      # ocağın içi
    d.rectangle((15, 40, 46, 53), fill="#170e0c")
    sicak = (24, 30, 22, 28, 32, 26)[i % SOMINE_KARE]                    # alevin iç duvara vuran ışığı
    d.rounded_rectangle((18, 24, 43, 51), radius=6, fill=(52 + sicak, 22 + sicak // 3, 14))
    d.rectangle((1, 50, 60, 53), fill="#5e5c68")                         # taban taşı
    d.line((1, 50, 60, 50), fill="#8d8b99")
    d.rounded_rectangle((19, 45, 42, 49), radius=1, fill="#5a3a22")      # odunlar
    d.line((20, 45, 41, 45), fill="#7a5232")
    d.ellipse((17, 44, 22, 49), fill="#c9a070")
    d.point((19, 46), fill="#8a6a44")
    d.rounded_rectangle((24, 42, 44, 46), radius=1, fill="#4a2e1a")
    d.ellipse((41, 41, 46, 46), fill="#b88c5c")
    boy = ((13, 17, 11), (15, 15, 13), (11, 18, 12), (14, 14, 16), (16, 17, 11), (12, 16, 14))[i % SOMINE_KARE]
    sal = ((-1, 1, 1), (1, -1, 0), (0, 1, -1), (-1, 0, 1), (1, 1, -1), (0, -1, 1))[i % SOMINE_KARE]
    for renk, kb, kg in (("#e2482a", 1., 1.), ("#ff8a2a", .78, .68), ("#ffd257", .55, .42), ("#fff3c4", .3, .2)):
        for cx, b_, s_ in zip((25, 31, 37), boy, sal):
            _alev(d, cx, 44, b_ * kb, 4.4 * kg, s_, renk)
    for x, y in (((22, 27), (39, 24)), ((34, 23), (27, 29)), ((40, 28), (24, 22)),
                 ((29, 22), (37, 30)), ((23, 25), (35, 21)), ((38, 26), (26, 24)))[i % SOMINE_KARE]:
        d.point((x, y), fill="#ffd257")                                  # kıvılcımlar
    return _cercevele(im, "#2a1a14")


KOLTUK_OTURAK_ON = 18       # karşıdan görünüşte oturağın yüksekliği


def koltuk_on():
    """Bej berjer koltuğun tam karşıdan (iki boyutlu) görünüşü: ekranın ortasına konduğunda kullanılır."""
    im = Image.new("RGBA", (56, 48))
    d = ImageDraw.Draw(im)
    ANA, ACIK, PARLAK, KOYU, DERIN = "#d9c3a0", "#eadbbd", "#f9f0de", "#b89e7c", "#927b5a"
    d.rounded_rectangle((7, 0, 48, 34), radius=8, fill=ANA)              # arkalık
    d.rounded_rectangle((11, 4, 44, 30), radius=5, fill="#e2cfae")
    d.line((13, 4, 42, 4), fill=PARLAK)
    for x, y in ((19, 11), (28, 11), (37, 11), (23, 18), (32, 18), (19, 25), (28, 25), (37, 25)):
        d.point((x, y), fill=KOYU)                                       # kapitone düğmeleri
        d.point((x, y - 1), fill=PARLAK)
    d.rounded_rectangle((3, 7, 11, 32), radius=4, fill=KOYU)             # kanatlar
    d.rounded_rectangle((44, 7, 52, 32), radius=4, fill=KOYU)
    d.rounded_rectangle((0, 22, 11, 40), radius=4, fill=ANA)             # kolçaklar
    d.rounded_rectangle((44, 22, 55, 40), radius=4, fill=ANA)
    d.line((2, 23, 9, 23), fill=PARLAK)
    d.line((46, 23, 53, 23), fill=PARLAK)
    d.rounded_rectangle((10, 30, 45, 37), radius=2, fill=ACIK)           # minder (oturak)
    d.line((11, 30, 44, 30), fill=PARLAK)
    d.line((11, 37, 44, 37), fill=KOYU)
    d.rectangle((4, 38, 51, 43), fill=KOYU)                              # etek
    d.line((4, 43, 51, 43), fill=DERIN)
    for x in (6, 46):                                                    # ahşap ayaklar
        d.rectangle((x, 44, x + 3, 47), fill="#5a3a22")
        d.line((x, 44, x, 47), fill="#7a5232")
    return _cercevele(im, "#4a3a26")


def somine_yan(i):
    """Şömine, tam yandan: ekranın sol kenarına yaslandığında kullanılır (sağ kenarda aynası). Arkası
    kenara dayalıdır; ağzı sağa bakar, alev ve ışığı ağzından dışarı vurur. i: alev karesi."""
    im = Image.new("RGBA", (42, 56))
    d = ImageDraw.Draw(im)
    d.rectangle((0, 10, 27, 52), fill="#8a5040")                         # yan duvar (tuğla)
    for sira, y in enumerate(range(10, 52, 4)):
        d.line((0, y, 27, y), fill="#683a30")
        for x in range(0 if sira % 2 else 5, 27, 10):
            d.line((x, y, x, y + 4), fill="#683a30")
    d.rectangle((26, 18, 30, 52), fill="#6a3a2e")                        # ocak ağzının taş çerçevesi, yandan
    d.line((30, 18, 30, 52), fill="#9a6a58")
    sicak = (24, 30, 22, 28, 32, 26)[i % SOMINE_KARE]
    d.rectangle((31, 26, 32, 51), fill=(255, 150 + sicak * 2, 60 + sicak))          # ağızdan sızan ışık
    d.line((27, 20, 29, 20), fill=(214 + sicak, 120 + sicak, 70))                   # kemerin altı aydınlanır
    d.rectangle((0, 52, 39, 55), fill="#5e5c68")                         # taban taşı öne doğru uzanır
    d.line((0, 52, 39, 52), fill="#8d8b99")
    d.rounded_rectangle((30, 47, 37, 51), radius=1, fill="#5a3a22")      # ağızdan görünen odun uçları
    d.ellipse((35, 46, 39, 50), fill="#c9a070")
    boy = (11, 14, 10, 13, 15, 12)[i % SOMINE_KARE]
    sal = (1.2, .6, 1.4, .8, 1.1, .5)[i % SOMINE_KARE]
    for renk, kb, kg in (("#e2482a", 1., 1.), ("#ff8a2a", .78, .68), ("#ffd257", .55, .42), ("#fff3c4", .3, .2)):
        _alev(d, 34, 48, boy * kb, 3.2 * kg, sal, renk)                  # ağızdan dışarı yalayan alev
    for x, y in ((36, 30), (38, 33), (35, 28), (39, 31), (37, 29), (36, 34))[i % SOMINE_KARE:][:1]:
        d.point((x, y), fill="#ffd257")
    d.rectangle((0, 5, 34, 9), fill="#6e4528")                           # raf, yandan
    d.line((0, 5, 34, 5), fill="#a8733f")
    d.line((0, 9, 34, 9), fill="#4a2c18")
    d.rectangle((7, 0, 9, 4), fill="#e8d8b0")                            # çerçeve (yandan ince görünür)
    d.rectangle((22, 2, 26, 4), fill="#d8704a")                          # saksı
    d.line((23, 0, 23, 1), fill="#62c046")
    d.line((25, 0, 25, 1), fill="#7ed957")
    return _cercevele(im, "#2a1a14")


KOLTUK_YAN_OTURAK = 26      # yandan görünüşte kedi kolçağın üst hizasında oturur


def koltuk_yan():
    """Bej berjer koltuk, tam yandan: ekranın sol kenarına yaslandığında kullanılır (sağ kenarda aynası).
    Arkalığı kenarda, önü sağa bakar."""
    im = Image.new("RGBA", (42, 50))
    d = ImageDraw.Draw(im)
    ANA, ACIK, PARLAK, KOYU, DERIN = "#d9c3a0", "#eadbbd", "#f9f0de", "#b89e7c", "#927b5a"
    for x in (5, 33):                                                    # ayaklar
        d.rectangle((x, 44, x + 3, 49), fill="#5a3a22")
        d.line((x, 44, x, 49), fill="#7a5232")
    d.polygon([(1, 4), (4, 0), (10, 0), (14, 4), (18, 30), (18, 40), (3, 40)], fill=KOYU)       # arkalık (geriye yatık)
    d.line((14, 4, 18, 30), fill=ACIK)                                   # arkalığın öne bakan yüzü
    d.line((4, 0, 10, 0), fill=ACIK)
    d.rounded_rectangle((16, 28, 39, 36), radius=2, fill=ACIK)           # minder kolçağın arkasından görünür
    d.line((18, 28, 38, 28), fill=PARLAK)
    d.rounded_rectangle((3, 26, 38, 43), radius=3, fill=ANA)             # kolçağın yan paneli
    d.rounded_rectangle((2, 22, 39, 29), radius=3, fill=ACIK)            # kolçağın üst silindiri
    d.line((5, 22, 36, 22), fill=PARLAK)
    d.line((4, 29, 37, 29), fill=KOYU)
    d.ellipse((34, 23, 38, 28), fill=ANA)                                # silindirin öndeki kıvrımı
    d.point((36, 25), fill=KOYU)
    d.rectangle((4, 40, 37, 43), fill=KOYU)                              # etek
    d.line((4, 43, 37, 43), fill=DERIN)
    return _cercevele(im, "#4a3a26")


def yastik():
    """Kedi yastığı (46x8): önden görünen yumuşak minder. Kedi üstüne yatınca önü patilerini örter."""
    im = Image.new("RGBA", (46, 8))
    d = ImageDraw.Draw(im)
    d.rounded_rectangle((1, 1, 44, 7), radius=3, fill="#c9698b")
    d.line((4, 1, 41, 1), fill="#e79ab4")
    d.line((3, 2, 42, 2), fill="#db819f")
    d.line((3, 7, 42, 7), fill="#98486a")
    for x in (11, 23, 35):                                               # kapitone dikişleri
        d.point((x, 4), fill="#98486a")
        d.point((x, 3), fill="#e79ab4")
    for x in (0, 45):                                                    # köşe püskülleri
        d.point((x, 5), fill="#f0d8a8")
        d.point((x, 6), fill="#f0d8a8")
    return _cercevele(im, "#4a1c30")


def hali():
    """Halı (76x4): yandan ince bir şerit olarak görünür; iki ucunda saçaklar."""
    im = Image.new("RGBA", (76, 4))
    d = ImageDraw.Draw(im)
    d.rectangle((3, 0, 72, 3), fill="#a83c3c")
    d.line((3, 0, 72, 0), fill="#f0d8a8")
    d.line((3, 3, 72, 3), fill="#742626")
    for x in range(7, 70, 6):                                            # desen
        d.point((x, 1), fill="#f0d8a8")
        d.point((x + 3, 2), fill="#3f6a9a")
    for x in (0, 1, 2, 73, 74, 75):                                      # saçaklar
        d.point((x, 1 + x % 2), fill="#f0d8a8")
        d.point((x, 3), fill="#f0d8a8")
    return _cercevele(im, "#3a1616")


KOLTUK_OTURAK = 21          # oturağın ortası, çizimin tabanından bu kadar yukarıda (kedinin bastığı yer;
#                             kedi/uygulama.py içindeki ESYA_RAFLARI ile aynı olmalı)


def koltuk():
    """Bej berjer koltuk, çapraz görünüş: önü sağa (ekranın ortasına) dönüktür; solda yan yüzü, üstte
    oturağın ve kolçakların üst yüzleri görünür. Ekranın sağına konduğunda aynası kullanılır."""
    im = Image.new("RGBA", (54, 62))
    d = ImageDraw.Draw(im)
    P = _izo(17, 59)
    ANA, ACIK, PARLAK, KOYU, DERIN = "#d9c3a0", "#eadbbd", "#f9f0de", "#b89e7c", "#927b5a"
    G_, D_ = 34, 30                                                      # genişlik (u), derinlik (v)
    for u, v in ((G_ - 3, D_ - 3), (0, D_ - 3), (G_ - 3, 0), (0, 0)):    # ayaklar (arkadakiler önce)
        _izo_kutu(d, P, u, u + 3, v, v + 3, 0, 4, "#5a3a22", "#4a2e1a", "#5a3a22")
    _izo_kutu(d, P, 0, G_, D_ - 7, D_, 4, 44, ANA, KOYU, ACIK)           # arkalık
    for u, z in ((11, 36), (17, 36), (23, 36), (14, 30), (20, 30), (11, 24), (17, 24), (23, 24)):
        x, y = P(u, D_ - 7, z)
        d.point((x, y), fill=KOYU)                                       # kapitone düğmeleri
        d.point((x, y - 1), fill=PARLAK)
    d.line((*P(1, D_ - 7, 44), *P(G_ - 1, D_ - 7, 44)), fill=PARLAK)
    _izo_kutu(d, P, G_ - 7, G_, 0, D_ - 7, 4, 25, ANA, KOYU, ACIK)       # uzaktaki kolçak
    _izo_kutu(d, P, 0, G_, 0, D_ - 7, 4, 9, KOYU, DERIN, ANA)            # etek
    _izo_kutu(d, P, 7, G_ - 7, 0, D_ - 7, 9, 15, ANA, KOYU, ACIK)        # minder: üst yüzü kedinin oturduğu yer
    d.line((*P(7, 0, 15), *P(G_ - 7, 0, 15)), fill=PARLAK)
    _izo_kutu(d, P, 0, 7, 0, D_ - 7, 4, 25, ANA, KOYU, ACIK)             # yakındaki kolçak: yan yüzü koltuğun profili
    d.line((*P(0, 0, 25), *P(7, 0, 25)), fill=PARLAK)
    d.polygon([P(0, D_ - 7, 4), P(0, D_, 4), P(0, D_, 44), P(0, D_ - 7, 44)], fill=KOYU)       # arkalığın yan yüzü
    d.line((*P(0, 0, 4), *P(0, 0, 25)), fill=ACIK)                       # yakın köşe ışık alır
    return _cercevele(im, "#4a3a26")


def kucuk(im, oran=.6):
    """Büyük bir çizimin halka menü simgesi olacak küçültülmüş hali."""
    w, h = max(1, round(im.width * oran)), max(1, round(im.height * oran))
    a = np.asarray(im.convert("RGBa").resize((w, h), Image.BOX)).astype(float)       # önceden çarpılmış alfa
    alfa = a[..., 3:4]
    out = np.zeros((h, w, 4), np.uint8)
    out[..., :3] = np.where(alfa > 0, a[..., :3] * 255 / np.maximum(alfa, 1), 0).clip(0, 255)
    out[..., 3] = np.where(alfa[..., 0] >= 110, 255, 0)
    out[out[..., 3] == 0] = 0
    return Image.fromarray(out, "RGBA")


def kedi_cimeni(yenmis):
    """Saksıda kedi çimeni (26x24). yenmis: ortası kemirilmiş, kısa."""
    im = Image.new("RGBA", (26, 24))
    d = ImageDraw.Draw(im)
    boylar = [9, 12, 10, 14, 11, 15, 12, 14, 10, 13, 9]                  # her sapın boyu
    if yenmis:
        boylar = [9, 10, 6, 5, 4, 3, 4, 5, 7, 11, 9]
    for i, b in enumerate(boylar):
        x = 3 + i * 2
        egim = (-1, 0, 0, 1, 0, -1, 0, 0, 1, 0, 1)[i]
        d.line((x, 15, x, 15 - b + 3), fill="#4fa83c")
        d.line((x, 15 - b + 3, x + egim, 15 - b), fill="#7ed957" if i % 2 else "#62c046")
        d.point((x + egim, 15 - b), fill="#b6f09a" if not yenmis or b > 8 else "#62c046")
    d.rectangle((2, 14, 23, 16), fill="#d98a52")                         # saksının ağzı
    d.line((2, 14, 23, 14), fill="#f0aa74")
    d.polygon([(4, 17), (21, 17), (19, 23), (6, 23)], fill="#c0703c")    # saksı
    d.line((17, 17, 16, 23), fill="#9c5528", width=2)
    d.line((6, 23, 19, 23), fill="#9c5528")
    return _cercevele(im, "#3a2a1c")


def carpi():
    """Yerleştirilmiş bir ögenin üstünde fare uzun süre durunca çıkan kaldırma düğmesi."""
    im = Image.new("RGBA", (9, 9))
    d = ImageDraw.Draw(im)
    d.ellipse((0, 0, 8, 8), fill="#ee5a4a")
    for i in range(2, 7):
        d.point((i, i), fill="#ffffff")
        d.point((8 - i, i), fill="#ffffff")
    return _cercevele(im, "#4a1018")


IKONLAR["ik_tamam"] = [          # avatar düzenleyici: onay
    "..........gg",
    ".........ggg",
    "........ggg.",
    ".......ggg..",
    "gg....ggg...",
    "ggg..ggg....",
    ".ggggg......",
    "..ggg.......",
    "...g........",
]
IKONLAR["ik_vazgec"] = [         # avatar düzenleyici: vazgeç / kapat
    "rr.....rr",
    "rrr...rrr",
    ".rrr.rrr.",
    "..rrrrr..",
    "...rrr...",
    "..rrrrr..",
    ".rrr.rrr.",
    "rrr...rrr",
    "rr.....rr",
]
IKONLAR["ik_guncelle"] = [       # ayarlar: güncelleme (aşağı ok ve altında tabla)
    "....bb....",
    "....bb....",
    "....bb....",
    ".bbbbbbbb.",
    "..bbbbbb..",
    "...bbbb...",
    "....bb....",
    "..........",
    "w........w",
    "wwwwwwwwww",
]
IKONLAR["ik_sag"] = [            # avatar düzenleyici: sonraki seçenek
    "ww...",
    "www..",
    "wwww.",
    "wwwww",
    "wwww.",
    "www..",
    "ww...",
]
IKONLAR["ik_sol"] = [s[::-1] for s in IKONLAR["ik_sag"]]          # önceki seçenek
IKONLAR["ik_ad"] = [             # ad etiketi (kedi halkasında "Ad ver")
    "................",
    "................",
    "....kkkkkkkkkk..",
    "...kwwwwwwwwwwk.",
    "..kwwkwwwwwwwwk.",
    ".kwwkykwwkkkkwk.",
    ".kwwwkwwwwwwwwk.",
    "..kwwwwwwkkkwwk.",
    "...kwwwwwwwwwwk.",
    "....kkkkkkkkkk..",
    "................",
    "................",
]
IKONLAR["ik_sayfa"] = [          # mağazada öbür sayfaya geçiş oku
    "................",
    "................",
    "......kk........",
    "......kyk.......",
    "..kkkkkyyk......",
    "..kyyyyyyyk.....",
    "..kyyyyyyyyk....",
    "..kyyyyyyyyyk...",
    "..kyyyyyyyyk....",
    "..kyyyyyyyk.....",
    "..kkkkkyyk......",
    "......kyk.......",
    "......kk........",
    "................",
    "................",
    "................",
]
IKONLAR["ik_magaza"] = [
    "...ww.ww...",
    "..w.....w..",
    ".yyyyyyyyy.",
    ".yyyyyyyyy.",
    ".yyrryrryy.",
    ".yyyyyyyyy.",
    ".yyyyyyyyy.",
    ".yyyyyyyyy.",
    "..yyyyyyy..",
]
IKONLAR["ik_kilit"] = [
    "..www..",
    ".w...w.",
    ".w...w.",
    "yyyyyyy",
    "yyykyyy",
    "yyykyyy",
    "yyyyyyy",
]


def efektler():
    r = {"grr": yazi("grr"), "grr2": yazi("grrr"), "miyav": yazi("miyav"),
         "mlem": yazi("mlem...", "#ffd3de", "#5a2034"),
         # aynı sesler İngilizce ve Almanca
         "prrr": yazi("prrr"), "schnurr": yazi("schnurr"), "meow": yazi("meow"), "miau": yazi("miau"), "unlem": yazi("!", "#ffd84a"),
         "soru": yazi("?"), "z": yazi("z", "#cfe4ff", "#27315a"), "Z": yazi("Z", "#cfe4ff", "#27315a"), "kalp": kalp()}
    r.update({f"puf{i}": puf(i) for i in range(6)})
    r.update({f"bpuf{i}": puf(i, 1.75) for i in range(6)})
    r.update({f"yumak{i}": yumak(i) for i in range(8)})
    r.update({f"top{i}": top(i) for i in range(8)})
    r.update({f"fare{i}": fare(i) for i in range(2)})
    r.update({f"mama{i}": mama(i) for i in range(3)})
    r.update({f"tuy{i}": tuy(i) for i in range(8)})
    r.update({"kutu": kutu(), "agac": agac(), "ik_agac": agac_ikonu()})
    r.update({f"somine{i}": somine(i) for i in range(SOMINE_KARE)})
    r.update({f"somine_on{i}": somine_on(i) for i in range(SOMINE_KARE)})
    r.update({f"somine_yan{i}": somine_yan(i) for i in range(SOMINE_KARE)})
    r.update({"yastik": yastik(), "hali": hali(), "koltuk": koltuk(), "koltuk_on": koltuk_on(),
              "koltuk_yan": koltuk_yan(),
              "ik_somine": kucuk(somine_on(0)), "ik_koltuk": kucuk(koltuk_on(), .7), "ik_hali": kucuk(hali(), .62)})
    r.update({"cimen": kedi_cimeni(0), "cimen_yenmis": kedi_cimeni(1),
              "kilo+": yazi("+kg", "#ffb0a0", "#4a1018"), "kilo-": yazi("-kg", "#b6f09a", "#1c3a18")})
    r.update({"otomat": mama_otomati(True), "otomat_bos": mama_otomati(False),
              "oto_kum": oto_tuvalet(0), "oto_kum_temiz": oto_tuvalet(1), "carpi": carpi()})
    r.update({"kum": kum_kabi(), "kaka": kaka_cizimi(), "cop": cop_kutusu(False), "cop_acik": cop_kutusu(True),
              "xp5": yazi("+5xp", "#ffe066"), "xp15": yazi("+15xp", "#ffe066"),
              "xp2": yazi("+2xp", "#ffe066"), "xp-5": yazi("-5xp", "#ff6b6b", "#4a1018")})
    r.update({ad: ikon(s) for ad, s in IKONLAR.items()})
    return r


# ---------------------------------------------------------------- atlas
def paketle(kareler, genislik):
    """[(ad, resim)] -> (atlas, {ad: [x, y, w, h]}) basit raf yerleşimi."""
    x = y = raf = 0
    yer = {}
    for ad, im in kareler:
        if x + im.width > genislik:
            x, y, raf = 0, y + raf, 0
        yer[ad] = [x, y, im.width, im.height]
        x, raf = x + im.width, max(raf, im.height)
    atlas = Image.new("RGBA", (genislik, y + raf))
    for ad, im in kareler:
        atlas.paste(im, yer[ad][:2])
    return atlas, yer


def paletli_kaydet(atlas, yol):
    """Atlası paletli (8 bit) PNG olarak yazar: renk sayısı az olduğundan dosya yarıya iner, kayıp olmaz."""
    a = np.asarray(atlas).copy()
    a[a[..., 3] == 0] = 0                              # saydam pikseller tek renk
    renkler, ters = np.unique(a.reshape(-1, 4), axis=0, return_inverse=True)
    if len(renkler) > 256:
        atlas.save(yol, optimize=True)
        return
    im = Image.fromarray(ters.reshape(a.shape[:2]).astype(np.uint8), "P")
    im.putpalette(renkler[:, :3].flatten().tolist())
    im.save(yol, optimize=True, transparency=bytes(renkler[:, 3].tolist()))


def dosya_adi(yas, kilo):
    return yas if not kilo else f"{yas}_k{kilo}"


def kur(yas="yetiskin", goz="cift", kuyruk="kuyruklu", kulak="cift", kilo=0, renk=None):
    """Çizim durumunu bir görünüş (ve istenirse renk) için hazırlar. renk None: yer tutucu renkler."""
    global P, KS, KILO, YUZ
    P = bicim_paleti(yas, goz, kuyruk, kulak, renk)
    KILO, KS = kilo, KILO_EK[kilo]
    YUZ = {**YUZLER["tatli"], "kr": P.get("kr", 1.)}
    izgara(P.get("olcek", 1.), P.get("kabar", 0.))


def kareleri_ciz():
    """Hazırlanmış görünüşün bütün kareleri: {"otur0": (dolu alanın kutusu, o kutunun RGBA dizisi), ...}"""
    sonuc = {}
    for ad, (n, fps, tekrar, fn) in ANIM.items():
        for i in range(n):
            a = np.asarray(fn(i, i / n).bitir())
            ys, xs = np.nonzero(a[..., 3])
            k = (int(xs.min()), int(ys.min()), int(xs.max()) + 1, int(ys.max()) + 1)
            sonuc[f"{ad}{i}"] = (k, a[k[1]:k[3], k[0]:k[2]].copy())
    return sonuc


def fark_resmi(onceki, yeni):
    """onceki -> yeni farkı: yalnızca değişen pikseller; boşalan pikseller SIL rengiyle işaretlenir."""
    degisen = (yeni != onceki).any(-1)
    fark = np.zeros_like(yeni)
    fark[degisen] = np.where(yeni[degisen][:, 3:4] > 0, yeni[degisen], np.array([*hexc(SIL), 255], np.uint8))
    return fark, int(degisen.sum())


def uret(yas, hedef, kilo=0):
    """Bir yaşın (ve kilo aşamasının) bütün görünüşlerini renkten bağımsız üretir.

    Kareler atlasta her görünüş için aynı yerde durur. Ana görünüş (iki göz, kuyruklu, iki kulak) tam
    atlas olarak yazılır. Öbür seçenekler ona göre fark olarak saklanır: farkta yalnızca değişen
    pikseller vardır (SIL rengi: "burası boşalır"), dosya birkaç kilobayt tutar.

    Her özelliğin (göz, kuyruk, kulak) her seçeneği için bir fark dosyası vardır (ör. `.kulak_buyuk`).
    Birden çok özelliği farklı olan görünüşte uygulama bu farkları sırayla üst üste bindirir. Farkların
    aynı piksele dokunduğu yerde (kıvrılıp uyurken kuyruğun başa değmesi gibi) sonuç tam tutmaz; o
    görünüşler için ayrıca küçük bir düzeltme dosyası (`.ek_...`) yazılır ve adı bilgi dosyasına
    girer. Böylece 36 görünüşün her biri, doğrudan çizimiyle piksel piksel aynı kurulur (kedi/sprite.py)."""
    global KS, KILO
    cizimler, kutular = {}, {}
    for v in VARYANTLAR:
        kur(yas, *v, kilo=kilo)
        cizimler[v] = kareleri_ciz()
        for ad, (k, _) in cizimler[v].items():           # karenin kutusu: bütün görünüşlerdeki dolu alanların birleşimi
            e = kutular.get(ad)
            kutular[ad] = k if e is None else (min(e[0], k[0]), min(e[1], k[1]), max(e[2], k[2]), max(e[3], k[3]))
    adlar = sorted(kutular, key=lambda ad: -(kutular[ad][3] - kutular[ad][1]))
    _, yer = paketle([(ad, Image.new("RGBA", (kutular[ad][2] - kutular[ad][0], kutular[ad][3] - kutular[ad][1])))
                      for ad in adlar], 1024)
    yuk = max(y + h for x, y, w, h in yer.values())

    def atlas(v):
        out = np.zeros((yuk, 1024, 4), np.uint8)
        for ad, (x, y, w, h) in yer.items():
            (x0, y0, x1, y1), a = cizimler[v][ad]
            bx, by = kutular[ad][:2]
            out[y + y0 - by:y + y1 - by, x + x0 - bx:x + x1 - bx] = a
        out[out[..., 3] == 0] = 0
        return out

    on = dosya_adi(yas, kilo)
    for eski in hedef.glob(f"{on}.*.png"):               # (artık gerekmeyen düzeltme dosyası kalmasın)
        eski.unlink()
    ana_v = VARYANTLAR[0]
    ana = atlas(ana_v)
    yazilan = [hedef / f"{on}.png"]
    paletli_kaydet(Image.fromarray(ana, "RGBA"), yazilan[0])
    tekli = {}                                           # (özellik sırası, seçenek) -> o seçeneğin atlası
    for i, (ozellik, secenekler) in enumerate(OZELLIKLER):
        for secenek in list(secenekler)[1:]:
            v = list(ana_v)
            v[i] = secenek
            tekli[i, secenek] = atlas(tuple(v))
            yazilan.append(hedef / f"{on}.{ozellik}_{secenek}.png")
            paletli_kaydet(Image.fromarray(fark_resmi(ana, tekli[i, secenek])[0], "RGBA"), yazilan[-1])
    duzeltme = []
    for v in VARYANTLAR:
        farkli = [i for i in range(3) if v[i] != ana_v[i]]
        if len(farkli) < 2:
            continue
        kurulan = ana.copy()                             # uygulamanın yapacağı gibi: farklar sırayla bindirilir
        for i in farkli:
            m = (tekli[i, v[i]] != ana).any(-1)
            kurulan[m] = tekli[i, v[i]][m]
        fark, n = fark_resmi(kurulan, atlas(v))
        if n:
            duzeltme.append(varyant_adi(*v))
            yazilan.append(hedef / f"{on}.ek_{varyant_adi(*v)}.png")
            paletli_kaydet(Image.fromarray(fark, "RGBA"), yazilan[-1])
    for yol in yazilan:                                  # uygulama rengi paletten boyar: atlas paletli olmalı
        assert Image.open(yol).mode == "P", f"{yol.name}: 256'dan çok renk, paletli yazılamadı"
    anim = {}
    for ad, (n, fps, tekrar, fn) in ANIM.items():
        anim[ad] = dict(fps=fps, tekrar=tekrar,
                        kareler=[yer[f"{ad}{i}"] + list(kutular[f"{ad}{i}"][:2]) for i in range(n)])
    veri = dict(yas=yas, tuval=[W, H], zemin=G + 1, merkez=CX, kilo=kilo, boy=P.get("olcek", 1.),
                oyuncu=P.get("oyuncu", 1.), duzeltme=duzeltme, anim=anim)
    (hedef / f"{on}.json").write_text(json.dumps(veri, ensure_ascii=False, separators=(",", ":")), "utf8")
    izgara(1.)
    KILO, KS = 0, 0.
    return len(kutular), len(duzeltme)


def _is(gorev):
    yas, kilo, hedef = gorev
    return (yas, kilo) + uret(yas, Path(hedef), kilo)


def renk_dosyasi(hedef):
    """Renk şemalarını ve yer tutucu renklerin hangi yuvaya karşılık geldiğini yazar (uygulama bunu okur)."""
    veri = dict(yuvalar={t: y for y, t in YER_TUTUCU.items()}, sil=SIL,
                renkler={ad: dict(ad=RENKLER[ad]["ad"], **renk_yuvalari(ad)) for ad in RENKLER})
    (hedef / "renkler.json").write_text(json.dumps(veri, ensure_ascii=False, indent=1), "utf8")


# Uygulama simgesi: pastel bir yuvarlağın önünde iri parlak gözlü, yanakları pembe, dili dışarıda minik
# kedi. Kafa ve yuvarlak her ana boyda (16, 24, 32) ölçüyle çizilir; gözler, burun, dil, yanaklar ve
# pırıltı her boy için elle yerleştirilir, böylece en küçük boyda da okunur.
SIMGE_RENK = dict(zemin="#ffc7d6", zemin_golge="#f9a9c1", zemin_kenar="#e884a4", kurk="#3d3856", kurk_acik="#5a5378",
                  kurk_golge="#2a2640", kontur="#17131f", kulak="#ff93ad", yanak="#ff86a4", burun="#ffa0b6",
                  dil="#ff6f91", dil_golge="#d94f74", agiz="#8f88ac", pirilti="#fff7cf")
# k: göz çevresi, K: göz bebeği, g / G: iris ve gölgesi, w: parıltı, n: burun, d / D: dil, a: ağız kenarı,
# b: yanak, p: pırıltı
SIMGE_HARF = dict(k="#0f0c18", K="#17121f", g="#8fe86c", G="#4cae4a", w="#ffffff", n="burun", d="dil", D="dil_golge",
                  a="agiz", b="yanak", p="pirilti")
SIMGE_GOZ = {32: ["..kkkk..", ".kGggGk.", "kGKKKKGk", "kgwwKKgk", "kgwwKKgk", "kgKKKwgk", ".kGggGk.", "..kkkk.."],
             24: [".kkkk.", "kwwKKk", "kwwKKk", "kKKKwk", "kGggGk", ".kkkk."],
             16: [".kk.", "kwKk", "kKKk", ".kk."]}
SIMGE_YUZ = {      # gözlerin sol üst köşeleri ve öbür parçalar: (x, y, desen)
    32: dict(goz=((6, 16), (18, 16)), parca=[(15, 22, ["nn"]), (14, 24, ["adda"]), (15, 25, ["DD"]),
                                             (4, 24, ["bbb", "bbb"]), (25, 24, ["bbb", "bbb"]),
                                             (26, 3, [".p.", "ppp", ".p."]), (4, 5, ["p"])]),
    24: dict(goz=((4, 12), (14, 12)), parca=[(11, 16, ["nn"]), (10, 18, ["adda"]), (11, 19, ["DD"]),
                                             (3, 18, ["bb", "bb"]), (19, 18, ["bb", "bb"]), (19, 2, [".p.", "ppp", ".p."])]),
    16: dict(goz=((2, 8), (10, 8)), parca=[(7, 10, ["nn"]), (7, 12, ["dd"]), (2, 12, ["b"]), (13, 12, ["b"]), (13, 1, ["p"])]),
}


def simge(n=32):
    """Uygulama simgesinin n x n pikseli (n: 16, 24 ya da 32)."""
    k = n / 32.
    yy, xx = np.mgrid[0:n, 0:n].astype(float)
    xx += .5                                             # piksel merkezleri
    yy += .5

    def el(cx, cy, rx, ry, dx=0., dy=0.):
        return np.hypot((xx - (cx + dx) * k) / (rx * k), (yy - (cy + dy) * k) / (ry * k)) < 1.

    def ucgen_(a, b, c, dx=0., dy=0.):
        def yan(p, q):
            return (xx - (p[0] + dx) * k) * ((q[1] - p[1]) * k) - (yy - (p[1] + dy) * k) * ((q[0] - p[0]) * k)
        s1, s2, s3 = yan(a, b), yan(b, c), yan(c, a)
        return ((s1 >= 0) & (s2 >= 0) & (s3 >= 0)) | ((s1 <= 0) & (s2 <= 0) & (s3 <= 0))

    def kafa_(dx=0., dy=0.):                             # geniş, tombul yanaklı kafa ve iki kulak
        m = el(16, 20.0, 11.8, 8.4, dx, dy) | el(16, 22.6, 12.6, 5.9, dx, dy)
        for s in (-1, 1):
            m |= ucgen_((16 + s * 12.0, 18.0), (16 + s * 4.6, 13.4), (16 + s * 10.6, 4.4), dx, dy)
        return m

    out = np.zeros((n, n, 4), np.uint8)

    def boya(m, renk):
        out[m] = (*hexc(SIMGE_RENK.get(renk, renk)), 255)

    r = np.hypot(xx - 16 * k, yy - 16.4 * k)
    boya(r < 15.6 * k, "zemin_kenar")
    boya(r < 14.5 * k, "zemin")
    boya((r < 14.5 * k) & ~(np.hypot(xx - 16 * k, yy - 14.2 * k) < 14.7 * k), "zemin_golge")
    m = kafa_()
    kenar = np.zeros_like(m)
    for dy_, dx_ in ((0, 1), (0, -1), (1, 0), (-1, 0)):
        kenar |= np.roll(np.roll(m, dy_, 0), dx_, 1)
    boya(kenar & ~m, "kontur")
    boya(m, "kurk")
    boya(m & ~kafa_(1.2, 1.6), "kurk_acik")              # sol üstten gelen yumuşak ışık
    boya(m & ~kafa_(0., -1.7) & (yy > 21 * k), "kurk_golge")      # çene altı
    for s in (-1, 1):
        boya(ucgen_((16 + s * 10.8, 14.6), (16 + s * 7.0, 12.8), (16 + s * 10.1, 7.4)) & m, "kulak")

    def harita(x0, y0, satirlar):
        for j, satir in enumerate(satirlar):
            for i, h in enumerate(satir):
                if h != "." and 0 <= y0 + j < n and 0 <= x0 + i < n:
                    c = SIMGE_HARF[h]
                    out[y0 + j, x0 + i] = (*hexc(SIMGE_RENK.get(c, c)), 255)

    for gx, gy in SIMGE_YUZ[n]["goz"]:
        harita(gx, gy, SIMGE_GOZ[n])
    for x0, y0, satirlar in SIMGE_YUZ[n]["parca"]:
        harita(x0, y0, satirlar)
    return Image.fromarray(out, "RGBA")


def ikon_dosyasi(hedef):
    """Uygulama simgesi (.ico). Üç ana boy elle ayarlıdır; büyük boylar onların tam katıdır (keskin pikseller)."""
    kaynak = {16: (16, 1), 24: (24, 1), 32: (32, 1), 48: (24, 2), 64: (32, 2), 128: (32, 4), 256: (32, 8)}
    resimler = [simge(n).resize((n * kat, n * kat), Image.NEAREST) for n, kat in kaynak.values()]
    resimler[-1].save(hedef / "kedi.ico", sizes=[(b, b) for b in kaynak], append_images=resimler[:-1])
    return simge(32)


def main():
    hedef = Path(__file__).resolve().parent.parent / "assets"
    hedef.mkdir(exist_ok=True)
    import multiprocessing
    import sys
    kilolar = [0] if "--hizli" in sys.argv else range(len(KILO_EK))        # --hizli: yalnızca normal kilo
    isler = [(yas, kilo, str(hedef)) for yas in YASLAR for kilo in kilolar]
    if "--efekt" in sys.argv:                            # --efekt: kediler yeniden çizilmez; yalnızca simgeler,
        isler = []                                       # oyuncaklar, eşyalar ve yazılar (birkaç saniye sürer)
    with multiprocessing.Pool() as havuz:
        for yas, kilo, n, ek in havuz.imap_unordered(_is, isler):
            print(yas, f"kilo {kilo}:", n, "kare,", len(VARYANTLAR), "görünüş,", ek, "düzeltme", flush=True)
    renk_dosyasi(hedef)
    kur(renk="siyah")
    ikon_dosyasi(hedef)
    atlas, yer = paketle(sorted(efektler().items(), key=lambda k: -k[1].height), 480)
    atlas.save(hedef / "efektler.png", optimize=True)
    (hedef / "efektler.json").write_text(json.dumps(yer), "utf8")


if __name__ == "__main__":
    main()
