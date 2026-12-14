# -*- coding: utf-8 -*-
"""Construye datasets/cinturon_cls_v2 (T9b): copia de cinturon_cls + recortes de torso reales + aumentos.

- Copia de archivos (sin symlinks) de datasets/cinturon_cls.
- Añade a train/con_cinturon el recorte de torso (recorte_torso de src/detector.py, persona YOLO26n
  conf 0.5, lado mayor <= 320) de las fotos de datasets/cinturon_real_check/valid/images (+ 2 variantes
  ligeras: volteo horizontal y brillo/contraste).
- Aumento de dominio: 1 copia extra con jitter fuerte (brillo/contraste/saturación, desenfoque, ruido,
  escala de grises ocasional) de CADA imagen sintética de train, en ambas clases (no introduce sesgo de clase).
- NUNCA usa datasets/cinturon_real_check/test (evaluación limpia).
"""
import random
import shutil
import sys
from pathlib import Path

import cv2
import numpy as np

RAIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ))
from src.detector import recorte_torso  # noqa: E402

EXT = {".jpg", ".jpeg", ".png", ".bmp", ".webp"}
LADO_MAX = 320


def reducir(img):
    h, w = img.shape[:2]
    m = max(h, w)
    if m > LADO_MAX:
        e = LADO_MAX / m
        img = cv2.resize(img, (max(1, int(w * e)), max(1, int(h * e))), interpolation=cv2.INTER_AREA)
    return img


def jitter_fuerte(img, rng):
    f = img.astype(np.float32)
    f = f * rng.uniform(0.55, 1.5) + rng.uniform(-40, 40)
    hsv = cv2.cvtColor(np.clip(f, 0, 255).astype(np.uint8), cv2.COLOR_BGR2HSV).astype(np.float32)
    hsv[..., 1] *= rng.uniform(0.3, 1.5)
    hsv[..., 0] = (hsv[..., 0] + rng.uniform(-8, 8)) % 180
    f = cv2.cvtColor(np.clip(hsv, 0, 255).astype(np.uint8), cv2.COLOR_HSV2BGR).astype(np.float32)
    if rng.random() < 0.5:
        k = rng.choice([3, 5, 7])
        f = cv2.GaussianBlur(f, (k, k), 0)
    if rng.random() < 0.6:
        f = f + np.random.default_rng(int(rng.random() * 1e9)).normal(0, rng.uniform(3, 14), f.shape)
    if rng.random() < 0.15:
        g = cv2.cvtColor(np.clip(f, 0, 255).astype(np.uint8), cv2.COLOR_BGR2GRAY)
        f = cv2.cvtColor(g, cv2.COLOR_GRAY2BGR).astype(np.float32)
    ok, buf = cv2.imencode(".jpg", np.clip(f, 0, 255).astype(np.uint8), [cv2.IMWRITE_JPEG_QUALITY, int(rng.integers(35, 90))])
    return cv2.imdecode(buf, cv2.IMREAD_COLOR)


def main():
    from ultralytics import YOLO
    rng = np.random.default_rng(42)
    origen = RAIZ / "datasets" / "cinturon_cls"
    destino = RAIZ / "datasets" / "cinturon_cls_v2"
    if destino.exists():
        shutil.rmtree(destino)
    for split in ("train", "val", "test"):
        for c in ("con_cinturon", "sin_cinturon"):
            (destino / split / c).mkdir(parents=True)
            for p in (origen / split / c).iterdir():
                if p.suffix.lower() in EXT:
                    shutil.copyfile(p, destino / split / c / p.name)
    # aumentos sintéticos
    n_aug = 0
    for c in ("con_cinturon", "sin_cinturon"):
        for p in sorted((origen / "train" / c).iterdir()):
            if p.suffix.lower() not in EXT:
                continue
            img = cv2.imread(str(p))
            if img is None:
                continue
            cv2.imwrite(str(destino / "train" / c / f"aug_{p.stem}.jpg"), jitter_fuerte(img, rng))
            n_aug += 1
    # reales (solo valid)
    yolo = YOLO(str(RAIZ / "models" / "yolo26n.pt"))
    carpeta = RAIZ / "datasets" / "cinturon_real_check" / "valid" / "images"
    ok = fallo = 0
    for p in sorted(carpeta.iterdir()):
        if p.suffix.lower() not in (".jpg", ".jpeg", ".png"):
            continue
        frame = cv2.imread(str(p))
        if frame is None:
            continue
        r = yolo(frame, classes=[0], conf=0.5, verbose=False)[0]
        personas = [(*map(int, b.xyxy[0].tolist()), float(b.conf[0])) for b in r.boxes]
        torso = recorte_torso(frame, personas)
        if torso is None:
            fallo += 1
            continue
        torso = reducir(torso)
        d = destino / "train" / "con_cinturon"
        cv2.imwrite(str(d / f"real_{p.stem}.jpg"), torso)
        cv2.imwrite(str(d / f"real_{p.stem}_flip.jpg"), cv2.flip(torso, 1))
        v = np.clip(torso.astype(np.float32) * rng.uniform(0.7, 1.3) + rng.uniform(-20, 20), 0, 255).astype(np.uint8)
        cv2.imwrite(str(d / f"real_{p.stem}_br.jpg"), v)
        ok += 1
    print(f"aumentos sintéticos: {n_aug}; reales con torso: {ok}; sin persona: {fallo}")
    for split in ("train", "val", "test"):
        for c in ("con_cinturon", "sin_cinturon"):
            print(split, c, sum(1 for _ in (destino / split / c).iterdir()))


if __name__ == "__main__":
    main()
