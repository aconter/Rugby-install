#!/usr/bin/env python3
"""
preannotate.py — Pré-annotation automatique pour CVAT

Détecte joueurs et ballon avec YOLOv8 sur une vidéo rugby,
génère un fichier COCO JSON importable dans CVAT.

Tous les joueurs sont labelisés "player_team1" par défaut.
Dans CVAT tu changes uniquement les joueurs de l'équipe adverse
en "player_team2" — 10x plus rapide que dessiner chaque boîte.

Usage:
    python3 preannotate.py <video> [--step 10] [--conf 0.35] [--model yolov8n.pt]

Exemple:
    python3 preannotate.py MARMANDE-NANTES_5fps.mp4 --step 10 --conf 0.35
"""

import argparse
import json
import sys
from pathlib import Path

try:
    import cv2
    from ultralytics import YOLO
except ImportError:
    print("❌ Dépendances manquantes : pip install ultralytics opencv-python")
    sys.exit(1)


# Classes COCO que l'on garde
COCO_PERSON       = 0
COCO_SPORTS_BALL  = 32

# Mapping vers les labels CVAT du projet
# Tous les joueurs → player_team1 (à relabeler dans CVAT)
# Ballon          → ball
CATEGORY_MAP = {
    COCO_PERSON:      {"id": 1, "name": "player_team1"},
    COCO_SPORTS_BALL: {"id": 3, "name": "ball"},
}

CATEGORIES = [
    {"id": 1, "name": "player_team1"},
    {"id": 2, "name": "player_team2"},
    {"id": 3, "name": "ball"},
    {"id": 4, "name": "referee"},
]


def preannotate(video_path: str, step: int, conf: float, model_name: str) -> dict:
    video = Path(video_path)
    if not video.exists():
        print(f"❌ Vidéo introuvable : {video_path}")
        sys.exit(1)

    print(f"📂 Vidéo   : {video.name}")
    print(f"🔧 Modèle  : {model_name}")
    print(f"🎞️  Step    : 1 frame / {step}")
    print(f"🎯 Conf    : {conf}")
    print()

    model = YOLO(model_name)
    cap   = cv2.VideoCapture(str(video))

    total_frames = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
    width        = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
    height       = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
    fps          = cap.get(cv2.CAP_PROP_FPS)

    print(f"📐 Résolution : {width}×{height}  |  {fps:.1f} fps  |  {total_frames} frames")
    print(f"📊 Frames à annoter : ~{total_frames // step}")
    print()

    images      = []
    annotations = []
    ann_id      = 1
    frame_num   = 0
    done        = 0

    while cap.isOpened():
        ret, frame = cap.read()
        if not ret:
            break

        if frame_num % step == 0:
            results = model(
                frame,
                classes=[COCO_PERSON, COCO_SPORTS_BALL],
                conf=conf,
                iou=0.15,
                max_det=35,
                agnostic_nms=True,
                verbose=False,
            )[0]

            boxes = results.boxes
            if len(boxes) > 0:
                images.append({
                    "id":        frame_num,
                    "frame_id":  frame_num,
                    "file_name": f"frame_{frame_num:06d}.jpg",
                    "width":     width,
                    "height":    height,
                })

                for box in boxes:
                    cls_id = int(box.cls[0])
                    if cls_id not in CATEGORY_MAP:
                        continue

                    x1, y1, x2, y2 = box.xyxy[0].tolist()
                    bw, bh = x2 - x1, y2 - y1
                    score  = float(box.conf[0])

                    annotations.append({
                        "id":          ann_id,
                        "image_id":    frame_num,
                        "category_id": CATEGORY_MAP[cls_id]["id"],
                        "bbox":        [round(x1, 1), round(y1, 1),
                                        round(bw, 1), round(bh, 1)],
                        "area":        round(bw * bh, 1),
                        "score":       round(score, 3),
                        "segmentation": [],
                        "iscrowd":     0,
                    })
                    ann_id += 1

            done += 1
            if done % 50 == 0:
                pct = frame_num / max(total_frames, 1) * 100
                print(f"  {pct:5.1f}%  —  {done} frames traitées, "
                      f"{ann_id-1} détections", flush=True)

        frame_num += 1

    cap.release()
    return {"images": images, "annotations": annotations, "categories": CATEGORIES}


def main():
    parser = argparse.ArgumentParser(description="Pré-annotation CVAT pour rugby")
    parser.add_argument("video",              help="Chemin vers la vidéo")
    parser.add_argument("--step",   type=int,   default=10,
                        help="Annoter 1 frame sur N (défaut: 10)")
    parser.add_argument("--conf",   type=float, default=0.35,
                        help="Seuil de confiance YOLOv8 (défaut: 0.35)")
    parser.add_argument("--model",  default="yolov8n.pt",
                        help="Modèle YOLOv8 (défaut: yolov8n.pt)")
    parser.add_argument("--output", default=None,
                        help="Fichier de sortie (défaut: <video>_cvat.json)")
    args = parser.parse_args()

    data = preannotate(args.video, args.step, args.conf, args.model)

    # Fichier de sortie
    stem   = Path(args.video).stem
    output = Path(args.output) if args.output else Path(f"{stem}_cvat.json")
    output.write_text(json.dumps(data, indent=2))

    n_frames = len(data["images"])
    n_boxes  = len(data["annotations"])
    n_players = sum(1 for a in data["annotations"] if a["category_id"] == 1)
    n_balls   = sum(1 for a in data["annotations"] if a["category_id"] == 3)

    print()
    print("════════════════════════════════════════")
    print(f"  ✅ Pré-annotation terminée")
    print("════════════════════════════════════════")
    print(f"  Frames annotées : {n_frames}")
    print(f"  Joueurs détectés : {n_players}")
    print(f"  Ballons détectés : {n_balls}")
    print(f"  Total boîtes     : {n_boxes}")
    print(f"  Fichier          : {output}")
    print("════════════════════════════════════════")
    print()
    print("📥 Importer dans CVAT :")
    print(f"   Task → Actions → Upload annotations → COCO 1.0 → {output.name}")
    print()
    print("🏷️  Dans CVAT, change uniquement :")
    print("   player_team1 → player_team2  pour l'équipe adverse")
    print("   player_team1 → referee       pour les arbitres")


if __name__ == "__main__":
    main()
