"""Günlük: kedinin başına geleni ayar klasöründeki bir dosyaya yazar.

    kedi.log           bu açılışın kaydı
    kedi.onceki.log    bir önceki açılışın kaydı (kedi takılıp yeniden açılınca kanıt kaybolmasın)

Ne yazılır: açılış bilgisi (sürüm, kurulum biçimi), güncelleme adımları, yakalanmamış hatalar ve
ana döngü birkaç saniye yanıt vermezse o anda her iş parçacığının ne yaptığı (bekçi). Kayıt yalnızca
bu bilgisayarda durur; hiçbir yere gönderilmez. Tanılama raporu (menüden) son satırlarını içerir."""
import faulthandler
import os
import sys
import threading
import time
import traceback

AD, ONCEKI = "kedi.log", "kedi.onceki.log"
SINIR = 1_500_000        # kayıt bu kadar bayttan sonra durur (her adımda yinelenen bir hata diski doldurmasın)
ESIK = 6.                # ana döngü bu kadar saniye adım atmazsa "yanıt vermiyor" sayılır
EN_COK_DOKUM = 4         # bir açılışta en çok bu kadar iş parçacığı dökümü yazılır

_kilit = threading.Lock()
_dosya = None
_yazilan = 0
_doldu = False
_son_adim = None         # ana döngünün son adımının zamanı (bekçi için); None: bekçi beklemede
_dokum = 0
_bekci_var = False


def _ham(metin):
    """Zaman damgasız yazar (Python'un kendi hata dökümleri buradan geçer)."""
    global _yazilan, _doldu
    with _kilit:
        if _dosya is None or _doldu or not metin:
            return
        try:
            if _yazilan + len(metin) > SINIR:
                _doldu = True
                metin = "\n(kayıt doldu; gerisi yazılmadı)\n"
            _dosya.write(metin)
            _dosya.flush()
            _yazilan += len(metin)
        except (OSError, ValueError):
            pass


class _Akis:
    """Konsolsuz açılışta (pythonw) sys.stdout / sys.stderr yerine geçer."""
    encoding = "utf8"

    def write(self, metin):
        _ham(metin)
        return len(metin)

    def flush(self):
        pass

    def isatty(self):
        return False


def yaz(*parcalar):
    """Zaman damgalı bir satır yazar."""
    t = time.time()
    damga = time.strftime("%H:%M:%S", time.localtime(t)) + f".{int(t * 1000) % 1000:03d}"
    _ham(f"[{damga}] " + " ".join(str(p) for p in parcalar) + "\n")


def hata(baslik):
    """Yakalanmış bir hatayı (o anki istisnayı) dökümüyle yazar."""
    yaz(baslik)
    _ham(traceback.format_exc())


def yol(klasor):
    return os.path.join(str(klasor), AD)


def son_satirlar(klasor, n=40):
    """Tanılama raporu için: önceki ve şimdiki kaydın son satırları."""
    satirlar = []
    for ad in (ONCEKI, AD):
        try:
            with open(os.path.join(str(klasor), ad), encoding="utf8", errors="replace") as f:
                parca = f.read().splitlines()[-n:]
        except OSError:
            continue
        satirlar += [f"--- {ad}"] + parca
    return satirlar


def baslat(klasor, bekci=True):
    """Kaydı açar: bir önceki açılışın kaydını saklar, yenisini başlatır. Hiçbir durumda hata vermez."""
    global _dosya, _yazilan, _doldu, _dokum, _bekci_var
    try:
        os.makedirs(str(klasor), exist_ok=True)
        yeni, eski = os.path.join(str(klasor), AD), os.path.join(str(klasor), ONCEKI)
        with _kilit:
            if _dosya is not None:                       # (yeniden başlatılıyorsa eskisi kapanır)
                try:
                    _dosya.close()
                except OSError:
                    pass
                _dosya = None
        try:
            if os.path.getsize(yeni) > 0:
                os.replace(yeni, eski)
        except OSError:
            pass
        with _kilit:
            _dosya = open(yeni, "w", encoding="utf8", errors="replace")
            _yazilan, _doldu, _dokum = 0, False, 0
    except OSError:
        return False
    if sys.stderr is None or sys.stdout is None:         # pythonw: konsol yok, hatalar kayda yazılır
        sys.stderr = sys.stdout = _Akis()
    try:
        if not faulthandler.is_enabled():                # çökme olursa da iz kalsın
            faulthandler.enable(file=_dosya, all_threads=True)
    except (OSError, ValueError, RuntimeError):
        pass
    if bekci and not _bekci_var:
        _bekci_var = True
        threading.Thread(target=_bekci, name="gunluk-bekci", daemon=True).start()
    return True


def beklet():
    """Bekçiyi durdurur (ana döngü bilerek duracaksa)."""
    global _son_adim
    _son_adim = None


def nabiz():
    """Ana döngü her adımda çağırır: "yaşıyorum"."""
    global _son_adim
    _son_adim = time.monotonic()


def _bekci():
    """Ana döngü ESIK saniyedir adım atmıyorsa bunu ve o an her iş parçacığının ne yaptığını yazar."""
    global _dokum
    durdu = False
    while True:
        time.sleep(1.)
        son = _son_adim
        if son is None:
            continue
        gecen = time.monotonic() - son
        if gecen > ESIK and not durdu:
            durdu = True
            yaz(f"ANA DÖNGÜ YANIT VERMİYOR: {gecen:.0f} saniyedir adım atılmadı. İş parçacıkları:")
            with _kilit:
                if _dosya is not None and _dokum < EN_COK_DOKUM:
                    _dokum += 1
                    try:
                        faulthandler.dump_traceback(file=_dosya, all_threads=True)
                        _dosya.flush()
                    except (OSError, ValueError, RuntimeError):
                        pass
        elif gecen < 2. and durdu:
            durdu = False
            yaz("ana döngü yeniden çalışıyor")
