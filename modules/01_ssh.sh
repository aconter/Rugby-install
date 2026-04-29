#!/usr/bin/env bash
# modules/01_ssh.sh — Génération clé SSH + enregistrement GitHub
# Sourcé par bootstrap.sh

info "=== [1/5] Clé SSH pour GitHub ==="

SSH_KEY="${HOME}/.ssh/rugby_ai_ed25519"

mkdir -p "${HOME}/.ssh"
chmod 700 "${HOME}/.ssh"

if [[ -f "${SSH_KEY}" ]]; then
    success "Clé SSH déjà présente : ${SSH_KEY}"
else
    info "Génération d'une nouvelle clé SSH..."
    ssh-keygen -t ed25519 -f "${SSH_KEY}" -N "" -C "rugby-ai@$(hostname)"
    success "Clé SSH générée"
fi

# Configurer SSH pour utiliser cette clé avec GitHub
SSH_CONFIG="${HOME}/.ssh/config"
if ! grep -q "rugby-ai-github" "${SSH_CONFIG}" 2>/dev/null; then
    cat >> "${SSH_CONFIG}" << EOF

# Rugby AI — GitHub
Host rugby-ai-github
    HostName github.com
    User git
    IdentityFile ${SSH_KEY}
    IdentitiesOnly yes
EOF
    chmod 600 "${SSH_CONFIG}"
    info "Config SSH ajoutée"
fi

# Afficher la clé publique
echo ""
echo "┌──────────────────────────────────────────────────────────────┐"
echo "│  AJOUTER CETTE CLÉ PUBLIQUE SUR GITHUB                      │"
echo "│  https://github.com/settings/ssh/new                        │"
echo "│  Title : rugby-ai-$(hostname)                               │"
echo "└──────────────────────────────────────────────────────────────┘"
echo ""
cat "${SSH_KEY}.pub"
echo ""

read -rp "Appuie sur ENTRÉE une fois la clé ajoutée sur GitHub..."

# Tester la connexion
info "Test de connexion GitHub..."
if ssh -o StrictHostKeyChecking=no -i "${SSH_KEY}" git@github.com 2>&1 | grep -q "successfully authenticated"; then
    success "Connexion GitHub OK pour ${GITHUB_USER}"
else
    warn "La connexion GitHub n'a pas pu être vérifiée automatiquement."
    warn "Si tu viens d'ajouter la clé, c'est normal — on continue."
fi

success "[1/5] SSH prêt"
