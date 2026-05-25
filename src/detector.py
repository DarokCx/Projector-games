from dataclasses import dataclass

import cv2
import numpy as np


@dataclass
class Blob:
    x: int
    y: int
    radius: int
    area: float


class MotionBlobDetector:
    """Detects moving feet/hands using a lightweight running background model."""

    def __init__(self, config: dict) -> None:
        self.threshold = int(config["threshold"])
        self.min_blob_area = int(config["min_blob_area"])
        self.max_blob_area = int(config["max_blob_area"])
        self.blur_size = self._odd(int(config["blur_size"]))
        self.morph_iterations = int(config["morph_iterations"])
        self.learning_rate = float(config["background_learning_rate"])
        self.background: np.ndarray | None = None

    def reset_background(self) -> None:
        self.background = None

    def detect(self, frame: np.ndarray) -> tuple[list[Blob], np.ndarray, np.ndarray]:
        gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
        gray = cv2.GaussianBlur(gray, (self.blur_size, self.blur_size), 0)

        if self.background is None:
            self.background = gray.astype("float32")
            empty_mask = np.zeros_like(gray)
            return [], empty_mask, frame.copy()

        cv2.accumulateWeighted(gray, self.background, self.learning_rate)
        background_u8 = cv2.convertScaleAbs(self.background)
        diff = cv2.absdiff(gray, background_u8)

        _, mask = cv2.threshold(diff, self.threshold, 255, cv2.THRESH_BINARY)
        mask = self._clean_mask(mask)

        blobs = self._extract_blobs(mask)
        debug_frame = self._draw_blobs(frame, blobs)
        return blobs, mask, debug_frame

    def _clean_mask(self, mask: np.ndarray) -> np.ndarray:
        kernel = np.ones((5, 5), np.uint8)
        mask = cv2.morphologyEx(mask, cv2.MORPH_OPEN, kernel, iterations=self.morph_iterations)
        mask = cv2.morphologyEx(mask, cv2.MORPH_CLOSE, kernel, iterations=self.morph_iterations)
        return mask

    def _extract_blobs(self, mask: np.ndarray) -> list[Blob]:
        contours, _ = cv2.findContours(mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
        blobs: list[Blob] = []

        for contour in contours:
            area = cv2.contourArea(contour)
            if area < self.min_blob_area or area > self.max_blob_area:
                continue

            moments = cv2.moments(contour)
            if moments["m00"] == 0:
                continue

            x = int(moments["m10"] / moments["m00"])
            y = int(moments["m01"] / moments["m00"])
            (_, _), radius = cv2.minEnclosingCircle(contour)
            blobs.append(Blob(x=x, y=y, radius=max(8, int(radius)), area=area))

        return blobs

    def _draw_blobs(self, frame: np.ndarray, blobs: list[Blob]) -> np.ndarray:
        output = frame.copy()
        for blob in blobs:
            cv2.circle(output, (blob.x, blob.y), blob.radius, (0, 255, 0), 2)
            cv2.circle(output, (blob.x, blob.y), 4, (0, 0, 255), -1)
            cv2.putText(
                output,
                f"{int(blob.area)}",
                (blob.x + 8, blob.y - 8),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.45,
                (0, 255, 0),
                1,
                cv2.LINE_AA,
            )
        return output

    def _odd(self, value: int) -> int:
        value = max(3, value)
        return value if value % 2 == 1 else value + 1
