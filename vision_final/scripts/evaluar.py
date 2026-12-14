"""Compara eventos detectados con anotaciones hechas por una persona.

anotaciones.csv: video,evento,inicio,fin          (segundos)
detectados.csv:  video,segundo,evento
Uso: python scripts/evaluar.py evaluacion/anotaciones.csv evaluacion/detectados.csv \
         --minutos 20 [--config config.yaml]
"""
import argparse
import csv

import yaml


def comparar(anotados, detectados, duraciones, margen=1.0):
    """Cada anotacion admite una deteccion; las sobrantes son falsas alarmas."""
    usadas, resultado = set(), {}
    for a in anotados:
        inicio, fin, ev = float(a["inicio"]), float(a["fin"]), a["evento"]
        if fin - inicio < duraciones[ev]:
            continue  # demasiado corto para exigir alerta
        r = resultado.setdefault(ev, {"total": 0, "aciertos": 0, "demoras": []})
        r["total"] += 1
        for i, d in enumerate(detectados):
            t = float(d["segundo"])
            if (i not in usadas and d["video"] == a["video"] and d["evento"] == ev
                    and inicio <= t <= fin + margen):
                usadas.add(i)
                r["aciertos"] += 1
                r["demoras"].append(t - inicio - duraciones[ev])
                break
    return resultado, len(detectados) - len(usadas)


def leer(ruta):
    with open(ruta, newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("anotaciones")
    ap.add_argument("detectados")
    ap.add_argument("--minutos", type=float, required=True, help="minutos totales de video")
    ap.add_argument("--config", default="config.yaml", help="archivo de configuración")
    args = ap.parse_args()
    with open(args.config, encoding="utf-8") as f:
        duraciones = {n: e["duracion"] for n, e in yaml.safe_load(f)["eventos"].items()}
    res, falsas = comparar(leer(args.anotaciones), leer(args.detectados), duraciones)
    for ev, r in res.items():
        demora = max(r["demoras"], default=float("nan"))
        print(f"{ev:13s} {r['aciertos']}/{r['total']} = {r['aciertos'] / r['total']:.0%}"
              f"   demora extra maxima: {demora:.2f} s")
    print(f"Falsas alarmas: {falsas}  ({falsas / args.minutos * 5:.2f} cada 5 min)")
