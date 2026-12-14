"""Mide cuánto tarda una clasificación de la CNN según los hilos que se le den.

Cada configuración corre en un proceso Python nuevo (los hilos de TensorFlow se
fijan al importarlo). Sirve para decidir `config.hilos_inferencia` y la afinidad
de núcleos de `reto/inferencia.py` en el PC donde se va a correr la demo.

    uv run python tools/medir_hilos.py
    uv run python tools/medir_hilos.py --hilos 1 2 4 8 --repeticiones 10
"""

from __future__ import annotations

import argparse
import os
import subprocess
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]

PRUEBA = """
import sys, time
import numpy as np
sys.path.insert(0, r"{raiz}")
from reto.config import Config
from reto import clasificador as c
cfg = Config()
modelo = c.cargar_modelo(cfg)
x = np.random.rand(1, 224, 224, 3).astype(np.float32)
modelo(x, training=False).numpy()
ts = []
for _ in range({n}):
    t = time.perf_counter()
    modelo(x, training=False).numpy()
    ts.append((time.perf_counter() - t) * 1000)
ts.sort()
print("RESULTADO", round(ts[len(ts) // 2]), round(ts[0]), round(ts[-1]))
"""


def medir(entorno: dict[str, str], repeticiones: int, limite_s: int) -> str:
    env = {**os.environ, **entorno, "PYTHONUNBUFFERED": "1"}
    codigo = PRUEBA.format(raiz=str(RAIZ), n=repeticiones)
    try:
        salida = subprocess.run([sys.executable, "-c", codigo], env=env, cwd=RAIZ,
                                capture_output=True, text=True, timeout=limite_s).stdout
    except subprocess.TimeoutExpired:
        return "timeout"
    for linea in salida.splitlines():
        if linea.startswith("RESULTADO"):
            _, mediana, minimo, maximo = linea.split()
            return f"{mediana:>6} ms  (min {minimo}, max {maximo})"
    return "falló"


def main() -> int:
    parser = argparse.ArgumentParser(description="Tiempo de la CNN según hilos.")
    parser.add_argument("--hilos", type=int, nargs="*", default=[1, 2, 4, 6, 10])
    parser.add_argument("--repeticiones", type=int, default=6)
    parser.add_argument("--limite", type=int, default=240, help="segundos máximos por configuración")
    argumentos = parser.parse_args()

    casos = [("por defecto de TensorFlow", {})]
    for n in argumentos.hilos:
        casos.append((f"intra-op={n}, inter-op=1", {
            "TF_NUM_INTRAOP_THREADS": str(n), "TF_NUM_INTEROP_THREADS": "1",
            "OMP_NUM_THREADS": str(n)}))
    casos.append(("oneDNN desactivado", {"TF_ENABLE_ONEDNN_OPTS": "0"}))

    print(f"CPU lógicos: {os.cpu_count()}")
    for nombre, entorno in casos:
        print(f"{nombre:<30} {medir(entorno, argumentos.repeticiones, argumentos.limite)}", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
