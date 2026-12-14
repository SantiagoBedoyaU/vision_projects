# Informe de resultados

Fecha: 2026-12-04. Proyecto: monitor de conductor con YOLO (demostración académica).

Convención: cada número lleva entre corchetes su archivo de origen. `[derivado]` indica una cuenta hecha a partir de números de ese archivo (se muestra la operación). Lo que no está en un archivo o reporte no aparece. Los FPS de la sección 4 se remidieron con la CPU libre en la verificación final (T13).

> **Advertencia general.** Los videos "construidos" usan imágenes fijas; **no sustituyen la evaluación §12** con videos propios. Las métricas del cinturón son sobre imágenes sintéticas de IA y fotos reales solo positivas; **no demuestran funcionamiento en el montaje real**. Los umbrales de `config.yaml` no se ajustaron con ninguno de estos datos.

---

## 1. Entorno y versiones exactas

Versiones leídas de `.venv\Scripts\python.exe --version` y `pip list` ejecutados al redactar este informe.

| Componente | Versión |
|---|---|
| Python (venv) | 3.12.13 |
| ultralytics | 8.4.227 |
| mediapipe | 1.2.3 |
| numpy | 2.5.5 |
| PyYAML | 6.0.4 |
| pytest | 9.2.0 |
| torch | 2.15.0 |
| torchvision | 0.29.2 |
| opencv-python | 5.1.0.95 |
| opencv-contrib-python | 5.1.0.95 |
| polars | 2.2.0 |
| matplotlib | 3.11.2 |
| pillow | 13.0.0 |
| pip | 26.3 |
| ultralytics-thop | 2.2.5 |

Modelos (`python scripts/descargar_modelos.py`, salida literal): `models\face_landmarker.task OK 3758596 bytes`, `models\yolo26n.pt OK 5544453 bytes`, `models\yolo26n-cls.pt OK 5786434 bytes`.

Equipo (de `.context/project/execution-plan.md` §0.1): Windows 11, i9-13900H (14 núcleos / 20 hilos), 42,5 GB de RAM, gráficos Intel Iris Xe, **sin GPU NVIDIA: todo en CPU**. Python 3.12.13 gestionado por uv: `py -3.12` falla ("No suitable Python runtime found") y se usó `py -V:Astral/CPython3.12.13`.

Pruebas automáticas: `pytest -q` => `16 passed` (11 originales más las de `tests/test_extras.py` y `tests/test_rendimiento.py`).

## 2. Qué se probó y qué no

| Tema | Estado | Evidencia |
|---|---|---|
| Pruebas automáticas (reglas, evaluador, extras) | Probado | `pytest -q`: 16 passed |
| Instalación real en Python 3.12 / Windows | Probado | versiones de la sección 1 |
| Descarga de los 3 modelos | Probado | tamaños en la sección 1 |
| `main.py` de punta a punta sobre video con YOLO26n y MediaPipe reales, sin ventana | Probado | `salidas/*/resumen.txt` (sección 4) |
| Evento `ausente` sobre video negro de 8 s | Probado: 1 evento `ausente` | `salidas/20261204_174437/resumen.txt` y `salidas/20261204_174947/resumen.txt` |
| `unir_detectados.py` + `evaluar.py` de punta a punta | Probado sobre videos construidos | `evaluacion/construidos/resultado_evaluar.txt` |
| Celular en fotos reales de cabina (nivel fotograma) | Medido, con salvedades (cámara lateral) | `evaluacion/fotogramas_mendeley.json` |
| Microsueño y mirada en fotos reales | Medido; muy pocas fotos con rostro detectado | `evaluacion/fotogramas_mendeley.json` |
| Clasificador de cinturón en test sintético | Medido | `evaluacion/metricas_cinturon.json` |
| Clasificador de cinturón en fotos reales con cinturón | Medido (solo positivos, n=83 tras quitar 2 fotos con fuga; el test real además se usó para elegir v2) | `evaluacion/cinturon_real_check_sin_fuga.json`, `evaluacion/fuga_real_check.json` |
| Bostezo, cabeceo, bebida | **No evaluado** (sin fuente pública adecuada). En los videos construidos aparecieron 6 `cabeceo` que cuentan como falsas alarmas (3.2) | - |
| Signo del cabeceo (`signo_cabeceo: 1`) | **No verificado** (sin imagen real de cabeza baja) | plan §0.3 |
| Cámara en vivo, ventana con cámara, calibración en vivo | **No probado** | pendiente del usuario |
| Sonido (pitido) y voz audible | **No verificado** (la voz y el pitido se invocan sin error, la audibilidad no se pudo comprobar) | pendiente del usuario |
| Guion de prueba (tabla del README) | **No ejecutado** | pendiente del usuario |
| Calibración sobre video | **No existe** (solo con tecla `c`) | diseño |
| Evaluación §12 con videos propios | **No hecha** | pendiente del usuario |

## 3. Resultados

### 3.1 Nivel fotograma con fotos reales de Mendeley (cámara lateral)

Origen: `evaluacion/fotogramas_mendeley.json`. Umbrales usados: `ojo_cerrado` 0,5; `giro_grados` 25; confianza de celular 0,35 (sin tocar). Total de imágenes: 1232; excluidas por tener varias clases: 129 (`[fotogramas_mendeley.json]`). El giro es con base 0, sin calibración.

| Clase real | n | Celular detectado | Rostro detectado | Otras medidas |
|---|---|---|---|---|
| neutral | 418 | 2 (0,5 %) | 119 (28,5 %) | giro absoluto, mediana 37,9 |
| microsueno | 200 | 0 (0,0 %) | 16 (8,0 %) | parpadeo > umbral: 1 de los que tienen rostro (6,2 %); giro abs. mediana 31,8 |
| distraccion | 279 | 2 (0,7 %) | 116 (41,6 %) | giro > umbral: 40 de los que tienen rostro (34,5 %); giro abs. mediana 17,2 |
| uso_celular | 206 | **37 (18,0 %)** | 49 (23,8 %) | giro abs. mediana 37,0 |

- Celular: sensibilidad en la clase `uso_celular` = 37/206 = 18,0 % `[fotogramas_mendeley.json]`. Falsos positivos de celular en las otras clases: 4 de 897 = 0,4 % `[fotogramas_mendeley.json]`.
- Rostro detectado en todas las clases: 119 + 16 + 116 + 49 = 300 de 418 + 200 + 279 + 206 = 1103, es decir 27,2 % `[derivado de fotogramas_mendeley.json]`.
- Lectura: con rostro detectado en tan pocas fotos, las cifras de microsueño (1 de 16) y mirada (40 de 116) tienen muy poca base y **no son una medida fiable** de esos eventos.
- El campo `advertencia` del JSON indica: cámara lateral, rostros reales sin anonimizar y giro sin calibración.

### 3.2 Videos construidos con imágenes fijas

Origen: `evaluacion/construidos/resultado_evaluar.txt` (literal):

```text
ausente       12/12 = 100%   demora extra maxima: 0.00 s
mirada        0/12 = 0%   demora extra maxima: nan s
celular       3/12 = 25%   demora extra maxima: 0.00 s
microsueno    0/12 = 0%   demora extra maxima: nan s
Falsas alarmas: 10  (8.29 cada 5 min)
```

- Hay 4 videos construidos (`construido_01` a `construido_04` en `evaluacion/construidos/anotaciones.csv`), con 12 eventos anotados por tipo (ausente, mirada, celular, microsueño) `[derivado: conteo de filas de anotaciones.csv]`. Cada segmento usa una imagen fija de Mendeley (`segmentos.csv`) o negro.
- Eventos detectados: 25 filas en `evaluacion/construidos/detectados.csv` `[derivado: conteo de filas]`. Por tipo: ausente 13, cabeceo 6, celular 3, mirada 3 `[derivado de detectados.csv]`.
- Desglose de las 10 falsas alarmas, cruzando `detectados.csv` con `anotaciones.csv` `[derivado]`: 6 `cabeceo` (no anotado en estos videos), 3 `mirada` que caen fuera de los segmentos de mirada anotados y 1 `ausente` en `construido_01.mp4` a 36,20 s. Los 3 `celular` coinciden con el segmento anotado; los 12 `ausente` acertados corresponden a los segmentos negros.
- Estos números **no miden** el rendimiento real: son imágenes fijas de cámara lateral con rostros sin calibrar. El 0 % de microsueño y mirada se corresponde con la baja detección de rostro del punto 3.1.
- Falsas alarmas "8.29 cada 5 min" es la cifra literal que imprime `evaluar.py` con el `--minutos` que se le pasó.
- **Reejecución T13 (determinismo, con cinturón activo):** `unir_detectados.py` sobre `videos/construidos` produjo 27 eventos (`salidas/tmp/detectados_e2e.csv`, no versionado) frente a 25 de `detectados.csv`: los 25 eventos anteriores se repiten idénticos y se añaden 2 `sin_cinturon` en `construido_03.mp4` (31,00 s y 52,00 s) porque el cinturón estaba activo. `evaluar.py ... --minutos 6.03` dio ausente 12/12, mirada 0/12, celular 3/12, microsueño 0/12 igual que arriba, y **12 falsas alarmas (9.95 cada 5 min)** en lugar de 10 (8.29): la diferencia son solo esos 2 `sin_cinturon`, no anotados. El resultado de arriba es el de la corrida sin cinturón.

### 3.3 Clasificador de cinturón (sintético) y chequeo con fotos reales

**Datos de entrenamiento y prueba** (`evaluacion/metricas_cinturon.json`, versión v2, y `_v1.json`):

| Partición | v1 con_cinturon | v1 sin_cinturon | v2 con_cinturon | v2 sin_cinturon |
|---|---|---|---|---|
| train | 1049 | 700 | 2494 | 1400 |
| val | 225 | 148 | 225 | 148 |
| test | 223 | 150 | 223 | 150 |

- v1 (`models/cinturon_v1.pt`): entrenado solo con imágenes sintéticas de IA. v2 (`models/cinturon.pt`, el activo en `config.yaml`): train ampliado con aumentos de dominio sobre el train sintético y recortes de torso de fotos reales con cinturón (`datasets/cinturon_real_check/valid`, solo positivas), según `scripts/anadir_reales_cinturon.py`. Train de v2 = 1049 + 1049 + 396 (132 reales x 3) = 2494 con cinturón y 700 + 700 = 1400 sin cinturón `[derivado: coincide con metricas_cinturon.json]`.
- El test sintético (373 imágenes) es el mismo en v1 y v2.

**Métricas sobre test sintético:**

| Medida | v1 `[metricas_cinturon_v1.json]` | v2 `[metricas_cinturon.json]` |
|---|---|---|
| Épocas efectivas | 26 | 16 |
| top1 val | 0,98660 | 0,98928 |
| top1 test | 0,98391 | 0,98660 |
| Precisión `sin_cinturon` (test) | 0,97368 | 0,98013 |
| Sensibilidad `sin_cinturon` (test) | 0,98667 | 0,98667 |
| Matriz de confusión test (filas real, columnas predicho; orden con_cinturon, sin_cinturon) | [[219, 4], [2, 148]] | [[220, 3], [2, 148]] |

Ambos JSON declaran: "Métricas sobre imágenes sintéticas (IA); no demuestran funcionamiento en montaje real."

**Chequeo con fotos reales, solo con cinturón (Junhwipark / Roboflow aleema)**: `False` = con cinturón (correcto), `True` = falsa "sin cinturón", `None` = no determinado (sin persona o confianza < 0,70).

| Versión | Imágenes | Correcto (con cinturón) | Falsa "sin cinturón" | No determinado | Falsas sobre determinados |
|---|---|---|---|---|---|
| v1 (test + valid) `[cinturon_real_check_v1.json]` | 264 | 111 (42,0 %) | 62 (23,5 %) | 91 (34,5 %) | 35,8 % |
| v1, solo test `[cinturon_real_check_v1.json]` | 85 | 36 | 20 | 29 | - |
| v2, solo test, **sin fuga** `[cinturon_real_check_sin_fuga.json]` | 83 | 61 (73,5 %) | 1 (1,2 %) | 21 (25,3 %) | 1,6 % (1 de 62 determinados, 61 + 1 `[derivado]`) |

- **Cifra válida para v2: la de n=83** (`cinturon_real_check_sin_fuga.json`). La versión anterior de n=85 (`cinturon_real_check.json`: 62 / 1 / 22, 72,9 % / 1,2 % / 25,9 %) se reemplaza por esta.
- **Fuga detectada** (`evaluacion/fuga_real_check.json`, `scripts/comprobar_fuga_real.py`, dHash 8x8 con Hamming <= 8): 2 de las 85 fotos de `test` real tienen coincidencia con fotos de `valid` real que se usaron para entrenar v2 (`images-61-...jpg` coincide con la foto de valid `images-44-...jpg`, Hamming 0, y con un torso de train, Hamming 4; `images-86-...jpg` coincide con la foto de valid `r60_0_653_334_...jpg`, Hamming 0; ninguna con md5 igual, son re-exportaciones de Roboflow). Se excluyeron y quedan 83 fotos.
- Para v2 solo se evalúa `test` (las fotos de `valid` se usaron para entrenar). La comparación v1 frente a v2 sobre las mismas 85 fotos dio falsas "sin cinturón" 20 (v1) frente a 1 (v2); esa comparación es sin fuga para v1 (no vio reales), pero para v2 incluía las 2 fotos con fuga.
- **El test real se usó para elegir v2** (se comparó v1 y v2 sobre él y se adoptó v2): ya no es un conjunto totalmente independiente, y la cifra de v2 puede estar algo optimista.
- **Sesgo y alcance:** las fotos reales son **solo de la clase con_cinturon**; **no hay negativos reales**. v2 se entrenó con reales solo positivos. Por eso el 1,6 % de falsa alarma **no prueba robustez**: es esperable en una clase con la que el modelo se entrenó, y probablemente la sensibilidad real a "sin cinturón" sea **menor** que el 0,98667 del test sintético (no se mide). El JSON lo advierte: "Solo fotos reales POSITIVAS (con cinturón): mide la tasa de falsas 'sin cinturón'; sin negativos reales no se mide la sensibilidad."
- Entre 21 y 25,3 % de las fotos reales quedan como "no determinado" (sin persona detectada o confianza baja); esa fracción no genera infracción.
- **Dedup débil en los sintéticos:** la eliminación de duplicados del dataset sintético se basó en dHash, que es débil para imágenes generadas por IA muy parecidas entre sí. Puede haber casi-duplicados entre particiones, lo que **inflaría** el 98,7 % (top1 0,98660) del test sintético. No se midió cuánto.
- Humo con cinturón activo: `main.py` sobre el video demo terminó con 2 eventos `sin_cinturon` y 1 `microsueno` (`salidas/20261204_183848/resumen.txt`; se repitió igual en T13, `salidas/20261204_193311/resumen.txt`). No se califican como acierto o fallo: el video (entrevista) no tiene anotación.
- Reverificación T13 del modelo: `YOLO('models/cinturon.pt').val(data='datasets/cinturon_cls_v2', split='test')` dio top1 0,98660 (373 imágenes), igual que `metricas_cinturon.json`.

## 4. Velocidad (FPS)

Valores de `FPS medio (procesamiento)` en `salidas/*/resumen.txt` (procesamiento sin ventana, CPU):

| Ejecución | Contenido | FPS medio | Archivo |
|---|---|---|---|
| 20261204_173946 | Video demo Archie (86 s) | 9,2 | `salidas/20261204_173946/resumen.txt` |
| 20261204_174505 | Video demo Archie (86 s) | 9,4 | `salidas/20261204_174505/resumen.txt` |
| 20261204_183848 | Video demo Archie (86 s), cinturón activo | 9,0 | `salidas/20261204_183848/resumen.txt` |
| 20261204_174437 | Video negro 8 s | 13,3 | `salidas/20261204_174437/resumen.txt` |
| 20261204_174947 | Video negro 8 s | 7,8 | `salidas/20261204_174947/resumen.txt` |
| 20261204_175311, 180637, 181719, 182649 | Los 4 videos construidos (en este orden, 91, 87, 91 y 93 s) | 3,5; 4,2; 4,9; 4,6 | `salidas/<carpeta>/resumen.txt` |

Esas cifras se tomaron con la CPU compartida con otros procesos (entrenamiento y evaluaciones en paralelo) y **no valen** para la meta. Se remidieron en T13 con la CPU libre:

| Ejecución (T13, CPU libre) | Contenido | FPS medio | Archivo |
|---|---|---|---|
| 20261204_193311 | Video demo Archie (86 s), sin ventana, cinturón activo | 9,5 | `salidas/20261204_193311/resumen.txt` |
| 20261204_193800 | Clip de 20 s de Archie, **con ventana** (se cerró sola), cinturón activo | 7,6 | `salidas/20261204_193800/resumen.txt` |
| 20261204_193933, 194433, 194900, 195338 | Los 4 videos construidos (91, 87, 91 y 93 s), sin ventana | 9,5; 10,0; 10,2; 10,2 | `salidas/<carpeta>/resumen.txt` |

- Con ventana (el escenario de la meta "FPS en pantalla") el promedio fue **7,6 FPS: no cumple** la meta de >= 10. Sin ventana sobre el demo fue 9,5: tampoco llega. Solo los videos construidos (imágenes fijas, sin rostro en muchos segmentos) rozan o superan 10 sin ventana.
- Las tres cifras del demo en la tabla anterior (9,0 a 9,4) coinciden con esta remedición (9,5), de modo que la CPU compartida no era la causa principal. Medida en CPU i9-13900H, sin GPU; el `FPS medio` del resumen es de procesamiento (con ventana incluye el dibujo).

### 4.1 Optimización T16 (`rendimiento` en `config.yaml`)

Medición por etapa (`salidas/tmp/perfil_t16.py`, clip de 20 s, primeros 200 fotogramas, ms por fotograma; el script no es versionado):

| Etapa | Antes (con ventana) | Antes (sin ventana) | Después (con ventana, `cinturon_cada: 5`) |
|---|---|---|---|
| YOLO yolo26n (640) | 71,1 | 83,1 | 62,8 |
| MediaPipe | 19,6 | 22,7 | 17,5 |
| Cinturón | 17,2 | 19,9 | 3,4 |
| Dibujo | 0,9 | 1,0 | 0,8 |
| imshow + waitKey | 8,8 | 0,0 | 9,2 |
| FPS del script | 8,4 | 7,8 | 10,6 |

(Las columnas "antes" son la misma medición con `cinturon_cada: 1`; el script dio 8,4 con ventana y 7,8 sin ventana.) YOLO es la etapa dominante (~70 a 83 ms), luego MediaPipe (~20 ms) y el cinturón (~17 a 20 ms).

Se añadió `rendimiento: {yolo_cada, cinturon_cada, imgsz}` (valor 1 = comportamiento anterior; `imgsz` opcional). Compromisos probados sobre el clip de 20 s (eventos de referencia T13: bebida x2, sin_cinturon x1), sin ventana:

| `yolo_cada` | `cinturon_cada` | `imgsz` | FPS (sin ventana) | Eventos del clip |
|---|---|---|---|---|
| 1 | 1 | 640 | 9,5 | bebida x2, sin_cinturon x1 |
| 1 | 5 | 640 | 11,0 | bebida x2, sin_cinturon x1 |
| 1 | 10 | 640 | 11,9 | bebida x2, sin_cinturon x1 |
| 2 | 1 | 640 | 13,8 | **sin bebida** (se pierden las 2), sin_cinturon x1 |
| 2 | 5 | 640 | 15,7 | **sin bebida**, sin_cinturon x1 |
| 1 | 5 | 480 | 14,7 | **sin bebida**, sin_cinturon x1 |
| 1 | 10 | 480 | 18,5 | **sin bebida**, sin_cinturon x1 |

Saltar YOLO (`yolo_cada: 2`) o bajar `imgsz` a 480 pierde las dos bebidas, por eso **no se usan**. En el demo de 86 s, `cinturon_cada: 10` añadió un `sin_cinturon` falso a 13,61 s; `cinturon_cada: 5` no. Valores por defecto elegidos: `yolo_cada: 1`, `cinturon_cada: 5` (el cinturón se reutiliza cada 5 fotogramas con persona; YOLO sigue corriendo en cada fotograma).

Resultados finales con los valores por defecto (CPU libre):

| Ejecución | Contenido | FPS medio | Eventos | Antes (T13) |
|---|---|---|---|---|
| 20261204_201920 | Clip de 20 s, **con ventana** | 13,2 | bebida x2, sin_cinturon x1 (igual) | 7,6 FPS |
| 20261204_201605 | Demo de 86 s, sin ventana | 14,3 | sin_cinturon 3,00 s; sin_cinturon 79,88 s; microsueño 80,45 s (igual) | 9,5 FPS |
| `salidas/tmp/detectados_t15.csv` | 4 videos construidos | n/d | 28 líneas (igual que `detectados_e2e.csv`; comparación de columnas 1 a 3: idéntica) | - |

`evaluar.py ... --minutos 6.03` sobre construidos: ausente 12/12, celular 3/12, mirada 0/12, microsueño 0/12 y 12 falsas alarmas (9.95 cada 5 min), igual que en la reejecución T13 con cinturón. El humo `negro_8s.mp4` sin ventana da 1 evento `ausente` a 3,00 s (17,6 FPS; corrida con `cinturon_cada: 10`, que no influye sin persona). `pytest -q`: 16 pruebas pasan. Meta de >= 10 FPS con ventana: **cumplida** (13,2). La columna "después" se midió con los valores finales (`yolo_cada: 1`, `cinturon_cada: 5`): el ahorro viene del cinturón (17,2 a 3,4 ms); YOLO (71,1 a 62,8 ms) varió por ruido de CPU entre corridas. El script de perfil dio 10,6 FPS y `main.py` 13,2 en otra corrida inmediata: la variación entre corridas es de unos 2 a 3 FPS, y el margen sobre 10 es pequeño.

## 5. Metas del §12 y estado

| Meta | Estado | Evidencia |
|---|---|---|
| Eventos detectados por tipo >= 80 % | **No evaluable aún**: requiere videos propios con >= 10 eventos por tipo. En videos construidos: ausente 100 %, celular 25 %, mirada 0 %, microsueño 0 % (no representativo) | `resultado_evaluar.txt` |
| Falsas alarmas <= 1 cada 5 min | **No evaluable aún** con datos reales. En videos construidos: 8,29 cada 5 min (no cumple, pero no es representativo) | `resultado_evaluar.txt` |
| Demora <= 1 s sobre la regla | **No evaluable aún**; en construidos, demora extra máxima 0,00 s para ausente y celular (mirada y microsueño sin aciertos: "nan") | `resultado_evaluar.txt` |
| Velocidad >= 10 FPS | **Cumple tras T16**: 13,2 con ventana (clip de 20 s) y 14,3 sin ventana (demo de 86 s) con `cinturon_cada: 5`. Antes (T13): 7,6 y 9,5 | `salidas/20261204_201920/resumen.txt`, `salidas/20261204_201605/resumen.txt` |
| Bostezo, cabeceo, bebida | **No evaluado** | - |
| Cinturón: métricas sobre datos no usados para entrenar | Hecho, con salvedades (sintético con dedup dHash débil; reales solo positivos, n=83 tras quitar 2 con fuga; el test real se usó para elegir v2; sin negativos reales) | sección 3.3 |

## 6. Limitaciones

1. **Cinturón sintético y sesgado.** El clasificador se entrenó con imágenes fotorrealistas generadas por IA (HF `c3rl/seatbelt-detection-v2`) y, en v2, con reales **solo positivos** (con cinturón). Sin negativos reales no se mide la sensibilidad real; las cifras de test sintético (top1 0,98660) no se trasladan al montaje real.
2. **Videos construidos con imágenes fijas.** Un fotograma repetido por segmento no tiene movimiento, parpadeo ni transiciones: **no sustituyen la evaluación §12**.
3. **Dominio de Mendeley.** Es cámara lateral dentro de cabina, no webcam frontal. Allí el celular solo se detecta en 18,0 % de la clase `uso_celular` y el rostro en 27,2 % de las imágenes `[derivado, ver 3.1]`. Los rostros **no están anonimizados** (lo dice el JSON de fotogramas), por lo que no se publican esos datos ni los videos construidos con ellos.
4. **Sin calibración en video.** La base de giro y cabeceo es 0 en archivos (solo con tecla `c`); en las medidas de fotograma el giro se midió con base 0.
5. **CPU, sin GPU.** Todo se midió y entrenó en CPU; los FPS dependen de la carga del equipo (T16, CPU libre: 13,2 con ventana y 14,3 sin ventana; antes 7,6 y 9,5).
6. **MediaPipe devolvió `None` en la imagen `zidane.jpg` completa** (reporte de T2, aportado por el orquestador; sin archivo de respaldo en `evaluacion/`). Es coherente con la baja tasa de rostro detectado en fotos de cabina lateral.
7. **Umbrales sin calibrar con webcam frontal.** Siguen siendo los valores iniciales de `vision_final.md`.
8. El 0,5 % a 0,7 % de falsos positivos de celular en Mendeley es sobre imágenes fijas con una sola clase; no se mide el celular en soporte.
9. **Fuga y selección sobre el test real del cinturón.** 2 fotos del test real coincidían con fotos de entrenamiento (excluidas, n=83) y ese test se usó para elegir v2; la cifra de falsa alarma no es una evaluación independiente. Ver 3.3.
10. **Dedup dHash débil en sintéticos:** posible inflado del 98,7 % del test sintético (3.3).
11. **Incidente durante la documentación:** por error se ejecutó `scripts/ver_camaras.py`, que abre las cámaras; la cámara pudo abrirse un instante. No se guardó ninguna imagen ni video. El programa sigue **sin probarse con cámara en vivo**.

## 7. Pendientes del usuario

- [ ] Probar con **cámara real** (cámara del celular o webcam) y ejecutar el **guion de prueba** de la sección 5 del README (§9 de `vision_final.md`).
- [ ] Comprobar que el **sonido (pitido) y la voz** se oyen y que la voz es en español.
- [ ] Grabar **videos propios de >= 20 minutos con >= 10 eventos por tipo**, anotarlos en `evaluacion/anotaciones.csv` y ejecutar `unir_detectados.py` + `evaluar.py` (§12).
- [ ] Evaluar **bostezo, cabeceo y bebida** (hoy sin evaluar).
- [ ] Verificar el **signo del cabeceo** (`signo_cabeceo`; poner -1 si se activa al subir la cabeza).
- [ ] **Recalibrar umbrales con webcam frontal** (`ojo_cerrado`, `boca_abierta`, `giro_grados`, `cabeceo_grados`, `confianza.celular`) con videos distintos a los de evaluación.
- [ ] Para medir sensibilidad real del cinturón, conseguir **negativos reales** (personas sin cinturón, con autorización) y volver a evaluar.
- [x] Subir los FPS: T16 llegó a 13,2 (con ventana) y 14,3 (sin ventana) con `rendimiento.cinturon_cada: 5` (sección 4.1).
- [ ] `git add` y `git commit` cuando se decida (sin atribución a Claude). No se hizo ningún commit.

## 8. Trazabilidad de los archivos citados

`evaluacion/fotogramas_mendeley.json`, `evaluacion/construidos/resultado_evaluar.txt`, `evaluacion/construidos/anotaciones.csv`, `evaluacion/construidos/detectados.csv`, `evaluacion/construidos/segmentos.csv`, `evaluacion/metricas_cinturon.json`, `evaluacion/metricas_cinturon_v1.json`, `evaluacion/cinturon_real_check_sin_fuga.json`, `evaluacion/cinturon_real_check.json` (n=85, reemplazado), `evaluacion/fuga_real_check.json`, `evaluacion/cinturon_real_check_v1.json`, `salidas/*/resumen.txt`, `datasets/fuentes.csv`, `.context/project/execution-plan.md`. `runs/entrenamiento_real.log` no fue necesario: las métricas de test están en los JSON.
