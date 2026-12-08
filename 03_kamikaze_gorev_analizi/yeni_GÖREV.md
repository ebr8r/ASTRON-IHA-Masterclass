# ASTRON SAVAŞAN İHA — OTONOM KAMİKAZE (YERDEKİ QR KOD OKUMA) GÖREVİ TEKNİK RAPORU

**Bölümler Arası Bağlantı Haritası:**
* **1. Yer Hedefi Algılama ve QR Okuma Hattı** $\rightarrow$ **2. Yaklaşma, Dalış ve Toparlanma (`Pull-Up`) Güdüm Stratejisi** *(Kameradan alınan piksel sapması ve QR okuma durumu; dalış açısı yönlendirmesini ve anında `Pull-Up` geçişini tetikler.)*
* **2. Yaklaşma, Dalış ve Toparlanma Güdüm Stratejisi** $\rightarrow$ **3. Güvenlik Zarfı, İrtifa Koruması ve Veri İletimi** *(Dalış manevraları alt güvenlik irtifası (`Safety Floor`), açı limitleri, 2 saniyelik zaman kuralları ve sunucu veri paketi kurallarıyla sınırlandırılır.)*
* **3. Güvenlik Zarfı, İrtifa Koruması ve Veri İletimi** $\rightarrow$ **4. Simülasyon ve Kademeli Doğrulama Yönetimi** *(QR okuma hızı, 100 m üzeri dalış başlangıcı, dalış–toparlanma irtifa marjı ve telemetri paket aktarımı Bench, SITL, HITL ve Saha testleriyle adım adım doğrulanır.)*

---

## 1. Yer Hedefi Algılama ve QR Okuma Hattı

### Amaç
Sabit kanatlı İHA'nın dalış sırasında yerdeki sabit hedef alanında bulunan **2 m x 2 m QR kodu** yüksek hız ve eğik görüş açısına rağmen milisaniyeler içinde tespit edip şifreli metnini çözmek, Hedef Vuruş Alanı içindeki okuma kanıtını kaydetmek ve görev mantığına aktarmak.

### Şartname ve Tasarım Kriterleri
* **Tek Kamera ve Sensör Kısıtı:** Kilitlenme (Dogfight) görevi için kullanılan kamera ile kamikaze görevi için kullanılan kamera **aynıdır**; kamikaze görevinde ek algılama/mesafe sensörü (**Lidar**, **Radar** vb.) kullanılmaz.
* **Hedef Fiziksel Yapısı:** Yarışma alanında 1 adet sabit yer hedefi bulunur; QR kod **`2 m x 2 m`** boyutundadır ve düz uçuşta okunmasını engellemek amacıyla dört tarafında **`45°` eğimli ve `3 m` yüksekliğinde** koruma plakaları yer alır. Her turda QR kod yenilenir.
* **Düşük ağırlık, maliyet ve güç tüketimi (SWaP-C)**
* **Yüksek kare hızı (FPS) ve düşük işlem gecikmesi (latency)**
* **Yüksek dalış hızında hareket bulanıklığına (motion blur) karşı direnç**
* **Değişen güneş ışığı, gölge ve zemin kontrastında kararlı çözümleme**
* **Görev bilgisayarında (Jetson) çalışan diğer süreçleri (güdüm/telemetri) boğmayan düşük CPU/GPU yükü**

### Çözüm
**Sabit Açılı Optik Kamera + Çok Katmanlı Hibrit Görüntü İşleme Boru Hattı (`Finder Pattern ROI` + Lokal Keskinleştirme / `Otsu` Eşikleme + `PyZBar / OpenCV` Çözümleyici):** Ağır derin öğrenme modelleri veya mekanik gimbal yerine gövdeye sabitlenmiş yüksek FPS'li kamera ile yalnızca ilgi bölgesini (**ROI**) kırparak çözen hafif ve deterministik mimari.

### Alternatifler
* **Sadece Ham Tam Kare (Full-Frame) Standart QR Okuma:** 1280x720 çözünürlükteki her kareyi doğrudan taramak işlemciyi yorar (FPS düşer) ve uzak/eğik mesafedeki QR kodları kontrast yetersizliği nedeniyle çözemez.
* **Yerdeki QR İçin Ağır Derin Öğrenme (YOLO) Kullanmak:** Geometrik köşe desenlerine (*Finder Pattern*) sahip QR kod için tüm karede ağır yapay zekâ koşturmak gereksiz GPU yükü ve gecikme yaratır.
* **2 Eksenli Mekanik Gimbal veya Çok Geniş Açılı (Balıkgözü) Lens:** Gimbal ağırlık ve titreşim riski ekler; balıkgözü lens ise dalış başlangıcında yerdeki QR kodu çok az piksele düşürerek okuma mesafesini kısaltır.

### Önerilen Yöntem Nasıl Çalışır?
Görüntü işleme düğümü (`qr_detector_pipeline`), kameradan gelen her kareyi dört aşamalı bir boru hattında (**pipeline**) işler:

1. **Ön İşleme ve Gri Tonlama (`Grayscale`):**
   * Dalış açısıyla uyumlu şekilde montajlanan ve yüksek enstantaneli (**Shutter Speed $\ge$ 1/1000 s**) çalışan kameradan gelen 720p @ 60 FPS görüntü tek kanallı gri tona çevrilerek bellek ve işlem yükü azaltılır.
2. **Finder Pattern ile İlgi Bölgesi (`ROI`) Kırpma:**
   * QR kodun üç köşesinde yer alan iç içe kare şeklindeki bulucu desenler (**Finder Pattern**) kontur hiyerarşisiyle tespit edilir. Tüm 920 bin pikseli işlemek yerine yalnızca QR kodun bulunduğu dar bölge kırpılarak işlem süresi **~35 ms'den ~5 ms'ye** düşürülür.
3. **Lokal İyileştirme ve Çift Motorlu Çözümleme (`Sharpening + Otsu + PyZBar/OpenCV`):**
   * Kırpılan küçük ROI bölgesi ölçeklenir; dalış kaynaklı hafif bulanıklığı gidermek için keskinleştirme (**Sharpening**) ve gölge/parlama farkını dengelemek için **Otsu adaptif eşikleme** uygulanır.
   * Netleştirilen siyah-beyaz matris öncelikli olarak **PyZBar**, yedek olarak **OpenCV QRCodeDetector** ile deşifre edilir.
4. **Yedek Tarama (`Fallback`), Merkez Sapması ve Kanıt Kaydı:**
   * Köşe desenleri yakalanamazsa görüntü ölçeklenerek tam kare hızlı tarama yapılır.
   * QR henüz okunamasa bile konumu tespit edildiği anda ekran merkezine göre piksel sapması ($\Delta x, \Delta y$) güdüm düğümüne beslenir; tespit anı `qr_seen_*.jpg`, okuma anı ise `qr_success_*.jpg` olarak kanıt kaydına alınır.

### Güçlü Yönler
* **Yüksek FPS ve Düşük İşlemci Yükü:** Tüm ekran yerine küçük ROI işlendiği için görev bilgisayarı (Jetson) ısınmadan yüksek kare hızında çalışır.
* **Erken Mesafeden Çözümleme:** Keskinleştirme ve Otsu eşikleme sayesinde uçak yere çok yaklaşmadan, daha yüksek ve güvenli irtifadayken QR kodu okuyup erken `Pull-Up` başlatabilir.
* **Tam İzlenebilirlik ve Video Doğrulaması:** Hem tespit hem okuma anının kaydedilmesi, şartnamedeki 2 saniyelik değerlendirme penceresi ve video teslimi için kesin kayıt sağlar.

### Zayıf Yönler ve Risk Yönetimi
* **Dalış Hızı Kaynaklı Hareket Bulanıklığı (`Motion Blur`):** Uçak dalışta aşırı hızlanırsa kareler çizgisel bulanıklaşabilir. *Çözüm:* Dalış fazında motor gazı (**Throttle**) güvenli seviyeye çekilir ve yüksek kamera enstantane hızı kullanılır.
* **Güneş Parlaması ve Sert Gölge Geçişleri:** Öğle güneşinde beyaz zeminde parlama veya bulut gölgesi kontrastı bozabilir. *Çözüm:* Sabit pozlama (**Manual Exposure**) ayarı ve Otsu eşikleme ile aydınlanma değişimleri dengelenir.
* **45° / 3 m Koruma Plakaları Nedeniyle Görüş Kapanması:** Hedef çevresindeki 45° eğimli, 3 m yüksekliğindeki plakalar çok sığ açıda QR'ı perdeleyebilir. *Çözüm:* Dalış açısı **25°–35°** bandında seçilerek kameranın hedefe uygun açıyla bakması sağlanır.

### Teknik Terim Açıklamaları (1. Bölüm)
* **SWaP-C (Size, Weight, Power, Cost):** Boyut, ağırlık, güç tüketimi ve maliyet dengesini ifade eden temel havacılık tasarım kriteridir.
* **Finder Pattern (Bulucu Desen):** QR kodun üç köşesinde bulunan ve tarayıcının kodun yerini, boyutunu ve eğimini hızlıca bulmasını sağlayan iç içe geçmiş kare işaretlerdir.
* **ROI (Region of Interest – İlgi Bölgesi):** Tüm kamera görüntüsü yerine yalnızca hedefin bulunduğu kırpılmış küçük alt bölgedir.
* **Otsu Eşikleme (Otsu Binarization):** Görüntüdeki ışık dağılımını otomatik analiz ederek gri tonlu görüntüyü en net siyah-beyaz eşik değerinden ayıran yöntemdir.
* **Motion Blur (Hareket Bulanıklığı):** Yüksek uçuş hızı veya titreşim nedeniyle tek karede oluşan yönlü görüntü kaymasıdır.
* **Shutter Speed (Deklanşör Hızı):** Kamera sensörünün ışık aldığı süredir; hızlandıkça (örneğin 1/1000 sn) hareket bulanıklığı azalır.
* **PyZBar / OpenCV QRCodeDetector:** Görüntü içerisindeki QR kodları okuyup şifreli metne dönüştüren açık kaynaklı yazılım kütüphaneleridir.

$\rightarrow$ *Bağlantı: Görüntü hattından üretilen hedef merkez sapması ($\Delta x, \Delta y$) ve QR okuma tetiği, **2. Bölümdeki** 4 fazlı güdüm ve dalış mimarisine aktarılır.*

---

## 2. Yaklaşma, Dalış ve Toparlanma (`Pull-Up`) Güdüm Stratejisi

### Kriterler
* Dalışa kalkış pistine göreli **en az 100 m** irtifa üzerinden başlanması (şartname zorunluluğu)
* Sabit kanatlı İHA'nın minimum hız (**stall**) ve dönüş yarıçapı sınırlarına tam uyum
* Hedef koridoruna sapmasız hizalanma ve 45° koruma plakalarına takılmayan kontrollü dalış açısı
* Rüzgâr sürüklenmesine ve GPS sapmasına karşı görsel düzeltme
* Salınım (**oscillation**) yapmadan kararlı merkezleme
* Okuma anında veya alt sınırda gecikmesiz, yumuşak tırmanış (**Pull-Up**) ve güvenli uçuş/iniş akışına devir

### Çözüm
**Otopilot (`PX4`) ile Uyumlu 4 Fazlı Durum Makinesi (`FSM`) + 100 m Üzeri Dalış Başlangıcı ve Dinamik Dalış Geometrisi + Sınırlı Görsel Güdüm (`Visual Servoing`):** Uzak fazda rüzgâr telafili düz yaklaşma koridoru kuran, 100 m üzerindeki güvenli irtifadan kontrollü dalışa geçen, kameradan gelen açısal hatayla burnu hedefe kilitleyen ve çift tetiklemeli `Pull-Up` ile uçağı güvenle çıkaran deterministik kontrol yapısı.

### Alternatifler
* **100 m Altı İrtifadan Dalışa Başlamak:** Şartnamede minimum dalış başlangıç irtifası kalkış pistine göreli **en az 100 m** olarak tanımlanmıştır; bu sınırın altından başlanan dalışlarda görev başarısız sayılır.
* **Sadece Sabit GPS Waypoint Görevi (`MissionItem`):** Önceden girilmiş koordinata kör uçuş yapar; GPS sapması veya rüzgâr sürüklenmesi olduğunda QR kodu kadraj dışına kaçırır.
* **45° Üzeri Çok Dik Dalış Açısı:** Yerçekimi ivmesiyle hava hızını tehlikeli seviyeye çıkarır, bulanıklığı artırır ve toparlanma için gereken dikey mesafeyi büyütür.
* **Alt Seviye Servo/Motor Kontrolünü Doğrudan Yazmak:** Otopilotun iç denge döngülerini devre dışı bırakmak uçuş kararsızlığı ve kırım riski doğurur.

### Önerilen Yöntem Nasıl Çalışır?
Görev bilgisayarı üzerindeki `fsm_controller_node` düğümü, otopilot ile `ROS 2 Offboard` üzerinden haberleşerek görevi dört katmanlı akışta yürütür:

1. **Faz 1 — Kalkış ve 100 m Üzeri Görev İrtifasına Tırmanış (`TAKEOFF_CLIMB`):**
   * İHA güvenli tutunma hızının üzerinde tırmanarak şartnamedeki **en az 100 m** minimum dalış başlangıç irtifasının üzerine (örneğin **110–120 m AGL**) çıkar. İrtifa ve hız şartı ardışık döngülerde doğrulandıktan sonra yaklaşma fazına geçilir; dalış başlangıç irtifası telemetri kaydında net şekilde izlenir.
2. **Faz 2 — Rüzgâr Telafili Hizalanma Koridoru (`APPROACH_TARGET`):**
   * Sabit kanatlı İHA'nın dönüş yarıçapı nedeniyle hedefe yakın keskin dönüş yapılmaz; hedefin **220–250 m** gerisinden rüzgâr doğrultusuna uygun düz bir yaklaşma koridoruna girilir.
   * Hava hızı (`airspeed`) ile yer hızı (`groundspeed`) farkından rüzgâr sürüklenmesi dikkate alınarak dalış başlangıcı hizalanır.
3. **Faz 3 — Kontrollü Dalış ve Görsel Güdüm (`KAMIKAZE_DIVE`):**
   * İHA **100 m üzeri** irtifadan **25°–35°** (ideal **30°**) dalış açısıyla alçalmaya başlar ve motor gazını güvenli/düşük seviyeye çeker.
   * Kameradan gelen piksel merkez sapmaları ($\Delta x, \Delta y$), kamera görüş açıları (`FOV`) üzerinden **Yaw ve Pitch açı hatalarına** dönüştürülür; sınırlı kazanç ve değişim hızı limiti (**Slew Rate Limiting**) ile uçak burnu salınım yapmadan QR merkezine yönlendirilir.
4. **Faz 4 — Çift Tetiklemeli Güvenli Tırmanış (`PULLUP_RECOVERY`):**
   * **QR kod okunduğu anda** VEYA **alt emniyet irtifasına (`Safety Floor`) inildiğinde** (hangisi önce gerçekleşirse) dalış anında sonlandırılır; tam gaz ve kontrollü pozitif **Pitch** komutuyla güvenli irtifaya geri tırmanılır.
   * Toparlanma sonrasında tur kurallarına göre otonom uçuşa/diğer hedefe veya otonom iniş aşamasına geçilir.

### Güçlü Yönler
* **Şartname İrtifa Şartına Uyum:** 100 m üzerindeki başlangıç irtifası ve telemetri doğrulaması, görev başarısızlığı riskini baştan önler.
* **Sabit Kanat Fiziğine ve 45°/3 m Plaka Yapısına Uyum:** Uygun yaklaşma koridoru ve 25°–35° dalış açısı, hem dönüş yarıçapına hem de koruma plakalarının görüş açısına uyum sağlar.
* **Salınımsız Görsel Kilitlenme ve Otopilot Uyumu:** `Slew Limiting` ve açı sınırları dalışta yalpalamayı önler; PX4 iç denge döngüleri korunur.

### Zayıf Yönler ve Risk Yönetimi
* **Atalet Kaynaklı İrtifa Sarkması (`Altitude Undershoot`):** `Pull-Up` komutu verildiği an sabit kanatlı uçak ataleti nedeniyle bir miktar daha alçalabilir. *Çözüm:* Gerçek alt emniyet eşiğinin üzerinde erken tetikleme payı (**Pull-Up Margin**) bırakılır.
* **Dalışta Kısa Süreli Görüntü Kaybı:** Titreşim veya güneş parlaması nedeniyle QR tek bir karede kaybolabilir. *Çözüm:* Tek karelik kopmalarda mevcut dalış açısı kısa süre korunur; alt irtifa kontrolü kesintisiz devam eder.
* **Kaza-Kırım Sonrası Görev Tamamlama Riski:** Şartnameye göre QR okunsa bile kaza-kırım yaşanırsa otonom iniş yapılamadığı için görev tamamlanmış sayılmaz. *Çözüm:* Dalış ve `Pull-Up` sonrası uçuş zarfı ve otonom iniş hazırlığı emniyet sınırlarıyla korunur.

### Teknik Terim Açıklamaları (2. Bölüm)
* **FSM (`Finite State Machine` – Durum Makinesi):** Görevin tanımlı aşamalara (`TAKEOFF_CLIMB`, `APPROACH_TARGET`, `KAMIKAZE_DIVE`, `PULLUP_RECOVERY`) ayrıldığı ve net koşullarla geçiş yaptığı kontrol yapısıdır.
* **Stall (Perdövites):** Hava hızı minimum tutunma sınırının altına düştüğünde kanatların kaldırma kuvvetini kaybetmesidir.
* **AGL (`Above Ground Level`):** Uçağın deniz seviyesine göre değil, doğrudan altındaki zemine göre yüksekliğidir.
* **Visual Servoing (Görsel Güdüm):** Kamera görüntüsündeki piksel sapmasını doğrudan uçağın yönelim (`Yaw`/`Pitch`) düzeltmesine dönüştüren kontrol yöntemidir.
* **Slew Rate Limiting (Değişim Hızı Sınırlama):** İki kontrol döngüsü arasında açı veya hız komutunun ani sıçrama yapmasını engelleyerek uçağı yumuşatan sınırlamadır.
* **Altitude Undershoot / Pull-Up Margin:** Dalıştan çıkış manevrası başlarken uçağın ataletiyle bir miktar daha alçalması (**Undershoot**) ve bunu telafi etmek için alt limitin yukarısında tırmanışı başlatma payıdır (**Pull-Up Margin**).

$\rightarrow$ *Bağlantı: Dalış ve toparlanma komutlarının emniyet sınırları içinde kalması, 2 saniyelik paket/pencere kuralları ve sunucu bildirimi **3. Bölümde** tanımlanmıştır.*

---

## 3. Güvenlik Zarfı, İrtifa Koruması ve Veri İletimi

### Kriterler
* Sıfır yere çarpma ve uçuş irtifa limiti (alan dışı çıkış) ihlali
* Sensör kısıtına tam uyum (kamikaze görevinde Lidar/Radar vb. ek sensör kullanılmaması)
* Görev bilgisayarı (Jetson) donması veya haberleşme kopmasına karşı donanımsal yedeklilik (**Failsafe**)
* Kamikaze paketinin dalış bitiminden **en geç 2 saniye** sonrasına kadar sunucuya iletilmesi ve **hatalı kamikaze cezasından** kaçınma
* Alan boşaltma sonrası **10 dakika** içinde video teslimi ve otonom inişle görevin eksiksiz tamamlanması

### Çözüm
**Otopilot-Merkezli Emniyet Zarfı (`Native Failsafe & Envelope Protection`) + Çift Tetiklemeli `Pull-Up` + Zaman Damgalı ve Kontrollü Sunucu İletim İstemcisi:** Uçuş güvenliğini otopilotun (PX4) barometrik/GPS/telemetri tabanlı yerleşik korumalarına devreden, paketi 2 saniyelik süre sınırına ve şartname kurallarına göre gönderen üç katmanlı güvenlik ve veri mimarisi.

### Alternatifler
* **Lidar / Radar Gibi Ek Sensör Kullanmak:** Şartnamede kamikaze görevi için bu tür sensörlerin kullanılmaması açıkça belirtilmiştir; ağırlık/güç artışı da yaratır.
* **Tüm Emniyet Kontrollerini Görev Bilgisayarına Yazmak:** Jetson aşırı ısındığında veya ROS 2 düğümü çöktüğünde İHA korumasız kalır.
* **Şartları Sağlamadan veya Gecikmeli Paket Göndermek:** Dalış bitiminden 2 saniye sonra giden veya vuruş şartlarını/hatasızlığı sağlamayan paketler **hatalı kamikaze tespiti cezasına** yol açar; ayrıca bir müsabakada kamikaze görevinden yalnızca **1 kez** puan alınabilir.

### Önerilen Sistem Nasıl Çalışır?
Güvenlik ve veri bütünlüğü üç birbirini tamamlayan katman üzerinden işletilir:

1. **Alt Katman — Otopilot Yerleşik Koruması (`Native Failsafe & Envelope Protection`):**
   * Otopilotun kendi irtifa/konum ve uçuş zarfı (maksimum yatış/eğim, stall sınırı ve uçuş irtifa limiti) korumaları aktif tutulur; uçuş irtifa limitinin altına inilmesi alan dışı çıkış riski olarak engellenir.
   * **Heartbeat (Kalp Atışı) Koruması:** Jetson ile otopilot arasındaki `Micro XRCE-DDS` akışı kesilirse otopilot otomatik olarak güvenli **Loiter** veya **RTL** moduna geçer.
   * **RC Override:** Yerdeki güvenlik pilotu tek anahtarla otonomiyi anında kesip manuel kontrolü devralabilir.
2. **Orta Katman — Çift Tetiklemeli İrtifa Koruması (`Dual-Trigger Pull-Up`):**
   * Otopilot telemetrisinden alınan irtifa verisi sürekli izlenir. QR okunmamış olsa bile erken emniyet eşiğine inildiği an dalış zorla kesilir ve pas geçilerek tırmanış başlatılır.
3. **Üst Katman — 2 Saniyelik Zaman Penceresi, Sunucu Bildirimi ve Yerel Kayıt:**
   * Şartnameye göre değerlendirmede **dalış bitiş zamanının 1 saniye öncesi ve 1 saniye sonrası** olmak üzere **2 saniyelik** zaman dilimi esas alınır; bu pencerede en az 1 karede QR sınırlarının tamamı Hedef Vuruş Alanı içinde ve en az 1 karede QR okunabilir olmalıdır.
   * QR okunduğunda **dalış bitiş zamanı** ve **QR içindeki şifreli metin** uygun formatta pakete eklenir ve **dalış bitiminden en geç 2 saniye sonrasına kadar** yarışma sunucusuna iletilir.
   * Ağda anlık gecikme olursa 2 saniyelik gönderim penceresini aşmayacak şekilde kısa zaman aşımıyla hızlı tekrar deneme yapılır; hatalı paket göndermemek için yalnızca geçerli okuma ve koşullar sağlandığında tetiklenir.
   * Gönderim kaydı, kanıt görselleri ve uçuş/video kayıtları yerel diske alınır; yarışma alanını boşaltma için verilen **10 dakika** içinde değerlendirme videosu teslim edilir (kaza-kırım halinde otonom iniş yapılamayacağı için görev tamamlanmış sayılmaz).

### Güçlü Yönler
* **Şartname Kurallarına Tam Uyum:** Sensör yasağı, 100 m minimum dalış başlangıç irtifası, 2 saniyelik paket/pencere kuralı ve 10 dakikalık video teslimi kurgusuyla çelişmez.
* **Yazılım Çökse Bile Tam Uçuş Güvenliği:** Görev bilgisayarı devre dışı kalsa dahi otopilot uçağı güvenli modda tutar; güvenlik pilotu her an devralabilir.
* **Hatalı Paket Cezasına Karşı Filtre:** Geçerli okuma ve süre kontrolü sayesinde yanlış/geç paketlerle ceza riski azaltılır.

### Zayıf Yönler ve Risk Yönetimi
* **İrtifa Sensörü Kayması (`Baro / Altitude Drift`):** Uçuş boyunca basınç/irtifa ölçümünde sapma oluşabilir. *Çözüm:* Kalkış pisti referanslı irtifa doğrulaması ve erken `Pull-Up` emniyet payı uygulanır.
* **Ağ Gecikmesi ve Video Teslim Süresi Riski:** Sunucuya gönderimde gecikme veya iniş sonrası video aktarımında yavaşlık yaşanabilir. *Çözüm:* Hafif paket yapısı, 2 saniyelik pencereyi aşmayan hızlı deneme ve uçuş sonrası hazır video aktarım akışı kullanılır.

### Teknik Terim Açıklamaları (3. Bölüm)
* **Flight Envelope Protection (Uçuş Zarfı Koruması):** İHA'nın aerodinamik sınırlarını (aşırı yatış, aşırı dalış açısı, stall hızı) aşmasını engelleyen otopilot güvenlik kalkanıdır.
* **Micro XRCE-DDS:** Görev bilgisayarındaki ROS 2 düğümleri ile PX4 otopilotu arasında düşük gecikmeli veri alışverişi sağlayan haberleşme köprüsüdür.
* **Heartbeat (Kalp Atışı):** Görev bilgisayarı ile otopilotun birbirine düzenli gönderdiği canlılık sinyalidir; kesilirse acil durum modu devreye girer.
* **Loiter / RTL / RC Override:** Acil durumda İHA'nın havada daire çizerek beklemesi (**Loiter**), kalkış noktasına dönmesi (**RTL**) veya güvenlik pilotunun kumandayla kontrolü almasıdır (**RC Override**).
* **Hatalı Kamikaze Cezası ve Alan İşgal Cezası:** Şartlara uymayan/hatalı kamikaze paketinde uygulanan ceza (**Hatalı Kamikaze Cezası**) ve alan boşaltma için verilen 10 dakikalık video teslim süresinin aşılmasında uygulanan cezadır (**Alan İşgal Cezası**).

$\rightarrow$ *Bağlantı: Tüm bu algılama, 100 m üzeri dalış-toparlanma ve güvenlik/iletim katmanlarının sahaya çıkmadan önce doğrulanma planı **4. Bölümde** yer almaktadır.*

---

## 4. Simülasyon ve Kademeli Doğrulama Yönetimi

### Kriterler
* Sıfır donanım kırım riski
* Gerçek sabit kanat uçuş fiziğine ve kamera/telemetri/sunucu gecikmelerine yakınlık (**Sim-to-Real** tutarlılığı)
* Ölçülebilir ve tekrarlanabilir sayısal test metrikleri (100 m başlangıç irtifası, dalış bitiş zamanından $\pm 1\text{ s}$ pencere, $\le 2\text{ s}$ paket gönderimi)
* Parametrelerin (`kamikaze_config.yaml`) kod değiştirmeden hızlı kalibrasyonu

### Çözüm
**Dört Aşamalı Kademeli Doğrulama (`Offline Bench` $\rightarrow$ `SITL` $\rightarrow$ `HITL` $\rightarrow$ `Kademeli Saha Uçuşu`):** Önce görüntü işleme hattını, ardından Gazebo + PX4 + ROS 2 simülasyonunu, sonrasında gerçek Jetson + Pixhawk donanım döngüsünü ve en son güvenli irtifada gerçek saha uçuşunu doğrulayan sistemli test süreci.

### Önerilen Sistem Nasıl Çalışır?
1. **Aşama 1 — Görüntü İşleme ve QR Doğrulama (`Offline / Bench Test`):**
   * 2 m x 2 m ölçekli ve 45° / 3 m koruma plakası geometrisine uygun farklı mesafe, eğim (25°–35°), ışık/gölge ve hareket bulanıklığı içeren test görüntüleriyle *Finder Pattern ROI + Keskinleştirme/Otsu + PyZBar/OpenCV* hattının okuma süresi (ms) ve başarı oranı ölçülür; `qr_seen` / `qr_success` kayıtları doğrulanır.
2. **Aşama 2 — Yazılım-İçi Simülasyon (`SITL: Gazebo + PX4 + ROS 2 Humble`):**
   * Sabit kanatlı uçak modeli üzerinde 4 fazlı durum makinesi (`1_TAKEOFF_CLIMB` $\rightarrow$ `2_APPROACH_TARGET` $\rightarrow$ `3_KAMIKAZE_DIVE` $\rightarrow$ `4_PULLUP_RECOVERY`) **en az 100 m** dalış başlangıç irtifası şartıyla rüzgârlı ve rüzgârsız senaryolarda koşturulur.
   * Dalış açısı, görsel merkezleme kazançları (`Slew Limit`), `Pull-Up` irtifa marjı ve dalış bitiminden itibaren 2 saniye içindeki paket gönderim zamanlaması bu ortamda test edilir.
3. **Aşama 3 — Donanım Döngülü Test (`HITL: Gerçek Jetson + Pixhawk`):**
   * Simülasyon ortamı sanal sensör ve kamera akışı üretirken; görev ve QR algoritmaları gerçek **Jetson**, uçuş kontrolü ise gerçek **Pixhawk** üzerinde çalıştırılır.
   * Gerçek FPS, uçtan uca gecikme, işlemci sıcaklığı ve `Heartbeat` kopması durumunda otopilotun `Loiter/RTL` geçiş tepkisi doğrulanır.
4. **Aşama 4 — Kademeli Saha Uçuşu ve Log Analizi:**
   * Sırasıyla: *Manuel uçuş ve kamera kaydı $\rightarrow$ Yüksek irtifada (100 m üzeri başlangıç ve güvenli alt tabanla) dalış ve `Pull-Up` provası $\rightarrow$ Gerçek QR okuma, 2 saniye içinde sunucu bildirimi, otonom iniş ve 10 dakika içinde video teslimi uçuşu*.
   * Her uçuşta **ROSBag**, otopilot logları (**ULog**) ve kayıtlı video incelenerek başlangıç irtifası, dalış açısı, $\pm 1\text{ s}$ vuruş penceresi, minimum çökme irtifası ve okuma mesafesi raporlanır.

### Güçlü Yönler
* **Sıfır Kırım Riski ile Kalibrasyon:** `Pull-Up` marjı, 100 m üzeri dalış başlangıcı ve 2 saniyelik paket zamanlaması gerçek uçağı riske atmadan simülasyonda optimize edilir.
* **Hata Kaynağının Net Ayrışması:** Bir aksaklık olduğunda bunun QR algoritmasından mı, `MicroXRCEAgent` / telemetri köprüsünden mi yoksa uçuş parametrelerinden mi kaynaklandığı izole olarak görülür.

### Zayıf Yönler ve Risk Yönetimi
* **Simülasyon ile Gerçek Saha Farkı (`Sim-to-Real Gap`):** Simülasyondaki ışık, rüzgâr ve ağ gecikmesi gerçek sahadan farklı olabilir. *Çözüm:* Gerçek kamera ile yerde farklı güneş açılarında alınan görüntülerle `Bench Test` yapılır, ilk uçuşlarda yüksek emniyet payı kullanılır ve sunucu paket/video aktarımı sahada önceden doğrulanır.

### Teknik Terim Açıklamaları (4. Bölüm)
* **SITL (`Software-In-The-Loop`):** Uçuş kontrolcüsü ve otonom görev düğümlerinin fiziksel donanım olmadan tamamen bilgisayar simülasyonunda test edilmesidir.
* **HITL (`Hardware-In-The-Loop`):** Gerçek Jetson ve Pixhawk donanımlarının, simülatörden gelen sanal uçuş ortamıyla birlikte gerçek zamanlı çalıştırıldığı test aşamasıdır.
* **ROSBag / PX4 ULog:** Uçuş ve simülasyon sırasında geçen tüm ROS 2 mesajlarının (`ROSBag`) ve otopilot sensör/mod kayıtlarının (`ULog`) sonradan analiz edilmek üzere saklandığı kayıt dosyalarıdır.
* **Sim-to-Real Gap:** Simülasyon ortamındaki ideal koşullar (ışık, titreşim, rüzgâr) ile gerçek saha uçuşu arasındaki fiziksel farktır.
# ASTRON SAVAŞAN İHA — OTONOM KAMİKAZE SORU-CEVAP VE SUNUM REHBERİ

> **Soru:** *"Bize kamikaze görevini baştan sona, adım adım algoritma gibi özetler misin? Kalkıştan itibaren ne yapıyoruz, hangi koşullarda nasıl dallanıyoruz?"*  
> *(Not: Aşağıdaki metin, kaptan/jüri sorularına verilen yanıtları, baştan sona anlatım yapısını ve konuşma özetini tek yerde toplu okumak için hazırlanmıştır.)*

---

## 1. Kaptan Soru-Cevap Notları

### 1.1. 4 Fazlı Kamikaze Nedir?
* **Özeti:** Dalış görevini tek bir komut yerine sırayla `TAKEOFF_CLIMB` (en az 100 m irtifaya çıkış) $\rightarrow$ `APPROACH_TARGET` (rüzgâr telafili düz yaklaşma koridoru) $\rightarrow$ `KAMIKAZE_DIVE` (25°–35° kontrollü dalış ve QR okuma) $\rightarrow$ `PULLUP_RECOVERY` (çift tetiklemeli güvenli tırmanış) olarak dört ayrı aşamaya bölen bir durum makinesi (`FSM`) yapısıdır.
* **Geçiş Mantığı:** Her fazın net çıkış koşulu vardır; uçak `>= 100 m` irtifaya çıkmadan dalışa başlamaz, sabit kanat dönüş yarıçapına göre geriden hizalanır, dalışta piksel sapmasıyla merkezlenir ve QR okunduğunda VEYA alt emniyet sınırına inildiğinde gecikmeden `Pull-Up` yapar.

### 1.2. Kaç Derece Açıyla Dalış Yapacağımızı Nereden Biliyoruz? Tahmin mi, Şartnamede mi Yazıyor?
* **Özeti:** Şartnamede sabit bir dalış açısı (örneğin `30°`) yazmaz; `25°–35°` (örneğin `30°`) bandı uçağın geometrisine ve uçuş fiziğine dayanan bir mühendislik tasarım aralığıdır, rastgele bir tahmin değildir.
* **Dayanakları:**
  1. Hedefin çevresindeki `45°` eğimli ve `3 m` yüksekliğindeki koruma plakalarının görüşü kapatmaması.
  2. Dalış hızının, hareket bulanıklığının (`motion blur`) ve `Pull-Up` toparlanma mesafesinin aşırı büyümemesi.
  3. Sabit kanatlı İHA'nın kendi aerodinamik yapısına göre `SITL` ve saha testleriyle kesin açının kalibre edilmesi.

### 1.3. QR Okunmazsa Ne Yapacağız?
* **Özeti:** Hedefi aramak veya okumak için yere inmek yerine alt emniyet irtifasında (`Safety Floor` / `Pull-Up Margin`) gecikmeden `Pull-Up` yapıp güvenli irtifaya çıkarız.
* **Detayları:** Okunamayan QR için sunucuya paket göndermeyerek hatalı kamikaze cezası yemeyiz; `qr_seen` / log ve video kayıtlarıyla neden okunamadığını analiz eder, tur/süre uygunsa yaklaşma açısını ve rüzgâr telafisini güncelleyip yeni geçiş planlarız.

### 1.4. `XRCE-DDS` (`xrsd` diye duyulan) Kullanacağız Dedi, Bu Ne Anlama Geliyor?
* **Özeti:** Görev bilgisayarındaki (Jetson) `ROS 2` düğümleri ile otopilot (Pixhawk/Cube üzerindeki `PX4`) arasındaki düşük gecikmeli haberleşme köprüsü olan `Micro XRCE-DDS` (`MicroXRCEAgent` + `uxrce_dds_client` + `px4_msgs`) kastedilir.
* **Detayları:** Eski MAVROS yaklaşımı yerine daha hafif ve doğrudan iletişimi sağlar; simülasyonda (`SITL`) çoğunlukla UDP üzerinden, sahada (`HITL` / uçuş) ise seri/USB hattı üzerinden çalışır ve `Heartbeat` koparsa `PX4` güvenli moda (`Loiter` / `RTL`) geçer.

### 1.5. `UDP` Ne Demek?
* **Özeti:** Bağlantı kurma (`handshake`) ve kaybolan paketi sıra/teslimat garantisiyle yeniden gönderme beklemesi yapmadan paketi en hızlı şekilde ileten düşük gecikmeli ağ protokolüdür (`User Datagram Protocol`).
* **Detayları:** Anlık telemetri, kontrol ve simülasyon (`SITL`) köprülerinde TCP'ye kıyasla daha düşük gecikme sunar; çünkü eski gecikmiş bir paketi beklemek yerine en güncel verinin hızla akması önemlidir.

### 1.6. Haberleşme Ekibinden Konum Gelecek, Kamikazede Bunu Nerede Kullanacağız?
* **Özeti:** Yarışma sunucusundan gelen sabit yer hedefinin (`2 m x 2 m` QR + `45° / 3 m` koruma plakaları) konumunu, uçağı `>= 100 m` irtifada doğru yaklaşma koridoruna sokmak ve dalış başlangıç bölgesini belirlemek için kaba yönelimde kullanırız.
* **Detayları:** GPS sapması ve rüzgâr nedeniyle yalnızca koordinata güvenmeyiz; hedefe yaklaşıp QR kadraja girdiğinde son hizalamayı ve okumayı kameradan gelen piksel sapması ($\Delta x, \Delta y$) ile yaparız.

### 1.7. `ROS` Kullanacağız Dedi, Burada Neyden Bahsetti?
* **Özeti:** Görev bilgisayarındaki kamikaze yazılımını (görüntü işleme, 4 fazlı görev durum makinesi, haberleşme/paket yönetimi) ayrı düğümlere (`node`) bölüp `topic` mesaj kanallarıyla birbirine bağlayan `ROS 2` yazılım altyapısı kastedilir.
* **Detayları:** Düğümlerin ayrık çalışması hata ayıklamayı ve geliştirmeyi kolaylaştırır; bu `ROS 2` düğümleri `Micro XRCE-DDS` üzerinden `PX4` ile konuşur.

### 1.8. QR Bulunmazsa Nasıl Bulacağız?
* **Özeti:** Sunucudan gelen hedef konumuna göre yaklaşma koridorunu ve kamera arama alanını hizalar, görüntüde köşe desenleri (`Finder Pattern`) bulunamazsa tam kare (`Fallback`) tarama ve `Otsu` kontrast iyileştirmesine geçeriz. Dalışta QR hiç bulunamazsa alt emniyet irtifasında paket göndermeden `Pull-Up` yapıp yukarı çıkar, rüzgâr/açı düzeltmesiyle uygun koşulda ikinci geçiş deneriz.

### 1.9. Kamikaze Görevinde Bir Problemi Bulup Nasıl Çözeceksiniz?
* **Özeti:** Önce `ROSBag`, `PX4 ULog` ve `qr_seen` / `qr_success` kayıtlarıyla problemin hangi katmanda (görüntü, görev mantığı, haberleşme, uçuş) olduğunu ayırıp kök nedeni buluruz; havada önce `Pull-Up` ve `failsafe` ile emniyeti korur, hatalı paket cezasından kaçınırız; ardından sorunu `Bench` veya `SITL` ortamında yeniden üretip kodu/parametreyi düzeltir ve kademeli testle doğrulayıp sahaya alırız.

### 1.10. `Offline / Bench` Testi ve Kayıt/Emniyet/Test Terimleri Ne Demek?
* **Offline test:** Kayıtlı veya sentetik karelerle görüntü/QR algoritmasını bilgisayarda ölçmek.
* **Bench test:** Kamera, görev bilgisayarı ve otopilotu uçuş öncesi masada veya sahada yerde gerçek koşullarla test etmek.
* **`ROSBag` / `PX4 ULog`:** `ROS 2` mesaj kayıtları (`ROSBag`) ve `PX4` otopilot uçuş kayıtları (`PX4 ULog`).
* **`qr_seen` / `qr_success`:** QR kodun tespit edildiği (`seen`) ve şifresinin okunduğu (`success`) anların kanıt görselleri.
* **`Pull-Up` / `Failsafe` / Hatalı paket cezası:** Dalıştan güvenli çıkış (`Pull-Up`), bağlantı/sistem arızasında otopilot/kumanda emniyet koruması (`Failsafe` — `Loiter`, `RTL`, `RC Override`) ve şart/süre dışı pakette uygulanan ceza (`hatalı kamikaze cezası`).
* **`SITL` / Kademeli test:** Yazılım-içi simülasyon (`SITL`) ve riski adım adım azaltan sıralı test yaklaşımı (`Offline/Bench` $\rightarrow$ `SITL` $\rightarrow$ `HITL` $\rightarrow$ kademeli saha uçuşu).

### 1.11. Sistematik, Algoritma Gibi Baştan Sona Anlat
* **Özeti:** `>= 100 m` irtifaya tırmanış $\rightarrow$ sunucudan hedef konumunu alıp rüzgâr telafili düz yaklaşma koridoruna girme $\rightarrow$ `25°–35°` açıyla dalışa geçip tek kamerayla QR okuma $\rightarrow$ QR okunursa dalış bitiş zamanı ve şifreli metinle paketi dalış bitiminden en geç `2 saniye` içinde sunucuya yollayıp `Pull-Up` yapma (`±1 s` kontrol penceresinde Hedef Vuruş Alanı ve okunabilirlik hedefi), QR okunmazsa paket göndermeden alt emniyet irtifasında `Pull-Up` yapma $\rightarrow$ güvenli tırmanış/tur akışı ve otonom iniş ile görevi tamamlayıp `10 dakika` içinde değerlendirme videosunu teslim etme adımlarını sırasıyla işletiriz.

---

## 2. "Kamikazeyi Anlat" Dendiğinde İzlenecek Anlatım Yapısı

### 2.1. Giriş: Görevin Amacı ve Şartname Çerçevesi
* **Amaç:** Sabit kanatlı İHA'nın otonom uçuş akışı içinde, yerdeki `2 m x 2 m` QR kod hedefine kontrollü dalış yaparak şifreli metnini okuması, dalış bitiş zamanı ve şifreli metni içeren paketi dalış bitiminden en geç `2 saniye` sonrasına kadar yarışma sunucusuna göndermesi ve güvenli şekilde dalıştan ayrılıp (`Pull-Up`) otonom inişle görevi tamamlamasıdır.
* **Temel Şartname Sınırları:**
  * Dalış başlangıç irtifası kalkış pistine göreli **en az 100 m** olmalıdır.
  * QR kodun çevresinde düz uçuşta okumayı engellemek için **`45°` eğimli ve `3 m` yüksekliğinde** koruma plakaları bulunur; her turda QR kod yenilenir.
  * Kilitlenme (Dogfight) ve kamikaze görevlerinde **aynı optik kamera** kullanılır; kamikaze görevinde **Lidar/Radar gibi ek sensör kullanılmaz**.
  * Değerlendirmede **dalış bitiş zamanının 1 saniye öncesi ve 1 saniye sonrası** (`2 saniyelik` pencere) incelenir; bu aralıkta en az 1 karede QR sınırlarının tamamı Hedef Vuruş Alanı'nda ve en az 1 karede okunabilir olmalıdır.
  * Paket gönderip şartları sağlamamak **hatalı kamikaze cezasına**, alan boşaltma sonrası **10 dakika** içinde video teslim etmemek **alan işgal cezasına** yol açar; kaza-kırım yaşanırsa otonom iniş yapılamadığı için görev tamamlanmış sayılmaz.

### 2.2. Donanım ve Yazılım Mimarisi
* **Donanım:** Görev bilgisayarı (örneğin `Jetson`), uçuş kontrol kartı (`Pixhawk / Cube` üzerinde `PX4`), dalış açısına uyumlu sabit montajlı **tek optik kamera** (`720p @ 60 FPS`, yüksek `Shutter Speed` örn. `>= 1/1000 s`, sabit pozlama), haberleşme/telemetri hattı ve güvenlik pilotu için `RC` kumanda.
* **Yazılım ve Haberleşme:** Ubuntu Linux üzerinde `ROS 2` düğümleri (`qr_detector_pipeline`, `fsm_controller_node`, `telemetry_sender_node`), `px4_msgs` mesaj tipleri ve `Micro XRCE-DDS` (`MicroXRCEAgent` $\leftrightarrow$ `uxrce_dds_client`) köprüsü. Simülasyonda (`SITL`) çoğunlukla `UDP` üzerinden, sahada ise seri/USB hattı üzerinden bağlanır.
* **Görüntü Hattı:** Ağır derin öğrenme modelleri yerine hafif ve deterministik bir boru hattı (`Grayscale` $\rightarrow$ `Finder Pattern` ile `ROI` kırpma $\rightarrow$ keskinleştirme + `Otsu` eşikleme $\rightarrow$ öncelikli `PyZBar`, yedek `OpenCV` çözümleyici, gerekirse tam kare `Fallback`).

### 2.3. Sistematik Algoritma Akışı (Adım Adım ve Olasılıklarla)
1. **Tırmanış (`>= 100 m` İrtifa):** İHA otonom kalkıştan sonra **en az 100 m** (örneğin `110–120 m AGL`) başlangıç irtifasına çıkar. İrtifa doğrulanmadan dalış başlatılmaz.
2. **Hedef Konumu ve Yaklaşma Koridoru:** Yarışma sunucusundan gelen sabit hedef konumuna göre yaklaşma hattı kurulur. Sabit kanatlı İHA'nın dönüş yarıçapı ve rüzgâr sürüklenmesi (`airspeed – groundspeed` farkı) hesaba katılarak hedefin gerisinden düz yaklaşma koridoruna girilir. Konum gelmez veya koridora oturulamazsa keskin manevra yapılmayıp güvenli tur/iniş akışına dönülür.
3. **Kontrollü Dalış (`25°–35°` Bandı):** Şartnamede sabit açı yazmasa da `45° / 3 m` koruma plakalarının görüşünü kapatmayacak, dalış hızını ve `motion blur` riskini aşırı artırmayacak ve `Pull-Up` toparlanmasına pay bırakacak `25°–35°` (örneğin `30°`) mühendislik aralığıyla dalışa geçilir; gaz güvenli seviyeye çekilir. Kameradaki piksel sapmasıyla ($\Delta x, \Delta y$) yönelim ince ayarı yapılır.
4. **QR Okuma ve Dallanmalar:**
   * **QR okunduysa:** `qr_success_*.jpg` kaydedilir; **dalış bitiş zamanı** ve **QR içindeki şifreli metin** pakete eklenip **en geç 2 saniye** içinde sunucuya gönderilir (`2 saniyeyi` aşmayan kısa zaman aşımlı tekrar deneme yapılabilir, kayıtlar yerel diske alınır). Hemen ardından `Pull-Up` başlatılır.
   * **QR okunmazsa / bulunamazsa:** Yere inmek yerine alt emniyet irtifasında (`Safety Floor` / `Pull-Up Margin`) gecikmeden `Pull-Up` yapılır. Hatalı kamikaze cezası yememek için **paket gönderilmez**; `qr_seen` / loglarla neden okunamadığı incelenir, tur uygunsa rüzgâr/açı düzeltmesiyle yeni geçiş planlanır.
   * **Bağlantı/sistem aksarsa:** `Heartbeat` kesilirse `PX4` `Loiter`/`RTL` ile emniyete alır, güvenlik pilotu `RC Override` ile müdahale edebilir.
5. **Toparlanma (`Pull-Up`), Otonom İniş ve Video Teslimi:** Güvenli irtifaya çıkıldıktan sonra tur kurallarına göre otonom uçuş ve **otonom iniş** tamamlanır; alan boşaltma sonrası **10 dakika** içinde değerlendirme videosu teslim edilir.

### 2.4. Test, Hata Analizi ve Kapanış
* **Kademeli Doğrulama:** `Offline / Bench` testleri $\rightarrow$ `SITL` (`Gazebo` + `PX4` + `ROS 2`) $\rightarrow$ `HITL` (gerçek `Jetson` + `Pixhawk`) $\rightarrow$ kademeli saha uçuşu sırasıyla ilerlenir.
* **Problem Çözme:** Uçuş sonrası `ROSBag`, `PX4 ULog`, `qr_seen`/`qr_success` ve video kayıtlarıyla sorunun hangi katmanda olduğu ayrılır, `Bench`/`SITL`'de tekrar üretilip düzeltilir ve kademeli testle doğrulanır.

---

## 3. Konuşmada Kullanabileceğin Akıcı Özet Metin

> *"Kamikaze görevinde sabit kanatlı İHA'mız önce kalkış pistine göreli en az 100 metre irtifaya çıkıyor; ek Lidar veya Radar sensörü kullanmadan, kilitlenme kamerasını dalışa uygun açıyla kullanarak ilerliyoruz. Yarışma sunucusundan gelen hedef konumuna göre dönüş yarıçapı ve rüzgârı hesaba katarak düz yaklaşma koridoruna giriyor, ardından 45 derecelik ve 3 metrelik koruma plakalarının görüşünü engellemeyecek, hızı ve bulanıklığı aşırı artırmayacak şekilde belirlediğimiz 25–35 derecelik mühendislik aralığındaki açıyla dalışa geçiyoruz. Görev bilgisayarında ROS 2 düğümleri ve Micro XRCE-DDS üzerinden PX4 ile haberleşerek dalışta QR kodu tespit edip okuyoruz: QR okunursa dalış bitiş zamanı ve şifreli metinle paketi dalış bitiminden en geç 2 saniye içinde sunucuya gönderip Pull-Up yapıyoruz; okunmazsa veya bulunamazsa paket göndermeden alt emniyet irtifasında gecikmeden Pull-Up ile yukarı çıkıp hatalı paket cezasından kaçınıyor, rüzgâr ve açı düzeltmesiyle yeni geçiş değerlendiriyoruz. Güvenli çıkış sonrası otonom inişle görevi tamamlayıp 10 dakika içinde videoyu teslim ediyor; tüm süreci de Offline/Bench, SITL, HITL ve saha loglarıyla doğruluyoruz."*
# Sabit Kanatlı Kamikaze İHA — Teknik Mimari ve Görev Özeti

Bu doküman, TEKNOFEST Savaşan İHA / Kamikaze görevleri kapsamında sabit kanatlı İHA platformunun uçuş fazlarını, otonomi ve kontrol mimarisini, görüntü işleme hattını, emniyet kurallarını ve kayıt/sunucu akışını özetler.

---

## 1. Uçuş Fazları (FSM)

Görev akışı dört ana uçuş fazı üzerine kurgulanır:

1. **TAKEOFF_CLIMB:** Kalkış ve en az **100 metre** emniyet irtifasına tırmanış.
2. **APPROACH_TARGET:** Hedef konumuna göre dönüş yarıçapı ve rüzgar sapmasını hesaba katan koridor / dümdüz yaklaşma.
3. **KAMIKAZE_DIVE:** 45°'lik ve 3 metrelik koruma plakalarının görüşünü engellemeyecek, aynı zamanda hız ve hareket bulanıklığını aşırı artırmayacak şekilde **25°–35°** mühendislik açısıyla dalış.
4. **PULLUP_RECOVERY:** Dalış sonrası güvenli toparlanma ve çıkış (gerekirse yeniden irtifa kazanımı ve geçiş değerlendirmesi, ardından otonom iniş).

---

## 2. Donanım ve Yazılım Mimarisi

* **NVIDIA Jetson (Görev Bilgisayarı):** ROS 2 düğümleriyle yüksek seviyeli otonomi kararlarını, görüntü işleme hattını ve veri paketleme/kaydetme akışını yönetir.
* **Cube Orange (Uçuş Kontrolcüsü):** PX4 yazılımı üzerinde IMU (ivme ve dönüş hızı) verilerini işler ve PID kontrol döngüleriyle motor/kanatçık komutlarını üreterek uçağın fiziksel kararlılığını ve manevralarını sağlar.
* **Kamera Tercihi:** Hareket bulanıklığını azaltmak ve Jetson işleme yükünü dengelemek için **720p @ 60 FPS** tek optik kamera yaklaşımı öne çıkar.

---

## 3. Görüntü İşleme ve QR Okuma Hattı

* **YOLO Entegrasyonu:** Ağır derin öğrenme/ön işleme adımlarını yormadan, canlı video akışında QR kodunu doğrudan tespit edip koordinatlarına göre hedef bölgeyi kırpar.
* **OpenCV ve PyZBar:**
  * **OpenCV:** Görüntü işleme, boyutlandırma, renk uzayı dönüşümleri ve kırpılan bölgenin hazırlanması/netleştirilmesi için temel kütüphanedir.
  * **PyZBar:** Kırpılmış ve hazırlanmış görüntü üzerindeki QR kodunu tarayıp metin verisini çözen kütüphanedir (OpenCV tek başına QR/barkod metni çözmez; PyZBar bağımsız bir kütüphanedir ve OpenCV ile birlikte kullanılır).

---

## 4. Sunucu İletişimi, Emniyet ve Kayıt/Yedekleme

* **2 Saniye Kuralı:** QR okunduktan sonra dalış ve bitiş zamanı, şifreli metin ve ilgili veriler dalış bitiminden itibaren **en geç 2 saniye** içinde sunucuya iletilir (ROS 2 düğümleri, micro XRCE / MAVLink tabanlı yapı üzerinden aktarım).
* **Okunamama / Hatalı Paket Emniyeti:** QR okunamazsa veya paket/hedef sağlanamazsa **hatalı paket cezası almamak için paket gönderilmez**; alt emniyet sınırı aşılmadan pull-up ile güvenli çıkış yapılır ve rüzgar/açı düzeltmeleriyle geçiş değerlendirilir.
* **Log ve Kanıt Yedekleri:** Süreç boyunca offline bench, SITL, HITL ve saha testlerinden elde edilen veriler yedeklenir:
  * **ROSBag** kayıtları (Jetson / ROS 2)
  * **ULog** dosyaları (PX4)
  * Zaman ve konum etiketli görsel/video ve telemetri yedekleri
  * Görev tamamlama ve **10 dakika** içinde video teslim süreci
