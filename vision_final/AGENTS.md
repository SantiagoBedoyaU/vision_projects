# AGENTS.md

> Fuente portable de instrucciones para agentes de IA. Mantén este archivo corto: solo hechos y reglas.
> El detalle vive en `.context/` y se lee **bajo demanda** (no lo cargues todo de entrada).

## Proyecto
Monitor de conductor con YOLO: demo académica en Python que usa la cámara de un celular (o un video) para vigilar a un conductor simulado y alertar con texto, pitido y voz. Responsable: Daniel Felipe Franco Rincón. Estado: implementado y verificado por consola en CPU (sin cámara en vivo ni sonido verificados); plan en `vision_final.md` y `.context/project/execution-plan.md`; resultados en `evaluacion/informe-resultados.md`.
Fase 1: celular, microsueño, bostezo, mirada, cabeceo, bebida, ausente. Fase 2: cinturón (clasificador propio).

## Comandos
- Entorno (PowerShell): `py -3.12 -m venv .venv` · `.venv\Scripts\activate` · `pip install -r requirements.txt`
- Modelos: `python scripts/descargar_modelos.py`
- Datos (~3,3 GB, idempotente): `python scripts/descargar_datos.py --todo` (o `--cinturon --mendeley --real-check --videos`)
- Ejecutar: `python main.py` (`--camara N` | `--video ruta` | `--sin-ventana`)
- Tests: `pytest -q` (16 pasan)
- Evaluar fotogramas: `python scripts/evaluar_fotogramas.py --modo cinturon_real --splits test`
- Evaluar: `python scripts/unir_detectados.py` y `python scripts/evaluar.py evaluacion/anotaciones.csv evaluacion/detectados.csv --minutos N`
- Lint/format: no definido (no añadir sin aprobar)

## Plan y orden de trabajo
Seguir `vision_final.md` por pasos en orden (1 entorno, 2 dependencias, 3 código, 4 pruebas+modelos, 5 celular, 6 ejecutar/ajustar, luego evaluación y Fase 2). No pasar al siguiente hasta cumplir su "Listo cuando". Roadmap resumido: `.context/project/roadmap.md`.

## Inicio de sesión (leer en este orden)
1. `.context/state/current.md`
2. El último `.context/handoffs/NNN.md` (si existe)
3. Si la tarea pertenece a una feature con spec: su `.context/sdd-NNN-<slug>/`

## Conocimiento del proyecto (leer solo si hace falta)
| Cuándo | Archivo |
|---|---|
| Antes de añadir una dependencia o tecnología | `.context/stack.md` (si no está aquí, no está aprobado: pregunta) |
| Antes de proponer algo estructural | `.context/constraints.md` (prevalece sobre tus propuestas) |
| Antes de crear un archivo o nombrar algo | `.context/conventions.md` |
| Al tocar la lógica del dominio | `.context/rules.md` *(si existe)* |
| Al cambiar componentes o su comunicación | `.context/architecture.md` *(si existe)* |
| Al tomar o consultar decisiones previas | `.context/project/decisions.md` |
| Bugs ya conocidos (no los redescubras ni arregles sin que se pida) | `.context/state/known-issues.md` *(si existe)* |

## Cómo trabajar
- Cambios pequeños y verificables; ejecuta los tests antes de dar algo por terminado.
- Si hay ambigüedad en el alcance, pregunta antes de implementar.
- No añadas dependencias, carpetas de primer nivel ni abstracciones que no se hayan pedido.
- Para features grandes, usa el flujo de specs (skill `new-feature-spec` si existe).
- Una decisión que persiste → regístrala en `project/decisions.md`.

## Reglas duras
- Nunca leas ni escribas `.env*`, claves ni credenciales (también lo bloquea un hook).
- Nunca hagas `push --force` ni borres historial de git.
- Nunca simular detecciones ni inventar resultados/métricas: si falta modelo, dataset o video, informar.
- "No determinado" (`None`) nunca cuenta como infracción.
- Umbrales de `config.yaml` son puntos de partida; no ajustarlos con los videos de evaluación.
- Pruebas físicas solo sentado en casa o con el carro apagado y estacionado; nunca provocar distracciones conduciendo.
- No publicar ni subir videos, capturas o datasets con personas (requiere autorización); respetar licencias de datasets.

## Cierre de sesión
Al terminar un bloque de trabajo relevante, ejecuta la skill `close-session`
(actualiza `state/`, crea el siguiente handoff y registra decisiones).
