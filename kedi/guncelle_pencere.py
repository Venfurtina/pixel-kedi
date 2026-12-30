"""Yeni sürüm bulunduğunda açılan küçük piksel pencere ("önce sor" kipinde ya da elle denetlenince).

Kur / Sonra diye sorar; "Bundan sonra sormadan kur" işaretlenirse kip "kendiliğinden" olur.
Derlenmiş Pixelcat.exe kendini güncelleyemez: orada pencere yalnızca yeni sürümün sayfasını açmayı önerir."""
from PySide6.QtCore import Qt
from PySide6.QtWidgets import QHBoxLayout

from . import SURUM, dil, guncelle
from .piksel import SOLUK, PikselDugme, PikselOnay, PikselPencere, etiket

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
