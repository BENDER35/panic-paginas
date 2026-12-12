#!/usr/bin/env bash
# Construye el ZIP de una release desde un tag (defecto: v1.0.0).
# Uso: scripts/build-release-zip.sh [tag]
set -euo pipefail
TAG="${1:-v1.0.0}"
git rev-parse "$TAG" >/dev/null 2>&1 || { echo "ERROR: tag '$TAG' no existe" >&2; exit 1; }
mkdir -p dist
OUT="dist/panic-paginas-${TAG}.zip"
git archive --format=zip --prefix="panic-paginas-${TAG}/" -o "$OUT" "$TAG"
echo "$OUT"
