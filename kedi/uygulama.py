"""Uygulama: kedileri, eşyaları ve pencerelerini yönetir; ekranı ve açık pencereleri okur, menüleri
kurar, ayarları saklar. (Pencerelerin kendileri kedi/pencere.py içindedir.)

Kedi kıpırdamazken pencere hiç yeniden çizilmez, zamanlayıcı da seyrekleşir.
"""
import math
import os
import queue
import random
import shutil
import signal
import sys
import threading
import time

from PySide6.QtCore import QLocale, QPoint, QProcess, Qt, QTimer
from shiboken6 import isValid
from PySide6.QtGui import QAction, QActionGroup, QCursor, QIcon
from PySide6.QtWidgets import QApplication, QFileDialog, QMenu, QMessageBox, QSystemTrayIcon

from . import SURUM, acilis, ayarlar, dil, guncelle, gunluk, kisayol, kurtar, magaza, pencereler, tanilama, tekil
from .beyin import CIMEN_ARASI, DUS_MAX, Kedi, KEN, UYKU, ZIPLA_MAX, tanistir
from .dunya import (KENAR_PAYI, Dunya, Platform, gorunus, kenara_yasla, koltuk_gorunusu, platformlari_hesapla,
                    tam_ekran_mi, zemin_hesapla)
from .halka import HalkaMenu
from .oyuncak import TURLER as OYUNCAKLAR, Olta, Oyuncak
from .ses import Ses
from .avatar import AvatarPenceresi
from .guncelle_pencere import GuncellemeDurumu, GuncellemePenceresi
from .sprite import Sprite

from .pencere import (PUF_FPS, PUF_KARE, AgacPenceresi, IsikPenceresi, KediPenceresi, KumPenceresi, NesnePenceresi,
                      OltaPenceresi, OyuncakPenceresi)

OLTA_OMRU = 60.
DENEME_YANIT_MS = 4000       # denemede güncelleme penceresinin açık kaldığı süre
HATA_SABRI = 8.              # ana döngü bu kadar saniye aralıksız hata verirse kedi kendini yeniden başlatır
KURTARMA_ARASI = 600.        # ... ama en çok bu kadar saniyede bir (yeniden başlatma döngüsüne girmesin)
SAGLAM_ADIM = 20             # yeni kurulan sürüm, ana döngü bu kadar adım sorunsuz atınca onaylanır


def tarayicida_ac(adres):
    """Adresi varsayılan tarayıcıda açar. (Beklemeli bir çağrıdır: ayrı bir iş parçacığından çağrılır.)"""
    if sys.platform == "win32":
        os.startfile(adres)
    else:
        import webbrowser
        webbrowser.open(adres)


class _Bolum:
    """Ana döngünün bir bölümü (dünyayı okuma, bir kedinin adımı, bir pencerenin çizimi...). Zamanlayıcının
    çağırdığı adımda bir bölümün hatası yalnızca o bölümü atlatır: kedinin geri kalanı yaşamaya devam eder.
    (Doğrudan `adim()` çağrılırsa, testlerdeki gibi, hata olduğu gibi yükselir.)"""
    __slots__ = ("u", "ad", "kurtar")

    def __init__(self, u, ad, kurtar=None):
        self.u, self.ad, self.kurtar = u, ad, kurtar

    def __enter__(self):
        return self

    def __exit__(self, tur, deger, iz):
        u = self.u
        if tur is None:
            if u._bolum_hata:
                u._bolum_hata.pop(self.ad, None)
            return False
        if not u._korumali or not issubclass(tur, Exception):
            return False
        u._bolum_hatasi(self.ad, (tur, deger, iz), self.kurtar)
        return True
# kedi ağacının rafları: (sol uç, sağ uç, yerden yükseklik) — direğe göre, sprite pikseli
AGAC_RAFLARI = ((-31, 5, 47), (-6, 26, 91))
# Üstüne çıkılabilen eşyalar: her raf (sol, sağ, yerden yükseklik), eşyanın x'ine göre
ESYA_RAFLARI = {"agac": AGAC_RAFLARI, "koltuk": ((-15, 15, 26),)}      # (koltuk: çapraz görünüşteki oturak)
# koltuğun öbür görünüşlerinde oturağın yeri: karşıdan daha alçak; yandan, kolçağın üst hizası
KOLTUK_RAF = {"orta": ((-15, 15, 18),), "sol_kenar": ((-11, 15, 26),), "sag_kenar": ((-15, 11, 26),)}
YASLANAN = ("somine", "koltuk")    # ekran kenarına dayanınca yandan görünen eşyalar
ATES_UZAK = 115.                   # şöminenin ışığı kediye bu uzaklığa (sprite pikseli) kadar vurur
ESYA_ATES_UZAK = 170.              # eşyalar daha büyük: ışık onlara daha uzaktan da vurur
HAREKETLI = {"yuru", "kos", "av_kos", "deli_kos", "tirman", "av_sin", "deli_sin", "tekmele", "pati_at", "av_uzan",
             "don", "deli_uzan", "deli_pati", "sarki"}
BOYUTLAR = (1, 2)        # menüde sunulan ölçekler


class KediKaydi:
    """Ekrandaki bir kedi: beyni, çizimi, penceresi ve ayarlardaki yeri.

    ek: ayar anahtarlarının eki ("" birinci kedi, "2" ikinci kedi: renk / renk2, kilo / kilo2 ...).
    ek None ise kedi bir konuktur: bilgisi ayarlara yazılmaz, kayıtta durur."""

    def __init__(self, app, ek, **konuk):
        self.app, self.ek = app, ek
        self._konuk = dict(renk="siyah", yas="yetiskin", goz="cift", kuyruk="kuyruklu", kulak="cift",
                           kilo=0, sevme_sn=0., ad="")
        self._konuk.update(konuk)
        self.kedi = self.sprite = self.pencere = None

    def avatar(self):
        """Kedinin görünüşü: (renk, yaş, göz, kuyruk, kulak)."""
        return tuple(self.al(k) for k in ayarlar.AVATAR)

    @property
    def konuk(self):
        return self.ek is None

    def al(self, anahtar):
        return self._konuk[anahtar] if self.ek is None else self.app.ayar[anahtar + self.ek]

    def yaz(self, anahtar, deger):
        if self.ek is None:
            self._konuk[anahtar] = deger
        else:
            self.app.ayar[anahtar + self.ek] = deger


class Uygulama:
    def __init__(self, qapp, konuk=0):
        """konuk: deneme için ekrana getirilecek konuk kedi sayısı (--konuk=N)."""
        self.qapp = qapp
        self.ayar = ayarlar.yukle()
        if self.ayar["oyuncak"] not in OYUNCAKLAR:
            self.ayar["oyuncak"] = ayarlar.VARSAYILAN["oyuncak"]
        if self.ayar["uyku"] not in UYKU:
            self.ayar["uyku"] = "normal"
        if self.ayar["olcek"] not in BOYUTLAR:
            self.ayar["olcek"] = ayarlar.VARSAYILAN["olcek"]
        magaza.duzelt(self.ayar)                    # kilitli bir öge seçili ya da kurulu kalmasın
        self.son_xp = 15
        if self.ayar["dil"] not in dil.DILLER:      # ilk açılış: işletim sisteminin dili (yoksa İngilizce)
            self.ayar["dil"] = dil.ayarla(QLocale.system().name()[:2].lower())
        dil.ayarla(self.ayar["dil"])
        self.ses = Ses(ayarlar.klasor() / "ses.wav")
        acilis.guncelle()
        # Önceki sürümlerde kurulu kedi "bundan sonra sormadan kur" kutusuyla kendiliğinden kura geçebiliyordu. Kedinin
        # kendi dosyalarını değiştirmesi artık bilerek ve onayla açılır: onaysız kalmış eski seçim "önce sor"a döner.
        if (self.ayar["guncelleme"] == "otomatik" and not self.ayar["kendi_kur_onay"]
                and guncelle.kurulum_bicimi() == "kurulum"):
            self.ayar["guncelleme"] = "sor"
            ayarlar.kaydet(self.ayar)
        self.tam_ekran = False             # kedinin ekranını bir oyun / tam ekran video kaplıyor
        self._gizli = False
        self._cikiyor = False
        self.ekran = qapp.primaryScreen()      # kedinin o an yaşadığı ekran
        self.oyuncak = None
        self.puf = None                    # [x, y, geçen süre]
        self.olta = None                   # tüylü olta açıkken
        self.yerler = {}                   # yere konmuş ögelerin x'i: {"kutu": .., "agac": .., "otomat": .., "oto_kum": ..}
        self._otomat_bos = 0.              # mama otomatının yemliği yendikten sonra bir süre boş görünür
        self._cimen_yenmis = 0.            # kedi çimeni kemirildi: yeniden uzayana kadar kısa görünür
        self._otokum_temiz = 0.            # otomatik tuvalet kendini temizlerken
        self._raf_eski = {}                # raflı eşyaların (ağaç, koltuk) son x'i: sürüklenince üstündeki kedi de gelsin
        self.ates = 1.                     # şöminenin anlık parlaklığı (alevle titreşir, 0.7 .. 1)
        self.ates_kare = 0
        self._yastik_onde = False
        self._zemin_son = None             # zeminin son okunan yeri (görev çubuğu oynarsa değişir)
        self._kutu_onde = False
        self.ana = KediKaydi(self, "")     # birinci kedi: mama, tuvalet ve XP işleri onundur
        self.yanlar = []                   # öbür kediler: ikinci kedi (ek "2") ve konuklar
        self._kutular = {}                 # pencere kutuları (sprite pikseli): taşınmayı ölçmek için
        self._ham = {}                     # aynı kutular, işletim sisteminin verdiği haliyle
        self._kaydi = 0.                   # kedinin altındaki pencerenin en son kıpırdadığı an
        self._olcek_kur()
        self.dunya = self._dunya_oku()[0]
        self.ana.kedi = Kedi(self.sprite.meta, self.dunya, ayar=self.ayar, kilo=self.ayar["kilo"],
                             sevme_sn=self.ayar["sevme_sn"])
        self.menu_kaydi = self.ana         # halka menü en son hangi kedide açıldı
        self.ana.pencere = KediPenceresi(self, self.ana)
        self.ow = OyuncakPenceresi(self)
        self.aw = AgacPenceresi(self)       # ağaç önce: kedinin arkasında kalır
        self.mw = NesnePenceresi(self, lambda: (lambda m: None if m is None else (m[0], m[1], f"mama{m[2]}"))(self.kedi.mama))
        self.bw = NesnePenceresi(self, lambda: self._nesne("kutu", "kutu"), 48, "kutu")
        self.fw = NesnePenceresi(self, lambda: self._nesne("otomat", "otomat_bos" if self._otomat_bos > 0 else "otomat"),
                                 46, "otomat")
        self.tw = NesnePenceresi(self, lambda: self._nesne("oto_kum", "oto_kum_temiz" if self._otokum_temiz > 0
                                                           else "oto_kum"), 56, "oto_kum")
        self.cw = NesnePenceresi(self, lambda: self._nesne("cimen", "cimen_yenmis" if self._cimen_yenmis > 0
                                                           else "cimen"), 32, "cimen")
        # rahat köşe: ışık halesi en altta, sonra halı, şömine, koltuk, yastık; kediler hepsinin önünde
        self.iw = IsikPenceresi(self)
        self.hw = NesnePenceresi(self, lambda: self._nesne("hali", "hali"), 82, "hali", arkada=True)
        self.sw = NesnePenceresi(self, lambda: self._yonlu("somine", f"somine{self.ates_kare}",
                                                           f"somine_on{self.ates_kare}", f"somine_yan{self.ates_kare}"),
                                 76, "somine", arkada=True)
        self.qw = NesnePenceresi(self, lambda: self._yonlu("koltuk", "koltuk", "koltuk_on", "koltuk_yan"), 70,
                                 "koltuk", arkada=True)
        self.yw = NesnePenceresi(self, lambda: self._nesne("yastik", "yastik"), 52, "yastik", arkada=True)
        self.lw = OltaPenceresi(self)
        self.nw = KumPenceresi(self)
        self._kum_onde = False
        self._elle_gizli = False                    # kullanıcı kediyi kısayolla / tepsiden gizledi
        self.kisayol_yazi = kisayol.YAZI
        self.kisayol = kisayol.Kisayol(qapp, self.gizle_goster)
        self.halka = HalkaMenu(self)
        # güncelleme: ağ işleri ayrı bir iş parçacığında yürür, sonuçları bu kuyruktan adım adım okunur
        self.gun = dict(sonuc=queue.Queue(), is_=None, bilgi=None, soruldu=False, kurulum_soruldu=False, elle=False,
                        durum="henüz denetlenmedi",
                        sonraki=time.monotonic() + 8.)
        self._kapanista = None                      # kapanış animasyonundan sonra çıkmak yerine yapılacak iş
        self._soru_acik = False                     # "yeni sürüm var" penceresi açık
        self._soru = None                           # o pencere (açıkken)
        self._durum_kutusu = None                   # "güncelleme indiriliyor / kuruluyor" bilgi kutusu
        self._kuruluyor = False                     # kurulum başladı (dosyalar yerine konuyor, sonra yeniden başlanacak):
                                                    # o andan sonra kapanma istekleri bekletilir, kedi adım atmaz
        self._saglam_adim = 0                       # ana döngünün sorunsuz attığı adım sayısı
        self._hata_ardarda = 0                      # ana döngünün art arda verdiği hata sayısı
        self._hata_baslangic = 0.
        self._korumali = False                      # şu anki adımı zamanlayıcı mı çağırdı (bölüm hataları yutulur)
        self._bolum_hata = {}                       # bölüm adı -> [art arda hata sayısı, ilk hatanın zamanı]
        self._tik_hatali = False                    # bu adımda bir bölüm hata verdi
        self._kurtarildi = False
        self._onay_denemesi = 0
        self._bitti = False                         # uygulama kapandı (bekleyen zamanlayıcılar artık iş yapmaz)
        self.tekil = None                           # tek kedi kilidi (main() verir): yerime yenisi açılırsa kapanırım
        self._yoklama = 0.                          # tek kedi yoklamasının ve deneme nabzının bir sonraki zamanı
        self._deneme = self._deneme_ayarlari()
        self._menu_kur()
        self._tepsi_kur()
        self.son = time.perf_counter()
        self.dunya_zamani = 0.
        self.timer = QTimer()
        self.timer.timeout.connect(self._zamanli_adim)
        qapp.screenRemoved.connect(self._ekran_kalkti)
        self.kw.guncelle()
        self.kw.show()
        self._kedi2_guncelle()
        for i in range(konuk):                      # deneme konukları: ayarlara yazılmaz
            self.kedi_ekle(KediKaydi(self, None, ad=f"Konuk {i + 1}",
                                     **{k: random.choice(v) for k, v in ayarlar.AVATAR.items()}))
        if not self.ayar["avatar_secildi"]:         # ilk açılış: kedi belirdikten sonra avatar sorulur
            QTimer.singleShot(1500, lambda: self.avatar_ac(ilk=True))
        QTimer.singleShot(int(guncelle.ONAY_SURESI * 1000), self._guncelleme_onayla)
        self.timer.start(33)

    # ------------------------------------------------------------ ölçek ve dünya
    def _olcek_kur(self):
        dpr = self.ekran.devicePixelRatio()
        k = max(1, round(self.ayar["olcek"] * dpr))     # sprite pikseli = k ekran pikseli (tam sayı, keskin)
        self.s = k / dpr                                # sprite pikseli = s mantıksal piksel
        for r in self.kayitlar:
            istenen = (r.avatar(), k, dpr, r.al("kilo"))
            e = r.sprite
            if e is None or (e.avatar, e.k, e.dpr, e.kilo) != istenen:
                r.sprite = Sprite(*istenen)
                if r.kedi is not None:
                    r.kedi.meta_guncelle(r.sprite.meta)          # tür ya da kilo değişti: boy, kare kutuları

    def _dunya_oku(self):
        s, dpr = self.s, self.ekran.devicePixelRatio()
        g, tam = self.ekran.availableGeometry(), self.ekran.geometry()
        sol, ust = g.x() / s, g.y() / s
        sag = (g.x() + g.width()) / s
        self._zemin_son = self._zemin_fiziksel(self.ekran)
        alt = (tam.y() + (self._zemin_son - tam.y()) / dpr) / s       # çalışma alanının altı ya da görev çubuğunun üstü
        kutular, kayma, yeni = [], {}, {}
        self._ham = {}
        for kimlik, l, t, r, b in pencereler.pencereler():
            self._ham[kimlik] = (l, t, r, b)
            # fiziksel piksel -> mantıksal piksel -> sprite pikseli
            k = tuple((o + (v - o) / dpr) / s for v, o in ((l, tam.x()), (t, tam.y()), (r, tam.x()), (b, tam.y())))
            kutular.append((kimlik,) + k)
            yeni[kimlik] = k
            e = self._kutular.get(kimlik)
            if e is not None and (e[0] != k[0] or e[1] != k[1]):
                kayma[kimlik] = (k[0] - e[0], k[1] - e[1])
        self._kutular = yeni
        kutular_ham = [(k,) + v for k, v in self._ham.items()]
        self.tam_ekran = tam_ekran_mi(kutular_ham, tam.x(), tam.y(), tam.x() + tam.width() * dpr, tam.y() + tam.height() * dpr,
                                      siradan={k[0] for k in kutular_ham[:3] if pencereler.buyutulmus(k[0])})
        def yer(ad, varsayilan):                  # yerleştirilen nesnenin x'i: kayıtlı oran ya da varsayılan
            if not self.ayar[ad]:
                return None
            oran = self.ayar[ad + "_yer"]
            x = sol + oran * (sag - sol) if 0 <= oran <= 1 else varsayilan
            x = max(sol + KENAR_PAYI, min(sag - KENAR_PAYI, x))
            return kenara_yasla(x, sol, sag) if ad in YASLANAN else x

        raflar = []
        varsayilan = {"kutu": (sol + sag) / 2, "agac": sag - 52, "otomat": sol + 70, "oto_kum": sol + 150,
                      "cimen": sol + 220, "somine": sol + (sag - sol) * .38, "hali": sol + (sag - sol) * .38 + 80,
                      "yastik": sol + (sag - sol) * .38 + 80, "koltuk": sol + (sag - sol) * .38 + 160}
        self.yerler = {ad: yer(ad, varsayilan[ad]) for ad in magaza.YERLESIK if self.ayar[ad]}
        for ad, raf in ESYA_RAFLARI.items():      # ağacın rafları ve koltuğun oturağı da basılabilir yerlerdir
            x = self.yerler.get(ad)
            if ad == "koltuk" and x is not None:
                raf = KOLTUK_RAF.get(koltuk_gorunusu(x, sol, sag, self.yerler.get("somine")), raf)
            if x is not None:
                raflar += [Platform((ad, i), alt - h, x + a, x + b) for i, (a, b, h) in enumerate(raf)]
                eski = self._raf_eski.get(ad)
                if eski is not None and eski != x:                 # eşya sürüklendi: üstündeki kedi de gelsin
                    for i in range(len(raf)):
                        kayma[(ad, i)] = (x - eski, 0.)
            self._raf_eski[ad] = x
        dunya = Dunya(sol, ust, sag, alt, platformlari_hesapla(kutular, sol, ust, sag, alt) + raflar)
        for taraf in (-1, 1):               # yan yana ekran varsa o kenar geçittir
            e = self._komsu(taraf)
            if e is not None:
                fark = (self._zemin_fiziksel(e) - self._zemin_fiziksel(self.ekran)) / self.sprite.k
                if -(ZIPLA_MAX - 10) <= fark <= DUS_MAX:
                    dunya.kapi[taraf] = fark
        return dunya, kayma

    # ------------------------------------------------------------ birden fazla ekran
    @staticmethod
    def _zemin_fiziksel(e):
        """Ekranın zemininin fiziksel piksel olarak y'si: çalışma alanının altı, ya da otomatik gizlenen
        görev çubuğu o an yukarıdaysa onun üst kenarı."""
        g, a, f = e.geometry(), e.availableGeometry(), e.devicePixelRatio()
        return zemin_hesapla(g.x(), g.y(), g.x() + g.width() * f, g.y() + g.height() * f,
                             g.y() + (a.y() + a.height() - g.y()) * f, pencereler.gorev_cubuklari())

    def _ekranlar(self):
        return self.qapp.screens()

    def _ekran_noktada(self, p):
        return self.qapp.screenAt(p)

    def _komsu(self, taraf):
        """Kedinin ekranının sağına (+1) ya da soluna (-1) bitişik ekran."""
        ga, fa = self.ekran.geometry(), self.ekran.devicePixelRatio()
        ust, alt = ga.y(), ga.y() + ga.height() * fa
        for e in self._ekranlar():
            g, f = e.geometry(), e.devicePixelRatio()
            if g == ga:
                continue
            if taraf > 0:
                bitisik = min(abs(g.x() - (ga.x() + ga.width() * fa)), abs(g.x() - (ga.x() + ga.width()))) <= 4
            else:
                bitisik = min(abs(g.x() + g.width() * f - ga.x()), abs(g.x() + g.width() - ga.x())) <= 4
            if bitisik and min(alt, g.y() + g.height() * f) - max(ust, g.y()) > 100:
                return e
        return None

    def _ekrana_gec(self, ekran):
        """Kediyi başka bir ekrana aktarır; ekrandaki fiziksel yeri değişmez."""
        k = self.kedi
        g, f = self.ekran.geometry(), self.ekran.devicePixelRatio()
        fx = g.x() + (k.x * self.s - g.x()) * f
        fy = g.y() + (k.y * self.s - g.y()) * f
        self.ekran = ekran
        self._olcek_kur()                   # ekranın ölçeklemesi farklıysa kareler ona göre hazırlanır
        g, f = ekran.geometry(), ekran.devicePixelRatio()
        x = (g.x() + (fx - g.x()) / f) / self.s
        y = (g.y() + (fy - g.y()) / f) / self.s
        self._kutular = {}
        self.dunya = self._dunya_oku()[0]
        self._oyuncagi_kaldir()             # oyuncak eski ekranda kalır (kutu ve ağaç kediyle gelir)
        self._olta_birak()
        self._raf_eski = {}
        k.ekran_degisti(self.dunya, x, y)
        self._yanlari_yerlestir(x + 30 * k.yon, min(y, self.dunya.alt) - 30)    # öbür kediler de peşinden gelir
        for w in self._pencereler():
            w.boyutla()
        self.dunya_zamani = 0.

    def _ekran_kalkti(self, ekran):
        """Kedinin bulunduğu ekran çıkarıldı: ana ekrana yukarıdan düşer."""
        try:
            ayni = ekran is None or ekran is self.ekran or ekran.geometry() == self.ekran.geometry()
        except RuntimeError:
            ayni = True
        if not ayni:
            return
        yeni = self.qapp.primaryScreen()
        if yeni is None:                             # (o an hiç ekran yok: uyku / bağlantı değişimi; sonra yeniden denenir)
            return
        self.ekran = yeni
        self._olcek_kur()
        self._kutular = {}
        self.dunya = d = self._dunya_oku()[0]
        self._oyuncagi_kaldir()
        k = self.kedi
        k.tutuluyor = False
        k.durum = "hava"
        k.ekran_degisti(d, (d.sol + d.sag) / 2, d.ust + 60)
        k.basla(k.d_dus, 0., 0., False, False)
        self._yanlari_yerlestir((d.sol + d.sag) / 2 + 40, d.ust + 60)
        self._olta_birak()
        for w in self._pencereler():
            w.boyutla()

    # ------------------------------------------------------------ ana döngü
    def _zamanli_adim(self):
        """Zamanlayıcının çağırdığı adım. Bir hata kediyi dondurmasın diye hatalar burada yakalanır ve kayda
        yazılır; hata saniyelerce her adımda yineleniyorsa kedi kendini bir kez yeniden başlatır."""
        gunluk.nabiz()
        self._korumali, self._tik_hatali = True, False
        try:
            self.adim()
        except Exception:
            self._adim_hatasi()
        else:
            self._hata_ardarda = 0
        finally:
            self._korumali = False

    def _bolum(self, ad, kurtar=None):
        return _Bolum(self, ad, kurtar)

    def _bolum_hatasi(self, ad, bilgi, kurtar=None):
        """Ana döngünün bir bölümü hata verdi: kayda yazılır, bölüm bu adımda atlanır. Hata saniyelerce her adımda
        yinelenirse kedi kendini bir kez yeniden başlatır."""
        import traceback
        simdi = time.monotonic()
        self._tik_hatali = True
        kayit = self._bolum_hata.setdefault(ad, [0, simdi])
        kayit[0] += 1
        n = kayit[0]
        if n <= 3 or n % 500 == 0:
            gunluk.yaz(f"ana döngünün '{ad}' bölümünde hata (art arda {n}.):")
            gunluk._ham("".join(traceback.format_exception(*bilgi)))
        if kurtar is not None:
            try:
                kurtar()
            except Exception:
                gunluk.hata(f"'{ad}' bölümü toparlanamadı:")
        if simdi - kayit[1] >= HATA_SABRI and n >= 30 and not self._cikiyor and not self._kurtarildi:
            self._kendini_kurtar()

    def _kediyi_toparla(self, r):
        """Bir kedinin adımı hata verdi: davranışı yarıda kalmış olabilir. Kedi olduğu yerden yere bırakılır ve
        baştan bir davranış seçer."""
        k, d = r.kedi, self.dunya
        k.tutuluyor = False
        k.durum = "hava"
        k.ekran_degisti(d, max(d.sol + 10, min(d.sag - 10, k.x)), max(d.ust + 10, min(d.alt, k.y)))
        k.basla(k.d_dus, 0., 0., False, False)

    def _son_kurtarma(self):
        """Kedinin kendini en son yeniden başlattığı an (ortam değişkeninden ve ayar klasöründeki kayıttan)."""
        anlar = [0.]
        try:
            anlar.append(float(os.environ.get("PIXEL_KEDI_KURTARMA", "0")))
        except ValueError:
            pass
        try:
            anlar.append(float((ayarlar.klasor() / "kurtarma.txt").read_text("ascii").strip()))
        except (OSError, ValueError):
            pass
        return max(a for a in anlar if a <= time.time() + 5)

    def _kurtarma_yaz(self):
        an = str(time.time())
        os.environ["PIXEL_KEDI_KURTARMA"] = an
        try:
            (ayarlar.klasor() / "kurtarma.txt").write_text(an, "ascii")
        except OSError:
            pass

    def _kilitlenme_kurtarici(self):
        """Bekçi çağırır (kendi iş parçacığından): ana döngü gerçekten kilitlenmiş, hiç adım atmıyor. Yeni bir kedi
        başlatılır ve bu kilitlenmiş kopya KENDİSİ kapanır (yeni kedinin onu sonlandırması gerekmez). Döngüye
        girmesin diye en çok KURTARMA_ARASI saniyede bir. Güncelleme kurulurken yapılmaz."""
        import subprocess
        if self._kuruluyor or self._bitti:
            return
        if time.time() - self._son_kurtarma() < KURTARMA_ARASI:
            gunluk.yaz("kedi yakın zamanda zaten yeniden başlatıldı; bu kez başlatılmıyor")
            return
        program, arg = acilis.parcalar()
        arg = arg + [x for x in sys.argv[1:] if x.startswith("--")]
        self._kurtarma_yaz()
        sys.audit("pixelkedi.surec", program, "kilitlenme")
        subprocess.Popen([program] + arg, close_fds=True)
        gunluk.yaz(f"kilitlenen kedinin yerine yenisi başlatıldı ({os.path.basename(program)}); bu kopya kapanıyor")
        self._kendini_kapat()

    @staticmethod
    def _kendini_kapat():
        """Süreci hemen bitirir (ana döngü kilitli olduğu için düzgün kapanış yapılamaz)."""
        os._exit(0)

    def _bekci_kapanmali(self):
        """Bekçi sorar (ana döngü adım atmıyorken): yerime yeni bir kedi açıldı mı? Açıldıysa bu kopya kendisi
        kapanır; böylece yeni kedinin, yanıt vermeyen eskisini sonlandırması gerekmez."""
        return self.tekil is not None and not self._kuruluyor and not self._bitti and self.tekil.kapanmali()

    def _adim_hatasi(self):
        simdi = time.monotonic()
        self._hata_ardarda += 1
        n = self._hata_ardarda
        if n == 1:
            self._hata_baslangic = simdi
        if n <= 3 or n % 500 == 0:
            gunluk.hata(f"ana döngüde hata (art arda {n}.):")
        if n == 30:                                      # bir saniyedir düzelmedi: ekranı ve dünyayı baştan kur
            try:
                self._ekran_kalkti(None)
            except Exception:
                gunluk.hata("ekran yeniden kurulamadı:")
        if simdi - self._hata_baslangic >= HATA_SABRI and n >= 30 and not self._cikiyor:
            self._kendini_kurtar()

    def _kendini_kurtar(self):
        """Ana döngü saniyelerdir her adımda hata veriyor: kedi donmuş görünür. Yeni kurulmuş bir sürümse denemesi
        başarısız sayılır (bir sonraki açılışta eski sürüme dönülür) ve uygulama bir kez yeniden başlatılır."""
        self._hata_baslangic = time.monotonic() + 3600.          # (bu işlev bir kez çalışır)
        self._kurtarildi = True
        try:
            if guncelle.basarisiz():
                gunluk.yaz("yeni kurulan sürüm düzgün çalışmıyor: bir sonraki açılışta eski sürüme dönülecek")
        except Exception:
            gunluk.hata("deneme başarısız diye işaretlenemedi:")
        if time.time() - self._son_kurtarma() < KURTARMA_ARASI:
            gunluk.yaz("kedi yakın zamanda zaten yeniden başlatıldı; bu kez başlatılmıyor")
            return
        gunluk.yaz("kedi kendini yeniden başlatıyor")
        self._kurtarma_yaz()
        try:
            self.yeniden_baslat()
        except Exception:
            gunluk.hata("yeniden başlatılamadı:")

    def adim(self):
        self._adim()
        if not self._tik_hatali:                     # (bir bölümü hata veren adım "sağlam" sayılmaz)
            self._saglam_adim += 1

    def _adim(self):
        simdi = time.perf_counter()
        dt, self.son = simdi - self.son, simdi
        if simdi >= self._yoklama:                   # yarım saniyede bir: yerime yeni bir kedi mi açıldı?
            self._yoklama = simdi + .5
            if self._yokla(simdi):
                return
            if self.ekran is None or not isValid(self.ekran):    # ekran nesnesi geçersiz kalmış: kedi donmasın,
                self._ekran_kalkti(None)                         # ana ekrana geçer
        with self._bolum("güncelleme"):              # (güncelleme denetimindeki bir hata kediyi durdurmasın)
            self._guncelleme_adim()
        if self._kuruluyor:                          # dosyalar yerine konuyor: yalnızca sonucu bekler
            return
        if self.halka.isVisible():                   # menü açıkken kedi olduğu yerde bekler
            return
        k = self.kedi
        if k.bitti and all(r.kedi.bitti for r in self.yanlar):       # kapanış animasyonu bitti
            self._kapanis_bitti()
            return
        for r in [r for r in self.yanlar if r.kedi.bitti]:           # gönderilen kedi puf diye gitti
            r.pencere.hide()
            r.pencere.deleteLater()
            self.yanlar.remove(r)
            tanistir(r.kedi for r in self.kayitlar)
            if self.menu_kaydi is r:
                self.menu_kaydi = self.ana
        gizli = self._gizli
        with self._bolum("gizle / göster"):
            gizli = self._gizle_goster(simdi)
        if gizli:                                    # tam ekran bir uygulama var: kedi ortada yok
            return
        p = QCursor.pos()
        with self._bolum("dünya"):                   # ekran, görev çubuğu ve pencereler (hata verirse eski dünya kalır)
            self._dunyayi_izle(simdi, p)
        s = self.s
        imlec = (p.x() / s, p.y() / s)
        for i, r in enumerate(self.kayitlar):
            with self._bolum(f"pencere denetimi {i + 1}"):
                r.pencere.kontrol(simdi)
        with self._bolum("oyuncak", self._oyuncaklari_kaldir):
            self._oyuncak_adim(dt, imlec)
        with self._bolum("eşyalar"):
            self._esyalari_aktar(simdi, dt)
        with self._bolum("kedi 1", lambda: self._kediyi_toparla(self.ana)):
            k.adim(dt, imlec, self.oyuncak, self.olta)
        for i, r in enumerate(list(self.yanlar)):    # öbür kediler: aynı dünya, aynı oyuncaklar ve eşyalar
            with self._bolum(f"kedi {i + 2}", lambda r=r: self._kediyi_toparla(r)):
                c = r.kedi
                c.kutu_x, c.agac_x, c.cimen_x = self.kutu_x, self.agac_x, k.cimen_x
                c.somine_x, c.yastik_x, c.hali_x = k.somine_x, k.yastik_x, k.hali_x
                c.adim(dt, imlec, self.oyuncak, self.olta)
                c.sesler.clear()                     # (miyv sesini yalnızca birinci kedi çıkarır)
                if c.olaylar:                        # (sevilince XP kazandırır, yüksekten düşerse götürür)
                    self._olaylar(r)
        with self._bolum("sıra ve olaylar"):
            self._sira_ve_olaylar(dt)
        kedi_pencereleri = [r.pencere for r in self.kayitlar]
        dt_siz = {id(w) for w in kedi_pencereleri + [self.iw, self.lw]}          # guncelle() işlevi süre almayanlar
        for i, w in enumerate([self.aw] + kedi_pencereleri
                              + [self.ow, self.mw, self.bw, self.fw, self.tw, self.cw, self.iw, self.hw, self.sw, self.qw,
                                 self.yw, self.nw, self.lw]):
            with self._bolum(f"çizim {i + 1}: {type(w).__name__}"):      # (ad benzersiz: sayaçlar karışmasın)
                if id(w) in dt_siz:
                    w.guncelle()
                else:
                    w.guncelle(dt)
        with self._bolum("adım aralığı"):
            ara = self._aralik()
            if ara != self.timer.interval():
                self.timer.setInterval(ara)

    def _dunyayi_izle(self, simdi, p):
        k = self.kedi
        if k.durum == "tutulan":                     # taşınırken imlecin bulunduğu ekrana geçer
            e = self._ekran_noktada(p)
            if e is not None and e is not self.ekran and e.geometry() != self.ekran.geometry():
                self._ekrana_gec(e)
        if self._zemin_fiziksel(self.ekran) != self._zemin_son:      # görev çubuğu inip kalkıyor:
            self.dunya_zamani = 0.                   # zemin ve üstündeki her şey onunla birlikte gitsin
            self._kaydi = simdi
        plat = k.platform
        # Kedi gerçek bir pencerenin üstünde mi? (Pencerenin kimliği işletim sisteminin verdiği bir sayıdır;
        # eşya raflarınınki ("agac", 0) gibi bir çifttir. Sayıyı çift gibi okumak her adımda hata verip kediyi dondururdu.)
        pencerede = plat is not None and not plat.zemin and not isinstance(plat.kimlik, tuple)
        if pencerede and pencereler.kutu(plat.kimlik) != self._ham.get(plat.kimlik):
            self.dunya_zamani = 0.                   # altındaki pencere kıpırdadı: hemen yeniden oku,
            self._kaydi = simdi                      # ve bir süre sık adım at ki takılmadan birlikte kaysın
        if simdi >= self.dunya_zamani:
            self.dunya_zamani = simdi + .5           # (okuma hata verirse her adımda yeniden denenmesin)
            self.dunya, kayma = self._dunya_oku()
            for r in self.kayitlar:
                r.kedi.dunya_guncelle(self.dunya, kayma)
            pencerede = any(c.platform is not None and not c.platform.zemin for c in self.kediler)
            pencerede = pencerede or self.oyuncak is not None
            self.dunya_zamani = simdi + (.08 if pencerede else .5)

    def _oyuncak_adim(self, dt, imlec):
        oy = self.oyuncak
        if oy is not None:
            d = self.dunya
            if oy.tutulan:
                oy.x = max(d.sol + oy.r, min(d.sag - oy.r, imlec[0]))
                oy.y = max(d.ust + oy.r, min(d.alt - oy.r, imlec[1]))
            oy.adim(min(dt, .05), d)
            if not oy.canli:                         # süresi doldu: puf!
                self.puf, self.oyuncak = [oy.x, oy.y, 0.], None
        ol = self.olta
        if ol is not None:
            ol.adim(min(dt, .05), imlec, self.dunya)
            if not ol.canli:                         # süresi doldu: tüy puf diye kaybolur
                self.puf, self.olta = [ol.x, ol.y, 0.], None

    def _oyuncaklari_kaldir(self):
        """Oyuncağın ya da oltanın adımı hata verdi: ikisi de kaldırılır (kedi yaşamaya devam eder)."""
        self._oyuncagi_kaldir()
        self._olta_birak()

    def _esyalari_aktar(self, simdi, dt):
        k = self.kedi
        k.kutu_x = self.kutu_x
        k.agac_x = self.agac_x
        k.otomat_x = self.yerler.get("otomat")
        k.otokum_x = self.yerler.get("oto_kum")
        k.cimen_x = self.yerler.get("cimen")
        k.somine_x, k.yastik_x, k.hali_x = (self.yerler.get(ad) for ad in ("somine", "yastik", "hali"))
        if k.somine_x is not None:                   # alev: kare kare oynar, parlaklığı düzensiz titreşir
            self.ates_kare = int(simdi * 9) % 6
            f = .5 + .25 * math.sin(simdi * 7.3) + .15 * math.sin(simdi * 13.1 + 1.3) + .1 * math.sin(simdi * 29.7 + .4)
            self.ates = round((.7 + .3 * f) * 8) / 8
        self._cimen_yenmis = max(0., self._cimen_yenmis - dt)
        self._otomat_bos = max(0., self._otomat_bos - dt)
        self._otokum_temiz = max(0., self._otokum_temiz - dt)

    def _sira_ve_olaylar(self, dt):
        k = self.kedi
        kutuda = any(c.kutuda for c in self.kediler)
        if kutuda != self._kutu_onde:                # kutunun içindeyken kutu kedinin önünde çizilir
            self._kutu_onde = kutuda
            (self.bw if kutuda else self.kw).raise_()
        yastikta = any(c.yastikta for c in self.kediler)
        if yastikta != self._yastik_onde:            # yastıkta yatarken yastığın önü patilerini örter
            self._yastik_onde = yastikta
            if yastikta:
                self.yw.raise_()
            else:
                self.kedileri_one_al()
        if k.kumda != self._kum_onde:                # kumun içindeyken kap patilerinin önünde çizilir
            self._kum_onde = k.kumda
            (self.kw if not k.kumda else self.tw if k.kum is None else self.nw).raise_()
        if k.olaylar:
            self._olaylar(self.ana)
        if k.gecis is not None:                      # kedi ekranın kenarından komşu ekrana geçiyor
            komsu = self._komsu(k.gecis)
            if komsu is not None:
                self._ekrana_gec(komsu)
        if k.sesler:
            if self.ayar["ses"]:
                self.ses.cal()
            k.sesler.clear()
        if self.puf is not None:
            self.puf[2] += dt
            if self.puf[2] * PUF_FPS >= PUF_KARE:
                self.puf = None

    def _gizle_goster(self, simdi):
        """Tam ekran uygulama açıkken pencereleri gizler; kapanınca kedi puf diye geri gelir."""
        if self._gizli:                              # gizliyken yalnızca pencereleri yoklamayı sürdür
            if simdi >= self.dunya_zamani:
                self.dunya = self._dunya_oku()[0]
                for c in self.kediler:
                    c.dunya_guncelle(self.dunya)
                self.dunya_zamani = simdi + .5
        gizle = bool(self._elle_gizli or (self.ayar["tam_ekran_gizle"] and self.tam_ekran
                                          and not self.kedi.kapaniyor and self.kedi.durum != "tutulan"))
        if gizle != self._gizli:
            self._gizli = gizle
            if gizle:
                self._oyuncagi_kaldir()
                self._olta_birak()
                for w in self._pencereler():
                    w.hide()
                self.timer.setInterval(500)
            else:
                for r in self.kayitlar:
                    r.kedi.efektler.append(["bpuf", 0., 2., 0., 0., PUF_KARE / PUF_FPS])
                    r.pencere._imza = None
                    r.pencere.show()
        return self._gizli

    def _aralik(self):
        """Bir sonraki adıma kadar beklenecek süre (ms): hareket yoksa seyrek çalış."""
        if self.son - self._kaydi < .5:              # altındaki pencere taşınıyor
            return 8
        if self.olta is not None:                    # ip akıcı sallansın
            return 16
        ara = min(self._kedi_araligi(r.kedi, r.pencere) for r in self.kayitlar)
        if "somine" in self.yerler:                  # alev saniyede en az dokuz kez titreşsin
            ara = min(ara, 110)
        if any(w.mesgul() for w in (self.hw, self.sw, self.qw, self.yw)):
            ara = min(ara, 33)
        return ara

    def _kedi_araligi(self, k, w):
        if (self.oyuncak is not None or self.puf is not None or k.durum != "yer" or k.anim in HAREKETLI
                or k.donus is not None
                or k.efektler or k.kirinti or w.basili or self.mw.mesgul()
                or self.bw.mesgul() or self.aw.mesgul() or self.fw.mesgul() or self.tw.mesgul() or self.cw.mesgul()
                or self._otokum_temiz > 0 or self.ow.belir is not None
                or self.nw.mesgul() or k.kapaniyor):
            return 33
        kare = 1000 / k.meta[k.anim]["fps"]
        ust = 170 if k.uyuyor else 100
        if not k.platform.zemin:                     # pencere üstünde: taşınmayı çabuk fark etsin
            ust = 50
        return int(kare / math.ceil(kare / ust))

    # ------------------------------------------------------------ eylemler
    def _pencereler(self):
        ortak = (self.aw, self.kw, self.ow, self.mw, self.bw, self.fw, self.tw, self.cw, self.nw, self.lw,
                 self.iw, self.hw, self.sw, self.qw, self.yw)
        return ortak + tuple(r.pencere for r in self.yanlar)

    # ------------------------------------------------------------ kediler
    @property
    def kedi(self):
        return self.ana.kedi

    @property
    def sprite(self):
        return self.ana.sprite

    @property
    def kw(self):
        return self.ana.pencere

    @property
    def kayitlar(self):
        """Ekrandaki bütün kedilerin kayıtları; birinci kedi başta."""
        return [self.ana] + self.yanlar

    @property
    def kediler(self):
        return [r.kedi for r in self.kayitlar if r.kedi is not None]

    @property
    def ikinci(self):
        """İkinci kedinin kaydı (yanında değilse None)."""
        return next((r for r in self.yanlar if r.ek == "2"), None)

    @property
    def kedi2(self):
        r = self.ikinci
        return r.kedi if r is not None else None

    @property
    def menu_kedisi(self):
        return self.menu_kaydi.kedi

    def kedi_ekle(self, r):
        """Kaydı verilen kediyi ekrana getirir: birinci kedinin yakınında puf diye belirir."""
        r.sprite = Sprite(r.avatar(), self.sprite.k, self.sprite.dpr, r.al("kilo"))
        r.kedi = c = Kedi(r.sprite.meta, self.dunya, ayar=self.ayar, yardimci=True, kilo=r.al("kilo"),
                          sevme_sn=r.al("sevme_sn"))
        d, k = self.dunya, self.kedi
        yon = 1 if k.x < (d.sol + d.sag) / 2 else -1                 # ekranın geniş tarafına doğru sıralanırlar
        c.x = max(d.sol + 40, min(d.sag - 40, k.x + yon * 60 * (len(self.yanlar) + 1)))
        r.pencere = KediPenceresi(self, r)
        self.yanlar.append(r)
        tanistir(self.kediler)
        r.pencere.guncelle()
        r.pencere.show()
        return r

    def _kedi2_guncelle(self):
        """Ayara göre ikinci kediyi getirir (puf diye belirir) ya da gönderir (puf diye gider)."""
        ister = bool(self.ayar["kedi2"]) and magaza.acik_mi(self.ayar, "kedi2")
        r = self.ikinci
        if ister and r is None:
            self.kedi_ekle(KediKaydi(self, "2"))
        elif not ister and r is not None:
            r.kedi.kapan()                           # top olup puf diye gider; bitince adim() kaldırır

    def _yanlari_yerlestir(self, x, y):
        """Ekran ya da boyut değişti: öbür kediler yeni dünyada (x, y) çevresinden yere düşer."""
        d = self.dunya
        for i, r in enumerate(self.yanlar):
            c = r.kedi
            c.tutuluyor = False
            c.durum = "hava"
            c.ekran_degisti(d, max(d.sol + KEN, min(d.sag - KEN, x + 34 * i)), max(d.ust + 40, min(d.alt, y)))
            c.basla(c.d_dus, 0., 0., False, False)

    def _yonlu(self, ad, capraz, duz, yan):
        """Şömine ve koltuk için: (x, y, çizim, yatay çevrilmiş mi). Görünüş ekrandaki yere göre seçilir."""
        x = self.yerler.get(ad)
        if x is None:
            return None
        d = self.dunya
        if ad == "koltuk":                           # şömine yakındaysa koltuk ona döner
            g = koltuk_gorunusu(x, d.sol, d.sag, self.yerler.get("somine"))
        else:
            g = gorunus(x, d.sol, d.sag)
        cizim = duz if g == "orta" else yan if g.endswith("kenar") else capraz
        return x, d.alt, cizim, g.startswith("sag")

    def kedileri_one_al(self):
        """Arkada durması gereken bir eşya göründü: kediler yeniden öne alınır; o an kedinin önünde
        durması gerekenler (içine girdiği kutu, kum, yastık, mama kabı, oyuncak, olta) de onların önüne."""
        for r in self.kayitlar:
            if r.pencere.isVisible():
                r.pencere.raise_()
        k = self.kedi
        onde = [self.ow, self.lw]
        if self._kutu_onde:
            onde.append(self.bw)
        if self._kum_onde:
            onde.append(self.tw if k.kum is None else self.nw)
        if self._yastik_onde:
            onde.append(self.yw)
        if k.mama is not None:
            onde.append(self.mw)
        for w in onde:
            if w.isVisible():
                w.raise_()

    def esya_isigi(self, x):
        """Şöminenin x'teki bir eşyaya vurduğu ışık: (ateş hangi yanında: ±1, düzey 0..8)."""
        sx = self.yerler.get("somine")
        if sx is None or self._gizli or not self.sw.isVisible() or self.sw.mesgul():
            return 0, 0
        dx = sx - x
        duzey = round(min(1., max(0., 1 - abs(dx) / ESYA_ATES_UZAK) * 1.3) * self.ates * 8)
        return (1 if dx >= 0 else -1, duzey) if duzey and abs(dx) > 6 else (0, 0)

    def ates_isigi(self, k):
        """Şöminenin kediye vurduğu ışık: (ateş kedinin hangi yanında: ±1, düzey 0..8)."""
        sx = self.yerler.get("somine")
        if sx is None or self._gizli or not self.sw.isVisible():
            return 0, 0
        dx = sx - k.x
        yakinlik = max(0., 1 - abs(dx) / ATES_UZAK) * max(0., 1 - abs(self.dunya.alt - k.y) / 80)
        duzey = round(min(1., yakinlik * 1.25) * self.ates * 8)
        return (1 if dx >= 0 else -1, duzey) if duzey else (0, 0)

    def _olaylar(self, kayit):
        """Bir kedinin haberleri: XP kazancı / kaybı, kilo değişimi, çimenin kemirilmesi."""
        kedi = kayit.kedi
        olaylar = list(kedi.olaylar)                 # önce boşaltılır: biri işlenirken hata olursa aynı olaylar (aynı XP)
        kedi.olaylar.clear()                         # her adımda yeniden işlenmesin
        for olay in olaylar:
            if olay[0] == "xp":                      # besleme, kaka temizliği, otomatlar ya da düşme cezası
                magaza.xp_ekle(self.ayar, olay[1])
                self.son_xp = olay[1]
                if olay[2] == "kaka":
                    self.nw.xp = 0.
                elif olay[2] == "otomat":            # yemlik boşaldı; biraz sonra yeniden dolar
                    self._otomat_bos = 25.
                elif olay[2] == "oto_kum":           # tuvalet kendini temizliyor
                    self._otokum_temiz = 2.5
            elif olay[0] == "kilo":                  # şişmanladı / zayıfladı: çizimi değişir, kaydedilir
                kayit.yaz("kilo", olay[1])
                self._olcek_kur()
                kayit.pencere._imza = None
            elif olay[0] == "cimen":
                self._cimen_yenmis = CIMEN_ARASI
        self._sevme_kaydet()
        ayarlar.kaydet(self.ayar)

    def _sevme_kaydet(self):
        """Bir sonraki sevme XP'sine doğru birikmiş süre de saklanır: kapatıp açınca kaldığı yerden sayar."""
        for r in self.kayitlar:
            r.yaz("sevme_sn", round(r.kedi.sevme_sn, 1))

    @property
    def kutu_x(self):
        return self.yerler.get("kutu")

    @property
    def agac_x(self):
        return self.yerler.get("agac")

    def _nesne(self, ad, cizim):
        x = self.yerler.get(ad)
        return None if x is None else (x, self.dunya.alt, cizim)

    def mama_ver(self):
        """Kediyi elle besle: karnı açsa yanına mama kabı konur, bitirince XP kazanılır."""
        self.kedi.besle()

    def magaza_ac(self, ad):
        if magaza.ac(self.ayar, ad):
            ayarlar.kaydet(self.ayar)

    def _olta_birak(self):
        if self.olta is not None:
            self.olta.canli = False
            self.olta = None

    def _oyuncagi_kaldir(self, puf=False):
        """Oyuncağı ortadan kaldırır. Kaldırılan oyuncak "canlı" olmaktan çıkar: artık adım atmayacağı için kedi
        onunla oynamayı sürdürürse sonsuza kadar aynı davranışta kalırdı."""
        oy, self.oyuncak = self.oyuncak, None
        self.puf = [oy.x, oy.y, 0.] if (puf and oy is not None) else None
        if oy is not None:
            oy.canli = False

    def olta_ac_kapa(self):
        """Tüylü olta: imleç oltaya dönüşür; yeniden seçilince bırakılır."""
        if self.olta is not None:
            self.puf = [self.olta.x, self.olta.y, 0.]
            self._olta_birak()
            return
        if not magaza.acik_mi(self.ayar, "olta"):
            return
        if self.oyuncak is not None:
            self.oyuncak.canli = False
        p = QCursor.pos()
        self.olta = Olta(p.x() / self.s, p.y() / self.s, OLTA_OMRU)

    def nesne_x(self, ad):
        return self.yerler.get(ad)

    def yerlestir(self, ad, x):
        """Yerleştirilmiş bir öge sürükleniyor: zemin boyunca x'e taşınır."""
        d = self.dunya
        x = max(d.sol + KENAR_PAYI, min(d.sag - KENAR_PAYI, x))
        self.ayar[ad + "_yer"] = (x - d.sol) / (d.sag - d.sol)
        if ad in YASLANAN:                           # kenara kadar sürüklendiyse kenara yaslanır (yandan görünür)
            x = kenara_yasla(x, d.sol, d.sag)
        self.yerler[ad] = x
        if ad == "yastik":                           # üstünde yatan kedi yastıkla birlikte gelir
            for c in self.kediler:
                if c.yastikta:
                    c.x = x
        if ad in ESYA_RAFLARI or ad == "somine":     # (şömine taşınınca koltuk dönebilir: oturağı da yenilensin)
            self.dunya_zamani = 0.                   # raflar yeni yerine taşınsın (üstündeki kediyle birlikte)
            self._kaydi = self.son

    def yer_kaydet(self):
        ayarlar.kaydet(self.ayar)

    def yerlesik_ac_kapa(self, ad):
        """Kutu, ağaç, mama otomatı ya da otomatik tuvaleti yere koyar / kaldırır.
        İlk konuşta kedinin yakınına gelir; sonra sürüklenerek yerleştirilir ve yeri hatırlanır."""
        if not magaza.acik_mi(self.ayar, ad):
            return
        if not self.ayar[ad] and not (0 <= self.ayar[ad + "_yer"] <= 1):
            k, d = self.kedi, self.dunya             # kedinin yakınında, başka ögenin üstüne gelmeyen ilk boş yer
            adaylar = [k.x + yon * uz for uz in (70, 130, 190, 250, 310) for yon in (k.yon, -k.yon)]
            adaylar = [x for x in adaylar if d.sol + 40 <= x <= d.sag - 40] or [(d.sol + d.sag) / 2]
            bos = [x for x in adaylar if all(abs(x - o) >= 56 for o in self.yerler.values())]
            self.ayar[ad + "_yer"] = ((bos or adaylar)[0] - d.sol) / (d.sag - d.sol)
        self.ayarla(ad, not self.ayar[ad])
        self.dunya_zamani = 0.                       # (ağacın rafları hemen eklensin / kalksın)

    def kutu_ac_kapa(self):
        self.yerlesik_ac_kapa("kutu")

    def agac_ac_kapa(self):
        self.yerlesik_ac_kapa("agac")

    def kaldir(self, ad):
        """Çarpıya tıklandı: öge puf diye kalkar. (Otomatik tuvalet kalkınca eski kum yeniden gelmeye başlar.)"""
        if self.ayar.get(ad):
            self.ayarla(ad, False)
            self.dunya_zamani = 0.

    def oge_getir(self, ad):
        """Mağazada açık bir ögeye tıklandı: masaüstünde puf diye belirir."""
        if not magaza.acik_mi(self.ayar, ad):
            return
        if ad in OYUNCAKLAR:
            self.ayarla("oyuncak", ad)
            self.oyuncak_firlat()
        elif ad == "olta":
            if self.olta is None:
                self.olta_ac_kapa()
        elif ad == "kedi2":                          # ikinci kedi: gelir / gider
            self.ayarla("kedi2", not self.ayar["kedi2"])
            self._kedi2_guncelle()
        elif not self.ayar[ad]:                      # yere konan ögeler: yoksa konur
            self.yerlesik_ac_kapa(ad)
        else:                                        # zaten yerdeyse yeniden puf diye belirir
            {"kutu": self.bw, "agac": self.aw, "otomat": self.fw, "oto_kum": self.tw, "cimen": self.cw,
             "yastik": self.yw, "hali": self.hw, "koltuk": self.qw, "somine": self.sw}[ad].belir = 0.

    def oyuncak_firlat(self):
        k, d, r = self.kedi, self.dunya, random
        self._olta_birak()
        self._oyuncagi_kaldir(puf=True)              # önceki oyuncak puf diye gider (ve "canlı" olmaktan çıkar)
        x = max(d.sol + 10, min(d.sag - 10, k.x + k.yon * 24))
        y = max(d.ust + 10, k.y - 34)
        self.oyuncak = Oyuncak(self.ayar["oyuncak"], x, y, r.choice((-1, 1)) * r.uniform(120, 260),
                               -r.uniform(220, 320), omur=float(self.ayar["oyuncak_omru"]))
        self.ow._imza = None
        self.ow.belir = 0.                           # puf bulutunun içinden fırlar

    def avatar_ac(self, ilk=False):
        """Avatar düzenleyiciyi açar: menünün açıldığı kedinin (ilk açılışta birinci kedinin) adı ve görünüşü."""
        if getattr(self, "_avatar_acik", False) or self._cikiyor:
            return
        r = self.ana if ilk else self.menu_kaydi
        self._avatar_acik = True
        try:
            d = AvatarPenceresi(r.avatar(), r.al("ad"), ilk=ilk)
            gunluk.beklet()
            tamam = bool(d.exec())
        finally:
            self._avatar_acik = False
        self.ayar["avatar_secildi"] = True           # vazgeçilse de bir daha kendiliğinden sorulmaz
        if tamam and r in self.kayitlar:
            for k, v in zip(ayarlar.AVATAR, d.avatar):
                r.yaz(k, v)
            r.yaz("ad", d.ad_metni())
            self._olcek_kur()                        # görünüş değişti: çizim (ve boy, mizaç) yenilenir
            r.pencere._imza = None
            r.pencere.ad_goster()                    # yeni ad hemen bir kez görünür; sonra yine dakikada bir
            self.tepsi_ikonu()
        ayarlar.kaydet(self.ayar)

    def olcek_sec(self, olcek):
        eski = self.s
        self.ayar["olcek"] = olcek
        self._olcek_kur()
        k = self.kedi
        k.x, k.y = k.x * eski / self.s, k.y * eski / self.s
        self._kutular = {}
        self.dunya = self._dunya_oku()[0]
        k.dunya = self.dunya
        k.tutuluyor = False
        k.durum, k.platform = "hava", None            # yeni boyutta yerine yeniden konsun
        k.x = max(self.dunya.sol + KEN, min(self.dunya.sag - KEN, k.x))
        k.y = max(self.dunya.ust + 40, min(self.dunya.alt, k.y))
        k.basla(k.d_dus, 0., 0., False, False)
        if self.yanlar:
            self._yanlari_yerlestir(k.x + 40, k.y)
        if self.oyuncak is not None:
            self.oyuncak.canli = False
        k.mama = None
        self._olta_birak()
        self._raf_eski = {}
        for w in self._pencereler():
            w.boyutla()
        ayarlar.kaydet(self.ayar)

    def guncelleme_kipi(self, kip):
        """Güncelleme kipini değiştirir. Kurulum programıyla kurulan kedide "kendiliğinden kur" (kedinin kendi
        dosyalarını değiştirmesi) ancak ne olduğu söylenip onay alınarak açılır."""
        if kip not in guncelle.KIPLER or kip == self.ayar["guncelleme"]:
            return
        if kip == "otomatik" and guncelle.kurulum_bicimi() == "kurulum" and not self.ayar["kendi_kur_onay"]:
            if not self._mesaj(dil.t("kendi_kur_uyari"), soru=True):
                return
            self.ayarla("kendi_kur_onay", True)
        self.ayarla("guncelleme", kip)

    def ayarla(self, anahtar, deger):
        if anahtar == "oyuncak" and not magaza.acik_mi(self.ayar, deger):
            return                                   # henüz mağazadan açılmamış
        self.ayar[anahtar] = deger
        for c in self.kediler:
            c.ayar[anahtar] = deger
        ayarlar.kaydet(self.ayar)

    def ses_ayarla(self, acik):
        self.ayarla("ses", bool(acik))
        if acik:
            self.ses.cal()                # açınca bir kez duyulsun

    def dil_sec(self, kod):
        self.ayarla("dil", dil.ayarla(kod))
        self.kw._imza = None              # baş üstündeki yazılar da değişir

    def halka_ac(self, kedi=None):
        """Halka menüyü kedinin üstünde açar. kedi: sağ tıklanan kedi (uyut ve tür seçimi ona uygulanır)."""
        # menü kendi kedilerimizden birine aittir; bir konuğa sağ tıklanınca birinci kedinin menüsü açılır
        self.menu_kaydi = next((r for r in self.kayitlar if r.kedi is kedi and not r.konuk), self.ana)
        g = next((r for r in self.kayitlar if r.kedi is kedi), self.menu_kaydi).pencere.geometry()
        for r in self.kayitlar:                      # (sol tuş basılıyken menü açıldıysa tuşun bırakılması gelmez)
            r.pencere.tutmayi_birak()
        self.halka.ac(QPoint(g.x() + g.width() // 2, g.y() + int(g.height() * .68)))

    def uyut_uyandir(self):
        k = self.menu_kedisi
        if k.uyuyor:
            k.uyandir()
        else:
            k.uyut()

    def acilis_ayarla(self, ac):
        acilis.ayarla(ac)

    def ses_sec(self):
        """Kullanıcının kendi WAV dosyasını miyv sesi yapar."""
        gunluk.beklet()                              # (işletim sisteminin penceresi ana döngüyü durdurabilir)
        yol, _ = QFileDialog.getOpenFileName(None, dil.t("ses_sec"), "", dil.t("ses_dosyasi"))
        if yol:
            try:
                self.ses.ozel.parent.mkdir(parents=True, exist_ok=True)
                shutil.copyfile(yol, self.ses.ozel)
            except OSError:
                return
            self.ses.yenile()
            self.ses.cal()

    def ses_varsayilan(self):
        try:
            self.ses.ozel.unlink()
        except OSError:
            pass
        self.ses.yenile()
        self.ses.cal()

    def cik(self):
        """Kedi top olup puf diye kaybolur, sonra uygulama kapanır."""
        if self._kuruluyor:                          # dosyalar yerine konurken çıkılmaz (yarım kalmasın)
            return
        self._sevme_kaydet()
        ayarlar.kaydet(self.ayar)
        if self._cikiyor or self._gizli:             # ikinci kez istenirse ya da kedi zaten ortada yoksa hemen
            self._kapanis_bitti()
            return
        self._cikiyor = True
        self._oyuncagi_kaldir()
        self._olta_birak()
        for c in self.kediler:
            c.kapan()
        self.timer.setInterval(33)

    def _yokla(self, simdi):
        """Yerime yeni bir kedi açıldıysa hemen kapanır (True döner). Derleme makinesindeki denemeler için
        nabız dosyasını yazar ve istenirse takılmayı taklit eder."""
        if self.tekil is not None and self.tekil.kapanmali() and not self._kuruluyor:
            gunluk.yaz("yerime yeni bir kedi açıldı: kapanıyorum")
            self._sevme_kaydet()
            ayarlar.kaydet(self.ayar)
            self._bitir()
            return True
        d = self._deneme
        k = self.kedi
        pencerede = k.platform is not None and not k.platform.zemin and not isinstance(k.platform.kimlik, tuple)
        if d["pencere"] and not pencerede and not k.gorunmez and k.durum == "yer":
            for p in self.dunya.platformlar:             # (deneme: kedi gerçek bir pencerenin üstüne konur)
                if not p.zemin and not isinstance(p.kimlik, tuple):
                    k.x, k.y, k.vx, k.vy, k.platform = (p.x0 + p.x1) / 2, p.y, 0., 0., p
                    break
        if d["nabiz"]:
            d["sayac"] += 1
            try:
                with open(d["nabiz"], "w", encoding="utf8") as f:
                    f.write(f'{{"sayac": {d["sayac"]}, "soru": {str(self._soru_acik).lower()}, "surum": "{SURUM}", '
                            f'"pencerede": {str(pencerede).lower()}, '
                            f'"hata": {self._hata_ardarda + sum(v[0] for v in self._bolum_hata.values())}}}')
            except OSError:
                pass
        if d["takil"] and simdi - d["baslangic"] > d["takil"]:
            time.sleep(3600)                             # (deneme: yanıt vermeyen kedi)
        return False

    @staticmethod
    def _deneme_ayarlari():
        """Deneme kancalarının ayarları. Kancalar yalnızca derleme makinesindeki denemeler içindir ve ayrı bir
        modüldedir (kedi/deneme.py); o modül kullanıcıya giden kurulumda yoktur. Yoksa kancaların hepsi kapalıdır:
        ortam değişkenleri kurulu bir kedide hiçbir şeyi değiştiremez."""
        try:
            from . import deneme
            return deneme.ayarlar()
        except ImportError:
            return dict(nabiz="", yanit="", takil=0., baslangic=time.perf_counter(), sayac=0, pencere=False, adres="")

    def _kapanis_bitti(self):
        """Kediler puf diye gitti: uygulama kapanır; bekleyen bir güncelleme varsa önce o kurulur."""
        is_, self._kapanista = self._kapanista, None
        (is_ or self._bitir)()

    # ------------------------------------------------------------ güncelleme
    def _guncelleme_adim(self):
        """Her adımda: zamanı geldiyse yeni sürümü denetletir, iş parçacığından gelen sonucu işler."""
        g = self.gun
        if time.monotonic() >= g["sonraki"] and self.ayar["guncelleme"] != "kapali":
            self.guncelleme_denetle()
        bekleyen = g.get("bekleyen_soru")
        if bekleyen and time.monotonic() >= bekleyen and not self._gizli and not getattr(self, "_avatar_acik", False):
            g["bekleyen_soru"] = None                    # (kedi gizliyken ya da avatar seçilirken ertelenmişti)
            QTimer.singleShot(0, self.guncelleme_sor)
        try:
            tur, veri = g["sonuc"].get_nowait()
        except queue.Empty:
            return
        # Pencereler ve iletiler buradan doğrudan açılmaz: bu işlev kedinin zamanlayıcısının içinde çalışır ve
        # açılan pencere kapanana kadar zamanlayıcı bir daha çalışmaz (kedi donar). Bir sonraki olay turuna bırakılır.
        T = dil.t
        elle, g["elle"] = g["elle"], False
        if tur in ("kuruldu", "kurulamadi"):             # dosyalar yerine kondu (ya da konamadı, geri alındı)
            if tur == "kurulamadi":                      # hiçbir şey değişmedi: eski sürümle yeniden açılır
                g["durum"] = f"kurulamadı: {veri}"       # (sürüm ertelendi: hemen yeniden denenmez, sorulmaz)
                os.environ["PIXEL_KEDI_KURULAMADI"] = "1"
            gunluk.yaz(f"güncelleme {'kuruldu' if tur == 'kuruldu' else 'KURULAMADI'}: {veri}; yeniden başlatılıyor")
            self.yeniden_baslat()
            return
        if tur == "hata":
            g["durum"] = f"hata: {veri}"
            gunluk.yaz("güncelleme hatası:", veri)
            if self._durum_kutusu is not None and self._durum_kutusu.isVisible():
                self._durum_gizle()                      # kullanıcı "Kur" demişti: indirilemediğini bilsin
                self.tepsi.showMessage("Pixel Kedi", T("guncelleme_indirilemedi"), self.tepsi.icon(), 10000)
            if elle:
                QTimer.singleShot(0, lambda: self._mesaj(f"{T('guncelleme_hata')}\n{veri}"))
        elif tur == "bilgi" and veri is None:
            g["durum"] = f"güncel ({SURUM})"
            if elle:
                QTimer.singleShot(0, lambda: self._mesaj(T("guncel").format(SURUM)))
        elif tur == "bilgi":
            g["bilgi"], g["durum"] = veri, f"yeni sürüm var: {veri['surum']}"
            gunluk.yaz(f"yeni sürüm var: {veri['surum']} (kip: {self.ayar['guncelleme']}, elle: {elle})")
            if not elle and guncelle.ertelendi(veri["surum"]):       # yakın zamanda kurulamadı: bekletilir
                g["durum"] = f"yeni sürüm var: {veri['surum']} (kurulamamıştı; sonra yeniden denenecek)"
                gunluk.yaz(g["durum"])
            elif guncelle.KURULABILIR and self.ayar["guncelleme"] == "otomatik" and not elle:
                self._guncelleme_indir()
            elif elle or not g["soruldu"]:
                g["soruldu"] = True
                QTimer.singleShot(0, self.guncelleme_sor)
        elif tur == "hazir":
            self._guncelleme_kur(*veri)
        elif tur == "kurulum_gerekli":                   # bu sürüm ancak yeni kurulum programıyla kurulur
            g["durum"] = f"yeniden kurulum gerekiyor: {g['bilgi']['surum']}"
            gunluk.yaz(g["durum"])
            self._durum_gizle()
            if elle or not g["kurulum_soruldu"]:
                g["kurulum_soruldu"] = True
                QTimer.singleShot(0, lambda: self.guncelleme_sor(yeniden_kurulum=True))

    def _guncelleme_is(self, is_):
        g = self.gun
        if g["is_"] is not None and g["is_"].is_alive():
            return False
        g["is_"] = threading.Thread(target=is_, daemon=True)
        g["is_"].start()
        return True

    def guncelleme_denetle(self, elle=False):
        """Yeni sürüm var mı diye bakar (arka planda). elle: kullanıcı istedi; sonuç her durumda bildirilir."""
        g = self.gun
        g["sonraki"] = time.monotonic() + guncelle.DENETIM_ARASI

        def is_():
            try:
                g["sonuc"].put(("bilgi", guncelle.denetle()))
            except Exception as e:                       # ağ yok, engelli...: sessizce geçilir, sonra yeniden denenir
                g["sonuc"].put(("hata", str(e)))

        if self._guncelleme_is(is_):
            g["elle"] = elle

    def guncelleme_sor(self, yeniden_kurulum=False):
        """Bulunan yeni sürüm için kur / sonra diye sorar. Tam ekran bir şey açıkken ya da kedi gizliyken bekler.
        yeniden_kurulum: sürüm kendiliğinden kurulamıyor; yalnızca kurulum programının sayfası açılır.
        Pencere kipsizdir: açıkken kedi yaşamaya ve tıklamalara yanıt vermeye devam eder; yanıt gelince
        `_guncelleme_yanit` çalışır. (İç içe olay döngüsü açılmaz.)"""
        g = self.gun
        if g["bilgi"] is None or self._cikiyor or self._soru_acik or self._kuruluyor:
            return
        if self._gizli or getattr(self, "_avatar_acik", False):
            g["bekleyen_soru"] = time.monotonic() + 5.   # uygun olunca sorulur (ağa yeniden çıkılmaz)
            return
        g["soruldu"] = True
        # Kurulum programıyla kurulan kedi "önce sor" kipinde kendi dosyalarını değiştirmez: pencere kurulum
        # programını indirmeyi önerir (guncelle.kendi_kurar).
        d = GuncellemePenceresi(g["bilgi"], self.sprite, kurulabilir=guncelle.kendi_kurar(self.ayar["guncelleme"]),
                                yeniden_kurulum=yeniden_kurulum)
        d.setModal(False)
        d.setAttribute(Qt.WA_ShowWithoutActivating)      # yazı yazan birinin elinin altına girip Enter'ı kapmasın
        d.finished.connect(lambda sonuc, d=d: self._guncelleme_yanit(d, bool(sonuc)))
        if self._deneme["yanit"]:                        # (deneme: pencere birkaç saniye açık kalır, sonra yanıtlanır)
            QTimer.singleShot(DENEME_YANIT_MS, d.accept if self._deneme["yanit"] == "kur" else d.reject)
        self._soru, self._soru_acik = d, True
        gunluk.yaz(f"soruldu: {g['bilgi']['surum']} kurulsun mu?")
        d.show()

    def _guncelleme_yanit(self, d, tamam):
        """Soru penceresi kapandı: Kur (tamam) ya da Sonra."""
        if d is not self._soru:
            return
        self._soru, self._soru_acik = None, False
        kurulabilir, hep, adres = d.kurulabilir, d.hep, d.adres
        d.deleteLater()
        gunluk.yaz("yanıt:", ("kur" if kurulabilir else "indir") if tamam else "sonra")
        if not tamam or self._cikiyor:
            return
        if not kurulabilir:                              # kurulum programı (ya da sayfası) tarayıcıda açılır;
            self._adres_ac(adres)                        # kedi kendi dosyalarına dokunmaz
            return
        if hep:
            self.ayarla("guncelleme", "otomatik")
        self._guncelleme_indir(goster=True)

    def _adres_ac(self, adres):
        """Adresi kullanıcının tarayıcısında açar (kurulum programının indirilmesi için). Tarayıcı ayrı bir iş
        parçacığından başlatılır: Windows'ta başlatma dönene kadar çağıran beklerdi; antivirüs araya girerse
        (.exe indiren bir adres) saniyeler sürebilir ve o sırada kedi donardı."""
        gunluk.yaz("tarayıcıda açılıyor:", adres)
        sys.audit("pixelkedi.adres", adres)
        if self._deneme["adres"]:                        # (deneme: tarayıcı açılmaz, adres dosyaya yazılır)
            try:
                with open(self._deneme["adres"], "w", encoding="utf8") as f:
                    f.write(adres)
            except OSError:
                pass
            return

        def ac():
            try:
                tarayicida_ac(adres)
            except Exception:
                gunluk.hata("tarayıcı açılamadı:")

        threading.Thread(target=ac, name="tarayici", daemon=True).start()

    def _durum_goster(self, anahtar):
        """Ekranın köşesinde küçük bir bilgi kutusu: "güncelleme indiriliyor / kuruluyor"."""
        try:
            if self._durum_kutusu is None:
                self._durum_kutusu = GuncellemeDurumu(self.sprite)
            self._durum_kutusu.goster(dil.t(anahtar))
        except Exception:                                # (bilgi kutusu güncellemeyi engellemesin)
            gunluk.hata("bilgi kutusu gösterilemedi:")

    def _durum_gizle(self):
        if self._durum_kutusu is not None:
            self._durum_kutusu.hide()

    def _guncelleme_indir(self, goster=False):
        """Yeni sürümü arka planda indirir ve doğrular. goster: kullanıcı "Kur" dedi; ne olduğu ekranda yazar."""
        g = self.gun

        def is_():
            try:
                g["sonuc"].put(("hazir", guncelle.indir_ve_hazirla()))
            except guncelle.YenidenKurulumGerekli:
                g["sonuc"].put(("kurulum_gerekli", None))
            except Exception as e:
                g["sonuc"].put(("hata", f"{type(e).__name__}: {e}"))

        if self._guncelleme_is(is_):
            g["durum"] = f"indiriliyor: {g['bilgi']['surum']}"
            gunluk.yaz(g["durum"])
            if goster:
                self._durum_goster("guncelleme_indiriliyor")

    def _guncelleme_kur(self, bilgi, hazir):
        """İndirilip doğrulanmış sürümü kurar: kediler puf diye gider, dosyalar değişir, uygulama yeniden açılır."""
        if self._cikiyor or self._kuruluyor:
            return
        self.gun["durum"] = f"kuruluyor: {bilgi['surum']}"
        gunluk.yaz("indirildi ve doğrulandı;", self.gun["durum"])
        self._durum_goster("guncelleme_kuruluyor")
        self._kapanista = lambda: self._guncelleme_uygula(bilgi, hazir)
        self.cik()

    def _guncelleme_uygula(self, bilgi, hazir):
        """Kediler gitti: dosyalar ayrı bir iş parçacığında yerine konur (antivirüs her dosyayı tararken bu
        saniyeler sürebilir; arayüz o sırada kilitlenmez). Sonuç kuyruktan okunur, sonra yeniden başlatılır."""
        self._kuruluyor = True
        self._sevme_kaydet()
        ayarlar.kaydet(self.ayar)
        for w in self._pencereler() + (self.halka,):     # ekranda donmuş bir şey kalmasın
            w.hide()
        self.timer.setInterval(100)
        g = self.gun

        def is_():
            t = time.monotonic()
            try:
                ozet = guncelle.uygula(bilgi, hazir)
                g["sonuc"].put(("kuruldu", f"{bilgi['surum']}, {ozet}, {time.monotonic() - t:.1f} sn"))
            except Exception as e:
                neden = f"{type(e).__name__}: {e}"
                guncelle.ertele(bilgi["surum"], neden)   # aynı sürüm hemen yeniden denenmez (döngüye girmesin)
                g["sonuc"].put(("kurulamadi", neden))

        threading.Thread(target=is_, name="guncelleme-kur", daemon=True).start()

    def _guncelleme_onayla(self):
        """Açılıştan birkaç saniye sonra: yeni kurulan sürüm sorunsuz çalışıyor demektir; kurulum onaylanır.
        "Sorunsuz": ana döngü hatasız adım atıyor. Atmıyorsa onay bekletilir; hiç atamazsa sürüm onaylanmaz ve
        bir sonraki açılışta eski sürüme dönülür."""
        T = dil.t
        if self._bitti:
            return
        if self._saglam_adim < SAGLAM_ADIM and not self._cikiyor:
            self._onay_denemesi += 1
            if self._onay_denemesi <= 120:
                QTimer.singleShot(1000, self._guncelleme_onayla)
            return
        degisen = guncelle.degisenler()
        yeni = guncelle.onayla()
        if yeni:
            gunluk.yaz(f"yeni sürüm onaylandı: {yeni}")
            self.tepsi.showMessage("Pixel Kedi", T("guncelleme_tamam").format(yeni), self.tepsi.icon(), 6000)
            if "assets/kedi.ico" in degisen:             # simge değişti: kısayollar yeni resmi göstersin
                acilis.simgeleri_yenile()
        geri = os.environ.pop("PIXEL_KEDI_GERI_ALINDI", None)
        if geri:
            gunluk.yaz(f"{geri} açılamamıştı: önceki sürüme dönüldü")
            self.tepsi.showMessage("Pixel Kedi", T("guncelleme_geri").format(geri), self.tepsi.icon(), 10000)
        try:
            kurtarildi = time.time() - float(os.environ.get("PIXEL_KEDI_KURTARMA", "0")) < 60.
        except ValueError:
            kurtarildi = False
        if kurtarildi:                                   # kedi takılmış ve kendini yeniden başlatmıştı
            gunluk.yaz("bu kedi, takılan bir öncekinin yerine başlatıldı")
            self.tepsi.showMessage("Pixel Kedi", T("kurtarildi"), self.tepsi.icon(), 8000)
        if os.environ.pop("PIXEL_KEDI_KURULAMADI", None):
            self.tepsi.showMessage("Pixel Kedi", T("guncelleme_kurulamadi"), self.tepsi.icon(), 10000)

    # ------------------------------------------------------------ ad, gizleme, ilerleme, tanılama
    def gizle_goster(self):
        """Kediyi ve eşyaları bir tuşla gizler; aynı tuşla geri getirir (kısayol ya da tepsi simgesi)."""
        if self._cikiyor:
            return
        self._elle_gizli = not self._elle_gizli
        self.adim()

    def _tepsi_tiklandi(self, neden):
        if neden == QSystemTrayIcon.Trigger:          # sol tık: gizle / göster
            self.gizle_goster()

    def _mesaj(self, metin, soru=False):
        m = QMessageBox()
        m.setWindowFlag(Qt.WindowStaysOnTopHint)
        m.setWindowTitle("Pixel Kedi")
        m.setText(metin)
        if soru:
            m.setStandardButtons(QMessageBox.Yes | QMessageBox.No)
            m.setDefaultButton(QMessageBox.No)
        gunluk.beklet()
        return m.exec() == QMessageBox.Yes

    def ilerleme_disa_aktar(self):
        self._sevme_kaydet()
        gunluk.beklet()                              # (işletim sisteminin penceresi ana döngüyü durdurabilir)
        yol, _ = QFileDialog.getSaveFileName(None, dil.t("disa_aktar"), "pixel-kedi-ilerleme.json", "JSON (*.json)")
        if yol:
            try:
                ayarlar.disa_aktar(self.ayar, yol)
            except OSError as e:
                self._mesaj(str(e))
                return
            self._mesaj(f"{dil.t('disa_tamam')}\n{yol}")

    def ilerleme_ice_aktar(self):
        gunluk.beklet()                              # (işletim sisteminin penceresi ana döngüyü durdurabilir)
        yol, _ = QFileDialog.getOpenFileName(None, dil.t("ice_aktar"), "", "JSON (*.json)")
        if not yol:
            return
        try:
            yeni = ayarlar.ice_aktar(yol)
        except (OSError, ValueError):
            self._mesaj(dil.t("ice_hata"))
            return
        if self._mesaj(dil.t("ice_onay"), soru=True):
            ayarlar.kaydet(yeni)
            self.yeniden_baslat()

    def yeniden_baslat(self):
        """Uygulamayı kapatıp yeniden açar (içe aktarılan ilerleme böylece baştan yüklenir)."""
        program, arg = acilis.parcalar()
        arg = arg + [x for x in sys.argv[1:] if x.startswith("--")]
        sys.audit("pixelkedi.surec", program, "yeniden başlatma")
        tamam = QProcess.startDetached(program, arg)
        gunluk.yaz(f"yeniden başlatılıyor: {os.path.basename(program)} ({'başlatıldı' if tamam else 'BAŞLATILAMADI'})")
        self._bitir()

    def tanilama_raporu(self):
        """Ekran, ölçek, görev çubuğu, kediler ve hata kaydını panoya ve bir dosyaya yazar."""
        metin = tanilama.rapor(self)
        dosya = ayarlar.klasor() / "tanilama.txt"
        try:
            dosya.parent.mkdir(parents=True, exist_ok=True)
            dosya.write_text(metin, "utf8")
        except OSError:
            pass
        self.qapp.clipboard().setText(metin)
        self._mesaj(f"{dil.t('tanilama_tamam')}\n{dosya}")

    def _bitir(self):
        self._bitti = True
        gunluk.beklet()                                  # (kapanış uzun sürerse bekçi bunu kilitlenme saymasın)
        if self.tekil is not None and hasattr(self.tekil, "birak"):
            self.tekil.birak()                           # hemen ardından açılan kedi beklemeden devralır
        self.kisayol.kapat()
        self.timer.stop()
        self.tepsi.hide()
        for w in self._pencereler() + (self.halka,):
            w.hide()
        if self._soru is not None:
            self._soru.hide()
        self._durum_gizle()
        self.qapp.quit()

    # ------------------------------------------------------------ menü
    def _secim_menusu(self, baslik, secenekler, secili, sec):
        alt = self.menu.addMenu(baslik)
        grup = QActionGroup(alt)
        for deger, ad in secenekler:
            e = QAction(ad, alt, checkable=True, checked=(deger == secili))
            e.triggered.connect(lambda _=False, d=deger: sec(d))
            grup.addAction(e)
            alt.addAction(e)
        return alt

    def _isaret(self, ad, acik, degistir):
        e = self.menu.addAction(ad)
        e.setCheckable(True)
        e.setChecked(acik)
        e.triggered.connect(lambda v=False: degistir(bool(v)))
        return e

    def _menu_kur(self):
        """Tepsi simgesinin klasik menüsü (kedinin üstünde sağ tık halka menüyü açar)."""
        self.menu = QMenu()
        self.menu.aboutToShow.connect(self._menu_doldur)
        self._menu_doldur()

    def _menu_doldur(self):
        a, m, T = self.ayar, self.menu, dil.t
        self.menu_kaydi = self.ana                   # tepsi menüsü birinci kedi içindir
        m.clear()
        def etiket(ad):                              # kilitli ögenin adı gizlidir, yalnızca fiyatı yazar
            return T(ad) if magaza.acik_mi(a, ad) else f"???  ({magaza.FIYAT[ad]} XP)"

        m.addAction(f"Pixel Kedi {SURUM}").setEnabled(False)
        m.addAction(f"XP {a['xp']}").setEnabled(False)
        m.addAction(T("mama_ver")).triggered.connect(lambda: self.mama_ver())
        m.addAction(T("oyuncak_firlat")).triggered.connect(lambda: self.oyuncak_firlat())
        alt = self._secim_menusu(T("oyuncak"), [(k, etiket(k)) for k in OYUNCAKLAR], a["oyuncak"],
                                 lambda d: self.ayarla("oyuncak", d))
        for e, k in zip(alt.actions(), OYUNCAKLAR):
            e.setEnabled(magaza.acik_mi(a, k))
        self._isaret(etiket("olta"), self.olta is not None,
                     lambda v: self.olta_ac_kapa()).setEnabled(magaza.acik_mi(a, "olta"))
        self._isaret(etiket("kutu"), a["kutu"], lambda v: self.kutu_ac_kapa()).setEnabled(magaza.acik_mi(a, "kutu"))
        for ad in ("agac", "yastik", "hali", "koltuk", "somine", "cimen", "otomat", "oto_kum"):
            self._isaret(etiket(ad), a[ad], lambda v, ad=ad: self.yerlesik_ac_kapa(ad)).setEnabled(magaza.acik_mi(a, ad))
        self._isaret(etiket("kedi2"), a["kedi2"], lambda v: self.oge_getir("kedi2")).setEnabled(magaza.acik_mi(a, "kedi2"))
        magaza_m = m.addMenu(T("magaza"))
        for ad, fiyat in magaza.FIYAT.items():
            if magaza.acik_mi(a, ad):
                magaza_m.addAction(f"{T(ad)}  ✓").setEnabled(False)
            else:
                e = magaza_m.addAction(f"???  ({fiyat} XP)")
                e.setEnabled(magaza.acilabilir(a, ad))
                e.triggered.connect(lambda _=False, ad=ad: self.magaza_ac(ad))
        m.addSeparator()
        m.addAction(T("avatar") + "…").triggered.connect(lambda: self.avatar_ac())
        self._secim_menusu(T("boyut"), [(1, T("kucuk")), (2, T("buyuk"))], a["olcek"], self.olcek_sec)
        self._secim_menusu(T("uyku_suresi"), [(k, T(k)) for k in UYKU], a["uyku"], lambda d: self.ayarla("uyku", d))
        self._isaret(T("kovala"), a["kovala"], lambda v: self.ayarla("kovala", v))
        self._isaret(T("ses"), a["ses"], self.ses_ayarla)
        m.addAction(T("ses_sec")).triggered.connect(lambda: self.ses_sec())
        if self.ses.ozel.exists():
            m.addAction(T("ses_varsayilan")).triggered.connect(lambda: self.ses_varsayilan())
        m.addSeparator()
        self._secim_menusu(T("dil"), list(dil.DILLER.items()), a["dil"], self.dil_sec)
        self._isaret(T("tam_ekran"), a["tam_ekran_gizle"], lambda v: self.ayarla("tam_ekran_gizle", v))
        if acilis.destekli():
            self._isaret(T("acilis"), acilis.acik(), self.acilis_ayarla)
        m.addAction(T("uyandir") if self.kedi.uyuyor else T("uyut")).triggered.connect(lambda: self.uyut_uyandir())
        gizle = T("goster") if self._elle_gizli else T("gizle")
        m.addAction(f"{gizle}  ({self.kisayol_yazi})" if self.kisayol.kayitli else gizle).triggered.connect(
            lambda: self.gizle_goster())
        m.addSeparator()
        m.addAction(T("disa_aktar")).triggered.connect(lambda: self.ilerleme_disa_aktar())
        m.addAction(T("ice_aktar")).triggered.connect(lambda: self.ilerleme_ice_aktar())
        m.addAction(T("tanilama")).triggered.connect(lambda: self.tanilama_raporu())
        m.addSeparator()
        if self.gun["bilgi"] is not None:               # bulunmuş ama henüz kurulmamış sürüm
            m.addAction(T("guncelleme_yeni_kur").format(self.gun["bilgi"]["surum"])).triggered.connect(
                lambda: self.guncelleme_sor())
        m.addAction(T("guncelleme_denetle")).triggered.connect(lambda: self.guncelleme_denetle(elle=True))
        self._secim_menusu(T("guncelleme"), [(k, T("guncelleme_" + k)) for k in guncelle.KIPLER], a["guncelleme"],
                           self.guncelleme_kipi)
        m.addSeparator()
        m.addAction(T("cikis")).triggered.connect(lambda: self.cik())

    def _tepsi_kur(self):
        self.tepsi = QSystemTrayIcon()
        self.tepsi.setToolTip(f"Pixel Kedi {SURUM}")
        self.tepsi.setContextMenu(self.menu)
        self.tepsi.activated.connect(self._tepsi_tiklandi)
        self.tepsi_ikonu()
        if QSystemTrayIcon.isSystemTrayAvailable():
            self.tepsi.show()

    def tepsi_ikonu(self):
        x, y, w, h, _, _ = self.sprite.meta["anim"]["otur"]["kareler"][0]
        kafa = self.sprite.atlas.copy(x + w - 26, y, 26, 26)       # oturan kedinin kafası
        ikon = QIcon()
        for boy in (2, 4, 8):
            ikon.addPixmap(self.sprite._buyut(kafa.scaled(26 * boy, 26 * boy, Qt.IgnoreAspectRatio,
                                                           Qt.FastTransformation)).copy())
        self.tepsi.setIcon(ikon)
        self.qapp.setWindowIcon(ikon)


def main():
    kapat = "--kapat" in sys.argv
    if not kapat:                              # kayıt: sürüm, güncelleme adımları, hatalar, takılma (kedi/gunluk.py)
        gunluk.baslat(ayarlar.klasor())
        gunluk.yaz(f"Pixel Kedi {SURUM} açılıyor · {guncelle.kurulum_bicimi()} · {sys.platform} · "
                   f"Python {sys.version.split()[0]} · {os.path.basename(sys.executable)} · süreç {os.getpid()}")
    signal.signal(signal.SIGINT, signal.SIG_DFL)
    if "--deneme" in sys.argv:             # deneme modu: mağazadaki her şey bu oturumda açık
        magaza.DENEME = True
    konuk = 0
    for a in sys.argv[1:]:                 # --konuk=N: deneme için N konuk kedi
        if a.startswith("--konuk="):
            try:
                konuk = max(0, min(6, int(a.split("=", 1)[1])))
            except ValueError:
                pass
    kilit = tekil.Tekil(ayarlar.klasor())      # tek kedi: açık bir kedi varsa onun yerini alır
    mesgul = lambda: kurtar.mesgul(guncelle.KOK)             # (açık kedi şu an güncelleme kuruyorsa ona dokunulmaz)
    try:
        sonuc = kilit.al(mesgul)
        bitis = time.monotonic() + 150.
        while kapat and sonuc == "bekledi" and time.monotonic() < bitis:     # kurulum programı: kurulum bitsin, sonra kapat
            time.sleep(2.)
            sonuc = kilit.al(mesgul)
    except Exception:                          # (kilit kurulamazsa kedi yine de açılır)
        kilit, sonuc = None, "alamadi"
    if kapat:                                  # kurulum programı içindir: açık kediyi kapatır, yenisini açmadan çıkar
        return
    gunluk.yaz("tek kedi:", sonuc)
    if sonuc == "bekledi":                     # açık kedi güncelleme kuruyor; bitince kendisi yeniden açılacak
        gunluk.yaz("açık kedi güncelleme kuruyor: bu kopya çekiliyor")
        return
    qapp = QApplication(sys.argv)
    qapp.setApplicationName("Pixel Kedi")
    qapp.setQuitOnLastWindowClosed(False)
    uygulama = Uygulama(qapp, konuk)
    uygulama.tekil = kilit
    gunluk.kurtarici = uygulama._kilitlenme_kurtarici      # ana döngü kilitlenirse yerine yeni bir kedi başlatılır
    gunluk.kapanmali = uygulama._bekci_kapanmali           # ... kilitliyken yerine yenisi açılırsa kendisi kapanır
    qapp.uygulama = uygulama
    sys.exit(qapp.exec())
