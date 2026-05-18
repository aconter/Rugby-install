# Guide GPU — Entraînement sur Vast.ai

> Le VPS Hetzner tourne en permanence pour CVAT, Grafana et les analyses.
> Vast.ai est loué **uniquement pour entraîner** un modèle, puis détruit.
> Tu paies à l'heure — une session d'entraînement coûte ~0.10-0.50€.

---

## Architecture

```
Hetzner CPX31 (11€/mois — toujours allumé)
  → CVAT, Grafana, runner
  → Analyses vidéo CPU (batch, résultats le lendemain)
  → Stockage des modèles .pt

Vast.ai (0.20€/h — allumé le temps d'entraîner, puis éteint)
  → GPU RTX 3080/4090
  → Entraînement YOLOv8 (30 min au lieu de 3h)
  → StrongSORT re-ID (Phase 4)
  → OCR Phase 5 si besoin
```

---

## Quand utiliser le GPU ?

| Phase | CPU Hetzner | GPU Vast.ai |
|-------|-------------|-------------|
| 1 — Annotation CVAT | ✅ | — |
| 2 — Entraînement équipes (100 epochs) | 2-3h ✅ | 8 min |
| 3 — Entraînement ballon | 1-2h ✅ | 5 min |
| 4 — StrongSORT re-ID | 23h ❌ | 3h ✅ |
| 5 — OCR numéros maillot | ✅ (75 sec) | — |
| 6 — Génération stats | ✅ | — |
| Analyser 1 vidéo (inférence) | 45 min ✅ | 8 min |
| Analyser 30 vidéos en parallèle | 22h ❌ | 4h ✅ |

**Règle simple :**
- Phases 1, 2, 3, 5, 6 → CPU Hetzner suffit
- Phase 4 (StrongSORT) et volume > 15 vidéos → louer GPU Vast.ai

---

## Étape par étape — Louer et utiliser Vast.ai

### 1. Créer un compte

→ [vast.ai](https://vast.ai) → Sign up → Ajouter une carte bancaire (prépayé)
→ Recharger 5-10€ pour commencer

---

### 2. Choisir une machine GPU

Sur le dashboard Vast.ai :

```
Search → Filtres :
  GPU : RTX 3080 ou RTX 3090
  RAM : 16 GB minimum
  Disk : 20 GB minimum
  Image : pytorch/pytorch:latest (ou vastai/pytorch)
  Prix : < 0.30€/h
```

→ Cliquer **Rent** sur la machine choisie

---

### 3. Se connecter en SSH

```bash
# La commande SSH apparaît dans le dashboard Vast.ai
ssh -p <PORT> root@<IP_vast>
```

---

### 4. Envoyer le dataset depuis le VPS Hetzner

```bash
# Depuis le VPS Hetzner :
scp -P <PORT> ~/rugby-ai/data/datasets/task_5_07-05.zip root@<IP_vast>:~/
```

Ou depuis ton PC Windows :
```powershell
scp -P <PORT> C:\Users\Antoine\Downloads\task_5_07-05.zip root@<IP_vast>:~/
```

---

### 5. Préparer l'environnement sur Vast.ai

```bash
# Sur la machine Vast.ai :
pip install ultralytics

mkdir -p ~/datasets/match1
unzip task_5_07-05.zip -d ~/datasets/match1/

# Vérifier que le GPU est détecté
python3 -c "import torch; print(torch.cuda.is_available(), torch.cuda.get_device_name(0))"
# → True  NVIDIA GeForce RTX 3080
```

---

### 6. Lancer l'entraînement Phase 2

```bash
python3 - << 'EOF'
from ultralytics import YOLO

model = YOLO('yolov8n.pt')
model.train(
    data='/root/datasets/match1/match1.yaml',
    epochs=100,
    imgsz=640,
    batch=16,         # batch plus grand grâce au GPU
    device=0,         # GPU 0
    name='rugby_v1',
    project='/root/runs/train'
)
EOF
```

Durée estimée : **8-15 min** sur RTX 3080.

---

### 7. Vérifier les métriques

```bash
cat ~/runs/train/rugby_v1/results.csv | tail -5
# Vérifier que mAP50 > 0.70 à la dernière epoch
```

---

### 8. Récupérer le modèle sur le VPS Hetzner

```bash
# Depuis le VPS Hetzner :
scp -P <PORT> root@<IP_vast>:~/runs/train/rugby_v1/weights/best.pt \
    ~/rugby-ai/models/rugby_v1_best.pt

# Vérifier
ls -lh ~/rugby-ai/models/
```

---

### 9. Détruire la machine Vast.ai ⚠️

**IMPORTANT — ne pas oublier cette étape.**

→ Dashboard Vast.ai → ta machine → **Destroy**

La machine est supprimée, les données dessus sont perdues.
Le modèle est déjà sauvegardé sur le VPS Hetzner.

---

## Entraînement Phase 4 — StrongSORT re-ID

Phase 4 nécessite un GPU car le modèle d'apparence OSNet est lourd.

```bash
# Sur Vast.ai, après avoir envoyé le dataset :
pip install ultralytics boxmot

python3 - << 'EOF'
from ultralytics import YOLO

# Repartir du modèle Phase 2
model = YOLO('/root/rugby_v1_best.pt')
model.track(
    source='/root/videos/MARMANDE-NANTES_5fps.mp4',
    tracker='strongsort.yaml',
    conf=0.35,
    save=True,
    project='/root/runs/track',
    name='rugby_v1_strongsort'
)
EOF
```

Durée : **2-3h** sur RTX 3080 pour un match complet.

---

## Analyser plusieurs vidéos en parallèle (lundi soir)

Quand tu as 20+ clubs qui envoient leur vidéo le weekend :

```bash
# Sur Vast.ai, script d'analyse en lot :
for video in ~/videos/*.mp4; do
    python3 analyze.py \
        --video "$video" \
        --model ~/rugby-ai/models/rugby_v1_best.pt \
        --output ~/outputs/
done
```

30 vidéos × 8 min = **4h de GPU** → coût : ~0.80€ pour 30 clubs.

---

## Coûts réels

| Session | Durée | Coût |
|---------|-------|------|
| Entraînement Phase 2 (100 epochs) | 15 min | **~0.05€** |
| Entraînement Phase 4 (StrongSORT) | 3h | **~0.60€** |
| Analyse 1 vidéo match | 8 min | **~0.03€** |
| Analyse 30 vidéos (lundi soir) | 4h | **~0.80€** |
| Entraînement + fine-tuning complet | 5h | **~1.00€** |

---

## Résumé — Workflow complet

```
1. CVAT (Hetzner) → annoter 300 frames
         ↓
2. Vast.ai → louer GPU → entraîner → récupérer best.pt → détruire
         ↓
3. Hetzner → copier best.pt → tester sur vidéo CPU
         ↓
4. Si mAP50 > 0.70 → Phase 3 (ballon) → même workflow GPU
         ↓
5. Analyses vidéo quotidiennes → CPU Hetzner (résultats en 45 min)
         ↓
6. Lundi soir > 15 clubs → louer GPU 4h → traiter tout → détruire
```

---

## Checklist avant de détruire la machine Vast.ai

```
[ ] best.pt récupéré sur le VPS Hetzner
[ ] results.csv sauvegardé (métriques)
[ ] Courbes d'entraînement sauvegardées (optionnel)
[ ] Modèle testé sur 1 vidéo avant de quitter
[ ] Machine détruite sur dashboard Vast.ai
```

> ⚠️ Tout ce qui reste sur Vast.ai après Destroy est perdu.
> Toujours copier les fichiers importants AVANT de détruire.
