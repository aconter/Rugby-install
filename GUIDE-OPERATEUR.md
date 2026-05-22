# Guide Opérateur — Rugby AI (VPS Hetzner)

> Checklist pas-à-pas pour créer et provisionner le VPS depuis zéro.
> Temps total : ~35 minutes (dont ~20 min d'attente téléchargements).

---

## Table des matières

1. [Créer le VPS Hetzner](#1-créer-le-vps-hetzner)
2. [Préparer la machine](#2-préparer-la-machine)
3. [Configurer GitHub](#3-configurer-github)
4. [Installer le runner](#4-installer-le-runner)
5. [Lancer le provisioning](#5-lancer-le-provisioning)
6. [Vérifier l'installation](#6-vérifier-linstallation)
7. [Utilisation quotidienne](#7-utilisation-quotidienne)
8. [Résolution de problèmes](#8-résolution-de-problèmes)

---

## 1. Créer le VPS Hetzner

1. Se connecter sur [console.hetzner.com](https://console.hetzner.com)
2. **New Server**

| Paramètre | Valeur |
|-----------|--------|
| Location | Nuremberg ou Falkenstein |
| Image | **AlmaLinux 10** |
| Type | **CPX31** (4 vCPU, 8 Go RAM, 160 Go SSD) |
| SSH Key | Ajouter ta clé publique Windows |
| Hostname | `rugby-ai-vps` |

3. Cliquer **Create & Buy** → noter l'IP publique (ex : `78.46.241.245`)

> ⚠️ Ne pas prendre moins que CPX31 — CVAT + Grafana + Prometheus nécessitent ~6 Go RAM.

---

## 2. Préparer la machine

Se connecter en root via SSH :

```powershell
# Windows PowerShell
ssh root@<IP>
```

### Créer l'utilisateur antoine

```bash
# Créer l'utilisateur
useradd -m -G wheel antoine

# sudo sans mot de passe
echo "antoine ALL=(ALL) NOPASSWD: ALL" > /etc/sudoers.d/antoine
chmod 440 /etc/sudoers.d/antoine

# Ajouter ta clé SSH Windows
mkdir -p /home/antoine/.ssh
# Coller ta clé publique Windows (contenu de ~/.ssh/id_ed25519.pub sur ton PC)
echo "ssh-ed25519 AAAA...ta_clé_publique..." >> /home/antoine/.ssh/authorized_keys
chmod 700 /home/antoine/.ssh
chmod 600 /home/antoine/.ssh/authorized_keys
chown -R antoine:antoine /home/antoine/.ssh
```

✅ Teste la connexion depuis Windows avant de continuer :
```powershell
ssh antoine@<IP>
```

### Générer la clé SSH git (en tant qu'antoine)

```bash
# Se connecter en tant qu'antoine
ssh antoine@<IP>

# Générer la clé dédiée aux repos git rugby-ai
ssh-keygen -t ed25519 -C "rugby-ai-vps" -f ~/.ssh/rugby_ai_ed25519 -N ""

# Afficher les deux clés à copier
echo "=== CLÉ PUBLIQUE (→ GitHub Deploy Key) ===" && cat ~/.ssh/rugby_ai_ed25519.pub
echo "=== CLÉ PRIVÉE (→ GitHub Secret) ===" && cat ~/.ssh/rugby_ai_ed25519
```

📋 Copier les deux clés — elles seront nécessaires aux étapes suivantes.

---

## 3. Configurer GitHub

### 3a — Ajouter la clé publique sur GitHub

1. Aller sur https://github.com/settings/ssh/new
2. **Title** : `rugby-ai-vps`
3. **Key** : coller la clé publique (`ssh-ed25519 AAAA...`)
4. **Add SSH key**

### 3b — Mettre à jour le secret GitHub

1. Aller sur **github.com/aconter/Rugby-install**
2. **Settings** (onglet du repo) → **Secrets and variables** → **Actions**
3. Cliquer sur `RUGBY_GIT_SSH_PRIVATE_KEY` → **Update**
4. Coller le contenu complet de la clé **privée** (`~/.ssh/rugby_ai_ed25519`)

> Le lien direct vers les secrets ne fonctionne pas (repo privé) — naviguer manuellement.

---

## 4. Installer le runner

### 4a — Obtenir un token runner

1. https://github.com/aconter/Rugby-install/settings/actions/runners
2. **New self-hosted runner** → Linux x64
3. Copier le token `AAAA...` (valide 1 heure)

### 4b — Installer sur la machine (en tant qu'antoine)

```bash
# Désactiver SELinux enforcing AVANT le runner
# (enforcing bloque l'exécution Node.js/v8 du runner → crash 203/EXEC ou SIGTRAP)
# Ansible le remettra en permissive définitivement lors du provisioning.
sudo setenforce 0

# Installer les dépendances système (absent sur AlmaLinux 10 minimal)
sudo dnf install -y tar gzip curl

# Version courante du runner
RUNNER_VERSION=$(curl -s https://api.github.com/repos/actions/runner/releases/latest \
  | grep tag_name | cut -d'"' -f4 | cut -c2-)

# Télécharger et extraire
mkdir -p ~/actions-runner && cd ~/actions-runner
curl -sL "https://github.com/actions/runner/releases/download/v${RUNNER_VERSION}/actions-runner-linux-x64-${RUNNER_VERSION}.tar.gz" \
  | tar xz

# Installer les dépendances .NET du runner si message "Libicu's dependencies is missing"
sudo ./bin/installdependencies.sh

# Configurer (remplacer <TOKEN> par le token copié)
./config.sh \
  --url https://github.com/aconter/Rugby-install \
  --token <TOKEN> \
  --name rugby-ai-vps \
  --labels linux,almalinux \
  --unattended

# Corriger le contexte SELinux pour le runner
sudo chcon -R -t bin_t ~/actions-runner/

# Installer et démarrer le service
sudo ./svc.sh install antoine
sudo ./svc.sh start
```

✅ Vérifier sur GitHub : le runner doit apparaître **Idle** (point vert)

> Ansible va déplacer le runner vers `/opt/actions-runner` lors du provisioning.
> Le runner restera actif sans interruption.

---

## 5. Lancer le provisioning

**GitHub → Actions → Provision Machine → Run workflow**

| Paramètre | Valeur |
|-----------|--------|
| `grafana_password` | Mot de passe fort (ex : `Rugby2026!`) |
| `install_cvat` | ✅ coché |
| `cvat_password` | Mot de passe fort (ex : `Cvat2026!`) |
| `install_minio` | selon besoin |
| `install_mlflow` | selon besoin |
| `is_vps` | ✅ coché |
| `ssh_allowed_users` | `antoine` (ou `antoine louis` si Louis a un compte) |

Cliquer **Run workflow** et attendre ~20 minutes.

✅ Le job doit passer vert. En cas d'échec, relire les logs — la plupart des erreurs sont des `failed_when: false` (non bloquantes).

---

## 6. Vérifier l'installation

```bash
ssh antoine@<IP>

# Services de base
python3.12 --version              && echo "✓ Python 3.12"
podman --version                  && echo "✓ Podman"
systemctl --user is-active node-exporter && echo "✓ Monitoring"

# CVAT
curl -s http://localhost:8080/api/server/about | grep -q version && echo "✓ CVAT"

# Grafana
curl -s http://localhost:8080/grafana/api/health | grep -q ok && echo "✓ Grafana"
```

### URLs d'accès

| Service | URL | Login |
|---------|-----|-------|
| CVAT | `http://<IP>:8080` | `admin` / ton `cvat_password` |
| Grafana | `http://<IP>:8080/grafana` | `admin` / ton `grafana_password` |
| Prometheus | SSH tunnel uniquement | — |

> **Prometheus / MinIO / MLflow** ne sont pas accessibles directement depuis Internet.
> Utiliser un tunnel SSH : `ssh -L 9090:localhost:9090 antoine@<IP>` puis `http://localhost:9090`

---

## 7. Utilisation quotidienne

### Analyser une vidéo

```powershell
# Envoyer la vidéo sur le VPS
scp mon-match.mp4 antoine@<IP>:~/rugby-videos/
```

**GitHub → Actions → Analyser une vidéo → Run workflow**

| Paramètre | Valeur recommandée |
|-----------|--------------------|
| `video` | `mon-match.mp4` |
| `mode` | `track` |
| `fps` | `5` |
| `model` | `yolov8n.pt` |

Durées estimées (vidéo 95 min, CPU) : `5fps` → ~1h15 / `2fps` → ~30 min

Résultats dans `~/rugby-ai/data/outputs/`.

---

### Annoter des vidéos (CVAT)

```
http://<IP>:8080
Login : admin / <cvat_password>
```

→ Voir **[Guide Louis](LOUIS.md)** pour les instructions d'annotation pas-à-pas.

---

### Supervision (Grafana)

```
http://<IP>:8080/grafana
Login : admin / <grafana_password>
```

**Première connexion — configurer Prometheus :**
1. **Configuration → Data Sources → Add data source → Prometheus**
2. URL : `http://localhost:9090`
3. **Save & Test** → ✅

| Ce qui est surveillé | Alerte si... |
|----------------------|-------------|
| Disque | < 15% libre |
| RAM | > 90% utilisée |
| CPU | > 85% pendant 10 min |
| CVAT API | Ne répond pas |
| GitHub Runner | Service offline |
| fail2ban | > 10 IPs bannies |

---

### Sauvegarder CVAT

**GitHub → Actions → Backup CVAT → Run workflow**

Sauvegarde automatique chaque dimanche à 3h. Conservée 28 jours dans `~/cvat-backups/`.

> Les annotations survivent à un reprovisioning. Elles sont détruites uniquement par `podman-compose down -v` ou `podman system reset`.

---

## 8. Résolution de problèmes

| Symptôme | Solution |
|----------|----------|
| CVAT inaccessible | `systemctl --user restart cvat` |
| Grafana inaccessible | `cd ~/cvat && podman-compose restart grafana` |
| Grafana "No data" | Vérifier datasource Prometheus dans l'UI |
| Runner hors ligne | Relancer **Provision Machine** |
| SSH refusé (clé changée) | Ajouter la nouvelle clé dans `~/.ssh/authorized_keys` |
| VPS bloqué / OOM | Reboot depuis la console Hetzner |

### Détruire et recréer le VPS

Si la machine est dans un état irrécupérable :

1. **Console Hetzner → Delete server**
2. Recréer avec les mêmes paramètres (section 1)
3. Reprendre depuis l'étape 2 de ce guide

> Les annotations CVAT sont perdues si elles n'ont pas été sauvegardées au préalable.
> Lancer **Backup CVAT** avant de détruire.

---

→ Dépannage complet avec commandes détaillées : **[Documentation](DOCUMENTATION.md)**
