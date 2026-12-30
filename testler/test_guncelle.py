"""Kendiliğinden güncelleme: denetleme, doğrulama, yedekli kurulum, geri alma, sürüm bilgisinin tutarlılığı."""
import hashlib
import io
import json
import sys
import zipfile
from pathlib import Path

import pytest

from kedi import SURUM, guncelle, kurtar

KOK = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(KOK / "araclar"))
import yayinla  # noqa: E402

ESKI = {"kedi/__init__.py": b'SURUM = "1.0.0"\n', "kedi/beyin.py": b"eski beyin\n", "assets/kedi.png": b"\x89PNG eski",
        "assets/eski_cizim.png": b"artik yok", "baslat.bat": b"@echo off\r\n", "requirements.txt": b"PySide6-Essentials>=6.5\n"}
YENI = {"kedi/__init__.py": b'SURUM = "1.1.0"\n', "kedi/beyin.py": b"yeni beyin\n", "assets/kedi.png": b"\x89PNG eski",
        "assets/yazi/font.ttf": b"yeni dosya", "baslat.bat": b"@echo off\r\n", "requirements.txt": b"PySide6-Essentials>=6.5\n"}
KULLANICI = {".venv/Scripts/python.exe": b"sanal ortam", "notlarim.txt": b"kullanicinin dosyasi",
             "assets/benim.png": b"kullanicinin cizimi"}


def bilgi(dosyalar, surum, **ek):
    return dict(surum=surum, notlar={"tr": "not"}, dosyalar={y: hashlib.sha256(v).hexdigest() for y, v in dosyalar.items()}, **ek)


def bilgi_bayt(dosyalar, surum):
    return json.dumps(bilgi(dosyalar, surum)).encode()


def arsiv(dosyalar, surum, bilgi_dosyalari=None, on="pixel-kedi-main/", ekstra=None):
    """GitHub'ın verdiği gibi: tek bir üst klasörün içinde depo."""
    tampon = io.BytesIO()
    with zipfile.ZipFile(tampon, "w") as z:
        for yol, veri in {**dosyalar, **(ekstra or {})}.items():
            z.writestr(on + yol if not yol.startswith("!") else yol[1:], veri)
        z.writestr(on + "surum.json", bilgi_bayt(dosyalar if bilgi_dosyalari is None else bilgi_dosyalari, surum))
    return tampon.getvalue()


def kur(klasor, dosyalar, surum=None, kullanici=None):
    """Kurulu bir uygulama klasörü: sürümün dosyaları ve surum.json; istenirse kullanıcının kendi dosyaları."""
    for yol, veri in {**dosyalar, **(kullanici or {})}.items():
        (klasor / yol).parent.mkdir(parents=True, exist_ok=True)
        (klasor / yol).write_bytes(veri)
    if surum:
        (klasor / "surum.json").write_bytes(bilgi_bayt(dosyalar, surum))
    return klasor


def agac(klasor):
    """Uygulama klasöründeki bütün dosyalar (güncelleyicinin çalışma klasörü dışında)."""
    return {p.relative_to(klasor).as_posix(): p.read_bytes() for p in klasor.rglob("*")
            if p.is_file() and p.relative_to(klasor).parts[0] != kurtar.CALISMA and "__pycache__" not in p.parts}


def sahte_indir(bilgi_verisi, arsiv_verisi, istekler=None):
    def indir(url, en_cok, sure=0):
        if istekler is not None:
            istekler.append(url)
        veri = bilgi_verisi if url == guncelle.BILGI_URL else arsiv_verisi if url == guncelle.ARSIV_URL else None
        if veri is None:
            raise guncelle.GuncellemeHatasi("bulunamadı")
        assert len(veri) <= en_cok
        return veri
    return indir


def test_surum_karsilastirma():
    assert guncelle.surum_sayi("0.13.0") == (0, 13, 0) and guncelle.surum_sayi("2") == (2,)
    for kotu in ("", "a.b", "1..2", "1.-2", "1.2.3.4.5", None, "1.0b1"):
        assert guncelle.surum_sayi(kotu) is None
    assert guncelle.yeni_mi("0.13.1", "0.13.0") and guncelle.yeni_mi("0.14", "0.13.9") and guncelle.yeni_mi("1.0.0", "0.99")
    assert not guncelle.yeni_mi("0.13.0", "0.13.0") and not guncelle.yeni_mi("0.12.9", "0.13.0")
    assert not guncelle.yeni_mi("bozuk", "0.13.0") and guncelle.yeni_mi("0.10.0", "0.9.0")      # sayı olarak karşılaştırılır
    assert guncelle.surum_sayi(SURUM) is not None


def test_bilgi_dogrulama():
    iyi = guncelle.bilgi_coz(bilgi_bayt(YENI, "1.1.0"))
    assert iyi["surum"] == "1.1.0" and set(iyi["dosyalar"]) == set(YENI) and iyi["notlar"] == {"tr": "not"}
    ozet = "a" * 64
    for yol in ("../disari.py", "/etc/passwd", "kedi/../../x", "C:/Windows/x", "kedi\\\\beyin.py", ".venv/Scripts/x",
                ".guncelleme/islem.json", ".git/config", "__pycache__/x.pyc", "surum.json", "", "kedi//x", "kedi/ x",
                "x" * 300):
        with pytest.raises(guncelle.GuncellemeHatasi):
            guncelle.bilgi_coz(json.dumps(dict(surum="1.1.0", dosyalar={yol: ozet})))
    for kotu in (b"\xff\xfe", b"[]", b"{}", json.dumps(dict(surum="x", dosyalar={"a": ozet})).encode(),
                 json.dumps(dict(surum="1.0", dosyalar={})).encode(), json.dumps(dict(surum="1.0", dosyalar={"a": "kisa"})).encode(),
                 json.dumps(dict(surum="1.0", dosyalar={"a": "G" * 64})).encode(), json.dumps(dict(surum="1.0", dosyalar=[1])).encode()):
        with pytest.raises(guncelle.GuncellemeHatasi):
            guncelle.bilgi_coz(kotu)
    assert kurtar.guvenli("kedi/beyin.py") and kurtar.guvenli("assets/yazi/OFL.txt") and not kurtar.guvenli(None)


def test_indirme_yalnizca_izinli_adreslere():
    for url in ("http://raw.githubusercontent.com/x", "https://example.com/surum.json", "file:///etc/passwd",
                "https://raw.githubusercontent.com.kotu.example/x", "ftp://codeload.github.com/x"):
        with pytest.raises(guncelle.GuncellemeHatasi):       # (bağlantı kurulmadan reddedilir)
            guncelle.indir(url, 100)
    assert guncelle.BILGI_URL.startswith(guncelle.IZINLI) and guncelle.ARSIV_URL.startswith(guncelle.IZINLI)
    assert guncelle.BILGI_URL.endswith(f"/{guncelle.SAHIP}/{guncelle.DEPO}/{guncelle.DAL}/surum.json")


def test_denetle(tmp_path):
    kok = kur(tmp_path, ESKI, "1.0.0")
    yeni = sahte_indir(bilgi_bayt(YENI, "1.1.0"), b"")
    assert guncelle.denetle(kok, "1.0.0", yeni)["surum"] == "1.1.0"
    assert guncelle.denetle(kok, "1.1.0", yeni) is None and guncelle.denetle(kok, "2.0.0", yeni) is None
    kurtar.yaz(kok / kurtar.CALISMA / kurtar.ATLA, {"surum": "1.1.0"})        # açılamadığı için geri alınmış sürüm atlanır
    assert guncelle.denetle(kok, "1.0.0", yeni) is None and guncelle.geri_alinan(kok) == "1.1.0"
    assert guncelle.denetle(kok, "1.0.0", sahte_indir(bilgi_bayt(YENI, "1.1.1"), b""))["surum"] == "1.1.1"      # sonraki sürüm denenir
    with pytest.raises(guncelle.GuncellemeHatasi):
        guncelle.denetle(kok, "1.0.0", sahte_indir(b"bozuk", b""))


def test_hazirla_dogrular(tmp_path):
    kok = kur(tmp_path, ESKI, "1.0.0", KULLANICI)
    once = agac(kok)
    b, hazir = guncelle.hazirla(kok, "1.0.0", sahte_indir(b"", arsiv(YENI, "1.1.0")))
    assert b["surum"] == "1.1.0" and agac(hazir) == {**YENI, "surum.json": bilgi_bayt(YENI, "1.1.0")}
    assert agac(kok) == once                             # hazırlık uygulamanın dosyalarına dokunmaz
    kotu = {
        "özeti tutmayan dosya": arsiv({**YENI, "kedi/beyin.py": b"degistirilmis"}, "1.1.0", bilgi_dosyalari=YENI),
        "eksik dosya": arsiv({k: v for k, v in YENI.items() if k != "kedi/beyin.py"}, "1.1.0", bilgi_dosyalari=YENI),
        "yeni olmayan sürüm": arsiv(YENI, "1.0.0"),
        "iki üst klasör": arsiv(YENI, "1.1.0", ekstra={"!baska/x.py": b"x"}),
        "bozuk arşiv": b"zip degil",
    }
    for ad, veri in kotu.items():
        with pytest.raises(guncelle.GuncellemeHatasi):
            guncelle.hazirla(kok, "1.0.0", sahte_indir(b"", veri))
        assert not (kok / kurtar.CALISMA / guncelle.HAZIR).exists(), ad
        assert agac(kok) == once, ad
    # arşivde olup sürüm bilgisinde sayılmayan hiçbir şey yazılmaz (klasör dışına çıkmaya çalışan adlar dahil)
    fazla = arsiv(YENI, "1.1.0", ekstra={"kotu.py": b"sayilmayan", "../../disari.py": b"x", "kedi/gizli.py": b"x"})
    b, hazir = guncelle.hazirla(kok, "1.0.0", sahte_indir(b"", fazla))
    assert set(agac(hazir)) == set(YENI) | {"surum.json"} and not (tmp_path.parent / "disari.py").exists()


def test_uygula_ve_onayla(tmp_path):
    kok = kur(tmp_path, ESKI, "1.0.0", KULLANICI)
    b, hazir = guncelle.hazirla(kok, "1.0.0", sahte_indir(b"", arsiv(YENI, "1.1.0")))
    sonuc = guncelle.uygula(b, hazir, kok)
    assert sonuc == dict(degisen=2, eklenen=1, silinen=1)
    # yeni sürümün dosyaları yerinde; kullanıcının dosyaları ve sanal ortam olduğu gibi; eski sürümün artığı silindi
    assert agac(kok) == {**YENI, **KULLANICI, "surum.json": bilgi_bayt(YENI, "1.1.0")}
    c = kok / kurtar.CALISMA
    assert kurtar.oku(c / kurtar.DENEME) == dict(yeni="1.1.0", deneme=0)
    islem = kurtar.oku(c / kurtar.ISLEM)
    assert islem["onceki"] == "1.0.0" and islem["yeni"] == "1.1.0" and islem["eklenen"] == ["assets/yazi/font.ttf"]
    assert set(islem["yedek"]) == {"kedi/__init__.py", "kedi/beyin.py", "assets/eski_cizim.png", "surum.json"}
    assert not (c / guncelle.HAZIR).exists() and not list(kok.rglob("*.yeni"))
    # yeni sürüm açıldı: ilk açılışta sayaç artar, sorunsuz çalışınca onaylanır ve yedekler silinir
    assert kurtar.baslangic(kok) is None and kurtar.oku(c / kurtar.DENEME)["deneme"] == 1
    assert set(guncelle.degisenler(kok)) == {"kedi/__init__.py", "kedi/beyin.py", "assets/eski_cizim.png", "surum.json"}
    assert guncelle.onayla(kok) == "1.1.0" and guncelle.onayla(kok) is None
    assert not (c / kurtar.YEDEK).exists() and not (c / kurtar.ISLEM).exists() and not (c / kurtar.DENEME).exists()
    assert guncelle.degisenler(kok) == []
    assert kurtar.baslangic(kok) is None and agac(kok) == {**YENI, **KULLANICI, "surum.json": bilgi_bayt(YENI, "1.1.0")}


def test_acilmayan_surum_geri_alinir(tmp_path):
    """Yeni sürüm açılıp kendini onaylayamazsa bir sonraki açılışta eski sürüm geri gelir ve o sürüm atlanır."""
    import pixel_kedi
    kok = kur(tmp_path, ESKI, "1.0.0", KULLANICI)
    (kok / "kedi" / "kurtar.py").write_bytes((KOK / "kedi" / "kurtar.py").read_bytes())      # başlatıcı bunu tek başına yükler
    once = agac(kok)
    yeni = {**YENI, "kedi/kurtar.py": (KOK / "kedi" / "kurtar.py").read_bytes(), "kedi/__init__.py": b"bu dosya bozuk (((\n"}
    b, hazir = guncelle.hazirla(kok, "1.0.0", sahte_indir(b"", arsiv(yeni, "1.1.0")))
    guncelle.uygula(b, hazir, kok)
    assert agac(kok) != once
    assert pixel_kedi.kurtar(str(kok)) is None           # ilk açılış: yeni sürüm denenir (ve açılamaz)
    assert pixel_kedi.kurtar(str(kok)) == "1.1.0"        # ikinci açılış: geri alınır
    assert agac(kok) == once
    assert not (kok / kurtar.CALISMA / kurtar.ISLEM).exists() and not (kok / kurtar.CALISMA / kurtar.YEDEK).exists()
    assert guncelle.denetle(kok, "1.0.0", sahte_indir(bilgi_bayt(yeni, "1.1.0"), b"")) is None       # aynı sürüm yeniden kurulmaz
    assert pixel_kedi.kurtar(str(kok)) is None and agac(kok) == once
    assert pixel_kedi.kurtar(str(tmp_path / "yok")) is None                   # başlatıcı hiçbir durumda hata vermez


def test_yarim_kalan_kurulum_geri_alinir(tmp_path, monkeypatch):
    kok = kur(tmp_path, ESKI, "1.0.0", KULLANICI)
    once = agac(kok)
    asil = guncelle._yerlestir
    sayac = []

    def bozuk(kaynak, hedef):
        sayac.append(1)
        if len(sayac) == 2:
            raise PermissionError("dosya açık")
        asil(kaynak, hedef)

    monkeypatch.setattr(guncelle, "_yerlestir", bozuk)
    b, hazir = guncelle.hazirla(kok, "1.0.0", sahte_indir(b"", arsiv(YENI, "1.1.0")))
    with pytest.raises(guncelle.GuncellemeHatasi):       # bir dosya yerine konamadı: her şey geri alınır
        guncelle.uygula(b, hazir, kok)
    assert agac(kok) == once and guncelle.geri_alinan(kok) is None            # geçici engel: sürüm atlanmaz
    assert not (kok / kurtar.CALISMA / kurtar.ISLEM).exists()
    # elektrik kesintisi: dosyaların bir kısmı değişmiş, kurulum bitmemiş (deneme kaydı yok)
    monkeypatch.setattr(guncelle, "_yerlestir", asil)
    b, hazir = guncelle.hazirla(kok, "1.0.0", sahte_indir(b"", arsiv(YENI, "1.1.0")))
    guncelle.uygula(b, hazir, kok)
    (kok / kurtar.CALISMA / kurtar.DENEME).unlink()
    assert kurtar.baslangic(kok) == "1.1.0" and agac(kok) == once


def test_kitaplik_kurulumu(tmp_path):
    kok = kur(tmp_path, ESKI, "1.0.0")
    cagri = []
    b, hazir = guncelle.indir_ve_hazirla(kok, "1.0.0", sahte_indir(b"", arsiv(YENI, "1.1.0")), cagri.append)
    assert cagri == [] and not guncelle.kitaplik_gerekli(b, kok)       # requirements.txt aynı: kurulum yok
    yeni = {**YENI, "requirements.txt": b"PySide6-Essentials>=6.5\nbaska-kitaplik\n"}
    b, hazir = guncelle.indir_ve_hazirla(kok, "1.0.0", sahte_indir(b"", arsiv(yeni, "1.1.0")), cagri.append)
    assert cagri == [hazir / "requirements.txt"] and cagri[0].read_bytes() == yeni["requirements.txt"]

    def kurulamaz(_):
        raise guncelle.GuncellemeHatasi("kitaplıklar kurulamadı")

    once = agac(kok)
    with pytest.raises(guncelle.GuncellemeHatasi):       # kitaplık kurulamazsa güncelleme yapılmaz
        guncelle.indir_ve_hazirla(kok, "1.0.0", sahte_indir(b"", arsiv(yeni, "1.1.0")), kurulamaz)
    assert agac(kok) == once and not (kok / kurtar.CALISMA / guncelle.HAZIR).exists()


def test_surum_bilgisi_agacla_tutarli():
    """Depodaki surum.json her dosyayı doğru özetle sayar; sürüm numarası uygulamanınkiyle aynıdır.
    (Tutmuyorsa: python araclar/yayinla.py)"""
    assert yayinla.tutarsizliklar(KOK) == []
    b = guncelle.bilgi_coz((KOK / "surum.json").read_bytes())
    assert b["surum"] == SURUM == yayinla.surum(KOK) and set(b["notlar"]) == {"tr", "en", "de"}
    for gerekli in ("pixel_kedi.py", "baslat.bat", "kedi/guncelle.py", "kedi/kurtar.py", "kedi/uygulama.py",
                    "assets/efektler.png", "assets/yazi/Tiny5-Regular.ttf", "assets/yazi/OFL.txt", "requirements.txt"):
        assert gerekli in b["dosyalar"], gerekli
    assert not any(y.startswith((".venv/", ".guncelleme/")) or "__pycache__" in y or y.endswith(".pyc") for y in b["dosyalar"])


# ---------------------------------------------------------------- uygulamayla birlikte
@pytest.fixture
def uygulama(tmp_path, monkeypatch):
    """Sanal ekranda gerçek uygulama; güncelleyici geçici bir klasörde kurulu eski bir sürümü görür.
    Ağa çıkılmaz: indirme işlevi sahtesiyle değiştirilir; yeniden başlatma yalnızca kaydedilir."""
    import os
    os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
    from PySide6.QtWidgets import QApplication
    from kedi import ayarlar, uygulama as U
    qapp = QApplication.instance() or QApplication([])
    ev = tmp_path / "ev"
    monkeypatch.setattr(ayarlar, "klasor", lambda: ev)
    monkeypatch.setattr(ayarlar, "_dosya", lambda: ev / "ayar.json")
    kok = kur(tmp_path / "kurulu", ESKI, "1.0.0", KULLANICI)
    monkeypatch.setattr(guncelle, "KOK", kok)
    monkeypatch.setattr(guncelle, "SURUM", "1.0.0")
    monkeypatch.setattr(guncelle, "KURULABILIR", True)
    olay = dict(yeniden=0, mesaj=[], istek=[])
    monkeypatch.setattr(U.Uygulama, "yeniden_baslat", lambda self: olay.__setitem__("yeniden", olay["yeniden"] + 1))
    monkeypatch.setattr(U.Uygulama, "_mesaj", lambda self, metin, soru=False: olay["mesaj"].append(metin))
    ev.mkdir()
    (ev / "ayar.json").write_text(json.dumps({"avatar_secildi": True, "dil": "tr"}), "utf8")
    u = U.Uygulama(qapp)
    yield u, kok, olay, monkeypatch, qapp
    u._bitir()


def _isle(u, qapp, kosul, sure=6.):
    import time
    bitis = time.time() + sure
    while time.time() < bitis:
        u.adim()
        qapp.processEvents()
        if kosul():
            return True
        time.sleep(.005)
    return False


def test_uygulama_kendiliginden_gunceller(uygulama):
    u, kok, olay, monkeypatch, qapp = uygulama
    assert u.ayar["guncelleme"] == "sor"                 # varsayılan: önce sor
    u.ayarla("guncelleme", "otomatik")
    monkeypatch.setattr(guncelle, "indir", sahte_indir(bilgi_bayt(YENI, "1.1.0"), arsiv(YENI, "1.1.0"), olay["istek"]))
    u.gun["sonraki"] = 0.                                # denetim zamanı geldi
    assert _isle(u, qapp, lambda: olay["yeniden"] == 1), u.gun["durum"]
    # denetledi, indirdi, kediler gittikten sonra kurdu ve yeniden başlatmayı istedi
    assert olay["istek"] == [guncelle.BILGI_URL, guncelle.ARSIV_URL]
    assert agac(kok) == {**YENI, **KULLANICI, "surum.json": bilgi_bayt(YENI, "1.1.0")}
    assert kurtar.oku(kok / kurtar.CALISMA / kurtar.DENEME) == dict(yeni="1.1.0", deneme=0)
    assert all(k.bitti for k in u.kediler) and olay["mesaj"] == []
    # yeni sürüm açılınca kurulumu onaylar
    kurtar.baslangic(kok)
    u._guncelleme_onayla()
    assert not (kok / kurtar.CALISMA / kurtar.ISLEM).exists()


def test_uygulama_once_sorar(uygulama):
    from kedi import guncelle_pencere
    u, kok, olay, monkeypatch, qapp = uygulama
    once = agac(kok)
    monkeypatch.setattr(guncelle, "indir", sahte_indir(bilgi_bayt(YENI, "1.1.0"), arsiv(YENI, "1.1.0"), olay["istek"]))
    yanitlar, pencereler = [0], []

    def sahte_exec(self):
        pencereler.append((self.kur.text(), self.sonra.text(), self.onay.text(), self.kurulabilir))
        self.grab()                                      # çizim yolları hatasız çalışır
        self.onay.setChecked(yanitlar[0] == 2)
        return 1 if yanitlar[0] else 0

    monkeypatch.setattr(guncelle_pencere.GuncellemePenceresi, "exec", sahte_exec)
    u.gun["sonraki"] = 0.
    assert _isle(u, qapp, lambda: len(pencereler) == 1), u.gun["durum"]
    assert pencereler[0] == ("Kur", "Sonra", "Bundan sonra sormadan kur", True)
    # "Sonra": hiçbir şey indirilmez, kurulmaz; aynı çalışmada bir daha sorulmaz
    assert olay["istek"] == [guncelle.BILGI_URL] and agac(kok) == once and olay["yeniden"] == 0
    u.gun["sonraki"] = 0.
    assert not _isle(u, qapp, lambda: len(pencereler) > 1, 1.2) and u.gun["bilgi"]["surum"] == "1.1.0"
    # menüden "yeni sürümü kur": bu kez "Kur" ve "bundan sonra sormadan kur"
    yanitlar[0] = 2
    u.guncelleme_sor()
    assert _isle(u, qapp, lambda: olay["yeniden"] == 1), u.gun["durum"]
    assert u.ayar["guncelleme"] == "otomatik" and agac(kok) == {**YENI, **KULLANICI, "surum.json": bilgi_bayt(YENI, "1.1.0")}


def test_uygulama_kapaliyken_aga_cikmaz(uygulama):
    u, kok, olay, monkeypatch, qapp = uygulama
    once = agac(kok)
    u.ayarla("guncelleme", "kapali")
    monkeypatch.setattr(guncelle, "indir", sahte_indir(bilgi_bayt(YENI, "1.1.0"), arsiv(YENI, "1.1.0"), olay["istek"]))
    u.gun["sonraki"] = 0.
    assert not _isle(u, qapp, lambda: bool(olay["istek"]), 1.) and agac(kok) == once
    # elle denetleme kapalıyken de çalışır ve sonucu bildirir: güncelse, ağ yoksa
    monkeypatch.setattr(guncelle, "indir", sahte_indir(bilgi_bayt(ESKI, "1.0.0"), b"", olay["istek"]))
    u.guncelleme_denetle(elle=True)
    assert _isle(u, qapp, lambda: len(olay["mesaj"]) == 1) and "güncel" in olay["mesaj"][0]

    def ag_yok(url, en_cok, sure=0):
        raise guncelle.GuncellemeHatasi("indirilemedi: ağ yok")

    monkeypatch.setattr(guncelle, "indir", ag_yok)
    u.guncelleme_denetle(elle=True)
    assert _isle(u, qapp, lambda: len(olay["mesaj"]) == 2) and "ağ yok" in olay["mesaj"][1]
    u.ayarla("guncelleme", "otomatik")                   # kendiliğinden denetimde ağ hatası sessizce geçilir
    u.gun["sonraki"] = 0.
    assert _isle(u, qapp, lambda: u.gun["durum"].startswith("hata"), 3.) and len(olay["mesaj"]) == 2
    assert agac(kok) == once and olay["yeniden"] == 0


def test_uygulama_bozuk_arsivi_kurmaz(uygulama):
    u, kok, olay, monkeypatch, qapp = uygulama
    once = agac(kok)
    u.ayarla("guncelleme", "otomatik")
    bozuk = arsiv({**YENI, "kedi/beyin.py": b"araya giren biri degistirdi"}, "1.1.0", bilgi_dosyalari=YENI)
    monkeypatch.setattr(guncelle, "indir", sahte_indir(bilgi_bayt(YENI, "1.1.0"), bozuk, olay["istek"]))
    u.gun["sonraki"] = 0.
    assert _isle(u, qapp, lambda: u.gun["durum"].startswith("hata"), 4.), u.gun["durum"]
    assert "özet tutmuyor" in u.gun["durum"] and agac(kok) == once and olay["yeniden"] == 0
    assert not any(k.bitti for k in u.kediler)           # kedi yerinde: hiçbir şey olmadı


def test_exe_kendini_kurmaz(uygulama):
    from kedi import guncelle_pencere
    u, kok, olay, monkeypatch, qapp = uygulama
    once = agac(kok)
    monkeypatch.setattr(guncelle, "KURULABILIR", False)
    u.ayarla("guncelleme", "otomatik")
    monkeypatch.setattr(guncelle, "indir", sahte_indir(bilgi_bayt(YENI, "1.1.0"), arsiv(YENI, "1.1.0"), olay["istek"]))
    gorulen = []
    monkeypatch.setattr(guncelle_pencere.GuncellemePenceresi, "exec",
                        lambda self: gorulen.append((self.kur.text(), self.kurulabilir)) or 0)
    u.gun["sonraki"] = 0.
    assert _isle(u, qapp, lambda: len(gorulen) == 1), u.gun["durum"]
    assert gorulen == [("Sayfayı aç", False)]            # yalnızca bildirir
    assert olay["istek"] == [guncelle.BILGI_URL] and agac(kok) == once and olay["yeniden"] == 0


def test_kurulum_bicimi_ve_yeniden_kurulum(uygulama, tmp_path):
    """Kurulum programıyla gelen Python'da pip yoktur: yeni sürüm başka kitaplık isterse kendiliğinden kurulmaz,
    yeni kurulum programının sayfası önerilir."""
    import importlib.util
    from PySide6.QtGui import QDesktopServices
    from kedi import guncelle_pencere
    u, kok, olay, monkeypatch, qapp = uygulama
    assert guncelle.kurulum_bicimi() == "kaynak"
    (kok / "runtime").mkdir()
    (kok / "runtime" / "pythonw.exe").write_bytes(b"gomulu python")
    assert guncelle.kurulum_bicimi() == "kurulum"
    monkeypatch.setattr(guncelle.sys, "frozen", True, raising=False)
    assert guncelle.kurulum_bicimi() == "exe"
    monkeypatch.delattr(guncelle.sys, "frozen")
    asil = importlib.util.find_spec
    monkeypatch.setattr(importlib.util, "find_spec", lambda ad, *a: None if ad == "pip" else asil(ad, *a))
    with pytest.raises(guncelle.YenidenKurulumGerekli):
        guncelle.kitaplik_kur(kok / "requirements.txt")
    # uygulamada: kitaplık isteyen sürüm kurulmaz; pencere yalnızca indirme sayfasını önerir
    once = agac(kok)
    yeni = {**YENI, "requirements.txt": b"PySide6-Essentials>=6.5\nbaska-kitaplik\n"}
    u.ayarla("guncelleme", "otomatik")
    monkeypatch.setattr(guncelle, "indir", sahte_indir(bilgi_bayt(yeni, "1.1.0"), arsiv(yeni, "1.1.0"), olay["istek"]))
    gorulen, acilan = [], []
    monkeypatch.setattr(guncelle_pencere.GuncellemePenceresi, "exec",
                        lambda self: gorulen.append((self.kur.text(), self.kurulabilir)) or 1)
    monkeypatch.setattr(QDesktopServices, "openUrl", lambda url: acilan.append(url.toString()) or True)
    u.gun["sonraki"] = 0.
    assert _isle(u, qapp, lambda: len(acilan) == 1), u.gun["durum"]
    assert gorulen == [("Sayfayı aç", False)] and acilan == [guncelle.INDIRME_URL]
    assert guncelle.INDIRME_URL == "https://github.com/Venfurtina/pixel-kedi/releases/latest"
    assert agac(kok) == once and olay["yeniden"] == 0 and "yeniden kurulum" in u.gun["durum"]
    u.gun["sonraki"] = 0.                                # aynı çalışmada bir daha sorulmaz
    assert not _isle(u, qapp, lambda: len(gorulen) > 1, 1.5)


def test_simge_degisince_kisayollar_yenilenir(uygulama):
    from kedi import acilis
    u, kok, olay, monkeypatch, qapp = uygulama
    cagri = []
    monkeypatch.setattr(acilis, "simgeleri_yenile", lambda: cagri.append(1) or True)
    assert acilis.destekli() or acilis.__dict__["simgeleri_yenile"]() is True        # (sahtesi çağrılabiliyor)
    cagri.clear()
    u.ayarla("guncelleme", "otomatik")
    for surum, yeni in (("1.1.0", YENI), ("1.2.0", {**YENI, "assets/kedi.ico": b"yeni simge"}),
                        ("1.3.0", {**YENI, "assets/kedi.ico": b"daha da yeni simge"})):
        b, hazir = guncelle.hazirla(kok, "1.0.0", sahte_indir(b"", arsiv(yeni, surum)))
        guncelle.uygula(b, hazir, kok)
        kurtar.baslangic(kok)
        u._guncelleme_onayla()
        # 1.1.0: simge yok, 1.2.0: simge yeni eklendi (kısayol önceden yoktu), 1.3.0: simge değişti
        assert len(cagri) == (1 if surum == "1.3.0" else 0), (surum, cagri)


def test_pencere_kapaninca_kedi_donmaz(uygulama):
    """Gerçek güncelleme penceresi açılıp kapanır (sahtesi değil): pencere açıkken kedinin döngüsü çalışır,
    kapandıktan sonra ekran nesnesi geçerli kalır ve kedi adım atmayı sürdürür; "Kur" güncellemeyi kurar.
    (PySide6'da pencerenin screen() çağrısı ekran nesnesini pencereye bağlıyor, pencere silinince kedi donuyordu.)"""
    from shiboken6 import isValid
    from kedi import uygulama as U
    u, kok, olay, monkeypatch, qapp = uygulama
    once = agac(kok)
    monkeypatch.setattr(U, "DENEME_YANIT_MS", 1400)      # pencere bu kadar açık kalır (yoklama yarım saniyede bir)
    monkeypatch.setattr(guncelle, "indir", sahte_indir(bilgi_bayt(YENI, "1.1.0"), arsiv(YENI, "1.1.0"), olay["istek"]))
    ekran = qapp.primaryScreen()
    acikken = []
    asil = u._yokla

    def yokla(simdi):                                    # pencere açıkken kedinin döngüsü dönüyor mu
        if u._soru_acik:
            acikken.append(simdi)
        return asil(simdi)

    monkeypatch.setattr(u, "_yokla", yokla)
    # 1) "Sonra": pencere kapanır, hiçbir şey kurulmaz, kedi yaşamaya devam eder
    u._deneme["yanit"] = "sonra"
    u.gun["sonraki"] = 0.
    assert _isle(u, qapp, lambda: u.gun["soruldu"] and not u._soru_acik and u.gun["bilgi"] is not None and olay["istek"]
                 and not qapp.activeModalWidget() and len(acikken) >= 2, 8.), (u.gun["durum"], len(acikken))
    assert isValid(ekran) and isValid(u.ekran) and ekran.geometry().width() > 0
    for _ in range(40):                                  # kedi adım atmayı sürdürür: hata yok
        u.adim()
    assert agac(kok) == once and olay["yeniden"] == 0 and not any(k.bitti for k in u.kediler)
    # 2) "Kur": bu kez güncelleme indirilir, kedi gider, dosyalar değişir, yeniden başlatma istenir
    u._deneme["yanit"] = "kur"
    u.guncelleme_denetle(elle=True)
    assert _isle(u, qapp, lambda: olay["yeniden"] == 1, 8.), u.gun["durum"]
    assert isValid(u.ekran) and agac(kok) == {**YENI, **KULLANICI, "surum.json": bilgi_bayt(YENI, "1.1.0")}


def test_pencereler_ekran_nesnesini_baglamaz():
    """Hiçbir pencere kendi screen() işlevini çağırmaz (ekran nesnesi pencereyle birlikte geçersiz olur)."""
    import re
    for dosya in sorted((KOK / "kedi").glob("*.py")):
        if dosya.name == "pencereler.py":                # (oradaki screen() X11 kitaplığınındır, Qt'nin değil)
            continue
        for no, satir in enumerate(dosya.read_text("utf8").splitlines(), 1):
            kod = satir.split("#", 1)[0]
            assert not re.search(r"\\.screen\\(\\)", kod), f"{dosya.name}:{no}: {satir.strip()}"


def test_ad_etiketi_dakikada_bir_gorunur(uygulama):
    """Kedinin adı her dakika 10 saniye kendiliğinden görünür; etiketin zemini yarı saydamdır."""
    import time
    from kedi import pencere, piksel
    u, kok, olay, monkeypatch, qapp = uygulama
    assert (pencere.AD_ARASI, pencere.AD_GORUNME) == (60., 10.) and pencere.AD_SURESI < pencere.AD_GORUNME
    assert 130 <= piksel.AD_ZEMIN.alpha() <= 200         # eskisi (235) neredeyse opaktı
    kw = u.kw
    u.ana.yaz("ad", "Zeytin")
    for _ in range(300):                                 # kedi belirene kadar
        u.adim()
        if not u.kedi.gorunmez:
            break
    assert not u.kedi.gorunmez
    kw._ad_bitis, kw._ad_sonraki = 0., time.perf_counter() + 30.
    kw.guncelle()
    assert kw._ad_kutu is None                           # sırası gelmeden görünmez
    kw._ad_sonraki = 0.                                  # sırası geldi
    kw.guncelle()
    simdi = time.perf_counter()
    assert kw._ad_kutu is not None and kw._ad_metin == "Zeytin"
    assert 9. < kw._ad_bitis - simdi <= 10. and 59. < kw._ad_sonraki - simdi <= 60.
    kw.ad_goster()                                       # fareyle üstüne gelmek süreyi kısaltmaz
    assert kw._ad_bitis - time.perf_counter() > 9.
    kw.grab()                                            # çizim yolu hatasız
    kw._ad_bitis = 0.                                    # süresi doldu: bir sonraki dakikaya kadar görünmez
    kw.guncelle()
    assert kw._ad_kutu is None and kw._ad_sonraki - time.perf_counter() > 59.
    kw.ad_goster()                                       # fareyle üstüne gelince yine kısa süre görünür
    kw.guncelle()
    assert kw._ad_kutu is not None and kw._ad_bitis - time.perf_counter() < 3.
    u.ana.yaz("ad", "")                                  # adı olmayan kedide etiket yok
    kw._ad_sonraki = 0.
    kw.guncelle()
    assert kw._ad_kutu is None
