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
