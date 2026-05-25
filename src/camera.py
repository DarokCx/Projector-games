import cv2
import numpy as np


class Camera:
    """Small wrapper around OpenCV capture with useful startup errors."""

    def __init__(self, index: int, width: int, height: int, fps: int) -> None:
        self.index = index
        self.width = width
        self.height = height
        self.fps = fps
        self.capture: cv2.VideoCapture | None = None

    def open(self) -> None:
        self.capture = cv2.VideoCapture(self.index)
        if not self.capture.isOpened():
            raise RuntimeError(
                f"Camera {self.index} introuvable. Verifie l'index camera et la connexion USB/CSI."
            )

        self.capture.set(cv2.CAP_PROP_FRAME_WIDTH, self.width)
        self.capture.set(cv2.CAP_PROP_FRAME_HEIGHT, self.height)
        self.capture.set(cv2.CAP_PROP_FPS, self.fps)

    def read(self):
        if self.capture is None:
            raise RuntimeError("Camera non initialisee. Appelle open() avant read().")

        ok, frame = self.capture.read()
        if not ok or frame is None:
            raise RuntimeError("Impossible de lire une image depuis la camera.")
        return frame

    def release(self) -> None:
        if self.capture is not None:
            self.capture.release()
            self.capture = None


class KinectV1Camera:
    """Kinect v1 capture using libfreenect, exposed as OpenCV BGR frames."""

    def __init__(
        self,
        stream: str = "depth",
        depth_min_mm: int = 500,
        depth_max_mm: int = 4500,
    ) -> None:
        if stream not in {"depth", "video"}:
            raise ValueError("camera.stream doit etre 'depth' ou 'video' pour Kinect v1.")

        self.stream = stream
        self.depth_min_mm = depth_min_mm
        self.depth_max_mm = depth_max_mm
        self.freenect = None

        if self.depth_max_mm <= self.depth_min_mm:
            raise ValueError("camera.depth_max_mm doit etre plus grand que camera.depth_min_mm.")

    def open(self) -> None:
        try:
            import freenect
        except ImportError as exc:
            raise RuntimeError(
                "Module freenect introuvable. Installe libfreenect et ses bindings Python "
                "ou repasse camera.type a 'opencv'."
            ) from exc

        self.freenect = freenect

        try:
            self.read()
        except Exception as exc:
            raise RuntimeError(
                "Impossible de lire le Kinect v1. Verifie l'alimentation, l'USB et libfreenect."
            ) from exc

    def read(self):
        if self.freenect is None:
            raise RuntimeError("Kinect non initialise. Appelle open() avant read().")

        if self.stream == "video":
            frame, _timestamp = self.freenect.sync_get_video()
            if frame is None:
                raise RuntimeError("Impossible de lire l'image RGB du Kinect.")
            return cv2.cvtColor(frame, cv2.COLOR_RGB2BGR)

        depth, _timestamp = self.freenect.sync_get_depth()
        if depth is None:
            raise RuntimeError("Impossible de lire la profondeur du Kinect.")
        return self._depth_to_bgr(depth)

    def release(self) -> None:
        if self.freenect is not None:
            self.freenect.sync_stop()
            self.freenect = None

    def _depth_to_bgr(self, depth: np.ndarray) -> np.ndarray:
        depth = depth.astype(np.float32)
        valid = (depth > 0) & (depth >= self.depth_min_mm) & (depth <= self.depth_max_mm)

        clipped = np.clip(depth, self.depth_min_mm, self.depth_max_mm)
        normalized = 255.0 * (1.0 - ((clipped - self.depth_min_mm) / (self.depth_max_mm - self.depth_min_mm)))
        normalized[~valid] = 0

        depth_u8 = normalized.astype(np.uint8)
        return cv2.cvtColor(depth_u8, cv2.COLOR_GRAY2BGR)


def create_camera(config: dict):
    camera_type = config.get("type", "opencv")

    if camera_type == "opencv":
        return Camera(
            index=int(config["index"]),
            width=int(config["width"]),
            height=int(config["height"]),
            fps=int(config["fps"]),
        )

    if camera_type == "kinect_v1":
        return KinectV1Camera(
            stream=str(config.get("stream", "depth")),
            depth_min_mm=int(config.get("depth_min_mm", 500)),
            depth_max_mm=int(config.get("depth_max_mm", 4500)),
        )

    raise ValueError("camera.type doit etre 'opencv' ou 'kinect_v1'.")
