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
    python kurulum/dene.py davranis     antivirüs gözüyle: kurulu kedi çalışırken dışarıdan ne görünüyor (dosya, süreç, ağ)?
    python kurulum/dene.py kilit        ana döngü kilitlenirse kedi kendini yeniden başlatıyor mu (ve döngüye girmiyor mu)?
    python kurulum/dene.py uzun         pencereler taşınır, imleç gezer, tıklanır, sürüklenirken kedi dakikalarca hatasız mı?
    python kurulum/dene.py kaos         güncelleme rastgele bir anda zorla kapatılırsa kurulum tutarlı kalıyor mu?
    python kurulum/dene.py antivirus_ac derleme makinesindeki gerçek antivirüsü (Microsoft Defender) açar: gerçek zamanlı
                                        koruma ve davranış izleme, denemeler boyunca kediyi izler
    python kurulum/dene.py antivirus    Defender kurulum dosyasını ve kurulu klasörü tarar; denemeler sırasında bir şey
                                        yakaladıysa bildirir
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
    try:
        c = subprocess.run(["tasklist", "/FI", f"IMAGENAME eq {ad}", "/FO", "CSV", "/NH"], capture_output=True, text=True,
                           timeout=60)
    except subprocess.TimeoutExpired:
        return []
    return [int(m.group(1)) for m in re.finditer(r'"%s","(\d+)"' % re.escape(ad), c.stdout, re.I)]


def kapat():
    """Denemeler arasında temizlik (yalnızca derleme makinesinde: bütün kedi süreçlerini sonlandırır)."""
    for ad in (BASLATICI, ESKI_BASLATICI):
        try:
            subprocess.run(["taskkill", "/IM", ad, "/F"], capture_output=True, timeout=60)
        except subprocess.TimeoutExpired:
            pass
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


KANCALAR = ("deneme.py", "iz.py")       # deneme kancaları ve davranış izi: kullanıcıya giden kurulumda YOKTUR


def kancalari_kur(klasor):
    """Deneme kancalarını (kedi/deneme.py) ve davranış izini (kedi/iz.py) denenen klasöre kopyalar. Bu dosyalar
    kurulum paketine girmez; ortam değişkenleri onlar olmadan hiçbir şeyi değiştirmez."""
    import shutil
    for ad in KANCALAR:
        hedef = Path(klasor) / "kedi" / ad
        if not hedef.exists():
            shutil.copyfile(KOK / "kedi" / ad, hedef)


def kancalari_kaldir(klasor):
    for ad in KANCALAR:
        try:
            (Path(klasor) / "kedi" / ad).unlink()
        except OSError:
            pass


def ac(klasor, **ortam):
    """Kediyi açar. Deneme ortam değişkeni verilirse önce kancalar kopyalanır; verilmezse kaldırılır (kullanıcıdaki gibi)."""
    if any(k.startswith("PIXEL_KEDI_DENEME_") for k in ortam):
        kancalari_kur(klasor)
    else:
        kancalari_kaldir(klasor)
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
                                ("adı değiştirilmiş kopya yok", not (KURULU / "runtime" / ESKI_BASLATICI).exists()),
                                ("ZIP'ten çalıştırma dosyaları kurulmadı",
                                 not list(KURULU.glob("*.bat")) and not (KURULU / "baslat.sh").exists()),
                                ("konsollu python.exe kurulmadı", not (KURULU / "runtime" / "python.exe").exists()),
                                ("deneme kancaları kurulmadı", not any((KURULU / "kedi" / ad).exists() for ad in KANCALAR)),
                                ("derlenmiş dosyalar kurulumla geldi",
                                 len(list((KURULU / "kedi" / "__pycache__").glob("*.pyc"))) >= 15)) if not var]
    if eksik:
        kal("Kurulum denemesi", "kurulumdan sonra eksik: " + ", ".join(eksik) + f"\nkısayol: {hedef}\n{acilis_kaydi()[-300:]}")
    bildir("Kurulum denemesi", f"{KURULUM.stat().st_size / 2 ** 20:.1f} MB'lık kurulum programı {time.time() - t:.0f} sn'de kurdu: "
                               f"klasör, başlatıcı, kaldırıcı, Başlat menüsü ve masaüstü kısayolu, açılış kaydı yerinde · sürüm {surum(KURULU)}")
    ayar_yaz(guncelleme="kapali")
    calisiyor_mu(KURULU, "Kurulum denemesi")
    # Kullanıcıya giden kurulumda deneme kancaları yoktur: deneme ortam değişkenleri hiçbir şeyi değiştirmemeli.
    kapat()
    nabiz, iz = KOK / "build" / "nabiz.json", KOK / "build" / "iz.jsonl"
    for p in (nabiz, iz):
        if p.exists():
            p.unlink()
    for p in AYAR.glob("kedi*.log"):
        p.unlink()
    p = subprocess.Popen([str(KURULU / "runtime" / BASLATICI), str(KURULU / "pixel_kedi.py")], cwd=str(KURULU),
                         env=dict(os.environ, PIXEL_KEDI_DENEME_TAKIL="3", PIXEL_KEDI_DENEME_NABIZ=str(nabiz),
                                  PIXEL_KEDI_DENEME_IZ=str(iz)))
    time.sleep(18)
    kayit = "".join(q.read_text("utf8", errors="replace") for q in sorted(AYAR.glob("kedi*.log")))
    sorun = [ad for ad, var in (("kedi çalışıyor", p.poll() is None and len(surecler()) == 1),
                                ("takılma kancası etkisiz", "YANIT VERMİYOR" not in kayit and "KİLİTLENDİ" not in kayit),
                                ("nabız kancası etkisiz", not nabiz.exists()),
                                ("davranış izi yüklenmedi", not iz.exists())) if not var]
    kapat()
    if sorun:
        kal("Kurulum denemesi", "kullanıcıya giden kurulumda deneme kancaları etkin: " + ", ".join(sorun) + f"\n{kayit[-600:]}")
    bildir("Kurulum denemesi", "kullanıcıya giden kurulumda deneme kancaları yok: deneme ortam değişkenleri verildiği hâlde "
                               "kedi takılmadı, nabız ve iz dosyası yazılmadı")


def eski_surum_yap():
    """Kurulu kediyi, depodaki sürümden eski görünecek şekilde değiştirir. Ana dal dışındaki derlemelerde
    güncelleme kaynağı da o dal yapılır: böylece denenen, yayınlanmamış yeni kodun kendisidir."""
    import shutil
    # Önceki denemeden kalan güncelleme durumu temizlenir: geri alınıp "atla" diye işaretlenmiş sürüm, ertelenmiş
    # sürüm, yarım kalmış dosyalar. (Kalırsa sonraki deneme güncellemeyi hiç başlatmaz.)
    shutil.rmtree(KURULU / ".guncelleme", ignore_errors=True)
    asil = surum(KURULU)
    p = KURULU / "kedi" / "__init__.py"
    p.write_text(p.read_text("utf8").replace(f'SURUM = "{asil}"', 'SURUM = "0.0.1"'), "utf8")
    b = json.loads((KURULU / "surum.json").read_text("utf8"))
    b["surum"] = "0.0.1"
    (KURULU / "surum.json").write_text(json.dumps(b), "utf8")
    (KURULU / "benim_dosyam.txt").write_text("kullanıcının dosyası", "utf8")
    dal = os.environ.get("GITHUB_REF_NAME", "main")
    g = KURULU / "kedi" / "guncelle.py"
    yazi = g.read_text("utf8")
    yeni, sayi = re.subn(r'(SAHIP, DEPO, DAL = "Venfurtina", "pixel-kedi", )"[^"]*"', lambda m: m.group(1) + json.dumps(dal), yazi)
    if sayi != 1:
        kal("Güncelleme denemesi", "güncelleme adresi satırı bulunamadı")
    if yeni != yazi:                                      # (önceki bir deneme zaten çevirmiş olabilir)
        g.write_text(yeni, "utf8")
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
    ayar_yaz(guncelleme="otomatik", kendi_kur_onay=True)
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
    import shutil
    shutil.rmtree(KURULU / ".guncelleme" / "hazir", ignore_errors=True)       # (önceki denemeden kalmış olabilir)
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
                                ("hiçbir şey indirilip hazırlanmadı",
                                 not any((c / ad).exists() for ad in ("hazir", "islem.json", "deneme.json", "yedek"))),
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
    time.sleep(15)                                        # (bekçi 6 sn sonra kayda yazar; 20 sn'den önce yeniden açılır)
    t = time.time()
    b = ac(KURULU, PIXEL_KEDI_DENEME_NABIZ=str(KOK / "build" / "nabiz.json"))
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
    if "ANA DÖNGÜ YANIT VERMİYOR" not in kayit or "_yokla" not in kayit or "bekçi kapatıyor" not in kayit:
        kapat()
        kal("Çift açılış", f"takılan kedi kayda iz bırakmadı ya da kendisi çekilmedi:\n{kayit[-1500:]}")
    # kurulum programının kullandığı "--kapat": açık kediyi kapatır, yenisini açmaz
    t = time.time()
    k = subprocess.run([str(KURULU / "runtime" / BASLATICI), str(KURULU / "pixel_kedi.py"), "--kapat"], cwd=str(KURULU), timeout=40)
    kapanis = time.time() - t
    time.sleep(2)
    if k.returncode != 0 or b.poll() is None or surecler():
        durum = f"komut {k.returncode}, kedi {'açık' if b.poll() is None else 'kapandı'}, süreç {len(surecler())}"
        kapat()
        kal("Çift açılış", f"--kapat açık kediyi kapatmadı: {durum}")
    bildir("Çift açılış", f"ikinci kez açılan kedi eskisinin yerini aldı ({devir:.1f} sn); takılmış kedi, yenisi açılınca kendisi "
                          f"çekildi ({devir2:.1f} sn; zorla sonlandırma gerekmedi), takılma kayda geçti; tek kedi kaldı; --kapat açık kediyi "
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


def ps(komut, sure=300):
    """Bir PowerShell komutu çalıştırır; (çıkış kodu, çıktı) döndürür."""
    c = subprocess.run(["powershell", "-NoProfile", "-NonInteractive", "-Command", komut], capture_output=True, text=True,
                       encoding="utf8", errors="replace", timeout=sure)
    return c.returncode, (c.stdout + c.stderr).strip()


DEFENDER_DURUM = ("$s = Get-MpComputerStatus; \"$($s.AMServiceEnabled)|$($s.AntivirusEnabled)|$($s.RealTimeProtectionEnabled)|"
                  "$($s.BehaviorMonitorEnabled)|$($s.IoavProtectionEnabled)|$($s.AntivirusSignatureVersion)|"
                  "$($s.AntivirusSignatureLastUpdated.ToString('yyyy-MM-dd'))\"")


def antivirus_ac():
    """Derleme makinesinde gerçek bir antivirüs vardır (Microsoft Defender) ama kapalı gelir ve bütün diskler tarama
    dışıdır. Burada açılır: gerçek zamanlı koruma, davranış izleme, indirilen dosyaların taranması; tarama dışı
    bırakılmış yollar kaldırılır; imzalar güncellenir. Sonraki denemelerin hepsi (kurulum, kedinin çalışması, kendini
    güncellemesi, yeniden başlaması, takılan kedinin sonlandırılması) bu antivirüsün gözü önünde yapılır.
    Açılamazsa deneme kalmaz; durum not edilir (bkz. antivirus)."""
    adimlar = [
        "Set-MpPreference -DisableRealtimeMonitoring $false -DisableBehaviorMonitoring $false -DisableIOAVProtection $false "
        "-DisableScriptScanning $false -DisableArchiveScanning $false -DisableBlockAtFirstSeen $false -ErrorAction Stop",
        "$p = Get-MpPreference; foreach ($y in @($p.ExclusionPath)) { if ($y) { Remove-MpPreference -ExclusionPath $y } }; "
        "foreach ($y in @($p.ExclusionProcess)) { if ($y) { Remove-MpPreference -ExclusionProcess $y } }; "
        "foreach ($y in @($p.ExclusionExtension)) { if ($y) { Remove-MpPreference -ExclusionExtension $y } }",
        "Set-MpPreference -MAPSReporting Advanced -SubmitSamplesConsent NeverSend -CloudBlockLevel High -ErrorAction Stop",
        "Update-MpSignature -ErrorAction Stop",
    ]
    sonuc = []
    for komut in adimlar:
        try:
            kod, cikti = ps(komut, 600)
        except Exception as e:                            # (zaman aşımı gibi)
            kod, cikti = -1, repr(e)
        sonuc.append(f"{komut.split(' ')[0]}: {'tamam' if kod == 0 and not cikti else 'OLMADI ' + cikti[:160]}")
    durum, bekleme = "", time.time()
    while time.time() - bekleme < 150:                    # hizmetin açılması biraz sürer: hazır olana kadar beklenir
        kod, durum = ps(DEFENDER_DURUM)
        parca = durum.split("|")
        if kod == 0 and len(parca) >= 7 and parca[2] == "True" and parca[3] == "True":
            break
        time.sleep(5)
    if "True|True|True|True" not in durum:                # hâlâ kapalı: bir kez daha açmayı dene
        ps(adimlar[0], 300)
        time.sleep(10)
        kod, durum = ps(DEFENDER_DURUM)
    if durum.count("|") >= 6 and not durum.split("|")[5]:
        ps("Update-MpSignature", 600)
        kod, durum = ps(DEFENDER_DURUM)
    _, haric = ps("(Get-MpPreference).ExclusionPath -join ';'")
    if durum.count("|") < 6:
        durum = "?|?|?|?|?|?|?"
    (KOK / "build").mkdir(exist_ok=True)
    (KOK / "build" / "antivirus.json").write_text(json.dumps(dict(durum=durum, baslangic=time.time())), "utf8")
    parca = (durum.split("|") + ["?"] * 7)[:7]
    bildir("Antivirüs", f"Microsoft Defender açıldı: hizmet {parca[0]}, antivirüs {parca[1]}, gerçek zamanlı koruma {parca[2]}, "
                        f"davranış izleme {parca[3]}, indirilenlerin taranması {parca[4]}, imza {parca[5]} ({parca[6]}); tarama dışı "
                        f"yollar: {haric[:120] or 'yok'} · " + "; ".join(x[:90] for x in sonuc))


def antivirus():
    """Denemeler bitti: antivirüs (Microsoft Defender) ne gördü? Kurulum dosyası ve kurulu klasör ayrıca taranır.
    Defender programımızla ilgili bir tehdit bildirdiyse deneme KALIR (sürüm yayınlanmaz)."""
    kod, durum = ps(DEFENDER_DURUM)
    parca = (durum.split("|") + ["?"] * 7)[:7]
    acik = parca[1] == "True" and parca[2] == "True"
    try:
        bastan = json.loads((KOK / "build" / "antivirus.json").read_text("utf8"))["durum"].split("|")[2] == "True"
    except (OSError, ValueError, KeyError, IndexError):
        bastan = False
    mp = Path(os.environ.get("ProgramFiles", r"C:\Program Files")) / "Windows Defender" / "MpCmdRun.exe"
    taramalar = []
    for ad, hedef in (("kurulum dosyası", KURULUM), ("kurulu klasör", KURULU), ("paket", PAKET)):
        if not hedef.exists() or not mp.exists():
            taramalar.append(f"{ad}: taranamadı")
            continue
        c = subprocess.run([str(mp), "-Scan", "-ScanType", "3", "-File", str(hedef), "-DisableRemediation"],
                           capture_output=True, text=True, errors="replace", timeout=900)
        taramalar.append(f"{ad}: {'temiz' if c.returncode == 0 else 'TEHDİT (çıkış ' + str(c.returncode) + ') ' + c.stdout[-300:]}")
    _, yakalanan = ps("Get-MpThreatDetection | ForEach-Object { \"$($_.InitialDetectionTime.ToString('HH:mm:ss'))|$($_.ThreatID)|"
                      "$($_.ProcessName)|$($_.Resources -join ',')\" }")
    _, adlar = ps("Get-MpThreat | ForEach-Object { \"$($_.ThreatID)=$($_.ThreatName)\" }")
    bizimle = [y for y in yakalanan.splitlines() if re.search(r"pixel|kedi|pythonw|PixelKedi-Kurulum", y, re.I)]
    kotu = [t for t in taramalar if "TEHDİT" in t]
    ozet = (f"Microsoft Defender (gerçek zamanlı koruma {parca[2]}, davranış izleme {parca[3]}, imza {parca[5]}): "
            + "; ".join(taramalar) + f"; denemeler sırasında yakalanan: {len(yakalanan.splitlines())} "
            f"(programımızla ilgili {len(bizimle)})")
    if kotu or bizimle:
        kal("Antivirüs", ozet + f"\n{yakalanan[:1200]}\n{adlar[:600]}")
    bildir("Antivirüs", ozet + (" · koruma denemelerin başından beri açıktı" if acik and bastan else
                                 " · koruma denemeler sürerken açıldı" if acik else
                                 " · UYARI: gerçek zamanlı koruma açılamadı; yalnızca dosya taraması yapıldı"))


SYSMON_AYAR = """<Sysmon schemaversion="4.50">
  <EventFiltering>
    <ProcessCreate onmatch="include">
      <Image condition="contains">PixelKedi\\runtime</Image>
      <ParentImage condition="contains">PixelKedi\\runtime</ParentImage>
    </ProcessCreate>
    <NetworkConnect onmatch="include"><Image condition="contains">PixelKedi\\runtime</Image></NetworkConnect>
    <FileCreate onmatch="include"><Image condition="contains">PixelKedi\\runtime</Image></FileCreate>
    <RegistryEvent onmatch="include"><Image condition="contains">PixelKedi\\runtime</Image></RegistryEvent>
    <ProcessAccess onmatch="include"><SourceImage condition="contains">PixelKedi\\runtime</SourceImage></ProcessAccess>
    <ProcessTerminate onmatch="include"><Image condition="contains">PixelKedi\\runtime</Image></ProcessTerminate>
  </EventFiltering>
</Sysmon>
"""


def sysmon_kur():
    """İşletim sistemi düzeyinde izleyici (Microsoft Sysinternals Sysmon): süreç başlatma, ağ bağlantısı, dosya
    oluşturma, kayıt defteri ve başka süreçlere erişim olaylarını kaydeder. Bir antivirüsün davranış izleyicisinin
    gördüğüne en yakın şeydir; Python'un içinden görülemeyenleri (Qt'nin ve Win32'nin yaptıklarını) de görür.
    Kurulabildiyse True."""
    import urllib.request
    import zipfile
    klasor = KOK / "build" / "sysmon"
    try:
        klasor.mkdir(parents=True, exist_ok=True)
        if not (klasor / "Sysmon64.exe").exists():
            with urllib.request.urlopen("https://download.sysinternals.com/files/Sysmon.zip", timeout=120) as y:
                (klasor / "Sysmon.zip").write_bytes(y.read())
            with zipfile.ZipFile(klasor / "Sysmon.zip") as z:
                z.extractall(klasor)
        (klasor / "ayar.xml").write_text(SYSMON_AYAR, "utf8")
        subprocess.run([str(klasor / "Sysmon64.exe"), "-accepteula", "-u", "force"], capture_output=True, timeout=120)
        c = subprocess.run([str(klasor / "Sysmon64.exe"), "-accepteula", "-i", str(klasor / "ayar.xml")],
                           capture_output=True, text=True, errors="replace", timeout=180)
        return c.returncode == 0
    except Exception as e:
        bildir("Sistem izi", f"Sysmon kurulamadı: {e!r}")
        return False


def sysmon_olaylari(baslangic):
    """`baslangic` anından (time.time()) beri kedinin süreçleriyle ilgili Sysmon olayları: [(tür numarası, {alan: değer})]."""
    an = time.strftime("%Y-%m-%dT%H:%M:%S", time.localtime(baslangic))
    kod, cikti = ps("Get-WinEvent -FilterHashtable @{LogName='Microsoft-Windows-Sysmon/Operational'; StartTime=[datetime]'%s'} "
                    "-ErrorAction SilentlyContinue | ForEach-Object { \"#OLAY $($_.Id)`n$($_.Message)\" }" % an, 300)
    olaylar = []
    for parca in cikti.split("#OLAY ")[1:]:
        satirlar = parca.splitlines()
        alanlar = {}
        for satir in satirlar[1:]:
            if ": " in satir:
                k, v = satir.split(": ", 1)
                alanlar[k.strip()] = v.strip()
        try:
            olaylar.append((int(satirlar[0].strip()), alanlar))
        except ValueError:
            pass
    return olaylar


def sysmon_ozeti(olaylar):
    """Olayları bir antivirüsün soracağı sorulara göre özetler."""
    kurulu, ayar = str(KURULU).lower(), str(AYAR).lower()
    o = dict(cocuk=[], programa_dosya=[], ayara_dosya=[], baska_dosya=[], ag=[], kayit=[], erisim=[])
    for tur, a in olaylar:
        if tur == 1 and kurulu in a.get("ParentImage", "").lower():
            o["cocuk"].append(a.get("Image", "?") + " " + a.get("CommandLine", "")[:120])
        elif tur == 11:
            hedef = a.get("TargetFilename", "")
            kutu = "programa_dosya" if hedef.lower().startswith(kurulu) else "ayara_dosya" if hedef.lower().startswith(ayar) \
                else "baska_dosya"
            if hedef not in o[kutu]:
                o[kutu].append(hedef)
        elif tur == 3:
            hedef = f"{a.get('DestinationHostname') or a.get('DestinationIp')}:{a.get('DestinationPort')}"
            if hedef not in o["ag"]:
                o["ag"].append(hedef)
        elif tur in (12, 13, 14):
            hedef = f"{a.get('EventType', tur)} {a.get('TargetObject', '')}"
            if hedef not in o["kayit"]:
                o["kayit"].append(hedef)
        elif tur == 10:
            hedef = f"{Path(a.get('TargetImage', '?')).name} (izin {a.get('GrantedAccess')})"
            if hedef not in o["erisim"]:
                o["erisim"].append(hedef)
    return o


def iz_ozeti(iz_dosyasi):
    """Davranış izini (kedi/iz.py) okuyup özetler: programa / ayar klasörüne / başka yere yazılanlar, süreçler, ağ."""
    sys.path.insert(0, str(KOK))
    from kedi import iz
    return iz.ozet(iz.oku(iz_dosyasi), KURULU, AYAR, yoksay=[KOK / "build"])


def davranis():
    """Antivirüs gözüyle. Kurulu kedi varsayılan kipte ("önce sor") açılır; yeni bir sürüm vardır, pencere çıkar,
    "İndir" denir. O sırada programın dışarıdan görünen her davranışı kaydedilir (kedi/iz.py) ve kurallara bakılır:
    kendi klasörüne hiçbir şey yazmaz, hiçbir süreç başlatmaz, kayıt defterine yazmaz, yalnızca sürüm bilgisi için
    tek bir adrese bağlanır, ayar klasörü dışında dosya yazmaz."""
    import shutil
    kapat()
    eski_surum_yap()
    ayar_yaz(guncelleme="sor")
    shutil.rmtree(KURULU / ".guncelleme", ignore_errors=True)
    iz, adres, nabiz = (KOK / "build" / ad for ad in ("iz.jsonl", "adres.txt", "nabiz.json"))
    for p in (iz, adres, nabiz):
        if p.exists():
            p.unlink()
    sysmon = sysmon_kur()
    t0 = time.time()
    ac(KURULU, PIXEL_KEDI_DENEME_IZ=str(iz), PIXEL_KEDI_DENEME_YANIT="kur", PIXEL_KEDI_DENEME_ADRES=str(adres),
       PIXEL_KEDI_DENEME_NABIZ=str(nabiz))
    time.sleep(45)
    canli = len(surecler()) == 1
    kapat()
    o = iz_ozeti(iz)
    if sysmon:                                            # işletim sistemi düzeyinde aynı sorular
        time.sleep(3)
        so = sysmon_ozeti(sysmon_olaylari(t0))
        sorun = [ad for ad, var in (("(Sysmon) kedi başka süreç başlatmadı", not so["cocuk"]),
                                    ("(Sysmon) program klasöründe dosya oluşturulmadı", not so["programa_dosya"]),
                                    ("(Sysmon) yalnızca 443 numaralı kapıya bağlanıldı",
                                     all(h.endswith(":443") for h in so["ag"]) and len(so["ag"]) <= 3)) if not var]
        if sorun:
            kal("Sistem izi", "sağlanmayan: " + ", ".join(sorun) + f"\n{json.dumps(so, ensure_ascii=False)[:1800]}")
        bildir("Sistem izi", f"Sysmon (işletim sistemi düzeyinde izleyici), kurulu kedi varsayılan kipte 45 sn: başlattığı süreç 0, "
                             f"program klasöründe oluşturduğu dosya 0, ağ {so['ag']}, ayar klasöründe {len(so['ayara_dosya'])} dosya, "
                             f"başka yerde {len(so['baska_dosya'])} dosya {[Path(y).name for y in so['baska_dosya']][:6]}, kayıt defteri "
                             f"olayı {len(so['kayit'])} {so['kayit'][:4]}, başka süreçlere erişim {so['erisim'][:6]}")
    beklenen_adres = "https://github.com/Venfurtina/pixel-kedi/releases/latest/download/PixelKedi-Kurulum.exe"
    sorun = [ad for ad, var in (("kedi çalıştı", canli and iz.exists()),
                                ("program klasörüne hiçbir şey yazılmadı", not o["programa_yazilan"]),
                                ("hiçbir süreç başlatılmadı", not o["surec"]),
                                ("kayıt defterine yazılmadı", not o["kayit"]),
                                ("yalnızca sürüm bilgisinin adresine bağlanıldı",
                                 {h for h in o["ag"] if not re.fullmatch(r"[0-9a-fA-F.:]+", h)} == {"raw.githubusercontent.com"}
                                 and len(o["ag"]) <= 3),
                                ("ayar klasörü dışında dosya yazılmadı", not o["baska_yere_yazilan"]),
                                ("tarayıcıda yalnızca kurulum programının adresi açıldı", o["adres"] == [beklenen_adres]),
                                ("program klasöründe çalışma klasörü oluşmadı", not (KURULU / ".guncelleme").exists()),
                                ("program klasöründe derlenmiş dosya üretilmedi",
                                 not [p for p in KURULU.rglob("*.pyc") if p.stat().st_mtime > time.time() - 120])) if not var]
    if sorun:
        kal("Davranış izi", "sağlanmayan: " + ", ".join(sorun) + f"\n{json.dumps(o, ensure_ascii=False)[:1800]}")
    bildir("Davranış izi", f"kurulu kedi (önce sor, yeni sürüm var, İndir dendi) 45 sn izlendi: program klasörüne yazılan 0, "
                           f"başlatılan süreç 0, kayıt defteri yazımı 0, bağlanılan adres {o['ag']}, ayar klasörüne yazılan "
                           f"{len(o['ayara_yazilan'])} dosya ({', '.join(sorted(Path(y).name for y in o['ayara_yazilan']))}), "
                           "tarayıcıda açılan: kurulum programının adresi")
    # karşılaştırma için: "kendiliğinden kur" kipi (bilerek seçilir) dışarıdan nasıl görünüyor? (kural yok, yalnızca not)
    ayar_yaz(guncelleme="otomatik", kendi_kur_onay=True)
    iz.unlink()
    t = time.time()
    ilk = ac(KURULU, PIXEL_KEDI_DENEME_IZ=str(iz))
    guncellenmesini_bekle("Davranış izi", ilk, t)
    kapat()
    o = iz_ozeti(iz)
    ek = ""
    if sysmon:
        time.sleep(3)
        so = sysmon_ozeti(sysmon_olaylari(t))
        ek = (f" · Sysmon: başlattığı süreç {len(so['cocuk'])}, program klasöründe oluşturduğu dosya {len(so['programa_dosya'])}, "
              f"ağ {so['ag']}")
        subprocess.run([str(KOK / "build" / "sysmon" / "Sysmon64.exe"), "-accepteula", "-u", "force"], capture_output=True, timeout=120)
    bildir("Davranış izi", f"karşılaştırma, kendiliğinden kur kipi (bilerek seçilir): program klasörüne yazılan "
                           f"{len(o['programa_yazilan'])} yol, başlatılan süreç {len(o['surec'])}, bağlanılan adresler {o['ag']}{ek}")


def kilit():
    """Ana döngü kilitlenir (hiç adım atmaz). Bekçi bunu fark edip yerine yeni bir kedi başlatmalı; yenisi de
    kilitlenirse bir daha başlatılmamalı (yeniden başlatma döngüsüne girmemeli)."""
    kapat()
    ayar_yaz(guncelleme="kapali")
    for p in AYAR.glob("kedi*.log"):
        p.unlink()
    t = time.time()
    a = ac(KURULU, PIXEL_KEDI_DENEME_TAKIL="5")           # 5 sn sonra kilitlenir (yenisi de aynı değişkeni alır)
    while time.time() - t < 75 and a.poll() is None:
        time.sleep(.5)
    devir = time.time() - t
    kayit = lambda: "".join(p.read_text("utf8", errors="replace") for p in sorted(AYAR.glob("kedi*.log")))   # noqa: E731
    yeni = surecler()
    if a.poll() is None or len(yeni) != 1 or "ANA DÖNGÜ KİLİTLENDİ" not in kayit():
        durum = f"kilitlenen {'hâlâ açık' if a.poll() is None else 'kapandı'}, süreç {len(yeni)}"
        kapat()
        kal("Kilitlenme", f"kilitlenen kedinin yerine yenisi gelmedi: {durum}\n{kayit()[-1500:]}")
    time.sleep(45)                                        # yenisi de kilitlendi: bu kez yeniden başlatılmamalı
    son = surecler()
    if son != yeni or "yakın zamanda zaten" not in kayit():
        kapat()
        kal("Kilitlenme", f"yeniden başlatma sınırı çalışmadı: önce {yeni}, sonra {son}\n{kayit()[-1500:]}")
    bildir("Kilitlenme", f"kilitlenen kedinin yerine {devir:.0f} sn içinde yenisi başlatıldı ve eskisi kapatıldı; yenisi de "
                         "kilitlenince bir daha başlatılmadı (döngüye girmedi); kilitlenme kayda geçti")
    kapat()


def _pencere_bul(baslik):
    import ctypes
    u = ctypes.WinDLL("user32", use_last_error=True)
    u.FindWindowW.restype = ctypes.c_void_p
    u.FindWindowW.argtypes = [ctypes.c_wchar_p, ctypes.c_wchar_p]
    return u.FindWindowW(None, baslik)


def uzun():
    """Uzun deneme: iki gerçek pencere açılır; kedi bütün eşyalar, ikinci kedi ve iki konukla çalışırken 100 saniye
    boyunca imleç gezer, tıklanır, sürüklenir, pencereler taşınır, küçültülüp geri getirilir. Ana döngü bir kez bile
    hata vermemeli, hiç durmamalı."""
    import ctypes
    import random
    from ctypes import wintypes
    kapat()
    esyalar = dict(agac=True, kutu=True, otomat=True, oto_kum=True, cimen=True, yastik=True, hali=True, koltuk=True, somine=True)
    ayar_yaz(guncelleme="kapali", kedi2=True, ses=False, xp=5000, ad="Pamuk", ad2="Minnoş", **esyalar)
    for p in AYAR.glob("kedi*.log"):
        p.unlink()
    nabiz = KOK / "build" / "nabiz.json"
    if nabiz.exists():
        nabiz.unlink()
    u = ctypes.WinDLL("user32", use_last_error=True)
    u.MoveWindow.argtypes = [ctypes.c_void_p, ctypes.c_int, ctypes.c_int, ctypes.c_int, ctypes.c_int, wintypes.BOOL]
    u.ShowWindow.argtypes = [ctypes.c_void_p, ctypes.c_int]
    en, boy = u.GetSystemMetrics(0), u.GetSystemMetrics(1)
    basliklar = ["Pixel Kedi deneme penceresi A", "Pixel Kedi deneme penceresi B"]
    acik = [subprocess.Popen(["powershell", "-NoProfile", "-Command",
                              PENCERE_KOMUTU.replace("Pixel Kedi deneme penceresi", b).replace("$f.Left = 180", f"$f.Left = {180 + 420 * i}")])
            for i, b in enumerate(basliklar)]
    r = random.Random(11)
    try:
        time.sleep(7)
        kancalari_kur(KURULU)
        p = subprocess.Popen([str(KURULU / "runtime" / BASLATICI), str(KURULU / "pixel_kedi.py"), "--deneme", "--konuk=2"],
                             cwd=str(KURULU), env=dict(os.environ, PIXEL_KEDI_DENEME_NABIZ=str(nabiz), PIXEL_KEDI_DENEME_PENCERE="1"))
        ornekler, islem, t, son_okuma = [], 0, time.time(), 0.
        while time.time() - t < 100:
            secim = r.random()
            islem += 1
            if secim < .55:                               # imleç gezinir
                u.SetCursorPos(r.randint(0, en - 1), r.choice([r.randint(0, boy - 1), r.randint(boy - 220, boy - 60)]))
            elif secim < .72:                             # tut, sürükle, bırak (kediyi ya da eşyayı yakalarsa taşır)
                u.SetCursorPos(r.randint(60, en - 60), r.randint(boy - 200, boy - 70))
                u.mouse_event(0x0002, 0, 0, 0, 0)
                for _ in range(r.randint(2, 5)):
                    u.SetCursorPos(r.randint(60, en - 60), r.randint(120, boy - 70))
                    time.sleep(.08)
                u.mouse_event(0x0004, 0, 0, 0, 0)
            elif secim < .80:                             # tık
                u.SetCursorPos(r.randint(60, en - 60), r.randint(boy - 200, boy - 70))
                u.mouse_event(0x0002, 0, 0, 0, 0)
                u.mouse_event(0x0004, 0, 0, 0, 0)
            elif secim < .93:                             # bir pencere taşınır / boyutlanır
                h = _pencere_bul(r.choice(basliklar))
                if h:
                    u.MoveWindow(h, r.randint(0, max(1, en - 560)), r.randint(90, max(91, boy - 420)),
                                 r.randint(260, 560), r.randint(160, 300), True)
            else:                                         # bir pencere küçültülür / geri getirilir
                h = _pencere_bul(r.choice(basliklar))
                if h:
                    u.ShowWindow(h, 6 if r.random() < .5 else 9)
            time.sleep(r.uniform(.05, .4))
            if time.time() - son_okuma > .5:
                son_okuma = time.time()
                try:
                    ornekler.append((time.time() - t, json.loads(nabiz.read_text("utf8"))))
                except (OSError, ValueError):
                    pass
        for b in basliklar:
            h = _pencere_bul(b)
            if h:
                u.ShowWindow(h, 9)
        kayit = "".join(f"--- {q.name}\n" + q.read_text("utf8", errors="replace") for q in sorted(AYAR.glob("kedi*.log")))
        sayaclar = [n["sayac"] for _, n in ornekler]
        bosluk = max((b[0] - a[0] for a, b in zip(ornekler, ornekler[1:]) if b[1]["sayac"] == a[1]["sayac"]), default=0.)
        durgun = max((sum(1 for _ in g) for deger, g in __import__("itertools").groupby(sayaclar)), default=0)
        sorun = [ad for ad, var in (("kedi çalışıyor", p.poll() is None and len(surecler()) == 1),
                                    ("ana döngü baştan sona ilerledi", len(sayaclar) > 60 and sayaclar[-1] - sayaclar[0] > 120),
                                    ("ana döngü hiç durmadı", durgun <= 6),
                                    ("ana döngü hiç hata vermedi", all(n.get("hata") == 0 for _, n in ornekler)),
                                    ("kedi pencerelerin üstüne çıktı", sum(1 for _, n in ornekler if n.get("pencerede")) >= 5),
                                    ("kayıtta hata yok", "hata (art arda" not in kayit and "Traceback" not in kayit
                                     and "YANIT VERMİYOR" not in kayit)) if not var]
        if sorun:
            kal("Uzun deneme", "sağlanmayan: " + ", ".join(sorun) + f"\nsayaç {sayaclar[:3]} … {sayaclar[-3:]}, en uzun duraklama "
                f"{durgun} örnek ({bosluk:.1f} sn)\n{kayit[-1800:]}")
        bildir("Uzun deneme", f"100 sn, {islem} işlem (imleç, tık, sürükleme, pencere taşıma / küçültme), bütün eşyalar + 4 kedi: "
                              f"ana döngü {sayaclar[0]} -> {sayaclar[-1]}, hata 0, pencere üstünde "
                              f"{sum(1 for _, n in ornekler if n.get('pencerede'))} örnek")
    finally:
        kapat()
        for q in acik:
            q.kill()


def _agac_ozeti():
    """Kurulu kedinin uygulama dosyalarının özetleri (runtime, kullanıcı dosyaları ve çalışma klasörü dışında)."""
    import hashlib
    sonuc = {}
    for p in KURULU.rglob("*"):
        g = p.relative_to(KURULU).as_posix()
        if p.is_file() and not g.startswith(("runtime/", ".guncelleme/", "unins")) and "__pycache__" not in g \
                and g != "benim_dosyam.txt" and g not in ("kedi/deneme.py", "kedi/iz.py"):
            sonuc[g] = hashlib.sha256(p.read_bytes()).hexdigest()
    return sonuc


def kaos():
    """"Kendiliğinden kur" kipinde güncelleme sürerken kedi zorla kapatılır (elektrik kesintisi, antivirüsün süreci
    sonlandırması). Sonraki açılışta kurulum TUTARLI olmalı: ya hiç değişmemiş (eski sürüm) ya da tümüyle yenilenmiş;
    asla karışık değil. Kedi de açılıp sorunsuz çalışmalı. Kapatma, güncellemenin her aşamasına bilerek denk getirilir:
    dosyalar hazırlanırken, yerine konurken ve kurulduktan hemen sonra (yeni sürüm kendini onaylamadan)."""
    import random
    r = random.Random(5)
    sonuclar = []
    for tur, asama in enumerate(("hazırlanırken", "yerine konurken", "yerine konurken", "yerine konurken", "kurulduktan sonra")):
        kapat()
        eski_surum_yap()
        ayar_yaz(guncelleme="otomatik", kendi_kur_onay=True)
        for p in AYAR.glob("kedi*.log"):
            p.unlink()
        once = _agac_ozeti()
        c = KURULU / ".guncelleme"
        t = time.time()
        ac(KURULU, PIXEL_KEDI_DENEME_YAVAS="1")           # dosyalar yerine konmadan önce (kilit tutulurken) 1 sn bekler
        if asama == "hazırlanırken":
            while time.time() - t < 120 and not (c / "hazir").exists():
                time.sleep(.05)
            time.sleep(r.uniform(0., 2.5))
        elif asama == "yerine konurken":
            while time.time() - t < 120 and not ((c / "kilit").exists() and kilit_tutuluyor(c / "kilit")):
                time.sleep(.03)
            time.sleep(1. + r.uniform(0., .9))            # 1 sn'lik beklemeden hemen sonra: dosyalar değişirken
        else:
            while time.time() - t < 120 and not (c / "deneme.json").exists():
                time.sleep(.05)
            time.sleep(r.uniform(0., 2.5))                # kuruldu; yeni sürüm açılıyor ama henüz kendini onaylamadı
        basladi = (c / "hazir").exists() or (c / "islem.json").exists() or (c / "deneme.json").exists()
        calisma = sorted(q.name for q in c.iterdir()) if c.exists() else []
        kapat()                                           # zorla sonlandır
        ayar_yaz(guncelleme="kapali")                     # (sonraki açılış yeniden güncellemeye kalkmasın: durum sabit kalsın)
        nabiz = KOK / "build" / "nabiz.json"
        if nabiz.exists():
            nabiz.unlink()
        p = ac(KURULU, PIXEL_KEDI_DENEME_NABIZ=str(nabiz))
        time.sleep(22)
        sonra = _agac_ozeti()
        try:
            bilgi = json.loads((KURULU / "surum.json").read_text("utf8"))
            n = json.loads(nabiz.read_text("utf8"))
        except (OSError, ValueError) as e:
            bilgi, n = {"dosyalar": {}, "surum": "?"}, {"sayac": 0, "hata": str(e)}
        yeni_tam = all(sonra.get(y) == o for y, o in bilgi.get("dosyalar", {}).items()) and bilgi.get("surum") != "0.0.1"
        eski_tam = sonra == once
        kayit = "".join(q.read_text("utf8", errors="replace") for q in sorted(AYAR.glob("kedi*.log")))
        durum = "yeni sürüm (tümüyle)" if yeni_tam else "eski sürüm (hiç değişmemiş)" if eski_tam else "KARIŞIK"
        atlandi = " ve o sürüm atlandı" if (c / "atla.json").exists() else ""
        sonuclar.append(f"{tur + 1} ({asama}; o an çalışma klasöründe {', '.join(calisma) or 'hiçbir şey'}): {durum}{atlandi}")
        if not basladi or not (yeni_tam or eski_tam) or p.poll() is not None or len(surecler()) != 1 or n.get("sayac", 0) < 10 \
                or n.get("hata") != 0 or "hata (art arda" in kayit or "Traceback" in kayit \
                or (c / "islem.json").exists() or (c / "deneme.json").exists():
            farkli = sorted(y for y in set(once) | set(sonra) if once.get(y) != sonra.get(y))[:12]
            kapat()
            kal("Rastgele kapatma", f"{tur + 1}. turda ({asama}) kurulum tutarsız ya da kedi açılmadı: {durum}, güncelleme başladı mı: "
                f"{basladi}, süreç {len(surecler())}, nabız {n}, değişen dosyalar {farkli}\n{kayit[-1500:]}")
        if (KURULU / "benim_dosyam.txt").read_text("utf8") != "kullanıcının dosyası":
            kal("Rastgele kapatma", "kullanıcının dosyası bozuldu")
    bildir("Rastgele kapatma", "güncelleme 5 kez, her aşamasında zorla kapatıldı; her seferinde sonraki açılışta kurulum tutarlıydı "
                               "ve kedi sorunsuz çalıştı · " + " · ".join(sonuclar))
    kapat()


def engel():
    """Güncelleme indirilir ama dosyalar yerine konamaz (dosyaları değiştirtmeyen antivirüs taklidi). Kedi şimdiki
    sürümle bir kez geri gelmeli; sonra kendiliğinden yeniden denememeli (sürekli kaybolup gelmemeli)."""
    kapat()
    dal = eski_surum_yap()
    ayar_yaz(guncelleme="otomatik", kendi_kur_onay=True)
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
    ayar_yaz(guncelleme="otomatik", kendi_kur_onay=True)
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
    # Eski sürüm kendini güncellerken yarıda kalmış gibi: çalışma klasöründe işlem kaydı ve eski dosyaların yedeği var.
    # (Yeni kurulum bunu temizlemezse ilk açılışta yedekteki eski dosyalar yeni kurulumun üstüne geri konurdu.)
    c_ = KURULU / ".guncelleme"
    (c_ / "yedek" / "kedi").mkdir(parents=True)
    (c_ / "yedek" / "kedi" / "__init__.py").write_text('SURUM = "0.0.9"\n', "utf8")
    (c_ / "yedek" / "surum.json").write_text(json.dumps({"surum": "0.0.9", "dosyalar": {}}), "utf8")
    (c_ / "islem.json").write_text(json.dumps(dict(onceki="0.0.9", yeni=eski_surum, yedek=["kedi/__init__.py", "surum.json"],
                                                   eklenen=["kedi/uygulama.py"])), "utf8")
    (KURULU / "kedi" / "eski_modul.py").write_text("# artık olmayan bir modül\n", "utf8")
    t = time.time()
    c = subprocess.run([str(KURULUM), "/VERYSILENT", "/SUPPRESSMSGBOXES", "/NORESTART", "/SP-", "/TASKS=masaustu,acilis",
                        f"/LOG={KOK / 'build' / 'yukseltme.log'}"], timeout=600)
    kisayol = Path(os.environ["APPDATA"]) / "Microsoft" / "Windows" / "Start Menu" / "Programs" / "Pixel Kedi.lnk"
    hedef = kisayol_hedefi(kisayol) if kisayol.exists() else ""
    sorun = [ad for ad, var in (("kurulum programı hatasız bitti", c.returncode == 0),
                                ("eski kedi kapatıldı", not surecler(ESKI_BASLATICI)),
                                ("adı değiştirilmiş kopya silindi", not (KURULU / "runtime" / ESKI_BASLATICI).exists()),
                                ("sürüm yenilendi", surum(KURULU) != eski_surum),
                                ("eski güncellemenin çalışma klasörü silindi", not c_.exists()),
                                ("artık olmayan modül silindi", not (KURULU / "kedi" / "eski_modul.py").exists()),
                                ("ZIP'ten çalıştırma dosyaları silindi", not list(KURULU.glob("*.bat"))),
                                ("kısayol pythonw.exe'yi açıyor", f"runtime\\{BASLATICI}|".lower() in hedef.lower()),
                                ("açılış kaydı pythonw.exe'yi açıyor", f"runtime\\{BASLATICI}".lower() in acilis_kaydi().lower())) if not var]
    if sorun:
        gunluk = KOK / "build" / "yukseltme.log"
        kal("Üstüne kurma", "sağlanmayan: " + ", ".join(sorun) + f"\nkısayol: {hedef}\n{acilis_kaydi()[-300:]}\n" +
            (gunluk.read_text("utf8", errors="replace")[-900:] if gunluk.exists() else ""))
    yeni_surum = surum(KURULU)
    bildir("Üstüne kurma", f"{eski_surum} (PixelKedi.exe ile çalışan) kurulumun üstüne {yeni_surum} {time.time() - t:.0f} sn'de kuruldu: "
                           "açık eski kedi kapatıldı, adı değiştirilmiş kopya, yarım kalmış eski güncellemenin çalışma klasörü ve "
                           "artık olmayan modül silindi, kısayol ve açılış kaydı pythonw.exe'ye döndü")
    ayar_yaz(guncelleme="kapali")
    calisiyor_mu(KURULU, "Üstüne kurma")
    if surum(KURULU) != yeni_surum or not (KURULU / "kedi" / "uygulama.py").exists() or (KURULU / ".guncelleme").exists():
        kal("Üstüne kurma", f"ilk açılıştan sonra kurulum değişti: sürüm {surum(KURULU)}, "
                            f".guncelleme {'var' if (KURULU / '.guncelleme').exists() else 'yok'}")


UYGULAMANIN = ("kedi", "assets", "runtime", ".guncelleme", "__pycache__", "pixel_kedi.py", "surum.json", "requirements.txt",
               "baslat.bat", "baslat.sh", "exe_yap.bat", "deneme_modu.bat", "hata_goster.bat", "unins000.exe", "unins000.dat")


def kaldir():
    """Kaldırma: uygulamanın kendi dosyaları, kısayolları ve açılış kaydı gider. Klasöre kullanıcının koyduğu bir
    dosya varsa ona dokunulmaz (klasör de o durumda kalır); ayarlar ve XP ayrı klasörde durur."""
    kapat()
    kaldirici = KURULU / "unins000.exe"
    if not kaldirici.exists():
        kal("Kaldırma denemesi", "kaldırıcı yok")
    benim = KURULU / "benim_dosyam.txt"
    benim.write_text("kullanıcının dosyası", "utf8")      # kullanıcının klasöre koyduğu bir dosya
    (KURULU / ".guncelleme").mkdir(exist_ok=True)         # güncelleyicinin (kurulum kaydında olmayan) çalışma klasörü
    (KURULU / ".guncelleme" / "kilit").write_text("", "utf8")
    subprocess.run([str(kaldirici), "/VERYSILENT", "/SUPPRESSMSGBOXES", "/NORESTART"], timeout=300)
    for _ in range(30):                                   # (kaldırıcı kendini geçici klasöre kopyalayıp oradan sürer)
        if not any((KURULU / ad).exists() for ad in UYGULAMANIN):
            break
        time.sleep(1)
    kisayol = Path(os.environ["APPDATA"]) / "Microsoft" / "Windows" / "Start Menu" / "Programs" / "Pixel Kedi.lnk"
    kalanlar = sorted(x.name for x in KURULU.iterdir()) if KURULU.exists() else []
    sorun = [ad for ad, var in (("uygulamanın dosyaları silindi", not [x for x in kalanlar if x in UYGULAMANIN]),
                                ("klasörde yalnızca kullanıcının dosyası kaldı", kalanlar == ["benim_dosyam.txt"]),
                                ("kullanıcının dosyasına dokunulmadı", benim.exists() and benim.read_text("utf8") == "kullanıcının dosyası"),
                                ("Başlat menüsü kısayolu silindi", not kisayol.exists()),
                                ("açılış kaydı silindi", not acilis_kaydi())) if not var]
    if sorun:
        kal("Kaldırma denemesi", "sağlanmayan: " + ", ".join(sorun) + f" (klasörde kalan: {kalanlar[:10]})")
    benim.unlink()
    try:
        KURULU.rmdir()
    except OSError:
        pass
    bildir("Kaldırma denemesi", "uygulamanın dosyaları, çalışma klasörü, kısayollar ve açılış kaydı silindi; klasöre "
                                f"kullanıcının koyduğu dosyaya dokunulmadı; ayarlar yerinde: {(AYAR / 'ayar.json').exists()}")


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


SURE_SINIRI = {"test": 900, "paket": 900, "yukseltme": 720, "uzun": 420, "kaos": 840, "antivirus": 1200, "antivirus_ac": 900,
               "davranis": 440, "telas": 400, "guncelleme": 400, "kurulum": 400}       # ötekiler: 300 sn


def bekci(ad, sure):
    """Deneme `sure` saniyede bitmezse: o an hangi satırda beklediğini, çalışan kedileri ve kedinin kaydının sonunu
    bildirir, sonra denemeyi bitirir. (Takılan bir deneme, derlemenin geri kalanını ve nedenini görmemizi engellemesin.)"""
    import threading
    import traceback

    def bitir():
        ana = threading.main_thread().ident
        yigin = "".join(traceback.format_stack(sys._current_frames().get(ana))[-8:]) if ana in sys._current_frames() else "?"
        try:
            kayit = "".join(f"--- {p.name}\n" + p.read_text("utf8", errors="replace")[-700:] for p in sorted(AYAR.glob("kedi*.log")))
        except OSError as e:
            kayit = repr(e)
        try:
            c = subprocess.run(["tasklist", "/FO", "CSV", "/NH"], capture_output=True, text=True, timeout=30)
            surec = [x.split('","')[0].strip('"') + ":" + x.split('","')[1] for x in c.stdout.splitlines()
                     if re.search(r"python|taskkill|tasklist|powershell|Sysmon|MpCmd|MsMpEng", x, re.I)]
        except Exception as e:
            surec = [repr(e)]
        bildir(f"Deneme takıldı: {ad}", f"{sure} sn içinde bitmedi. Beklediği yer:\n{yigin}\nsüreçler: {surec}\n{kayit}", "error")
        os._exit(9)

    z = threading.Timer(sure, bitir)
    z.daemon = True
    z.start()


if __name__ == "__main__":
    bekci(sys.argv[1], SURE_SINIRI.get(sys.argv[1], 300))
    {"test": test, "paket": paket, "kurulum": kurulum, "guncelleme": guncelleme, "sor": sor, "cift": cift,
     "kaldir": kaldir, "yukseltme": yukseltme, "telas": telas, "engel": engel, "pencere": pencere, "davranis": davranis, "kilit": kilit, "uzun": uzun,
     "kaos": kaos, "antivirus_ac": antivirus_ac, "antivirus": antivirus}[sys.argv[1]]()
