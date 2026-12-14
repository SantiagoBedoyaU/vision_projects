"""Deteccion de objetos con YOLO (clases de COCO) y clasificador de cinturon opcional."""
from pathlib import Path

from ultralytics import YOLO

PERSONA, BOTELLA, COPA, TAZA, CELULAR = 0, 39, 40, 41, 67


def recorte_torso(frame, personas):
    """Recorte de la persona de mayor area sin el 25 % superior, o None."""
    if not personas:
        return None
    x1, y1, x2, y2, _ = max(personas, key=lambda p: (p[2] - p[0]) * (p[3] - p[1]))
    torso = frame[y1 + int(0.25 * (y2 - y1)):y2, x1:x2]
    if torso.size == 0:
        return None
    return torso


class Detector:
    def __init__(self, config):
        self.conf = config["confianza"]
        self.modelo = YOLO(config["modelos"]["yolo"])
        ruta = config["modelos"].get("cinturon")
        self.cinturon = None
        if ruta:
            if not Path(ruta).exists():
                raise SystemExit(f"Falta el modelo de cinturon: {ruta}")
            self.cinturon = YOLO(ruta)
        rend = config.get("rendimiento") or {}
        self.yolo_cada = max(1, int(rend.get("yolo_cada", 1)))
        self.cinturon_cada = max(1, int(rend.get("cinturon_cada", 1)))
        self.imgsz = int(rend["imgsz"]) if rend.get("imgsz") else None  # None = el de YOLO (640)
        self._n_yolo = self._n_cinturon = 0
        self._ult_objetos = None
        self._ult_cinturon = None

    def detectar(self, frame):
        """Como _detectar, pero solo corre YOLO cada `yolo_cada` fotogramas."""
        if self._ult_objetos is None or self._n_yolo % self.yolo_cada == 0:
            self._ult_objetos = self._detectar(frame)
        self._n_yolo += 1
        return self._ult_objetos

    def _detectar(self, frame):
        """Devuelve un dict con las cajas de persona, celular y bebida."""
        r = self.modelo(
            frame, classes=[PERSONA, BOTELLA, COPA, TAZA, CELULAR],
            conf=min(self.conf["persona"], self.conf["celular"], self.conf["bebida"]),
            verbose=False, **({"imgsz": self.imgsz} if self.imgsz else {}),
        )[0]
        salida = {"persona": [], "celular": [], "bebida": []}
        for caja in r.boxes:
            clase, conf = int(caja.cls), float(caja.conf)
            nombre = {PERSONA: "persona", CELULAR: "celular"}.get(clase, "bebida")
            if conf >= self.conf[nombre]:
                salida[nombre].append((*map(int, caja.xyxy[0].tolist()), conf))
        return salida

    def sin_cinturon(self, frame, personas):
        """True, False o None; el clasificador corre cada `cinturon_cada` llamadas con persona."""
        if self.cinturon is None or not personas:
            return None
        if self._n_cinturon % self.cinturon_cada != 0:
            self._n_cinturon += 1
            return self._ult_cinturon
        self._n_cinturon += 1
        self._ult_cinturon = self._clasificar_cinturon(frame, personas)
        return self._ult_cinturon

    def _clasificar_cinturon(self, frame, personas):
        torso = recorte_torso(frame, personas)
        if torso is None:
            return None
        p = self.cinturon(torso, verbose=False)[0].probs
        if float(p.top1conf) < self.conf["cinturon"]:
            return None
        return self.cinturon.names[p.top1] == "sin_cinturon"
