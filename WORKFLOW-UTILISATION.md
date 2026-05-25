# Workflow d'utilisation — Projet finalisé

> Ce document décrit le projet **tel qu'il fonctionnera une fois terminé**.
> De la réception d'une vidéo de match jusqu'aux résultats d'analyse, étape par étape.

---

## Vue d'ensemble

```
Vidéo reçue
    │  ~30 sec
    ▼
Upload sur le VPS
    │  ~2 min
    ▼
Détection + Tracking (YOLO + DeepSORT)
    │  ~15–20 min
    ▼
JSON de tracking généré
    │  ~5 min
    ▼
Feature Engineering + Analyse ML
    │  ~3 min
    ▼
JSON enrichi + métriques Prometheus
    │  instantané
    ▼
Dashboard Grafana mis à jour
    │
    ▼
Résultats consultables dans le navigateur
```

**Temps total bout en bout : ~25–30 minutes pour un match de 80 min**

---

## Étape 1 — Réception et upload de la vidéo

**Durée : ~30 secondes à quelques minutes selon la connexion**

Tu reçois la vidéo du match (fichier `.mp4`, typiquement 2–8 Go pour un match complet).

```bash
# Commande à lancer depuis ton PC
scp match_toulouse_racing_2024.mp4 antoine@VPS_IP:~/rugby-videos/
```

Le dossier `~/rugby-videos/` est monté dans CVAT via le volume `cvat_share` — la vidéo est immédiatement accessible dans l'interface.

**Temps selon le débit :**
| Taille vidéo | Débit 100 Mbit/s | Débit 1 Gbit/s |
|---|---|---|
| 2 Go | ~3 min | ~20 sec |
| 5 Go | ~7 min | ~50 sec |
| 8 Go | ~11 min | ~1 min 20 |

---

## Étape 2 — Lancement du pipeline de traitement

**Durée : ~15–20 minutes**

Une seule commande à lancer sur le VPS :

```bash
python3 ~/rugby-ai/scripts/process_match.py \
  --input ~/rugby-videos/match_toulouse_racing_2024.mp4 \
  --output ~/rugby-ai/results/ \
  --match-id toulouse_racing_2024
```

Ce script enchaîne automatiquement toutes les étapes :

### 2a. Extraction des frames

```
⏳ Extraction des frames...
   Durée vidéo    : 80 min 12 sec
   FPS traitement : 25 fps → 120 300 frames
   Résolution     : 1920x1080
   Temps          : ~2 min
✅ 120 300 frames extraites
```

### 2b. Détection YOLO

```
⏳ Détection des joueurs (YOLO)...
   Modèle         : yolov8m_rugby.pt
   Batch size     : 32 frames
   GPU            : non (CPU VPS) → traitement ~8 frames/sec
   Temps estimé   : ~15 min pour 120 000 frames
   [████████████░░░░░░░░] 62% — frame 74 500 / 120 300
✅ Détection terminée — 2 187 440 bounding boxes
```

> ⚠️ Sur CPU le traitement prend ~15 min. Avec un GPU ce serait ~1 min.
> Pour les matchs en temps quasi-réel, louer 1h de GPU sur RunPod (~0.30€).

### 2c. Tracking DeepSORT

```
⏳ Tracking des identités (DeepSORT)...
   IDs uniques détectés   : 32 (joueurs + arbitres)
   IDs stables attendus   : 30
   Temps                  : ~3 min
✅ Tracking terminé — 30 IDs stables sur 80 min
   Pertes d'ID            : 18 événements (sorties de champ)
```

### 2d. Génération du JSON de tracking

```
⏳ Export JSON...
   Fichier : results/toulouse_racing_2024_tracking.json
   Taille  : ~180 Mo
   Temps   : ~30 sec
✅ JSON généré
```

---

## Étape 3 — Feature Engineering et analyse

**Durée : ~3–5 minutes**

Le script continue automatiquement :

### 3a. Calibration et conversion pixels → mètres

```
⏳ Calibration du terrain...
   Détection des lignes blanches (homographie)
   Terrain : 100m x 70m
   Précision estimée : ±0.3m
✅ Calibration OK
```

### 3b. Calcul des features physiques

```
⏳ Feature engineering...
   Calcul vitesses réelles (km/h)         ✅
   Calcul accélérations                   ✅
   Interpolation frames manquantes        ✅  (312 frames interpolées)
   Suppression détections aberrantes      ✅  (47 supprimées, conf < 0.5)
   Temps : ~1 min
✅ Features calculées
```

### 3c. Classification des phases de jeu

```
⏳ Classification des phases...
   Modèle : phase_classifier_v2.pkl (Random Forest)
   120 300 frames classifiées
   Temps : ~30 sec

   Résultats :
   - Jeu ouvert    : 38 min (47.5%)
   - Ruck          : 19 min (23.8%)
   - Mêlée         : 9 min  (11.3%)
   - Touche        : 6 min  ( 7.5%)
   - Temps mort    : 8 min  (10.0%)
✅ Classification terminée
```

### 3d. Détection des événements

```
⏳ Détection des événements...
   Passes détectées    : 247
   Plaquages détectés  : 134
   Rucks formés        : 89
   Coups de pied       : 23
   Temps : ~30 sec
✅ Timeline du match générée
```

### 3e. Génération du JSON enrichi et export Prometheus

```
⏳ Export final...
   JSON enrichi   : results/toulouse_racing_2024_enriched.json  (210 Mo)
   Métriques CSV  : results/toulouse_racing_2024_metrics.csv    (2.4 Mo)
   Push Prometheus: métriques envoyées au pushgateway            ✅
   Temps : ~20 sec
✅ Pipeline terminé en 23 min 14 sec
```

---

## Étape 4 — Consultation des résultats dans Grafana

**Durée : instantané — disponible dès la fin du pipeline**

Ouvrir dans le navigateur : `http://VPS_IP:8080/grafana`

### Panel 1 — Résumé du match

```
Match : Toulouse vs Racing 92
Date  : 15 décembre 2024
Durée : 80 min 12 sec
Joueurs trackés : 30 / 30 ✅
```

### Panel 2 — Stats physiques par joueur

| Joueur | Équipe | Distance | Vitesse max | Sprints | Temps haute intensité |
|---|---|---|---|---|---|
| #3 — Dupont | A | 8.4 km | 34.2 km/h | 22 | 18 min |
| #7 — Martin | B | 7.1 km | 29.8 km/h | 14 | 12 min |
| … | … | … | … | … | … |

### Panel 3 — Heatmaps

Carte de chaleur de présence sur le terrain pour chaque joueur, consultable individuellement via un sélecteur dans Grafana.

### Panel 4 — Timeline du match

```
Timeline des événements
────────────────────────────────────────────────────
00:00  Coup d'envoi
01:32  Ruck (zone défensive A, 35m)
02:10  Passe — Dupont (#3) → Ntamack (#10)
02:13  Sprint Ntamack — 31.4 km/h
02:15  Plaquage (Joueur B #12)
04:20  Mêlée (centre terrain)
...
```

### Panel 5 — Répartition des phases

Camembert interactif : jeu ouvert / ruck / mêlée / touche / temps mort

### Panel 6 — Analyse de la fatigue

Courbe de vitesse moyenne par joueur sur 80 minutes — détection visuelle des baisses de performance en 2ème mi-temps.

### Panel 7 — Patterns tactiques

Visualisation des clusters de séquences : les 5 schémas d'attaque les plus utilisés par chaque équipe, avec fréquence et taux de succès.

---

## Récapitulatif des temps

| Étape | Action | Temps |
|---|---|---|
| Upload | Copier la vidéo sur le VPS | 30 sec – 10 min |
| Extraction | Découper en frames | ~2 min |
| YOLO | Détecter les joueurs | ~15 min (CPU) / ~1 min (GPU) |
| DeepSORT | Tracker les IDs | ~3 min |
| Feature Engineering | Calculs physiques + nettoyage | ~1 min |
| Classification | Phases de jeu + événements | ~1 min |
| Export | JSON enrichi + Prometheus | ~20 sec |
| **Total** | **Un match complet de 80 min** | **~25 min (CPU) / ~10 min (GPU)** |

---

## Commandes utiles une fois le projet terminé

```bash
# Traiter un match complet
python3 ~/rugby-ai/scripts/process_match.py --input match.mp4 --match-id nom_match

# Voir l'avancement en temps réel
tail -f ~/rugby-ai/logs/process_match.log

# Lister les matchs déjà traités
ls ~/rugby-ai/results/

# Ouvrir Grafana
open http://VPS_IP:8080/grafana

# Vérifier que tous les services tournent
systemctl --user status prometheus node-exporter podman-exporter
podman ps
```

---

## Ce que le staff sportif voit

Une fois le pipeline lancé, **aucune compétence technique n'est nécessaire** pour consulter les résultats. Tout est dans Grafana, accessible depuis n'importe quel navigateur sur le réseau local :

- Les heatmaps de chaque joueur en un clic
- Les stats physiques triables par distance / vitesse / sprints
- La timeline complète du match avec tous les événements
- La comparaison de fatigue entre la 1ère et la 2ème mi-temps
- Les schémas tactiques récurrents de l'équipe adverse

Le seul prérequis : avoir la vidéo du match et lancer la commande `process_match.py`.
