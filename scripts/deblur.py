#!/usr/bin/env python3.12
"""
deblur.py — Amélioration qualité vidéo rugby avant annotation YOLO.

Pipeline par frame :
  1. White balance      — normalise les couleurs (gris monde) pour cohérence outdoor
  2. Saturation boost   — renforce les couleurs de maillots (team1 vs team2)
  3. Bilateral filter   — débruitage en préservant les contours
  4. Unsharp masking    — accentuation des détails (joueurs, numéros)
  5. CLAHE              — contraste adaptatif (soleil/ombre sur terrain)
  6. Gamma correction   — correction exposition (contre-jour)

Usage :
    python3.12 deblur.py <input_video> --output <output_video>
    python3.12 deblur.py match.mp4 --output match_net.mp4 --strength 1.5 --gamma 1.1 --saturation 1.3
"""

import argparse
import sys
import cv2
import numpy as np
from pathlib import Path


def apply_white_balance(frame: np.ndarray) -> np.ndarray:
    # Algorithme "gray world" : suppose que la moyenne des couleurs doit être neutre
    # Corrige les dominantes de couleur dues à l'heure, nuages, ombre
    result = frame.copy().astype(np.float32)
    avg_b = np.mean(result[:, :, 0])
    avg_g = np.mean(result[:, :, 1])
    avg_r = np.mean(result[:, :, 2])
    avg   = (avg_b + avg_g + avg_r) / 3.0
    result[:, :, 0] = np.clip(result[:, :, 0] * (avg / avg_b), 0, 255)
    result[:, :, 1] = np.clip(result[:, :, 1] * (avg / avg_g), 0, 255)
    result[:, :, 2] = np.clip(result[:, :, 2] * (avg / avg_r), 0, 255)
    return result.astype(np.uint8)


def apply_saturation(frame: np.ndarray, factor: float) -> np.ndarray:
    # Boost saturation canal S en HSV — renforce les couleurs de maillots
    hsv = cv2.cvtColor(frame, cv2.COLOR_BGR2HSV).astype(np.float32)
    hsv[:, :, 1] = np.clip(hsv[:, :, 1] * factor, 0, 255)
    return cv2.cvtColor(hsv.astype(np.uint8), cv2.COLOR_HSV2BGR)


def apply_clahe(frame: np.ndarray) -> np.ndarray:
    # CLAHE sur le canal L (luminosité) en LAB — corrige les zones sur/sous-exposées
    lab     = cv2.cvtColor(frame, cv2.COLOR_BGR2LAB)
    l, a, b = cv2.split(lab)
    clahe   = cv2.createCLAHE(clipLimit=2.0, tileGridSize=(8, 8))
    l       = clahe.apply(l)
    return cv2.cvtColor(cv2.merge([l, a, b]), cv2.COLOR_LAB2BGR)


def apply_gamma(frame: np.ndarray, gamma: float) -> np.ndarray:
    table = (np.arange(256) / 255.0) ** (1.0 / gamma) * 255
    return cv2.LUT(frame, table.astype(np.uint8))


def enhance_frame(frame: np.ndarray, strength: float, gamma: float, saturation: float) -> np.ndarray:
    # 1. White balance
    out = apply_white_balance(frame)

    # 2. Saturation boost
    if abs(saturation - 1.0) > 0.01:
        out = apply_saturation(out, saturation)

    # 3. Bilateral filter
    out = cv2.bilateralFilter(out, d=9, sigmaColor=75, sigmaSpace=75)

    # 4. Unsharp masking
    blurred = cv2.GaussianBlur(out, (0, 0), sigmaX=2.0)
    out     = cv2.addWeighted(out, 1.0 + strength, blurred, -strength, 0)
    out     = np.clip(out, 0, 255).astype(np.uint8)

    # 5. CLAHE
    out = apply_clahe(out)

    # 6. Gamma correction
    if abs(gamma - 1.0) > 0.01:
        out = apply_gamma(out, gamma)

    return out


def process_video(input_path: str, output_path: str,
                  strength: float, gamma: float, saturation: float) -> None:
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

    print("Enhance : %s → %s" % (input_path, output_path))
    print("  %.1f fps | %dx%d | %d frames | strength=%.1f | gamma=%.2f | saturation=%.2f"
          % (fps, width, height, total, strength, gamma, saturation))

    processed = 0
    while True:
        ret, frame = cap.read()
        if not ret:
            break
        out.write(enhance_frame(frame, strength, gamma, saturation))
        processed += 1
        if processed % 100 == 0:
            print("  %d / %d frames (%.0f%%)" % (processed, total, 100 * processed / total))

    cap.release()
    out.release()
    print("Terminé : %d frames traitées → %s" % (processed, output_path))


def main() -> None:
    parser = argparse.ArgumentParser(description="Amélioration qualité vidéo rugby")
    parser.add_argument("input",              help="Vidéo source")
    parser.add_argument("--output",    "-o",  required=True, help="Vidéo de sortie")
    parser.add_argument("--strength",  "-s",  type=float, default=1.5,
                        help="Intensité sharpening 0.5-3.0 (défaut: 1.5)")
    parser.add_argument("--gamma",     "-g",  type=float, default=1.1,
                        help="Gamma >1 éclaircit, <1 assombrit (défaut: 1.1)")
    parser.add_argument("--saturation", "-c", type=float, default=1.3,
                        help="Boost couleurs maillots 1.0-2.0 (défaut: 1.3)")
    args = parser.parse_args()

    if not Path(args.input).exists():
        print("Erreur : fichier introuvable : %s" % args.input)
        sys.exit(1)

    process_video(args.input, args.output, args.strength, args.gamma, args.saturation)


if __name__ == "__main__":
    main()
