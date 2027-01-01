"""Davranış izi (kedi/iz.py): programın dışarıdan görünen davranışları kaydedilir ve sınıflanır."""
import json
import subprocess
import sys
from pathlib import Path

from kedi import iz

KOK = Path(__file__).resolve().parent.parent

BETIK = """
import os, shutil, socket, subprocess, sys
sys.path.insert(0, {kok!r})
from kedi import iz
assert iz.baslat({izdosyasi!r}) and not iz.baslat({izdosyasi!r})
p, a = {program!r}, {ayar!r}
open(os.path.join(a, "ayar.json"), "w").write("{{}}")          # ayar klasörüne yazma
open(os.path.join(a, "ayar.json")).read()                       # okuma: ize düşmez
open(os.path.join(p, "yeni.py"), "w").write("x = 1")             # program klasörüne yazma
os.replace(os.path.join(p, "yeni.py"), os.path.join(p, "kod.py"))
os.mkdir(os.path.join(p, "alt"))
shutil.copyfile(os.path.join(a, "ayar.json"), os.path.join(p, "alt", "kopya.json"))
os.remove(os.path.join(p, "kod.py"))
open({baska!r}, "a").write("baska")                              # ikisinin de dışında
subprocess.run([sys.executable, "-c", "pass"])                   # süreç
sys.audit("pixelkedi.surec", "kedi.exe", "yeniden başlatma")     # Qt ile başlatılan süreç (uygulama bildirir)
sys.audit("pixelkedi.adres", "https://ornek.invalid/kurulum.exe")
s = socket.socket()
try:
    s.settimeout(.2)
    s.connect(("127.0.0.1", 9))                                  # ağ (bağlanamasa da deneme ize düşer)
except OSError:
    pass
try:
    socket.getaddrinfo("ornek.invalid", 443)
except OSError:
    pass
"""


def test_iz_kaydi_ve_ozeti(tmp_path):
    program, ayar = tmp_path / "program", tmp_path / "ayar"
    program.mkdir()
    ayar.mkdir()
    izdosyasi = tmp_path / "deneme" / "iz.jsonl"
    izdosyasi.parent.mkdir()
    betik = tmp_path / "deneme" / "betik.py"
    betik.write_text(BETIK.format(kok=str(KOK), izdosyasi=str(izdosyasi), program=str(program), ayar=str(ayar),
                                  baska=str(tmp_path / "baska.txt")), "utf8")
    subprocess.run([sys.executable, str(betik)], check=True, timeout=60)
    satirlar = iz.oku(izdosyasi)
    assert satirlar[0]["tur"] == "basla" and all(set(s) == {"t", "tur", "ne"} for s in satirlar)
    turler = [s["tur"] for s in satirlar]
    assert {"yaz", "tasi", "klasor", "sil", "surec", "ag", "adres"} <= set(turler)
    assert str(ayar / "ayar.json") in [s["ne"] for s in satirlar if s["tur"] == "yaz"]
    assert turler.count("yaz") >= 4                       # (okuma ize düşmedi: yalnızca yazmalar)
    o = iz.ozet(satirlar, program, ayar, yoksay=[tmp_path / "deneme"])
    assert sorted(Path(y).name for y in o["programa_yazilan"]) == ["alt", "kod.py", "kopya.json", "yeni.py"]
    assert [Path(y).name for y in o["ayara_yazilan"]] == ["ayar.json"]
    assert [Path(y).name for y in o["baska_yere_yazilan"]] == ["baska.txt"]
    assert len(o["surec"]) == 2 and o["surec"][1] == ["kedi.exe", "yeniden başlatma"]
    assert o["adres"] == ["https://ornek.invalid/kurulum.exe"]
    assert "127.0.0.1" in o["ag"] and "ornek.invalid" in o["ag"] and o["kayit"] == []
    # izin kendi dosyası ve denemenin dosyaları sayılmaz; benzer adlı komşu klasör "içinde" sayılmaz
    assert not any("iz.jsonl" in y for y in o["programa_yazilan"] + o["baska_yere_yazilan"])
    o2 = iz.ozet([{"t": 0, "tur": "yaz", "ne": str(tmp_path / "program2" / "x")}], program, ayar)
    assert o2["programa_yazilan"] == [] and len(o2["baska_yere_yazilan"]) == 1
    assert iz.oku(tmp_path / "yok") == []


def test_iz_kapaliyken_hicbir_sey_yapmaz(tmp_path):
    """Ortam değişkeni verilmezse başlatıcı izi yüklemez; verilirse her şeyden önce başlatır."""
    import pixel_kedi
    import os
    os.environ.pop("PIXEL_KEDI_DENEME_IZ", None)
    assert pixel_kedi.iz_baslat() is None and iz._yol is None
    kod = ("import os, sys; sys.path.insert(0, %r); os.environ['PIXEL_KEDI_DENEME_IZ'] = %r; import pixel_kedi; "
           "pixel_kedi.iz_baslat(); open(%r, 'w').write('x')" % (str(KOK), str(tmp_path / "iz.jsonl"), str(tmp_path / "d.txt")))
    subprocess.run([sys.executable, "-c", kod], check=True, timeout=60)
    satirlar = [json.loads(s) for s in (tmp_path / "iz.jsonl").read_text("utf8").splitlines()]
    assert satirlar[0]["tur"] == "basla" and {"tur": "yaz", "ne": str(tmp_path / "d.txt")}.items() <= satirlar[-1].items()
