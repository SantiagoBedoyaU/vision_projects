# Requirements

> Requisitos globales del proyecto. El detalle de una feature va en su `sdd-NNN-<slug>/spec.md`. Fuente completa: `vision_final.md`.

## Funcionales
- Tomar video de la cámara de un celular (o archivo) y analizar solo la zona del conductor.
- Detectar 7 eventos en Fase 1 (celular, microsueño, bostezo, mirada, cabeceo, bebida, ausente) y cinturón en Fase 2.
- Alertar con texto en pantalla, pitido y voz sin bloquear el video.
- Medidor de riesgo 0-100, calibración de 5 s al inicio (recalibrable con `c`).
- Registrar eventos en CSV con captura y generar resumen del viaje.
- Procesar videos grabados para evaluar y comparar contra anotaciones manuales.

## No funcionales
- Windows 10/11, Python 3.12, GPU opcional.
- ≥ 10 FPS; ≥ 80 % detección por tipo; ≤ 1 falsa alarma/5 min; demora ≤ 1 s sobre la regla.
- Reglas temporales probables sin cámara ni modelos (11 pruebas automáticas).
- Resultados honestos: se reporta lo medido aunque no cumpla la meta.

## Fuera de alcance
- Hardware embebido, instalación en vehículos, web o app móvil, avisos a terceros, uso nocturno, identificación de personas.
- Verificar que el celular esté en la mano (uno en soporte también alerta).
