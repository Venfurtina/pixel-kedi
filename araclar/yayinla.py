"""Yayın aracı: surum.json dosyasını üretir ya da denetler.

surum.json, kendiliğinden güncellemenin (kedi/guncelle.py) bilgi dosyasıdır: sürüm numarası, kısa bir
sürüm notu ve uygulamanın her dosyasının SHA-256 özeti. Güncelleyici yalnızca burada sayılan dosyaları
kurar ve her birini özetiyle doğrular. Bir dosya değiştiğinde yeniden üretilmelidir; testler
(testler/test_guncelle.py) surum.json ağaçla tutmuyorsa kalır.

    python araclar/yayinla.py             surum.json'u yeniden yazar
    python araclar/yayinla.py --denetle   tutarsızlık varsa sayar ve 1 ile çıkar

Sürüm numarası kedi/__init__.py içindeki SURUM'dur; sürüm notu araclar/surum_notu.json içindedir."""
import hashlib
import json
import re
import sys
from pathlib import Path

KOK = Path(__file__).resolve().parent.parent
BILGI = "surum.json"
# depoya girmeyen şeyler (.gitignore ile aynı) ve depoda durup kullanıcıya dağıtılmayan geliştirme
# dosyaları (.github: derleme iş akışı, kurulum: kurulum programının betikleri, docs / araclar / testler)
ATLANAN_KLASOR = {".venv", "__pycache__", ".pytest_cache", ".guncelleme", ".git", "build", "dist", "runtime",
                  ".github", "kurulum", "docs", "araclar", "testler"}
# (README ve belgeler deponun sayfasındadır; kurulan klasörde durmaları gerekmez)
ATLANAN_DOSYA = {BILGI, "Pixelcat.exe", "PixelKedi.exe", "README.md", ".gitignore", ".gitattributes"}
ATLANAN_UZANTI = {".pyc", ".spec", ".yeni", ".geri"}
# Deneme kancaları ve davranış izi yalnızca denemelerde kullanılır: kullanıcıya giden sürümde yer almazlar.
ATLANAN_YOL = {"kedi/deneme.py", "kedi/iz.py"}


def dosyalar(kok=KOK):
    """Dağıtılan dosyaların göreli yolları (eğik çizgiyle, sıralı)."""
    sonuc = []
    for yol in Path(kok).rglob("*"):
        g = yol.relative_to(kok)
        if yol.is_file() and not (set(g.parts[:-1]) & ATLANAN_KLASOR) and g.name not in ATLANAN_DOSYA \
                and g.suffix not in ATLANAN_UZANTI and g.as_posix() not in ATLANAN_YOL:
            sonuc.append(g.as_posix())
    return sorted(sonuc)


def surum(kok=KOK):
    return re.search(r'^SURUM = "([0-9.]+)"', (Path(kok) / "kedi" / "__init__.py").read_text("utf8"), re.M).group(1)


def bilgi_uret(kok=KOK):
    kok = Path(kok)
    notlar = json.loads((kok / "araclar" / "surum_notu.json").read_text("utf8"))
    return dict(surum=surum(kok), notlar=notlar,
                dosyalar={y: hashlib.sha256((kok / y).read_bytes()).hexdigest() for y in dosyalar(kok)})


def tutarsizliklar(kok=KOK):
    """surum.json ile ağaç arasındaki farklar (boş liste: tutarlı)."""
    kok = Path(kok)
    try:
        eski = json.loads((kok / BILGI).read_text("utf8"))
    except (OSError, ValueError):
        return ["surum.json yok ya da okunamıyor"]
    yeni = bilgi_uret(kok)
    sorun = []
    if eski.get("surum") != yeni["surum"]:
        sorun.append(f"sürüm: surum.json {eski.get('surum')}, kedi/__init__.py {yeni['surum']}")
    if eski.get("notlar") != yeni["notlar"]:
        sorun.append("sürüm notu farklı")
    a, b = eski.get("dosyalar", {}), yeni["dosyalar"]
    sorun += [f"surum.json'da yok: {y}" for y in sorted(set(b) - set(a))]
    sorun += [f"ağaçta yok: {y}" for y in sorted(set(a) - set(b))]
    sorun += [f"özet farklı: {y}" for y in sorted(set(a) & set(b)) if a[y] != b[y]]
    return sorun


def yaz(kok=KOK):
    bilgi = bilgi_uret(kok)
    (Path(kok) / BILGI).write_text(json.dumps(bilgi, ensure_ascii=False, indent=1) + "\n", "utf8", newline="\n")
    return bilgi


if __name__ == "__main__":
    if "--denetle" in sys.argv:
        sorunlar = tutarsizliklar()
        print("\n".join(sorunlar) if sorunlar else f"surum.json tutarlı ({surum()})")
        sys.exit(1 if sorunlar else 0)
    b = yaz()
    print(f"surum.json yazıldı: {b['surum']}, {len(b['dosyalar'])} dosya")
