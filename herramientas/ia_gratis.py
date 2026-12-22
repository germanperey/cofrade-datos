"""IA gratis con respaldo, para los robots de Cofrade News (regla 431 y 434).

pedir_json(instrucciones, datos) prueba primero Gemini (capa gratis, varios modelos «flash»: cada uno tiene su propio cupo diario) y,
si ninguno responde, Workers AI de Cloudflare (capa gratis diaria, se renueva a las 21:00 de Chile). Devuelve (objeto, motor) o
(None, motivo). Nunca lanza excepción: quien llama decide qué hacer si no hay IA.
"""
import json
import os
import re
import sys
import time
import urllib.error
import urllib.request

# Regla 505 (21-12-2026): mistral-small primero. Cuesta unas 4 veces menos neuronas por palabra que llama-3.3-70b, y el 21-12 los robots
# gastaron 10.700 de las 10.000 neuronas gratis del día con llama-70b: el traductor del sitio se quedó sin IA y francés y alemán
# mostraron párrafos en español. llama-70b queda de segundo respaldo.
RESPALDO = ["@cf/mistralai/mistral-small-3.1-24b-instruct", "@cf/meta/llama-3.3-70b-instruct-fp8-fast", "@cf/meta/llama-3.1-8b-instruct-fast"]
AGOTADOS = set()
_MODELOS = []


def json_de(t):
    if isinstance(t, (dict, list)):
        return t
    t = re.sub(r"^```(?:json)?|```$", "", (t or "").strip(), flags=re.M).strip()
    try:
        return json.loads(t)
    except ValueError:
        pass
    for a, b in (("{", "}"), ("[", "]")):
        i, f = t.find(a), t.rfind(b)
        if i >= 0 and f > i:
            try:
                return json.loads(t[i:f + 1])
            except ValueError:
                continue
    return None


def modelos_gemini(clave):
    """Todos los modelos de texto «flash» de la capa gratis, los más nuevos primero y los «lite» y «preview» al final.
    Regla 484 (21-12-2026): el diagnóstico mostró que el cupo gratis es POR DÍA Y POR MODELO, y que los robots solo probaban los 3 a 6
    modelos «flash» más nuevos: esos se agotaban antes de las 06:00 mientras «flash-lite» y «3-flash-preview» seguían libres todo el día.
    Ahora se prueban todos; un 429 o un 404 salta al siguiente al tiro (un rechazo no gasta cupo)."""
    if _MODELOS:
        return _MODELOS
    req = urllib.request.Request("https://generativelanguage.googleapis.com/v1beta/models?pageSize=200", headers={"x-goog-api-key": clave})
    with urllib.request.urlopen(req, timeout=30) as r:
        ms = json.loads(r.read().decode("utf-8")).get("models") or []
    ok = [m["name"] for m in ms if "generateContent" in (m.get("supportedGenerationMethods") or []) and "flash" in m.get("name", "")
          and not re.search(r"tts|image|live|audio|embed|thinking|exp", m.get("name", ""))]
    ok.sort(key=lambda x: (("lite" in x) + ("preview" in x), [-int(d) for d in re.findall(r"\d+", x)]))
    _MODELOS.extend(ok)
    return _MODELOS


def primer_modelo_vivo(clave):
    """Para los robots que usan un solo modelo por corrida: el primero de la lista que responde (1 pedido mínimo por modelo probado)."""
    try:
        lista = modelos_gemini(clave)
    except Exception:  # noqa: BLE001
        return None
    for modelo in lista:
        if modelo in AGOTADOS:
            continue
        cuerpo = {"contents": [{"role": "user", "parts": [{"text": "Di solo: ok"}]}], "generationConfig": {"maxOutputTokens": 5}}
        try:
            req = urllib.request.Request(f"https://generativelanguage.googleapis.com/v1beta/{modelo}:generateContent",
                                         data=json.dumps(cuerpo).encode("utf-8"), method="POST",
                                         headers={"x-goog-api-key": clave, "Content-Type": "application/json"})
            urllib.request.urlopen(req, timeout=60).read()
            return modelo
        except urllib.error.HTTPError as ex:
            if ex.code in (404, 429):
                AGOTADOS.add(modelo)
        except Exception:  # noqa: BLE001
            pass
    return None


def gemini(instr, texto, valida):
    clave = os.environ.get("GEMINI_API_KEY", "")
    if not clave:
        return None, "sin clave de Gemini"
    try:
        modelos = modelos_gemini(clave)
    except Exception as ex:  # noqa: BLE001
        return None, f"Gemini sin lista de modelos ({type(ex).__name__})"
    cuerpo = {"contents": [{"role": "user", "parts": [{"text": instr + "\n\n" + texto}]}],
              "generationConfig": {"temperature": 0.2, "responseMimeType": "application/json"}}
    for modelo in [m for m in modelos if m not in AGOTADOS]:
        for _ in range(2):
            try:
                req = urllib.request.Request(f"https://generativelanguage.googleapis.com/v1beta/{modelo}:generateContent",
                                             data=json.dumps(cuerpo).encode("utf-8"), method="POST",
                                             headers={"x-goog-api-key": clave, "Content-Type": "application/json"})
                with urllib.request.urlopen(req, timeout=90) as r:
                    j = json.loads(r.read().decode("utf-8"))
                t = "".join(p.get("text", "") for p in ((j.get("candidates") or [{}])[0].get("content") or {}).get("parts") or [])
                out = json_de(t)
                if out is not None and valida(out):
                    return out, "Gemini " + modelo.split("/")[-1]
            except urllib.error.HTTPError as ex:
                if ex.code in (404, 429):
                    AGOTADOS.add(modelo)
                    break
            except Exception:  # noqa: BLE001
                pass
            time.sleep(5)
    return None, "Gemini no respondió"


def workers_ai(instr, texto, valida):
    token = os.environ.get("CLOUDFLARE_AI_TOKEN") or os.environ.get("CLOUDFLARE_API_TOKEN", "")
    if not token:
        return None, "sin llave de Workers AI"
    try:
        sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
        from publicar_sitio import CUENTA
    except Exception as ex:  # noqa: BLE001
        return None, f"sin cuenta de Cloudflare ({type(ex).__name__})"
    for modelo in RESPALDO:
        if modelo in AGOTADOS:
            continue
        cuerpo = {"messages": [{"role": "system", "content": instr}, {"role": "user", "content": texto[:18000]}], "max_tokens": 3500, "temperature": 0.2}
        try:
            req = urllib.request.Request(f"https://api.cloudflare.com/client/v4/accounts/{CUENTA}/ai/run/{modelo}",
                                         data=json.dumps(cuerpo).encode("utf-8"), method="POST",
                                         headers={"Authorization": "Bearer " + token, "Content-Type": "application/json"})
            with urllib.request.urlopen(req, timeout=120) as r:
                j = json.loads(r.read().decode("utf-8"))
            out = json_de((j.get("result") or {}).get("response"))
            if out is not None and valida(out):
                return out, "Workers AI " + modelo.split("/")[-1]
        except urllib.error.HTTPError as ex:
            if ex.code in (429, 503):
                AGOTADOS.add(modelo)
        except Exception:  # noqa: BLE001
            pass
        time.sleep(3)
    return None, "Workers AI no respondió"


def pedir_json(instr, datos, valida=lambda o: True):
    texto = datos if isinstance(datos, str) else json.dumps(datos, ensure_ascii=False)
    if os.environ.get("SOLO_RESPALDO") != "1":
        out, motor = gemini(instr, texto, valida)
        if out is not None:
            return out, motor
    else:
        motor = "Gemini omitido"
    out2, motor2 = workers_ai(instr, texto, valida)
    if out2 is not None:
        return out2, motor2
    return None, f"{motor}; {motor2}"
