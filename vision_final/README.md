# Monitor de conductor con YOLO (demostración académica)

Programa en Python que lee la cámara de un celular (o un video) y vigila a un conductor **simulado**. Avisa con texto en pantalla, pitido y voz cuando detecta:

| Evento | Condición | Tiempo | Fuente | Fase |
|---|---|---|---|---|
| celular | Celular visible en la zona del conductor | 1 s | YOLO26n | 1 |
| microsueno | Ambos ojos cerrados | 2 s | MediaPipe | 1 |
| bostezo | Boca muy abierta | 1,5 s | MediaPipe | 1 |
| mirada | Cabeza girada más de 25° | 3 s | MediaPipe | 1 |
| cabeceo | Cabeza caída más de 18° | 1,5 s | MediaPipe | 1 |
| bebida | Botella, copa o taza visible | 2 s | YOLO26n | 1 |
| ausente | Ni rostro ni persona | 3 s | Ambos | 1 |
| sin_cinturon | Torso clasificado sin cinturón | 3 s | Modelo propio | 2 |

Reglas comunes: se toleran fallos de 0,5 s, cada episodio genera un solo registro, la alerta se rearma tras 1 s sin la condición y "no determinado" nunca cuenta como infracción.

> Estado honesto: el programa corre de punta a punta sobre video con los modelos reales, pero **no se ha probado con cámara en vivo, ni se ha verificado el sonido, ni se han hecho las evaluaciones con videos propios**. Con la CPU libre el programa llega a 14,3 FPS sin ventana y 13,2 con ventana (antes de T16: 9,5 y 7,6), por encima de la meta de 10 FPS. Lo medido y lo pendiente está en [`evaluacion/informe-resultados.md`](evaluacion/informe-resultados.md).

---

## Guía rápida para el equipo

**Qué es:** una demo académica que vigila a un conductor *simulado* con la cámara de un celular y avisa con texto, pitido y voz. Combina dos modelos preentrenados (YOLO26n para objetos, MediaPipe para el rostro) con reglas de tiempo propias, y un clasificador de cinturón que entrenamos nosotros (Fase 2).

**Cómo está armado (de un vistazo):**

```text
cámara/video -> entrada.py -> detector.py (YOLO: persona, celular, bebida, cinturón)
                           -> rostro.py   (MediaPipe: ojos, boca, giro, cabeceo)
             -> condiciones.py (True / False / no determinado)
             -> reglas.py (¿se sostuvo X segundos? -> evento + riesgo 0-100)
             -> pantalla.py + alertas.py + registro.py (dibujo, pitido/voz, CSV + capturas)
```

**Por dónde empezar a leer:** 1) este README, 2) [`vision_final.md`](vision_final.md) (plan original con el razonamiento), 3) [`evaluacion/informe-resultados.md`](evaluacion/informe-resultados.md) (qué se midió y qué no), 4) `config.yaml` (todos los umbrales) y 5) `src/reglas.py` (el núcleo, con pruebas en `tests/`). La carpeta `.context/` guarda el contexto del proyecto (decisiones, riesgos, estado) y `.context/handoffs/001.md` resume todo el trabajo hecho.

**Para correrlo en 5 minutos:**

```powershell
git clone https://github.com/df1903/vision_final.git
cd vision_final
py -3.12 -m venv .venv ; .venv\Scripts\activate
pip install -r requirements.txt
python main.py --video videos/demo/archie_shepp_1978.mp4     # los modelos ya vienen en models/
pytest -q                                                  # 16 pruebas
```

**Qué trae este repositorio y qué no:**

| Contenido | Dónde |
|---|---|
| Código, config, pruebas, informe, plan | en el repo |
| Modelos (`models/`: YOLO26n, face_landmarker, `cinturon.pt` y `cinturon_v1.pt`) | en el repo (~21 MB) |
| Videos de demo y construidos (`videos/`) | en el repo (~68 MB) |
| Datasets pequeños: `cinturon_cls`, `cinturon_cls_v2`, `cinturon_real_check`, `mendeley_driver_risk/extraido` | en el repo |
| Dataset grande sintético `cinturon_hf_v2` (3 GB, 2500 PNG) y el ZIP original de Mendeley | **Release `datasets-v1`** de GitHub (ver sección 3) o con `python scripts/descargar_datos.py --todo` |
| `.venv/`, `salidas/`, `runs/` | no se versionan (se regeneran) |

**Resultados en una línea:** el pipeline corre de punta a punta sobre video a 13-14 FPS en CPU; el cinturón da 98,7 % en su test sintético y 1,6 % de falsas alarmas en 83 fotos reales (con sesgo declarado); **no** se ha probado con cámara en vivo ni se ha hecho la evaluación con videos propios. Detalle y límites en el informe.

---

## 1. Requisitos

- Windows 10 u 11 (los pitidos y la voz usan funciones de Windows).
- Python **3.12 de 64 bits**.
- Ruta del proyecto **sin tildes ni eñes**.
- Internet para instalar paquetes y descargar modelos.
- Un celular como cámara (opcional si solo se usan videos) y, para las pruebas del guion, un segundo celular como objeto.
- GPU opcional. El proyecto se desarrolló y midió solo en CPU (sin GPU NVIDIA); con NVIDIA, instala antes PyTorch con CUDA desde <https://pytorch.org/get-started/locally/>.
- Git y Visual Studio Code (opcional).
- Una voz de Windows en español para la voz de alertas (si no hay, el programa usa la voz por defecto; o pon `voz: false`).

## 2. Instalación

Elige **una** de las tres formas de crear el entorno virtual, desde la carpeta del proyecto (PowerShell):

```powershell
# Forma A: Python 3.12 instalado de forma normal (python.org)
py -3.12 -m venv .venv

# Forma B: Python gestionado por uv, visible para el lanzador "py" con etiqueta Astral.
# (En el equipo de desarrollo "py -3.12" falló y esta forma funcionó. Mira "py -0" para ver tu etiqueta exacta.)
py -V:Astral/CPython3.12.13 -m venv .venv

# Forma C: con uv (si la forma B tampoco funciona)
uv venv --python 3.12 .venv
.venv\Scripts\python.exe -m ensurepip
```

Después:

```powershell
.venv\Scripts\activate
python -m pip install --upgrade pip
pip install -r requirements.txt
pytest -q
```

Si PowerShell bloquea la activación: `Set-ExecutionPolicy -Scope Process RemoteSigned`. También puedes usar siempre `.venv\Scripts\python.exe` sin activar.

`requirements.txt` fija: `ultralytics==8.4.227`, `mediapipe==1.2.3`, `numpy==2.5.5`, `PyYAML==6.0.4`, `pytest==9.2.0`. Arrastran PyTorch (CPU), OpenCV (llegan `opencv-python` y `opencv-contrib-python`, misma versión 5.1.0.95; si `import cv2` falla: `pip install opencv-contrib-python==5.1.0.95 --force-reinstall --no-deps`).

**Listo cuando:** `pytest -q` dice `16 passed` (11 pruebas originales más las de `tests/test_extras.py` y `tests/test_rendimiento.py`).

## 3. Descargar modelos y datos

```powershell
python scripts/descargar_modelos.py
```

Baja a `models/`: `face_landmarker.task` (MediaPipe), `yolo26n.pt` y `yolo26n-cls.pt` (Ultralytics) e imprime el tamaño de cada uno. Si falla, descárgalos a mano:

- `face_landmarker.task`: <https://huggingface.co/litert-community/MediaPipe-FaceLandmarker/resolve/main/face_landmarker.task>
- `yolo26n.pt`, `yolo26n-cls.pt`: <https://github.com/ultralytics/assets/releases>

Para la Fase 1 **no se necesita ningún dataset**: los modelos vienen preentrenados.

Datos (solo para Fase 2 y evaluación; son ~3,3 GB y es idempotente, no vuelve a bajar lo existente):

```powershell
python scripts/descargar_datos.py --todo
# o por partes: --cinturon  --mendeley  --real-check  --videos
```

Deja los datos en `datasets/` y `videos/demo/` y escribe `datasets/fuentes.csv` con origen, revisión y licencia. Ver sección 10.

**Sin volver a descargar de las fuentes originales:** el repo ya incluye los datasets pequeños. Los grandes están en el Release `datasets-v1` (<https://github.com/df1903/vision_final/releases/tag/datasets-v1>): `cinturon_hf_v2_parte*.zip` (descomprimir todas en la raíz del proyecto; recrean `datasets/cinturon_hf_v2/`) y `driver_risk_behavior.zip` (colocar en `datasets/mendeley_driver_risk/`). Con ellos el script `descargar_datos.py` detecta lo existente y no descarga nada.

## 4. Ejecución

```powershell
python main.py                           # fuente del config.yaml (cámara 0 por defecto)
python main.py --camara 1                # otra cámara
python main.py --video videos/demo/archie_shepp_1978.mp4
python main.py --video http://192.168.1.5:4747/video       # cámara IP (DroidCam)
python main.py --video ruta.mp4 --sin-ventana --silencio
```

| Opción | Efecto |
|---|---|
| `--camara N` | Índice de cámara (se abre con el backend DirectShow de Windows) |
| `--video RUTA` | Procesa un archivo o una cámara IP: URL `rtsp://`, `rtmp://` o `http://` (MJPEG) |
| `--sin-ventana` | Solo procesa y registra (sin ventana de OpenCV) |
| `--silencio` | Fuerza sin pitido ni voz (útil en lotes) |
| `--config RUTA` | Usa otro archivo de configuración |

- **Teclas** (con ventana): `q` cierra, `c` recalibra.
- **Calibración:** en vivo (cámara local o IP), los primeros 5 s (`calibracion_s`) toman como base de giro y cabeceo la posición actual: **mira al frente**. En archivos de video no hay calibración automática; solo si pulsas `c`. Por eso, graba los videos de evaluación mirando de frente a la cámara.
- **Salidas:** cada ejecución crea `salidas/AAAAMMDD_HHMMSS/` con `eventos.csv`, `capturas/` (un jpg por evento) y `resumen.txt` (duración, eventos, riesgo máximo y FPS medio de procesamiento). Si dos ejecuciones caen en el mismo segundo, la segunda añade sufijo `_1`, `_2`...
- Las capturas contienen fotogramas de quien aparezca en el video: **no las publiques** si hay personas reales.

## 5. Conectar el celular como cámara

- **Android con Windows 11:** en Enlace Móvil, administra los dispositivos, vincula el celular y activa "Usar como cámara conectada". Guía: <https://support.microsoft.com/windows/apps/phonelink/use-your-mobile-device-s-camera>
- **iPhone, o Android con otra versión de Windows:** instala Iriun Webcam en el celular y en el PC (<https://iriun.github.io/>). USB responde mejor que wifi.

### Cámara IP con DroidCam

DroidCam expone el celular como stream MJPEG por wifi; no hace falta el cliente de PC ni un índice de cámara:

1. Instala DroidCam en el celular y conecta el celular y el PC a la misma red wifi.
2. Abre la app: muestra una IP y el puerto (4747), por ejemplo `192.168.1.5:4747`.
3. En el PC, comprueba que responde (o ábrelo en el navegador): `http://192.168.1.5:4747/video`.
4. Ejecuta:

```powershell
python main.py --video http://192.168.1.5:4747/video
```

No uses `--camara` con esto. Si Windows pregunta por el firewall, permite Python en redes privadas. La URL también sirve en `fuente` de `config.yaml`. Es una fuente en vivo: calibra al arrancar y usa el reloj para los tiempos. Si el stream se corta, el programa termina e informa "Se perdió la conexión con la cámara." (no reintenta solo).

Para ver qué índices de cámara existen:

```powershell
python scripts/ver_camaras.py
```

Este script **abre las cámaras** y muestra una imagen por cada una; pulsa una tecla para pasar a la siguiente. Pon el número correcto en `fuente` dentro de `config.yaml`.

**Montaje:** celular horizontal y fijo, a la altura de la cara o un poco por debajo, a 50-80 cm, de frente o en diagonal, mostrando cara y torso, con buena luz.

### Guion de prueba (pendiente de ejecutar con cámara real)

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

## 6. Ajustes de `config.yaml`

| Clave | Valor por defecto | Para qué sirve |
|---|---|---|
| `fuente` | `0` | Cámara 0, 1, 2... o ruta a un video |
| `espejo` | `false` | `true` para ver la imagen como espejo |
| `zona_conductor` | `[0.0, 0.0, 1.0, 1.0]` | Recorte `x1, y1, x2, y2` (proporción de la imagen); recórtalo si alertan los pasajeros |
| `modelos.yolo` | `models/yolo26n.pt` | Detector de persona, celular y bebida |
| `modelos.rostro` | `models/face_landmarker.task` | Modelo facial de MediaPipe |
| `modelos.cinturon` | `models/cinturon.pt` | Clasificador de cinturón; `""` lo desactiva |
| `confianza.persona / celular / bebida / cinturon` | 0,50 / 0,35 / 0,45 / 0,70 | Umbrales de confianza. Bajar `celular` si no ve el celular |
| `umbrales.ojo_cerrado` | 0,50 | Parpadeo de 0 a 1 en ambos ojos. Bajar si no detecta ojos cerrados; subir si hay falsos microsueños (mira el valor "ojos" en pantalla) |
| `umbrales.boca_abierta` | 0,60 | Apertura de mandíbula (0 a 1) para bostezo |
| `umbrales.giro_grados` | 25 | Giro de cabeza para "mirada" |
| `umbrales.cabeceo_grados` | 18 | Caída de cabeza para "cabeceo" |
| `umbrales.signo_cabeceo` | 1 | Cambiar a -1 si el cabeceo se activa al **subir** la cabeza o nunca. **Sin verificar** (ver informe) |
| `tolerancia_s` | 0,5 | Fallos cortos que no reinician el contador |
| `rearme_s` | 1,0 | Tiempo sin la condición para volver a alertar |
| `calibracion_s` | 5 | Duración de la calibración en vivo |
| `eventos.<nombre>` | `duracion`, `puntos`, `mensaje` | Tiempo de regla, puntos de riesgo y texto de cada evento |
| `riesgo_bajada_por_s` | 2,0 | Puntos que baja el riesgo conduciendo bien |
| `voz`, `sonido` | `true` | Voz y pitido |
| `salida` | `salidas` | Carpeta de resultados |
| `rendimiento.yolo_cada` | 1 | Corre YOLO cada N fotogramas y reutiliza las últimas detecciones. 1 = todos. Con 2 se pierden las bebidas del clip de prueba |
| `rendimiento.cinturon_cada` | 5 | Corre el clasificador de cinturón cada N fotogramas con persona y reutiliza el último valor. 1 = todos. Con 10 apareció un `sin_cinturon` falso en el demo |
| `rendimiento.imgsz` | (sin definir: 640) | Tamaño de entrada de YOLO. Con 480 se pierden las bebidas del clip de prueba |

Otros ajustes útiles: si va lento, usa menor resolución en la app de cámara; si el celular no se ve, mejora luz y acércalo. **Los umbrales son puntos de partida**: no se han calibrado con webcam frontal.

## 7. Fase 2: detector de cinturón

Se usa un **clasificador** (YOLO26n-cls) sobre el recorte del torso (persona más grande de YOLO26n, sin el 25 % superior; la función `recorte_torso` de `src/detector.py` se usa igual al preparar datos y al inferir). Clases: `con_cinturon` (0) y `sin_cinturon` (1). Resultado menor al umbral `confianza.cinturon` = "no determinado".

### 7.1 Con el dataset sintético de Hugging Face (sin cuenta)

`datasets/cinturon_hf_v2/` viene de `c3rl/seatbelt-detection-v2` (2500 imágenes generadas por IA, Apache-2.0), bajado con `descargar_datos.py --cinturon`.

```powershell
python scripts/preparar_cinturon.py datasets/cinturon_hf_v2 datasets/cinturon_cls --formato carpetas --con seatbelt --sin noseatbelt --semilla 0
python scripts/entrenar_cinturon.py --datos datasets/cinturon_cls --epocas 50 --paciencia 10 --horas 1.0 --device cpu
```

- `preparar_cinturon.py`: recorta el torso por persona, descarta imágenes sin persona, elimina duplicados exactos (md5) y casi duplicados (dHash, distancia Hamming <= 4) de val/test respecto a train, y reparte 70/15/15 estratificado.
- `entrenar_cinturon.py`: entrena sobre `datasets/cinturon_cls/{train,val,test}`, guarda `models/cinturon.pt` y escribe `evaluacion/metricas_cinturon.json` (exactitud, precisión y sensibilidad de `sin_cinturon`, matriz de confusión y n por clase de **test**). El tope `--horas` manda sobre las épocas.
- `anadir_reales_cinturon.py` (sin argumentos): construye `datasets/cinturon_cls_v2` = copia de `cinturon_cls` + recortes de torso de fotos reales con cinturón (`datasets/cinturon_real_check/valid`, solo positivas) + aumentos de dominio sobre el train sintético. **No usa** `cinturon_real_check/test` para entrenar, pero ese test se usó para elegir v2 y 2 de sus 85 fotos coincidían con fotos de `valid` (fuga, ver `evaluacion/fuga_real_check.json`): la cifra válida es la de n=83 (`evaluacion/cinturon_real_check_sin_fuga.json`). Entrena con `--datos datasets/cinturon_cls_v2`. Cuidado: al ejecutarlo se regenera la carpeta `cinturon_cls_v2`.
- Comprobación con fotos reales (solo con cinturón):

```powershell
python scripts/evaluar_fotogramas.py --modo cinturon_real --splits test
```

Activa el modelo con `modelos.cinturon: models/cinturon.pt` en `config.yaml`.

**Advertencia:** las métricas son sobre imágenes sintéticas de IA y fotos reales solo positivas. No demuestran que funcione en tu montaje real. Las fotos reales son solo de la clase con cinturón (no hay negativos reales): el 1,6 % de falsa alarma (n=83) **no prueba robustez** y la sensibilidad real probablemente sea menor que la del test sintético. Además, el dedup por dHash en sintéticos es débil y puede inflar el 98,7 %. Detalle y números en el informe.

### 7.2 Con Roboflow (para quien tenga cuenta)

Los datasets de detección de Roboflow requieren cuenta gratuita y aceptar su licencia (verifícala en cada página):

- Seatbelt (Patok Tok Patok): <https://universe.roboflow.com/patok-tok-patok/seatbelt-cuunt>
- Seatbelt Detection (W1): <https://universe.roboflow.com/w1-iplpe/seatbelt-detection-qt9he-u3zjo> (CC BY 4.0)
- Dataset de la especificación original: <https://universe.roboflow.com/college-704lm/seatbelt_detection_dataset> (CC BY 4.0)

1. Revisa unas 50 imágenes: cámara dentro del carro, etiquetas correctas y ángulos parecidos a los tuyos.
2. "Download Dataset" en formato **YOLOv8**, descomprime en `datasets/cinturon_det/` (con `data.yaml`, `train/`, `valid/`, `test/`).
3. Mira los nombres de clase en `data.yaml` y ejecuta:

```powershell
python scripts/preparar_cinturon.py datasets/cinturon_det datasets/cinturon_cls --formato yolo --con seatbelt --sin no-seatbelt
python scripts/entrenar_cinturon.py
```

4. Revisa los recortes: si las cajas rodean solo la correa y no el torso, este método no sirve tal cual (hay que recortar por persona o entrenar un detector). Comprueba que no haya casi duplicados ni la misma persona en entrenamiento y prueba. Las tres particiones deben tener ambas clases.
5. Agrega ejemplos difíciles (correa de bolso, ropa con franjas, ropa oscura) y vuelve a entrenar.

## 8. Evaluación con videos propios (§12 de `vision_final.md`)

1. Graba videos nuevos que **no** hayas usado para ajustar umbrales, en `videos/prueba/` (mp4). Mínimo **10 eventos por tipo y 20 minutos** en total, con gafas, gorra, bostezos y celular en soporte. Necesitas la autorización de quien aparezca.
2. Anota a mano en `evaluacion/anotaciones.csv` (tiempos en segundos; plantilla):

```csv
video,evento,inicio,fin
prueba01.mp4,celular,12.0,16.5
prueba01.mp4,microsueno,40.2,43.0
prueba01.mp4,bostezo,55.0,58.0
prueba01.mp4,mirada,70.0,76.0
prueba01.mp4,cabeceo,90.0,93.0
prueba01.mp4,bebida,110.0,114.0
prueba01.mp4,ausente,130.0,135.0
```

Eventos válidos: `celular`, `microsueno`, `bostezo`, `mirada`, `cabeceo`, `bebida`, `ausente`, `sin_cinturon`.

3. Ejecuta (cambia 20 por tus minutos reales):

```powershell
python scripts/unir_detectados.py
python scripts/evaluar.py evaluacion/anotaciones.csv evaluacion/detectados.csv --minutos 20
```

`unir_detectados.py` procesa todos los mp4 de `videos/prueba/` (opciones `--carpeta`, `--salida`, `--config`). En video no hay calibración automática.

| Medida | Meta |
|---|---|
| Eventos detectados por tipo | Al menos 80 % |
| Falsas alarmas (todos los tipos) | Máximo 1 cada 5 minutos |
| Demora sobre el tiempo de la regla | Máximo 1 s |
| Velocidad (FPS en pantalla con ventana) | Al menos 10 FPS (medido con CPU libre tras T16: 13,2 con ventana, cumple; antes 7,6) |

Si no se cumplen, se reporta el resultado real. Los "videos construidos" de `videos/construidos/` (imágenes fijas) sirven para probar el flujo, **no sustituyen** esta evaluación.

## 9. Estructura de carpetas

```text
vision_final/
├── main.py                 programa principal
├── config.yaml             ajustes
├── requirements.txt  pytest.ini  .gitignore
├── vision_final.md         plan de implementación original
├── src/                    entrada, detector, rostro, condiciones, reglas, alertas, registro, pantalla
├── scripts/                descargar_modelos, descargar_datos, ver_camaras, preparar_cinturon,
│                           anadir_reales_cinturon, entrenar_cinturon, unir_detectados, evaluar,
│                           evaluar_fotogramas, videos_construidos
├── tests/                  test_reglas, test_evaluar, test_extras, test_rendimiento
├── .context/               contexto del proyecto: decisiones, riesgos, estado, handoffs
├── AGENTS.md  CLAUDE.md    instrucciones para agentes de IA (Claude Code)
├── models/                 modelos descargados y entrenados      (versionado)
├── datasets/               datos y fuentes.csv                   (versionado, salvo lo grande: Release)
├── videos/                 prueba/ (tuyos), demo/, construidos/  (versionado)
├── evaluacion/             métricas, anotaciones, informe-resultados.md
├── salidas/                resultados de cada ejecución          (no se versiona)
└── runs/                   registros de entrenamiento            (no se versiona)
```

## 10. Fuentes y licencias

Fuente: `datasets/fuentes.csv`.

| Recurso | URL | Revisión / sha | Licencia | Archivos | Bytes |
|---|---|---|---|---|---|
| Video Archie Shepp interview 1978 (Wikimedia Commons) | <https://upload.wikimedia.org/wikipedia/commons/b/b8/Archie_Shepp_interview_1978.webm> | etag bf72d36ac80089cb6f048a6d8118807d | Dominio público | 2 | 28.741.435 |
| Junhwipark/yolov5-seat-belt, carpeta `data` (export Roboflow "aleema/seat-belt-detection") | <https://github.com/Junhwipark/yolov5-seat-belt> | 6b2b1c191d768377f236ca82bb507d7a8707efd4 | CC BY 4.0 (dataset); repo AGPL-3.0 | 265 | 16.415.629 |
| Mendeley "Driver Risk Behavior" | <https://data.mendeley.com/datasets/562zj8n7xf> | sha256 87c1713ee9b036db542ebeb7cd5cf7618cc5b41e4e9286ec2741efd7985539bf | CC BY 4.0 | 2465 | 138.325.288 |
| Hugging Face `c3rl/seatbelt-detection-v2` | <https://huggingface.co/datasets/c3rl/seatbelt-detection-v2> | 5fa939d40b5f875c3b803e95fee9cafe204317da | Apache-2.0 | 2500 | 3.190.291.282 |

Notas:

- **Ultralytics (YOLO26) se usa bajo AGPL-3.0** para este trabajo académico. Un uso comercial o la distribución de un servicio exige revisar esa licencia (o la licencia empresarial de Ultralytics). `models/yolo26n.pt` y el `cinturon.pt` derivado están bajo esas condiciones.
- MediaPipe y su modelo facial: consulta la licencia de Google en su página.
- **Datasets con personas reales (Mendeley y las fotos de Junhwipark/Roboflow) sí se redistribuyen en este repositorio**, porque su licencia (CC BY 4.0) lo permite con atribución: cítalos siempre (tabla de arriba). Los rostros de Mendeley **no están anonimizados** y hay personas identificables; úsalos solo para este trabajo académico y no los reutilices para identificar personas. Los "videos construidos" y las capturas de `salidas/` derivan de esos datos. Si algún titular pide retirar su imagen, se elimina del repo.
- El dataset de Hugging Face es sintético (imágenes generadas por IA), no hay personas reales.
- DMD (<https://dmd.vicomtech.org/>, CC BY-NC-ND 4.0, mayores de 18, uso académico) **no se descargó**: sus términos los acepta el usuario.
- Anota la fuente de cada dataset y video que agregues y la autorización de quien aparezca en tus videos propios.

## 11. Seguridad

**Nunca provoques distracciones ni cierres los ojos mientras conduces.** Las pruebas se hacen **sentado en casa** o con el carro **estacionado y apagado**, en un lugar ventilado. Esta demostración no es un sistema de seguridad certificado y no debe usarse para decidir nada en conducción real.

## 12. Limitaciones conocidas (resumen)

- El clasificador de cinturón se entrenó con imágenes sintéticas de IA y fotos reales solo con cinturón: no se mide sensibilidad real.
- Mendeley es cámara lateral: no equivale a una webcam frontal.
- Bostezo, cabeceo y bebida no se han evaluado; el signo del cabeceo no está verificado.
- No se probó cámara en vivo, sonido ni voz audible.
- Todo se midió en CPU, sin GPU.

Ver [`evaluacion/informe-resultados.md`](evaluacion/informe-resultados.md).

## 13. Control de versiones

Repositorio: <https://github.com/df1903/vision_final>. Rama principal: `main`. Los commits son de quien los hace (sin atribución a herramientas de IA). Flujo sugerido: rama por cambio, `pytest -q` antes de subir, y no subir `.venv/`, `salidas/` ni `runs/`.
