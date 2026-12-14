# 05 — QR Hedef Tespiti (YOLOv8 + OpenCV)

ASTRON TEKNOFEST Savaşan İHA takımı için QR kod hedefinin görüntüden tespit edilmesi ve içeriğinin okunması.

## Görev
- QR kod veri seti bulmak / oluşturmak ve etiketleme yöntemini belirlemek
- Modeli Google Colab'da eğitmek
- Eğitilen modeli OpenCV ile video üzerinde test etmek ve videoda QR olup olmadığını raporlamak

## Özet
| | v1 | v2 | **v3 (güncel)** |
|---|---|---|---|
| Kaynak görsel | 19 (elle etiketli) | 319 | **1667** |
| Augmentation sonrası | 19 | 765 | **2837** |
| Valid/Test ayrımı | Yok | %70 / %20 / %10 | %70 / %20 / %10 |
| Test seti | — | 32 görsel, 42 QR | **165 görsel, 224 QR** |
| Test mAP50-95 | — | 0.953 | **0.965** |
| Kamerada kutu konumu | Telefonun tamamı | QR'ın kendisi | QR'ın kendisi |

Ultralytics'in önerisi sınıf başına **≥ 1500 görsel**; v3 ile bu hedefin üstüne çıkıldı.

**Bağlantılar**
- 📦 Veri seti (Roboflow `teknofest-qr` v3, YOLOv8 formatı, 2837 görsel / 3985 QR): [Google Drive'dan indir](https://drive.google.com/file/d/1qipAqz_tCHDY-aEtASawk2KzhD8snZPa/view?usp=sharing)
- 📓 Eğitim defteri: [Colab'da aç](https://colab.research.google.com/drive/1E88vv6tgjAjm0-k1pPGKycOSCR3gGrP-?usp=sharing) (repodaki kopya: `teknofest_qr_egitim.ipynb`)

## Veri Seti ve Etiketleme

### v1 — Roboflow `teknofest-qr` (11.12.2026)
- **19** görsel, tamamı Train (Valid/Test ayrılmadı)
- Etiketleme: Roboflow arayüzünde QR'ların etrafına kutu çizilerek **elle** yapıldı.

### v2 — Sentetik veri (14.12.2026)
- `sentetik_veri_uret.py` ile **300 sentetik görsel (429 QR)** eklendi → 319 görsel.
- Arka plan: COCO128 fotoğrafları + yapay zemin dokuları.

### v3 — Havadan görüntülerle sentetik veri (14.12.2026)
- **1500 görsel daha (1889 QR)** üretildi; arka plan olarak **VisDrone2019-DET** veri setinin havadan çekilmiş gerçek fotoğrafları (kavşak, otopark, yol, bina çatıları) kullanıldı.
- ⚠️ VisDrone görüntüleri **çok rotorlu** drone'larla, şehir üzerinde çekilmiştir. Bizim platformumuz **sabit kanatlı İHA** olduğu için yüksek hızdan kaynaklanan hareket bulanıklığı, dönüşlerdeki yatış (roll) açıları, yaklaşmadaki eğik bakış ve yarışma alanı zemini (çim/toprak/pist) bu veride tam temsil edilmiyor.
- QR boyutları havadan bakışa göre ayarlandı: çoğunlukla küçük (yüksek irtifa), bazen büyük (yakın/dalış).
- Toplam **1667** kaynak görsel; Roboflow'da augmentation (±15° döndürme, ±%15 parlaklık, 2.5 px bulanıklık, 2x) → **2837 görsel**.

### Otomatik etiketleme nasıl çalışıyor?
Kod, gerçek ve okunabilir QR kodları (`cv2.QRCodeEncoder`) arka plan fotoğraflarına rastgele boyut, açı, perspektif eğimi, bulanıklık, hareket bulanıklığı ve gürültüyle yapıştırıyor. QR'ın nereye konduğu bilindiği için YOLO etiket dosyaları otomatik yazılıyor — **tek tek etiketleme gerekmiyor.** Script ayrıca %10 oranında QR'sız boş arka plan görseli üretebiliyor (yanlış alarmları azaltmak için).

Not: Yapay zekâ ile üretilen QR görselleri (`qr_acili_1`, `qr_yakin_2`, `qr_ornek`) gerçek QR olmadığı için kutusu bulunsa da içeriği okunamadı; içerik okuma testlerinde gerçek QR'lar kullanıldı.

## Eğitim
- Ortam: Google Colab, Tesla T4 GPU — `teknofest_qr_egitim.ipynb`
- Model: YOLOv8n (önceden eğitilmiş ağırlıklarla) · 50 epoch · 512 px · batch 16
- Süre: v2 ~6 dk · v3 ~20 dk

| Metrik | v1* | v2 test | v3 valid | **v3 test** |
|---|---|---|---|---|
| Görsel / QR | 19 / — | 32 / 42 | 332 / 466 | **165 / 224** |
| Precision | 0.943 | 0.998 | 1.000 | **1.000** |
| Recall | 0.834 | 1.000 | 1.000 | **1.000** |
| mAP50 | 0.882 | 1.000 | 1.000 | **1.000** |
| mAP50-95 | 0.664 | 0.953 | 0.970 | **0.965** |

\* v1 metrikleri ayrı bir doğrulama seti olmadığı için eğitim görselleri üzerinde ölçüldü.
⚠️ Valid/Test görsellerinin büyük kısmı sentetik olduğu için bu skorlar gerçek ortama göre iyimserdir; asıl değerlendirme video testi ve ileride sabit kanatlı İHA ile yapılacak simülasyon/uçuş kayıtlarıdır.

## Tespit ve Okuma Hattı
1. YOLOv8 modeli ile QR kutusu tespiti (bbox + güven skoru, eşik 0.5)
2. Kutunun pay eklenerek kırpılması
3. `zxing-cpp` ile içerik okuma (ölçekleme, gri ton, CLAHE, Otsu, ters renk, döndürme denemeleri)
4. Hedef kutusunun kırmızı (#FF0000) çizilmesi

## Video Testi (laptop kamerası, gerçek QR)
| Ölçüt | v1 | v2 | **v3** |
|---|---|---|---|
| Toplam kare | 697 | 688 | 520 |
| QR görülen kare | 312 (%45) | 447 (%65) | **464 (%89)** |
| Videoda QR var mı? | EVET | EVET | **EVET** |
| Okunan içerik | `SAVASAN_IHA_QR_01` | `SAVASAN_IHA_QR_01` | `SAVASAN_IHA_QR_01` |
| İçeriği okunan kutu | — | 429 / 448 (%96) | 388 / 464 (%84) |
| Ortalama güven skoru | — | 0.87 | 0.88 |
| Kutu konumu | Telefonun tamamı | QR'ın kendisi | QR'ın kendisi |
| QR olmayan karelerde yanlış alarm | — | Gözlenmedi | Gözlenmedi |
| Ortalama hız | 26.6 FPS | 21.8 FPS | 25.8 FPS |

Not: Üç kayıt ayrı çekimlerdir (QR'ın ekranda kaldığı süre ve açılar farklı), bu yüzden kare oranları birebir karşılaştırma değil, yön göstergesidir.
Kayıtlar: `cikti_video_h264.mp4` (v1), `cikti_video_v2_h264.mp4` (v2), `cikti_video_v3_h264.mp4` (v3)

## Dosyalar
| Dosya | Açıklama |
|---|---|
| `teknofest_qr_egitim.ipynb` | Colab eğitim defteri (Roboflow indirme, sentetik veri, eğitim, test) |
| `sentetik_veri_uret.py` | Otomatik etiketli sentetik QR veri üretici (havadan arka plan + boş görsel desteği) |
| `best.pt` / `best_v2.pt` / `best_v3.pt` | v1, v2 ve v3 modelleri (**önerilen: `best_v3.pt`**) |
| `oku_qr.py` | Tek görsel üzerinde tespit + okuma + şartname kontrolleri |
| `video_test.py` | Video / kamera akışında tespit + okuma |
| `test_temiz_qr.png` | Test QR'ı (içerik: `SAVASAN_IHA_QR_01`) |
| `cikti_qr_okundu.jpg`, `qr_telemetri.json` | Görsel testi çıktıları |
| `cikti_video_h264.mp4` | v1 video testi kaydı |
| `cikti_video_v2_h264.mp4`, `video_sonuc_v2.json` | v2 video testi çıktıları |
| `cikti_video_v3_h264.mp4`, `video_sonuc_v3.json` | v3 video testi çıktıları |
| `qr_acili_1`, `qr_yakin_2`, `qr_ornek` | Yapay zekâ ile üretilmiş örnek havadan görüntüler |

## Çalıştırma
```
pip install ultralytics opencv-python zxing-cpp
python video_test.py --video 0 --goster --model best_v3.pt            # kamera
python video_test.py --video test_video.mp4 --goster --model best_v3.pt

# sentetik veri (havadan arka planlarla)
python sentetik_veri_uret.py --arka_plan arka_planlar --adet 1500 --cikti sentetik_qr --onek hava
```
Colab'da yeniden eğitim için defterdeki Roboflow hücresinde `project.version(3)` kullanılmalıdır; API anahtarı Colab "Gizli anahtarlar" bölümüne `ROBOFLOW_API_KEY` adıyla eklenir.

## Ek Çalışma: TEKNOFEST 2026 Şartname Uyarlaması
`oku_qr.py` içine Kamikaze İHA kurallarına göre hedef vuruş alanı sınır kontrolü, dalış irtifası ve zamanlama alanları eklendi (çıktı: `qr_telemetri.json`).

## Sonraki Adımlar
- [x] Veri setini büyütmek (19 → 1667 kaynak görsel)
- [x] %70 / %20 / %10 Train/Valid/Test ayrımı
- [x] Augmentation (döndürme, parlaklık, bulanıklık)
- [x] Havadan çekilmiş arka planlar (VisDrone)
- [ ] QR'sız boş arka plan görsellerini Roboflow'a eklemek (üretildi, henüz yüklenmedi)
- [ ] Roboflow Universe'ten gerçek QR fotoğrafları eklemek
- [ ] **Sabit kanata uyarlama (v4):** daha güçlü hareket bulanıklığı, ±45°'ye kadar yatış/dönme, daha eğik perspektif, çim/toprak/pist zeminleri
- [ ] PX4 SITL + Gazebo'da sabit kanatlı İHA kamerasıyla QR'a dalış videosu üzerinde test
- [ ] Gerçek uçuş kaydı üzerinde test

## Kaynaklar
- Ultralytics — Tips for Best Training Results: https://docs.ultralytics.com/yolov5/tutorials/tips_for_best_training_results
- VisDrone2019-DET (Tianjin Üniversitesi, araştırma amaçlı): https://github.com/VisDrone/VisDrone-Dataset
