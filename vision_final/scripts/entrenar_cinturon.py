# -*- coding: utf-8 -*-
"""Entrena el clasificador de cinturón (YOLO26n-cls) y evalúa en el split test.

Las métricas son sobre imágenes sintéticas: no demuestran funcionamiento en montaje real.
"""
import argparse
import json
import shutil
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
CLASES = ["con_cinturon", "sin_cinturon"]
EXTENSIONES = {".jpg", ".jpeg", ".png", ".bmp", ".webp"}


def rel(p) -> str:
    """Ruta relativa al proyecto (sin nombre de usuario), con barras /."""
    p = Path(p)
    try:
        return p.resolve().relative_to(RAIZ).as_posix()
    except ValueError:
        return p.name


def contar(datos: Path) -> dict:
    n = {}
    for split in ("train", "val", "test"):
        n[split] = {}
        for c in CLASES:
            carpeta = datos / split / c
            n[split][c] = sum(1 for p in carpeta.glob("*") if p.suffix.lower() in EXTENSIONES)
    return n


def evaluar_test(modelo, datos: Path, device: str) -> dict:
    """Matriz de confusión 2x2 (filas = real, columnas = predicho) sobre el split test."""
    nombres = modelo.names
    matriz = [[0, 0], [0, 0]]
    for i, clase in enumerate(CLASES):
        archivos = sorted(p for p in (datos / "test" / clase).glob("*") if p.suffix.lower() in EXTENSIONES)
        for ini in range(0, len(archivos), 32):
            lote = [str(p) for p in archivos[ini:ini + 32]]
            for r in modelo.predict(lote, device=device, verbose=False):
                pred = nombres[int(r.probs.top1)]
                matriz[i][CLASES.index(pred)] += 1
    n_por_clase = {c: sum(matriz[i]) for i, c in enumerate(CLASES)}
    total = sum(n_por_clase.values())
    aciertos = matriz[0][0] + matriz[1][1]
    tp = matriz[1][1]
    fp = matriz[0][1]
    fn = matriz[1][0]
    return {
        "top1": aciertos / total if total else None,
        "precision_sin_cinturon": tp / (tp + fp) if (tp + fp) else None,
        "sensibilidad_sin_cinturon": tp / (tp + fn) if (tp + fn) else None,
        "matriz_confusion": {"orden_clases": CLASES, "filas": "real", "columnas": "predicho", "matriz": matriz},
        "n_por_clase_test": n_por_clase,
        "n_test": total,
        "indices_modelo": None,
    }


def main() -> int:
    ap = argparse.ArgumentParser(description="Entrena el clasificador de cinturón")
    ap.add_argument("--datos", default="datasets/cinturon_cls")
    ap.add_argument("--epocas", type=int, default=50)
    ap.add_argument("--paciencia", type=int, default=10)
    ap.add_argument("--horas", type=float, default=1.0)
    ap.add_argument("--batch", type=int, default=32)
    ap.add_argument("--workers", type=int, default=4)
    ap.add_argument("--device", default="cpu")
    ap.add_argument("--salida-modelo", default="models/cinturon.pt")
    ap.add_argument("--salida-metricas", default="evaluacion/metricas_cinturon.json")
    args = ap.parse_args()

    from ultralytics import YOLO

    datos = Path(args.datos)
    if not datos.is_absolute():
        datos = RAIZ / datos
    n = contar(datos)
    print("Imágenes por partición:", json.dumps(n, ensure_ascii=False))

    modelo = YOLO(str(RAIZ / "models" / "yolo26n-cls.pt"))
    resultado = modelo.train(
        data=str(datos), epochs=args.epocas, patience=args.paciencia, time=args.horas,
        imgsz=224, batch=args.batch, workers=args.workers, device=args.device,
        project=str(RAIZ / "runs"), name="cinturon", exist_ok=False,
    )
    save_dir = Path(getattr(resultado, "save_dir", None) or modelo.trainer.save_dir)
    mejor = save_dir / "weights" / "best.pt"
    destino = Path(args.salida_modelo)
    if not destino.is_absolute():
        destino = RAIZ / destino
    destino.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(mejor, destino)
    print("Modelo copiado a", destino)

    final = YOLO(str(destino))
    val = final.val(data=str(datos), split="val", device=args.device, imgsz=224, verbose=False,
                     project=str(RAIZ / "runs"), name="val_cinturon", exist_ok=True)
    top1_val = float(val.top1)
    test = evaluar_test(final, datos, args.device)
    test["indices_modelo"] = {int(k): v for k, v in final.names.items()}

    epocas = None
    csv = save_dir / "results.csv"
    if csv.exists():
        epocas = max(sum(1 for _ in csv.open(encoding="utf-8")) - 1, 0)
    salida = {
        "aviso": "Métricas sobre imágenes sintéticas (IA); no demuestran funcionamiento en montaje real.",
        "epocas_efectivas": epocas,
        "n_por_particion": n,
        "top1_val": top1_val,
        "test": test,
        "run": rel(save_dir),
    }
    ruta = Path(args.salida_metricas)
    if not ruta.is_absolute():
        ruta = RAIZ / ruta
    ruta.parent.mkdir(exist_ok=True)
    ruta.write_text(json.dumps(salida, indent=2, ensure_ascii=False), encoding="utf-8")
    print(json.dumps(salida, indent=2, ensure_ascii=False))
    print("Guardado en", ruta)
    if test["top1"] is not None and test["top1"] < 0.70:
        print(f"AVISO (regla D9): top1 test = {test['top1']:.3f} < 0,70; el modelo no es aceptable.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
