# Roadmap IA — Détection et analyse rugby

Chaque phase s'appuie sur la précédente.
Ne pas passer à la suivante avant d'avoir validé les critères de réussite.

---

## Vue d'ensemble

```
Phase 1  →  Phase 2  →  Phase 3  →  Phase 4  →  Phase 5
Annoter     Entraîner   Ballon      Re-ID       Stats
300 frames  équipes     100 frames  StrongSORT  Heatmaps
```

---

## Phase 1 — Annotation des équipes

### Objectif
Créer le dataset d'entraînement : apprendre au modèle à distinguer
les deux équipes, les arbitres, et détecter tous les joueurs visibles.

### Outils
- **CVAT** : annotation manuelle + relabeling
- **Workflow `preannotate.yml`** : pré-remplissage automatique des boîtes

### Étapes détaillées

**1. Lancer la pré-annotation**

GitHub Actions → **Pré-annoter une vidéo** :
```
video      : MARMANDE-NANTES_5fps.mp4
step       : 10
confidence : 0.35
model      : yolov8n.pt
```

**2. Importer dans CVAT**
```
Task → Actions → Upload annotations → COCO 1.0
→ Sélectionner le fichier _cvat.json généré
```

**3. Corriger et relabeler dans CVAT**

| Action | Quoi faire |
|--------|-----------|
| Boîtes pré-remplies en `player_team1` | Vérifier position et taille |
| Joueurs équipe adverse | Changer en `player_team2` |
| Arbitres (maillot noir) | Changer en `referee` |
| Faux positifs (panneau, spectateur) | Supprimer |
| Joueurs manqués | Dessiner manuellement |

**4. Règles d'annotation à respecter**
- Boîte serrée autour du corps (pas trop large)
- Annoter **tous** les joueurs visibles sur la frame — pas seulement certains
- Joueur hors cadre → touche `O` (outside)
- Joueur flou mais équipe identifiable → annoter quand même
- Joueur flou, équipe impossible à identifier → skip la frame

**5. Stratégie de sélection des frames**
- Viser **1 frame annotée toutes les 25-50 frames**
- Privilégier les phases de **jeu ouvert** (joueurs espacés)
- Éviter : coups d'envoi, mêlées, regroupements serrés
- Varier les situations : attaque, défense, jeu au pied, courses

### Volume cible

| Quantité | Résultat attendu |
|----------|-----------------|
| 100 frames | Modèle fonctionnel mais imprécis |
| **300 frames** | ✅ Cible phase 1 — détection fiable |
| 600+ frames | Modèle robuste toutes conditions |

### Critères de passage à la Phase 2
- [ ] 300 frames annotées et sauvegardées dans CVAT
- [ ] Toutes les frames ont `player_team1` ET `player_team2` présents
- [ ] Ratio équilibré : environ 50% frames chaque équipe en attaque
- [ ] Export CVAT réalisé (format YOLO ou COCO)

---

## Phase 2 — Entraînement détection des équipes

### Objectif
Fine-tuner YOLOv8 sur le dataset annoté pour qu'il distingue
automatiquement les deux équipes et les arbitres.

### Outils
- **YOLOv8** (Ultralytics) — fine-tuning à partir de `yolov8n.pt`
- **Workflow `train.yml`** *(à créer)* — entraînement sur la machine
- **MLflow** *(optionnel)* — suivi des métriques d'entraînement

### Étapes détaillées

**1. Exporter les annotations depuis CVAT**
```
Task → Actions → Export annotations
Format : YOLO 1.1
→ Télécharger le zip
→ Déposer dans ~/rugby-ai/data/datasets/match1/
```

**2. Structure du dataset attendue**
```
datasets/match1/
├── images/
│   ├── train/    ← 80% des frames (240 frames)
│   └── val/      ← 20% des frames (60 frames)
└── labels/
    ├── train/    ← fichiers .txt YOLO correspondants
    └── val/
```

**3. Fichier de configuration dataset** `match1.yaml`
```yaml
path: /home/antoine/rugby-ai/data/datasets/match1
train: images/train
val:   images/val

nc: 4
names:
  0: player_team1
  1: player_team2
  2: ball
  3: referee
```

**4. Lancer l'entraînement**
```bash
yolo train \
  model=yolov8n.pt \
  data=match1.yaml \
  epochs=100 \
  imgsz=640 \
  batch=16 \
  name=rugby_v1 \
  project=/home/antoine/rugby-ai/runs/train
```

**5. Métriques à surveiller**

| Métrique | Objectif phase 2 |
|----------|-----------------|
| mAP50 | > 0.70 |
| mAP50-95 | > 0.45 |
| Precision | > 0.75 |
| Recall | > 0.70 |

**6. Valider visuellement**

Lancer `analyze.yml` avec le nouveau modèle sur 2-3 minutes de match,
vérifier que les couleurs de maillots sont bien séparées.

### Durée estimée
- Entraînement 100 epochs sur T490 (CPU) : **2-3h**
- Entraînement sur GPU Vast.ai : **15-20 min**

### Critères de passage à la Phase 3
- [ ] mAP50 > 0.70 sur le set de validation
- [ ] Visuellement : les deux équipes sont bien distinguées
- [ ] Peu de confusions player_team1 ↔ player_team2
- [ ] Le modèle `rugby_v1_best.pt` est sauvegardé

---

## Phase 3 — Détection du ballon

### Objectif
Ajouter la détection du ballon oval rugby au modèle existant.
Le ballon rugby est **ovale** — aucun modèle générique ne le détecte bien.
Il faut l'annoter manuellement.

### Pourquoi c'est plus difficile

| Problème | Impact |
|---------|--------|
| Forme ovale vs ronde | Modèle COCO inefficace |
| Très petit dans l'image | Facile à rater |
| Flou de mouvement quand botté | Invisible |
| Caché derrière les joueurs | Occlusion fréquente |
| En l'air = peu de frames | Peu de données |

### Étapes détaillées

**1. Stratégie d'annotation ballon**

Annoter uniquement les frames où le ballon est **clairement visible** :
- Ballon tenu à la main → très bien visible ✅
- Ballon au sol lors d'une mêlée → visible ✅
- Ballon en l'air, net → annoter ✅
- Ballon en l'air, flou → skip ❌
- Ballon caché → skip ❌

Volume cible : **100-150 frames avec ballon visible**

**2. Dans CVAT — annoter le ballon**
- Utiliser le mode **Rectangle** (pas Track — le ballon bouge trop vite)
- Boîte très serrée autour du ballon
- Label : `ball`

**3. Réentraîner avec les 4 classes**

Même processus que Phase 2 mais avec le dataset augmenté
(joueurs Phase 1 + ballons Phase 3) :
```bash
yolo train \
  model=rugby_v1_best.pt \   ← repartir du modèle Phase 2
  data=match1_with_ball.yaml \
  epochs=50 \                ← moins d'epochs car fine-tuning
  name=rugby_v2
```

### Critères de passage à la Phase 4
- [ ] mAP50 ballon > 0.55 (difficile, c'est normal)
- [ ] Taux de détection ballon > 60% sur les frames où il est visible
- [ ] Pas de régression sur la détection joueurs (mAP50 > 0.70)

---

## Phase 4 — Re-identification des joueurs

### Objectif
Reconnaître un joueur **même après qu'il soit sorti du champ** et y revienne.
Avec ByteTrack (actuel), un joueur qui sort = nouvel ID à la rentrée.
Avec StrongSORT, l'apparence du maillot permet de retrouver le même joueur.

### Outils
- **StrongSORT** ou **BoT-SORT** — remplacement de ByteTrack
- **OSNet** — réseau d'apparence pour la re-identification
- **Fast-ReID** — framework re-ID complet (plus puissant, plus lourd)

### Étapes détaillées

**1. Remplacer ByteTrack par StrongSORT**

Dans le script d'analyse :
```python
# Avant (Phase 1-3)
results = model.track(source=video, tracker="bytetrack.yaml")

# Après (Phase 4)
results = model.track(source=video, tracker="strongsort.yaml")
```

**2. Paramètres StrongSORT à ajuster**

```yaml
# strongsort.yaml
max_dist: 0.2          # distance apparence max pour associer
max_iou_distance: 0.7  # distance IoU max
max_age: 70            # frames avant d'oublier un ID disparu
n_init: 3              # frames pour confirmer un nouveau track
```

**3. Valider la re-identification**

Sur une séquence test :
- Suivre un joueur spécifique (ex: numéro 10)
- Le faire sortir du cadre puis revenir
- Vérifier qu'il garde le même ID

### Impact sur les performances

| Tracker | Précision re-ID | RAM | Temps/frame |
|---------|----------------|-----|-------------|
| ByteTrack | ❌ Perd l'ID | 200MB | +10ms |
| StrongSORT | ✅ 70-80% | 500MB | +80ms |
| Fast-ReID | ✅ 85-90% | 2GB | +200ms |

### Critères de passage à la Phase 5
- [ ] Taux de re-identification > 70% sur séquence test
- [ ] Pas plus de 20% d'IDs dupliqués sur un match complet
- [ ] Temps de traitement < 500ms/frame sur le hardware cible

---

## Phase 5 — Analyse statistique

### Objectif
Exploiter les données de tracking pour produire des statistiques
utiles pour l'analyse tactique rugby.

### Données disponibles à ce stade
```json
{
  "frame": 1250,
  "timestamp": "00:04:10",
  "players": [
    { "id": 7, "team": "team1", "bbox": [120, 80, 160, 220], "conf": 0.94 },
    { "id": 12, "team": "team2", "bbox": [340, 95, 380, 240], "conf": 0.89 }
  ],
  "ball": { "bbox": [225, 180, 245, 200], "conf": 0.72 }
}
```

### Analyses à produire

**Heatmaps de position**
```
→ Zone d'occupation par joueur / équipe
→ Côtés préférés d'attaque
→ Zones de récupération de balle
```

**Distances parcourues**
```
→ Estimation par homographie (pixels → mètres)
→ Distance totale par joueur
→ Sprints détectés (déplacement rapide entre frames)
```

**Temps de possession**
```
→ Qui est le plus proche du ballon = possession probable
→ Ratio possession équipe 1 vs équipe 2
→ Zones de conquête
```

**Phases de jeu**
```
→ Détection automatique : mêlée / touche / jeu courant / jeu au pied
→ Durée moyenne de chaque phase
→ Transitions attaque/défense
```

### Outils
- **Jupyter Lab** — analyse interactive, visualisation
- **OpenCV homographie** — conversion pixels → coordonnées terrain
- **Matplotlib / Seaborn** — heatmaps, graphiques
- **MinIO** — stockage des résultats JSON

### Critères de succès Phase 5
- [ ] Heatmap de position lisible pour un match complet
- [ ] Distance parcourue estimée par joueur (± 15% de précision)
- [ ] Tableau de possession par mi-temps
- [ ] Dashboard visible dans Grafana ou Jupyter

---

## Récapitulatif

| Phase | Durée estimée | Prérequis matériel |
|-------|--------------|-------------------|
| 1 — Annotation | 3-5h de travail | Rien (CVAT) |
| 2 — Entraînement équipes | 2-3h machine | CPU suffit |
| 3 — Ballon | 1h annotation + 1h entraînement | CPU suffit |
| 4 — Re-identification | 1 journée dev | GPU conseillé |
| 5 — Stats | 2-3 jours dev | CPU suffit |

**Investissement total estimé : 2-3 semaines de travail réparti.**
