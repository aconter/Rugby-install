# Guide Rugby IA — Pour Louis

Bienvenue sur le projet. Ce guide explique tout ce que tu dois savoir pour contribuer,
de l'annotation des vidéos jusqu'aux statistiques finales.
Lis-le une fois en entier avant de commencer.

---

## C'est quoi le projet ?

On entraîne une IA pour analyser des matchs de rugby automatiquement :

```
Vidéo du match
      ↓
IA détecte les joueurs (équipe 1, équipe 2, arbitres) + le ballon
      ↓
IA suit chaque joueur sur toute la durée du match (tracking)
      ↓
Stats : heatmaps, distances parcourues, possession, phases de jeu
```

**Pourquoi ça n'existe pas déjà ?** Les modèles génériques (YOLO entraîné sur
Internet) détectent des "personnes" mais ne savent pas distinguer les deux équipes.
On doit entraîner notre propre modèle sur nos vidéos de rugby.

---

## Vue d'ensemble des 6 phases

```
Phase 1 → Phase 2 → Phase 3 → Phase 4 → Phase 5  → Phase 6
Annoter   Entraîner  Ballon    Re-ID     Numéros    Stats
300 imgs  équipes    100 imgs  IDs fix   maillots   Heatmaps
```

**Règle absolue : ne pas passer à la phase suivante avant d'avoir validé la précédente.**
Chaque phase dépend de la qualité de la précédente.

---

## Accès aux outils

Demande à Antoine :
- L'IP du serveur
- Le mot de passe CVAT
- L'accès au repo GitHub

| Outil | URL | À quoi ça sert |
|-------|-----|----------------|
| **CVAT** | `http://<IP>:8080` | Annoter les vidéos manuellement |
| **Grafana** | `http://<IP>:8080/grafana` | Surveiller l'état de la machine |
| **GitHub Actions** | github.com/aconter/Rugby-install/actions | Lancer les traitements automatiques |

---

## Phase 1 — Annotation des équipes ← ON EST LÀ

### Objectif
Créer un dataset d'entraînement : 300 frames où chaque joueur visible
est annoté avec son équipe. C'est ce dataset qui va "apprendre" à l'IA.

**Sans bonnes annotations → mauvais modèle. C'est la phase la plus importante.**

---

### Étape 1 — Pré-annotation automatique (déjà fait par Antoine)

On utilise un modèle YOLOv8 générique pour pré-remplir les boîtes automatiquement.
Ça évite de dessiner chaque boîte à la main — on ne fait que corriger.

GitHub Actions → **Pré-annoter une vidéo** :
```
video      : <nom_de_la_video>.mp4
step       : 10          ← 1 frame sur 10 sera annotée
confidence : 0.10        ← seuil de détection (validé)
model      : yolov8n.pt  ← modèle générique
```

→ Produit un fichier `<video>_5fps_cvat.json` sur le serveur.

---

### Étape 2 — Importer dans CVAT

```
1. Aller sur http://<IP>:8080
2. Aller dans Tasks → ouvrir le task de la vidéo
3. Cliquer sur Actions (⋮) → Import annotations
4. Format : COCO 1.0
5. Sélectionner le fichier _cvat.json téléchargé depuis le serveur
```

Les boîtes apparaissent automatiquement sur toutes les frames détectées.
Toutes les boîtes sont en `player_team1` par défaut — c'est normal, c'est à corriger.

---

### Étape 3 — Corriger les annotations dans CVAT

**Ouvre le Job** en cliquant dessus (il n'y en a qu'un par task).

#### Navigation dans les frames

Active d'abord le filtre pour ne voir que les frames annotées :
→ En bas de l'éditeur, cherche l'icône filtre → **"Show only annotated frames"**
→ Sinon navigue avec `F` (suivant) et `D` (précédent)

#### Ce que tu dois faire sur chaque frame

Tu vois des boîtes de couleur autour des joueurs. Pour chaque boîte :

| Ce que tu vois | Ce que tu fais | Comment |
|----------------|---------------|---------|
| Joueur équipe domicile | Laisser `player_team1` | Rien à faire |
| Joueur équipe adverse | Changer en `player_team2` | Clic sur boîte → changer label à droite |
| Arbitre (maillot noir) | Changer en `referee` | Clic sur boîte → changer label à droite |
| Spectateur, ramasseur | Supprimer la boîte | Clic sur boîte → `Del` |
| Panneau publicitaire | Supprimer la boîte | Clic sur boîte → `Del` |
| Joueur visible mais pas de boîte | Dessiner une boîte | `N` → dessiner rectangle → choisir label |

#### Comment changer un label rapidement

```
1. Clique sur la boîte du joueur adverse
2. Dans le panneau de droite → champ "Label"
3. Clique sur le menu déroulant → sélectionne player_team2
   (ou referee si c'est un arbitre)
4. Ctrl+S pour sauvegarder
```

#### Raccourcis clavier essentiels

| Touche | Action |
|--------|--------|
| `F` | Frame suivante |
| `D` | Frame précédente |
| `N` | Dessiner une nouvelle boîte |
| `Del` | Supprimer la boîte sélectionnée |
| `Ctrl+S` | Sauvegarder (faire souvent !) |
| `O` | Marquer objet comme "outside" (hors cadre) |
| `Ctrl+Z` | Annuler la dernière action |
| `Esc` | Désélectionner / annuler le dessin en cours |

---

### Règles d'annotation à respecter

**Règle 1 — Annoter TOUS les joueurs visibles**
Ne pas annoter que l'équipe adverse. Sur chaque frame, TOUS les joueurs
visibles doivent avoir une boîte, quelle que soit leur équipe.

**Règle 2 — Boîte serrée**
```
✅ Correct : boîte qui colle au corps du joueur
❌ Incorrect : boîte trop grande avec du vide autour
❌ Incorrect : boîte qui coupe les pieds ou la tête
```

**Règle 3 — Joueur flou**
```
Flou mais équipe identifiable (couleur maillot visible) → annoter ✅
Flou ET équipe impossible à identifier → ignorer cette frame ❌
```

**Règle 4 — Frames à éviter**
```
❌ Coups d'envoi (joueurs trop regroupés)
❌ Mêlées serrées (impossible de séparer les joueurs)
❌ Regroupements de plus de 6 joueurs collés
✅ Jeu ouvert, joueurs espacés
✅ Phases d'attaque / défense alignée
✅ Courses en terrain ouvert
```

**Règle 5 — Sauvegarder souvent**
`Ctrl+S` toutes les 5-10 frames. CVAT ne sauvegarde pas automatiquement.

---

### Objectif Phase 1

| Quantité | Résultat |
|----------|----------|
| 100 frames | Modèle fonctionnel mais imprécis |
| **300 frames** | ✅ Cible — détection fiable |
| 600+ frames | Modèle robuste toutes conditions |

**Chaque frame prend ~1-2 minutes.** 300 frames = environ 5-10h de travail au total
(à faire en plusieurs sessions avec Antoine).

**Répartition suggérée :**
- Antoine : frames 0 → 150
- Louis : frames 150 → 300

---

### Critères pour passer à la Phase 2

- [ ] 300 frames annotées et sauvegardées dans CVAT
- [ ] Chaque frame a `player_team1` ET `player_team2` présents
- [ ] Environ 50% de frames où chaque équipe est en attaque
- [ ] Export CVAT réalisé (format YOLO 1.1)

---

## Phase 2 — Entraînement détection des équipes

### Objectif
Fine-tuner YOLOv8 sur notre dataset pour qu'il distingue automatiquement
les deux équipes et les arbitres — à la place du modèle générique.

### Étape 1 — Exporter depuis CVAT

```
Task "07/05" → Actions → Export task dataset
Format : YOLO 1.1
❌ Save images  ← DÉCOCHER (sinon 80Go de données)
Custom name : task_5_07-05
→ OK → télécharger le .zip quand c'est prêt
```

### Étape 2 — Envoyer le zip sur le serveur

```powershell
# Depuis PowerShell Windows :
scp C:\Users\<toi>\Downloads\task_5_07-05.zip user@<IP>:~/rugby-ai/data/datasets/
```

### Étape 3 — Lancer l'entraînement

GitHub Actions → **Train** :
```
dataset : match1
epochs  : 100       ← nombre de passages sur le dataset
model   : yolov8n.pt
```

Durée estimée : **2-3h sur CPU** — lancer le soir, résultats le matin.

### Étape 4 — Vérifier les métriques

Après l'entraînement, vérifier dans les logs :

| Métrique | Objectif |
|----------|----------|
| mAP50 | > 0.70 |
| Precision | > 0.75 |
| Recall | > 0.70 |

Si les métriques ne sont pas atteintes : annoter 50-100 frames
supplémentaires et relancer l'entraînement.

### Critères pour passer à la Phase 3

- [ ] mAP50 > 0.70 sur le set de validation
- [ ] Les deux équipes sont visuellement bien séparées
- [ ] Le modèle `rugby_v1_best.pt` est sauvegardé

---

## Phase 3 — Détection du ballon

### Objectif
Ajouter la détection du ballon oval rugby au modèle existant.

### Pourquoi c'est plus dur que les joueurs

Le ballon rugby est oval (pas rond comme dans COCO) et souvent :
- Très petit dans l'image (30×20 pixels)
- Flou quand botté
- Caché derrière les joueurs

→ Aucun modèle générique ne le détecte bien. Il faut l'annoter manuellement.

### Comment annoter le ballon dans CVAT

```
1. Dans l'éditeur CVAT, choisir le mode "Rectangle" (pas Track)
2. Dessiner une boîte très serrée autour du ballon
3. Label : ball
4. Ctrl+S pour sauvegarder
```

| Situation | Action |
|-----------|--------|
| Ballon tenu à la main, bien visible | Annoter ✅ |
| Ballon au sol, visible | Annoter ✅ |
| Ballon en l'air, net | Annoter ✅ |
| Ballon flou (botté) | Ignorer ❌ |
| Ballon caché derrière un joueur | Ignorer ❌ |

**Objectif : 100-150 frames avec ballon visible.**

### Critères pour passer à la Phase 4

- [ ] mAP50 ballon > 0.55
- [ ] Taux de détection > 60% sur les frames où le ballon est visible
- [ ] Pas de régression sur la détection joueurs (mAP50 > 0.70)

---

## Phase 4 — Re-identification des joueurs

### Objectif
Qu'un joueur garde le même ID même s'il sort du champ et revient.

### Le problème actuel

```
Avec ByteTrack (actuel) :
  Joueur n°10 visible → ID = 7
  Sort du cadre 10 secondes
  Revient → ID = 23  ← nouveau ID, le tracker l'a oublié

Avec StrongSORT (Phase 4) :
  Joueur n°10 visible → ID = 7
  Sort du cadre 10 secondes
  Revient → ID = 7  ← même joueur reconnu grâce au maillot
```

### Pourquoi c'est important

Sans re-ID, les stats de Phase 6 sont faussées :
- Distance parcourue fragmentée (un joueur = plusieurs IDs)
- Heatmap en morceaux
- Possession incohérente

### Ce que ça implique

⚠️ **Nécessite un GPU** — on utilisera Vast.ai (~0.20€/h) pour cette phase.
L'entraînement prend ~3h avec GPU (vs 23h+ sur CPU).

### Critères pour passer à la Phase 5

- [ ] Taux de re-identification > 70% sur une séquence test
- [ ] Pas plus de 20% d'IDs dupliqués sur un match complet

---

## Phase 5 — Reconnaissance des numéros de maillot

> **C'est la phase la plus importante pour le produit.**
> Elle permet d'afficher "Le **n°10** a parcouru 7 km" au lieu de "ID=3 a parcouru 7 km".
> Sans elle, les rapports ne sont pas exploitables par un coach.
> Phase 6 (stats) consomme ce mapping pour produire les heatmaps et distances nommées.

### Objectif
Associer chaque ID de tracking au vrai numéro de maillot du joueur.

---

### Ta mission dans la Phase 5 — Deux tâches

#### Tâche A — Mapping manuel (15-30 min par match)

Dès que Phase 4 (tracking) est terminée :

```
1. Ouvrir la vidéo à la minute 0 (coup d'envoi)
   → tous les joueurs sont en position, numéros visibles dans le dos

2. Dans les résultats de tracking (fichier tracks.json),
   repérer quel ID correspond à quel numéro

3. Créer le fichier players.json :
```

```json
{
  "match": "MARMANDE-NANTES_5fps.mp4",
  "team1": { "3": 10, "7": 4, "12": 15, "1": 1, "9": 2 },
  "team2": { "5": 9,  "8": 1, "11": 7,  "2": 13, "6": 11 }
}
```

*(clé = ID de tracking, valeur = numéro de maillot)*

**Astuce :** mets la vidéo en pause à la 3e seconde — les joueurs se déplacent encore lentement vers leurs positions, les numéros sont bien visibles.

---

#### Tâche B — Annoter 500 crops de maillots dans CVAT (Phase 5 automatique)

Pour entraîner le modèle OCR custom, il faut **500 images de dos de joueurs** avec le numéro visible, labellisées par numéro (1 à 15).

**Dans CVAT :**

```
Task "Phase 5 — Crops maillots" → Job → annoter chaque crop
Label = numéro visible sur le maillot (1, 2, 3, ... 15)
Ignorer si numéro flou, coupé, ou illisible
```

**Ce qu'on cherche dans chaque crop :**
- Numéro clairement visible sur fond uni
- Pas de flou de mouvement
- Au moins 30×20 pixels pour le chiffre

**Volume à atteindre par numéro :**

| Numéro | Quantité cible | Remarque |
|--------|---------------|---------|
| 1 à 15 | ~33 crops chacun | = 500 total |
| 10, 9, 15 | En priorité | Plus fréquents dans les rapports |

**Raccourcis dans CVAT pour aller vite :**
- `F` / `D` : frame suivante / précédente
- `1` à `9` : activer le label correspondant
- `Ctrl+S` : sauvegarder

---

### Solution automatique (à développer)

OCR automatique sur les crops de joueurs, avec vote sur 30 frames pour fiabilité.
Précision cible : **> 80%** sur frames nettes.
Durée de traitement : **75 secondes** (uniquement les 5 premières minutes du match).

---

## Phase 6 — Statistiques et analyse tactique

### Objectif
Exploiter toutes les données de tracking (enrichies par les vrais numéros de Phase 5)
pour produire des stats utiles pour un coach.

### Ce qu'on peut produire

**Heatmaps de position**
```
→ Zones d'occupation par joueur (ex: "Le n°10 joue 68% côté droit")
→ Côtés préférés d'attaque (gauche/droite/centre)
→ Zones de récupération de balle
```

**Distances parcourues**
```
→ Distance totale par joueur sur le match (ex: "n°4 — 7.2 km")
→ Détection des sprints
→ Comparaison entre les deux mi-temps
```

**Temps de possession**
```
→ Ratio possession équipe 1 vs équipe 2
→ Zones de conquête (où on récupère le ballon)
```

**Phases de jeu**
```
→ Détection automatique : mêlée / touche / jeu courant / jeu au pied
→ Durée moyenne de chaque phase
```

### Critères de succès

- [ ] Heatmap lisible pour un match complet avec vrais numéros
- [ ] Distance parcourue estimée par joueur (±15%)
- [ ] Tableau de possession par mi-temps

---

## GitHub Actions — Tous les workflows

| Workflow | À quoi ça sert | Quand l'utiliser |
|----------|---------------|-----------------|
| **Pré-annoter une vidéo** | Détecte joueurs auto avec YOLOv8 | Avant chaque nouvelle vidéo CVAT |
| **Analyser une vidéo** | Tracking + stats Phase 6 | Après entraînement Phase 2-3 |
| **Provision Machine** | Installe/met à jour le serveur | Première install ou mise à jour |
| **Auto-déploiement** | Vérifie et répare les services | Automatique à chaque push git |
| **Backup CVAT** | Sauvegarde toutes les annotations | Manuellement chaque semaine |

### Comment lancer un workflow

```
1. github.com/aconter/Rugby-install
2. Onglet "Actions"
3. Choisir le workflow dans la liste à gauche
4. Bouton "Run workflow" à droite
5. Remplir les paramètres et cliquer "Run workflow"
```

---

## Par où commencer — Checklist Louis

```
[ ] 1. Demander à Antoine : IP serveur + mot de passe CVAT + accès GitHub repo
[ ] 2. Ouvrir CVAT : http://<IP>:8080 → se connecter
[ ] 3. Aller dans Tasks → ouvrir le task de la vidéo → cliquer sur le Job
[ ] 4. Activer "Only annotated frames" (filtre en bas)
[ ] 5. Sur chaque frame : changer team1→team2 pour l'équipe adverse
[ ] 6. Changer team1→referee pour les arbitres
[ ] 7. Supprimer les faux positifs (spectateurs, panneaux)
[ ] 8. Ctrl+S toutes les 5-10 frames
[ ] 9. Objectif : couvrir les frames 150 → 300 (Antoine fait 0 → 150)
```

---

## Questions fréquentes

**Q : Je ne suis pas sûr de quelle équipe c'est, je fais quoi ?**
→ Regarde la couleur du maillot. Si vraiment impossible à identifier (trop flou, joueur de dos en mêlée), ignore la frame et passe à la suivante.

**Q : L'IA a mis une boîte sur un spectateur, je dois la corriger ?**
→ Oui, supprime la boîte. Les faux positifs perturbent l'entraînement.

**Q : Il manque plein de joueurs sur la frame, je les dessine tous ?**
→ Si tu as le temps, oui. Si c'est une mêlée serrée avec 10 joueurs collés, passe à la frame suivante — ce type de frame n'apporte pas grand chose.

**Q : J'ai fait une erreur, comment annuler ?**
→ `Ctrl+Z` annule la dernière action. Fonctionne plusieurs fois de suite.

**Q : CVAT ne répond plus / page blanche ?**
→ Rafraîchir la page (`F5`). Si ça persiste, contacter Antoine — un service est peut-être tombé.

---

**Questions ?** → Antoine
