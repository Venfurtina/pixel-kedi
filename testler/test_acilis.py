"""Windows açılış kaydını sahte bir winreg ile dener."""
import sys
import types

from kedi import acilis


class _Anahtar:
    def __enter__(self):
        return self

    def __exit__(self, *a):
        return False


def _sahte_winreg(depo):
    w = types.SimpleNamespace(HKEY_CURRENT_USER=1, KEY_SET_VALUE=2, REG_SZ=1)
    w.OpenKey = lambda kok, yol, *a: _Anahtar()

    def oku(k, ad):
        if ad not in depo:
            raise FileNotFoundError(ad)
        return depo[ad], 1

    def sil(k, ad):
        if ad not in depo:
            raise FileNotFoundError(ad)
        del depo[ad]

    w.QueryValueEx = oku
    w.SetValueEx = lambda k, ad, _, tur, deger: depo.__setitem__(ad, deger)
    w.DeleteValue = sil
    return w


def test_acilis(monkeypatch):
    depo = {}
    monkeypatch.setattr(sys, "platform", "win32")
    monkeypatch.setattr(acilis, "_winreg", lambda: _sahte_winreg(depo))
    assert acilis.destekli() and not acilis.acik()
    assert acilis.ayarla(True) and acilis.acik()
    k = depo["PixelKedi"]
    assert k.startswith('"') and k.endswith('pixel_kedi.py"') and "kedi" in k      # betik sürümü
    acilis.guncelle()
    assert depo["PixelKedi"] == k
    depo["PixelKedi"] = '"C:\\\\eski\\\\yer\\\\pythonw.exe" "C:\\\\eski\\\\yer\\\\pixel_kedi.py"'
    acilis.guncelle()                                  # klasör taşınmış: komut tazelenir
    assert depo["PixelKedi"] == k
    monkeypatch.setattr(sys, "frozen", True, raising=False)   # derlenmiş .exe: komut exe'nin kendisi
    acilis.guncelle()
    assert depo["PixelKedi"] == f'"{sys.executable}"'
    assert acilis.ayarla(False) and not acilis.acik() and depo == {}
    assert acilis.ayarla(False)                        # zaten kapalıyken kapatmak hata vermez
    acilis.guncelle()
    assert depo == {}                                  # kapalıyken kendiliğinden açılmaz


def test_desteklenmeyen_sistem(monkeypatch):
    monkeypatch.setattr(sys, "platform", "linux")
    assert not acilis.destekli() and not acilis.acik() and acilis.ayarla(True) is False
