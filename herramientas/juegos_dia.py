#!/usr/bin/env python3
# © 2026 Cofrade News. Software propietario: todos los derechos reservados (Ley 17.336, Chile).
"""Juegos del día: crucigrama y «Rostro oculto» armados con las personas de la edición (regla 386).

Germán, 16-12-2026: «un "Crucigrama" (con nombre de personas que son mencionadas en la Edición noticiosa de ese mismo día)… y un
"rompecabezas" para descubrir el rostro que la figura pública o famoso que se esconde detrás». 18:08: «publicar».

En peras y manzanas: lee la edición del día (rama «ediciones»), le pide a la capa gratuita de Google (GEMINI_API_KEY) que elija las
personas que aparecen en las noticias principales, con una pista en 5 idiomas sacada SOLO de lo que dice la edición, y revisa todo:
  · la respuesta (apellido, una palabra de 3 a 12 letras) tiene que estar escrita tal cual en la edición;
  · la pista no puede traer la respuesta ni cifras que la edición no tenga;
  · nada de crónica policial ni de Allende o Pinochet (reglas 169 y 174).
Deja datos/juegos/AAAA-MM-DD.json y datos/juegos-estado.json (lo vigila el centinela). Sin clave o si Google falla, el sitio usa el
último día que salió bien.
"""
import datetime as dt
import json
import os
import re
import sys
import time
import unicodedata

AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, AQUI)
import kpi_explica as K  # noqa: E402

RAIZ = os.path.dirname(AQUI)
CARPETA = os.path.join(RAIZ, "datos", "juegos")
IDIOMAS = ("es", "en", "pt", "fr", "de")
PROHIBIDO = re.compile(r"allende|pinochet|homicid|asesin|crimen|delincu|narco|robo|asalt|detenid|formaliz|imputad|carabiner|polic", re.I)

PEDIDO = """Eres el editor de juegos de un diario chileno. Con el texto de la edición de hoy (abajo) arma:
1) "cruci": de 8 a 10 personas que aparecen en las noticias. Para cada una: "w" = su apellido principal en MAYÚSCULAS, una sola
palabra, sin tildes ni espacios ni guiones (la Ñ se mantiene), de 3 a 12 letras, escrita igual que en la edición; "nombre" = nombre
completo como sale en la edición; "pista" = objeto con "es","en","pt","fr","de": una frase de hasta 140 caracteres que diga por qué
aparece hoy en las noticias, con «___» donde va el apellido, usando solo hechos del texto.
2) "rostros": de 4 a 7 de esas personas que sean figuras públicas conocidas y tengan artículo en Wikipedia en español. Para cada una:
"nombre", "titulo" (título exacto del artículo de Wikipedia en español, con guiones bajos en vez de espacios) y "pista" en los 5 idiomas,
sin decir el nombre.
Reglas estrictas: nada de noticias policiales, delitos, víctimas ni de Salvador Allende o Augusto Pinochet; ningún menor de edad;
no inventes hechos ni cifras. Responde solo un objeto JSON {"cruci":[...],"rostros":[...]}.
TEXTO DE LA EDICIÓN:
"""


def plano(s):
    s = unicodedata.normalize("NFD", s or "")
    s = "".join(c for c in s if unicodedata.category(c) != "Mn" or c == "̃")
    return unicodedata.normalize("NFC", s).upper()


def texto_edicion(h):
    h = re.sub(r"<script[\s\S]*?</script>|<style[\s\S]*?</style>", " ", h)
    m = re.search(r'<section class="sec" id="horoscopo"', h)
    if m:
        h = h[:m.start()]
    return K.txt(h)


def pedir(texto, clave, modelo):
    import urllib.request
    cuerpo = {"contents": [{"role": "user", "parts": [{"text": PEDIDO + texto[:60000]}]}],
              "generationConfig": {"temperature": 0.2, "responseMimeType": "application/json"}}
    for intento in range(4):
        try:
            req = urllib.request.Request(f"https://generativelanguage.googleapis.com/v1beta/{modelo}:generateContent", data=json.dumps(cuerpo).encode("utf-8"),
                                         method="POST", headers={"x-goog-api-key": clave, "Content-Type": "application/json"})
            with urllib.request.urlopen(req, timeout=240) as r:
                j = json.loads(r.read().decode("utf-8"))
            t = "".join(p.get("text", "") for p in ((j.get("candidates") or [{}])[0].get("content") or {}).get("parts") or [])
            d = json.loads(t)
            if isinstance(d, dict):
                return d
        except Exception as ex:  # noqa: BLE001
            print(f"  Gemini: {type(ex).__name__} {str(ex)[:120]}")
            if "429" in str(ex):   # cupo por minuto de la capa gratuita: esperar más antes de volver a pedir
                time.sleep(60 * (intento + 1))
                continue
        time.sleep(25 + 15 * intento)
    return {}


def pista_ok(p, w, texto_plano):
    if not isinstance(p, dict) or not p.get("es"):
        return None
    out = {}
    for l in IDIOMAS:
        v = re.sub(r"\s+", " ", str(p.get(l) or "")).strip()
        if not v or len(v) > 200 or PROHIBIDO.search(v):
            continue
        if w and w in plano(v):
            continue
        nums = set(re.findall(r"\d+", v))
        if any(n not in texto_plano for n in nums):
            continue
        out[l] = v
    return out if "es" in out else None


def validar(d, texto):
    tp = plano(texto)
    cruci, vistos = [], set()
    for x in (d.get("cruci") or [])[:14]:
        if not isinstance(x, dict):
            continue
        w = plano(x.get("w") or "")
        if not re.fullmatch(r"[A-ZÑ]{3,12}", w) or w in vistos or not re.search(r"\b" + w + r"\b", tp):
            continue
        nombre = str(x.get("nombre") or "").strip()
        if PROHIBIDO.search(nombre):
            continue
        p = pista_ok(x.get("pista"), w, tp)
        if not p:
            continue
        vistos.add(w)
        cruci.append({"w": w, "nombre": nombre[:80], "pista": p})
    rostros = []
    for x in (d.get("rostros") or [])[:9]:
        if not isinstance(x, dict):
            continue
        nombre, titulo = str(x.get("nombre") or "").strip(), str(x.get("titulo") or "").strip().replace(" ", "_")
        ap = plano(nombre.split()[-1]) if nombre.split() else ""
        if not nombre or not titulo or len(titulo) > 90 or PROHIBIDO.search(nombre) or not ap or ap not in plano(titulo) or plano(nombre) not in tp:
            continue
        p = pista_ok(x.get("pista"), "", tp)
        if not p or any(plano(n) in plano(v) for v in p.values() for n in nombre.split() if len(n) > 3):
            continue
        rostros.append({"nombre": nombre[:80], "titulo": titulo, "pista": p})
    return cruci[:10], rostros[:7]


def main():
    fecha = sys.argv[sys.argv.index("--fecha") + 1] if "--fecha" in sys.argv else dt.datetime.now(K.TZ).date().isoformat()
    destino = os.path.join(CARPETA, f"{fecha}.json")
    if os.path.exists(destino) and "--forzar" not in sys.argv:
        print(f"Juegos {fecha}: ya están hechos")
        return 0
    ed = K.edicion(fecha)
    if not ed:
        print(f"Juegos: aún no está la edición del {fecha}")
        return 0
    texto = texto_edicion(ed)
    clave = os.environ.get("GEMINI_API_KEY", "").strip()
    if not clave:
        print("::warning::Juegos: falta GEMINI_API_KEY")
        return 0
    # Regla 483 (21-12-2026): los juegos llevaban 2 días sin salir porque el único modelo que se probaba (el «flash» más nuevo) estaba
    # sin cupo (429). Ahora pasan por ia_gratis: todos los modelos «flash» de Gemini (cada uno con su cupo) y, si ninguno responde,
    # Workers AI. Se exige el mínimo de 6 palabras válidas para aceptar una respuesta.
    import ia_gratis as IA
    d, modelo = IA.pedir_json(PEDIDO, texto[:60000], valida=lambda o: isinstance(o, dict) and len(validar(o, texto)[0]) >= 6)
    cruci, rostros = validar(d, texto) if isinstance(d, dict) else ([], [])
    print(f"Juegos {fecha}: {len(cruci)} palabras y {len(rostros)} rostros con {modelo}")
    os.makedirs(CARPETA, exist_ok=True)
    estado = {"_nota": "Estado de los juegos del día (regla 386). Lo vigila herramientas/centinela.py.",
              "generado": dt.datetime.now(K.TZ).isoformat(timespec="minutes"), "fecha": fecha, "palabras": len(cruci), "rostros": len(rostros)}
    if len(cruci) >= 6:
        json.dump({"fecha": fecha, "generado": estado["generado"], "cruci": cruci, "rostros": rostros}, open(destino, "w", encoding="utf-8"),
                  ensure_ascii=False, indent=1)
        json.dump(estado, open(os.path.join(RAIZ, "datos", "juegos-estado.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
        return 0
    print("::warning::Juegos: menos de 6 palabras válidas; el sitio sigue con el último día bueno")
    return 0


if __name__ == "__main__":
    sys.exit(main())
