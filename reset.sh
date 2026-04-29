#!/usr/bin/env bash
# reset.sh — Détruit le projet et relance depuis zéro
# La clé SSH est conservée (pas besoin de re-enregistrer sur GitHub)

set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"

RED='\033[0;31m'; YELLOW='\033[1;33m'; NC='\033[0m'

echo ""
echo -e "${RED}╔══════════════════════════════════════════════════╗${NC}"
echo -e "${RED}║              RESET COMPLET — Rugby AI            ║${NC}"
echo -e "${RED}╚══════════════════════════════════════════════════╝${NC}"
echo ""
echo -e "${YELLOW}Ce script va supprimer :${NC}"
echo "  • ~/rugby-ai"
echo "  • ~/rugby-ai-config"
echo "  • Tous les conteneurs Podman actifs"
echo ""
echo -e "${YELLOW}Ce script va CONSERVER :${NC}"
echo "  • Clé SSH (~/.ssh/rugby_ai_ed25519)"
echo "  • Les vidéos brutes (si dans ~/rugby-videos)"
echo ""

read -rp "Supprimer aussi les images Podman ? (long à rebuilder ~20min) [oui/non] : " rm_images
read -rp "Confirmer le reset complet [oui/non] : " confirm
[[ "$confirm" == "oui" ]] || { echo "Annulé."; exit 0; }

echo ""
echo "Arrêt des conteneurs..."
podman stop --all 2>/dev/null || true
podman rm --all 2>/dev/null || true

if [[ "$rm_images" == "oui" ]]; then
    echo "Suppression des images Podman..."
    podman rmi --all --force 2>/dev/null || true
fi

echo "Suppression des répertoires..."
rm -rf "${HOME}/rugby-ai"
rm -rf "${HOME}/rugby-ai-config"

echo "Relance du bootstrap..."
bash "${SCRIPT_DIR}/bootstrap.sh"
