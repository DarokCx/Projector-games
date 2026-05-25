# Prototype de plancher interactif Raspberry Pi / OpenCV / Pygame

Ce projet est un MVP pour un jeu de plancher interactif portable:

- Raspberry Pi 5
- camera USB UVC, PS Eye compatible Linux, ou Pi Camera exposee via OpenCV
- Kinect v1 optionnel via libfreenect
- projecteur HDMI
- detection OpenCV legere
- rendu Pygame plein ecran ou fenetre

Le systeme detecte des blobs de mouvement dans l'image camera, transforme leurs coordonnees vers l'espace du projecteur avec une homographie, puis les utilise pour faire reagir un champ de particules.

## Structure

```text
.
├── calibration.json
├── config.json
├── README.md
├── requirements.txt
└── src
    ├── __init__.py
    ├── calibration.py
    ├── camera.py
    ├── debug_view.py
    ├── detector.py
    ├── main.py
    └── renderer.py
```

## Architecture

- `src/camera.py`: ouverture et lecture de la camera OpenCV ou Kinect v1.
- `src/detector.py`: detection de mouvement par fond courant, masque, morphologie et contours.
- `src/calibration.py`: sauvegarde/chargement des 4 coins camera et homographie camera -> projecteur.
- `src/debug_view.py`: fenetre de debug avec image brute, masque, blobs et FPS.
- `src/renderer.py`: rendu Pygame, particules et interactions.
- `src/main.py`: boucle temps reel, clavier, orchestration camera/detection/rendu.
- `config.json`: parametres faciles a modifier.
- `calibration.json`: calibration sauvegardee.

## Installation Raspberry Pi OS

Mettre le systeme a jour:

```bash
sudo apt update
sudo apt upgrade -y
```

Installer Python, OpenCV systeme et les dependances utiles:

```bash
sudo apt install -y python3 python3-venv python3-pip python3-opencv libsdl2-dev
```

Creer un environnement virtuel:

```bash
python3 -m venv .venv --system-site-packages
source .venv/bin/activate
pip install --upgrade pip
pip install pygame numpy
```

Alternative plus simple, si tu preferes installer via `requirements.txt`:

```bash
python3 -m venv .venv --system-site-packages
source .venv/bin/activate
pip install -r requirements.txt
```

Sur Raspberry Pi, `python3-opencv` via `apt` est souvent plus stable et plus rapide a installer que `opencv-python` via `pip`.

### Kinect v1 optionnel

Le Kinect v1 demande libfreenect et ses bindings Python. Selon la distribution, commence par:

```bash
sudo apt install -y freenect libfreenect-dev python3-freenect
```

Si `python3-freenect` n'est pas disponible, installe les bindings Python correspondant a ta distribution libfreenect. Le Kinect v1 a aussi besoin de son alimentation externe, pas seulement du cable USB.

## Configuration

Modifie `config.json` pour ajuster:

- `camera.index`: index camera OpenCV, souvent `0`.
- `camera.width` / `camera.height`: commence en `640x480`, puis teste `320x240` si le Pi force.
- `camera.type`: `opencv` par defaut, ou `kinect_v1` pour utiliser un Kinect v1.
- `camera.stream`: avec Kinect v1, `depth` pour la profondeur ou `video` pour l'image RGB.
- `camera.depth_min_mm` / `camera.depth_max_mm`: plage de profondeur conservee pour le mode `depth`.
- `detector.threshold`: seuil de difference avec le fond.
- `detector.min_blob_area`: taille minimale d'un pied/main detecte.
- `projector.width` / `projector.height`: resolution de sortie HDMI.
- `projector.fullscreen`: `true` pour plein ecran au lancement.

Exemple Kinect v1:

```json
{
  "camera": {
    "type": "kinect_v1",
    "stream": "depth",
    "depth_min_mm": 500,
    "depth_max_mm": 4500
  }
}
```

Le mode `depth` convertit la profondeur Kinect en image OpenCV 8-bit pour garder le reste du pipeline identique. Le mode `video` utilise l'image RGB du Kinect comme une camera classique.

## Lancement

```bash
source .venv/bin/activate
python src/main.py
```

Raccourcis:

- `q`: quitter
- `c`: recalibrer
- `d`: activer/desactiver la fenetre debug
- `f`: basculer plein ecran
- `s`: sauvegarder la calibration

## Calibration

1. Place le projecteur et la camera sans les bouger.
2. Lance le programme.
3. Appuie sur `c`.
4. Dans la fenetre debug OpenCV, clique les 4 coins de la surface projetee dans cet ordre:
   - haut-gauche
   - haut-droite
   - bas-droite
   - bas-gauche
5. Appuie sur `s` pour sauvegarder dans `calibration.json`.

Le rectangle rose affiche la zone de calibration cote camera. Le rectangle rose dans le rendu Pygame aide a cadrer la projection quand aucune calibration n'est chargee.

## Procedure de test

1. Tester la camera:

```bash
python - <<'PY'
import cv2
cap = cv2.VideoCapture(0)
print("camera ouverte:", cap.isOpened())
ok, frame = cap.read()
print("lecture frame:", ok, None if frame is None else frame.shape)
cap.release()
PY
```

2. Lancer en fenetre avec `projector.fullscreen` a `false`.
3. Laisser la scene vide 2 a 3 secondes pour stabiliser le fond.
4. Passer une main ou un pied dans la zone camera.
5. Verifier dans la fenetre debug:
   - image brute visible
   - masque blanc sur les zones en mouvement
   - cercle vert autour des blobs
   - FPS proche de 30 ou plus
6. Calibrer avec `c`, cliquer les 4 coins, puis sauvegarder avec `s`.
7. Marcher dans la zone projetee et verifier que les particules fuient le contact.
8. Passer en plein ecran avec `f`.

## Conseils de performance

- Si le FPS descend trop bas, passer la camera en `320x240`.
- Augmenter `detector.min_blob_area` pour ignorer le bruit.
- Augmenter `detector.threshold` si l'eclairage varie beaucoup.
- Reduire `game.particle_count` si le rendu est le facteur limitant.
- Preferer une camera UVC Linux bien supportee, exposee comme `/dev/video0`.
- Fixer l'exposition et la balance des blancs avec `v4l2-ctl` si la camera change trop l'image.

Exemple:

```bash
sudo apt install -y v4l-utils
v4l2-ctl --list-devices
v4l2-ctl -d /dev/video0 --list-ctrls
```

## Ameliorations possibles

- Ajouter un mode "capture du fond" manuel au lieu du fond courant permanent.
- Filtrer les blobs par vitesse et persistance pour reduire les faux positifs.
- Ajouter une exclusion des pixels tres lumineux de la projection.
- Utiliser une camera NoIR et une lumiere infrarouge pour mieux separer projection et joueurs.
- Ajouter plusieurs jeux simples: eau, neige, sable, bulles, targets a ecraser.
- Ajouter un outil de calibration plus confortable avec zoom et correction d'ordre des coins.
- Ajouter un watchdog FPS et des presets Raspberry Pi `640x480` / `320x240`.
