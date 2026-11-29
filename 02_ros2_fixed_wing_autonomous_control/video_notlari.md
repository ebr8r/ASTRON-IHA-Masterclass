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
