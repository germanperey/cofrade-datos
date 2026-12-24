#!/usr/bin/env python3
"""Regla 565 (24-12-2026, Germán aprobó el «Motor de Audiencia Diario», frente 2): publica cada mañana el video vertical del día
en las redes que ya tienen su cuenta conectada, con un enlace medido a la edición (?d=red, así el Panel sabe qué red trajo lectores).

  · YouTube Shorts: sube el video (secretos YT_CLIENT_ID, YT_CLIENT_SECRET, YT_REFRESH_TOKEN).
  · Bluesky: publicación con las 3 del día, la tarjeta de la edición y una imagen del video (variable BSKY_HANDLE, secreto BSKY_APP_PASSWORD).
  · Telegram: el video dentro del canal (secreto TELEGRAM_BOT_TOKEN, variable TELEGRAM_CANAL); el texto y el audio ya los manda el
    Envío de la mañana.

Una red sin su llave queda «sin cuenta» y no es una falla. Nunca publica dos veces lo mismo: lo publicado queda en
datos/redes-estado.json y una segunda corrida (o la del Agente reparador) solo intenta lo que falta o falló.

Uso: python3 herramientas/redes_dia.py CARPETA   (CARPETA con Cofrade-News-F-datos.json, -vertical.mp4 y -vertical-web.mp4)
"""
import datetime as dt
import html
import json
import os
import subprocess
import sys
import time
import zoneinfo

import requests

TZ = zoneinfo.ZoneInfo("America/Santiago")
SITIO = "https://www.cofrad.es"
ESTADO = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "datos", "redes-estado.json")
REDES = ("youtube", "bluesky", "telegram")
UA = "CofradeNews-Redes/1.0 (+https://www.cofrad.es)"


def hoy():
    return os.environ.get("FECHA") or dt.datetime.now(TZ).date().isoformat()


def leer_estado(f):
    try:
        e = json.load(open(ESTADO, encoding="utf-8"))
    except (OSError, ValueError):
        e = {}
    return e if e.get("fecha") == f else {"fecha": f, "redes": {}, "sin": []}


def textos(datos, f):
    """Los textos de cada red, armados con lo que ya dice el video (nada inventado)."""
    tit = lambda x: str((x.get("titulo") or x.get("t") or "") if isinstance(x, dict) else x).strip()   # el video guarda cada noticia como ficha
    top = [tit(x) for x in (datos.get("top") or []) if tit(x)][:3]
    if not top:   # respaldo: las frases de «Lo que mueve la aguja hoy» del propio video
        fr = [x[2] for x in datos.get("frases") or [] if len(x) > 2]
        top = [x for x in fr[2:5] if len(x) > 20]
    fecha = str(datos.get("fecha") or f)
    corto = lambda s, n: s if len(s) <= n else s[: n - 1].rsplit(" ", 1)[0] + "…"
    enlace = lambda red: f"{SITIO}/ir/{f}?d={red}"
    yt_titulo = corto(f"{fecha.split(' de 20')[0]}: {top[0]}" if top else f"Cofrade News · {fecha}", 95)
    yt_desc = (f"Cofrade News · {fecha}\n\n" + "\n".join(f"• {t}" for t in top)
               + f"\n\nLee y escucha la edición completa, gratis: {enlace('youtube')}\nCada mañana a las 7, con cada dato y su fuente."
               + "\n\n#Shorts #Chile #Noticias #CofradeNews")
    bs = f"Cofrade News · {fecha.split(' de 20')[0]}\n\n" + "\n".join(f"• {corto(t, 80)}" for t in top[:3])
    while len(bs) > 280 and top:   # Bluesky admite 300 caracteres; se deja margen
        top = top[:-1]
        bs = f"Cofrade News · {fecha.split(' de 20')[0]}\n\n" + "\n".join(f"• {corto(t, 80)}" for t in top)
    tg = (f"<b>🎬 El resumen de hoy en video</b>\n{html.escape(fecha)}\n\n" + "\n".join(f"• {html.escape(t)}" for t in top)
          + f'\n\n<a href="{enlace("telegram")}">Leer la edición completa</a>')[:1000]
    return {"yt_titulo": yt_titulo, "yt_desc": yt_desc[:4900], "bs": bs, "tg": tg, "enlace": enlace, "fecha": fecha, "top": top}


def youtube(video, T):
    cid, cs, rt = (os.environ.get(k, "") for k in ("YT_CLIENT_ID", "YT_CLIENT_SECRET", "YT_REFRESH_TOKEN"))
    if not (cid and cs and rt):
        return None
    tok = requests.post("https://oauth2.googleapis.com/token", timeout=30, data={
        "client_id": cid, "client_secret": cs, "refresh_token": rt, "grant_type": "refresh_token"}).json().get("access_token")
    if not tok:
        raise RuntimeError("YouTube no entregó permiso (revisa YT_REFRESH_TOKEN)")
    meta = {"snippet": {"title": T["yt_titulo"], "description": T["yt_desc"], "categoryId": "25", "defaultLanguage": "es",
                        "defaultAudioLanguage": "es", "tags": ["Cofrade News", "Chile", "noticias", "resumen del día"]},
            # Desde el 16-11-2026 YouTube ya no supone «sin publicidad pagada»: se declara. La voz del video es sintética: se declara también.
            "status": {"privacyStatus": "public", "selfDeclaredMadeForKids": False, "embeddable": True, "containsSyntheticMedia": True},
            "paidProductPlacementDetails": {"hasPaidProductPlacement": False}}
    n = os.path.getsize(video)
    r = requests.post("https://www.googleapis.com/upload/youtube/v3/videos?uploadType=resumable&part=snippet,status,paidProductPlacementDetails", timeout=60,
                      headers={"Authorization": f"Bearer {tok}", "Content-Type": "application/json; charset=UTF-8",
                               "X-Upload-Content-Type": "video/mp4", "X-Upload-Content-Length": str(n)}, data=json.dumps(meta))
    if r.status_code >= 400 or "Location" not in r.headers:
        raise RuntimeError(f"YouTube HTTP {r.status_code} {r.text[:160]}")
    with open(video, "rb") as fh:
        s = requests.put(r.headers["Location"], data=fh, timeout=600, headers={"Content-Type": "video/mp4", "Content-Length": str(n)})
    j = s.json() if s.text else {}
    if s.status_code >= 400 or not j.get("id"):
        raise RuntimeError(f"YouTube HTTP {s.status_code} {s.text[:160]}")
    estado = (j.get("status") or {}).get("privacyStatus", "")
    return {"url": f"https://youtube.com/shorts/{j['id']}", "detalle": "público" if estado == "public" else f"quedó {estado} (revisa el proyecto en Google Cloud)"}


def foto(video, salida):
    """Un cuadro del video (segundo 8) para la tarjeta de Bluesky, en JPEG bajo 900 KB."""
    for q in (4, 8, 14):
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", "8", "-i", video, "-frames:v", "1", "-vf", "scale=720:-2", "-q:v", str(q), salida], check=True)
        if os.path.getsize(salida) < 900_000:
            return salida
    return salida


def bluesky(video, T, f):
    quien, clave = os.environ.get("BSKY_HANDLE", ""), os.environ.get("BSKY_APP_PASSWORD", "")
    if not (quien and clave):
        return None
    api = "https://bsky.social/xrpc/"
    s = requests.post(api + "com.atproto.server.createSession", json={"identifier": quien, "password": clave}, timeout=30).json()
    if not s.get("accessJwt"):
        raise RuntimeError("Bluesky no aceptó la clave de aplicación: " + str(s.get("message", ""))[:100])
    H = {"Authorization": "Bearer " + s["accessJwt"]}
    img = foto(video, "/tmp/redes-foto.jpg")
    b = requests.post(api + "com.atproto.repo.uploadBlob", data=open(img, "rb").read(), timeout=60,
                      headers={**H, "Content-Type": "image/jpeg"}).json().get("blob")
    rec = {"$type": "app.bsky.feed.post", "text": T["bs"], "langs": ["es"],
           "createdAt": dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds").replace("+00:00", "Z"),
           "embed": {"$type": "app.bsky.embed.external", "external": {"uri": T["enlace"]("bluesky"), "title": f"Cofrade News · {T['fecha']}",
                                                                       "description": "El diario de la mañana de Chile: gratis, con cada dato y su fuente. Para leer o escuchar.",
                                                                       **({"thumb": b} if b else {})}}}
    r = requests.post(api + "com.atproto.repo.createRecord", headers=H, timeout=30,
                      json={"repo": s["did"], "collection": "app.bsky.feed.post", "record": rec}).json()
    if not r.get("uri"):
        raise RuntimeError("Bluesky no publicó: " + str(r.get("message", r))[:120])
    return {"url": f"https://bsky.app/profile/{quien}/post/{r['uri'].rsplit('/', 1)[-1]}", "detalle": "publicado"}


def telegram(video, T):
    tok, canal = os.environ.get("TELEGRAM_BOT_TOKEN", ""), os.environ.get("TELEGRAM_CANAL", "")
    if not (tok and canal):
        return None
    with open(video, "rb") as fh:
        r = requests.post(f"https://api.telegram.org/bot{tok}/sendVideo", timeout=300, files={"video": ("cofrade-news.mp4", fh, "video/mp4")},
                          data={"chat_id": canal, "caption": T["tg"], "parse_mode": "HTML", "supports_streaming": "true", "width": 720, "height": 1280})
    j = r.json() if r.headers.get("content-type", "").startswith("application/json") else {}
    if not j.get("ok"):
        raise RuntimeError(f"Telegram HTTP {r.status_code} {str(j.get('description') or r.text)[:140]}")
    return {"url": "", "detalle": "publicado"}


def main(argv):
    carpeta = argv[1] if len(argv) > 1 else "/tmp/redes"
    f = hoy()
    base = os.path.join(carpeta, f"Cofrade-News-{f}-")
    if not (os.path.exists(base + "datos.json") and os.path.exists(base + "vertical-web.mp4")):
        print(f"El video de hoy ({f}) todavía no está: la próxima vuelta lo publica.")
        return 0
    E = leer_estado(f)
    T = textos(json.load(open(base + "datos.json", encoding="utf-8")), f)
    grande = base + "vertical.mp4" if os.path.exists(base + "vertical.mp4") else base + "vertical-web.mp4"
    pasos = {"youtube": lambda: youtube(grande, T), "bluesky": lambda: bluesky(base + "vertical-web.mp4", T, f),
             "telegram": lambda: telegram(base + "vertical-web.mp4", T)}
    E["sin"] = []
    for red in REDES:
        if (E["redes"].get(red) or {}).get("ok"):
            print(f"{red}: ya publicado hoy ({E['redes'][red].get('url') or 'ok'})")
            continue
        try:
            r = pasos[red]()
        except Exception as ex:   # noqa: BLE001  una red que falla no detiene a las demás
            E["redes"][red] = {"ok": False, "detalle": str(ex)[:200], "hora": dt.datetime.now(TZ).strftime("%H:%M")}
            print(f"{red}: FALLÓ · {ex}")
            continue
        if r is None:
            E["sin"].append(red)
            E["redes"].pop(red, None)
            print(f"{red}: sin cuenta conectada todavía")
        else:
            E["redes"][red] = {"ok": True, **r, "hora": dt.datetime.now(TZ).strftime("%H:%M")}
            print(f"{red}: {r['detalle']} {r.get('url', '')}")
        time.sleep(1)
    E["generado"] = dt.datetime.now(TZ).isoformat(timespec="seconds")
    os.makedirs(os.path.dirname(ESTADO), exist_ok=True)
    json.dump(E, open(ESTADO, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
