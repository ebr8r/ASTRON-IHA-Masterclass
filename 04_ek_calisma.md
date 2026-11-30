# 📚 Ek Çalışma: ASTRON Savaşan İHA Sistem Mimarisi ve Teknik Terimler Rehberi

Bu doküman; **ASTRON Savaşan İHA** projesinde kullanılan donanım, yazılım, haberleşme protokolleri ve simülasyon bileşenlerinin ne işe yaradığını, aralarındaki veri akışını, benzer teknolojiler arasındaki farkları ve kaptan/ekip içi teknik anlatımlarda kullanılabilecek temel çerçeveyi tek bir bütün halinde sunmak amacıyla hazırlanmıştır.

---

## 1. Büyük Resim: Bu Parçalar Tek Bir Sistemde Nasıl Birleşir?

Bir insansız hava aracını **göz**, **beyin / görev planlayıcı**, **konuşma dili / postacı**, **refleks & denge merkezi** ve **sanal laboratuvar / yer kontrol ekranı** olarak düşünmek sistem bütünlüğünü netleştirir:

* **Göz (Kamera + OpenCV + ArUco/QR):** Ortamdaki görüntüyü alır, yerdeki QR veya ArUco işaretçisini tespit eder ve hedef merkezleme / konum bilgisi üretir.
* **Beyin / Görev Planlayıcı (Görev Bilgisayarı / NVIDIA Jetson + ROS 2 Humble Node'ları):** Görüntüden gelen veriyi ve aracın konum/durum bilgisini yorumlar; yaklaşma, kontrollü dalış, QR okuma ve güvenli kurtarma (`Pull-Up`) gibi görev kararlarını yürütür.
* **Konuşma Dili / Postacı (DDS, Micro XRCE-DDS Agent, MAVLink, MAVSDK):** Düğümlerin ve donanımların birbirini anlaması için kullandığı mesajlaşma kuralları, protokoller ve çevirmen katmanlarıdır.
* **Refleks & Denge Merkezi (Uçuş Kontrol Kartı / Pixhawk / Cube Orange + PX4 veya ArduPilot):** Sensör verilerini işleyip motorları, servoları ve kontrol yüzeylerini yöneterek aracı havada dengede tutar ve komutları fiziksel harekete çevirir.
* **Sanal Laboratuvar & Yer Kontrol Ekranı (Gazebo, PX4 SITL, QGroundControl):** Gerçek uçağı riske atmadan simülasyon koşmak (**Gazebo + PX4 SITL**) ve uçuş durumunu/parametreleri ekrandan izlemek (**QGroundControl**) için kullanılan araçlardır.

---

## 2. Sistem Mimarisi ve Veri Akış Şeması

ASTRON otonom görev sisteminde görüntü işleme, görev kararı ve uçuş kontrolü aşağıdaki katmanlı yapıda birbirine bağlanır:

```text
+-------------------------------------------------------------------+
|                     GÖRÜNTÜ VE GÖREV KATMANI                      |
|                                                                   |
|  [Kamera Sensörü] ---> [OpenCV + ArUco/QR] ---> [ROS 2 Node]     |
|     (Görüntü)           (Hedef / Hata)         (4 Fazlı Mantık:   |
|                                                 Yaklaş/Dal/QR/Pull-Up)
+--------------------------------+----------------------------------+
                                 |
                     ROS 2 Topic / Publisher
                     (Örn: /fmu/in/trajectory_setpoint)
                                 v
                  [Micro XRCE-DDS Agent (Çevirmen)]
                                 ^
                                 | XRCE-DDS / Seri & UDP Hattı
                                 v
+-------------------------------------------------------------------+
|                   UÇUŞ KONTROL KATMANI (PX4)                      |
|                                                                   |
|  [Pixhawk / Cube Orange Donanımı]  <--->  [QGroundControl]        |
|   - Sensörler (IMU, Baro, GPS)            (İzleme, Parametre,     |
|   - Motor/Servo Çıkışları                 Mod / Emniyet Ekranı)  |
|   - Offboard / Fail-Safe / Pull-Up                                |
+--------------------------------+----------------------------------+
                                 ^
                                 | Simülasyon Modunda (SITL)
                                 v
             [Gazebo]  <--->  [PX4 SITL (Sanal Otopilot)]
           (3B Dünya, Fizik,           (Gerçek donanım olmadan
            VTOL/İHA, QR)               çalışan PX4 yazılımı)
```
## 3. Temel Kavramlar ve Kullanım Gerekçeleri

### A. Yazılım, İletişim ve Ara Katman Bileşenleri

| Terim | Tanımı | Projede Kullanım Gerekçesi |
| :--- | :--- | :--- |
| **ROS 2** | Robotik ve İHA yazılımlarını modüler parçalar halinde geliştirmeyi, haberleştirmeyi ve çalıştırmayı sağlayan açık kaynaklı robotik çatıdır. | Görüntü işleme, durum makinesi ve telemetriyi tek bir monolitik yapı yerine ayrı düğümler halinde yönetmek. |
| **ROS 2 Humble** | ROS 2'nin Ubuntu 22.04 ile uyumlu, uzun süreli destek (`LTS`) sunan kararlı sürümüdür. | Sürüm uyuşmazlıklarını azaltarak kararlı ve yaygın desteklenen bir geliştirme ortamı sağlamak. |
| **DDS** | *Data Distribution Service*; ROS 2'nin altında çalışan, düğümler arasında gerçek zamanlı ve düşük gecikmeli veri dağıtım altyapısıdır. | Sensör ve kontrol mesajlarının kayıpsız ve hızlı akışını sağlamak. |
| **Node (Düğüm)** | ROS 2 içinde tek bir iş yapan bağımsız program/süreçtir (kamera okuma, QR çözme, görev kontrolü vb.). | Karmaşık sistemi küçük, ayrı test edilebilir parçalara bölmek. |
| **Topic** | Node'ların birbirine veri göndermek için kullandığı isimlendirilmiş veri kanallarıdır. | Gönderen ve alan düğümlerin birbirine sıkı sıkıya bağlanmadan haberleşmesini sağlamak. |
| **Publisher / Subscriber** | Bir *Topic*'e veri gönderen düğüm **Publisher**, o *Topic*'teki veriyi dinleyip işleyen düğüm **Subscriber**'dır. | Konum/durum verilerini dinleyip (`Subscriber`) uçuş setpoint komutları yayınlamak (`Publisher`). |
| **PX4** | Uçuş kontrol kartı üzerinde koşan açık kaynaklı otopilot yazılımıdır. | Gelişmiş `Offboard` kontrol, sabit kanat/VTOL kontrol altyapısı ve dahili `failsafe` mekanizmaları. |
| **PX4 SITL** | *Software In The Loop*; fiziksel uçuş kartı olmadan PX4 yazılımının bilgisayar üzerinde simülasyonla çalıştırılmasıdır. | Sahaya veya gerçek donanıma çıkmadan önce görev akışını ve haberleşmeyi yazılımsal olarak test etmek. |
| **MicroAgent / Micro XRCE-DDS Agent** | Kaynağı sınırlı uçuş kontrolcülerinin (PX4) hafif XRCE-DDS protokolüyle konuşabilmesi için görev bilgisayarında çalışan aracı/çevirmen programdır. | PX4 tarafındaki XRCE-DDS trafiğini ROS 2 DDS ağıyla köprüleyip topic'leri görünür kılmak. |
| **MAVLink** | İHA ile yer kontrol istasyonu veya görev bilgisayarı arasında telemetri ve komut taşımak için kullanılan hafif mesajlaşma protokolüdür. | Uçuş verilerini (irtifa, durum, mod, komut) standart paketlerle iletmek. |
| **MAVSDK** | MAVLink protokolünü kullanarak Python, C++ gibi dillerle görev yazmayı kolaylaştıran yazılım kütüphanesidir (SDK). | Kurgumuzda doğrudan ROS 2 topic'leri ve `px4_msgs` üzerinden ilerlediğimiz için ek bir SDK katmanı yerine doğrudan ROS 2 tercih edilmiştir. |
## 4. Offboard Modu ve İniş / Yaklaşma Koridoru Mantığı

### Offboard Modu Nedir ve Neden Sürekli Kullanılır?
* **Offboard modu**, PX4 otopilot kontrolcüsünde aracın yön, hız veya konum komutlarını uçuş kontrolcüsünün kendi dahili modları (*Mission*, *Hold*, *RTL* vb.) yerine **harici bir görev bilgisayarından** (ROS 2 üzerinden çalışan düğümden) anlık olarak almasını sağlayan moddur.
* Klasik görev noktaları (*waypoint*) yalnızca önceden tanımlı statik koordinatlara gider; oysa dalış sırasında kameradan gelen piksel/açı sapmasına göre uçağın burnunu anlık düzeltmek gerektiğinde `Offboard` tercih edilir.
* PX4 güvenlik gereği `Offboard` modunda kalabilmek için harici bilgisayardan düzenli aralıklarla setpoint/kontrol mesajlarının (`OffboardControlMode`, `TrajectorySetpoint`) gelmesini bekler; akış kesilirse emniyet modlarına geçiş yapılır.

### QGroundControl `Land` Desenindeki İki Kısım / Çubuk Ne Anlama Gelir?
* QGroundControl'de **Land** deseni seçildiğinde görülen yapı, sabit kanat veya VTOL aracın aniden dikey inememesi nedeniyle **kontrollü bir iniş/yaklaşma koridoru** oluşturur.
  * **1. Kısım (Son Yaklaşma ve Tur Koridoru / *Final Approach*):** Aracın iniş noktasına girmeden önce belirlenen irtifada ve yarıçapta dönerek (*loiter*) ve uygun doğrultuya hizalanarak alçalmaya hazırlandığı aşamadır.
  * **2. Kısım (İniş Hattı ve Süzülüş Eğimi / *Landing Point — Distance & Glide Slope*):** Hizalanma tamamlandıktan sonra hedef/pist noktasına doğru alçalma hattını belirleyen kısımdır; yatay mesafe (`Distance`) ve süzülüş açısı (`Glide Slope`) ile alçalma geometrisi tanımlanır.
* Bu yaklaşım, kamikaze görevindeki **yaklaşma koridoru + kontrollü dalış açısı ve mesafesi** mantığıyla aynı fiziksel temele dayanır.

---

## 5. Benzer Teknolojiler Arasındaki Temel Farklar

* **Pixhawk vs. Cube Orange:** **Pixhawk** açık otopilot donanım standardının/ailesinin genel adıdır; **Cube Orange** ise bu ailedeki üçlü yedekli ve ısıtmalı IMU'lu belirli bir uçuş kontrol kartı modelidir.
* **PX4 vs. ArduPilot:** İkisi de uçuş kontrol kartına yüklenen açık kaynaklı **otopilot yazılımlarıdır** (alternatif ekosistemler). Projemizde ROS 2 entegrasyonu nedeniyle **PX4** tercih edilmiştir.
* **PX4 vs. PX4 SITL:** **PX4** otopilot yazılımının kendisidir; **PX4 SITL** ise bu yazılımın donanımsız olarak bilgisayar üzerinde simülasyon içinde çalıştırılmış halidir.
* **Uçuş Kontrol Kartı vs. Görev Bilgisayarı:** **Uçuş kontrol kartı** sensörleri okuyup motor/servoları sürerek fiziksel dengeyi sağlar; **görev bilgisayarı (Jetson)** görüntü işleme ve üst seviye görev kararlarını yürütür.
* **Gazebo vs. QGroundControl:** **Gazebo** 3B fizik, sensör ve dünya simülatörüdür; **QGroundControl** ise uçuş durumunu, haritasını, parametrelerini ve modlarını gösteren yer kontrol arayüzüdür.
* **MAVLink vs. DDS (Micro XRCE-DDS):** **MAVLink** telemetri ve komut taşıyan haberleşme protokolüdür; **DDS / Micro XRCE-DDS** ise ROS 2 düğümleriyle doğrudan yüksek hızlı topic iletişimi sağlayan altyapıdır.
* **ArUco vs. QR:** İkisi de kamerayla algılanan görsel işaretçilerdir; **QR** veri/metin okuma odaklıdır, **ArUco** ise işaretçi tespiti ve poz/mesafe kestiriminde sık kullanılır.

---

## 6.Özet

> Sistemimizde **Cube Orange** uçuş kontrol kartı üzerinde **PX4** otopilot yazılımı çalışarak aracın fiziksel dengesini ve motor/servo çıkışlarını yönetir. Simülasyon aşamasında **Gazebo** ve **PX4 SITL** ile sanal uçuş ortamı oluşturulur, **QGroundControl** üzerinden uçuş parametreleri ve durum bilgisi izlenir. Görev bilgisayarında (örneğin **NVIDIA Jetson**) koşan **ROS 2 Humble** düğümleri (`Node`), **Topic**'ler üzerinden *Publisher/Subscriber* mimarisiyle haberleşir ve **Micro XRCE-DDS Agent** (**DDS** altyapısıyla) aracılığıyla PX4 ile veri alışverişi yapar. Kameradan alınan görüntü **OpenCV** ile işlenerek **ArUco/QR** hedefi tespit edilir ve **Offboard** mod üzerinden yaklaşma, kontrollü dalış, okuma ve güvenli **Pull-Up** kararları gerçek zamanlı yürütülür.
