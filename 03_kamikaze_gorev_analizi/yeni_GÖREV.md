# ASTRON Savaşan İHA — Otonom Kamikaze (Yerdeki QR Kod Okuma) Görevi Teknik Raporu

**Bölümler Arası Bağlantı Haritası:**
* **1. Yer Hedefi Algılama ve QR Okuma Hattı** $\rightarrow$ **2. Yaklaşma, Dalış ve Toparlanma (`Pull-Up`) Güdüm Stratejisi** *(Kameradan alınan piksel sapması ve QR okuma durumu; dalış açısı yönlendirmesini ve anında `Pull-Up` geçişini tetikler.)*
* **2. Yaklaşma, Dalış ve Toparlanma Güdüm Stratejisi** $\rightarrow$ **3. Güvenlik Zarfı, İrtifa Koruması ve Veri İletimi** *(Dalış manevraları alt güvenlik irtifası (`Safety Floor`), açı limitleri ve sunucu zaman damgalı veri paketi kurallarıyla sınırlandırılır.)*
* **3. Güvenlik Zarfı, İrtifa Koruması ve Veri İletimi** $\rightarrow$ **4. Simülasyon ve Kademeli Doğrulama Yönetimi** *(QR okuma hızı, dalış–toparlanma irtifa marjı ve telemetri paket aktarımı Bench, SITL, HITL ve Saha testleriyle adım adım doğrulanır.)*

---

## 1. Yer Hedefi Algılama ve QR Okuma Hattı

### Amaç
Sabit kanatlı İHA'nın dalış sırasında yerdeki hedef alanında bulunan **QR kodu** yüksek hız ve eğik görüş açısına rağmen milisaniyeler içinde tespit edip deşifre etmek ve kanıt görseliyle birlikte görev mantığına aktarmak.

### Kriterler
* Düşük ağırlık, maliyet ve güç tüketimi (**SWaP-C**)
* Yüksek kare hızı (**FPS**) ve düşük işlem gecikmesi (**latency**)
* Yüksek dalış hızında hareket bulanıklığına (**motion blur**) karşı direnç
* Değişen güneş ışığı, gölge ve zemin kontrastında kararlı çözümleme
* Görev bilgisayarında (Jetson) çalışan diğer süreçleri (güdüm/telemetri) boğmayan düşük CPU/GPU yükü

### Çözüm
**Sabit Açılı Optik Kamera + Çok Katmanlı Hibrit Görüntü İşleme Boru Hattı (`Finder Pattern ROI` + Lokal Keskinleştirme / `Otsu` Eşikleme + `PyZBar / OpenCV` Çözümleyici):** Ağır derin öğrenme modelleri veya mekanik gimbal yerine gövdeye sabitlenmiş yüksek FPS'li kamera ile yalnızca ilgi bölgesini (**ROI**) kırparak çözen hafif ve deterministik mimari.

### Alternatifler
* **Sadece Ham Tam Kare (Full-Frame) Standart QR Okuma:** 1280x720 çözünürlükteki her kareyi doğrudan taramak işlemciyi yorar (FPS düşer) ve uzak/eğik mesafedeki küçük QR kodları kontrast yetersizliği nedeniyle çözemez.
* **Yerdeki QR İçin Ağır Derin Öğrenme (YOLO) Kullanmak:** Basit geometrik köşe desenlerine (*Finder Pattern*) sahip statik bir QR kod için tüm karede ağır yapay zekâ koşturmak gereksiz GPU yükü ve gecikme yaratır.
* **2 Eksenli Mekanik Gimbal veya Çok Geniş Açılı (Balıkgözü) Lens:** Gimbal ağırlık ve titreşim riski ekler; balıkgözü lens ise dalış başlangıcında yerdeki QR kodu çok az piksele düşürerek okuma mesafesini kısaltır.

### Önerilen Yöntem Nasıl Çalışır?
Görüntü işleme düğümü (`qr_detector_pipeline`), kameradan gelen her kareyi dört aşamalı bir boru hattında (**pipeline**) işler:

1. **Ön İşleme ve Gri Tonlama (`Grayscale`):**
   * Burun altına dalış açısıyla uyumlu (~30° aşağı eğimli) sabitlenen yüksek enstantaneli (**Shutter Speed $\ge$ 1/1000 s**) kameradan gelen 720p @ 60 FPS görüntü tek kanallı gri tona çevrilerek bellek ve işlem yükü azaltılır.
2. **Finder Pattern ile İlgi Bölgesi (`ROI`) Kırpma:**
   * QR kodun üç köşesinde yer alan iç içe kare şeklindeki bulucu desenler (**Finder Pattern**) kontur hiyerarşisiyle tespit edilir. Tüm 920 bin pikseli işlemek yerine yalnızca QR kodun bulunduğu dar bölge kırpılarak işlem süresi **~35 ms'den ~5 ms'ye** düşürülür.
3. **Lokal İyileştirme ve Çift Motorlu Çözümleme (`Sharpening + Otsu + PyZBar/OpenCV`):**
   * Kırpılan küçük ROI bölgesi ölçeklenir; dalış kaynaklı hafif bulanıklığı gidermek için keskinleştirme (**Sharpening**) ve gölge/parlama farkını dengelemek için **Otsu adaptif eşikleme** uygulanır.
   * Netleştirilen siyah-beyaz matris öncelikli olarak **PyZBar**, yedek olarak **OpenCV QRCodeDetector** ile deşifre edilir.
4. **Yedek Tarama (`Fallback`), Merkez Sapması ve Kanıt Kaydı:**
   * Köşe desenleri yakalanamazsa görüntü ölçeklenerek tam kare hızlı tarama yapılır.
   * QR henüz okunamasa bile konumu tespit edildiği anda ekran merkezine göre piksel sapması ($\Delta x, \Delta y$) güdüm düğümüne beslenir; tespit anı `qr_seen_*.jpg`, okuma anı ise yeşil çerçeveli `qr_success_*.jpg` olarak kanıt kaydına alınır.

### Güçlü Yönler
* **Yüksek FPS ve Düşük İşlemci Yükü:** Tüm ekran yerine küçük ROI işlendiği için görev bilgisayarı (Jetson) ısınmadan yüksek kare hızında çalışır.
* **Erken Mesafeden Çözümleme:** Keskinleştirme ve Otsu eşikleme sayesinde uçak yere çok yaklaşmadan, daha yüksek ve güvenli irtifadayken QR kodu okuyup erken `Pull-Up` başlatabilir.
* **Tam İzlenebilirlik:** Hem tespit hem okuma anının görsel olarak kaydedilmesi, test ve yarışma hakem doğrulamasında kesin kanıt sunar.

### Zayıf Yönler ve Risk Yönetimi
* **Dalış Hızı Kaynaklı Hareket Bulanıklığı (`Motion Blur`):** Uçak dalışta aşırı hızlanırsa kareler çizgisel bulanıklaşabilir. *Çözüm:* Dalış fazında motor gazı (**Throttle**) minimum güvenli seviyeye çekilir ve yüksek kamera enstantane hızı kullanılır.
* **Güneş Parlaması ve Sert Gölge Geçişleri:** Öğle güneşinde beyaz zeminde parlama veya bulut gölgesi kontrastı bozabilir. *Çözüm:* Sabit pozlama (**Manual Exposure**) ayarı ve Otsu eşikleme ile aydınlanma değişimleri dengelenir.
* **45° Koruma Panelleri Nedeniyle Görüş Kapanması:** Hedef çevresindeki eğimli koruma panelleri çok sığ açıda QR'ı perdeleyebilir. *Çözüm:* Dalış açısı **25°–35°** bandında seçilerek kameranın hedefe dik/yarı-dik bakması sağlanır.

### Teknik Terim Açıklamaları (1. Bölüm)
* **SWaP-C (Size, Weight, Power, Cost):** Boyut, ağırlık, güç tüketimi ve maliyet dengesini ifade eden temel havacılık tasarım kriteridir.
* **Finder Pattern (Bulucu Desen):** QR kodun üç köşesinde bulunan ve tarayıcının kodun yerini, boyutunu ve eğimini hızlıca bulmasını sağlayan iç içe geçmiş kare işaretlerdir.
* **ROI (Region of Interest – İlgi Bölgesi):** Tüm kamera görüntüsü yerine yalnızca hedefin bulunduğu kırpılmış küçük alt bölgedir.
* **Otsu Eşikleme (Otsu Binarization):** Görüntüdeki ışık dağılımını otomatik analiz ederek gri tonlu görüntüyü en net siyah-beyaz eşik değerinden ayıran yöntemdir.
* **Motion Blur (Hareket Bulanıklığı):** Yüksek uçuş hızı veya titreşim nedeniyle tek karede oluşan yönlü görüntü kaymasıdır.
* **Shutter Speed (Deklanşör Hızı):** Kamera sensörünün ışık aldığı süredir; hızlandıkça (örneğin 1/1000 sn) hareket bulanıklığı azalır.
* **PyZBar / OpenCV QRCodeDetector:** Görüntü içerisindeki barkod ve QR kodları okuyup metne dönüştüren açık kaynaklı yazılım kütüphaneleridir.

$\rightarrow$ *Bağlantı: Görüntü hattından üretilen hedef merkez sapması ($\Delta x, \Delta y$) ve QR okuma tetiği, **2. Bölümdeki** 4 fazlı güdüm ve dalış mimarisine aktarılır.*

---

## 2. Yaklaşma, Dalış ve Toparlanma (`Pull-Up`) Güdüm Stratejisi

### Kriterler
* Sabit kanatlı İHA'nın minimum hız (**stall**) ve dönüş yarıçapı sınırlarına tam uyum
* Hedef koridoruna sapmasız hizalanma ve kontrollü dalış açısı
* Rüzgâr sürüklenmesine ve GPS sapmasına karşı görsel düzeltme
* Salınım (**oscillation**) yapmadan kararlı merkezleme
* Okuma anında veya alt sınırda gecikmesiz, yumuşak tırmanış (**Pull-Up**)

### Çözüm
**Otopilot (`PX4`) ile Uyumlu 4 Fazlı Durum Makinesi (`FSM`) + Dinamik Dalış Geometrisi + Sınırlı Görsel Güdüm (`Visual Servoing`):** Uzak fazda rüzgâr telafili düz yaklaşma koridoru kuran, dalışta kameradan gelen açısal hatayla burnu hedefe kilitleyen ve çift tetiklemeli `Pull-Up` ile uçağı güvenle çıkaran deterministik kontrol yapısı.

### Alternatifler
* **Sadece Sabit GPS Waypoint Görevi (`MissionItem`):** Önceden girilmiş koordinata kör uçuş yapar; ±2–3 m GPS sapması veya rüzgâr sürüklenmesi olduğunda QR kodu kadraj dışına kaçırır.
* **45° Üzeri Çok Dik Dalış Açısı:** Yerçekimi ivmesiyle hava hızını tehlikeli seviyeye çıkarır, bulanıklığı artırır ve yere yakınken burnu kaldırıp toparlanmak için gereken dikey mesafeyi aşırı büyütür.
* **20° Altı Çok Sığ Dalış Açısı:** Hedef etrafındaki 45° eğimli koruma panellerinin arkasındaki QR kodun görülmesini engeller ve perspektif bozulmasını artırır.
* **Alt Seviye Servo/Motor Kontrolünü Doğrudan Yazmak:** Pixhawk/Cube otopilotunun iç denge döngülerini devre dışı bırakmak uçuş kararsızlığı ve kırım riski doğurur.

### Önerilen Yöntem Nasıl Çalışır?
Görev bilgisayarı üzerindeki `fsm_controller_node` düğümü, otopilot ile `ROS 2 Offboard` üzerinden haberleşerek görevi dört katmanlı akışta yürütür:

1. **Faz 1 — Kalkış ve Görev İrtifasına Tırmanış (`TAKEOFF_CLIMB`):**
   * İHA güvenli tutunma hızının üzerinde tırmanarak görev başlangıç irtifasına (örneğin **85–100 m AGL**) ulaşır. Anlık sensör sıçramalarına aldanmamak için irtifa ve hız şartı ardışık döngülerde doğrulandıktan sonra yaklaşma fazına geçilir.
2. **Faz 2 — Rüzgâr Telafili Hizalanma Koridoru (`APPROACH_TARGET`):**
   * Sabit kanatlı İHA'nın dönüş yarıçapı (150–200 m) nedeniyle hedefe yakın keskin dönüş yapılmaz; hedefin **220–250 m** gerisinden rüzgâr doğrultusuna uygun düz bir yaklaşma koridoruna girilir.
   * Hava hızı (`airspeed`) ile yer hızı (`groundspeed`) farkından anlık rüzgâr vektörü hesaplanarak dalış başlangıç mesafesi dinamik belirlenir.
3. **Faz 3 — Kontrollü Dalış ve Görsel Güdüm (`KAMIKAZE_DIVE`):**
   * İHA **25°–35°** (ideal **30°**) dalış açısıyla alçalmaya başlar ve motor gazını düşük/güvenli seviyeye çeker.
   * Kameradan gelen piksel merkez sapmaları ($\Delta x, \Delta y$), kamera görüş açıları (`FOV`) üzerinden **Yaw ve Pitch açı hatalarına** dönüştürülür; sınırlı kazanç ve değişim hızı limiti (**Slew Rate Limiting**) ile uçak burnu salınım yapmadan QR merkezine yönlendirilir.
4. **Faz 4 — Çift Tetiklemeli Güvenli Tırmanış (`PULLUP_RECOVERY`):**
   * **QR kod başarıyla okunduğu anda** VEYA **irtifa güvenlik sınırına (`Safety Floor`) inildiğinde** (hangisi önce gerçekleşirse) dalış anında sonlandırılır; tam gaz ve kontrollü pozitif **Pitch** (+20°) komutuyla güvenli seyir irtifasına geri tırmanılır.

### Güçlü Yönler
* **Sabit Kanat Fiziğine Tam Uyum:** Dönüş yarıçapı, rüzgâr sürüklenmesi ve dalış hızı baştan hesaba katıldığı için hedefi pas geçme riski azalır.
* **Salınımsız Görsel Kilitlenme:** `Slew Limiting` ve açı sınırları sayesinde dalış sırasında uçak sağa-sola yalpalamadan kamerayı hedef üzerinde sabit tutar.
* **Otopilotla Çatışmasız Entegrasyon:** PX4'ün iç denge ve tutum kontrol döngüleri korunur; görev bilgisayarı yalnızca üst seviye yönelim/hız hedefleri üretir.

### Zayıf Yönler ve Risk Yönetimi
* **Atalet Kaynaklı İrtifa Sarkması (`Altitude Undershoot`):** `Pull-Up` komutu verildiği an sabit kanatlı uçak ataleti nedeniyle birkaç metre daha alçalmaya devam edebilir. *Çözüm:* Şartnamedeki gerçek alt limit (örneğin 20 m) yerine **25–30 m AGL** seviyesinde erken tetikleme payı (**Pull-Up Margin**) bırakılır.
* **Dalışta Kısa Süreli Görüntü Kaybı:** Titreşim veya güneş parlaması nedeniyle QR tek bir karede kaybolabilir. *Çözüm:* Tek karelik kopmalarda mevcut dalış açısı kısa süre korunur; asıl emniyet sınırı olan alt irtifa kontrolü kesintisiz devam eder.
* **Pitch–Gaz Etkileşimi:** Burnu aşağı eğmek uçağı hızlandırıp kontrol tepkisini sertleştirir. *Çözüm:* Dalışta gaz kısılır ve hava hızına göre kontrol kazançları sınırlanır.

### Teknik Terim Açıklamaları (2. Bölüm)
* **FSM (`Finite State Machine` – Durum Makinesi):** Görevin tanımlı aşamalara (`TAKEOFF_CLIMB`, `APPROACH_TARGET`, `KAMIKAZE_DIVE`, `PULLUP_RECOVERY`) ayrıldığı ve net koşullarla geçiş yaptığı kontrol yapısıdır.
* **Stall (Perdövites):** Hava hızı minimum tutunma sınırının altına düştüğünde kanatların kaldırma kuvvetini kaybetmesidir.
* **AGL (`Above Ground Level`):** Uçağın deniz seviyesine göre değil, doğrudan altındaki zemine göre yüksekliğidir.
* **Visual Servoing (Görsel Güdüm):** Kamera görüntüsündeki piksel sapmasını doğrudan uçağın yönelim (`Yaw`/`Pitch`) düzeltmesine dönüştüren kontrol yöntemidir.
* **Slew Rate Limiting (Değişim Hızı Sınırlama):** İki kontrol döngüsü arasında açı veya hız komutunun ani sıçrama yapmasını engelleyerek uçağı yumuşatan sınırlamadır.
* **Altitude Undershoot / Pull-Up Margin:** Dalıştan çıkış manevrası başlarken uçağın ataletiyle bir miktar daha alçalması (**Undershoot**) ve bunu telafi etmek için alt limitin birkaç metre yukarısında tırmanışı başlatma payıdır (**Pull-Up Margin**).

$\rightarrow$ *Bağlantı: Dalış ve toparlanma komutlarının donanımsal/yazılımsal emniyet sınırları içinde kalması ve sunucu bildirimi **3. Bölümde** tanımlanmıştır.*

---

## 3. Güvenlik Zarfı, İrtifa Koruması ve Veri İletimi

### Kriterler
* Sıfır yere çarpma ve minimum irtifa sınırı ihlali
* Görev bilgisayarı (Jetson) donması veya haberleşme kopmasına karşı donanımsal yedeklilik (**Failsafe**)
* Otopilot ile çatışmasız uçuş zarfı koruması
* Okunan QR verisinin zaman damgasıyla eksiksiz ve kayıpsız sunucuya iletilmesi

### Çözüm
**Otopilot-Merkezli Emniyet Zarfı (`Native Failsafe & Envelope Protection`) + Çift Tetiklemeli `Pull-Up` + Kuyruklu Zaman Damgalı Telemetri İstemcisi:** Kritik uçuş güvenliğini PX4'ün yerleşik korumalarına devreden, sunucu bildirimini ise onay (**ACK**) mekanizması ve yerel kanıt kaydıyla garanti altına alan üç katmanlı güvenlik mimarisi.

### Alternatifler
* **Tüm Emniyet Kontrollerini Görev Bilgisayarına Yazmak:** Jetson aşırı ısındığında veya ROS 2 düğümü çöktüğünde İHA tamamen korumasız kalır.
* **Sadece QR Okumaya Bağlı Çıkış Mantığı:** Eğer QR kod güneş parlaması veya hasar nedeniyle hiç okunamazsa uçak dalışa devam edip yere çarpabilir.
* **Tek Seferlik (Fire-and-Forget) Sunucu Gönderimi:** Geçici Wi-Fi/telemetri kopmasında paket düşerse QR okunmuş olsa dahi yarışma sunucusuna işlenmez ve görev puanı kaybolur.

### Önerilen Sistem Nasıl Çalışır?
Güvenlik ve veri bütünlüğü üç birbirini tamamlayan katman üzerinden işletilir:

1. **Alt Katman — Otopilot Yerleşik Koruması (`Native Failsafe & Envelope Protection`):**
   * PX4 üzerinde maksimum yatış (**Roll $\pm 35^\circ$**), maksimum dalış/tırmanış (**Pitch $-35^\circ / +25^\circ$**), minimum hava hızı (**Stall**) ve saha sınırı (**Hard-Geofence**) kilitleri aktif tutulur.
   * **Heartbeat (Kalp Atışı) Koruması:** Jetson ile otopilot arasındaki `Micro XRCE-DDS` akışı 1 saniyeden kısa sürede bile kesilirse PX4 otomatik olarak `Offboard` moddan çıkıp güvenli **Loiter** veya **RTL** moduna geçer.
   * **RC Override:** Yerdeki güvenlik pilotu tek anahtarla otonomiyi anında kesip manuel kontrolü devralabilir.
2. **Orta Katman — Çift Tetiklemeli İrtifa Koruması (`Dual-Trigger Pull-Up`):**
   * Barometrik ve/veya mesafe sensörü (Lidar/Rangefinder) verisi sürekli izlenir. QR okunmamış olsa bile erken emniyet eşiğine inildiği an dalış zorla kesilir ve pas geçilerek tırmanış başlatılır.
3. **Üst Katman — Zaman Damgalı Sunucu Bildirimi ve Yerel Yedekleme (`Telemetry Client`):**
   * Yarışma sunucusuyla saat senkronizasyonu (**NTP / GPS Zamanı**) sağlanır.
   * QR okunduğu an; **QR metni + okuma anındaki GPS konumu + sunucu senkronize zaman damgası** JSON paketi halinde gönderilir. Sunucudan onay (**ACK**) gelene kadar kuyruktan yeniden deneme yapılır ve aynı anda yerel diske log + `qr_success_*.jpg` kanıt dosyası yazılır.

### Güçlü Yönler
* **Yazılım Çökse Bile Tam Uçuş Güvenliği:** Görev bilgisayarı devre dışı kalsa dahi PX4 uçağı güvenli modda tutar; güvenlik pilotu her an devralabilir.
* **Sıfır Kırım ve İrtifa İhlali Riski:** Çift tetiklemeli `Pull-Up` ve erken irtifa marjı sayesinde hedef okunmasa bile alt sınırın altına inilmez.
* **Puan Kaybına Karşı Veri Garantisi:** Tekrar deneme kuyruğu ve yerel kanıt kaydı ağ gecikmelerinde veri kaybını önler.

### Zayıf Yönler ve Risk Yönetimi
* **Barometrik İrtifa Kayması (`Baro Drift`):** Uçuş boyunca basınç değişimi barometrik irtifada birkaç metrelik sapma yaratabilir. *Çözüm:* Kalkış noktası sıfırlaması (**Home Altitude Calibration**), GPS irtifa füzyonu ve alt sınır için ekstra güvenlik marjı uygulanır.
* **Ağ Gecikmesi ve Paket Çakışması:** Dalışın en hızlı anında telemetri hattı yoğunlaşabilir. *Çözüm:* Hafif **JSON** paketi kullanılır; ağır kanıt görselleri uçuş sırasında hattı tıkamadan yerel diske yazılır.

### Teknik Terim Açıklamaları (3. Bölüm)
* **Flight Envelope Protection (Uçuş Zarfı Koruması):** İHA'nın aerodinamik sınırlarını (aşırı yatış, aşırı dalış açısı, stall hızı) aşmasını engelleyen otopilot güvenlik kalkanıdır.
* **Micro XRCE-DDS:** Görev bilgisayarındaki ROS 2 düğümleri ile PX4 otopilotu arasında milisaniye seviyesinde düşük gecikmeli veri alışverişi sağlayan haberleşme köprüsüdür.
* **Heartbeat (Kalp Atışı):** Görev bilgisayarı ile otopilotun birbirine düzenli gönderdiği canlılık sinyalidir; kesilirse acil durum modu devreye girer.
* **Loiter / RTL / RC Override:** Acil durumda İHA'nın havada daire çizerek beklemesi (**Loiter**), kalkış noktasına dönmesi (**RTL**) veya güvenlik pilotunun kumandayla kontrolü almasıdır (**RC Override**).
* **NTP / GPS Zamanı ve ACK:** Görev bilgisayarı saatini sunucu saatiyle milisaniye hassasiyetinde eşitleyen zaman protokolü (**NTP**) ve gönderilen verinin sunucuya ulaştığını doğrulayan onay mesajıdır (**ACK**).

$\rightarrow$ *Bağlantı: Tüm bu algılama, dalış-toparlanma ve güvenlik katmanlarının sahaya çıkmadan önce doğrulanma planı **4. Bölümde** yer almaktadır.*

---

## 4. Simülasyon ve Kademeli Doğrulama Yönetimi

### Kriterler
* Sıfır donanım kırım riski
* Gerçek sabit kanat uçuş fiziğine ve kamera/telemetri gecikmelerine yakınlık (**Sim-to-Real** tutarlılığı)
* Ölçülebilir ve tekrarlanabilir sayısal test metrikleri
* Parametrelerin (`kamikaze_config.yaml`) kod değiştirmeden hızlı kalibrasyonu

### Çözüm
**Dört Aşamalı Kademeli Doğrulama (`Offline Bench` $\rightarrow$ `SITL` $\rightarrow$ `HITL` $\rightarrow$ `Kademeli Saha Uçuşu`):** Önce görüntü işleme hattını, ardından Gazebo + PX4 + ROS 2 simülasyonunu, sonrasında gerçek Jetson + Pixhawk donanım döngüsünü ve en son güvenli irtifada gerçek saha uçuşunu doğrulayan sistemli test süreci.

### Önerilen Sistem Nasıl Çalışır?
1. **Aşama 1 — Görüntü İşleme ve QR Doğrulama (`Offline / Bench Test`):**
   * Farklı mesafe, eğim (25°–35°), ışık/gölge ve yapay hareket bulanıklığı içeren test görüntüleri ile *Finder Pattern ROI + Keskinleştirme/Otsu + PyZBar/OpenCV* hattının okuma süresi (ms) ve başarı oranı ölçülür; `qr_seen` / `qr_success` kayıtları doğrulanır.
2. **Aşama 2 — Yazılım-İçi Simülasyon (`SITL: Gazebo + PX4 + ROS 2 Humble`):**
   * Sabit kanatlı uçak modeli üzerinde 4 fazlı durum makinesi (`1_TAKEOFF_CLIMB` $\rightarrow$ `2_APPROACH_TARGET` $\rightarrow$ `3_KAMIKAZE_DIVE` $\rightarrow$ `4_PULLUP_RECOVERY`) rüzgârlı ve rüzgârsız senaryolarda koşturulur.
   * Dalış açısı, görsel merkezleme kazançları (`Slew Limit`) ve `Pull-Up` irtifa marjı bu ortamda kalibre edilir.
3. **Aşama 3 — Donanım Döngülü Test (`HITL: Gerçek Jetson + Pixhawk`):**
   * Simülasyon ortamı sanal sensör ve kamera akışı üretirken; görev ve QR algoritmaları gerçek **Jetson**, uçuş kontrolü ise gerçek **Pixhawk** üzerinde çalıştırılır.
   * Gerçek FPS, uçtan uca gecikme, işlemci sıcaklığı ve `Heartbeat` kopması durumunda PX4'ün `Loiter/RTL` geçiş tepkisi doğrulanır.
4. **Aşama 4 — Kademeli Saha Uçuşu ve Log Analizi:**
   * Sırasıyla: *Manuel uçuş ve kamera kaydı $\rightarrow$ Yüksek irtifada (örneğin 50 m sanal tabanla) güvenli dalış ve `Pull-Up` provası $\rightarrow$ Tam şartname irtifasında gerçek QR okuma ve sunucu bildirimi uçuşu*.
   * Her uçuşta **ROSBag** ve **PX4 ULog** kayıtları incelenerek dalış açısı, minimum çökme irtifası ve okuma mesafesi raporlanır.

### Güçlü Yönler
* **Sıfır Kırım Riski ile Kalibrasyon:** `Pull-Up` marjı ve dalış açıları gerçek uçağı riske atmadan simülasyonda optimize edilir.
* **Hata Kaynağının Net Ayrışması:** Bir aksaklık olduğunda bunun QR algoritmasından mı, `ros_gz_bridge` / `MicroXRCEAgent` köprüsünden mi yoksa uçuş parametrelerinden mi kaynaklandığı izole olarak görülür.

### Zayıf Yönler ve Risk Yönetimi
* **Simülasyon ile Gerçek Saha Farkı (`Sim-to-Real Gap`):** Simülasyondaki ışık ve rüzgâr davranışı gerçek sahadan farklı olabilir. *Çözüm:* Gerçek kamera ile yerde farklı güneş açılarında alınan görüntülerle `Bench Test` yapılır ve ilk uçuşlarda yüksek sanal `Safety Floor` kullanılır.

### Teknik Terim Açıklamaları (4. Bölüm)
* **SITL (`Software-In-The-Loop`):** Uçuş kontrolcüsü ve otonom görev düğümlerinin fiziksel donanım olmadan tamamen bilgisayar simülasyonunda test edilmesidir.
* **HITL (`Hardware-In-The-Loop`):** Gerçek Jetson ve Pixhawk donanımlarının, simülatörden gelen sanal uçuş ortamıyla birlikte gerçek zamanlı çalıştırıldığı test aşamasıdır.
* **ROSBag / PX4 ULog:** Uçuş ve simülasyon sırasında geçen tüm ROS 2 mesajlarının (`ROSBag`) ve otopilot sensör/mod kayıtlarının (`ULog`) sonradan analiz edilmek üzere saklandığı kayıt dosyalarıdır.
* **Sim-to-Real Gap:** Simülasyon ortamındaki ideal koşullar (ışık, titreşim, rüzgâr) ile gerçek saha uçuşu arasındaki fiziksel farktır.
