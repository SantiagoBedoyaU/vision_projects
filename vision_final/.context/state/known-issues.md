# Known Issues

> Problemas vigentes. No los redescubras ni los arregles sin que se pida. Quitar la entrada al resolverse.

| Issue | Síntoma | Workaround | ¿Arreglar ahora? |
|---|---|---|---|
| Signo del cabeceo sin verificar (`signo_cabeceo: 1`) | Alerta al subir la cabeza o nunca; no hubo imagen real de cabeza baja | `umbrales.signo_cabeceo: -1` en `config.yaml` | no (requiere cámara del usuario) |
| Cinturón con sesgo y sin negativos reales | Entrenado con sintético IA y reales solo positivos; el 98,7 % del test sintético no se traslada al montaje real; el test real (n=83) se usó para elegir v2; dedup dHash débil en sintéticos (posible inflado) | Reevaluar con negativos reales; o `modelos.cinturon: ""` | no |
| Mendeley es cámara lateral | Celular detectado en 18,0 % de `uso_celular`; rostro en 27,2 % de las imágenes | Usar webcam frontal para evaluar | no |
| Sin calibración en video | Base de giro/cabeceo 0 en archivos; solo la tecla `c` calibra | Grabar mirando al frente; pulsar `c` | no |
| `ver_camaras.py` se ejecutó por error una vez durante la documentación | La cámara pudo abrirse un instante; no se guardó imagen ni video | Ninguno | no |
| MediaPipe devuelve `None` con rostros pequeños | Sin rostro en `zidane.jpg` completa y en muchas fotos de cabina lateral; "no determinado" no cuenta como infracción | Encuadre con cara grande, de frente | no |
| `anadir_reales_cinturon.py` usa `valid` | El dataset original tiene duplicados entre valid y test (2 fotos con fuga, excluidas: n=83); regenera `cinturon_cls_v2` al correr | Correr `comprobar_fuga_real.py` | no |
| `entrenar_cinturon.py` con rutas relativas no re-probado | Posible fallo según el directorio de trabajo | Ejecutar desde la raíz del proyecto | no |
| SHA de Junhwipark = HEAD actual | `fuentes.csv` guarda el HEAD (`6b2b1c19...`) sin verificar contra lo descargado | Verificar al reproducir | no |
| Alertas dependen de Windows | Pitido (`winsound`) y voz (`System.Speech`) solo en Windows; audibilidad no verificada | `voz: false` / `sonido: false` | no |
