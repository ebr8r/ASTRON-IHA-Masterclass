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
▼
[FAZ 4: GÜVENLİ TIRMANIŞ (PULL-UP)] 
      (QR okunduğu an VEYA irtifa <= 20m AGL ise tam gaz + Pitch: +20° tırmanış)
```

### Neden MAVSDK Yerine ROS 2 Offboard Mimarisini Seçtik?
* Klasik waypoint görevleri (`MissionItem`) yalnızca önceden yüklenmiş statik GPS koordinatlarını takip eder.
* GPS sapmaları (`±2–3 m`) veya rüzgâr sürüklenmesi nedeniyle QR kod tam GPS noktasında olmayabilir. **ROS 2 Offboard** mimarisi sayesinde kameradan gelen piksel sapması (`error_x`, `error_y`) anlık olarak oransal kontrolcüye (`P-Controller`) beslenir ve uçak burnu doğrudan görsel hedefin merkezine kilitlenir.
* Yerdeki QR tespiti için ağır derin öğrenme modelleri yerine yüksek FPS (`60 FPS`) veren **OpenCV + `PyZBar` / ArUco** hattı kullanılarak işlemci yükü minimumda tutulur; böylece görev bilgisayarı havadaki rakip İHA takibi (YOLO) için kaynak ayırabilir.

---

## 5. Güvenlik Katmanları ve Hata Toleransı (Fail-Safe)

1. **Çift Tetiklemeli Toparlanma (Dual-Trigger Pull-Up):** Uçak toparlanma manevrasına iki koşuldan **hangisi önce gerçekleşirse** anında geçer:
   * QR kod başarıyla okunup doğrulandığında, **VEYA**
   * Barometrik/Lidar irtifa güvenlik sınırına (`20 m` AGL) ulaştığında (QR okunamamış olsa dahi çarpışma riskini sıfırlamak için otomatik pas geçilir ve yeniden tırmanışa geçilir).
2. **Eğim Sınırlayıcı (Envelope Protection):** Dalış ve düzeltme manevralarında `Roll` açısı `±35°`, `Pitch` açısı `-35° / +25°` sınırları içinde kilitlenerek stall veya yapısal aşırı yüklenme önlenir.
3. **Telemetri ve Otonom Geçiş Güvenliği:** Haberleşme kopması veya görev bilgisayarı gecikmesi durumunda PX4 dahili failsafe mekanizması otomatik olarak `AUTO.LOITER` veya `RTL` moduna devralır.

---

## 6. Çok Katmanlı QR Okuma Pipeline'ı ve Saha İyileştirmeleri

Yüksek hızda (`20–30 m/s`) dalış sırasında tüm `1280x720` kareyi doğrudan taramak hem yavaştır hem de uzak/eğik QR kodların okunamamasına yol açar. Önerilen **4 adımlı hibrit görüntü işleme hattı**:

1. **Gri Tonlama (`Grayscale`):** Gelen kamera karesi tek kanala dönüştürülerek işlem yükü azaltılır.
2. **Finder Pattern ile ROI (Region of Interest) Tespiti:** QR kodların üç köşesinde yer alan iç içe kare şeklindeki **"Finder Pattern"** (bulucu desen) kontur hiyerarşisi aranır. Tüm kare yerine yalnızca QR kodun bulunduğu bölge kırpılır (işlem süresi `~35 ms`'den `~5 ms`'ye iner).
3. **Lokal Keskinleştirme ve Otsu Eşikleme:** Kırpılan ROI bölgesi büyütülerek üzerine **keskinleştirme filtresi (Sharpening)** ve **Otsu adaptif eşikleme (Otsu Binarization)** uygulanır; ardından **`PyZBar`** ve yedek olarak **`OpenCV QRCodeDetector`** ile deşifre edilir.
4. **Genel Tarama (Fallback) & Kanıt Kaydı:**
   * Finder Pattern yakalanamazsa görüntü `640px` genişliğe ölçeklenerek tam kare PyZBar taraması yapılır.
   * QR tespit edilip henüz okunamadığı anlar `qr_seen_*.jpg`, başarıyla çözüldüğü an ise yeşil poligon çizilerek `qr_success_*.jpg` olarak kaydedilir ve sunucu zamanıyla yarışma sunucusuna iletilir.

### Rüzgâr Telafisi (Wind Drift Compensation)
PX4'ten alınan `airspeed` (hava hızı) ile `vehicle_local_position` üzerinden hesaplanan `groundspeed` (yer hızı) vektörleri arasındaki farktan anlık rüzgâr vektörü ($\vec{V}_{\text{rüzgâr}} = \vec{V}_{\text{yer}} - \vec{V}_{\text{hava}}$) hesaplanarak dalış başlangıç noktası rüzgâr yönüne göre dinamik olarak kaydırılır.

---

## 7. Açık Kaynak Referans Analizi ve ASTRON Sabit Kanat Uyarlaması

TEKNOFEST Savaşan İHA literatüründeki açık kaynak çalışmalar incelendiğinde, bazı sistemlerin dikey iniş-kalkış yapabilen **VTOL (QuadPlane)**, **ArduPilot** ve **ROS 1** altyapısı kullandığı görülmüştür. **ASTRON İHA** ise dikey motor desteği bulunmayan **saf sabit kanatlı (Fixed-Wing)** bir platform olup **PX4 + ROS 2 Humble** mimarisi üzerinde çalışmaktadır. Bu nedenle literatürdeki parametreler doğrudan kopyalanmamış, sabit kanat aerodinamiğine göre uyarlanmıştır:

### Platform Farklılıkları ve Mühendislik Uyarlamaları

| Kriter | Referans Mimari (VTOL / ArduPilot) | ASTRON Mimari (Sabit Kanat / PX4 + ROS 2) |
| :--- | :--- | :--- |
| **Kaldırma & Toparlanma** | Dikey motorlarla havada tutunma ve ani dikey yükseliş | Tamamen aerodinamik kaldırma (`Airspeed > Stall`); elevatör ve tam gaz ile **Pull-Up** |
| **Dalış Açısı (`Pitch`)** | `18°` (sığ süzülüş açısı) | **`25° – 35°`** (`45°` koruma panellerini aşmak için dik süzülüş) |
| **Hizalanma Mesafesi** | Kısa mesafede U dönüşü ile hizalanma | Minimum dönüş yarıçapı (`150–200 m`) nedeniyle **`~250 m`** geriden düz koridor |
| **Çökme Payı (Pull-Out Loss)** | Dikey motor devreye girdiği için minimum çökme | Aerodinamik atalet nedeniyle **`25 m` AGL** sınırında erken toparlanma tetiklemesi |
| **Kontrol & Haberleşme** | ROS 1 + MAVLink / PWM komutları | **ROS 2 Humble + Micro-XRCE-DDS** (`Offboard` yönelim ve hız kontrolü) |

### Doğrudan Uyarlanan 6 Temel Mühendislik Prensibi

1. **Şartname Saha Kısıtları:** En az `100 m` dalış başlangıç irtifası, QR etrafındaki `3 m` yüksekliğinde `45°` eğimli koruma panellerinin üstünden süzülüş ve dalış sonundaki **2 saniyelik (`±1 sn`) hedef vuruş penceresi** kuralı algoritma kısıtı olarak tanımlanmıştır.
2. **Dinamik Dalış Başlangıç Mesafesi:** Sabit bir koordinat yerine anlık irtifaya ($H_{\text{aktif}}$) ve dalış açısına ($\theta_{\text{dalış}}$) bağlı dinamik tetikleme denklemi kullanılır:
   $$D_{\text{dalış}} = \text{target\_offset} + \frac{H_{\text{aktif}} - H_{\text{toparlanma}}}{\tan(\theta_{\text{dalış}})} + \text{trigger\_margin}$$
3. **Finder Pattern ROI + PyZBar QR Pipeline'ı:** Tüm `1280x720` kareyi taramak yerine QR köşelerindeki üç bulucu desenden (*Finder Pattern*) ilgi bölgesi (**ROI**) kırpılır; **Sharpening + Otsu Binarization** uygulanarak `PyZBar` ile yüksek FPS'te çözülür.
4. **Açısal Projeksiyon (`Visual Servoing`):** Kameradaki piksel merkez sapmaları ($c_x - c_{x,\text{mid}}$, $c_y - c_{y,\text{mid}}$), kamera görüş açıları ($FOV_h, FOV_v$) kullanılarak doğrudan `Yaw` ve `Pitch` açı hatalarına dönüştürülür:
   $$\theta_{\text{yaw}} = \frac{c_x - c_{x,\text{mid}}}{c_{x,\text{mid}}} \times \frac{FOV_h}{2}, \qquad \theta_{\text{pitch}} = \frac{c_y - c_{y,\text{mid}}}{c_{y,\text{mid}}} \times \frac{FOV_v}{2}$$
5. **Slew Limiting ve Yanal Sabitleme:** Dalış esnasında rüzgâr savrulmasını ve ani kontrol sıçramalarını önlemek için iki kontrol döngüsü arasındaki maksimum açı/hız değişimi (`max_yaw_delta`, `max_speed_delta`) sınırlandırılır ve `Roll` açısı dar tutulur.
6. **Parametrik Konfigürasyon (`kamikaze_config.yaml`):** Dalış açısı, toparlanma irtifası, kamera FOV değerleri ve PID kazançları kod içine gömülmeyip dış konfigürasyon dosyasından okunur; böylece gerçek uçağın uçuş testlerinden gelen aerodinamik verilere göre kod değiştirmeden kalibrasyon yapılabilir.
## 8. Doğrulama, Test Stratejisi ve Simülasyon Bulguları

Otonom kamikaze algoritmasının sahaya çıkmadan önce hatasız çalıştığını doğrulamak için kademeli bir test hiyerarşisi uygulanır:

* **Seviye 1 — Görüntü İşleme ve QR Doğrulama (Offline / Bench Test):** Farklı mesafe, eğim ve ışık/bulanıklık koşullarındaki test kareleriyle Finder Pattern ROI kırpma, keskinleştirme + Otsu eşikleme ve `PyZBar` / `OpenCV` çözümleme süreleri ölçülür; `qr_seen_*.jpg` ve `qr_success_*.jpg` kanıt kayıtlarının doğruluğu kontrol edilir.
* **Seviye 2 — Yazılım-İçi Simülasyon (SITL — PX4 + ROS 2 Humble):** `MicroXRCEAgent` üzerinden `/fmu/out/vehicle_local_position_v1` ve `/fmu/out/vehicle_status_v5` telemetri akışları dinlenerek 4 fazlı durum makinesinin (`1_TAKEOFF_CLIMB` → `2_APPROACH_TARGET` → `3_KAMIKAZE_DIVE` → `4_PULLUP_RECOVERY`) geçiş mantığı test edilir.
* **Seviye 3 — Uçuş Öncesi Kısıt ve Köprü Doğrulaması:** Simülasyon ortamında `Preflight Fail` / GCS bağlantısı, `Offboard` ve `Arm` geçiş koşulları ile `ros_gz_bridge` kamera sensör topic eşleşmelerinin izole olarak doğrulanmasıyla, görev algoritması ile platform/köprü kaynaklı aksaklıklar birbirinden ayrılır.
* **Seviye 4 — Uçuş Testi ve Telemetri Kaydı:** Düşük irtifa ve güvenli koridorda yapılan test uçuşlarında `airspeed` / `groundspeed` rüzgâr tahmini, `max_yaw_delta` ve `max_speed_delta` slew limitleri ile `20 m` emniyet irtifasında çift tetiklemeli Pull-Up tepkisi ROS 2 logları ve sunucu zaman damgalı paketlerle doğrulanır.

---

## 9. Sunucu Haberleşme Protokolü ve Veri Paketi Yapısı

Dalış ve QR okuma fazında elde edilen verilerin yarışma telemetri sunucusuna tutarlı ve izlenebilir biçimde aktarılması için standart bir payload yapısı kullanılır:

* **Zorunlu Alanlar:** Okunan QR kod metni, okuma anındaki GNSS/yerel konum koordinatları (`enlem`, `boylam`, `irtifa`), piksel/açısal hedef sapma bilgisi ve sunucu saatiyle senkronize zaman damgası.
* **Tekrar Gönderim ve Gecikme Yönetimi:** Geçici ağ gecikmelerinde veri kaybını önlemek için gönderim onayı (`ACK`) alınana kadar kuyruklu yeniden deneme mekanizması işletilir; QR okuma anında yerel `qr_success_*.jpg` kaydı alınarak hakem/telemetri doğrulaması için saklanır.

---

## 10. Önerilen Dizin ve Modül Yapısı (`astron_fixed_wing_ros2`)

Kod tabanının tek parça betikler yerine bakım yapılabilir, modüler bir ROS 2 yapısında tutulması önerilir:

```text
astron_fixed_wing_ros2/
├── config/
│   └── kamikaze_config.yaml        # Dalış açısı, emniyet irtifası, FOV, slew limitleri ve PID kazançları
├── astron_fixed_wing_ros2/
│   ├── fsm_controller_node.py      # 4 fazlı durum makinesi, Offboard & yaw/pitch görsel güdüm
│   ├── qr_detector_pipeline.py     # Finder Pattern ROI, keskinleştirme, Otsu ve PyZBar/OpenCV hattı
│   ├── wind_estimator.py           # Airspeed - groundspeed rüzgâr vektörü ve dalış mesafe hesabı
│   └── telemetry_client.py         # Zaman damgalı sunucu bildirimi ve kanıt görseli kaydı
├── launch/
│   └── kamikaze_mission.launch.py
└── README.md
