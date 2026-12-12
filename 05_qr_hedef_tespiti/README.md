# 05 — QR Hedef Tespiti (YOLOv8 + OpenCV)

ASTRON TEKNOFEST Savaşan İHA takımı için QR kod hedefinin görüntüden tespit edilmesi ve içeriğinin okunması.

## Görev
- QR kod veri seti bulmak / oluşturmak ve etiketleme yöntemini belirlemek
- Modeli Google Colab'da eğitmek
- Eğitilen modeli OpenCV ile video üzerinde test etmek ve videoda QR olup olmadığını raporlamak

## Veri Seti ve Etiketleme
- Kaynak: Roboflow — `teknofest-qr` projesi, versiyon 1 (11.12.2026)
- Görsel sayısı: **19** (tamamı Train; Valid ve Test ayrılmadı)
- Ön işleme: Auto-Orient, 512x512'ye yeniden boyutlandırma · Augmentation: yok
- Etiketleme: Görseller Roboflow arayüzünde QR kodların etrafına kutu çizilerek **elle** etiketlendi.
- **Sentetik veri ile ölçekleme:** QR kodlar arka plan görsellerine kodla yerleştirilirse konumları bilindiği için YOLO etiket dosyaları otomatik oluşturulur; tek tek etiketleme gerekmez.
- Not: Yapay zekâ ile üretilen QR görselleri (`qr_acili_1`, `qr_yakin_2`, `qr_ornek`) gerçek QR olmadığı için kutusu bulunsa da içeriği okunamadı; içerik okuma testlerinde `cv2.QRCodeEncoder` ile üretilen gerçek QR'lar kullanıldı.

## Eğitim
- Ortam: Google Colab (Roboflow YOLOv8 eğitim defteri)
- Model: YOLOv8n (önceden eğitilmiş ağırlıklarla başlatıldı)
- Epoch: 50 · Görsel boyutu: 512 · Batch: 16 · Optimizer: AdamW
- Çıktı: `best.pt`

| Metrik | Değer |
|---|---|
| Precision | 0.943 |
| Recall | 0.834 |
| mAP50 | 0.882 |
| mAP50-95 | 0.664 |

⚠️ Ayrı bir Valid/Test seti olmadığı için bu metrikler eğitim görselleri üzerinde ölçülmüştür ve modelin genelleme başarısını göstermez. Modelin hiç görmediği verideki performansı için aşağıdaki **video testi** esas alınmalıdır.

## Tespit ve Okuma Hattı
1. `best.pt` ile QR kutusu tespiti (bbox + güven skoru)
2. Kutunun pay eklenerek kırpılması
3. `zxing-cpp` ile içerik okuma (ölçekleme, gri ton, CLAHE, Otsu, ters renk, döndürme denemeleri)
4. Hedef kutusunun kırmızı (#FF0000) çizilmesi

## Video Testi Sonuçları (laptop kamerası, ~26 sn kayıt)
| Ölçüt | Sonuç |
|---|---|
| Toplam kare | 697 |
| QR tespit edilen kare | 312 (%45) |
| Videoda QR var mı? | **EVET** |
| Okunan içerik | `SAVASAN_IHA_QR_01` (ilk 2.7 sn) |
| Ortalama hız | 26.6 FPS (gerçek zamanlı) |

Kayıt: `cikti_video.mp4` — tespit kutuları kırmızı çizilmiş test videosu.

## Dosyalar
| Dosya | Açıklama |
|---|---|
| `oku_qr.py` | Tek görsel üzerinde tespit + okuma + şartname kontrolleri |
| `video_test.py` | Video / kamera akışında tespit + okuma |
| `best.pt` | Colab'da eğitilen model |
| `test_temiz_qr.png` | Test QR'ı (içerik: `SAVASAN_IHA_QR_01`) |
| `cikti_qr_okundu.jpg`, `qr_telemetri.json` | Görsel testi çıktıları |
| `cikti_video.mp4`, `video_sonuc.json` | Video testi çıktıları |
| `qr_acili_1`, `qr_yakin_2`, `qr_ornek` | Yapay zekâ ile üretilmiş örnek drone görüntüleri |

## Çalıştırma
```
pip install ultralytics opencv-python zxing-cpp
python video_test.py --video test_video.mp4 --goster
python video_test.py --video 0 --goster   # kamera
```

## Ek Çalışma: TEKNOFEST 2026 Şartname Uyarlaması
`oku_qr.py` içine Kamikaze İHA kurallarına göre hedef vuruş alanı sınır kontrolü, dalış irtifası ve zamanlama alanları eklendi (çıktı: `qr_telemetri.json`).

## Sonraki Adımlar
- Veri setini büyütmek (hedef: 150+ görsel, sentetik veri dahil)
- Roboflow'da %70 Train / %20 Valid / %10 Test ayrımı yapmak
- Augmentation eklemek (döndürme, parlaklık, bulanıklık)
- Drone kamerasından çekilmiş gerçek videolarla test

⚠️ Ayrı bir Valid/Test seti olmadığı için bu metrikler eğitim görselleri üzerinde ölçülmüştür ve modelin genelleme başarısını göstermez. Modelin hiç görmediği verideki performansı için aşağıdaki **video testi** esas alınmalıdır.
## Sonraki Adımlar
- Veri setini büyütmek (hedef: 150+ görsel, sentetik veri dahil)
- Roboflow'da %70 Train / %20 Valid / %15 Test ayrımı yapmak
- Augmentation eklemek (döndürme, parlaklık, bulanıklık)
- Drone kamerasından çekilmiş gerçek videolarla test
