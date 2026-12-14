# Estado actual

> Foto del momento. Se sobrescribe en cada cierre de sesión; el histórico va en `handoffs/`. Última actualización: 2026-12-04.

## Fase actual
Fase 1 (celular, microsueño, bostezo, mirada, cabeceo, bebida, ausente) y Fase 2 (cinturón, `models/cinturon.pt` v2 activo) **implementadas y verificadas por consola en CPU** (sin cámara en vivo). `pytest -q`: 16 pruebas pasan. FPS (CPU libre): 13,2 con ventana y 14,3 sin ventana (meta >= 10). Detalle en `evaluacion/informe-resultados.md`.

## Pendientes del USUARIO
- [ ] Probar con cámara real (webcam o celular) y ejecutar el guion de prueba (README §5, §9 de `vision_final.md`).
- [ ] Comprobar que pitido y voz se oyen (voz en español).
- [ ] Grabar videos propios >= 20 min con >= 10 eventos por tipo, anotarlos en `evaluacion/anotaciones.csv` y correr `unir_detectados.py` + `evaluar.py` (§12).
- [ ] Evaluar bostezo, cabeceo y bebida (sin evaluar).
- [ ] Verificar el signo del cabeceo (`umbrales.signo_cabeceo`; -1 si alerta al subir la cabeza).
- [ ] Recalibrar umbrales con webcam frontal (`ojo_cerrado`, `boca_abierta`, `giro_grados`, `cabeceo_grados`, `confianza.celular`) con videos distintos a los de evaluación.
- [ ] Conseguir negativos reales de cinturón (personas sin cinturón, con autorización) y reevaluar.
- [ ] `git add` / `git commit` cuando se decida, sin atribución a Claude (no se hizo ningún commit).

## Avance
| Bloque | Estado |
|---|---|
| Workspace y contexto (`.context/`) | hecho |
| Entorno, código, pruebas, modelos (T0-T5) | hecho |
| Dataset y entrenamiento cinturón (T6-T9) | hecho, con sesgo declarado |
| Revisión y arreglos (T10, T12), verificación e2e (T13) | hecho |
| README e informe (T11) y rendimiento (T16) | hecho |
| Cierre de contexto (T14) | hecho |
| Evaluación §12 con videos propios, cámara en vivo, sonido | pendiente del usuario |
