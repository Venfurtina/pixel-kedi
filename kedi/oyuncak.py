"""Oyuncakların fiziği (arayüzden bağımsız)."""
import math

YERCEKIMI = 620.

TURLER = {
    "yumak": dict(ad="Yün yumağı", r=7., sek=.5, surt=1.3, kare=8),
    "top": dict(ad="Top", r=7., sek=.78, surt=.5, kare=8),
    "fare": dict(ad="Oyuncak fare", r=5., sek=.3, surt=2.6, kare=2),
}


class Oyuncak:
    def __init__(self, tur, x, y, vx=0., vy=0., omur=25.):
        t = TURLER[tur]
        self.tur, self.r, self.sek, self.surt, self.kare_sayisi = tur, t["r"], t["sek"], t["surt"], t["kare"]
        self.x, self.y, self.vx, self.vy = x, y, vx, vy
        self.omur, self.yas = omur, 0.
        self.canli = True
        self.tutulan = False     # kullanıcı fareyle tutuyor
        self.kedide = False      # kedi patilerinin arasında
        self.yerde = False
        self.aci = 0.
        self.yon = 1

    def hiz(self):
        return math.hypot(self.vx, self.vy)

    def vur(self, vx, vy):
        self.vx, self.vy = vx, vy
        self.yerde = False

    def adim(self, dt, dunya):
        self.yas += dt
        if self.yas >= self.omur:
            self.canli = False
            return
        if self.tutulan or self.kedide:
            return
        r, d = self.r, dunya
        if abs(self.vx) > 4:
            self.yon = 1 if self.vx > 0 else -1
        if self.yerde:
            p = d.inis(self.x, self.y + r - 2, self.y + r + 2)
            if p is None:
                self.yerde = False
            else:
                self.y = p.y - r
                self.vx *= math.exp(-self.surt * dt)
                if abs(self.vx) < 3:
                    self.vx = 0.
        else:
            self.vy = min(self.vy + YERCEKIMI * dt, 1200.)
        nx, ny = self.x + self.vx * dt, self.y + self.vy * dt
        if nx < d.sol + r:
            nx, self.vx = d.sol + r, abs(self.vx) * self.sek
        elif nx > d.sag - r:
            nx, self.vx = d.sag - r, -abs(self.vx) * self.sek
        if not self.yerde:
            if ny < d.ust + r:
                ny, self.vy = d.ust + r, abs(self.vy) * self.sek
            if self.vy > 0:
                p = d.inis(nx, self.y + r, ny + r)
                if p is not None:
                    ny = p.y - r
                    if self.vy * self.sek > 45:
                        self.vy = -self.vy * self.sek
                        self.vx *= .85
                    else:
                        self.vy, self.yerde = 0., True
        self.aci += (nx - self.x) / r
        self.x, self.y = nx, ny

    def kare(self):
        if self.tur == "fare":
            return int(self.yas * 7) % 2 if self.hiz() > 8 else 0
        return int(self.aci / math.tau * self.kare_sayisi) % self.kare_sayisi


class Olta:
    """Tüylü olta: imlecin ucundan sarkan ip ve ucundaki tüy.

    İp, aralarındaki uzaklık sabit tutulan bir dizi noktadır (verlet benzetimi): her nokta
    bir önceki konumundan gelen hızını korur, yerçekimiyle düşer, sonra komşusuyla arasındaki
    ip boyu yeniden kurulur. Tüy hafif olduğu için havada daha çok sürüklenir.

    Kedi tüyü yakalayınca uç onun patilerine sabitlenir (pin). İmleç uzaklaşırsa ip süner
    (gerilme > 1); bırakılınca geri yaylanır. Kedi tüye asılı taşınırken (yuk) uç ağırlaşır.
    """
    N, L = 8, 5.5              # nokta sayısı, parça boyu (sprite pikseli)

    def __init__(self, x, y, omur=60.):
        self.p = [[x, y + i * self.L] for i in range(self.N)]
        self.q = [list(a) for a in self.p]          # bir önceki konumlar
        self.tur, self.r = "olta", 4.
        self.omur, self.yas = omur, 0.
        self.canli = True
        self.tutulan = self.kedide = False          # kedinin gözünde sıradan bir oyuncak gibi davranır
        self.pin = None                             # kedi tüyü tutuyorsa ucun sabitlendiği nokta
        self.yuk = False                            # kedi tüye asılı: uç ağır
        self.gerilme = 0.                           # imleç ile uç arası / ipin boyu (1'den büyükse ip sünmüş)
        self._geri = False
        self._h = .012
        self._v = (0., 0.)

    @property
    def x(self):
        return self.p[-1][0]

    @property
    def y(self):
        return self.p[-1][1]

    @property
    def boy(self):
        return self.L * (self.N - 1)

    def hiz(self):
        return math.hypot(*self._v)

    def vur(self, vx, vy):
        """Kedi pati attı: tüy o yöne savrulur."""
        for i, pay in ((-1, 1.), (-2, .5)):
            self.q[i][0] = self.p[i][0] - vx * self._h * pay
            self.q[i][1] = self.p[i][1] - vy * self._h * pay

    def birak(self):
        """Kedi tüyü bıraktı: sünmüş ip geri yaylanır."""
        if self.pin is not None:
            self.pin = None
            self._geri = True

    def adim(self, dt, uc, dunya):
        """uc: ipin bağlı olduğu nokta (imleç)."""
        if dt <= 0.:                                     # (saat ilerlemediyse adım atılmaz: sıfıra bölme olmasın)
            return
        self.yas += dt
        if self.yas >= self.omur:
            self.canli = False
            return
        p, q, n = self.p, self.q, self.N
        adim = max(1, round(dt / .012))
        h = self._h = dt / adim
        zemin = dunya.alt - 1.5
        pin = self.pin
        le = self.L
        if pin is not None:                                  # iki ucu da sabit: gerekiyorsa ip süner
            le = max(self.L, math.hypot(pin[0] - uc[0], pin[1] - uc[1]) / (n - 1))
        serbest = n if pin is None else n - 1
        for _ in range(adim):
            for i in range(1, serbest):
                son = i == n - 1
                sur = (.994 if self.yuk else .965) if son else .988      # tüy havada çok, asılı kedi az yavaşlar
                vx, vy = (p[i][0] - q[i][0]) * sur, (p[i][1] - q[i][1]) * sur
                q[i][0], q[i][1] = p[i][0], p[i][1]
                p[i][0] += vx
                p[i][1] += vy + YERCEKIMI * h * h * ((1.3 if self.yuk else .6) if son else 1.)
            for _ in range(6):
                p[0][0], p[0][1] = uc
                if pin is not None:
                    p[-1][0], p[-1][1] = pin
                for i in range(n - 1):
                    dx, dy = p[i + 1][0] - p[i][0], p[i + 1][1] - p[i][1]
                    uz = math.hypot(dx, dy) or 1e-6
                    f = (uz - le) / uz
                    a_pay = 0. if i == 0 else .5             # ilk nokta imlece bağlı, kıpırdamaz
                    if i + 1 == n - 1:
                        if pin is not None:
                            a_pay = 1.                       # son nokta kedinin patisinde
                        elif self.yuk and i > 0:
                            a_pay = .85                      # asılı kedi ağır: ip ona göre şekil alır
                    if i == 0 and i + 1 == n - 1:
                        a_pay = 0.
                    p[i][0] += dx * f * a_pay
                    p[i][1] += dy * f * a_pay
                    if not (pin is not None and i + 1 == n - 1):
                        p[i + 1][0] -= dx * f * (1 - a_pay)
                        p[i + 1][1] -= dy * f * (1 - a_pay)
                for i in range(1, serbest):
                    if p[i][1] > zemin and not (self.yuk and i == n - 1):     # yere değen kısım yerde sürünür
                        p[i][1] = zemin
                        p[i][0] -= (p[i][0] - q[i][0]) * .3
            if self._geri:                                   # bırakılan ip geri yaylanır ama ışınlanmaz
                self._geri = False
                for i in range(1, n):
                    dx, dy = p[i][0] - q[i][0], p[i][1] - q[i][1]
                    uz = math.hypot(dx, dy)
                    if uz > 9.:
                        q[i][0], q[i][1] = p[i][0] - dx / uz * 9., p[i][1] - dy / uz * 9.
        if pin is not None:
            q[-1][0], q[-1][1] = pin
            self._v = (0., 0.)
        else:
            self._v = ((p[-1][0] - q[-1][0]) / h, (p[-1][1] - q[-1][1]) / h)
        self.gerilme = math.hypot(p[-1][0] - uc[0], p[-1][1] - uc[1]) / self.boy

    def kare(self):
        """Tüyün yönü: 0 aşağı, 2 sağa, 4 yukarı, 6 sola."""
        dx, dy = self.p[-1][0] - self.p[-2][0], self.p[-1][1] - self.p[-2][1]
        return round(math.degrees(math.atan2(dx, dy)) / 45) % 8
