"""Entrada de video: camara en vivo, camara IP o archivo."""
import sys
import time

import cv2

ESQUEMAS_RED = ("rtsp://", "rtmp://", "http://", "https://")
TIMEOUT_MS = 10000


def es_url(fuente):
    """True si la fuente es una camara IP (RTSP o MJPEG por HTTP)."""
    return isinstance(fuente, str) and fuente.lower().startswith(ESQUEMAS_RED)


class Entrada:
    def __init__(self, fuente):
        url = es_url(fuente)
        self.en_vivo = isinstance(fuente, int) or url
        if url:
            self.cap = cv2.VideoCapture(fuente, cv2.CAP_FFMPEG, [
                cv2.CAP_PROP_OPEN_TIMEOUT_MSEC, TIMEOUT_MS,
                cv2.CAP_PROP_READ_TIMEOUT_MSEC, TIMEOUT_MS,
            ])
            if self.cap.isOpened():
                self.cap.set(cv2.CAP_PROP_BUFFERSIZE, 1)
        elif self.en_vivo and sys.platform == "win32":
            self.cap = cv2.VideoCapture(fuente, cv2.CAP_DSHOW)
        else:
            self.cap = cv2.VideoCapture(fuente)
        if not self.cap.isOpened():
            raise SystemExit(f"No se pudo abrir la fuente de video: {fuente}")
        self.fps = self.cap.get(cv2.CAP_PROP_FPS) or 30.0
        self.t0 = time.monotonic()
        self.indice = 0

    def leer(self):
        """Devuelve (fotograma, segundos) o (None, None) al terminar."""
        ok, frame = self.cap.read()
        if not ok:
            return None, None
        # En archivo se usa el tiempo del video; en vivo, el reloj.
        t = time.monotonic() - self.t0 if self.en_vivo else self.indice / self.fps
        self.indice += 1
        return frame, t

    def cerrar(self):
        self.cap.release()
