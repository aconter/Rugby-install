#!/usr/bin/env bash
# bootstrap.sh — Bootstrap LOCAL sur AlmaLinux 10
# Pour un provisioning distant depuis GitHub, utiliser provision.yml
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
echo "║      Rugby AI — Bootstrap local AlmaLinux 10     ║"
echo "║  (provisioning distant → GitHub Actions)         ║"
echo "╚══════════════════════════════════════════════════╝"
echo ""

if ! grep -q "AlmaLinux" /etc/os-release 2>/dev/null; then
    warn "Ce script est conçu pour AlmaLinux 10. Continuer quand même ? [oui/non]"
    read -r confirm
    [[ "$confirm" == "oui" ]] || error "Installation annulée."
fi

# Étape 1 bash : installe les packages + Ansible (bootstrapper lui-même)
source "${SCRIPT_DIR}/modules/00_system.sh"

# Étape 2 bash : génère la clé SSH et pause GitHub
# (en distant cette étape est remplacée par le secret RUGBY_GIT_SSH_PRIVATE_KEY)
source "${SCRIPT_DIR}/modules/01_ssh.sh"

# Étape 3 : Ansible prend le relais (connexion locale)
info "Lancement du playbook Ansible (mode local)..."
echo ""

ansible-playbook \
    "${SCRIPT_DIR}/ansible/site.yml" \
    --inventory "${SCRIPT_DIR}/ansible/inventory/localhost.ini" \
    --extra-vars "target_hosts=local script_dir=${SCRIPT_DIR}" \
    --skip-tags system \
    -v

# Le tag system est skippé ici car 00_system.sh l'a déjà fait en bash
# En distant (provision.yml), le rôle system tourne normalement via Ansible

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
