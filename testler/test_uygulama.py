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
    assert len(kediler) == 5 and [ad for ad in u._bolum_hata if ad.startswith("çizim ")] != []
    # bölüm adları benzersizdir: aynı türden bir başka pencerenin başarısı bu pencerenin hata sayacını sıfırlamaz
    cizim = next(ad for ad in u._bolum_hata if ad.startswith("çizim "))
    assert u._bolum_hata[cizim][0] == 5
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


# ---------------------------------------------------------------- sıkışma durumları (hata vermeden donmuş görünen kedi)
class Saat:
    """Sahte saat: dakikalar süren davranışlar testte bir anda benzetilir."""

    def __init__(self, monkeypatch):
        import time
        self.t = time.perf_counter() + 1000.
        monkeypatch.setattr(time, "perf_counter", lambda: self.t)

    def benzet(self, u, sn, dt=1 / 30):
        import collections
        say = collections.Counter()
        for _ in range(int(sn / dt)):
            self.t += dt
            u.adim()
            say[u.kedi.davranis] += 1
        return say


def _hazirla(uygulama, monkeypatch):
    u, kok, olay, mp, qapp = uygulama
    u.ayarla("guncelleme", "kapali")
    saat = Saat(monkeypatch)
    saat.benzet(u, 4.)                                   # kedi belirir
    assert not u.kedi.gorunmez
    return u, saat


def test_ikinci_oyuncak_kediyi_sikistirmaz(uygulama, monkeypatch):
    """Oyuncak varken ikinci bir oyuncak atılırsa (kediye iki kez çift tıklamak yeter) ya da kedi gizlenip gösterilirse
    eski oyuncak artık adım atmaz. Kedi onunla "oynamayı" sonsuza kadar sürdürüyor, tıklamaya ve sevmeye yanıt
    vermiyordu (hata yok: donmuş gibi). Kaldırılan oyuncak artık canlı sayılmaz; oyun o anda biter."""
    u, saat = _hazirla(uygulama, monkeypatch)
    k = u.kedi
    u.oyuncak_firlat()
    for _ in range(40):                                  # kedi oyuncağı fark edip oynamaya başlayana kadar
        saat.benzet(u, .25)
        if k.davranis == "d_oyna":
            break
    assert k.davranis == "d_oyna"
    ilk = u.oyuncak
    u.oyuncak_firlat()                                   # ikinci oyuncak
    assert ilk.canli is False and u.oyuncak is not ilk and u.oyuncak.canli
    say = saat.benzet(u, 180.)                           # üç dakika
    omur = float(u.ayar["oyuncak_omru"])
    assert u.oyuncak is None                             # ikinci oyuncağın da süresi doldu
    assert say["d_oyna"] / 30 < omur + 15, dict(say)     # oyun, oyuncak kadar sürdü (sonsuza kadar değil)
    assert k.davranis != "d_oyna" and sum(n for d, n in say.items() if d != "d_oyna") > 60 * 30, dict(say)     # hayatına devam etti
    # oyuncak varken gizle / göster (kısayol, tepsi, tam ekran uygulama)
    u.oyuncak_firlat()
    for _ in range(40):
        saat.benzet(u, .25)
        if k.davranis == "d_oyna":
            break
    oy = u.oyuncak
    u.gizle_goster()
    saat.benzet(u, 3.)
    u.gizle_goster()
    assert oy.canli is False and u.oyuncak is None
    say = saat.benzet(u, 90.)
    assert say["d_oyna"] / 30 < 3 and k.davranis != "d_oyna", dict(say)      # (uyumayı da seçebilir: önemli olan oynamaması)
    # kedinin beyni de kendini korur: oyuncak "canlı" kalsa bile uygulamadan düştüyse oyun biter
    u.oyuncak_firlat()
    for _ in range(40):
        saat.benzet(u, .25)
        if k.davranis == "d_oyna":
            break
    u.oyuncak = None                                     # (canli = False yapılmadan düşürüldü)
    say = saat.benzet(u, 60.)
    assert say["d_oyna"] / 30 < 3, dict(say)


def test_olta_kaldirilinca_delilik_biter(uygulama, monkeypatch):
    from kedi import magaza
    monkeypatch.setattr(magaza, "DENEME", True)          # (olta mağazadan açılmış sayılır)
    u, saat = _hazirla(uygulama, monkeypatch)
    k = u.kedi
    u.olta_ac_kapa()
    assert u.olta is not None
    for _ in range(60):
        saat.benzet(u, .25)
        if k.davranis == "d_olta":
            break
    assert k.davranis == "d_olta"
    ol = u.olta
    u.olta = None                                        # olta, "canlı" kalarak düştü (hata sonrası toparlama gibi)
    say = saat.benzet(u, 60.)
    assert say["d_olta"] / 30 < 10 and k.davranis != "d_olta", dict(say)     # (o anki hamlesini bitirip bırakır)
    assert ol.canli                                      # (bu yolda canlı kalmıştı: kedi yine de bıraktı)
    ol.adim(0., (10., 10.), u.dunya)                     # saat ilerlemeden adım: sıfıra bölme yok


def test_kapanis_araya_girilemez(uygulama, monkeypatch):
    """Kapanış animasyonu sırasında kediye tıklanırsa (ya da uyutulursa, ekran değişirse, bir hata sonrası toparlanırsa)
    kapanış yarıda kalıyordu: kedi görünmez kalıyor, uygulama kapanmıyor, bekleyen güncelleme hiç kurulmuyordu."""
    u, saat = _hazirla(uygulama, monkeypatch)
    k = u.kedi
    yapilan = []
    u._kapanista = lambda: yapilan.append("kurulum")     # kapanıştan sonra yapılacak iş (güncellemenin kurulması)
    u.cik()
    assert k.kapaniyor and k.davranis == "d_kaybol"
    saat.benzet(u, .2)
    k.durt()                                             # tık
    k.uyut()                                             # menüden "uyut"
    u._kediyi_toparla(u.ana)                             # hata sonrası toparlama
    k.tut()                                              # tutmaya çalışma
    assert k.davranis == "d_kaybol" and not k.tutuluyor
    saat.benzet(u, 4.)
    assert k.bitti and yapilan == ["kurulum"]            # kapanış tamamlandı, bekleyen iş yapıldı


def test_kuculen_ekranda_kap_disarida_kalmaz(uygulama, monkeypatch):
    """Ekran küçülürse (çözünürlük / ölçek değişimi) yerdeki mama kabı ve kum ekranın dışında kalıyordu; kedi onlara
    hiç varamıyor, yerinde koşup duruyordu. Artık dünyayla birlikte içeri çekilirler; seçilen davranışların hiçbiri
    ilerleyemiyorsa kedi soluklanıp yeniden seçer (aynı adımda dönüp durmaz)."""
    from kedi.beyin import EKRAN_PAY
    from kedi.dunya import Dunya
    u, saat = _hazirla(uygulama, monkeypatch)
    k, d = u.kedi, u.dunya
    k.mama = [d.sag - 45, d.alt, 0, 0., True]
    k.kum = dict(x=d.sag - 42, y=d.alt, durum="bos", yas=0., kaka_yas=0.)
    kucuk = Dunya(d.sol, d.ust, d.sol + (d.sag - d.sol) * .5, d.alt - 40)
    k.dunya_guncelle(kucuk)
    assert kucuk.sol + EKRAN_PAY <= k.mama[0] <= kucuk.sag - EKRAN_PAY and k.mama[1] == kucuk.alt
    assert kucuk.sol + EKRAN_PAY <= k.kum["x"] <= kucuk.sag - EKRAN_PAY and k.kum["y"] == kucuk.alt
    # hiç beklemeden biten davranışlar: kedi aynı adımda altı kez seçip durmaz, soluklanır
    secilen = []

    def hemen_biten():
        secilen.append(1)
        return
        yield

    monkeypatch.setattr(k, "_sec", lambda: (hemen_biten, ()))
    k.basla(hemen_biten, bos=True)
    k.adim(1 / 30, (0., 0.), None, None)
    assert k.davranis == "d_soluklan" and len(secilen) >= 5
    for _ in range(10):
        k.adim(1 / 30, (0., 0.), None, None)
    assert k.davranis == "d_soluklan"                    # yarım saniye bekler (her adımda yeniden seçmez)


def test_tutulan_kedi_pencere_gizlenince_birakilir(uygulama, monkeypatch):
    """Kedi tutulurken pencere gizlenirse (kısayol, tepsi) ya da halka menü açılırsa fare tuşunun bırakıldığı pencereye
    ulaşmaz; kedi imlece yapışık kalıyordu."""
    from PySide6.QtCore import QPoint, QPointF
    u, saat = _hazirla(uygulama, monkeypatch)
    k, kw = u.kedi, u.kw
    for birakan in ("gizle", "menu"):
        kw.basili, kw.tutuldu, kw._bas = True, False, (saat.t, QPointF(0, 0))
        kw._tut()
        assert k.tutuluyor and kw.tutuldu
        if birakan == "gizle":
            kw.hide()
            kw.show()
        else:
            u.halka_ac(k)
            u.halka.hide()
        assert not k.tutuluyor and not kw.basili and not kw.tutuldu, birakan
        saat.benzet(u, 3.)
    assert QPoint is not None


def test_halka_menu_acik_unutulmaz(uygulama, monkeypatch):
    """Halka menü açıkken kediler bekler. Menü açık unutulursa kedi donmuş görünürdü: dokunulmazsa kendiliğinden kapanır."""
    import time
    from PySide6.QtCore import QPoint
    from kedi import halka
    u, kok, olay, mp, qapp = uygulama
    assert 10000 <= halka.ACIK_KALMA_MS <= 60000
    monkeypatch.setattr(halka, "ACIK_KALMA_MS", 80)
    u.halka.ac(QPoint(200, 200))
    assert u.halka.isVisible() and u.halka._bosta.isActive()
    bitis = time.time() + 3
    while time.time() < bitis and u.halka.isVisible():
        qapp.processEvents()
        time.sleep(.01)
    assert not u.halka.isVisible()


def test_olaylar_hata_olsa_da_yinelenmez(uygulama, monkeypatch):
    """Bir olay işlenirken hata olursa aynı olaylar (aynı XP) her adımda yeniden işlenmez."""
    u, kok, olay, mp, qapp = uygulama
    xp = u.ayar["xp"]

    def bozuk():
        raise RuntimeError("deneme: ölçek kurulamadı")

    monkeypatch.setattr(u, "_olcek_kur", bozuk)
    u.kedi.olaylar[:] = [("xp", 5, "mama"), ("kilo", 1)]
    with pytest.raises(RuntimeError):
        u._olaylar(u.ana)
    assert u.kedi.olaylar == [] and u.ayar["xp"] == xp + 5
    u._olaylar(u.ana)                                    # yeniden çağrılınca aynı XP bir daha eklenmez
    assert u.ayar["xp"] == xp + 5


def test_cizim_onbellegi_sinirli():
    """Hazır çizimlerin önbelleği bir bütçeyle sınırlıdır: en uzun süredir kullanılmayanlar atılır (sınırsız olsaydı
    şöminenin ışık katmanlarıyla saatler içinde yüzlerce megabayta büyüyebilirdi)."""
    import os
    os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
    from PySide6.QtGui import QPixmap
    from PySide6.QtWidgets import QApplication
    from kedi import sprite
    qapp = QApplication.instance() or QApplication([])
    o = sprite._Onbellek(1000)
    for i in range(3):
        o[i] = QPixmap(10, 10)                           # her biri 400 bayt sayılır
    assert list(o) == [1, 2] and o.boy == 800            # bütçe aşıldı: en eskisi atıldı
    assert o[1] is not None                              # 1 kullanıldı: artık en yenisi
    o[3] = (QPixmap(10, 10), 5, 7)
    assert list(o) == [1, 3] and o.boy == 800
    o[3] = QPixmap(5, 5)                                 # aynı anahtar yeniden yazılınca boy düzeltilir
    assert o.boy == 500 and 1 in o and 9 not in o
    s = sprite.Sprite(("siyah", "yetiskin", "cift", "kuyruklu", "cift"), 2, 1.0, 0)
    assert isinstance(s._hazir, sprite._Onbellek) and s._hazir.butce == sprite.ONBELLEK_BUTCESI >= 16 << 20
    kare = s.kare("otur", 0, 1)
    assert s.kare("otur", 0, 1) is kare and s._hazir.boy > 0 and qapp is not None
