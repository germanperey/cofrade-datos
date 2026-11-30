#!/usr/bin/env bash
# © 2026 Cofrade News. Edición segura (30-11-2026): espera la edición completa del día, la corrige (limpieza + cifras del Banco Central),
# sube la corrección a la rama «ediciones» y deja el veredicto de la puerta en /tmp/puerta.json y datos/puerta.json.
# Lo usan los flujos «Edición segura y PDF resumen» y «Envío de la mañana» (la puerta antes de las 7:00).
# Uso: bash herramientas/edicion_segura.sh [AAAA-MM-DD] [minutos de espera, 12 por defecto]   · Sale 0 envío permitido · 2 bloqueado
set -u
F="${1:-$(TZ=America/Santiago date +%F)}"
ESPERA="${2:-12}"
A=$(date -d "$F -1 day" +%F)
rm -f /tmp/ed.html /tmp/ayer.html
for i in $(seq 1 $((ESPERA * 2))); do
  git fetch -q --depth 2 origin ediciones 2>/dev/null && git show "origin/ediciones:Cofrade-News-$F.html" > /tmp/ed.html 2>/dev/null && grep -q 'class="tres"' /tmp/ed.html && break
  rm -f /tmp/ed.html; echo "Esperando la edición completa de $F ($i)"; sleep 30
done
git show "origin/ediciones:Cofrade-News-$A.html" > /tmp/ayer.html 2>/dev/null || rm -f /tmp/ayer.html
touch /tmp/ed.html
if [ -s /tmp/ed.html ]; then
  python3 herramientas/puerta.py /tmp/ed.html --hoy "$F" --ayer /tmp/ayer.html --corregir /tmp/ed-ok.html --json /tmp/puerta-1.json > /tmp/puerta-1.txt
  cat /tmp/puerta-1.txt
  if ! cmp -s /tmp/ed.html /tmp/ed-ok.html; then
    git config user.name "Cofrade News · edición segura"; git config user.email "actions@users.noreply.github.com"
    ok=0
    for i in 1 2 3; do
      rm -rf /tmp/rama && git worktree prune && git fetch -q --depth 1 origin ediciones && git worktree add -q /tmp/rama origin/ediciones
      git show "origin/ediciones:Cofrade-News-$F.html" > /tmp/rama/Cofrade-News-$F.html
      python3 herramientas/puerta.py "/tmp/rama/Cofrade-News-$F.html" --hoy "$F" --corregir "/tmp/rama/Cofrade-News-$F.html" > /dev/null
      (cd /tmp/rama && git add "Cofrade-News-$F.html" && git commit -qm "Edición $F: corrección automática de la puerta (limpieza y cifras del Banco Central)" && git push -q origin HEAD:ediciones) && ok=1 && break
      sleep 15
    done
    if [ "$ok" = 1 ]; then cp "/tmp/rama/Cofrade-News-$F.html" /tmp/ed.html; else echo "AVISO: no se pudo subir la corrección; la puerta juzga la versión corregida local"; cp /tmp/ed-ok.html /tmp/ed.html; fi
  fi
fi
python3 herramientas/puerta.py /tmp/ed.html --hoy "$F" --ayer /tmp/ayer.html --json /tmp/puerta.json
r=$?
python3 - "$F" <<'EOF'
import json, sys
v = json.load(open("/tmp/puerta.json", encoding="utf-8"))
try:
    v["correcciones"] = json.load(open("/tmp/puerta-1.json", encoding="utf-8")).get("correcciones", []) + v.get("correcciones", [])
except (OSError, ValueError):
    pass
json.dump(v, open("/tmp/puerta.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
json.dump(v, open("datos/puerta.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
EOF
exit $r
