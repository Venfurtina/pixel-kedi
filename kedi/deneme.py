"""Deneme kancaları. Yalnızca derleme makinesindeki denemeler (kurulum/dene.py) içindir.

BU DOSYA KULLANICIYA GİDEN KURULUMDA YOKTUR (sürüm bilgisine ve kurulum paketine girmez; bkz.
araclar/yayinla.py). Uygulama onu bulamazsa kancaların hiçbiri çalışmaz: ortam değişkenleri kurulu bir
kedide hiçbir şeyi değiştiremez. Denemeler bu dosyayı (ve davranış izini, kedi/iz.py) kurulu klasöre
kendileri kopyalar.

Ortam değişkenleri:
    PIXEL_KEDI_DENEME_NABIZ    yarım saniyede bir yazılan dosya (kedinin döngüsü çalışıyor mu?)
    PIXEL_KEDI_DENEME_YANIT    "kur" ya da "sonra"; güncelleme penceresi birkaç saniye sonra böyle yanıtlanır
    PIXEL_KEDI_DENEME_TAKIL    bu kadar saniye sonra kedi yanıt vermez olur
    PIXEL_KEDI_DENEME_PENCERE  kedi, ekrandaki gerçek bir pencerenin üstüne konur (orada donuyor mu?)
    PIXEL_KEDI_DENEME_ADRES    tarayıcıda açılacak adres tarayıcı yerine bu dosyaya yazılır
    PIXEL_KEDI_DENEME_YAVAS    güncelleme, dosyaları yerine koymadan önce bu kadar saniye bekler (yavaş antivirüs)
    PIXEL_KEDI_DENEME_ENGEL    güncellemenin dosyaları yerine konamaz (dosyaları değiştirtmeyen antivirüs)
"""
import os
import time


def ayarlar():
    """Uygulamanın deneme ayarları (Uygulama._deneme)."""
    try:
        takil = float(os.environ.get("PIXEL_KEDI_DENEME_TAKIL", "0") or 0)
    except ValueError:
        takil = 0.
    return dict(nabiz=os.environ.get("PIXEL_KEDI_DENEME_NABIZ", ""), yanit=os.environ.get("PIXEL_KEDI_DENEME_YANIT", ""),
                takil=takil, baslangic=time.perf_counter(), sayac=0,
                pencere=bool(os.environ.get("PIXEL_KEDI_DENEME_PENCERE")),
                adres=os.environ.get("PIXEL_KEDI_DENEME_ADRES", ""))


def kurulum_oncesi():
    """Güncelleme dosyaları yerine konmadan hemen önce (güncelleme kilidi tutulurken) çağrılır."""
    yavas = os.environ.get("PIXEL_KEDI_DENEME_YAVAS")
    if yavas:
        time.sleep(float(yavas))
    if os.environ.get("PIXEL_KEDI_DENEME_ENGEL"):
        raise PermissionError(13, "deneme: dosyalar yerine konamadı")
