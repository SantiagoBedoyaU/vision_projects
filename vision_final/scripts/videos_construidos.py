"""Construye videos mp4 640x480 a 30 fps concatenando imágenes fijas de Mendeley.

Uso: python scripts/videos_construidos.py [--videos 4] [--ciclos 3] [--semilla 7]
Escribe videos/construidos/*.mp4 y evaluacion/construidos/anotaciones.csv.
Solo uso local (rostros reales). Videos construidos con imágenes fijas; no sustituyen la
evaluación §12.
"""
import argparse
import csv
import random
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ))

import cv2  # noqa: E402
import numpy as np  # noqa: E402

from scripts.evaluar_fotogramas import indice_mendeley  # noqa: E402

W, H, FPS = 640, 480, 30
# clase de imagen: (duración mínima, máxima, evento anotado o None)
SEGMENTOS = {"neutral": (8, 15, None), "uso_celular": (3, 5, "celular"),
             "microsueno": (4, 4, "microsueno"), "distraccion": (5, 5, "mirada"),
             "negro": (5, 5, "ausente")}


def preparar(ruta):
    """Imagen 16:9 a 640x480 con barras negras arriba y abajo (sin deformar)."""
    img = cv2.imread(str(ruta))
    nuevo_h = int(round(img.shape[0] * W / img.shape[1]))
    img = cv2.resize(img, (W, nuevo_h), interpolation=cv2.INTER_AREA)
    lienzo = np.zeros((H, W, 3), np.uint8)
    y0 = (H - nuevo_h) // 2
    lienzo[y0:y0 + nuevo_h] = img
    return lienzo


def uuid_de(ruta):
    return ruta.stem.rsplit("_", 1)[0]


def elegir(pool, usados_video, usadas):
    """Imagen no usada, de un uuid aún no usado en este video si se puede."""
    libres = [p for p in pool if p not in usadas]
    nuevos = [p for p in libres if uuid_de(p) not in usados_video]
    return random.choice(nuevos or libres)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--videos", type=int, default=4)
    ap.add_argument("--ciclos", type=int, default=3)
    ap.add_argument("--semilla", type=int, default=7)
    args = ap.parse_args()
    random.seed(args.semilla)
    _, una, _, _ = indice_mendeley()
    salida = RAIZ / "videos" / "construidos"
    salida.mkdir(parents=True, exist_ok=True)
    (RAIZ / "evaluacion" / "construidos").mkdir(parents=True, exist_ok=True)
    usadas, filas, total_s, uso = set(), [], 0.0, []

    for v in range(1, args.videos + 1):
        nombre = f"construido_{v:02d}.mp4"
        orden = []
        for _ in range(args.ciclos):
            ciclo = list(SEGMENTOS)
            random.shuffle(ciclo)
            orden += ciclo
        esc = cv2.VideoWriter(str(salida / nombre), cv2.VideoWriter_fourcc(*"mp4v"), FPS, (W, H))
        t, uuids = 0.0, set()
        for clase in orden:
            lo, hi, evento = SEGMENTOS[clase]
            dur = float(random.randint(lo, hi))
            if clase == "negro":
                cuadro, fuente = np.zeros((H, W, 3), np.uint8), "negro"
            else:
                ruta = elegir(una[clase], uuids, usadas)
                usadas.add(ruta)
                uuids.add(uuid_de(ruta))
                cuadro, fuente = preparar(ruta), ruta.name
            for _ in range(int(dur * FPS)):
                esc.write(cuadro)
            if evento:
                filas.append((nombre, evento, f"{t:.2f}", f"{t + dur:.2f}"))
            uso.append((nombre, clase, fuente, t, dur))
            t += dur
        esc.release()
        total_s += t
        print(f"{nombre}: {t:.0f} s, {len(orden)} segmentos, {len(uuids)} uuid distintos")

    with open(RAIZ / "evaluacion" / "construidos" / "anotaciones.csv", "w", newline="",
              encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["video", "evento", "inicio", "fin"])
        w.writerows(filas)
    with open(RAIZ / "evaluacion" / "construidos" / "segmentos.csv", "w", newline="",
              encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["video", "clase", "imagen", "inicio", "duracion"])
        w.writerows(uso)
    print(f"Total {total_s:.0f} s = {total_s / 60:.2f} min; {len(filas)} anotaciones")


if __name__ == "__main__":
    main()
