#!/usr/bin/env python3.12
"""
deblur.py — Réduction du flou de mouvement sur une vidéo rugby.

Technique : bilateral filter (débruitage bords nets) + unsharp masking (accentuation).
Plus efficace que ffmpeg unsharp sur les panoramiques caméra.

Usage :
    python3.12 deblur.py <input_video> --output <output_video>
    python3.12 deblur.py match.mp4 --output match_net.mp4 --strength 1.5
"""

import argparse
import sys
import cv2
import numpy as np
from pathlib import Path


def deblur_frame(frame: np.ndarray, strength: float = 1.5) -> np.ndarray:
    # Bilateral filter : réduit le bruit sans flouter les contours
    denoised = cv2.bilateralFilter(frame, d=9, sigmaColor=75, sigmaSpace=75)

    # Unsharp masking : soustrait une version floue pour accentuer les détails
    blurred = cv2.GaussianBlur(denoised, (0, 0), sigmaX=2.0)
    sharpened = cv2.addWeighted(denoised, 1.0 + strength, blurred, -strength, 0)

    return np.clip(sharpened, 0, 255).astype(np.uint8)


def process_video(input_path: str, output_path: str, strength: float = 1.5) -> None:
    cap = cv2.VideoCapture(input_path)
    if not cap.isOpened():
        print("Erreur : impossible d'ouvrir %s" % input_path)
        sys.exit(1)

    fps    = cap.get(cv2.CAP_PROP_FPS)
    width  = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
    height = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
    total  = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))

    fourcc = cv2.VideoWriter_fourcc(*"mp4v")
    out    = cv2.VideoWriter(output_path, fourcc, fps, (width, height))

    print("Deblur : %s → %s" % (input_path, output_path))
    print("  %.1f fps | %dx%d | %d frames | strength=%.1f" % (fps, width, height, total, strength))

    processed = 0
    while True:
        ret, frame = cap.read()
        if not ret:
            break
        out.write(deblur_frame(frame, strength))
        processed += 1
        if processed % 100 == 0:
            print("  %d / %d frames (%.0f%%)" % (processed, total, 100 * processed / total))

    cap.release()
    out.release()
    print("Terminé : %d frames traitées → %s" % (processed, output_path))


def main() -> None:
    parser = argparse.ArgumentParser(description="Défloutage vidéo rugby")
    parser.add_argument("input",            help="Vidéo source")
    parser.add_argument("--output", "-o",   required=True, help="Vidéo de sortie")
    parser.add_argument("--strength", "-s", type=float, default=1.5,
                        help="Intensité du sharpening 0.5-3.0 (défaut: 1.5)")
    args = parser.parse_args()

    if not Path(args.input).exists():
        print("Erreur : fichier introuvable : %s" % args.input)
        sys.exit(1)

    if args.strength < 0.1 or args.strength > 5.0:
        print("Erreur : strength doit être entre 0.1 et 5.0")
        sys.exit(1)

    process_video(args.input, args.output, args.strength)


if __name__ == "__main__":
    main()
