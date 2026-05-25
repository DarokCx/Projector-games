import argparse
import json
import time
from pathlib import Path

import cv2

from camera import create_camera
from calibration import Calibration
from debug_view import DebugView
from detector import MotionBlobDetector
from renderer import ParticleRenderer


def load_config(path: str) -> dict:
    return json.loads(Path(path).read_text(encoding="utf-8"))


class MouseCalibrationCollector:
    def __init__(self) -> None:
        self.points: list[tuple[int, int]] = []
        self.active = False

    def start(self) -> None:
        self.points = []
        self.active = True
        print("Calibration: clique 4 coins dans l'image camera: haut-gauche, haut-droite, bas-droite, bas-gauche.")

    def callback(self, event, x, y, _flags, _param) -> None:
        if not self.active or event != cv2.EVENT_LBUTTONDOWN:
            return

        self.points.append((x, y))
        print(f"Point calibration {len(self.points)}/4: {x}, {y}")
        if len(self.points) >= 4:
            self.active = False


def handle_actions(actions: list[str], renderer, calibration, detector, debug_enabled, collector):
    quit_requested = False

    for action in actions:
        if action == "quit":
            quit_requested = True
        elif action == "calibrate":
            calibration.clear()
            detector.reset_background()
            collector.start()
        elif action == "debug":
            debug_enabled = not debug_enabled
        elif action == "fullscreen":
            renderer.toggle_fullscreen()
        elif action == "save":
            calibration.save()
            print(f"Calibration sauvegardee dans {calibration.path}")

    return quit_requested, debug_enabled


def main() -> int:
    parser = argparse.ArgumentParser(description="Prototype de plancher interactif OpenCV/Pygame.")
    parser.add_argument("--config", default="config.json", help="Chemin vers le fichier de configuration JSON.")
    args = parser.parse_args()

    config = load_config(args.config)
    camera_config = config["camera"]
    projector_config = config["projector"]

    camera = create_camera(camera_config)
    detector = MotionBlobDetector(config["detector"])
    calibration = Calibration(
        config["calibration"]["file"],
        (int(projector_config["width"]), int(projector_config["height"])),
    )
    calibration.load()

    renderer = ParticleRenderer(
        width=int(projector_config["width"]),
        height=int(projector_config["height"]),
        fullscreen=bool(projector_config["fullscreen"]),
        config=config["game"],
    )
    debug_view = DebugView(scale=float(config["debug"]["window_scale"]))
    collector = MouseCalibrationCollector()
    debug_enabled = bool(config["debug"]["enabled"])

    try:
        camera.open()
        renderer.start()
        cv2.namedWindow(debug_view.window_name)
        cv2.setMouseCallback(debug_view.window_name, collector.callback)
    except Exception as exc:
        print(f"Erreur au demarrage: {exc}")
        camera.release()
        renderer.stop()
        return 1

    last_time = time.perf_counter()
    fps = 0.0
    quit_requested = False

    try:
        while not quit_requested:
            frame = camera.read()
            blobs, mask, blob_frame = detector.detect(frame)

            if len(collector.points) == 4 and not calibration.is_ready:
                calibration.set_camera_points(collector.points)
                print("Calibration active. Appuie sur 's' pour la sauvegarder.")

            camera_points = [(blob.x, blob.y) for blob in blobs]
            game_points = calibration.map_points(camera_points) if calibration.is_ready else []

            renderer.update(game_points)
            renderer.draw(game_points, calibrated=calibration.is_ready)

            now = time.perf_counter()
            dt = max(1e-6, now - last_time)
            last_time = now
            fps = (fps * 0.9) + ((1.0 / dt) * 0.1)

            actions = renderer.handle_events()
            key = cv2.waitKey(1) & 0xFF
            if key == ord("q"):
                actions.append("quit")
            elif key == ord("c"):
                actions.append("calibrate")
            elif key == ord("d"):
                actions.append("debug")
            elif key == ord("f"):
                actions.append("fullscreen")
            elif key == ord("s"):
                actions.append("save")

            quit_requested, debug_enabled = handle_actions(
                actions, renderer, calibration, detector, debug_enabled, collector
            )

            if debug_enabled:
                overlay = calibration.draw_overlay(blob_frame, collector.points)
                debug_view.show(frame, mask, overlay, fps)

    except KeyboardInterrupt:
        pass
    except Exception as exc:
        print(f"Erreur runtime: {exc}")
        return_code = 1
    else:
        return_code = 0
    finally:
        camera.release()
        renderer.stop()
        cv2.destroyAllWindows()

    return return_code


if __name__ == "__main__":
    raise SystemExit(main())
