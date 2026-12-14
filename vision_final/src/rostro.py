"""Analisis facial con MediaPipe Face Landmarker (API de Tasks)."""
import math
from pathlib import Path

import cv2
import mediapipe as mp
from mediapipe.tasks.python import BaseOptions, vision


class Rostro:
    def __init__(self, ruta_modelo):
        if not Path(ruta_modelo).exists():
            raise SystemExit(f"Falta {ruta_modelo}. Ejecuta: python scripts/descargar_modelos.py")
        opciones = vision.FaceLandmarkerOptions(
            base_options=BaseOptions(model_asset_buffer=Path(ruta_modelo).read_bytes()),
            running_mode=vision.RunningMode.VIDEO,
            num_faces=1,
            output_face_blendshapes=True,
            output_facial_transformation_matrixes=True,
        )
        self.modelo = vision.FaceLandmarker.create_from_options(opciones)
        self.ultimo_ms = -1

    def analizar(self, frame, t):
        """Devuelve None si no hay rostro; si lo hay, parpadeo, boca, giro, cabeceo y puntos."""
        ms = max(int(t * 1000), self.ultimo_ms + 1)  # deben ser siempre crecientes
        self.ultimo_ms = ms
        imagen = mp.Image(image_format=mp.ImageFormat.SRGB,
                          data=cv2.cvtColor(frame, cv2.COLOR_BGR2RGB))
        r = self.modelo.detect_for_video(imagen, ms)
        if not r.face_landmarks:
            return None
        formas = {c.category_name: c.score for c in r.face_blendshapes[0]}
        m = r.facial_transformation_matrixes[0]
        giro = math.degrees(math.atan2(-m[2][0], math.hypot(m[0][0], m[1][0])))
        cabeceo = math.degrees(math.atan2(m[2][1], m[2][2]))
        h, w = frame.shape[:2]
        return {
            # el menor de los dos: asi solo cuenta si AMBOS ojos estan cerrados
            "parpadeo": min(formas["eyeBlinkLeft"], formas["eyeBlinkRight"]),
            "boca": formas["jawOpen"],
            "giro": giro,
            "cabeceo": cabeceo,
            "puntos": [(int(p.x * w), int(p.y * h)) for p in r.face_landmarks[0]],
        }

    def cerrar(self):
        self.modelo.close()
