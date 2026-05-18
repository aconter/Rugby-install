# Gestion de projet — Rugby AI

> Tableau de bord du projet : état des phases, qui fait quoi, comment tracker les tâches.

---

## État actuel du projet

| Phase | Statut | Responsable | Avancement |
|-------|--------|-------------|-----------|
| Phase 1 — Annotation équipes | 🔄 En cours | Antoine + Louis | ~20 frames / 300 |
| Phase 2 — Entraînement équipes | ⏳ Attente Phase 1 | Antoine | — |
| Phase 3 — Entraînement ballon | ⏳ Attente Phase 2 | Antoine | — |
| Phase 4 — Re-ID StrongSORT | ⏳ Attente Phase 3 | Antoine | — |
| Phase 5 — Numéros de maillot | ⏳ Attente Phase 4 | Antoine + Louis | — |
| Phase 6 — Stats et heatmaps | ⏳ Attente Phase 5 | Antoine | — |

> Mettre à jour ce tableau à chaque avancement significatif.

---

## Qui fait quoi

| Rôle | Antoine | Louis |
|------|---------|-------|
| Infrastructure (Ansible, VPS) | ✅ | — |
| Code Python (scripts IA) | ✅ | — |
| Annotation Phase 1 (frames 0→150) | ✅ | — |
| Annotation Phase 1 (frames 150→300) | — | ✅ |
| Annotation Phase 3 (ballon) | ✅ | ✅ |
| Annotation Phase 5 (crops maillots) | — | ✅ |
| Entraînement modèles (Vast.ai) | ✅ | — |
| Mapping manuel Phase 5 (players.json) | ✅ | ✅ |
| Analyse des résultats | ✅ | — |

---

## Rythme de travail

```
Lundi soir  : Antoine traite les vidéos du weekend (GPU Vast.ai si > 15 clubs)
Mercredi    : Louis annote dans CVAT (session 1h-2h)
Vendredi    : Antoine review les annotations, prépare la session suivante
Dimanche 3h : Backup CVAT automatique
```

---

## GitHub Issues — Comment utiliser

### Créer une issue

**GitHub → Issues → New issue → choisir le template :**

| Template | Quand l'utiliser |
|----------|-----------------|
| 🐛 **Bug** | Un workflow plante, CVAT répond pas, résultats incorrects |
| 📋 **Tâche annotation** | Planifier une session d'annotation pour Louis |
| 🎯 **Run d'entraînement** | Logger chaque run YOLOv8 (métriques + coût) |
| ✨ **Feature** | Proposer une amélioration ou nouvelle fonctionnalité |

### Workflow d'une issue

```
New → In Progress → In Review → Done
```

Changer le statut manuellement dans le **Project Board** (voir ci-dessous).

---

## GitHub Projects — Tableau Kanban

→ [Ouvrir le tableau](https://github.com/aconter/Rugby-install/projects)

**Créer le board (une seule fois) :**

```
GitHub → Projects → New project → Board (Kanban)
Nom : Rugby AI — Sprint
Colonnes :
  📥 Backlog     ← idées et tâches futures
  🔄 En cours    ← ce qu'on fait maintenant (max 3 items)
  👀 Review      ← à valider / tester
  ✅ Done        ← terminé ce sprint
```

**Règle :** max 3 issues simultanées en "En cours" — rester focalisé.

---

## GitHub Milestones — Une par phase

Chaque phase est un milestone GitHub. Une issue est assignée à un milestone
pour savoir à quelle phase elle appartient.

**Créer les milestones (une seule fois) :**

```bash
# Depuis ton PC, avec gh CLI installé :
gh milestone create --title "Phase 1 — Annotation" --due-date "2026-06-01"
gh milestone create --title "Phase 2 — Entraînement équipes" --due-date "2026-06-15"
gh milestone create --title "Phase 3 — Ballon" --due-date "2026-06-30"
gh milestone create --title "Phase 4 — Re-ID" --due-date "2026-07-31"
gh milestone create --title "Phase 5 — Numéros maillot" --due-date "2026-08-31"
gh milestone create --title "Phase 6 — Stats" --due-date "2026-09-30"
```

---

## Labels — Installation

Les labels sont définis dans `.github/labels.json`. Pour les créer sur GitHub :

```bash
# Installer gh CLI si pas encore fait
# https://cli.github.com/

# Supprimer les labels par défaut de GitHub
gh label list --json name -q '.[].name' | xargs -I{} gh label delete "{}" --yes

# Créer tous les labels du projet
cat .github/labels.json | python3 -c "
import json, sys, subprocess
labels = json.load(sys.stdin)
for l in labels:
    subprocess.run([
        'gh', 'label', 'create', l['name'],
        '--color', l['color'],
        '--description', l['description'],
        '--force'
    ])
"
```

**Labels disponibles :**

| Label | Couleur | Usage |
|-------|---------|-------|
| `bug` | 🔴 | Problème à corriger |
| `annotation` | 🔵 | Tâche CVAT |
| `training` | 🟣 | Run d'entraînement |
| `enhancement` | 🩵 | Nouvelle fonctionnalité |
| `infra` | 🟡 | Ansible, Podman, CI/CD |
| `phase-1` … `phase-6` | 🔷 | Phase concernée |
| `priorité:critique` | 🔴 | Bloque la vente |
| `priorité:haute` | 🟠 | Important |
| `priorité:moyenne` | 🟡 | Nice to have |
| `priorité:basse` | 🟢 | Plus tard |
| `antoine` / `louis` | 🟢/🔵 | Assignation |
| `blocked` | 🔴 | Bloqué, attente externe |
| `validated` | 🟢 | Terminé et validé |

---

## Logger un run d'entraînement

Chaque run d'entraînement doit être loggé comme une issue GitHub.
Cela permet de garder un historique complet des modèles entraînés.

**Exemple :**

```
Issue titre : [Phase 2] rugby_v1 — 300 frames — mAP50: 0.73
Labels      : training, phase-2, validated
Milestone   : Phase 2 — Entraînement équipes
```

Remplir le template avec : dataset, epochs, hardware, durée, coût, métriques.

---

## Historique des modèles entraînés

| Version | Phase | Dataset | mAP50 | Hardware | Durée | Coût | Statut |
|---------|-------|---------|-------|----------|-------|------|--------|
| rugby_v0_test | Phase 2 | 203 frames (test) | ~0.50 | CPU T490 | ~1h | — | ⚠️ Test seulement |

> Ajouter une ligne à chaque run validé.

---

## Sprints — Cadence suggérée

### Sprint actuel (Phase 1)

```
Objectif    : 300 frames annotées dans CVAT
Deadline    : 01/06/2026
Antoine     : frames 0 → 150
Louis       : frames 150 → 300
```

**Issues à créer maintenant :**
- 📋 Annotation — Antoine — frames 0→150 — MARMANDE-NANTES_5fps
- 📋 Annotation — Louis — frames 150→300 — MARMANDE-NANTES_5fps

### Sprint suivant (Phase 2)

```
Objectif    : entraîner rugby_v1 sur les 300 frames
              mAP50 > 0.70
Hardware    : Vast.ai RTX 3080 (~15 min, ~0.05€)
```

---

## Décisions importantes

| Date | Décision | Raison |
|------|----------|--------|
| 2026-05 | Phase 5 (numéros) avant Phase 6 (stats) | Les stats doivent utiliser les vrais numéros dès le départ |
| 2026-05 | Hetzner CPX31 pour le VPS | 11€/mois, CPU suffisant pour l'inférence batch |
| 2026-05 | Vast.ai uniquement pour l'entraînement | Pas de GPU permanent — trop cher pour le niveau actuel |
| 2026-05 | CVAT pour l'annotation | Gratuit, self-hosted, supporte YOLO export |

---

## Contacts et accès

| Ressource | Accès |
|-----------|-------|
| CVAT | `http://<IP>:8080` — demander mot de passe à Antoine |
| Grafana | `http://<IP>:3000` — demander mot de passe à Antoine |
| GitHub repo | https://github.com/aconter/Rugby-install |
| Vast.ai | Compte Antoine — loué uniquement pour les runs |
