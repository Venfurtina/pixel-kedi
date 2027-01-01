"""Kısa "miyv" sesini çalar. Ek kütüphane gerektirmez: Windows'ta winsound,
macOS'ta afplay, Linux'ta paplay/aplay kullanılır; hiçbiri yoksa sessiz kalır."""
import queue
import random
import shutil
import subprocess
import sys
import threading

from .sprite import ASSETS


class Ses:
    def __init__(self, ozel=None):
        """ozel: kullanıcının seçtiği WAV dosyasının yolu (varsa hazır seslerin yerine o çalınır)."""
        self.ozel = ozel
        self._komut = None
        if sys.platform == "darwin":
            self._komut = shutil.which("afplay")
        elif sys.platform != "win32":
            self._komut = shutil.which("paplay") or shutil.which("aplay")
        # Ses ayrı bir iş parçacığında çalınır: ses aygıtı geç uyanırsa (Bluetooth kulaklık, uzak masaüstü) ya da
        # antivirüs dosyayı tararsa kedinin döngüsü beklemez. Sırada en çok bir ses durur; fazlası atılır.
        self._sira = queue.Queue(maxsize=1)
        self._is = None
        self.yenile()

    def yenile(self):
        if self.ozel is not None and self.ozel.exists():
            self.dosyalar = [str(self.ozel)]
        else:
            self.dosyalar = [str(d) for d in sorted(ASSETS.glob("miyv*.wav"))]

    def cal(self):
        if not self.dosyalar:
            return
        if self._is is None or not self._is.is_alive():
            self._is = threading.Thread(target=self._calici, name="ses", daemon=True)
            self._is.start()
        try:
            self._sira.put_nowait(random.choice(self.dosyalar))
        except queue.Full:                               # bir ses zaten sırada: bu istek atılır
            pass

    def _calici(self):
        while True:
            dosya = self._sira.get()
            try:
                self._cal(dosya)
            except Exception:
                pass

    def _cal(self, dosya):
        if sys.platform == "win32":
            import winsound
            winsound.PlaySound(dosya, winsound.SND_FILENAME | winsound.SND_NODEFAULT)
        elif self._komut:
            sys.audit("pixelkedi.ses", self._komut)
            subprocess.run([self._komut, dosya], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=15)
