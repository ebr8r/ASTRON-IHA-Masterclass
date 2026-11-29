# İHA Masterclass — İleri Görev Planlama, Sensörler ve Görüntü İşleme Notları

Bu klasör, İHA Masterclass eğitim serisinin 16. bölümünden itibaren ele alınan otonom görev planlama (Mission Plan), sabit kanat uçuş kısıtları, kamera/sensör entegrasyonu ve görüntü işleme konularının **ASTRON Savaşan İHA (Sabit Kanat)** projesine uyarlanmış teknik notlarını içerir.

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

## Bölüm 19: ROS 2 ile Canlı Telemetri Okuma, Yönelim (`Attitude`) Analizi ve Savaşan İHA Kullanım Senaryoları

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
