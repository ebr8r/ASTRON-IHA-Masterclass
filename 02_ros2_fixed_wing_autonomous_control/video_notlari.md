# İHA Masterclass — İleri Görev Planlama, Sensörler ve Görüntü İşleme Notları

Bu klasör, İHA Masterclass eğitim serisinin 16. bölümünden itibaren ele alınan otonom görev planlama (Mission Plan), sabit kanat uçuş kısıtları, kamera/sensör entegrasyonu ve görüntü işleme konularının **ASTRON Savaşan İHA (Sabit Kanat)** projesine uyarlanmış teknik notlarını içerir.

---

## Bölüm 16: Havada "8" Çizme Görevi (Döner Kanat vs. Sabit Kanat)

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
