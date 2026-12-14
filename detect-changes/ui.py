import cv2
import time


class UI:
    WINDOW_NAME = "Detect Changes"
    SLIDER_INTERVAL = "Intervalo (s)"
    SLIDER_THRESHOLD = "Umbral"
    SLIDER_HOLD = "Pausa (ms)"

    def __init__(self):
        cv2.namedWindow(self.WINDOW_NAME, cv2.WINDOW_NORMAL)
        cv2.createTrackbar(
            self.SLIDER_INTERVAL, self.WINDOW_NAME, 0, 50, lambda x: None
        )
        cv2.createTrackbar(
            self.SLIDER_THRESHOLD, self.WINDOW_NAME, 25, 100, lambda x: None
        )
        cv2.createTrackbar(
            self.SLIDER_HOLD, self.WINDOW_NAME, 500, 3000, lambda x: None
        )
        self.last_analysis_time = 0
        self.change_hold_until = 0

    def get_interval(self):
        val = cv2.getTrackbarPos(self.SLIDER_INTERVAL, self.WINDOW_NAME)
        return val / 10.0

    def get_threshold(self):
        return cv2.getTrackbarPos(self.SLIDER_THRESHOLD, self.WINDOW_NAME)

    def should_analyze(self):
        interval = self.get_interval()
        now = time.time()
        if interval == 0:
            return True
        if now - self.last_analysis_time >= interval:
            self.last_analysis_time = now
            return True
        return False

    def on_changes_detected(self):
        hold_ms = cv2.getTrackbarPos(self.SLIDER_HOLD, self.WINDOW_NAME)
        self.change_hold_until = time.time() + hold_ms / 1000.0

    def is_holding(self):
        return time.time() < self.change_hold_until

    def get_delay_ms(self):
        if self.is_holding():
            return cv2.getTrackbarPos(self.SLIDER_HOLD, self.WINDOW_NAME)
        return 30

    def draw_hud(self, frame, has_changes, gestures):
        h, w = frame.shape[:2]

        cv2.rectangle(frame, (10, 10), (320, 115), (0, 0, 0), -1)
        cv2.putText(
            frame,
            f"Intervalo: {self.get_interval():.1f}s",
            (15, 35),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.6,
            (255, 255, 255),
            1,
        )
        cv2.putText(
            frame,
            f"Umbral: {self.get_threshold()}",
            (15, 60),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.6,
            (255, 255, 255),
            1,
        )
        hold_ms = cv2.getTrackbarPos(self.SLIDER_HOLD, self.WINDOW_NAME)
        cv2.putText(
            frame,
            f"Pausa: {hold_ms}ms",
            (15, 85),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.6,
            (255, 255, 255),
            1,
        )

        status = "CAMBIOS DETECTADOS" if has_changes else "Sin cambios"
        color = (0, 0, 255) if has_changes else (0, 255, 0)
        cv2.putText(
            frame, status, (15, 107), cv2.FONT_HERSHEY_SIMPLEX, 0.6, color, 2
        )

        gesture_count = sum(len(detected) for _, _, _, _, _, detected in gestures)
        if gesture_count > 0:
            cv2.rectangle(frame, (w - 250, 10), (w - 10, 40 + gesture_count * 25), (0, 0, 0), -1)
            cv2.putText(
                frame,
                "Gestos:",
                (w - 245, 32),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.5,
                (255, 255, 255),
                1,
            )
            y = 55
            for _, _, _, _, _, detected in gestures:
                for g in detected:
                    cv2.putText(
                        frame,
                        f"- {g}",
                        (w - 240, y),
                        cv2.FONT_HERSHEY_SIMPLEX,
                        0.5,
                        (0, 200, 255),
                        1,
                    )
                    y += 25

        return frame

    def show(self, frame):
        cv2.imshow(self.WINDOW_NAME, frame)

    def wait_key(self):
        delay = self.get_delay_ms()
        return cv2.waitKey(delay) & 0xFF

    def release(self):
        cv2.destroyAllWindows()
