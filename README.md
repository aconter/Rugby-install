# Rugby-install — Bootstrap & Provisioning automatisé

> Infrastructure-as-code pour le projet **Rugby AI**.
> Provisionnement complet d'une machine AlmaLinux 10 depuis zéro, via Ansible piloté par GitHub Actions.

---

## Objectif

Pouvoir reconstruire intégralement une machine de travail (bare-metal ou VM) en **moins de 15 minutes**, en lançant un seul workflow depuis GitHub — sans jamais toucher SSH manuellement après la première installation.

Cas couverts :
- Machine physique T490 (AlmaLinux 10, CPU seul)
- Future VM cloud (même playbook, même workflow)
- Ré-installation après crash ou migration

---

## Architecture — 3 dépôts

| Repo | Rôle | Visibilité |
|------|------|------------|
| `Rugby-install` *(ce repo)* | Bootstrap, Ansible, CI/CD | Privé |
| `rugby-ai` | Code Python, modèles YOLO, pipeline | Privé |
| `rugby-ai-config` | Configs locales, secrets non-git | Privé |

```
Rugby-install/
├── bootstrap.sh                  # Point d'entrée initial (1 seule fois)
├── modules/
│   ├── 00_system.sh              # Packages AlmaLinux, Ansible
│   └── 01_ssh.sh                 # Génération clé SSH git
├── ansible/
│   ├── site.yml                  # Playbook principal
│   ├── inventory/localhost.ini   # Inventaire local (runner)
│   ├── group_vars/all.yml        # Variables globales
│   └── roles/
│       ├── system/               # Packages, Python 3.12, ffmpeg, CUDA
│       ├── ssh_keys/             # Déploiement clé SSH → GitHub
│       ├── podman/               # Podman rootless + socket
│       ├── repos/                # Clone rugby-ai + rugby-ai-config
│       ├── images/               # Build images Podman pipeline/dashboard
│       ├── runner/               # GitHub Actions self-hosted runner
│       └── verify/               # Tests de santé + résumé
├── containers/
│   ├── Containerfile.pipeline    # Image AlmaLinux + PyTorch + YOLO
│   └── Containerfile.dashboard   # Image AlmaLinux + Streamlit
└── .github/workflows/
    ├── provision.yml             # Provisioning complet (self-hosted runner)
    ├── reinstall-runner.yml      # Secours : réinstaller le runner via SSH
    ├── build-images.yml          # Build + push images vers ghcr.io
    └── lint.yml                  # ansible-lint + shellcheck + hadolint
```

---

## Ce qui est automatisé

| Étape | Automatisé | Déclencheur |
|-------|-----------|-------------|
| Packages système (EPEL, Python 3.12, ffmpeg…) | ✅ | Workflow ou `bootstrap.sh` |
| Configuration SSH git | ✅ | Workflow (secret GitHub) |
| Podman rootless + registries | ✅ | Workflow |
| Clone des repos `rugby-ai` + `rugby-ai-config` | ✅ | Workflow |
| Build des images Podman | ✅ | Workflow |
| GitHub Actions runner + service systemd | ✅ | Workflow (`runner_token` requis) |
| Tests de santé (verify) | ✅ | Workflow |
| **Premier bootstrap sur nouvelle machine** | ⚠️ Semi | SSH manuel une fois (voir ci-dessous) |

---

## Prérequis

### Sur la machine cible
- AlmaLinux 10 installé (minimal ou workstation)
- Accès SSH depuis ta machine de dev
- Utilisateur avec `sudo` sans mot de passe :
  ```bash
  echo "$USER ALL=(ALL) NOPASSWD: ALL" | sudo tee /etc/sudoers.d/$USER
  sudo chmod 440 /etc/sudoers.d/$USER
  ```

### Sur GitHub
- Repo `Rugby-install` (ce repo) — privé
- Repo `rugby-ai` — privé
- Secret `RUGBY_GIT_SSH_PRIVATE_KEY` configuré (voir setup)
- Secret `DEPLOY_SSH_PRIVATE_KEY` configuré (pour `reinstall-runner.yml`)

---

## Mise en place — Première machine (étape par étape)

### Étape 1 — Préparer la machine cible

SSH sur la machine et créer le sudoers sans mot de passe :
```bash
ssh user@<IP_MACHINE>
echo "$USER ALL=(ALL) NOPASSWD: ALL" | sudo tee /etc/sudoers.d/$USER
sudo chmod 440 /etc/sudoers.d/$USER
```

### Étape 2 — Générer la clé SSH git sur la machine cible

```bash
ssh-keygen -t ed25519 -C "rugby-ai@<nom-machine>" -f ~/.ssh/rugby_ai_ed25519 -N ""
cat ~/.ssh/rugby_ai_ed25519.pub   # → à ajouter sur GitHub
cat ~/.ssh/rugby_ai_ed25519       # → à mettre dans le secret GitHub
```

### Étape 3 — Enregistrer la clé publique sur GitHub (compte)

1. Aller sur [github.com/settings/ssh/new](https://github.com/settings/ssh/new)
2. **Title** : `rugby-ai-<nom-machine>` (ex: `rugby-ai-almalinux-t490`)
3. **Key** : coller la clé publique `ssh-ed25519 AAAA...`

### Étape 4 — Enregistrer la clé privée comme secret GitHub

Dans **Rugby-install → Settings → Secrets and variables → Actions** :

| Secret | Valeur |
|--------|--------|
| `RUGBY_GIT_SSH_PRIVATE_KEY` | Contenu complet de `~/.ssh/rugby_ai_ed25519` (avec `-----BEGIN...-----`) |
| `DEPLOY_SSH_PRIVATE_KEY` | Clé SSH de ta machine de dev (pour le workflow de secours) |

### Étape 5 — Installer le runner GitHub Actions (première fois)

Obtenir un token runner sur GitHub :
**Rugby-install → Settings → Actions → Runners → New self-hosted runner**
Copier le token (valide 1 heure).

Utiliser le workflow de secours **depuis GitHub UI** :
**Actions → Reinstall Runner → Run workflow**
- `target_ip` : IP de la machine (ex: `192.168.1.26`)
- `target_user` : nom d'utilisateur (ex: `antoine`)
- `runner_token` : le token copié

Ce workflow installe le runner via SSH depuis `ubuntu-latest`.

### Étape 6 — Lancer le provisioning complet

Une fois le runner installé et visible dans **Settings → Actions → Runners** avec le statut **Idle** :

**Actions → Provision Machine → Run workflow** → laisser Tags vide → **Run workflow**

Le playbook Ansible tourne localement sur la machine via le runner et installe tout.

### Étape 7 — Vérifier l'installation

Sur la machine cible :
```bash
# Système
python3.12 --version         # Python 3.12.x
ansible --version            # ansible [core 2.x]
podman --version             # podman version 5.x
git --version

# SSH git
ssh -i ~/.ssh/rugby_ai_ed25519 git@github.com
# Attendu : Hi aconter! You've successfully authenticated...

# Podman rootless
podman run --rm alpine echo "ok"

# Images construites
podman images | grep rugby-ai

# Repos clonés
ls ~/rugby-ai/
ls ~/rugby-ai-config/        # optionnel

# Runner systemd
systemctl --user status actions.runner.*
# Attendu : active (running)

# Test pipeline complet
podman run --rm rugby-ai/pipeline:latest \
  python3.12 -c "import torch; import cv2; from ultralytics import YOLO; print('OK')"
```

---

## Ajouter une nouvelle machine (VM ou bare-metal)

Répéter les étapes 1 à 6 ci-dessus. Les seules différences :

1. **Générer une nouvelle clé SSH** sur la nouvelle machine (ne pas réutiliser la même)
2. **Ajouter la nouvelle clé publique** sur GitHub (Settings → SSH Keys) — une clé par machine
3. **Mettre à jour le secret** `RUGBY_GIT_SSH_PRIVATE_KEY` avec la clé de la nouvelle machine
   > ⚠️ Si tu as plusieurs machines actives en même temps, utilise des secrets distincts par machine ou stocke les clés dans `rugby-ai-config`.
4. **Adapter `runner_name`** dans `ansible/roles/runner/defaults/main.yml` pour différencier les runners

Pour les VMs cloud, seule différence supplémentaire :
- L'IP est publique → `reinstall-runner.yml` fonctionne directement
- Le port SSH peut être différent → adapter `ansible_ssh_common_args` dans l'inventaire

---

## Référence — Workflows GitHub Actions

### `provision.yml` — Provisioning complet
**Déclencheur** : Manuel (`workflow_dispatch`)
**Runner** : Self-hosted (`almalinux-t490`)

Lance `ansible/site.yml` avec tous les rôles (ou un sous-ensemble via le champ `tags`).

**Tags disponibles** :
| Tag | Rôle |
|-----|------|
| `system` | Packages AlmaLinux, Python, ffmpeg |
| `ssh_keys` | Déploiement clé SSH git |
| `podman` | Installation Podman rootless |
| `repos` | Clone des repos git |
| `images` | Build des images Podman |
| `runner` | GitHub Actions runner |
| `verify` | Tests de santé |

Exemple : relancer uniquement les images → Tags = `images`

---

### `reinstall-runner.yml` — Secours runner
**Déclencheur** : Manuel, avec IP + user + token runner
**Runner** : `ubuntu-latest` (GitHub-hosted)

À utiliser si le runner est tombé et ne répond plus. Utilise SSH + Ansible pour réinstaller le runner à distance.

**Inputs** :
- `target_ip` : IP de la machine
- `target_user` : utilisateur SSH (défaut: `antoine`)
- `runner_token` : token généré dans Settings → Actions → Runners → New

---

### `build-images.yml` — Build et push images
**Déclencheur** : Push sur `main` si `containers/` ou `requirements-*.txt` sont modifiés
**Runner** : Self-hosted

Construit les images `pipeline` et `dashboard` et les pousse sur `ghcr.io/aconter/`.

---

### `lint.yml` — Contrôle qualité CI
**Déclencheur** : Push / PR sur `main`
**Runner** : `ubuntu-latest`

- `ansible-lint` sur tous les playbooks et rôles
- `shellcheck` sur les scripts bash
- `hadolint` sur les Containerfiles

---

## Référence — Rôles Ansible

### `system`
Installe l'environnement de base AlmaLinux 10 :
- Dépôts : EPEL, CRB, RPM Fusion
- Packages : git, curl, wget, vim, htop, gcc, cmake, mesa-libGL
- Python 3.12 (+ pip, devel) défini comme `python3` par défaut
- ffmpeg + ffmpeg-devel (via RPM Fusion)
- Détection GPU NVIDIA → installation CUDA si présent

Variables clés (`roles/system/defaults/main.yml`) :
```yaml
system_rpmfusion_el_version: "10"
system_cuda_rhel_version: "rhel10"
```

---

### `ssh_keys`
Déploie la clé SSH privée pour accéder aux repos GitHub privés :
- **Mode distant** (workflow) : lit `ssh_keys_rugby_git_ssh_private_key` (secret injecté via JSON vars)
- **Mode local** (bootstrap.sh) : vérifie que `~/.ssh/rugby_ai_ed25519` existe déjà
- Configure `~/.ssh/config` avec l'alias `rugby-ai-github`
- Ajoute `github.com` aux `known_hosts`
- Teste la connexion → échoue si l'authentification ne fonctionne pas

Variables clés (`group_vars/all.yml`) :
```yaml
ssh_key: "{{ ansible_env.HOME }}/.ssh/rugby_ai_ed25519"
github_user: aconter
```

---

### `podman`
Configure Podman en mode rootless :
- Installe `podman` + `podman-compose`
- Configure `subuid`/`subgid` si absent
- Crée `~/.config/containers/registries.conf` (docker.io, quay.io, redhat)
- Active et démarre `podman.socket` (service utilisateur)
- Alias `docker → podman` dans `.bashrc`
- Test final : `podman run --rm alpine echo "podman ok"`

---

### `repos`
Clone les dépôts de code :
- `rugby-ai` → `~/rugby-ai` (obligatoire)
- `rugby-ai-config` → `~/rugby-ai-config` (optionnel, `failed_when: false`)
- Crée les répertoires de données : `~/rugby-videos`, `~/rugby-ai/data/tagged`, `~/rugby-ai/data/outputs`, `~/rugby-ai/models`
- Lien symbolique : `~/rugby-ai/data/raw_videos → ~/rugby-videos`

---

### `images`
Construit les images Podman depuis les Containerfiles :
- `rugby-ai/pipeline:latest` — AlmaLinux 10 + Python 3.12 + PyTorch + YOLOv8 + OpenCV
- `rugby-ai/dashboard:latest` — AlmaLinux 10 + Python 3.12 + Streamlit + Plotly
- Idempotent : ne reconstruit que si l'image est absente (ou `images_force_rebuild: true`)

Variable pour forcer le rebuild :
```bash
# Dans le workflow, ajouter au champ Tags : images
# Ou via extra-vars :
--extra-vars "images_force_rebuild=true"
```

---

### `runner`
Installe et configure le GitHub Actions self-hosted runner :
- Télécharge le runner v`{{ runner_version }}` depuis GitHub releases
- Configure avec `config.sh --unattended`
- Corrige le contexte SELinux (`bin_t`) pour éviter les blocages
- Installe le service systemd via `svc.sh install`
- Démarre et active le service

> **Important** : `runner_token` doit être passé en `--extra-vars` lors de la première installation. Ce token expire après 1 heure — il doit être regénéré à chaque nouvelle installation.

Variables clés (`roles/runner/defaults/main.yml`) :
```yaml
runner_version: "2.323.0"
runner_name: "almalinux-t490"
runner_labels: "self-hosted,linux,almalinux"
runner_repo_url: "https://github.com/aconter/Rugby-install"
runner_token: ""   # toujours via extra-vars, jamais en dur
```

---

### `verify`
Tests de santé post-installation :
- Vérifie les binaires : Python 3.12, git, ffmpeg, podman, ansible
- Vérifie la présence des images Podman
- Vérifie que `~/rugby-ai/.git` et `~/rugby-videos` existent
- Test import Python dans le conteneur pipeline (torch, cv2, ultralytics)
- Affiche le résumé final (OS, CPU, RAM, statuts)

---

## Commandes de test — vérification rapide post-install

Se connecter sur la machine et lancer :

```bash
# === SYSTÈME ===
python3.12 --version && echo "✓ Python 3.12"
git --version && echo "✓ Git"
ansible --version | head -1 && echo "✓ Ansible"
podman --version && echo "✓ Podman"
command -v ffmpeg && ffmpeg -version 2>&1 | head -1 || echo "✗ ffmpeg absent (conflit RPM Fusion connu)"

# === SSH / GITHUB ===
ssh -i ~/.ssh/rugby_ai_ed25519 -o StrictHostKeyChecking=no git@github.com 2>&1 | grep -q "successfully" \
  && echo "✓ SSH GitHub OK" || echo "✗ SSH GitHub KO"

# === PODMAN ===
podman run --rm alpine echo "podman ok" && echo "✓ Podman rootless"
podman images | grep rugby-ai || echo "✗ Images absentes"

# === REPOS ===
test -d ~/rugby-ai/.git && echo "✓ rugby-ai cloné" || echo "✗ rugby-ai absent"
test -L ~/rugby-ai/data/raw_videos && echo "✓ symlink raw_videos OK" || echo "✗ symlink absent"

# === RUNNER ===
systemctl --user is-active actions.runner.* 2>/dev/null \
  && echo "✓ Runner actif" || echo "✗ Runner inactif"

# === PIPELINE ===
podman run --rm rugby-ai/pipeline:latest \
  python3.12 -c "import torch; import cv2; from ultralytics import YOLO; print('✓ Pipeline imports OK')" \
  2>/dev/null || echo "✗ Image pipeline absente ou imports KO"
```

Script one-liner — tout en une commande :
```bash
bash <(curl -fsSL https://raw.githubusercontent.com/aconter/Rugby-install/main/tools/healthcheck.sh)
```
*(le script `tools/healthcheck.sh` est à créer)*

---

## Variables globales (`ansible/group_vars/all.yml`)

```yaml
github_user: aconter

repos:
  rugby_ai:
    url: "git@github.com:{{ github_user }}/rugby-ai.git"
    dest: "{{ ansible_env.HOME }}/rugby-ai"
  rugby_ai_config:
    url: "git@github.com:{{ github_user }}/rugby-ai-config.git"
    dest: "{{ ansible_env.HOME }}/rugby-ai-config"
    optional: true

ssh_key: "{{ ansible_env.HOME }}/.ssh/rugby_ai_ed25519"

podman_images:
  - name: rugby-ai/pipeline
    tag: latest
    containerfile: "{{ script_dir }}/containers/Containerfile.pipeline"
  - name: rugby-ai/dashboard
    tag: latest
    containerfile: "{{ script_dir }}/containers/Containerfile.dashboard"

data_dirs:
  - "{{ ansible_env.HOME }}/rugby-videos"
  - "{{ ansible_env.HOME }}/rugby-ai/data/tagged"
  - "{{ ansible_env.HOME }}/rugby-ai/data/outputs"
  - "{{ ansible_env.HOME }}/rugby-ai/models"
```

---

## Problèmes connus

### ffmpeg — conflit RPM Fusion / EPEL 10
**Symptôme** : `Problem: package ffmpeg-libs conflicts with libswscale-free`

**Cause** : AlmaLinux 10 / EPEL 10 fournit `libswscale-free` qui entre en conflit avec `ffmpeg-libs` de RPM Fusion.

**Contournement** :
```bash
sudo dnf remove -y libswscale-free libswresample-free libavcodec-free libavformat-free libavutil-free
sudo dnf install -y ffmpeg ffmpeg-devel
```
> Le rôle `system` a `failed_when: false` sur ffmpeg — l'installation continue même si ffmpeg échoue.

---

### Runner SELinux bloqué
**Symptôme** : `avc: denied { execute } ... runsvc.sh`

**Fix** :
```bash
sudo chcon -R -t bin_t ~/actions-runner/
```
Le rôle `runner` le fait automatiquement via `community.general.sefcontext`.

---

### Clé SSH corrompue après passage par extra-vars
**Symptôme** : `Load key: invalid format`

**Cause** : Les `--extra-vars` en ligne de commande cassent les newlines PEM.

**Fix** : Le workflow utilise maintenant `python3 + json.dumps` pour écrire un fichier JSON vars (`@/tmp/ansible_ssh_vars.json`), ce qui préserve les sauts de ligne.

---

### Runner token expiré
**Symptôme** : `Invalid runner registration token`

**Fix** : Regénérer un token dans **Settings → Actions → Runners → New** et relancer `reinstall-runner.yml`.

---

## Automatisation complète pour nouvelles machines (roadmap)

Actuellement, la première installation nécessite :
1. Un accès SSH manuel à la machine
2. La génération manuelle d'un runner token (expire après 1h)

**Pour aller vers le 0-touch** :
- Stocker un GitHub PAT (Personal Access Token) avec scope `repo` comme secret `GITHUB_RUNNER_PAT`
- Utiliser l'API GitHub pour générer le token runner automatiquement :
  ```bash
  curl -s -X POST \
    -H "Authorization: token $GITHUB_RUNNER_PAT" \
    https://api.github.com/repos/aconter/Rugby-install/actions/runners/registration-token \
    | jq -r .token
  ```
- Intégrer dans le rôle `runner` ou dans `reinstall-runner.yml`

Avec ça, une nouvelle VM se provisionne en :
1. Installer AlmaLinux 10 + configurer sudoers
2. Générer clé SSH + ajouter sur GitHub + mettre à jour secret
3. Lancer `reinstall-runner.yml` sans input de token
4. C'est tout — Ansible fait le reste

---

## Secrets GitHub requis

| Secret | Description | Où l'obtenir |
|--------|-------------|--------------|
| `RUGBY_GIT_SSH_PRIVATE_KEY` | Clé SSH privée pour cloner rugby-ai | `cat ~/.ssh/rugby_ai_ed25519` sur la machine |
| `DEPLOY_SSH_PRIVATE_KEY` | Clé SSH privée pour accès SSH de secours | Clé SSH de ta machine de dev |

---

## Infos machine actuelle

| Propriété | Valeur |
|-----------|--------|
| Machine | ThinkPad T490 |
| OS | AlmaLinux 10.1 |
| Runner name | `almalinux-t490` |
| Runner labels | `self-hosted`, `linux`, `almalinux` |
| IP locale | `192.168.1.26` |
| Utilisateur | `antoine` |
| GPU | Intel UHD 620 (CPU seul, pas de NVIDIA) |
