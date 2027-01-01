"""Kurulum programını derleme makinesinde (Windows) gerçekten dener. Her adım sonucunu GitHub notu olarak yazar.

    python kurulum/dene.py test         bütün testleri çalıştırır
    python kurulum/dene.py paket        build/uygulama klasöründeki kediyi açar; çalışıyor mu?
    python kurulum/dene.py kurulum      kurulum programını sessizce çalıştırır; kısayol, dosyalar, açılış
    python kurulum/dene.py guncelleme   kurulu kediye eski sürüm numarası verir; açık depodan kendini güncelliyor mu?
    python kurulum/dene.py sor          aynısı "önce sor" kipinde: pencere açıkken kedi yaşıyor mu, "Kur" kuruyor mu?
    python kurulum/dene.py cift         kedi ikinci kez açılınca tek kedi kalıyor mu (eskisi takılmış olsa da)?
    python kurulum/dene.py telas        güncelleme kurulurken (yavaş antivirüs taklidi) kedi yeniden açılırsa bozuluyor mu?
    python kurulum/dene.py engel        güncelleme hiç kurulamıyorsa kedi döngüye girmeden şimdiki sürümle kalıyor mu?
    python kurulum/dene.py pencere      kedi gerçek bir pencerenin üstündeyken donuyor mu?
    python kurulum/dene.py kaldir       kaldırır; klasör ve kayıtlar gidiyor mu?
    python kurulum/dene.py yukseltme    eski sürümün üstüne kurar; eski kedi kapanıyor, kısayollar yenileniyor mu?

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
BASLATICI = "pythonw.exe"                # kedi, gömülü Python'un kendi (imzalı, adı değiştirilmemiş) programıyla açılır
ESKI_BASLATICI = "PixelKedi.exe"         # 0.14.3 ve öncesi: pythonw.exe'nin adı değiştirilmiş kopyası
ESKI_KURULUM = "https://github.com/Venfurtina/pixel-kedi/releases/download/v0.14.3/PixelKedi-Kurulum.exe"


def bildir(baslik, metin, tur="notice"):
    metin = str(metin).replace("%", "%25").replace("\r", "").replace("\n", "%0A")
    print(f"::{tur} title={baslik}::{metin}", flush=True)


def kal(baslik, metin):
    bildir(baslik, metin, "error")
    raise SystemExit(1)


def surecler(ad=BASLATICI):
    """Çalışan kedi süreçlerinin numaraları (derleme makinesinde başka pythonw.exe çalışmaz)."""
    c = subprocess.run(["tasklist", "/FI", f"IMAGENAME eq {ad}", "/FO", "CSV", "/NH"], capture_output=True, text=True)
    return [int(m.group(1)) for m in re.finditer(r'"%s","(\d+)"' % re.escape(ad), c.stdout, re.I)]


def kapat():
    """Denemeler arasında temizlik (yalnızca derleme makinesinde: bütün kedi süreçlerini sonlandırır)."""
    for ad in (BASLATICI, ESKI_BASLATICI):
        subprocess.run(["taskkill", "/IM", ad, "/F"], capture_output=True)
    time.sleep(1.5)


def kisayol_hedefi(yol):
    """Bir .lnk kısayolunun açtığı program ve argümanları."""
    c = subprocess.run(["powershell", "-NoProfile", "-Command",
                        f"$k = (New-Object -ComObject WScript.Shell).CreateShortcut('{yol}'); Write-Output ($k.TargetPath + '|' + $k.Arguments)"],
                       capture_output=True, text=True)
    return c.stdout.strip()


def acilis_kaydi():
    c = subprocess.run(["reg", "query", r"HKCU\Software\Microsoft\Windows\CurrentVersion\Run", "/v", "PixelKedi"],
                       capture_output=True, text=True)
    return c.stdout if c.returncode == 0 else ""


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


def ac(klasor, **ortam):
    return subprocess.Popen([str(Path(klasor) / "runtime" / BASLATICI), str(Path(klasor) / "pixel_kedi.py")], cwd=str(klasor),
                            env=dict(os.environ, **ortam))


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
    if (PAKET / "runtime" / ESKI_BASLATICI).exists():
        kal("Paket denemesi", "pakette adı değiştirilmiş program kopyası var")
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
    hedef = kisayol_hedefi(kisayol) if kisayol.exists() else ""
    eksik = [ad for ad, var in (("klasör", (KURULU / "pixel_kedi.py").exists()), ("başlatıcı", (KURULU / "runtime" / BASLATICI).exists()),
                                ("kaldırıcı", (KURULU / "unins000.exe").exists()), ("Başlat menüsü kısayolu", kisayol.exists()),
                                ("masaüstü kısayolu", bool(masaustu)), ("açılış kaydı", bool(acilis_kaydi())),
                                ("kısayol pythonw.exe'yi açıyor", f"runtime\\{BASLATICI}|".lower() in hedef.lower() and "pixel_kedi.py" in hedef),
                                ("açılış kaydı pythonw.exe'yi açıyor", f"runtime\\{BASLATICI}".lower() in acilis_kaydi().lower()),
                                ("adı değiştirilmiş kopya yok", not (KURULU / "runtime" / ESKI_BASLATICI).exists())) if not var]
    if eksik:
        kal("Kurulum denemesi", "kurulumdan sonra eksik: " + ", ".join(eksik) + f"\nkısayol: {hedef}\n{acilis_kaydi()[-300:]}")
    bildir("Kurulum denemesi", f"{KURULUM.stat().st_size / 2 ** 20:.1f} MB'lık kurulum programı {time.time() - t:.0f} sn'de kurdu: "
                               f"klasör, başlatıcı, kaldırıcı, Başlat menüsü ve masaüstü kısayolu, açılış kaydı yerinde · sürüm {surum(KURULU)}")
    ayar_yaz(guncelleme="kapali")
    calisiyor_mu(KURULU, "Kurulum denemesi")


def eski_surum_yap():
    """Kurulu kediyi, depodaki sürümden eski görünecek şekilde değiştirir. Ana dal dışındaki derlemelerde
    güncelleme kaynağı da o dal yapılır: böylece denenen, yayınlanmamış yeni kodun kendisidir."""
    asil = surum(KURULU)
    p = KURULU / "kedi" / "__init__.py"
    p.write_text(p.read_text("utf8").replace(f'SURUM = "{asil}"', 'SURUM = "0.0.1"'), "utf8")
    b = json.loads((KURULU / "surum.json").read_text("utf8"))
    b["surum"] = "0.0.1"
    (KURULU / "surum.json").write_text(json.dumps(b), "utf8")
    (KURULU / "benim_dosyam.txt").write_text("kullanıcının dosyası", "utf8")
    dal = os.environ.get("GITHUB_REF_NAME", "main")
    if dal != "main":
        g = KURULU / "kedi" / "guncelle.py"
        eski = 'SAHIP, DEPO, DAL = "Venfurtina", "pixel-kedi", "main"'
        yazi = g.read_text("utf8")
        if eski not in yazi:
            kal("Güncelleme denemesi", "güncelleme adresi satırı bulunamadı")
        g.write_text(yazi.replace(eski, eski.replace('"main"', json.dumps(dal))), "utf8")
    return dal


def guncellenmesini_bekle(baslik, ilk, t, sure=150):
    """Kurulu kedi kendini güncelleyip yeniden açılana ve kurulumu onaylayana kadar bekler; geçen süreyi döndürür."""
    c = KURULU / ".guncelleme"
    durum = ""
    while time.time() - t < sure:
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
        kal(baslik, f"{sure} sn içinde güncellenmedi: {durum}\n.guncelleme: "
            f"{[x.name for x in c.iterdir()] if c.exists() else 'yok'}\nkedi.log: {yazi}\n{hata_yazisi(KURULU)}")
    gecen = time.time() - t
    time.sleep(6)                                         # yeni sürüm bir süre daha ayakta mı
    gunluk = AYAR / "kedi.log"
    yazi = gunluk.read_text("utf8", errors="replace") if gunluk.exists() else ""
    if len(surecler()) != 1 or "Traceback" in yazi or (KURULU / "benim_dosyam.txt").read_text("utf8") != "kullanıcının dosyası":
        kapat()
        kal(baslik, f"güncellemeden sonra sorun: süreç {len(surecler())}\n{yazi[-1000:]}")
    return gecen


def guncelleme():
    """Kurulu kedi, depodaki sürümden eski görünecek şekilde değiştirilir ve kendi hâline bırakılır ("kendiliğinden")."""
    kapat()
    dal = eski_surum_yap()
    ayar_yaz(guncelleme="otomatik")
    t = time.time()
    ilk = ac(KURULU)
    sure = guncellenmesini_bekle("Güncelleme denemesi", ilk, t)
    bildir("Güncelleme denemesi", f"kurulu kedi depodan ({dal}) kendini güncelledi: 0.0.1 -> {surum(KURULU)}, {sure:.0f} sn; "
                                  "yeniden açıldı, kurulumu onayladı, kullanıcının dosyası yerinde")
    kapat()


def sor():
    """"Önce sor" kipi (varsayılan). Kurulu kedi yeni sürümü haber verir ve kurulum programını indirtir; kendi
    dosyalarını değiştirmez. Pencere birkaç saniye açık kalır (o sırada kedinin döngüsü çalışmalı), sonra "İndir"
    denir: tarayıcıda kurulum programının adresi açılmalı; arşiv inmemeli, sürüm değişmemeli, kedi yeniden başlamamalı."""
    kapat()
    eski_surum_yap()
    ayar_yaz(guncelleme="sor")
    for p in AYAR.glob("kedi*.log"):
        p.unlink()
    nabiz, adres = KOK / "build" / "nabiz.json", KOK / "build" / "adres.txt"
    for p in (nabiz, adres):
        if p.exists():
            p.unlink()
    t = time.time()
    ilk = ac(KURULU, PIXEL_KEDI_DENEME_YANIT="kur", PIXEL_KEDI_DENEME_NABIZ=str(nabiz), PIXEL_KEDI_DENEME_ADRES=str(adres))
    acikken, son = [], None
    while time.time() - t < 60:
        time.sleep(.3)
        try:
            n = json.loads(nabiz.read_text("utf8"))
        except (OSError, ValueError):
            continue
        son = n
        if n.get("soru"):
            acikken.append(n["sayac"])
        elif acikken:
            break
    kayit = lambda: "".join(p.read_text("utf8", errors="replace") for p in sorted(AYAR.glob("kedi*.log")))   # noqa: E731
    if len(acikken) < 2 or acikken[-1] <= acikken[0]:
        kapat()
        kal("Sorarak güncelleme", f"pencere açıkken kedinin döngüsü ilerlemedi: örnekler {acikken[:12]}, son nabız {son}\n{kayit()[-1000:]}")
    time.sleep(20)                                        # "İndir" dendi: bundan sonra hiçbir şey değişmemeli
    c = KURULU / ".guncelleme"
    acilan = adres.read_text("utf8") if adres.exists() else ""
    beklenen = "https://github.com/Venfurtina/pixel-kedi/releases/latest/download/PixelKedi-Kurulum.exe"
    sorun = [ad for ad, var in (("tarayıcıda kurulum programının adresi açıldı", acilan == beklenen),
                                ("sürüm değişmedi", surum(KURULU) == "0.0.1"),
                                ("kedi yeniden başlamadı", ilk.poll() is None and len(surecler()) == 1),
                                ("hiçbir şey indirilip hazırlanmadı", not c.exists()),
                                ("kullanıcının dosyası yerinde",
                                 (KURULU / "benim_dosyam.txt").read_text("utf8") == "kullanıcının dosyası"),
                                ("kayıtta hata yok", "Traceback" not in kayit() and "ana döngüde hata" not in kayit())) if not var]
    if sorun:
        durum = f"açılan adres: {acilan!r}, .guncelleme: {[x.name for x in c.iterdir()] if c.exists() else 'yok'}"
        kapat()
        kal("Sorarak güncelleme", "sağlanmayan: " + ", ".join(sorun) + f"\n{durum}\n{kayit()[-1200:]}")
    bildir("Sorarak güncelleme", f"pencere açıkken kedi yaşadı (nabız {acikken[0]} -> {acikken[-1]}); \"İndir\" denince tarayıcıda "
                                 "kurulum programının adresi açıldı; kedi kendi dosyalarına dokunmadı, arşiv indirmedi, yeniden başlamadı")
    kapat()


def cift():
    """Kedi ikinci kez açılınca yenisi eskisinin yerini alır: ekranda tek kedi kalır. Eskisi takılmışsa sonlandırılır."""
    kapat()
    ayar_yaz(guncelleme="kapali")
    a = ac(KURULU)
    time.sleep(9)
    t = time.time()
    b = ac(KURULU)
    while time.time() - t < 15 and a.poll() is None:
        time.sleep(.3)
    devir = time.time() - t
    time.sleep(6)
    if a.poll() is None or b.poll() is not None or len(surecler()) != 1:
        durum = f"eski {'açık' if a.poll() is None else 'kapandı'}, yeni {'açık' if b.poll() is None else 'kapandı'}, süreç {len(surecler())}"
        kapat()
        kal("Çift açılış", f"ikinci açılıştan sonra tek kedi kalmadı: {durum}\n{hata_yazisi(KURULU)}")
    kapat()
    a = ac(KURULU, PIXEL_KEDI_DENEME_TAKIL="5")           # 5 sn sonra yanıt vermez olur
    time.sleep(10)
    t = time.time()
    b = ac(KURULU)
    while time.time() - t < 25 and a.poll() is None:
        time.sleep(.3)
    devir2 = time.time() - t
    time.sleep(6)
    if a.poll() is None or b.poll() is not None or len(surecler()) != 1:
        durum = f"takılan {'açık' if a.poll() is None else 'kapandı'}, yeni {'açık' if b.poll() is None else 'kapandı'}, süreç {len(surecler())}"
        kapat()
        kal("Çift açılış", f"takılmış kedinin yerine yenisi geçemedi: {durum}\n{hata_yazisi(KURULU)}")
    # takılan kedi iz bıraktı mı: bekçi, ana döngünün durduğunu ve o an ne yapıldığını kayda yazmış olmalı
    kayit = "".join(p.read_text("utf8", errors="replace") for p in sorted(AYAR.glob("kedi*.log")))
    if "ANA DÖNGÜ YANIT VERMİYOR" not in kayit or "_yokla" not in kayit:
        kapat()
        kal("Çift açılış", f"takılan kedi kayda iz bırakmadı:\n{kayit[-1200:]}")
    # kurulum programının kullandığı "--kapat": açık kediyi kapatır, yenisini açmaz
    t = time.time()
    k = subprocess.run([str(KURULU / "runtime" / BASLATICI), str(KURULU / "pixel_kedi.py"), "--kapat"], cwd=str(KURULU), timeout=40)
    kapanis = time.time() - t
    time.sleep(2)
    if k.returncode != 0 or b.poll() is None or surecler():
        durum = f"komut {k.returncode}, kedi {'açık' if b.poll() is None else 'kapandı'}, süreç {len(surecler())}"
        kapat()
        kal("Çift açılış", f"--kapat açık kediyi kapatmadı: {durum}")
    bildir("Çift açılış", f"ikinci kez açılan kedi eskisinin yerini aldı ({devir:.1f} sn); takılmış kedi sonlandırıldı ve yenisi açıldı "
                          f"({devir2:.1f} sn), takılma kayda geçti; ikisinde de ekranda tek kedi kaldı; --kapat açık kediyi "
                          f"{kapanis:.1f} sn'de kapattı")
    kapat()


PENCERE_KOMUTU = ("Add-Type -AssemblyName System.Windows.Forms; $f = New-Object System.Windows.Forms.Form; "
                  "$f.Text = 'Pixel Kedi deneme penceresi'; $f.StartPosition = 'Manual'; $f.Left = 180; $f.Top = 260; "
                  "$f.Width = 520; $f.Height = 240; $f.TopMost = $true; [System.Windows.Forms.Application]::Run($f)")


def pencere():
    """Ekrana gerçek bir pencere açılır ve kedi onun üstüne konur. Kedi orada donmamalı: ana döngü hata vermeden
    dönmeli. (Pencere kimliği bir sayıdır; onu eşya rafı gibi okuyan bir hata kediyi pencereye çıkar çıkmaz donduruyordu.)"""
    kapat()
    ayar_yaz(guncelleme="kapali")
    for p in AYAR.glob("kedi*.log"):
        p.unlink()
    nabiz = KOK / "build" / "nabiz.json"
    if nabiz.exists():
        nabiz.unlink()
    acik = subprocess.Popen(["powershell", "-NoProfile", "-Command", PENCERE_KOMUTU])
    try:
        time.sleep(6)
        if acik.poll() is not None:
            kal("Pencere üstünde", f"deneme penceresi açılamadı (çıkış {acik.returncode})")
        ac(KURULU, PIXEL_KEDI_DENEME_PENCERE="1", PIXEL_KEDI_DENEME_NABIZ=str(nabiz))
        ornekler, t = [], time.time()
        while time.time() - t < 30:
            time.sleep(.5)
            try:
                ornekler.append(json.loads(nabiz.read_text("utf8")))
            except (OSError, ValueError):
                pass
        kayit = "".join(f"--- {p.name}\n" + p.read_text("utf8", errors="replace") for p in sorted(AYAR.glob("kedi*.log")))
        ustunde = [n for n in ornekler if n.get("pencerede")]
        sorun = [ad for ad, var in (("kedi pencerenin üstüne kondu", len(ustunde) >= 10),
                                    ("pencerenin üstündeyken ana döngü ilerledi",
                                     len(ustunde) >= 2 and ustunde[-1]["sayac"] - ustunde[0]["sayac"] >= 10),
                                    ("ana döngü hata vermedi", all(n.get("hata") == 0 for n in ornekler)),
                                    ("kayıtta hata yok", "ana döngüde hata" not in kayit and "Traceback" not in kayit),
                                    ("tek kedi çalışıyor", len(surecler()) == 1)) if not var]
        if sorun:
            kal("Pencere üstünde", "sağlanmayan: " + ", ".join(sorun) + f"\nörnekler: {ornekler[:3]} … {ornekler[-3:]}\n{kayit[-1500:]}")
        bildir("Pencere üstünde", f"kedi gerçek bir pencerenin üstündeyken {len(ustunde)} örnekte ana döngü hatasız ilerledi "
                                  f"(nabız {ustunde[0]['sayac']} -> {ustunde[-1]['sayac']})")
    finally:
        kapat()
        acik.kill()


def engel():
    """Güncelleme indirilir ama dosyalar yerine konamaz (dosyaları değiştirtmeyen antivirüs taklidi). Kedi şimdiki
    sürümle bir kez geri gelmeli; sonra kendiliğinden yeniden denememeli (sürekli kaybolup gelmemeli)."""
    kapat()
    dal = eski_surum_yap()
    ayar_yaz(guncelleme="otomatik")
    for p in AYAR.glob("kedi*.log"):
        p.unlink()
    c = KURULU / ".guncelleme"
    t = time.time()
    ac(KURULU, PIXEL_KEDI_DENEME_ENGEL="1")
    gorulen = []                                          # zaman içinde görülen süreç numaraları
    while time.time() - t < 75:
        time.sleep(1.)
        for pid in surecler():
            if pid not in gorulen:
                gorulen.append(pid)
    kayit = "".join(f"--- {p.name}\n" + p.read_text("utf8", errors="replace") for p in sorted(AYAR.glob("kedi*.log")))
    erteleme = json.loads((c / "ertele.json").read_text("utf8")) if (c / "ertele.json").exists() else {}
    sorun = [ad for ad, var in (("sürüm değişmedi", surum(KURULU) == "0.0.1"),
                                ("tek kedi çalışıyor", len(surecler()) == 1),
                                ("kedi yalnızca bir kez yeniden başladı", len(gorulen) == 2),
                                ("kurulum bir kez denendi", kayit.count("güncelleme KURULAMADI") == 1),
                                ("sürüm ertelendi", erteleme.get("sayi") == 1),
                                ("kayıtta bekletildiği yazıyor", "sonra yeniden denenecek" in kayit),
                                ("yarım iş kalmadı", not (c / "islem.json").exists() and not (c / "deneme.json").exists()),
                                ("hata dökümü yok", "Traceback" not in kayit),
                                ("kullanıcının dosyası yerinde",
                                 (KURULU / "benim_dosyam.txt").read_text("utf8") == "kullanıcının dosyası")) if not var]
    if sorun:
        kapat()
        kal("Kurulamayan güncelleme", "sağlanmayan: " + ", ".join(sorun) + f"\nsüreçler: {gorulen}, erteleme: {erteleme}\n{kayit[-1800:]}")
    bildir("Kurulamayan güncelleme", f"dosyalar yerine konamadı ({dal}): kedi şimdiki sürümle bir kez geri geldi, 75 sn boyunca "
                                     "yeniden denemedi (süreç sayısı 2), sürüm ertelendi, nedeni kayda yazıldı")
    kapat()


def kilit_tutuluyor(yol):
    """Güncelleme kilidini şu an bir süreç tutuyor mu (yani dosyalar şu an yerine konuyor mu)?"""
    import msvcrt
    try:
        f = open(yol, "a+b")
    except OSError:
        return False
    try:
        f.seek(0)
        msvcrt.locking(f.fileno(), msvcrt.LK_NBLCK, 1)
    except OSError:
        f.close()
        return True
    f.seek(0)
    msvcrt.locking(f.fileno(), msvcrt.LK_UNLCK, 1)
    f.close()
    return False


def telas():
    """Telaşlı kullanıcı: güncelleme dosyaları yerine konurken (antivirüs taradığı için uzun süren kurulum taklidi)
    kedi iki kez daha açılır. Kurulum bozulmamalı, geri alınmamalı; sonunda yeni sürümle tek kedi kalmalı."""
    kapat()
    dal = eski_surum_yap()
    ayar_yaz(guncelleme="otomatik")
    for p in AYAR.glob("kedi*.log"):
        p.unlink()
    c = KURULU / ".guncelleme"
    t = time.time()
    ac(KURULU, PIXEL_KEDI_DENEME_YAVAS="8")               # dosyalar yerine konmadan önce 8 sn bekler (kilidi tutarak)
    while time.time() - t < 120 and not ((c / "kilit").exists() and kilit_tutuluyor(c / "kilit")):
        time.sleep(.15)
    if not kilit_tutuluyor(c / "kilit"):
        kapat()
        kal("Telaşlı açılış", f"120 sn içinde kurulum başlamadı\n{hata_yazisi(KURULU)}")
    basladi = time.time() - t
    if surum(KURULU) != "0.0.1":
        kapat()
        kal("Telaşlı açılış", "kilit tutulurken dosyalar çoktan değişmişti (deneme kurulumun içine denk gelmedi)")
    time.sleep(1.)
    ac(KURULU)                                            # "kedi kayboldu, yeniden açayım"
    time.sleep(2.)
    ac(KURULU)                                            # "hâlâ gelmedi"
    durum, saglam = "", 0
    while time.time() - t < 180:
        time.sleep(2)
        try:
            simdiki = surum(KURULU)
        except (OSError, AttributeError):
            simdiki = "?"
        durum = (f"sürüm {simdiki} · çalışan süreç {len(surecler())} · deneme kaydı {'var' if (c / 'deneme.json').exists() else 'yok'} · "
                 f"işlem kaydı {'var' if (c / 'islem.json').exists() else 'yok'} · atla kaydı {'var' if (c / 'atla.json').exists() else 'yok'}")
        tamam = (simdiki not in ("0.0.1", "?") and len(surecler()) == 1 and not (c / "deneme.json").exists()
                 and not (c / "islem.json").exists())
        saglam = saglam + 1 if tamam else 0
        if saglam >= 4:                                   # 8 sn boyunca aynı sağlam durum
            break
    kayit = "".join(f"--- {p.name}\n" + p.read_text("utf8", errors="replace") for p in sorted(AYAR.glob("kedi*.log")))
    if saglam < 4 or (c / "atla.json").exists() or "Traceback" in kayit or "dönüldü" in kayit \
            or (KURULU / "benim_dosyam.txt").read_text("utf8") != "kullanıcının dosyası":
        kapat()
        kal("Telaşlı açılış", f"kurulum sırasında yeniden açılınca bozuldu: {durum}\n{kayit[-1500:]}")
    if "güncelleme kuruldu" not in kayit:
        kapat()
        kal("Telaşlı açılış", f"kayıtta kurulumun izi yok:\n{kayit[-1500:]}")
    bildir("Telaşlı açılış", f"kurulum {basladi:.0f}. sn'de başladı; dosyalar yerine konurken kedi iki kez daha açıldı: kurulum "
                             f"bozulmadı, geri alınmadı; depodan ({dal}) 0.0.1 -> {surum(KURULU)}, {time.time() - t:.0f} sn sonunda tek kedi")
    kapat()


def yukseltme():
    """Eski sürümün (0.14.3: kedi PixelKedi.exe adıyla çalışır) üstüne yeni kurulum: açık eski kedi kapatılmalı,
    adı değiştirilmiş kopya silinmeli, kısayollar ve açılış kaydı pythonw.exe'ye dönmeli, yeni kedi açılmalı."""
    import urllib.request
    kapat()
    eski = KOK / "build" / "eski-kurulum.exe"
    with urllib.request.urlopen(ESKI_KURULUM, timeout=180) as y:
        eski.write_bytes(y.read())
    c = subprocess.run([str(eski), "/VERYSILENT", "/SUPPRESSMSGBOXES", "/NORESTART", "/SP-", "/TASKS=masaustu,acilis"], timeout=600)
    if c.returncode != 0 or not (KURULU / "runtime" / ESKI_BASLATICI).exists():
        kal("Üstüne kurma", f"eski sürüm kurulamadı (çıkış {c.returncode})")
    eski_surum = surum(KURULU)
    ayar_yaz(guncelleme="kapali")
    subprocess.Popen([str(KURULU / "runtime" / ESKI_BASLATICI), str(KURULU / "pixel_kedi.py")], cwd=str(KURULU))
    time.sleep(10)
    if not surecler(ESKI_BASLATICI):
        kal("Üstüne kurma", "eski sürümün kedisi açılmadı")
    t = time.time()
    c = subprocess.run([str(KURULUM), "/VERYSILENT", "/SUPPRESSMSGBOXES", "/NORESTART", "/SP-", "/TASKS=masaustu,acilis",
                        f"/LOG={KOK / 'build' / 'yukseltme.log'}"], timeout=600)
    kisayol = Path(os.environ["APPDATA"]) / "Microsoft" / "Windows" / "Start Menu" / "Programs" / "Pixel Kedi.lnk"
    hedef = kisayol_hedefi(kisayol) if kisayol.exists() else ""
    sorun = [ad for ad, var in (("kurulum programı hatasız bitti", c.returncode == 0),
                                ("eski kedi kapatıldı", not surecler(ESKI_BASLATICI)),
                                ("adı değiştirilmiş kopya silindi", not (KURULU / "runtime" / ESKI_BASLATICI).exists()),
                                ("sürüm yenilendi", surum(KURULU) != eski_surum),
                                ("kısayol pythonw.exe'yi açıyor", f"runtime\\{BASLATICI}|".lower() in hedef.lower()),
                                ("açılış kaydı pythonw.exe'yi açıyor", f"runtime\\{BASLATICI}".lower() in acilis_kaydi().lower())) if not var]
    if sorun:
        gunluk = KOK / "build" / "yukseltme.log"
        kal("Üstüne kurma", "sağlanmayan: " + ", ".join(sorun) + f"\nkısayol: {hedef}\n{acilis_kaydi()[-300:]}\n" +
            (gunluk.read_text("utf8", errors="replace")[-900:] if gunluk.exists() else ""))
    bildir("Üstüne kurma", f"{eski_surum} (PixelKedi.exe ile çalışan) kurulumun üstüne {surum(KURULU)} {time.time() - t:.0f} sn'de kuruldu: "
                           "açık eski kedi kapatıldı, adı değiştirilmiş kopya silindi, kısayol ve açılış kaydı pythonw.exe'ye döndü")
    ayar_yaz(guncelleme="kapali")
    calisiyor_mu(KURULU, "Üstüne kurma")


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
    kalan = [ad for ad, var in (("klasör", KURULU.exists()), ("Başlat menüsü kısayolu", kisayol.exists()),
                                ("açılış kaydı", bool(acilis_kaydi()))) if var]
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
    {"test": test, "paket": paket, "kurulum": kurulum, "guncelleme": guncelleme, "sor": sor, "cift": cift,
     "kaldir": kaldir, "yukseltme": yukseltme, "telas": telas, "engel": engel, "pencere": pencere}[sys.argv[1]]()
