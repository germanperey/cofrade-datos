#!/usr/bin/env python3
"""Regla 380 (16-12-2026): prueba de punta a punta del Dashboard de socios con Mercado Pago SIMULADO (sin cargos reales).

Corre contra el arnés Miniflare (pruebas-sitio/arnes/servidor.mjs) con el worker real ya construido:
    cd /tmp/esb && CON_MP=1 CON_RESEND=1 PUERTO=8799 node servidor.mjs &
    python3 pruebas-sitio/arnes/prueba_socios_380.py http://localhost:8799
Recorre: inscripciones cerradas → abiertas → crear suscripción (lo que se manda a Mercado Pago) → aviso firmado → activa →
página de gracias → entrar al Dashboard con el correo → protecciones (firma mala, enlace alterado, correo sin plan, tope diario,
cobro anticipado que se pausa solo, suscripción cancelada).
"""
import hashlib
import hmac
import json
import re
import sys
import time
import urllib.error
import urllib.parse
import urllib.request

B = sys.argv[1] if len(sys.argv) > 1 else "http://localhost:8799"
SECRETO_MP = "secreto-mp-prueba"
malas = []


class SinRedir(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *a, **k):
        return None


ab = urllib.request.build_opener(SinRedir)


def pedir(ruta, metodo="GET", datos=None, cab=None):
    cab = dict(cab or {})
    cuerpo = None
    if datos is not None:
        cuerpo = urllib.parse.urlencode(datos).encode()
        cab.setdefault("Content-Type", "application/x-www-form-urlencoded")
    cab.setdefault("Origin", "https://www.cofrad.es")
    r = urllib.request.Request(B + ruta, data=cuerpo, method=metodo, headers=cab)
    try:
        x = ab.open(r, timeout=60)
        return x.status, dict(x.headers), x.read().decode("utf-8", "replace"), x.headers.get_all("Set-Cookie") or []
    except urllib.error.HTTPError as e:
        return e.code, dict(e.headers), e.read().decode("utf-8", "replace"), e.headers.get_all("Set-Cookie") or []


def sql(q):
    return json.loads(urllib.request.urlopen(B + "/__sql?q=" + urllib.parse.quote(q), timeout=30).read())


def ctl(ruta):
    return json.loads(urllib.request.urlopen(B + ruta, timeout=30).read())


# 30-12-2026: el primer cobro se calcula como en el sitio (primer día 1 a mediodía de Chile tras 7 días gratis y la inauguración);
# antes la prueba esperaba siempre el 1-1-2027 y fallaba para inscripciones desde el 25-12-2026.
def _primer_cobro_esperado():
    import datetime as _dt
    cl = _dt.timezone(_dt.timedelta(hours=-3))
    base = max(_dt.datetime(2026, 12, 15, 12, tzinfo=cl), _dt.datetime.now(cl) + _dt.timedelta(days=7))
    d = _dt.datetime(base.year, base.month, 1, 12, tzinfo=cl)
    if d < base:
        d = _dt.datetime(base.year + (base.month == 12), base.month % 12 + 1, 1, 12, tzinfo=cl)
    return d.astimezone(_dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%S.000Z")
PRIMER = _primer_cobro_esperado()

def ver(cond, msj):
    print(("OK    " if cond else "FALLA ") + msj)
    if not cond:
        malas.append(msj)


def aviso(data_id, firma_buena=True, tipo="subscription_preapproval"):
    ts, rid = str(int(time.time() * 1000)), "req-" + data_id
    v1 = hmac.new(SECRETO_MP.encode(), f"id:{data_id.lower()};request-id:{rid};ts:{ts};".encode(), hashlib.sha256).hexdigest()
    if not firma_buena:
        v1 = "0" * 64
    return pedir(f"/mp/aviso?data.id={data_id}&type={tipo}", "POST", {}, {"x-signature": f"ts={ts},v1={v1}", "x-request-id": rid,
                                                                         "Content-Type": "application/json"})


def inscribir(nombre, email, plan="mensual"):
    return pedir("/socios/fundador", "POST", {"nombre": nombre, "email": email, "plan": plan, "acepto": "si", "cf-turnstile-response": "token-bueno"},
                 {"Accept": "application/json"})


# 1. Sin abrir, nadie se inscribe
s, _, t, _ = inscribir("Ana Prueba", "ana.prueba@ejemplo.cl")
ver(s == 503 and "abren pronto" in t, "inscripciones cerradas al público mientras no se abran")

# 2. Abiertas (lo que hace el botón «Abrir inscripciones al público» del Panel)
sql("INSERT INTO config (clave, valor) VALUES ('fundadores_abierto', '1') ON CONFLICT(clave) DO UPDATE SET valor = '1'")
s, _, t, _ = inscribir("Ana Prueba", "ana.prueba@ejemplo.cl")
j = json.loads(t) if t.startswith("{") else {}
ver(s == 200 and j.get("ok") and str(j.get("url", "")).startswith("https://www.mercadopago.cl/"), "crea la suscripción y lleva a Mercado Pago")
mp = ctl("/__mp")["creadas"]
c = mp[-1] if mp else {}
ar = c.get("auto_recurring", {})
ver(ar.get("start_date") == PRIMER, f"primer cobro pedido para el {PRIMER[:10]} a mediodía de Chile ({ar.get('start_date')})")
ver(ar.get("transaction_amount") == 5000 and ar.get("currency_id") == "CLP" and ar.get("frequency") == 1 and ar.get("frequency_type") == "months",
    "plan mensual $5.000 CLP cada 1 mes (lo fija el servidor, no el navegador)")
ver(c.get("payer_email") == "ana.prueba@ejemplo.cl" and c.get("status") == "pending" and "/socios/gracias?ref=CN-" in c.get("back_url", ""),
    "correo del pagador, estado pendiente y regreso a la página de gracias")
fila = (sql("SELECT ref, estado, mp_id, inicio FROM suscripciones WHERE email = 'ana.prueba@ejemplo.cl'") or [{}])[0]
ver(fila.get("estado") == "pendiente" and fila.get("mp_id") == c.get("id"), "queda pendiente en la base hasta que autorice su tarjeta")

# 3. Precio de socio de la Cofradía (20 % menos) con plan anual: se prueba que sin clave no hay descuento
s, _, t, _ = inscribir("Beto Anual", "beto.anual@ejemplo.cl", "anual")
c2 = ctl("/__mp")["creadas"][-1]
ver(c2["auto_recurring"]["transaction_amount"] == 55000 and c2["auto_recurring"]["frequency"] == 12, "plan anual $55.000 cada 12 meses")

# 4. Aviso de Mercado Pago: firma mala se rechaza; firma buena activa
s, _, _, _ = aviso(c["id"], firma_buena=False)
ver(s == 401, "un aviso con firma falsa se rechaza (401)")
ctl(f"/__mpestado?id={c['id']}&s=authorized")
s, _, t, _ = aviso(c["id"])
ver(s == 200, f"aviso firmado aceptado ({s})")
fila = sql("SELECT estado, proximo FROM suscripciones WHERE email = 'ana.prueba@ejemplo.cl'")[0]
u = (sql("SELECT estado, plan, vence FROM usuarios WHERE email = 'ana.prueba@ejemplo.cl'") or [{}])[0]
ver(fila["estado"] == "activa" and u.get("estado") == "prueba" and str(u.get("vence", "")).startswith(PRIMER[:10]),
    f"suscripción activa y socio en período gratis hasta el primer cobro ({u})")
cfg = {x["clave"]: x["valor"] for x in sql("SELECT clave, valor FROM config")}
ver(cfg.get("fecha_verificada") == fila_ref if (fila_ref := sql("SELECT ref FROM suscripciones WHERE email='ana.prueba@ejemplo.cl'")[0]["ref"]) else False,
    "Mercado Pago anotó la fecha prometida: queda marcada como verificada")

# 5. Página de gracias
ref = fila_ref
s, _, t, _ = pedir(f"/socios/gracias?ref={ref}")
ver(s == 200 and "Quedaste inscrito como socio fundador" in t and "Entrar al Dashboard" in t and "/socios" in t,
    "la página de gracias confirma y ofrece entrar al Dashboard")

# 6. Entrar con el correo
antes = len(ctl("/__correos"))
s, _, t, _ = pedir("/socios/correo", "POST", {"email": "Ana.Prueba@ejemplo.cl"})
ver("te enviamos un enlace para entrar" in t, "pedir el enlace responde con el mensaje neutro")
correos = ctl("/__correos")
nuevo = correos[antes:]
ver(len(nuevo) == 1 and nuevo[0]["to"] == ["ana.prueba@ejemplo.cl"], "llega 1 correo a la socia")
m = re.search(r"https://www\.cofrad\.es(/socios/entrar\?t=[^\s\"<]+)", nuevo[0]["text"] if nuevo else "")
ver(bool(m), "el correo trae el enlace para entrar")
enlace = urllib.parse.unquote(m.group(1)) if m else "/socios/entrar?t=x"
ruta_ok = "/socios/entrar?t=" + urllib.parse.quote(enlace.split("t=", 1)[1], safe="")
s, h, _, cookies = pedir(ruta_ok)
galleta = next((x.split(";")[0] for x in cookies if x.startswith("cn_socio=")), "")
ver(s == 303 and galleta, f"el enlace abre la sesión ({s})")
s, _, t, _ = pedir("/socios", cab={"Cookie": galleta})
ver(s == 200 and "Cerrar sesión" in t and "Bienvenido." in t and "name=\"clave\"" not in t, "con la sesión ve el área de socios (Dashboard)")
# la sesión no dura más allá del período pagado + 3 días de gracia
mx = next((x for x in cookies if x.startswith("cn_socio=")), "")
edad = int(re.search(r"Max-Age=(\d+)", mx).group(1)) if "Max-Age" in mx else 0
ver(0 < edad <= 30 * 86400, f"la sesión dura como máximo 30 días ({edad // 86400} días)")

# 7. Enlace alterado
s, _, t, _ = pedir(ruta_ok[:-3] + ("aaa" if not ruta_ok.endswith("aaa") else "bbb"))
ver("venció o no es válido" in t, "un enlace alterado no abre la sesión")

# 8. Correo sin plan: misma respuesta, sin correo
antes = len(ctl("/__correos"))
s, _, t, _ = pedir("/socios/correo", "POST", {"email": "nadie@ejemplo.cl"})
ver("te enviamos un enlace para entrar" in t and len(ctl("/__correos")) == antes, "correo sin plan: misma respuesta y no se envía nada")

# 9. Tope de 3 enlaces al día por correo (ya va 1)
for _ in range(4):
    pedir("/socios/correo", "POST", {"email": "ana.prueba@ejemplo.cl"})
n = sum(1 for x in ctl("/__correos") if x["to"] == ["ana.prueba@ejemplo.cl"])
ver(n == 3, f"tope de 3 enlaces al día por correo ({n})")

# 10. Cobro anticipado: Mercado Pago anota un primer cobro antes de lo prometido → se pausa solo y se cierran las inscripciones
ctl(f"/__mpestado?id={c2['id']}&s=authorized&np=2026-12-20T15:00:00.000-03:00")
s, _, _, _ = aviso(c2["id"])
f2 = sql("SELECT estado, pausada_por FROM suscripciones WHERE email = 'beto.anual@ejemplo.cl'")[0]
cfg = {x["clave"]: x["valor"] for x in sql("SELECT clave, valor FROM config")}
ver(f2["estado"] == "pausada" and f2["pausada_por"] == "seguridad", f"cobro antes de lo prometido: queda en pausa ({f2})")
ver(cfg.get("fundadores_abierto") == "0" and "alerta_mp" in cfg, "y se cierran las inscripciones con aviso rojo en el Panel")
antes = len(ctl("/__correos"))
pedir("/socios/correo", "POST", {"email": "beto.anual@ejemplo.cl"})
ver(len(ctl("/__correos")) == antes, "un socio en pausa no recibe enlace para entrar")

# 11. Cancelada: ya no entra (al pedir un enlace nuevo)
ctl(f"/__mpestado?id={c['id']}&s=cancelled")
aviso(c["id"])
u = sql("SELECT estado FROM usuarios WHERE email = 'ana.prueba@ejemplo.cl'")[0]
ver(u["estado"] == "cancelado", "cancelada en Mercado Pago → socio cancelado")
s, _, t, _ = pedir(ruta_ok)
ver("no está vigente" in t or "venció o no es válido" in t, "con la suscripción cancelada, el enlace ya no abre la sesión")

print(f"\n{'TODO BIEN' if not malas else str(len(malas)) + ' FALLAS'}")
sys.exit(1 if malas else 0)
