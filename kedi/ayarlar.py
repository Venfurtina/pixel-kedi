"""Kullanıcı ayarları: küçük bir JSON dosyasında saklanır."""
import json
import os
import sys
from pathlib import Path

# Avatar: kedinin görünüşü beş seçimden oluşur. Çizimler yaş başına üretilir; göz, kuyruk ve kulak
# seçenekleri ana çizime göre fark olarak saklanır, renk açılışta boyanır (bkz. araclar/sprite_uret.py
# ve kedi/sprite.py).
RENKLER = ("siyah", "turuncu_tekir", "gri_tekir", "smokin", "beyaz", "kahve_tekir", "krem")
YASLAR = ("yetiskin", "yavru")
GOZLER = ("cift", "tek", "kor")            # iki gözü görüyor / tek gözlü / görmüyor
KUYRUKLAR = ("kuyruklu", "kuyruksuz")
KULAKLAR = ("cift", "buyuk", "kucuk", "yarali", "tek", "yok")      # normal / büyük / küçük / yaralı / tek kulaksız / kulaksız
AVATAR = dict(renk=RENKLER, yas=YASLAR, goz=GOZLER, kuyruk=KUYRUKLAR, kulak=KULAKLAR)    # anahtar -> geçerli değerler
# eski sürümlerdeki hazır "tür"lerin avatar karşılığı (renk, yaş, göz, kuyruk)
ESKI_TUR = {"siyah": ("siyah", "yetiskin", "cift", "kuyruklu"),
            "turuncu_tekir": ("turuncu_tekir", "yetiskin", "cift", "kuyruklu"),
            "gri_tekir": ("gri_tekir", "yetiskin", "cift", "kuyruklu"),
            "smokin": ("smokin", "yetiskin", "cift", "kuyruklu"),
            "beyaz": ("beyaz", "yetiskin", "cift", "kuyruklu"),
            "tek_goz": ("kahve_tekir", "yetiskin", "tek", "kuyruklu"),
            "yavru": ("krem", "yavru", "cift", "kuyruklu")}

VARSAYILAN = dict(renk="siyah", yas="yetiskin", goz="cift", kuyruk="kuyruklu", kulak="cift",     # birinci kedinin avatarı
                  renk2="krem", yas2="yavru", goz2="cift", kuyruk2="kuyruklu", kulak2="cift",    # ikinci kedinin avatarı
                  avatar_secildi=False,      # avatar düzenleyici ilk açılışta bir kez kendiliğinden açılır
                  guncelleme="sor",          # yeni sürüm: "otomatik" kendiliğinden kur, "sor" önce sor, "kapali" hiç bakma
                  kendi_kur_onay=False,      # kurulu kedide "kendiliğinden kur" uyarısı okunup onaylandı mı
                  olcek=2, oyuncak="yumak", uyku="normal", kovala=True, oyuncak_omru=25,
                  ses=True, dil="",          # dil boşsa işletim sisteminin dili kullanılır
                  tam_ekran_gizle=True,      # oyun / tam ekran video açıkken kedi görünmez
                  agac=False, kutu=False,    # kedi ağacı / karton kutu yerde mi
                  otomat=False, oto_kum=False,   # mama otomatı / otomatik tuvalet kurulu mu
                  cimen=False,                   # kedi çimeni yerde mi
                  yastik=False, hali=False, koltuk=False, somine=False,      # rahat köşe eşyaları
                  yastik_yer=-1., hali_yer=-1., koltuk_yer=-1., somine_yer=-1.,
                  # nereye yerleştirildikleri (ekran genişliğinin oranı; -1: varsayılan)
                  agac_yer=-1., kutu_yer=-1., otomat_yer=-1., oto_kum_yer=-1., cimen_yer=-1.,
                  kilo=0, kilo2=0,               # kedilerin kilo aşaması (0 normal .. 4): açılışta böyle başlarlar
                  sevme_sn=0., sevme_sn2=0.,     # bir sonraki sevme XP'sine doğru birikmiş saniye (her kedi için)
                  kedi2=False,                   # ikinci kedi yanında mı
                  ad="", ad2="",                 # kedilerin adları (boşsa ad etiketi gösterilmez)
                  xp=0, acik=[])             # kazanılan XP ve mağazadan açılan ögeler


AD_UZUNLUK = 16            # bir kedi adının en fazla uzunluğu
IMZA = "pixel_kedi_ilerleme"   # dışa aktarılan dosyanın imzası


def _dosya():
    if sys.platform == "win32":
        kok = Path(os.environ.get("APPDATA") or Path.home())
    else:
        kok = Path(os.environ.get("XDG_CONFIG_HOME") or Path.home() / ".config")
    return kok / "pixel-kedi" / "ayar.json"


def klasor():
    return _dosya().parent


def temizle(okunan):
    """Okunan (ya da içe aktarılan) ayarları güvenli hale getirir: yalnızca bilinen anahtarlar, doğru
    türde ve makul aralıkta değerler geçer; gerisi varsayılanda kalır."""
    a = {k: (list(v) if isinstance(v, list) else v) for k, v in VARSAYILAN.items()}
    if not isinstance(okunan, dict):
        return a
    for ek in ("", "2"):                            # eski sürüm: hazır tür -> avatar
        eski = okunan.get("tur" + ek)
        if isinstance(eski, str) and eski in ESKI_TUR and "renk" + ek not in okunan:
            okunan = dict(okunan, **{k + ek: v for k, v in zip(AVATAR, ESKI_TUR[eski])})
    for k, v in okunan.items():
        if k not in a:
            continue
        d = a[k]
        if isinstance(d, bool):
            if isinstance(v, bool):
                a[k] = v
        elif isinstance(d, int):
            if isinstance(v, int) and not isinstance(v, bool):
                a[k] = v
        elif isinstance(d, float):
            if isinstance(v, (int, float)) and not isinstance(v, bool) and v == v and abs(v) < 1e9:
                a[k] = float(v)
        elif isinstance(d, str):
            if isinstance(v, str):
                a[k] = v[:AD_UZUNLUK if k.startswith("ad") else 40]
        elif isinstance(d, list):
            if isinstance(v, list):
                a[k] = [x[:24] for x in v if isinstance(x, str)][:64]
    for k in a:                                     # aralıklar
        if k.endswith("_yer"):
            a[k] = max(-1., min(1., a[k]))
        elif k.startswith("kilo"):
            a[k] = max(0, min(4, a[k]))
        elif k.startswith("sevme_sn"):
            a[k] = max(0., min(20., a[k]))
    a["xp"] = max(0, min(10 ** 7, a["xp"]))
    if a["guncelleme"] not in ("otomatik", "sor", "kapali"):
        a["guncelleme"] = VARSAYILAN["guncelleme"]
    for ek in ("", "2"):                            # avatar seçimleri yalnızca bilinen değerleri alır
        for k, gecerli in AVATAR.items():
            if a[k + ek] not in gecerli:
                a[k + ek] = VARSAYILAN[k + ek]
    return a


def yukle():
    try:
        return temizle(json.loads(_dosya().read_text("utf8")))
    except (OSError, ValueError):
        return temizle(None)


def disa_aktar(a, yol):
    """İlerlemeyi (XP, açılan ögeler, kediler, eşyaların yeri, ayarlar) başka bilgisayara taşınacak bir dosyaya yazar."""
    from . import SURUM
    Path(yol).write_text(json.dumps({IMZA: 1, "surum": SURUM, "ayar": a}, ensure_ascii=False, indent=1), "utf8")


def ice_aktar(yol):
    """Dışa aktarılmış bir dosyayı okur; temizlenmiş ayarları döndürür. Dosya bu uygulamanın değilse ValueError."""
    d = Path(yol)
    if d.stat().st_size > 1_000_000:
        raise ValueError("dosya çok büyük")
    veri = json.loads(d.read_text("utf8"))
    if not isinstance(veri, dict) or IMZA not in veri or not isinstance(veri.get("ayar"), dict):
        raise ValueError("bu bir Pixel Kedi ilerleme dosyası değil")
    return temizle(veri["ayar"])


def kaydet(a):
    try:
        d = _dosya()
        d.parent.mkdir(parents=True, exist_ok=True)
        d.write_text(json.dumps(a, ensure_ascii=False, indent=1), "utf8")
    except OSError:
        pass
