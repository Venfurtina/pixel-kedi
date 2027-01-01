"""Tanılama raporu: bir sorun çıktığında ekranı, ölçeği, görev çubuğunu ve hata kaydını tek metinde
toplar. Pencere başlıkları ve kullanıcı adı rapora girmez: pencerelerin yalnızca yeri ve boyu yazılır,
dosya yollarındaki ev klasörü "~" olarak gösterilir."""
import platform
import sys
from pathlib import Path

from . import SURUM, ayarlar, guncelle, gunluk, pencereler, yazi


def _maskele(metin):
    ev = str(Path.home())
    return metin.replace(ev, "~") if len(ev) > 3 else metin


def rapor(app):
    from PySide6 import __version__ as pyside
    from PySide6.QtCore import qVersion
    s = [f"Pixel Kedi {SURUM}",
         f"Python {platform.python_version()} · PySide6 {pyside} · Qt {qVersion()}",
         f"Sistem: {platform.system()} {platform.release()} ({platform.version()}) · {platform.machine()}",
         f"Çalışma biçimi: {guncelle.kurulum_bicimi()} · {sys.executable}",
         f"Yazı tipi: {yazi.aile() or 'sistem yazı tipi (piksel yazı tipi yüklenemedi)'}",
         f"Güncelleme: kip {app.ayar['guncelleme']} · {app.gun['durum']} · "
         f"{'dosyalarını kendisi günceller' if guncelle.kendi_kurar(app.ayar['guncelleme']) else 'yalnızca bildirir, indirtir'} "
         f"· kaynak {guncelle.SAYFA_URL}" + (f" · ağ katmanı {guncelle.SON_YOL}" if guncelle.SON_YOL else "")
         + (f" · atlanan sürüm {guncelle.geri_alinan()}" if guncelle.geri_alinan() else ""), ""]
    s.append("EKRANLAR (mantıksal piksel; ölçek = devicePixelRatio)")
    for e in app._ekranlar():
        g, c = e.geometry(), e.availableGeometry()
        s.append(f"  {'*' if e is app.ekran else ' '} {g.width()}x{g.height()} @({g.x()},{g.y()})"
                 f"  kullanılabilir {c.width()}x{c.height()} @({c.x()},{c.y()})  ölçek {e.devicePixelRatio():g}")
    d = app.dunya
    s += ["", f"KEDİNİN DÜNYASI (sprite pikseli; 1 sprite pikseli = {app.s:g} mantıksal piksel, boyut ayarı {app.ayar['olcek']})",
          f"  sol {d.sol:.0f}  üst {d.ust:.0f}  sağ {d.sag:.0f}  zemin {d.alt:.0f}",
          f"  platform sayısı {len(d.platformlar)} · komşu ekran {dict(d.kapi)}",
          f"  tam ekran algılandı: {app.tam_ekran} · gizli: {app._gizli} · elle gizlendi: {app._elle_gizli}"]
    try:
        cubuklar = pencereler.gorev_cubuklari()
        s.append(f"  görev çubukları (fiziksel piksel): {cubuklar}")
    except Exception as e:
        s.append(f"  görev çubukları okunamadı: {type(e).__name__}: {e}")
    try:
        liste = pencereler.pencereler()
        s.append(f"  açık pencere sayısı {len(liste)}; ilk 12'sinin yeri (sol, üst, sağ, alt; başlıklar okunmaz):")
        s += [f"    {tuple(p[1:])}" for p in liste[:12]]
    except Exception as e:
        s.append(f"  pencereler okunamadı: {type(e).__name__}: {e}")
    s += ["", "KEDİLER"]
    for r in app.kayitlar:
        k = r.kedi
        p = k.platform
        yer = "yok" if p is None else "zemin" if p.zemin else f"platform y={p.y:.0f} x={p.x0:.0f}..{p.x1:.0f}"
        s.append(f"  {'konuk' if r.konuk else 'kedi' + (r.ek or '1')}: avatar {'/'.join(r.avatar())}, kilo {k.kilo}, "
                 f"{k.durum}/{k.davranis}/{k.anim}, x={k.x:.0f} y={k.y:.0f}, bastığı yer: {yer}")
    s += ["", "EŞYALAR (x, sprite pikseli): " + (", ".join(f"{ad} {x:.0f}" for ad, x in app.yerler.items()) or "yok"),
          f"Kısayol ({app.kisayol_yazi}): {'kayıtlı' if app.kisayol.kayitli else 'kayıtlı değil'}",
          "", "AYARLAR"]
    s += [f"  {k} = {v!r}" for k, v in sorted(app.ayar.items())]
    s += ["", "KAYIT (önceki ve şimdiki açılışın son satırları)"]
    s += [f"  {x}" for x in gunluk.son_satirlar(ayarlar.klasor(), 60)] or ["  (kayıt dosyası yok)"]
    return _maskele("\n".join(s)) + "\n"
