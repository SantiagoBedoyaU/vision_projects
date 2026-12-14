"""Descarga YOLO26n, YOLO26n-cls y el modelo facial en la carpeta models/.

Cada descarga va a un .part, se valida el tamaño esperado y se mueve con os.replace.
"""
import os
import sys
import urllib.request
from pathlib import Path

from ultralytics.utils.downloads import attempt_download_asset

ROSTRO = ("https://huggingface.co/litert-community/MediaPipe-FaceLandmarker/"
          "resolve/main/face_landmarker.task")
ROSTRO_ESPEJO = ("https://storage.googleapis.com/mediapipe-models/face_landmarker/"
                 "face_landmarker/float16/latest/face_landmarker.task")
TAMANOS = {"face_landmarker.task": 3758596, "yolo26n.pt": 5544453, "yolo26n-cls.pt": 5786434}
TIMEOUT = 30
UA = "descargar-modelos/1.0"


def bajar(url, destino):
    req = urllib.request.Request(url, headers={"User-Agent": UA})
    with urllib.request.urlopen(req, timeout=TIMEOUT) as r, open(destino, "wb") as f:
        while True:
            bloque = r.read(1 << 16)
            if not bloque:
                break
            f.write(bloque)


def validar_y_mover(parcial, final, esperado):
    tam = parcial.stat().st_size
    if tam != esperado:
        parcial.unlink(missing_ok=True)
        raise RuntimeError(f"{final.name}: tamaño {tam} B distinto del esperado {esperado} B")
    os.replace(parcial, final)


def main():
    Path("models").mkdir(exist_ok=True)
    errores = []
    for huerfano in Path("models").glob("*.part"):
        huerfano.unlink()
    destino = Path("models/face_landmarker.task")
    if not destino.exists():
        print("Descargando modelo facial...")
        parcial = destino.with_name(destino.name + ".part")
        for url in (ROSTRO, ROSTRO_ESPEJO):
            try:
                bajar(url, parcial)
                validar_y_mover(parcial, destino, TAMANOS[destino.name])
                break
            except Exception as e:
                print(f"Fallo {url} ({e}); probando siguiente origen...")
                parcial.unlink(missing_ok=True)
        else:
            errores.append(destino.name)
    for nombre in ("yolo26n.pt", "yolo26n-cls.pt"):
        final = Path("models", nombre)
        if final.exists():
            continue
        print(f"Descargando {nombre}...")
        try:
            # ultralytics decide la URL por el nombre del archivo: se descarga a su destino y,
            # si el tamaño no coincide, se borra; no queda un archivo corrupto en models/.
            attempt_download_asset(str(final))
            if not final.exists():
                raise RuntimeError("descarga sin archivo")
            tam = final.stat().st_size
            if tam != TAMANOS[nombre]:
                final.unlink()
                raise RuntimeError(f"tamaño {tam} B distinto del esperado {TAMANOS[nombre]} B")
        except Exception as e:
            print(f"Fallo {nombre}: {e}")
            errores.append(nombre)
    for nombre, esperado in TAMANOS.items():
        ruta = Path("models", nombre)
        if ruta.exists():
            tam = ruta.stat().st_size
            estado = "OK" if tam == esperado else f"TAMAÑO INESPERADO (esperado {esperado})"
            print(ruta, estado, tam, "bytes")
        else:
            print(ruta, "FALTA")
    return 1 if errores else 0


if __name__ == "__main__":
    sys.exit(main())
