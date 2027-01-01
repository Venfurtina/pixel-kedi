"""Kendiliğinden güncelleme: denetleme, doğrulama, yedekli kurulum, geri alma, sürüm bilgisinin tutarlılığı."""
import os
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


def olu_pid():
    """Artık çalışmayan bir sürecin numarası."""
    import subprocess
    import sys
    p = subprocess.Popen([sys.executable, "-c", "pass"])
    p.wait()
    return p.pid


def deneyen_kapandi(kok):
    """Yeni sürümü deneyen kopya (bu test süreci) kapanmış gibi yapar: deneme kaydına ölü bir süreç numarası yazar."""
    yol = kok / kurtar.CALISMA / kurtar.DENEME
    deneme = kurtar.oku(yol)
    assert deneme["deneme"] == 1 and deneme["pid"] == os.getpid()
    kurtar.yaz(yol, {**deneme, "pid": olu_pid()})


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
    deneyen_kapandi(kok)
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


def sahte_pencere(monkeypatch, gorulen, yanit, kayit=lambda p: (p.kur.text(), p.kurulabilir)):
    """Güncelleme penceresi ekrana gelmez: içeriği kaydedilir ve hemen yanıtlanır.
    yanit(): 0 sonra / kapat, 1 kur, 2 kur + "bundan sonra sormadan kur"."""
    from kedi import guncelle_pencere

    def goster(self):
        gorulen.append(kayit(self))
        self.grab()                                      # çizim yolları hatasız çalışır
        y = yanit()
        self.onay.setChecked(y == 2)
        self.done(1 if y else 0)

    monkeypatch.setattr(guncelle_pencere.GuncellemePenceresi, "show", goster)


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
    sahte_pencere(monkeypatch, pencereler, lambda: yanitlar[0],
                  lambda p: (p.kur.text(), p.sonra.text(), p.onay.text(), p.kurulabilir))
    assert not hasattr(guncelle_pencere.GuncellemePenceresi, "__enter__")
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
    sahte_pencere(monkeypatch, gorulen, lambda: 0)
    assert guncelle_pencere.EN > 0
    u.gun["sonraki"] = 0.
    assert _isle(u, qapp, lambda: len(gorulen) == 1), u.gun["durum"]
    assert gorulen == [("Sayfayı aç", False)]            # yalnızca bildirir
    assert olay["istek"] == [guncelle.BILGI_URL] and agac(kok) == once and olay["yeniden"] == 0


def test_kurulum_bicimi_ve_yeniden_kurulum(uygulama, tmp_path):
    """Kurulum programıyla gelen Python'da pip yoktur: yeni sürüm başka kitaplık isterse kendiliğinden kurulmaz,
    yeni kurulum programının sayfası önerilir."""
    import importlib.util
    from kedi import guncelle_pencere, uygulama as U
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
    sahte_pencere(monkeypatch, gorulen, lambda: 1)
    assert guncelle_pencere.EN > 0
    monkeypatch.setattr(U, "tarayicida_ac", acilan.append)
    u.gun["sonraki"] = 0.
    assert _isle(u, qapp, lambda: len(acilan) == 1), u.gun["durum"]
    assert gorulen == [("İndir", False)] and acilan == [guncelle.KURULUM_URL]     # kurulu kedi: kurulum programının kendisi
    assert guncelle.INDIRME_URL == "https://github.com/Venfurtina/pixel-kedi/releases/latest"
    assert guncelle.KURULUM_URL == guncelle.INDIRME_URL + "/download/PixelKedi-Kurulum.exe"
    assert agac(kok) == once and olay["yeniden"] == 0 and "yeniden kurulum" in u.gun["durum"]
    u.gun["sonraki"] = 0.                                # aynı çalışmada bir daha sorulmaz
    assert not _isle(u, qapp, lambda: len(gorulen) > 1, 1.5)


def test_kurulu_kedi_kendi_dosyalarini_degistirmez(uygulama):
    """Kurulum programıyla kurulan kedi varsayılan kipte ("önce sor") yeni sürümü yalnızca haber verir ve kurulum
    programını indirtir: arşiv indirmez, kendi dosyalarını değiştirmez, kendini yeniden başlatmaz. (Bir programın
    internetten kod indirip kendi dosyalarını değiştirmesini davranışa bakan antivirüsler engelleyebiliyor.)
    "Kendiliğinden kur" kipi bilerek seçilirse dosya düzeyinde güncelleme yine yapılır."""
    import threading
    from kedi import uygulama as U
    u, kok, olay, monkeypatch, qapp = uygulama
    assert guncelle.kurulum_bicimi() == "kaynak"         # ZIP'ten çalışan kopya: her kipte kendini kurar
    assert [guncelle.kendi_kurar(k) for k in guncelle.KIPLER] == [True, True, True]
    assert guncelle.indirme_adresi() == guncelle.INDIRME_URL
    (kok / "runtime").mkdir()
    (kok / "runtime" / "pythonw.exe").write_bytes(b"gomulu python")
    assert guncelle.kurulum_bicimi() == "kurulum"        # kurulu kedi: yalnızca "kendiliğinden kur" kipinde
    assert [guncelle.kendi_kurar(k) for k in ("otomatik", "sor", "kapali")] == [True, False, False]
    assert guncelle.indirme_adresi() == guncelle.KURULUM_URL
    once = agac(kok)
    monkeypatch.setattr(guncelle, "indir", sahte_indir(bilgi_bayt(YENI, "1.1.0"), arsiv(YENI, "1.1.0"), olay["istek"]))
    gorulen, acilan, yanit = [], [], [0]
    sahte_pencere(monkeypatch, gorulen, lambda: yanit[0],
                  lambda p: (p.kur.text(), p.sonra.text(), p.kurulabilir, p.kurulumla, p.onay.isVisibleTo(p), p.adres))
    # tarayıcı arayüzün iş parçacığından başlatılmaz (başlatma uzun sürerse kedi donmasın)
    monkeypatch.setattr(U, "tarayicida_ac", lambda adres: acilan.append((adres, threading.current_thread().name)))
    assert u.ayar["guncelleme"] == "sor"
    u.gun["sonraki"] = 0.
    assert _isle(u, qapp, lambda: len(gorulen) == 1), u.gun["durum"]
    # pencere: İndir / Sonra; "bundan sonra sormadan kur" kutusu yok
    assert gorulen[0] == ("İndir", "Sonra", False, True, False, guncelle.KURULUM_URL)
    assert acilan == [] and olay["istek"] == [guncelle.BILGI_URL]                 # "Sonra": hiçbir şey olmaz
    yanit[0] = 1                                         # menüden yeniden: bu kez "İndir"
    u.guncelleme_sor()
    assert _isle(u, qapp, lambda: len(acilan) == 1), u.gun["durum"]
    assert acilan == [(guncelle.KURULUM_URL, "tarayici")]         # tarayıcıda kurulum programı açıldı (ayrı iş parçacığında)
    assert not _isle(u, qapp, lambda: olay["yeniden"] > 0 or len(olay["istek"]) > 1, 1.5)
    assert olay["istek"] == [guncelle.BILGI_URL]         # arşiv indirilmedi
    assert agac(kok) == once and not (kok / kurtar.CALISMA).exists()              # hiçbir dosyaya dokunulmadı
    assert not u._cikiyor and not u._kuruluyor and not any(k.bitti for k in u.kediler)
    assert u._durum_kutusu is None                       # "indiriliyor / kuruluyor" kutusu da çıkmadı
    # deneme düzeneği: adres tarayıcı yerine dosyaya yazılabilir (derleme makinesindeki deneme bunu kullanır)
    u._deneme["adres"] = str(kok.parent / "adres.txt")
    u._adres_ac("https://ornek.invalid/x")
    assert (kok.parent / "adres.txt").read_text("utf8") == "https://ornek.invalid/x" and len(acilan) == 1
    u._deneme["adres"] = ""
    # "kendiliğinden kur" kurulu kedide ancak uyarı okunup onaylanınca açılır (fixture'daki _mesaj "hayır" der)
    u.guncelleme_kipi("otomatik")
    assert u.ayar["guncelleme"] == "sor" and len(olay["mesaj"]) == 1 and "antivirüs" in olay["mesaj"][0]
    monkeypatch.setattr(U.Uygulama, "_mesaj", lambda self, metin, soru=False: True)           # bu kez "evet"
    u.guncelleme_kipi("otomatik")
    assert u.ayar["guncelleme"] == "otomatik" and u.ayar["kendi_kur_onay"] is True
    u.guncelleme_kipi("sor")
    u.guncelleme_kipi("otomatik")                        # bir kez onaylandı: yeniden sorulmaz
    assert u.ayar["guncelleme"] == "otomatik"
    # önceki sürümlerden onaysız kalmış "kendiliğinden kur" seçimi, kurulu kedide açılışta "önce sor"a döner
    from kedi import ayarlar
    for onay, beklenen in ((False, "sor"), (True, "otomatik")):
        ayarlar.kaydet({**u.ayar, "guncelleme": "otomatik", "kendi_kur_onay": onay})
        u2 = U.Uygulama(qapp)
        assert u2.ayar["guncelleme"] == beklenen
        u2._bitir()
    ayarlar.kaydet(u.ayar)
    # bilerek "kendiliğinden kur" seçilince dosya düzeyinde güncelleme yapılır
    u.gun["sonraki"] = 0.
    assert _isle(u, qapp, lambda: olay["yeniden"] == 1, 8.), u.gun["durum"]
    assert guncelle.ARSIV_URL in olay["istek"]
    beklenen = {**YENI, **KULLANICI, "surum.json": bilgi_bayt(YENI, "1.1.0"), "runtime/pythonw.exe": b"gomulu python"}
    assert agac(kok) == beklenen


def test_simge_degisince_kisayollar_yenilenir(uygulama):
    from kedi import acilis
    u, kok, olay, monkeypatch, qapp = uygulama
    cagri = []
    monkeypatch.setattr(acilis, "simgeleri_yenile", lambda: cagri.append(1) or True)
    assert acilis.destekli() or acilis.__dict__["simgeleri_yenile"]() is True        # (sahtesi çağrılabiliyor)
    cagri.clear()
    u.ayarla("guncelleme", "otomatik")
    u._saglam_adim = 99                                  # (ana döngü sağlıklı dönüyor sayılır)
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
        if u._soru_acik:                                 # pencere kipsiz: uygulamanın geri kalanını kilitlemez
            acikken.append((u._soru.isVisible(), u._soru.isModal(), qapp.activeModalWidget() is None))
        return asil(simdi)

    monkeypatch.setattr(u, "_yokla", yokla)
    # 1) "Sonra": pencere kapanır, hiçbir şey kurulmaz, kedi yaşamaya devam eder
    u._deneme["yanit"] = "sonra"
    u.gun["sonraki"] = 0.
    assert _isle(u, qapp, lambda: u.gun["soruldu"] and not u._soru_acik and u.gun["bilgi"] is not None and olay["istek"]
                 and u._soru is None and len(acikken) >= 2, 8.), (u.gun["durum"], len(acikken))
    assert set(acikken) == {(True, False, True)}
    assert u._durum_kutusu is None                       # "Sonra": bilgi kutusu hiç açılmadı
    assert isValid(ekran) and isValid(u.ekran) and ekran.geometry().width() > 0
    for _ in range(40):                                  # kedi adım atmayı sürdürür: hata yok
        u.adim()
    assert agac(kok) == once and olay["yeniden"] == 0 and not any(k.bitti for k in u.kediler)
    # 2) "Kur": bu kez güncelleme indirilir, kedi gider, dosyalar değişir, yeniden başlatma istenir
    u._deneme["yanit"] = "kur"
    kutu = []
    asil_adim = u._guncelleme_adim

    def izle():                                          # "Kur"dan sonra ekranda ne yazıyor, kurulurken ne görünüyor
        if u._durum_kutusu is not None and u._durum_kutusu.isVisible():
            kayit = (u._durum_kutusu._metin, u._kuruluyor, any(w.isVisible() for w in u._pencereler()))
            if kayit not in kutu:
                kutu.append(kayit)
        asil_adim()

    monkeypatch.setattr(u, "_guncelleme_adim", izle)
    u.guncelleme_denetle(elle=True)
    assert _isle(u, qapp, lambda: olay["yeniden"] == 1, 8.), u.gun["durum"]
    assert isValid(u.ekran) and agac(kok) == {**YENI, **KULLANICI, "surum.json": bilgi_bayt(YENI, "1.1.0")}
    # "Kur"dan sonra bilgi kutusu: önce indiriliyor, sonra kuruluyor; dosyalar yerine konurken ekranda kedi/eşya kalmaz
    assert kutu[0] == ("Güncelleme indiriliyor", False, True), kutu
    assert kutu[-1] == ("Güncelleme kuruluyor", True, False), kutu
    assert u._kuruluyor and not any(w.isVisible() for w in u._pencereler())


def test_iki_kez_acilinca_geri_alinmaz(tmp_path):
    """Yeni sürümü deneyen kopya hâlâ çalışırken kedi ikinci kez açılırsa (yanıt vermiyor sanılıp) güncelleme geri
    alınmaz; geri alma yalnızca deneyen kopya kapanmışsa ya da çok eskiyse yapılır."""
    kok = kur(tmp_path, ESKI, "1.0.0", KULLANICI)
    once = agac(kok)
    b, hazir = guncelle.hazirla(kok, "1.0.0", sahte_indir(b"", arsiv(YENI, "1.1.0")))
    guncelle.uygula(b, hazir, kok)
    yeni = agac(kok)
    deneme = kok / kurtar.CALISMA / kurtar.DENEME
    assert kurtar.baslangic(kok) is None                 # ilk kopya: yeni sürümü dener
    assert kurtar.oku(deneme)["pid"] == os.getpid() and kurtar.oku(deneme)["deneme"] == 1
    for _ in range(3):                                   # aynı anda açılan öbür kopyalar: deneyen çalışıyor, dokunulmaz
        assert kurtar.baslangic(kok) is None and agac(kok) == yeni
    assert kurtar.oku(deneme)["deneme"] == 1 and not (kok / kurtar.CALISMA / kurtar.ATLA).exists()
    kurtar.yaz(deneme, {**kurtar.oku(deneme), "zaman": 5.})          # deneyen kopya çok eskiden kalma: takılmış sayılır
    assert kurtar.baslangic(kok) == "1.1.0" and agac(kok) == once
    assert kurtar.surec_acik(os.getpid()) and not kurtar.surec_acik(olu_pid())
    assert not any(kurtar.surec_acik(x) for x in (0, -1, None, "12", True, 10 ** 9))


def test_duzgun_calismayan_surum_geri_alinir(tmp_path):
    """Yeni sürüm açıldı ama ana döngüsü çalışmıyor: uygulama denemeyi başarısız sayar; sonraki açılışta geri alınır."""
    kok = kur(tmp_path, ESKI, "1.0.0", KULLANICI)
    once = agac(kok)
    assert guncelle.basarisiz(kok) is False              # bekleyen deneme yok
    b, hazir = guncelle.hazirla(kok, "1.0.0", sahte_indir(b"", arsiv(YENI, "1.1.0")))
    guncelle.uygula(b, hazir, kok)
    assert kurtar.baslangic(kok) is None                 # yeni sürüm deneniyor (bu süreç çalışıyor)
    assert guncelle.basarisiz(kok) is True               # ... ama düzgün çalışmıyor
    assert kurtar.baslangic(kok) == "1.1.0" and agac(kok) == once     # süreç hâlâ açık olsa da geri alınır
    assert guncelle.denetle(kok, "1.0.0", sahte_indir(bilgi_bayt(YENI, "1.1.0"), b"")) is None        # o sürüm atlanır


KILIT_BETIGI = """
import sys, time
sys.path.insert(0, {kok!r})
from kedi import kurtar
k = kurtar.Kilit({hedef!r})
print("tuttum" if k.al(5) else "alamadim", flush=True)
time.sleep(60)
"""


def test_guncelleme_kilidi(tmp_path, monkeypatch):
    """Bir kopya dosyaları yerine koyarken (güncelleme kilidini tutarken) açılan ikinci kopya yarım hâldeki
    dosyalara dokunmaz, kendi de kurmaya kalkmaz; kilit bırakılınca işini görür."""
    import subprocess
    kok = kur(tmp_path / "kurulu", ESKI, "1.0.0", KULLANICI)
    once = agac(kok)
    assert not kurtar.mesgul(kok) and not (kok / kurtar.CALISMA).exists()      # hiç güncelleme yok: klasör de açılmaz
    b, hazir = guncelle.hazirla(kok, "1.0.0", sahte_indir(b"", arsiv(YENI, "1.1.0")))
    assert not kurtar.mesgul(kok)
    betik = tmp_path / "kilit_tut.py"
    betik.write_text(KILIT_BETIGI.format(kok=str(KOK), hedef=str(kok)), "utf8")
    tutan = subprocess.Popen([sys.executable, str(betik)], stdout=subprocess.PIPE, text=True)
    try:
        assert tutan.stdout.readline().strip() == "tuttum"
        assert kurtar.mesgul(kok) and not kurtar.Kilit(kok).al(.3)
        # kurulum yarıda görünüyor (işlem kaydı var, deneme kaydı yok) ama kuran kopya hâlâ çalışıyor: dokunulmaz
        kurtar.yaz(kok / kurtar.CALISMA / kurtar.ISLEM, dict(onceki="1.0.0", yeni="1.1.0", yedek=[], eklenen=["kedi/yeni.py"]))
        (kok / "kedi" / "yeni.py").write_bytes(b"yarim")
        monkeypatch.setattr(kurtar, "KILIT_BEKLEME", .4)
        assert kurtar.baslangic(kok) is None and (kok / "kedi" / "yeni.py").exists()
        monkeypatch.setattr(guncelle, "KILIT_SABRI", .4)
        with pytest.raises(guncelle.GuncellemeHatasi, match="başka bir kopya"):
            guncelle.uygula(b, hazir, kok)
        assert (kok / "kedi" / "yeni.py").read_bytes() == b"yarim"
    finally:
        tutan.kill()
        tutan.wait()
    # kuran kopya kapandı (kilidi işletim sistemi bıraktı): yarım kurulum şimdi geri alınır
    assert not kurtar.mesgul(kok)
    assert kurtar.baslangic(kok) == "1.1.0" and agac(kok) == once
    with kurtar.Kilit(kok) as k:                         # aynı süreçte: al / bırak
        assert k.al() and not kurtar.Kilit(kok).al(.2)
    assert kurtar.Kilit(kok).al()


def test_dosya_islemleri_yeniden_denenir(tmp_path, monkeypatch):
    """Antivirüs yeni yazılan dosyayı tararken Windows o dosyaya dokundurmaz ("izin yok"): işlem kısa aralarla
    yeniden denenir; güncelleme bu yüzden yarıda kalmaz."""
    import shutil
    sayac = []

    def nazli(x):
        sayac.append(x)
        if len(sayac) < 4:
            raise PermissionError(13, "antivirüs tarıyor")
        return x * 2

    assert kurtar.yeniden(nazli, 21) == 42 and len(sayac) == 4
    with pytest.raises(FileNotFoundError):               # geçici olmayan hata bekletilmeden verilir
        kurtar.yeniden(os.remove, str(tmp_path / "yok"))
    t = __import__("time").monotonic()
    with pytest.raises(PermissionError):                 # süre dolunca asıl hata
        kurtar.yeniden(lambda: nazli.__call__(0) if False else (_ for _ in ()).throw(PermissionError(13, "hep")), sure=.5)
    assert .4 < __import__("time").monotonic() - t < 3.
    # güncellemede: her dosyanın yerine konması ilk iki denemede "izin yok" der
    kok = kur(tmp_path / "kurulu", ESKI, "1.0.0", KULLANICI)
    b, hazir = guncelle.hazirla(kok, "1.0.0", sahte_indir(b"", arsiv(YENI, "1.1.0")))
    asil_replace, asil_copy, denemeler = os.replace, shutil.copyfile, {}

    def tarayan(islev):
        def sarili(kaynak, hedef, *a, **kw):
            n = denemeler[(islev.__name__, str(hedef))] = denemeler.get((islev.__name__, str(hedef)), 0) + 1
            if n <= 2 and ".guncelleme" not in str(hedef).replace("\\", "/").split("/")[-1]:
                raise PermissionError(13, "antivirüs tarıyor", str(hedef))
            return islev(kaynak, hedef, *a, **kw)
        return sarili

    monkeypatch.setattr(os, "replace", tarayan(asil_replace))
    monkeypatch.setattr(shutil, "copyfile", tarayan(asil_copy))
    sonuc = guncelle.uygula(b, hazir, kok)
    monkeypatch.undo()
    assert sonuc["degisen"] >= 1 and max(denemeler.values()) == 3
    assert agac(kok) == {**YENI, **KULLANICI, "surum.json": bilgi_bayt(YENI, "1.1.0")}


def test_ana_dongu_hatasi_kediyi_dondurmaz(uygulama, tmp_path):
    """Ana döngü her adımda hata verirse (kedi donmuş görünür): hata kayda yazılır, zamanlayıcı çalışmayı sürdürür;
    saniyelerce düzelmezse yeni kurulan sürüm başarısız sayılır ve kedi kendini bir kez yeniden başlatır."""
    from kedi import gunluk, uygulama as U
    u, kok, olay, monkeypatch, qapp = uygulama
    assert gunluk.baslat(tmp_path / "kayit", bekci=False)
    b, hazir = guncelle.hazirla(kok, "1.0.0", sahte_indir(b"", arsiv(YENI, "1.1.0")))
    guncelle.uygula(b, hazir, kok)
    assert kurtar.baslangic(kok) is None                 # yeni sürüm deneniyor
    for _ in range(5):
        u._zamanli_adim()                                # sağlıklı adımlar
    assert u._hata_ardarda == 0 and u._saglam_adim >= 5
    # onay: ana döngü yeterince sağlıklı adım atmadan yeni sürüm onaylanmaz
    u._saglam_adim = 0
    u._guncelleme_onayla()
    assert (kok / kurtar.CALISMA / kurtar.DENEME).exists()
    saglam = u._saglam_adim

    def bozuk():
        raise RuntimeError("deneme: her adımda hata")

    monkeypatch.setattr(u, "_adim", bozuk)
    monkeypatch.setattr(U, "HATA_SABRI", 0.)
    monkeypatch.delenv("PIXEL_KEDI_KURTARMA", raising=False)
    for _ in range(29):
        u._zamanli_adim()                                # hata dışarı sızmaz
    assert u._hata_ardarda == 29 and olay["yeniden"] == 0 and u._saglam_adim == saglam
    for _ in range(40):
        u._zamanli_adim()
    assert olay["yeniden"] == 1                          # bir kez yeniden başlattı
    assert kurtar.oku(kok / kurtar.CALISMA / kurtar.DENEME)["pid"] == 0          # deneme başarısız: sonraki açılışta geri alınır
    kayit = (tmp_path / "kayit" / "kedi.log").read_text("utf8")
    assert kayit.count("ana döngüde hata") == 3 and "deneme: her adımda hata" in kayit and "yeniden başlatıyor" in kayit
    # yeniden başlatılan kopyada da aynı hata sürerse bir daha başlatmaz (döngüye girmez)
    u._hata_ardarda = 0
    for _ in range(60):
        u._zamanli_adim()
    assert olay["yeniden"] == 1 and "yakın zamanda zaten" in (tmp_path / "kayit" / "kedi.log").read_text("utf8")
    monkeypatch.delenv("PIXEL_KEDI_KURTARMA", raising=False)
    assert kurtar.baslangic(kok) == "1.1.0"              # sonraki açılış: eski sürüme dönülür
    gunluk.baslat(tmp_path / "kayit2", bekci=False)


def test_kurulamayan_surum_ertelenir(uygulama):
    """Dosyalar yerine konamazsa (antivirüs engelliyor olabilir) sürüm ertelenir: kedi her açılışta yeniden
    kurmaya kalkıp sürekli yeniden başlamaz, her açılışta yeniden sormaz. Menüden elle istenirse yine denenir."""
    import time
    from kedi import uygulama as U
    u, kok, olay, monkeypatch, qapp = uygulama
    once = agac(kok)
    u.ayarla("guncelleme", "otomatik")
    monkeypatch.setattr(guncelle, "indir", sahte_indir(bilgi_bayt(YENI, "1.1.0"), arsiv(YENI, "1.1.0"), olay["istek"]))

    def engelli(kaynak, hedef):
        raise PermissionError(13, "antivirüs engelledi", str(hedef))

    monkeypatch.setattr(guncelle, "_yerlestir", engelli)
    monkeypatch.delenv("PIXEL_KEDI_KURULAMADI", raising=False)
    assert not guncelle.ertelendi("1.1.0", kok)
    u.gun["sonraki"] = 0.
    assert _isle(u, qapp, lambda: olay["yeniden"] == 1, 8.), u.gun["durum"]
    assert agac(kok) == once and os.environ.pop("PIXEL_KEDI_KURULAMADI") == "1"       # hiçbir şey değişmedi
    yol = kok / kurtar.CALISMA / guncelle.ERTELE
    kayit = kurtar.oku(yol)
    assert kayit["surum"] == "1.1.0" and kayit["sayi"] == 1 and "PermissionError" in kayit["neden"]
    assert guncelle.ertelendi("1.1.0", kok) and not guncelle.ertelendi("1.2.0", kok)
    # yeniden açılan kedi (aynı ayarlarla): yeni sürümü görür ama kendiliğinden kurmaya kalkmaz
    u2 = U.Uygulama(qapp)
    try:
        istek = len(olay["istek"])
        u2.gun["sonraki"] = 0.
        assert _isle(u2, qapp, lambda: "kurulamamıştı" in u2.gun["durum"], 6.), u2.gun["durum"]
        assert not _isle(u2, qapp, lambda: olay["yeniden"] > 1 or len(olay["istek"]) > istek + 1, 1.2)
        assert olay["istek"][istek:] == [guncelle.BILGI_URL] and not any(k.bitti for k in u2.kediler)
        # "önce sor" kipinde de kendiliğinden sormaz; menüden elle istenince sorar
        gorulen = []
        sahte_pencere(monkeypatch, gorulen, lambda: 0)
        u2.ayarla("guncelleme", "sor")
        u2.gun["sonraki"] = 0.
        assert not _isle(u2, qapp, lambda: bool(gorulen), 1.5)
        u2.guncelleme_denetle(elle=True)
        assert _isle(u2, qapp, lambda: len(gorulen) == 1, 6.), u2.gun["durum"]
        # süre dolunca (ilk seferde bir saat) yeniden kendiliğinden sorar
        kurtar.yaz(yol, {**kayit, "zaman": time.time() - guncelle.ERTELEME - 5})
        assert not guncelle.ertelendi("1.1.0", kok)
        u2.gun["soruldu"], u2.gun["sonraki"] = False, 0.
        assert _isle(u2, qapp, lambda: len(gorulen) == 2, 6.), u2.gun["durum"]
    finally:
        u2._bitir()
    # her başarısızlıkta bekleme iki katına çıkar (en çok bir gün); başka sürüm sayacı sıfırlar
    guncelle.ertele("1.1.0", "yine olmadı", kok)
    assert kurtar.oku(yol)["sayi"] == 2
    kurtar.yaz(yol, {**kurtar.oku(yol), "zaman": time.time() - guncelle.ERTELEME - 5})
    assert guncelle.ertelendi("1.1.0", kok)
    kurtar.yaz(yol, {**kurtar.oku(yol), "zaman": time.time() - 2 * guncelle.ERTELEME - 5})
    assert not guncelle.ertelendi("1.1.0", kok)
    kurtar.yaz(yol, dict(surum="1.1.0", zaman=time.time() - guncelle.EN_COK_ERTELEME - 5, sayi=40, neden=""))
    assert not guncelle.ertelendi("1.1.0", kok)
    guncelle.ertele("1.2.0", "", kok)
    assert kurtar.oku(yol)["sayi"] == 1 and not guncelle.ertelendi("1.1.0", kok)
    for bozuk in ({"surum": "1.2.0"}, {"surum": "1.2.0", "zaman": "dün", "sayi": 1}, {"surum": "1.2.0", "zaman": 1, "sayi": 0}, []):
        kurtar.yaz(yol, bozuk)
        assert not guncelle.ertelendi("1.2.0", kok)
    # kurulum başarıyla onaylanınca erteleme kaydı silinir
    monkeypatch.undo()
    guncelle.ertele("1.1.0", "", kok)
    b, hazir = guncelle.hazirla(kok, "1.0.0", sahte_indir(b"", arsiv(YENI, "1.1.0")))
    guncelle.uygula(b, hazir, kok)
    kurtar.baslangic(kok)
    assert guncelle.onayla(kok) == "1.1.0" and not yol.exists()


def test_indirilemezse_haber_verir(uygulama):
    """Kullanıcı "Kur" dedi ama güncelleme indirilemedi (ağ engelli olabilir): bilgi kutusu kapanır, haber verilir;
    kedi yerinde kalır."""
    u, kok, olay, monkeypatch, qapp = uygulama
    once = agac(kok)
    bilgi = bilgi_bayt(YENI, "1.1.0")

    def yarim(url, en_cok, sure=0):
        olay["istek"].append(url)
        if url == guncelle.BILGI_URL:
            return bilgi
        raise guncelle.GuncellemeHatasi("indirilemedi: bağlantı engellendi")

    monkeypatch.setattr(guncelle, "indir", yarim)
    gorulen, haberler = [], []
    sahte_pencere(monkeypatch, gorulen, lambda: 1)
    monkeypatch.setattr(u.tepsi, "showMessage", lambda baslik, metin, *a: haberler.append(metin))
    u.gun["sonraki"] = 0.
    assert _isle(u, qapp, lambda: len(haberler) == 1, 6.), u.gun["durum"]
    assert haberler == ["Güncelleme indirilemedi; şimdiki sürümle devam ediliyor."]
    assert u._durum_kutusu is not None and not u._durum_kutusu.isVisible()
    assert "bağlantı engellendi" in u.gun["durum"] and agac(kok) == once and olay["yeniden"] == 0
    assert not u._cikiyor and not any(k.bitti for k in u.kediler)


def test_kurulum_sirasinda_kapanma_bekletilir(uygulama):
    """Dosyalar yerine konurken yeni bir kedi açılır ya da çıkış istenirse kurulum yarıda bırakılmaz."""
    u, kok, olay, monkeypatch, qapp = uygulama
    bitti = []
    monkeypatch.setattr(u, "_bitir", lambda: bitti.append(1))

    class Yeni:                                          # "yerine yeni bir kedi açıldı"
        @staticmethod
        def kapanmali():
            return True

    u.tekil = Yeni
    u._kuruluyor = True
    assert u._yokla(0.) is False and not bitti
    u.cik()
    assert not bitti and not u._cikiyor
    u.guncelleme_sor()
    assert u._soru is None
    u._kuruluyor = False
    assert u._yokla(0.) is True and bitti == [1]
    monkeypatch.undo()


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
    """Kedinin adı her dakika 10 saniye kendiliğinden görünür, fare üstüne gelince görünmez; zemini yarı saydamdır."""
    import time
    from kedi import pencere, piksel
    u, kok, olay, monkeypatch, qapp = uygulama
    assert (pencere.AD_ARASI, pencere.AD_GORUNME) == (60., 10.)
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
    kw.grab()                                            # çizim yolu hatasız
    kw._ad_bitis = 0.                                    # süresi doldu: bir sonraki dakikaya kadar görünmez
    kw.guncelle()
    assert kw._ad_kutu is None and kw._ad_sonraki - time.perf_counter() > 59.
    for ustunde in (True, False, True):                  # fare kedinin üstüne gelip gidince ad görünmez
        u.kedi.ustunde = ustunde
        kw.guncelle()
        assert kw._ad_kutu is None and kw._ad_bitis == 0.
    u.kedi.ustunde = False
    u.ana.yaz("ad", "")                                  # adı olmayan kedide etiket yok
    kw._ad_sonraki = 0.
    kw.guncelle()
    assert kw._ad_kutu is None


def test_eskimis_islem_kaydi_yeni_kurulumu_bozmaz(tmp_path):
    """Yarım kalmış (ya da onaylanmamış) bir güncellemenin üstüne kurulum programıyla başka bir sürüm kurulmuşsa,
    çalışma klasöründe kalan işlem kaydı eskimiştir: yedekteki eski dosyalar yeni kurulumun üstüne geri KONMAZ,
    kayıt ve yedek atılır. (Yoksa ilk açılışta eski, kendini güncelleyen kod geri gelirdi.)"""
    kok = kur(tmp_path, ESKI, "1.0.0", KULLANICI)
    b, hazir = guncelle.hazirla(kok, "1.0.0", sahte_indir(b"", arsiv(YENI, "1.1.0")))
    guncelle.uygula(b, hazir, kok)                       # 1.0.0 -> 1.1.0 kuruldu, henüz onaylanmadı
    c = kok / kurtar.CALISMA
    assert (c / kurtar.ISLEM).exists() and (c / kurtar.YEDEK).exists()
    # kurulum programı üstüne 2.0.0 kurdu (dosyaları değiştirdi, çalışma klasörüne dokunmadı)
    ucuncu = {**YENI, "kedi/__init__.py": b'SURUM = "2.0.0"\n', "kedi/yepyeni.py": b"x = 2\n"}
    for yol, veri in ucuncu.items():
        (kok / yol).parent.mkdir(parents=True, exist_ok=True)
        (kok / yol).write_bytes(veri)
    (kok / "surum.json").write_bytes(bilgi_bayt(ucuncu, "2.0.0"))
    kurulu = agac(kok)
    for _ in range(3):                                   # kaç kez açılırsa açılsın
        assert kurtar.baslangic(kok) is None and agac(kok) == kurulu
    assert not (c / kurtar.ISLEM).exists() and not (c / kurtar.DENEME).exists() and not (c / kurtar.YEDEK).exists()
    assert not (c / kurtar.ATLA).exists()
    # yarıda kalmış işlem (deneme kaydı yok) de, kurulu sürüm kayıttakilerden değilse, eskimiştir
    kurtar.yaz(c / kurtar.ISLEM, dict(onceki="1.0.0", yeni="1.1.0", yedek=["kedi/__init__.py"], eklenen=["kedi/yepyeni.py"]))
    (c / kurtar.YEDEK / "kedi").mkdir(parents=True)
    (c / kurtar.YEDEK / "kedi" / "__init__.py").write_bytes(b"cok eski")
    assert kurtar.baslangic(kok) is None and agac(kok) == kurulu and not (c / kurtar.ISLEM).exists()
    # bozuk işlem kaydı da atılır
    (c / kurtar.ISLEM).write_text("{bozuk", "utf8")
    assert kurtar.baslangic(kok) is None and agac(kok) == kurulu and not (c / kurtar.ISLEM).exists()
    # kayıttaki sürümlerden biri kuruluysa kayıt geçerlidir: yarıda kalmış kurulum geri alınır (eski davranış)
    kok2 = kur(tmp_path / "iki", ESKI, "1.0.0", KULLANICI)
    once = agac(kok2)
    (kok2 / "kedi" / "yarim.py").write_bytes(b"yarim")
    kurtar.yaz(kok2 / kurtar.CALISMA / kurtar.ISLEM, dict(onceki="1.0.0", yeni="1.1.0", yedek=[], eklenen=["kedi/yarim.py"]))
    assert kurtar.baslangic(kok2) == "1.1.0" and agac(kok2) == once


def test_ertelenen_soru_aga_yeniden_cikmaz(uygulama):
    """Yeni sürüm bulundu ama sorulamadı (kedi gizli ya da avatar seçiliyor): soru, uygun olunca eldeki bilgiyle
    sorulur; sürüm bilgisi yeniden indirilmez (dakikada bir ağa çıkan bir program gibi görünmez)."""
    import time
    u, kok, olay, monkeypatch, qapp = uygulama
    monkeypatch.setattr(guncelle, "indir", sahte_indir(bilgi_bayt(YENI, "1.1.0"), arsiv(YENI, "1.1.0"), olay["istek"]))
    gorulen = []
    sahte_pencere(monkeypatch, gorulen, lambda: 0)
    u._avatar_acik = True                                # avatar penceresi açık: şimdi sorulmaz
    u.gun["sonraki"] = 0.
    assert _isle(u, qapp, lambda: u.gun["bilgi"] is not None and u.gun.get("bekleyen_soru"), 6.), u.gun["durum"]
    assert not _isle(u, qapp, lambda: bool(gorulen), 1.) and olay["istek"] == [guncelle.BILGI_URL]
    assert u.gun["sonraki"] - time.monotonic() > guncelle.DENETIM_ARASI - 60      # bir sonraki denetim bir gün sonra
    assert guncelle.DENETIM_ARASI >= 12 * 3600
    u._avatar_acik = False                               # pencere kapandı: bekleyen soru sorulur
    u.gun["bekleyen_soru"] = time.monotonic()
    assert _isle(u, qapp, lambda: len(gorulen) == 1, 6.), u.gun["durum"]
    assert olay["istek"] == [guncelle.BILGI_URL]         # ağa yeniden çıkılmadı
    assert not u.gun.get("bekleyen_soru")


def test_guvenli_baglanti_ayarlari_bir_kez_kurulur(monkeypatch):
    import ssl
    sayac = []
    asil = ssl.create_default_context
    monkeypatch.setattr(ssl, "create_default_context", lambda *a, **k: sayac.append(1) or asil(*a, **k))
    monkeypatch.setattr(guncelle, "_ssl_baglami", None)
    a, b = guncelle.ssl_baglami(), guncelle.ssl_baglami()
    assert a is b and len(sayac) == 1 and a.verify_mode == ssl.CERT_REQUIRED and a.check_hostname


def test_deneme_kancalari_kullaniciya_gitmez(uygulama, monkeypatch):
    """Deneme kancaları (kedi/deneme.py) ve davranış izi (kedi/iz.py) sürüm bilgisinde yoktur: kurulum paketine
    ve güncellemelere girmezler. Modül yokken ortam değişkenleri hiçbir kancayı açamaz."""
    import builtins
    from kedi import uygulama as U
    u, kok, olay, mp, qapp = uygulama
    b = yayinla.bilgi_uret(KOK)
    assert "kedi/deneme.py" not in b["dosyalar"] and "kedi/iz.py" not in b["dosyalar"]
    assert (KOK / "kedi" / "deneme.py").exists() and (KOK / "kedi" / "iz.py").exists()       # depoda durur
    for ad in ("TAKIL", "NABIZ", "YANIT", "PENCERE", "ADRES"):
        monkeypatch.setenv("PIXEL_KEDI_DENEME_" + ad, "5" if ad == "TAKIL" else "kur")
    acik = U.Uygulama._deneme_ayarlari()                 # modül varken (depo, denemeler): kancalar açılır
    assert acik["takil"] == 5. and acik["nabiz"] == "kur" and acik["pencere"] is True
    asil = builtins.__import__

    def modulsuz(ad, g=None, y=None, liste=(), duzey=0):
        if (ad == "deneme" or ad.endswith(".deneme") or "deneme" in (liste or ())) and duzey >= 0 and "kedi" in str((g or {}).get("__name__", "")):
            raise ImportError("kullanıcıya giden kurulumda bu modül yok")
        return asil(ad, g, y, liste, duzey)

    monkeypatch.setattr(builtins, "__import__", modulsuz)
    monkeypatch.delitem(sys.modules, "kedi.deneme", raising=False)
    kapali = U.Uygulama._deneme_ayarlari()               # modül yokken: hepsi kapalı
    assert (kapali["takil"], kapali["nabiz"], kapali["yanit"], kapali["pencere"], kapali["adres"]) == (0., "", "", False, "")
    # güncelleyicideki kanca da modül yokken çalışmaz: "engel" değişkeni kurulumu engelleyemez
    monkeypatch.setenv("PIXEL_KEDI_DENEME_ENGEL", "1")
    b2, hazir = guncelle.hazirla(kok, "1.0.0", sahte_indir(b"", arsiv(YENI, "1.1.0")))
    assert guncelle.uygula(b2, hazir, kok)["degisen"] >= 1
    monkeypatch.undo()


def test_indirme_yolu(monkeypatch):
    """Windows'ta indirme işletim sisteminin ağ katmanıyla yapılır; o kullanılamazsa (ya da başka sistemlerde)
    Python'unkiyle. İzinli olmayan adrese hiçbir yolla gidilmez; sunucunun "yok" yanıtı eski yola düşürmez."""
    cagri = []
    monkeypatch.setattr(guncelle, "_urllib_indir", lambda url, en_cok, sure: cagri.append(("urllib", url)) or b"u")
    monkeypatch.setattr(guncelle, "_winhttp_indir", lambda url, en_cok, sure: cagri.append(("winhttp", url)) or b"w")
    with pytest.raises(guncelle.GuncellemeHatasi):
        guncelle.indir("https://ornek.invalid/surum.json", 100)
    assert cagri == []
    monkeypatch.setattr(sys, "platform", "linux")
    assert guncelle.indir(guncelle.BILGI_URL, 100) == b"u" and guncelle.SON_YOL == "urllib"
    monkeypatch.setattr(sys, "platform", "win32")
    assert guncelle.indir(guncelle.BILGI_URL, 100) == b"w" and guncelle.SON_YOL == "winhttp"

    def kitaplik_yok(url, en_cok, sure):
        raise OSError("winhttp yüklenemedi")

    monkeypatch.setattr(guncelle, "_winhttp_indir", kitaplik_yok)
    assert guncelle.indir(guncelle.BILGI_URL, 100) == b"u" and guncelle.SON_YOL == "urllib"       # eski yola düşer

    def yok(url, en_cok, sure):
        raise guncelle.GuncellemeHatasi("indirilemedi: HTTP 404")

    monkeypatch.setattr(guncelle, "_winhttp_indir", yok)
    cagri.clear()
    with pytest.raises(guncelle.GuncellemeHatasi, match="404"):
        guncelle.indir(guncelle.BILGI_URL, 100)
    assert cagri == []                                   # sunucu yanıt verdi: başka yolla yeniden denenmez


@pytest.mark.skipif(sys.platform != "win32", reason="Windows'un ağ katmanı (WinHTTP) yalnızca Windows'ta denenir")
def test_winhttp_gercek_indirme():
    """Gerçek ağ: sürüm bilgisi Windows'un ağ katmanıyla iner ve çözülür; olmayan dosya, büyük dosya, yanlış sunucu."""
    veri = guncelle._winhttp_indir(guncelle.BILGI_URL, guncelle.EN_COK_BILGI, 30.)
    bilgi = guncelle.bilgi_coz(veri)
    assert guncelle.surum_sayi(bilgi["surum"]) is not None and len(bilgi["dosyalar"]) > 100
    assert guncelle.indir(guncelle.BILGI_URL, guncelle.EN_COK_BILGI) == veri and guncelle.SON_YOL == "winhttp"
    with pytest.raises(guncelle.GuncellemeHatasi, match="HTTP 404"):
        guncelle._winhttp_indir(guncelle.BILGI_URL.replace("surum.json", "boyle-bir-dosya-yok.json"), 1000, 30.)
    with pytest.raises(guncelle.GuncellemeHatasi, match="beklenenden büyük"):
        guncelle._winhttp_indir(guncelle.BILGI_URL, 100, 30.)
    with pytest.raises(guncelle.GuncellemeHatasi):       # sertifikası tutmayan / olmayan sunucu
        guncelle._winhttp_indir("https://raw.githubusercontent.invalid/x", 1000, 10.)
