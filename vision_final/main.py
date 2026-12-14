"""Monitor de conductor.  Uso: python main.py [--video ruta] [--camara N]"""
import argparse
import contextlib
import statistics
import time

import cv2
import yaml

from src import pantalla
from src.alertas import Alertas
from src.condiciones import evaluar
from src.detector import Detector
from src.entrada import Entrada
from src.registro import Registro
from src.reglas import MedidorRiesgo, MotorReglas
from src.rostro import Rostro

GRAVES = {"microsueno", "cabeceo"}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--config", default="config.yaml")
    ap.add_argument("--video", help="archivo de video o URL (rtsp://, http://)")
    ap.add_argument("--camara", type=int, help="indice de camara")
    ap.add_argument("--sin-ventana", action="store_true", help="solo procesar y registrar")
    ap.add_argument("--silencio", action="store_true", help="sin pitido ni voz")
    args = ap.parse_args()

    with open(args.config, encoding="utf-8") as f:
        cfg = yaml.safe_load(f)
    fuente = args.video or (args.camara if args.camara is not None else cfg["fuente"])

    try:
        with contextlib.ExitStack() as pila:
            entrada = Entrada(fuente)
            pila.callback(entrada.cerrar)
            detector = Detector(cfg)
            rostro = Rostro(cfg["modelos"]["rostro"])
            pila.callback(rostro.cerrar)
            motor = MotorReglas(cfg)
            medidor = MedidorRiesgo(cfg["riesgo_bajada_por_s"])
            alertas = Alertas(cfg["sonido"] and not args.silencio, cfg["voz"] and not args.silencio)
            registro = Registro(cfg["salida"])
            pila.callback(cv2.destroyAllWindows)
            _procesar(args, cfg, entrada, detector, rostro, motor, medidor, alertas, registro)
    except KeyboardInterrupt:
        print("Interrumpido por el usuario.")


def _procesar(args, cfg, entrada, detector, rostro, motor, medidor, alertas, registro):
    base = {"giro": 0.0, "cabeceo": 0.0}
    muestras, fin_calibracion = [], None
    # En vivo se calibra al arrancar; en archivo solo si se pide con la tecla c.
    calibrar = entrada.en_vivo
    aviso, fin_aviso, t, fps = "", 0.0, 0.0, 0.0
    anterior = time.perf_counter()
    inicio, n_frames = anterior, 0

    try:
        while True:
            frame, t_nuevo = entrada.leer()
            if frame is None:
                if entrada.en_vivo:
                    print("Se perdió la conexión con la cámara.")
                break
            t = t_nuevo
            if cfg["espejo"]:
                frame = cv2.flip(frame, 1)
            h, w = frame.shape[:2]
            x1, y1, x2, y2 = cfg["zona_conductor"]
            zona = frame[int(y1 * h):int(y2 * h), int(x1 * w):int(x2 * w)].copy()

            objetos = detector.detectar(zona)
            cara = rostro.analizar(zona, t)

            if calibrar:
                calibrar, muestras = False, []
                fin_calibracion = t + cfg["calibracion_s"]

            if fin_calibracion is not None:
                if cara:
                    muestras.append((cara["giro"], cara["cabeceo"]))
                if t >= fin_calibracion:
                    if muestras:
                        base["giro"] = statistics.median(m[0] for m in muestras)
                        base["cabeceo"] = statistics.median(m[1] for m in muestras)
                    fin_calibracion = None
                disparados, activas = [], False
                aviso, fin_aviso = "Calibrando: mira al frente", t + 0.2
            else:
                condiciones = evaluar(objetos, cara, base, cfg["umbrales"],
                                      detector.sin_cinturon(zona, objetos["persona"]))
                disparados = motor.actualizar(condiciones, t)
                activas = any(v is True for v in condiciones.values())

            puntos = sum(cfg["eventos"][e]["puntos"] for e in disparados)
            riesgo = medidor.actualizar(puntos, activas, t)
            registro.riesgo_max = max(registro.riesgo_max, riesgo)

            if disparados:
                peor = max(disparados, key=lambda e: cfg["eventos"][e]["puntos"])
                aviso, fin_aviso = cfg["eventos"][peor]["mensaje"], t + 2.0
                alertas.avisar(aviso, peor in GRAVES)

            ahora = time.perf_counter()
            n_frames += 1
            fps = 0.9 * fps + 0.1 / max(ahora - anterior, 1e-6)
            anterior = ahora

            pantalla.dibujar(zona, objetos, cara, riesgo, aviso if t < fin_aviso else "", fps)
            for evento in disparados:
                registro.guardar(evento, t, zona)

            if not args.sin_ventana:
                cv2.imshow("Monitor de conductor", zona)
                tecla = cv2.waitKey(1) & 0xFF
                if tecla == ord("q"):
                    break
                if tecla == ord("c"):
                    calibrar = True
    except KeyboardInterrupt:
        print("Interrumpido por el usuario.")
    finally:
        fps_medio = n_frames / max(time.perf_counter() - inicio, 1e-6) if n_frames else None
        print(registro.resumen(t, fps_medio))
        print(f"Resultados en: {registro.dir}")


if __name__ == "__main__":
    main()
