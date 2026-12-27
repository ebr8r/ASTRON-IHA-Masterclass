# ASTRON İHA Masterclass — Otonom Uçuş ve Görev Geliştirme Çalışmaları

Bu depo, **ASTRON** takımı kapsamında sabit kanatlı (Fixed-Wing) insansız hava araçları için geliştirilen otonom uçuş kontrol sistemlerini, simülasyon testlerini ve görev analizlerini içerir.

## Proje Yapısı

| Klasör | Kapsam ve İçerik |
| :--- | :--- |
| **[01_px4_gazebo_mavsdk_temelleri](./01_px4_gazebo_mavsdk_temelleri)** | PX4 SITL ve Gazebo ortamında sabit kanatlı İHA (`gz_rc_cessna`) için MAVSDK-Python tabanlı kalkış, ara nokta takibi ve iniş uygulaması, ders notları ve uçuş kaydı. |
| **[02_ros2_fixed_wing_autonomous_control](./02_ros2_fixed_wing_autonomous_control)** | ROS 2 Humble ve Micro XRCE-DDS Agent altyapısı ile PX4 üzerinde çalışan modüler Publisher/Subscriber node mimarisi, sistem diyagramı, simülasyon kaydı ve MAVSDK–ROS 2 teknik karşılaştırma raporu. |
| **[03_kamikaze_gorev_analizi](./03_kamikaze_gorev_analizi)** | TEKNOFEST Savaşan İHA Kamikaze görevi için sıfırdan otonom yaklaşma, dalış, QR tespit ve güvenli tırmanış (pull-up) mimarisi araştırması ve teknik öneri raporu. |
| **[04_ek_calisma](./04_ek_calisma.md)** | Terimlerin kavranması |
| **[05_qr_hedef_tespiti](./05_qr_hedef_tespiti)** | YOLOv8 + OpenCV ile QR hedef tespiti ve okuma: Roboflow veri seti, otomatik etiketli sentetik veri üretimi, Colab eğitimi (v1/v2) ve kamera video testi. |
| **[06_ibvs_arastirmasi](./06_ibvs_arastirmasi)** | Sabit kanatlı İHA için IBVS (görüntü tabanlı görsel servo kontrol) araştırması: temel matematik, sabit kanat kısıtları, literatür taraması, Savaşan İHA kilitlenme/kamikaze görevlerine uyarlama ve PX4 Offboard uygulama yolu. |

### 🛩️ Güncel Odak & Ar-Ge Çalışmalarım
- **Otonom İHA & Uçuş Kontrol Sistemleri (ASTRON):** TEKNOFEST Savaşan İHA yarışması kapsamında **Ubuntu 22.04, ROS 2 Humble, PX4 Autopilot ve Gazebo** altyapısı üzerinde sabit kanatlı İHA otonom kalkış, **Offboard** rota kontrolü ve **Kamikaze** görev mimarileri geliştiriyorum.
- **Sistem Haberleşmesi & Simülasyon (SITL):** **Micro-XRCE-DDS** köprüsü ve özel ROS 2 düğümleri (`Node` / `Topic` mimarisi) ile gerçek zamanlı telemetri dinleme ve otonom görev kontrol algoritmaları tasarlıyorum.
- **Bilgisayarlı Görü (Computer Vision):** İHA kameralarından alınan canlı görüntülerle hedef/QR tespiti ve görsel güdüm (visual servoing) entegrasyonu üzerine çalışıyorum.
