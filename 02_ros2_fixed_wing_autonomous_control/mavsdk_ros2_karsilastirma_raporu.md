# Sabit Kanatlı İHA Geliştirmede MAVSDK ve ROS 2 Karşılaştırması

Bu rapor, PX4 tabanlı otonom İHA yazılım mimarilerinde kullanılan **MAVSDK** ve **ROS 2 (uXRCE-DDS)** yaklaşımlarının teknik farklarını özetlemektedir.

## Teknik Karşılaştırma Tablosu

| Kriter | MAVSDK | ROS 2 (uXRCE-DDS) |
| :--- | :--- | :--- |
| **İletişim Protokolü** | MAVLink (Seri / UDP / TCP) | DDS (Data Distribution Service) & uORB doğrudan köprüsü |
| **Mimari Yapı** | İstemci–Sunucu (Görev odaklı yüksek seviye API) | Dağıtık Publish / Subscribe (Düğüm tabanlı modüler ağ) |
| **Gecikme (Latency)** | Orta (MAVLink paketleme ve seri hat sınırları) | Çok Düşük (PX4 uORB topic'lerine doğrudan erişim) |
| **Sensör ve Görüntü İşleme** | Harici kütüphanelerle manuel entegrasyon gerektirir | OpenCV, PCL, SLAM ve kamera/LiDAR düğümleriyle doğal uyum |
| **Çoklu İHA / Sürü Desteği** | Sistem ID yönetimiyle sınırlı | Domain ID ve Namespace izolasyonu ile yüksek ölçeklenebilirlik |
| **Öğrenme Eğrisi** | Hızlı başlangıç, basit görev scriptleri için ideal | Orta–Yüksek (QoS profilleri, derleme sistemi ve düğüm mimarisi) |

## Değerlendirme ve Kullanım Senaryoları

- **MAVSDK**, tek bir İHA'ya hızlıca waypoint görevi yüklemek, kalkış–iniş sekanslarını yönetmek veya yer istasyonu benzeri basit kontrol uygulamaları yazmak için en pratik çözümdür.
- **ROS 2**, özellikle **Savaşan İHA / Kamikaze** gibi kamera görüntüsünden hedef tespiti, anlık yörünge düzeltme (Offboard kontrol), sensör füzyonu ve çoklu alt sistemlerin paralel çalışması gereken ileri otonomi projelerinde standart altyapıdır.
