#!/usr/bin/env bash
# modules/00_system.sh — Packages système AlmaLinux 10
# Sourcé par bootstrap.sh

info "=== [0/5] Système AlmaLinux 10 ==="

# Mise à jour initiale
info "Mise à jour du système..."
sudo dnf update -y -q

# EPEL 10
if ! rpm -q epel-release &>/dev/null; then
    info "Ajout du dépôt EPEL 10..."
    sudo dnf install -y epel-release
    sudo dnf update -y -q
else
    success "EPEL déjà installé"
fi

# CRB (CodeReady Builder) — nécessaire pour certaines dépendances
info "Activation du dépôt CRB..."
sudo dnf config-manager --set-enabled crb 2>/dev/null || \
sudo dnf config-manager --enable crb 2>/dev/null || \
warn "CRB non disponible — certaines dépendances pourraient manquer"

# RPM Fusion pour ffmpeg (licences)
if ! rpm -q rpmfusion-free-release &>/dev/null; then
    info "Ajout de RPM Fusion (pour ffmpeg)..."
    sudo dnf install -y \
        "https://mirrors.rpmfusion.org/free/el/rpmfusion-free-release-10.noarch.rpm" \
        2>/dev/null || warn "RPM Fusion non disponible — ffmpeg devra être installé manuellement"
fi

# Packages essentiels
info "Installation des packages système..."
sudo dnf install -y \
    git \
    curl \
    wget \
    vim \
    htop \
    python3.12 \
    python3.12-pip \
    python3.12-devel \
    gcc \
    gcc-c++ \
    cmake \
    mesa-libGL \
    glib2-devel \
    lm_sensors \
    sysbench

# ffmpeg (depuis RPM Fusion ou EPEL)
if ! command -v ffmpeg &>/dev/null; then
    info "Installation de ffmpeg..."
    sudo dnf install -y ffmpeg ffmpeg-devel 2>/dev/null || \
        warn "ffmpeg non disponible — ajouter RPM Fusion manuellement"
else
    success "ffmpeg déjà installé : $(ffmpeg -version 2>&1 | head -1)"
fi

# Python 3.12 comme python3 par défaut
sudo alternatives --install /usr/bin/python3 python3 /usr/bin/python3.12 1 2>/dev/null || true

# Vérification GPU NVIDIA (optionnel)
if lspci | grep -qi nvidia; then
    info "GPU NVIDIA détecté — installation CUDA..."
    sudo dnf config-manager --add-repo \
        "https://developer.download.nvidia.com/compute/cuda/repos/rhel10/x86_64/cuda-rhel10.repo" \
        2>/dev/null || warn "Repo CUDA rhel10 non encore disponible — vérifier manuellement"
    sudo dnf install -y cuda-toolkit nvidia-driver 2>/dev/null || \
        warn "CUDA non installé — le pipeline tournera en CPU"
else
    info "Pas de GPU NVIDIA — pipeline en mode CPU (normal sur T490 sans MX250)"
fi

# Ansible core (le reste du bootstrap est en Ansible)
if ! command -v ansible &>/dev/null; then
    info "Installation d'ansible-core..."
    sudo dnf install -y ansible-core
fi

# Collections Ansible nécessaires
info "Installation des collections Ansible..."
ansible-galaxy collection install \
    containers.podman \
    community.general \
    --force-with-deps \
    2>/dev/null || true

success "[0/5] Système prêt"
echo "  Python  : $(python3.12 --version)"
echo "  Git     : $(git --version)"
echo "  Ansible : $(ansible --version | head -1)"
echo "  ffmpeg  : $(ffmpeg -version 2>&1 | head -1 | cut -d' ' -f1-3)"
