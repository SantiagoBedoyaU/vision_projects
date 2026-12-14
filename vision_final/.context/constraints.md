# Constraints

> Restricciones no negociables. **Prevalecen si una propuesta choca con ellas; no se cambian sin una decisión registrada** en `project/decisions.md`.

## Técnicas
- Python 3.12, versiones de `requirements.txt` fijadas; sin dependencias nuevas sin aprobar.
- Ruta del proyecto **sin tildes ni eñes** (problemas de rutas con OpenCV/modelos).
- Código en UTF-8. `pantalla.py` quita tildes/ñ al dibujar (OpenCV no las pinta); los mensajes de voz sí las llevan.
- Pitido y voz son de Windows; en otros sistemas solo se imprime el aviso.
- Reglas temporales (`src/reglas.py`) y `condiciones.py` no dependen de cámara ni modelos: deben seguir probables en aislamiento.
- Tolerancia de fallos 0,5 s; un episodio = un solo registro; rearme tras 1 s sin la condición.
- "No determinado" (`None`) nunca cuenta como infracción (rostro perdido, cara muy girada, sin modelo de cinturón).
- Celular: alerta con solo aparecer en la zona del conductor 1 s; no se verifica que esté en la mano.

## Infra / despliegue
- Demo local en PC Windows 10/11, GPU opcional. Sin hardware embebido, vehículos, web, app móvil ni avisos a terceros.

## Legales o de negocio
- Ultralytics bajo AGPL-3.0 (trabajo académico); uso comercial exige revisión.
- Datasets: verificar y anotar licencia y fuente. DMD: mayores de 18, uso académico, CC BY-NC-ND 4.0; no publicar clips ni capturas modificadas.
- Videos con personas: solo con autorización de quien aparezca.
- Fuera de alcance: uso nocturno, identificación de personas.

## Rendimiento (metas de evaluación)
- Detección ≥ 80 % por tipo de evento.
- Falsas alarmas ≤ 1 cada 5 min (todos los tipos).
- Demora sobre el tiempo de la regla ≤ 1 s.
- ≥ 10 FPS con ventana.
