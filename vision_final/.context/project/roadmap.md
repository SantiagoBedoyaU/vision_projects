# Roadmap

> Fases planeadas del proyecto completo, con objetivo y criterio de salida. La fase actual vive en `state/current.md`; este archivo es el plan, no dónde estás. Detalle y cronograma estimado (3-4 h/día): `vision_final.md` §13.

## Fase 1 — Monitor en vivo + evaluación (días 1-6)
- Objetivo: pasos 1-6 de `vision_final.md` (entorno, dependencias, código, pruebas y modelos, celular como cámara, ejecutar y ajustar), luego videos de prueba, anotación e informe.
- Criterio de salida: las pruebas automáticas pasan (16 en la versión actual); guion de prueba se comporta como indica; en videos nuevos ≥ 80 % por evento, ≤ 1 falsa alarma/5 min, demora ≤ 1 s, ≥ 10 FPS (≥ 10 eventos por tipo, ≥ 20 min); informe con montaje, tabla de resultados, fallos observados.

## Fase 2 — Cinturón (días 7-11)
- Objetivo: clasificador con/sin cinturón sobre recorte del torso (revisar ~50 imágenes del dataset, `preparar_cinturon.py`, `entrenar_cinturon.py`, activar en `config.yaml`).
- Criterio de salida: precisión y sensibilidad de `sin_cinturon` reportadas sobre datos no usados en entrenamiento; informe aclara que sin cinturón físico no se demuestra funcionamiento en el montaje.
