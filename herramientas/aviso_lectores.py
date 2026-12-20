"""Aviso único a los lectores suscritos (Kit, etiqueta «cofrade-news»): encuestas de la semana, encuestas de turismo y Carta al Presidente.

20-12-2026 · Germán, 12:28: «sería conveniente que le mandes un email a todos los usuarios que están registrados informándole esta
novedad [...] 2 encuestas para que participen con su voz, con su voto [...] la vitrina directa para poder hablarle cara a cara al
presidente»; 12:29: «destaques la posibilidad de que ellos compartan estos contenidos [...] los cambios se producen cuando las personas se
expresan». Sale solo cuando Germán aprueba el texto: Actions → «Aviso a los lectores» → Run workflow → enviar = si.

  python3 herramientas/aviso_lectores.py vista --salida aviso.html     (muestra el correo, no envía nada)
  python3 herramientas/aviso_lectores.py enviar                         (necesita KIT_API_KEY; una sola vez)
"""
import datetime as dt
import json
import os
import sys
import urllib.parse

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

SITIO = "https://www.cofrad.es"
ASUNTO = "Tu voz cuenta: vota en las encuestas y escríbele al Presidente"
PREVIO = "Dos encuestas abiertas hasta el domingo 27 y una carta que lee todo Chile."
# 12:31 (Germán): el mensaje que se comparte lleva la misma idea persuasiva, «para que esto crezca como una bola de nieve»
COMPARTIR = ("Los cambios llegan cuando la gente habla. En Cofrade News puedes votar gratis en las encuestas de la semana y escribirle una carta "
             "al Presidente. Una voz sola se pierde; miles de voces juntas se escuchan, y las autoridades las acogen. Participa, vota y compártelo "
             "tú también: " + SITIO + "/edicion")
WA = "https://wa.me/?text=" + urllib.parse.quote(COMPARTIR)
MAIL = "mailto:?subject=" + urllib.parse.quote("Tu voz cuenta: vota y escríbele al Presidente") + "&body=" + urllib.parse.quote(COMPARTIR)
# Germán, 12:46: «me gustaría que ese correo llegara personalizado [...] si comparten, [...] en forma genérica con el hola sin nombre»
SALUDO = "{% if subscriber.first_name != blank %}Hola {{ subscriber.first_name | capitalize }}:{% else %}Hola:{% endif %}"
REGISTRO = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "herramientas", "aviso-lectores-enviado.json")   # fuera de datos/: es un registro de una sola vez, no un dato vigilado


def correo():
    p = lambda t: f'<p style="margin:0 0 16px">{t}</p>'   # noqa: E731
    boton = lambda url, t, fondo="#C9A227", color="#0B1F3A": (   # noqa: E731
        f'<a href="{url}" style="display:inline-block;box-sizing:border-box;width:230px;max-width:100%;text-align:center;background:{fondo};color:{color};font:700 16px/1 Arial,sans-serif;text-decoration:none;padding:15px 10px;border-radius:999px;margin:0 8px 10px 0">{t}</a>')   # Germán, 12:46: los botones, siempre del mismo tamaño
    item = lambda n, tit, txt, url, cta: (   # noqa: E731
        f'<div style="border:1px solid #E6DFCF;border-left:4px solid #C9A227;border-radius:14px;padding:16px 18px;margin:0 0 14px">'
        f'<p style="margin:0 0 6px;font:700 12px/1 Arial,sans-serif;letter-spacing:.12em;color:#9A7B2F">{n}</p>'
        f'<p style="margin:0 0 8px;font:700 20px/1.3 Georgia,serif;color:#0B1F3A">{tit}</p><p style="margin:0 0 12px">{txt}</p>'
        f'<a href="{url}" style="font:700 15px Arial,sans-serif;color:#0B1F3A">{cta} →</a></div>')
    return (f'<div style="font:17px/1.6 Georgia,\'Times New Roman\',serif;color:#0B1F3A;max-width:580px;margin:0 auto;padding:8px 4px">'
            '<p style="margin:0 0 18px;font:700 13px/1 Arial,sans-serif;letter-spacing:.14em;text-transform:uppercase;color:#9A7B2F">Cofrade News · Novedad</p>'
            + p(SALUDO)
            + p("Desde hoy Cofrade News tiene tres espacios nuevos para que tu opinión no se quede en la sobremesa: llegue lejos y se cuente.")
            + item("1 · EN POLÍTICA", "Encuestas de la semana",
                   "¿Apruebas o desapruebas la forma en que el Presidente conduce su gobierno? ¿Y al gabinete y al Congreso? Votas con un toque y ves al instante cómo va el resultado.",
                   f"{SITIO}/edicion#encw", "Votar ahora")
            + item("2 · EN TURISMO", "Encuestas de turismo",
                   "Qué destino de Chile te gustaría visitar este verano, qué vacaciones prefieres y cuánto piensas gastar. Tu respuesta ayuda a muchos a elegir su próximo viaje.",
                   f"{SITIO}/edicion#enctur", "Votar en turismo")
            + item("3 · AL FINAL DE POLÍTICA", "Carta al Presidente",
                   "En 200 caracteres le dices directamente lo que piensas: una sugerencia, un reclamo, un comentario o una felicitación. Cada lunes publicamos las cartas más destacadas, con el nombre, la comuna y el perfil de LinkedIn de quien la escribe.",
                   f"{SITIO}/edicion#cartaw", "Escribir mi carta")
            + p("Las encuestas están abiertas hasta el <b>domingo 27 de diciembre a las 23:59</b>, y cada semana cambian las preguntas. Para que cada persona vote una sola vez, entras con tu cuenta de Google. "
                "Para ti, como suscriptor, participar es gratis: usa la misma cuenta de Google del correo donde recibes Cofrade News.")
            + '<div style="background:#0B1F3A;color:#F3EBDD;border-radius:16px;padding:22px 22px 12px;margin:22px 0">'
            '<p style="margin:0 0 12px;font:700 22px/1.3 Georgia,serif;color:#E2BE6A">Los cambios llegan cuando la gente habla</p>'
            '<p style="margin:0 0 14px;color:#FFFFFF">Un país no mejora solo. Mejora cuando sus personas opinan, votan y lo dicen en voz alta. Una opinión aislada se pierde en el ruido; miles de opiniones juntas se notan, y las autoridades las escuchan.</p>'
            '<p style="margin:0 0 14px;color:#FFFFFF">Por eso te pedimos dos cosas: <b style="color:#FFFFFF">participa</b>, y <b style="color:#FFFFFF">comparte este correo</b> con tu familia, tus amigos y tus grupos de WhatsApp. Cada persona que se suma hace más fuerte la voz de todos, y así las mejoras para la sociedad llegan más temprano que tarde.</p>'
            f'<p style="margin:0 0 10px">{boton(WA, "Compartir por WhatsApp")}{boton(MAIL, "Compartir por correo", "#F3EBDD")}</p>'
            '<p style="margin:0 0 12px;font:14px/1.5 Arial,sans-serif;color:#C9D3E3">El mensaje que se comparte dice: «' + COMPARTIR.replace(SITIO + "/edicion", "www.cofrad.es/edicion") + '»</p></div>'
            + p("Gracias por ser parte de Cofrade News.")
            + f'<p style="margin:22px 0 0">Un cordial saludo,<br><b>Equipo Cofrade News</b><br><a href="{SITIO}/" style="color:#0B1F3A">www.cofrad.es</a> · <a href="mailto:hola@cofrad.es" style="color:#0B1F3A">hola@cofrad.es</a></p>'
            '<p style="margin:18px 0 0;font:13px/1.5 Arial,sans-serif;color:#5A6577">Cofrade News no es un canal oficial de la Presidencia de la República.</p></div>')


def main():
    accion = sys.argv[1] if len(sys.argv) > 1 else "vista"
    if accion == "vista":
        sal = sys.argv[sys.argv.index("--salida") + 1] if "--salida" in sys.argv else "aviso.html"
        open(sal, "w", encoding="utf-8").write(f'<!doctype html><meta charset="utf-8"><title>{ASUNTO}</title><body style="background:#FBF8F1;margin:0;padding:20px">'
                                               f'<p style="font:13px Arial;color:#5A6577;max-width:580px;margin:0 auto 12px"><b>Asunto:</b> {ASUNTO}<br><b>Vista previa:</b> {PREVIO}</p>{correo().replace(SALUDO, "Hola Germán:")}</body>')
        print("VISTA", sal)
        return
    # 20-12 19:18 (Germán): «Favor enviar nuevamente el email con la modificación y corrección» → reenvío único con el recuadro legible.
    reg, asunto, previo = REGISTRO, ASUNTO, PREVIO
    if accion == "reenviar":
        reg = REGISTRO.replace("-enviado.json", "-reenviado.json")
        asunto = "Versión corregida · " + ASUNTO
        previo = "Te lo reenviamos con el texto más fácil de leer. " + PREVIO
    if os.path.exists(reg):
        print("Este aviso ya se envió:", open(reg, encoding="utf-8").read())
        return
    clave = os.environ.get("KIT_API_KEY")
    if not clave:
        raise SystemExit("Falta el secreto KIT_API_KEY")
    import envio_manana as E
    ahora = dt.datetime.now(E.TZ)
    m = {"asunto": asunto, "previo": previo, "html": correo()}
    tags = E._kit("GET", "/tags?per_page=1000", clave).get("tags") or []
    t = next((x for x in tags if x.get("name") == E.ETIQUETA), None)
    if not t:
        raise SystemExit("No existe la etiqueta cofrade-news en Kit")
    envio = (ahora + dt.timedelta(minutes=2)).astimezone(dt.timezone.utc).isoformat(timespec="seconds")
    cuerpo = {"subject": m["asunto"], "preview_text": m["previo"], "description": "Aviso: encuestas y Carta al Presidente", "content": m["html"], "public": False,
              "published_at": envio, "send_at": envio, "email_address": E.REMITENTE, "subscriber_filter": [{"all": [{"type": "tag", "ids": [t["id"]]}], "any": None, "none": None}]}
    try:
        b = E._kit("POST", "/broadcasts", clave, json=cuerpo).get("broadcast") or {}
    except RuntimeError as ex:
        if "422" not in str(ex):
            raise
        cuerpo.pop("email_address")
        b = E._kit("POST", "/broadcasts", clave, json=cuerpo).get("broadcast") or {}
    json.dump({"enviado": ahora.isoformat(timespec="seconds"), "kit": b.get("id")}, open(reg, "w", encoding="utf-8"))
    print(f"AVISO PROGRAMADO · Kit {b.get('id')} · sale en 2 minutos a la etiqueta cofrade-news")


if __name__ == "__main__":
    main()
