"""Davranış izi: programın dışarıdan görünen davranışlarını bir dosyaya yazar. Yalnızca denemede kullanılır.

Bir antivirüsün davranış izleyicisi programın ne yaptığına bakar: hangi dosyaları yazdı, hangi süreçleri
başlattı, nereye bağlandı, kayıt defterine ne yazdı. Bu modül aynı şeyleri Python'un denetim kancasıyla
(sys.addaudithook) kaydeder; denemeler (kurulum/dene.py, testler) izi okuyup kurallara bakar, örneğin:
"kurulu kedi varsayılan kipte kendi klasörüne hiçbir şey yazmaz, süreç başlatmaz, yalnızca sürüm bilgisi
için tek bir adrese bağlanır".

PIXEL_KEDI_DENEME_IZ ortam değişkeni bir dosya yolu verirse başlatıcı (pixel_kedi.py) bu modülü her şeyden
önce yükler. Değişken yoksa hiçbir şey yapılmaz. Yalnızca Python'un kendi kitaplığını kullanır.

Kayıt satırları (her biri bir JSON nesnesi): {"t": saniye, "tur": ..., "ne": ...}
    yaz    bir dosya yazmak / eklemek için açıldı           ne: yol
    sil    bir dosya ya da klasör silindi                    ne: yol
    tasi   bir dosyanın adı değişti / yerine kondu           ne: [eski, yeni]
    klasor bir klasör oluşturuldu                            ne: yol
    surec  bir süreç başlatıldı                              ne: [program, ...]
    ag     bir adrese bağlanıldı                             ne: "host:port"
    kayit  kayıt defterine yazıldı / silindi                 ne: anahtar
    adres  kullanıcının tarayıcısında bir adres açıldı       ne: adres
"""
import json
import os
import sys
import threading
import time

_kilit = threading.Lock()
_yol = None
_t0 = time.monotonic()
_icerde = threading.local()

YAZMA = os.O_WRONLY | os.O_RDWR | os.O_APPEND | os.O_CREAT | os.O_TRUNC


def _kaydet(tur, ne):
    if _yol is None or getattr(_icerde, "var", False):
        return
    _icerde.var = True                                   # (kaydın kendi dosya açışı ize düşmesin)
    try:
        satir = json.dumps({"t": round(time.monotonic() - _t0, 3), "tur": tur, "ne": ne}, ensure_ascii=False, default=str)
        with _kilit:
            fd = os.open(_yol, os.O_WRONLY | os.O_APPEND | os.O_CREAT, 0o644)
            try:
                os.write(fd, (satir + "\n").encode("utf8"))
            finally:
                os.close(fd)
    except Exception:
        pass
    finally:
        _icerde.var = False


def _metin(x):
    try:
        return os.fsdecode(x) if isinstance(x, (bytes, os.PathLike)) else str(x)
    except Exception:
        return repr(x)


def _kanca(olay, arg):
    if _yol is None:
        return
    try:
        if olay == "open":
            yol, kip, bayrak = (tuple(arg) + (None, None, None))[:3]
            if isinstance(yol, int):                     # (dosya tanıtıcısından açma: yol bilinmez)
                return
            yazar = (isinstance(kip, str) and any(c in kip for c in "wax+")) or \
                    (kip is None and isinstance(bayrak, int) and bayrak & YAZMA)
            if yazar:
                _kaydet("yaz", _metin(yol))
        elif olay in ("os.remove", "os.rmdir", "shutil.rmtree"):
            _kaydet("sil", _metin(arg[0]))
        elif olay in ("os.rename", "shutil.move", "shutil.copyfile", "shutil.copytree"):
            _kaydet("tasi" if olay != "shutil.copyfile" and olay != "shutil.copytree" else "yaz",
                    [_metin(arg[0]), _metin(arg[1])] if olay in ("os.rename", "shutil.move") else _metin(arg[1]))
        elif olay == "os.mkdir":
            _kaydet("klasor", _metin(arg[0]))
        elif olay in ("subprocess.Popen", "os.system", "os.exec", "os.spawn", "os.posix_spawn", "os.startfile",
                      "os.startfile/2"):
            _kaydet("surec", [_metin(a) for a in arg[:2]])
        elif olay == "pixelkedi.surec":                  # (Qt ile başlatılan süreçler: uygulama kendisi bildirir)
            _kaydet("surec", [_metin(a) for a in arg])
        elif olay == "pixelkedi.adres":
            _kaydet("adres", _metin(arg[0]))
        elif olay == "pixelkedi.ag":                     # (Windows'un kendi ağ katmanıyla yapılan bağlantı)
            _kaydet("ag", f"{_metin(arg[0])}:{_metin(arg[1])}")
        elif olay == "socket.connect":
            adres = arg[1]
            _kaydet("ag", f"{adres[0]}:{adres[1]}" if isinstance(adres, tuple) and len(adres) >= 2 else _metin(adres))
        elif olay == "socket.getaddrinfo":
            _kaydet("ag", f"{_metin(arg[0])}:{_metin(arg[1])}")
        elif olay in ("winreg.CreateKey", "winreg.DeleteKey", "winreg.DeleteValue", "winreg.SetValue"):
            _kaydet("kayit", f"{olay}: " + " ".join(_metin(a) for a in arg[:3]))
        elif olay == "winreg.OpenKey" and len(arg) >= 3 and isinstance(arg[2], int) and arg[2] & 0x0002:      # KEY_SET_VALUE
            _kaydet("kayit", f"{olay} (yazmak için): {_metin(arg[1])}")
    except Exception:
        pass


def baslat(yol):
    """İzi başlatır (bir kez). Denetim kancası kaldırılamaz: süreç boyunca açık kalır."""
    global _yol
    if _yol is not None or not yol:
        return False
    _yol = str(yol)
    sys.addaudithook(_kanca)
    _kaydet("basla", [sys.executable] + sys.argv)
    return True


def oku(yol):
    """İz dosyasını okur: [{"t":..., "tur":..., "ne":...}, ...]"""
    satirlar = []
    try:
        with open(yol, encoding="utf8") as f:
            for satir in f:
                try:
                    satirlar.append(json.loads(satir))
                except ValueError:
                    pass
    except OSError:
        pass
    return satirlar


def ozet(satirlar, program_klasoru, ayar_klasoru, yoksay=()):
    """İzi bir antivirüsün soracağı sorulara göre özetler.
    program_klasoru: uygulamanın kurulu olduğu klasör. ayar_klasoru: ayarların ve kayıtların durduğu klasör.
    yoksay: sayılmayacak yol önekleri (denemenin kendi dosyaları).
    Döndürür: dict(programa_yazilan, ayara_yazilan, baska_yere_yazilan, surec, ag, kayit, adres)"""
    def ic(yol, klasor):
        try:
            a, b = os.path.normcase(os.path.abspath(yol)), os.path.normcase(os.path.abspath(str(klasor)))
            return a == b or a.startswith(b.rstrip("\\/") + os.sep)
        except (OSError, ValueError):
            return False

    o = dict(programa_yazilan=[], ayara_yazilan=[], baska_yere_yazilan=[], surec=[], ag=[], kayit=[], adres=[])
    for s in satirlar:
        tur, ne = s.get("tur"), s.get("ne")
        if tur in ("yaz", "sil", "klasor", "tasi"):
            for yol in (ne if isinstance(ne, list) else [ne]):
                if any(ic(yol, y) for y in yoksay) or yol in (os.devnull, "nul", "NUL"):
                    continue
                hedef = "programa_yazilan" if ic(yol, program_klasoru) else "ayara_yazilan" if ic(yol, ayar_klasoru) \
                    else "baska_yere_yazilan"
                if yol not in o[hedef]:
                    o[hedef].append(yol)
        elif tur in ("surec", "kayit", "adres"):
            o[tur].append(ne)
        elif tur == "ag":
            host = str(ne).rsplit(":", 1)[0]
            if host not in o["ag"]:
                o["ag"].append(host)
    return o
