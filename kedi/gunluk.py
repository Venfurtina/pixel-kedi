"""Günlük: kedinin başına geleni ayar klasöründeki dosyalara yazar.

    kedi.log            bu açılışın kaydı
    kedi.onceki.log     bir önceki açılışın kaydı
    kedi.onceki2.log    ondan önceki          (kedi takılıp birkaç kez yeniden açılsa da kanıt kaybolmasın)
    kedi.onceki3.log    ondan da önceki
    kedi.cokme.log      Python'un kendisi çökerse bıraktığı iz (çoğunlukla boştur)

Ne yazılır: açılış bilgisi (sürüm, kurulum biçimi), güncelleme adımları, yakalanmamış hatalar ve
ana döngü birkaç saniye yanıt vermezse o anda her iş parçacığının ne yaptığı (bekçi). Kayıt yalnızca
bu bilgisayarda durur; hiçbir yere gönderilmez. Tanılama raporu (menüden) son satırlarını içerir.

Dosya açık tutulmaz: her yazışta açılır, sonuna eklenir, kapanır. Böylece takılmış bir kedi dosyayı
tutarken yeniden açılan kedi eski kaydı saklayabilir (Windows açık bir dosyanın adını değiştirtmez)."""
import faulthandler
import os
import sys
import threading
import time
import traceback

AD, ONCEKI, COKME = "kedi.log", "kedi.onceki.log", "kedi.cokme.log"
ESKILER = (ONCEKI, "kedi.onceki2.log", "kedi.onceki3.log")       # yeniden eskiye
SINIR = 1_500_000        # bir açılışın kaydı bu kadar bayttan sonra durur (her adımda yinelenen hata diski doldurmasın)
ESIK = 6.                # ana döngü bu kadar saniye adım atmazsa "yanıt vermiyor" sayılır
KILITLENME = 20          # bekçi art arda bu kadar yoklamada (yaklaşık saniye) adım görmezse "kilitlendi" sayılır
kurtarici = None         # kilitlenince bekçinin (kendi iş parçacığından) bir kez çağıracağı işlev; uygulama verir
kapanmali = None         # ana döngü adım atmıyorken bekçinin sorduğu işlev: "yerime yeni bir kedi açıldı mı?"
EN_COK_DOKUM = 4         # bir açılışta en çok bu kadar iş parçacığı dökümü yazılır

_kilit = threading.Lock()
_yol = None              # kayıt dosyasının yolu (None: kayıt kapalı)
_cokme = None            # çökme kaydı (açık tutulur: çökme anında dosya açılamaz)
_yazilan = 0
_doldu = False
_son_adim = None         # ana döngünün son adımının zamanı (bekçi için); None: bekçi beklemede
_dokum = 0
_bekci_var = False


def _ham(metin):
    """Zaman damgasız yazar (Python'un kendi hata dökümleri buradan geçer)."""
    global _yazilan, _doldu
    with _kilit:
        if _yol is None or _doldu or not metin:
            return
        try:
            if _yazilan + len(metin) > SINIR:
                _doldu = True
                metin = "\n(kayıt doldu; gerisi yazılmadı)\n"
            with open(_yol, "a", encoding="utf8", errors="replace") as f:
                f.write(metin)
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
    """Tanılama raporu için: önceki açılışların ve şimdikinin kayıtlarının son satırları (eskiden yeniye)."""
    satirlar = []
    for ad in tuple(reversed(ESKILER)) + (AD, COKME):
        try:
            with open(os.path.join(str(klasor), ad), encoding="utf8", errors="replace") as f:
                parca = f.read().splitlines()[-n:]
        except OSError:
            continue
        if parca:
            satirlar += [f"--- {ad}"] + parca
    return satirlar


def baslat(klasor, bekci=True):
    """Kaydı açar: önceki açılışların kayıtlarını bir basamak eskitir, yenisini başlatır. Hiçbir durumda hata vermez."""
    global _yol, _cokme, _yazilan, _doldu, _dokum, _bekci_var
    try:
        klasor = str(klasor)
        os.makedirs(klasor, exist_ok=True)
        yeni = os.path.join(klasor, AD)
        try:
            dolu = os.path.getsize(yeni) > 0
        except OSError:
            dolu = False
        if dolu:                                         # boş kayıt eskileri itmez
            adlar = (AD,) + ESKILER
            for yeni_ad, eski_ad in reversed(list(zip(adlar, adlar[1:]))):
                try:
                    os.replace(os.path.join(klasor, yeni_ad), os.path.join(klasor, eski_ad))
                except OSError:
                    pass
        with _kilit:
            with open(yeni, "w", encoding="utf8"):
                pass
            _yol, _yazilan, _doldu, _dokum = yeni, 0, False, 0
    except OSError:
        return False
    if sys.stderr is None or sys.stdout is None:         # pythonw: konsol yok, hatalar kayda yazılır
        sys.stderr = sys.stdout = _Akis()
    try:
        if not faulthandler.is_enabled():                # Python'un kendisi çökerse de iz kalsın
            _cokme = open(os.path.join(klasor, COKME), "a", encoding="utf8", errors="replace")
            faulthandler.enable(file=_cokme, all_threads=True)
    except (OSError, ValueError, RuntimeError):
        pass
    if bekci and not _bekci_var:
        _bekci_var = True
        threading.Thread(target=_bekci, name="gunluk-bekci", daemon=True).start()
    return True


def beklet():
    """Bekçiyi bir sonraki adıma kadar durdurur. Ana döngüyü bilerek durdurabilecek bir işten (işletim sisteminin
    dosya seçme penceresi gibi) hemen önce çağrılır; döngü yeniden adım atınca bekçi kendiliğinden sürer."""
    global _son_adim
    _son_adim = None


def nabiz():
    """Ana döngü her adımda çağırır: "yaşıyorum"."""
    global _son_adim
    _son_adim = time.monotonic()


def _bekci():
    """Ana döngü ESIK saniyedir adım atmıyorsa bunu ve o an her iş parçacığının ne yaptığını yazar."""
    global _dokum
    durdu, durgun, onceki, cagrildi = False, 0, None, False
    while True:
        time.sleep(1.)
        son = _son_adim
        if son is None:
            durdu, durgun, onceki = False, 0, None
            continue
        # Kilitlenme, geçen süreyle değil yoklama sayısıyla ölçülür: bilgisayar uykuya dalınca iki iş parçacığı da
        # durur; uyanınca saat ileri sıçramış olur ama bekçi yalnızca bir yoklama yapmıştır (yanlış alarm olmaz).
        durgun = durgun + 1 if son == onceki else 0
        onceki = son
        if durgun >= 2 and kapanmali is not None:        # ana döngü adım atmıyor: kapanma isteğini o göremez
            try:
                if kapanmali():
                    yaz("yerime yeni bir kedi açıldı; ana döngü yanıt vermediği için bekçi kapatıyor")
                    os._exit(0)
            except Exception:
                hata("kapanma isteği okunamadı:")
        if durgun >= KILITLENME and not cagrildi and kurtarici is not None:
            cagrildi = True
            yaz(f"ANA DÖNGÜ KİLİTLENDİ: {durgun} yoklamadır adım yok; kurtarıcı çağrılıyor")
            try:
                kurtarici()
            except Exception:
                hata("kurtarıcı çalışmadı:")
        gecen = time.monotonic() - son
        if gecen > ESIK and not durdu:
            durdu = True
            yaz(f"ANA DÖNGÜ YANIT VERMİYOR: {gecen:.0f} saniyedir adım atılmadı. İş parçacıkları:")
            with _kilit:
                if _yol is not None and _dokum < EN_COK_DOKUM:
                    _dokum += 1
                    try:
                        with open(_yol, "a", encoding="utf8", errors="replace") as f:
                            faulthandler.dump_traceback(file=f, all_threads=True)
                    except (OSError, ValueError, RuntimeError):
                        pass
        elif gecen < 2. and durdu:
            durdu = False
            yaz("ana döngü yeniden çalışıyor")
