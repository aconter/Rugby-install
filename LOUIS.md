# Guide Rugby IA — Pour Louis

Bienvenue sur le projet. Ce guide explique tout ce que tu dois savoir pour contribuer,
de l'annotation des vidéos jusqu'aux statistiques finales.

---

## C'est quoi le projet ?

On entraîne une IA pour analyser des matchs de rugby :
- Détecter automatiquement les joueurs des deux équipes
- Détecter le ballon
- Suivre chaque joueur sur toute la durée du match
- Produire des stats : heatmaps, distances, possession

---

## Accès aux outils

| Outil | URL | À quoi ça sert |
|-------|-----|----------------|
| **CVAT** | `http://<IP>:8080` | Annoter les vidéos |
| **Grafana** | `http://<IP>:3000` | Surveiller la machine |
| **GitHub Actions** | github.com/aconter/Rugby-install/actions | Lancer les workflows |

> Demande l'IP du serveur + les mots de passe à Antoine.

---

## Les 5 phases du projet

```
Phase 1 → Phase 2 → Phase 3 → Phase 4 → Phase 5
Annoter   Entraîner  Ballon    Re-ID     Stats
300 imgs  équipes    100 imgs  IDs fix   Heatmaps
```

Ne pas passer à la phase suivante avant d'avoir validé la précédente.

---

## Phase 1 — Annotation (ON EST LÀ)

**Objectif :** apprendre à l'IA à reconnaître les deux équipes.

### Étape 1 — Pré-annoter automatiquement

GitHub Actions → **Pré-annoter une vidéo** → remplir :
```
video      : MARMANDE-NANTES_5fps.mp4
step       : 10
confidence : 0.35
model      : yolov8n.pt
```
→ Génère un fichier JSON avec des boîtes détectées automatiquement.

### Étape 2 — Importer dans CVAT

```
Task → Actions → Upload annotations → COCO 1.0 → sélectionner le .json
```

### Étape 3 — Corriger les annotations dans CVAT

Ouvre le Job dans CVAT. Tu vas voir des boîtes vertes sur les joueurs.
Tu dois juste corriger les labels :

| Ce que tu vois | Ce que tu fais |
|----------------|---------------|
| Joueur équipe domicile (blanc) | Laisser `player_team1` |
| Joueur équipe adverse (rouge) | Changer en `player_team2` |
| Arbitre (noir) | Changer en `referee` |
| Spectateur, panneau pub | Supprimer la boîte |
| Joueur manqué par l'IA | Dessiner une boîte manuellement |

### Raccourcis CVAT essentiels

| Touche | Action |
|--------|--------|
| `F` | Frame suivante |
| `D` | Frame précédente |
| `N` | Dessiner une nouvelle boîte |
| `Del` | Supprimer la boîte sélectionnée |
| `Ctrl+S` | Sauvegarder |

### Règles importantes

- Annoter **tous** les joueurs visibles — pas seulement certains
- Boîte serrée autour du corps (pas trop large)
- Joueur flou mais équipe identifiable → annoter quand même
- Joueur flou, équipe impossible à identifier → ignorer la frame
- Éviter les frames de mêlée serrée (trop de joueurs collés)
- Privilégier les phases de jeu ouvert

### Objectif

**300 frames annotées** avec `player_team1` ET `player_team2` présents.

---

## Phase 2 — Entraînement détection des équipes

**Objectif :** entraîner YOLOv8 sur le dataset annoté.

### Étape 1 — Exporter depuis CVAT

```
Task → Actions → Export task dataset
Format : YOLO 1.1
❌ Save images (décocher — trop lourd)
→ Télécharger le .zip
```

### Étape 2 — Lancer l'entraînement

GitHub Actions → **Train** (workflow à créer) :
```
dataset : match1
epochs  : 100
model   : yolov8n.pt
```

Durée : **2-3h sur CPU** (lancer la nuit).

### Critères pour passer à la Phase 3

- mAP50 > 0.70
- Les deux équipes sont bien distinguées visuellement
- Modèle `rugby_v1_best.pt` sauvegardé

---

## Phase 3 — Détection du ballon

**Objectif :** ajouter la détection du ballon oval.

Le ballon rugby est oval — aucun modèle générique ne le détecte bien.
Il faut l'annoter manuellement sur 100-150 frames.

### Règles annotation ballon

| Situation | Action |
|-----------|--------|
| Ballon tenu à la main | Annoter ✅ |
| Ballon au sol visible | Annoter ✅ |
| Ballon en l'air, net | Annoter ✅ |
| Ballon flou ou caché | Ignorer ❌ |

- Label : `ball`
- Mode Rectangle (pas Track)
- Boîte très serrée autour du ballon

### Critères pour passer à la Phase 4

- mAP50 ballon > 0.55
- Pas de régression sur la détection joueurs

---

## Phase 4 — Re-identification des joueurs

**Objectif :** qu'un joueur garde le même ID même s'il sort du champ.

Sans cette phase : un joueur qui sort du cadre = nouvel ID à la rentrée.
Avec cette phase : le maillot permet de retrouver le même joueur.

⚠️ **Nécessite un GPU** — on utilisera Vast.ai pour cette phase.

### Critères pour passer à la Phase 5

- Taux de re-identification > 70%
- Pas plus de 20% d'IDs dupliqués sur un match

---

## Phase 5 — Statistiques

**Objectif :** produire des stats utiles pour l'analyse tactique.

- Heatmaps de position par joueur / équipe
- Distance parcourue par joueur
- Temps de possession équipe 1 vs équipe 2
- Détection des phases de jeu (mêlée, touche, jeu courant)

---

## GitHub Actions — Les workflows disponibles

| Workflow | À quoi ça sert | Quand l'utiliser |
|----------|---------------|-----------------|
| **Pré-annoter une vidéo** | Détecte joueurs automatiquement | Avant chaque session CVAT |
| **Provision Machine** | Installe/met à jour le serveur | Première install ou maj |
| **Auto-déploiement** | Se déclenche à chaque push git | Automatique |
| **Backup CVAT** | Sauvegarde les annotations | Régulièrement |

---

## Résumé — Par où commencer

1. Demande l'accès au repo GitHub à Antoine
2. Ouvre CVAT sur `http://<IP>:8080`
3. Ouvre le Job existant (Job #4)
4. Active "Only annotated frames" pour ne voir que les frames à corriger
5. Corrige les labels (team1 → team2, arbitres, faux positifs)
6. `Ctrl+S` régulièrement pour sauvegarder
7. Objectif : **300 frames** au total avec Antoine

**Questions ?** → Antoine
