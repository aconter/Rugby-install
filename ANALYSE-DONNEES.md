# Analyse des données joueurs

Du JSON de tracking au dashboard d'analyse tactique.

---

## Contexte

Une fois les vidéos annotées et le modèle de détection entraîné, chaque match produit un fichier JSON contenant la position et l'identité de chaque joueur à chaque frame. C'est ce fichier qui constitue la matière première de toute l'analyse IA du projet.

L'objectif final est de passer d'une vidéo brute à un ensemble d'indicateurs tactiques et physiques exploitables par un staff sportif, sans intervention manuelle après la phase d'annotation initiale.

---

## Format du JSON de tracking

Chaque frame produit une entrée. Le fichier complet d'un match à 25 fps sur 80 minutes représente environ **120 000 frames**.

```json
{
  "frame": 142,
  "timestamp_sec": 5.68,
  "phase": "jeu_ouvert",
  "joueurs": [
    {
      "id": 3,
      "equipe": "A",
      "poste": "ailier",
      "x": 245,
      "y": 312,
      "width": 40,
      "height": 90,
      "vitesse_px_frame": 4.2,
      "direction_deg": 47.3,
      "confiance": 0.94
    },
    {
      "id": 7,
      "equipe": "B",
      "poste": "pilier",
      "x": 189,
      "y": 298,
      "width": 38,
      "height": 88,
      "vitesse_px_frame": 2.1,
      "direction_deg": 210.0,
      "confiance": 0.88
    }
  ],
  "ballon": {
    "x": 220, "y": 305,
    "visible": true,
    "porteur_id": 3
  }
}
```

### Description des champs

| Champ | Description |
|---|---|
| `id` | Identifiant stable du joueur sur toute la vidéo (DeepSORT) |
| `x, y` | Centre de la bounding box en pixels |
| `width, height` | Dimensions de la bounding box |
| `vitesse_px_frame` | Déplacement en pixels entre deux frames consécutives |
| `direction_deg` | Angle de déplacement en degrés (0° = droite, 90° = haut) |
| `confiance` | Score de confiance de la détection YOLO (0 à 1) |
| `phase` | Phase de jeu détectée automatiquement par le classificateur |
| `porteur_id` | ID du joueur portant le ballon (`null` si ballon non porté) |

---

## Pipeline de traitement du JSON

```
JSON brut (120 000 frames)
         │
         ▼
1. Nettoyage (Pandas)
   - Supprimer les détections avec confiance < 0.5
   - Interpoler les frames manquantes pour les IDs stables
   - Convertir coordonnées pixels → mètres (calibration terrain)
         │
         ▼
2. Feature Engineering
   - Calculer vitesse réelle (px/frame → km/h via calibration)
   - Calculer accélération (dérivée de la vitesse)
   - Calculer distances inter-joueurs
   - Extraire position relative au terrain (22m, en-but, etc.)
         │
         ▼
3. Analyse (ML + Stats)
   - Stats individuelles par joueur
   - Classification des phases de jeu
   - Clustering des patterns tactiques
   - Détection des événements (passes, plaquages, rucks)
         │
         ▼
4. Export
   - JSON enrichi par match
   - CSV pour visualisation Grafana
   - Rapports PDF par joueur / par match
```

---

## Analyses réalisables

### 1. Statistiques physiques individuelles

C'est le premier niveau d'analyse — directement calculable depuis les positions brutes avec Pandas.

**Distance et effort**
- Distance totale parcourue par match et par mi-temps
- Distance parcourue à haute intensité (> 18 km/h) — indicateur de condition physique
- Nombre de sprints (accélération > seuil sur courte durée)
- Temps de récupération entre deux efforts intenses

**Vitesse**
- Vitesse maximale atteinte
- Vitesse moyenne pendant les phases de jeu actives
- Profil vitesse/temps sous forme de courbe sur 80 minutes (détection de la fatigue)

**Zones d'activité**
- Heatmap de présence sur le terrain — zone de 1m² où le joueur passe le plus de temps
- Pourcentage de temps dans chaque tiers du terrain (défensif / milieu / attaque)
- Largeur de jeu couverte (dispersion horizontale)

```python
# Exemple — calcul de la distance totale parcourue par un joueur
import pandas as pd, numpy as np

df = pd.read_json("match.json")
joueur = df[df["id"] == 3].copy()

# Conversion pixels → mètres (calibration terrain 100m x 70m)
joueur["x_m"] = joueur["x"] * (100 / largeur_terrain_px)
joueur["y_m"] = joueur["y"] * (70  / hauteur_terrain_px)

# Distance frame par frame
joueur["dx"] = joueur["x_m"].diff()
joueur["dy"] = joueur["y_m"].diff()
joueur["dist_frame"] = np.sqrt(joueur["dx"]**2 + joueur["dy"]**2)

distance_totale_km = joueur["dist_frame"].sum() / 1000
print(f"Distance totale : {distance_totale_km:.2f} km")
```

---

### 2. Analyse collective et formation

**Disposition des joueurs**
- Calculer le centre de gravité de chaque équipe (barycentre des 15 joueurs)
- Mesurer la compacité défensive (écart-type des positions)
- Détecter la ligne défensive (alignement des joueurs sur l'axe y)
- Identifier le moment où l'équipe est en sous-nombre dans une zone

**Espacement et structure**
- Distance moyenne entre joueurs d'une même équipe
- Largeur et profondeur de la formation
- Identification du positionnement des lignes (avants / demis / trois-quarts)

**Rapport de force spatial**
- Zones où une équipe est supérieure en nombre (2 attaquants contre 1 défenseur)
- Détection des situations de débordement potentiel

---

### 3. Classification automatique des phases de jeu

Objectif : détecter automatiquement dans quel type de phase se trouve le match à chaque frame.

**Classes à détecter**

| Phase | Critères principaux |
|---|---|
| `mêlée` | 8 joueurs des deux équipes regroupés, ballon au sol au centre |
| `touche` | Joueurs alignés sur le côté, ballon projeté en hauteur |
| `ruck` | Joueurs superposés sur une zone < 2m², contestation du ballon |
| `jeu_ouvert` | Joueurs dispersés, ballon en mouvement rapide |
| `coup_de_pied` | Porteur isolé, trajectoire balistique du ballon |
| `temps_mort` | Peu ou pas de mouvement, joueurs statiques |

**Approche ML**

- Extraire des features par frame : nombre de joueurs dans chaque zone, vitesse moyenne, compacité, position du ballon
- Entraîner un classificateur (Random Forest ou réseau LSTM) sur des frames labelisées manuellement
- Valider sur un match test → objectif > 85% de précision

```python
# Features par frame pour la classification des phases
features = {
    "nb_joueurs_zone_centrale": ...,   # nombre de joueurs dans un rayon de 5m
    "vitesse_moyenne_equipe_A": ...,   # vitesse moyenne de l'équipe A
    "compacite": ...,                  # écart-type des positions
    "ballon_visible": ...,             # booléen
    "dist_ballon_barycentre": ...,     # distance ballon / centre équipe
}
```

---

### 4. Détection d'événements

En plus de la classification globale de phase, on peut détecter des **événements ponctuels** :

- **Passe** — changement soudain du porteur_id entre deux frames proches
- **Plaquage** — vitesse du porteur chute brutalement à 0, joueur adverse à < 1m
- **Ruck formé** — 3+ joueurs regroupés sur < 2m² autour du ballon
- **Déplacement de ligne** — toute la ligne défensive avance ou recule simultanément
- **Débordement** — porteur dépasse la dernière ligne défensive

Ces événements permettent de construire une **timeline du match** :

```
00:00 — Coup d'envoi
01:32 — Ruck (zone 35m équipe A)
02:10 — Passe — Joueur 7 → Joueur 3
02:11 — Sprint joueur 3 (32 km/h)
02:14 — Plaquage (joueur 11 adverse)
...
```

---

### 5. Patterns tactiques (clustering)

C'est la partie la plus avancée — elle nécessite d'avoir d'abord les étapes 1 à 4 fonctionnelles.

**Objectif** : regrouper automatiquement les séquences de jeu similaires pour identifier les schémas récurrents d'une équipe.

**Méthode**

1. Représenter chaque séquence de jeu (ex : 10 frames après un ruck) comme un vecteur de features (positions relatives, vitesses, formation)
2. Appliquer K-Means ou DBSCAN pour regrouper les séquences similaires
3. Visualiser les clusters : chaque cluster = un schéma de jeu récurrent

**Ce qu'on peut trouver**
- L'équipe A lance systématiquement un débordement à gauche après un ruck à 30m
- L'équipe B place toujours un rideau défensif à 10m de son en-but
- Tel joueur reçoit toujours le ballon dans la même zone en phase d'attaque

---

### 6. Analyse de la fatigue

En suivant l'évolution de la vitesse moyenne d'un joueur au fil du match :

```
Vitesse moyenne
     │
  18 ┤ ████████████████░░░░░░░░░░░░░░░░░░░░░░
  14 ┤                  ████████████████░░░░░
  10 ┤                                  ████
     └────────────────────────────────────→ temps
     0       20min      40min      60min  80min
```

- Détecter le moment où un joueur commence à perdre de la vitesse (fatigue)
- Comparer les profils de fatigue entre joueurs et entre matchs
- Prédire les remplacements optimaux

---

## Choses à faire — par étape

### Étape 1 — Préparation des données *(Mois 3–4)*

- [ ] Importer les vidéos de match dans CVAT
- [ ] Définir les classes d'annotation : `joueur_A`, `joueur_B`, `arbitre`, `ballon`
- [ ] Annoter manuellement 500 frames avec bounding boxes + IDs
- [ ] Utiliser l'auto-tracking CVAT pour propager sur 500 frames supplémentaires
- [ ] Corriger les erreurs de l'auto-tracking (sorties de champ, croisements)
- [ ] Exporter en format YOLO depuis CVAT
- [ ] Vérifier la qualité des annotations (au moins 1000 frames par classe)

### Étape 2 — Entraînement du modèle de détection *(Mois 6–7)*

- [ ] Configurer l'environnement d'entraînement sur Google Colab ou RunPod
- [ ] Choisir la variante YOLO adaptée : YOLOv8n (léger) ou YOLOv8m (précis)
- [ ] Lancer un premier entraînement sur les données annotées
- [ ] Évaluer les métriques : mAP@50 > 0.80 comme objectif minimum
- [ ] Augmenter les données si nécessaire (flip horizontal, variation de luminosité)
- [ ] Exporter le modèle `.pt` sur le VPS

### Étape 3 — Tracking et stabilité des IDs *(Mois 8–9)*

- [ ] Intégrer DeepSORT avec le modèle YOLO entraîné
- [ ] Tester sur une séquence courte (2 min) et vérifier la stabilité des IDs
- [ ] Gérer les sorties de champ : mémoriser le dernier ID connu pendant N frames
- [ ] Gérer les croisements : tuning des paramètres `max_age` et `min_hits` de DeepSORT
- [ ] Mesurer le taux de perte d'ID (objectif < 20% sur un match complet)
- [ ] Produire le premier JSON de tracking complet sur un match entier

### Étape 4 — Feature Engineering et nettoyage *(Mois 9–10)*

- [ ] Calibrer la transformation pixels → mètres sur une image du terrain
- [ ] Calculer vitesse réelle (km/h) et accélération pour chaque joueur
- [ ] Interpoler les frames manquantes (joueurs momentanément perdus)
- [ ] Supprimer les détections aberrantes (confiance < 0.5, vitesse > 40 km/h)
- [ ] Structurer le JSON enrichi avec les champs `vitesse_kmh`, `acceleration`, `zone_terrain`

### Étape 5 — Analyses et ML *(Mois 10–11)*

- [ ] Implémenter les heatmaps par joueur (Seaborn / Matplotlib)
- [ ] Calculer les stats physiques individuelles (distance, vitesse max, sprints)
- [ ] Labelliser manuellement ~200 séquences de phases de jeu pour l'entraînement
- [ ] Entraîner le classificateur de phases (Random Forest en premier, LSTM ensuite)
- [ ] Implémenter la détection d'événements (passes, plaquages, rucks)
- [ ] Tester le clustering K-Means sur les séquences d'attaque

### Étape 6 — Dashboard et pipeline complet *(Mois 12)*

- [ ] Créer un script `process_match.py` qui prend une vidéo en entrée et produit le JSON enrichi
- [ ] Connecter les métriques à Prometheus (via un exporter custom)
- [ ] Créer les panels Grafana : heatmaps, timeline, stats physiques, phases de jeu
- [ ] Tester le pipeline bout-en-bout sur 3 matchs complets
- [ ] Documenter l'utilisation pour le staff sportif

---

## Lien avec le stage en Inde

Le stage arrive au meilleur moment du projet : juste après la phase d'annotation et avant l'entraînement du modèle. Les données seront prêtes à être exploitées.

| Semaines | Matière | Application directe sur le projet |
|---|---|---|
| Sem. 1–2 | Python, NumPy, Pandas | Nettoyage du JSON, calcul des features physiques |
| Sem. 3 | Statistiques, probabilités | Stats descriptives par joueur, évaluation des modèles (mAP, F1) |
| Sem. 5–6 | Machine Learning supervisé | Classificateur de phases de jeu (Random Forest) |
| Sem. 7 | Clustering, Feature Engineering | K-Means sur séquences tactiques, engineering des features positionnelles |
| Sem. 8 | Deep Learning, TensorFlow/Keras | LSTM pour la classification temporelle, amélioration du détecteur |
| Sem. 10 | Time Series, Forecasting | Analyse de la fatigue, trajectoires dans le temps |
| Sem. 11 | Big Data, Dashboard | Pipeline complet, connexion Grafana |

---

## Infrastructure

### Entraînement (GPU externe)

Le VPS actuel est CPU-only — l'entraînement YOLO/DeepSORT se fait sur des services cloud :

| Service | Coût | Usage |
|---|---|---|
| Google Colab / Kaggle | Gratuit | Prototypage, tests rapides |
| RunPod / Vast.ai | ~0.30 €/h | Entraînement final |

Budget estimé sur 1 an : **20–50 €**

### Inférence et visualisation (VPS existant)

Une fois entraîné, le modèle tourne sur le VPS dans un container Podman :

```
Vidéo → Podman (YOLO + DeepSORT) → JSON positions → Grafana dashboard
```

Aucun changement d'infrastructure nécessaire avant la phase d'inférence.

---

## Planning

| Période | Travaux |
|---|---|
| Mois 1–2 | Infrastructure VPS, CVAT, Monitoring ✅ |
| Mois 3–4 | Import vidéos, annotation ~1000 frames dans CVAT |
| Mois 5 | Stage Inde — Python, ML, Deep Learning sur données réelles |
| Mois 6–7 | Entraînement YOLO, modèle de détection fonctionnel |
| Mois 8–9 | Intégration DeepSORT, IDs stables, premier JSON complet |
| Mois 10–11 | Feature engineering, classification des phases, clustering tactique |
| Mois 12 | Pipeline complet + dashboard Grafana avec stats en temps réel |
