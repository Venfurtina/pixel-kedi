"""Hazırlık adımı: ayarların temizlenmesi, ilerlemenin taşınması, hızlı gizleme kısayolu, yeniden başlatma komutu."""
import ctypes
import json
import sys

import pytest

from kedi import SURUM, acilis, ayarlar, kisayol


def test_temizle():
    v = ayarlar.VARSAYILAN
    assert ayarlar.temizle(None) == {k: (list(x) if isinstance(x, list) else x) for k, x in v.items()}
    assert ayarlar.temizle([1, 2]) == ayarlar.temizle({})
    t = ayarlar.temizle({"xp": 250, "kilo": 3, "renk": "beyaz", "goz": "kor", "acik": ["top", "fare"],
                         "ad": "Zeytin", "somine_yer": 0, "kovala": False})
    assert (t["xp"], t["kilo"], t["renk"], t["goz"], t["acik"], t["ad"], t["kovala"]) == \
        (250, 3, "beyaz", "kor", ["top", "fare"], "Zeytin", False)
    assert t["somine_yer"] == 0. and isinstance(t["somine_yer"], float)          # tam sayı yazılmış oran kabul edilir
    # yanlış tür, aralık dışı, bilinmeyen anahtar: varsayılanda kalır ya da sınıra çekilir
    t = ayarlar.temizle({"xp": -5, "kilo": 99, "kilo2": -3, "olcek": "2", "kovala": 1, "ses": "evet",
                         "acik": ["top", 7, None, "x" * 99], "koltuk_yer": 7, "hali_yer": float("nan"),
                         "ad": "a" * 80, "uydurma": 1, "sevme_sn": 500, "renk": 42, "yas": "dev",
                         "kuyruk": "uzun", "goz2": "", "kulak": "uc", "kulak2": None, "dil": ["tr"]})
    assert (t["xp"], t["kilo"], t["kilo2"], t["olcek"]) == (0, 4, 0, v["olcek"])
    assert t["kovala"] is v["kovala"] and t["ses"] is v["ses"]
    assert t["acik"] == ["top", "x" * 24] and t["koltuk_yer"] == 1. and t["hali_yer"] == v["hali_yer"]
    assert len(t["ad"]) == ayarlar.AD_UZUNLUK and "uydurma" not in t and t["sevme_sn"] == 20.
    assert t["dil"] == v["dil"]
    assert v["guncelleme"] == "sor" and ayarlar.temizle({"guncelleme": "hep"})["guncelleme"] == "sor"
    assert [ayarlar.temizle({"guncelleme": k})["guncelleme"] for k in ("otomatik", "sor", "kapali")] == \
        ["otomatik", "sor", "kapali"]
    for k in ("renk", "yas", "kuyruk", "goz2", "kulak", "kulak2"):          # bilinmeyen avatar değeri: varsayılan
        assert t[k] == v[k], k
    # eski sürümün hazır türleri avatara çevrilir (ikinci kedi için de)
    t = ayarlar.temizle({"tur": "tek_goz", "tur2": "yavru", "xp": 90})
    assert (t["renk"], t["yas"], t["goz"], t["kuyruk"], t["kulak"]) == ("kahve_tekir", "yetiskin", "tek", "kuyruklu", "cift")
    assert (t["renk2"], t["yas2"], t["goz2"], t["kuyruk2"], t["kulak2"]) == ("krem", "yavru", "cift", "kuyruklu", "cift")
    assert ayarlar.temizle({"kulak": "yok", "kulak2": "tek"})["kulak"] == "yok"
    assert not t["avatar_secildi"] and "tur" not in t and t["xp"] == 90
    t = ayarlar.temizle({"tur": "smokin", "renk": "beyaz"})          # yeni seçim varsa eski tür dikkate alınmaz
    assert t["renk"] == "beyaz"
    assert ayarlar.temizle({"tur": "uydurma"})["renk"] == v["renk"]
    assert set(ayarlar.ESKI_TUR) == {"siyah", "turuncu_tekir", "gri_tekir", "smokin", "beyaz", "tek_goz", "yavru"}
    for av in ayarlar.ESKI_TUR.values():
        assert all(x in gecerli for x, gecerli in zip(av, ayarlar.AVATAR.values()))
    t["acik"].append("kutu")
    assert v["acik"] == []                               # varsayılan liste paylaşılmaz


def test_ilerleme_aktarma(tmp_path):
    a = ayarlar.temizle({"xp": 777, "acik": ["top", "olta"], "renk": "kahve_tekir", "goz": "tek",
                         "kuyruk": "kuyruksuz", "kulak": "tek", "kilo": 2, "kedi2": True, "yas2": "yavru", "ad": "Zeytin",
                         "ad2": "Fıstık", "somine": True, "somine_yer": .25, "avatar_secildi": True})
    yol = tmp_path / "ilerleme.json"
    ayarlar.disa_aktar(a, yol)
    ham = json.loads(yol.read_text("utf8"))
    assert ham[ayarlar.IMZA] == 1 and ham["surum"] == SURUM and ham["ayar"]["ad2"] == "Fıstık"
    assert ayarlar.ice_aktar(yol) == a                   # gidiş dönüş: hiçbir şey kaybolmaz
    ham["ayar"].update(xp=-1, kilo=50, yabanci="x")      # elle kurcalanmış dosya temizlenerek okunur
    yol.write_text(json.dumps(ham), "utf8")
    geri = ayarlar.ice_aktar(yol)
    assert geri["xp"] == 0 and geri["kilo"] == 4 and "yabanci" not in geri and geri["ad"] == "Zeytin"
    for kotu in ('{"xp": 5}', "[1, 2]", "bozuk", '{"pixel_kedi_ilerleme": 1, "ayar": 3}', ""):
        yol.write_text(kotu, "utf8")
        with pytest.raises(ValueError):
            ayarlar.ice_aktar(yol)
    yol.write_text(" " * 1_000_001, "utf8")
    with pytest.raises(ValueError):
        ayarlar.ice_aktar(yol)
    with pytest.raises(OSError):
        ayarlar.ice_aktar(tmp_path / "yok.json")


class _SahteUser32:
    def __init__(self, basarili=True):
        self.basarili, self.kayitlar, self.silinen = basarili, [], []

    def RegisterHotKey(self, hwnd, kimlik, mod, tus):
        self.kayitlar.append((hwnd, kimlik, mod, tus))
        return 1 if self.basarili else 0

    def UnregisterHotKey(self, hwnd, kimlik):
        self.silinen.append(kimlik)
        return 1


def test_gizleme_kisayolu():
    import os
    from ctypes import wintypes
    os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
    from PySide6.QtWidgets import QApplication
    qapp = QApplication.instance() or QApplication([])
    basildi = []
    u = _SahteUser32()
    k = kisayol.Kisayol(None, lambda: basildi.append(1), user32=u)
    assert k.kayitli and u.kayitlar == [(None, kisayol.KIMLIK, kisayol.MOD_CONTROL | kisayol.MOD_ALT
                                         | kisayol.MOD_NOREPEAT, ord("K"))]
    m = wintypes.MSG()
    adres = ctypes.addressof(m)
    m.message, m.wParam = kisayol.WM_HOTKEY, kisayol.KIMLIK
    # iş, yerel ileti süzgecinin içinde yapılmaz: bir sonraki olay turuna bırakılır
    assert k.nativeEventFilter(b"windows_generic_MSG", adres) == (True, 0) and basildi == []
    qapp.processEvents()
    assert basildi == [1]
    m.wParam = kisayol.KIMLIK + 1                        # başka programın kısayolu
    assert k.nativeEventFilter(b"windows_generic_MSG", adres) == (False, 0)
    m.message, m.wParam = 0x0100, kisayol.KIMLIK         # sıradan bir tuş vuruşu: dokunulmaz
    assert k.nativeEventFilter(b"windows_generic_MSG", adres) == (False, 0)
    assert k.nativeEventFilter(b"xcb_generic_event_t", adres) == (False, 0) and basildi == [1]
    k.kapat()
    assert u.silinen == [kisayol.KIMLIK] and not k.kayitli
    assert k.nativeEventFilter(b"windows_generic_MSG", adres) == (False, 0)
    # kısayol başka bir programdaysa kaydedilemez: uygulama kısayolsuz sürer
    k = kisayol.Kisayol(None, lambda: basildi.append(2), user32=_SahteUser32(False))
    m.message, m.wParam = kisayol.WM_HOTKEY, kisayol.KIMLIK
    assert not k.kayitli and k.nativeEventFilter(b"windows_generic_MSG", adres) == (False, 0) and basildi == [1]
    if sys.platform != "win32":                          # Windows dışında hiç kaydedilmez
        assert not kisayol.Kisayol(None, lambda: None).kayitli


def test_yeniden_baslatma_komutu(monkeypatch):
    program, arg = acilis.parcalar()
    assert arg and arg[0].endswith("pixel_kedi.py") and acilis.komut() == f'"{program}" "{arg[0]}"'
    monkeypatch.setattr(sys, "frozen", True, raising=False)
    monkeypatch.setattr(sys, "executable", r"C:\\Oyun\\Pixelcat.exe")
    assert acilis.parcalar() == (r"C:\\Oyun\\Pixelcat.exe", []) and acilis.komut() == r'"C:\\Oyun\\Pixelcat.exe"'


def test_ses_ana_dongyu_bekletmez(tmp_path, monkeypatch):
    """Ses ayrı bir iş parçacığında çalınır: ses aygıtı saniyelerce yanıt vermese de cal() hemen döner.
    Sırada en çok bir ses durur; üst üste gelen istekler atılır."""
    import threading
    import time
    from kedi import ses as ses_modulu
    dosya = tmp_path / "miyv.wav"
    dosya.write_bytes(b"RIFF")
    s = ses_modulu.Ses(dosya)
    assert s.dosyalar == [str(dosya)]
    calinan, serbest = [], threading.Event()

    def yavas_aygit(d):
        calinan.append((d, threading.current_thread().name))
        serbest.wait(5)

    monkeypatch.setattr(s, "_cal", yavas_aygit)
    t = time.monotonic()
    s.cal()
    assert time.monotonic() - t < .5                     # aygıt yanıt vermese de hemen döner
    bitis = time.monotonic() + 3
    while time.monotonic() < bitis and not calinan:
        time.sleep(.01)
    assert calinan == [(str(dosya), "ses")]              # ayrı iş parçacığında çalınıyor (ve aygıtta bekliyor)
    t = time.monotonic()
    for _ in range(6):                                   # biri sıraya girer, gerisi atılır
        s.cal()
    assert time.monotonic() - t < .5 and len(calinan) == 1
    serbest.set()
    bitis = time.monotonic() + 3
    while time.monotonic() < bitis and len(calinan) < 2:
        time.sleep(.01)
    time.sleep(.2)
    assert len(calinan) == 2                             # yalnızca sıradaki bir tanesi daha
    s.dosyalar = []
    s.cal()                                              # ses dosyası yoksa hiçbir şey olmaz
    assert len(calinan) == 2


def test_acilis_kaydi_kurulu_kedide_yalnizca_bozuksa_onarilir(tmp_path, monkeypatch):
    """Kurulum programıyla kurulan kedi her açılışta kayıt defterine yazmaz: açılış kaydını kurulum programı yazar.
    Kayıt yalnızca artık var olmayan bir programı gösteriyorsa onarılır. ZIP'ten çalışan kopyada eskisi gibi tazelenir."""
    from kedi import guncelle
    yazilan = []
    monkeypatch.setattr(acilis, "ayarla", lambda ac: yazilan.append(ac) or True)
    monkeypatch.setattr(acilis, "komut", lambda: '"C:\\yeni\\pythonw.exe" "C:\\yeni\\pixel_kedi.py"')
    var = tmp_path / "pythonw.exe"
    var.write_bytes(b"x")
    durum = {"kayit": None, "bicim": "kurulum"}
    monkeypatch.setattr(acilis, "kayitli", lambda: durum["kayit"])
    monkeypatch.setattr(guncelle, "kurulum_bicimi", lambda: durum["bicim"])
    acilis.guncelle()                                    # kayıt yok: dokunulmaz
    durum["kayit"] = acilis.komut()
    acilis.guncelle()                                    # kayıt doğru: dokunulmaz
    durum["kayit"] = f'"{var}" "C:\\baska\\pixel_kedi.py"'
    acilis.guncelle()                                    # farklı ama gösterdiği program duruyor: kurulu kedide dokunulmaz
    assert yazilan == []
    durum["kayit"] = f'"{tmp_path / "PixelKedi.exe"}" "C:\\eski\\pixel_kedi.py"'
    acilis.guncelle()                                    # gösterdiği program yok (eski başlatıcı): onarılır
    assert yazilan == [True]
    durum["bicim"], durum["kayit"] = "kaynak", f'"{var}" "C:\\baska\\pixel_kedi.py"'
    acilis.guncelle()                                    # ZIP'ten çalışan kopya: klasör taşındıysa tazelenir
    assert yazilan == [True, True]
