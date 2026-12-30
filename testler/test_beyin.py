"""Ekransız benzetim: kediyi saatlerce rastgele fare, pencere ve oyuncakla yaşatır.

    python -m testler.test_beyin        (ya da: pytest testler)
"""
import json
import math
import random
from collections import Counter
from pathlib import Path

from kedi.beyin import (AV_YATAY, AV_YUKARI, CIMEN_ARASI, CIMEN_KREDI, DUS_MAX, DUSME_CEZA, DUVAR, KAKA_OMRU,
                        KAKA_XP, KEN, KILO_HIZ, KILO_KUM, KILO_MAX, KILO_MIN_SURE, KILO_SURE, KOSU_KREDI,
                        KUM_ARASI, MAMA_XP, MIRLAMA, OTOKUM_XP, OTOMAT_XP, SES_ARASI, SEVME_XP, SEVME_XP_SURE,
                        TOK_SURE, YEMEK_CEZA, YUKSEK_DUSUS, YURU, Kedi, tanistir)
from kedi.dunya import Dunya, Platform, platformlari_hesapla, tam_ekran_mi, zemin_hesapla
from kedi.oyuncak import Olta, Oyuncak

ASSETS = Path(__file__).resolve().parent.parent / "assets"


def meta_oku(yas="yetiskin", kilo=0, kor=False):
    """Bir yaşın (ve kilo aşamasının) kare bilgisi; kor: görmeyen kedi (uygulamada bunu kedi/sprite.py ekler)."""
    ad = yas + (f"_k{kilo}" if kilo else "")
    return dict(json.loads((ASSETS / f"{ad}.json").read_text("utf8")), kor=kor)


META = meta_oku()
SOL, UST, SAG, ALT = 0., 0., 960., 520.


AGAC_X = SAG - 52.


def dunya_kur(kutular, agac=False):
    raflar = [Platform(("agac", i), ALT - h, AGAC_X + a, AGAC_X + b)
              for i, (a, b, h) in enumerate(((-31, 5, 47), (-6, 26, 91)))] if agac else []
    return Dunya(SOL, UST, SAG, ALT, platformlari_hesapla(kutular, SOL, UST, SAG, ALT) + raflar)


def _birak(kedi, x, y):
    """Kediyi havada bir noktaya koyup düşmeye bırakır."""
    kedi.x, kedi.y = x, y
    kedi.durum, kedi.platform = "hava", None
    kedi.basla(kedi.d_dus)


def rastgele_kutular(r):
    k = []
    for i in range(r.randint(0, 4)):
        w, h = r.uniform(150, 500), r.uniform(100, 350)
        l, t = r.uniform(-50, SAG - 100), r.uniform(-20, ALT - 60)
        k.append((100 + i, l, t, l + w, t + h))
    return k


def test_platformlar():
    # üstteki pencere alttakinin üst kenarının ortasını örtüyor -> iki parça
    p = platformlari_hesapla([(1, 300, 100, 500, 400), (2, 100, 200, 800, 450)], SOL, UST, SAG, ALT)
    assert [(q.kimlik, q.y, q.x0, q.x1) for q in p] == [(1, 100, 300, 500), (2, 200, 100, 300), (2, 200, 500, 800)]
    # ekranı kaplayan pencerenin üstüne çıkılmaz, altındakiler de örtülür
    p = platformlari_hesapla([(1, 0, 0, 960, 520), (2, 100, 200, 800, 450)], SOL, UST, SAG, ALT)
    assert p == []
    d = dunya_kur([(1, 300, 100, 500, 400)])
    assert d.inis(400, 50, 150).kimlik == 1 and d.inis(600, 50, 150) is None and d.inis(600, 50, 9999).zemin


def benzet(tohum, saat=1.0, olaylar=True):
    r = random.Random(tohum)
    kutular = rastgele_kutular(r)
    agac = olaylar and tohum % 2 == 0
    d = dunya_kur(kutular, agac)
    kedi = Kedi(META, d, rng=random.Random(tohum + 1))
    kedi.agac_x = AGAC_X if agac else None
    if olaylar and tohum % 3 == 0:                       # rahat köşe: şömine, yastık, halı
        kedi.somine_x, kedi.yastik_x, kedi.hali_x = 420., 330., 520.
    olta, kutu_bitis = None, 0.
    gorulen, animler = Counter(), Counter()
    mx, my, hedef = 500., 300., (500., 300.)
    fare_modu, mod_bitis = "dur", 0.
    oy = None
    toplam_xp = [0]
    son_ses = None
    t, dt = 0., 1 / 30
    yerde_degil = 0.
    while t < saat * 3600:
        t += dt
        # --- fare
        if t > mod_bitis:
            fare_modu = r.choice(["dur", "dur", "gez", "gez", "kedide", "uzak", "cember"]) if olaylar else "uzak"
            mod_bitis = t + r.uniform(3, 30)
        if fare_modu == "gez":
            if math.hypot(hedef[0] - mx, hedef[1] - my) < 10:
                hedef = (r.uniform(SOL, SAG), r.uniform(UST, ALT))
            a = math.atan2(hedef[1] - my, hedef[0] - mx)
            mx, my = mx + math.cos(a) * 400 * dt, my + math.sin(a) * 400 * dt
        elif fare_modu == "kedide":
            l, u, rr, b = kedi.kutu()
            mx, my = (l + rr) / 2 + math.sin(t * 5) * 6, (u + b) / 2
        elif fare_modu == "uzak":
            mx, my = SAG - 5, UST + 5
        elif fare_modu == "cember":                        # kedinin çevresinde halka çiz
            mx, my = kedi.x + 60 * math.cos(t * 7), kedi.y - 22 + 45 * math.sin(t * 7)
        # --- olaylar
        if olaylar:
            if r.random() < dt / 40:                       # pencereler değişti
                kutular = rastgele_kutular(r)
                d = dunya_kur(kutular, agac)
                kedi.dunya_guncelle(d)
            if olta is None and oy is None and r.random() < dt / 150:      # kullanıcı tüylü oltayı aldı
                olta = Olta(mx, my, omur=r.uniform(10, 40))
            if kedi.kutu_x is None and r.random() < dt / 200:              # yere karton kutu kondu
                kedi.kutu_x, kutu_bitis = r.uniform(60, 900), t + r.uniform(20, 90)
            if kedi.kutu_x is not None and t > kutu_bitis:
                kedi.kutu_x = None
            if kutular and r.random() < dt / 15:           # bir pencere taşındı
                i = r.randrange(len(kutular))
                k, l, u, rr, b = kutular[i]
                dx, dy = r.uniform(-40, 40), r.uniform(-30, 30)
                kutular[i] = (k, l + dx, u + dy, rr + dx, b + dy)
                d = dunya_kur(kutular, agac)
                kedi.dunya_guncelle(d, {k: (dx, dy)})
            if r.random() < dt / 90 and not kedi.tutuluyor:  # kullanıcı kediyi tuttu
                kedi.tut()
                tut_bitis = t + r.uniform(.3, 4)
            if kedi.tutuluyor:
                mx, my = mx + r.uniform(-6, 6), _s(my + r.uniform(-6, 5), 0, ALT)
                if t > tut_bitis:
                    kedi.birak(r.uniform(-300, 300), r.uniform(-300, 100))
            if oy is None and olta is None and r.random() < dt / 60:
                oy = Oyuncak(r.choice(["yumak", "top", "fare"]), r.uniform(50, 900), r.uniform(50, 400),
                             r.uniform(-300, 300), r.uniform(-300, 0), omur=r.uniform(8, 25))
            if r.random() < dt / 600:
                kedi.uyut()
        if oy is not None:
            oy.adim(dt, d)
            assert SOL - 1 <= oy.x <= SAG + 1 and oy.y <= ALT + 1, ("oyuncak dışarıda", oy.x, oy.y)
        if olta is not None:
            olta.adim(dt, (mx, my), d)
            assert all(math.isfinite(v) for p in olta.p for v in p) and olta.y <= ALT
            if not olta.canli:
                olta = None
        kedi.adim(dt, (mx, my), oy, olta)
        if kedi.kutuda:
            assert kedi.davranis == "d_kutu" and kedi.kutu_x is not None and abs(kedi.x - kedi.kutu_x) < 5
        if kedi.sesler:                                    # miyv sesi en çok iki dakikada bir
            assert len(kedi.sesler) == 1 and (son_ses is None or kedi.saat - son_ses >= SES_ARASI - .01)
            son_ses = kedi.saat
            kedi.sesler.clear()
        for k in kedi.kirinti:                             # kırıntılar kedinin penceresinden taşmasın
            assert abs(k[0]) < 50 and -94 < k[1] < 2, k
        assert not kedi.gorunmez and not kedi.bitti
        if oy is not None and not oy.canli:
            oy = None
        # --- değişmezler
        ad, i = kedi.kare()
        assert 0 <= i < len(META["anim"][ad]["kareler"])
        assert math.isfinite(kedi.x) and math.isfinite(kedi.y)
        if kedi.durum != "tutulan" and not kedi.geciyor:
            assert SOL + KEN - 1 <= kedi.x <= SAG - KEN + 1, (kedi.davranis, kedi.durum, kedi.x)
            assert UST + 30 <= kedi.y <= ALT + .01, (kedi.davranis, kedi.durum, kedi.y)
        if kedi.durum == "yer":
            p = kedi.platform
            assert p is not None and abs(kedi.y - p.y) < .01 and p.x0 - 7 <= kedi.x <= p.x1 + 7, (kedi.davranis, kedi.x, p)
            assert p in d.platformlar, (kedi.davranis, p)
            yerde_degil = 0
        else:
            yerde_degil += dt
            assert kedi.durum == "tutulan" or yerde_degil < 60, (kedi.davranis, kedi.durum)
        if kedi.uyuyor:
            assert kedi.davranis == "d_uyu"
        if kedi.mama is not None:
            assert kedi.mama[3] < 200 and SOL < kedi.mama[0] < SAG
        if kedi.kum is not None:
            assert kedi.kum["yas"] < 400 and kedi.kum["kaka_yas"] <= KAKA_OMRU + 30
            if olaylar and kedi.kum["durum"] == "kaka" and not kedi.kumda and r.random() < dt / 20:
                assert kedi.kaka_temizle()                 # kullanıcı kakayı çöpe attı
        if kedi.kumda:
            assert kedi.davranis == "d_kum" and abs(kedi.x - kedi.kum["x"]) < 1
        if olaylar and r.random() < dt / 120:
            kedi.besle()
        for o in kedi.olaylar:
            if o[0] == "kilo":                             # (rastgele besleme bazen tokken denk gelir)
                assert 0 <= o[1] <= KILO_MAX and o[1] == kedi.kilo and o[2] in (-1, 1)
                continue
            assert o[0] == "xp" and (o[1], o[2]) in ((MAMA_XP, "mama"), (KAKA_XP, "kaka"), (-DUSME_CEZA, "dusme"),
                                                    (SEVME_XP, "sevme"))
            toplam_xp[0] += o[1]
        kedi.olaylar.clear()
        assert 0 <= kedi.sevme_sn < SEVME_XP_SURE
        assert 0 <= kedi.kilo <= KILO_MAX and 0 <= kedi.kilo_kredi <= KILO_SURE - KILO_MIN_SURE
        benzet.kilolar = getattr(benzet, "kilolar", set()) | {kedi.kilo}
        for e in kedi.efektler:
            assert e[2] >= -(META["zemin"] + 16), e          # efekt pencerenin üstünden taşmasın
        gorulen[kedi.davranis] += 1
        animler[ad] += 1
    benzet.adim_sayisi = getattr(benzet, "adim_sayisi", 0) + int(t / dt)
    benzet.xp = getattr(benzet, "xp", 0) + toplam_xp[0]
    return gorulen, animler


def _s(v, a, b):
    return max(a, min(b, v))


def uzun_benzetim():
    toplam, animler = Counter(), Counter()
    for tohum in range(12):
        g, a = benzet(tohum, saat=1.)
        toplam += g
        animler += a
    for tohum in range(3):                       # kimse ilgilenmezken: kendi halinde, arada mama yer
        g, a = benzet(100 + tohum, saat=.5, olaylar=False)
        toplam += g
        animler += a
    eksik = set(META["anim"]) - set(animler)
    assert not eksik, f"hiç oynamayan animasyonlar: {eksik}"
    for d in ("d_sevil", "d_avla", "d_oyna", "d_uyu", "d_uyan", "d_tirman", "d_atla_sec",
              "d_yalan", "d_asili", "d_dus", "d_deli", "d_asagi_bak", "d_don", "d_sersem", "d_mama",
              "d_olta", "d_kutu", "d_kum"):
        assert toplam[d] > 0, f"{d} hiç çalışmadı"
    return toplam, animler


def test_uzun_benzetim():
    uzun_benzetim()


def test_uyurken_kovalamaz():
    d = dunya_kur([])
    kedi = Kedi(META, d, rng=random.Random(3))
    for _ in range(90):
        kedi.adim(1 / 30, (900, 10))
    kedi.uyut()
    t = 0
    while not kedi.uyuyor and t < 120:
        kedi.adim(1 / 30, (900, 10))
        t += 1 / 30
    assert kedi.uyuyor
    x = kedi.x
    for i in range(30 * 15):                     # fare deli gibi dolaşıyor ama kedinin üstüne gelmiyor
        kedi.adim(1 / 30, (400 + 300 * math.sin(i / 5), 60 + 40 * math.cos(i / 7)))
        assert kedi.davranis == "d_uyu" and kedi.x == x
    for i in range(30):                          # üstüne gelince uyanır ve kendini sevdirir
        l, u, r, b = kedi.kutu()
        kedi.adim(1 / 30, ((l + r) / 2 + (i % 3), (u + b) / 2))
    assert kedi.davranis == "d_uyan" and not kedi.uyuyor
    for i in range(60):
        kedi.adim(1 / 30, (kedi.x + (i % 5), kedi.y - 10))
    assert kedi.anim in ("sevil", "yuvarlan", "yan_yat") and any(e[0] in MIRLAMA for e in kedi.efektler)


def test_yuksekten_atlamaz():
    # zeminden 400 piksel yukarıdaki pencere: DUS_MAX'tan yüksek, hemen atlamamalı
    d = dunya_kur([(1, 300, 100, 700, 300)])
    kedi = Kedi(META, d, rng=random.Random(5), ayar=dict(kovala=False))
    _birak(kedi, 500, 90)
    assert ALT - 100 > DUS_MAX
    for i in range(30 * 30):
        kedi.adim(1 / 30, (5, 5))
        if i > 60:                               # pencerenin üstünden aşağı inmemeli
            assert (kedi.platform is None or kedi.platform.kimlik == 1) and kedi.y <= 100.5, (i, kedi.davranis)
    for i in range(30 * 400):                    # ama sonsuza dek de mahsur kalmaz
        kedi.adim(1 / 30, (5, 5))
        if kedi.platform is not None and kedi.platform.zemin:
            break
    assert kedi.platform is not None and kedi.platform.zemin
    assert "d_cesaret" in kedi.gecmis


def test_duvar_yolu():
    # duvara yakın yüksek pencere: kedi duvara atlayıp tutunarak inebilmeli
    d = dunya_kur([(1, 560, 150, 880, 300)])
    kedi = Kedi(META, d, rng=random.Random(11), ayar=dict(kovala=False))
    _birak(kedi, 700, 140)
    for i in range(30 * 600):
        kedi.adim(1 / 30, (5, 5))
        if kedi.platform is not None and kedi.platform.zemin:
            break
    assert kedi.platform is not None and kedi.platform.zemin
    assert "d_duvara_atla" in kedi.gecmis or "d_cesaret" in kedi.gecmis
    gorulen = set()
    for tohum in range(40):
        kedi = Kedi(META, d, rng=random.Random(tohum), ayar=dict(kovala=False))
        _birak(kedi, 700, 140)
        for i in range(30 * 200):
            kedi.adim(1 / 30, (5, 5))
            gorulen.add(kedi.davranis)
    assert "d_duvara_atla" in gorulen


def _yere_kondur(kedi, imlec=(950, 5)):
    for _ in range(150):
        kedi.adim(1 / 30, imlec)
    assert kedi.platform is not None and kedi.platform.zemin


def test_bas_donmesi():
    d = dunya_kur([])
    kedi = Kedi(META, d, rng=random.Random(7))
    _yere_kondur(kedi)
    t, gorulen = 0., set()
    kareler, onceki = set(), None
    while "d_sersem" not in kedi.gecmis and t < 40:      # imleç kedinin çevresinde halkalar çiziyor
        t += 1 / 30
        kedi.adim(1 / 30, (kedi.x + 60 * math.cos(t * 6), kedi.y - 22 + 45 * math.sin(t * 6)))
        gorulen.add(kedi.davranis)
        if kedi.davranis == "d_don" and kedi.anim == "don":
            k = (kedi.yon, kedi.kare()[1])
            if onceki is not None and k[0] == onceki[0]:
                assert abs(k[1] - onceki[1]) <= 1, (onceki, k)      # akıcı: kare kare, atlamadan döner
            kareler.add(k)
            onceki = k
    assert "d_don" in gorulen and kedi.davranis == "d_sersem", kedi.gecmis
    assert len(kareler) >= 16, sorted(kareler)           # iki yönde de bütün ara kareleri kullandı
    assert t > 2.5, "en az birkaç tur dönmeli"
    kedi.adim(1 / 30, (kedi.x + 60, kedi.y - 22))
    assert kedi.anim == "sersem"
    for i in range(30 * 10):                             # başı dönükken fare gezse de kovalamaz
        kedi.adim(1 / 30, (300 + 250 * math.sin(i / 9), 400 + 60 * math.cos(i / 13)))
        assert kedi.davranis not in ("d_avla", "d_don"), (i, kedi.davranis)
    for i in range(30 * 12):                             # halka çizmeyi sürdürsek de peşinden dönmez
        t += 1 / 30
        kedi.adim(1 / 30, (kedi.x + 60 * math.cos(t * 6), kedi.y - 22 + 45 * math.sin(t * 6)))
        assert kedi.davranis not in ("d_avla", "d_don") and kedi.gecmis.count("d_sersem") == 1, (i, kedi.davranis)
    # birkaç turdan önce bırakılırsa başı dönmez
    kedi = Kedi(META, d, rng=random.Random(8))
    _yere_kondur(kedi)
    for i in range(45):
        t = i / 30
        kedi.adim(1 / 30, (kedi.x + 60 * math.cos(t * 6), kedi.y - 22 + 45 * math.sin(t * 6)))
    for i in range(30 * 6):
        kedi.adim(1 / 30, (950, 5))
    assert "d_sersem" not in kedi.gecmis


def test_mama():
    d = dunya_kur([])
    kedi = Kedi(META, d, rng=random.Random(3), ayar=dict(kovala=False))
    _yere_kondur(kedi)
    kap, yedi, durumlar = False, False, set()
    for i in range(30 * 900):                            # 15 dakika kimse ilgilenmiyor
        kedi.adim(1 / 30, (950, 5))
        if kedi.mama is not None:
            kap = True
            durumlar.add(kedi.mama[2])
            assert kedi.mama[0] in (d.sol + 30, d.sag - 30) and kedi.mama[1] == d.alt
            if kedi.anim == "ye":
                yedi = True
                assert abs(abs(kedi.x - kedi.mama[0]) - 28) < 1 and (kedi.mama[0] - kedi.x) * kedi.yon > 0
        if kap and yedi and kedi.mama is None:
            break
    assert kap and yedi and kedi.mama is None and durumlar == {0, 1, 2}
    assert i > 30 * 140, "mama hemen değil, uzun süre ilgilenilmeyince gelmeli"
    # kullanıcı ilgileniyorsa mama gelmez
    kedi = Kedi(META, d, rng=random.Random(3), ayar=dict(kovala=False))
    _yere_kondur(kedi)
    for i in range(30 * 600):
        if i % 600 == 0:
            kedi.durt()
        kedi.adim(1 / 30, (950, 5))
        assert kedi.mama is None


def test_sevilirken_karin_ve_kacma():
    d = dunya_kur([])
    karin = kacti = False
    for tohum in range(6):
        kedi = Kedi(META, d, rng=random.Random(tohum), ayar=dict(kovala=False))
        _yere_kondur(kedi)
        for i in range(30 * 120):                        # iki dakika boyunca okşa
            l, u, r, b = kedi.kutu()
            kedi.adim(1 / 30, ((l + r) / 2 + 4 * math.sin(i / 3), (u + b) / 2))
            if kedi.davranis == "d_sevil":
                karin |= kedi.anim == "yuvarlan"
                kacti |= kedi.anim == "kos"
            if kedi.anim == "kos" and kedi.davranis == "d_sevil":
                assert kedi.saat <= kedi.sevme_yasak
    assert karin and kacti


def test_sevme_xp():
    d = dunya_kur([])

    def sev(kedi, sure, oynat=True):
        """Kediyi 'sure' saniye sever. (sevilirken geçen süre, kazanılan XP, çıkan +xp yazısı sayısı)"""
        sevilen, xp, yazi, onceki = 0., 0, 0, False
        sabit = (kedi.x, kedi.y - 18)                    # oynat=False: imleç ekranda aynı noktada durur
        for i in range(int(30 * sure)):
            l, u, r, b = kedi.kutu()
            kedi.adim(1 / 30, ((l + r) / 2 + 4 * math.sin(i / 3), (u + b) / 2) if oynat else sabit)
            if (kedi.davranis == "d_sevil" and kedi._sevme_alaninda()
                    and kedi.anim in ("yan_yat", "sevil", "yuvarlan")):        # (kalkıp kaçarken sayılmaz)
                sevilen += 1 / 30
            var = any(e[0] == f"xp{SEVME_XP}" for e in kedi.efektler)
            yazi += var and not onceki
            onceki = var
            for o in kedi.olaylar:
                assert o == ("xp", SEVME_XP, "sevme")
                xp += o[1]
            kedi.olaylar.clear()
        return sevilen, xp, yazi

    kedi = Kedi(META, d, rng=random.Random(4), ayar=dict(kovala=False))
    _yere_kondur(kedi)
    kedi.son_yemek = kedi.son_mama = kedi.kum_zamani = 9e9
    sevilen, xp, yazi = sev(kedi, 150)
    assert sevilen > 60, sevilen                         # (arada kalkıp kaçtığı süreler sayılmaz)
    assert abs(xp / SEVME_XP * SEVME_XP_SURE + kedi.sevme_sn - sevilen) < 2, (xp, kedi.sevme_sn, sevilen)
    assert xp >= 3 * SEVME_XP and yazi == xp // SEVME_XP
    # süre birikir: kısa kısa sevmeler toplanır
    kedi = Kedi(META, d, rng=random.Random(9), ayar=dict(kovala=False))
    _yere_kondur(kedi)
    kedi.son_yemek = kedi.son_mama = kedi.kum_zamani = 9e9
    toplam = xp = 0
    for _ in range(12):
        s_, x_, _ = sev(kedi, 6)
        toplam, xp = toplam + s_, xp + x_
        for i in range(30 * 8):                          # arada imleç uzaklaşır
            kedi.adim(1 / 30, (950, 5))
        assert not kedi.olaylar
    assert toplam > 30 and xp > 0, (toplam, xp)
    assert abs(xp / SEVME_XP * SEVME_XP_SURE + kedi.sevme_sn - toplam) < 2, (xp, kedi.sevme_sn, toplam)
    # imleç kedinin üstünde kıpırdamadan durursa süre işlemez (başında beklemeden XP toplanmasın)
    kedi = Kedi(META, d, rng=random.Random(4), ayar=dict(kovala=False))
    _yere_kondur(kedi)
    kedi.son_yemek = kedi.son_mama = kedi.kum_zamani = 9e9
    sevilen, xp, _ = sev(kedi, 120, oynat=False)
    assert sevilen > 3 and xp == 0 and kedi.sevme_sn < 3, (sevilen, xp, kedi.sevme_sn)
    # artan süre saklanıp açılışta geri verilir
    k = Kedi(META, d, sevme_sn=17.5)
    assert k.sevme_sn == 17.5 and Kedi(META, d, sevme_sn=999).sevme_sn <= SEVME_XP_SURE


def test_yalniz_yakindaki_imleci_kovalar():
    d = dunya_kur([])
    # imleç deli gibi geziyor ama hep yukarıda / uzakta: hiç kovalamaz
    for tohum in range(4):
        kedi = Kedi(META, d, rng=random.Random(tohum))
        _yere_kondur(kedi)
        for i in range(30 * 120):
            yukari = i % 600 < 300
            mx = kedi.x + 200 * math.sin(i / 7) if yukari else kedi.x + (AV_YATAY + 60 + 100 * abs(math.sin(i / 9)))
            my = kedi.y - (AV_YUKARI + 60 + 80 * abs(math.cos(i / 11))) if yukari else kedi.y - 20
            kedi.adim(1 / 30, (_s(mx, SOL, SAG) if yukari else mx, my))
            assert kedi.davranis not in ("d_avla", "d_don"), (tohum, i, kedi.davranis)
    # yakında ve kendi hizasında gezinirse kovalar; imleç yukarı kaçınca birkaç saniyede bırakır
    kedi = Kedi(META, d, rng=random.Random(1))
    _yere_kondur(kedi)
    kedi.av_bekleme = 0.
    i = 0
    while kedi.davranis != "d_avla" and i < 30 * 60:
        i += 1
        kedi.adim(1 / 30, (kedi.x + 120 * math.sin(i / 8), kedi.y - 15 + 10 * math.cos(i / 5)))
    assert kedi.davranis == "d_avla"
    for j in range(30 * 4):
        kedi.adim(1 / 30, (kedi.x + 150 * math.sin(j / 8), kedi.y - 300 + 20 * math.cos(j / 5)))
    assert kedi.davranis != "d_avla" and kedi.durum == "yer", kedi.davranis


def test_tirnak_torpuleme():
    d = dunya_kur([(1, 300, 200, 700, 400)])
    # zeminde: yeri kazır, kırıntılar çıkar ve hepsi kaybolur
    kedi = Kedi(META, d, rng=random.Random(2), ayar=dict(kovala=False))
    _yere_kondur(kedi)
    kedi.x = 480.
    kedi.basla(kedi.d_tirmala)
    en_cok, animler = 0, set()
    for i in range(30 * 12):
        kedi.adim(1 / 30, (950, 5))
        if kedi.davranis == "d_tirmala":
            animler.add(kedi.anim)
            en_cok = max(en_cok, len(kedi.kirinti))
            for k in kedi.kirinti:
                assert k[1] < 2 and (k[0] > 0) == (kedi.yon > 0)        # patilerin önünde, yerin üstünde
    assert "kazi" in animler and en_cok >= 3
    kedi.basla(kedi.d_otur)                              # törpülemeyi bırakınca kırıntılar bir saniyede kaybolur
    for _ in range(30):
        kedi.adim(1 / 30, (950, 5))
    assert not kedi.kirinti
    # ekran kenarına yakınken duvarı tırmalar: kırıntılar duvardan dökülür
    duvar = False
    for tohum in range(8):
        kedi = Kedi(META, d, rng=random.Random(tohum), ayar=dict(kovala=False))
        _yere_kondur(kedi)
        kedi.x = d.sag - 80.
        kedi.basla(kedi.d_tirmala)
        for i in range(30 * 10):
            kedi.adim(1 / 30, (5, 5))
            if kedi.davranis == "d_tirmala" and kedi.anim == "tirmala":
                duvar = True
                assert abs(d.sag - kedi.x - 20) < .01 and kedi.yon == 1
                assert all(-60 < k[1] < 2 for k in kedi.kirinti)
    assert duvar
    # pencerenin üstünde de törpüler
    kedi = Kedi(META, d, rng=random.Random(3), ayar=dict(kovala=False))
    _birak(kedi, 500, 190)
    for _ in range(60):
        kedi.adim(1 / 30, (5, 5))
    assert kedi.platform.kimlik == 1
    kedi.basla(kedi.d_tirmala)
    gordu = False
    for i in range(30 * 12):
        kedi.adim(1 / 30, (5, 5))
        gordu |= kedi.anim == "kazi" and bool(kedi.kirinti)
        if kedi.davranis == "d_tirmala":
            assert kedi.platform.kimlik == 1
    assert gordu


def test_puf_ile_gelir_gider():
    d = dunya_kur([])
    kedi = Kedi(META, d, rng=random.Random(1))
    assert kedi.anim == "top_don" and kedi.y == d.alt             # gökten düşmez, yerinde belirir
    kedi.adim(1 / 30, (5, 5))
    assert [e[0] for e in kedi.efektler] == ["bpuf"] and not kedi.gorunmez
    en_yuksek = 0
    for _ in range(30 * 3):
        kedi.adim(1 / 30, (5, 5))
        en_yuksek = max(en_yuksek, d.alt - kedi.y)
    assert 3 < en_yuksek < 12 and kedi.durum == "yer" and kedi.platform.zemin and kedi.anim != "top_don"
    # kapanış: top olur, puf çıkar, görünmez olur, bitti işaretlenir; araya başka davranış giremez
    kedi.kapan()
    gordu = set()
    for i in range(30 * 3):
        l, u, r, b = kedi.kutu()
        kedi.adim(1 / 30, ((l + r) / 2, (u + b) / 2))             # üstüne gelmek artık sevdirmez
        gordu.add((kedi.anim, kedi.gorunmez, bool(kedi.efektler)))
        assert kedi.davranis == "d_kaybol"
        if kedi.bitti:
            break
    assert kedi.bitti and kedi.gorunmez and i < 30 * 2
    assert ("top_don", False, False) in gordu and ("top_don", True, True) in gordu
    kedi.tut()
    assert not kedi.tutuluyor


def test_miyv_sesi_seyrek():
    d = dunya_kur([])
    kedi = Kedi(META, d, rng=random.Random(1), ayar=dict(kovala=False))
    _yere_kondur(kedi)
    sesler = []
    for i in range(30 * 400):
        if i % 150 == 0:                                  # kullanıcı 5 saniyede bir tıklıyor
            kedi.durt()
        kedi.adim(1 / 30, (950, 5))
        if kedi.sesler:
            sesler.append(kedi.saat)
            kedi.sesler.clear()
    assert len(sesler) >= 3 and all(b - a >= SES_ARASI - .01 for a, b in zip(sesler, sesler[1:])), sesler


def test_tam_ekran():
    E = (0, 0, 1920, 1080)
    assert not tam_ekran_mi([], *E)
    assert not tam_ekran_mi([(1, 100, 100, 900, 700)], *E)                       # sıradan pencere
    assert not tam_ekran_mi([(1, 0, 0, 1920, 1040)], *E)                         # ekranı kaplamış: görev çubuğu açıkta
    assert tam_ekran_mi([(1, 0, 0, 1920, 1080)], *E)                             # oyun / tam ekran video
    assert tam_ekran_mi([(9, 1500, 20, 1900, 120), (1, 0, 0, 1920, 1080)], *E)   # üstte küçük bir pencere olsa da
    assert not tam_ekran_mi([(2, 200, 100, 1700, 1000), (1, 0, 0, 1920, 1080)], *E)   # önünde başka uygulama var
    assert not tam_ekran_mi([(1, 1920, 0, 3840, 1080)], *E)                      # tam ekran, ama öbür monitörde
    assert tam_ekran_mi([(1, -8, -8, 1928, 1088)], *E)


def test_olta_fizigi():
    d = dunya_kur([])
    ol = Olta(400, 200)
    boy = (ol.N - 1) * ol.L
    for i in range(30 * 20):                              # imleç sağa sola, yukarı aşağı savruluyor
        uc = (400 + 250 * math.sin(i / 11), 250 + 180 * math.sin(i / 17))
        ol.adim(1 / 30, uc, d)
        assert ol.p[0] == list(uc)                        # ip imlece bağlı
        assert math.hypot(ol.x - uc[0], ol.y - uc[1]) <= boy * 1.25, i      # ip (hemen hemen) uzamaz
        assert ol.y <= d.alt and 0 <= ol.kare() < 8
    for _ in range(30 * 6):                               # imleç durunca tüy aşağı sarkıp durulur
        ol.adim(1 / 30, (400, 200), d)
    assert abs(ol.x - 400) < 3 and abs(ol.y - 200 - boy) < 3 and ol.kare() == 0 and ol.hiz() < 8
    ol.vur(200, -250)                                     # pati darbesi tüyü savurur
    ol.adim(1 / 30, (400, 200), d)
    assert ol.hiz() > 40
    kisa = Olta(100, 100, omur=1.)
    for _ in range(40):
        kisa.adim(1 / 30, (100, 100), d)
    assert not kisa.canli


def test_olta_ile_delilik():
    d = dunya_kur([])
    kedi = Kedi(META, d, rng=random.Random(4))
    _yere_kondur(kedi)
    ol = Olta(kedi.x + 100, ALT - 60)
    animler, vurus = set(), 0
    for i in range(30 * 25):
        uc = (480 + 300 * math.sin(i / 40), ALT - 55 + 25 * math.sin(i / 13))
        onceki = ol._v
        ol.adim(1 / 30, uc, d)
        kedi.adim(1 / 30, uc, None, ol)
        if i > 20:
            assert kedi.davranis == "d_olta", (i, kedi.davranis)       # olta varken hep onunla oynar
            animler.add(kedi.anim)
        vurus += abs(ol._v[1] - onceki[1]) > 150
        assert SOL + KEN - 1 <= kedi.x <= SAG - KEN + 1
    assert {"deli_kos", "deli_sin", "deli_atla"} <= animler, animler   # delilik: göz bebekleri gözü kaplar
    assert not animler & {"av_kos", "av_sin", "av_atla", "otur", "yuru"}, animler
    ol.canli = False                                      # olta bırakıldı: yorgunluktan yere serilir
    for _ in range(60):
        kedi.adim(1 / 30, (480, 100), None, None)
        if kedi.durum == "yer" and kedi.anim == "yan_yat":
            break
    assert kedi.anim == "yan_yat" and kedi.davranis == "d_olta"
    for _ in range(30 * 8):
        kedi.adim(1 / 30, (950, 5))
    assert kedi.davranis != "d_olta"


def _tuyu_yakalat(tohum):
    """Kediyle oltayı kurar ve kedi tüyü yakalayana kadar bekler."""
    d = dunya_kur([])
    kedi = Kedi(META, d, rng=random.Random(tohum))
    _yere_kondur(kedi)
    ol = Olta(kedi.x + 20, ALT - 60)

    def adim(uc):
        ol.adim(1 / 30, uc, d)
        kedi.adim(1 / 30, uc, None, ol)

    t = 0
    while ol.pin is None and t < 30 * 60:
        t += 1
        adim((kedi.x + 12 * math.sin(t / 9), ALT - 80))          # tüy kedinin başının hemen üstünde sallanıyor
    assert ol.pin is not None and kedi._oltada is ol, "kedi tüyü yakalayamadı"
    return d, kedi, ol, adim


def test_olta_yakalama_sunme_birakma():
    d, kedi, ol, adim = _tuyu_yakalat(2)
    adim((kedi.x, ALT - 80))
    assert abs(ol.x - kedi.x) < 6 and kedi.anim in ("sarki", "tekmele")     # tüy patilerinde
    assert kedi.davranis == "d_olta" and kedi.durum == "yer"
    # sertçe çekilince ip süner, sonra kedi bırakır ve tüy geri yaylanır
    ux, uy, en_gergin = kedi.x, ALT - 80, 0.
    for i in range(40):
        ux, uy = ux + 12, uy - 5                          # saniyede ~390 piksel
        adim((ux, uy))
        if ol.pin is None:
            break
        en_gergin = max(en_gergin, ol.gerilme)
    assert ol.pin is None and kedi._oltada is None
    assert 1.05 < en_gergin < 1.7, en_gergin              # belirgin biçimde sündü ama kopmadı
    assert kedi.durum == "yer" and kedi.platform.zemin    # kedi yerinde kaldı
    hizlar = []
    for i in range(20):
        adim((ux, uy))
        hizlar.append(ol.hiz())
        assert math.hypot(ol.x - ux, ol.y - uy) < ol.boy * 1.6
    assert max(hizlar) > 150                              # geri yaylandı
    for i in range(30 * 5):
        adim((ux, uy))
    # (kedi bu arada yeniden atlayıp yakalamış olabilir; tutmuyorsa ip normal boyundadır)
    assert ol.pin is not None or ol.gerilme < 1.1


def test_olta_ile_kedi_tasima():
    tasindi = False
    for tohum in range(8):
        d, kedi, ol, adim = _tuyu_yakalat(tohum)
        ux, uy = kedi.x, ALT - 80
        for i in range(30 * 6):                           # yumuşakça yukarı kaldır (saniyede 30 piksel)
            uy -= 1
            adim((ux, uy))
            if kedi.durum == "hava" and kedi.anim == "sarki":
                break
        if not (kedi.durum == "hava" and kedi.anim == "sarki"):
            continue                                      # bu denemede kedi tüyü erken bıraktı
        tasindi = True
        assert ol.yuk and ol.pin is None
        y0 = kedi.y
        for i in range(60):                               # kaldırmayı sürdür: kedi de yükselir
            uy -= 1
            adim((ux, uy))
        assert kedi.durum == "hava" and kedi.y < y0 - 30, (kedi.y, y0)
        assert abs(kedi.y - (ol.y + 62)) < .01 and abs(kedi.x - (ol.x - kedi.yon * 3.5)) < .01   # tüye asılı
        x0 = kedi.x
        for i in range(45):                               # yana götür: zincirleme gelir
            ux += 2
            adim((ux, uy))
        assert kedi.durum == "hava" and kedi.x > x0 + 50
        for i in range(30 * 8):                           # yavaşça indir: yere basar
            uy += 1.5
            adim((ux, min(uy, ALT - 20)))
            if kedi.durum == "yer":
                break
        assert kedi.durum == "yer" and kedi.platform.zemin and not ol.yuk and kedi._oltada is None
        break
    assert tasindi
    # savrulursa tutunamaz ve düşer
    for tohum in range(8):
        d, kedi, ol, adim = _tuyu_yakalat(tohum)
        ux, uy = kedi.x, ALT - 80
        for i in range(30 * 8):
            uy = max(uy - 1, ALT - 260)
            adim((ux, uy))
            if kedi.durum == "hava" and kedi.anim == "sarki" and kedi.y < ALT - 60:
                break
        if kedi.durum != "hava":
            continue
        for i in range(30):
            ux += 30 * (1 if i % 8 < 4 else -1)           # sağa sola sertçe salla
            adim((ux, uy))
        for i in range(30 * 3):
            adim((ux, uy))
        assert kedi._oltada is None and not ol.yuk and kedi.durum == "yer"
        break


def test_karton_kutu():
    d = dunya_kur([])
    kedi = Kedi(META, d, rng=random.Random(6), ayar=dict(kovala=False))
    _yere_kondur(kedi)
    kedi.x = 300.
    kedi.kutu_x = 520.
    animler, icerde = set(), 0
    for i in range(30 * 45):
        kedi.adim(1 / 30, (950, 5))
        if kedi.kutuda:
            icerde += 1
            animler.add(kedi.anim)
            assert abs(kedi.x - 520) < 1 and kedi.durum == "yer"
        if icerde and not kedi.kutuda and kedi.durum == "yer" and kedi.davranis != "d_kutu":
            break
    assert icerde > 30 * 8 and "somun" in animler, animler            # girdi, saklandı...
    assert abs(kedi.x - 520) > 20                                     # ...ve sonunda dışarı atladı
    # kutu kaybolursa içinden çıkmış sayılır
    kedi.basla(kedi.d_kutu)
    for i in range(30 * 6):
        kedi.adim(1 / 30, (950, 5))
    assert kedi.kutuda
    kedi.kutu_x = None
    for i in range(5):
        kedi.adim(1 / 30, (950, 5))
    assert not kedi.kutuda and not kedi.kutu_goruldu
    # pusu: saklanırken imleç yakınından geçerse üstüne fırlar
    firladi = False
    for tohum in range(6):
        kedi = Kedi(META, d, rng=random.Random(tohum))
        _yere_kondur(kedi)
        kedi.x, kedi.kutu_x, kedi.av_bekleme = 400., 400., 9e9
        kedi.basla(kedi.d_kutu)
        for i in range(30 * 25):
            sakli = kedi.kutuda and kedi.anim == "somun"
            kedi.adim(1 / 30, (400 + 45 + 20 * math.sin(i / 2), ALT - 20) if sakli else (950, 5))
            if kedi.davranis == "d_kutu" and kedi.anim == "av_atla":
                firladi = True
                assert not kedi.kutuda
    assert firladi


def test_kedi_agaci():
    d = dunya_kur([], agac=True)
    raflar = [p for p in d.platformlar if not p.zemin]
    assert [(p.kimlik, p.y) for p in raflar] == [(("agac", 0), ALT - 47), (("agac", 1), ALT - 91)]
    # raflara çıkar: zemin -> orta raf -> tepe
    cikti = set()
    for tohum in range(10):
        kedi = Kedi(META, d, rng=random.Random(tohum), ayar=dict(kovala=False))
        kedi.agac_x = AGAC_X
        _yere_kondur(kedi)
        kedi.x = AGAC_X - 120
        for i in range(30 * 240):
            kedi.adim(1 / 30, (5, 5))
            if kedi.durum == "yer" and not kedi.platform.zemin:
                cikti.add(kedi.platform.kimlik)
                assert kedi.platform.x0 - 1 <= kedi.x <= kedi.platform.x1 + 1
    assert cikti == {("agac", 0), ("agac", 1)}, cikti
    # direği tırmalar
    tirmaladi = False
    for tohum in range(6):
        kedi = Kedi(META, d, rng=random.Random(tohum), ayar=dict(kovala=False))
        kedi.agac_x = AGAC_X
        _yere_kondur(kedi)
        kedi.x = AGAC_X - 100
        kedi.basla(kedi.d_tirmala)
        for i in range(30 * 10):
            kedi.adim(1 / 30, (5, 5))
            if kedi.davranis == "d_tirmala" and kedi.anim == "tirmala" and abs(kedi.x - (AGAC_X - 17)) < 1:
                tirmaladi = True
                assert kedi.yon == 1 and kedi.platform.zemin
    assert tirmaladi
    # ağaç kaldırılınca üstündeki kedi yere düşer
    kedi = Kedi(META, d, rng=random.Random(1), ayar=dict(kovala=False))
    _birak(kedi, AGAC_X + 10, ALT - 100)
    for _ in range(40):
        kedi.adim(1 / 30, (5, 5))
    assert kedi.platform.kimlik == ("agac", 1)
    kedi.dunya_guncelle(dunya_kur([]))
    for _ in range(60):
        kedi.adim(1 / 30, (5, 5))
    assert kedi.platform.zemin


def _xp(kedi):
    n = sum(o[1] for o in kedi.olaylar if o[0] == "xp")
    kedi.olaylar.clear()
    return n


def test_elle_besleme_xp():
    d = dunya_kur([])
    kedi = Kedi(META, d, rng=random.Random(2), ayar=dict(kovala=False))
    _yere_kondur(kedi)
    assert kedi.ac_mi() and kedi.besle()                 # açılışta karnı aç: kap yanına konur
    assert kedi.mama is not None and abs(kedi.mama[0] - kedi.x) < 80 and kedi.mama[4]
    assert not kedi.besle()                              # kap dururken ikincisi konmaz
    xp, yedi = 0, False
    for i in range(30 * 40):
        kedi.adim(1 / 30, (950, 5))
        yedi |= kedi.anim == "ye"
        xp += _xp(kedi)
        if yedi and kedi.mama is None:
            break
    assert yedi and xp == MAMA_XP and not kedi.ac_mi() and kedi.kilo == 0
    kedi.son_yemek = -9e9                                # (buradan sonrası aç kedi içindir; tok beslemeyi test_kilo dener)
    kedi.adim(1 / 30, (950, 5))
    kedi.son_yemek = kedi.saat
    for i in range(int(30 * (TOK_SURE + 5))):
        kedi.adim(1 / 30, (950, 5))
        if kedi.mama is not None:                        # (bu arada kendiliğinden çıkan kap XP vermez)
            assert not kedi.mama[4]
    assert _xp(kedi) == 0
    while not kedi.ac_mi() or kedi.mama is not None or kedi.durum != "yer":
        kedi.adim(1 / 30, (950, 5))
    assert kedi.besle()                                  # acıkınca yine beslenebilir
    for i in range(30 * 90):
        kedi.adim(1 / 30, (950, 5))
    assert _xp(kedi) == MAMA_XP
    # uyuyan kedi mama konunca uyanıp yer
    kedi = Kedi(META, d, rng=random.Random(3), ayar=dict(kovala=False))
    _yere_kondur(kedi)
    kedi.uyut()
    while not kedi.uyuyor:
        kedi.adim(1 / 30, (950, 5))
    assert kedi.besle() and kedi.davranis == "d_uyan"
    xp = 0
    for i in range(30 * 90):
        kedi.adim(1 / 30, (950, 5))
        xp += _xp(kedi)
    assert xp == MAMA_XP


def test_kedi_kumu_ve_kaka():
    d = dunya_kur([])
    kedi = Kedi(META, d, rng=random.Random(5), ayar=dict(kovala=False))
    _yere_kondur(kedi)
    kedi.son_yemek = 9e9                                 # mama araya girmesin
    kedi.son_mama = 9e9
    t, durumlar, animler = 0., [], set()
    while t < KUM_ARASI + 240 and not (kedi.kum and kedi.kum["durum"] == "kaka" and not kedi.kumda):
        t += 1 / 30
        kedi.adim(1 / 30, (950, 5))
        if kedi.kum is not None:
            assert kedi.saat >= KUM_ARASI - .1, "kum beş dakikadan önce çıkmamalı"
            assert kedi.kum["x"] in (d.sol + 42, d.sag - 42) and kedi.kum["y"] == d.alt
            if not durumlar or durumlar[-1] != kedi.kum["durum"]:
                durumlar.append(kedi.kum["durum"])
        if kedi.kumda:
            animler.add(kedi.anim)
            assert abs(kedi.x - kedi.kum["x"]) < 1
    assert durumlar == ["bos", "kaka"] and animler == {"kaka", "kazi"}, (durumlar, animler)
    # kaka çöpe atılırsa XP; kum biraz sonra kaybolur
    assert kedi.kaka_temizle() and _xp(kedi) == KAKA_XP
    assert not kedi.kaka_temizle()                       # aynı kaka iki kez sayılmaz
    for _ in range(30 * 3):
        kedi.adim(1 / 30, (950, 5))
    assert kedi.kum is None and _xp(kedi) == 0
    # bir sonraki kum yine beş dakika sonra; bu kez temizlenmezse bir dakikada kendiliğinden gider, XP yok
    t0 = kedi.saat
    while kedi.kum is None:
        kedi.adim(1 / 30, (950, 5))
        assert kedi.saat - t0 < KUM_ARASI + 90
    while kedi.kum is not None and kedi.kum["durum"] != "kaka":
        kedi.adim(1 / 30, (950, 5))
    t1 = kedi.saat
    while kedi.kum is not None:
        kedi.adim(1 / 30, (950, 5))
        assert kedi.saat - t1 < KAKA_OMRU + 12
    assert KAKA_OMRU - 1 < kedi.saat - t1 and _xp(kedi) == 0 and not kedi.kaka_temizle()


def test_mama_otomati():
    d = dunya_kur([])
    kedi = Kedi(META, d, rng=random.Random(4), ayar=dict(kovala=False))
    _yere_kondur(kedi)
    kedi.otomat_x = 300.
    kedi.kum_zamani = 9e9                                # tuvalet araya girmesin
    ogunler, yerken = [], False
    for i in range(int(30 * (TOK_SURE * 3 + 120))):
        kedi.adim(1 / 30, (950, 5))
        if kedi.davranis == "d_otomat" and kedi.anim == "ye":
            yerken = True
            assert abs(abs(kedi.x - 300) - 30) < 1 and (300 - kedi.x) * kedi.yon > 0      # yemliğin başında
        assert kedi.mama is None                         # otomat varken kendiliğinden kap çıkmaz
        for o in kedi.olaylar:
            assert o == ("xp", OTOMAT_XP, "otomat")
            ogunler.append(kedi.saat)
        kedi.olaylar.clear()
    assert yerken and len(ogunler) >= 3, ogunler         # acıktıkça kendi gidip yer
    assert all(b - a >= TOK_SURE - 1 for a, b in zip(ogunler, ogunler[1:]))
    # otomat kaldırılınca elle besleme yine işe yarar
    kedi.otomat_x = None
    kedi.son_mama = 9e9                                  # (beklerken kendiliğinden kap çıkmasın)
    while not kedi.ac_mi() or kedi.durum != "yer":
        kedi.adim(1 / 30, (950, 5))
    assert kedi.besle()


def test_otomatik_tuvalet():
    d = dunya_kur([])
    kedi = Kedi(META, d, rng=random.Random(6), ayar=dict(kovala=False))
    _yere_kondur(kedi)
    kedi.son_yemek = kedi.son_mama = 9e9                 # mama araya girmesin
    kedi.otokum_x = 200.
    kazanc, icinde = [], False
    for i in range(int(30 * (KUM_ARASI * 3 + 100))):
        kedi.adim(1 / 30, (950, 5))
        assert kedi.kum is None                          # otomatik tuvalet varken eski kum çıkmaz
        if kedi.kumda:
            icinde = True
            assert kedi.davranis == "d_otokum" and abs(kedi.x - 200) < 1
        for o in kedi.olaylar:
            assert o == ("xp", OTOKUM_XP, "oto_kum")     # kendisi yapar, tuvalet kendini temizler
            kazanc.append(kedi.saat)
        kedi.olaylar.clear()
    assert icinde and len(kazanc) == 3, kazanc           # beş dakikada bir
    assert all(KUM_ARASI - 60 < b - a < KUM_ARASI + 150 for a, b in zip(kazanc, kazanc[1:])), kazanc
    # kaldırılınca eski kum beş dakikada bir gelmeye devam eder (temizleyene 15 XP)
    kedi.otokum_x = None
    t0 = kedi.saat
    while kedi.kum is None and kedi.saat - t0 < KUM_ARASI + 200:
        kedi.adim(1 / 30, (950, 5))
    assert kedi.kum is not None
    while kedi.kum["durum"] != "kaka":
        kedi.adim(1 / 30, (950, 5))
    assert kedi.kaka_temizle() and _xp(kedi) == KAKA_XP


def _iki_kedi(tohum, **ayar):
    d = dunya_kur([])
    a = Kedi(META, d, rng=random.Random(tohum), ayar=ayar)
    b = Kedi(META, d, rng=random.Random(tohum + 50), ayar=ayar, yardimci=True)
    tanistir([a, b])
    return d, a, b


def test_iki_kedi():
    d, a, b = _iki_kedi(1)
    r = random.Random(5)
    gorulen = {id(a): set(), id(b): set()}
    yakalama = birlikte = 0
    mx, my = 500., 300.
    for i in range(30 * 3600):                           # bir saat birlikte yaşasınlar
        if i % 150 == 0:
            mx, my = r.uniform(0, 960), r.uniform(150, 520)
        if i % 9000 == 4000:
            a.kutu_x = b.kutu_x = r.uniform(100, 860)    # arada bir kutu
        if i % 9000 == 8000:
            a.kutu_x = b.kutu_x = None
        for k in (a, b):
            k.adim(1 / 30, (mx + 15 * math.sin(i / 4), my))
            gorulen[id(k)].add(k.davranis)
            assert SOL + KEN - 1 <= k.x <= SAG - KEN + 1 and UST + 30 <= k.y <= ALT + .01, (k.davranis, k.x, k.y)
            if k.durum == "yer":
                assert k.platform is not None and abs(k.y - k.platform.y) < .01
        assert b.mama is None and b.kum is None          # ikinci kedinin mama / tuvalet işi yok
        assert all(o[0] == "kilo" or o[2] in ("dusme", "sevme") for o in b.olaylar)    # (mama / tuvalet XP'si yok)
        assert not (a.kutuda and b.kutuda)               # kutuya aynı anda yalnızca biri girer
        a.olaylar.clear()
        b.olaylar.clear()
        for k, o in ((a, b), (b, a)):
            if k.davranis == "d_kovalamaca" and o.davranis == "d_kacis" and o.yakalandi:
                yakalama += 1
            if k.davranis == "d_selam_karsilik":
                assert abs(k.x - o.x) < 60
        birlikte += a.uyuyor and b.uyuyor
    for k in (a, b):                                     # ikisi de hem başlatır hem karşılık verir
        assert {"d_selam", "d_selam_karsilik", "d_kovalamaca", "d_kacis"} <= gorulen[id(k)], gorulen[id(k)]
    assert yakalama > 0, "kovalamaca hiç yakalamayla bitmedi"
    assert gorulen[id(a)] & {"d_mama", "d_kum"} and not gorulen[id(b)] & {"d_mama", "d_kum", "d_otomat", "d_otokum"}


def test_cok_kedi():
    """Dört kedi (biri ev sahibi, üçü yardımcı / konuk) bir saat birlikte: herkes herkesle oynar."""
    d = dunya_kur([])
    kediler = [Kedi(META, d, rng=random.Random(20 + i), yardimci=i > 0) for i in range(4)]
    tanistir(kediler)
    assert all(len(k.digerleri) == 3 and k not in k.digerleri for k in kediler)
    assert kediler[0].diger is kediler[1]
    r = random.Random(8)
    oynadi = {id(k): set() for k in kediler}             # her kedi kimlerle selamlaştı / kovalamaca oynadı
    gorulen = {id(k): set() for k in kediler}
    mx, my = 500., 300.
    for i in range(30 * 3600):
        if i % 150 == 0:
            mx, my = r.uniform(0, 960), r.uniform(150, 520)
        if i % 9000 == 3000:
            for k in kediler:
                k.kutu_x = k.yastik_x = None
                k.kutu_x, k.yastik_x = 300., 700.
        if i % 9000 == 0:
            for k in kediler:
                k.kutu_x = k.yastik_x = None
        for k in kediler:
            k.adim(1 / 30, (mx + 15 * math.sin(i / 4), my))
            gorulen[id(k)].add(k.davranis)
            assert SOL + KEN - 1 <= k.x <= SAG - KEN + 1 and UST + 30 <= k.y <= ALT + .01, (k.davranis, k.x, k.y)
            if k.davranis in ("d_selam", "d_kovalamaca"):
                es = [o for o in k.digerleri if o.davranis in ("d_selam_karsilik", "d_kacis")]
                oynadi[id(k)].update(id(o) for o in es if abs(o.x - k.x) < 400)
            k.olaylar.clear()
        assert sum(k.kutuda for k in kediler) <= 1       # tek kedilik yerler: kutu ve yastık
        assert sum(k.yastikta for k in kediler) <= 1
        assert sum(k.davranis == "d_mama_ortak" for k in kediler) <= 1       # kaba en çok bir ortak
        if i % 4000 == 2000 and kediler[0].mama is None:
            kediler[0].besle()
    for k in kediler:
        assert {"d_selam", "d_kovalamaca"} <= gorulen[id(k)], gorulen[id(k)]
        assert len(oynadi[id(k)]) >= 2, "her kedi en az iki ayrı kediyle oynamalı"
    assert any("d_mama_ortak" in gorulen[id(k)] for k in kediler[1:])
    # biri giderse öbürleri onu unutur
    tanistir(kediler[:3])
    assert all(kediler[3] not in k.digerleri for k in kediler[:3]) and len(kediler[0].digerleri) == 2
    tanistir(kediler[:1])
    assert kediler[0].digerleri == [] and kediler[0].diger is None
    for i in range(30 * 120):                            # tek kalınca eski davranışlarına döner
        kediler[0].adim(1 / 30, (950, 5))
        assert kediler[0].davranis not in ("d_selam", "d_kovalamaca", "d_kacis")


def test_iki_kedi_yan_yana_uyur():
    yan_yana = 0
    for tohum in range(6):
        d, a, b = _iki_kedi(tohum, kovala=False)
        for _ in range(150):
            a.adim(1 / 30, (950, 5))
            b.adim(1 / 30, (950, 5))
        a.uyut()
        for _ in range(30 * 40):
            a.adim(1 / 30, (950, 5))
            b.adim(1 / 30, (950, 5))
            if a.uyuyor:
                break
        assert a.uyuyor
        b.davranis == "d_uyu" or b.uyut()
        for _ in range(30 * 60):
            a.adim(1 / 30, (950, 5))
            b.adim(1 / 30, (950, 5))
            if a.uyuyor and b.uyuyor:
                break
        if a.uyuyor and b.uyuyor:
            assert abs(a.x - b.x) < 45, (a.x, b.x)       # yanına kıvrılmış
            yan_yana += 1
    assert yan_yana >= 3
    # meşgul kedi daveti geri çevirir
    d, a, b = _iki_kedi(3, kovala=False)
    for _ in range(150):
        a.adim(1 / 30, (950, 5))
        b.adim(1 / 30, (950, 5))
    b.tut()
    assert not b.davet("kac", a) and not b.davet("selam", a)


def _besle_ve_bekle(kedi, sure=40):
    """Mama verir, kap bitene kadar bekler. (xp, kilo olayları) döndürür."""
    assert kedi.besle()
    xp, kilo = 0, []
    _besle_ve_bekle.efektler = set()
    for _ in range(30 * sure):
        kedi.adim(1 / 30, (950, 5))
        kilo += [o[1:] for o in kedi.olaylar if o[0] == "kilo"]
        _besle_ve_bekle.efektler |= {e[0] for e in kedi.efektler}
        xp += _xp(kedi)
        if kedi.mama is None and kedi.davranis != "d_mama":
            break
    return xp, kilo


def test_kilo():
    d = dunya_kur([])
    kedi = Kedi(META, d, rng=random.Random(2), ayar=dict(kovala=False))
    _yere_kondur(kedi)
    kedi.kum_zamani = 9e9
    assert _besle_ve_bekle(kedi) == (MAMA_XP, []) and kedi.kilo == 0       # açken yemek kilo aldırmaz
    for asama in range(1, KILO_MAX + 1):                 # tokken her besleme bir aşama şişmanlatır, XP vermez
        kedi.kum_zamani = 9e9
        xp, kilo = _besle_ve_bekle(kedi)
        assert xp == 0 and kilo == [(asama, 1)] and kedi.kilo == asama, (asama, xp, kilo)
        assert kedi.kum_zamani <= kedi.saat + 51         # çok yiyen çabuk tuvalete gider
        assert "kilo+" in _besle_ve_bekle.efektler
    kedi.kum_zamani = 9e9
    xp, kilo = _besle_ve_bekle(kedi)
    assert kilo == [] and kedi.kilo == KILO_MAX and kedi.kilo_gecen < 10      # en çok dört aşama; süre yeniden başlar
    assert KILO_HIZ[KILO_MAX] < KILO_HIZ[2] < 1 == KILO_HIZ[0] and KILO_KUM[KILO_MAX] < 1
    # şişman kedi yavaş yürür
    def yol(k):
        k.yon = 1
        k.x, x0, g = 200., 200., k.git(700.)
        for _ in range(60):
            next(g)
        return k.x - x0
    zayif = Kedi(META, d, rng=random.Random(2), ayar=dict(kovala=False))
    _yere_kondur(zayif)
    zayif.dt = kedi.dt = 1 / 30
    assert abs(yol(zayif) - YURU * 2) < 1 and abs(yol(kedi) - YURU * 2 * KILO_HIZ[KILO_MAX]) < 1
    # daha sık tuvalete gider
    assert kedi._kum_arasi() == KUM_ARASI * KILO_KUM[KILO_MAX] < zayif._kum_arasi() == KUM_ARASI

    # Fazla beslenmezse her aşama sekiz dakikada geri gider (koşmadan, yemeden)
    def erit(k, kosu=0., ogun=0, cimen=0):
        """Bir aşamanın ne kadar sürdüğünü ölçer. kosu: sürenin koşarak geçen oranı."""
        k.kilo_gecen = k.kilo_kredi = 0.
        bas, t0 = k.kilo, k.saat
        k.basla(k.d_otur, bos=False)
        while k.kilo == bas:
            k.gen = iter(lambda: None, 1)                # davranışı dondur: yalnızca saat işlesin
            k.anim = "kos" if (k.saat - t0) % 10 < 10 * kosu else "otur"
            if ogun and k.saat - t0 > 100:
                ogun -= 1
                k._yedi()
            if cimen and k.saat - t0 > 50:
                cimen -= 1
                k.kilo_kredi = min(KILO_SURE - KILO_MIN_SURE, k.kilo_kredi + CIMEN_KREDI)
            k.adim(1 / 10, (950, 5))
            k.kum_zamani = k.son_mama = 9e9
            k.olaylar.clear()
        return k.saat - t0
    s = erit(kedi)
    assert abs(s - KILO_SURE) < 1 and kedi.kilo == KILO_MAX - 1, s
    s = erit(kedi, kosu=1.)                              # hep koşarsa dört dakikaya iner, daha aşağı inmez
    assert abs(s - KILO_MIN_SURE) < 1 and kedi.kilo == KILO_MAX - 2, s
    s = erit(kedi, kosu=.1)                              # biraz koşarsa arada bir yerde
    assert KILO_MIN_SURE + 60 < s < KILO_SURE - 60, s
    assert abs((KILO_SURE - s) - s * .1 * KOSU_KREDI) < 15
    kedi.kilo = 2
    s2 = erit(kedi, kosu=.1, ogun=1)                     # aynı koşu ama arada yemek yerse daha uzun sürer
    assert s < s2 <= s + YEMEK_CEZA + 1, (s, s2)
    kedi.kilo = 2
    s3 = erit(kedi, cimen=1)                             # kedi çimeni süreyi kısaltır
    assert abs(s3 - (KILO_SURE - CIMEN_KREDI)) < 1, s3
    # açılışta kilolu başlar, geri sayım sekiz dakikadan yeniden başlar
    k = Kedi(META, d, rng=random.Random(4), ayar=dict(kovala=False), kilo=3)
    assert k.kilo == 3 and k.kilo_gecen == 0 and k.hiz_kat == KILO_HIZ[3]
    assert Kedi(META, d, kilo=99).kilo == KILO_MAX and Kedi(META, d, kilo=-3).kilo == 0


def test_iki_kedi_birlikte_yer():
    d, a, b = _iki_kedi(4, kovala=False)
    for _ in range(150):
        a.adim(1 / 30, (950, 5))
        b.adim(1 / 30, (950, 5))
    for k in (a, b):
        k.durum, k.platform, k.y = "yer", d.zemin, d.alt
        k.kum_zamani = 9e9
    a.x, b.x = 300., 420.
    a.basla(a.d_otur, bos=True)
    b.basla(b.d_otur, bos=True)
    assert not b.besle()                                 # mama birinci kediye verilir
    def ogun():
        for k, x in ((a, 300.), (b, 420.)):              # her öğünden önce yan yana, boşta
            k.durum, k.platform, k.x, k.y = "yer", d.zemin, x, d.alt
            k.basla(k.d_otur, bos=True)
        assert a.besle()
        bx, birlikte, xp, kilo = a.mama[0], 0, 0, {id(a): [], id(b): []}
        for _ in range(30 * 45):
            for k in (a, b):
                k.adim(1 / 30, (950, 5))
                kilo[id(k)] += [o[1] for o in k.olaylar if o[0] == "kilo"]
                assert not (k is b and any(o[0] == "xp" for o in k.olaylar))      # XP yalnızca birinciden
                xp += _xp(k)
            if a.anim == "ye" and b.anim == "ye":
                birlikte += 1
                assert (a.x - bx) * (b.x - bx) < 0       # kabın iki yanında, karşılıklı
                assert (bx - a.x) * a.yon > 0 and (bx - b.x) * b.yon > 0
        return birlikte, xp, kilo[id(a)], kilo[id(b)]
    birlikte, xp, ka, kb = ogun()
    assert birlikte > 60 and xp == MAMA_XP and ka == kb == [] and not b.ac_mi()
    birlikte, xp, ka, kb = ogun()                        # ikisi de tokken yine beslenirse ikisi de kilo alır
    assert birlikte > 60 and xp == 0 and ka == [1] and kb == [1]


def test_rahat_kose():
    from kedi import magaza
    from kedi.dunya import KENAR_PAYI, SOMINE_YAKIN, YAN_YARI, gorunus, kenara_yasla, koltuk_gorunusu
    assert [gorunus(100 + o * 900, 100., 1000.) for o in (.06, .2, .34, .5, .66, .8, .94)] == \
        ["sol", "sol", "orta", "orta", "orta", "sag", "sag"]
    # ekranın kenarına dayanınca tam yandan görünür ve kenara yaslanır
    assert gorunus(100 + KENAR_PAYI, 100., 1000.) == "sol_kenar" and gorunus(1000 - KENAR_PAYI, 100., 1000.) == "sag_kenar"
    assert gorunus(100 + KENAR_PAYI + 2, 100., 1000.) == "sol"
    assert kenara_yasla(100 + KENAR_PAYI, 100., 1000.) == 100 + YAN_YARI
    assert kenara_yasla(1000 - KENAR_PAYI, 100., 1000.) == 1000 - YAN_YARI and kenara_yasla(500., 100., 1000.) == 500.
    for x in (100 + KENAR_PAYI, 1000 - KENAR_PAYI):      # yaslanmış yeri de "kenar" sayılır (sürüklerken kararlı)
        assert gorunus(kenara_yasla(x, 100., 1000.), 100., 1000.).endswith("kenar")
    # koltuk: şömine yoksa ya da uzaktaysa ekranın ortasına bakar; yakındaysa şömineye döner (şömine öncelikli)
    K = lambda x, s=None: koltuk_gorunusu(x, 0., 900., s)
    assert [K(x) for x in (150, 450, 750)] == ["sol", "orta", "sag"]                  # şömine yok
    assert K(150, 150 + SOMINE_YAKIN + 50) == "sol" and K(750, 750 - SOMINE_YAKIN - 50) == "sag"      # uzak: kural aynı
    assert K(450, 560) == "sol" and K(450, 340) == "sag"          # ortadayken bile yakındaki şömineye döner
    assert K(150, 60) == "sag" and K(750, 840) == "sol"           # ekranın ortasına değil, şömineye bakar
    assert K(450, 450 + SOMINE_YAKIN) == "sol" and K(450, 450 + SOMINE_YAKIN + 1) == "orta"
    assert K(450, 455) == "orta"                                  # üst üsteyse yön belirsiz: kural aynı
    assert K(KENAR_PAYI, 120) == "sol_kenar" and K(900 - KENAR_PAYI, 800) == "sag_kenar"      # kenarda hep profil
    assert {"yastik", "hali", "koltuk", "somine"} <= set(magaza.YERLESIK) and len(magaza.SAYFALAR) == 3
    efektler = json.loads((Path(__file__).resolve().parent.parent / "assets" / "efektler.json").read_text("utf8"))
    for ad in ["yastik", "hali", "koltuk", "koltuk_on", "koltuk_yan"] + [f"somine{i}" for i in range(6)] \
            + [f"somine_on{i}" for i in range(6)] + [f"somine_yan{i}" for i in range(6)]:
        assert ad in efektler, ad
    d = dunya_kur([])

    def kedi_kur(tohum, **esya):
        k = Kedi(META, d, rng=random.Random(tohum), ayar=dict(kovala=False))
        _yere_kondur(k)
        k.son_yemek = k.son_mama = k.kum_zamani = 9e9
        for ad, x in esya.items():
            setattr(k, ad, x)
        return k

    # şömine: başına gidip ateşe dönük oturur, mırlar
    k = kedi_kur(3, somine_x=500.)
    basinda = mir = 0
    for i in range(30 * 900):
        k.adim(1 / 30, (950, 5))
        if k.davranis == "d_somine" and k.anim in ("somun", "uyukla"):
            basinda += 1
            assert 43 <= abs(k.x - 500) <= 59 and (500 - k.x) * k.yon > 0, (k.x, k.yon)       # yüzü ateşe dönük
            mir += any(e[0] in MIRLAMA for e in k.efektler)
    assert basinda > 30 * 20 and mir > 0
    k = kedi_kur(3)
    for i in range(30 * 600):
        k.adim(1 / 30, (950, 5))
        assert k.davranis != "d_somine" and not k.yastikta                       # eşya yoksa bu davranışlar da yok
    # yastık: uykusu gelince çoğunlukla yastığa gidip üstünde uyur
    yastikta = baska = 0
    for tohum in range(12):
        k = kedi_kur(tohum, yastik_x=300.)
        k.uyut()
        for i in range(30 * 60):
            k.adim(1 / 30, (950, 5))
            if k.uyuyor:
                break
        assert k.uyuyor
        if k.yastikta:
            assert abs(k.x - 300) < 2
            yastikta += 1
        else:
            baska += 1
        k.uyandir()
        for i in range(30 * 20):
            k.adim(1 / 30, (950, 5))
            if k.davranis != "d_uyan" and not k.uyuyor:
                break
        assert not k.yastikta or k.davranis in ("d_somun", "d_uyu")              # kalkınca bayrak iner
    assert yastikta >= 7 and yastikta + baska == 12, (yastikta, baska)
    # iki kedi aynı anda yastığa çıkmaz
    d2, a, b = _iki_kedi(2, kovala=False)
    for c in (a, b):
        c.yastik_x = 400.
        c.son_yemek = c.son_mama = c.kum_zamani = 9e9
    ikisi = biri = 0
    for i in range(30 * 1800):
        if i % 2700 == 0:
            a.uyku_istegi = b.uyku_istegi = True
        a.adim(1 / 30, (950, 5))
        b.adim(1 / 30, (950, 5))
        a.olaylar.clear()
        b.olaylar.clear()
        ikisi += a.yastikta and b.yastikta
        biri += a.yastikta or b.yastikta
    assert biri > 0 and not ikisi
    # halı: yoğurmak için çoğunlukla halıya gider
    halida = toplam = 0
    for tohum in range(20):
        k = kedi_kur(tohum, hali_x=600.)
        k.x = 200.
        k.basla(k.d_yogur)
        for i in range(30 * 40):
            k.adim(1 / 30, (950, 5))
            if k.anim == "yogur":
                toplam += 1
                halida += abs(k.x - 600) <= 15
                break
    assert toplam == 20 and halida >= 12, (halida, toplam)


def test_mlem():
    efektler = json.loads((Path(__file__).resolve().parent.parent / "assets" / "efektler.json").read_text("utf8"))
    assert "mlem" in efektler
    d = dunya_kur([])
    kedi = Kedi(META, d, rng=random.Random(5), ayar=dict(kovala=False))
    _yere_kondur(kedi)
    yalama = mlem = 0
    for _ in range(300):
        for anim in ("yala_pati", "yala_bacak", "yala_sirt", "yuz_yika"):
            kedi.efektler.clear()
            cikti = False
            for _ in kedi._yala(anim, 4.):
                kedi.dt = 1 / 30
                assert kedi.anim == anim
                cikti |= any(e[0] == "mlem" for e in kedi.efektler)
            assert sum(e[0] == "mlem" for e in kedi.efektler) <= 1       # bir harekette en çok bir kez
            if anim == "yuz_yika":
                assert not cikti                         # yüzünü patisiyle yıkarken dil yok
            else:
                yalama += 1
                mlem += cikti
    assert .25 < mlem / yalama < .55, mlem / yalama      # bazen: her seferinde değil
    # gerçek yalanma davranışında da görünür
    gordu = False
    for i in range(30 * 1800):
        kedi.adim(1 / 30, (950, 5))
        if any(e[0] == "mlem" for e in kedi.efektler):
            assert kedi.anim.startswith("yala_"), kedi.anim
            gordu = True
    assert gordu


def test_kedi_cimeni():
    d = dunya_kur([])
    kedi = Kedi(META, d, rng=random.Random(7), ayar=dict(kovala=False), kilo=2)
    _yere_kondur(kedi)
    kedi.son_yemek = kedi.son_mama = kedi.kum_zamani = 9e9
    kedi.cimen_x = 400.
    yemeler, basinda = [], False
    for i in range(30 * 900):
        kedi.adim(1 / 30, (950, 5))
        if kedi.davranis == "d_cimen" and kedi.anim == "ye":
            basinda = True
            assert abs(abs(kedi.x - 400) - 22) < 1 and (400 - kedi.x) * kedi.yon > 0
        for o in kedi.olaylar:
            if o[0] == "cimen":
                yemeler.append(kedi.saat)
        kedi.olaylar.clear()
    assert basinda and len(yemeler) >= 3, yemeler
    assert all(b - a > CIMEN_ARASI for a, b in zip(yemeler, yemeler[1:]))     # yeniden uzamasını bekler
    assert kedi.kilo < 2                                 # çimen ve zaman kilosunu götürdü
    kedi.cimen_x = None                                  # çimen kalkınca gitmez
    kedi.son_cimen = -999
    for i in range(30 * 200):
        kedi.adim(1 / 30, (950, 5))
        assert kedi.davranis != "d_cimen"


def test_yavru_ve_bicimler():
    from kedi import ayarlar
    yavru = meta_oku("yavru")
    assert yavru["boy"] < .8 and yavru["oyuncu"] > 2 and META["boy"] == 1 and META["oyuncu"] == 1
    d = dunya_kur([])
    say = {}
    for ad, meta in (("yavru", yavru), ("yetiskin", META)):
        k = Kedi(meta, d, rng=random.Random(11), ayar=dict(kovala=False))
        _yere_kondur(k)
        k.son_yemek = k.son_mama = k.kum_zamani = 9e9
        n, onceki = 0, None
        for i in range(30 * 3600):
            k.adim(1 / 30, (950, 5))
            if k.davranis == "d_deli" and onceki != "d_deli":
                n += 1
            onceki = k.davranis
            assert SOL + KEN - 1 <= k.x <= SAG - KEN + 1, (ad, k.davranis, k.x)
            if k.durum == "duvar":                       # yavru duvara daha yakın tutunur (küçük gövde)
                assert abs(min(k.x - SOL, SAG - k.x) - DUVAR * meta["boy"]) < 1.5, (ad, k.x)
        say[ad] = n
    assert say["yavru"] >= 2 * max(1, say["yetiskin"]), say      # yavru çok daha sık delirir
    # her yaşın beş kilo aşaması için ana çizimi ve her özelliğin (göz, kuyruk, kulak) her seçeneğinin farkı var;
    # farkların üst üste tam tutmadığı görünüşlerin düzeltme dosyaları bilgi dosyasında sayılıdır
    ozellikler = (("goz", ayarlar.GOZLER), ("kuyruk", ayarlar.KUYRUKLAR), ("kulak", ayarlar.KULAKLAR))
    gorunusler = [f"{g}_{q}_{k}" for g in ayarlar.GOZLER for q in ayarlar.KUYRUKLAR for k in ayarlar.KULAKLAR]
    assert len(gorunusler) == 36 and gorunusler[0] == "cift_kuyruklu_cift"
    adlar = [y + (f"_k{k}" if k else "") for y in ayarlar.YASLAR for k in range(KILO_MAX + 1)]
    assert {p.stem for p in ASSETS.glob("*.json")} - {"efektler", "renkler"} == set(adlar)
    beklenen = {f"{a}.png" for a in adlar} | {f"{a}.{oz}_{sec}.png" for a in adlar for oz, secenekler in ozellikler
                                              for sec in secenekler[1:]}
    for a in adlar:
        duzeltme = json.loads((ASSETS / f"{a}.json").read_text("utf8"))["duzeltme"]
        assert set(duzeltme) <= set(gorunusler) and len(set(duzeltme)) == len(duzeltme)
        for g in duzeltme:                               # düzeltme yalnızca birden çok özelliği farklı görünüşte olur
            assert sum(x != y for x, y in zip(g.split("_"), gorunusler[0].split("_"))) >= 2, g
        beklenen |= {f"{a}.ek_{g}.png" for g in duzeltme}
    assert {p.name for p in ASSETS.glob("*.png")} - {"efektler.png"} == beklenen
    for yas in ayarlar.YASLAR:
        asil = meta_oku(yas)
        assert asil["yas"] == yas and (asil["boy"] < 1) == (yas == "yavru")
        for kilo in range(1, KILO_MAX + 1):
            m = meta_oku(yas, kilo)
            assert m["kilo"] == kilo
            assert {a: (len(v["kareler"]), v["fps"]) for a, v in m["anim"].items()} == \
                   {a: (len(v["kareler"]), v["fps"]) for a, v in asil["anim"].items()}
        ince = asil["anim"]["uyu"]["kareler"][0]          # kıvrılmış uyurken gövde karenin tamamıdır
        kalin = m["anim"]["uyu"]["kareler"][0]
        assert kalin[2] > ince[2] and kalin[3] >= ince[3]  # şişman kare daha geniş (kutular bütün görünüşleri kapsar)
    # renk şemaları: her biri bütün yuvaları doldurur; ayarlardaki listeyle aynıdır
    renk = json.loads((ASSETS / "renkler.json").read_text("utf8"))
    yuvalar = set(renk["yuvalar"].values())
    assert set(renk["renkler"]) == set(ayarlar.RENKLER) and len(yuvalar) == len(renk["yuvalar"]) == 34
    assert renk["sil"] not in renk["yuvalar"] and len(renk["sil"]) == 7
    for ad, sema in renk["renkler"].items():
        assert set(sema) == yuvalar | {"ad"}, ad
        assert all(len(v) == 7 and v[0] == "#" for k, v in sema.items() if k != "ad"), ad


def test_gormeyen_kedi():
    """Görmeyen kedi oltayı, oyuncağı ve imleci kovalamaz; değeni yoklar, yakındaki imleci dinler; daha durgundur."""
    d = dunya_kur([])
    sayac = {}
    for ad, meta in (("kor", meta_oku(kor=True)), ("goren", META)):
        k = Kedi(meta, d, rng=random.Random(21))
        _yere_kondur(k)
        k.son_yemek = k.son_mama = k.kum_zamani = 9e9
        assert k.kor == (ad == "kor")
        gorulen, kosu = Counter(), 0
        r = random.Random(3)
        oy = None
        for i in range(30 * 1800):
            if i % 900 == 0:                             # arada bir oyuncak fırlatılır
                oy = Oyuncak("top", r.uniform(200, 760), 300., r.uniform(-120, 120), -80., omur=18)
            if oy is not None:
                oy.adim(1 / 30, d)
                if not oy.canli:
                    oy = None
            mx = k.x + 70 * math.sin(i / 5)              # imleç hep yakınında, hızlı hızlı oynuyor
            k.adim(1 / 30, (_s(mx, SOL, SAG), k.y - 20), oy)
            gorulen[k.davranis] += 1
            kosu += k.anim in ("kos", "av_kos", "deli_kos")
            k.olaylar.clear()
        sayac[ad] = (gorulen, kosu)
    kor, kor_kosu = sayac["kor"]
    goren, goren_kosu = sayac["goren"]
    assert not kor["d_avla"] and not kor["d_oyna"] and not kor["d_don"] and not kor["d_olta"]
    assert goren["d_avla"] + goren["d_don"] > 0 and goren["d_oyna"] > 0           # gören kedi aynı durumda kovalar ve oynar
    assert kor["d_dinle"] > 0                            # imleci dinler
    assert kor_kosu * 4 < goren_kosu                     # çok daha az koşar
    assert kor["d_somun"] + kor["d_otur"] + kor["d_uyu"] > goren["d_somun"] + goren["d_otur"] + goren["d_uyu"]
    # kendisine değen oyuncağı yoklar, ama peşinden gitmez
    k = Kedi(meta_oku(kor=True), d, rng=random.Random(5), ayar=dict(kovala=False))
    _yere_kondur(k)
    k.son_yemek = k.son_mama = k.kum_zamani = 9e9
    k.basla(k.d_otur, bos=True)
    top = Oyuncak("top", k.x + 8, k.y - 6, 0., 0., omur=60)
    yokladi = False
    for i in range(30 * 20):
        top.x, top.y = k.x + 8, k.y - 6                  # top kedinin dibinde duruyor
        k.adim(1 / 30, (950, 5), top)
        yokladi |= k.davranis == "d_yokla" and k.anim == "pati_at"
        assert k.davranis != "d_oyna"
    assert yokladi
    # sevilmeyi sever: dokunmayı hisseder
    k = Kedi(meta_oku(kor=True), d, rng=random.Random(5), ayar=dict(kovala=False))
    _yere_kondur(k)
    sevildi = False
    for i in range(30 * 20):
        l, u, r_, b = k.kutu()
        k.adim(1 / 30, ((l + r_) / 2 + 4 * math.sin(i / 3), (u + b) / 2))
        sevildi |= k.davranis == "d_sevil"
    assert sevildi


def test_magaza():
    from kedi import magaza
    ayar = dict(xp=0, acik=[], oyuncak="fare", agac=True)
    magaza.duzelt(ayar)                                  # kilitli ögeler kullanımdan çıkar
    assert ayar["oyuncak"] == "yumak" and ayar["agac"] is False
    assert magaza.acik_mi(ayar, "yumak") and not magaza.acik_mi(ayar, "top")
    assert not magaza.ac(ayar, "top")                    # XP yok
    for _ in range(3):
        magaza.xp_ekle(ayar, 10)
    assert ayar["xp"] == 30 and magaza.acilabilir(ayar, "top") and not magaza.acilabilir(ayar, "fare")
    assert magaza.ac(ayar, "top") and magaza.acik_mi(ayar, "top") and not magaza.ac(ayar, "top")
    assert ayar["xp"] == 30                              # açmak XP'yi azaltmaz
    magaza.xp_ekle(ayar, -5)                             # yüksekten düşme cezası
    assert ayar["xp"] == 25 and magaza.acik_mi(ayar, "top")      # açılmış öge açık kalır
    magaza.xp_ekle(ayar, -50)
    assert ayar["xp"] == 0                               # sıfırın altına inmez
    magaza.xp_ekle(ayar, 30)
    for sayfa in magaza.SAYFALAR:                        # her sayfada fiyatlar artan sırada
        f = [magaza.FIYAT[ad] for ad in sayfa]
        assert f == sorted(f)
    assert sorted(sum(magaza.SAYFALAR, ())) == sorted(magaza.FIYAT)           # her öge tam bir sayfada
    magaza.xp_ekle(ayar, 2000)
    for ad in magaza.FIYAT:
        magaza.ac(ayar, ad)
    assert all(magaza.acik_mi(ayar, ad) for ad in magaza.FIYAT) and ayar["xp"] == 2030
    assert magaza.FIYAT["oto_kum"] == 1000 and magaza.FIYAT["otomat"] > magaza.FIYAT["agac"]
    ayar["acik"] += ["top", "uydurma"]
    magaza.duzelt(ayar)
    assert sorted(ayar["acik"]) == sorted(magaza.FIYAT)
    # deneme modu: her şey açık görünür ama kayıtlı XP'ye ve açılanlara dokunulmaz
    bos = dict(xp=0, acik=[], oyuncak="yumak", agac=False)
    magaza.DENEME = True
    try:
        assert all(magaza.acik_mi(bos, ad) for ad in magaza.FIYAT)
        assert not magaza.ac(bos, "olta") and bos == dict(xp=0, acik=[], oyuncak="yumak", agac=False)
    finally:
        magaza.DENEME = False
    assert not magaza.acik_mi(bos, "olta")


def test_yon_degistirirken_doner():
    d = dunya_kur([])
    for anim, hiz in (("yuru", 26.), ("kos", 95.)):
        gorulen = set()
        for tohum in range(24):                          # (üçte bir olasılık: az tohumda tek tür denk gelebilir)
            kedi = Kedi(META, d, rng=random.Random(tohum), ayar=dict(kovala=False))
            _yere_kondur(kedi)
            kedi.x, kedi.yon, kedi._yon_eski = 400., 1, 1

            def git_gel(kedi=kedi):
                yield from kedi.git(520, hiz, anim)
                yield from kedi.git(300, hiz, anim)          # geri döner
                yield from kedi.bekle("otur", 5)

            kedi.basla(git_gel)
            x_eski, kareler = kedi.x, []
            for i in range(30 * 12):
                kedi.adim(1 / 30, (950, 5))
                if kedi.donus is not None and kedi.davranis == "git_gel":
                    kareler.append((kedi.kare(), kedi.cizim_yonu()))
                    if kedi.donus[0] > 0:                # (ilk adım dönüşün kendisi: biraz ileri, sonra geri)
                        # dönerken de aynı hızla yol alır: kareler yalnızca görseldir
                        assert abs(abs(kedi.x - x_eski) - hiz / 30) < .01, (anim, kedi.x - x_eski)
                    assert kedi.anim == anim and kedi.yon == -1
                x_eski = kedi.x
            adlar = [k[0][0] for k in kareler]
            assert adlar and adlar[0] in ("donus_on", "donus_arka") and len(set(adlar)) == 1
            # çapraz (eski yön) -> karşıdan/arkadan -> çapraz (yeni yön)
            assert [k[0][1] for k in kareler][0] == 0 and 1 in [k[0][1] for k in kareler]
            assert kareler[0][1] == 1 and kareler[-1][1] == -1
            assert len(kareler) <= (8 if anim == "yuru" else 4)          # koşarken göz açıp kapayana kadar
            gorulen.add(adlar[0])
        assert gorulen == {"donus_on", "donus_arka"}, gorulen           # bazen önünü, bazen arkasını döner


def test_gorev_cubugu_ile_inip_kalkar():
    E = (0, 0, 1920, 1080)
    # sabit görev çubuğu: çalışma alanı zaten onun üstünde biter
    assert zemin_hesapla(*E, 1040, [(0, 1040, 1920, 1080)]) == 1040
    # otomatik gizlenen çubuk: gizliyken ekranın dibinde, kayarken ve açıkken zemin onun üst kenarı
    assert zemin_hesapla(*E, 1080, [(0, 1078, 1920, 1126)]) == 1078
    assert zemin_hesapla(*E, 1080, [(0, 1055, 1920, 1103)]) == 1055
    assert zemin_hesapla(*E, 1080, [(0, 1032, 1920, 1080)]) == 1032
    assert zemin_hesapla(*E, 1080, []) == 1080
    assert zemin_hesapla(*E, 1040, [(1920, 1032, 3840, 1080)]) == 1040      # öbür ekrandaki çubuk sayılmaz
    assert zemin_hesapla(*E, 1080, [(0, 0, 60, 1080)]) == 1080              # yana yaslı (dikey) çubuk zemin değildir
    assert zemin_hesapla(*E, 1080, [(0, 0, 1920, 48)]) == 1080              # üstteki çubuk da
    # zemin yükselince kedi ve yerdeki nesneler onunla birlikte çıkar, inince iner
    kedi = Kedi(META, dunya_kur([]), rng=random.Random(1), ayar=dict(kovala=False))
    _yere_kondur(kedi)
    assert kedi.besle()
    kedi.kum = dict(x=42., y=ALT, durum="bos", yas=0., kaka_yas=0.)
    for yeni in (ALT - 12, ALT - 24, ALT - 24, ALT - 10, ALT):
        d = Dunya(SOL, UST, SAG, yeni)
        if kedi.durum == "yer" and kedi.platform.zemin:
            kedi.dunya_guncelle(d)
            assert kedi.y == yeni and kedi.platform is d.zemin
        else:
            kedi.dunya_guncelle(d)
        assert kedi.mama[1] == yeni and kedi.kum["y"] == yeni
        kedi.adim(1 / 30, (950, 5))
        assert kedi.y <= yeni + .01


def test_yuksekten_dusme_cezasi():
    d = Dunya(0., 0., 960., 900.)                        # yüksek bir ekran
    def dusur(yukseklik, **kw):
        kedi = Kedi(META, d, rng=random.Random(1), ayar=dict(kovala=False))
        for _ in range(150):
            kedi.adim(1 / 30, (950, 5))
        kedi.olaylar.clear()
        kedi.x, kedi.y = 400., d.alt - yukseklik
        kedi.durum, kedi.platform = "hava", None
        kedi.basla(kedi.d_dus, *kw.get("arg", ()))
        gordu = set()
        for _ in range(30 * 6):
            kedi.adim(1 / 30, (950, 5))
            gordu.add(kedi.anim)
            gordu.update(e[0] for e in kedi.efektler)
        assert kedi.durum == "yer" and kedi.platform.zemin
        return _xp(kedi), gordu
    xp, gordu = dusur(YUKSEK_DUSUS + 40)
    assert xp == -DUSME_CEZA and f"xp-{DUSME_CEZA}" in gordu and "sersem" in gordu      # bir kez, sersemleyerek
    xp, gordu = dusur(YUKSEK_DUSUS - 40)
    assert xp == 0 and "sersem" not in gordu             # alçaktan düşmek ceza getirmez
    xp, _ = dusur(YUKSEK_DUSUS + 200, arg=(0., 0., False, False))
    assert xp == 0                                       # boyut / ekran değişimindeki yerleştirme ceza saymaz
    # tutup yüksekten bırakmak da düşmedir; yukarı fırlatılırsa tepe noktasından ölçülür
    kedi = Kedi(META, d, rng=random.Random(2), ayar=dict(kovala=False))
    for _ in range(150):
        kedi.adim(1 / 30, (950, 5))
    kedi.tut()
    for _ in range(20):
        kedi.adim(1 / 30, (400, d.alt - YUKSEK_DUSUS + 60))
    kedi.birak(0., -400.)                                # alçakta ama yukarı doğru savrularak bırakıldı
    toplam = 0
    for _ in range(30 * 6):
        kedi.adim(1 / 30, (950, 5))
        toplam += _xp(kedi)
    assert toplam == -DUSME_CEZA


def _iki_ekran(fark):
    """Yan yana iki ekran; sağdakinin zemini `fark` kadar aşağıda. Arayüzün yaptığı işi taklit eder."""
    a = Dunya(0., 0., 960., 520.)
    b = Dunya(960., 0., 1920., 520. + fark)
    a.kapi[1] = fark
    b.kapi[-1] = -fark
    return a, b


def _ekranli_adim(kedi, ekranlar, imlec):
    kedi.adim(1 / 30, imlec)
    if kedi.gecis is not None:
        simdiki = ekranlar.index(kedi.dunya)
        hedef = ekranlar[simdiki + kedi.gecis]
        kedi.ekran_degisti(hedef, kedi.x, kedi.y)      # aynı ölçek: konum aynen korunur
    d = kedi.dunya
    assert d.sol - .01 <= kedi.x <= d.sag + .01 or kedi.geciyor, (kedi.davranis, kedi.x)
    assert kedi.y <= d.alt + .01 or kedi.geciyor, (kedi.davranis, kedi.y, d.alt)


def test_ekranlar_arasi_gecis():
    for fark in (0., 24., -24., 150., -100.):          # aynı hiza, görev çubuğu farkı, büyük basamak
        a, b = _iki_ekran(fark)
        kedi = Kedi(META, a, rng=random.Random(2), ayar=dict(kovala=False))
        for _ in range(120):
            _ekranli_adim(kedi, [a, b], (5, 5))
        assert kedi.platform is a.zemin
        kedi.basla(kedi.d_ekran_gec, 1)
        for _ in range(30 * 60):
            _ekranli_adim(kedi, [a, b], (5, 5))
            if kedi.dunya is b and kedi.durum == "yer" and not kedi.geciyor:
                break
        assert kedi.dunya is b and kedi.platform is b.zemin and kedi.y == b.alt, (fark, kedi.davranis)
        assert b.sol + KEN <= kedi.x <= b.sag - KEN
    # fareyi kovalarken de öbür ekrana geçer
    a, b = _iki_ekran(24.)
    kedi = Kedi(META, a, rng=random.Random(4))
    kedi.x = 880.
    t = 0
    while kedi.dunya is a and t < 30 * 240:
        t += 1
        _ekranli_adim(kedi, [a, b], (1010 + 60 * math.sin(t / 6), 505 + 10 * math.cos(t / 4)))
    assert kedi.dunya is b, kedi.gecmis
    # kapı yoksa kenar duvardır: geçmeye kalkmaz
    tek = Dunya(0., 0., 960., 520.)
    kedi = Kedi(META, tek, rng=random.Random(1), ayar=dict(kovala=False))
    for _ in range(30 * 600):
        kedi.adim(1 / 30, (5, 5))
        assert kedi.gecis is None and "d_ekran_gec" not in kedi.gecmis
    # iki ekranlı uzun serbest dolaşım
    a, b = _iki_ekran(24.)
    kedi = Kedi(META, a, rng=random.Random(9))
    r, gecis = random.Random(9), 0
    mx, my = 300., 300.
    for i in range(30 * 3600):
        if i % 90 == 0:
            mx, my = r.uniform(0, 1920), r.uniform(100, 540)
        onceki = kedi.dunya
        _ekranli_adim(kedi, [a, b], (mx + 30 * math.sin(i / 3), my))
        gecis += kedi.dunya is not onceki
    assert gecis >= 2, gecis


if __name__ == "__main__":
    test_platformlar()
    test_yalniz_yakindaki_imleci_kovalar()
    test_tirnak_torpuleme()
    test_puf_ile_gelir_gider()
    test_miyv_sesi_seyrek()
    test_tam_ekran()
    test_yuksekten_dusme_cezasi()
    test_gorev_cubugu_ile_inip_kalkar()
    test_yon_degistirirken_doner()
    test_kilo()
    test_iki_kedi_birlikte_yer()
    test_sevme_xp()
    test_rahat_kose()
    test_mlem()
    test_kedi_cimeni()
    test_yavru_ve_bicimler()
    test_gormeyen_kedi()
    test_iki_kedi()
    test_cok_kedi()
    test_iki_kedi_yan_yana_uyur()
    test_mama_otomati()
    test_otomatik_tuvalet()
    test_elle_besleme_xp()
    test_kedi_kumu_ve_kaka()
    test_magaza()
    test_olta_fizigi()
    test_olta_ile_delilik()
    test_olta_yakalama_sunme_birakma()
    test_olta_ile_kedi_tasima()
    test_karton_kutu()
    test_kedi_agaci()
    test_bas_donmesi()
    test_mama()
    test_sevilirken_karin_ve_kacma()
    test_ekranlar_arasi_gecis()
    test_duvar_yolu()
    test_uyurken_kovalamaz()
    test_yuksekten_atlamaz()
    toplam, animler = uzun_benzetim()
    n = sum(toplam.values())
    for k, v in toplam.most_common():
        print(f"{k:16s} %{100 * v / n:5.1f}")
    print("tamam,", benzet.adim_sayisi, "adım")
