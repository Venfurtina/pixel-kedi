"""Güncelleme kurtarıcısı: yarım kalan ya da açılmayan bir güncellemeyi geri alır.

Yalnızca Python'un kendi kitaplığını kullanır ve paketin geri kalanına bağlı değildir. Başlatıcı
(pixel_kedi.py) bu dosyayı tek başına yükler; böylece yeni sürümün öbür dosyaları bozuk olsa bile
eski sürüm geri getirilebilir.

Güncelleyici (kedi/guncelle.py) dosyalara dokunmadan önce `.guncelleme/islem.json` yazar: hangi
dosyaların yedeği alındı, hangileri yeni eklendi. Kurulum bitince `.guncelleme/deneme.json` yazılır.
Yeni sürüm açılıp birkaç saniye sorunsuz çalışınca ikisi de silinir (guncelle.onayla). Açılışta:

- islem.json var, deneme.json yok: kurulum yarıda kalmış (elektrik kesintisi gibi) -> geri al
- deneme.json var ve yeni sürüm bir önceki açılışta kendini onaylayamamış -> geri al, o sürümü atla
- deneme.json var ve ilk açılış -> sayacı artır, yeni sürümü dene

Aynı anda iki kopya açılırsa (kedi yanıt vermiyor sanılıp yeniden açılırsa) birbirlerini bozmazlar:
- Dosyalar yerine konurken güncelleme kilidi (`.guncelleme/kilit`) tutulur. Açılan kopya, kurulum bitene
  kadar bekler; yarım hâldeki dosyalara bakıp "yarıda kalmış" diye geri almaz.
- Yeni sürümü deneyen kopya süreç numarasını yazar. O kopya hâlâ çalışıyorken açılan ikinci kopya
  "onaylayamamış" saymaz; geri alma yalnızca deneyen kopya kapanmışsa yapılır.
- Antivirüs yeni yazılan dosyaları tararken Windows o dosyaya kısa süre dokundurmaz; dosya işlemleri
  kısa aralarla yeniden denenir (`yeniden`)."""
import json
import os
import shutil
import sys
import time

CALISMA = ".guncelleme"          # uygulama klasöründe güncelleyicinin çalışma klasörü
ISLEM, DENEME, ATLA, YEDEK = "islem.json", "deneme.json", "atla.json", "yedek"
KILIT = "kilit"                  # güncelleme kilidi: dosyalar yerine konurken tutulur
KILIT_BEKLEME = 120.             # açılışta, başka bir kopyanın kurulumunun bitmesi en çok bu kadar beklenir (saniye)
DENEME_SURESI = 120.             # yeni sürümü deneyen kopyanın kendini onaylaması için tanınan süre (saniye)
SABIR = 4.                       # bir dosya işlemi "izin yok" derse en çok bu kadar süre yeniden denenir (saniye)


def yeniden(islev, *a, sure=None, **kw):
    """Dosya işlemini yapar; başka bir program (çoğunlukla dosyayı tarayan antivirüs) o an dosyayı tutuyorsa
    kısa aralarla yeniden dener. Süre dolunca asıl hatayı verir."""
    bitis = time.monotonic() + (SABIR if sure is None else sure)
    while True:
        try:
            return islev(*a, **kw)
        except OSError as e:
            gecici = isinstance(e, PermissionError) or getattr(e, "winerror", None) in (32, 33)
            if not gecici or time.monotonic() >= bitis:
                raise
            time.sleep(.15)


def surec_acik(pid):
    """O numaralı süreç hâlâ çalışıyor mu?"""
    if not isinstance(pid, int) or isinstance(pid, bool) or pid <= 0:
        return False
    if pid == os.getpid():
        return True
    if sys.platform == "win32":
        import ctypes
        from ctypes import wintypes
        k = ctypes.WinDLL("kernel32", use_last_error=True)
        k.OpenProcess.restype, k.OpenProcess.argtypes = wintypes.HANDLE, [wintypes.DWORD, wintypes.BOOL, wintypes.DWORD]
        k.GetExitCodeProcess.argtypes = [wintypes.HANDLE, ctypes.POINTER(wintypes.DWORD)]
        k.CloseHandle.argtypes = [wintypes.HANDLE]
        surec = k.OpenProcess(0x1000, False, pid)        # PROCESS_QUERY_LIMITED_INFORMATION
        if not surec:
            return False
        kod = wintypes.DWORD()
        tamam = k.GetExitCodeProcess(surec, ctypes.byref(kod))
        k.CloseHandle(surec)
        return bool(tamam) and kod.value == 259          # STILL_ACTIVE
    try:
        os.kill(pid, 0)
    except PermissionError:
        return True
    except OSError:
        return False
    return True


class Kilit:
    """Güncelleme kilidi. Dosyalar yerine konurken tutulur; süreç kapanınca işletim sistemi kendiliğinden bırakır."""

    def __init__(self, kok):
        self.yol = os.path.join(str(kok), CALISMA, KILIT)
        self._dosya = None

    def _dene(self):
        """True: alındı. False: başkası tutuyor. None: kilit dosyası açılamıyor (kilitsiz devam edilir)."""
        try:
            os.makedirs(os.path.dirname(self.yol), exist_ok=True)
            f = yeniden(open, self.yol, "a+b", sure=1.)  # (antivirüs o an tarıyorsa kısa süre yeniden denenir)
        except OSError:
            return None
        try:
            if sys.platform == "win32":
                import msvcrt
                f.seek(0)
                msvcrt.locking(f.fileno(), msvcrt.LK_NBLCK, 1)
            else:
                import fcntl
                fcntl.flock(f, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except OSError:
            f.close()
            return False
        self._dosya = f
        return True

    def al(self, bekle=0.):
        """Kilidi en çok `bekle` saniye bekleyerek alır. Başkası tutmaya devam ediyorsa False."""
        bitis = time.monotonic() + bekle
        while True:
            sonuc = self._dene()
            if sonuc is not False:
                return True
            if time.monotonic() >= bitis:
                return False
            time.sleep(.1)

    def birak(self):
        f, self._dosya = self._dosya, None
        if f is None:
            return
        try:
            if sys.platform == "win32":
                import msvcrt
                f.seek(0)
                msvcrt.locking(f.fileno(), msvcrt.LK_UNLCK, 1)
        except OSError:
            pass
        f.close()

    def __enter__(self):
        return self

    def __exit__(self, *_):
        self.birak()


def mesgul(kok):
    """Başka bir kopya şu an güncelleme kuruyor mu?"""
    if not os.path.isdir(os.path.join(str(kok), CALISMA)):
        return False
    kilit = Kilit(kok)
    if kilit.al():
        kilit.birak()
        return False
    return True


def guvenli(yol):
    """Uygulama klasörünün içinde kalan, güncelleyicinin dokunabileceği bir göreli yol mu?"""
    if not isinstance(yol, str) or not yol or len(yol) > 200 or "\\" in yol or ":" in yol or "\0" in yol:
        return False
    parcalar = yol.split("/")
    if any(p in ("", ".", "..") or p != p.strip() for p in parcalar):
        return False
    return parcalar[0].lower() not in (CALISMA, ".venv", ".git", "__pycache__")


def oku(yol):
    try:
        with open(yol, encoding="utf8") as f:
            return json.load(f)
    except (OSError, ValueError):
        return None


def yaz(yol, veri):
    yol = str(yol)
    os.makedirs(os.path.dirname(yol), exist_ok=True)
    with open(yol + ".yeni", "w", encoding="utf8") as f:
        json.dump(veri, f, ensure_ascii=False)
    yeniden(os.replace, yol + ".yeni", yol)


def _sil(yol):
    try:
        yeniden(os.remove, yol, sure=1.5)
    except OSError:
        pass


def geri_al(kok, atla=True):
    """İşlem kaydına göre eski dosyaları yerine koyar, eklenenleri siler. Geri alınan sürümü döndürür.
    atla: o sürüm bir daha kendiliğinden kurulmasın (açılamadığı için geri alındıysa)."""
    kok = str(kok)
    c = os.path.join(kok, CALISMA)
    islem = oku(os.path.join(c, ISLEM))
    if not isinstance(islem, dict):
        return None
    for yol in islem.get("eklenen", []):
        if guvenli(yol):
            _sil(os.path.join(kok, *yol.split("/")))
    for yol in islem.get("yedek", []):
        kaynak = os.path.join(c, YEDEK, *yol.split("/")) if guvenli(yol) else None
        if kaynak and os.path.isfile(kaynak):
            hedef = os.path.join(kok, *yol.split("/"))
            os.makedirs(os.path.dirname(hedef), exist_ok=True)
            yeniden(shutil.copyfile, kaynak, hedef + ".geri")
            yeniden(os.replace, hedef + ".geri", hedef)
    if atla and islem.get("yeni"):
        yaz(os.path.join(c, ATLA), {"surum": islem["yeni"]})
    _sil(os.path.join(c, DENEME))
    _sil(os.path.join(c, ISLEM))
    shutil.rmtree(os.path.join(c, YEDEK), ignore_errors=True)
    return islem.get("yeni")


def _eskimis(kok, islem):
    """İşlem kaydı eskimiş mi: kurulu sürüm, kaydın ne "önceki" ne "yeni" sürümü. Kurulum programı yarım kalmış
    (ya da onaylanmamış) bir güncellemenin üstüne başka bir sürüm kurduysa böyle olur. O durumda yedekteki eski
    dosyalar yeni kurulumun üstüne geri KONMAZ; kayıt ve yedek atılır."""
    if not isinstance(islem, dict):
        return True
    kurulu = oku(os.path.join(str(kok), "surum.json"))
    surum = kurulu.get("surum") if isinstance(kurulu, dict) else None
    if not isinstance(surum, str):                       # (sürüm bilgisi yok: eski düzen; kayda güvenilir)
        return False
    return surum not in (islem.get("onceki"), islem.get("yeni"))


def baslangic(kok):
    """Uygulama açılırken, başka hiçbir şey yüklenmeden çağrılır. Geri alınan sürümü ya da None döndürür."""
    c = os.path.join(str(kok), CALISMA)
    if not os.path.isdir(c):                             # hiç güncelleme yapılmamış
        return None
    kilit = Kilit(kok)
    if not kilit.al(KILIT_BEKLEME):                      # başka bir kopya hâlâ kuruyor: dosyalara dokunulmaz
        return None
    try:
        if not os.path.isfile(os.path.join(c, ISLEM)):
            return None
        if _eskimis(kok, oku(os.path.join(c, ISLEM))):   # dosyalar bu işlemden sonra başka yolla değişmiş
            _sil(os.path.join(c, DENEME))
            _sil(os.path.join(c, ISLEM))
            shutil.rmtree(os.path.join(c, YEDEK), ignore_errors=True)
            return None
        deneme = oku(os.path.join(c, DENEME))
        if not isinstance(deneme, dict):                 # kurulum yarıda kalmış
            return geri_al(kok)
        if deneme.get("deneme", 0) >= 1:
            zaman = deneme.get("zaman")
            taze = isinstance(zaman, (int, float)) and abs(time.time() - zaman) < DENEME_SURESI
            if taze and surec_acik(deneme.get("pid")):   # deneyen kopya hâlâ çalışıyor (kedi iki kez açıldı):
                return None                              # yeni sürüm açılamamış sayılmaz
            return geri_al(kok)
        deneme.update(deneme=deneme.get("deneme", 0) + 1, pid=os.getpid(), zaman=time.time())
        yaz(os.path.join(c, DENEME), deneme)
        return None
    finally:
        kilit.birak()


def basarisiz(kok):
    """Yeni sürüm açıldı ama düzgün çalışmıyor: denemesi başarısız sayılır; bir sonraki açılışta geri alınır.
    Bekleyen bir deneme yoksa hiçbir şey yapmaz. Deneme vardıysa True döndürür."""
    yol = os.path.join(str(kok), CALISMA, DENEME)
    deneme = oku(yol)
    if not isinstance(deneme, dict):
        return False
    deneme.update(deneme=max(1, deneme.get("deneme", 0)), pid=0, zaman=0)
    yaz(yol, deneme)
    return True
