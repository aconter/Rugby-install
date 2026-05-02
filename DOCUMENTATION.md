# Rugby AI Bootstrap — Documentation complète

> **Pour qui ?** Un débutant qui n'a jamais touché à Ansible, Podman ou GitHub Actions.  
> **Objectif :** Comprendre comment une machine AlmaLinux est provisionnée automatiquement, de zéro jusqu'à CVAT accessible dans le navigateur.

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
9. [SELinux — pourquoi et comment](#9-selinux--pourquoi-et-comment)
10. [Dépannage](#10-dépannage)

---

## 1. Vue d'ensemble

### Qu'est-ce que ce projet ?

Ce projet permet de **préparer automatiquement une machine Linux** pour faire de l'analyse vidéo de rugby avec l'IA :
- Détecter les joueurs et le ballon avec **YOLOv8**
- Annoter des vidéos avec **CVAT** (outil d'annotation)
- Entraîner un modèle sur les annotations

Tout est automatisé : un seul clic sur GitHub suffit pour installer l'intégralité de l'environnement.

### Architecture globale

```mermaid
graph TB
    subgraph Windows["💻 Windows (ton PC)"]
        Browser["🌐 Navigateur\nhttp://192.168.1.26:8080"]
        GH["🐙 GitHub\nrepository"]
    end

    subgraph AlmaLinux["🖥️ AlmaLinux 10.1 (192.168.1.26)"]
        Runner["⚙️ GitHub Actions Runner\n(écoute les jobs)"]
        Ansible["📋 Ansible\n(configure la machine)"]

        subgraph Podman["🐋 Podman rootless"]
            CVAT["CVAT\n(annotation vidéo)"]
            Pipeline["rugby-ai/pipeline\n(YOLOv8 + PyTorch)"]
            Dashboard["rugby-ai/dashboard\n(statistiques)"]
        end
    end

    GH -->|"1 - Déclenche le workflow"| Runner
    Runner -->|"2 - Exécute"| Ansible
    Ansible -->|"3 - Configure"| Podman
    Browser -->|"4 - Accède à CVAT"| CVAT
```

### Flux d'exécution complet

```mermaid
sequenceDiagram
    participant Dev as 👤 Toi (Windows)
    participant GH as 🐙 GitHub Actions
    participant Runner as ⚙️ Runner (AlmaLinux)
    participant Ansible as 📋 Ansible
    participant Machine as 🖥️ AlmaLinux

    Dev->>GH: Clique "Run workflow"
    GH->>Runner: Envoie le job
    Runner->>Ansible: ansible-playbook site.yml
    Ansible->>Machine: Rôle system (packages)
    Ansible->>Machine: Rôle podman (conteneurs)
    Ansible->>Machine: Rôle images (build YOLOv8)
    Ansible->>Machine: Rôle cvat (outil annotation)
    Machine-->>Dev: CVAT accessible sur :8080
```

---

## 2. Prérequis

### Sur la machine AlmaLinux

| Élément | Version | Rôle |
|---------|---------|------|
| AlmaLinux | 10.1 | OS hôte |
| Podman | 5.6+ | Moteur de conteneurs |
| Python | 3.12 | Runtime IA |
| Ansible | core | Outil d'automatisation |

### Sur GitHub

| Élément | Où le configurer |
|---------|-----------------|
| `RUGBY_GIT_SSH_PRIVATE_KEY` | Settings → Secrets → Actions |
| `DEPLOY_SSH_PRIVATE_KEY` | Settings → Secrets → Actions |
| Self-hosted runner | Settings → Actions → Runners |

### Réseau

La machine doit être accessible depuis Windows sur le même réseau local.  
IP fixe recommandée : `192.168.1.26`

---

## 3. Structure du projet

```
rugby-ai-bootstrap/
├── .github/
│   └── workflows/
│       ├── provision.yml        ← Provisionner une machine complète
│       ├── build-images.yml     ← Rebuilder les images Docker
│       ├── lint.yml             ← Vérifier la qualité du code
│       └── reinstall-runner.yml ← Réparer le runner si KO
│
├── ansible/
│   ├── site.yml                 ← Point d'entrée Ansible
│   ├── inventory/
│   │   └── localhost.ini        ← Inventaire (la machine cible)
│   ├── group_vars/
│   │   └── all.yml              ← Variables globales
│   └── roles/
│       ├── system/              ← Packages OS
│       ├── ssh_keys/            ← Clés SSH
│       ├── podman/              ← Moteur de conteneurs
│       ├── repos/               ← Dépôts git (rugby-ai)
│       ├── images/              ← Build images pipeline/dashboard
│       ├── runner/              ← GitHub Actions runner
│       ├── verify/              ← Tests de vérification
│       └── cvat/                ← Outil d'annotation vidéo
│
├── containers/
│   ├── Containerfile.pipeline   ← Image YOLOv8 + PyTorch + OpenCV
│   └── Containerfile.dashboard  ← Image dashboard stats
│
├── requirements-pipeline.txt    ← Dépendances Python pipeline
└── requirements-dashboard.txt   ← Dépendances Python dashboard
```

---

## 4. Les Workflows GitHub Actions

### Qu'est-ce qu'un workflow ?

Un workflow est un **script automatisé** déclenché par un événement sur GitHub (push, clic manuel…).  
Chaque workflow tourne sur un **runner** — ici ta machine AlmaLinux qui écoute en permanence.

```mermaid
flowchart LR
    A["🖱️ Tu cliques\nRun workflow"] --> B["GitHub Actions\nenvoie le job"]
    B --> C["Runner sur\nAlmaLinux reçoit"]
    C --> D["Exécute les\nsteps du workflow"]
    D --> E["✅ Succès\nou ❌ Erreur"]
```

---

### 4.1 Provision Machine (`provision.yml`)

**Quand l'utiliser :** Installation initiale ou réinstallation complète d'une machine.

**Paramètres disponibles :**

| Paramètre | Type | Description |
|-----------|------|-------------|
| `tags` | texte | Rôles à jouer (vide = tous sauf cvat) |
| `install_cvat` | case à cocher | Installer CVAT ? |
| `cvat_password` | texte | Mot de passe admin CVAT |

**Ce qui se passe en détail :**

```mermaid
flowchart TD
    A["▶️ Run workflow"] --> B["Checkout du code"]
    B --> C["Installer Ansible"]
    C --> D["Préparer clé SSH\n→ /tmp/rugby_git_key.pem"]
    D --> E{install_cvat ?}
    E -->|Non| F["Tags: system,ssh_keys,\npodman,repos,images,\nrunner,verify"]
    E -->|Oui| G["Tags: ...+ cvat\n+ cvat_password"]
    F --> H["ansible-playbook site.yml"]
    G --> H
    H --> I["Nettoyer /tmp\n(clés SSH)"]
```

> **Sécurité :** La clé SSH privée est écrite dans `/tmp` avec `chmod 600` et supprimée en fin de job (`if: always()`), même en cas d'erreur.

---

### 4.2 Build & Push Images (`build-images.yml`)

**Quand l'utiliser :** Quand tu modifies le code Python du pipeline ou du dashboard.

**Ce qui se passe :**

```mermaid
flowchart LR
    A["Push sur main\nOU clic manuel"] --> B["Build pipeline\nubuntu-latest"]
    A --> C["Build dashboard\nubuntu-latest"]
    B --> D["Push vers\nghcr.io/aconter/\nrugby-ai-pipeline:latest"]
    C --> E["Push vers\nghcr.io/aconter/\nrugby-ai-dashboard:latest"]
```

Les images sont stockées dans le **GitHub Container Registry** (ghcr.io) et téléchargées lors du provisioning.

**Déclenchement automatique :** si tu modifies un fichier dans `containers/` ou `requirements-*.txt`, le build se lance tout seul.

---

### 4.3 Lint & Validate (`lint.yml`)

**Quand l'utiliser :** Automatiquement à chaque push/PR. Pas besoin de le lancer manuellement.

**3 vérifications en parallèle :**

```mermaid
flowchart TD
    A["Push / Pull Request"] --> B["ansible-lint\n(qualité Ansible)"]
    A --> C["shellcheck\n(qualité scripts bash)"]
    A --> D["hadolint\n(qualité Containerfiles)"]
    B --> E["✅ ou ❌"]
    C --> E
    D --> E
```

---

### 4.4 Reinstall Runner (`reinstall-runner.yml`)

**Quand l'utiliser :** Uniquement si le runner tombe et ne répond plus. Ce workflow tourne sur `ubuntu-latest` (GitHub cloud) et se connecte en SSH à ta machine pour le réparer.

**Paramètres requis :**
- IP de la machine
- Utilisateur SSH (`antoine`)
- Token runner (depuis GitHub Settings → Actions → Runners → New self-hosted runner)

---

## 5. Ansible — concepts de base

### Qu'est-ce qu'Ansible ?

Ansible est un outil qui **automatise la configuration d'une machine** à distance (ou en local). Il lit des fichiers YAML qui décrivent l'état désiré, et applique les changements nécessaires.

**Principe fondamental : idempotence**  
Si tu lances le playbook 10 fois de suite, le résultat est toujours le même. Ansible ne refait que ce qui est nécessaire.

### Vocabulaire

| Terme | Définition |
|-------|-----------|
| **Playbook** | Le script principal (`site.yml`) |
| **Rôle** | Un groupe de tâches pour un sujet précis (ex: podman) |
| **Tâche (task)** | Une action élémentaire (installer un package, copier un fichier…) |
| **Inventaire** | La liste des machines cibles |
| **Variables** | Valeurs paramétrables (IP, version, mot de passe…) |
| **Tag** | Étiquette sur une tâche pour l'exécuter sélectivement |

### Structure d'un playbook

```mermaid
flowchart TD
    A["site.yml\n(playbook)"] --> B["Rôle system"]
    A --> C["Rôle podman"]
    A --> D["Rôle images"]
    A --> E["Rôle runner"]
    A --> F["Rôle verify"]
    A --> G["Rôle cvat\n(optionnel)"]

    B --> B1["task: installer git"]
    B --> B2["task: installer python3.12"]
    B --> B3["task: installer podman"]

    C --> C1["task: configurer subuid"]
    C --> C2["task: activer socket"]
    C --> C3["task: tester podman ok"]
```

### Comment Ansible s'exécute ici

Ansible tourne **directement sur la machine** (pas via SSH) car le runner est sur la même machine :

```ini
# ansible/inventory/localhost.ini
[local]
localhost ansible_connection=local
```

`ansible_connection=local` signifie "pas de SSH, exécuter en local directement".

---

## 6. Les rôles Ansible détaillés

### 6.1 Rôle `system` — Packages OS

**But :** Installer tous les outils système nécessaires.

```mermaid
flowchart TD
    A["system"] --> B["Rafraîchir cache dnf"]
    B --> C["Installer EPEL\n(dépôt extra packages)"]
    C --> D["Activer CRB\n(CodeReady Builder)"]
    D --> E["Ajouter RPM Fusion\n(pour ffmpeg)"]
    E --> F["Installer packages\ngit, curl, python3.12,\ngcc, cmake, htop..."]
    F --> G{"GPU NVIDIA\ndétecté ?"}
    G -->|Oui| H["Installer CUDA\n+ driver NVIDIA"]
    G -->|Non| I["CPU seul — OK"]
```

**Packages installés :**
- `python3.12` + `python3.12-pip` → runtime IA
- `gcc`, `cmake` → compilation des extensions Python
- `mesa-libGL`, `glib2-devel` → dépendances OpenCV
- `ffmpeg` → traitement vidéo *(non bloquant si conflit)*

> **Pourquoi `failed_when: false` sur ffmpeg ?**  
> Il existe un conflit connu entre RPM Fusion et EPEL 10 sur AlmaLinux. ffmpeg peut être absent sans bloquer le reste.

---

### 6.2 Rôle `ssh_keys` — Clés SSH

**But :** Déposer la clé SSH privée sur la machine pour cloner les repos GitHub privés.

La clé est transmise depuis le secret GitHub `RUGBY_GIT_SSH_PRIVATE_KEY` → variable Ansible → fichier `~/.ssh/rugby_ai_ed25519` sur la machine.

---

### 6.3 Rôle `podman` — Moteur de conteneurs

**But :** Installer et configurer Podman en mode **rootless** (sans root).

```mermaid
flowchart TD
    A["podman"] --> B["Installer podman\n+ podman-compose"]
    B --> C["Configurer subuid/subgid\npour mode rootless"]
    C --> D["Créer config containers\n~/.config/containers/"]
    D --> E["Configurer registries\ndocker.io, quay.io..."]
    E --> F["Activer podman.socket\n(API compatible Docker)"]
    F --> G["Alias docker=podman\ndans .bashrc"]
    G --> H["podman system migrate\n(migration état interne)"]
    H --> I["Test: podman run alpine\necho 'podman ok'"]
```

**Qu'est-ce que le mode rootless ?**

```mermaid
graph LR
    subgraph Normal["Mode normal (root)"]
        Root["root\n(dangereux)"] --> Container1["conteneur"]
    end

    subgraph Rootless["Mode rootless (notre config)"]
        Antoine["antoine\n(utilisateur normal)"] --> Namespace["user namespace\nUID mapping"]
        Namespace --> Container2["conteneur\n(root apparent)"]
        Container2 -.->|"réellement"| Antoine
    end
```

Avec le mode rootless, même si un conteneur est compromis, il ne peut pas obtenir les droits root sur la machine hôte.

**subuid/subgid — le mapping d'UIDs**

```
antoine: 100000-165535
```
L'utilisateur `antoine` (UID 1000) peut "simuler" les UIDs 100000 à 165535 à l'intérieur de ses conteneurs. C'est ce qui permet à un conteneur de faire tourner un processus root (UID 0) sans que ce soit vraiment root sur la machine.

---

### 6.4 Rôle `repos` — Dépôts Git

**But :** Cloner les repos de code sur la machine.

| Repo | Destination |
|------|------------|
| `rugby-ai` | `~/rugby-ai/` |
| `rugby-ai-config` | `~/rugby-ai-config/` *(optionnel)* |

Crée aussi les dossiers de données :
- `~/rugby-videos/` → vidéos de match brutes
- `~/rugby-ai/data/tagged/` → données annotées
- `~/rugby-ai/data/outputs/` → résultats détection
- `~/rugby-ai/models/` → modèles YOLO entraînés

---

### 6.5 Rôle `images` — Build des images

**But :** Construire les images Podman localement sur la machine.

```mermaid
flowchart TD
    A["images"] --> B{"rugby-ai/pipeline:latest\nexiste ?"}
    B -->|Non| C["Build depuis\nContainerfile.pipeline"]
    B -->|Oui| D["Skip — déjà présente"]
    A --> E{"rugby-ai/dashboard:latest\nexiste ?"}
    E -->|Non| F["Build depuis\nContainerfile.dashboard"]
    E -->|Oui| G["Skip — déjà présente"]
```

**Containerfile.pipeline — ce qu'il installe :**

```mermaid
graph TD
    A["AlmaLinux 10\n(base)"] --> B["Python 3.12\n+ outils C"]
    B --> C["ffmpeg\n(vidéo)"]
    C --> D["pip install\nrequirements-pipeline.txt"]
    D --> E["PyTorch\nOpenCV\nUltralytics YOLO\nDeepSort..."]
    E --> F["Image prête\nrugby-ai/pipeline:latest"]
```

---

### 6.6 Rôle `runner` — GitHub Actions Runner

**But :** Installer le démon qui écoute les jobs GitHub Actions.

```mermaid
flowchart TD
    A["runner"] --> B{"config.sh\nexiste ?"}
    B -->|Non| C["Télécharger runner\nv2.x.x depuis GitHub"]
    C --> D["Extraire l'archive"]
    D --> E["Configurer avec\ntoken + labels"]
    B -->|Oui| F["Déjà installé — skip"]
    E --> G["Corriger SELinux\n(bin_t sur ~/actions-runner)"]
    G --> H["Installer service systemd\n(svc.sh install)"]
    H --> I["Démarrer le service\nactions.runner.*.service"]
    F --> I
    I --> J["✅ Runner actif\n(écoute les jobs)"]
```

> **Pourquoi SELinux bin_t ?**  
> Le runner s'exécute depuis le home de l'utilisateur. SELinux bloque par défaut l'exécution de binaires depuis `/home`. Le type `bin_t` autorise cette exécution.

---

### 6.7 Rôle `verify` — Vérification finale

**But :** S'assurer que tout fonctionne avant de terminer.

```mermaid
flowchart TD
    A["verify"] --> B["python3.12 --version ✓"]
    A --> C["git --version ✓"]
    A --> D["podman --version ✓"]
    A --> E["ffmpeg -version\n(non bloquant)"]
    A --> F["podman image exists\npipeline + dashboard ✓"]
    A --> G["~/rugby-ai/.git existe ✓"]
    A --> H["Test imports Python\ndans le conteneur"]
    H --> I["import torch ✓\nimport cv2 ✓\nfrom ultralytics import YOLO ✓"]
    I --> J["Afficher résumé\nOS / CPU / RAM / Python"]
```

---

### 6.8 Rôle `cvat` — Outil d'annotation vidéo

C'est le rôle le plus complexe. Il déploie CVAT (Computer Vision Annotation Tool), une application web avec ~15 services.

```mermaid
flowchart TD
    A["cvat"] --> B["1. loginctl enable-linger\n⚠️ EN PREMIER"]
    B --> C["2. Vérifier/nettoyer\n~/cvat/ si non-git"]
    C --> D["3. git clone opencv/cvat\nv2.18.0 — depth 1"]
    D --> E["4. Activer podman.socket"]
    E --> F["5. chmod 666 socket\n(Traefik peut lire)"]
    F --> G["6. docker-compose.override.yml\n(socket + SELinux :z)"]
    G --> H["7. .env CVAT\n(CVAT_HOST=IP réelle)"]
    H --> I["8. Créer cvat.service\n(systemd user)"]
    I --> J["9. podman-compose pull\n(5-10 min)"]
    J --> K["10. systemctl start cvat"]
    K --> L["11. Attendre port 8080"]
    L --> M["12. Créer superuser admin"]
    M --> N["13. Firewall port 8080"]
    N --> O["✅ CVAT sur http://IP:8080"]
```

---

## 7. Podman rootless — comment ça marche

### Problème résolu : processus réseau et fermeture de session

C'est le problème le plus piégeux de ce projet. Voici pourquoi et comment c'est résolu.

**Le problème :**

```mermaid
sequenceDiagram
    participant WF as Workflow GitHub
    participant SSH as Session SSH
    participant Pasta as pasta/slirp4netns
    participant CVAT as Conteneurs CVAT

    WF->>SSH: Ouvre session SSH
    SSH->>Pasta: Démarre réseau rootless
    Pasta->>CVAT: Réseau disponible
    WF->>SSH: Ferme session SSH
    SSH->>Pasta: ❌ KILL (enfant de la session)
    Pasta->>CVAT: ❌ Réseau coupé
    Note over CVAT: État Podman corrompu
```

**La solution — loginctl enable-linger :**

```mermaid
sequenceDiagram
    participant Linger as loginctl linger
    participant Systemd as systemd user
    participant Pasta as pasta/slirp4netns
    participant CVAT as Conteneurs CVAT
    participant SSH as Session SSH

    Linger->>Systemd: enable-linger antoine
    Note over Systemd: Reste actif même\nsans session ouverte
    Systemd->>Pasta: Démarre réseau
    Pasta->>CVAT: Réseau disponible
    SSH->>SSH: Session fermée
    Note over Systemd: Continue de tourner ✅
    Note over Pasta: Toujours actif ✅
    Note over CVAT: Toujours accessible ✅
```

> **Règle critique :** `loginctl enable-linger` doit être activé **AVANT** de démarrer des conteneurs. C'est pourquoi c'est la première tâche du rôle cvat.

### Podman socket — API compatible Docker

Certains outils (comme Traefik) parlent l'API Docker. Podman fournit une API compatible via un socket Unix :

```
/run/user/1000/podman/podman.sock  →  API Docker-compatible
```

```mermaid
graph LR
    Traefik["Traefik\n(dans conteneur)"] -->|"HTTP via socket"| Socket["/var/run/docker.sock\n(dans conteneur)"]
    Socket -->|"bind mount"| PodmanSock["/run/user/1000/\npodman/podman.sock\n(sur hôte)"]
    PodmanSock --> PodmanAPI["Podman API\n(liste les conteneurs\net leurs labels)"]
```

---

## 8. CVAT — déploiement détaillé

### Architecture de CVAT

CVAT est composé de ~15 services qui communiquent entre eux :

```mermaid
graph TB
    Browser["🌐 Navigateur :8080"] --> Traefik

    subgraph CVAT Stack
        Traefik["traefik\n(reverse proxy)"]
        UI["cvat_ui\n(React frontend)"]
        Server["cvat_server\n(Django API)"]
        DB["cvat_db\n(PostgreSQL)"]
        Redis1["cvat_redis_inmem\n(cache)"]
        Redis2["cvat_redis_ondisk\n(queue)"]
        Workers["cvat_worker_*\n(5 workers)"]
        OPA["cvat_opa\n(permissions)"]
        Clickhouse["cvat_clickhouse\n(analytics)"]
    end

    Traefik -->|"/ → port 80"| UI
    Traefik -->|"/api → port 8080"| Server
    Server --> DB
    Server --> Redis1
    Server --> Redis2
    Server --> Workers
    Server --> OPA
    Workers --> Clickhouse
```

### Rôle de Traefik

Traefik est le **point d'entrée unique**. Il lit les labels Docker sur chaque conteneur pour savoir comment router :

```yaml
# Label sur cvat_server :
traefik.http.routers.cvat.rule: Host(`192.168.1.26`) && PathPrefix(`/api/`)

# Label sur cvat_ui :
traefik.http.routers.cvat-ui.rule: Host(`192.168.1.26`)
```

> **Pourquoi `CVAT_HOST=192.168.1.26` et pas `0.0.0.0` ?**  
> `0.0.0.0` signifie "toutes les interfaces" pour un serveur, mais dans une règle Traefik `Host()`, c'est une correspondance exacte. Si tu mets `0.0.0.0`, Traefik attend un Header HTTP `Host: 0.0.0.0` qui n'arrivera jamais → 404 sur tout.

### SELinux et le socket Podman

```mermaid
flowchart TD
    A["Traefik tente de lire\n/var/run/docker.sock"] --> B{SELinux\ncheck}
    B -->|"container_t → user_tmp_t\nDENIED"| C["❌ permission denied"]
    B -->|"Module podman-traefik-socket\nchargé"| D["✅ Accès autorisé"]

    E["audit2allow génère\nle module SELinux"] --> F["semodule -i\npodman-traefik-socket.pp"]
    F --> D
```

Le module SELinux `podman-traefik-socket` a été généré depuis les refus réels avec `audit2allow` et installé manuellement. Il autorise spécifiquement `container_t` (le contexte des conteneurs) à accéder à `user_tmp_t` (le contexte du socket Podman en tmpfs).

---

## 9. SELinux — pourquoi et comment

### Qu'est-ce que SELinux ?

SELinux est un système de contrôle d'accès obligatoire (**MAC**) intégré au noyau Linux. Même root ne peut pas faire n'importe quoi : chaque processus et chaque fichier a un **contexte de sécurité**, et les règles définissent qui peut accéder à quoi.

```mermaid
graph LR
    Process["Processus\nscontext=container_t"] -->|"{ write } sock_file"| File["Fichier\ntcontext=user_tmp_t"]
    File --> Check{SELinux\nPolicy}
    Check -->|"Règle existe"| Allow["✅ Autorisé"]
    Check -->|"Pas de règle"| Deny["❌ Refusé\n(AVC logged)"]
```

### Problèmes rencontrés et solutions

| Problème | Contexte source | Contexte cible | Solution |
|---------|----------------|---------------|---------|
| Traefik ne peut pas lire le socket | `container_t` | `user_tmp_t` | Module `podman-traefik-socket` via audit2allow |
| Runner ne peut pas s'exécuter depuis ~/home | `unconfined_t` | `user_home_t` | `restorecon` avec type `bin_t` |
| Traefik ne peut pas lire grafana_conf.yml | `container_t` | `user_home_t` | `chcon -t container_file_t` |

### Commandes utiles SELinux

```bash
# Voir les refus récents
sudo ausearch -m avc -ts recent

# Générer un module de politique depuis les refus
sudo ausearch -m avc -ts recent | sudo audit2allow -M mon-module
sudo semodule -i mon-module.pp

# Voir les modules chargés
sudo semodule -l

# Changer le contexte d'un fichier
chcon -t container_file_t /chemin/fichier

# SELinux en permissif (test uniquement — pas en production)
sudo setenforce 0
# Remettre en enforcing
sudo setenforce 1
```

---

## 10. Dépannage

### Podman en état corrompu

**Symptôme :**
```
ERRO[0000] invalid internal status, try resetting the pause process
```

**Cause :** La session SSH s'est fermée avant `loginctl enable-linger`, tuant les processus réseau.

**Solution :**
```bash
# 1. Tuer tous les processus Podman
pkill -9 -f podman 2>/dev/null; sleep 2

# 2. Supprimer l'état runtime
rm -rf /run/user/$(id -u)/containers/ /run/user/$(id -u)/libpod/ /run/user/$(id -u)/podman/

# 3. Supprimer la base de données (lock files coincés)
rm -rf ~/.local/share/containers/storage/libpod/

# 4. Supprimer l'overlay via unshare (contourne le user namespace)
podman unshare rm -rf ~/.local/share/containers/storage/overlay/ 2>/dev/null; true

# 5. Reset final
podman system reset --force 2>/dev/null; sleep 2

# 6. Vérification
podman run --rm docker.io/library/alpine echo "podman ok"
```

---

### CVAT inaccessible après reboot

**Symptôme :** http://192.168.1.26:8080 ne répond plus après redémarrage de la machine.

**Vérifications :**
```bash
# État du service CVAT
systemctl --user status cvat

# Si arrêté :
systemctl --user start cvat

# Vérifier le linger
loginctl show-user antoine | grep Linger
# Doit afficher : Linger=yes
```

---

### Traefik retourne 404

**Causes possibles et solutions :**

```mermaid
flowchart TD
    A["404 sur :8080"] --> B{Traefik\nconnecté au socket ?}
    B -->|Non| C["chmod 666 /run/user/1000/podman/podman.sock\npodman restart traefik"]
    B -->|Oui| D{Labels\ncorrects ?}
    D -->|Non| E["Vérifier CVAT_HOST dans ~/cvat/.env\n= IP réelle de la machine"]
    D -->|Oui| F["Recréer conteneurs\npodman-compose up -d --force-recreate cvat_server cvat_ui"]
```

---

### Connexion CVAT impossible

**Si le mot de passe est inconnu :**
```bash
# Réinitialiser le mot de passe admin
cd ~/cvat && podman-compose exec -T cvat_server python manage.py shell -c "
from django.contrib.auth import get_user_model
User = get_user_model()
u = User.objects.get(username='admin')
u.set_password('NouveauMotDePasse!')
u.save()
print('OK')
"
```

---

### Le runner ne répond plus

**Vérification :**
```bash
# Sur la machine
sudo systemctl status "actions.runner.*"

# Redémarrer si nécessaire
sudo systemctl restart "actions.runner.*"
```

**Si réinstallation nécessaire :** utiliser le workflow **Reinstall Runner** depuis GitHub Actions.

---

## Récapitulatif — Du code au CVAT fonctionnel

```mermaid
flowchart LR
    A["📝 Code\nAnsible"] -->|"push GitHub"| B["🔍 Lint\nvalidation"]
    B -->|"OK"| C["🖱️ Run workflow\nProvision Machine"]
    C -->|"runner reçoit"| D["📋 Ansible\nplaybook"]

    D --> E["📦 system\npackages OS"]
    E --> F["🔑 ssh_keys\nclés Git"]
    F --> G["🐋 podman\ncontainers"]
    G --> H["🏗️ images\nYOLOv8 build"]
    H --> I["⚙️ runner\nGitHub listener"]
    I --> J["✅ verify\ntests imports"]
    J --> K["🎬 cvat\nannotation tool"]

    K --> L["🌐 http://192.168.1.26:8080\nCVAT opérationnel"]
```

**Temps total d'un provisioning from scratch :** ~20-30 minutes (dont ~10 min de téléchargement des images CVAT)
