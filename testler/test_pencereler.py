"""Windows pencere okuyucusunu sahte bir user32/dwmapi ile dener (Windows dışında da çalışır).

Gerçek Win32 çağrılarının yerini tutmaz; süzme mantığındaki hataları yakalamak içindir.
"""
import ctypes
import importlib
import os
import sys
from ctypes import wintypes


class _Islev:
    def __init__(self, fn):
        self.fn = fn

    def __call__(self, *a):
        return self.fn(*a)


def _sahte_windows(pencereler):
    """pencereler: {hwnd: dict(gorunur, kucuk, ex, baslik, pid, sinif, kutu, gizli)}"""
    P = pencereler

    def rect_yaz(hedef, k):
        r = hedef._obj
        r.left, r.top, r.right, r.bottom = k

    def dwm(hwnd, oz, hedef, boy):
        if oz == 14:
            hedef._obj.value = P[hwnd].get("gizli", 0)
        elif oz == 9:
            rect_yaz(hedef, P[hwnd]["kutu"])
        return 0

    def sinif(hwnd, tampon, n):
        tampon.value = P[hwnd].get("sinif", "Notepad")
        return 1

    def pid(hwnd, hedef):
        hedef._obj.value = P[hwnd].get("pid", 4242)
        return 1

    def bul(ust, sonraki, sinif, baslik):                # FindWindowExW: aynı sınıftan sıradaki pencere
        adaylar = [h for h in P if P[h].get("sinif") == sinif]
        if sonraki is None:
            return adaylar[0] if adaylar else None
        i = adaylar.index(sonraki)
        return adaylar[i + 1] if i + 1 < len(adaylar) else None

    class User32:
        FindWindowExW = _Islev(bul)
        EnumWindows = _Islev(lambda geri, lp: [geri(h, lp) for h in P] and 1)
        IsWindowVisible = _Islev(lambda h: P[h].get("gorunur", 1))
        IsIconic = _Islev(lambda h: P[h].get("kucuk", 0))
        GetWindowTextLengthW = _Islev(lambda h: len(P[h].get("baslik", "x")))
        GetWindowLongW = _Islev(lambda h, i: P[h].get("ex", 0))
        GetClassNameW = _Islev(sinif)
        GetWindowRect = _Islev(lambda h, hedef: rect_yaz(hedef, P[h]["kutu"]) or 1)
        GetWindowThreadProcessId = _Islev(pid)

    class Dwm:
        DwmGetWindowAttribute = _Islev(dwm)

    return User32, Dwm


def test_windows_suzgeci(monkeypatch):
    P = {
        10: dict(kutu=(100, 100, 900, 700)),                      # normal pencere
        11: dict(kutu=(0, 0, 500, 400), kucuk=1),                 # simge durumunda
        12: dict(kutu=(0, 0, 500, 400), gorunur=0),               # gizli
        13: dict(kutu=(0, 0, 500, 400), ex=0x80),                 # araç penceresi
        14: dict(kutu=(0, 0, 500, 400), baslik=""),               # başlıksız yardımcı pencere
        15: dict(kutu=(0, 0, 500, 400), pid=os.getpid()),         # kedinin kendi penceresi
        16: dict(kutu=(0, 1040, 1920, 1080), sinif="Shell_TrayWnd"),   # görev çubuğu
        17: dict(kutu=(0, 0, 500, 400), gizli=2),                 # başka sanal masaüstünde
        18: dict(kutu=(0, 0, 50, 30)),                            # çok küçük
        19: dict(kutu=(-8, -8, 1928, 1048)),                      # ekranı kaplamış pencere
    }
    u, d = _sahte_windows(P)
    monkeypatch.setattr(sys, "platform", "win32")
    monkeypatch.setattr(ctypes, "WinDLL", lambda ad, **k: u if ad == "user32" else d, raising=False)
    monkeypatch.setattr(ctypes, "WINFUNCTYPE", ctypes.CFUNCTYPE, raising=False)
    sys.modules.pop("kedi.pencereler", None)
    try:
        m = importlib.import_module("kedi.pencereler")
        assert m.pencereler() == [(10, 100, 100, 900, 700), (19, -8, -8, 1928, 1048)]
        assert m.kutu(10) == (100, 100, 900, 700)
        assert m.kutu(11) is None and m.kutu(12) is None        # simge durumunda / gizli
        P[10]["kutu"] = (130, 90, 930, 690)                     # pencere taşındı
        assert m.kutu(10) == (130, 90, 930, 690)
        P[20] = dict(kutu=(1920, 1040, 3840, 1080), sinif="Shell_SecondaryTrayWnd")
        assert m.gorev_cubuklari() == [(0, 1040, 1920, 1080), (1920, 1040, 3840, 1080)]
        P[16]["kutu"] = (0, 1078, 1920, 1126)                   # otomatik gizlendi
        assert m.gorev_cubuklari()[0] == (0, 1078, 1920, 1126)
    finally:
        sys.modules.pop("kedi.pencereler", None)
    assert wintypes.RECT


if __name__ == "__main__":
    class _MP:                                    # pytest olmadan da çalışsın
        def __init__(self):
            self.geri = []

        def setattr(self, nesne, ad, deger, raising=True):
            self.geri.append((nesne, ad, getattr(nesne, ad, None), hasattr(nesne, ad)))
            setattr(nesne, ad, deger)

        def undo(self):
            for nesne, ad, eski, vardi in reversed(self.geri):
                setattr(nesne, ad, eski) if vardi else delattr(nesne, ad)

    mp = _MP()
    try:
        test_windows_suzgeci(mp)
    finally:
        mp.undo()
    print("tamam")
