#!/usr/bin/env python3
# © 2026 Cofrade News. Software propietario: todos los derechos reservados (Ley 17.336, Chile).
"""Guardián de idiomas (regla 170, 06-12-2026).

Germán: «las traducciones de Portugués, Francés y Alemán presentan muchos errores, porque traduce parcialmente algunos párrafos y deja
otros en español... Esto además de corregirlo debe ser un tema de revisión permanente por todos los Agentes Auditores y el Centinela».

Qué pasó el 06-12: la memoria viva de pt, fr y de quedó vacía («{}») en la rama «ediciones» y el mapa del día salió con 36 % de las
frases; el resto se veía en español. Este guardián corre solo en GitHub varias veces al día y:
  1. mide la cobertura de cada idioma contra el mapa inglés de la edición (window.__EN, que trae todas las frases traducibles);
  2. rellena lo que falte con los mapas de días anteriores y con la memoria viva y su respaldo (sin IA, por huella cyrb53);
  3. lo que siga faltando lo traduce el sitio (/i18n/resto, Workers AI, que valida las marcas <0>…</0> y {1}); lo que el sitio no
     alcanza por su tope diario lo traduce GitHub Models, gratis dentro de GitHub Actions (regla 214);
  4. si la memoria viva de un idioma se achica a menos del 80 % de su respaldo, la restaura (respaldo + lo nuevo);
  5. deja el informe en datos/salud-idiomas.json, que leen el Vigía, los Auditores y el Centinela.
Sale 0 si los 3 idiomas quedan sobre el 99 %; 1 si no (GitHub avisa por correo).

Uso: python3 herramientas/guardian_idiomas.py --ed <carpeta de la rama ediciones> --respaldo <carpeta de la rama idiomas-respaldo>
     [--fecha AAAA-MM-DD] [--sin-ia]
"""
import argparse
import datetime as dt
import glob
import json
import os
import re
import sys
import time
import urllib.request
import zoneinfo

IDIOMAS = ("pt", "fr", "de")
MINIMO = 0.99
SITIO = "https://www.cofrad.es"
RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def cyrb53(s, seed=0):
    """El mismo hash que usa el diario en el navegador (unidades UTF-16, Math.imul de 32 bits) → base36."""
    def imul(a, b):
        return ((a & 0xFFFFFFFF) * (b & 0xFFFFFFFF)) & 0xFFFFFFFF
    h1, h2 = 0xdeadbeef ^ seed, 0x41c6ce57 ^ seed
    b = s.encode("utf-16-le", "surrogatepass")
    for i in range(0, len(b), 2):
        ch = b[i] | (b[i + 1] << 8)
        h1 = imul(h1 ^ ch, 2654435761)
        h2 = imul(h2 ^ ch, 1597334677)
    h1 = imul(h1 ^ (h1 >> 16), 2246822507) ^ imul(h2 ^ (h2 >> 13), 3266489909)
    h2 = imul(h2 ^ (h2 >> 16), 2246822507) ^ imul(h1 ^ (h1 >> 13), 3266489909)
    n = 4294967296 * (2097151 & h2) + (h1 & 0xFFFFFFFF)
    dig, out = "0123456789abcdefghijklmnopqrstuvwxyz", ""
    while True:
        n, r = divmod(n, 36)
        out = dig[r] + out
        if not n:
            return out


def marcas(t):
    return sorted(re.findall(r"</?\d+/?>|\{\d+\}", t or ""))


def valida(es, tr):
    return isinstance(tr, str) and tr.strip() != "" and marcas(es) == marcas(tr)


def leer(ruta, defecto):
    try:
        return json.load(open(ruta, encoding="utf-8"))
    except (OSError, ValueError):
        return defecto


def mapa_en(html):
    i = html.find("window.__EN=")
    if i < 0:
        return {}
    try:
        d, _ = json.JSONDecoder().raw_decode(html, i + len("window.__EN="))
        return d if isinstance(d, dict) else {}
    except ValueError:
        return {}


def memoria(*rutas):
    """{español: traducción} uniendo memorias vivas ({es: [tr, fecha]}); la última ruta manda."""
    out = {}
    for r in rutas:
        d = leer(r, {})
        if isinstance(d, dict):
            for k, v in d.items():
                if isinstance(v, list) and v and isinstance(v[0], str) and valida(k, v[0]):
                    out[k] = v[0]
    return out


MOTIVOS = {}   # 10-12-2026 (regla 177): por qué el sitio no tradujo (HTTP 429 por límite, cupo del día, error), para el informe


def traducir_sitio(textos, l, sitio=SITIO, vueltas=8):
    """Pide al sitio (/i18n/resto) la traducción de `textos`. → {es: tr} (solo las que conservan las marcas)."""
    hecho, pendientes = {}, list(textos)
    for _ in range(vueltas):
        if not pendientes:
            break
        avance = 0
        for i in range(0, len(pendientes), 80):
            lote = pendientes[i:i + 80]
            req = urllib.request.Request(sitio + "/i18n/resto", data=json.dumps({"l": l, "t": lote}).encode(),
                                         headers={"Content-Type": "application/json", "User-Agent": "cofrade-guardian-idiomas/1.0"})
            try:
                with urllib.request.urlopen(req, timeout=120) as r:
                    j = json.loads(r.read().decode("utf-8"))
            except Exception as ex:  # noqa: BLE001
                motivo = f"HTTP {ex.code}" if hasattr(ex, "code") else type(ex).__name__
                MOTIVOS[motivo] = MOTIVOS.get(motivo, 0) + 1
                print(f"  {l}: el sitio no tradujo un lote ({motivo})")
                time.sleep(5)
                continue
            for es, tr in ((j or {}).get("tr") or {}).items():
                if es in lote and valida(es, tr) and es not in hecho:
                    hecho[es] = tr
                    avance += 1
            time.sleep(2.5)
        pendientes = [t for t in pendientes if t not in hecho]
        if not avance:
            break
    return hecho


# Regla 214 (11-12-2026 07:57, Germán: «Nuevamente los Auditores y el Centinela no están funcionando adecuadamente, porque no se
# anticipan a los errores, y tampoco los reparan oportunamente»). Esa mañana el sitio tradujo 480 frases al portugués y llegó a su tope
# diario (2.000 textos de Workers AI, compartido con los lectores): francés y alemán quedaron en 93 % sin que nada lo reparara hasta la
# noche. Ahora, lo que el sitio no alcanza lo traduce GitHub Models (gratis dentro de GitHub Actions con el token del propio flujo,
# permiso «models: read»), con las mismas reglas: conserva las marcas <0>…</0> y {1}; lo que no las conserva se descarta.
GH_MODELO = "openai/gpt-4o-mini"
GH_URL = "https://models.github.ai/inference/chat/completions"
NOMBRE = {"pt": "portugués de Brasil", "fr": "francés de Francia", "de": "alemán de Alemania"}


def _lotes(textos, n=25, chars=5000):
    lote, largo = [], 0
    for t in textos:
        if lote and (len(lote) >= n or largo + len(t) > chars):
            yield lote
            lote, largo = [], 0
        lote.append(t)
        largo += len(t)
    if lote:
        yield lote


def traducir_github(textos, l, token=None, pausa=4.5, maximo=60):
    """Respaldo gratis: GitHub Models. → {es: tr} solo con las que conservan las marcas. Se detiene al primer límite (429)."""
    token = token or os.environ.get("GITHUB_TOKEN") or os.environ.get("GH_MODELS_TOKEN")
    if not token or not textos:
        return {}
    sis = (f"Eres traductor profesional de Cofrade News, un diario chileno. Traduce cada texto del español al {NOMBRE[l]}. Reglas: "
           "(1) conserva EXACTAMENTE las marcas <0>…</0>, <1/> y {1}, {2}…; el texto entre <0> y </0> también se traduce. "
           "(2) Deja &amp; &lt; &gt; tal cual. (3) NO traduzcas nombres propios de personas, lugares, instituciones, partidos, equipos, "
           "empresas ni marcas. (4) Tono natural de diario, breve y claro. Recibes un objeto JSON {\"1\": texto, \"2\": texto, …}. Responde SOLO "
           "un objeto JSON con las mismas claves y cada texto traducido.")
    hecho, llamadas = {}, 0
    for lote in _lotes(textos):
        if llamadas >= maximo:
            MOTIVOS["GitHub Models: tope de llamadas de esta vuelta"] = 1
            break
        cuerpo = {"model": GH_MODELO, "temperature": 0.1, "response_format": {"type": "json_object"},
                  "messages": [{"role": "system", "content": sis}, {"role": "user", "content": json.dumps({str(i + 1): t for i, t in enumerate(lote)}, ensure_ascii=False)}]}
        req = urllib.request.Request(GH_URL, data=json.dumps(cuerpo).encode(), headers={"Content-Type": "application/json", "Authorization": f"Bearer {token}",
                                                                                         "Accept": "application/json", "User-Agent": "cofrade-guardian-idiomas/1.1"})
        llamadas += 1
        crudo = ""
        try:
            with urllib.request.urlopen(req, timeout=120) as r:
                crudo = r.read().decode("utf-8", "replace")
            j = json.loads(crudo)
            x = ((j.get("choices") or [{}])[0].get("message") or {}).get("content") or ""
            x = re.sub(r"^```(?:json)?\s*|\s*```$", "", x.strip())
            o = json.loads(x[x.find("{"):x.rfind("}") + 1]) if "{" in x else {}
            arr = [o.get(str(i + 1)) for i in range(len(lote))] if isinstance(o, dict) else []
        except Exception as ex:  # noqa: BLE001
            if crudo and not hasattr(ex, "code"):
                print(f"  {l}: respuesta de GitHub Models que no se pudo leer: {crudo[:300]!r}")
            motivo = f"GitHub Models HTTP {ex.code}" if hasattr(ex, "code") else f"GitHub Models {type(ex).__name__}"
            MOTIVOS[motivo] = MOTIVOS.get(motivo, 0) + 1
            print(f"  {l}: GitHub Models no tradujo un lote ({motivo})")
            if getattr(ex, "code", None) in (401, 403, 429):
                break
            time.sleep(pausa)
            continue
        if arr:
            for es, tr in zip(lote, arr):
                if valida(es, tr):
                    hecho[es] = tr.strip()
        time.sleep(pausa)
    return hecho


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--ed", required=True)
    ap.add_argument("--respaldo", required=True)
    ap.add_argument("--fecha", default=dt.datetime.now(zoneinfo.ZoneInfo("America/Santiago")).date().isoformat())
    ap.add_argument("--sin-ia", action="store_true")
    # 10-12-2026 (regla 177): solo la vuelta estricta (21:40 de Chile, recién renovado el cupo diario de Workers AI) falla y avisa por
    # correo si un idioma queda bajo el 99 %. Las demás vueltas del día dejan una advertencia: si faltó cupo, la estricta lo completa.
    ap.add_argument("--estricto", action="store_true")
    ap.add_argument("--salud", default=os.path.join(RAIZ, "datos", "salud-idiomas.json"))
    a = ap.parse_args(argv)
    f = a.fecha
    ruta_html = os.path.join(a.ed, f"Cofrade-News-{f}.html")
    if not os.path.exists(ruta_html):
        # 11-12-2026 (regla 199): de madrugada todavía no está la edición de hoy. Antes no se revisaba nada, y como las vueltas
        # programadas de GitHub llegan con horas de atraso o no llegan, la edición del 10-12 quedó sin revisar (pt/fr/de con 24
        # párrafos en español). Ahora se revisa la edición más reciente que exista, que es la que el lector sigue viendo.
        previas = sorted(x for x in glob.glob(os.path.join(a.ed, "Cofrade-News-????-??-??.html")) if os.path.basename(x)[13:23] < f)
        if not previas:
            print(f"Sin edición de {f} en la rama ediciones todavía: nada que revisar.")
            return 0
        ruta_html = previas[-1]
        f = os.path.basename(ruta_html)[13:23]
        print(f"Aún no está la edición de {a.fecha}: reviso la más reciente, del {f}.")
    en = mapa_en(open(ruta_html, encoding="utf-8", errors="replace").read())
    if not en:
        print("La edición no trae el mapa inglés (window.__EN): no se puede medir.")
        return 1
    universo = set(en)
    os.makedirs(a.respaldo, exist_ok=True)
    es_por_hash = {cyrb53(k): k for k in memoria(os.path.join(a.respaldo, "memoria-viva-en.json"), os.path.join(a.ed, "memoria-viva-en.json"))}
    informe = {"fecha": f, "revisado": dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"), "frases": len(universo), "idiomas": {}}
    ok = True
    for l in IDIOMAS:
        ruta_mapa = os.path.join(a.ed, f"Cofrade-News-{f}-{l}.json")
        arch = leer(ruta_mapa, {})
        arch = arch if isinstance(arch, dict) else {}
        mapa, frases = dict(arch.get("mapa") or {}), dict(arch.get("frases") or {})
        antes = len(universo & set(mapa))
        # 1) mapas de otros días (más nuevos primero)
        for otro in sorted(glob.glob(os.path.join(a.ed, f"Cofrade-News-*-{l}.json")), reverse=True):
            if otro == ruta_mapa:
                continue
            m = (leer(otro, {}) or {}).get("mapa") or {}
            for h in universo - set(mapa):
                if h in m:
                    mapa[h] = m[h]
        # 2) memoria viva + respaldo, por huella
        ruta_viva, ruta_resp = os.path.join(a.ed, f"memoria-viva-{l}.json"), os.path.join(a.respaldo, f"memoria-viva-{l}.json")
        mem = memoria(ruta_resp, ruta_viva)
        por_hash = {cyrb53(k): v for k, v in mem.items()}
        for h in universo - set(mapa):
            if h in por_hash:
                mapa[h] = por_hash[h]
        rellenadas = len(universo & set(mapa)) - antes
        # 3) lo que siga faltando, con la IA del sitio
        faltan_h = sorted(universo - set(mapa))
        textos = [es_por_hash[h] for h in faltan_h if h in es_por_hash]
        nuevas = {} if a.sin_ia or not textos else traducir_sitio(textos, l)
        resto = [t for t in textos if t not in nuevas]
        if resto and not a.sin_ia:   # regla 214: lo que el sitio no alcanzó (tope del día), con GitHub Models
            if not nuevas:
                MOTIVOS["el sitio no tradujo (tope diario de Workers AI)"] = MOTIVOS.get("el sitio no tradujo (tope diario de Workers AI)", 0) + 1
            gh = traducir_github(resto, l)
            nuevas.update(gh)
            print(f"  {l}: GitHub Models tradujo {len(gh)} de {len(resto)} que el sitio no alcanzó")
        for es, tr in nuevas.items():
            mapa[cyrb53(es)] = tr
            mem[es] = tr
        cubiertas = len(universo & set(mapa))
        cobertura = cubiertas / len(universo)
        # 4) memoria viva: nunca se achica bajo el 80 % del respaldo
        viva = leer(ruta_viva, {})
        viva = viva if isinstance(viva, dict) else {}
        resp = leer(ruta_resp, {})
        resp = resp if isinstance(resp, dict) else {}
        restaurada = len(viva) < 0.8 * len(resp)
        unida = {**resp, **viva} if restaurada else dict(viva)
        for es, tr in nuevas.items():
            unida[es] = [tr, f]
        for h, tr in mapa.items():   # lo rellenado también queda en la memoria (solo si conocemos el español)
            es = es_por_hash.get(h)
            if es and es not in unida and valida(es, tr):
                unida[es] = [tr, f]
        if cubiertas > antes or nuevas:
            json.dump({"mapa": mapa, "frases": frases}, open(ruta_mapa, "w", encoding="utf-8"), ensure_ascii=False, separators=(",", ":"))
        if restaurada or nuevas or len(unida) != len(viva):
            json.dump(unida, open(ruta_viva, "w", encoding="utf-8"), ensure_ascii=False, separators=(",", ":"))
        if len(unida) >= 0.8 * len(resp):   # el respaldo solo crece con una memoria sana
            json.dump({**resp, **unida}, open(ruta_resp, "w", encoding="utf-8"), ensure_ascii=False, separators=(",", ":"))
        informe["idiomas"][l] = {"cobertura": round(100 * cobertura, 2), "faltan": len(universo) - cubiertas, "rellenadas_sin_ia": rellenadas,
                                 "traducidas_ia": len(nuevas), "memoria": len(unida), "memoria_restaurada": restaurada}
        print(f"{l.upper()}: {100 * cobertura:.2f} % ({len(universo) - cubiertas} faltan) · rellenadas {rellenadas} · IA {len(nuevas)}"
              + (" · MEMORIA RESTAURADA" if restaurada else ""))
        ok = ok and cobertura >= MINIMO
    # el respaldo del inglés también (sirve para saber el español de cada huella)
    en_viva = leer(os.path.join(a.ed, "memoria-viva-en.json"), {})
    en_resp = leer(os.path.join(a.respaldo, "memoria-viva-en.json"), {})
    if isinstance(en_viva, dict) and isinstance(en_resp, dict) and len(en_viva) >= 0.8 * len(en_resp):
        json.dump({**en_resp, **en_viva}, open(os.path.join(a.respaldo, "memoria-viva-en.json"), "w", encoding="utf-8"), ensure_ascii=False, separators=(",", ":"))
    informe["ok"] = ok
    if not ok:
        sin_ia = all(v.get("traducidas_ia", 0) == 0 for v in informe["idiomas"].values())
        informe["causa"] = ("el sitio no tradujo nada: cupo de Workers AI agotado o límite de pedidos" if sin_ia else "quedaron frases sin traducir")
        if MOTIVOS:
            informe["motivos"] = dict(MOTIVOS)
    previo = leer(a.salud, {})
    if {k: v for k, v in previo.items() if k != "revisado"} != {k: v for k, v in informe.items() if k != "revisado"}:
        json.dump(informe, open(a.salud, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    if ok:
        return 0
    if a.estricto:
        return 1
    print(f"::warning::Idiomas bajo el 99 % ({informe.get('causa')}). La vuelta estricta de las 21:40 lo completa con cupo nuevo.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
