"""Procesa cada video de una carpeta y junta los eventos en un CSV.

Uso: python scripts/unir_detectados.py [--carpeta videos/prueba]
         [--salida evaluacion/detectados.csv] [--config config.yaml]
Si un video falla se registra, se sigue con los demás, el CSV se escribe con lo logrado
y el código de salida es 1.
"""
import argparse
import csv
import subprocess
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ))

import yaml  # noqa: E402


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--carpeta", default="videos/prueba")
    ap.add_argument("--salida", default="evaluacion/detectados.csv")
    ap.add_argument("--config", default="config.yaml")
    args = ap.parse_args()

    with open(args.config, encoding="utf-8") as f:
        salida_dir = Path(yaml.safe_load(f)["salida"])

    videos = sorted(Path(args.carpeta).glob("*.mp4"))
    if not videos:
        print(f"No hay videos .mp4 en {args.carpeta}; se escribe solo la cabecera.")

    filas, fallos = [], []
    for video in videos:
        antes = set(salida_dir.glob("*/eventos.csv"))
        try:
            subprocess.run([sys.executable, str(RAIZ / "main.py"), "--video", str(video),
                            "--sin-ventana", "--silencio", "--config", args.config],
                           check=True)
            nuevos = set(salida_dir.glob("*/eventos.csv")) - antes
            if len(nuevos) != 1:
                raise RuntimeError("no se encontró el registro de eventos")
            with open(nuevos.pop(), newline="", encoding="utf-8") as f:
                filas += [(video.name, r["segundo"], r["evento"]) for r in csv.DictReader(f)]
        except Exception as e:  # noqa: BLE001
            print(f"ERROR en {video.name}: {e}", file=sys.stderr)
            fallos.append(video.name)

    destino = Path(args.salida)
    destino.parent.mkdir(parents=True, exist_ok=True)
    with open(destino, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["video", "segundo", "evento"])
        w.writerows(filas)
    print(f"{len(filas)} eventos en {destino}")
    if fallos:
        print(f"Videos con fallo ({len(fallos)}): {', '.join(fallos)}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
