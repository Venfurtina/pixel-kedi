"""Hızlı gizleme kısayolu: Ctrl+Alt+K. Yalnızca Windows'ta, sistem genelinde dinlenir; başka bir
program aynı kısayolu almışsa kaydedilemez ve uygulama kısayolsuz çalışmaya devam eder.

Yalnızca bu tek tuş bileşimi dinlenir; başka hiçbir tuş vuruşu uygulamaya ulaşmaz."""
import sys

from PySide6.QtCore import QAbstractNativeEventFilter, QTimer

WM_HOTKEY = 0x0312
MOD_ALT, MOD_CONTROL, MOD_NOREPEAT = 0x1, 0x2, 0x4000
KIMLIK = 0x4B45
YAZI = "Ctrl+Alt+K"


class Kisayol(QAbstractNativeEventFilter):
    def __init__(self, qapp, cagri, user32=None):
        """cagri(): kısayola basılınca çağrılır. user32: denemeler için sahte Win32 arayüzü."""
        super().__init__()
        self.cagri = cagri
        self.kayitli = False
        self._u = user32
        if self._u is None and sys.platform == "win32":
            try:
                import ctypes
                self._u = ctypes.windll.user32
            except (ImportError, AttributeError, OSError):
                self._u = None
        if self._u is None:
            return
        try:
            self.kayitli = bool(self._u.RegisterHotKey(None, KIMLIK, MOD_CONTROL | MOD_ALT | MOD_NOREPEAT, ord("K")))
        except Exception:                       # kısayol olmadan da çalışılır
            self.kayitli = False
        if self.kayitli and qapp is not None:
            qapp.installNativeEventFilter(self)

    def nativeEventFilter(self, tur, mesaj):
        if self.kayitli and bytes(tur) == b"windows_generic_MSG":
            try:
                from ctypes import wintypes
                m = wintypes.MSG.from_address(int(mesaj))
                if m.message == WM_HOTKEY and m.wParam == KIMLIK:
                    # (iş, yerel ileti süzgecinin içinde değil, bir sonraki olay turunda yapılır)
                    QTimer.singleShot(0, self.cagri)
                    return True, 0
            except Exception:
                pass
        return False, 0

    def kapat(self):
        if self.kayitli:
            try:
                self._u.UnregisterHotKey(None, KIMLIK)
            except Exception:
                pass
            self.kayitli = False
