# Plan de ejecución: versión funcional completa (Fase 1 + Fase 2 cinturón + evaluación)

> Autor: director técnico (Opus). Fecha: 2026-12-04. Destinatarios: workers Sonnet y el orquestador.
> Fuente de verdad funcional: `vision_final.md` (§6 código). Este archivo dice **cómo** ejecutarlo en ESTA máquina, con qué correcciones y en qué orden.
> Regla transversal: no simular detecciones ni inventar métricas. Todo número del informe sale de un comando ejecutado y su salida se pega en el reporte del worker.

---

## 0. Entorno real investigado (2026-12-04)

### 0.1 Verificado (con comando ejecutado)
| Tema | Resultado | Evidencia |
|---|---|---|
| Ruta del proyecto | `C:\Users\Admin\Downloads\vision_final`, sin tildes ni eñes | ok |
| Python 3.12 | **Existe 3.12.13 64 bits (gestionado por uv, etiqueta Astral)** | `py -0` → `-V:Astral/CPython3.12.13` |
| `py -3.12` | **FALLA** ("No suitable Python runtime found") | hay que usar `py -V:Astral/CPython3.12.13` |
| Otros Python | 3.13.5 (default), 3.13.7, 3.14.4 | no usar |
| uv | 0.11.8 (plan B para crear el venv) | `uv --version` |
| git / gh | git 2.50.1; gh CLI instalado | proyecto **no** es repo git aún |
| GPU | **Sin NVIDIA** (Intel Iris Xe). `nvidia-smi` no existe → todo en CPU | Win32_VideoController |
| CPU / RAM / disco | i9-13900H 14C/20T, 42,5 GB RAM, 407 GB libres en C: | |
| Cámara | PnP "USB2.0 HD UVC WebCam" estado OK. **No se abrió** (por instrucción: cámara = no verificable) | Get-PnpDevice |
| Voces TTS | Microsoft **Sabina Desktop es-MX** y Zira en-US | System.Speech |
| Internet | Sí. Hugging Face ~34 MB/s | descarga de 100 MB en 3,1 s |
| PyPI (cp312 win_amd64) | Existen todas las versiones fijadas: ultralytics 8.4.227 (última), mediapipe 1.2.3 (hay 1.3.0), numpy 2.5.5, PyYAML 6.0.4, pytest 9.2.0 | `pip index versions` |
| Resolución de dependencias | `pip install --dry-run -r requirements.txt` resuelve **sin conflicto**. Arrastra torch 2.15.0 (CPU), torchvision 0.29.2, opencv-python 5.1.0.95 **y** opencv-contrib-python 5.1.0.95 (mediapipe), polars, matplotlib | report.json del dry-run |
| face_landmarker.task | URL HF del doc → 200, 3.758.596 bytes. Espejo Google `storage.googleapis.com/mediapipe-models/face_landmarker/face_landmarker/float16/latest/face_landmarker.task` mismo tamaño | curl -I |
| yolo26n.pt | `github.com/ultralytics/assets/releases/download/v8.4.0/yolo26n.pt` → 200, 5.544.453 bytes. `yolo26n-cls.pt` → 200, 5.786.434 bytes | curl -I |
| `attempt_download_asset("models/yolo26n.pt")` | En 8.4.227 descarga de release v8.4.0 y guarda en la ruta dada (models/) | lectura del wheel |
| API mediapipe 1.2.3 usada en `rostro.py` | **Correcta y ejecutada** en venv temporal: `BaseOptions(model_asset_buffer=...)`, `FaceLandmarkerOptions`, `RunningMode.VIDEO`, `detect_for_video`, `category_name`, matriz 4x4 numpy, 52 blendshapes con `eyeBlinkLeft/Right`, `jawOpen` | probe con modelo real |
| Convención de ángulos | Retrato frontal real → giro 0,2°, cabeceo -0,3° (sin salto a ±180°). Persona mirando de lado → giro 35° | probe |
| OpenCV 5.1.0 | `CAP_DSHOW` existe; decodifica webm VP9; escribe/lee mp4 `mp4v` | probe |
| API ultralytics 8.4.227 | `Results.probs.top1/top1conf`, `trainer.best`, `ClassificationMetrics.top1`, `val(split="test")` con carpeta `test/` en clasificación, carpeta `val/` aceptada | lectura del wheel |

### 0.2 Datasets y videos SIN cuenta ni API key (verificados)
| Recurso | Licencia | Contenido real observado | Uso decidido |
|---|---|---|---|
| **HF `c3rl/seatbelt-detection-v2`** (rev `5fa939d40b5f875c3b803e95fee9cafe204317da`) | Apache-2.0 | 2500 PNG 1024x1024: `seatbelt/` 1500, `noseatbelt/` 1000. **Imágenes fotorrealistas generadas por IA** (conductores de bus/transporte, plano medio). 3,19 GB. Sin gating. Sin particiones | **Dataset principal de Fase 2** (entrenar/val/test) |
| HF `c3rl/seatbelt-detection` y `huajianhuakai/seatbelt-detection` | MIT | 5000 dibujos geométricos sintéticos (rectángulos/círculos) | **Descartados** (no se parecen a personas) |
| GitHub `Junhwipark/yolov5-seat-belt` → `data/` (export Roboflow "aleema/seat-belt-detection", CC BY 4.0) | CC BY 4.0 (dataset), repo AGPL-3.0 | Fotos **reales** con cinturón; una sola clase `seat_belt` (cajas sobre la correa); 606/179/85 | **Chequeo externo de dominio real** (solo positivos: tasa de falsas "sin_cinturon") con `data/test` y `data/valid` |
| **Mendeley `562zj8n7xf`** "Driver Risk Behavior" | CC BY 4.0 | ZIP 138.325.288 bytes, sha256 `87c1713ee9b036db542ebeb7cd5cf7618cc5b41e4e9286ec2741efd7985539bf`. Fotos reales en cabina, 1920x1080, YOLO txt, clases Neutral / Distraction / Microsleep / Cellphone Use. **Rostros anonimizados** (efecto en MediaPipe NO verificado) | Evaluación a nivel de fotograma (celular, y rostro si es detectable) + segmentos de videos construidos |
| Wikimedia Commons "Archie Shepp interview 1978.webm" | Dominio público | 86 s, 640x480, 29,97 fps, rostro en 494/515 muestras | Prueba de humo de `main.py` + medida de FPS |
| Roboflow (los 3 del §10) | CC BY 4.0 / ver página | Requieren cuenta + API key | **No se usan automáticamente**; se documentan en README para el usuario |
| DMD | CC BY-NC-ND, requiere aceptar términos | — | No se descarga (lo acepta el usuario) |

URLs exactas:
- HF v2: lista de archivos en `https://huggingface.co/api/datasets/c3rl/seatbelt-detection-v2` (campo `siblings`); archivo: `https://huggingface.co/datasets/c3rl/seatbelt-detection-v2/resolve/5fa939d40b5f875c3b803e95fee9cafe204317da/<ruta>`.
- Mendeley: `https://data.mendeley.com/public-files/datasets/562zj8n7xf/files/35739bb9-8b9c-4c99-b2c6-4a0f49fb717d/file_downloaded` (302 a S3).
- Junhwipark: árbol `https://api.github.com/repos/Junhwipark/yolov5-seat-belt/git/trees/main?recursive=1`; archivo `https://raw.githubusercontent.com/Junhwipark/yolov5-seat-belt/main/<ruta>`.
- Video: `https://upload.wikimedia.org/wikipedia/commons/b/b8/Archie_Shepp_interview_1978.webm` (Wikimedia exige User-Agent propio: usar `monitor-conductor-academico/1.0`, sin datos personales).

### 0.3 NO verificado (lo deben verificar los workers o queda pendiente)
- `pip install` real en `.venv` del proyecto (solo dry-run) y runtime de torch/ultralytics en esta máquina.
- Inferencia YOLO26n, velocidad real (FPS), tiempo de entrenamiento en CPU.
- **Signo del cabeceo** (cabeza abajo → valor positivo según análisis de la matriz; sin imagen real de cabeza baja). Queda `signo_cabeceo: 1` y known-issue.
- Si MediaPipe detecta los rostros anonimizados de Mendeley.
- Cámara, guion de prueba en vivo, audibilidad de pitido/voz → **pendiente del usuario**.
- Evaluación §12 con videos propios (≥10 eventos por tipo, ≥20 min) → **pendiente del usuario**. Bostezo, cabeceo y bebida no tienen fuente pública adecuada → **sin evaluar**.

---

## 1. Decisiones del director (registrar en `.context/project/decisions.md` en la ola final)
- **D1 Python:** crear venv con `py -V:Astral/CPython3.12.13 -m venv .venv` (plan B: `uv venv --python 3.12 .venv` y luego `.venv\Scripts\python -m ensurepip`). README documenta ambas formas y la genérica `py -3.12`.
- **D2 Versiones:** se mantienen exactamente las de `vision_final.md` (todas existen y resuelven). No se adopta mediapipe 1.3.0. No se instala PyTorch CUDA (no hay NVIDIA). OpenCV llega doble (opencv-python + opencv-contrib-python 5.1.0.95, misma versión): se acepta; si `import cv2` falla, reinstalar solo `opencv-contrib-python==5.1.0.95 --force-reinstall --no-deps`.
- **D3 Sin dependencias nuevas.** Descargas con `urllib`; imágenes con `cv2`/`numpy`.
- **D4 Dataset de cinturón:** HF `c3rl/seatbelt-detection-v2` (sintético IA, Apache-2.0), recortado con el **mismo recorte de torso** que usa el programa en vivo (persona más grande de YOLO26n sin el 25 % superior). Chequeo externo con fotos reales de Junhwipark (solo con cinturón). El informe declara que las métricas son sobre imágenes sintéticas y no demuestran funcionamiento en el montaje real.
- **D5 Evaluación honesta en 3 niveles:** (a) fotograma real (Mendeley); (b) eventos sobre "videos construidos" con imágenes fijas reales y verdad por construcción; (c) §12 con videos propios = pendiente del usuario. Los umbrales de `config.yaml` **no** se ajustan con nada de esto.
- **D6 Scripts nuevos permitidos** (no son carpetas de primer nivel): `scripts/descargar_datos.py`, `scripts/videos_construidos.py`, `scripts/evaluar_fotogramas.py`. Test nuevo opcional: `tests/test_extras.py`.
- **D7 Git:** `git init` sí (lo pide el §4). **No** se hace commit ni push automáticamente; queda para el usuario (y nunca con atribución a Claude).
- **D8 Cámara:** ningún worker abre la cámara. Ventanas de OpenCV solo en la tarea de FPS, con `--silencio`, sobre un clip que termina solo.
- **D9 Cinturón activo:** tras entrenar, `config.yaml` → `modelos.cinturon: models/cinturon.pt` (paso 8 del §11). Si el entrenamiento falla o la exactitud de test < 0,70, se deja `""` y se informa.

---

## 2. Revisión del código de `vision_final.md` §6: correcciones obligatorias
Lo que NO se lista aquí se copia **exacto** (incluidos `reglas.py`, `condiciones.py`, `rostro.py`, `pantalla.py`, `entrada.py`, `config.yaml`, `pytest.ini`, tests). Las 11 pruebas se trazaron a mano y deben pasar sin cambios.

| Id | Archivo | Problema | Corrección |
|---|---|---|---|
| C1 | `scripts/entrenar_cinturon.py` | Sin `if __name__ == "__main__":`. En Windows los workers del DataLoader usan *spawn* y reimportan el script → error de bootstrapping / reentrenamiento recursivo | Envolver en `main()` + guardia. Añadir argparse: `--datos datasets/cinturon_cls`, `--epocas 50`, `--paciencia 10`, `--horas 1.0` (pasa `time=` a `train`), `--batch 32`, `--workers 4`, `--device cpu`. Modelo base `models/yolo26n-cls.pt`. Guardar métricas en `evaluacion/metricas_cinturon.json` (top1 test, precisión, sensibilidad, matriz de confusión 2x2, n por clase) además de imprimirlas |
| C2 | `src/registro.py` | Carpeta `salidas/AAAAMMDD_HHMMSS`: dos ejecuciones en el mismo segundo comparten carpeta y se pisan; `unir_detectados.py` aborta | Si la carpeta existe, sufijo `_1`, `_2`... (crear con `exist_ok=False` en bucle). `resumen(duracion, fps_medio=None)` añade línea `FPS medio (procesamiento): X` si se pasa |
| C3 | `scripts/ver_camaras.py` | Usa backend por defecto (MSMF) y `Entrada` usa `CAP_DSHOW`: los índices pueden no coincidir | En win32 abrir con `cv2.CAP_DSHOW`, igual que `entrada.py` |
| C4 | `src/detector.py` | El recorte del torso está embebido en `sin_cinturon`; el entrenamiento necesita el mismo recorte | Extraer función de módulo `recorte_torso(frame, personas)` → recorte o `None` (persona de mayor área, sin el 25 % superior). `sin_cinturon` la usa. Comportamiento idéntico |
| C5 | `scripts/preparar_cinturon.py` | Solo acepta detección YOLO de Roboflow; sus recortes (caja de la correa/persona) no se parecen a lo que ve el programa (§11 paso 6) | Dos modos: `--formato yolo` (código original intacto, para Roboflow) y `--formato carpetas` (nuevo): origen con subcarpetas por clase; por imagen: YOLO26n persona (conf 0,5) → `recorte_torso` → jpg (lado mayor ≤ 320 px); sin persona = se descarta y se cuenta. Dedup md5 + casi-duplicados (dHash 8x8, distancia Hamming ≤ 4) **entre** particiones: se eliminan de val/test los que se parecen a train. Partición estratificada 70/15/15 con `--semilla 0`. Imprime conteos por partición y clase |
| C6 | `main.py` | Sin forma de silenciar pitido/voz en lotes; no reporta FPS sin ventana | `--silencio` (fuerza sonido y voz en False). Acumular FPS medio real (frames / tiempo de pared) y pasarlo a `registro.resumen`. Nada más cambia |
| C7 | `scripts/unir_detectados.py` | Carpeta y salida fijas; dispara voz en cada video | Args `--carpeta videos/prueba`, `--salida evaluacion/detectados.csv`, `--config config.yaml`; pasa `--silencio` a `main.py`. Defaults = comportamiento del doc |
| C8 | `src/alertas.py` | Usa la voz por defecto (puede ser Zira en inglés) | En el comando PowerShell, seleccionar la primera voz instalada con cultura `es-*` si existe (Sabina es-MX está instalada); si no, la de defecto. Mantener hilo daemon y no encimar |
| C9 | `scripts/descargar_modelos.py` | No baja el modelo base de clasificación; `entrenar` lo bajaría a la raíz | Descargar también `models/yolo26n-cls.pt`; imprimir tamaño en bytes de cada modelo |
| C10 | scripts que importan `src` | `python scripts/x.py` pone `scripts/` en `sys.path`, `from src...` falla | En esos scripts: `sys.path.insert(0, str(Path(__file__).resolve().parents[1]))` antes de importar `src` |
| C11 | `scripts/evaluar.py` | `config.yaml` fijo | Añadir `--config` opcional (default `config.yaml`). `comparar()` **sin cambios** (lo usa el test) |

Revisado y correcto (no tocar): `rostro.py` (API real verificada), `reglas.py` (las 7 pruebas de reglas pasan por traza manual), `condiciones.py`, `entrada.py`, `pantalla.py`, `MedidorRiesgo`, `config.yaml`.

---

## 3. Convenciones para todos los workers
- Directorio raíz: `C:\Users\Admin\Downloads\vision_final`. En Git Bash: `cd /c/Users/Admin/Downloads/vision_final && ...` en **cada** comando (el cwd se reinicia).
- Python del proyecto: `.venv/Scripts/python.exe` (nunca el Python global, nunca `pip install` fuera de T0).
- Cabecera de cada archivo nuevo/modificado: UTF-8, identificadores sin tildes, mensajes al usuario con tildes.
- Prohibido: abrir la cámara, publicar/subir imágenes de personas, inventar números, tocar archivos de otra tarea de la misma ola, `rm -rf`, commits.
- Archivos temporales (hojas de contacto, probes) → `salidas/tmp/` (ignorada por git) o el scratchpad del worker.
- Cada worker termina con un reporte: archivos tocados, comandos ejecutados con su salida relevante (copiada literal), resultado del "Listo cuando", desviaciones y problemas abiertos.

---

## 4. Olas y tareas

```text
Ola 0 (secuencial) : T0
Ola 1 (paralelo)   : T1 | T2 | T3 | T4
Ola 2 (paralelo)   : T5 | T6
Ola 3 (paralelo)   : T7 (entrenamiento, largo) | T8
Ola 4 (secuencial) : T9
Ola 5 (paralelo)   : T10 (code-reviewer) | T11 (README + informe borrador)
Ola 6 (secuencial) : T12 (arreglos de revisión) -> T13 (verificación E2E) -> T14 (cierre .context)
```

---

### T0 — Entorno, estructura y dependencias (Ola 0)
- **Objetivo:** venv 3.12 en la carpeta, estructura del §4, `requirements.txt`, `pytest.ini`, `config.yaml`, dependencias instaladas.
- **Archivos:** `requirements.txt`, `pytest.ini`, `config.yaml`, `src/__init__.py`, `scripts/__init__.py`, carpetas `src scripts tests models datasets videos/prueba evaluacion salidas`, `.venv/`, `.git/` (init). `.gitignore` ya existe y contiene lo del §6.1: solo verificar, no reescribir.
- **Pasos:**
  1. `git init` (sin commit).
  2. `py -V:Astral/CPython3.12.13 -m venv .venv` (si falla: `uv venv --python 3.12 .venv` + `.venv/Scripts/python.exe -m ensurepip`).
  3. `.venv/Scripts/python.exe -m pip install --upgrade pip`.
  4. Escribir `requirements.txt`, `pytest.ini`, `config.yaml` exactos del §5/§6.1.
  5. `.venv/Scripts/python.exe -m pip install -r requirements.txt` (timeout 15 min; torch CPU ~200 MB).
- **Verificación:**
  - `.venv/Scripts/python.exe -c "import sys; print(sys.version)"` → 3.12.13.
  - `.venv/Scripts/python.exe -c "import ultralytics, mediapipe, cv2, numpy, yaml, torch; print('ok', ultralytics.__version__, mediapipe.__version__, cv2.__version__, numpy.__version__, torch.__version__, torch.cuda.is_available(), hasattr(cv2,'CAP_DSHOW'), hasattr(cv2,'imshow'))"`.
  - `.venv/Scripts/python.exe -m pip check`.
- **Listo cuando:** imprime `ok` con ultralytics 8.4.227, mediapipe 1.2.3, numpy 2.5.5; `pip check` sin conflictos; estructura creada.
- **Dependencias:** ninguna.
- **Reportar:** versiones exactas, salida de `pip check`, `pip list` de opencv*, tiempo de instalación, cualquier aviso.

### T1 — Núcleo puro y pruebas (Ola 1)
- **Objetivo:** reglas, condiciones, evaluador y las 11 pruebas pasando.
- **Archivos:** `src/reglas.py`, `src/condiciones.py`, `scripts/evaluar.py` (con C11), `tests/test_reglas.py`, `tests/test_evaluar.py`.
- **Pasos:** copiar exacto del §6; aplicar solo C11 en `evaluar.py`.
- **Verificación:** `.venv/Scripts/python.exe -m pytest -q` → `11 passed`. `.venv/Scripts/python.exe scripts/evaluar.py --help`.
- **Listo cuando:** 11 passed, 0 fallos/avisos de import.
- **Dependencias:** T0.
- **Reportar:** salida literal de pytest.

### T2 — Percepción y modelos (Ola 1)
- **Objetivo:** entrada, detector, rostro, descarga de modelos y prueba de cada módulo con imágenes reales.
- **Archivos:** `src/entrada.py`, `src/detector.py` (con C4), `src/rostro.py`, `scripts/descargar_modelos.py` (con C9), `scripts/ver_camaras.py` (con C3).
- **Pasos:**
  1. Copiar del §6 y aplicar C3, C4, C9.
  2. `.venv/Scripts/python.exe scripts/descargar_modelos.py` → `models/face_landmarker.task` (3.758.596 B), `models/yolo26n.pt` (5.544.453 B), `models/yolo26n-cls.pt` (5.786.434 B). Si falla el HF, usar el espejo de Google (§0.1).
  3. Probe (en `salidas/tmp/`, no en el repo) con las imágenes incluidas en ultralytics (`<venv>/Lib/site-packages/ultralytics/assets/bus.jpg` y `zidane.jpg`): `Detector(cfg).detectar(img)` y `Rostro(...).analizar(img, t)` con t creciente; imprimir cajas y dict de rostro; `recorte_torso` devuelve un recorte no vacío.
  4. `ver_camaras.py`: **no ejecutar** (abre cámara). Solo `python -m py_compile`.
- **Verificación:** probe imprime ≥1 persona en ambas imágenes; rostro con `parpadeo`, `boca`, `giro`, `cabeceo` numéricos en zidane.jpg; `pytest -q` sigue en 11 passed.
- **Listo cuando:** 3 modelos con tamaño esperado; probe sin excepciones con valores reales.
- **Dependencias:** T0.
- **Reportar:** tamaños, salida del probe (cajas, confianzas, giro/cabeceo), tiempo por inferencia YOLO y MediaPipe (ms, CPU).

### T3 — Salida: alertas, registro, pantalla (Ola 1)
- **Objetivo:** módulos de salida con C2 y C8.
- **Archivos:** `src/alertas.py` (C8), `src/registro.py` (C2), `src/pantalla.py` (exacto), `tests/test_extras.py` (nuevo: carpeta única de `Registro` con dos instancias seguidas; `pantalla.dibujar` sobre `numpy.zeros((480,640,3), uint8)` sin excepción).
- **Pasos:** copiar y aplicar correcciones. Prueba de voz/pitido **una sola vez**: `.venv/Scripts/python.exe -c "from src.alertas import Alertas; Alertas()._emitir('Prueba de voz del monitor', False)"` (código de salida 0; audibilidad no verificable).
- **Verificación:** `pytest -q` → 11 originales + extras pasan. Dos `Registro('salidas/tmp')` consecutivos crean carpetas distintas.
- **Listo cuando:** pruebas verdes y `_emitir` sin error.
- **Dependencias:** T0.
- **Reportar:** salida de pytest, qué voz seleccionó (imprimir el nombre en la prueba), salida de la prueba de voz.

### T4 — Descarga de datos y videos (Ola 1)
- **Objetivo:** bajar todo lo de §0.2 de forma reproducible y verificada.
- **Archivos:** `scripts/descargar_datos.py` (nuevo). Datos en `datasets/cinturon_hf_v2/{seatbelt,noseatbelt}/`, `datasets/mendeley_driver_risk/` (zip + extraído), `datasets/cinturon_real_check/{test,valid}/images/` (Junhwipark), `videos/demo/archie_shepp_1978.webm` y su conversión `videos/demo/archie_shepp_1978.mp4` (cv2, `mp4v`, mismos fps).
- **Pasos:**
  1. Script con subcomandos/flags (`--todo`, `--cinturon`, `--mendeley`, `--real-check`, `--videos`), idempotente (no rebaja lo existente), `urllib` con User-Agent `monitor-conductor-academico/1.0`, `ThreadPoolExecutor(8)` para HF, reintentos 3.
  2. HF: lista desde `siblings`, rev fijada `5fa939d4...`. Mendeley: verificar sha256 `87c1713e...539bf` y extraer con `zipfile` a carpeta propia (comprobar que ningún miembro escape de la carpeta). Junhwipark: árbol por API, solo `data/test/images`, `data/valid/images` (+ `data/README.dataset.txt` para la licencia).
  3. Escribir `datasets/fuentes.csv` (recurso, url, revisión/sha, licencia, n archivos, bytes).
- **Verificación:** conteos: 1500 + 1000 PNG; Junhwipark 85 + 179; Mendeley sha256 correcto y conteo de imágenes por clase (leer las etiquetas/carpetas y reportar la estructura real); video mp4 legible con cv2 (frames ≈ 2575).
- **Listo cuando:** todo descargado y verificado o, si algo falla, error documentado con causa (sin sustituir por datos inventados).
- **Dependencias:** T0 (usa cv2 del venv para convertir el video).
- **Reportar:** tabla de `fuentes.csv`, estructura real del ZIP de Mendeley (carpetas, clases, nº imágenes, cómo están anonimizados los rostros: mirar 5 imágenes con Read), tiempos de descarga.

### T5 — Integración `main.py` + pruebas de humo (Ola 2)
- **Objetivo:** programa completo funcionando sobre video, sin cámara.
- **Archivos:** `main.py` (C6), `scripts/unir_detectados.py` (C7).
- **Pasos:**
  1. Copiar `main.py` del §6.1 + C6; `unir_detectados.py` + C7.
  2. Humo A: `.venv/Scripts/python.exe main.py --video videos/demo/archie_shepp_1978.mp4 --sin-ventana --silencio` → `salidas/<dir>/eventos.csv`, `resumen.txt` con FPS medio.
  3. Humo B (ausente): generar en `salidas/tmp/` un mp4 de 8 s de fotogramas negros 640x480 a 30 fps; ejecutar `main.py --video ... --sin-ventana --silencio`; esperado exactamente 1 evento `ausente` en t ≈ 3,0 s (por la regla de 3 s).
  4. Humo C: `unir_detectados.py --carpeta salidas/tmp/humo_videos --salida salidas/tmp/detectados_humo.csv` con los dos videos anteriores copiados ahí (verifica C2/C7).
- **Verificación:** códigos de salida 0; CSVs con cabecera correcta; el evento `ausente` del humo B aparece en 3,0 ± 0,1 s; `pytest -q` verde.
- **Listo cuando:** A, B y C pasan.
- **Dependencias:** T1, T2, T3 (y T4 para el video).
- **Reportar:** contenido de los `resumen.txt`, eventos detectados en Archie (lista literal, sin juzgarlos como aciertos/fallos: no hay anotación), FPS medio sin ventana.

### T6 — Preparación del dataset de cinturón + revisión de 50 imágenes (Ola 2)
- **Objetivo:** `datasets/cinturon_cls/{train,val,test}/{con_cinturon,sin_cinturon}` coherente con la inferencia.
- **Archivos:** `scripts/preparar_cinturon.py` (C5, C10).
- **Pasos:**
  1. Implementar C5. Mapeo: `--con seatbelt --sin noseatbelt`.
  2. Revisión visual (§11 paso 1): hoja de contacto de 25 originales por clase (cv2, mosaico 5x5, a `salidas/tmp/revision_cinturon/`) y mirarlas con Read. Anotar: ¿la clase coincide con lo visible?, ¿hay correas en `noseatbelt`?, variedad de color de correa, tipo de vehículo/encuadre, posibles atajos (estilo, iluminación distinta por clase).
  3. `.venv/Scripts/python.exe scripts/preparar_cinturon.py datasets/cinturon_hf_v2 datasets/cinturon_cls --formato carpetas --con seatbelt --sin noseatbelt --semilla 0`.
  4. Revisar 20 recortes resultantes por clase (otra hoja de contacto): ¿se ve el torso con/sin correa tras quitar el 25 % superior?
- **Verificación:** las 3 particiones tienen ambas clases; conteos impresos; nº descartados sin persona; nº casi-duplicados eliminados; `--formato yolo` sigue funcionando con un mini dataset YOLO falso creado en `salidas/tmp/` (2 imágenes, 1 caja cada una) — esto prueba el código, no es un dataset.
- **Listo cuando:** dataset generado, revisión escrita, sin fugas md5/dHash entre train y test.
- **Dependencias:** T2 (`recorte_torso`, `yolo26n.pt`), T4 (dataset).
- **Reportar:** tabla de conteos, % etiquetas aparentemente erróneas en la muestra, observaciones de la revisión. Si > 10 % de etiquetas parecen erróneas o la correa no se ve en los recortes: **avisar al director antes de T7** (decide ajustar el recorte o seguir y declararlo).

### T7 — Entrenamiento y métricas del clasificador (Ola 3, larga)
- **Objetivo:** `models/cinturon.pt` y métricas reales sobre test no usado.
- **Archivos:** `scripts/entrenar_cinturon.py` (C1), `models/cinturon.pt`, `evaluacion/metricas_cinturon.json`, `runs/` (ignorado).
- **Pasos:**
  1. Implementar C1.
  2. Prueba corta: `--epocas 1 --horas 0.1` para validar el flujo (anotar segundos/época).
  3. Real: `--epocas 50 --paciencia 10 --horas 1.0 --device cpu` (en segundo plano; tope duro 75 min). Si s/época > 180, usar `--horas 1.0` igualmente (el tope de tiempo manda) y reportarlo.
- **Verificación:** existe `models/cinturon.pt`; JSON con top1, precisión y sensibilidad de `sin_cinturon`, matriz de confusión y n por clase de **test**; `YOLO('models/cinturon.pt').names` = {0:'con_cinturon',1:'sin_cinturon'}.
- **Listo cuando:** métricas de test reportadas (sean buenas o malas).
- **Dependencias:** T6.
- **Reportar:** épocas efectivas, tiempo total, métricas de val y test, nº imágenes por partición.

### T8 — Evaluación a nivel de fotograma y videos construidos (Ola 3, en paralelo a T7)
- **Objetivo:** medir con datos reales lo que se puede medir hoy, y ejercitar `unir_detectados.py` + `evaluar.py` de punta a punta.
- **Archivos:** `scripts/evaluar_fotogramas.py` (nuevo, C10), `scripts/videos_construidos.py` (nuevo, C10), `videos/construidos/*.mp4`, `evaluacion/construidos/anotaciones.csv`, `evaluacion/construidos/detectados.csv`, `evaluacion/fotogramas_mendeley.json`.
- **Pasos:**
  1. `evaluar_fotogramas.py --modo mendeley`: por imagen (clase según su etiqueta/carpeta real reportada por T4): `Detector.detectar` y `Rostro.analizar`. Calcular: % con celular en Cellphone (sensibilidad) y en Neutral/Distraction/Microsleep (falsos positivos); % con rostro detectado por clase; en Microsleep con rostro, % `parpadeo > ojo_cerrado`; en Distraction con rostro, % `|giro| > giro_grados` (base 0, sin calibración: declararlo). Umbrales del config, sin tocarlos.
  2. `videos_construidos.py`: 3-4 videos mp4 640x480 a 30 fps, cada uno concatenando segmentos de imágenes fijas Mendeley: Neutral (8-15 s), Cellphone (3-5 s), Microsleep (4 s), Distraction (5 s), negro "cámara tapada" (5 s), con imágenes distintas en cada segmento y orden aleatorio con semilla fija. Escribe `anotaciones.csv` por construcción (`celular`, `microsueno`, `mirada`, `ausente` con inicio/fin del segmento). Total ≥ 5 min.
  3. `unir_detectados.py --carpeta videos/construidos --salida evaluacion/construidos/detectados.csv` y `evaluar.py evaluacion/construidos/anotaciones.csv evaluacion/construidos/detectados.csv --minutos <reales>`.
- **Verificación:** scripts terminan con código 0; números impresos guardados.
- **Listo cuando:** tablas de fotograma y de eventos construidos obtenidas, con la advertencia de que son imágenes fijas.
- **Dependencias:** T5 (`main`, `unir`), T4 (Mendeley). No depende de T7.
- **Reportar:** tablas literales, n por clase, y la frase explícita: "videos construidos con imágenes fijas; no sustituyen la evaluación §12".

### T9 — Cinturón: chequeo externo + activación (Ola 4)
- **Objetivo:** medir el clasificador en fotos reales con cinturón y activarlo en el programa.
- **Archivos:** `scripts/evaluar_fotogramas.py` (añadir `--modo cinturon_real`; T8 ya terminó, sin solape), `evaluacion/cinturon_real_check.json`, `config.yaml` (solo la línea `modelos.cinturon`).
- **Pasos:**
  1. Sobre `datasets/cinturon_real_check/{test,valid}`: `Detector.detectar` → `Detector.sin_cinturon` (con el modelo cargado): contar `False` (con cinturón, correcto), `True` (falsa "sin cinturón"), `None` (no determinado: sin persona o conf < 0,70).
  2. Aplicar D9 en `config.yaml`.
  3. Humo: `main.py --video videos/demo/archie_shepp_1978.mp4 --sin-ventana --silencio` con cinturón activo (no debe fallar; anotar eventos `sin_cinturon`, sin calificarlos).
- **Listo cuando:** JSON con los 3 conteos y humo OK.
- **Dependencias:** T7, T8.
- **Reportar:** conteos y %, decisión aplicada en config.

### T10 — Revisión de código (Ola 5, agente `code-reviewer`, solo lectura)
- **Objetivo:** hallazgos de corrección, seguridad y mantenibilidad sobre `main.py`, `src/**`, `scripts/**`, `tests/**`, comparando contra §6 y la tabla §2.
- **Foco:** que nada fuera de §2 se haya desviado del §6; `None` nunca cuenta como infracción; extracción de ZIP segura; sin rutas absolutas ni datos personales en código; manejo de errores en descargas; consistencia de `recorte_torso` entre entrenamiento e inferencia; posibles fugas train/test.
- **Salida:** lista severidad/archivo:línea/problema/arreglo + resumen de 5 líneas. No modifica archivos.
- **Dependencias:** T9.

### T11 — README e informe (Ola 5, en paralelo a T10)
- **Archivos:** `README.md` (raíz), `evaluacion/informe-resultados.md`.
- **README:** requisitos; instalación (D1 con las 3 formas); descarga de modelos y datos; ejecución (`--camara`, `--video`, `--sin-ventana`, `--silencio`, teclas `q`/`c`, calibración); conectar celular (§8); ajustes de `config.yaml` (§9); Fase 2 (con HF y con Roboflow para quien tenga cuenta); evaluación con videos propios (§12, plantilla de `anotaciones.csv`); fuentes y licencias (tabla de `datasets/fuentes.csv`, AGPL de Ultralytics); seguridad.
- **Informe:** entorno y versiones exactas; tabla "probado / no probado"; resultados de T1-T9 con números literales de los reportes; limitaciones (sintético IA, imágenes fijas, rostros anonimizados, sin calibración en video, CPU); metas §12 marcadas "no evaluable aún" donde corresponda; pendientes del usuario (cámara, guion de prueba, videos propios ≥ 20 min, bostezo/cabeceo/bebida, signo de cabeceo, audibilidad).
- **Listo cuando:** cada número del informe tiene su origen (archivo JSON/CSV o reporte de tarea).
- **Dependencias:** T9 (contenido); se actualiza en T13 si cambian números.

### T12 — Arreglos de la revisión (Ola 6)
- **Objetivo:** corregir hallazgos alta/media de T10 (las bajas: corregir si son triviales o anotar en known-issues).
- **Archivos:** los señalados por T10 (un único worker para evitar solapes). **No** tocar `reglas.py`/`condiciones.py` sin pasar por el director.
- **Verificación:** `pytest -q` verde; repetir el humo afectado.
- **Dependencias:** T10.

### T13 — Verificación end-to-end (Ola 6)
- **Objetivo:** demostrar desde la consola que el entregable funciona tal como dice el README.
- **Pasos (todos con `.venv/Scripts/python.exe`, salida literal al reporte):**
  1. `pip check`; `-m pytest -q`.
  2. `scripts/descargar_modelos.py` (idempotente: todo OK).
  3. `scripts/descargar_datos.py --todo` (idempotente, no rebaja).
  4. `main.py --video videos/demo/archie_shepp_1978.mp4 --sin-ventana --silencio` (con cinturón activo).
  5. FPS con ventana: clip de 20 s de Archie (`salidas/tmp/clip20.mp4`), `main.py --video salidas/tmp/clip20.mp4 --silencio` (la ventana se abre y se cierra sola al terminar el video); anotar FPS medio.
  6. `unir_detectados.py --carpeta videos/construidos --salida salidas/tmp/detectados_e2e.csv` y `evaluar.py` → mismos números que T8 (determinismo).
  7. `YOLO('models/cinturon.pt').val(data='datasets/cinturon_cls', split='test')` → mismo top1 que T7.
  8. `unir_detectados.py` por defecto con `videos/prueba/` vacío: debe terminar sin error con 0 eventos (o mensaje claro) → si falla, volver a T12.
- **Listo cuando:** todo pasa y los números coinciden con el informe; si no coinciden, se corrige el informe (nunca al revés).
- **Dependencias:** T11, T12.

### T14 — Cierre de contexto (Ola 6, último)
- **Archivos:** `.context/project/decisions.md` (D1-D9 y correcciones C1-C11), `.context/state/current.md`, `.context/state/known-issues.md` (signo de cabeceo sin verificar; dominio sintético del cinturón; rostros anonimizados; lo que deje T12), `.context/stack.md` (fuentes HF/Mendeley/GitHub; OpenCV 5.1 doble; torch CPU), handoff vía skill `close-session`.
- **Listo cuando:** el estado refleja la realidad y los pendientes del usuario están listados.
- **Dependencias:** T13.

---

## 5. Tiempos estimados (CPU, esta máquina)
| Tarea | Estimado | Tope |
|---|---|---|
| T0 instalación | 5-10 min | 20 min |
| T4 descargas (3,3 GB) | 3-6 min | 20 min |
| T6 preparación (2500 imágenes YOLO CPU) | 3-6 min | 15 min |
| T7 entrenamiento | 30-60 min | 75 min (`--horas 1.0`) |
| T8 videos construidos + evaluación | 10-20 min | 30 min |
| Resto | 10-20 min c/u | — |

## 6. Matriz de lo que se podrá afirmar al final
| Afirmación | Cómo se prueba | Estado esperado |
|---|---|---|
| 11 pruebas pasan en Python 3.12 / Windows | T1, T13 | verificable |
| Modelos descargados | T2, T13 | verificable |
| Programa procesa video de punta a punta con modelos reales | T5, T13 | verificable |
| `ausente` dispara a los 3 s | T5 humo B | verificable |
| Detección de celular en fotos reales de cabina | T8 (fotograma) | verificable, nivel fotograma |
| Microsueño/mirada en fotos reales | T8 | depende de la anonimización; puede quedar "no evaluable" |
| Bostezo, cabeceo, bebida | — | **no evaluado** (sin fuente) |
| Métricas del clasificador de cinturón | T7 (test sintético) + T9 (fotos reales solo positivas) | verificable con salvedades |
| Metas §12 (≥80 %, ≤1 FA/5 min, ≤1 s, ≥10 FPS) | solo FPS medible hoy; el resto requiere videos propios | **pendiente del usuario** |
| Cámara del celular, guion en vivo, audio audible | — | **pendiente del usuario** |
