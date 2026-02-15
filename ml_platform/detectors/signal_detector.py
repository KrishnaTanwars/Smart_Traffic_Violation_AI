from typing import Tuple

import cv2
import numpy as np


class SignalDetector:
    def __init__(self, roi: Tuple[int, int, int, int]):
        self.roi = roi

    def get_state(self, frame) -> str:
        x1, y1, x2, y2 = self.roi
        roi = frame[max(0, y1):max(y1 + 1, y2), max(0, x1):max(x1 + 1, x2)]
        if roi.size == 0:
            return "unknown"

        hsv = cv2.cvtColor(roi, cv2.COLOR_BGR2HSV)

        red1 = cv2.inRange(hsv, np.array([0, 80, 80]), np.array([10, 255, 255]))
        red2 = cv2.inRange(hsv, np.array([160, 80, 80]), np.array([179, 255, 255]))
        yellow = cv2.inRange(hsv, np.array([20, 80, 80]), np.array([35, 255, 255]))
        green = cv2.inRange(hsv, np.array([40, 80, 80]), np.array([90, 255, 255]))

        red_count = int((red1 > 0).sum() + (red2 > 0).sum())
        yellow_count = int((yellow > 0).sum())
        green_count = int((green > 0).sum())

        threshold = 120
        if red_count > threshold and red_count > green_count:
            return "red"
        if green_count > threshold and green_count > red_count:
            return "green"
        if yellow_count > threshold:
            return "yellow"
        return "unknown"
