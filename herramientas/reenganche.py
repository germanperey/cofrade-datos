"""Reenganche de lectores (regla 595): correo automático por Kit a los suscriptores que llevan 3 días sin entrar al diario.

25-12-2026 22:17 · Germán: «para todos aquellos lectores que se han registrado con su email cada vez que lleven 3 días sin ingresar al
Newsletter les envíes un email (automático) con Kit invitándolo a revisar alguna noticia de alto impacto que tengamos publicada, junto con
mostrarles las 2 encuestas vigentes (de Política y Turismo) para que participen con su voto, señalándoles alguna frase motivadora y
persuasiva, como "Para que los cambios y mejoras se concreten, tu voz y tu voto es importante"... Y además, invitarlos a escribir una
"Carta al Presidente"... Y cualquier otro tema que consideres atractivo para el lector».

Cómo se mide «3 días sin entrar»: el sitio no guarda quién visita (sin cookies ni identificadores), así que se usa lo que Kit sabe de
cada suscriptor: si no abrió ni tocó los últimos 3 correos diarios (sends_since_last_open y sends_since_last_click >= 3). Algunos
correos (Apple Mail) marcan «abierto» solos: esos lectores no reciben el reenganche, que es el error más seguro.

Topes para no quemar la lista (un correo que se siente insistente termina en «desuscribir» o «spam», y eso baja la entrega del correo de
las 7:00 para todos): nunca más de uno cada 7 días por persona, y máximo 3 seguidos sin respuesta; si abre o toca un correo, vuelve a
empezar. El registro vive en etiquetas de Kit («cn-reeng-AAAA-MM-DD»), no en este repositorio público.

  python3 herramientas/reenganche.py medir     cuenta suscriptores, inactivos y a quiénes saldría hoy (sin correos ni nombres)
  python3 herramientas/reenganche.py vista     escribe reenganche.html con el correo de hoy (no envía nada)
  python3 herramientas/reenganche.py enviar    etiqueta a los inactivos y programa el correo en Kit (solo con REENGANCHE_ACTIVO)
  python3 herramientas/reenganche.py quincenal correo a TODOS lunes por medio: encuestas de la semana y Carta al Presidente (regla 597)
"""
import datetime as dt
import html as H
import json
import os
import sys
import urllib.parse

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import envio_manana as EM   # noqa: E402

REENGANCHE_ACTIVO = True    # regla 595: 25-12-2026 22:37, Germán: «Activar reenganche»
QUINCENAL_DESDE = dt.date(2026, 12, 28)   # regla 597: correo a todos lunes por medio (cada 14 días) desde este lunes
QUINCENAL_HORA = 12                       # se programa a las 12:30 de Chile (lejos del correo de las 7:00)
DIAS_SIN_ENTRAR = 3          # Germán: «cada vez que lleven 3 días sin ingresar»
DIAS_ENTRE_ENVIOS = 7        # tope: un reenganche por persona cada 7 días
MAX_SEGUIDOS = 3             # tope: 3 reenganches sin respuesta y se detiene
PREFIJO = "cn-reeng-"
SITIO = EM.SITIO
FRASE = "Para que los cambios y mejoras se concreten, tu voz y tu voto son importantes."
SALUDO = "{% if subscriber.first_name != blank %}Hola {{ subscriber.first_name | capitalize }}:{% else %}Hola:{% endif %}"


# ---------------------------------------------------------------- decisión (pura, con prueba)
def fecha(s):
    try:
        return dt.date.fromisoformat(str(s)[:10])
    except (TypeError, ValueError):
        return None


def decidir(stats, etiquetas, alta, hoy):
    """¿Le sale hoy el reenganche? → (sí/no, motivo). stats: el objeto de Kit; etiquetas: nombres; alta: fecha de suscripción."""
    st = stats or {}
    alta = fecha(alta)
    if alta and (hoy - alta).days < DIAS_SIN_ENTRAR:
        return False, "nuevo"
    if int(st.get("sent") or 0) < DIAS_SIN_ENTRAR:
        return False, "pocos envíos"
    so, sc = st.get("sends_since_last_open"), st.get("sends_since_last_click")
    so = int(st.get("sent") or 0) if so is None else int(so)
    sc = int(st.get("sent") or 0) if sc is None else int(sc)
    if so < DIAS_SIN_ENTRAR or sc < DIAS_SIN_ENTRAR:
        return False, "activo"
    previos = sorted(d for d in (fecha(e[len(PREFIJO):]) for e in etiquetas if str(e).startswith(PREFIJO)) if d)
    if previos and (hoy - previos[-1]).days < DIAS_ENTRE_ENVIOS:
        return False, "reenganche reciente"
    ultima = max([d for d in (fecha(st.get("last_opened")), fecha(st.get("last_clicked"))) if d], default=None)
    seguidos = [d for d in previos if not ultima or d > ultima]
    if len(seguidos) >= MAX_SEGUIDOS:
        return False, "sin respuesta a 3 reenganches"
    return True, "inactivo"


# ---------------------------------------------------------------- contenido
def _get(url):
    import requests
    r = requests.get(url, timeout=60, headers={"User-Agent": "CofradeNews/1.0 (reenganche de lectores; github.com/germanperey/cofrade-datos)"})
    r.raise_for_status()
    return r


def encuestas():
    """Preguntas vigentes de Política y Turismo con cuántos votaron (de la API pública del sitio)."""
    out = {}
    for g in ("politica", "turismo"):
        try:
            d = _get(f"{SITIO}/api/encuestas?g={g}").json()
            pregs = [(e.get("p") or {}).get("es") if isinstance(e.get("p"), dict) else e.get("p") for e in d.get("encuestas") or []]
            votos = max([sum(e.get("votos") or []) for e in d.get("encuestas") or []] or [0])
            out[g] = {"preguntas": [p for p in pregs if p][:3], "votos": votos, "cierra": d.get("cierra", "")}
        except Exception:   # noqa: BLE001
            out[g] = {"preguntas": [], "votos": 0, "cierra": ""}
    return out


def tendencia(hoy):
    """El primer tema vigente de «Tendencias y Datos» publicado hoy (o el más reciente)."""
    try:
        d = json.load(open(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "datos", "tendencias.json"), encoding="utf-8"))
        temas = [t for t in ((d if isinstance(d, list) else d.get("temas")) or []) if str(t.get("vence", "9999")) >= hoy]
        temas.sort(key=lambda t: str(t.get("pub", "")), reverse=True)
        return temas[0] if temas else None
    except Exception:   # noqa: BLE001
        return None


def fuente_aparte(noticia):
    """«… hábiles. (Cooperativa) + REDIMIN» → («… hábiles.», «Cooperativa y REDIMIN»): la fuente va en su propia línea."""
    import re
    m = re.search(r"\s*\(([^()]{2,60})\)((?:\s*\+\s*[^()+]{2,40})*)\s*$", noticia)
    if not m:
        return noticia, ""
    fs = [m.group(1).strip()] + [x.strip() for x in m.group(2).split("+") if x.strip()]
    return noticia[:m.start()].rstrip(), (", ".join(fs[:-1]) + " y " + fs[-1]) if len(fs) > 1 else fs[0]


def armar(d, noticia, enc, tend):
    f = d.isoformat()
    noticia, fuente = fuente_aparte(noticia)
    ir = f"{SITIO}/ir/{f}?d=reenganche"
    p = lambda t: f'<p style="margin:0 0 16px">{t}</p>'   # noqa: E731
    boton = lambda url, t, fondo="#C9A227": (   # noqa: E731
        f'<a href="{url}" style="display:inline-block;box-sizing:border-box;width:240px;max-width:100%;text-align:center;background:{fondo};'
        f'color:#0B1F3A;font:700 16px/1 Arial,sans-serif;text-decoration:none;padding:15px 10px;border-radius:999px;margin:0 8px 10px 0">{t}</a>')
    def caja(n, tit, cuerpo, url, cta):
        return (f'<div style="border:1px solid #E6DFCF;border-left:4px solid #C9A227;border-radius:14px;padding:16px 18px;margin:0 0 14px">'
                f'<p style="margin:0 0 6px;font:700 12px/1 Arial,sans-serif;letter-spacing:.12em;color:#9A7B2F">{n}</p>'
                f'<p style="margin:0 0 8px;font:700 20px/1.3 Georgia,serif;color:#0B1F3A">{tit}</p>{cuerpo}'
                f'<a href="{url}" style="font:700 15px Arial,sans-serif;color:#0B1F3A">{cta} →</a></div>')
    def lista(xs):
        return ('<ul style="margin:0 0 12px;padding-left:20px">' + "".join(f'<li style="margin:0 0 6px">{H.escape(x)}</li>' for x in xs) + "</ul>") if xs else ""
    def votos(n):
        return f'<p style="margin:0 0 10px;color:#5A6577;font:14px/1.4 Arial,sans-serif">Ya votaron {n} personas esta semana.</p>' if n >= 10 else ""
    pol, tur = enc.get("politica") or {}, enc.get("turismo") or {}
    bloques = [
        caja("LO MÁS IMPORTANTE DE HOY", H.escape(noticia),
             f'<p style="margin:0 0 10px;color:#5A6577;font:14px/1.4 Arial,sans-serif">Fuente: {H.escape(fuente)}</p>' if fuente else "", ir, "Leer en Cofrade News"),
        caja("1 · ENCUESTA DE POLÍTICA", "¿Qué opinas tú?", lista(pol.get("preguntas")) + votos(pol.get("votos", 0)), f"{SITIO}/edicion#encw", "Votar ahora"),
        caja("2 · ENCUESTA DE TURISMO", "Tu próximo viaje por Chile", lista(tur.get("preguntas")) + votos(tur.get("votos", 0)), f"{SITIO}/edicion#enctur", "Votar en turismo"),
        caja("3 · CARTA AL PRESIDENTE", "Dile lo que piensas, en 200 caracteres",
             p("Una sugerencia, un reclamo o una felicitación. Cada lunes publicamos las cartas más destacadas."), f"{SITIO}/edicion#cartaw", "Escribir mi carta"),
    ]
    if tend and tend.get("titulo"):
        bloques.append(caja("DATO ÚTIL DE HOY", H.escape(tend["titulo"]), p(H.escape(tend.get("bajada", ""))), f"{SITIO}/edicion#tendencias", "Ver el dato"))
    html = (f'<div style="font:17px/1.6 Georgia,\'Times New Roman\',serif;color:#0B1F3A;max-width:580px;margin:0 auto;padding:8px 4px">'
            '<p style="margin:0 0 18px;font:700 13px/1 Arial,sans-serif;letter-spacing:.14em;text-transform:uppercase;color:#9A7B2F">Cofrade News · Te guardamos lo mejor</p>'
            + p(SALUDO)
            + p("Hace unos días que no pasas por Cofrade News, así que te dejamos lo esencial en un minuto:")
            + "".join(bloques)
            + '<div style="background:#0B1F3A;color:#F3EBDD;border-radius:16px;padding:22px 22px 12px;margin:22px 0">'
            f'<p style="margin:0 0 12px;font:700 22px/1.3 Georgia,serif;color:#E2BE6A">{FRASE}</p>'
            '<p style="margin:0 0 16px;color:#FFFFFF">Una opinión sola se pierde en el ruido; miles juntas se notan. Votar te toma 10 segundos.</p>'
            f'<p style="margin:0 0 10px">{boton(ir, "Entrar al diario de hoy")}{boton(f"{SITIO}/escuchar/{f}?d=reenganche", "▶ Escuchar en 3 minutos", "#F3EBDD")}</p></div>'
            + '<p style="margin:22px 0 0">Un cordial saludo,<br><b>Equipo Cofrade News</b><br><a href="https://www.cofrad.es/" style="color:#0B1F3A">www.cofrad.es</a></p>'
            '<p style="margin:18px 0 0;font:13px/1.5 Arial,sans-serif;color:#5A6577">Recibes este correo porque te suscribiste a Cofrade News y hace unos días no abres el diario. '
            'Nunca te escribimos más de una vez por semana por esto. Cofrade News no es un canal oficial de la Presidencia de la República.</p></div>')
    asunto = "Lo más importante de hoy y dos encuestas que esperan tu voto"
    previo = (noticia[:110] + "…") if len(noticia) > 110 else noticia
    return {"asunto": asunto, "previo": previo, "html": html}


def contenido(d):
    r = _get(EM.RAW_ED.format(d.isoformat()))
    balas = EM.cinco(EM.extraer(r.text))
    if not balas:
        raise RuntimeError("la edición de hoy no trae «Lo que mueve la aguja hoy»")
    return armar(d, balas[0], encuestas(), tendencia(d.isoformat()))


# ---------------------------------------------------------------- Kit
def kit(m, ruta, **kw):
    """Kit permite unas 120 llamadas por minuto: una cada 0,6 s y, si responde 429, espera y reintenta (sin mostrar ids)."""
    import re
    import time
    for intento in range(6):
        time.sleep(0.6)
        try:
            return EM._kit(m, ruta, os.environ["KIT_API_KEY"], **kw)
        except RuntimeError as ex:
            if "HTTP 429" not in str(ex) or intento == 5:
                raise RuntimeError(re.sub(r"/\d{5,}", "/<id>", str(ex))) from None
            time.sleep(20 * (intento + 1))


def lectores():
    tags = kit("GET", "/tags?per_page=1000").get("tags") or []
    t = next((x for x in tags if x.get("name") == EM.ETIQUETA), None)
    if not t:
        return [], tags
    out, cur = [], ""
    while True:
        d = kit("GET", f"/tags/{t['id']}/subscribers?per_page=500&status=active" + (f"&after={cur}" if cur else ""))
        out += d.get("subscribers") or []
        pg = d.get("pagination") or {}
        if not pg.get("has_next_page"):
            return out, tags
        cur = pg.get("end_cursor")


def evaluar(hoy):
    subs, tags = lectores()
    res, salen = {}, []
    for s in subs:
        sid = s["id"]
        st = (kit("GET", f"/subscribers/{sid}/stats").get("subscriber") or {}).get("stats") or {}
        alta = s.get("tagged_at") or s.get("created_at")
        ok, por = decidir(st, [], alta, hoy)
        if ok:   # solo a los inactivos se les piden las etiquetas (ahorra la mitad de las llamadas)
            et = [x.get("name") for x in (kit("GET", f"/subscribers/{sid}/tags?per_page=1000").get("tags") or [])]
            ok, por = decidir(st, et, alta, hoy)
        res[por] = res.get(por, 0) + 1
        if ok:
            salen.append(sid)
    return subs, tags, res, salen


def es_quincenal(d):
    """Lunes por medio desde QUINCENAL_DESDE (28-12-2026, 11-01-2027, 25-01-2027…)."""
    return d.weekday() == 0 and d >= QUINCENAL_DESDE and (d - QUINCENAL_DESDE).days % 14 == 0


def armar_quincenal(d, enc):
    """Regla 597: correo a todos los suscriptores, lunes por medio: votar las encuestas de la semana y escribir la Carta al Presidente."""
    p = lambda t: f'<p style="margin:0 0 16px">{t}</p>'   # noqa: E731
    def lista(xs):
        return ('<ul style="margin:0 0 12px;padding-left:20px">' + "".join(f'<li style="margin:0 0 6px">{H.escape(x)}</li>' for x in xs) + "</ul>") if xs else ""
    def votos(n):
        return f'<p style="margin:0 0 10px;color:#5A6577;font:14px/1.4 Arial,sans-serif">Ya votaron {n} personas esta semana.</p>' if n >= 10 else ""
    def caja(n, tit, cuerpo, url, cta):
        return (f'<div style="border:1px solid #E6DFCF;border-left:4px solid #C9A227;border-radius:14px;padding:16px 18px;margin:0 0 14px">'
                f'<p style="margin:0 0 6px;font:700 12px/1 Arial,sans-serif;letter-spacing:.12em;color:#9A7B2F">{n}</p>'
                f'<p style="margin:0 0 8px;font:700 20px/1.3 Georgia,serif;color:#0B1F3A">{tit}</p>{cuerpo}'
                f'<a href="{url}" style="display:inline-block;background:#C9A227;color:#0B1F3A;font:700 15px/1 Arial,sans-serif;text-decoration:none;'
                f'padding:13px 22px;border-radius:999px">{cta}</a></div>')
    pol, tur = enc.get("politica") or {}, enc.get("turismo") or {}
    cierra = fecha(pol.get("cierra") or tur.get("cierra")) or (d + dt.timedelta(days=6))
    cierre = f"{EM.DIAS[cierra.weekday()]} {cierra.day} de {EM.MESES[cierra.month - 1]} a las 23:59"
    q = "?utm_source=correo&utm_campaign=quincenal"
    wa = "https://wa.me/?text=" + urllib.parse.quote("En Cofrade News puedes votar cada semana sobre el Gobierno, el Congreso y el turismo en Chile, "
                                                     "y escribirle una carta al Presidente. Es gratis: https://www.cofrad.es/edicion?utm_source=whatsapp&utm_campaign=quincenal")
    html = ('<div style="font:17px/1.6 Georgia,\'Times New Roman\',serif;color:#0B1F3A;max-width:580px;margin:0 auto;padding:8px 4px">'
            '<p style="margin:0 0 18px;font:700 13px/1 Arial,sans-serif;letter-spacing:.14em;text-transform:uppercase;color:#9A7B2F">Cofrade News · Tu voz esta semana</p>'
            + p(SALUDO)
            + p(f"Ya están abiertas las encuestas de esta semana. Puedes votar hasta el <b>{cierre}</b>; te toma menos de un minuto.")
            + caja("1 · ENCUESTA DE POLÍTICA", "¿Cómo lo están haciendo?", lista(pol.get("preguntas")) + votos(pol.get("votos", 0)), f"{SITIO}/edicion{q}#encw", "Votar en Política")
            + caja("2 · ENCUESTA DE TURISMO", "Tu próximo viaje por Chile", lista(tur.get("preguntas")) + votos(tur.get("votos", 0)), f"{SITIO}/edicion{q}#enctur", "Votar en Turismo")
            + caja("3 · CARTA AL PRESIDENTE", "Dile lo que piensas, en 200 caracteres",
                   p("Elige si es una sugerencia, un reclamo, un comentario o una felicitación. Cada lunes a las 07:00 publicamos las cartas más destacadas, "
                     "con el nombre y la comuna de quien la escribe."), f"{SITIO}/edicion{q}#cartaw", "Escribir mi carta")
            + '<div style="background:#0B1F3A;color:#F3EBDD;border-radius:16px;padding:22px 22px 12px;margin:22px 0">'
            f'<p style="margin:0 0 12px;font:700 22px/1.3 Georgia,serif;color:#E2BE6A">{FRASE}</p>'
            '<p style="margin:0 0 16px;color:#FFFFFF">Mientras más personas votan, más pesa el resultado. Si compartes este correo con tu familia y tus grupos, '
            'tu opinión se suma a muchas más.</p>'
            f'<p style="margin:0 0 10px"><a href="{wa}" style="display:inline-block;background:#F3EBDD;color:#0B1F3A;font:700 16px/1 Arial,sans-serif;'
            'text-decoration:none;padding:15px 22px;border-radius:999px">Compartir por WhatsApp</a></p></div>'
            + '<p style="margin:22px 0 0">Un cordial saludo,<br><b>Equipo Cofrade News</b><br><a href="https://www.cofrad.es/" style="color:#0B1F3A">www.cofrad.es</a></p>'
            '<p style="margin:18px 0 0;font:13px/1.5 Arial,sans-serif;color:#5A6577">Recibes este correo porque te suscribiste a Cofrade News. Te escribimos sobre las '
            'encuestas un lunes por medio. Cofrade News no es un canal oficial de la Presidencia de la República.</p></div>')
    return {"asunto": "Ya puedes votar: las encuestas de la semana y tu carta al Presidente",
            "previo": f"{len(pol.get('preguntas') or []) + len(tur.get('preguntas') or [])} preguntas sobre el país y tu próximo viaje. Votas hasta el {cierre}.",
            "html": html}


def programar(m, tag_id, descripcion, minutos=10, cuando=None):
    """Crea el envío en Kit para quienes tienen la etiqueta tag_id. Si ya existe uno con la misma descripción, no lo repite."""
    previos = kit("GET", "/broadcasts?per_page=50").get("broadcasts") or []
    if any((b.get("description") or "") == descripcion for b in previos):
        return "ya programado"
    envio = (cuando or (dt.datetime.now(EM.TZ) + dt.timedelta(minutes=minutos))).astimezone(dt.timezone.utc).isoformat(timespec="seconds")
    cuerpo = {"subject": m["asunto"], "preview_text": m["previo"], "description": descripcion, "content": m["html"],
              "public": False, "published_at": envio, "send_at": envio, "email_address": EM.REMITENTE,
              "subscriber_filter": [{"all": [{"type": "tag", "ids": [tag_id]}], "any": None, "none": None}]}
    try:
        b = kit("POST", "/broadcasts", json=cuerpo).get("broadcast") or {}
    except RuntimeError as ex:
        if "422" not in str(ex):
            raise
        cuerpo.pop("email_address")
        b = kit("POST", "/broadcasts", json=cuerpo).get("broadcast") or {}
    return f"programado (Kit {b.get('id')})"


def quincenal(modo, hoy):
    if modo == "vista-quincenal":
        m = armar_quincenal(hoy, encuestas())
        open("quincenal.html", "w", encoding="utf-8").write(f"<!-- Asunto: {m['asunto']} | Previo: {m['previo']} -->\n" + m["html"])
        print("Vista en quincenal.html ·", m["asunto"]); return 0
    if not es_quincenal(hoy):
        print(f"Hoy {hoy} no es lunes de correo quincenal (el próximo sale un lunes por medio desde {QUINCENAL_DESDE})."); return 0
    if not os.environ.get("KIT_API_KEY"):
        print("Falta KIT_API_KEY: no hago nada."); return 0
    enc = encuestas()
    if not (enc.get("politica") or {}).get("preguntas"):
        print("No pude leer las encuestas de esta semana: no envío un correo sin preguntas."); return 1
    tags = kit("GET", "/tags?per_page=1000").get("tags") or []
    t = next((x for x in tags if x.get("name") == EM.ETIQUETA), None)
    if not t:
        print("Aún no existe la etiqueta de lectores."); return 0
    ahora = dt.datetime.now(EM.TZ)
    cuando = max(ahora + dt.timedelta(minutes=10), ahora.replace(hour=QUINCENAL_HORA, minute=30, second=0, microsecond=0))
    print("Quincenal:", programar(armar_quincenal(hoy, enc), t["id"], "Encuestas quincenal " + hoy.isoformat(), cuando=cuando)); return 0


def main(argv):
    modo = argv[1] if len(argv) > 1 else "medir"
    hoy = dt.datetime.now(EM.TZ).date()
    if modo in ("quincenal", "vista-quincenal"):
        return quincenal(modo, hoy)
    if modo == "vista":
        m = contenido(hoy)
        open("reenganche.html", "w", encoding="utf-8").write(f"<!-- Asunto: {m['asunto']} | Previo: {m['previo']} -->\n" + m["html"])
        print("Vista en reenganche.html ·", m["asunto"]); return 0
    if not os.environ.get("KIT_API_KEY"):
        print("Falta KIT_API_KEY: no hago nada."); return 0
    subs, tags, res, salen = evaluar(hoy)
    print(f"Suscriptores activos: {len(subs)} · motivos: {json.dumps(res, ensure_ascii=False)} · hoy saldría a: {len(salen)}")
    if modo != "enviar":
        return 0
    if not REENGANCHE_ACTIVO:
        print("REENGANCHE_ACTIVO = False: no envío (falta la aprobación de Germán)."); return 0
    if not salen:
        print("Nadie cumple hoy las condiciones."); return 0
    if es_quincenal(hoy):
        print("Hoy sale el correo quincenal de encuestas a todos: el reenganche espera a mañana."); return 0
    m = contenido(hoy)
    nombre = PREFIJO + hoy.isoformat()
    t = next((x for x in tags if x.get("name") == nombre), None) or kit("POST", "/tags", json={"name": nombre}).get("tag")
    for sid in salen:
        kit("POST", f"/tags/{t['id']}/subscribers/{sid}", json={})
    print(f"Reenganche para {len(salen)} lectores:", programar(m, t["id"], "Reenganche " + hoy.isoformat())); return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
