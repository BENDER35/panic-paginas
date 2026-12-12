#!/usr/bin/env bash
# Espeyu bidireccional GitHub <-> GitLab (usado por ambos CI).
# Variables requeridas: MIRROR_SOURCE_URL, MIRROR_DEST_URL
# Nunca imprime las URLs: pueden contener tokens embebidos.
set -euo pipefail

: "${MIRROR_SOURCE_URL:?falta MIRROR_SOURCE_URL}"
: "${MIRROR_DEST_URL:?falta MIRROR_DEST_URL}"

TMP="$(mktemp -d)"
trap 'rm -rf "$TMP"' EXIT

refs() { # refs <url> -> "sha<espacio>ref" normalizado (sin HEAD)
  git ls-remote --heads --tags "$1" 2>/dev/null | sort -k2 || true
}

SRC_REFS="$(refs "$MIRROR_SOURCE_URL")"
DST_REFS="$(refs "$MIRROR_DEST_URL")"
if [ -z "$SRC_REFS" ]; then
  echo "ERROR: el origen está vacío; se aborta para no borrar el destino." >&2
  exit 1
fi
if [ "$SRC_REFS" = "$DST_REFS" ]; then
  echo "Espeyo: origen y destino ya están idénticos; nada que hacer."
  exit 0
fi

# Clona el origen como espejo completo en un directorio temporal.
git clone --quiet --mirror "$MIRROR_SOURCE_URL" "$TMP/src.git"

# Guarda de seguridad: aborta si el destino tiene algo que el origen no
# tiene (divergencia o borrados), en vez de sobrescribir con --mirror.
# OJO: la comprobación debe hacerse en un clone SEPARADO. Si se fetchean
# refs del destino dentro de src.git, `push --mirror` intentaría subirlas
# y GitLab las rechaza ("deny updating a hidden ref").
if [ -n "$DST_REFS" ]; then
  git clone --quiet --mirror "$MIRROR_DEST_URL" "$TMP/check.git"
  git -C "$TMP/check.git" fetch --quiet "$MIRROR_SOURCE_URL" \
      '+refs/heads/*:refs/check-src/*' '+refs/tags/*:refs/check-src-tags/*' || true
  while read -r sha ref; do
    [ -n "${sha:-}" ] || continue
    case "$ref" in
      refs/heads/*)
        branch="${ref#refs/heads/}"
        if ! git -C "$TMP/src.git" show-ref --verify --quiet "refs/heads/$branch"; then
          echo "ERROR: el destino tiene la rama '$branch' ausente en el origen (posible borrado). Aborto." >&2
          exit 1
        fi
        if ! git -C "$TMP/check.git" merge-base --is-ancestor "$sha" "refs/check-src/$branch"; then
          echo "ERROR: divergencia en la rama '$branch' (el destino no es ancestro del origen). Resuélvelo a mano." >&2
          exit 1
        fi
        ;;
      refs/tags/*)
        tag="${ref#refs/tags/}"
        if ! git -C "$TMP/src.git" show-ref --verify --quiet "refs/tags/$tag"; then
          echo "ERROR: el destino tiene el tag '$tag' ausente en el origen. Aborto." >&2
          exit 1
        fi
        dst_commit="$(git -C "$TMP/check.git" rev-parse "$sha^{commit}" 2>/dev/null || echo "$sha")"
        src_commit="$(git -C "$TMP/src.git" rev-parse "refs/tags/$tag^{commit}")"
        if [ "$dst_commit" != "$src_commit" ]; then
          echo "ERROR: el tag '$tag' apunta a commits distintos en origen y destino. Aborto." >&2
          exit 1
        fi
        ;;
    esac
  done <<EOF
$DST_REFS
EOF
fi

echo "Espeyo: empujando al destino (push --mirror)..."
git -C "$TMP/src.git" push --quiet --mirror "$MIRROR_DEST_URL"
echo "Espeyo: sincronización completada."
