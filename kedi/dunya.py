"""Kedinin yaşadığı dünya: ekranın zemini, duvarları ve pencerelerin üst kenarları.

Bütün ölçüler "sprite pikseli" cinsindendir (ekran pikseli / kedi ölçeği); böylece
kedinin hızı, zıplama gücü gibi değerler seçilen boyuttan bağımsız kalır.
"""
from dataclasses import dataclass


@dataclass
class Platform:
    kimlik: object      # pencere tanıtıcısı ya da "zemin"
    y: float
    x0: float
    x1: float
    zemin: bool = False

    def icinde(self, x, pay=0.):
        return self.x0 - pay <= x <= self.x1 + pay


class Dunya:
    def __init__(self, sol, ust, sag, alt, platformlar=()):
        self.sol, self.ust, self.sag, self.alt = sol, ust, sag, alt
        self.zemin = Platform("zemin", alt, sol, sag, True)
        self.platformlar = list(platformlar) + [self.zemin]
        # Yan yana başka bir ekran varsa o kenar duvar değil geçittir:
        # {-1 (sol) / +1 (sağ): komşu ekranın zemini bu zeminden ne kadar aşağıda}
        self.kapi = {}

    def inis(self, x, y0, y1):
        """x hizasında y0'dan y1'e inerken ilk basılacak platform (yoksa None)."""
        en = None
        for p in self.platformlar:
            if p.x0 <= x <= p.x1 and y0 <= p.y <= y1 and (en is None or p.y < en.y):
                en = p
        if en is None and y1 >= self.alt:
            en = self.zemin
        return en

    def bul(self, kimlik, x, pay=6.):
        for p in self.platformlar:
            if p.kimlik == kimlik and p.icinde(x, pay):
                return p
        return None


def zemin_hesapla(sol, ust, sag, alt, calisma_alt, cubuklar):
    """Kedinin bastığı yerin y'si. Normalde çalışma alanının altıdır. Görev çubuğu otomatik gizleniyorsa
    çalışma alanı onu saymaz; o zaman çubuk yukarı kaydıkça zemin de onun üst kenarıyla birlikte yükselir.

    (sol, ust, sag, alt): ekranın tamamı; cubuklar: görev çubuklarının kutuları [(l, t, r, b)]."""
    zemin = calisma_alt
    for l, t, r, b in cubuklar:
        yatay = (r - l) > (b - t)
        if yatay and l < sag and r > sol and b >= alt - 2 and (ust + alt) / 2 < t < zemin:
            zemin = t
    return zemin


def tam_ekran_mi(kutular, sol, ust, sag, alt, siradan=()):
    """Ekranı (görev çubuğu dahil) bir pencere mi kaplıyor: oyun, tam ekran video...

    kutular en üstteki pencereden alta sıralıdır. Ekranın en az yarısını örten en üstteki
    pencereye bakılır; o pencere ekranın tamamını kaplıyorsa tam ekrandır.
    siradan: büyütülmüş sıradan pencerelerin kimlikleri. Görev çubuğu kendiliğinden gizleniyorsa onlar da
    bütün ekranı kaplar, ama tam ekran sayılmazlar (yoksa kedi her büyütülmüş pencerede kaybolurdu).
    """
    alan = (sag - sol) * (alt - ust)
    for kimlik, l, t, r, b in kutular:
        kesisim = max(0, min(r, sag) - max(l, sol)) * max(0, min(b, alt) - max(t, ust))
        if kesisim >= alan * .5:
            return kimlik not in siradan and l <= sol + 1 and t <= ust + 1 and r >= sag - 1 and b >= alt - 1
    return False


def platformlari_hesapla(kutular, sol, ust, sag, alt, min_gen=44., ust_pay=56., alt_pay=24.):
    """Pencere kutularından üzerine basılabilir üst kenar parçalarını çıkarır.

    kutular: [(kimlik, sol, üst, sağ, alt)], en üstteki pencere ilk sırada.
    Bir üst kenarın, daha üstteki pencerelerce örtülen kısımları atılır.
    """
    sonuc = []
    for i, (k, l, t, r, b) in enumerate(kutular):
        if not (ust + ust_pay <= t <= alt - alt_pay):
            continue
        parcalar = [(max(l, sol), min(r, sag))]
        for _, l2, t2, r2, b2 in kutular[:i]:
            if not (t2 <= t < b2):
                continue
            yeni = []
            for a, c in parcalar:
                if r2 <= a or l2 >= c:
                    yeni.append((a, c))
                    continue
                if l2 > a:
                    yeni.append((a, l2))
                if r2 < c:
                    yeni.append((r2, c))
            parcalar = yeni
        sonuc += [Platform(k, t, a, c) for a, c in parcalar if c - a >= min_gen]
    return sonuc


KENAR_PAYI = 40.           # yere konan eşyalar ekran kenarına en çok bu kadar yaklaşır
YAN_YARI = 22.             # şömine ve koltuğun yandan (profil) çiziminin yarı genişliği


def kenara_yasla(x, sol, sag):
    """Ekranın kenarına kadar sürüklenen şömine / koltuk kenara yaslanır: çizimi kenara değer."""
    if x <= sol + KENAR_PAYI + .5:
        return sol + YAN_YARI
    if x >= sag - KENAR_PAYI - .5:
        return sag - YAN_YARI
    return x


def gorunus(x, sol, sag):
    """Şömine ve koltuk ekrandaki yerlerine göre döner; önleri hep ekranın ortasına bakar:
    kenara yaslanmışsa tam yandan ("sol_kenar" / "sag_kenar"), sol üçte birde sağa dönük çapraz ("sol"),
    ortada tam karşıdan ("orta"), sağ üçte birde sola dönük çapraz ("sag")."""
    if x <= sol + KENAR_PAYI + .5:
        return "sol_kenar"
    if x >= sag - KENAR_PAYI - .5:
        return "sag_kenar"
    oran = (x - sol) / max(1., sag - sol)
    return "sol" if oran < 1 / 3 else "sag" if oran > 2 / 3 else "orta"


SOMINE_YAKIN = 180.        # koltuk şömineye bu kadar yakınsa (sprite pikseli) ona döner


def koltuk_gorunusu(x, sol, sag, somine_x=None):
    """Koltuğun görünüşü. Şömine önceliklidir: ekranda şömine varsa ve koltuk ona yakınsa koltuk
    şömineye döner; şömine yoksa ya da uzaktaysa ekranın ortasına bakar (bkz. gorunus).
    Ekran kenarına yaslanmış koltuk her durumda yandan görünür (zaten içeriye bakar)."""
    g = gorunus(x, sol, sag)
    if somine_x is None or g.endswith("kenar"):
        return g
    fark = somine_x - x
    if 12 <= abs(fark) <= SOMINE_YAKIN:
        return "sol" if fark > 0 else "sag"        # "sol" çizimi sağa, "sag" çizimi sola bakar
    return g
