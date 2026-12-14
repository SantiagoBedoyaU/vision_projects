# -*- coding: utf-8 -*-
"""Busca fuga train/test entre las fotos reales de cinturón.

Compara (dHash 8x8, Hamming <= 8, y md5) los torsos real_* de datasets/cinturon_cls_v2/train/con_cinturon
con el torso de cada foto de datasets/cinturon_real_check/test (mismo recorte que anadir_reales_cinturon.py),
y además las fotos completas de test contra las de valid. Si hay coincidencias escribe
evaluacion/fuga_real_check.json (con 'excluir_test': nombres de foto de test).
"""
import hashlib
import json
import sys
from pathlib import Path

import cv2

RAIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ))
from scripts.anadir_reales_cinturon import reducir  # noqa: E402
from src.detector import recorte_torso  # noqa: E402

UMBRAL = 8


def dhash(img):
    g = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY) if img.ndim == 3 else img
    p = cv2.resize(g, (9, 8), interpolation=cv2.INTER_AREA)
    bits = (p[:, 1:] > p[:, :-1]).flatten()
    return int("".join("1" if b else "0" for b in bits), 2)


def ham(a, b):
    return bin(a ^ b).count("1")


def md5(ruta):
    return hashlib.md5(Path(ruta).read_bytes()).hexdigest()


def main():
    from ultralytics import YOLO
    yolo = YOLO(str(RAIZ / "models" / "yolo26n.pt"))
    train = sorted(p for p in (RAIZ / "datasets/cinturon_cls_v2/train/con_cinturon").glob("real_*.jpg")
                   if not p.stem.endswith(("_flip", "_br")))
    tr = []
    for p in train:
        im = cv2.imread(str(p))
        tr.append((p.name, dhash(im), md5(p), dhash(cv2.flip(im, 1))))
    print(f"torsos reales de train (sin variantes): {len(tr)}")
    test = sorted((RAIZ / "datasets/cinturon_real_check/test/images").glob("*.jpg"))
    valid = sorted((RAIZ / "datasets/cinturon_real_check/valid/images").glob("*.jpg"))
    vh = [(p.name, dhash(cv2.imread(str(p))), md5(p)) for p in valid]
    coinc, sin_torso = [], 0
    for p in test:
        fr = cv2.imread(str(p))
        r = yolo(fr, classes=[0], conf=0.5, verbose=False)[0]
        pers = [(*map(int, b.xyxy[0].tolist()), float(b.conf[0])) for b in r.boxes]
        torso = recorte_torso(fr, pers)
        hits = []
        if torso is None:
            sin_torso += 1
        else:
            torso = reducir(torso)
            h = dhash(torso)
            tmd5 = hashlib.md5(cv2.imencode(".jpg", torso)[1].tobytes()).hexdigest()
            for nombre, hd, m5, hf in tr:
                d = min(ham(h, hd), ham(h, hf))
                if d <= UMBRAL or tmd5 == m5:
                    hits.append({"tipo": "torso_train", "con": nombre, "hamming": d, "md5_igual": tmd5 == m5})
        hf_ = dhash(fr)
        mf = md5(p)
        for nombre, hd, m5 in vh:
            d = ham(hf_, hd)
            if d <= UMBRAL or mf == m5:
                hits.append({"tipo": "foto_valid", "con": nombre, "hamming": d, "md5_igual": mf == m5})
        if hits:
            coinc.append({"test": p.name, "coincidencias": hits})
    print(f"test: {len(test)} fotos, sin torso: {sin_torso}; con coincidencia: {len(coinc)}")
    for c in coinc:
        print(" ", c["test"], [(h["tipo"], h["con"], h["hamming"]) for h in c["coincidencias"]][:3])
    if coinc:
        out = RAIZ / "evaluacion" / "fuga_real_check.json"
        out.write_text(json.dumps({"umbral_hamming": UMBRAL, "n_test": len(test),
                                   "n_con_fuga": len(coinc),
                                   "excluir_test": [c["test"] for c in coinc],
                                   "detalle": coinc}, indent=2, ensure_ascii=False), encoding="utf-8")
        print("Guardado en", out)
    return 0


if __name__ == "__main__":
    sys.exit(main())
