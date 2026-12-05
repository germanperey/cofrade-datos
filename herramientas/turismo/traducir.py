"""Traduce el fragmento de Turismo a EN, PT, FR y DE con un diccionario (memoria viva: i18n/<l>.json).

  python3 traducir.py pendientes <l> <salida.json>      → textos en español que aún no tienen traducción
  python3 traducir.py todos      → arma sitio/turismo/seccion-<l>.html para en, pt, fr y de (falla si falta algún texto)
  python3 traducir.py juntar <l> <archivos.json…>  → suma traducciones nuevas a la memoria i18n/<l>.json
"""
import html, json, os, re, sys

AQUI = os.path.dirname(os.path.abspath(__file__))
ATTRS = ("aria-label", "title", "alt", "data-n", "data-t", "data-h", "placeholder")
_ART = re.compile(r'(\s(?:%s)=")([^"]*)(")' % "|".join(ATTRS))
_BLOQUES = re.compile(r"(<style\b.*?</style>|<script\b.*?</script>)", re.S)
_TXT = re.compile(r">([^<]+)<")
_SOLO_SIMB = re.compile(r"^[\s\d.,:;%$+\-–·•()/°ºª#*‹›«»!?¡¿'\"]*$")


def clave(t):
    return re.sub(r"\s+", " ", html.unescape(t)).strip()


def necesita(k):
    return bool(k) and not _SOLO_SIMB.match(k)


_PRECIO = re.compile(r"^(.+?)( · \$[\d.]+)$")   # «Hostal, cabaña o similar · estimación · $23.725»: se traduce sin el precio


def base(k):
    m = _PRECIO.match(k)
    return (m.group(1), m.group(2)) if m else (k, "")


def recorrer(h, f):
    """Aplica f(texto_original) -> texto_nuevo a cada texto visible y atributo traducible, fuera de <style>/<script>."""
    partes = _BLOQUES.split(h)
    for i in range(0, len(partes), 2):
        p = partes[i]
        p = _TXT.sub(lambda m: ">" + f(m.group(1), True) + "<", p)
        p = re.sub(r"<[^>]+>", lambda m: _ART.sub(lambda a: a.group(1) + f(a.group(2), False) + a.group(3), m.group(0)), p)
        partes[i] = p
    return "".join(partes)


def textos(h):
    vistos = []
    def f(t, es_txt):
        k = base(clave(t))[0]
        if necesita(k) and k not in vistos:
            vistos.append(k)
        return t
    recorrer(h, f)
    return vistos


def memoria(l):
    p = os.path.join(AQUI, "i18n", l + ".json")
    return json.load(open(p, encoding="utf-8")) if os.path.exists(p) else {}


IDIOMAS = ("en", "pt", "fr", "de")
# textos que arma el programa de la sección (en <script>)
JS_TX = {
    "'Dirección: '": {"en": "'Address: '", "pt": "'Endereço: '", "fr": "'Adresse : '", "de": "'Adresse: '"},
    "'Horario: '": {"en": "'Opening hours: '", "pt": "'Horário: '", "fr": "'Horaires : '", "de": "'Öffnungszeiten: '"},
    "'fuente'": {"en": "'source'", "pt": "'fonte'", "fr": "'source'", "de": "'Quelle'"},
    "'Cómo llegar'": {"en": "'Get directions'", "pt": "'Como chegar'", "fr": "'Itinéraire'", "de": "'Route'"},
    "'Cerrar'": {"en": "'Close'", "pt": "'Fechar'", "fr": "'Fermer'", "de": "'Schließen'"},
    "'Sitio oficial'": {"en": "'Official website'", "pt": "'Site oficial'", "fr": "'Site officiel'", "de": "'Offizielle Website'"},
    "'Mostrando '": {"en": "'Showing '", "pt": "'Mostrando '", "fr": "'Affichage : '", "de": "'Angezeigt: '"},
    "' de '": {"en": "' of '", "pt": "' de '", "fr": "' sur '", "de": "' von '"},
    "'sin dato oficial'": {"en": "'no official data'", "pt": "'sem dado oficial'", "fr": "'pas de donnée officielle'", "de": "'keine offiziellen Daten'"},
    "' + alojamiento'": {"en": "' + lodging'", "pt": "' + hospedagem'", "fr": "' + hébergement'", "de": "' + Unterkunft'"},
    "'Supuestos: '": {"en": "'Assumptions: '", "pt": "'Premissas: '", "fr": "'Hypothèses : '", "de": "'Annahmen: '"},
    "'Ciudad del día: '": {"en": "'City of the day: '", "pt": "'Cidade do dia: '", "fr": "'Ville du jour : '", "de": "'Stadt des Tages: '"},
    "'. Elige otra en la lista o con las flechas del teclado.'": {"en": "'. Pick another from the list or with the arrow keys.'", "pt": "'. Escolha outra na lista ou com as setas do teclado.'",
                                                                   "fr": "'. Choisissez-en une autre dans la liste ou avec les flèches du clavier.'", "de": "'. Wähle eine andere aus der Liste oder mit den Pfeiltasten.'"},
}


def aplicar(h, l, D):
    faltan = []
    def f(t, es_txt):
        k = clave(t)
        if not necesita(k):
            return t
        kb, suf = base(k)
        if kb not in D:
            faltan.append(kb); return t
        lead = t[: len(t) - len(t.lstrip())]; tail = t[len(t.rstrip()):]
        return lead + html.escape(D[kb] + suf, quote=not es_txt) + tail
    out = recorrer(h, f)
    for a, tr in JS_TX.items():
        assert out.count(a) == 1, a
        out = out.replace(a, tr[l])
    out = out.replace('<div id="turismo" class="tur">', f'<div id="turismo" class="tur" lang="{ {"pt": "pt-BR"}.get(l, l) }">', 1)
    return out, faltan


if __name__ == "__main__":
    modo = sys.argv[1]
    if modo == "pendientes":
        es = open(os.path.join(AQUI, "../../sitio/turismo/seccion.html"), encoding="utf-8").read()
        D = memoria(sys.argv[2])
        p = [k for k in textos(es) if k not in D]
        json.dump(p, open(sys.argv[3], "w", encoding="utf-8"), ensure_ascii=False, indent=0)
        print(len(p), "pendientes,", sum(len(x) for x in p), "caracteres")
    elif modo == "juntar":
        l = sys.argv[2]; D = memoria(l); n0 = len(D)
        for a in sys.argv[3:]:
            D.update({k: v for k, v in json.load(open(a, encoding="utf-8")).items() if isinstance(v, str) and v.strip()})
        os.makedirs(os.path.join(AQUI, "i18n"), exist_ok=True)
        json.dump(D, open(os.path.join(AQUI, "i18n", l + ".json"), "w", encoding="utf-8"), ensure_ascii=False, indent=0, sort_keys=True)
        print(l, n0, "->", len(D))
    elif modo == "todos":
        es = open(os.path.join(AQUI, "../../sitio/turismo/seccion.html"), encoding="utf-8").read()
        mal = 0
        for l in IDIOMAS:
            out, faltan = aplicar(es, l, memoria(l))
            if faltan:
                mal += 1; print(l, "faltan", len(faltan), faltan[:5]); continue
            open(os.path.join(AQUI, f"../../sitio/turismo/seccion-{l}.html"), "w", encoding="utf-8").write(out)
            print(l, "ok", len(out))
        sys.exit(1 if mal else 0)
