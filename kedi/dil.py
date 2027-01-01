"""Arayüz dili: Türkçe, İngilizce, Almanca."""

DILLER = {"tr": "Türkçe", "en": "English", "de": "Deutsch"}
_SIRA = ("tr", "en", "de")
_secili = "tr"

_METIN = {
    #                 Türkçe                 English                Deutsch
    "oyuncak":       ("Oyuncak",             "Toy",                 "Spielzeug"),
    "oyuncak_firlat": ("Oyuncak fırlat",     "Throw a toy",         "Spielzeug werfen"),
    "kedi":          ("Kedi",                "Cat",                 "Katze"),
    "kedi_turu":     ("Kedi türü",           "Cat breed",           "Katzenart"),
    "boyut":         ("Boyut",               "Size",                "Größe"),
    "kucuk":         ("Küçük",               "Small",               "Klein"),
    "buyuk":         ("Büyük",               "Large",               "Groß"),
    "uyku_suresi":   ("Uyku süresi",         "Sleep length",        "Schlafdauer"),
    "kisa":          ("Kısa (20–40 sn)",     "Short (20–40 s)",     "Kurz (20–40 s)"),
    "normal":        ("Normal (45–120 sn)",  "Normal (45–120 s)",   "Normal (45–120 s)"),
    "uzun":          ("Uzun (3–6 dk)",       "Long (3–6 min)",      "Lang (3–6 Min.)"),
    "kovala":        ("Fareyi kovala",       "Chase the mouse",     "Maus jagen"),
    "ses":           ("Ses",                 "Sound",               "Ton"),
    "dil":           ("Dil",                 "Language",            "Sprache"),
    "uyut":          ("Uyut",                "Put to sleep",        "Schlafen legen"),
    "uyandir":       ("Uyandır",             "Wake up",             "Aufwecken"),
    "cikis":         ("Çıkış",               "Quit",                "Beenden"),
    "acik":          ("Açık",                "On",                  "An"),
    "kapali":        ("Kapalı",              "Off",                 "Aus"),
    "geri":          ("Geri",                "Back",                "Zurück"),
    "guncelleme":    ("Güncelleme",          "Updates",             "Updates"),
    "guncelleme_otomatik": ("Kendiliğinden kur", "Install automatically", "Automatisch installieren"),
    "guncelleme_sor": ("Önce sor",           "Ask first",           "Erst fragen"),
    "guncelleme_kapali": ("Kapalı",          "Off",                 "Aus"),
    "guncelleme_denetle": ("Güncellemeleri denetle", "Check for updates", "Nach Updates suchen"),
    "guncelleme_var": ("Yeni sürüm var",     "New version available", "Neue Version verfügbar"),
    "guncelleme_simdiki": ("Şimdiki sürüm: {}", "Current version: {}", "Aktuelle Version: {}"),
    "guncelleme_kur": ("Kur",                "Install",             "Installieren"),
    "guncelleme_sonra": ("Sonra",            "Later",               "Später"),
    "guncelleme_hep": ("Bundan sonra sormadan kur", "From now on install without asking", "Künftig ohne Nachfrage installieren"),
    "guncelleme_tamam": ("Güncellendi: {}",  "Updated to {}",       "Aktualisiert auf {}"),
    "guncelleme_indiriliyor": ("Güncelleme indiriliyor", "Downloading update", "Update wird geladen"),
    "guncelleme_kuruluyor": ("Güncelleme kuruluyor", "Installing update", "Update wird installiert"),
    "guncelleme_yeni_kur": ("Yeni sürümü kur ({})", "Install new version ({})", "Neue Version installieren ({})"),
    "guncel":        ("Pixel Kedi güncel ({}).", "Pixel Kedi is up to date ({}).", "Pixel Kedi ist aktuell ({})."),
    "guncelleme_hata": ("Güncelleme denetlenemedi.", "Could not check for updates.", "Update-Prüfung fehlgeschlagen."),
    "guncelleme_indirilemedi": ("Güncelleme indirilemedi; şimdiki sürümle devam ediliyor.",
                                "The update could not be downloaded; continuing with the current version.",
                                "Das Update konnte nicht geladen werden; es geht mit der aktuellen Version weiter."),
    "guncelleme_kurulamadi": ("Güncelleme kurulamadı; şimdiki sürümle devam ediliyor.",
                              "The update could not be installed; staying on the current version.",
                              "Das Update konnte nicht installiert werden; die aktuelle Version bleibt."),
    "guncelleme_geri": ("{} açılamadı; önceki sürüme dönüldü.",
                        "{} failed to start; the previous version was restored.",
                        "{} ließ sich nicht starten; die vorherige Version wurde wiederhergestellt."),
    "guncelleme_exe": ("Bu kurulum (Pixelcat.exe) kendini güncelleyemez. Yeni sürümü sayfasından indirebilirsin.",
                       "This build (Pixelcat.exe) cannot update itself. You can download the new version from its page.",
                       "Diese Version (Pixelcat.exe) kann sich nicht selbst aktualisieren. Die neue Version gibt es auf der Seite."),
    "guncelleme_kurulum": ("Bu sürüm yeniden kurulum gerektiriyor. Yeni kurulum programını sayfasından indirebilirsin.",
                           "This version needs a fresh install. You can download the new installer from its page.",
                           "Diese Version erfordert eine Neuinstallation. Das neue Installationsprogramm gibt es auf der Seite."),
    "guncelleme_kurulumla": ("Yeni sürüm kurulum programıyla kurulur: İndir'e bas, inen dosyayı çalıştır. "
                             "XP ve ayarların kalır.",
                             "The new version comes as an installer: press Download and run the downloaded file. "
                             "Your XP and settings stay.",
                             "Die neue Version kommt als Installationsprogramm: Herunterladen klicken und die Datei "
                             "ausführen. XP und Einstellungen bleiben."),
    "guncelleme_indir": ("İndir",            "Download",            "Herunterladen"),
    "kendi_kur_uyari": ("Kendiliğinden kur: kedi yeni sürümü sormadan indirir, kendi dosyalarını değiştirir ve yeniden "
                        "başlar. Bazı antivirüsler bunu zararlı sayıp engelleyebilir. Açılsın mı?",
                        "Install automatically: the cat downloads new versions without asking, replaces its own files "
                        "and restarts. Some antivirus programs may block this as suspicious. Turn it on?",
                        "Automatisch installieren: Die Katze lädt neue Versionen ohne Nachfrage, ersetzt ihre eigenen "
                        "Dateien und startet neu. Manche Virenscanner blockieren das. Einschalten?"),
    "kurtarildi": ("Kedi takılmıştı; yeniden başlatıldı.", "The cat got stuck and was restarted.",
                   "Die Katze hing und wurde neu gestartet."),
    "guncelleme_sayfa": ("Sayfayı aç",       "Open page",           "Seite öffnen"),
    "guncelleme_kapat": ("Kapat",            "Close",               "Schließen"),
    "avatar":        ("Avatar",              "Avatar",              "Avatar"),
    "avatar_baslik": ("Kedini düzenle",      "Edit your cat",       "Katze bearbeiten"),
    "avatar_ilk":    ("Kedini tasarla",      "Design your cat",     "Gestalte deine Katze"),
    "avatar_aciklama": ("Bu senin kedin olacak. Adını ve görünüşünü seç; sonra kedinin menüsünden değiştirebilirsin.",
                        "This will be your cat. Choose a name and a look; you can change them later from the cat's menu.",
                        "Das wird deine Katze. Wähle Namen und Aussehen; später im Menü der Katze änderbar."),
    "avatar_onceki": ("Önceki",              "Previous",            "Zurück"),
    "avatar_sonraki": ("Sonraki",            "Next",                "Weiter"),
    "avatar_ad":     ("Ad",                  "Name",                "Name"),
    "avatar_ad_ipucu": ("kedinin adı",       "the cat's name",      "Name der Katze"),
    "avatar_renk":   ("Renk",                "Colour",              "Farbe"),
    "avatar_yas":    ("Yaş",                 "Age",                 "Alter"),
    "avatar_goz":    ("Gözler",              "Eyes",                "Augen"),
    "avatar_kuyruk": ("Kuyruk",              "Tail",                "Schwanz"),
    "avatar_kulak":  ("Kulaklar",            "Ears",                "Ohren"),
    "kulak_cift":    ("Normal",              "Normal",              "Normal"),
    "kulak_buyuk":   ("Büyük",               "Big",                 "Groß"),
    "kulak_kucuk":   ("Küçük",               "Small",               "Klein"),
    "kulak_yarali":  ("Yaralı",              "Torn",                "Eingerissen"),
    "kulak_tek":     ("Tek kulaksız",        "One ear missing",     "Ein Ohr fehlt"),
    "kulak_yok":     ("Kulaksız",            "No ears",             "Ohne Ohren"),
    "avatar_ipucu":  ("Okları kullan: ↑ ↓ özellik seçer, ← → değiştirir.",
                      "Use the arrows: ↑ ↓ pick a feature, ← → change it.",
                      "Pfeile: ↑ ↓ wählt ein Merkmal, ← → ändert es."),
    "avatar_tamam":  ("Tamam",               "OK",                  "OK"),
    "avatar_vazgec": ("Vazgeç",              "Cancel",              "Abbrechen"),
    "yas_yetiskin":  ("Yetişkin",            "Adult",               "Erwachsen"),
    "yas_yavru":     ("Yavru",               "Kitten",              "Kätzchen"),
    "goz_cift":      ("İki gözü görüyor",    "Both eyes",           "Beide Augen"),
    "goz_tek":       ("Tek gözlü",           "One-eyed",            "Einäugig"),
    "goz_kor":       ("Görmüyor",            "Blind",               "Blind"),
    "kuyruk_kuyruklu": ("Kuyruklu",          "With tail",           "Mit Schwanz"),
    "kuyruk_kuyruksuz": ("Kuyruksuz",        "Tailless",            "Ohne Schwanz"),
    "kahve_tekir":   ("Kahverengi tekir",    "Brown tabby",         "Braun getigert"),
    "krem":          ("Krem",                "Cream",               "Creme"),
    "not_yavru":     ("Yavru daha oyuncudur: sık sık delirir, fareyi daha çok kovalar.",
                      "A kitten is more playful: more zoomies, more chasing.",
                      "Ein Kätzchen ist verspielter: mehr Zoomies, mehr Jagen."),
    "not_kor":       ("Görmeyen kedi daha durgundur: oyuncağı, oltayı ve imleci kovalamaz; yalnızca kendisine değeni yoklar.",
                      "A blind cat is calmer: it does not chase toys, the wand or the cursor; it only paws at what touches it.",
                      "Eine blinde Katze ist ruhiger: sie jagt nichts und tastet nur, was sie berührt."),
    "ad_ver":        ("Ad ver",              "Name",                "Name geben"),
    "ad_soru":       ("Kedinin adı:",        "The cat's name:",     "Name der Katze:"),
    "adsiz":         ("adı yok",             "no name",             "kein Name"),
    "gizle":         ("Gizle",               "Hide",                "Ausblenden"),
    "goster":        ("Göster",              "Show",                "Einblenden"),
    "disa_aktar":    ("İlerlemeyi dışa aktar…", "Export progress…",  "Fortschritt exportieren…"),
    "ice_aktar":     ("İlerlemeyi içe aktar…",  "Import progress…",  "Fortschritt importieren…"),
    "ice_onay":      ("Bu bilgisayardaki ilerleme dosyadakiyle değiştirilecek ve kedi yeniden başlayacak. Devam edilsin mi?",
                      "Progress on this computer will be replaced by the file and the cat will restart. Continue?",
                      "Der Fortschritt auf diesem Computer wird durch die Datei ersetzt und die Katze startet neu. Fortfahren?"),
    "ice_hata":      ("Dosya okunamadı: bu bir Pixel Kedi ilerleme dosyası değil.",
                      "Could not read the file: it is not a Pixel Kedi progress file.",
                      "Datei nicht lesbar: keine Pixel-Kedi-Fortschrittsdatei."),
    "disa_tamam":    ("İlerleme kaydedildi:", "Progress saved:",     "Fortschritt gespeichert:"),
    "tanilama":      ("Tanılama raporu…",    "Diagnostic report…",  "Diagnosebericht…"),
    "tanilama_tamam": ("Rapor panoya kopyalandı; sohbete yapıştırabilirsiniz. Dosyası da burada:",
                       "The report was copied to the clipboard; you can paste it into the chat. The file is here:",
                       "Der Bericht wurde in die Zwischenablage kopiert; Sie können ihn im Chat einfügen. Die Datei liegt hier:"),
    "mama_ver":      ("Mama ver",            "Feed",                "Füttern"),
    "ac":            ("Karnı aç",            "Hungry",              "Hungrig"),
    "tok":           ("Karnı tok",           "Not hungry",          "Satt"),
    "magaza":        ("Mağaza",              "Shop",                "Laden"),
    "kilitli":       ("Kilitli",             "Locked",              "Gesperrt"),
    "acildi":        ("Açıldı ✓",            "Unlocked ✓",          "Freigeschaltet ✓"),
    "getir":         ("Tıkla: getir",        "Click: bring it out", "Klicken: holen"),
    "gonder":        ("Tıkla: gönder",       "Click: send away",    "Klicken: wegschicken"),
    "kedi2":         ("İkinci kedi",         "Second cat",          "Zweite Katze"),
    "cimen":         ("Kedi çimeni",         "Cat grass",           "Katzengras"),
    "sayfa1":        ("Oyuncak mağazası",    "Toy shop",            "Spielzeugladen"),
    "sayfa2":        ("Eşya mağazası",       "Furniture shop",      "Möbelladen"),
    "sayfa3":        ("Bakım",               "Care",                "Pflege"),
    "yastik":        ("Yastık",              "Cushion",             "Kissen"),
    "hali":          ("Halı",                "Rug",                 "Teppich"),
    "koltuk":        ("Berjer koltuk",       "Wingback chair",      "Ohrensessel"),
    "somine":        ("Şömine",              "Fireplace",           "Kamin"),
    "sayfa":         ("Sıradaki mağaza",     "Next shop",           "Nächster Laden"),
    "tek_goz":       ("Tek gözlü",           "One-eyed",            "Einäugig"),
    "yavru":         ("Yavru",               "Kitten",              "Kätzchen"),
    "ac_tikla":      ("{n} XP · tıkla, aç",  "{n} XP · click to unlock", "{n} XP · klicken"),
    "xp_gerekli":    ("{n} XP gerekli",      "Needs {n} XP",        "{n} XP nötig"),
    "ayarlar":       ("Ayarlar",             "Settings",            "Einstellungen"),
    "tam_ekran":     ("Tam ekranda gizlen",  "Hide in fullscreen",  "Im Vollbild ausblenden"),
    "acilis":        ("Windows ile başlat",  "Start with Windows",  "Mit Windows starten"),
    "ses_sec":       ("Kendi sesini seç…",   "Choose your own sound…", "Eigenen Ton wählen…"),
    "ses_varsayilan": ("Hazır sese dön",     "Use the built-in sound", "Standardton verwenden"),
    "ses_dosyasi":   ("Ses dosyası (*.wav)", "Sound file (*.wav)",  "Tondatei (*.wav)"),
    "sec":           ("Bir şey seç",         "Pick something",      "Etwas wählen"),
    # kedi türleri
    "siyah":         ("Siyah",               "Black",               "Schwarz"),
    "turuncu_tekir": ("Turuncu tekir",       "Orange tabby",        "Rot getigert"),
    "gri_tekir":     ("Gri tekir",           "Grey tabby",          "Grau getigert"),
    "smokin":        ("Smokin",              "Tuxedo",              "Smoking"),
    "beyaz":         ("Beyaz",               "White",               "Weiß"),
    # oyuncaklar
    "yumak":         ("Yün yumağı",          "Ball of yarn",        "Wollknäuel"),
    "top":           ("Top",                 "Ball",                "Ball"),
    "fare":          ("Oyuncak fare",        "Toy mouse",           "Spielmaus"),
    "olta":          ("Tüylü olta",          "Feather wand",        "Federangel"),
    "kutu":          ("Karton kutu",         "Cardboard box",       "Karton"),
    "agac":          ("Kedi ağacı",          "Cat tree",            "Kratzbaum"),
    "otomat":        ("Mama otomatı",        "Auto feeder",         "Futterautomat"),
    "oto_kum":       ("Otomatik tuvalet",    "Self-cleaning litter box", "Automatisches Katzenklo"),
}

# kedinin başının üstünde çıkan yazılar (her biri ayrı bir piksel çizim)
# (mırlama yazıları dile bağlı değildir: grr, schnurr ve prrr her dilde sırayla çıkar)
_EFEKT = {
    "miyav": ("miyav", "meow",  "miau"),
}


def ayarla(kod):
    global _secili
    _secili = kod if kod in DILLER else "en"
    return _secili


def secili():
    return _secili


def t(anahtar, varsayilan=None):
    m = _METIN.get(anahtar)
    if m is None:
        return varsayilan if varsayilan is not None else anahtar
    return m[_SIRA.index(_secili)]


def efekt(ad):
    m = _EFEKT.get(ad)
    return m[_SIRA.index(_secili)] if m else ad
