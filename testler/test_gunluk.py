"""Kayıt: önceki açılışın kaydı saklanır, kayıt sınırsız büyümez, ana döngü takılınca iz bırakır."""
import sys
import time

from kedi import gunluk


def test_onceki_kayit_saklanir(tmp_path):
    assert gunluk.baslat(tmp_path, bekci=False)
    gunluk.yaz("birinci açılış", 42)
    try:
        raise ValueError("deneme hatası")
    except ValueError:
        gunluk.hata("bir şey oldu:")
    assert gunluk.baslat(tmp_path, bekci=False)          # kedi yeniden açıldı
    gunluk.yaz("ikinci açılış")
    onceki = (tmp_path / gunluk.ONCEKI).read_text("utf8")
    simdiki = (tmp_path / gunluk.AD).read_text("utf8")
    assert "birinci açılış 42" in onceki and "ValueError: deneme hatası" in onceki and "bir şey oldu:" in onceki
    assert "ikinci açılış" in simdiki and "birinci" not in simdiki
    assert onceki.splitlines()[0][0] == "[" and onceki.splitlines()[0][9] == "."      # [SS:DD:SS.mmm]
    satirlar = gunluk.son_satirlar(tmp_path, 5)
    assert satirlar[0] == "--- kedi.onceki.log" and "--- kedi.log" in satirlar and satirlar[-1].endswith("ikinci açılış")
    assert gunluk.son_satirlar(tmp_path / "yok") == []
    gunluk.baslat(tmp_path, bekci=False)                 # boş olmayan kayıt yine saklanır; boşsa eskisi korunur
    gunluk.baslat(tmp_path, bekci=False)
    assert "ikinci açılış" in (tmp_path / gunluk.ONCEKI).read_text("utf8")


def test_kayit_sinirsiz_buyumez(tmp_path, monkeypatch):
    monkeypatch.setattr(gunluk, "SINIR", 2000)
    gunluk.baslat(tmp_path, bekci=False)
    for i in range(500):
        gunluk.yaz("her adımda yinelenen hata", i)
    yazi = (tmp_path / gunluk.AD).read_text("utf8")
    assert len(yazi) < 2200 and yazi.rstrip().endswith("(kayıt doldu; gerisi yazılmadı)")
    gunluk.baslat(tmp_path, bekci=False)


def test_konsolsuz_acilista_hatalar_kayda_yazilir(tmp_path, monkeypatch):
    monkeypatch.setattr(sys, "stderr", None)
    monkeypatch.setattr(sys, "stdout", None)
    gunluk.baslat(tmp_path, bekci=False)
    print("konsola yazılan satır")
    print("hata çıktısı", file=sys.stderr)
    monkeypatch.undo()
    yazi = (tmp_path / gunluk.AD).read_text("utf8")
    assert "konsola yazılan satır" in yazi and "hata çıktısı" in yazi
    gunluk.baslat(tmp_path, bekci=False)


def test_bekci_takilmayi_yazar(tmp_path, monkeypatch):
    """Ana döngü birkaç saniye adım atmazsa bu, o an her iş parçacığının ne yaptığıyla birlikte kayda geçer."""
    monkeypatch.setattr(gunluk, "ESIK", .6)
    gunluk.baslat(tmp_path, bekci=True)
    gunluk.nabiz()
    time.sleep(.3)
    gunluk.nabiz()
    assert "YANIT VERMİYOR" not in (tmp_path / gunluk.AD).read_text("utf8")
    bitis = time.time() + 6.
    while time.time() < bitis and "YANIT VERMİYOR" not in (tmp_path / gunluk.AD).read_text("utf8"):
        time.sleep(.2)                                   # (ana döngü "takıldı": nabız yok)
    yazi = (tmp_path / gunluk.AD).read_text("utf8")
    assert "ANA DÖNGÜ YANIT VERMİYOR" in yazi and "test_bekci_takilmayi_yazar" in yazi       # iş parçacığı dökümü
    assert yazi.count("YANIT VERMİYOR") == 1             # bir takılma bir kez yazılır
    bitis = time.time() + 6.
    while time.time() < bitis and "yeniden çalışıyor" not in (tmp_path / gunluk.AD).read_text("utf8"):
        gunluk.nabiz()
        time.sleep(.1)
    assert "ana döngü yeniden çalışıyor" in (tmp_path / gunluk.AD).read_text("utf8")
    gunluk.beklet()
    gunluk.baslat(tmp_path, bekci=False)
