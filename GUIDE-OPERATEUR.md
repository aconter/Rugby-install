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
6. [Phase 5 — Numéros de maillot](#6-phase-5--numéros-de-maillot)
7. [Résolution de problèmes rapide](#7-résolution-de-problèmes-rapide)

> Pour les détails techniques, les ports, les commandes avancées et le dépannage complet → [Documentation](DOCUMENTATION.md)

---

## 1. Installation de zéro

### Prérequis
- [ ] Machine avec **AlmaLinux 9 ou 10** installé (locale ou VPS)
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

| Paramètre | Description | Valeur |
|-----------|-------------|--------|
| `grafana_password` | Mot de passe Grafana admin | Choisis-en un fort |
| `is_vps` | Machine sur IP publique ? | ✅ si VPS, ❌ si local |
| `ssh_allowed_users` | Utilisateurs SSH autorisés | `antoine louis` |
| `install_cvat` | Installer CVAT | ✅ |
| `cvat_password` | Mot de passe admin CVAT | Choisis-en un fort |
| `install_minio` | Installer MinIO (optionnel) | selon besoin |
| `install_mlflow` | Installer MLflow (optionnel) | selon besoin |

✅ Attendre ~15-20 min. Le job doit passer vert.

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

### Étape 8 — Ajouter ta clé SSH Windows (une seule fois)

Après provisioning, la connexion par mot de passe est désactivée.

```powershell
# Windows PowerShell — générer une clé si pas encore fait
ssh-keygen -t ed25519 -f ~/.ssh/id_ed25519
```

**GitHub → Actions → Ajouter clé SSH Windows → Run workflow**
→ Coller le contenu de `~/.ssh/id_ed25519.pub`

---

## 2. Analyser une vidéo

### Déposer la vidéo sur la machine

```bash
scp mon-match.mp4 antoine@<IP>:~/rugby-videos/
```

### Lancer l'analyse

**GitHub → Actions → Analyser une vidéo → Run workflow**

| Paramètre | Valeur recommandée |
|-----------|--------------------|
| `video` | `mon-match.MP4` |
| `mode` | `track` |
| `fps` | `5` |
| `model` | `yolov8n.pt` |

### Durées estimées (vidéo 95 min, CPU)

| FPS | Durée |
|-----|-------|
| 5fps | ~1h15 |
| 2fps | ~30 min |

Résultats dans `~/rugby-ai/data/outputs/`.

---

## 3. Annoter des vidéos (CVAT)

→ Voir le **[Guide Louis](LOUIS.md)** pour les instructions complètes d'annotation pas-à-pas.

### Accéder à CVAT

```
URL   : http://<IP>:8080
Login : admin / <ton mot de passe CVAT>
```

### Créer un projet (première fois)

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

---

## 4. Supervision (Grafana)

```
URL   : http://<IP>:8080/grafana
Login : admin / <ton mot de passe Grafana>
```

> Grafana est accessible via le même port que CVAT (8080) grâce à Traefik.
> Le port 3000 n'est pas ouvert — utiliser uniquement `/grafana`.

### Première connexion — configurer la source de données

1. **Configuration → Data Sources → Add data source → Prometheus**
2. URL : `http://localhost:9090`
3. **Save & Test** → doit afficher ✅

Le dashboard est importé automatiquement par le provisioning.

### Ce qui est supervisé

| Service | Alerte si... |
|---------|-------------|
| Disque | < 15% libre |
| RAM | > 90% utilisée |
| CPU | > 85% pendant 10 min |
| CVAT API | Ne répond pas |
| GitHub Runner | Service offline |
| fail2ban | > 10 IPs bannies |

---

## 5. Sauvegarder CVAT

**GitHub → Actions → Backup CVAT → Run workflow**

Sauvegarde automatique chaque dimanche à 3h. Conservée 28 jours dans `~/cvat-backups/`.

> Les annotations survivent à un reprovisioning normal. Elles sont détruites uniquement par `podman-compose down -v` ou `podman system reset`.

---

## 6. Phase 5 — Numéros de maillot

> **Pourquoi c'est la phase la plus importante pour le produit ?**
> Sans Phase 5 : les rapports affichent "ID=3 a parcouru 7.2 km".
> Avec Phase 5 : "Le **n°10** a parcouru 7.2 km — 68% côté droit".
> C'est ce qui rend le rapport concret et exploitable pour un coach.
> Phase 6 (stats) consomme directement ce mapping.

Phase 5 est disponible en deux modes : manuel (immédiatement) et automatique (OCR, à développer).

---

### Mode 1 — Mapping manuel (15-30 min par match)

À faire **une fois par match** après le tracking Phase 4, avant de lancer les stats Phase 6.

**1. Ouvrir la vidéo** à la minute 0 (coup d'envoi) — tous les joueurs sont en position.

**2. Dans les résultats de tracking**, noter quel ID correspond à quel numéro de maillot.

**3. Créer le fichier `players.json`** dans `~/rugby-ai/data/outputs/<nom_match>/` :

```json
{
  "match": "MARMANDE-NANTES_5fps.mp4",
  "team1": {
    "3":  10,
    "7":  4,
    "12": 15,
    "1":  1,
    "9":  2,
    "14": 3
  },
  "team2": {
    "5":  9,
    "8":  1,
    "11": 7,
    "2":  13,
    "6":  11,
    "13": 15
  }
}
```

*(clé = ID de tracking StrongSORT, valeur = numéro de maillot réel)*

**4. Relancer la génération des stats** — les rapports afficheront les vrais numéros.

---

### Mode 2 — OCR automatique (à développer)

Lit les numéros directement sur les crops de maillots, avec vote sur 30 frames.
Précision cible : > 80% sur frames nettes.

**Lancer l'OCR :**

```bash
# Sur la machine, après analyse Phase 4 :
python3 ~/rugby-ai/scripts/ocr_jersey.py \
    --tracking ~/rugby-ai/data/outputs/MARMANDE-NANTES_5fps/tracks.json \
    --video ~/rugby-videos/MARMANDE-NANTES_5fps.mp4 \
    --output ~/rugby-ai/data/outputs/MARMANDE-NANTES_5fps/players.json
```

Durée estimée : **75 secondes** (traite uniquement les 5 premières minutes de vidéo).

> Script OCR non encore créé — voir [Roadmap Phase 5](ROADMAP-IA.md#phase-5--reconnaissance-des-numéros-de-maillot).

---

### Résultat attendu

```
n°10  → heatmap : milieu du terrain, côté droit 68%
n°4   → distance : 7.2 km, 3 sprints > 20 km/h
n°9   → zone de jeu : 40% ruck, 30% côté ouvert
```

---

## 7. Résolution de problèmes rapide

| Symptôme | Solution rapide |
|----------|----------------|
| CVAT inaccessible | `systemctl --user restart cvat` |
| Grafana vide (No data) | Vérifier datasource Prometheus |
| Runner hors ligne | **Provision Machine** → relance automatique |
| SSH refusé | Workflow **Ajouter clé SSH Windows** |
| Podman corrompu | `loginctl enable-linger $USER` puis redémarrer |

→ Dépannage complet avec commandes détaillées : **[Documentation section 14](DOCUMENTATION.md#14-dépannage)**
