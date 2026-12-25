#!/usr/bin/env bash
# Publica la voz grabada en la publicación voz-AAAA-MM-DD (regla 265). La usan la grabación completa y el repaso (regla 584).
# Uso: bash herramientas/publicar_voz.sh AAAA-MM-DD   (desde la carpeta /tmp/vn/salida; GH_TOKEN y GITHUB_REPOSITORY en el entorno)
set -e
F="$1"; T="voz-$F"; cd /tmp/vn/salida
ls *.mp3 >/dev/null 2>&1 || { echo "No se grabó ningún idioma"; exit 1; }
gh release view "$T" -R "$GITHUB_REPOSITORY" >/dev/null 2>&1 || gh release create "$T" -R "$GITHUB_REPOSITORY" --title "Voz neuronal $F" --notes "Voz neuronal del lector «Escuchar» (regla 265). La genera .github/workflows/voz-neuronal.yml." --latest=false
gh release upload "$T" *.mp3 --clobber -R "$GITHUB_REPOSITORY"
gh release upload "$T" ??.json resumen.json --clobber -R "$GITHUB_REPOSITORY"
NUEVOS=$(ls *.mp3 | tr '\n' ' ')
# regla 281: el MP3 anterior se deja 2 horas más (lectores y cachés que aún tienen el índice viejo); se borra en la grabación siguiente
VIEJO=$(date -u -d "-2 hours" +%Y-%m-%dT%H:%M:%SZ)
for a in $(gh api "repos/$GITHUB_REPOSITORY/releases/tags/$T" --jq ".assets[] | select(.created_at < \"$VIEJO\") | .name" | grep -E '^[a-z]{2}-[a-z0-9]+\.mp3$'); do
  case " $NUEVOS " in *" $a "*) ;; *) ls "${a%%-*}.json" >/dev/null 2>&1 && gh release delete-asset "$T" "$a" -y -R "$GITHUB_REPOSITORY" || true;; esac
done
cat resumen.json
