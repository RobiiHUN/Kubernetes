#!/usr/bin/env bash
set -euo pipefail

PROJECT_DIR="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
CHART_DIR="$PROJECT_DIR/helm/f9ilexhw"
TASK_NAMESPACE="f9ilex"
TASK_RELEASE="f9ilex-webapp"

if ! command -v helm >/dev/null 2>&1; then
    echo "Hiba: a Helm nincs telepítve." >&2
    exit 1
fi

helm lint "$CHART_DIR"

helm upgrade --install "$TASK_RELEASE" "$CHART_DIR" \
    --namespace "$TASK_NAMESPACE" \
    --create-namespace \
    --wait \
    --timeout 5m \
    "$@"

helm status "$TASK_RELEASE" --namespace "$TASK_NAMESPACE"
