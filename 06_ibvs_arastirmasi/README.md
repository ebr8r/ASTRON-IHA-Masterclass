# 06 — IBVS (Görüntü Tabanlı Görsel Servo Kontrol): Sabit Kanatlı İHA İçin Araştırma

> **Hazırlayan:** Ebrar Altuntaş · ASTRON TEKNOFEST Savaşan İHA Takımı
> **Tarih:** Aralık 2026
> **Kapsam:** IBVS'nin ne olduğu, sabit kanatlı bir İHA'da neden farklı uygulanması gerektiği, literatürde nasıl çözüldüğü ve TEKNOFEST Savaşan İHA görevlerine (kilitlenme ve kamikaze QR okuma) nasıl uyarlanabileceği.

---

## İçindekiler
1. [Kısa Özet](#1-kısa-özet)
2. [Görsel Servo Kontrol Nedir?](#2-görsel-servo-kontrol-nedir)
3. [IBVS'nin Matematiği (Sade Anlatım)](#3-ibvsnin-matematiği-sade-anlatım)
4. [Sabit Kanatta IBVS Neden Zor?](#4-sabit-kanatta-ibvs-neden-zor)
5. [Literatür: Sabit Kanatta IBVS Nasıl Çözülmüş?](#5-literatür-sabit-kanatta-ibvs-nasıl-çözülmüş)
6. [TEKNOFEST Savaşan İHA'ya Uyarlama](#6-teknofest-savaşan-ihaya-uyarlama)
7. [PX4 / MAVSDK ile Uygulama Yolu](#7-px4--mavsdk-ile-uygulama-yolu)
8. [Riskler ve Dikkat Edilmesi Gerekenler](#8-riskler-ve-dikkat-edilmesi-gerekenler)
9. [Önerilen Yol Haritası](#9-önerilen-yol-haritası)
10. [Kaynaklar](#10-kaynaklar)

---

## 1. Kısa Özet

- **IBVS (Image-Based Visual Servoing)**, kameradan gelen görüntüdeki hedefin **piksel konumunu** doğrudan kontrol döngüsüne sokan bir yöntemdir. Hedefin 3B konumunu hesaplamaya gerek kalmadan, "hedef görüntüde istediğim yerde mi?" sorusuna göre aracı yönlendirir.
- Klasik IBVS, kameranın her yöne serbestçe hareket edebildiği (robot kol, çok rotorlu drone) sistemler için geliştirilmiştir. **Sabit kanatlı İHA havada duramaz, minimum hızın (stall) altına inemez, yana kayamaz** ve kamera gövdeye sabitse her yatış/yunuslama hareketi hedefi görüntüde kaydırır. Bu yüzden klasik formül doğrudan kullanılamaz.
- Literatürdeki ortak çözüm: (1) uçağın yönelim açılarını IMU ile ölçüp görüntüyü **"sanal/ideal kamera"** ile düzeltmek, (2) piksel hatasını **yatış açısı, yunuslama ve gaz** komutlarına çevirmek, (3) kısıtlar için **MPC** veya **backstepping** gibi yöntemler kullanmak.
- **Bizim için anlamı:** Savaşan İHA'daki kilitlenme görevi aslında bir IBVS problemidir: rakip İHA'yı görüntüde **Hedef Vuruş Alanı (AV)** içinde, kesintisiz **4 saniye** tutmak. Kamikaze görevinde ise IBVS, dalış sırasında QR'ı **AV içinde ve okunabilir boyutta tutmak** için kullanılabilir.
- **2026 şartnamesinin kritik kuralı:** Kamera **burunda, uçağın yatay eksenine paralel ve sabit** olmak zorunda; gimbal yok [21]. Bu yüzden literatürdeki **gövdeye sabit kamera** çözümleri (özellikle "ideal kamera" / derotasyon [6]) bizim için doğrudan geçerli; pan-tilt kameralı çalışmalar ise sadece fikir kaynağı.
- **Neden önemli:** Şartnamede otonom kilitlenme **500 puan**, manuel kilitlenme **50 puan** [21]. Ayrıca "En İyi Kontrol–Güdüm Yazılımı Ödülü", tespit edilen nesneye yönelmeyi sağlayan güdüm algoritmalarını ayrıca değerlendiriyor [21].
- **Önerilen mimari:** Uzaktayken sunucu telemetrisi/GPS ile yaklaşma → hedef görüntüde belirince **IBVS ile görsel takip** → kilit koşulları sağlanınca 4 sn sayaç. Komutlar PX4'e **Offboard modunda yönelim (attitude) setpoint'i** olarak gönderilir.

---

## 2. Görsel Servo Kontrol Nedir?

**Görsel servo kontrol (Visual Servoing)**, kamera verisini bir robotun hareketini kontrol eden geri besleme döngüsünün içinde kullanmaktır. Alanın temel kaynağı Chaumette & Hutchinson'ın IEEE Robotics & Automation Magazine'deki iki bölümlük öğreticisidir [1][2]; güncel özet ise Springer Robotik El Kitabı'ndaki bölümdür [3].

Görsel servo yöntemleri, **hatanın neyle tanımlandığına** göre ayrılır [1][3]:

| Yöntem | Hata neyle ölçülür? | Artısı | Eksisi |
|---|---|---|---|
| **IBVS** (Görüntü tabanlı) | Görüntüdeki 2B özellikler (piksel konumu, kutu boyutu…) | 3B konum hesabı gerekmez; kamera kalibrasyon hatalarına daha dayanıklı; hedef görüntüde tutulmaya daha yatkın | Kameranın 3B yolu öngörülemez; derinlik (mesafe) tahmini yine gerekir |
| **PBVS** (Konum tabanlı) | Görüntüden hesaplanan 3B konum/yönelim | Uçağın yolu düzgün ve öngörülebilir | Hassas kalibrasyon ve 3B model gerekir; hedef görüntüden çıkabilir |
| **Hibrit (2½D)** | 2B + 3B karışık | İkisinin iyi yanlarını birleştirir | Daha karmaşık |

> **Basit benzetme:** Bir topu yakalamaya çalışırken topun **gerçek koordinatlarını hesaplamazsınız**; sadece "top görüş alanımın ortasında kalsın" diye başınızı ve vücudunuzu hareket ettirirsiniz. IBVS budur.

---
## AKIŞ ŞEMASI:

1. Görüntü ve Tespit Katmanı: Burnundaki kamera anlık görüntüyü alır ve bunu Jetson gibi bir yapay zeka kartında çalışan YOLO (best.pt) modeline aktarır. Model, rakip uçağı bulup merkezine bir hedef kutusu (bbox) çizer.

2. Duruş ve Derotasyon Katmanı: YOLO'dan gelen kutunun merkezine ve boyutuna bakılır. Ama sabit kanat yattığı an görüntü de döneceği için, o anda uçağın IMU sensöründen anlık yatış (roll) ve yunuslama (pitch) açıları okunur. Bu açılarla görüntüdeki sahte kayma yazılımsal olarak geri döndürülür (derote edilir) ve ufka paralel hale getirilir.

3. Kontrol Hesaplama Katmanı (IBVS): Artık elimizde düzeltilmiş bir görüntü ve net bir piksel hatası vardır. Sabit kanat yana kayamayacağı için, bu piksel hatası komutlara dönüştürülür: yatay hata için roll (sağa-sola yatış), dikey hata için pitch (yunuslama), hedef boyut farkı için ise gaz (throttle) komutu üretilir.

4. MAVSDK ve Otopilot Katmanı: Üretilen bu komutlar, MAVSDK kütüphanesi üzerinden offboard modunda PX4'e sürekli (20-30 Hz hızında) gönderilir. PX4, kendi hareketini ve dışarıdan gelen komutları işleyerek uçuş yüzeylerini (kanatçık, irtifa dümeni, motor) hareket ettirir.

5. Görev Kuralı Kontrolü: Bu sırada sistem, kilitlenme için rakibin AV içerisinde ve hedef boyut kriterini sağlayıp sağlamadığını kontrol eden 4 saniyelik sayacı çalıştırır; kamikaze görevinde ise dalış bitişanında QR'ın tamamen okunabilir olmasını denetler.

## Savaşan İHA IBVS Algoritması ve Terimler Sözlüğü

### IBVS (Image-Based Visual Servoing) Algoritma Akışı

1. **Görüntü Alma:** İHA burnundaki sabit kameradan anlık kare alınır (gerekirse lens distorsiyonu düzeltilir).
2. **Hedef Tespiti ve Takibi:** YOLO (`best.pt`) algılayıcısı ile rakip İHA *bounding box* olarak tespit edilir; kutunun merkez koordinatı $(u, v)$ ve boyut/alan bilgisi çıkarılır.
3. **Derotation (Açısal Kompanzasyon):** İHA'nın `roll`, `pitch` ve `yaw` hareketlerinin görüntü düzleminde oluşturduğu yapay piksel kayması, IMU/attitude verisiyle ($R \in SO(3)$ veya sanal görüntü düzlemi) düzeltilir.
4. **Özellik Hatası Hesabı:** Mevcut görüntü özelliği ($\mathbf{s}$) ile hedef koordinatı ($\mathbf{s}^*$, genellikle Hedef Vuruş Alanı / ekran merkezi ve istenen hedef ölçeği) arasındaki hata hesaplanır:
   $$\mathbf{e} = \mathbf{s} - \mathbf{s}^*$$
5. **Kontrol Yasası (Görsel Servoing):** Görüntü Jacobieni ($\mathbf{J}$) kullanılarak hız veya açısal hız referansı üretilir:
   $$\mathbf{V} = -\lambda \mathbf{J}^+ \mathbf{e}$$
   *(Burada $\lambda$ servo kazancı, $\mathbf{J}^+$ ise Moore-Penrose sözde tersidir. Sabit kanatlı Savaşan İHA uygulamalarında bu adım koordineli dönüş ile `roll`, `pitch` ve `thrust` komutlarına dönüştürülür.)*
6. **Offboard Komut İletimi:** Hesaplanan *setpoint* değerleri görev bilgisayarı (*companion computer*) üzerinden MAVSDK / MAVLink veya XRCE-DDS aracılığıyla otopilota (PX4 vb.) **Offboard** modunda (20–30 Hz) gönderilir; güvenlik limitleri ve hedef kaybı *failsafe* kontrolleri uygulanır.

---

### Offboard ve Derote Terimler Sözlüğü

| Terim | Açıklama |
| :--- | :--- |
| **IBVS** *(Image-Based Visual Servoing)* | 3B hedef modeli veya derinlik kestirimi gerektirmeden doğrudan 2B görüntü düzlemindeki özellik hatasını ($\mathbf{e} = \mathbf{s} - \mathbf{s}^*$) sıfırlayarak İHA'yı kontrol eden görsel servolama yaklaşımı. |
| **PBVS** *(Position-Based Visual Servoing)* | Kameradan 3B poz kestirimi yapıp Kartezyen uzayda kontrol üreten yaklaşım; kalibrasyon hatalarına daha duyarlıdır ve hedefin görüş alanından (FOV) çıkma riski daha yüksektir. |
| **IMU** *(Inertial Measurement Unit)* | İvmeölçer ve jiroskop sensörleriyle İHA'nın kendi yönelim (`roll`, `pitch`, `yaw`) ve açısal hız hareketlerini dış referansa ihtiyaç duymadan ölçen ataletsel ölçüm birimi. |
| **Derote / De-rotation** *(Açısal Kompanzasyon)* | İHA'nın kendi dönüş hareketlerinden kaynaklanan sahte görüntü kaymasını, IMU yönelim verisiyle yazılımsal olarak geri çevirip gerçek hedef hatasını ayıklama işlemi. |
| **Virtual Image Plane** *(Sanal Görüntü Düzlemi)* | Kameranın ufka paralel sabit bir oryantasyondaymış gibi projekte edildiği, `roll`/`pitch` kaynaklı perspektif bozulmasını azaltan matematiksel görüntü düzlemi. |
| **Offboard Mode** *(Dış Kontrollü Uçuş Modu)* | PX4 gibi otopilotlarda uçuş komutlarının (*attitude/rate/thrust setpoint*) RC kumanda yerine harici bir görev bilgisayarından gönderildiği otonom uçuş modu. |
| **Image Jacobian / Interaction Matrix ($\mathbf{J}$)** | Kamera hızları ($\mathbf{V}$) ile görüntü özelliklerinin değişim hızı ($\dot{\mathbf{s}}$) arasındaki matematiksel ilişkiyi kuran matris. |
| **Companion Computer** | Görüntü işleme, hedef takibi ve IBVS kontrol döngüsünü çalıştırıp otopilota Offboard komutları gönderen İHA üstü görev bilgisayarı (örn. NVIDIA Jetson). |
| **Failsafe / Setpoint Timeout** | Offboard komut akışı kesildiğinde (PX4'te < 2 Hz) veya hedef kaybedildiğinde otopilotun güvenli moda (*Hold, Loiter, RTL*) geçmesini sağlayan koruma mekanizması. | 
---
## 3. IBVS'nin Matematiği (Sade Anlatım)

### 3.1 Hata
Görüntüden ölçülen özellikler $\mathbf{s}$ (örneğin hedefin piksel merkezi), istenen değerleri $\mathbf{s}^*$ (örneğin ekranın ortası) olsun. Amaç hatayı sıfıra götürmektir [1]:

$$\mathbf{e}(t) = \mathbf{s}(t) - \mathbf{s}^*$$

### 3.2 Etkileşim matrisi (Interaction Matrix / Görüntü Jacobian'ı)
Kamera hareket ettikçe hedefin görüntüdeki konumu değişir. Bu ilişkiyi **etkileşim matrisi** $\mathbf{L_s}$ kurar [1]:

$$\dot{\mathbf{s}} = \mathbf{L_s}\,\mathbf{v}_c, \qquad \mathbf{v}_c = (v_x, v_y, v_z, \omega_x, \omega_y, \omega_z)$$

Burada $\mathbf{v}_c$ kameranın 3 doğrusal ve 3 açısal hızıdır. Normalize görüntü koordinatlarında $(x, y)$ duran tek bir nokta ve o noktanın kameraya uzaklığı (derinlik) $Z$ için:

$$
\mathbf{L}_x =
\begin{bmatrix}
-\frac{1}{Z} & 0 & \frac{x}{Z} & xy & -(1+x^2) & y \\
0 & -\frac{1}{Z} & \frac{y}{Z} & 1+y^2 & -xy & -x
\end{bmatrix}
$$

### 3.3 Kontrol yasası
Hatanın üstel olarak azalmasını isteriz ($\dot{\mathbf{e}} = -\lambda \mathbf{e}$). Buradan klasik IBVS kontrol yasası çıkar [1]:

$$\mathbf{v}_c = -\lambda\, \widehat{\mathbf{L}_\mathbf{s}}^{+}\, \mathbf{e}$$

- $\lambda$: kazanç (ne kadar hızlı düzelteceği)
- $\widehat{\mathbf{L}_\mathbf{s}}^{+}$: etkileşim matrisinin **tahmini**nin sözde tersi (pseudo-inverse)

### 3.4 Klasik IBVS'nin bilinen sorunları [1][2]
1. **Derinlik $Z$ bilinmez.** Matrisin içinde mesafe var; tek kamerayla doğrudan ölçülemez. Genelde sabit bir değerle veya hedefin bilinen boyutundan tahmin edilir.
2. **Tekillik ve yerel minimumlar.** Bazı konumlarda matris tersinin hesaplanması kararsızlaşabilir.
3. **Kameranın 3B yolu öngörülemez.** Görüntüde düz giden hata, uzayda tuhaf manevralara dönüşebilir.
4. **Varsayım:** Kamera $\mathbf{v}_c$'yi **her yöne serbestçe** uygulayabilir. *Sabit kanatta bu varsayım çöker* (bkz. Bölüm 4).

```mermaid
flowchart LR
    A[Kamera görüntüsü] --> B[Tespit<br/>YOLO / takipçi]
    B --> C[Özellik çıkarımı<br/>s = kutu merkezi, boyut]
    C --> D{Hata<br/>e = s - s*}
    S[İstenen s*<br/>AV merkezi] --> D
    D --> E[IBVS kontrolcü<br/>e → komut]
    E --> F[Uçuş kontrolcüsü<br/>PX4 Offboard]
    F --> G[İHA hareketi]
    G --> A
```

---

## 4. Sabit Kanatta IBVS Neden Zor?

Literatürdeki çalışmalar sabit kanadın, döner kanada göre çok daha fazla dinamik kısıt taşıdığını vurgular: her yöne hareket edemez ve minimum hızı tutunma kaybı (stall) hızıyla sınırlıdır [6]. Bunun pratik sonuçları:

| Kısıt | Ne demek? | IBVS'ye etkisi |
|---|---|---|
| **Havada duramaz** | Hız her zaman > stall hızı | Hedefe "yaklaşıp beklemek" yok; hedef görüntüde sürekli büyür ve kaçabilir |
| **Yana kayamaz** | $v_y$ (yanal hız) doğrudan komut edilemez | Klasik yasadaki 6 serbestliğin çoğu kullanılamaz; yön değişimi ancak **yatış (roll) ile dönüş** üzerinden |
| **Yaw bağımsız değil** | Uçak koordineli dönüşte burnunu kendisi çevirir | Yaw'ı doğrudan komut etmek yerine yatış açısı komut edilir |
| **Gövdeye sabit kamera** | Uçak yatınca/yunuslayınca kamera da döner | Hedef **uçak döndüğü için** görüntüde kayar; bu sahte hata kontrolcüyü yanıltır |
| **Rüzgâr** | Burun yönü ile gerçek gidiş yönü farklı | Hedef görüntü merkezinde olsa bile uçak hedeften uzaklaşabilir [9] |
| **Yüksek hız + gecikme** | Görüntü işleme 30–100 ms sürer | Komutlar "eski" görüntüye göre verilir; salınım riski |

> **2026 şartnamesine göre bizim durumumuz tam olarak budur:** kamera burunda, yatay eksene paralel ve sabit olmalı; stereo/360° kamera ve kilitlenme için ek sensör (Lidar, Radar) kullanılamaz [21].

> **Kritik nokta:** Gövdeye sabit kamerada, uçak hedefi takip etmek için sağa yatınca, hedef görüntüde **dönerek** yer değiştirir. Bu düzeltilmezse kontrolcü kendi manevrasının yarattığı kaymayı "hedef kaçıyor" diye yorumlar ve aşırı tepki verir.

---

## 5. Literatür: Sabit Kanatta IBVS Nasıl Çözülmüş?

### 5.1 Öne çıkan çalışmalar

| Çalışma | Problem | Ana fikir | Bize faydası |
|---|---|---|---|
| **IEEE Access 2019 (sabit kamera)** [6] | Gövdeye **sabit kamera** ile yer hedefi takibi | Uçağın yönelim değişimlerinin hedefi görüntüde kaydırmasını telafi eden **"ideal kamera"** modeli; Jacobian'ın sözde tersini almadan optimize kontrol yasası | ⭐ **Bizim durumumuza en yakın**: şartname gimbal'e izin vermiyor. Derotasyon fikrinin temeli |
| **Pan-tilt kameralı yer hedefi takibi, IEEE 2020** [7] | Kamera + gimbal ile hareketli hedef takibi | Görüntünün hem uçak hem gimbal yöneliminden etkilenmesini, yalnızca yaw'a bağlı bir **"ideal durum"** referansıyla ayrıştırma | Gimbal kullanılırsa referans mimari |
| **JINT 2021 (pan-tilt, hareketli hedef)** [8] | Hareketli yer hedefi, pan-tilt kamera | Uçak ve gimbal kontrolünü birleştiren çerçeve; hedefi görüntü merkezine yakın tutma | Hareketli hedef (rakip İHA) için mantık |
| **Yang ve ark., Drones 2024** [10] | Kısıtlı hedef takibi | Klasik IBVS'nin kaldıramadığı kısıtları (açı limitleri, görüş alanı) **MPC** ile çözme | Gelişmiş seviye: yatış limiti + görüş alanı kısıtı birlikte |
| **Peliti, Rosa, Oriolo, Vendittelli, SYROCO 2012** [11] | Hedef üzerinde **daire çizerek** gözetleme (loitering) | IBVS esinli geri besleme + **backstepping**; görsel özellik ve pan açısı düzenlenince uçağın daire yörüngeye oturduğu gösterilmiş; derinlik tahmincisi ile genişletilmiş | Sabit kanadın "duramama" kısıtını yörüngeyle çözme örneği |
| **Le Bras, Hamel, Barat, Mahony, ECC 2009** ve **IEEE TAES 2014** [12][13] | Sabit kanatla **otomatik iniş** (hizalanma + süzülüş) | Yalnızca 2B pist çizgileri ve köşeleri kullanan doğrusal olmayan IBVS; rüzgâr tahmini dahil; Lyapunov tabanlı | Sabit kanatta IBVS'nin **ciddi ve kanıtlanmış** uygulaması |
| **Le Bras, Hamel, Mahony** [14] | Tek görsel işaret etrafında dairesel uçuş | IMU + tek kamera + optik akış; GPS'siz çalışma | GPS kaybında yedek fikir |
| **Rüzgârda doğrusal altyapı takibi, IEEE** [9] | Gövdeye sabit sensörle hat (boru/elektrik hattı) takibi | Rüzgârda istenen çizgi açısının **rüzgâr düzeltme açısına** eşit olması gerektiği | Rüzgâr etkisini anlamak için |
| **Fixed-wing HIL, IEEE 2015** [15] | Pixhawk PX4 + görüntü işleme kartı ile donanım-döngüde test | Görsel servo ile kontrol yüzeyleri ve gimbal sürülmüş | PX4 ile pratik uygulama örneği |
| **Liou & Cheng, arXiv 2026** [16] | Sabit kanat, pan-tilt kamera, hareketli hedef | YOLO tespitleri + IMU'yu **UKF** ile birleştirme; **NMPC** ile takip | Tespit + filtre + kontrol hattının güncel bir örneği |

### 5.2 Türkçe kaynaklar
- **Deniz & Çelik, Gazi Üniv. Müh.-Mim. Fak. Dergisi** [17]: Dört rotorlu İHA için IBVS ile hedef takibi; **Gazebo** simülasyonunda test edilmiş. Türkçe matematiksel anlatım için iyi bir başlangıç.
- **Salmaner & Yüksel, Bilecik Şeyh Edebali Üniversitesi** [18][19]: Döner kanatlı İHA'da görsel servo ile hedefe hizalanma ve hedefteki boşluktan geçiş (yüksek lisans tezi + konferans bildirisi, 2026). Kendi üniversitemizden; PID tabanlı pratik bir yaklaşım.

### 5.3 IBVS ile güdüm (guidance) ilişkisi
Hava aracı literatüründe "hedefi görüntü merkezinde tutmak", aslında **görüş hattı (line-of-sight) açısını sıfırlamak** demektir. Bu yüzden IBVS; **takip güdümü (pursuit guidance)** ve **orantılı seyrüsefer (PNG)** gibi klasik güdüm yasalarıyla yakından ilişkilidir. Çok rotorlu araçlarda IBVS ile PNG'yi birleştiren çalışmalar, gecikme ve hedef kaybı sorunlarını azaltmak için bu bağlantıyı kullanır [20]. Bizim için çıkarım: **görüntüdeki yatay hata ≈ hedefe olan yön açısı farkı.**

---

## 6. TEKNOFEST Savaşan İHA'ya Uyarlama

> Aşağıdaki kurallar **2026 Savaşan İHA Yarışma Şartnamesi (v1.4)** esas alınarak özetlenmiştir [21]. Şartname güncellenirse bu bölüm de güncellenmelidir.

### 6.1 Savaşan İHA görevi: Kilitlenme = IBVS problemi

Şartnamenin 6.1 bölümüne göre vuruş **fiziksel değil, sanaldır**; kilitlenme kamera görüntüsü üzerinden yapılır [21]:

| Kural (2026 şartname, 6.1.1) | IBVS açısından anlamı |
|---|---|
| **Hedef Vuruş Alanı (AV):** Görüntünün kenarlarından **yatayda %25, dikeyde %10** içeride kalan dikdörtgen (yani görüntünün ortadaki **%50 genişlik × %80 yükseklik** kısmı) | $\mathbf{s}^*$ = görüntü merkezi. Yatayda izin verilen sapma (±%25) dikeye göre (±%40) **çok daha dar** → **yatay kanal (yatış/dönüş) daha kritik** |
| Kilitlenme dörtgeninin ve hedef İHA'nın **merkezi AV içinde** olmalı | Hata, AV sınırına yaklaşmadan düzeltilmeli; kazanç ve gecikme buna göre seçilmeli |
| Rakip görüntünün yatay **veya** dikey ekseninde **en az %5**'ini kaplamalı; şartname algoritma toleransı için **%6 ve üstünü** öneriyor | Boyut kanalı: kutu genişliği $w \ge$ ~%6–8 (640 px genişlikte ≈ 38–50 px). Gaz/hız ile **mesafe kontrolü** |
| Kilitlenme dörtgeni hedefin **en az %90**'ını içermeli; dörtgen ile hedef merkezi arasındaki fark yatayda genişliğin, dikeyde yüksekliğin **yarısını** aşmamalı | Tespit kutusu sıkı ve kararlı olmalı (05 klasöründeki v3 modelinde kutular QR'a tam oturuyordu) |
| **Kesintisiz 4 sn** kilit; bitiş zamanından geriye **5 sn**'lik pencerede değerlendirme, **1 sn** tolerans; kayıp/hatalı kareler için **%5 (≈200 ms)** tolerans (başlangıç ve bitişte geçerli değil) | Kısa tespit kayıplarını takipçi + Kalman filtresiyle köprülemek gerekir; 200 ms'den uzun kayıp kilidi bozar |
| Otonom kilit için İHA, **hedef AV'ye girmeden önce** otonom moda geçmiş olmalı ve süre boyunca otonom kalmalı | Durum makinesinde **Offboard'a geçiş, Yönelme fazında** (hedef AV'ye girmeden) yapılmalı |
| Aynı İHA'ya art arda kilitlenilemez; yerdeki İHA'ya kilitlenilemez; paket kilit bitiminden **en geç 2 sn** sonra gönderilmeli | Hedef seçimi katmanı son kilitlenilen İHA'yı hatırlamalı |
| Video: en az 640×480, H.264/MP4, OpenCV 4.5 ile açılabilir; sağ üstte **ms hassasiyetinde sunucu saati**; kilit süresince her karede **#FF0000** dörtgen, çizgi kalınlığı **≤ 3 px** | Görüntü işleme hattının kayıt kısmı da şartnameye uygun olmalı |
| Puan: **otonom kilit 500**, **manuel kilit 50**, hatalı kilit/kamikaze tespiti **−30** (Tablo 4) | IBVS ile güvenilir otonom kilit büyük fark yaratır; yanlış kilit paketi cezalı |

Bu, IBVS diliyle şöyle yazılır:

| IBVS kavramı | Savaşan İHA karşılığı |
|---|---|
| Özellik vektörü $\mathbf{s}$ | Rakip İHA'nın tespit kutusu: merkez $(u, v)$ ve genişlik $w$ |
| İstenen değer $\mathbf{s}^*$ | $(u^*, v^*)$ = **AV'nin merkezi = görüntü merkezi** (AV simetrik), $w^*$ = %5 sınırının güvenle üstünde bir boyut (örn. %8) |
| Hata $\mathbf{e}$ | $(u-u^*,\; v-v^*,\; w-w^*)$ |
| Görev başarısı | $\|\mathbf{e}\|$ küçük ve hedef AV içinde → **4 sn sayaç** |

### 6.2 Piksel hatasını uçak komutlarına çevirmek (kavramsal)

Sabit kanatta 6 serbestlikli hız komutu yerine **3 kanal** kullanılır:

| Görüntü hatası | Uçak komutu | Fiziksel anlam |
|---|---|---|
| **Yatay** hata $e_u$ | **Yatış açısı** $\phi_{cmd}$ | Hedef sağdaysa sağa yatıp dön |
| **Dikey** hata $e_v$ | **Yunuslama / tırmanış açısı** $\theta_{cmd}$ | Hedef yukarıdaysa burnu kaldır |
| **Boyut** hatası $e_w$ | **Gaz / hava hızı** | Hedef küçülüyorsa (uzaklaşıyorsa) hızlan, büyüyorsa (çok yakın) yavaşla |

Yatay kanal için mantık:
1. Piksel hatası → hedefe olan **yön açısı farkı**: $\eta = \arctan\!\big((u-u^*)/f_x\big)$, burada $f_x$ kameranın piksel cinsinden odak uzaklığıdır.
2. İstenen dönüş hızı: $\dot\psi_{cmd} = k_\psi\, \eta$
3. Koordineli dönüş bağıntısından yatış açısı: $\phi_{cmd} = \arctan\!\big(V\,\dot\psi_{cmd}/g\big)$
4. **Sınırla:** $|\phi_{cmd}| \le \phi_{max}$ (örneğin 35–45°). Yoksa stall ve hedef kaybı riski.

### 6.3 En önemli adım: Derotasyon (sanal/ideal kamera)

Gövdeye sabit kamerada, kontrolcüye giden hata **uçağın kendi yatış ve yunuslamasından temizlenmeli**dir. Literatürdeki "ideal kamera" fikri tam olarak budur [6]:
- IMU'dan anlık yatış $\phi$ ve yunuslama $\theta$ okunur (PX4 `ATTITUDE` mesajı).
- Hedefin piksel konumu bir **ışın (yön vektörü)** olarak ifade edilir ve bu ışın, **ufka paralel (yatay) duran sanal bir kameraya** döndürülür.
- Kontrolcü bu sanal kameradaki hatayla çalışır. Böylece uçak yattığında hedef "sahte" olarak kaymaz.
- **Zaman eşleme:** Görüntü karesi ile IMU verisinin zaman damgaları eşleşmeli. Yanlış zamandaki açıyla yapılan düzeltme hatayı artırır.

### 6.4 Önerilen görev mimarisi (durum makinesi)

```mermaid
stateDiagram-v2
    [*] --> Arama
    Arama --> Yonelme: Sunucudan rakip konumu alındı
    Yonelme --> GorselTakip: Rakip görüntüde tespit edildi
    GorselTakip --> Kilit: Hedef AV içinde ve boyut uygun
    Kilit --> GorselTakip: Koşul bozuldu (sayaç sıfırlanır)
    Kilit --> Basarili: 4 sn kesintisiz
    GorselTakip --> Yonelme: Hedef kayboldu (> T sn)
    Basarili --> Arama: Yeni hedef
```

- **Arama / Yönelme:** Rakibe sunucu telemetrisi ve GPS ile yaklaşılır (PBVS benzeri, uzak menzil). **Şartname gereği otonom moda (Offboard) bu fazda, hedef AV'ye girmeden geçilmelidir** [21].
- **Görsel Takip:** Hedef görüntüde belirince **IBVS** devreye girer (yakın menzil).
- **Kilit:** Koşullar sağlandıkça 4 sn sayaç işler. Arada kısa tespit kayıplarını Kalman filtresi/takipçi (CSRT, optik akış) ile köprülemek gerekir.
- **Kaçınma:** Aynı anda rakiplerin bize kilitlenmesinden kaçınmak da görevin parçasıdır. Bu, IBVS'nin dışında ayrı bir karar katmanı gerektirir.

### 6.5 Kamikaze görevi: IBVS'nin rolü
Kamikaze görevinin yaklaşma koridoru, dalış geometrisi ve güvenli toparlanma (pull-up) analizi [03_kamikaze_gorev_analizi](../03_kamikaze_gorev_analizi) klasöründe ayrıca ele alınmıştır. 2026 şartnamesinin 6.2 bölümüne göre [21]:
- Yarışmacılardan **fiziksel bir çarpma beklenmez**; QR okunduktan sonra dalıştan **güvenli şekilde ayrılmak (pas geçmek)** gerekir.
- Dalış, kalkış pistine göre **en az 100 m** irtifadan başlamalı (telemetriyle kontrol edilir).
- QR kod **2 m × 2 m**; düz uçuşta okunmasını engellemek için dört tarafı **45°** açılı, **3 m** yüksekliğinde plakalarla çevrili.
- Değerlendirme, paketteki **dalış bitiş zamanının ±1 sn**'lik penceresinde yapılır: bu pencerede **en az 1 karede QR'ın sınırlarının tamamı AV içinde** olmalı (**tolerans yok**) ve QR okunabilir olmalı. AV, kilitlenmedekiyle aynı oranlara sahip (yatay %25, dikey %10 kenar payı).
- Kamikaze için de **aynı burun kamerası** kullanılır, ek sensör yok. Uçuş irtifa limitinin altına inmek **alan dışına çıkış** sayılır.

IBVS burada **yardımcı** bir rol üstlenir:
- Dalış sırasında QR'ı görüntü merkezinde tutarak, dalış bitiş anı civarında **QR'ın tamamının AV içinde** kalmasını sağlamak. Tolerans olmadığı için hedef sadece "AV içinde" değil, **merkeze yakın ve paylı** olmalıdır.
- QR'ın görüntüdeki boyutunu (piksel) okunabilirlik ölçütü olarak kullanmak ([05_qr_hedef_tespiti](../05_qr_hedef_tespiti) çalışmasında, kutunun içeriği uzak/eğik/bulanık durumlarda okunamıyordu).
- **Güvenlik her zaman önceliklidir:** Minimum irtifa ve toparlanma tetikleyicisi IBVS'den **bağımsız** ve **daha yüksek öncelikli** çalışmalıdır. IBVS asla güvenlik zarfını aşan bir komut üretmemelidir.

---

## 7. PX4 / MAVSDK ile Uygulama Yolu

### 7.1 Sabit kanatta hangi komutlar gönderilebilir?
- PX4 **Offboard** modunda araç; konum, hız, ivme, yönelim, açısal hız veya itki/tork setpoint'leriyle kontrol edilebilir. Ancak her araç tipi her setpoint'i desteklemez [22].
- MAVSDK'nın `set_velocity_body` ve `set_velocity_ned` fonksiyonları **sabit kanatta kullanılamaz** [23]. Bu nedenle sabit kanatta IBVS çıktısı en doğal olarak **`set_attitude` (roll, pitch, yaw + thrust)** veya **`set_attitude_rate`** ile gönderilir [23].
- Sabit kanat yönelim kontrolcüsü yaw'ı bağımsız kontrol etmez (yan kaymayı en aza indirir). Bu yüzden pratikte **roll ve pitch** komutları belirleyicidir [24].
- PX4, dış kontrolcüden en az **2 Hz**'lik sürekli bir setpoint akışı ("hayatta olma" sinyali) bekler; akış kesilirse Offboard'dan çıkıp failsafe uygular [22]. **IBVS döngüsü pratikte 20–50 Hz** çalıştırılmalıdır.
- Kullanıcı deneyimlerine göre sabit kanat, Offboard'a **kalkıştan sonra** geçirilmelidir [24].

> Not: Takımın [02](../02_ros2_fixed_wing_autonomous_control) klasöründeki ROS 2 + Micro XRCE-DDS altyapısında aynı mantık `VehicleAttitudeSetpoint` mesajı ile uygulanabilir.

### 7.2 Kavramsal kod iskeleti (Python, MAVSDK)

> Bu bir **simülasyon (SITL) iskeletidir**, uçuşa hazır kod değildir. Kazançlar ve limitler Gazebo'da ayarlanmalıdır.

```python
import math
from mavsdk.offboard import Attitude

# Kamera parametreleri (kalibrasyondan)
FX, FY = 800.0, 800.0          # piksel cinsinden odak uzaklığı
G = 9.81

# Kazançlar ve limitler (SITL'de ayarlanacak)
K_PSI, K_THETA, K_THR = 0.8, 0.6, 0.002
ROLL_MAX, PITCH_MAX = 35.0, 15.0   # derece
THR_MIN, THR_MAX, THR_CRUISE = 0.45, 0.85, 0.6

def derotate(u, v, roll, pitch, cx, cy):
    """Gövdeye sabit kameradaki pikseli ufka paralel 'sanal kameraya' taşır.
    Basitleştirilmiş: önce yatış (roll) etkisini görüntü düzleminde geri döndürür,
    sonra yunuslamayı dikey açıdan çıkarır. Gerçek uygulamada tam dönüş matrisi
    ve kamera montaj açısı kullanılmalıdır."""
    x, y = (u - cx) / FX, (v - cy) / FY
    xr = math.cos(roll) * x - math.sin(roll) * y      # roll geri döndürme
    yr = math.sin(roll) * x + math.cos(roll) * y
    yaw_err = math.atan(xr)                            # yatay yön hatası (rad)
    elev_err = math.atan(yr) - pitch                   # dikey hata (rad), basit düzeltme
    return yaw_err, elev_err

def ibvs_command(box, target_center, target_width, att, airspeed, cx, cy):
    u, v, w = box                      # tespit kutusu merkezi ve genişliği (piksel)
    yaw_err, elev_err = derotate(u, v, att.roll_rad, att.pitch_rad, cx, cy)
    # (target_center AV merkezi ise, aynı dönüşüm onun için de yapılıp fark alınır)

    psi_dot = K_PSI * yaw_err                                   # istenen dönüş hızı
    roll_cmd = math.degrees(math.atan(airspeed * psi_dot / G))  # koordineli dönüş
    pitch_cmd = math.degrees(-K_THETA * elev_err)               # görüntü y ekseni aşağı doğru
    thr_cmd = THR_CRUISE + K_THR * (target_width - w)           # küçükse hızlan

    clamp = lambda x, lo, hi: max(lo, min(hi, x))
    return Attitude(clamp(roll_cmd, -ROLL_MAX, ROLL_MAX),
                    clamp(pitch_cmd, -PITCH_MAX, PITCH_MAX),
                    0.0,                                        # sabit kanatta yaw kullanılmaz
                    clamp(thr_cmd, THR_MIN, THR_MAX))

# Döngü (≈ 30 Hz): tespit → ibvs_command → await drone.offboard.set_attitude(cmd)
# Güvenlik: min irtifa, geofence, hedef kaybı zaman aşımı ayrı ve öncelikli kontrol edilmeli.
```

### 7.3 Test sırası
1. **Masa testi:** Kayıtlı video üzerinde tespit + hata hesabı + kilit sayacı (05 klasöründeki `video_test.py` mantığı genişletilebilir).
2. **SITL:** PX4 + Gazebo'da sabit kanat (`gz_rc_cessna`, 01 klasörü) + sahneye ikinci bir uçak veya yere QR modeli. Kamera eklentisinden gelen görüntüyle IBVS döngüsü.
3. **HITL:** Görev bilgisayarı (Jetson) + Pixhawk, simülasyonla [15].
4. **Saha:** Güvenlik pilotu, geofence ve yüksek irtifa marjıyla, önce **sabit bir yer işareti** takibi.

---

## 8. Riskler ve Dikkat Edilmesi Gerekenler

| Risk | Neden önemli? | Önlem |
|---|---|---|
| **Derinlik bilinmiyor** | Etkileşim matrisinde $Z$ var | Rakip İHA'nın kanat açıklığı biliniyorsa kutu genişliğinden mesafe tahmini; ya da yalnızca açısal hatalarla çalışan basitleştirilmiş yasa |
| **Hedef görüş alanından çıkar** | Kilit sayacı sıfırlanır | Kazançları sınırla, takipçi + Kalman ile kısa kayıpları köprüle, MPC ile görüş alanı kısıtı [10] |
| **Görüntü gecikmesi** | 30–100 ms gecikme salınım yaratır | Gecikmeyi ölç; filtreyle tahmin (ileriye kestirim); kazancı düşük tut |
| **Yatış sırasında sahte hata** | Gövdeye sabit kamera | Derotasyon (Bölüm 6.3) |
| **Stall / aşırı yatış** | Agresif takip uçağı düşürebilir | Roll/pitch/gaz limitleri, hava hızı alt sınırı |
| **Rüzgâr** | Burun yönü ≠ gidiş yönü | İntegral terim veya rüzgâr düzeltmesi [9] |
| **Yanlış tespit** | Yanlış hedefe kilit | Güven eşiği, ardışık kare doğrulaması |
| **Güvenlik zarfı** | Yarışma ihlali ve kaza | İrtifa tabanı, geofence ve hedef kaybı zaman aşımı IBVS'den **bağımsız, üst öncelikli** katman |

---

## 9. Önerilen Yol Haritası

| Hafta | İş | Çıktı |
|---|---|---|
| 1 | Bu raporun takımda tartışılması; kamera kalibrasyonu ($f_x, f_y, c_x, c_y$) | Kalibrasyon dosyası |
| 2 | Kayıtlı videoda tespit → hata → **kilit sayacı** (şartname kurallarıyla) | Kilit doğrulama modülü |
| 3 | Gazebo'da kamera eklentili sabit kanat + hedef model | SITL sahnesi |
| 4 | Derotasyonlu **P-kontrol IBVS** (Bölüm 7.2) + Offboard attitude | İlk kapalı döngü SITL videosu |
| 5 | Kalman filtresi, hedef kaybı yönetimi, durum makinesi | Kararlı takip |
| 6+ | Gecikme telafisi, rüzgâr, (isteğe bağlı) MPC | Performans karşılaştırması |

---

## 10. Kaynaklar

**Temel görsel servo kaynakları**
1. F. Chaumette, S. Hutchinson, "Visual Servo Control, Part I: Basic Approaches," *IEEE Robotics & Automation Magazine*, 13(4), 82–90, 2006. — https://hal.archives-ouvertes.fr/inria-00350283
2. F. Chaumette, S. Hutchinson, "Visual Servo Control, Part II: Advanced Approaches," *IEEE Robotics & Automation Magazine*, 14(1), 2007. — https://experts.illinois.edu/en/publications/visual-servo-control-ii-advanced-approaches-tutorial/
3. F. Chaumette, S. Hutchinson, P. Corke, "Visual Servoing," *Springer Handbook of Robotics*, 2nd ed., Ch. 34, 841–866, 2016. — https://hal.inria.fr/hal-01355384
4. *(Ek okuma)* F. Chaumette, "Robot Visual Control," *Encyclopedia of Systems and Control*, 2nd ed., Springer, 2020. — https://hal.inria.fr/hal-02422019
5. *(Ek okuma)* S. Hutchinson, Visual Servo Control ders notları (Georgia Tech). — https://dellaert.github.io/21S-8803MM/Readings/L7%20Visual%20Servo%20Control.pdf

**Sabit kanatta IBVS**

6. "An Optimized Image-Based Visual Servo Control for Fixed-Wing Unmanned Aerial Vehicle Target Tracking With Fixed Camera," *IEEE Access*, 2019. — https://doaj.org/article/5dd3eb95cfb54802b47532334842dc7c
7. "Image-Based Visual Servo Control for Ground Target Tracking Using a Fixed-Wing UAV with Pan-Tilt Camera," IEEE, 2020. — https://ieeexplore.ieee.org/document/9214071/
8. Monoküler pan-tilt kameralı sabit kanatlı İHA ile hareketli yer hedefi takibi için yeni bir kontrol yöntemi, *Journal of Intelligent & Robotic Systems*, 2021. — https://link.springer.com/article/10.1007/s10846-021-01425-y
9. "Image Based Visual Servo control for Fixed Wing UAVs tracking linear infrastructure in wind," IEEE. — https://ieeexplore.ieee.org/document/6631406/
10. L. Yang, X. Wang, Y. Zhou, Z. Liu, L. Shen, "Online Predictive Visual Servo Control for Constrained Target Tracking of Fixed-Wing Unmanned Aerial Vehicles," *Drones*, 8(4), 136, 2024. — https://www.mdpi.com/2504-446X/8/4/136
11. P. Peliti, L. Rosa, G. Oriolo, M. Vendittelli, "Vision-Based Loitering Over a Target for a Fixed-Wing UAV," *IFAC SYROCO*, 51–57, 2012. — https://www.diag.uniroma1.it/labrob/research/FWIBVS.html
12. F. Le Bras, T. Hamel, C. Barat, R. Mahony, "Nonlinear Image-Based Visual Servo Controller for Automatic Landing Guidance of a Fixed-Wing Aircraft," *ECC*, 1836–1841, 2009. — https://researchportalplus.anu.edu.au/en/publications/nonlinear-image-based-visual-servo-controller-for-automatic-landi/
13. F. Le Bras, T. Hamel, R. Mahony, C. Barat, J. Thadasack, "Approach Maneuvers for Autonomous Landing Using Visual Servo Control," *IEEE Trans. Aerospace and Electronic Systems*, 50(2), 1051–1065, 2014. — https://researchportalplus.anu.edu.au/en/publications/approach-maneuvers-for-autonomous-landing-using-visual-servo-cont/
14. F. Le Bras, T. Hamel, R. Mahony, "Image-Based Visual Servo Control for Circular Trajectories for a Fixed-Wing Aircraft," IEEE. — https://openresearch-repository.anu.edu.au/items/fc0d1bb1-8e39-4add-8e28-61ab07bc2cdb
15. "Hardware in-the-loop simulation for visual servoing of fixed wing UAV," IEEE, 2015. — https://ieeexplore.ieee.org/document/7352505/
16. W.-H. Liou, T.-H. Cheng, "Autonomous Tracking and Terminal Guidance of Moving Targets for Fixed-Wing UAVs," arXiv, 2026. — https://arxiv.org/abs/2607.12801

**Türkçe kaynaklar**

17. G. Deniz, H. Çelik, "Dört rotorlu bir insansız hava aracının görüntü tabanlı otomatik kontrolü ve hedef takibi," *Gazi Üniv. Müh. Mim. Fak. Dergisi*, doi:10.17341/gazimmfd.1198822. — https://dergipark.org.tr/en/download/article-file/2748610
18. M. C. Salmaner, "Dönerkanatlı İnsansız Hava Araçları İçin Görsel Servolama Üzerine Bir Çalışma," Yüksek Lisans Tezi, Bilecik Şeyh Edebali Üniversitesi, 2026 (Danışman: Prof. Dr. Tolga Yüksel). — https://acikkaynak.bilecik.edu.tr/bitstreams/e1e04d5a-f6b2-4d8d-9cba-4c8c16433e77/download
19. M. C. Salmaner, T. Yüksel, "İnsansız Hava Aracının Görsel Servo Kontrol ile Otonom Hizalanması ve Otonom Hedefe Yönelimi," Konferans bildirisi. — https://acikkaynak.bilecik.edu.tr/items/595bbab9-f5ac-4356-8772-5f10c53927c2

**IBVS ve güdüm ilişkisi**

20. "Precise Interception Flight Targets by Image-based Visual Servoing of Multicopter," arXiv:2409.17497. — https://arxiv.org/abs/2409.17497

**Yarışma ve yazılım dokümantasyonu**

21. TEKNOFEST / BAYKAR, *2026 Savaşan İHA Yarışma Şartnamesi*, sürüm 1.4 (Türkçe). Bölümler: 6.1 Savaşan İHA Görevi, 6.1.1 Vuruş Tespiti (Şekil 2), 6.2 Kamikaze İHA Görevi (Şekil 4), Tablo 4 Görev ve Ceza Puanları, Ödüller. — teknofest.org yarışma sayfası
22. PX4 User Guide, "Offboard Mode." — https://docs.px4.io/main/en/flight_modes/offboard.html
23. MAVSDK, `mavsdk::Offboard` Class Reference. — https://mavsdk.mavlink.io/v3/en/cpp/api_reference/classmavsdk_1_1_offboard.html
24. PX4 Discuss, "SET_ATTITUDE_TARGET control with fixed wing." — https://discuss.px4.io/t/set-attitude-target-control-with-fixed-wing/3736
