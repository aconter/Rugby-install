# Gestion de projet — Rugby AI

> Tableau de bord central du projet. Mettre à jour à chaque avancement significatif.

---

## Roadmap globale — Gantt

```mermaid
gantt
    title Rugby AI — Roadmap 2026
    dateFormat  YYYY-MM-DD
    axisFormat  %d/%m

    section Phase 1 · Annotation
    Antoine · frames 0→150          :active, p1a, 2026-07-01, 14d
    Louis · frames 150→300          :active, p1l, 2026-07-01, 21d
    Export CVAT + split train/val   :p1e, after p1l, 2d

    section Phase 2 · Entraînement équipes
    Entraînement Vast.ai (15 min)   :p2t, after p1e, 1d
    Validation mAP50 > 0.70         :p2v, after p2t, 3d

    section Phase 3 · Ballon
    Annotation ballon (100 frames)  :p3a, after p2v, 10d
    Entraînement + validation       :p3t, after p3a, 3d

    section Phase 4 · Re-ID
    Intégration StrongSORT          :p4d, after p3t, 5d
    Test re-identification > 70%    :p4v, after p4d, 5d

    section Phase 5 · Numéros maillot
    Mapping manuel players.json     :p5m, after p4v, 3d
    Intégration OCR (EasyOCR)       :p5o, after p5m, 7d
    Annotation 500 crops (Louis)    :p5a, after p4v, 21d
    Validation OCR > 80%            :p5v, after p5o, 5d

    section Phase 5b · Homographie
    Homographie fixe (calibration)  :p5bh, after p4v, 2d
    Homographie dynamique (Hough)   :p5bd, after p5bh, 5d

    section Phase 6 · Stats
    Scripts Python heatmaps/km      :p6s, after p5v, 14d
    Rapport PDF coach               :p6r, after p6s, 7d

    section MVP
    Premier club test               :milestone, mvp, after p6r, 0d
```

---

## Sprint actuel — Phase 1 (détail semaine par semaine)

```mermaid
gantt
    title Phase 1 — Annotation 300 frames (Mai–Juin 2026)
    dateFormat  YYYY-MM-DD
    axisFormat  %d/%m

    section Antoine · 0→150
    Semaine 1 · frames 0→50        :done,   s1a, 2026-05-18, 7d
    Semaine 2 · frames 50→100      :active, s2a, 2026-05-25, 7d
    Semaine 3 · frames 100→150     :        s3a, 2026-06-01, 7d

    section Louis · 150→300
    Semaine 1 · frames 150→200     :active, s1l, 2026-05-18, 7d
    Semaine 2 · frames 200→250     :        s2l, 2026-05-25, 7d
    Semaine 3 · frames 250→300     :        s3l, 2026-06-01, 7d

    section Validation
    Review Antoine des annots Louis :        rev, 2026-06-04, 3d
    Export CVAT + préparation train :        exp, 2026-06-07, 2d
```

---

## Avancement Phase 1 — Annotation

```mermaid
pie title Annotation Phase 1 — État (01/07/2026)
    "Annoté et validé" : 20
    "En cours" : 0
    "Restant" : 280
```

> Mettre à jour les valeurs à chaque session d'annotation.

---

## Dépendances entre phases

```mermaid
flowchart LR
    P0["⚙️ Phase 0\nInfrastructure\nVPS"]
    P1["📋 Phase 1\nAnnotation\n300 frames"]
    P2["🧠 Phase 2\nEntraînement\néquipes"]
    P3["⚽ Phase 3\nBallon\n100 frames"]
    P4["🔄 Phase 4\nRe-ID\nStrongSORT"]
    P5["🔢 Phase 5\nNuméros\nmaillot"]
    P5b["📐 Phase 5b\nHomographie\nterrain"]
    P6["📊 Phase 6\nStats &\nHeatmaps"]
    MVP["🏆 MVP\nPremier club"]

    P0 -->|"CVAT + monitoring ok"| P1
    P1 -->|"300 frames annotées"| P2
    P2 -->|"mAP50 > 0.70"| P3
    P3 -->|"mAP50 ballon > 0.55"| P4
    P4 -->|"re-ID > 70%"| P5
    P4 -->|"tracking ok"| P5b
    P5 -->|"players.json"| P6
    P5b -->|"pixels → mètres"| P6
    P6 --> MVP

    style P0 fill:#90EE90,color:#000
    style P1 fill:#ffd700,color:#000
    style P2 fill:#d3d3d3,color:#000
    style P3 fill:#d3d3d3,color:#000
    style P4 fill:#d3d3d3,color:#000
    style P5 fill:#d3d3d3,color:#000
    style P5b fill:#d3d3d3,color:#000
    style P6 fill:#d3d3d3,color:#000
    style MVP fill:#FFD700,color:#000
```

---

## État des phases

| Phase | Statut | Responsable | Avancement | Critère de passage |
|-------|--------|-------------|-----------|-------------------|
| Phase 0 — Infrastructure VPS | ✅ Terminé | Antoine | CVAT + Grafana + Monitoring + pipeline qualité vidéo | — |
| Phase 1 — Annotation équipes | 🔄 En cours | Antoine + Louis | ~20 / 300 frames | 300 frames annotées |
| Phase 2 — Entraînement équipes | ⏳ Attente Phase 1 | Antoine | — | mAP50 > 0.70 |
| Phase 3 — Ballon | ⏳ Attente Phase 2 | Antoine + Louis | — | mAP50 ballon > 0.55 |
| Phase 4 — Re-ID StrongSORT | ⏳ Attente Phase 3 | Antoine | — | Re-ID > 70% |
| Phase 5 — Numéros maillot | ⏳ Attente Phase 4 | Antoine + Louis | — | OCR > 80% |
| Phase 5b — Homographie terrain | ⏳ Attente Phase 4 | Antoine | — | Précision ± 1m |
| Phase 6 — Stats et heatmaps | ⏳ Attente Phase 5 + 5b | Antoine | — | Rapport PDF coach |

---

## Burn-down Phase 1

```mermaid
xychart-beta
    title "Frames annotées — Phase 1 (objectif : 300)"
    x-axis ["18/05", "25/05", "01/06", "08/06"]
    y-axis "Frames annotées" 0 --> 300
    line [20, 100, 200, 300]
    bar  [20, 0, 0, 0]
```

> Mettre à jour la ligne `bar` avec le réel à chaque semaine.
> La ligne `line` est l'objectif théorique.

---

## Qui fait quoi

| Responsabilité | Antoine | Louis |
|----------------|---------|-------|
| Infrastructure (Ansible, VPS, CI/CD) | ✅ | — |
| Code Python (scripts IA, OCR) | ✅ | — |
| Annotation Phase 1 · frames 0→150 | ✅ | — |
| Annotation Phase 1 · frames 150→300 | — | ✅ |
| Annotation Phase 3 · ballon | ✅ | ✅ |
| Annotation Phase 5 · crops maillots (500) | — | ✅ |
| Entraînement modèles (Vast.ai) | ✅ | — |
| Mapping manuel Phase 5 (players.json) | ✅ | ✅ |
| Review qualité annotations | ✅ | — |
| Analyse résultats + rapport coach | ✅ | — |

---

## Rythme de travail

```mermaid
timeline
    title Semaine type
    Lundi soir    : Antoine — vidéos weekend (GPU Vast.ai si > 15 clubs)
    Mercredi      : Louis — annotation CVAT (1h-2h)
    Vendredi      : Antoine — review annotations + prépare session suivante
    Dimanche 3h00 : Backup CVAT automatique
```

---

## Historique des runs d'entraînement

| Version | Phase | Dataset | mAP50 | Hardware | Durée | Coût | Statut |
|---------|-------|---------|-------|----------|-------|------|--------|
| rugby_v0_test | Phase 2 | 203 frames (test) | ~0.50 | CPU T490 | ~1h | — | ⚠️ Test |

> Ajouter une ligne après chaque run. Logger aussi via Issues → template "Run d'entraînement".

---

## Coûts GPU cumulés

```mermaid
xychart-beta
    title "Coût GPU Vast.ai cumulé (€)"
    x-axis ["Phase 2", "Phase 3", "Phase 4", "Phase 5", "30 vidéos"]
    y-axis "Coût €" 0 --> 3
    bar [0.05, 0.05, 0.60, 0.10, 0.80]
```

---

## GitHub Issues — Comment utiliser

**GitHub → Issues → New issue → choisir le template :**

| Template | Quand l'utiliser |
|----------|-----------------|
| 🐛 **Bug** | Workflow plante, CVAT répond pas, résultats incorrects |
| 📋 **Tâche annotation** | Planifier une session pour Louis (ou Antoine) |
| 🎯 **Run d'entraînement** | Logger chaque run YOLOv8 (métriques + coût) |
| ✨ **Feature** | Proposer une amélioration ou fonctionnalité |

**Cycle de vie d'une issue :**

```
📥 Backlog → 🔄 En cours → 👀 Review → ✅ Done
```

**Règle :** max 3 issues en "En cours" simultanément — rester focalisé.

---

## GitHub Projects — Board Kanban

→ [Ouvrir le tableau](https://github.com/aconter/Rugby-install/projects)

**Créer le board (une seule fois) :**

```
GitHub → Projects → New project → Board
Nom : Rugby AI — Suivi
Colonnes : 📥 Backlog | 🔄 En cours | 👀 Review | ✅ Done
```

---

## GitHub Milestones — Installation (une seule fois)

```bash
# Installer gh CLI : https://cli.github.com/
gh milestone create --title "Phase 1 — Annotation"        --due-date "2026-06-08"
gh milestone create --title "Phase 2 — Entraînement"      --due-date "2026-06-15"
gh milestone create --title "Phase 3 — Ballon"             --due-date "2026-06-30"
gh milestone create --title "Phase 4 — Re-ID"              --due-date "2026-07-15"
gh milestone create --title "Phase 5 — Numéros maillot"   --due-date "2026-08-10"
gh milestone create --title "Phase 6 — Stats"              --due-date "2026-09-07"
gh milestone create --title "MVP — Premier club"           --due-date "2026-09-30"
```

---

## Labels — Installation (une seule fois)

```bash
# Créer tous les labels depuis labels.json
cat .github/labels.json | python3 -c "
import json, sys, subprocess
for l in json.load(sys.stdin):
    subprocess.run(['gh','label','create', l['name'],
        '--color', l['color'], '--description', l['description'], '--force'])
"
```

---

## Décisions importantes

| Date | Décision | Raison |
|------|----------|--------|
| 2026-05 | Phase 5 (numéros) avant Phase 6 (stats) | Stats doivent avoir les vrais numéros dès le départ |
| 2026-05 | Hetzner CPX31 toujours allumé | 11€/mois, CPU suffisant pour l'inférence batch |
| 2026-05 | Vast.ai uniquement pour l'entraînement | GPU à la demande — pas de surcoût permanent |
| 2026-05 | CVAT self-hosted pour l'annotation | Gratuit, export YOLO natif, contrôle des données |
| 2026-05 | AlmaLinux 9/10 compatible | Prévu pour VPS Hetzner + machine locale T490 |

---

## Contacts et accès

| Ressource | URL / commande |
|-----------|---------------|
| CVAT | `http://<IP>:8080` — mot de passe : demander à Antoine |
| Grafana | `http://<IP>:8080/grafana` — mot de passe : demander à Antoine |
| GitHub repo | https://github.com/aconter/Rugby-install |
| Vast.ai | Compte Antoine — loué uniquement pour les runs |
