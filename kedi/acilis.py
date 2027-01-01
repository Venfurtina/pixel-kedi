"""Windows açılışında kendiliğinden başlama (kullanıcının "Run" kayıt anahtarı; yönetici izni gerekmez)."""
import os
import sys
from pathlib import Path

ANAHTAR = r"Software\Microsoft\Windows\CurrentVersion\Run"
AD = "PixelKedi"


def destekli():
    return sys.platform == "win32"


def parcalar():
    """Kediyi başlatan program ve argümanları: derlenmiş .exe ise kendisi; değilse pythonw + pixel_kedi.py
    (kurulum programıyla kurulduysa kendi klasöründeki pythonw). Eski kurulumlar kediyi adı değiştirilmiş
    bir kopyayla (PixelKedi.exe) açardı; öyle açıldıysa aynı programla yeniden açılır."""
    if getattr(sys, "frozen", False):
        return sys.executable, []
    kok = Path(__file__).resolve().parent.parent
    py = Path(sys.executable)
    if py.stem.lower() in ("python", "python3"):        # konsollu python: penceresiz eşi varsa o
        pyw = py.with_name("pythonw.exe")
        py = pyw if pyw.exists() else py
    return str(py), [str(kok / "pixel_kedi.py")]


def komut():
    """Aynı şey, tek satırlık komut olarak (Windows açılış kaydına yazılır)."""
    program, arg = parcalar()
    return " ".join(f'"{x}"' for x in [program] + arg)


def _winreg():
    import winreg
    return winreg


def kayitli():
    """Kayıtlı komut (yoksa None)."""
    if not destekli():
        return None
    w = _winreg()
    try:
        with w.OpenKey(w.HKEY_CURRENT_USER, ANAHTAR) as k:
            return w.QueryValueEx(k, AD)[0]
    except OSError:
        return None


def acik():
    return kayitli() is not None


def ayarla(ac):
    if not destekli():
        return False
    w = _winreg()
    try:
        with w.OpenKey(w.HKEY_CURRENT_USER, ANAHTAR, 0, w.KEY_SET_VALUE) as k:
            if ac:
                w.SetValueEx(k, AD, 0, w.REG_SZ, komut())
            else:
                try:
                    w.DeleteValue(k, AD)
                except FileNotFoundError:
                    pass
        return True
    except OSError:
        return False


def simgeleri_yenile():
    """Windows'a kısayol simgelerini yeniden okumasını söyler. (Simge dosyası bir güncellemeyle değiştiğinde
    Windows önbelleğindeki eski resmi göstermeyi sürdürebilir.)"""
    if not destekli():
        return False
    try:
        import ctypes
        ctypes.windll.shell32.SHChangeNotify(0x08000000, 0x0000, None, None)     # SHCNE_ASSOCCHANGED, SHCNF_IDLIST
        return True
    except Exception:
        return False


def guncelle():
    """Açıksa ve klasör taşınmış ya da .exe'ye geçilmişse komutu tazeler."""
    eski = kayitli()
    if eski is None or eski == komut():
        return
    from . import guncelle as _g
    if _g.kurulum_bicimi() == "kurulum":
        # Kurulu kedide kaydı kurulum programı yazar; uygulama her açılışta kayıt defterine yazmaz. Tek ayrıcalık:
        # kayıt artık var olmayan bir programı gösteriyorsa (eski sürümün başlatıcısı gibi) onarılır.
        hedef = eski.split('"')[1] if eski.count('"') >= 2 else eski.split(" ")[0]
        if os.path.isfile(hedef):
            return
    ayarla(True)
