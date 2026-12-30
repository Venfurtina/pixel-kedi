"""Kedinin "miyv" seslerini üretir -> assets/miyv1.wav ...  (numpy gerekir)

Kayıt değil, sentezdir. İnsan sesi sentezindeki kaynak-süzgeç modeli kullanılır:

  1. Gırtlak: perdesi yükselip alçalan darbe dizisi. Her darbenin süresi ve şiddeti
     biraz oynar (yoksa ses org gibi "düz" ve robotik çıkar), başta hafif pürüz vardır.
  2. Nefes: sona doğru artan hışırtı.
  3. Ağız boşluğu: zamanla kayan üç rezonans (formant): kapalı "m" -> "i" -> "ü" -> "v".

Yine de gerçek bir kedi kaydının yerini tutmaz. Kendi kaydını kullanmak için tepsi
menüsünden "Kendi sesini seç" de ya da aynı adla bir WAV dosyasını assets klasörüne koy.
"""
import wave
from pathlib import Path

import numpy as np

HIZ = 22050
UST = 4                     # kaynağı 4 kat sık üret: darbeler tırtıklı (aliasing'li) olmasın


def _alcak_gecir(x, kesim, n=95):
    """Pencereli sinc alçak geçiren süzgeç. kesim: örnekleme hızına oranla (0..0.5)."""
    k = np.arange(n) - (n - 1) / 2
    h = 2 * kesim * np.sinc(2 * kesim * k) * np.hamming(n)
    return np.convolve(x, h / h.sum(), "same")


def _iz(u, zaman, degerler):
    return np.interp(u, zaman, degerler)


def miyv(sure=.40, perde=(540, 790, 720, 480), nefes=.5, tohum=0):
    r = np.random.default_rng(tohum)
    fs = HIZ * UST
    n = int(sure * fs)
    u = np.arange(n) / n
    # --- 1) perde: kontrol noktaları arasında yumuşak geçiş + hafif rastgele gezinme
    f0 = np.interp(u, np.linspace(0, 1, len(perde)), perde)
    k = int(.035 * fs)
    f0 = np.convolve(np.pad(f0, k, mode="edge"), np.ones(2 * k + 1) / (2 * k + 1), "valid")
    gez = _alcak_gecir(r.standard_normal(n), 12 / fs, 2001)
    f0 = f0 * (1 + .012 * gez / (np.abs(gez).max() + 1e-9))
    # --- gırtlak darbeleri (açılış yavaş, kapanış hızlı), darbeden darbeye küçük oynamalar
    kaynak = np.zeros(n)
    yer, i = 0., 0
    while yer < n - 2:
        f = f0[int(yer)] * (1 + .011 * r.standard_normal())
        T = fs / f
        acik = min(.8, max(.45, .62 + .04 * r.standard_normal()))
        Tp, Tn = T * acik * .68, T * acik * .32
        idx = np.arange(int(yer), min(n, int(yer + T) + 1))
        ph = idx - yer
        g = np.where(ph < Tp, .5 * (1 - np.cos(np.pi * ph / Tp)),
                     np.where(ph < Tp + Tn, np.cos(.5 * np.pi * (ph - Tp) / Tn), 0.))
        siddet = 1 + .07 * r.standard_normal()
        if yer / n < .16 and i % 2:              # ilk anlarda çift darbeler zayıf: hafif çatallı giriş
            siddet *= .72
        kaynak[idx] += g * siddet
        yer += T
        i += 1
    kaynak = np.diff(kaynak, prepend=0.)         # dudaktan yayılma: türev
    kaynak /= np.abs(kaynak).max()
    # --- 2) nefes
    his = np.diff(r.standard_normal(n), prepend=0.)
    kaynak += his / np.abs(his).max() * .22 * nefes * (.15 + .85 * u ** 2)
    x = _alcak_gecir(kaynak, .45 / UST)[::UST]   # 22 kHz'e indir
    m = len(x)
    u = np.arange(m) / m
    # --- 3) formantlar: m -> i -> ü -> v
    zaman = [0, .10, .24, .52, .80, 1.]
    F = [_iz(u, zaman, [260, 300, 340, 430, 380, 300]),
         _iz(u, zaman, [1100, 1900, 2550, 2150, 1400, 950]),
         _iz(u, zaman, [2300, 2900, 3350, 3050, 2600, 2300])]
    A = [np.ones(m), _iz(u, zaman, [.12, .5, .85, .7, .4, .15]), _iz(u, zaman, [.04, .2, .38, .3, .14, .04])]
    B = [90., 150., 230.]
    ses = np.zeros(m)
    for Fk, Ak, Bk, isaret in zip(F, A, B, (1, -1, 1)):
        rr = np.exp(-np.pi * Bk / HIZ)
        a1 = 2 * rr * np.cos(2 * np.pi * Fk / HIZ)
        a2, b0 = -rr * rr, 1 - rr
        y1 = y2 = 0.
        cikis = np.empty(m)
        for j in range(m):
            y = b0 * x[j] + a1[j] * y1 + a2 * y2
            cikis[j] = y
            y2, y1 = y1, y
        ses += isaret * Ak * cikis / (np.abs(cikis).max() + 1e-9)
    ses += .05 * x                                # azıcık süzülmemiş kaynak: hava
    # --- genlik: "m" ile yumuşak giriş, "i"de tepe, sonda sönüş
    zarf = _iz(u, [0, .06, .14, .30, .62, .86, 1.], [0, .28, .55, 1., .82, .32, 0])
    ses *= zarf
    ses = _alcak_gecir(ses, 4300 / HIZ, 63)       # tiz sertliği al
    return ses / np.abs(ses).max() * .26          # yumuşak, alçak sesli


CESITLER = [
    dict(sure=.40, perde=(540, 790, 720, 480), nefes=.5, tohum=11),
    dict(sure=.33, perde=(610, 880, 800, 560), nefes=.4, tohum=12),      # kısa ve ince
    dict(sure=.50, perde=(470, 690, 640, 400), nefes=.75, tohum=13),     # uzun, nefesli
]


def main():
    hedef = Path(__file__).resolve().parent.parent / "assets"
    for i, c in enumerate(CESITLER, 1):
        veri = (miyv(**c) * 32767).astype("<i2")
        with wave.open(str(hedef / f"miyv{i}.wav"), "wb") as w:
            w.setnchannels(1)
            w.setsampwidth(2)
            w.setframerate(HIZ)
            w.writeframes(veri.tobytes())
        print(f"miyv{i}.wav {len(veri) / HIZ:.2f} sn")


if __name__ == "__main__":
    main()
