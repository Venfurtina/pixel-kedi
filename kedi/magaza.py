"""XP ve mağaza.

XP iki yoldan kazanılır: kediyi elle beslemek ve kumdaki kakayı çöpe atmak (kedi/beyin.py).
Kedi çok yüksekten düşerse biraz XP gider. Mağazadaki ögeler yeterli XP birikince açılabilir;
açmak XP'yi azaltmaz: fiyatlar harcanan para değil, ulaşılması gereken eşiktir.
(Harcansın istenirse XP_HARCANIR = True.)
"""

FIYAT = {"top": 20, "fare": 80, "kutu": 150, "olta": 240, "agac": 350,
         "yastik": 100, "hali": 180, "koltuk": 300, "somine": 500,
         "cimen": 120, "kedi2": 600, "otomat": 800, "oto_kum": 1000}
SAYFALAR = (("top", "fare", "kutu", "olta", "agac"),            # 1. sayfa: oyuncak mağazası
            ("yastik", "hali", "koltuk", "somine"),             # 2. sayfa: eşya mağazası (rahat köşe)
            ("cimen", "kedi2", "otomat", "oto_kum"))            # 3. sayfa: bakım
# yere konan, sürüklenip yerleştirilen ögeler
YERLESIK = ("kutu", "agac", "otomat", "oto_kum", "cimen", "yastik", "hali", "koltuk", "somine")
HEP_ACIK = ("yumak",)
XP_HARCANIR = False
DENEME = False      # deneme modu (deneme_modu.bat): o oturumda her şey açıktır, kayıtlı XP'ye dokunulmaz


def acik_mi(ayar, ad):
    return DENEME or ad in HEP_ACIK or ad in ayar["acik"]


def acilabilir(ayar, ad):
    return ad in FIYAT and not acik_mi(ayar, ad) and ayar["xp"] >= FIYAT[ad]


def ac(ayar, ad):
    """Yeterli XP varsa ögeyi açar."""
    if not acilabilir(ayar, ad):
        return False
    ayar["acik"] = ayar["acik"] + [ad]
    if XP_HARCANIR:
        ayar["xp"] -= FIYAT[ad]
    return True


def xp_ekle(ayar, miktar):
    """XP kazanılır ya da (yüksekten düşünce) kaybedilir; toplam sıfırın altına inmez.
    Açılmış ögeler, XP sonradan eşiğin altına düşse de açık kalır."""
    ayar["xp"] = max(0, int(ayar["xp"]) + int(miktar))
    return ayar["xp"]


def duzelt(ayar):
    """Ayarları tutarlı hale getirir: kilitli bir öge seçili ya da kurulu kalmasın."""
    ayar["xp"] = max(0, int(ayar["xp"]))
    ayar["acik"] = [a for i, a in enumerate(ayar["acik"]) if a in FIYAT and a not in ayar["acik"][:i]]
    if not acik_mi(ayar, ayar["oyuncak"]):
        ayar["oyuncak"] = HEP_ACIK[0]
    for ad in YERLESIK + ("kedi2",):
        if ayar.get(ad) and not acik_mi(ayar, ad):
            ayar[ad] = False
