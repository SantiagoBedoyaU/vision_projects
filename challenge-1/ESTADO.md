# Estado del Reto 2 — dónde vamos y qué falta

Actualizado: 2026-11-16 · Rama: `reto2` (remoto) / `reorganizar-cambios` (local). Enunciado: `docs/reto/Reto-2.md`.

## Hecho

- **Repo reorganizado**: `reto_1/` congelado; `reto_2/` activo con entorno `uv` propio; `docs/` y `compartido/` en la raíz.
- **Dataset único** en `reto_2/cnn/dataset/0..3` (538 fotos de la pista: 0 PARE, 1 SIGA, 2 ZONA_ESCOLAR, 3 VELOCIDAD_60). No hay otras copias ni versiones.
- **Modelo integrado**: `reto_2/modelos/senales.keras` (MobileNet, 13 MB, entrenado con `cnn/dataset/`). Es el único `.keras` versionado; los de `modelos/entrenamiento/` se ignoran.
- **Entrenamiento**: `uv run python tools/entrenar_senales.py` entrena las 5 arquitecturas (partición 70/20/10, `seed=42`) y deja resultados en `modelos/entrenamiento/senales_reto2/`. **Esa carpeta no existe aún**: hay que correrlo de nuevo con el dataset actual (ver pendientes).
- **Simulación** (`reto_2/simulacion/index.html`): las 4 señales aparecen en la pista con fotos reales del dataset (`simulacion/senales/`, 5 por clase, sorteadas cada vuelta). Orden en la vuelta: SIGA, ZONA_ESCOLAR, VELOCIDAD_60, PARE.
- Pipeline con CNN enchufada: `reto/clasificador.py` (carga `modelos/senales.keras`, o cae al detector por color de Reto 1 si falta) y `reto/senales.py` (máscara de color propone, CNN clasifica).

## Falta (en este orden)

0. **Reentrenar las 5 arquitecturas con el dataset actual** (`uv run python tools/entrenar_senales.py`, considerar `--epocas 100`) y versionar `resultados.csv`, `particiones.csv`, matrices y curvas.
1. **Medir tiempos de inferencia y justificar el modelo integrado.** `reto_2/tools/evaluar_modelos.py` está escrito (elige top-2 por `val_loss`, calcula métricas por clase y macro en test, mide tiempo por imagen) pero **no se ha podido terminar de ejecutar**: la primera corrida pasó de 20 min sin terminar. Hay que diagnosticar dónde se atasca (carga de modelos, inferencia en CPU, o el cálculo en sí) y correrlo con `--repeticiones 20` y la salida a un archivo. Debe producir `comparativa_top2.md` y `tiempos_inferencia.csv` en la carpeta del experimento. Es el entregable 4 y la justificación pedida en el enunciado.
2. **Si el modelo elegido cambia, copiarlo a `reto_2/modelos/senales.keras`** (el único `.keras` versionado; los demás de `modelos/**` están en `.gitignore`). Sin ese archivo el pipeline usa el detector por color.
3. **Comportamientos de velocidad: implementados, falta afinar en pista.** `reto/control.py` tiene `Estado.velocidad` (NORMAL/REDUCIDA): ZONA_ESCOLAR la reduce, VELOCIDAD_60 la sube, SIGA reanuda y PARE es prioritario (detenido, ignora ZONA y VEL60; `pare_hasta_siga=False` por defecto: espera 3 s y sigue; con True espera hasta ver SIGA). `ActuadorRobot` espacia los `w` según `config.periodo_adelante_normal_s` (0,1 s) y `periodo_adelante_reducida_s` (0,5 s).  **Pendiente:** afinar esos dos periodos con el robot real hasta que las velocidades se distingan y sean estables; la guía del profesor sugiere 0,5 s y 2 s, pero con eso iba a tirones; ver el hallazgo de abajo.
4. **Simulación**: el simulador ya baja la marcha (~40 %) con velocidad REDUCIDA, pero los chips de la interfaz solo muestran PARE y SIGA. Además, el cuadrado de la foto trae su propio fondo y cinta; no se verificó visualmente (la extensión de Chrome no conectó). Revisar con `uv run main.py --index`.
5. **Demo en pista** con el robot, incluida la aparición repentina, y registro en `docs/bitacora.md`.
6. **Entregables escritos**: interpretación breve de las confusiones y justificación del modelo integrado (clasificación y tiempo de respuesta).

## Hallazgo resuelto: oneDNN hacía la CNN 50 veces más lenta (2026-11-03)

En el PC de desarrollo (i9-13900H, sin GPU, TensorFlow 2.22.0-rc0 sobre Python 3.14) una inferencia de MobileNet tardaba **~3000 ms**, incluso con un MobileNet nuevo sin nuestros pesos. Con `TF_ENABLE_ONEDNN_OPTS=0` baja a **~70 ms** (14 ms compilada con `tf.function`). Limitar hilos no ayudaba (empeoraba). `reto/clasificador.py` fija esa variable antes de importar TensorFlow. Ese retraso explicaba que el robot no reconociera el PARE a tiempo: con 2 confirmaciones eran más de 6 s.

Además, la inferencia corre en un **proceso aparte** (`reto/inferencia.py`, `config.inferencia_en_proceso`) solo con cámara o simulador: el control nunca espera a la CNN. Los hilos y la afinidad de núcleos se pueden fijar en `Config` (`hilos_inferencia`, `hilos_vision`, `afinidad_*`; por defecto, sin tocar), y `tools/medir_hilos.py` mide el efecto de cada ajuste. Con la inferencia a 70 ms no hace falta afinarlos.

Cadencia del "adelante": los valores por defecto son 0,1 s (normal) y 0,5 s (reducida); `configs/pista.json` los repite para `--config`.

## Advertencias sobre los resultados

(Los resultados anteriores se retiraron del repo; estas advertencias aplican a cualquier reentrenamiento.)

- **100 % en los 5 modelos no distingue nada.** Casi seguro hay fotos casi idénticas (ráfagas) repartidas entre train y test, que inflan el test. Si se quiere un resultado creíble, agrupar las ráfagas antes de partir y reentrenar. El enunciado pide evitar casi-duplicados entre particiones.
- ResNet50, MobileNet y DenseNet121 llegaron al tope de 50 épocas **sin converger** (seguían mejorando). Considerar 100 épocas.
- Las 20 fotos de `simulacion/senales/` salen del dataset de entrenamiento: clasificarlas en la simulación no prueba generalización.
- El dataset son recortes cercanos de la señal; en vivo el pipeline clasifica recortes de la máscara de color. Si el desempeño en vivo cae, usar `tools/preparar_senales.py` para que entrenamiento e inferencia recorten igual.

## Cómo seguir

```bash
cd reto_2
uv sync --locked                                   # TensorFlow pesa ~700 MB
uv run python -m unittest discover -s tests        # 92 tests OK
uv run python tools/entrenar_senales.py            # reentrena (solo modelos/senales.keras está en Git)
uv run main.py --index                             # simulador + pipeline
```

Pendientes menores: `temp/` y `vid/` en la raíz son locales (ignorados por Git); revisar y borrar a mano si ya no sirven.
