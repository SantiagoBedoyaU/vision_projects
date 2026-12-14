"""Evaluación a nivel de fotograma con imágenes fijas etiquetadas.

Uso: python scripts/evaluar_fotogramas.py --modo mendeley [--limite N]
Solo uso local: las imágenes de Mendeley muestran personas reales, no se publican.
Umbrales del config.yaml sin tocar; el giro se mide con base 0 (sin calibración).
"""
import argparse
import json
import sys
from collections import defaultdict
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ))

import cv2  # noqa: E402
import yaml  # noqa: E402

from src.detector import Detector  # noqa: E402
from src.rostro import Rostro  # noqa: E402

CARPETA = RAIZ / "datasets" / "mendeley_driver_risk" / "extraido" / "Images_Labels"
FRASE = "videos construidos con imágenes fijas; no sustituyen la evaluación §12"


def clases_de(txt):
    """Conjunto de clases (enteros) de un archivo de etiquetas YOLO."""
    lineas = Path(txt).read_text().split("\n")
    return {int(l.split()[0]) for l in lineas if l.strip()}


def indice_mendeley(carpeta=CARPETA):
    """Devuelve (nombres, imagenes_una_clase, total, con_varias_clases)."""
    nombres = [l.strip() for l in (carpeta / "classes.txt").read_text().split("\n") if l.strip()]
    una, total, varias = defaultdict(list), 0, 0
    for jpg in sorted(carpeta.glob("*.jpg")):
        txt = jpg.with_suffix(".txt")
        if not txt.exists():
            continue
        total += 1
        c = clases_de(txt)
        if len(c) == 1:
            una[nombres[next(iter(c))]].append(jpg)
        else:
            varias += 1
    return nombres, una, total, varias


def porcentaje(a, n):
    return None if n == 0 else round(100.0 * a / n, 1)


def modo_mendeley(args):
    with open(RAIZ / "config.yaml", encoding="utf-8") as f:
        cfg = yaml.safe_load(f)
    um = cfg["umbrales"]
    nombres, una, total, varias = indice_mendeley()
    detector = Detector(cfg)
    stats = {n: dict(n=0, celular=0, rostro=0, con_rostro_parpadeo=0, parpadeo_alto=0,
                     giro_abs=[], parpadeos=[]) for n in nombres}
    for nombre in nombres:
        imgs = una.get(nombre, [])[: args.limite or None]
        for i, ruta in enumerate(imgs):
            frame = cv2.imread(str(ruta))
            if frame is None:
                continue
            s = stats[nombre]
            s["n"] += 1
            if detector.detectar(frame)["celular"]:
                s["celular"] += 1
            rostro = Rostro(cfg["modelos"]["rostro"])  # nuevo cada vez: sin seguimiento previo
            try:
                cara = rostro.analizar(frame, 0.0)
            finally:
                rostro.cerrar()
            if cara:
                s["rostro"] += 1
                s["giro_abs"].append(abs(cara["giro"]))
                s["parpadeos"].append(cara["parpadeo"])
            if (i + 1) % 25 == 0:
                print(f"  {nombre}: {i + 1}/{len(imgs)}", flush=True)

    res = {"advertencia": "imágenes fijas de Mendeley (cámara lateral, rostros reales sin "
                          "anonimizar); giro con base 0 sin calibración; umbrales del config "
                          "sin tocar; solo imágenes con una sola clase; " + FRASE,
           "umbrales": {"ojo_cerrado": um["ojo_cerrado"], "giro_grados": um["giro_grados"],
                        "confianza_celular": cfg["confianza"]["celular"]},
           "total_imagenes": total, "imagenes_con_varias_clases_excluidas": varias,
           "por_clase": {}}
    for nombre, s in stats.items():
        n, r = s["n"], s["rostro"]
        e = {"n": n, "n_celular_detectado": s["celular"],
             "pct_celular_detectado": porcentaje(s["celular"], n),
             "n_rostro": r, "pct_rostro": porcentaje(r, n)}
        if nombre == "microsueno":
            a = sum(p > um["ojo_cerrado"] for p in s["parpadeos"])
            e.update(n_parpadeo_mayor_umbral=a, pct_parpadeo_mayor_umbral_con_rostro=porcentaje(a, r))
        if nombre == "distraccion":
            a = sum(g > um["giro_grados"] for g in s["giro_abs"])
            e.update(n_giro_mayor_umbral=a, pct_giro_mayor_umbral_con_rostro=porcentaje(a, r))
        if s["giro_abs"]:
            g = sorted(s["giro_abs"])
            e["giro_abs_mediana"] = round(g[len(g) // 2], 1)
        res["por_clase"][nombre] = e
    fp_n = sum(stats[n]["n"] for n in nombres if n != "uso_celular")
    fp_a = sum(stats[n]["celular"] for n in nombres if n != "uso_celular")
    res["celular_falsos_positivos_otras_clases"] = {"n": fp_n, "detectados": fp_a,
                                                    "pct": porcentaje(fp_a, fp_n)}
    destino = RAIZ / "evaluacion" / "fotogramas_mendeley.json"
    destino.parent.mkdir(exist_ok=True)
    destino.write_text(json.dumps(res, indent=2, ensure_ascii=False), encoding="utf-8")
    print(json.dumps(res, indent=2, ensure_ascii=False))
    print(f"Guardado en {destino}")


def modo_cinturon_real(args):
    """Fotos reales solo con cinturón: cuenta False (correcto), True (falsa alarma) y None."""
    with open(RAIZ / "config.yaml", encoding="utf-8") as f:
        cfg = yaml.safe_load(f)
    cfg["modelos"]["cinturon"] = str(RAIZ / "models" / "cinturon.pt")
    detector = Detector(cfg)
    base = RAIZ / "datasets" / "cinturon_real_check"
    conteo = {"false_correcto_con_cinturon": 0, "true_falsa_sin_cinturon": 0, "none_no_determinado": 0}
    por_particion = {}
    excluir = set()
    if args.excluir_archivo:
        datos = json.loads(Path(args.excluir_archivo).read_text(encoding="utf-8"))
        excluir = set(datos["excluir_test"] if isinstance(datos, dict) else datos)
    for part in args.splits:
        if part == "valid":
            por_particion[part] = {"nota": "usada en entrenamiento (v2); no suma al agregado"}
            continue
        c = dict.fromkeys(conteo, 0)
        imgs = sorted(p for p in (base / part / "images").iterdir()
                      if p.suffix.lower() in (".jpg", ".jpeg", ".png") and p.name not in excluir)
        for ruta in imgs[: args.limite or None]:
            frame = cv2.imread(str(ruta))
            if frame is None:
                continue
            r = detector.sin_cinturon(frame, detector.detectar(frame)["persona"])
            if r is None:
                c["none_no_determinado"] += 1
            elif r:
                c["true_falsa_sin_cinturon"] += 1
            else:
                c["false_correcto_con_cinturon"] += 1
        c["n"] = sum(c.values())
        por_particion[part] = c
        for k in conteo:
            conteo[k] += c[k]
    n = sum(conteo.values())
    det = conteo["false_correcto_con_cinturon"] + conteo["true_falsa_sin_cinturon"]
    res = {"advertencia": "Solo fotos reales POSITIVAS (con cinturón): mide la tasa de falsas "
                          "'sin cinturón'; sin negativos reales no se mide la sensibilidad. "
                          "Dominio distinto del entrenamiento (sintético IA). " + FRASE,
           "n": n, "conteos": conteo,
           "pct": {k: porcentaje(v, n) for k, v in conteo.items()},
           "pct_falsa_alarma_sobre_determinados": porcentaje(conteo["true_falsa_sin_cinturon"], det),
           "por_particion": por_particion, "splits_evaluados": list(args.splits)}
    res["nota"] = ("v2: las fotos de valid se usaron en el entrenamiento; solo test es "
                   "evaluación limpia y es lo único que suma al agregado.")
    if excluir:
        res["excluidas_por_fuga"] = sorted(excluir)
    destino = Path(args.salida) if args.salida else RAIZ / "evaluacion" / "cinturon_real_check.json"
    if not destino.is_absolute():
        destino = RAIZ / destino
    destino.parent.mkdir(exist_ok=True)
    destino.write_text(json.dumps(res, indent=2, ensure_ascii=False), encoding="utf-8")
    print(json.dumps(res, indent=2, ensure_ascii=False))
    print(f"Guardado en {destino}")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--modo", required=True, choices=["mendeley", "cinturon_real"])
    ap.add_argument("--splits", nargs="+", default=["test"], choices=["test", "valid"],
                    help="particiones de cinturon_real_check (modo cinturon_real); valid se "
                         "usó en entrenamiento (v2) y no se suma")
    ap.add_argument("--excluir-archivo", default=None,
                    help="JSON con 'excluir_test' (nombres de foto de test a omitir)")
    ap.add_argument("--salida", default=None, help="JSON de salida (modo cinturon_real)")
    ap.add_argument("--limite", type=int, default=0, help="máximo de imágenes por clase (0 = todas)")
    args = ap.parse_args()
    (modo_mendeley if args.modo == "mendeley" else modo_cinturon_real)(args)


if __name__ == "__main__":
    main()
