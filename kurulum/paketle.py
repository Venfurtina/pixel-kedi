"""Kurulum programının içine girecek klasörü hazırlar: build/uygulama

    build/uygulama/
        (surum.json'da sayılan uygulama dosyaları ve surum.json)
        runtime/                gömülü Python ve PySide6: kullanıcının Python kurması gerekmez

Kedi, gömülü Python'un kendi programıyla (runtime\\pythonw.exe) açılır. Bu dosya Python Software Foundation
tarafından imzalıdır ve olduğu gibi bırakılır: adı değiştirilmez, kopyalanıp başka adla kullanılmaz.
(Adı değiştirilmiş imzalı bir program, antivirüslerin kılık değiştirme saydığı bir örüntüdür.)

Uygulama dosyaları ZIP ile kurulanla birebir aynıdır; kendiliğinden güncelleme (kedi/guncelle.py) onları
aynı biçimde yönetir. runtime klasörü surum.json'da sayılmaz, güncelleyici ona dokunmaz.

Windows'ta, GitHub'ın derleme makinesinde çalışır (.github/workflows/kurulum.yml):
    python kurulum/paketle.py
Gömülü Python python.org'dan, PySide6 PyPI'den indirilir; sürümü bu betiği çalıştıran Python'unkiyle aynıdır."""
import hashlib
import io
import json
import shutil
import subprocess
import sys
import urllib.request
import zipfile
from pathlib import Path

KOK = Path(__file__).resolve().parent.parent
HEDEF = KOK / "build" / "uygulama"
BASLATICI = "pythonw.exe"

# PySide6 paketinden atılanlar: uygulama yalnızca QtCore, QtGui ve QtWidgets kullanır. Bunlar olmadan
# kurulum programı yarı boyuta iner. (Liste gereğinden geniş tutulursa derleme makinesindeki deneme kalır.)
ATILAN = [
    "Qt6Qml*", "Qt6Quick*", "Qt6Pdf*", "Qt6Designer*", "Qt6Help*", "Qt6Sql*", "Qt6Test*", "Qt6Concurrent*",
    "Qt6OpenGL*", "Qt6Svg*", "Qt6PrintSupport*", "Qt6Xml*", "Qt6Labs*", "Qt6ShaderTools*", "Qt6UiTools*",
    "Qt6VirtualKeyboard*", "Qt6Bluetooth*", "Qt6Nfc*", "Qt6DBus*",
    "QtQml*", "QtQuick*", "QtPdf*", "QtDesigner*", "QtHelp*", "QtSql*", "QtTest*", "QtConcurrent*", "QtOpenGL*",
    "QtSvg*", "QtPrintSupport*", "QtXml*", "QtUiTools*", "QtDBus*", "QtAsyncio",
    "opengl32sw.dll", "*.exe", "qml", "translations", "resources", "typesystems", "glue", "include", "doc",
    "examples", "scripts", "metatypes", "modules", "lib",
    "plugins/sqldrivers", "plugins/qmltooling", "plugins/qmllint", "plugins/designer", "plugins/tls",
    "plugins/networkinformation", "plugins/generic", "plugins/platforminputcontexts", "plugins/iconengines",
    "plugins/platforms/qdirect2d*", "plugins/platforms/qminimal*", "plugins/platforms/qoffscreen*",
]


def bildir(baslik, metin, tur="notice"):
    """GitHub'ın derleme sayfasında (ve API'sinde) görünen not."""
    print(f"::{tur} title={baslik}::{metin}", flush=True)


def boyut(klasor):
    return sum(p.stat().st_size for p in Path(klasor).rglob("*") if p.is_file())


def uygulama_kopyala(kok, hedef):
    """surum.json'da sayılan dosyaları (ve surum.json'u) kopyalar; her birinin özetini doğrular."""
    kok, hedef = Path(kok), Path(hedef)
    bilgi = json.loads((kok / "surum.json").read_text("utf8"))
    for yol, ozet in bilgi["dosyalar"].items():
        veri = (kok / yol).read_bytes()
        if hashlib.sha256(veri).hexdigest() != ozet:
            raise SystemExit(f"surum.json tutmuyor: {yol} (python araclar/yayinla.py çalıştırılmalı)")
        (hedef / yol).parent.mkdir(parents=True, exist_ok=True)
        (hedef / yol).write_bytes(veri)
    shutil.copyfile(kok / "surum.json", hedef / "surum.json")
    return bilgi


def yol_dosyasi(runtime, surum):
    """Gömülü Python'un modül arama yolları: kendi kitaplığı, kurulan kitaplıklar ve uygulama klasörü.
    Bu dosya varken Python yalıtılmış çalışır: bilgisayardaki başka Python'lar ve ortam değişkenleri karışmaz."""
    ad = f"python{surum[0]}{surum[1]}"
    (Path(runtime) / f"{ad}._pth").write_text(f"{ad}.zip\n.\nLib\\site-packages\n..\n", "ascii", newline="\r\n")


def buda(pyside):
    """PySide6 klasöründen kullanılmayan parçaları atar; atılan bayt sayısını döndürür."""
    pyside = Path(pyside)
    once = boyut(pyside)
    for desen in ATILAN:
        for p in list(pyside.glob(desen)):
            if p.is_dir():
                shutil.rmtree(p, ignore_errors=True)
            elif p.exists():
                p.unlink()
    return once - boyut(pyside)


def python_indir(surum, runtime):
    """Gömülü (kurulum gerektirmeyen) Python'u python.org'dan indirip açar."""
    v = ".".join(str(x) for x in surum[:3])
    url = f"https://www.python.org/ftp/python/{v}/python-{v}-embed-amd64.zip"
    print("indiriliyor:", url, flush=True)
    with urllib.request.urlopen(url, timeout=120) as y:
        veri = y.read()
    with zipfile.ZipFile(io.BytesIO(veri)) as z:
        z.extractall(runtime)
    return len(veri)


def main():
    if sys.platform != "win32":
        raise SystemExit("Bu betik Windows'ta çalışır (kurulum programı Windows içindir).")
    shutil.rmtree(HEDEF, ignore_errors=True)
    runtime = HEDEF / "runtime"
    site = runtime / "Lib" / "site-packages"
    bilgi = uygulama_kopyala(KOK, HEDEF)
    surum = sys.version_info
    python_indir(surum, runtime)
    site.mkdir(parents=True)
    subprocess.check_call([sys.executable, "-m", "pip", "install", "--disable-pip-version-check", "--no-compile",
                           "--only-binary=:all:", "--target", str(site), "-r", str(KOK / "requirements.txt")])
    for artik in list(site.glob("*.dist-info")) + [site / "bin"]:       # (pip'in kayıtları ve komut satırı araçları gerekmez)
        shutil.rmtree(artik, ignore_errors=True)
    atilan = buda(site / "PySide6")
    yol_dosyasi(runtime, surum)
    if not (runtime / BASLATICI).is_file():
        raise SystemExit(f"gömülü Python'da {BASLATICI} yok")
    # Derlenmiş (.pyc) dosyalar kurulumla birlikte gelir: kedi çalışırken kendi klasörüne hiçbir şey yazmaz
    # (başlatıcı, kurulu kedide yenilerinin üretilmesini de kapatır). Derleyen Python ile gömülü Python aynı sürümdür.
    # Geçerlilikleri kaynağın özetine bağlıdır (dosya saatine değil): kurulum programı dosya saatlerini başka bir
    # saat dilimine göre yazsa da geçerli kalırlar.
    import compileall
    import py_compile
    kip = py_compile.PycInvalidationMode.CHECKED_HASH
    if not (compileall.compile_dir(str(HEDEF / "kedi"), quiet=1, invalidation_mode=kip)
            and compileall.compile_dir(str(site), quiet=1, invalidation_mode=kip)):
        raise SystemExit("uygulama dosyaları derlenemedi")
    bildir("Paket", f"Pixel Kedi {bilgi['surum']} · {len(bilgi['dosyalar']) + 1} uygulama dosyası · "
                    f"Python {surum[0]}.{surum[1]}.{surum[2]} · klasör {boyut(HEDEF) / 2 ** 20:.0f} MB "
                    f"(PySide6'dan {atilan / 2 ** 20:.0f} MB atıldı)")


if __name__ == "__main__":
    main()
