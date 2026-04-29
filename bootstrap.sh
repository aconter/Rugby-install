#!/usr/bin/env bash
# bootstrap.sh — Installation complète Rugby AI sur AlmaLinux 10
# Usage : bash bootstrap.sh
# Idempotent : peut être relancé sans tout casser

set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
GITHUB_USER="aconter"
RUGBY_AI_REPO="git@github.com:${GITHUB_USER}/rugby-ai.git"
RUGBY_AI_CONFIG_REPO="git@github.com:${GITHUB_USER}/rugby-ai-config.git"
RUGBY_AI_DIR="${HOME}/rugby-ai"
RUGBY_AI_CONFIG_DIR="${HOME}/rugby-ai-config"

export GITHUB_USER RUGBY_AI_REPO RUGBY_AI_CONFIG_REPO RUGBY_AI_DIR RUGBY_AI_CONFIG_DIR SCRIPT_DIR

RED='\033[0;31m'; GREEN='\033[0;32m'; YELLOW='\033[1;33m'; BLUE='\033[0;34m'; NC='\033[0m'
info()    { echo -e "${BLUE}[INFO]${NC} $*"; }
success() { echo -e "${GREEN}[OK]${NC}   $*"; }
warn()    { echo -e "${YELLOW}[WARN]${NC} $*"; }
error()   { echo -e "${RED}[ERR]${NC}  $*"; exit 1; }

echo ""
echo "╔══════════════════════════════════════════════════╗"
echo "║         Rugby AI — Bootstrap AlmaLinux 10        ║"
echo "╚══════════════════════════════════════════════════╝"
echo ""

# Vérifier qu'on est bien sur AlmaLinux 10
if ! grep -q "AlmaLinux" /etc/os-release 2>/dev/null; then
    warn "Ce script est conçu pour AlmaLinux 10. Continuer quand même ? [oui/non]"
    read -r confirm
    [[ "$confirm" == "oui" ]] || error "Installation annulée."
fi

# Lancer les modules dans l'ordre
source "${SCRIPT_DIR}/modules/00_system.sh"
source "${SCRIPT_DIR}/modules/01_ssh.sh"
source "${SCRIPT_DIR}/modules/02_podman.sh"
source "${SCRIPT_DIR}/modules/03_clone.sh"
source "${SCRIPT_DIR}/modules/04_build.sh"
source "${SCRIPT_DIR}/modules/05_verify.sh"

echo ""
echo "╔══════════════════════════════════════════════════╗"
echo "║              Installation terminée !             ║"
echo "╚══════════════════════════════════════════════════╝"
echo ""
success "Projet Rugby AI prêt dans ${RUGBY_AI_DIR}"
echo ""
echo "  Démarrer le dashboard :  cd ~/rugby-ai/containers && podman-compose --profile dashboard up -d"
echo "  Analyser une vidéo    :  podman-compose --profile analysis run --rm pipeline data/raw_videos/match.mp4"
echo "  Reset complet         :  bash ${SCRIPT_DIR}/reset.sh"
echo ""
