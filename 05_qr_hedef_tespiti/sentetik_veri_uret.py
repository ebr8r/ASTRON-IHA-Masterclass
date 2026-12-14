"""
ASTRON - SENTETIK QR VERI SETI URETICI (otomatik etiketli, YOLO formati)
-----------------------------------------------------------------------
Neden etiketleme gerekmiyor?
  QR kodu arka plan fotografina kodun kendisi yapistiriyor. Nereye, hangi
  boyutta ve hangi aciyla yapistirdigini bildigi icin kutu koordinatlarini
  YOLO etiket dosyasina (.txt) otomatik yaziyor. Tek tek kutu cizmeye gerek yok.

Ne yapar?
  - Gercek, okunabilir QR kodlar uretir (cv2.QRCodeEncoder)
  - Arka plan fotograflarinin uzerine 1-3 QR yapistirir
  - Drone kamerasina benzesin diye: kucuk boyut, egik bakis (perspektif),
    donme, parlaklik farki, bulaniklik, gurultu, JPEG sikistirma ekler
  - %10 kadar QR'siz bos arka plan gorseli ekler (yanlis alarmlari azaltir)
  - %70 train / %20 valid / %10 test olarak ayirir, data.yaml yazar

Arka plan onerisi: VisDrone drone goruntuleri (Ultralytics GitHub):
  https://github.com/ultralytics/assets/releases/download/v0.0.0/VisDrone2019-DET-val.zip

Kullanim:
  pip install opencv-python numpy
  python sentetik_veri_uret.py --arka_plan arka_planlar --adet 1500 --cikti sentetik_qr --onek drone

  --arka_plan klasoru bos/yoksa yapay zemin dokulari (cim, asfalt, toprak) uretilir.
  Cikan klasor Roboflow'a "Upload" ile surukelenebilir; etiketler otomatik tanınır.
"""

import argparse
import glob
import os
import random

import cv2
import numpy as np

SINIF_ADI = "teknofest-qr"  # best.pt icindeki sinif adiyla ayni
GORSEL_BOYUT = 640


# ---------------------------------------------------------------- QR uretimi
def qr_uret(metin):
    enc = cv2.QRCodeEncoder_create()
    qr = enc.encode(metin)                      # kucuk siyah-beyaz matris
    modul = random.randint(6, 12)               # bir karenin piksel boyutu
    qr = cv2.resize(qr, None, fx=modul, fy=modul, interpolation=cv2.INTER_NEAREST)
    kenar = random.randint(2, 5) * modul        # QR etrafindaki beyaz bosluk
    qr = cv2.copyMakeBorder(qr, kenar, kenar, kenar, kenar, cv2.BORDER_CONSTANT, value=255)
    qr = cv2.cvtColor(qr, cv2.COLOR_GRAY2BGR)
    # kagit rengi: tam beyaz degil, hafif sari/gri olabilir
    ton = np.array([random.randint(200, 255), random.randint(200, 255), random.randint(200, 255)])
    qr = np.where(qr > 127, ton, random.randint(0, 50)).astype(np.uint8)
    return qr


def rastgele_metin():
    secenekler = [
        f"SAVASAN_IHA_QR_{random.randint(0, 99):02d}",
        f"HEDEF_{random.randint(100, 999)}",
        f"TEKNOFEST_{random.randint(2024, 2026)}_{random.randint(1, 50)}",
        f"ASTRON-{random.choice('ABCDEFGH')}{random.randint(1, 9)}",
    ]
    return random.choice(secenekler)


# ------------------------------------------------------------ arka planlar
def yapay_zemin():
    """Arka plan fotografi yoksa cim / asfalt / toprak benzeri doku uretir."""
    tur = random.choice(["cim", "asfalt", "toprak"])
    renk = {"cim": (40, 110, 60), "asfalt": (90, 90, 90), "toprak": (60, 100, 140)}[tur]
    img = np.full((GORSEL_BOYUT, GORSEL_BOYUT, 3), renk, np.uint8)
    gurultu = np.random.randint(-40, 40, (GORSEL_BOYUT // 4, GORSEL_BOYUT // 4, 1))
    gurultu = cv2.resize(gurultu.astype(np.float32), (GORSEL_BOYUT, GORSEL_BOYUT))
    ince = np.random.randint(-25, 25, (GORSEL_BOYUT, GORSEL_BOYUT, 1)).astype(np.float32)
    img = np.clip(img + gurultu[..., None] + ince, 0, 255).astype(np.uint8)
    return img


def arka_plan_al(dosyalar):
    if dosyalar and random.random() < 0.9:
        img = cv2.imread(random.choice(dosyalar))
        if img is not None:
            h, w = img.shape[:2]
            # rastgele boyutta kare parca: ayni fotograftan farkli irtifa/goruntu hissi
            s = int(min(h, w) * random.uniform(0.35, 1.0))
            y, x = random.randint(0, h - s), random.randint(0, w - s)
            parca = img[y:y + s, x:x + s]
            if random.random() < 0.5:
                parca = cv2.flip(parca, random.choice([-1, 0, 1]))
            return cv2.resize(parca, (GORSEL_BOYUT, GORSEL_BOYUT), interpolation=cv2.INTER_AREA)
    return yapay_zemin()


# ------------------------------------------------------- QR'i yapistirma
def qr_yapistir(arka, qr, mevcut_kutular):
    H, W = arka.shape[:2]
    for _ in range(30):  # baska QR ile cakismayan bir yer ara
        # drone bakisi: cogunlukla kucuk (yuksek irtifa), bazen buyuk (dalis/yakin)
        oran = random.uniform(0.04, 0.14) if random.random() < 0.7 else random.uniform(0.14, 0.35)
        boyut = int(GORSEL_BOYUT * oran)
        qh, qw = qr.shape[:2]
        kaynak = np.float32([[0, 0], [qw, 0], [qw, qh], [0, qh]])

        # kare -> donmus + egik (perspektif) dortgen
        aci = np.deg2rad(random.uniform(0, 360))
        merkez = np.array([random.uniform(boyut * 0.6, W - boyut * 0.6),
                           random.uniform(boyut * 0.6, H - boyut * 0.6)])
        egim = random.uniform(0.0, 0.35)
        koseler = []
        for i, (dx, dy) in enumerate([(-1, -1), (1, -1), (1, 1), (-1, 1)]):
            dy_e = dy * (1 - egim) if dy < 0 else dy  # ust kenar daralir -> egik bakis
            dx_e = dx * (1 - egim * 0.5) if dy < 0 else dx
            px = dx_e * boyut / 2 + random.uniform(-0.04, 0.04) * boyut
            py = dy_e * boyut / 2 + random.uniform(-0.04, 0.04) * boyut
            rx = px * np.cos(aci) - py * np.sin(aci)
            ry = px * np.sin(aci) + py * np.cos(aci)
            koseler.append(merkez + [rx, ry])
        hedef = np.float32(koseler)

        x1, y1 = hedef.min(axis=0)
        x2, y2 = hedef.max(axis=0)
        if x1 < 0 or y1 < 0 or x2 >= W or y2 >= H:
            continue
        if any(not (x2 < a1 or x1 > a2 or y2 < b1 or y1 > b2) for a1, b1, a2, b2 in mevcut_kutular):
            continue

        M = cv2.getPerspectiveTransform(kaynak, hedef)
        cizim = cv2.warpPerspective(qr, M, (W, H), flags=cv2.INTER_LINEAR)
        maske = cv2.warpPerspective(np.full((qh, qw), 255, np.uint8), M, (W, H))
        maske = cv2.GaussianBlur(maske, (3, 3), 0)[..., None] / 255.0
        # ortam isigina uyum: QR'i arka planin parlakligina yaklastir
        parlaklik = arka.mean() / 128.0
        cizim = np.clip(cizim * random.uniform(0.6, 1.0) * np.clip(parlaklik, 0.6, 1.2), 0, 255)
        arka[:] = (arka * (1 - maske) + cizim * maske).astype(np.uint8)
        return (float(x1), float(y1), float(x2), float(y2))
    return None


# ---------------------------------------------- kamera etkileri (augment)
def kamera_etkisi(img):
    if random.random() < 0.5:  # parlaklik / kontrast
        img = cv2.convertScaleAbs(img, alpha=random.uniform(0.7, 1.3), beta=random.uniform(-40, 40))
    if random.random() < 0.4:  # odak bulanikligi
        k = random.choice([3, 5])
        img = cv2.GaussianBlur(img, (k, k), 0)
    if random.random() < 0.3:  # hareket bulanikligi (drone hareketi)
        k = random.choice([5, 7, 9])
        cekirdek = np.zeros((k, k), np.float32)
        cekirdek[k // 2, :] = 1.0 / k
        M = cv2.getRotationMatrix2D((k / 2, k / 2), random.uniform(0, 180), 1)
        cekirdek = cv2.warpAffine(cekirdek, M, (k, k))
        cekirdek /= max(cekirdek.sum(), 1e-6)
        img = cv2.filter2D(img, -1, cekirdek)
    if random.random() < 0.4:  # sensor gurultusu
        g = np.random.normal(0, random.uniform(3, 12), img.shape)
        img = np.clip(img + g, 0, 255).astype(np.uint8)
    # JPEG sikistirma kaybi
    _, buf = cv2.imencode(".jpg", img, [cv2.IMWRITE_JPEG_QUALITY, random.randint(55, 95)])
    return cv2.imdecode(buf, cv2.IMREAD_COLOR)


# ---------------------------------------------------------------- ana akis
def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--arka_plan", default="arka_planlar")
    ap.add_argument("--adet", type=int, default=300)
    ap.add_argument("--cikti", default="sentetik_qr")
    ap.add_argument("--tohum", type=int, default=42)
    ap.add_argument("--onek", default="sentetik", help="dosya adi oneki (Roboflow'da ayni adlar cakismasin)")
    ap.add_argument("--bos_oran", type=float, default=0.10,
                    help="QR icermeyen arka plan gorseli orani (yanlis alarmlari azaltir)")
    args = ap.parse_args()
    random.seed(args.tohum)
    np.random.seed(args.tohum)

    dosyalar = []
    for uz in ("*.jpg", "*.jpeg", "*.png"):
        dosyalar += glob.glob(os.path.join(args.arka_plan, "**", uz), recursive=True)
    print(f"Arka plan fotografi: {len(dosyalar)} (yoksa yapay zemin kullanilir)")

    bolumler = ["train"] * 70 + ["valid"] * 20 + ["test"] * 10
    for b in ("train", "valid", "test"):
        os.makedirs(os.path.join(args.cikti, b, "images"), exist_ok=True)
        os.makedirs(os.path.join(args.cikti, b, "labels"), exist_ok=True)

    sayac = {"train": 0, "valid": 0, "test": 0}
    toplam_qr = 0
    bos_gorsel = 0
    for i in range(args.adet):
        img = arka_plan_al(dosyalar)
        kutular = []
        qr_adedi = 0 if random.random() < args.bos_oran else random.choices([1, 2, 3], weights=[70, 22, 8])[0]
        for _ in range(qr_adedi):
            k = qr_yapistir(img, qr_uret(rastgele_metin()), kutular)
            if k:
                kutular.append(k)
        img = kamera_etkisi(img)

        bolum = bolumler[i % 100]
        ad = f"{args.onek}_{i:04d}"
        cv2.imwrite(os.path.join(args.cikti, bolum, "images", ad + ".jpg"), img)
        with open(os.path.join(args.cikti, bolum, "labels", ad + ".txt"), "w") as f:
            for x1, y1, x2, y2 in kutular:
                cx, cy = (x1 + x2) / 2 / GORSEL_BOYUT, (y1 + y2) / 2 / GORSEL_BOYUT
                w, h = (x2 - x1) / GORSEL_BOYUT, (y2 - y1) / GORSEL_BOYUT
                f.write(f"0 {cx:.6f} {cy:.6f} {w:.6f} {h:.6f}\n")
        sayac[bolum] += 1
        toplam_qr += len(kutular)
        bos_gorsel += (len(kutular) == 0)

    with open(os.path.join(args.cikti, "data.yaml"), "w", encoding="utf-8") as f:
        f.write("train: train/images\nval: valid/images\ntest: test/images\n\n")
        f.write(f"nc: 1\nnames: ['{SINIF_ADI}']\n")

    print(f"Bitti -> {args.cikti}/  |  train {sayac['train']}, valid {sayac['valid']}, "
          f"test {sayac['test']}  |  toplam {toplam_qr} QR etiketi  |  {bos_gorsel} bos arka plan")


if __name__ == "__main__":
    main()
