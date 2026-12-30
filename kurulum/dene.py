"""Kurulum programını derleme makinesinde (Windows) gerçekten dener. Her adım sonucunu GitHub notu olarak yazar.

    python kurulum/dene.py test         bütün testleri çalıştırır
    python kurulum/dene.py paket        build/uygulama klasöründeki kediyi açar; çalışıyor mu?
    python kurulum/dene.py kurulum      kurulum programını sessizce çalıştırır; kısayol, dosyalar, açılış
    python kurulum/dene.py guncelleme   kurulu kediye eski sürüm numarası verir; açık depodan kendini güncelliyor mu?
    python kurulum/dene.py kaldir       kaldırır; klasör ve kayıtlar gidiyor mu?

Kedi açılırken hata verirse konsollu Python'la bir kez daha açılıp hata yazısı nota eklenir."""
import json
import os
import re
import subprocess
import sys
import time
from pathlib import Path

KOK = Path(__file__).resolve().parent.parent
PAKET = KOK / "build" / "uygulama"
KURULUM = KOK / "build" / "PixelKedi-Kurulum.exe"
KURULU = Path(os.environ.get("LOCALAPPDATA", "")) / "Programs" / "PixelKedi"
AYAR = Path(os.environ.get("APPDATA", "")) / "pixel-kedi"
BASLATICI = "PixelKedi.exe"


def bildir(baslik, metin, tur="notice"):
    metin = str(metin).replace("%", "%25").replace("\r", "").replace("\n", "%0A")
    print(f"::{tur} title={baslik}::{metin}", flush=True)


def kal(baslik, metin):
    bildir(baslik, metin, "error")
    raise SystemExit(1)


def surecler():
    """Çalışan PixelKedi.exe süreçlerinin numaraları."""
    c = subprocess.run(["tasklist", "/FI", f"IMAGENAME eq {BASLATICI}", "/FO", "CSV", "/NH"], capture_output=True, text=True)
    return [int(m.group(1)) for m in re.finditer(r'"%s","(\d+)"' % re.escape(BASLATICI), c.stdout, re.I)]


def kapat():
    subprocess.run(["taskkill", "/IM", BASLATICI, "/F"], capture_output=True)
    time.sleep(1.5)


def surum(klasor):
    return re.search(r'^SURUM = "([0-9.]+)"', (Path(klasor) / "kedi" / "__init__.py").read_text("utf8"), re.M).group(1)


def ayar_yaz(**ek):
    AYAR.mkdir(parents=True, exist_ok=True)
    (AYAR / "ayar.json").write_text(json.dumps(dict(avatar_secildi=True, dil="tr", **ek)), "utf8")
    for ad in ("kedi.log",):
        try:
            (AYAR / ad).unlink()
        except OSError:
            pass


def hata_yazisi(klasor):
    """Kedi açılamıyorsa nedenini bulur: konsollu Python'la açıp hata çıktısını okur, günlüğe bakar."""
    parcalar = []
    py = Path(klasor) / "runtime" / "python.exe"
    try:
        c = subprocess.run([str(py), str(Path(klasor) / "pixel_kedi.py")], capture_output=True, text=True, timeout=25,
                           cwd=str(klasor), encoding="utf8", errors="replace")
        parcalar.append(f"çıkış {c.returncode}\n{(c.stderr or c.stdout)[-1500:]}")
    except subprocess.TimeoutExpired as e:
        parcalar.append("konsollu Python'la 25 sn çalıştı (hata vermedi)\n" + str((e.stderr or b"")[-600:]))
    except OSError as e:
        parcalar.append(f"python.exe çalıştırılamadı: {e}")
    gunluk = AYAR / "kedi.log"
    if gunluk.exists():
        parcalar.append("kedi.log:\n" + gunluk.read_text("utf8", errors="replace")[-1200:])
    return "\n".join(parcalar)


def ac(klasor):
    return subprocess.Popen([str(Path(klasor) / "runtime" / BASLATICI), str(Path(klasor) / "pixel_kedi.py")], cwd=str(klasor))


def calisiyor_mu(klasor, baslik, sure=20):
    """Kediyi açar; `sure` saniye sonra hâlâ çalışıyorsa ve günlüğünde hata yoksa geçer."""
    kapat()
    t = time.time()
    p = ac(klasor)
    time.sleep(sure)
    gunluk = AYAR / "kedi.log"
    yazi = gunluk.read_text("utf8", errors="replace") if gunluk.exists() else ""
    if p.poll() is not None or "Traceback" in yazi:
        kapat()
        kal(baslik, f"kedi açılmadı ya da hata verdi (çıkış {p.poll()})\n{yazi[-800:]}\n{hata_yazisi(klasor)}")
    bildir(baslik, f"kedi açıldı ve {time.time() - t:.0f} sn sorunsuz çalıştı (süreç {len(surecler())}, günlük {len(yazi)} bayt)")
    kapat()


def paket():
    for gerekli in ("pixel_kedi.py", "surum.json", "kedi/uygulama.py", "assets/kedi.ico", f"runtime/{BASLATICI}",
                    "runtime/python.exe", "runtime/Lib/site-packages/PySide6/QtWidgets.pyd"):
        if not (PAKET / gerekli).exists():
            kal("Paket denemesi", f"eksik dosya: {gerekli}")
    c = subprocess.run([str(PAKET / "runtime" / "python.exe"), "-c",
                        "import sys, ssl, PySide6.QtWidgets, kedi, kedi.guncelle as g; "
                        "print(sys.version.split()[0], PySide6.__version__, kedi.SURUM, g.kurulum_bicimi(), g.KOK)"],
                       capture_output=True, text=True, cwd=str(PAKET), encoding="utf8", errors="replace")
    if c.returncode != 0:
        kal("Paket denemesi", f"gömülü Python uygulamayı yükleyemedi\n{c.stderr[-1500:]}")
    bildir("Paket denemesi", "gömülü Python uygulamayı yükledi: " + c.stdout.strip())
    c2 = subprocess.run([str(PAKET / "runtime" / "python.exe"), "-c",
                         "from kedi import acilis; print(acilis.simgeleri_yenile())"],
                        capture_output=True, text=True, cwd=str(PAKET), encoding="utf8", errors="replace")
    if c2.returncode != 0 or c2.stdout.strip() != "True":
        kal("Paket denemesi", f"kısayol simgeleri yenilenemedi\n{c2.stdout}{c2.stderr[-800:]}")
    if " kurulum " not in f" {c.stdout} ":
        kal("Paket denemesi", "kurulum biçimi 'kurulum' olarak algılanmadı: " + c.stdout.strip())
    ayar_yaz(guncelleme="kapali")
    calisiyor_mu(PAKET, "Paket denemesi")


def kurulum():
    if not KURULUM.exists():
        kal("Kurulum denemesi", "kurulum programı üretilmemiş")
    kapat()
    t = time.time()
    c = subprocess.run([str(KURULUM), "/VERYSILENT", "/SUPPRESSMSGBOXES", "/NORESTART", "/SP-", "/TASKS=masaustu,acilis",
                        f"/LOG={KOK / 'build' / 'kurulum.log'}"], timeout=600)
    if c.returncode != 0:
        gunluk = (KOK / "build" / "kurulum.log")
        kal("Kurulum denemesi", f"kurulum programı {c.returncode} ile çıktı\n" +
            (gunluk.read_text("utf8", errors="replace")[-1500:] if gunluk.exists() else ""))
    kisayol = Path(os.environ["APPDATA"]) / "Microsoft" / "Windows" / "Start Menu" / "Programs" / "Pixel Kedi.lnk"
    masaustu = [p for p in (Path(os.environ["USERPROFILE"]) / "Desktop", Path(os.environ["USERPROFILE"]) / "OneDrive" / "Desktop")
                if (p / "Pixel Kedi.lnk").exists()]
    acilis = subprocess.run(["reg", "query", r"HKCU\Software\Microsoft\Windows\CurrentVersion\Run", "/v", "PixelKedi"],
                            capture_output=True, text=True)
    eksik = [ad for ad, var in (("klasör", (KURULU / "pixel_kedi.py").exists()), ("başlatıcı", (KURULU / "runtime" / BASLATICI).exists()),
                                ("kaldırıcı", (KURULU / "unins000.exe").exists()), ("Başlat menüsü kısayolu", kisayol.exists()),
                                ("masaüstü kısayolu", bool(masaustu)), ("açılış kaydı", acilis.returncode == 0)) if not var]
    if eksik:
        kal("Kurulum denemesi", "kurulumdan sonra eksik: " + ", ".join(eksik))
    bildir("Kurulum denemesi", f"{KURULUM.stat().st_size / 2 ** 20:.1f} MB'lık kurulum programı {time.time() - t:.0f} sn'de kurdu: "
                               f"klasör, başlatıcı, kaldırıcı, Başlat menüsü ve masaüstü kısayolu, açılış kaydı yerinde · sürüm {surum(KURULU)}")
    ayar_yaz(guncelleme="kapali")
    calisiyor_mu(KURULU, "Kurulum denemesi")


def guncelleme():
    """Kurulu kedi, açık depodaki sürümden eski görünecek şekilde değiştirilir ve kendi hâline bırakılır."""
    kapat()
    asil = surum(KURULU)
    p = KURULU / "kedi" / "__init__.py"
    p.write_text(p.read_text("utf8").replace(f'SURUM = "{asil}"', 'SURUM = "0.0.1"'), "utf8")
    b = json.loads((KURULU / "surum.json").read_text("utf8"))
    b["surum"] = "0.0.1"
    (KURULU / "surum.json").write_text(json.dumps(b), "utf8")
    (KURULU / "benim_dosyam.txt").write_text("kullanıcının dosyası", "utf8")
    ayar_yaz(guncelleme="otomatik")
    t = time.time()
    ilk = ac(KURULU)
    c = KURULU / ".guncelleme"
    durum = ""
    while time.time() - t < 150:
        time.sleep(2)
        try:
            simdiki = surum(KURULU)
        except (OSError, AttributeError):
            simdiki = "?"
        durum = (f"sürüm {simdiki} · ilk süreç {'kapandı' if ilk.poll() is not None else 'açık'} · çalışan süreç {len(surecler())} · "
                 f"deneme kaydı {'var' if (c / 'deneme.json').exists() else 'yok'} · işlem kaydı {'var' if (c / 'islem.json').exists() else 'yok'}")
        if simdiki not in ("0.0.1", "?") and ilk.poll() is not None and surecler() and not (c / "deneme.json").exists() \
                and not (c / "islem.json").exists():
            break
    else:
        gunluk = AYAR / "kedi.log"
        yazi = gunluk.read_text("utf8", errors="replace")[-1000:] if gunluk.exists() else ""
        kapat()
        kal("Güncelleme denemesi", f"150 sn içinde güncellenmedi: {durum}\n.guncelleme: "
            f"{[x.name for x in c.iterdir()] if c.exists() else 'yok'}\nkedi.log: {yazi}\n{hata_yazisi(KURULU)}")
    sure = time.time() - t
    time.sleep(6)                                         # yeni sürüm bir süre daha ayakta mı
    gunluk = AYAR / "kedi.log"
    yazi = gunluk.read_text("utf8", errors="replace") if gunluk.exists() else ""
    if not surecler() or "Traceback" in yazi or (KURULU / "benim_dosyam.txt").read_text("utf8") != "kullanıcının dosyası":
        kapat()
        kal("Güncelleme denemesi", f"güncellemeden sonra sorun: süreç {len(surecler())}\n{yazi[-1000:]}")
    bildir("Güncelleme denemesi", f"kurulu kedi açık depodan kendini güncelledi: 0.0.1 -> {surum(KURULU)}, {sure:.0f} sn; "
                                  "yeniden açıldı, kurulumu onayladı, kullanıcının dosyası yerinde")
    kapat()


def kaldir():
    kapat()
    kaldirici = KURULU / "unins000.exe"
    if not kaldirici.exists():
        kal("Kaldırma denemesi", "kaldırıcı yok")
    subprocess.run([str(kaldirici), "/VERYSILENT", "/SUPPRESSMSGBOXES", "/NORESTART"], timeout=300)
    for _ in range(30):                                   # (kaldırıcı kendini geçici klasöre kopyalayıp oradan sürer)
        if not KURULU.exists():
            break
        time.sleep(1)
    kisayol = Path(os.environ["APPDATA"]) / "Microsoft" / "Windows" / "Start Menu" / "Programs" / "Pixel Kedi.lnk"
    acilis = subprocess.run(["reg", "query", r"HKCU\Software\Microsoft\Windows\CurrentVersion\Run", "/v", "PixelKedi"],
                            capture_output=True, text=True)
    kalan = [ad for ad, var in (("klasör", KURULU.exists()), ("Başlat menüsü kısayolu", kisayol.exists()),
                                ("açılış kaydı", acilis.returncode == 0)) if var]
    if kalan:
        kal("Kaldırma denemesi", "kaldırdıktan sonra kalan: " + ", ".join(kalan) +
            (f" ({[x.name for x in KURULU.iterdir()][:8]})" if KURULU.exists() else ""))
    bildir("Kaldırma denemesi", f"klasör, kısayollar ve açılış kaydı silindi; ayarlar yerinde: {(AYAR / 'ayar.json').exists()}")


def test():
    """Bütün testleri Windows'ta çalıştırır; sonucu ve kalan testleri nota yazar."""
    c = subprocess.run([sys.executable, "-m", "pytest", "-q", "testler", "-p", "no:cacheprovider"], capture_output=True,
                       text=True, encoding="utf8", errors="replace", cwd=str(KOK), env=dict(os.environ, QT_QPA_PLATFORM="offscreen"))
    print(c.stdout[-8000:])
    print(c.stderr[-2000:])
    satirlar = c.stdout.strip().splitlines() or ["(çıktı yok)"]
    if c.returncode != 0:
        kalanlar = [x for x in satirlar if x.startswith(("FAILED", "ERROR"))][:10]
        ayrinti = [x for x in satirlar if x.startswith("E  ")][:14]
        kal("Testler (Windows)", "\n".join([satirlar[-1]] + kalanlar + ayrinti)[:3500] + "\n" + c.stderr[-500:])
    bildir("Testler (Windows)", satirlar[-1])


if __name__ == "__main__":
    {"test": test, "paket": paket, "kurulum": kurulum, "guncelleme": guncelleme, "kaldir": kaldir}[sys.argv[1]]()
