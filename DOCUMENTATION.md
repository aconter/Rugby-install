# Rugby AI Bootstrap — Documentation complète

> **Pour qui ?** Un débutant qui n'a jamais touché à Ansible, Podman ou GitHub Actions.  
> **Objectif :** Comprendre comment une machine AlmaLinux est provisionnée automatiquement, de zéro jusqu'à CVAT, Grafana et la supervision complète.

---

## Table des matières

1. [Vue d'ensemble](#1-vue-densemble)
2. [Prérequis](#2-prérequis)
3. [Structure du projet](#3-structure-du-projet)
4. [Les Workflows GitHub Actions](#4-les-workflows-github-actions)
5. [Ansible — concepts de base](#5-ansible--concepts-de-base)
6. [Les rôles Ansible détaillés](#6-les-rôles-ansible-détaillés)
7. [Podman rootless — comment ça marche](#7-podman-rootless--comment-ça-marche)
8. [CVAT — déploiement détaillé](#8-cvat--déploiement-détaillé)
9. [Sécurité](#9-sécurité)
10. [Monitoring — Prometheus & Grafana](#10-monitoring--prometheus--grafana)
11. [MinIO — Stockage objet S3](#11-minio--stockage-objet-s3)
12. [MLflow — Tracking des expériences IA](#12-mlflow--tracking-des-expériences-ia)
13. [SELinux — pourquoi et comment](#13-selinux--pourquoi-et-comment)
14. [Dépannage](#14-dépannage)

---

## 1. Vue d'ensemble

### Qu'est-ce que ce projet ?

Ce projet permet de **préparer automatiquement une machine Linux** pour faire de l'analyse vidéo de rugby avec l'IA :
- Détecter les joueurs et le ballon avec **YOLOv8**
- Annoter des vidéos avec **CVAT** (outil d'annotation)
- Entraîner un modèle sur les annotations
- Superviser toute l'infrastructure avec **Prometheus + Grafana**

Tout est automatisé : un seul clic sur GitHub suffit pour installer l'intégralité de l'environnement.

### Architecture globale

```mermaid
graph TB
    subgraph Windows["💻 Windows (ton PC)"]
        Browser["🌐 Navigateur\nCVAT :8080 | Grafana :8080/grafana"]
        GH["🐙 GitHub\nrepository"]
    end

    subgraph AlmaLinux["🖥️ AlmaLinux 9 ou 10"]
        Runner["⚙️ GitHub Actions Runner"]
        Ansible["📋 Ansible"]

        subgraph Podman["🐋 Podman rootless"]
            CVAT["CVAT :8080\n(annotation vidéo)"]
            Pipeline["rugby-ai/pipeline\n(YOLOv8)"]
            MinIO["MinIO :9000/:9001\n(stockage S3)"]
            MLflow["MLflow :5000\n(tracking IA)"]

            subgraph Monitoring["📊 Monitoring"]
                Prometheus["Prometheus :9090"]
                Grafana["Grafana :3000"]
                NodeExp["Node Exporter :9100"]
                PodmanExp["Podman Exporter :9101"]
                Blackbox["Blackbox Exporter :9115"]
                Fail2banExp["Fail2ban Exporter :9191"]
            end
        end

        subgraph Security["🔒 Sécurité"]
            Fail2ban["fail2ban"]
            SSH["SSH durci"]
            AutoMAJ["MAJ auto\n(security-update.timer)"]
        end
    end

    GH -->|"Déclenche workflow"| Runner
    Runner -->|"Exécute"| Ansible
    Browser -->|"Accède"| CVAT
    Browser -->|"Supervise"| Grafana
    Browser -->|"Stockage"| MinIO
    Browser -->|"Expériences"| MLflow
    Pipeline -->|"Upload résultats"| MinIO
    Pipeline -->|"Log métriques"| MLflow
```

---

## 2. Prérequis

### Sur la machine AlmaLinux

| Élément | Version | Rôle |
|---------|---------|------|
| AlmaLinux | 9.x ou 10.x | OS hôte |
| Podman | 5.6+ | Moteur de conteneurs |
| Python | 3.12 | Runtime IA |
| Ansible | core | Outil d'automatisation |

### Secrets GitHub

| Secret | Valeur |
|--------|--------|
| `RUGBY_GIT_SSH_PRIVATE_KEY` | Clé SSH privée de la machine (pour cloner rugby-ai) |

### Ports utilisés

| Port | Service | Exposition |
|------|---------|------------|
| 22 | SSH | Public (VPS) / local |
| 8080 | CVAT + Grafana (`/grafana`) | Public (VPS) / local |
| 5000 | MLflow UI | **localhost uniquement** |
| 9000 | MinIO API S3 | **localhost uniquement** |
| 9001 | MinIO Console | **localhost uniquement** |
| 9090 | Prometheus | **localhost uniquement** |
| 9100 | Node Exporter | **localhost uniquement** |
| 9101 | Podman Exporter | **localhost uniquement** |
| 9115 | Blackbox Exporter | **localhost uniquement** |
| 9191 | Fail2ban Exporter | **localhost uniquement** |

> Sur VPS : seuls les ports 22 et 8080 sont ouverts dans firewalld.
> Grafana est accessible via Traefik sur `http://<IP>:8080/grafana` (pas de port 3000 public).
> Pour accéder aux ports internes depuis ton PC : `ssh -L 9090:localhost:9090 user@<IP>`

---

## 3. Structure du projet

```
rugby-ai-bootstrap/
├── .github/
│   └── workflows/
│       ├── provision.yml        ← Provisionner une machine complète
│       ├── analyze.yml          ← Analyser une vidéo (YOLOv8)
│       ├── preannotate.yml      ← Pré-annoter une vidéo pour CVAT
│       ├── update.yml           ← Mettre à jour la machine
│       ├── backup-cvat.yml      ← Sauvegarder les annotations CVAT
│       ├── add-ssh-key.yml      ← Ajouter une clé SSH Windows
│       ├── lint.yml             ← Vérifier la qualité du code
│       └── reinstall-runner.yml ← Réparer le runner si KO
│
├── ansible/
│   ├── site.yml                 ← Point d'entrée Ansible
│   ├── inventory/
│   │   └── localhost.ini
│   ├── group_vars/
│   │   └── all.yml              ← Variables globales
│   └── roles/
│       ├── system/              ← Packages OS
│       ├── ssh_keys/            ← Clés SSH
│       ├── podman/              ← Moteur de conteneurs
│       ├── repos/               ← Dépôts git (rugby-ai)
│       ├── images/              ← Build images pipeline/dashboard
│       ├── runner/              ← GitHub Actions runner
│       ├── security/            ← fail2ban, SSH, mises à jour auto
│       ├── monitoring/          ← Prometheus, Grafana, exporters
│       ├── verify/              ← Tests de vérification
│       ├── cvat/                ← Outil d'annotation vidéo (optionnel)
│       ├── minio/               ← Stockage objet S3 (optionnel)
│       └── mlflow/              ← Tracking expériences IA (optionnel)
│
├── containers/
│   ├── Containerfile.pipeline   ← Image YOLOv8 + PyTorch + ffmpeg
│   └── Containerfile.dashboard  ← Image dashboard stats
│
└── grafana-dashboards/
    └── podman-containers.json   ← Dashboard Grafana complet
```

---

## 4. Les Workflows GitHub Actions

### 4.1 Provision Machine (`provision.yml`)

**Quand l'utiliser :** Installation initiale ou réinstallation complète.

**Paramètres :**

| Paramètre | Description |
|-----------|-------------|
| `grafana_password` | Mot de passe admin Grafana |
| `is_vps` | Active sécurité renforcée (firewall drop, pas de mDNS, /tmp noexec) |
| `ssh_allowed_users` | Restreint SSH à ces users (ex: `antoine louis`) |
| `install_cvat` | Installer CVAT ? |
| `cvat_password` | Mot de passe admin CVAT |
| `install_minio` | Installer MinIO (stockage S3) ? |
| `install_mlflow` | Installer MLflow (tracking IA) ? |

**Rôles exécutés dans l'ordre :**

```
system → ssh_keys → podman → repos → images → runner → security → monitoring → verify → [cvat]
```

> **Sécurité :** La clé SSH privée est écrite dans `/tmp` avec `chmod 600` et supprimée en fin de job (`if: always()`).

---

### 4.2 Analyser une vidéo (`analyze.yml`)

**Quand l'utiliser :** Pour lancer la détection YOLOv8 sur un match.

**Paramètres :**

| Paramètre | Défaut | Description |
|-----------|--------|-------------|
| `video` | — | Nom du fichier dans `~/rugby-videos/` |
| `mode` | `track` | `detect` ou `track` (avec IDs) |
| `fps` | `5` | Frames par seconde à analyser |
| `model` | `yolov8n.pt` | Modèle YOLO |
| `classes` | `0 32` | Classes à détecter (0=joueur, 32=ballon) |
| `no_video` | coché | Ne pas générer la vidéo annotée |
| `export_json` | coché | Exporter les détections en JSON |
| `upload_minio` | décoché | Uploader vidéo + JSON vers MinIO après analyse |

**Résultats dans `~/rugby-ai/data/outputs/` :**
- `<video>_track_results.json` — positions joueurs par frame
- `<video>_track_annotated.mp4` — vidéo annotée (si `no_video` décoché)

**Durées estimées (vidéo 95 min) :**

| FPS | Durée |
|-----|-------|
| 50fps (original) | ~12 heures |
| 5fps | ~1h15 |
| 2fps | ~30 min |

> **ffmpeg :** L'image pipeline utilise un binaire ffmpeg statique (johnvansickle.com) pour supporter H.264 High Profile, absent des dépôts EL10.

---

### 4.3 Pré-annoter une vidéo (`preannotate.yml`)

**Quand l'utiliser :** Avant d'annoter dans CVAT — génère automatiquement les boîtes joueurs/ballon, tu ne fais que relabeler les équipes.

| Paramètre | Défaut | Description |
|-----------|--------|-------------|
| `video` | — | Nom du fichier dans `~/rugby-videos/` |
| `step` | `10` | Annoter 1 frame sur N (10 = rapide, 5 = plus précis) |
| `confidence` | `0.35` | Seuil de confiance (0.2 = plus de détections, 0.5 = moins de faux positifs) |
| `model` | `yolov8n.pt` | Modèle YOLOv8 (n=rapide, m=précis) |

**Résultat :** `~/rugby-ai/data/outputs/<video>_cvat.json`

**Workflow d'annotation assistée :**
1. Lancer **Pré-annoter une vidéo** → génère le JSON
2. Dans CVAT : **Task → Actions → Upload annotations → COCO 1.0**
3. Toutes les boîtes sont pré-remplies en `player_team1`
4. Changer uniquement `player_team1` → `player_team2` pour l'équipe adverse
5. Changer `player_team1` → `referee` pour les arbitres

> 10x plus rapide que l'annotation manuelle complète.

---

### 4.4 Mettre à jour la machine (`update.yml`)

**Quand l'utiliser :** Maintenir la machine à jour sans tout réinstaller.

| Option | Description |
|--------|-------------|
| `update_os` | Patches de sécurité OS |
| `update_images` | Rebuild l'image YOLOv8 pipeline |
| `update_cvat` | Mise à jour vers dernière version CVAT |
| `reboot` | Redémarre si nouveau kernel |

---

### 4.4 Sauvegarder CVAT (`backup-cvat.yml`)

**Quand l'utiliser :** Avant une réinstallation, ou manuellement.

- Dump PostgreSQL complet + export projets CVAT via API
- Sauvegarde dans `~/cvat-backups/` (conservée 28 jours)
- **Automatique chaque dimanche à 3h du matin**

> **Important :** Les volumes Podman survivent à un `provision.yml` normal. Seuls `podman-compose down -v`, `podman volume prune` ou `podman system reset` les détruisent.

---

### 4.5 Ajouter une clé SSH (`add-ssh-key.yml`)

**Quand l'utiliser :** Après le premier provisioning qui durcit SSH (plus de mot de passe).

Coller la clé publique Windows (`~/.ssh/id_ed25519.pub`) dans le champ `public_key`.

---

### 4.6 Lint & Validate (`lint.yml`)

Automatique à chaque push. Vérifie : ansible-lint, shellcheck, hadolint.

---

### 4.7 Reinstall Runner (`reinstall-runner.yml`)

Uniquement si le runner tombe. Se connecte en SSH depuis GitHub cloud pour le réparer.

---

## 5. Ansible — concepts de base

### Vocabulaire

| Terme | Définition |
|-------|-----------|
| **Playbook** | Le script principal (`site.yml`) |
| **Rôle** | Un groupe de tâches pour un sujet précis |
| **Tâche** | Une action élémentaire |
| **Inventaire** | La liste des machines cibles |
| **Variables** | Valeurs paramétrables |
| **Tag** | Étiquette pour exécuter sélectivement |

**Idempotence :** si tu lances le playbook 10 fois, le résultat est toujours le même.

Ansible tourne **directement sur la machine** (pas via SSH) :
```ini
[local]
localhost ansible_connection=local
```

---

## 6. Les rôles Ansible détaillés

### 6.1 Rôle `system` — Packages OS

Installe : `python3.12`, `git`, `curl`, `gcc`, `cmake`, `mesa-libGL`, `ffmpeg` (non bloquant si conflit EL10).

---

### 6.2 Rôle `ssh_keys` — Clés SSH

Dépose la clé SSH privée (`RUGBY_GIT_SSH_PRIVATE_KEY`) pour cloner les repos GitHub privés.

---

### 6.3 Rôle `podman` — Moteur de conteneurs

Configure Podman en mode **rootless** : subuid/subgid, socket API compatible Docker, `loginctl enable-linger`.

---

### 6.4 Rôle `repos` — Dépôts Git

Clone `rugby-ai` → `~/rugby-ai/`. Crée les dossiers :
- `~/rugby-videos/` — vidéos brutes
- `~/rugby-ai/data/outputs/` — résultats détection
- `~/rugby-ai/models/` — modèles entraînés

---

### 6.5 Rôle `images` — Build des images

Construit localement `rugby-ai/pipeline:latest` et `rugby-ai/dashboard:latest`.

**Containerfile.pipeline installe :** Python 3.12, ffmpeg statique (H.264), PyTorch, OpenCV, Ultralytics YOLO, ByteTrack.

---

### 6.6 Rôle `runner` — GitHub Actions Runner

Installe le démon qui écoute les jobs. Corrige SELinux (`bin_t`) pour l'exécution depuis `/home`.

---

### 6.7 Rôle `security` — Sécurité

**Mesures de base (local et VPS) :**

| Mesure | Configuration |
|--------|--------------|
| `PermitRootLogin` | no |
| `PasswordAuthentication` | no |
| `MaxAuthTries` | 3 |
| `LoginGraceTime` | 30s |
| fail2ban bantime | 86400s (24h sur VPS) |
| fail2ban maxretry | 3 tentatives |
| SELinux | enforcing vérifié au boot |
| auditd | activé |
| Core dumps | désactivés |
| umask | 027 |
| Mises à jour auto | `dnf upgrade --security` chaque dimanche |

**Mesures supplémentaires si `is_vps=true` :**

| Mesure | Détail |
|--------|--------|
| firewalld zone=drop | Tout bloqué sauf 22, 8080 (Grafana via /grafana Traefik) |
| /tmp noexec | Empêche l'exécution depuis /tmp |
| Services désactivés | bluetooth, cups, avahi, rpcbind |
| AllowUsers SSH | Restreint aux users définis dans `ssh_allowed_users` |

**Sysctl hardening (tous) :**
- SYN cookies (protection flood)
- Blocage ICMP redirects (man-in-the-middle)
- Anti IP spoofing (rp_filter)
- Pas de source routing

**Podman hardening (tous les containers) :**
- `--security-opt no-new-privileges`
- `--cap-drop=ALL` + caps minimaux
- `--memory` et `--pids-limit` par container
- `/etc/containers/containers.conf` : no-new-privileges global

> **Après le premier provisioning :** la connexion SSH par mot de passe est désactivée. Utiliser le workflow **Ajouter une clé SSH** pour ajouter sa clé publique.

---

### 6.8 Rôle `monitoring` — Supervision complète

Déploie 6 services de monitoring comme services systemd utilisateur :

```mermaid
graph LR
    NodeExp["Node Exporter :9100\nCPU, RAM, disque, réseau"] --> Prometheus
    PodmanExp["Podman Exporter :9101\nConteneurs CPU/RAM/état"] --> Prometheus
    Blackbox["Blackbox Exporter :9115\nHTTP + TCP probes"] --> Prometheus
    Fail2banExp["Fail2ban Exporter :9191\nIPs bannies"] --> Prometheus
    Prometheus["Prometheus :9090\nBase de données métriques"] --> Grafana["Grafana :8080/grafana\nDashboard visualisation\n(via Traefik CVAT)"]
```

**Services supervisés et alertes :**

| Service | Alerte si... |
|---------|-------------|
| Disque | < 15% libre |
| RAM | > 90% utilisée |
| CPU | > 85% pendant 10 min |
| CVAT API | Ne répond pas (HTTP) |
| cvat_server/ui/db/traefik | Conteneur arrêté |
| GitHub Runner | Service offline |
| fail2ban | > 10 IPs bannies |
| SSH | Port 22 inaccessible |

**Accès Grafana :**
- URL : `http://<IP>:8080/grafana`
- Login : `admin` / mot de passe défini dans le workflow `grafana_password`
- Dashboard importé automatiquement : `grafana-dashboards/podman-containers.json`

> **Pourquoi `/grafana` et pas `:3000` ?**
> Les réseaux avec filtrage strict (entreprises, FAI) bloquent les ports non-standard.
> Grafana tourne derrière Traefik (déjà public sur :8080 pour CVAT) via le path `/grafana`.
> `GF_SERVER_SERVE_FROM_SUB_PATH=true` gère le préfixe nativement — pas de stripprefix
> Traefik (qui crée une boucle de redirections infinies).

**Notes importantes sur les permissions :**
- `prometheus-data/` doit appartenir à UID 65534 (nobody) → `podman unshare chown -R 65534:65534 ~/monitoring/prometheus-data`
- `grafana-data/` doit appartenir à UID 472 (grafana) → `podman unshare chown -R 472:472 ~/monitoring/grafana-data`
- Le socket Podman nécessite `chmod 666` avant podman-exporter (géré par `ExecStartPre`)
- Cockpit (port 9090) entre en conflit avec Prometheus → `sudo systemctl disable --now cockpit.socket`

---

### 6.9 Rôle `verify` — Vérification finale

Vérifie : python3.12, git, podman, images pipeline/dashboard, imports Python (torch, cv2, ultralytics).

---

### 6.10 Rôle `cvat` — Outil d'annotation vidéo

Déploie CVAT v2.18.0 (~15 services). Points critiques :
- `loginctl enable-linger` en premier (conteneurs survivent à la fermeture SSH)
- `CVAT_HOST` = IP réelle de la machine (pas `0.0.0.0`)
- Volume `cvat_share` monté sur `~/rugby-videos` → accessible dans **Connected file share**
- Path dans le conteneur : `/home/django/share`

---

## 7. Podman rootless — comment ça marche

### loginctl enable-linger

Sans linger, les conteneurs s'arrêtent quand la session SSH se ferme. Avec linger, le systemd utilisateur reste actif en permanence.

> **Règle critique :** `loginctl enable-linger` doit être activé **AVANT** de démarrer des conteneurs.

### Podman socket

```
/run/user/1000/podman/podman.sock  →  API Docker-compatible
```

Utilisé par Traefik (CVAT) et le Podman Exporter (monitoring).

### subuid/subgid — mapping d'UIDs

```
antoine: 100000-165535
```

Permet à un conteneur de simuler root (UID 0) sans l'être vraiment sur l'hôte.

---

## 8. CVAT — déploiement détaillé

### Architecture

CVAT = ~15 services : Traefik (reverse proxy), cvat_ui (React), cvat_server (Django API), cvat_db (PostgreSQL), Redis ×2, workers ×4, OPA, Clickhouse, Vector.

### Connected file share

Pour importer des vidéos directement depuis CVAT sans upload manuel :

1. Le volume `cvat_share` est monté sur `~/rugby-videos` (hôte) → `/home/django/share` (conteneur)
2. Dans CVAT : **Create task → Select files → Connected file share**
3. Les vidéos déposées dans `~/rugby-videos/` apparaissent automatiquement

> **Vérification :** `podman exec cvat_server ls /home/django/share`

### Traefik et CVAT_HOST

`CVAT_HOST` doit être l'IP réelle de la machine. `0.0.0.0` ne fonctionne pas car Traefik fait une correspondance exacte dans `Host()`.

---

## 9. Sécurité

> Détail complet des mesures → [section 6.7 Rôle security](#67-rôle-security--sécurité)

### Accès réseau

**VPS (IP publique) :**
```
ssh antoine@<IP>
http://<IP>:8080          → CVAT
http://<IP>:8080/grafana  → Grafana (via Traefik)
```

**Machine locale (mDNS activé, is_vps=false) :**
```
ssh antoine@<hostname>.local
http://<hostname>.local:8080
http://<hostname>.local:3000
```

> mDNS (Avahi) est désactivé automatiquement si `is_vps=true`.

### Premier accès après provisioning

Le provisioning désactive l'auth SSH par mot de passe.
→ Utiliser le workflow **Ajouter clé SSH Windows** avec `~/.ssh/id_ed25519.pub`

### Commandes utiles sécurité

```bash
sudo fail2ban-client status sshd          # IPs bannies
sudo journalctl -u fail2ban --since "1h ago"
sudo journalctl -t security-update        # MAJ appliquées
sudo ausearch -m avc -ts recent           # Refus SELinux
getenforce                                # Vérifier SELinux
```

---

## 10. Monitoring — Prometheus & Grafana

### Stack complète

```
Node Exporter    → métriques système (CPU, RAM, disque, réseau, systemd)
Podman Exporter  → métriques conteneurs (état, RAM, CPU, réseau)
Blackbox Exporter→ probes HTTP (CVAT, Grafana) et TCP (SSH)
Fail2ban Exporter→ nombre d'IPs bannies par jail
Prometheus       → collecte et stocke (90 jours, ~150MB RAM idle)
Grafana          → visualisation et alertes
```

### Configuration Prometheus

- Scrape interval : 30s
- Rétention : 90 jours
- TSDB max block : 72h (optimisé RAM)
- Config : `~/monitoring/config/prometheus.yml`
- Règles alertes : `~/monitoring/config/rules/prometheus.rules.yml`

### Importer le dashboard

Le dashboard est importé automatiquement par l'auto-déploiement à chaque push.
Pour forcer manuellement :
```bash
curl -s -X POST http://admin:<mot_de_passe>@localhost:8080/grafana/api/dashboards/import \
  -H "Content-Type: application/json" \
  -d @grafana-dashboards/podman-containers.json
```

Le fichier `grafana-dashboards/podman-containers.json` du repo contient le dashboard complet avec 3 sections :
- **Services Critiques** : SSH, CVAT API, Grafana, Runner, fail2ban, conteneurs CVAT
- **Système Hôte** : CPU, RAM, disque, réseau, I/O
- **Conteneurs Podman** : état, RAM, CPU, réseau par conteneur

### Résolution des problèmes de permissions

```bash
# Prometheus ne démarre pas (permission denied sur prometheus-data)
podman unshare chown -R 65534:65534 ~/monitoring/prometheus-data

# Grafana ne démarre pas (not writable)
podman unshare chown -R 472:472 ~/monitoring/grafana-data

# Prometheus port 9090 occupé par Cockpit
sudo systemctl disable --now cockpit.socket

# Podman exporter (permission denied sur socket)
chmod 666 /run/user/$(id -u)/podman/podman.sock
# (automatique via ExecStartPre dans le service)
```

### Alertes configurées

| Alerte | Condition | Sévérité |
|--------|-----------|----------|
| DiskPresquePlein | < 15% libre | critical |
| DiskCritique | < 5% libre | critical |
| RAMElevee | > 90% | warning |
| CPUEleve | > 85% pendant 10 min | warning |
| CVATAPIDown | probe HTTP échoue | critical |
| RunnerDown | service systemd inactif | critical |
| Fail2BanDown | service arrêté | critical |
| Fail2BanBansEleves | > 10 IPs bannies | warning |
| SSHDown | probe TCP échoue | critical |

---

## 11. MinIO — Stockage objet S3

### Pourquoi MinIO ?

Sans MinIO, les vidéos et résultats JSON sont sur le filesystem local : fragiles, non versionnés, inaccessibles depuis GitHub Actions. MinIO expose une API 100% compatible S3 → les mêmes commandes `aws s3 cp` fonctionnent.

### Déploiement

MinIO est un rôle **optionnel**, activé via le workflow **Provision Machine** en cochant `install_minio`.

```
Ansible role: minio
  → ~/minio-data/          (données persistantes)
  → Service systemd: minio.service
  → Ports: 9000 (API S3) | 9001 (Console web)
```

### Accès

| Interface | URL |
|-----------|-----|
| Console web | `http://<IP_ou_hostname>:9001` |
| API S3 | `http://<IP_ou_hostname>:9000` |
| Login | `minioadmin` / `minioadmin123` |

### Buckets créés automatiquement

| Bucket | Contenu |
|--------|---------|
| `videos-brutes` | Vidéos MP4 des matchs |
| `tracking-results` | JSON de détection/tracking YOLOv8 |
| `models` | Modèles `.pt` entraînés (artefacts MLflow) |

### Upload depuis le workflow analyze

Cocher `upload_minio` dans le workflow **Analyser une vidéo** pour uploader automatiquement après l'analyse :
- Vidéo source → bucket `videos-brutes`
- Fichiers JSON → bucket `tracking-results`

### Utilisation depuis du code Python

```python
import boto3

s3 = boto3.client(
    "s3",
    endpoint_url="http://localhost:9000",
    aws_access_key_id="minioadmin",
    aws_secret_access_key="minioadmin123",
)

# Upload un résultat
s3.upload_file("output.json", "tracking-results", "match1_results.json")

# Lister les vidéos
for obj in s3.list_objects(Bucket="videos-brutes")["Contents"]:
    print(obj["Key"])
```

### Commandes utiles

```bash
# Vérifier l'état
systemctl --user status minio

# Créer un bucket manuellement
podman run --rm --net=host --entrypoint /bin/sh quay.io/minio/mc:latest \
  -c "mc alias set local http://localhost:9000 minioadmin minioadmin123 && \
      mc mb local/mon-bucket"

# Lister le contenu
podman run --rm --net=host --entrypoint /bin/sh quay.io/minio/mc:latest \
  -c "mc alias set local http://localhost:9000 minioadmin minioadmin123 && \
      mc ls local/tracking-results"
```

> **Permissions :** MinIO tourne en UID 1000 dans le conteneur. Le rôle Ansible applique automatiquement `podman unshare chown -R 1000:1000 ~/minio-data/`.

---

## 12. MLflow — Tracking des expériences IA

### Pourquoi MLflow ?

Sans MLflow, quand tu entraînes plusieurs variantes de ton modèle YOLO (différents hyperparamètres, différents datasets), impossible de savoir quelle config a donné le meilleur mAP. MLflow enregistre tout automatiquement et permet de comparer visuellement.

### Déploiement

MLflow est un rôle **optionnel**, activé via le workflow **Provision Machine** en cochant `install_mlflow`.

> **Prérequis :** MinIO doit être installé (`install_minio` coché) — MLflow stocke les artefacts (modèles `.pt`) dans le bucket `models` de MinIO.

```
Ansible role: mlflow
  → ~/mlflow-data/mlflow.db   (base SQLite des runs)
  → Artefacts → MinIO bucket "models"
  → Service systemd: mlflow.service (démarre après minio.service)
  → Port: 5000
```

### Accès

| Interface | URL |
|-----------|-----|
| UI MLflow | `http://<IP_ou_hostname>:5000` |

### Intégration dans le code d'entraînement

Ajouter ces 3 lignes dans le script d'entraînement YOLO (`rugby-ai/` repo) :

```python
import mlflow

mlflow.set_tracking_uri("http://localhost:5000")
mlflow.set_experiment("yolov8-rugby")

with mlflow.start_run(run_name="yolov8n-ep100-bs16"):
    # Paramètres
    mlflow.log_params({
        "model": "yolov8n",
        "epochs": 100,
        "batch_size": 16,
        "img_size": 640,
    })

    # ... entraînement YOLO ...
    results = model.train(...)

    # Métriques
    mlflow.log_metrics({
        "mAP50": results.box.map50,
        "mAP50-95": results.box.map,
        "precision": results.box.p.mean(),
        "recall": results.box.r.mean(),
    })

    # Modèle enregistré dans MinIO/models/
    mlflow.log_artifact("runs/train/weights/best.pt")
```

### Ce que MLflow enregistre

| Donnée | Exemples |
|--------|---------|
| **Paramètres** | modèle, epochs, batch_size, img_size, augmentation |
| **Métriques** | mAP50, mAP50-95, precision, recall, loss |
| **Artefacts** | `best.pt`, `last.pt`, courbes d'entraînement |
| **Durée** | temps total d'entraînement |

### Comparer des runs

Depuis l'UI MLflow (`http://<IP_ou_hostname>:5000`) :
1. Sélectionner plusieurs runs
2. **Compare** → graphique mAP par epoch, tableau comparatif
3. Cliquer sur un run → télécharger le `best.pt`

### Commandes utiles

```bash
# Vérifier l'état
systemctl --user status mlflow

# Voir les runs depuis le terminal
podman exec mlflow mlflow runs list --experiment-name yolov8-rugby

# Redémarrer (si MinIO redémarre)
systemctl --user restart mlflow
```

---

## 13. Phase 5 — Reconnaissance des numéros de maillot

> Phase 5 est la **fonctionnalité centrale du produit commercial**.
> Elle transforme des IDs arbitraires (ID=3) en vrais numéros de maillot (n°10),
> rendant les rapports directement lisibles et exploitables par un coach.
> Phase 6 (stats) consomme ce mapping pour produire les heatmaps et distances par joueur nommé.

---

### Pourquoi c'est difficile

| Problème | Impact |
|---------|--------|
| Numéro = ~30×20 pixels dans l'image | Trop petit pour OCR générique |
| Flou de mouvement | Chiffres illisibles sur 80% des frames |
| Numéro dans le dos ou de face | Pas toujours visible |
| Joueurs superposés | Numéro caché |
| Éclairage variable (soleil, ombre) | Contraste insuffisant |

---

### Solution immédiate — Mapping manuel

Créer un fichier `players.json` une fois par match (15-30 min) :

```json
{
  "match": "MARMANDE-NANTES_5fps.mp4",
  "team1": { "3": 10, "7": 4, "12": 15, "1": 1 },
  "team2": { "5": 9,  "8": 1, "11": 7,  "2": 13 }
}
```

Clé = ID StrongSORT, valeur = numéro de maillot réel.

Chemin : `~/rugby-ai/data/outputs/<nom_match>/players.json`

---

### Solution automatique — OCR avec vote

**1. Extraction des crops joueurs**

```python
# Pour chaque frame trackée, extraire la zone numéro (milieu du dos)
x1, y1, x2, y2 = bbox
crop = frame[y1:y2, x1:x2]
h, w = crop.shape[:2]
number_zone = crop[int(h*0.3):int(h*0.7), int(w*0.2):int(w*0.8)]
```

**2. OCR sur les crops**

| Outil | Précision | Notes |
|-------|-----------|-------|
| **EasyOCR** | ⭐⭐ | Faux positifs fréquents |
| **PaddleOCR** | ⭐⭐⭐ | Meilleure sur petits textes |
| **Modèle custom** | ⭐⭐⭐⭐ | Entraîné sur crops rugby |

```python
import easyocr
reader = easyocr.Reader(['en'])
result = reader.readtext(number_zone, allowlist='0123456789')
# → [([[x,y],[x,y]], '10', 0.92)]
```

**3. Vote sur 30 frames** (robustesse)

```python
votes = {}  # {player_id: {numéro: nb_votes}}
for player_id, crop in detections:
    number = ocr_read(crop)
    if number and confidence > 0.7:
        votes[player_id][number] = votes[player_id].get(number, 0) + 1
final_mapping = {pid: max(v, key=v.get) for pid, v in votes.items()}
```

**4. Optimisation performance**

Traiter uniquement les **5 premières minutes** de vidéo (coup d'envoi = joueurs bien visibles) :
- 750 crops × 100ms = **75 secondes** sur CPU
- Évite de traiter les 28 000 frames du match entier

---

### Modèle custom (si OCR générique insuffisant)

Si EasyOCR/PaddleOCR ne sont pas assez précis (< 80%) :

1. **Annoter 500 crops de maillots dans CVAT** (label = numéro visible)
2. Fine-tuner un modèle de **classification 15 classes** (numéros 1 à 15)
3. Entraîner sur Vast.ai GPU (~30 min)

Structure dataset CVAT pour Phase 5 :
```
crops_maillots/
├── 1/   ← crops où numéro 1 est visible
├── 2/
├── ...
└── 15/
```

---

### Intégration Phase 6

Avec `players.json` disponible, toutes les stats Phase 6 utilisent les vrais numéros :

```
Avant : "ID=3  — 7.2 km parcourus — zone D"
Après : "n°10  — 7.2 km parcourus — 68% côté droit"
```

---

### Script OCR (à créer)

```
scripts/ocr_jersey.py
  --tracking  data/outputs/<match>/tracks.json
  --video     videos/<match>.mp4
  --output    data/outputs/<match>/players.json
  --minutes   5          ← traiter uniquement les 5 premières minutes
  --confidence 0.7       ← seuil confiance OCR
```

---

### Critères de succès Phase 5

- [ ] Mapping manuel disponible pour chaque match analysé
- [ ] OCR automatique : précision > 80% sur frames nettes
- [ ] Taux de reconnaissance > 60% sur l'ensemble du match
- [ ] Stats Phase 6 affichent les vrais numéros de maillot

---

## 14. SELinux — pourquoi et comment

SELinux est un contrôle d'accès obligatoire intégré au noyau. Problèmes rencontrés :

| Problème | Solution |
|---------|---------|
| Traefik ne lit pas le socket Podman | Module `podman-traefik-socket` via audit2allow |
| Runner ne s'exécute pas depuis ~/home | `restorecon` avec type `bin_t` |
| Node Exporter — relabel `/` interdit | Supprimer `:z` sur le volume racine |
| Podman Exporter — socket permission denied | `chmod 666` sur le socket + `ExecStartPre` |

```bash
# Voir les refus récents
sudo ausearch -m avc -ts recent

# Générer un module depuis les refus
sudo ausearch -m avc -ts recent | sudo audit2allow -M mon-module
sudo semodule -i mon-module.pp
```

---

## 15. Dépannage

### Podman en état corrompu

```bash
pkill -9 -f podman 2>/dev/null; sleep 2
rm -rf /run/user/$(id -u)/containers/ /run/user/$(id -u)/libpod/
podman system reset --force
```

### CVAT inaccessible

```bash
systemctl --user restart cvat
# Si 404 sur l'interface :
podman restart traefik
```

### Services monitoring KO

```bash
# Vérifier l'état
systemctl --user status node-exporter prometheus podman-exporter --no-pager

# Redémarrer tout le monitoring
systemctl --user restart node-exporter prometheus podman-exporter \
  blackbox-exporter fail2ban-exporter

# Grafana : c'est un conteneur dans le stack CVAT
cd ~/cvat && podman-compose restart grafana
# Ou tester l'accès :
curl -s http://localhost:8080/grafana/api/health
```

### Runner hors ligne

Relancer le workflow **Provision Machine** — le rôle runner est rejoué automatiquement.

### Mot de passe CVAT oublié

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

### Tableau récapitulatif

| Symptôme | Solution |
|----------|---------|
| SSH refusé (permission denied publickey) | Workflow **Ajouter clé SSH Windows** |
| CVAT inaccessible | `systemctl --user restart cvat` |
| Connected file share vide | `podman exec cvat_server ls /home/django/share` |
| Prometheus port 9090 occupé | `sudo systemctl disable --now cockpit.socket` |
| Grafana No data | Vérifier datasource + `podman unshare chown` data dirs |
| Runner hors ligne | Provision avec tag `runner` |
| Podman corrompu | `loginctl enable-linger $USER && systemctl --user start podman.socket` |
| MinIO permission denied sur données | `podman unshare chown -R 1000:1000 ~/minio-data/` |
| MinIO buckets absents | Relancer provision tag `minio` ou créer via mc |
| MLflow "connection refused" sur MinIO | Vérifier que `minio.service` est actif avant de démarrer mlflow |
| MLflow artefacts non uploadés | Vérifier bucket `models` dans console MinIO :9001 |

---

## Récapitulatif — Du code au système opérationnel

```mermaid
flowchart LR
    A["Push GitHub"] --> B["Lint validation"]
    B --> C["Run Provision Machine"]
    C --> D["system + podman\n+ images + runner"]
    D --> E["security\nfail2ban + SSH"]
    E --> F["monitoring\nPrometheus + Grafana"]
    F --> G["verify + cvat\n+ minio + mlflow"]
    G --> H["CVAT :8080 | Grafana :8080/grafana\nMinIO :9001 | MLflow :5000\nSupervisés + Sécurisés"]
```

**Temps total from scratch :** ~20-30 min
