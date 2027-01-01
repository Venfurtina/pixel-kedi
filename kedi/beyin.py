"""Kedinin beyni: ne zaman ne yapacağına burada karar verilir.

Arayüzden tamamen bağımsızdır (testler ekransız çalışır). Her davranış bir Python
üretecidir (generator): `yield` bir sonraki kareye kadar beklemek demektir. Bu sayede
"köşeye yürü, esne, kıvrıl, uyu" gibi sıralı işler düz bir metin gibi yazılabiliyor.

Birimler sprite pikselidir; y aşağı doğru artar. (x, y) kedinin ayak ucudur.
"""
import math
import random

KEN = 12.            # kedinin yarı genişliği: platform ucuna bu kadar yaklaşabilir
YURU = 26.           # hızlar: sprite pikseli / saniye
KOS = 119.           # koşu hızları animasyonun adım boyuna göre ayarlı: daha yavaş olursa patiler
AVKOS = 156.         # zeminde kayıyormuş (patinaj çekiyormuş) gibi görünür
TIRMAN = 34.
G = 620.             # yerçekimi
ZIPLA_MAX = 140.     # en fazla bu kadar yukarı zıplar
DUS_MAX = 200.       # bundan yüksekse aşağı atlamaya çekinir
YATAY_MAX = 130.     # bir zıplayışta aşabileceği yatay mesafe
DUVAR = 23.          # tırmanırken ayak ucunun duvara uzaklığı
EKRAN_PAY = 34.      # yürürken ekran kenarına bu kadar yaklaşır (kuyruğu ekran dışında kalmasın)
TUT = (-1., 47.)     # enseden tutulunca imlecin ayak ucuna göre yeri
IMLEC_ESIK = 140.    # imleç bundan hızlı kıpırdarsa "hareket ediyor" sayılır
AV_YATAY = 230.      # imleç ancak bu kadar yakınsa...
AV_YUKARI = 85.      # ...ve kedinin aşağı yukarı kendi hizasındaysa kovalanır
AV_ASAGI = 25.
TIRMALA_UZAK = 20.   # duvarı tırmalarken ayak ucunun duvara uzaklığı
SES_ARASI = 120.     # iki miyv sesi arasında en az bu kadar saniye geçer
TOK_SURE = 240.      # yedikten sonra bu kadar süre karnı toktur: yeniden beslenemez
MAMA_XP = 5          # elle beslenen kedi mamasını bitirince kazanılan XP
KAKA_XP = 15         # kumdaki kaka çöpe atılınca kazanılan XP
# Kilo: tokken beslenirse bir aşama şişmanlar (en çok KILO_MAX). Her aşama KILO_SURE sürer, sonra bir
# aşama geri iner; koştukça süre kısalır (en az KILO_MIN_SURE), yemek yedikçe kazandığı süre geri gider.
KILO_MAX = 4
KILO_SURE = 480.
KILO_MIN_SURE = 240.
KOSU_KREDI = 3.      # koştuğu her saniye, sürenin bu kadar saniyesini siler
YEMEK_CEZA = 80.     # yediği her öğün, koşarak kazandığı süreden bu kadarını geri alır
CIMEN_KREDI = 60.    # kedi çimeni sindirime iyi gelir: bu kadar süre kazandırır
CIMEN_ARASI = 75.    # çimen yendikten sonra yeniden uzayana kadar geçen süre
KILO_HIZ = (1., .9, .79, .67, .55)          # şişmanladıkça yavaşlar
KILO_KUM = (1., .8, .65, .5, .4)            # ve daha sık tuvalete gider (aralığın çarpanı)
FAZLA_KUM = 50.      # tokken yedikten sonra en geç bu kadar saniyede tuvaleti gelir
MLEM_OLASILIK = .4   # yalanırken "mlem..." yazısının çıkma olasılığı (her yalama hareketi için)
SEVME_XP = 5         # kedi sevildikçe: toplam her SEVME_XP_SURE saniye için bu kadar XP
SEVME_XP_SURE = 20.  # (süre birikir: ara verip sonra sevmeye devam etmek de sayılır)
OTOMAT_XP = 2        # mama otomatından kendi yiyince kazanılan XP
OTOKUM_XP = 5        # otomatik tuvaleti kullanınca (tuvalet kendini temizler) kazanılan XP
DUSME_CEZA = 5       # çok yüksekten düşünce kaybedilen XP (toplam sıfırın altına inmez)
YUKSEK_DUSUS = 250.  # bu kadar (sprite pikseli) ve daha fazla düşüş "çok yüksek" sayılır
KUM_ARASI = 300.     # kedi kumu beş dakikada bir ortaya çıkar
KAKA_OMRU = 60.      # kaka kumda bu kadar durur; temizlenmezse kumla birlikte kaybolur
MIRLAMA = ("grr", "schnurr", "prrr")
MIRLAMA_GEN = {"grr": 20, "schnurr": 43, "prrr": 26}       # yazıların genişliği (sprite pikseli)
# Yürürken/koşarken yön değişince araya giren dönüş kareleri: (süre, önden görünüş animasyonu).
# Yalnızca görseldir, kedinin hızını değiştirmez; koşarken göz açıp kapayana kadar sürer.
DONUS = {"yuru": (.24, "donus_on"), "kos": (.10, "donus_on"), "av_kos": (.10, "donus_on_av"),
         "deli_kos": (.09, "donus_on_deli")}
PUF = 6 / 14         # büyük puf bulutunun süresi (6 kare, saniyede 14)
UYKU = {"kisa": (20, 40), "normal": (45, 120), "uzun": (180, 360)}
AV = ("av_atla", "av_atla", "av_atla")
DELI = ("deli_atla", "deli_atla", "deli_atla")
ZIPLA = ("zipla", "havada", "dus")


# av sırasında kullanılan animasyon takımları: sıradan av ve delilik (göz bebekleri gözü kaplar)
AV_TAKIM = dict(kos="av_kos", sin="av_sin", atla=AV, uzan="av_uzan", pati="pati_at", izle="av_farket",
                hiz=AVKOS, bekle=1.)
DELI_TAKIM = dict(kos="deli_kos", sin="deli_sin", atla=DELI, uzan="deli_uzan", pati="deli_pati", izle="deli_sin",
                  hiz=AVKOS * 1.2, bekle=.5)


def _sinir(v, a, b):
    if a > b:
        return (a + b) / 2
    return a if v < a else b if v > b else v


def tanistir(kediler):
    """Aynı ekrandaki kedileri birbirine tanıtır: her biri öbürlerini görür, onlarla oynar."""
    kediler = [k for k in kediler if k is not None]
    for k in kediler:
        k.digerleri = [o for o in kediler if o is not k]


class Kedi:
    def __init__(self, meta, dunya, ayar=None, rng=None, yardimci=False, kilo=0, sevme_sn=0.):
        """yardimci: ikinci kedi. Tuvalet ve XP işleri yalnızca birinci kedinindir; ikincisi oyun
        arkadaşıdır (birinci kedi elle beslenirken o da kaba ortak olur).
        kilo: açılıştaki kilo aşaması (0 normal .. KILO_MAX).
        sevme_sn: önceki oturumlardan artan sevme süresi (bir sonraki XP'ye doğru birikmiş saniye)."""
        self.yardimci = yardimci
        self.sevme_sn = _sinir(float(sevme_sn), 0., SEVME_XP_SURE)
        self.digerleri = []                 # aynı ekrandaki öbür kediler (ikinci kedi, ileride konuklar)
        self.yakalandi = False              # kovalamacada yakalandı
        self.kilo = int(_sinir(kilo, 0, KILO_MAX))
        self.kilo_gecen = 0.                # bu aşamada geçen süre (açılışta yeniden başlar)
        self.kilo_kredi = 0.                # koşarak kazanılan süre (en çok KILO_SURE - KILO_MIN_SURE)
        self._fazla_mama = False            # kaptaki mama tokken verildi: yerse kilo alır
        self.cimen_x = None                 # kedi çimeni kuruluysa x'i (arayüz yazar)
        self.somine_x = None                # şömine, yastık, halı kuruluysa x'leri (arayüz yazar)
        self.yastik_x = None
        self.hali_x = None
        self.yastikta = False               # yastığın üstünde yatıyor: yastığın önü patilerini örter
        self._yokla_bekleme = 0.            # görmeyen kedi: bir şeyi yokladıktan sonra bir süre ilgilenmez
        self.son_cimen = -999.
        self.meta_guncelle(meta)
        self.dunya = dunya
        self.rng = rng or random.Random()
        self.ayar = dict(kovala=True, uyku="normal")
        self.ayar.update(ayar or {})
        self.x = self.rng.uniform(dunya.sol + 80, dunya.sag - 80)
        self.y = dunya.alt
        self.yon = self.rng.choice((-1, 1))
        self.anim, self.at = "top_don", 0.
        self.durum = "hava"                 # yer | hava | duvar | tutulan
        self.platform = None
        self.efektler = []                  # [ad, dx, dy, vy, yaş, ömür]
        self.kirinti = []                   # tırnak törpülerken ufalanan parçalar:
        #                                     [dx, dy, vx, vy, yaş, ömür, ton, boy]
        self.gorunmez = False               # puf bulutunun içinde kaybolmuşken kedi çizilmez
        self.kapaniyor = False
        self.bitti = False                  # kapanış animasyonu bitti: uygulama çıkabilir
        self.son_ses = -999.
        self.don_kare = 4                   # "don" animasyonunda imlecin yönüne göre seçilen kare
        self.donus = None                   # yön değiştirme: [geçen süre, toplam süre, animasyon, eski yön]
        self._yon_eski = self.yon
        self.imlec = (self.x, dunya.ust)
        self.imlec_v = (0., 0.)
        self.imlec_hiz = 0.
        self.imlec_durgun = 99.
        self.imlec_yol = 0.
        self.ustunde = False
        self.ustunde_sure = 0.
        self.saat = 0.
        self.dt = 0.
        self.av_bekleme = self.rng.uniform(5, 12)
        self.yorgunluk = 0.
        self.mahsur_bas = None
        self.oyuncak = None
        self.olta = None                    # tüylü olta açıkken: imleçten sarkan tüy
        self.kutu_x = None                  # yerde karton kutu varsa ortasının x'i (arayüz yazar)
        self.kutu_goruldu = False
        self.kutuda = False                 # kutunun içinde: kutu kedinin önüne çizilir
        self.agac_x = None                  # kedi ağacı varsa direğinin x'i (arayüz yazar)
        self.otomat_x = None                # mama otomatı kuruluysa x'i (arayüz yazar)
        self.otokum_x = None                # otomatik tuvalet kuruluysa x'i (arayüz yazar)
        self.tutuluyor = False
        self._birakma_hizi = (0., 0.)
        self._tuttugu = None
        self._oltada = None                 # tüyünü tuttuğu olta
        self._olta_bekleme = 0.             # tüyü bıraktıktan sonra yeniden yakalamadan önceki bekleme
        self.uyku_istegi = False
        self.tur_acisi = 0.                 # imlecin kedinin çevresinde döndüğü toplam açı (radyan)
        self._onceki_aci = None
        self._tur_bos = 0.
        self.mama = None                    # mama kabı: [x, y, 0 dolu / 1 yarım / 2 boş, yaş, elle verildi mi]
        self.son_yemek = -TOK_SURE          # açılışta karnı açtır
        self.kum = None                     # kedi kumu: dict(x, y, durum "bos" | "kaka" | "temiz", yas, kaka_yas)
        self.kum_zamani = self._kum_arasi()
        self.kumda = False                  # kumun içinde: kap kedinin önüne çizilir
        self.olaylar = []                   # arayüze haberler: ("xp", miktar, neden)
        self.son_ilgi = 0.                  # kullanıcının kediyle en son ilgilendiği an
        self.son_mama = -999.
        self.mama_esik = self.rng.uniform(150, 300)
        self.sesler = []                    # arayüzün çalacağı sesler
        self.sevme_yasak = 0.               # sevilirken kaçtıysa bir süre kendini sevdirmez
        self.don_yasak = 0.                 # başı döndüyse bir süre imlecin peşinden dönmez
        self.gecis = None                   # ±1: arayüzden komşu ekrana geçirilmeyi bekliyor
        self.geciyor = False                # ekranlar arasındaki sınırı aşıyor
        self._son = None
        self.gecmis = []                    # testler ve merak için: son davranışlar
        self.basla(self.d_belir)

    # ------------------------------------------------------------ dış arayüz
    def meta_guncelle(self, meta):
        """Çizim bilgisi: tür ya da kilo değişince arayüz yeniden verir (kare kutuları değişir)."""
        self.meta = meta["anim"]
        self.zemin_y, self.merkez = meta["zemin"], meta["merkez"]
        self.boy = float(meta.get("boy", 1.))       # yavru kedi küçüktür: tutma ve tırmanma yerleri buna göre
        self.oyuncu = float(meta.get("oyuncu", 1.))  # yavru daha oyuncudur: daha sık delirir, daha çok kovalar
        # görmeyen kedi oltayı, oyuncağı ve imleci kovalamaz (ancak kendisine değeni yoklar); daha durgundur
        self.kor = bool(meta.get("kor", False))
        self.duvar = DUVAR * self.boy

    @property
    def hiz_kat(self):
        return KILO_HIZ[self.kilo]

    def _kum_arasi(self):
        return KUM_ARASI * KILO_KUM[self.kilo]

    def _kilo_degis(self, fark):
        yeni = int(_sinir(self.kilo + fark, 0, KILO_MAX))
        self.kilo_gecen = self.kilo_kredi = 0.      # aşama değişse de değişmese de süre baştan başlar
        if yeni != self.kilo:
            self.kilo = yeni
            self.olaylar.append(("kilo", yeni, fark))
            self.efekt("kilo+" if fark > 0 else "kilo-", dx=0., vy=-12., omur=1.8)

    def _yedi(self, fazla=False):
        """Bir öğün bitti. fazla: tokken yedi (kullanıcı fazladan besledi)."""
        self.son_yemek = self.saat
        if fazla:
            self._kilo_degis(+1)
            if not self.yardimci:                   # çok yiyen çabuk tuvalete gider
                self.kum_zamani = min(self.kum_zamani, self.saat + FAZLA_KUM)
        else:
            self.kilo_kredi = max(0., self.kilo_kredi - YEMEK_CEZA)

    def adim(self, dt, imlec=None, oyuncak=None, olta=None):
        dt = max(0., min(dt, .25))
        self.dt = dt
        self.saat += dt
        self.at += dt
        if imlec is not None:
            self._imlec_guncelle(imlec, dt)
        self.oyuncak = oyuncak if (oyuncak is not None and oyuncak.canli) else None
        self.olta = olta if (olta is not None and olta.canli) else None
        if self.ustunde or self.oyuncak is not None or self.olta is not None or self.durum == "tutulan":
            self.son_ilgi = self.saat
        if self.mama is not None:
            self.mama[3] += dt
            if self.mama[3] > 90 and self.davranis != "d_mama":     # yenmeden bekleyen kap kaybolur
                self.mama = None
        k = self.kum
        if k is not None:
            k["yas"] += dt
            if k["durum"] != "bos":                 # kaka kumdayken ve temizlendikten sonra süre işler
                k["kaka_yas"] += dt
            if ((k["durum"] == "bos" and k["yas"] > 150 and self.davranis != "d_kum")
                    or (k["durum"] == "kaka" and k["kaka_yas"] > KAKA_OMRU and not self.kumda)
                    or (k["durum"] == "temiz" and k["kaka_yas"] > 1.6)):
                self.kum = None
        kosuyor = self.anim in ("kos", "av_kos", "deli_kos")
        self.yorgunluk += dt * (3 if kosuyor else 1)
        if self.kilo:                               # kilo zamanla (koştukça daha çabuk) geri gider
            self.kilo_gecen += dt
            if kosuyor:
                self.kilo_kredi = min(KILO_SURE - KILO_MIN_SURE, self.kilo_kredi + KOSU_KREDI * dt)
            if self.kilo_gecen + self.kilo_kredi >= KILO_SURE and not self.kapaniyor:
                self._kilo_degis(-1)
        if self.kirinti:
            for k in self.kirinti:
                k[3] += 320 * dt
                k[0] += k[2] * dt
                k[1] += k[3] * dt
                k[4] += dt
            self.kirinti = [k for k in self.kirinti if k[4] < k[5] and k[1] < 1.5]     # yere değince yok olur
        if not self.kapaniyor:
            self._kesmeler()
        for deneme in range(6):
            try:
                next(self.gen)
                break
            except StopIteration:
                if deneme == 5 and not self.kapaniyor:   # seçilen davranışların hiçbiri ilerleyemiyor: soluklanır
                    self.basla(self.d_soluklan, bos=True)
                    next(self.gen)
                    break
                fn, arg = self._sec()
                self.basla(fn, *arg, bos=True)
        if self.yon != self._yon_eski:          # yön değişti: hareket halindeyse dönüş kareleri araya girer
            if self.durum == "yer" and self.anim in DONUS:
                sure, anim = DONUS[self.anim]
                self.donus = [0., sure, self.rng.choice((anim, anim, "donus_arka")), self._yon_eski]
            self._yon_eski = self.yon
        elif self.donus is not None:
            self.donus[0] += dt
            if self.donus[0] >= self.donus[1] or self.durum != "yer" or self.anim not in DONUS:
                self.donus = None
        for e in self.efektler:
            e[4] += dt
            e[2] = max(e[2] + e[3] * dt, -(self.zemin_y + 16.))      # (pencerenin üstünden taşmaz)
        self.efektler = [e for e in self.efektler if e[4] < e[5]]

    def kare(self):
        if self.anim == "don":              # kare zamana değil imlecin yönüne bağlı
            return "don", self.don_kare
        if self.donus is not None:          # yön değiştiriyor: çapraz -> karşıdan/arkadan -> çapraz
            u = self.donus[0] / self.donus[1]
            return self.donus[2], (1 if 1 / 3 <= u < 2 / 3 else 0)
        a = self.meta[self.anim]
        n = len(a["kareler"])
        i = int(self.at * a["fps"])
        return self.anim, (i % n if a["tekrar"] else min(i, n - 1))

    def cizim_yonu(self):
        """Kedinin çizileceği yön: dönüşün ilk üçte birinde hâlâ eski yönüne bakar."""
        if self.donus is not None and self.donus[0] < self.donus[1] / 3:
            return self.donus[3]
        return self.yon

    def kutu(self, pay=0.):
        """Görünen karenin ekrandaki kutusu: (sol, üst, sağ, alt)."""
        ad, i = self.kare()
        _, _, w, h, ox, oy = self.meta[ad]["kareler"][i]
        sol = self.x + (ox - self.merkez if self.cizim_yonu() > 0 else self.merkez - ox - w)
        ust = self.y + oy - self.zemin_y
        return sol - pay, ust - pay, sol + w + pay, ust + h + pay

    def tut(self):
        """Kullanıcı kediyi ensesinden yakaladı."""
        if self.kapaniyor:
            return
        self.tutuluyor = True
        self.durum, self.platform = "tutulan", None     # hemen: araya başka davranış girmesin
        self.basla(self.d_asili)

    def birak(self, vx=None, vy=None):
        if vx is None:
            vx, vy = self.imlec_v
        self._birakma_hizi = (_sinir(vx, -420, 420), _sinir(vy, -420, 420))
        self.tutuluyor = False

    def durt(self):
        """Kullanıcı kediye tıkladı: uyuyorsa uyanır, değilse miyavlar."""
        self.son_ilgi = self.saat
        if self.durum != "yer":
            return
        if self.uyuyor:
            self.basla(self.d_uyan)
        elif self.davranis not in ("d_oyna", "d_olta"):
            self.basla(self.d_miyav)

    def ac_mi(self):
        return self.saat - self.son_yemek >= TOK_SURE

    def besle(self):
        """Kullanıcı mama verdi. Açsa XP kazandırır; tokken de yer ama XP olmaz ve kilo alır.
        Kap konduysa True döner."""
        self.son_ilgi = self.saat
        if self.mama is not None or self.kapaniyor or self.yardimci:
            return False
        self._fazla_mama = not self.ac_mi()
        d = self.dunya
        bx = self.x + self.yon * 62
        if not (d.sol + 40 <= bx <= d.sag - 40):
            bx = self.x - self.yon * 62
        self.mama = [_sinir(bx, d.sol + 40, d.sag - 40), d.alt, 0, 0., True]
        if self.durum == "yer" and self.platform.zemin and self.davranis not in ("d_kum", "d_otokum"):
            # mama kokusu uyuyan kediyi de uyandırır; uyanınca kaba gider
            self.basla(self.d_uyan if self.uyuyor else self.d_mama)
        for o in self.digerleri:                    # öbür kedilerden biri kaba ortak olur
            if o.davet("mama", self):
                break
        return True

    def kaka_temizle(self):
        """Kullanıcı kumdaki kakayı çöpe attı."""
        k = self.kum
        if k is None or k["durum"] != "kaka":
            return False
        k["durum"], k["kaka_yas"] = "temiz", 0.
        self.olaylar.append(("xp", KAKA_XP, "kaka"))
        self.son_ilgi = self.saat
        return True

    def kapan(self):
        """Uygulama kapanıyor: top olup puf diye kaybolur; bitince self.bitti True olur."""
        if not self.kapaniyor:
            self.kapaniyor, self.tutuluyor = True, False
            self.basla(self.d_kaybol)

    def uyut(self):
        if self.durum == "yer" and not self.uyku_modu:
            self.basla(self.d_uyu)
        else:
            self.uyku_istegi = True

    def uyandir(self):
        if self.uyuyor:
            self.basla(self.d_uyan)

    def dunya_guncelle(self, dunya, kayma=None):
        """Pencereler yeniden okundu. kayma: {kimlik: (dx, dy)} taşınan pencereler."""
        eski = self.platform
        self.dunya = dunya
        if self.mama is not None:               # zemin oynadıysa (görev çubuğu) yerdeki nesneler de onunla gider
            self.mama[1] = dunya.alt
            # (ekran küçüldüyse kap ekranın dışında kalmasın: kedi ona hiç varamaz, yerinde koşar dururdu)
            self.mama[0] = _sinir(self.mama[0], dunya.sol + EKRAN_PAY, dunya.sag - EKRAN_PAY)
        if self.kum is not None:
            self.kum["y"] = dunya.alt
            self.kum["x"] = _sinir(self.kum["x"], dunya.sol + EKRAN_PAY, dunya.sag - EKRAN_PAY)
        if self.kapaniyor:
            return
        if self.durum == "yer" and eski is not None:
            if eski.zemin:
                self.platform = dunya.zemin
                self.y = dunya.alt
                if not self.geciyor:
                    self.x = _sinir(self.x, dunya.sol + KEN, dunya.sag - KEN)
                return
            dx, _ = (kayma or {}).get(eski.kimlik, (0., 0.))
            p = dunya.bul(eski.kimlik, self.x + dx)        # pencere taşındıysa kedi de üstünde gider
            if p is None:                                  # altındaki pencere kayboldu
                self.durum, self.platform = "hava", None
                self.basla(self.d_dus, 0., 0., True)
            else:
                self.platform = p
                self.x = _sinir(self.x + dx, max(p.x0, dunya.sol + KEN), min(p.x1, dunya.sag - KEN))
                self.y = p.y
        elif self.durum == "duvar":
            self.x = dunya.sag - self.duvar if self.yon > 0 else dunya.sol + self.duvar
            self.y = _sinir(self.y, dunya.ust + 64, dunya.alt)

    def ekran_degisti(self, dunya, x, y):
        """Kedi başka bir ekrana geçti ya da taşındı: yeni dünya ve oradaki konumu."""
        self.dunya = dunya
        self.x, self.y = x, y
        self.gecis = None
        self.mama = self.kum = None
        if self.durum == "tutulan":
            return
        if self.durum == "yer" and abs(y - dunya.alt) < 2:
            self.platform, self.y = dunya.zemin, dunya.alt
        else:
            self.durum, self.platform = "hava", None

    # ------------------------------------------------------------ iç yardımcılar
    def basla(self, fn, *arg, bos=False):
        if self.kapaniyor and fn.__name__ != "d_kaybol":
            return                                       # kapanıyor: araya başka davranış girmez
        if self._tuttugu is not None:
            self._tuttugu.kedide = False
            self._tuttugu = None
        if self._oltada is not None:        # tüyü tutarken başka bir şeye geçti: bırakır
            self._oltada.birak()
            self._oltada.yuk = False
            self._oltada = None
        self.bos = bos                # boşta: fareyi fark edip kovalamaya başlayabilir
        self.uyuyor = False
        self.uyku_modu = False
        self.geciyor = False
        self.kutuda = False
        self.kumda = False
        self.yastikta = False
        self.davranis = fn.__name__
        self.gecmis = (self.gecmis + [self.davranis])[-40:]
        self.gen = fn(*arg)

    def _anim(self, ad):
        if self.anim != ad:
            self.anim, self.at = ad, 0.

    def _don(self, hx):
        if abs(hx - self.x) > 2:
            self.yon = 1 if hx > self.x else -1

    def efekt(self, ad, dx=None, vy=-9., omur=1.3):
        _, ust, _, _ = self.kutu()
        if dx is None:
            dx = self.yon * 14 + self.rng.uniform(-5, 5)
        dy = max(ust - self.y - 3, -(self.zemin_y + 2))
        d = self.dunya                                  # yazı ekranın kenarından taşmasın
        dx = _sinir(dx, d.sol + 24 - self.x, d.sag - 24 - self.x)
        self.efektler.append([ad, dx, dy, vy, 0., omur])

    def _imlec_guncelle(self, imlec, dt):
        mx, my = imlec
        ox, oy = self.imlec
        yol = math.hypot(mx - ox, my - oy)
        if dt > 0:
            k = min(1., dt / .12)
            self.imlec_v = (self.imlec_v[0] + ((mx - ox) / dt - self.imlec_v[0]) * k,
                            self.imlec_v[1] + ((my - oy) / dt - self.imlec_v[1]) * k)
        self.imlec_hiz = math.hypot(*self.imlec_v)
        self.imlec_durgun = 0. if yol > .5 else self.imlec_durgun + dt
        self.imlec_yol += yol
        self.imlec = (mx, my)
        # imleç kedinin çevresinde halka çiziyor mu: açıyı biriktir
        ux, uy = mx - self.x, my - (self.y - 22)
        if 14 <= math.hypot(ux, uy) <= 190 and yol > .5:
            aci = math.atan2(uy, ux)
            if self._onceki_aci is not None:
                fark = (aci - self._onceki_aci + math.pi) % math.tau - math.pi
                if abs(fark) < 1.5:
                    self.tur_acisi += fark
            self._onceki_aci, self._tur_bos = aci, 0.
        else:
            self._tur_bos += dt
            if self._tur_bos > .9:
                self.tur_acisi, self._onceki_aci = 0., None
        self.tur_acisi *= max(0., 1 - .12 * dt)
        l, t, r, b = self.kutu(1.)
        self.ustunde = l <= mx <= r and t <= my <= b
        self.ustunde_sure = self.ustunde_sure + dt if self.ustunde else 0.

    def _sevme_alaninda(self):
        mx, my = self.imlec
        return abs(mx - self.x) <= 44 and self.y - 50 <= my <= self.y + 4

    def _kesmeler(self):
        """Süren davranışı yarıda kesebilecek olaylar."""
        if self.durum != "yer":
            return
        d = self.davranis
        if self.kutu_x is None:
            self.kutu_goruldu = False
        if self.ustunde and d not in ("d_sevil", "d_uyan", "d_avla", "d_oyna", "d_don", "d_olta", "d_kutu"):
            if self.uyuyor:
                if self.ustunde_sure > .15:
                    self.basla(self.d_uyan)
                return
            if self.ustunde_sure > .3 and self.saat > self.sevme_yasak:
                self.basla(self.d_sevil)
                return
        if self.kor:
            self._kor_tepki()
            return
        if self.olta is not None and not self.uyku_modu and d not in ("d_olta", "d_uyan"):
            self.basla(self.d_olta)
            return
        if self.oyuncak is not None and not self.uyku_modu and d not in ("d_oyna", "d_olta", "d_uyan"):
            self.basla(self.d_oyna)
            return
        if (self.kutu_x is not None and not self.kutu_goruldu and not self.uyku_modu and self.platform.zemin
                and not self._dolu("kutuda")
                and d not in ("d_oyna", "d_olta", "d_uyan", "d_sevil", "d_kutu", "d_kacis", "d_kovalamaca")):
            self.basla(self.d_kutu)                 # yeni bir kutu: hemen içine girmeli
            return
        if self.saat < self.don_yasak:
            self.tur_acisi = 0.
        if (self.ayar["kovala"] and abs(self.tur_acisi) > 4.2 and (self.bos or d == "d_avla")
                and not self.uyku_modu):
            self.basla(self.d_don)                  # imleç çevresinde halka çiziyor
            return
        if (self.bos and self.ayar["kovala"] and self.saat > self.av_bekleme
                and self.imlec_hiz > IMLEC_ESIK and self._av_bolgesinde()):
            if self.rng.random() < .6 * self.oyuncu * self.dt:
                self.basla(self.d_avla)

    def _kor_tepki(self):
        """Görmeyen kedi: kendisine değen oyuncağı ya da tüyü patisiyle yoklar, yakınında kıpırdayan
        imleci dinler; hiçbirini kovalamaz."""
        if not self.bos or self.uyku_modu or self.saat < self._yokla_bekleme:
            return
        for n in (self.olta, self.oyuncak):
            if n is not None and abs(n.x - self.x) < 26 and -6 < self.y - n.y < 44:
                self.basla(self.d_yokla, n)
                return
        if (self.ayar["kovala"] and self.imlec_hiz > IMLEC_ESIK and self._av_bolgesinde(.4)
                and self.rng.random() < .5 * self.dt):
            self.basla(self.d_dinle)

    def d_yokla(self, nesne):
        """Görmeyen kedi kendisine değen şeyi (oyuncak, tüy) patisiyle yoklar, sonra bırakır."""
        r = self.rng
        self._yokla_bekleme = self.saat + r.uniform(6, 12)
        self._don(nesne.x)
        yield from self.bekle("av_farket", .6)
        yield from self.bekle("pati_at", r.uniform(1.2, 2.2))
        yield from self.bekle("otur", r.uniform(.8, 1.5))

    def d_dinle(self):
        """Görmeyen kedi yakınında kıpırdayan imleci dinler: kulaklarını diker, o yana döner; kovalamaz."""
        r = self.rng
        self._yokla_bekleme = self.saat + r.uniform(5, 10)
        self._don(self.imlec[0])
        yield from self.bekle("av_farket", r.uniform(1.2, 2.2))
        yield from self.bekle("etrafa_bak", 3)

    def _av_bolgesinde(self, pay=1.):
        """İmleç kovalanacak kadar yakın ve kedinin aşağı yukarı kendi hizasında mı?"""
        mx, my = self.imlec
        return abs(mx - self.x) <= AV_YATAY * pay and -AV_ASAGI * pay <= self.y - my <= AV_YUKARI * pay

    def _kon(self, p):
        self.durum, self.platform, self.y = "yer", p, p.y
        if p.zemin:
            self.mahsur_bas = None

    # ------------------------------------------------------------ temel hareketler
    def bekle(self, anim, sure):
        self._anim(anim)
        t = 0.
        while t < sure:
            yield
            t += self.dt

    def oynat(self, anim):
        a = self.meta[anim]
        yield from self.bekle(anim, len(a["kareler"]) / a["fps"])

    def _yurume_siniri(self, p, duvara=False):
        pay = KEN if duvara else EKRAN_PAY
        return max(p.x0 + KEN, self.dunya.sol + pay), min(p.x1 - KEN, self.dunya.sag - pay)

    def git(self, hx, hiz=YURU, anim="yuru", duvara=False):
        while True:
            p = self.platform
            if p is None or self.durum != "yer":
                return
            h = _sinir(hx, *self._yurume_siniri(p, duvara))
            fark = h - self.x
            adim = hiz * self.hiz_kat * self.dt
            if abs(fark) <= max(adim, .5):
                self.x = h
                return
            self.yon = 1 if fark > 0 else -1
            self._anim(anim)
            self.x += self.yon * adim
            yield

    def atla(self, hx, q=None, hy=None, tepe=None, hazirlik=.3, anim=ZIPLA, duvar=0):
        """(hx, hy) noktasına yay çizerek zıplar. q: konulacak platform; duvar: ±1 ise duvara tutunur."""
        if q is not None:
            hy = q.y
            hx = _sinir(hx, q.x0 + KEN, q.x1 - KEN)
        self._don(hx)
        if hazirlik:
            yield from self.bekle("av_sin" if anim is AV else "deli_sin" if anim is DELI else "kon", hazirlik)
        x0, y0 = self.x, self.y
        ust = min(y0, hy) - (tepe if tepe is not None else 8 + .1 * abs(hx - x0))
        vy = -math.sqrt(2 * G * (y0 - ust))
        T = -vy / G + math.sqrt(2 * (hy - ust) / G)
        vx = (hx - x0) / T
        self.durum, self.platform = "hava", None
        t = 0.
        while True:
            t += self.dt
            if t >= T:
                break
            self.x, self.y = x0 + vx * t, y0 + vy * t + .5 * G * t * t
            v = vy + G * t
            self._anim(anim[0] if v < -90 else anim[1] if v < 90 else anim[2])
            yield
        self.x, self.y = hx, hy
        if duvar:
            self.durum, self.yon = "duvar", duvar
            self._anim("tutun")
            return True
        p = self.dunya.bul(q.kimlik, hx) if q is not None else None
        if p is None:                          # hedef pencere bu arada gitmiş
            yield from self.d_dus(vx * .3, vy + G * T)
            return False
        self._kon(p)
        yield from self.oynat("kon")
        return True

    def d_dus(self, vx=0., vy=0., urktu=False, ceza=True):
        """Serbest düşüş. ceza: çok yüksekten düşerse XP kaybı olsun mu (ekran/boyut değişiminde olmaz)."""
        self.durum, self.platform = "hava", None
        y0 = self.y
        d = self.dunya
        while True:
            y0 = min(y0, self.y)                # yukarı fırlatıldıysa tepe noktasından ölçülür
            d = self.dunya
            vy = min(vy + G * self.dt, 900.)
            nx, ny = self.x + vx * self.dt, self.y + vy * self.dt
            if not (d.sol + KEN <= nx <= d.sag - KEN):
                nx, vx = _sinir(nx, d.sol + KEN, d.sag - KEN), 0.
            if ny < d.ust + 40:
                ny, vy = d.ust + 40, max(vy, 0.)
            if vy > 0:
                p = d.inis(nx, self.y, ny)
                if p is not None:
                    self.x = nx
                    self._kon(p)
                    break
            self.x, self.y = nx, ny
            self._anim("zipla" if vy < -90 else "havada" if vy < 90 else "dus")
            yield
        yield from self.oynat("kon")
        if self.y - y0 >= YUKSEK_DUSUS and ceza:        # çok yüksekten düştü: canı yandı, XP gider
            self.olaylar.append(("xp", -DUSME_CEZA, "dusme"))
            self.efekt(f"xp-{DUSME_CEZA}", dx=0., vy=-12., omur=1.6)
            yield from self.bekle("sersem", 1.8)
        elif self.y - y0 > 150:
            yield from self.bekle("kon", .5)
        if urktu:                              # tüyleri diken diken
            yield from self.bekle("kambur", self.rng.uniform(.6, 1.1))

    def d_asili(self):
        self.durum, self.platform = "tutulan", None
        d = self.dunya
        t = 0.
        while self.tutuluyor:
            d = self.dunya
            mx, my = self.imlec
            self.x = _sinir(mx - self.yon * TUT[0], d.sol - 10, d.sag + 10)
            self.y = _sinir(my + TUT[1] * self.boy, d.ust + 30, d.alt + 30)
            self._anim("asili" if t < 2.5 else "asili_sakin")
            t += self.dt
            yield
        self.y = min(self.y, d.alt)
        self.x = _sinir(self.x, d.sol + KEN, d.sag - KEN)
        yield from self.d_dus(*self._birakma_hizi, urktu=math.hypot(*self._birakma_hizi) > 260)

    # ------------------------------------------------------------ boş zaman davranışları
    def _sec(self):
        r, p = self.rng, self.platform
        if self.durum == "duvar":
            return self.d_duvar, ()
        if self.durum != "yer" or p is None:
            return self.d_dus, ()
        if self.uyku_istegi:
            self.uyku_istegi = False
            return self.d_uyu, ()
        if self.yardimci:
            pass                                    # ikinci kedi: mama ve tuvalet işi yok
        elif p.zemin and (self.mama is not None or (self.otomat_x is None
                                                     and self.saat - self.son_ilgi > self.mama_esik
                                                     and self.saat - self.son_mama > 240)):
            return self.d_mama, ()                  # uzun süredir kendi halinde: mama vakti
        elif p.zemin and self.otomat_x is not None and self.ac_mi():
            return self.d_otomat, ()                # acıktı: mama otomatına gider
        elif p.zemin and self.otokum_x is not None and self.kum is None:
            if self.saat >= self.kum_zamani:
                return self.d_otokum, ()            # tuvalet vakti: otomatik tuvalet
        elif p.zemin and ((self.kum is None and self.saat >= self.kum_zamani)
                          or (self.kum is not None and self.kum["durum"] == "bos")):
            return self.d_kum, ()                   # tuvalet vakti
        s = [(10, self.d_otur, ()), (6, self.d_bak, ()), (12, self.d_gezin, ()), (17, self.d_yalan, ()),
             (3, self.d_kasin, ()), (3, self.d_ger, ()), (2.5, self.d_esne, ()), (4, self.d_somun, ()),
             (3.5, self.d_yat, ()), (2, self.d_miyav, ()), (4.5, self.d_tirmala, ()), (1.5, self.d_yogur, ()),
             (1.5 * self.oyuncu ** 1.6, self.d_deli, ())]         # yavru çok daha sık delirir
        if self.somine_x is not None and p.zemin:
            s.append((7, self.d_somine, ()))                      # ateşin başı her zaman caziptir
        if self.cimen_x is not None and p.zemin and self.saat - self.son_cimen > CIMEN_ARASI:
            s.append((5 + 3 * self.kilo, self.d_cimen, ()))       # kilolu kedi çimene daha çok gider
        s.append((.4 + 24 * _sinir((self.yorgunluk - 150) / 90, 0, 1), self.d_uyu, ()))
        if self.kutu_x is not None and p.zemin and not self._dolu("kutuda"):
            s.append((7 * self.oyuncu ** .5, self.d_kutu, ()))
        yakinlar = [o for o in self.digerleri if self._yaninda(o, 420)]
        if yakinlar:                                        # yakında başka kedi var: selamlaş ya da kovalamaca oyna
            s.append((5, self.d_selam, (r.choice(yakinlar),)))
            s.append((3.5 * self.oyuncu, self.d_kovalamaca, (r.choice(yakinlar),)))
        hedefler = self._ulasilabilir()
        if hedefler:
            s.append((5 if p.zemin else 7, self.d_atla_sec, (hedefler,)))
        d = self.dunya
        for taraf, uc, duvar in ((1, p.x1, d.sag), (-1, p.x0, d.sol)):
            uzak = abs(duvar - taraf * self.duvar - self.x)
            if d.kapi.get(taraf) is not None:                     # bu kenarda duvar yok, komşu ekran var
                if p.zemin and not self.yardimci and not self.digerleri:      # (kediler aynı ekranda kalır)
                    s.append((2.5 if uzak < 500 else 1, self.d_ekran_gec, (taraf,)))
                continue
            if abs(duvar - uc) <= KEN - 1:                        # platform duvara değiyor
                s.append((3 if uzak < 500 else 1, self.d_tirman, (taraf,)))
            elif not p.zemin and abs(duvar - uc) - self.duvar <= YATAY_MAX - 10:
                s.append((2.5, self.d_duvara_atla, (taraf,)))
        if not p.zemin:
            s.append((4, self.d_asagi_bak, ()))
            if not any(q.y > p.y for q, _, _ in hedefler):        # aşağı inecek yol yok
                if self.mahsur_bas is None:
                    self.mahsur_bas = self.saat + r.uniform(40, 90)
                elif self.saat > self.mahsur_bas:
                    s.append((30, self.d_cesaret, ()))
            else:
                self.mahsur_bas = None
        if self.kor:                                # görmeyen kedi durgundur: az koşar, az zıplar, çok dinlenir
            kat = dict(d_deli=.12, d_gezin=.6, d_atla_sec=.25, d_tirman=.2, d_duvara_atla=0., d_kovalamaca=.2,
                       d_kutu=.5, d_ekran_gec=.3, d_asagi_bak=.3, d_somun=1.8, d_otur=1.4, d_yat=1.4, d_uyu=1.5)
            s = [(w * kat.get(fn.__name__, 1.), fn, arg) for w, fn, arg in s]
            s = [x for x in s if x[0] > 0]
        s = [x for x in s if x[1].__name__ != self._son or x[1].__name__ in ("d_otur", "d_gezin")]
        n = r.uniform(0, sum(x[0] for x in s))
        for w, fn, arg in s:
            n -= w
            if n <= 0:
                break
        self._son = fn.__name__
        return fn, arg

    def d_otur(self):
        yield from self.bekle("otur", self.rng.uniform(2, 6))

    def d_soluklan(self):
        """Seçilen davranışların hiçbiri ilerleyemedi (gidilecek yer dünyanın dışında kalmış olabilir): kedi yerinde
        koşup durmasın diye yarım saniye olduğu gibi bekler (yerdeyse oturur), sonra yeniden seçer."""
        if self.durum == "yer":
            self._anim("otur")
        t = 0.
        while t < .5:
            yield
            t += self.dt

    def d_bak(self):
        yield from self.bekle("etrafa_bak", 3 * self.rng.choice((1, 1, 2)))

    def d_gezin(self):
        r = self.rng
        if r.random() < .25 and not self.kor:  # bazen tırıs koşar (görmeyen kedi koşmaz)
            yield from self.git(self.x + r.choice((-1, 1)) * r.uniform(150, 400), KOS, "kos")
        else:
            yield from self.git(self.x + r.uniform(-260, 260))
        yield from self.bekle("otur", r.uniform(.5, 2))

    def _yala(self, anim, sure):
        """Yalanır. Dilini kullandığı hareketlerde bazen "mlem..." yazısı belirir."""
        r = self.rng
        mlem = None
        if anim != "yuz_yika" and sure > 2.5 and r.random() < MLEM_OLASILIK:    # (yüzünü patisiyle yıkar, dilsiz)
            mlem = r.uniform(.4, sure - 1.9)             # yazı, hareket bitmeden kaybolur
        self._anim(anim)
        t = 0.
        while t < sure:
            if mlem is not None and t >= mlem:
                self.efekt("mlem", omur=1.6)
                mlem = None
            yield
            t += self.dt

    def d_yalan(self):
        r = self.rng
        son = None
        for _ in range(r.choice((1, 1, 2, 2, 3))):
            a = r.choice([x for x in ("yala_pati", "yuz_yika", "yala_bacak", "yala_sirt") if x != son])
            son = a
            yield from self._yala(a, r.uniform(3, 7))
        yield from self.bekle("otur", r.uniform(.4, 1.2))

    def d_kasin(self):
        yield from self.bekle("kasin", self.rng.uniform(1.2, 2.5))
        yield from self.bekle("otur", .6)

    def d_ger(self):
        yield from self.oynat("ger")

    def d_esne(self):
        yield from self.oynat("esne")

    def _esyaya_git(self, x, kosarak=False):
        """Yerdeki bir eşyanın yanına / üstüne yürür. Varabildiyse True."""
        if x is None or self.platform is None or not self.platform.zemin:
            return False
        sol, sag = self._yurume_siniri(self.platform)
        if not (sol <= x <= sag):
            return False
        yield from (self.git(x, KOS * .6, "kos") if kosarak else self.git(x))
        return self.durum == "yer" and abs(self.x - x) < 2

    def _yastiga(self):
        """Yastık boşsa üstüne çıkar. Çıktıysa True."""
        if self.yastik_x is None or self._dolu("yastikta"):
            return False
        if not (yield from self._esyaya_git(self.yastik_x, abs(self.yastik_x - self.x) > 300)):
            return False
        if self.yastik_x is None or self._dolu("yastikta"):               # bu arada kalktı ya da doldu
            return False
        self.yastikta = True
        return True

    def d_somun(self):
        r = self.rng
        if self.yastik_x is not None and r.random() < .5:      # yastık varsa çoğu zaman onun üstünde
            yield from self._yastiga()
        yield from self.bekle("somun", r.uniform(6, 14))

    def d_somine(self):
        """Şöminenin başına gidip ateşe karşı somun olur, mırlar, mayışır."""
        r = self.rng
        sx = self.somine_x
        taraf = 1 if self.x >= sx else -1                      # bulunduğu yandan yanaşır
        sol, sag = self._yurume_siniri(self.platform)
        uzak = r.uniform(44, 58)                               # öbür kediler de oradaysa onların ötesine
        uzak += 34 * sum(1 for o in self.digerleri if o.davranis == "d_somine" and (o.x - sx) * taraf > 0)
        yer = sx + taraf * uzak
        if not (sol <= yer <= sag):
            taraf, yer = -taraf, sx - taraf * uzak
        if not (yield from self._esyaya_git(yer)):
            return
        self.yon = -taraf                                      # yüzü ateşe dönük
        yield from self.bekle("otur", r.uniform(1.5, 3))
        self._anim("somun")
        t, sure, grr = 0., r.uniform(10, 22), r.uniform(1, 3)
        while t < sure and self.somine_x is not None:
            grr -= self.dt
            if grr <= 0:
                self.efekt(r.choice(MIRLAMA))
                grr = r.uniform(2.5, 5)
            t += self.dt
            yield
        if self.somine_x is not None and r.random() < .6:      # sıcakta gözleri kapanır
            yield from self.bekle("uyukla", r.uniform(5, 12))
            self.yorgunluk += 40

    def d_yat(self):
        r = self.rng
        if self.hali_x is not None and r.random() < .7:        # halı varsa üstünde yuvarlanmayı sever
            yield from self._esyaya_git(self.hali_x + r.uniform(-14, 14))
        yield from self.bekle("yan_yat", r.uniform(4, 9))
        if r.random() < .4:
            yield from self.bekle("yuvarlan", r.uniform(2, 4))
            yield from self.bekle("yan_yat", r.uniform(1, 2))

    def _miyavla(self):
        self._anim("miyav")
        self.efekt("miyav")
        if self.saat - self.son_ses >= SES_ARASI:       # ses seyrek: en çok iki dakikada bir
            self.son_ses = self.saat
            self.sesler.append("miyv")
        yield from self.oynat("miyav")

    def d_miyav(self):
        yield from self._miyavla()
        yield from self.bekle("otur", 1.)

    def d_mama(self):
        """Ekranın köşesinde mama kabı belirir; gidip yer, kap puf diye kaybolur."""
        r, d = self.rng, self.dunya
        if self.mama is None:
            kose = r.choice((-1, 1))
            if self.kum is not None:                # kumun olduğu köşeye değil
                kose = -1 if self.kum["x"] > (d.sol + d.sag) / 2 else 1
            self.mama = [d.sag - 30 if kose > 0 else d.sol + 30, d.alt, 0, 0., False]
            self.son_mama = self.saat
            self.mama_esik = r.uniform(150, 300)
            self._don(self.mama[0])
            self._anim("av_farket")
            self.efekt("unlem")
            yield from self.bekle("av_farket", .8)
        bx = self.mama[0]
        kose = 1 if bx > self.x else -1             # kaba geldiği taraftan yanaşır
        if not (d.sol + EKRAN_PAY <= bx - kose * 28 <= d.sag - EKRAN_PAY):
            kose = -kose
        yer = bx - kose * 28
        yield from self.git(yer, KOS * .7, "kos")
        if self.mama is None or self.durum != "yer" or abs(self.x - yer) > 4:
            return
        self.yon = kose
        self._anim("ye")
        t, sure = 0., r.uniform(7, 11)
        while t < sure and self.mama is not None:
            self.mama[2] = min(2, int(3 * t / sure))
            t += self.dt
            yield
        elle = self.mama is not None and self.mama[4]
        fazla = elle and self._fazla_mama
        if self.mama is not None:
            self.mama[2] = 2
        self._fazla_mama = False
        self._yedi(fazla)
        if elle and not fazla:                      # kullanıcı aç kediyi besledi: XP
            self.olaylar.append(("xp", MAMA_XP, "mama"))
            self.efekt(f"xp{MAMA_XP}", dx=0., vy=-12., omur=1.6)
        yield from self.bekle("otur", .8)
        self.mama = None
        self.yorgunluk += 70
        yield from self._yala("yala_pati", r.uniform(2.5, 4))      # yemekten sonra temizlik
        yield from self.bekle("yuz_yika", r.uniform(2, 3.5))

    def _kazi(self, anim, sure, duvar=False):
        """Tırnaklarını sürter; sürttüğü yerden küçük parçalar ufalanıp dökülür."""
        r = self.rng
        self._anim(anim)
        t, sonraki = 0., 0.
        while t < sure:
            if t >= sonraki and len(self.kirinti) < 40:
                sonraki = t + r.uniform(.05, .12)
                for _ in range(r.choice((1, 2, 2, 3))):
                    if duvar:
                        self.kirinti.append([self.yon * r.uniform(19, 22), -r.uniform(36, 56),
                                             -self.yon * r.uniform(2, 22), r.uniform(-15, 25),
                                             0., r.uniform(.45, .8), r.randrange(4), r.choice((1, 2, 2))])
                    else:
                        self.kirinti.append([self.yon * r.uniform(20, 29), -r.uniform(1, 3),    # patilerin önünden
                                             self.yon * r.uniform(-12, 28), -r.uniform(35, 100),   # öne ve yukarı sıçrar
                                             0., r.uniform(.35, .65), r.randrange(4), r.choice((1, 2, 2))])
            t += self.dt
            yield

    def d_kum(self):
        """Kedi kumu bir köşede belirir; kedi gidip içine girer, kakasını yapar, üstünü eşeler.
        Kaka bir dakika kumda kalır: kullanıcı çöpe atarsa XP kazanır."""
        r, d = self.rng, self.dunya
        if self.kum is None:
            kose = r.choice((-1, 1))
            if self.agac_x is not None:             # kedi ağacı sağ köşede durur
                kose = -1
            if self.mama is not None:
                kose = -1 if self.mama[0] > (d.sol + d.sag) / 2 else 1
            self.kum = dict(x=d.sag - 42 if kose > 0 else d.sol + 42, y=d.alt, durum="bos", yas=0., kaka_yas=0.)
            self.kum_zamani = self.saat + self._kum_arasi()
            self._don(self.kum["x"])
            yield from self.bekle("av_farket", .7)
        kx = self.kum["x"]
        yield from self.git(kx, YURU * 1.4)
        if self.kum is None or self.durum != "yer" or abs(self.x - kx) > 4:
            return
        self.kumda = True
        self.yon = 1 if kx < (d.sol + d.sag) / 2 else -1        # yüzü ekranın içine dönük
        yield from self.bekle("kaka", r.uniform(3.5, 5))
        if self.kum is None:
            self.kumda = False
            return
        self.kum["durum"] = "kaka"
        yield from self._kazi("kazi", r.uniform(1.6, 2.4))        # üstünü eşeler
        self.kumda = False
        yield from self.git(self.x + self.yon * r.uniform(55, 95), KOS * .8, "kos")
        yield from self.bekle("otur", 1.)

    def d_otomat(self):
        """Mama otomatı: acıkınca gidip otomatın yemliğinden yer; kimsenin beslemesi gerekmez."""
        r, d = self.rng, self.dunya
        bx = self.otomat_x
        taraf = 1 if bx > self.x else -1
        if not (d.sol + EKRAN_PAY <= bx - taraf * 30 <= d.sag - EKRAN_PAY):
            taraf = -taraf
        yer = bx - taraf * 30
        yield from self.git(yer, KOS * .7, "kos")
        if self.otomat_x is None or self.durum != "yer" or abs(self.x - yer) > 4:
            return
        self.yon = taraf
        yield from self.bekle("ye", r.uniform(5, 8))
        self._yedi()
        self.olaylar.append(("xp", OTOMAT_XP, "otomat"))
        self.efekt(f"xp{OTOMAT_XP}", dx=0., vy=-12., omur=1.6)
        yield from self.bekle("yala_pati", r.uniform(2, 3.5))

    def d_otokum(self):
        """Otomatik kedi tuvaleti: gidip içine girer, işini görür; tuvalet kendini temizler."""
        r, d = self.rng, self.dunya
        kx = self.otokum_x
        self.kum_zamani = self.saat + self._kum_arasi()
        yield from self.git(kx, YURU * 1.4)
        if self.otokum_x is None or self.durum != "yer" or abs(self.x - self.otokum_x) > 4:
            return
        self.kumda = True
        self.yon = 1 if kx < (d.sol + d.sag) / 2 else -1
        yield from self.bekle("kaka", r.uniform(3.5, 5))
        yield from self._kazi("kazi", r.uniform(1.2, 2))
        self.kumda = False
        if self.otokum_x is not None:
            self.olaylar.append(("xp", OTOKUM_XP, "oto_kum"))
            self.efekt(f"xp{OTOKUM_XP}", dx=0., vy=-12., omur=1.6)
        yield from self.git(self.x + self.yon * r.uniform(55, 95), KOS * .8, "kos")
        yield from self.bekle("otur", 1.)

    def d_tirmala(self):
        """Tırnak törpüler: ekran kenarına yakınsa duvarı, değilse bastığı yeri
        (görev çubuğu ya da pencerenin üstü, bazen de pencerenin kenarı) kazır."""
        r, d, p = self.rng, self.dunya, self.platform
        if self.agac_x is not None and p.zemin and abs(self.x - self.agac_x) < 280 and r.random() < .7:
            taraf = 1 if self.x < self.agac_x else -1       # kedi ağacının direğini tırmalar
            yer = self.agac_x - taraf * (TIRMALA_UZAK - 3)
            yield from self.git(yer)
            if self.durum != "yer" or self.agac_x is None or abs(self.x - yer) > 3:
                return
            self.yon = taraf
            yield from self._kazi("tirmala", r.uniform(3, 5.5), duvar=True)
            yield from self.bekle("otur", r.uniform(.6, 1.4))
            return
        duvarlar = [taraf for taraf, uc, dv in ((1, p.x1, d.sag), (-1, p.x0, d.sol))
                    if d.kapi.get(taraf) is None and abs(dv - uc) <= KEN - 1 and abs(dv - self.x) < 330]
        if duvarlar and r.random() < .65:
            taraf = min(duvarlar, key=lambda t: abs((d.sag if t > 0 else d.sol) - self.x))
            xw = (d.sag if taraf > 0 else d.sol) - taraf * TIRMALA_UZAK
            yield from self.git(xw, duvara=True)
            if self.durum != "yer" or abs(self.x - xw) > 3:
                return
            self.yon = taraf
            yield from self._kazi("tirmala", r.uniform(3, 5.5), duvar=True)
        else:
            if not p.zemin and r.random() < .5:
                yield from self._kenara_git()
                if self.durum != "yer":
                    return
            yield from self._kazi("kazi", r.uniform(3, 5.5))
        yield from self.bekle("otur", r.uniform(.6, 1.4))

    def d_kutu(self):
        """Karton kutu: içine zıplar, saklanır, arada başını çıkarıp bakar.
        Saklanırken imleç yakınından geçerse içinden üstüne fırlar."""
        r = self.rng
        self.kutu_goruldu = True
        bx = self.kutu_x
        if abs(self.x - bx) > 30:
            self._don(bx)
            self._anim("av_farket")
            self.efekt("unlem")
            yield from self.bekle("av_farket", .5)
            yield from self.git(bx - (1 if bx > self.x else -1) * 34, KOS * .8, "kos")
        if self.kutu_x is None or self.durum != "yer" or not self.platform.zemin:
            return
        if self._dolu("kutuda"):                                # kutu dolu: başka kedi girmiş
            yield from self.bekle("otur", 1.5)
            return
        yield from self.atla(self.kutu_x, self.platform, tepe=18)
        if self.kutu_x is None or self.durum != "yer" or abs(self.x - self.kutu_x) > 4:
            return
        if self._dolu("kutuda"):                                # aynı anda atladılar, öbürü önce girdi: geri çıkar
            p = self.platform
            hx = self.x + r.choice((-1, 1)) * 40
            if not (p.x0 + KEN <= hx <= p.x1 - KEN):
                hx = 2 * self.x - hx
            yield from self.atla(hx, p, tepe=16, hazirlik=.15)
            return
        self.kutuda = True
        bitis = self.saat + r.uniform(10, 22)
        grr = 0.
        while self.saat < bitis and self.kutu_x is not None:
            # saklanır (yalnızca kulakları ve gözleri görünür), sonra başını çıkarır
            for anim, sure in (("somun", r.uniform(2.5, 5)), (r.choice(("otur", "etrafa_bak", "yala_pati")),
                                                              r.uniform(2, 4))):
                self._anim(anim)
                t = 0.
                while t < sure and self.kutu_x is not None:
                    self.x = self.kutu_x                # kutu sürüklenirse içindeki kedi de onunla gider
                    mx, my = self.imlec
                    if self.ustunde:                    # kutudayken sevilirse mırlar
                        self._anim("otur")
                        grr -= self.dt
                        if grr <= 0:
                            self.efekt(r.choice(MIRLAMA))
                            grr = r.uniform(.8, 1.3)
                    elif (anim == "somun" and self.ayar["kovala"] and self.imlec_hiz > IMLEC_ESIK
                          and 18 < abs(mx - self.x) < 75 and -10 < self.y - my < 60):
                        self.kutuda = False             # pusu: kutudan imlecin üstüne fırlar
                        self._don(mx)
                        yield from self.atla(mx, self.platform, tepe=14, hazirlik=0, anim=AV)
                        self.av_bekleme = min(self.av_bekleme, self.saat)
                        return
                    t += self.dt
                    yield
        if self.kutu_x is not None and self.durum == "yer":        # sıkıldı: dışarı atlar
            self.kutuda = False
            p = self.platform
            hx = self.x + r.choice((-1, 1)) * 36
            if not (p.x0 + KEN <= hx <= p.x1 - KEN):
                hx = 2 * self.x - hx
            yield from self.atla(hx, p, tepe=18)
        self.kutuda = False

    # ------------------------------------------------------------ iki kedi
    @property
    def diger(self):
        """Öbür kedilerin ilki (yoksa None)."""
        return self.digerleri[0] if self.digerleri else None

    def _dolu(self, bayrak):
        """Tek kedilik bir yer (kutu, yastık) başka bir kedi tarafından tutulmuş mu?"""
        return any(getattr(o, bayrak) for o in self.digerleri)

    def _yaninda(self, o, uzaklik):
        """Öbür kedi aynı yerde (aynı platformda), ayakta ve bu kadar yakın mı?"""
        return (o.durum == "yer" and self.durum == "yer" and o.platform is not None and self.platform is not None
                and o.platform.kimlik == self.platform.kimlik and abs(o.x - self.x) <= uzaklik
                and not o.kapaniyor and not o.gorunmez)

    def davet(self, tur, kaynak):
        """Öbür kedi oyuna çağırıyor. Boştaysa katılır (True), meşgulse aldırmaz."""
        if tur == "kac" and self.kor and self.rng.random() < .7:
            return False                            # görmeyen kedi kovalamacaya pek katılmaz
        if tur == "mama":                           # mama kokusu: uyumuyorsa ve yerdeyse gelir
            if not (self.durum == "yer" and self.platform is not None and self.platform.zemin
                    and not self.uyku_modu and not self.kapaniyor
                    and self.davranis not in ("d_sevil", "d_oyna", "d_olta", "d_kutu")):
                return False
            if any(o is not self and o.davranis == "d_mama_ortak" for o in kaynak.digerleri):
                return False                        # kabın karşısı dolu: bir ortak yeter
            self.basla(self.d_mama_ortak, kaynak)
            return True
        if not (self.bos and self.durum == "yer" and not self.uyku_modu and not self.kapaniyor
                and kaynak._yaninda(self, 500)):
            return False
        self.basla(self.d_selam_karsilik if tur == "selam" else self.d_kacis, kaynak)
        return True

    def d_mama_ortak(self, kaynak):
        """Öbür kedi elle besleniyor: kabın karşı yanına geçip o da yer. Tokken yerse o da kilo alır."""
        r = self.rng
        fazla = not self.ac_mi()
        m = kaynak.mama
        if m is None:
            return
        bx = m[0]
        taraf = 1 if kaynak.x < bx else -1          # öbür kedinin karşısına
        if abs(kaynak.x - bx) < 6:
            taraf = 1 if self.x > bx else -1
        d = self.dunya
        yer = bx + taraf * 28 * self.boy
        if not (d.sol + EKRAN_PAY <= yer <= d.sag - EKRAN_PAY):
            return
        yield from self.git(yer, KOS * .7, "kos")
        if kaynak.mama is None or self.durum != "yer" or abs(self.x - yer) > 4:
            return
        self.yon = -taraf
        self._anim("ye")
        t = 0.
        while kaynak.mama is not None and kaynak.mama[2] < 2 and t < 14:
            t += self.dt
            yield
        if t > 2.5:                                 # gerçekten yiyebildi
            self._yedi(fazla)
        yield from self.bekle("otur", .8)
        yield from self.bekle("yala_pati", r.uniform(2.5, 4))

    def d_cimen(self):
        """Kedi çimeni: gidip kemirir. Sindirime iyi gelir (kilosu daha çabuk gider)."""
        r, d = self.rng, self.dunya
        cx = self.cimen_x
        taraf = 1 if cx > self.x else -1
        if not (d.sol + EKRAN_PAY <= cx - taraf * 22 * self.boy <= d.sag - EKRAN_PAY):
            taraf = -taraf
        yer = cx - taraf * 22 * self.boy
        yield from self.git(yer, YURU * 1.3)
        if (self.cimen_x is None or self.durum != "yer" or abs(self.x - yer) > 4
                or self.saat - self.son_cimen <= CIMEN_ARASI):       # öbür kedi az önce yemiş
            return
        self.yon = taraf
        self.son_cimen = self.saat
        for o in self.digerleri:
            o.son_cimen = self.saat
        yield from self.bekle("ye", r.uniform(3.5, 5.5))
        self.olaylar.append(("cimen",))
        self.kilo_kredi = min(KILO_SURE - KILO_MIN_SURE, self.kilo_kredi + CIMEN_KREDI)
        yield from self.bekle("yala_pati", r.uniform(1.5, 2.5))

    def d_selam(self, o):
        """Başka bir kedinin (o) yanına gidip koklaşır; bazen de onu yalar."""
        r = self.rng
        t = 0.
        while o is not None and self._yaninda(o, 600) and abs(o.x - self.x) > 26 and t < 8:
            self._don(o.x)                          # o kıpırdasa da peşinden gider
            p = self.platform
            hx = _sinir(o.x - self.yon * 24, *self._yurume_siniri(p))
            if abs(hx - self.x) < 1:
                break
            self._anim("yuru")
            self.x += math.copysign(min(YURU * 1.3 * self.hiz_kat * self.dt, abs(hx - self.x)), hx - self.x)
            t += self.dt
            yield
        if o is None or not self._yaninda(o, 34):
            return
        self._don(o.x)
        if not o.davet("selam", self):              # öbürü meşgul: bir süre yanında oturur
            yield from self.bekle("otur", r.uniform(1, 2))
            return
        self.efekt("kalp", dx=self.yon * 12, vy=-12., omur=1.1)
        yield from self.bekle("otur", 1.6)
        if r.random() < .5 and self._yaninda(o, 40):
            yield from self._yala("yala_pati", r.uniform(2, 3.5))     # arkadaşını yalar
        yield from self.bekle("otur", .6)

    def d_selam_karsilik(self, kaynak):
        r = self.rng
        self._don(kaynak.x)
        yield from self.bekle("otur", 1.8)
        if kaynak.anim == "yala_pati":              # yalanıyor: gözlerini kapatıp mırlar
            t, grr = 0., 0.
            self._anim("somun")
            while kaynak.anim == "yala_pati" and t < 5:
                grr -= self.dt
                if grr <= 0:
                    self.efekt(r.choice(MIRLAMA))
                    grr = r.uniform(.9, 1.4)
                t += self.dt
                yield
        yield from self.bekle("otur", .5)

    def d_kovalamaca(self, o):
        """Kovalamaca: başka bir kediyi (o) kovalar; yakalarsa ikisi de yere yuvarlanır."""
        r = self.rng
        if o is None or not o.davet("kac", self):
            yield from self.bekle("otur", .8)
            return
        self._don(o.x)
        yield from self.bekle("deli_sin", .5)
        bitis = self.saat + r.uniform(5, 9)
        yakaladi = False
        while self.saat < bitis and o.davranis == "d_kacis" and self.durum == "yer":
            if o.durum == "yer" and abs(o.x - self.x) < 16 and self._yaninda(o, 16):
                o.yakalandi = yakaladi = True
                break
            self._don(o.x)
            hx = _sinir(o.x, *self._yurume_siniri(self.platform))
            if abs(hx - self.x) > 2:
                self._anim("deli_kos")
                self.x += math.copysign(min(AVKOS * 1.08 * self.hiz_kat * self.dt, abs(hx - self.x)), hx - self.x)
            else:
                self._anim("deli_sin")
            yield
        if yakaladi:
            self.efekt("kalp", dx=0., vy=-12., omur=1.)
            yield from self.bekle("tekmele", r.uniform(1.2, 2))
        yield from self.bekle("etrafa_bak", 1.2)

    def d_kacis(self, kovalayan):
        """Kovalamacada kaçan taraf: ondan uzağa koşar, köşeye sıkışınca üstünden atlar."""
        r = self.rng
        self.yakalandi = False
        bitis = self.saat + 10
        yield from self.bekle("deli_sin", .35)
        while (self.saat < bitis and not self.yakalandi and self.durum == "yer"
               and kovalayan.davranis == "d_kovalamaca"):
            p = self.platform
            sol, sag = self._yurume_siniri(p)
            yon = 1 if self.x >= kovalayan.x else -1
            hedef = sag if yon > 0 else sol
            if abs(hedef - self.x) < 3:             # köşe
                if abs(kovalayan.x - self.x) < 70 and sag - sol > 160:
                    yield from self.atla(_sinir(kovalayan.x - yon * r.uniform(70, 110), sol, sag), p,
                                         tepe=r.uniform(26, 34), hazirlik=0, anim=DELI)
                    continue
                self._don(kovalayan.x)
                self._anim("deli_sin")
                yield
                continue
            self.yon = 1 if hedef > self.x else -1
            self._anim("deli_kos")
            self.x += math.copysign(min(AVKOS * self.hiz_kat * self.dt, abs(hedef - self.x)), hedef - self.x)
            yield
        if self.yakalandi and self.durum == "yer":
            yield from self.bekle("yuvarlan", r.uniform(1.2, 2))

    def d_belir(self):
        """Açılış: puf bulutunun içinde top gibi dönerek belirir."""
        y0 = self.y
        self.gorunmez = False
        self.durum, self.platform = "hava", None
        self._anim("top_don")
        self.efektler.append(["bpuf", 0., 2., 0., 0., PUF])
        t, sure = 0., .85
        while t < sure:                          # dönerken iki küçük sekme
            self.y = y0 - abs(math.sin(t / sure * math.tau)) * 10 * (1 - t / sure)
            t += self.dt
            yield
        self.y = y0
        p = self.dunya.inis(self.x, self.y - 1, self.y + 1)
        if p is None:
            yield from self.d_dus()
            return
        self._kon(p)
        yield from self.oynat("kon")
        yield from self.bekle("etrafa_bak", 1.5)

    def d_kaybol(self):
        """Kapanış: top olur, döner ve puf diye kaybolur."""
        self.mama = None
        yield from self.bekle("top_don", .5)
        self.efektler.append(["bpuf", 0., 2., 0., 0., PUF])
        yield from self.bekle("top_don", .12)
        self.gorunmez = True
        yield from self.bekle("top_don", PUF)
        self.bitti = True
        while True:
            yield

    def d_yogur(self):
        r = self.rng
        if self.hali_x is not None and r.random() < .8:        # halıyı yoğurur
            yield from self._esyaya_git(self.hali_x + r.uniform(-14, 14))
        yield from self.bekle("yogur", r.uniform(3, 6))

    def d_deli(self):
        """Delilik nöbeti (zoomies): göz bebekleri gözün tamamını kaplar, oradan oraya koşar."""
        r = self.rng
        yield from self.bekle("deli_sin", r.uniform(.5, .9))
        for _ in range(r.randint(2, 5)):
            yield from self.git(self.x + r.choice((-1, 1)) * r.uniform(120, 340), AVKOS * 1.15, "deli_kos")
            if self.durum != "yer":
                return
            if r.random() < .45:
                yield from self.atla(self.x + self.yon * r.uniform(4, 30), self.platform,
                                     tepe=r.uniform(14, 34), hazirlik=0, anim=DELI)
            elif r.random() < .4:
                yield from self.bekle("deli_sin", r.uniform(.3, .6))
        yield from self.bekle("etrafa_bak", 1.5)

    def d_uyu(self):
        r = self.rng
        self.uyku_modu = True               # uyku hazırlığından itibaren fareyi kovalamaz
        p = self.platform
        sol, sag = self._yurume_siniri(p)
        yakin_sol = abs(self.x - sol) < abs(self.x - sag)
        if r.random() < .2:
            yakin_sol = not yakin_sol
        hx = sol if yakin_sol else sag
        if abs(hx - self.x) > 700:          # köşe çok uzaksa yakındaki bir yere kıvrılır
            hx = self.x + (-1 if yakin_sol else 1) * r.uniform(60, 200)
        yastikta = False
        uyuyanlar = [k for k in self.digerleri if k.uyuyor and self._yaninda(k, 2000) and not k.yastikta]
        if uyuyanlar:                                                 # başka bir kedi uyuyor: yanına kıvrılır
            o = min(uyuyanlar, key=lambda k: abs(k.x - self.x))
            hx = o.x + (30 if self.x > o.x else -30)
            yakin_sol = hx < o.x
        elif p.zemin and self.yastik_x is not None and not self._dolu("yastikta") and r.random() < .8:
            hx, yastikta = self.yastik_x, True                        # yastığı varsa orada uyur
        elif p.zemin and self.somine_x is not None and r.random() < .65:
            taraf = 1 if self.x >= self.somine_x else -1              # yoksa şöminenin sıcağında
            hx = self.somine_x + taraf * r.uniform(44, 60)
            if not (sol <= hx <= sag):
                hx = self.somine_x - taraf * 50
            yakin_sol = hx > self.somine_x                            # yüzü ateşe dönük
        if abs(hx - self.x) > 300:          # uzaksa tırıs gider
            yield from self.git(hx, KOS * .6, "kos")
        else:
            yield from self.git(hx)
        if yastikta and self.yastik_x is not None and abs(self.x - self.yastik_x) < 2 \
                and not self._dolu("yastikta"):
            self.yastikta = True
        self.yon = 1 if yakin_sol else -1
        yield from self.oynat("esne")
        yield from self.bekle("somun", r.uniform(2, 4))
        self.uyuyor = True
        yield from self.bekle("uyukla", r.uniform(2.5, 4.5))
        sure = r.uniform(*UYKU.get(self.ayar["uyku"], UYKU["normal"]))
        self._anim("uyu")
        t, z, buyuk = 0., .6, False
        while t < sure:
            z -= self.dt
            if z <= 0:
                self.efekt("Z" if buyuk else "z", dx=self.yon * (14 + (4 if buyuk else 0)), vy=-7., omur=2.)
                z, buyuk = 1.6, not buyuk
            t += self.dt
            yield
        self.uyuyor = False
        self.yorgunluk = 0.
        yield from self.bekle("uyukla", 1.2)
        yield from self.oynat("esne")
        yield from self.oynat("ger")

    def d_uyan(self):
        self.yorgunluk *= .5
        yield from self.bekle("uyukla", .35)
        yield from self.bekle("somun", .45)
        if self._sevme_alaninda():
            yield from self.d_sevil()
        else:
            yield from self.oynat("esne")
            yield from self.oynat("ger")

    def d_sevil(self):
        """Yere yatıp kendini sevdirir, mırlar."""
        r, d = self.rng, self.dunya
        if self.x - d.sol < 45:                 # ekran kenarındaysa uzun tarafı içeri baksın
            self.yon = -1
        elif d.sag - self.x < 45:
            self.yon = 1
        self._anim("yan_yat")
        uzak, t, grr = 0., 0., .25
        kalp = self.imlec_yol
        karin, faz = False, r.uniform(4, 8)         # bir süre yan yatar; sonra bazen karnını açar
        ikinci, orta, yarim = None, 0., 0.
        while uzak < 1.5:
            if self._sevme_alaninda():
                uzak = 0.
                faz -= self.dt
                if faz <= 0:
                    n = r.random()
                    if not karin and n < .22:       # ...bazen de pat diye kalkıp kaçar
                        yield from self._kac()
                        return
                    karin = not karin and n < .7
                    faz = r.uniform(4, 8)
                if t > .3:
                    self._anim("yuvarlan" if karin else "sevil")
                grr -= self.dt
                if grr <= 0:                        # "grr grr", "schnurr schnurr", "prrr prrr": çifter çifter
                    if ikinci is None:                 # iki sözcük yan yana durur, üst üste binmez
                        ikinci = r.choice(MIRLAMA)
                        yarim = (MIRLAMA_GEN[ikinci] + 3) / 2
                        orta = _sinir(self.yon * 16, -(47 - 2 * yarim), 47 - 2 * yarim)
                        self.efekt(ikinci, dx=orta - yarim)
                        grr = .3
                    else:
                        self.efekt(ikinci, dx=orta + yarim)
                        ikinci, grr = None, r.uniform(.8, 1.3)
                if self.imlec_yol - kalp > (55 if karin else 90):      # okşadıkça kalp çıkar
                    self.efekt("kalp", dx=r.uniform(-18, 22), vy=-14., omur=1.)
                    kalp = self.imlec_yol
                if self.imlec_durgun < 1.5:             # el kıpırdadıkça sevme süresi birikir (duran imleç saymaz)
                    self.sevme_sn += self.dt
                    if self.sevme_sn >= SEVME_XP_SURE:
                        self.sevme_sn -= SEVME_XP_SURE
                        self.olaylar.append(("xp", SEVME_XP, "sevme"))
                        self.efekt(f"xp{SEVME_XP}", dx=0., vy=-13., omur=1.6)
            else:
                uzak += self.dt
                kalp = self.imlec_yol
                if uzak > .4:
                    self._anim("yan_yat")
            p = self.platform                   # ekran kenarına sıkıştıysa yatarken biraz içeri kayar
            if p is not None and self.durum == "yer":
                yer = _sinir(self.x, *self._yurume_siniri(p))
                self.x += _sinir(yer - self.x, -50 * self.dt, 50 * self.dt)
            t += self.dt
            yield
        yield from self.bekle("yan_yat", r.uniform(1, 2.5))
        if r.random() < .4:
            yield from self.oynat("ger")

    def _kac(self):
        """Sevilirken canı sıkıldı: toparlanıp imleçten uzağa koşar, sonra dönüp bakar."""
        r = self.rng
        self.sevme_yasak = self.saat + r.uniform(4, 7)
        yield from self.bekle("kon", .22)
        if self.durum != "yer":
            return
        sol, sag = self._yurume_siniri(self.platform)
        yon = -1 if self.imlec[0] > self.x else 1
        hedef = self.x + yon * r.uniform(180, 340)
        if not (sol + 30 <= hedef <= sag - 30):     # o tarafta yer yok: öbür yana
            hedef = self.x - yon * r.uniform(180, 340)
        yield from self.git(hedef, KOS * 1.1, "kos")
        self._don(self.imlec[0])
        yield from self.bekle("otur", r.uniform(1.2, 2.5))

    # ------------------------------------------------------------ baş dönmesi
    def d_don(self):
        """İmleç çevresinde halkalar çiziyor: olduğu yerde onu izleyerek döner, birkaç turda başı döner."""
        r = self.rng
        self.son_ilgi = self.saat
        sinir = math.tau * r.uniform(2.6, 3.6)
        while self._tur_bos < .7 and self.imlec_durgun < .7:
            if abs(self.tur_acisi) >= sinir:
                self.basla(self.d_sersem)
                yield
                return
            # imlecin yönüne göre 16 adımda döner: yandan -> önden yukarı bakış -> öbür yan -> önden aşağı
            mx, my = self.imlec
            dx, dy = mx - self.x, my - (self.y - 22)
            if abs(dx) > 3:
                self.yon = 1 if dx > 0 else -1
            self.don_kare = min(8, max(0, round(math.degrees(math.atan2(abs(dx), -dy)) / 22.5)))
            self._anim("don")
            yield
        self.av_bekleme = min(self.av_bekleme, self.saat)       # dönmeyi bıraktı: normal ava dönebilir

    def d_sersem(self):
        """Başı döndü: sallanır, bazen devrilir, kafasını silkeler; bir süre fareyi kovalamaz."""
        r = self.rng
        self.tur_acisi, self._onceki_aci = 0., None
        self.av_bekleme = self.don_yasak = self.saat + r.uniform(25, 50)
        yield from self.bekle("sersem", r.uniform(2.8, 4))
        if r.random() < .5:
            yield from self.bekle("yan_yat", r.uniform(1.5, 3))
        yield from self.bekle("kasin", .9)
        yield from self.bekle("otur", 1.)

    # ------------------------------------------------------------ zıplama, tırmanma
    def _ulasilabilir(self):
        """Bulunduğu platformdan gidilebilecek yerler: [(platform, kalkış x, iniş x)]."""
        p, d, r = self.platform, self.dunya, self.rng
        sonuc = []
        for q in d.platformlar:
            if q is p or q.x1 - q.x0 < 2 * KEN + 6:
                continue
            fark = p.y - q.y                           # artı: q daha yukarıda
            if fark >= 0:
                if fark > ZIPLA_MAX or (fark < 6 and q.kimlik == p.kimlik):
                    continue
                lx = _sinir(self.x, q.x0 + KEN, q.x1 - KEN)
                sx = _sinir(lx, p.x0 + KEN, p.x1 - KEN)
                if abs(sx - lx) < 24:                  # tam altındaysa biraz geriden atlasın
                    for yon in r.sample((-1, 1), 2):
                        s2 = lx + yon * r.uniform(28, 60)
                        if p.x0 + KEN <= s2 <= p.x1 - KEN:
                            sx = s2
                            break
                if abs(sx - lx) <= YATAY_MAX:
                    sonuc.append((q, sx, lx))
            elif -fark <= DUS_MAX:
                for uc, yon in ((p.x0, -1), (p.x1, 1)):
                    lx = uc + yon * r.uniform(16, 38)
                    if d.sol + KEN <= lx <= d.sag - KEN and q.icinde(lx, -KEN):
                        sonuc.append((q, uc - yon * (KEN + 2), lx))
        return sonuc

    def d_atla_sec(self, hedefler):
        r = self.rng
        q, sx, lx = r.choice(hedefler)
        yield from self.git(sx)
        if self.durum != "yer":
            return
        self._don(lx)
        q = self.dunya.bul(q.kimlik, lx)
        if q is None or abs(self.x - lx) > YATAY_MAX + 20:
            return
        if q.y > self.y:
            yield from self.bekle("asagi_bak", r.uniform(.8, 2))
        else:
            yield from self.bekle("av_farket", r.uniform(.4, 1))
        yield from self.atla(lx, q)

    def _kenara_git(self):
        p = self.platform
        d = self.dunya
        uclar = [(p.x0 + 16, -1), (p.x1 - 16, 1)]
        uclar = [u for u in uclar if d.sol + 60 < u[0] < d.sag - 60] or uclar
        hx, yon = min(uclar, key=lambda u: abs(u[0] - self.x))
        yield from self.git(hx)
        self.yon = yon

    def _asagi_hedef(self):
        d = self.dunya
        lx = _sinir(self.x + self.yon * self.rng.uniform(26, 44), d.sol + KEN, d.sag - KEN)
        return lx, d.inis(lx, self.y + 1, d.alt + 1)

    def d_asagi_bak(self):
        """Pencerenin kenarından aşağı bakar; yüksek değilse atlar."""
        r = self.rng
        yield from self._kenara_git()
        yield from self.bekle("asagi_bak", r.uniform(2, 4))
        if self.durum != "yer" or self.platform.zemin:
            return
        lx, q = self._asagi_hedef()
        if q is not None and q.y - self.y <= DUS_MAX and r.random() < .6:
            yield from self.atla(lx, q)
        elif r.random() < .5:
            yield from self._miyavla()

    def d_cesaret(self):
        """Yüksekte uzun süre mahsur kaldıysa sonunda cesaretini toplayıp atlar."""
        r = self.rng
        yield from self._kenara_git()
        yield from self.bekle("asagi_bak", r.uniform(2, 3.5))
        if self.durum != "yer" or self.platform.zemin:
            return
        yield from self._miyavla()
        yield from self.bekle("asagi_bak", 1.)
        lx, q = self._asagi_hedef()
        if q is None:
            return
        yield from self.atla(lx, q, hazirlik=.6)
        yield from self.bekle("kon", .9)

    def _tirman_git(self, hy):
        """Duvarda hy yüksekliğine kadar tırmanır/iner. Bir yere basarsa True döner."""
        d = self.dunya
        self._anim("tirman")
        while abs(hy - self.y) > 1:
            d = self.dunya
            yon = -1 if hy < self.y else 1
            ny = self.y + yon * TIRMAN * self.hiz_kat * (1 if yon < 0 else .8) * self.dt
            if yon > 0:
                p = d.inis(self.x, self.y, ny)
                if p is not None:
                    self._kon(p)
                    self._anim("otur")
                    return True
            self.y = max(ny, d.ust + 64)
            if self.y <= d.ust + 64 and yon < 0:
                break
            yield
        return False

    def _duvar_hedefleri(self, y=None):
        """Duvardan zıplanabilecek pencere üstleri: [(platform, iniş x)]."""
        d = self.dunya
        sonuc = []
        for q in d.platformlar:
            if q.zemin or q.x1 - q.x0 < 2 * KEN + 6:
                continue
            lx = q.x1 - KEN if self.yon > 0 else q.x0 + KEN
            if abs(lx - self.x) > YATAY_MAX or (lx - self.x) * self.yon > 0:
                continue
            if y is None or -DUS_MAX <= y - q.y <= 50:
                sonuc.append((q, lx))
        return sonuc

    def d_tirman(self, taraf):
        """Ekranın kenarına gidip tırmanır."""
        r, d = self.rng, self.dunya
        xw = d.sag - self.duvar if taraf > 0 else d.sol + self.duvar
        yield from self.git(xw, duvara=True)
        if self.durum != "yer" or abs(self.x - xw) > 3:
            return
        self.x, self.yon = xw, taraf
        self.durum, self.platform = "duvar", None
        tavan = d.ust + 64
        hedef = None
        adaylar = [h for h in self._duvar_hedefleri() if tavan < h[0].y + 10 < self.y - 20]
        if adaylar and r.random() < .75:
            hedef = r.choice(adaylar)
            hy = hedef[0].y + r.uniform(4, 22)
        else:
            hy = r.uniform(max(tavan, self.y - 420), max(tavan, self.y - 60))
        yield from self._tirman_git(hy)
        yield from self.bekle("tutun", r.uniform(1.5, 4))
        yield from self.d_duvar(hedef)

    def d_duvara_atla(self, taraf):
        """Pencerenin üstünden ekran kenarına atlayıp tutunur."""
        d, p = self.dunya, self.platform
        xw = d.sag - self.duvar if taraf > 0 else d.sol + self.duvar
        yield from self.git(p.x1 - KEN if taraf > 0 else p.x0 + KEN)
        if self.durum != "yer" or abs(xw - self.x) > YATAY_MAX:
            return
        yield from self.bekle("av_farket", .6)
        yield from self.atla(xw, hy=min(self.y + self.rng.uniform(0, 25), d.alt - 30), duvar=taraf)
        yield from self.bekle("tutun", self.rng.uniform(1, 2.5))
        yield from self.d_duvar()

    def d_duvar(self, hedef=None):
        """Duvarda tutunuyor: ya yakındaki bir pencereye atlar ya da aşağı iner."""
        r, d = self.rng, self.dunya
        if hedef is None:
            adaylar = self._duvar_hedefleri(self.y)
            if adaylar and r.random() < .6:
                hedef = r.choice(adaylar)
        if hedef is not None:
            q = self.dunya.bul(hedef[0].kimlik, hedef[1])
            if q is not None and -DUS_MAX <= self.y - q.y <= 50:
                yield from self.atla(hedef[1], q, hazirlik=0)
                return
        yield from self.bekle("tutun", r.uniform(.5, 2))
        d = self.dunya
        lx = _sinir(self.x - self.yon * r.uniform(30, 50), d.sol + KEN, d.sag - KEN)
        q = d.inis(lx, self.y + 1, d.alt + 1)
        if q is not None and q.y - self.y <= DUS_MAX * .6 and r.random() < .5:
            yield from self.atla(lx, q, hazirlik=0)
            return
        indi = yield from self._tirman_git(d.alt + 50)
        if not indi:
            yield from self.d_dus()

    # ------------------------------------------------------------ ekranlar arası geçiş
    def _ekran_gec(self, taraf, hiz=YURU, anim="yuru"):
        """Zeminden komşu ekrana geçer: zeminler aynı hizadaysa yürüyerek, değilse zıplayarak.
        Sınıra gelince self.gecis'i işaretler; arayüz dünyayı değiştirip ekran_degisti() çağırır."""
        d = self.dunya
        fark = d.kapi.get(taraf)
        if fark is None or self.durum != "yer" or not self.platform.zemin:
            return False
        kenar = d.sag if taraf > 0 else d.sol
        yield from self.git(kenar - taraf * KEN, hiz, anim, duvara=True)
        if self.durum != "yer" or not self.platform.zemin or abs(self.x - (kenar - taraf * KEN)) > 3:
            return False
        self.yon = taraf
        self.geciyor = True
        yuru = abs(fark) < 2
        if yuru:
            self._anim(anim)
            while (kenar - self.x) * taraf > 0:
                self.x += taraf * min(hiz * self.dt, abs(kenar - self.x))
                yield
        else:
            yield from self.bekle("asagi_bak" if fark > 0 else "av_farket", .6)
        self.gecis = taraf
        yield                                   # arayüz bu arada dünyayı değiştirir
        if self.gecis is not None:              # geçilemedi (ekran bu arada kalkmış)
            self.gecis, self.geciyor = None, False
            self.x = _sinir(self.x, self.dunya.sol + KEN, self.dunya.sag - KEN)
            return False
        d = self.dunya
        if yuru and self.durum == "yer":
            yield from self.git(self.x + taraf * self.rng.uniform(50, 120), hiz, anim)
        else:
            yield from self.atla(self.x + taraf * (KEN + self.rng.uniform(28, 50)), d.zemin, hazirlik=.25)
        self.geciyor = False
        return True

    def d_ekran_gec(self, taraf):
        if (yield from self._ekran_gec(taraf)):
            yield from self.bekle("etrafa_bak", 1.5)

    # ------------------------------------------------------------ av: imleç ve oyuncak
    def _hedefe_platform(self, hx, hy):
        """Hedefe daha yakın, buradan zıplanabilir bir platform varsa (platform, iniş x)."""
        p = self.platform
        en = None
        simdi = abs(hx - _sinir(hx, p.x0, p.x1)) + abs(hy - p.y)
        for q in self.dunya.platformlar:
            if q is p or not (-DUS_MAX <= p.y - q.y <= ZIPLA_MAX):
                continue
            a, b = max(q.x0 + KEN, self.x - YATAY_MAX), min(q.x1 - KEN, self.x + YATAY_MAX)
            if a > b:
                continue
            lx = _sinir(hx, a, b)
            uz = abs(hx - lx) + abs(hy - q.y)
            if uz < simdi - 25 and (en is None or uz < en[0]):
                en = (uz, q, lx)
        return en and (en[1], en[2])

    def _vur(self, oy):
        """Pati oyuncağa değdiyse fırlat."""
        if oy is None or not oy.canli or oy.tutulan or oy.kedide:
            return
        if abs(oy.x - self.x) < 30 and -8 < self.y - oy.y < 62:
            r = self.rng
            oy.vur(self.yon * r.uniform(90, 240) * r.choice((1, 1, 1, -.6)), -r.uniform(150, 300))

    def _av_adimi(self, hedef, oy=None, a=AV_TAKIM):
        """Avın peşinde tek bir hamle: koş, sin ve atıl, uzan ya da pati at."""
        r, p = self.rng, self.platform
        hx, hy = hedef()
        dx, yuk = hx - self.x, self.y - hy
        adx = abs(dx)
        self._don(hx)
        if adx > 46:                                    # uzakta: koş
            sx = _sinir(hx, p.x0 + KEN, p.x1 - KEN)
            if abs(sx - self.x) > 3:
                self._anim(a["kos"])
                self.x += math.copysign(min(a["hiz"] * self.hiz_kat * self.dt, abs(sx - self.x)), sx - self.x)
                yield
                return
        if adx > 46 or yuk > 70 or yuk < -8:            # buradan ulaşılamıyor
            d = self.dunya
            taraf = 1 if hx > d.sag + 6 else -1 if hx < d.sol - 6 else 0
            if (taraf and oy is None and p.zemin and d.kapi.get(taraf) is not None
                    and not self.yardimci and not self.digerleri):
                yield from self._ekran_gec(taraf, AVKOS, "av_kos")      # av öbür ekranda
                return
            h = self._hedefe_platform(hx, hy)
            if h is not None:
                yield from self.atla(h[1], h[0], hazirlik=.25)
                return
            self._anim(a["izle"])                       # gözünü ayırmadan izler
            yield
            return
        if yuk > 18:                                    # yukarıda ama erişilir
            if adx < 12:
                yield from self.bekle(a["uzan"], .7 * a["bekle"])
                self._vur(oy)
                return
            yield from self.bekle(a["sin"], r.uniform(.3, .7) * a["bekle"])
            hx, hy = hedef()
            p = self.platform
            lx = _sinir(hx + self.yon * 10, p.x0 + KEN, p.x1 - KEN)
            yield from self.atla(lx, p, tepe=_sinir(self.y - hy - 20, 10, 70), hazirlik=0, anim=a["atla"])
            self._vur(oy)
            return
        if adx < 20:                                    # burnunun dibinde
            yield from self.bekle(a["pati"], .5 * a["bekle"] + .1)
            self._vur(oy)
            return
        yield from self.bekle(a["sin"], r.uniform(.35, .8) * a["bekle"])   # sin, popoyu salla, atıl
        hx, hy = hedef()
        p = self.platform
        lx = _sinir(hx, p.x0 + KEN, p.x1 - KEN)
        if abs(lx - self.x) > 6:
            yield from self.atla(lx, p, hazirlik=0, anim=a["atla"])
        self._vur(oy)

    def d_avla(self):
        """Hareket eden imleci lazer noktası gibi kovalar."""
        r = self.rng
        bitis = self.saat + r.uniform(8, 20)
        self.son_ilgi = self.saat
        self._don(self.imlec[0])
        self._anim("av_farket")
        self.efekt("unlem")
        yield from self.bekle("av_farket", .55)
        while self.saat < bitis and self.imlec_durgun < 2.5:
            if self.durum != "yer":
                yield
                continue
            if not self._av_bolgesinde(1.2):            # imleç uzaklaştı ya da başka bir yüksekliğe çıktı:
                self._don(self.imlec[0])                # arkasından bir an bakar, dönmezse bırakır
                yield from self.bekle("av_farket", .9)
                if not self._av_bolgesinde(1.2):
                    break
                continue
            if self.ustunde:                            # yakaladı!
                yield from self.bekle("pati_at", .6)
                if self._sevme_alaninda() and self.imlec_hiz < 60:
                    self.av_bekleme = self.saat + r.uniform(12, 40)
                    yield from self.d_sevil()
                    return
                continue
            yield from self._av_adimi(lambda: self.imlec)
        self.av_bekleme = self.saat + r.uniform(12, 40)
        if self.durum == "yer":
            yield from self.bekle("etrafa_bak", 1.5)

    def d_olta(self):
        """Tüylü olta: imleçten sarkan tüyün peşinde, olta bırakılana kadar kesintisiz delilik."""
        r, ol = self.rng, self.olta
        self._don(ol.x)
        self._anim("deli_sin")
        self.efekt("unlem")
        yield from self.bekle("deli_sin", .35)
        while ol.canli and self.olta is ol:              # (olta kaldırıldıysa delilik biter)
            if self.durum != "yer":
                yield
                continue
            if (self.saat > self._olta_bekleme and abs(ol.x - self.x) < 24 and -4 < self.y - ol.y < 58
                    and ol.hiz() < 280 and ol.pin is None and not ol.yuk and r.random() < .45):
                yield from self._olta_tut(ol)            # tüyü yakaladı!
                continue
            yield from self._av_adimi(lambda: (ol.x, ol.y), ol, DELI_TAKIM)
        self.av_bekleme = max(self.av_bekleme, self.saat + r.uniform(8, 15))
        self.yorgunluk += 60
        if self.durum == "yer":                         # oyun bitti: yorgunluktan yere serilir
            yield from self.bekle("yan_yat", r.uniform(3, 5))

    def _olta_tut(self, ol):
        """Tüyü yakaladı ve bırakmıyor. İmleç sertçe çekilirse ip süner ve tüy elinden kurtulup geri yaylanır;
        yumuşakça yukarı kaldırılırsa kedi tüye asılı kalır ve imleçle birlikte taşınır."""
        r = self.rng
        self._oltada = ol
        self._don(ol.x)
        alcak = self.y - ol.y < 30
        anim, tut = ("tekmele", (2., 24.)) if alcak else ("sarki", (3.5, 62.))     # yerde tekmeler / uzanıp kavrar
        t, sure, gergin = 0., r.uniform(2.5, 5), 0.
        while ol.canli and self.olta is ol and t < sure:
            ol.pin = (self.x + self.yon * tut[0], self.y - tut[1])
            self._anim(anim)
            g = ol.gerilme
            if g > 1.5 or (g > 1.1 and self.imlec_hiz > 300):      # sertçe çekildi: süner, sonra bırakır
                break
            if g > 1.03 and anim != "sarki":                       # çekilince ayağa kalkıp uzanır
                anim, tut = "sarki", (3.5, 62.)
            yukari = self.imlec[1] < self.y - 62 - ol.boy * .85    # imleç ipin boyu kadar yukarıda
            gergin = gergin + self.dt if (g > 1.04 and yukari and anim == "sarki") else 0.
            if gergin > .25:                                       # yumuşakça kaldırılıyor
                yield from self._olta_sark(ol)
                return
            t += self.dt
            yield
        ol.birak()
        self._oltada = None
        self._olta_bekleme = self.saat + r.uniform(1., 2.)
        yield from self.bekle("deli_sin", .4)

    def _olta_sark(self, ol):
        """Tüye asılı: fare -> ip -> kedi zincirleme hareket eder. Bir yere değince iner, savrulursa düşer."""
        r = self.rng
        ol.pin, ol.yuk = None, True
        self.durum, self.platform = "hava", None
        self._anim("sarki")
        t, sure = 0., r.uniform(6, 10)
        while ol.canli and self.olta is ol and t < sure:
            d = self.dunya
            nx, ny = _sinir(ol.x - self.yon * 3.5, d.sol + KEN, d.sag - KEN), ol.y + 62
            if ny > self.y:                                        # alçalıyor: zemine ya da bir pencereye basabilir
                p = d.inis(nx, self.y, ny)
                if p is not None:
                    self.x = nx
                    self._kon(p)
                    break
            self.x, self.y = nx, max(ny, d.ust + 66)
            if ol.hiz() > 560:                                     # savruldu: tutunamaz
                break
            t += self.dt
            yield
        vx, vy = ol._v
        ol.yuk = False
        self._oltada = None
        self._olta_bekleme = self.saat + r.uniform(1., 2.)
        if self.durum == "yer":
            yield from self.oynat("kon")
        else:
            yield from self.d_dus(_sinir(vx, -420, 420), _sinir(vy, -420, 420))

    def d_oyna(self):
        """Oyuncak ömrü bitip puf diye kaybolana kadar onunla oynar."""
        r, oy = self.rng, self.oyuncak
        self._don(oy.x)
        self._anim("av_farket")
        self.efekt("unlem")
        yield from self.bekle("av_farket", .4)
        tekme = self.saat + r.uniform(2, 5)
        while oy.canli and self.oyuncak is oy:          # (oyuncak değiştirildi ya da kaldırıldıysa oyun biter)
            if self.durum != "yer":
                yield
                continue
            if oy.tutulan:                              # kullanıcının elinde: gözüyle takip eder
                self._don(oy.x)
                self._anim("av_sin" if abs(oy.x - self.x) < 90 else "av_farket")
                yield
                continue
            yakin = abs(oy.x - self.x) < 18 and -4 <= self.y - oy.y <= 26 and oy.hiz() < 80 and not oy.kedide
            if yakin and self.saat > tekme and r.random() < .5:
                yield from self._tekmele(oy)            # sırtüstü yatıp arka ayaklarıyla tekmeler
                tekme = self.saat + r.uniform(4, 8)
            else:
                yield from self._av_adimi(lambda: (oy.x, oy.y + oy.r), oy)
        self.av_bekleme = max(self.av_bekleme, self.saat + r.uniform(5, 12))
        if self.durum == "yer":
            self.efekt("soru")
            yield from self.bekle("etrafa_bak", 2.)

    def _tekmele(self, oy):
        r = self.rng
        self._don(oy.x)
        oy.kedide, self._tuttugu = True, oy
        oy.vx = oy.vy = 0.
        self._anim("tekmele")
        t, sure = 0., r.uniform(1.6, 3.2)
        while t < sure and oy.canli:
            oy.x = self.x + self.yon * 2
            oy.y = self.y - 24 + math.sin(self.at * 28) * 1.5
            oy.aci += 9 * self.dt
            t += self.dt
            yield
        oy.kedide, self._tuttugu = False, None
        if oy.canli:
            oy.vur(self.yon * r.uniform(-120, 170), -r.uniform(200, 320))
            yield from self.bekle("yuvarlan", .5)
