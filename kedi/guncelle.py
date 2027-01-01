"""Kendiliğinden güncelleme: yeni sürümü denetler, indirir, doğrular ve uygulamanın dosyalarını değiştirir.

Kaynak tek bir yerdir: uygulamanın herkese açık GitHub deposu. Oradan yalnızca iki şey indirilir:
`surum.json` (sürüm numarası ve her dosyanın SHA-256 özeti) ve deponun ZIP arşivi. Hiçbir kimlik
bilgisi gönderilmez; istekte kullanıcıya ya da bilgisayara ait bir bilgi yoktur.

Kurulum sırası:
1. denetle(): surum.json indirilir; sürüm şimdikinden yeniyse sürer.
2. hazirla(): arşiv indirilir. Arşivin kendi surum.json'undaki her dosya özetiyle karşılaştırılır;
   biri bile tutmazsa hiçbir şeye dokunulmaz. Dosyalar `.guncelleme/hazir` klasörüne açılır.
3. uygula(): değişecek dosyaların yedeği alınır, yeni dosyalar yerine konur. Yalnızca surum.json'da
   sayılan dosyalara dokunulur; `.venv`, ayarlar ve kullanıcının öbür dosyaları yerinde kalır.
   Yarıda bir şey ters giderse yedekten geri alınır.
4. Uygulama yeniden başlar. Yeni sürüm açılamazsa bir sonraki açılışta eski sürüm geri gelir
   (kedi/kurtar.py) ve o sürüm bir daha kendiliğinden kurulmaz.

Güvenlik sınırı: güncelleme, o depoya konan kodu bu bilgisayarda çalıştırır. Özetler indirmenin
bozulmadığını doğrular; deponun kendisine güvenmek gerekir. Bu yüzden kip ayarı vardır
(kendiliğinden / önce sor / kapalı; varsayılan: önce sor).

Derlenmiş Pixelcat.exe kendi dosyalarını değiştiremez: orada yalnızca yeni sürüm olduğu bildirilir."""
import hashlib
import io
import json
import os
import shutil
import subprocess
import sys
import time
import urllib.request
import zipfile
from pathlib import Path

from . import SURUM, kurtar

SAHIP, DEPO, DAL = "Venfurtina", "pixel-kedi", "main"
BILGI_URL = f"https://raw.githubusercontent.com/{SAHIP}/{DEPO}/{DAL}/surum.json"
ARSIV_URL = f"https://codeload.github.com/{SAHIP}/{DEPO}/zip/refs/heads/{DAL}"
SAYFA_URL = f"https://github.com/{SAHIP}/{DEPO}"
INDIRME_URL = f"{SAYFA_URL}/releases/latest"          # kurulum programının indirildiği sayfa
KURULUM_URL = f"{INDIRME_URL}/download/PixelKedi-Kurulum.exe"        # kurulum programının kendisi (doğrudan indirme)
IZINLI = ("https://raw.githubusercontent.com/", "https://codeload.github.com/")      # başka hiçbir yere bağlanılmaz
KOK = Path(getattr(sys, "_MEIPASS", Path(__file__).resolve().parent.parent))
KURULABILIR = not getattr(sys, "frozen", False)       # derlenmiş .exe kendi dosyalarını değiştiremez


def kurulum_bicimi():
    """Uygulama nasıl kurulmuş: "exe" (tek dosyalık Pixelcat.exe), "kurulum" (kurulum programı: kendi
    Python'uyla gelir) ya da "kaynak" (ZIP ve baslat.bat)."""
    if getattr(sys, "frozen", False):
        return "exe"
    return "kurulum" if (KOK / "runtime" / "pythonw.exe").is_file() else "kaynak"


def kendi_kurar(kip):
    """Bu kurulum, bu kipte yeni sürümü kendi dosyalarını değiştirerek kurar mı?

    Kurulum programıyla kurulan kedi varsayılan kipte ("önce sor") kendi dosyalarına dokunmaz: yeni sürümü
    haber verir, kurulum programını indirtir. Bir programın internetten kod indirip kendi dosyalarını
    değiştirmesi ve yeniden başlaması, zararlı yazılımların da yaptığı bir şeydir; davranışa bakan
    antivirüsler (Bitdefender'da yaşandı) bunu engelleyebilir. "Kendiliğinden kur" kipi bilerek seçilirse
    dosya düzeyinde güncelleme yine yapılır. ZIP'ten çalışan kopyanın kurulum programı yoktur: o hep kendini kurar."""
    if not KURULABILIR:
        return False
    return kip == "otomatik" if kurulum_bicimi() == "kurulum" else True


def indirme_adresi():
    """Yeni sürüm kendiliğinden kurulmuyorsa açılacak adres: kurulu kedide kurulum programının kendisi, değilse sayfası."""
    return KURULUM_URL if kurulum_bicimi() == "kurulum" else INDIRME_URL


KIPLER = ("otomatik", "sor", "kapali")
BILGI = "surum.json"
HAZIR = "hazir"
EN_COK_BILGI, EN_COK_ARSIV, EN_COK_TEK, EN_COK_SAYI = 2 << 20, 60 << 20, 8 << 20, 5000
DENETIM_ARASI = 24 * 3600     # açık kaldığı sürece kaç saniyede bir yeniden denetlenir (ve her açılışta bir kez)
ONAY_SURESI = 3.              # yeni sürüm bu kadar saniye sorunsuz çalışınca kurulum onaylanır


class GuncellemeHatasi(Exception):
    pass


class YenidenKurulumGerekli(GuncellemeHatasi):
    """Yeni sürüm başka kitaplıklar istiyor ve bu kurulum onları kendisi kuramıyor (kurulum programıyla
    gelen Python'da pip yoktur): yeni kurulum programının indirilmesi gerekir."""


def surum_sayi(s):
    """ "0.13.0" -> (0, 13, 0); geçersizse None."""
    try:
        p = tuple(int(x) for x in str(s).split("."))
    except ValueError:
        return None
    return p if 1 <= len(p) <= 4 and all(0 <= x < 10 ** 6 for x in p) else None


def yeni_mi(surum, simdiki=SURUM):
    a, b = surum_sayi(surum), surum_sayi(simdiki)
    return a is not None and b is not None and a > b


def bilgi_coz(veri):
    """surum.json içeriğini doğrular: {"surum", "dosyalar": {yol: sha256}, "notlar": {dil: metin}}"""
    try:
        b = json.loads(veri.decode("utf8") if isinstance(veri, (bytes, bytearray)) else veri)
    except (ValueError, UnicodeDecodeError) as e:
        raise GuncellemeHatasi("sürüm bilgisi okunamadı") from e
    dosyalar = b.get("dosyalar") if isinstance(b, dict) else None
    if not isinstance(dosyalar, dict) or surum_sayi(b.get("surum")) is None or not 0 < len(dosyalar) <= EN_COK_SAYI:
        raise GuncellemeHatasi("sürüm bilgisi geçersiz")
    for yol, ozet in dosyalar.items():
        if not kurtar.guvenli(yol) or yol == BILGI:
            raise GuncellemeHatasi(f"güvenli olmayan dosya yolu: {yol!r}")
        if not isinstance(ozet, str) or len(ozet) != 64 or any(h not in "0123456789abcdef" for h in ozet):
            raise GuncellemeHatasi(f"geçersiz özet: {yol}")
    notlar = b.get("notlar") if isinstance(b.get("notlar"), dict) else {}
    return dict(surum=str(b["surum"]), dosyalar=dict(dosyalar),
                notlar={str(k): str(v)[:400] for k, v in notlar.items() if isinstance(v, str)})


_ssl_baglami = None


def ssl_baglami():
    """Güvenli bağlantı ayarları (bir kez kurulur, sonra yeniden kullanılır). Kurulurken Windows'un sertifika
    depoları okunur; Python bunu yaparken öbür iş parçacıklarını (kedinin döngüsünü) bekletir. Çoğu bilgisayarda
    birkaç milisaniyedir; uzun sürdüyse kayda yazılır."""
    global _ssl_baglami
    if _ssl_baglami is None:
        import ssl
        t = time.monotonic()
        _ssl_baglami = ssl.create_default_context()
        gecen = time.monotonic() - t
        if gecen > .25:
            try:
                from . import gunluk
                gunluk.yaz(f"güvenli bağlantı ayarları {gecen:.2f} sn'de kuruldu (sertifika depoları yavaş okunuyor)")
            except Exception:
                pass
    return _ssl_baglami


SON_YOL = ""             # son indirmenin hangi ağ katmanıyla yapıldığı: "winhttp" ya da "urllib" (tanılama için)


def _winhttp_indir(url, en_cok, sure):
    """Windows'un kendi ağ katmanıyla (WinHTTP) indirir. Python'un güvenli bağlantı kitaplığı kullanılmaz: o,
    sertifika depolarını okurken öbür iş parçacıklarını (kedinin döngüsünü) bekletir; WinHTTP çağrıları bekletmez.
    Sertifikayı Windows doğrular (sistemin sertifika deposu ve vekil sunucu ayarlarıyla)."""
    import ctypes
    from ctypes import wintypes
    from urllib.parse import urlsplit
    p = urlsplit(url)
    if p.scheme != "https" or not p.hostname:
        raise GuncellemeHatasi("izinli olmayan adres")
    w = ctypes.WinDLL("winhttp", use_last_error=True)
    H, D = ctypes.c_void_p, wintypes.DWORD
    w.WinHttpOpen.restype, w.WinHttpOpen.argtypes = H, [wintypes.LPCWSTR, D, wintypes.LPCWSTR, wintypes.LPCWSTR, D]
    w.WinHttpConnect.restype, w.WinHttpConnect.argtypes = H, [H, wintypes.LPCWSTR, wintypes.WORD, D]
    w.WinHttpOpenRequest.restype = H
    w.WinHttpOpenRequest.argtypes = [H, wintypes.LPCWSTR, wintypes.LPCWSTR, wintypes.LPCWSTR, wintypes.LPCWSTR, ctypes.c_void_p, D]
    w.WinHttpSendRequest.restype = wintypes.BOOL
    w.WinHttpSendRequest.argtypes = [H, wintypes.LPCWSTR, D, ctypes.c_void_p, D, D, ctypes.c_size_t]
    w.WinHttpReceiveResponse.restype, w.WinHttpReceiveResponse.argtypes = wintypes.BOOL, [H, ctypes.c_void_p]
    w.WinHttpQueryHeaders.restype = wintypes.BOOL
    w.WinHttpQueryHeaders.argtypes = [H, D, wintypes.LPCWSTR, ctypes.c_void_p, ctypes.POINTER(D), ctypes.POINTER(D)]
    w.WinHttpQueryOption.restype = wintypes.BOOL
    w.WinHttpQueryOption.argtypes = [H, D, ctypes.c_void_p, ctypes.POINTER(D)]
    w.WinHttpReadData.restype, w.WinHttpReadData.argtypes = wintypes.BOOL, [H, ctypes.c_void_p, D, ctypes.POINTER(D)]
    w.WinHttpSetTimeouts.restype = wintypes.BOOL
    w.WinHttpSetTimeouts.argtypes = [H, ctypes.c_int, ctypes.c_int, ctypes.c_int, ctypes.c_int]
    w.WinHttpCloseHandle.restype, w.WinHttpCloseHandle.argtypes = wintypes.BOOL, [H]

    def hata(ne):
        return GuncellemeHatasi(f"indirilemedi: {ne} (WinHTTP hata {ctypes.get_last_error()})")

    sys.audit("pixelkedi.ag", p.hostname, p.port or 443)
    ms = int(sure * 1000)
    acik = []
    try:
        oturum = w.WinHttpOpen("pixel-kedi-guncelleme", 4, None, None, 0) or w.WinHttpOpen("pixel-kedi-guncelleme", 0, None, None, 0)
        if not oturum:                                   # (4: sistemin vekil sunucu ayarları kendiliğinden; eski Windows'ta 0)
            raise hata("oturum açılamadı")
        acik.append(oturum)
        w.WinHttpSetTimeouts(oturum, ms, ms, ms, ms)
        baglanti = w.WinHttpConnect(oturum, p.hostname, p.port or 443, 0)
        if not baglanti:
            raise hata("bağlanılamadı")
        acik.append(baglanti)
        yol = (p.path or "/") + ("?" + p.query if p.query else "")
        istek = w.WinHttpOpenRequest(baglanti, "GET", yol, None, None, None, 0x00800000)       # WINHTTP_FLAG_SECURE
        if not istek:
            raise hata("istek kurulamadı")
        acik.append(istek)
        if not w.WinHttpSendRequest(istek, "Cache-Control: no-cache\r\n", 0xFFFFFFFF, None, 0, 0, 0):
            raise hata("istek gönderilemedi")
        if not w.WinHttpReceiveResponse(istek, None):
            raise hata("yanıt alınamadı")
        durum, boy = D(0), D(ctypes.sizeof(D))
        if not w.WinHttpQueryHeaders(istek, 19 | 0x20000000, None, ctypes.byref(durum), ctypes.byref(boy), None):
            raise hata("yanıt okunamadı")                # (19: durum kodu, 0x20000000: sayı olarak)
        if durum.value != 200:
            raise GuncellemeHatasi(f"indirilemedi: HTTP {durum.value}")
        tampon, boy = ctypes.create_unicode_buffer(4096), D(4096 * ctypes.sizeof(ctypes.c_wchar))
        if w.WinHttpQueryOption(istek, 34, tampon, ctypes.byref(boy)) and not tampon.value.startswith(IZINLI):
            raise GuncellemeHatasi("izinli olmayan adrese yönlendirme")          # (34: yönlendirmelerden sonraki son adres)
        parcalar, toplam, okunan = [], 0, D(0)
        parca = ctypes.create_string_buffer(65536)
        while True:
            if not w.WinHttpReadData(istek, parca, 65536, ctypes.byref(okunan)):
                raise hata("veri okunamadı")
            if okunan.value == 0:
                break
            parcalar.append(parca.raw[:okunan.value])
            toplam += okunan.value
            if toplam > en_cok:
                raise GuncellemeHatasi("indirilen dosya beklenenden büyük")
        return b"".join(parcalar)
    finally:
        for h in reversed(acik):
            w.WinHttpCloseHandle(h)


def _urllib_indir(url, en_cok, sure):
    istek = urllib.request.Request(url, headers={"User-Agent": "pixel-kedi-guncelleme", "Cache-Control": "no-cache"})
    try:
        with urllib.request.urlopen(istek, timeout=sure, context=ssl_baglami()) as yanit:
            if not yanit.geturl().startswith(IZINLI):            # (yönlendirme de izinli adreste kalmalı)
                raise GuncellemeHatasi("izinli olmayan adrese yönlendirme")
            veri = yanit.read(en_cok + 1)
    except GuncellemeHatasi:
        raise
    except Exception as e:                               # ağ yok, engelli, zaman aşımı, 404...
        raise GuncellemeHatasi(f"indirilemedi: {type(e).__name__}: {e}") from e
    if len(veri) > en_cok:
        raise GuncellemeHatasi("indirilen dosya beklenenden büyük")
    return veri


def indir(url, en_cok, sure=20.):
    """İzinli bir adresten en çok `en_cok` bayt indirir. Windows'ta işletim sisteminin kendi ağ katmanı kullanılır
    (kedinin döngüsünü bekletmez); o kullanılamazsa ya da başka sistemlerde Python'unki."""
    global SON_YOL
    if not url.startswith(IZINLI):
        raise GuncellemeHatasi("izinli olmayan adres")
    if sys.platform == "win32":
        try:
            veri = _winhttp_indir(url, en_cok, sure)
            SON_YOL = "winhttp"
            return veri
        except GuncellemeHatasi:
            raise
        except Exception:                                # (kitaplık yüklenemedi gibi: eski yola düşülür)
            pass
    SON_YOL = "urllib"
    return _urllib_indir(url, en_cok, sure)


def denetle(kok=None, simdiki=None, indiren=None):
    """Yeni bir sürüm varsa bilgisini, yoksa None döndürür. (Açılamadığı için geri alınmış sürüm atlanır.)"""
    bilgi = bilgi_coz((indiren or indir)(BILGI_URL, EN_COK_BILGI))
    if not yeni_mi(bilgi["surum"], simdiki or SURUM):
        return None
    atla = kurtar.oku(Path(kok or KOK) / kurtar.CALISMA / kurtar.ATLA)
    if isinstance(atla, dict) and atla.get("surum") == bilgi["surum"]:
        return None
    return bilgi


def _ozet(yol):
    h = hashlib.sha256()
    with open(yol, "rb") as f:
        for parca in iter(lambda: f.read(1 << 16), b""):
            h.update(parca)
    return h.hexdigest()


def hazirla(kok=None, simdiki=None, indiren=None):
    """Arşivi indirir, her dosyayı özetine göre doğrular ve hazırlık klasörüne açar. (bilgi, klasör) döndürür.
    Yalnızca arşivin kendi surum.json'unda sayılan dosyalar açılır; arşivdeki başka hiçbir şey yazılmaz."""
    simdiki = simdiki or SURUM
    arsiv = (indiren or indir)(ARSIV_URL, EN_COK_ARSIV, 180.)
    hazir = Path(kok or KOK) / kurtar.CALISMA / HAZIR
    shutil.rmtree(hazir, ignore_errors=True)
    try:
        with zipfile.ZipFile(io.BytesIO(arsiv)) as z:
            kokler = {ad.split("/", 1)[0] for ad in z.namelist()}
            if len(kokler) != 1:
                raise GuncellemeHatasi("arşivin düzeni beklenen gibi değil")
            on = kokler.pop() + "/"
            try:
                ham = z.read(on + BILGI)
            except KeyError as e:
                raise GuncellemeHatasi("arşivde sürüm bilgisi yok") from e
            bilgi = bilgi_coz(ham)
            if not yeni_mi(bilgi["surum"], simdiki):
                raise GuncellemeHatasi("arşivdeki sürüm şimdikinden yeni değil")
            for yol, ozet in bilgi["dosyalar"].items():
                try:
                    kayit = z.getinfo(on + yol)
                except KeyError as e:
                    raise GuncellemeHatasi(f"arşivde yok: {yol}") from e
                if kayit.file_size > EN_COK_TEK:
                    raise GuncellemeHatasi(f"dosya beklenenden büyük: {yol}")
                veri = z.read(kayit)
                if hashlib.sha256(veri).hexdigest() != ozet:
                    raise GuncellemeHatasi(f"özet tutmuyor: {yol}")
                hedef = hazir / yol
                hedef.parent.mkdir(parents=True, exist_ok=True)
                hedef.write_bytes(veri)
            (hazir / BILGI).write_bytes(ham)
    except (zipfile.BadZipFile, OSError) as e:
        shutil.rmtree(hazir, ignore_errors=True)
        raise GuncellemeHatasi(f"arşiv açılamadı: {type(e).__name__}: {e}") from e
    except GuncellemeHatasi:
        shutil.rmtree(hazir, ignore_errors=True)
        raise
    return bilgi, hazir


def kitaplik_gerekli(bilgi, kok=None):
    """Yeni sürüm başka kitaplıklar istiyor mu (requirements.txt değişmiş mi)?"""
    ozet = bilgi["dosyalar"].get("requirements.txt")
    yerel = Path(kok or KOK) / "requirements.txt"
    return ozet is not None and (not yerel.is_file() or _ozet(yerel) != ozet)


def kitaplik_kur(dosya):
    """Yeni sürümün istediği kitaplıkları kurar (dosyalara dokunulmadan önce; kurulamazsa güncelleme yapılmaz)."""
    import importlib.util
    if importlib.util.find_spec("pip") is None:
        raise YenidenKurulumGerekli("bu sürüm yeniden kurulum gerektiriyor")
    bayrak = getattr(subprocess, "CREATE_NO_WINDOW", 0)
    try:
        s = subprocess.run([sys.executable, "-m", "pip", "install", "--disable-pip-version-check", "-r", str(dosya)],
                           capture_output=True, timeout=1200, creationflags=bayrak)
    except (OSError, subprocess.SubprocessError) as e:
        raise GuncellemeHatasi(f"kitaplıklar kurulamadı: {type(e).__name__}") from e
    if s.returncode != 0:
        raise GuncellemeHatasi("kitaplıklar kurulamadı")


def indir_ve_hazirla(kok=None, simdiki=None, indiren=None, kur=None):
    """Arşivi indirip doğrular; yeni sürüm başka kitaplık istiyorsa onları da kurar. (bilgi, klasör) döndürür.
    Uygulamanın dosyalarına dokunmaz; ağ ve kurulum uzun sürebileceğinden ayrı bir iş parçacığında çalışır."""
    bilgi, hazir = hazirla(kok, simdiki, indiren)
    if kitaplik_gerekli(bilgi, kok):
        try:
            (kur or kitaplik_kur)(hazir / "requirements.txt")
        except Exception:
            shutil.rmtree(hazir, ignore_errors=True)
            raise
    return bilgi, hazir


KILIT_SABRI = 20.        # başka bir kopya kuruyorsa güncelleme kilidi en çok bu kadar beklenir (saniye)


def _yerlestir(kaynak, hedef):
    """Dosyayı yerine koyar. Antivirüs o an dosyayı tarıyorsa Windows izin vermez: kısa aralarla yeniden dener."""
    hedef.parent.mkdir(parents=True, exist_ok=True)
    gecici = hedef.with_name(hedef.name + ".yeni")
    kurtar.yeniden(shutil.copyfile, kaynak, gecici)
    try:
        kurtar.yeniden(os.replace, gecici, hedef)
    except OSError:
        gecici.unlink(missing_ok=True)
        raise


def uygula(bilgi, hazir, kok=None):
    """Hazırlanmış dosyaları yerine koyar. Önce yedek alır; bir şey ters giderse her şeyi geri alır.
    Bu sırada güncelleme kilidini tutar: o an açılan ikinci bir kopya, kurulum bitene kadar bekler.
    Arayüzü kilitlememek için ayrı bir iş parçacığında çağrılabilir (yalnızca dosyalarla çalışır)."""
    kok, hazir = Path(kok or KOK), Path(hazir)
    kilit = kurtar.Kilit(kok)
    if not kilit.al(KILIT_SABRI):
        raise GuncellemeHatasi("başka bir kopya güncelleme kuruyor")
    try:
        try:                                             # (deneme kancaları: kullanıcıya giden kurulumda bu modül yoktur)
            from . import deneme
        except ImportError:
            deneme = None
        if deneme is not None:
            deneme.kurulum_oncesi()
        return _uygula(bilgi, hazir, kok)
    finally:
        kilit.birak()


def _uygula(bilgi, hazir, kok):
    eski = kurtar.oku(kok / BILGI)
    eski = eski if isinstance(eski, dict) and isinstance(eski.get("dosyalar"), dict) else {}
    degisen, eklenen = [], []
    for yol, ozet in bilgi["dosyalar"].items():
        hedef = kok / yol
        if not hedef.is_file():
            eklenen.append(yol)
        elif _ozet(hedef) != ozet:
            degisen.append(yol)
    # yalnızca bir önceki sürümün kurduğu, yenisinde artık olmayan dosyalar silinir
    silinecek = [y for y in eski.get("dosyalar", {}) if y not in bilgi["dosyalar"] and kurtar.guvenli(y)
                 and y != BILGI and (kok / y).is_file()]
    c = kok / kurtar.CALISMA
    yedek = c / kurtar.YEDEK
    shutil.rmtree(yedek, ignore_errors=True)
    yedeklenen = degisen + silinecek + ([BILGI] if (kok / BILGI).is_file() else [])
    try:
        for yol in yedeklenen:
            (yedek / yol).parent.mkdir(parents=True, exist_ok=True)
            kurtar.yeniden(shutil.copyfile, kok / yol, yedek / yol)
        kurtar.yaz(c / kurtar.ISLEM, dict(onceki=eski.get("surum") or SURUM, yeni=bilgi["surum"], yedek=yedeklenen,
                                         eklenen=eklenen + ([] if (kok / BILGI).is_file() else [BILGI])))
    except OSError as e:
        shutil.rmtree(yedek, ignore_errors=True)
        raise GuncellemeHatasi(f"yedek alınamadı: {type(e).__name__}: {e}") from e
    try:
        for yol in degisen + eklenen:
            _yerlestir(hazir / yol, kok / yol)
        for yol in silinecek:
            kurtar.yeniden((kok / yol).unlink)
        _yerlestir(hazir / BILGI, kok / BILGI)
        kurtar.yaz(c / kurtar.DENEME, dict(yeni=bilgi["surum"], deneme=0))
    except Exception as e:
        kurtar.geri_al(kok, atla=False)                  # (geçici bir engel olabilir: sürüm atlanmaz, sonra yeniden denenir)
        raise GuncellemeHatasi(f"dosyalar yerine konamadı: {type(e).__name__}: {e}") from e
    shutil.rmtree(hazir, ignore_errors=True)
    return dict(degisen=len(degisen), eklenen=len(eklenen), silinen=len(silinecek))


def degisenler(kok=None):
    """Son kurulan güncellemede değişen ya da silinen dosyalar (kurulum onaylanmadan önce okunur)."""
    islem = kurtar.oku(Path(kok or KOK) / kurtar.CALISMA / kurtar.ISLEM)
    return list(islem.get("yedek", [])) if isinstance(islem, dict) else []


def onayla(kok=None):
    """Yeni sürüm sorunsuz açıldı: yedekler ve kayıtlar silinir. Yeni kurulmuş sürümü ya da None döndürür."""
    c = Path(kok or KOK) / kurtar.CALISMA
    deneme = kurtar.oku(c / kurtar.DENEME)
    if not isinstance(deneme, dict):
        return None
    for ad in (kurtar.DENEME, kurtar.ISLEM, ERTELE):
        try:
            (c / ad).unlink()
        except OSError:
            pass
    shutil.rmtree(c / kurtar.YEDEK, ignore_errors=True)
    shutil.rmtree(c / HAZIR, ignore_errors=True)
    return deneme.get("yeni")


ERTELE = "ertele.json"       # kurulamayan sürüm ve ne zaman denendiği
ERTELEME = 3600.             # kurulamayan sürüm ilk seferde bu kadar saniye ertelenir; her başarısızlıkta iki katı...
EN_COK_ERTELEME = 86400.     # ... en çok bir gün


def ertele(surum, neden="", kok=None):
    """Sürüm kurulamadı (dosyalar yerine konamadı): bir süre kendiliğinden yeniden denenmez, sorulmaz da.
    Böylece kurulamayan bir güncelleme kediyi sürekli yeniden başlatmaz ve her açılışta yeniden sormaz.
    Kullanıcı menüden kendisi isterse yine denenir."""
    yol = Path(kok or KOK) / kurtar.CALISMA / ERTELE
    onceki = kurtar.oku(yol)
    sayi = onceki.get("sayi", 0) if isinstance(onceki, dict) and onceki.get("surum") == surum else 0
    try:
        kurtar.yaz(yol, dict(surum=surum, zaman=time.time(), sayi=int(sayi) + 1, neden=str(neden)[:300]))
    except OSError:
        pass


def ertelendi(surum, kok=None):
    """Bu sürüm yakın zamanda kurulamadığı için bekletiliyor mu?"""
    kayit = kurtar.oku(Path(kok or KOK) / kurtar.CALISMA / ERTELE)
    if not isinstance(kayit, dict) or kayit.get("surum") != surum:
        return False
    zaman, sayi = kayit.get("zaman"), kayit.get("sayi")
    if not isinstance(zaman, (int, float)) or not isinstance(sayi, int) or sayi < 1:
        return False
    sure = min(EN_COK_ERTELEME, ERTELEME * 2 ** min(sayi - 1, 10))
    return 0 <= time.time() - zaman < sure


def basarisiz(kok=None):
    """Yeni kurulan sürüm düzgün çalışmıyor: bir sonraki açılışta geri alınsın. Bekleyen deneme vardıysa True."""
    return kurtar.basarisiz(Path(kok or KOK))


def geri_alinan(kok=None):
    """Açılamadığı için geri alınmış (ve artık atlanan) sürüm, varsa."""
    atla = kurtar.oku(Path(kok or KOK) / kurtar.CALISMA / kurtar.ATLA)
    return atla.get("surum") if isinstance(atla, dict) else None
