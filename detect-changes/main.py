import cv2

from detector import ChangeDetector
from face_tracker import FaceTracker
from ui import UI


def main():
    cap = cv2.VideoCapture(0)
    if not cap.isOpened():
        print("Error: No se pudo abrir la camara")
        return

    detector = ChangeDetector()
    face_tracker = FaceTracker()
    ui = UI()

    print("Presiona 'q' para salir")

    try:
        while True:
            ret, frame = cap.read()
            if not ret:
                break

            frame = cv2.flip(frame, 1)

            has_changes = False
            contours = None

            if ui.should_analyze():
                detector.threshold = ui.get_threshold()
                contours, has_changes = detector.detect(frame)
                if has_changes:
                    ui.on_changes_detected()

            if contours is not None:
                frame = detector.draw_changes(frame, contours)

            gestures = face_tracker.detect(frame)
            frame = face_tracker.draw(frame, gestures)

            frame = ui.draw_hud(frame, has_changes, gestures)
            ui.show(frame)

            key = ui.wait_key()
            if key == ord("q"):
                break
            elif key == ord("r"):
                detector.reset()
                print("Detector reiniciado")

    finally:
        face_tracker.release()
        ui.release()
        cap.release()


if __name__ == "__main__":
    main()
