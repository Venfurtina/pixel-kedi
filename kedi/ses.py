"""Kısa "miyv" sesini çalar. Ek kütüphane gerektirmez: Windows'ta winsound,
macOS'ta afplay, Linux'ta paplay/aplay kullanılır; hiçbiri yoksa sessiz kalır."""
import random
import shutil
import subprocess
import sys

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
        self.yenile()

    def yenile(self):
        if self.ozel is not None and self.ozel.exists():
            self.dosyalar = [str(self.ozel)]
        else:
            self.dosyalar = [str(d) for d in sorted(ASSETS.glob("miyv*.wav"))]

    def cal(self):
        if not self.dosyalar:
            return
        dosya = random.choice(self.dosyalar)
        try:
            if sys.platform == "win32":
                import winsound
                winsound.PlaySound(dosya, winsound.SND_FILENAME | winsound.SND_ASYNC | winsound.SND_NODEFAULT)
            elif self._komut:
                subprocess.Popen([self._komut, dosya], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        except Exception:
            pass
