# Roadmap IA — Détection et analyse rugby

Chaque phase s'appuie sur la précédente.
Ne pas passer à la suivante avant d'avoir validé les critères de réussite.

---

## Vue d'ensemble

```
Phase 1  →  Phase 2  →  Phase 3  →  Phase 4  →  Phase 5  →  Phase 6
Annoter     Entraîner   Ballon      Re-ID       Numéros      Stats
300 frames  équipes     100 frames  StrongSORT  maillots     Heatmaps
```

> **Phase 5 = clé de voûte du produit.**
> Sans elle, les stats sont liées à des IDs arbitraires (ID=3, ID=7).
> Avec elle : "Le n°10 a parcouru 7.2 km — 68% côté droit".
> C'est ce qui rend le rapport utile pour un coach.
> Phase 6 (stats) consomme directement le `players.json` produit par Phase 5.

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
video      : <nom_de_la_video>.mp4
step       : 10
confidence : 0.10
model      : yolov8n.pt
```

> Paramètres validés sur RCO-SC GRAULHET — voir [PREANNOTATION.md](PREANNOTATION.md) pour le détail des réglages.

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

## Phase 5 — Reconnaissance des numéros de maillot

### Objectif
Associer automatiquement chaque ID de tracking au numéro de maillot du joueur.
Sans cette phase, les stats sont liées à des IDs arbitraires (ID=3) et non aux vrais
numéros (n°10). Avec cette phase : heatmap du n°10, distance parcourue par le n°4, etc.

### Pourquoi c'est difficile

| Problème | Impact |
|---------|--------|
| Numéro = ~30×20 pixels dans l'image | Trop petit pour OCR classique |
| Flou de mouvement quand le joueur court | Chiffres illisibles |
| Numéro dans le dos ou de face | Pas toujours visible |
| Joueurs collés ou superposés | Numéro caché |
| Éclairage variable (soleil, ombre) | Contraste faible |

### Solution intermédiaire — Mapping manuel (à faire avant Phase 6)

Avant d'avoir l'OCR automatique, on utilise un fichier de correspondance
créé manuellement une seule fois par match :

**1. Trouver une frame claire** (coup d'envoi, remise en jeu)
où chaque joueur est bien visible avec son numéro lisible.

**2. Créer le fichier `players.json`**
```json
{
  "match": "MARMANDE-NANTES_5fps.mp4",
  "team1": {
    "3":  10,
    "7":  4,
    "12": 15,
    "1":  1
  },
  "team2": {
    "5":  9,
    "8":  1,
    "11": 7,
    "2":  13
  }
}
```
*(clé = ID StrongSORT, valeur = numéro de maillot)*

**3. Appliquer dans les stats Phase 6**
```python
# Au lieu de : "Joueur ID=3 a parcouru 7.2 km"
# On affiche  : "Joueur n°10 a parcouru 7.2 km"
```

### Solution automatique — OCR sur maillots

**Étapes détaillées**

**1. Extraire les crops de joueurs**

Pour chaque frame trackée, extraire l'image de chaque joueur
(bbox StrongSORT → crop 64×128 pixels).

```python
# Pour chaque détection :
x1, y1, x2, y2 = bbox
crop = frame[y1:y2, x1:x2]
# Isoler la zone numéro : milieu du dos (50-80% hauteur, centré)
number_zone = crop[int(h*0.3):int(h*0.7), int(w*0.2):int(w*0.8)]
```

**2. Modèle OCR spécialisé sport**

Deux options :

| Option | Description | Difficulté |
|--------|-------------|-----------|
| **EasyOCR** | OCR générique, gratuit | ⭐⭐ — faux positifs fréquents |
| **PaddleOCR** | OCR précis, supporte petits textes | ⭐⭐⭐ |
| **Modèle custom** | Fine-tuner sur crops de maillots rugby | ⭐⭐⭐⭐ — le plus précis |

Commande EasyOCR (test rapide) :
```python
import easyocr
reader = easyocr.Reader(['en'])
result = reader.readtext(number_zone, allowlist='0123456789')
# → [([[x,y], [x,y]], '10', 0.92)]  ← numéro + confiance
```

**3. Stratégie de vote sur plusieurs frames**

Un seul crop par frame est souvent illisible. On accumule sur 30 frames :
```python
votes = {}  # {player_id: {numéro: nb_votes}}

for frame in frames:
    for player_id, crop in detections:
        number = ocr_read(crop)
        if number and confidence > 0.7:
            votes[player_id][number] = votes[player_id].get(number, 0) + 1

# Numéro final = celui avec le plus de votes
final_mapping = {pid: max(v, key=v.get) for pid, v in votes.items()}
```

**4. Annotation CVAT pour entraîner le modèle custom**

Si EasyOCR/PaddleOCR ne sont pas assez précis :
- Annoter 500 crops de maillots dans CVAT (label = numéro visible)
- Fine-tuner un modèle de classification sur ces crops
- 15 classes (numéros 1 à 15 pour le rugby à XV)

### Intégration avec la Phase 6

Une fois le mapping établi (manuel ou automatique), toutes les stats
de Phase 6 utilisent les vrais numéros :

```
Avant : ID=3  → heatmap anonyme
Après : n°10  → "Ouvreur - 7.2 km parcourus - 68% côté droit"
```

### Critères de succès Phase 5
- [ ] Mapping manuel disponible pour chaque match analysé
- [ ] OCR automatique : précision > 80% sur frames nettes
- [ ] Taux de reconnaissance > 60% sur l'ensemble du match
- [ ] Les stats Phase 6 affichent les vrais numéros

### Durée estimée
| Étape | Durée |
|-------|-------|
| Mapping manuel (par match) | 15-30 min |
| Intégration EasyOCR/PaddleOCR | 1 jour dev |
| Modèle custom si précision insuffisante | 1 semaine |

---

## Phase 5b — Homographie terrain (pixels → mètres)

### Pourquoi c'est indispensable

Les coordonnées issues du tracking YOLO sont en **pixels** dans l'image caméra.
Pour calculer des distances réelles et des heatmaps sur le terrain, il faut les convertir en **mètres** sur le terrain réel.

```
Pixel (320, 450) dans l'image  →  Position (34m, 22m) sur le terrain
```

**Le problème du zoom dynamique :**
Quand la caméra zoome ou se déplace, les mêmes pixels ne correspondent plus aux mêmes mètres.
Une homographie fixe (calculée une seule fois) devient fausse dès que la caméra bouge.

---

### Approche 1 — Homographie fixe (caméra statique)

Calibrer une seule fois en début de match :

```python
import cv2
import numpy as np

# 4 points connus dans l'image (pixels)
pts_image = np.float32([
    [120, 380],   # coin 22m gauche
    [980, 380],   # coin 22m droite
    [120, 180],   # coin mi-temps gauche
    [980, 180],   # coin mi-temps droite
])

# 4 points correspondants sur le terrain (mètres)
pts_terrain = np.float32([
    [0,  22],
    [68, 22],
    [0,  50],
    [68, 50],
])

H, _ = cv2.findHomography(pts_image, pts_terrain)

# Convertir une position joueur pixels → mètres
def pixel_to_meters(px, py, H):
    pt = np.array([[[px, py]]], dtype=np.float32)
    return cv2.perspectiveTransform(pt, H)[0][0]
```

**Avantage :** simple, rapide, pas de recalcul.
**Limite :** inexact dès que la caméra zoom ou pan.

---

### Approche 2 — Homographie dynamique (caméra mobile) ← à développer

Recalculer l'homographie à chaque frame en détectant les lignes du terrain automatiquement.

**Pipeline par frame :**
```
Frame → Détection lignes terrain (Hough / modèle entraîné)
      → Identification intersections (coins 22m, mi-temps, en-but)
      → Calcul homographie frame par frame
      → Conversion positions joueurs pixels → mètres
```

**Détection des lignes avec OpenCV :**
```python
def detect_field_lines(frame):
    gray  = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
    edges = cv2.Canny(gray, 50, 150)
    lines = cv2.HoughLinesP(edges, 1, np.pi/180,
                             threshold=100, minLineLength=100, maxLineGap=10)
    return lines
```

**Identification des intersections :**
Les lignes blanches du terrain forment une grille connue (22m, 50m, en-but, touches).
En trouvant les intersections et en les associant aux coordonnées réelles connues,
on peut recalculer H à chaque frame.

**Stratégie pratique :**
- Calculer H toutes les 10 frames (pas besoin de frame par frame)
- Si les lignes ne sont pas détectables (plan serré, ruck) → utiliser le H de la frame précédente
- Seuil de confiance : si moins de 4 points détectés → fallback H précédent

---

### Approche 3 — Modèle entraîné sur lignes terrain (Phase avancée)

Si l'approche Hough n'est pas assez robuste (gazon abîmé, lignes peu visibles) :
- Entraîner un modèle de segmentation sur les lignes de terrain rugby
- Plus robuste aux conditions de terrain difficiles
- Nécessite ~200 frames annotées avec les lignes

---

### Précision attendue

| Approche | Précision position | Complexité |
|----------|-------------------|------------|
| Homographie fixe | ± 2-3m | Facile |
| Homographie dynamique (Hough) | ± 0.5-1m | Moyenne |
| Modèle segmentation | ± 0.2-0.5m | Difficile |

> Pour les heatmaps et distances Phase 6 : ± 1m est largement suffisant.
> Pour de la tactique fine (position exacte à la touche) : viser ± 0.5m.

---

### Intégration dans le JSON de tracking

Une fois l'homographie calculée, les coordonnées terrain sont ajoutées au JSON :

```json
{
  "frame": 1250,
  "players": [
    {
      "id": 7, "number": 10,
      "bbox_px": [120, 80, 160, 220],
      "position_m": { "x": 34.2, "y": 22.7 }
    }
  ]
}
```

---

### Critères de succès Phase 5b
- [ ] Homographie fixe calibrée sur chaque vidéo (points de référence définis)
- [ ] Conversion pixels → mètres fonctionnelle pour Phase 6
- [ ] Homographie dynamique (Hough) opérationnelle sur caméra mobile
- [ ] Précision ± 1m validée sur terrain 105×68m

---

## Phase 6 — Analyse statistique

### Objectif
Exploiter les données de tracking pour produire des statistiques
utiles pour l'analyse tactique rugby.
Les joueurs sont identifiés par leur vrai numéro grâce à la Phase 5.

### Données disponibles à ce stade
```json
{
  "frame": 1250,
  "timestamp": "00:04:10",
  "players": [
    { "id": 7, "number": 10, "team": "team1", "bbox": [120, 80, 160, 220], "conf": 0.94 },
    { "id": 12, "number": 4, "team": "team2", "bbox": [340, 95, 380, 240], "conf": 0.89 }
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

### Critères de succès Phase 6
- [ ] Heatmap de position lisible pour un match complet
- [ ] Distance parcourue estimée par joueur (± 15% de précision)
- [ ] Tableau de possession par mi-temps
- [ ] Dashboard visible dans Grafana ou Jupyter
- [ ] Les stats affichent les vrais numéros de maillot (intégration Phase 5)

---

## Récapitulatif

| Phase | Durée estimée | Prérequis matériel |
|-------|--------------|-------------------|
| 1 — Annotation | 3-5h de travail | Rien (CVAT) |
| 2 — Entraînement équipes | 2-3h machine | CPU suffit |
| 3 — Ballon | 1h annotation + 1h entraînement | CPU suffit |
| 4 — Re-identification | 1 journée dev | GPU conseillé |
| 5 — Numéros de maillot | 15 min (manuel) ou 1 semaine (auto) | CPU suffit |
| 5b — Homographie terrain | 1 jour (fixe) ou 3 jours (dynamique) | CPU suffit |
| 6 — Stats et analyse | 2-3 jours dev | CPU suffit |

**Investissement total estimé : 4-5 semaines de travail réparti.**
