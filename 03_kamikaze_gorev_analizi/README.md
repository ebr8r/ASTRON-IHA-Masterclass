# ASTRON Savaşan İHA — Otonom Kamikaze Görev Analizi ve Sistem Mimarisi Önerisi

Bu rapor, **TEKNOFEST Savaşan İHA** yarışması kapsamında sabit kanatlı insansız hava aracımızın yerdeki **QR Kod hedefine otonom yaklaşma, kontrollü dalış, görüntü işleme ile okuma ve güvenli toparlanma (Pull-Up)** görevini yüksek başarı oranıyla gerçekleştirmesi için hazırlanan mühendislik fizibilite ve yazılım mimarisi önerisidir.

---

## 1. Görev Tanımı ve Yarışma Kısıtları

Kamikaze görevi, hava aracının belirlenen koordinattaki yer hedefi üzerinde bulunan QR kodu otonom dalış esnasında kamerasıyla okuyup sunucuya iletmesi ve güvenlik kurallarını ihlal etmeden yeniden tırmanışa geçmesi esasına dayanır:

1. **Otonom Dalış ve Okuma:** Görev başlangıcından toparlanma tamamlanana kadar tüm manevra otonom (`Offboard`) gerçekleştirilmelidir.
2. **Minimum Güvenlik İrtifası (Safety Floor):** Dalış esnasında yarışma şartnamesinde belirtilen alt irtifa sınırının (örneğin `15 m – 20 m` AGL) altına kesinlikle inilmemelidir.
3. **Zaman Damgalı Sunucu Bildirimi:** Okunan QR kod içeriği, okuma anındaki GPS konumu ve sunucu saatiyle eşzamanlı olarak yarışma telemetri sunucusuna gönderilmelidir.

---

## 2. Sabit Kanat Aerodinamiği ve Dalış Geometrisi Analizi

Döner kanatlı (multirotor) araçların aksine sabit kanatlı İHA'lar havada duramaz ve minimum tutunma (**Stall**) hızının altına inemez. Bu fiziksel gerçeklik, Kamikaze algoritmasının tasarımında belirleyici 3 temel kısıt doğurur:

### A. Hizalanma Koridoru (Final Approach Corridor) Zorunluluğu
* Sabit kanatlı bir İHA'nın güvenli yatış açısıyla (`Roll <= 30°`) dönüş yarıçapı ortalama **`150 m – 200 m`** civarındadır.
* Hedefe yakın mesafede (`< 100 m`) keskin yön düzeltmeleri yapmaya çalışmak uçağın hedefi pas geçmesine veya aşırı yatış nedeniyle kameranın yerdeki QR hedefini görüş alanından kaybetmesine yol açar.
* **Çözüm:** İHA, dalışa başlamadan önce hedef GPS koordinatının **en az 220–250 metre gerisinden** ve **80–100 metre seyir irtifasından** rüzgâr yönüne uygun düz bir yaklaşma koridoruna oturtulmalıdır.

### B. Dalış Açısı (`Pitch`) ve İrtifa–Mesafe Hesabı
Dalış eğimi ($\theta$) ile başlangıç irtifası ($H$) ve yatay mesafe ($D$) arasındaki geometrik ilişki:

$$\tan(\theta) = \frac{H_{\text{başlangıç}} - H_{\text{güvenlik}}}{D_{\text{yatay}}}$$

* **Önerilen Dalış Açısı:** **`25° – 35°`** (`Pitch = -25°` ile `-35°` arası).
  * `20°` altındaki sığ dalışlarda kamera yere çok eğik baktığı için perspektif bozulması artar ve QR okuma mesafesi kısalır.
  * `45°` üzerindeki dik dalışlarda yerçekimi ivmesiyle hava hızı aşırı yükselir, kamerada hareket bulanıklığı (*motion blur*) oluşur ve güvenli irtifada toparlanma (*pull-up*) için gereken dikey mesafe artar.
* **Sayısal Örnek:** `90 m` seyir irtifasından `20 m` güvenlik sınırına `30°` açıyla dalış yapacak İHA, dalışa hedefe yatayda yaklaşık **`120 m`** kaldığında başlamalıdır ($\Delta H = 70\text{ m}$, $D \approx 70 / \tan(30^\circ) \approx 121\text{ m}$).

### C. Hız Kontrolü ve Bulanıklık Önleme
* Dalış fazında motor gazı (**Throttle**) minimum güvenli seviyeye (örneğin `%15–%25`) çekilerek uçağın dalış sırasında aşırı hızlanması engellenir.
* Kamera deklanşör hızının (*Shutter Speed*) yüksek (`>= 1/1000 s`) tutulmasıyla dalış esnasındaki titreşim ve hız kaynaklı bulanıklık minimize edilir.

---

## 3. Donanım ve Kamera Yerleşim Önerisi

| Bileşen | Teknik Gereksinim ve Öneri | Gerekçe |
| :--- | :--- | :--- |
| **Görev Bilgisayarı** | NVIDIA Jetson Orin Nano / Raspberry Pi 5 | ROS 2 düğümleri ve gerçek zamanlı görüntü işlemeyi düşük gecikmeyle koşmak için. |
| **Kamera Montaj Açısı** | Burun altında yatay eksene göre **`30°` aşağı eğimli** sabit montaj | Düz uçuşta ufku/önü görürken, `30°` dalış anında yerdeki QR hedefi optik merkeze dik (`~60°–90°`) alır. |
| **Lens ve Çözünürlük** | `1280x720` (720p) @ `60 FPS`, dar/orta görüş açılı (`HFOV ~60°–70°`) | Geniş açılı (balıkgözü) lenslerde uzak mesafedeki QR kod çok küçük kalır; orta açı daha erken piksel yoğunluğu sağlar. |
| **Uçuş Kontrolcü Bağlantısı** | UART / USB üzerinden `Micro-XRCE-DDS` (`921600 baud`) | Pixhawk / PX4 ile görev bilgisayarı arasında milisaniye seviyesinde veri aktarımı sağlar. |

---

## 4. Yazılım Mimarisi (4 Fazlı Durum Makinesi — FSM)

Geliştirilen **ROS 2 Humble** altyapısı (`astron_fixed_wing_ros2`) üzerinde Kamikaze görevi, deterministik ve güvenli bir **4 Fazlı Durum Makinesi (Finite State Machine)** olarak tasarlanmıştır:

```text
[FAZ 1: HİZALANMA KORİDORU] 
   │  (Hedefe 250m geriden düz rota, 90m irtifa, Yaw kilitli)
   ▼
[FAZ 2: KONTROLLÜ DALIŞ & GÖRSEL GÜDÜM] 
   │  (Pitch: -30°, Throttle düşük; OpenCV QR merkezleme -> error_x, error_y)
   ▼
[FAZ 3: QR ÇÖZÜMLEME & SUNUCU BİLDİRİMİ] 
   │  (Slant mesafe ~20-25m; QR verisi + GPS + Zaman damgası gönderimi)
   ▼
[FAZ 4: GÜVENLİ TIRMANIŞ (PULL-UP)] 
      (QR okunduğu an VEYA irtifa <= 20m ise tam gaz + Pitch: +20° tırmanış)
