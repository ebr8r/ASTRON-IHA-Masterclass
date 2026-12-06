# 6.2. Kamikaze İHA Görevi — Şartname Kuralları ve Gereksinimleri

## Genel Kurallar ve Müsabaka Yapısı
* Savaşan İHA Yarışması kapsamında **Savaşan İHA** görevinin yanında **Kamikaze İHA** görevi de yer alır.
* Büyük ödülü hedefleyen takımların, Savaşan İHA görevi (havadaki herhangi bir uçağa otonom kilitlenme) ile birlikte **en az bir müsabaka turunda** Kamikaze görevini de tamamlaması gerekir.
* Kamikaze İHA görevi, Savaşan İHA göreviyle **aynı müsabaka turunda** veya **farklı turlarda** gerçekleştirilebilir.
* Ayrı bir yarışma kategorisi değildir; aynı müsabaka turunda havaya kalkan İHA'lar tur boyunca hem hava hedeflerine (diğer uçaklar) hem de yer hedefine yönelebilir.
* Yarışma alanında **1 adet sabit yer hedefi** bulunur; konum bilgisi sunucu üzerinden tüm takımlara iletilir ve yer düzleminde **QR kod** bulunur.
* Aynı müsabaka içinde hava araçlarının **otonom kalkış, otonom uçuş ve otonom iniş** görevleriyle birlikte yerdeki sabit hedefe otonom kilitlenmesi beklenir.
* Fiziki çarpma beklenmez; QR kod içindeki şifrenin okunması ve dalıştan güvenli şekilde ayrılınması (**pas geçilmesi**) gerekir.
* Her müsabaka turunda QR kod yenilenir; hedefin yeri ise **hep sabit** kalır.
* Bir müsabakada kamikaze görevinden **yalnızca 1 kez** puan alınabilir.
* Hatalı vuruş tespitleri kamikaze görevi için de geçerlidir.

---

## Donanım ve Sensör Kısıtları
* Hava araçlarında kilitlenme için kullanılan kamera ile kamikaze görevi için kullanılan kamera **aynı olmak zorundadır**.
* Kamikaze görevi için ek algılama/mesafe sensörü **kullanılmamalıdır** (örneğin **Lidar**, **Radar**).

---

## Hedef Fiziksel Özellikleri
* **QR Kod Boyutu:** `2 m x 2 m`.
* **Koruma Plakaları:** Düz uçuş sırasında okunmasını engellemek amacıyla dört tarafında **45° eğimli** ve **3 m yüksekliğinde** plakalar bulunur.

---

## Vuruş Tespit Şartları ve Zaman / İrtifa Kuralları
Vuruş tespitinin sağlanması için şu dört şartın tamamı karşılanmalıdır:
1. Minimum dalış başlangıç irtifasının üstündeki bir irtifadan dalışa başlanması.
2. Vuruş alanı içerisinde QR hedefinin tespiti.
3. QR kodun okunması.
4. Kamikaze paketinin sunucuya gönderilmesi.

### İrtifa ve Vuruş Alanı Kuralları
* **Minimum Dalış Başlangıç İrtifası:** Kalkış pistine göreli olarak **en az 100 m** olmalıdır. Değerlendirmede bu veri takımın gönderdiği telemetri verileriyle kontrol edilir; karşılanmazsa görev başarısız sayılır.
* **Hedef Vuruş Alanı:** Dalış başlangıcından sonra QR hedefi **Hedef Vuruş Alanı** içinde tespit edilmelidir.
* **Sınır Toleransı:** Sınır tespit değerlendirmesinde **tolerans payı yoktur**. Tespitin tamamı vuruş alanı içinde değilse görev başarısız sayılır.
* **Uçuş İrtifa Limiti:** Kamikaze sırasında uçuş irtifa limitinin altına inilmesi **alan dışına çıkış** olarak değerlendirilir (detaylar *Güvenlik İhtiyaçları* başlığındadır).

### Zaman Penceresi ve Paket Gönderimi
* **2 Saniyelik Kontrol Penceresi:** Kamikaze paketindeki **dalış bitiş zamanı** esas alınır; bu andan **1 saniye önce ve 1 saniye sonra** olmak üzere **2 saniyelik** dilim incelenir.
* **Okunabilirlik Şartı:** Bu 2 saniyelik dilim içindeki **en az 1 karede** QR kod sınırlarının tamamı Hedef Vuruş Alanı içinde olmalı ve **en az 1 karede** QR kod okunabilir olmalıdır.
* **Paket Gönderim Süresi:** Kamikaze paketi, dalış bitiminden **en geç 2 saniye sonrasına kadar** gönderilmelidir.
* **Paket İçeriği:** QR okunduğunda kamikaze paketine **dalış bitiş zamanı** ve **QR içindeki şifreli metin** uygun formatta eklenmelidir.

---

## Video Teslimi, Cezalar ve Görev Tamamlama
* **Video Değerlendirmesi:** Değerlendirmeler takımın gönderdiği video üzerinden yapılır; aynı video hem Savaşan İHA hem de Kamikaze İHA değerlendirmesinde kullanılır.
* **Video Teslim Süresi ve Alan İşgal Cezası:** Kamikaze paketi gönderen takımların, yarışma alanını boşaltmak için verilen **10 dakika** içinde video teslimini tamamlaması gerekir; süre aşılırsa **alan işgal ceza puanı** uygulanır (FTP şartları *6.1.1* bölümündedir).
* **Hatalı Kamikaze Cezası:** Sunucuya kamikaze paketi gönderip görevi başarıyla tamamlayamayan takımlara **hatalı kamikaze tespiti cezası** verilir.
* **Kaza Kırım Kuralı:** Kamikaze sırasında kaza kırım yaşayan takımlar, kaza kırımdan önce otonom kamikaze görevini başarmış olsalar dahi **otonom kamikaze puanı alır**; ancak **otonom iniş yapamadıkları için** kamikaze görevini **tamamlamış sayılmazlar**.
