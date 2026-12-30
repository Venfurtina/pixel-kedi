"""Uygulamanın kendi çizdiği yazıların piksel yazı tipi.

Yazı tipi Tiny5'tir (The Tiny5 Project Authors; SIL Open Font License 1.1, metni assets/yazi/OFL.txt).
Harfleri 2 piksellik karelerden oluşur; kedinin ve simgelerin 2 kat büyütülmüş pikselleriyle aynı
ızgaraya oturur. Türkçe ve Almanca harflerin tamamı ile ok işaretleri vardır; onda olmayan bir harf
yazılırsa (ada yazılan başka bir alfabe gibi) Qt o harfi sistem yazı tipinden tamamlar.

Tek boyu vardır: em = 16 ekran pikseli (büyük harf 10 piksel). Kareler eşit kalsın diye yazı her zaman
bu boyun tam katında çizilir; ekran ölçeği %125 gibi kesirliyse mantıksal boy buna göre ayarlanır."""
from PySide6.QtCore import QByteArray
from PySide6.QtGui import QFont, QFontDatabase, QFontMetrics, QGuiApplication, QRawFont

from .sprite import ASSETS

DOSYA = ASSETS / "yazi" / "Tiny5-Regular.ttf"
IZGARA = 16              # yazı tipinin doğal boyu: em = 16 ekran pikseli
_aile = False            # False: henüz denenmedi; None: yüklenemedi (keskin kenarlı sistem yazısıyla idare edilir)


def aile():
    """Piksel yazı tipinin aile adı; dosya yoksa ya da yüklenemezse None."""
    global _aile
    if _aile is False:
        try:                                             # bellekten yüklenir: dosya kilitlenmez, güncelleme onu değiştirebilir
            kimlik = QFontDatabase.addApplicationFontFromData(QByteArray(DOSYA.read_bytes()))
        except OSError:
            kimlik = -1
        aileler = QFontDatabase.applicationFontFamilies(kimlik) if kimlik >= 0 else []
        _aile = aileler[0] if aileler else None
    return _aile


def kat(dpr):
    """Bir yazı karesinin (2 pikselin yarısı: ızgara adımı) kaç ekran pikseli olacağı; tam sayıdır."""
    return max(1, round(dpr))


def tip(dpr=None):
    """Çizime hazır yazı tipi. dpr: yazının çizileceği ekranın ölçeği (verilmezse birincil ekranınki)."""
    if dpr is None:
        ekran = QGuiApplication.primaryScreen()
        dpr = ekran.devicePixelRatio() if ekran is not None else 1.
    ad = aile()
    f = QFont(ad) if ad else QFont()
    f.setStyleStrategy(QFont.NoAntialias)                # kenarı yumuşatılmaz: pikseller keskin kalır
    if ad is None:                                       # yedek: sistem yazı tipi, kalın ve keskin
        f.setPixelSize(13)
        f.setBold(True)
        f.setHintingPreference(QFont.PreferFullHinting)
        return f
    f.setHintingPreference(QFont.PreferNoHinting)        # harfler ızgaradan kaydırılmaz
    boy = IZGARA * kat(dpr) / dpr                        # mantıksal piksel; ekranda IZGARA'nın tam katı eder
    if abs(boy - round(boy)) < 1e-6:
        f.setPixelSize(round(boy))
    else:                                                # kesirli ölçek: boy ancak punto olarak kesirli verilebilir
        ekran = QGuiApplication.primaryScreen()
        nokta = ekran.logicalDotsPerInchY() if ekran is not None else 96.
        f.setPointSizeF(boy * 72. / nokta)
    return f


def olcu(dpr=None):
    return QFontMetrics(tip(dpr))


def eksikler(metin):
    """Yazı tipi dosyasında bulunmayan harfler (Qt bunları sistem yazı tipinden tamamlar)."""
    if not aile():
        return []
    ham = QRawFont(str(DOSYA), IZGARA)                   # (yedek yazı tiplerine bakmadan, yalnızca bu dosyaya sorar)
    return sorted({h for h in metin if not h.isspace() and not ham.supportsCharacter(ord(h))})
