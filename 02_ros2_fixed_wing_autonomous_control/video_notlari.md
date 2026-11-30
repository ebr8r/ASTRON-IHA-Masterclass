# İHA Masterclass — İleri Görev Planlama, Sensörler ve Görüntü İşleme Notları

Bu klasör, İHA Masterclass eğitim serisinin 15. bölümünden itibaren ele alınan otonom görev planlama (Mission Plan), sabit kanat uçuş kısıtları, kamera/sensör entegrasyonu ve görüntü işleme konularının **ASTRON Savaşan İHA (Sabit Kanat)** projesine uyarlanmış teknik notlarını içerir.

---

## Bölüm 15: Havada "8" Çizme Görevi (Döner Kanat vs. Sabit Kanat)

Bu bölümde **MAVSDK Mission Plan** kullanılarak hem döner kanat hem de sabit kanat İHA'lara ara noktalar (`MissionItem`) üzerinden havada "8" rotası çizdirilmiş ve iki hava aracının fiziksel manevra farkları incelenmiştir.

### Temel Teknik Kavramlar
* **`MissionItem` & `is_fly_through`:** Ara noktalara (waypoint) gelindiğinde İHA'nın havada duraksamadan akıcı biçimde bir sonraki hedef noktaya devam etmesini sağlayan parametre.
* **`acceptance_radius` (Kabul Yarıçapı):** İHA'nın bir hedef noktaya kaç metre yaklaştığında *"bu noktayı tamamladım, sıradaki noktaya geçeyim"* diyeceğini belirleyen eşik mesafe.
  * Döner kanatta `5 m` yeterli olurken, sabit kanatta yüksek seyir hızı nedeniyle daha büyük tutulmalıdır; aksi halde uçak noktayı geçip keskin dönüş yapmaya çalışırken rotadan sapar.
* **`step_angle` (Adım Açısı):** 360 derecelik dairesel yörüngenin kaç derecelik dilimlerle ara noktalara bölüneceği (örneğin `15°` adım açısı = 24 ara nokta).
* **`Loiter Landing` (Dairesel Süzülüşlü İniş):** Sabit kanatlı İHA'nın pisti kaçırmadan güvenli irtifa kaybedebilmesi için iniş öncesi kullandığı sarmal yaklaşma kalıbı.

### Döner Kanat ve Sabit Kanat Karşılaştırması

| Parametre | Döner Kanat (Multirotor) | Sabit Kanat (Fixed-Wing) |
| :--- | :--- | :--- |
| **Dönüş Yarıçapı (`Radius`)** | `20 m – 40 m` yeterlidir | Minimum `150 m – 200 m` gerekir |
| **Minimum Hız / Stall** | Havada sabit durabilir (`0 m/s`) | Stall (tutunma kaybı) hızının altına inemez |
| **Manevra Keskinliği** | Olduğu yerde yön değiştirebilir | Geniş yay çizerek dönmek zorundadır |
| **Kabul Yarıçapı (`Acceptance Radius`)** | Küçük (`~5 m`) | Büyük tutulmalıdır (erken dönüş başlatmak için) |

### ASTRON Kamikaze Görevi İçin Çıkarımlar
1. **Hizalanma Koridoru Şartı:** Sabit kanatlı İHA `200 m` yarıçapta bile keskin köşeleri kaçırdığı için, Kamikaze dalışı öncesinde yerdeki QR hedefini kamerada ortalayabilmek adına **en az 150–200 metre uzaktan düz bir yaklaşma koridoruna** girmelidir.
2. **İrtifa ve Kaçırma Riski:** İniş/dalış noktasında irtifa yüksek kalırsa (`6.4 m` örneğindeki gibi) uçak hedefi pas geçip yeniden tur atmak zorunda kalır; dalış açısı ve başlangıç mesafesi uçağın süzülüş hızına göre hesaplanmalıdır.
3. **Neden ROS 2 Offboard Seçildi?** Sabit `MissionItem` listesi yalnızca önceden girilen GPS noktalarını takip eder; anlık kamera görüntüsüyle hedef takibi ve dalış düzeltmesi için **ROS 2 Offboard** mimarisi gereklidir.
---

## Bölüm 16: ROS 2 – PX4 İletişimi, Donanım Bağlantısı ve Gazebo Kamera Köprüsü (`ros_gz_bridge`)

Bu bölümde PX4 ile ROS 2 arasındaki topic haberleşmesi, simülasyondan gerçek görev bilgisayarına geçiş farkları ve İHA üzerindeki kameradan gelen görüntünün ROS 2 ortamına aktarılması incelenmiştir.

### Temel Teknik Kavramlar
* **`conda deactivate` Zorunluluğu:** Python paket yöneticisi (`Conda` / `Miniconda`) aktifken ROS 2 derleme (`colcon build`) ve çalışma ortamı kütüphaneleri çakışabilir; ROS 2 komutları öncesinde Conda ortamının kapatılması gerekir.
* **Simülasyon (`UDP`) vs. Gerçek Uçuş (`Serial / TTY`) Bağlantısı:**
  * **Simülasyonda (SITL):** `MicroXRCEAgent udp4 -p 8888` komutu ile sanal ağ portu üzerinden haberleşilir.
  * **Gerçek Uçakta (Raspberry Pi / Jetson):** Uçuş kontrol kartı ile görev bilgisayarı arasındaki fiziksel USB/UART kablosu üzerinden `MicroXRCEAgent serial --dev /dev/ttyUSB0 -b 921600` (veya ilgili TTY portu) ile bağlanılır.
* **PX4 Topic Yönleri (`/fmu/in/` ve `/fmu/out/`):**
  * `/fmu/out/...`: İHA'dan gelen canlı sensör ve durum verileri (`vehicle_local_position`, `vehicle_global_position`, `vehicle_status`).
  * `/fmu/in/...`: Görev bilgisayarından İHA'ya gönderilen kontrol komutları (`trajectory_setpoint`, `vehicle_command`).
* **`ros_gz_bridge` (Gazebo – ROS 2 Görüntü Köprüsü):** `MicroXRCEAgent` yalnızca uçuş telemetrisini taşır; Gazebo içindeki kamera sensörü verisini ROS 2'ye aktarmak için `ros_gz_bridge` (`parameter_bridge`) kullanılır ve karmaşık Gazebo topic ismi sade bir ROS 2 topic adına (`/camera_image`) eşlenir (`remap`).
* **`rqt_image_view`:** ROS 2 topic üzerinden akan kamera görüntüsünü OpenCV/YOLO kodu yazmadan önce anlık doğrulamak için kullanılan görselleştirme aracı.

### ASTRON Kamikaze Görevi İçin Çıkarımlar
1. **Kamikaze Görsel Hattının Kurulması:** Sabit kanatlı modelimize (`gz_rc_cessna` veya `advanced_plane`) eklenen burun/alt FPV kamerasının görüntüsü `ros_gz_bridge` üzerinden ROS 2 topic'ine aktarılacak; ardından OpenCV (`cv_bridge`) ve QR tespit düğümü bu topic'e abone olarak hedef merkezleme (`error_x`, `error_y`) hesaplayacaktır.
2. **Gerçek Uçak Mimarisine Hazırlık:** Simülasyonda yazdığımız ROS 2 düğümleri (`offboard_ctrl` ve görüntü işleme düğümleri) kod değişikliği gerektirmeden, gerçek uçakta yalnızca `MicroXRCEAgent` bağlantısı `UDP`'den `Serial` porta çevrilerek Raspberry Pi / Jetson üzerinde çalıştırılabilir.
3. **Otomasyon (`startup_simulation.sh`):** Çok sayıda terminalde ayrı ayrı `source`, `MicroXRCEAgent`, `ros_gz_bridge` ve simülasyon başlatma zahmetini ortadan kaldırmak için tek komutluk Bash başlatma betiği oluşturulmalıdır.
---

## Bölüm 17: Çoklu İHA Simülasyonu (Multi-Vehicle) ve Otomatik Başlatma Betiği (`startup_simulation.sh`)

Bu bölümde Gazebo ve PX4 ortamına birden fazla sabit kanatlı İHA'nın (`ID` atayarak) nasıl yerleştirileceği, çoklu araç ortamında ROS 2 topic isimlerinin nasıl ayrıştığı ve tüm sistemi tek komutla ayağa kaldıran Bash betiği (`startup_simulation.sh`) incelenmiştir.

### Temel Teknik Kavramlar
* **Çoklu İHA Başlatma Parametreleri (`PX4_SYS_AUTOSTART` & `GZ_SIM_RESOURCE_PATH` / `PX4_GZ_MODEL_POSE`):**
  * **1. İHA (Ana Simülasyon):** Gazebo dünyasını başlatır (`PX4_SYS_AUTOSTART=4008` sabit kanat / `advanced_plane`, döner kanat için `4001`).
  * **2. ve Sonraki İHA'lar (`PX4_GZ_STANDALONE=1` ve `-i 2`):** Mevcut açık olan Gazebo dünyasına bağlanarak ikinci uçağı belirtilen koordinat ve bakış açısına (`x, y, z, roll, pitch, yaw`) yerleştirir.
* **Çoklu Araçta Topic İsimlendirme (`Namespace` Ayrımı):**
  * Tek İHA varken topic'ler `/fmu/out/...` ve `/fmu/in/...` olarak yayınlanır.
  * Birden fazla İHA eklendiğinde verilerin karışmaması için PX4 otomatik olarak araç ID'sine göre önek ekler: **`/px4_1/fmu/out/...`** (1. İHA) ve **`/px4_2/fmu/out/...`** (2. İHA).
  * Aynı şekilde kamera verisi de bant genişliğini (bandwidth) tüketmemek adına yalnızca ilgili aracın model ID'si (`0`, `1` vb.) seçilerek `ros_gz_bridge` üzerinden ROS 2'ye aktarılır.
* **Tek Tıkla Başlatma Betiği (`startup_simulation.sh` ve `chmod +x`):**
  * Simülasyon, 2. İHA, `ros_gz_bridge` (kamera), `MicroXRCEAgent` ve `QGroundControl` bileşenlerini ayrı ayrı terminallerde elle başlatmak yerine hepsini sırayla açan bir Bash script (`.sh`) kullanılır.
  * Linux'ta betiğin çalıştırılabilir olması için **`chmod +x startup_simulation.sh`** komutu ile çalıştırma izni verilmesi zorunludur.

### ASTRON Kamikaze ve Savaşan İHA Görevi İçin Çıkarımlar
1. **Gerçekçi Yarışma Ortamı Testi:** TEKNOFEST Savaşan İHA sahasında gökyüzünde aynı anda rakip İHA'lar bulunur. `-i 1`, `-i 2` mimarisiyle Gazebo'ya hem kendi Kamikaze uçağımızı hem de havadaki hedef/rakip uçakları koyarak çakışma ve hedef ayrımı testleri yapabiliriz.
2. **ROS 2 Düğümlerinde Namespace Uyumu:** Tek İHA'dan çoklu İHA testine geçildiğinde `offboard_control_node` ve `telemetry_subscriber_node` içindeki topic isimlerinin `/px4_1/fmu/...` yapısına uyarlanması gerekir.
3. **Kaptan Sunumu İçin Tek Komutluk Demo:** Kaptanımıza Kamikaze simülasyonunu sunarken 5 farklı terminal açıp komut yazmak yerine hazırlayacağımız `astron_kamikaze_start.sh` betiği ile tüm sistemi tek komutla ayağa kaldırabiliriz.
---

## Bölüm 18: ROS 2 ile Canlı Telemetri Okuma, Yönelim (`Attitude`) Analizi ve Savaşan İHA Kullanım Senaryoları

Bu bölümde ROS 2 düğümleri (`Node` / `Subscriber` mimarisi) üzerinden PX4 telemetri topic'lerine abone olunarak anlık konum, hız ve yönelim verilerinin okunması ile bu verilerin TEKNOFEST Savaşan İHA Kamikaze ve gerçek saha operasyonlarındaki kullanımı incelenmiştir.

### Temel Teknik Kavramlar
* **Temel Telemetri Topic'leri (`/px4_1/fmu/out/...` veya `/fmu/out/...`):**
  * **`vehicle_local_position`:** Kalkış noktasına göre yerel $X, Y, Z$ konumu (NED koordinatı) ve eksenel hız bileşenleri ($V_x, V_y, V_z$).
  * **`vehicle_global_position`:** Küresel GPS koordinatları (`Latitude`, `Longitude`, `Altitude`).
  * **`vehicle_attitude`:** İHA'nın üç eksendeki anlık yönelim açıları:
    * **`Roll` (Yatış):** Kanatların sağa/sola yatma açısı (dönüş manevraları için).
    * **`Pitch` (Yunuslama):** Burnun aşağı/yukarı eğim açısı (**Kamikaze dalışı ve toparlanma için en kritik parametre**).
    * **`Yaw` (Sapma):** Burnun pusula yönü (hedefe hizalanma için).
  * **`vehicle_status`:** Motor kilit durumu (`ARMED` / `DISARMED`) ve aktif uçuş modu (`OFFBOARD` vb.).
* **Neden MAVLink Yerine ROS 2 Görev Bilgisayarı?** Hızlı uçan sabit kanatlı İHA'larda (`25–30 m/s`) anlık görüntü işleme sonuçlarına göre saniyede onlarca kez yönelim ve hız düzeltmesi göndermek yer istasyonu gecikmesiyle yapılamaz; tüm karar döngüsü uçak üzerindeki görev bilgisayarında ROS 2 üzerinden koşmalıdır.

### ASTRON Kamikaze ve Savaşan İHA Görevi İçin Çıkarımlar
1. **Kamikaze Dalış Açısı (`Pitch`) Kontrolü:** Yerdeki QR hedefe dalış yaparken uçağın burun eğiminin (`Pitch`) kontrollü biçimde **`25° – 45°`** aralığına indirilmesi, QR kod okunduktan sonra ise pozitif `Pitch` komutuyla güvenli irtifada yeniden tırmanışa (**Pull-up**) geçilmesi gerekir.
2. **Hız Yönetimi ($V_x, V_y, V_z$):** Dalış esnasında yerçekimi etkisiyle hız aşırı artarsa kamerada görüntü bulanıklaşır (motion blur) ve QR okunamaz; bu nedenle dalış fazında $V_z$ alçalma hızı ile gaz (throttle) dengesi telemetriden anlık izlenmelidir.
3. **GPS Kaybı / Elektronik Harp Güvenliği (Dead Reckoning):** Savaşan İHA ortamında GPS sinyali kesilse dahi son bilinen konum, hız vektörü ($V_x, V_y, V_z$) ve `Attitude` (`Roll, Pitch, Yaw`) verilerinin loglanması sayesinde İHA tahmini konum hesaplayarak güvenli dönüş manevrası başlatabilir.
---

## Bölüm 19: OpenCV ile ArUco/QR Tespiti, Kamera Kalibrasyonu ve Görsel Güdüm (Visual Servoing)

Bu bölümde Gazebo dünyasına (`default.sdf`) gerçek ölçekli (`0.5 m x 0.5 m`) bir ArUco/QR hedef yerleştirilmesi, OpenCV kullanılarak kamera görüntüsünden hedefe olan 3 boyutlu mesafenin ($X, Y, Z$) hesaplanması ve oransal kontrolcü (`P-Controller`) ile otonom hedef merkezleme mantığı incelenmiştir.

### Temel Teknik Kavramlar
* **Gazebo Ortamına Hedef Yerleştirme (`default.sdf`):** Yarışma alanındaki yer hedefini simüle etmek için `PX4-Autopilot/Tools/simulation/gz/models` altındaki ArUco/QR modeli `default.sdf` dünya dosyasına `<include>` etiketi ve `<pose>x y z roll pitch yaw</pose>` koordinatlarıyla eklenir.
* **Kamera Kalibrasyonu ve `Camera Matrix` (`/camera_info`):**
  * Kameranın piksel cinsinden gördüğü QR kod boyutunu gerçek dünya metresine ($X, Y, Z$) dönüştürebilmek için lens odak uzaklığı ve optik merkez değerlerini içeren **Kalibrasyon Matrisi (`Camera Matrix`)** kullanılır.
  * Gerçek kamerada satranç tahtası (chessboard) kalibrasyonu ile elde edilen bu matris, Gazebo simülasyonunda doğrudan **`gz topic -e -t /camera_info`** çıktısındaki `projection` / `K` matrisinden alınır.
* **Fiziksel Boyut Tabanlı Mesafe Tahmini (`Marker Size` & `cv2.aruco`):**
  * Hedefin gerçek fiziksel kenar uzunluğu (örneğin `0.5 m` veya TEKNOFEST QR hedef boyutu) ve sözlük tipi (`DICT_4X4_50`) koda girildiğinde, OpenCV `estimatePoseSingleMarkers` / `solvePnP` fonksiyonlarıyla İHA'nın hedefe olan yatay ($X, Y$) ve dikey ($Z$) uzaklığı metre cinsinden hesaplanır.
* **Oransal Kontrol (`P-Controller`) ve Hız Sınırlama:**
  * Kameradan okunan merkezleme hatası (`error_x`, `error_y`) bir `Kp` kazanç katsayısıyla çarpılarak kontrol komutuna dönüştürülür; hedefe yaklaştıkça düzeltme hızı küçülür.
  * `Kp` katsayısı yüksek tutulursa uçak ani/sert salınımlar yapar; düşürüldüğünde ve maksimum hız limiti sınırlandığında çok daha kararlı yaklaşma sağlanır.
* **Koordinat Dönüşümü ve Kamera Açısı Telafisi:**
  * Gövdeye sabit (gimbalsız) kameralarda İHA'nın `Roll` ve `Pitch` yatış açıları hedefin görüntüdeki yerini kaydırır; doğru hedef konumu için telemetriden gelen `Attitude` açılarıyla geometrik düzeltme yapılmalıdır.
  * Ayrıca global (NED) ve gövde (Body) eksenlerinin karışmaması için `Yaw` (bakış yönü) hizalaması kontrol edilmelidir.

### ASTRON Kamikaze Görevi İçin Çıkarımlar
1. **İki Aşamalı Kamikaze Yaklaşma Mimarisi (GPS + Görsel Güdüm):**
   * Videoda vurgulandığı üzere uzak mesafeden kamera henüz QR kodu seçemez. Bu nedenle Kamikaze görevi iki aşamalı kurgulanmalıdır:
     * **1. Aşama (Kaba Yaklaşma):** Sunucudan gelen hedef GPS koordinatına Offboard rota ile yaklaşılır ve uygun dalış irtifasına/koridoruna girilir.
     * **2. Aşama (İnce Görsel Güdüm):** Kamera QR hedefi yakaladığı anda (`Corners/ID` tespit edildiğinde) kontrol **OpenCV P-Kontrolcü** döngüsüne devredilir ve burun yönelimi QR merkezine kilitlenir.
2. **Sabit Kanat Kamera Montaj Açısı:** Döner kanatta kamera yere `90°` dik bakarken, sabit kanatlı uçağımız `25°–45°` açıyla dalış yapacağı için burun kamerasının gövdeye göre aşağı eğim açısı (`pitch mount offset`) hesaplamaya dahil edilmelidir.
3. **Gazebo Simülasyon Ortamımızda QR Testi:** `default.sdf` içine yerleştireceğimiz QR/ArUco hedefi ile kendi `gz_rc_cessna` (veya `advanced_plane`) modelimiz üzerinde dalış + QR okuma senaryosunu birebir test edebiliriz.
---

## Bölüm 20: Bilgisayarlı Görü (Computer Vision) Temelleri, OpenCV ve Derin Öğrenme (CNN / YOLO)

Bu bölümde görüntü işlemenin temel yapı taşları (piksel matrisleri, RGB/HSV renk uzayları, çözünürlük), OpenCV görüntü manipülasyonları, klasik Makine Öğrenmesi ile Derin Öğrenme (CNN) farkları ve gerçek zamanlı nesne tespiti modelleri (YOLO) incelenmiştir.

### Temel Teknik Kavramlar
* **Görüntü Matrisi, Piksel ve Renk Uzayları (`RGB` / `HSV`):**
  * Dijital görüntüler, her hücresi `0–255` aralığında yoğunluk değeri alan 3 boyutlu (`Yükseklik x Genişlik x 3 Kanal`) matrislerden oluşur.
  * **RGB** temel renk kanallarını tutarken, değişken dış ortam ışığında renk tabanlı hedef/işaret ayrımı için **HSV** (*Hue, Saturation, Value*) renk uzayı tercih edilir.
* **Çözünürlük ve Gerçek Zamanlı Gecikme (FPS) Dengesi:** Yüksek çözünürlük (`600x600+`) uzak mesafedeki küçük hedeflerin tespit doğruluğunu artırır; ancak piksel sayısı arttıkça işlem yükü büyür ve uçuş bilgisayarı üzerindeki çıkarım (inference) süresi uzar.
* **OpenCV (`cv2`):** Görüntü ön işleme, renk filtreleme, geometrik dönüşümler ve tespit edilen hedeflerin etrafına sınırlayıcı kutu (`Bounding Box` / annotation) çizimi için kullanılan temel görüntü işleme kütüphanesi.
* **Makine Öğrenmesi (ML) vs. Derin Öğrenme (`CNN` / `YOLO`):**
  * Klasik ML tablosal verilerde (`feature engineering` ile) yüksek verim sağlarken, milyonlarca piksel içeren ham kamera görüntülerinde evrişimli sinir ağları (**CNN** — *Convolutional Neural Networks*) otomatik öznitelik çıkarımı (`downsampling` / katmanlı filtreleme) yaparak nesne sınıflandırma ve konumlandırma gerçekleştirir.
* **Model Eğitim Döngüsü ve Parametre Sayısı:**
  * Etiketlenmiş veri seti (`Ground Truth` bounding box'lar) üzerinden **Forward Propagation** (tahmin), **Loss Function** (sınıf + konum hatası hesabı) ve **Backpropagation** (ağırlık güncelleme) adımlarıyla model eğitilir.
  * Modeldeki **parametre sayısı** (milyon cinsinden ağırlıklar) arttıkça karmaşık hedefleri tanıma başarısı yükselir; ancak gerçek zamanlı İHA uçuşunda FPS düşmemesi için hafif/optimize mimariler (`YOLOv8n` / `YOLOv8s` gibi) seçilir.

### ASTRON Kamikaze ve Savaşan İHA Görevi İçin Çıkarımlar
1. **Hafif Model ve Yüksek FPS Zorunluluğu:** Sabit kanatlı İHA `25–30 m/s` hızla dalış yaparken görüntü işleme düğümünün milisaniyeler içinde (`30+ FPS`) yanıt vermesi gerekir; bu nedenle görev bilgisayarında düşük parametreli hafif modeller (`YOLO Nano/Small`) veya doğrudan klasik OpenCV/QR çözücüleri tercih edilmelidir.
2. **Dış Ortam Işık ve Gölge Dayanıklılığı:** Yarışma sahasındaki güneş parlaması ve gölgelerden etkilenmemek için ham `RGB` görüntüsüne doğrudan güvenmek yerine `HSV` uzayı veya kontrast/parlaklık normalizasyonu uygulanmalıdır.
3. **Çift Görevli Görüntü İşleme Hattı:** Savaşan İHA'da **havadaki rakip İHA kilitlenmesi** için YOLO tabanlı derin öğrenme modeli, **yerdeki Kamikaze QR hedefi** için ise yüksek hızlı OpenCV/QR/ArUco algılama hattı birlikte kurgulanabilir.
---

## Bölüm 21: Bilgisayarlı Görü Mimari Karşılaştırması ve İHA İçin Model Seçimi (YOLO, RT-DETR, Segmentation)

Bu bölümde derin öğrenme tabanlı görüntü işleme mimarileri (Two-Stage, Single-Stage, Transformer ve Hibrit), görev türleri (Box Detection, Segmentation, Keypoint) ile gerçek zamanlı İHA operasyonları için hız–doğruluk (`FPS` vs. `mAP`) optimizasyonu incelenmiştir.

### Temel Teknik Kavramlar
* **Derin Öğrenme Mimari Türleri:**
  * **İki Aşamalı (`Two-Stage` — R-CNN, Faster R-CNN, Mask R-CNN):** Önce aday bölgeleri önerir, ardından sınıflandırır. Doğruluğu çok yüksektir ancak gecikmesi fazla olduğu için yüksek hızlı İHA uçuşlarında tercih edilmez.
  * **Tek Aşamalı (`Single-Stage` — YOLOv8, YOLOv11, SSD):** Görüntüyü tek geçişte ızgaralara (grid) bölerek anında sınıf ve konum tahmini üretir; yüksek FPS ve düşük gecikme sunduğu için gerçek zamanlı İHA sistemlerinin standardıdır.
  * **Transformer & Hibrit Modeller (`RT-DETR`):** CNN ile öznitelik çıkarıp Transformer ile işleyen hibrit mimariler yüksek doğruluk sağlar; ancak yüksek parametre sayıları nedeniyle güçlü GPU gerektirir ve veri açlığı (`data hunger`) daha yüksektir.
* **Görev Türleri:**
  * **Box Detection (Sınırlayıcı Kutu):** Nesnenin merkez koordinatı, genişliği ve yüksekliğini ($x, y, w, h$) döndürür (Savaşan İHA hedef kilitleme için en hızlı yöntem).
  * **Segmentation (`Semantic` / `Instance`):** Nesneyi piksel düzeyinde maskeler (arazi analizi ve hassas robotik kavrama için uygundur; İHA gerçek zamanlı kontrolü için ek işlem yükü getirir).
* **Model Seçim ve Değerlendirme Metrikleri:**
  * **`IoU` (*Intersection over Union*) & `mAP` (*Mean Average Precision*):** Modelin çizdiği tahmin kutusunun gerçek etiketle (`Ground Truth`) örtüşme oranını ve genel tespit doğruluğunu ölçer.
  * **`FPS`, `Latency` (ms) ve `GFLOPs`:** Saniyede işlenen kare sayısı ve milisaniye cinsinden gecikme süresi.
  * **Model Ölçekleri (`Nano`, `Small`, `Medium`, `Large`, `XLarge`):** Parametre sayısı (`2.4M` $\rightarrow$ `55M+`) büyüdükçe VRAM/işlem yükü ve gecikme katlanarak artar; ancak doğruluk artışı aynı oranda büyümez.
  * **`Epoch` & `Overfitting` (Aşırı Öğrenme):** Veri setinin model üzerinden kaç tur geçirildiğini ifade eder; aşırı eğitim modelin ezber yapmasına ve sahadaki farklı ışık/açı koşullarındaki hedefleri kaçırmasına yol açar.

### ASTRON Kamikaze ve Savaşan İHA Görevi İçin Çıkarımlar
1. **Gerçek Zamanlı Uçuş İçin `Single-Stage` (`YOLOv8n / YOLOv11n`) Seçimi:** Sabit kanatlı İHA'da `38 ms` altı gecikme (`30–60 FPS`) yakalamak için ağır `Large/XLarge` veya saf Transformer modelleri yerine **CNN tabanlı hafif `Nano` veya `Small` ölçekli YOLO modelleri** kullanılmalıdır.
2. **Savaşan İHA vs. Kamikaze Görev Ayrımı:**
   * Havadaki hareketli rakip İHA takibinde **Box Detection (`YOLOv8n/v11n`)** ile merkez koordinat ($x, y$) çıkarımı en düşük gecikmeyi sağlar.
   * Yerdeki **Kamikaze QR** hedefinde ise ağır bir derin öğrenme modelini çalıştırmak yerine doğrudan deterministik **OpenCV / `pyzbar` / ArUco** çözücüsü kullanmak görev bilgisayarının CPU/GPU kaynağını korur.
3. **Eğitim ve Veri Seti Disiplini:** Kendi veri setimizi eğitirken `COCO` mAP skorlarından ziyade saha koşullarına (farklı irtifa, eğim açısı ve güneş ışığı) uygun dengeli veri üretimine ve `Overfitting`'i önleyecek erken durdurma (`Early Stopping`) stratejisine odaklanılmalıdır.
