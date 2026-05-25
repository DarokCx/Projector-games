import json
from pathlib import Path

import cv2
import numpy as np


class Calibration:
    """Stores camera corner points and maps them into projector/game coordinates."""

    def __init__(self, path: str, output_size: tuple[int, int]) -> None:
        self.path = Path(path)
        self.output_width, self.output_height = output_size
        self.camera_points: np.ndarray | None = None
        self.homography: np.ndarray | None = None

    @property
    def is_ready(self) -> bool:
        return self.homography is not None

    def load(self) -> bool:
        if not self.path.exists():
            return False

        data = json.loads(self.path.read_text(encoding="utf-8"))
        points = data.get("camera_points")
        if not points or len(points) != 4:
            return False

        self.set_camera_points(points)
        return self.is_ready

    def save(self) -> None:
        data = {
            "camera_points": self.camera_points.tolist() if self.camera_points is not None else None
        }
        self.path.write_text(json.dumps(data, indent=2), encoding="utf-8")

    def clear(self) -> None:
        self.camera_points = None
        self.homography = None

    def set_camera_points(self, points: list[list[float]] | np.ndarray) -> None:
        camera_points = np.array(points, dtype=np.float32)
        if camera_points.shape != (4, 2):
            raise ValueError("La calibration attend exactement 4 points camera.")

        self.camera_points = camera_points
        projector_points = np.array(
            [
                [0, 0],
                [self.output_width - 1, 0],
                [self.output_width - 1, self.output_height - 1],
                [0, self.output_height - 1],
            ],
            dtype=np.float32,
        )
        self.homography = cv2.getPerspectiveTransform(camera_points, projector_points)

    def map_points(self, points: list[tuple[int, int]]) -> list[tuple[int, int]]:
        if self.homography is None or not points:
            return []

        source = np.array(points, dtype=np.float32).reshape(-1, 1, 2)
        mapped = cv2.perspectiveTransform(source, self.homography).reshape(-1, 2)
        return [(int(x), int(y)) for x, y in mapped]

    def draw_overlay(self, frame: np.ndarray, pending_points: list[tuple[int, int]] | None = None) -> np.ndarray:
        output = frame.copy()
        points: list[tuple[int, int]] = []

        if self.camera_points is not None:
            points = [(int(x), int(y)) for x, y in self.camera_points]
        elif pending_points:
            points = pending_points

        for index, point in enumerate(points):
            cv2.circle(output, point, 7, (255, 0, 255), -1)
            cv2.putText(
                output,
                str(index + 1),
                (point[0] + 8, point[1] - 8),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.6,
                (255, 0, 255),
                2,
                cv2.LINE_AA,
            )

        if len(points) == 4:
            cv2.polylines(output, [np.array(points, dtype=np.int32)], True, (255, 0, 255), 2)

        return output
