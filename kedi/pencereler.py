"""Açık pencerelerin ekrandaki yerlerini işletim sisteminden okur.

pencereler() -> [(kimlik, sol, üst, sağ, alt)]  fiziksel piksel, en üstteki pencere ilk sırada.
kutu(kimlik) -> tek bir pencerenin kutusu (görünmüyorsa None); kedi bir pencerenin üstündeyken
               o pencerenin kıpırdayıp kıpırdamadığını her adımda ucuzca yoklamak için.
Windows'ta Win32 (ctypes), Linux/X11'de python-xlib kullanılır; desteklenmeyen
ortamlarda boş liste döner ve kedi yalnızca zeminde ve ekran kenarlarında yaşar.
"""
import os
import sys

if sys.platform == "win32":
    import ctypes
    from ctypes import wintypes

    _u = ctypes.WinDLL("user32", use_last_error=True)
    try:
        _dwm = ctypes.WinDLL("dwmapi")
        _dwm.DwmGetWindowAttribute.argtypes = [wintypes.HWND, wintypes.DWORD, ctypes.c_void_p, wintypes.DWORD]
        _dwm.DwmGetWindowAttribute.restype = ctypes.c_long
    except (OSError, AttributeError):
        _dwm = None
    _GERI = ctypes.WINFUNCTYPE(wintypes.BOOL, wintypes.HWND, wintypes.LPARAM)
    _u.EnumWindows.argtypes = [_GERI, wintypes.LPARAM]
    _u.EnumWindows.restype = wintypes.BOOL
    for _ad in ("IsWindowVisible", "IsIconic", "GetWindowTextLengthW", "IsZoomed"):
        getattr(_u, _ad).argtypes = [wintypes.HWND]
        getattr(_u, _ad).restype = ctypes.c_int
    _u.GetWindowLongW.argtypes = [wintypes.HWND, ctypes.c_int]
    _u.GetWindowLongW.restype = ctypes.c_long
    _u.GetClassNameW.argtypes = [wintypes.HWND, wintypes.LPWSTR, ctypes.c_int]
    _u.GetWindowRect.argtypes = [wintypes.HWND, ctypes.POINTER(wintypes.RECT)]
    _u.GetWindowThreadProcessId.argtypes = [wintypes.HWND, ctypes.POINTER(wintypes.DWORD)]
    _u.GetWindowThreadProcessId.restype = wintypes.DWORD

    _GWL_EXSTYLE, _WS_EX_TOOLWINDOW, _WS_EX_TRANSPARENT = -20, 0x80, 0x20
    _DWMWA_EXTENDED_FRAME_BOUNDS, _DWMWA_CLOAKED = 9, 14
    # masaüstü, görev çubuğu ve başlat menüsü gibi kabuk pencereleri
    _ATLA = {"Progman", "WorkerW", "Shell_TrayWnd", "Shell_SecondaryTrayWnd", "NotifyIconOverflowWindow",
             "Windows.UI.Core.CoreWindow", "XamlExplorerHostIslandWindow", "TopLevelWindowForOverflowXamlIsland"}

    def _kutu(hwnd):
        k, tamam = wintypes.RECT(), False
        if _dwm is not None:        # gölge payı olmadan, görünen çerçeve
            tamam = _dwm.DwmGetWindowAttribute(hwnd, _DWMWA_EXTENDED_FRAME_BOUNDS,
                                               ctypes.byref(k), ctypes.sizeof(k)) == 0
        if not tamam and not _u.GetWindowRect(hwnd, ctypes.byref(k)):
            return None
        return k.left, k.top, k.right, k.bottom

    def kutu(kimlik):
        try:
            if not _u.IsWindowVisible(kimlik) or _u.IsIconic(kimlik):
                return None
            return _kutu(kimlik)
        except Exception:
            return None

    def buyutulmus(kimlik):
        """Ekranı kaplayacak biçimde büyütülmüş, başlık çubuğu duran sıradan bir pencere mi? (Görev çubuğu kendiliğinden
        gizleniyorsa böyle bir pencere de bütün ekranı kaplar; ama tam ekran bir oyun ya da video değildir.)"""
        try:
            return bool(_u.IsZoomed(kimlik)) and _u.GetWindowLongW(kimlik, -16) & 0x00C00000 == 0x00C00000    # WS_CAPTION
        except Exception:
            return False

    _u.FindWindowExW.argtypes = [wintypes.HWND, wintypes.HWND, wintypes.LPCWSTR, wintypes.LPCWSTR]
    _u.FindWindowExW.restype = wintypes.HWND

    def gorev_cubuklari():
        """Görev çubuklarının (birincil ve öbür ekranlardaki) o anki kutuları. Otomatik gizlenen çubuk
        kayarken kutusu da değişir; zemin bunu izler."""
        sonuc = []
        try:
            for sinif in ("Shell_TrayWnd", "Shell_SecondaryTrayWnd"):
                h = None
                for _ in range(16):
                    h = _u.FindWindowExW(None, h, sinif, None)
                    if not h:
                        break
                    k = wintypes.RECT()
                    if _u.IsWindowVisible(h) and _u.GetWindowRect(h, ctypes.byref(k)):
                        sonuc.append((k.left, k.top, k.right, k.bottom))
        except Exception:
            pass
        return sonuc

    def pencereler():
        sonuc, ben = [], os.getpid()

        def geri(hwnd, _):
            try:
                if not hwnd or not _u.IsWindowVisible(hwnd) or _u.IsIconic(hwnd):
                    return True
                # Kendi pencerelerimiz en başta elenir: aşağıdaki başlık uzunluğu sorgusu kendi sürecimizin
                # pencerelerine ileti gönderir (başka süreçlerinkilere göndermez); kendi penceremize ileti
                # göndermek, o pencere yanıt vermiyorsa bizi de bekletirdi.
                pid = wintypes.DWORD()
                _u.GetWindowThreadProcessId(hwnd, ctypes.byref(pid))
                if pid.value == ben:
                    return True
                # araç pencereleri ve tıklamayı geçiren kaplamalar (oyun/ekran kartı katmanları) sayılmaz
                if _u.GetWindowLongW(hwnd, _GWL_EXSTYLE) & (_WS_EX_TOOLWINDOW | _WS_EX_TRANSPARENT):
                    return True
                if _u.GetWindowTextLengthW(hwnd) == 0:
                    return True
                sinif = ctypes.create_unicode_buffer(128)
                _u.GetClassNameW(hwnd, sinif, 128)
                if sinif.value in _ATLA:
                    return True
                if _dwm is not None:
                    gizli = wintypes.DWORD()        # başka sanal masaüstündeki ya da askıdaki pencereler
                    if _dwm.DwmGetWindowAttribute(hwnd, _DWMWA_CLOAKED, ctypes.byref(gizli), 4) == 0 and gizli.value:
                        return True
                k = _kutu(hwnd)
                if k is not None and k[2] - k[0] >= 120 and k[3] - k[1] >= 60:
                    sonuc.append((int(hwnd),) + k)
            except Exception:
                pass
            return True

        try:
            _u.EnumWindows(_GERI(geri), 0)      # en üstteki pencereden alta doğru sıralar
        except Exception:
            return []
        return sonuc

elif sys.platform.startswith("linux"):
    try:
        from Xlib import X, display as _xdisplay
        _d = _xdisplay.Display()
    except Exception:
        _d = None

    def _oku(w, ad):
        p = w.get_full_property(_d.intern_atom(ad), X.AnyPropertyType)
        return list(p.value) if p is not None else []

    def _kutu(w):
        g, k = w.get_geometry(), w.translate_coords(_d.screen().root, 0, 0)
        x, y = -k.x, -k.y
        c = (_oku(w, "_NET_FRAME_EXTENTS") + [0, 0, 0, 0])[:4]      # sol, sağ, üst, alt
        return x - c[0], y - c[2], x + g.width + c[1], y + g.height + c[3]

    def kutu(kimlik):
        if _d is None:
            return None
        try:
            w = _d.create_resource_object("window", kimlik)
            if w.get_attributes().map_state != X.IsViewable:
                return None
            return _kutu(w)
        except Exception:
            return None

    def _x11():
        kok, A = _d.screen().root, _d.intern_atom
        liste = kok.get_full_property(A("_NET_CLIENT_LIST_STACKING"), X.AnyPropertyType)
        if liste is None:
            return []
        ben, sonuc = os.getpid(), []
        gizli = A("_NET_WM_STATE_HIDDEN")
        atla = {A("_NET_WM_WINDOW_TYPE_DOCK"), A("_NET_WM_WINDOW_TYPE_DESKTOP")}
        for wid in reversed(list(liste.value)):
            try:
                w = _d.create_resource_object("window", wid)
                if w.get_attributes().map_state != X.IsViewable:
                    continue
                if gizli in _oku(w, "_NET_WM_STATE") or atla & set(_oku(w, "_NET_WM_WINDOW_TYPE")):
                    continue
                if ben in _oku(w, "_NET_WM_PID"):
                    continue
                sonuc.append((int(wid),) + _kutu(w))
            except Exception:
                continue
        return sonuc

    def pencereler():
        if _d is None:
            return []
        try:
            return _x11()
        except Exception:
            return []

    def buyutulmus(kimlik):
        """(Yalnızca Windows'ta anlamlıdır.)"""
        return False

    def gorev_cubuklari():
        return []

else:
    def pencereler():
        return []

    def buyutulmus(kimlik):
        return False

    def kutu(kimlik):
        return None

    def gorev_cubuklari():
        return []
