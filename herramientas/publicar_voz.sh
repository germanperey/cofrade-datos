#!/usr/bin/env bash
# Publica la voz grabada en la publicación voz-AAAA-MM-DD (regla 265). La usan la grabación completa y el repaso (regla 584).
# Uso: bash herramientas/publicar_voz.sh AAAA-MM-DD   (desde la carpeta /tmp/vn/salida; GH_TOKEN y GITHUB_REPOSITORY en el entorno)
set -e
F="$1"; T="voz-$F"; cd /tmp/vn/salida
ls *.mp3 >/dev/null 2>&1 || { echo "No se grabó ningún idioma"; exit 1; }
gh release view "$T" -R "$GITHUB_REPOSITORY" >/dev/null 2>&1 || gh release create "$T" -R "$GITHUB_REPOSITORY" --title "Voz neuronal $F" --notes "Voz neuronal del lector «Escuchar» (regla 265). La genera .github/workflows/voz-neuronal.yml." --latest=false
# regla 671: un MP3 que ya está publicado con el mismo nombre (mismo contenido) no se resube; --clobber lo borraba unos segundos
# y el lector y el Auditor de voces recibían 404 (el sitio guarda esa respuesta). Solo se suben los MP3 nuevos.
YA=$(gh api "repos/$GITHUB_REPOSITORY/releases/tags/$T" --jq '.assets[] | select(.state == "uploaded") | .name')
SUBIR=""; for a in *.mp3; do printf '%s\n' "$YA" | grep -qxF "$a" || SUBIR="$SUBIR $a"; done
[ -z "$SUBIR" ] || gh release upload "$T" $SUBIR --clobber -R "$GITHUB_REPOSITORY"
# regla 720: --clobber borra el índice y lo sube de nuevo; si GitHub responde 500 justo entre medio (pasó el 30-12 a las 22:34), es.json,
# en.json y pt.json quedaban borrados hasta la grabación siguiente y el Auditor marcaba 404 por horas. Cada índice se sube solo, con
# hasta 4 intentos, y al final se confirma que todos están publicados; si alguno falta se sube otra vez.
subir_json() { for i in 1 2 3 4; do gh release upload "$T" "$1" --clobber -R "$GITHUB_REPOSITORY" && return 0; sleep $((i * 5)); done; return 1; }
for j in ??.json resumen.json; do subir_json "$j" || true; done
for v in 1 2 3; do
  YA=$(gh api "repos/$GITHUB_REPOSITORY/releases/tags/$T" --jq '.assets[] | select(.state == "uploaded") | .name' || true)
  FALTA=""; for j in ??.json resumen.json; do printf '%s\n' "$YA" | grep -qxF "$j" || FALTA="$FALTA $j"; done
  [ -z "$FALTA" ] && break
  echo "Índices que no quedaron publicados:$FALTA (vuelta $v)"; for j in $FALTA; do subir_json "$j" || true; done
done
[ -z "$FALTA" ] || { echo "No se pudieron publicar:$FALTA"; exit 1; }
NUEVOS=$(ls *.mp3 | tr '\n' ' ')
# regla 281: el MP3 anterior se deja 2 horas más (lectores y cachés que aún tienen el índice viejo); se borra en la grabación siguiente
VIEJO=$(date -u -d "-2 hours" +%Y-%m-%dT%H:%M:%SZ)
for a in $(gh api "repos/$GITHUB_REPOSITORY/releases/tags/$T" --jq ".assets[] | select(.created_at < \"$VIEJO\") | .name" | grep -E '^[a-z]{2}-[a-z0-9]+\.mp3$'); do
  case " $NUEVOS " in *" $a "*) ;; *) ls "${a%%-*}.json" >/dev/null 2>&1 && gh release delete-asset "$T" "$a" -y -R "$GITHUB_REPOSITORY" || true;; esac
done
cat resumen.json
