"""Güncelleme kurtarıcısı: yarım kalan ya da açılmayan bir güncellemeyi geri alır.

Yalnızca Python'un kendi kitaplığını kullanır ve paketin geri kalanına bağlı değildir. Başlatıcı
(pixel_kedi.py) bu dosyayı tek başına yükler; böylece yeni sürümün öbür dosyaları bozuk olsa bile
eski sürüm geri getirilebilir.

Güncelleyici (kedi/guncelle.py) dosyalara dokunmadan önce `.guncelleme/islem.json` yazar: hangi
dosyaların yedeği alındı, hangileri yeni eklendi. Kurulum bitince `.guncelleme/deneme.json` yazılır.
Yeni sürüm açılıp birkaç saniye sorunsuz çalışınca ikisi de silinir (guncelle.onayla). Açılışta:

- islem.json var, deneme.json yok: kurulum yarıda kalmış (elektrik kesintisi gibi) -> geri al
- deneme.json var ve yeni sürüm bir önceki açılışta kendini onaylayamamış -> geri al, o sürümü atla
- deneme.json var ve ilk açılış -> sayacı artır, yeni sürümü dene"""
import json
import os
import shutil

CALISMA = ".guncelleme"          # uygulama klasöründe güncelleyicinin çalışma klasörü
ISLEM, DENEME, ATLA, YEDEK = "islem.json", "deneme.json", "atla.json", "yedek"


def guvenli(yol):
    """Uygulama klasörünün içinde kalan, güncelleyicinin dokunabileceği bir göreli yol mu?"""
    if not isinstance(yol, str) or not yol or len(yol) > 200 or "\\" in yol or ":" in yol or "\0" in yol:
        return False
    parcalar = yol.split("/")
    if any(p in ("", ".", "..") or p != p.strip() for p in parcalar):
        return False
    return parcalar[0].lower() not in (CALISMA, ".venv", ".git", "__pycache__")


def oku(yol):
    try:
        with open(yol, encoding="utf8") as f:
            return json.load(f)
    except (OSError, ValueError):
        return None


def yaz(yol, veri):
    yol = str(yol)
    os.makedirs(os.path.dirname(yol), exist_ok=True)
    with open(yol + ".yeni", "w", encoding="utf8") as f:
        json.dump(veri, f, ensure_ascii=False)
    os.replace(yol + ".yeni", yol)


def _sil(yol):
    try:
        os.remove(yol)
    except OSError:
        pass


def geri_al(kok, atla=True):
    """İşlem kaydına göre eski dosyaları yerine koyar, eklenenleri siler. Geri alınan sürümü döndürür.
    atla: o sürüm bir daha kendiliğinden kurulmasın (açılamadığı için geri alındıysa)."""
    kok = str(kok)
    c = os.path.join(kok, CALISMA)
    islem = oku(os.path.join(c, ISLEM))
    if not isinstance(islem, dict):
        return None
    for yol in islem.get("eklenen", []):
        if guvenli(yol):
            _sil(os.path.join(kok, *yol.split("/")))
    for yol in islem.get("yedek", []):
        kaynak = os.path.join(c, YEDEK, *yol.split("/")) if guvenli(yol) else None
        if kaynak and os.path.isfile(kaynak):
            hedef = os.path.join(kok, *yol.split("/"))
            os.makedirs(os.path.dirname(hedef), exist_ok=True)
            shutil.copyfile(kaynak, hedef + ".geri")
            os.replace(hedef + ".geri", hedef)
    if atla and islem.get("yeni"):
        yaz(os.path.join(c, ATLA), {"surum": islem["yeni"]})
    _sil(os.path.join(c, DENEME))
    _sil(os.path.join(c, ISLEM))
    shutil.rmtree(os.path.join(c, YEDEK), ignore_errors=True)
    return islem.get("yeni")


def baslangic(kok):
    """Uygulama açılırken, başka hiçbir şey yüklenmeden çağrılır. Geri alınan sürümü ya da None döndürür."""
    c = os.path.join(str(kok), CALISMA)
    if not os.path.isfile(os.path.join(c, ISLEM)):
        return None
    deneme = oku(os.path.join(c, DENEME))
    if not isinstance(deneme, dict) or deneme.get("deneme", 0) >= 1:
        return geri_al(kok)
    deneme["deneme"] = deneme.get("deneme", 0) + 1
    yaz(os.path.join(c, DENEME), deneme)
    return None
