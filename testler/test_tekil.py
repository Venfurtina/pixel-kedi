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
print("sonuc", k.al(), flush=True)
t0 = time.time()
while time.time() - t0 < 30:
    if {uslu} and k.kapanmali():
        print("kapaniyorum", flush=True)
        sys.exit(0)
    time.sleep(.05)
'''


def kedi_ac(tmp_path, ad, uslu=True, sabir=1.0):
    """Tek kedi kilidini alan küçük bir süreç. uslu: kapanması istenince kapanır (takılmış kedi kapanmaz)."""
    betik = tmp_path / f"pixel_kedi_{ad}.py"            # (adı pixel_kedi ile başlar: sürecin bir kedi olduğu böyle anlaşılır)
    betik.write_text(BETIK.format(kok=str(KOK), klasor=str(tmp_path / "ayar"), uslu=uslu, sabir=sabir), "utf8")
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
