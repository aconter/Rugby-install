# Guide Opérateur — Installer une machine de zéro

> Checklist pas-à-pas. Aucune connaissance technique requise.  
> Temps total : ~30 minutes (dont ~15 min d'attente téléchargements)

---

## Prérequis

- [ ] Machine ou VM avec **AlmaLinux 10** installé (installation minimale suffit)
- [ ] Accès SSH à la machine depuis ton PC
- [ ] Compte GitHub avec accès au repo `Rugby-install`

---

## Étape 1 — Configurer sudo sans mot de passe

> Connexion SSH sur la machine, puis :

```bash
echo "$USER ALL=(ALL) NOPASSWD: ALL" | sudo tee /etc/sudoers.d/$USER
sudo chmod 440 /etc/sudoers.d/$USER
```

✅ Vérifie : `sudo whoami` doit afficher `root` sans demander de mot de passe.

---

## Étape 2 — Générer la clé SSH git

> Sur la machine AlmaLinux :

```bash
ssh-keygen -t ed25519 -C "rugby-ai-$(hostname)" -f ~/.ssh/rugby_ai_ed25519 -N ""
```

Afficher les deux clés :
```bash
echo "=== CLÉ PUBLIQUE (à mettre sur GitHub) ==="
cat ~/.ssh/rugby_ai_ed25519.pub

echo "=== CLÉ PRIVÉE (à mettre dans le secret GitHub) ==="
cat ~/.ssh/rugby_ai_ed25519
```

---

## Étape 3 — Ajouter la clé publique sur GitHub

1. Aller sur https://github.com/settings/ssh/new
2. **Title** : `rugby-ai-<nom-machine>` (ex: `rugby-ai-almalinux-t490`)
3. **Key** : coller la clé publique (`ssh-ed25519 AAAA...`)
4. Cliquer **Add SSH key**

---

## Étape 4 — Mettre à jour le secret GitHub

1. Aller sur https://github.com/aconter/Rugby-install/settings/secrets/actions
2. Cliquer sur `RUGBY_GIT_SSH_PRIVATE_KEY` → **Update secret**
3. Coller le contenu complet de la clé privée (avec `-----BEGIN OPENSSH PRIVATE KEY-----` et `-----END OPENSSH PRIVATE KEY-----`)
4. Cliquer **Update secret**

> ⚠️ La clé privée doit avoir une **ligne vide à la fin**. Si `ssh-keygen -y -f ta_clé` ne retourne pas d'erreur, c'est bon.

---

## Étape 5 — Installer le runner GitHub Actions

### 5a — Obtenir un token runner (valide 1 heure)

1. Aller sur https://github.com/aconter/Rugby-install/settings/actions/runners
2. Cliquer **New self-hosted runner**
3. Copier le token `AAAA...` affiché (ne pas suivre les instructions de la page)

### 5b — Lancer le workflow Reinstall Runner

1. Aller sur https://github.com/aconter/Rugby-install/actions/workflows/reinstall-runner.yml
2. Cliquer **Run workflow**
3. Remplir :
   - `IP de la machine` : l'IP de ta machine AlmaLinux (voir [trouver l'IP](#ip-dynamique))
   - `Utilisateur SSH` : `antoine` (ou ton nom d'utilisateur)
   - `Token runner GitHub` : le token copié à l'étape 5a
4. Cliquer **Run workflow**

✅ Attendre que le job passe vert (~2 min)

### 5c — Vérifier que le runner apparaît

Aller sur https://github.com/aconter/Rugby-install/settings/actions/runners  
Le runner doit apparaître avec le statut **Idle** (vert).

---

## Étape 6 — Lancer le provisioning complet

1. Aller sur https://github.com/aconter/Rugby-install/actions/workflows/provision.yml
2. Cliquer **Run workflow**
3. Laisser le champ **Tags** vide (installe tout sauf CVAT)
4. Cliquer **Run workflow**

✅ Attendre ~10-15 min. Le job doit passer vert.

---

## Étape 7 — Installer CVAT (outil annotation vidéo)

> Uniquement si tu veux annoter des vidéos.

1. Aller sur https://github.com/aconter/Rugby-install/actions/workflows/provision.yml
2. Cliquer **Run workflow**
3. **Cocher** `Installer CVAT`
4. Remplir **Mot de passe admin CVAT** (ex: `MonMotDePasse2024!`)
5. Cliquer **Run workflow**

✅ Attendre ~20 min (téléchargement des images CVAT ~3 Go)

---

## Étape 8 — Accéder à CVAT

1. Trouver l'IP de la machine (voir [ci-dessous](#ip-dynamique))
2. Ouvrir dans le navigateur : `http://<IP>:8080`
3. Se connecter avec :
   - **Username** : `admin`
   - **Password** : celui renseigné à l'étape 7

> **Si tu ne connais plus le mot de passe**, voir [Réinitialiser le mot de passe CVAT](#réinitialiser-le-mot-de-passe-cvat).

---

## Étape 9 — Vérifier l'installation

Sur la machine AlmaLinux :

```bash
# Tout vérifier d'un coup
python3.12 --version && echo "✓ Python"
podman --version && echo "✓ Podman"
podman images | grep rugby-ai && echo "✓ Images"
systemctl --user is-active "actions.runner.*" && echo "✓ Runner"
podman run --rm rugby-ai/pipeline:latest python3.12 -c \
  "import torch; import cv2; from ultralytics import YOLO; print('✓ Pipeline OK')"
```

---

## IP dynamique

> La machine est un portable → son IP change selon le réseau WiFi.

### Trouver l'IP actuelle

Sur la machine AlmaLinux :
```bash
ip -4 addr show | grep -oP '(?<=inet\s)\d+(\.\d+){3}' | grep -v 127
```

Ou depuis Windows (si tu connais le nom d'hôte) :
```powershell
ping linux.home
```

### Solution recommandée — Réservation DHCP

Sur ta **box/routeur** (ex: Freebox, Livebox) :
1. Trouver la machine par son adresse MAC dans la liste des appareils
2. Lui assigner une IP fixe (ex: `192.168.1.26`)
3. Elle gardera toujours la même IP sur ce réseau

### Solution alternative — Hostname mDNS

La machine répond déjà sur `linux.home` (ou `<hostname>.local`).  
Depuis Windows, utiliser : `http://linux.home:8080` à la place de l'IP.

---

## Ajouter une deuxième machine

1. Répéter les étapes 1 à 8
2. À l'étape 2, utiliser un nom différent : `rugby-ai-ma-nouvelle-vm`
3. À l'étape 4, **ajouter** un nouveau secret (ex: `RUGBY_GIT_SSH_PRIVATE_KEY_VM2`)
4. Modifier `ansible/roles/runner/defaults/main.yml` :
   ```yaml
   runner_name: "ma-nouvelle-vm"   # nom unique par machine
   ```

---

## Commandes utiles au quotidien

```bash
# Voir les conteneurs CVAT
cd ~/cvat && podman-compose ps

# Redémarrer CVAT
systemctl --user restart cvat

# Voir les logs CVAT
podman logs cvat_server --tail 50

# Arrêter CVAT
systemctl --user stop cvat

# Redémarrer CVAT après reboot (automatique via systemd)
systemctl --user status cvat
```

---

## Réinitialiser le mot de passe CVAT

```bash
cd ~/cvat && podman-compose exec -T cvat_server python manage.py shell -c "
from django.contrib.auth import get_user_model
User = get_user_model()
u = User.objects.get(username='admin')
u.set_password('NouveauMotDePasse!')
u.save()
print('Mot de passe mis à jour')
"
```

---

## En cas de problème

| Symptôme | Solution rapide |
|----------|----------------|
| CVAT inaccessible | `systemctl --user restart cvat` |
| Podman corrompu | Voir [Dépannage](DOCUMENTATION.md#10-dépannage) |
| Runner hors ligne | Workflow **Reinstall Runner** (étape 5) |
| 404 sur CVAT | `podman restart traefik` |
| Mot de passe oublié | [Réinitialiser le mot de passe](#réinitialiser-le-mot-de-passe-cvat) |

Pour les problèmes complexes → [Documentation complète — Dépannage](DOCUMENTATION.md#10-dépannage)
