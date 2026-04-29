#!/usr/bin/env bash
# modules/03_clone.sh — Clone les repos rugby-ai et rugby-ai-config
# Sourcé par bootstrap.sh

info "=== [3/5] Clone des repos ==="

SSH_KEY="${HOME}/.ssh/rugby_ai_ed25519"
GIT_SSH_CMD="ssh -i ${SSH_KEY} -o StrictHostKeyChecking=no"

clone_or_pull() {
    local repo_url="$1"
    local target_dir="$2"
    local name="$3"

    if [[ -d "${target_dir}/.git" ]]; then
        info "${name} déjà cloné — mise à jour..."
        GIT_SSH_COMMAND="${GIT_SSH_CMD}" git -C "${target_dir}" pull --ff-only || \
            warn "${name} : pull impossible (modifications locales ?) — on continue"
    else
        info "Clone de ${name}..."
        GIT_SSH_COMMAND="${GIT_SSH_CMD}" git clone "${repo_url}" "${target_dir}" || \
            error "Impossible de cloner ${name}. Vérifier que le repo existe et que la clé SSH est ajoutée."
        success "${name} cloné dans ${target_dir}"
    fi
}

clone_or_pull "${RUGBY_AI_REPO}" "${RUGBY_AI_DIR}" "rugby-ai"

# rugby-ai-config est optionnel au démarrage
if GIT_SSH_COMMAND="${GIT_SSH_CMD}" git ls-remote "${RUGBY_AI_CONFIG_REPO}" &>/dev/null; then
    clone_or_pull "${RUGBY_AI_CONFIG_REPO}" "${RUGBY_AI_CONFIG_DIR}" "rugby-ai-config"
else
    warn "rugby-ai-config introuvable ou pas encore créé — on continue sans"
    mkdir -p "${RUGBY_AI_CONFIG_DIR}"
fi

# Créer les dossiers de données (non versionnés)
info "Création des dossiers de données..."
mkdir -p \
    "${HOME}/rugby-videos" \
    "${RUGBY_AI_DIR}/data/raw_videos" \
    "${RUGBY_AI_DIR}/data/tagged" \
    "${RUGBY_AI_DIR}/data/outputs" \
    "${RUGBY_AI_DIR}/models"

# Lien symbolique raw_videos → ~/rugby-videos pour faciliter le dépôt des vidéos
if [[ ! -L "${RUGBY_AI_DIR}/data/raw_videos" ]]; then
    rmdir "${RUGBY_AI_DIR}/data/raw_videos" 2>/dev/null || true
    ln -sf "${HOME}/rugby-videos" "${RUGBY_AI_DIR}/data/raw_videos"
fi

success "[3/5] Repos clonés"
