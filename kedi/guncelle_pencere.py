"""Yeni sürüm bulunduğunda açılan küçük piksel pencere ("önce sor" kipinde ya da elle denetlenince).

Kur / Sonra diye sorar; "Bundan sonra sormadan kur" işaretlenirse kip "kendiliğinden" olur.
Derlenmiş Pixelcat.exe kendini güncelleyemez: orada pencere yalnızca yeni sürümün sayfasını açmayı önerir."""
from PySide6.QtCore import Qt, QTimer
from PySide6.QtGui import QColor, QGuiApplication, QPainter
from PySide6.QtWidgets import QHBoxLayout, QLabel, QWidget

from . import SURUM, dil, guncelle
from .piksel import KONTUR, PX, SOLUK, ZEMIN, PikselDugme, PikselOnay, PikselPencere, etiket

EN = 380


class GuncellemePenceresi(PikselPencere):
    def __init__(self, bilgi, sprite, kurulabilir=None, yeniden_kurulum=False):
        """bilgi: yeni sürümün bilgisi (guncelle.denetle). sprite: simgeler için. Sonuç: exec() ve `hep`.
        yeniden_kurulum: bu sürüm kendiliğinden kurulamıyor; yeni kurulum programının sayfası önerilir."""
        T = dil.t
        super().__init__(T("guncelleme_var"))
        self.kurulabilir = (guncelle.KURULABILIR if kurulabilir is None else kurulabilir) and not yeniden_kurulum
        g = self.govde
        g.addWidget(etiket(f"Pixel Kedi {bilgi['surum']}"))
        g.addWidget(etiket(T("guncelleme_simdiki").format(SURUM), SOLUK))
        aciklama = bilgi.get("notlar", {}).get(dil.secili()) or bilgi.get("notlar", {}).get("en") or ""
        if not self.kurulabilir:
            aciklama = T("guncelleme_kurulum" if yeniden_kurulum else "guncelleme_exe")
        if aciklama:
            g.addWidget(etiket(aciklama, SOLUK, sar=True))
        self.onay = PikselOnay(T("guncelleme_hep"), sprite.ikon("ik_tamam", 1))
        if self.kurulabilir:
            g.addSpacing(4)
            g.addWidget(self.onay)
        g.addSpacing(4)
        alt = QHBoxLayout()
        alt.setSpacing(10)
        self.kur = PikselDugme(T("guncelleme_kur" if self.kurulabilir else "guncelleme_sayfa"), "ana",
                               sprite.ikon("ik_tamam", 2), pay=(16, 6))
        self.sonra = PikselDugme(T("guncelleme_sonra" if self.kurulabilir else "guncelleme_kapat"), "ikincil",
                                 sprite.ikon("ik_vazgec", 2), pay=(14, 6))
        self.kur.clicked.connect(self.accept)
        self.sonra.clicked.connect(self.reject)
        alt.addWidget(self.kur, 1)
        alt.addWidget(self.sonra, 1)
        g.addLayout(alt)
        self.baslik.kapat.ikon_ata(sprite.ikon("ik_vazgec", 1))
        pm, _, _ = sprite.kafa_ikonu(sprite.avatar, 1)
        self.baslik.simge.setPixmap(pm)
        self.setFixedWidth(EN)
        self.setFixedHeight(self.heightForWidth(EN) if self.hasHeightForWidth() else self.sizeHint().height())

    @property
    def hep(self):
        """Bundan sonra sormadan kurulsun mu?"""
        return self.kurulabilir and self.onay.isChecked()

    def keyPressEvent(self, e):
        if e.key() in (Qt.Key_Return, Qt.Key_Enter):
            self.accept()
        else:
            super().keyPressEvent(e)


class GuncellemeDurumu(QWidget):
    """Güncelleme sürerken ekranın sağ alt köşesinde duran küçük bilgi kutusu: "Güncelleme indiriliyor…".
    Tıklanmaz, odağı almaz, kendiliğinden kapanmaz (uygulama yeniden başlarken gider). Kullanıcı "Kur"a
    bastıktan sonra bir şeyin olduğunu görsün ve kediyi takıldı sanıp yeniden açmasın diye vardır."""

    def __init__(self, sprite):
        super().__init__()
        self.setWindowFlags(Qt.Tool | Qt.FramelessWindowHint | Qt.WindowStaysOnTopHint | Qt.WindowDoesNotAcceptFocus)
        self.setAttribute(Qt.WA_ShowWithoutActivating)
        self.setAttribute(Qt.WA_TransparentForMouseEvents)
        duzen = QHBoxLayout(self)
        duzen.setContentsMargins(2 * PX + 12, 2 * PX + 8, 2 * PX + 14, 2 * PX + 8)
        duzen.setSpacing(10)
        self.simge = QLabel()
        pm, _, _ = sprite.kafa_ikonu(sprite.avatar, 1)
        self.simge.setPixmap(pm)
        duzen.addWidget(self.simge)
        self.yazi = etiket("")
        duzen.addWidget(self.yazi)
        self._metin, self._nokta = "", 0
        self._zaman = QTimer(self)
        self._zaman.timeout.connect(self._ilerle)

    def goster(self, metin):
        self._metin, self._nokta = metin, 0
        self.yazi.setText(metin + "   ")
        self.adjustSize()
        alan = QGuiApplication.primaryScreen().availableGeometry()
        self.move(alan.right() - self.width() - 16, alan.bottom() - self.height() - 16)
        self.show()
        self.raise_()
        self._zaman.start(400)

    def _ilerle(self):
        self._nokta = (self._nokta + 1) % 4
        self.yazi.setText(self._metin + "." * self._nokta + " " * (3 - self._nokta))

    def hideEvent(self, e):
        self._zaman.stop()
        super().hideEvent(e)

    def paintEvent(self, _):
        p = QPainter(self)
        p.fillRect(self.rect(), KONTUR)
        p.fillRect(self.rect().adjusted(PX, PX, -PX, -PX), QColor("#4d556d"))
        p.fillRect(self.rect().adjusted(2 * PX, 2 * PX, -2 * PX, -2 * PX), ZEMIN)
        p.end()
