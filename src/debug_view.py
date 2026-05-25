import cv2
import numpy as np


class DebugView:
    def __init__(self, scale: float) -> None:
        self.scale = scale
        self.window_name = "debug camera | raw / mask / blobs"

    def show(self, raw_frame: np.ndarray, mask: np.ndarray, blob_frame: np.ndarray, fps: float) -> None:
        mask_bgr = cv2.cvtColor(mask, cv2.COLOR_GRAY2BGR)
        top = np.hstack([raw_frame, mask_bgr, blob_frame])

        if self.scale != 1.0:
            top = cv2.resize(top, None, fx=self.scale, fy=self.scale, interpolation=cv2.INTER_AREA)

        cv2.putText(
            top,
            f"FPS: {fps:.1f} | q quit | c calibrate | d debug | f fullscreen | s save",
            (12, 28),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.65,
            (0, 255, 255),
            2,
            cv2.LINE_AA,
        )
        cv2.imshow(self.window_name, top)

    def close(self) -> None:
        cv2.destroyWindow(self.window_name)
