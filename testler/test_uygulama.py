"""Uygulama, gerçek pencerelerle: kedi bir pencerenin üstündeyken ana döngü çalışmayı sürdürür."""
import pytest


def pencere_kur(u, monkeypatch, kimlik):
    """Ekranın ortasına, kedinin üstüne çıkabileceği sahte bir pencere koyar; kutusunu (fiziksel piksel) döndürür."""
    from kedi import uygulama as U
    pencereler = U.pencereler                            # (uygulamanın kullandığı modül: başka bir test yeniden yüklemiş olabilir)
    g = u.ekran.geometry()
    kutu = [g.x() + 200, g.y() + g.height() // 2, g.x() + 600, g.y() + g.height() // 2 + 150]
    monkeypatch.setattr(pencereler, "pencereler", lambda: [(kimlik, *kutu)])
    monkeypatch.setattr(pencereler, "kutu", lambda k: tuple(kutu) if k == kimlik else None)
    return kutu


@pytest.mark.parametrize("kimlik", [198742, "0x1e0004"])
def test_kedi_pencerenin_ustundeyken_donmaz(uygulama, kimlik):
    """İşletim sistemi pencere kimliği olarak bir sayı verir (Windows'ta HWND, Linux'ta pencere numarası). Kedi öyle
    bir pencerenin üstündeyken ana döngü hata vermemeli; pencere taşınınca kedi de onunla gitmeli.
    (Kimlik eşya rafı gibi çift sanılıp [0] ile okunuyordu: kedi pencereye çıkar çıkmaz donuyordu.)"""
    u, kok, olay, monkeypatch, qapp = uygulama
    u.ayarla("guncelleme", "kapali")
    kutu = pencere_kur(u, monkeypatch, kimlik)
    for _ in range(300):                                 # kedi belirene kadar
        u.adim()
        if not u.kedi.gorunmez:
            break
    u.dunya_zamani = 0.
    u.adim()                                             # dünya yeniden okunur: pencere artık bir basamak
    plat = [p for p in u.dunya.platformlar if p.kimlik == kimlik]
    assert len(plat) == 1 and not plat[0].zemin, (u.dunya.platformlar, u._ham)
    k = u.kedi
    k.x, k.y, k.vx, k.vy = (plat[0].x0 + plat[0].x1) / 2, plat[0].y, 0., 0.
    k.durum, k.platform = "yer", plat[0]
    for _ in range(60):                                  # pencerenin üstünde yaşar: hata yok
        u.adim()
    assert u._saglam_adim >= 60
    if k.platform is not None and k.platform.kimlik == kimlik:
        kutu[0] += 40                                    # pencere sağa taşındı: kedi de onunla gider
        kutu[2] += 40
        x1 = k.x
        for _ in range(30):
            u.adim()
        if k.platform is not None and k.platform.kimlik == kimlik:
            assert k.x > x1
    assert not any(c.bitti for c in u.kediler)
    # zamanlayıcının çağırdığı korumalı adım da hatasız
    for _ in range(20):
        u._zamanli_adim()
    assert u._hata_ardarda == 0


def test_her_esya_rafinda_ve_zeminde_adim(uygulama):
    """Kedi zeminde, kedi ağacının rafında ve koltuğun oturağında dururken de ana döngü hatasız."""
    u, kok, olay, monkeypatch, qapp = uygulama
    u.ayarla("guncelleme", "kapali")
    pencere_kur(u, monkeypatch, 424242)
    for ad in ("agac", "koltuk"):
        u.ayar[ad] = True
    for _ in range(300):
        u.adim()
        if not u.kedi.gorunmez:
            break
    u.dunya_zamani = 0.
    u.adim()
    k = u.kedi
    denenen = []
    for p in list(u.dunya.platformlar):
        k.x, k.y, k.vx, k.vy = (p.x0 + p.x1) / 2, p.y, 0., 0.
        k.durum, k.platform = "yer", p
        for _ in range(25):
            u.adim()
        denenen.append("zemin" if p.zemin else p.kimlik[0] if isinstance(p.kimlik, tuple) else "pencere")
    assert {"zemin", "pencere", "agac", "koltuk"} <= set(denenen), denenen


def test_bir_bolumun_hatasi_kediyi_durdurmaz(uygulama, tmp_path):
    """Ana döngü bölümlere ayrılmıştır. Zamanlayıcının çağırdığı adımda bir bölüm hata verirse (pencereleri okuma,
    bir kedinin adımı, bir pencerenin çizimi) yalnızca o bölüm atlanır: öbür kediler, çizim ve güncelleme denetimi
    çalışmayı sürdürür. Hata kayda geçer."""
    from kedi import gunluk, uygulama as U
    u, kok, olay, monkeypatch, qapp = uygulama
    u.ayarla("guncelleme", "kapali")
    assert gunluk.baslat(tmp_path / "kayit", bekci=False)
    kutu = pencere_kur(u, monkeypatch, 31337)
    for _ in range(300):
        u.adim()
        if not u.kedi.gorunmez:
            break
    cizilen, adim_atan = [], []
    asil_ciz, asil_kedi = u.ow.guncelle, u.kedi.adim
    monkeypatch.setattr(u.ow, "guncelle", lambda dt: cizilen.append(dt) or asil_ciz(dt))
    monkeypatch.setattr(u.kedi, "adim", lambda *a: adim_atan.append(1) or asil_kedi(*a))

    # 1) dünyayı okuma hata veriyor: kedi yine adım atar, pencereler yine çizilir
    def bozuk_pencereler():
        raise OSError("deneme: pencereler okunamadı")

    monkeypatch.setattr(U.pencereler, "pencereler", bozuk_pencereler)
    saglam = u._saglam_adim
    for _ in range(20):
        u.dunya_zamani = 0.
        u._zamanli_adim()
    assert len(adim_atan) == 20 and len(cizilen) == 20 and u._hata_ardarda == 0
    assert u._bolum_hata["dünya"][0] == 20 and u._saglam_adim == saglam          # (hatalı adım "sağlam" sayılmaz)
    with pytest.raises(OSError):                         # doğrudan çağrıda (testlerde) hata gizlenmez
        u.dunya_zamani = 0.
        u.adim()
    monkeypatch.setattr(U.pencereler, "pencereler", lambda: [(31337, *kutu)])
    u.dunya_zamani = 0.
    u._zamanli_adim()
    assert "dünya" not in u._bolum_hata                  # düzelince sayaç sıfırlanır

    # 2) birinci kedinin adımı bir kez hata veriyor: kedi yere bırakılır, baştan bir davranışla sürer
    sayac = []

    def bir_kez_bozuk(*a):
        sayac.append(1)
        if len(sayac) == 1:
            raise RuntimeError("deneme: kedinin davranışı yarıda kaldı")
        return asil_kedi(*a)

    monkeypatch.setattr(u.kedi, "adim", bir_kez_bozuk)
    u._zamanli_adim()
    assert u.kedi.durum == "hava" and u.kedi.platform is None and len(sayac) == 1
    for _ in range(60):
        u._zamanli_adim()
    assert len(sayac) == 61 and "kedi 1" not in u._bolum_hata and not u.kedi.bitti

    # 3) bir pencerenin çizimi hata veriyor: öbür pencereler çizilir
    kediler = []
    asil_kw = u.kw.guncelle
    monkeypatch.setattr(u.kw, "guncelle", lambda: kediler.append(1) or asil_kw())

    def bozuk_cizim(dt):
        raise ValueError("deneme: çizilemedi")

    monkeypatch.setattr(u.ow, "guncelle", bozuk_cizim)
    for _ in range(5):
        u._zamanli_adim()
    assert len(kediler) == 5 and any(ad.startswith("çizim: ") for ad in u._bolum_hata)
    kayit = (tmp_path / "kayit" / "kedi.log").read_text("utf8")
    assert "'dünya' bölümünde hata" in kayit and "pencereler okunamadı" in kayit
    assert "'kedi 1' bölümünde hata" in kayit and "yarıda kaldı" in kayit and "çizilemedi" in kayit
    assert kayit.count("'dünya' bölümünde hata") == 3    # ilk üçü yazılır; her adımda yinelenen hata kaydı doldurmaz

    # 4) bir bölüm saniyelerce her adımda hata verirse kedi kendini bir kez yeniden başlatır
    monkeypatch.setattr(U, "HATA_SABRI", 0.)
    monkeypatch.delenv("PIXEL_KEDI_KURTARMA", raising=False)
    for _ in range(40):
        u._zamanli_adim()
    assert olay["yeniden"] == 1
    for _ in range(40):
        u._zamanli_adim()
    assert olay["yeniden"] == 1
    monkeypatch.delenv("PIXEL_KEDI_KURTARMA", raising=False)
    gunluk.baslat(tmp_path / "kayit2", bekci=False)


def test_kilitlenen_kedinin_yerine_yenisi_baslatilir(uygulama, tmp_path, monkeypatch):
    """Ana döngü gerçekten kilitlenirse (hiç adım atmıyor) bekçi yerine yeni bir kedi başlatır ve kilitlenen kopya
    KENDİSİ kapanır (yenisinin onu sonlandırması gerekmez): en çok on dakikada bir, güncelleme kurulurken asla.
    Kilitliyken yerine yeni bir kedi açılırsa da kendisi kapanır. Bilgisayarın uykuya dalması kilitlenme sayılmaz."""
    import os
    import subprocess
    import time
    from kedi import ayarlar, gunluk, uygulama as U
    u, kok, olay, mp, qapp = uygulama
    baslatilan, kapanan = [], []
    monkeypatch.setattr(subprocess, "Popen", lambda komut, **kw: baslatilan.append(komut))
    monkeypatch.setattr(U.Uygulama, "_kendini_kapat", staticmethod(lambda: kapanan.append(len(baslatilan))))
    monkeypatch.delenv("PIXEL_KEDI_KURTARMA", raising=False)
    kayit = ayarlar.klasor() / "kurtarma.txt"
    u._kuruluyor = True                                  # kurulum sürerken başlatılmaz
    u._kilitlenme_kurtarici()
    assert baslatilan == [] and kapanan == []
    u._kuruluyor = False
    u._kilitlenme_kurtarici()
    assert len(baslatilan) == 1 and "pixel_kedi" in " ".join(baslatilan[0]) and kapanan == [1]      # önce başlat, sonra kapan
    assert abs(float(kayit.read_text("ascii")) - time.time()) < 5 and float(os.environ["PIXEL_KEDI_KURTARMA"]) > 0
    u._kilitlenme_kurtarici()                            # yenisi de kilitlendi: bir daha başlatılmaz (döngü olmaz)
    assert len(baslatilan) == 1 and kapanan == [1]
    monkeypatch.delenv("PIXEL_KEDI_KURTARMA", raising=False)             # elle yeniden açılsa da (ortam değişkeni yok)
    u._kilitlenme_kurtarici()                                            # dosyadaki kayıt sınırı korur
    assert len(baslatilan) == 1
    kayit.write_text(str(time.time() - 3600), "ascii")   # on dakikadan eskiyse yeniden başlatılabilir
    u._kilitlenme_kurtarici()
    assert len(baslatilan) == 2 and kapanan == [1, 2]
    # kilitliyken yerine yeni bir kedi açılırsa bekçi bunu sorar

    class Yeni:
        @staticmethod
        def kapanmali():
            return True

    assert u._bekci_kapanmali() is False                 # (tek kedi kilidi yok)
    u.tekil = Yeni
    assert u._bekci_kapanmali() is True
    u._kuruluyor = True
    assert u._bekci_kapanmali() is False                 # kurulum sürerken kapanmaz
    u._kuruluyor = False
    u.tekil = None
    # bekçi: art arda KILITLENME yoklamada adım görmezse kurtarıcıyı bir kez çağırır
    cagri = []
    monkeypatch.setattr(gunluk, "KILITLENME", 2)
    monkeypatch.setattr(gunluk, "ESIK", 60.)
    monkeypatch.setattr(gunluk, "kurtarici", lambda: cagri.append(time.time()))
    gunluk.baslat(tmp_path / "kayit", bekci=True)
    gunluk.nabiz()
    bitis = time.time() + 8.
    while time.time() < bitis and not cagri:
        time.sleep(.1)
    assert len(cagri) == 1
    time.sleep(2.5)
    assert len(cagri) == 1                               # bir kez
    assert "ANA DÖNGÜ KİLİTLENDİ" in (tmp_path / "kayit" / "kedi.log").read_text("utf8")
    gunluk.beklet()
    gunluk.baslat(tmp_path / "kayit2", bekci=False)
