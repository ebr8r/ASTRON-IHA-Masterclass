import json
from datetime import datetime, timedelta, timezone
import cv2
import numpy as np
from ultralytics import YOLO

try:
    import zxingcpp
    has_zxing = True
except Exception:
    zxingcpp = None
    has_zxing = False

model = YOLO("best.pt")
detector = cv2.QRCodeDetector()

SOURCE = "test_temiz_qr.png"
img = cv2.imread(SOURCE)

if img is None:
    raise FileNotFoundError(f"Görsel bulunamadı: {SOURCE}")

h, w, _ = img.shape
results = model.predict(source=img, imgsz=640, conf=0.25, verbose=False)

# Kamikaze görev parametreleri (Şartname Madde 6.2)
MIN_DIVE_START_ALT_M = 100.0
CURRENT_ALT_M = 125.0          # Otopilot telemetrisinden gelecek anlık irtifa (örnek)
DIVE_END_TIME = datetime.now(timezone.utc)
KAMIKAZE_DEADLINE = DIVE_END_TIME + timedelta(seconds=2)


def get_hit_zone_xyxy(width, height):
    # Şartname Şekil 2 / Şekil 4: yatayda %25 kenar boşluğu, dikeyde %10 kenar boşluğu
    x1 = int(width * 0.25)
    x2 = int(width * 0.75)
    y1 = int(height * 0.10)
    y2 = int(height * 0.90)
    return x1, y1, x2, y2


def is_box_inside_zone(box_xyxy, zone_xyxy):
    # Sınır tespitinde tolerans payı yok: tüm QR kutusu vuruş alanı içinde olmalı
    bx1, by1, bx2, by2 = box_xyxy
    zx1, zy1, zx2, zy2 = zone_xyxy
    return (bx1 >= zx1) and (by1 >= zy1) and (bx2 <= zx2) and (by2 <= zy2)


def build_rotations(image):
    return [
        image,
        cv2.rotate(image, cv2.ROTATE_90_CLOCKWISE),
        cv2.rotate(image, cv2.ROTATE_180),
        cv2.rotate(image, cv2.ROTATE_90_COUNTERCLOCKWISE),
    ]


def decode_once(cand):
    if has_zxing:
        try:
            for item in zxingcpp.read_barcodes(cand):
                if item.text:
                    return str(item.text), "zxingcpp"
        except Exception:
            pass

    data, _, _ = detector.detectAndDecode(cand)
    if data:
        return data, "opencv_qr"
    return "", ""


def decode_qr(crop_bgr):
    for scale in (1.0, 2.0):
        resized = cv2.resize(
            crop_bgr,
            (max(1, int(crop_bgr.shape[1] * scale)), max(1, int(crop_bgr.shape[0] * scale))),
            interpolation=cv2.INTER_CUBIC,
        )
        gray = cv2.cvtColor(resized, cv2.COLOR_BGR2GRAY)
        clahe = cv2.createCLAHE(clipLimit=2.5, tileGridSize=(8, 8)).apply(gray)
        _, otsu = cv2.threshold(clahe, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)
        inv_otsu = cv2.bitwise_not(otsu)

        for base in (resized, gray, clahe, otsu, inv_otsu):
            for rot in build_rotations(base):
                txt, engine = decode_once(rot)
                if txt:
                    return txt, engine
    return "", ""


zone_xyxy = get_hit_zone_xyxy(w, h)
okunan_metinler = []
kamikaze_paketleri = []

for r in results:
    if r.boxes is None:
        continue
    for idx, box in enumerate(r.boxes):
        x1, y1, x2, y2 = map(int, box.xyxy[0].tolist())
        conf = float(box.conf[0])

        bw = x2 - x1
        bh = y2 - y1
        pad_x = max(35, int(bw * 0.35))
        pad_y = max(35, int(bh * 0.35))

        crop = img[
            max(0, y1 - pad_y) : min(h, y2 + pad_y),
            max(0, x1 - pad_x) : min(w, x2 + pad_x),
        ]

        data, engine = decode_qr(crop)
        if not data:
            data, engine = decode_qr(img)

        inside_zone = is_box_inside_zone((x1, y1, x2, y2), zone_xyxy)
        alt_ok = CURRENT_ALT_M >= MIN_DIVE_START_ALT_M
        valid_kamikaze = bool(data) and inside_zone and alt_ok

        if data:
            okunan_metinler.append(data)

        paket = {
            "hedef_no": idx + 1,
            "gorev_tipi": "KAMIKAZE_IHA",
            "qr_sifre": data or None,
            "qr_okundu_mu": bool(data),
            "okuyucu": engine or "yok",
            "vurus_alani_icinde_mi": inside_zone,
            "irtifa_sarti_saglandi_mi": alt_ok,
            "kamikaze_gecerli_mi": valid_kamikaze,
            "dalis_bitis_zamani_utc": DIVE_END_TIME.isoformat(),
            "kontrol_penceresi_utc": [
                (DIVE_END_TIME - timedelta(seconds=1)).isoformat(),
                (DIVE_END_TIME + timedelta(seconds=1)).isoformat(),
            ],
            "paket_gonderim_son_an_utc": KAMIKAZE_DEADLINE.isoformat(),
            "guven_skoru": round(conf, 4),
            "bbox_xyxy": [x1, y1, x2, y2],
        }
        kamikaze_paketleri.append(paket)

        # Kilitlenme/hedef kutusu kırmızı (#FF0000 -> BGR: (0, 0, 255))
        label = f"QR: {data}" if data else "QR: [Okunamadi]"
        cv2.rectangle(img, (x1, y1), (x2, y2), (0, 0, 255), 2)
        cv2.putText(
            img,
            label,
            (x1, max(20, y1 - 10)),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.65,
            (0, 0, 255),
            2,
        )

with open("qr_telemetri.json", "w", encoding="utf-8") as f:
    json.dump(kamikaze_paketleri, f, ensure_ascii=False, indent=2)

print("ZXing aktif mi:", has_zxing)
print("Okunan QR metinleri:", okunan_metinler if okunan_metinler else "Hiçbiri okunamadı")
print("Kamikaze paketi kaydedildi: qr_telemetri.json")
cv2.imwrite("cikti_qr_okundu.jpg", img)
print("Çıktı kaydedildi: cikti_qr_okundu.jpg")