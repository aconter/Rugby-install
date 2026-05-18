# Rugby AI Bootstrap

> Provisionnement automatisé d'une machine Linux pour l'analyse vidéo de rugby avec YOLOv8 + CVAT.
> Compatible AlmaLinux 9 et 10 — machine locale ou VPS.

---

## Par où commencer ?

| Je veux... | Doc à lire |
|------------|-----------|
| Voir l'état du projet et les tâches en cours | [Gestion de projet](PROJET.md) |
| Installer la machine de zéro | [Guide Opérateur](GUIDE-OPERATEUR.md) |
| Comprendre l'architecture technique | [Documentation](DOCUMENTATION.md) |
| Comprendre les phases IA | [Roadmap IA](ROADMAP-IA.md) |
| Rejoindre le projet pour annoter | [Guide Louis](LOUIS.md) |
| Utiliser un GPU Vast.ai (entraînement) | [Guide GPU](GUIDE-GPU.md) |

---

## Architecture en une ligne

```
GitHub Actions → Runner (AlmaLinux) → Ansible → Podman + CVAT + Monitoring
```

---

## Pipeline IA — les 6 phases

```
Phase 1       Phase 2       Phase 3     Phase 4       Phase 5     Phase 6
Annoter   →   Entraîner →   Ballon  →   Re-ID     →   Numéros →   Stats
300 frames    équipes       100 frames  StrongSORT    maillots    Heatmaps
```

> **Phase 5 est la plus importante pour le produit final** :
> elle associe chaque joueur tracké à son vrai numéro de maillot.
> Sans elle, les rapports affichent "ID=3 a parcouru 7 km".
> Avec elle : "Le n°10 a parcouru 7 km — 68% côté droit".
> Phase 6 (stats) consomme ce mapping pour produire des rapports exploitables.

---

## Workflows disponibles

| Workflow | Quand l'utiliser |
|----------|-----------------|
| **Provision Machine** | Installer ou mettre à jour la machine |
| **Pré-annoter une vidéo** | Générer les boîtes automatiques avant CVAT |
| **Analyser une vidéo** | Lancer YOLOv8 tracking sur un match |
| **Backup CVAT** | Sauvegarder les annotations |
| **Auto-déploiement** | Déclenché automatiquement à chaque push |
| **Reinstall Runner** | Réparer le runner si hors ligne |
