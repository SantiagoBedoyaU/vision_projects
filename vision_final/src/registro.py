"""CSV de eventos, capturas y resumen del viaje."""
import csv
from collections import Counter
from datetime import datetime
from pathlib import Path

import cv2


class Registro:
    def __init__(self, carpeta):
        base = Path(carpeta)
        base.mkdir(parents=True, exist_ok=True)
        nombre = datetime.now().strftime("%Y%m%d_%H%M%S")
        n = 0
        while True:
            destino = base / (nombre if n == 0 else f"{nombre}_{n}")
            try:
                destino.mkdir(exist_ok=False)
                break
            except FileExistsError:
                n += 1
        self.dir = destino
        (self.dir / "capturas").mkdir()
        self.csv = self.dir / "eventos.csv"
        with open(self.csv, "w", newline="", encoding="utf-8") as f:
            csv.writer(f).writerow(["fecha_hora", "segundo", "evento", "captura"])
        self.conteo = Counter()
        self.riesgo_max = 0.0

    def guardar(self, evento, t, frame):
        self.conteo[evento] += 1
        ruta = self.dir / "capturas" / f"{evento}_{self.conteo[evento]:03d}.jpg"
        cv2.imwrite(str(ruta), frame)
        with open(self.csv, "a", newline="", encoding="utf-8") as f:
            csv.writer(f).writerow(
                [datetime.now().isoformat(timespec="seconds"), f"{t:.2f}", evento, str(ruta)])

    def resumen(self, duracion, fps_medio=None):
        lineas = [f"Duracion: {duracion:.0f} s",
                  f"Eventos: {sum(self.conteo.values())}",
                  f"Riesgo maximo: {self.riesgo_max:.0f}/100"]
        if fps_medio is not None:
            lineas.append(f"FPS medio (procesamiento): {fps_medio:.1f}")
        lineas += [f"  {e}: {n}" for e, n in self.conteo.most_common()]
        texto = "\n".join(lineas)
        (self.dir / "resumen.txt").write_text(texto, encoding="utf-8")
        return texto
