import cv2
import numpy as np
from pathlib import Path


class FaceTracker:
    def __init__(self):
        cascade_path = Path(__file__).parent / "haarcascade_frontalface_default.xml"
        self.face_cascade = cv2.CascadeClassifier(str(cascade_path))
        self.prev_faces = []
        self.face_histories = {}

    def detect(self, frame):
        gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
        faces = self.face_cascade.detectMultiScale(
            gray,
            scaleFactor=1.1,
            minNeighbors=5,
            minSize=(30, 30),
        )

        face_list = [(x, y, x + w, y + h) for (x, y, w, h) in faces]

        gestures = []
        for i, (x1, y1, x2, y2) in enumerate(face_list):
            detected = self._analyze_gesture(i, x1, y1, x2, y2, frame.shape[1], frame.shape[0])
            confidence = 1.0
            gestures.append((x1, y1, x2, y2, confidence, detected))

        self.prev_faces = face_list
        return gestures

    def _analyze_gesture(self, face_id, x1, y1, x2, y2, frame_w, frame_h):
        detected = []
        face_w = x2 - x1
        face_h = y2 - y1
        cx = (x1 + x2) / 2
        cy = (y1 + y2) / 2

        if face_id not in self.face_histories:
            self.face_histories[face_id] = {
                "positions": [],
                "sizes": [],
            }

        history = self.face_histories[face_id]
        history["positions"].append((cx, cy))
        history["sizes"].append((face_w, face_h))

        if len(history["positions"]) > 30:
            history["positions"].pop(0)
            history["sizes"].pop(0)

        if len(history["positions"]) >= 5:
            recent = history["positions"][-5:]
            dx = recent[-1][0] - recent[0][0]
            dy = recent[-1][1] - recent[0][1]

            if abs(dx) > frame_w * 0.05:
                detected.append("MOVIMIENTO LATERAL")
            if abs(dy) > frame_h * 0.05:
                detected.append("MOVIMIENTO VERTICAL")

            sizes = history["sizes"][-5:]
            size_change = abs(sizes[-1][0] - sizes[0][0]) / max(sizes[0][0], 1)
            if size_change > 0.15:
                detected.append("ACERCANDO/ALEJANDO")

        aspect_ratio = face_w / max(face_h, 1)
        if aspect_ratio > 1.3:
            detected.append("CARA INCLINADA")

        if cy < frame_h * 0.3:
            detected.append("CARA ARRIBA")
        elif cy > frame_h * 0.7:
            detected.append("CARA ABAJO")

        if cx < frame_w * 0.3:
            detected.append("CARA IZQUIERDA")
        elif cx > frame_w * 0.7:
            detected.append("CARA DERECHA")

        return detected

    def draw(self, frame, gestures_data):
        for x1, y1, x2, y2, conf, detected in gestures_data:
            cv2.rectangle(frame, (x1, y1), (x2, y2), (0, 255, 0), 2)

            label = "Rostro"
            cv2.putText(
                frame,
                label,
                (x1, y1 - 10),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.6,
                (0, 255, 0),
                2,
            )

            for i, gesture in enumerate(detected):
                y_offset = y1 - 30 - (i * 22)
                cv2.putText(
                    frame,
                    gesture,
                    (x1, y_offset),
                    cv2.FONT_HERSHEY_SIMPLEX,
                    0.5,
                    (0, 0, 255),
                    2,
                )

        return frame

    def release(self):
        pass
