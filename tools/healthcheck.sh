#!/usr/bin/env bash
# tools/healthcheck.sh — Vérification rapide post-install Rugby AI
# Usage : bash tools/healthcheck.sh
#   ou   bash <(curl -fsSL https://raw.githubusercontent.com/aconter/Rugby-install/main/tools/healthcheck.sh)

set -euo pipefail

GREEN='\033[0;32m'
RED='\033[0;31m'
YELLOW='\033[1;33m'
NC='\033[0m'

ok()   { echo -e "  ${GREEN}✓${NC} $*"; }
fail() { echo -e "  ${RED}✗${NC} $*"; ERRORS=$((ERRORS + 1)); }
warn() { echo -e "  ${YELLOW}~${NC} $*"; }

ERRORS=0

echo ""
echo "════════════════════════════════════════"
echo "  Rugby AI — Health Check"
echo "════════════════════════════════════════"

# --- SYSTÈME ---
echo ""
echo "[ Système ]"

if python3.12 --version &>/dev/null; then
    ok "Python 3.12 : $(python3.12 --version)"
else
    fail "Python 3.12 absent"
fi

if git --version &>/dev/null; then
    ok "Git : $(git --version)"
else
    fail "Git absent"
fi

if ansible --version &>/dev/null; then
    ok "Ansible : $(ansible --version | head -1)"
else
    fail "Ansible absent"
fi

if ffmpeg -version &>/dev/null 2>&1; then
    ok "ffmpeg : $(ffmpeg -version 2>&1 | head -1 | cut -d' ' -f1-3)"
else
    warn "ffmpeg absent (conflit RPM Fusion/EPEL connu — non bloquant)"
fi

# --- SSH / GITHUB ---
echo ""
echo "[ SSH / GitHub ]"

SSH_KEY="$HOME/.ssh/rugby_ai_ed25519"
if [ -f "$SSH_KEY" ]; then
    ok "Clé SSH présente : $SSH_KEY"
    if ssh -i "$SSH_KEY" -o StrictHostKeyChecking=no -o ConnectTimeout=5 git@github.com 2>&1 | grep -q "successfully"; then
        ok "Authentification GitHub OK"
    else
        fail "Authentification GitHub KO — vérifier la clé publique sur github.com/settings/keys"
    fi
else
    fail "Clé SSH absente : $SSH_KEY"
fi

# --- PODMAN ---
echo ""
echo "[ Podman ]"

if podman --version &>/dev/null; then
    ok "Podman : $(podman --version)"

    if podman run --rm alpine echo "ok" &>/dev/null; then
        ok "Podman rootless opérationnel"
    else
        fail "Podman rootless KO"
    fi

    PIPELINE_IMG="rugby-ai/pipeline:latest"
    DASHBOARD_IMG="rugby-ai/dashboard:latest"

    if podman image exists "$PIPELINE_IMG" 2>/dev/null; then
        ok "Image présente : $PIPELINE_IMG"
    else
        warn "Image absente : $PIPELINE_IMG (lancer le workflow images)"
    fi

    if podman image exists "$DASHBOARD_IMG" 2>/dev/null; then
        ok "Image présente : $DASHBOARD_IMG"
    else
        warn "Image absente : $DASHBOARD_IMG (lancer le workflow images)"
    fi
else
    fail "Podman absent"
fi

# --- REPOS ---
echo ""
echo "[ Repos ]"

if [ -d "$HOME/rugby-ai/.git" ]; then
    ok "rugby-ai cloné : $HOME/rugby-ai"
else
    fail "rugby-ai absent (lancer le workflow repos)"
fi

if [ -d "$HOME/rugby-ai-config" ]; then
    ok "rugby-ai-config présent"
else
    warn "rugby-ai-config absent (optionnel)"
fi

if [ -L "$HOME/rugby-ai/data/raw_videos" ]; then
    ok "Symlink raw_videos → $HOME/rugby-videos"
elif [ -d "$HOME/rugby-videos" ]; then
    warn "$HOME/rugby-videos existe mais symlink absent"
else
    warn "$HOME/rugby-videos absent (créer pour stocker les vidéos)"
fi

# --- RUNNER ---
echo ""
echo "[ GitHub Actions Runner ]"

RUNNER_SERVICE=$(systemctl --user list-units --type=service --no-pager 2>/dev/null \
    | grep "actions.runner" | awk '{print $1}' | head -1)

if [ -n "$RUNNER_SERVICE" ]; then
    STATUS=$(systemctl --user is-active "$RUNNER_SERVICE" 2>/dev/null || echo "unknown")
    if [ "$STATUS" = "active" ]; then
        ok "Runner actif : $RUNNER_SERVICE"
    else
        fail "Runner inactif ($STATUS) : $RUNNER_SERVICE"
    fi
else
    fail "Runner non installé"
fi

# --- PIPELINE IMPORTS ---
echo ""
echo "[ Pipeline Python ]"

if podman image exists rugby-ai/pipeline:latest 2>/dev/null; then
    if RESULT=$(podman run --rm rugby-ai/pipeline:latest \
        python3.12 -c "import torch; import cv2; from ultralytics import YOLO; print('imports OK')" 2>/dev/null); then
        ok "Imports pipeline : $RESULT"
    else
        fail "Imports pipeline KO (torch / cv2 / ultralytics)"
    fi
else
    warn "Image pipeline absente — test imports ignoré"
fi

# --- RÉSUMÉ ---
echo ""
echo "════════════════════════════════════════"
if [ "$ERRORS" -eq 0 ]; then
    echo -e "  ${GREEN}Tous les checks OK${NC}"
else
    echo -e "  ${RED}$ERRORS erreur(s) détectée(s)${NC}"
fi
echo "════════════════════════════════════════"
echo ""

exit "$ERRORS"
