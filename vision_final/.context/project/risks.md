# Risks

> Riesgos del proyecto. Revisar al cerrar cada fase.

| Riesgo | Probabilidad | Impacto | Mitigación |
|---|---|---|---|
| Gafas o giros ocultan los ojos | media | media | Mostrar no determinado; recalibrar |
| Rostro se pierde al bajar mucho la cabeza | media | alta | Subir un poco la cámara; probar cabeceos moderados; `signo_cabeceo` -1 si el signo está invertido |
| Mano tapa el celular | media | media | Mostrarlo más de frente; bajar `confianza.celular`; si no basta, detector propio como 2.º modelo |
| Sin voz en español en Windows | media | baja | Instalar voz en español o `voz: false` |
| Código no probado con MediaPipe real, cámara, ventana, sonido/voz, Python 3.12, `ver_camaras`, `unir_detectados`, `evaluar` completo | alta | media | Verificar en orden al ejecutar cada paso; reportar fallos |
| Datasets de cinturón sin inspeccionar (cajas solo de la correa, duplicados, misma persona en train/test) | media | alta | Revisar ~50 imágenes, comprobar particiones, cambiar de dataset si no sirve |
| Umbrales ajustados con los videos de evaluación | baja | alta | Separar videos de ajuste y de prueba |
| Licencias (AGPL-3.0, DMD CC BY-NC-ND) y privacidad de videos | baja | alta | Uso académico, autorización de quien aparezca, anotar fuentes |
| Pruebas físicas peligrosas | baja | alta | Solo sentado en casa o carro estacionado y apagado, ventilado |
