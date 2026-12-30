"""Pixel Kedi'yi başlatır. (Windows açılışı ve .exe derlemesi bu dosyayı kullanır;
elle çalıştırmak için `python -m kedi` de olur.)"""
import os
import sys


def kurtar(kok=None):
    """Yarım kalmış ya da açılamamış bir güncellemeyi, uygulama yüklenmeden önce geri alır.
    kedi/kurtar.py tek başına yüklenir: paketin öbür dosyaları bozuk olsa da çalışır. Asla hata vermez."""
    try:
        import importlib.util
        kok = kok or os.path.dirname(os.path.abspath(__file__))
        spec = importlib.util.spec_from_file_location("_pixel_kedi_kurtar", os.path.join(kok, "kedi", "kurtar.py"))
        modul = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(modul)
        return modul.baslangic(kok)
    except Exception:
        return None


if __name__ == "__main__":
    if sys.platform.startswith("linux"):
        os.environ.setdefault("QT_QPA_PLATFORM", "xcb")
    if not getattr(sys, "frozen", False) and "--kapat" not in sys.argv:
        geri_alinan = kurtar()
        if geri_alinan:                                  # (uygulama açılınca kullanıcıya haber verir)
            os.environ["PIXEL_KEDI_GERI_ALINDI"] = str(geri_alinan)
    from kedi.uygulama import main
    main()
