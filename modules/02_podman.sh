#!/usr/bin/env bash
# modules/02_podman.sh — Installation et configuration Podman rootless
# Sourcé par bootstrap.sh

info "=== [2/5] Podman ==="

# Installation
if ! command -v podman &>/dev/null; then
    info "Installation de Podman..."
    sudo dnf install -y podman podman-compose
else
    success "Podman déjà installé : $(podman --version)"
fi

if ! command -v podman-compose &>/dev/null; then
    sudo dnf install -y podman-compose 2>/dev/null || \
        python3.12 -m pip install --user podman-compose
fi

# Rootless — vérifier les sub-uid/gid
if ! grep -q "^${USER}:" /etc/subuid 2>/dev/null; then
    info "Configuration rootless (subuid/subgid)..."
    sudo usermod --add-subuids 100000-165535 --add-subgids 100000-165535 "${USER}"
    podman system migrate
else
    success "Rootless déjà configuré"
fi

# Socket utilisateur (pour systemd)
systemctl --user enable --now podman.socket 2>/dev/null || \
    warn "Socket Podman utilisateur non activé — non critique"

# Alias docker → podman
if ! grep -q "alias docker=podman" "${HOME}/.bashrc" 2>/dev/null; then
    echo "alias docker=podman" >> "${HOME}/.bashrc"
fi

# Registries — s'assurer que docker.io est dans la liste
REGISTRIES_CONF="${HOME}/.config/containers/registries.conf"
mkdir -p "$(dirname "${REGISTRIES_CONF}")"
if [[ ! -f "${REGISTRIES_CONF}" ]]; then
    cat > "${REGISTRIES_CONF}" << 'EOF'
[registries.search]
registries = ['docker.io', 'quay.io', 'registry.access.redhat.com']
EOF
fi

# Test rapide
info "Test Podman..."
if podman run --rm docker.io/library/hello-world &>/dev/null; then
    success "Podman rootless fonctionnel"
else
    warn "Test hello-world échoué — vérifier la connexion réseau"
fi

success "[2/5] Podman prêt : $(podman --version)"
