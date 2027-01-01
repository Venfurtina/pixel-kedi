"""Tek kedi: ikinci kez açılan kedi eskisinin yerini alır; eskisi takılmışsa sonlandırılır."""
import subprocess
import sys
import time
from pathlib import Path

import pytest

from kedi import tekil

KOK = Path(__file__).resolve().parent.parent
pytestmark = pytest.mark.skipif(sys.platform == "win32", reason="Windows yolu derleme makinesinde kurulu kediyle denenir")

BETIK = '''
import sys, time
sys.path.insert(0, {kok!r})
from kedi import tekil
tekil.SABIR = {sabir}
k = tekil.Tekil({klasor!r})
print("sonuc", k.al({mesgul}), flush=True)
t0 = time.time()
while time.time() - t0 < 30:
    if {uslu} and k.kapanmali():
        print("kapaniyorum", flush=True)
        sys.exit(0)
    time.sleep(.05)
'''


def kedi_ac(tmp_path, ad, uslu=True, sabir=1.0, mesgul=""):
    """Tek kedi kilidini alan küçük bir süreç. uslu: kapanması istenince kapanır (takılmış kedi kapanmaz).
    mesgul: al() işlevine verilecek "açık kedi güncelleme kuruyor mu" sorusu (Python ifadesi)."""
    betik = tmp_path / f"pixel_kedi_{ad}.py"            # (adı pixel_kedi ile başlar: sürecin bir kedi olduğu böyle anlaşılır)
    betik.write_text(BETIK.format(kok=str(KOK), klasor=str(tmp_path / "ayar"), uslu=uslu, sabir=sabir, mesgul=mesgul), "utf8")
    p = subprocess.Popen([sys.executable, str(betik)], stdout=subprocess.PIPE, text=True)
    return p, p.stdout.readline().strip()


def test_ilk_kedi_ve_devralma(tmp_path):
    a, sonuc_a = kedi_ac(tmp_path, "a")
    assert sonuc_a == "sonuc ilk"
    assert tekil._pid_oku(tmp_path / "ayar" / tekil.PID_DOSYASI) == a.pid
    t = time.time()
    b, sonuc_b = kedi_ac(tmp_path, "b")                  # ikinci kez açıldı: eskisinin yerini alır
    assert sonuc_b == "sonuc devraldi" and time.time() - t < 3.
    assert a.wait(timeout=5) == 0 and a.stdout.read().strip() == "kapaniyorum"       # eskisi kendiliğinden kapandı
    assert b.poll() is None and tekil._pid_oku(tmp_path / "ayar" / tekil.PID_DOSYASI) == b.pid
    c, sonuc_c = kedi_ac(tmp_path, "c")                  # üçüncüsü de öyle
    assert sonuc_c == "sonuc devraldi" and b.wait(timeout=5) == 0 and c.poll() is None
    c.kill()
    c.wait()
    d, sonuc_d = kedi_ac(tmp_path, "d")                  # eskisi çoktan kapanmışsa (kilidi boşta) doğrudan alır
    assert sonuc_d == "sonuc ilk"
    d.kill()


def test_takilmis_kedi_sonlandirilir(tmp_path):
    import signal
    a, sonuc_a = kedi_ac(tmp_path, "a", uslu=False)      # kapanması istense de kapanmayan (takılmış) kedi
    assert sonuc_a == "sonuc ilk"
    t = time.time()
    b, sonuc_b = kedi_ac(tmp_path, "b", sabir=.6)
    assert sonuc_b == "sonuc devraldi" and .5 < time.time() - t < 6.
    assert a.wait(timeout=5) == -signal.SIGKILL and b.poll() is None           # yanıt vermedi: sonlandırıldı
    b.kill()


def test_ayni_anda_acilan_kopyalardan_biri_kalir(tmp_path):
    """Açık bir kedi varken birkaç kopya aynı anda açılırsa (güncellemeden sonra olur: kedi kendini yeniden başlatır,
    kullanıcı da o sırada simgeye tıklamıştır) sonunda yalnızca bir kedi kalır."""
    for tur in range(3):
        klasor = tmp_path / f"tur{tur}"
        klasor.mkdir()
        a, sonuc_a = kedi_ac(klasor, "a")
        assert sonuc_a == "sonuc ilk"
        betikler = []
        for ad in "bcd":                                 # üçü birden
            betik = klasor / f"pixel_kedi_{ad}.py"
            betik.write_text(BETIK.format(kok=str(KOK), klasor=str(klasor / "ayar"), uslu=True, sabir=1.0, mesgul=""), "utf8")
            betikler.append(betik)
        yeniler = [subprocess.Popen([sys.executable, str(b)], stdout=subprocess.PIPE, text=True) for b in betikler]
        sonuclar = [p.stdout.readline().strip() for p in yeniler]
        assert all(x in ("sonuc devraldi", "sonuc ilk") for x in sonuclar), sonuclar
        bitis = time.time() + 12.
        while time.time() < bitis and sum(p.poll() is None for p in [a] + yeniler) > 1:
            time.sleep(.1)
        time.sleep(.6)
        acik = [p for p in [a] + yeniler if p.poll() is None]
        # (eski kedi kapanırken ikinci bir "kapan" işareti gelirse çıkış kodu -SIGTERM olur: o da kapanmıştır)
        assert len(acik) == 1 and a.poll() in (0, -15), (tur, sonuclar, [p.poll() for p in [a] + yeniler])
        assert tekil._pid_oku(klasor / "ayar" / tekil.PID_DOSYASI) == acik[0].pid
        acik[0].kill()
        acik[0].wait()


def test_guncelleme_kuran_kediye_dokunulmaz(tmp_path):
    """Açık kedi kapanma isteğine yanıt vermiyor ama takılmış değil, güncelleme kuruyor: sonlandırılmaz.
    Yeni açılan kopya çekilir (kurulum bitince açık kedi kendisi yeniden açılacaktır)."""
    a, sonuc_a = kedi_ac(tmp_path, "a", uslu=False)
    assert sonuc_a == "sonuc ilk"
    b, sonuc_b = kedi_ac(tmp_path, "b", sabir=.5, mesgul="lambda: True")
    assert sonuc_b == "sonuc bekledi"
    time.sleep(.5)
    assert a.poll() is None                              # kuran kedi yaşıyor
    assert tekil._pid_oku(tmp_path / "ayar" / tekil.PID_DOSYASI) == a.pid       # kayıt da onun
    b.kill()
    c, sonuc_c = kedi_ac(tmp_path, "c", sabir=.5, mesgul="lambda: False")      # kurmuyorsa gerçekten takılmıştır
    assert sonuc_c == "sonuc devraldi" and a.wait(timeout=5) != 0
    c.kill()


def test_baska_surece_dokunulmaz(tmp_path):
    """Kayıtlı süreç numarası bir Pixel Kedi'ye ait değilse o süreç sonlandırılmaz."""
    import fcntl
    yabanci = subprocess.Popen([sys.executable, "-c", "import time; time.sleep(30)"])
    ayar = tmp_path / "ayar"
    ayar.mkdir()
    (ayar / tekil.PID_DOSYASI).write_text(str(yabanci.pid), "ascii")
    kilit = open(ayar / "calisan.kilit", "a+")           # kilidi başka biri tutuyor, numarası da yabancı bir sürecin
    fcntl.flock(kilit, fcntl.LOCK_EX)
    try:
        b, sonuc_b = kedi_ac(tmp_path, "b", sabir=.4)
        assert sonuc_b == "sonuc alamadi"                # kilidi alamadı ama yabancı sürece dokunmadı; kedi yine de açılır
        time.sleep(.3)
        assert yabanci.poll() is None and b.poll() is None
        b.kill()
    finally:
        yabanci.kill()
        kilit.close()
    assert not tekil._Dosya._bizim(yabanci.pid) and not tekil._Dosya._bizim(999999999)


def test_kapat_komutu(tmp_path):
    """Kurulum programının kullandığı komut: açık kediyi kapatır, yenisini açmadan çıkar."""
    import json
    import os
    ev = tmp_path / "ev"
    (ev / ".config" / "pixel-kedi").mkdir(parents=True)
    (ev / ".config" / "pixel-kedi" / "ayar.json").write_text(json.dumps({"avatar_secildi": True, "guncelleme": "kapali"}), "utf8")
    ortam = dict(os.environ, HOME=str(ev), XDG_CONFIG_HOME=str(ev / ".config"), QT_QPA_PLATFORM="offscreen")
    komut = [sys.executable, str(KOK / "pixel_kedi.py")]
    kedi = subprocess.Popen(komut, env=ortam, cwd=str(KOK), stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    pid_dosyasi = ev / ".config" / "pixel-kedi" / tekil.PID_DOSYASI
    for _ in range(100):                                 # kedi açılıp kilidini alana kadar
        if tekil._pid_oku(pid_dosyasi) == kedi.pid:
            break
        time.sleep(.1)
    assert tekil._pid_oku(pid_dosyasi) == kedi.pid and kedi.poll() is None
    time.sleep(1.5)                                      # (döngüsü dönmeye başlasın)
    t = time.time()
    kapat = subprocess.run(komut + ["--kapat"], env=ortam, cwd=str(KOK), timeout=30,
                           stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    assert kapat.returncode == 0 and time.time() - t < 10          # yeni kedi açmadan döndü
    assert kedi.wait(timeout=5) == 0                     # açık kedi kendiliğinden, düzgünce kapandı
    kapat = subprocess.run(komut + ["--kapat"], env=ortam, cwd=str(KOK), timeout=30,
                           stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    assert kapat.returncode == 0                         # açık kedi yokken de sorunsuz


def test_duzgun_kapanista_kilit_birakilir(tmp_path):
    """Kedi düzgün kapanırken tek kedi kilidini bırakır: süreç daha kapanmamış olsa bile hemen ardından açılan
    kedi beklemeden "ilk" olur (eskisini sonlandırmaya kalkmaz)."""
    k = tekil.Tekil(tmp_path / "ayar")
    assert k.al() == "ilk"
    k.birak()                                            # (bu süreç hâlâ çalışıyor)
    k.birak()                                            # iki kez çağrılabilir
    t = time.time()
    b, sonuc_b = kedi_ac(tmp_path, "b")
    assert sonuc_b == "sonuc ilk" and time.time() - t < 3.
    b.kill()


def test_kilidi_alamayan_kaydi_bozmaz(tmp_path):
    """Kilidi alamayan kopya süreç numarası kaydını kendi numarasıyla değiştirmez: kayıt, kilidi gerçekten tutan
    kedininki olarak kalır (sonraki açılış doğru kediye seslenir)."""
    import fcntl
    ayar = tmp_path / "ayar"
    ayar.mkdir()
    (ayar / tekil.PID_DOSYASI).write_text("999999999", "ascii")
    kilit = open(ayar / "calisan.kilit", "a+")
    fcntl.flock(kilit, fcntl.LOCK_EX)
    try:
        b, sonuc_b = kedi_ac(tmp_path, "b", sabir=.3)
        assert sonuc_b == "sonuc alamadi"
        assert tekil._pid_oku(ayar / tekil.PID_DOSYASI) == 999999999
        b.kill()
    finally:
        kilit.close()
