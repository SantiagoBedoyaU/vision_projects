# Architecture

> Componentes del sistema y cómo se comunican. Estable: **solo cambia si cambia una decisión estructural**, no en cada feature.

## Componentes
- `entrada.py` — cámara en vivo o video; devuelve fotograma + tiempo (reloj en vivo, tiempo de video en archivo)
- `detector.py` — YOLO26n: persona, celular, bebida (botella/copa/taza); clasificador de cinturón opcional (Fase 2)
- `rostro.py` — MediaPipe Face Landmarker: parpadeo, apertura de boca, giro y cabeceo
- `condiciones.py` — convierte detecciones y medidas en `True/False/None` por evento
- `reglas.py` — `Regla` (duración sostenida, tolerancia, rearme), `MotorReglas`, `MedidorRiesgo` 0-100
- `pantalla.py` / `alertas.py` / `registro.py` — dibujo, pitido+voz sin bloquear, CSV + capturas + resumen

## Comunicación
- `main.py` recorta la zona del conductor y llama a `detector.detectar(zona)` y `rostro.analizar(zona, t)`
- detecciones + cara → `condiciones.evaluar(...)` → dict de condiciones → `MotorReglas.actualizar(condiciones, t)` → eventos disparados
- eventos → puntos al `MedidorRiesgo`; el peor evento → aviso en pantalla y `Alertas.avisar` (graves: `microsueno`, `cabeceo`)
- Calibración: 5 s al arrancar en vivo (tecla `c` recalibra); mediana de giro/cabeceo como base

## Datos
- `config.yaml` — única fuente de parámetros
- `salidas/<AAAAMMDD_HHMMSS>/` — `eventos.csv`, `capturas/`, `resumen.txt` (lo escribe `registro.py`)
- `evaluacion/anotaciones.csv` (manual) y `evaluacion/detectados.csv` (`unir_detectados.py`)
- `models/`, `datasets/`, `videos/` — locales, no versionados
