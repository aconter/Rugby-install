#!/usr/bin/env bash
# modules/04_build.sh — Construction des images Podman
# Sourcé par bootstrap.sh

info "=== [4/5] Build des images Podman ==="

CONTAINERS_DIR="${SCRIPT_DIR}/containers"

build_image() {
    local containerfile="$1"
    local tag="$2"
    local label="$3"

    if podman image exists "${tag}" 2>/dev/null; then
        info "Image ${label} déjà présente — skip (utiliser reset.sh pour forcer)"
    else
        info "Build ${label} (peut prendre 15-25 min la première fois)..."
        podman build \
            --file "${CONTAINERS_DIR}/${containerfile}" \
            --tag "${tag}" \
            --layers \
            "${SCRIPT_DIR}" \
            && success "Image ${label} construite" \
            || error "Échec du build ${label}"
    fi
}

build_image "Containerfile.pipeline"  "rugby-ai/pipeline:latest"  "pipeline (YOLO + stats)"
build_image "Containerfile.dashboard" "rugby-ai/dashboard:latest" "dashboard (Streamlit)"

success "[4/5] Images construites"
podman images | grep rugby-ai
