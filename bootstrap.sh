#!/usr/bin/env bash
# bootstrap.sh — Installation complète Rugby AI sur AlmaLinux 10
# Usage : bash bootstrap.sh

set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"

RED='\033[0;31m'; GREEN='\033[0;32m'; YELLOW='\033[1;33m'; BLUE='\033[0;34m'; NC='\033[0m'
info()    { echo -e "${BLUE}[INFO]${NC} $*"; }
success() { echo -e "${GREEN}[OK]${NC}   $*"; }
warn()    { echo -e "${YELLOW}[WARN]${NC} $*"; }
error()   { echo -e "${RED}[ERR]${NC}  $*"; exit 1; }

export SCRIPT_DIR info success warn error

echo ""
echo "╔══════════════════════════════════════════════════╗"
echo "║         Rugby AI — Bootstrap AlmaLinux 10        ║"
echo "╚══════════════════════════════════════════════════╝"
echo ""

if ! grep -q "AlmaLinux" /etc/os-release 2>/dev/null; then
    warn "Ce script est conçu pour AlmaLinux 10. Continuer quand même ? [oui/non]"
    read -r confirm
    [[ "$confirm" == "oui" ]] || error "Installation annulée."
fi

# --- Étape 1 : Bash (obligatoire avant Ansible) ---
source "${SCRIPT_DIR}/modules/00_system.sh"   # packages + Ansible
source "${SCRIPT_DIR}/modules/01_ssh.sh"       # clé SSH + enregistrement GitHub

# --- Étape 2 : Ansible prend le relais ---
info "Lancement du playbook Ansible..."
echo ""

ansible-playbook \
    "${SCRIPT_DIR}/ansible/site.yml" \
    --inventory "${SCRIPT_DIR}/ansible/inventory/localhost.ini" \
    --extra-vars "script_dir=${SCRIPT_DIR}" \
    -v

echo ""
echo "╔══════════════════════════════════════════════════╗"
echo "║              Installation terminée !             ║"
echo "╚══════════════════════════════════════════════════╝"
echo ""
success "Projet Rugby AI prêt dans \${HOME}/rugby-ai"
echo ""
echo "  Dashboard  : cd ~/rugby-ai/containers && podman-compose --profile dashboard up -d"
echo "  Analyse    : podman-compose --profile analysis run --rm pipeline data/raw_videos/match.mp4"
echo "  Reset      : bash ${SCRIPT_DIR}/reset.sh"
echo ""
