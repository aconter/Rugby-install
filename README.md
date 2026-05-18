# Rugby AI Bootstrap

> Provisionnement automatisé d'une machine Linux pour l'analyse vidéo de rugby avec YOLOv8 + CVAT.
> Compatible AlmaLinux 9 et 10 — machine locale ou VPS.

---

## Par où commencer ?

| Je veux... | Doc à lire |
|------------|-----------|
| Installer la machine de zéro | [Guide Opérateur](GUIDE-OPERATEUR.md) |
| Comprendre l'architecture technique | [Documentation](DOCUMENTATION.md) |
| Comprendre les phases IA | [Roadmap IA](ROADMAP-IA.md) |
| Rejoindre le projet pour annoter | [Guide Louis](LOUIS.md) |

---

## Architecture en une ligne

```
GitHub Actions → Runner (AlmaLinux) → Ansible → Podman + CVAT + Monitoring
```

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
