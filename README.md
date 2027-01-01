# Pixel Kedi

Masaüstünde yaşayan, fareyi kovalayan piksel kedi. Kendi küçük saydam penceresinde durur,
açık pencerelerin üstüne çıkar, ekranın kenarlarına tırmanır, sıkılınca kendi kendine oyalanır.

![Boyut ölçeği](docs/olcek.png)

## Kurulum (Windows)

**[PixelKedi-Kurulum.exe dosyasını indir](https://github.com/Venfurtina/pixel-kedi/releases/latest/download/PixelKedi-Kurulum.exe)**
ve çift tıkla: İleri → İleri → Kur → Bitir. Python ya da başka bir şey kurmak gerekmez.

- Dosya kendi başına çalışır: bağlantı yerine dosyanın kendisini de gönderebilirsin (USB, bulut
  klasörü, mesajlaşma uygulaması). Bazı e-posta servisleri `.exe` eklerini kabul etmez.
- Yönetici izni istemez; yalnızca senin kullanıcına kurar.
- Başlat menüsüne **Pixel Kedi** kısayolu koyar; istersen masaüstüne ve Windows açılışına da ekler.
- Yeni sürüm çıkınca kedi haber verir ve kurulum programını indirtir; üstüne kurman yeter (aşağıda:
  Güncelleme). Kurulu kedi kendi klasörüne hiçbir şey yazmaz.
- Kaldırmak için: Windows Ayarlar → Uygulamalar → Pixel Kedi → Kaldır. Ayarların, XP'n ve kedinin
  adı silinmez (`%APPDATA%\pixel-kedi`).

**İlk açılıştaki uyarı:** Program imzasız olduğu için Windows "Windows kişisel bilgisayarınızı
korudu" diyebilir. **Ek bilgi → Yine de çalıştır** ile geçilir; bir kez sorulur.

**Antivirüs uyarısı:** Program imzasız ve az bilindiği için bazı antivirüsler (Bitdefender gibi)
sezgisel olarak engelleyebilir. Bu bir yanlış alarmdır, ama kalıcı çözümü ancak antivirüs
üreticisinden gelir: kurulum dosyasını üreticiye "yanlış alarm" (false positive) olarak bildirmek
(Bitdefender için <https://www.bitdefender.com/consumer/support/answer/29358/>; onaylanırsa birkaç saat
içinde düzeltilir) ya da programı bir kod imzalama sertifikasıyla imzalamak.
Uygulama şüphe çeken davranışlardan kaçınacak şekilde kurulur: kedi, gömülü Python'un kendi imzalı
programıyla (`runtime\pythonw.exe`) açılır; bu dosyanın adı değiştirilmez, kopyası alınmaz. Görev
Yöneticisi'nde kedi bu yüzden `pythonw.exe` adıyla görünür. Kurulu kedi varsayılan ayarlarla kendi
klasörüne yazmaz, başka süreç başlatmaz, internetten kod indirmez (ayrıntı: Sağlamlık ve denemeler).

Kurulum programı her sürümde GitHub'ın Windows makinesinde üretilir ve yayınlanmadan önce orada
gerçekten denenir (`.github/workflows/kurulum.yml`, `kurulum/`); denemelerden biri kalırsa sürüm
yayınlanmaz.

## Kaynaktan çalıştırma (geliştirici)

### Windows

1. **Python'u kur** (kuruluysa geç): <https://www.python.org/downloads/> adresinden indir.
   Kurulum penceresinin en altındaki **"Add python.exe to PATH"** kutusunu işaretle,
   sonra "Install Now".
2. **Klasörü bilgisayara al:** ZIP olarak indirdiysen ZIP'e sağ tıkla → **Tümünü ayıkla**.
   (ZIP'in içinden çalıştırma; önce ayıklanmış olmalı.)
3. Ayıklanan `pixel-kedi` klasöründeki **`baslat.bat`** dosyasına çift tıkla.
   "Windows kişisel bilgisayarınızı korudu" uyarısı çıkarsa **Ek bilgi → Yine de çalıştır**.
4. İlk açılışta siyah bir pencere 1–3 dakika kurulum yapar (PySide6, ~80 MB) ve kendiliğinden
   kapanır; kedi ekranın üstünden düşer. Sonraki açılışlar anındadır.

Kedi görünmezse **`hata_goster.bat`** dosyasına çift tıkla: aynı programı konsol penceresiyle
açar, hata varsa orada yazar. Kapatmak için kediye sağ tık → **Çıkış** (ya da saatin yanındaki
kedi simgesi).

### Tek dosyalık Pixelcat.exe

`baslat.bat` bir kez çalıştıktan sonra **`exe_yap.bat`** dosyasına çift tıkla. 2–5 dakikada
klasörde `Pixelcat.exe` oluşur (yaklaşık 40 MB). Exe'yi üretmek için Python gerekir; üretilen
dosya ise tek başına çalışır: Python kurulu olmayan bir bilgisayara kopyalanabilir, başkasına
gönderilebilir. İmzasız olduğu için
Windows ilk açılışta "bilinmeyen yayıncı" uyarısı verebilir (**Ek bilgi → Yine de çalıştır**).

**Windows ile başlat:** sağ tık → Ayarlar → *Windows ile başlat*. O an çalışan sürümü
(`.exe` ya da klasördeki betik) kaydeder; dosyayı sonradan taşırsan bir kez elle açman yeter,
kayıt kendini düzeltir.

### Linux / macOS

`./baslat.sh` — ya da elle: `pip install -r requirements.txt` ardından `python -m kedi`.

Exe'yi yeniden üretirken eski `Pixelcat.exe` çalışıyorsa Windows onu değiştirtmez
("PermissionError ... Zugriff verweigert / Access is denied"); `exe_yap.bat` bunu fark eder ve
kediyi kapatmanı bekler. `Pixelcat.exe` kendini güncelleyemez (yeni sürümü yalnızca bildirir).

## Kediyle neler yapılır

| Ne yaparsan | Ne olur |
| --- | --- |
| Fareyi kedinin yakınında, onun hizasında gezdir | Bazen fark edip kovalar. Fare uzaklaşır ya da başka bir yüksekliğe çıkarsa arkasından bir an bakıp bırakır |
| Fareyi kedinin üstüne getir | Yere yatar, kendini sevdirir, mırlar; okşadıkça kalp çıkar. Bazen sırtüstü dönüp karnını da sevdirir, bazen de pat diye kalkıp kaçar |
| Basılı tutup sürükle | Ensesinden tutulur; bıraktığın yere (pencere üstü, öbür ekran) düşer |
| Fareyle çevresinde halkalar çiz | Seni izleyerek olduğu yerde döner (yandan, karşıdan, öbür yandan); birkaç turda başı döner ve bir süre kovalamayı bırakır |
| Tek tık | Miyavlar (uyuyorsa uyanır) |
| Çift tık | Seçili oyuncağı fırlatır |
| Oyuncağı sürükleyip bırak | Fareyi savurduğun hızla fırlar |
| **Sağ tık** | **Halka menü** (aşağıda) |

### Halka menü

Kediye sağ tıklayınca çevresinde yedi düğme açılır; üzerine geldiğin düğmenin ne olduğu ve
o anki durumu ortada yazar (boşken toplam XP görünür). Ortaya tıklamak bir geri götürür,
dışarı tıklamak ya da Esc kapatır.

- **Oyuncak** → yumak / top / fare (seçtiğin hemen fırlatılır), tüylü olta, karton kutu, kedi ağacı.
  Henüz açılmamış olanlar yalnızca gölge olarak görünür; tıklayınca mağazaya götürür
- **Avatar** → kedinin adını ve görünüşünü seçtiren düzenleyici (aşağıya bak)
- **Mama ver** → yanına mama kabı konur (tokken de yer, ama kilo alır; aşağıya bak)
- **Mağaza** → XP ile öge açma; üç sayfa: "Oyuncak mağazası", "Eşya mağazası" ve "Bakım"
  (ok düğmesi sıradaki mağazaya geçirir)
- **Uyut / Uyandır**
- **Ayarlar** → Fareyi kovala · Ses · Boyut (küçük 1x / büyük 2x) · Dil (Türkçe / English /
  Deutsch) · Tam ekranda gizlen · Windows ile başlat
- **Çıkış**

Saatin yanındaki kedi simgesinde aynı ayarların klasik menüsü de durur; uyku süresi ve
"Kendi sesini seç" yalnızca oradadır. Menünün en üstünde sürüm numarası yazar.

### Avatar: kedinin adı ve görünüşü

Uygulama **ilk açılışta** kedini tasarlamanı ister; sonra kediye sağ tık → **Avatar** ile (ya da
saatin yanındaki simgenin menüsünden) dilediğin zaman değiştirirsin.

Kedi pencerenin ortasında durur; altında her özelliğin bir satırı vardır: **‹ seçenek ›**.
Seçenekler yalnızca sol ve sağ oklarla değişir, değiştikçe ortadaki kedi de değişir. Hangi özelliği
değiştiriyorsan kedi onu en iyi gösteren duruşa geçer (göz ve kulak için oturur, kuyruk için yürür).
Klavyeyle de kullanılır: **↑ ↓** özelliği seçer, **← →** seçeneğini değiştirir, Enter onaylar,
Esc vazgeçer. Pencere ve düğmeleri uygulamanın piksel görünüşüyle çizilir; yazılar piksel yazı
tipiyledir (halka menü ve kedinin ad etiketi de).

![Avatar düzenleyici](docs/avatar.png)

| Seçim | Seçenekler |
| --- | --- |
| Ad | En çok 16 harf; başının üstünde yarı saydam bir etikette, her dakika 10 saniye görünür |
| Renk | Siyah, turuncu tekir, gri tekir, smokin, beyaz, kahverengi tekir, krem |
| Yaş | Yetişkin · **Yavru** (küçük gövde, koca kafa; daha oyuncudur: çok daha sık delirir, fareyi daha çok kovalar) |
| Gözler | İki gözü görüyor · **Tek gözlü** (bir gözü kapanmış, üstünde yara izi) · **Görmüyor** (gözlerin yerinde, kürkün koyu tonlarıyla çizilmiş hafif birer çukur) |
| Kuyruk | Kuyruklu · Kuyruksuz (kuyruk yerine küçük bir çıkıntı) |
| Kulaklar | Normal · Büyük · Küçük · **Yaralı** (bir kulağı çentikli, ucu kopuk) · Tek kulaksız · Kulaksız |

Toplam 7 renk × 2 yaş × 3 göz × 2 kuyruk × 6 kulak = 504 ayrı kedi.

**Görmeyen kedi** daha durgundur: oyuncağı, oltayı ve fare imlecini kovalamaz. Kendisine değen
oyuncağı ya da tüyü patisiyle yoklar, yakınında kıpırdayan imleci kulaklarını dikip dinler; az
koşar, az zıplar, daha çok oturur ve uyur. Sevilmeyi öbür kediler gibi sever.

İkinci kedinin avatarı ayrıdır: ona sağ tıklayıp Avatar dersen onun düzenleyicisi açılır (ilk
gelişinde krem bir yavrudur). Eski sürümlerde seçilmiş hazır "tür" kendiliğinden avatara çevrilir.

### Gizleme, ilerlemeyi taşıma, tanılama

Üçü de saatin yanındaki kedi simgesinin menüsündedir.

- **Gizle / Göster:** Kedi ve bütün eşyalar bir anda gizlenir, aynı yolla puf diye geri gelir.
  Üç yolu var: menüdeki "Gizle", kedi simgesine **sol tık**, ya da Windows'ta **Ctrl+Alt+K**.
  Kısayol başka bir programdaysa kaydedilemez; o zaman menüde kısayol yazmaz, öbür iki yol çalışır.
  Uygulama yalnızca bu tek tuş bileşimini dinler.
- **İlerlemeyi dışa / içe aktar:** XP, açılan ögeler, kediler (tür, ad, kilo), eşyaların yerleri ve
  ayarlar tek bir dosyaya yazılır; başka bilgisayarda "içe aktar" ile yüklenir. İçe aktarma o
  bilgisayardaki ilerlemenin yerine geçer (önce sorar) ve kediyi yeniden başlatır. Dosya
  okunurken temizlenir: bilinmeyen ya da bozuk değerler alınmaz.
- **Tanılama raporu:** Sürüm, ekranlar, ölçek, görev çubuğu, açık pencerelerin yerleri, kediler,
  ayarlar ve hata kaydı tek metinde toplanır; panoya kopyalanır ve bir dosyaya yazılır. Bir
  sorun olduğunda bu metni yapıştırmak yeterlidir. Pencere başlıkları ve kullanıcı adı rapora
  girmez.

### XP ve mağaza

| Ne olursa | XP |
| --- | --- |
| **Aç kediyi beslemek** (Mama ver). Kap bitince sayılır. Yedikten sonra 4 dakika karnı toktur; tokken beslersen XP gelmez, kilo alır | +5 |
| **Kediyi sevmek.** Fare kedinin üstünde oynadıkça süre birikir; toplam her 20 saniye için verilir. Ara verip sonra devam etmek de sayılır, artan süre kapatıp açınca da saklanır. İmleç kıpırdamadan duruyorsa süre işlemez | +5 |
| **Kakayı çöpe atmak.** Beş dakikada bir bir köşede kedi kumu belirir, kedi gidip kakasını yapar. Kaka bir dakika kumda kalır; üstüne tıklarsan yandaki çöp kutusuna uçar. Temizlemezsen kendiliğinden gider, ceza yoktur | +15 |
| Kedi **mama otomatından** kendi yer (otomat kuruluysa) | +2 |
| Kedi **otomatik tuvaleti** kullanır (kuruluysa; tuvalet kendini temizler) | +5 |
| Kedi **çok yüksekten düşer** (yaklaşık ekranın üçte ikisi ve fazlası; tutup yüksekten bırakmak da sayılır). Sersemler, yıldızlar görür. Toplam sıfırın altına inmez | −5 |

Mağazadaki ögeler yeterli XP birikince tıklanarak açılır. Açılmış bir ögeye tıklayınca masaüstünde
puf bulutuyla belirir. Açılana kadar ne oldukları menüde
yazmaz: yalnızca gölgeleri, "???" ve gereken XP görünür. Fiyat harcanan para değil, ulaşılması
gereken eşiktir: açmak XP'yi azaltmaz. (Harcansın istenirse `kedi/magaza.py` içinde
`XP_HARCANIR = True`.)

| Sayfa | Öge | Eşik |
| --- | --- | --- |
| Oyuncak mağazası | Top | 20 XP |
| | Oyuncak fare | 80 XP |
| | Karton kutu | 150 XP |
| | Tüylü olta | 240 XP |
| | Kedi ağacı | 350 XP |
| Eşya mağazası | Yastık | 100 XP |
| | Halı | 180 XP |
| | Berjer koltuk | 300 XP |
| | Şömine | 500 XP |
| Bakım | Kedi çimeni | 120 XP |
| | İkinci kedi | 600 XP |
| | Mama otomatı | 800 XP |
| | Otomatik tuvalet | 1000 XP |

XP yüksekten düşme yüzünden eşiğin altına inse de açılmış ögeler açık kalır.

**Deneme modu:** `deneme_modu.bat` kediyi o oturumluk bütün ögeler açık olarak başlatır; kayıtlı
XP'ye ve açtıklarına dokunmaz. (XP ve açılan ögeler `%APPDATA%\pixel-kedi\ayar.json` dosyasında
durur; `kedi/ayarlar.py` yalnızca ilk açılıştaki varsayılanlardır.)

Yün yumağı baştan açıktır. Bakım işleriyle saatte kabaca 100–150 XP birikir; kediyi sevmek
bunun üstüne dakikada 15 XP'ye kadar ekler.

### Oyuncaklar

- **Yumak / top / fare:** Fırlatılır; kedi kovalar, pati atar, sırtüstü yatıp tekmeler. 25 saniyede puf diye kaybolur.
- **Tüylü olta:** İmleç oltaya dönüşür, ucundan ipiyle bir tüy sarkar ve imleci oynattıkça sallanır.
  Açıkken kedi kesintisiz delilik (zoomies) modunda tüyü kovalar ve arada yakalar. Yakalamışken
  sertçe çekersen ip süner, kedi bırakır ve tüy geri yaylanır; yumuşakça yukarı kaldırırsan kedi
  tüye asılı kalır ve imleçle birlikte taşınır (bir pencerenin üstüne bile indirilebilir). Bir
  dakika sonra ya da menüden yeniden seçilince olta bırakılır.
- **Karton kutu:** Kedinin yanına konur ve kaldırılana kadar kalır. Kedi içine zıplar, saklanır
  (yalnızca kulakları ve gözleri görünür), arada başını çıkarır; saklanırken imleç yakınından
  geçerse içinden üstüne fırlar.
- **Kedi ağacı:** Kapatılana kadar kalır. Raflarına çıkar, tepesinde oturur ya da uyur, direğini tırmalar.

- **Mama otomatı:** Kedi acıkınca kendi gidip yemliğinden yer. Kuruluyken ilgilenmediğinde
  kendiliğinden mama kabı çıkmaz; elle beslemek yine mümkündür.
- **Otomatik tuvalet:** Beş dakikada bir kedi içine girer, işini görür, tuvalet kendini temizler.
  Kuruluyken eski kum kabı çıkmaz. Kaldırırsan eski kum yine beş dakikada bir gelir (+15 XP'lik
  elle temizlik).

- **Kedi çimeni:** Saksıda çimen. Kedi arada gidip kemirir (çimen bir süre kısa kalır, sonra
  yeniden uzar). Sindirime iyi gelir: her kemirişte kilosu bir dakika daha erken gider.

### Rahat köşe (eşya mağazası)

- **Şömine:** Alevi kare kare dalgalanır ve çevresine hafif, sıcak bir ışık halesi yayar (hale
  tıklamaları tutmaz). Kedi yaklaştıkça **ateşe bakan kenarındaki pikseller sarı-turuncu
  aydınlanır, öbür kenarı hafifçe gölgelenir**; ışık alevle birlikte titreşir. Aynı ışık yakındaki
  eşyalara da (koltuk, yastık, kutu, ağaç...) vurur. Kedi ateşin başına gidip ona dönük somun
  olur, mırlar, mayışır; uykusu gelince çoğu zaman ateşin yanında uyur.
- **Berjer koltuk (bej):** Kedi oturağına zıplar; üstünde oturur, yalanır, uyur. Sürüklersen
  üstündeki kedi de gelir.
- **Yastık:** Kedinin yatağı: uykusu gelince çoğunlukla yastığa gidip üstünde uyur, bazen de
  üstünde somun olur. Aynı anda tek kedi sığar.
- **Halı:** Kedi üstünde yoğurmayı ve yuvarlanmayı sever.

Şömine ve koltuk **ekrandaki yerlerine göre döner; önleri hep ekranın ortasına bakar**:

| Yer | Görünüş |
| --- | --- |
| Ekranın kenarına dayalı (kenara kadar sürüklenince yaslanır) | Tam yandan profil |
| Sol üçte bir | Sağa dönük çapraz: şöminenin ateşli yüzü sağda, sol yanında tuğla duvarı |
| Orta | Tam karşıdan |
| Sağ üçte bir | Sola dönük çapraz |

**Şömine önceliklidir:** ekranda şömine varsa ve koltuk ona yakınsa (yaklaşık 180 sprite pikseli,
yani büyük boyda 360 ekran pikseli içinde), koltuk ekranın ortasına değil **şömineye döner**.
Şömine yoksa ya da uzaktaysa koltuk yukarıdaki kurala uyar. Kenara yaslanmış koltuk her durumda
profilden görünür.

Kutu, ağaç, çimen, otomat, tuvalet ve rahat köşe eşyaları **sürüklenerek** zemin boyunca istenen yere yerleştirilir; yerleri
hatırlanır ve bir sonraki açılışta aynı yerde belirirler. Kutuyu içinde kedi varken sürüklersen
kedi de onunla gelir, ağacı sürüklersen rafındaki kedi de.

**Kaldırmak için:** fareyi ögenin üstünde bir buçuk saniye kıpırdatmadan tut; köşesinde kırmızı
bir çarpı belirir. Çarpıya tıklayınca öge puf diye kalkar (mağazadan yeniden getirilebilir).

### Kilo

Kedi **tokken** (son yemeğinden sonraki 4 dakika içinde) yine beslenirse bir aşama şişmanlar;
dört aşama vardır. Şişmanladıkça:

- **yavaşlar** (yürüme, koşma ve tırmanma hızı son aşamada yaklaşık yarıya iner),
- **daha sık tuvalete gider** (beş dakika yerine son aşamada iki dakikada bir; fazladan
  beslendikten sonra en geç 50 saniyede),
- gövdesi yuvarlaklaşır, bacakları bodur kalır; en şişman iki aşamada **insan gibi oturup**
  yalanır: göbeği kat kat, arka ayakları önde açık, bir ön patisi yere dayalı. En şişman aşamada
  boş otururken de böyle oturur.

Fazla beslenmezse her aşama **8 dakika** sonra bir geri iner. Koştukça bu süre kısalır (koştuğu
her saniye üç saniye siler), en az **4 dakikaya** kadar iner; arada yediği her öğün kazandığı
sürenin 80 saniyesini geri alır, kedi çimeni ise bir dakika kazandırır. Tüylü olta kediyi
koşturmanın en kolay yoludur. Kilo kaydedilir: kedi bir sonraki açılışta aynı kiloda başlar ve
o aşamanın sekiz dakikası yeniden sayılır.

### İkinci kedi

Mağazadan açılınca birinci kedinin yanında puf diye belirir; mağazadaki düğmesiyle gönderilip geri
çağrılır. Kendi avatarı vardır: ona sağ tıklayıp açtığın halka menüde "Avatar" ve "Uyut" ona uygulanır.
İki kedi birbirinin yanına gidip koklaşır ve yalaşır, kovalamaca oynar (yakalanan yere yuvarlanır),
biri uyuyorsa öbürü gelip yanına kıvrılır, aynı oyuncağın peşinden koşar. Mama verdiğinde ikinci
kedi de kabın karşı yanına geçip birlikte yer; tokken yerse o da kilo alır. İlk gelişinde yavru
kedidir. Tuvalet ve XP işleri birinci kedinindir. İki kedi aynı ekranda kalır; birinci kediyi başka ekrana taşırsan
ikincisi de peşinden gelir.

### Kendi başınayken

Rastgele seçer: oturur, etrafa bakar, gezinir, **sık sık yalanır** (pati, yüz yıkama, arka
bacağı kaldırarak, kafayı sırta çevirerek; arada "mlem..." yazısı çıkar), kaşınır, gerinir, esner, somun olur, yan yatar,
yuvarlanır, yoğurur, tırmalar, delirir (zoomies: göz bebekleri gözün tamamını kaplar),
pencereden pencereye atlar, ekran kenarına tırmanır, komşu ekrana geçer.

- **Yön değiştirme:** Yürürken ya da koşarken geri dönünce aniden aynalanmaz; çapraz ve karşıdan
  (bazen de arkadan) görünen ara karelerle döner. Hızını kesmez, koşarken göz açıp kapayana kadar sürer.
- **Geliş ve gidiş:** Açılınca puf bulutunun içinde top gibi dönerek belirir; kapatınca
  yine top olup puf diye kaybolur.
- **Tırnak törpüleme:** Ekran kenarına gidip duvarı, ya da bastığı yeri (görev çubuğu,
  pencerenin üstü ya da kenarı) tırnaklarıyla kazır; kazıdığı yerden küçük parçalar
  ufalanıp dökülür ve kaybolur.
- **Görev çubuğu:** Zemin görev çubuğunun üstüdür. Çubuk otomatik gizleniyorsa kedi ve yerdeki
  her şey onunla birlikte inip kalkar.
- **Tam ekran:** Bulunduğu ekranı bir oyun ya da tam ekran video kaplayınca gizlenir,
  kapanınca puf diye geri gelir (Ayarlar'dan kapatılabilir).

- **Av:** Fare yakınında (yaklaşık bir pencere genişliği) ve aşağı yukarı kendi hizasında
  hareket ederken bazen fark eder ("!"), göz bebekleri büyür, siner, popo sallar, üstüne
  atlar. Fare durunca, uzaklaşınca, yukarı kaçınca ya da bir süre sonra ilgisini kaybeder.
- **Uyku:** Yoruldukça bir köşeye gidip kıvrılır. Uyurken fareyi kovalamaz; üstüne
  gelirsen ya da biçilen uyku süresi dolarsa uyanır.
- **Mama:** Onunla uzun süre (2,5–5 dakika) ilgilenmezsen ekranın bir köşesinde mama kabı
  belirir; gidip yer, kap puf diye kaybolur, sonra yüzünü yıkar.
- **Yükseklik:** Pencerenin kenarından aşağı bakar; alçaksa atlar, yüksekse atlamaz ve
  başka yol arar (daha alçak bir pencere ya da ekran kenarından tutunarak inmek).
  Hiç yol yoksa bir süre mahsur kalıp miyavlar, sonunda cesaretini toplayıp atlar.
- **Oyuncak:** Süresi (25 sn) dolunca puf diye kaybolur.
- **Ses:** Miyavladığında kısa bir "miyv" duyulur; en çok iki dakikada bir, daha sık değil.
  Hazır ses kayıt değil sentezdir (`araclar/ses_uret.py`) ve gerçek bir kedinin yerini tutmaz.
  Gerçek bir kayıt kullanmak için tepsi menüsünden **Kendi sesini seç…** ile bir WAV dosyası
  göster; **Hazır sese dön** ile geri alınır.

## Güncelleme

Kedi açıldıktan birkaç saniye sonra (ve açık kaldıkça altı saatte bir) yeni bir sürüm var mı diye
bakar. Ne yapacağı kurulum biçimine ve kipe bağlıdır:

| Kip | Kurulum programıyla kurulan kedi | ZIP'ten çalışan kopya (`baslat.bat`) |
| --- | --- | --- |
| **Önce sor** (varsayılan) | Küçük bir pencere açar: İndir / Sonra. "İndir" kurulum programını tarayıcıda indirir; onu çalıştırınca kedi kapanır, yeni sürüm kurulur, kedi geri gelir. **Kedi kendi dosyalarına dokunmaz** | Pencere açar: Kur / Sonra. "Kur" denince indirir, dosyalarını değiştirir, yeniden başlar |
| **Kendiliğinden kur** | Sormadan indirir, kendi dosyalarını değiştirir ve yeniden başlar (aşağıdaki uyarıya bak) | Aynısı |
| **Kapalı** | Hiç bakmaz; internete hiç bağlanmaz | Aynısı |

**Neden kurulu kedi varsayılanda kendini kurmuyor:** Bir programın internetten kod indirip kendi
dosyalarını değiştirmesi ve yeniden başlaması, zararlı yazılımların da yaptığı bir şeydir. Davranışa
bakan antivirüsler bunu engelleyebilir; Bitdefender'lı bir bilgisayarda kedi tam güncellenirken
"zararlı" sayılıp engellendi (kurulum programı ise sorunsuz çalışıyordu). Bu yüzden kurulu kedi
varsayılanda yalnızca haber verir ve güncellemeyi, kullanıcının kendi çalıştırdığı kurulum programı
yapar. "Kendiliğinden kur" bilerek seçilebilir; antivirüsün buna izin vermesi gerekir.

Kip, kediye sağ tık → Ayarlar → **Güncelleme** ile ya da saatin yanındaki simgenin menüsünden
değişir; aynı menüde **Güncellemeleri denetle** de vardır. Ayar bilgisayara özeldir: bir bilgisayarda
kendiliğinden, öbüründe kapalı olabilir.

**Nereden gelir, ne gönderilir:** Yalnızca uygulamanın GitHub deposundan (`kedi/guncelle.py` içindeki
adres) iki şey indirilir: sürüm bilgisi ve deponun ZIP arşivi. İstekte kullanıcıya ya da bilgisayara
ait hiçbir bilgi yoktur; ayarlar, XP ve kedinin adı hiçbir yere gönderilmez.

**Güvenlik sınırı:** Güncelleme, o depoya konan kodu bu bilgisayarda çalıştırır. İndirilen her dosya
SHA-256 özetiyle doğrulanır (bozuk ya da yarım inmiş bir güncelleme kurulmaz), ama bu deponun
kendisine güvenmenin yerini tutmaz. Güvenmediğin bir bilgisayarda ya da iş bilgisayarında "Önce sor"
ya da "Kapalı" kullan.

**Kurulurken:** "Kur" denince ekranın sağ alt köşesinde küçük bir kutu çıkar: önce "Güncelleme
indiriliyor", sonra "Güncelleme kuruluyor". Kediler puf diye gider, dosyalar yerine konur, kedi yeni
sürümle geri gelir. Antivirüs her dosyayı taradığı için bu birkaç saniyeden yarım dakikaya kadar
sürebilir; kutu ekranda durdukça kurulum sürüyordur. O sırada kedi yeniden açılırsa kurulum
bozulmaz: açılan kopya kurulumun bitmesini bekler.

**Ters giderse:**
- İndirme bozuksa, internet yoksa ya da ağ GitHub'ı engelliyorsa hiçbir şey değişmez; kedi şimdiki
  sürümle sürer.
- Kurulum yarıda kalırsa (elektrik kesintisi gibi) bir sonraki açılışta eski dosyalar geri konur.
- Yeni sürüm açılamazsa kedi bir kez daha açıldığında eski sürüm geri gelir ve o sürüm bir daha
  kendiliğinden kurulmaz (bir sonraki sürüm yine denenir).
- Yeni sürüm açılır ama düzgün çalışmazsa (ana döngüsü saniyelerce her adımda hata verirse) kedi bunu
  kendisi fark eder: sürümü başarısız sayar, bir kez yeniden başlar ve eski sürüme döner.
- Antivirüs bir dosyayı o an tarıyorsa Windows o dosyaya dokundurmaz; her dosya işlemi birkaç saniye
  boyunca yeniden denenir.
- Dosyalar yine de yerine konamazsa (antivirüs uygulamanın kendi dosyalarını değiştirmesini engelliyor
  olabilir) hiçbir şey değişmez, kedi şimdiki sürümle geri gelir ve o sürüm ertelenir: bir saat boyunca
  kendiliğinden yeniden denenmez, sorulmaz da (her başarısızlıkta süre iki katına çıkar, en çok bir
  gün). Menüden **Yeni sürümü kur** denirse yine denenir. Neden, kayıt dosyasına yazılır.
- "Kur" dendikten sonra güncelleme indirilemezse bilgi kutusu kapanır ve saatin yanında bir bildirim çıkar.
- Yalnızca sürümün kendi dosyaları değişir. `.venv`, ayarlar, XP ve klasöre senin koyduğun dosyalar
  yerinde kalır. Uygulamanın kendi dosyalarında elle yaptığın değişiklikler güncellemede silinir.

`Pixelcat.exe` kendi dosyalarını değiştiremez; orada yeni sürüm yalnızca bildirilir. Kurulum
programıyla kurulan kedi "kendiliğinden kur" kipinde kendini günceller; tek ayrıcalık: yeni sürüm
başka bir kitaplık istiyorsa (çok seyrek) kendiliğinden kurulamaz, kedi yeni kurulum programını önerir.

**Yayınlamak (geliştirici):** Sürüm numarasını `kedi/__init__.py` içinde artır, notu
`araclar/surum_notu.json` içine yaz, `python araclar/yayinla.py` ile `surum.json` dosyasını yeniden
üret (her dosyanın özeti; testler tutarsızsa kalır) ve klasörü deponun `main` dalına gönder. Açık
olan kediler bir sonraki denetimde yeni sürümü görür.

## Tek kedi

Aynı anda yalnızca bir Pixel Kedi çalışır. Kedi ikinci kez açılırsa yeni açılan, eskisinin yerini alır
(`kedi/tekil.py`): eskisinden kapanmasını ister. Eskisi takılmış olsa da bu isteği bekçisi görür ve
kendisi kapanır; ancak süreç bütünüyle yanıtsızsa birkaç saniye sonra sonlandırılır. Yani kedi
takılırsa yeniden açmak yeter; ekranda iki kedi birikmez. Tek ayrıcalık: açık kedi o an güncelleme
kuruyorsa ona dokunulmaz; yeni açılan kopya çekilir, kurulum bitince kedi kendiliğinden geri gelir.

## Sağlamlık ve denemeler

Kedinin donması kabul edilebilir bir şey değildir; bunun için üç katman vardır:

- **Bir bölümün hatası kediyi durdurmaz.** Ana döngü bölümlere ayrılmıştır (pencereleri okuma, her
  kedinin adımı, oyuncaklar, her pencerenin çizimi). Bir bölüm hata verirse yalnızca o atlanır, hata
  kayda yazılır; hata veren kedi yere bırakılıp baştan bir davranış seçer.
- **Hata saniyelerce sürerse** kedi kendini bir kez yeniden başlatır (en çok on dakikada bir).
- **Ana döngü gerçekten kilitlenirse** (hiç adım atmıyorsa) ayrı bir bekçi bunu fark eder: altı
  saniyede o an programın ne yaptığını kayda yazar, yirmi saniyede yerine yeni bir kedi başlatır ve
  kilitlenen kopya kendisi kapanır. Bilgisayarın uykuya dalması kilitlenme sayılmaz.

Hata vermeden oluşan sıkışmalar da (kedi aynı davranışta sonsuza kadar kalır; kayıtta hiçbir şey görünmez)
ayrıca avlanır ve testle sabitlenir: oyuncak varken ikinci oyuncağın atılması, oyuncak varken kedinin gizlenmesi,
kapanış animasyonu sırasında tıklanması, ekran küçülünce kabın dışarıda kalması, tutulurken pencerenin
gizlenmesi, halka menünün açık unutulması (`testler/test_uygulama.py`).

Her sürüm yayınlanmadan önce GitHub'ın Windows makinesinde şunlar gerçekten yapılır
(`kurulum/dene.py`); biri kalırsa sürüm yayınlanmaz:

| Deneme | Ne yapılır |
| --- | --- |
| Antivirüs | Makinedeki gerçek antivirüs (Microsoft Defender) açılır: gerçek zamanlı koruma ve davranış izleme bütün denemeler boyunca kediyi izler; sonunda kurulum dosyası ve kurulu klasör taranır. Defender bir şey yakalarsa sürüm yayınlanmaz |
| Davranış izi | Kurulu kedi çalışırken dışarıdan görünen her şey kaydedilir: yazdığı dosyalar, başlattığı süreçler, bağlandığı adresler, kayıt defteri. Hem Python'un içinden (`kedi/iz.py`) hem işletim sistemi düzeyinde (Microsoft Sysmon). Kurallar: kendi klasörüne yazmaz, süreç başlatmaz, yalnızca sürüm bilgisinin adresine bağlanır |
| Uzun deneme | İki gerçek pencere, bütün eşyalar ve dört kedi varken 100 saniye rastgele imleç hareketi, tık, sürükleme, pencere taşıma / küçültme: ana döngü bir kez bile hata vermemeli, hiç durmamalı |
| Pencere üstünde | Kedi gerçek bir pencerenin üstüne konur: donmamalı |
| Kilitlenme | Ana döngü bilerek kilitlenir: kedi kendini yeniden başlatmalı, döngüye girmemeli |
| Rastgele kapatma | Güncelleme sürerken süreç rastgele bir anda zorla kapatılır (antivirüsün süreci sonlandırması, elektrik kesintisi): sonraki açılışta kurulum ya tümüyle eski ya tümüyle yeni olmalı, asla karışık |
| Telaşlı açılış | Dosyalar yerine konurken kedi iki kez daha açılır: kurulum bozulmamalı |
| Kurulamayan güncelleme | Dosyalar yerine konamaz (dosyaları değiştirtmeyen antivirüs): kedi döngüye girmemeli |
| Kurulum, üstüne kurma, kaldırma | Temiz kurulum; eski sürümün (ve yarım kalmış bir güncellemenin) üstüne kurulum; kaldırma yalnızca uygulamanın kendi dosyalarını siler |

Gerçek antivirüslerin kararları kapalı kutudur: bu denemeler Bitdefender'ın (ya da bir başkasının)
programı engellemeyeceğini kanıtlamaz. Gösterdikleri şey, programın şüphe çeken davranışlardan
gerçekten arınmış olduğu ve müdahale edilse bile bozulmadığıdır.

## Kayıt (takılırsa ne olduğunu anlamak için)

Kedi, başına geleni ayar klasöründeki dosyalara yazar (`kedi/gunluk.py`):

- `kedi.log`: bu açılışın kaydı
- `kedi.onceki.log`, `kedi.onceki2.log`, `kedi.onceki3.log`: önceki üç açılışın kayıtları (kedi
  takılıp birkaç kez yeniden açılsa da kanıt kaybolmasın)

Windows'ta klasör `%APPDATA%\pixel-kedi` (Başlat → Çalıştır'a bunu yazınca açılır). Kayıtta sürüm,
güncelleme adımları, hatalar ve ana döngü altı saniyeden uzun yanıt vermezse o an programın ne
yaptığı bulunur. Ad, XP gibi bilgiler yazılmaz; dosyalar yalnızca bu bilgisayarda durur, hiçbir yere
gönderilmez. Menüdeki **Tanılama raporu** bu kayıtların son satırlarını da içerir.

## Kaynak tüketimi

GPU kullanmaz: kareler önceden büyütülür, Qt'nin yazılım çizicisi küçük bir pencereye
kopyalar. Kedi kıpırdamıyorsa pencere yeniden çizilmez ve zamanlayıcı seyrekleşir
(hareket halinde saniyede 30, otururken ~10–16, uyurken ~6 adım). Linux sanal ekranında
boştayken tek çekirdeğin yaklaşık %1'i, ~90 MB bellek ölçüldü; Windows'ta `Pixelcat.exe`
açıldıktan sonraki 20 saniyede tek çekirdeğin %2,7'sini ve 66 MB bellek kullandı.

## Yapı

```
kedi/beyin.py       davranışlar (arayüzden bağımsız, testlerle ekransız koşar)
kedi/dunya.py       zemin, duvarlar, pencere üst kenarları
kedi/pencereler.py  açık pencereleri okur (Windows: Win32, Linux: X11)
kedi/oyuncak.py     oyuncak ve olta ipi fiziği
kedi/uygulama.py    uygulama: kedilerin kayıtları, zamanlayıcı, ekranlar arası geçiş, gizlenme, menüler
kedi/pencere.py     saydam pencereler: kedi, oyuncak, eşyalar, ışık halesi, olta
kedi/ayarlar.py     ayarlar; okunurken temizlenir; ilerlemeyi dışa / içe aktarma
kedi/kisayol.py     hızlı gizleme kısayolu (Windows)
kedi/tanilama.py    tanılama raporu
kedi/acilis.py      Windows ile başlatma kaydı
pixel_kedi.py       başlatıcı (baslat.bat, Windows açılışı ve .exe bunu kullanır)
kedi/halka.py       sağ tık halka menüsü
kedi/magaza.py      XP ve mağaza kuralları
kedi/dil.py         arayüz metinleri (Türkçe, İngilizce, Almanca)
kedi/ses.py         "miyv" sesini çalar
araclar/sprite_uret.py   bütün piksel çizimleri üreten araç
araclar/ses_uret.py      miyv seslerini üreten araç
assets/             üretilmiş kareler: yaş ve kilo aşaması başına bir ana atlas (PNG + JSON; `_k1`..`_k4`
                    kilolu çizimlerdir), göz / kuyruk / kulak seçeneklerinin fark dosyaları
                    (`yas.kulak_buyuk.png` gibi), renk şemaları (renkler.json) ve sesler
kedi/avatar.py      avatar düzenleyici penceresi
kedi/yazi.py        piksel yazı tipi (assets/yazi/Tiny5-Regular.ttf); ekran pikseline tam oturan boyu verir
kedi/piksel.py      piksel görünüşlü pencere parçaları: çerçeve, düğme, onay kutusu, başlık çubuğu
kedi/guncelle.py    kendiliğinden güncelleme: denetle, indir, doğrula, yedekle, kur
kedi/kurtar.py      yarım kalan ya da açılmayan güncellemeyi geri alır (başlatıcı tek başına yükler)
kurulum/            kurulum programı: paketle.py (gömülü Python + uygulama), PixelKedi.iss (Inno Setup
                    sihirbazı), dene.py (Windows'ta kurulum, güncelleme ve kaldırma denemeleri)
.github/workflows/  kurulum programını üreten, deneyen ve yayınlayan derleme iş akışı
surum.json          sürüm numarası ve her dosyanın SHA-256 özeti (araclar/yayinla.py üretir)
kedi/sprite.py      atlasları yükler, seçilen renge boyar, kareleri keskin piksellerle büyütür
testler/            python -m pytest testler
```

Sürüm numarası `kedi/__init__.py` içindedir (`SURUM`). Uygulama ekranda istenen sayıda kediyi
taşıyabilir: birinci kedi, ikinci kedi ve ileride konuklar aynı listede durur. Denemek için
`python pixel_kedi.py --konuk=2` iki konuk kediyle açar (konuklar ayarlara yazılmaz).

Çizimler renkten bağımsız üretilir: her renk yuvası (kürk tonları, çizgiler, gözler...) yerine bir
yer tutucu renk kullanılır; uygulama seçilen rengi açılışta atlasın paletine yazar. Böylece yedi
renk için yedi ayrı çizim takımı gerekmez.

Görünüş seçenekleri de ayrı ayrı çizim takımı olarak saklanmaz. Her yaşın ana görünüşü (iki göz,
kuyruklu, normal kulak) tam atlastır; her özelliğin öbür seçenekleri ona göre **fark** dosyasıdır
(yalnızca değişen pikseller). Uygulama ana atlasın üstüne seçilen göz, kuyruk ve kulak farklarını
sırayla bindirir. Farkların aynı piksele dokunduğu görünüşler için küçük bir düzeltme dosyası
(`.ek_...`) vardır; böylece kurulan resim, o görünüşün doğrudan çizimiyle piksel piksel aynıdır
(`testler/test_avatar.py` bunu sınar). 504 kedinin tamamı 2,7 MB tutar.

**Yeni renk:** `araclar/sprite_uret.py` içindeki `RENKLER` sözlüğüne bir şema, `kedi/ayarlar.py`
içindeki `RENKLER` listesine adını ekle; `pip install numpy pillow` ve `python araclar/sprite_uret.py`
çalıştır (adının çevirisini `kedi/dil.py` içine ekle). **Yeni görünüş seçeneği:** aynı dosyadaki
`YASLAR` / `GOZLER` / `KUYRUKLAR` / `KULAKLAR` sözlüklerine ve `kedi/ayarlar.py` içindeki listeye ekle.
Bütün kedileri yeniden çizmek birkaç dakika sürer; yalnızca simgeler, oyuncaklar ve eşyalar
değiştiyse `python araclar/sprite_uret.py --efekt` birkaç saniyede bitirir. **Yeni oyuncak:** aynı dosyada çizimini,
`kedi/oyuncak.py` içinde fiziğini tanımla. **Yeni dil:** `kedi/dil.py` içindeki tabloya bir sütun ekle.

## Yazı tipi ve lisansı

Uygulamanın kendi çizdiği yazılar (avatar düzenleyici, halka menü, ad etiketi) **Tiny5** yazı tipiyle
yazılır: The Tiny5 Project Authors, [SIL Open Font License 1.1](assets/yazi/OFL.txt). Yazı tipi
dosyası değiştirilmeden, lisans metniyle birlikte `assets/yazi/` klasöründe durur ve `Pixelcat.exe`
içine de girer. Harfleri 2 piksellik karelerden oluşur; kedinin ve simgelerin pikselleriyle aynı
ızgaraya oturur. Türkçe ve Almanca harflerin tamamı vardır; onda olmayan bir harf (ada yazılan başka
bir alfabe gibi) sistem yazı tipinden tamamlanır. Dosya silinirse uygulama keskin kenarlı sistem
yazısıyla çalışmayı sürdürür. Saatin yanındaki simgenin menüsü ve dosya seçme pencereleri Windows'un
kendi pencereleridir; onlar sistem yazı tipiyle kalır.

## Bilinen sınırlar

- Birden fazla ekran: yan yana ekranlar arasında yürüyerek/zıplayarak geçer, fareyi
  kovalarken de geçer; sürükleyerek her ekrana taşınabilir. Üst üste dizilmiş ekranlara
  yalnızca taşıyarak geçer.
- Pencerelerin üstüne çıkma Windows ve Linux/X11'de çalışır; macOS'ta ve Wayland'de
  yalnızca zemin ve ekran kenarları vardır.
- Tam ekran algısı pencerenin ekranı kaplamasına bakar; başlığı olmayan pencereyle çalışan
  kimi oyunlarda gizlenmeyebilir.

## Yol haritası

Sonraya bırakılanlar; hiçbiri henüz yazılmadı. Ayrıntılı yapılabilirlik raporu ve çizilmiş yol
haritası ayrı bir belgede tutulur.

Sıra: hazırlık → çevrimiçi ziyaret (aynı ağ, sonra internet) → ortak ev ve park. Her adımın
sonunda bir geçiş ölçütü vardır; karşılanmadan sonraki adıma geçilmez.

### Önce: hazırlık (çevrimiçinden önce)

Yapılanlar (sürüm 0.15.0): kurulum programı; kendiliğinden güncelleme; ikiden çok kedi desteği, kedi adı, sürüm numarası, arayüz dosyasının
bölünmesi, ilerlemeyi dışa / içe aktarma, tanılama raporu, hızlı gizleme, **avatar düzenleyici**
(her kullanıcının kendine özgü tek bir kedisi: ad, renk, yaş, göz, kuyruk, kulak; çevrimiçinde
kedilerin karışmasını azaltır).

Kalanlar:

- Güncelleme denetimi: sürümlerin nereden dağıtılacağı kararı gerekiyor (depo özel).
- Testlerin Windows'ta kendiliğinden çalışması (GitHub Actions dakikası harcar; karar gerekiyor).
- Davranış dosyasının (`kedi/beyin.py`, 1900 satırı geçti) bölünmesi.
- XP dengesi (sevmek saatte 900 XP'ye kadar veriyor) ve gerçek miyav kaydı.

### Sondan bir önceki aşama: çevrimiçi ziyaret ve geçit

Kedilerin başka kullanıcıların masaüstüne geçip oradaki kedilerle oynaması.

- **Geçit:** Çevrimiçi olununca masaüstünde küçük bir geçit (kapı) açılır. Aynı bağlantıda buluşan
  kullanıcıların kedileri bu geçitten birbirlerinin ekranına geçer.
- **Bağlanma:** Bir kişi kapıyı açar ve bir davet kodu paylaşır, öbürleri ona bağlanır.
- **Oyun:** Konuk kedi karşı ekranda oradaki kediyle oynar (koklaşma, kovalamaca, yan yana uyuma:
  ikinci kedi için yazılmış davranışlar).
- **Dönüş kuralı:** Kedi öbür ekranda **en çok 2 dakika** kalır; süre dolunca geri dönme
  eğilimine girer ve geçitten evine döner.
- **Tasarım notları:** Kedinin her adımı ağdan akıtılmaz; konuk kedi bulunduğu bilgisayarda
  canlandırılır, ağdan yalnızca "geldi / gitti" bilgisi ile adı, türü ve kilosu gider. Kedi her an
  tek bir ekrandadır; bağlantı koparsa kendi ekranında yeniden belirir. Aynı ağda sunucusuz
  çalışır; internet üzerinden ya ev sahibinin modeminde port yönlendirme ya da küçük bir aracı
  sunucu gerekir. Ağdan yalnızca sabit biçimli kedi verisi geçmeli; özellik kapalı gelmeli ve tek
  tıkla kapanmalı.

### Son aşama: ortak ev ve kedi parkı (yalnızca çevrimiçi)

Kullanıcılar kendi avatarlarıyla tam ekran, piksel bir dünyada buluşur ve kediler için ortak bir
ev ile park kurar.

- **Giriş:** Geçide tıklanır; geçit büyüyerek ekranı kaplar, ekran siyaha döner, yükleme ekranından
  sonra dünya açılır.
- **İnşa:** Blok koyup kaldırarak serbest kurma; karakterler birlikte inşa eder. Önce iki boyut.
- **Önerilen görünüş:** Yandan kesit (bebek evi gibi): bugünkü kedi ve eşya çizimleri ile kedi
  davranışı değişmeden kullanılır.
- **Adımlar:** tek kişilik ev → avatar → birlikte inşa (2–6 kişi, dünya ev sahibinde) → kalıcı
  dünya ve park.
- **Kapsam dışı:** Herkese açık ortak alan (hesap, moderasyon ve sürekli sunucu gerektirir).

### Daha önce ertelenenler

- Eşyaları pencerelerin üstüne yerleştirme; pencere kapanınca eşyanın ve üstündekilerin gerçekçi
  bir fizikle yere düşmesi; kırılabilen eşyalar (yenisini almak zaman alır).
- Görevler (mini görevlerle oyuncak açma).
- Küçük sürprizler: bardak devirme, salatalık, hediye getirme, trip atma (seçilmedi).
