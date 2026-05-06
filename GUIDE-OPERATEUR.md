# Guide Opérateur — Rugby AI

> Checklist pas-à-pas. Aucune connaissance technique requise.  
> Temps total installation : ~30 minutes (dont ~15 min d'attente téléchargements)

---

## Table des matières

1. [Installation de zéro](#1-installation-de-zéro)
2. [Analyser une vidéo](#2-analyser-une-vidéo)
3. [Annoter des vidéos (CVAT)](#3-annoter-des-vidéos-cvat)
4. [Supervision (Grafana)](#4-supervision-grafana)
5. [Sauvegarder CVAT](#5-sauvegarder-cvat)
6. [Mettre à jour la machine](#6-mettre-à-jour-la-machine)
7. [Commandes utiles](#7-commandes-utiles)
8. [Résolution de problèmes](#8-résolution-de-problèmes)

---

## 1. Installation de zéro

### Prérequis
- [ ] Machine avec **AlmaLinux 10** installé
- [ ] Accès SSH depuis ton PC
- [ ] Compte GitHub avec accès aux repos `rugby-ai` et `rugby-ai-bootstrap`

---

### Étape 1 — sudo sans mot de passe

```bash
echo "$USER ALL=(ALL) NOPASSWD: ALL" | sudo tee /etc/sudoers.d/$USER
sudo chmod 440 /etc/sudoers.d/$USER
```
✅ Vérifie : `sudo whoami` → doit afficher `root`

---

### Étape 2 — Générer la clé SSH git

```bash
ssh-keygen -t ed25519 -C "rugby-ai-$(hostname)" -f ~/.ssh/rugby_ai_ed25519 -N ""
echo "=== CLÉ PUBLIQUE ===" && cat ~/.ssh/rugby_ai_ed25519.pub
echo "=== CLÉ PRIVÉE ===" && cat ~/.ssh/rugby_ai_ed25519
```

---

### Étape 3 — Ajouter la clé publique sur GitHub

1. https://github.com/settings/ssh/new
2. **Title** : `rugby-ai-<nom-machine>`
3. **Key** : coller la clé publique (`ssh-ed25519 AAAA...`)

---

### Étape 4 — Mettre les secrets GitHub

Sur https://github.com/aconter/rugby-ai-bootstrap/settings/secrets/actions :

| Secret | Valeur |
|--------|--------|
| `RUGBY_GIT_SSH_PRIVATE_KEY` | Contenu complet de la clé privée |
| `CVAT_ADMIN_PASSWORD` | Ton mot de passe CVAT (ex: `Rugby2026!`) |

---

### Étape 5 — Installer le runner GitHub Actions

1. https://github.com/aconter/rugby-ai-bootstrap/settings/actions/runners → **New self-hosted runner**
2. Copier le token `AAAA...`
3. Sur la machine AlmaLinux :

```bash
mkdir -p ~/actions-runner && cd ~/actions-runner
curl -o actions-runner-linux-x64.tar.gz -L \
  https://github.com/actions/runner/releases/latest/download/actions-runner-linux-x64-$(curl -s https://api.github.com/repos/actions/runner/releases/latest | grep tag_name | cut -d'"' -f4 | cut -c2-).tar.gz
tar xzf actions-runner-linux-x64.tar.gz
./config.sh --url https://github.com/aconter/rugby-ai-bootstrap --token <TOKEN>
sudo ./svc.sh install && sudo ./svc.sh start
```

✅ Vérifie sur GitHub : le runner doit apparaître **Idle** (vert)

---

### Étape 6 — Lancer le provisioning complet

**GitHub → Actions → Provision Machine → Run workflow**
- **Tags** : laisser vide (installe tout)
- **Installer CVAT** : cocher si tu veux annoter des vidéos
- **Mot de passe CVAT** : remplir si CVAT coché

✅ Attendre ~15-20 min. Le job doit passer vert.

Ce que ça installe automatiquement :
- Python 3.12, Git, ffmpeg
- Podman rootless
- Images Docker (pipeline YOLOv8)
- **Sécurité** : fail2ban, SSH durci, mises à jour auto
- **Monitoring** : Node Exporter, Prometheus, Grafana, Blackbox, Podman Exporter
- CVAT (si coché)

---

### Étape 7 — Vérifier l'installation

```bash
python3.12 --version && echo "✓ Python"
podman --version && echo "✓ Podman"
podman images | grep rugby-ai && echo "✓ Images"
systemctl --user is-active "actions.runner.*" && echo "✓ Runner"
systemctl --user is-active node-exporter && echo "✓ Monitoring"
```

---

## 2. Analyser une vidéo

### Déposer la vidéo sur la machine

```bash
scp mon-match.mp4 antoine@<IP>:~/rugby-videos/
```

### Lancer l'analyse

**GitHub → Actions → Analyser une vidéo → Run workflow**

| Paramètre | Valeur recommandée | Description |
|-----------|-------------------|-------------|
| `video` | `mon-match.MP4` | Nom du fichier dans `~/rugby-videos/` |
| `mode` | `track` | Tracking avec IDs persistants |
| `fps` | `5` | Réduit de 50fps → 5fps (10x plus rapide) |
| `model` | `yolov8n.pt` | Modèle rapide (CPU) |
| `classes` | `0 32` | 0=joueurs, 32=ballon |
| `no_video` | coché | Plus rapide (pas de vidéo annotée) |
| `export_json` | coché | Exporte les détections |

### Durées estimées (vidéo 95min)

| FPS | Durée analyse |
|-----|--------------|
| 50fps (original) | ~12 heures |
| 5fps | ~1h15 |
| 2fps | ~30 min |

### Résultats

Dans `~/rugby-ai/data/outputs/` :
- `<video>_track_results.json` — positions joueurs par frame
- `<video>_track_annotated.mp4` — vidéo avec boîtes (si no_video décoché)

---

## 3. Annoter des vidéos (CVAT)

### Accéder à CVAT

URL : `http://<IP>:8080`  
Login : `admin` / ton mot de passe CVAT

### Créer un projet

1. **Projects → +** → Nom : `Rugby IA`
2. Onglet **Raw** → coller les labels :

```json
[
  {"name":"player_team1","color":"#0000ff","type":"any","attributes":[]},
  {"name":"player_team2","color":"#ff0000","type":"any","attributes":[]},
  {"name":"ball","color":"#ffff00","type":"any","attributes":[]},
  {"name":"referee","color":"#ff8800","type":"any","attributes":[]}
]
```

### Créer une tâche

1. Dans le projet → **+** (bas de page)
2. **Name** : nom du match
3. **Subset** : `train`
4. **Select files → Connected file share** → sélectionner la vidéo
5. **Advanced** → **Frame step** : `5`
6. **Submit & Open**

### Annoter

- Dessiner des **rectangles** autour des joueurs/ballon
- Assigner le bon label (`player_team1`, `player_team2`, `ball`, `referee`)
- ~500-1000 frames annotées suffisent pour un fine-tuning

### Exporter les annotations

**Menu ⋮ → Export dataset → YOLO 1.1**

---

## 4. Supervision (Grafana)

### Accéder à Grafana

URL : `http://<IP>:3001`  
Login : `admin` / `rugby2026`

### Configurer la source de données (première fois)

1. **Configuration → Data Sources → Add data source**
2. Choisir **Prometheus**
3. URL : `http://localhost:9090`
4. **Save & Test** → doit afficher ✅

### Importer un dashboard système

1. **+ → Import**
2. ID : `1860` (Node Exporter Full — dashboard officiel)
3. Sélectionner ta source Prometheus
4. **Import**

### Ce qui est supervisé

| Service | Alerte si... |
|---------|-------------|
| Disque | < 15% libre |
| RAM | > 90% utilisée |
| CPU | > 85% pendant 10 min |
| CVAT API | Ne répond pas |
| cvat_server | Conteneur arrêté |
| GitHub Runner | Service offline |
| fail2ban | > 10 IPs bannies |
| SSH | Port 22 inaccessible |

---

## 5. Sauvegarder CVAT

### Sauvegarde manuelle

**GitHub → Actions → Sauvegarder CVAT → Run workflow**

Sauvegarde automatique : **chaque dimanche à 3h du matin**

Les sauvegardes sont dans `~/cvat-backups/` (conservées 28 jours).

### En cas de réinstallation

Les **annotations CVAT** sont dans les volumes Podman — elles survivent à un `provision.yml`.

> ⚠️ Les volumes sont détruits **uniquement** par :
> ```bash
> podman-compose down -v   # DANGEREUX
> podman volume prune      # DANGEREUX
> podman system reset      # DANGEREUX
> ```

---

## 6. Mettre à jour la machine

**GitHub → Actions → Mettre à jour la machine → Run workflow**

| Option | Description |
|--------|-------------|
| `update_os` | Patches de sécurité OS (recommandé) |
| `update_images` | Rebuild l'image YOLOv8 pipeline |
| `update_cvat` | Mise à jour vers dernière version CVAT |
| `reboot` | Redémarre si nouveau kernel |

---

## 7. Commandes utiles

```bash
# ── CVAT ─────────────────────────────────────────────────────────
cd ~/cvat && podman-compose ps         # État des conteneurs CVAT
systemctl --user restart cvat          # Redémarrer CVAT
podman logs cvat_server --tail 50      # Logs CVAT
systemctl --user stop cvat             # Arrêter CVAT

# ── Monitoring ────────────────────────────────────────────────────
systemctl --user status node-exporter  # État Node Exporter
systemctl --user status prometheus     # État Prometheus
systemctl --user restart grafana       # Redémarrer Grafana
podman stats --no-stream               # RAM/CPU par conteneur

# ── Analyses ──────────────────────────────────────────────────────
ls -lh ~/rugby-ai/data/outputs/        # Résultats analyses
ls -lh ~/rugby-videos/                 # Vidéos disponibles
df -h ~/rugby-videos/                  # Espace disque

# ── Sécurité ──────────────────────────────────────────────────────
sudo fail2ban-client status sshd       # IPs bannies
sudo journalctl -u fail2ban --since "1h ago"  # Logs fail2ban
```

---

## 8. Résolution de problèmes

| Symptôme | Solution |
|----------|---------|
| CVAT inaccessible | `systemctl --user restart cvat` |
| Connected file share vide | Vérifier `podman exec cvat_server ls /home/django/share` |
| Analyse échoue (video) | Vérifier `ls ~/rugby-videos/` — fichier présent ? |
| ffmpeg H.264 error | Utiliser l'image pipeline : `--entrypoint ffmpeg rugby-ai/pipeline:latest` |
| Runner hors ligne | Relancer **Provision Machine** avec tag `runner` |
| Grafana vide | Configurer datasource Prometheus (voir étape 4) |
| Podman corrompu | `loginctl enable-linger $USER && systemctl --user start podman.socket` |
| 404 sur CVAT | `podman restart traefik` |
| Mot de passe CVAT oublié | Voir ci-dessous |

### Réinitialiser le mot de passe CVAT

```bash
cd ~/cvat && podman-compose exec -T cvat_server python manage.py shell -c "
from django.contrib.auth import get_user_model
User = get_user_model()
u = User.objects.get(username='admin')
u.set_password('NouveauMotDePasse!')
u.save()
print('OK')
"
```

### Trouver l'IP de la machine

```bash
ip -4 addr show | grep -oP '(?<=inet\s)\d+(\.\d+){3}' | grep -v 127
```

---

## Ports utilisés

| Port | Service | Accès |
|------|---------|-------|
| 22 | SSH | Réseau local |
| 8080 | CVAT | Réseau local |
| 3001 | Grafana | Réseau local |
| 9090 | Prometheus | Local seulement |
| 9100 | Node Exporter | Local seulement |
| 9101 | Podman Exporter | Local seulement |
| 9115 | Blackbox Exporter | Local seulement |
| 9191 | Fail2ban Exporter | Local seulement |
