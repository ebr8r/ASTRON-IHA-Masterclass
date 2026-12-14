# 05 — QR Hedef Tespiti (YOLOv8 + OpenCV)

ASTRON TEKNOFEST Savaşan İHA takımı için QR kod hedefinin görüntüden tespit edilmesi ve içeriğinin okunması.

## Görev
- QR kod veri seti bulmak / oluşturmak ve etiketleme yöntemini belirlemek
- Modeli Google Colab'da eğitmek
- Eğitilen modeli OpenCV ile video üzerinde test etmek ve videoda QR olup olmadığını raporlamak

## Özet
| | v1 | v2 |
|---|---|---|
| Veri seti | 19 görsel (elle etiketli) | 319 görsel → augmentation ile 765 |
| Valid/Test ayrımı | Yok | %70 / %20 / %10 |
| Test seti mAP50 | — | **1.000** |
| Kamera testinde QR görülen kare | %45 | **%65** |
| Kutu konumu | Telefonun tamamı | **QR'ın kendisi** |

## Veri Seti ve Etiketleme

### v1 — Roboflow `teknofest-qr` (11.12.2026)
- **19** görsel, tamamı Train (Valid/Test ayrılmadı)
- Ön işleme: Auto-Orient, 512x512 · Augmentation: yok
- Etiketleme: Roboflow arayüzünde QR'ların etrafına kutu çizilerek **elle** yapıldı.

### v2 — Sentetik veriyle genişletme (14.12.2026)
- `sentetik_veri_uret.py` ile **300 sentetik görsel (429 QR)** üretildi ve Roboflow'a eklendi → toplam **319** görsel.
- **Otomatik etiketleme:** Kod, gerçek QR kodları (`cv2.QRCodeEncoder`) arka plan fotoğraflarına rastgele boyut, açı, perspektif eğimi, bulanıklık ve gürültüyle yapıştırıyor. QR'ın nereye konduğu bilindiği için YOLO etiketleri otomatik yazılıyor — **tek tek etiketleme gerekmiyor.**
- Roboflow'da %70 / %20 / %10 bölündü; augmentation: ±15° döndürme, ±%15 parlaklık, 2.5 px bulanıklık (3x) → **765 görsel**.

Not: Yapay zekâ ile üretilen QR görselleri (`qr_acili_1`, `qr_yakin_2`, `qr_ornek`) gerçek QR olmadığı için kutusu bulunsa da içeriği okunamadı; içerik okuma testlerinde gerçek QR'lar kullanıldı.

## Eğitim
- Ortam: Google Colab, Tesla T4 GPU — `teknofest_qr_egitim.ipynb`
- Model: YOLOv8n (önceden eğitilmiş ağırlıklarla) · 50 epoch · 512 px · batch 16
- Süre (v2): ~6 dakika

| Metrik | v1* | v2 (valid) | v2 (test, hiç görülmemiş) |
|---|---|---|---|
| Precision | 0.943 | 1.000 | 0.998 |
| Recall | 0.834 | 1.000 | 1.000 |
| mAP50 | 0.882 | 1.000 | 1.000 |
| mAP50-95 | 0.664 | 0.949 | 0.953 |

\* v1 metrikleri ayrı bir doğrulama seti olmadığı için eğitim görselleri üzerinde ölçüldü.
⚠️ v2'nin Valid/Test görsellerinin çoğu sentetik olduğu için bu skorlar gerçek ortama göre iyimserdir; asıl değerlendirme aşağıdaki **video testidir**.

## Tespit ve Okuma Hattı
1. YOLOv8 modeli ile QR kutusu tespiti (bbox + güven skoru, eşik 0.5)
2. Kutunun pay eklenerek kırpılması
3. `zxing-cpp` ile içerik okuma (ölçekleme, gri ton, CLAHE, Otsu, ters renk, döndürme denemeleri)
4. Hedef kutusunun kırmızı (#FF0000) çizilmesi

## Video Testi (laptop kamerası, gerçek QR)
| Ölçüt | v1 (`best.pt`) | v2 (`best_v2.pt`) |
|---|---|---|
| Toplam kare | 697 | 688 |
| QR görülen kare | 312 (%45) | **447 (%65)** |
| Videoda QR var mı? | **EVET** | **EVET** |
| Okunan içerik | `SAVASAN_IHA_QR_01` | `SAVASAN_IHA_QR_01` |
| İçeriği okunan kutu | — | 429 / 448 (%96) |
| Kutu konumu | Telefonun tamamı | QR'ın kendisi |
| QR olmayan karelerde yanlış alarm | — | Gözlenmedi |
| Ortalama hız | 26.6 FPS | 21.8 FPS |

Not: İki kayıt ayrı çekimler olduğu için kare oranları birebir karşılaştırma değil, yön göstergesidir.
Kayıtlar: `cikti_video_h264.mp4` (v1), `cikti_video_v2_h264.mp4` (v2)

## Dosyalar
| Dosya | Açıklama |
|---|---|
| `teknofest_qr_egitim.ipynb` | Colab eğitim defteri (Roboflow indirme, sentetik veri, v1/v2 eğitimi) |
| `sentetik_veri_uret.py` | Otomatik etiketli sentetik QR veri üretici |
| `best.pt` / `best_v2.pt` | v1 ve v2 modelleri |
| `oku_qr.py` | Tek görsel üzerinde tespit + okuma + şartname kontrolleri |
| `video_test.py` | Video / kamera akışında tespit + okuma |
| `test_temiz_qr.png` | Test QR'ı (içerik: `SAVASAN_IHA_QR_01`) |
| `cikti_qr_okundu.jpg`, `qr_telemetri.json` | Görsel testi çıktıları |
| `cikti_video_h264.mp4`, `video_sonuc.json` | v1 video testi çıktıları |
| `cikti_video_v2_h264.mp4`, `video_sonuc_v2.json` | v2 video testi çıktıları |
| `qr_acili_1`, `qr_yakin_2`, `qr_ornek` | Yapay zekâ ile üretilmiş örnek drone görüntüleri |

## Çalıştırma
```
pip install ultralytics opencv-python zxing-cpp
python video_test.py --video 0 --goster --model best_v2.pt          # kamera
python video_test.py --video test_video.mp4 --goster --model best_v2.pt
python sentetik_veri_uret.py --arka_plan arka_planlar --adet 300 --cikti sentetik_qr
```

## Ek Çalışma: TEKNOFEST 2026 Şartname Uyarlaması
`oku_qr.py` içine Kamikaze İHA kurallarına göre hedef vuruş alanı sınır kontrolü, dalış irtifası ve zamanlama alanları eklendi (çıktı: `qr_telemetri.json`).

## Sonraki Adımlar
- [x] Veri setini büyütmek (19 → 319 görsel, sentetik veri dahil)
- [x] %70 / %20 / %10 Train/Valid/Test ayrımı
- [x] Augmentation (döndürme, parlaklık, bulanıklık)
- [ ] Gerçek ortamda çekilmiş fotoğraflar eklemek (yere konmuş basılı QR, yüksekten çekim)
- [ ] Drone kamerasından çekilmiş gerçek videolarla test
⚠️ Ayrı bir Valid/Test seti olmadığı için bu metrikler eğitim görselleri üzerinde ölçülmüştür ve modelin genelleme başarısını göstermez. Modelin hiç görmediği verideki performansı için aşağıdaki **video testi** esas alınmalıdır.
## Sonraki Adımlar
- Veri setini büyütmek (hedef: 150+ görsel, sentetik veri dahil)
- Roboflow'da %70 Train / %20 Valid / %15 Test ayrımı yapmak
- Augmentation eklemek (döndürme, parlaklık, bulanıklık)
- Drone kamerasından çekilmiş gerçek videolarla test
