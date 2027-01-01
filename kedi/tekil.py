"""Tek kedi: aynı anda yalnızca bir Pixel Kedi çalışır.

Kedi ikinci kez açılırsa yeni açılan, eskisinin yerini alır: eskisinden kapanmasını ister, birkaç saniye
bekler; eskisi yanıt vermiyorsa (takılmışsa) onu sonlandırır. Kullanıcı için "yeniden açmak" her zaman
"yeniden başlatmak" demektir; ekranda iki kedi birikmez.

Çalışan kedi `kapanmali()` ile yarım saniyede bir sorar: yerime yenisi mi geldi? Geldiyse hemen kapanır.

Windows'ta adlandırılmış bir kilit (mutex) ve bir olay (event) kullanılır; ikisi de oturuma özeldir.
Takılmış bir kediyi sonlandırmadan önce, o numaralı sürecin gerçekten bir Pixel Kedi olduğu ayrı bir
kimlik kilidiyle doğrulanır (süreç numaraları yeniden kullanılabilir). Öbür sistemlerde kilit dosyası
ve SIGTERM kullanılır."""
import os
import sys
import time
from pathlib import Path

SABIR = 4.0              # eski kedinin kendiliğinden kapanması için beklenen süre (sn)
PID_DOSYASI = "calisan.pid"


def _pid_oku(yol):
    try:
        return int(Path(yol).read_text("ascii").strip())
    except (OSError, ValueError):
        return None


def _pid_yaz(yol):
    try:
        Path(yol).parent.mkdir(parents=True, exist_ok=True)
        Path(yol).write_text(str(os.getpid()), "ascii")
    except OSError:
        pass


class _Windows:
    KILIT = "Local\\PixelKedi.Tekil"
    KAPAN = "Local\\PixelKedi.Kapan"
    KIMLIK = "Local\\PixelKedi.Surec.{}"

    def __init__(self, klasor):
        import ctypes
        from ctypes import wintypes
        k = self.k = ctypes.WinDLL("kernel32", use_last_error=True)
        k.CreateMutexW.restype, k.CreateMutexW.argtypes = wintypes.HANDLE, [ctypes.c_void_p, wintypes.BOOL, wintypes.LPCWSTR]
        k.OpenMutexW.restype, k.OpenMutexW.argtypes = wintypes.HANDLE, [wintypes.DWORD, wintypes.BOOL, wintypes.LPCWSTR]
        k.CreateEventW.restype = wintypes.HANDLE
        k.CreateEventW.argtypes = [ctypes.c_void_p, wintypes.BOOL, wintypes.BOOL, wintypes.LPCWSTR]
        k.WaitForSingleObject.restype, k.WaitForSingleObject.argtypes = wintypes.DWORD, [wintypes.HANDLE, wintypes.DWORD]
        k.SetEvent.argtypes = k.ResetEvent.argtypes = k.CloseHandle.argtypes = [wintypes.HANDLE]
        k.OpenProcess.restype, k.OpenProcess.argtypes = wintypes.HANDLE, [wintypes.DWORD, wintypes.BOOL, wintypes.DWORD]
        k.TerminateProcess.argtypes = [wintypes.HANDLE, wintypes.UINT]
        k.ReleaseMutex.argtypes = [wintypes.HANDLE]
        self.pid_dosyasi = Path(klasor) / PID_DOSYASI
        self.kilit = k.CreateMutexW(None, False, self.KILIT)
        self.olay = k.CreateEventW(None, True, False, self.KAPAN)      # elle sıfırlanan olay: "yenisi geldi, kapan"
        self.kimlik = None

    def _kilidi_al(self, sure):
        """Kilidi `sure` saniye içinde alabildi mi? (Sahibi öldüyse de alınmış sayılır.)"""
        return bool(self.kilit) and self.k.WaitForSingleObject(self.kilit, int(sure * 1000)) in (0x0, 0x80)

    def al(self, mesgul=None):
        """Tek kedi olmayı dener. "ilk": başka kedi yoktu; "devraldi": eskisinin yerini aldı; "alamadi".
        "bekledi": eski kedi şu an güncelleme kuruyor (mesgul() doğru); ona dokunulmaz, kilit de alınmaz:
        kurulum bitince kendisi yeniden açılacaktır, bu kopya çekilmelidir."""
        if not self.kilit:                               # kilit oluşturulamadı (izin yok): beklemeden vazgeçilir
            return "alamadi"
        sonuc = "ilk"
        if not self._kilidi_al(0):
            sonuc = "devraldi"
            # Eskisinden kapanmasını iste. İstek yinelenir: aynı anda birkaç kopya açıldıysa kilidi yeni alan kopya
            # olayı sıfırlar ve o an yapılmış bir istek kaybolabilir.
            bitis, alindi = time.monotonic() + SABIR, False
            while not alindi and time.monotonic() < bitis:
                self.k.SetEvent(self.olay)
                alindi = self._kilidi_al(.5)
            if not alindi:
                if mesgul is not None and mesgul():      # yanıt vermiyor değil, güncelleme kuruyor: sonlandırılmaz
                    self.k.ResetEvent(self.olay)
                    return "bekledi"
                self._sonlandir()                        # yanıt vermiyor: sonlandır
                if not self._kilidi_al(3.):
                    sonuc = "alamadi"
        if sonuc == "alamadi":                           # kilit bizde değil: kaydı, kilidi tutan kedininki olarak bırak
            return sonuc
        self._bizde = True
        self.k.ResetEvent(self.olay)
        self.kimlik = self.k.CreateMutexW(None, False, self.KIMLIK.format(os.getpid()))
        _pid_yaz(self.pid_dosyasi)
        return sonuc

    def birak(self):
        """Düzgün kapanışta kilidi bırakır: hemen ardından açılan kedi beklemeden alır (bizi sonlandırmasına gerek
        kalmaz). al() ile aynı iş parçacığından çağrılmalıdır."""
        if getattr(self, "_bizde", False):
            self._bizde = False
            try:
                self.k.ReleaseMutex(self.kilit)
            except Exception:
                pass

    def _sonlandir(self):
        pid = _pid_oku(self.pid_dosyasi)
        if not pid or pid == os.getpid():
            return
        kimlik = self.k.OpenMutexW(0x00100000, False, self.KIMLIK.format(pid))      # SYNCHRONIZE
        if not kimlik:                                   # o numaralı süreç bir Pixel Kedi değil (ya da çoktan kapanmış)
            return
        self.k.CloseHandle(kimlik)
        surec = self.k.OpenProcess(0x0001, False, pid)   # PROCESS_TERMINATE
        if surec:
            self.k.TerminateProcess(surec, 1)
            self.k.CloseHandle(surec)

    def kapanmali(self):
        """Yerime yeni bir kedi mi açıldı?"""
        return bool(self.olay) and self.k.WaitForSingleObject(self.olay, 0) == 0


class _Dosya:
    """Windows dışı sistemler: kilit dosyası; eskisine SIGTERM gönderilir, yanıt vermezse SIGKILL."""

    def __init__(self, klasor):
        self.klasor = Path(klasor)
        self.pid_dosyasi = self.klasor / PID_DOSYASI
        self._dosya = None
        self._kapan = False

    def _kilidi_al(self, sure):
        import fcntl
        bitis = time.monotonic() + sure
        while True:
            try:
                fcntl.flock(self._dosya, fcntl.LOCK_EX | fcntl.LOCK_NB)
                return True
            except OSError:
                if time.monotonic() >= bitis:
                    return False
                time.sleep(.05)

    @staticmethod
    def _bizim(pid):
        """O numaralı süreç gerçekten bir Pixel Kedi mi?"""
        try:
            komut = Path(f"/proc/{pid}/cmdline").read_bytes().replace(b"\0", b" ")
        except OSError:
            return False
        return b"pixel_kedi" in komut or b"-m kedi" in komut

    def _sahip(self):
        """Kilidi tutan kedinin süreç numarası (kayıtlı numara gerçekten bir Pixel Kedi'ye aitse)."""
        pid = _pid_oku(self.pid_dosyasi)
        return pid if pid and pid != os.getpid() and self._bizim(pid) else None

    def al(self, mesgul=None):
        import signal
        self.klasor.mkdir(parents=True, exist_ok=True)
        self._dosya = open(self.klasor / "calisan.kilit", "a+")
        sonuc = "ilk"
        if not self._kilidi_al(0):
            sonuc, alindi = "devraldi", False
            for _ in range(3):                           # (kilidi tutan değişebilir: aynı anda birkaç kopya açıldıysa)
                pid = self._sahip()
                if pid is not None:
                    try:
                        os.kill(pid, signal.SIGTERM)     # kapanmasını iste
                    except OSError:
                        pass
                alindi = self._kilidi_al(SABIR)
                if alindi:
                    break
                if mesgul is not None and mesgul():      # yanıt vermiyor değil, güncelleme kuruyor: sonlandırılmaz
                    self._dosya.close()
                    self._dosya = None
                    return "bekledi"
                yeni = self._sahip()
                if yeni is not None and yeni != pid:     # bu arada kilidi başka bir kopya almış: ondan da istenir
                    continue
                if yeni is not None:
                    try:
                        os.kill(yeni, signal.SIGKILL)    # yanıt vermiyor: sonlandır
                    except OSError:
                        pass
                alindi = self._kilidi_al(3.)
                if alindi:
                    break
            if not alindi:                               # kilit bizde değil: kaydı, kilidi tutan kedininki olarak bırak
                return "alamadi"
        _pid_yaz(self.pid_dosyasi)
        signal.signal(signal.SIGTERM, lambda *_: setattr(self, "_kapan", True))
        return sonuc

    def birak(self):
        """Düzgün kapanışta kilidi bırakır: hemen ardından açılan kedi beklemeden alır."""
        f, self._dosya = self._dosya, None
        if f is not None:
            try:
                f.close()
            except OSError:
                pass

    def kapanmali(self):
        return self._kapan


def Tekil(klasor):
    """klasor: ayarların durduğu klasör (süreç numarası orada saklanır)."""
    return _Windows(klasor) if sys.platform == "win32" else _Dosya(klasor)
