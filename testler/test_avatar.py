"""Avatar: görünüş dosyaları (ana çizim + fark + boyama) ve düzenleyici penceresi."""
import os
import sys
from pathlib import Path

import pytest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
from PySide6.QtCore import Qt  # noqa: E402
from PySide6.QtGui import QImage  # noqa: E402
from PySide6.QtWidgets import QApplication  # noqa: E402

from kedi import ayarlar, dil, yazi  # noqa: E402
from kedi.sprite import ANA_GORUNUS, Sprite, dosyalar  # noqa: E402

KOK = Path(__file__).resolve().parent.parent


@pytest.fixture(scope="module")
def qapp():
    return QApplication.instance() or QApplication([])


def _dizi(np, resim):
    """QImage -> (y, x, 4) RGBA dizisi."""
    r = resim.convertToFormat(QImage.Format_RGBA8888)
    a = np.frombuffer(bytes(r.constBits()), np.uint8).reshape(r.height(), r.bytesPerLine())
    return a[:, :r.width() * 4].reshape(r.height(), r.width(), 4)


def test_dosyalar():
    assert ANA_GORUNUS == (ayarlar.GOZLER[0], ayarlar.KUYRUKLAR[0], ayarlar.KULAKLAR[0])
    bilgi, ana, farklar = dosyalar(("siyah", "yetiskin") + ANA_GORUNUS)
    assert (bilgi.name, ana.name, farklar) == ("yetiskin.json", "yetiskin.png", [])
    bilgi, ana, farklar = dosyalar(("krem", "yavru", "cift", "kuyruklu", "buyuk"), 3)       # tek özellik: tek fark
    assert (bilgi.name, ana.name, [f.name for f in farklar]) == ("yavru_k3.json", "yavru_k3.png", ["yavru_k3.kulak_buyuk.png"])
    bilgi, ana, farklar = dosyalar(("krem", "yavru", "kor", "kuyruksuz", "tek"), 3)         # sırayla: göz, kuyruk, kulak
    assert [f.name for f in farklar][:3] == ["yavru_k3.goz_kor.png", "yavru_k3.kuyruk_kuyruksuz.png", "yavru_k3.kulak_tek.png"]
    assert [f.name for f in farklar][3:] in ([], ["yavru_k3.ek_kor_kuyruksuz_tek.png"])
    for yas in ayarlar.YASLAR:                           # her seçim birleşiminin dosyaları yerinde
        for g in ayarlar.GOZLER:
            for q in ayarlar.KUYRUKLAR:
                for k in ayarlar.KULAKLAR:
                    for kilo in range(5):
                        bilgi, ana, farklar = dosyalar(("siyah", yas, g, q, k), kilo)
                        assert all(yol.exists() for yol in (bilgi, ana, *farklar)), (yas, g, q, k, kilo)
                        assert len(farklar) in (sum((g, q, k)[i] != ANA_GORUNUS[i] for i in range(3)),
                                                sum((g, q, k)[i] != ANA_GORUNUS[i] for i in range(3)) + 1)


def test_gorunus_cizimle_ayni(qapp):
    """Uygulamanın kurduğu resim (ana atlas + özellik farkları + düzeltme + renk boyama), çizim aracının o
    görünüşü ve rengi doğrudan çizdiği kareyle piksel piksel aynıdır."""
    np = pytest.importorskip("numpy")
    pytest.importorskip("PIL")
    sys.path.insert(0, str(KOK / "araclar"))
    import sprite_uret as U
    ornekler = [(("siyah", "yetiskin", "cift", "kuyruklu", "cift"), 0),      # ana görünüş: fark yok
                (("turuncu_tekir", "yetiskin", "tek", "kuyruksuz", "tek"), 0),
                (("beyaz", "yetiskin", "kor", "kuyruklu", "yok"), 3),
                (("smokin", "yavru", "tek", "kuyruksuz", "buyuk"), 0),
                (("gri_tekir", "yavru", "cift", "kuyruklu", "yarali"), 4),
                (("kahve_tekir", "yetiskin", "cift", "kuyruksuz", "kucuk"), 1),
                (("krem", "yetiskin", "kor", "kuyruksuz", "buyuk"), 0),
                (("siyah", "yavru", "kor", "kuyruksuz", "yok"), 2)]
    # (kıvrılıp uyurken, top olup yuvarlanırken ve sırtüstü yatarken kuyruk başa değer: düzeltmenin sınandığı kareler)
    kareler = (("otur", 0), ("yuru", 3), ("uyu", 1), ("top_don", 2), ("donus_arka", 1), ("sevil", 0), ("kos", 2),
               ("yala_bacak", 1), ("yan_yat", 0))
    for avatar, kilo in ornekler:
        s = Sprite(avatar, 1, 1., kilo)
        assert s.meta["kor"] == (avatar[2] == "kor")
        atlas = _dizi(np, s.atlas)
        U.kur(*avatar[1:], kilo=kilo, renk=avatar[0])
        for ad, i in kareler:
            n, fps, tekrar, fn = U.ANIM[ad]
            beklenen = np.asarray(fn(i, i / n).bitir()).copy()
            beklenen[beklenen[..., 3] == 0] = 0
            x, y, w, h, ox, oy = s.meta["anim"][ad]["kareler"][i]
            kurulan = np.zeros_like(beklenen)
            kurulan[oy:oy + h, ox:ox + w] = atlas[y:y + h, x:x + w]
            kurulan[kurulan[..., 3] == 0] = 0
            fark = int((kurulan != beklenen).any(-1).sum())
            assert fark == 0, (avatar, kilo, ad, i, fark)
    U.izgara(1.)


def test_kutular_daralir(qapp):
    """Kare kutuları seçili görünüşün dolu alanına iner: kuyruksuz kedinin karesi kuyrukludan dardır, büyük
    kulaklınınki normalden yüksektir; her kutunun dört kenarında da dolu piksel vardır."""
    np = pytest.importorskip("numpy")
    olcu = {}
    for ad, avatar in (("ana", ("siyah", "yetiskin", "cift", "kuyruklu", "cift")),
                       ("kuyruksuz", ("siyah", "yetiskin", "cift", "kuyruksuz", "cift")),
                       ("buyuk", ("siyah", "yetiskin", "cift", "kuyruklu", "buyuk")),
                       ("yok", ("beyaz", "yavru", "kor", "kuyruksuz", "yok"))):
        s = Sprite(avatar, 1, 1., 2 if ad == "yok" else 0)
        atlas = _dizi(np, s.atlas)[..., 3] > 0
        for anim, v in s.meta["anim"].items():
            for x, y, w, h, ox, oy in v["kareler"]:
                kutu = atlas[y:y + h, x:x + w]
                assert kutu[0].any() and kutu[-1].any() and kutu[:, 0].any() and kutu[:, -1].any(), (ad, anim)
        olcu[ad] = s.meta["anim"]["yuru"]["kareler"][0], s.meta["anim"]["otur"]["kareler"][0]
    assert olcu["kuyruksuz"][0][2] < olcu["ana"][0][2]                    # yürürken: kuyruk yok, kare dar
    assert olcu["buyuk"][1][3] > olcu["ana"][1][3] and olcu["buyuk"][1][5] < olcu["ana"][1][5]      # otururken: kulak yüksek
    # kutunun ekrandaki yeri değişmez: sağ kenar (kafa tarafı) aynı kalır
    assert olcu["kuyruksuz"][0][4] + olcu["kuyruksuz"][0][2] == olcu["ana"][0][4] + olcu["ana"][0][2]


def test_gorunusler_farkli(qapp):
    """Göz, kuyruk ve kulak seçimleri resmi gerçekten değiştirir; renk yalnızca renkleri değiştirir."""
    np = pytest.importorskip("numpy")
    ana = ("siyah", "yetiskin", "cift", "kuyruklu", "cift")
    temel = _dizi(np, Sprite(ana, 1, 1.).atlas)
    dolu = temel[..., 3] > 0
    alan = {}
    for i, anahtar in ((2, "goz"), (3, "kuyruk"), (4, "kulak")):
        for deger in ayarlar.AVATAR[anahtar][1:]:
            av = list(ana)
            av[i] = deger
            a = _dizi(np, Sprite(av, 1, 1.).atlas)
            assert (a != temel).any(), av
            alan[deger] = int((a[..., 3] > 0).sum())
    # büyük kulak dolu alanı büyütür; küçük kulak, yaralı kulak, tek kulak ve kulaksızlık sırayla küçültür
    assert alan["buyuk"] > dolu.sum() > alan["yarali"] > alan["tek"] > alan["yok"] and dolu.sum() > alan["kucuk"] > alan["yok"]
    assert alan["kuyruksuz"] < dolu.sum()
    beyaz = _dizi(np, Sprite(("beyaz",) + ana[1:], 1, 1.).atlas)
    assert ((beyaz[..., 3] > 0) == dolu).all() and (beyaz != temel).any()      # aynı silüet, başka renk
    for renk in ayarlar.RENKLER:                         # boyanmış resimde yer tutucu renk kalmaz
        a = _dizi(np, Sprite((renk, "yavru", "tek", "kuyruksuz", "tek"), 1, 1.).atlas)
        gorunen = a[a[..., 3] > 0]
        assert not ((gorunen[:, 0] == 0xfa) & (gorunen[:, 2] == 0xfb)).any(), renk
        assert not ((gorunen[:, 0] == 0x01) & (gorunen[:, 1] == 0xfe) & (gorunen[:, 2] == 0x02)).any(), renk


def test_gormeyen_goz_cukuru(qapp):
    """Görmeyen kedinin gözü kapalı göz çizgisi değil, kürkün kendi koyu tonlarıyla çizilmiş bir çukurdur."""
    np = pytest.importorskip("numpy")
    import json
    renkler = json.loads((KOK / "assets" / "renkler.json").read_text("utf8"))["renkler"]

    def rgb(onaltili):
        return tuple(int(onaltili[i:i + 2], 16) for i in (1, 3, 5))

    for renk, sema in renkler.items():
        assert {"cukur", "cukur_koyu", "cukur_isik"} <= set(sema)
        parlaklik = {k: sum(rgb(sema[k])) for k in ("kurk2", "cukur", "cukur_koyu", "cukur_isik")}
        # çukurun içi kürkün ana tonundan koyu, üst kenarı daha da koyu, alt kenarı içinden açık
        assert parlaklik["cukur_koyu"] < parlaklik["cukur"] < parlaklik["kurk2"], renk
        assert parlaklik["cukur_isik"] > parlaklik["cukur"], renk
        goren = Sprite((renk, "yetiskin", "cift", "kuyruklu", "cift"), 1, 1.)
        kor = Sprite((renk, "yetiskin", "kor", "kuyruklu", "cift"), 1, 1.)
        x, y, w, h, _, _ = kor.meta["anim"]["otur"]["kareler"][0]
        a = _dizi(np, kor.atlas)[y:y + h, x:x + w]
        gx, gy, gw, gh, _, _ = goren.meta["anim"]["otur"]["kareler"][0]
        b = _dizi(np, goren.atlas)[gy:gy + gh, gx:gx + gw]
        assert a.shape == b.shape                        # silüet aynı: yalnızca gözler değişir
        degisen = (a != b).any(-1)
        assert 20 <= degisen.sum() <= 60, (renk, int(degisen.sum()))      # iki göz yuvası kadar piksel

        def say(ad):
            return int((a[..., :3] == np.array(rgb(sema[ad]), np.uint8)).all(-1)[degisen].sum())

        assert say("cukur") >= 8 and say("cukur_koyu") >= 8 and say("cukur_isik") >= 2, renk
        # gözün parıltısı (beyaz) ve göz bebeği rengi çukurda yoktur
        assert not (a[degisen][:, :3] == np.array(rgb(sema["goz_koyu"]), np.uint8)).all(-1).any() or \
            sema["goz_koyu"] in (sema["cukur"], sema["cukur_koyu"]), renk


def test_avatar_penceresi(qapp):
    from PySide6.QtCore import QEvent
    from PySide6.QtGui import QKeyEvent
    from kedi import avatar
    onceki = dil.secili()

    def tus(d, t):
        d.keyPressEvent(QKeyEvent(QEvent.KeyPress, t, Qt.NoModifier))

    for kod in dil.DILLER:
        dil.ayarla(kod)
        d = avatar.AvatarPenceresi(("siyah", "yetiskin", "cift", "kuyruklu", "cift"), "Zeytin", ilk=True)
        d.show()
        qapp.processEvents()
        assert d.ozellikler == list(ayarlar.AVATAR) and len(d.satirlar) == 5
        assert d.avatar == ("siyah", "yetiskin", "cift", "kuyruklu", "cift") and d.ad_metni() == "Zeytin"
        assert d._etkin == -1                            # ilk açılışta ad kutusu etkindir
        dugmeler = [d.tamam, d.vazgec, d.baslik.kapat] + [ok for _, sol, _, sag in d.satirlar for ok in (sol, sag)]
        for dugme in dugmeler:                           # simgeler piksel çizimdir (sistem simgesi değil)
            assert dugme._ikon is not None and isinstance(dugme, avatar.PikselDugme)
        assert d.windowFlags() & Qt.FramelessWindowHint               # çerçeveyi ve başlığı pencere kendi çizer
        assert d.width() <= 460 and d.height() <= 640, (kod, d.width(), d.height())
        # seçenekler yalnızca sol ve sağ okla değişir: her satırda sağ ok bütün seçenekleri dolaşıp başa döner
        for i, anahtar in enumerate(d.ozellikler):
            secenekler = ayarlar.AVATAR[anahtar]
            _, sol, kutu, sag = d.satirlar[i]
            gorulen = []
            for _ in secenekler:
                sag.click()
                gorulen.append(d.secim[anahtar])
                assert d._etkin == i and kutu.etkin and kutu.sira == secenekler.index(d.secim[anahtar])
                assert kutu.metin and kutu.sayi == len(secenekler)
                assert d._sprite.avatar == d.avatar      # ortadaki kedi seçimle birlikte değişir
            assert gorulen == list(secenekler[1:]) + [secenekler[0]]
            sol.click()
            assert d.secim[anahtar] == secenekler[-1]
            sol.click()
            assert d.secim[anahtar] == secenekler[-2 % len(secenekler)]
        # etkin özelliğe göre duruş: göz ve kulak için oturur, kuyruk için yürür
        for anahtar, durus in (("goz", "otur"), ("kulak", "otur"), ("kuyruk", "yuru"), ("renk", None)):
            d._etkin_yap(d.ozellikler.index(anahtar))
            assert d.onizleme.durus == durus
        # klavye: aşağı / yukarı satır değiştirir, sağ / sol seçeneği değiştirir
        d._etkin_yap(0)
        renk = d.secim["renk"]
        tus(d, Qt.Key_Right)
        assert d.secim["renk"] == ayarlar.RENKLER[(ayarlar.RENKLER.index(renk) + 1) % len(ayarlar.RENKLER)]
        tus(d, Qt.Key_Left)
        assert d.secim["renk"] == renk
        tus(d, Qt.Key_Down)
        assert d._etkin == 1
        tus(d, Qt.Key_Up)
        tus(d, Qt.Key_Up)
        assert d._etkin == -1                            # en üstte ad kutusu
        onceki_secim = dict(d.secim)
        tus(d, Qt.Key_Right)                             # ad kutusundayken ok seçenek değiştirmez
        assert d.secim == onceki_secim
        tus(d, Qt.Key_Up)
        assert d._etkin == len(d.satirlar) - 1           # baştan sona döner
        for anahtar, deger in (("renk", "krem"), ("yas", "yavru"), ("goz", "kor"), ("kuyruk", "kuyruksuz"), ("kulak", "yarali")):
            d._sec(anahtar, deger)
        d.ad.setText("  Pamuk    Şeker  ")
        qapp.processEvents()
        assert d.avatar == ("krem", "yavru", "kor", "kuyruksuz", "yarali") and d.ad_metni() == "Pamuk Şeker"
        assert d.onizleme.ad == "Pamuk Şeker" and d.not_.text()
        d._etkin_yap(d.ozellikler.index("goz"))
        assert d.not_.text() == dil.t("not_kor")         # etkin özelliğin notu görünür
        d._etkin_yap(d.ozellikler.index("yas"))
        assert d.not_.text() == dil.t("not_yavru")
        d.grab()                                         # bütün çizim yolları hatasız çalışır
        d.ad.setText("x" * 60)
        assert len(d.ad_metni()) == ayarlar.AD_UZUNLUK
        d.close()
    dil.ayarla(onceki)


def test_piksel_yazi_tipi(qapp, monkeypatch):
    """Piksel yazı tipi yüklenir, uygulamadaki bütün harfleri içerir ve ekran pikseline tam oturacak boyda verilir."""
    from PySide6.QtCore import QRect
    from PySide6.QtGui import QFontMetrics
    from kedi import halka, magaza
    from kedi.oyuncak import TURLER as OYUNCAKLAR
    assert yazi.aile() == "Tiny5"
    lisans = (yazi.DOSYA.parent / "OFL.txt").read_text("utf8")          # yazı tipi lisansıyla birlikte dağıtılır
    assert lisans.startswith("Copyright") and "Tiny5 Project Authors" in lisans.splitlines()[0]
    assert "SIL OPEN FONT LICENSE Version 1.1" in lisans and "PERMISSION & CONDITIONS" in lisans
    # üç dildeki bütün yazıların ve ok işaretlerinin harfleri yazı tipinde var (yedek yazı tipine düşen harf yok)
    assert yazi.eksikler((KOK / "kedi" / "dil.py").read_text("utf8")) == []
    assert yazi.eksikler("çğıöşüÇĞİÖŞÜ äöüßÄÖÜ ‹ › ← → ↑ ↓ … 0123456789") == []
    assert yazi.eksikler("猫") == ["猫"]                                  # olmayan harfi Qt sistem yazı tipinden tamamlar
    # boy: ekranda her zaman 16 pikselin tam katı (kareler eşit kalır)
    for dpr, kat in ((1., 1), (1.25, 1), (1.5, 2), (1.75, 2), (2., 2), (3., 3)):
        f = yazi.tip(dpr)
        assert yazi.kat(dpr) == kat
        boy = f.pixelSize() if f.pixelSize() > 0 else f.pointSizeF() * qapp.primaryScreen().logicalDotsPerInchY() / 72
        assert abs(boy * dpr - yazi.IZGARA * kat) < 1e-3, (dpr, boy)
        assert not f.bold() and f.styleStrategy() & f.StyleStrategy.NoAntialias
    m = QFontMetrics(yazi.tip(1.))
    assert m.height() == 18 and m.ascent() == 14
    # düzenleyicinin alt notu her dilde iki satıra sığar
    onceki = dil.secili()
    from kedi import avatar
    for kod in dil.DILLER:
        dil.ayarla(kod)
        d = avatar.AvatarPenceresi(("siyah", "yetiskin", "cift", "kuyruklu", "cift"), "", ilk=True)
        d.show()
        qapp.processEvents()
        assert d.width() == 394, (kod, d.width())        # uzun not pencereyi genişletmez
        for anahtar in ("not_yavru", "not_kor", "avatar_aciklama", "avatar_ipucu"):
            r = m.boundingRect(QRect(0, 0, d.not_.width(), 999), Qt.TextWordWrap, dil.t(anahtar))
            assert r.height() <= d.not_.height(), (kod, anahtar)
        d.close()
        # halka menünün ortasına yazılan öge adları iki satıra ve kutunun enine sığar
        kutu = halka.HalkaMenu.orta_kutu(True) if hasattr(halka, "HalkaMenu") else None
        for anahtar in list(magaza.FIYAT) + list(OYUNCAKLAR) + ["avatar", "ayarlar", "oyuncak", "magaza"]:
            if kutu is not None:
                r = m.boundingRect(kutu, Qt.TextWordWrap | Qt.AlignHCenter, dil.t(anahtar))
                assert r.width() <= kutu.width() and r.height() <= kutu.height(), (kod, anahtar, dil.t(anahtar))
    dil.ayarla(onceki)
    # yazı tipi dosyası yoksa uygulama keskin kenarlı sistem yazısıyla çalışmayı sürdürür
    monkeypatch.setattr(yazi, "DOSYA", yazi.DOSYA.parent / "yok.ttf")
    monkeypatch.setattr(yazi, "_aile", False)
    assert yazi.aile() is None and yazi.tip(1.).bold() and yazi.tip(1.).pixelSize() == 13 and yazi.eksikler("abc") == []
