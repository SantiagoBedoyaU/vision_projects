"""Prepara el dataset de clasificacion de cinturon (con_cinturon / sin_cinturon).

Dos formatos de origen:
  --formato yolo      dataset de deteccion YOLO (Roboflow): recorta las cajas de clase.
      python scripts/preparar_cinturon.py datasets/cinturon_det datasets/cinturon_cls \
          --formato yolo --con seatbelt --sin no-seatbelt
      Los nombres de clase deben coincidir con los del data.yaml descargado.
  --formato carpetas  origen con una subcarpeta por clase: aplica YOLO26n (persona,
      conf 0.5) + recorte_torso (igual que la inferencia), dedup md5 + dHash entre
      particiones y reparto estratificado 70/15/15.
      python scripts/preparar_cinturon.py datasets/cinturon_hf_v2 datasets/cinturon_cls \
          --formato carpetas --con seatbelt --sin noseatbelt --semilla 0
"""
import argparse
import hashlib
import random
import sys
from pathlib import Path

import cv2

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))


def modo_yolo(args):
    import yaml

    origen, destino = Path(args.origen), Path(args.destino)
    nombres = yaml.safe_load((origen / "data.yaml").read_text(encoding="utf-8"))["names"]
    if isinstance(nombres, dict):
        nombres = [nombres[k] for k in sorted(nombres)]
    mapa = {args.con: "con_cinturon", args.sin: "sin_cinturon"}
    faltan = [n for n in mapa if n not in nombres]
    if faltan:
        raise SystemExit(f"Clases {faltan} no están en data.yaml. Disponibles: {nombres}")

    vistos, total = set(), 0
    for particion, salida in (("train", "train"), ("valid", "val"), ("test", "test")):
        for img_path in sorted((origen / particion / "images").glob("*")):
            etiqueta = origen / particion / "labels" / f"{img_path.stem}.txt"
            huella = hashlib.md5(img_path.read_bytes()).hexdigest()
            img = cv2.imread(str(img_path))
            if img is None or not etiqueta.exists() or huella in vistos:
                continue
            vistos.add(huella)
            h, w = img.shape[:2]
            for i, linea in enumerate(etiqueta.read_text().split("\n")):
                partes = linea.split()
                if len(partes) != 5 or nombres[int(partes[0])] not in mapa:
                    continue
                cx, cy, bw, bh = map(float, partes[1:])
                recorte = img[max(0, int((cy - bh / 2) * h)):int((cy + bh / 2) * h),
                              max(0, int((cx - bw / 2) * w)):int((cx + bw / 2) * w)]
                if recorte.size == 0:
                    continue
                carpeta = destino / salida / mapa[nombres[int(partes[0])]]
                carpeta.mkdir(parents=True, exist_ok=True)
                cv2.imwrite(str(carpeta / f"{img_path.stem}_{i}.jpg"), recorte)
                total += 1
    print(f"Recortes creados: {total}")
    for carpeta in sorted(destino.glob("*/*")):
        print(carpeta, len(list(carpeta.glob("*.jpg"))))


def dhash(img):
    """dHash 8x8 como entero de 64 bits."""
    g = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY) if img.ndim == 3 else img
    p = cv2.resize(g, (9, 8), interpolation=cv2.INTER_AREA)
    bits = (p[:, 1:] > p[:, :-1]).flatten()
    return int("".join("1" if b else "0" for b in bits), 2)


def modo_carpetas(args):
    from ultralytics import YOLO

    from src.detector import recorte_torso

    origen, destino = Path(args.origen), Path(args.destino)
    mapa = {args.con: "con_cinturon", args.sin: "sin_cinturon"}
    for n in mapa:
        if not (origen / n).is_dir():
            raise SystemExit(f"No existe la subcarpeta de clase: {origen / n}")
    modelo = YOLO(args.modelo)
    exts = {".png", ".jpg", ".jpeg", ".bmp", ".webp"}

    # 1) detectar persona y recortar torso
    items = {c: [] for c in mapa.values()}  # clase -> [(nombre, md5, crop, hash)]
    descartes = {c: 0 for c in mapa.values()}
    ilegibles = 0
    for nombre_clase, clase in mapa.items():
        rutas = sorted(p for p in (origen / nombre_clase).iterdir() if p.suffix.lower() in exts)
        for k, ruta in enumerate(rutas):
            img = cv2.imread(str(ruta))
            if img is None:
                ilegibles += 1
                continue
            r = modelo(img, classes=[0], conf=0.5, verbose=False)[0]
            personas = [(int(b[0]), int(b[1]), int(b[2]), int(b[3]), float(b[4]))
                        for b in r.boxes.data.tolist()]
            torso = recorte_torso(img, personas)
            if torso is None:
                descartes[clase] += 1
                continue
            h, w = torso.shape[:2]
            esc = args.lado / max(h, w)
            if esc < 1:
                torso = cv2.resize(torso, (max(1, round(w * esc)), max(1, round(h * esc))),
                                   interpolation=cv2.INTER_AREA)
            items[clase].append((ruta.stem, hashlib.md5(ruta.read_bytes()).hexdigest(),
                                 torso, dhash(torso)))
            if (k + 1) % 250 == 0:
                print(f"  {clase}: {k + 1}/{len(rutas)}", flush=True)

    # 2) reparto estratificado 70/15/15
    rng = random.Random(args.semilla)
    part = {"train": [], "val": [], "test": []}
    for clase, lista in items.items():
        lista = sorted(lista, key=lambda t: t[0])
        rng.shuffle(lista)
        n = len(lista)
        n_tr, n_va = round(0.70 * n), round(0.15 * n)
        for i, it in enumerate(lista):
            p = "train" if i < n_tr else "val" if i < n_tr + n_va else "test"
            part[p].append((clase,) + it)

    # 3) dedup: en cada particion se eliminan md5/dHash<=4 respecto a las anteriores
    #    (orden train -> val -> test): val y test pierden lo parecido a train (y test a val).
    quitados = {"train": 0, "val": 0, "test": 0}
    md5s, hashes, final = set(), [], {}
    for p in ("train", "val", "test"):
        conserva, nuevos = [], []
        locales_md5, locales_h = set(), []
        for clase, nombre, huella, crop, h in part[p]:
            dup = huella in md5s or huella in locales_md5
            if not dup:
                dup = any(bin(h ^ o).count("1") <= args.hamming for o in hashes + locales_h)
            if dup:
                quitados[p] += 1
                continue
            locales_md5.add(huella)
            locales_h.append(h)
            conserva.append((clase, nombre, crop))
        md5s |= locales_md5
        hashes += locales_h
        final[p] = conserva

    # 4) escribir
    for p, lista in final.items():
        for clase, nombre, crop in lista:
            carpeta = destino / p / clase
            carpeta.mkdir(parents=True, exist_ok=True)
            cv2.imwrite(str(carpeta / f"{nombre}.jpg"), crop, [cv2.IMWRITE_JPEG_QUALITY, 92])

    print("\nConteos finales (partición / clase):")
    for p in ("train", "val", "test"):
        for clase in mapa.values():
            print(f"  {p:5s} {clase:13s} {sum(1 for c, _, _ in final[p] if c == clase)}")
    print(f"Descartadas sin persona: {descartes}")
    print(f"Ilegibles: {ilegibles}")
    print(f"Duplicados / casi-duplicados eliminados (md5 o dHash<={args.hamming}) por partición: {quitados}")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("origen")
    ap.add_argument("destino")
    ap.add_argument("--formato", choices=["yolo", "carpetas"], default="yolo")
    ap.add_argument("--con", required=True, help="nombre de la clase con cinturon")
    ap.add_argument("--sin", required=True, help="nombre de la clase sin cinturon")
    ap.add_argument("--semilla", type=int, default=0)
    ap.add_argument("--modelo", default="models/yolo26n.pt")
    ap.add_argument("--lado", type=int, default=320, help="lado mayor maximo del jpg")
    ap.add_argument("--hamming", type=int, default=4)
    args = ap.parse_args()
    (modo_yolo if args.formato == "yolo" else modo_carpetas)(args)


if __name__ == "__main__":
    main()
