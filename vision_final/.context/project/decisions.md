# Decisiones (globales del proyecto)

> Decisiones que afectan a todo el proyecto (las de una feature van en `sdd-NNN-<slug>/decisions.md`). Cronológico, **nunca se borra**. Una entrada por decisión.

## <AAAA-MM-DD> — <título> `<ejemplo>`
- Contexto: <situación y por qué había que decidir>
- Decisión: <qué se decidió y por qué>
- Alternativas descartadas: <cuáles y por qué>

## 2026-12-04 — Plan base en `vision_final.md` v1.0
- Contexto: demo académica de monitor de conductor; hacía falta fijar alcance, arquitectura y criterios.
- Decisión: seguir `vision_final.md` como fuente de verdad. Cámara en vivo (videos solo para evaluar), cinturón a Fase 2, YOLO26n + MediaPipe preentrenados (sin dataset en Fase 1), reglas temporales aisladas y probables, celular alerta sin comprobar mano.
- Alternativas descartadas: hardware embebido, app/web, entrenar detector de celular propio (solo si el preentrenado falla), cinturón en Fase 1.

## 2026-12-04 — Decisiones del director D1-D9 (plan de ejecución §1)
- Contexto: había que ejecutar `vision_final.md` en ESTA máquina (Windows 11, i9-13900H, sin GPU NVIDIA, Python 3.12 gestionado por uv).
- D1 Python: venv con `py -V:Astral/CPython3.12.13 -m venv .venv` (`py -3.12` falla); plan B `uv venv --python 3.12 .venv` + `ensurepip`. El README documenta las tres formas.
- D2 Versiones: se mantienen las de `vision_final.md` (todas existen y resuelven); no se adopta mediapipe 1.3.0; no se instala PyTorch CUDA. OpenCV llega doble (opencv-python + opencv-contrib-python 5.1.0.95) y se acepta; si `import cv2` falla: reinstalar `opencv-contrib-python==5.1.0.95 --force-reinstall --no-deps`.
- D3 Sin dependencias nuevas: descargas con `urllib`, imágenes con `cv2`/`numpy`.
- D4 Dataset de cinturón: HF `c3rl/seatbelt-detection-v2` (sintético IA, Apache-2.0), recortado con el mismo recorte de torso del programa en vivo. Chequeo externo con fotos reales de Junhwipark (solo con cinturón). El informe declara que las métricas son sintéticas y no demuestran funcionamiento en el montaje real.
- D5 Evaluación honesta en 3 niveles (ver D12). Los umbrales de `config.yaml` no se ajustan con estos datos.
- D6 Scripts nuevos permitidos: `descargar_datos.py`, `videos_construidos.py`, `evaluar_fotogramas.py`; test opcional `tests/test_extras.py`.
- D7 Git: `git init` sí; ningún commit ni push automático; los hace el usuario, nunca con atribución a Claude.
- D8 Cámara: ningún worker abre la cámara; ventanas de OpenCV solo en la tarea de FPS, con `--silencio`, sobre un clip que termina solo.
- D9 Cinturón activo: tras entrenar, `modelos.cinturon: models/cinturon.pt` en `config.yaml`; si el entrenamiento falla o la exactitud de test < 0,70 se deja `""` y se informa.
- Alternativas descartadas: mediapipe 1.3.0, PyTorch CUDA, dependencias nuevas.

## 2026-12-04 — Correcciones obligatorias al código de `vision_final.md` §6 (C1-C11)
- Contexto: la revisión del plan (§2) halló fallos para Windows/esta máquina.
- Decisión (resumen):
  - C1 `entrenar_cinturon.py`: `main()` + guardia `__main__` (spawn de DataLoader en Windows), argparse (`--datos --epocas --paciencia --horas --batch --workers --device`), base `models/yolo26n-cls.pt`, métricas a `evaluacion/metricas_cinturon.json`.
  - C2 `registro.py`: carpeta de salida con sufijo `_1`, `_2` si existe; `resumen` añade `FPS medio (procesamiento)`.
  - C3 `ver_camaras.py`: abrir con `CAP_DSHOW` en win32, como `entrada.py`.
  - C4 `detector.py`: extraer `recorte_torso(frame, personas)` (persona de mayor área sin el 25 % superior), usada por `sin_cinturon` y por el entrenamiento.
  - C5 `preparar_cinturon.py`: modos `--formato yolo` (original) y `--formato carpetas` (YOLO persona, `recorte_torso`, lado <= 320 px, dedup md5 y dHash 8x8 Hamming <= 4 contra train, partición 70/15/15, `--semilla 0`).
  - C6 `main.py`: `--silencio` y FPS medio real hacia `registro.resumen`.
  - C7 `unir_detectados.py`: `--carpeta --salida --config`, pasa `--silencio`.
  - C8 `alertas.py`: elegir la primera voz `es-*` instalada (Sabina es-MX) si existe.
  - C9 `descargar_modelos.py`: baja también `yolo26n-cls.pt` e imprime tamaños.
  - C10 scripts que importan `src`: `sys.path.insert(0, raíz)` antes de importar.
  - C11 `evaluar.py`: `--config` opcional; `comparar()` sin cambios.
- Alternativas descartadas: ninguna relevante; son correcciones de compatibilidad.

## 2026-12-04 — D10 Cinturón v2 (sintético IA + reales solo positivos)
- Contexto: v1 (solo sintético) dio 20 falsas "sin cinturón" sobre 85 fotos reales con cinturón del test (23,5 % en test+valid de 264).
- Decisión: v2 = train sintético + aumentos de dominio + recortes de torso de fotos reales con cinturón de `valid` (`scripts/anadir_reales_cinturon.py`; train 2494 con cinturón / 1400 sin). El test real n=85 se reduce a 83 tras quitar 2 fotos con fuga (dHash, `comprobar_fuga_real.py`); v2 da 1 falsa "sin cinturón" (1,2 %) en n=83. Activo en `config.yaml` (`models/cinturon.pt`) con sesgo declarado: solo positivos reales, sin negativos reales, el test real se usó para elegir v2, dedup dHash débil en sintéticos.
- Alternativas descartadas: dejar v1 (demasiadas falsas alarmas en reales); desactivar el cinturón (`""`).

## 2026-12-04 — D11 Rendimiento
- Contexto: con CPU libre el programa daba 9,5 FPS sin ventana y 7,6 con ventana (meta >= 10).
- Decisión: `rendimiento.cinturon_cada: 5` y `yolo_cada: 1` (sin `imgsz`). Resultado: 13,2 FPS con ventana y 14,3 sin ventana. No se saltó YOLO (`yolo_cada: 2`) ni se bajó `imgsz` a 480 porque en el clip de 20 s se perdían las 2 bebidas; `cinturon_cada: 10` añadió un `sin_cinturon` falso en el demo.
- Alternativas descartadas: `yolo_cada: 2`, `imgsz: 480`, `cinturon_cada: 10`.

## 2026-12-04 — D12 Evaluación honesta en 3 niveles
- Contexto: no hay videos propios ni cámara en vivo verificada.
- Decisión: (a) nivel fotograma con fotos reales de Mendeley (cámara lateral); (b) eventos sobre "videos construidos" con imágenes fijas y verdad por construcción; (c) evaluación §12 con videos propios = pendiente del usuario. Los resultados (a) y (b) no sustituyen (c) y no se usan para ajustar umbrales; el informe separa lo probado de lo no probado.
- Alternativas descartadas: presentar métricas de videos construidos o del cinturón sintético como rendimiento real.
