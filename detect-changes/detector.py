import cv2
import numpy as np


class ChangeDetector:
    def __init__(self, threshold=25, blur_ksize=21, dilate_iterations=2):
        self.threshold = threshold
        self.blur_ksize = blur_ksize
        self.dilate_iterations = dilate_iterations
        self.prev_gray = None

    def detect(self, frame):
        gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
        gray = cv2.GaussianBlur(gray, (self.blur_ksize, self.blur_ksize), 0)

        if self.prev_gray is None:
            self.prev_gray = gray
            return None, False

        diff = cv2.absdiff(self.prev_gray, gray)
        _, thresh = cv2.threshold(diff, self.threshold, 255, cv2.THRESH_BINARY)
        thresh = cv2.dilate(thresh, None, iterations=self.dilate_iterations)

        contours, _ = cv2.findContours(thresh, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)

        significant = [c for c in contours if cv2.contourArea(c) > 500]

        self.prev_gray = gray.copy()

        if significant:
            return significant, True
        return None, False

    def draw_changes(self, frame, contours):
        if contours is None:
            return frame

        overlay = frame.copy()
        for c in contours:
            x, y, w, h = cv2.boundingRect(c)
            cv2.rectangle(overlay, (x, y), (x + w, y + h), (0, 255, 0), 2)
            cv2.putText(
                overlay,
                "CHANGE",
                (x, y - 10),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.5,
                (0, 255, 0),
                2,
            )

        cv2.addWeighted(overlay, 0.6, frame, 0.4, 0, frame)
        return frame

    def reset(self):
        self.prev_gray = None
