# Stack

> Tecnologías aprobadas con versión y para qué se usa cada una. **Si no está aquí, no está aprobado: pregunta** antes de añadir una dependencia. Se actualiza al aprobar o retirar una tecnología.

## Lenguajes y versiones
- Python 3.12 (64 bits) — todo el proyecto, en `.venv`

## Frameworks y librerías (versiones fijadas en `requirements.txt`)
- ultralytics 8.4.227 — YOLO26n (persona, celular, bebida) y clasificador de cinturón (Fase 2)
- mediapipe 1.2.3 — Face Landmarker (API Tasks): ojos, boca, orientación de la cabeza
- numpy 2.5.5 — arrays
- PyYAML 6.0.4 — lectura de `config.yaml`
- pytest 9.2.0 — pruebas
- Instalado como dependencia (no fijado en `requirements.txt`): torch 2.15.0+cpu y torchvision (sin GPU NVIDIA); opencv-python y opencv-contrib-python 5.1.0.95 **a la vez** (misma versión; si `import cv2` falla: `pip install opencv-contrib-python==5.1.0.95 --force-reinstall --no-deps`); polars, matplotlib, pillow
- `cv2` — captura, dibujo y ventana
- Con GPU NVIDIA: PyTorch con CUDA instalado **antes**, desde https://pytorch.org/get-started/locally/

## Modelos (en `models/`, fuera de git)
- `yolo26n.pt` — release de https://github.com/ultralytics/assets/releases
- `face_landmarker.task` — https://huggingface.co/litert-community/MediaPipe-FaceLandmarker
- `yolo26n-cls.pt` — modelo base del clasificador de cinturón
- `cinturon.pt` — Fase 2 (v2 activo), entrenado con `scripts/entrenar_cinturon.py`; `cinturon_v1.pt` es la versión previa

## Infra y servicios
- Celular como cámara: Enlace Móvil (Android + Windows 11) o Iriun Webcam (iPhone u otro; USB mejor que wifi)
- Colab con GPU — opcional, solo para entrenar el cinturón sin GPU local
- Roboflow Universe — alternativa de datasets de cinturón (cuenta gratuita)

## Fuentes de datos (en `datasets/` y `videos/`, fuera de git; registro en `datasets/fuentes.csv`)
- Hugging Face `c3rl/seatbelt-detection-v2` — sintético IA, Apache-2.0 (entrenamiento del cinturón)
- Mendeley "Driver Risk Behavior" `562zj8n7xf` — CC BY 4.0, cámara lateral (evaluación a nivel fotograma)
- Junhwipark/yolov5-seat-belt (export Roboflow aleema) — CC BY 4.0, fotos reales solo con cinturón
- Wikimedia Commons, Archie Shepp interview 1978 — dominio público (video demo)
- Nota: Mendeley y Junhwipark contienen personas reales sin anonimizar: no publicar fotos, videos construidos ni capturas de personas.

## Herramientas
- Git, Visual Studio Code (extensión Python), PowerShell
- `winsound` y `System.Speech` (PowerShell) para pitido y voz: solo Windows
