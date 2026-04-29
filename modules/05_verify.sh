#!/usr/bin/env bash
# modules/05_verify.sh — Tests de santé post-installation
# Sourcé par bootstrap.sh

info "=== [5/5] Vérification ==="

ERRORS=0

check() {
    local label="$1"
    local cmd="$2"
    if eval "${cmd}" &>/dev/null; then
        success "${label}"
    else
        warn "ÉCHEC : ${label}"
        ERRORS=$((ERRORS + 1))
    fi
}

check "Python 3.12"          "python3.12 --version"
check "Git"                  "git --version"
check "ffmpeg"               "ffmpeg -version"
check "Podman"               "podman --version"
check "podman-compose"       "podman-compose --version"
check "Rootless Podman"      "podman run --rm docker.io/library/alpine echo ok"
check "Image pipeline"       "podman image exists rugby-ai/pipeline:latest"
check "Image dashboard"      "podman image exists rugby-ai/dashboard:latest"
check "Repo rugby-ai"        "[[ -d ${RUGBY_AI_DIR}/.git ]]"
check "Dossier videos"       "[[ -d ${HOME}/rugby-videos ]]"

# Test fonctionnel pipeline — import Python dans le conteneur
info "Test import Python dans le conteneur pipeline..."
if podman run --rm rugby-ai/pipeline:latest \
    python3.12 -c "import torch; import cv2; from ultralytics import YOLO; print('OK')" 2>/dev/null; then
    success "Pipeline : torch + cv2 + ultralytics importables"
else
    warn "Pipeline : test import échoué — vérifier les requirements"
    ERRORS=$((ERRORS + 1))
fi

# Résumé
echo ""
if [[ ${ERRORS} -eq 0 ]]; then
    success "Tous les tests passés — installation complète"
else
    warn "${ERRORS} problème(s) détecté(s) — voir les messages ci-dessus"
fi

# Infos système
echo ""
echo "─── Infos système ───────────────────────────────────"
echo "  OS      : $(grep PRETTY_NAME /etc/os-release | cut -d= -f2 | tr -d '\"')"
echo "  CPU     : $(grep 'model name' /proc/cpuinfo | head -1 | cut -d: -f2 | xargs)"
echo "  RAM     : $(free -h | awk '/^Mem:/ {print $2}')"
echo "  Disque  : $(df -h "${HOME}" | awk 'NR==2 {print $4 " libres sur " $2}')"
echo "  Podman  : $(podman --version)"
echo "  Python  : $(python3.12 --version)"
nvidia-smi --query-gpu=name,memory.total --format=csv,noheader 2>/dev/null && echo "  GPU     : NVIDIA détecté" || echo "  GPU     : CPU seul"
echo "─────────────────────────────────────────────────────"
