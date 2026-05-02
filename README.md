# Rugby AI Bootstrap

> Provisionnement automatisé d'une machine AlmaLinux pour l'analyse vidéo de rugby avec YOLOv8 + CVAT.

---

## Démarrage rapide

**Nouvelle machine ?** → Suis le [Guide Opérateur](GUIDE-OPERATEUR.md) (10 étapes)

**Comprendre le projet ?** → Lis la [Documentation complète](DOCUMENTATION.md)

---

## Vue d'ensemble

```
GitHub Actions ──► Runner (AlmaLinux) ──► Ansible ──► Podman + CVAT
```

Un seul workflow suffit pour installer toute la stack : packages, Podman, YOLOv8, CVAT.

---

## Workflows disponibles

| Workflow | Quand l'utiliser |
|----------|-----------------|
| **Provision Machine** | Installer / réinstaller une machine |
| **Build & Push Images** | Modifier le code pipeline ou dashboard |
| **Lint & Validate** | Automatique à chaque push |
| **Reinstall Runner** | Runner hors service |

---

## Machine actuelle

| | |
|---|---|
| Machine | ThinkPad T490 |
| OS | AlmaLinux 10.1 |
| Runner | `almalinux-t490` |
| CVAT | `http://<IP_MACHINE>:8080` |

> L'IP est dynamique (DHCP). Voir le [Guide Opérateur](GUIDE-OPERATEUR.md#ip-dynamique) pour la trouver.
