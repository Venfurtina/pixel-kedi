"""Pixel Kedi'yi başlatır. (Windows açılışı ve .exe derlemesi bu dosyayı kullanır;
elle çalıştırmak için `python -m kedi` de olur.)"""
import os
import sys


def _tek_basina(ad, kok=None):
    """kedi/<ad>.py dosyasını paketin geri kalanına dokunmadan yükler."""
    import importlib.util
    kok = kok or os.path.dirname(os.path.abspath(__file__))
    spec = importlib.util.spec_from_file_location("_pixel_kedi_" + ad, os.path.join(kok, "kedi", ad + ".py"))
    modul = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(modul)
    return modul


def iz_baslat():
    """Yalnızca denemede (PIXEL_KEDI_DENEME_IZ bir dosya yolu verirse): programın dışarıdan görünen davranışlarını
    o dosyaya yazar (kedi/iz.py). Her şeyden önce başlar ki açılıştaki davranışlar da görülsün. Asla hata vermez."""
    yol = os.environ.get("PIXEL_KEDI_DENEME_IZ")
    if not yol:
        return
    try:
        _tek_basina("iz").baslat(yol)
    except Exception:
        pass


def kurtar(kok=None):
    """Yarım kalmış ya da açılamamış bir güncellemeyi, uygulama yüklenmeden önce geri alır.
    kedi/kurtar.py tek başına yüklenir: paketin öbür dosyaları bozuk olsa da çalışır. Asla hata vermez."""
    try:
        kok = kok or os.path.dirname(os.path.abspath(__file__))
        return _tek_basina("kurtar", kok).baslangic(kok)
    except Exception:
        return None


if __name__ == "__main__":
    # Kurulum programıyla kurulan kedi kendi klasörüne hiçbir şey yazmaz: derlenmiş (.pyc) dosyalar kurulumla
    # birlikte gelir, çalışırken yenileri üretilmez. (Kendi klasörüne çalıştırılabilir dosya yazan program,
    # davranışa bakan antivirüslerin gözünde şüphelidir.)
    if os.path.isfile(os.path.join(os.path.dirname(os.path.abspath(__file__)), "runtime", "pythonw.exe")):
        sys.dont_write_bytecode = True
    iz_baslat()
    if sys.platform.startswith("linux"):
        os.environ.setdefault("QT_QPA_PLATFORM", "xcb")
    if not getattr(sys, "frozen", False) and "--kapat" not in sys.argv:
        geri_alinan = kurtar()
        if geri_alinan:                                  # (uygulama açılınca kullanıcıya haber verir)
            os.environ["PIXEL_KEDI_GERI_ALINDI"] = str(geri_alinan)
    from kedi.uygulama import main
    main()
