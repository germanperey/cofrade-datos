#!/usr/bin/env bash
# © 2026 Cofrade News. Guardado seguro de datos (02-12-2026): sube el commit del robot aunque otra corrida haya llegado antes.
# Antes: «git pull --rebase -X theirs» no resuelve un archivo borrado en un lado y cambiado en el otro (modify/delete) y la corrida
# perdía TODOS los datos del día (pasó el 02-12 con un caché de datos/fixtures). Ahora ese caso se resuelve quedándose con lo de
# esta corrida (el dato más nuevo) y, si aun así falla, se aborta limpio y se reintenta.
# Regla 591 (25-12-2026, Agente reparador): un rebase mezcla los JSON línea por línea y dejó un informe híbrido («ok»: true con
# las «fallas» de la corrida anterior: Auditor de audios en rojo sin falla real). GUARDAR_ENTERO="a.json b.json" deja esos
# archivos exactamente como los escribió esta corrida, después del rebase.
set -u
ENTERO=$(mktemp -d)
for f in ${GUARDAR_ENTERO:-}; do [ -f "$f" ] && mkdir -p "$ENTERO/$(dirname "$f")" && cp "$f" "$ENTERO/$f"; done
entero() {
  local cambio=0
  for f in ${GUARDAR_ENTERO:-}; do
    [ -f "$ENTERO/$f" ] || continue
    cmp -s "$ENTERO/$f" "$f" || { cp "$ENTERO/$f" "$f"; git add "$f"; cambio=1; }
  done
  [ $cambio = 1 ] && git commit -q --amend --no-edit
  return 0
}
for i in 1 2 3 4; do
  if git pull -q --rebase -X theirs origin main; then
    entero; git push -q && exit 0
  else
    for n in 1 2 3 4 5 6 7 8; do
      c=$(git diff --name-only --diff-filter=U)
      [ -z "$c" ] && break
      for f in $c; do
        if git cat-file -e "REBASE_HEAD:$f" 2>/dev/null; then git checkout -q REBASE_HEAD -- "$f" && git add "$f"; else git rm -q --cached "$f" 2>/dev/null; rm -f "$f"; fi
      done
      GIT_EDITOR=true git rebase --continue >/dev/null 2>&1 || true
    done
    if [ -d .git/rebase-merge ] || [ -d .git/rebase-apply ]; then git rebase --abort 2>/dev/null; else entero; git push -q && exit 0; fi
  fi
  sleep $((5 + i * 5))
done
echo "::error::no se pudo guardar después de 4 intentos"; exit 1
