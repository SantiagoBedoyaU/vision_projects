# Conventions

> Estilo no obvio, ubicación de archivos y nombres. Se lee **antes de crear un archivo nuevo**. Se actualiza al cambiar una convención.

## Estilo no obvio
<!-- Patrones a seguir/evitar que no se ven leyendo el código. No dupliques lo que ya aplica el linter/formatter. -->
- Nombres de dominio, mensajes y comentarios en español sin tildes en identificadores (`microsueno`, `cinturon`); texto visible al usuario sí con tildes.
- Condiciones tri-estado: `True` / `False` / `None` (no determinado). No colapsar `None` a `False` ni a `True`.
- Parámetros ajustables viven en `config.yaml`, no en constantes dentro del código.
- Los umbrales se ajustan con videos de ajuste; los videos de `videos/prueba/` son solo para evaluar.
- Si el resultado no cumple la meta, se reporta el real; no se maquilla.

## Dónde va cada archivo (código)
<!-- Estructura de carpetas del código fuente: qué va en cada una. -->
- `main.py` — bucle principal (entrada → detección → reglas → pantalla/alertas/registro)
- `config.yaml` — fuente, zona, modelos, umbrales, eventos
- `src/` — `entrada`, `detector`, `rostro`, `condiciones`, `reglas`, `alertas`, `registro`, `pantalla`
- `scripts/` — `descargar_modelos`, `ver_camaras`, `preparar_cinturon`, `entrenar_cinturon`, `unir_detectados`, `evaluar`
- `tests/` — `test_reglas`, `test_evaluar`
- `models/` `datasets/` `videos/prueba/` `evaluacion/` `salidas/` — datos locales, fuera de git

## Nombres
- Archivos: `kebab-case-descriptivo.md`.
- Series numeradas con prefijo de 3 dígitos (`001`, `002`...). Nunca mezclar formatos en una misma serie.
- No existe carpeta "otros": elige la categoría más cercana.

## Dónde va la información en `.context/`
1. ¿Afecta a todo el proyecto y persiste más allá de una feature? → `project/decisions.md`.
2. ¿Es específico de una feature en curso? → `sdd-NNN-<slug>/decisions.md`.
3. ¿Es el estado actual (foto del momento)? → `state/`.
4. ¿Es historia de qué pasó en una sesión? → `handoffs/`.

Estado se sobrescribe; historia se acumula (`handoffs/`, `decisions.md`).

## Cuándo crear `sdd-NNN-<slug>/`
Cuando tiene ciclo propio (planning → implementación → testing → done) **y** no cabe en una sola tarea de `state/current.md`. Si es puntual, va en `state/current.md`.
