# Plan de implementación: monitor de conductor con YOLO

**Responsable:** Daniel Felipe Franco Rincón
**Versión:** 1.0, 4 de diciembre de 2026
**Dirigido a:** quien desarrolle el proyecto (persona o agente de IA)

## 0. Cómo usar este documento

Se avanza por pasos en orden. No se pasa al siguiente hasta cumplir su criterio "Listo cuando". Si falta un modelo, dataset o video, se informa; no se simulan detecciones ni se inventan resultados.

## 1. Qué vamos a construir

Una demostración académica en Python que usa la cámara del celular (o un video) para vigilar a un conductor simulado y alertar con texto, pitido y voz.

### Cambios frente a la especificación original
- Se agrega cámara en vivo; los videos grabados se mantienen para evaluar.
- El cinturón pasa a Fase 2.
- Se agregan bostezo, mirada fuera de la vía, cabeceo, bebida, conductor ausente, medidor de riesgo, voz, calibración y resumen del viaje.
- El celular alerta con solo aparecer en la zona del conductor durante 1 s. No se comprueba si está en la mano, así que uno en soporte también alerta.

### Eventos

| Evento | Condición | Tiempo | Fuente | Fase |
|---|---|---|---|---|
| celular | Celular visible | 1 s | YOLO | 1 |
| microsueno | Ambos ojos cerrados | 2 s | MediaPipe | 1 |
| bostezo | Boca muy abierta | 1,5 s | MediaPipe | 1 |
| mirada | Cabeza girada más de 25° | 3 s | MediaPipe | 1 |
| cabeceo | Cabeza caída más de 18° | 1,5 s | MediaPipe | 1 |
| bebida | Botella, copa o taza visible | 2 s | YOLO | 1 |
| ausente | Ni rostro ni persona | 3 s | Ambos | 1 |
| sin_cinturon | Torso clasificado sin cinturón | 3 s | Modelo propio | 2 |

Reglas comunes: se toleran fallos de 0,5 s, cada episodio genera un solo registro, la alerta se rearma tras 1 s sin la condición y "no determinado" nunca cuenta como infracción.

### Fuera de alcance
Hardware embebido, instalación en vehículos, web o app móvil, avisos a terceros, uso nocturno e identificación de personas.

## 2. Arquitectura

```text
Celular (cámara) o video
        |
   entrada.py  -> fotograma + tiempo
        |-> detector.py (YOLO26n): persona, celular, bebida, [cinturón]
        |-> rostro.py (MediaPipe): ojos, boca, orientación de la cabeza
        |
   condiciones.py -> True / False / no determinado
        |
   reglas.py -> eventos y riesgo 0-100
        |
   pantalla.py + alertas.py + registro.py
```

## 3. Requisitos

- Computador con Windows 10 u 11 (los pitidos y la voz del código son de Windows).
- Python 3.12 de 64 bits, Git y Visual Studio Code con la extensión Python.
- Un celular como cámara y un segundo celular como objeto de prueba.
- Internet para instalar y descargar modelos.
- GPU opcional.

## 4. Paso 1: crear el entorno

1. Instala Python 3.12 desde python.org y marca "Add python.exe to PATH".
2. Instala Git y Visual Studio Code. En VS Code instala la extensión **Python** de Microsoft.
3. Crea la carpeta en una ruta **sin tildes ni eñes** (por ejemplo `C:\proyectos\monitor-conductor`) y ábrela en VS Code.
4. En la terminal (PowerShell):

```powershell
git init
py -3.12 -m venv .venv
.venv\Scripts\activate
python -m pip install --upgrade pip
```

Si PowerShell bloquea la activación: `Set-ExecutionPolicy -Scope Process RemoteSigned`.

5. En VS Code: `Ctrl+Shift+P`, "Python: Select Interpreter" y elige `.venv`.

### Estructura

```text
monitor-conductor/
├── main.py
├── config.yaml
├── requirements.txt
├── pytest.ini
├── .gitignore
├── src/        (__init__, entrada, detector, rostro, condiciones,
│                reglas, alertas, registro, pantalla)
├── scripts/    (__init__, descargar_modelos, ver_camaras, preparar_cinturon,
│                entrenar_cinturon, unir_detectados, evaluar)
├── tests/      (test_reglas, test_evaluar)
├── models/  datasets/  videos/prueba/  evaluacion/  salidas/
```

Créala con:

```powershell
mkdir src, scripts, tests, models, datasets, videos\prueba, evaluacion
ni src\__init__.py, scripts\__init__.py
```

**Listo cuando:** el entorno se activa y existe la estructura.

## 5. Paso 2: dependencias

#### `requirements.txt`

```text
ultralytics==8.4.227
mediapipe==1.2.3
numpy==2.5.5
PyYAML==6.0.4
pytest==9.2.0
```

```powershell
pip install -r requirements.txt
```

Con GPU NVIDIA, instala **antes** PyTorch con CUDA usando el selector de https://pytorch.org/get-started/locally/.

**Listo cuando:** `python -c "import ultralytics, mediapipe, cv2; print('ok')"` imprime `ok`.

## 6. Paso 3: copiar el código

Crea cada archivo con su contenido exacto, guardado en UTF-8.

### 6.1 Configuración y raíz

#### `config.yaml`

```yaml
fuente: 0                 # 0, 1, 2 = camara; o ruta "videos/prueba.mp4"
espejo: false             # true para ver la imagen como en un espejo
zona_conductor: [0.0, 0.0, 1.0, 1.0]   # x1, y1, x2, y2 en proporcion de la imagen

modelos:
  yolo: models/yolo26n.pt
  rostro: models/face_landmarker.task
  cinturon: ""            # Fase 2: models/cinturon.pt

confianza:
  persona: 0.50
  celular: 0.35
  bebida: 0.45
  cinturon: 0.70

umbrales:
  ojo_cerrado: 0.50       # parpadeo de 0 a 1, en ambos ojos
  boca_abierta: 0.60      # apertura de mandibula de 0 a 1
  giro_grados: 25         # mirada a un lado
  cabeceo_grados: 18      # cabeza caida
  signo_cabeceo: 1        # cambiar a -1 si al bajar la cabeza el valor disminuye

tolerancia_s: 0.5         # fallos cortos que no reinician el contador
rearme_s: 1.0             # tiempo sin la condicion para volver a alertar
calibracion_s: 5

eventos:
  celular:      {duracion: 1.0, puntos: 25, mensaje: "Deja el celular"}
  microsueno:   {duracion: 2.0, puntos: 40, mensaje: "Despierta, microsueño detectado"}
  bostezo:      {duracion: 1.5, puntos: 10, mensaje: "Señal de cansancio"}
  mirada:       {duracion: 3.0, puntos: 15, mensaje: "Mira la vía"}
  cabeceo:      {duracion: 1.5, puntos: 30, mensaje: "Cuidado, estás cabeceando"}
  bebida:       {duracion: 2.0, puntos: 10, mensaje: "Atención a la vía"}
  ausente:      {duracion: 3.0, puntos: 15, mensaje: "Conductor no detectado"}
  sin_cinturon: {duracion: 3.0, puntos: 20, mensaje: "Abróchate el cinturón"}

riesgo_bajada_por_s: 2.0  # puntos que baja el riesgo conduciendo bien
voz: true
sonido: true
salida: salidas
```

#### `pytest.ini`

```ini
[pytest]
pythonpath = .
testpaths = tests
```

#### `.gitignore`

```text
.venv/
models/
datasets/
videos/
salidas/
runs/
__pycache__/
*.pt
*.task
```

#### `main.py`

```python
"""Monitor de conductor.  Uso: python main.py [--video ruta] [--camara N]"""
import argparse
import statistics
import time

import cv2
import yaml

from src import pantalla
from src.alertas import Alertas
from src.condiciones import evaluar
from src.detector import Detector
from src.entrada import Entrada
from src.registro import Registro
from src.reglas import MedidorRiesgo, MotorReglas
from src.rostro import Rostro

GRAVES = {"microsueno", "cabeceo"}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--config", default="config.yaml")
    ap.add_argument("--video", help="archivo de video")
    ap.add_argument("--camara", type=int, help="indice de camara")
    ap.add_argument("--sin-ventana", action="store_true", help="solo procesar y registrar")
    args = ap.parse_args()

    with open(args.config, encoding="utf-8") as f:
        cfg = yaml.safe_load(f)
    fuente = args.video or (args.camara if args.camara is not None else cfg["fuente"])

    entrada = Entrada(fuente)
    detector = Detector(cfg)
    rostro = Rostro(cfg["modelos"]["rostro"])
    motor = MotorReglas(cfg)
    medidor = MedidorRiesgo(cfg["riesgo_bajada_por_s"])
    alertas = Alertas(cfg["sonido"], cfg["voz"])
    registro = Registro(cfg["salida"])

    base = {"giro": 0.0, "cabeceo": 0.0}
    muestras, fin_calibracion = [], None
    # En vivo se calibra al arrancar; en archivo solo si se pide con la tecla c.
    calibrar = entrada.en_vivo
    aviso, fin_aviso, t, fps = "", 0.0, 0.0, 0.0
    anterior = time.perf_counter()

    try:
        while True:
            frame, t_nuevo = entrada.leer()
            if frame is None:
                break
            t = t_nuevo
            if cfg["espejo"]:
                frame = cv2.flip(frame, 1)
            h, w = frame.shape[:2]
            x1, y1, x2, y2 = cfg["zona_conductor"]
            zona = frame[int(y1 * h):int(y2 * h), int(x1 * w):int(x2 * w)].copy()

            objetos = detector.detectar(zona)
            cara = rostro.analizar(zona, t)

            if calibrar:
                calibrar, muestras = False, []
                fin_calibracion = t + cfg["calibracion_s"]

            if fin_calibracion is not None:
                if cara:
                    muestras.append((cara["giro"], cara["cabeceo"]))
                if t >= fin_calibracion:
                    if muestras:
                        base["giro"] = statistics.median(m[0] for m in muestras)
                        base["cabeceo"] = statistics.median(m[1] for m in muestras)
                    fin_calibracion = None
                disparados, activas = [], False
                aviso, fin_aviso = "Calibrando: mira al frente", t + 0.2
            else:
                condiciones = evaluar(objetos, cara, base, cfg["umbrales"],
                                      detector.sin_cinturon(zona, objetos["persona"]))
                disparados = motor.actualizar(condiciones, t)
                activas = any(v is True for v in condiciones.values())

            puntos = sum(cfg["eventos"][e]["puntos"] for e in disparados)
            riesgo = medidor.actualizar(puntos, activas, t)
            registro.riesgo_max = max(registro.riesgo_max, riesgo)

            if disparados:
                peor = max(disparados, key=lambda e: cfg["eventos"][e]["puntos"])
                aviso, fin_aviso = cfg["eventos"][peor]["mensaje"], t + 2.0
                alertas.avisar(aviso, peor in GRAVES)

            ahora = time.perf_counter()
            fps = 0.9 * fps + 0.1 / max(ahora - anterior, 1e-6)
            anterior = ahora

            pantalla.dibujar(zona, objetos, cara, riesgo, aviso if t < fin_aviso else "", fps)
            for evento in disparados:
                registro.guardar(evento, t, zona)

            if not args.sin_ventana:
                cv2.imshow("Monitor de conductor", zona)
                tecla = cv2.waitKey(1) & 0xFF
                if tecla == ord("q"):
                    break
                if tecla == ord("c"):
                    calibrar = True
    finally:
        entrada.cerrar()
        rostro.cerrar()
        cv2.destroyAllWindows()
        print(registro.resumen(t))
        print(f"Resultados en: {registro.dir}")


if __name__ == "__main__":
    main()
```

### 6.2 Módulos

#### `src/entrada.py`

```python
"""Entrada de video: camara en vivo o archivo."""
import sys
import time

import cv2


class Entrada:
    def __init__(self, fuente):
        self.en_vivo = isinstance(fuente, int)
        if self.en_vivo and sys.platform == "win32":
            self.cap = cv2.VideoCapture(fuente, cv2.CAP_DSHOW)
        else:
            self.cap = cv2.VideoCapture(fuente)
        if not self.cap.isOpened():
            raise SystemExit(f"No se pudo abrir la fuente de video: {fuente}")
        self.fps = self.cap.get(cv2.CAP_PROP_FPS) or 30.0
        self.t0 = time.monotonic()
        self.indice = 0

    def leer(self):
        """Devuelve (fotograma, segundos) o (None, None) al terminar."""
        ok, frame = self.cap.read()
        if not ok:
            return None, None
        # En archivo se usa el tiempo del video; en vivo, el reloj.
        t = time.monotonic() - self.t0 if self.en_vivo else self.indice / self.fps
        self.indice += 1
        return frame, t

    def cerrar(self):
        self.cap.release()
```

#### `src/detector.py`

```python
"""Deteccion de objetos con YOLO (clases de COCO) y clasificador de cinturon opcional."""
from pathlib import Path

from ultralytics import YOLO

PERSONA, BOTELLA, COPA, TAZA, CELULAR = 0, 39, 40, 41, 67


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

    def detectar(self, frame):
        """Devuelve un dict con las cajas de persona, celular y bebida."""
        r = self.modelo(
            frame, classes=[PERSONA, BOTELLA, COPA, TAZA, CELULAR],
            conf=min(self.conf["persona"], self.conf["celular"], self.conf["bebida"]),
            verbose=False,
        )[0]
        salida = {"persona": [], "celular": [], "bebida": []}
        for caja in r.boxes:
            clase, conf = int(caja.cls), float(caja.conf)
            nombre = {PERSONA: "persona", CELULAR: "celular"}.get(clase, "bebida")
            if conf >= self.conf[nombre]:
                salida[nombre].append((*map(int, caja.xyxy[0].tolist()), conf))
        return salida

    def sin_cinturon(self, frame, personas):
        """True, False o None (no determinado)."""
        if self.cinturon is None or not personas:
            return None
        x1, y1, x2, y2, _ = max(personas, key=lambda p: (p[2] - p[0]) * (p[3] - p[1]))
        torso = frame[y1 + int(0.25 * (y2 - y1)):y2, x1:x2]
        if torso.size == 0:
            return None
        p = self.cinturon(torso, verbose=False)[0].probs
        if float(p.top1conf) < self.conf["cinturon"]:
            return None
        return self.cinturon.names[p.top1] == "sin_cinturon"
```

#### `src/rostro.py`

```python
"""Analisis facial con MediaPipe Face Landmarker (API de Tasks)."""
import math
from pathlib import Path

import cv2
import mediapipe as mp
from mediapipe.tasks.python import BaseOptions, vision


class Rostro:
    def __init__(self, ruta_modelo):
        if not Path(ruta_modelo).exists():
            raise SystemExit(f"Falta {ruta_modelo}. Ejecuta: python scripts/descargar_modelos.py")
        opciones = vision.FaceLandmarkerOptions(
            base_options=BaseOptions(model_asset_buffer=Path(ruta_modelo).read_bytes()),
            running_mode=vision.RunningMode.VIDEO,
            num_faces=1,
            output_face_blendshapes=True,
            output_facial_transformation_matrixes=True,
        )
        self.modelo = vision.FaceLandmarker.create_from_options(opciones)
        self.ultimo_ms = -1

    def analizar(self, frame, t):
        """Devuelve None si no hay rostro; si lo hay, parpadeo, boca, giro, cabeceo y puntos."""
        ms = max(int(t * 1000), self.ultimo_ms + 1)  # deben ser siempre crecientes
        self.ultimo_ms = ms
        imagen = mp.Image(image_format=mp.ImageFormat.SRGB,
                          data=cv2.cvtColor(frame, cv2.COLOR_BGR2RGB))
        r = self.modelo.detect_for_video(imagen, ms)
        if not r.face_landmarks:
            return None
        formas = {c.category_name: c.score for c in r.face_blendshapes[0]}
        m = r.facial_transformation_matrixes[0]
        giro = math.degrees(math.atan2(-m[2][0], math.hypot(m[0][0], m[1][0])))
        cabeceo = math.degrees(math.atan2(m[2][1], m[2][2]))
        h, w = frame.shape[:2]
        return {
            # el menor de los dos: asi solo cuenta si AMBOS ojos estan cerrados
            "parpadeo": min(formas["eyeBlinkLeft"], formas["eyeBlinkRight"]),
            "boca": formas["jawOpen"],
            "giro": giro,
            "cabeceo": cabeceo,
            "puntos": [(int(p.x * w), int(p.y * h)) for p in r.face_landmarks[0]],
        }

    def cerrar(self):
        self.modelo.close()
```

#### `src/condiciones.py`

```python
"""Convierte detecciones y medidas del rostro en condiciones True / False / None."""


def evaluar(objetos, cara, base, umbrales, sin_cinturon=None):
    hay_cara = cara is not None
    c = {
        "celular": bool(objetos["celular"]),
        "bebida": bool(objetos["bebida"]),
        "ausente": not hay_cara and not objetos["persona"],
        "sin_cinturon": sin_cinturon,
        "microsueno": None,
        "bostezo": None,
        "mirada": None,
        "cabeceo": None,
    }
    if hay_cara:
        giro = cara["giro"] - base["giro"]
        caida = (cara["cabeceo"] - base["cabeceo"]) * umbrales["signo_cabeceo"]
        c["mirada"] = abs(giro) > umbrales["giro_grados"]
        c["cabeceo"] = caida > umbrales["cabeceo_grados"]
        c["bostezo"] = cara["boca"] > umbrales["boca_abierta"]
        # Con la cara muy girada los ojos no son confiables: no determinado.
        if not c["mirada"]:
            c["microsueno"] = cara["parpadeo"] > umbrales["ojo_cerrado"]
    return c
```

#### `src/reglas.py`

```python
"""Reglas temporales. No dependen de camara ni de modelos, por eso se prueban solas."""

EPS = 1e-6


class Regla:
    """Dispara una vez por episodio cuando la condicion se sostiene 'duracion' segundos.

    condicion: True (se cumple), False (no se cumple) o None (no determinado).
    """

    def __init__(self, duracion, tolerancia=0.5, rearme=1.0):
        self.duracion = duracion
        self.tolerancia = tolerancia
        self.rearme = rearme
        self.inicio = None
        self.ultimo_true = None
        self.disparada = False

    def actualizar(self, condicion, t):
        hueco = None if self.ultimo_true is None else t - self.ultimo_true

        if condicion is True:
            if self.disparada and hueco >= self.rearme - EPS:
                self.disparada, self.inicio = False, None
            elif not self.disparada and hueco is not None and hueco > self.tolerancia + EPS:
                self.inicio = None
            if self.inicio is None:
                self.inicio = t
            self.ultimo_true = t
            if not self.disparada and t - self.inicio >= self.duracion - EPS:
                self.disparada = True
                return True
            return False

        if hueco is not None:
            if self.disparada and hueco >= self.rearme - EPS:
                self.disparada, self.inicio = False, None
            elif not self.disparada and hueco > self.tolerancia + EPS:
                self.inicio = None
        return False


class MotorReglas:
    def __init__(self, config):
        self.reglas = {
            nombre: Regla(e["duracion"], config["tolerancia_s"], config["rearme_s"])
            for nombre, e in config["eventos"].items()
        }

    def actualizar(self, condiciones, t):
        """Devuelve la lista de eventos que se disparan en este instante."""
        return [n for n, r in self.reglas.items() if r.actualizar(condiciones.get(n), t)]


class MedidorRiesgo:
    """Puntaje de 0 a 100: sube con cada evento y baja cuando no pasa nada."""

    def __init__(self, bajada_por_s):
        self.bajada = bajada_por_s
        self.valor = 0.0
        self.t_anterior = None

    def actualizar(self, puntos, hay_condicion, t):
        dt = 0.0 if self.t_anterior is None else max(0.0, t - self.t_anterior)
        self.t_anterior = t
        if not hay_condicion:
            self.valor -= self.bajada * dt
        self.valor = min(100.0, max(0.0, self.valor + puntos))
        return self.valor
```

#### `src/alertas.py`

```python
"""Sonido y voz sin bloquear el video (Windows). En otros sistemas imprime el aviso."""
import subprocess
import sys
import threading


class Alertas:
    def __init__(self, sonido=True, voz=True):
        self.sonido = sonido
        self.voz = voz
        self.hilo = None

    def avisar(self, mensaje, grave=False):
        print(f"ALERTA: {mensaje}")
        if self.hilo and self.hilo.is_alive():
            return  # no encimar avisos
        self.hilo = threading.Thread(target=self._emitir, args=(mensaje, grave), daemon=True)
        self.hilo.start()

    def _emitir(self, mensaje, grave):
        if sys.platform != "win32":
            return
        if self.sonido:
            import winsound
            for _ in range(3 if grave else 1):
                winsound.Beep(2000 if grave else 1200, 300)
        if self.voz:
            texto = mensaje.replace("'", "")
            subprocess.run(
                ["powershell", "-NoProfile", "-Command",
                 "Add-Type -AssemblyName System.Speech; "
                 f"(New-Object System.Speech.Synthesis.SpeechSynthesizer).Speak('{texto}')"],
                check=False,
            )
```

#### `src/registro.py`

```python
"""CSV de eventos, capturas y resumen del viaje."""
import csv
from collections import Counter
from datetime import datetime
from pathlib import Path

import cv2


class Registro:
    def __init__(self, carpeta):
        self.dir = Path(carpeta) / datetime.now().strftime("%Y%m%d_%H%M%S")
        (self.dir / "capturas").mkdir(parents=True, exist_ok=True)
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

    def resumen(self, duracion):
        lineas = [f"Duracion: {duracion:.0f} s",
                  f"Eventos: {sum(self.conteo.values())}",
                  f"Riesgo maximo: {self.riesgo_max:.0f}/100"]
        lineas += [f"  {e}: {n}" for e, n in self.conteo.most_common()]
        texto = "\n".join(lineas)
        (self.dir / "resumen.txt").write_text(texto, encoding="utf-8")
        return texto
```

#### `src/pantalla.py`

```python
"""Dibujo sobre el video. OpenCV no pinta tildes ni la letra enie."""
import unicodedata

import cv2

COLORES = {"persona": (200, 200, 200), "celular": (0, 0, 255), "bebida": (0, 165, 255)}


def texto(img, msg, pos, color=(255, 255, 255), escala=0.6, grosor=2):
    limpio = unicodedata.normalize("NFKD", msg).encode("ascii", "ignore").decode()
    cv2.putText(img, limpio, pos, cv2.FONT_HERSHEY_SIMPLEX, escala, (0, 0, 0), grosor + 2)
    cv2.putText(img, limpio, pos, cv2.FONT_HERSHEY_SIMPLEX, escala, color, grosor)


def dibujar(img, objetos, cara, riesgo, aviso, fps):
    h, w = img.shape[:2]
    for nombre, cajas in objetos.items():
        for x1, y1, x2, y2, conf in cajas:
            cv2.rectangle(img, (x1, y1), (x2, y2), COLORES[nombre], 2)
            texto(img, f"{nombre} {conf:.2f}", (x1, max(20, y1 - 6)), COLORES[nombre])
    if cara:
        for p in cara["puntos"][::4]:
            cv2.circle(img, p, 1, (0, 255, 0), -1)
        texto(img, f"ojos {cara['parpadeo']:.2f}  boca {cara['boca']:.2f}  "
                   f"giro {cara['giro']:.0f}  cabeceo {cara['cabeceo']:.0f}", (10, 50))
    else:
        texto(img, "rostro: no determinado", (10, 50), (0, 255, 255))
    color = (0, 200, 0) if riesgo < 35 else (0, 215, 255) if riesgo < 70 else (0, 0, 255)
    cv2.rectangle(img, (10, h - 30), (10 + int((w - 20) * riesgo / 100), h - 10), color, -1)
    texto(img, f"Riesgo {riesgo:.0f}/100", (10, h - 40), color)
    texto(img, f"{fps:.0f} FPS   q: salir   c: calibrar", (10, 25))
    if aviso:
        cv2.rectangle(img, (0, 0), (w - 1, h - 1), (0, 0, 255), 8)
        texto(img, aviso, (10, h // 2), (0, 0, 255), 1.1, 3)
```

### 6.3 Scripts

#### `scripts/descargar_modelos.py`

```python
"""Descarga YOLO26n y el modelo facial en la carpeta models/."""
import urllib.request
from pathlib import Path

from ultralytics.utils.downloads import attempt_download_asset

ROSTRO = ("https://huggingface.co/litert-community/MediaPipe-FaceLandmarker/"
          "resolve/main/face_landmarker.task")

Path("models").mkdir(exist_ok=True)
destino = Path("models/face_landmarker.task")
if not destino.exists():
    print("Descargando modelo facial...")
    urllib.request.urlretrieve(ROSTRO, destino)
if not Path("models/yolo26n.pt").exists():
    print("Descargando YOLO26n...")
    attempt_download_asset("models/yolo26n.pt")
for ruta in (destino, Path("models/yolo26n.pt")):
    print(ruta, "OK" if ruta.exists() else "FALTA")
```

#### `scripts/ver_camaras.py`

```python
"""Muestra que indices de camara funcionan. Pulsa una tecla para pasar a la siguiente."""
import cv2

for i in range(5):
    cap = cv2.VideoCapture(i)
    ok, frame = cap.read()
    cap.release()
    if ok:
        print(f"Camara {i}: {frame.shape[1]}x{frame.shape[0]}")
        cv2.imshow(f"Camara {i}", frame)
        cv2.waitKey(0)
        cv2.destroyAllWindows()
    else:
        print(f"Camara {i}: no disponible")
```

#### `scripts/preparar_cinturon.py`

```python
"""Convierte un dataset de deteccion en formato YOLO a recortes para clasificacion.

Uso: python scripts/preparar_cinturon.py datasets/cinturon_det datasets/cinturon_cls \
         --con seatbelt --sin no-seatbelt
Los nombres de clase deben coincidir con los del data.yaml descargado.
"""
import argparse
import hashlib
from pathlib import Path

import cv2
import yaml

ap = argparse.ArgumentParser()
ap.add_argument("origen")
ap.add_argument("destino")
ap.add_argument("--con", required=True, help="nombre de la clase con cinturon")
ap.add_argument("--sin", required=True, help="nombre de la clase sin cinturon")
args = ap.parse_args()

origen, destino = Path(args.origen), Path(args.destino)
nombres = yaml.safe_load((origen / "data.yaml").read_text(encoding="utf-8"))["names"]
if isinstance(nombres, dict):
    nombres = [nombres[k] for k in sorted(nombres)]
mapa = {args.con: "con_cinturon", args.sin: "sin_cinturon"}
faltan = [n for n in mapa if n not in nombres]
if faltan:
    raise SystemExit(f"Clases {faltan} no estan en data.yaml. Disponibles: {nombres}")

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
```

#### `scripts/entrenar_cinturon.py`

```python
"""Entrena y evalua el clasificador de cinturon. Funciona en PC o en Colab."""
import shutil
from pathlib import Path

from ultralytics import YOLO

modelo = YOLO("yolo26n-cls.pt")
modelo.train(data="datasets/cinturon_cls", epochs=50, imgsz=224, patience=10)
mejor = Path(modelo.trainer.best)
Path("models").mkdir(exist_ok=True)
shutil.copy(mejor, "models/cinturon.pt")

final = YOLO("models/cinturon.pt")
metricas = final.val(data="datasets/cinturon_cls", split="test")
print(f"Exactitud top-1 en prueba: {metricas.top1:.3f}")

# Precision y sensibilidad de la clase 'sin_cinturon'
vp = fp = fn = 0
for clase in ("con_cinturon", "sin_cinturon"):
    for img in Path("datasets/cinturon_cls/test", clase).glob("*.jpg"):
        r = final(img, verbose=False)[0]
        pred = final.names[r.probs.top1]
        vp += pred == "sin_cinturon" and clase == "sin_cinturon"
        fp += pred == "sin_cinturon" and clase == "con_cinturon"
        fn += pred == "con_cinturon" and clase == "sin_cinturon"
print(f"Precision: {vp / max(vp + fp, 1):.3f}  Sensibilidad: {vp / max(vp + fn, 1):.3f}")
```

#### `scripts/unir_detectados.py`

```python
"""Procesa cada video de videos/prueba/ y junta los eventos en evaluacion/detectados.csv."""
import csv
import subprocess
import sys
from pathlib import Path

import yaml

with open("config.yaml", encoding="utf-8") as f:
    salida = Path(yaml.safe_load(f)["salida"])

filas = []
for video in sorted(Path("videos/prueba").glob("*.mp4")):
    antes = set(salida.glob("*/eventos.csv"))
    subprocess.run([sys.executable, "main.py", "--video", str(video), "--sin-ventana"],
                   check=True)
    nuevos = set(salida.glob("*/eventos.csv")) - antes
    if len(nuevos) != 1:
        raise SystemExit(f"No se encontro el registro de {video.name}")
    with open(nuevos.pop(), newline="", encoding="utf-8") as f:
        filas += [(video.name, r["segundo"], r["evento"]) for r in csv.DictReader(f)]

Path("evaluacion").mkdir(exist_ok=True)
with open("evaluacion/detectados.csv", "w", newline="", encoding="utf-8") as f:
    w = csv.writer(f)
    w.writerow(["video", "segundo", "evento"])
    w.writerows(filas)
print(f"{len(filas)} eventos en evaluacion/detectados.csv")
```

#### `scripts/evaluar.py`

```python
"""Compara eventos detectados con anotaciones hechas por una persona.

anotaciones.csv: video,evento,inicio,fin          (segundos)
detectados.csv:  video,segundo,evento
Uso: python scripts/evaluar.py evaluacion/anotaciones.csv evaluacion/detectados.csv \
         --minutos 20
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
    args = ap.parse_args()
    with open("config.yaml", encoding="utf-8") as f:
        duraciones = {n: e["duracion"] for n, e in yaml.safe_load(f)["eventos"].items()}
    res, falsas = comparar(leer(args.anotaciones), leer(args.detectados), duraciones)
    for ev, r in res.items():
        demora = max(r["demoras"], default=float("nan"))
        print(f"{ev:13s} {r['aciertos']}/{r['total']} = {r['aciertos'] / r['total']:.0%}"
              f"   demora extra maxima: {demora:.2f} s")
    print(f"Falsas alarmas: {falsas}  ({falsas / args.minutos * 5:.2f} cada 5 min)")
```

### 6.4 Pruebas

#### `tests/test_reglas.py`

```python
from src.condiciones import evaluar
from src.reglas import MedidorRiesgo, Regla

UMBRALES = {"ojo_cerrado": 0.5, "boca_abierta": 0.6, "giro_grados": 25,
            "cabeceo_grados": 18, "signo_cabeceo": 1}
BASE = {"giro": 0.0, "cabeceo": 0.0}


def correr(regla, tramos, paso=0.1):
    """tramos: lista de (condicion, segundos). Devuelve los instantes de disparo."""
    k, disparos = 0, []
    for condicion, segundos in tramos:
        for _ in range(round(segundos / paso)):
            t = k * paso
            if regla.actualizar(condicion, t):
                disparos.append(round(t, 1))
            k += 1
    return disparos


def test_no_dispara_antes_de_tiempo():
    assert correr(Regla(2.0), [(True, 1.9)]) == []


def test_dispara_una_sola_vez():
    assert correr(Regla(2.0), [(True, 10)]) == [2.0]


def test_tolera_interrupcion_corta():
    assert correr(Regla(2.0), [(True, 1.0), (False, 0.3), (True, 1.0)]) == [2.0]


def test_interrupcion_larga_reinicia():
    assert correr(Regla(2.0), [(True, 1.5), (False, 1.0), (True, 1.5)]) == []


def test_no_determinado_no_cuenta():
    assert correr(Regla(2.0), [(None, 10)]) == []


def test_rearme():
    assert len(correr(Regla(1.0), [(True, 2), (False, 1.5), (True, 2)])) == 2


def test_sin_rearme_si_la_pausa_es_corta():
    assert len(correr(Regla(1.0), [(True, 2), (False, 0.7), (True, 2)])) == 1


def test_riesgo_sube_baja_y_se_limita():
    m = MedidorRiesgo(2.0)
    assert m.actualizar(150, True, 0.0) == 100
    assert m.actualizar(0, False, 10.0) == 80


def test_sin_rostro_es_no_determinado():
    objetos = {"persona": [(0, 0, 1, 1, 0.9)], "celular": [], "bebida": []}
    c = evaluar(objetos, None, BASE, UMBRALES)
    assert c["microsueno"] is None and c["ausente"] is False


def test_cara_girada_no_juzga_los_ojos():
    objetos = {"persona": [], "celular": [], "bebida": []}
    cara = {"parpadeo": 0.9, "boca": 0.0, "giro": 40.0, "cabeceo": 0.0}
    c = evaluar(objetos, cara, BASE, UMBRALES)
    assert c["mirada"] is True and c["microsueno"] is None
```

#### `tests/test_evaluar.py`

```python
from scripts.evaluar import comparar


def test_aciertos_y_falsas_alarmas():
    anotados = [{"video": "a", "evento": "celular", "inicio": "10", "fin": "15"}]
    detectados = [{"video": "a", "evento": "celular", "segundo": "11.2"},
                  {"video": "a", "evento": "celular", "segundo": "40"}]
    res, falsas = comparar(anotados, detectados, {"celular": 1.0})
    assert res["celular"]["aciertos"] == 1 and falsas == 1
```

## 7. Paso 4: probar las reglas y descargar modelos

```powershell
pytest -q
python scripts/descargar_modelos.py
```

Si la descarga falla, baja los archivos a mano y déjalos en `models/`:

- Modelo facial `face_landmarker.task`: https://huggingface.co/litert-community/MediaPipe-FaceLandmarker/resolve/main/face_landmarker.task (documentación: https://developers.google.com/edge/mediapipe/solutions/vision/face_landmarker)
- `yolo26n.pt`: se publica en https://github.com/ultralytics/assets/releases

Para la Fase 1 **no se necesita ningún dataset**: ambos modelos vienen preentrenados.

**Listo cuando:** pasan las 11 pruebas y ambos modelos dicen `OK`.

## 8. Paso 5: conectar el celular

**Android con Windows 11:** en Enlace Móvil, administra los dispositivos, vincula el celular y activa "Usar como cámara conectada". Guía: https://support.microsoft.com/windows/apps/phonelink/use-your-mobile-device-s-camera

**iPhone, o Android con otra versión de Windows:** instala Iriun Webcam en el celular y en el PC (https://iriun.github.io/). USB da mejor respuesta que wifi.

```powershell
python scripts/ver_camaras.py
```

Pon el número correcto en `fuente` dentro de `config.yaml`.

**Montaje:** celular horizontal y fijo, a la altura de la cara o un poco por debajo, a 50-80 cm, de frente o en diagonal, mostrando cara y torso, con buena luz.

**Listo cuando:** `ver_camaras.py` muestra la imagen del celular.

## 9. Paso 6: ejecutar y ajustar

```powershell
python main.py                          # cámara del config
python main.py --camara 1               # otra cámara
python main.py --video videos/demo.mp4  # video grabado
```

Los primeros 5 s en vivo calibran: mira al frente. `c` recalibra y `q` cierra.

### Guion de prueba

| Prueba | Resultado esperado |
|---|---|
| Mirar al frente 1 minuto, parpadeando | Ninguna alerta |
| Mostrar otro celular 2 s | Alerta de celular |
| Cerrar los ojos 3 s | Alerta de microsueño |
| Parpadear rápido | Ninguna alerta |
| Bostezar 2 s | Alerta de cansancio |
| Mirar a un lado 4 s | "Mira la vía" |
| Bajar la cabeza 2 s | Alerta de cabeceo |
| Levantar una botella 3 s | Alerta de bebida |
| Salir del encuadre 4 s | Conductor no detectado |

### Ajustes en `config.yaml`

| Problema | Cambio |
|---|---|
| No detecta ojos cerrados | Bajar `ojo_cerrado` (mira el valor "ojos" en pantalla) |
| Falsos microsueños | Subir `ojo_cerrado` |
| El cabeceo se activa al **subir** la cabeza o nunca | Cambiar `signo_cabeceo` a -1 |
| No ve el celular | Bajar `confianza.celular`, mejorar luz, acercarlo |
| Alerta por pasajeros | Recortar `zona_conductor` |
| Va lento | Menor resolución en la app de cámara, o GPU |

**Listo cuando:** todo el guion se comporta como indica la tabla. Haz `git add .` y `git commit`.

## 10. Datasets

| Dataset | Para qué | Cuándo | Condiciones |
|---|---|---|---|
| Videos propios | Evaluar todos los eventos | Fase 1 | Autorización de quien aparezca |
| Seatbelt (Patok Tok Patok), 2762 imágenes: https://universe.roboflow.com/patok-tok-patok/seatbelt-cuunt | Entrenar cinturón (primera opción a revisar) | Fase 2 | Verificar licencia en la página |
| Seatbelt Detection (W1), 1177 imágenes: https://universe.roboflow.com/w1-iplpe/seatbelt-detection-qt9he-u3zjo | Alternativa | Fase 2 | CC BY 4.0 |
| Dataset de la especificación original: https://universe.roboflow.com/college-704lm/seatbelt_detection_dataset | Alternativa | Fase 2 | CC BY 4.0; no indica cantidad ni ángulo |
| DMD: https://dmd.vicomtech.org/ | Evaluar somnolencia y celular | Opcional | Mayores de 18, uso académico, CC BY-NC-ND 4.0, solo RGB |
| Driver Risk Behavior: https://data.mendeley.com/datasets/562zj8n7xf | Imágenes de microsueño y celular | Opcional | CC BY 4.0 |

Nadie ha inspeccionado todavía las imágenes de estos datasets; hacerlo es parte del plan.

**DMD:** en la página, "Get download links", elige Distraction o Drowsiness. Los términos los lee y acepta el usuario. Descarga pocos sujetos. No publiques clips ni capturas modificadas.

## 11. Fase 2: cinturón

Se usa un **clasificador** sobre el recorte del torso (con o sin cinturón). Como los datasets son de detección, un script recorta las cajas.

1. Revisa unas 50 imágenes: cámara dentro del carro, etiquetas correctas y ángulos parecidos a los tuyos. Si no, usa otro dataset.
2. Crea una cuenta gratuita en Roboflow, abre el dataset, "Download Dataset", formato **YOLOv8**, descarga el zip.
3. Descomprime en `datasets/cinturon_det/` (debe quedar `data.yaml`, `train/`, `valid/`, `test/`).
4. Mira en `data.yaml` los nombres exactos de las clases y ejecuta:

```powershell
python scripts/preparar_cinturon.py datasets/cinturon_det datasets/cinturon_cls --con seatbelt --sin no-seatbelt
```

5. Revisa los recortes. El script solo elimina copias idénticas y respeta la partición original: comprueba que no haya casi duplicados ni la misma persona en entrenamiento y prueba. Las tres particiones deben tener ambas clases. Si las cajas rodean solo la correa y no el torso, este método no sirve tal cual: hay que recortar por persona o entrenar un detector.
6. Los recortes de entrenamiento deben parecerse a lo que recibe el programa: la persona sin el 25 % superior.
7. Entrena:

```powershell
python scripts/entrenar_cinturon.py
```

**Sin GPU (Colab):** activa el entorno de ejecución con GPU, sube `datasets/cinturon_cls` comprimido y el script, y ejecuta `!pip install ultralytics`, descomprime respetando la ruta `datasets/cinturon_cls` y `!python entrenar_cinturon.py`. Descarga `models/cinturon.pt` a tu carpeta `models/`.

8. En `config.yaml`: `cinturon: models/cinturon.pt`.
9. Agrega ejemplos difíciles (correa de bolso, ropa con franjas, ropa oscura) y vuelve a entrenar.

Sin cinturón físico, puedes entrenar y reportar métricas con el conjunto de prueba, pero eso no demuestra que funcione en tu montaje. Dilo así en el informe.

**Listo cuando:** hay precisión y sensibilidad reportadas sobre datos no usados para entrenar.

### Si el celular falla con el modelo preentrenado
Primero baja el umbral y mejora luz y resolución. Si no basta, entrena un detector con imágenes de tus casos. Ojo: un modelo entrenado solo con celulares pierde persona y botella, así que habría que cargarlo como segundo modelo y modificar `detector.py`.

## 12. Evaluación

1. Graba videos nuevos que **no** hayas usado para ajustar umbrales, en `videos/prueba/` (mp4). Mínimo 10 eventos por tipo y 20 minutos en total, con gafas, gorra, bostezos y celular en soporte.
2. Anota a mano en `evaluacion/anotaciones.csv`:

```csv
video,evento,inicio,fin
prueba01.mp4,celular,12.0,16.5
prueba01.mp4,microsueno,40.2,43.0
```

3. Ejecuta (cambia 20 por tus minutos reales):

```powershell
python scripts/unir_detectados.py
python scripts/evaluar.py evaluacion/anotaciones.csv evaluacion/detectados.csv --minutos 20
```

En video no hay calibración automática: graba mirando de frente a la cámara.

| Medida | Meta |
|---|---|
| Eventos detectados por tipo | Al menos 80 % |
| Falsas alarmas (todos los tipos) | Máximo 1 cada 5 minutos |
| Demora sobre el tiempo de la regla | Máximo 1 s |
| Velocidad (valor en pantalla al correr con ventana) | Al menos 10 FPS |

Si no se cumplen, se reporta el resultado real. El informe incluye: montaje, tabla de resultados, número de eventos, fallos observados y, en Fase 2, métricas del clasificador.

## 13. Cronograma estimado

Estimación con 3 o 4 horas diarias; no es un compromiso.

| Día | Trabajo |
|---|---|
| 1 | Pasos 1 a 4 |
| 2 | Cámara y primera ejecución |
| 3 y 4 | Ajuste de umbrales |
| 5 y 6 | Videos de prueba, anotación e informe |
| 7 a 11 | Fase 2: cinturón |

## 14. Lista de control

- [ ] Entorno creado
- [ ] Dependencias instaladas
- [ ] Código copiado
- [ ] 11 pruebas pasan
- [ ] Modelos descargados
- [ ] Celular como cámara
- [ ] Guion de prueba superado
- [ ] Videos de prueba anotados
- [ ] Informe de resultados
- [ ] (Fase 2) Dataset revisado, modelo entrenado y evaluado

## 15. Riesgos, seguridad y licencias

| Riesgo | Respuesta |
|---|---|
| Gafas o giros ocultan los ojos | Mostrar no determinado; recalibrar |
| El rostro se pierde al bajar mucho la cabeza | Subir un poco la cámara; probar cabeceos moderados |
| La mano tapa el celular | Mostrarlo más de frente o ajustar el modelo |
| Sin voz en español | Instalar una voz en español en Windows o poner `voz: false` |

- **Seguridad:** nunca provoques distracciones ni cierres los ojos conduciendo. Las pruebas se hacen sentado en casa o con el carro estacionado y apagado, en un lugar ventilado.
- **Licencias:** Ultralytics se usa bajo AGPL-3.0 para este trabajo académico; un uso comercial exige revisarlo. Anota la fuente de cada dataset y video.

## 16. Qué está verificado y qué no

**Probado** (Linux, Python 3.13, CPU): las 11 pruebas automáticas; `main.py` de punta a punta sobre un video sintético, con YOLO26n real y el análisis facial sustituido por un doble; la preparación de recortes y un entrenamiento de 1 época con imágenes aleatorias.

**No probado:** MediaPipe con el modelo facial real, cámara, ventana, sonido y voz en Windows, instalación en Python 3.12, `ver_camaras.py`, `unir_detectados.py`, la ejecución completa de `evaluar.py` y la descarga del modelo facial. Los umbrales son puntos de partida.