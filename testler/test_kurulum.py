"""Kurulum programı: paketleme betiğinin Windows gerektirmeyen parçaları, sihirbaz betiği, derleme iş akışı."""
import json
import sys
from pathlib import Path

import pytest

from kedi import acilis

KOK = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(KOK / "kurulum"))
import paketle  # noqa: E402


def test_uygulama_dosyalari_kopyalanir(tmp_path):
    bilgi = paketle.uygulama_kopyala(KOK, tmp_path / "uygulama")
    kopya = {p.relative_to(tmp_path / "uygulama").as_posix() for p in (tmp_path / "uygulama").rglob("*") if p.is_file()}
    assert kopya == set(bilgi["dosyalar"]) | {"surum.json"}      # yalnızca güncelleyicinin yönettiği dosyalar
    assert (tmp_path / "uygulama" / "baslat.bat").read_bytes() == (KOK / "baslat.bat").read_bytes()
    # geliştirme dosyaları depoda durur ama kullanıcıya dağıtılmaz
    assert (KOK / ".github" / "workflows" / "kurulum.yml").exists() and (KOK / "kurulum" / "PixelKedi.iss").exists()
    assert not any(y.startswith((".github/", "kurulum/", "runtime/", "docs/", "araclar/", "testler/", "README"))
                   for y in bilgi["dosyalar"])
    # kurulan dosyaların hiçbirinde deponun sahibinin adı görünmez; tek istisna güncelleme adresidir
    geciyor = sorted(y for y in bilgi["dosyalar"] if b"venfurtina" in (KOK / y).read_bytes().lower())
    assert geciyor == ["kedi/guncelle.py"], geciyor
    # surum.json bozuksa paketleme durur
    bozuk = tmp_path / "bozuk"
    (bozuk / "kedi").mkdir(parents=True)
    (bozuk / "kedi" / "x.py").write_text("degisti", "utf8")
    (bozuk / "surum.json").write_text(json.dumps(dict(surum="1.0", dosyalar={"kedi/x.py": "0" * 64})), "utf8")
    with pytest.raises(SystemExit):
        paketle.uygulama_kopyala(bozuk, tmp_path / "hedef2")


def test_gomulu_python_yollari(tmp_path):
    paketle.yol_dosyasi(tmp_path, (3, 13, 9))
    assert (tmp_path / "python313._pth").read_bytes() == b"python313.zip\r\n.\r\nLib\\site-packages\r\n..\r\n"


def test_pyside_budanir(tmp_path):
    p = tmp_path / "PySide6"
    kalan = ["__init__.py", "QtCore.pyd", "QtGui.pyd", "QtWidgets.pyd", "Qt6Core.dll", "Qt6Gui.dll", "Qt6Widgets.dll",
             "pyside6.abi3.dll", "msvcp140.dll", "plugins/platforms/qwindows.dll", "plugins/styles/qmodernwindowsstyle.dll",
             "plugins/imageformats/qico.dll", "QtNetwork.pyd", "Qt6Network.dll"]
    giden = ["Qt6Qml.dll", "Qt6QuickControls2.dll", "Qt6Pdf.dll", "QtQml.pyd", "QtQuick.pyd", "QtOpenGL.pyd", "Qt6OpenGL.dll",
             "opengl32sw.dll", "designer.exe", "lupdate.exe", "qml/QtQuick/x.qml", "translations/qt_tr.qm",
             "plugins/sqldrivers/qsqlite.dll", "plugins/platforms/qoffscreen.dll", "plugins/tls/qschannelbackend.dll",
             "Qt6Svg.dll", "plugins/iconengines/qsvgicon.dll", "resources/x.pak", "include/QtCore/x.h"]
    for ad in kalan + giden:
        (p / ad).parent.mkdir(parents=True, exist_ok=True)
        (p / ad).write_bytes(b"x" * 100)
    atilan = paketle.buda(p)
    simdi = {x.relative_to(p).as_posix() for x in p.rglob("*") if x.is_file()}
    assert simdi == set(kalan) and atilan == 100 * len(giden)


def test_baslatma_komutu(tmp_path, monkeypatch):
    """Kedi, nasıl açıldıysa öyle yeniden açılır: kurulum programının başlatıcısı korunur."""
    betik = str(KOK / "pixel_kedi.py")
    (tmp_path / "pythonw.exe").write_bytes(b"")
    for program, beklenen in (("python.exe", "pythonw.exe"), ("pythonw.exe", "pythonw.exe"),
                              ("PixelKedi.exe", "PixelKedi.exe"), ("python3", "pythonw.exe")):
        monkeypatch.setattr(acilis.sys, "executable", str(tmp_path / program))
        assert acilis.parcalar() == (str(tmp_path / beklenen), [betik]), program
    bos = tmp_path / "bos"
    bos.mkdir()
    monkeypatch.setattr(acilis.sys, "executable", str(bos / "python.exe"))     # penceresiz eşi yoksa kendisi
    assert acilis.parcalar() == (str(bos / "python.exe"), [betik])
    monkeypatch.setattr(acilis.sys, "frozen", True, raising=False)
    monkeypatch.setattr(acilis.sys, "executable", str(tmp_path / "Pixelcat.exe"))
    assert acilis.parcalar() == (str(tmp_path / "Pixelcat.exe"), [])


def test_sihirbaz_betigi():
    ham = (KOK / "kurulum" / "PixelKedi.iss").read_bytes()
    assert all(b < 128 for b in ham) and b"\r\n" in ham and b"\n" not in ham.replace(b"\r\n", b"")
    iss = ham.decode("ascii")
    assert "PrivilegesRequired=lowest" in iss and r"DefaultDirName={localappdata}\Programs\PixelKedi" in iss
    assert (KOK / "assets" / "kedi.ico").exists() and r"SetupIconFile=..\assets\kedi.ico" in iss
    assert "OutputBaseFilename=PixelKedi-Kurulum" in iss and r'Source: "..\build\uygulama\*"' in iss
    assert "github" not in iss.lower() and "venfurtina" not in iss.lower()      # sihirbazda ve uygulama listesinde adres yok
    # açılış kaydı, uygulamanın kendi yazdığıyla aynı ad ve biçimdedir (kedi/acilis.py)
    satir = next(x for x in iss.splitlines() if "Tasks: acilis" in x and x.startswith("Root:"))
    assert f'ValueName: "{acilis.AD}"' in satir and acilis.ANAHTAR in satir
    deger = satir.split("ValueData: ", 1)[1].split("; Tasks", 1)[0]
    assert deger[1:-1].replace('""', '"') == r'"{app}\runtime\pythonw.exe" "{app}\pixel_kedi.py"'
    # kısayollar ve açılış: başlatıcı + tırnak içinde betik (klasör adında boşluk olsa da çalışır)
    assert iss.count(r'Filename: "{app}\runtime\pythonw.exe"; Parameters: """{app}\pixel_kedi.py"""') == 3
    # kedi, gömülü Python'un kendi programıyla açılır: adı değiştirilmiş kopya kurulmaz
    assert paketle.BASLATICI == "pythonw.exe"
    # üstüne kurulum temiz başlar: önceki sürümün kodu, görselleri, Python'u ve güncelleyicinin çalışma klasörü silinir
    # (çalışma klasörü kalırsa ilk açılışta eski dosyalar yeni kurulumun üstüne geri konabilirdi)
    kur_sil = iss.split("[InstallDelete]", 1)[1].split("[UninstallRun]", 1)[0]
    for ad in ("kedi", "assets", "runtime", ".guncelleme", "__pycache__"):
        assert rf'Type: filesandordirs; Name: "{{app}}\{ad}"' in kur_sil, ad
    # ZIP'ten çalıştırma dosyaları ve konsollu python.exe kurulmaz
    assert 'Excludes: "' + chr(92) + '*.bat,' + chr(92) + 'baslat.sh,' + chr(92) + 'runtime' + chr(92) + 'python.exe"' in iss
    assert sorted(x.name for x in KOK.glob("*.bat")) == ["baslat.bat", "deneme_modu.bat", "exe_yap.bat", "hata_goster.bat"]
    # kaldırma yalnızca uygulamanın kendi alt klasörlerini ve dosyalarını siler; klasörün tamamını körlemesine silmez
    kaldir_sil = iss.split("[UninstallDelete]", 1)[1].split("[Code]", 1)[0]
    assert r'Name: "{app}"' in kaldir_sil and r'Type: filesandordirs; Name: "{app}"' not in kaldir_sil
    assert r'Type: dirifempty; Name: "{app}"' in kaldir_sil
    for ad in ("kedi", "assets", "runtime", ".guncelleme"):
        assert rf'Type: filesandordirs; Name: "{{app}}\{ad}"' in kaldir_sil, ad
    # açık kedi önce kendi komutuyla kapatılır; zorla sonlandırma yalnızca eski kurulumlar içindir
    assert iss.count("--kapat") >= 2 and iss.count("taskkill") == 1 and "FileExists(ExpandConstant('{app}\\runtime\\PixelKedi.exe'))" in iss
    for dil in ("Default.isl", r"Languages\Turkish.isl", r"Languages\German.isl"):
        assert dil in iss


def test_derleme_is_akisi():
    yaml = pytest.importorskip("yaml")
    ham = (KOK / ".github" / "workflows" / "kurulum.yml").read_text("utf8")
    d = yaml.safe_load(ham)
    tetik = d[True]                                      # (YAML "on" anahtarını True olarak okur)
    assert set(tetik) == {"push", "workflow_dispatch"} and tetik["push"]["branches"] == ["main", "claude/**"]
    assert d["permissions"] == {"contents": "write"}
    adimlar = d["jobs"]["kurulum"]["steps"]
    adlar = [a.get("name") for a in adimlar]
    sira = ["Testler", "Paketle", "Paketi dene", "Kurulum programini derle", "Antivirusu ac", "Kurulumu dene", "Pencere ustunde dene",
            "Uzun deneme", "Kilitlenmeyi dene", "Davranis izi", "Rastgele kapatmayi dene", "Guncellemeyi dene",
            "Sorarak guncellemeyi dene", "Cift acilisi dene", "Kurulum sirasinda yeniden acmayi dene",
            "Kurulamayan guncellemeyi dene", "Antivirus ne gordu", "Kaldirmayi dene", "Eski surumun ustune kurmayi dene", "Yayinla"]
    assert [a for a in adlar if a in sira] == sira       # yayın, bütün denemelerden sonra gelir
    yayin = adimlar[adlar.index("Yayinla")]
    assert "success()" in yayin["if"] and "refs/heads/main" in yayin["if"]       # yalnızca main'de ve her şey geçtiyse
    for a in adimlar:                                    # yalnızca GitHub'ın kendi eylemleri kullanılır
        assert a.get("uses", "actions/").startswith("actions/")
    assert "pull_request" not in ham and "secrets." not in ham


def test_uygulama_simgesi():
    """Simge dosyası Windows'un kullandığı bütün boyları taşır: saydam zeminde, koyu çizgili beyaz kedi;
    kocaman simsiyah parlak gözler, pembe yanaklar."""
    PIL = pytest.importorskip("PIL.Image")
    yol = KOK / "assets" / "kedi.ico"
    assert sorted(PIL.open(yol).info["sizes"]) == [(b, b) for b in (16, 24, 32, 48, 64, 128, 256)]
    for boy in (16, 24, 32, 48, 256):
        im = PIL.open(yol)
        im.size = (boy, boy)
        im.load()
        im = im.convert("RGBA")
        sayim = im.getcolors(maxcolors=4096)
        renkler = {c[:3]: adet for adet, c in sayim if c[3] == 255}
        for gerekli in ((0xff, 0xff, 0xff), (0x0a, 0x08, 0x10), (0x1d, 0x18, 0x26), (0xff, 0xa3, 0xba)):
            assert gerekli in renkler, (boy, gerekli)    # beyaz kürk, simsiyah göz, koyu çizgi, pembe yanak
        assert max(renkler, key=renkler.get) == (0xff, 0xff, 0xff)        # en çok beyaz: kedi beyazdır
        saydam = sum(adet for adet, c in sayim if c[3] == 0)
        assert im.getpixel((0, 0))[3] == 0 and im.getpixel((boy - 1, 0))[3] == 0 and saydam > boy * boy * .2
        assert renkler[(0x0a, 0x08, 0x10)] > boy * boy * .05             # gözler iri
