#!/usr/bin/env python3.12
"""
deblur.py — Amélioration qualité vidéo rugby avant annotation YOLO.

Pipeline par frame :
  1. Bilateral filter    — débruitage en préservant les contours
  2. Unsharp masking     — accentuation des détails (joueurs, maillots)
  3. CLAHE               — contraste adaptatif (soleil/ombre sur terrain)
  4. Gamma correction    — correction exposition (contre-jour)

Usage :
    python3.12 deblur.py <input_video> --output <output_video>
    python3.12 deblur.py match.mp4 --output match_net.mp4 --strength 1.5 --gamma 1.1
"""

import argparse
import sys
import cv2
import numpy as np
from pathlib import Path


def apply_clahe(frame: np.ndarray) -> np.ndarray:
    # CLAHE sur le canal L (luminosité) en LAB — corrige les zones sur/sous-exposées
    lab   = cv2.cvtColor(frame, cv2.COLOR_BGR2LAB)
    l, a, b = cv2.split(lab)
    clahe = cv2.createCLAHE(clipLimit=2.0, tileGridSize=(8, 8))
    l     = clahe.apply(l)
    return cv2.cvtColor(cv2.merge([l, a, b]), cv2.COLOR_LAB2BGR)


def apply_gamma(frame: np.ndarray, gamma: float) -> np.ndarray:
    # Table de correspondance gamma — corrige la luminosité globale
    table = (np.arange(256) / 255.0) ** (1.0 / gamma) * 255
    return cv2.LUT(frame, table.astype(np.uint8))


def enhance_frame(frame: np.ndarray, strength: float = 1.5, gamma: float = 1.0) -> np.ndarray:
    # 1. Bilateral filter
    denoised = cv2.bilateralFilter(frame, d=9, sigmaColor=75, sigmaSpace=75)

    # 2. Unsharp masking
    blurred   = cv2.GaussianBlur(denoised, (0, 0), sigmaX=2.0)
    sharpened = cv2.addWeighted(denoised, 1.0 + strength, blurred, -strength, 0)
    sharpened = np.clip(sharpened, 0, 255).astype(np.uint8)

    # 3. CLAHE (contraste adaptatif)
    enhanced = apply_clahe(sharpened)

    # 4. Gamma correction (si != 1.0)
    if abs(gamma - 1.0) > 0.01:
        enhanced = apply_gamma(enhanced, gamma)

    return enhanced


def process_video(input_path: str, output_path: str, strength: float = 1.5, gamma: float = 1.0) -> None:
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
    print("  %.1f fps | %dx%d | %d frames | strength=%.1f | gamma=%.2f" % (fps, width, height, total, strength, gamma))

    processed = 0
    while True:
        ret, frame = cap.read()
        if not ret:
            break
        out.write(enhance_frame(frame, strength, gamma))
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
    parser.add_argument("--gamma", "-g", type=float, default=1.1,
                        help="Correction gamma 0.5-2.0 — >1 éclaircit, <1 assombrit (défaut: 1.1)")
    args = parser.parse_args()

    if not Path(args.input).exists():
        print("Erreur : fichier introuvable : %s" % args.input)
        sys.exit(1)

    if args.strength < 0.1 or args.strength > 5.0:
        print("Erreur : strength doit être entre 0.1 et 5.0")
        sys.exit(1)

    process_video(args.input, args.output, args.strength, args.gamma)


if __name__ == "__main__":
    main()
