"""
ASTRON - QR hedef tespiti: VIDEO / KAMERA TESTI
-----------------------------------------------
Ne yapar?
  1) Videoyu (veya web kamerasini) kare kare okur.
  2) Colab'da egitilen best.pt ile QR kutusunu bulur.
  3) Bulunan kutuyu kirpip zxing-cpp ile icerigini okumaya calisir.
  4) Kutuyu KIRMIZI cizer, yazinin icerigini ustune yazar.
  5) Sonunda "Bu videoda QR var mi?" sorusunu cevaplar:
       - konsola ozet yazar
       - cikti_video.mp4 (kutulu video) kaydeder
       - video_sonuc.json (hangi saniyede ne bulundu) kaydeder

Kullanim (VS Code terminali, teknofest_qr_test klasorunde):
  python video_test.py --video test_video.mp4
  python video_test.py --video 0          # 0 = laptop kamerasi
  python video_test.py --video test_video.mp4 --goster   # pencerede canli izle

Gerekenler:
  pip install ultralytics opencv-python zxing-cpp
"""

import argparse
import json
import time

import cv2
import zxingcpp
from ultralytics import YOLO

KIRMIZI = (0, 0, 255)  # BGR -> #FF0000


def qr_oku(kirpik):
    """Kirpilmis QR gorselinden yaziyi okumaya calisir. Okuyamazsa None doner."""
    if kirpik is None or kirpik.size == 0:
        return None

    gri = cv2.cvtColor(kirpik, cv2.COLOR_BGR2GRAY)
    adaylar = [
        kirpik,
        gri,
        cv2.resize(gri, None, fx=2.0, fy=2.0, interpolation=cv2.INTER_CUBIC),
        cv2.threshold(gri, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)[1],
        cv2.createCLAHE(clipLimit=2.0, tileGridSize=(8, 8)).apply(gri),
        cv2.bitwise_not(gri),
    ]
    for aday in adaylar:
        try:
            sonuclar = zxingcpp.read_barcodes(aday)
        except Exception:
            continue
        for s in sonuclar:
            if s.text:
                return s.text
    return None


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--video", required=True, help="video dosyasi yolu ya da kamera icin 0")
    ap.add_argument("--model", default="best.pt")
    ap.add_argument("--guven", type=float, default=0.5, help="minimum guven skoru")
    ap.add_argument("--pad", type=float, default=0.15, help="kirparken kutuya eklenen pay (oran)")
    ap.add_argument("--goster", action="store_true", help="canli pencere ac")
    args = ap.parse_args()

    kaynak = int(args.video) if args.video.isdigit() else args.video
    cap = cv2.VideoCapture(kaynak)
    if not cap.isOpened():
        print(f"HATA: video acilamadi -> {args.video}")
        return

    fps = cap.get(cv2.CAP_PROP_FPS) or 30.0
    w = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
    h = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
    yazici = cv2.VideoWriter("cikti_video.mp4", cv2.VideoWriter_fourcc(*"mp4v"), fps, (w, h))

    model = YOLO(args.model)

    kare_no = 0
    tespit_kareleri = 0
    okunan_icerikler = {}  # icerik -> ilk goruldugu saniye
    kayitlar = []
    baslangic = time.time()

    while True:
        ok, kare = cap.read()
        if not ok:
            break
        kare_no += 1
        saniye = round(kare_no / fps, 2)

        sonuc = model(kare, conf=args.guven, verbose=False)[0]
        bu_karede_var = False

        for kutu in sonuc.boxes:
            x1, y1, x2, y2 = map(int, kutu.xyxy[0].tolist())
            guven = float(kutu.conf[0])
            bu_karede_var = True

            # Kutuya biraz pay ekleyip kirp (QR'in kenari kesilmesin)
            px = int((x2 - x1) * args.pad)
            py = int((y2 - y1) * args.pad)
            kx1, ky1 = max(0, x1 - px), max(0, y1 - py)
            kx2, ky2 = min(w, x2 + px), min(h, y2 + py)
            icerik = qr_oku(kare[ky1:ky2, kx1:kx2])

            if icerik and icerik not in okunan_icerikler:
                okunan_icerikler[icerik] = saniye
                print(f"[{saniye:>7.2f} sn] QR OKUNDU -> {icerik}")

            cv2.rectangle(kare, (x1, y1), (x2, y2), KIRMIZI, 2)
            etiket = f"QR {guven:.2f}" + (f" | {icerik}" if icerik else "")
            cv2.putText(kare, etiket, (x1, max(20, y1 - 8)),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.6, KIRMIZI, 2)

            kayitlar.append({
                "kare": kare_no,
                "saniye": saniye,
                "bbox_xyxy": [x1, y1, x2, y2],
                "guven": round(guven, 3),
                "icerik": icerik,
            })

        if bu_karede_var:
            tespit_kareleri += 1

        yazici.write(kare)
        if args.goster:
            cv2.imshow("ASTRON QR Video Testi (cikmak icin q)", kare)
            if cv2.waitKey(1) & 0xFF == ord("q"):
                break

    cap.release()
    yazici.release()
    cv2.destroyAllWindows()

    sure = time.time() - baslangic
    qr_var = tespit_kareleri > 0
    ozet = {
        "video": str(args.video),
        "toplam_kare": kare_no,
        "qr_tespit_edilen_kare": tespit_kareleri,
        "qr_var_mi": qr_var,
        "okunan_qr_icerikleri": okunan_icerikler,
        "ortalama_fps": round(kare_no / sure, 1) if sure > 0 else None,
        "tespitler": kayitlar,
    }
    with open("video_sonuc.json", "w", encoding="utf-8") as f:
        json.dump(ozet, f, ensure_ascii=False, indent=2)

    print("\n========== SONUC ==========")
    print(f"Toplam kare          : {kare_no}")
    print(f"QR goruldugu kare    : {tespit_kareleri}")
    print(f"Bu videoda QR var mi?: {'EVET' if qr_var else 'HAYIR'}")
    if okunan_icerikler:
        for icerik, sn in okunan_icerikler.items():
            print(f"  - '{icerik}'  (ilk {sn} sn)")
    elif qr_var:
        print("  QR kutusu bulundu ama icerik okunamadi (bulanik / uzak / sahte QR olabilir).")
    print(f"Ortalama hiz         : {ozet['ortalama_fps']} FPS")
    print("Kaydedildi: cikti_video.mp4, video_sonuc.json")


if __name__ == "__main__":
    main()
