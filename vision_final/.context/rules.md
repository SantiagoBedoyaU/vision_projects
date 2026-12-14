# Rules

> Reglas de negocio del dominio: validaciones, invariantes, cálculos. **Negocio, no estilo ni infra** (eso es `conventions.md` y `constraints.md`).

## Eventos (duración sostenida · fuente · fase)
| Evento | Condición | Seg | Fuente | Fase |
|---|---|---|---|---|
| celular | Celular visible en zona del conductor | 1 | YOLO | 1 |
| microsueno | Ambos ojos cerrados (parpadeo > 0,50) | 2 | MediaPipe | 1 |
| bostezo | Boca muy abierta (jawOpen > 0,60) | 1,5 | MediaPipe | 1 |
| mirada | Cabeza girada > 25° respecto a base | 3 | MediaPipe | 1 |
| cabeceo | Cabeza caída > 18° respecto a base | 1,5 | MediaPipe | 1 |
| bebida | Botella, copa o taza visible | 2 | YOLO | 1 |
| ausente | Ni rostro ni persona | 3 | Ambos | 1 |
| sin_cinturon | Torso clasificado sin cinturón (conf ≥ 0,70) | 3 | Modelo propio | 2 |

## Reglas comunes
- Se toleran fallos de 0,5 s sin reiniciar el contador.
- Cada episodio genera un solo registro.
- La alerta se rearma tras 1 s sin la condición.
- "No determinado" nunca cuenta como infracción.
- Con la cara muy girada (`mirada` True) los ojos no son confiables: `microsueno` = no determinado.
- Sin rostro: `mirada`, `cabeceo`, `bostezo`, `microsueno` = no determinado; `ausente` solo si tampoco hay persona.

## Riesgo (0-100)
- Cada evento disparado suma sus puntos (celular 25, microsueño 40, bostezo 10, mirada 15, cabeceo 30, bebida 10, ausente 15, sin cinturón 20).
- Baja 2 puntos/s mientras no haya ninguna condición activa. Se limita a [0, 100].
- Colores: < 35 verde, < 70 amarillo, resto rojo.

## Alertas
- Graves (`microsueno`, `cabeceo`): 3 pitidos de 2000 Hz; el resto 1 de 1200 Hz; luego voz. No se encima un aviso sobre otro.

## Evaluación
- Una anotación admite una detección en `[inicio, fin + 1 s]`; sobrantes = falsas alarmas.
- Anotaciones más cortas que la duración de la regla no se exigen.
