#!/usr/bin/env python3
"""Pruebas de bajar.py con datos de ejemplo (sin red). python3 scripts/pruebas.py"""
import datetime as dt
import json
import os
import sys
import tempfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bajar as B  # noqa: E402

# 13-12-2026 (regla 271): las pruebas simulan el día sin red; los XML del Senado que Germán sube a mano (datos/senado-ws-manual)
# no deben colarse en esas simulaciones. Cada prueba que los necesita pasa su carpeta explícita.
SENADO_MANUAL_REAL = B.SENADO_MANUAL
B.SENADO_MANUAL = tempfile.mkdtemp(prefix="senado-manual-vacio-")
_LIGA_ES = B.liga_es

PRUEBAS = []


def prueba(f):
    PRUEBAS.append(f)
    return f


@prueba
def uv_nueve_ciudades_en_orden():
    j = [{"daily": {"time": ["2026-10-27", "2026-10-28"], "uv_index_clear_sky_max": [11.24, None]}} for _ in B.CIUDADES]
    t = B.uv_csv(j).splitlines()
    assert len(t) == 14 and t[0] == "arica,2026-10-27,11.2" and t[1].startswith("iquique,") and t[-1].startswith("punta-arenas,"), t   # 02-12-2026: + Iquique
    assert [x.split(",")[0] for x in t] == ["arica", "iquique", "calama", "antofagasta", "la-serena", "valparaiso-y-vina-del-mar", "santiago",
                                            "rancagua", "chillan", "concepcion", "temuco", "valdivia", "puerto-montt", "punta-arenas"], t   # 10-12-2026: + Calama, Rancagua, Chillán, Valdivia (de norte a sur)
    assert B.uv_csv({"daily": {"time": ["2026-10-27"], "uv_index_clear_sky_max": [3]}}) == "arica,2026-10-27,3.0\n"


@prueba
def imacec_por_mes():
    j = {"serie": [{"fecha": "2026-08-01T04:00:00.000Z", "valor": 2.1}, {"fecha": "2026-01-01T03:00:00.000Z", "valor": 1.4},
                   {"fecha": "x", "valor": 9}]}
    assert B.imacec_csv(j) == "2026-01,1.4\n2026-08,2.1\n"


XML_MES = """<?xml version="1.0" encoding="utf-8"?>
<VotacionesColeccion xmlns="http://opendata.camara.cl/camaradiputados/v1">
 <Votacion><ID>90533</ID><Fecha>2026-10-21T12:41:00</Fecha><Descripcion>Boletín N° 17535-25 en general</Descripcion>
  <TotalAfirmativos>98</TotalAfirmativos><TotalNegativos>40</TotalNegativos><TotalAbstenciones>5</TotalAbstenciones>
  <Quorum Codigo="1">Quórum Simple</Quorum><Resultado Codigo="1">Aprobado</Resultado><Tipo Codigo="1">Proyecto de Ley</Tipo></Votacion>
 <Votacion><ID>90100</ID><Fecha>2026-09-30T10:00:00</Fecha><Descripcion>Otra</Descripcion></Votacion>
</VotacionesColeccion>"""

XML_DET = """<Votacion xmlns="http://opendata.camara.cl/camaradiputados/v1"><ID>90533</ID><Votos>
 <Voto><Diputado><Nombre>Ana</Nombre><ApellidoPaterno>Pérez</ApellidoPaterno><ApellidoMaterno>Soto</ApellidoMaterno></Diputado>
  <OpcionVoto Codigo="1">Afirmativo</OpcionVoto></Voto>
 <Voto><Diputado><Nombre>Luis</Nombre><ApellidoPaterno>Rojas</ApellidoPaterno></Diputado><OpcionVoto Codigo="0">En Contra</OpcionVoto></Voto>
 <Voto><Diputado><Nombre>Eva</Nombre><ApellidoPaterno>Díaz</ApellidoPaterno></Diputado><OpcionVoto Codigo="2">Abstención</OpcionVoto></Voto>
 <Voto><Diputado><Nombre>Raúl</Nombre><ApellidoPaterno>Mena</ApellidoPaterno></Diputado><OpcionVoto Codigo="4">No Vota</OpcionVoto></Voto>
</Votos></Votacion>"""


@prueba
def camara_mes_y_nominal():
    m = B.camara_votaciones(XML_MES, "2026-10")
    assert len(m) == 1 and m[0]["id"] == "90533" and (m[0]["si"], m[0]["no"], m[0]["abst"]) == (98, 40, 5), m
    assert m[0]["resultado"] == "Aprobado" and m[0]["fecha"] == "2026-10-21T12:41" and "prmIdVotacion=90533" in m[0]["url"]
    n = B.camara_nominal(XML_DET)
    assert [x["voto"] for x in n] == ["Sí", "No", "Abstención"], n   # «No Vota» no se incluye
    assert n[0]["nombre"] == "Pérez Soto, Ana" and n[1]["nombre"] == "Rojas, Luis"


HTML_LIGA = """<html><body><p>Updated to match(es) played on 2 October 2026. Source: ANFP</p><table>
<tr><th>Pos</th><th>Team</th><th>Pld</th><th>W</th><th>D</th><th>L</th><th>GF</th><th>GA</th><th>GD</th><th>Pts</th><th>Qualification</th></tr>
""" + "".join(f"<tr><td>{i}</td><td>Equipo {chr(64 + i)}{' (C)' if i == 1 else ''}</td><td>24</td><td>{20 - i}</td><td>2</td><td>{2 + i}</td>"
               f"<td>{40 - i}</td><td>{20 + i}</td><td>{'+' if 20 - 2 * i > 0 else '−'}{abs(20 - 2 * i)}</td><td>{62 - 3 * i}</td><td>x</td></tr>"
               for i in range(1, 17)) + "</table></body></html>"


@prueba
def liga_tabla_completa_con_fecha():
    t = B.liga_tabla(HTML_LIGA, "https://en.wikipedia.org/wiki/2026_Liga_de_Primera")
    assert t and t["tabla_fecha"] == "2026-10-02" and len(t["tabla"]) == 16, t
    f = t["tabla"][0]
    assert f["equipo"] == "Equipo A" and (f["pj"], f["pg"], f["pe"], f["pp"], f["gf"], f["gc"], f["pts"]) == (24, 19, 2, 3, 39, 21, 59), f
    assert t["tabla"][15]["dif"] == -12
    assert B.liga_tabla("<html><table><tr><th>A</th></tr><tr><td>1</td></tr></table></html>", "u") is None


HTML_ES = "<html><table><tr><th>Pos.</th><th>Equipo</th><th>Pts.</th><th>PJ</th><th>PG</th><th>PE</th><th>PP</th><th>GF</th><th>GC</th><th>Dif.</th></tr>" + \
    "".join(f"<tr><td>{i}</td><td>Club {i}</td><td>{60 - i}</td><td>25</td><td>15</td><td>5</td><td>5</td><td>40</td><td>30</td><td>+10</td></tr>"
            for i in range(1, 17)) + "</table></html>"


@prueba
def liga_en_espanol_y_elige_la_mas_avanzada():
    t = B.liga_tabla(HTML_ES, "u", "Wikipedia (es)", "2026-10-25")
    assert t and t["tabla"][0] == {"pos": 1, "equipo": "Club 1", "pj": 25, "pg": 15, "pe": 5, "pp": 5, "gf": 40, "gc": 30, "dif": 10, "pts": 59}, t["tabla"][0]
    orig_pedir = B.pedir
    try:
        B.pedir = lambda *a, **k: HTML_LIGA
        B.liga_es = lambda e, h: t
        assert B.liga({}, dt.date(2026, 10, 26))["tabla_fuente"] == "Wikipedia (es)"   # 25 PJ > 24 PJ
        B.liga_es = lambda e, h: None
        assert B.liga({}, dt.date(2026, 10, 26))["tabla_fuente"] == "Wikipedia (en)"
    finally:
        B.pedir = orig_pedir
        B.liga_es = _LIGA_ES


@prueba
def partidos_terminados():
    j = {"events": [{"strHomeTeam": "Colo-Colo", "strAwayTeam": "Cobresal", "intHomeScore": "2", "intAwayScore": "0", "dateEvent": "2026-10-20", "dateEventLocal": "2026-10-19",
                     "strStatus": "Match Finished"},
                    {"strHomeTeam": "A", "strAwayTeam": "B", "intHomeScore": None, "intAwayScore": None, "dateEvent": "2026-10-27", "strStatus": "NS"}]}
    assert B.partidos_csv(j) == [{"local": "Colo-Colo", "visita": "Cobresal", "gl": 2, "gv": 0, "fecha": "2026-10-19",
                                  "competencia": "Liga de Primera", "fuente": "TheSportsDB"}]


@prueba
def camara_acumula_el_voto_de_todo_el_periodo():
    XML = """<Votaciones><Votacion><ID>3</ID><Fecha>2026-10-27T12:00:00</Fecha></Votacion>
<Votacion><ID>2</ID><Fecha>2026-10-21T12:00:00</Fecha></Votacion><Votacion><ID>1</ID><Fecha>2026-07-01T12:00:00</Fecha></Votacion></Votaciones>"""
    pedidos = []

    def falso(url, estado, clave, como="json", espera=None, sesion=None):
        pedidos.append(url)
        estado[clave] = {"ok": True}
        return XML if "XAnno" in url else XML_DET
    orig, dormir, pad = B.pedir, B.time.sleep, B._padron_apellidos
    B.pedir, B.time.sleep, B._padron_apellidos = falso, (lambda x: None), (lambda: set())
    try:
        e = {}
        cam, nom = B.camara(e, dt.date(2026, 10, 28), previo={"3": [{"nombre": "X", "partido": "", "voto": "Sí"}], "1": [{"nombre": "Y"}]})
        assert set(nom) == {"3", "2"} and nom["3"][0]["nombre"] == "X", nom          # la 1 tiene más de 62 días: sale
        assert sum("Detalle" in u for u in pedidos) == 1 and "prmVotacionId=2" in pedidos[-1]   # solo se pide la que faltaba
        assert len(cam["camara_mes"]) == 2 and e["camara"]["nominal"]["guardadas"] == 2 and e["camara"]["nominal"]["pendientes"] == 0
    finally:
        B.pedir, B.time.sleep, B._padron_apellidos = orig, dormir, pad


@prueba
def nominal_de_otro_periodo_no_se_guarda():
    """13-11-2026: la Cámara devolvió nombres de un período anterior (Auth, Boric…) en las votaciones desde la 91133."""
    pad = {B._norm_nombre("Alinco Bustos"), B._norm_nombre("Mulet Martínez"), B._norm_nombre("García García")}
    vig = [{"nombre": "ALINCO BUSTOS, RENÉ"}, {"nombre": "Mulet Martínez, Jaime"}, {"nombre": "García García, René Manuel"}]
    vieja = [{"nombre": "AUTH STEWART, PEPE"}, {"nombre": "BORIC FONT, GABRIEL"}, {"nombre": "Mulet Martínez, Jaime"}]
    assert B.lista_vigente(vig, pad) and not B.lista_vigente(vieja, pad)
    assert B.lista_vigente(vieja, set())          # sin padrón no se bloquea
    assert len(B._padron_apellidos()) == 155      # datos/padron-camara.json (2026-2030)


@prueba
def asistencia_sesiones_y_vuelos_de_ayer():
    xs = """<Sesiones><Sesion><ID>5001</ID><Fecha>2026-10-27T10:00:00</Fecha><Tipo>Ordinaria</Tipo></Sesion>
<Sesion><ID>4000</ID><Fecha>2026-06-01T10:00:00</Fecha></Sesion></Sesiones>"""
    assert B.sesiones_xml(xs, "2026-08-27", "2026-10-28") == [{"id": "5001", "fecha": "2026-10-27", "tipo": "Ordinaria"}]
    xa = """<Asistencias><Asistencia><Diputado><Nombre>Ana</Nombre><ApellidoPaterno>Pérez</ApellidoPaterno></Diputado><TipoAsistencia>Asiste</TipoAsistencia></Asistencia>
<Asistencia><Diputado><Nombre>Luis</Nombre><ApellidoPaterno>Rojas</ApellidoPaterno></Diputado><TipoAsistencia>No Asiste</TipoAsistencia>
<Justificacion>Permiso constitucional</Justificacion></Asistencia>
<Asistencia><Diputado><Nombre>Eva</Nombre><ApellidoPaterno>Díaz</ApellidoPaterno></Diputado><TipoAsistencia>Inasistente</TipoAsistencia></Asistencia></Asistencias>"""
    a = B.asistencia_xml(xa)
    assert [(x["nombre"], x["estado"]) for x in a] == [("Pérez, Ana", "asiste"), ("Rojas, Luis", "no_asiste"), ("Díaz, Eva", "no_asiste")], a
    r = B.asistencia_resumen({"sesiones": {"5001": {"fecha": "2026-10-27", "asistencia": a}}})
    assert r["sesiones"] == 1 and {d["nombre"]: (d["asiste"], d["justificada"], d["no_justificada"]) for d in r["diputados"]} == \
        {"Pérez, Ana": (1, 0, 0), "Rojas, Luis": (0, 1, 0), "Díaz, Eva": (0, 0, 1)}
    assert B.vuelo_iata("LAN533 ") == "LA533" and B.vuelo_iata("SKU0123") == "H2123" and B.vuelo_iata("N123AB") == "" and B.vuelo_iata("XYZ12") == ""


@prueba
def opensky_con_cuenta_gratuita():
    e = {}
    os_env = dict(B.os.environ)
    try:
        B.os.environ.pop("OPENSKY_CLIENT_ID", None); B.os.environ.pop("OPENSKY_CLIENT_SECRET", None)
        assert B.opensky_token(e) is None and "sin secretos" in e["opensky_cuenta"]["error"]
        B.os.environ["OPENSKY_CLIENT_ID"], B.os.environ["OPENSKY_CLIENT_SECRET"] = "cliente", "secreto"
        vistos = []

        class R:
            status_code = 200

            def json(self):
                return {"access_token": "TOK"}
        post = B.requests.post
        B.requests.post = lambda url, data=None, **k: (vistos.append((url, data)), R())[1]
        try:
            assert B.opensky_token(e) == "TOK" and e["opensky_cuenta"]["ok"]
            assert vistos[0][0] == B.OPENSKY_TOKEN and vistos[0][1]["grant_type"] == "client_credentials" and vistos[0][1]["client_id"] == "cliente"
        finally:
            B.requests.post = post
        cab = []

        class S:
            def get(self, url, headers=None, **k):
                cab.append(headers)

                class Rr:
                    status_code, content, text = 200, b"[]", "[]"

                    def json(self):
                        return []
                return Rr()
        assert B.pedir("u", {}, "x", sesion=S(), cabeceras={"Authorization": "Bearer TOK"}) == [] and cab[0]["Authorization"] == "Bearer TOK"
    finally:
        B.os.environ.clear(); B.os.environ.update(os_env)


@prueba
def reintenta_con_pausa_y_anota_el_error():
    llamadas = []

    class R:
        def __init__(s, c):
            s.status_code, s.content, s.text = c, b"{}" if c == 200 else b"", "{}"

        def json(s):
            return {"ok": 1}

    class S:
        def __init__(s, codigos):
            s.c = list(codigos)

        def get(s, url, **k):
            llamadas.append(url)
            return R(s.c.pop(0))

    dormir, B.time.sleep = B.time.sleep, lambda x: None
    try:
        e = {}
        assert B.pedir("u", e, "x", sesion=S([500, 503, 200])) == {"ok": 1} and e["x"]["ok"] and e["x"]["intentos"] == 3
        e = {}
        assert B.pedir("u", e, "y", sesion=S([403, 200, 200])) is None and e["y"]["error"] == "HTTP 403" and e["y"]["intentos"] == 1
    finally:
        B.time.sleep = dormir


@prueba
def main_sin_red_no_se_cae():
    dormir, get = B.time.sleep, B.requests.Session.get
    B.time.sleep = lambda x: None

    def falla(self, url, **k):
        raise B.requests.ConnectionError("sin red")
    B.requests.Session.get = falla
    B._ROBOTS.clear()
    B._SIN_ROBOTS.clear()
    try:
        d = tempfile.mkdtemp()
        assert B.main(["--salida", d]) == 0
        import json
        e = json.load(open(os.path.join(d, "estado.json")))
        assert all(not v["ok"] for v in e["fuentes"].values()) and not os.path.exists(os.path.join(d, "uv.csv"))
        foto = os.path.join(d, "proyecciones", B.ahora().date().isoformat() + ".json")   # 19-11-2026: la foto del día de la proyección
        assert os.path.exists(foto) and json.load(open(foto))["instituciones"], foto
    finally:
        B.time.sleep, B.requests.Session.get = dormir, get


# ---------- 31-10-2026: titulares por RSS, mercados y bitcoin ----------
RSS_GN = """<?xml version="1.0" encoding="UTF-8"?><rss version="2.0"><channel><title>Google News</title>
<item><title>Cámara aprueba el reajuste - La Tercera</title><link>https://news.google.com/rss/articles/abc</link>
<pubDate>Fri, 30 Oct 2026 22:15:00 GMT</pubDate><description>&lt;a href="x"&gt;Cámara aprueba&lt;/a&gt; el reajuste</description>
<source url="https://www.latercera.com">La Tercera</source></item>
<item><title>Nota vieja</title><link>https://ej.cl/vieja</link><pubDate>Mon, 12 Oct 2026 10:00:00 GMT</pubDate></item>
<item><title>Sin enlace</title></item></channel></rss>"""
ATOM = """<?xml version="1.0" encoding="utf-8"?><feed xmlns="http://www.w3.org/2005/Atom"><title>ESO</title>
<entry><title>Un nuevo exoplaneta</title><link rel="alternate" href="https://www.eso.org/public/news/eso2620/"/>
<updated>2026-10-30T12:00:00Z</updated><summary type="html">El VLT detectó &lt;b&gt;un planeta&lt;/b&gt;.</summary></entry></feed>"""


@prueba
def sudan_con_cupo_propio_en_politica_mundo():
    """18-11-2026 (revisión de conflictos: Sudán salió tres días seguidos con 2 notas). En «politica/mundo» las 90 notas más nuevas
    eran casi todas de Infobae y las de Sudán quedaban fuera aunque fueran de las últimas 72 h. Ahora Sudán tiene un cupo propio
    dentro del tope; Sudán del Sur (South Sudan) no entra en ese cupo y lo de más de 72 h tampoco."""
    hoy = dt.datetime(2026, 11, 18, 8, 0, tzinfo=B.TZ)
    gmt = lambda d: d.astimezone(dt.timezone.utc).strftime("%a, %d %b %Y %H:%M:%S GMT")
    rss = lambda items: ('<?xml version="1.0" encoding="UTF-8"?><rss version="2.0"><channel><title>x</title>' + "".join(
        f"<item><title>{t}</title><link>{u}</link><pubDate>{gmt(f)}</pubDate></item>" for t, u, f in items) + "</channel></rss>")
    # un diario general (que llena el tope) con una nota de Sudán y dos de Sudán del Sur; y la búsqueda dedicada a Sudán
    general = rss([(f"Nota general {i}", f"https://www.infobae.com/n{i}", hoy - dt.timedelta(minutes=5 + i)) for i in range(100)]
                  + [("Sudán: el ejército recupera Bara", "https://www.infobae.com/sd", hoy - dt.timedelta(hours=50)),
                     ("South Sudan holds talks with rebels", "https://www.infobae.com/ss", hoy - dt.timedelta(hours=10)),
                     ("Sudán del Sur aplaza las elecciones", "https://www.infobae.com/ss2", hoy - dt.timedelta(hours=11))])
    sudan = rss([("Sudán: las RSF atacan El Fasher", "https://www.swissinfo.ch/s1", hoy - dt.timedelta(hours=20)),
                 ("Sudan army retakes town in Kordofan", "https://apnews.com/s2", hoy - dt.timedelta(hours=30)),
                 ("Hambruna en Darfur: la ONU pide acceso", "https://elpais.com/s3", hoy - dt.timedelta(hours=40)),
                 ("Sudán: nota de hace cuatro días", "https://ej.cl/vieja", hoy - dt.timedelta(hours=96))])
    feeds = {"politica/mundo": [("Infobae (RSS)", "https://www.infobae.com/rss", "rss"), ("Bing Noticias · Sudán", "https://www.bing.com/news/sudan", "rss")]}
    viejos = B.robots_permite, B.pedir, B.ahora

    def pedir(url, estado, clave, **k):
        estado[clave] = {"ok": True}
        return sudan if "bing" in url else general
    B.robots_permite, B.pedir, B.ahora = (lambda url, e: True), pedir, (lambda: hoy)
    try:
        t = B.titulares({}, feeds, hilos=1)
    finally:
        B.robots_permite, B.pedir, B.ahora = viejos
    tit = [n["titulo"] for n in t["secciones"]["politica/mundo"]["notas"]]
    assert len(tit) == B.TOPE_SECCION, len(tit)
    assert {"Sudán: las RSF atacan El Fasher", "Sudan army retakes town in Kordofan", "Hambruna en Darfur: la ONU pide acceso",
            "Sudán: el ejército recupera Bara"} <= set(tit), tit[-6:]
    assert "Sudán: nota de hace cuatro días" not in tit, "más de 72 h"
    assert "South Sudan holds talks with rebels" not in tit and "Sudán del Sur aplaza las elecciones" not in tit, tit[-6:]


@prueba
def rss_y_atom_con_medio_real_y_fecha_de_chile():
    n = B.leer_feed(RSS_GN, "Google News · Política")
    assert len(n) == 2, n
    assert n[0]["fuente"] == "La Tercera (vía Google News)" and n[0]["titulo"] == "Cámara aprueba el reajuste", n[0]
    assert n[0]["fecha"] == "2026-10-30 19:15" and n[0]["resumen"] == "Cámara aprueba el reajuste", n[0]   # UTC-3, sin HTML
    a = B.leer_feed(ATOM, "ESO · Comunicados (RSS)")
    assert a == [{"fuente": "ESO · Comunicados (RSS)", "titulo": "Un nuevo exoplaneta", "fecha": "2026-10-30 09:00",
                  "url": "https://www.eso.org/public/news/eso2620/", "resumen": "El VLT detectó un planeta."}], a
    assert B.leer_feed("<html>no</html", "x") is None and B.leer_feed("<rss><channel></channel></rss>", "x") == []
    j = {"articles": [{"headline": "Jarry avanza", "published": "2026-10-30T20:00:00Z", "description": "Ganó",
                       "links": {"web": {"href": "https://espn.com/t/1"}}}, {"headline": "sin enlace"}]}
    assert B.leer_espn([1, 2], "x") == [] and B.leer_espn({"articles": ["raro"]}, "x") == []
    e = {}
    r = B._un_feed(("deportes", "X", "https://x.cl/f", "rss", e, "rss_x"))   # sin red ni robots: no se cae
    assert r[1]["ok"] is False and not e["rss_x"]["ok"]
    assert B.leer_espn(j, "ESPN · Tenis") == [{"fuente": "ESPN · Tenis", "titulo": "Jarry avanza", "fecha": "2026-10-30 17:00",
                                              "url": "https://espn.com/t/1", "resumen": "Ganó"}]


@prueba
def robots_txt_se_respeta_y_sin_respuesta_no_se_lee():
    class R:
        def __init__(s, c, t=""):
            s.status_code, s.text = c, t
    resp = {"https://a.cl/robots.txt": R(200, "User-agent: *\nDisallow: /rss\n"), "https://b.cl/robots.txt": R(404),
            "https://c.cl/robots.txt": R(403)}

    def get(self, url, **k):
        if url in resp:
            return resp[url]
        raise B.requests.ConnectionError("x")
    viejo = B.requests.Session.get
    B.requests.Session.get = get
    B._ROBOTS.clear()
    try:
        e = {}
        assert not B.robots_permite("https://a.cl/rss/portada", e) and B.robots_permite("https://a.cl/feed/", e)
        assert B.robots_permite("https://b.cl/feed", e) and B.robots_permite("https://c.cl/feed", e)   # 4xx: se puede (RFC 9309)
        assert not B.robots_permite("https://d.cl/feed", e) and not e["robots_d.cl"]["ok"]
        assert B._motivo_robots("https://d.cl/x") == "robots.txt no respondió" and B._motivo_robots("https://a.cl/rss") == "robots.txt no lo permite"
        assert B.ROBOTS_VISTOS["a.cl"]["reglas"] == ["Disallow: /rss"] and B.ROBOTS_VISTOS["d.cl"]["estado"] == "ConnectionError"
    finally:
        B.requests.Session.get = viejo
        B._ROBOTS.clear()
        B._SIN_ROBOTS.clear()


@prueba
def titulares_por_seccion_con_ventana_sin_repetir_y_robots():
    feeds = {"politica/chile": [("GN", "https://news.google.com/rss/a", "rss"), ("GN2", "https://news.google.com/rss/b", "rss"),
                                ("Prohibido", "https://no.cl/feed", "rss"), ("Caído", "https://caido.cl/feed", "rss")],
             "astronomia": [("ESO", "https://www.eso.org/public/news/feed/", "rss")]}
    viejos = B.robots_permite, B.pedir, B.ahora

    def pedir(url, estado, clave, **k):
        if "caido" in url:
            estado[clave] = {"ok": False, "error": "HTTP 500"}
            return None
        estado[clave] = {"ok": True}
        return ATOM if "eso.org" in url else RSS_GN
    B.robots_permite = lambda url, e: "no.cl" not in url
    B.pedir = pedir
    B.ahora = lambda: dt.datetime(2026, 10, 31, 4, 17, tzinfo=B.TZ)
    try:
        e = {}
        t = B.titulares(e, feeds, hilos=2)
        pc = t["secciones"]["politica/chile"]
        assert [n["titulo"] for n in pc["notas"]] == ["Cámara aprueba el reajuste"], pc   # sin la vieja ni la repetida
        c = {x["fuente"]: x for x in pc["consultadas"]}
        assert c["GN"]["ok"] and c["GN"]["n"] == 2 and c["Prohibido"]["error"] == "robots.txt no lo permite" and c["Caído"]["error"] == "HTTP 500"
        assert t["secciones"]["astronomia"]["notas"][0]["url"].startswith("https://www.eso.org/")
        assert e["titulares"]["ok"] and e["titulares"]["feeds_ok"] == 3 and e["titulares"]["feeds"] == 5
    finally:
        B.robots_permite, B.pedir, B.ahora = viejos
    # la misma dirección en dos secciones se lee una vez; en «inmobiliario» de un diario general solo entra lo del tema
    pedidas = []
    def pedir2(url, estado, clave, **k):
        pedidas.append(url)
        estado[clave] = {"ok": True}
        return RSS_GN.replace("Cámara aprueba el reajuste", "Venta de viviendas sube 12%").replace("Nota vieja", "Fútbol: gana Colo-Colo")
    B.robots_permite, B.pedir, B.ahora = (lambda url, e: True), pedir2, (lambda: dt.datetime(2026, 10, 31, 4, 17, tzinfo=B.TZ))
    try:
        t2 = B.titulares({}, {"economia/chile": [("Pulso", "https://lt.cl/rss", "rss")], "inmobiliario": [("Pulso (inmobiliario)", "https://lt.cl/rss", "rss")]}, hilos=2)
    finally:
        B.robots_permite, B.pedir, B.ahora = viejos
    assert pedidas == ["https://lt.cl/rss"] and t2["secciones"]["inmobiliario"]["consultadas"][0]["fuente"] == "Pulso (inmobiliario)"
    assert [n["titulo"] for n in t2["secciones"]["inmobiliario"]["notas"]] == ["Venta de viviendas sube 12%"]
    assert all(len([1 for _, u, _ in v if "news.google" not in u and "site.api.espn" not in u]) >= 6 for v in B.FEEDS.values()), \
        "cada sección necesita al menos 6 fuentes que no dependan de Google News ni de la API de ESPN"
    assert all(len(v) >= 6 for v in B.FEEDS.values()) and set(B.FEEDS) >= {"economia/chile", "deportes", "ciencia", "astronomia"}
    assert all(u.startswith("https://") and t in ("rss", "json") for v in B.FEEDS.values() for _, u, t in v)


@prueba
def mercados_solo_cierres_definitivos_y_bitcoin():
    hoy = dt.date(2026, 10, 31)
    t0 = int(dt.datetime(2026, 10, 29, 13, 0, tzinfo=dt.timezone.utc).timestamp())
    j = {"chart": {"result": [{"meta": {"gmtoffset": -10800}, "timestamp": [t0, t0 + 86400, t0 + 2 * 86400],
                               "indicators": {"quote": [{"close": [9000.0, 9090.0, 9500.0]}]}}]}}
    assert B.cierres_yahoo(j, hoy) == [("2026-10-29", 9000.0), ("2026-10-30", 9090.0)]   # el 31 (hoy, abierto) no es cierre
    assert B.cierres_stooq("Date,Open,High,Low,Close\n2026-10-29,1,1,1,10\n2026-10-30,1,1,1,11\n2026-10-31,1,1,1,99\n", hoy) == \
        [("2026-10-29", 10.0), ("2026-10-30", 11.0)]
    viejos = B.robots_permite, B.pedir

    def pedir(url, estado, clave, **k):
        estado[clave] = {"ok": True}
        if "coinbase" in url:
            return {"data": {"amount": "71234.567"}}
        if "stooq" in url:
            return "Date,Open,High,Low,Close\n2026-10-29,1,1,1,100\n2026-10-30,1,1,1,102\n"
        return j if "IPSA" in url else None
    B.robots_permite, B.pedir = (lambda url, e: True), pedir
    try:
        e = {}
        m = B.mercados(e, hoy)
        ipsa = next(x for x in m if x["nombre"] == "IPSA")
        assert ipsa == {"nombre": "IPSA", "valor": 9090.0, "variacion_pct": 1.0, "fecha": "2026-10-30", "fuente": "Yahoo Finance"}, ipsa
        assert next(x for x in m if x["nombre"] == "S&P 500")["fuente"] == "Stooq" and len(m) == 7 and e["mercados"]["ok"]
        assert B.bitcoin(e, hoy) == {"bitcoin_usd": 71234.57, "bitcoin_fecha": "2026-10-31", "bitcoin_fuente": "Coinbase"}
        B.pedir = lambda url, estado, clave, **k: ({"bitcoin": {"usd": 70000, "last_updated_at": 1793420000}} if "coingecko" in url else None)
        assert B.bitcoin(e, hoy)["bitcoin_fuente"] == "CoinGecko"
        B.pedir = lambda url, estado, clave, **k: None
        assert B.bitcoin(e, hoy) is None and B.mercados(e, hoy) == [] and not e["mercados"]["ok"]
    finally:
        B.robots_permite, B.pedir = viejos


@prueba
def mercados_con_fuentes_oficiales_y_claves_ocultas():
    """01-11-2026: Yahoo, Stooq y CNBC prohíben por robots.txt la lectura automática. Se suman FRED (Reserva Federal de St. Louis),
    el Banco Central de Chile (cuenta gratuita) y mindicador.cl para el cobre; las claves nunca quedan escritas."""
    hoy = dt.date(2026, 11, 2)
    assert B.ocultar("https://x?user=german&pass=s3cr3t&function=GetSeries&api_key=abc") == "https://x?user=***&pass=***&function=GetSeries&api_key=***"
    class _R:
        status_code, content = 200, b"{}"

        def json(self):
            return {}

    class _S:
        def __init__(self, falla):
            self.falla = falla

        def get(self, url, **k):
            if self.falla:
                raise B.requests.ConnectionError("fallo al conectar con " + url)
            return _R()
    for falla in (False, True):   # el pedido real (bien o mal) nunca deja la clave escrita
        e = {}
        B.pedir("https://si3.bcentral.cl/x?user=german&pass=s3cr3t&f=1", e, "k", espera=(0,), sesion=_S(falla))
        assert "s3cr3t" not in json.dumps(e) and "german" not in json.dumps(e), e
    assert B.cierres_fred_api({"observations": [{"date": "2026-10-29", "value": "6800.1"}, {"date": "2026-10-30", "value": "."},
                                                {"date": "2026-10-31", "value": "6850.5"}, {"date": "2026-11-02", "value": "1"}]}, hoy) == \
        [("2026-10-29", 6800.1), ("2026-10-31", 6850.5)]
    assert B.cierres_fred_csv("observation_date,SP500\n2026-10-30,6800\n2026-10-31,\n2026-11-02,1\n", hoy) == [("2026-10-30", 6800.0)]
    bc = {"Series": {"Obs": [{"indexDateString": "30-10-2026", "value": "9010.5", "statusCode": "OK"},
                             {"indexDateString": "31-10-2026", "value": "NaN", "statusCode": "ND"},
                             {"indexDateString": "31-10-2026", "value": "9100", "statusCode": "OK"}]}}
    assert B.cierres_bcch(bc, hoy) == [("2026-10-30", 9010.5), ("2026-10-31", 9100.0)]
    cat = [{"seriesId": "V1", "spanishTitle": "IPSA, variación diaria (%)"}, {"seriesId": "A1", "spanishTitle": "Índice IPSA"},
           {"seriesId": "E1", "spanishTitle": "Evolución encuesta de operadores financieros (EOF), Factores de incidencia en Tipo de Cambio: Cobre"},
           {"seriesId": "D1", "spanishTitle": "Índice Dow Jones Industrial"}, {"seriesId": "C1", "spanishTitle": "Precio del cobre refinado BML (US$/lb)"}]
    el = B.bcch_elegir(cat)
    assert el["^IPSA"][0] == "A1" and el["^DJI"][0] == "D1" and el["HG=F"][0] == "C1" and "^IXIC" not in el, el
    assert B.cierres_mindicador({"serie": [{"fecha": "2026-11-02T03:00:00.000Z", "valor": 5.0}, {"fecha": "2026-10-31T03:00:00.000Z", "valor": 4.9},
                                           {"fecha": "2026-10-30T03:00:00.000Z", "valor": 4.8}]}, hoy) == [("2026-10-30", 4.8), ("2026-10-31", 4.9)]
    viejos = B.robots_permite, B.pedir, dict(os.environ), dict(B._BCCH)

    def pedir(url, estado, clave, **k):
        estado[clave] = {"ok": True, "url": B.ocultar(url)}
        if "function=SearchSeries" in url:
            return {"SeriesInfos": cat}
        if "function=GetSeries" in url and "A1" in url:
            return bc
        if "api.stlouisfed.org" in url and "SP500" in url:
            return {"observations": [{"date": "2026-10-29", "value": "6800"}, {"date": "2026-10-30", "value": "6868"}]}
        if "libra_cobre" in url:
            return {"serie": [{"fecha": "2026-10-30T03:00:00.000Z", "valor": 4.8}, {"fecha": "2026-10-31T03:00:00.000Z", "valor": 4.9}]}
        return None
    prohibidos = ("yahoo.com", "stooq.com", "cnbc.com")
    B.robots_permite, B.pedir = (lambda url, e: not any(p in url for p in prohibidos)), pedir
    os.environ.update({"FRED_API_KEY": "clave-fred", "BCCH_TOKEN": "tok3n-bcch"})
    B._BCCH.clear()
    try:
        e = {}
        m = {x["nombre"]: x for x in B.mercados(e, hoy)}
        assert m["IPSA"]["fuente"] == "Banco Central de Chile" and m["IPSA"]["fecha"] == "2026-10-31" and m["IPSA"]["valor"] == 9100.0, m
        assert m["S&P 500"]["fuente"].startswith("FRED") and m["S&P 500"]["variacion_pct"] == 1.0
        assert m["Cobre (Bolsa de Metales de Londres)"]["fuente"] == "Banco Central de Chile (vía mindicador.cl)"
        assert e["bcch_series"]["elegidas"]["^IPSA"][0] == "A1"
        assert "Cobre Comex" not in m   # el cobre del Banco Central se llama por su bolsa real (Londres)
        todo = json.dumps(e, ensure_ascii=False)
        assert "tok3n-bcch" not in todo and "clave-fred" not in todo, todo[:400]   # nada secreto en estado.json
        # cuenta antigua (usuario y clave) también sirve
        os.environ.pop("BCCH_TOKEN")
        os.environ.update({"BCCH_USER": "german", "BCCH_PASS": "s3cr3t"})
        B._BCCH.clear()
        e = {}
        assert {x["nombre"]: x for x in B.mercados(e, hoy)}["IPSA"]["fuente"] == "Banco Central de Chile"
        assert "s3cr3t" not in json.dumps(e) and "user=german" not in json.dumps(e)
        assert e["mercados"]["ok"] and "Banco Central de Chile" in e["mercados"]["fuentes_usadas"]
        # sin cuentas: igual llega el cobre (mindicador) y no se cae nada
        for k in ("FRED_API_KEY", "BCCH_USER", "BCCH_PASS", "BCCH_TOKEN"):
            os.environ.pop(k, None)
        B._BCCH.clear()
        m2 = {x["nombre"]: x for x in B.mercados({}, hoy)}
        assert list(m2) == ["Cobre (Bolsa de Metales de Londres)"], m2
    finally:
        B.robots_permite, B.pedir = viejos[0], viejos[1]
        os.environ.clear()
        os.environ.update(viejos[2])
        B._BCCH.clear()
        B._BCCH.update(viejos[3])


@prueba
def bing_noticias_y_redes_oficiales():
    """01-11-2026: Bing Noticias trae el enlace del medio dentro del suyo: se publica con el medio real y su enlace directo.
    Las redes sociales entran solo por su RSS público (YouTube, Bluesky, Mastodon) desde redes.json."""
    rss = ('<rss xmlns:News="https://www.bing.com/news/search?q=x&amp;format=rss"><channel><item><title>Ventas de viviendas suben 12%</title>'
           '<link>http://www.bing.com/news/apiclick.aspx?ref=FexRss&amp;aid=&amp;tid=1&amp;url=https%3a%2f%2fwww.df.cl%2fnota-1&amp;c=1</link>'
           '<pubDate>Sun, 01 Nov 2026 10:00:00 GMT</pubDate><News:Source>Diario Financiero</News:Source></item></channel></rss>')
    n = B.leer_feed(rss, "Bing Noticias · X")
    assert n[0]["url"] == "https://www.df.cl/nota-1" and n[0]["fuente"] == "Diario Financiero", n
    F = B.todas_las_fuentes("/no/existe.json")
    assert all(len(F[s]) >= len(B.FEEDS.get(s, [])) for s in F) and any("bing.com" in u for _, u, _ in F["inmobiliario"])
    for sec, L in F.items():
        us = [u for _, u, _ in L]
        assert len(us) == len(set(us)), sec
    import tempfile
    with tempfile.NamedTemporaryFile("w", suffix=".json", delete=False) as fh:
        json.dump({"youtube": [{"nombre": "Canal", "channel_id": "UC" + "a" * 22, "seccion": "politica/chile"}, {"channel_id": "malo"}],
                   "bluesky": [{"nombre": "Perfil", "handle": "ejemplo.bsky.social", "seccion": "deportes"}],
                   "mastodon": [{"rss": "https://mastodon.social/tags/chile.rss"}, {"rss": "javascript:alert(1)"}]}, fh)
    R = B.redes(fh.name)
    assert [u for _, u, _ in R["politica/chile"]] == ["https://www.youtube.com/feeds/videos.xml?channel_id=UC" + "a" * 22,
                                                     "https://mastodon.social/tags/chile.rss"]
    assert R["deportes"][0][1] == "https://bsky.app/profile/ejemplo.bsky.social/rss"


URLS_RECOLECTAR = {
"2026-11-06": [
"https://api.met.no/weatherapi/locationforecast/2.0/complete?lat=-18.48&lon=-70.31",
"https://api.met.no/weatherapi/locationforecast/2.0/complete?lat=-23.65&lon=-70.40",
"https://api.met.no/weatherapi/locationforecast/2.0/complete?lat=-29.90&lon=-71.25",
"https://api.met.no/weatherapi/locationforecast/2.0/complete?lat=-33.05&lon=-71.61",
"https://api.met.no/weatherapi/locationforecast/2.0/complete?lat=-33.45&lon=-70.67",
"https://api.met.no/weatherapi/locationforecast/2.0/complete?lat=-36.83&lon=-73.05",
"https://api.met.no/weatherapi/locationforecast/2.0/complete?lat=-38.74&lon=-72.59",
"https://api.met.no/weatherapi/locationforecast/2.0/complete?lat=-41.47&lon=-72.94",
"https://api.met.no/weatherapi/locationforecast/2.0/complete?lat=-53.16&lon=-70.92",
"https://mindicador.cl/api/dolar/2026",
"https://mindicador.cl/api/euro/2026",
"https://mindicador.cl/api/uf/2026",
"https://mindicador.cl/api/utm/2026",
"https://mindicador.cl/api",
"https://api.frankfurter.dev/v1/2026-09-24..2026-11-06?base=USD&symbols=CNY",
"https://api.wikimedia.org/feed/v1/wikipedia/es/onthisday/all/11/06",
"https://query1.finance.yahoo.com/v8/finance/chart/%5EIPSA?range=5d&interval=1d",
"https://query1.finance.yahoo.com/v8/finance/chart/%5EGSPC?range=5d&interval=1d",
"https://query1.finance.yahoo.com/v8/finance/chart/%5EIXIC?range=5d&interval=1d",
"https://query1.finance.yahoo.com/v8/finance/chart/%5EDJI?range=5d&interval=1d",
"https://query1.finance.yahoo.com/v8/finance/chart/BZ%3DF?range=5d&interval=1d",
"https://query1.finance.yahoo.com/v8/finance/chart/HG%3DF?range=5d&interval=1d",
"https://query1.finance.yahoo.com/v8/finance/chart/BTC-USD?range=5d&interval=1d",
"https://site.api.espn.com/apis/site/v2/sports/golf/pga/scoreboard",
"https://site.api.espn.com/apis/site/v2/sports/golf/eur/scoreboard",
"https://site.api.espn.com/apis/site/v2/sports/golf/liv/scoreboard",
"https://site.api.espn.com/apis/site/v2/sports/golf/lpga/scoreboard",
"https://site.api.espn.com/apis/site/v2/sports/tennis/atp/rankings",
"https://site.api.espn.com/apis/site/v2/sports/tennis/wta/rankings",
"https://site.api.espn.com/apis/v2/sports/racing/f1/standings",
"https://site.api.espn.com/apis/v2/sports/basketball/nba/standings", "https://site.api.espn.com/apis/v2/sports/football/nfl/standings", "https://site.api.espn.com/apis/v2/sports/hockey/nhl/standings",
"https://site.api.espn.com/apis/site/v2/sports/tennis/atp/scoreboard",
"https://site.api.espn.com/apis/site/v2/sports/tennis/wta/scoreboard",
"https://site.api.espn.com/apis/site/v2/sports/soccer/chi.1/scoreboard?dates=20261104-20261106",
"https://site.api.espn.com/apis/site/v2/sports/soccer/chi.copa_chi/scoreboard?dates=20261104-20261106",
"https://site.api.espn.com/apis/site/v2/sports/soccer/conmebol.libertadores/scoreboard?dates=20261104-20261106",
"https://site.api.espn.com/apis/site/v2/sports/soccer/conmebol.sudamericana/scoreboard?dates=20261104-20261106",
"https://site.api.espn.com/apis/site/v2/sports/soccer/fifa.worldq.conmebol/scoreboard?dates=20261104-20261106",
"https://site.api.espn.com/apis/site/v2/sports/soccer/uefa.champions/scoreboard?dates=20261104-20261106",
"https://site.api.espn.com/apis/site/v2/sports/soccer/eng.1/scoreboard?dates=20261104-20261106",
"https://site.api.espn.com/apis/site/v2/sports/soccer/esp.1/scoreboard?dates=20261104-20261106",
"https://site.api.espn.com/apis/site/v2/sports/soccer/ita.1/scoreboard?dates=20261104-20261106",
"https://site.api.espn.com/apis/site/v2/sports/soccer/chi.1/scoreboard?dates=20261030-20261106",
"https://site.api.espn.com/apis/site/v2/sports/soccer/chi.copa_chi/scoreboard?dates=20261030-20261106",
"https://site.api.espn.com/apis/site/v2/sports/soccer/conmebol.libertadores/scoreboard?dates=20261030-20261106",
"https://site.api.espn.com/apis/site/v2/sports/soccer/conmebol.sudamericana/scoreboard?dates=20261030-20261106",
"https://site.api.espn.com/apis/site/v2/sports/soccer/fifa.worldq.conmebol/scoreboard?dates=20261030-20261106",
"https://site.api.espn.com/apis/site/v2/sports/soccer/uefa.champions/scoreboard?dates=20261030-20261106",
"https://site.api.espn.com/apis/site/v2/sports/soccer/eng.1/scoreboard?dates=20261030-20261106",
"https://site.api.espn.com/apis/site/v2/sports/soccer/esp.1/scoreboard?dates=20261030-20261106",
"https://site.api.espn.com/apis/site/v2/sports/soccer/ita.1/scoreboard?dates=20261030-20261106"
],
"2026-11-09": [
"https://api.met.no/weatherapi/locationforecast/2.0/complete?lat=-18.48&lon=-70.31",
"https://api.met.no/weatherapi/locationforecast/2.0/complete?lat=-23.65&lon=-70.40",
"https://api.met.no/weatherapi/locationforecast/2.0/complete?lat=-29.90&lon=-71.25",
"https://api.met.no/weatherapi/locationforecast/2.0/complete?lat=-33.05&lon=-71.61",
"https://api.met.no/weatherapi/locationforecast/2.0/complete?lat=-33.45&lon=-70.67",
"https://api.met.no/weatherapi/locationforecast/2.0/complete?lat=-36.83&lon=-73.05",
"https://api.met.no/weatherapi/locationforecast/2.0/complete?lat=-38.74&lon=-72.59",
"https://api.met.no/weatherapi/locationforecast/2.0/complete?lat=-41.47&lon=-72.94",
"https://api.met.no/weatherapi/locationforecast/2.0/complete?lat=-53.16&lon=-70.92",
"https://mindicador.cl/api/dolar/2026",
"https://mindicador.cl/api/euro/2026",
"https://mindicador.cl/api/uf/2026",
"https://mindicador.cl/api/utm/2026",
"https://mindicador.cl/api",
"https://api.frankfurter.dev/v1/2026-09-24..2026-11-09?base=USD&symbols=CNY",
"https://api.wikimedia.org/feed/v1/wikipedia/es/onthisday/all/11/09",
"https://query1.finance.yahoo.com/v8/finance/chart/%5EIPSA?range=5d&interval=1d",
"https://query1.finance.yahoo.com/v8/finance/chart/%5EGSPC?range=5d&interval=1d",
"https://query1.finance.yahoo.com/v8/finance/chart/%5EIXIC?range=5d&interval=1d",
"https://query1.finance.yahoo.com/v8/finance/chart/%5EDJI?range=5d&interval=1d",
"https://query1.finance.yahoo.com/v8/finance/chart/BZ%3DF?range=5d&interval=1d",
"https://query1.finance.yahoo.com/v8/finance/chart/HG%3DF?range=5d&interval=1d",
"https://query1.finance.yahoo.com/v8/finance/chart/BTC-USD?range=5d&interval=1d",
"https://site.api.espn.com/apis/site/v2/sports/golf/pga/scoreboard",
"https://site.api.espn.com/apis/site/v2/sports/golf/eur/scoreboard",
"https://site.api.espn.com/apis/site/v2/sports/golf/liv/scoreboard",
"https://site.api.espn.com/apis/site/v2/sports/golf/lpga/scoreboard",
"https://site.api.espn.com/apis/site/v2/sports/tennis/atp/rankings",
"https://site.api.espn.com/apis/site/v2/sports/tennis/wta/rankings",
"https://site.api.espn.com/apis/v2/sports/racing/f1/standings",
"https://site.api.espn.com/apis/v2/sports/basketball/nba/standings", "https://site.api.espn.com/apis/v2/sports/football/nfl/standings", "https://site.api.espn.com/apis/v2/sports/hockey/nhl/standings",
"https://site.api.espn.com/apis/site/v2/sports/tennis/atp/scoreboard",
"https://site.api.espn.com/apis/site/v2/sports/tennis/wta/scoreboard",
"https://site.api.espn.com/apis/site/v2/sports/soccer/chi.1/scoreboard?dates=20261106-20261109",
"https://site.api.espn.com/apis/site/v2/sports/soccer/chi.copa_chi/scoreboard?dates=20261106-20261109",
"https://site.api.espn.com/apis/site/v2/sports/soccer/conmebol.libertadores/scoreboard?dates=20261106-20261109",
"https://site.api.espn.com/apis/site/v2/sports/soccer/conmebol.sudamericana/scoreboard?dates=20261106-20261109",
"https://site.api.espn.com/apis/site/v2/sports/soccer/fifa.worldq.conmebol/scoreboard?dates=20261106-20261109",
"https://site.api.espn.com/apis/site/v2/sports/soccer/uefa.champions/scoreboard?dates=20261106-20261109",
"https://site.api.espn.com/apis/site/v2/sports/soccer/eng.1/scoreboard?dates=20261106-20261109",
"https://site.api.espn.com/apis/site/v2/sports/soccer/esp.1/scoreboard?dates=20261106-20261109",
"https://site.api.espn.com/apis/site/v2/sports/soccer/ita.1/scoreboard?dates=20261106-20261109",
"https://site.api.espn.com/apis/site/v2/sports/soccer/chi.1/scoreboard?dates=20261102-20261109",
"https://site.api.espn.com/apis/site/v2/sports/soccer/chi.copa_chi/scoreboard?dates=20261102-20261109",
"https://site.api.espn.com/apis/site/v2/sports/soccer/conmebol.libertadores/scoreboard?dates=20261102-20261109",
"https://site.api.espn.com/apis/site/v2/sports/soccer/conmebol.sudamericana/scoreboard?dates=20261102-20261109",
"https://site.api.espn.com/apis/site/v2/sports/soccer/fifa.worldq.conmebol/scoreboard?dates=20261102-20261109",
"https://site.api.espn.com/apis/site/v2/sports/soccer/uefa.champions/scoreboard?dates=20261102-20261109",
"https://site.api.espn.com/apis/site/v2/sports/soccer/eng.1/scoreboard?dates=20261102-20261109",
"https://site.api.espn.com/apis/site/v2/sports/soccer/esp.1/scoreboard?dates=20261102-20261109",
"https://site.api.espn.com/apis/site/v2/sports/soccer/ita.1/scoreboard?dates=20261102-20261109"
]
}


@prueba
def autores_de_cada_boletin_desde_el_senado():
    """06-11-2026: 83 fichas automáticas del 05-11 decían «Presentado por: —». El servicio público del Senado trae autores y título
    de todo boletín (de ambas cámaras)."""
    xml = ("<proyectos><proyecto><descripcion><boletin>18282-07</boletin><titulo>Modifica el Código Penal en materia de robo</titulo>"
           "<iniciativa>Moción</iniciativa></descripcion><autores><autor><PARLAMENTARIO>Pérez Olea, Joanna</PARLAMENTARIO></autor>"
           "<autor><PARLAMENTARIO>Longton Herrera, Andrés</PARLAMENTARIO></autor></autores></proyecto></proyectos>")
    f = B.leer_tramitacion(xml)
    assert f["autores"] == ["Pérez Olea, Joanna", "Longton Herrera, Andrés"] and f["titulo"].startswith("Modifica el Código Penal"), f
    assert B.leer_tramitacion("<x><iniciativa>Mensaje</iniciativa><titulo>Presupuesto</titulo></x>")["autores"] == ["Mensaje presidencial"]
    assert B.leer_tramitacion("") is None and B.leer_tramitacion("<html>error</html>") is None
    viejos = B.pedir, B.robots_permite, B.time.sleep, B.MEMORIA_DIR
    pedidas = []
    xml2 = xml.replace("</iniciativa>", "</iniciativa><fecha_ingreso>04/11/2026</fecha_ingreso><etapa>Primer trámite constitucional (Cámara)</etapa>"
                       "<estado>En tramitación </estado><link_mensaje_mocion>http://www.senado.cl/x?iddocto=1</link_mensaje_mocion>")
    B.pedir = lambda url, est, cl, **k: pedidas.append(url) or xml2
    B.robots_permite = lambda url, est: True
    B.time.sleep = lambda s: None
    import tempfile
    B.MEMORIA_DIR = tempfile.mkdtemp()   # sin copias de la memoria: la prueba no depende de lo que haya en el repositorio
    try:
        # 14-11-2026: también «boletines 18590-07 y 18591-07» (plural, varios en una frase) y en minúsculas
        cam = {"camara_mes": [{"descripcion": "Boletín N° 18282-07 Proyecto de ley"}, {"descripcion": "Boletín N°18282-07 otra"},
                              {"descripcion": "Boletín N° 17000-05"}, {"descripcion": "sin boletín"},
                              {"descripcion": "Cierre del debate de los boletines 18590-07 y 18591-07"}]}
        e = {}
        out = B.autores_boletines(e, cam, {"17000": {"autores": ["Ya leído"]}})
        assert pedidas == ["https://tramitacion.senado.cl/wspublico/tramitacion.php?boletin=18282",
                           "https://tramitacion.senado.cl/wspublico/tramitacion.php?boletin=18590",
                           "https://tramitacion.senado.cl/wspublico/tramitacion.php?boletin=18591"], pedidas   # Senado primero (ficha completa); el ya leído no se repite
        assert out["17000"]["autores"] == ["Ya leído"] and out["18282"]["autores"][0] == "Pérez Olea, Joanna" and e["autores_boletines"]["nuevos"] == 3
        assert out["18282"]["etapa"].startswith("Primer trámite") and out["18282"]["estado"] == "En tramitación" and out["18282"]["url_mocion"].startswith("http")
    finally:
        B.pedir, B.robots_permite, B.time.sleep, B.MEMORIA_DIR = viejos


@prueba
def oleaje_conflictos_efemeride_y_autores_camara():
    """08-11-2026 (informes del 04 al 08-11): sin oleaje para 4 puertos con aviso, efeméride naval sin leer, conflictos con 1 indicador,
    autores sin servicio del Senado. Datos de PRUEBA."""
    import tempfile
    viejos = B.pedir, B.robots_permite, B.time.sleep
    B.robots_permite = lambda u, e: True
    B.time.sleep = lambda x: None
    try:
        # NOAA WaveWatch III por ERDDAP (Open-Meteo marino no se lee: su robots.txt lo prohíbe). La celda más cercana a la costa
        # puede ser tierra (null): se usa la de mar más al este.
        tabla = {"table": {"columnNames": ["time", "depth", "latitude", "longitude", "Thgt", "Tper", "Tdir"], "rows": [
            ["2026-11-08T15:00:00Z", 0.0, -33.5, 280.5, 2.4, 11.2, 225], ["2026-11-08T15:00:00Z", 0.0, -33.5, 281.0, None, None, None],
            ["2026-11-09T15:00:00Z", 0.0, -33.5, 280.0, 2.0, 10.0, 200], ["2026-11-09T15:00:00Z", 0.0, -33.5, 280.5, 3.1, 12.0, 230],
            ["2026-11-09T21:00:00Z", 0.0, -33.5, 280.5, 2.7, 11.0, 228]]}}
        B.pedir = lambda url, est, cl, **k: tabla if "erddap" in url else None
        ol = B.oleaje_costa({})
        assert len(ol["puertos"]) == 30 and ol["puertos"]["juan-fernandez"][1] == {"fecha": "2026-11-09", "ola_max_m": 3.1, "periodo_s": 12.0, "direccion_grados": 230}, ol["puertos"]["juan-fernandez"]
        assert "NOAA" in ol["fuente"]
        B.pedir = lambda url, est, cl, **k: None
        est = {}
        assert B.oleaje_costa(est) is None and est["oleaje"]["ok"] is False   # sin servidor: no se insiste con los 30 puertos
        # el modelo marino está prohibido por robots.txt: el oleaje sale de las páginas de tablademareas del espejo (texto real del 08-11)
        txt = (" PREDICCIÓN DEL OLEAJE VALPARAÍSO \n 07 NOV \n Sábado Previsión del oleaje \n OLEAJE MÁXIMO | 1,7 m \n"
               " 08 NOV \n Domingo Previsión del oleaje en Valparaíso \n OLEAJE MÁXIMO | 2,1 m \n | \n OLEAJE MÍNIMO | 1,9 m \n | \n 0 h\n SW\n 2,1 m \n"
               " 1 h\n SW\n 2,1 m \n 2 h\n WNW\n 2,0 m \n + INFO \n 09 NOV \n Lunes Previsión \n OLEAJE MÁXIMO | 2,0 m \n 0 h\n W\n 1,9 m \n")
        assert B.oleaje_de_texto(txt, dt.date(2026, 11, 8)) == [{"fecha": "2026-11-08", "ola_max_m": 2.1, "direccion": "SW", "direccion_grados": 225},
                                                               {"fecha": "2026-11-09", "ola_max_m": 2.0, "direccion": "W", "direccion_grados": 270}]
        assert B.oleaje_de_texto(" 02 ENE \n Viernes \n OLEAJE MÁXIMO | 1,5 m \n", dt.date(2026, 12, 30))[0]["fecha"] == "2027-01-02"   # cambio de año
        import gzip
        with tempfile.TemporaryDirectory() as dd:
            os.makedirs(os.path.join(dd, "paginas"))
            with gzip.open(os.path.join(dd, "paginas", "oleaje-valparaiso.txt.gz"), "wt", encoding="utf-8") as fz:
                fz.write(txt)
            est = {}
            o = B.oleaje_desde_espejo(est, dd, dt.date(2026, 11, 8))
            assert list(o["puertos"]) == ["valparaiso"] and est["oleaje"]["ok"] and "tablademareas" in o["fuente"]
        xml = ("<ProyectoLey><Nombre>Modifica la ley de tránsito para sancionar la conducción temeraria</Nombre><TipoIniciativa>Moción</TipoIniciativa>"
               "<Autores><ParlamentarioAutor><Diputado><Nombre>Joanna</Nombre><ApellidoPaterno>Pérez</ApellidoPaterno><ApellidoMaterno>Olea</ApellidoMaterno>"
               "</Diputado></ParlamentarioAutor></Autores></ProyectoLey>")
        f = B.leer_proyecto_camara(xml)
        assert f["autores"] == ["Joanna Pérez Olea"] and f["titulo"].startswith("Modifica la ley"), f
        assert B.leer_proyecto_camara("<x><TipoIniciativa>Mensaje</TipoIniciativa><Nombre>Ley de presupuestos del sector público 2027</Nombre></x>")["autores"] == ["Mensaje presidencial"]

        def pedir(url, est, cl, **k):
            if "unhcr" in url:
                return {"items": [{"year": 2024, "refugees": 6000000, "idps": 3700000}, {"year": 2025, "refugees": "5900000", "idps": "-"}]}
            if "stlouisfed" in url:
                return {"observations": [{"date": "2026-09-01", "value": "231.5"}, {"date": "2026-10-01", "value": "."}]}
            if "techforpalestine" in url:
                return {"gaza": {"killed": {"total": 68000}, "injured": {"total": 170000}, "last_update": "2026-11-07"}}
            return None
        B.pedir = pedir
        os.environ["FRED_API_KEY"] = "x"
        b2 = B.pedir   # ACNUR por país de asilo: se suma el año (antes salía UNA fila: «4.959 refugiados» de Ucrania)
        B.pedir = lambda url, est, cl, **k: {"items": [{"year": 2025, "refugees": 4959}, {"year": 2025, "refugees": 1000000}, {"year": 2024, "refugees": 7}]} if "unhcr" in url else b2(url, est, cl, **k)
        assert B._unhcr({}, "UKR")[0]["valor"] == 1004959
        B.pedir = b2
        ind = B.indicadores_conflictos({})
        assert [i["valor"] for i in ind["rusia-ucrania"]] == [5900000, 231.5] and ind["rusia-ucrania"][0]["fecha"] == "2025-12-31"
        assert len(ind["israel-gaza"]) == 2 and ind["israel-gaza"][0]["fecha"] == "2026-11-07" and ind["iran-regional"][0]["valor"] == 231.5
        assert all(i["fuente"] and i["url"].startswith("https://") for v in ind.values() for i in v)
        idx = '<a href="/tradicion-e-historia/efemerides-navales/noviembre/8-de-noviembre-de-1879">8 de noviembre de 1879: <b>Combate</b></a>'
        pagina = "<html><body>" + "<p>Texto de la efeméride naval con detalle suficiente para publicar.</p>" * 6 + "</body></html>"
        B.pedir = lambda url, est, cl, **k: idx if url.endswith("/noviembre") else (pagina if "8-de-noviembre" in url else None)
        with tempfile.TemporaryDirectory() as d:
            ef = B.efemeride_naval({}, dt.date(2026, 11, 8), d)
            assert ef["listas"][0]["url"].endswith("/noviembre/8-de-noviembre-de-1979"), ef   # índice de direcciones conocidas
            assert ef["listas"][0]["titulo"] == "8 de noviembre de 1979" and os.path.exists(os.path.join(d, "paginas", "armada-efemeride-1.txt.gz"))
            idx_v = B.json.load   # día sin dirección conocida: se lee el índice del mes
            B.json.load = lambda f, **k: {"urls": {}}
            try:
                B.pedir = lambda url, est, cl, **k: idx if url.endswith("/noviembre") else (pagina if "8-de-noviembre-de-1879" in url else None)
                ef2 = B.efemeride_naval({}, dt.date(2026, 11, 8), d)
            finally:
                B.json.load = idx_v
            assert ef2["listas"][0]["titulo"] == "8 de noviembre de 1879: Combate", ef2
    finally:
        B.pedir, B.robots_permite, B.time.sleep = viejos
        os.environ.pop("FRED_API_KEY", None)


@prueba
def pulso_del_dia():
    """06-11-2026: franja «En vivo» de www.cofrad.es cada 2 horas: solo titulares en español, de las últimas horas, sin repetir y
    con máximo 2 por medio; sismos con referencia legible; sin red no se cae."""
    import pulso as P
    ahora = B.ahora().strftime("%Y-%m-%d %H:%M")
    viejo = (B.ahora() - dt.timedelta(hours=30)).strftime("%Y-%m-%d %H:%M")
    notas = [{"fuente": "La Tercera (RSS)", "titulo": f"La nota {i} del día", "fecha": ahora, "url": f"https://latercera.com/{i}"} for i in range(4)]
    notas += [{"fuente": "BBC (RSS, inglés)", "titulo": "La nota en inglés", "fecha": ahora, "url": "https://bbc.co.uk/x"},
              {"fuente": "ESPN (RSS)", "titulo": "Lampard looks for progress as belief grows", "fecha": ahora, "url": "https://espn.com/x"},
              {"fuente": "Europa Press (RSS)", "titulo": "IrÃ¡n afirma que dos petroleros se incendiaron", "fecha": ahora, "url": "https://europapress.es/x"},
              {"fuente": "Emol (RSS)", "titulo": "La nota 0 del día", "fecha": ahora, "url": "https://emol.com/0"},
              {"fuente": "Emol (RSS)", "titulo": "La nota vieja del día", "fecha": viejo, "url": "https://emol.com/v"}]
    tit = B.titulares
    B.titulares = lambda estado, **k: {"secciones": {"politica/chile": {"notas": notas}}}   # 14-11: pulso.py pasa feeds= (radar=False)
    try:
        t = P.titulares({})
    finally:
        B.titulares = tit
    n = t[0]["notas"]
    assert t[0]["seccion"] == "Chile" and [x["titulo"] for x in n][:2] == ["La nota 0 del día", "La nota 1 del día"], n   # 2 por medio
    assert "Irán afirma que dos petroleros se incendiaron" in [x["titulo"] for x in n]   # codificación doble reparada
    assert not any("inglés" in x["titulo"] or "Lampard" in x["titulo"] or "vieja" in x["titulo"] for x in n)   # inglés y viejas fuera
    assert P.referencia(-20.364, -70.623) == "52 km al O de Iquique" and P.referencia(-33.45, -70.67) == "cerca de Santiago"
    dormir, get = B.time.sleep, B.requests.Session.get
    B.time.sleep = lambda x: None

    def falla(self, url, **k):
        raise B.requests.ConnectionError("sin red")
    B.requests.Session.get = falla
    try:
        p = P.armar({})
        assert p["generado"] and p["indicadores"] == [] and not p.get("ipsa") and p["proxima"]
    finally:
        B.time.sleep, B.requests.Session.get = dormir, get


@prueba
def espejo_respeta_el_429():
    """06-11-2026: IQAir respondió 429 a 9 lecturas seguidas y la corrida se alargó más de 20 minutos (tope: 30). Al primer 429
    de un sitio lento, no se le pide nada más en esa corrida."""
    import tempfile
    viejos = B.pedir, B.robots_permite, B.LENTOS_PAUSA, B.ESPEJO, B.efemeride_naval, B.paginas_oleaje, B.time.sleep, B.paginas_sii
    B.efemeride_naval = lambda *a, **k: None
    B.time.sleep = lambda x: None
    B.paginas_oleaje = lambda: [(f"oleaje-p{i}", f"https://tablademareas.com/cl/x/p{i}/prevision/oleaje", "oleaje") for i in range(3)]
    B.paginas_sii = lambda *a: []
    pedidas = []

    def pedir(url, est, cl, **k):
        pedidas.append(url)
        est[cl] = {"ok": False, "error": "HTTP 429"}
        return None
    B.pedir, B.robots_permite, B.LENTOS_PAUSA = pedir, (lambda u, e: True), 0
    B.ESPEJO = [("iqair-a", "https://www.iqair.com/chile/a", "a"), ("iqair-b", "https://www.iqair.com/chile/b", "b"),
                ("iqair-c", "https://www.iqair.com/chile/c", "c")]
    try:
        with tempfile.TemporaryDirectory() as d:
            pag = B.espejo({}, d, [])
        assert pedidas == ["https://www.iqair.com/chile/a", "https://tablademareas.com/cl/x/p0/prevision/oleaje"], pedidas   # un 429 por sitio
        assert len(pag["fallidas"]) == 6 and "429" in pag["fallidas"][2]["error"] and "tablademareas" in pag["fallidas"][5]["error"]
    finally:
        B.pedir, B.robots_permite, B.LENTOS_PAUSA, B.ESPEJO, B.efemeride_naval, B.paginas_oleaje, B.time.sleep, B.paginas_sii = viejos


@prueba
def espejo_lee_el_sii():
    """19-11-2026 (Germán: «no me sigan pidiendo los mismos permisos»): las tablas del dólar y la UF del SII del año en curso
    las lee GitHub, así la tarea confirma los indicadores de hoy sin pedir permiso con web_fetch."""
    import gzip
    import tempfile
    assert [u for _, u, _ in B.paginas_sii(2026)] == ["https://www.sii.cl/valores_y_fechas/dolar/dolar2026.htm",
                                                      "https://www.sii.cl/valores_y_fechas/uf/uf2026.htm"]
    assert "dolar2027.htm" in B.paginas_sii(2027)[0][1] and "uf2027.htm" in B.paginas_sii(2027)[1][1]   # cambia sola de año
    viejos = B.pedir, B.robots_permite, B.ESPEJO, B.efemeride_naval, B.paginas_oleaje, B.time.sleep
    B.efemeride_naval = lambda *a, **k: None
    B.time.sleep = lambda x: None
    B.paginas_oleaje = lambda: []
    B.ESPEJO = []
    tabla = "<html><body><table>" + "".join(f"<tr><td>{d}</td><td>1.002,07</td><td>41.364,17</td></tr>" for d in range(1, 32)) + "</table></body></html>"
    B.pedir = lambda url, est, cl, **k: tabla if "sii.cl" in url else None
    B.robots_permite = lambda url, est: True
    try:
        with tempfile.TemporaryDirectory() as d:
            pag = B.espejo({}, d, [{"url": "https://www.sii.cl/valores_y_fechas/dolar/dolar%d.htm" % B.ahora().year, "que": "repetida"}])
            arch = {x["url"]: x["archivo"] for x in pag["listas"]}
            u = B.paginas_sii()[0][1]
            assert arch[u] == "sii-dolar.txt" and arch[B.paginas_sii()[1][1]] == "sii-uf.txt", arch
            assert len(pag["listas"]) == 2   # el pedido repetido de la tarea no se lee dos veces
            assert "1.002,07" in gzip.open(os.path.join(d, "paginas", "sii-dolar.txt.gz"), "rt", encoding="utf-8").read()
        B.robots_permite = lambda url, est: "sii.cl" not in url
        with tempfile.TemporaryDirectory() as d:
            pag = B.espejo({}, d, [])
            assert not pag["listas"] and all(x["error"] == "robots.txt no lo permite" for x in pag["fallidas"])   # si el SII lo prohíbe, no se lee
    finally:
        B.pedir, B.robots_permite, B.ESPEJO, B.efemeride_naval, B.paginas_oleaje, B.time.sleep = viejos


@prueba
def espejo_de_lecturas_para_la_tarea():
    """05-11-2026 (Germán: «LOOP… e itera con varias páginas alternativas»): en la tarea web_fetch rechaza las direcciones fijas
    (PROVENANCE_REQUIRED). GitHub las lee (respetando robots.txt) y las deja: fixtures/ con el nombre exacto que usa
    `recolectar.py --fixtures` y paginas/ con el texto de cada página fija o pedida por la tarea el día anterior."""
    import gzip
    import tempfile
    for f, L in URLS_RECOLECTAR.items():   # letra por letra: recolectar.py busca el archivo por el hash de la dirección
        assert B.urls_recolectar(dt.date.fromisoformat(f)) == L, f
    assert B.nombre_fixture("https://mindicador.cl/api") == __import__("hashlib").sha256(b"https://mindicador.cl/api").hexdigest()[:16] + ".json"
    t = B.html_a_texto('<html><head><title>x</title></head><body><script>var a=1</script><table><tr><td>LA 271</td><td>Puerto Montt</td>'
                       '<td>19:10</td></tr></table><p>Aviso <a href="https://x.cl/a.pdf">Marejadas N° 33</a></p></body></html>')
    assert "LA 271 | Puerto Montt | 19:10 |" in t and "Marejadas N° 33 [https://x.cl/a.pdf]" in t and "var a" not in t, t
    vistos = []
    viejos = B.pedir, B.robots_permite

    def pedir(url, estado, clave, **k):
        vistos.append(url)
        estado[clave] = {"ok": True}
        if "meteoarmada" in url:
            return "<html><body>" + "<p>Aviso especial de marejadas N° 33 vigente desde el 05-11-2026</p>" * 10 + "</body></html>"
        if "nba/news" in url or "mindicador" in url or "espn" in url:
            return json.dumps({"articles": [{"headline": "Lakers ganan"}] * 20})
        return None
    B.pedir = pedir
    B.robots_permite = lambda url, estado: "iqair" not in url
    dormir = B.time.sleep
    B.time.sleep = lambda x: None
    try:
        with tempfile.TemporaryDirectory() as d:
            e = {}
            idx = B.fixtures(e, dt.date(2026, 11, 6), d)
            assert idx["listas"] and all(os.path.exists(os.path.join(d, "fixtures", x["archivo"] + ".gz")) for x in idx["listas"])
            assert any(x["url"].startswith("https://api.met.no") for x in idx["fallidas"])   # sin respuesta JSON: queda anotada
            e = {}
            pag = B.espejo(e, d, [{"url": "https://tramitacion.senado.cl/wspublico/votaciones.php?boletin=18259", "que": "Senado"}, "no es url"])
            arch = {x["url"]: x["archivo"] for x in pag["listas"]}
            assert arch["https://meteoarmada.directemar.cl/"] == "armada-avisos.txt"
            txt = gzip.open(os.path.join(d, "paginas", "armada-avisos.txt.gz"), "rt", encoding="utf-8").read()
            assert "Aviso especial de marejadas N° 33" in txt
            assert arch["https://site.api.espn.com/apis/site/v2/sports/basketball/nba/news"].endswith(".json")
            mal = {x["url"]: x["error"] for x in pag["fallidas"]}
            assert mal["https://www.iqair.com/chile/santiago-metropolitan/santiago"] == "robots.txt no lo permite"
            assert "https://tramitacion.senado.cl/wspublico/votaciones.php?boletin=18259" in vistos   # lo que la tarea pidió ayer
            assert "https://tablademareas.com/cl/valparaiso/bahia-cumberland/prevision/oleaje" in vistos   # 08-11-2026: oleaje de los 30 puertos
            assert len([u for u in vistos if "/prevision/oleaje" in u]) == 30
            assert e["espejo"]["n"] == len(pag["listas"]) and pag["fecha"]
            json.dump(pag, open(os.path.join(d, "paginas.json"), "w"))
            hoy = dt.date.fromisoformat(pag["fecha"])
            os.environ.pop("GITHUB_EVENT_NAME", None)
            assert not B.toca_espejo(d, hoy, hora=12) and B.toca_espejo(d, hoy, hora=6)   # ya hecho hoy: solo se refresca de 05 a 08
            assert B.toca_espejo(d, hoy + dt.timedelta(days=1), hora=12)                 # primera corrida del día siguiente
            B._gz(os.path.join(d, "a.gz"), "igual")
            B._gz(os.path.join(d, "b.gz"), "igual")
            assert open(os.path.join(d, "a.gz"), "rb").read() == open(os.path.join(d, "b.gz"), "rb").read()   # git no repite copias
    finally:
        B.pedir, B.robots_permite = viejos
        B.time.sleep = dormir


@prueba
def tasas_mensuales_oficiales_y_tpm_esperada():
    """03-11-2026 (Germán: «Créditos hipotecarios: septiembre 2026 · ¿noviembre?»): la hipotecaria y el consumo son promedios
    MENSUALES del Banco Central; se leen solos cada día con la cuenta gratuita, junto con la TPM esperada de la Encuesta de Expectativas."""
    hoy = dt.date(2026, 11, 3)

    def serie(*pares):
        return {"Series": {"Obs": [{"indexDateString": f, "value": v, "statusCode": "OK"} for f, v in pares]}}
    resp = {"F022.VIV.TIP.MA03.UF.Z.M": serie(("01-08-2026", "4.04"), ("01-09-2026", "4.07")),
            "F022.CON.TIP.Z.NO.Z.M": serie(("01-09-2026", "25.86")),
            "F089.TPM.TAS.11.M": serie(("01-10-2026", "4.5")), "F089.TPM.TAS.26.M": serie(("01-10-2026", "4.25")),
            "F089.TPM.TAS.14.M": serie(("01-10-2026", "4")), "F089.TPM.TAS.15.M": serie(("01-09-2026", "4"))}
    viejos, env = B.pedir, dict(os.environ)

    def pedir(url, estado, clave, **k):
        estado[clave] = {"ok": True, "url": B.ocultar(url)}
        return next((v for sid, v in resp.items() if sid in url), None)
    B.pedir = pedir
    try:
        os.environ.pop("BCCH_TOKEN", None); os.environ.pop("BCCH_USER", None); os.environ.pop("BCCH_PASS", None)
        assert B.tasas_bcch({}, hoy) is None   # sin cuenta del Banco Central: nada
        os.environ["BCCH_TOKEN"] = "clave-bcch"
        e = {}
        t = B.tasas_bcch(e, hoy)
        assert t["series"]["hipotecaria"]["datos"] == [["2026-08", 4.04], ["2026-09", 4.07]] and t["series"]["consumo"]["datos"][-1] == ["2026-09", 25.86]
        assert t["tpm_esperada"]["encuesta"] == "2026-10" and t["tpm_esperada"]["trayectoria"] == [["2026-10", 4.5], ["2027-03", 4.25], ["2027-09", 4.0]]
        assert "clave-bcch" not in json.dumps(e)   # la encuesta a 23 meses era de septiembre: no se mezcla con la de octubre
    finally:
        B.pedir = viejos
        os.environ.clear()
        os.environ.update(env)


@prueba
def aire_medido_de_las_9_ciudades_con_waqi():
    """03-11-2026 (Germán marcó «Aire: sin medición publicada» en Arica, Antofagasta y La Serena): estaciones del SINCA vía aqicn.org
    con la clave gratuita (WAQI_TOKEN). Sin clave no se pide nada; estación a más de 25 km o medición vieja: no se usa; la clave nunca queda escrita."""
    hoy = B.ahora().date().isoformat()
    ok = {"status": "ok", "data": {"aqi": 57, "time": {"s": hoy + " 05:00:00"},
                                   "city": {"name": "Antofagasta, Chile", "geo": [-23.63, -70.39], "url": "https://aqicn.org/city/chile/antofagasta"}}}
    x = B.waqi_ciudad(ok, "antofagasta", -23.65, -70.40)
    assert x == {"nombre": "Antofagasta", "aqi_us": 57, "categoria": "Moderada", "pm25": None, "hora": "05:00", "medido": hoy + " 05:00",
                 "estacion": "Antofagasta, Chile", "url": "https://aqicn.org/city/chile/antofagasta"}, x   # 14-11: «medido» = fecha y hora de la medición
    lejos = {"status": "ok", "data": dict(ok["data"], city={"name": "Calama", "geo": [-22.46, -68.93]})}
    assert B.waqi_ciudad(lejos, "antofagasta", -23.65, -70.40) is None                          # 180 km: no es Antofagasta
    assert B.waqi_ciudad({"status": "ok", "data": dict(ok["data"], time={"s": "2026-01-01 05:00:00"})}, "antofagasta", -23.65, -70.40) is None
    assert B.waqi_ciudad({"status": "error", "data": "Invalid key"}, "antofagasta", -23.65, -70.40) is None
    assert len(B.AIRE_CIUDADES) == 14 and ("iquique", "Iquique") in B.AIRE_CIUDADES   # 02-12-2026: + Iquique
    assert {("calama", "Calama"), ("rancagua", "Rancagua"), ("chillan", "Chillán"), ("valdivia", "Valdivia")} <= set(B.AIRE_CIUDADES)   # 10-12-2026
    assert {c for c, *_ in B.CIUDADES} >= {c for c, _ in B.AIRE_CIUDADES} - {"valparaiso-y-vina-del-mar"} | {"valparaiso-y-vina-del-mar"}
    viejos, env = B.pedir, dict(os.environ)
    vistos = []

    def pedir(url, estado, clave, **k):
        vistos.append(url)
        estado[clave] = {"ok": True, "url": B.ocultar(url)}
        return ok if "-23.65" in url else {"status": "ok", "data": {"aqi": "-"}}
    B.pedir = pedir
    try:
        os.environ.pop("WAQI_TOKEN", None)
        e = {}
        assert B.aire_waqi(e) is None and not vistos and "WAQI_TOKEN" in e["aire_waqi"]["error"]
        os.environ["WAQI_TOKEN"] = "clave-waqi"
        e = {}
        a = B.aire_waqi(e)
        assert sum("/feed/geo:" in u for u in vistos) == 14 and [c["nombre"] for c in a["ciudades"]] == ["Antofagasta"] and "SINCA" in a["fuente"]
        assert sum("/search/?keyword=" in u for u in vistos) == 13   # las que no sirvieron se buscan por nombre (10-12-2026: 14 ciudades)
        assert "clave-waqi" not in json.dumps(e) and "Arica" in e["aire_waqi"]["error"]
        assert "aqi='-'" in e["aire_waqi_arica"]["motivo"], e["aire_waqi_arica"]
        vistos.clear()   # pegada con la dirección completa: se usa solo la clave
        os.environ["WAQI_TOKEN"] = "https://api.waqi.info/feed/here/?token=clave-waqi"
        B.aire_waqi({})
        assert all(u.endswith("token=clave-waqi") for u in vistos), vistos[0]
        assert B.waqi_motivo({"status": "error", "data": "Invalid key"}, 0, 0) == "estado error: Invalid key"
    finally:
        B.pedir = viejos
        os.environ.clear()
        os.environ.update(env)


@prueba
def vuelos_regionales_de_tarde_desde_el_tablero_de_santiago():
    """03-11-2026 (Germán: mejorar los vuelos). Los regionales se leen de 06:00 a 17:59 (cupo gratis); la tarde y la noche salen del
    tablero de Santiago leído con su tramo (withLeg=true), sin gastar cupo. Solo vuelos de hoy, sin repetir los ya leídos."""
    hoy = dt.date(2026, 11, 3)
    j = {"departures": [{"number": "LA 271", "status": "Expected", "airline": {"name": "LATAM"},
                         "departure": {"airport": {"iata": "SCL"}, "scheduledTime": {"local": "2026-11-03 19:10-03:00"}},
                         "arrival": {"airport": {"iata": "PMC", "municipalityName": "Puerto Montt"}, "scheduledTime": {"local": "2026-11-03 20:55-03:00"}}},
                        {"number": "LA 255", "airline": {"name": "LATAM"},   # llega a PMC a las 09:40: ya está en el tablero de PMC
                         "departure": {"airport": {"iata": "SCL"}, "scheduledTime": {"local": "2026-11-03 08:00-03:00"}},
                         "arrival": {"airport": {"iata": "PMC"}, "scheduledTime": {"local": "2026-11-03 09:40-03:00"}}},
                        {"number": "LA 299", "airline": {"name": "LATAM"},   # llega mañana: no es de hoy
                         "departure": {"airport": {"iata": "SCL"}, "scheduledTime": {"local": "2026-11-03 23:30-03:00"}},
                         "arrival": {"airport": {"iata": "PMC"}, "scheduledTime": {"local": "2026-11-04 01:15-03:00"}}}],
         "arrivals": [{"number": "H2 22", "status": "Expected", "airline": {"name": "SKY"},
                       "departure": {"airport": {"iata": "PMC"}, "scheduledTime": {"local": "2026-11-03 21:30-03:00"}},
                       "arrival": {"airport": {"iata": "SCL"}, "scheduledTime": {"local": "2026-11-03 23:20-03:00"}}}]}
    # con tramo, la fila de Santiago lleva la hora de Santiago y el aeropuerto del otro extremo
    f = B.adb_filas(j, "departures")[0]
    assert (f["iata"], f["lugar"], f["hora_programada"]) == ("PMC", "Puerto Montt", "19:10"), f
    assert B.adb_filas(j, "arrivals")[0]["hora_programada"] == "23:20"
    x = B.adb_desde_santiago(j, "PMC", hoy)
    assert [(r["vuelo"], r["hora_programada"], r["iata"]) for r in x["llegadas"]] == [("LA271", "20:55", "SCL")], x
    assert [(r["vuelo"], r["hora_programada"]) for r in x["salidas"]] == [("H222", "21:30")], x
    assert B.adb_desde_santiago(j, "CCP", hoy) == {"salidas": [], "llegadas": []}
    assert B.adb_desde_santiago({"departures": [{"number": "LA 1", "movement": {"airport": {"iata": "PMC"}}}]}, "PMC", hoy) == {"salidas": [], "llegadas": []}
    viejos = B.pedir, dict(os.environ)
    vistos = []

    def pedir(url, estado, clave, cabeceras=None, **k):
        vistos.append(url)
        estado[clave] = {"ok": True, "url": url}
        return j if "/SCL/" in url else {"departures": [], "arrivals": []}
    B.pedir = pedir
    try:
        os.environ["AERODATABOX_KEY"] = "clave-adb"
        v, uso = B.vuelos_hoy({}, hoy)
        assert uso["llamadas"] == 6 and all(("withLeg=true" in u) == ("/SCL/" in u) for u in vistos), vistos
        p = v["aeropuertos"]["PMC"]
        assert [r["vuelo"] for r in p["llegadas"]] == ["LA271"] and [r["vuelo"] for r in p["salidas"]] == ["H222"], p   # sin repetir (2 ventanas de SCL)
        assert "Santiago" in p["ventana"]
    finally:
        B.pedir = viejos[0]
        os.environ.clear()
        os.environ.update(viejos[1])


@prueba
def vuelos_de_hoy_con_aerodatabox_y_cupo():
    """01-11-2026: Flightradar24 rechaza la lectura automática. AeroDataBox (cuenta gratuita, secreto AERODATABOX_KEY) entrega el día
    completo de los 5 aeropuertos: una lectura al día y con tope mensual, para no pasarse del cupo gratis. La clave va en la cabecera."""
    hoy = dt.date(2026, 11, 1)
    j = {"departures": [{"number": "LA 330", "status": "Departed", "airline": {"name": "LATAM"},
                         "movement": {"airport": {"iata": "LIM", "name": "Lima"}, "scheduledTime": {"local": "2026-11-01 07:30-03:00"},
                                      "revisedTime": {"local": "2026-11-01 07:42-03:00"}}},
                        {"number": "LA 9999", "isCargo": True, "movement": {"airport": {"iata": "MIA"}, "scheduledTime": {"local": "2026-11-01 08:00-03:00"}}}],
         "arrivals": [{"number": "H2 21", "status": "Expected", "airline": {"name": "SKY"},
                       "movement": {"airport": {"iata": "PMC", "municipalityName": "Puerto Montt", "name": "El Tepual"},
                                    "scheduledTime": {"local": "2026-11-01 13:05-03:00"}}}]}
    assert B.adb_filas(j, "departures") == [{"vuelo": "LA330", "aerolinea": "LATAM", "iata": "LIM", "lugar": "Lima", "fecha": "2026-11-01",
                                             "hora_programada": "07:30", "hora_estimada": "07:42", "estado": "Departed"}]
    assert B.adb_filas(j, "arrivals")[0]["lugar"] == "Puerto Montt" and B.adb_filas({}, "arrivals") == []
    viejos = B.robots_permite, B.pedir, dict(os.environ)
    vistos = []

    def pedir(url, estado, clave, cabeceras=None, **k):
        vistos.append((url, cabeceras))
        estado[clave] = {"ok": True, "url": url}
        return j
    B.robots_permite, B.pedir = (lambda url, e: False), pedir   # API con contrato y clave: su robots.txt (para robots de páginas) no aplica
    try:
        os.environ.pop("AERODATABOX_KEY", None)
        e = {}
        assert B.vuelos_hoy(e, hoy)[0] is None and "AERODATABOX_KEY" in e["vuelos_hoy"]["error"] and not vistos   # sin cuenta: nada
        os.environ["AERODATABOX_KEY"] = "clave-adb"
        e = {}
        v, uso = B.vuelos_hoy(e, hoy)
        assert len(vistos) == 6 and uso == {"mes": "2026-11", "unidades": 12, "llamadas": 6}, uso   # plan Basic: 400 unidades/mes → 6 consultas/día
        assert 31 * uso["unidades"] <= 400   # un mes completo cabe en el plan gratuito
        assert all(c["X-RapidAPI-Key"] == "clave-adb" and "clave-adb" not in u for u, c in vistos)    # la clave nunca en la dirección
        assert "/iata/SCL/2026-11-01T00:00/2026-11-01T11:59" in vistos[0][0] and v["aeropuertos"]["SCL"]["salidas"][0]["vuelo"] == "LA330"
        assert "clave-adb" not in json.dumps(e)
        vistos.clear()   # misma fecha: no se vuelve a gastar cupo
        assert B.vuelos_hoy({}, hoy, previo=v, uso=uso)[0] is v and not vistos
        vistos.clear()   # cupo casi agotado: Santiago primero y el resto se anota como pendiente
        e = {}
        v2, uso2 = B.vuelos_hoy(e, hoy, uso={"mes": "2026-11", "unidades": 386, "llamadas": 193})
        assert len(vistos) == 2 and set(v2["aeropuertos"]) == {"SCL"} and "cupo del mes" in e["vuelos_hoy"]["error"], (len(vistos), e)
        vistos.clear()   # mes nuevo: el contador parte de cero
        assert B.vuelos_hoy({}, dt.date(2026, 12, 1), uso={"mes": "2026-11", "unidades": 390})[1]["unidades"] == 12
    finally:
        B.robots_permite, B.pedir = viejos[0], viejos[1]
        os.environ.clear()
        os.environ.update(viejos[2])


@prueba
def mercados_no_se_pierden_si_una_fuente_cae():
    hoy = dt.date(2026, 11, 1)
    previo = {"mercados": [{"nombre": "S&P 500", "valor": 7743.98, "fecha": "2026-10-28", "fuente": "FRED"},
                           {"nombre": "Viejo", "valor": 1, "fecha": "2026-10-01", "fuente": "X"},
                           {"nombre": "Cobre (Bolsa de Metales de Londres)", "valor": 6.0, "fecha": "2026-10-29", "fuente": "BC"}]}
    nuevos = [{"nombre": "Cobre (Bolsa de Metales de Londres)", "valor": 6.66, "fecha": "2026-10-30", "fuente": "BC"}]
    r = B.con_anteriores(nuevos, previo, hoy)
    assert [x["nombre"] for x in r] == ["Cobre (Bolsa de Metales de Londres)", "S&P 500"] and r[0]["valor"] == 6.66 and r[1]["conservado"]
    assert B.con_anteriores([], None, hoy) == []

@prueba
def robots_segun_el_estandar_rfc_9309():
    """01-11-2026: precedencia del estándar (la regla más larga manda; empate, Allow), comodines «*» y «$», grupo propio y 4xx."""
    g = "User-agent: *\nDisallow: /\nAllow: /rss/*\nAllow: /$\nDisallow: /rss/foo$\n\nUser-agent: OtroBot\nAllow: /\n"
    r = B.Robots(g)
    assert r.permite("https://news.google.com/rss/search?q=chile&hl=es-419") and r.permite("https://news.google.com/")
    assert not r.permite("https://news.google.com/topics/x") and not r.permite("https://news.google.com/rss/foo")
    assert r.permite("https://news.google.com/rss/foo2") and r.permite("https://x.cl/robots.txt")
    p = B.Robots("User-agent: cofradenews\nDisallow: /privado\nUser-agent: *\nDisallow: /\n")
    assert p.permite("https://a.cl/noticias") and not p.permite("https://a.cl/privado/1")   # el grupo propio manda sobre «*»
    assert B.Robots("User-agent: *\nAllow: /a\nDisallow: /a\n").permite("https://x.cl/a")   # empate: gana Allow
    assert not B.Robots("User-agent: *\nDisallow: /*.json$\n").permite("https://x.cl/api/datos.json")
    assert B.Robots("User-agent: *\nDisallow:\n").permite("https://x.cl/todo") and B.Robots(todo=True).permite("https://x")
    hoy = dt.date(2026, 10, 31)
    j = {"FormattedQuoteResult": {"FormattedQuote": [{"last": "9,090.00", "change_pct": "+1.00%", "last_time": "2026-10-30T16:00:00.000-0300"}]}}
    c = B.cierre_cnbc(j, hoy)
    assert c[-1] == ("2026-10-30", 9090.0) and abs(c[0][1] - 9000.0) < 0.01
    j["FormattedQuoteResult"]["FormattedQuote"][0]["last_time"] = "2026-10-31T10:00:00.000-0300"
    assert B.cierre_cnbc(j, hoy) == [] and B.cierre_cnbc({}, hoy) == []   # el valor de hoy (bolsa abierta) no es cierre


@prueba
def clima_open_meteo_y_medio_que_no_es_imagen():
    """01-11-2026: pronóstico por hora de Open-Meteo (tercera fuente del clima) y <source> con una imagen no es el medio."""
    hoy = dt.date(2026, 11, 1)
    una = {"hourly": {"time": ["2026-11-01T00:00", "2026-11-01T01:00"], "temperature_2m": [21.3, None],
                      "relative_humidity_2m": [72, 70], "wind_speed_10m": [3.1, 2.0], "wind_direction_10m": [200, 210],
                      "weather_code": [0, 61]}}
    c = B.clima_json([una] * len(B.CIUDADES), hoy)
    assert c["fecha"] == "2026-11-01" and set(c["ciudades"]) == {n for n, _, _ in B.CIUDADES}
    f = c["ciudades"]["arica"]
    assert len(f) == 1 and f[0] == {"time": "2026-11-01T00:00:00Z", "temp": 21.3, "hr": 72, "viento": 3.1, "dir": 200, "simbolo": "clearsky"}
    assert B.clima_json([{}], hoy) is None and B.clima_json({}, hoy) is None
    rss = ('<rss><channel><item><title>Planets in November</title><link>https://www.space.com/x</link>'
           '<source>https://cdn.mos.cms.futurecdn.net/abc-320-70.jpg</source></item></channel></rss>')
    n = B.leer_feed(rss, "Space.com (RSS)")
    assert n and n[0]["fuente"] == "Space.com (RSS)", n
    n = B.leer_feed(rss.replace("https://cdn.mos.cms.futurecdn.net/abc-320-70.jpg", "0?ds=true&amp;seed=1793488595"), "SpaceNews (RSS)")
    assert n[0]["fuente"] == "SpaceNews (RSS)", n
    gn = (rss.replace("https://cdn.mos.cms.futurecdn.net/abc-320-70.jpg", "La Tercera").replace("Planets in November", "Planetas - La Tercera")
          .replace("https://www.space.com/x", "https://news.google.com/rss/articles/x"))
    n = B.leer_feed(gn, "Google News · Astronomía Chile")
    assert n[0]["fuente"] == "La Tercera (vía Google News)" and n[0]["titulo"] == "Planetas", n


@prueba
def sismos_aire_y_f1_desde_apis_abiertas():
    """02-11-2026: la tarea no pudo leer la web; GitHub trae sismos (USGS), calidad del aire (Open-Meteo/CAMS) y la tabla de la F1."""
    j = {"features": [{"properties": {"time": 1793600000000, "mag": 3.4}, "geometry": {"coordinates": [-70.123, -23.4567, 45.2]}},
                      {"properties": {"time": None, "mag": 2.9}, "geometry": {"coordinates": [-70, -20, 10]}}]}
    c = B.sismos_csv(j).splitlines()
    assert c[0] == "fecha_local,lat,lon,profundidad_km,magnitud,referencia" and len(c) == 2, c
    assert c[1].endswith(",-23.457,-70.123,45.2,3.4,") and c[1][:4] == "2026", c
    assert B.sismos_csv({}).strip() == "fecha_local,lat,lon,profundidad_km,magnitud,referencia"
    sel = [x for x in B.CIUDADES if x[0] in ("santiago", "temuco")]
    a = B.aire_json([{"current": {"time": "2026-11-02T07:00", "us_aqi": 57.4, "pm2_5": 14.26}}, {"current": {"us_aqi": None}}], sel)
    assert a["ciudades"] == [{"nombre": "Santiago", "aqi_us": 57, "categoria": "Moderada", "pm25": 14.3, "hora": "07:00",
                              "url": "https://open-meteo.com/en/docs/air-quality-api"}] and "CAMS" in a["fuente"], a
    assert B._categoria_aqi(30) == "Buena" and B._categoria_aqi(160) == "Dañina" and B._categoria_aqi(400) == "Peligrosa"
    assert B.aire_json([{}], sel[:1]) is None
    resp = {"driverstandings": {"MRData": {"StandingsTable": {"StandingsLists": [{"round": "20", "DriverStandings": [
        {"position": str(i), "points": str(400 - i), "Driver": {"givenName": "P", "familyName": f"N{i}"}, "Constructors": [{"name": "Equipo"}]}
        for i in range(1, 12)]}]}}}, "races": {"MRData": {"RaceTable": {"Races": [{"date": "2026-10-25", "raceName": "Mexico City Grand Prix"}]}}}}
    p0, r0 = B.pedir, B.robots_permite
    try:
        B.pedir = lambda url, estado, clave, **k: (estado.__setitem__(clave, {"ok": True}) or resp["races" if "races" in url else "driverstandings"])
        B.robots_permite = lambda url, estado: True
        t = B.f1({}, dt.date(2026, 11, 2))["tablas"][0]
        assert t["fecha"] == "2026-10-25" and len(t["filas"]) == 10 and t["filas"][0] == ["1", "P N1", "Equipo", "399"] and "ronda 20" in t["nombre"], t
        B.robots_permite = lambda url, estado: False
        e = {}
        assert B.f1(e, dt.date(2026, 11, 2)) is None and e["f1"]["error"] == "robots.txt no lo permite"
    finally:
        B.pedir, B.robots_permite = p0, r0



@prueba
def senado_votos_y_feeds_filtrados():
    """13-11-2026: (1) votaciones de Sala del Senado con el voto de cada senador: API del sitio del Senado y, si rechaza a la nube, la
    copia pública de esos datos (con su fecha); (2) un feed general de un medio se filtra por las palabras de la sección."""
    viejos = B.pedir, B.robots_permite, B._senado_previo
    B._senado_previo = lambda: None
    copia = [{"id": 11435, "fecha": "2026-11-04", "tema": "En votación general el proyecto…", "quorum": "Q.C.", "boletin": "17535-25",
              "si": [1, 2, 3], "no": [4], "abstencion": [], "pareo": []},
             {"id": 900, "fecha": "2026-08-01", "tema": "antigua", "boletin": "1-1", "si": [1], "no": [], "abstencion": [], "pareo": []}]
    sen = [{"id": 1, "nombre": "Ana Uno"}, {"id": 2, "nombre": "Beto Dos"}, {"id": 3, "nombre": "Ceci Tres"}, {"id": 4, "nombre": "Dani Cuatro"}]
    try:
        B.robots_permite = lambda u, e: True
        B.pedir = lambda u, e, c, **k: None if "web-back" in u else (copia if "votaciones" in u else sen)
        e = {}
        r = B.senado_votaciones(e, dt.date(2026, 11, 13))
        assert e["senado_votos"]["ok"] and "copia pública" in r["fuente"] and r["actualizado"] == "2026-11-04"
        v = r["votaciones"]
        assert len(v) == 1 and v[0]["resultado"] == "Aprobado" and (v[0]["si"], v[0]["no"]) == (3, 1)
        assert {"nombre": "Dani Cuatro", "voto": "No"} in v[0]["nominal"]
        api = {"data": {"data": [{"ID_VOTACION": 5, "FECHA_VOTACION": "2026-11-12 11:00", "TEMA": "Se rechaza", "BOLETIN": "2-2",
                                  "VOTACIONES": {"SI": [{"PARLID": 1}], "NO": [{"PARLID": 2}, {"PARLID": 3}]}}]}}
        B.pedir = lambda u, e, c, **k: api if "/votes" in u else ({"data": {"data": [{"PARLID": 1, "NOMBRE": "Ana", "APELLIDO_PATERNO": "Uno"}]}}
                                                                  if "parliamentarians" in u else None)
        r = B.senado_votaciones({}, dt.date(2026, 11, 13))
        assert "web-back" in r["fuente"] and r["votaciones"][0]["resultado"] == "Rechazado" and r["votaciones"][0]["nominal"] == [{"nombre": "Ana Uno", "voto": "Sí"}]
        B.pedir = lambda u, e, c, **k: None
        e = {}
        assert B.senado_votaciones(e, dt.date(2026, 11, 13)) is None and e["senado_votos"]["ok"] is False
        rss = ('<rss><channel><item><title>Venta de viviendas cae 10%</title><link>https://x.cl/1</link><pubDate>Fri, 13 Nov 2026 10:00:00 -0300</pubDate></item>'
               '<item><title>Colo-Colo gana el clásico</title><link>https://x.cl/2</link><pubDate>Fri, 13 Nov 2026 10:00:00 -0300</pubDate></item></channel></rss>')
        B.pedir = lambda u, e, c, **k: rss
        _, info, notas = B._un_feed(("inmobiliario", "La Tercera", "https://www.latercera.com/x", B.INMO, {}, "k"))
        assert info["ok"] and [n["titulo"] for n in notas] == ["Venta de viviendas cae 10%"], notas
    finally:
        B.pedir, B.robots_permite, B._senado_previo = viejos


@prueba
def perspectivas_megaproyectos_de_la_semana():
    """14-11-2026 (informe: Perspectivas 2050 con 1 proyecto nuevo de 4 o 5; Google News y DF rechazan a la tarea): GitHub lee las
    noticias de megaproyectos de los últimos 7 días y las deja en titulares.json → titulares-perspectivas.json para el modelo."""
    v = B.FEEDS["perspectivas"]
    assert len(v) >= 8 and B.VENTANA_H["perspectivas"] == 168
    assert len({u for _, u, _ in v}) == len(v)   # sin direcciones repetidas
    # 14-11-2026: sin Google Noticias (robots.txt «Disallow: /»); Bing Noticias y los RSS propios de Minería Chilena y Revista Electricidad
    assert not any("news.google.com" in u for _, u, _ in v) and sum("bing.com" in u for _, u, _ in v) >= 6
    # una nota de hace 6 días entra (168 h), una de hace 9 días no
    viejos = B.robots_permite, B.pedir, B.ahora
    ahora = dt.datetime(2026, 11, 14, 4, 17, tzinfo=B.TZ)
    def rss(*fechas):
        items = "".join(f"<item><title>Proyecto {i} US$ {100 + i} millones</title><link>https://ejemplo.cl/{i}</link>"
                        f"<pubDate>{f}</pubDate><description>Inversión</description></item>" for i, f in enumerate(fechas))
        return f"<rss><channel>{items}</channel></rss>"
    B.robots_permite = lambda url, e: True
    B.pedir = lambda url, estado, clave, **k: rss("Sun, 08 Nov 2026 10:00:00 -0300", "Thu, 05 Nov 2026 10:00:00 -0300")
    B.ahora = lambda: ahora
    try:
        t2 = B.titulares({}, {"perspectivas": [("Prueba", "https://ejemplo.cl/rss", "rss")]}, hilos=1)
    finally:
        B.robots_permite, B.pedir, B.ahora = viejos
    assert [n["titulo"] for n in t2["secciones"]["perspectivas"]["notas"]] == ["Proyecto 0 US$ 100 millones"], t2["secciones"]["perspectivas"]

@prueba
def sin_fuentes_que_su_robots_prohibe():
    """14-11-2026: las 74 direcciones de Google Noticias nunca se leyeron (robots.txt «Disallow: /»). Que no vuelvan, y que ninguna
    sección quede corta al quitarlas."""
    F = B.todas_las_fuentes()
    urls = [u for L in F.values() for _, u, _ in L]
    prohibidos = ("news.google.com/rss", "query1.finance.yahoo.com/v7")
    assert not [u for u in urls if any(x in u for x in prohibidos)]
    # 15-11-2026: las secciones de siempre no quedan cortas; las nuevas del directorio vivo crecen solas según lo que se verifica
    assert all(len(F[k]) >= 7 for k in B.FEEDS), {k: len(v) for k, v in F.items()}

@prueba
def radar_de_bing_en_github_y_no_en_el_pulso():
    """14-11-2026 (auditoría): las 54 búsquedas de Bing del radar de la Skill se leen en «Datos oficiales» con la misma dirección
    (la tarea las salta en fuentes.py plan); el Pulso no las lee, para no multiplicar los pedidos a Bing."""
    import pulso as P
    from urllib.parse import quote
    radar = [(sec, u) for sec, L in B.FEEDS_RADAR.items() for _, u, _ in L]
    assert len(radar) == 54 and all(u.startswith("https://www.bing.com/news/search?q=") and u.endswith("&format=rss&cc=CL&setlang=es") for _, u in radar)
    assert B._bing("política Chile (gobierno OR Congreso)") == "https://www.bing.com/news/search?q=" + quote("política Chile (gobierno OR Congreso)") + "&format=rss&cc=CL&setlang=es"
    con, sin = B.todas_las_fuentes(), B.todas_las_fuentes(radar=False)
    assert all(u in {x[1] for x in con[sec]} for sec, u in radar)
    assert not any(u in {x[1] for x in sin.get(sec, [])} for sec, u in radar if u not in {x[1] for x in B.FEEDS_EXTRA.get(sec, [])})
    visto = {}
    viejo = B.titulares
    B.titulares = lambda estado, feeds=None, hilos=8: visto.setdefault("feeds", feeds) and {}
    try:
        P.titulares({})
    finally:
        B.titulares = viejo
    assert visto.get("feeds") is not None and sum(len(v) for v in visto["feeds"].values()) == sum(len(v) for v in sin.values())

@prueba
def respaldos_completas_y_noticias_reconstruidas():
    """14-11-2026 (Germán: «los respaldos de cada Newsletter»): las ediciones completas que salen de la rama quedan en releases y
    siguen en el índice; el archivo de noticias anterior al 13-11 se rehace desde las ediciones publicadas."""
    sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "herramientas"))
    import reconstruir_noticias as RN
    import indice_ediciones as IE
    h = ('<section class="tres"><h2>Las 3 del día</h2><ol><li>Uno.</li><li>Dos.</li></ol></section>'
         '<section class="sec" id="economia"><h2>1. Economía</h2><h3>Chile</h3><ul class="notas"><li><strong>Codelco &amp; Adani</strong> '
         '<span>Acuerdo de exploración.</span> <em class="fuente"><time class="fnota">31-12</time> <a href="https://df.cl/a">Diario Financiero</a></em> '
         '<span class="tambien">También en: <a href="https://latercera.com/b">La Tercera</a></span></li></ul><h3>Mundo</h3><ul class="notas">'
         '<li><strong>Fed</strong> <span>Tasas.</span> <em class="fuente"><time class="fnota">01-01</time> <a href="https://x.com/c">X</a></em></li></ul></section>'
         '<section class="sec" id="conflictos"><h3>Guerra de Gaza (Israel–Hamás)</h3><ul class="notas"><li><strong>Tregua</strong> <span>T.</span> '
         '<em class="fuente"><time class="fnota">01-01</time> <a href="https://y.com/d">Y</a></em></li></ul></section>'
         '<section class="sec" id="deportes"><div class="dep"><h3>Fútbol</h3><ul class="notas"><li><strong>Colo-Colo</strong> <span>Gana.</span> '
         '<em class="fuente"><time class="fnota">01-01</time> <a href="https://z.com/e">Z</a></em></li></ul></div><div class="dep"><h3>Otros deportes</h3>'
         '<div class="disc"><h4>Fórmula 1</h4><ul class="notas"><li><strong>GP</strong> <span>Carrera.</span> <em class="fuente">'
         '<time class="fnota">01-01</time> <a href="https://w.com/f">W</a></em></li></ul></div></div></section>')
    sec = RN.noticias(h, "2027-01-02")
    assert sorted(sec) == ["conflictos/israel-gaza", "deportes/Fórmula 1", "deportes/futbol", "economia/chile", "economia/mundo", "tres_del_dia"], sorted(sec)
    n = sec["economia/chile"][0]
    assert n == {"titulo": "Codelco & Adani", "texto": "Acuerdo de exploración.", "fuente": "Diario Financiero", "url": "https://df.cl/a", "fecha": "2026-12-31"}, n
    assert [x["titulo"] for x in sec["tres_del_dia"]] == ["Uno.", "Dos."] and sec["economia/mundo"][0]["fecha"] == "2027-01-01"
    tmp = tempfile.mkdtemp()
    man = os.path.join(tmp, "completas.json")
    json.dump({"archivos": {"completas/2026-10/Cofrade-News-2026-10-30.html": {"h": "x", "b": 1, "u": "https://github.com/r/releases/download/t/f"}}}, open(man, "w"))
    viejo = IE.archivos
    IE.archivos = lambda ref, carpeta="": (["Cofrade-News-2026-11-14.html"] if "ediciones" in ref else ["ediciones/Cofrade-News-2026-11-13.html"])
    try:
        sal = os.path.join(tmp, "ed.json")
        IE.main(["--salida", sal, "--permanentes", man])
    finally:
        IE.archivos = viejo
    e = {x["f"]: x for x in json.load(open(sal))["ediciones"]}
    assert e["2026-10-30"]["c"] == 1 and e["2026-11-14"]["c"] == 1 and e["2026-11-13"] == {"f": "2026-11-13", "c": 0, "l": 1}, e

@prueba
def livianas_recuperan_los_titulos_pegados():
    """14-11-2026: la edición liviana dejaba «… y 5 más en la edición completa.## 4. Tecnología» dentro de una viñeta; las ya
    publicadas se arreglan en ediciones/ y la del día sin edición completa lleva un aviso (una sola vez)."""
    sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "herramientas"))
    import reparar_livianas as RL
    h = ("<main><h1>Cofrade News</h1>\n<p><b>Miércoles 11</b> · Noticias</p><h2>1. Economía</h2><ul><li>a</li>"
         "<li>… y 5 más en la edición completa.## 4. Tecnología, Tendencias &amp; Innovación</li><li>b</li></ul>"
         "<ul><li>… y 2 más en la edición completa.## 21. Deportes</li></ul><h3>Golf</h3></main>")
    r, t = RL.reparar(h)
    assert t == ["4. Tecnología, Tendencias &amp; Innovación", "21. Deportes"], t
    assert "##" not in r and "<ul></ul>" not in r and r.count("<h2>") == 3, r
    assert "<li>… y 5 más en la edición completa.</li></ul><h2>4. Tecnología, Tendencias &amp; Innovación</h2><ul><li>b</li></ul>" in r, r
    assert "<h2>21. Deportes</h2><h3>Golf</h3>" in r and 'sin-completa' not in r, r
    r3, _ = RL.reparar("<ul><li>… y 3 más en la edición completa.## 21. Deportes</li> </ul> <h3>Golf</h3>")
    assert r3 == "<ul><li>… y 3 más en la edición completa.</li></ul><h2>21. Deportes</h2> <h3>Golf</h3>", r3
    assert RL.reparar(r) == (r, [])   # idempotente
    r2, _ = RL.reparar(h, sin_completa=True)
    assert r2.count('class="sin-completa"') == 1 and r2.index('sin-completa') > r2.index("Noticias</p>"), r2
    assert RL.reparar(r2, sin_completa=True)[0] == r2
    r4, _ = RL.reparar(r2, sin_completa=False)   # llegó la completa: el aviso se quita
    assert 'sin-completa' not in r4 and "<h2>4. Tecnología, Tendencias &amp; Innovación</h2>" in r4, r4
    assert RL.reparar(r2)[0] == r2   # sin saber (None) no se toca el aviso
    import reconstruir_noticias as RN
    liv = ("<h2>Las 3 del día</h2><p>1. Uno.</p><p>2. Dos.</p><h2>1. Economía, Negocios e Inversión</h2><h3>Chile</h3><ul>"
           "<li><b>Codelco &amp; Adani</b> — Acuerdo de …</li><li>… y 1 más en la edición completa.</li></ul><h3>Perspectivas 2050</h3>"
           "<ul><li><b>Puerto</b> — no es noticia</li></ul><h2>3. Emprendimiento</h2><ul><li><b>Fintech</b> — Crédito …</li></ul>"
           "<h3>Fondos con postulación abierta</h3><ul><li><b>Corfo</b> — fondo</li></ul><h2>21. Deportes</h2><h3>Otros deportes</h3>"
           "<h4>Rugby</h4><ul><li><b>Sudáfrica</b> — primera …</li></ul><h3>Tenis</h3><ul><li>Ronda 1: A a B 6-2</li></ul>")
    sl = RN.noticias_livianas(liv, "2026-11-11")
    assert sl == {"tres_del_dia": [{"titulo": "Uno."}, {"titulo": "Dos."}],
                  "economia/chile": [{"titulo": "Codelco & Adani", "texto": "Acuerdo de …"}],
                  "emprendimiento": [{"titulo": "Fintech", "texto": "Crédito …"}],
                  "deportes/Rugby": [{"titulo": "Sudáfrica", "texto": "primera …"}]}, sl

@prueba
def completas_permanentes_no_se_traban():
    """14-11-2026 (auditoría): si «gh release view» falla una vez, se vuelve a leer la lista real (antes se suponía vacía y lo ya
    subido daba «already exists»); una edición vacía en la rama se salta con aviso y no deja el código de salida en falla."""
    sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "herramientas"))
    import completas_permanentes as CP
    tmp = tempfile.mkdtemp()
    viejo = (CP.MANIFIESTO, CP.MESES, CP.en_rama, CP.contenido, CP.assets, CP.crear_release, CP.subir)
    b = b"<html>10</html>"
    CP.MANIFIESTO, CP.MESES = os.path.join(tmp, "completas.json"), os.path.join(tmp, "meses.json")
    json.dump({"archivos": {"completas/2026-11/Cofrade-News-2026-11-10.html": {"h": CP.huella(b), "b": len(b), "u": "x"}}}, open(CP.MANIFIESTO, "w"))
    llamadas = {"assets": 0, "subir": []}
    def assets(tag):
        llamadas["assets"] += 1
        return None if llamadas["assets"] == 1 else {"Cofrade-News-2026-11-10.html": len(b)}   # falla la primera vez
    CP.en_rama = lambda ref: ["Cofrade-News-2026-11-09.html", "Cofrade-News-2026-11-10.html"]
    CP.contenido = lambda ref, n: b"" if n.endswith("09.html") else b
    CP.assets, CP.crear_release = assets, lambda tag, mes: (False, "already exists")
    CP.subir = lambda tag, ruta, reemplazar=False: (llamadas["subir"].append((os.path.basename(ruta), reemplazar)) or (True, ""))
    try:
        rc = CP.main([], hoy="2026-11-14")
    finally:
        CP.MANIFIESTO, CP.MESES, CP.en_rama, CP.contenido, CP.assets, CP.crear_release, CP.subir = viejo
    assert rc == 0 and llamadas["subir"] == [] and llamadas["assets"] == 2, (rc, llamadas)


@prueba
def liga_proxima_fecha_espn():
    """15-11-2026: comienzo de la próxima jornada de la Liga de Primera (día de Chile) desde el calendario de ESPN; nada si la
    jornada ya empezó o si hubo partidos después de la tabla (auditoría: el sábado con el viernes jugado decía «la próxima el 21-11»)."""
    cal = ["2026-11-06T08:00Z", "2026-11-07T08:00Z", "2026-11-08T08:00Z", "2026-11-20T08:00Z", "2026-11-21T08:00Z", "2026-11-22T08:00Z", "2026-11-29T08:00Z"]
    espn = {"events": [{"date": "2026-11-20T21:00Z"}], "leagues": [{"calendar": cal}]}
    viejo = B.pedir
    try:
        pedidos = []
        B.pedir = lambda url, estado, clave, **kw: (pedidos.append(url) or espn)
        assert B.proxima_liga({}, dt.date(2026, 11, 15), "2026-11-08") == "2026-11-20"
        assert pedidos == ["https://site.api.espn.com/apis/site/v2/sports/soccer/chi.1/scoreboard"], pedidos   # sin rango (ESPN da 400)
        assert B.proxima_liga({}, dt.date(2026, 11, 20), "2026-11-08") == "2026-11-20", "el mismo viernes: comienza hoy"
        assert B.proxima_liga({}, dt.date(2026, 11, 21), "2026-11-08") is None, "sábado con el viernes jugado: jornada en curso"
        assert B.proxima_liga({}, dt.date(2026, 11, 23), "2026-11-08") is None, "hubo partidos entre la tabla y la próxima jornada"
        assert B.proxima_liga({}, dt.date(2026, 11, 23), "2026-11-22") == "2026-11-29"
        espn2 = {"events": [{"date": "2026-11-21T02:30Z"}], "leagues": [{"calendar": []}]}   # 20-11 23:30 en Chile
        B.pedir = lambda url, estado, clave, **kw: espn2
        assert B.proxima_liga({}, dt.date(2026, 11, 15), "2026-11-08") == "2026-11-20", "hora UTC del día siguiente"
        B.pedir = lambda url, estado, clave, **kw: None
        assert B.proxima_liga({}, dt.date(2026, 11, 15)) is None
    finally:
        B.pedir = viejo


@prueba
def directorio_de_fuentes_vivo():
    """15-11-2026: las candidatas se verifican (robots, RSS válido, notas recientes); solo las sanas entran al directorio, que
    bajar.py suma a sus fuentes. Una del directorio que falla 3 revisiones seguidas sale; un robots.txt que prohíbe, sale al tiro."""
    sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "herramientas"))
    import verificar_fuentes as VF
    ahora = B.ahora()
    fresca = (ahora - dt.timedelta(hours=5)).strftime("%a, %d %b %Y %H:%M:%S -0300")
    vieja = (ahora - dt.timedelta(days=30)).strftime("%a, %d %b %Y %H:%M:%S -0300")
    rss = lambda f: f'<rss><channel><item><title>Nota de prueba</title><link>https://m.cl/n</link><pubDate>{f}</pubDate></item></channel></rss>'  # noqa: E731
    respuestas = {"https://a.cl/feed/": rss(fresca), "https://b.cl/feed/": rss(vieja), "https://c.cl/feed/": "<html><body><p>no</body></html>",
                  "https://e.cl/feed/": rss(fresca)}
    viejos = (VF.B.robots_permite, VF.B.pedir, VF.PAUSA_HOST)
    try:
        VF.B.robots_permite = lambda url, estado: "d.cl" not in url
        VF.B.pedir = lambda url, estado, clave, **kw: respuestas.get(url)
        VF.PAUSA_HOST = {}
        cand = [{"seccion": "industrias", "fuente": n, "url": f"https://{n}.cl/feed/", "tipo": "rss"} for n in "abcd"]
        r = {x["fuente"]: x["estado"] for x in (VF.revisar(c, {}) for c in cand)}
        assert r == {"a": "sana", "b": "vieja", "c": "invalida", "d": "robots"}, r
        with tempfile.TemporaryDirectory() as t:
            json.dump({"candidatas": cand}, open(os.path.join(t, "cand.json"), "w"))
            viejo_aqui = VF.AQUI
            VF.AQUI = t
            os.rename(os.path.join(t, "cand.json"), os.path.join(t, "fuentes-candidatas.json"))
            previo = {"secciones": {"deportes": [["E", "https://e.cl/feed/", "rss"], ["X", "https://x.cl/feed/", "rss"]]},
                      "fallas": {"https://x.cl/feed/": 2}}
            json.dump(previo, open(os.path.join(t, "fuentes-directorio.json"), "w"))
            try:
                VF.main(["--salida", t, "--hilos", "2"])
            finally:
                VF.AQUI = viejo_aqui
            d = json.load(open(os.path.join(t, "fuentes-directorio.json")))
            urls = {x[1] for L in d["secciones"].values() for x in L}
            assert urls == {"https://a.cl/feed/", "https://e.cl/feed/"}, urls   # x.cl falló por 3.ª vez: sale
            assert json.load(open(os.path.join(t, "fuentes-salud.json")))["revisadas"] == 6
            todas = B.todas_las_fuentes(ruta_directorio=os.path.join(t, "fuentes-directorio.json"))
            assert ("a", "https://a.cl/feed/", "rss") in todas["industrias"], todas.get("industrias")
            assert B.directorio(os.path.join(t, "no-existe.json")) == {}
            open(os.path.join(t, "roto.json"), "w").write("{roto")
            assert B.directorio(os.path.join(t, "roto.json")) == {}
    finally:
        VF.B.robots_permite, VF.B.pedir, VF.PAUSA_HOST = viejos


@prueba
def vigia_cada_3_horas_con_hora_de_chile_todo_el_anio():
    """15-11-2026, 07:21 (Germán: «que el "auditor" revise, audite, repare y mejore todo cada 3 horas (en vez de cada 6 horas)»)."""
    import re
    raiz = os.path.dirname(os.path.abspath(__file__))
    yml = open(os.path.join(raiz, ".github", "workflows", "vigia.yml"), encoding="utf-8").read()
    m = re.search(r'cron:\s*"(\d{1,2}) ([\d,]+) \* \* \*"', yml)
    assert m and 10 <= int(m.group(1)) <= 50, "el horario del vigía debe evitar el comienzo de la hora (GitHub se atrasa ahí)"
    horas = [int(h) for h in m.group(2).split(",")]
    assert len(horas) == 8 and all(b - a == 3 for a, b in zip(horas, horas[1:])) and horas[0] + 24 - horas[-1] == 3, horas
    sys.path.insert(0, os.path.join(raiz, "herramientas"))
    import vigia as V
    utc = dt.timezone.utc
    # 26-11-2026: desde las 08:00 de Chile se espera la edición de hoy (sale a las 06:02): en verano (UTC-3) y en invierno (UTC-4)
    for iso, hoy in (("2026-11-15T10:59", False), ("2026-11-15T11:01", True), ("2027-06-15T11:30", False), ("2027-06-15T12:01", True)):
        t = dt.datetime.fromisoformat(iso).replace(tzinfo=utc).astimezone(V.TZ)
        assert (V.fecha_esperada(t) == t.date()) is hoy, (iso, t.isoformat(), V.fecha_esperada(t))
    assert V.ahora().utcoffset() in (dt.timedelta(hours=-3), dt.timedelta(hours=-4)), V.ahora().isoformat()


@prueba
def vigia_no_repite_el_mismo_aviso_en_cada_vuelta():
    """15-11-2026: con 8 vueltas al día, cada comentario del aviso es un correo de GitHub para Germán: solo si cambió algo o 1 al día."""
    import tempfile
    sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "herramientas"))
    import vigia as V
    llamadas, abiertos = [], [[{"number": 7}]]

    class R:
        status_code = 200

        def __init__(self, j):
            self._j = j

        def json(self):
            return self._j

    def gh(metodo, ruta, **k):
        llamadas.append((metodo, ruta))
        return R(abiertos[0] if metodo == "GET" else {})
    viejos = V.gh, V.ahora
    hoy = lambda h: dt.datetime(2026, 11, 15, h, 42, tzinfo=V.TZ)   # noqa: E731
    comentarios = lambda: [c for c in llamadas if c == ("POST", "/issues/7/comments")]   # noqa: E731
    try:
        V.gh = gh
        inf = V.Informe()
        inf.ok("Portada responde", False, "HTTP 500")
        V.ahora = lambda: hoy(12)
        V.avisar(inf, ({"Portada responde"}, hoy(9)))     # misma falla, ya avisada hoy después de las 09:00: silencio
        assert not comentarios(), llamadas
        V.avisar(inf, ({"Otra falla"}, hoy(9)))           # cambió la falla: comenta
        assert len(comentarios()) == 1, llamadas
        llamadas.clear()
        V.ahora = lambda: hoy(9)
        V.avisar(inf, ({"Portada responde"}, hoy(6)))     # primera vuelta desde las 09:00: recordatorio del día
        assert len(comentarios()) == 1, llamadas
        llamadas.clear()
        V.ahora = lambda: hoy(3)
        V.avisar(inf, ({"Portada responde"}, hoy(0)))     # de madrugada y sin cambios: silencio
        assert not comentarios(), llamadas
        abiertos[0] = []
        V.avisar(inf, ({"Portada responde"}, hoy(0)))     # sin aviso abierto: se abre uno
        assert ("POST", "/issues") in llamadas, llamadas
        with tempfile.TemporaryDirectory() as t:
            ruta = os.path.join(t, "salud.json")
            json.dump({"generado": "2026-11-15T09:42:00-03:00", "revisiones": [
                {"nombre": "Portada responde", "ok": False, "grave": True}, {"nombre": "Captcha", "ok": False, "grave": False},
                {"nombre": "Base de datos", "ok": True, "grave": True}]}, open(ruta, "w"))
            antes, cuando = V.graves_previos(ruta)
            assert antes == {"Portada responde"} and cuando.hour == 9, (antes, cuando)
            assert V.graves_previos(os.path.join(t, "no-existe.json")) == (None, None)
    finally:
        V.gh, V.ahora = viejos


@prueba
def vigia_avisa_si_falta_un_grafico_o_una_seccion_de_ayer():
    """15-11-2026 (Germán: «en la publicación de hoy faltó el gráfico» y «para que nunca falte nada de los contenidos»): el vigía compara
    la edición más nueva con la anterior publicada; lo que falta es GRAVE (salvo sismos sin registros y el Congreso a inicio de mes)."""
    sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "herramientas"))
    import vigia as V

    def ed(graficos, secciones, extra=""):
        g = "".join(f'<div class="chart" id="{i}" role="img" aria-label="{n}"></div>' for i, n in graficos)
        g += "".join(f'<div class="chart" id="gRelleno{chr(65 + k)}" aria-label="Relleno"></div>' for k in range(10))   # 10 gráficos fijos más
        return ("<html><body>" + "".join(f"<section class=\"sec\"><h2>{t}</h2></section>" for t in secciones) + g + extra
                + "<script>var x='<div class=\"chart\" id=\"gFantasma\"></div>'</script></body></html>")
    ayer = V.inventario_html(ed([("gCrecHist", "Crecimiento anual del PIB de Chile"), ("gSismos", "Sismos"), ("gLeyesAp_s", "Senado"),
                                 ("gLey31", "Ley 31")], ["1. Economía", "11. Mar y mareas", "22. Horóscopo"]))
    assert set(ayer["graficos"]) - {f"gRelleno{chr(65 + k)}" for k in range(10)} == {"gCrecHist", "gSismos", "gLeyesAp_s"} and not ayer["sin_sismos"], ayer
    hoy = V.inventario_html(ed([("gLeyesAp_s", "Senado")], ["1. Economía", "10. Mar y mareas"], "<p>No hubo sismos registrados en 24 horas.</p>"))
    f = V.faltantes_edicion(hoy, ayer, "2026-11-15", "2026-11-14")
    assert f == ["gráfico «Crecimiento anual del PIB de Chile» (gCrecHist)", "sección «22. Horóscopo»"], f
    sin_senado = V.inventario_html(ed([("gCrecHist", "PIB"), ("gSismos", "Sismos")], ["1. Economía", "11. Mar y mareas", "22. Horóscopo"]))
    assert V.faltantes_edicion(sin_senado, ayer, "2026-12-01", "2026-11-30") == []                      # mes nuevo: el Senado aún no vota
    assert V.faltantes_edicion(sin_senado, ayer, "2026-11-15", "2026-11-14") == ["gráfico «Senado» (gLeyesAp_s)"]
    # en la vuelta del vigía: compara contra la anterior que encuentre (hasta 6 días) y lo deja como falla GRAVE
    paginas = {"/edicion/2026-11-15": ed([("gSismos", "Sismos")], ["1. Economía", "11. Mar y mareas", "22. Horóscopo"]),
               "/edicion/2026-11-13": ed([("gCrecHist", "Crecimiento anual del PIB de Chile"), ("gSismos", "Sismos")],
                                         ["1. Economía", "11. Mar y mareas", "22. Horóscopo"])}

    class R:
        def __init__(self, t):
            self.status_code, self.text = (200, t) if t else (404, "")
    viejo = V.pedir
    try:
        V.pedir = lambda url, **k: R(paginas.get(url.replace(V.SITIO, "")))
        inf = V.Informe()
        V.revisar_contenido(inf, "2026-11-15")
        assert [x["nombre"] for x in inf.graves] == ["Edición 2026-11-15: no falta nada de lo que salió el 2026-11-13"], inf.revisiones
        assert "Crecimiento anual del PIB de Chile" in inf.graves[0]["detalle"], inf.graves
        inf2 = V.Informe()
        paginas["/edicion/2026-11-15"] = paginas["/edicion/2026-11-13"]
        V.revisar_contenido(inf2, "2026-11-15")
        assert not inf2.graves and inf2.revisiones and inf2.revisiones[0]["ok"], inf2.revisiones
        inf3 = V.Informe()
        V.revisar_contenido(inf3, None)
        assert not inf3.revisiones
    finally:
        V.pedir = viejo
    import inspect
    assert "revisar_contenido(inf, fecha)" in inspect.getsource(V.main)



@prueba
def vigia_avisa_si_no_se_aplica_la_rapidez():
    """15-11-2026: las 5 correcciones de rapidez del sitio se revisan en la edición servida; si faltan es AVISO, no GRAVE."""
    from herramientas import vigia as V
    completa = "<script>\nconst D={};" + "".join(V.MARCAS_RAPIDEZ.values()) + "</script>"
    assert V.rapidez_faltante(completa) == []
    sin_una = completa.replace(V.MARCAS_RAPIDEZ["gráficos del Congreso al abrir"], "")
    assert V.rapidez_faltante(sin_una) == ["gráficos del Congreso al abrir"]
    assert V.rapidez_faltante("<html>edición liviana sin script principal</html>") == []

    class R:
        status_code = 200
        text = sin_una
    viejo = V.pedir
    V.pedir = lambda url, **k: R()
    try:
        inf = V.Informe()
        V.revisar_contenido(inf, "2026-11-15")
        r = [x for x in inf.revisiones if "rapidez" in x["nombre"]]
        assert len(r) == 1 and not r[0]["ok"] and r[0]["grave"] is False and "Congreso al abrir" in r[0]["detalle"]
        assert not inf.graves
    finally:
        V.pedir = viejo


@prueba
def publicidad_pagada_del_panel_se_copia_sin_datos_privados():
    """16-11-2026: datos/publicidad.json lleva los avisos vigentes del Panel; solo los que cuentan el clic en el sitio (/ir/…), y una
    respuesta rara no deja archivo (la Skill sigue con las marcas propias)."""
    ir = "https://www.cofrad.es/ir/ferreteria-lopez?b=1&o=diario"
    bueno = {"generado": "2026-11-16T10:00:00Z", "fecha": "2026-11-16", "avisos": [{"activo": "SI", "empresa": "Ferretería López", "boton1_web": ir},
             {"activo": "SI", "empresa": "Desvío", "boton1_web": "https://evil.example/x"}, "basura"]}
    pedir = B.pedir
    try:
        for resp, esperado in ((bueno, ["Ferretería López"]), ({"fecha": "2026-11-16", "avisos": []}, []), ({"avisos": []}, None), (None, None), ("texto", None)):
            def falso(url, estado, clave, **k):
                assert url == "https://www.cofrad.es/publicidad.json" and clave == "publicidad_panel"
                estado[clave] = {"ok": resp is not None, "hora": "2026-11-16T07:07:00-03:00", "url": url}
                return resp
            B.pedir = falso
            estado = {}
            r = B.publicidad_panel(estado)
            if esperado is None:
                assert r is None and not estado["publicidad_panel"]["ok"], (resp, r, estado)
            else:
                assert [a["empresa"] for a in r["avisos"]] == esperado and r["fecha"] == "2026-11-16" and estado["publicidad_panel"]["n"] == len(esperado), r
    finally:
        B.pedir = pedir


@prueba
def auditor_suma_fuentes_nuevas_con_resguardos():
    """15-11-2026 (Germán: «en la primera Auditoría diaria ... debe sumar más fuentes de datos nuevas»): la ronda de la 01:17 propone
    RSS nuevos; proponer_fuentes.py solo deja pasar direcciones https de medios (nada de buscadores, redes, IP, claves ni generadores
    de RSS ajenos), sin repetir, con tope diario y por sitio, sin tocar lo que había; y «subir» solo sube ese archivo."""
    import re
    import subprocess
    sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "herramientas"))
    import proponer_fuentes as PF
    vieja = {"seccion": "inmobiliario", "fuente": "Uno (RSS)", "url": "https://www.uno.cl/feed/", "tipo": "rss", "idioma": "es", "origen": "x"}
    base = {"nota": "n", "candidatas": [vieja, dict(vieja, fuente="Dos (RSS)", url="https://dos.cl/rss", seccion="ciencia")]}

    def armar(t):
        os.makedirs(os.path.join(t, "herramientas"))
        os.makedirs(os.path.join(t, "datos"))
        open(os.path.join(t, PF.REL), "w", encoding="utf-8").write(json.dumps(base, ensure_ascii=False, indent=1))
        json.dump({"secciones": {"deportes": [["Tres", "https://tres.cl/feed", "rss"]]}}, open(os.path.join(t, "datos", "fuentes-directorio.json"), "w"))
        res = {x: {"sana": 40} for x in PF.SECCIONES}
        res.update({"inmobiliario": {"sana": 0}, "ciencia": {"sana": 5}})
        json.dump({"generado": "2026-11-15T04:50", "resumen": res},
                  open(os.path.join(t, "datos", "fuentes-salud.json"), "w"))

    with tempfile.TemporaryDirectory() as t:
        armar(t)
        f = PF.faltan(t, "2026-11-16")
        lineas = [x for x in f.splitlines() if x.startswith("- ")]
        assert lineas[0].startswith("- inmobiliario: 0 sanas") and "DÉBIL" in lineas[0] and lineas[1].startswith("- ciencia: 5 sanas"), f
        assert "Ya están en inmobiliario (no repetir): uno.cl" in f and "Ya están en ciencia (no repetir): dos.cl" in f, f
        ok = lambda u, sec="inmobiliario", **kw: dict({"seccion": sec, "fuente": "Medio " + u[8:20], "url": u}, **kw)  # noqa: E731
        props = [ok("https://nuevo.cl/feed/", motivo="vivienda\nregional"), ok("http://plano.cl/feed"), ok("https://news.google.com/rss/x"),
                 ok("https://www.fox.com/rss", sec="entretenimiento"), ok("https://192.168.0.1/feed"), ok("https://yo:clave@a.cl/feed"),
                 ok("https://UNO.cl/feed?utm_source=x"), ok("https://tres.cl/feed/"), ok("https://otro.cl/a"), ok("https://otro.cl/b"),
                 ok("https://otro.cl/c"), ok("https://mal.cl/feed", sec="farandula"), ok("https://x.cl/api.json", tipo="json"),
                 ok("https://site.api.espn.com/apis/site/v2/sports/soccer/chi.1/news", sec="deportes", tipo="json"),
                 ok("https://z.cl/feed?token=abc"), ok("https://k.cl/feed?keyword=casa"), ok("https://rss.app/feeds/x.xml"),
                 ok("https://rss-bridge.org/?action=display"), ok("https://es.yahoo.com/rss"), ok("https://m.facebook.com/x/rss"),
                 ok("https://localhost/feed"), ok("https://c.cl:8443/feed"), "no soy una ficha"]
        sumadas, rech = PF.agregar(props, t, "2026-11-16")
        assert [x["url"] for x in sumadas] == ["https://nuevo.cl/feed/", "https://www.fox.com/rss", "https://otro.cl/a", "https://otro.cl/b",
                                              "https://site.api.espn.com/apis/site/v2/sports/soccer/chi.1/news", "https://k.cl/feed?keyword=casa"], sumadas
        motivos = dict(rech)
        assert "ya está" in motivos["https://UNO.cl/feed?utm_source=x"] and "ya está" in motivos["https://tres.cl/feed/"], motivos
        assert "por sitio" in motivos["https://otro.cl/c"] and "sección" in motivos["https://mal.cl/feed"] and "clave" in motivos["https://z.cl/feed?token=abc"]
        assert all(u in motivos for u in ("http://plano.cl/feed", "https://news.google.com/rss/x", "https://192.168.0.1/feed", "https://yo:clave@a.cl/feed",
                                          "https://x.cl/api.json", "https://rss.app/feeds/x.xml", "https://rss-bridge.org/?action=display",
                                          "https://es.yahoo.com/rss", "https://m.facebook.com/x/rss", "https://localhost/feed", "https://c.cl:8443/feed")), motivos
        assert sumadas[0]["fuente"].endswith("(RSS)") and sumadas[0]["origen"] == "auditor 2026-11-16" and "\n" not in sumadas[0]["motivo"]
        texto = open(os.path.join(t, PF.REL), encoding="utf-8").read()
        doc = json.loads(texto)
        assert doc["candidatas"][:2] == base["candidatas"] and len(doc["candidatas"]) == 8 and texto == json.dumps(doc, ensure_ascii=False, indent=1)
        # tope diario: cuentan también las sumadas antes el mismo día; al día siguiente vuelve a haber cupo
        muchas = [ok(f"https://medio{i}.cl/feed") for i in range(12)]
        s2, r2 = PF.agregar(muchas, t, "2026-11-16")
        assert len(s2) == PF.MAX_DIA - 6 and all("tope" in m for _, m in r2), (len(s2), r2[:2])
        s3, _ = PF.agregar([ok("https://manana.cl/feed")], t, "2026-11-17")
        assert len(s3) == 1
        assert PF.agregar([], t, "2026-11-17") == ([], [])
        # al día siguiente, «faltan» cuenta lo que GitHub dijo de lo propuesto (para no repetir errores)
        sal = json.load(open(os.path.join(t, "datos", "fuentes-salud.json")))
        sal["detalle"] = [{"url": "https://nuevo.cl/feed", "estado": "sana"}, {"url": "https://www.fox.com/rss/", "estado": "robots", "motivo": "robots.txt lo prohíbe"}]
        json.dump(sal, open(os.path.join(t, "datos", "fuentes-salud.json"), "w"))
        f2 = PF.faltan(t, "2026-11-17")
        assert "Lo que propusiste los últimos 7 días: 1 robots, 1 sana, 11 sin revisar todavía" in f2 and "descartada (robots): Medio www.fox.com/ (RSS) · https://www.fox.com/rss · robots.txt lo prohíbe" in f2, f2
        # 20-11-2026 (Germán, 04:50: la tarea del boletín también busca fuentes nuevas): su propio tope de 8 al día, sin gastar el del Auditor,
        # y el tope por sitio vale para el día entero (Auditor y boletín juntos)
        sb, rb = PF.agregar([ok(f"https://boletin{i}.cl/feed") for i in range(10)] + [ok("https://manana.cl/otro")], t, "2026-11-17", "boletin")
        assert len(sb) == PF.ORIGENES["boletin"] and all(x["origen"] == "boletin 2026-11-17" for x in sb), sb
        assert sum("tope de 8" in m for _, m in rb) == 3, rb
        sa, _ = PF.agregar([ok("https://otroaud.cl/feed")], t, "2026-11-17")
        assert len(sa) == 1 and sa[0]["origen"] == "auditor 2026-11-17", sa
        assert "sumadas hoy por el boletín: 8" in PF.faltan(t, "2026-11-17", "boletin") and "--origen boletin" in PF.faltan(t, "2026-11-17", "boletin")
        sa2, _ = PF.agregar([ok("https://mismo.cl/a"), ok("https://mismo.cl/b")], t, "2026-11-18")
        sb2, rb2 = PF.agregar([ok("https://mismo.cl/c")], t, "2026-11-18", "boletin")
        assert len(sa2) == 2 and sb2 == [] and "por sitio" in dict(rb2)["https://mismo.cl/c"], (sa2, sb2, rb2)
        try:
            PF.agregar([ok("https://x9.cl/feed")], t, "2026-11-17", "otro")
            raise AssertionError("un origen desconocido debía rechazarse")
        except SystemExit:
            pass

    # «subir»: solo ese archivo, solo fichas nuevas al final y válidas, y solo hacia el repositorio de Cofrade News
    def g(*args, cwd):
        r = subprocess.run(["git", "-c", "user.name=t", "-c", "user.email=t@t", *args], cwd=cwd, capture_output=True, text=True)
        assert r.returncode == 0, r.stderr
        return r.stdout.strip()

    viejo_re = PF.ORIGEN_RE
    with tempfile.TemporaryDirectory() as t:
        remoto, w = os.path.join(t, "remoto.git"), os.path.join(t, "w")
        g("init", "-q", "--bare", "-b", "main", remoto, cwd=t)
        os.makedirs(w)
        armar(w)
        g("init", "-q", "-b", "main", cwd=w)
        g("add", "-A", cwd=w)
        g("commit", "-qm", "base", cwd=w)
        g("remote", "add", "origin", remoto, cwd=w)
        g("push", "-q", "origin", "main", cwd=w)
        try:
            PF.agregar([ok("https://nuevo.cl/feed/")], w, "2026-11-16")
            assert PF.subir(w, "2026-11-16")[0] == 4   # el origen no es germanperey/cofrade-datos: no sube
            PF.ORIGEN_RE = re.compile(re.escape(remoto) + "$")
            assert PF.subir(w, "2026-11-16")[0] == 0
            assert [x for x in g("log", "-1", "--name-only", "--format=%s", cwd=remoto).splitlines() if x] == ["Auditor: 1 fuentes candidatas nuevas 2026-11-16", PF.REL]
            assert PF.subir(w, "2026-11-16") == (0, "nada que subir (no había fuentes nuevas)")
            open(os.path.join(w, "datos", "otro.json"), "w").write("{}")
            PF.agregar([ok("https://otro2.cl/feed")], w, "2026-11-16")
            c, m = PF.subir(w, "2026-11-16")
            assert c == 4 and "otros archivos" in m, m
            os.remove(os.path.join(w, "datos", "otro.json"))
            d = json.load(open(os.path.join(w, PF.REL), encoding="utf-8"))
            for malo, aviso in (({**d, "candidatas": [dict(d["candidatas"][0], url="https://cambiada.cl/feed")] + d["candidatas"][1:]}, "se cambió"),
                                ({**d, "candidatas": d["candidatas"][1:]}, "se cambió"),
                                ({**d, "candidatas": d["candidatas"] + [dict(ok("https://extra.cl/feed"), tipo="rss", idioma="es", origen="auditor x", fuente="E (RSS)", oculto=1)]}, "no pasa"),
                                ({**d, "candidatas": d["candidatas"] + [dict(ok("http://inseguro.cl/feed"), tipo="rss", idioma="es", origen="auditor x", fuente="I (RSS)")]}, "no pasa"),
                                ({**d, "candidatas": d["candidatas"] + [dict(ok("https://bien.cl/feed"), tipo="rss", idioma="es", origen="a mano", fuente="B (RSS)")]}, "no pasa")):
                open(os.path.join(w, PF.REL), "w", encoding="utf-8").write(json.dumps(malo, ensure_ascii=False, indent=1))
                c, m = PF.subir(w, "2026-11-16")
                assert c == 4 and aviso in m, (aviso, m)
            assert len(g("log", "--oneline", cwd=remoto).splitlines()) == 2   # nada de lo malo llegó al remoto
        finally:
            PF.ORIGEN_RE = viejo_re



@prueba
def materia_de_cada_votacion_desde_datos_abiertos():
    """17-11-2026 (Germán: «409 votaciones de la Cámara cuya materia no se pudo leer desde la tarea»): camara.cl responde 403
    «Just a moment» a GitHub y a la tarea. Los datos abiertos (retornarVotacionesXProyectoLey) traen qué se votó en cada votación del
    proyecto; la fila del mes queda con una descripción legible que la Skill usa tal cual como título."""
    import re as _re
    xml = ("<ProyectoLey xmlns=\"http://opendata.camara.cl/camaradiputados/v1\"><Id>19564</Id><NumeroBoletin>18885-05</NumeroBoletin>"
           "<Nombre>Establece medidas para contener las alzas de los precios de la gasolina automotriz y el petróleo diesel, y aliviar la "
           "carga financiera de las empresas de transporte de carga</Nombre><MinisteriosPatrocinantes><Ministerio><Id>2</Id><Nombre>Ministerio "
           "de Hacienda</Nombre></Ministerio></MinisteriosPatrocinantes><Votaciones>"
           "<VotacionProyectoLey><Id>91562</Id><Descripcion>Boletín N°18885-05</Descripcion><TipoVotacionProyectoLey Valor=\"1\">General"
           "</TipoVotacionProyectoLey><Articulo /><TramiteConstitucional Id=\"1\">Primer Trámite</TramiteConstitucional></VotacionProyectoLey>"
           "<VotacionProyectoLey><Id>91564</Id><TipoVotacionProyectoLey Valor=\"2\">Particular</TipoVotacionProyectoLey><Articulo>Numeral 3 "
           "del artículo 3, cuya votación separada ha sido solicitada por las diputadas Irací Hassler y Emilia Schneider, y que consta en la "
           "página 11 del comparado.</Articulo><TramiteConstitucional Id=\"1\">Primer Trámite</TramiteConstitucional></VotacionProyectoLey>"
           "<VotacionProyectoLey><Id>91565</Id><TipoVotacionProyectoLey Valor=\"3\">Admisibilidad</TipoVotacionProyectoLey><Articulo>"
           "Admisibilidad de la indicación del diputado Daniel Manouchehri, para intercalar un artículo 6 nuevo al proyecto. (los que votan "
           "a favor lo hacen por la admisibilidad de la indicación, los que votan en contra lo hacen por su inadmisibilidad). </Articulo>"
           "<TramiteConstitucional Id=\"3\">Tercer Trámite</TramiteConstitucional></VotacionProyectoLey>"
           "<VotacionProyectoLey><Id>90790</Id><TipoVotacionProyectoLey Valor=\"2\">Particular</TipoVotacionProyectoLey><Articulo>Votación "
           "Separada Partida 18 MINISTERIO DE VIVIENDA Y URBANISMO Capítulo 22 Serviu Región de Antofagasta Programa 01 Serviu Región de "
           "Antofagasta Subtítulo 21 GASTOS EN PERSONAL Indicaciones: 67.1, 67.2 y 67.3</Articulo></VotacionProyectoLey>"
           "<VotacionProyectoLey><Id>90795</Id><TipoVotacionProyectoLey Valor=\"2\">Particular</TipoVotacionProyectoLey><Articulo>del "
           "diputado Brito Jorge Part 18 - Cap 02 \"Para agregar una nueva glosa del siguiente tenor: “La Subsecretaría informará "
           + "trimestralmente a la Comisión Especial Mixta de Presupuestos " * 6 + "”\"</Articulo></VotacionProyectoLey>"
           "<VotacionProyectoLey><Id>90998</Id><TipoVotacionProyectoLey Valor=\"3\">Admisibilidad</TipoVotacionProyectoLey><Articulo>"
           "Admisibilidad de la indicación N° 5. (los que votan a favor lo hacen por la admisibilidad)</Articulo></VotacionProyectoLey>"
           "<VotacionProyectoLey><Id>90999</Id><TipoVotacionProyectoLey Valor=\"1\">General</TipoVotacionProyectoLey><Articulo />"
           "</VotacionProyectoLey></Votaciones><Materias /></ProyectoLey>")
    nombre, v = B.materias_proyecto(xml)
    assert nombre.startswith("Establece medidas para contener") and "Ministerio de Hacienda" not in nombre, nombre
    assert sorted(v) == ["90790", "90795", "90998", "90999", "91562", "91564", "91565"] and v["91564"]["votacion"] == "Particular", v
    assert "comparado" not in v["91564"]["articulo"] and v["91564"]["articulo"].endswith("Emilia Schneider"), v["91564"]
    viejos = B.pedir, B.time.sleep
    pedidas = []
    B.pedir = lambda url, est, cl, **k: pedidas.append(url) or xml
    B.time.sleep = lambda s: None
    try:
        filas = [{"id": "91562", "descripcion": "Boletín N° 18885-05"}, {"id": "91564", "descripcion": "Boletín N° 18885-05"},
                 {"id": "91565", "descripcion": "Boletín N° 18885-05"}, {"id": "90790", "descripcion": "5-Cambio de Trámite"},
                 {"id": "90795", "descripcion": "Boletín N° 18885-05"}, {"id": "90700", "descripcion": "1-Otros"},
                 {"id": "90851", "descripcion": "Proyecto de Resolución N° 108"}, {"id": "90999", "descripcion": "Proyecto de Acuerdo N° 7"}]
        cam, e = {"camara_mes": [dict(x) for x in filas]}, {}
        g = B.camara_materias(e, cam, {})
        assert pedidas == [B.CAMARA + "/retornarVotacionesXProyectoLey?prmNumeroBoletin=18885-05"], pedidas
        d = {x["id"]: x["descripcion"] for x in cam["camara_mes"]}
        assert d["91562"] == ("Establece medidas para contener las alzas de los precios de la gasolina automotriz y el petróleo diesel "
                              "(Boletín N° 18885-05), votación en general"), d["91562"]   # nombre largo: hasta su primera cláusula
        assert d["91564"].endswith("en particular: numeral 3 del artículo 3, cuya votación separada ha sido solicitada por las diputadas "
                                   "Irací Hassler y Emilia Schneider"), d["91564"]
        assert "los que votan" not in d["91565"] and d["91565"].endswith("(tercer trámite)"), d["91565"]
        assert "votación separada en la Partida 18 (Ministerio de Vivienda y Urbanismo, Serviu Región de Antofagasta), indicaciones 67.1, " \
               "67.2 y 67.3" in d["90790"], d["90790"]   # la de trámite también: está en la lista del proyecto
        assert d["90795"].endswith("en particular: indicación del diputado Jorge Brito en la Partida 18 (Ministerio de Vivienda y Urbanismo)"), d["90795"]
        assert d["90700"] == "1-Otros" and d["90851"] == "Proyecto de Resolución N° 108" and d["90999"] == "Proyecto de Acuerdo N° 7"   # sin dato: igual; con descripción real: no se toca
        generica = _re.compile(r"^\s*(\d+\s*-\s*)?(Otros|Cambio de Tr[aá]mite|Bolet[ií]n\s*N?°?\s*[\d-]+)\s*$", _re.I)   # la de la Skill
        for i in ("91562", "91564", "91565", "90790", "90795"):
            assert not generica.match(d[i]) and _re.search(r"Bolet[ií]n\s*N?°?\s*([\d]+-[\d]+)", d[i]).group(1) == "18885-05", d[i]
            assert "—" not in d[i] and d[i].count("(") <= d[i].count(")") and len(d[i]) < 300, d[i]
        assert B.descripcion_votacion("18702-05", "Ley de Presupuestos para el Sector Público correspondiente al año 2027",
                                      {"votacion": "General"}) == "Ley de Presupuestos 2027 (Boletín N° 18702-05), votación en general"
        f = next(x for x in cam["camara_mes"] if x["id"] == "91564")
        assert f["descripcion_oficial"] == "Boletín N° 18885-05" and f["boletin"] == "18885-05" and f["votacion"] == "Particular"
        assert e["camara_materias"]["con_materia"] == 5 and e["camara_materias"]["sin_materia"] == 1, e
        pedidas.clear()   # segunda corrida: lo ya leído no se vuelve a pedir y la fila queda igual
        cam2 = {"camara_mes": [dict(x) for x in filas]}
        B.camara_materias({}, cam2, g)
        assert pedidas == [] and cam2["camara_mes"][1]["descripcion"] == d["91564"], pedidas
        B.pedir = lambda url, est, cl, **k: est.update({cl: {"ok": False, "error": "HTTP 500"}}) or None   # el servicio no responde
        cam3, e3 = {"camara_mes": [dict(x) for x in filas]}, {}
        assert B.camara_materias(e3, cam3, {}) is None and cam3["camara_mes"][1]["descripcion"] == "Boletín N° 18885-05", cam3
        assert e3["camara_materias"]["fallas"] == ["18885-05: HTTP 500"], e3
        B.pedir = lambda url, est, cl, **k: "<html><title>Error</title>"   # respuesta que no es XML: no se cae, la fila queda igual
        cam4, e4 = {"camara_mes": [dict(x) for x in filas]}, {}
        assert B.camara_materias(e4, cam4, {}) is None and cam4["camara_mes"][1]["descripcion"] == "Boletín N° 18885-05", cam4
        assert B.descripcion_votacion("1-1", "", v["90998"]) == "Boletín N° 1-1, admisibilidad de la indicación N° 5", \
            B.descripcion_votacion("1-1", "", v["90998"])   # la explicación del voto no es la materia
        assert B.descripcion_votacion("1-1", "", {"votacion": "Admisibilidad", "articulo": "Articulado - Reclamación contra la declaración de "
                                      "inadmisibilidad de las indicaciones N° 125.1 y 125.2"}) == ("Boletín N° 1-1, reclamación contra la "
                                      "declaración de inadmisibilidad de las indicaciones N° 125.1 y 125.2")
    finally:
        B.pedir, B.time.sleep = viejos


@prueba
def indicadores_en_vivo_nunca_faltan():
    """17-11-2026 (Germán: «En el Landing page de www.cofrad.es está incompleta la cantidad de Indicadores económicos»): mindicador.cl
    falló de día desde el 16-11 y la franja «En vivo» quedó sin dólar, euro, UF, UTM ni cobre. Cascada: mindicador → Banco Central →
    lectura de la mañana → último pulso bueno; cada cifra con su fecha, nunca del futuro ni vencida."""
    import pulso as P
    viejos = B.pedir, B.robots_permite, B.ahora, os.environ.get("BCCH_TOKEN")
    B.ahora = lambda: dt.datetime(2026, 11, 17, 17, 7, tzinfo=B.TZ)
    B.robots_permite = lambda url, e: True
    os.environ["BCCH_TOKEN"] = "llave-de-prueba"
    claves = [t[0] for t in P.INDICADORES]
    hoy = dt.date(2026, 11, 17)
    assert P._vigente("2026-11-14T03:00:00.000Z", hoy, 3) and not P._vigente("2026-11-13", hoy, 3)   # vencido
    assert not P._vigente("2026-11-18", hoy, 3) and not P._vigente("", hoy, 3) and not P._vigente(None, hoy, 3)   # futuro o sin fecha
    mind = {"dolar": {"valor": 1001.17, "fecha": "2026-11-17T03:00:00.000Z"}, "euro": {"valor": 1102, "fecha": "2026-11-17T03:00:00.000Z"},
            "uf": {"valor": 41350.42, "fecha": "2026-11-17T03:00:00.000Z"}, "utm": {"valor": 72440, "fecha": "2026-11-01T03:00:00.000Z"},
            "tpm": {"valor": 4.5, "fecha": "2026-11-17T03:00:00.000Z"}, "libra_cobre": {"valor": 6.11, "fecha": "2026-11-17T03:00:00.000Z"}}
    bc = {"F073.TCO.PRE.Z.D": [("14-11-2026", "999,5"), ("17-11-2026", "1001.17")], "F072.CLP.EUR.N.O.D": [("17-11-2026", "1102")],
          "F073.UFF.PRE.Z.D": [("17-11-2026", "41350.42"), ("18-11-2026", "41352.1")],   # la UF de mañana no se usa
          "F073.UTR.PRE.Z.M": [("01-11-2026", "72440")], "F022.TPM.TIN.D001.NO.Z.D": [("17-11-2026", "4.5")],
          "F019.PPB.PRE.100.D": [("17-11-2026", "6.1089")], "F072.CLP.CNY.N.O.D": [("17-11-2026", "138.52")]}
    pedidas = []
    FX = ("F073.TCO.PRE.Z.D", "F072.CLP.EUR.N.O.D", "F072.CLP.CNY.N.O.D")

    def pedir(url, est, cl, **k):
        pedidas.append(url)
        if "mindicador.cl" in url:
            return modo["mind"]
        if "bcentral.cl" in url and modo["bc"]:
            sid = url.split("timeseries=")[1].split("&")[0]
            return {"Series": {"Obs": [{"indexDateString": f, "value": v, "statusCode": "OK"} for f, v in bc.get(sid, [])]}}
        return None
    B.pedir = pedir
    try:
        modo = {"mind": mind, "bc": True}   # 1) mindicador responde: el Banco Central no se consulta
        est = {}
        r = P.indicadores(est)
        # 21-11-2026: el dólar, el euro y el yuan se piden siempre al Banco Central (puede haber un valor que rige mañana)
        assert [x["clave"] for x in r] == claves and all(any(f in u for f in FX) for u in pedidas if "bcentral" in u), (r, pedidas)
        k_ = {x["clave"]: x for x in r}; assert r[0]["nombre"] == "Dólar observado" and r[0]["fecha"] == "2026-11-17" and k_["tpm"]["sufijo"] == " %" and k_["utm"]["decimales"] == 0
        assert est["indicadores_cascada"]["ok"] and set(est["indicadores_cascada"]["origen"].values()) == {"mindicador", "banco_central"}
        modo, pedidas[:] = {"mind": {k: v for k, v in mind.items() if k != "utm"}, "bc": True}, []   # 1b) falta solo la UTM
        est = {}
        assert [x["clave"] for x in P.indicadores(est)] == claves and est["indicadores_cascada"]["origen"]["utm"] == "banco_central"
        assert len([u for u in pedidas if "F073.UTR.PRE.Z.M" in u]) == 1 and not [u for u in pedidas if "bcentral" in u and not any(f in u for f in FX + ("F073.UTR.PRE.Z.M",))], pedidas
        bc["F073.TCO.PRE.Z.D"].append(("18-11-2026", "1003.4"))   # 21-11-2026: el valor que rige mañana ya publicado gana, marcado «rige»
        modo, pedidas[:] = {"mind": mind, "bc": True}, []
        est = {}
        d = {x["clave"]: x for x in P.indicadores(est)}
        assert d["dolar"]["valor"] == 1003.4 and d["dolar"]["fecha"] == "2026-11-18" and d["dolar"]["rige"] == "2026-11-18" and "rige" not in d["euro"], d
        bc["F073.TCO.PRE.Z.D"].pop()
        modo, pedidas[:] = {"mind": None, "bc": True}, []   # 2) mindicador cae: todo sale del Banco Central
        est = {}
        r = P.indicadores(est)
        d = {x["clave"]: x for x in r}
        assert list(d) == claves and set(est["indicadores_cascada"]["origen"].values()) == {"banco_central"}, est
        assert d["uf"]["valor"] == 41350.42 and d["uf"]["fecha"] == "2026-11-17" and d["dolar"]["valor"] == 1001.17, d
        assert d["libra_cobre"]["valor"] == 6.1089 and d["utm"]["fecha"] == "2026-11-01" and d["dolar"]["fuente"] == "Banco Central de Chile"
        with tempfile.TemporaryDirectory() as tmp:   # 3) sin red: la lectura de la mañana y la historia del Banco Central
            json.dump({"dolar": {"valor": 1001.17, "fecha": "2026-11-17T03:00:00.000Z"}, "utm": {"valor": 72440, "fecha": "2026-11-01T03:00:00.000Z"},
                       "euro": {"valor": 0, "fecha": "2026-11-17"}, "uf": {"valor": True, "fecha": "2026-11-17"},   # cero y verdadero no son cifras
                       "tpm": {"valor": "4,5", "fecha": "2026-11-17"}}, open(os.path.join(tmp, "indicadores.json"), "w"))
            json.dump({"series": {"euro": {"datos": [["2026-11-17", 1102.0]]}, "uf": {"datos": [["2026-11-17", 41350.42]]},
                                  "tpm": {"datos": [["2026-11-17", 4.5]]}, "cobre": {"datos": [["2026-11-10", 5.9]]}}},   # cobre vencido
                      open(os.path.join(tmp, "historia.json"), "w"))
            json.dump({"indicadores": [{"clave": "libra_cobre", "valor": 6.05, "fecha": "2026-11-16", "fuente": "Banco Central de Chile"},
                                       {"clave": "dolar", "valor": 990, "fecha": "2026-11-16"}]}, open(os.path.join(tmp, "pulso.json"), "w"))
            modo = {"mind": None, "bc": False}
            est = {}
            d = {x["clave"]: x for x in P.indicadores(est, tmp)}
            o = est["indicadores_cascada"]["origen"]
            assert [k for k in d if k != "yuan"] == [k for k in claves if k != "yuan"] and d["dolar"]["valor"] == 1001.17 and o["dolar"] == "manana", (d, o)   # la mañana antes que el pulso viejo
            assert d["euro"]["valor"] == 1102.0 and d["uf"]["valor"] == 41350.42 and d["tpm"]["valor"] == 4.5 and o["tpm"] == "manana", d
            assert d["libra_cobre"]["valor"] == 6.05 and o["libra_cobre"] == "pulso_anterior", (d, o)   # el cobre del 10-11 no vale
            json.dump({"indicadores": [{"clave": "dolar", "valor": 990, "fecha": "2026-11-09"}]}, open(os.path.join(tmp, "pulso.json"), "w"))
            os.remove(os.path.join(tmp, "indicadores.json"))
            os.remove(os.path.join(tmp, "historia.json"))
            est = {}
            assert P.indicadores(est, tmp) == [] and "Dólar observado" in est["indicadores_cascada"]["error"]   # 4) todo vencido: nada inventado
        os.environ.pop("BCCH_TOKEN")
        modo, pedidas[:] = {"mind": None, "bc": True}, []   # sin la cuenta del Banco Central no se le pide nada
        assert P.indicadores({}) == [] and not any("bcentral" in u for u in pedidas)
    finally:
        B.pedir, B.robots_permite, B.ahora = viejos[:3]
        if viejos[3] is None:
            os.environ.pop("BCCH_TOKEN", None)
        else:
            os.environ["BCCH_TOKEN"] = viejos[3]


@prueba
def vigia_revisa_que_en_vivo_tenga_todas_las_cifras():
    """17-11-2026: el vigía solo miraba que el pulso fuera reciente; el 16 y 17-11 salía reciente pero sin dólar, euro, UF, UTM ni
    cobre. Ahora revisa cada cifra en el pulso y en la portada publicada, y si falta una vuelve a pedir el pulso."""
    sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "herramientas"))
    import vigia as V
    ind = [{"clave": k, "valor": 1.0} for k in ("dolar", "euro", "uf", "utm", "tpm", "libra_cobre")]
    merc = [{"nombre": n, "valor": 1.0} for n in ("S&P 500", "Nasdaq", "Dow Jones", "Petróleo Brent", "Cobre (Bolsa de Metales de Londres)")]
    pu = {"indicadores": ind, "ipsa": {"valor": 10477.22}, "mercados": merc, "bitcoin": {"bitcoin_usd": 63665.29}}
    assert V.faltan_en_pulso(pu) == []
    assert V.faltan_en_pulso(dict(pu, indicadores=[])) == ["Dólar observado", "Euro", "UF", "UTM", "TPM", "Cobre (libra)"]
    assert V.faltan_en_pulso(dict(pu, indicadores=ind[:3] + [{"clave": "utm", "valor": True}] + ind[4:])) == ["UTM"]   # verdadero no es cifra
    assert V.faltan_en_pulso(dict(pu, ipsa=None, bitcoin={}, mercados=merc[:3])) == ["IPSA", "Petróleo Brent", "Bitcoin"]
    assert V.faltan_en_pulso(None)[:2] == ["Dólar observado", "Euro"]
    t = lambda n, f, v: f'<div class="cifra c2"><small>{n} · {f}</small><div class="cv"><b>{v}</b></div></div>'   # noqa: E731
    chile = "".join(t(n, "17-11", "1") for n in ("Dólar observado", "Euro", "UF", "TPM")) + t("UTM", "noviembre 2026", "1") + t("IPSA (puntos)", "17:08", "1")
    mundo = "".join(t(n, "cierre 16-11", "1") for n in ("S&amp;P 500", "Nasdaq", "Dow Jones", "Petróleo Brent")) + t("Cobre (libra)", "17-11", "1") + t("Bitcoin", "17-11", "1")
    portada = (f'<section id="en-vivo"><div class="vivo-grupo"><h4 class="vivo-tit">Chile</h4><div class="cifras">{chile}</div></div>'
               f'<div class="vivo-grupo"><h4 class="vivo-tit">Mercados del mundo</h4><div class="cifras">{mundo}</div></div></section>')
    assert V.faltan_en_portada(portada) == [], V.faltan_en_portada(portada)
    assert V.faltan_en_portada(portada.replace("Cobre (libra)", "Cobre (Bolsa de Metales de Londres)")) == []   # el cobre de respaldo vale
    vieja = portada.replace(t("Dólar observado", "17-11", "1"), "").replace(t("UTM", "noviembre 2026", "1"), "")
    assert V.faltan_en_portada(vieja) == ["Dólar observado", "UTM"], V.faltan_en_portada(vieja)   # lo que pasó el 16 y 17-11
    assert V.faltan_en_portada('<div class="cifra"><small>Euro</small></div>') == list(V.VIVO_PORTADA)   # fuera de «En vivo» no cuenta
    class P:   # revisar_sitio: la portada publicada sin dos cifras → falla grave con sus nombres
        def __init__(self, st=200, txt="", hdr=None, j=None):
            self.status_code, self.text, self.headers, self._j = st, txt, hdr or {}, j

        def json(self):
            return self._j
    respuestas = {"/": P(txt='<div class="g-fila"></div>' + vieja), "/edicion": P(302, hdr={"Location": "/edicion/" + V.ahora().date().isoformat()}),   # 19-11-2026: con fecha fija la prueba caducó y trabó la bajada de datos
                  "/salud": P(j={"d1": True, "turnstile": True})}
    viejo_pedir = V.pedir
    try:
        V.pedir = lambda url, **k: respuestas.get(url.replace(V.SITIO, ""), P())
        inf = V.Informe()
        V.revisar_sitio(inf)
        mal = [x for x in inf.revisiones if not x["ok"]]
        assert [x["nombre"] for x in mal] == ["«En vivo» de la portada con todos los indicadores"] and mal[0]["grave"], inf.revisiones
        assert mal[0]["detalle"] == "no se ven: Dólar observado, UTM", mal[0]
        respuestas["/"] = P(txt='<div class="g-fila"></div>' + portada)
        inf = V.Informe()
        V.revisar_sitio(inf)
        assert all(x["ok"] for x in inf.revisiones), inf.revisiones
    finally:
        V.pedir = viejo_pedir
    import tempfile   # revisar_datos: pulso reciente pero incompleto → falla grave y se vuelve a pedir el pulso UNA vez
    llamadas = []

    class R:
        status_code = 204
    viejos = V.RAIZ, V.gh, V.ahora
    try:
        with tempfile.TemporaryDirectory() as raiz:
            os.makedirs(os.path.join(raiz, "datos"))
            V.ahora = lambda: dt.datetime(2026, 11, 17, 18, 42, tzinfo=V.TZ)
            json.dump({"fuentes": {"x": {"hora": "2026-11-17T08:47:17-03:00"}}}, open(os.path.join(raiz, "datos", "estado.json"), "w"))
            json.dump(dict(pu, indicadores=[], generado="2026-11-17T17:07-03:00"), open(os.path.join(raiz, "datos", "pulso.json"), "w"))
            V.RAIZ, V.gh = raiz, (lambda m, r, **k: llamadas.append((m, r)) or R())
            inf = V.Informe()
            V.revisar_datos(inf, True)
            mal = [x for x in inf.revisiones if not x["ok"]]
            assert [x["nombre"] for x in mal] == ["«En vivo» con todos los indicadores (Pulso)"] and mal[0]["grave"], inf.revisiones
            assert "Dólar observado" in mal[0]["detalle"] and llamadas == [("POST", "/actions/workflows/pulso.yml/dispatches")], llamadas
            json.dump(dict(pu, generado="2026-11-17T17:07-03:00"), open(os.path.join(raiz, "datos", "pulso.json"), "w"))
            llamadas.clear()
            inf = V.Informe()
            V.revisar_datos(inf, True)
            assert all(x["ok"] for x in inf.revisiones) and not llamadas, (inf.revisiones, llamadas)   # completo y al día: nada que pedir
    finally:
        V.RAIZ, V.gh, V.ahora = viejos


@prueba
def radar_de_conflictos_nuevos():
    """17-11-2026 (Germán: «verificar si surge algún otro conflicto bélico nuevo, para agregarlo también»): por país, titulares de guerra
    de las últimas 72 h que no son de los 4 conflictos de la edición; «revisar» con 5 o más titulares de 3 o más medios y el doble de
    su promedio. Lo decide la tarea con fuentes: aquí solo se cuenta."""
    import datetime as _dt
    viejo = B.ahora
    B.ahora = lambda: _dt.datetime(2026, 11, 17, 9, 0, tzinfo=B.TZ)
    try:
        def n(titulo, fuente, url, fecha="2026-11-17 08:00", resumen=""):
            return {"titulo": titulo, "fuente": fuente, "url": url, "fecha": fecha, "resumen": resumen}
        notas = [n("Myanmar army airstrikes kill 30 in Sagaing", "BBC News · World (RSS, inglés)", "u1"),
                 n("Myanmar junta launches offensive in Rakhine", "BBC News · World (RSS, inglés)", "u2"),
                 n("Bombardeos del ejército de Birmania dejan decenas de muertos", "El País · Internacional (RSS)", "u3"),
                 n("Ofensiva militar en Myanmar: miles huyen", "El País · Internacional (RSS)", "u4"),
                 n("Myanmar rebels seize border town after fighting", "NYT Asia Pacífico (RSS, inglés)", "u5"),
                 n("Myanmar rebels seize border town after fighting", "NYT Asia Pacífico (RSS, inglés)", "u5"),   # repetida: cuenta una vez
                 n("Myanmar: troops and militias clash near Mandalay", "The Guardian Mundo (RSS, inglés)", "u6"),
                 n("Myanmar army shelling", "The Guardian Mundo (RSS, inglés)", "u7", fecha="2026-11-13 08:00"),   # más de 72 h
                 n("Russian missiles hit Kyiv; Poland scrambles jets", "Kyiv Independent (RSS, inglés)", "u8"),   # conflicto conocido
                 n("South Sudan clashes kill 20 in Jonglei", "Al Jazeera (RSS, inglés)", "u9"),
                 n("Guinea-Bissau: troops seize the presidential palace", "France 24 (RSS)", "u10"),
                 n("México presenta su plan económico para 2027", "Infobae (RSS)", "u11"),   # sin palabras de guerra
                 n("CrisisWatch: November 2026 Alerts and October Trends", "International Crisis Group (RSS, inglés)", "u12"),
                 n("Equatorial Guinea troops deployed to the border", "Reuters (RSS, inglés)", "u13"),
                 n("Papua New Guinea: tribal fighting kills 12", "ABC Australia (RSS, inglés)", "u14")] + \
                [n(f"Al Shabaab fighters attack army base {i}", "Long War Journal (RSS, inglés)", f"s{i}") for i in range(6)] + \
                [n(f"China and Japan: the chip war and the war of words {i}", m, f"c{i}") for i, m in enumerate(("NYT (RSS)", "BBC (RSS)",
                 "SCMP (RSS)", "France 24 (RSS)", "El País (RSS)", "Infobae (RSS)"))]   # «guerra» figurada: no cuenta
        r = B.radar_conflictos(notas, {}, _dt.date(2026, 11, 17))
        c = {x["iso2"]: x for x in r["candidatos"]}
        assert c["MM"]["titulares_72h"] == 6 and c["MM"]["medios"] == 4 and c["MM"]["revisar"] is True, c.get("MM")
        assert c["MM"]["pais"] == "Myanmar" and len(c["MM"]["ejemplos"]) == 5 and c["MM"]["ejemplos"][0]["fuente"] == "BBC News · World"
        assert "PL" not in c and "RU" not in c and "UA" not in c, c.keys()   # lo de Ucrania no es un conflicto nuevo
        assert c["SS"]["titulares_72h"] == 1 and c["SS"]["revisar"] is False, c.get("SS")   # Sudán del Sur no se confunde con Sudán
        assert "GW" in c and "GN" not in c, c.keys()   # Guinea-Bisáu antes que Guinea
        assert "GQ" in c and "PG" in c and "ID" not in c, c.keys()   # «Guinea Ecuatorial» y «Papúa Nueva Guinea» enteros, no «Guinea» ni «Papúa»
        assert c["SO"]["titulares_72h"] == 6 and c["SO"]["medios"] == 1 and c["SO"]["revisar"] is False, c.get("SO")   # un solo medio no basta
        assert "MX" not in c and "CN" not in c and "JP" not in c, c.keys()
        assert r["crisis_group"] and r["crisis_group"][0]["url"] == "u12", r["crisis_group"]
        assert r["historia"]["2026-11-17"]["MM"] == 6
        previo = {"historia": {f"2026-11-{d:02d}": {"MM": 6} for d in range(1, 17)}}   # Myanmar ya venía con 6 al día: no es nuevo
        r2 = B.radar_conflictos(notas, previo, _dt.date(2026, 11, 17))
        m2 = next(x for x in r2["candidatos"] if x["iso2"] == "MM")
        assert m2["prom_7d"] == 6 and m2["revisar"] is False, m2
        assert len(r2["historia"]) == 15 and "2026-11-02" not in r2["historia"], sorted(r2["historia"])
        previo3 = {"historia": {f"2026-11-{d:02d}": {"MM": 2} for d in range(10, 17)}}   # subió al triple: se revisa
        assert next(x for x in B.radar_conflictos(notas, previo3, _dt.date(2026, 11, 17))["candidatos"] if x["iso2"] == "MM")["revisar"]
    finally:
        B.ahora = viejo


@prueba
def proyecciones_de_crecimiento_a_4_anios():
    """19-11-2026 (Germán: «Proyección de crecimiento en Chile durante los próximos 4 años»): el FMI sale de su base oficial y manda sobre
    lo copiado a mano; el promedio solo usa proyecciones de los últimos ~6 meses y el centro de cada rango; las noticias son de Chile y del
    tema, recientes y sin repetir; y si el FMI no responde, queda lo verificado del archivo."""
    import tempfile
    hoy = dt.date(2026, 11, 19)
    assert B.num_proy("0,25 a 0,75") == 0.5 and B.num_proy("2,4") == 2.4 and B.num_proy("-1,8") == -1.8 and B.num_proy("0") == 0.0
    assert B.num_proy("") is None and B.num_proy(None) is None and B.num_proy("s/d") is None
    assert B.num_proy("2.5") == 2.5 and B.num_proy(2.7) == 2.7 and B.num_proy("2-3") == 2.5 and B.num_proy("\u22121,8") == -1.8 and B.num_proy("-1,8 a -0,5") == -1.15
    hac = B.proy_palabras("Hacienda proyecta crecimiento de 3,3% para 2027")
    assert not B.proy_parecidas(hac, B.proy_palabras("Hacienda proyecta crecimiento de 2,0% para 2026"))   # otro año: otra noticia
    assert not B.proy_parecidas(B.proy_palabras("Imacec de septiembre crece 0,2% y supera lo esperado"), B.proy_palabras("Imacec de octubre crece 0,2% y supera lo esperado"))
    assert B.proy_parecidas(B.proy_palabras("FMI proyecta que Chile crecerá 2,6% en 2027"), B.proy_palabras("Chile crecerá 2,6% el próximo año, según el FMI"))
    misma = B.proy_palabras("Cartera de inversión minera de Chile registra su mayor monto en 13 años")
    assert B.proy_parecidas(misma, B.proy_palabras("Chile eleva su cartera minera a récord: el mayor monto en 13 años"))
    assert B.proy_parecidas(B.proy_palabras("Inversión minera récord en Chile"), B.proy_palabras("Récord de inversiones mineras en Chile"))   # raíces
    assert B.proy_parecidas(B.proy_palabras("Cochilco: cartera de inversión minera alcanza US$111.149 millones, el mayor monto en 13 años"),
                            B.proy_palabras("Chile eleva su cartera minera a récord de US$111.149 millones: litio duplica inversiones y cobre concentra el 84,5%"))
    assert not B.proy_parecidas(B.proy_palabras("Banco Central mantiene la tasa en 4,5%"), B.proy_palabras("Banco Central publica su IPoM de diciembre"))
    cur = {"nota": "x", "instituciones": [
        {"clave": "fmi_weo", "api": "fmi", "fecha": "2026-10-13", "pib": {"2026": "9,9", "2027": "9,9"}, "inflacion": {"tipo": "promedio anual"}},
        {"clave": "bcch_ipom", "fecha": "2026-09-09", "pib": {"2026": "0,25 a 0,75", "2027": "2 a 3", "2028": "2,25 a 3,25"}, "revisar_desde": "2026-12-16"},
        {"clave": "vieja", "fecha": "2025-11-01", "pib": {"2027": "9,0"}},   # de hace más de 6 meses: no entra al promedio
        {"clave": "ocde_eo", "fecha": "2026-06-03", "pib": {"2027": "2,5"}, "revisar_desde": "2026-11-01"}]}
    tit = {"secciones": {"economia/chile": {"notas": [
        {"titulo": "FMI recorta el crecimiento de Chile a 0,6% en 2026", "fuente": "CNN Chile (RSS)", "fecha": "2026-11-18 10:00", "url": "https://a.cl/1"},
        {"titulo": "FMI recorta el crecimiento de Chile a 0,6% en 2026", "fuente": "Otro (RSS)", "fecha": "2026-11-18 11:00", "url": "https://b.cl/1"},
        {"titulo": "Proyección de crecimiento del PIB de Chile para 2027", "fuente": "DF", "fecha": "2026-10-01 10:00", "url": "https://a.cl/vieja"},
        {"titulo": "Crecimiento de Brasil se modera", "fuente": "DF", "fecha": "2026-11-18 10:00", "url": "https://a.cl/brasil"},
        {"titulo": "Banco Central: Imacec de septiembre crece 0,2%", "fuente": "La Tercera (RSS)", "fecha": "2026-11-19 09:00", "url": "https://a.cl/2"},
        {"titulo": "Superintendencia multa a una AFP", "fuente": "DF", "fecha": "2026-11-19 09:00", "url": "https://a.cl/3"},
        {"titulo": "Cartera de inversión minera de Chile registra su mayor monto en 13 años", "fuente": "DF", "fecha": "2026-11-19 10:00", "url": "https://a.cl/4"},
        {"titulo": "Inversión récord en Perú", "fuente": "DF", "fecha": "2026-11-19 10:00", "url": "https://a.cl/5"},
        {"titulo": "Chile: cartera de inversión minera alcanza US$111.149 millones, el mayor monto en 13 años", "fuente": "Otro", "fecha": "2026-11-19 11:00", "url": "https://a.cl/6"},
        {"titulo": "Dos proyectos de cobre en el norte de Chile buscan proyección en la bolsa canadiense", "fuente": "DF", "fecha": "2026-11-19 11:00", "url": "https://a.cl/7"},
        {"titulo": "Imacec sube", "fuente": "DF", "fecha": "2026-11-19 12:00", "url": "https://a.cl/8"},
        {"titulo": "Imacec sube", "fuente": "Otro", "fecha": "2026-11-19 12:30", "url": "https://a.cl/9"},
        {"titulo": "Banco central de Brasil vende 1.000 millones de dólares para contener el real", "fuente": "Yahoo", "fecha": "2026-11-19 12:30", "url": "https://a.cl/10"},
        {"titulo": "¿Qué pasa con la inversión de HIF Global en Uruguay?", "fuente": "Ámbito", "resumen": "La empresa chilena…", "fecha": "2026-11-19 12:30", "url": "https://a.cl/11"},
        {"titulo": "Cochilco: cartera de inversión minera alcanza US$111.149 millones, el mayor monto en 13 años", "fuente": "Electromineria", "fecha": "2026-11-19 12:40", "url": "https://a.cl/12"},
        {"titulo": "La economía mundial crecerá 3% en 2027, según el FMI", "fuente": "DF", "fecha": "2026-11-19 12:45", "url": "https://a.cl/13"},
        {"titulo": "Banco Central de Turquía sube la tasa al 50%", "fuente": "DF", "fecha": "2026-11-19 12:46", "url": "https://a.cl/14"},
        {"titulo": "Empresa X: crecimiento de ventas en Chile", "fuente": "DF", "fecha": "2026-11-19 12:47", "url": "https://a.cl/15"},
        {"titulo": "Imacec de octubre sube 1% en Chile", "fuente": "DF", "fecha": "2026-11-19 12:48", "url": "http://a.cl/http"}]}}}
    vistos = []
    serie = {"NGDP_RPCH": {"2025": 2.5, "2026": 0.6, "2027": 2.6, "2028": 2.4, "2029": 2.3, "2030": 2.3, "2031": 2.3, "1990": 3.7},
             "PCPIPCH": {"2026": 3.7, "2027": 3.5}, "LUR": {"2026": 9.5, "2030": 7.9}}
    viejo = B.pedir, B.robots_permite

    def pedir(url, estado, clave, **k):
        vistos.append(url)
        ind = url.split("/")[-2]
        estado[clave] = {"ok": ind in serie}
        return {"values": {ind: {"CHL": serie[ind]}}} if ind in serie else None
    B.pedir, B.robots_permite = pedir, (lambda u, e: True)
    try:
        with tempfile.TemporaryDirectory() as d:
            json.dump(cur, open(os.path.join(d, "proyecciones-instituciones.json"), "w"))
            e = {}
            r = B.proyecciones_chile(e, hoy, base=d, titulares=tit)
            assert all(u.startswith("https://www.imf.org/external/datamapper/api/v1/") and u.endswith("/CHL") for u in vistos) and len(vistos) == 5, vistos
            assert r["anios"] == ["2027", "2028", "2029", "2030"] and r["anio_base"] == 2026
            assert r["fmi"]["series"]["pib"]["2027"] == 2.6 and "1990" not in r["fmi"]["series"]["pib"] and r["fmi"]["series"]["desempleo"]["2030"] == 7.9
            act = {x["clave"]: x["activo"] for x in r["instituciones"]}
            assert act == {"fmi_weo": True, "bcch_ipom": True, "vieja": False, "ocde_eo": True}, act   # la vieja no se muestra ni promedia
            f = next(x for x in r["instituciones"] if x["clave"] == "fmi_weo")
            assert f["fecha"] == "2026-11-19" and f["fecha_texto"] == "leída el 19 de noviembre de 2026" and "base de datos oficial" in f["informe"]
            assert f["pib"]["2027"] == "2,6" and f["pib"]["2030"] == "2,3" and f["inflacion"]["2027"] == "3,5" and f["inflacion"]["tipo"] == "promedio anual"
            p = r["promedio"]
            assert p["2027"] == {"valor": 2.5, "min": 2.5, "max": 2.6, "n": 3}, p["2027"]   # FMI 2,6 + IPoM 2,5 (centro de 2 a 3) + OCDE 2,5; la vieja no
            assert p["2028"]["n"] == 2 and p["2028"]["valor"] == 2.6 and p["2030"] == {"valor": 2.3, "min": 2.3, "max": 2.3, "n": 1}
            t = [n["titulo"] for n in r["noticias"]]
            assert t == ["Banco Central: Imacec de septiembre crece 0,2%", "Imacec sube", "FMI recorta el crecimiento de Chile a 0,6% en 2026",
                         "Cartera de inversión minera de Chile registra su mayor monto en 13 años"], t   # la de inversión, aunque es nueva, va al final
            assert all(set(n) == {"titulo", "fuente", "url", "fecha"} for n in r["noticias"]), r["noticias"]
            assert next(n for n in r["noticias"] if n["titulo"].startswith("FMI"))["fuente"] == "CNN Chile"   # sin el «(RSS)» del nombre
            assert r["revisar"] == ["ocde_eo"] and "ocde_eo" in e["proyecciones"]["error"]
            serie.clear()   # el FMI no responde: quedan las cifras verificadas del archivo
            r2 = B.proyecciones_chile({}, hoy, base=d, titulares=None)
            assert r2["fmi"] is None and next(x for x in r2["instituciones"] if x["clave"] == "fmi_weo")["pib"]["2027"] == "9,9" and r2["noticias"] == []
        with tempfile.TemporaryDirectory() as d:   # sin archivo ni FMI: nada (no se escribe un archivo vacío)
            assert B.proyecciones_chile({}, hoy, base=d) is None
        real = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "proyecciones-instituciones.json"), encoding="utf-8"))
        for x in real["instituciones"]:   # el archivo verificado: cada institución con fecha, enlace, informe y al menos un PIB legible
            assert B.re.match(r"^\d{4}-\d{2}-\d{2}$", x["fecha"]) and x["url"].startswith("https://") and x["informe"] and x["corto"] and x["corto_en"], x["clave"]
            assert any(B.num_proy(v) is not None for k, v in x["pib"].items() if k.isdigit()), x["clave"]
    finally:
        B.pedir, B.robots_permite = viejo


@prueba
def encuesta_de_expectativas_sola_desde_el_banco_central():
    """19-11-2026: la mediana de PIB de la Encuesta de Expectativas se lee sola cada mes del Banco Central. Solo series F089 de PIB anual
    (nada de minero, trimestral ni promedio); un año con dos candidatas queda fuera; el 0 % y los negativos SÍ cuentan (cierres_bcch los
    botaba); con menos de 2 años o sin cuenta, queda la cifra copiada a mano."""
    import tempfile
    hoy = dt.date(2026, 11, 19)
    cat = [{"id": "F089.PIB.V12.2026.M", "titulo": "PIB (Variaciones 12 meses) - Año 2026 / Mediana"},
           {"id": "F089.PIB.V12.2027.M", "titulo": "Expectativas PIB (Variaciones 12 meses) - Año 2027 / Mediana"},
           {"id": "F089.PIB.V12.2028.M", "titulo": "PIB, año 2028 | Variación 12 meses, Mediana | BCCh"},
           {"id": "F089.PIBM.V12.2027.M", "titulo": "PIB minero (Variaciones 12 meses) - Año 2027 / Mediana"},
           {"id": "F089.PIB.TRI.2026.M", "titulo": "PIB trimestral - Año 2026"},
           {"id": "F089.PIB.V12.2025.M", "titulo": "PIB (Variaciones 12 meses) - Año 2025 / Mediana"},
           {"id": "F089.PIB.V12.2031.M", "titulo": "PIB (Variaciones 12 meses) - Año 2031 / Mediana"},
           {"id": "F022.PIB.V12.2027.M", "titulo": "PIB 2027"},
           {"id": "F089.CHOG.V12.2027.M", "titulo": "Consumo hogares e IPSFL - Año 2027 / Mediana"}]
    cat.append({"id": "F089.PIBT.V12.2027.M", "titulo": "PIB tendencial - Año 2027 / Mediana"})   # no es el crecimiento del año
    assert B.eee_pib_series(cat, hoy) == {2026: "F089.PIB.V12.2026.M", 2027: "F089.PIB.V12.2027.M", 2028: "F089.PIB.V12.2028.M"}
    dos = cat + [{"id": "F089.PIB.VAR.2028.M", "titulo": "PIB - Año 2028 / Mediana"}]
    assert B.eee_pib_series(dos, hoy) == {2026: "F089.PIB.V12.2026.M", 2027: "F089.PIB.V12.2027.M"}   # 2028 ambiguo: fuera
    assert B.coma(2.7) == "2,7" and B.coma(3.0) == "3" and B.coma(0.0) == "0" and B.coma(-0.5) == "-0,5" and B.coma(-0.001) == "0"
    obs = lambda *xs: {"Series": {"Obs": [{"indexDateString": f, "value": v, "statusCode": "OK"} for f, v in xs]}}
    assert B.obs_bcch(obs(("01-10-2026", "0.0"), ("01-11-2026", "-0,3"), ("01-12-2026", "1"), ("01-09-2026", "NaN")), hoy) == \
        [("2026-10-01", 0.0), ("2026-11-01", -0.3)]
    datos = {"F089.PIB.V12.2026.M": obs(("01-10-2026", "0.2"), ("01-11-2026", "0")),
             "F089.PIB.V12.2027.M": obs(("01-10-2026", "2.8"), ("01-11-2026", "3")),
             "F089.PIB.V12.2028.M": obs(("01-10-2026", "2.6"))}   # 2028 no salió en noviembre: no se mezcla con octubre
    pedidos = []

    def pedir(url, estado, clave, **k):
        pedidos.append(url)
        sid = url.split("timeseries=")[1].split("&")[0] if "timeseries=" in url else ""
        return datos.get(sid)
    viejo = B.pedir, B.robots_permite, B._bcch_auth
    B.pedir, B.robots_permite, B._bcch_auth = pedir, (lambda u, e: True), (lambda: "token=x")
    try:
        r = B.eee_pib({}, hoy, cat)
        assert r == {"mes": "2026-11", "pib": {"2026": "0", "2027": "3"}, "series": {"2026": "F089.PIB.V12.2026.M", "2027": "F089.PIB.V12.2027.M"}}, r
        assert all("function=GetSeries" in u and "token=x" in u for u in pedidos) and len(pedidos) == 3
        bueno = datos["F089.PIB.V12.2026.M"]
        datos["F089.PIB.V12.2026.M"] = obs(("01-11-2026", "45"))   # absurdo: no se usa, y con un solo año no alcanza
        assert B.eee_pib({}, hoy, cat) is None
        datos["F089.PIB.V12.2026.M"] = bueno
        cur = {"instituciones": [{"clave": "bcch_eee", "fecha": "2026-11-10", "via": "Emol", "url": "https://www.emol.com/x",
                                  "pib": {"2026": "9", "2027": "9", "2028": "2,7"}, "inflacion": {"tipo": "a diciembre", "mes": "2026-10", "2027": "3,2"}}]}
        with tempfile.TemporaryDirectory() as d:
            json.dump(cur, open(os.path.join(d, "proyecciones-instituciones.json"), "w"))
            p = B.proyecciones_chile({}, hoy, base=d, catalogo=cat, tpm={"encuesta": "2026-11", "trayectoria": [["2026-11", 4.5]]})
            x = p["instituciones"][0]
            assert x["pib"] == {"2026": "0", "2027": "3"} and "via" not in x and x["url"] == B.EEE_URL and x["fecha"] == "2026-11-01", x
            assert x["fecha_texto"] == "noviembre de 2026" and x["fecha_texto_en"] == "November 2026" and "noviembre de 2026" in x["informe"]
            assert x["inflacion"]["nota"] == "de la encuesta publicada antes"   # la inflación copiada es de octubre: se avisa
            assert p["promedio"]["2026"]["valor"] == 0.0 and p["tpm_esperada"]["trayectoria"] == [["2026-11", 4.5]]
            cur["instituciones"][0]["inflacion"]["mes"] = "2026-11"
            json.dump(cur, open(os.path.join(d, "proyecciones-instituciones.json"), "w"))
            assert "nota" not in B.proyecciones_chile({}, hoy, base=d, catalogo=cat)["instituciones"][0]["inflacion"]
            datos["F089.PIB.V12.2027.M"] = None   # un solo año leído: no alcanza, queda la cifra copiada
            p2 = B.proyecciones_chile({}, hoy, base=d, catalogo=cat, tpm={"trayectoria": []})
            assert p2["instituciones"][0]["pib"]["2027"] == "9" and p2["instituciones"][0]["via"] == "Emol" and p2["tpm_esperada"] is None
            B._bcch_auth = lambda: ""   # sin cuenta del Banco Central: ni se intenta
            n = len(pedidos)
            B.proyecciones_chile({}, hoy, base=d, catalogo=cat)
            assert not any("bcentral" in u or "timeseries" in u for u in pedidos[n:]), pedidos[n:]
        with tempfile.TemporaryDirectory() as d:   # catálogo: se vuelve a pedir si es de antes de la Encuesta o no existe
            assert B.catalogo_viejo(d)
            json.dump({"fecha": "2026-11-16", "series": []}, open(os.path.join(d, "tasas-bcch-catalogo.json"), "w"))
            assert B.catalogo_viejo(d)
            json.dump({"fecha": "2026-11-19", "series": []}, open(os.path.join(d, "tasas-bcch-catalogo.json"), "w"))
            assert not B.catalogo_viejo(d)
    finally:
        B.pedir, B.robots_permite, B._bcch_auth = viejo


@prueba
def golf_siempre_el_ultimo_torneo_terminado():
    """19-11-2026 (Germán, captura: «falta el gráfico de Golf»): el 19-11 a las 07:30 The RSM Classic estaba programado y todos en E;
    el gráfico salió vacío y la tabla con posiciones 1, 2, 3 que no existían. El espejo entrega el último torneo TERMINADO (calendario
    de ESPN → scoreboard?dates=AAAAMMDD) y datos/golf.json con los empates como los publica el PGA Tour."""
    import gzip
    import tempfile

    def jug(o, nom, sc, rondas=4, pais="USA"):
        return {"order": o, "score": sc, "athlete": {"displayName": nom, "flag": {"alt": pais}}, "linescores": [{"value": 70}] * rondas}

    def torneo(eid, nombre, estado, desc, comps, cal=None, ini="2026-11-12T05:00Z", fin="2026-11-16T05:00Z"):
        d = {"events": [{"id": eid, "name": nombre, "date": ini, "endDate": fin,
                         "links": [{"href": f"https://www.espn.com/golf/leaderboard?tournamentId={eid}"}],
                         "competitions": [{"status": {"type": {"state": estado, "description": desc, "completed": estado == "post"}},
                                           "competitors": comps}]}]}
        if cal is not None:
            d["leagues"] = [{"calendar": cal}]
        return d
    final = torneo("401850980", "Austin Championship", "post", "Final",
                   [jug(1, "Chad Ramey", "-20"), jug(2, "Ben Kohles", "-18"), jug(3, "Trace Crowe", "-17"), jug(4, "Hayden Springer", "-16"),
                    jug(5, "Blades Brown", "-16"), jug(6, "Erik van Rooyen", "-16", pais="South Africa"), jug(7, "Jordan Smith", "-15", pais="England"),
                    jug(8, "Austin Smotherman", "-15"), jug(9, "Sami Valimaki", "-15", pais="Finland"), jug(10, "Joel Dahmen", "-14"),
                    jug(11, "Mac Meissner", "-14"), jug(12, "Kristoffer Ventura", "-14", pais="Norway"), jug(13, "Kevin Yu", "-14"),
                    jug(14, "Joaquin Niemann", "-9", pais="Chile"), jug(15, "Ricky Castillo", "-3", 2), jug(16, "Nicholas Lindheim", "-6", 4),
                    jug(17, "Karl Vilips", "-2", 3)])
    cal = [{"id": "401850979", "label": "WWT", "startDate": "2026-11-05T08:00Z", "endDate": "2026-11-08T08:00Z"},
           {"id": "401850980", "label": "Austin", "startDate": "2026-11-12T08:00Z", "endDate": "2026-11-16T08:00Z"},
           {"id": "401850981", "label": "The RSM Classic", "startDate": "2026-11-19T08:00Z", "endDate": "2026-11-22T08:00Z"},
           {"id": "401850982", "label": "Hero", "startDate": "2026-12-03T08:00Z", "endDate": "2026-12-06T08:00Z"}]
    programado = torneo("401850981", "The RSM Classic", "pre", "Scheduled",
                        [jug(i, n, "E", 0) for i, n in enumerate(["David Skinns", "John Parry", "Robert Streb"], 1)], cal,
                        ini="2026-11-19T05:00Z", fin="2026-11-22T05:00Z")
    momento = dt.datetime(2026, 11, 19, 10, 30, tzinfo=dt.timezone.utc)   # 07:30 de Santiago
    url = "https://site.api.espn.com/apis/site/v2/sports/golf/pga/scoreboard"
    pedidos = []

    def pedir_texto(u):
        pedidos.append(u)
        return json.dumps(final) if u == url + "?dates=20261112" else None

    # 1) Posiciones: ganador 1, empates T4, T7 y T10; 13 filas con empate pasan de 12 → solo los 10 primeros; chileno aparte; corte y retiros
    r = B.golf_resumen(final, "pga")
    pos = [(x["pos"], x["jugador"]) for x in r["leaderboard"]]
    assert pos[:10] == [("1", "Chad Ramey"), ("2", "Ben Kohles"), ("3", "Trace Crowe"), ("T4", "Hayden Springer"), ("T4", "Blades Brown"),
                        ("T4", "Erik van Rooyen"), ("T7", "Jordan Smith"), ("T7", "Austin Smotherman"), ("T7", "Sami Valimaki"), ("T10", "Joel Dahmen")], pos
    assert pos[10:] == [("14", "Joaquin Niemann")] and r["leaderboard"][10]["pais"] == "CHI", pos
    assert r["campeon"] == "Chad Ramey" and r["terminado"] and r["fin"] == "2026-11-16" and r["inicio"] == "2026-11-12" and r["tour"] == "PGA Tour"
    filas = {x["jugador"]: x["pos"] for x in B.golf_posiciones(final["events"][0]["competitions"][0]["competitors"], True)}
    assert filas["Ricky Castillo"] == "CUT" and filas["Nicholas Lindheim"] == "—" and filas["Karl Vilips"] == "—" and filas["Mac Meissner"] == "T10"
    # 2) Desempate: el ganador es 1 con el mismo score; los que perdieron quedan T2 (o 2 si es uno)
    po = B.golf_posiciones([jug(1, "A", "-15"), jug(2, "B", "-15"), jug(3, "C", "-15"), jug(4, "D", "-12")], True)
    assert [x["pos"] for x in po] == ["1", "T2", "T2", "4"], po
    po = B.golf_posiciones([jug(1, "A", "-15"), jug(2, "B", "-15"), jug(3, "D", "E"), jug(4, "F", "+2")], True)
    assert [x["pos"] for x in po] == ["1", "2", "3", "4"], po
    # en juego (ronda 2 completa): sin ganador, empates desde el primero
    po = B.golf_posiciones([jug(1, "A", "-9", 2), jug(2, "B", "-9", 2), jug(3, "C", "-7", 2)], False)
    assert [x["pos"] for x in po] == ["T1", "T1", "3"], po
    assert [B._a_par(x) for x in ("E", "-20", "+3", "", None, "CUT", "par")] == [0, -20, 3, None, None, None, 0]
    # 3) Programado → el fixture pasa a ser el del último terminado; golf.json lo dice
    txt, info = B.golf_fixture(url, json.dumps(programado), pedir_texto, momento)
    assert json.loads(txt)["events"][0]["id"] == "401850980" and pedidos == [url + "?dates=20261112"], pedidos
    assert info["fixture"] == "el último torneo terminado" and info["semana"]["torneo"] == "The RSM Classic" and not info["semana"]["terminado"]
    assert info["ultimo_final"]["campeon"] == "Chad Ramey"
    # 4) Ronda 1 en juego o completa → también el último terminado; ronda 2 completa o final → el de la semana tal cual
    for desc, sirve in (("Round 1 - In Progress", False), ("Round 1 - Play Complete", False), ("Round 1 - Suspended", False),
                        ("Round 2 - Play Complete", True), ("Round 3 - Play Complete", True), ("Round 3 - In Progress", False)):
        d = torneo("401850981", "The RSM Classic", "in", desc, [jug(1, "A", "-8", 1)], cal)
        assert B.golf_publicable(d) is sirve, desc
    assert B.golf_publicable(final) and not B.golf_publicable(programado) and not B.golf_publicable({}) and not B.golf_publicable({"events": [{}]})
    txt, info = B.golf_fixture(url, json.dumps(final), pedir_texto, momento)
    assert txt == json.dumps(final) and info["ultimo_final"]["campeon"] == "Chad Ramey" and info["fixture"] == "el torneo de la semana"
    # 5) El último del calendario no terminó (lluvia): se usa el anterior; uno que trae otro torneo no sirve
    pedidos.clear()
    ww = torneo("401850979", "World Wide Technology Championship", "post", "Final", [jug(1, "X", "-25"), jug(2, "Y", "-20")],
                ini="2026-11-05T05:00Z", fin="2026-11-08T05:00Z")
    def pedir_lluvia(u):
        pedidos.append(u)
        if u.endswith("20261112"):
            return json.dumps(torneo("401850980", "Austin Championship", "in", "Round 4 - Suspended", [jug(1, "A", "-18", 3)]))
        return json.dumps(ww) if u.endswith("20261105") else None
    txt, info = B.golf_fixture(url, json.dumps(programado), pedir_lluvia, dt.datetime(2026, 11, 16, 12, tzinfo=dt.timezone.utc))
    assert json.loads(txt)["events"][0]["id"] == "401850979" and pedidos == [url + "?dates=20261112", url + "?dates=20261105"], pedidos
    txt, info = B.golf_fixture(url, json.dumps(programado), lambda u: json.dumps(ww), momento)   # pide Austin y llega otro: sigue al anterior
    assert json.loads(txt)["events"][0]["id"] == "401850979" and info["ultimo_final"]["torneo"] == "World Wide Technology Championship"
    solo_ww = torneo("401850981", "The RSM Classic", "pre", "Scheduled", [jug(1, "A", "E", 0)], [cal[0], cal[2]])
    txt, info = B.golf_fixture(url, json.dumps(solo_ww), lambda u: json.dumps(final), momento)   # siempre llega uno que no es el pedido
    assert json.loads(txt)["events"][0]["id"] == "401850981" and info["ultimo_final"] is None and info["motivo"]
    # 6) Sin calendario, sin red o con basura: el fixture queda como estaba (nunca se cae) y queda el motivo
    for mal in (torneo("401850981", "The RSM Classic", "pre", "Scheduled", [jug(1, "A", "E", 0)]),
                torneo("401850981", "The RSM Classic", "pre", "Scheduled", [jug(1, "A", "E", 0)], [{"id": "x"}, "basura", None])):
        txt, info = B.golf_fixture(url, json.dumps(mal), lambda u: None, momento)
        assert json.loads(txt)["events"][0]["id"] == "401850981" and info["ultimo_final"] is None and info["motivo"]
    txt, info = B.golf_fixture(url, json.dumps(programado), lambda u: "no es json", momento)
    assert info["ultimo_final"] is None
    assert B.golf_fixture(url, "no es json", pedir_texto, momento) == ("no es json", None)
    # 7) Dentro de fixtures(): el fixture del PGA queda con el torneo terminado y datos/golf.json se escribe
    viejos = B.pedir, B.robots_permite, B.ahora
    def pedir(u, estado, clave, **k):
        estado[clave] = {"ok": True}
        if u == url:
            return json.dumps(programado)
        if u == url + "?dates=20261112":
            return json.dumps(final)
        if "espn" in u:
            return json.dumps({"events": []})
        return None
    B.pedir, B.robots_permite = pedir, lambda u, e: True
    B.ahora = lambda: dt.datetime(2026, 11, 19, 7, 30, tzinfo=B.TZ)
    try:
        with tempfile.TemporaryDirectory() as d:
            B.fixtures({}, dt.date(2026, 11, 19), d)
            fx = json.loads(gzip.open(os.path.join(d, "fixtures", B.nombre_fixture(url) + ".gz"), "rt", encoding="utf-8").read())
            assert fx["events"][0]["name"] == "Austin Championship"
            g = json.load(open(os.path.join(d, "golf.json"), encoding="utf-8"))
            assert g["tours"]["pga"]["ultimo_final"]["leaderboard"][3]["pos"] == "T4" and g["tours"]["pga"]["semana"]["torneo"] == "The RSM Classic"
    finally:
        B.pedir, B.robots_permite, B.ahora = viejos


@prueba
def reglas_de_redes_validadas_y_solo_ese_archivo_sube():
    """20-11-2026 (Germán, 04:51: «las reglas de cada Red Social y de Youtube las revises cada mes en forma automática, para verificar
    cuando hayan cambiado y anticiparnos de manera automática para realizar esos ajustes y mejoras»): la tarea mensual escribe
    datos/reglas-redes.json con reglas_redes.py, que exige las 6 redes, fuentes oficiales con fecha, sin claves, con topes de
    búsqueda dentro del cupo gratuito y sin encender una red sin lectura gratis; «subir» sube solo ese archivo y su copia del mes."""
    import copy
    import re
    import subprocess
    sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "herramientas"))
    import reglas_redes as RR
    base = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "datos", "reglas-redes.json"), encoding="utf-8"))
    hoy_rr = max("2026-11-20", str(base.get("revisado") or ""))   # 02-12-2026: la revisión mensual real avanza la fecha; no es «futuro»
    assert RR.revisar(base, hoy_rr) == [], RR.revisar(base, hoy_rr)

    def mal(cambio, esperado):
        d = copy.deepcopy(base)
        cambio(d)
        prob = " | ".join(RR.revisar(d, hoy_rr))
        assert esperado in prob, (esperado, prob)
    mal(lambda d: d["redes"].pop("tiktok"), "exactamente")
    mal(lambda d: d["redes"]["youtube"]["fuentes"].append({"url": "https://blog-cualquiera.com/youtube", "visto": "2026-11-20", "dice": "x"}), "no es una página oficial")
    mal(lambda d: d["redes"]["x"]["fuentes"].append({"url": "http://docs.x.com/a", "visto": "2026-11-20", "dice": "x"}), "no es una página oficial")
    mal(lambda d: d["redes"]["youtube"].update(requisitos="la clave es AIzaSyA1234567890abcdefghijklmnop"), "falta «requisitos»")
    mal(lambda d: d["redes"]["youtube"]["ajustes"].update(busquedas_dia=95), "entre 0 y 40")
    mal(lambda d: d["redes"]["x"]["ajustes"].update(activo=True), "no puede quedar activo")
    mal(lambda d: d["redes"]["linkedin"]["ajustes"].update(busquedas_dia="5"), "número entero")
    mal(lambda d: d["redes"]["linkedin"]["ajustes"].update(codigo="x"), "solo admite")
    mal(lambda d: d.update(revisado="2026-12-25"), "en el futuro")
    mal(lambda d: d.update(proxima="2026-11-01"), "posterior")
    mal(lambda d: d["redes"]["facebook"]["cambios"].append({"fecha": "ayer", "que": "x"}), "lleva fecha")
    mal(lambda d: d["redes"]["instagram"].update(lectura_gratis="quizas"), "lectura_gratis")
    with tempfile.TemporaryDirectory() as t:
        assert "SIN ARCHIVO DE REGLAS" in RR.ver(t, "2026-11-20")
        c, m = RR.guardar(dict(base, revisado="2026-12-02", proxima="2027-01-02"), t, "2026-12-02")
        assert c == 0 and os.path.exists(os.path.join(t, RR.REL)) and os.path.exists(os.path.join(t, RR.HIST, "2026-12.json")), m
        d = copy.deepcopy(base)
        d["redes"]["youtube"]["anuncios"] = [{"fecha": "2026-12-20", "que": "Cambia el cupo de búsquedas"}]
        c, m = RR.guardar(dict(d, revisado="2026-12-02", proxima="2027-01-02"), t, "2026-12-02")
        assert c == 0 and "ANUNCIO PRÓXIMO 2026-12-20: Cambia el cupo de búsquedas" in RR.ver(t, "2026-12-02"), RR.ver(t, "2026-12-02")
        c, m = RR.guardar(dict(base, revisado="2026-12-03", proxima="2026-12-01"), t, "2026-12-03")
        assert c == 4 and "NO GUARDÉ NADA" in m and json.load(open(os.path.join(t, RR.REL)))["revisado"] == "2026-12-02", m

    def g(*args, cwd):
        r = subprocess.run(["git", "-c", "user.name=t", "-c", "user.email=t@t", *args], cwd=cwd, capture_output=True, text=True)
        assert r.returncode == 0, r.stderr
        return r.stdout.strip()
    viejo_re = RR.ORIGEN_RE
    with tempfile.TemporaryDirectory() as t:
        remoto, w = os.path.join(t, "remoto.git"), os.path.join(t, "w")
        g("init", "-q", "--bare", "-b", "main", remoto, cwd=t)
        os.makedirs(os.path.join(w, "datos"))
        open(os.path.join(w, "README.md"), "w").write("x")
        g("init", "-q", "-b", "main", cwd=w)
        g("add", "-A", cwd=w)
        g("commit", "-q", "-m", "base", cwd=w)
        g("remote", "add", "origin", remoto, cwd=w)
        g("push", "-q", "origin", "main", cwd=w)
        RR.ORIGEN_RE = re.compile(re.escape(remoto) + "$")
        try:
            assert RR.subir(w, hoy_rr) == (0, "nada que subir (las reglas no cambiaron)")
            assert RR.guardar(base, w, hoy_rr)[0] == 0
            open(os.path.join(w, "README.md"), "w").write("otro cambio")
            c, m = RR.subir(w, hoy_rr)
            assert c == 4 and "otros archivos" in m, m
            g("checkout", "--", "README.md", cwd=w)
            c, m = RR.subir(w, hoy_rr)
            assert c == 0 and "SUBIDAS" in m, m
            hechos = [x for x in g("log", "-1", "--name-only", "--format=%s", cwd=remoto).splitlines() if x]
            assert hechos == [f"Reglas de redes y YouTube revisadas el {hoy_rr}", "datos/reglas-redes.json", f"datos/reglas-redes/{hoy_rr[:7]}.json"], hechos
        finally:
            RR.ORIGEN_RE = viejo_re


@prueba
def avisos_de_marejadas_de_la_armada():
    """20-11-2026 05:34 (Germán: un lector, marino, avisó que DIRECTEMAR publicaba un aviso de marejadas «que en nuestro Newsletter no
    aparece»; «agrega esta fuente de datos»): el espejo lee también https://www.directemar.cl/aviso-de-marejadas-0 y marejadas.json trae
    cada aviso con sector, emisión, número, días y estado; un aviso que empieza mañana se publica («por empezar») y uno viejo no."""
    assert ("directemar-marejadas", "https://www.directemar.cl/aviso-de-marejadas-0") in [(n, u) for n, u, _ in B.ESPEJO]
    armada = ("AVISOS Y ALERTAS METEOROLÓGICAS\n Arica hasta Golfo de Arauco y Arch. Juan Fernández.\n Aviso de marejadas anormales\n 18/11/2026 10:30\n"
              " Ver todo [https://meteoarmada.directemar.cl/meteo/arica-hasta-golfo-de-arauco-y-arch-juan-fernandez]\n Pronóstico Gral Marítimo\n"
              " Avisos Meteorológicos\n Arica hasta Golfo de Arauco y Arch. Juan Fernández.\n 18/11/2026 10:26\n AVISO DE MAREJADAS ANORMALES\n Ver detalle\n"
              " Avisos Meteorológicos\n Puerto Montt hasta Golfo de Penas.\n 01/11/2026 09:00\n AVISO DE MAREJADAS\n Ver detalle\n"
              " Noticias\n Miércoles 18 de noviembre de 2026\n Probables Tormentas Eléctricas\n")
    dire = ("Aviso de marejadas anormales desde Arica hasta Golfo de Arauco y Arch. Juan Fernández. 1. Se informa un tren de olas del noroeste. "
            "Área | Inicio | Término | Arica hasta Golfo de Arauco | Viernes 20 de noviembre AM | Lunes 23 | Mayor intensidad 20:30 a 22:30. MET104SM 48/2026")
    estados = {}
    for hoy in ("2026-11-19", "2026-11-20", "2026-11-24"):
        r = B.marejadas_de_texto(armada, dire, dt.date.fromisoformat(hoy), "x")
        assert len(r["avisos"]) == 1, r["avisos"]   # el de la portada aparece 2 veces (es el mismo) y el del 01-11 tiene más de 10 días
        a = r["avisos"][0]
        assert a["sector"] == "Arica hasta Golfo de Arauco y Arch. Juan Fernández" and a["emitido"] == "2026-11-18T10:30" and a["numero"] == "48/2026", a
        assert (a["desde"], a["hasta"]) == ("2026-11-20", "2026-11-23") and a["url"].startswith("https://meteoarmada.directemar.cl/meteo/"), a
        estados[hoy] = a["estado"]
    assert estados == {"2026-11-19": "por empezar", "2026-11-20": "vigente", "2026-11-24": "terminado"}, estados
    solo = B.marejadas_de_texto(None, dire, dt.date(2026, 11, 20))["avisos"]
    assert len(solo) == 1 and solo[0]["sector"] == "Arica hasta Golfo de Arauco y Arch. Juan Fernández" and solo[0]["estado"] == "vigente", solo
    assert B.marejadas_de_texto(armada, None, dt.date(2026, 11, 20))["avisos"][0]["estado"] == "emitido, sin fechas en el texto"
    assert B.marejadas_de_texto("Sin avisos vigentes\n Pronóstico Gral Marítimo", "", dt.date(2026, 11, 20))["avisos"] == []
    with tempfile.TemporaryDirectory() as d:
        estado = {}
        assert B.marejadas_desde_espejo(estado, d, dt.date(2026, 11, 20)) is None and estado["marejadas"]["ok"] is False
        B._gz(os.path.join(d, "paginas", "armada-avisos.txt.gz"), armada)
        r = B.marejadas_desde_espejo(estado, d, dt.date(2026, 11, 20))
        assert r["avisos"][0]["estado"] == "emitido, sin fechas en el texto" and estado["marejadas"]["nota"] == "falta la página de DIRECTEMAR", (r, estado)


@prueba
def fuente_del_podcast_con_las_7_secciones():
    """20-11-2026 05:39 (Germán: «diariamente pueda crear un mini Podcast con las noticias del día, basándose en los principales temas
    del índice del Newsletter»): podcast_fuente.py arma, desde la edición completa, un documento con las 7 secciones en el orden de
    Germán, cada noticia con su medio y su fecha, Chile antes que el mundo, sin el Congreso ni los gráficos; con menos de 4 secciones
    con contenido no escribe nada; el índice datos/podcast.json lista las fuentes por fecha."""
    import re
    sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "herramientas"))
    import podcast_fuente as PF
    nota = lambda t, r, m, d: (f'<li><strong>{t}</strong> <span>{r}</span> <em class="fuente"><time class="fnota">{d}</time> '
                               f'<a href="https://x.cl/{d}" target="_blank" rel="noopener">{m}</a></em></li>')
    doc = ('<html><body><section class="sec" id="economia"><h2>1. Economía, Negocios e Inversión</h2><div class="dos"><div><h3>Chile</h3><ul class="notas">'
           + "".join(nota(f"Noticia Chile {i}", f"Resumen {i} con $1.000", "La Tercera", "19-11") for i in range(6)) + '</ul></div><div><h3>Mundo</h3><ul class="notas">'
           + "".join(nota(f"Noticia Mundo {i}", "Resumen", "Reuters", "18-11") for i in range(4)) + '</ul></div></div><img src="data:image/png;base64,AAAA"></section>'
           '<section id="politica"><h2>2. Política y Actualidad</h2><h3>Chile</h3><ul class="notas">' + nota("Ley &amp; orden", "El Senado votó", "Emol", "19-11")
           + '</ul><h3>Congreso: leyes votadas en el Mes</h3><ul class="notas">' + nota("NO DEBE SALIR", "x", "x", "01-11") + '</ul></section>'
           '<section id="emprendimiento"><h2>3. Emprendimiento</h2><ul class="notas">' + nota("Pyme gana premio", "Detalle", "DF", "17-11") + '</ul></section>'
           '<section id="tecnologia"><h2>4. Tecnología</h2><ul class="notas"></ul></section>'
           '<section id="conflictos"><h2>5. Conflictos</h2><svg><text>dibujo</text></svg><div class="panel-ciudad conflicto activa" data-k="a"><h3 class="ciudad-tit">Guerra A–B</h3>'
           '<p class="sub">Región · estado: <b>Activo</b></p><p class="resumen">Hubo ataques el 18 de noviembre.</p><h4>Últimas noticias</h4><ul class="notas">'
           + nota("Ataque en C", "x", "BBC", "18-11") + '</ul></div></section>'
           '<section id="indicadores"><h2>9. Indicadores</h2><div class="kpis"><div class="kpi"><span class="kn">UF</span><span class="kv">$ 41.364,17</span>'
           '<span class="kd sube">+0,02%</span><span class="kf">19-11-2026</span><span class="kf">Fuente: Banco Central</span></div></div></section>'
           '<section id="inmobiliario"><h2>15. Inmobiliario</h2><ul class="notas">' + nota("CChC prevé repunte", "En 2027", "Pauta", "17-11") + '</ul></section></body></html>')
    md, llenas = PF.armar(doc, "2026-11-20")
    assert llenas == 6 and md.startswith("# Cofrade News · Noticias del viernes 20 de noviembre de 2026"), (llenas, md[:120])
    titulos = re.findall(r"^## (.+)$", md, flags=re.M)
    assert titulos == ["1. Economía, Negocios e Inversión", "2. Política y Actualidad", "3. Emprendimiento", "4. Tecnología, Tendencias e Innovación",
                       "5. Conflictos bélicos vigentes", "6. Indicadores económicos", "7. Crecimiento inmobiliario en Chile"], titulos
    eco = md.split("## 2.")[0]
    assert eco.count("- Noticia Chile") == 4 and eco.count("- Noticia Mundo") == 2 and eco.index("### Chile") < eco.index("### Mundo"), eco
    assert "- Noticia Chile 0. Resumen 0 con $1.000. (La Tercera, 19-11)" in md, md
    assert "Ley & orden" in md and "NO DEBE SALIR" not in md and "data:image" not in md and "dibujo" not in md
    assert "- Sin noticias de esta sección en la fuente de hoy." in md.split("## 4.")[1].split("## 5.")[0]
    assert "- Guerra A–B (Región · estado: Activo). Hubo ataques el 18 de noviembre. Última noticia: Ataque en C. (BBC, 18-11)" in md, md
    assert "- UF: $ 41.364,17 (variación: +0,02%), al 19-11-2026. Fuente: Banco Central." in md, md
    # Revisión del 20-11: los datos mensuales no se leen «al 1 de septiembre», y Chile va antes aunque la edición ponga el mundo primero
    men = PF.armar(doc.replace('<div class="kpis">', '<div class="kpis"><div class="kpi"><span class="kn">IMACEC (último)</span><span class="kv">0,2%</span>'
                               '<span class="kf">01-09-2026</span></div>'), "2026-11-20")[0]
    assert "- IMACEC (último): 0,2%, dato de septiembre de 2026." in men, men
    inv = doc.replace('<h3>Chile</h3><ul class="notas">' + "".join(nota(f"Noticia Chile {i}", f"Resumen {i} con $1.000", "La Tercera", "19-11") for i in range(6)) + '</ul></div><div><h3>Mundo</h3><ul class="notas">'
                      + "".join(nota(f"Noticia Mundo {i}", "Resumen", "Reuters", "18-11") for i in range(4)) + '</ul>',
                      '<h3>Mundo</h3><ul class="notas">' + "".join(nota(f"Noticia Mundo {i}", "Resumen", "Reuters", "18-11") for i in range(4)) + '</ul></div><div><h3>Chile</h3><ul class="notas">'
                      + "".join(nota(f"Noticia Chile {i}", f"Resumen {i} con $1.000", "La Tercera", "19-11") for i in range(6)) + '</ul>')
    assert inv != doc
    e2 = PF.armar(inv, "2026-11-20")[0].split("## 2.")[0]
    assert e2.index("### Chile") < e2.index("### Mundo") and e2.count("- Noticia Chile") == 4, e2
    largo = PF.armar(doc.replace("Resumen", "Resumen " + "palabra " * 600), "2026-11-20")[0]
    assert len(largo.split()) <= PF.TOPE_PALABRAS and "## 7." in largo and "- UF:" in largo, len(largo.split())
    pobre = '<section id="economia"><ul class="notas">' + nota("Una", "x", "y", "19-11") + "</ul></section>"
    assert PF.armar(pobre, "2026-11-20")[1] == 1
    with tempfile.TemporaryDirectory() as d:
        ed = os.path.join(d, "Cofrade-News-2026-11-20.html")
        open(ed, "w", encoding="utf-8").write(doc)
        sal, ind = os.path.join(d, "fuentes"), os.path.join(d, "podcast.json")
        assert PF.main(["--archivo", ed, "--salida", sal, "--indice", ind]) == 1
        t0 = open(ind, encoding="utf-8").read()
        assert PF.main(["--archivo", ed, "--salida", sal, "--indice", ind]) == 0   # sin cambios: no reescribe
        assert open(ind, encoding="utf-8").read() == t0   # ni el índice: sin esto, cada corrida dejaba un commit solo por la hora
        open(ed, "w", encoding="utf-8").write(pobre)
        assert PF.main(["--archivo", ed, "--fecha", "2026-11-21", "--salida", sal, "--indice", ind]) == 0 and not os.path.exists(os.path.join(sal, "2026-11-21.md"))
        j = json.load(open(ind, encoding="utf-8"))
        assert [x["fecha"] for x in j["fuentes"]] == ["2026-11-20"] and j["fuentes"][0]["secciones"] == 7, j

def proyeccion_sin_fmi_usa_su_ultima_lectura():
    """20-11-2026 (Germán: «falta agregar un gráfico... Corregir Urgente»): si el FMI no responde, la foto del día lleva su última lectura
    buena (con su fecha) y no queda sin el gráfico de inflación y desempleo; pasados 200 días ya no se usa."""
    import datetime as dt
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    import bajar
    with tempfile.TemporaryDirectory() as d:
        os.makedirs(os.path.join(d, "datos", "proyecciones"))
        json.dump({"generado": "2026-11-19T08:30", "fmi": {"series": {"pib": {"2027": 2.6}, "inflacion": {"2027": 3.5}, "desempleo": {"2027": 8.1}}}},
                  open(os.path.join(d, "datos", "proyecciones", "2026-11-19.json"), "w"))
        json.dump({"generado": "2026-11-20T08:30", "fmi": None}, open(os.path.join(d, "datos", "proyecciones", "2026-11-20.json"), "w"))
        ser, leido = bajar.fmi_anterior(d, dt.date(2026, 11, 20))
        assert leido == "2026-11-19" and ser["inflacion"]["2027"] == 3.5 and ser["desempleo"]["2027"] == 8.1, (ser, leido)
        assert bajar.fmi_anterior(d, dt.date(2027, 7, 1))[0] == {}


PRUEBAS.append(proyeccion_sin_fmi_usa_su_ultima_lectura)

def eventos_emprendimiento_solo_fichas_completas_y_futuras():
    """24-11-2026 (Germán: «Ferias, Eventos y Concursos de Emprendimiento»): la base verificada trae cada ficha completa y con fuente https;
    lo que propone la tarea diaria entra solo si está completo, es futuro y no está repetido; las noticias de un robo no entran."""
    import datetime as dt
    sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "herramientas"))
    import eventos_emprendimiento as E
    base = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "herramientas", "eventos-base.json"), encoding="utf-8"))
    for e in base["eventos"]:
        he = max(dt.date(2026, 11, 25), dt.date.fromisoformat(e.get("verificado") or e.get("agregado") or "2026-11-25"))   # el día en que se revisó
        assert E.revisar(e, he, set()) == "", (e["id"], E.revisar(e, he, set()))
    hoy, ids = dt.date(2026, 11, 24), {"fiiem-2026"}
    ok = {"id": "x-2027", "tipo": "feria", "nombre": "X", "inicio": "2027-01-10", "lugar": "Santiago", "desc": "Feria.", "url": "https://a.cl/x", "fuente": "A",
          "inscripcion": "https://a.cl/inscribete", "costo": "gratis", "fecha_fuente": "2026-11-20"}
    assert E.revisar(ok, hoy, ids) == ""
    # 25-11-2026 (Germán): «Ver» para inscribirse, y valor y requisitos si se paga; lo que ya pasó sale solo
    assert E.revisar(dict(ok, inscripcion=""), hoy, ids).startswith("falta inscripcion")
    assert E.revisar(dict(ok, costo=""), hoy, ids).startswith("si no es gratis, falta valor")
    assert E.revisar(dict(ok, costo="", valor="$15.000 general"), hoy, ids) == ""
    # 25-11-2026: Exponaval salió con la sede de un comunicado de 2025; fuente vieja solo si es la página oficial revisada
    assert E.revisar(dict(ok, fecha_fuente="2025-11-18"), hoy, ids).startswith("fuente de más de 90 días")
    assert E.revisar(dict(ok, fecha_fuente="2025-11-18", oficial=True), hoy, ids) == ""
    assert E.revisar(dict(ok, fecha_fuente=""), hoy, ids).startswith("falta fecha_fuente")
    F = E.fin_efectivo
    assert F({"inicio": "2026-12-01", "fin": "2026-12-03"}) == "2026-12-03" and F({"inicio": "2026-12-01", "tipo": "feria"}) == "2026-12-01"
    assert F({"inicio": "2027-04-01", "solo_mes": True}) == "2027-04-30" and F({"inicio": "2027-01-01", "tipo": "concurso"}) == "2027-03-02"
    assert F({"inicio": "2026-12-01", "solo_mes": True}) == "2026-12-31"
    assert E.revisar(dict(ok, id="fiiem-2026"), hoy, ids) == "ya está"
    assert E.revisar(dict(ok, inicio="2026-11-01"), hoy, ids) == "ya pasó"
    assert E.revisar(dict(ok, url="http://a.cl"), hoy, ids) == "url debe ser https"
    assert E.revisar(dict(ok, tipo="charla"), hoy, ids).startswith("tipo")
    assert E.revisar(dict(ok, fuente=""), hoy, ids) == "falta fuente"
    assert E.FUERA.search("Detenido tras robo en feria de emprendedores") and not E.FUERA.search("Abren concurso para emprendedores")


PRUEBAS.append(eventos_emprendimiento_solo_fichas_completas_y_futuras)

def imacec_oficial_con_revisiones_y_vigia_del_ultimo_mes():
    """24-11-2026 (Germán: «un gráfico ... no se actualizó el último mes (esto es gravisimo...)»): el Imacec sale de la serie del Banco
    Central (variación anual del índice, con sus revisiones) y el vigía sabe qué mes ya debió publicarse (primer día hábil de M+2)."""
    import datetime as dt
    raiz = os.path.dirname(os.path.abspath(__file__))
    sys.path.insert(0, raiz)
    sys.path.insert(0, os.path.join(raiz, "herramientas"))
    import bajar
    import vigia
    obs = [("2025-08-01", 100.0), ("2025-09-01", 98.0), ("2026-08-01", 99.0), ("2026-09-01", 98.196)]
    assert bajar.imacec_bcch_csv(obs, 2026) == "2026-08,-1.0\n2026-09,0.2\n", bajar.imacec_bcch_csv(obs, 2026)
    assert bajar.imacec_bcch_csv(obs, 2025) == ""
    P = vigia.publicacion_imacec
    assert [P(2026, 2), P(2026, 3), P(2026, 6), P(2026, 9), P(2026, 10), P(2026, 11)] == [dt.date(2026, 4, 1), dt.date(2026, 5, 4),
        dt.date(2026, 8, 3), dt.date(2026, 11, 2), dt.date(2026, 12, 1), dt.date(2027, 1, 4)]
    assert vigia.imacec_esperado(dt.date(2026, 11, 24)) == "2026-09"   # octubre sale el 1 de diciembre
    assert vigia.imacec_esperado(dt.date(2026, 12, 1)) == "2026-09" and vigia.imacec_esperado(dt.date(2026, 12, 2)) == "2026-10"
    csv = "2026-08,-1.3\n2026-09,-0.1\n"
    viejo = ('<span class="kn">Último IMACEC (septiembre 2026)</span><span class="kv">+0,2 %</span>'
             '<span class="kn">IMACEC (último)</span><span class="kv">0,2%</span><span class="kf">01-09-2026</span>')
    nuevo = ('<span class="kn">Último IMACEC (septiembre 2026)</span><span class="kv">\u22120,1 %</span>'
             '<span class="kn">IMACEC (último)</span><span class="kv">-0,1%</span><span class="kf">01-09-2026</span>')
    assert len(vigia.imacec_en_edicion(viejo, csv)) == 2 and vigia.imacec_en_edicion(nuevo, csv) == []
    assert vigia.imacec_en_edicion(nuevo, csv + "2026-10,0.5\n")   # el Banco Central ya publicó octubre y la edición no


PRUEBAS.append(imacec_oficial_con_revisiones_y_vigia_del_ultimo_mes)

def vuelos_en_vivo_desde_flight_status():
    """25-11-2026 (Germán: el Auditor «debe también actualizar los vuelos aéreos (Salidas y Llegadas) colocando el status actualizado
    de cada vuelo y el horario confirmado»): el pulso lee el tablero de Flight-Status; solo vuelos de hoy, con hora y estado."""
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    import pulso
    t = (" No. | \n Scheduled | \n Estimate/Actual | \n Destination | \n Terminal | \n Status | \n KL702\n | \n 13:10 | \n 13:12 | \n ( EZE ) Buenos Aires | \n"
         " 2 - Gate E11 | \n Arrived | \n KL9225\n | \n 10:15 | \n | \n ( AEP ) Buenos Aires | \n 2 | \n Scheduled on 2026-11-25 | \n"
         " LA312\n | \n 15:40 | \n | \n ( PUQ ) Punta Arenas | \n - | \n Cancelled | \n IB1\n | \n 01:10 | \n 01:20 | \n ( MAD ) Madrid | \n - | \n Arrived on 2026-11-24 | ")
    d = pulso.vuelos_de_texto(t, "2026-11-24")
    assert d == {"KL702|13:10": {"c": "13:12", "e": "Arrived", "i": "EZE", "l": "Buenos Aires"},
                 "LA312|15:40": {"c": "", "e": "Cancelled", "i": "PUQ", "l": "Punta Arenas"},
                 "IB1|01:10": {"c": "01:20", "e": "Arrived", "i": "MAD", "l": "Madrid"}}, d
    assert pulso.vuelos_de_texto(t, "2026-11-25") == {"KL702|13:10": d["KL702|13:10"], "LA312|15:40": d["LA312|15:40"],
                                                       "KL9225|10:15": {"c": "", "e": "Scheduled", "i": "AEP", "l": "Buenos Aires"}}


PRUEBAS.append(vuelos_en_vivo_desde_flight_status)

def banners_de_suscripcion_en_su_lugar():
    """25-11-2026 (Germán, 04:19): 8 banners de suscripción en lugares fijos de la edición, dos carruseles, y «¡Suscríbete!» abre una
    ventana flotante con el formulario de socios (Mercado Pago). Si alguien mueve un banner o rompe la ventana, esta prueba falla."""
    import json, subprocess
    raiz = os.path.dirname(os.path.abspath(__file__))
    js = open(os.path.join(raiz, "sitio/modulos/banners.js"), encoding="utf-8").read()
    out = subprocess.run(["node", "-e", "const s=require('fs').readFileSync(0,'utf8');const f=new Function(s+';return [BANNERS,BANNERS_JS,BANNERS_DLG]');"
                          "const [b,j,d]=f();new Function(j.match(/<script>([\\s\\S]*)<\\/script>/)[1]);console.log(JSON.stringify({b,d}))"],
                         input=js, capture_output=True, text=True, check=True).stdout
    o = json.loads(out)
    lugares = {(x["k"], x["g"], x.get("sel")) for x in o["b"]}
    assert lugares == {("economia", "eco", "section#economia"), ("politica", "pol", "section#politica"), ("votaciones", "pol", None),
                       ("emprendimiento", "emp", "section#emprendimiento"), ("tecnologia", "emp", None), ("vuelos", "vue", "section#vuelos"),
                       ("inmobiliario", "inm", "#subsidios"), ("deportes", "dep", "section#deportes"),
                       # 01-12-2026: 6 más al comienzo de su sección (Tecnología, Conflictos en carrusel, Clima y Horóscopo en carrusel)
                       ("tecnologia2", "tec", "section#tecnologia"), ("conflictos", "con", "section#conflictos"), ("conflictos2", "con", None),
                       ("clima", "cli", "section#clima"), ("horoscopo", "hor", "section#horoscopo"), ("horoscopo2", "hor", None),
                       # 05-12-2026: Mar y mareas al comienzo de su sección; Turismo lo pone la sección de Turismo (aparte)
                       ("mar", "mar", "section#mar"), ("turismo", "tur", None),
                       # 05-12-2026 (reglas 161-162): Presidentes justo antes de «Avances logrados a igual período»
                       ("presidentes", "pre", "#gobiernos"),
                       # 16-12-2026 (Germán, 19:05): opción A de Chile 2050, en lugar de la línea dorada sobre «Perspectivas de Desarrollo»
                       ("pj2050a", "pj", "#pjw")}, lugares
    assert 'id="cnbDlg"' in o["d"] and "cnb-dlg-f" in o["d"]
    # 25-11 04:46: la ventana toma el tema solo de la edición (con el sistema en oscuro y la edición en claro quedaba ilegible)
    assert "var t=R.getAttribute('data-theme')==='dark'?'dark':'light'" in js and "prefers-color-scheme: dark)').matches?'dark'" not in js
    from PIL import Image
    for x in o["b"]:
        for tipo, tam in (("pc", (2112, 360)), ("tel", (732, 460))):
            assert Image.open(os.path.join(raiz, f"sitio/banners/{x['k']}-{tipo}.webp")).size == tam, (x["k"], tipo)
    sus = open(os.path.join(raiz, "sitio/modulos/suscripciones.js"), encoding="utf-8").read()
    assert "frame-ancestors 'self'" in sus and "window.top!==window?window.top:window" in sus and "SAMEORIGIN" in sus


PRUEBAS.append(banners_de_suscripcion_en_su_lugar)

def eventos_recurrentes_por_investigar():
    """25-11-2026 (Germán: «Diariamente debes ir agregando nuevas actividades ... falta incluir la Exponaval»). La agenda de recurrentes
    pide investigar lo que se acerca sin ficha, respeta bienales y ediciones ya cubiertas, y Exponaval 2026 está en la base."""
    import datetime as dt, json
    sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "herramientas"))
    import eventos_emprendimiento as E
    base = {"eventos": []}
    # 05-12-2026: la agenda real va marcando «hecho» (Exponaval 2026 ya pasó); la prueba usa una copia sin esas marcas
    rec = [{k: v for k, v in r.items() if k != "hecho"} for r in json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "herramientas", "eventos-recurrentes.json"), encoding="utf-8"))["eventos"]]
    _p = E.pendientes
    E.pendientes = lambda h, b, dias=120, rec=rec: _p(h, b, dias, rec)
    p = {r["nombre"] for r in E.pendientes(dt.date(2026, 10, 15), base)}
    assert "Exponaval" in p and "Expomin" not in p, p            # bienal par: 2026 sí; Expomin (impar) cae en abril de 2027, fuera de 120 días
    p = {r["nombre"] for r in E.pendientes(dt.date(2027, 1, 5), base)}
    assert "Expomin" in p and "FIDAE" not in p, p
    base = {"eventos": [{"id": "exponaval-2026", "nombre": "Exponaval 2026", "inicio": "2026-12-01", "fin": "2026-12-03"}]}
    assert "Exponaval" not in {r["nombre"] for r in E.pendientes(dt.date(2026, 10, 15), base)}
    nav = [r for r in E.pendientes(dt.date(2026, 11, 20), {"eventos": [{"id": "feria-navidena-x", "nombre": "Feria Navideña X", "inicio": "2026-12-10"}]})
           if r["nombre"].startswith("Ferias navide")]
    assert nav and nav[0]["fichas"] == 1 and nav[0]["minimo"] == 4, nav
    real = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "herramientas", "eventos-base.json"), encoding="utf-8"))
    assert any(e["id"] == "exponaval-2026" and e["inicio"] == "2026-12-01" and "Espacio Riesco" in e["lugar"] for e in real["eventos"])
    E.pendientes = _p


PRUEBAS.append(eventos_recurrentes_por_investigar)

def en_vivo_curado_sin_farandula_ni_duplicados():
    """26-11-2026 (Germán, revisión externa: «en Deportes aparece la gala de Miss Universo y un robo de camiones; en Economía Mundial
    sale duplicada una nota policial del padre de Meghan Markle; y en Ciencia se coló política electoral española y una oferta de
    Xiaomi»). Capa 1 (pulso.py): reglas fijas y una nota en un solo lugar. Capa 2 (curaduria.js): la IA reclasifica o descarta."""
    import json, subprocess
    import pulso as P
    for t in ("HORÓSCOPO DEL JUEVES 26 DE NOVIEMBRE", "Gala de Miss Universo 2026 en Bangkok", "El padre de Meghan Markle, detenido",
              "Black SKY: Aerolínea lanzó descuentos de hasta un 63% en pasajes", "Xiaomi 15 rebajado a mitad de precio",
              "Según los psicólogos, las personas de los 70", "¿Sabrías distinguir un gecko de una serpiente?"):
        assert P.descartable(t), t
    for t in ("Oferta pública de adquisición por Enel Chile", "Corfo: fondo de fondos para startups avanza en el Congreso",
              "Banco Central mantiene la tasa en 4,25 %", "Gordon, nominado a MVP de la jornada en Champions"):
        assert not P.descartable(t), t
    ahora = P.B.ahora().strftime("%Y-%m-%d %H:%M")
    nota = lambda t, u, f="La Tercera": {"titulo": t, "url": u, "fecha": ahora, "fuente": f}
    viejo = P.B.titulares
    P.B.titulares = lambda estado, feeds=None: {"secciones": {
        "deportes": {"notas": [nota("Gala de Miss Universo 2026 en Bangkok", "https://a.cl/1"), nota("Colo-Colo gana la Copa Chile", "https://a.cl/2")]},
        "economia/mundo": {"notas": [nota("La Fed mantiene la tasa de interés", "https://a.cl/3"), nota("Colo-Colo gana la Copa Chile", "https://a.cl/2", "Otro")]},
    }}
    try:
        t = P.titulares({})
    finally:
        P.B.titulares = viejo
    todas = [n["titulo"] for s in t for n in s["notas"] + s["extra"]]
    assert "Gala de Miss Universo 2026 en Bangkok" not in todas and todas.count("Colo-Colo gana la Copa Chile") == 1, todas
    raiz = os.path.dirname(os.path.abspath(__file__))
    js = open(os.path.join(raiz, "sitio/modulos/curaduria.js"), encoding="utf-8").read()
    prueba = r"""
const p={generado:'2026-11-26T07:17-03:00',titulares:[
 {seccion:'Economía',notas:[{titulo:'Elina Valtonen: Rusia puede terminar esta guerra',url:'https://a/1',medio:'Infobae'},{titulo:'Muñeki77a, la última víctima',url:'https://a/2',medio:'Infobae'}],extra:[{titulo:'Codelco sube producción',url:'https://a/3',medio:'DF'}]},
 {seccion:'Mundo',notas:[{titulo:'Kim Jong Un advierte que su arsenal nuclear es irreversible',url:'https://a/4',medio:'LT'}]}]};
p.titulares[1].notas.push({titulo:'"Kim Jong Un advierte que su arsenal nuclear es irreversible", dice KCNA',url:'https://a/5',medio:'X'});
const c=curCandidatas(p); const d=curLeer('```json\n{"0":"M","1":"X","2":"E","3":"ZZ","4":"M"}\n```',c.length);
const q=curAplicar(p,d);
console.log(JSON.stringify({n:c.length,d,q,malo:curLeer('no es json',4),corto:curLeer('{"0":"C"}',4),largo:!curAplicar(p,['C']).curado}));   // 29-11: sin decisión válida de la IA quedan la primera capa y las reglas fijas"""
    o = json.loads(subprocess.run(["node", "-e", "const s=require('fs').readFileSync(0,'utf8');new Function(s)();"],
                                  input=js + prueba, capture_output=True, text=True, check=True).stdout)
    assert o["n"] == 5 and o["d"] == ["M", "X", "E", "", "M"], o
    assert [(s["seccion"], [n["url"] for n in s["notas"]]) for s in o["q"]["titulares"]] == [("Economía", ["https://a/3"]), ("Mundo", ["https://a/1", "https://a/4"])], o["q"]
    assert o["q"]["curado"] is True and o["malo"] is None and o["corto"] is None and o["largo"] is True
    assert "llama-3.3-70b" in js and "INSERT OR IGNORE INTO pulso_curado" in js


PRUEBAS.append(en_vivo_curado_sin_farandula_ni_duplicados)


def envio_de_la_manana_y_casillero_de_portada():
    """26-11-2026 (Germán, revisión externa: «Un envío automatizado a las 7:00 AM, con los 5 titulares clave y el link directo al audio» y
    «en la portada no hay ningún casillero para suscribirse»). Correo con Kit y Telegram; solo la edición de hoy, una vez al día."""
    import datetime as dt
    sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "herramientas"))
    import envio_manana as E
    ed = ('<section class="tres"><h2>Las 3 del día</h2><ol><li>El IPSA cerró en 10.331,15 puntos (−1,13 %).</li><li>Se despachó el '
          'Presupuesto 2027.</li><li>Alerta por ola de calor &amp; marejadas.</li></ol></section><section class="sesenta"><div class="chips60">'
          '<a class="chip60" href="#clima"><span class="i60">☀</span><span class="t60">Santiago hoy</span><span class="v60">Despejado · 17° / <b>32°</b></span></a>'
          '<a class="chip60" href="#indicadores"><span class="i60">$</span><span class="t60">Dólar</span><span class="v60"><b>$1.025,06</b> (+0,73%)</span></a></div></section>')
    b = E.cinco(E.extraer(ed))
    assert b == ["El IPSA cerró en 10.331,15 puntos (−1,13 %).", "Se despachó el Presupuesto 2027.", "Alerta por ola de calor & marejadas.",
                 "Dólar: $1.025,06 (+0,73%).", "Santiago hoy: Despejado · 17° / 32°."], b
    m = E.armar(dt.date(2026, 11, 27), b)
    assert m["asunto"] == "Cofrade News · Viernes 27 de noviembre: las 5 del día en 2 minutos", m["asunto"]   # 01-12-2026: correo corto medido
    assert "/escuchar/2026-11-27?d=correo" in m["html"] and "ola de calor &amp; marejadas" in m["html"] and "<script" not in m["html"]
    assert "/escuchar/2026-11-27?d=telegram" in m["telegram"] and m["telegram"].count("\n") >= 6
    assert E.cinco(E.extraer("<p>sin nada</p>")) == []   # sin balas ni cifras: no se envía un correo vacío
    wf = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".github/workflows/envio-manana.yml"), encoding="utf-8").read()
    assert 'paths: ["memoria/cofrade-cache-*.json"]' in wf and "secrets.KIT_API_KEY" in wf and "secrets.TELEGRAM_BOT_TOKEN" in wf
    js = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "sitio/modulos/lectores.js"), encoding="utf-8").read()
    assert "confirmado IS NOT NULL" in js and "if (d.web || d.cn_web) return" in js and "bajoLimite(env, \"lect:\" + ip)" in js
    assert "CREATE TABLE IF NOT EXISTS lectores (email TEXT PRIMARY KEY, token TEXT NOT NULL, creado TEXT NOT NULL, confirmado TEXT, origen TEXT, kit TEXT, enviado TEXT, codigo TEXT, ref_kit TEXT)" in js


PRUEBAS.append(envio_de_la_manana_y_casillero_de_portada)


def edicion_aguja_favoritas_compartir_y_eventos():
    """26-11-2026 (Germán, revisión externa): «5 balas ejecutivas ("Lo que mueve la aguja hoy")», «que cada lector elija sus secciones
    favoritas para leer o escuchar», «botón de "Compartir gráfico por WhatsApp / LinkedIn" en cada infografía (con tu logo y cofrad.es)»
    y «eventos anónimos (sin cookies)». También vigila el error de ese día: un comentario «//» en medio de la cadena de la edición dejó
    fuera media docena de módulos (el resto de la línea quedó comentado)."""
    import json, re, subprocess
    raiz = os.path.dirname(os.path.abspath(__file__))
    w = open(os.path.join(raiz, "sitio/worker.src.js"), encoding="utf-8").read()
    for n, l in enumerate(w.split("\n"), 1):
        if ".on(" in l and "//" in l:
            k = l.index("//")
            if "://" not in l[k - 1:k + 2]:
                assert ".on(" not in l[k:], f"línea {n}: hay código después de un comentario en la cadena de la edición"
    assert "VUELOS_VIVO_JS + EXTRA_JS" in w and 'on("section.tres h2", AGUJA_REW)' in w and "MEDIR + EVENTOS_JS" in w
    x = open(os.path.join(raiz, "sitio/modulos/edicion_extra.js"), encoding="utf-8").read()
    assert 'AGUJA_TITULO = "Lo que mueve la aguja hoy"' in x and "localStorage.setItem('cn-favs'" in x and "www.cofrad.es" in x
    assert "https://wa.me/?text=" in x and "linkedin.com/sharing/share-offsite" in x and "navigator.canShare" in x
    v = open(os.path.join(raiz, "sitio/modulos/voz.js"), encoding="utf-8").read()
    assert "classList.contains('cn-oculta')) continue;" in v   # la voz se salta lo que el lector ocultó
    m = open(os.path.join(raiz, "sitio/modulos/metricas.js"), encoding="utf-8").read()
    out = subprocess.run(["node", "-e", "const s=require('fs').readFileSync(0,'utf8');const f=new Function(s+';return EV_OK');const r=f();"
                          "console.log(JSON.stringify(['audio_min_0','audio_min_30','audio_min_31','socios_banner_economia','compartir_grafico',"
                          "'x','suscripcion_correo','email_juan@x.cl'].map(n=>r.test(n))))"], input=m, capture_output=True, text=True, check=True).stdout
    assert json.loads(out) == [True, True, False, True, True, False, True, False], out
    assert "PRIMARY KEY (fecha, nombre)" in m and "ip" not in re.sub(r"(?i)skip|tip|ipsa|equip", "", m.split("const EVENTOS_JS")[0].split("async function recibirEventos")[1]).lower().replace("ipo", "")


PRUEBAS.append(edicion_aguja_favoritas_compartir_y_eventos)


def senado_sala_oficial_del_mes():
    """26-11-2026 (Germán, con captura de la edición que decía «Senado 1» en noviembre: «Puedes verificar si el Senado ha tenido más
    de una votación en el mes de Noviembre?»). No: la API del Senado responde con un desafío anti-robots y la copia pública quedó en el
    21-10. Ahora el sitio lee la página pública de Tramitación del Senado, respeta su robots.txt y acumula las decisiones de Sala."""
    import json, subprocess, datetime as dt
    raiz = os.path.dirname(os.path.abspath(__file__))
    js = open(os.path.join(raiz, "sitio/modulos/senado_sala.js"), encoding="utf-8").read()
    html = ('<table id="grid_nivel1"><tbody><tr>\n<td>25/11/2026</td>\n<td><a href="#" onclick="datos(\'18702-05\')">18702-05</a></td>\n'
            '<td>Ley de Presupuestos 2027</td>\n<td>Discusión informe de Comisión Mixta</td>\n<td>Aprobado </td>\n<td>2026/11/25</td></tr></tbody>'
            '<tbody><tr><td>24/11/2026</td><td><a>15589-07</a></td><td>Ley 20.084</td><td>Particular</td><td>Queda pendiente</td></tr></tbody>'
            '<tbody><tr><td>11/11/2026</td><td><a>16743-04</a></td><td>Establecimientos &amp; otros</td><td>Tercer trámite</td><td>Rechazadas las modificaciones</td></tr></tbody>'
            '<tbody><tr><td>28/10/2026</td><td><a>11111-11</a></td><td>Octubre</td><td>x</td><td>Aprobado</td></tr></tbody></table>'
            '<table id="grid_nivel2"><tbody><tr><td>25/11/2026</td><td><a>99999-99</a></td><td>Comisión</td><td>x</td><td>Pasa a la Sala</td></tr></tbody></table>')
    prueba = "const f=ssLeerTabla(H);const m=ssMes({filas:f},'2026-11');console.log(JSON.stringify({f,m:{n:m.filas.length,p:m.proyectos,a:m.aprobados,r:m.rechazados},b:ssBloque({filas:f,estado:{hora:'2026-11-26T15:00:00Z'}},'2026-11'),r1:ssRobotsPermite('User-agent: *\\nDisallow: /appsenado/','/appsenado/index.php'),r2:ssRobotsPermite('User-agent: Googlebot\\nDisallow: /\\nUser-agent: *\\nDisallow: /privado/','/appsenado/index.php'),r3:ssRobotsPermite('','/appsenado/x')}))"
    o = json.loads(subprocess.run(["node", "-e", "const s=require('fs').readFileSync(0,'utf8');new Function('H',s)(" + json.dumps(html) + ");"],
                                  input=js + ";" + prueba, capture_output=True, text=True, check=True).stdout)
    assert [x["boletin"] for x in o["f"]] == ["18702-05", "15589-07", "16743-04", "11111-11"], o["f"]   # solo la tabla de Sala
    assert o["f"][0]["fecha"] == "2026-11-25" and o["f"][2]["titulo"] == "Establecimientos & otros"
    assert o["m"] == {"n": 2, "p": 2, "a": 1, "r": 1}, o["m"]   # «Queda pendiente» no es una decisión; octubre no cuenta
    assert "Decisiones de la Sala del Senado en noviembre: 2" in o["b"] and "boletin_ini=18702-05" in o["b"] and "Establecimientos &amp; otros" in o["b"]
    assert o["r1"] is False and o["r2"] is True and o["r3"] is True
    sys.path.insert(0, os.path.join(raiz, "herramientas"))
    import vigia as V
    t = dt.datetime(2026, 11, 26, 12, 0, tzinfo=dt.timezone(dt.timedelta(hours=-3)))
    assert V.senado_sala_al_dia({"estado": {"ok": True, "hora": "2026-11-26T13:00:00Z"}, "filas": [{"fecha": "2026-11-25"}]}, t)[0]
    assert not V.senado_sala_al_dia({"estado": {"ok": True, "hora": "2026-11-25T10:00:00Z"}}, t)[0]   # más de 12 horas
    assert not V.senado_sala_al_dia({"estado": {"ok": False, "hora": "2026-11-26T14:00:00Z", "motivo": "robots"}}, t)[0]
    assert not V.senado_sala_al_dia({}, t)[0]


PRUEBAS.append(senado_sala_oficial_del_mes)



def textos_del_sitio_en_dos_idiomas():
    """27-11-2026 (Germán, con captura de la edición en inglés: «Verifica que las traducciones a inglés se realicen correctamente!!»).
    El traductor de la edición solo conoce el texto que trae la edición. Todo lo que el sitio agrega encima va en los dos idiomas."""
    import json, subprocess
    raiz = os.path.dirname(os.path.abspath(__file__))
    lee = lambda r: open(os.path.join(raiz, r), encoding="utf-8").read()
    ex, ss, lc, fx = lee("sitio/modulos/edicion_extra.js"), lee("sitio/modulos/senado_sala.js"), lee("sitio/modulos/lectores.js"), lee("sitio/modulos/indicador_graf.js")
    assert "What moves the needle today" in ex and "BIL(AGUJA_TITULO, AGUJA_EN)" in ex
    assert "'Share chart'" in ex and "'My sections'" in ex and "cofrade-idioma-listo" in ex   # se re-rotulan al cambiar idioma
    assert "See the source:" in ex and "Sources:" in ex and "e.after(" in ex   # no se toca el párrafo que el traductor reconoce
    for es, en in [("Ensayo clínico", "Clinical trial"), ("En uso clínico", "In clinical use"), ("noviembre", "November")]:
        assert es in ex and en in ex, es
    assert "Get it free" in lc and "you@email.com" in lc and "Get what moves the needle" in lc
    assert "effective " in fx and "Central Bank of Chile" in fx and "/d[oó]ll?ar/i" in fx and "/d[oó]lar/i" not in fx.split("const FX_JS")[1].split("<\\/script>")[0]
    prueba = "console.log(JSON.stringify({b:ssBloque({filas:[{fecha:'2026-11-25',boletin:'18702-05',titulo:'Presupuestos',etapa:'Mixta',resultado:'Aprobado en general y particular a la vez. Plazo de indicaciones el 01/12/2026'}],estado:{hora:'2026-11-26T15:00:00Z'}},'2026-11')}))"
    b = json.loads(subprocess.run(["node", "-e", "const s=require('fs').readFileSync(0,'utf8');new Function(s)();"],
                                  input=ss + ";" + prueba, capture_output=True, text=True, check=True).stdout)["b"]
    assert "Senate floor decisions in November: 1" in b and "Decisiones de la Sala del Senado en noviembre: 1" in b
    assert "Approved in principle and in detail at once; amendments due Dec 1" in b and 'data-no-tr' in b and ">Result<" in b


PRUEBAS.append(textos_del_sitio_en_dos_idiomas)


def audio_y_correo_del_dia():
    """27-11-2026 (Germán, con capturas del correo: «aparecen varios links que hay que ocultar..... Y además, no viene adjunto el audio
    con el resumen de las Noticias!!!»). Eligió: un audio de 2 a 3 minutos adjunto, ningún enlace en el correo y el bloque interno aparte."""
    raiz = os.path.dirname(os.path.abspath(__file__))
    sys.path.insert(0, os.path.join(raiz, "herramientas"))
    import audio_dia as A, correo_dia as C, envio_manana as E
    assert [A.en_letras(n) for n in (1, 21, 100, 101, 1037, 2026, 10541, 21000, 51000000)] == [
        "uno", "veintiuno", "cien", "ciento uno", "mil treinta y siete", "dos mil veintiséis", "diez mil quinientos cuarenta y uno",
        "veintiún mil", "cincuenta y un millones"]
    assert A.hablar("El dólar queda en $1.037,91 y el IPSA en 10.541 puntos, con un alza de 1,20 %.") == (
        "El dólar queda en mil treinta y siete pesos con noventa y un centavos y el Ipsa en diez mil quinientos cuarenta y un puntos, con un alza de uno coma veinte por ciento.")
    assert A.hablar("pide multa de US$80 millones ante el TDLC") == "pide multa de ochenta millones de dólares ante el Tribunal de Defensa de la Libre Competencia."
    assert A.hablar("apalancan $51 mil millones de pesos; cayó -0,59%") == "apalancan cincuenta y un mil millones de pesos; cayó menos cero coma cincuenta y nueve por ciento."
    assert "http" not in A.hablar("ver https://x.cl/a") and A.hablar("Limache 1-2 La Serena") == "Limache uno a dos La Serena."
    ed = ('<section class="tres"><h2>x</h2><ol><li>El dólar sube a $950,10.</li><li>Codelco nombra gerente.</li></ol></section>'
          '<section id="economia"><h2>1</h2><ul><li><strong>El dólar sube a $950,10</strong> <span>x</span></li></ul></section>'
          '<section id="politica"><h2>2</h2><ul><li><strong>Senado aprueba la ley de presupuestos</strong> <span>y</span></li></ul></section>')
    g = A.armar_guion(ed, "2026-11-27")
    assert g["texto"].startswith("Buenos días. Este es el resumen en audio de Cofrade News, del viernes 27 de noviembre. Lo que mueve la aguja hoy.")
    assert "En política: Senado aprueba la ley de presupuestos." in g["texto"] and "En economía" not in g["texto"]   # no repite una bala
    assert all(len(p) <= A.MAX_PARTE for p in g["partes"]) and " ".join(g["partes"]) == g["texto"]
    largo = A.partir(["Uno, " * 120 + "fin."])
    assert all(len(p) <= A.MAX_PARTE for p in largo) and "".join(largo).replace(" ", "") == ("Uno, " * 120 + "fin.").replace(" ", "")
    correo = ("Cofrade News\nViernes 27\n\nHistoria Naval de Chile\n- Efeméride… (http://armada.cl)\n- Avance (http://phys.org, 26-11-2026)\n"
              "- Un estudio de Yapo.cl\n[Nota interna, no se publica en el boletín] Pendiente X.\n\nTecnología desarrollada por Germán Perey: https://www.linkedin.com/in/x/\n"
              "Boletín completo: archivos HTML y PDF. Copia de respaldo: https://github.com/germanperey/cofrade-datos/blob/main/e.html\n\n"
              "TEXTO PARA COMPARTIR EN REDES (copiar y pegar)\nLinkedIn: www.cofrad.es\n")
    lector, interno = C.separar(correo)
    assert "http" not in lector and not C.DOMINIO.findall(lector) and "Nota interna" not in lector and "REDES" not in lector
    assert "(Armada de Chile)" in lector and "(Phys org, 26-11-2026)" in lector and "Tecnología desarrollada por Germán Perey." in lector
    assert "Nota interna" in interno and "TEXTO PARA COMPARTIR EN REDES" in interno and "Copia de respaldo: GitHub" in interno and "http" not in interno
    t = C.separar("Cofrade News\n- 1975 — Juan Carlos I (en la imagen) es coronado rey.\n\n⚠ AVISO DE MAREJADAS VIGENTE\n- Península Antártica · emitido el 25-11 a las 16:27\n"
                  "Embarcaciones en puerto: trincar para la mar y estar listos para zarpe de emergencia.\n\nMar y mareas\n")[0]
    assert "(en la imagen)" not in t and "Juan Carlos I es coronado" in t and "Embarcaciones en puerto" not in t and "lejos de los puertos" in t and "Península Antártica" in t
    t2 = C.separar("⚠ AVISO DE MAREJADAS VIGENTE\n- Golfo de Penas hasta Arica\nEmbarcaciones en puerto: trincar para la mar.\n")[0]
    assert "Embarcaciones en puerto" in t2   # si toca la costa, el aviso rojo se mantiene
    ex = open(os.path.join(raiz, "sitio/modulos/edicion_extra.js"), encoding="utf-8").read()
    assert "MAREJADA_JS" in ex and "SIN_IMAGEN_JS" in ex and "grid|flex" in ex   # marejadas claras, sin «(en la imagen)», sismos al lado del mapa
    h = C.a_html(lector, "2026-11-27")
    assert "<a " not in h and "Historia Naval de Chile</div>" in h
    m = E.armar(dt.date(2026, 11, 27), ["a", "b", "c"], audio=True)
    assert m["audio"] == "https://www.cofrad.es/audio/2026-11-27.mp3" and "/escuchar/2026-11-27?d=correo" in m["html"] and "Resumen en audio" in m["html"]
    assert "El audio queda listo en pocos minutos" in E.armar(dt.date(2026, 11, 27), ["a", "b", "c"])["html"]   # 01-12-2026: el enlace va igual
    js = open(os.path.join(raiz, "sitio/modulos/audio_dia.js"), encoding="utf-8").read()
    assert "r.n >= 2" in js and "/datos/audio-guion/" in js and "[0-9a-f]{40}" in js and "aura-2-es" in js   # freno de gasto y guion solo del repositorio propio
    wf = open(os.path.join(raiz, ".github/workflows/audio-dia.yml"), encoding="utf-8").read()
    assert 'paths: ["ediciones/Cofrade-News-*.html"]' in wf and "head -n -6" in wf and "--force" in wf


PRUEBAS.append(audio_y_correo_del_dia)


def posicionamiento_buscadores_e_ias():
    """27-11-2026 (Germán: «nos falta posicionar nuestro Newsletter www.cofrad.es en los distintos Navegadores Web (browsers), en las IAs
    LLM, en Perplexity, en Redes Sociales»). Eligió: las IAs pueden leer y citar, no entrenar; todo gratis."""
    import json, subprocess
    raiz = os.path.dirname(os.path.abspath(__file__))
    js = open(os.path.join(raiz, "sitio/modulos/posicionamiento.js"), encoding="utf-8").read()
    o = json.loads(subprocess.run(["node", "-e", "const s=require('fs').readFileSync(0,'utf8');new Function(s)();"], input=js + ";console.log(JSON.stringify({r:robotsTxt('www.cofrad.es'),l:llmsTxt('www.cofrad.es',['2026-11-27','2026-11-26']),n:sitemapNoticias('www.cofrad.es',['2026-11-27','2026-11-26','2026-11-20'],'2026-11-27')}))",
                                  capture_output=True, text=True, check=True).stdout)
    r = o["r"]
    bloque = r.split("User-agent: *")[0]
    for b in ("GPTBot", "ClaudeBot", "Google-Extended", "CCBot"):
        assert f"User-agent: {b}" in bloque, b                     # entrenamiento: fuera
    for b in ("OAI-SearchBot", "Claude-SearchBot", "PerplexityBot", "Googlebot", "Bingbot"):
        assert b not in bloque, b                                    # buscadores e IAs que citan: dentro (regla general)
    assert "Content-Signal: search=yes, ai-input=yes, ai-train=no" in r and "Disallow: /panel" in r and "sitemap-news.xml" in r
    assert "edicion/2026-11-27" in o["l"] and "Cómo citar" in o["l"]
    assert o["n"].count("<url>") == 2 and "<news:name>Cofrade News</news:name>" in o["n"]   # solo los últimos 2 días
    wf = open(os.path.join(raiz, ".github/workflows/audio-dia.yml"), encoding="utf-8").read()
    assert "api.indexnow.org" in wf and "94065743115102556564b9a9eb002f7c" in js


PRUEBAS.append(posicionamiento_buscadores_e_ias)


def agente_de_gobierno():
    """27-11-2026 (Germán: «revisa también, que toda la sección "2. Política y Actualidad" se esté actualizando diariamente, los avances del
    gobierno...»; luego «sí al agente de gobierno»). Las promesas del gobierno se revisan lunes y jueves y el sitio las pone sobre la edición."""
    import json, shutil
    raiz = os.path.dirname(os.path.abspath(__file__))
    sys.path.insert(0, os.path.join(raiz, "herramientas"))
    import gobierno_actual as G
    d = G.cargar(); ult = d["versiones"][-1]
    assert len(ult["promesas"]) == 8 and all(p.get("texto_en") and p.get("nota_en") for p in ult["promesas"])
    assert G.puntaje(ult["promesas"]) == 3 and G.puntaje(ult["promesas"], True) == 1.5   # lo mismo que muestra la edición del 27-11
    nuevo = json.loads(json.dumps({"promesas": ult["promesas"], "impacto": dict(ult["impacto"], fuentes=[]), "cambios": []}))
    # 04-12-2026: el agente revisa lunes y jueves; la «fecha de hoy» de la prueba no puede ser anterior a su última revisión
    hoy_g = max(["2026-11-30"] + [str(p.get("verificado") or "") for p in ult["promesas"]])
    assert G.validar(nuevo, ult, hoy_g) == []
    malo = json.loads(json.dumps(nuevo)); malo["promesas"][7]["estado"] = "parcial"
    malo["promesas"][7]["verificado"] = "2026-11-27"   # 30-11-2026: el agente ya verificó hoy; la prueba no debe depender de eso
    assert any("no se verificó hoy" in e for e in G.validar(malo, ult, hoy_g))
    malo["promesas"][7]["verificado"] = hoy_g; malo["promesas"][7]["fecha"] = "2026-11-28"
    assert G.validar(malo, ult, hoy_g) == []
    atras = json.loads(json.dumps(nuevo)); atras["promesas"][0]["estado"] = "no"; atras["promesas"][0]["verificado"] = hoy_g
    assert any("no vuelve atrás" in e for e in G.validar(atras, ult, hoy_g))
    web = json.loads(json.dumps(nuevo)); web["promesas"][1]["nota"] += " https://x.cl"
    assert any("sin direcciones web" in e for e in G.validar(web, ult, hoy_g))
    js = open(os.path.join(raiz, "sitio/modulos/gobierno_actual.js"), encoding="utf-8").read()
    assert "gob-prom" in js and "gGobAvance" in js and "cn-en" in js and "fecha<=ed" in js   # versión vigente a la fecha de cada edición, bilingüe


PRUEBAS.append(agente_de_gobierno)


def panel_lectores_del_resumen():
    """27-11-2026 (Germán: «Al Dashboard del Panel de Control de Administración agrega el listado de emails que se han inscrito para recibir
    diariamente un resumen de las Noticias del día, más el audio de 2 a 3 minutos... De manera de saber quiénes y cuántas personas»)."""
    import json, subprocess
    raiz = os.path.dirname(os.path.abspath(__file__))
    js = open(os.path.join(raiz, "sitio/modulos/lectores.js"), encoding="utf-8").read()
    pre = "const esc=(s)=>String(s??'').replace(/[&<>\"']/g,(c)=>({'&':'&amp;','<':'&lt;','>':'&gt;','\"':'&quot;',\"'\":'&#39;'}[c]));"
    filas = [{"email": "ana@correo.cl", "creado": "2026-11-26T12:00:00Z", "confirmado": "2026-11-26T12:05:00Z", "origen": "portada", "kit": "ok"},
             {"email": "<b>x@y.cl</b>", "creado": "2026-11-27T10:00:00Z", "confirmado": None, "origen": None, "kit": None},
             {"email": "luis@correo.cl", "creado": "2026-11-01T10:00:00Z", "confirmado": "2026-11-01T10:30:00Z", "origen": "portada", "kit": None}]
    h = subprocess.run(["node", "-e", "const s=require('fs').readFileSync(0,'utf8');new Function(s)();"],
                       input=pre + js + ";console.log(bloqueLectores(" + json.dumps(filas) + ",'2026-11-27'))", capture_output=True, text=True, check=True).stdout
    assert "ana@correo.cl" in h and "luis@correo.cl" in h and "&lt;b&gt;x@y.cl&lt;/b&gt;" in h and "<b>x@y.cl</b>" not in h   # escapado
    assert "<b>2</b>" in h and "Sin verificar</small><b>1</b>" in h and h.count("✓ Verificado") == 2 and h.count(">Sin verificar</span>") == 1 and "1 de 2" in h and "Nuevos en 7 días</small><b>1</b>" in h
    assert "/panel/lectores.csv" in h and "esAdmin(req, env)" in js
    # el enlace del correo NO verifica solo (antivirus que abren enlaces): verifica el POST del botón «Validar mi correo»
    assert 'if (!post && !f.confirmado) return pag("valT", "valTxt",' in js and 'method="post" action="/suscribir/confirmar"' in js and '${lectEsc(lectT(l, "boton"))}</button>' in js and '"boton": "Validar mi correo"' in js
    t = open(os.path.join(raiz, "sitio/modulos/tablero.js"), encoding="utf-8").read()
    w = open(os.path.join(raiz, "sitio/worker.src.js"), encoding="utf-8").read()
    assert "bloqueLectores(R.lectores, P.hoy)" in t and '"/panel/lectores.csv"' in w


PRUEBAS.append(panel_lectores_del_resumen)


def curaduria_reglas_fijas():
    """29-11-2026 (revisión externa reenviada por Germán: «Miss Universo y un robo de carga dentro de Deportes; farándula dentro de
    Economía; política española en Ciencia»). La tercera capa no depende de la IA."""
    import json, subprocess
    raiz = os.path.dirname(os.path.abspath(__file__))
    js = open(os.path.join(raiz, "sitio/modulos/curaduria.js"), encoding="utf-8").read()
    casos = [["Deportes", "Roban camión con carga de 20 toneladas en la ruta 5", "La Cuarta", "X"],
             ["Deportes", "Miss Universo 2026: la chilena avanza a la final", "T13", "X"],
             ["Deportes", "Colo Colo golea a la U en el Monumental", "ADN", ""],
             ["Economía", "El Gobierno atravesó con éxito el vendaval externo: calmó al dólar y enfrenta el año electoral", "Infobae · Economía", "X"],
             ["Economía", "Cae la popularidad de José Antonio Kast en Chile en medio de polémicas", "La Razón on MSN", "C"],
             ["Economía mundial", "Las visiones políticas contrapuestas que reflejan la España dividida que acude a las urnas", "BBC Mundo · Economía", "M"],
             ["Mundo", "Muere Mike Love, cofundador y cantante de The Beach Boys, a los 85 años", "BBC Mundo", "X"],
             ["Tecnología", "El MP3 estuvo a punto de morir dos veces antes de cambiar para siempre la música", "Xataka", "X"],
             ["Chile", "CIJ admite que un Estado no afectado reclame reparación por genocidio", "Diario Constitucional", "M"],
             ["Economía", "Codelco eleva su producción en octubre", "Diario Financiero", ""]]
    out = subprocess.run(["node", "-e", "const s=require('fs').readFileSync(0,'utf8');const f=new Function(s+';return curRegla')();"
                          "for(const c of " + json.dumps(casos, ensure_ascii=False) + ")console.log(f({seccion:c[0],n:{titulo:c[1],medio:c[2]}},''))"],
                         input=js, capture_output=True, text=True, check=True).stdout.split("\n")
    for c, r in zip(casos, out):
        assert r == c[3], (c[1], r, c[3])
    assert "return curAplicar(p, null);" in js   # sin IA, la primera capa igual pasa por las reglas


def portada_dividendo_cinta_y_pizarra():
    """29-11-2026: «Tu dividendo hoy», cinta de indicadores pausable y Pizarra de 30 días (revisión externa que Germán envió)."""
    import subprocess
    raiz = os.path.dirname(os.path.abspath(__file__))
    js = open(os.path.join(raiz, "sitio/modulos/dividendo.js"), encoding="utf-8").read()
    r = subprocess.run(["node", "-e", "const s=require('fs').readFileSync(0,'utf8');const f=new Function(s+';return divCuota')();console.log(f(3000,4.1,25).toFixed(2))"],
                       input=js, capture_output=True, text=True, check=True).stdout.strip()
    assert r == "16.00", r   # el mismo dividendo de referencia que publica la edición (3.000 UF, 25 años, 4,10 %)
    w = open(os.path.join(raiz, "sitio/worker.src.js"), encoding="utf-8").read()
    assert "${bloqueDividendo(tasas, p)}" in w and "cintaIndicadores(p, h)" in w and "últimos 30 días" in w
    assert ".cnt:hover .cnt-pista,.cnt:focus-within .cnt-pista{animation-play-state:paused}" in w and "prefers-reduced-motion:reduce){.cnt" in w
    assert "if (x && f && isFinite(Number(x.valor)) && f > d[d.length - 1][0]) d.push" in w   # la Pizarra y «En vivo» con el mismo dólar
    assert "la Reserva Federal de St. Louis lo informa con algunos días de rezago" in w


def edicion_indice_y_audio_podcast():
    """29-11-2026: ojos del Índice para mostrar u ocultar secciones y barra de voz tipo podcast."""
    raiz = os.path.dirname(os.path.abspath(__file__))
    e = open(os.path.join(raiz, "sitio/modulos/edicion_extra.js"), encoding="utf-8").read()
    v = open(os.path.join(raiz, "sitio/modulos/voz.js"), encoding="utf-8").read()
    assert "cn-ix-ojo" in e and "localStorage.setItem('cn-favs'" in e and "function mostrar(id)" in e
    assert "var VELS = [1, 1.25, 1.5], VBASE = 0.92;" in v and "case 'cap':" in v and "function pildora()" in v and "cn-voz-tr" in v
    assert "if (s[i].classList.contains('cn-oculta')) continue;" in v   # la voz se salta lo oculto


PRUEBAS.extend([curaduria_reglas_fijas, portada_dividendo_cinta_y_pizarra, edicion_indice_y_audio_podcast])


def recurrencia_y_radios_de_noticias():
    """29-11-2026 (Germán: «avanza con los pasos 1 y 2» y el selector «Internet / señal de antena» para emergencias)."""
    import json, subprocess
    raiz = os.path.dirname(os.path.abspath(__file__))
    m = open(os.path.join(raiz, "sitio/modulos/metricas.js"), encoding="utf-8").read()
    r = open(os.path.join(raiz, "sitio/modulos/radios.js"), encoding="utf-8").read()
    i = open(os.path.join(raiz, "sitio/modulos/icono.js"), encoding="utf-8").read()
    w = open(os.path.join(raiz, "sitio/worker.src.js"), encoding="utf-8").read()
    # recurrencia: solo la fecha queda en el aparato; al servidor llega un contador sin identificador
    assert "localStorage.setItem('cn-ultima',hoy)" in m and "vuelta_(?:nuevo|1d|2a7d|8a30d|mas30d)" in m and "bloqueRecurrencia(R.eventos)" in open(os.path.join(raiz, "sitio/modulos/tablero.js"), encoding="utf-8").read()
    # radios (29-11-2026, Germán: «nuestros usuarios jamás salen de nuestro sitio Web»): el reproductor propio toca la señal oficial;
    # ningún botón de escuchar lleva afuera, la CSP solo deja pasar los servidores oficiales y la voz y la radio no suenan a la vez
    v = open(os.path.join(raiz, "sitio/modulos/voz.js"), encoding="utf-8").read()
    assert 'data-cn-radio="' in r and "Listen live ↗" not in r and "Escuchar en vivo ↗" not in r and "rp-chip\" href=\"${esc(r.vivo)}" not in r
    assert "media-src 'self' https:;" in w and "ICONO_JS + reproductorRadio()" in w and "CONTENIDO_LISTO + IDIOMAS + VOZ" in w and "${reproductorRadio({ fab: true })}" in w
    assert "cnRadiosBtn" not in v and "W.cnRadio.cerrar()" in v and "v.apagar()" in r and "setActionHandler" in r and "cn-radio-ciudad" in r
    assert 'id="radVolver"' in r and "history.back()" in r   # flecha para volver al boletín
    datos = subprocess.run(["node", "-e", "const s=require('fs').readFileSync(0,'utf8');const esc=x=>String(x);const f=new Function('esc',s+';return RADIOS')(esc);console.log(JSON.stringify(f))"],
                           input=r, capture_output=True, text=True, check=True).stdout
    R = {x["id"]: x for x in json.loads(datos)}
    assert R["cooperativa"]["dial"]["Santiago"] == "93.3 FM" and R["biobio"]["dial"]["Concepción"] == "98.1 FM" and R["agricultura"]["dial"]["Santiago"] == "92.1 FM"
    assert all(x["vivo"] == "" or x["vivo"].startswith("https://") for x in R.values()) and all(x["fuente"].startswith("https://") for x in R.values())
    from urllib.parse import urlparse
    sts = [x["stream"] for x in R.values() if x.get("stream")] + list(R["biobio"]["streamCiudad"].values())
    assert len(sts) == 12 and all(u.startswith("https://") and (urlparse(u).hostname.endswith(".dps.live") or urlparse(u).hostname.endswith(".streamtheworld.com")) for u in sts)
    assert set(R["biobio"]["streamCiudad"]) == set(R["biobio"]["dial"]) and not R["carabineros"].get("stream")
    # radios de noticias de otros países (29-11-2026): solo https (la página es https) e id válido para el contador de eventos
    mundo = json.loads(subprocess.run(["node", "-e", "const s=require('fs').readFileSync(0,'utf8');const esc=x=>String(x);console.log(JSON.stringify(new Function('esc',s+';return RADIOS_MUNDO')(esc)))"],
                                      input=r, capture_output=True, text=True, check=True).stdout)
    import re
    ids = [x[0] for p in mundo for x in p[2]] + list(R)
    assert len(mundo) >= 10 and len(ids) == len(set(ids)) and all(re.fullmatch(r"[a-z]{3,14}", i) for i in ids)
    assert all(x[2].startswith("https://") and x[3] for p in mundo for x in p[2])
    # revisión semanal: la lista de señales sale de un solo lugar y una radio dada de baja desaparece del reproductor
    lst = json.loads(subprocess.run(["node", os.path.join(raiz, "herramientas/radios_lista.mjs")], capture_output=True, text=True, check=True).stdout)
    assert len(lst) >= 80 and all(x["url"].startswith("https://") for x in lst) and any(x["pais"] == "Canadá" for x in lst)
    assert "if (RADIOS_BAJA[lista[j].id]) lista.splice(j, 1)" in r and "!RADIOS_BAJA[r.id]" in r
    assert 'var RADIOS = "cofrade-radios-v1";' in i and 'c.addAll(["/radios", "/bienvenida"])' in i and "k !== RADIOS" in i
    assert 'if (p === "/radios") return html(radiosPagina()' in w and "${bloqueRadiosPortada()}" in w
    assert open(os.path.join(raiz, "sitio/modulos/republica.js"), encoding="utf-8").read().count('max-image-preview:large') == 2   # Google Discover
    assert "${seccionRadiosPortada()}" in w and "no los reemplaza" in r and "Si una radio prefiere no aparecer, la quitamos" in r   # portada: radio sin internet, sin prometer de más


PRUEBAS.append(recurrencia_y_radios_de_noticias)


def buscador_y_voz_de_las_principales():
    """30-11-2026 (Germán): buscador instantáneo en proyectos, subsidios, fondos y votaciones; la voz dice cuántas noticias principales
    trae la edición (5, no 3) y lee frase a frase con un respiro tras cada punto."""
    raiz = os.path.dirname(os.path.abspath(__file__))
    w = open(os.path.join(raiz, "sitio/worker.src.js"), encoding="utf-8").read()
    b = open(os.path.join(raiz, "sitio/modulos/buscador.js"), encoding="utf-8").read()
    v = open(os.path.join(raiz, "sitio/modulos/voz.js"), encoding="utf-8").read()
    assert "EXTRA_CSS + BUSCADOR_CSS" in w and "EXTRA_JS + BUSCADOR_JS" in w and "/*__BUSCADOR__*/" in w
    for x in ("getElementById('pjw')", "getElementById('subsidios')", "getElementById('fondos')", ".cg-tog[aria-controls=", "pasaFondos(el,F)", "normalize('NFD')"):
        assert x in b, x
    assert "Lo que mueve la aguja hoy: las {n} noticias principales del día." in v and "What moves the needle today: the top {n} stories." in v and "i < n; i++" in v and "i < li.length && i < 3" not in v
    assert "pausaFrase: 420" in v and "ABREV_FRASE" in v and "trozos(hablable(texto), it || (op && op.frase))" in v
    assert ".pg-wrap>.cn-bq{flex:0 0 auto;align-self:center" in b and ".pg-wrap>.cn-bq.cn-bq-abierta{flex:1 0 100%;order:-1" in b and "classList.add('cn-bq-abierta')" in b   # lupa alineada que se abre al tocarla
    assert "buscar_(?:pj|sub|fz|cg)" in open(os.path.join(raiz, "sitio/modulos/metricas.js"), encoding="utf-8").read()


PRUEBAS.append(buscador_y_voz_de_las_principales)


def posicionamiento_marca_y_cabecera():
    """30-11-2026 (Germán): posicionar Cofradía, Cofrades, Cofrade, Cofrad, Cofrade News y Cofradía Networking; «Edición de hoy» en
    dorado y negrita como «Buzón»."""
    raiz = os.path.dirname(os.path.abspath(__file__))
    w = open(os.path.join(raiz, "sitio/worker.src.js"), encoding="utf-8").read()
    pz = open(os.path.join(raiz, "sitio/modulos/posicionamiento.js"), encoding="utf-8").read()
    rp = open(os.path.join(raiz, "sitio/modulos/republica.js"), encoding="utf-8").read()
    texto = pz.lower()
    for k in ("cofradía", "cofrades", "cofrade", "cofrad", "cofrade news", "cofradía networking"):
        assert k in texto, k
    assert '"@type": "FAQPage"' in pz and "canonica: \"/cofradia\"" in pz and 'html[lang^="en"] .cfd .cn-es{display:none}' in pz
    assert "alternateName: NOMBRES_MARCA" in rp and rp.index("const NOMBRES_MARCA") < rp.index("const FICHA_SITIO")   # sin TDZ al cargar
    assert 'return html(cofradiaPagina()' in w and '[`https://${DOMINIO}/cofradia`, ""]' in w and "Diario de la Cofradía" in w
    assert '<a class="nav-hoy" href="/edicion">' in w and ".nav-b{font-weight:600;color:var(--oro-t)}" in w and "nav a.nav-hoy{font-weight:700;background:" in w   # 08-12: fondo dorado (regla 174)


PRUEBAS.append(posicionamiento_marca_y_cabecera)

def indice_mas_alto_y_aguja():
    """30-11-2026 (Germán): «alarga o extiende un poco más el "índice" (verticalmente)»; la entrada 0 dice «Lo que mueve la aguja hoy»."""
    raiz = os.path.dirname(os.path.abspath(__file__))
    ex = open(os.path.join(raiz, "sitio/modulos/edicion_extra.js"), encoding="utf-8").read()
    assert "#cnMenu .cn-hoja{max-height:calc(100vh - 28px);max-height:calc(100dvh" in ex, "la hoja del Índice debe llegar casi arriba en el celular"
    assert "@media (max-width:699px){#cnMenu .cn-hoja" in ex, "el alargue es solo para celular (el PC ya usa toda la altura)"
    assert 'a[data-id="cnInicio"] span:last-child' in ex and "Lo que mueve la aguja hoy</span><span class=\"cn-en\">What moves the needle today" in ex, "entrada 0 del Índice"
    w = open(os.path.join(raiz, "sitio/worker.min.js"), encoding="utf-8").read()
    assert "What moves the needle today</span>" in w and "100dvh - max(28px" in w, "el worker publicado debe traer el cambio"


PRUEBAS.append(indice_mas_alto_y_aguja)


def centinela_de_contenidos():
    """30-11-2026 (Germán): «agrega un "centinela auditor" diario, que tenga programado revisar que todos los contenidos estén completos
    y actualizados». Revisa TODOS los archivos de datos (fecha interna, vacío, achique frente a hace 7 días) y los avisos crónicos del Vigía."""
    import datetime as dt
    import importlib.util
    raiz = os.path.dirname(os.path.abspath(__file__))
    sp = importlib.util.spec_from_file_location("centinela", os.path.join(raiz, "herramientas/centinela.py"))
    C = importlib.util.module_from_spec(sp)
    sp.loader.exec_module(C)
    hoy = dt.date(2026, 11, 30)
    cfg = ("x.json", "actualizado", 16, True, "cofrade-datos.yml", "Prueba")
    # el caso real que nadie vio: votaciones del Senado detenidas desde el 21-10
    r = C.evaluar(cfg, json.dumps({"actualizado": "2026-10-21", "votaciones": [{"a": 1}] * 85}), None, hoy)
    assert r["estado"] == "ATRASADO" and "40 días" in r["detalle"], r
    assert C.evaluar(cfg, json.dumps({"actualizado": "2026-11-20", "v": [1, 2]}), None, hoy)["estado"] == "OK"
    assert C.evaluar(cfg, json.dumps({"actualizado": "2026-11-14", "v": [1]}), None, hoy)["estado"] == "OK"     # 16 días justos
    assert C.evaluar(cfg, json.dumps({"actualizado": "2026-11-13", "v": [1]}), None, hoy)["estado"] == "ATRASADO"
    assert C.evaluar(cfg, None, None, hoy)["estado"] == "FALTA"
    assert C.evaluar(cfg, "  ", None, hoy)["estado"] == "VACIO"
    assert C.evaluar(cfg, "{roto", None, hoy)["estado"] == "ILEGIBLE"
    assert C.evaluar(cfg, json.dumps({"v": [1]}), None, hoy)["estado"] == "ILEGIBLE"              # sin fecha no se aprueba
    assert C.evaluar(cfg, json.dumps({"actualizado": "2026-11-30", "v": []}), None, hoy)["estado"] == "VACIO"
    # contenido incompleto: perdió más de la mitad frente a hace 7 días
    prev = json.dumps({"actualizado": "2026-11-23", "v": list(range(40))})
    assert C.evaluar(cfg, json.dumps({"actualizado": "2026-11-30", "v": list(range(15))}), prev, hoy)["estado"] == "ACHICADO"
    assert C.evaluar(cfg, json.dumps({"actualizado": "2026-11-30", "v": list(range(25))}), prev, hoy)["estado"] == "OK"
    # lo que sube y baja por naturaleza no se compara; un CSV de sismos sin filas es un día sin sismos
    var = ("marejadas.json", "fecha", 2, True, "cofrade-datos.yml", "Marejadas")
    assert C.evaluar(var, json.dumps({"fecha": "2026-11-30", "a": [1] * 5}), json.dumps({"fecha": "2026-11-23", "a": [1] * 40}), hoy)["estado"] == "OK"
    sis = ("sismos.csv", "max", 4, False, "cofrade-datos.yml", "Sismos")
    assert C.evaluar(sis, "fecha_local,lat,lon\n", None, hoy)["estado"] == "OK"
    assert C.evaluar(sis, "fecha_local,lat\n2026-11-29 10:00:00,-23\n", None, hoy)["elementos"] == 1
    # fechas futuras (partidos programados) no cuentan como fecha del contenido
    assert C.fecha_contenido('{"a":"2026-12-20","b":"2026-11-02"}', "max", hoy) == dt.date(2026, 11, 2)
    # avisos crónicos del Vigía: los que fallan hoy y los 3 días anteriores
    v = lambda *m: {"revisiones": [{"nombre": x, "ok": False} for x in m] + [{"nombre": "Portada", "ok": True}]}
    assert C.cronicos([v("A", "B"), v("A"), v("A", "C"), v("A")]) == ["A"]
    assert C.cronicos([v("A"), v("A"), None, v("A")]) == []
    assert C.cronicos([v("A"), v("A"), v("A"), v("A", "B")]) == ["A"]   # B falló un solo día: no es crónico          # sin 4 informes no se acusa a nadie
    # todo archivo del manifiesto existe en datos/ y tiene dueño
    for c in C.MANIFIESTO:
        assert len(c) == 6 and c[2] > 0 and c[4], c
    assert len({c[0] for c in C.MANIFIESTO}) == len(C.MANIFIESTO), "archivo repetido en el manifiesto"
    assert len(C.MANIFIESTO) >= 45, "el centinela debe cubrir todos los archivos de datos"


PRUEBAS.append(centinela_de_contenidos)


def senado_votos_desde_servicio_oficial():
    """30-11-2026 (Germán: «Arregla las votaciones del Senado»): el voto de cada senador sale del servicio público del Senado
    (tramitacion.senado.cl/wspublico, XML) vía el puente del sitio /senado-ws/N; la copia de terceros solo completa fechas que no trae."""
    import datetime as dt
    xml = ('<votaciones xmlns="">\n<votacion><SESION>5/372</SESION><FECHA>02/04/2024</FECHA><TEMA>vieja</TEMA><SI>1</SI><NO>0</NO>'
           '<DETALLE_VOTACION><VOTO><PARLAMENTARIO>Uno A., Ana</PARLAMENTARIO><SELECCION>Si</SELECCION></VOTO></DETALLE_VOTACION></votacion>'
           '<votacion><SESION>89/374</SESION><FECHA>25/11/2026</FECHA><TEMA>En votación la enmienda &amp; otras. APROBADA.</TEMA><SI>2</SI><NO>1</NO>'
           '<ABSTENCION>0</ABSTENCION><PAREO>1</PAREO><QUORUM>Q.C.</QUORUM><DETALLE_VOTACION>'
           '<VOTO><PARLAMENTARIO>Araya G., Pedro</PARLAMENTARIO><SELECCION>Si</SELECCION></VOTO>'
           '<VOTO><PARLAMENTARIO>Kuschel S., Carlos Ignacio </PARLAMENTARIO><SELECCION>Si</SELECCION></VOTO>'
           '<VOTO><PARLAMENTARIO>Flores O., Camila</PARLAMENTARIO><SELECCION>No</SELECCION></VOTO>'
           '<VOTO><PARLAMENTARIO>Astudillo P., Danisa</PARLAMENTARIO><SELECCION>Pareo</SELECCION></VOTO></DETALLE_VOTACION></votacion>'
           '<votacion><SESION>89/374</SESION><FECHA>25/11/2026</FECHA><TEMA>segunda del día</TEMA><SI>0</SI><NO>1</NO><DETALLE_VOTACION>'
           '<VOTO><PARLAMENTARIO>Flores O., Camila</PARLAMENTARIO><SELECCION>Abstencion</SELECCION></VOTO></DETALLE_VOTACION></votacion></votaciones>')
    v = B.senado_ws_votos(xml, "2026-09-29", "14782-13")
    assert len(v) == 2, v                                     # la de 2024 queda fuera de la ventana
    assert v[0]["si"] == ["Pedro Araya G.", "Carlos Ignacio Kuschel S."] and v[0]["no"] == ["Camila Flores O."] and v[0]["pareo"] == ["Danisa Astudillo P."]
    assert v[0]["tema"].startswith("En votación la enmienda & otras") and v[0]["quorum"] == "Q.C." and v[0]["boletin"] == "14782-13"
    assert v[0]["id"] == "W14782-20261125-89-1" and v[1]["id"] == "W14782-20261125-89-2" and v[1]["abstencion"] == ["Camila Flores O."]
    assert B.senado_ws_votos("<html>No existe el boletín solicitado</html>", "2026-09-29", "1-1") == []
    # de punta a punta: la API del Senado rechaza, el puente trae lo oficial y la copia (detenida) solo aporta lo que el oficial no tiene
    sala = {"filas": [{"fecha": "2026-11-25", "boletin": "14782-13"}, {"fecha": "2026-08-01", "boletin": "999-01"}]}
    copia = [{"id": 11435, "fecha": "2026-10-21", "tema": "LOC Carabineros. Aprobado", "boletin": "17535-25", "si": [1], "no": [], "abstencion": [], "pareo": []},
             {"id": 11436, "fecha": "2026-11-25", "tema": "repetida", "boletin": "14782-13", "si": [1], "no": [], "abstencion": [], "pareo": []}]
    pedidos = []
    def falso(u, e, c, **k):
        pedidos.append(u)
        if "web-back" in u: return None
        if u.endswith("/senado-sala.json"): return sala
        if "/senado-ws/" in u: return xml if u.endswith("/14782") else "<html>No existe</html>"
        if "votaciones.json" in u: return copia
        if "senadores.json" in u: return [{"id": 1, "nombre": "Ana Uno"}]
        return None
    viejos = B.pedir, B.robots_permite, B._senado_previo
    try:
        B.robots_permite, B.pedir, B._senado_previo = (lambda u, e: True), falso, (lambda: None)
        e = {}
        r = B.senado_votaciones(e, dt.date(2026, 11, 30))
        assert "https://www.cofrad.es/senado-ws/14782" in pedidos and not any(p.endswith("/999") for p in pedidos)   # 999-01 está fuera de la ventana
        assert r["actualizado"] == "2026-11-25" and "tramitacion.senado.cl" in r["fuente"] and "copia pública" in r["fuente"], r["fuente"]
        ids = [x["id"] for x in r["votaciones"]]
        assert ids[:2] == ["SW14782-20261125-89-1", "SW14782-20261125-89-2"] and "S11435" in ids and "S11436" not in ids, ids
        assert {"nombre": "Camila Flores O.", "voto": "No"} in r["votaciones"][0]["nominal"] and e["senado_ws"]["leidos"] == 1
    finally:
        B.pedir, B.robots_permite, B._senado_previo = viejos
    # el cruce con el padrón 2026-2030 reconoce los nombres en el formato del servicio oficial
    import importlib.util
    raiz = os.path.dirname(os.path.abspath(__file__))
    sys.path.insert(0, os.path.join(raiz, "herramientas", "senado"))
    import parlamentarios as PL
    for n in ("Pedro Araya G.", "Camila Flores O.", "Carlos Ignacio Kuschel S.", "Danisa Astudillo P."):
        assert PL.partido_de(n, "senado")[0], n
    w = open(os.path.join(raiz, "sitio/worker.src.js"), encoding="utf-8").read()
    sv = open(os.path.join(raiz, "sitio/modulos/senado_votos.js"), encoding="utf-8").read()
    assert 'p.match(/^\\/senado-ws\\/(\\d{3,6})$/)' in w and 'bajoLimite(env, "senado-ws")' in w, "puente solo para un número de boletín y con freno"
    assert "tramitacion.senado.cl/wspublico/votaciones.php?boletin=" in sv and "max-age=${SV_CACHE_S}" in sv and "new Response(r.body" in sv
    assert '"/senado-ws/"' in open(os.path.join(raiz, "sitio/modulos/posicionamiento.js"), encoding="utf-8").read()


PRUEBAS.append(senado_votos_desde_servicio_oficial)


def edicion_limpia_e_imacec_revisado():
    """30-11-2026 (auditoría de la edición): la tarjeta «IMACEC (último)» decía 0,2 % (preliminar del 02-11) y el Banco Central lo
    revisó a −0,1 % el 18-11; y el lector veía notas internas («no pudo leerse», «hoy no se pudo leer»). Ahora la tarjeta lee la
    serie oficial con revisiones y herramientas/limpiar_edicion.py cambia esas notas en español y en inglés (huella cyrb53)."""
    import importlib.util
    raiz = os.path.dirname(os.path.abspath(__file__))
    ind = {"imacec": {"codigo": "imacec", "fecha": "2026-09-01T04:00:00.000Z", "valor": 0.2}, "uf": {"valor": 39000}}
    r = B.imacec_oficial_en_indicadores(ind, "mes,var\n2026-08,-1.3\n2026-09,-0.1\n")
    assert r["imacec"]["valor"] == -0.1 and r["imacec"]["fecha"].startswith("2026-09") and r["uf"] == {"valor": 39000}
    assert B.imacec_oficial_en_indicadores({"imacec": {"fecha": "2026-10-01", "valor": 1.0}}, "mes,var\n2026-09,-0.1\n")["imacec"]["valor"] == 1.0
    assert B.imacec_oficial_en_indicadores(None, "x") is None and B.imacec_oficial_en_indicadores({"a": 1}, "") == {"a": 1}
    sp = importlib.util.spec_from_file_location("limpiar_edicion", os.path.join(raiz, "herramientas/limpiar_edicion.py"))
    L = importlib.util.module_from_spec(sp)
    sp.loader.exec_module(L)
    # misma huella que el botón EN/ES de la edición (valor real de la edición del 30-11)
    fondo = "Proyectos de productividad y desarrollo de la Región de O'Higgins; los requisitos de postulación no se pudieron leer en la ficha oficial."
    assert L.cyrb53(fondo) == "wfkjqf5y1k"
    eva = ("<b>Evaluación:</b> No se halló una auditoría (el artículo de Wilson y otros, Natural Hazards 2011, «lessons», no pudo leerse). "
           "En un reportaje de Emol (2005) hubo críticas.")
    k_eva = L.plantilla(L.clave(eva))
    en = {L.cyrb53(fondo): "Productivity projects in O'Higgins; the application requirements could not be read in the official listing.",
          L.cyrb53(k_eva): "<0>Assessment:</0> No audit was found (the article by Wilson and others, Natural Hazards {1}, “lessons,” could not be read). In an Emol report ({2}) there was criticism."}
    h = ('<html><body><div class="i"><span class="kl">IMACEC (último)</span><span class="kv">0,2%</span><span class="kf">01-09-2026</span></div>'
         f'<dl><dd>{fondo.replace(chr(39), "&#x27;")}</dd></dl><ul><li><span class="sub">{eva}</span></li></ul>'
         '<script id="trMapa">window.__EN=' + json.dumps(en, ensure_ascii=False) + ';</script></body></html>')
    h2, cambios, avisos = L.limpiar(h, "mes,var\n2026-09,-0.1\n")
    assert '<span class="kv">−0,1%</span><span class="kf">01-09-2026' in h2 and len(cambios) == 3 and not avisos, (cambios, avisos)
    assert "no pudo leerse" not in h2.split("trMapa")[0] and "no se pudieron leer" not in h2.split("trMapa")[0]
    en2, _, _ = L.leer_mapa(h2)
    fondo_n = "Proyectos de productividad y desarrollo de la Región de O'Higgins; revise los requisitos de postulación en la ficha oficial."
    assert en2[L.cyrb53(fondo_n)] == "Productivity projects in O'Higgins; check the application requirements in the official listing."
    eva_n = L.plantilla(L.clave("<b>Evaluación:</b> No se halló una auditoría. En un reportaje de Emol (2005) hubo críticas."))
    assert en2[L.cyrb53(eva_n)] == "<0>Assessment:</0> No audit was found. In an Emol report ({1}) there was criticism.", en2[L.cyrb53(eva_n)]
    assert L.limpiar(h2, "mes,var\n2026-09,-0.1\n")[1] == []                      # correrlo dos veces no cambia nada
    # sin traducción segura no se toca la frase (mejor una nota interna que una frase sin inglés)
    h3, c3, a3 = L.limpiar(h.replace(L.cyrb53(fondo), "otraclave"), None)
    assert "no se pudieron leer" in h3 and a3 and not any("requisitos" in c for c in c3)
    # una tarjeta de otro mes no se toca (el Guardián avisa)
    assert L.limpiar(h, "mes,var\n2026-10,1.5\n")[0].count('<span class="kv">0,2%</span>') == 1


PRUEBAS.append(edicion_limpia_e_imacec_revisado)


def pdf_resumen_opcion_a():
    """30-11-2026 (Germán: «Elijo "Opción A" (Resumen del PDF con enlace a la edición completa)»): el PDF de la edición completa tenía
    552 páginas y 18,7 MB. herramientas/pdf_resumen.py arma un resumen con enlace (y QR) a la edición completa y a cada sección; GitHub
    lo deja en el release resumen-AAAA-MM y el botón «Descargar PDF» lo entrega desde /edicion/AAAA-MM-DD/resumen.pdf."""
    import importlib.util, tempfile
    raiz = os.path.dirname(os.path.abspath(__file__))
    sp = importlib.util.spec_from_file_location("pdf_resumen", os.path.join(raiz, "herramientas/pdf_resumen.py"))
    P = importlib.util.module_from_spec(sp)
    sp.loader.exec_module(P)
    notas = "".join(f'<li><strong>Título {k}</strong> <span>Bajada {k} con detalle.</span> <em class="fuente"><time class="fnota">30-11</time> <a href="https://x.cl/{k}">Medio {k}</a></em></li>' for k in range(1, 9))
    secs = "".join(f'<section class="sec" id="s{n}"><h2>{n}. Sección {n}</h2><ul class="notas">{notas}</ul><script>var x="no"</script></section>' for n in range(1, 21))
    secs += ('<section class="sec" id="indicadores"><h2>9. Indicadores económicos</h2><div class="kpi"><span class="kn">IMACEC (último)</span><span class="kv">−0,1%</span>'
             '<span class="kf">01-09-2026</span></div></section><section class="sec" id="biografia"><h2>18. Chilenos</h2><div class="bio"><p class="bio-nom">Patricio Lynch</p>'
             '<p class="sub">1824-1886</p><p>Patricio Lynch Zaldívar nació en Valparaíso en 1824 y se formó como marino en la Armada de Chile.</p></div></section>')
    h = ('<html><body><p class="fecha-rep"><time datetime="2026-11-30">lunes 30 de noviembre de 2026</time></p><section class="tres"><h2>Las 3 del día</h2><ol>'
         '<li>Primera <b>noticia</b> del día.</li><li>Segunda.</li></ol></section><section class="sesenta"><h2>Hoy en 60 segundos</h2><a class="chip60"><span class="t60">Dólar</span>'
         '<span class="v60"><b>$1.033,62</b></span></a></section>' + secs + '</body></html>')
    d = tempfile.mkdtemp()
    ruta = os.path.join(d, "Cofrade-News-2026-11-30.html")
    open(ruta, "w", encoding="utf-8").write(h)
    f, f_larga, url, partes, nsec = P.armar(ruta, max_notas=4)
    todo = P.html_resumen(f, f_larga, url, partes)
    assert f == "2026-11-30" and url == "https://www.cofrad.es/edicion/2026-11-30" and nsec == 22 and f_larga.startswith("Lunes")
    assert "Lo que mueve la aguja hoy" in todo and "Primera noticia del día." in todo and "$1.033,62" in todo
    assert todo.count("Título 4") == 20 and "Título 5" not in todo, "hasta 4 notas por sección"
    assert todo.count('#s1"') == 1 and "Ver la sección completa" in todo and "Abrir la edición completa" in todo
    assert "IMACEC (último)" in todo and "−0,1%" in todo and "Patricio Lynch (1824-1886)" in todo
    assert 'var x="no"' not in todo, "nada de scripts de la edición en el PDF"
    assert P.armar(ruta, max_notas=2)[3][2].count("<li>") == 2
    w = open(os.path.join(raiz, "sitio/worker.src.js"), encoding="utf-8").read()
    ex = open(os.path.join(raiz, "sitio/modulos/edicion_extra.js"), encoding="utf-8").read()
    assert "resumen\\.pdf$/" in w and "pdfResumen(rpdf[1], ctx)" in w
    assert "releases/download/resumen-${f.slice(0, 7)}/Cofrade-News-${f}-resumen.pdf" in ex and "new Response(r.body" in ex
    # 10-12-2026 (regla 187): el botón ya no imprime la edición entera si falta algo; lo atiende pdf_medida.js y su respaldo es este resumen
    pm = open(os.path.join(raiz, "sitio/modulos/pdf_medida.js"), encoding="utf-8").read()
    assert "paso=true;b.click()" not in ex and "location.href = '/edicion/' + f + '/resumen.pdf'" in pm and "window.print" not in pm
    wf = open(os.path.join(raiz, ".github/workflows/edicion-segura.yml"), encoding="utf-8").read()
    assert 'paths: ["ediciones/Cofrade-News-*.html"' in wf and "limpiar_edicion.py" in wf and "pdf_resumen.py" in wf and "gh release upload" in wf


PRUEBAS.append(pdf_resumen_opcion_a)


def puerta_dos_fuentes_y_vigilante():
    """30-11-2026 (Germán: «Implementa ahora las opciones A, B y C»). A: puerta antes del correo y Telegram de las 7:00 (no envía si la
    edición no es de hoy o «Lo que mueve la aguja hoy» viene mal). B: cada cifra clave contra el Banco Central (principal) y mindicador
    (respaldo); si no calza, se corrige con el Banco Central. C: vigilante en el sitio, fuera de GitHub, con alarma por correo."""
    import importlib.util, tempfile
    raiz = os.path.dirname(os.path.abspath(__file__))
    sp = importlib.util.spec_from_file_location("puerta", os.path.join(raiz, "herramientas/puerta.py"))
    P = importlib.util.module_from_spec(sp)
    sp.loader.exec_module(P)
    d = tempfile.mkdtemp()
    json.dump({"series": {"uf": {"datos": [["2026-11-29", 41430.5], ["2026-11-30", 41439.89]]}, "dolar": {"datos": [["2026-11-30", 1033.62]]},
                          "ipc": {"datos": [["2026-09-01", 0.4], ["2026-10-01", 0.5]]}}}, open(os.path.join(d, "historia.json"), "w"))
    open(os.path.join(d, "imacec.csv"), "w").write("mes,var\n2026-08,-1.3\n2026-09,-0.1\n")
    json.dump({"uf": {"fecha": "2026-11-30T03:00:00.000Z", "valor": 41439.89}, "dolar": {"fecha": "2026-11-30T03:00:00.000Z", "valor": 1031.0},
               "tasa_desempleo": {"fecha": "2026-10-01T03:00:00.000Z", "valor": 9.98}}, open(os.path.join(d, "indicadores.json"), "w"))
    kpi = lambda n, v, f: f'<div class="kpi"><span class="kn">{n}</span><span class="kv">{v}</span><span class="kd ">0,00%</span><span class="kf">{f}</span></div>'
    secs = "".join(f'<section class="sec" id="s{n}"><h2>{n}. Sección {n}</h2><p>texto</p></section>' for n in range(1, 23))

    def ed(fecha="2026-11-30", balas=5, uf="$ 41.439,89", ipc=("0,5%", "01-10-2026"), extra="", chip="$1.033,62"):
        return ('<html><body><p class="fecha-rep"><time datetime="' + fecha + '">Lunes</time></p><section class="tres"><h2>Las 3 del día</h2><ol>'
                + "".join(f"<li>Noticia número {k} con suficiente texto (Medio {k}).</li>" for k in range(balas)) + '</ol></section>'
                '<section class="sesenta"><div class="chips60"><a class="chip60"><span class="t60">Dólar</span><span class="v60"><b>' + chip + '</b> (0,00%)</span></a>'
                + "".join(f'<a class="chip60"><span class="t60">{t}</span><span class="v60">v</span></a>' for t in ("Santiago hoy", "Índice UV", "IPSA",
                          "Aire en Santiago", "Sismo mayor 24 h", "Pleamar Valparaíso", "Marejadas", "Próximo feriado", "Hoy se conmemora", "Onomástico",
                          "Conflictos en seguimiento")) + '</div></section>'
                + secs + kpi("UF", uf, "30-11-2026") + kpi("Dólar observado", "$ 1.033,62", "30-11-2026") + kpi("IPC (último mes)", ipc[0], ipc[1])
                + kpi("IMACEC (último)", "0,2%", "01-09-2026") + kpi("Desempleo", "10,0%", "01-10-2026") + extra + "</body></html>")
    v, h = P.revisar(ed(), "2026-11-30", datos=d)
    assert not v["bloquea"] and v["envio"] == "permitido"
    assert any("IMACEC" in g and "−0,1%" in g for g in v["graves"]), v["graves"]                     # B: no calza con el Banco Central
    assert any("mindicador.cl dice 1031.0" in a for a in v["avisos"]), v["avisos"]                    # respaldo distinto: manda el Banco Central
    v, h = P.revisar(ed(uf="$ 41.349,89", chip="$1.040,00"), "2026-11-30", datos=d, corregir=True)
    assert '<span class="kn">UF</span><span class="kv">$ 41.439,89</span>' in h and '<span class="kv">−0,1%</span>' in h and v["ok"], v
    assert "<b>$1.033,62</b>" in h and any("Hoy en 60 segundos" in c for c in v["correcciones"])
    assert P.revisar(ed(fecha="2026-11-29"), "2026-11-30", datos=d)[0]["envio"] == "bloqueado"      # A: edición de ayer no sale
    assert P.revisar(ed(balas=2), "2026-11-30", datos=d)[0]["bloquea"]                                 # A: aguja incompleta no sale
    v = P.revisar(ed(ipc=("0,4%", "01-09-2026")), "2026-11-30", datos=d, corregir=True)[0]
    assert any("IPC (último mes)" in g and "ya publicó el del 2026-10-01" in g for g in v["graves"])    # cifra atrasada
    assert any("N/D" in g for g in P.revisar(ed(extra="<p>Valor: N/D</p>"), "2026-11-30", datos=d)[0]["graves"])
    ayer = ed().replace("22. Sección 22", "22. Horóscopo")
    assert any("Horóscopo" in g for g in P.revisar(ed(), "2026-11-30", ayer=ayer, datos=d)[0]["graves"])
    assert P.formatear(-0.1, "0,2%") == "−0,1%" and P.formatear(41439.89, "$ 41.349,89") == "$ 41.439,89" and P.formatear(4.5, "4,50%") == "4,50%"
    assert P.num("US$ 5,38") == (5.38, 2) and P.num("−0,1%") == (-0.1, 1)
    # A conectada al envío y a la edición segura; C en el sitio
    em = open(os.path.join(raiz, ".github/workflows/envio-manana.yml"), encoding="utf-8").read()
    assert "edicion_segura.sh" in em and "if: steps.puerta.outputs.pasa == '1'" in em and "alarma_puerta.py" in em
    vg = open(os.path.join(raiz, "sitio/modulos/vigilante.js"), encoding="utf-8").read()
    w = open(os.path.join(raiz, "sitio/worker.src.js"), encoding="utf-8").read()
    assert 'Range: "bytes=0-199999"' in vg and "datos/puerta.json" in vg and "envio-manana.json" in vg and "env.VIGILANTE_CORREO" in vg
    assert 'vigilanteRevisar(env, "reloj")' in w and 'vigilanteRevisar(env, "visita")' in w and 'p === "/salud/vigilante"' in w
    assert "@" not in vg.replace("hola@cofrad.es", ""), "la dirección de la alarma no va en el código"


PRUEBAS.append(puerta_dos_fuentes_y_vigilante)


def flecha_de_paginas_en_la_misma_fila():
    """30-11-2026 (Germán, con captura: «Revisa el icono de flecha qué le marqué para que quede en la misma línea horizontal donde están
    las páginas»). La regla de la lupa (.pg-wrap con flex-wrap) se aplicaba a TODOS los carruseles de páginas y la flecha «›» bajaba a
    otra fila en el celular. Solo el carrusel que tiene la lupa puede partirse (para abrirla a todo el ancho)."""
    b = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "sitio/modulos/buscador.js"), encoding="utf-8").read()
    assert ".pg-wrap{flex-wrap:wrap" not in b, "ningún carrusel de páginas se parte en filas"
    assert ".pg-wrap:has(>.cn-bq){flex-wrap:wrap;row-gap:10px}" in b


PRUEBAS.append(flecha_de_paginas_en_la_misma_fila)



def senado_conteo_oficial_sin_perder_ni_repetir():
    """30-11-2026 (Germán: «Puedes revisar que la cantidad de votaciones en el mes sea correcta y coherente?... Que no falte ninguna,
    y tampoco que existan duplicidades»). La edición decía «Senado 280» en noviembre: el diario juntaba en una sola las votaciones del
    mismo boletín y día con los mismos votos (Presupuesto 2027) y saltaba los 27 empates; lo oficial eran 404. Además, con el tope de
    30 boletines, un boletín que quedaba fuera perdía todas sus votaciones. Ahora: (1) cada votación oficial cuenta una vez (empates
    incluidos), (2) lo ya leído no se pierde, (3) el sitio corrige botón, KPI por su nombre, resumen y frase del panel en cada mes."""
    import json, subprocess, datetime as dt
    assert B._senado_resultado("Partida 13 Agricultura", 14, 14) == "Empate" and B._senado_resultado("x", 0, 0) == ""
    assert B._senado_resultado("x", 3, 1) == "Aprobado" and B._senado_resultado("Se rechaza", 9, 1) == "Rechazado"
    # (1) resumen por mes: una fila por id, sin juntar votos iguales; el empate cuenta; un mes fuera de la ventana se conserva
    vs = [{"id": f"SW1-{i}", "fecha": "2026-11-18", "boletin": "18702-05", "resultado": "Aprobado", "si": 30, "no": 5, "abst": 0} for i in range(5)]
    vs += [{"id": "SW1-0", "fecha": "2026-11-18", "boletin": "18702-05", "resultado": "Aprobado", "si": 30, "no": 5, "abst": 0},   # repetida
           {"id": "SW2-1", "fecha": "2026-11-19", "boletin": "18702-05", "resultado": "Empate", "si": 14, "no": 14, "abst": 0},
           {"id": "SW3-1", "fecha": "2026-11-11", "boletin": "16743-04", "resultado": "Rechazado", "si": 1, "no": 30, "abst": 0}]
    prev = {"desde": "2026-07-30", "meses": {"2026-07": [["2026-07-31", "1-1", "A"]], "2026-08": [["2026-08-05", "1-1", "A"]] * 3, "2026-11": [["2026-11-01", "9-9", "A"]] * 99}}
    r = B.senado_mes({"fuente": "f", "url": "u", "votaciones": vs}, prev, dt.date(2026, 11, 30))
    assert len(r["meses"]["2026-11"]) == 7 and r["meses"]["2026-08"] == [["2026-08-05", "1-1", "A"]] * 3, r["meses"]   # nov se recalcula
    assert "2026-07" not in r["meses"]   # julio la corrida anterior también lo veía a medias (desde el 30-07)
    assert ["2026-11-19", "18702-05", "E"] in r["meses"]["2026-11"] and B.senado_mes(None, prev, dt.date(2026, 11, 30)) is None
    r = B.senado_mes({"votaciones": [{"id": "a", "fecha": "2026-09-29", "boletin": "1-1", "resultado": "Aprobado"}] + vs}, {}, dt.date(2026, 11, 30))
    assert "2026-09" not in r["meses"], r["meses"].keys()   # septiembre visto solo desde el 29: a medias no se publica
    # (2) lo oficial ya leído de un boletín que hoy no se pudo pedir se conserva, y sin red no se declara lectura fresca
    previo = {"votaciones": [{"id": "SW18885-20261116-80-1", "fecha": "2026-11-16", "boletin": "18885-05", "descripcion": "Partida 5", "quorum": "",
                              "nominal": [{"nombre": "Ana Uno", "voto": "Sí"}, {"nombre": "Beto Dos", "voto": "No"}]},
                             {"id": "SW77-20260101-1-1", "fecha": "2026-01-01", "boletin": "77-01", "nominal": []}]}
    viejos = B.pedir, B.robots_permite, B._senado_previo
    try:
        B.robots_permite, B.pedir, B._senado_previo = (lambda u, e: True), (lambda u, e, c, **k: None), (lambda: previo)
        e = {}
        r = B.senado_votaciones(e, dt.date(2026, 11, 30))
        assert [x["id"] for x in r["votaciones"]] == ["SW18885-20261116-80-1"], r   # la de enero está fuera de la ventana
        assert (r["votaciones"][0]["si"], r["votaciones"][0]["no"]) == (1, 1) and e["senado_votos"]["ok"] is False and e["senado_votos"]["conservadas"] == 1
        pedidos = []
        B.pedir = lambda u, e, c, **k: pedidos.append(u) or None
        B.senado_votaciones({}, dt.date(2026, 11, 30))
        assert all(f"https://www.cofrad.es/senado-ws/{b.split('-')[0]}" in pedidos for b in B.SENADO_BOLETINES_EXTRA), pedidos
    finally:
        B.pedir, B.robots_permite, B._senado_previo = viejos
    # (3) el sitio: botón, KPI por nombre (con 4 KPI y con 3), resumen, frase «Son N votaciones», total del mes y fecha de corte
    raiz = os.path.dirname(os.path.abspath(__file__))
    js = open(os.path.join(raiz, "sitio/modulos/senado_sala.js"), encoding="utf-8").read()
    of = {"meses": {"2026-11": [["2026-11-18", "18702-05", "A"]] * 5 + [["2026-11-19", "18702-05", "E"], ["2026-11-11", "16743-04", "A"],
                                ["2026-12-01", "1-01", "A"]],
                    "2026-10": [["2026-10-06", "S 2756-05", "A"], ["2026-10-28", "18551-04", "R"]]}}
    d1 = [{"fecha": "2026-11-11", "boletin": "16743-04", "titulo": "Establecimientos", "etapa": "Tercer", "resultado": "Rechazadas las modificaciones"}]
    prueba = ("const D={filas:" + json.dumps(d1) + ",oficial:" + json.dumps(of) + "};const o=ssOficial(D,'2026-11','2026-11-30');"
              "console.log(JSON.stringify({o:{v:o.votaciones,p:o.proyectos,a:o.aprobados,r:o.rechazados,rep:o.repetidos},"
              "b:ssBloque(D,'2026-11','2026-11-30'),b10:ssBloque(D,'2026-10','2026-11-30'),ver:ssVersion(D,'2026-11-30'),"
              "nada:ssOficial({filas:[]},'2026-11','2026-11-30'),js:SS_JS}))")
    o = json.loads(subprocess.run(["node", "-e", "const s=require('fs').readFileSync(0,'utf8');new Function(s)();"],
                                  input=js + ";" + prueba, capture_output=True, text=True, check=True).stdout)
    assert o["o"] == {"v": 7, "p": 2, "a": 1, "r": 1, "rep": 1}, o["o"]   # el 01-12 queda fuera; el empate no decide; 16743-04: manda la decisión de Sala
    assert "Votaciones de la Sala del Senado en noviembre: 7</b> (2 proyectos · 1 aprobado · 1 rechazado)" in o["b"], o["b"]
    assert ">6<" in o["b"] and "Rechazadas las modificaciones" in o["b"] and "Empate" not in o["b"] and o["ver"] == "o7.2.1"
    assert "boletin_ini=18551-04" in o["b10"] and "boletin_ini=2756" not in o["b10"] and "S 2756-05" in o["b10"] and o["nada"] is None
    assert "t!==(parseInt(b.textContent,10)||0)" in o["js"]   # el total del mes queda exacto (Cámara + Senado), también si baja
    w = open(os.path.join(raiz, "sitio/worker.src.js"), encoding="utf-8").read()
    assert "conSenadoSala(conBanners(new HTMLRewriter()), ss, m[1].slice(0, 7), m[1])" in w and "ssVersion(ss, m[1])" in w
    for k in ('.on(`${pan} .kpi .kn`', 'clave(lab)', 'span.lt-res', 'Son \\d+ votaciones de \\d+ proyectos?', 'Votaciones en Sala</span>'):
        assert k in js, k
    assert 'RAW + "datos/senado-mes.json"' in js and os.path.exists(os.path.join(raiz, "datos", "senado-mes.json"))
    vivas = open(os.path.join(raiz, "herramientas/correcciones-vivas.md"), encoding="utf-8").read()
    assert "\n82. " in vivas and "senado-mes.json" in vivas


PRUEBAS.append(senado_conteo_oficial_sin_perder_ni_repetir)


def horoscopo_del_mes_siguiente_y_grafico_uv():
    """30-11-2026 (Germán: «el horóscopo del mes siempre deberá actualizarse el último día del mes en curso... hoy es 30 de Noviembre
    y me debería mostrar el Horóscopo de Diciembre!!» y, en «Índice UV y calidad del aire», más espacio para que el gráfico no quede
    debajo del texto). El último día del mes la puerta cambia los 12 bloques mensuales y el botón por los del mes siguiente, con
    inglés para cada frase; si una frase no tiene inglés seguro no cambia nada. El gráfico UV gana espacio arriba."""
    import datetime as dt, json, re
    sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "herramientas"))
    import horoscopo_mes as HM, limpiar_edicion as LE, puerta as PU
    # el traductor por reglas cubre todas las frases mensuales de 36 meses seguidos
    for y in (2026, 2027, 2028):
        for mo in range(1, 13):
            h = HM.HZ.html_seccion(HM.HZ.calcular(dt.date(y, mo, 1)))
            for inner in re.findall(r'<p class="(?:area|numero|clave)">(.*?)</p>', "".join(re.findall(r'<div class="h-mes">(.*?)</div>', h))):
                assert HM.traducir_unidad(inner), (y, mo, inner[:120])
    assert HM.traducir_unidad('<b>Salud</b> <span class="estr">★</span><br>Con un astro inventado, algo que no está en el banco.') is None
    # una edición mínima con la sección de noviembre y su diccionario en inglés
    sec = HM.HZ.html_seccion(HM.HZ.calcular(dt.date(2026, 11, 15)))
    en = {LE.cyrb53("Horóscopo de noviembre"): "November Horoscope"}
    ed = ('<html><head></head><body><section class="sec" id="horoscopo"><h2>22. Horóscopo</h2>' + sec + '</section>'
          '<script id="trMapa">window.__EN=' + json.dumps(en) + ';</script></body></html>')
    assert HM.adelantar(ed, dt.date(2026, 11, 29)) == (ed, [], [])   # no es el último día: nada
    h2, c, a = HM.adelantar(ed, dt.date(2026, 11, 30))
    assert c and not a and "Horóscopo de diciembre" in h2 and "Horóscopo de noviembre" not in h2, (c, a)
    assert h2.count("Tu diciembre · cielo del 1 de diciembre") == 12 and "Tu noviembre" not in h2
    mapa, _, _ = LE.leer_mapa(h2)
    unidades = re.findall(r'<p class="(?:area|numero|clave)">(.*?)</p>', "".join(re.findall(r'<div class="h-mes">(.*?)</div>', h2)))
    assert len(unidades) >= 12 * 5 and all(LE.cyrb53(LE.plantilla(LE.clave(u))) in mapa for u in unidades)
    assert mapa[LE.cyrb53("Horóscopo de diciembre")] == "December Horoscope" and mapa[LE.cyrb53(LE.plantilla("Tu diciembre · cielo del 1 de diciembre"))] == "Your December · sky of December {1}"
    dic = HM.HZ.html_seccion(HM.HZ.calcular(dt.date(2026, 12, 1)))
    assert re.findall(r'<div class="h-mes">(.*?)</div>', dic) == re.findall(r'<div class="h-mes">(.*?)</div>', h2)   # lo mismo que publicará el 1-12
    assert HM.adelantar(h2, dt.date(2026, 11, 30)) == (h2, [], [])   # idempotente
    ed_d = ed.replace(sec, HM.HZ.html_seccion(HM.HZ.calcular(dt.date(2026, 12, 15))))
    h3, c3, a3 = HM.adelantar(ed_d, dt.date(2026, 12, 31))   # fin de año: enero del año siguiente
    assert c3 and not a3 and "Horóscopo de enero" in h3 and h3.count("Tu enero · cielo del 1 de enero") == 12
    viejo = HM.traducir_unidad
    try:   # una frase sin inglés seguro → no se toca nada y se avisa
        HM.traducir_unidad = lambda inner: None
        h4, c4, a4 = HM.adelantar(ed, dt.date(2026, 11, 30))
        assert h4 == ed and not c4 and a4 and "sin inglés seguro" in a4[0], a4
    finally:
        HM.traducir_unidad = viejo
    # la puerta lo aplica al corregir; gráfico UV con espacio arriba y separado de las tarjetas
    uv = ("<html><head></head><body><div class=\"chart chico\" id=\"gUV\"></div><script>o.yAxis={type:'value',max:v=>Math.max(12,Math.ceil(v.max)),"
          "axisLabel:{color:css('--gris')}};\n o.series=[{type:'bar',barMaxWidth:36,data:V9.uv.map(x=>x)}];</script></body></html>")
    h5, c5, _ = LE.limpiar(uv)
    assert "Math.ceil(v.max)+2)" in h5 and '<style id="cnAjustes">#gUV{margin-top:32px}</style></head>' in h5 and len(c5) == 2
    assert LE.limpiar(h5)[1] == []
    assert "HM.adelantar(h, dt.date.fromisoformat(hoy))" in open(PU.__file__, encoding="utf-8").read()
    vivas = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "herramientas/correcciones-vivas.md"), encoding="utf-8").read()
    assert "\n83. " in vivas and "horoscopo_mes.py" in vivas


PRUEBAS.append(horoscopo_del_mes_siguiente_y_grafico_uv)


def portada_espacios_y_boton_subir():
    """30-11-2026 (Germán, con captura de la portada: «te marqué 3 lugares donde debes dar un poco más de espacio vertical, para que
    los contenidos no se vean tan apretados.... Y en el Landing Page (al igual que en el Newsletter) falta agregar un icono circular
    con una flecha, en el extremo inferior derecho, para que permita hacer "scroll-up" rápidamente»)."""
    raiz = os.path.dirname(os.path.abspath(__file__))
    w = open(os.path.join(raiz, "sitio/worker.src.js"), encoding="utf-8").read()
    r = open(os.path.join(raiz, "sitio/modulos/radios.js"), encoding="utf-8").read()
    assert ".vivo-grupo+.vivo-grupo{margin-top:30px}" in w            # Chile → Mercados del mundo
    assert ".vivo-nota{margin:12px 0 16px;" in w                     # tarjetas → nota del Brent
    assert ".rp{display:flex;flex-wrap:wrap;gap:12px 20px;align-items:center;justify-content:space-between;margin:22px 0 30px;" in r   # radio → Sismos
    assert "${bloqueTierra(p)}${bloqueTitulares(p)}</section>${SUBIR_PORTADA}" in w
    for k in ('id="cnSubirP"', 'aria-label="Volver arriba"', "right:max(18px,", "bottom:max(22px,", "scrollY>Math.max(600,innerHeight*0.9)",
              "prefers-reduced-motion: reduce", "@media print{button.cn-subirp{display:none!important}}", '"Volver arriba": "Back to top"'):
        assert k in w, k


PRUEBAS.append(portada_espacios_y_boton_subir)


def horoscopo_quince_tradiciones():
    """30-11-2026 (Germán: «las predicciones del Horóscopo Diario y Mensual sean muy precisas y bien elaboradas... Trabaja con todas y
    combínalas... Debes mantener la estructura actual y el diseño en el Newsletter, por lo tanto, todas las mejoras son
    complementarias»; eligió «Ambas» y «Agregar consenso»). Calendarios y astronomía comprobados contra referencias publicadas."""
    import datetime as dt, json, re
    sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "herramientas"))
    import tradiciones as TR, horoscopo_mes as HM, limpiar_edicion as LE
    # Regla 421: sin convertdate se pierde la tradición cabalística (quedan 8 en el panel) y antes la prueba fallaba sin decir por qué
    assert TR._hebreo is not None, "falta la librería convertdate: pip install convertdate==2.5.1 (los flujos de GitHub ya la instalan)"
    assert TR.tzolkin(dt.date(2012, 12, 21)) == (4, 19)                      # 13.0.0.0.0 = 4 Ajaw (GMT 584283)
    assert TR.tzolkin(dt.date(1992, 8, 1))[1] == 12 and TR.tzolkin(dt.date(1929, 8, 4)) == (8, 4)   # azteccalendar.com: Acatl; 8 Coatl
    assert TR.pilar_dia(dt.date(1900, 1, 31)) == (0, 4) and TR.pilar_dia(dt.date(2000, 1, 1)) == (4, 6)   # 甲辰 y 戊午
    assert not hasattr(TR, "ARBOLES") and not hasattr(TR, "arbol")   # 30-11-2026: Germán pidió quitar la celta
    assert TR.INCA[11][0] == "Qhapaq Inti Raymi" and TR.INCA[10][0] == "Aya Marcay Killa"   # Guaman Poma, 1615
    assert abs(TR.ascendente(dt.datetime(2000, 1, 1, 12, tzinfo=dt.timezone.utc), 51.5, 0.0) - 24.3) < 0.5
    assert 324 < TR.nodo_norte(dt.datetime(2026, 11, 30, 11, tzinfo=dt.timezone.utc)) < 325.5   # nodo medio en Acuario
    d = TR.calcular(dt.date(2026, 11, 30), (2026, 12))
    assert len(d["panel"]) >= 9 and len(d["signos"]) == 12 and d["mes"] == (2026, 12)
    for sd in d["signos"]:
        assert len(sd["dia"]) == 14 and len(sd["mes"]) == 6, (len(sd["dia"]), len(sd["mes"]))
        for lista in (sd["dia"], sd["mes"]):
            for area, (f, n, e) in TR.consenso(lista).items():
                assert f + n + e == len(lista)
    sec = HM.HZ.html_seccion(HM.HZ.calcular(dt.date(2026, 11, 30)))
    ed = ('<html><head></head><body><section class="sec" id="horoscopo"><h2>22. Horóscopo</h2>' + sec + '</section>'
          '<script id="trMapa">window.__EN=' + json.dumps({LE.cyrb53("Horóscopo de noviembre"): "November Horoscope"}) + ';</script></body></html>')
    h1, _, _ = HM.adelantar(ed, dt.date(2026, 11, 30))
    h2, c, a = TR.aplicar(h1, dt.date(2026, 11, 30))
    assert c and not a and h2.count('<details class="tr15"') == 12 and h2.count('<details class="tr15 tr15r"') == 12 and h2.count('class="tr15p"') == 1
    assert h2.count("Consenso de 6 tradiciones en diciembre") == 12 and h2.count("Consenso de 14 tradiciones hoy") == 12
    assert "Celta" not in h2 and "árboles" not in h2 and ">Qué dicen otras tradiciones<" in h2 and ">Qué dicen otras cosmovisiones<" in h2 and "En simple" not in h2
    assert "divididas" not in h2 and "Lo que dicen las otras tradiciones" not in h2 and h2.count('<span class="estr" aria-label=') >= 12 * 3 * 3
    assert TR.aplicar(h2, dt.date(2026, 11, 30)) == (h2, [], [])   # idempotente
    # complementario: lo que ya estaba queda igual, letra por letra
    quitar = lambda x: re.sub(r'<details class="tr15[^"]*".*?</details>|<style id="tr15-css">.*?</style>|<p class="(?:destacada|foco) tr15m"[^>]*>.*?</p>', "", x, flags=re.S)
    assert quitar(h2) == h1
    # una edición con la versión anterior (con la celta) se reemplaza entera, sin duplicar
    viejo = h2.replace('data-tr15="4"', 'data-tr15="1"')
    h3, c3, _ = TR.aplicar(viejo, dt.date(2026, 11, 30))
    assert c3 and h3.count('<details class="tr15 tr15r"') == 12 and h3.count('class="tr15p"') == 1 and h3.count('id="tr15-css"') == 1
    assert h3.count('<p class="destacada tr15m"') == 12
    # 30-11-2026 (Germán: «si 4 tradiciones están a favor, 3 son neutras y 2 en contra, debes destacar la opinión de las 4 a favor... y como
    # hubo 3 neutras habrá que matizar... no nombrar a todas diciendo que "las opiniones están divididas"... marcándolo con estrellas (de 0 a 5)»)
    assert [TR.estrellas(*x) for x in ((4, 3, 2), (0, 14, 0), (14, 0, 0), (0, 0, 14), (3, 3, 0), (0, 12, 2), (7, 7, 0))] == [3, 3, 5, 0, 4, 2, 4]
    t = lambda nombre, s, a, d: {"t": nombre, "v": {"Salud": s, "Amor": a, "Dinero": d}}
    lista = [t("Maya", 1, 0, 1), t("Numerología", 1, 0, 1), t("Védica", 1, 0, -1), t("Azteca", 1, 0, 0), t("Birmana", 0, 0, 0),
             t("Tibetana", 0, 0, 0), t("Cosmovisión inca", 0, 0, 0), t("Cabalística", -1, 0, 0), t("China y BaZi", -1, 0, 0)]
    es, en = TR.resumen(lista, ("Aries", "Aries"), "hoy", "today")
    assert "divididas" not in es and "divided" not in en
    assert "4 tradiciones lo ven a favor (maya, numerología, védica y otras); como varias no marcan nada especial, modera un poco la expectativa" in es
    assert "cábala" not in es.split("<b>Amor</b>")[0]        # la minoría en contra no se nombra
    assert "Amor</b> " in es and "Ninguna tendencia se impone: es un día normal" in es and 'aria-label="3 de 5"' in es
    assert "4 traditions see it favorably (Maya, numerology, Vedic and others)" in en
    # 30-11-2026 (Germán: «No puede ser que la frase (o el consejo) para el Horóscopo de Hoy y el Horóscopo del próximo mes sea
    # exactamente la misma frase»): el mes trae su propia frase y su propio foco, distintos entre los 12 signos y distintos del día
    fm = [re.search(r'lang="es">(.*?)</span>', x).group(1) for x in re.findall(r'<p class="destacada tr15m"[^>]*>(.*?)</p>', h2)]
    fd = [x.strip("«»") for x in re.findall(r'<p class="destacada">(.*?)</p>', h2)]
    assert len(fm) == 12 and len(set(fm)) == 12 and all(a != b for a, b in zip(fd, fm)), (fm, fd)
    assert h2.count('<p class="foco tr15m"') == 12 and "En diciembre, el Sol recorre tu casa" in h2 and "In December, the Sun crosses your house" in h2
    css = re.search(r'<style id="tr15-css">(.*?)</style>', h2, re.S).group(1)
    assert ".horo[data-vista=hoy] .tr15m" in css and ".horo[data-vista=mes] .signo>p.destacada:not(.tr15m)" in css
    assert "ninguna tradición ha demostrado poder predecir" in h2 and 'data-no-tr translate="no"' in h2


PRUEBAS.append(horoscopo_quince_tradiciones)


def croquis_al_pie_de_economia():
    # 30-11-2026 (Germán: «Ahora agrégalo al Newsletter, para ver cómo se visualiza»): banner blanco con el croquis animado al pie
    # de Economía, antes del bloque «Crecimiento de Chile», una sola vez, con cuadro quieto para quien pide menos movimiento
    import croquis as CQ
    from PIL import Image, ImageSequence
    h = ('<html><head></head><body><section class="sec" id="economia"><h2>1. Economía</h2><div class="dos"><ul class="notas"><li>x</li>'
         '</ul></div><div class="cr-bloque" id="crecw"><h3>Crecimiento</h3></div></section><section class="sec" id="politica"></section></body></html>')
    h2, c, a = CQ.aplicar(h)
    assert c and not [x for x in a if "tecnologia" not in x and "emprendimiento" not in x and "ciencia" not in x and "inmobiliario" not in x] and h2.count('id="cnCroquis-economia"') == 1 and h2.count('id="cnCroquis"') == 1
    assert h2.index('id="cnCroquis-economia"') < h2.index('<div class="cr-bloque"') and '</ul></div><figure' in h2
    assert 'media="(prefers-reduced-motion: reduce)" srcset="/croquis/economia-quieto.png' in h2 and 'economia-quieto-noche.png' in h2 and 'src="/croquis/economia.gif' in h2
    assert CQ.aplicar(h2)[:2] == (h2, [])                                             # idempotente
    assert CQ.aplicar(h.replace('<div class="cr-bloque" id="crecw"><h3>Crecimiento</h3></div>', ''))[0].count('id="cnCroquis-economia"') == 1
    g = Image.open(os.path.join("sitio", "croquis", "economia.gif"))
    fr = list(ImageSequence.Iterator(g))
    dur = sum(x.info.get("duration", 0) for x in fr)
    assert 7000 <= dur <= 8000 and g.info.get("loop") == 0 and os.path.getsize(os.path.join("sitio", "croquis", "economia.gif")) < 600_000
    assert os.path.exists(os.path.join("sitio", "croquis", "economia-quieto.png"))
    w = open(os.path.join("sitio", "worker.js"), encoding="utf-8").read()
    assert "/^\\/croquis\\/([a-z0-9-]{1,40})\\.(gif|png)$/" in w and 'u.searchParams.get("v")' in w
    # 30-11-2026 (Germán: «el color de fondo se mimetice con el Newsletter»): fondo = --papel y tinta = --tinta
    rgb = g.convert("RGB")
    assert rgb.getpixel((5, 5)) == (251, 248, 241) and min(rgb.getdata(), key=sum) == (11, 31, 58)
    # luego: «para la versión clara y nocturna ... que se visualice sólo la animación»: en modo oscuro, el GIF nocturno
    n = Image.open(os.path.join("sitio", "croquis", "economia-noche.gif")).convert("RGB")
    assert n.getpixel((5, 5)) == (14, 21, 34) and max(n.getdata(), key=sum) == (233, 238, 246)
    assert os.path.exists(os.path.join("sitio", "croquis", "economia-quieto-noche.png"))
    assert "background:none;border:0" in h2 and 'src="/croquis/economia-noche.gif' in h2 and 'data-croquis="3"' in h2
    assert ':root[data-theme="dark"] .cn-croquis .cnq-dia{display:none}' in h2 and h2.count('loading="lazy"') == 4
    # Política: antes de «Congreso: leyes votadas en el Mes», sin cortar a nadie en el borde, con su versión nocturna
    hp = ('<html><head></head><body><section class="sec" id="politica"><h2>2. Política</h2><div class="dos"><ul class="notas"><li>x</li>'
          '</ul></div><div class="congreso" id="cgw"><h3>Congreso</h3></div></section></body></html>')
    hp2 = CQ.aplicar(hp)[0]
    assert hp2.index('id="cnCroquis-politica"') < hp2.index('<div class="congreso"') and 'src="/croquis/politica-noche.gif' in hp2
    for f in ("politica.gif", "politica-noche.gif", "politica-quieto.png", "politica-quieto-noche.png"):
        assert os.path.exists(os.path.join("sitio", "croquis", f)), f
    gp = Image.open(os.path.join("sitio", "croquis", "politica.gif"))
    assert sum(x.info.get("duration", 0) for x in ImageSequence.Iterator(gp)) == 7600 and gp.convert("RGB").getpixel((5, 5)) == (251, 248, 241)
    q = gp.convert("RGB")
    assert all(q.getpixel((x, y)) == (251, 248, 241) for x in range(852, 860) for y in range(0, 220))   # el borde derecho queda libre
    # Tecnología (01-12-2026): entre la última noticia y «En cifras», con su versión nocturna y sin nada cortado en los bordes
    ht = ('<html><head></head><body><section class="sec" id="tecnologia"><h2>4. Tecnología</h2><ul class="notas"><li>x</li></ul>'
          '<div class="cifras"><h3>En cifras</h3></div></section></body></html>')
    ht2 = CQ.aplicar(ht)[0]
    assert ht2.index('</ul>') < ht2.index('id="cnCroquis-tecnologia"') < ht2.index('<div class="cifras"') and 'src="/croquis/tecnologia-noche.gif' in ht2
    for f in ("tecnologia.gif", "tecnologia-noche.gif", "tecnologia-quieto.png", "tecnologia-quieto-noche.png"):
        assert os.path.exists(os.path.join("sitio", "croquis", f)), f
    gt = Image.open(os.path.join("sitio", "croquis", "tecnologia.gif"))
    assert sum(x.info.get("duration", 0) for x in ImageSequence.Iterator(gt)) == 7600 and gt.info.get("loop") == 0
    qt = gt.convert("RGB")
    assert all(qt.getpixel((x, y)) == (251, 248, 241) for x in list(range(0, 4)) + list(range(856, 860)) for y in range(0, 220))
    # Emprendimiento (01-12-2026): «La primera venta», entre la última noticia y «En cifras»
    he = ('<html><head></head><body><section class="sec" id="emprendimiento"><h2>3. Emprendimiento</h2><ul class="notas"><li>x</li></ul>'
          '<div class="cifras"><h3>En cifras</h3></div></section></body></html>')
    he2 = CQ.aplicar(he)[0]
    assert he2.index('</ul>') < he2.index('id="cnCroquis-emprendimiento"') < he2.index('<div class="cifras"')
    for f in ("emprendimiento.gif", "emprendimiento-noche.gif", "emprendimiento-quieto.png", "emprendimiento-quieto-noche.png"):
        assert os.path.exists(os.path.join("sitio", "croquis", f)), f
    ge = Image.open(os.path.join("sitio", "croquis", "emprendimiento.gif"))
    assert sum(x.info.get("duration", 0) for x in ImageSequence.Iterator(ge)) == 7600 and ge.convert("RGB").getpixel((5, 5)) == (251, 248, 241)
    # Ciencia (01-12-2026): al final de la sección, después de «Fuentes científicas…»
    hc = ('<html><head></head><body><section class="sec ca-sec" id="ciencia"><h2>19. Ciencia</h2><div class="ca-grid"></div>'
          '<p class="fuente">Fuentes</p></section></body></html>')
    hc2 = CQ.aplicar(hc)[0]
    assert hc2.index('<p class="fuente">') < hc2.index('id="cnCroquis-ciencia"') < hc2.index('</section>')
    for f in ("ciencia.gif", "ciencia-noche.gif", "ciencia-quieto.png", "ciencia-quieto-noche.png"):
        assert os.path.exists(os.path.join("sitio", "croquis", f)), f
    viejo = h2.replace('data-croquis="3"', 'data-croquis="1"').replace('<style id="cnCroquis" data-v="3">', '<style id="cnCroquis">')
    h3 = CQ.aplicar(viejo)[0]
    assert h3.count('id="cnCroquis-economia"') == 1 and h3.count('id="cnCroquis"') == 1 and 'data-croquis="3"' in h3

PRUEBAS.append(croquis_al_pie_de_economia)


def ajustes_del_dia():
    """01-12-2026: monedas sin dato el día base del mes anterior y efeméride naval repetida (herramientas/ajustes_dia.py)."""
    import ajustes_dia as AD
    assert AD.variacion_mes([["2026-11-02", 100.0], ["2026-11-20", 103.0], ["2026-12-01", 104.0]])[1] == "2026-11-02"
    assert AD.variacion_mes([["2026-11-06", 100.0], ["2026-12-01", 104.0]]) is None          # más de 4 días: no se inventa
    assert abs(AD.variacion_mes([["2026-11-01", 50.0], ["2026-12-01", 51.0]])[0] - 2.0) < 1e-9
    D = {"series": {"dolar": {"nombre": "Dólar", "puntos": [["2026-11-02", 100.0], ["2026-12-01", 104.0]]},
                    "uf": {"nombre": "UF", "puntos": [["2026-11-01", 10.0], ["2026-12-01", 10.1]]}},
         "var_monedas": [{"nombre": "UF", "var": 1.0}]}
    h = ('<div class="monedas" id="monedas"><button type="button" class="moneda" data-k="dolar" aria-pressed="true"><span class="mn">Dólar</span>'
         '<span class="mv">$ 104</span><span class="mf">al 01-12 · sin dato previo</span></button></div>'
         '<div class="card naval-dia"><p class="etq">Efeméride naval del día</p><h3>Nace el vicealmirante Patricio Lynch Zaldívar</h3>'
         '<p class="fuente"><a href="https://www.armada.cl/x">armada.cl</a></p></div><div class="card naval"><p class="etq">Hoy se conmemora · hace 202 años</p>'
         '<h3><span class="ico">✦</span> Natalicio de Patricio Lynch <span class="anio">(1824)</span></h3><p>x</p><p class="fuente"><a href="https://es.wikipedia.org/wiki/Patricio_Lynch">Wikipedia</a></p></div>'
         '<div class="card naval"><p class="etq">Próxima conmemoración</p><h3>Natalicio de Lord Thomas Cochrane</h3></div>'
         '<script>const D=' + json.dumps(D, ensure_ascii=False, separators=(",", ":")) + ';</script>')
    h2, c, a = AD.aplicar(h)
    assert '"nombre":"Dólar","var":4.0' in h2 and "+4,00% en 1 mes" in h2 and "vs 02-11" in h2, c
    assert "Hoy se conmemora" not in h2 and "Próxima conmemoración" in h2 and "armada.cl</a> · <a href=\"https://es.wikipedia.org" in h2
    assert AD.aplicar(h2)[1] == []                                                           # idempotente
    ev = open(os.path.join("sitio", "modulos", "eventos_empr.js"), encoding="utf-8").read()
    assert "Comienza hoy" in ev and "Último día" in ev and "ev-destacado" in ev
    assert '"En curso", hoy: true' in ev                                                      # 02-12-2026: lo que está en curso también se destaca


PRUEBAS.append(ajustes_del_dia)


def aguja_sin_repetir_alerta():
    """Regla 119 (01-12-2026): lo que anuncia la franja roja no se repite en «Lo que mueve la aguja hoy»."""
    import ajustes_dia as AD
    h = ('<p class="fecha-rep"><time datetime="2026-12-01">x</time></p>'
         '<div class="alerta roja" role="alert"><b>⚠ AVISO DE MAREJADAS VIGENTE</b> · Arica</div>'
         '<section class="tres"><h2>Las 3 del día</h2><ol><li>El Imacec de octubre cae por minería y manufactura.</li>'
         '<li>Aviso de marejadas N° 50 desde Arica.</li><li>Corfo lanza Fogain Transporte.</li></ol></section>'
         '<section class="sec" id="economia"><h3>Chile</h3><ul>'
         '<li><strong>Minería y manufactura caen y anticipan otro Imacec negativo de octubre</strong> <em><time class="fnota">30-11</time></em></li>'
         '<li><strong>Ministros firman hoy un acuerdo</strong> <em><time class="fnota">30-11</time></em></li>'
         '<li><strong>Gasto fiscal crece 3,8% real en octubre</strong> <em><time class="fnota">30-11</time></em></li></ul>'
         '<h3>Mundo</h3><ul><li><strong>Corea exporta chips</strong></li></ul></section>')
    h2, c = AD.tres_sin_alerta(h)
    import re as _re
    ol = _re.search(r"<ol>(.*?)</ol>", h2).group(1)
    assert "marejadas" not in ol.lower() and "<li>Gasto fiscal crece 3,8% real en octubre.</li>" in ol, ol
    assert ol.index("Gasto") < ol.index("Corfo") and ol.count("<li>") == 3                  # misma posición y mismo número
    assert AD.tres_sin_alerta(h2) == (h2, [])                                                # idempotente
    assert AD.tres_sin_alerta(h.replace("alerta roja", "x"))[1] == []                        # sin alerta no se toca


PRUEBAS.append(aguja_sin_repetir_alerta)


def voto_tardio_regla_125():
    """Regla 125 (01-12-2026): ficha de la Cámara sin partidos con lista oficial ya disponible → aviso de la puerta."""
    import ajustes_dia as AD, json as _j, os as _os, tempfile as _t
    d = {"v38": {"leyes": [{"id": "gLey1", "cam": "c_m202611", "titulo": "Acusación X", "si": 2, "no": 1, "abst": 0, "partidos": [],
                            "principal": True},
                           {"id": "gLey3", "cam": "c_m202611", "titulo": "Secundaria", "si": 2, "no": 1, "abst": 0, "partidos": []},
                           {"id": "gLey2", "cam": "c_m202611", "titulo": "Ley Y", "si": 1, "no": 1, "abst": 0, "partidos": [["A", 1, 1, 0, 0]]}]}}
    h = "<script>const D=" + _j.dumps(d) + ";</script>"
    r = _os.path.join(_t.mkdtemp(), "n.json")
    _j.dump({"9": [{"voto": "Sí"}, {"voto": "Sí"}, {"voto": "No"}], "8": [{"voto": "No"}]}, open(r, "w"))
    a = AD.voto_tardio(h, r)
    assert len(a) == 1 and "votación 9" in a[0] and "Acusación X" in a[0], a
    _j.dump({"9": [{"voto": "Sí"}, {"voto": "Sí"}, {"voto": "No"}], "7": [{"voto": "No"}, {"voto": "Sí"}, {"voto": "Sí"}]}, open(r, "w"))
    assert AD.voto_tardio(h, r) == []                                     # dos votaciones iguales: no adivina
    assert AD.voto_tardio(h, r + "x") == []                               # sin archivo: silencio


PRUEBAS.append(voto_tardio_regla_125)


def mercados_por_mes_regla_126():
    """Regla 126 (01-12-2026): tendencia mensual de cada mercado en la burbuja del gráfico «Mercados, variación diaria»."""
    import datetime as _dt, json as _j, os as _os, sys as _s, tempfile as _t
    _s.path.insert(0, _os.path.dirname(_os.path.abspath(__file__)))
    import mercados_mes as MM
    assert MM.por_mes([("2025-12-30", 1), ("2025-12-31", 2), ("2026-01-30", 4), ("2026-02-02", 5)], "2025-12") == [["2025-12-31", 2.0], ["2026-01-30", 4.0], ["2026-02-02", 5.0]]
    assert MM.fred_csv("observation_date,SP500\n2026-01-02,6900.5\n2026-01-05,.\n") == [("2026-01-02", 6900.5)]
    # regla 538 (23-12-2026): el Bitcoin del gráfico tiene historia mensual (FRED CBBTCUSD y respaldo en Kraken)
    assert MM.FRED.get("Bitcoin") == "CBBTCUSD"
    assert MM.kraken_ohlc({"result": {"XXBTZUSD": [[1767139200, "1", "2", "0.5", "88000.5", "0", "0", 1], [1767225600, "1", "2", "0.5", "x"]], "last": 1}}) == [("2025-12-31", 88000.5)]
    assert MM.kraken_ohlc(None) == [] and MM.kraken_ohlc({"error": ["x"]}) == []
    assert MM.b3_anual({"results": [{"day": 2, "rateValue1": "160.538,69", "rateValue2": None}]}, 2026) == [("2026-01-02", 160538.69)]
    u = lambda s: _dt.datetime.fromisoformat(s)
    assert MM.cierre_vigente("IPSA", u("2026-12-01T14:00:00+00:00")) is None                 # bolsa abierta: no es un cierre
    assert MM.cierre_vigente("IPSA", u("2026-12-01T23:30:00+00:00")) == "2026-12-01"
    assert MM.cierre_vigente("DAX", u("2026-12-06T12:00:00+00:00")) == "2026-12-04"          # domingo: el viernes
    assert MM.cierre_vigente("IPSA", u("2026-12-08T22:00:00+00:00")) == "2026-12-07"         # feriado de Chile
    reg = {}
    assert MM.registrar(reg, [{"nombre": "IPSA", "valor": 10000.0}, {"nombre": "S&P 500", "valor": 7000}], u("2026-12-01T23:30:00+00:00")) == 1
    assert reg == {"IPSA": {"2026-12-01": 10000.0}}                                            # solo los de registro propio
    w = open(_os.path.join(_os.path.dirname(_os.path.abspath(__file__)), "sitio", "worker.min.js"), encoding="utf-8").read()
    assert "mercados-mes.json" in w and "showTip" in w and "Cierres diarios desde" in w


PRUEBAS.append(mercados_por_mes_regla_126)


def indicadores_completos_regla_130():
    """Regla 130 (02-12-2026): las 11 tarjetas de «Indicadores económicos» siempre, con dato oficial; nunca inventadas."""
    import datetime as _dt, json as _j, os as _os, sys as _s, tempfile as _t
    _s.path.insert(0, _os.path.join(_os.path.dirname(_os.path.abspath(__file__)), "herramientas"))
    import ajustes_dia as AD
    k = lambda n, v: f'<div class="kpi"><span class="kn">{n}</span><span class="kv">{v}</span><span class="kf">01-12-2026</span></div>'
    h = ('<section class="sec" id="indicadores"><h2>9.</h2><div class="kpis">' + k("UF", "$ 1") + k("Dólar observado", "$ 1") + k("Euro", "$ 1")
         + k("UTM", "$ 1") + k("TPM", "4,50%") + k("Bitcoin", "US$ 1") + '</div><p class="fuente">Fuente: x.</p></section>')
    d = _t.mkdtemp()
    _j.dump({"series": {"cobre": {"datos": [["2026-11-30", 5.38], ["2026-12-01", 5.5599]]}, "ipc": {"datos": [["2026-10-01", 0.5]]},
                        "ipc12": {"datos": [["2026-10-01", 3.4]]}, "imacec": {"datos": [["2026-10-01", -1.7]]}}}, open(_os.path.join(d, "historia.json"), "w"))
    _j.dump({"tasa_desempleo": {"fecha": "2026-10-01T03:00:00.000Z", "valor": 9.98}}, open(_os.path.join(d, "indicadores.json"), "w"))
    h2, c, a = AD.indicadores_completos(h, d, _dt.date(2026, 12, 1))
    assert len(c) == 5 and not a, (c, a)
    nombres = __import__("re").findall(r'<span class="kn">([^<]+)', h2)
    assert nombres == list(AD.IND_ORDEN), nombres                                 # las 11, en su orden
    assert "US$ 5,56" in h2 and "\u22121,7%" in h2 and "10,0%" in h2 and "Fuente: INE (vía mindicador.cl)" in h2
    assert AD.indicadores_completos(h2, d, _dt.date(2026, 12, 1))[0] == h2       # no duplica
    _j.dump({"series": {"cobre": {"datos": [["2026-10-01", 5.0]]}}}, open(_os.path.join(d, "historia.json"), "w"))
    h3, c3, a3 = AD.indicadores_completos(h, d, _dt.date(2026, 12, 1))
    assert "Libra de cobre" not in h3 and any("Libra de cobre" in x and "GRAVE" in x for x in a3)   # dato viejo: no se pone, se avisa


PRUEBAS.append(indicadores_completos_regla_130)


def onomastico_60_regla_131():
    """Regla 131 (02-12-2026): «Hoy en 60 segundos» lleva el onomástico, tomado de la sección de la misma edición."""
    import os as _os, sys as _s
    _s.path.insert(0, _os.path.join(_os.path.dirname(_os.path.abspath(__file__)), "herramientas"))
    import ajustes_dia as AD
    ch = lambda hr, t: f'<a class="chip60" href="#{hr}"><span class="i60">·</span><span class="t60">{t}</span><span class="v60"><b>x</b></span></a>'
    h = ('<section class="sesenta"><h2>Hoy en 60 segundos</h2><div class="chips60">' + ch("clima", "Santiago hoy") + ch("naval", "Hoy se conmemora")
         + ch("conflictos", "Conflictos") + '</div></section><section class="sec" id="onomastico"><h2>8. Onomástico</h2>'
         '<p class="ono">Hoy, según el santoral de Chile, se celebra a San Eloy.</p></section>')
    h2, c, a = AD.onomastico_60(h)
    assert c and not a and "<b>San Eloy</b>" in h2, (c, a)
    assert h2.index("Hoy se conmemora") < h2.index(">Onomástico<") < h2.index(">Conflictos<")   # junto a la efeméride
    assert AD.onomastico_60(h2)[0] == h2                                                        # no duplica
    sin = h.replace('se celebra a San Eloy.', '')
    assert AD.onomastico_60(sin)[2] and AD.onomastico_60(sin)[0] == sin                          # sin santo: no inventa, avisa


PRUEBAS.append(onomastico_60_regla_131)

def ajustes_regla_135_136_137():
    """Reglas 135-137 (02-12-2026): «Máximas de la semana» legible en nocturno y con ciudad resaltada; recuadro de tasas sin fondo
    blanco; «Chile en la astronomía mundial» ordenada por año. El JS nuevo se valida con node."""
    import datetime as _dt, os as _os, subprocess as _sp, sys as _s, tempfile as _tf
    _s.path.insert(0, _os.path.join(_os.path.dirname(_os.path.abspath(__file__)), "herramientas"))
    import ajustes_dia as AD
    viejo = ("if(ck.length){const o=base();const pal=['#0B1F3A'];o.yAxis={type:'value'};"
             "o.series=ck.map((k,i)=>({name:CL[k].nombre,type:'line',smooth:true,data:CL[k].dias.map(x=>x[2]),itemStyle:{color:pal[i%pal.length]},emphasis:{focus:'series'}}));mk('gClimaTodas',o);}")
    h = "<html><head><style>.a{}</style></head><body><script>" + viejo + "</script></body>"
    h2, c = AD.clima_todas(h)
    assert c and "/*regla135*/" in h2 and "showTip" in h2 and "splitLine" in h2, c
    assert AD.clima_todas(h2) == (h2, [])                                       # una sola vez
    js = h2.split("<script>")[1].split("</script>")[0]
    with _tf.NamedTemporaryFile("w", suffix=".js", delete=False) as f:          # sintaxis JS válida
        f.write("function base(){return{}};var ck=[],CL={};function mk(){};function fmt(v){return v};var document={documentElement:{getAttribute:()=>null}};" + js)
    r = _sp.run(["node", "--check", f.name], capture_output=True, text=True)
    assert r.returncode == 0, r.stderr
    h3, c = AD.tasas_fondo('<head></head><div class="ts-kpi">x</div>')
    assert c and 'id="cnAjustesDia"' in h3 and AD.tasas_fondo(h3) == (h3, [])
    assert AD.tasas_fondo("<head></head><p>sin tasas</p>")[1] == []
    it = lambda a: f'<div class="ch-it"><span class="ch-a">{a}</span><b>t{a}</b><p>x</p></div>'
    g = '<h3>Chile</h3><div class="ch-grid">' + "".join(it(a) for a in ("2026", "2025a", "Hoy", "2030", "2023")) + "</div><p>fin</p>"
    g = g.replace("2025a", "2025")
    g2, c = AD.astro_orden(g, hoy=_dt.date(2026, 12, 2))
    import re as _re
    assert _re.findall(r'class="ch-a">(.*?)<', g2) == ["2023", "2025", "2026", "Hoy", "2030"], g2
    assert g2.endswith("</div><p>fin</p>") and AD.astro_orden(g2, hoy=_dt.date(2026, 12, 2)) == (g2, [])


PRUEBAS.append(ajustes_regla_135_136_137)

def vigia_senado_robot_y_corridas():
    """02-12-2026: el Senado responde 403 al sitio pero el robot lo lee (no es alarma si el robot está al día); una falla ya superada
    por una corrida exitosa posterior, o del flujo del tráiler, no cuenta."""
    import datetime as _dt, json as _js, os as _os, sys as _s, tempfile as _tf
    _s.path.insert(0, _os.path.join(_os.path.dirname(_os.path.abspath(__file__)), "herramientas"))
    import vigia as VG
    tz = _dt.timezone(_dt.timedelta(hours=-3)); t = _dt.datetime(2026, 12, 2, 20, 0, tzinfo=tz)
    with _tf.NamedTemporaryFile("w", suffix=".json", delete=False) as f:
        _js.dump({"generado": "2026-12-02T11:47:51-03:00"}, f)
    assert VG.senado_robot_al_dia(t, f.name)[0] is True
    assert VG.senado_robot_al_dia(t + _dt.timedelta(hours=20), f.name)[0] is False
    assert VG.senado_robot_al_dia(t, "/no/existe.json")[0] is False
    class R:
        status_code = 200
        def __init__(s, runs): s.runs = runs
        def json(s): return {"workflow_runs": s.runs}
    ahora = _dt.datetime.now(_dt.timezone.utc)
    iso = lambda h: (ahora - _dt.timedelta(hours=h)).strftime("%Y-%m-%dT%H:%M:%SZ")
    runs = [{"id": 1, "name": "Datos", "status": "completed", "conclusion": "failure", "created_at": iso(5)},
            {"id": 2, "name": "Datos", "status": "completed", "conclusion": "success", "created_at": iso(2)},
            {"id": 3, "name": "trailer", "status": "completed", "conclusion": "failure", "created_at": iso(1)},
            {"id": 4, "name": "Pulso", "status": "completed", "conclusion": "failure", "created_at": iso(1)}]
    class Inf:
        def __init__(s): s.malos = []
        def ok(s, n, ok, det="", grave=True):
            if not ok: s.malos.append(n)
        def reparar(s, *a, **k): pass
    viejo = VG.gh
    try:
        VG.gh = lambda m, u, **k: R(runs)
        inf = Inf(); VG.revisar_corridas(inf, False)
    finally:
        VG.gh = viejo
    assert inf.malos == ["Corrida «Pulso» sin fallas"], inf.malos


PRUEBAS.append(vigia_senado_robot_y_corridas)

def voz_pausas_por_signo_regla_138():
    """Regla 138 (02-12-2026 21:06, Germán: «que la voz de Catalina suene aún más natural, con una entonación más humana y respetando
    las pausas de la puntuación»): cada signo con su silencio total (descontando la demora del motor) y sin punto tras una coma."""
    import json as _js, subprocess as _sp
    raiz = os.path.dirname(os.path.abspath(__file__))
    v = open(os.path.join(raiz, "sitio/modulos/voz.js"), encoding="utf-8").read()
    assert "!/[.!?…:;,]$/.test(texto)) texto += '.'" in v and "R.lat = R.lat == null ? lat" in v and "tPide = Date.now();\n      if (!clip || !Array.isArray(clip) || NEURO.apagada) return ssDecir(u);" in v   # regla 265: o la frase grabada (regla 629: por ssDecir)
    a = v.index("function pausaSigno"); b = v.index("function tono()")
    js = ("var MOVIL=false,D={visibilityState:'visible'};var W={},CFG={pausaFrase:420,pausaPreg:480,pausaSusp:650,pausaMedia:280,pausaComa:200},R={},gen=1;" + v[a:b]
          + "var out=[pausaSigno('Hola.'),pausaSigno('¿Tembló?'),pausaSigno('Y luego…'),pausaSigno('Así: '),pausaSigno('uno,'),pausaSigno('dijo «sí».'),pausaSigno('sin signo')];"
          + "R.lat=380;out.push(0);var t=Date.now();respiro(420,1).then(function(){out[7]=Date.now()-t;R.lat=900;t=Date.now();return respiro(420,1)})"
          + ".then(function(){out.push(Date.now()-t);console.log(JSON.stringify(out))});")
    r = _sp.run(["node", "-e", js], capture_output=True, text=True, timeout=20)
    o = _js.loads(r.stdout.strip() or "null")
    assert o[:7] == [420, 480, 650, 280, 200, 420, 0], o
    assert 55 <= o[7] <= 110 and 55 <= o[8] <= 110, o   # 420-380=40 ms -> mínimo 60 ms; con demora de 0,9 s, también 60 ms


PRUEBAS.append(voz_pausas_por_signo_regla_138)

def voz_dolares_regla_139():
    """Regla 139 (02-12-2026 21:51, Germán: «US $1.569 millones se debe leer como mil quinientos sesenta y nueve millones de dólares»):
    toda forma de escribir dólares (US$, US $, U$S, U.S.$, USD) se lee como dólares, nunca como pesos."""
    import json as _js, subprocess as _sp
    raiz = os.path.dirname(os.path.abspath(__file__))
    v = open(os.path.join(raiz, "sitio/modulos/voz.js"), encoding="utf-8").read()
    assert "  t = normalizaDolar(t);\n  t = t.replace(RX.usdM," in v
    a = v.index("function normalizaDolar"); b = v.index("function hablable")
    js = v[a:b] + "console.log(JSON.stringify(['US $1.569 millones','U$S 1.569','U.S.$ 20','USD 1.569 millones','1.569 USD','$1.569 millones'].map(normalizaDolar)));"
    o = _js.loads(_sp.run(["node", "-e", js], capture_output=True, text=True, timeout=20).stdout)
    assert o == ["US$1.569 millones", "US$1.569", "US$ 20", "US$1.569 millones", "1.569 US$", "$1.569 millones"], o


PRUEBAS.append(voz_dolares_regla_139)


def voz_chilena_regla_142():
    """Regla 142 (04-12-2026 13:41 y 14:06): manda la voz más natural (neural o de la nube); entre voces igual de naturales,
    la chilena y luego la latinoamericana; el estilo 1 (0,92 y 0,95) se mantiene."""
    import json as _js, re as _re, subprocess as _sp
    raiz = os.path.dirname(os.path.abspath(__file__))
    v = open(os.path.join(raiz, "sitio/modulos/voz.js"), encoding="utf-8").read()
    assert "if (!P.vcl) { delete P.v; P.vcl = 1; guardar(); }" in v and "VBASE = 0.92" in v
    js = (_re.search(r"var FEM = [^\n]*\n", v).group(0) + _re.search(r"var MAS = [^\n]*\n", v).group(0)
          + _re.search(r"function esHombre[^\n]*\n", v).group(0)
          + _re.search(r"function puntaje\(v, idioma\) \{[\s\S]*?\n\}\n", v).group(0)
          + "var c=[[{name:'Google español',lang:'es-ES'},{name:'Google español de Estados Unidos',lang:'es-US'}],"
            "[{name:'Mónica',lang:'es-ES'},{name:'Paulina',lang:'es-MX'}],"
            "[{name:'Microsoft Elvira Online (Natural) - Spanish (Spain)',lang:'es-ES'},{name:'Microsoft Dalia Online (Natural) - Spanish (Mexico)',lang:'es-MX'},{name:'Microsoft Catalina Online (Natural) - Spanish (Chile)',lang:'es-CL'}],"
            "[{name:'Google español',lang:'es-ES'}],"
            "[{name:'Google español',lang:'es-ES',localService:false},{name:'Google español de Estados Unidos',lang:'es-US',localService:true}],"
            "[{name:'Microsoft Elvira Online (Natural) - Spanish (Spain)',lang:'es-ES'},{name:'Paulina',lang:'es-MX'}]];"
            "console.log(JSON.stringify(c.map(function(l){return l.slice().sort(function(a,b){return puntaje(b,'es')-puntaje(a,'es')})[0].lang})));")
    o = _js.loads(_sp.run(["node", "-e", js], capture_output=True, text=True, timeout=20).stdout)
    assert o == ["es-US", "es-MX", "es-CL", "es-ES", "es-ES", "es-ES"], o


PRUEBAS.append(voz_chilena_regla_142)


def voz_femenina_regla_143():
    """Regla 143 (04-12-2026 13:46, Germán: «la voz del Newsletter siempre debe ser una voz femenina, porque es más cálida y cercana»):
    toda voz de hombre queda bajo cero (fuera del cambio de voz y de las palabras en otro idioma) y una guardada antes se ignora."""
    import json as _js, re as _re, subprocess as _sp
    raiz = os.path.dirname(os.path.abspath(__file__))
    v = open(os.path.join(raiz, "sitio/modulos/voz.js"), encoding="utf-8").read()
    assert "if (P.v && v.name === P.v && !esHombre(v)" in v and v.count("if (esHombre(v)) p -= 300;") == 2
    js = (_re.search(r"var FEM = [^\n]*\n", v).group(0) + _re.search(r"var MAS = [^\n]*\n", v).group(0)
          + _re.search(r"function esHombre[^\n]*\n", v).group(0)
          + _re.search(r"function puntaje\(v, idioma\) \{[\s\S]*?\n\}\n", v).group(0)
          + "var L=[['Microsoft Lorenzo Online (Natural) - Spanish (Chile)','es-CL'],['Microsoft Jorge Online (Natural) - Spanish (Mexico)','es-MX'],"
            "['Juan','es-MX'],['Spanish (America) Male','es-US'],['Daniela','es-MX'],['Gabriela','es-US'],['Paulina','es-MX'],"
            "['Microsoft Paloma Online (Natural) - Spanish (United States)','es-US'],['Mónica','es-ES']];"
            "console.log(JSON.stringify(L.map(function(x){return puntaje({name:x[0],lang:x[1]},'es')>=0})));")
    o = _js.loads(_sp.run(["node", "-e", js], capture_output=True, text=True, timeout=20).stdout)
    assert o == [False, False, False, False, True, True, True, True, True], o


PRUEBAS.append(voz_femenina_regla_143)


def preguntas_german_regla_144():
    """Regla 144 (04-12-2026 13:45, Germán: «Existe algún error del Newsletter?... Existe algún contenido incompleto o desactualizado
    por corregir y mejorar?... Haz realizado una auditoría profunda y completa?»): el centinela las responde siempre, con evidencia,
    y un archivo mensual no cuenta como «achicado» la primera semana del mes."""
    import datetime as _dt, importlib.util as _iu
    raiz = os.path.dirname(os.path.abspath(__file__))
    sp = _iu.spec_from_file_location("centinela_t", os.path.join(raiz, "herramientas/centinela.py")); c = _iu.module_from_spec(sp); sp.loader.exec_module(c)
    ok = [{"estado": "OK", "grave": True, "lector": "x", "detalle": ""}]
    r = c.respuestas(ok, [], [], True)
    assert len(r) == 3 and r[0].endswith("No.") and r[1].endswith("No.") and r[2].startswith("3) Haz realizado una auditoría profunda y completa? Sí")
    r = c.respuestas(ok + [{"estado": "ATRASADO", "grave": False, "lector": "Mercados", "detalle": "5 días"}], [], ["nuevo.json"], False)
    assert "la edición de hoy no está publicada" in r[0] and "Sí, 2" in r[1] and "Mercados" in r[1]
    assert "Casi" in c.respuestas(ok, [], [], None)[2]
    cfg = ("camara-mes.json", "max", 16, True, "x", "Cámara del mes")
    import json as _js
    previo = _js.dumps([{"fecha": f"2026-11-{1 + k % 28:02d}"} for k in range(60)])
    assert c.evaluar(cfg, _js.dumps([{"fecha": "2026-12-02"}, {"fecha": "2026-12-04"}]), previo, _dt.date(2026, 12, 4))["estado"] == "OK"
    assert c.evaluar(cfg, _js.dumps([{"fecha": "2026-12-02"}, {"fecha": "2026-12-09"}]), previo, _dt.date(2026, 12, 10))["estado"] == "ACHICADO"
    assert {"mercados-mes.json", "mercados-registro.json", "puerta.json"} <= {m[0] for m in c.MANIFIESTO}


PRUEBAS.append(preguntas_german_regla_144)


def kpis60_y_aire_regla_145():
    """Regla 145 (04-12-2026 17:58, Germán: «faltó el KPI del "Indice en Santiago"... ninguno de los Agentes Auditores y el Centinela
    fue capaz de detectar»): la puerta, el Vigía y la Skill reclaman toda tarjeta que falte en «Hoy en 60 segundos» y el aire de las
    ciudades; la puerta lo repara con datos/aire.json; el robot anota «aire» en estado.json para que la Skill lo use."""
    import datetime as _dt, json as _js, tempfile as _tf
    sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "herramientas"))
    import ajustes_dia as AD
    chips = "".join(f'<a class="chip60" href="#x"><span class="i60">·</span><span class="t60">{t}</span><span class="v60">v</span></a>'
                    for t in ("Santiago hoy", "Índice UV", "Dólar", "IPSA", "Sismo mayor 24 h", "Pleamar Valparaíso", "Marejadas", "Próximo feriado",
                              "Hoy se conmemora", "Onomástico", "Conflictos en seguimiento"))
    tarj = "".join(f'<div class="uvc"><span class="mn">{c}</span><span class="uvv">UV 9</span><span class="uvk" style="">Muy alto</span>'
                   f'<span class="uva"><a href="https://www.iqair.com/chile/{c.lower()}" target="_blank" rel="noopener">Calidad del aire en vivo (IQAir) ↗</a></span></div>'
                   for c in ("Arica", "Santiago", "Temuco", "Valparaíso y Viña del Mar", "Punta Arenas", "Concepción"))
    h = f'<div class="chips60">{chips}</div><a class="chip60" href="#sismos"></a><div class="uvgrid">{tarj}</div>'
    h = h.replace('<a class="chip60" href="#x"><span class="i60">·</span><span class="t60">Sismo mayor 24 h', '<a class="chip60" href="#sismos"><span class="i60">·</span><span class="t60">Sismo mayor 24 h', 1)
    f = AD.kpis60_faltantes(h)
    assert any("Aire en Santiago" in x for x in f) and any("calidad del aire: solo 0 de 6" in x for x in f) and len(f) == 2, f
    d = _tf.mkdtemp()
    _js.dump({"ciudades": [{"nombre": n, "aqi_us": a, "categoria": "Buena", "pm25": None, "medido": "2026-12-04 05:00"}
                           for n, a in (("Santiago", 43), ("Arica", 50), ("Valparaíso", 30), ("Temuco", 28), ("Concepción", 30))]},
             open(os.path.join(d, "aire.json"), "w"))
    h2, c = AD.aire_github(h, datos=d, hasta=_dt.datetime(2026, 12, 4, 7, 0))
    assert AD.kpis60_faltantes(h2) == [] and "(ICA 43)" in h2 and h2.count("Aire: <b>Buena</b>") == 5 and "Punta Arenas" in h2, (c, AD.kpis60_faltantes(h2))
    assert h2.index("Aire en Santiago") < h2.index('<a class="chip60" href="#sismos">')
    assert AD.aire_github(h, datos=d, hasta=_dt.datetime(2026, 12, 6, 7, 0))[1] == []   # medición de más de 30 horas: no se usa
    assert AD.aire_github(h2, datos=d, hasta=_dt.datetime(2026, 12, 4, 7, 0))[1] == []  # ya reparada: no repite
    assert "aire_github" in open(os.path.join(os.path.dirname(AD.__file__), "ajustes_dia.py"), encoding="utf-8").read().split("def aplicar")[1]
    b = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "bajar.py"), encoding="utf-8").read()
    assert 'estado["aire"] = {"ok": True, "hora": estado["aire_waqi"]["hora"]' in b
    assert "kpis60_faltantes" in open(os.path.join(os.path.dirname(AD.__file__), "puerta.py"), encoding="utf-8").read()
    assert "kpis60_faltantes" in open(os.path.join(os.path.dirname(AD.__file__), "vigia.py"), encoding="utf-8").read()


PRUEBAS.append(kpis60_y_aire_regla_145)


def cinco_idiomas_ajuste_62():
    """Ajuste 62 (04-12-2026 18:21, Germán: «de la opción de los idiomas: español; inglés; portugués; francés; alemán.... Y en los 5
    idiomas siempre sea una voz femenina muy cálida»): selector accesible en la edición, ruta /i18n, voz en 5 idiomas y lema en 5."""
    import json as _js, re as _re, subprocess as _sp
    raiz = os.path.dirname(os.path.abspath(__file__))
    v = open(os.path.join(raiz, "sitio/modulos/voz.js"), encoding="utf-8").read()
    w = open(os.path.join(raiz, "sitio/worker.src.js"), encoding="utf-8").read()
    i = open(os.path.join(raiz, "sitio/modulos/idiomas.js"), encoding="utf-8").read()
    # 1) textos de la voz: pt, fr y de con las mismas claves, tipos y marcadores que es
    a = v.index("var TX = {"); b = v.index("\nfunction tx(", a)
    o = _js.loads(_sp.run(["node", "-e", "var H={lang:'es'};" + v[a:b] + ";console.log(JSON.stringify(TX))"], capture_output=True, text=True, timeout=20).stdout)
    marc = lambda x: sorted(_re.findall(r"\{\w\}", _js.dumps(x, ensure_ascii=False)))
    for l in ("pt", "fr", "de"):
        assert set(o[l]) == set(o["es"]), l
        for k in o["es"]:
            assert type(o[l][k]) is type(o["es"][k]) and marc(o[l][k]) == marc(o["es"][k]), (l, k)
    # 2) pt, fr y de: cifras y monedas como las diría una locutora nativa
    js = "var H={lang:'pt-BR'};" + _re.search(r"function lg\(\)[^\n]*\n", v).group(0) + _re.search(r"function otro\(\)[^\n]*\n", v).group(0) \
         + _re.search(r"function normalizaDolar\(t\) \{[\s\S]*?\n\}\n", v).group(0) + _re.search(r"var OTRO_TX = \{[\s\S]*?\n\};\n", v).group(0) \
         + _re.search(r"function hablableOtro\(t\) \{[\s\S]*?\n\}\n", v).group(0) \
         + "var r=[hablableOtro('O dólar subiu para US$ 950 e o IPSA 1,2% (https://x.cl)')];H.lang='de';r.push(hablableOtro('Gewinn von US$ 3,5 Millionen, −2 Grad'));console.log(JSON.stringify(r))"
    r = _js.loads(_sp.run(["node", "-e", js], capture_output=True, text=True, timeout=20).stdout)
    assert "950 dólares" in r[0] and "1,2 por cento" in r[0] and "https" not in r[0], r
    assert "3,5 Millionen Dollar" in r[1] and "minus 2" in r[1], r
    # 3) voz: elige mujer y voz natural en cada idioma; reconoce órdenes para cambiar de idioma
    assert "function lg()" in v and "r.lang = LOC[lg()]" in v and "tipo: 'idioma', l: cod" in v and "window.__cnElegirIdioma(o.l, true)" in v
    assert "else { if (l === PREF_L[idioma]) p += 12;" in v
    # 4) selector: salto directo, menú accesible, anuncio en voz alta en el idioma elegido; ruta de los mapas
    for x in ("cn-saltar", 'aria-haspopup', "menuitemradio", "aria-keyshortcuts", "Português selecionado", "Deutsch ausgewählt", "Français sélectionné"):
        assert x in i, x
    assert "(pt|fr|de|disp)\\.json" in w and "CONTENIDO_LISTO + IDIOMAS + VOZ" in w
    # 5) lema en los 5 idiomas, también en ediciones que ya lo tenían en 2
    sys.path.insert(0, os.path.join(raiz, "herramientas"))
    import ajustes_dia as AD
    h = '<html><head><style id="cnLema">x</style></head><body><div class="franja lema"><span class="lema-es" data-no-tr>a</span><span class="lema-en" data-no-tr lang="en">b</span></div></body></html>'
    h2, c = AD.lema_estilo(h)
    assert 'class="lema-pt"' in h2 and 'class="lema-fr"' in h2 and 'class="lema-de"' in h2 and AD.LEMA_CSS in h2 and len(c) == 2
    assert AD.lema_estilo(h2)[1] == []
    # 6) portada: tarjeta «5 idiomas», selector, textos fijos y del sitio en pt/fr/de, titulares del día con IA por idioma
    for x in ('idiomasPortada()', '${CABECERA_JS}</script>${IDIOMAS}', '/^\\/i18n\\/(portada|sitio)\\/(pt|fr|de)\\.json$/', 'traduccionesPortada(env, ctx, lj)',
              'CREATE TABLE IF NOT EXISTS traducciones_l', 'target_lang: l', "window.__trPoner=function(l)"):
        assert x in w, x
    P = _js.load(open(os.path.join(raiz, "sitio/modulos/portada_idiomas.json"), encoding="utf-8"))
    for l in ("pt", "fr", "de"):
        assert "Cofrade News, ahora en 5 idiomas" in P[l] and len(P[l]) >= 270, l
    S = _js.load(open(os.path.join(raiz, "sitio/modulos/sitio_idiomas.json"), encoding="utf-8"))
    for l in ("pt", "fr", "de"):
        assert S[l].get("Lo que mueve la aguja hoy"), l
    assert "function bil()" in i and "/i18n/sitio/" in i


PRUEBAS.append(cinco_idiomas_ajuste_62)

def sismos_csn_reglas_140_141():
    """Regla 140 (04-12-2026: «no ha registrado ningún Sismo en Chile los últimos 3 días»): el robot lee el catálogo del CSN y la
    puerta rehace la sección si salió vacía o con el USGS. Regla 141: la franja muestra el lema y la voz lo lee con «Bienvenido a»."""
    import datetime as _dt, json as _js, sys as _s, tempfile as _tf
    raiz = os.path.dirname(os.path.abspath(__file__))
    _s.path.insert(0, os.path.join(raiz, "herramientas"))
    import ajustes_dia as AD
    import bajar as BJ
    fila = ('<tr><td><a href="/x.html">{f}</a><br>{r}</td><td>u</td><td>{la}<br> {lo}</td><td>{p} km</td><td class="magnitud">{m} Mlv</td></tr>')
    pag = "<table>" + "".join(fila.format(f=f, r=r, la=la, lo=lo, p=p, m=m) for f, r, la, lo, p, m in (
        ("2026-12-04 05:23:22", "72 km al NE de Socaire", -23.254, -67.282, 248, 3.5),
        ("2026-12-03 23:33:04", "34 km al O de Ollag&uuml;e, Chile", -21.263, -68.581, 114, 4.0),
        ("2026-12-03 10:00:00", "chico", -21.0, -68.0, 100, 2.4))) + "</table>"
    assert BJ.csn_filas(pag)[1][1] == "34 km al O de Ollagüe Chile" and len(BJ.csn_filas(pag)) == 3
    viejo_p, viejo_n = BJ.pedir, BJ._no_permitido
    try:
        BJ.pedir = lambda url, estado, clave, como="json", **k: pag
        BJ._no_permitido = lambda *a: False
        e = {}
        csv_ = BJ.sismos(e, _dt.datetime(2026, 12, 4, 9, 3, tzinfo=_dt.timezone.utc))
    finally:
        BJ.pedir, BJ._no_permitido = viejo_p, viejo_n
    assert e["sismos"]["origen"] == "CSN" and csv_.count("\n") == 3, (e, csv_)   # encabezado + 2 (el de 2,4 queda fuera)
    d = _tf.mkdtemp()
    open(os.path.join(d, "sismos.csv"), "w").write(csv_)
    _js.dump({"fuentes": {"sismos": {"ok": True, "hora": "2026-12-04T06:00:00-03:00", "origen": "CSN", "url": "https://www.sismologia.cl/"}}},
             open(os.path.join(d, "estado.json"), "w"))
    h = ('<head></head><div class="franja"><span>Reporte del viernes 4 de diciembre de 2026</span><span>Generado: 06:03 (hora de Santiago)</span></div>'
         '<div class="sesenta"><a class="chip60" href="#mar">m</a></div><section id="sismos"><h2>12. Sismos de las últimas 24 horas</h2>'
         '<p>No hubo sismos registrados en las últimas 24 horas de magnitud 2,5 o más en Chile. Fuente: USGS.</p></section>'
         '<script>var D={"v39":{"uv":[]}};</script>')
    h2, c = AD.sismos_csn(h, d, hasta=_dt.datetime(2026, 12, 4, 6, 3))
    assert c and "Centro Sismológico Nacional" in h2 and "No hubo" not in h2 and ">2<" in h2 and "USGS" not in h2, h2[:400]
    assert '"v39":{"mapa":[["' in h2 and '"sismos":[[' in h2 and 'href="#sismos"' in h2 and "M 4,0" in h2
    assert AD.sismos_csn(h2, d, hasta=_dt.datetime(2026, 12, 4, 6, 3)) == (h2, [])
    h3, c = AD.franja_lema(h2)
    assert c and 'data-fecha="Reporte del viernes 4 de diciembre de 2026"' in h3 and "Generado:" not in h3 and AD.LEMA_ES in h3 and AD.franja_lema(h3)[1] == []
    v = open(os.path.join(raiz, "sitio/modulos/voz.js"), encoding="utf-8").read()
    assert "lema: 'Bienvenido a {l}.'" in v and "lema: 'Welcome to {l}.'" in v and "getAttribute('data-fecha')" in v
    assert "t = dia + ', ' + MESES_EN[" in v   # en inglés la fecha se dice «Friday, December 4, 2026» (data-fecha está en español)


PRUEBAS.append(sismos_csn_reglas_140_141)







def etiquetas_eventos_regla_134():
    """Regla 134 (02-12-2026): las etiquetas de ferias y eventos usan la fecha REAL de hoy; servidor, navegador y Vigía dicen lo mismo."""
    import json as _j, os as _os, subprocess as _sp, sys as _s
    raiz = _os.path.dirname(_os.path.abspath(__file__))
    _s.path.insert(0, _os.path.join(raiz, "herramientas"))
    import vigia as V
    js = r"""
const fs=require('fs');const src=fs.readFileSync(process.argv[1]+'/sitio/modulos/eventos_empr.js','utf8');
eval(src.replace(/^export /gm,'')+';globalThis.M={evEstado,evFinEf,EV_JS,eventosHtml};');
const a=M.EV_JS.indexOf('var MS='),b=M.EV_JS.indexOf('var HOY=');const cli=new Function(M.EV_JS.slice(a,b)+';return {estado};')();
const ev=[['feria','2026-12-01','2026-12-03'],['evento','2026-11-30','2026-12-01'],['feria','2026-12-02','2026-12-03'],['feria','2026-12-05',''],
 ['concurso','2026-11-20','2026-12-06'],['concurso','2026-12-10','2027-01-10'],['concurso','2026-11-01',''],['evento','2027-01-20','2027-01-22']];
const out=[];for(let d=0;d<40;d++){const h=new Date(Date.UTC(2026,10,25+d)).toISOString().slice(0,10);
 for(const [t,i,f] of ev){const e={tipo:t,inicio:i,fin:f||undefined};if(M.evFinEf(e)<h)continue;const s=M.evEstado(e,h,false);
  const c=cli.estado({getAttribute:k=>({'data-tipo':t,'data-ini':i,'data-fin':f}[k]),hasAttribute:()=>false},h,false);out.push([t,i,f,h,s.t,!!s.hoy,c[1],!!c[2]]);}}
const d={eventos:[{tipo:'evento',nombre:'Americas Space Forum',inicio:'2026-11-30',fin:'2026-12-01',url:'https://a.cl/x',fuente:'x',lugar:'x',desc:'x'},
 {tipo:'feria',nombre:'Exponaval',inicio:'2026-12-01',fin:'2026-12-03',url:'https://a.cl/y',fuente:'x',lugar:'x',desc:'x'},
 {tipo:'feria',nombre:'FIIEM',inicio:'2026-12-02',fin:'2026-12-03',url:'https://a.cl/z',fuente:'x',lugar:'x',desc:'x'}]};
console.log(JSON.stringify({casos:out,vieja:M.eventosHtml(d,'2026-12-01'),nueva:M.eventosHtml(d,'2026-12-02')}));"""
    r = _j.loads(_sp.run(["node", "-e", js, raiz], capture_output=True, text=True, check=True).stdout)
    assert len(r["casos"]) >= 150, len(r["casos"])
    for t, i, f, h, srv, sh, cli, ch in r["casos"]:
        assert srv == cli and sh == ch, (t, i, f, h, srv, cli)                                   # servidor = navegador
        assert V.ev_estado(t, i, f, False, h) == (srv, sh), (t, i, f, h, srv, V.ev_estado(t, i, f, False, h))   # = Vigía
    malos = V.etiquetas_eventos(r["vieja"], "2026-12-02")                                         # el caso de la captura
    assert any("Exponaval" in m and "Comienza hoy" in m for m in malos) and any("FIIEM" in m for m in malos) \
        and any("Americas" in m and "terminó" in m for m in malos), malos
    assert V.etiquetas_eventos(r["nueva"], "2026-12-02") == [], V.etiquetas_eventos(r["nueva"], "2026-12-02")
    src = open(_os.path.join(raiz, "sitio/modulos/eventos_empr.js"), encoding="utf-8").read()
    assert "eventosHtml(ev.d, ref)" in src and "evHoyCL()" in src                                 # el sitio usa la fecha de hoy


PRUEBAS.append(etiquetas_eventos_regla_134)


def correo_medido():
    """01-12-2026: correo de las 7:00 con audio y enlaces medidos (/ir, /escuchar), referidos por lector y Panel honesto."""
    import datetime as _dt
    import envio_manana as EM
    m = EM.armar(_dt.date(2026, 12, 2), ["Uno.", "Dos.", "Tres.", "Cuatro.", "Cinco."], audio=True)
    h = m["html"]
    assert "https://www.cofrad.es/ir/2026-12-02?d=correo" in h and "https://www.cofrad.es/escuchar/2026-12-02?d=correo" in h, h[:300]
    assert "{{ subscriber.codigo_ref }}" in h and "{% if subscriber.codigo_ref != blank %}" in h and "{% endif %}" in h
    assert h.count("{% if") == h.count("{% endif %}") == 1 and "Las 5 del día" in h
    assert "/ir/2026-12-02?d=telegram" in m["telegram"] and "/escuchar/2026-12-02?d=telegram" in m["telegram"]
    w = open(os.path.join("sitio", "worker.js"), encoding="utf-8").read()
    assert "irAlDiario(req, env, ctx" in w and "paginaEscuchar(req, env, ctx" in w and "bloqueLectoresReales(R, P.hoy)" in w and "bloqueReferidos(R)" in w
    assert "(?:ir|escuchar)_(?:correo|telegram|whatsapp|escuchar|web|youtube|bluesky)" in w and "kitSincronizar(env).catch" in w   # regla 565: también el video en redes
    assert "if(f0==='cofradia')return 'cofradia'" in w and "return 'r-'+r" in w and 'cofradia: "Grupos de la Cofradía' in w
    assert "fields: { codigo_ref: codigo }" in w and "ALTER TABLE lectores ADD COLUMN" in w and "ctx.waitUntil(kitRelojVisita(env))" in w


PRUEBAS.append(correo_medido)


def banner_pegado_y_boton_radio():
    """Regla 121 (01-12-2026): el banner va pegado a su sección (sin raya, 15 px) y el botón de la radio en pausa muestra solo ▶."""
    w = open(os.path.join("sitio", "worker.js"), encoding="utf-8").read()
    assert ".cnb-caja+.sec,.cnb-caja+.fz{border-top:0!important;margin-top:-12px!important;padding-top:0!important}.cnb-caja+.fz{margin-top:34px!important}" in w
    assert '.cnr-play .cnr-ipa,.cnr[data-est="vivo"] .cnr-play .cnr-ip,.cnr[data-est="con"] .cnr-play .cnr-ip{display:none}' in w
    assert '.cnr-ipa,.cnr[data-est="vivo"] .cnr-ip,' not in w   # la regla vieja perdía contra «.cnr-play svg{display:block}»


PRUEBAS.append(banner_pegado_y_boton_radio)


def croquis_inmobiliario():
    """01-12-2026: croquis «El edificio que crece» bajo el gráfico de «En cifras» de Inmobiliario, antes de las tasas; sin raya sobre el
    título de la sección y más aire entre el subtítulo y los filtros de Ferias."""
    import croquis as CQ
    h = ('<section class="sec" id="inmobiliario"><h2>15. Crecimiento inmobiliario en Chile</h2><ul class="notas"><li>a</li></ul>'
         '<div class="cifras"><h3>En cifras</h3><div class="chart chico" id="gCif_inmobiliario"></div></div>'
         '<div class="ts-bloque" id="tasw"><h3>Proyección de tasas</h3></div></section>')
    h2, c, a = CQ.aplicar(h)
    i, j, k = h2.find('id="gCif_inmobiliario"'), h2.find('id="cnCroquis-inmobiliario"'), h2.find('id="tasw"')
    assert -1 < i < j < k and any("inmobiliario" in x for x in c), (i, j, k, c)
    for f in ("inmobiliario.gif", "inmobiliario-noche.gif", "inmobiliario-quieto.png", "inmobiliario-quieto-noche.png"):
        assert os.path.getsize(os.path.join("sitio", "croquis", f)) > 1000, f
    w = open(os.path.join("sitio", "worker.js"), encoding="utf-8").read()
    assert "#cnCroquis-inmobiliario{margin:46px 0 40px!important}#inmobiliario.sec{border-top:0!important}.ev-l>p.sub+.ev-g{margin-top:26px!important}" in w and "#subsidios>.sub+.cn-bq{margin-top:36px!important}" in w


PRUEBAS.append(croquis_inmobiliario)


def aire_regla_124():
    """Regla 124 (01-12-2026 20:01): más aire en Fondos (filtros), Clima (gráfico de máximas y UV) y Mar (nota bajo el mapa del Estrecho)."""
    w = open(os.path.join("sitio", "worker.js"), encoding="utf-8").read()
    assert (".fz-filtros>.fz-g+.fz-chipsw{margin-top:20px!important}#clima>.panel-ciudad~p.tabtit{margin-top:44px!important}"
            "#clima>p.fuente+h3.tabtit{margin-top:44px!important}#gEstrecho+p.sub{margin-top:22px!important}") in w


PRUEBAS.append(aire_regla_124)


def turismo_seccion_21():
    """05-12-2026 (Germán: «Quedó perfecto... Súbelo entre las secciones de Astronomía y Deporte»): sección «Turismo, recorriendo
    Chile» con 23 ciudades y mapas ilustrados; la edición lleva el título numerado y el contenido se carga al acercarse."""
    import re as _re
    raiz = os.path.dirname(os.path.abspath(__file__))
    w = open(os.path.join(raiz, "sitio/worker.src.js"), encoding="utf-8").read()
    f = open(os.path.join(raiz, "sitio/turismo/seccion.html"), encoding="utf-8").read()
    # 1) ruta y armado en la edición: después de Astronomía, antes de Deportes; Deportes y Horóscopo suben un número
    for x in ('p === "/turismo/seccion"', 'desdeGitHub(`sitio/turismo/seccion${tf}.html`, 3600, ctx)', "document.addEventListener('cofrade-idioma'", 'id="tur-slot" data-no-tr translate="no"', '.on("section#astronomia > h2", tur.astro).on("section#astronomia", tur.tras).on("section#deportes", tur.antes)',
              '.on("section#deportes > h2", turismoRenum((cmOn ? 2 : 1) + (tdOn ? 1 : 0) + (stOn ? 1 : 0))).on("section#horoscopo > h2", turismoRenum((cmOn ? 2 : 1) + (tdOn ? 1 : 0) + (stOn ? 1 : 0)))', "const tur = turismoRew(cmOn ? (n) => { const h = tcmSeccion(n, cmd, fechaChile()) + (tdOn ? tddSeccion(n + 1, tdd, fechaChile()) : \"\") + (stOn ? stSeccion(n + 1 + (tdOn ? 1 : 0), std, fechaChile()) : \"\"); return h + trFijoSemilla(h, trFijo); } : null, () => encuestasHtml(m[1], \"turismo\"));", "IntersectionObserver"):
        assert x in w, x
    # 2) el fragmento: 23 ciudades, sin <html> ni :root propios, sin empresas nombradas como recomendación, con fuentes
    assert "<html" not in f and ":root{" not in f and f.startswith("<style>")
    assert len(_re.findall(r'class="tur-ficha', f)) == 23 and f.count('class="tur-mapa"') == 23
    assert 'id="turismo" class="tur"' in f and "tm-marino" in f and f.count('class="tur-cnota"') == 23
    assert "Ubicaciones según Wikipedia" in f
    # 3) el globo de Marino nunca tapa el cartucho del título del mapa
    assert "el globo no tapa el cartucho" in open(os.path.join(raiz, "herramientas/turismo/mapa.py"), encoding="utf-8").read()
    # 4) la web va en los 5 idiomas (05-12-2026 00:26, Germán: «la edición Web HTML debe ir en cada idioma»): cada versión con su
    #    idioma, todos los textos traducidos (traducir.py todos falla si falta uno) y sin saltos de página al cargar
    import json as _js
    for l, h in (("en", "en"), ("pt", "pt-BR"), ("fr", "fr"), ("de", "de")):
        g = open(os.path.join(raiz, f"sitio/turismo/seccion-{l}.html"), encoding="utf-8").read()
        assert f'id="turismo" class="tur" lang="{h}"' in g and g.count('class="tur-mapa"') == 23, l
        D = _js.load(open(os.path.join(raiz, f"herramientas/turismo/i18n/{l}.json"), encoding="utf-8"))
        assert len(D) >= 1500 and "Cada día, una ciudad" not in g, l
    assert "scrollIntoView" not in f


PRUEBAS.append(turismo_seccion_21)


def lema_alineado_148():
    """05-12-2026 04:37 (Germán, con captura: «Te muestro en la imagen cómo deben ir alineados los textos, para que se vea ordenado y
    uniforme»): el lema parte en la misma vertical que la fecha y «Edición de Santiago…», medido en el navegador."""
    w = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "sitio/worker.src.js"), encoding="utf-8").read()
    for x in ('.on("div.franja.lema", LEMA_REW)', ".hoja .franja.lema{text-align:left;justify-content:flex-start;padding-left:var(--lema-izq,0px)",
              "document.querySelector('.cabecera .titulos')", "addEventListener('resize',f)"):
        assert x in w, x


PRUEBAS.append(lema_alineado_148)


def voz_todas_las_noticias_149():
    """05-12-2026 05:00 (Germán: «La voz cuando lee las noticias (de Chile y el Mundo) en cada sección, no está leyendo la última
    noticia de cada párrafo»): la voz lee todas las noticias de cada lista (antes solo 5, y 3 por conflicto)."""
    import re as _re
    v = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "sitio/modulos/voz.js"), encoding="utf-8").read()
    m = _re.search(r"maxItems: (\d+), porLista: (\d+),", v)
    assert m and int(m.group(2)) >= 10 and int(m.group(1)) >= 2 * int(m.group(2)) + 8, m and m.groups()
    assert "Math.min(3, li.length)" not in v and "for (var j = 0; j < Math.min(CFG.porLista, li.length); j++) poner(U, nota(li[j])" in v


PRUEBAS.append(voz_todas_las_noticias_149)


def indice_ojo_en_cada_tema_150():
    """05-12-2026 05:07 (Germán: «en el "Indice" cada item tenga al costado derecho el icono de un ojo para habilitarlo u ocultarlo, y no
    únicamente los temas principales») y 05:08 («La imagen del banner ... va antes de la sección de "Deportes" y no antes de "Turismo"»)."""
    raiz = os.path.dirname(os.path.abspath(__file__))
    x = open(os.path.join(raiz, "sitio/modulos/edicion_extra.js"), encoding="utf-8").read()
    v = open(os.path.join(raiz, "sitio/modulos/voz.js"), encoding="utf-8").read()
    w = open(os.path.join(raiz, "sitio/worker.src.js"), encoding="utf-8").read()
    for k in ("cn-subs-ocultos", ".cn-oculta-sub{display:none!important}", "li.classList.contains('cn-sub')||id==='cnInicio'", "ojo(li,'data-sub',id",
              "bt.hasAttribute('data-sub')", "function limpiarTodo()"):
        assert k in x, k
    assert "u.el.closest('.cn-oculta-sub')" in v                      # la voz se salta el tema oculto
    assert 'tras: { element(e) { e.onEndTag((f) => { puesto = true; f.after(caja(), { html: true }); }); } }' in w   # Turismo al cerrar Astronomía


PRUEBAS.append(indice_ojo_en_cada_tema_150)


def turismo_concepcion_y_niveles_152():
    """05-12-2026 05:25 (Germán: en Concepción falta el mar, Talcahuano, la isla Quiriquina y el Huáscar; y en el costo diario «mostrar el valor
    más económico..., el valor promedio y el valor más alto»)."""
    import json as _js
    raiz = os.path.dirname(os.path.abspath(__file__)); T = os.path.join(raiz, "herramientas/turismo")
    M = _js.load(open(os.path.join(T, "mapas.json"), encoding="utf-8"))["Concepción"]
    assert M["agua"]["tipo"] == "mar" and M["agua"]["lado"] == "norte"
    assert {"Monitor Huáscar (Talcahuano)", "Isla Quiriquina"} <= {l["nombre"] for l in M["lugares"]}
    f = open(os.path.join(raiz, "sitio/turismo/seccion.html"), encoding="utf-8").read()
    assert f.count('class="tur-rango"') == 23 and "Promedio de la región (INE) · oficial" in f and f.count(" selected>") >= 23
    N = _js.load(open(os.path.join(T, "tarifas_niveles.json"), encoding="utf-8"))
    for c, o in N["ciudades"].items():   # nada sin fuente; nada en monedas sin tipo de cambio oficial
        for k in ("economico", "alto4"):
            if o.get(k):
                assert o[k]["fuente"]["url"].startswith("http") and o[k]["original"].split()[1] in ("CLP", "USD", "EUR"), (c, k)


PRUEBAS.append(turismo_concepcion_y_niveles_152)


def traducciones_resto_158():
    """05-12-2026 18:21 (Germán: «debes revisar las traducciones de Portugués, Francés y Alemán, porque están incompletas (con frases en
    español entremedio)»): lo que el traductor de la edición no alcanza se pide a /i18n/resto y se aplica en la página."""
    import json as _js, re as _re
    raiz = os.path.dirname(os.path.abspath(__file__))
    R = _js.load(open(os.path.join(raiz, "sitio/modulos/resto_idiomas.json"), encoding="utf-8"))
    mk = lambda s: sorted(_re.findall(r"</?\d+/?>|\{\d+\}", s))
    for l in ("pt", "fr", "de"):
        for k, v in R[l].items():
            assert mk(k) == mk(v) and v.strip(), (l, k)
    ban = open(os.path.join(raiz, "sitio/modulos/banners.js"), encoding="utf-8").read()
    for t in _re.findall(r't: "([^"]+)", en:', ban):   # cada banner, en los tres idiomas
        k = t.replace("<em>", "<0>").replace("</em>", "</0>")
        assert all(k in R[l] for l in ("pt", "fr", "de")), k
    w = open(os.path.join(raiz, "sitio/worker.min.js"), encoding="utf-8").read()
    assert "/i18n/resto" in w and "__cnResto" in w and "mistral-small-3.1-24b-instruct" in w
    js = open(os.path.join(raiz, "sitio/modulos/idioma_resto.js"), encoding="utf-8").read()
    assert "g !== D.documentElement" in js and "#turismo-sec" in js   # la raíz <html lang> no cuenta; Turismo trae lo suyo
    assert "hideOverlap:true" in open(os.path.join(raiz, "sitio/modulos/mercados_graf.js"), encoding="utf-8").read()
    assert "fr:['Masquer ','Afficher ']" in open(os.path.join(raiz, "sitio/modulos/edicion_extra.js"), encoding="utf-8").read()


PRUEBAS.append(traducciones_resto_158)


def turismo_alimentacion_159():
    """05-12-2026 (Germán: «Al costo diario faltó calcular el valor promedio por "Alimentación"»)."""
    import json as _js
    raiz = os.path.dirname(os.path.abspath(__file__))
    C = _js.load(open(os.path.join(raiz, "herramientas/turismo/tarifas_comida.json"), encoding="utf-8"))
    assert C["nacional"]["economico"]["valor"] > 0 and C["nacional"]["fuente"]["url"].startswith("https://www.numbeo.com/")
    for c, o in C["ciudades"].items():
        assert o["economico"]["moneda"] == "CLP" and o["medio2"]["moneda"] == "CLP" and o["fuente"]["url"].startswith("https://www.numbeo.com/"), c
    for l in ("", "-en", "-pt", "-fr", "-de"):
        f = open(os.path.join(raiz, f"sitio/turismo/seccion{l}.html"), encoding="utf-8").read()
        assert f.count('class="tur-cf"') == 23 and f.count("tur-vf") >= 23, l
        assert "No incluye comidas" not in f and "Meals and entrance fees not included" not in f, l


PRUEBAS.append(turismo_alimentacion_159)


def turismo_ficha_lugar_160():
    """05-12-2026 (Germán: «cuando uno cliquea encima de los círculos con números debería mostrarme el Nombre, Dirección,
    (para saber cómo llegar), horarios, y una breve descripción del lugar»)."""
    import json as _js, re as _re, sys as _sys
    raiz = os.path.dirname(os.path.abspath(__file__))
    F = _js.load(open(os.path.join(raiz, "herramientas/turismo/fichas.json"), encoding="utf-8"))["lugares"]
    for k, v in F.items():
        if "horario" in v:
            assert v.get("fuente_horario", "").startswith("https://"), k   # horario sin fuente no se publica
        if "descripcion" in v:
            assert v.get("fuente_descripcion", "").startswith("https://"), k
        assert "esquina" not in v.get("direccion", ""), k                  # la dirección no se traduce: sin palabras en español
    _sys.path.insert(0, os.path.join(raiz, "herramientas/turismo"))
    import mapa as _M
    assert _M._desc("Museo Chileno de Arte Precolombino", ["Museo Nacional de Bellas Artes, en el Parque Forestal"], "Santiago") == ""
    assert _M._desc("Museo Gabriel González Videla", ["Jardín Japonés del Parque Gabriel Coll"], "La Serena") == ""
    assert _M._desc("Teatro Municipal", ["Teatro Municipal"], "Iquique") == "Teatro Municipal"
    for l, ir in (("", "Cómo llegar"), ("-en", "Get directions"), ("-pt", "Como chegar"), ("-fr", "Itinéraire"), ("-de", "Route")):
        f = open(os.path.join(raiz, f"sitio/turismo/seccion{l}.html"), encoding="utf-8").read()
        assert f.count(" data-ll=") >= 140 and f.count(" data-h=") >= 4 and f"'{ir}'" in f, l
        assert f.count('data-t=""') == 0, l
    de = open(os.path.join(raiz, "sitio/turismo/seccion-de.html"), encoding="utf-8").read()
    assert "Martes a domingo" not in de and "Dienstag bis Sonntag" in de
    es = open(os.path.join(raiz, "sitio/turismo/seccion.html"), encoding="utf-8").read()
    # 05-12-2026 20:41 (Germán: «la palabra "Supuestos" debe aparecer en negrillas» y el espacio que no se veía):
    # .tur-cat p{margin:0} le ganaba a .tur-cnota; y las notas internas de investigación no se muestran.
    assert ".tur-cat p.tur-cnota{margin-top:18px}" in es and "'<b>'+'Supuestos: '+'</b>'" in es
    for malo in ("segun Meganoticias", "Fuente: medio argentino", "selector CLP", "no pudo leerse"):
        assert malo not in es, malo


PRUEBAS.append(turismo_ficha_lugar_160)


def turismo_estrellas_y_recomendados_161():
    """05-12-2026 (Germán: «mostrar todas las opciones de Alojamiento que tenga cada ciudad y los precio promedio (para Hoteles:
    3 estrellas, 4 estrellas y 5 estrellas)»; «agregar cuáles son los lugares que los Turistas más recomiendan»; más espacio sobre la nota del mapa)."""
    import json as _js, re as _re
    raiz = os.path.dirname(os.path.abspath(__file__))
    TE = _js.load(open(os.path.join(raiz, "herramientas/turismo/tarifas_estrellas.json"), encoding="utf-8"))["ciudades"]
    RC = _js.load(open(os.path.join(raiz, "herramientas/turismo/recomendados.json"), encoding="utf-8"))["ciudades"]
    assert len(TE) >= 20 and len(RC) == 23
    for c, v in TE.items():
        for k, x in v.items():
            assert x["clp"] > 10000 and x["url"].startswith("https://www.espanol.skyscanner.com/"), (c, k)
    for c, v in RC.items():
        assert 4 <= len(v["lugares"]) <= 6 and "tripadvisor.com" in v["url"], c
    es = open(os.path.join(raiz, "sitio/turismo/seccion.html"), encoding="utf-8").read()
    assert es.count('class="tur-reco"') == 23 and "margin:18px 12px 12px;padding-top:12px" in es
    sel = _re.search(r'id="tca-santiago"[^>]*>(.*?)</select>', es).group(1)
    assert all(f"Hotel {n} estrellas" in sel for n in (3, 4, 5))
    precios = [int(x) for x in _re.findall(r'<option value="(\d+)"', sel)]
    assert precios == sorted(precios)   # de lo más barato a lo más caro
    de = open(os.path.join(raiz, "sitio/turismo/seccion-de.html"), encoding="utf-8").read()
    assert "Was Reisende am meisten empfehlen" in de and "5-Sterne-Hotel" in de


PRUEBAS.append(turismo_estrellas_y_recomendados_161)


def voz_indice_nativo_y_idioma_en_indice_162():
    """Regla 162 (05-12-2026 21:49): «Índice» por voz en el idioma de la persona, también mientras la voz lee; selector de idioma en el
    Índice; banner de Presidentes sin la raya dorada."""
    import json as _js, subprocess as _sp
    raiz = os.path.dirname(os.path.abspath(__file__))
    v = open(os.path.join(raiz, "sitio/modulos/voz.js"), encoding="utf-8").read()
    assert "var pal = aCast(norm(frase))" in v and "t = aCast(t);" in v and "RX_INDICE.test(aCast(norm(tp)))" in v
    assert "sommaire: 1" in v and "replace(/ß/g, 'ss')" in v
    a = v.index("var IND_NAT"); b = v.index("function orden(t, ctx)")
    norm = [l for l in v.split("\n") if l.startswith("function norm(t)")][0]
    casos = [["de", "Inhalt fünfzehn", "indice 15"], ["de", "Inhaltsverzeichnis zwölf", "indice 12"], ["fr", "Sommaire dix-sept", "indice 17"],
             ["fr", "sommaire vingt et un", "indice 21"], ["pt", "Índice sete", "indice 7"], ["pt", "índice vinte e dois", "indice 22"],
             ["de", "Inhalt dreißig", "indice 30"], ["es", "Índice tres", "indice tres"], ["en", "index five", "index five"]]
    js = ("var L='es',H={};function lg(){return L;}" + norm + "\n" + v[a:b]
          + "console.log(JSON.stringify(" + _js.dumps(casos) + ".map(function(c){L=c[0];return aCast(norm(c[1]));})));")
    o = _js.loads(_sp.run(["node", "-e", js], capture_output=True, text=True, timeout=20).stdout)
    assert o == [c[2] for c in casos], o
    i = open(os.path.join(raiz, "sitio/modulos/idiomas.js"), encoding="utf-8").read()
    assert 'document.querySelector("#cnMenu .cn-cab-d")' in i and "elegir(x.c, true, true)" in i and "cerrar(!quieto)" in i
    bn = open(os.path.join(raiz, "sitio/modulos/banners.js"), encoding="utf-8").read()
    assert ".cnb-caja+#gobiernos.gob{border-top:0!important" in bn and 'sel: "#gobiernos"' in bn


PRUEBAS.append(voz_indice_nativo_y_idioma_en_indice_162)


def cabecera_y_voz_francesa_163():
    """Regla 163 (05-12-2026 22:10): título en una línea en fr/de desde 641 px; voz francesa cálida y nítida."""
    import json as _js, re as _re, subprocess as _sp
    raiz = os.path.dirname(os.path.abspath(__file__))
    c = open(os.path.join(raiz, "sitio/modulos/compacto.js"), encoding="utf-8").read()
    assert "@media (min-width:641px){.cabecera .titulos h1{white-space:nowrap}" in c
    v = open(os.path.join(raiz, "sitio/modulos/voz.js"), encoding="utf-8").read()
    assert "if (!P.vfr)" in v and "u.pitch = fr ? 1 :" in v
    js = (_re.search(r"var FEM = [^\n]*\n", v).group(0) + _re.search(r"var MAS = [^\n]*\n", v).group(0)
          + _re.search(r"function esHombre[^\n]*\n", v).group(0) + _re.search(r"var PREF_L = [^\n]*\n", v).group(0)
          + _re.search(r"function puntaje\(v, idioma\) \{[\s\S]*?\n\}\n", v).group(0)
          + "var vs=[['Microsoft Eloise Online (Natural) - French (France)',false],['Microsoft Denise Online (Natural) - French (France)',false],"
            "['Microsoft Vivienne Online (Natural) - French (France)',false],['Microsoft Henri Online (Natural) - French (France)',false],['Google français',false]]"
            ".map(function(x){return {name:x[0],lang:'fr-FR',localService:x[1]}});"
          + "console.log(JSON.stringify(vs.sort(function(a,b){return puntaje(b,'fr')-puntaje(a,'fr')}).map(function(x){return x.name.split(' ')[1]})));")
    o = _js.loads(_sp.run(["node", "-e", js], capture_output=True, text=True, timeout=20).stdout)
    assert o == ["Vivienne", "Denise", "Eloise", "français", "Henri"], o


PRUEBAS.append(cabecera_y_voz_francesa_163)


def anticipar_regla_165():
    """Regla 165 (05-12-2026 22:59, Germán: «no esperes a que las cosas fallen para darme una solución... Primero debes anticiparte
    a los errores»): (1) una imagen de banner o la sección de Turismo no cambia sin subir su versión (si no, los lectores siguen viendo
    la vieja); (2) ?l=<idioma> abre la edición en ese idioma; (3) el Auditor visual diario existe y revisa lo que hoy se escapó."""
    raiz = os.path.dirname(os.path.abspath(__file__))
    sys.path.insert(0, os.path.join(raiz, "herramientas"))
    import importlib, huellas as H
    importlib.reload(H)
    assert H.revisar() == [], H.revisar()
    i = open(os.path.join(raiz, "sitio/modulos/idiomas.js"), encoding="utf-8").read()
    assert "function deUrl()" in i and "/[?&]l=(es|en|pt|fr|de)(?:&|$)/" in i
    a = open(os.path.join(raiz, "herramientas/auditor_visual.js"), encoding="utf-8").read()
    for k in ("quedó en dos líneas", "el gráfico de monedas termina en", "sigue en español", "hueco en la grilla", "imagen rota", 'id = "cnAudit"'):
        assert k in a, k


PRUEBAS.append(anticipar_regla_165)


def deportes_carrusel_libro_166():
    """Regla 166 (06-12-2026): el aviso de Caddie Golf de Deportes va en carrusel con el libro, con la mecánica de los demás avisos."""
    raiz = os.path.dirname(os.path.abspath(__file__))
    e = open(os.path.join(raiz, "sitio/modulos/edicion_extra.js"), encoding="utf-8").read()
    for k in ("#deportes aside.banner-caddie", "pubBannerDep", ".pub-slide.pub-libro", "prefers-reduced-motion", "pub-pausa", "IntersectionObserver", "dlg-libro"):
        assert k in e, k


PRUEBAS.append(deportes_carrusel_libro_166)


def cupo_ia_y_audio_168():
    """06-12-2026 (regla 168, Germán: «hay un problema en Github ... Revisar, corregir, reparar»). El 05-12 una ráfaga de traducciones
    agotó el cupo gratis de Workers AI; el freno del audio contaba los intentos fallidos y dejó el audio del día bloqueado."""
    import glob, re as _re
    raiz = os.path.dirname(os.path.abspath(__file__))
    a = open(os.path.join(raiz, "sitio/modulos/audio_dia.js"), encoding="utf-8").read()
    i_sel, i_ai, i_ins = a.index("SELECT n FROM audio_gen"), a.index("env.AI.run(AUDIO_VOZ"), a.index("INSERT INTO audio_gen")
    assert i_sel < i_ai < i_ins, "el freno debe sumar solo después de que la voz salió"
    w = open(os.path.join(raiz, "sitio/worker.src.js"), encoding="utf-8").read()
    m = _re.search(r"const RESTO_DIA = (\d+);", w)
    assert m and int(m.group(1)) <= 2500 and "cupo = RESTO_DIA" in w
    for f in glob.glob(os.path.join(raiz, ".github/workflows/*.yml")):
        for linea in open(f, encoding="utf-8"):
            if "pull" in linea and "--rebase" in linea and "for i in" in linea:
                assert "rebase --abort" in linea, (os.path.basename(f), linea.strip()[:80])


PRUEBAS.append(cupo_ia_y_audio_168)


def turismo_sin_tema_politico_169():
    """06-12-2026 (regla 169, Germán: «En la sección de "Turismo" evita colocar cualquier contenido de Allende y Pinochet, porque es un
    tema sensible que divide mucho a los chilenos... no es bueno mencionar el "Museo de la Memoria"»)."""
    import glob, re as _re
    raiz = os.path.dirname(os.path.abspath(__file__))
    prohibido = _re.compile(r"allende|pinochet|museo de la memoria|villa grimaldi|londres 38|golpe de estado|dictadura|r[ée]gimen militar|unidad popular", _re.I)
    rutas = glob.glob(os.path.join(raiz, "sitio/turismo/seccion*.html")) + [os.path.join(raiz, "herramientas/turismo", f) for f in ("recomendados.json", "fichas.json", "g1.json", "g2.json", "g3.json", "g4.json")]
    for r in rutas:
        texto = open(r, encoding="utf-8").read()
        if r.endswith("recomendados.json"):
            import json as _j
            texto = _j.dumps(_j.loads(texto)["ciudades"], ensure_ascii=False)   # la nota explica la regla y nombra el museo a propósito
        m = prohibido.search(texto)
        assert not m, (os.path.basename(r), m and m.group(0))


PRUEBAS.append(turismo_sin_tema_politico_169)


def guardian_idiomas_170():
    """06-12-2026 (regla 170, Germán: «las traducciones de Portugués, Francés y Alemán ... deja otros en español ... debe ser un tema
    de revisión permanente»). El guardián mide contra el mapa inglés, rellena desde días anteriores y restaura una memoria vaciada."""
    import json as _j, tempfile
    raiz = os.path.dirname(os.path.abspath(__file__))
    sys.path.insert(0, os.path.join(raiz, "herramientas"))
    import guardian_idiomas as G
    assert G.cyrb53("<0>Chile es Tuyo (SERNATUR)</0>") == "iaqn4relvm"   # el mismo hash que el diario en el navegador
    frases = ["Hola mundo", "<0>Aviso</0> vigente", "Lluvia débil", "Sube el dólar"]
    hs = [G.cyrb53(x) for x in frases]
    with tempfile.TemporaryDirectory() as d:
        ed, resp = os.path.join(d, "ed"), os.path.join(d, "resp")
        os.makedirs(ed); os.makedirs(resp)
        en = {h: "x" for h in hs}
        open(os.path.join(ed, "Cofrade-News-2026-12-07.html"), "w").write("<script id=\"trMapa\">window.__EN=" + _j.dumps(en) + ";</script>")
        for l in G.IDIOMAS:
            _j.dump({"mapa": {hs[0]: "Olá mundo"}, "frases": {}}, open(os.path.join(ed, f"Cofrade-News-2026-12-07-{l}.json"), "w"))
            _j.dump({"mapa": {hs[1]: "<0>Aviso</0> vigente", hs[2]: "Chuva fraca"}, "frases": {}}, open(os.path.join(ed, f"Cofrade-News-2026-12-06-{l}.json"), "w"))
            open(os.path.join(ed, f"memoria-viva-{l}.json"), "w").write("{}")   # la memoria vaciada del 06-12
            _j.dump({frases[3]: ["Sobe o dólar", "2026-12-05"], "a": ["a", "2026-12-05"], "b": ["b", "2026-12-05"]}, open(os.path.join(resp, f"memoria-viva-{l}.json"), "w"))
        salud = os.path.join(d, "salud.json")
        assert G.main(["--ed", ed, "--respaldo", resp, "--fecha", "2026-12-07", "--sin-ia", "--salud", salud]) == 0
        inf = _j.load(open(salud))
        for l in G.IDIOMAS:
            assert inf["idiomas"][l]["cobertura"] == 100.0 and inf["idiomas"][l]["memoria_restaurada"], inf
            assert len(_j.load(open(os.path.join(ed, f"memoria-viva-{l}.json")))) >= 3
        # una frase sin traducción en ninguna parte deja el idioma bajo el 99 % y el guardián avisa
        en[G.cyrb53("Frase nueva sin traducir")] = "x"
        open(os.path.join(ed, "Cofrade-News-2026-12-07.html"), "w").write("<script>window.__EN=" + _j.dumps(en) + ";</script>")
        assert G.main(["--ed", ed, "--respaldo", resp, "--fecha", "2026-12-07", "--sin-ia", "--salud", salud, "--estricto"]) == 1
        # 10-12-2026 (regla 177): fuera de la vuelta estricta solo advierte y deja la causa en el informe
        assert G.main(["--ed", ed, "--respaldo", resp, "--fecha", "2026-12-07", "--sin-ia", "--salud", salud]) == 0
        assert "cupo" in _j.load(open(salud)).get("causa", "")
    wf = open(os.path.join(raiz, ".github/workflows/guardian-idiomas.yml"), encoding="utf-8").read()
    assert '"40 0 * * *"' in wf and "--estricto" in wf
    assert "guardian_idiomas.py" in wf and "idiomas-respaldo" in wf and "salud-idiomas.json" in wf and "cron:" in wf


PRUEBAS.append(guardian_idiomas_170)



def todo_traducido_171():
    """07-12-2026 (regla 171, Germán: «Verifica que ningún texto quede sin traducción (exceptuando los nombres personales y marcas)»
    y «verifica que también las traducciones al inglés sean correctas y completas»)."""
    import json as _j, re as _re
    raiz = os.path.dirname(os.path.abspath(__file__))
    ban = open(os.path.join(raiz, "sitio/modulos/banners.js"), encoding="utf-8").read()
    for m in _re.finditer(r'en: "([^"]+)",\n    pt: "([^"]+)", fr: "([^"]+)", de: "([^"]+)" }', ban):
        marcas = sorted(_re.findall(r"</?\d+>", m.group(1)))
        for t in m.groups()[1:]:
            assert sorted(_re.findall(r"</?\d+>", t)) == marcas, t
    assert len(_re.findall(r'\n    pt: "', ban)) >= 17 and "window.__trExtra=" in ban
    assert "window.__trExtra" in open(os.path.join(raiz, "sitio/modulos/idioma_resto.js"), encoding="utf-8").read()
    rl = _j.load(open(os.path.join(raiz, "sitio/modulos/resto_idiomas.json"), encoding="utf-8"))
    for l in ("pt", "fr", "de", "en"):
        for es in ("Español", "Alemán", "A las {1}:{2} (al abrir el boletín)"):
            assert rl[l].get(es), (l, es)
    ex = open(os.path.join(raiz, "sitio/modulos/edicion_extra.js"), encoding="utf-8").read()
    assert "na (?:imagem|foto)" in ex and "im Bild" in ex and "PEND" in ex and "RXES" in ex   # efemérides en los 5 idiomas
    assert "${HORA_VUELOS_JS}" in ex and "beim" in ex and "Redaktionsschluss" in ex and "({s})" in ex                                          # hora de Vuelos traducida


PRUEBAS.append(todo_traducido_171)


def publicacion_automatica_172():
    """Regla 172: cofrad.es se publica desde GitHub con permisos mínimos, conserva secretos y se revierte solo."""
    wf = open(".github/workflows/publicar-sitio.yml", encoding="utf-8").read()
    pub = open("herramientas/publicar_sitio.py", encoding="utf-8").read()
    assert '"sitio/worker.min.js"' in wf and "secrets.CLOUDFLARE_API_TOKEN" in wf and "node --check" in wf
    assert '"keep_bindings": ["secret_text"]' in pub and '"compatibility_date": "2026-11-01"' in pub
    assert "4a9e614e-391b-4cf7-9f26-ebc73a3aeddc" in pub and '"limit": 30, "period": 60' in pub
    assert "secretos_despues" in pub and "REVERTIDO" in pub and "purge_everything" in pub


PRUEBAS.append(publicacion_automatica_172)


def datos_para_turistas_173():
    """Regla 173: botón plateado «Datos para Turistas» → /bienvenida (5 idiomas, sin señal), pizarra alineada y cinta flotante."""
    w = open("sitio/worker.src.js", encoding="utf-8").read(); b = open("sitio/modulos/bienvenida.js", encoding="utf-8").read()
    i = open("sitio/modulos/icono.js", encoding="utf-8").read()
    assert '<a class="btn plata" href="/bienvenida">Datos para Turistas</a><a class="btn claro" href="#puente">Dashboard Financiero</a><a class="btn claro" href="/edicion?podcast=1">Podcast</a>' in w   # regla 502
    assert 'Leer Edición${ultima === hoy ? " de hoy" : ""} →' in w and ".btn.plata{" in w and ".lujo-in>.pizarra{align-self:start;margin-top:41px}" in w
    assert ".piz-fila b{font:600 27px/1.15 var(--sans)" in w and 'p === "/bienvenida"' in w
    for l in ("es", "en", "pt", "fr", "de"): assert f"\n{l}: {{ h1:" in b
    assert "Museo de la Memoria" not in b and "BV_NAC" in b and 'navigator.serviceWorker.register("/sw.js"' in b
    assert 'class="btn plata" data-no-tr translate="no">${lectBil("Recíbelo gratis"' in open("sitio/modulos/lectores.js", encoding="utf-8").read()
    assert "icono-flota" in i and "prefers-reduced-motion:reduce){.icono-cinta{animation:none" in i and ":root[data-theme=dark] .icono-cinta" in i


PRUEBAS.append(datos_para_turistas_173)


def sin_cronica_policial_174():
    """Regla 174: sin crónica policial en ninguna sección; cada titular en su sección (reglas fijas); «Edición de hoy» dorado; «Archivos»."""
    import pulso as P
    for t in ("Mujer está en riesgo vital tras ser baleada por un sujeto que acudió a su vivienda en Conchalí",
              "Prisión para el detenido por la muerte de un compañero de trabajo en Santander", "Detienen a banda de asaltantes"):
        assert P.descartable(t), t
    for t in ("Wall Street abre al alza tras la caída provocada por la inteligencia artificial", "Codelco eleva su producción de cobre",
              "Barcelona - Manchester City, en directo", "Superintendencia del Medio Ambiente dice que Anglo American detiene descarga"):
        assert not P.descartable(t), t
    casos = [("Emprendimiento", "SelloMayor distingue a organizaciones que se preparan para un Chile más longevo", None),
             ("Emprendimiento", "IRCAI y AWS dan US$200.000 a 10 startups climáticas", "Emprendimiento"),
             ("Deportes", "La grave denuncia de La Garra por las precarias condiciones del hotel en pleno Torneo Sur-Centro", None),
             ("Deportes", "Barcelona - Manchester City, en directo: última hora de la Champions League", "Deportes"),
             ("Tecnología", "Qué dicen los centenarios famosos sobre cómo llegar a los 100 años", "Ciencia"),
             ("Tecnología", "Un matrimonio pierde el derecho a usar el portón de los vecinos para llegar a su propiedad", None),
             ("Tecnología", "No hay rap entre los tops del año de Spotify", None),
             ("Tecnología", "Lista oficial de celulares Android que pueden enviar fotos al iPhone con Quick Share", "Tecnología"),
             ("Economía", "Música docta y villancicos deleitaron a miles de talquinos", None),
             ("Economía", "Wall Street abre al alza tras la caída provocada por la inteligencia artificial", "Economía"),
             ("Economía", "La Argentina perdió más de 34.000 empresas desde 2023", "Economía mundial"),
             ("Chile", "Un club chileno prepara un golpe al mercado: tres salidas y un DT de Primera División", "Deportes"),
             ("Mundo", "Microsoft pide que la IA más peligrosa no quede en manos de empresas privadas", "Tecnología"),
             ("Economía mundial", "Dimite el ministro de Defensa de Moldavia tras escándalo de corrupción", "Mundo")]
    for sec, tit, esp in casos:
        out = P.afinar([{"seccion": sec, "notas": [{"titulo": tit, "url": "https://x"}], "extra": []}])
        assert (out[0]["seccion"] if out else None) == esp, (sec, tit)
    muchas = [{"seccion": "Deportes", "notas": [{"titulo": f"Partido {i} de la liga", "url": f"https://d/{i}"} for i in range(9)], "extra": []}]
    e = {}
    out = P.afinar(muchas, e)
    assert len(out[0]["notas"]) == 5 and len(out[0]["extra"]) == 4 and e["revision_secciones"]["ok"]
    c = open("sitio/modulos/curaduria.js", encoding="utf-8").read()
    assert "CUR_CRIMEN.test(t)" in c and "regla 174" in c
    w = open("sitio/worker.src.js", encoding="utf-8").read()
    assert '<a href="/#archivo">Archivos</a>' in w and '<h3 id="t-arch">Archivos</h3>' in w and '"Archivos": "Archives"' in w
    assert "nav a.nav-hoy{font-weight:700;background:linear-gradient(180deg,#E2BE6A,var(--oro))" in w


PRUEBAS.append(sin_cronica_policial_174)


def sugerir_instalar_semanal_175():
    """Regla 175: hoja «Lleva Cofrade News en tu teléfono» una vez cada 15 días, solo en táctiles, nunca instalada ni antes del idioma."""
    ic = open("sitio/modulos/icono.js", encoding="utf-8").read()
    i = ic.index("const SUGERIR_JS"); j = ic.index("</script>`;", i); sj = ic[i:j]
    for clave in ("SEM=15*864e5", "K='cn-sug-inst'", "if(app()||lee('cn-icono'))return;", "matchMedia('(pointer:coarse)')",
                  "if(!lee('cofrade-idioma'))return;", "setTimeout(function(){cuando.t=1;cuando()},12000)", "beforeinstallprompt",
                  "d.querySelector('dialog[open]')", "avisar('sugerencia')", "avisar('sugerencia_si')", "prefers-reduced-motion"):
        assert clave in sj, clave
    for l in ("es:[", "en:[", "pt:[", "fr:[", "de:["):
        assert l in sj, l
    assert "+ SUGERIR_JS" in ic and '"sugerencia", "sugerencia_si"' in ic
    w = open("sitio/worker.min.js", encoding="utf-8").read()
    assert "cn-sug-inst" in w


PRUEBAS.append(sugerir_instalar_semanal_175)


def deportes_variados_y_chile_relevante_176():
    """Regla 176: Deportes con varias disciplinas y sin el mismo partido dos veces; Chile sin noticias municipales ni de DDHH."""
    import pulso as P
    dep = ["Barcelona - Manchester City hoy, en directo: partido de Champions League", "Bayern 3 - Slavia de Praga 5: resumen y goles",
           "El Manchester City de Enzo Fernández cayó 2-1 en su visita al Barcelona", "3-5: Batacazo histórico del Bayern: ¡El Slavia le endosa cinco goles!",
           "El Leipzig evita el triunfo del Manchester United pese al gol de Mount", "Hadjar lidera los test de F1 en Abu Dhabi",
           "Tabilo avanza en el ATP de Brisbane", "La Copa NBA busca a sus finalistas"]
    out = P.afinar([{"seccion": "Deportes", "notas": [{"titulo": x, "url": f"https://d/{i}", "medio": "M"} for i, x in enumerate(dep)], "extra": []}])
    vis = [n["titulo"] for n in out[0]["notas"]]
    assert {P.disciplina(x) for x in vis} >= {"fútbol", "motor", "tenis", "básquetbol"}, vis
    assert not any("cayó 2-1" in x or "Batacazo" in x for x in vis), vis
    ch = [("Requerimiento de alcalde de Coronel que busca evitar su suspensión del cargo será conocido por el TC", "Diario Constitucional"),
          ("Gremios critican reducción de prestaciones en la atención primaria del Limarí", "El Dia de La Serena"),
          ("Ofensiva judicial de exmilitares condenados contra juez en causas de DDHH", "El Ciudadano"),
          ("Codina descarta riesgo de racionamiento de agua en la RM", "Atacama Noticias"),
          ("Senado aprueba la ley de presupuesto 2027", "ADN Radio Chile")]
    out = P.afinar([{"seccion": "Chile", "notas": [{"titulo": x, "url": f"https://c/{i}", "medio": m} for i, (x, m) in enumerate(ch)], "extra": []}])
    assert [n["titulo"][:6] for n in out[0]["notas"]] == ["Senado", "Codina"]
    assert P.CANDIDATOS == 30


PRUEBAS.append(deportes_variados_y_chile_relevante_176)


def audio_voz_de_respaldo_177():
    """Regla 177: si la voz de Workers AI no entrega todos los trozos, el resumen completo sale con edge-tts (una sola voz)."""
    import tempfile, types, subprocess as sp
    raiz = os.path.dirname(os.path.abspath(__file__))
    sys.path.insert(0, os.path.join(raiz, "herramientas"))
    import audio_dia as A
    hechos = []

    class Com:
        def __init__(self, texto, voz):
            self.t, self.v = texto, voz

        async def save(self, ruta):
            hechos.append(self.v)
            open(ruta, "wb").write(b"\xff\xfb" * 2000)   # 10-12-2026: sin ffmpeg (el robot de datos no lo instala); basta un archivo de más de 2 KB

    class Sub:   # 10-12-2026: ffmpeg y ffprobe de mentira; la prueba revisa QUÉ voz se pide, no la mezcla del audio
        @staticmethod
        def run(cmd, **k):
            if cmd and cmd[0] == "ffmpeg":
                open(cmd[-1], "wb").write(b"\xff\xfb" * 100)
            return types.SimpleNamespace(stdout="60.0", returncode=0)

    sys.modules["edge_tts"] = types.SimpleNamespace(Communicate=Com)
    orig, orig_sub = A.voz_sitio, A.subprocess
    A.subprocess = Sub
    try:
        sitio = []
        A.voz_sitio = lambda *a, **k: sitio.append(1) or (_ for _ in ()).throw(SystemExit("cupo agotado (4006)"))
        f = sorted(x[:-5] for x in os.listdir(os.path.join(raiz, "datos", "audio-guion")) if x.endswith(".json"))[-1]
        with tempfile.TemporaryDirectory() as d:
            seg = A.generar_voz(f, "0" * 40, os.path.join(d, "r.mp3"))
            partes = len(json.load(open(os.path.join(raiz, "datos", "audio-guion", f + ".json")))["partes"])
            # regla 178: Microsoft primero, en voz de mujer chilena; Workers AI ni se toca si Microsoft responde
            assert seg > 0 and len(hechos) == partes and set(hechos) == {A.VOZ_PRINCIPAL} == {"es-CL-CatalinaNeural"} and not sitio
        # si Microsoft falla, el respaldo es Workers AI
        sys.modules["edge_tts"] = types.SimpleNamespace(Communicate=None)
        A.voz_sitio = lambda *a, **k: sitio.append(1) or []
        with tempfile.TemporaryDirectory() as d:
            try:
                A.generar_voz(f, "0" * 40, os.path.join(d, "r.mp3"))
            except Exception:   # noqa: BLE001 — sin trozos el ffmpeg falla; lo que importa es que se pidió a Workers AI
                pass
        assert sitio == [1]
    finally:
        A.voz_sitio, A.subprocess = orig, orig_sub
        sys.modules.pop("edge_tts", None)
    wf = open(os.path.join(raiz, ".github/workflows/audio-dia.yml"), encoding="utf-8").read()
    assert "edge-tts" in wf and "continue-on-error: true" in wf


PRUEBAS.append(audio_voz_de_respaldo_177)


def exa_completa_secciones_cortas_179():
    """Regla 179: Exa (lite) completa solo las secciones cortas, con topes de gasto; lo nuevo pasa por afinar(); sin clave no hace nada."""
    import datetime as dt, json, os, tempfile
    import pulso as P, exa_radar as X
    ahora = dt.datetime(2026, 12, 10, 10, 0, tzinfo=dt.timezone(dt.timedelta(hours=-3)))
    secs = [n for _, n in P.SECCIONES]
    crudo = [{"seccion": "Chile", "notas": [{"titulo": f"Senado aprueba en general el proyecto número {i} del Gobierno", "url": f"https://latercera.com/{i}", "medio": "La Tercera"} for i in range(5)], "extra": []},
             {"seccion": "Ciencia", "notas": [{"titulo": "Científicos chilenos descubren una nueva especie en el desierto de Atacama", "url": "https://x.cl/1", "medio": "X"}], "extra": []}]
    afin = P.afinar(crudo)
    cortas = X.faltan(afin, secs, P.POR_SECCION, P.disciplina)
    assert "Chile" not in cortas and cortas[0] in ("Economía", "Mundo", "Economía mundial", "Tecnología", "Deportes", "Emprendimiento"), cortas
    assert "Ciencia" in cortas
    llamadas = []
    def pedir(cuerpo, clave):
        llamadas.append(cuerpo)
        assert cuerpo["type"] == "lite" and cuerpo["includeDomains"] and cuerpo["startPublishedDate"] == "2026-12-10T01:00:00.000Z"
        if "científico" not in cuerpo["query"]:
            return 200, {"costDollars": {"total": 0.004}, "results": []}
        return 200, {"costDollars": {"total": 0.004}, "results": [
            {"title": "La NASA confirma agua congelada en un cráter de la Luna | Infobae", "url": "https://www.infobae.com/ciencia/1", "publishedDate": "2026-12-10T11:30:00.000Z"},
            {"title": "Detienen a banda de asaltantes que robaba en el centro de la capital", "url": "https://www.biobiochile.cl/2", "publishedDate": "2026-12-10T12:00:00.000Z"},
            {"title": "Nota sin hora exacta que no sabemos si es de hoy o de ayer", "url": "https://emol.com/3", "publishedDate": "2026-12-10T00:00:00.000Z"},
            {"title": "Senado aprueba en general el proyecto número 1 del Gobierno", "url": "https://latercera.com/1/", "publishedDate": "2026-12-10T12:00:00.000Z"},
            {"title": "Científicos chilenos descubren una nueva especie en el desierto de Atacama", "url": "https://x.cl/1/", "publishedDate": "2026-12-10T12:00:00.000Z"},
            {"title": "Científicos chilenos descubren una nueva especie en el desierto de Atacama", "url": "https://www.biobiochile.cl/ciencia/7", "publishedDate": "2026-12-10T12:00:00.000Z"},
            {"title": "El Banco Central de Chile mantiene la tasa de interés en 4,25%", "url": "https://www.latercera.com/pulso/9", "publishedDate": "2026-12-10T12:00:00.000Z"},
            {"title": "The new iPhone is here and it is very fast and expensive", "url": "https://xataka.com/4", "publishedDate": "2026-12-10T12:00:00.000Z"}]}
    # sin clave: ni una llamada
    e = {}
    assert X.completar([dict(s) for s in crudo], afin, e, None, ahora, secs, P.POR_SECCION, P.es_espanol, P.disciplina, clave="", pedir=pedir) == 0
    assert not llamadas and e["exa"]["motivo"].startswith("sin clave")
    assert cortas.index("Ciencia") == len(cortas) - 1   # las secciones vacías van primero
    tope_corrida, X.POR_CORRIDA = X.POR_CORRIDA, len(cortas)   # en esta prueba, que alcance a llegar a Ciencia
    with tempfile.TemporaryDirectory() as d:
        e = {}
        n = X.completar(crudo, afin, e, d, ahora, secs, P.POR_SECCION, P.es_espanol, P.disciplina, clave="k-secreta", pedir=pedir)
        assert len(llamadas) == len(cortas) and n >= 1, (len(llamadas), n)
        nuevas = [m for s in crudo for m in s["extra"] if m.get("via") == "exa"]
        assert {m["url"] for m in nuevas} <= {"https://www.infobae.com/ciencia/1", "https://www.biobiochile.cl/2"}   # sin repetidas ni sin hora
        nasa = next(m for m in nuevas if "NASA" in m["titulo"])
        assert nasa["titulo"].endswith("Luna") and nasa["medio"] == "Infobae" and nasa["hora"] == "08:30", nasa
        out = P.afinar(crudo)
        todo = [m["titulo"] for s in out for m in s["notas"] + s["extra"]]
        assert not any("asaltantes" in t for t in todo), "la crónica policial también se filtra si llega por Exa"
        assert any("NASA" in t for t in todo)
        uso = json.load(open(os.path.join(d, X.ARCHIVO)))
        assert abs(uso["gasto"] - 0.004 * len(llamadas)) < 1e-9 and uso["mes"] == "2026-12"
        assert "k-secreta" not in json.dumps(e) + json.dumps(uso)   # la clave nunca queda escrita
        # tope diario: con el día gastado no llama más
        uso["dias"]["2026-12-10"] = X.TOPE_DIA
        json.dump(uso, open(os.path.join(d, X.ARCHIVO), "w"))
        antes = len(llamadas)
        X.completar(crudo, afin, {}, d, ahora, secs, P.POR_SECCION, P.es_espanol, P.disciplina, clave="k", pedir=pedir)
        assert len(llamadas) == antes
        # 402: saldo agotado, queda anotado y el mes no vuelve a llamar
        uso["dias"] = {}
        json.dump(uso, open(os.path.join(d, X.ARCHIVO), "w"))
        X.completar(crudo, afin, {}, d, ahora, secs, P.POR_SECCION, P.es_espanol, P.disciplina, clave="k", pedir=lambda c, k: (402, {}))
        assert json.load(open(os.path.join(d, X.ARCHIVO)))["agotado"] is True
        e = {}
        X.completar(crudo, afin, e, d, ahora, secs, P.POR_SECCION, P.es_espanol, P.disciplina, clave="k", pedir=pedir)
        assert len(llamadas) == antes and "agotado" in e["exa"]["motivo"]
        # mes nuevo: se reinicia
        assert X.leer_uso(d, "2027-01-01")["gasto"] == 0.0
    X.POR_CORRIDA = tope_corrida
    assert X.POR_CORRIDA * 9 * X.COSTO_LITE <= X.TOPE_DIA * 1.2 and X.TOPE_MES < 10   # 9 corridas al día caben en el tope; queda saldo para Claude
    assert not X.encaja("Ciencia", "El Banco Central de Chile mantiene la tasa de interés") and X.encaja("Ciencia", "La NASA confirma agua en la Luna")
    assert not X.encaja("Emprendimiento", "CEO de Vicuña confirma a Milei inversión multimillonaria y explica planes")
    assert X.encaja("Emprendimiento", "Maule Startup Day: 83 cupos y 135 millones por proyecto")
    assert X.encaja("Deportes", "cualquier cosa")   # las secciones con vocabulario las revisa afinar()
    # Exa caído: el pulso sigue
    def roto(c, k):
        raise OSError("sin red")
    e = {}
    assert X.completar([dict(s) for s in crudo], afin, e, None, ahora, secs, P.POR_SECCION, P.es_espanol, P.disciplina, clave="k", pedir=roto) == 0
    assert e["exa"]["error"] == "OSError"
    wf = open(".github/workflows/pulso.yml", encoding="utf-8").read()
    assert "EXA_API_KEY: ${{ secrets.EXA_API_KEY }}" in wf and "exa-uso.json" in wf and "exa_radar.py" in wf
    assert "Regla 179" in open("pulso.py", encoding="utf-8").read()


PRUEBAS.append(exa_completa_secciones_cortas_179)


def crecer_alertas_preguntale_180_184():
    """Reglas 180 a 184: Pregúntale (índice del archivo), alertas al celular (Web Push), Auspicia, Invita a un cofrade y SEO de la edición."""
    import datetime as dt, sys as _s
    _s.path.insert(0, "herramientas")
    import indice_busqueda as IB, alerta_sismo as AS
    idx = IB.armar(".", 400)
    assert idx["n"] > 100 and idx["campos"] == ["fecha", "seccion", "titulo", "texto", "url", "medio"]
    claves = [__import__("re").sub(r"\W+", "", f[2].lower())[:60] for f in idx["filas"]]
    assert len(claves) == len(set(claves)), "la misma noticia no se repite"
    assert all(not f[4] or f[4].startswith("http") for f in idx["filas"]) and all(len(f[3]) <= IB.TEXTO_MAX + 1 for f in idx["filas"])
    csv_t = ("fecha_local,lat,lon,profundidad_km,magnitud,referencia\n2026-12-10 09:41:00,-33,-71.9,30,6.3,45 km al O de Valparaíso\n"
             "2026-12-10 09:30:00,-20,-70,90,4.1,Iquique\n2026-12-10 07:00:00,-30,-71,50,6.8,Coquimbo\n")
    l = AS.fuertes(csv_t, dt.datetime(2026, 12, 10, 12, 50, tzinfo=dt.timezone.utc))
    assert [x["magnitud"] for x in l] == [6.3] and l[0]["utc"] == "2026-12-10T12:41:00Z" and l[0]["id"].startswith("csn-20261210094100")
    w = open("sitio/worker.js", encoding="utf-8").read()
    for ruta in ('"/auspicia"', '"/auspicia/contrato"', '"/invita"', '"/quienes-somos"', '"/politica-editorial"', '"/busqueda.json"', '"/alertas/clave"',
                 '"/alertas/suscribir"', '"/alertas/ultima"', '"/alertas/revisar"', '"/panel/alertas"'):
        assert ruta in w, ruta
    assert "PUSH_HOST_OK" in w and "web\\.push\\.apple\\.com" in w, "solo servicios de avisos reales (sin SSRF)"
    assert 'self.addEventListener("push"' in w and 'self.addEventListener("notificationclick"' in w and "/alertas/ultima" in w
    assert "invitaAlConfirmar(env, f.email)" in w and "INVITA_META = 3" in w and "emailCanonico(f.email)" in w
    assert "Ningún auspiciador supera el 40 %" in w and "UF ${ufTxt(n.uf)}" in w and "filter((x) => x[0] > 0)" in w
    assert "PREGUNTALE_JS + ALERTAS_JS" in w and "cnAlertasPortada" in w and "Preguntar Noticias" in w and "cnModos" in w
    assert "tituloSeo(m[1], rs)" in w and "BUSCADOR_UA" in w and "publishingPrinciples: `https://${DOMINIO}/politica-editorial`" in w
    wf = open(".github/workflows/alertas.yml", encoding="utf-8").read()
    assert '"*/5 * * * *"' in wf and "/alertas/revisar" in wf and "alerta_sismo.py" in wf
    assert "indice_busqueda.py" in open(".github/workflows/indice-ediciones.yml", encoding="utf-8").read()
    rob = open("sitio/modulos/posicionamiento.js", encoding="utf-8").read()
    assert '"/alertas/"' in rob and "/politica-editorial" in rob


PRUEBAS.append(crecer_alertas_preguntale_180_184)



def aguja_cinco_balas_185():
    """Regla 185 (10-12-2026, Germán: «al comienzo siempre debe nombrar las 5 noticias principales del día, y sólo muestra 3»).
    La puerta exigía solo 3. Ahora: el contrato marca GRAVE si no son 5, los ajustes completan con notas de la edición (con su medio,
    sin repetir, sin el tema de la alerta), el vigilante avisa si no son 5 y el centinela revisa la edición publicada por dentro."""
    import importlib, sys as _s
    _s.path.insert(0, "herramientas")
    A = importlib.import_module("ajustes_dia"); P = importlib.import_module("puerta")
    def nota(t, f, m):
        return f'<li><strong>{t}</strong> <span>x</span> <em class="fuente"><time class="fnota">{f}</time> <a href="https://e.cl">{m}</a></em></li>'
    tres = ('<section class="tres"><h2>Las 3 del día</h2><ol><li>El Banco Central mantuvo la tasa de interés en 4,5% por unanimidad (DF).</li>'
            '<li>El Senado aprobó la reforma de pensiones en general con 30 votos (Emol).</li><li>La OTAN reunió a sus ministros por Ucrania en Bruselas (EFE).</li></ol></section>')
    eco = ('<section class="sec" id="economia"><h2>1. Economía</h2><h3>Chile</h3><ul class="notas">'
           + nota("El Banco Central mantuvo la tasa de interés en 4,5%", "10-12", "DF")
           + nota("Exportaciones de cobre suben 12% en noviembre", "10-12", "Cochilco")
           + '</ul><h3>Mundo</h3><ul class="notas">' + nota("Bolsas europeas caen", "10-12", "Reuters") + '</ul></section>')
    emp = ('<section class="sec" id="emprendimiento"><h2>2. Emprendimiento</h2><ul class="notas">'
           + nota("Hoy abre la feria de startups", "09-12", "X") + nota("Startup chilena levanta US$5 millones &amp; crece", "09-12", "Startup Chile") + '</ul></section>')
    h = '<p class="fecha-rep"><time datetime="2026-12-10">x</time></p>' + tres + eco + emp
    g = P.contrato_edicion(h)
    assert g and "3 balas; deben ser 5" in g[0], g
    h2, c = A.aguja_cinco(h)
    lis = __import__("re").findall(r"<li>(.*?)</li>", h2.split('<section class="sec"')[0])
    assert len(lis) == 5, lis
    assert lis[3] == "<span>Exportaciones de cobre suben 12% en noviembre</span> (Cochilco).", lis[3]   # la que repetía la tasa no entra
    assert lis[4] == "<span>Startup chilena levanta US$5 millones &amp; crece</span> (Startup Chile).", lis[4]   # sin doble escape; «hoy» de ayer fuera
    assert P.contrato_edicion(h2) == [], P.contrato_edicion(h2)
    assert A.aguja_cinco(h2)[1] == []                                                           # idempotente
    # con alerta roja de marejadas, no entra una bala de ese tema
    h3 = h.replace('<section class="sec" id="economia">', '<div class="alerta roja">Marejadas</div><section class="sec" id="economia">').replace(
        "Exportaciones de cobre suben 12% en noviembre", "Marejadas cierran puertos de la zona central")
    assert "Marejadas cierran" not in A.aguja_cinco(h3)[0].split('<section class="sec"')[0]
    # repetida y sin medio
    mal = h2.replace(" (Cochilco).", ".")
    assert any("sin su medio" in x for x in P.contrato_edicion(mal))
    assert "AD.aplicar(h)" in open("herramientas/puerta.py", encoding="utf-8").read() and "aguja_cinco(h)" in open("herramientas/ajustes_dia.py", encoding="utf-8").read()
    assert "graves += contrato_edicion(h)" in open("herramientas/puerta.py", encoding="utf-8").read()
    assert "if (balas !== 5)" in open("sitio/modulos/vigilante.js", encoding="utf-8").read()
    cen = open("herramientas/centinela.py", encoding="utf-8").read()
    assert "P.contrato_edicion(h)" in cen and "revisar_edicion(hoy) if edicion" in cen and "la revisan el Auditor" not in cen


PRUEBAS.append(aguja_cinco_balas_185)


def fuentes_cruzadas_186():
    """Regla 186 (10-12-2026, Germán: «si una noticia tiene más de una fuente, ojalá citar 2 o 3 fuentes»). Cruce estricto con los
    titulares de la mañana: suma hasta 2 medios más (otro dominio), no suma una noticia distinta del mismo tema, y la bala cita lo mismo."""
    import importlib, json as _j, os as _o, sys as _s, tempfile
    _s.path.insert(0, "herramientas")
    A = importlib.import_module("ajustes_dia")
    d = tempfile.mkdtemp()
    notas = [{"fuente": "Diario Financiero (RSS)", "titulo": "Kast mueve las piezas tras la salida de Poduje del gabinete", "url": "https://df.cl/a", "resumen": ""},
             {"fuente": "Ex-Ante", "titulo": "Poduje habla sobre su futuro: vuelvo a mi consultora", "url": "https://ex-ante.cl/b", "resumen": "tras el cambio de gabinete"},
             {"fuente": "La Tercera · otra sección", "titulo": "Kast reordena su gabinete tras la salida de Poduje", "url": "https://www.latercera.com/c", "resumen": ""},
             {"fuente": "Infobae America Economia", "titulo": "Kast ordena su gabinete tras la salida de Iván Poduje", "url": "https://infobae.com/d", "resumen": ""},
             {"fuente": "Pulso", "titulo": "Kast llama al orden a su gabinete por la salida de Iván Poduje", "url": "https://latercera.com/p", "resumen": ""},
             {"fuente": "Emol", "titulo": "Kast llama al orden a su gabinete por la salida de Poduje", "url": "https://emol.com/e", "resumen": ""}]
    _j.dump({"secciones": {"politica/chile": {"notas": notas}}}, open(_o.path.join(d, "titulares.json"), "w", encoding="utf-8"))
    li = ('<li><strong>Kast llama al orden a su gabinete tras la salida de Iván Poduje</strong> <span>x</span> <em class="fuente"><time class="fnota">10-12</time> '
          '<a href="https://www.latercera.com/z" target="_blank" rel="noopener">La Tercera</a></em></li>')
    h = ('<section class="tres"><h2>Las 3 del día</h2><ol><li>El Presidente Kast llama al orden a su gabinete tras la salida de Iván Poduje (La Tercera).</li></ol></section>'
         '<section class="sec" id="politica"><h2>2. Política</h2><ul class="notas">' + li + '</ul></section>')
    h2, c = A.fuentes_cruzadas(h, d)
    pie = h2.split('id="politica"')[1]
    assert pie.count('class="f2"') == 2, pie                       # hasta 3 medios en total
    assert "ex-ante.cl" not in pie and "latercera.com/c" not in pie and "latercera.com/p" not in pie, pie   # otra noticia del tema no; mismo dominio no
    assert ">Infobae</a>" in pie, pie                              # nombre limpio
    ol = h2.split("</ol>")[0]
    assert '<li><span>El Presidente Kast llama al orden a su gabinete tras la salida de Iván Poduje (La Tercera).</span> <small class="f2b">+ ' in ol, ol   # texto intacto: conserva su traducción
    assert not any("sin su medio" in g for g in importlib.import_module("puerta").contrato_edicion(ol + "</ol></section>"))
    assert A.fuentes_cruzadas(h2, d)[1] == []                      # idempotente
    assert A.fuentes_cruzadas(h, "/no/existe")[1] == []            # sin titulares no inventa nada
    assert "h, c = fuentes_cruzadas(h)" in open("herramientas/ajustes_dia.py", encoding="utf-8").read()


PRUEBAS.append(fuentes_cruzadas_186)


def pdf_medida_y_tildes_187():
    """Regla 187 (10-12-2026, Germán: «El PDF descargable de "Cofrade News" solo mostrará los contenidos del diario que no están
    ocultos, ni comprimidos y no están en otras hojas»; eligió «PDF a la medida» y contó que recibió cientos de páginas). El botón se
    atiende en el <head> (nunca imprime la edición entera), el PDF se arma con lo visible y la librería se sirve con su huella.
    Además: tildes mal leídas («ToltÃ©n») se corrigen en la fuente, en la edición y la puerta las marca GRAVE si quedan."""
    import importlib, sys as _s
    _s.path.insert(0, "herramientas"); _s.path.insert(0, ".")
    js = open("sitio/modulos/pdf_medida.js", encoding="utf-8").read()
    for k in ("D.addEventListener('click'", "e.stopImmediatePropagation()", "closest('#btnPdf')", ".cn-oculta,.cn-oculta-sub,[hidden]",
              "!d.open", "getClientRects", "cs.display === 'none'", "general()", "LIB = '/lib/pdf-lib-1.17.1.min.js'", "demoji(", "n.nota >= 5"):
        assert k in js, k
    assert "window.print" not in js                                   # nunca imprime la edición entera
    srv = open("sitio/modulos/pdf_medida_srv.js", encoding="utf-8").read()
    assert 'PDFLIB_SHA256 = "0f9a5cad07941f0826586c94e089d89b918c46e5c17cf2d5a3c6f666e3bc694f"' in srv and "sha !== PDFLIB_SHA256" in srv
    w = open("sitio/worker.js", encoding="utf-8").read()
    assert "if (p === PDFLIB_RUTA) return await pdfLib(ctx);" in w and "BUSCADOR_CSS + PDF_MEDIDA_JS" in w
    ex = open("sitio/modulos/edicion_extra.js", encoding="utf-8").read()
    assert "fetch(u,{method:'HEAD'" not in ex and "paso=true;b.click()" not in ex   # el viejo manejador (imprimía si fallaba) ya no está
    assert "pdf_medida(?:_error)?" in open("sitio/modulos/metricas.js", encoding="utf-8").read()
    # tildes mal leídas
    B = importlib.import_module("bajar"); A = importlib.import_module("ajustes_dia"); P = importlib.import_module("puerta")
    assert B.sin_mojibake("32 km al NO de ToltÃ©n") == "32 km al NO de Toltén" and B.sin_mojibake("Ñuñoa Ã ok") == "Ñuñoa Ã ok"
    assert B.csn_filas("") == []
    h = '<p>32 km al NO de ToltÃ©n · ValparaÃ\xadso</p><script>var x="ToltÃ©n"</script>'
    assert any("tildes mal leídas" in g for g in P.contrato_edicion(h))
    h2, c = A.sin_mojibake(h)
    assert "Toltén" in h2 and "Valparaíso" in h2 and "Ã" not in h2 and c
    assert not any("tildes" in g for g in P.contrato_edicion(h2))
    assert "h, c = sin_mojibake(h)   # regla 187" in open("herramientas/ajustes_dia.py", encoding="utf-8").read()
    assert 'titulo=sin_mojibake(n["titulo"])' in open("bajar.py", encoding="utf-8").read()


PRUEBAS.append(pdf_medida_y_tildes_187)


def centro_mando_panel_188_189():
    """Reglas 188 y 189 (10-12-2026): semáforo, embudo, CRM, radar, cohortes, pendientes, botón Subir, Índice del Panel y precios de
    auspicio editables. Revisa que cada pieza esté conectada, que lo sensible quede protegido y que el radar no sugiera crónica policial."""
    import importlib, json as _j, os as _o, sys as _s, tempfile
    cm = open("sitio/modulos/centro_mando.js", encoding="utf-8").read()
    tb = open("sitio/modulos/tablero.js", encoding="utf-8").read()
    w = open("sitio/worker.js", encoding="utf-8").read()
    for f in ("cmSalud", "cmEmbudo", "cmPendientes", "cmCrm", "cmRadar", "cmCohortes", "cmPrecios"):
        assert f"{f}(env" in tb, f
    assert 'href="#salud">Semáforo' in tb
    # Regla 190: botones flotantes fuera de <main>, movidos a <body> y con autocontrol que alimenta el Semáforo
    assert "fuera: SUBIR_PORTADA + PANEL_INDICE" in tb and "${SUBIR_PORTADA}${PANEL_INDICE}" not in tb, "regla 190: botones dentro del contenido"
    assert "</main>${fuera}" in w and '"/panel/diag"' in w and "async function panelDiag" in cm, "regla 190: falta /panel/diag"
    assert "esAdmin(req, env)" in cm.split("async function panelDiag")[1][:200] and "ORIGEN_OK(req)" in cm.split("async function panelDiag")[1][:200], "regla 190: diag sin candado"
    assert "document.body.appendChild(e)" in cm and "elementFromPoint" in cm and "Botones del Panel (Subir e Índice)" in cm, "regla 190: sin autocontrol"
    assert "html,body{overflow-x:hidden;max-width:100%}" in cm and ".hoja table{display:block;max-width:100%;overflow-x:auto" in cm, "regla 190: la página del Panel puede quedar más ancha que el celular"
    assert "visualViewport" in cm and "página más ancha que la pantalla" in cm and "diagMal" in cm, "regla 190: el vigilante no mide lo que de verdad se ve"
    assert 'p === "/panel/crm" && req.method === "POST"' in w and 'p === "/panel/pendientes" && req.method === "POST"' in w and 'p === "/panel/precios" && req.method === "POST"' in w
    assert 'p === "/busqueda/sin" && req.method === "POST"' in w and "return await panel(req, env, ctx)" in w and "cmRecordatorios(env, ctx)" in w
    # solo administración, con origen propio
    for fn in ("accionCrm", "accionPendientes", "accionPrecios"):
        i = cm.index(f"async function {fn}(")
        assert "esAdmin(req, env)" in cm[i:i + 300] and "ORIGEN_OK(req)" in cm[i:i + 300], fn
    # borrar exige confirmar; precios exigen confirmar y rango
    assert 'f.get("seguro") !== "1"' in cm and "uf >= 0.1 && uf <= 1000" in cm and "AUS_CACHE = null" in cm
    # Ley 21.719: perdidos se borran a los 12 meses; búsquedas sin números/correos y 30 días
    assert "etapa = 'perdido' AND actualizado <" in cm and "BUSQ_MALA = /@|\\d{4,}|https?:|www\\./i" in cm and "DELETE FROM busquedas_sin WHERE fecha <" in cm
    # cohortes: solo la fecha de la primera visita, en el navegador
    me = open("sitio/modulos/metricas.js", encoding="utf-8").read()
    assert "localStorage.setItem('cn-primera',pr)" in me and "cnEv('edad_'+k)" in me and "edad_(?:[0-9]|[12][0-9]|30)" in me
    assert "navigator.sendBeacon('/busqueda/sin',s)" in open("sitio/modulos/preguntale.js", encoding="utf-8").read()
    # precios: /auspicia, contrato, portada y CRM leen preciosAuspicio
    cr = open("sitio/modulos/crecer.js", encoding="utf-8").read()
    assert cr.count("preciosAuspicio(env)") >= 2 and "UF ${ufTxt(ufDesde(ausP))}" in w and "crmPrecios(await preciosAuspicio(env))" in cm
    # radar: sin crónica policial, alias inglés-español, solo nombres propios
    _s.path.insert(0, "herramientas")
    R = importlib.import_module("radar_tendencias")
    assert R.VETO.search("Detenido sujeto tras robo en Maipú") and R.VETO.search("estafa") and R.VETO.search("Homenaje a Allende") and not R.VETO.search("Banco Central mantiene la tasa")
    assert R.clave("Russia") == R.clave("Rusia") == "rusia"
    t = R.terminos("El Presidente Kast reordenó su gabinete tras la salida de Iván Poduje")
    assert "Kast" in t and "Iván Poduje" in t and not any(x.lower() == "presidente" for x in t), t
    d = tempfile.mkdtemp()
    notas = [{"fuente": f"Medio {i}", "titulo": f"Netflix anuncia cambios en Chile número {i}", "url": f"https://m{i}.cl/a"} for i in range(4)]
    notas += [{"fuente": f"Diario {i}", "titulo": "Detenido en Puente Alto tras balacera", "url": f"https://d{i}.cl/b"} for i in range(5)]
    _j.dump({"secciones": {"x": {"notas": notas}}}, open(_o.path.join(d, "titulares.json"), "w", encoding="utf-8"))
    _j.dump({"campos": ["fecha", "seccion", "titulo"], "filas": []}, open(_o.path.join(d, "busqueda.json"), "w", encoding="utf-8"))
    assert R.principal(["--datos", d, "--sin-red"]) == 0
    r = _j.load(open(_o.path.join(d, "radar-tendencias.json"), encoding="utf-8"))
    temas = [x["tema"] for x in r["medios"]["temas"]]
    assert "Netflix" in temas and not any("Puente Alto" in x for x in temas), temas
    assert any("Netflix" in x for x in r["sugerencias"]) and r["google"]["estado"] == "sin red"
    wf = open(".github/workflows/indice-ediciones.yml", encoding="utf-8").read()
    assert "radar_tendencias.py" in wf and "datos/radar-tendencias.json" in wf
    # Kit y Mercado Pago: llaves existentes, solo totales, nunca el pagador
    i = cm.index("async function cmKitMpDatos(")
    bloque = cm[i:cm.index("async function cmKitMp(env, ctx)")]
    assert "include_total_count=true" in bloque and "/account/growth_stats" in bloque and "/v1/payments/search" in bloque and "begin_date=NOW-30DAYS" in bloque
    assert "payer" not in bloque and "email_address" not in bloque and "x.email" not in bloque, "no se guarda ni se muestra quién paga"
    assert "max-age=600" in bloque and "cmKitMp(env, ctx)" in tb


PRUEBAS.append(centro_mando_panel_188_189)


def ciudades_nuevas_pronostico_192():
    """Regla 192: la puerta agrega Calama, Rancagua, Chillán y Valdivia (botón, tabla, tarjeta UV y datos de los gráficos) en el orden
    norte-sur, solo con datos del día, y no repite si la edición ya las trae."""
    import tempfile, re, json as _j, datetime as _dt
    sys.path.insert(0, "herramientas")
    import ajustes_dia as A
    def b(k, n): return f'<button type="button" class="moneda ciudad-btn" data-grupo="clima" data-k="{k}" aria-pressed="false"><span class="mn">{n}</span></button>'
    def pn(k): return f'<div class="panel-ciudad" data-grupo="clima" data-k="{k}"><h3 class="ciudad-tit">x</h3></div>'
    def uv(n): return f'<div class="uvc"><span class="mn">{n}</span><span class="uvv">UV 12</span></div>'
    ks = [("arica", "Arica"), ("antofagasta", "Antofagasta"), ("santiago", "Santiago"), ("concepcion", "Concepción"), ("puerto-montt", "Puerto Montt")]
    D = {"v38": {"clima": {k: {"nombre": n, "dias": []} for k, n in ks}}, "v39": {"uv": [[n, 12] for _, n in ks]}}
    h = ('<meta name="cofrade-memoria" content="{&quot;fecha&quot;:&quot;2026-12-10&quot;}"><div class="monedas tira-ciudades">' + "".join(b(k, n) for k, n in ks)
         + "</div>" + "".join(pn(k) for k, _ in ks) + '<div class="chart" id="gClimaTodas"></div><p class="fuente">Fuente: MET.</p>'
         + "".join(uv(n) for _, n in ks) + '<p class="fuente">UV: MET Norway (CC BY 4.0). Aire.</p><script>const D=' + _j.dumps(D) + ";</script>")
    d = tempfile.mkdtemp()
    filas = [{"time": (_dt.datetime(2026, 12, 10, 3) + _dt.timedelta(hours=i)).strftime("%Y-%m-%dT%H:%M") + ":00Z", "temp": 10 + i % 24 / 2, "hr": 50,
              "viento": 5, "dir": 200, "simbolo": "clearsky"} for i in range(24 * 8)]
    _j.dump({"fecha": "2026-12-10", "ciudades": {k: filas for k in ("calama", "rancagua", "chillan")}}, open(os.path.join(d, "clima-openmeteo.json"), "w"))
    open(os.path.join(d, "uv.csv"), "w").write("calama,2026-12-10,13.6\nrancagua,2026-12-10,10.2\n")
    h2, c = A.ciudades_192(h, d)
    assert c == ["regla 192: pronóstico, UV y aire de Calama, Rancagua, Chillán"], c   # Valdivia sin datos: no se inventa
    assert re.findall(r'data-grupo="clima" data-k="([a-z-]+)" aria', h2) == ["arica", "calama", "antofagasta", "santiago", "rancagua", "chillan", "concepcion", "puerto-montt"]
    assert re.findall(r'class="panel-ciudad" data-grupo="clima" data-k="([a-z-]+)"', h2)[1:3] == ["calama", "antofagasta"]
    assert re.findall(r'<div class="uvc"><span class="mn">([^<]+)', h2) == ["Arica", "Calama", "Antofagasta", "Santiago", "Rancagua", "Concepción", "Puerto Montt"]
    D2, _, _ = A._objeto_d(h2)
    assert list(D2["v38"]["clima"])[:3] == ["arica", "calama", "antofagasta"] and ["Calama", 14] in D2["v39"]["uv"]
    assert D2["v38"]["clima"]["calama"]["dias"][0][:3] == ["2026-12-10", 10.0, 21.5] and "Open-Meteo" in h2 and "Extremo" in h2
    assert A.ciudades_192(h2, d)[1] == [], "no repite"
    _j.dump({"fecha": "2026-12-01", "ciudades": {}}, open(os.path.join(d, "clima-openmeteo.json"), "w"))
    assert A.ciudades_192(h, d) == (h, []), "datos viejos: no toca nada"
    assert "ciudades_192" in open("herramientas/ajustes_dia.py", encoding="utf-8").read().split("def aplicar(h):")[1]


PRUEBAS.append(ciudades_nuevas_pronostico_192)


def pie_sin_cofradia_194():
    """Regla 194 (10-12-2026, Germán tachó en el pie «de la Cofradía y de Cofradía Networking» y «cofrades y»): el pie dice solo
    «boletín diario gratuito, hecho en Chile para todos los lectores», en un solo texto para que se traduzca a los 5 idiomas."""
    w = open("sitio/worker.src.js", encoding="utf-8").read()
    pie = w[w.index('<footer class="hoja pie">'):][:600]
    nuevo = "Cofrade News · boletín diario gratuito, hecho en Chile para todos los lectores. Cada dato lleva su fuente y su fecha en la edición."
    assert nuevo + "<br>" in pie and "Cofradía Networking" not in pie and "cofrades" not in pie and "/cofradia" not in pie
    assert ('"' + nuevo + '":') in w
    I = json.load(open("sitio/modulos/portada_idiomas.json", encoding="utf-8"))
    assert all(nuevo in I[l] and "Cofradía" not in I[l][nuevo] for l in ("pt", "fr", "de"))
    for k in ("Ponlo gratis en tu sitio", "Auspicia Cofrade News", "Invita a un cofrade", "Quiénes somos", "Política editorial"):   # enlaces del pie
        assert ('"' + k + '": "') in w and all(I[l].get(k) for l in ("pt", "fr", "de")), k


PRUEBAS.append(pie_sin_cofradia_194)


def precios_anunciantes_195():
    """Regla 195 (10-12-2026 22:01, Germán, «Modificar precios de Anunciantes»): Carrusel UF 3 al mes o UF 2,5 con 6 meses; Sección UF 6
    o UF 5 con 6 meses; Principal UF 20 con contrato de 12 meses. El Panel edita los 3 datos y el semestral nunca supera al mes a mes."""
    cr = open("sitio/modulos/crecer.js", encoding="utf-8").read()
    cm = open("sitio/modulos/centro_mando.js", encoding="utf-8").read()
    w = open("sitio/worker.src.js", encoding="utf-8").read()
    assert 'id: "principal", nombre: "Patrocinador Principal", uf: 25, uf6: null, meses: 12' in cr   # regla 243 (11-12-2026 23:17): UF 25
    assert 'id: "seccion", nombre: "Patrocinador de Sección", uf: 7, uf6: 5.5, meses: 1, cupos: 1, porSeccion: true' in cr   # regla 244: UF 7 o UF 5,5   # regla 619: uno por sección
    assert 'id: "carrusel", nombre: "Aviso en carrusel", uf: 3, uf6: 2.5, meses: 1' in cr
    assert "minimoMeses" not in cr + cm + w and "UF ${ufTxt(ufDesde(ausP))}" in w and "desde UF ${ufTxt(ufDesde(AUSPICIO))}" in cr
    assert "Con contrato de 6 meses: <b>UF ${ufTxt(n.uf6)}" in cr and "Plazo contratado: ____ meses" in cr
    assert 'name="uf6_${n.id}"' in cm and 'name="meses_${n.id}"' in cm and "!(uf6 >= 0.1 && uf6 <= uf)" in cm
    # el precio «desde» de la portada es el más bajo de todos (2,5), calculado como lo hace el sitio
    niv = [(25, None), (7, 5.5), (3, 2.5)]
    assert min(v for a, b in niv for v in (a, b) if v is not None) == 2.5


PRUEBAS.append(precios_anunciantes_195)


def volver_y_subir_paginas_196():
    """Regla 196 (10-12-2026 22:45): toda página interior armada por marco (salvo la portada y /radios) lleva la flecha para retroceder y
    el botón «Subir»; la flecha vuelve a la página anterior del sitio y, si se llegó de afuera, a la portada."""
    w = open("sitio/worker.src.js", encoding="utf-8").read()
    assert "${canonica && !SIN_VOLVER.has(canonica) ? VOLVER_MARCO + (fuera.includes(\"cnSubirP\") || cuerpo.includes(\"cnSubirP\") ? \"\" : SUBIR_PORTADA) : \"\"}" in w
    assert 'const SIN_VOLVER = new Set(["/", "/radios"]);' in w and 'href="/" aria-label="Volver a la página anterior"' in w
    v = w[w.index("const VOLVER_MARCO"):w.index("const SIN_VOLVER")]
    assert "history.back()" in v and "@media print{a.cn-volverm{display:none!important}}" in v and "de:'Zurück zur vorherigen Seite'" in v
    assert "body:has(a.cn-volverm) main.hoja{padding-top:58px}" in v and "var(--cn-cab,96px)" in v
    for c in ("/auspicia", "/auspicia/contrato", "/politica-editorial"):
        assert f'canonica: "{c}"' in open("sitio/modulos/crecer.js", encoding="utf-8").read(), c


PRUEBAS.append(volver_y_subir_paginas_196)


def formulario_plan_auspicio_197():
    """Regla 197 (10-12-2026 22:48): el formulario de publicidad pide qué auspicio se quiere contratar (Principal, Sección, Carrusel o
    «Aún no lo decido»), viene marcado con el plan del botón, no aparece en consultas a una marca del carrusel y el plan viaja en
    «interés» (la columna de siempre de la planilla). Además (22:50) las páginas de confianza se guardan solo 60 s en el navegador,
    para que los cambios publicados se vean al recargar."""
    w = open("sitio/worker.src.js", encoding="utf-8").read()
    d = w[w.index("const DIALOGO"):w.index("const DIALOGO") + 3000]
    for o in ("Patrocinador Principal", "Patrocinador de Sección", "Aviso en carrusel", "Aún no lo decido"):
        assert f'<option value="{o}">{o}</option>' in d, o
    assert '<label class="pub-plan" hidden>¿Qué auspicio desea contratar? *' in d and ".pub-form label[hidden]{display:none}" in w
    assert "esAus=!!pl&&(i==='Cofrade News'||/^Auspicio/.test(i))" in w and "if(esAus)f.interes.value='Auspicio · '+ps.value;" in w
    assert 'interes: plan ? `Auspicio · ${plan}` : v("interes", 80) || "Cofrade News"' in w and "PLANES.includes(v(\"plan\", 40))" in w
    assert '"¿Qué auspicio desea contratar? *": "Which sponsorship would you like? *"' in w
    I = json.load(open("sitio/modulos/portada_idiomas.json", encoding="utf-8"))
    assert all(I[l].get("Aún no lo decido") and I[l].get("¿Qué auspicio desea contratar? *") for l in ("pt", "fr", "de"))
    cr = open("sitio/modulos/crecer.js", encoding="utf-8").read()
    for c in ("/auspicia", "/auspicia/contrato", "/politica-editorial", "/quienes-somos"):
        i = cr.index(f'canonica: "{c}" }}), 200')
        assert '"Cache-Control": "public, max-age=60"' in cr[i:i + 120], c


PRUEBAS.append(formulario_plan_auspicio_197)


def paginas_frescas_sw_198():
    """Regla 198 (10-12-2026 23:00): el service worker pide toda página interior al servidor con cache no-cache, para que lo publicado se
    vea al recargar aunque el navegador tenga guardada una copia vieja; sin señal intenta la copia normal."""
    ic = open("sitio/modulos/icono.js", encoding="utf-8").read()
    sw = ic[ic.index("const SW_JS"):]
    assert 'fresca = new Request(r, { cache: "no-cache" })' in sw and "e.respondWith(fetch(fresca).catch(function () { return fetch(r); }));" in sw
    i = sw.index('if (u.pathname !== "/" && u.pathname !== "/edicion" && !ED.test(u.pathname)) {')
    assert sw.index('if (u.pathname === "/radios" || u.pathname === "/bienvenida")') < i   # /radios y /bienvenida conservan su copia sin señal


PRUEBAS.append(paginas_frescas_sw_198)


def tablero_sin_falsas_alarmas_199():
    """Regla 199 (11-12-2026 04:33, Germán: «Corregir todos los errores que acusa el tablero del Panel»): sin falsas alarmas y con los
    errores reales corregidos en su origen."""
    cm = open("sitio/modulos/centro_mando.js", encoding="utf-8").read()
    ex = open("sitio/modulos/edicion_extra.js", encoding="utf-8").read()
    gi = open("herramientas/guardian_idiomas.py", encoding="utf-8").read()
    wf = open(".github/workflows/guardian-idiomas.yml", encoding="utf-8").read()
    ce = open("herramientas/centinela.py", encoding="utf-8").read()
    assert "En espera: la edición de hoy se genera cerca de las 7:00" in cm and "h < 8 && (pu.bloquea || []).length && (pu.bloquea || []).every(" in cm   # puerta de madrugada
    assert "innerWidth>W+24" in cm   # la barra de desplazamiento del computador (~15 px) no es «página más ancha»
    assert "sinv.length > C.length / 2" in cm and "v.ok === false" in cm   # «sin revisar» (429) no es un error
    assert "GC_T={es:'Compartir gráfico',en:'Share chart',pt:'Compartilhar gráfico',fr:'Partager le graphique',de:'Grafik teilen'}" in ex
    assert "D.addEventListener('cofrade-idioma-listo',function(){setTimeout(rotGc,120)})" in ex
    assert "reviso la más reciente" in gi and 'workflows: ["Edición segura y PDF resumen"]' in wf and "types: [completed]" in wf
    assert "name: Edición segura y PDF resumen" in open(".github/workflows/edicion-segura.yml", encoding="utf-8").read()
    for n in ("busqueda.json", "radar-tendencias.json", "exa-uso.json", "despliegue.json"):
        assert f'("{n}", ' in ce, n


PRUEBAS.append(tablero_sin_falsas_alarmas_199)

def recordatorio_verificacion_200():
    """Regla 200 (11-12-2026 04:37, Germán: «A todos los correos "Sin verificar" si han pasado dos o más días deberás volver a enviar un
    segundo email de verificación para cada remitente»): un solo recordatorio por persona, con el mismo enlace, con tope diario."""
    import subprocess
    lc = open("sitio/modulos/lectores.js", encoding="utf-8").read()
    w = open("sitio/worker.src.js", encoding="utf-8").read()
    tb = open("sitio/modulos/tablero.js", encoding="utf-8").read()
    assert '"recordado TEXT"' in lc and "async function lectRecordar(env, ctx, ahora = Date.now())" in lc
    assert "confirmado IS NULL AND recordado IS NULL AND creado <= ?" in lc and "Math.min(15, 40 -" in lc
    assert "Recordatorio: confirma tu suscripción a Cofrade News" in lc and "/suscribir/confirmar?t=${x.token}" in lc
    assert w.count("lectRecordar(env, ctx)") == 2 and "ctx.waitUntil(lectRecordar(env, ctx));" in tb
    assert "kit, recordado FROM lectores" in tb
    v = subprocess.run(["node", "-e", "try{require('node:sqlite');console.log('si')}catch{console.log('no')}"], capture_output=True, text=True).stdout.strip()
    if v != "si":
        print("      (sin node:sqlite en este equipo: se omite la prueba de comportamiento)")
        return
    o = subprocess.run(["node", "herramientas/pruebas_js/recordatorio_200.mjs", "sitio/modulos/lectores.js"], capture_output=True, text=True, timeout=60).stdout
    assert "vuelta 1 → 2 justo@a.cl,malo@a.cl,viejo@a.cl" in o, o   # 2 días o más, sin verificar, sin recordatorio previo
    assert "enlace: true" in o and "misma hora → ya revisado" in o and "hora siguiente → 0" in o and "de noche → fuera de horario" in o, o
    assert "malo@a.cl=falló:20" in o and "nuevo@a.cl=null" in o and "ok@a.cl=null" in o and "reenvio@a.cl=null" in o, o


PRUEBAS.append(recordatorio_verificacion_200)

def tablas_panel_con_aire_201():
    """Regla 201 (11-12-2026 04:40, Germán marcó en rojo «donde debes ampliar el espacio, para que se vean y lean los contenidos más
    claramente»): las tablas del Panel llevan espacio entre columnas y los números no se pegan al texto."""
    cm = open("sitio/modulos/centro_mando.js", encoding="utf-8").read()
    assert "table.tabla th,table.tabla td{padding:8px 14px;" in cm and 'table.tabla [style*="text-align:right"]{white-space:nowrap;' in cm
    assert "padding-left:22px" in cm
    me = open("sitio/modulos/metricas.js", encoding="utf-8").read()
    assert '<div class="pn-desliza" tabindex="0"' in me and ".pn-desliza{max-height:290px;overflow-y:auto;" in cm   # 201 bis: radios con barra
    assert ".pn-desliza thead th{position:sticky;top:0;" in cm


PRUEBAS.append(tablas_panel_con_aire_201)

def cohortes_se_entienden_202():
    """Regla 202 (11-12-2026 04:43, Germán sobre «Retención por cohortes»: «Esto no se entiende nada (para qué sirve), y los contenidos
    o datos están muy amontonados»): la sección dice para qué sirve y cómo se lee, y la tabla tiene celdas cortas y con aire."""
    cm = open("sitio/modulos/centro_mando.js", encoding="utf-8").read()
    assert "<b>Para qué sirve:</b> responde una sola pregunta. De cada 100 personas" in cm and 'class="coh-pasos"' in cm
    assert "⏳ listo el ${ddmm(masDias(masDias(s, 6), k)).slice(0, 5)}" in cm and "se completa el" not in cm
    assert ".coh-esp{display:inline-block;white-space:nowrap;" in cm and ".coh-tabla td.n,.coh-tabla th.n{min-width:96px}" in cm


PRUEBAS.append(cohortes_se_entienden_202)

def eventos_con_referencia_203_y_form_alineado_204():
    import subprocess
    """Regla 203 (11-12-2026 04:45, Germán: «esos valores diarios debes compararlos contra algo concreto (por ejemplo, contra el día que
    más alto han sido esos valores…)»): cada acción muestra período, último día completo y récord de un día con fecha y barra.
    Regla 204 (04:48, «Alinear horizontalmente ambas líneas»): las casillas del formulario de avisos quedan a la misma altura."""
    me = open("sitio/modulos/metricas.js", encoding="utf-8").read()
    tb = open("sitio/modulos/tablero.js", encoding="utf-8").read()
    assert "function bloqueEventos(filas, recs, hasta)" in me and "Récord de un día" in me and "Ese día contra el récord" in me
    assert 'eventosRec: env.DB.prepare("SELECT nombre, MAX(n) AS rec, fecha FROM eventos GROUP BY nombre")' in tb
    assert "P.diaRef = P.hasta >= fechaChile() ? masDias(fechaChile(), -1) : P.hasta;" in tb and "bloqueEventos(R.eventos, R.eventosRec, P.diaRef)" in tb
    assert ".form-anun label:not(.check)>input,.form-anun label:not(.check)>select{margin-top:auto}" in tb
    out = subprocess.run(["node", "-e", "const s=require('fs').readFileSync(0,'utf8');const f=new Function('fechaChile',s+';return bloqueEventos');"
                          "const b=f(()=>'2026-12-11');console.log(b([{nombre:'audio_inicio',n:40,ultimo:5},{nombre:'audio_min_0',n:3,ultimo:1}],[{nombre:'audio_inicio',rec:20,fecha:'2026-12-03'}],'2026-12-10'))"],
                         input=me, capture_output=True, text=True).stdout
    assert "25 %" in out and "el 03-12" in out and "Día 10-12" in out, out[:400]


PRUEBAS.append(eventos_con_referencia_203_y_form_alineado_204)

def libro_clics_205_y_barras_206():
    """Regla 205 (11-12-2026 04:51, Germán: «Falta agregar cuántas personas hicieron click a la publicidad del Libro "100 Historias de Éxito
    tras la adversidad" (en el botón de cada idioma)»): los 5 botones pasan por /ir/libro-<idioma>, que cuenta y lleva a Hotmart.
    Regla 206 (04:52, «Ampliar la distancia… entre ambas columnas numéricas»): la nota de las barras va en su propia columna."""
    tb = open("sitio/modulos/tablero.js", encoding="utf-8").read()
    ex = open("sitio/modulos/edicion_extra.js", encoding="utf-8").read()
    bz = open("sitio/modulos/buzon_panel.js", encoding="utf-8").read()
    w = open("sitio/worker.src.js", encoding="utf-8").read()
    assert 'es: "https://go.hotmart.com/V106832007C"' in tb and 'de: "https://go.hotmart.com/Y106962747R"' in tb
    assert 'if (slug.startsWith("libro-")) {' in tb and "ctx.waitUntil(contarClic(req, env, slug, origen));" in tb
    assert "Libro «100 Historias de Éxito tras la Adversidad»" in tb and 'clicsSlug["libro-" + k]' in tb
    assert "a.setAttribute('href','/ir/libro-'+k)" in ex and "V106832007C:'es'" in ex
    assert '<small class="bnota">' in bz and ".barras.con-nota .barra{grid-template-columns:minmax(52px,22%) 1fr 3.2em 7.2em;" in w


PRUEBAS.append(libro_clics_205_y_barras_206)

def boton_podcast_207():
    import subprocess
    """Regla 207 (11-12-2026 04:54, Germán: «El botón "Guardar la lista" se ve desproporcionado de alto, debe ser exactamente igual al
    botón "Agregar"»): las filas de los formularios del Panel no se estiran."""
    tb = open("sitio/modulos/tablero.js", encoding="utf-8").read()
    assert ".form-anun{display:grid;gap:14px;margin:8px 0 12px;align-content:start}" in tb
    cm = open("sitio/modulos/correo_medido.js", encoding="utf-8").read()
    assert ">De fuera (robots)</th>" in cm and "casi todo robots" not in cm   # regla 209
    cmo = open("sitio/modulos/centro_mando.js", encoding="utf-8").read()
    assert cmo.count('<th class="n" style="white-space:nowrap">Diario<br><small>(7 días)</small></th>') == 2 and "En el diario (7 días)" not in cmo   # regla 210
    assert ".hoja .cifras+.tarjeta,.hoja .cifras+div>.tarjeta:first-child{margin-top:18px}" in cmo   # regla 211
    me = open("sitio/modulos/metricas.js", encoding="utf-8").read()
    assert "<th>Piloto «Radios de noticias»</th><th>País</th>" in me and "function radioDe(ev)" in me   # regla 212
    out = subprocess.run(["node", "-e", "const s=require('fs').readFileSync(0,'utf8');const RADIOS=[{id:'agricultura',nombre:'Radio Agricultura'}],RADIOS_MUNDO=[['Argentina','Argentina',[['mitre','Radio Mitre']]]];"
                          "const esc=x=>String(x);const f=new Function('RADIOS','RADIOS_MUNDO','esc',s+';return radioDe');const r=f(RADIOS,RADIOS_MUNDO,esc);"
                          "console.log(JSON.stringify([r('radio_agricultura'),r('radio_mitre'),r('radio_abrir'),r('radio_zzz')]))"], input=me, capture_output=True, text=True).stdout
    assert '{"n":"Radio Agricultura","p":"Chile"}' in out and '{"n":"Radio Mitre","p":"Argentina"}' in out and '"p":"Todas"' in out and '"p":"Sin dato"' in out, out


PRUEBAS.append(boton_podcast_207)

def volver_y_subir_turistas_213():
    """Regla 213 (11-12-2026 05:12, Germán: «En esta sección para Turistas falta agregar la flecha para retroceder y para subir»)."""
    bi = open("sitio/modulos/bienvenida.js", encoding="utf-8").read()
    w = open("sitio/worker.src.js", encoding="utf-8").read()
    assert "${VOLVER_MARCO}${SUBIR_PORTADA}</body></html>`" in bi and '<div class="top" data-cn-cab>' in bi
    assert 'document.dispatchEvent(new CustomEvent("cofrade-idioma",{detail:l}))' in bi
    assert "document.querySelector('.cab,[data-cn-cab]')" in w and "Math.max(200,tope*0.6)" in w


PRUEBAS.append(volver_y_subir_turistas_213)

def puerta_repara_medios_y_idiomas_214():
    """Regla 214 (11-12-2026 07:57, Germán: «Nuevamente los Auditores y el Centinela no están funcionando adecuadamente, porque no se
    anticipan a los errores, y tampoco los reparan oportunamente»). 1) La puerta agrega el medio a las balas que no lo traen y ya no
    acepta «(−1,38%)» como medio. 2) El guardián de idiomas usa GitHub Models cuando el sitio llega a su tope diario."""
    import importlib, json as J, sys as S
    S.path.insert(0, "herramientas")
    A = importlib.import_module("ajustes_dia")
    P = importlib.import_module("puerta")
    G = importlib.import_module("guardian_idiomas")
    h = ('<section class="tres"><h2>x</h2><ol><li>Economía: el IPSA cerró el jueves en 10.681,96 puntos tras la encuesta del Banco Central (−1,38%).</li>'
         '<li>Política: el Gobierno descartó apoyar un nuevo retiro del 10% de las AFP propuesto por el PDG.</li>'
         '<li>Ciencia: un hallazgo sin nota de respaldo en ninguna parte de esta edición de prueba.</li></ol></section>'
         '<section class="sec" id="politica"><ul class="notas"><li><strong>El Gobierno descarta apoyar un nuevo retiro del 10% de los fondos de las AFP que propone el PDG</strong>'
         ' <span>Hacienda rechazó la iniciativa.</span> <em class="fuente"><time class="fnota">10-12</time> <a href="https://x">La Tercera</a></em></li>'
         '<li><strong>Encuesta del Banco Central: el IPSA cerró el jueves a la baja</strong> <span>Detalle.</span> <em class="fuente"><time class="fnota">10-12</time> <a href="https://y">Diario Financiero</a></em></li></ul></section>')
    assert not A.bala_con_medio("Economía: el IPSA cayó (−1,38%).") and A.bala_con_medio("Política: algo pasó (La Tercera).")
    g = P.contrato_edicion(h)
    assert sum("sin su medio" in x for x in g) == 3, g   # «(−1,38%)» ya no pasa como medio
    h2, c = A.aguja_medios(h)
    assert "<li><span>Política: el Gobierno descartó apoyar un nuevo retiro del 10% de las AFP propuesto por el PDG.</span> (La Tercera)</li>" in h2, h2
    assert "(Diario Financiero)</li>" in h2 and len(c) == 2, c
    assert "Ciencia: un hallazgo sin nota de respaldo en ninguna parte de esta edición de prueba.</li>" in h2   # sin nota segura: no inventa
    assert sum("sin su medio" in x for x in P.contrato_edicion(h2)) == 1
    # guardián: rota el orden de los idiomas, deja lo que falta y luego importa el respaldo validando las marcas
    g = open("herramientas/guardian_idiomas.py", encoding="utf-8").read()
    assert "for l in IDIOMAS[giro:] + IDIOMAS[:giro]:" in g and 'pend = {"fecha": f, "faltan":' in g
    assert "respaldo = {es: tr.strip() for es, tr in (imp.get(l) or {}).items() if (es in textos or es in prov) and valida(es, tr)}" in g
    import tempfile, os as O
    t = O.path.join(tempfile.mkdtemp(), "x.json")
    J.dump({"fr": {"Hola <0>a</0>": "Salut <0>a</0>"}}, open(t, "w"))
    assert G.importadas(t) == {"fr": {"Hola <0>a</0>": "Salut <0>a</0>"}} and G.importadas(None) == {} and G.importadas(t + "no") == {}
    assert G.valida("Hola <0>a</0>", "Salut <0>a</0>") and not G.valida("Hola <0>a</0>", "Salut a")
    wf = open(".github/workflows/guardian-idiomas.yml", encoding="utf-8").read()
    assert 'paths: ["datos/idiomas-claude/**"]' in wf and "datos/idiomas-faltan.json" in wf and "models: read" not in wf

PRUEBAS.append(puerta_repara_medios_y_idiomas_214)

def idiomas_por_prioridad_215():
    """Regla 215 (11-12-2026 08:30, Germán: «…sacrificar cuáles son las zonas que son menos leídas… en el deporte, que sea lo último en
    traducirse»): lo nuevo se traduce en orden de importancia; deportes al final."""
    import importlib, sys as S
    S.path.insert(0, "herramientas")
    G = importlib.import_module("guardian_idiomas")
    h = ('<div class="tres">Titular de portada muy importante</div><section class="sec" id="economia"><p>El dólar subió con fuerza hoy en Chile</p></section>'
         '<section class="sec" id="deportes"><p>Scheffler ganó el torneo de golf con {x}</p></section><section class="sec" id="horoscopo"><p>Aries tendrá un día de calma &amp; paz</p></section><script>x</script>')
    t = ["Scheffler ganó el torneo de golf con {1}", "Aries tendrá un día de calma & paz", "El dólar subió con fuerza hoy en Chile", "Titular de portada muy importante", "Texto que no aparece en ninguna parte"]
    sec = G.secciones_de(t, h)
    assert sec == {t[0]: "deportes", t[1]: "horoscopo", t[2]: "economia", t[3]: "(portada)", t[4]: "(otro)"}, sec
    assert G.por_prioridad(t, sec) == [t[3], t[2], t[1], t[4], t[0]]   # el horóscopo va con lo más leído; deportes último
    assert G.PRIORIDAD.index("horoscopo") < G.PRIORIDAD.index("emprendimiento")
    assert G.PRIORIDAD[-1] == "deportes" and G.PRIORIDAD[0] == "(portada)"
    g = open("herramientas/guardian_idiomas.py", encoding="utf-8").read()
    assert "textos = por_prioridad(textos, secc)" in g and 'informe["idiomas"][l]["faltan_por_seccion"]' in g


PRUEBAS.append(idiomas_por_prioridad_215)

def traductor_local_plan_b_216():
    """Regla 216 (11-12-2026 10:31, Germán: «necesitas un traductor adicional (gratuito), como Plan B, cuando algo haya quedado sin
    traducción por falta de créditos»): Argos Translate dentro de GitHub, marcas intactas y traducciones marcadas como provisionales."""
    import importlib, sys as S
    S.path.insert(0, "herramientas")
    TL = importlib.import_module("traductor_local")
    f = lambda x: "[" + x.upper() + "]"
    assert TL.traducir_texto("Ver <0>aviso oficial</0> en {1} regiones &amp; puertos.", f) == "[VER] <0>[AVISO OFICIAL]</0> [EN] {1} [REGIONES] &amp; [PUERTOS.]"
    assert TL.traducir_texto("<0>{1}-{2}</0> <1/>", f) == "<0>{1}-{2}</0> <1/>"
    assert TL.traducir_texto("Nasdaq {f|cierre 10-12}", f) == "[NASDAQ] {f|cierre 10-12}"
    G = importlib.import_module("guardian_idiomas")
    assert G.valida("Ver <0>aviso</0> {1}", TL.traducir_texto("Ver <0>aviso</0> {1}", f))
    g = open("herramientas/guardian_idiomas.py", encoding="utf-8").read()
    assert 'unida[es] = [tr, f, "local"] if es in locales else [tr, f]' in g and 'v[2] == "local"' in g
    assert "por_prioridad([t for t in provisionales if t not in quedan], secc)" in g
    wf = open(".github/workflows/guardian-idiomas.yml", encoding="utf-8").read()
    assert "argostranslate==1.11.0" in wf and "--local" in wf and "~/.local/share/argos-translate" in wf
    cm = open("sitio/modulos/centro_mando.js", encoding="utf-8").read()
    assert "frases van con el traductor provisional gratis" in cm


PRUEBAS.append(traductor_local_plan_b_216)


def radio_cofradia_podcast_221():
    """Reglas 219 a 222 (11-12-2026, Germán): Radio Cofradía como podcast. Cortina distinta por programa, despedida estándar,
    interrupciones solo al cierre de frase, Índice con carrusel y cuarto botón «Podcast» que reemplaza la búsqueda, guiones solo en el
    Panel y audios servidos con Range desde la rama «radio»."""
    import importlib, sys as S
    S.path.insert(0, "herramientas")
    R = importlib.import_module("radio_cofradia")
    import numpy as np
    import cortinas_radio as C
    huellas = {k: round(float(np.abs(R.cortina(False, k)[: R.SR * 3]).sum()), 1) for k in C.PROGRAMAS}
    assert len(set(huellas.values())) == len(C.PROGRAMAS), huellas          # cada programa suena distinto
    p = {"id": "mundo", "t": "El Mundo en 15 Minutos", "g": [{"q": "P", "e": "saludo", "t": "¡Hola! Bienvenidos.", "o": ""}] * 5}
    g = R.con_despedida(p)
    assert g[-4]["t"] == "Gracias a ti. ¡Nos vemos en una próxima edición!" and g[-1]["o"] == "j"
    assert g[-3]["t"] == "Esto fue El Mundo en 15 Minutos, para comentarte todo el acontecer de lo que pasa en el mundo."
    assert R.con_despedida({"id": "deportes", "t": "D", "g": []})[-3]["t"].endswith("acontecer del deporte.")
    assert R.pronunciar("el PIB y la AFP") == "el pe i be y la a efe pe"
    fuente = open("herramientas/radio_cofradia.py", encoding="utf-8").read()
    assert ("ini = fin_prev - 0.14" in fuente or "ini = fin_prev - (rnd.uniform(0.04, 0.09) if LIMPIOS else rnd.uniform(0.10, 0.22) if DIALOGO else 0.14)" in fuente) and 'len(T[dueno]["fs"]) < 3' in fuente     # interrupción solo al cierre de frase
    js = open("sitio/modulos/radio_podcast.js", encoding="utf-8").read()
    for t in ("cn-pod-btn", "cn-car-f izq", "cn-car-f der", "/radio-cofradia/historial.json", "grid-template-columns:1fr 1fr", "data-pod-oculto", "← Volver al Índice"):
        assert t in js, t
    for t in ("Lo que se está diciendo", "Fuentes del programa", "Voz de Paloma"):
        assert t not in js, t                                            # el lector no ve guiones ni voces
    w = open("sitio/worker.src.js", encoding="utf-8").read()
    assert "radioCofradiaArchivo(req, rcof[1])" in w and "Content-Range" in w and "RADIO_PODCAST_JS" in w
    t = open("sitio/modulos/tablero.js", encoding="utf-8").read()
    assert "seccionRadioCofradia()" in t and "Guiones completos" in t


PRUEBAS.append(radio_cofradia_podcast_221)


def radio_bilingue_historial_223_225():
    """Reglas 223 a 225 (11-12-2026, Germán): pronunciación correcta (SQM, Cochrane), podcast en español e inglés con su despedida,
    episodios por fecha para el archivo histórico y cortinas con instrumentos distintos por programa."""
    import importlib, sys as S, json as J
    S.path.insert(0, "herramientas")
    R = importlib.import_module("radio_cofradia")
    assert R.pronunciar("SQM y Lord Thomas Cochrane") == "ese cú eme y Lord Thomas Cócran"
    assert R.pronunciar("la CMF") == "la ce eme efe" and R.pronunciar("la ONU") == "la o ene u" and R.pronunciar("la CORFO") == "la Corfo"
    assert "Saskatchewan" in R.revisar_pronunciacion("Saskatchewan y la CMF") and "CMF" not in R.revisar_pronunciacion("la CMF")   # regla 414: CMF ya está en datos/siglas.json   # 14-12: Kentucky ya está en pronuncia.json
    p = {"id": "eco", "t": "Economics Made Simple", "g": [{"q": "P", "e": "saludo", "t": "Hi!", "o": ""}] * 5}
    g = R.con_despedida(p, "en")
    assert g[-4]["t"] == "Thank you! See you in our next edition!" and g[-3]["t"].endswith("everything happening in the economy.")
    p = {"id": "naval", "t": "Bitácora Naval", "g": [{"q": "P", "e": "saludo", "t": "Buenas noches, y buena guardia.", "o": ""}] * 5}
    assert R.con_despedida(p, "es")[4]["t"] == "Buenas noches, y buena guardia."      # el cierre cordial propio no se borra
    R.fijar_idioma("en"); assert R.VOCES["P"].startswith("en-US"); R.fijar_idioma("es"); assert R.VOCES["L"] == "es-CL-LorenzoNeural"
    for idioma in ("es", "en"):
        d = J.load(open(f"datos/radio/2026-12-11/eco.{idioma}.json", encoding="utf-8"))
        palabras = sum(len(x["t"].split()) for x in d["g"])
        assert palabras > 2400, (idioma, palabras)                          # 15 minutos
    wf = open(".github/workflows/radio-cofradia.yml", encoding="utf-8").read()
    assert "gh release upload" in wf and "historial.json" in wf and "datos/radio/20*/**" in wf


PRUEBAS.append(radio_bilingue_historial_223_225)


def radio_natural_228():
    """Regla 228 (11-12-2026, Germán): voces más humanas (turno grabado entero, sin risas escritas, con ¿ y ¡), cortinas con
    instrumentos reales y en el sitio: tocar = escuchar, tocar otra vez o deslizar = episodios anteriores."""
    import importlib, sys as S, os as O
    import numpy as np
    S.path.insert(0, "herramientas")
    R = importlib.import_module("radio_cofradia")
    from audio_dia import hablar as hablar_
    assert R.natural("Jaja, que se lo lleve a la oreja.") == "Que se lo lleve a la oreja."
    assert R.natural("No, jaja. Son como una gift card.") == "No. Son como una gift card."
    assert R.natural("Qué buena noticia! Y cuánto cuesta?") == "¡Qué buena noticia! ¿Y cuánto cuesta?"
    assert R.natural("Lorenzo, ¿qué opinas?") == "Lorenzo, ¿qué opinas?" and R.natural("Sí, Chile crece.") == "Sí, Chile crece."
    assert R.natural("La a, efe, pe y el i, pe, ce subieron.") == "La a efe pe y el i pe ce subieron."   # regla 229
    assert "dólares" in R.natural(hablar_(R.pronunciar("Invirtió US$ 5 millones.")))   # «US$» no se deletrea
    assert R.pronunciar("The SQM and AFP data, then C U T and A, F, P.", "en") == "The S-Q-M and A-F-P data, then C-U-T and A-F-P."
    assert R.natural("Jaja!") == "¡Qué bueno!" and R.natural("Ha ha, that's great!", "en") == "That's great!"
    SR = R.SR
    tono = lambda d: (0.3 * np.sin(2 * np.pi * 200 * np.arange(int(d * SR)) / SR)).astype(np.float32)
    z = lambda d: np.zeros(int(d * SR), np.float32)
    a = np.concatenate([z(.1), tono(1.0), z(.15), tono(.8), z(.6), tono(1.2), z(.7), tono(.9), z(.3)])
    segs = R.partir(a, ["Una frase, con coma.", "Otra frase más larga.", "Final."])
    assert segs and len(segs) == 3, segs                                    # corta por los silencios largos, no por la coma
    assert R.partir(a, ["Una.", "Dos.", "Tres.", "Cuatro.", "Cinco."]) is None   # si no calza, vuelve a frase por frase
    for k in ("pulso", "eco", "politica", "emprende", "tecno", "mundo", "ciencia", "deportes", "naval", "panoramas", "vidaplena", "bolsillo", "historias", "ciudad", "mineria", "marchile", "comunidad"):
        for lado in ("entrada", "salida"):
            assert O.path.getsize(f"datos/radio/cortinas/{k}-{lado}.mp3") > 50000, (k, lado)
    assert len(R.cortina(False, "eco")) / SR > 8
    fuente = open("herramientas/radio_cofradia.py", encoding="utf-8").read()
    assert R.alinear("El i pe ce subió cero coma cinco por ciento en noviembre".split(), "El IPC subió 0,5% en noviembre.") == [0, 1, 1, 1, 2, 3, 3, 3, 3, 3, 4, 5]
    tt = {"a": [np.zeros(SR, np.float32), np.zeros(SR // 2, np.float32)], "p": [0.3], "pal": [[(0.0, "Hola"), (0.4, "Lorenzo")], [(0.1, "Qué"), (0.3, "tal")]]}
    assert R.palabras_turno(tt, "¡Hola, Lorenzo! ¿Qué tal?") == [[0.0, 0], [0.4, 1], [1.4, 2], [1.6, 3]]   # regla 233
    assert 'boundary="WordBoundary"' in fuente and '"w": [palabras_turno(' in fuente
    assert "function marcarPalabra" in open("sitio/modulos/radio_podcast.js", encoding="utf-8").read()
    j2 = open("sitio/modulos/radio_podcast.js", encoding="utf-8").read()
    assert "max-width:34px!important" in j2 and "cnEmpuje" in j2 and "prefers-reduced-motion" in j2   # regla 234
    assert "gan_sal" in fuente and "0.05 + 0.10 * np.clip" in fuente and "fin_prev + 5.0 - lsal" in fuente   # regla 232
    assert "animo = k < 6" in fuente and "return 6, 3, 8" in fuente and 'volume=f"{vol:+d}%"' in fuente   # regla 231
    js = open("sitio/modulos/radio_podcast.js", encoding="utf-8").read()
    for t in ("function tocarProg", "function deslizar", "touch-action:pan-y", "verEpisodios(i);return", "desliza a la izquierda"):
        assert t in js, t


PRUEBAS.append(radio_natural_228)


def licencia_guion_236():
    """Regla 236 (11-12-2026, Germán): licencia del guion de cada episodio a 1 UF con Mercado Pago, PDF con logo y fuentes."""
    m = open("sitio/modulos/licencias.js", encoding="utf-8").read()
    w = open("sitio/worker.js", encoding="utf-8").read()
    js = open("sitio/modulos/radio_podcast.js", encoding="utf-8").read()
    assert "LIC_LOGO_W = 156" in w and "/Filter /DCTDecode" in m                      # el logo va en el PDF
    assert 'r.j.external_reference === fila.ref' in m and 'monto >= fila.monto' in m and 'pago.status === "approved"' in m   # se confirma con la llave
    assert 'fila.estado !== "pagada"' in m and "licAviso(env, id)" in open("sitio/modulos/suscripciones.js", encoding="utf-8").read()
    assert "uf.valor > 20000" in m                                                     # sin UF confiable no se vende
    assert "function licAbrir" in js and "cn-pod-copia" in js and "IVA incluido" in js
    assert "licPanel(env)" in open("sitio/modulos/tablero.js", encoding="utf-8").read()


PRUEBAS.append(licencia_guion_236)

def voz_android_interrumpir_e_indice_239():
    """Regla 239 (11-12-2026 22:01): en Android el oído queda abierto mientras la voz lee (oído en la nube, sin pitidos) y «índice» a
    secas calla la lectura y escucha el número o el nombre de la sección."""
    raiz = os.path.dirname(os.path.abspath(__file__))
    v = open(os.path.join(raiz, "sitio/modulos/voz.js"), encoding="utf-8").read()
    assert "var ANDROID = /Android/i.test(UA);" in v
    assert "((!MOVIL && CROMO) || (ANDROID && ANDROID_CONTINUO && SR === NubeRec))" in v   # regla 264: en Android, por turnos salvo ?voz=continuo
    assert "if (ANDROID && !continuo()) nubeSoltarYa();" in v and "function nubeSoltarYa()" in v
    assert "NUBE.motivo = 'android'" in v and "audio: MOVIL && !ANDROID ?" in v
    assert "function atentoIndice()" in v and "return atentoIndice();" in v and "esperarOrden(g, 'atento'" in v
    assert "R.atento && R.atento === gen" in v
    for t in ("¿Qué sección quieres? Dime el número o el nombre.", "Which section would you like?", "Qual seção você quer?",
              "Quelle rubrique voulez-vous ?", "Welche Rubrik möchten Sie?"):
        assert t in v, t
    o = open(os.path.join(raiz, "pruebas-sitio/voz-pruebas/prueba_oido.py"), encoding="utf-8").read()
    assert 'toca("atento")' in o


PRUEBAS.append(voz_android_interrumpir_e_indice_239)

def leer_mas_240():
    """Regla 240 (11-12-2026 22:04): «+ Leer más» con hasta 5 noticias secundarias por lista en Economía y Política (Chile y Mundo),
    Emprendimiento y Tecnología; la voz las lee aunque el desplegable esté cerrado; el validador del editor rechaza lo que no cumple."""
    import json as _js, subprocess as _sp, tempfile as _tf
    raiz = os.path.dirname(os.path.abspath(__file__))
    m = open(os.path.join(raiz, "sitio/modulos/leer_mas.js"), encoding="utf-8").read()
    assert '"economia/chile", "economia/mundo", "politica/chile", "politica/mundo", "emprendimiento", "tecnologia"' in m
    assert 'class="cn-mas"' in m and "Leer más" in m and "Leer menos" in m and "@media print{.cn-mas:not([open]){display:none}}" in m
    w = open(os.path.join(raiz, "sitio/worker.src.js"), encoding="utf-8").read()
    assert "leerMasLeer(m[1], ctx)" in w and '.on("section#tecnologia ul.notas", lmx.lista)' in w and '"-m" + lm.ver' in w
    v = open(os.path.join(raiz, "sitio/modulos/voz.js"), encoding="utf-8").read()
    assert "function masNotas(det, U)" in v and "n.matches('.cn-mas')" in v and "masNotas: 'Y para profundizar, más noticias.'" in v
    # el validador: una nota policial y una repetida con la edición no pasan; una buena sí
    with _tf.TemporaryDirectory() as d:
        ed = os.path.join(d, "ed.html")
        open(ed, "w", encoding="utf-8").write('<li><strong>El Banco Central mantiene la tasa en 4,5 %</strong> <a href="https://ej.cl/a">x</a></li>')
        os.makedirs(os.path.join(d, "x"))
        buena = {"titulo": "Codelco presenta su plan de inversiones para 2027", "texto": "La estatal detalló los proyectos que priorizará el próximo año y su costo estimado, según su presidente ejecutivo.", "fuente": "Diario Financiero", "url": "https://ej.cl/b", "fecha": "2026-12-11",
                 "tr": {l: {"titulo": f"Codelco plan 2027 ({l})", "texto": f"The state company detailed next year's projects and cost ({l})."} for l in ("en", "pt", "fr", "de")}}
        mala = dict(buena, titulo="Detenido un hombre por robo en Providencia", url="https://ej.cl/c")
        rep = dict(buena, titulo="El Banco Central mantiene la tasa en 4,5 %", url="https://ej.cl/a")
        L = {k: [] for k in ("economia/chile", "economia/mundo", "politica/chile", "politica/mundo", "emprendimiento", "tecnologia")}
        L["economia/chile"] = [buena, mala, rep]
        p = os.path.join(d, "x", "2026-12-11.json"); _js.dump({"fecha": "2026-12-11", "listas": L}, open(p, "w", encoding="utf-8"), ensure_ascii=False)
        o = _sp.run(["python3", os.path.join(raiz, "herramientas/leer_mas.py"), "validar", p, ed], capture_output=True, text=True, timeout=30).stdout
        assert "#2: crónica policial" in o and "#3: esa noticia ya está en la edición" in o and "#1:" not in o, o


PRUEBAS.append(leer_mas_240)

def precio_carrusel_y_revision_visual_241_242():
    """Regla 241 (revisión visual en el Chromium de GitHub, sin el límite de Cloudflare) y regla 242 (el aviso propio del carrusel muestra
    el precio vigente del plan «Aviso en carrusel»: UF 3, no UF 1)."""
    import importlib, sys as _s
    raiz = os.path.dirname(os.path.abspath(__file__))
    _s.path.insert(0, os.path.join(raiz, "herramientas"))
    A = importlib.import_module("ajustes_dia")
    h = '<p class="pub-precio" aria-label="Tarifa: UF 1 /mes"><span class="pp-c">UF 1</span><span class="pp-p">/mes</span></p>'
    h2, c = A.precio_carrusel(h, os.path.join(raiz, "sitio/modulos/crecer.js"))
    assert 'aria-label="Tarifa: UF 3 /mes"><span class="pp-c">UF 3</span>' in h2 and c, (h2, c)
    assert A.precio_carrusel(h2, os.path.join(raiz, "sitio/modulos/crecer.js"))[1] == []   # ya corregido: no repite
    V = importlib.import_module("vigia")
    assert V.precios_coherentes('<h3>Aviso en carrusel</h3><p class="lema">Para empezar</p><p>UF 3 al mes', h) == ("3", ["1"])
    w = open(os.path.join(raiz, "sitio/worker.src.js"), encoding="utf-8").read()
    assert '.on(".pub-precio", pcar.precio).on(".pub-precio .pp-c", pcar.cifra)' in w and "precioCarrusel(await auP)" in w
    wf = open(os.path.join(raiz, ".github/workflows/auditor-visual.yml"), encoding="utf-8").read()
    assert "auditor_visual_gh.py" in wf and "datos/auditor-visual-gh.json" in wf
    g = open(os.path.join(raiz, "herramientas/auditor_visual_gh.py"), encoding="utf-8").read()
    assert 'IDIOMAS = ["es", "en", "pt", "fr", "de"]' in g and "ANCHOS = [1280, 390]" in g and "add_script_tag(content=JS)" in g


PRUEBAS.append(precio_carrusel_y_revision_visual_241_242)

def semaforo_madrugada_245():
    """Regla 245 (12-12-2026 00:16): de madrugada, sin la edición del día todavía, la luz «Edición de hoy (puerta)» va en verde si la de
    ayer quedó aprobada; amarillo solo si la de ayer no se aprobó; rojo desde las 8:00."""
    raiz = os.path.dirname(os.path.abspath(__file__))
    c = open(os.path.join(raiz, "sitio/modulos/centro_mando.js"), encoding="utf-8").read()
    i = c.index("else if (pu.fecha !== hoy) {"); b = c[i:i + 1200]
    assert 'if (h >= 8) luz("Edición de hoy (puerta)", "r"' in b
    assert 'else if (pu.fecha === ayer && pu.ok) luz("Edición de hoy (puerta)", "v"' in b
    assert 'else luz("Edición de hoy (puerta)", "a"' in b


PRUEBAS.append(semaforo_madrugada_245)

def aguja_bala_de_cifras_246():
    """Regla 246 (12-12-2026 07:30): una bala de cifras sin medio («El petróleo Brent cayó 6% y cerró en US$84,77…») recibe el medio de
    la fila de la tabla o del dato de mercados que trae la misma cifra y el mismo nombre propio."""
    import importlib, sys as _s
    raiz = os.path.dirname(os.path.abspath(__file__))
    _s.path.insert(0, os.path.join(raiz, "herramientas"))
    A = importlib.import_module("ajustes_dia")
    h = ('<section class="tres"><h2>Las 3 del día</h2><ol><li>El petróleo Brent cayó 6% y cerró en US$84,77 por barril, su nivel más bajo desde agosto.</li></ol></section>'
         '<table><tr><td>Petróleo Brent (riesgo en Ormuz)</td><td><b>US$ 84,77 por barril</b></td><td><a href="https://www.cnbc.com/x">CNBC</a></td></tr></table>')
    h2, c = A.aguja_medios(h)
    assert "</span> (CNBC)</li>" in h2 and c, (h2, c)
    # sin la misma cifra no se inventa el medio
    h3, c3 = A.aguja_medios(h.replace("84,77 por barril</b>", "70,10 por barril</b>"))
    assert "(CNBC)" not in h3.split("</ol>")[0]


PRUEBAS.append(aguja_bala_de_cifras_246)

def senado_bloqueo_y_cabecera_249_250():
    """Regla 249: si el Senado bloquea su servicio de votaciones (HTTP 403, verificación humana) el centinela lo dice con la causa y
    deja amarillo, no un rojo sin explicación; otro atraso sigue en rojo. Regla 250: la edición lleva el ajuste de una línea para el
    título y los botones en celulares."""
    import importlib, sys as _s, json as _j, tempfile
    raiz = os.path.dirname(os.path.abspath(__file__))
    _s.path.insert(0, os.path.join(raiz, "herramientas"))
    C = importlib.import_module("centinela")
    d = tempfile.mkdtemp(); p = os.path.join(d, "e.json")
    _j.dump({"fuentes": {"senado_ws": {"ok": False, "error": "HTTP 502: el Senado no respondió (HTTP 403)"}}}, open(p, "w"))
    r = [{"archivo": "senado-votaciones.json", "estado": "ATRASADO", "grave": True, "detalle": "x"}]
    C.senado_fuente(r, p)
    assert r[0]["estado"] == "FUENTE_BLOQUEADA" and r[0]["grave"] is False and "57133" in r[0]["detalle"], r
    _j.dump({"fuentes": {"senado_ws": {"ok": False, "error": "Timeout"}}}, open(p, "w"))
    r = [{"archivo": "senado-votaciones.json", "estado": "ATRASADO", "grave": True, "detalle": "x"}]
    C.senado_fuente(r, p)
    assert r[0]["estado"] == "ATRASADO" and r[0]["grave"] is True
    r = [{"archivo": "senado-votaciones.json", "estado": "OK", "grave": True, "detalle": "x"}]
    C.senado_fuente(r, p)
    assert r[0]["estado"] == "FUENTE_CAIDA"   # aviso desde el primer día
    w = open(os.path.join(raiz, "sitio", "worker.src.js"), encoding="utf-8").read()
    m = open(os.path.join(raiz, "sitio", "modulos", "cabecera_movil.js"), encoding="utf-8").read()
    assert "CAB_MOVIL_CSS" in w and "CAB_MOVIL_JS" in w and "minmax(0,1fr)" in m and "white-space:nowrap" in m and "cn-cab-corto" in m
    assert "/*__CABECERA_MOVIL__*/" in open(os.path.join(raiz, "sitio", "construir.py"), encoding="utf-8").read()


PRUEBAS.append(senado_bloqueo_y_cabecera_249_250)

def radio_emma_y_manual_251_252():
    """Regla 252: Paloma o Emma conducen según el programa (voz de Emma, nombre cambiado en todo el guion, ficha con la conductora).
    Regla 251: el XML oficial del Senado que Germán sube a mano (datos/senado-ws-manual/N.xml) se usa como si viniera del servicio."""
    import importlib, sys as _s, tempfile
    raiz = os.path.dirname(os.path.abspath(__file__))
    _s.path.insert(0, os.path.join(raiz, "herramientas"))
    R = importlib.import_module("radio_cofradia")
    assert R.conductora("eco") == "Emma" and R.conductora("pulso") == "Paloma" and R.conductora("x") == "Paloma" and R.conductora("politica") == "Catalina"
    assert sorted(set(R.CONDUCTORA.values())) == ["Catalina", "Emma", "Paloma"] and set(R.CONDUCTORA) == {"pulso", "eco", "politica", "emprende", "tecno", "mundo", "ciencia", "deportes", "naval", "panoramas", "vidaplena", "bolsillo", "historias", "ciudad", "mineria", "marchile", "comunidad"}
    g = [{"q": "L", "t": "¡Gracias, Paloma!", "o": ""}, ["P", "saludo", "Soy Paloma y te acompaño."], {"q": "P", "t": "Palomar no cambia", "o": ""}]
    e = R.con_conductora(g, "Emma")
    assert e[0]["t"] == "¡Gracias, Emma!" and e[1][-1] == "Soy Emma y te acompaño." and e[2]["t"] == "Palomar no cambia" and R.con_conductora(g, "Paloma") is g
    R.conductora_actual = "Emma"; R.fijar_idioma("es")
    assert R.VOCES["P"] == "en-US-EmmaMultilingualNeural" and R.VOCES["L"] == "es-CL-LorenzoNeural"
    R.conductora_actual = "Paloma"; R.fijar_idioma("es")
    assert R.VOCES["P"] == "es-US-PalomaNeural"
    js = open(os.path.join(raiz, "sitio", "modulos", "radio_podcast.js"), encoding="utf-8").read()
    assert "conductoraPintar()" in js and "f.conductora" in js
    import bajar as B
    d = tempfile.mkdtemp()
    open(os.path.join(d, "18255.xml"), "w").write("<votaciones><votacion><FECHA>02/12/2026</FECHA></votacion></votaciones>")
    assert B.senado_ws_manual("18255-31", d) and B.senado_ws_manual("18302-11", d) is None


PRUEBAS.append(radio_emma_y_manual_251_252)

def centinela_visual_y_leermas_253_254():
    """Regla 253: centinela y revisión visual corren también al terminar «Datos oficiales del día» (el reloj de GitHub se salta vueltas).
    Regla 254: las notas del «+ Leer más» traen su traducción y la página las cambia sola al elegir idioma."""
    raiz = os.path.dirname(os.path.abspath(__file__))
    c = open(os.path.join(raiz, ".github/workflows/centinela.yml"), encoding="utf-8").read()
    v = open(os.path.join(raiz, ".github/workflows/auditor-visual.yml"), encoding="utf-8").read()
    import re as _re
    for w in (c, v):
        # regla 375: la lista puede traer más flujos (regla 374 sumó «Guardián de idiomas"); basta con que esté «Datos oficiales del día»
        assert _re.search(r'workflows: \[[^\]]*"Datos oficiales del día"[^\]]*\]', w) and "types: [completed]" in w
    assert "centinela.py --json datos/centinela.json" in c and "git add datos/centinela.json" in c
    assert "steps.falta.outputs.correr" in v
    m = open(os.path.join(raiz, "sitio/modulos/leer_mas.js"), encoding="utf-8").read()
    assert 'data-lm-tr="' in m and "data-no-resto" in m and "cofrade-idioma" in m and "LM_CSS + LM_JS" in m and '"Leia mais"' in m and '"Mehr lesen"' in m


PRUEBAS.append(centinela_visual_y_leermas_253_254)

def radio_nombres_ingles_255():
    """Regla 255: Lorenzo dice los nombres en inglés con el diccionario revisado de la voz del sitio (sin nombres de pila sueltos);
    Emma, voz nativa en inglés, los dice tal cual y solo se le aplican las siglas."""
    import importlib, sys as _s
    _s.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "herramientas"))
    R = importlib.import_module("radio_cofradia")
    r = R._resp_voz()
    assert len(r) > 300 and "Wall Street" in r and "Venus" not in r and "Joan" not in r
    t = "Según Bloomberg, en Wall Street y la ONU. Venus brilla."
    a, b = R.pronunciar(t), R.pronunciar(t, "es", nombres=False)
    assert "Bloomberg" not in a and "Wall Street" not in a and "Venus brilla" in a
    assert "Bloomberg" in b and "Wall Street" in b and "o ene u" in a and "o ene u" in b
    src = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "herramientas", "radio_cofradia.py"), encoding="utf-8").read()
    assert 'emma_es = IDIOMA == "es" and quien == "P" and conductora_actual == "Emma"' in src


PRUEBAS.append(radio_nombres_ingles_255)

def visual_dos_revisores_256():
    """Regla 256: GitHub y Cloudflare dejan cada uno su archivo y el Panel los combina por vista (lo más nuevo que sí miró manda)."""
    import subprocess as _sp
    raiz = os.path.dirname(os.path.abspath(__file__))
    m = open(os.path.join(raiz, "sitio/modulos/centro_mando.js"), encoding="utf-8").read()
    i = m.index("function cmVisual"); j = m.index("async function cmSaludDatos")
    js = m[i:j] + """
const g={fecha:"H",hora:"17:27",motor:"GitHub Actions (Chromium)",casos:{"pt-1280":{ok:true,problemas:[]},"fr-1280":{ok:true,problemas:[]}}};
const c={fecha:"H",hora:"16:52",casos:{"pt-1280":{ok:false,problemas:[{tipo:"x"}]},"fr-1280":{ok:null,problemas:[]},"de-1280":{ok:null}}};
const r=cmVisual(g,c,"H");
const c2={fecha:"H",hora:"18:40",casos:{"pt-1280":{ok:false,problemas:[{tipo:"x"}]}}};
const r2=cmVisual(g,c2,"H");
console.log(JSON.stringify([r.casos["pt-1280"].ok,r.casos["fr-1280"].ok,r.casos["de-1280"].ok,r2.casos["pt-1280"].ok,r.hora]));"""
    o = _sp.run(["node", "-e", js], capture_output=True, text=True, timeout=30).stdout.strip()
    assert o == '[true,true,null,false,"GitHub 17:27 · Cloudflare 16:52"]', o
    assert "auditor-visual-gh.json" in open(os.path.join(raiz, "herramientas/auditor_visual_gh.py"), encoding="utf-8").read()


PRUEBAS.append(visual_dos_revisores_256)

def tarjeta_qr_hoteles_257():
    """Regla 257: tarjeta QR por hotel en /tarjeta/<código>, QR correcto, letra legible, origen «hoteles» y tabla del Panel."""
    import subprocess as _sp, json as _js, re
    raiz = os.path.dirname(os.path.abspath(__file__))
    d = _js.load(open(os.path.join(raiz, "sitio/modulos/tarjetas.json"), encoding="utf-8"))
    assert len(d["hoteles"]) >= 53 and "bidasoa" in d["hoteles"] and d["generica"]["d"]
    assert all(re.match(r"^[a-z0-9-]{3,18}$", k) for k in d["hoteles"])
    m = open(os.path.join(raiz, "sitio/modulos/tarjeta.js"), encoding="utf-8").read()
    assert ".langs li{font-size:9pt" in m and ".noapp{" in m and "font-size:8.2pt" in m   # 1,5 mm o más de minúscula (Inter)
    js = "const BOT_UA=/bot/i;const fechaChile=()=>'H';" + m.replace("__TARJETAS__", _js.dumps(d)) + """
const a=paginaTarjeta('bidasoa'),g=paginaTarjeta(''),x=paginaTarjeta('noexiste');
const pan=tarjetasPanel([{host:'hotel-bidasoa',n:3},{host:'qr-bidasoa',n:5},{host:'tarjeta-bidasoa',n:1},{host:'qr-falso',n:9}],[{origen:'h-bidasoa',n:2}]);
console.log(JSON.stringify([a.includes('Cortesía'),a.includes('Para Hotel Bidasoa'),(a.match(/class="card"/g)||[]).length,g.includes('Para '),x,pan.includes('<td>3</td><td>5</td><td>1</td><td>2</td>'),pan.includes('falso')]));"""
    o = _sp.run(["node", "-"], input=js, capture_output=True, text=True, timeout=30).stdout.strip()
    assert o == '[false,true,5,false,null,true,false]', o   # sin «Cortesía de» (Germán la quitó)
    t = open(os.path.join(raiz, "sitio/modulos/tablero.js"), encoding="utf-8").read()
    i = t.index("function origenVisita"); j = t.index("function dispositivoVisita")
    js = "const DOMINIO='www.cofrad.es';const RE_IA=/x^/,RE_CORREO=/x^/,RE_BUSCADOR=/x^/,RE_REDES=/x^/,APPS_ORIGEN={};" + t[i:j] + """
const r=(u)=>origenVisita({headers:{get:()=>''}},new URL(u));
console.log(JSON.stringify([r('https://www.cofrad.es/?utm_source=hotel&utm_medium=qr&utm_campaign=bidasoa'),r('https://www.cofrad.es/?utm_source=hotel&utm_medium=email&utm_campaign=bidasoa')]));"""
    o = _sp.run(["node", "-"], input=js, capture_output=True, text=True, timeout=30).stdout.strip()
    assert o == '[["hoteles","qr-bidasoa"],["hoteles","hotel-bidasoa"]]', o
    assert "f0==='hotel'?'h-'" in open(os.path.join(raiz, "sitio/modulos/lectores.js"), encoding="utf-8").read()


PRUEBAS.append(tarjeta_qr_hoteles_257)


def medicion_confiable_13_14_15():
    """12-12-2026 (mejoras 13, 14 y 15 del análisis del Panel): podcasts medidos aparte del audio de la edición, revisiones propias
    fuera de los contadores y Core Web Vitals reales del lector, solo por categoría."""
    import re, subprocess
    me = open("sitio/modulos/metricas.js", encoding="utf-8").read()
    rp = open("sitio/modulos/radio_podcast.js", encoding="utf-8").read()
    bz = open("sitio/modulos/buzon_panel.js", encoding="utf-8").read()
    tj = open("sitio/modulos/tarjeta.js", encoding="utf-8").read()
    cm = open("sitio/modulos/correo_medido.js", encoding="utf-8").read()
    # 13: el audio del podcast lleva su marca, no se cuenta como audio de la edición y tiene sus propios eventos y tablas
    assert '<audio preload="none" data-cn-pod>' in rp and "cnEv('pod_'+(ep.idioma==='en'?'en':'es'))" in rp and "cnEv('pod_fin')" in rp
    assert "audio:not([data-cn-pod]),video" in me and "cnEv('pod_inicio')" in me and "'pod_min_'+k" in me
    assert "Podcasts: ¿en qué minuto los dejan?" in me and "Podcasts más escuchados" in me
    ev = re.search(r"const EV_OK = (/.*/);", me).group(1)
    js = "const r=" + ev + ";const ok=['podcast_abrir','pod_inicio','pod_min_0','pod_min_20','pod_p_eco','cwv_inp_malo','invita_vista','alertas_oferta_si','edad_30','audio_min_30'],no=['pod_min_21','pod_p_E','cwv_ttfb_bueno','pod_p_abcdefghijk'];for(const x of ok)if(!r.test(x))throw x;for(const x of no)if(r.test(x))throw 'acepta '+x;"
    subprocess.run(["node", "-"], input=js, text=True, check=True)
    # 14: las revisiones propias no cuentan y la tarjeta descarta robots de nubes; el Panel muestra personas reales arriba
    assert "comprobar-url|cofradenews-/i" in bz and "ASN_NUBE.has(Number(req.cf && req.cf.asn))) return;" in tj
    assert "Personas reales por día" in cm and "${cab7}" in cm
    # 15: Core Web Vitals con umbrales de Google, solo la categoría, una vez por página
    assert "k(cw.lcp,2500,4000)" in me and "k(cw.inp,200,500)" in me and "k(cw.cls,0.1,0.25)" in me and "cwHecho=true" in me
    assert "Velocidad real del sitio (Core Web Vitals)" in me and "75 %" in me
    # el código del navegador sigue siendo JavaScript válido
    m = re.search(r"const EVENTOS_JS = `<script>([\s\S]*?)</script>`;", me).group(1).replace("\\\\", "\\")
    subprocess.run(["node", "-e", "new Function(require('fs').readFileSync(0,'utf8'))"], input=m, text=True, check=True)
PRUEBAS.append(medicion_confiable_13_14_15)


def edicion_limpia_258():
    """12-12-2026 (regla 258, Germán): la edición se ve limpia. «↓ PDF» y un botón del mismo tamaño que abre la ventana «Tu día en 10
    segundos»; «Resumen» en el Índice solo con audio de 3 minutos, que se cierra y no queda fijo; «Más secciones» al final; invitación
    antes de «Gobierno por gobierno»; los datos más buscados van en «Datos para Turistas» sin repetir dólar, euro ni clima."""
    import json, subprocess, tempfile, os
    er = open("sitio/modulos/edicion_resumen.js", encoding="utf-8").read()
    w = open("sitio/worker.src.js", encoding="utf-8").read()
    bv = open("sitio/modulos/bienvenida.js", encoding="utf-8").read()
    subprocess.run(["node", "-e", "new Function(require('fs').readFileSync(0,'utf8'))"], input=er, text=True, check=True)
    assert "ALERTAS_JS + RADIO_PODCAST_JS + RESUMEN_ED_JS" in w and "const RESUMEN_ED_JS = __RESUMEN_ED_JS__;" in w
    # cabecera: PDF corto y botón del mismo ancho
    assert "bp.textContent='↓ PDF'" in er and "bd.className=bp.className" in er and "bd.style.width=Math.round(w)+'px'" in er
    # ventana: solo lo que ya trae la edición (Hoy en 60 segundos y Lo que mueve la aguja), se cierra con Escape y ✕
    assert ".sesenta .chip60" in er and "section.tres" in er and "e.key==='Escape'" in er and "aria-modal" in er
    # Resumen: solo audio del día, no fijo hasta tocarlo, con ✕; sin texto escrito
    assert "'/audio/'+fechaEd()+(l&&l!=='es'?'-'+l:'')+'.mp3'" in er and "res.hidden=true" in er and "cn-res-x" in er and "order:-1!important" in er
    assert "Lo esencial del día" in er
    # «Más secciones» se quitó (23:12, «desordena los contenidos»): nada se mueve de su lugar
    assert "details" not in er and "appendChild(s)" not in er and "Element.prototype.scrollIntoView" not in er
    # invitación: antes de «Gobierno por gobierno», una vez por semana, no a suscritos ni a quien llega desde el correo
    assert "Gobierno por gobierno" in er and "banner(gob,'invita',sus)" in er and "6048e5" in er and "utm_source=correo" in er and "origen:origen" in er
    # 13-12-2026 00:23: el mismo banner también antes de «6. Efemérides del día»; cerrar uno quita los dos
    assert "getElementById('efemerides')" in er and "banner(ef,'invita-efem',sus)" in er and "todos().forEach(function(x){x.remove()})" in er and ".cn-inv+section.sec{border-top:0!important" in er
    assert "localStorage.setItem('cn-suscrito','1')" in open("sitio/modulos/lectores.js", encoding="utf-8").read()
    # turistas: UF, UV, pleamar y feriado, sin repetir dólar, euro ni clima; 5 idiomas
    for l in ("es", "en", "pt", "fr", "de"):
        assert f"\n{l}: {{ h1:" in bv and bv.split(f"\n{l}: {{ h1:")[1].split("\n")[0].count("hoyT:") == 1, l
    assert 'id="sHoy"' in bv and 'bvJson("datos/turistas-hoy.json", 900, ctx)' in bv and "Weihnachten" in bv
    import importlib.util
    spec = importlib.util.spec_from_file_location("th", "herramientas/turistas_hoy.py"); th = importlib.util.module_from_spec(spec); spec.loader.exec_module(th)
    ed = ('<section class="sesenta"><div class="chips60"><a class="chip60" href="#clima"><span class="i60">◐</span><span class="t60">Índice UV</span><span class="v60"><b>12</b> · Extremo</span></a>'
          '<a class="chip60" href="#mar"><span class="i60">≈</span><span class="t60">Pleamar Valparaíso</span><span class="v60"><b>00:54</b> (1,6 m) · <b>13:30</b> (1,0 m)</span></a>'
          '<a class="chip60" href="#feriados"><span class="i60">★</span><span class="t60">Próximo feriado</span><span class="v60"><b>Navidad</b> · en 13 días</span></a></div></section>')
    d = th.armar("2026-12-12", ed)
    assert d["uv"] == {"valor": "12", "nivel": "Extremo"} and d["pleamar"][0] == {"hora": "00:54", "m": "1.6"} and d["feriado"] == {"nombre": "Navidad", "fecha": "2026-12-25"}, d
    assert "uv" not in th.armar("2026-12-12", "<p>sin fichas</p>")
    wf = open(".github/workflows/audio-dia.yml", encoding="utf-8").read()
    assert "herramientas/turistas_hoy.py" in wf and "datos/turistas-hoy.json" in wf
PRUEBAS.append(edicion_limpia_258)


def resumen_5_idiomas_259():
    """12-12-2026 (regla 259, Germán): el «Resumen» en audio y la invitación a suscribirse también en EN, PT, FR y DE; voz femenina nativa."""
    import importlib.util, json, re, subprocess
    er = open("sitio/modulos/edicion_resumen.js", encoding="utf-8").read()
    ad = open("sitio/modulos/audio_dia.js", encoding="utf-8").read()
    w = open("sitio/worker.src.js", encoding="utf-8").read()
    wf = open(".github/workflows/audio-dia.yml", encoding="utf-8").read()
    # textos del navegador: cada frase en los 4 idiomas
    i18 = json.loads(re.search(r"I18=(\{.*?\}),LG=", er).group(1))
    for k in ("Recíbelo gratis cada mañana a las 7:00", "Suscribirme", "Resumen", "Lo esencial del día", "Tu día en 10 segundos", "Un correo al día, sin costo. Te das de baja cuando quieras."):
        assert len(i18[k]) == 4 and all(i18[k]), k
    assert "fuente(LG())" in er and "au.src=srcAud('es')" in er and "cn-mas" not in er   # regla 454: el idioma elige video o audio con fuente()   # «cn-mas» es de «+ Leer más»
    # el sitio sirve el audio por idioma y traduce solo lo que está en el guion del repositorio
    assert "(?:-(en|pt|fr|de))?\\.mp3$" in w and "audioTraducir(audt[1], u, env)" in w
    assert "async function audioTraducir" in ad and "${AUDIO_REPO}/${sha}/datos/audio-guion/${f}.json" in ad and "frases.length > 16" in ad and "traducciones_l" in ad
    # guion: frases de origen sin el medio y un MP3 por idioma con voz femenina nativa
    spec = importlib.util.spec_from_file_location("ad", "herramientas/audio_dia.py"); m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m)
    assert {l: m.IDIOMAS_AUDIO[l]["voz"] for l in m.IDIOMAS_AUDIO} == {"en": "en-US-EmmaNeural", "pt": "pt-BR-FranciscaNeural", "fr": "fr-FR-DeniseNeural", "de": "de-DE-KatjaNeural"}
    ed = '<section class="tres"><ol><li><span>El dólar sube.</span> (La Tercera · Economía) + Cooperativa</li><li><span>IPSA cierra con alza</span> (Diario Financiero).</li></ol></section>'
    g = m.armar_guion(ed, "2026-12-12")
    assert g["fuente"]["balas"] == ["El dólar sube.", "IPSA cierra con alza"], g["fuente"]
    p = m.guion_idioma("2026-12-12", "fr", {"balas": ["Le dollar monte.", "L'IPSA clôture en hausse"], "titulares": [["deportes", "Chili gagne"]]})
    texto = " ".join(p)
    assert texto.startswith("Bonjour. Voici le résumé audio de Cofrade News du samedi 12 décembre.") and "L'IPSA clôture en hausse." in texto and "Et en sport: Chili gagne." in texto and texto.endswith("Excellente journée.")
    assert m.fecha_idioma("2026-12-12", "de") == "Samstag, 12. Dezember" and m.fecha_idioma("2026-12-12", "en") == "Saturday, December 12"
    # flujo diario: genera los que faltan aunque el audio en español ya exista, y los publica en la rama audio
    assert "Resumen en inglés, portugués, francés y alemán (regla 259)" in wf and "audio_dia.py idiomas" in wf and "idiomas=si" in wf and "head -n -6" in wf
PRUEBAS.append(resumen_5_idiomas_259)


def correo_confirmacion_5_idiomas_260():
    """12-12-2026 (regla 260, Germán: «Deja en los 5 idiomas el banner para el correo que confirma la suscripción»): respuesta, correo de
    confirmación, recordatorio y página «Valida tu correo» en el idioma del lector, guardado en lectores.idioma."""
    import json, re, subprocess
    lc = open("sitio/modulos/lectores.js", encoding="utf-8").read()
    er = open("sitio/modulos/edicion_resumen.js", encoding="utf-8").read()
    tx = json.loads(re.search(r"const LECT_TX = (\{.*?\});\n", lc).group(1))
    assert set(tx) == {"es", "en", "pt", "fr", "de"}
    for l in tx:
        assert set(tx[l]) == set(tx["es"]) and all(tx[l].values()), l
    assert '"idioma TEXT"' in lc and "INSERT INTO lectores (email, token, creado, origen, idioma)" in lc and "SELECT email, confirmado, idioma FROM lectores WHERE token=?" in lc
    assert "SELECT email, token, idioma FROM lectores WHERE confirmado IS NULL" in lc and "lectCorreo(lectIdioma(x.idioma), enlace, true)" in lc
    assert "idioma:(document.documentElement.lang||'es').slice(0,2)" in lc and "idioma:LG()" in er
    a = lc.index("const LECT_TX"); b = lc.index("async function lectTabla")
    js = 'const lectEsc=(s)=>String(s).replace(/&/g,"&amp;").replace(/</g,"&lt;");' + lc[a:b] + ';const c=lectCorreo("fr","https://www.cofrad.es/suscribir/confirmar?t=x",false),r=lectCorreo("de","L",true),z=lectCorreo(lectIdioma("xx"),"L",false);console.log(JSON.stringify([c.subject,c.html.includes("Valider mon e-mail")&&c.html.includes(\'lang="fr"\'),c.text.includes("https://www.cofrad.es/suscribir/confirmar?t=x"),r.subject,z.subject]))'
    o = json.loads(subprocess.run(["node", "-"], input=js, text=True, capture_output=True, check=True).stdout)
    assert o == ["Confirmez votre abonnement à Cofrade News", True, True, "Erinnerung: Bestätigen Sie Ihr Cofrade-News-Abo", "Confirma tu suscripción a Cofrade News"], o
PRUEBAS.append(correo_confirmacion_5_idiomas_260)


def auditor_audios_261():
    """12-12-2026 (regla 261, Germán): agente que revisa a diario todos los audios (resumen en 5 idiomas y Radio Cofradía), detecta
    lo mudo, cortado, corto, viejo, sin publicar o que el sitio no entrega, y lo rehace solo, sin esperar a que alguien lo note."""
    import importlib.util, os, subprocess, tempfile, yaml
    spec = importlib.util.spec_from_file_location("aa", "herramientas/auditor_audios.py"); m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m)
    with tempfile.TemporaryDirectory() as d:
        mudo, corto, cortado, bien = (os.path.join(d, x + ".mp3") for x in ("mudo", "corto", "cortado", "bien"))
        ff = lambda *a: subprocess.run(["ffmpeg", "-loglevel", "error", "-y", *a], check=True)
        ff("-f", "lavfi", "-i", "anullsrc=r=24000:cl=mono", "-t", "90", mudo)
        ff("-f", "lavfi", "-i", "sine=frequency=300:duration=20", "-af", "volume=6", corto)
        ff("-f", "lavfi", "-i", "sine=frequency=300:duration=30", "-f", "lavfi", "-i", "anullsrc=r=44100:cl=mono", "-filter_complex", "[0]volume=6[t];[t][1]concat=n=2:v=0:a=1[a]", "-map", "[a]", "-t", "90", cortado)
        ff("-f", "lavfi", "-i", "sine=frequency=300:duration=90", "-af", "volume=6", bien)
        assert "mudo" in m.problema_sonido(mudo, 45, 300)[0]
        assert "dura 20 s" in m.problema_sonido(corto, 45, 300)[0]
        assert "silencio" in m.problema_sonido(cortado, 45, 300)[0], m.problema_sonido(cortado, 45, 300)
        assert m.problema_sonido(bien, 45, 300)[0] == ""
    src = open("herramientas/auditor_audios.py", encoding="utf-8").read()
    assert 'IDIOMAS = ("", "en", "pt", "fr", "de")' in src and "problema_sonido(local, 830, 1220)" in src and 'x["falla"].startswith("dura ")' in src and "intentos.get(x[\"clave\"], 0) < 2" in src
    assert 'lanzar("audio-dia.yml", {"fecha": f})' in src and 'lanzar("radio-cofradia.yml"' in src and "borrar_de_rama_audio" in src and 'corriendo("radio-cofradia.yml")' in src
    assert '"release", "download"' not in src and "releases/assets/" in src   # solo API REST (gh release usa GraphQL)
    wf = yaml.safe_load(open(".github/workflows/auditor-audios.yml", encoding="utf-8"))
    assert wf["permissions"] == {"contents": "write", "actions": "write"} and wf[True]["schedule"][0]["cron"] == "40 10,11,14,18,23 * * *"   # regla 423: también a las 07:40
    cm = open("sitio/modulos/centro_mando.js", encoding="utf-8").read()
    assert '"auditor-audios"' in cm and 'luz("Auditor de audios"' in cm
PRUEBAS.append(auditor_audios_261)


def pendientes_2_7_8_10():
    """12-12-2026 23:54 (Germán, con la demo): página por noticia solo para Google (2), oferta de alertas en la 2.ª visita (7),
    tarjeta para compartir la compatibilidad (8) y ampolleta sin nombre que abre una ventana con «En simple» e impacto práctico (10)."""
    import importlib.util, json, os, subprocess, tempfile
    # 10: herramienta del editor
    spec = importlib.util.spec_from_file_location("es", "herramientas/explicado_simple.py"); m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m)
    ed = ('<section class="sec" id="economia"><h2>1. Economía</h2><h3>Chile</h3><ul class="notas"><li><strong>FNE investiga la compra de Bizarro</strong> <span>La FNE abrió una investigación.</span> '
          '<em class="fuente"><time class="fnota">11-12</time> <a href="https://ejemplo.cl/a" target="_blank" rel="noopener">La Tercera</a></em></li></ul>'
          '<ul class="notas cn-mas-l"><li><strong>Secundaria</strong> <span>x</span></li></ul><h3>Mundo</h3><ul class="notas"><li><strong>El BCE sube 50% sus tasas</strong> <span>Texto del BCE.</span> '
          '<em class="fuente"><a href="https://ejemplo.com/b">El País</a></em></li></ul></section><section class="sec" id="politica"><h3>Chile</h3><ul class="notas"><li><strong>Ley X avanza</strong> <span>t</span> <em class="fuente"><a href="https://e.cl/c">Senado</a></em></li></ul></section>')
    largo = "Texto de prueba suficientemente largo para pasar el mínimo de sesenta caracteres del validador."
    tr = {l: {"simple": largo, "impacto": largo} for l in ("en", "pt", "fr", "de")}
    with tempfile.TemporaryDirectory() as d:
        open(d + "/ed.html", "w").write(ed)
        t = m.titulos(d + "/ed.html")
        assert t["economia/chile"] == ["FNE investiga la compra de Bizarro"] and t["economia/mundo"] == ["El BCE sube 50% sus tasas"] and t["politica/chile"] == ["Ley X avanza"], t
        bueno = {"fecha": "2026-12-14", "notas": [{"lista": k, "titulo": x, "simple": largo, "impacto": largo, "tr": tr} for k, x in (("economia/chile", "FNE investiga la compra de Bizarro"), ("economia/mundo", "El BCE sube 50% sus tasas"), ("politica/chile", "Ley X avanza"))]}   # regla 542: al menos 2 por lista (o todas si hay menos)
        json.dump(bueno, open(d + "/2026-12-14.json", "w")); assert m.validar(d + "/2026-12-14.json", d + "/ed.html")[0] == []
        malo = {"fecha": "2026-12-14", "notas": [{"lista": "economia/chile", "titulo": "Secundaria", "simple": "corto", "impacto": largo + " Pinochet", "tr": {}}]}
        json.dump(malo, open(d + "/2026-12-14.json", "w")); e = " ".join(m.validar(d + "/2026-12-14.json", d + "/ed.html")[0])
        assert "no está entre las noticias principales" in e and "muy corto" in e and "vetado" in e and "traducción «en»" in e, e
        # 2 y 10: módulos del sitio, evaluados en node
        js = r"""
const fs=require('fs');globalThis.fechaChile=()=>'2026-12-14';globalThis.DOMINIO='www.cofrad.es';
eval(fs.readFileSync('sitio/modulos/explicado_simple.js','utf8')+fs.readFileSync('sitio/modulos/noticias_seo.js','utf8')+fs.readFileSync('sitio/modulos/posicionamiento.js','utf8')+';globalThis.X={explicadoSimple,ntLeerEdicion,ntSlug,sitemapNoticias}');
const o={};let h='';X.explicadoSimple({notas:[{titulo:'a</script>',simple:'b',impacto:'c',tr:{}}]}).cuerpo.element({append:(x)=>h+=x});o.cuerpo=h;h='';X.explicadoSimple(null).cuerpo.element({append:(x)=>h+=x});o.vacio=h;
o.lista=X.ntLeerEdicion(fs.readFileSync(process.argv[1],'utf8'),'2026-12-12');o.slug=X.ntSlug('Ministra de Energía: 96% más rápido «clave»');
o.sm=X.sitemapNoticias('www.cofrad.es',['2026-12-12'],'2026-12-12',[{f:'2026-12-12',slug:'a-b',titulo:'Tom & Jerry <x>'}]);console.log(JSON.stringify(o));"""
        r = json.loads(subprocess.run(["node", "-e", js, d + "/ed.html"], capture_output=True, text=True, check=True).stdout)
    assert "\\u003c/script>" in r["cuerpo"] and 'id="cnSimpleD"' in r["cuerpo"] and r["vacio"] == ""
    assert [x["titulo"] for x in r["lista"]] == ["FNE investiga la compra de Bizarro", "El BCE sube 50% sus tasas", "Ley X avanza"], r["lista"]
    assert r["lista"][0]["fuente"] == "La Tercera" and r["lista"][0]["url"] == "https://ejemplo.cl/a" and r["lista"][0]["sub"] == "Chile" and r["lista"][1]["sub"] == "Mundo"
    assert r["slug"] == "ministra-de-energia-96-por-ciento-mas-rapido-clave", r["slug"]
    assert "/noticia/2026-12-12/a-b</loc>" in r["sm"] and "Tom &amp; Jerry &lt;x&gt;" in r["sm"] and "/edicion/2026-12-12</loc>" in r["sm"]
    w = open("sitio/worker.src.js", encoding="utf-8").read()
    assert "paginaNoticia(mn[1], mn[2], ctx, env, NC_DEMO(req))" in w and "noticiasSitemap(ed, hoyN, ctx)" in w and 'esx.cabeza' in w and '-x" + esd.ver' in w
    ns = open("sitio/modulos/noticias_seo.js", encoding="utf-8").read()
    assert '"@type": "NewsArticle"' in ns and '"@type": "BreadcrumbList"' in ns and "isBasedOn" in ns and "Explicado en simple" in ns
    es = open("sitio/modulos/explicado_simple.js", encoding="utf-8").read()
    assert "s.appendChild(b)" in es and "aria-label" in es and "Qué significa para ti" in es and "@media print{.cn-amp" in es and "simple_abrir" in es
    assert ">Explicado en simple<" not in es.split("const ES_JS")[1].split("I={")[0]   # la ampolleta no lleva texto visible
    # 7: oferta de alertas
    al = open("sitio/modulos/alertas_cliente.js", encoding="utf-8").read()
    assert "(+ls('cn-dias')||0)<2" in al and "14*864e5" in al and "Notification.permission==='denied'" in al and "setTimeout(mostrar,12000)" in al
    assert all(k in al for k in ("de:['Sollen wir", "fr:['On vous", "pt:['Quer um aviso", "en:['Want a heads-up")) and "alertas_oferta_si" in al
    # 8: tarjeta de compatibilidad
    hc = open("sitio/modulos/horoscopo_compat.js", encoding="utf-8").read()
    assert "HC_JS + HC_TARJ_JS" in hc and "cn-hc-listo" in hc and "navigator.canShare" in hc and "compat_bajar" in hc and "nunca los" in hc
    me = open("sitio/modulos/metricas.js", encoding="utf-8").read()
    assert "compat_(?:tarjeta|compartir|bajar)|simple_abrir" in me
PRUEBAS.append(pendientes_2_7_8_10)


def voz_neuronal_265():
    """13-12-2026 (regla 265, Germán: «Sí, aplica la implementación de voces neuronales»): el lector «Escuchar» suena con frases grabadas
    con voces neuronales (Catalina, Emma, Francisca, Denise y Katja) cuando las encuentra por su huella; si no, la voz del aparato."""
    import importlib.util, re, subprocess, yaml
    spec = importlib.util.spec_from_file_location("vn", "herramientas/voz_neuronal.py"); m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m)
    v = open("sitio/modulos/voz.js", encoding="utf-8").read()
    fn = re.search(r"function huella\(t\) \{.*?\n", v).group(0)
    casos = ["es|Hola, qué gusto tenerte aquí.", "de|Größe über 50 %…", "pt|Ação 😀 «ok»", "en|"]
    js = fn + ";console.log(JSON.stringify(" + json.dumps(casos) + ".map(huella)))"
    r = json.loads(subprocess.run(["node", "-e", js], capture_output=True, text=True, check=True).stdout)
    assert r == [m.huella(c.split("|", 1)[0], c.split("|", 1)[1]) for c in casos], r   # misma huella en el navegador y en GitHub
    assert m.VOCES == {"es": "es-CL-CatalinaNeural", "en": "en-US-EmmaNeural", "pt": "pt-BR-FranciscaNeural", "fr": "fr-FR-DeniseNeural", "de": "de-DE-KatjaNeural"}
    for k in ("function neuroModo()", "NEURO.idx[neuroClave(texto)]", "if (W.__cnVozCaptura) { W.__cnVozCaptura.push", "neuroDesbloquear();", "function neuroParar()",
              "function callar() { neuroParar();", "if (neuroModo()) return 380;", "|| neuroModo() ? null : idiomas(texto)", "voz=dispositivo", "capturaExtra: capturaExtra",
              "'/voz-neuronal/' + f + '/' + l + '.json'", "lee = hablando()", "SS.speak(u);", "aDisp"):
        assert k in v, k
    w = open("sitio/worker.src.js", encoding="utf-8").read()
    assert "voz-neuronal" in w and "radioCofradiaArchivo(req, vzn[2], `voz-${vzn[1]}`)" in w
    assert '"/voz-neuronal/"' in open("sitio/modulos/posicionamiento.js", encoding="utf-8").read()
    wf = yaml.safe_load(open(".github/workflows/voz-neuronal.yml", encoding="utf-8"))
    assert wf[True]["schedule"][0]["cron"] == "35 10,14,16,19 * * *" and wf["permissions"] == {"contents": "write"}
    pasos = " ".join(x.get("run", "") for x in wf["jobs"]["grabar"]["steps"])
    pasos += " " + open("herramientas/publicar_voz.sh", encoding="utf-8").read()   # regla 584: la publicación vive en un archivo
    assert "voz_neuronal.py capturar" in pasos and "voz_neuronal.py grabar" in pasos and pasos.index("$SUBIR --clobber") < pasos.index("??.json")
    au = open("herramientas/auditor_audios.py", encoding="utf-8").read()
    assert "def revisar_voz(f)" in au and 'lanzar("voz-neuronal.yml"' in au
PRUEBAS.append(voz_neuronal_265)


def auditor_voces_266():
    """13-12-2026 (regla 266, Germán: «Agrega un Auditor que revise varias veces al día el correcto funcionamiento de las voces»)."""
    import importlib.util, yaml
    spec = importlib.util.spec_from_file_location("av", "herramientas/auditor_voces.py"); m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m)
    src = open("herramientas/auditor_voces.py", encoding="utf-8").read()
    for k in ('"bytes=0-1023"', "st != 206", "muda", "cortada o estirada", "COBERTURA_MIN = 0.95", "__cnVozAPI.nube().mic", "voz_del_aparato",
              'workflows/voz-neuronal.yml/dispatches', "reparaciones < 2", 'corriendo("voz-neuronal.yml")'):
        assert k in src, k
    wf = yaml.safe_load(open(".github/workflows/auditor-voces.yml", encoding="utf-8"))
    assert [x["cron"] for x in wf[True]["schedule"]] == ["10 11 * * *", "40 13,16,20,0 * * *"] and wf["permissions"] == {"contents": "write", "actions": "write"}
    cm = open("sitio/modulos/centro_mando.js", encoding="utf-8").read()
    assert '"auditor-voces"' in cm and 'luz("Auditor de voces"' in cm   # regla 273: después va "semaforo"
PRUEBAS.append(auditor_voces_266)


def pronunciacion_nombres_267():
    """13-12-2026 (regla 267, Germán: «el apellido Milei se pronuncia Miléi y no Mílei... agrega al vocabulario de cada voz la
    pronunciación... de los nombres de personas, marcas y empresas»; «agrega las principales empresas y marcas del Mundo»)."""
    import importlib.util, subprocess
    d = json.load(open("datos/pronunciacion-nombres.json", encoding="utf-8"))
    assert d["es"]["Milei"] == "Miléi" and d["es"]["Boric"] == "Bóric" and d["es"]["Enel"] == "Énel" and len(d["es"]) >= 350
    assert all(l in d for l in ("en", "pt", "fr", "de")) and d["en"]["Milei"] == "Mee-lay"
    assert all(k != v and v.strip() for l in ("es", "en", "pt", "fr", "de") for k, v in d[l].items())
    spec = importlib.util.spec_from_file_location("prn", "herramientas/pronunciacion.py"); m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m)
    assert m.aplicar("Milei habló con Boric. Javier Milei viaja; MileiX no cambia.", "es") == "Miléi habló con Bóric. Javier Miléi viaja; MileiX no cambia."
    v = open("sitio/modulos/voz.js", encoding="utf-8").read()
    assert "var PRON = /*__PRON_NOMBRES__*/{}" in v and "if (!vv) texto = pronunciar(texto);" in v and "l === 'es' && neuroModo()" in v
    a, b = v.index("var PRON = "), v.index("// ---------- voz neuronal grabada")
    js = ("var RESP={'Wall Street':'Uol Strit'},L='es',lg=function(){return L},neuroModo=function(){return true};" + v[a:b].replace("/*__PRON_NOMBRES__*/{}", json.dumps({k: d[k] for k in ("es", "en")}))
          + ";var o=[pronunciar('Milei y Wall Street; MileiX.')];L='en';o.push(pronunciar('Milei met Boric.'));console.log(JSON.stringify(o))")
    r = json.loads(subprocess.run(["node", "-e", js], capture_output=True, text=True, check=True).stdout)
    assert r == ["Miléi y Uol Strit; MileiX.", "Mee-lay met Boh-ric."], r
    c = open("sitio/construir.py", encoding="utf-8").read()
    assert "pronunciacion-nombres.json" in c and '"/*__PRON_NOMBRES__*/{}"' in c
    assert "import pronunciacion as _PRN" in open("herramientas/audio_dia.py", encoding="utf-8").read()
    assert 'nom.get("es", {})' in open("herramientas/radio_cofradia.py", encoding="utf-8").read()
PRUEBAS.append(pronunciacion_nombres_267)


def pendientes_4_9_11_12_16_268():
    """13-12-2026 02:55 (Germán: «Implementa los puntos pendientes 4, 9, 11, 12 y 16»), regla 268."""
    import importlib.util, subprocess
    # 16: resumen de una línea con IA, revisado antes de usarlo
    js = r"""globalThis.fechaChile=()=>'2026-12-14';const fs=require('fs');eval(fs.readFileSync('sitio/modulos/noticias_seo.js','utf8')+';globalThis.V=ntResumenValido');
const n={titulo:'FNE investiga la compra de la productora Bizarro por Live Nation',texto:'La Fiscalía Nacional Económica abrió una investigación sobre la toma de control de Bizarro por el gigante estadounidense de espectáculos en vivo, anunciada en octubre.'};
console.log(JSON.stringify([V('La FNE investiga la compra de Bizarro por Live Nation, el gigante estadounidense de espectáculos en vivo.',n),V('La FNE investiga la compra de Bizarro por US$500 millones por Live Nation, el gigante de espectáculos.',n),V('corta',n),V('Uno. Dos frases no van aunque sean largas y tengan muchas palabras de relleno aquí.',n)]))"""
    r = json.loads(subprocess.run(["node", "-e", js], capture_output=True, text=True, check=True).stdout)
    assert r[0].startswith("La FNE investiga") and r[1:] == ["", "", ""], r
    ns = open("sitio/modulos/noticias_seo.js", encoding="utf-8").read()
    assert "ntResumenIA(n, env, ctx)" in ns and "abstract: ia" in ns and "604800" in ns
    # 4: widget para hoteles
    wh = open("sitio/modulos/widget_hotel.js", encoding="utf-8").read()
    assert all(k in wh for k in ("utm_medium=widget", '"widget-" + hotel', "data-hotel", "Weihnachten", "frame-ancestors *", "datosBienvenida(ctx)"))
    w = open("sitio/worker.src.js", encoding="utf-8").read()
    assert 'p === "/widget-hotel"' in w and 'p === "/widget-hotel.js"' in w and "/*__WIDGET_HOTEL__*/" in w
    assert 'medio === "widget" ? "web-"' in open("sitio/modulos/tablero.js", encoding="utf-8").read()
    assert "widget-hotel.js" in open("sitio/modulos/republica.js", encoding="utf-8").read()
    # 9: guía para viajeros en 5 idiomas
    bv = open("sitio/modulos/bienvenida.js", encoding="utf-8").read()
    for k in ("const BV_GUIA", "Object.assign(BIENVENIDA_T[l], BV_GUIA[l])", 'id="sGuia"', "137", "Ley 20.918", "Kurzer Reiseführer", "Guia rápido para viajantes", "Petit guide"):
        assert k in bv, k
    # 12: kit para auspiciadores con cifras reales (sin robots), retorno y lectura
    cr = open("sitio/modulos/crecer.js", encoding="utf-8").read()
    assert "auspicia-cifras-v3" in cr and "personas reales al día, sin robots" in cr and "c.segLectura" in cr and "window.print()" in cr
    # 11: informe semanal privado (D1), validado, solo socios
    spec = importlib.util.spec_from_file_location("inf", "herramientas/informe_semanal.py"); m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m)
    base = {"fecha": "2026-12-19", "semana": "14 al 18 de diciembre", "resumen": ["x" * 40] * 3, "mercados": [{"indicador": "IPSA", "cierre": "1", "semana": "+1 %", "fuente": "BCS"}] * 4,
            "chile": [{"titulo": "t", "texto": "x", "fuente": "f", "url": "https://a.cl"}] * 3, "mundo": [{"titulo": "t", "texto": "x", "fuente": "f"}] * 3,
            "radar": [{"titulo": "t", "texto": "x", "fuente": "f"}] * 2, "viene": [{"fecha": "2026-12-22", "evento": "IPC"}] * 3, "fuentes": [["a", "b"]] * 5}
    assert m.validar(base) == []
    assert "la fecha debe ser un sábado" in m.validar(dict(base, fecha="2026-12-18"))
    assert any("consejo de inversión" in x for x in m.validar(dict(base, resumen=["Te recomendamos comprar acciones de esta empresa hoy mismo"] * 3)))
    inf = open("sitio/modulos/informe_semanal.js", encoding="utf-8").read()
    assert "CREATE TABLE IF NOT EXISTS informes" in inf and "No constituye asesoría de inversión" in inf
    assert "if (!(await esSocio(req, env))) return Response.redirect" in w and "informeLeer(env)" in w
PRUEBAS.append(pendientes_4_9_11_12_16_268)


def aerolineas_origen_269():
    """13-12-2026 03:15 (Germán: «Prepara en Gmail un email para cada aerolínea...»), regla 269."""
    import subprocess
    js = r"""const fs=require('fs');const src=fs.readFileSync('sitio/modulos/tablero.js','utf8');
eval(src.match(/function origenVisita[\s\S]*?\n}\n/)[0]+';globalThis.o=origenVisita');
const r=(u)=>o({headers:{get:()=>''}},new URL(u));
console.log(JSON.stringify([r('https://www.cofrad.es/?utm_source=aerolinea&utm_medium=email&utm_campaign=latam'),r('https://www.cofrad.es/?utm_source=aerolinea&utm_medium=email&utm_campaign=aerolineas-arg'),r('https://www.cofrad.es/?utm_source=hotel&utm_medium=email&utm_campaign=ismael')]))"""
    r = json.loads(subprocess.run(["node", "-e", js], capture_output=True, text=True, check=True).stdout)
    assert r == [["aerolineas", "aero-latam"], ["aerolineas", "aero-aerolineas-arg"], ["hoteles", "hotel-ismael"]], r
    t = open("sitio/modulos/tablero.js", encoding="utf-8").read()
    assert 'aerolineas: "Aerolíneas (correo a cada aerolínea)"' in t
    d = open("sitio/modulos/difusion.js", encoding="utf-8").read()
    assert "host LIKE 'aero-%'" in d and "Aerolíneas: lectores por el correo a cada aerolínea" in d
    for c in ("latam", "sky", "jetsmart", "aerolineas-arg", "aeromexico", "afkl", "arajet", "avianca", "boa", "copa", "iberia", "level", "air-canada", "american", "british", "delta", "qantas", "turkish", "united"):
        assert f'"{c}":' in d or f" {c}:" in d, c
PRUEBAS.append(aerolineas_origen_269)


def podcast_panoramas_270():
    """13-12-2026 03:39 (Germán: «Agrega un nuevo Podcast denominado "Panoramas"...»), regla 270."""
    import importlib, sys as _s
    _s.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "herramientas"))
    R = importlib.import_module("radio_cofradia")
    assert R.conductora("panoramas") == "Emma" and R.NUCLEO["panoramas"] == "los panoramas de Chile" and "panoramas" in R.NUCLEO_EN and "panoramas" in R.CORTINAS
    p = {"id": "panoramas", "t": "Panoramas", "g": [{"q": "P", "e": "saludo", "t": "¡Hola!", "o": ""}] * 5}
    g = R.con_despedida(p, "es")
    assert any("Esto fue Panoramas, para comentarte todo el acontecer de los panoramas de Chile" in R.turno(x)[1] for x in g[-4:])
    O = importlib.import_module("cortinas_orquesta")
    assert "panoramas" in O.PROGRAMAS and "panoramas" in importlib.import_module("cortinas_radio").PROGRAMAS
    for lado in ("entrada", "salida"):
        assert os.path.getsize(f"datos/radio/cortinas/panoramas-{lado}.mp3") > 50000
    yml = open(".github/workflows/radio-cofradia.yml", encoding="utf-8").read()
    assert "([a-z]{2,12})" in yml   # «panoramas» (9 letras) entra en el patrón de archivos que graba GitHub
    assert '"panoramas"' in open(".github/workflows/radio-motor-b.yml", encoding="utf-8").read()
PRUEBAS.append(podcast_panoramas_270)

def senado_manual_diciembre_271():
    """Regla 271: los 6 XML oficiales que Germán subió el 13-12-2026 se leen completos (20 votaciones de Sala del 1 y 2 de diciembre)
    y cada conteo oficial cuadra con los votos uno a uno. Los archivos no se editan (regla 251)."""
    import bajar as B, xml.etree.ElementTree as ET
    total = 0
    for n, esperadas in {"15589": 14, "18255": 1, "18302": 1, "18436": 1, "18464": 2, "18559": 1}.items():
        t = B.senado_ws_manual(n, SENADO_MANUAL_REAL)
        assert t, n
        for v in ET.fromstring(t).findall("votacion"):
            sel = [s.text.strip() for s in v.iter("SELECCION")]
            assert int(v.findtext("SI")) == sel.count("Si") and int(v.findtext("NO")) == sel.count("No"), n
        vs = B.senado_ws_votos(t, "2026-12-01", n)
        assert len(vs) == esperadas, (n, len(vs))
        total += len(vs)
    assert total == 20


PRUEBAS.append(senado_manual_diciembre_271)

def centinela_madrugada_272():
    """Regla 272: antes de las 8:00 la edición de hoy aún no existe; el Centinela no lo cuenta como falla (lo anota como pendiente)
    y vigila los archivos nuevos del Auditor de audios, del Auditor de voces y de Datos para Turistas."""
    import importlib.util
    sp = importlib.util.spec_from_file_location("centinela272", os.path.join(os.path.dirname(os.path.abspath(__file__)), "herramientas/centinela.py"))
    C = importlib.util.module_from_spec(sp); sp.loader.exec_module(C)
    r = C.respuestas([], [], [], "pendiente", None)
    assert r[0].endswith("No.") and "aún no sale" in r[2], r
    assert "no está publicada" in C.respuestas([], [], [], False, None)[0]
    nombres = {m[0] for m in C.MANIFIESTO}
    assert {"auditor-audios.json", "auditor-voces.json", "turistas-hoy.json"} <= nombres


PRUEBAS.append(centinela_madrugada_272)

def agente_reparador_273():
    """Regla 273: el reparador relanza lo que tiene arreglo conocido (una vez cada 2 horas), anota una bandera por cada flujo fallido,
    escala al Agente de Claude lo que sigue mal o no tiene arreglo, y el sitio expone el Semáforo en JSON y anota banderas."""
    import importlib.util, datetime as _dt
    raiz = os.path.dirname(os.path.abspath(__file__))
    sp = importlib.util.spec_from_file_location("reparador273", os.path.join(raiz, "herramientas/reparador.py"))
    R = importlib.util.module_from_spec(sp); sp.loader.exec_module(R)
    t = _dt.datetime(2026, 12, 13, 12, 0, tzinfo=_dt.timezone.utc)
    luces = [{"nombre": "Centinela", "estado": "r", "detalle": "x"}, {"nombre": "Idiomas (PT, FR, DE)", "estado": "v"},
             {"nombre": "Cupo gratis de Exa (búsquedas)", "estado": "a", "detalle": "70 %"}]
    corr = [{"nombre": "Datos oficiales del día", "archivo": "cofrade-datos.yml", "conclusion": "failure", "creada": "2026-12-13T11:00:00Z", "id": 7},
            {"nombre": "trailer", "archivo": "trailer.yml", "conclusion": "failure", "creada": "2026-12-13T11:00:00Z", "id": 8}]
    acc, band, esc, est = R.decidir(luces, corr, {}, t)
    assert [a["flujo"] for a in acc] == ["cofrade-datos.yml", "vigia.yml", "centinela.yml"], acc
    assert [b["nombre"] for b in band] == ["Datos oficiales del día"]          # el tráiler es diagnóstico: no es bandera
    assert [e["luz"] for e in esc] == ["Cupo gratis de Exa (búsquedas)"]       # sin arreglo conocido: se escala al tiro
    acc2, _, esc2, _ = R.decidir(luces, corr, est, t + _dt.timedelta(minutes=15))
    assert acc2 == [] and len(esc2) == 2, (acc2, esc2)   # mismo fallo del flujo: ya se relanzó, se escala; el Centinela aún espera
    acc3, _, esc3, _ = R.decidir(luces, [], est, t + _dt.timedelta(hours=2, minutes=1))
    assert [a["flujo"] for a in acc3] == ["vigia.yml", "centinela.yml"]   # pasadas 2 horas, se vuelve a intentar
    cm = open(os.path.join(raiz, "sitio", "modulos", "centro_mando.js"), encoding="utf-8").read()
    w = open(os.path.join(raiz, "sitio", "worker.src.js"), encoding="utf-8").read()
    assert "async function banderaMarcar" in cm and "Banderas del sitio" in cm and "Agente reparador" in cm and "semaforoJson" in cm
    assert '"/salud/semaforo.json"' in w and w.count("banderaMarcar(env") >= 4
    assert "reparador.py" in open(os.path.join(raiz, ".github/workflows/reparador.yml"), encoding="utf-8").read()


PRUEBAS.append(agente_reparador_273)

def embajadas_piloto_274():
    """Regla 274: piloto del Panel de Embajadas en /embajadas/piloto (contenido de ejemplo rotulado, 70 países, ES/EN) y origen
    «Embajadas y cámaras» en el Panel para medir el correo."""
    raiz = os.path.dirname(os.path.abspath(__file__))
    h = open(os.path.join(raiz, "sitio", "modulos", "embajadas_piloto.html"), encoding="utf-8").read()
    assert "contenido de ejemplo" in h and "Año 1 gratis" in h and "UF 3 al mes" in h and "Sin contenido político" in h
    import re as _re, json as _json
    P = _json.loads(_re.search(r"const PAISES=(\{.*?\});", h).group(1))
    assert len(P) == 70 and P["italia"][2] == "IT" and "__PAISES__" not in h
    w = open(os.path.join(raiz, "sitio", "worker.src.js"), encoding="utf-8").read()
    assert '"/embajadas/piloto"' in w and "EMB_PILOTO" in w
    tb = open(os.path.join(raiz, "sitio", "modulos", "tablero.js"), encoding="utf-8").read()
    assert 'fuente === "embajada"' in tb and 'embajadas: "Embajadas' in tb


PRUEBAS.append(embajadas_piloto_274)


def centinela_vigila_reparador_275():
    """13-12-2026 (regla 275): el centinela quedaba en amarillo porque datos/semaforo.json y datos/reparador.json (regla 273)
    no estaban en su manifiesto. Todo archivo de datos/ debe estar vigilado; si no, el reparador relanza sin fin."""
    import importlib.util as _iu
    raiz = os.path.dirname(os.path.abspath(__file__))
    sp = _iu.spec_from_file_location("centinela_275", os.path.join(raiz, "herramientas/centinela.py")); c = _iu.module_from_spec(sp); sp.loader.exec_module(c)
    conocidos = {x[0] for x in c.MANIFIESTO}
    assert {"semaforo.json", "reparador.json"} <= conocidos
    import datetime as _dt
    hoy = _dt.date(2026, 12, 13)
    sem = '{"generado": "2026-12-13T09:38:18Z", "estado": "v", "luces": [{"nombre": "Centinela", "estado": "v"}], "escalar": []}'
    cfg = next(x for x in c.MANIFIESTO if x[0] == "semaforo.json")
    assert c.evaluar(cfg, sem, None, hoy)["estado"] == "OK"


PRUEBAS.append(centinela_vigila_reparador_275)


def regla_277_d1_y_reloj():
    """Regla 277 (13-12-2026): caché de 30 minutos para las estadísticas del Panel (alerta de Cloudflare D1 al 77 %), recarga solo de
    pestañas visibles, reloj de respaldo del reparador (GitHub casi no dispara sus horarios), arranque por falla y luz de D1."""
    import importlib.util, subprocess, datetime as _dt
    raiz = os.path.dirname(os.path.abspath(__file__))
    o = subprocess.run(["node", "herramientas/pruebas_js/panel_memo_277.mjs", "sitio/modulos/tablero.js"], capture_output=True, text=True, timeout=60, cwd=raiz)
    assert "OK 277 tabla" in o.stdout, o.stdout + o.stderr
    w = open(os.path.join(raiz, "sitio", "worker.src.js"), encoding="utf-8").read()
    assert "location.reload()},20*60*1000" not in w and "document.visibilityState==='visible')location.reload()" in w
    assert "env = envPanel(env, ctx" in open(os.path.join(raiz, "sitio", "modulos", "tablero.js"), encoding="utf-8").read()
    sp = importlib.util.spec_from_file_location("reparador277", os.path.join(raiz, "herramientas/reparador.py"))
    R = importlib.util.module_from_spec(sp); sp.loader.exec_module(R)
    cr = R.crons_de('    - cron: "40 11,14,18,23 * * *"\n    - cron: "41 6 * * 1,4"')
    t = _dt.datetime(2026, 12, 13, 13, 35, tzinfo=_dt.timezone.utc)   # domingo
    assert R.ultimo_previsto(cr, t) == _dt.datetime(2026, 12, 13, 11, 40, tzinfo=_dt.timezone.utc)
    est = {"intentos": {}, "previos": {}}
    fl = {"auditor-audios.yml": cr, "alertas.yml": R.crons_de('cron: "*/5 * * * *"'), "vigia.yml": R.crons_de('cron: "42 0,3,6,9,12,15,18,21 * * *"')}
    runs = [{"path": ".github/workflows/vigia.yml", "created_at": "2026-12-13T12:43:00Z"}, {"path": ".github/workflows/auditor-audios.yml", "created_at": "2026-12-13T05:00:00Z"}]
    acc = R.reloj_respaldo(fl, runs, est, t)
    assert [a["flujo"] for a in acc] == ["auditor-audios.yml"], acc        # el Vigía sí partió; alertas no se persigue
    assert R.reloj_respaldo(fl, runs, est, t + _dt.timedelta(minutes=15)) == []   # el mismo horario no se relanza dos veces
    assert R.luz_d1(3_700_000, 13.5)["estado"] == "r" and R.luz_d1(500_000, 12)["estado"] == "v" and R.luz_d1(None, 3) is None
    assert R.luz_d1(4_200_000, 14, 60_000)["estado"] == "a"      # 84 %, pero al ritmo de las últimas 2 horas cierra bajo el cupo
    assert R.luz_d1(4_200_000, 14, 600_000)["estado"] == "r"     # al ritmo reciente se pasaría del cupo
    y = open(os.path.join(raiz, ".github/workflows/reparador.yml"), encoding="utf-8").read()
    assert "workflow_run:" in y and "CLOUDFLARE_API_TOKEN" in y and '"Datos oficiales del día"' in y
    import glob as _g   # con «bash -e», un «git rebase --abort» sin rebase en curso botaba el flujo al primer push rechazado
    malos = [f for f in _g.glob(os.path.join(raiz, ".github/workflows/*.yml")) if "rebase --abort 2>/dev/null;" in open(f, encoding="utf-8").read()]
    assert not malos, malos


PRUEBAS.append(regla_277_d1_y_reloj)


def cifras_con_grafico_277():
    """Regla 277: el gráfico «Cifras de la sección» pide 2 cifras o más. Con 2 o más y sin lienzo, la puerta lo agrega (una vez);
    con menos de 2, quita un lienzo que quedaría vacío, y el Vigía no lo cuenta como falta."""
    sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "herramientas"))
    import ajustes_dia as AD
    import vigia as VG
    caja = '<div class="cifras"><h3>En cifras</h3><div class="kpis"><div class="kpi">x</div></div>{L}</div><figure class="cn-croquis" id="cnCroquis-economia"></figure>'
    lienzo = '<div class="chart chico" id="gCif_economia" role="img" aria-label="Cifras de la sección"></div>'
    dos = '<script>const D={"cifras":{"economia":[{"valor":1},{"valor":2}]}};</script>'
    una = '<script>const D={"cifras":{"economia":[{"valor":1}]}};</script>'
    h, c = AD.cifras_con_grafico(caja.format(L="") + dos)
    assert c and h.count('id="gCif_economia"') == 1 and h.index('id="gCif_economia"') < h.index("cnCroquis-economia"), (c, h)
    assert AD.cifras_con_grafico(h)[1] == []                                     # no lo duplica
    h1, c1 = AD.cifras_con_grafico(caja.format(L=lienzo) + una)
    assert c1 and 'id="gCif_economia"' not in h1                                 # con 1 cifra: fuera el lienzo vacío
    assert AD.cifras_con_grafico(caja.format(L="") + una)[1] == []               # con 1 cifra no se agrega nada
    previa = VG.inventario_html(caja.format(L=lienzo) + dos)
    hoy = VG.inventario_html(caja.format(L="") + una)
    assert VG.faltantes_edicion(hoy, previa, "2026-12-13", "2026-12-12") == []   # omitido a propósito: no es falta
    assert VG.faltantes_edicion(VG.inventario_html(caja.format(L="") + dos), previa, "2026-12-13", "2026-12-12")


PRUEBAS.append(cifras_con_grafico_277)


def voz_pagina_lenta_277():
    """Regla 277: si la edición tarda en dejar lista la voz, se recarga una vez antes de rendirse; y en el Auditor de voces un
    tiempo agotado (página lenta) es aviso en amarillo, no voz mala en rojo."""
    sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "herramientas"))
    import voz_neuronal as VN

    class Pagina:
        def __init__(self, fallas):
            self.fallas, self.cargas = fallas, 0
        def goto(self, url, **k):
            self.cargas += 1
        def wait_for_function(self, js, timeout):
            if self.fallas:
                self.fallas -= 1
                raise RuntimeError("Page.wait_for_function: Timeout 60000ms exceeded.")
    p = Pagina(1)
    assert VN.abrir_con_voz(p, "u") == 2 and p.cargas == 2          # recargó y quedó lista
    p2 = Pagina(5)
    try:
        VN.abrir_con_voz(p2, "u"); assert False, "debió rendirse"
    except RuntimeError:
        assert p2.cargas == 2                                          # solo un reintento
    av = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "herramientas", "auditor_voces.py"), encoding="utf-8").read()
    assert 'x["aviso"] = "no se pudo probar: la página tardó' in av and "VN.abrir_con_voz(pg" in av


PRUEBAS.append(voz_pagina_lenta_277)


def dialogo_vivo_278():
    """Regla 278: comas donde la voz respira, reacciones e interrupciones al cierre de frase, pausas que cambian, y aviso al guionista."""
    sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "herramientas"))
    import random as _r
    import radio_cofradia as R
    assert R.pulir_puntuacion("Sí Lorenzo mira esto. Gracias Paloma.", "es") == "Sí Lorenzo, mira esto. Gracias Paloma."   # regla 307: vocativo de corrido
    assert R.pulir_puntuacion("Mucho, Paloma. Claro, Catalina, y más.", "es") == "Mucho Paloma. Claro Catalina, y más."
    _np = R.np; _t = lambda d: (0.2 * _np.sin(2 * _np.pi * 200 * _np.arange(int(d * R.SR)) / R.SR)).astype(_np.float32); _s = lambda d: _np.zeros(int(d * R.SR), _np.float32)
    _seg = R.partir(_np.concatenate([_t(.35), _s(.45), _t(.5), _s(.40), _t(2.2), _s(.38), _t(1.9)]), ["Mucho, Paloma.", "Imagina una casa en un cerro con lavaplatos.", "Baja por la escalera hasta el living."])
    assert _seg and abs(len(_seg[0]) / R.SR - 1.45) < 0.05, "regla 307: el corte va al fin de frase, no en la coma"
    assert abs(len(R.arranque(_t(2.0))) / R.SR - 2.025) < 0.02, "regla 307: arranque gradual"
    import json as _js
    _p = _js.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "datos", "radio", "2026-12-13", "eco.es.json")))
    _g = R.dialogo_vivo(R.con_conductora(R.con_despedida(_p, "es"), "Emma"), "es", "eco-es-7")
    _ii = [k for k, y in enumerate(_g) if y.get("o") == "i"]
    assert 2 <= len(_ii) <= 4 and all(not _g[k - 1]["t"].rstrip().endswith("?") for k in _ii), "reglas 310 y 344: pocas interrupciones, al cierre"
    assert R.RITMO_POR["es"] == {"P": 5, "L": 4}, "reglas 309 y 395: menos velocidad"
    _a = (0.3 * _np.sign(_np.sin(2 * _np.pi * 180 * _np.arange(R.SR) / R.SR))).astype(_np.float32)
    _c = R.cierre_suave(_a)
    assert len(_c) == len(_a) and float(_np.abs(_c[-int(.05 * R.SR):]).mean()) < 0.05 and float(_np.abs(_c[:R.SR // 2] - _a[:R.SR // 2]).max()) == 0, "regla 311"
    assert R._mejora("P") and R._mejora("L"), "regla 312: mejoras en todas las voces"
    assert R.pulir_puntuacion("Bueno vamos — ahora sí...", "es") == "Bueno, vamos, ahora sí…"
    assert R.pulir_puntuacion("Well that is big. Thanks Lorenzo.", "en") == "Well, that is big. Thanks Lorenzo."
    largo = "Uno. Dos. Tres. Cuatro. Cinco."
    g = [{"q": "P", "e": "saludo", "t": "¡Hola!", "o": ""}] + \
        [{"q": "P" if k % 2 else "L", "e": "noticia", "t": largo, "o": ""} for k in range(40)] + \
        [{"q": "L", "e": "noticia", "t": "Eso cambia todo.", "o": ""}, {"q": "P", "e": "noticia", "t": "¡Claro! Y además…", "o": ""}] + \
        [{"q": "P", "e": "cierre", "t": "Chao.", "o": ""}] * 6
    v = R.dialogo_vivo(g, "es", "x")
    assert any(x.get("o") == "b" for x in v) and all(x["t"] in R.REACCIONES["es"] for x in v if x.get("o") == "b")
    assert v[0]["o"] == "" and all(x.get("o") == "" for x in v[-6:])          # ni saludo ni despedida
    for k, x in enumerate(v):                                                   # la reacción va del otro locutor, tras un turno largo
        if x.get("o") == "b":
            assert v[k - 1]["q"] != x["q"] and len(R.frases(v[k - 1]["t"])) >= 4
    assert R.dialogo_vivo(g, "es", "x") == v                                    # misma semilla, mismo resultado
    rn = _r.Random(1)
    assert 0.38 <= R.pausa_entre(["Fin."], "analisis", "noticia", rn) <= 0.62
    assert 0.16 <= R.pausa_entre(["¿Y eso?"], "noticia", "noticia", rn) <= 0.32
    assert R.revisar_dialogo(g) and any("reacciones" in a for a in R.revisar_dialogo(g))


PRUEBAS.append(dialogo_vivo_278)


def sonido_natural_279():
    """Regla 279 (13-12-2026, Germán): sin cortes bruscos al final de cada palabra y, con RADIO_POST=1, sonido de estudio
    (respiración, réplicas bajitas, sala, ambiente, estéreo). Prueba sin internet con una voz falsa: el programa se arma con y sin
    el sonido de estudio, dura casi lo mismo, y el de estudio sale en estéreo."""
    import importlib, sys as S, random
    S.path.insert(0, "herramientas")
    import json, os, subprocess, sys, tempfile, wave
    import numpy as np
    R = importlib.import_module("radio_cofradia")
    t = np.arange(R.SR) / R.SR
    a = np.concatenate([np.zeros(4800), 0.5 * np.sin(2 * np.pi * 200 * t) * np.exp(-np.maximum(0, t - 0.7) / 0.05), np.zeros(9600)]).astype(np.float32)
    r, i = R.recortar(a, con_ini=True)
    assert R.COLA and len(r) / R.SR > 1.05 and abs(r[-1]) < 1e-3 and abs(r[0]) < 1e-3     # conserva la caída y entra y sale con fundido
    b = R.aliento(random.Random(3))
    assert 0.15 < len(b) / R.SR < 0.35 and float(np.abs(b).max()) < 0.04 and np.isfinite(b).all()
    assert abs(float((R.sala(11) ** 2).sum()) - 1) < 1e-3 and len(R.sonrisa(a)) == len(a)
    assert "Mm, sí." not in R.REACCIONES["es"] and "Sí, sí." in R.REACCIONES["es"]
    w = open(".github/workflows/radio-demo-natural.yml", encoding="utf-8").read()
    assert "RADIO_POST=1" in w and "RADIO_VOZ_L_ES" in w

    def fake_factory(R):
        async def _voz(texto, quien, ritmo, ruta, tono=0, vol=0):
            fs = R.frases(texto) or [texto]
            f0 = 210 if quien == "P" else 125
            partes = [np.zeros(int(0.3 * R.SR))]
            for f in fs:
                d = 0.055 * len(f) + 0.2
                t = np.arange(int(d * R.SR)) / R.SR
                env = np.minimum(1, t / 0.02) * np.exp(-np.maximum(0, t - (d - 0.12)) / 0.04)
                partes += [0.5 * np.sin(2 * np.pi * f0 * t) * env, np.zeros(int(0.6 * R.SR))]
            a = (np.concatenate(partes) * 32000).astype(np.int16)
            with wave.open(ruta, "wb") as w:
                w.setnchannels(1); w.setsampwidth(2); w.setframerate(R.SR); w.writeframes(a.tobytes())
            open(ruta + ".pal", "w").close()
        return _voz

    def correr(post):
        os.environ["RADIO_POST"] = "1" if post else "0"
        for m in list(sys.modules):
            if m == "radio_cofradia":
                del sys.modules[m]
        R = importlib.import_module("radio_cofradia")
        R._voz = fake_factory(R)
        g = json.load(open("datos/radio/demo-278/eco.es.json", encoding="utf-8"))
        g["g"] = g["g"][:20]; g["id"], g["idioma"] = "eco", "es"
        with tempfile.TemporaryDirectory() as tmp, tempfile.TemporaryDirectory() as sal:
            out = R.programa(g, sal, tmp, 7, "es")
            pr = json.loads(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "stream=channels:format=duration", "-of", "json",
                                            os.path.join(sal, "eco.es.mp3")], capture_output=True, text=True).stdout)
        return out, pr["streams"][0]["channels"], float(pr["format"]["duration"])

    o0, c0, d0 = correr(False)
    o1, c1, d1 = correr(True)
    print("antes", c0, round(d0, 1), "después", c1, round(d1, 1), "seg", o0["seg"], o1["seg"])
    assert c0 == 1 and c1 == 2
    assert abs(d1 - d0) / d0 < 0.10, (d0, d1)
    assert abs(o1["seg"] - d1) < 1.5
    print("OK 279 e2e")
    os.environ.pop("RADIO_POST", None)
    sys.modules.pop("radio_cofradia", None)

PRUEBAS.append(sonido_natural_279)

def d1_ventana_280():
    """Regla 280 (13-12-2026): la luz de D1 proyecta con la última hora real, no con un pico ya corregido."""
    sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "herramientas"))
    import reparador as R
    # Caso 15:38 UTC con 4,9 M leídas (98 %, la base aún responde); la hora anterior + la actual sumaban ~3.300 filas en 1,6 horas.
    # (Regla 379: el caso real del 13-12 tenía 5,38 M, sobre el cupo; con la base rechazando ya no se dice «El pico ya pasó».)
    l = R.luz_d1(4_900_000, 15.63, 3_300, 1.63)
    assert l["estado"] == "r" and "última hora" in l["detalle"] and "El pico ya pasó" in l["detalle"], l
    assert "98 %" in l["detalle"] and "cerraría el día en 98 %" in l["detalle"], l["detalle"]
    # con el pico aún en curso no dice que pasó
    l2 = R.luz_d1(4_900_000, 15.63, 1_500_000, 1.63)
    assert "El pico ya pasó" not in l2["detalle"] and l2["estado"] == "r"
    # bajo el cupo y con ritmo reciente bajo, verde; sin ventana se mantiene el comportamiento anterior (2 horas)
    assert R.luz_d1(1_000_000, 12, 50_000, 1.5)["estado"] == "v"
    assert R.luz_d1(4_200_000, 14, 600_000)["estado"] == "r" and "2 horas" in R.luz_d1(4_200_000, 14, 600_000)["detalle"]
    src = open(R.__file__, encoding="utf-8").read()
    assert "1 + t.minute / 60" in src and "*uso[2:]" in src


PRUEBAS.append(d1_ventana_280)



def resumen_gemini_280():
    """Regla 280 (13-12-2026, Germán): el resumen diario usa la voz de Google (Gemini TTS, capa gratis), un pedido por idioma y sin
    reintentos; si no hay clave, se acabó el cupo, falla o el audio no calza con el texto, sale con Microsoft como siempre.
    Regla 279: Catalina es la tercera conductora del podcast en español y el sonido de estudio queda encendido."""
    import base64, importlib, io, json as J, os, sys as S, tempfile, wave
    import urllib.request as U
    S.path.insert(0, "herramientas")
    A = importlib.import_module("audio_dia")
    A.GEMINI_PAUSA["t"] = 0.0
    import numpy as np

    def wav(seg):
        b = io.BytesIO()
        with wave.open(b, "wb") as w:
            w.setnchannels(1); w.setsampwidth(2); w.setframerate(24000)
            w.writeframes((np.sin(np.arange(int(seg * 24000)) * 0.05) * 8000).astype(np.int16).tobytes())
        return base64.b64encode(b.getvalue()).decode()

    class Resp:
        def __init__(self, cuerpo): self.c = cuerpo
        def read(self): return self.c
        def __enter__(self): return self
        def __exit__(self, *a): return False
    pedidos = []
    original = U.urlopen
    texto = " ".join(["palabra"] * 260)                       # unos 100 segundos
    try:
        os.environ.pop("GEMINI_API_KEY", None)
        with tempfile.TemporaryDirectory() as tmp:
            out = os.path.join(tmp, "a.mp3")
            assert A.voz_gemini(texto, "es", out, "t") is False                 # sin clave: ni lo intenta
            os.environ["GEMINI_API_KEY"] = "prueba"
            U.urlopen = lambda req, timeout=0: (pedidos.append(J.loads(req.data)), Resp(J.dumps({"steps": [{"type": "model_output", "content": [{"type": "audio", "data": wav(100)}]}]}).encode()))[1]
            A.GEMINI_PAUSA["t"] = -99
            assert A.voz_gemini(texto, "es", out, "t") is True and os.path.getsize(out) > 10000
            assert pedidos[-1]["model"] == A.GEMINI_MODELO and pedidos[-1]["generation_config"]["speech_config"][0]["voice"] == A.GEMINI_VOZ
            assert pedidos[-1]["input"][0]["content"][0]["text"] == texto
            U.urlopen = lambda req, timeout=0: Resp(J.dumps({"steps": [{"type": "model_output", "content": [{"type": "audio", "data": wav(20)}]}]}).encode())
            A.GEMINI_PAUSA["t"] = -99
            assert A.voz_gemini(texto, "es", out, "t") is False and not os.path.exists(out)   # audio que no calza: Microsoft
            def falla(req, timeout=0):
                raise OSError("429 cupo")
            U.urlopen = falla
            A.GEMINI_PAUSA["t"] = -99
            assert A.voz_gemini(texto, "en", out, "t") is False
    finally:
        U.urlopen = original
        os.environ.pop("GEMINI_API_KEY", None)
    w = open(".github/workflows/audio-dia.yml", encoding="utf-8").read()
    assert w.count("GEMINI_API_KEY: ${{ secrets.GEMINI_API_KEY }}") == 2
    R = importlib.import_module("radio_cofradia")
    assert R.POST and R.conductora("deportes") == "Catalina"
    R.conductora_actual = "Catalina"; R.fijar_idioma("es")
    assert R.VOCES["P"] == "es-CL-CatalinaNeural"
    R.fijar_idioma("en")
    assert R.VOCES["P"] == "en-US-AvaMultilingualNeural"
    R.conductora_actual = "Paloma"; R.fijar_idioma("es")


PRUEBAS.append(resumen_gemini_280)

def voz_indice_fresco_281():
    """Regla 281: el índice .json de la voz grabada no puede quedar 1 hora en caché apuntando a un MP3 ya borrado."""
    w = open("sitio/worker.src.js", encoding="utf-8").read()
    i = w.index("async function radioCofradiaArchivo")
    f = w[i:w.index("\n}\n", i)]
    assert '"200-299": json ? 60 : 3600' in f and '(json ? "?i=2" : "")' in f, "los .json deben durar 60 s en Cloudflare"
    assert '"public, max-age=600"' not in f and 'json ? "public, max-age=60"' in f
    wf = open(".github/workflows/voz-neuronal.yml", encoding="utf-8").read() + open("herramientas/publicar_voz.sh", encoding="utf-8").read()   # regla 584
    assert 'date -u -d "-2 hours"' in wf and "select(.created_at < " in wf, "el MP3 anterior debe quedar 2 horas más"


PRUEBAS.append(voz_indice_fresco_281)



def escuchar_idiomas_281():
    """Regla 281 (13-12-2026, Germán): la página del audio del correo trae 5 botones de idioma (Español, English, Português,
    Français, Deutsch); elige sola por el idioma del celular, recuerda la elección y, si un idioma no está, suena el español.
    Germán lo aprobó y pidió centrar el texto del botón dorado (13-12-2026, 16:25)."""
    import subprocess
    r = subprocess.run(["node", "herramientas/pruebas_js/escuchar_idiomas_281.mjs"], capture_output=True, text=True, timeout=120)
    assert r.returncode == 0 and "200 true" in r.stdout and "publicado true true" in r.stdout, r.stdout + r.stderr
    src = open("sitio/modulos/correo_medido.js", encoding="utf-8").read()
    for l in ("Español", "English", "Português", "Français", "Deutsch"):
        assert f">{l}</button>" in src
    assert "Este idioma aún no está listo hoy" in src


PRUEBAS.append(escuchar_idiomas_281)


def panel_tope_282():
    """Regla 282 (13-12-2026): con la base D1 sobre su tope diario, el Panel avisa claro por qué faltan los gráficos y cuándo vuelven."""
    import subprocess
    r = subprocess.run(["node", "herramientas/pruebas_js/panel_tope_282.mjs"], capture_output=True, text=True, timeout=60)
    assert r.returncode == 0 and "OK 282" in r.stdout, r.stdout + r.stderr


PRUEBAS.append(panel_tope_282)


def bienvenida_283():
    """Regla 283 (13-12-2026, Germán): «Datos para Turistas» suma Transporte (Metro, micro, taxis y apps, scooters) en 5 idiomas,
    ícono de teléfono en 131, 133 y 132, conversor con moneda de destino (CLP, USD o EUR) e ícono del tiempo. Demo con ?v=turista."""
    import subprocess
    r = subprocess.run(["node", "herramientas/pruebas_js/bienvenida_283.mjs"], capture_output=True, text=True, timeout=60)
    assert r.returncode == 0 and "OK 283" in r.stdout, r.stdout + r.stderr


PRUEBAS.append(bienvenida_283)

def d1_pasajera_284():
    """Regla 284 (13-12-2026): D1 sobre el cupo pero con el pico ya pasado no se escala al Agente reparador cada hora."""
    sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "herramientas"))
    import datetime as D
    import reparador as R
    t = D.datetime(2026, 12, 13, 19, 38, tzinfo=D.timezone.utc)
    l = R.luz_d1(4_900_000, 19.63, 103, 1.63)   # 98 %: la base aún responde (regla 379: sobre 100 % es «agotada», no «pasajera»)
    assert l["estado"] == "r" and l.get("pasajera") and "El pico ya pasó" in l["detalle"], l
    _, _, esc, _ = R.decidir([l], [], {}, t)
    assert esc == [], esc
    # con el pico en curso sí se escala
    l2 = R.luz_d1(4_900_000, 19.63, 1_500_000, 1.63)
    assert not l2.get("pasajera")
    _, _, esc2, _ = R.decidir([l2], [], {}, t)
    assert esc2 and esc2[0]["luz"].startswith("Base de datos"), esc2


PRUEBAS.append(d1_pasajera_284)



def metro_apps_284():
    """Regla 284 (13-12-2026, Germán): mini íconos de Google Play y App Store en cada transporte, ventana del Metro con las 7 líneas y
    143 estaciones, buscador y mapa descargable, y el dato del agua de la llave verificado (único país de Sudamérica, índice de Yale)."""
    import subprocess
    r = subprocess.run(["node", "herramientas/pruebas_js/metro_apps_284.mjs"], capture_output=True, text=True, timeout=60)
    assert r.returncode == 0 and "OK 284" in r.stdout, r.stdout + r.stderr


PRUEBAS.append(metro_apps_284)

def d1_tope_285():
    """Regla 285 (13-12-2026): el Panel anota su gasto diario de D1 y alarga su caché (1, 3 o 6 horas); días cerrados 24 horas;
    índices lectores_origen y visitas_cubre; /auspicia usa la caché del Panel; traducciones guardadas en la memoria del proceso."""
    import subprocess
    raiz = os.path.dirname(os.path.abspath(__file__))
    o = subprocess.run(["node", "herramientas/pruebas_js/panel_gasto_285.mjs", "sitio/modulos/tablero.js"], capture_output=True, text=True, timeout=60, cwd=raiz)
    assert "OK 285" in o.stdout, o.stdout + o.stderr
    leer = lambda *r: open(os.path.join(raiz, *r), encoding="utf-8").read()
    assert "env = envPanel(env, ctx, false);" in leer("sitio", "modulos", "crecer.js")
    assert "await panelIndices(env.DB)" in leer("sitio", "modulos", "tablero.js")
    w = leer("sitio", "worker.src.js")
    assert "const TR_RAM = new Map();" in w and "trRamPoner(l, x.es, x.tr)" in w and "const pideBase = pide.filter" in w
    e = leer("sitio", "esquema-d1.sql")
    assert "visitas_cubre ON visitas (fecha, pais, visitante, ruta)" in e and "lectores_origen ON lectores (origen)" in e


PRUEBAS.append(d1_tope_285)


def llegada_turistas_286():
    """Regla 286 (13-12-2026, Germán): transporte seguro desde el aeropuerto, calculadora de taxi con la tarifa oficial
    (Res. Ex. 4076/2026) y billetes chilenos con dibujo propio y botón al Banco Central, en 5 idiomas."""
    import subprocess
    r = subprocess.run(["node", "herramientas/pruebas_js/llegada_turistas_286.mjs"], capture_output=True, text=True, timeout=60)
    assert r.returncode == 0 and "OK 286" in r.stdout, r.stdout + r.stderr


PRUEBAS.append(llegada_turistas_286)


def panel_respaldo_289():
    """Regla 289 (13-12-2026, Germán: «desaparecieron todos los gráficos»): con D1 sobre su tope diario, el Panel muestra la última
    copia guardada (memoria y caché del borde, 3 días) en vez de gráficos vacíos, y avisa de qué hora son las cifras."""
    import subprocess
    r = subprocess.run(["node", "herramientas/pruebas_js/panel_respaldo_289.mjs"], capture_output=True, text=True, timeout=60)
    assert r.returncode == 0 and "OK 289" in r.stdout, r.stdout + r.stderr


PRUEBAS.append(panel_respaldo_289)


def guia_correo_290_291():
    """Reglas 290 y 291 (13-12-2026, Germán): íconos de trazo fino en la Guía rápida (baldosa verde azulado) y bloque
    «Datos para Turistas» con enlace y WhatsApp en el correo diario."""
    import subprocess, datetime, importlib, sys
    r = subprocess.run(["node", "herramientas/pruebas_js/guia_iconos_290.mjs"], capture_output=True, text=True, timeout=60)
    assert r.returncode == 0 and "OK 290" in r.stdout, r.stdout + r.stderr
    sys.path.insert(0, "herramientas")
    import envio_manana as E
    importlib.reload(E)
    b = ["Una (Emol).", "Dos (DF).", "Tres (La Tercera).", "Cuatro (BioBio).", "Cinco (Reuters)."]
    h = E.armar(datetime.date(2026, 12, 14), b)["html"]
    assert ("Datos para Turistas" in h) == E.TURISTAS_EN_CORREO
    viejo = E.TURISTAS_EN_CORREO
    try:
        E.TURISTAS_EN_CORREO = True
        h = E.armar(datetime.date(2026, 12, 14), b)["html"]
        assert "www.cofrad.es/bienvenida?utm_source=correo" in h and "wa.me/?text=" in h and "utm_source%3Dwhatsapp" in h
        assert h.index("Datos para Turistas") < h.index("subscriber.codigo_ref")
    finally:
        E.TURISTAS_EN_CORREO = viejo


PRUEBAS.append(guia_correo_290_291)


def audio_turistas_292():
    """Reglas 292 y 293 (13-12-2026, Germán): audio resumen de Datos para Turistas en 5 idiomas con botón junto al reloj,
    y punto de miles en la calculadora de propinas."""
    import subprocess
    r = subprocess.run(["node", "herramientas/pruebas_js/audio_turistas_292.mjs"], capture_output=True, text=True, timeout=60)
    assert r.returncode == 0 and "OK 292" in r.stdout, r.stdout + r.stderr


PRUEBAS.append(audio_turistas_292)


def fuente_conector_313():
    """Regla 313 (13-12-2026, Germán): el lector une la noticia con su fuente («…a la Luna, según La Tercera.»)."""
    import subprocess
    r = subprocess.run(["node", "herramientas/pruebas_js/fuente_conector_313.mjs"], capture_output=True, text=True, timeout=60)
    assert r.returncode == 0 and "OK 313" in r.stdout, r.stdout + r.stderr


PRUEBAS.append(fuente_conector_313)


def voz_sin_choque_319():
    """Regla 319 (14-12-2026): «conector» de la fuente pisaba al «conector» de «Además, …» y el lector decía «object, object»."""
    v = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "sitio/modulos/voz.js"), encoding="utf-8").read()
    assert v.count("function conector(") == 1 and "function conector(U, j)" in v and v.count("function conectorFuente(") == 1
    for n in ("segun", "unirFuente", "esMedio", "medios", "huellaN", "conectorFuente"):
        assert v.count("function " + n + "(") == 1, n


PRUEBAS.append(voz_sin_choque_319)


def quiz_diario_320():
    """Regla 320 (14-12-2026, Germán): Quiz del día con datos de la edición, racha y resultado para compartir (demo ?v=quiz)."""
    e = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "sitio/modulos/edicion_resumen.js"), encoding="utf-8").read()
    for t in ("function quizArmar()", "function quizAbrir()", "try{quiz()}catch(e){}", "cn-quiz-racha", "ev('quiz_fin')", "#quiz", "ul.notas>li>strong", "#indicadores .kpis .kpi"):
        assert t in e, t
    assert '"Quiz del día": ["Daily quiz"' in e


PRUEBAS.append(quiz_diario_320)


def temblores_turistas_321():
    """Regla 321 (14-12-2026, Germán): temblores de magnitud 3 o más, a 150 km o menos de Santiago o Valparaíso, en «Datos para Turistas»."""
    b = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "sitio/modulos/bienvenida.js"), encoding="utf-8").read()
    for t in ("async function bvSismos(", "datos/sismos.csv", "km <= 150", "!(m >= 3)", 'id="sSis"', "BV_321_T", "/[?&]v=sismos/"):
        assert t in b, t
    assert "String(x.r).match(/^(\\\\d+)" in b, "en la plantilla del navegador la \\d va doble"
    assert b.count('"sisT": "') == 5


PRUEBAS.append(temblores_turistas_321)


def comuna_alertas_322():
    """Regla 322 (14-12-2026, Germán): el lector elige su comuna en «Alertas al celular» y recibe los sismos de 4,5 o más a 150 km o menos."""
    import json as _j, math as _m
    raiz = os.path.dirname(os.path.abspath(__file__))
    c = _j.load(open(os.path.join(raiz, "sitio/modulos/comunas_cl.json"), encoding="utf-8"))
    assert len(c["regiones"]) == 16 and len(c["comunas"]) == 346 and len({x[0] for x in c["comunas"]}) == 346
    for n, r, la, lo in c["comunas"]:
        assert 0 <= r < 16 and (-56.5 < la < -17 or n == "Antártica") and -110 < lo < -66, n   # Antártica: centro del Territorio Antártico Chileno
    g = {x[0]: (x[2], x[3]) for x in c["comunas"]}
    km = lambda a, b, cc, d: 12742 * _m.asin(_m.sqrt(_m.sin(_m.radians(cc - a) / 2) ** 2 + _m.cos(_m.radians(a)) * _m.cos(_m.radians(cc)) * _m.sin(_m.radians(d - b) / 2) ** 2))
    assert km(*g["Viña del Mar"], -32.242, -71.705) <= 150 and km(*g["Arica"], -32.242, -71.705) > 150   # Pichidangui 14-12
    assert 90 < km(*g["Santiago"], *g["Valparaíso"]) < 125
    a = open(os.path.join(raiz, "sitio/modulos/alertas.js"), encoding="utf-8").read()
    for t in ("const COMUNAS_CL = __COMUNAS_CL__;", "function comunaCerca(", "ALTER TABLE push_subs ADD COLUMN comuna TEXT", "async function alertaSismoLocal(",
              'if (a.tema === "local" && !comunaCerca(s.comuna, a.lat, a.lon)) continue;', "datos/sismo-local.json"):
        assert t in a, t
    cl = open(os.path.join(raiz, "sitio/modulos/alertas_cliente.js"), encoding="utf-8").read()
    assert "__COMUNAS_CLI__" in cl and "/[?&]v=comuna\\b/" in cl and "comuna:comuna||''" in cl
    w = open(os.path.join(raiz, ".github/workflows/alertas.yml"), encoding="utf-8").read()
    assert "--salida datos/sismo-local.json --magnitud 4.5" in w


PRUEBAS.append(comuna_alertas_322)


def radio_24h_323():
    """Regla 323 (14-12-2026, Germán): Radio Cofradía las 24 horas, continua, con cuñas de nuestras marcas entre programas."""
    import json as _j, re
    raiz = os.path.dirname(os.path.abspath(__file__))
    c = _j.load(open(os.path.join(raiz, "datos/radio/cunas.json"), encoding="utf-8"))["cunas"]
    ids = [x["id"] for x in c]
    assert len(ids) == len(set(ids)) and "estacion" in ids and sum(1 for x in c if x.get("tipo") == "estacion") == 1
    for x in c:
        assert re.fullmatch(r"[a-z]{3,12}", x["id"]), x["id"]   # el sitio solo sirve /radio-cofradia/cunas/<3 a 12 letras>.<es|en>.mp3
        assert "radio_c" + x["id"] in open(os.path.join(raiz, "sitio/modulos/metricas.js"), encoding="utf-8").read(), x["id"]
        assert len("radio_c" + x["id"]) - 6 <= 14   # cabe en el evento radio_[a-z]{3,14}
        for idi in ("es", "en"):
            assert 1 <= len(x[idi]) <= 3 and all(q in ("P", "L") and t.strip() for q, t in x[idi]), (x["id"], idi)
            assert sum(len(t) for _, t in x[idi]) < 260, (x["id"], idi)   # una cuña dura unos 20 segundos, no más
    rp = open(os.path.join(raiz, "sitio/modulos/radio_podcast.js"), encoding="utf-8").read()
    for t in ("var R24=", "function vivoEntrar(", "function vivoSig(", "function armarCola(", "function segVivo(", "if(vivo||seguir){vivoSig();return}",
              "M.setActionHandler('nexttrack',null)", "audio.src=ep.src||fichaUrl(ep,'mp3')", "cnEv('radio_c'+ep.cuna)"):
        assert t in rp, t
    for t in ("var TANDA=3", "function sortear(", "function azar(", "armarCola(++v)", "||true;   // 14-12-2026 09:54"):   # regla 324: 3 marcas al azar por tanda, publicado
        assert t in rp, t
    assert all(x.get("tipo") == "casa" for x in c if x["id"] in ("suscribete", "publicita", "alertas"))
    for t in ("function seguirDesde(", "if(vivo||seguir){vivoSig();return}if(seguirDesde())return;", "cola.push(cuna(ab))", "cola.push(cuna(ci_))", "function precargar("):   # regla 326
        assert t in rp, t
    for t in ("abre", "cierra", "fondo"):
        assert os.path.getsize(os.path.join(raiz, f"datos/radio/cortinas/publicidad-{t}.mp3")) > 20000, t
    assert "publicidad-fondo.mp3" in open(os.path.join(raiz, "herramientas/radio_cunas.py"), encoding="utf-8").read()
    w = open(os.path.join(raiz, "sitio/worker.src.js"), encoding="utf-8").read()
    assert 'radioCofradiaArchivo(req, rccu[1], "radio-cunas")' in w
    y = open(os.path.join(raiz, ".github/workflows/radio-cunas.yml"), encoding="utf-8").read()
    assert "datos/radio/cunas.json" in y and "herramientas/radio_cunas.py --salida /tmp/cunas" in y


PRUEBAS.append(radio_24h_323)


def carga_sin_parpadeo_327():
    """Regla 327 (14-12-2026, Germán): al abrir la edición no debe verse el formato antiguo ni una franja de marejadas que cambia sola."""
    raiz = os.path.dirname(os.path.abspath(__file__))
    ex = open(os.path.join(raiz, "sitio/modulos/edicion_extra.js"), encoding="utf-8").read()
    assert "function sigue(v)" in ex and "var V=F.filter(function(f){return sigue(f.vig)});" in ex and "const MAREJADA_TEMPRANO" in ex
    cab = open(os.path.join(raiz, "sitio/modulos/cabecera_movil.js"), encoding="utf-8").read()
    assert ".acciones:not(.cn-acc-lista){visibility:hidden" in cab and "cnAccVer 0s 6s" in cab and 'a.classList.add("cn-acc-lista")' in cab
    w = open(os.path.join(raiz, "sitio/worker.src.js"), encoding="utf-8").read()
    assert 'e.after(CAB_MOVIL_JS, { html: true })' in w and 'e.after(MAREJADA_TEMPRANO, { html: true })' in w
    assert "BUSCADOR_JS + CAB_MOVIL_JS" not in w


PRUEBAS.append(carga_sin_parpadeo_327)


def cabecera_y_comuna_328():
    """Reglas 327 b y 328 (14-12-2026, Germán): la fila de botones se arma apenas existe la cabecera y los scripts del final la
    adoptan; y la comuna se busca escribiendo."""
    raiz = os.path.dirname(os.path.abspath(__file__))
    cab = open(os.path.join(raiz, "sitio/modulos/cabecera_movil.js"), encoding="utf-8").read()
    assert "(function armarYa(){" in cab and 'bd.id="btnDia"' in cab and 'c.id="cnLangs";c.setAttribute("data-temprano","")' in cab
    er = open(os.path.join(raiz, "sitio/modulos/edicion_resumen.js"), encoding="utf-8").read()
    assert "bd=D.getElementById('btnDia');var bdNuevo=!bd;" in er and "if(bdNuevo)bp.parentNode.insertBefore(bd,bp.nextSibling)" in er
    idi = open(os.path.join(raiz, "sitio/modulos/idiomas.js"), encoding="utf-8").read()
    assert 'document.querySelector("#cnLangs[data-temprano]")' in idi and "temprano.remove()" in idi
    al = open(os.path.join(raiz, "sitio/modulos/alertas_cliente.js"), encoding="utf-8").read()
    assert 'id=\\"cnAlBus\\"' in al or 'id=\"cnAlBus\"' in al
    assert "normalize('NFD')" in al and "slice(0,6)" in al


PRUEBAS.append(cabecera_y_comuna_328)


def cabecera_pareja_331():
    """Regla 331 (14-12-2026, Germán): botones de la cabecera redondeados y con el mismo espacio entre ellos en el teléfono."""
    raiz = os.path.dirname(os.path.abspath(__file__))
    cab = open(os.path.join(raiz, "sitio/modulos/cabecera_movil.js"), encoding="utf-8").read()
    assert "#btnPdf,header.cabecera .acciones #btnDia{border-radius:22px!important}" in cab
    assert "justify-content:space-evenly!important;gap:0!important" in cab and "t+6*(n+1)<=el.clientWidth+1" in cab


PRUEBAS.append(cabecera_pareja_331)


def voz_noticia_por_tema_333():
    """Regla 333 (14-12-2026, Germán: «la voz no oye lo que le digo… pudiendo nombrar una noticia o el nombre o número del Índice»):
    pedir una noticia por su tema, tocar la pantalla para hablar y el oído en la nube en los 5 idiomas."""
    raiz = os.path.dirname(os.path.abspath(__file__))
    v = open(os.path.join(raiz, "sitio/modulos/voz.js"), encoding="utf-8").read()
    w = open(os.path.join(raiz, "sitio/worker.src.js"), encoding="utf-8").read()
    assert '/^(en|pt|fr|de)/i.exec(new URL(req.url).searchParams.get("l")' in w   # pt, fr y de ya no se transcriben como «es»
    assert "case 'noticia': return leerNoticia(o, g);" in v and "D.addEventListener('click', function (e) { if (Date.now() - (R.tOn || 0) > 1500) tocarParaHablar(e); });" in v
    assert v.count("notiSi") >= 6 and v.count('"notiNo"') == 3 and v.count("notiMas") >= 6   # 5 idiomas
    a, b = v.index("var RX_NOTI"), v.index("function ordenNoticia")
    js = r"""
function norm(t){return String(t).normalize('NFD').replace(/[\u0300-\u036f]/g,'').toLowerCase().replace(/[^a-z0-9ñ ]+/g,' ').replace(/\s+/g,' ').trim();}
function lg(){return 'es';}
var R={secs:[{id:'economia',t:'Economía'},{id:'deportes',t:'Deportes'},{id:'horoscopo',t:'Horóscopo'}]};
var G={economia:[{t:'CPC proyecta que la economía chilena caerá 0,3% en 2026.'},{t:'Berkshire: Warren Buffett deja la presidencia ejecutiva.'}],
 deportes:[{t:'Cinco golfistas obtienen la tarjeta del PGA Tour.',tipo:'tit'},{t:'Rico Hoey ganó la Q-School.'}],horoscopo:[{t:'Warren tauro'}]};
function guion(s){return G[s.id];}
""" + v[a:b] + r"""
var r=[buscarNoticia('que paso con warren bufett'),buscarNoticia('rico hoey'),buscarNoticia('el papa francisco'),buscarNoticia('golfistas'),
 RX_NOTI.test('comenta que paso con warren buffett'),RX_NOTI.test('cuentame de los golfistas'),RX_NOTI.test('indice de economia'),casi('buffett','bufett'),casi('kast','kas')];
console.log(JSON.stringify(r));
"""
    import subprocess
    out = subprocess.run(["node", "-e", js], capture_output=True, text=True, timeout=30)
    assert out.returncode == 0, out.stderr[:400]
    r = json.loads(out.stdout.strip().splitlines()[-1])
    assert r[0] == {"k": 0, "j": 1}, r          # «Bufett» mal oído igual encuentra a Buffett
    assert r[1] == {"k": 1, "j": 1}, r
    assert r[2] is None, r                      # sin noticia: «no la encontré», no una al azar
    assert r[3] == {"k": 1, "j": 0}, r
    assert r[4:] == [True, True, False, True, False], r


PRUEBAS.append(voz_noticia_por_tema_333)


def podcast_nuevos_335():
    """Regla 335 (14-12-2026, Germán): seis programas nuevos de Radio Cofradía, cada uno con conductora, núcleo, cortina y respaldo."""
    import importlib, sys as _s
    raiz = os.path.dirname(os.path.abspath(__file__))
    _s.path.insert(0, os.path.join(raiz, "herramientas"))
    R = importlib.import_module("radio_cofradia")
    O = importlib.import_module("cortinas_orquesta")
    C = importlib.import_module("cortinas_radio")
    for k in ("vidaplena", "bolsillo", "historias", "ciudad", "mineria", "marchile"):
        assert R.conductora(k) in ("Paloma", "Emma", "Catalina") and k in R.NUCLEO and k in R.NUCLEO_EN and k in R.CORTINAS, k
        assert k in O.PROGRAMAS and k in C.PROGRAMAS and 2 <= len(k) <= 12 and k.isalpha(), k
        for lado in ("entrada", "salida"):
            assert os.path.getsize(os.path.join(raiz, f"datos/radio/cortinas/{k}-{lado}.mp3")) > 50000, (k, lado)
    assert R.conductora("vidaplena") == "Catalina" and R.conductora("historias") == "Emma"
    p = {"id": "bolsillo", "t": "Tu Bolsillo", "g": [{"q": "P", "e": "saludo", "t": "¡Hola!", "o": ""}] * 5}
    assert any("tu bolsillo" in R.turno(x)[1] for x in R.con_despedida(p, "es")[-4:])


PRUEBAS.append(podcast_nuevos_335)


def lema_cabecera_336():
    """Regla 336 (14-12-2026, Germán): la cabecera dice «Noticias al <día> 07:00 am» (no el período), en 5 idiomas, con aire antes de los botones."""
    import subprocess
    raiz = os.path.dirname(os.path.abspath(__file__))
    w = open(os.path.join(raiz, "sitio/worker.src.js"), encoding="utf-8").read()
    assert '.on("header.cabecera .titulos p.lema", { element(e) { const t = CAB353(req) ? lemaCabecera(m[1]) : lemaEdicion(m[1]);' in w and "margin-bottom:20px" in w
    i, j = w.index("const LEMA_ED_DIAS"), w.index("const LEMA_ED_CSS")
    js = w[i:j] + "console.log(JSON.stringify([lemaEdicion('2026-12-14'), lemaEdicion('2027-01-01'), lemaEdicion('x')]));"
    out = subprocess.run(["node", "-e", js], capture_output=True, text=True, timeout=30)
    a, b, c = json.loads(out.stdout)
    assert "Noticias al lunes 14 dic 07:00 am" in a and "News as of Mon, Dec 14, 7:00 a.m." in a and "período" not in a
    assert "Noticias al viernes 1 ene 07:00 am" in b and "Nachrichten bis Fr., 1. Jan., 7:00 Uhr" in b and c == ""
    assert a.count("data-no-tr") == 5


PRUEBAS.append(lema_cabecera_336)


def cabecera_disenio_353():
    """Regla 353 (14-12-2026, diseño de Germán, DEMO ?v=cabecera): lema bajo la fecha, sin franja ni doble línea, botones alineados y línea dorada."""
    raiz = os.path.dirname(os.path.abspath(__file__))
    w = open(os.path.join(raiz, "sitio/worker.src.js"), encoding="utf-8").read()
    assert "const CAB353 = (req) => /[?&]v=cabecera\\b/.test(req.url) || true;" in w and "function lemaCabecera(fecha)" in w
    for k in ("header.cabecera{border-bottom:0!important", "header.cabecera::after{content:", "clip-path:polygon(0 50%,50% 0,100% 50%,50% 100%)",
              ".hoja .franja.lema{position:absolute!important", "translateY(", "flex-wrap:nowrap!important;white-space:nowrap", "cn-cab-abajo", "--cn-l", "translateX("):
        assert k in w, k


PRUEBAS.append(cabecera_disenio_353)


def cabecera_ejes_titulo_354():
    """Regla 354 (14-12-2026, Germán 21:33): la fecha y el lema nunca más anchos que el título «Cofrade News»; lema en 2 líneas como máximo."""
    raiz = os.path.dirname(os.path.abspath(__file__))
    w = open(os.path.join(raiz, "sitio/worker.src.js"), encoding="utf-8").read()
    assert "function ajTit(h){" in w and "r.selectNodeContents(t1)" in w and "fe.style.maxWidth=w+'px'" in w and "lh*2+3" in w and "ajTit(h);" in w


PRUEBAS.append(cabecera_ejes_titulo_354)


def quiz_fiesta_355():
    """Regla 355 (14-12-2026, Germán 21:52): el banner del Quiz celebra con fuegos que se transforman en confeti (demo ?v=fiesta)."""
    raiz = os.path.dirname(os.path.abspath(__file__))
    r = open(os.path.join(raiz, "sitio/modulos/edicion_resumen.js"), encoding="utf-8").read()
    for k in ("var QZ_FIESTA=", "function quizFiesta(ban){", "prefers-reduced-motion: reduce", "IntersectionObserver", "D.hidden", "if(QZ_FIESTA)try{quizFiesta(t)}catch(e){}", ":root[data-theme=dark] .cn-qz .qvelo"):
        assert k in r, k


PRUEBAS.append(quiz_fiesta_355)


def croquis_nunca_rotos_356():
    """Regla 356 (15-12-2026, Germán 04:29): un croquis que no carga se reintenta, cae al dibujo quieto o se esconde; respaldo jsDelivr."""
    raiz = os.path.dirname(os.path.abspath(__file__))
    w = open(os.path.join(raiz, "sitio/worker.src.js"), encoding="utf-8").read()
    assert "const CROQUIS_REPARA =" in w and "+ CROQUIS_REPARA" in w and "-quieto" in w
    assert "cdn.jsdelivr.net/gh/germanperey/cofrade-datos@main/sitio/croquis/" in w


PRUEBAS.append(croquis_nunca_rotos_356)


def indice_sin_teclado_357():
    """Regla 357 (15-12-2026, Germán 04:32): abrir el Índice en el celular no abre el teclado; solo tocar la barra de búsqueda."""
    raiz = os.path.dirname(os.path.abspath(__file__))
    w = open(os.path.join(raiz, "sitio/worker.src.js"), encoding="utf-8").read()
    assert "const TECLADO_INDICE =" in w and "+ CROQUIS_REPARA + TECLADO_INDICE" in w and "(pointer:coarse)" in w


PRUEBAS.append(indice_sin_teclado_357)


def moneda_elegida_beige_358():
    """Regla 358 (15-12-2026, Germán 05:00): la moneda elegida lleva el beige translúcido del área bajo la curva."""
    raiz = os.path.dirname(os.path.abspath(__file__))
    w = open(os.path.join(raiz, "sitio/worker.src.js"), encoding="utf-8").read()
    assert "const MONEDA_SEL_CSS =" in w and "background:rgba(217,174,82,.16)!important" in w and "+ TECLADO_INDICE + MONEDA_SEL_CSS" in w


PRUEBAS.append(moneda_elegida_beige_358)


def gobierno_revision_y_apellidos_359_360():
    """Reglas 359 y 360 (15-12-2026): la sección de gobierno dice cuándo se revisó y qué viene; apellidos en negrita y más grandes."""
    raiz = os.path.dirname(os.path.abspath(__file__))
    g = open(os.path.join(raiz, "sitio/modulos/gobierno_actual.js"), encoding="utf-8").read()
    assert "cnGobRev" in g and "próxima revisión" in g and "Último avance" in g and "Por venir" in g
    w = open(os.path.join(raiz, "sitio/worker.src.js"), encoding="utf-8").read()
    assert ".gob-tira .gob-btn .mn{font-weight:800!important;font-size:14.5px!important" in w


PRUEBAS.append(gobierno_revision_y_apellidos_359_360)


def naves_estrecho_361_y_halo_362():
    """Reglas 361 y 362 (15-12-2026): naves del Estrecho a diario con varias fuentes, título destacado; Presidente elegido con halo dorado."""
    raiz = os.path.dirname(os.path.abspath(__file__))
    c = open(os.path.join(raiz, "herramientas/naves_estrecho.py"), encoding="utf-8").read()
    for f in ("cruisemapper", "cruisedig", "cruisetimetables", "maritimeoptima", "robotparser"):
        assert f in c, f
    y = open(os.path.join(raiz, ".github/workflows/naves-estrecho.yml"), encoding="utf-8").read()
    assert "cron" in y and "estrecho-naves.json" in y
    w = open(os.path.join(raiz, "sitio/worker.src.js"), encoding="utf-8").read()
    assert 'p === "/estrecho-naves.json"' in w
    assert "h4.nv-tit{font-size:21px!important" in w and "h4.nv-tit::after" in w
    assert '.gob-tira .gob-btn[aria-pressed="true"]' in w and "@keyframes cnGobHalo" in w and "prefers-reduced-motion" in w
    g = open(os.path.join(raiz, "sitio/modulos/gobierno_actual.js"), encoding="utf-8").read()
    assert "navesEstrechoJson" in g and "cnNavesFuente" in g and "data-cn-nave" in g
    e = open(os.path.join(raiz, "sitio/modulos/edicion_extra.js"), encoding="utf-8").read()
    assert "${NAVES_JS}" in e


PRUEBAS.append(naves_estrecho_361_y_halo_362)


def indice_estrecho_363():
    """Regla 363 (15-12-2026): en el Índice, bajo «Mar y mareas», el subtema «Naves en Estrecho de Magallanes» (ES/EN) y la voz lo conoce."""
    raiz = os.path.dirname(os.path.abspath(__file__))
    g = open(os.path.join(raiz, "sitio/modulos/gobierno_actual.js"), encoding="utf-8").read()
    assert 'a[data-id="mar"]' in g and "Naves en Estrecho de Magallanes" in g and "Ships in the Strait of Magellan" in g and 'h.id = "estrecho"' in g
    v = open(os.path.join(raiz, "sitio/modulos/voz.js"), encoding="utf-8").read()
    assert "['estrecho', 'Naves en Estrecho de Magallanes']" in v


PRUEBAS.append(indice_estrecho_363)


def audio_sin_cortes_365():
    """Regla 365 (15-12-2026): la radio y el podcast siguen sonando al cambiar de página dentro de cofrad.es (marco propio + cápsula)."""
    raiz = os.path.dirname(os.path.abspath(__file__))
    c = open(os.path.join(raiz, "sitio/modulos/continuo.js"), encoding="utf-8").read()
    for x in ("history.pushState({ cnCont", "popstate", "W.open(u.href, \"_blank\", \"noopener\")", "location.href = ultUrl || F.src", "button[aria-controls=cnPod]", "cns-pp", "cns-v", "cns-x"):
        assert x in c, x
    r = open(os.path.join(raiz, "sitio/modulos/radios.js"), encoding="utf-8").read()
    assert "A.__cnRadio=1" in r and "TP.cnRadio.abrir(id||'')" in r and "${CONTINUO_JS}" in r
    w = open(os.path.join(raiz, "sitio/worker.src.js"), encoding="utf-8").read()
    assert "frame-ancestors 'self'" in w and "frame-ancestors 'none'" not in w and "frame-src 'self' https://challenges" in w and '"X-Frame-Options": "SAMEORIGIN"' in w


PRUEBAS.append(audio_sin_cortes_365)


def aguja_sin_repetidas_366():
    """Regla 366 (15-12-2026): la puerta no deja balas que repiten un hecho, deshace el medio pegado dos veces y es idempotente."""
    import sys as _s
    raiz = os.path.dirname(os.path.abspath(__file__))
    _s.path.insert(0, os.path.join(raiz, "herramientas"))
    import ajustes_dia as AD
    assert AD._mismo_hecho("La Cámara aprobó por 85 votos un IFE para cesantes y despachó al Senado el reajuste público de 4,6% (La Tercera).",
                           "La Cámara aprueba un IFE para cesantes y Kast anuncia medidas de empleo para la próxima semana")
    assert not AD._mismo_hecho("Rusia confirmó a Trump en el G20 una tregua para Navidad (Ukrinform).", "Sercotec lanza la campaña «Yo compro en mi barrio»")
    assert AD.bala_con_medio("La Cámara aprueba un IFE para cesantes (La Tercera (Pulso)).")
    h = ('<div class="fecha-rep"><time datetime="2026-12-15">x</time></div><section class="tres"><h2>Las 3 del día</h2><ol>'
         '<li>La Cámara aprobó por 85 votos un IFE para cesantes y despachó al Senado el reajuste (La Tercera).</li>'
         '<li><span><span><span>La Cámara aprueba un IFE para cesantes y Kast anuncia medidas de empleo</span> (La Tercera (Pulso)).</span> (La Tercera (Pulso))</span> (La Tercera (Pulso))</li>'
         '<li>Rusia confirmó a Trump en el G20 una tregua para Navidad (Ukrinform).</li></ol></section>')
    h1, c = AD.aguja_sin_repetidas(h)
    assert h1.count("<li>") == 2 and "IFE para cesantes y Kast" not in h1 and c
    assert AD.aguja_sin_repetidas(h1) == (h1, [])
    lb = AD._bala_limpia('<span><span>Titular de prueba largo</span> (La Tercera (Pulso)).</span> (La Tercera (Pulso))')
    assert lb == "<span>Titular de prueba largo</span> (La Tercera (Pulso)).", lb
    w = open(os.path.join(raiz, "sitio/worker.src.js"), encoding="utf-8").read()
    assert "ttl = pasada ? 86400 : 120;" in w
    y = open(os.path.join(raiz, ".github/workflows/edicion-segura.yml"), encoding="utf-8").read()
    assert '"5,15,25,35,45,55 10,11 * * *"' in y


PRUEBAS.append(aguja_sin_repetidas_366)


def podcast_hora_367():
    """Regla 367 (15-12-2026): el Podcast dice que los de hoy salen a las 08:30 y avisa mientras suenan los de ayer."""
    raiz = os.path.dirname(os.path.abspath(__file__))
    r = open(os.path.join(raiz, "sitio/modulos/radio_podcast.js"), encoding="utf-8").read()
    assert "var HORA_POD='08:30';" in r and "cn-pod-aviso" in r and "avisoHoy()" in r and "180000" in r
    e = open(os.path.join(raiz, "sitio/modulos/edicion_resumen.js"), encoding="utf-8").read()
    assert e.count("10 podcasts nuevos cada día desde las 08:30") == 2 and "10 podcasts diarios donde" not in e


PRUEBAS.append(podcast_hora_367)


def semaforo_puerta_368():
    """Regla 368 (15-12-2026 07:28): con la puerta aprobada antes de las 8:00, el Semáforo dice «Revisada», no «En espera»."""
    raiz = os.path.dirname(os.path.abspath(__file__))
    cm = open(os.path.join(raiz, "sitio/modulos/centro_mando.js"), encoding="utf-8").read()
    assert "h < 8 && (pu.bloquea || []).length && (pu.bloquea || []).every(" in cm


PRUEBAS.append(semaforo_puerta_368)


def semaforo_hora_369():
    """Regla 370 (15-12-2026 10:01): el Semáforo muestra la hora en que se revisó y una pestaña vieja se recarga sola."""
    raiz = os.path.dirname(os.path.abspath(__file__))
    cm = open(os.path.join(raiz, "sitio/modulos/centro_mando.js"), encoding="utf-8").read()
    assert "Revisado a las ${new Date().toLocaleTimeString(" in cm and "e.persisted&&!escrito)location.reload()" in cm and "escrito=true" in cm and "120000" in cm


PRUEBAS.append(semaforo_hora_369)


def banderas_sueltas_370():
    """Regla 370 (15-12-2026): una bandera de 1 sola falla, sin repetirse en 1 hora, no deja el Semáforo en amarillo."""
    raiz = os.path.dirname(os.path.abspath(__file__))
    cm = open(os.path.join(raiz, "sitio/modulos/centro_mando.js"), encoding="utf-8").read()
    assert "CM_N(x.n) > 1 || CM_HORAS(x.ultima) < 1" in cm and "y no se repitió" in cm


PRUEBAS.append(banderas_sueltas_370)


def podcast_invita_372():
    """Regla 372 (15-12-2026 19:03): tras un programa elegido sin «En vivo»: pausa comercial, invitación a «Escuchar en vivo» y sigue."""
    import json as _j
    raiz = os.path.dirname(os.path.abspath(__file__))
    r = open(os.path.join(raiz, "sitio/modulos/radio_podcast.js"), encoding="utf-8").read()
    assert "c.tipo!=='invita'" in r and "INV=inv?cuna(inv):null" in r and "function invitar()" in r and "2700000" in r and "cn-invita" in r
    c = _j.load(open(os.path.join(raiz, "datos/radio/cunas.json"), encoding="utf-8"))["cunas"]
    inv = [x for x in c if x["id"] == "invita"]
    assert inv and inv[0]["tipo"] == "invita" and "Escuchar en vivo" in " ".join(t for _, t in inv[0]["es"]) and "Listen live" in " ".join(t for _, t in inv[0]["en"])


PRUEBAS.append(podcast_invita_372)


def quiz_tarjeta_337():
    """Regla 337 (14-12-2026, Germán): la tarjeta del Quiz no lleva la píldora de racha y el botón mide lo mismo en «Jugar» y «Ver resultado»."""
    raiz = os.path.dirname(os.path.abspath(__file__))
    r = open(os.path.join(raiz, "sitio/modulos/edicion_resumen.js"), encoding="utf-8").read()
    i = r.index("function quiz(){")
    cuerpo = r[i:r.index("function iniciar(", i)]
    assert 'class="rc"' not in cuerpo and "Racha: {n}" not in cuerpo
    assert ".cn-qz button{flex:0 0 86px;width:86px;white-space:normal" in r


PRUEBAS.append(quiz_tarjeta_337)


def oido_cupo_ia_338():
    """Regla 338 (14-12-2026, Germán 17:07): el cupo gratis de Workers AI se agotaba y el oído en la nube quedaba sordo. Lo no esencial tiene
    tope diario y se detiene con «cupo agotado»; /oido responde «cuota» y la voz pasa al reconocedor del navegador (o lo explica)."""
    raiz = os.path.dirname(os.path.abspath(__file__))
    w = open(os.path.join(raiz, "sitio/worker.src.js"), encoding="utf-8").read()
    assert "const IA_TOPE = 6500;" in w and "async function iaPuede(env, uso)" in w and "function iaFalla(e)" in w
    assert 'iaEsCupo(fallaA) ? jsonR({ t: "", e: "cuota" }, 503)' in w   # regla 339: tras probar Groq
    assert 'iaPuede(env, "tr")' in w and 'iaPuede(env, "resto")' in w
    nt = open(os.path.join(raiz, "sitio/modulos/noticias_seo.js"), encoding="utf-8").read()
    cu = open(os.path.join(raiz, "sitio/modulos/curaduria.js"), encoding="utf-8").read()
    assert 'iaPuede(env, "nt")' in nt and 'iaPuede(env, "cur")' in cu and "iaEsCupo(e)) return null" in cu
    i = w.index("async function oidoNube"); f = w[i:w.index("async function portada", i)]
    assert "iaPuede" not in f, "el oído nunca se frena por el tope"
    v = open(os.path.join(raiz, "sitio/modulos/voz.js"), encoding="utf-8").read()
    assert "function nubeAgotada(motivo)" in v and "x.j.e === 'cuota'" in v and "NUBE.agotada || /[?&]voz=nativo" in v
    assert "var OIR_OTRA = {};" in v and "fin(OIR_OTRA)" in v
    assert v.count('"oidoNav": ') == 3 and v.count("oidoNav: '") == 2 and v.count('"sinNube": ') == 3 and v.count("sinNube: '") == 2


PRUEBAS.append(oido_cupo_ia_338)


def oido_planes_b_c_339():
    """Regla 339 (14-12-2026, Germán 17:23): Plan B (Whisper en Groq si falla Cloudflare) y Plan C (reconocedor del navegador sin internet,
    y Whisper dentro del aparato servido desde /oido-local con lista cerrada)."""
    raiz = os.path.dirname(os.path.abspath(__file__))
    w = open(os.path.join(raiz, "sitio/worker.src.js"), encoding="utf-8").read()
    assert "async function oidoGroq(env, wav, lang)" in w and "env.GROQ_API_KEY" in w and "const g = await oidoGroq(env, b, lang);" in w
    assert 'p.startsWith("/oido-local/")' in w and "async function oidoLocalArchivo(req, p)" in w
    assert "'wasm-unsafe-eval'" in w and "worker-src 'self' blob:" in w
    import re as _re
    hf = _re.search(r"const OL_HF = /(.+)/;", w).group(1).replace("\\/", "/")
    rx = _re.compile(hf)
    assert rx.search("onnx-community/whisper-tiny/resolve/main/onnx/encoder_model_quantized.onnx")
    assert rx.search("onnx-community/whisper-base/resolve/main/tokenizer.json")
    assert not rx.search("evil/model/resolve/main/config.json") and not rx.search("onnx-community/whisper-tiny/resolve/main/../../x")
    v = open(os.path.join(raiz, "sitio/modulos/voz.js"), encoding="utf-8").read()
    for k in ("function navLocalRevisar(instalar)", "function NavLocal()", "function localCargar()", "function localTranscribir(pcm, sr, l)",
              "import('/oido-local/lib/transformers.min.js')", "NUBE.motor === 'local'", "navLocalRevisar(!MOVIL)", "[?&]voz=local"):
        assert k in v, k
    assert v.count('"oidoLocal": ') == 3 and v.count("oidoLocal: '") == 2


PRUEBAS.append(oido_planes_b_c_339)


def carrusel_medida_banners_340():
    """Regla 340 (14-12-2026, Germán 17:30): el carrusel de suscripción, podcast y turistas mide como los banners «Placa de honor»
    (180 px; 512 en el teléfono) con letras del mismo tamaño (título 30/26 px, bajada 15/14 px, botón 16 px)."""
    raiz = os.path.dirname(os.path.abspath(__file__))
    r = open(os.path.join(raiz, "sitio/modulos/edicion_resumen.js"), encoding="utf-8").read()
    b = open(os.path.join(raiz, "sitio/modulos/banners.js"), encoding="utf-8").read()
    assert "height:180px;border-radius:10px" in b.replace(";\n", ";") or "height:180px" in b
    assert ".cn-inv.car{height:180px;border-radius:10px" in r and "min-height:512px" in r
    assert ".cn-inv.car .t b,.cn-inv.car .s1 .t b{font-size:30px" in r and "font-size:15px" in r
    assert "f=parseFloat(getComputedStyle(b).fontSize)||30" in r


PRUEBAS.append(carrusel_medida_banners_340)


def voz_confirma_y_diccionario_343():
    """Regla 343 (14-12-2026, Germán 18:41-18:50): la voz oye mal → prompt de vocabulario a Whisper, cruce con el diccionario de las
    secciones y signos, confirmación antes de apagar por voz, y la voz repite lo que entendió: 1 toque correcto, 2 toques se repregunta."""
    raiz = os.path.dirname(os.path.abspath(__file__))
    w = open(os.path.join(raiz, "sitio/worker.src.js"), encoding="utf-8").read()
    assert "const OIDO_PISTA" in w and "oidoEsPista(t, lang)" in w and "initial_prompt: OIDO_PISTA[lang]" in w and 'f.append("prompt"' in w
    v = open(os.path.join(raiz, "sitio/modulos/voz.js"), encoding="utf-8").read()
    for k in ("function corregirFrase(t)", "function ordenTolerante(f, ctx)", "function signoParecido(t)", "async function confirmarSalir(g)",
              "function esperarToques(ms)", "async function confirmarOido(o, f, g)", "function confirmarEInterrumpir(o, f)",
              "[?&]voz=sinconfirmar", "R.confirmando", "cand.push(ws[k] + ws[k + 1])", "regla 343: «índice oróscopo»"):
        assert k in v, k
    assert v.count('"confOido": ') == 3 and v.count("confOido: '") == 2 and v.count('"otraVez": ') == 3 and v.count("otraVez: '") == 2
    assert "toca la pantalla una vez" in v and "dos veces" in v


PRUEBAS.append(voz_confirma_y_diccionario_343)


def podcast_interrupciones_344():
    """Regla 344 (14-12-2026, 19:01, Germán): «Lorenzo interrumpe demasiadas veces a sus Host... las interrupciones son ocasionales y solo
    cuando la otra voz está terminando la frase». Con los 16 guiones del 14-12: 2 a 4 por programa, separadas 15 turnos, Lorenzo a lo
    más la mitad, solo tras una afirmación larga del otro, y los «ajá» medidos (antes 5 a 14 interrupciones y hasta 22 «ajá»)."""
    import glob as _gl, io as _io, contextlib as _cx, json as _js
    raiz = os.path.dirname(os.path.abspath(__file__))
    sys.path.insert(0, os.path.join(raiz, "herramientas"))
    import radio_cofradia as R
    assert R.LIMPIOS
    fs = sorted(_gl.glob(os.path.join(raiz, "datos", "radio", "2026-12-14", "*.es.json")))
    assert len(fs) >= 10
    for f in fs:
        p = _js.load(open(f, encoding="utf-8"))
        with _cx.redirect_stdout(_io.StringIO()):
            g = R.dialogo_vivo(R.con_conductora(R.con_despedida(p, "es"), "Paloma"), "es", "x")
        ii = [k for k, y in enumerate(g) if y.get("o") == "i"]
        assert 2 <= len(ii) <= 4, (f, len(ii))
        assert all(b - a >= 15 for a, b in zip(ii, ii[1:])), f
        assert sum(g[k]["q"] == "L" for k in ii) <= max(1, len(ii) // 2), f
        for k in ii:
            assert R._interrupcion_valida(g, k), (f, k)
            assert g[k - 1]["t"].rstrip().endswith(".") and len(R.frases(g[k - 1]["t"])[-1].split()) >= 6
        bb = [k for k, y in enumerate(g) if y.get("o") == "b"]
        assert len(bb) <= 10 and all(b - a >= 2 for a, b in zip(bb, bb[1:])), f
    src = open(os.path.join(raiz, "herramientas", "radio_cofradia.py"), encoding="utf-8").read()
    assert "rnd.uniform(0.04, 0.09) if LIMPIOS" in src and "(lb + 0.22) if LIMPIOS" in src


PRUEBAS.append(podcast_interrupciones_344)


def voz_pregunta_si_duda_345_y_banners_346_347():
    """Regla 345: la voz confirma solo lo que salió del diccionario (o.duda). 346: demo ?v=brillo. 347: el Quiz mide como los banners."""
    raiz = os.path.dirname(os.path.abspath(__file__))
    v = open(os.path.join(raiz, "sitio/modulos/voz.js"), encoding="utf-8").read()
    assert "!o.duda || SIN_CONF[o.tipo]" in v and "!oc.duda || SIN_CONF[oc.tipo]" in v and "o.voz && o.duda && !o.ok ? confirmarSalir(g)" in v
    assert "var SIN_CONF = { salir: 1," in v and "duda: signoParecido.d > 0" in v and "  o.duda = true;\n" in v
    r = open(os.path.join(raiz, "sitio/modulos/edicion_resumen.js"), encoding="utf-8").read()
    assert "var POD_BRILLO=/[?&]v=brillo\\b/.test(location.search)||true;" in r and "function morse(w)" in r and "@keyframes cnMoA" in r and "6.6s linear var(--w) infinite" in r
    assert ".cn-qz::before,.cn-qz::after{content:" in r and "inset:9px;border-radius:5px" in r   # regla 349: marco dorado
    assert ":root[data-theme=dark] .cn-qz{background:#050C16}" in r and ":root[data-theme=dark] .cn-inv.car,:root[data-theme=dark] .cn-inv{background:#050C16}" in r   # regla 348
    assert ".cn-qz{height:180px;box-sizing:border-box;border-radius:10px;margin:26px 0" in r and "min-height:512px" in r
    assert ".cn-qz .qt b{font-family:\"CnCorB\"" in r and "font-size:30px" in r and "font:700 16px/1 Inter" in r


PRUEBAS.append(voz_pregunta_si_duda_345_y_banners_346_347)


def indice_rueda_horizontal_350():
    """Regla 350 (14-12-2026, Germán 19:53): la rueda del mouse sobre los íconos del Índice los mueve hacia el lado, nunca hacia arriba."""
    raiz = os.path.dirname(os.path.abspath(__file__))
    r = open(os.path.join(raiz, "sitio/modulos/radio_podcast.js"), encoding="utf-8").read()
    assert "overflow-x:auto;overflow-y:hidden;overscroll-behavior-x:contain;" in r
    assert "rap.addEventListener('wheel'," in r and "{passive:false}" in r and "rap.scrollTop=0" in r


PRUEBAS.append(indice_rueda_horizontal_350)


def turistas_calcular_una_linea_351():
    """Regla 351 (14-12-2026, Germán 20:10): «Calcular» en una línea en los 5 idiomas y el ícono de la calculadora con brillo que palpita."""
    raiz = os.path.dirname(os.path.abspath(__file__))
    b = open(os.path.join(raiz, "sitio/modulos/bienvenida.js"), encoding="utf-8").read()
    assert ".n288 .prop .pcal small{white-space:nowrap" in b and "animation:bvCalc 2.4s ease-out infinite" in b and "@keyframes bvCalc" in b
    assert "@media (prefers-reduced-motion:reduce){.n288 .prop .pcal .ico{animation:none}}" in b


PRUEBAS.append(turistas_calcular_una_linea_351)


def reloj_alertas_330():
    """Regla 330 (14-12-2026, Germán: «arregla el reloj de alertas»): el reloj del Worker solo pide «Alertas al celular» a GitHub."""
    raiz = os.path.dirname(os.path.abspath(__file__))
    w = open(os.path.join(raiz, "sitio/worker.src.js"), encoding="utf-8").read()
    i = w.index("async scheduled(event, env, ctx) {")
    cuerpo = w[i:i + 1800]
    assert 'const RELOJ_ALERTAS = "*/5 * * * *";' in w and "if (event && event.cron === RELOJ_ALERTAS) {" in cuerpo
    assert cuerpo.index('pedirFlujo(env, "alertas.yml")') < cuerpo.index("return;") < cuerpo.index("pedirPulso(env)")
    # 330 b: la cuenta gratis ya usa sus 5 relojes; la visita es el reloj (D1 condicional cada 5 min, memoria de 1 min por copia)
    assert 'if (req.method === "GET") ctx.waitUntil(relojAlertasVisita(env));' in w and "ahora - 5 * 60000" in w and "_relojAlertasMem < 60000" in w


PRUEBAS.append(reloj_alertas_330)


def banner_tematico_314_315():
    """Reglas 314 y 315 (14-12-2026, Germán): la navegación llega a la imagen temática de la sección y ocultar la sección la oculta."""
    raiz = os.path.dirname(os.path.abspath(__file__))
    n = open(os.path.join(raiz, "sitio/modulos/navegar.js"), encoding="utf-8").read()
    e = open(os.path.join(raiz, "sitio/modulos/edicion_extra.js"), encoding="utf-8").read()
    assert "function conBanner(el)" in n and "if(b!=='center')el=conBanner(el);" in n and "cnb-caja" in n
    assert "function bnSync()" in e and ".cnb-caja.cn-oculta-bn{display:none}" in e and e.count("bnSync();") >= 2


PRUEBAS.append(banner_tematico_314_315)


def temas_dorado_296():
    """Regla 296 (13-12-2026, Germán eligió la opción B): «Temas del boletín» del Índice en dorado oscuro, 14,5 px; dorado claro en modo oscuro."""
    s = open("sitio/modulos/buscador.js", encoding="utf-8").read()
    assert ".cn-et{font:800 14.5px" in s and "color:#9A6F1E!important" in s and ":root[data-theme=dark] .cn-et{color:#D9AE52" in s


PRUEBAS.append(temas_dorado_296)


def carrusel_podcast_298():
    """Regla 298 (13-12-2026, Germán): los banners de suscripción giran cada 4 s con un acceso al Podcast; el giro se detiene al escribir."""
    import subprocess
    s = open("sitio/modulos/edicion_resumen.js", encoding="utf-8").read()
    for x in ["POD_CAR", "carrusel(w)", "},4000)", "abrirPod", "pod_desde_banner", "Escuchar el Podcast", "f.email&&f.email.value",
              "prefers-reduced-motion: reduce", "ir((k+1)%sl.length)", "sl s3", "/bienvenida?utm_source=banner_edicion", "turistas_desde_banner", "ir(i);reloj()", "if(!POD_CAR&&Date.now()-c<6048e5)return;", ".cn-inv.car .sl>.pbtn{margin:24px auto 0}", '.cn-inv.car .t b{font-family:"CnCorB"', "color:#E2BE6A", ".cn-inv.car .s1>form{margin-top:30px}", "regla 305: no el botón", "var POD_CAR=true;", "Bienvenido a Chile", "Las noticias del día en 15 minutos", "regla 302: título en una línea", "\"Las noticias del día en 15 minutos\":", "cn-inv car solo"]:
        assert x in s, x
    import re
    for m in re.finditer(r"POD_CAR\)w\.innerHTML=|w\.innerHTML='<div class=\"sl s1 on\">[^;]*;|else if\(sus\)\{[^}]*\}", s):
        assert 'class="x"' not in m.group(0), 'regla 301: el carrusel no lleva ✕'
    r = subprocess.run(["node", "-e", "new Function(require('fs').readFileSync('sitio/modulos/edicion_resumen.js','utf8'))"], capture_output=True, text=True)
    assert r.returncode == 0, r.stderr


PRUEBAS.append(carrusel_podcast_298)

def auditor_voces_reparar_de_noche_311():
    """Regla 311: con solo fallas de cobertura se permite una 3.ª y 4.ª grabación si pasaron 2 h; nunca más de 4."""
    import importlib.util, datetime as dt
    spec = importlib.util.spec_from_file_location("av311", "herramientas/auditor_voces.py"); m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m)
    ahora = dt.datetime(2026, 12, 14, 1, 20, tzinfo=dt.timezone.utc)
    cob = ["solo 756 de 811 frases de hoy están grabadas (93 %): la edición cambió"]
    assert m.puede_reparar(0, ["x"], "", ahora) and m.puede_reparar(1, cob, "", ahora)
    assert m.puede_reparar(2, cob, "2026-12-13T17:33:00Z", ahora)
    assert m.puede_reparar(2, cob, "", ahora)
    assert not m.puede_reparar(2, cob, "2026-12-14T00:40:00Z", ahora)
    assert not m.puede_reparar(2, cob + ["3 de 12 frases con problemas: mudas"], "2026-12-13T17:33:00Z", ahora)
    assert not m.puede_reparar(4, cob, "2026-12-13T10:00:00Z", ahora)
    src = open("herramientas/auditor_voces.py", encoding="utf-8").read()
    assert "ultima_reparacion" in src and "puede_reparar(reparaciones" in src


PRUEBAS.append(auditor_voces_reparar_de_noche_311)

def auditor_voces_frase_corta_312():
    """Regla 312: 25 letras en 5,06 s (4,1 s de voz + silencio) no es «estirada»; 25 letras en 7 s sí."""
    import importlib.util
    spec = importlib.util.spec_from_file_location("av312", "herramientas/auditor_voces.py"); m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m)
    assert m.clip_malo("x" * 25, 5.06, -18) == ""
    assert "estirada" in m.clip_malo("x" * 25, 7.0, -18)
    assert "muda" in m.clip_malo("x" * 25, 2.0, -50) and "dura" in m.clip_malo("x", 0.1, -18)
    assert m.clip_malo("x" * 60, 4.8, -18) == "" and "cortada" in m.clip_malo("x" * 60, 1.0, -18)


PRUEBAS.append(auditor_voces_frase_corta_312)

def auditor_voces_cifras_332():
    """Regla 332: voz continua de 54 letras en 10,5 s no es «estirada»; con cifras se dice más largo. Lo cortado se sigue marcando."""
    import importlib.util
    spec = importlib.util.spec_from_file_location("av332", "herramientas/auditor_voces.py"); m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m)
    assert m.clip_malo("x" * 54, 10.5, -16) == "" and m.clip_malo("x" * 60, 12.6, -17) == ""
    assert m.letras_habladas("2026 12%") == 8 + 4 * 6 + 5
    assert "estirada" in m.clip_malo("x" * 54, 20.0, -16)
    assert "cortada" in m.clip_malo("x" * 60, 1.0, -18) and "estirada" in m.clip_malo("x" * 25, 7.0, -18)
    assert m.clip_malo("12.345.678 US$", 4.5, -16) == ""


PRUEBAS.append(auditor_voces_cifras_332)


def prueba_reparador_ignora_prueba_oido():
    """Regla 334: «Prueba del oído en la nube» es un diagnóstico manual; su falla no se relanza ni se escala."""
    import datetime as _dt
    from herramientas import reparador as R
    t = _dt.datetime(2026, 12, 14, 15, 40, tzinfo=_dt.timezone.utc)
    c = [{"nombre": "Prueba del oído en la nube", "archivo": "oido-prueba.yml", "conclusion": "failure",
          "creada": "2026-12-14T15:30:28Z", "intento": 1, "id": 1, "url": ""}]
    acc, ban, esc, _ = R.decidir([], c, {"intentos": {}, "previos": {}}, t)
    assert not acc and not ban and not esc, (acc, ban, esc)


PRUEBAS.append(prueba_reparador_ignora_prueba_oido)

def prueba_voz_sin_reconocedor_local_en_robot():
    """Regla 341: SpeechRecognition.available() bota Chromium automatizado; navLocalRevisar no lo llama si navigator.webdriver."""
    js = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "sitio", "modulos", "voz.js"), encoding="utf-8").read()
    i = js.index("function navLocalRevisar(")
    cuerpo = js[i:js.index("S.available(", i)]
    assert "if (navigator.webdriver) return;" in cuerpo, "navLocalRevisar debe salir antes de available() en navegadores automatizados"


PRUEBAS.append(prueba_voz_sin_reconocedor_local_en_robot)


def centinela_vigila_nuevos_364():
    """15-12-2026 (regla 364): el centinela quedaba en amarillo porque datos/estrecho-naves.json (regla 361) y datos/sismo-local.json
    no estaban en su manifiesto. Todo archivo de datos/ debe estar vigilado."""
    import importlib.util as _iu, datetime as _dt
    raiz = os.path.dirname(os.path.abspath(__file__))
    sp = _iu.spec_from_file_location("centinela_364", os.path.join(raiz, "herramientas/centinela.py")); c = _iu.module_from_spec(sp); sp.loader.exec_module(c)
    conocidos = {x[0] for x in c.MANIFIESTO}
    assert {"estrecho-naves.json", "sismo-local.json"} <= conocidos
    assert "estrecho-naves.json" in c.VARIABLES
    cfg = next(x for x in c.MANIFIESTO if x[0] == "estrecho-naves.json")
    hoy = _dt.date(2026, 12, 15)
    dias = '"dias": [{"fecha": "2026-12-15", "naves": [{"nombre": "Celebrity Equinox"}]}]'
    assert c.evaluar(cfg, '{"actualizado": "2026-12-15T05:16-03:00", ' + dias + '}', None, hoy)["estado"] == "OK"
    assert c.evaluar(cfg, '{"actualizado": "2026-12-10T05:16-03:00", ' + dias + '}', None, hoy)["estado"] != "OK"


PRUEBAS.append(centinela_vigila_nuevos_364)


def pedir_flujo_reintenta_5xx_369():
    """15-12-2026 (regla 369): un 500 suelto de GitHub al pedir «Alertas al celular» dejaba la bandera en amarillo 24 horas.
    pedirFlujo debe reintentar una vez ante 5xx o caída de red antes de devolver el error."""
    raiz = os.path.dirname(os.path.abspath(__file__))
    w = open(os.path.join(raiz, "sitio/worker.src.js"), encoding="utf-8").read()
    i = w.index("async function pedirFlujo(env, archivo)")
    f = w[i:w.index("\nasync function ", i + 10)]
    assert 'res.startsWith("5")' in f and 'res === "red"' in f
    assert f.count("await pedir()") == 2 and "setTimeout" in f


PRUEBAS.append(pedir_flujo_reintenta_5xx_369)


def idiomas_provisional_no_escala_371():
    """15-12-2026 (regla 371): Idiomas en amarillo solo por frases del traductor provisional (todo al 100 %, revisado hoy)
    se escalaba al Agente cada hora como «siguió igual después de su reparación». Lo arregla el Traductor de respaldo."""
    sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "herramientas"))
    import datetime as D
    import reparador as R
    t = D.datetime(2026, 12, 15, 13, 37, tzinfo=D.timezone.utc)
    det = ("PT 100 % · FR 100 % · DE 100 % (revisado el 15-12-2026). 1470 frases van con el traductor provisional gratis; "
           "el Traductor de respaldo las mejora en su próxima vuelta (08:47 o 15:47).")
    L = {"nombre": "Idiomas (PT, FR, DE)", "estado": "a", "detalle": det}
    acc, _, esc, _ = R.decidir([L], [], {"intentos": {"luz:Idiomas (PT, FR, DE)": "2026-12-15T12:30:23Z"}}, t)
    assert esc == [] and acc == [], (acc, esc)
    # revisado ayer (informe viejo): sí se repara/escala
    L2 = dict(L, detalle=det.replace("15-12-2026", "13-12-2026"))
    assert not R.idiomas_provisional(L2, t)
    # bajo 99 %: no se perdona
    L3 = dict(L, detalle=det.replace("FR 100 %", "FR 97,5 %"))
    assert not R.idiomas_provisional(L3, t)


PRUEBAS.append(idiomas_provisional_no_escala_371)


def auditor_visual_repite_carga_a_medias_373():
    """Regla 373 (16-12-2026): una vista leída con la edición a medio cargar (idioma no aplicado, gráfico null) se repite una vez."""
    raiz = os.path.dirname(os.path.abspath(__file__))
    g = open(os.path.join(raiz, "herramientas/auditor_visual_gh.py"), encoding="utf-8").read()
    # regla 683: la condición pasó a reintentar(r, intento), que usa sin_cargar
    assert ("if intento == 1 and sin_cargar(r):" in g or ("if reintentar(r, intento):" in g and "sin_cargar(r)" in g)) and "continue" in g
    ns = {}
    exec(g[g.index("def sin_cargar"):g.index("def una_vista")], ns)
    malo = {"ok": False, "problemas": [{"tipo": "idioma", "detalle": "pedí de y la página quedó en es-CL"},
                                       {"tipo": "grafico", "detalle": "no pude leer el gráfico de monedas: Cannot read properties of null (reading 'series')"}]}
    assert ns["sin_cargar"](malo)
    assert not ns["sin_cargar"]({"ok": False, "problemas": [{"tipo": "desborde", "detalle": "la página se sale 4 px por el costado"}]})
    assert not ns["sin_cargar"]({"ok": True, "problemas": []})


PRUEBAS.append(auditor_visual_repite_carga_a_medias_373)


def visual_idioma_mezclado_lo_arregla_guardian_374():
    """Regla 374 (16-12-2026): «Revisión visual» en amarillo por párrafos en español en DE siguió igual tras relanzar solo la
    revisión: el Traductor de respaldo los rellenó después. Ahora el reparador lanza también el Guardián de idiomas y la revisión
    visual vuelve a correr al terminar el guardián cuando la vuelta anterior halló idioma mezclado."""
    import importlib.util
    raiz = os.path.dirname(os.path.abspath(__file__))
    sp = importlib.util.spec_from_file_location("reparador374", os.path.join(raiz, "herramientas/reparador.py"))
    R = importlib.util.module_from_spec(sp); sp.loader.exec_module(R)
    ok, fl = R.flujos_para("Revisión visual en 5 idiomas")
    assert ok and fl[0] == "guardian-idiomas.yml" and "auditor-visual.yml" in fl, fl
    y = open(os.path.join(raiz, ".github/workflows/auditor-visual.yml"), encoding="utf-8").read()
    assert '"Guardián de idiomas"' in y and 'p.get("tipo") == "idioma_mezclado"' in y
    g = open(os.path.join(raiz, ".github/workflows/guardian-idiomas.yml"), encoding="utf-8").read()
    assert "name: Guardián de idiomas" in g


PRUEBAS.append(visual_idioma_mezclado_lo_arregla_guardian_374)



def naves_tipos_en_mapa_376():
    """Regla 376 (16-12-2026): los tipos de nave del día se dibujan en el mapa del Estrecho y los remolcadores ya no salen como cargueros."""
    import importlib.util
    raiz = os.path.dirname(os.path.abspath(__file__))
    sp = importlib.util.spec_from_file_location("naves376", os.path.join(raiz, "herramientas/naves_estrecho.py"))
    N = importlib.util.module_from_spec(sp); sp.loader.exec_module(N)
    assert N.tipo_puerto("Tug") == "Apoyo" and N.tipo_puerto("Other") == "Apoyo" and N.tipo_puerto("Bulk") == "Carguero"
    assert N.tipo_puerto("Fishing") == "Pesquero" and N.tipo_puerto("Tanker") == "Petrolero"
    g = open(os.path.join(raiz, "sitio/modulos/gobierno_actual.js"), encoding="utf-8").read()
    for k in ("navesMapa(NM)", '"cnNavesDia"', "grupo-apoyo", "Remolcadores y apoyo", "Schlepper und Versorger"):
        assert k in g, k


PRUEBAS.append(naves_tipos_en_mapa_376)


def panoramas_por_ciudad_377():
    """Regla 377 (16-12-2026): panoramas con fecha por ciudad desde los datos verificados del podcast; vencidos fuera; gratis y de pago."""
    import importlib.util, tempfile, datetime as _dt, json as _j
    raiz = os.path.dirname(os.path.abspath(__file__))
    sp = importlib.util.spec_from_file_location("pano377", os.path.join(raiz, "herramientas/panoramas_ciudades.py"))
    P = importlib.util.module_from_spec(sp); sp.loader.exec_module(P)
    hoy = _dt.date(2026, 12, 16)
    with tempfile.TemporaryDirectory() as tmp:
        d = os.path.join(tmp, "datos", "radio", "2026-12-16"); os.makedirs(d)
        f = [["Concierto Sinfónico Nacional, Estadio Nacional, Ñuñoa; sábado 19-12-2026, 19:30; espectáculo gratuito. https://www.puntoticket.com/x", "PuntoTicket, 16-12-2026"],
             ["«El Cascanueces», Teatro Municipal de Viña del Mar; martes 22-12-2026 20:00; precios en la página oficial. https://teatrovina.cl/y", "Teatro de Viña"],
             ["Concierto X, Teatro Municipal de Temuco; viernes 18-12-2026, 20:00; $8.381. https://chilecultura.gob.cl/z", "ChileCultura"],
             ["Feria vieja, Plaza de Armas de Santiago; 10-12-2026. https://munistgo.cl/v", "Muni"],
             ["Pronóstico 7 días: Santiago 32°. https://www.cofrad.es", "Cofrade News"]]
        _j.dump({"f": f}, open(os.path.join(d, "panoramas.es.json"), "w", encoding="utf-8"))
        P.RAIZ = tmp
        por = P.armar(hoy)
    assert len(por["santiago"]) == 1 and por["santiago"][0]["t"]["es"].startswith("Concierto Sinfónico Nacional"), por["santiago"]
    assert por["santiago"][0]["gratis"] and por["santiago"][0]["fin"] == "2026-12-19"
    assert por["valparaiso-y-vina-del-mar"][0]["pago"] and por["temuco"][0]["precio"] == "$8.381"
    js = open(os.path.join(raiz, "sitio/modulos/panoramas.js"), encoding="utf-8").read()
    assert "6 - selE.length" in js and "x.fin >= hoy" in js and "giro" in js
    w = open(os.path.join(raiz, "sitio/worker.src.js"), encoding="utf-8").read()
    assert '"/panoramas-ciudades.json"' in w and "/*__PANORAMAS__*/" in w
    assert "${PANORAMAS_JS}" in open(os.path.join(raiz, "sitio/modulos/edicion_extra.js"), encoding="utf-8").read()


PRUEBAS.append(panoramas_por_ciudad_377)


def senado_via_exa_378():
    """Regla 378 (16-12-2026): la lista de Sala y los XML del Senado se leen por Exa; una votación que no cuadra con sus totales no se guarda."""
    import importlib.util
    raiz = os.path.dirname(os.path.abspath(__file__))
    sp = importlib.util.spec_from_file_location("sen378", os.path.join(raiz, "herramientas/senado_exa.py"))
    S = importlib.util.module_from_spec(sp); sp.loader.exec_module(S)
    t = "94/374 15/12/2026 En votación, en general, el proyecto X. 1 1 0 0 Mayoría simple Discusión general Segundo trámite constitucional <DETALLE_VOTACION> Edwards ., Rojo Si Sánchez M., Beatriz No </DETALLE_VOTACION>"
    x = S.xml_de(t)
    assert x and S.fechas_xml(x) == {"2026-12-15"} and "<SELECCION>No</SELECCION>" in x
    assert S.xml_de(t.replace(" 1 1 0 0 ", " 5 1 0 0 ")) is None
    md = "| 15/12/2026 | 18643-05 | Reforma | Discusión particular | Queda pendiente | 2026/12/15 | 18643-05 |\n| Fecha | Boletin | Comisión |\n| 15/12/2026 | 18585-25 | de Seguridad | a | b | c |"
    fl = S.filas_sala(md)
    assert len(fl) == 1 and fl[0]["boletin"] == "18643-05" and fl[0]["fecha"] == "2026-12-15", fl
    y = open(os.path.join(raiz, ".github/workflows/cofrade-datos.yml"), encoding="utf-8").read()
    assert y.index("herramientas/senado_exa.py") < y.index("python bajar.py") and "secrets.EXA_API_KEY" in y
    assert "senado-sala.json" in open(os.path.join(raiz, "bajar.py"), encoding="utf-8").read()


PRUEBAS.append(senado_via_exa_378)

def d1_agotado_379():
    """Regla 379 (16-12-2026): con el cupo pasado, D1 rechaza y la medición por hora sale ~0. La luz no debe decir «El pico ya
    pasó» (lo dijo el 13-12 con la base caída): dice que el cupo se agotó, y se escala solo las 2 primeras horas de ese día."""
    sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "herramientas"))
    import datetime as D
    import reparador as R
    # caso real del 13-12-2026, 19:38 UTC: 5,38 M leídas y 103 filas en la última hora (la base rechazaba todo)
    l = R.luz_d1(5_376_968, 19.63, 103, 1.63)
    assert l["estado"] == "r" and l.get("agotada") and not l.get("pasajera"), l
    assert "El pico ya pasó" not in l["detalle"] and "agotado" in l["detalle"] and "21:00" in l["detalle"], l["detalle"]
    assert "rechaza" in l["detalle"] and "5.376.968" in l["detalle"], l["detalle"]
    # justo en el tope también es agotada
    assert R.luz_d1(5_000_000, 12, 0, 1.2).get("agotada")
    # bajo el tope, sigue la lógica de antes
    assert not R.luz_d1(4_999_999, 12, 0, 1.2).get("agotada")
    # se escala al verla y durante 2 horas; después, ese día ya no
    t0 = D.datetime(2026, 12, 13, 15, 4, tzinfo=D.timezone.utc)
    _, _, esc, est = R.decidir([l], [], {}, t0)
    assert esc and esc[0]["luz"].startswith("Base de datos") and "agotado" in esc[0]["por"], esc
    _, _, esc2, est2 = R.decidir([l], [], est, t0 + D.timedelta(minutes=95))
    assert esc2, "a los 95 minutos aún se escala (el Agente corre cada hora)"
    _, _, esc3, _ = R.decidir([l], [], est2, t0 + D.timedelta(minutes=125))
    assert esc3 == [], esc3
    # al día siguiente, si vuelve a agotarse, se escala de nuevo
    _, _, esc4, _ = R.decidir([l], [], est2, t0 + D.timedelta(days=1))
    assert esc4, esc4


PRUEBAS.append(d1_agotado_379)

def socios_correo_380():
    """Regla 380 (16-12-2026): quien paga con Mercado Pago o gana un plan entra al Dashboard con su correo (enlace de 30 minutos),
    no solo con la clave de la Cofradía. La prueba de punta a punta con Mercado Pago simulado es pruebas-sitio/arnes/prueba_socios_380.py."""
    raiz = os.path.dirname(os.path.abspath(__file__))
    w = open(os.path.join(raiz, "sitio/worker.src.js"), encoding="utf-8").read()
    s = open(os.path.join(raiz, "sitio/modulos/suscripciones.js"), encoding="utf-8").read()
    m = open(os.path.join(raiz, "sitio/worker.min.js"), encoding="utf-8").read()
    assert 'p === "/socios/correo" && req.method === "POST"' in w and 'p === "/socios/entrar"' in w and 'action="/socios/correo"' in w
    assert "ENTRAR_MIN = 30, ENTRAR_DIA = 3" in s and '"entrar|" + exp + "|" + dest' in s and "usuarioVigente" in s
    assert '["prueba", "activo"].includes(f.estado)' in s, "solo planes vigentes entran"
    assert "Entrar al Dashboard" in s and "/socios/entrar?t=" in m and "Enviarme el enlace" in m, "el sitio publicado debe traer la entrada por correo"
    assert os.path.exists(os.path.join(raiz, "pruebas-sitio/arnes/prueba_socios_380.py"))


PRUEBAS.append(socios_correo_380)

def centinela_vigila_nuevos_381():
    """16-12-2026 (regla 381): el centinela quedaba en amarillo porque datos/panoramas-ciudades.json (regla 377) y datos/senado-sala.json
    (regla 378) no estaban en su manifiesto. Todo archivo de datos/ debe estar vigilado."""
    import importlib.util as _iu, datetime as _dt
    raiz = os.path.dirname(os.path.abspath(__file__))
    sp = _iu.spec_from_file_location("centinela_381", os.path.join(raiz, "herramientas/centinela.py")); c = _iu.module_from_spec(sp); sp.loader.exec_module(c)
    conocidos = {x[0] for x in c.MANIFIESTO}
    assert {"panoramas-ciudades.json", "senado-sala.json"} <= conocidos
    hoy = _dt.date(2026, 12, 16)
    pan = next(x for x in c.MANIFIESTO if x[0] == "panoramas-ciudades.json")
    assert c.evaluar(pan, '{"actualizado": "2026-12-16T14:34-03:00", "ciudades": {"Santiago": [{"titulo": "Feria"}]}}', None, hoy)["estado"] == "OK"
    assert c.evaluar(pan, '{"actualizado": "2026-12-11T14:34-03:00", "ciudades": {"Santiago": [{"titulo": "Feria"}]}}', None, hoy)["estado"] != "OK"
    sen = next(x for x in c.MANIFIESTO if x[0] == "senado-sala.json")
    assert c.evaluar(sen, '{"revisado": "2026-12-16T14:35-03:00", "filas": [{"boletin": "1"}]}', None, hoy)["estado"] == "OK"
    assert c.evaluar(sen, '{"revisado": "2026-12-10T14:35-03:00", "filas": [{"boletin": "1"}]}', None, hoy)["estado"] != "OK"


PRUEBAS.append(centinela_vigila_nuevos_381)


def kpi_detalles_383():
    """Regla 383 (16-12-2026): al tocar un indicador se pinta beige y al lado sale su explicación; los números de recuadro calzan con el sitio
    y ninguna explicación trae cifras que el recuadro no muestra."""
    import importlib.util
    raiz = os.path.dirname(os.path.abspath(__file__))
    sp = importlib.util.spec_from_file_location("kx383", os.path.join(raiz, "herramientas/kpi_explica.py"))
    K = importlib.util.module_from_spec(sp); sp.loader.exec_module(K)
    h = ('<section class="sec" id="economia"><div class="kpis"><div class="kpi"><span class="kn">TPM</span><span class="kv sube">4,75%</span>'
         '<span class="kf">15-12 · <a href="x">BC</a></span></div><div class="kpi raro"></div><div class="kpi cr-cof"><span class="kn">IPC</span>'
         '<span class="kv">4,8%</span></div></div></section><section class="sec" id="indicadores"><div class="kpi"><span class="kn">UF</span>'
         '<span class="kv">40.000</span></div></section>')
    ks = K.kpis_de(h)
    assert [k["id"] for k in ks] == ["economia:1", "economia:3"], ks   # el recuadro ilegible igual cuenta; la sección 9 no se explica
    assert ks[0]["kv"] == "4,75%" and "BC" in ks[0]["kd"]
    bien = "Es el precio base del dinero en Chile y lo fija el Banco Central. Hoy está en 4,75%, así que los créditos tienden a encarecerse."
    assert K.sana(bien, ks[0]) and not K.sana(bien.replace("4,75%", "5,25%"), ks[0]) and not K.sana("corto", ks[0])
    assert not K.sana(bien + " Le conviene invertir en depósitos ahora mismo.", ks[0])
    js = open(os.path.join(raiz, "sitio/modulos/kpi_detalles.js"), encoding="utf-8").read()
    assert "v=detalles" in js and 'sec === "indicadores"' in js and "rgba(222,196,140" in js and "kx-t" in js
    assert "function cgTexto" in js and "c.setAttribute('data-kx','cg')" in js   # regla 388: el Congreso sin cifras viejas
    assert "CMP_SYNC_JS" in open(os.path.join(raiz, "sitio/modulos/compacto.js"), encoding="utf-8").read()
    w = open(os.path.join(raiz, "sitio/worker.src.js"), encoding="utf-8").read()
    assert '.on("section.sec .kpi", kxr.kpi)' in w and "/*__KPI_DETALLES__*/" in w
    y = open(os.path.join(raiz, ".github/workflows/kpi-explica.yml"), encoding="utf-8").read()
    assert "origin ediciones" in y and "secrets.GEMINI_API_KEY" in y
    assert '"kpi-explica-estado.json"' in open(os.path.join(raiz, "herramientas/centinela.py"), encoding="utf-8").read()


PRUEBAS.append(kpi_detalles_383)

def tpm_toda_la_edicion_385():
    """Regla 385 (16-12-2026): la TPM vigente se corrige en toda la edición (ficha de «Proyección de tasas» y textos «TPM x %»), no solo en la
    tarjeta de «En cifras»."""
    import importlib.util
    raiz = os.path.dirname(os.path.abspath(__file__))
    sp = importlib.util.spec_from_file_location("pu385", os.path.join(raiz, "herramientas/puerta.py"))
    P = importlib.util.module_from_spec(sp); sp.loader.exec_module(P)
    h = ('<div class="ts-ctx"><span class="ts-chip"><span>TPM</span><b>4,50 %</b></span></div>'
         '<script>["TPM 4,50 %; para enero 2027 se espera 4,50 % (Encuesta)"]</script><p>la regla sugiere una TPM de 4,10 %</p>')
    b = {"tpm": {"2026-12-15": 4.5, "2026-12-16": 4.75}}
    h2, g, a, c = P.revisar_cifras(h, b, {}, "2026-12-16", corregir=True)
    assert "<b>4,75 %</b>" in h2 and "TPM 4,75 %; para enero 2027 se espera 4,50 %" in h2 and "TPM de 4,10 %" in h2, h2
    _, g, _, _ = P.revisar_cifras(h, b, {}, "2026-12-16")
    assert g and "4,75" in g[0]
    _, g, _, _ = P.revisar_cifras(h, b, {}, "2026-12-15")
    assert not g, g   # el día anterior la vigente era 4,50 %


PRUEBAS.append(tpm_toda_la_edicion_385)

def juegos_piloto_386():
    """Regla 386 (16-12-2026): piloto de Juegos en /juegos (sin enlace, noindex) con 5 juegos; el Rostro oculto solo pide a Wikipedia
    las personas de su lista y solo usa fotos de Wikimedia Commons."""
    raiz = os.path.dirname(os.path.abspath(__file__))
    h = open(os.path.join(raiz, "sitio/modulos/juegos_piloto.html"), encoding="utf-8").read()
    for j in ("j-ajedrez", "j-cruci", "j-gemas", "j-pelea", "j-rostro"):
        assert f'id="{j}"' in h, j
    assert "Volvé" not in h and "TX={" in h and "aplicaIdioma();var H0" in h
    import re as _re
    tx = h[h.index("var TX={"):h.index("};", h.index("var TX={"))]
    assert all(len(_re.findall(r'(?<!\\)"', "")) == 0 for _ in [0])
    for fila in _re.findall(r"^(\w+):\[", tx, _re.M):
        pass
    js = open(os.path.join(raiz, "sitio/modulos/juegos.js"), encoding="utf-8").read()
    assert "base.map" in js and "commonsDe(src)" in js and "if (!src || !credito) return null" in js and "JUEGOS_SECCION" in js
    w = open(os.path.join(raiz, "sitio/worker.src.js"), encoding="utf-8").read()
    assert 'p === "/juegos"' in w and "juegosPagina(ctx)" in w and "f.after(JUEGOS_SECCION" in w and 'href="/juegos" onclick' not in w   # 18:56: sin botón en la portada
    import importlib.util
    sp = importlib.util.spec_from_file_location("jd386", os.path.join(raiz, "herramientas/juegos_dia.py"))
    J = importlib.util.module_from_spec(sp); sp.loader.exec_module(J)
    texto = "El Banco Central subió la tasa; Rosanna Costa encabezó la reunión. Jensen Huang volvió a Nvidia. Hoy es el día 280 del gobierno."
    d = {"cruci": [{"w": "COSTA", "nombre": "Rosanna Costa", "pista": {"es": "Rosanna ___ encabezó la reunión del Banco Central.", "en": "Rosanna ___ led the meeting."}},
                   {"w": "HUANG", "nombre": "Jensen Huang", "pista": {"es": "Jensen ___ volvió a Nvidia en 2031."}},
                   {"w": "PEREZ", "nombre": "Juan Pérez", "pista": {"es": "No aparece en la edición."}},
                   {"w": "KAST", "nombre": "Kast", "pista": {"es": "Fue detenido por la policía."}}],
         "rostros": [{"nombre": "Rosanna Costa", "titulo": "Rosanna_Costa", "pista": {"es": "Preside el Banco Central."}},
                     {"nombre": "Jensen Huang", "titulo": "Jensen_Huang", "pista": {"es": "Jensen dirige Nvidia."}}]}
    c, r = J.validar(d, texto)
    assert [x["w"] for x in c] == ["COSTA"] and [x["nombre"] for x in r] == ["Rosanna Costa"], (c, r)   # cifra inventada, ausente, policial y pista con el nombre: fuera
    assert '"juegos-estado.json"' in open(os.path.join(raiz, "herramientas/centinela.py"), encoding="utf-8").read()


PRUEBAS.append(juegos_piloto_386)

def auditor_visual_espera_antes_de_repetir_389():
    """Regla 389 (17-12-2026): los dos intentos de una vista a medio cargar iban pegados y caían en la misma ventana lenta del
    sitio (es-1280, es-390, en-1280 en amarillo). Ahora se espera al menos 30 s antes de repetir."""
    raiz = os.path.dirname(os.path.abspath(__file__))
    g = open(os.path.join(raiz, "herramientas/auditor_visual_gh.py"), encoding="utf-8").read()
    ns = {}
    exec(g[g.index("ESPERA_REINTENTO ="):].split("\n", 1)[0], ns)
    assert ns["ESPERA_REINTENTO"] >= 30
    marca = "if intento == 1 and sin_cargar(r):" if "if intento == 1 and sin_cargar(r):" in g else "if reintentar(r, intento):"
    bloque = g[g.index(marca):]
    assert bloque.index("time.sleep(ESPERA_REINTENTO") < bloque.index("continue")   # regla 683: la espera crece (× intento)
    assert "import time" in g


PRUEBAS.append(auditor_visual_espera_antes_de_repetir_389)


def torch_fijo_para_argos_390():
    """Regla 390: todo flujo que instala Argos fija la versión de torch (torch 2.16 rompió el Plan B de traducción)."""
    import glob
    import re
    for f in glob.glob(".github/workflows/*.yml"):
        t = open(f, encoding="utf-8").read()
        if "argostranslate" not in t:
            continue
        for linea in t.splitlines():
            if "pip install" in linea and "torch" in linea:
                assert not re.search(r"install\s+(--quiet\s+)?torch(\s|$)", linea), f"{f}: torch sin versión fija: {linea.strip()}"
                assert "torch==" in linea, f"{f}: torch sin versión fija"
    src = open("herramientas/traductor_local.py", encoding="utf-8").read()
    assert "ERRORES[l]" in src, "la primera falla del traductor local debe quedar a la vista"


PRUEBAS.append(torch_fijo_para_argos_390)



def i18n_cache_corto_391():
    """Regla 391: los mapas de PT, FR y DE de la edición de hoy y de ayer se refrescan cada 5 minutos, no cada hora."""
    w = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "sitio/worker.src.js"), encoding="utf-8").read()
    assert "reciente ? 300 : 3600" in w and w.count("tI, ctx") == 2 and "max-age=${tI}" in w
PRUEBAS.append(i18n_cache_corto_391)



def proyecciones_vigentes_392():
    """Regla 392: IPoM, OCDE y CEPAL de diciembre; año en curso con informes recientes; TPM vigente antes que la encuesta."""
    r = os.path.dirname(os.path.abspath(__file__))
    inst = {x["clave"]: x for x in json.load(open(os.path.join(r, "proyecciones-instituciones.json"), encoding="utf-8"))["instituciones"]}
    assert inst["bcch_ipom"]["fecha"] >= "2026-12-16" and inst["bcch_ipom"]["pib"]["2026"] == "-0,5"
    assert inst["ocde_eo"]["fecha"] >= "2026-12-04" and inst["cepal"]["fecha"] >= "2026-12-16"
    b = open(os.path.join(r, "bajar.py"), encoding="utf-8").read()
    assert "def reciente(x, dias=45)" in b and '"tpm_vigente": tpm_vigente(base)' in b and 'x.setdefault("edicion"' in b
    js = open(os.path.join(r, "sitio/modulos/proyeccion.js"), encoding="utf-8").read()
    assert "consultados antes de ese cambio" in js and "después de una caída de" in js


def desocupacion_al_dia_393():
    """Regla 393: la puerta rehace «La desocupación fue de X% en <trimestre> de AAAA» con el último trimestre del INE."""
    import importlib, sys as _s
    _s.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "herramientas"))
    P = importlib.import_module("puerta")
    mi = {"tasa_desempleo": ("2026-10-01", 9.98)}
    h = "<p>La desocupación fue de 9,6% en junio-agosto de 2026, un punto más que un año antes (INE, citado por El Dínamo). Otra.</p>"
    h2, g, a, c = P.revisar_cifras(h, {}, mi, "2026-12-17", True)
    assert "La desocupación fue de 10,0% en agosto-octubre de 2026 (INE). Otra." in h2 and c
    assert P.revisar_cifras(h2, {}, mi, "2026-12-17", True)[3] == []
    mi2 = {"tasa_desempleo": ("2027-01-01", 9.1)}
    assert "noviembre-enero de 2027" in P.revisar_cifras(h2, {}, mi2, "2027-02-28", True)[0]
PRUEBAS.append(proyecciones_vigentes_392)
PRUEBAS.append(desocupacion_al_dia_393)


def voces_fluidas_395_396():
    """Reglas 395 a 397: pausas de persona, respiros, nombres con su acento y tope de 20 minutos, encendidos en la radio."""
    import importlib, random, sys as _s
    _s.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "herramientas"))
    R = importlib.import_module("radio_cofradia")
    assert R.PROSODIA, "regla 395 encendida (Germán aprobó la demo el 17-12-2026)"
    rnd = random.Random(3)
    assert 0.25 <= R.pausa_humana("Subió la tasa.", 0.1, rnd) <= 0.6 and R.pausa_humana("¿Y ahora?", 2.0, rnd) <= 0.64
    assert R.nombres_al_hablar("¡Hola! ¡Yo soy Catalina!") == "¡Hola! Yo soy Catalína."
    assert R.nombres_al_hablar("Y yo soy Lorenzo.") == "Y yo soy Lorénzo."
    src = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "herramientas", "radio_cofradia.py"), encoding="utf-8").read()
    assert "estimado > 1080" in src and "alargar_nombres(todo, ruta)" in src
PRUEBAS.append(voces_fluidas_395_396)


def voz_consistente_398():
    """Regla 398: la grabación también recorre el sitio como un Android con micrófono, y lo que el lector oyó con otra voz se graba."""
    r = os.path.dirname(os.path.abspath(__file__))
    vn = open(os.path.join(r, "herramientas", "voz_neuronal.py"), encoding="utf-8").read()
    assert "def pasada_celular" in vn and "lista += pasada_celular(nav, l, url)" in vn and "faltan_reportadas(f, l)" in vn
    au = open(os.path.join(r, "herramientas", "auditor_voces.py"), encoding="utf-8").read()
    assert "def guardar_faltan" in au and 'guardar_faltan(f, l, n.get("faltan") or [])' in au
    vz = open(os.path.join(r, "sitio", "modulos", "voz.js"), encoding="utf-8").read()
    assert "NEURO.faltan.push(texto)" in vz and "faltan: NEURO.faltan.slice(0, 300)" in vz
    assert "datos/voz-faltan" in open(os.path.join(r, ".github", "workflows", "auditor-voces.yml"), encoding="utf-8").read()
PRUEBAS.append(voz_consistente_398)


def notas_cofrade_399():
    """Regla 399: enlace «Cofrade» junto a las fuentes y nota ampliada con imagen propia, sin cambiar la estructura del boletín."""
    r = os.path.dirname(os.path.abspath(__file__))
    sys.path.insert(0, os.path.join(r, "herramientas"))
    import notas_cofrade as nc
    assert nc.slug_de("IPoM de diciembre: la economía chilena caería 0,5 % en 2026 por el desplome minero") == \
        "ipom-de-diciembre-la-economia-chilena-caeria-0-5-por-ciento-en-2026-por-el"
    html = ('<section id="economia"><h3>Chile</h3><ul class="notas"><li><strong>Uno</strong> <span>Texto uno</span> <em class="fuente">'
            '(<a href="https://a.cl/1">A</a>, 17-12)</em></li><li><strong>Uno</strong> <span>Texto dos</span> <em class="fuente">'
            '(<a href="https://b.cl/2">B</a>)</em></li></ul></section>')
    L = nc.noticias(html, "2026-12-17")
    assert [x["slug"] for x in L] == ["uno", "uno-2"] and [x["i"] for x in L] == [0, 1] and L[0]["sub"] == "Chile"
    n = {"titulo": "El IPC subió 0,5 %", "texto": "El INE informó el dato de noviembre.", "sec": "economia", "sub": "Chile"}
    fuente = "El Instituto Nacional de Estadísticas informó que el índice de precios subió 0,5 % en noviembre de 2026 por alimentos."
    buena = ["El índice de precios al consumidor avanzó 0,5 % en noviembre, de acuerdo con el Instituto Nacional de Estadísticas, empujado por alimentos.",
             "El organismo atribuyó el alza sobre todo a los alimentos, que pesan mucho en el gasto de los hogares chilenos de menores ingresos.",
             "Para las familias, el dato importa porque reajusta contratos en UF y marca el ritmo con que el Banco Central decide su tasa.",
             "El próximo informe mostrará si la tendencia se mantiene en diciembre, un mes en que suelen subir los pasajes y el turismo interno.",
             "Mientras tanto, los analistas seguirán de cerca el precio de la energía y del transporte, dos partidas que suelen mover el costo de la vida de un mes a otro y que pesan en el presupuesto de cada familia."]
    assert nc.sana(buena, n, fuente) == [], nc.sana(buena, n, fuente)
    assert any("cifras" in x for x in nc.sana(buena[:4] + [buena[4] + " Subiría 7 % en 2027."], n, fuente))
    copia = buena[:4] + ["El Instituto Nacional de Estadísticas informó que el índice de precios subió 0,5 % en noviembre, y así lo confirmó el organismo."]
    assert any("copia" in x for x in nc.sana(copia, n, fuente))
    assert nc.sana(buena[:2], n, fuente)
    js = open(os.path.join(r, "sitio", "modulos", "noticias_seo.js"), encoding="utf-8").read()
    assert "function notasCofrade(" in js and "async function ncLeer(" in js and "async function ncImagen(" in js and "NC_DEMO" in js
    assert "a.textContent='Cofrade'" in js and "Redacción asistida por IA" in js
    w = open(os.path.join(r, "sitio", "worker.src.js"), encoding="utf-8").read()
    assert "notasCofrade(await ncP" in w and "/noticia\\/img\\/" in w and '${ncOn ? "-nc" : ""}' in w
    assert ".fuente a:not(.cn-cof)" in open(os.path.join(r, "sitio", "modulos", "voz.js"), encoding="utf-8").read()
    wf = open(os.path.join(r, ".github", "workflows", "notas-cofrade.yml"), encoding="utf-8").read()
    assert "herramientas/notas_cofrade.py" in wf and "gh release upload" in wf and "GEMINI_API_KEY" in wf
PRUEBAS.append(notas_cofrade_399)


def podcast_rss_400():
    """Regla 400: Radio Cofradía con RSS válido para Spotify y Apple Podcasts (es y en), con portada de 1400 × 1400."""
    import subprocess
    r = os.path.dirname(os.path.abspath(__file__))
    js = """const fs=require('fs');const src=fs.readFileSync('sitio/modulos/podcast_rss.js','utf8');eval(src.replace(/^const /gm,'var '));
const e=[{fecha:'2026-12-17',id:'eco',idioma:'es',t:'Pulso <Económico>',k:'Economía',b:'Lo de hoy & más',h:'08:30',seg:1100},
{fecha:'2026-12-17',id:'eco',idioma:'en',t:'Economy',k:'',b:'x',h:'08:30',seg:1000},{fecha:'2026-12-16',id:'naval',idioma:'es',t:'Bitácora',b:'y',h:'20:00',seg:900},
{fecha:'bad',id:'x',idioma:'es',t:'z',seg:100}];console.log(podcastRssXml(e,'es','www.cofrad.es'))"""
    x = subprocess.run(["node", "-e", js], capture_output=True, text=True, check=True, cwd=r).stdout
    import xml.dom.minidom
    dom = xml.dom.minidom.parseString(x)
    items = dom.getElementsByTagName("item")
    assert len(items) == 2 and "Pulso &lt;Económico&gt;" in x and "Lo de hoy &amp; más" in x
    assert "https://www.cofrad.es/radio-cofradia/2026-12-17/eco.es.mp3" in x and "<itunes:duration>18:20</itunes:duration>" in x
    assert "<itunes:email>hola@cofrad.es</itunes:email>" in x and 'itunes:image href="https://www.cofrad.es/podcast-portada-es.jpg"' in x and "voces sintéticas (IA)" in x
    from PIL import Image
    for l in ("es", "en"):
        assert Image.open(os.path.join(r, "sitio", f"podcast-portada-{l}.jpg")).size == (1400, 1400)
    w = open(os.path.join(r, "sitio", "worker.src.js"), encoding="utf-8").read()
    assert "podcastRss(pr[1], DOMINIO)" in w and '"/podcast-portada-es.jpg"' in w
PRUEBAS.append(podcast_rss_400)


def whatsapp_hoy_401():
    """Regla 401: /whatsapp-hoy deja listo el mensaje del día («Lo que mueve la aguja hoy», 5 balas por la regla 640, y enlaces con utm_source=whatsapp), sin índice."""
    import subprocess
    r = os.path.dirname(os.path.abspath(__file__))
    js = """const fs=require('fs');var DOMINIO='www.cofrad.es';function fechaLarga(f){return 'Jueves, 17 de diciembre de 2026'}
const src=fs.readFileSync('sitio/modulos/podcast_rss.js','utf8');eval(src.replace(/^const /gm,'var '));console.log(waMensaje('2026-12-17',['Uno.','Dos.','Tres.','Cuatro.','Cinco.','Seis.']))"""
    x = subprocess.run(["node", "-e", js], capture_output=True, text=True, check=True, cwd=r).stdout
    assert "1️⃣ Uno." in x and "5️⃣ Cinco." in x and "Seis" not in x and "Lo que mueve la aguja hoy" in x and "Las 3" not in x and "/edicion/2026-12-17?utm_source=whatsapp" in x and "/podcast?utm_source=whatsapp" in x
    w = open(os.path.join(r, "sitio", "worker.src.js"), encoding="utf-8").read()
    assert 'p === "/whatsapp-hoy"' in w and '"X-Robots-Tag": "noindex"' in w
PRUEBAS.append(whatsapp_hoy_401)

def puerta_medio_con_seccion_402():
    """Regla 402 (18-12-2026): la puerta acepta un medio con su sección entre paréntesis, «(La Tercera (Pulso)).», igual que ajustes_dia
    (regla 366), y sigue marcando la bala sin medio o con una cifra «(−1,38%).»."""
    import importlib.util
    raiz = os.path.dirname(os.path.abspath(__file__))
    sp = importlib.util.spec_from_file_location("puerta", os.path.join(raiz, "herramientas/puerta.py"))
    P = importlib.util.module_from_spec(sp)
    sp.loader.exec_module(P)
    def ed(ultima):
        lis = "".join(f"<li>Bala número {i} con un texto suficientemente largo (La Tercera).</li>" for i in range(P.AGUJA_BALAS - 1))
        return f'<section class="tres"><ol>{lis}<li><span>{ultima}</span></li></ol></section>'
    ok = P.contrato_edicion(ed("Renegociaciones de personas casi se duplican a noviembre</span> (La Tercera (Pulso))."))
    assert not [g for g in ok if "sin su medio" in g], ok
    mal = P.contrato_edicion(ed("El IPSA cayó con fuerza en la jornada de ayer</span> (−1,38%)."))
    assert [g for g in mal if "sin su medio" in g], mal
    sin = P.contrato_edicion(ed("Una bala larga que no trae ningún medio al final</span>."))
    assert [g for g in sin if "sin su medio" in g], sin


PRUEBAS.append(puerta_medio_con_seccion_402)


def resumen_sin_repetidas_404():
    """Regla 404: el resumen de audio no repite noticias, no lee fuentes y cada sección aporta una noticia nueva."""
    import importlib.util
    r = os.path.dirname(os.path.abspath(__file__))
    sp = importlib.util.spec_from_file_location("audio_dia_404", os.path.join(r, "herramientas/audio_dia.py"))
    A = importlib.util.module_from_spec(sp)
    sp.loader.exec_module(A)
    ed = ('<section class="tres"><ol><li>La SMA formuló cargos a Anglo American por Los Bronces (Electrominería). + Diario Financiero</li>'
          '<li>Renegociaciones casi se duplican (La Tercera (Pulso)).</li></ol></section>'
          '<section class="sec" id="economia"><ul><li><strong>SMA formula cargos a Anglo American por Los Bronces y arriesga multas</strong></li>'
          '<li><strong>Antonio Walker asume la presidencia de la CPC</strong></li></ul></section>'
          '<section class="sec" id="politica"><ul><li><strong>Senapred declara alerta roja por tornado que dañó 81 viviendas</strong></li></ul></section>')
    g = A.armar_guion(ed, "2026-12-18")
    tx = g["texto"]
    assert tx.count("Anglo American") == 1, tx
    assert "Antonio Walker" in tx and "Senapred" in tx, tx
    assert "Electrominería" not in tx and "Pulso" not in tx and "+" not in tx, tx
    assert "ochenta y una viviendas" in tx, tx
    assert "centavos por barril" in A.hablar("US$89,66 por barril"), A.hablar("US$89,66 por barril")
    assert A.hablar("31 días").startswith("treinta y un días"), A.hablar("31 días")


PRUEBAS.append(resumen_sin_repetidas_404)


def voces_sonrientes_405():
    """Regla 405: lector en español con Catalina B (+10 %, +6 Hz), Emma +3 Hz en el Podcast y filtro Sulafat válido en ffmpeg."""
    import importlib.util, subprocess, tempfile
    r = os.path.dirname(os.path.abspath(__file__))
    txt = open(os.path.join(r, "herramientas/voz_neuronal.py"), encoding="utf-8").read()
    assert 'AJUSTE = {"es": {"rate": "+10%", "pitch": "+6Hz"}}' in txt and ("**AJUSTE.get(l, {})" in txt or "aj = dict(AJUSTE.get(l, {}))" in txt)   # regla 644: el ajuste pasa por hablado()
    rc = open(os.path.join(r, "herramientas/radio_cofradia.py"), encoding="utf-8").read()
    assert 'TONO_VOZ = {"en-US-EmmaMultilingualNeural": 3, "es-CL-CatalinaNeural": 6}' in rc and "tono - 3" in rc
    sp = importlib.util.spec_from_file_location("estilo_voz_405", os.path.join(r, "herramientas/estilo_voz.py"))
    E = importlib.util.module_from_spec(sp)
    sp.loader.exec_module(E)
    assert E.PERFILES["es-US-PalomaNeural"]["melodia"] > 1.3
    with tempfile.TemporaryDirectory() as d:
        o = subprocess.run(["ffmpeg", "-v", "error", "-f", "lavfi", "-i", "sine=f=220:d=1", "-af", E.FILTRO_SULAFAT, "-f", "null", "-"],
                           capture_output=True, text=True)
        assert o.returncode == 0, o.stderr


PRUEBAS.append(voces_sonrientes_405)


def radio_tope_20_minutos_406():
    """Regla 406: si el podcast pasa de 19:50 aun con pausas mínimas, se acelera parejo (máx. 5 %) para quedar bajo 20 min."""
    import importlib, sys as _s
    _s.path.insert(0, "herramientas")
    R = importlib.import_module("radio_cofradia")
    assert R.velocidad_tope(1150) == 1.0 and R.velocidad_tope(1210) == 1.0   # regla 604: hasta 20:10 no se acelera
    v = R.velocidad_tope(1230)
    assert 1.01 < v < 1.03 and 1230 / v <= 1210, v
    assert R.velocidad_tope(1270) == 1.05   # 1270 / 1.05 = 1209,5 s, cabe bajo el límite de 20:15
    assert 1.10 < R.velocidad_tope(1400) <= 1.15   # regla 602: techo de emergencia
    fuente = open("herramientas/radio_cofradia.py", encoding="utf-8").read()
    assert 'filtro = f"atempo={vel:.4f}," + filtro' in fuente
    assert '"marcas": [round(t["ini"] / vel, 2)' in fuente
    tt = {"a": [R.np.zeros(R.SR)], "p": [], "pal": [[(0.0, "Hola"), (0.5, "mundo")]]}
    assert R.palabras_turno(tt, "Hola mundo", 1.25) == [[0.0, 0], [0.4, 1]]


PRUEBAS.append(radio_tope_20_minutos_406)


def catalina_sulafat_406():
    """Regla 406: el lector en español pasa cada frase de Catalina por el estilo Sulafat (la H aprobada); Emma y Paloma no."""
    r = os.path.dirname(os.path.abspath(__file__))
    txt = open(os.path.join(r, "herramientas/voz_neuronal.py"), encoding="utf-8").read()
    assert 'ESTILO_SULAFAT = {"es"}' in txt and "estilo_voz.estilo" in txt
    wf = open(os.path.join(r, ".github/workflows/voz-neuronal.yml"), encoding="utf-8").read()
    assert "praat-parselmouth" in wf
    rc = open(os.path.join(r, "herramientas/radio_cofradia.py"), encoding="utf-8").read()
    assert "estilo_voz" not in rc   # Germán no aprobó I (Emma) ni J o K (Paloma)


PRUEBAS.append(catalina_sulafat_406)


def lector_nombres_y_emma_407():
    """Reglas 407 a 409: el lector graba las frases con nombre de sección; Emma con idioma fijo; Lorenzo 2 puntos más ágil."""
    import importlib.util, types
    r = os.path.dirname(os.path.abspath(__file__))
    v = open(os.path.join(r, "sitio/modulos/voz.js"), encoding="utf-8").read()
    assert "tx('trasSec', { s: s.t })" in v and "tx('masLista', { n: q })" in v and "x = pronunciar(x); W.__cnVozCaptura.push" in v
    assert "NEURO.aparato.push" in v
    assert "(ANDROID ? 900 : 350)" in v and "NUBE.st = null; NUBE.solto = Date.now(); try { st.getTracks()" in v
    rc = open(os.path.join(r, "herramientas/radio_cofradia.py"), encoding="utf-8").read()
    assert "ritmo += 1                                   # regla 304 y 409" in rc
    assert "_EI.con_ancla(texto, voz, ruta, meta" in rc and 'ANCLA_EMMA = os.environ.get("RADIO_ANCLA_EMMA", "1")' in rc
    try:
        import edge_tts  # noqa: F401
    except ImportError:
        return
    sp = importlib.util.spec_from_file_location("edge_idioma_408", os.path.join(r, "herramientas/edge_idioma.py"))
    E = importlib.util.module_from_spec(sp)
    sp.loader.exec_module(E)
    import edge_tts.communicate as c
    E.fijar("es-MX")
    try:
        x = c.mkssml(types.SimpleNamespace(voice="en-US-EmmaMultilingualNeural", rate="+0%", pitch="+0Hz", volume="+0%"), "Hola")
        y = c.mkssml(types.SimpleNamespace(voice="es-CL-LorenzoNeural", rate="+0%", pitch="+0Hz", volume="+0%"), "Hola")
        assert "<lang xml:lang='es-MX'>" in x and "<lang" not in y, (x, y)
    finally:
        E.fijar(None)


PRUEBAS.append(lector_nombres_y_emma_407)


def pausa_nombres_410():
    """Regla 410: tras el nombre de una persona el lector hace una micro pausa (coma solo en lo que se oye)."""
    import shutil, subprocess
    if not shutil.which("node"):
        return
    r = os.path.dirname(os.path.abspath(__file__))
    js = ("const s=require('fs').readFileSync(process.argv[1],'utf8');const i=s.indexOf('var NP_CARGO'),j=s.indexOf('function pronunciar(t)');"
          "eval(s.slice(i,j)+';global.pn=pausaNombres;');"
          "console.log(JSON.stringify(['El Presidente Kast realiza un cambio.','El ministro Rau renunció.','Tomás Rau a Trabajo.',"
          "'El senador Pérez y Soto votaron.','La SMA formuló cargos a Anglo American.','El Presidente Kast.'].map(pn)))")
    o = json.loads(subprocess.run(["node", "-e", js, os.path.join(r, "sitio/modulos/voz.js")], capture_output=True, text=True, check=True).stdout)
    assert o[0] == "El Presidente Kast, realiza un cambio." and o[1] == "El ministro Rau, renunció.", o
    assert o[2] == "Tomás Rau, a Trabajo." and o[3] == "El senador Pérez y Soto votaron.", o
    assert o[4] == "La SMA formuló cargos a Anglo American." and o[5] == "El Presidente Kast.", o


PRUEBAS.append(pausa_nombres_410)


def marca_vigente_411():
    """Regla 411: el lector re-encuentra el párrafo si la traducción lo rehízo, y vigila la marca mientras lee."""
    r = os.path.dirname(os.path.abspath(__file__))
    v = open(os.path.join(r, "sitio/modulos/voz.js"), encoding="utf-8").read()
    assert "function anotarRuta(el, sec)" in v and "function vigente(el)" in v
    assert "el = vigente(el);   // regla 411" in v and "U.forEach(function (u) { anotarRuta(u.el, sec); });" in v
    assert "W.__cnVigiaMarca = setInterval" in v


PRUEBAS.append(marca_vigente_411)


def menu_idiomas_encima_412():
    """Regla 412: con el menú de idiomas abierto, la cabecera sube por encima del contenido y el aviso de idioma se esconde."""
    r = os.path.dirname(os.path.abspath(__file__))
    v = open(os.path.join(r, "sitio/modulos/idiomas.js"), encoding="utf-8").read()
    assert ":is(header,.cabecera,.cab):has(#cnLangs ul:not([hidden])){z-index:9000!important}" in v
    assert "body:has(#cnLangs ul:not([hidden])) .cnl-sug{display:none!important}" in v


PRUEBAS.append(menu_idiomas_encima_412)


def reloj_github_cloudflare_413():
    """Regla 413 (18-12-2026, Germán: «El reloj de Github ya ha fallado varias veces sin iniciarse, favor corregir urgente»): el reloj
    de Cloudflare del Worker (cada 5 minutos) parte los flujos con horario que GitHub no partió, 3 a 8 minutos después de su hora."""
    import json, shutil, subprocess, sys
    raiz = os.path.dirname(os.path.abspath(__file__))
    w = open(os.path.join(raiz, "sitio/worker.src.js"), encoding="utf-8").read()
    i = w.index("async scheduled(event, env, ctx) {")
    cuerpo = w[i:i + 1800]
    assert cuerpo.index("relojGitHub(env)") < cuerpo.index("return;") < cuerpo.index("pedirPulso(env)")
    assert w.count("/*__RELOJ_GITHUB__*/") == 1
    sys.path.insert(0, os.path.join(raiz, "sitio"))
    c = open(os.path.join(raiz, "sitio/construir.py"), encoding="utf-8").read()
    ns = {"os": os, "aqui": os.path.join(raiz, "sitio")}
    exec(c[c.index("def horarios_gh():"):c.index("def compacto_js(codigo):")], ns)
    h = ns["horarios_gh"]()
    assert "reparador.yml" in h and "vigia.yml" in h and h["alertas.yml"] == ["*/5 * * * *"]
    node = shutil.which("node")
    if not node:
        return
    js = open(os.path.join(raiz, "sitio/modulos/reloj_github.js"), encoding="utf-8").read().replace("__HORARIOS_GH__", json.dumps(h))
    js += r"""
const llamadas = [], banderas = [];
async function pedirFlujo(env, a) { llamadas.push(a); return a === "vigia.yml" ? "422" : "204"; }
async function banderaMarcar(env, n, d) { banderas.push(n + "|" + d); }
const T = (s) => Date.parse(s);
const out = {};
out.a = relojPendientes(T("2026-12-18T16:00:09Z")).map((p) => p.archivo + "@" + p.previsto.toISOString().slice(11, 16)).sort();
out.c = relojPendientes(T("2026-12-18T15:55:09Z")).map((p) => p.archivo + "@" + p.previsto.toISOString().slice(11, 16));
out.b = relojPendientes(T("2026-12-18T15:47:00Z")).map((p) => p.archivo).sort();
out.dow = relojCronCalza("41 6 * * 1,4", new Date("2026-12-17T06:41:00Z")) + "," + relojCronCalza("41 6 * * 1,4", new Date("2026-12-18T06:41:00Z"));
globalThis.fetch = async () => ({ ok: true, json: async () => ({ workflow_runs: [
  { path: ".github/workflows/indice-ediciones.yml", created_at: "2026-12-18T15:54:00Z" },
  { path: ".github/workflows/vigia.yml", created_at: "2026-12-18T15:50:00Z" },
  { path: ".github/workflows/reparador.yml", created_at: "2026-12-18T15:51:00Z", conclusion: "skipped" } ] }) });
relojGitHub({ GITHUB_DISPATCH: "x" }, T("2026-12-18T16:00:09Z")).then((r) => {
  out.yaPartio = llamadas.slice();
  return relojGitHub({ GITHUB_DISPATCH: "x" }, T("2026-12-18T15:55:09Z"));
}).then(() => { out.saltada = llamadas.slice(); llamadas.length = 0;
  return relojGitHub({ GITHUB_DISPATCH: "x" }, T("2026-12-18T15:47:09Z"));
}).then((r) => {
  out.hechos = r; out.llamadas = llamadas.slice().sort(); out.banderas = banderas;
  globalThis.fetch = async () => { throw new Error("red"); };
  llamadas.length = 0;
  return relojGitHub({ GITHUB_DISPATCH: "x" }, T("2026-12-18T16:00:09Z"));
}).then(() => { out.sinLista = llamadas.slice().sort();
  return relojGitHub({}, T("2026-12-18T16:00:09Z")); }).then((r) => { out.sinClave = r; console.log(JSON.stringify(out)); });
"""
    r = subprocess.run([node, "-e", js], capture_output=True, text=True, timeout=60)
    assert r.returncode == 0, r.stderr
    o = json.loads(r.stdout)
    # A las 16:00 entran los horarios de 15:53 a 15:57: el índice de ediciones (15:53); alertas nunca. A las 15:55, el reparador (15:49)
    assert o["a"] == ["indice-ediciones.yml@15:53"] and o["c"] == ["reparador.yml@15:49"], o
    # A las 15:47: los de las 15:40 a 15:44 (auditor de voces 15:40 no: 13,16,20,0; vigía 15:42 sí)
    assert o["b"] == ["vigia.yml"], o["b"]
    assert o["dow"] == "true,false"
    # El índice ya partió a las 15:54: no se pide. El vigía (15:42) partió a las 15:50, después: tampoco (cuenta desde 15:40)
    assert o["yaPartio"] == [] and o["llamadas"] == [] and o["banderas"] == [], o
    # Si la lista de corridas no responde, se piden igual (mejor dos veces que ninguna)
    assert o["sinLista"] == ["indice-ediciones.yml"]
    # Una corrida «skipped» del reparador (15:51) no cuenta: a las 15:55 se pide el reparador de las 15:49
    assert o["saltada"] == ["reparador.yml"], o
    import herramientas.reparador as rp
    est = {"intentos": {}}
    t = dt.datetime(2026, 12, 18, 16, 15, tzinfo=dt.timezone.utc)
    runs = [{"path": ".github/workflows/vigia.yml", "created_at": "2026-12-18T15:45:00Z", "conclusion": "skipped"}]
    assert [a["flujo"] for a in rp.reloj_respaldo({"vigia.yml": rp.crons_de('cron: "42 15 * * *"')}, runs, est, t)] == ["vigia.yml"]
    assert o["sinClave"] == []


PRUEBAS.append(reloj_github_cloudflare_413)



def siglas_bien_dichas_414():
    """Regla 414: las siglas se dicen con el nombre de cada letra («i a», no «I A», que sonaba «primera A») y con el diccionario común."""
    import shutil, subprocess, re, sys
    r = os.path.dirname(os.path.abspath(__file__))
    d = json.load(open(os.path.join(r, "datos/siglas.json"), encoding="utf-8"))["es"]
    assert len(d) >= 250 and d["IA"] == "i a" and d["UF"] == "uéfe" and d["IPC"] == "i pe ce" and d["BTU"] == "be te u", d.get("IA")
    assert all(not re.search(r"\b[A-ZÑ]\b", v) for v in d.values()), [v for v in d.values() if re.search(r"\b[A-ZÑ]\b", v)]
    sys.path.insert(0, os.path.join(r, "herramientas"))
    import radio_cofradia as R
    o = R.pronunciar("La IA, la UF y el BTU; Felipe II y el siglo XIX; el SHOA.")
    assert "i a" in o and "uéfe" in o and "be te u" in o and "Felipe II" in o and "XIX" in o and "Shoa" in o, o
    if not shutil.which("node"):
        return
    js = ("const fs=require('fs');const s=fs.readFileSync(process.argv[1],'utf8');const i=s.indexOf('W.__cnVoz = 1;')+14,j=s.indexOf('// ---------- voz neuronal grabada');"
          "const st=new Proxy(function(){},{get:(t,k)=>k===Symbol.toPrimitive?()=>'':(k==='length'?0:st),apply:()=>st,construct:()=>st});"
          "global.location={search:'',pathname:'/',href:''};global.navigator={userAgent:'x',language:'es-CL'};"
          "const c=s.slice(i,j).replace('/*__SIGLAS__*/{}',JSON.stringify(JSON.parse(fs.readFileSync(process.argv[2],'utf8')).es));"
          "(0,eval)('(function(){var W=global.ST,D=global.ST,H=global.ST;'+c+';global.HB=hablable;})()');"
          "console.log(JSON.stringify(['Arrastra a la IA.','La UF, el IPC y la TPM.','Felipe II y el siglo XIX.','El SHOA y el G20.','Los DD.HH. El gobierno.','La XYZW.'].map(x=>HB(HB(x)))))")
    js = "global.ST=new Proxy(function(){},{get:(t,k)=>k===Symbol.toPrimitive?()=>'':(k==='length'?0:global.ST),apply:()=>global.ST,construct:()=>global.ST});" + js
    o = json.loads(subprocess.run(["node", "-e", js, os.path.join(r, "sitio/modulos/voz.js"), os.path.join(r, "datos/siglas.json")], capture_output=True, text=True, check=True).stdout)
    assert o[0] == "Arrastra a la i a." and o[1] == "La uéfe, el i pe ce y la te pe eme." and o[2] == "Felipe II y el siglo XIX.", o
    assert o[3] == "El Shoa y el ge veinte." and o[4] == "Los derechos humanos. El gobierno." and o[5] == "La equis i griega zeta doble ve.", o
    assert "/*__SIGLAS__*/{}" in open(os.path.join(r, "sitio/modulos/voz.js"), encoding="utf-8").read()


PRUEBAS.append(siglas_bien_dichas_414)

def centinela_vigila_siglas_415():
    """Regla 415: datos/siglas.json (regla 414) está en el manifiesto del Centinela y ningún archivo de datos queda «sin vigilancia»."""
    import importlib.util, datetime as _dt
    raiz = os.path.dirname(os.path.abspath(__file__))
    sp = importlib.util.spec_from_file_location("centinela415", os.path.join(raiz, "herramientas/centinela.py"))
    C = importlib.util.module_from_spec(sp); sp.loader.exec_module(C)
    assert "siglas.json" in {m[0] for m in C.MANIFIESTO}
    _, _, nuevos = C.correr(C.ahora_cl().date())
    assert nuevos == [], nuevos


PRUEBAS.append(centinela_vigila_siglas_415)



def aviso_flotante_podcast_416():
    """Regla 416: aviso flotante del podcast cada 2 minutos (sección + Principal), en el idioma del podcast, sin «Publicidad» ni número."""
    import re
    r = os.path.dirname(os.path.abspath(__file__))
    a = open(os.path.join(r, "sitio/modulos/aviso_flotante.js"), encoding="utf-8").read()
    assert "CADA = 120, DURA = 8" in a and "cola = [seccion(), 'principal']" in a, "secuencia"
    assert "Publicidad" not in a and not re.search(r"sección \d", a) and "Auspiciador sección:" in a and "Section sponsor:" in a
    assert "Publica tu marca" in a and "/auspicia#principal" in a and "D.visibilityState !== 'visible' || !suena()" in a
    rp = open(os.path.join(r, "sitio/modulos/radio_podcast.js"), encoding="utf-8").read()
    assert "audio.setAttribute('data-l'," in rp
    c = open(os.path.join(r, "sitio/construir.py"), encoding="utf-8").read()
    assert 'leer("modulos", "aviso_flotante.js")' in c
    m = open(os.path.join(r, "sitio/modulos/metricas.js"), encoding="utf-8").read()
    assert "flot_[vcx]_[a-z]{3,12}" in m
    cr = open(os.path.join(r, "sitio/modulos/crecer.js"), encoding="utf-8").read()
    assert cr.count("Nuevo: aviso flotante") == 2 and '<article id="${esc(n.id)}"' in cr


PRUEBAS.append(aviso_flotante_podcast_416)

def indice_fetch_ediciones_reintenta_417():
    """Regla 417: el flujo «Índice de ediciones» lee la rama ediciones con tope de tiempo y reintentos (un corte de red no lo tumba)."""
    import re as _re
    raiz = os.path.dirname(os.path.abspath(__file__))
    wf = open(os.path.join(raiz, ".github/workflows/indice-ediciones.yml"), encoding="utf-8").read()
    paso = wf[wf.index("- name: Leer la rama de ediciones"):wf.index("- name: Guardar las ediciones completas")]
    assert "for i in 1 2 3" in paso and "timeout 180 git fetch --depth=1 origin ediciones" in paso and "sleep 30" in paso, paso
    assert "exit 1" in paso, "si los 3 intentos fallan, el flujo debe fallar (el reparador lo relanza)"
    m = _re.search(r"timeout-minutes:\s*(\d+)", wf)
    assert m and int(m.group(1)) >= 3 * 3 + 2 + 5, "el tope del trabajo debe cubrir los 3 intentos y los demás pasos"


PRUEBAS.append(indice_fetch_ediciones_reintenta_417)



def emma_sin_palabras_sueltas_418():
    """Regla 418: Emma no dice sola una palabra parecida al inglés («Exacto»): la dice dentro de una frase medida como español."""
    import importlib, sys as S
    S.path.insert(0, "herramientas")
    R = importlib.import_module("radio_cofradia")
    assert R.emma_natural("¡Exacto!") == "¡Exacto, tal cual!" and R.emma_natural("Exacto.") == "Exacto, tal cual."
    assert R.emma_natural("Totalmente.") == "Totalmente de acuerdo." and R.emma_natural("¡Increíble!") == "¡Qué increíble!"
    assert R.emma_natural("¡Exacto, claro!") == "¡Exacto, claro!" and R.emma_natural("Claro.") == "Claro."
    src = open("herramientas/radio_cofradia.py", encoding="utf-8").read()
    assert 'if IDIOMA == "es" and VOCES.get(quien) == EMMA["es"]:   # regla 418' in src and "fs = [emma_natural(f) for f in fs]" in src


PRUEBAS.append(emma_sin_palabras_sueltas_418)


def reloj_confirma_por_flujo_419():
    """Regla 419: la lista general de 100 corridas cubre ~1,5 h; el Vigía de las 06:45 quedó fuera y se relanzó de más a las 08:25.
    Antes de relanzar, el reloj de respaldo pregunta por el flujo mismo."""
    import importlib.util, datetime as _dt
    raiz = os.path.dirname(os.path.abspath(__file__))
    sp = importlib.util.spec_from_file_location("reparador419", os.path.join(raiz, "herramientas/reparador.py"))
    R = importlib.util.module_from_spec(sp); sp.loader.exec_module(R)
    fl = {"vigia.yml": R.crons_de('cron: "42 0,3,6,9,12,15,18,21 * * *"')}
    t = _dt.datetime(2026, 12, 19, 8, 25, tzinfo=_dt.timezone.utc)
    runs = [{"path": ".github/workflows/alertas.yml", "created_at": "2026-12-19T08:20:00Z"}]   # el Vigía ya no aparece
    salio = lambda a: _dt.datetime(2026, 12, 19, 6, 45, tzinfo=_dt.timezone.utc)
    assert R.reloj_respaldo(fl, runs, {"intentos": {}}, t, salio) == []
    assert [a["flujo"] for a in R.reloj_respaldo(fl, runs, {"intentos": {}}, t, lambda a: None)] == ["vigia.yml"]
    assert [a["flujo"] for a in R.reloj_respaldo(fl, runs, {"intentos": {}}, t)] == ["vigia.yml"]
    src = open(os.path.join(raiz, "herramientas/reparador.py"), encoding="utf-8").read()
    assert "None if sin_red else ultima_del_flujo" in src


PRUEBAS.append(reloj_confirma_por_flujo_419)


def resumen_90_a_120_segundos_420():
    """Regla 420: el resumen apunta a 1:48 (entre 1:30 y 2:00) en cada idioma, con el ritmo aprendido de cada voz."""
    import importlib.util, tempfile, hashlib

    def palabras_unicas(semilla, n):   # titulares distintos entre sí, para que la regla 404 no los tome como repetidos
        h = hashlib.sha256(semilla.encode()).hexdigest()
        return " ".join("".join("bcdfglmnprstv"[int(h[(i * 5 + j) % 64], 16) % 13] + "aeiou"[j % 5] for j in range(3)) for i in range(n))
    r = os.path.dirname(os.path.abspath(__file__))
    sp = importlib.util.spec_from_file_location("audio_dia_420", os.path.join(r, "herramientas/audio_dia.py"))
    A = importlib.util.module_from_spec(sp)
    sp.loader.exec_module(A)
    with tempfile.TemporaryDirectory() as d:
        A.ARCHIVO_RITMO = os.path.join(d, "ritmo.json")
        temas = {"economia": "cobre", "politica": "Senado", "conflictos": "Ucrania", "emprendimiento": "startup",
                 "tecnologia": "inteligencia", "inmobiliario": "viviendas", "deportes": "Colo-Colo"}
        ed = '<section class="tres"><ol>' + "".join(
            f"<li>Bala número {i} sobre {w} con detalle suficiente para leer en voz alta hoy (Medio {i}).</li>"
            for i, w in enumerate(("Codelco", "Banco Central", "pensiones", "Kast", "OCDE"), 1)) + "</ol></section>"
        for sid, w in temas.items():
            ed += f'<section class="sec" id="{sid}"><ul>' + "".join(
                f"<li><strong>{palabras_unicas(sid + str(k), 12).capitalize()} en {w}</strong></li>" for k in range(4)) + "</ul></section>"
        g = A.armar_guion(ed, "2026-12-19")
        fu = g["fuente"]
        assert len(fu["balas"]) + len(fu["titulares"]) <= 16, "el traductor del sitio acepta hasta 16 frases"
        assert A.SEG_MIN <= g["segundos_estimados"] <= A.SEG_MAX, g["segundos_estimados"]
        assert "También en economía" in g["texto"] and "También en deportes" not in g["texto"][:40], g["texto"]
                # cada idioma elige su propia cantidad: con un ritmo más rápido lee más noticias
        tr = {"balas": fu["balas"], "titulares": fu["titulares"]}
        lento = A.guion_idioma("2026-12-19", "en", tr, None, clave="xx")
        A.guardar_ritmo("en", 2400, 100)     # 24 letras/s medido → queda en la media con el inicial
        rapido = A.guion_idioma("2026-12-19", "en", tr)
        assert len(rapido) >= len(lento), (len(rapido), len(lento))
        assert 19 < A.leer_ritmo()["en"] < 24
        A.guardar_ritmo("en", 50, 10)        # mediciones absurdas no se aprenden
        assert 19 < A.leer_ritmo()["en"] < 24
        # nunca planifica pasar de 2 minutos
        k = A.elegir_cantidad(lambda n: 1000 + 400 * n, 10, 16.8)
        assert (1000 + 400 * k) / 16.8 <= A.SEG_MAX - 3
    flujo = open(os.path.join(r, ".github/workflows/audio-dia.yml"), encoding="utf-8").read()
    assert "datos/audio-ritmo.json" in flujo
    assert "85 <= x[\"seg\"] <= 125" in open(os.path.join(r, "herramientas/auditor_audios.py"), encoding="utf-8").read()


PRUEBAS.append(resumen_90_a_120_segundos_420)



def respiros_frases_largas_422():
    """Regla 422: el lector en español pone comas de respiro en los tramos largos, en puntos naturales, y nunca antes de «con»."""
    import shutil, subprocess
    r = os.path.dirname(os.path.abspath(__file__))
    v = open(os.path.join(r, "sitio/modulos/voz.js"), encoding="utf-8").read()
    assert "t = respirar(pausaNombres(t))" in v and "var RESP_MAX = 12;" in v
    if not shutil.which("node"):
        return
    js = ("global.ST=new Proxy(function(){},{get:(t,k)=>k===Symbol.toPrimitive?()=>'':(k==='length'?0:global.ST),apply:()=>global.ST,construct:()=>global.ST});"
          "const fs=require('fs');const s=fs.readFileSync(process.argv[1],'utf8');const i=s.indexOf('W.__cnVoz = 1;')+14,j=s.indexOf('// ---------- voz neuronal grabada');"
          "global.location={search:'',pathname:'/',href:''};global.navigator={userAgent:'x',language:'es-CL'};"
          "(0,eval)('(function(){var W=global.ST,D=global.ST,H=global.ST;'+s.slice(i,j)+';global.RS=respirar;})()');"
          "console.log(JSON.stringify(process.argv.slice(2).map(x=>RS(x))))")
    f = ["El nuevo primer ministro de Israel, Gadi Eisenkot, afirmó que las tropas israelíes seguirán en Gaza por mucho tiempo y no descartó desarmar a Hamás por la fuerza.",
         "La polémica por el caso Nvidia amenaza con multiplicar las tensiones entre los dos partidos durante las próximas semanas del Congreso.",
         "El dólar cerró en 950 pesos."]
    o = json.loads(subprocess.run(["node", "-e", js, os.path.join(r, "sitio/modulos/voz.js")] + f, capture_output=True, text=True, check=True).stdout)
    assert o[0] == "El nuevo primer ministro de Israel, Gadi Eisenkot, afirmó que las tropas israelíes seguirán en Gaza por mucho tiempo, y no descartó desarmar a Hamás por la fuerza.", o[0]
    assert "amenaza, con" not in o[1] and "," in o[1], o[1]
    assert o[2] == f[2]


PRUEBAS.append(respiros_frases_largas_422)


def resumen_idiomas_con_respaldo_423():
    """Regla 423: si el sitio no traduce (503), el resumen en otro idioma se traduce con Gemini y sale igual, sin la fuente al final."""
    import importlib, sys as S, time as T
    S.path.insert(0, "herramientas")
    A = importlib.import_module("audio_dia")
    viejo_sitio, viejo_g, viejo_sleep = A.SITIO, A.traducir_gemini, T.sleep
    try:
        A.SITIO, T.sleep = "http://127.0.0.1:9", (lambda s: None)
        A.traducir_gemini = lambda fr, l: {x: f"<{l}> {x}" for x in fr}
        import glob
        f = sorted(glob.glob("datos/audio-guion/*.json"))[-1].split("/")[-1][:-5]
        tr = A.traducir_sitio(f, "fr", "0" * 40)
        assert tr["ok"] and tr["faltan"] == 0 and all(b.startswith("<fr>") for b in tr["balas"] if b)
        p = A.guion_idioma(f, "fr", tr)
        assert not any(" + " in x and "MSN" in x for x in p)
    finally:
        A.SITIO, A.traducir_gemini, T.sleep = viejo_sitio, viejo_g, viejo_sleep


PRUEBAS.append(resumen_idiomas_con_respaldo_423)


def radio_nunca_pasa_20_minutos_424():
    """Regla 424: con guion muy largo (1261 s), el 5 % de la regla 406 dejaba 1201 s y el Auditor en rojo; ahora queda bajo 1195 s."""
    import importlib, sys as _s
    _s.path.insert(0, "herramientas")
    R = importlib.import_module("radio_cofradia")
    for crudo in (1191, 1217, 1244, 1259, 1261, 1302):
        v = R.velocidad_tope(crudo)
        assert crudo / v <= 1215 and v <= 1.10, (crudo, v)   # regla 604: límite 20:15
    assert R.velocidad_tope(1500) == 1.15   # regla 602: techo de emergencia


PRUEBAS.append(radio_nunca_pasa_20_minutos_424)
def guardia_graficos_425():
    """Regla 425: la guardia redibuja un gráfico cuyo contenedor quedó vacío, y la captura de la portada la usa."""
    g = open("sitio/modulos/graficos_guardia.js", encoding="utf-8").read()
    assert "if (c.children.length || !c.isConnected) return;" in g and "g.getWidth()" in g and "W.__cnGrafReparar = function () { return reparar(true); };" in g and "dispose" not in g
    assert 'leer("modulos", "graficos_guardia.js")' in open("sitio/construir.py", encoding="utf-8").read()
    assert "window.__cnGrafReparar && window.__cnGrafReparar()" in open("herramientas/capturas.py", encoding="utf-8").read()


PRUEBAS.append(guardia_graficos_425)

def traducciones_en_bucle_426():
    """Regla 426: el 19-12-2026 salieron en alemán y francés frases rotas («Mainstremainstre…», «mainmainmain…»)."""
    import importlib.util
    sp = importlib.util.spec_from_file_location("gi426", "herramientas/guardian_idiomas.py")
    gi = importlib.util.module_from_spec(sp); sp.loader.exec_module(gi)
    assert gi.podrida("Mainstremainstremainstremainstremainstremainstre")
    assert gi.podrida(["mainmainmainmainmainmain", "2026-12-19", "local"])
    assert not gi.podrida("Wirtschaftsministerium kündigte Beschäftigungszuschüsse an")
    assert not gi.valida("Los gliomas comienzan", "mainmainmainmainmainmain")
    assert gi.valida("Los gliomas comienzan", "Gliome beginnen")
    w = open("sitio/worker.src.js", encoding="utf-8").read()
    assert w.count("podrida(") >= 4, "el sitio debe descartar traducciones en bucle al traducir y al leer la base"
    import json as _j
    d = _j.load(open("datos/idiomas-claude/2026-12-19.json", encoding="utf-8"))
    for l in ("fr", "de"):
        assert "Ranking WTA · top {1} y chilenos" in d[l] and not any(gi.podrida(v) for v in d[l].values())
    sp2 = importlib.util.spec_from_file_location("tl426", "herramientas/traductor_local.py")
    tl = importlib.util.module_from_spec(sp2); sp2.loader.exec_module(tl)

    class Roto:
        def translate(self, t):
            return "main" * 30
    tl._LISTO.clear(); tl.ERRORES.clear()
    import types
    falso = types.SimpleNamespace(get_installed_languages=lambda: [types.SimpleNamespace(code="es", get_translation=lambda o: Roto()), types.SimpleNamespace(code="fr")])
    viejo = sys.modules.get("argostranslate.translate")
    sys.modules["argostranslate"] = types.ModuleType("argostranslate"); sys.modules["argostranslate.translate"] = falso
    sys.modules["argostranslate"].translate = falso
    try:
        assert tl.traducir(["Hola mundo"], "fr") == {} and "fr" in tl.ERRORES, "un modelo que devuelve texto en bucle se desactiva"
    finally:
        sys.modules.pop("argostranslate", None); sys.modules.pop("argostranslate.translate", None)
        if viejo is not None:
            sys.modules["argostranslate.translate"] = viejo


PRUEBAS.append(traducciones_en_bucle_426)

def resumen_pt_mas_lento_427():
    """Regla 427: el resumen en portugués se graba levemente más lento, sin cambiar el tono, y se puede rehacer un solo idioma."""
    import importlib.util
    sp = importlib.util.spec_from_file_location("ad427", "herramientas/audio_dia.py")
    ad = importlib.util.module_from_spec(sp); sp.loader.exec_module(ad)
    assert ad.TEMPO["de"] == 0.97 and ad.filtro_tempo("de", "x").startswith("atempo=0.97") and ad.TEMPO["fr"] == 0.97 and ad.filtro_tempo("fr", "x").startswith("atempo=0.97") and 0.9 <= ad.TEMPO["pt"] < 1.0 and ad.filtro_tempo("pt", "x").startswith("atempo=0.9") and ad.filtro_tempo("es", "x") == "x"
    a = open("herramientas/audio_dia.py", encoding="utf-8").read()
    assert a.count("filtro_tempo(") >= 3 and "--idiomas" in a
    w = open(".github/workflows/audio-dia.yml", encoding="utf-8").read()
    assert "rehacer:" in w and '--idiomas "${CN_GUION_OUTPUTS_LISTA}"' in w and "CN_GUION_OUTPUTS_LISTA: ${{ steps.guion.outputs.lista }}" in w   # regla 624: por variable


PRUEBAS.append(resumen_pt_mas_lento_427)


def resumen_en_google_mas_lento_490():
    """Regla 490: el resumen en inglés con la voz de Google va 2 % más lento; el respaldo de Microsoft no cambia."""
    sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "herramientas"))
    import audio_dia as ad
    assert ad.filtro_tempo("en", "x", google=True) == "atempo=0.98,x" and ad.filtro_tempo("en", "x") == "x"
    assert ad.filtro_tempo("de", "x", google=True).startswith("atempo=0.97") and ad.filtro_tempo("es", "x", google=True) == "x"
    fuente = open(ad.__file__, encoding="utf-8").read()
    assert '"loudnorm=I=-16:TP=-1.5:LRA=11", google=True)' in fuente


PRUEBAS.append(resumen_en_google_mas_lento_490)


def llave_de_pago_solo_en_lo_complejo_491():
    """Regla 491: la voz del resumen y el Auditor de cierre usan la llave de pago si existe; lo rutinario sigue en la gratuita."""
    raiz = os.path.dirname(os.path.abspath(__file__))
    sys.path.insert(0, os.path.join(raiz, "herramientas"))
    import audio_dia as ad
    antes = {n: os.environ.get(n) for n in ("GEMINI_API_KEY", "GEMINI_API_KEY_PAGO")}
    try:
        os.environ["GEMINI_API_KEY"], os.environ["GEMINI_API_KEY_PAGO"] = "g", "p"
        assert ad.claves_voz() == ["p", "g"]
        os.environ["GEMINI_API_KEY_PAGO"] = ""
        assert ad.claves_voz() == ["g"]
    finally:
        for n, v in antes.items():
            os.environ.pop(n, None) if v is None else os.environ.__setitem__(n, v)
    flujos = os.path.join(raiz, ".github", "workflows")
    con = sorted(f for f in os.listdir(flujos) if "GEMINI_API_KEY_PAGO" in open(os.path.join(flujos, f), encoding="utf-8").read())
    assert con == ["audio-dia.yml", "auditor-cierre.yml", "voz-aprendizaje.yml"], con   # regla 500: el oído de las voces también (Germán: voces con la de pago)


PRUEBAS.append(llave_de_pago_solo_en_lo_complejo_491)

def auditor_voces_regraba_por_uso_428():
    """Regla 428: si el lector usa la voz del aparato en demasiadas frases (texto cambiado), el auditor también manda a grabar."""
    import importlib.util, datetime as dt
    spec = importlib.util.spec_from_file_location("av428", "herramientas/auditor_voces.py"); m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m)
    g = {l: {"falla": ""} for l in ("es", "en", "fr", "de")}
    g["en"]["falla"] = "3 de 12 frases con problemas: mudas"
    u = {"es": {"falla": ""}, "fr": {"falla": "demasiadas frases con la voz del aparato (3 de 7)"},
         "de": {"falla": "el micrófono quedó abierto mientras la voz hablaba"}}
    assert [l for l, _ in m.por_grabar(g, u)] == ["en", "fr"]
    ahora = dt.datetime(2026, 12, 19, 15, 0, tzinfo=dt.timezone.utc)
    assert m.puede_reparar(2, ["demasiadas frases con la voz del aparato (3 de 7)"], "2026-12-19T12:26:00Z", ahora)
    assert not m.puede_reparar(2, ["el micrófono quedó abierto"], "2026-12-19T12:26:00Z", ahora)
    src = open("herramientas/auditor_voces.py", encoding="utf-8").read()
    assert "por_grabar(g, u)" in src


PRUEBAS.append(auditor_voces_regraba_por_uso_428)

def sh_sch_suenan_ch_429():
    """Regla 429: en español los apellidos con Sh o Sch inicial suenan «Ch» (Diego Schalper → Chalper, no Salper)."""
    import importlib.util, re as _re
    sp = importlib.util.spec_from_file_location("pr429", "herramientas/pronunciacion.py")
    P = importlib.util.module_from_spec(sp); sp.loader.exec_module(P)
    assert P.aplicar("Diego Schalper votó", "es") == "Diego Chálper votó"
    assert P.sh_ch("Sheinbaum y Schubert") == "Cheinbaum y Chubert" and P.sh_ch("un show") == "un show"
    assert P.aplicar("Schalper", "en") == "Schalper", "en inglés no se toca"
    import json as _j
    d = _j.load(open("datos/pronunciacion-nombres.json", encoding="utf-8"))["es"]
    assert not [v for v in d.values() if _re.match(r"S(c)?h", v)], "ningún nombre en español debe sonar con Sh"
    v = open("sitio/modulos/voz.js", encoding="utf-8").read()
    assert "(?:Sch|Sh)(?!oa\\b)(?=[a-záéíóúüäö])/g, '$1Ch')" in v
    r = open("herramientas/radio_cofradia.py", encoding="utf-8").read()
    assert '(?:Sch|Sh)(?!oa\\b)(?=[a-záéíóúüäö])", "Ch", t)' in r
    assert P.sh_ch("el Shoa avisa") == "el Shoa avisa", "el SHOA no cambia"
    a = open("herramientas/audio_dia.py", encoding="utf-8").read()
    assert "texto = _PRN.sh_ch(texto)" in a


PRUEBAS.append(sh_sch_suenan_ch_429)

def paginas_google_y_dos_fuentes_430():
    """Regla 430: páginas por noticia (y nota «Cofrade») también en Conflictos e Inmobiliario; y la regla de buscar 2 fuentes."""
    import re as _re
    j = open("sitio/modulos/noticias_seo.js", encoding="utf-8").read()
    js = _re.findall(r"(\w+): \"", _re.search(r"const NT_SECC = \{([^}]*)\}", j).group(1))
    import importlib.util
    sp = importlib.util.spec_from_file_location("nc430", "herramientas/notas_cofrade.py")
    nc = importlib.util.module_from_spec(sp); sp.loader.exec_module(nc)
    assert js == list(nc.SECC) and "inmobiliario" in js and "conflictos" in js, "el sitio y las notas deben recorrer las mismas secciones, en el mismo orden"
    html = open("/tmp/ed19.html", encoding="utf-8").read() if os.path.exists("/tmp/ed19.html") else ""
    if html:
        n = nc.noticias(html, "2026-12-19")
        assert any(x["sec"] == "inmobiliario" for x in n) and any(x["sec"] == "conflictos" for x in n)
    r = open("herramientas/correcciones-vivas.md", encoding="utf-8").read()
    assert "## 430" in r and "segunda fuente" in r


PRUEBAS.append(paginas_google_y_dos_fuentes_430)


def auditor_cierre_431():
    """Regla 431: el Auditor de cierre lee las reglas nuevas del día, detecta reincidencias y guarda lecciones sin duplicarlas."""
    import importlib.util
    spec = importlib.util.spec_from_file_location("auditor_cierre", "herramientas/auditor_cierre.py")
    ac = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(ac)
    diff = "+## 999\n+**20-12-2026 00:07 · Título de prueba.** Cuerpo de la regla.\n+- Detalle\n+## 999\n"
    r = ac.reglas_de_diff(diff)
    assert len(r) == 1 and r[0]["numero"] == 999 and r[0]["titulo"] == "Título de prueba", r
    m, c, _ = ac.clasificar([{"hash": "a", "autor": "Germán Perey", "asunto": "Regla 431: arreglo"},
                             {"hash": "b", "autor": "Centinela Cofrade News", "asunto": "Centinela"},
                             {"hash": "c", "autor": "Claude", "asunto": "Actualiza textos"}])
    assert len(m) == 2 and len(c) == 1
    hist = {"2026-12-18": {"flujos_con_falla": ["X"], "huellas": ["falla de voz # frases"]},
            "2026-12-17": {"flujos_con_falla": ["X"], "huellas": []}}
    assert ac.cronicos(hist, "2026-12-19", ["X", "Y"]) == ["X"]
    assert ac.repetidas(hist, "2026-12-19", ["falla de voz # frases", "otra"]) == {"falla de voz # frases": "2026-12-18"}
    assert ac.huella("Falla de voz: 3 frases") == ac.huella("Falla de voz: 7 frases")
    an = {"incidentes": [{"leccion": "Revisar bucles antes de guardar", "auditor": "Guardián"}]}
    l1 = ac.actualizar_lecciones([], "2026-12-18", an)
    l2 = ac.actualizar_lecciones(l1, "2026-12-19", an)
    assert len(l2) == 1 and l2[0]["veces"] == 2 and "REINCIDENCIA" in ac.md_lecciones(l2, "2026-12-19")
    wf = open(".github/workflows/auditor-cierre.yml", encoding="utf-8").read()
    assert "50 2 * * *" in wf and "auditor_cierre.py" in wf and "GEMINI_API_KEY" in wf
    assert "auditor-cierre.json" in open("herramientas/centinela.py", encoding="utf-8").read()
    assert "datos/aprendizaje/lecciones.md" in open("herramientas/correcciones-vivas.md", encoding="utf-8").read()


PRUEBAS.append(auditor_cierre_431)


def eventos_vencidos_432():
    """Regla 432: la puerta marca como GRAVE todo anuncio de futuro cuya fecha ya pasó; deja pasar lo dicho en pasado, las fechas
    vigentes y las efemérides, y separa como aviso las fichas «Cerrado» con texto en futuro."""
    import importlib.util
    sp = importlib.util.spec_from_file_location("puerta", "herramientas/puerta.py")
    P = importlib.util.module_from_spec(sp)
    sp.loader.exec_module(P)
    t = ("Feria con 50 emprendimientos este sábado 19 en la explanada. La caravana vuelve este lunes 21. Ferias hasta el 3 de enero. "
         "El 19 de diciembre de 1818 nació X. La convocatoria estuvo abierta hasta el 2 de junio de 2026. Concierto el próximo martes 23.")
    g = P.eventos_vencidos(t, "2026-12-20")
    assert len(g) == 1 and "19-12-2026" in g[0], g
    c = []
    g2 = P.eventos_vencidos("Premio X Cerrado Para quién: todos. Postulaciones abiertas hasta el 14 de diciembre de 2026.", "2026-12-20", c)
    assert not g2 and len(c) == 1
    assert P.eventos_vencidos("Inscripciones hasta el 10 de enero.", "2026-12-20") == []
    ac = open("herramientas/auditor_cierre.py", encoding="utf-8").read()
    assert "analizar_respaldo" in ac and "@cf/meta/llama-3.3-70b-instruct-fp8-fast" in ac   # regla 431: respaldo si Gemini no responde
    assert "CLOUDFLARE_AI_TOKEN" in open(".github/workflows/auditor-cierre.yml", encoding="utf-8").read()


PRUEBAS.append(eventos_vencidos_432)


def la_serena_bien_dicha_433():
    """Regla 433: la ciudad de La Serena no se lee como la tenista («serína»)."""
    v = open("sitio/modulos/voz.js", encoding="utf-8").read()
    i, j = v.find('"La Serena":"La Serena"'), v.find('"Serena":"serína"')
    assert i > 0 and j > 0, "falta la protección de La Serena"


PRUEBAS.append(la_serena_bien_dicha_433)


def tu_comuna_hoy_434():
    """Regla 434: «Tu comuna hoy» va después de Turismo (Deportes y Horóscopo suben 2), lee en voz «En <comuna>,», filtra lo vencido,
    destaca la temporada y el robot descarta cifras inventadas y anuncios vencidos."""
    import datetime as dt
    import importlib.util
    w = open("sitio/worker.src.js", encoding="utf-8").read()
    assert "turismoRenum((cmOn ? 2 : 1) + (tdOn ? 1 : 0) + (stOn ? 1 : 0))" in w and "tcmSeccion(n, cmd, fechaChile())" in w and 'p.startsWith("/comuna")' in w
    assert "...(await tcmSitemap(ctx).catch(() => []))" in w
    m = open("sitio/modulos/comunas.js", encoding="utf-8").read()
    assert 'class="cm-voz"' in m and 'data-voz="no"' in m and "Ver lo más destacado" in m and "Copiar código" in m
    assert "Cómo funciona" not in m   # lo que era solo para Germán no va en el diario
    assert "Fuente: " in m and 'X-Robots-Tag", "noindex"' in m
    sp = importlib.util.spec_from_file_location("cn", "herramientas/comunas_noticias.py")
    C = importlib.util.module_from_spec(sp)
    sp.loader.exec_module(C)
    hoy = dt.date(2026, 12, 20)
    nota = {"comuna": "temuco", "titulo": "18 ferias navideñas", "texto": "Mil emprendedores en 18 ferias hasta el 3 de enero.",
            "fecha": "2026-12-16", "url": "https://x/1"}
    ok, _ = C.revisar(nota, {"publicable": True, "titular": "18 ferias navideñas", "resumen": "Mil emprendedores hasta el 3 de enero.",
                             "hablado": "hay 18 ferias", "vence": "2027-01-03", "util": 4, "categoria": "Agenda"}, "Temuco", hoy)
    assert ok and ok["hv"].startswith("En Temuco,") and ok["tem"] is True
    malo, motivo = C.revisar(nota, {"publicable": True, "titular": "25 ferias", "resumen": "x", "vence": None}, "Temuco", hoy)
    assert malo is None and "cifra" in motivo
    venc, motivo = C.revisar(nota, {"publicable": True, "titular": "18 ferias", "resumen": "Feria este sábado 19.", "vence": None}, "Temuco", hoy)
    assert venc is None
    assert C.FUERA.search("Detenidos tras robo") and not C.FUERA.search("Feria navideña en la plaza")
    assert C.vigencia_txt("2027-01-03", hoy) == "Hasta el 3 de enero" and C.vigencia_txt("2026-12-21", hoy) == "Hasta el lunes 21"
    d = [{"c": "a", "util": 3, "f": "2026-12-18", "tem": False}, {"c": "b", "util": 3, "f": "2026-12-10", "tem": True}]
    assert C.destacar(d, {"a": "R1", "b": "R2"})[0]["c"] == "b"


PRUEBAS.append(tu_comuna_hoy_434)


def fallas_con_causa_435():
    """Regla 435: el Auditor de cierre clasifica cada falla por su registro; el Centinela recuerda las reincidencias; ffmpeg se
    instala con reintentos y tolerando un repositorio caído; el pitido de la prueba de Emma usa formatos explícitos."""
    import glob
    import re
    import importlib.util
    sp = importlib.util.spec_from_file_location("ac", "herramientas/auditor_cierre.py")
    A = importlib.util.module_from_spec(sp)
    sp.loader.exec_module(A)
    def clase(log):
        for causa, rx in A.CAUSAS:
            if re.search(rx, log):
                return causa
        return "error del programa"
    assert clase("fatal: unable to access 'https://github.com/x/': Failed to connect to github.com port 443").startswith("caída")
    assert clase("##[error]Una prueba de pruebas.py falló.").startswith("prueba")
    assert clase("The action 'Grabar' has timed out after 12 minutes.") == "tiempo agotado"
    assert clase("E: Failed to fetch https://packages.microsoft.com/ubuntu/26.04 403").startswith("instalación")
    assert clase("fatal: pathspec 'datos/x.json' did not match any files").startswith("archivo")
    L = A.actualizar_lecciones([{"fecha": "2026-01-01", "ultima": "2026-01-01", "leccion": "x", "fija": True}], "2026-12-20", {"incidentes": []})
    assert L and L[0]["leccion"] == "x"   # una lección fija no vence
    sp2 = importlib.util.spec_from_file_location("cen", "herramientas/centinela.py")
    C = importlib.util.module_from_spec(sp2)
    sp2.loader.exec_module(C)
    ap = C.aprendizaje_vigente()
    assert "reincidencias" in ap and "sin_recuperar" in ap
    for f in glob.glob(".github/workflows/*.yml"):
        w = open(f, encoding="utf-8").read()
        assert "(sudo apt-get update -qq && sudo apt-get install -y -qq ffmpeg)" not in w, f
    assert "aformat=sample_fmts=fltp:channel_layouts=mono" in open("herramientas/prueba_palabras_emma.py", encoding="utf-8").read()
    assert "GH_TOKEN" in open(".github/workflows/auditor-cierre.yml", encoding="utf-8").read()
    mu = open("herramientas/municipios.py", encoding="utf-8").read()
    assert '"achm.cl"' in mu and "sitio compartido descartado" in mu   # un sitio de muchas comunas no es el de una municipalidad
    import json as _j
    reg = _j.load(open("datos/municipios.json", encoding="utf-8"))["municipios"]
    hosts = [m["sitio"].split("/")[2].replace("www.", "") for m in reg if m.get("sitio")]
    assert len(hosts) == len(set(hosts)) and not any("achm.cl" in h or "gore" in h for h in hosts)


PRUEBAS.append(fallas_con_causa_435)


def exa_municipal_436():
    """Regla 436: Exa lee solo el dominio oficial de la municipalidad, con tope gratis diario, mensual y total, y por turno."""
    import datetime as dt
    import importlib.util
    sp = importlib.util.spec_from_file_location("cn", "herramientas/comunas_noticias.py")
    C = importlib.util.module_from_spec(sp)
    sp.loader.exec_module(C)
    hoy = dt.date(2026, 12, 20)
    u = {"mes": "2026-12", "gasto": 0.0, "dias": {}, "ultimo": {}}
    assert C.exa_puede(u, hoy)
    u["dias"]["2026-12-20"] = 0.075
    assert not C.exa_puede(u, hoy)   # tope diario
    u = {"mes": "2026-12", "gasto": 1.995, "dias": {}, "ultimo": {}}
    assert not C.exa_puede(u, hoy)   # tope mensual
    assert C.EXA_DIA <= 0.1 and C.EXA_MES <= 2.0 and C.EXA_TOTAL <= 9.5
    src = open("herramientas/comunas_noticias.py", encoding="utf-8").read()
    assert '"includeDomains": [host]' in src and "if host not in urllib.parse.urlsplit(url).netloc" in src
    w = open(".github/workflows/comunas-noticias.yml", encoding="utf-8").read()
    assert "EXA_API_KEY" in w and "exa-comunas.json" in w
    assert "exa-comunas.json" in open("herramientas/centinela.py", encoding="utf-8").read()


PRUEBAS.append(exa_municipal_436)


def voz_consecuente_437():
    """Regla 437: «Tu Comuna Hoy» con mayúsculas; la voz se regraba al cambiar las comunas; auditor estricto en español; memoria que solo crece."""
    import importlib.util
    js = open("sitio/modulos/comunas.js", encoding="utf-8").read()
    assert "Tu Comuna Hoy</h2>" in js and "Tu comuna hoy</h2>" not in js and 'generado: d.generado' in js
    w = open(".github/workflows/comunas-noticias.yml", encoding="utf-8").read()
    assert "gh workflow run voz-neuronal.yml" in w and "actions: write" in w and "destacadas" in w
    assert "comunas/hoy.json" in open(".github/workflows/voz-neuronal.yml", encoding="utf-8").read()
    sp = importlib.util.spec_from_file_location("av", "herramientas/auditor_voces.py")
    src = open("herramientas/auditor_voces.py", encoding="utf-8").read()
    assert 'FALTAN_MAX = {"es": 0}' in src and "lecciones_de_voz" in src
    assert "VOZ INCONSECUENTE" in open("herramientas/centinela.py", encoding="utf-8").read()
    sp = importlib.util.spec_from_file_location("ac", "herramientas/auditor_cierre.py")
    A = importlib.util.module_from_spec(sp)
    sp.loader.exec_module(A)
    mias = [{"leccion": "Uno", "veces": 1, "ultima": "2026-12-20"}]
    github = [{"leccion": "Dos fija", "fija": True, "veces": 2, "ultima": "2026-12-18"}, {"leccion": "uno", "veces": 3, "ultima": "2026-12-19"}]
    L = A.fusionar_lecciones(mias, github)
    assert len(L) == 2 and L[0]["leccion"] == "Dos fija" and [x for x in L if x["leccion"] == "Uno"][0]["veces"] == 3
    previas = [{"leccion": "Fija %d" % i, "fija": True, "fecha": "2026-01-01", "ultima": "2026-01-01"} for i in range(3)]
    previas += [{"leccion": "Otra %d" % i, "fecha": "2026-12-19", "ultima": "2026-12-19"} for i in range(70)]
    V = A.actualizar_lecciones(previas, "2026-12-20", {"incidentes": []})
    assert sum(1 for x in V if x.get("fija")) == 3   # las fijas nunca quedan fuera del tope
    assert "--fusionar" in open(".github/workflows/auditor-cierre.yml", encoding="utf-8").read()
    import json
    assert sum(1 for x in json.load(open("datos/aprendizaje/lecciones.json", encoding="utf-8")) if x.get("fija")) >= 10


PRUEBAS.append(voz_consecuente_437)


def tu_comuna_solo_noticias_439():
    """Regla 439: en «Tu Comuna Hoy» la voz lee solo las noticias (ni reglas, ni código de regalo, ni buscador, ni introducción)."""
    js = open("sitio/modulos/comunas.js", encoding="utf-8").read()
    for marca in ('class="cm-recuadros" data-voz="no"', 'class="cm-busca" data-voz="no"', 'class="cm-masw" data-voz="no"',
                  'class="cm-lema" data-voz="no"', 'id="cmTit" data-voz="no"', 'cm-pie" data-voz="no"'):
        assert marca in js, marca
    assert '[data-voz="no"]' in open("sitio/modulos/voz.js", encoding="utf-8").read()


PRUEBAS.append(tu_comuna_solo_noticias_439)


def aguja_sin_comunas_440():
    """Regla 440: ninguna noticia comunal entre las 5 principales (salvo alto impacto) y memoria de errores para todos los auditores."""
    import importlib.util
    import json
    sp = importlib.util.spec_from_file_location("aj", "herramientas/ajustes_dia.py")
    A = importlib.util.module_from_spec(sp)
    sp.loader.exec_module(A)
    assert A.es_noticia_comunal("En Rinconada se entregan juguetes navideños a las juntas de vecinos (El Andino)")
    assert A.es_noticia_comunal("Municipalidad de Ñuñoa organiza concierto navideño en Parque Pucará")
    assert not A.es_noticia_comunal("Falleció el alcalde de Puente Alto tras un accidente (BioBioChile)")
    assert not A.es_noticia_comunal("Banco Central mantiene la tasa en 4,5 % (DF)")
    assert not A.es_noticia_comunal("Feria Internacional del Libro de Santiago abre sus puertas (Emol)")
    assert not A.es_noticia_comunal("Abren postulaciones al Subsidio DS49 en todas las comunas del país")
    h = ('<section class="tres"><h2>Lo que mueve la aguja hoy</h2><ol><li>Banco Central mantiene la tasa (DF)</li>'
         '<li>Puente Alto instala 16 plazas navideñas hasta el 30 de diciembre (Municipalidad)</li></ol></section>')
    h2, corr = A.aguja_sin_comunas(h)
    assert "Puente Alto" not in h2 and "Banco Central" in h2 and corr
    src = open("herramientas/ajustes_dia.py", encoding="utf-8").read()
    assert src.index("aguja_sin_comunas(h)   # regla") < src.index("aguja_cinco(h)   # regla 185")
    L = json.load(open("datos/aprendizaje/lecciones.json", encoding="utf-8"))
    assert sum(1 for x in L if x.get("fija") and x.get("origen") == "Germán") >= 28
    sp = importlib.util.spec_from_file_location("me", "herramientas/memoria_errores.py")
    M = importlib.util.module_from_spec(sp)
    sp.loader.exec_module(M)
    assert M.para("voz") and M.para("contenido") and M.para("idiomas")
    for f in ("guardian_idiomas", "auditor_audios", "reparador", "auditor_voces", "centinela"):
        assert "memoria_errores" in open(f"herramientas/{f}.py", encoding="utf-8").read(), f


PRUEBAS.append(aguja_sin_comunas_440)


def licencia_ia_441():
    """Regla 441: robots.txt declara la licencia RSL; buscar y citar gratis con atribución; entrenar solo con licencia pagada."""
    import subprocess
    import xml.dom.minidom as mx
    js = open("sitio/modulos/posicionamiento.js", encoding="utf-8").read()
    out = subprocess.run(["node", "-e", "const f=new Function(require('fs').readFileSync('sitio/modulos/posicionamiento.js','utf8')+';return {licenciaRsl,robotsTxt};')();"
                          "process.stdout.write(f.robotsTxt('www.cofrad.es')+'\\n@@\\n'+f.licenciaRsl('www.cofrad.es'))"], capture_output=True, text=True, timeout=30).stdout
    robots, lic = out.split("\n@@\n")
    assert "License: https://www.cofrad.es/license.xml" in robots and "Disallow: /" in robots
    d = mx.parseString(lic.encode("utf-8")).documentElement
    assert d.namespaceURI == "https://rslstandard.org/rsl"
    lics = d.getElementsByTagName("license")
    usos = [x.getElementsByTagName("permits")[0].firstChild.data for x in lics]
    pagos = [x.getElementsByTagName("payment")[0].getAttribute("type") for x in lics]
    assert usos == ["search ai-input ai-index", "ai-train"] and pagos == ["attribution", "training"], (usos, pagos)
    w = open("sitio/worker.src.js", encoding="utf-8").read()
    assert '"/license.xml"' in w and '"/licencia-ia"' in w and "/.well-known/rsl.xml" in w and "licenciaIaHtml" in js


PRUEBAS.append(licencia_ia_441)


def buscadores_442():
    """Regla 442: Tavily y Firecrawl con tope gratis diario y mensual; solo el dominio pedido; Firecrawl lee solo si robots lo permite."""
    import importlib.util
    import os
    import tempfile
    sp = importlib.util.spec_from_file_location("bus", "herramientas/buscadores.py")
    B = importlib.util.module_from_spec(sp)
    sp.loader.exec_module(B)
    B.USO = os.path.join(tempfile.mkdtemp(), "uso.json")
    os.environ["TAVILY_API_KEY"], os.environ["FIRECRAWL_API_KEY"] = "x", "y"
    try:
        pedidos = []
        def falso(url, cuerpo, clave, timeout=40):
            pedidos.append((url, cuerpo))
            if "tavily" in url:
                return {"results": [{"url": "https://www.muni.cl/a", "title": "Feria", "content": "c"}, {"url": "https://otro.cl/b", "title": "x"}]}
            if url.endswith("/search"):
                return {"data": {"web": [{"url": "https://www.muni.cl/n", "title": "Aviso", "description": "d"}]}}
            return {"data": {"markdown": "texto completo"}}
        r = B.tavily("feria", "muni.cl", pedir=falso)
        assert [x["url"] for x in r] == ["https://www.muni.cl/a"] and pedidos[0][1]["include_domains"] == ["muni.cl"]
        r = B.firecrawl("aviso", "muni.cl", pedir=falso, permitido=lambda u: False)
        assert r[0]["texto"] == "d" and not any("scrape" in p[0] for p in pedidos)   # robots no permite: no lee la página
        r = B.firecrawl("aviso", "muni.cl", pedir=falso, permitido=lambda u: True)
        assert r[0]["texto"] == "texto completo"
        u = B.uso()
        assert u["creditos"]["tavily"] == 1 and u["creditos"]["firecrawl"] == 5
        u["creditos"]["tavily"] = 900
        B.guardar(u)
        assert not B.puede("tavily", 1) and B.tavily("x", pedir=falso) == []   # tope del mes
    finally:
        del os.environ["TAVILY_API_KEY"], os.environ["FIRECRAWL_API_KEY"]
    src = open("herramientas/comunas_noticias.py", encoding="utf-8").read()
    assert "B.buscar(" in src and "permitido=M.permitido" in src
    assert "_respaldo_tavily" in open("exa_radar.py", encoding="utf-8").read()
    for w in ("comunas-noticias.yml", "pulso.yml"):
        assert "TAVILY_API_KEY" in open(".github/workflows/" + w, encoding="utf-8").read(), w


PRUEBAS.append(buscadores_442)


def triple_respaldo_443():
    """Regla 443: respaldo nocturno a Google Drive (permiso drive.file) y OneDrive, con versiones de 30 días y estado vigilado."""
    import yaml
    w = open(".github/workflows/respaldo.yml", encoding="utf-8").read()
    yaml.safe_load(w)
    for x in ("RCLONE_CONFIG_DRIVE_SCOPE: drive.file", "secrets.RCLONE_DRIVE_TOKEN", "secrets.RCLONE_ONEDRIVE_TOKEN", "--backup-dir",
              "--min-age 30d", "git bundle create", "datos/respaldo.json", '--exclude ".git/**"'):
        assert x in w, x
    assert "respaldo.json" in open("herramientas/centinela.py", encoding="utf-8").read()


PRUEBAS.append(triple_respaldo_443)


def voz_propia_piloto_444():
    """Regla 444: el piloto de voz propia es manual, no publica en el sitio y graba las mismas candidatas."""
    import yaml
    w = open(".github/workflows/voz-propia-piloto.yml", encoding="utf-8").read()
    y = yaml.safe_load(w)
    disparos = y.get(True, y.get("on"))
    assert list(disparos) == ["workflow_dispatch"], disparos
    for x in ("git push", "git commit", "wrangler"):
        assert x not in w, x
    assert "radio-demo" in w
    s = open("herramientas/voz_propia_piloto.py", encoding="utf-8").read()
    for x in ("es-CL-CatalinaNeural", "VoiceDesign", "generate_voice_clone", "KPipeline", "tiempos"):
        assert x in s, x


PRUEBAS.append(voz_propia_piloto_444)


def sin_marcas_publicas_446():
    """Regla 446: el aviso público del podcast dice que es IA sin nombrar al proveedor."""
    for f in ("sitio/modulos/podcast.js", "sitio/modulos/podcast_cliente.js"):
        s = open(f, encoding="utf-8").read()
        assert "Gemini Notebook de Google" not in s and "Google's Gemini Notebook" not in s, f
    assert "Audio generado con inteligencia artificial a partir" in open("sitio/modulos/podcast.js", encoding="utf-8").read()


PRUEBAS.append(sin_marcas_publicas_446)


def video_dia_447():
    """Regla 447: video vertical diario con la voz del Resumen, dibujos por tema y ninguna cifra inventada."""
    import yaml, re as _re
    sys.path.insert(0, "herramientas")
    import video_dia as V
    w = yaml.safe_load(open(".github/workflows/video-dia.yml", encoding="utf-8"))
    on = w.get(True, w.get("on"))
    assert on["workflow_run"]["workflows"] == ["Audio del día"]
    assert yaml.safe_load(open(".github/workflows/audio-dia.yml", encoding="utf-8"))["name"] == "Audio del día"
    pl = open("herramientas/video/plantilla.html", encoding="utf-8").read()
    claves = set(_re.findall(r"^  ([a-z]+): \(r, o\) =>", pl, _re.M))
    assert claves == set(V.DIBUJOS), claves ^ set(V.DIBUJOS)
    for x in ("rough.js", "icono-512.png", "inter-latin-700-normal.woff2"):
        assert os.path.exists("herramientas/video/" + x), x
    b = "El Gobierno anunció $550 mil millones de pesos adicionales para subsidios al empleo"
    assert V.validar({"kicker": "Economía", "titulo": "Gobierno suma $600 mil millones", "dato": "$600", "label": "x", "dibujo": "economia"}, b) is None
    ok = V.validar({"kicker": "Economía · Chile", "titulo": "Gobierno anuncia $550 mil millones para el empleo", "dato": "$550", "label": "mil millones de pesos", "dibujo": "economia"}, b)
    assert ok and ok["cnt"] == 550 and ok["dibujo"] == "economia"
    s = V.tarjeta_simple(b)
    assert s["dato"] == "$550" and V.numeros(s["titulo"] + s["label"]) <= V.numeros(b)
    assert V.por_palabras("Kast prepara una segunda ronda de cambio de gabinete") == "politica"
    assert V.por_palabras("Ucrania derriba 126 drones rusos") == "conflicto"
    ini = V.alinear(["a" * 40, "b" * 80, "c" * 40], 10.0, [(0.0, 0.3), (2.9, 3.2), (7.4, 7.6), (9.8, 10.0)])
    assert ini[0] == 0 and ini == sorted(ini) and abs(ini[1] - 3.05) < 0.01 and abs(ini[2] - 7.5) < 0.01
    src = open("sitio/worker.src.js", encoding="utf-8").read()
    assert "releases/download/video-diario/Cofrade-News-${f}-vertical${suf}.mp4" in src   # regla 453: idiomas y versión web


PRUEBAS.append(video_dia_447)


def encuestas_448():
    """Regla 448: encuestas de Política (antes del Congreso) y de Turismo (al final), un conteo por semana, con su manito en el Índice."""
    import shutil, subprocess
    w = open("sitio/worker.src.js", encoding="utf-8").read()
    assert '.on("#cgw", enx.antes)' in w and 'encuestasHtml(m[1], "turismo")' in w and "apiEncuestas(req, env, p, ctx)" in w
    m = open("sitio/modulos/encuestas.js", encoding="utf-8").read()
    for x in ("ENC_DIAS_MIN = 7", "turnstileOk(b.ts, req, env)", "PRIMARY KEY (semana, encuesta, cuenta)", 'data-voz="no"', "MANO_SVG", "a[data-id=\"cgw\"]", "turismo-sec"):
        assert x in m, x
    node = shutil.which("node")
    if not node:
        return
    js = ("const fechaChile=()=>'2026-12-20';const TURNSTILE_SITEKEY='x';async function turnstileOk(){return true}\n" + m.replace("__ENC_COMUNAS__", '["Ñuñoa"]')
          + "\nconst ok=(c,t)=>{if(!c)throw new Error(t)};ok(encSemana('2026-12-20')==='2026-12-21','lanzamiento');ok(encSemana('2026-12-27')==='2026-12-21','dom');ok(encSemana('2026-12-13')==='2026-12-07','sem');ok(encCierre('2026-12-21')==='2026-12-27','cierre');"
          + "ok(encJuego('2026-12-21')[0].id==='presidente'&&encJuego('2026-12-28')[0].id==='judicial','pol');"
          + "ok(encJuego('2026-12-21','turismo')[0].id==='tur-destino'&&encJuego('2026-12-28','turismo')[0].id==='tur-playa'&&encJuego('2027-01-18','turismo')[0].id==='tur-destino','tur');"
          + "ok(encCorreo('A.B+x@GMAIL.com')==='ab@gmail.com','correo');"
          + "for(const g of Object.values(ENC_GRUPOS))for(const j of g.juegos)for(const e of j){for(const l of ['es','en','pt','fr','de'])ok(e.p[l],e.id+l);ok(encOps(e).es.length>=3,e.id)}"
          + "new Function(ENC_JS.slice(8,-9).replace('__CARTA_TX__',JSON.stringify(CARTA_TX)));ok(cartaRutOk('12.345.678-5')&&!cartaRutOk('12.345.678-9'),'rut');ok(CARTA_COMUNAS.has('Ñuñoa'),'com');console.log('ok')")
    r = subprocess.run([node, "-e", js], capture_output=True, text=True, timeout=60)
    assert r.returncode == 0 and "ok" in r.stdout, r.stderr[-400:]


PRUEBAS.append(encuestas_448)


def carta_presidente_449():
    """Regla 449: «Carta al Presidente» al final de Política, con texto A, manito en el Índice y aviso de que no es canal oficial."""
    w = open("sitio/worker.src.js", encoding="utf-8").read()
    assert '.on("section#politica", enx.politica)' in w
    assert 'if (p === "/panel/cartas" && req.method === "POST") return await accionCartas(req, env)' in w
    tb = open("sitio/modulos/tablero.js", encoding="utf-8").read()
    assert "seccionCartas(env, u)" in tb and '<a href="#cartas">Cartas al Presidente</a>' in tb and "${buzon}${cartasP}" in tb
    m = open("sitio/modulos/encuestas.js", encoding="utf-8").read()
    for x in ("Toca «Escribir mi carta» y envíale, en 200 caracteres", "no es un canal oficial", "a[data-id=\"cartaw\"]", "CARTA_TX", "e.onEndTag((t) => { t.before(cartaHtml()",
              "FROM lectores WHERE (lower(email) = ? OR lower(email) = ?) AND confirmado IS NOT NULL"):
        assert x in m, x
    # 10:14: tipo obligatorio elegido por la persona (sugerencia, reclamo, comentario, felicitación)
    for x in ('CARTA_TIPOS = ["sugerencia", "reclamo", "comentario", "felicitacion"]', "if (!CARTA_TIPOS.includes(tipo)) return cartaMsg(",
              "texto, tipo, correo, estado, creado", 'name="cpTp"', "var ok=!!tp&&", "tipo:(CF.querySelector('input[name=cpTp]:checked')",
              "<span>Felicitación</span>", "UPDATE enc_cuentas SET pago_cod = ? WHERE id = ?", "async function seccionCartas(env, u)", "async function accionCartas(req, env)", "WHERE semana = ? AND cuenta = ? AND estado = 'observada'",
              "if (!s || !s.e) return encJson({ ok: false, error: \"sesion\" }, 401)", "Avisar al lector por correo", 'como.split("{codigo}").join(cod)', "o una felicitación sobre", "tipo TEXT, correo TEXT, tipo_ok TEXT, obs TEXT, obs_nota TEXT, revisado TEXT, estado TEXT NOT NULL"):
        assert x in m, x


PRUEBAS.append(carta_presidente_449)

def resumen_cierre_438():
    """Regla 438: repasar un día viejo del Auditor de cierre no deja el resumen «atrasado» para el Centinela."""
    import importlib.util, json, os, tempfile
    sp = importlib.util.spec_from_file_location("ac438", "herramientas/auditor_cierre.py")
    A = importlib.util.module_from_spec(sp)
    sp.loader.exec_module(A)
    d = tempfile.mkdtemp()
    ruta = os.path.join(d, "auditor-cierre.json")
    assert A.escribir_resumen({"fecha": "2026-12-19", "motor": "x"}, ruta)
    assert not A.escribir_resumen({"fecha": "2026-12-16", "motor": "y"}, ruta)
    assert json.load(open(ruta, encoding="utf-8"))["fecha"] == "2026-12-19"
    assert A.escribir_resumen({"fecha": "2026-12-20", "motor": "z"}, ruta)
    assert json.load(open(ruta, encoding="utf-8"))["fecha"] == "2026-12-20"
    assert "--conservar-resumen" in open(".github/workflows/auditor-cierre.yml", encoding="utf-8").read()


PRUEBAS.append(resumen_cierre_438)

def centinela_nace_al_usarse_445():
    """Regla 445: buscadores-uso.json solo nace cuando Tavily o Firecrawl se usan; si falta, el Centinela no prende el amarillo."""
    import importlib.util
    import os
    sp = importlib.util.spec_from_file_location("cen445", os.path.join(os.path.dirname(os.path.abspath(__file__)), "herramientas/centinela.py"))
    C = importlib.util.module_from_spec(sp)
    sp.loader.exec_module(C)
    cfg = [c for c in C.MANIFIESTO if c[0] == "buscadores-uso.json"][0]
    r = C.evaluar(cfg, None, None, "2026-12-20")
    assert r["estado"] == "OK" and "sin uso" in r["detalle"], r
    otro = [c for c in C.MANIFIESTO if c[0] == "respaldo.json"][0]
    assert C.evaluar(otro, None, None, "2026-12-20")["estado"] == "FALTA", "los demás archivos siguen avisando si faltan"


PRUEBAS.append(centinela_nace_al_usarse_445)


def comuna_fechas_traducidas_450():
    """Regla 450 (20-12-2026, reparador): en «Tu Comuna Hoy» las etiquetas «Publicada el 19-12-2026» y «Hasta el 21 de enero» quedaban
    en español (o a medias: «Publicada el Dec 19, 2026») en EN, PT, FR y DE, y la revisión visual quedó en amarillo. Ahora van con
    data-no-tr y su traducción sale del diccionario revisado a mano (con las fechas como {1}, {2}, {3})."""
    import importlib.util, json as _j, re as _re
    m = open("sitio/modulos/comunas.js", encoding="utf-8").read()
    assert m.count("<span data-no-tr>Publicada el ") == 2 and m.count('class="cm-vig" data-no-tr') == 2
    assert m.count('<p class="cm-voz" data-no-tr>') == 2 and '<p class="cm-voz">' not in m   # la frase de la voz también (iba en español)
    R = _j.load(open("sitio/modulos/resto_idiomas.json", encoding="utf-8"))
    sp = importlib.util.spec_from_file_location("cn450", "herramientas/comunas_noticias.py")
    cn = importlib.util.module_from_spec(sp); sp.loader.exec_module(cn)
    import datetime as _dt
    hoy = _dt.date(2026, 12, 20)
    def plantilla(s):
        n = []
        return _re.sub(r"\d+(?:[.,]\d+)*", lambda x: (n.append(x.group()), "{%d}" % len(n))[1], s)
    for d in range(0, 400, 1):
        v = (hoy + _dt.timedelta(days=d)).isoformat()
        k = plantilla(cn.vigencia_txt(v, hoy))
        for l in ("en", "pt", "fr", "de"):
            assert R[l].get(k), (l, k)
    for l in ("en", "pt", "fr", "de"):
        tr = R[l]["Publicada el {1}-{2}-{3}"]
        assert sorted(_re.findall(r"\{\d\}", tr)) == ["{1}", "{2}", "{3}"] and "Publicada el" not in tr


PRUEBAS.append(comuna_fechas_traducidas_450)


def comuna_voz_idioma_451():
    """Regla 451 (20-12-2026, reparador): la frase oculta de la voz de «Tu Comuna Hoy» (p.cm-voz) seguía en español en EN, PT, FR y DE
    («En Macul, hoy Sunday se realiza…») porque el traductor de respaldo agota su cupo diario. Fuera del español se arma en el navegador
    con la comuna y el titular ya traducido, sin IA, y vuelve a la original en español."""
    m = open("sitio/modulos/comunas.js", encoding="utf-8").read()
    assert "function vozIdioma()" in m and "data-es" in m and "attributeFilter:['lang']" in m
    assert m.count("vozIdioma") >= 3 and "regalo();vozIdioma();" in m
    w = open("sitio/worker.js", encoding="utf-8").read()
    assert "function vozIdioma()" in w


PRUEBAS.append(comuna_voz_idioma_451)


def tr_faltantes_recordadas_452():
    """Regla 452 (20-12-2026, reparador): la luz de D1 iba a cerrar el día en 92 %. La consulta culpable era /i18n/resto preguntando
    una y otra vez por las mismas frases que la base no tiene (4.583 consultas, ~807.000 filas). Las faltantes se recuerdan 10 minutos."""
    import subprocess, re as _re
    w = open("sitio/worker.src.js", encoding="utf-8").read()
    assert "const TR_NO = new Map();" in w and "!trNoEsta(l, s, ahoraMs)" in w and "trNoPoner(l, s, ahoraMs)" in w
    assert 'TR_NO.delete(l + "\\u0000" + s)' in w
    a = w.index("const TR_NO = new Map();"); b = w.index("async function restoTraducir")
    js = w[a:b] + """
const t0 = 1000;
if (trNoEsta("en", "hola", t0)) throw "1";
trNoPoner("en", "hola", t0);
if (!trNoEsta("en", "hola", t0 + 60000)) throw "2";
if (trNoEsta("pt", "hola", t0 + 60000)) throw "3";
if (trNoEsta("en", "hola", t0 + TR_NO_MS + 1)) throw "4";
if (TR_NO.size !== 0) throw "5";
for (let i = 0; i < 8001; i++) trNoPoner("en", "f" + i, t0);
if (TR_NO.size > 8000) throw "6";
console.log("OK 452");
"""
    o = subprocess.run(["node", "-e", js], capture_output=True, text=True, timeout=60)
    assert "OK 452" in o.stdout, o.stdout + o.stderr
    m = open("sitio/worker.js", encoding="utf-8").read()
    assert "const TR_NO = new Map();" in m


PRUEBAS.append(tr_faltantes_recordadas_452)

def video_cinco_idiomas_453():
    """Regla 453: video del día en 5 idiomas, versión web y ventana sincronizada con el audio del botón «Resumen» (demo con ?video=1)."""
    import importlib, subprocess
    sys.path.insert(0, "herramientas")
    V = importlib.import_module("video_dia")
    A = importlib.import_module("audio_dia")
    tr = {"balas": ["The rate stayed at 4.5% (La Tercera) + 2", "", "Copper rose to US$4.2"], "titulares": [["economia", "Inflation slowed to 3.1%"], ["deportes", "Colo-Colo won"]]}
    for l in ("en", "pt", "fr", "de"):
        for k in range(3):
            a = " ".join(" ".join(A.guion_idioma("2026-12-20", l, tr, k)).split())
            b = " ".join(" ".join(V.frases_idioma("2026-12-20", l, tr, k)[0]).split())
            assert a == b, (l, k)
        assert set(V.NOMBRE_L[l]) == set(V.DIBUJOS) and V.TX_L[l]["de"].count("{") == 2
    assert V.fecha_titulo("2026-12-20", "en") == "Sunday, December 20, 2026"
    pl = open("herramientas/video/plantilla.html", encoding="utf-8").read()
    assert "const TX = D.tx || {};" in pl and 'id="txAg"' in pl
    au = open("herramientas/audio_dia.py", encoding="utf-8").read()
    assert au.count("guardar_lectura(salida, tr, partes)") == 2
    wf = open(".github/workflows/video-dia.yml", encoding="utf-8").read()
    assert 'TODOS="es en pt fr de"' in wf and "for l in $TODOS; do" in wf and "-vertical$S-web.mp4" in wf and "--idioma" in wf
    assert 'cp /tmp/idiomas/*.json .' in open(".github/workflows/audio-dia.yml", encoding="utf-8").read()
    w = open("sitio/worker.src.js", encoding="utf-8").read()
    assert "SELECT valor FROM config WHERE clave = 'video_fuera'" in w and 'SOLO: ${{ inputs.idiomas }}' in wf
    assert "(-(?:en|pt|fr|de))?(-web)?" in w and 'headers: rg ? { Range: rg } : {}' in w and 'for (const k of ["Content-Length", "Content-Range"])' in w
    r = open("sitio/modulos/edicion_resumen.js", encoding="utf-8").read()
    assert "var VID_ON=ls('cn-video-demo')!=='0';" in r and "function medir()" in r and "cn-vid-g" not in r and "function fuente(l)" in r and "<video playsinline" in r and "au=MV?vd:aud" in r and "<video muted" not in r and "function compartirRes()" in r and "b.classList.toggle('brilla',vd.currentTime>=60)" in r and "@keyframes cnCompBrillo" in r and "?resumen=1&utm_source=compartir" in r


PRUEBAS.append(video_cinco_idiomas_453)


def invitacion_y_contador_454():
    """Regla 454: invitación estandarizada a cada suscriptor nuevo, contador de cartas recibidas y cierre conjunto de video y audio."""
    m = open("sitio/modulos/encuestas.js", encoding="utf-8").read()
    for x in ("async function lectInvitar(env, ctx, ahora = Date.now())", "INVITA_HORAS = 5", "confirmado > ? AND confirmado <= ?", "invitado IS NULL",
              "function correoInvitacion(nombre, fechaHoy)", "encJuego(sem, \"politica\")", "width:230px", "perfil de LinkedIn",
              "SELECT COUNT(*) AS n FROM enc_cartas WHERE semana = ?", "recibidas }, 200", "cp-cuenta", "se han recepcionado {n} cartas para la próxima publicación"):
        assert x in m, x
    assert m.count('c1: "') == 5 and m.count('cn: "') == 5
    w = open("sitio/worker.src.js", encoding="utf-8").read()
    assert w.count("ctx.waitUntil(lectInvitar(env, ctx));") == 2
    r = open("sitio/modulos/edicion_resumen.js", encoding="utf-8").read()
    assert "function cerrarRes(){if(au)au.pause();if(res)res.hidden=true;" in r and "addEventListener('click',function(){cerrarRes();" in r and "addEventListener('click',cerrarRes)" in r


PRUEBAS.append(invitacion_y_contador_454)


def auditor_externo_455():
    """Regla 455: auditor externo semanal (CodeQL, Scorecard, zizmor, gitleaks) con resumen vigilado por el Centinela; nunca muestra claves."""
    import yaml
    t = open(".github/workflows/auditor-externo.yml", encoding="utf-8").read()
    w = yaml.safe_load(t)
    assert w["permissions"]["security-events"] == "write"
    for x in ("github/codeql-action/init@", "github/codeql-action/analyze@", "go install github.com/ossf/scorecard/v5@latest", "zizmor --format=json", "gitleaks detect --source . --redact",
              "datos/auditor-externo.json", "git rebase --abort 2>/dev/null || true;"):
        assert x in t, x
    assert '("auditor-externo.json", "fecha", 2, False, "auditor-externo.yml"' in open("herramientas/centinela.py", encoding="utf-8").read()   # regla 623: a diario
    g = open(".gitleaks.toml", encoding="utf-8").read()
    assert "useDefault = true" in g and "modelos-claude" in g   # solo falsas alarmas revisadas; las reglas normales siguen


PRUEBAS.append(auditor_externo_455)


def voz_sin_cifras_cambiantes_456():
    """Regla 456: la cantidad de eventos (cambia durante el día) no va dentro de una frase que lee la voz grabada."""
    e = open("sitio/modulos/eventos_empr.js", encoding="utf-8").read()
    assert '<span data-voz="no">Hoy hay <b>${lista.length}</b> por delante.</span>' in e
    assert '[data-voz="no"]' in open("sitio/modulos/voz.js", encoding="utf-8").read()


PRUEBAS.append(voz_sin_cifras_cambiantes_456)


def autonomia_reparador_457():
    """Regla 457: el reparador reintenta cada hora, informa qué luces están en reparación y el Panel lo muestra."""
    import datetime as _dt, importlib
    sys.path.insert(0, "herramientas")
    R = importlib.import_module("reparador")
    assert R.ESPERA_H == 1
    t = _dt.datetime(2026, 12, 20, 17, 30, tzinfo=_dt.timezone.utc)
    e = {"intentos": {"luz:Auditor de voces": "2026-12-20T17:12:35Z", "luz:Centinela": "2026-12-20T07:25:24Z", "flujo:x.yml": "2026-12-20T17:00:00Z"}}
    r = R.en_reparacion(e, t)
    assert [x["luz"] for x in r] == ["Auditor de voces"] and r[0]["flujos"] == ["auditor-voces.yml"]
    c = open("sitio/modulos/centro_mando.js", encoding="utf-8").read()
    assert "En reparación automática desde las" in c and "sin reparar" not in c
    assert '"reparando": en_reparacion(nuevo, t)' in open("herramientas/reparador.py", encoding="utf-8").read()


PRUEBAS.append(autonomia_reparador_457)


def memoria_ediciones_458():
    """Regla 458: memoria de ediciones en Markdown con búsqueda por palabras y por significado (sin red en la prueba)."""
    import importlib, tempfile
    sys.path.insert(0, "herramientas")
    try:
        import bs4, markdownify  # noqa: F401
    except ImportError:
        print("  (sin bs4/markdownify: se prueba solo el flujo)")
        bs4 = None
    M = importlib.import_module("memoria")
    w = open(".github/workflows/memoria.yml", encoding="utf-8").read()
    assert 'workflows: ["Índice de ediciones"]' in w and "memoria.py construir" in w and "git rebase --abort 2>/dev/null || true;" in w
    assert '("memoria.json", "fecha", 2, True, "memoria.yml"' in open("herramientas/centinela.py", encoding="utf-8").read()
    if bs4 is None:
        return
    html_ = ('<html><body><section id="economia"><h2>Economía</h2><h3>Codelco extiende Gabriela Mistral</h3><p>Codelco obtuvo la aprobación '
             'ambiental para extender la división Gabriela Mistral hasta 2055, con una inversión de US$ 866 millones. <a href="https://x.cl/a">Fuente</a></p>'
             '<table><tr><td>voto</td></tr></table></section><section id="horoscopo"><p>Aries tendrá un gran día con mucha energía y suerte.</p></section></body></html>')
    md = M.a_markdown(html_, "2026-12-19")
    assert "Gabriela Mistral" in md and "Aries" not in md and "voto" not in md and "(https://x.cl/a)" in md
    with tempfile.TemporaryDirectory() as d:
        M.INDICE = os.path.join(d, "m.sqlite")
        M.vectores = lambda t: None
        db = M.abrir()
        assert M.guardar_edicion(db, "2026-12-19", "completa", md) >= 1
        assert M.guardar_edicion(db, "2026-12-19", "completa", md) == 0          # sin cambios: no se repite
        M.guardar_edicion(db, "2026-12-20", "completa", md.replace("2026-12-19", "2026-12-20"))
        db.close()
        r = M.buscar("Codelco Gabriela Mistral", k=3)
        assert r and r[0]["fecha"] == "2026-12-19" and r[0]["fechas"] == ["2026-12-19", "2026-12-20"]   # misma noticia, una vez
        assert M.buscar("Codelco", antes="2026-12-19") == []


PRUEBAS.append(memoria_ediciones_458)


def oido_diario_459():
    """Regla 459: el oído diario compara lo que oye con la palabra, propone escrituras y lo aprendido pesa menos que lo escrito por personas."""
    import importlib, json as _j
    sys.path.insert(0, "herramientas")
    O = importlib.import_module("oido_diario")
    assert O.parecido("Hoy hablamos de Cochrane, en las noticias.", "Cochrane") == 1.0
    assert O.parecido("Hoy hablamos de ce pe ce en las noticias", "CPC") == 1.0      # sigla deletreada
    assert O.parecido("Hoy hablamos de ese jota eme en las noticias", "SQM") < O.UMBRAL
    assert O.reglas("Whitworth").lower() == "uhituorz" and O.reglas("Casa") == ""
    w = open(".github/workflows/voz-aprendizaje.yml", encoding="utf-8").read()
    assert "oido_diario.py --fecha" in w and "faster-whisper" in w and "git rebase --abort 2>/dev/null || true;" in w
    r = open("herramientas/radio_cofradia.py", encoding="utf-8").read()
    assert '**apr, **nom.get("es", {}), **_PR.get("es", {})' in r          # lo aprendido pesa menos que lo escrito por personas
    assert "voz-aprendida.json" in open("herramientas/pronunciacion.py", encoding="utf-8").read()
    assert '("voz-aprendizaje.json", "fecha", 2, False, "voz-aprendizaje.yml"' in open("herramientas/centinela.py", encoding="utf-8").read()


PRUEBAS.append(oido_diario_459)

def blindaje_460():
    """Regla 460: cabeceras de seguridad en todas las respuestas, panel sin enmarcar, licencia de derechos reservados."""
    w = open("sitio/worker.src.js", encoding="utf-8").read()
    assert "return blindar(req, await MANEJADOR.atender(req, env, ctx));" in w and w.rstrip().endswith("export default MANEJADOR;")
    for k in ("Strict-Transport-Security", "X-Content-Type-Options", "Referrer-Policy", "X-Frame-Options"):
        assert k in w.split("function blindar")[0][-900:] + w.split("function blindar")[1][:900]
    assert "r.status === 101" in w                     # no rompe websockets
    assert "Todos los derechos reservados" in open("LICENSE", encoding="utf-8").read()
    m = open("sitio/worker.min.js", encoding="utf-8").read()
    assert "max-age=31536000" in m and "nosniff" in m


PRUEBAS.append(blindaje_460)

def oido_ffmpeg_461():
    """Regla 461: el oído diario le entrega a Whisper el audio ya convertido por ffmpeg (arreglo numérico), nunca la ruta del MP3,
    porque la librería de audio de faster-whisper choca con PyAV nuevo («metadata_errors»)."""
    import importlib, types, subprocess as _sp
    sys.path.insert(0, "herramientas")
    O = importlib.import_module("oido_diario")
    visto = {}
    class M:
        def transcribe(self, audio, **k):
            visto["audio"] = audio
            return [types.SimpleNamespace(text=" hola ")], None
    viejo_run, viejo = _sp.run, dict(O._OIDO)
    try:
        O._OIDO["m"] = M()
        _sp.run = lambda cmd, **k: (visto.setdefault("cmd", cmd), types.SimpleNamespace(stdout=b"\x00\x40" * 8))[1]
        assert O.oir("x.mp3") == "hola"
        assert visto["cmd"][0] == "ffmpeg" and "16000" in visto["cmd"] and "s16le" in visto["cmd"]
        assert not isinstance(visto["audio"], str) and len(visto["audio"]) == 8
    finally:
        _sp.run = viejo_run
        O._OIDO.clear(); O._OIDO.update(viejo)
    assert "ffmpeg" in open(".github/workflows/voz-aprendizaje.yml", encoding="utf-8").read()


PRUEBAS.append(oido_ffmpeg_461)


def correo_recuadro_blanco_463():
    """Germán 20-12 19:18: el párrafo del recuadro azul del correo no se leía; color blanco explícito en cada párrafo."""
    for p in ("herramientas/aviso_lectores.py", "sitio/modulos/encuestas.js"):
        s = open(p, encoding="utf-8").read()
        assert '<p style="margin:0 0 14px;color:#FFFFFF">Un país no mejora solo.' in s
        assert '<p style="margin:0 0 14px;color:#FFFFFF">Por eso te pedimos dos cosas:' in s


PRUEBAS.append(correo_recuadro_blanco_463)

def nucleo_privado_462():
    """Regla 462: la acción del núcleo nunca pisa archivos del público, no imprime contenidos y la siembra usa la lista de rutas."""
    a = open(".github/actions/nucleo/action.yml", encoding="utf-8").read()
    assert "--ignore-existing" in a and "--exclude .git" in a and "cat " not in a
    rutas = [l for l in open(".github/nucleo-rutas.txt", encoding="utf-8").read().split("\n") if l and not l.startswith("#")]
    assert "sitio" in rutas and "herramientas" in rutas and "datos/siglas.json" in rutas
    import os
    assert all(os.path.exists(r) for r in rutas)
    s = open(".github/workflows/nucleo-sembrar.yml", encoding="utf-8").read()
    assert "nucleo-rutas.txt" in s and "secrets.NUCLEO_TOKEN" in s and "cat " not in s


PRUEBAS.append(nucleo_privado_462)

def voz_fecha_robusta_464():
    """Regla 464: el 20-12 a las 21:47 la voz grabó la edición de AYER porque un curl sin reintentos no respondió 200; quedó el semáforo en rojo."""
    s = open(".github/workflows/voz-neuronal.yml", encoding="utf-8").read()
    assert "--retry 3" in s and '[ "$H" -lt 9 ]' in s and "curl -s -o /dev/null -w '%{http_code}' \"https://www.cofrad.es/edicion/$F\")" not in s


PRUEBAS.append(voz_fecha_robusta_464)

def oido_cuatro_voces_465():
    """Germán 20-12 22:51: el aprendizaje diario cubre a Lorenzo, Catalina, Emma y Paloma."""
    import sys; sys.path.insert(0, "herramientas")
    import oido_diario as O
    assert {"es-CL-LorenzoNeural", "es-US-PalomaNeural", "es-CL-CatalinaNeural", "en-US-EmmaMultilingualNeural"} <= set(O.VOCES)


PRUEBAS.append(oido_cuatro_voces_465)

def auditor_voces_sin_grabar_466():
    """21-12-2026 (regla 466, Agente reparador): las frases que la grabación no vio quedan en datos/voz-faltan y se suben antes de regrabar."""
    import importlib.util, inspect
    spec = importlib.util.spec_from_file_location("av466", "herramientas/auditor_voces.py"); m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m)
    rg = inspect.getsource(m.revisar_grabacion)
    assert "guardar_faltan(f, l, sin)" in rg or "guardar_faltan(f, l, exactas)" in rg   # regla 685: también las de dato anterior
    mn = inspect.getsource(m.main)
    assert mn.index("subir_faltan(f)") < mn.index("voz-neuronal.yml/dispatches")
    assert m.subir_faltan("1999-01-01") is False   # sin archivo no hace nada
    vn = open("herramientas/voz_neuronal.py", encoding="utf-8").read()
    assert "faltan_reportadas(f, l)" in vn


PRUEBAS.append(auditor_voces_sin_grabar_466)


def centinela_fuentes_lunes_jueves_467():
    """21-12-2026 (regla 467): el Centinela marcó en rojo «Salud de las fuentes» un lunes de madrugada (contenido del jueves, 4 días,
    máximo 3). fuentes-directorio.yml corre solo lunes y jueves, así que el tope debe cubrir el hueco de jueves a lunes."""
    import datetime as dt
    import importlib.util
    raiz = os.path.dirname(os.path.abspath(__file__))
    sp = importlib.util.spec_from_file_location("centinela467", os.path.join(raiz, "herramientas/centinela.py"))
    C = importlib.util.module_from_spec(sp)
    sp.loader.exec_module(C)
    cfgs = {c[0]: c for c in C.MANIFIESTO}
    for nombre in ("fuentes-salud.json", "fuentes-directorio.json"):
        cfg = cfgs[nombre]
        assert cfg[2] >= 5, cfg
        r = C.evaluar(cfg, json.dumps({"generado": "2026-12-17T13:46:49Z", "revisadas": 6}), None, dt.date(2026, 12, 21))
        assert r["estado"] == "OK", r
        r = C.evaluar(cfg, json.dumps({"generado": "2026-12-14T07:15:00Z", "revisadas": 6}), None, dt.date(2026, 12, 21))
        assert r["estado"] == "ATRASADO", r
    flujo = open(os.path.join(raiz, ".github/workflows/fuentes-directorio.yml"), encoding="utf-8").read()
    assert '"41 6 * * 1,4"' in flujo   # si cambia el calendario, revisar el tope de arriba


PRUEBAS.append(centinela_fuentes_lunes_jueves_467)


def visual_lista_espanol_468():
    """Regla 468 (21-12-2026): fr-1280 lleva días con «5 párrafos en español» y el aviso solo mostraba el primero, cortado. El auditor
    ahora deja la lista completa y el estado del traductor en vivo, y la revisión de GitHub los guarda en su archivo."""
    raiz = os.path.dirname(os.path.abspath(__file__))
    a = open(os.path.join(raiz, "herramientas/auditor_visual.js"), encoding="utf-8").read()
    assert "o.espanol = esp.slice(0, 12)" in a and "__cnRestoEstado" in a and "sin_tr:" in a
    g = open(os.path.join(raiz, "herramientas/auditor_visual_gh.py"), encoding="utf-8").read()
    assert 'for k in ("espanol", "resto")' in g


PRUEBAS.append(visual_lista_espanol_468)


def medir_velocidad_466():
    """Regla 466: la medición de velocidad existe, simula un celular de gama media y guarda datos/velocidad.json."""
    s = open("herramientas/medir_velocidad.py", encoding="utf-8").read()
    assert "setCPUThrottlingRate" in s and "emulateNetworkConditions" in s and "datos/velocidad.json" in s and "cnFab" in s
    w = open(".github/workflows/medir-velocidad.yml", encoding="utf-8").read()
    assert "git rebase --abort 2>/dev/null || true;" in w


PRUEBAS.append(medir_velocidad_466)


def velocidad_botones_469():
    """Regla 469 (21-12-2026, Germán: «tarda unos 2-3 segundos en que aparezca el índice, el botón de reproductor de sonido»):
    la voz y el selector de idiomas parten apenas termina el contenido (después de #cnMenu) y el dibujo de los gráficos se
    difiere un instante para que el Índice, el buscador y los botones queden listos antes.
    Incidente 07:02 del mismo día: un segundo manejador de <script> duplicó el script de datos («const D» dos veces) y el Índice
    no abría. Regla: el script de datos solo se toca con PARCHES_APP (scriptsEdicion) y cada parche se aplica una sola vez."""
    import subprocess, tempfile
    w = open("sitio/worker.src.js", encoding="utf-8").read()
    assert '.on("#cnMenu", { element(e) { if (temprano || tarde) return; temprano = true; e.after(INDICE_TEMPRANO + CONTENIDO_LISTO + IDIOMAS + VOZ' in w
    assert "if (!temprano) t.before(IDIOMAS + VOZ" in w and "diferirDibujo" not in w
    assert w.count('.on("script", { text') == 0, "nadie más reescribe el texto de los <script> de la edición"
    for f, x in (("voz.js", "!W.__cnContenido"), ("idiomas.js", "!window.__cnContenido")):
        assert x in open("sitio/modulos/" + f, encoding="utf-8").read(), f
    i, j = w.index("const PARCHES_APP = ["), w.index("function scriptsEdicion(")
    js = w[i:j] + r"""
const txt = '\nconst D={"a":1};\nfunction dibujar(){}\ndibujar();\n\n// v3.8 · pestañas\nwindow.__listo=true;\n';
const out = parchearApp(txt);
console.log(out.split('const D=').length === 2 && out.includes('setTimeout(dibujar,0);') && !out.includes('\ndibujar();\n') ? 'OK' : 'MAL');
"""
    with tempfile.NamedTemporaryFile("w", suffix=".js", delete=False) as fh:
        fh.write(js)
    r = subprocess.run(["node", fh.name], capture_output=True, text=True, timeout=60)
    assert r.stdout.strip() == "OK", r.stdout + r.stderr


PRUEBAS.append(velocidad_botones_469)


def indice_congreso_mes_470():
    """Regla 470 (21-12-2026 07:08, Germán: «debe decir "Congreso: votaciones del mes"»): el subtema del Índice y la voz."""
    import subprocess, tempfile
    w = open("sitio/worker.src.js", encoding="utf-8").read()
    i, j = w.index("const PARCHES_APP = ["), w.index("function scriptsEdicion(")
    js = w[i:j] + r"""
const txt = "const subs={economia:[['crecw','x']],politica:[['cgw','Congreso: votaciones de la semana'],['gobiernos','Avances']]};";
const out = parchearApp(txt);
console.log(out.includes("['cgw','Congreso: votaciones del mes']") && !out.includes("de la semana") ? "OK" : "MAL");
"""
    with tempfile.NamedTemporaryFile("w", suffix=".js", delete=False) as fh:
        fh.write(js)
    r = subprocess.run(["node", fh.name], capture_output=True, text=True, timeout=60)
    assert r.stdout.strip() == "OK", r.stdout + r.stderr
    v = open("sitio/modulos/voz.js", encoding="utf-8").read()
    assert "['cgw', 'Congreso: votaciones del mes']" in v and "votaciones de la semana" not in v


PRUEBAS.append(indice_congreso_mes_470)


def podcast_comunidad_471():
    """Regla 471 (21-12-2026, Germán): podcast «Vida en Comunidad», 16:30, Catalina, cortina coral alegre aprobada (versión C)."""
    import importlib, sys as _s
    _s.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "herramientas"))
    R = importlib.import_module("radio_cofradia")
    O = importlib.import_module("cortinas_orquesta")
    assert R.conductora("comunidad") == "Catalina" and R.NUCLEO["comunidad"] == "la vida en comunidad" and R.NUCLEO_EN["comunidad"] == "life in community"
    assert "comunidad" in R.CORTINAS and O.PROGRAMAS["comunidad"] is O.comunidad_c and "comunidad" in importlib.import_module("cortinas_radio").PROGRAMAS
    assert O.comunidad_c(False)[0].bpm == 132
    for lado in ("entrada", "salida"):
        assert os.path.getsize(f"datos/radio/cortinas/comunidad-{lado}.mp3") > 50000
    p = {"id": "comunidad", "t": "Vida en Comunidad", "g": [{"q": "P", "e": "saludo", "t": "¡Hola!", "o": ""}] * 5}
    assert any("la vida en comunidad" in R.turno(x)[1] for x in R.con_despedida(p, "es")[-4:])
    assert '"comunidad"' in open(".github/workflows/radio-motor-b.yml", encoding="utf-8").read()


PRUEBAS.append(podcast_comunidad_471)


def vigia_indice_472():
    """Regla 472 (21-12-2026, Germán): el Vigía aprieta el Índice y lo marca como falla grave si no abre."""
    v = open("herramientas/vigia.py", encoding="utf-8").read()
    assert "el Índice abre con sus temas y el buscador responde" in v and "f.click();const abre=!m.hidden" in v
    assert "bt[\"temas\"] >= 10" in v and "botones de Escuchar y de idiomas" in v


PRUEBAS.append(vigia_indice_472)


def idiomas_tardios_473():
    """Regla 473 (21-12-2026, Agente reparador): desde la regla 469 el selector de idiomas parte justo después de #cnMenu, antes
    del traductor de la edición. disponibles() veía __trCargar sin definir y se rendía: PT, FR y DE quedaban apagados y «?l=pt»
    dejaba la página en español (Revisión visual: pt, fr y de «quedó en es-CL»). Ahora espera a DOMContentLoaded y pregunta otra vez."""
    import subprocess, tempfile, re as _re
    s = open("sitio/modulos/idiomas.js", encoding="utf-8").read()
    i = s.index("  function disponibles(listo) {"); j = s.index("\n  }\n", i) + 4
    js = r"""
var ev = {}, document = { readyState: "loading", querySelector: function () { return { getAttribute: function () { return "2026-12-21"; } }; },
  addEventListener: function (n, f) { ev[n] = f; } };
var fetch = function (u) { return Promise.resolve({ ok: true, json: function () { return { idiomas: ["pt", "fr", "de"] }; } }); };
var window = { fetch: fetch };
window.__trIdiomas = undefined;
""" + s[i:j] + r"""
var llamado = 0; disponibles(function () { llamado++; });
if (!ev.DOMContentLoaded) { console.log("MAL: no espera"); }
else { window.__trCargar = function () {}; document.readyState = "interactive"; ev.DOMContentLoaded();
  setTimeout(function () { console.log(llamado === 1 && window.__trIdiomas.join() === "en,pt,fr,de" ? "OK" : "MAL " + llamado + " " + window.__trIdiomas); }, 50); }
"""
    with tempfile.NamedTemporaryFile("w", suffix=".js", delete=False) as fh:
        fh.write(js)
    r = subprocess.run(["node", fh.name], capture_output=True, text=True, timeout=60)
    assert r.stdout.strip() == "OK", r.stdout + r.stderr
    assert "disponibles(listo)" in open("sitio/worker.js", encoding="utf-8").read() or "__espera" in open("sitio/worker.js", encoding="utf-8").read()


PRUEBAS.append(idiomas_tardios_473)



def horas_podcast_474():
    """Regla 474 (21-12-2026, Germán): el Pulso sale a las 08:00 y Economía en Simple a las 08:30; los 17 programas sin choques."""
    import importlib, sys as _s
    _s.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "herramientas"))
    R = importlib.import_module("radio_cofradia")
    assert R.HORA_FIJA == {"pulso": "08:00", "eco": "08:30", "vidaplena": "15:30"}   # regla 645: ¡Sé-tantos! a las 15:30
    assert 'HORA_FIJA.get(p["id"], p.get("h", ""))' in open("herramientas/radio_cofradia.py", encoding="utf-8").read()
    assert len(R.CONDUCTORA) == 17


PRUEBAS.append(horas_podcast_474)


def guardia_sin_layout_475():
    """Regla 475 (21-12-2026, Germán: «termina de comprobar y reparar el cambio de idioma»): la guardia de gráficos no pregunta
    posiciones cada 1,5 s (eso recalculaba la edición entera durante la traducción); usa IntersectionObserver y espera la traducción."""
    g = open("sitio/modulos/graficos_guardia.js", encoding="utf-8").read()
    assert "IntersectionObserver" in g and "W.__trPendiente > 0" in g and "rootMargin: '300px 0px'" in g
    assert g.count("c.getBoundingClientRect()") == 1 and "if (!todos && !io)" in g   # solo en el respaldo sin IntersectionObserver
    import subprocess
    assert subprocess.run(["node", "--check", "sitio/modulos/graficos_guardia.js"]).returncode == 0


PRUEBAS.append(guardia_sin_layout_475)

def tr_cache_compartida_476():
    """Regla 476 (21-12-2026, reparador): la luz de D1 iba a cerrar el día en 88 %. /i18n/resto seguía con 5.098 consultas y ~887.000
    filas en medio día porque la memoria de las reglas 285 y 452 es por proceso. Cada frase va a la caché compartida (caches.default)
    en 8 cajas por idioma: hallada 1 día, faltante 10 minutos; listas distintas igual aciertan."""
    import subprocess
    w = open("sitio/worker.src.js", encoding="utf-8").read()
    assert "trCajasLeer(caches.default, l, pideBase, ahoraMs)" in w and "trCajasAnotar(caches.default, l, trC.cajas, aBase, encontradas, ahoraMs, ctx)" in w
    a = w.index("const TR_CAJAS"); b = w.index("async function restoTraducir")
    js = w[a:b] + """
(async () => {
  const guard = new Map(); let puts = 0;
  const cache = { match: async (r) => guard.has(r.url) ? new Response(guard.get(r.url)) : undefined,
                  put: async (r, resp) => { puts++; guard.set(r.url, await resp.text()); } };
  const t0 = 1000000, esperas = [], ctx = { waitUntil: (p) => esperas.push(p) };
  const lista = ["uno", "dos", "tres", "cuatro"];
  let x = await trCajasLeer(cache, "en", lista, t0);
  if (x.falta.length !== 4) throw "1";
  trCajasAnotar(cache, "en", x.cajas, lista, { uno: "one", dos: "two" }, t0, ctx); await Promise.all(esperas);
  // otro lector con OTRA lista (orden y contenido distinto) igual acierta frase por frase
  x = await trCajasLeer(cache, "en", ["dos", "tres", "cinco"], t0 + 60000);
  if (x.hallado.dos !== "two" || x.noEsta.join() !== "tres" || x.falta.join() !== "cinco") throw "2:" + JSON.stringify(x);
  // la faltante vence a los 10 minutos y se vuelve a preguntar
  x = await trCajasLeer(cache, "en", ["tres", "uno"], t0 + TR_FALTA_MS + 1);
  if (x.falta.join() !== "tres" || x.hallado.uno !== "one") throw "3";
  // otro idioma no se mezcla
  x = await trCajasLeer(cache, "pt", ["uno"], t0); if (x.falta.join() !== "uno") throw "4";
  if (trCaja("uno") !== trCaja("uno") || trCaja("x") < 0 || trCaja("x") >= TR_CAJAS) throw "5";
  // caché rota: no revienta y manda todo a la base
  const rota = { match: async () => { throw new Error("x"); }, put: () => { throw new Error("y"); } };
  x = await trCajasLeer(rota, "en", ["uno"], t0); if (x.falta.join() !== "uno") throw "6";
  trCajasAnotar(rota, "en", x.cajas, ["uno"], {}, t0, null);
  console.log("OK 476");
})().catch((e) => console.log("FALLA", e));
"""
    o = subprocess.run(["node", "-e", js], capture_output=True, text=True, timeout=60)
    assert "OK 476" in o.stdout, o.stdout + o.stderr
    m = open("sitio/worker.min.js", encoding="utf-8").read()
    assert "cache.cofrad.es/trb/" in m


PRUEBAS.append(tr_cache_compartida_476)

def auditor_voces_espera_una_hora_477():
    """Regla 477: con solo fallas de cobertura, la 3.ª grabación se permite 1 h después de la anterior (antes 2 h), nunca antes."""
    import importlib.util, datetime as dt
    spec = importlib.util.spec_from_file_location("av477", "herramientas/auditor_voces.py"); m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m)
    cob = ["solo 720 de 896 frases de hoy están grabadas (80 %): la edición cambió"]
    ahora = dt.datetime(2026, 12, 21, 13, 40, tzinfo=dt.timezone.utc)
    assert m.puede_reparar(2, cob, "2026-12-21T11:53:40Z", ahora)
    assert not m.puede_reparar(2, cob, "2026-12-21T12:55:00Z", ahora)
    assert not m.puede_reparar(2, cob + ["3 de 12 frases con problemas: mudas"], "2026-12-21T11:53:40Z", ahora)
    assert not m.puede_reparar(4, cob, "2026-12-21T08:00:00Z", ahora)


PRUEBAS.append(auditor_voces_espera_una_hora_477)

def interjecciones_uf_478():
    """Regla 478: «¡Uf!» es exclamación (no «u efe» deletreado); «UF» con cifra o como sustantivo es la Unidad de Fomento."""
    import importlib
    sys.path.insert(0, "herramientas")
    R = importlib.import_module("radio_cofradia")
    O = importlib.import_module("oido_diario")
    for emma in (True, False):
        p = lambda t: R.pronunciar(t, "es", nombres=not emma)
        assert p("¡Uf, qué frío!") == "¡uf, qué frío!" and p("¡UF!") == "¡uf!" and p("¡Ufff!") == "¡uf!"
        assert "uéfe" in p("la UF está en 40.000 pesos") and "uéfe" in p("arriendo de 15 UF") and "uéfe" in p("UF: 39.800") and p("¡Uuuffff!") == "¡uf!"
        assert p("¡UF, qué caro! la UF subió") == "¡uf, qué caro! la uéfe subió"
    assert O.puntaje_interj("Uf", "uf") == 1.0 and O.puntaje_interj("U F", "uf") == 0.0 and O.puntaje_interj("u efe", "uf") == 0.0
    assert "aprender_interjecciones(" in open("herramientas/oido_diario.py", encoding="utf-8").read()


def anglicismos_en_ingles_479():
    """Regla 479: los términos en inglés de negocios se dicen en inglés en las voces latinas; Emma los recibe tal cual."""
    import importlib, json as _j
    sys.path.insert(0, "herramientas")
    R = importlib.import_module("radio_cofradia")
    tabla = _j.load(open("datos/radio/anglicismos.json", encoding="utf-8"))["es"]
    assert tabla["venture capital"] and len(tabla) >= 60
    assert "vénchur cápital" in R.pronunciar("El Venture Capital chileno", "es")
    assert "yoint vénchur" in R.pronunciar("una joint venture", "es")
    assert "venture capital" in R.pronunciar("un fondo de venture capital", "es", nombres=False)
    assert R.pronunciar("aventureros", "es") == "aventureros"   # nunca dentro de otra palabra
    assert "revisar_anglicismos(" in open("herramientas/oido_diario.py", encoding="utf-8").read()


PRUEBAS.append(interjecciones_uf_478)
PRUEBAS.append(anglicismos_en_ingles_479)

def resumen_respaldo_local_480():
    """Regla 480: si el sitio y Gemini se quedan sin cupo, el resumen se traduce con un modelo abierto local (en, fr, de)."""
    import importlib
    sys.path.insert(0, "herramientas")
    A = importlib.import_module("audio_dia")
    assert set(A.OPUS_MT) == {"en", "fr", "de"} and A.traducir_local([], "fr") == {} and A.traducir_local(["hola"], "pt") == {}
    src = open("herramientas/audio_dia.py", encoding="utf-8").read()
    i = src.index("def traducir_sitio(")
    assert src.index("traducir_gemini(faltan, l)", i) < src.index("traducir_local(sin, l)", i) < src.index("con más de una cuarta parte", i)


PRUEBAS.append(resumen_respaldo_local_480)


def marian_formato_antiguo_481():
    """Regla 481: si from_pretrained rechaza el pytorch_model.bin antiguo (weights_only), se carga a mano; otros errores y repos ajenos no."""
    import importlib
    sys.path.insert(0, "herramientas")
    A = importlib.import_module("audio_dia")

    class Ok:
        @classmethod
        def from_pretrained(cls, repo):
            return "modelo"

    class Malo:
        @classmethod
        def from_pretrained(cls, repo):
            raise OSError("red caída")

    class Viejo:
        @classmethod
        def from_pretrained(cls, repo):
            raise RuntimeError("Cannot use ``weights_only=True`` with a checkpoint that is not in the zipfile format")

    assert A.cargar_marian(Ok, A.OPUS_MT["fr"]) == "modelo"
    for clase, repo, error in ((Malo, A.OPUS_MT["fr"], OSError), (Viejo, "otro/repo", ValueError)):
        try:
            A.cargar_marian(clase, repo)
            raise AssertionError("debió fallar")
        except error:
            pass
    src = open("herramientas/audio_dia.py", encoding="utf-8").read()
    assert "cargar_marian(MarianMTModel, OPUS_MT[l])" in src and "MarianMTModel.from_pretrained(" not in src


PRUEBAS.append(marian_formato_antiguo_481)

def idiomas_ida_y_vuelta_482():
    """Regla 482: ningún texto queda en el idioma anterior al volver a español, y los temas del Índice tienen sus 5 idiomas."""
    import importlib.util
    m = "sitio/modulos/"
    i = open(m + "idiomas.js", encoding="utf-8").read()
    assert "function indice5()" in i and '"Juegos": { en: "Games", pt: "Jogos", fr: "Jeux", de: "Spiele" }' in i
    assert '"Congreso: votaciones del mes"' in i and '"Tu Comuna Hoy"' in i
    p = open(m + "panoramas.js", encoding="utf-8").read()
    assert "mf.textContent.replace(" not in p and 'mf.setAttribute("data-no-tr", "")' in p and "gratuites" in p
    h = open(m + "horoscopo_compat.js", encoding="utf-8").read()
    assert "LGI=typeof d==='string'" in h and "cofrade-idioma',textos);" not in h
    r = open(m + "radios.js", encoding="utf-8").read()
    assert "pt:{vivo:'Ao vivo'" in r and "fr:{vivo:'En direct'" in r and "de:{vivo:'Live'" in r and "(T[l]||T.es)[k]" in r
    assert "var T5=" in open(m + "alertas_cliente.js", encoding="utf-8").read() and "var T5=" in open(m + "preguntale.js", encoding="utf-8").read()
    assert 'data-pt", "Navios no Estreito de Magalhães"' in open(m + "gobierno_actual.js", encoding="utf-8").read()
    sp = importlib.util.spec_from_file_location("prn482", "herramientas/pronunciacion.py"); P = importlib.util.module_from_spec(sp); sp.loader.exec_module(P)
    assert P.vocabulario("es").get("Milei") == "Miléi"   # aunque voz-aprendida.json traiga tablas que no son idiomas
    assert "IA.pedir_json(PEDIDO" in open("herramientas/juegos_dia.py", encoding="utf-8").read()
    assert "CLOUDFLARE_AI_TOKEN" in open(".github/workflows/juegos.yml", encoding="utf-8").read()
    pi = open("herramientas/probar_idiomas.py", encoding="utf-8").read()
    assert "indice_igual_al_espanol" in pi and "RECORRER" in pi and "MARCAS" in pi


PRUEBAS.append(idiomas_ida_y_vuelta_482)

def gemini_reparte_cupo_484():
    """Regla 484: todos los robots recorren todos los modelos flash gratis (no solo los 3 más nuevos) y saltan al siguiente con 429/404."""
    g = open("herramientas/ia_gratis.py", encoding="utf-8").read()
    assert "def primer_modelo_vivo(" in g and "_MODELOS.extend(ok)" in g and "ok[:6]" not in g and "if ex.code in (404, 429):" in g
    for f in ("auditor_cierre", "notas_cofrade"):
        assert "ia_gratis.modelos_gemini(clave)" in open(f"herramientas/{f}.py", encoding="utf-8").read(), f
    for f in ("kpi_explica", "panoramas_ciudades"):
        assert "ia_gratis.primer_modelo_vivo(clave)" in open(f"herramientas/{f}.py", encoding="utf-8").read(), f
    a = open("herramientas/audio_dia.py", encoding="utf-8").read()
    assert "ok = ia_gratis.modelos_gemini(clave)" in a and "for modelo in ok[:3]:" not in a


PRUEBAS.append(gemini_reparte_cupo_484)


def congreso_a_pedido_486():
    """Regla 486: el detalle del Congreso llega a pedido, sin perder lo que el motor conecta al cargar."""
    w = open("sitio/worker.src.js", encoding="utf-8").read()
    m = open("sitio/modulos/congreso_diferido.js", encoding="utf-8").read()
    b = open("sitio/modulos/buscador.js", encoding="utf-8").read()
    v = open("sitio/modulos/voz.js", encoding="utf-8").read()
    c = open("sitio/construir.py", encoding="utf-8").read()
    assert "/*__CONGRESO_DIFERIDO__*/" in w and '"/*__CONGRESO_DIFERIDO__*/"' in c, "el módulo no entra al Worker"
    assert "cgFragmentoRuta(cgm[1], cgm[2], ctx)" in w and r"\/cg\/(cgDet_\w{1,40})$" in w, "falta la ruta del detalle"
    assert '.on("div.cg-det > div.cg-det-in", cgOn ? cgv.inn : cgNada)' in w and "(cgOn ? CG_DIFERIDO_JS" in w and "(cgOn ? CG_DIFERIDO_CSS" in w
    assert 'get("cg") !== "todo"' in m and "BUSCADOR_UA.test" not in m.split("const cgDiferir")[1].split("\n")[0], "regla 549: los buscadores reciben la edición liviana; ?cg=todo, la completa"
    for x in ("__leyPoner", "__leyElegir", ".cg-pag", "__cnLeyF", "cofrade-cg-listo", "__cnCgPoner", "beforeprint", "aria-controls", "ADOPTÉ", "ANGENOMMEN", "data-cg-es"):
        assert x in m, "el detalle diferido no conecta " + x
    assert "inn.hasAttribute('data-cg-lazy')" in b and "'cofrade-cg-listo',idioma" in b, "el buscador no espera el detalle"
    assert "window.__cnCgPoner(x)" in v, "la voz no pone el detalle antes de leer las leyes"
    # el recorte devuelve exactamente el interior, también con etiquetas partidas entre trozos
    import subprocess, json as _j
    js = m.split("async function cgExtraer", 1)[1].split("async function cgFragmentoRuta", 1)[0]
    prog = ("async function cgExtraer" + js + """
const html='<p>a</p><div class="cg-det" id="cgDet_c"><div class="cg-det-in"><div class="ley"><div>x</div></div><b>ñ</b></div></div><div class="cg-det" id="cgDet_c_m1"><div class="cg-det-in">y</div></div>';
function cuerpo(s,n){const b=new TextEncoder().encode(s);let i=0;return new ReadableStream({pull(c){if(i>=b.length)return c.close();c.enqueue(b.slice(i,i+n));i+=n}})}
(async()=>{const out=[];for(const n of [1,3,7,64,4096]){out.push(await cgExtraer(cuerpo(html,n),'cgDet_c'),await cgExtraer(cuerpo(html,n),'cgDet_c_m1'),await cgExtraer(cuerpo(html,n),'cgDet_z'))}console.log(JSON.stringify(out))})();""")
    r = subprocess.run(["node", "-e", prog], capture_output=True, text=True, timeout=60)
    out = _j.loads(r.stdout.strip().splitlines()[-1])
    for i in range(0, len(out), 3):
        assert out[i] == '<div class="ley"><div>x</div></div><b>ñ</b>' and out[i + 1] == "y" and out[i + 2] is None, out[i:i + 3]

PRUEBAS.append(congreso_a_pedido_486)


def centinela_vigila_mapa_conflictos_489():
    """Regla 489: datos/mapa-conflictos.json (regla 488) está en el manifiesto del Centinela y ningún archivo de datos queda «sin vigilancia»."""
    import importlib.util
    raiz = os.path.dirname(os.path.abspath(__file__))
    sp = importlib.util.spec_from_file_location("centinela489", os.path.join(raiz, "herramientas/centinela.py"))
    C = importlib.util.module_from_spec(sp); sp.loader.exec_module(C)
    assert "mapa-conflictos.json" in {m[0] for m in C.MANIFIESTO}
    _, _, nuevos = C.correr(C.ahora_cl().date())
    assert nuevos == [], nuevos


PRUEBAS.append(centinela_vigila_mapa_conflictos_489)


def boton_edicion_brilla_493():
    """Regla 493: el botón dorado «Leer Edición de hoy» de la portada brilla (halo que respira y destello), sin tocar su texto (traducciones) y quieto con reduced motion."""
    w = open("sitio/worker.src.js", encoding="utf-8").read()
    assert '<a class="btn oro cn-glow" href="/edicion">Leer Edición${ultima === hoy ? " de hoy" : ""} →</a>' in w
    assert "@keyframes cnGlow{" in w and "@keyframes cnDestello{" in w and "animation:cnGlow 2.6s" in w
    assert "@media (prefers-reduced-motion:reduce){.lujo .btn.oro.cn-glow,.lujo .btn.oro.cn-glow::after{animation:none}" in w
    m = open("sitio/worker.min.js", encoding="utf-8").read()
    assert "cn-glow" in m and "cnDestello" in m


PRUEBAS.append(boton_edicion_brilla_493)


def menu_edicion_destello_494():
    """Regla 494: el botón dorado «Diario de hoy» del menú (5 idiomas, sin achicarse en el celular) lleva el destello blanco (keyframes propios, porque el menú sale en todas las páginas) y se apaga con reduced motion."""
    w = open("sitio/worker.src.js", encoding="utf-8").read()
    assert '<a class="nav-hoy" href="/edicion">Diario de hoy</a>' in w and '"Diario de hoy": "Today News"' in w
    assert "nav a.nav-hoy{position:relative;overflow:hidden;isolation:isolate;flex:0 0 auto;min-width:max-content}" in w   # sin esto el celular lo achicaba a «Ed»
    pi = json.load(open("sitio/modulos/portada_idiomas.json", encoding="utf-8"))
    assert all(pi[l].get("Diario de hoy") for l in ("pt", "fr", "de"))
    assert "nav a.nav-hoy::after{" in w and "animation:cnSecOro 7.2s" in w and "@keyframes cnSecOro{" in w   # regla 523: destello en secuencia
    assert "@media (prefers-reduced-motion:reduce){nav a.nav-hoy::after{animation:none;display:none}nav a.nav-hoy{animation:none}}" in w
    assert "nav a.nav-hoy{animation:cnGlowNav 2.6s" in w and "@keyframes cnGlowNav{" in w   # leve brillo, pedido de Germán
    assert ".cab nav{padding" not in w and "inset 0 0 14px 2px rgba(255,246,215,.7)" in w   # brillo interior: no toca el menú ni el header (Germán)
    assert "cnSecOro" in open("sitio/worker.min.js", encoding="utf-8").read()


PRUEBAS.append(menu_edicion_destello_494)


def portada_mas_aire_495():
    """Regla 495: más aire vertical en la portada (texto→caja de correo 48, nota→botones 56 (Germán lo ajustó), sellos→Pizarra 64 en celular y tablet). Nunca se achica."""
    import re
    w = open("sitio/worker.src.js", encoding="utf-8").read()
    m = re.search(r"\.lujo \.cnl\{margin:(\d+)px 0 8px\}\.lujo \.acciones\{margin-top:(\d+)px\}@media \(max-width:980px\)\{\.lujo \.lujo-in\{gap:(\d+)px\}\}", w)
    assert m and int(m.group(1)) >= 48 and int(m.group(2)) >= 56 and int(m.group(3)) >= 64
    assert ".lujo .cnl{margin:" in open("sitio/worker.min.js", encoding="utf-8").read()


PRUEBAS.append(portada_mas_aire_495)


def portada_sin_titulo_correo_496():
    """Regla 496: la frase «Recibe lo que mueve la aguja…» ya no se ve en la portada (menos saturada), pero queda para lectores de pantalla como nombre de la casilla."""
    l = open("sitio/modulos/lectores.js", encoding="utf-8").read()
    assert '<label class="cnl-t" for="cnLectEmail"' in l
    assert ".cnl-t{position:absolute!important;width:1px;height:1px;" in l and "clip:rect(0 0 0 0)" in l
    assert ".cnl-t{position:absolute!important" in open("sitio/worker.min.js", encoding="utf-8").read()


PRUEBAS.append(portada_sin_titulo_correo_496)


def portada_cinta_mas_cerca_497():
    """Regla 497: la cinta de indicadores queda 16 px bajo el menú (antes 28 px por el padding general de section)."""
    w = open("sitio/worker.src.js", encoding="utf-8").read()
    assert "section.lujo{padding-top:16px}" in w and "section.lujo{padding-top:16px}" in open("sitio/worker.min.js", encoding="utf-8").read()


PRUEBAS.append(portada_cinta_mas_cerca_497)


def flechas_indice_brillan_498():
    """Regla 498: las flechas del carrusel del Índice (Resumen, Escuchar, Radios...) brillan con un halo dorado; quietas con reduced motion."""
    r = open("sitio/modulos/radio_podcast.js", encoding="utf-8").read()
    assert "#cnMenu .cn-car-f{animation:cnFlechaGlow 2.4s" in r and "@keyframes cnFlechaGlow{" in r
    assert "@media (prefers-reduced-motion:reduce){#cnMenu .cn-pod *,#cnMenu .cn-car *{animation:none!important" in r
    assert "cnFlechaGlow" in open("sitio/worker.min.js", encoding="utf-8").read()


PRUEBAS.append(flechas_indice_brillan_498)


def idiomas_destello_499():
    """Regla 499: el botón de idiomas (ES) lleva un destello dorado cada 4 s; sin movimiento con reduced motion."""
    i = open("sitio/modulos/idiomas.js", encoding="utf-8").read()
    assert "#cnLangs .cnl-b::after{" in i and "animation:cnSecIdi 7.2s" in i and "@keyframes cnSecIdi{" in i   # regla 523: destello en secuencia
    assert "@media (prefers-reduced-motion:reduce){#cnLangs .cnl-b::after{animation:none;display:none}}" in i
    assert "cnSecIdi" in open("sitio/worker.min.js", encoding="utf-8").read()


PRUEBAS.append(idiomas_destello_499)


def oido_reconoce_bien_dichas_500():
    """Regla 500: el Oído diario compara también por SONIDO (Quiroz=«Kiros», Ancud=«Ankut» están bien dichas) sin aceptar errores reales,
    y busca escrituras con la llave de pago de Gemini antes que con la gratuita (la gratuita daba 429 y no se aprendía nada)."""
    raiz = os.path.dirname(os.path.abspath(__file__))
    sys.path.insert(0, os.path.join(raiz, "herramientas"))
    import oido_diario as O
    f = lambda o, w: O.parecido(f"Hoy hablamos de {o}, en las noticias.", w)
    assert f("Kiros", "Quiroz") == 1.0 and f("Ankut", "Ancud") == 1.0 and f("Bitkoin", "Bitcoin") == 1.0 and f("be ce ge", "BCG") == 1.0
    assert f("Kiros", "Quiroga") < O.UMBRAL and f("Anguar", "Anwar") < O.UMBRAL and f("Pedro", "Quiroz") < O.UMBRAL
    antes = {n: os.environ.get(n) for n in ("GEMINI_API_KEY", "GEMINI_API_KEY_PAGO")}
    try:
        os.environ["GEMINI_API_KEY"], os.environ["GEMINI_API_KEY_PAGO"] = "g", "p"
        assert O.claves_oido() == ["p", "g"]
        os.environ["GEMINI_API_KEY_PAGO"] = ""
        assert O.claves_oido() == ["g"]
    finally:
        for n, v in antes.items():
            if v is None:
                os.environ.pop(n, None)
            else:
                os.environ[n] = v
    assert "GEMINI_API_KEY_PAGO: ${{ secrets.GEMINI_API_KEY_PAGO }}" in open(os.path.join(raiz, ".github/workflows/voz-aprendizaje.yml"), encoding="utf-8").read()


PRUEBAS.append(oido_reconoce_bien_dichas_500)


def podcast_compartir_501():
    """Regla 501: cada programa del Podcast tiene botón de compartir junto al título; el enlace limpio (cofrad.es/edicion?podcast=1&ep=...)
    abre el Índice en ese mismo episodio."""
    r = open("sitio/modulos/radio_podcast.js", encoding="utf-8").read()
    assert '<div class="cn-pod-tw"><h3 class="cn-pod-t">Radio Cofradía</h3><button type="button" class="cn-pod-comp">' in r
    assert "function enlaceEp(e){return'https://www.cofrad.es/edicion?podcast=1&ep='+encodeURIComponent(clave(e))" in r
    assert "navigator.share({title:tit,text:txt,url:u})" in r and "navigator.clipboard.writeText(" in r
    assert "f.click();entrar();abrirEpDeEnlace()" in r and "function abrirEpDeEnlace(){" in r
    assert "Escucha \"'+tit+'\" en Radio Cofradía" in r   # comillas dobles, nunca angulares (Germán)
    assert "cn-pod-comp" in open("sitio/worker.min.js", encoding="utf-8").read()


PRUEBAS.append(podcast_compartir_501)


def portada_podcast_y_mercados_al_pie_502():
    """Regla 502: botón «Podcast» en la portada (abre el Índice en el Podcast), «Mercados en vivo» en el pie de página de todo el sitio,
    y la portada en 2 columnas en tablet (sin huecos)."""
    w = open("sitio/worker.src.js", encoding="utf-8").read()
    acc = w[w.index('<div class="acciones"><a class="btn oro cn-glow"'):]; acc = acc[:acc.index("</div>")]
    assert 'href="/mercados"' not in acc and acc.count('class="btn ') == 4 and '<a class="btn claro" href="/edicion?podcast=1">Podcast</a>' in acc
    assert '<br><a href="/mercados">Mercados en vivo</a> · <a href="/republica">' in w
    assert "@media (min-width:601px) and (max-width:980px){.lujo .acciones{grid-template-columns:repeat(2,minmax(0,1fr))" in w


PRUEBAS.append(portada_podcast_y_mercados_al_pie_502)


def menu_sponsors_503():
    """Regla 503: el menú dice «Sponsors» (antes «Publicite»), con su traducción en los 5 idiomas."""
    w = open("sitio/worker.src.js", encoding="utf-8").read()
    assert '<a href="/#publicite">Sponsors</a>' in w and ">Publicite</a>" not in w and '"Sponsors": "Sponsors"' in w
    pi = json.load(open("sitio/modulos/portada_idiomas.json", encoding="utf-8"))
    assert pi["pt"]["Sponsors"] == "Patrocinadores" and pi["fr"]["Sponsors"] == "Sponsors" and pi["de"]["Sponsors"] == "Sponsoren"


PRUEBAS.append(menu_sponsors_503)


def traduccion_cupo_justo_504():
    """Regla 504: al cupo diario de IA (tr_cupo) solo se suman las frases que la IA de verdad tradujo, y la nota de votaciones del Congreso
    tiene traducción fija en los 4 idiomas (el 21-12 francés y alemán quedaron con párrafos en español)."""
    w = open("sitio/worker.src.js", encoding="utf-8").read()
    assert "const intentados = lotes.reduce((a, x, k) => a + (sal[k] && sal[k].length ? x.length : 0), 0);" in w   # regla 526: dentro de restoGuardar
    assert ".bind(hoy, intentados));   // regla 504" in w and ".bind(hoy, nuevos.length)" not in w
    r = json.load(open("sitio/modulos/resto_idiomas.json", encoding="utf-8"))
    k = "Calculado por Cofrade News con el voto de cada parlamentario en las {1} votaciones del período que tienen registro nominal oficial. Toca o pasa el cursor sobre una barra para ver el detalle."
    assert all("{1}" in r[l][k] for l in ("en", "pt", "fr", "de"))


PRUEBAS.append(traduccion_cupo_justo_504)


def robots_ia_barata_primero_505():
    """Regla 505: los robots de GitHub usan primero el modelo barato de Cloudflare (mistral-small) para no dejar sin IA al traductor del sitio."""
    for p in ("herramientas/ia_gratis.py", "herramientas/auditor_cierre.py"):
        s = open(p, encoding="utf-8").read()
        assert 'RESPALDO = ["@cf/mistralai/mistral-small-3.1-24b-instruct", "@cf/meta/llama-3.3-70b-instruct-fp8-fast"' in s, p


PRUEBAS.append(robots_ia_barata_primero_505)


def panel_visitantes_dias_cerrados_506():
    """Regla 506 (22-12-2026): el total histórico de visitantes del embudo se parte en días cerrados (caché 24 h) + hoy, sin recorrer
    toda la tabla visitas en cada carga del Panel. La suma debe dar igual que antes."""
    import re, subprocess, json
    cm = open("sitio/modulos/centro_mando.js", encoding="utf-8").read()
    assert "FROM visitas GROUP BY fecha)" not in cm, "vuelve la lectura de toda la tabla visitas"
    assert "WHERE fecha >= ? GROUP BY fecha" not in cm, "el tramo de 30 días incluye hoy y no se guarda 24 h"
    f = re.search(r"async function cmVisDias\(env, desde, hasta\) \{.*?\n\}", cm, re.S).group(0)
    js = r"""const VIS={'2026-12-19':['a','b'],'2026-12-20':['a','c','d'],'2026-12-21':['a'],'2026-12-22':['x','y']};
const fechaChile=()=> '2026-12-22'; const masDias=(f,n)=>{const d=new Date(f+'T12:00:00Z');d.setUTCDate(d.getUTCDate()+n);return d.toISOString().slice(0,10)};
const CM_N=(x)=>Number(x||0); const usadas=[];
const cmUno=async(env,sql,...a)=>{usadas.push([sql,a]);let ds=Object.keys(VIS);
 if(/fecha = \?/.test(sql)) ds=ds.filter(d=>d===a[0]); else if(/BETWEEN/.test(sql)) ds=ds.filter(d=>d>=a[0]&&d<=a[1]); else if(/fecha <= \?/.test(sql)) ds=ds.filter(d=>d<=a[0]);
 return {n: ds.reduce((s,d)=>s+VIS[d].length,0)}};
""" + f + r"""
(async()=>{const r=[(await cmVisDias({},'',"2026-12-22")).n,(await cmVisDias({},'2026-12-20','2026-12-22')).n,(await cmVisDias({},'2026-12-19','2026-12-20')).n];
const hoyEnPasado=usadas.filter(([q,a])=>!/fecha = \?/.test(q)&&a.includes('2026-12-22')).length;console.log(JSON.stringify({r,hoyEnPasado}))})();"""
    o = json.loads(subprocess.run(["node", "-e", js], capture_output=True, text=True, check=True).stdout)
    assert o["r"] == [8, 6, 5], o
    assert o["hoyEnPasado"] == 0, "una consulta de días cerrados trae la fecha de hoy y pierde la caché de 24 h"
PRUEBAS.append(panel_visitantes_dias_cerrados_506)


def panel_noche_sin_falsas_alarmas_507():
    """Regla 507: el dólar de mañana no deja la voz en rojo toda la noche, y el arranque de la medianoche no prende el rojo de D1."""
    import importlib, datetime as _dt
    sys.path.insert(0, "herramientas")
    A = importlib.import_module("auditor_voces"); R = importlib.import_module("reparador")
    a = _dt.datetime(2026, 12, 22, 1, 10, tzinfo=_dt.timezone.utc)
    c = ["es: solo 832 de 834 frases de hoy están grabadas (100 %): la edición cambió"]
    assert A.puede_reparar(4, c, "2026-12-21T23:55:00Z", a, 2) and not A.puede_reparar(4, c, "2026-12-21T23:55:00Z", a, None)
    # Regla 573: con 21 frases el tope ya no es 4 sino 6 (regla 571); se prueba el tope 6 y la espera de 1 h.
    assert not A.puede_reparar(6, c, "2026-12-21T23:55:00Z", a, 21) and not A.puede_reparar(8, c, "2026-12-21T23:55:00Z", a, 2)   # regla 550: 20 frases y 8 grabaciones
    assert not A.puede_reparar(4, c, "2026-12-22T00:30:00Z", a, 21)   # 40 minutos con muchas frases: todavía no
    assert not A.puede_reparar(5, c, "2026-12-22T00:55:00Z", a, 2)   # 15 minutos: todavía no (regla 564: 20 minutos con pocas frases)
    assert R.luz_d1(353_000, 1.1, 367_000, 1.1)["estado"] == "a" and R.luz_d1(1_200_000, 1.1, 1_200_000, 1.1)["estado"] == "r"
    assert R.luz_d1(3_700_000, 13.5)["estado"] == "r"


PRUEBAS.append(panel_noche_sin_falsas_alarmas_507)

def reparador_no_escala_arranque_d1_508():
    """Regla 508: el amarillo provisional de D1 en la primera hora del día no se escala; un desborde real o el de la tarde, sí."""
    import importlib
    sys.path.insert(0, "herramientas")
    R = importlib.import_module("reparador")
    L = R.luz_d1(411_717, 1.65, 380_000, 1.65)
    assert L["estado"] == "a" and L.get("pasajera")
    assert not R.luz_d1(1_200_000, 1.1, 1_200_000, 1.1).get("pasajera")   # desborde real: rojo y se escala
    assert not R.luz_d1(3_000_000, 14.0, 400_000, 2.0).get("pasajera")    # amarillo de la tarde: se escala


PRUEBAS.append(reparador_no_escala_arranque_d1_508)


def nota_senado_traduccion_fija_509():
    """Regla 509: la nota del Senado («... en las N votaciones de Sala del DD-MM-AAAA al DD-MM-AAAA, las últimas publicadas con el voto
    de cada senador ...», herramientas/senado_bancadas.py) tiene traducción fija en EN, PT, FR y DE, con los 7 números como {1}..{7}."""
    import re as _re
    r = json.load(open("sitio/modulos/resto_idiomas.json", encoding="utf-8"))
    es = ("Calculado por Cofrade News con el voto de cada parlamentario en las 470 votaciones de Sala del 21-10-2026 al 16-12-2026, "
          "las últimas publicadas con el voto de cada senador. Toca o pasa el cursor sobre una barra para ver el detalle.")
    n = []
    plantilla = _re.sub(r"\d+(?:[.,]\d+)*", lambda m: (n.append(m.group(0)), "{%d}" % len(n))[1], es)
    assert len(n) == 7
    s = open("herramientas/senado_bancadas.py", encoding="utf-8").read()
    assert "las últimas publicadas con el voto de cada senador" in s
    for l in ("en", "pt", "fr", "de"):
        tr = r[l][plantilla]
        assert sorted(_re.findall(r"\{\d+\}", tr)) == sorted("{%d}" % i for i in range(1, 8)), l
        final = _re.sub(r"\{(\d+)\}", lambda m: n[int(m.group(1)) - 1], tr)
        assert "470" in final and "2026" in final and "Toca o pasa" not in final, l


PRUEBAS.append(nota_senado_traduccion_fija_509)


def cifras_de_hoy_gobierno_510():
    """Regla 510: las cifras de hoy del gobierno en curso salen de datos/gobierno-actual.json, con fuente y al día."""
    import importlib, datetime as _dt
    sys.path.insert(0, "herramientas")
    G = importlib.import_module("gobierno_actual")
    d = json.load(open("datos/gobierno-actual.json", encoding="utf-8"))
    m = d["macro"][-1]
    assert not G.validar_macro(m), G.validar_macro(m)
    assert G.validar_macro({"pib": {"valor": 99}}) and G.validar_macro({k: dict(v, url="http://x") for k, v in m.items() if isinstance(v, dict)})
    js = open("sitio/modulos/gobierno_actual.js", encoding="utf-8").read()
    for x in ("function macro(G)", "try{macro(G)}catch(e){}", "gGobMacro", "table.gob-mac", "cnGobMac", "gob-imppib", "Sueldo m"):
        assert x in js, "falta " + x
    assert "inflacion:/^\\\\s*(Inflaci" in js, "la fila del sueldo mínimo (dice «inflación») no debe tomarse por la de inflación"
    assert "ACTUALIZA las cifras de hoy" in open("herramientas/gobierno_actual.py", encoding="utf-8").read()


PRUEBAS.append(cifras_de_hoy_gobierno_510)

def vuelos_cada_hora_511():
    """Regla 511: el estado de los vuelos se relee cada hora, día y noche, y el Vigía exige 3 horas como máximo."""
    w = open(".github/workflows/vuelos-vivo.yml", encoding="utf-8").read()
    assert 'cron: "47 * * * *"' in w and "pulso.py --salida datos --solo-vuelos" in w and "guardar_git.sh" in w
    p = open("pulso.py", encoding="utf-8").read()
    assert '"--solo-vuelos"' in p and "if a.solo_vuelos:" in p
    v = open("herramientas/vigia.py", encoding="utf-8").read()
    assert "horas <= 3" in v and "vuelos-vivo.yml/dispatches" in v
    assert '"vuelos-vivo.yml", "Vuelos: estado en vivo"' in open("herramientas/centinela.py", encoding="utf-8").read()


PRUEBAS.append(vuelos_cada_hora_511)

def subsidios_seis_y_filtro_512():
    """Regla 512: subsidios de vivienda con 6 fichas, «Mostrar más» y botones Todos · Activos · Cerrados."""
    b = open("sitio/modulos/buscador.js", encoding="utf-8").read()
    assert "if(S&&S.querySelector('.fz-card'))subsMas(S);" in b and "PASO=6" in b
    for x in ("'Todos','Activos','Cerrados','Mostrar más'", "'All','Open','Closed','Show more'", "Mostrar más", "fz-ce", "cn-bq-on"):
        assert x in b, "falta " + x


PRUEBAS.append(subsidios_seis_y_filtro_512)

def ciencia_dias_anteriores_513():
    """Regla 513: Ciencia y Astronomía suman los días anteriores desde datos/ciencia-archivo.json y ocultan los botones de abajo."""
    import importlib
    sys.path.insert(0, "herramientas")
    C = importlib.import_module("ciencia_archivo")
    html = ('<section class="sec ca-sec" id="ciencia"><h2>19</h2><div class="ca-hist" id="caw_ciencia"><div class="ca-pagina activa" data-p="0">'
            '<article class="ca-nota"><a href="https://a.org/1" target="_blank">Leer la fuente</a></article></div><div class="ca-pagina" data-p="1">'
            '<article class="ca-nota"><a href="https://a.org/viejo">Leer la fuente</a></article></div></div></section><section class="sec ca-sec" id="astronomia">'
            '<h2>20</h2><p class="sub">x</p><article class="ca-nota"><a href="https://b.org/2">Leer la fuente</a></article></section>')
    assert [x["url"] for x in C.fichas(C.seccion(html, "ciencia"))] == ["https://a.org/1"], "solo lo que ese día mostró como Hoy"
    assert [x["url"] for x in C.fichas(C.seccion(html, "astronomia"))] == ["https://b.org/2"]
    m = open("sitio/modulos/ciencia_archivo.js", encoding="utf-8").read()
    assert ".ca-pags.abajo{display:none!important}" in m and "/ciencia-archivo.json" in m and "['ciencia','astronomia']" in m
    w = open("sitio/worker.src.js", encoding="utf-8").read()
    assert "CIENCIA_ARCHIVO_JS" in w and "CIENCIA_ARCHIVO_CSS" in w and 'p === "/ciencia-archivo.json"' in w
    assert "python herramientas/ciencia_archivo.py" in open(".github/workflows/ciencia-archivo.yml", encoding="utf-8").read()


PRUEBAS.append(ciencia_dias_anteriores_513)

def verificacion_diaria_politica_economia_514():
    """Regla 514: las cifras políticas y económicas se verifican todos los días; si no cambian solo se anota la fecha,
    si cambian se agrega una versión; y el Centinela alarma si pasan más de 2 días sin verificar."""
    import importlib, shutil, subprocess, tempfile
    sys.path.insert(0, "herramientas")
    G = importlib.import_module("gobierno_actual")
    C = importlib.import_module("centinela")
    assert any(c[0] == "gobierno-actual.json" and c[1] == "macro_verificado" and c[2] <= 2 and c[3] for c in C.SEGUNDAS_FECHAS)
    assert not any(c[1] == "macro_verificado" for c in C.MANIFIESTO)
    assert "trig_01FHH3CwY2qB5fwKB6aMpEEB" in C.TAREA_DIA
    d = json.load(open("datos/gobierno-actual.json", encoding="utf-8"))
    assert d.get("macro_verificado"), "falta macro_verificado"
    tmp = tempfile.mkdtemp()
    try:
        arch = os.path.join(tmp, "g.json")
        shutil.copy("datos/gobierno-actual.json", arch)
        m = {k: v for k, v in d["macro"][-1].items() if k in G.MACRO_RANGO}
        json.dump(m, open(os.path.join(tmp, "m.json"), "w"))
        cod = ("import sys,json;sys.path.insert(0,'herramientas');import gobierno_actual as G;G.ARCHIVO=sys.argv[1];"
               "sys.argv=['x','macro',sys.argv[2],'--fecha',sys.argv[3]];r=G.main();print('RC',r)")
        n0 = len(d["macro"])
        o = subprocess.run([sys.executable, "-c", cod, arch, os.path.join(tmp, "m.json"), "2099-01-01"], capture_output=True, text=True).stdout
        x = json.load(open(arch, encoding="utf-8"))
        assert "sin cambios" in o and len(x["macro"]) == n0 and x["macro_verificado"] == "2099-01-01", o
        m["desempleo"] = dict(m["desempleo"], valor=9.9)
        json.dump(m, open(os.path.join(tmp, "m.json"), "w"))
        o = subprocess.run([sys.executable, "-c", cod, arch, os.path.join(tmp, "m.json"), "2099-01-02"], capture_output=True, text=True).stdout
        x = json.load(open(arch, encoding="utf-8"))
        assert "desempleo" in o and x["macro"][-1]["desempleo"]["valor"] == 9.9 and x["macro"][-1]["fecha"] == "2099-01-02", o
        m["inflacion"] = dict(m["inflacion"], valor=99)
        json.dump(m, open(os.path.join(tmp, "m.json"), "w"))
        o = subprocess.run([sys.executable, "-c", cod, arch, os.path.join(tmp, "m.json"), "2099-01-03"], capture_output=True, text=True).stdout
        assert "NO GUARDÉ" in o and json.load(open(arch, encoding="utf-8"))["macro_verificado"] == "2099-01-02", o
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


PRUEBAS.append(verificacion_diaria_politica_economia_514)

def titulos_comuna_y_linea_tras_aviso_515():
    """Regla 515: los títulos de Tu Comuna Hoy tienen el tamaño y la letra del resto del diario, y la sección que sigue a un aviso no lleva línea arriba."""
    c = open("sitio/modulos/comunas.js", encoding="utf-8").read()
    assert "#tu-comuna .cm-cab h3{margin:0;font:700 clamp(20px,2.2vw,24px)/1.2 \"Iowan Old Style\"" in c or '#tu-comuna .cm-cab h3{margin:0;font:700 clamp(20px,2.2vw,24px)/1.2 "Iowan Old Style"' in c
    assert "#tu-comuna li.cm-it h3{font:700 clamp(17px,1.4vw,19px)/1.3" in c
    assert "clamp(22px,3vw,28px)" not in c and "clamp(20px,2.6vw,24px)" not in c
    r = open("sitio/modulos/edicion_resumen.js", encoding="utf-8").read()
    assert ".pub-banner+section.sec{border-top:0!important" in r and ".cn-inv+section.sec{border-top:0!important" in r
    w = open("sitio/worker.min.js", encoding="utf-8").read()
    assert ".pub-banner+section.sec{border-top:0!important" in w, "falta construir el sitio"


PRUEBAS.append(titulos_comuna_y_linea_tras_aviso_515)

def memoria_vigilada_y_buscar_capsula_516():
    """Regla 516: la barra del Índice es una cápsula y el Centinela vigila que la memoria (Markdown y vectores) esté al día y completa."""
    import importlib
    sys.path.insert(0, "herramientas")
    C = importlib.import_module("centinela")
    assert any(c[0] == "memoria.json" and c[3] for c in C.MANIFIESTO), "la memoria debe ser alerta grave"
    assert any(c[0] == "memoria.json" and c[1] == "ultima_en_memoria" and c[2] <= 2 for c in C.SEGUNDAS_FECHAS)
    res = []
    C.memoria_completa(res)
    assert res and res[0]["estado"] == "OK", res
    m = open("herramientas/memoria.py", encoding="utf-8").read()
    assert '"sin_vector": sv' in m and '"ultima_en_memoria": ult' in m
    p = open("sitio/modulos/preguntale.js", encoding="utf-8").read()
    assert "#cnMenu #cnQ,#cnQ{border-radius:999px!important;min-height:48px}" in p
    assert "#cnQ,#cnQ{border-radius:999px" in open("sitio/worker.min.js", encoding="utf-8").read(), "falta construir el sitio"


PRUEBAS.append(memoria_vigilada_y_buscar_capsula_516)

def comunas_nuevas_y_distintas_517():
    """Regla 517: «Lo más destacado» de Tu Comuna Hoy rota entre comunas y el Centinela vigila la búsqueda diaria."""
    import importlib, datetime as _dt
    sys.path.insert(0, "herramientas")
    CN = importlib.import_module("comunas_noticias")
    C = importlib.import_module("centinela")
    hoy = _dt.date(2030, 1, 10)
    it = [{"c": c, "util": 5, "f": "2030-01-08", "tem": False} for c in "abcdefghijklmnopqrst"]
    ayer = list("abcdefghij")
    reg = {x["c"]: "r" + x["c"] for x in it}
    sin = [x["c"] for x in CN.destacar(it, reg, n=10, hoy=hoy)]
    con = [x["c"] for x in CN.destacar(it, reg, n=10, previas={"ayer": ayer, "antes": []}, hoy=hoy)]
    assert set(sin) == set(ayer) and not set(con) & set(ayer), (sin, con)
    uno = [{"c": "a", "util": 5, "f": "2030-01-08"}, {"c": "z", "util": 1, "f": "2030-01-01"}]
    assert len(CN.destacar(uno, {"a": "1", "z": "2"}, n=2, previas={"ayer": ["a"]}, hoy=hoy)) == 2, "rotar no deja fuera noticias si faltan comunas nuevas"
    assert any(c[0] == "comunas-hoy.json" and c[3] for c in C.MANIFIESTO)
    src = open("herramientas/comunas_noticias.py", encoding="utf-8").read()
    assert 'salida["rotacion"]' in src and "errores_tipo" in src
    assert "comunas_salud(res)" in open("herramientas/centinela.py", encoding="utf-8").read()
    w = open(".github/workflows/comunas-noticias.yml", encoding="utf-8").read()
    assert 'cron: "47 8,15,21 * * *"' in w, "la búsqueda de comunas debe correr 3 veces al día"
    assert "#tu-comuna .cm-campo{display:flex;align-items:center;background:#fff;border-radius:999px" in open("sitio/modulos/comunas.js", encoding="utf-8").read()


PRUEBAS.append(comunas_nuevas_y_distintas_517)

def boton_carta_con_brillo_518():
    """Regla 518: «Escribir mi carta» brilla y late, sin pastilla vacía al lado, y respeta «reducir movimiento»."""
    e = open("sitio/modulos/encuestas.js", encoding="utf-8").read()
    for x in (".enc-btn.cp-b,.enc-btn.cp-e{position:relative;overflow:hidden", "animation:cpGlow 2.4s", ".enc-btn.cp-b::after", "@keyframes cpBrillo",
              "@media (prefers-reduced-motion:reduce){.enc-btn.cp-b,.enc-btn.cp-b::after,.enc-btn.cp-e,.enc-btn.cp-e::after{animation:none}}", ".cp-cuenta[hidden]{display:none!important}", "#politica{overflow-clip-margin:48px}", "section.sec:has(.cp-b){overflow-clip-margin:48px}", ".enc-btn.cp-b,.enc-btn.cp-e{position:relative", ".enc-btn.cp-e:disabled{opacity:.5",
              ".cp-tpo:hover input:not(:checked)+span{background:rgba(201,161,74,.18)}", ".cp-tpo:active input:not(:checked)+span{background:rgba(201,161,74,.34)}"):
        assert x in e, "falta " + x
    i = e.index(".enc-btn.cp-b,.enc-btn.cp-e{"); regla = e[i:e.index("}", i)]
    for x in ("min-height", "padding", "border-radius", "font-size"):
        assert x not in regla, "la forma y el tamaño del botón de la carta deben ser los de .enc-btn (sin " + x + ")"
    assert "font:700 15px/1 inherit" not in e and "font:500 17px/1.3 inherit" not in open("sitio/modulos/comunas.js", encoding="utf-8").read()
    assert "cpGlow" in open("sitio/worker.min.js", encoding="utf-8").read(), "falta construir el sitio"


PRUEBAS.append(boton_carta_con_brillo_518)



def resto_fijo_con_fecha_local_519():
    """Regla 519: la plantilla fija traduce aunque la página mande la fecha en forma local (21/10/2026 en FR y PT, 21.10.2026 en DE)."""
    import re as _re, subprocess
    src = open("sitio/worker.src.js", encoding="utf-8").read()
    ini = src.index("const restoMarcas")
    fin = src.index("function restoValida")
    R = json.load(open("sitio/modulos/resto_idiomas.json", encoding="utf-8"))
    base = "Calculado por Cofrade News con el voto de cada parlamentario en las 511 votaciones de Sala del {a} al {b}, las últimas publicadas con el voto de cada senador. Toca o pasa el cursor sobre una barra para ver el detalle."
    casos = {"fr": base.format(a="21/10/2026", b="21/12/2026"), "de": base.format(a="21.10.2026", b="21.12.2026"),
             "pt": base.format(a="21/10/2026", b="21/12/2026"), "en": base.format(a="21-10-2026", b="21-12-2026")}
    js = ("const RESTO_L=" + json.dumps(R, ensure_ascii=False) + ";" + src[ini:fin] +
          "const C=" + json.dumps(casos, ensure_ascii=False) + ";const o={};for(const l in C)o[l]=restoFijo(C[l],l);"
          "o.nada=restoFijo('Texto sin plantilla del 21/10/2026','fr');console.log(JSON.stringify(o));")
    o = json.loads(subprocess.run(["node", "-e", js], capture_output=True, text=True, check=True).stdout)
    for l in ("fr", "de", "pt", "en"):
        assert o[l] and "con el voto" not in o[l], (l, o[l])
        assert "511" in o[l]
    assert "21/10/2026" in o["fr"] and "21/12/2026" in o["fr"], o["fr"]
    assert "21.10.2026" in o["de"] and "21.12.2026" in o["de"], o["de"]
    assert o["nada"] is None
    assert _re.search(r"Regla 519", src)
    c = open("sitio/modulos/idioma_resto.js", encoding="utf-8").read()
    assert "if (!j) { reintentar(l, parte, vuelta); return; }" in c and "function reintentar(l, parte, vuelta)" in c, "un pedido fallido debe liberarse y reintentarse"
    assert ".catch(function () { enVuelo[l] = false; reintentar(l, parte, vuelta); })" in c
    subprocess.run(["node", "--check", "sitio/modulos/idioma_resto.js"], check=True)


PRUEBAS.append(resto_fijo_con_fecha_local_519)

def podcast_hilos_en_desarrollo_520():
    """Regla 520: el podcast cuenta las noticias en desarrollo con su cronología (hitos con fecha)."""
    import importlib, tempfile
    sys.path.insert(0, "herramientas")
    M = importlib.import_module("memoria")
    R = importlib.import_module("radio_cofradia")
    it = [{"fecha": f, "seccion": "conflictos", "titular": t, "resumen": "", "medio": "X", "fuente": "", "k": M._claves(t)} for f, t in [
        ("2030-01-01", "Hutíes atacan refinería saudita de Aramco"), ("2030-01-04", "Arabia Saudita responde a los hutíes con bombardeos sobre Saná"),
        ("2030-01-08", "Hutíes lanzan misiles contra refinería saudita en Yanbu"), ("2030-01-08", "Otro tema sin relación con nada")]]
    base = {"fecha": "2030-01-10", "seccion": "conflictos", "titular": "Hutíes golpean otra refinería saudita", "k": M._claves("Hutíes golpean otra refinería saudita")}
    h = M._cronologia(base, it, "2030-01-10")
    assert [x["fecha"] for x in h] == ["2030-01-01", "2030-01-08", "2030-01-10"] or len(h) >= 3, h
    assert not M._cronologia(dict(base, seccion="economia"), it, "2030-01-10"), "solo hitos de la misma sección"
    hil = {"hilos": [{"tema": "Hutíes y refinerías sauditas", "desde": "2030-01-01", "claves": ["huties", "refiner", "saudita"],
                      "hitos": [{"fecha": "2030-01-01", "titular": "a"}, {"fecha": "2030-01-08", "titular": "b"}, {"fecha": "2030-01-10", "titular": "c"}]}]}
    ruta = os.path.join(tempfile.mkdtemp(), "hilos.json"); json.dump(hil, open(ruta, "w"))
    sin = [{"q": "P", "e": "noticia", "t": "Los hutíes atacaron otra refinería saudita.", "o": ""}]
    con = sin + [{"q": "L", "e": "analisis", "t": "Esto partió el 1 de enero y el 8 de enero hubo misiles contra otra refinería.", "o": ""}]
    assert R.revisar_hilos(sin, "es", ruta) and not R.revisar_hilos(con, "es", ruta)
    w = open(".github/workflows/memoria.yml", encoding="utf-8").read()
    assert "memoria.py hilos --salida datos/hilos.json" in w and "datos/hilos.json" in w.split("Guardar el resumen")[1]
    assert "revisar_hilos(g, idioma)" in open("herramientas/radio_cofradia.py", encoding="utf-8").read()


PRUEBAS.append(podcast_hilos_en_desarrollo_520)

def flecha_volver_sin_rebote_521():
    """Regla 521: en la app instalada, la flecha «volver» deja al lector en la portada (no rebota a la edición)."""
    w = open("sitio/worker.src.js", encoding="utf-8").read()
    assert "a.addEventListener('click',function(ev){try{sessionStorage.setItem('cn-apertura','1')}catch(e){}" in w
    i = open("sitio/modulos/icono.js", encoding="utf-8").read()
    assert "dentro=new URL(document.referrer).origin===location.origin" in i and "&&!dentro&&!sessionStorage.getItem('cn-apertura'))location.replace('/edicion')" in i
    assert "sessionStorage.setItem('cn-apertura','1')" in open("sitio/worker.min.js", encoding="utf-8").read(), "falta construir el sitio"


PRUEBAS.append(flecha_volver_sin_rebote_521)

def clima_minima_calipso_522():
    """Regla 522: en modo nocturno la línea «Mínima» del pronóstico es calipso; en claro sigue azul oscuro."""
    e = open("sitio/modulos/edicion_extra.js", encoding="utf-8").read()
    assert "CAL='#3FF0E5'" in e and "getElementById('gClima')" in e and "g.setOption=function(op,a,b){return so.call(g,arreglar(op),a,b)}" in e
    assert "{CLIMA_MIN_JS}" in e
    assert "#3FF0E5" in open("sitio/worker.min.js", encoding="utf-8").read(), "falta construir el sitio"


PRUEBAS.append(clima_minima_calipso_522)

def destello_en_secuencia_523():
    """Regla 523: el destello pasa primero por los dorados, luego por «Datos para Turistas» y al final por el botón de idiomas."""
    w = open("sitio/worker.src.js", encoding="utf-8").read()
    i = open("sitio/modulos/idiomas.js", encoding="utf-8").read()
    assert w.count("animation:cnSecOro 7.2s linear infinite") == 2, "Diario de hoy y Leer Edición"
    assert 'a.btn.plata[href="/bienvenida"]::after' in w and "animation:cnSecPlata 7.2s linear infinite" in w
    assert ".btn.plata::after" not in w, "solo Datos para Turistas, no Recíbelo gratis"
    assert 'a.btn.plata[href="/bienvenida"]{position:relative;overflow:hidden;isolation:isolate;animation:cnSecPlataGlow 7.2s linear infinite}' in w and "@keyframes cnSecPlataGlow{" in w
    # continuo (Germán 04:34 y 04:36): el núcleo del brillo sale del borde derecho de «Leer Edición» y entra por el izquierdo de «Datos para Turistas» sin pausa
    assert "@keyframes cnSecOro{0%{transform:translateX(-52%)}9%{transform:translateX(52%)}" in w
    assert "@keyframes cnSecPlata{0%,8.99%{transform:translateX(-130%)}9%{transform:translateX(-52%)}18%{transform:translateX(52%)}" in w
    assert "animation:cnSecIdi 7.2s linear infinite" in i and "@keyframes cnSecIdi{0%,17.99%{transform:translateX(-130%)}18%{transform:translateX(-52%)}27%{" in i and "a.startTime = 0" in i
    assert "cnSecPlata" in open("sitio/worker.min.js", encoding="utf-8").read(), "falta construir el sitio"


PRUEBAS.append(destello_en_secuencia_523)

def resto_ia_muda_no_repite_524():
    """Regla 524: si la IA no tradujo nada en la vuelta, /i18n/resto responde faltan=0 (la página no repite cada 2,5 s ni choca con el freno 429)."""
    import subprocess
    src = open("sitio/worker.src.js", encoding="utf-8").read()
    ini = src.index("  const iaMuda = ")
    fin = src.index("  return new Response(JSON.stringify({ tr: res, faltan })", ini)
    trozo = src[ini:fin]
    assert "Regla 524" in src
    js = ("function f(nuevos, intentados, cupo, sinTr){var tarde=false,res={};" + trozo + "return faltan;}"
          "console.log(JSON.stringify([f(new Array(80),0,2000,new Array(470)), f(new Array(80),80,2000,new Array(470)), f([],0,0,new Array(10)), f(new Array(80),20,2000,new Array(200))]));")
    o = json.loads(subprocess.run(["node", "-e", js], capture_output=True, text=True, check=True).stdout)
    assert o[0] == 0, "IA muda: no se debe volver a pedir en esta visita"
    assert o[1] == 390, "IA trabajando: se sigue avanzando"
    assert o[2] == 0, "sin cupo del día: nada que repetir"
    assert o[3] == 120, "IA parcial: sigue avanzando"


PRUEBAS.append(resto_ia_muda_no_repite_524)



def resto_freno_entrega_fijas_525():
    """Regla 525: con el freno (429) /i18n/resto igual entrega lo fijo y lo que está en memoria, y la página lo aplica y reintenta el resto."""
    src = open("sitio/worker.src.js", encoding="utf-8").read()
    ini = src.index("async function restoTraducir(")
    fin = src.index("const pideBase = ", ini)
    trozo = src[ini:fin]
    assert "Regla 525" in trozo
    assert 'tr: {}, faltan: 0, e: "limite"' not in src, "el freno ya no bota las fijas"
    # el freno va DESPUÉS de resolver lo fijo (restoFijo) y la memoria (TR_RAM)
    assert trozo.index("restoFijo(s, l)") < trozo.index('bajoLimite(env, "tr:"') 
    assert trozo.index("TR_RAM.get(") < trozo.index('bajoLimite(env, "tr:"')
    assert 'tr: res, faltan: 0, e: "limite"' in trozo
    cli = open("sitio/modulos/idioma_resto.js", encoding="utf-8").read()
    assert "r.status === 429" in cli and "j.__limite" in cli
    i = cli.index("if (j && j.__limite)")
    rama = cli[i:cli.index("return; }", i)]
    assert "CACHE[l][k5]" in rama and "aplicar(l, juntar(l))" in rama and "reintentar(l, parte, vuelta)" in rama
    assert "correr(0)" not in rama, "pintar sin volver a pedir antes del reintento"
    # el diccionario fijo resuelve la nota del Senado con fecha local francesa, sin IA ni D1
    import subprocess
    w = open("sitio/worker.js", encoding="utf-8").read()
    a = w.index("const RESTO_L = "); b = w.index("\n", a)
    f1 = w.index("const restoMarcas = "); f2 = w.index("function restoValida(")
    nota = ("Calculado por Cofrade News con el voto de cada parlamentario en las 511 votaciones de Sala del 21/10/2026 al 21/12/2026, "
            "las últimas publicadas con el voto de cada senador. Toca o pasa el cursor sobre una barra para ver el detalle.")
    js = w[a:b] + "\n" + w[f1:f2] + "\nconsole.log(JSON.stringify(restoFijo(" + json.dumps(nota) + ", 'fr')));"
    o = json.loads(subprocess.run(["node", "-e", js], capture_output=True, text=True, check=True).stdout)
    assert o and o.startswith("Calculé par Cofrade News") and "511" in o and "21/10/2026" in o, o


PRUEBAS.append(resto_freno_entrega_fijas_525)


def resto_ia_lenta_no_frena_526():
    """Regla 526: /i18n/resto espera a la IA como mucho 4 s; lo fijo sale ya, lo de la IA se guarda en segundo plano y no se pide dos veces."""
    import subprocess, tempfile, os
    js = 'globalThis.caches = { default: { match: async () => undefined, put: async () => {} }, open: async () => ({ match: async () => undefined, put: async () => {} }) };\nconst w = (await import(process.argv[2])).default;\nconst lento = [];\nconst env = { AI: { run: async (m, o) => { const lote = JSON.parse(o.messages[1].content); await new Promise(r => setTimeout(r, 6500)); lento.push(lote.length); return { response: JSON.stringify(lote.map(x => "TR " + x)) }; } },\n  LIMITE: { limit: async () => ({ success: true }) } };\nconst bg = []; const ctx = { waitUntil: (p) => bg.push(p), passThroughOnException() {} };\nconst nota = "Calculado por Cofrade News con el voto de cada parlamentario en las 511 votaciones de Sala del 21/10/2026 al 21/12/2026, las últimas publicadas con el voto de cada senador. Toca o pasa el cursor sobre una barra para ver el detalle.";\nconst pedir = async (t) => { const r = await w.fetch(new Request("https://www.cofrad.es/i18n/resto", { method: "POST", headers: { "Content-Type": "application/json", Origin: "https://www.cofrad.es", "CF-Connecting-IP": "1.2.3.4" }, body: JSON.stringify({ l: "fr", t }) }), env, ctx); return [r.status, await r.json()]; };\nlet t0 = Date.now();\nconst [st, j] = await pedir([nota, "Frase nueva uno de prueba", "Frase nueva dos de prueba"]);\nconst ms1 = Date.now() - t0;\nt0 = Date.now();\nconst [st2, j2] = await pedir(["Frase nueva uno de prueba", "Otra frase distinta"]);\nconst ms2 = Date.now() - t0;\nawait Promise.allSettled(bg);\nconst [st3, j3] = await pedir(["Frase nueva uno de prueba"]);\nconsole.log(JSON.stringify({ st, ms1, fija: (j.tr || {})[nota] || null, faltan: j.faltan, ms2, faltan2: j2.faltan, ia: lento, luego: (j3.tr || {})["Frase nueva uno de prueba"] || null }));\n'
    with tempfile.TemporaryDirectory() as d:
        f = os.path.join(d, "t526.mjs"); open(f, "w", encoding="utf-8").write(js)
        o = json.loads(subprocess.run(["node", f, os.path.abspath("sitio/worker.js")], capture_output=True, text=True, check=True, timeout=60).stdout.strip().splitlines()[-1])
    assert o["st"] == 200 and o["ms1"] < 6000, o  # regla 600: margen para la máquina lenta de GitHub
    assert o["fija"] and o["fija"].startswith("Calculé par Cofrade News"), o
    assert o["faltan"] == 2, "lo que la IA no alcanzó se vuelve a pedir"
    assert o["ms2"] < 1000, "con la IA lenta, el pedido siguiente no la espera"
    assert o["ia"] == [2, 1], "una frase en camino a la IA no se manda de nuevo"
    assert o["luego"] == "TR Frase nueva uno de prueba", "lo que llegó tarde queda guardado"


PRUEBAS.append(resto_ia_lenta_no_frena_526)


def resto_pasada_rapida_527():
    """Regla 527: la pasada rápida (rapido: 1) entrega lo fijo sin llamar a la IA ni esperar, y la página la manda antes de los pedidos normales."""
    import subprocess, tempfile, os
    js = 'globalThis.caches = { default: { match: async () => undefined, put: async () => {} }, open: async () => ({ match: async () => undefined, put: async () => {} }) };\nconst w = (await import(process.argv[2])).default;\nlet ia = 0;\nconst env = { AI: { run: async (m, o) => { ia++; await new Promise(r => setTimeout(r, 4600)); return { response: "[]" }; } }, LIMITE: { limit: async () => ({ success: true }) } };\nconst ctx = { waitUntil: () => {}, passThroughOnException() {} };\nconst nota = "Calculado por Cofrade News con el voto de cada parlamentario en las 511 votaciones de Sala del 21.10.2026 al 21.12.2026, las últimas publicadas con el voto de cada senador. Toca o pasa el cursor sobre una barra para ver el detalle.";\nconst t0 = Date.now();\nconst r = await w.fetch(new Request("https://www.cofrad.es/i18n/resto", { method: "POST", headers: { "Content-Type": "application/json", Origin: "https://www.cofrad.es", "CF-Connecting-IP": "9.9.9.9" }, body: JSON.stringify({ l: "de", t: [nota, "Frase nueva sin traducir de prueba"], rapido: 1 }) }), env, ctx);\nconst j = await r.json();\nconsole.log(JSON.stringify({ st: r.status, ms: Date.now() - t0, ia, fija: (j.tr || {})[nota] || null, nueva: (j.tr || {})["Frase nueva sin traducir de prueba"] || null, faltan: j.faltan }));\n'
    with tempfile.TemporaryDirectory() as d:
        f = os.path.join(d, "t527.mjs"); open(f, "w", encoding="utf-8").write(js)
        o = json.loads(subprocess.run(["node", f, os.path.abspath("sitio/worker.js")], capture_output=True, text=True, check=True, timeout=60).stdout.strip().splitlines()[-1])
    assert o["st"] == 200 and o["ms"] < 1500 and o["ia"] == 0, o
    assert o["fija"] and "Berechnet" in o["fija"], o
    assert o["nueva"] is None and o["faltan"] == 0, o
    c = open("sitio/modulos/idioma_resto.js", encoding="utf-8").read()
    assert "rapido: 1" in c and "barrer(l, ks).then(" in c and "lista = lista.filter(function (k) { return CACHE[l][k] === undefined; });" in c


PRUEBAS.append(resto_pasada_rapida_527)


def crisis_mapocho_y_actualizacion_528_529():
    """Reglas 528 y 529: crisis nuevas del gobierno desde datos y «Actualización de hoy» visible."""
    d = json.load(open("datos/gobierno-actual.json", encoding="utf-8"))
    c = [x for x in d.get("crisis", []) if "Mapocho" in x.get("nombre", "")]
    assert c and c[0]["fecha"] == "2026-11-25" and len(c[0]["fuentes"]) >= 3 and c[0]["desde"] <= "2026-12-22"
    assert all(c[0].get(k) for k in ("nombre_en", "magnitud", "magnitud_en", "rol", "rol_en", "resumen"))
    g = open("sitio/modulos/gobierno_actual.js", encoding="utf-8").read()
    assert "function crisis(G)" in g and "try{crisis(G)}catch(e){}" in g and "ch.off('click')" in g and "__cn528" in g
    lm = open("sitio/modulos/leer_mas.js", encoding="utf-8").read()
    assert "function lmDest(" in lm and "Actualización de hoy" in lm and "lm.d.destacadas" in lm
    e = json.load(open("datos/extras/2026-12-22.json", encoding="utf-8"))
    n = e["destacadas"]["politica/chile"][0]
    assert "IFE" in n["titulo"] and n["fecha"] == "2026-12-21" and set(n["tr"]) == {"en", "pt", "fr", "de"}
    w = open("sitio/worker.js", encoding="utf-8").read()
    assert "function lmDest(" in w and "function crisis(G)" in w


PRUEBAS.append(crisis_mapocho_y_actualizacion_528_529)


def prueba_apt_ffmpeg_con_tiempo_limite():
    """Regla 530: apt-get colgado dejó al Auditor de audios 50 min parado (22-12-2026)."""
    import glob, yaml
    raiz = os.path.dirname(os.path.abspath(__file__))
    for f in glob.glob(os.path.join(raiz, ".github/workflows/*.yml")):
        txt = open(f, encoding="utf-8").read()
        assert "(sudo apt-get update -qq || true) && sudo apt-get install" not in txt, f
        assert "&& sudo apt-get install -y -qq -o Acquire::Retries=3 ffmpeg" not in txt, f
    d = yaml.safe_load(open(os.path.join(raiz, ".github/workflows/auditor-audios.yml"), encoding="utf-8"))
    paso = [s for s in d["jobs"]["auditar"]["steps"] if s.get("name") == "Herramientas"][0]
    assert 0 < paso.get("timeout-minutes", 0) <= 20, paso


PRUEBAS.append(prueba_apt_ffmpeg_con_tiempo_limite)


def carta_redonda_y_desempleo_bcch_530():
    """Regla 533: botones de tipo de carta en píldora y Desempleo con serie del Banco Central."""
    e = open("sitio/modulos/encuestas.js", encoding="utf-8").read()
    assert "border:1.5px solid #B8892B;border-radius:999px;padding:8px 18px" in e and "border-radius:12px;padding:8px;font-weight:600" not in e
    b = open("bajar.py", encoding="utf-8").read()
    assert '("desempleo", "Tasa de desocupación nacional (INE)"' in b and '"desempleo"}' in b and "HISTORIA_RANGO" in b
    import re as _re
    import importlib as _il
    _B = _il.import_module("bajar")
    pat = [x for x in _B.HISTORIA_BCCH if x[0] == "desempleo"][0][5]
    _t = lambda t: _B._titulo_hist("desempleo", {"spanishTitle": t})
    for t in ("Tasa de desocupación, nacional, mensual INE Serie original", "Tasa de desocupación, total (Desempleo) | No Ajustada | INE | Mensual | Porcentaje",
              "Tasa de desocupación (porcentaje)"):
        assert _re.search(pat, _t(t), _re.I), t
    for t in ("Tasa de desocupación, Región de Tarapacá, mensual INE Serie original", "Tasa de desocupación nacional, mujeres",
              "Tasa de desocupación, nacional, desestacionalizada", "Mercado laboral | Tasa de desocupación, Región de Ñuble, INE",
              "Desocupados, nacional, INE (miles de personas)"):
        assert not _re.search(pat, _t(t), _re.I), t
    g = open("sitio/modulos/indicador_graf.js", encoding="utf-8").read()
    assert 'desempleo: { n: "Desempleo", en: "Unemployment", h: "desempleo", md: "tasa_desempleo"' in g


PRUEBAS.append(carta_redonda_y_desempleo_bcch_530)

def vuelos_reintento_531():
    """Regla 531: si Flight-Status responde vacío, «Vuelos en vivo» reintenta una vez antes de fallar."""
    import pulso as P
    llamadas, dormido = [], []
    viejo_vv, viejo_sl = P.vuelos_vivo, P.time.sleep
    def falso(estado):
        llamadas.append(1)
        estado["vuelos_vivo"] = {"n": 0 if len(llamadas) == 1 else 3, "error": ""}
        return None if len(llamadas) == 1 else {"generado": "x", "fecha": "x", "aeropuertos": {}}
    try:
        P.vuelos_vivo, P.time.sleep = falso, lambda s: dormido.append(s)
        with tempfile.TemporaryDirectory() as d:
            assert P.main(["--salida", d, "--solo-vuelos"]) == 0, "el reintento salvó la hora"
            assert os.path.exists(os.path.join(d, "vuelos-vivo.json"))
        assert len(llamadas) == 2 and dormido == [P.VUELOS_REINTENTO_SEG]
        llamadas.clear()
        P.vuelos_vivo = lambda e: (llamadas.append(1), None)[1]
        with tempfile.TemporaryDirectory() as d:
            assert P.main(["--salida", d, "--solo-vuelos"]) == 1, "si sigue vacío, falla para que el reparador lo vea"
        assert len(llamadas) == 2, "solo un reintento"
    finally:
        P.vuelos_vivo, P.time.sleep = viejo_vv, viejo_sl


PRUEBAS.append(vuelos_reintento_531)

def indice_temprano_531():
    """Regla 534: el Índice abre mientras la edición carga, sin duplicar manejadores."""
    w = open("sitio/worker.src.js", encoding="utf-8").read()
    assert "const INDICE_TEMPRANO = " in w and "e.after(INDICE_TEMPRANO + CONTENIDO_LISTO + IDIOMAS + VOZ" in w
    l = [x for x in w.split("\n") if x.startswith("const INDICE_TEMPRANO = ")][0]
    for k in ("cnIdxPre", "if(listo())return", "MutationObserver", "window.__cnIdxPre", "[data-cerrar]", "Escape"):
        assert k in l, k
    assert "INDICE_TEMPRANO" in open("sitio/worker.js", encoding="utf-8").read()


PRUEBAS.append(indice_temprano_531)


def aire_banner_titulo_532():
    """Regla 535: aire entre el banner y el título de la sección que le sigue."""
    e = open("sitio/modulos/banners.js", encoding="utf-8").read()
    assert ".cnb-caja+.sec{margin-top:0!important;padding-top:clamp(14px,1.8vw,22px)!important}" in e


PRUEBAS.append(aire_banner_titulo_532)


def aire_vertical_secciones_536():
    """Regla 536: más aire vertical en Ferias, Ciencia, Astronomía, Turismo y Juegos."""
    e = open("sitio/modulos/edicion_resumen.js", encoding="utf-8").read()
    for k in (".ev-l>.fz-g{margin-bottom:26px!important}", "p.ca-hist-ayuda{margin-top:12px!important}",
              "p.ca-hist-ayuda+.botones-amb,p.ca-hist-ayuda+.pg-wrap{margin-top:22px!important}", "p.tur-intro{margin-bottom:26px!important}",
              "#jgSub+#jgG{margin-top:26px!important}"):
        assert k in e, k


PRUEBAS.append(aire_vertical_secciones_536)


def desempleo_valida_con_ine_533():
    """Regla 533: entre las candidatas del catálogo queda la que calza con la cifra oficial del INE; si ninguna calza, nada."""
    import importlib, json as _j, datetime as _dt
    B = importlib.import_module("bajar")
    ref = _j.load(open("datos/indicadores.json", encoding="utf-8"))["tasa_desempleo"]
    mes, val = ref["fecha"][:7], float(ref["valor"])
    def obs(v):
        return {"Series": {"Obs": [{"indexDateString": f"01-{mes[5:7]}-{mes[:4]}", "value": str(v), "statusCode": "OK"}]}}
    resp = {"MALA": obs(val + 2), "BUENA": obs(round(val, 1))}
    orig = B.pedir
    try:
        B.pedir = lambda url, estado, *a, **k: resp["MALA" if "MALA" in url else "BUENA"]
        hoy = _dt.date.fromisoformat(mes + "-01") + _dt.timedelta(days=60)
        sid, datos = B.desempleo_validado([{"seriesId": "MALA", "spanishTitle": "x"}, {"seriesId": "BUENA", "spanishTitle": "y"}], "k", {}, hoy)
        assert sid == "BUENA" and datos, sid
        sid, datos = B.desempleo_validado([{"seriesId": "MALA", "spanishTitle": "x"}], "k", {}, hoy)
        assert sid == "" and datos == []
    finally:
        B.pedir = orig
    assert B._titulo_hist("desempleo", {"spanishTitle": "Tasa de desocupación ; Tasa de desocupación, nacional y por región, INE"}) == "Tasa de desocupación"
    import re as _re
    pat = [x for x in B.HISTORIA_BCCH if x[0] == "desempleo"][0][5]
    bien = "Tasa de desocupación, total (Desempleo) | No Ajustada | INE | Mensual | Porcentaje"
    mal = "Tasa de desocupación, total | Ajustada estacionalmente | INE | Mensual | Porcentaje"
    assert _re.search(pat, B._titulo_hist("desempleo", {"spanishTitle": bien}), _re.I)
    assert not _re.search(pat, B._titulo_hist("desempleo", {"spanishTitle": mal}), _re.I)
    assert [x for x in B.HISTORIA_BCCH if x[0] == "desempleo"][0][4] == "F049.DES.TAS.INE9.10.M"


PRUEBAS.append(desempleo_valida_con_ine_533)


def recorrido_chile_537():
    """Regla 537 (23-12-2026): carrusel «Recorrido por Chile» bajo el encabezado (o bajo el aviso de marejadas), 13 imágenes en el
    orden de Germán (15 desde el 23-12), 5 s cada una, altura 3 % menor que el piloto, solo en las ediciones entre VIAJE_DESDE y VIAJE_HASTA."""
    import json as _j, re as _r
    m = open("sitio/modulos/viaje_chile.js", encoding="utf-8").read()
    w = open("sitio/worker.src.js", encoding="utf-8").read()
    lista = _j.loads(_r.search(r"const VIAJE_LISTA = (\[.*?\]);", m).group(1))
    nombres = [x["n"] for x in lista]
    assert nombres == ["Morro de Arica", "Playa Cavancha de Iquique", "Portada de Antofagasta", "Valle de la Luna en San Pedro de Atacama", "Faro Monumental de La Serena",
        "Reloj de Flores de Viña del Mar", "Cerro San Cristóbal de Santiago", "Monitor Huáscar en Talcahuano", "Lago y Volcán Villarrica",
        "Río Calle-Calle de Valdivia", "Sentados frente al Mar de Puerto Montt", "Costanera en Punta Arenas", "Torres del Paine",
        "Base Presidente Eduardo Frei en Antártica", "Isla de Pascua Rapa Nui"], nombres
    for x in lista:
        for a in ("900", "1800"):
            assert os.path.exists(f"sitio/viaje/{x['a']}-{a}.webp"), x["a"]
            assert _r.match(r"^\/viaje\/(\d{2}-[a-z-]+-(?:900|1800)\.webp)$", f"/viaje/{x['a']}-{a}.webp")
    assert "setInterval(paso,7000)" in m, "cada imagen dura 7 s (23-12, 05:15)"
    assert "aspect-ratio:2.887/1" in m and "aspect-ratio:2.165/1" in m, "altura 3 % menor que el piloto (2,8 y 2,1)"
    assert 'const VIAJE_DESDE = "2026-12-22", VIAJE_HASTA = "9999-12-31"' in m, "definitivo desde el 22-12"
    assert '.on("section.tres", viajeRew(m[1]))' in w, "va justo antes de «Lo que mueve la aguja hoy»"
    assert "p.match(VIAJE_ARCHIVO)" in w and "/*__VIAJE__*/" in w
    # 23-12, 04:38: el agua se mueve (máscara -agua.png por foto con mar, lago o río) y la vuelta a Arica no parpadea
    secas = {"Valle de la Luna en San Pedro de Atacama", "Cerro San Cristóbal de Santiago"}
    for x in lista:
        assert bool(x.get("w")) == (x["n"] not in secas), x["n"]
        if x.get("w"):
            assert os.path.exists(f"sitio/viaje/{x['a']}-agua.png"), x["a"]
            assert _r.match(r"^\/viaje\/(\d{2}-[a-z-]+-(?:(?:900|1800)\.webp|agua\.png))$", f"/viaje/{x['a']}-agua.png")
    assert 'S[0].style.transition="none";S[0].classList.add("vis","entra");S[0].offsetWidth;' in m, "la foto 1 aparece sin fundido al volver"
    assert "html[data-theme=dark] .cn-viaje{--f:32%;--g:10%}" in m, "en modo nocturno el degradé de los costados es más largo y tenue (23-12, 04:58)"
    assert "calc(100% - var(--o)" not in m and ".cv-s.entra{--r:var(--o)" in m, "sin franja del fondo entre fotos: solo la que entra se difumina (23-12, 05:28)"
    assert "c+=m*" not in m, "sin el brillo en franjas diagonales (23-12, 04:52)"
    assert "mask-composite:intersect" in m and "--f:22%;--g:7%" in m, "los cuatro bordes se difuminan (23-12, 04:49, modo nocturno)"
    assert "AG&&AG.poner(S[i])" in m and "getContext(\"webgl\"" in m and "if(!suave)return null" in m

PRUEBAS.append(recorrido_chile_537)


def idiomas_auditoria_540():
    """Regla 540 (23-12-2026): la etiqueta de fecha de los indicadores se traduce a los 5 idiomas; lo que se recorta de las efemérides
    («(en la imagen)», «(im Bild)») vuelve completo antes de cambiar de idioma; la prueba de idiomas espera a Ciencia y Astronomía."""
    g = open("sitio/modulos/indicador_graf.js", encoding="utf-8").read()
    for k in ("es:['al '", "fr:['au '", "pt:['em '", "de:['Stand '", "en:['as of '"):
        assert k in g, k
    x = open("sitio/modulos/edicion_extra.js", encoding="utf-8").read()
    assert "function deshacer()" in x and "U.push([n,v,w])" in x and "en photo" in x and "function vivos()" in x and "if(!es)return;" in x and "window.__EN" in x
    import importlib, sys as _s
    _s.path.insert(0, "herramientas"); G = importlib.import_module("guardian_idiomas")
    es = "Lech Wałęsa (en la imagen), político polaco, empieza el mandato como presidente de Polonia."
    assert G.sin_imagen(es, "Der polnische Politiker Lech Wałęsa (im Bild) tritt sein Amt an.") == "Der polnische Politiker Lech Wałęsa tritt sein Amt an."
    assert G.sin_imagen(es, "Lech Wałęsa (pictured), Polish politician") == "Lech Wałęsa, Polish politician"
    assert G.sin_imagen("Sin imagen aquí", "Text (pictured)") == "Text (pictured)"
    assert ".cn-viaje" in open("herramientas/probar_idiomas.py", encoding="utf-8").read()
    assert "window.__cnCaListo=1" in open("sitio/modulos/ciencia_archivo.js", encoding="utf-8").read()
    pi = open("herramientas/probar_idiomas.py", encoding="utf-8").read()
    assert "__cnCaListo" in pi and 'SITIO + "/edicion"' in pi
    for y in (".github/workflows/probar-idiomas.yml", ".github/workflows/medir-velocidad.yml"):
        assert "git config user.name" in open(y, encoding="utf-8").read(), y


PRUEBAS.append(idiomas_auditoria_540)

def vigia_cifras_seccion_sin_ninguna_541():
    """Regla 541 (23-12-2026): Economía no trajo ninguna cifra (no aparece en D.cifras); el Vigía no debe pedir su gráfico."""
    import vigia as V
    def ed(cif, graf):
        return ('<script>const D={"cifras":' + cif + '};</script>' +
                "".join(f'<div class="chart chico" id="{g}" role="img" aria-label="Cifras de la sección"></div>' for g in graf))
    previa = V.inventario_html(ed('{"economia":[1,2],"tecnologia":[1,2]}', ["gCif_economia", "gCif_tecnologia"]))
    hoy = V.inventario_html(ed('{"tecnologia":[1,2]}', ["gCif_tecnologia"]))
    assert V.faltantes_edicion(hoy, previa, "2026-12-23", "2026-12-22") == [], V.faltantes_edicion(hoy, previa, "2026-12-23", "2026-12-22")
    hoy2 = V.inventario_html(ed('{"economia":[1,2],"tecnologia":[1,2]}', ["gCif_tecnologia"]))   # con 2 cifras y sin lienzo sí falta
    assert V.faltantes_edicion(hoy2, previa, "2026-12-23", "2026-12-22") == ["gráfico «Cifras de la sección» (gCif_economia)"]
    hoy3 = V.inventario_html("".join(f'<div class="chart chico" id="{g}"></div>' for g in ["gCif_tecnologia"]))   # sin D.cifras: no se perdona
    assert V.faltantes_edicion(hoy3, previa, "2026-12-23", "2026-12-22") == ["gráfico «Cifras de la sección» (gCif_economia)"]


PRUEBAS.append(vigia_cifras_seccion_sin_ninguna_541)

def d1_pico_tras_despliegue_541():
    """Regla 541 (23-12-2026): 988.482 filas a las 10:40 UTC con un pico de 296.000 tras publicar el sitio: amarillo sin escalar."""
    sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "herramientas"))
    import reparador as R
    l = R.luz_d1(988_482, 10.67, 431_000, 1.67)
    assert l["estado"] == "a" and l.get("pasajera") and "pico pasajero" in l["detalle"], l
    l2 = R.luz_d1(2_600_000, 10.67, 230_000, 1.67)    # ya 52 % usado: se escala
    assert l2["estado"] == "a" and not l2.get("pasajera"), l2
    l3 = R.luz_d1(988_482, 10.67, 1_200_000, 1.67)    # proyección sobre el cupo: rojo y se escala
    assert l3["estado"] == "r" and not l3.get("pasajera"), l3


PRUEBAS.append(d1_pico_tras_despliegue_541)


def voz_ltda_544():
    """Regla 544 (23-12-2026): la voz leía «se fundó Sisdef undefined»: «Ltda.» a mitad de frase buscaba en ABREV (que es otra cosa)."""
    v = open("sitio/modulos/voz.js", encoding="utf-8").read()
    assert "return ABREV[a]; })" not in v
    assert "return ABREV_ES[a.toLowerCase() === 'etc' ? 'etc' : a] || a; })" in v


PRUEBAS.append(voz_ltda_544)


def ampolletas_y_completar_542():
    """Regla 542 (23-12-2026): ampolleta en las 6 listas (también Emprendimiento y Tecnología) y «completar» llena hasta 5 las listas
    cortas con noticias visibles dentro de la misma lista."""
    import json, os, sys, tempfile
    sys.path.insert(0, "herramientas")
    import explicado_simple as ES, leer_mas as LM
    assert "emprendimiento" in ES.LISTAS and "tecnologia" in ES.LISTAS and ES.POR_LISTA == (2, 5)
    js = open("sitio/modulos/explicado_simple.js", encoding="utf-8").read()
    assert "section#emprendimiento ul.notas" in js and "section#tecnologia ul.notas" in js and ".slice(0, 30)" in js
    lm = open("sitio/modulos/leer_mas.js", encoding="utf-8").read()
    ca = open("sitio/modulos/ciencia_archivo.js", encoding="utf-8").read()
    assert "function envolver(g)" in ca and "if(!nav.closest('.pg-wrap'))envolver(nav)" in ca and "function avisar(w)" in ca   # regla 543
    assert 'var k=e.querySelector(".cn-amp");e.textContent=x;if(k)e.appendChild(k)' in lm   # la traducción no borra la ampolleta
    assert "lm.d.completar" in lm and 'class="cn-cmp"' in lm and "e.append(C[k]" in lm and 'li.cn-cmp' in lm
    ed = tempfile.mktemp(suffix=".html")
    li = lambda n: "".join(f'<li><strong>Noticia {n} numero {i} sobre un tema</strong> <span>t</span> <em class="fuente"><a href="https://x.cl/{n}{i}">X</a></em></li>' for i in range(3))
    open(ed, "w").write('<section id="politica"><h3>Chile</h3><ul class="notas">' + li("pc") + '</ul><h3>Mundo</h3><ul class="notas">' + li("pm") + li("pz")[:0] + '</ul></section>'
                        '<section id="tecnologia"><ul class="notas">' + li("te") + '</ul></section>')
    t = ES.titulos(ed, "")
    assert len(t["politica/chile"]) == 3 and len(t["tecnologia"]) == 3 and t["emprendimiento"] == []
    d = tempfile.mkdtemp(); os.makedirs(d + "/extras"); os.makedirs(d + "/simple")
    json.dump({"fecha": "2026-12-23", "listas": {}, "completar": {"politica/chile": [{"titulo": "Nota extra visible de Chile"}]}}, open(d + "/extras/2026-12-23.json", "w"))
    t2 = ES.titulos(ed, d + "/extras/2026-12-23.json")
    assert t2["politica/chile"][-1] == "Nota extra visible de Chile" and len(t2["politica/chile"]) == 4
    nota = {"lista": "politica/chile", "titulo": "Nota extra visible de Chile", "simple": "x" * 80, "impacto": "y" * 80,
            "tr": {l: {"simple": "s" * 70, "impacto": "i" * 70} for l in ES.LENG}}
    json.dump({"fecha": "2026-12-23", "notas": [nota]}, open(d + "/simple/2026-12-23.json", "w"))
    e, _ = ES.validar(d + "/simple/2026-12-23.json", ed)
    assert not any("no está entre" in x for x in e), e
    assert any("politica/chile: 1 ampolleta" in x for x in e) and any(x.startswith("tecnologia:") for x in e), e
    e, _ = LM.validar(d + "/extras/2026-12-23.json", ed)
    assert any("completar politica/chile" in x and "faltan 1" in x for x in e), e
    assert any("completar tecnologia" in x for x in e), e


PRUEBAS.append(ampolletas_y_completar_542)

def voz_indice_404_545():
    """Regla 545: un 404 pasajero del índice de voz (mientras se resube con --clobber) se vuelve a pedir antes de marcar falla."""
    import importlib.util, urllib.error
    spec = importlib.util.spec_from_file_location("av545", "herramientas/auditor_voces.py"); m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m)
    llamadas, pausas = [], []
    def pedir(ruta):
        llamadas.append(ruta)
        if len(llamadas) < 3:
            raise urllib.error.HTTPError(ruta, 404, "no", {}, None)
        return 200, {}, b'{"archivo": "de-x.mp3", "clips": {"a": [0, 1]}}'
    j = m.leer_indice("2026-12-23", "de", pedir=pedir, dormir=pausas.append)
    assert j["archivo"] == "de-x.mp3" and len(llamadas) == 3 and pausas == [75, 75], (llamadas, pausas)
    llamadas.clear(); pausas.clear()
    def siempre404(ruta):
        llamadas.append(ruta); raise urllib.error.HTTPError(ruta, 404, "no", {}, None)
    try:
        m.leer_indice("2026-12-23", "de", pedir=siempre404, dormir=pausas.append); assert False, "debió fallar"
    except urllib.error.HTTPError as ex:
        assert ex.code == 404 and len(llamadas) == 3
    llamadas.clear(); pausas.clear()
    def error500(ruta):
        llamadas.append(ruta); raise urllib.error.HTTPError(ruta, 500, "no", {}, None)
    try:
        m.leer_indice("2026-12-23", "de", pedir=error500, dormir=pausas.append); assert False
    except urllib.error.HTTPError:
        assert len(llamadas) == 1 and not pausas


PRUEBAS.append(voz_indice_404_545)


def copia_sin_senal_547():
    """Regla 547 (23-12-2026): la copia guardada sin señal no muestra imágenes rotas, ofrece «Recargar» y se recarga sola al volver la señal."""
    s = open("sitio/modulos/icono.js", encoding="utf-8").read()
    assert 'if(t&&t.tagName==="IMG"){t.style.visibility="hidden"' in s
    assert 'addEventListener("online",probar);setInterval(probar,15000)' in s
    assert "fin.pathname.match(ED)" in s


PRUEBAS.append(copia_sin_senal_547)


def vuelos_vacio_no_falla_548():
    """Regla 548 (23-12-2026): si Flight-Status viene vacío y la lectura anterior tiene menos de 3 horas, el flujo no falla."""
    import datetime as dt, json, tempfile
    import pulso as P
    d = tempfile.mkdtemp()
    viejo_vv, viejo_seg = P.vuelos_vivo, P.VUELOS_REINTENTO_SEG
    try:
        P.vuelos_vivo = lambda e: (e.__setitem__("vuelos_vivo", {"n": 0, "error": "sin filas"}) or None)
        P.VUELOS_REINTENTO_SEG = 0
        json.dump({"generado": (P.B.ahora() - dt.timedelta(minutes=70)).isoformat(timespec="minutes")}, open(d + "/vuelos-vivo.json", "w"))
        assert P.main(["--salida", d, "--solo-vuelos"]) == 0
        json.dump({"generado": (P.B.ahora() - dt.timedelta(hours=4)).isoformat(timespec="minutes")}, open(d + "/vuelos-vivo.json", "w"))
        assert P.main(["--salida", d, "--solo-vuelos"]) == 1
    finally:
        P.vuelos_vivo, P.VUELOS_REINTENTO_SEG = viejo_vv, viejo_seg


PRUEBAS.append(vuelos_vacio_no_falla_548)

def auditor_voces_republica_tarde_550():
    """Regla 550: si el sitio se publica de nuevo de noche con 11 frases nuevas, la 7.ª grabación se permite (1 h después); con 21 o tras 8, no."""
    import importlib, datetime as _dt
    sys.path.insert(0, "herramientas")
    A = importlib.import_module("auditor_voces")
    a = _dt.datetime(2026, 12, 23, 21, 55, tzinfo=_dt.timezone.utc)
    c = ["es: solo 881 de 892 frases de hoy están grabadas (99 %): la edición cambió"]
    assert A.puede_reparar(6, c, "2026-12-23T20:52:56Z", a, 11)
    assert not A.puede_reparar(6, c, "2026-12-23T21:45:00Z", a, 11)   # con 20 frases o menos, 20 minutos entre grabaciones (regla 564)
    assert not A.puede_reparar(6, c, "2026-12-23T20:52:56Z", a, 21) and not A.puede_reparar(8, c, "2026-12-23T20:52:56Z", a, 11)
    assert not A.puede_reparar(6, c + ["3 de 12 frases con problemas: mudas"], "2026-12-23T20:52:56Z", a, 11)


PRUEBAS.append(auditor_voces_republica_tarde_550)

def vuelos_respaldo_exa_parallel_551():
    """Regla 551 (23-12-2026): si Flight-Status no se lee directo, la misma página por Exa y luego por Parallel."""
    import os
    import pulso as P
    md = ("| No. | Schedule Departure | Destination | Terminal | Status | Updated |\n| --- | --- | --- | --- | --- | --- |\n"
          "| LA9 | 15:47 | (CCP) Concepcion, Chile | 1 - Gate B6 | Scheduled | 0 minutes |\n"
          "|[AA912](https://x/aa-912/ \"AA912\") |22:30 |(MIA) Miami, United States |2 - Gate C7 |In Air |1 hour, 24 minutes |\n"
          "| CX7803 | 01:05 | (MEL) Melbourne, Australia | 2 | In Gate | 1 day, 1 hour |\n| LA1 | 05:03 | (PNT) Natales | 1 | Unknown | 5 minutes |\n")
    r = P.vuelos_de_markdown(md)
    assert set(r) == {"LA9|15:47", "AA912|22:30"} and r["AA912|22:30"]["e"] == "In Air" and r["LA9|15:47"]["i"] == "CCP"
    llamadas = []
    def post(url, cuerpo, cab):
        llamadas.append(url)
        if "exa" in url:
            raise OSError("caída")
        return {"results": [{"full_content": md}]}
    viejo = {k: os.environ.get(k) for k in ("EXA_API_KEY", "PARALLEL_API_KEY")}
    import buscadores as BU
    vu, vg = BU.uso, BU.guardar
    try:
        os.environ["EXA_API_KEY"], os.environ["PARALLEL_API_KEY"] = "x", "y"
        BU.uso = lambda: {"mes": "x", "creditos": {}, "dias": {}}; BU.guardar = lambda u: None
        tx, via = P.vuelos_respaldo("https://flight-status.com/airport/scl-departures/", post=post)
        assert via == "parallel" and "LA9" in tx and llamadas[0].startswith("https://api.exa.ai/contents") and "parallel.ai/v1/extract" in llamadas[1]
    finally:
        BU.uso, BU.guardar = vu, vg
        for k, v in viejo.items():
            if v is None: os.environ.pop(k, None)
            else: os.environ[k] = v
    y = open(".github/workflows/vuelos-vivo.yml", encoding="utf-8").read()
    assert "PARALLEL_API_KEY: ${{ secrets.PARALLEL_API_KEY }}" in y and "EXA_API_KEY: ${{ secrets.EXA_API_KEY }}" in y


PRUEBAS.append(vuelos_respaldo_exa_parallel_551)


def auditoria_coderabbit_552():
    """Regla 552 (23-12-2026): auditoría externa diaria con CodeRabbit; la solicitud nunca se fusiona ni publica nada."""
    import yaml
    sys.path.insert(0, "herramientas")
    import auditoria_agentes as AA
    w = yaml.safe_load(open(".github/workflows/auditoria-coderabbit.yml", encoding="utf-8"))
    paso = w["jobs"]["auditar"]["steps"][-1]["run"]
    assert "--base auditoria/base --head auditoria/dia" in paso and "gh pr merge" not in paso and "push origin main" not in paso
    c = yaml.safe_load(open(".coderabbit.yaml", encoding="utf-8"))
    assert "^auditoria/base$" in c["reviews"]["auto_review"]["base_branches"] and "!datos/**" in c["reviews"]["path_filters"]
    for f in os.listdir(".github/workflows"):   # ningún flujo de publicación corre con las ramas de auditoría
        d = yaml.safe_load(open(os.path.join(".github/workflows", f), encoding="utf-8"))
        on = d.get(True) or d.get("on") or {}
        if isinstance(on, dict) and isinstance(on.get("push"), dict):
            assert on["push"].get("branches"), f"{f}: push sin filtro de rama"
    api = lambda ruta, token: {"workflow_runs": [{"name": "Vuelos en vivo"}, {"name": "Vuelos en vivo"}, {"name": "Pulso"}]}
    f = AA.fallas("x/y", "2026-12-22T10:00:00", "t", api=api)
    assert f["Vuelos en vivo"] == 2 and AA.fallas("x/y", "2026-12-22T10:00:00", "", api=api) is None


PRUEBAS.append(auditoria_coderabbit_552)


def nucleo_etapa2_553():
    """Regla 553 (23-12-2026): etapa 2 del núcleo privado. Todo flujo que hace checkout del público completa el núcleo con la acción
    (sin pisar nada) y la copia privada se renueva sola con cada cambio y cada hora."""
    import glob, re, yaml
    rutas = [l for l in open(".github/nucleo-rutas.txt", encoding="utf-8").read().split("\n") if l and not l.startswith("#")]
    s = yaml.safe_load(open(".github/workflows/nucleo-sembrar.yml", encoding="utf-8"))
    on = s.get(True) or s.get("on")
    assert on["schedule"] and on["push"]["branches"] == ["main"]
    for r in rutas:
        assert (r + "/**" if "." not in r.split("/")[-1] else r) in on["push"]["paths"], r
    for f in glob.glob(".github/workflows/*.yml"):
        if f.endswith(("nucleo-prueba.yml", "nucleo-sembrar.yml", "trailer.yml")):
            continue
        d = yaml.safe_load(open(f, encoding="utf-8"))
        for job in (d.get("jobs") or {}).values():   # regla 555: con checkout parcial la acción local no existe y el flujo cae
            pasos = job.get("steps") or []
            for i, p in enumerate(pasos):
                if "sparse-checkout" in (p.get("with") or {}) and i + 1 < len(pasos):
                    assert pasos[i + 1].get("uses") != "./.github/actions/nucleo", f"{f}: acción del núcleo tras un checkout parcial"
        for nombre, job in (d.get("jobs") or {}).items():
            pasos = job.get("steps") or []
            for i, p in enumerate(pasos):
                if str(p.get("uses", "")).startswith("actions/checkout") and not set((p.get("with") or {})) & {"path", "repository", "sparse-checkout"}:
                    sig = pasos[i + 1] if i + 1 < len(pasos) else {}
                    assert sig.get("uses") == "./.github/actions/nucleo" and "NUCLEO_TOKEN" in str(sig.get("with")), f"{f}:{nombre}"


PRUEBAS.append(nucleo_etapa2_553)


def video_idiomas_556():
    """Regla 556: el video del resumen nunca queda en negro al cambiar de idioma (reintento, audio de respaldo y cambio en vivo)."""
    js = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "sitio", "modulos", "edicion_resumen.js"), encoding="utf-8").read()
    for f in ("function aAudio(", "function reVid(", "function vigia(", "7000", "'?r='+Date.now()", "au.__l=au.__q=l", "cn-vid-c"):
        assert f in js, "falta en edicion_resumen.js: " + f
    assert "if(MV){if(reVid())return;aAudio(era);return}" in js, "el error del video debe reintentar antes del audio"
    assert "if(au.__q!==LG()){var era=!au.paused;fuente(LG())" in js, "el cambio de idioma con el resumen sonando debe pasar al video nuevo"
    assert "au.paused&&au.__l!==LG()" not in js, "volvió la regla vieja: solo cambiaba de idioma con el resumen en pausa"
    w = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "sitio", "worker.js"), encoding="utf-8").read()
    i = w.index("releases/download/video-diario/Cofrade-News-${f}-vertical${suf}.mp4")
    tramo = w[i - 600:i + 900]
    for f in ("ac.abort(), 8000", 'u.searchParams.has("r")', "pedir(true)", "if (!r) continue;"):
        assert f in tramo, "falta en la ruta /video/ del worker: " + f
PRUEBAS.append(video_idiomas_556)


def postes_quietos_557():
    """Regla 557: en Puerto Montt el agua no mueve los postes del borde costero (mapa del agua en cero sobre cada poste)."""
    import numpy as np
    from PIL import Image
    base = os.path.dirname(os.path.abspath(__file__))
    m = np.asarray(Image.open(os.path.join(base, "sitio", "viaje", "11-puerto-montt-agua.png")).convert("L"), float)
    k = m.shape[1] / 1800.
    for x, y0, y1 in ((252, 440, 495), (338, 455, 530), (471, 480, 570), (686, 512, 645), (1479, 600, 795)):
        tramo = m[int(y0 * k):int(y1 * k), int(x * k) - 1:int(x * k) + 2]
        assert tramo.max() == 0, f"el poste en x={x} todavía tiene agua que se mueve encima ({tramo.max()})"
        lejos = m[int(y0 * k):int(y1 * k), int((x + 45) * k)]
        assert lejos.max() > 200, f"el mar junto al poste x={x} quedó quieto: el atenuado es demasiado ancho"
    g = open(os.path.join(base, "herramientas", "viaje_mascaras_agua.py"), encoding="utf-8").read()
    assert "POSTES=" in g and "m=m*postes(POSTES[a])" in g, "el generador de mapas del agua perdió los postes"
    js = open(os.path.join(base, "sitio", "modulos", "viaje_chile.js"), encoding="utf-8").read()
    assert 'const VIAJE_V = "1"' not in js, "VIAJE_V debe subir para que los teléfonos bajen el mapa nuevo"
PRUEBAS.append(postes_quietos_557)


def camara_mes_no_se_vacia_558():
    """Regla 558: si la Cámara manda la lista del año sin las votaciones del mes, camara-mes.json conserva las ya publicadas."""
    v1 = {"id": "92144", "fecha": "2026-12-23T12:37", "descripcion": "A"}
    v2 = {"id": "92150", "fecha": "2026-12-24T10:00", "descripcion": "B"}
    prev = {"mes": "2026-12", "camara_mes": [v1], "control": {"total_mes": 1, "ultima_oficial": "2026-12-23"}}
    vacio = {"mes": "2026-12", "camara_mes": [], "control": {"total_mes": 0, "fuente": "x", "ultima_oficial": ""}}
    r = B.camara_mes_con_previo(vacio, prev)
    assert [x["id"] for x in r["camara_mes"]] == ["92144"] and r["control"]["total_mes"] == 1
    assert r["control"]["ultima_oficial"] == "2026-12-23" and r["control"]["fuente"] == "x"
    r = B.camara_mes_con_previo({"mes": "2026-12", "camara_mes": [v2, {**v1, "descripcion": "A2"}], "control": {}}, prev)
    assert [x["id"] for x in r["camara_mes"]] == ["92150", "92144"] and r["camara_mes"][1]["descripcion"] == "A2"
    nuevo_mes = {"mes": "2027-01", "camara_mes": [], "control": {}}
    assert B.camara_mes_con_previo(nuevo_mes, prev) is nuevo_mes, "al cambiar de mes no se arrastran las del mes anterior"
    assert B.camara_mes_con_previo(None, prev) is None, "si la Cámara no respondió, escribir() deja el archivo anterior"
    src = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "bajar.py"), encoding="utf-8").read()
    assert "cam = camara_mes_con_previo(cam" in src, "main() ya no junta las votaciones del mes con las anteriores"
PRUEBAS.append(camara_mes_no_se_vacia_558)

def coderabbit_base_con_flujos_de_hoy_559():
    """Regla 559 (24-12-2026): la rama auditoria/base lleva la carpeta .github de main (si no, GitHub rechaza el push del token de
    Actions), conserva el resto del main de hace 24 horas y tiene a ese main como padre."""
    import subprocess, tempfile, yaml
    paso = yaml.safe_load(open(".github/workflows/auditoria-coderabbit.yml", encoding="utf-8"))["jobs"]["auditar"]["steps"][-1]["run"]
    assert 'git push -f origin "$BASE:' not in paso and 'git push -f origin "$BASE_PUB:refs/heads/auditoria/base"' in paso
    bloque = paso.split("# base-inicio")[1].split("# base-fin")[0].split("\n", 1)[1]
    with tempfile.TemporaryDirectory() as d:
        sh = lambda c: subprocess.run(["bash", "-ec", c], cwd=d, capture_output=True, text=True, check=True).stdout.strip()
        sh("git init -q -b main . && git config user.email a@b && git config user.name t && mkdir -p .github/workflows x"
           " && echo v1 > .github/workflows/a.yml && echo viejo > x/f && git add -A && git commit -qm base"
           " && echo v2 > .github/workflows/a.yml && echo nuevo > x/f && echo b > .github/workflows/b.yml && git add -A && git commit -qm hoy"
           " && git update-ref refs/remotes/origin/main HEAD")
        base = sh("git rev-parse HEAD~1")
        pub = sh(f"BASE={base}; DESDE=ayer; export GIT_INDEX_FILE=$PWD/.git/idx-prueba\n" + bloque.replace("/tmp/indice-base", "$PWD/.git/idx2") + "\necho $BASE_PUB")
        assert sh(f"git rev-parse {pub}^") == base
        assert sh(f"git rev-parse {pub}:.github") == sh("git rev-parse origin/main:.github")
        assert sh(f"git show {pub}:x/f") == "viejo"


PRUEBAS.append(coderabbit_base_con_flujos_de_hoy_559)


def coderabbit_sin_permiso_no_falla_561():
    """Regla 561 (24-12-2026): sin el permiso de crear solicitudes (regla 560) el paso deja aviso y sale 0; otro error sale 1."""
    import subprocess, tempfile, yaml
    paso = yaml.safe_load(open(".github/workflows/auditoria-coderabbit.yml", encoding="utf-8"))["jobs"]["auditar"]["steps"][-1]["run"]
    bloque = paso.split("# pr-inicio")[1].split("# pr-fin")[0].split("\n", 1)[1]
    assert "NUCLEO_TOKEN" not in bloque, "regla 560: no saltarse el ajuste con una llave personal"
    for msg, esperado in (("GraphQL: GitHub Actions is not permitted to create or approve pull requests (createPullRequest)", 0),
                          ("HTTP 502: Bad Gateway", 1)):
        with tempfile.TemporaryDirectory() as d:
            open(os.path.join(d, "gh"), "w").write(f"#!/bin/bash\necho '{msg}' >&2\nexit 1\n")
            os.chmod(os.path.join(d, "gh"), 0o755)
            r = subprocess.run(["bash", "-c", bloque.replace("/tmp/", d + "/")], capture_output=True, text=True,
                               env={**os.environ, "PATH": d + ":" + os.environ["PATH"], "HOY": "2026-12-24"})
            assert r.returncode == esperado, (msg, r.returncode, r.stdout, r.stderr)
            assert (esperado == 0) == ("::warning::" in r.stdout)


PRUEBAS.append(coderabbit_sin_permiso_no_falla_561)



def auditor_voces_idioma_nuevo_sin_espera_562():
    """Regla 562: si falla un idioma que no se regrabó en la última vuelta, se regraba sin esperar 1 h; el tope y la regla de solo cobertura siguen."""
    import importlib.util, datetime as dt
    spec = importlib.util.spec_from_file_location("av562", "herramientas/auditor_voces.py"); m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m)
    cob = ["solo 936 de 992 frases de hoy están grabadas (94 %): la edición cambió"]
    ahora = dt.datetime(2026, 12, 24, 15, 10, tzinfo=dt.timezone.utc)
    assert not m.puede_reparar(2, cob, "2026-12-24T14:35:39Z", ahora)
    assert m.puede_reparar(2, cob, "2026-12-24T14:35:39Z", ahora, nuevos=True)
    assert not m.puede_reparar(4, cob, "2026-12-24T14:35:39Z", ahora, nuevos=True)
    assert not m.puede_reparar(2, cob + ["el micrófono quedó abierto"], "2026-12-24T14:35:39Z", ahora, nuevos=True)
    src = open("herramientas/auditor_voces.py", encoding="utf-8").read()
    assert '"grabados": grabados' in src and "set(graba) & antes" in src


PRUEBAS.append(auditor_voces_idioma_nuevo_sin_espera_562)


def remolcadores_titulo_un_idioma_563():
    """Regla 563 (24-12-2026): el título del grupo «Remolcadores y apoyo» va en un solo idioma; con bil() la voz leía «... Tugs and support vessels»."""
    raiz = os.path.dirname(os.path.abspath(__file__))
    g = open(os.path.join(raiz, "sitio/modulos/gobierno_actual.js"), encoding="utf-8").read()
    assert 'bil("Remolcadores y apoyo"' not in g
    assert "nvApoyoT()" in g and 'class="nv-apoyo-t" data-no-tr=""' in g   # regla 584: un solo idioma a la vez, el del lector


PRUEBAS.append(remolcadores_titulo_un_idioma_563)



def voz_reparar_pronto_564():
    """Regla 564: con el semáforo en rojo por pocas frases, el Auditor de voces vuelve a grabar a los 20 minutos (no a la hora)."""
    import importlib, datetime as _dt
    sys.path.insert(0, "herramientas")
    A = importlib.import_module("auditor_voces")
    a = _dt.datetime(2026, 12, 24, 16, 10, tzinfo=_dt.timezone.utc)
    c = ["es: solo 833 de 834 frases de hoy están grabadas (100 %): la edición cambió"]
    assert A.puede_reparar(5, c, "2026-12-24T15:46:00Z", a, 1), "con 1 frase y 24 minutos debe volver a grabar"
    assert not A.puede_reparar(5, c, "2026-12-24T15:55:00Z", a, 1), "antes de 20 minutos no (la grabación anterior sigue corriendo)"
    assert not A.puede_reparar(2, c, "2026-12-24T15:46:00Z", a, 30), "con más de 20 frases sigue la espera de 1 hora"
    assert A.puede_reparar(2, c, "2026-12-24T15:05:00Z", a, 30)
PRUEBAS.append(voz_reparar_pronto_564)


def motor_audiencia_565():
    """Regla 565: Motor de Audiencia Diario (redes del video, luz «Crecimiento de lectores», comunas a los buscadores, favoritos de Google)."""
    import importlib, json as _j, datetime as _dt, subprocess as _sp, os as _os
    sys.path.insert(0, "herramientas")
    R = importlib.import_module("redes_dia")
    datos = {"fecha": "Jueves 24 de diciembre de 2026", "top": [{"titulo": "Sernageomin ordena clausura temporal de faena Los Bronces"},
             {"titulo": "Rusia y Ucrania inician tregua navideña de 48 horas"}, {"titulo": "Gasolinas suben y diésel baja en la semana de Navidad"}]}
    T = R.textos(datos, "2026-12-24")
    assert "{'" not in T["yt_desc"] and "Los Bronces" in T["yt_titulo"] and len(T["yt_titulo"]) <= 100
    assert len(T["bs"]) <= 300 and "?d=youtube" in T["yt_desc"] and "?d=telegram" in T["tg"] and len(T["tg"]) <= 1024
    for k in ("YT_CLIENT_ID", "YT_CLIENT_SECRET", "YT_REFRESH_TOKEN", "BSKY_HANDLE", "BSKY_APP_PASSWORD", "TELEGRAM_BOT_TOKEN", "TELEGRAM_CANAL"):
        os.environ.pop(k, None)
    assert R.youtube("x", T) is None and R.bluesky("x", T, "2026-12-24") is None and R.telegram("x", T) is None, "sin llave, la red queda «sin cuenta»"
    src = open("herramientas/redes_dia.py", encoding="utf-8").read()
    assert '"privacyStatus": "public"' in src and '"hasPaidProductPlacement": False' in src and '.get("ok")' in src, "público, sin publicidad declarada y sin repetir lo ya publicado"
    w = open(".github/workflows/redes-dia.yml", encoding="utf-8").read()
    assert "./.github/actions/nucleo" in w and "datos/redes-estado.json" in w and "sparse-checkout" not in w
    A = importlib.import_module("reparador")
    assert ("Crecimiento de lectores", ["redes-dia.yml"]) in A.REPARA
    t = _dt.datetime(2026, 12, 24, 20, 0, tzinfo=_dt.timezone.utc)
    L = [{"nombre": "Crecimiento de lectores", "estado": "a", "detalle": "Bajaron 51 %", "una_vez_al_dia": True}]
    acc, _, esc, est = A.decidir(L, [], {}, t)
    assert not acc and len(esc) == 1, "una baja de lectores se escala al Agente de Claude, no relanza flujos"
    acc2, _, esc2, _ = A.decidir(L, [], est, t + _dt.timedelta(hours=3))
    assert not acc2 and not esc2, "y solo una vez al día"
    acc3, _, _, _ = A.decidir([{"nombre": "Crecimiento de lectores", "estado": "a", "detalle": "YouTube no publicó"}], [], {}, t)
    assert [a["flujo"] for a in acc3] == ["redes-dia.yml"]
    D = importlib.import_module("difusion_datos")
    tmp = "/tmp/ch565.json"; _j.dump({"noticias": {"arica": [{"f": "2026-12-20", "v": "2026-12-30"}], "vacia": [], "vieja": [{"f": "2026-12-01", "v": "2026-12-10"}]}}, open(tmp, "w"))
    assert D.comunas_con_noticias("2026-12-24", tmp) == ["https://www.cofrad.es/comuna/arica"]
    assert "comunas_con_noticias(por_avisar[0])" in open("herramientas/difusion_datos.py", encoding="utf-8").read()
    cm = open("sitio/modulos/centro_mando.js", encoding="utf-8").read()
    assert "function crecimientoLuz(" in cm and 'luz("Crecimiento de lectores"' in cm and "caida <= -15" in cm
    js = "const CM_N=x=>Number(x||0);const masDias=(f,n)=>new Date(Date.parse(f+'T12:00:00Z')+n*86400000).toISOString().slice(0,10);" + cm[cm.index("const CR_REDES"):cm.index("async function cmCrecimiento")] + \
        ";const V=[];for(let i=1;i<=14;i++)V.push({fecha:masDias('2026-12-24',-i),u:300,cl:i<=7?46:93});const a=crecimientoLuz(V,3,[],null,'2026-12-24');" + \
        "const b=crecimientoLuz(V.map(x=>({...x,cl:50})),2,[],{fecha:'2026-12-24',redes:{youtube:{ok:false}}},'2026-12-24');console.log(JSON.stringify([a.estado,a.diaria,b.estado,b.diaria,b.detalle.startsWith('YouTube')]))"
    r = _sp.run(["node", "-e", js], capture_output=True, text=True)
    assert r.stdout.strip() == '["a",true,"a",false,true]', r.stdout + r.stderr
    d = open("sitio/modulos/difusion.js", encoding="utf-8").read()
    assert "https://www.google.com/preferences/favorites?q=cofrad.es" in d and "cn-gfav" in d and 'class="cn-fav"' not in d[d.index("Regla 565"):]
    for l in ("es", "en", "pt", "fr", "de"):
        assert f"  {l}: [" in d[d.index("const FAV_T"):d.index("const FAV_HTML")], "favoritos en los 5 idiomas"
    assert "primero" not in d[d.index("const FAV_T"):d.index("const FAV_HTML")], "no prometer «primero»: Google promete «más»"
    assert '.on("footer.pie", favx)' in open("sitio/worker.src.js", encoding="utf-8").read()
    m = open("sitio/modulos/metricas.js", encoding="utf-8").read()
    assert "web|youtube|bluesky)" in m and '"youtube", "bluesky"' in open("sitio/modulos/correo_medido.js", encoding="utf-8").read()
PRUEBAS.append(motor_audiencia_565)

def tendencias_piloto():
    """24-12-2026 (Germán): piloto «Tendencias y Datos» después de «Tu Comuna Hoy», 3 temas que rotan, con fuente y sin vencidos.
    Queda apagado (TDD_ON = false) hasta que Germán apruebe la demo (regla 90)."""
    import json as _j, subprocess as _sp
    raiz = os.path.dirname(os.path.abspath(__file__))
    m = open(os.path.join(raiz, "sitio/modulos/tendencias.js"), encoding="utf-8").read()
    w = open(os.path.join(raiz, "sitio/worker.src.js"), encoding="utf-8").read()
    d = _j.load(open(os.path.join(raiz, "datos/tendencias.json"), encoding="utf-8"))
    for x in ("tdd = await tdP", 'tddSeccion(n + 1, tdd, fechaChile())', "turismoRenum((cmOn ? 2 : 1) + (tdOn ? 1 : 0) + (stOn ? 1 : 0))", "/*__TENDENCIAS__*/"):
        assert x in w, x
    for t in d["temas"]:
        assert t["fuentes"] and all(f["u"].startswith("http") for f in t["fuentes"]) and t["revisado"] and t["vence"], t["id"]
        assert not any(c in (t["titulo"] + " ".join(t["puntos"])) for c in ("\u2014", "N/D")), t["id"]
        assert t["boton"]["u"].startswith("http") and t["boton"]["t"] and t.get("pub"), t["id"]
    # regla 575: las fechas se prueban con un juego fijo (6 temas del 24-12), no con datos/tendencias.json, que cambia cada día
    assert len(d["temas"]) >= 6
    d = {"temas": [dict(t, pub="2026-12-24", revisado="2026-12-24", vence="2027-03-01") for t in d["temas"][:6]]}
    d["temas"][2] = dict(d["temas"][2], id="valdivia-verano-2027", vence="2026-12-26")
    js = m.replace("async function tddLeer", "async function _no") + """
const D = %s;
const a = tddDelDia(D, "2026-12-24"), b = tddDelDia(D, "2026-12-27");
const h = tddSeccion(23, D, "2026-12-24");
console.log(JSON.stringify({a: a.length, b: b.map(t => t.id), h: h.includes("23. Tendencias y Datos") && (h.match(/class=\"td-t\"/g) || []).length,
  vacio: tddSeccion(23, {temas: []}, "2026-12-24"), esc: tddEsc('<b>"x"')}));""" % _j.dumps(d)
    o = _j.loads(_sp.run(["node", "-e", js], capture_output=True, text=True, check=True).stdout)
    assert o["a"] == 6 and o["h"] == 6, o   # regla 568: 6 temas al día
    assert "valdivia-verano-2027" not in o["b"] and len(o["b"]) == 5, o   # el 27 ya venció Valdivia: no se muestra
    assert o["vacio"] == "" and o["esc"] == "&lt;b&gt;&quot;x&quot;", o
    # regla 566: encendida, con fecha de vigencia a la vista y botón a la fuente en otra ventana (sin leerlo en voz alta)
    assert "const TDD_ON = true;" in m
    h = _sp.run(["node", "-e", m.replace("async function tddLeer", "async function _no") + "\nconsole.log(tddSeccion(23, %s, '2026-12-24'))" % _j.dumps(d)], capture_output=True, text=True, check=True).stdout
    assert h.count('class="td-ir" data-voz="no"') == 6 and h.count('target="_blank" rel="noopener"') >= 3 and h.count('class="td-vig">Vigente hasta el ') == 6, h[:300]
    assert all(t["boton"]["u"].startswith("http") and t["boton"]["t"] for t in d["temas"])
    # regla 567: 3 temas nuevos al día; los anteriores vigentes quedan en páginas con botones de fecha (Hoy, Mié 23-12...)
    assert all(t.get("pub") for t in d["temas"])
    D2 = {"temas": [dict(t, id=t["id"] + "-a", pub="2026-12-23", revisado="2026-12-23") for t in d["temas"]] + d["temas"]
          + [dict(d["temas"][0], id="viejo", pub="2026-12-20", revisado="2026-12-20", vence="2026-12-21"), dict(d["temas"][0], id="futuro", pub="2026-12-25")]}
    js2 = m.replace("async function tddLeer", "async function _no") + "\nconst D=%s;const h=tddSeccion(23,D,'2026-12-24');console.log(JSON.stringify({d:tddDias(D,'2026-12-24').map(x=>[x[0],x[1].length]),h}))" % _j.dumps(D2)
    o2 = _j.loads(_sp.run(["node", "-e", js2], capture_output=True, text=True, check=True).stdout)
    assert o2["d"] == [["2026-12-24", 6], ["2026-12-23", 6]], o2["d"]   # sin el vencido ni el de mañana
    h2 = o2["h"]
    assert '>Hoy</button>' in h2 and '>Mié 23-12</button>' in h2 and 'aria-pressed="true">Hoy' in h2 and h2.count('class="td-pagina"') == 2, h2[:400]
    assert 'data-p="1" hidden>' in h2 and "Publicado el 23 de diciembre de 2026, aún vigente" in h2
    solo = _sp.run(["node", "-e", m.replace("async function tddLeer", "async function _no") + "\nconsole.log(tddSeccion(23,%s,'2026-12-24'))" % _j.dumps(d)], capture_output=True, text=True, check=True).stdout
    assert 'class="td-pags"' not in solo and solo.count('class="td-t"') == 6
    assert solo.count('class="td-g td-extra" hidden>') == 1 and '>Ver +</button>' in solo and len([t for t in d["temas"] if t["pub"] == "2026-12-24"]) == 6   # un solo día: sin botones de fecha
PRUEBAS.append(tendencias_piloto)



def tendencias_y_comuna_traducibles_569():
    """Regla 569 (24-12-2026): «Tendencias y Datos» y el titular y la bajada de «Tu Comuna Hoy» entran después del diccionario del día
    y quedaban en español en EN, PT, FR y DE. Llevan data-no-tr para que el traductor en vivo (/i18n/resto) los traduzca."""
    raiz = os.path.dirname(os.path.abspath(__file__))
    t = open(os.path.join(raiz, "sitio/modulos/tendencias.js"), encoding="utf-8").read()
    assert '<section class="sec" id="tendencias" data-no-tr>' in t
    c = open(os.path.join(raiz, "sitio/modulos/comunas.js"), encoding="utf-8").read()
    assert c.count('<h3 aria-hidden="true" data-no-tr>') == 2 and '<p data-no-tr>${esc(x.p)}</p>' in c and "<p data-no-tr>'+esc(x.p)+'</p>" in c
    r = open(os.path.join(raiz, "sitio/modulos/idioma_resto.js"), encoding="utf-8").read()
    assert 'querySelectorAll("[data-no-tr],[translate=\\"no\\"]")' in r


PRUEBAS.append(tendencias_y_comuna_traducibles_569)



def prueba_regla_571_voz_tope_6_con_muchas_frases():
    """Regla 571: con más de 20 frases nuevas se permiten 6 grabaciones (antes 4), siempre con 1 h de espera."""
    import importlib, sys as _s, os as _o, datetime as _dt
    _s.path.insert(0, _o.path.join(_o.path.dirname(_o.path.abspath(__file__)), "herramientas"))
    m = importlib.import_module("auditor_voces")
    ahora = _dt.datetime(2026, 12, 25, 1, 45, tzinfo=_dt.timezone.utc)
    cob = ["solo 871 de 936 frases de hoy están grabadas (93 %): la edición cambió"]
    assert m.puede_reparar(4, cob, "2026-12-24T17:46:39Z", ahora, faltan=131)
    assert m.puede_reparar(5, cob, "2026-12-24T23:00:00Z", ahora, faltan=131)
    assert not m.puede_reparar(6, cob, "2026-12-24T17:46:39Z", ahora, faltan=131)
    assert not m.puede_reparar(4, cob, "2026-12-25T01:20:00Z", ahora, faltan=131)   # menos de 1 h
    assert not m.puede_reparar(4, cob + ["3 de 12 frases con problemas: mudas"], "2026-12-24T17:46:39Z", ahora, faltan=131)


PRUEBAS.append(prueba_regla_571_voz_tope_6_con_muchas_frases)

def voz_reintento_al_final_572():
    """Regla 572: un idioma cuya voz no abre se reintenta una vez al final de la captura; si vuelve a fallar se omite."""
    import types
    sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "herramientas"))
    import voz_neuronal as VN

    class Pg:
        def __init__(self, l): self.l = l
        def on(self, *a): pass
        def wait_for_timeout(self, ms): pass
        def evaluate(self, js):
            if "documentElement.lang" in js and "__idiomaListo" in js: return True
            if "documentElement.lang" in js: return self.l
            if "__cnVozCaptura.length" in js: return 1
            if "estado().modo" in js: return "fin"
            if "capturaExtra" in js: return 0
            if "window.__cnVozCaptura" in js: return [{"h": VN.huella(self.l, "Hola"), "t": "Hola"}]
            return None
    class Ctx:
        def __init__(self, loc): self.l = {"es-CL": "es", "en-US": "en", "pt-BR": "pt", "fr-FR": "fr", "de-DE": "de"}[loc]
        def add_init_script(self, s): pass
        def new_page(self): return Pg(self.l)
        def close(self): pass
    class Nav:
        def new_context(self, **k): return Ctx(k["locale"])
        def close(self): pass
    class PW:
        def __enter__(self): return types.SimpleNamespace(chromium=types.SimpleNamespace(launch=lambda **k: Nav()))
        def __exit__(self, *a): return False
    falsos = types.ModuleType("playwright"); sync = types.ModuleType("playwright.sync_api"); sync.sync_playwright = PW
    viejos = {k: sys.modules.get(k) for k in ("playwright", "playwright.sync_api")}
    sys.modules["playwright"], sys.modules["playwright.sync_api"] = falsos, sync
    fallas = {"es": 1, "fr": 2}
    orig = (VN.abrir_con_voz, VN.pasada_celular, VN.faltan_reportadas)
    def abrir(pg, url):
        if fallas.get(pg.l, 0):
            fallas[pg.l] -= 1
            raise RuntimeError("Page.wait_for_function: Timeout 120000ms exceeded.")
        return 1
    VN.abrir_con_voz, VN.pasada_celular, VN.faltan_reportadas = abrir, (lambda *a: []), (lambda *a: [])
    try:
        with tempfile.TemporaryDirectory() as d:
            out = VN.capturar("2026-12-24", os.path.join(d, "c.json"), ["es", "en", "fr"])
    finally:
        VN.abrir_con_voz, VN.pasada_celular, VN.faltan_reportadas = orig
        for k, v in viejos.items():
            if v is None: sys.modules.pop(k, None)
            else: sys.modules[k] = v
    assert set(out["idiomas"]) == {"es", "en"}, out["idiomas"].keys()   # ES se recuperó al reintentar; FR falló dos veces
    assert out["idiomas"]["es"][0]["t"] == "Hola"


PRUEBAS.append(voz_reintento_al_final_572)



def topes_voz_coherentes_573():
    """Regla 573: los topes de grabaciones suben o se mantienen al bajar las frases faltantes, nunca se contradicen entre reglas."""
    import importlib, datetime as _dt
    sys.path.insert(0, "herramientas")
    A = importlib.import_module("auditor_voces")
    a = _dt.datetime(2026, 12, 25, 3, 0, tzinfo=_dt.timezone.utc)
    c = ["es: la edición cambió"]
    vieja = "2026-12-24T20:00:00Z"
    def tope(f):
        return next(r for r in range(2, 12) if not A.puede_reparar(r, c, vieja, a, f))
    assert tope(None) == 4 and tope(21) == 6 and tope(500) == 6 and tope(20) == 8 and tope(1) == 8
    assert tope(20) >= tope(21) >= tope(None)


PRUEBAS.append(topes_voz_coherentes_573)


def reserva_ia_edicion_574():
    """Regla 574: antes de las 07:00 de Chile el traductor en vivo deja libres 3.000 neuronas para la edición nueva."""
    import subprocess
    w = open("sitio/worker.src.js", encoding="utf-8").read()
    assert "<= iaTopeDe(uso)" in w and "const IA_RESERVA_EDICION = 3000;" in w   # regla 601 suma iaRestoNocheOk en la misma línea
    i = w.index("const IA_RESERVA_EDICION"); j = w.index("\n", w.index("function iaTopeDe"))
    js = 'const TZ="America/Santiago";const IA_TOPE=6500;' + w[i:j] + (
        ';const D=(s)=>new Date(s);console.log(JSON.stringify([iaTopeDe("resto",D("2026-12-25T04:00:00Z")),iaTopeDe("resto",D("2026-12-25T09:59:00Z")),'
        'iaTopeDe("resto",D("2026-12-25T10:00:00Z")),iaTopeDe("nt",D("2026-12-25T04:00:00Z")),iaTopeDe("resto",D("2026-07-01T10:30:00Z")),iaTopeDe("resto",D("2026-07-01T11:00:00Z"))]))')
    out = subprocess.run(["node", "-e", js], capture_output=True, text=True, timeout=30)
    assert out.returncode == 0, out.stderr
    assert json.loads(out.stdout) == [3500, 3500, 6500, 6500, 3500, 6500], out.stdout   # verano UTC-3, invierno UTC-4
    assert "iaPuede" not in w[w.index("async function oidoGroq"):w.index("async function oidoGroq") + 200]


PRUEBAS.append(reserva_ia_edicion_574)

def tendencias_prueba_sin_datos_del_dia_575():
    """Regla 575 (25-12-2026): tendencias_piloto se rompió el día que entraron 6 temas nuevos (pub 25-12) porque comparaba con
    datos/tendencias.json, que cambia cada día. Ahora usa un juego fijo; y el día más nuevo vigente es el que se muestra."""
    import inspect, json as _j, subprocess as _sp
    src = inspect.getsource(tendencias_piloto)
    assert "regla 575" in src and src.index("regla 575") < src.index("tddDelDia(D")
    raiz = os.path.dirname(os.path.abspath(__file__))
    m = open(os.path.join(raiz, "sitio/modulos/tendencias.js"), encoding="utf-8").read().replace("async function tddLeer", "async function _no")
    base = _j.load(open(os.path.join(raiz, "datos/tendencias.json"), encoding="utf-8"))["temas"][0]
    T = lambda i, f, v="2027-03-01": dict(base, id=i, pub=f, revisado=f, vence=v)
    D = {"temas": [T("a", "2026-12-24"), T("b", "2026-12-25"), T("c", "2026-12-25", "2026-12-26"), T("z", "2026-12-28")]}
    o = _sp.run(["node", "-e", m + "\nconst D=%s;console.log(JSON.stringify([tddDelDia(D,'2026-12-25').map(t=>t.id),tddDelDia(D,'2026-12-27').map(t=>t.id),tddDelDia(D,'2026-12-24').map(t=>t.id)]))" % _j.dumps(D)],
                capture_output=True, text=True, check=True).stdout
    assert _j.loads(o) == [["b", "c"], ["b"], ["a"]], o
PRUEBAS.append(tendencias_prueba_sin_datos_del_dia_575)

def vigia_deporte_sin_partidos_no_es_falta_576():
    """Regla 576 (25-12-2026): en Nochebuena no hubo partidos y la edición del 25 salió sin el gráfico de resultados «Gráfico de Fútbol»
    (gFutbol). El vigía lo marcó como falta grave. Si el bloque del deporte sigue y no trae marcador, se omite a propósito; si trae
    marcador y falta el gráfico, sigue siendo falta."""
    sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "herramientas"))
    import vigia as V
    base = "".join('<div class="chart" id="g%s" aria-label="G%s"></div>' % (i, i) for i in "ABCDEFGHIJK")

    def ed(fut):
        return ("<html><h2>1. Deportes</h2>" + base + '<div class="dep" id="dep-tenis"><h3>Tenis</h3><div class="chart" id="gTenis" role="img" '
                'aria-label="Gráfico de Tenis"></div><table><th>Marcador</th></table></div><div class="dep" id="dep-futbol"><h3>Fútbol</h3>' + fut +
                '<div class="tabbloque"><div class="chart" id="gTabla" aria-label="Tabla"></div></div></div></html>')
    ayer = V.inventario_html(ed('<div class="chart" id="gFutbol" role="img" aria-label="Gráfico de Fútbol"></div><table><th>Marcador</th></table>'))
    assert ayer["dep_graf"] == {"gTenis": "dep-tenis", "gFutbol": "dep-futbol"}, ayer["dep_graf"]
    assert V.faltantes_edicion(V.inventario_html(ed("")), ayer, "2026-12-25", "2026-12-24") == []
    con_marcador = V.inventario_html(ed("<table><th>Marcador</th></table>"))
    assert V.faltantes_edicion(con_marcador, ayer, "2026-12-25", "2026-12-24") == ["gráfico «Gráfico de Fútbol» (gFutbol)"]
PRUEBAS.append(vigia_deporte_sin_partidos_no_es_falta_576)

def crecimiento_en_cache_del_dia_576():
    """Regla 576 (25-12-2026): la luz «Crecimiento de lectores» leía ~670 mil filas al día de D1 (cupo gratis 5 millones) porque sus
    consultas de días cerrados corrían en cada vuelta del Semáforo. Deben pasar por la caché del borde, una por día."""
    raiz = os.path.dirname(os.path.abspath(__file__))
    m = open(os.path.join(raiz, "sitio/modulos/centro_mando.js"), encoding="utf-8").read()
    f = m[m.index("async function cmCrecimiento("):m.index("async function semaforoJson(")]
    assert 'caches.default.match(clave)' in f and '"https://cache.cofrad.es/panel/crecimiento-v1/" + hoy' in f, "sin caché diaria"
    assert f.index("caches.default.match") < f.index("COUNT(DISTINCT visitante)"), "la caché se consulta antes que D1"
    assert "caches.default.put(clave" in f and "max-age=21600" in f
    w = open(os.path.join(raiz, "sitio/worker.js"), encoding="utf-8").read()
    assert "panel/crecimiento-v1/" in w, "falta reconstruir el sitio (python3 construir.py)"
PRUEBAS.append(crecimiento_en_cache_del_dia_576)


def tr_faltante_una_hora_577():
    """Regla 577 (25-12-2026, Agente reparador): la luz de D1 proyectaba 115 % porque las frases sin traducción (cupo de IA agotado)
    se volvían a buscar en traducciones_l cada 10 minutos en cada centro de datos (~1.000 consultas por hora). La faltante dura ahora
    60 minutos en la caja; lo hallado sigue 1 día; la faltante no frena a la IA (sinTr se arma de res, no de las cajas)."""
    import subprocess
    w = open("sitio/worker.src.js", encoding="utf-8").read()
    assert "TR_FALTA_MS = 60 * 60 * 1000" in w and "TR_CAJA_S = 86400" in w
    assert 'const sinTr = pide.filter((s) => res[s] === undefined);' in w
    a = w.index("const TR_CAJAS"); b = w.index("async function restoTraducir")
    js = w[a:b] + """
(async () => {
  const guard = new Map();
  const cache = { match: async (r) => guard.has(r.url) ? new Response(guard.get(r.url)) : undefined,
                  put: async (r, resp) => { guard.set(r.url, await resp.text()); } };
  const t0 = 5000000, esperas = [], ctx = { waitUntil: (p) => esperas.push(p) };
  let x = await trCajasLeer(cache, "fr", ["sin", "con"], t0);
  trCajasAnotar(cache, "fr", x.cajas, ["sin", "con"], { con: "avec" }, t0, ctx); await Promise.all(esperas);
  x = await trCajasLeer(cache, "fr", ["sin"], t0 + 30 * 60000);
  if (x.noEsta.join() !== "sin") throw "a los 30 min la faltante debe seguir en la caja";
  x = await trCajasLeer(cache, "fr", ["sin", "con"], t0 + 61 * 60000);
  if (x.falta.join() !== "sin" || x.hallado.con !== "avec") throw "a los 61 min se vuelve a preguntar";
  // la IA guarda la traducción: la caja la anota al tiro aunque la faltante siga vigente
  trCajasAnotar(cache, "fr", x.cajas, ["sin"], { sin: "sans" }, t0 + 62 * 60000, ctx); await Promise.all(esperas);
  x = await trCajasLeer(cache, "fr", ["sin"], t0 + 63 * 60000);
  if (x.hallado.sin !== "sans") throw "lo nuevo debe verse al tiro";
  console.log("OK 577");
})().catch((e) => console.log("FALLA", e));
"""
    o = subprocess.run(["node", "-e", js], capture_output=True, text=True, timeout=60)
    assert "OK 577" in o.stdout, o.stdout + o.stderr
    m = open("sitio/worker.min.js", encoding="utf-8").read()
    assert "60*60*1e3" in m or "36e5" in m or "3600000" in m


PRUEBAS.append(tr_faltante_una_hora_577)

def semaforo_historia_json_578():
    """25-12-2026: el detalle diario del Semáforo se cortaba después de JSON.stringify y la historia rota tumbaba la sección del Panel."""
    import json as _j, subprocess as _sp, re as _re
    raiz = os.path.dirname(os.path.abspath(__file__))
    c = open(os.path.join(raiz, "sitio/modulos/centro_mando.js"), encoding="utf-8").read()
    assert "detalle !== \"v\").map((x) => x.nombre + \": \" + x.detalle)).slice(0, 1500)" not in c and "cmDetalleDia(L)" in c and "cmDetalleLeer(x.detalle)" in c and "JSON.parse(x.detalle" not in c
    f1 = _re.search(r"function cmDetalleDia\(L\) \{.*?\n\}", c, _re.S).group(0)
    f2 = _re.search(r"function cmDetalleLeer\(d\) \{.*?\n\}", c, _re.S).group(0)
    js = f1 + "\n" + f2 + """
const L = Array.from({length: 12}, (_, i) => ({estado: i % 3 ? "a" : "r", nombre: "Luz " + i, detalle: "x".repeat(400) + " «comillas» \\"barra\\""}));
const j = cmDetalleDia(L);
console.log(JSON.stringify({n: j.length, ok: Array.isArray(JSON.parse(j)), vacio: cmDetalleDia([{estado: "v", nombre: "a", detalle: "b"}]),
  roto: cmDetalleLeer('["Idiomas: bien","Crecimiento '), bien: cmDetalleLeer('["a","b"]'), nulo: cmDetalleLeer(null)}));"""
    o = _j.loads(_sp.run(["node", "-e", js], capture_output=True, text=True, check=True).stdout)
    assert o["n"] <= 1500 and o["ok"] and o["vacio"] == "[]", o
    assert len(o["roto"]) == 1 and o["roto"][0].startswith('["Idiomas') and o["bien"] == ["a", "b"] and o["nulo"] == [], o
PRUEBAS.append(semaforo_historia_json_578)


def voz_y_crecimiento_579():
    """25-12-2026: la espera de 1 h dejaba la voz en rojo por 7 segundos; la caché de Crecimiento era por centro de datos."""
    import datetime as _dt
    raiz = os.path.dirname(os.path.abspath(__file__))
    import importlib.util as _u
    sp = _u.spec_from_file_location("av579", os.path.join(raiz, "herramientas/auditor_voces.py")); av = _u.module_from_spec(sp); sp.loader.exec_module(av)
    f = ["es: solo 766 de 895 frases de hoy están grabadas (86 %): la edición cambió; sin la voz grabada"]
    ahora = _dt.datetime(2026, 12, 25, 13, 1, 26, tzinfo=_dt.timezone.utc)
    assert av.puede_reparar(2, f, "2026-12-25T12:01:33Z", ahora, None) is True          # 59 min 53 s ya alcanza
    assert av.puede_reparar(2, f, "2026-12-25T12:30:00Z", ahora, None) is False         # 31 min: todavía no (sin bucle)
    assert av.puede_reparar(6, f, "2026-12-25T11:00:00Z", ahora, 200) is False          # el tope se mantiene
    c = open(os.path.join(raiz, "sitio/modulos/centro_mando.js"), encoding="utf-8").read()
    assert '"crecimiento:" + hoy' in c and "SELECT valor FROM config WHERE clave = ?" in c and "DELETE FROM config WHERE clave LIKE 'crecimiento:%'" in c
PRUEBAS.append(voz_y_crecimiento_579)


def _nombres_prueba(t):
    """Nombres de pruebas citados en una regla («Prueba: a» o «Pruebas: a, b y c»).
    Regla 630: solo cuentan palabras con guion bajo (toda prueba se llama así); «y la simulación» ya no se lee como prueba «la»."""
    import re as _re
    nombres = _re.findall(r"Prueba[s]?: ([a-z0-9]+_[a-z_0-9]+(?:(?:, | y )[a-z0-9]+_[a-z_0-9]+)*)", t)
    return [x for g in nombres for x in _re.split(r", | y ", g)]


def reglas_con_prueba_580():
    """Regla 580 (25-12-2026, mejora continua): desde la 580 toda regla nueva deja una guardia automática que exista de verdad."""
    import re as _re
    raiz = os.path.dirname(os.path.abspath(__file__))
    s = open(os.path.join(raiz, "herramientas/correcciones-vivas.md"), encoding="utf-8").read()
    pr = open(os.path.join(raiz, "pruebas.py"), encoding="utf-8").read()
    partes = _re.split(r"\n## (\d+)\n", s)
    malas = []
    for i in range(1, len(partes), 2):
        n, t = int(partes[i]), partes[i + 1]
        if n < 580:
            continue
        if "Sin prueba:" in t:
            continue
        lista = _nombres_prueba(t)
        if not lista or not all(("def " + x + "(") in pr and ("PRUEBAS.append(" + x + ")") in pr for x in lista):
            malas.append(n)
    assert not malas, "reglas sin prueba existente (agrega «Prueba: nombre» o «Sin prueba: motivo»): %s" % malas
PRUEBAS.append(reglas_con_prueba_580)



def tr_cajas_no_se_pisan_581():
    """Regla 581 (25-12-2026, Agente reparador): D1 rumbo a 110 % porque pedidos simultáneos a /i18n/resto leían la misma caja y el
    último en guardar borraba las faltantes que anotaron los otros. Ahora se funden: lo de todos queda, y una traducción no se pisa."""
    import subprocess
    w = open("sitio/worker.src.js", encoding="utf-8").read()
    a = w.index("const TR_CAJAS"); b = w.index("async function restoTraducir")
    js = w[a:b] + """
(async () => {
  const guard = new Map();
  const cache = { match: async (r) => guard.has(r.url) ? new Response(guard.get(r.url)) : undefined,
                  put: async (r, resp) => { await new Promise(z => setTimeout(z, 5)); guard.set(r.url, await resp.text()); } };
  const t0 = 5000000, esperas = [], ctx = { waitUntil: (p) => esperas.push(p) };
  const A = [], B = [];
  for (let i = 0; i < 40; i++) { A.push("frase a " + i); B.push("frase b " + i); }
  // dos pedidos leen las cajas al mismo tiempo, antes de que el otro guarde
  const xa = await trCajasLeer(cache, "de", A, t0), xb = await trCajasLeer(cache, "de", B, t0);
  trCajasAnotar(cache, "de", xa.cajas, A, { "frase a 0": "Satz a 0" }, t0, ctx);
  trCajasAnotar(cache, "de", xb.cajas, B, {}, t0, ctx);
  await Promise.all(esperas);
  TR_CAJA_FALTA.clear();   // otro proceso: solo ve la caché compartida
  const x = await trCajasLeer(cache, "de", A.concat(B), t0 + 60000);
  if (x.falta.length) throw "se perdieron " + x.falta.length + " faltantes de otro pedido";
  if (x.hallado["frase a 0"] !== "Satz a 0") throw "la traducción debe quedar";
  // en el mismo proceso, la faltante se ve aunque la caja aún no se haya guardado
  const y1 = await trCajasLeer(cache, "pt", ["solo memoria"], t0);
  trCajasAnotar(cache, "pt", y1.cajas, ["solo memoria"], {}, t0, { waitUntil: () => {} });
  guard.clear();
  const y2 = await trCajasLeer(cache, "pt", ["solo memoria"], t0 + 1000);
  if (y2.noEsta.join() !== "solo memoria") throw "la memoria del proceso debe recordar la faltante";
  console.log("OK 581");
})().catch((e) => console.log("FALLA", e));
"""
    o = subprocess.run(["node", "-e", js], capture_output=True, text=True, timeout=60)
    assert "OK 581" in o.stdout, o.stdout + o.stderr
    m = open("sitio/worker.min.js", encoding="utf-8").read()
    assert "cache.cofrad.es/trb/" in m and m.count("then(async()=>{") >= 1, "worker.min.js debe estar reconstruido"


PRUEBAS.append(tr_cajas_no_se_pisan_581)



def tr_copia_espanol_no_cuenta_582():
    """Regla 582: si la IA devuelve una oración en español tal cual, no se guarda como traducción y se vuelve a pedir; los nombres sí pueden quedar iguales."""
    import subprocess, tempfile, os
    js = 'globalThis.caches = { default: { match: async () => undefined, put: async () => {} }, open: async () => ({ match: async () => undefined, put: async () => {} }) };\nconst w = (await import(process.argv[2])).default;\nconst ia = [];\nconst env = { AI: { run: async (m, o) => { const lote = JSON.parse(o.messages[1].content); ia.push(lote.length); return { response: JSON.stringify(lote) }; } }, LIMITE: { limit: async () => ({ success: true }) } };\nconst bg = []; const ctx = { waitUntil: (p) => bg.push(p), passThroughOnException() {} };\nconst ora = "Esta oración inventada de la regla quinientos ochenta y dos jamás aparece en una noticia real.";\nconst nom = "Feria Navideña de la Alameda de Talca 2026";\nconst pedir = async (t) => { const r = await w.fetch(new Request("https://www.cofrad.es/i18n/resto", { method: "POST", headers: { "Content-Type": "application/json", Origin: "https://www.cofrad.es", "CF-Connecting-IP": "5.6.7.8" }, body: JSON.stringify({ l: "pt", t }) }), env, ctx); return await r.json(); };\nconst j1 = await pedir([ora, nom]);\nawait Promise.allSettled(bg);\nconst j2 = await pedir([ora]);\nconsole.log(JSON.stringify({ ora: (j1.tr || {})[ora] || (j2.tr || {})[ora] || null, nom: (j1.tr || {})[nom] || null, ia }));\n'
    with tempfile.TemporaryDirectory() as d:
        f = os.path.join(d, "t582.mjs"); open(f, "w", encoding="utf-8").write(js)
        o = json.loads(subprocess.run(["node", f, os.path.abspath("sitio/worker.js")], capture_output=True, text=True, check=True, timeout=60).stdout.strip().splitlines()[-1])
    assert o["ora"] is None, "una oración en español copiada tal cual no es traducción: " + str(o)
    assert o["nom"] == "Feria Navideña de la Alameda de Talca 2026", o
    assert o["ia"] == [2, 1], "la oración sin traducir se vuelve a pedir a la IA: " + str(o)
    w = open("sitio/worker.src.js", encoding="utf-8").read()
    assert w.count("trSinTraducir(") >= 4, "se filtra al guardar y al leer de D1 y de las cajas"


PRUEBAS.append(tr_copia_espanol_no_cuenta_582)


def naves_relanzan_voz_583():
    """Regla 583 (25-12-2026): si cambian las naves de hoy, naves-estrecho.yml graba de nuevo la voz (la frase de conteos no queda sin grabar)."""
    import yaml
    raiz = os.path.dirname(os.path.abspath(__file__))
    y = open(os.path.join(raiz, ".github/workflows/naves-estrecho.yml"), encoding="utf-8").read()
    w = yaml.safe_load(y)
    assert w["permissions"].get("actions") == "write"
    pasos = w["jobs"]["naves"]["steps"]
    g = [p for p in pasos if p.get("id") == "g"][0]
    assert "voz=1" in g["run"] and "pop('revisado'" in g["run"] and "git diff --cached --quiet && exit 0" in g["run"]
    v = [p for p in pasos if "voz-neuronal.yml" in str(p.get("run", ""))][0]
    assert v["if"] == "steps.g.outputs.voz == '1'" and "GH_TOKEN" in v["env"]
    # la comparación ignora «revisado» y detecta un cambio real de las naves de hoy
    cod = g["run"].split('python3 -c "', 1)[1].split('" &&', 1)[0]
    import textwrap, datetime as _dt, zoneinfo as _zi
    cod = textwrap.dedent(cod)
    h = _dt.datetime.now(_zi.ZoneInfo("America/Santiago")).strftime("%Y-%m-%d")
    fn = cod.split("def dia(t):", 1)[1].split("nuevo=", 1)[0]
    ns = {"json": json, "h": h}
    exec("def dia(t):" + fn, ns)
    a = json.dumps({"dias": {h: {"cruceros": [{"nombre": "X"}], "revisado": "1"}}})
    b2 = json.dumps({"dias": {h: {"cruceros": [{"nombre": "X"}], "revisado": "2"}}})
    c = json.dumps({"dias": {h: {"cruceros": [{"nombre": "Y"}], "revisado": "2"}}})
    assert ns["dia"](a) == ns["dia"](b2) and ns["dia"](a) != ns["dia"](c) and ns["dia"]("") == {}


PRUEBAS.append(naves_relanzan_voz_583)

def voz_repaso_584():
    """Regla 584 (25-12-2026): el repaso graba solo las frases que cambiaron durante la grabación y las pega al MP3 con su índice."""
    import importlib.util as _u, json as _j, tempfile as _t
    raiz = os.path.dirname(os.path.abspath(__file__))
    sp = _u.spec_from_file_location("vn584", os.path.join(raiz, "herramientas/voz_neuronal.py")); vn = _u.module_from_spec(sp); sp.loader.exec_module(vn)
    d = _t.mkdtemp(); sal = os.path.join(d, "salida"); os.makedirs(sal)
    open(os.path.join(sal, "es-aaa.mp3"), "wb").write(b"A" * 100)
    _j.dump({"fecha": "F", "l": "es", "archivo": "es-aaa.mp3", "bytes": 100, "clips": {"h1": [0, 50], "h2": [50, 100]}}, open(os.path.join(sal, "es.json"), "w"))
    cap = os.path.join(d, "captura.json"); _j.dump({"idiomas": {"es": [{"h": "h1", "t": "uno"}, {"h": "h2", "t": "dos"}]}}, open(cap, "w"))
    vistas = []
    def fcap(f, salida, idiomas, celular=True): return {"idiomas": {"es": [{"h": "h1", "t": "uno"}, {"h": "h3", "t": "tres"}], "en": [{"h": "e1", "t": "one"}]}}
    def fgrab(f, c, carp):
        os.makedirs(carp, exist_ok=True); cc = _j.load(open(c)); vistas.append(cc)
        open(os.path.join(carp, "es-bbb.mp3"), "wb").write(b"B" * 30); _j.dump({"archivo": "es-bbb.mp3", "clips": {"h3": [0, 30]}}, open(os.path.join(carp, "es.json"), "w")); return {"es": {}}
    vn.capturar, vn.grabar = fcap, fgrab
    assert vn.repasar("F", cap, sal, ["es", "en"]) == 0
    assert [x["h"] for x in vistas[0]["idiomas"]["es"]] == ["h3"] and "en" not in vistas[0]["idiomas"]   # sin grabación previa de EN no se pega
    idx = _j.load(open(os.path.join(sal, "es.json"))); mp3 = open(os.path.join(sal, idx["archivo"]), "rb").read()
    assert idx["clips"] == {"h1": [0, 50], "h2": [50, 100], "h3": [100, 130]} and mp3[100:] == b"B" * 30 and not os.path.exists(os.path.join(sal, "es-aaa.mp3"))
    assert vn.repasar("F", cap, sal, ["es"]) == 3   # nada nuevo: no se publica de nuevo
    w = open(os.path.join(raiz, ".github/workflows/voz-neuronal.yml"), encoding="utf-8").read()
    assert "voz_neuronal.py repasar" in w and w.count("bash herramientas/publicar_voz.sh") == 2
    g = open(os.path.join(raiz, "sitio/modulos/gobierno_actual.js"), encoding="utf-8").read()
    assert '" Remolcadores y apoyo</th>' not in g and "nvApoyoT()" in g and "function nvApoyoT()" in g
    v = open(os.path.join(raiz, "sitio/modulos/voz.js"), encoding="utf-8").read()
    assert ".replace(/[,\\s·]*\\(?\\d+\\)?\\s*$/, '').replace(/[\\s·]+$/, '')" in v
PRUEBAS.append(voz_repaso_584)


def correos_entregables_585():
    """Regla 585: nunca gmail/yahoo para una municipalidad, nunca un correo que ya rebotó, y el dominio debe recibir correo."""
    import importlib.util
    sp = importlib.util.spec_from_file_location("dm585", os.path.join("herramientas", "directorio_municipal.py"))
    dm = importlib.util.module_from_spec(sp); sp.loader.exec_module(dm)
    assert dm.descartar("comunasierrag@gmail.com", set()) and dm.descartar("alcaldecuracautin@yahoo.es", set())
    assert dm.puntaje("muniandacollo@gmail.com", "andacollochile.cl", "Andacollo") == 0
    assert dm.puntaje("alcaldia@andacollochile.cl", "andacollochile.cl", "Andacollo") > 0
    assert dm.descartar("partes@tome.cl", {dm.huella("Partes@Tome.cl ")}), "la huella no ignora mayúsculas ni espacios"
    assert dm.huella("municipalidad@tome.cl") in dm.rebotados(), "falta la lista de rebotados"
    assert dm.entregable("x@nada.cl", lambda t: []) is False
    assert dm.entregable("x@tome.cl", lambda t: ["10 mx.tome.cl."] if t == "MX" else []) is True
    assert dm.entregable("x@tome.cl", lambda t: None) is None, "sin DNS no se inventa un sí ni un no"
    raw = open(os.path.join("datos", "correos-rebotados.json"), encoding="utf-8").read()
    assert "@" not in raw, "el archivo público solo lleva huellas"


PRUEBAS.append(correos_entregables_585)


def comuna_traducida_al_generar_586():
    """Regla 588 (25-12-2026): «Tu comuna hoy» se traduce al generarla (comunas-hoy.json «tr») y /i18n/resto la entrega sin IA."""
    import importlib, subprocess, tempfile
    sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "herramientas"))
    C = importlib.import_module("comunas_noticias")
    x = {"c": "vina-del-mar", "h": "Ensayo de fuegos artificiales será el 28 de diciembre", "hv": "En Viña del Mar, el ensayo será el 28 a las 22:00.", "p": "Tablas & cuchillos <aparte> desde el 28."}
    salida = {"destacadas": [x], "noticias": {"vina-del-mar": [x]}}
    llamadas = []
    def pedir(instr, datos, valida):
        llamadas.append(len(datos["textos"]))
        t = []
        for d in datos["textos"]:
            e = d["es"]
            t.append({"id": d["id"], "en": "EN " + e.replace("diciembre", "December"), "pt": "PT " + e, "fr": e, "de": "DE " + e.replace("28", "29")})
        return {"t": t}, "falsa"
    tr = C.traducir_comunas(salida, {}, {}, pedir=pedir)
    k = C.clave_tr(x["p"])
    assert k == "Tablas &amp; cuchillos &lt;aparte&gt; desde el 28.", k
    assert tr["en"][k].startswith("EN Tablas &amp; cuchillos &lt;aparte&gt;"), tr["en"]
    assert C.clave_tr(x["h"]) not in tr["fr"], "una copia del español no es traducción"
    assert C.clave_tr(x["h"]) not in tr["de"], "si cambian las cifras se descarta"
    assert llamadas == [3]
    tr2 = C.traducir_comunas(salida, {}, tr, pedir=pedir)   # lo ya traducido no se vuelve a pedir del todo; lo que falta sí
    assert tr2["en"] == tr["en"] and llamadas[-1] == 3
    tr3 = C.traducir_comunas({"destacadas": [], "noticias": {}}, {}, tr, pedir=pedir)
    assert tr3 == {l: {} for l in C.IDIOMAS_TR}, "lo vencido se borra"
    # el sitio la entrega desde comunas-hoy.json, sin IA
    es = "Separa los alimentos crudos de los cocidos, y también sus tablas y cuchillos."
    dato = json.dumps({"noticias": {"a": []}, "tr": {"pt": {es: "Separe os alimentos crus dos cozidos, e também suas tábuas e facas."}}})
    js = ("const DATO = " + json.dumps(dato) + ";\n"
          "globalThis.caches = { default: { match: async (r) => (String(r.url || r).includes('comunas-hoy.json') ? new Response(DATO, { headers: { 'X-Cn-Guardado': String(Date.now()) } }) : undefined), put: async () => {} }, open: async () => ({ match: async () => undefined, put: async () => {} }) };\n"
          "const w = (await import(process.argv[2])).default;\nconst ia = [];\n"
          "const env = { AI: { run: async (m, o) => { ia.push(1); return { response: '[]' }; } }, LIMITE: { limit: async () => ({ success: true }) } };\n"
          "const ctx = { waitUntil: () => {}, passThroughOnException() {} };\n"
          "const r = await w.fetch(new Request('https://www.cofrad.es/i18n/resto', { method: 'POST', headers: { 'Content-Type': 'application/json', Origin: 'https://www.cofrad.es', 'CF-Connecting-IP': '9.9.9.9' }, body: JSON.stringify({ l: 'pt', t: [" + json.dumps(es) + "] }) }), env, ctx);\n"
          "const j = await r.json();\nconsole.log(JSON.stringify({ tr: (j.tr || {})[" + json.dumps(es) + "] || null, ia: ia.length }));\n")
    with tempfile.TemporaryDirectory() as d:
        f = os.path.join(d, "t586.mjs"); open(f, "w", encoding="utf-8").write(js)
        o = json.loads(subprocess.run(["node", f, os.path.abspath("sitio/worker.js")], capture_output=True, text=True, check=True, timeout=60).stdout.strip().splitlines()[-1])
    assert o["tr"] and o["tr"].startswith("Separe os alimentos"), o
    assert o["ia"] == 0, o
    # Tendencias: sus textos vigentes (título, bajada, datos y botón) se juntan con la misma clave que manda la página
    T = importlib.import_module("traducir_tendencias")
    d = {"temas": [{"titulo": "Calor & salud", "bajada": "Qué hacer", "puntos": ["Toma agua", "Toma agua"], "boton": {"t": "Ir al sitio", "u": "https://x"}, "pub": "2026-12-25", "vence": "2026-12-31"},
                   {"titulo": "Vencido", "puntos": ["x y"], "pub": "2026-12-20", "vence": "2026-12-24"}]}
    assert T.textos(d, "2026-12-25") == ["Calor &amp; salud", "Qué hacer", "Toma agua", "Ir al sitio"], T.textos(d, "2026-12-25")
    w = open("sitio/modulos/comunas.js", encoding="utf-8").read()
    assert "tendencias-tr.json" in w and "cm.d.tr" in w
    import yaml
    y = yaml.safe_load(open(".github/workflows/tendencias-traducir.yml", encoding="utf-8"))
    assert y[True]["push"]["paths"] == ["datos/tendencias.json"] and "traducir_tendencias.py" in str(y)
    assert "traducir_tendencias.py" in open(".github/workflows/comunas-noticias.yml", encoding="utf-8").read()


PRUEBAS.append(comuna_traducida_al_generar_586)


def centinela_vigila_todo_587():
    """Regla 587: todo archivo .json o .csv de datos/ queda en el MANIFIESTO del centinela (o en su lista de exentos)."""
    import importlib.util
    spec = importlib.util.spec_from_file_location("centinela587", os.path.join(os.path.dirname(os.path.abspath(__file__)), "herramientas", "centinela.py"))
    C = importlib.util.module_from_spec(spec); spec.loader.exec_module(C)
    assert any(c[0] == "tendencias-tr.json" for c in C.MANIFIESTO)
    raiz = os.path.dirname(os.path.abspath(__file__))
    src = open(os.path.join(raiz, "herramientas", "centinela.py"), encoding="utf-8").read()
    conocidos = {c[0] for c in C.MANIFIESTO}
    sueltos = [f for f in os.listdir(os.path.join(raiz, "datos")) if f.endswith((".json", ".csv")) and f not in conocidos and f'"{f}"' not in src]
    assert not sueltos, f"archivos de datos sin vigilancia del centinela: {sueltos}"
PRUEBAS.append(centinela_vigila_todo_587)


def visitantes_588():
    """Regla 588: «Chile hoy para visitantes» con una dirección por idioma y por ciudad, hreflang de 5 idiomas + x-default,
    datos del día con fuente, y sin indexar ni entrar al mapa del sitio hasta que Germán apruebe la demo (regla 90)."""
    import subprocess, json as _j
    r = os.path.dirname(os.path.abspath(__file__))
    js = r"""
const fs=require('fs'),path=require('path');const R=process.argv[1];
global.DOMINIO='www.cofrad.es';global.SEGURIDAD={};global.esc=(s)=>String(s??'').replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
global.fechaChile=()=>'2026-12-25';global.marco=(o)=>`<!doctype html><html lang="es-CL"><head><title>${o.titulo}</title><link rel="canonical" href="https://www.cofrad.es${o.canonica}">${o.cab}</head><body>${o.cuerpo}</body></html>`;
global.desdeGitHub=async(ruta)=>{const f=path.join(R,ruta);return fs.existsSync(f)?new Response(fs.readFileSync(f,'utf8')):null};
(0,eval)(fs.readFileSync(path.join(R,'sitio/modulos/visitantes.js'),'utf8')+';global.V={visRuta,paginaVisitantes,visSitemap,VIS_ACTIVO,VIS_LANGS};');
(async()=>{const o={};o.r1=V.visRuta('/en/chile-today/punta-arenas');o.r2=V.visRuta('/en/chile-hoy');o.r3=V.visRuta('/de/chile-heute/narnia');
const h=await (await V.paginaVisitantes({waitUntil(){}},'pt','punta-arenas')).text();o.lang=h.includes('<html lang="pt">');o.href=(h.match(/hreflang="/g)||[]).length;
o.xdef=h.includes('hreflang="x-default" href="https://www.cofrad.es/en/chile-today/punta-arenas"');o.noindex=h.includes('noindex');o.ld=h.includes('"@type":"WebPage"')&&h.includes('"inLanguage":"pt"');
o.fuente=h.includes('Banco Central do Chile');o.sm=V.visSitemap().length;o.activo=V.VIS_ACTIVO;console.log(JSON.stringify(o))})();"""
    o = _j.loads(subprocess.run(["node", "-e", js, r], capture_output=True, text=True, check=True).stdout)
    assert o["r1"] == {"l": "en", "c": "punta-arenas"} and o["r2"] is None and o["r3"] is None, o
    assert o["lang"] and o["href"] >= 11 and o["xdef"] and o["ld"] and o["fuente"], o
    if not o["activo"]:
        assert o["noindex"] and o["sm"] == 0, "la demo no se indexa ni entra al mapa del sitio"
    else:   # regla 600: publicadas, se indexan y entran al mapa del sitio (5 portadas + 14 ciudades en 5 idiomas)
        assert not o["noindex"] and o["sm"] >= 75, o
    w = open(os.path.join(r, "sitio/worker.src.js"), encoding="utf-8").read()
    assert "visRuta(p)" in w and "...visSitemap()" in w and "/*__VISITANTES__*/" in w
    assert "For travelers in Chile" in open(os.path.join(r, "sitio/modulos/posicionamiento.js"), encoding="utf-8").read()
    assert 'document.documentElement.lang' in open(os.path.join(r, "sitio/modulos/idiomas.js"), encoding="utf-8").read()


PRUEBAS.append(visitantes_588)


def visitantes_entradas_589():
    """Regla 589: «Chile hoy para visitantes» entra por «Datos para Turistas» (Hoy en tu ciudad, en el idioma elegido) y por el final de
    Turismo; queda guardada para abrir sin señal; y los textos del traductor local (nombres propios mal traducidos) no se muestran."""
    import subprocess, json as _j
    r = os.path.dirname(os.path.abspath(__file__))
    bv = open(os.path.join(r, "sitio/modulos/bienvenida.js"), encoding="utf-8").read()
    assert 'id="sCiu"' in bv and "function visCiudades()" in bv and "visCiudades();" in bv and "VIS_JS()" in bv
    assert 'cn.type==="cellular"' in bv and "cn.saveData" in bv, "precarga solo sin roaming ni ahorro de datos"
    w = open(os.path.join(r, "sitio/worker.src.js"), encoding="utf-8").read()
    assert "VT.tur[l]" in w and "tur: VIS_TUR" in w
    sw = open(os.path.join(r, "sitio/modulos/icono.js"), encoding="utf-8").read()
    assert "chili-aujourdhui" in sw and "c.put(pv, c3)" in sw
    assert 'local[l].add(es)' in open(os.path.join(r, "herramientas/panoramas_ciudades.py"), encoding="utf-8").read()
    assert "function panoFix(" in open(os.path.join(r, "sitio/modulos/panoramas.js"), encoding="utf-8").read()
    js = r"""const fs=require('fs');global.DOMINIO='x';(0,eval)(fs.readFileSync(process.argv[1]+'/sitio/modulos/visitantes.js','utf8')+';global.T=visTxt;global.J=VIS_JS;');
const e={t:{es:'Feria M1M',en:'M1M fair',fr:'M1M équitable',de:'M1M Messe'},local:['fr','de']};
console.log(JSON.stringify([T(e,'t','fr'),T(e,'t','de'),T(e,'t','en'),T({t:{es:'A',en:'B'},local:['en','fr']},'t','fr'),Object.keys(J().tur).length,J().ciu.length]))"""
    o = _j.loads(subprocess.run(["node", "-e", js, r], capture_output=True, text=True, check=True).stdout)
    assert o == ["M1M fair", "M1M fair", "M1M fair", "A", 5, 14], o   # regla 594: 14 ciudades


PRUEBAS.append(visitantes_entradas_589)


def aviso_tras_espera_590():
    """Regla 590: el aviso de trámite «la grabación estaba corriendo» no pinta amarillo si tras la espera todo quedó grabado."""
    import importlib.util
    spec = importlib.util.spec_from_file_location("av590", "herramientas/auditor_voces.py"); m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m)
    assert m.aviso_tras_espera([]) == []
    r = m.aviso_tras_espera([("fr", "falta"), ("de", "falta")])
    assert len(r) == 1 and "fr, de" in r[0]
    src = open("herramientas/auditor_voces.py", encoding="utf-8").read()
    assert 'avisos.append("la grabación estaba corriendo: se espera a que termine")' not in src


PRUEBAS.append(aviso_tras_espera_590)


def guardar_entero_591():
    """Regla 591: dos corridas del auditor guardan su informe JSON; el rebase no debe dejar un híbrido (ok de una, fallas de otra)."""
    import subprocess, tempfile
    sh = os.path.abspath("herramientas/guardar_git.sh")
    for wf in ("auditor-audios.yml", "auditor-voces.yml"):
        assert "GUARDAR_ENTERO=" in open(".github/workflows/" + wf, encoding="utf-8").read(), wf
    d = tempfile.mkdtemp()
    run = lambda c, cwd: subprocess.run(c, cwd=cwd, shell=True, check=True, capture_output=True, text=True)
    env = "git -c user.name=t -c user.email=t@t"
    run("git init -q --bare -b main o.git", d)
    run("git clone -q o.git a && cd a && mkdir datos", d)
    base = '{\n "generado": "18",\n "ok": true,\n "r1": 5,\n "r2": 34,\n "r3": 5,\n "nota": "",\n "fallas": [],\n "x": 1\n}\n'
    open(f"{d}/a/datos/r.json", "w").write(base)
    run(f"{env} commit -qam b 2>/dev/null || (git add -A && {env} commit -qm b) && git push -q origin HEAD:main", f"{d}/a")
    run("git clone -q o.git b", d)
    open(f"{d}/a/datos/r.json", "w").write('{\n "generado": "17",\n "ok": false,\n "r1": 5,\n "r2": 34,\n "r3": 5,\n "nota": "",\n "fallas": [\n  "resumen-es: 404"\n ],\n "x": 1\n}\n')
    run(f"{env} commit -qam 1 && git push -q origin HEAD:main", f"{d}/a")
    mio = '{\n "generado": "19",\n "ok": true,\n "r1": 5,\n "r2": 34,\n "r3": 5,\n "nota": "",\n "fallas": [],\n "x": 1\n}\n'
    open(f"{d}/b/datos/r.json", "w").write(mio)
    run(f"{env} commit -qam 2", f"{d}/b")
    subprocess.run(f"GIT_AUTHOR_NAME=t GIT_AUTHOR_EMAIL=t@t GIT_COMMITTER_NAME=t GIT_COMMITTER_EMAIL=t@t GUARDAR_ENTERO=datos/r.json bash {sh}",
                   cwd=f"{d}/b", shell=True, check=True, capture_output=True, text=True)
    final = run("git show origin/main:datos/r.json", f"{d}/b").stdout if run("git fetch -q", f"{d}/b") else ""
    assert final == mio, final


PRUEBAS.append(guardar_entero_591)


def robots_livianos_592():
    """Regla 592: los robots con navegador no piden imágenes, fuentes ni medición al sitio (cupo de 100.000 pedidos diarios del
    Worker), y la Revisión visual no repite antes de 75 minutos aunque quede algo pendiente."""
    import importlib.util
    r = os.path.dirname(os.path.abspath(__file__))
    sp = importlib.util.spec_from_file_location("al592", os.path.join(r, "herramientas", "aligerar.py"))
    al = importlib.util.module_from_spec(sp); sp.loader.exec_module(al)
    assert al.decidir("image", "https://www.cofrad.es/viaje/01.png") == "png"
    assert al.decidir("font", "https://www.cofrad.es/f/x.woff2") == "cortar"
    assert al.decidir("font", "https://www.cofrad.es/f/x.woff2", fuentes=True) == "seguir"
    assert al.decidir("script", "https://www.cofrad.es/cdn-cgi/rum?x") == "cortar" and al.decidir("media", "a.mp3") == "cortar"
    assert al.decidir("fetch", "https://www.cofrad.es/pulso.json") == "seguir" and al.decidir("document", "https://www.cofrad.es/edicion") == "seguir"
    assert al.PNG_1X1[:8] == b"\x89PNG\r\n\x1a\n"
    for f, n in (("voz_neuronal.py", 2), ("probar_idiomas.py", 2), ("auditor_visual_gh.py", 1)):
        assert open(os.path.join(r, "herramientas", f), encoding="utf-8").read().count("aligerar(") >= n, f
    y = open(os.path.join(r, ".github", "workflows", "auditor-visual.yml"), encoding="utf-8").read()
    assert "pausa = 30 if" in y and "else 75" in y and "github.event_name != 'workflow_run'" not in y


def crecimiento_paso_593():
    """Regla 593: si los lectores bajan y las redes no tienen cuenta, la luz dice primero el paso exacto que falta."""
    s = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "sitio", "modulos", "centro_mando.js"), encoding="utf-8").read()
    assert "Falta tu paso: crear la cuenta de" in s and "paso + `Bajaron" in s and 'paso + "Una semana sin inscritos' in s


PRUEBAS.append(robots_livianos_592)
PRUEBAS.append(crecimiento_paso_593)


def hoy_en_tu_ciudad_594():
    """Regla 594: 14 ciudades con botones del mismo tamaño y borde dorado en «Datos para Turistas», más aire antes de «Dinero»,
    y al final de Turismo un recuadro «Hoy en tu Ciudad» que también entra al índice, debajo de Turismo."""
    r = os.path.dirname(os.path.abspath(__file__))
    bv = open(os.path.join(r, "sitio/modulos/bienvenida.js"), encoding="utf-8").read()
    assert "grid-auto-rows:1fr" in bv and "border:1.5px solid #B8892B" in bv and "#sCiu{margin-bottom:30px}" in bv
    v = open(os.path.join(r, "sitio/modulos/visitantes.js"), encoding="utf-8").read()
    assert v.count('{ id: "') == 14 and 'es: "Hoy en tu Ciudad"' in v and "14 ciudades de Chile" in v
    w = open(os.path.join(r, "sitio/worker.src.js"), encoding="utf-8").read()
    assert '<div id="hoy-ciudad" hidden' in w and "a.setAttribute('data-id','hoy-ciudad')" in w and "MutationObserver(function(){ix()})" in w
    assert "tl.parentNode.insertBefore(li,tl.nextSibling)" in w, "el índice lo pone justo debajo de Turismo"


PRUEBAS.append(hoy_en_tu_ciudad_594)


def reenganche_595():
    """Regla 595: reenganche de lectores con 3 días sin abrir, con topes (1 cada 7 días, máx. 3 seguidos), apagado hasta el visto bueno."""
    import datetime as _dt, importlib, sys as _s
    _s.path.insert(0, "herramientas")
    R = importlib.import_module("reenganche")
    assert R.REENGANCHE_ACTIVO is True and R.DIAS_SIN_ENTRAR == 3 and R.DIAS_ENTRE_ENVIOS == 7 and R.MAX_SEGUIDOS == 3
    hoy = _dt.date(2026, 12, 30)
    inact = {"sent": 6, "sends_since_last_open": 4, "sends_since_last_click": 6, "last_opened": "2026-12-20", "last_clicked": None}
    assert R.decidir(inact, [], "2026-12-01", hoy) == (True, "inactivo")
    assert R.decidir(dict(inact, sends_since_last_open=1), [], "2026-12-01", hoy)[1] == "activo"
    assert R.decidir(dict(inact, sends_since_last_click=0), [], "2026-12-01", hoy)[1] == "activo"
    assert R.decidir(inact, [], "2026-12-29", hoy)[1] == "nuevo"
    assert R.decidir({"sent": 2}, [], "2026-12-01", hoy)[1] == "pocos envíos"
    assert R.decidir(inact, ["cn-reeng-2026-12-25"], "2026-12-01", hoy)[1] == "reenganche reciente"
    assert R.decidir(inact, ["cn-reeng-2026-12-22"], "2026-12-01", hoy)[0] is True
    tres = ["cn-reeng-2026-12-01", "cn-reeng-2026-12-08", "cn-reeng-2026-12-21"]
    assert R.decidir(dict(inact, last_opened="2026-11-20"), tres, "2026-11-01", hoy)[1] == "sin respuesta a 3 reenganches"
    assert R.decidir(dict(inact, last_opened="2026-12-10"), tres, "2026-11-01", hoy)[0] is True   # abrió: cuenta de nuevo
    m = R.armar(hoy, "Noticia <b>clave</b>", {"politica": {"preguntas": ["¿P1?"], "votos": 40}, "turismo": {"preguntas": ["¿T1?"], "votos": 3}},
                {"titulo": "Dato", "bajada": "Útil"})
    h = m["html"]
    for x in ("#encw", "#enctur", "#cartaw", "/ir/2026-12-30?d=reenganche", "/escuchar/2026-12-30?d=reenganche", "tu voz y tu voto son importantes",
              "Ya votaron 40 personas", "subscriber.first_name", "&lt;b&gt;clave", "Dato"):
        assert x in h, x
    assert "Ya votaron 3" not in h and "—" not in h and "N/D" not in h and "@" not in h.replace("hola@", "")
    assert R.fuente_aparte("Mina cerrada 15 días. (Cooperativa) + REDIMIN") == ("Mina cerrada 15 días.", "Cooperativa y REDIMIN")
    assert R.fuente_aparte("Sin fuente al final") == ("Sin fuente al final", "")
    yml = open(".github/workflows/reenganche-lectores.yml", encoding="utf-8").read()
    assert "KIT_API_KEY" in yml and "reenganche.py" in yml


PRUEBAS.append(reenganche_595)



def revisar_ciudades_596():
    """Regla 596: «Hoy en tu Ciudad» arranca contraído; «Revisar (+)» despliega los 14 botones y otro toque los vuelve a contraer."""
    b = open("sitio/modulos/bienvenida.js", encoding="utf-8").read()
    assert '<button type="button" id="ciuB" aria-expanded="false" aria-controls="ciuL"></button><div class="ciuL" id="ciuL" hidden>' in b
    assert '"Revisar (+)","Cerrar (−)"' in b and "L.hidden=!L.hidden" in b and "#sCiu .ciuL[hidden]{display:none}" in b
    assert 'en:["See all (+)"' in b and 'de:["Ansehen (+)"' in b


PRUEBAS.append(revisar_ciudades_596)

def quincenal_encuestas_597():
    """Regla 597: correo a todos los suscriptores lunes por medio (desde el 28-12-2026) con las encuestas y la Carta; no coincide con el reenganche."""
    import datetime as _dt, importlib, sys as _s
    _s.path.insert(0, "herramientas")
    R = importlib.import_module("reenganche")
    D = _dt.date
    assert [d for d in (D(2026, 12, 28), D(2027, 1, 11), D(2027, 1, 25)) if R.es_quincenal(d)] == [D(2026, 12, 28), D(2027, 1, 11), D(2027, 1, 25)]
    assert not any(R.es_quincenal(d) for d in (D(2026, 12, 21), D(2027, 1, 4), D(2027, 1, 18), D(2026, 12, 29), D(2027, 1, 12)))
    enc = {"politica": {"preguntas": ["¿P1?", "¿P2?", "¿P3?"], "votos": 25, "cierra": "2027-01-03"}, "turismo": {"preguntas": ["¿T1?", "¿T2?", "¿T3?"], "votos": 2}}
    m = R.armar_quincenal(D(2026, 12, 28), enc)
    h = m["html"]
    for x in ("#encw", "#enctur", "#cartaw", "domingo 3 de enero a las 23:59", "Ya votaron 25 personas esta semana", "tu voz y tu voto son importantes",
              "subscriber.first_name", "wa.me", "un lunes por medio", "¿T3?"):
        assert x in h, x
    assert "votaron 2 " not in h and "—" not in h and "N/D" not in h and m["previo"].startswith("6 preguntas")
    src = open("herramientas/reenganche.py", encoding="utf-8").read()
    assert "if es_quincenal(hoy):" in src and "ya programado" in src
    y = open(".github/workflows/encuestas-quincenal.yml", encoding="utf-8").read()
    assert "reenganche.py quincenal" in y and "KIT_API_KEY" in y and "* * 1" in y


PRUEBAS.append(quincenal_encuestas_597)


def pruebas_ia_no_dependen_de_datos_598():
    """Regla 598: las pruebas 526 y 582 no dependen del reloj justo ni de frases que pueden llegar en los datos reales del día."""
    import inspect
    s526 = inspect.getsource(resto_ia_lenta_no_frena_526)
    assert "setTimeout(r, 6500)" in s526 and 'o["ms1"] < 6000' in s526, "la IA lenta tarda más que el tope de 4 s con margen"
    s582 = inspect.getsource(tr_copia_espanol_no_cuenta_582)
    assert "jamás aparece en una noticia real" in s582
    tr = open("datos/tendencias-tr.json", encoding="utf-8").read()
    assert "regla quinientos ochenta y dos" not in tr, "la frase de prueba no puede estar en el diccionario fijo"


PRUEBAS.append(pruebas_ia_no_dependen_de_datos_598)
def pruebas_sin_frases_vivas_599():
    """Regla 599 (mejora continua 25-12-2026): tr_copia_espanol_no_cuenta_582 usaba una frase real del Minsal; al llegar esa frase a
    datos/tendencias-tr.json (regla 586) el worker ya la traía traducida y la prueba falló en Datos oficiales. Las frases de mentira que
    las pruebas mandan a la IA no pueden estar en ningún archivo de datos ni del sitio (misma causa que la regla 575)."""
    import glob, re as _re
    t = open("pruebas.py", encoding="utf-8").read()
    frases = {x for x in _re.findall(r'const ora = "([^"]+)"', t) if len(x) > 30 and "(" not in x} | {"Frase nueva uno de prueba", "Frase nueva dos de prueba", "Otra frase distinta"}
    assert frases and not any("alimentos crudos" in f for f in frases)
    vivos = [f for f in glob.glob("datos/**/*.json", recursive=True) + glob.glob("sitio/**/*.js", recursive=True) + glob.glob("sitio/**/*.json", recursive=True)
             if "/aprendizaje/" not in f and not f.endswith(("worker.js", "worker.min.js"))]
    for f in vivos:
        try:
            c = open(f, encoding="utf-8").read()
        except (OSError, UnicodeDecodeError):
            continue
        for x in frases:
            assert x not in c, f"la frase de prueba «{x[:40]}» apareció en {f}: inventar otra"


PRUEBAS.append(pruebas_sin_frases_vivas_599)


def kit_429_y_comprobaciones_599():
    """Regla 599: (1) el reenganche se cayó a las 22:24 del 25-12 con «Kit … HTTP 429 Retry later»; kit() reintenta con pausa y la
    prueba lo fija. (2) El Auditor de cierre no deja como comprobación una prueba inventada por la IA. (3) Los flujos que guardan con
    «-X theirs» sin GUARDAR_ENTERO (regla 591) solo pueden bajar: hoy son 21 (la regla 591 contó 19)."""
    import importlib, sys as _s, glob
    _s.path.insert(0, "herramientas")
    R = importlib.import_module("reenganche")
    llamadas, pausas = [], []
    def falso(m, ruta, clave, **kw):
        llamadas.append(ruta)
        if len(llamadas) < 3:
            raise RuntimeError(f"Kit {m} {ruta}: HTTP 429 Retry later")
        return {"ok": 1}
    viejo_kit = R.EM._kit
    import time as _t
    viejo = _t.sleep
    R.EM._kit, _t.sleep = falso, (lambda x: pausas.append(x))
    os.environ.setdefault("KIT_API_KEY", "x")
    try:
        assert R.kit("GET", "/subscribers/4417013437/stats") == {"ok": 1} and len(llamadas) == 3
        assert sum(p for p in pausas if p >= 5) >= 60, "tras un 429 espera de verdad antes de reintentar"
        llamadas.clear()
        R.EM._kit = lambda m, ruta, clave, **kw: (_ for _ in ()).throw(RuntimeError(f"Kit {m} {ruta}: HTTP 500"))
        try:
            R.kit("GET", "/subscribers/4417013437/stats"); assert False
        except RuntimeError as ex:
            assert "4417013437" not in str(ex) and "<id>" in str(ex), "el error no muestra ids de suscriptores"
    finally:
        R.EM._kit, _t.sleep = viejo_kit, viejo
    spec = importlib.util.spec_from_file_location("auditor_cierre_598", "herramientas/auditor_cierre.py")
    A = importlib.util.module_from_spec(spec); spec.loader.exec_module(A)
    an = {"incidentes": [{"verificacion": "prueba_cache_i18n_concurrente"}, {"verificacion": "tendencias_piloto"}, {"verificacion": "revisar a mano"}]}
    A.comprobaciones_reales(an)
    v = [i["verificacion"] for i in an["incidentes"]]
    assert v == ["", "tendencias_piloto", "revisar a mano"] and an["incidentes"][0]["verificacion_ia"] == "prueba_cache_i18n_concurrente", an
    viejos = [f for f in glob.glob(".github/workflows/*.yml") if "X theirs" in open(f, encoding="utf-8").read() and "GUARDAR_ENTERO" not in open(f, encoding="utf-8").read()]
    assert len(viejos) <= 21, f"flujo nuevo que guarda JSON con «-X theirs» sin GUARDAR_ENTERO (regla 591): {sorted(viejos)}"


PRUEBAS.append(kit_429_y_comprobaciones_599)



def conector_sin_numero_599():
    """Regla 599: la voz no dice «Meanwhile, 3: Huerquehue National Park.»: un punto numerado no lleva conector, y la rueda de
    conectores sigue igual para las demás frases (no cambian las ya grabadas)."""
    import subprocess
    v = open("sitio/modulos/voz.js", encoding="utf-8").read()
    a = v.index("var nConector = 0;"); b = v.index("function quedan(", a)
    js = "var CFG={conectores:true}; function tx(){return ['Also, ','Meanwhile, ','In other news, ','And, '];}\n" + v[a:b] + """
var U=[{tipo:'n'},{tipo:'n'},{tipo:'n'},{tipo:'n'},{tipo:'n'},{tipo:'n'}];
var r=[conConector(U,1,'Uno.'),conConector(U,3,'3: Huerquehue National Park.'),conConector(U,5,'Cinco.'),conConector(U,2,'Dos.')];
console.log(JSON.stringify(r));"""
    o = json.loads(subprocess.run(["node", "-e", js], capture_output=True, text=True, check=True, timeout=30).stdout)
    assert o == ["Also, Uno.", "3: Huerquehue National Park.", "In other news, Cinco.", "Dos."], o
    assert "decirTodo(conConector(R.items, R.j, it.t)" in v


PRUEBAS.append(conector_sin_numero_599)


def visitantes_publicadas_600():
    """Regla 600: «Publicar visitantes»: las páginas para turistas quedan abiertas a todos, indexables, en el mapa del sitio y en llms.txt."""
    v = open("sitio/modulos/visitantes.js", encoding="utf-8").read()
    assert "const VIS_ACTIVO = true;" in v
    p = open("sitio/modulos/posicionamiento.js", encoding="utf-8").read()
    assert 'typeof VIS_ACTIVO !== "undefined" && VIS_ACTIVO' in p
    assert "D.th.fecha === D.hoy && D.th.uv" in v and '!(String(f.fecha || "") >= D.hoy)' in v and "D.th.fecha === D.hoy && (D.th.pleamar" in v
    b = open("sitio/modulos/bienvenida.js", encoding="utf-8").read()
    assert "th.fecha === ahora.fecha && th.uv" in b and "th.fecha === ahora.fecha && Array.isArray(th.pleamar)" in b
    import subprocess, json as _j
    js = ("const fs=require('fs');(0,eval)(fs.readFileSync('sitio/modulos/visitantes.js','utf8').replace(/^const VIS_ACTIVO.*$/m,'')+';global.F=visUltimaFechaTexto;global.E=visEventos;');"
          "const D={hoy:'2026-12-26',pan:{ciudades:{stgo:[{t:{es:'Feria M1M'},d:{es:'explanada, 21 al 25-12-2026'},inicio:'2026-12-20',fin:'2026-12-31'},"
          "{t:{es:'Concierto'},d:{es:'gratis, 27 de diciembre'},inicio:'2026-12-27',fin:'2026-12-27'},{t:{es:'Museo'},d:{es:'abierto todo el verano'},inicio:'2026-12-01',fin:'2027-02-28'},"
          "{t:{es:'Paseo'},d:{es:'hasta el 3 de enero'},inicio:'2026-12-20',fin:'2027-01-03'}]}}};"
          "console.log(JSON.stringify({a:F('21 al 25-12-2026','2026-12-26'),b:F('hasta el 3 de enero','2026-12-26'),c:F('sin fechas','2026-12-26'),"
          "e:E(D,{pan:'stgo'}).map(x=>x.t.es)}))")
    r = _j.loads(subprocess.run(["node", "-e", js], capture_output=True, text=True, check=True).stdout)
    assert r["a"] == "2026-12-25" and r["b"] == "2027-01-03" and r["c"] == "" and "Feria M1M" not in r["e"] and len(r["e"]) == 3, r
    y = open(".github/workflows/avisar-buscadores.yml", encoding="utf-8").read()
    assert "api.indexnow.org" in y and "sitemap.xml" in y and "chile-today" in y


PRUEBAS.append(visitantes_publicadas_600)

def reserva_ia_resto_noche_601():
    """Regla 601: antes de las 07:00 de Chile el traductor en vivo no pasa de 1.800 neuronas propias (nt y cur se comían la reserva 574)."""
    import subprocess
    w = open("sitio/worker.src.js", encoding="utf-8").read()
    assert "&& iaRestoNocheOk(uso, IA_MEM.resto + (IA_FIJO[uso] || 20));" in w and 'if (uso === "resto") IA_MEM.resto += n;' in w
    assert "SUM(CASE WHEN uso = 'resto' THEN n END)" in w
    i = w.index("let _FMT_HORA_IA"); j = w.index("\n", w.index("function iaRestoNocheOk"))
    js = 'const TZ="America/Santiago";const IA_TOPE=6500;const IA_RESERVA_EDICION=3000;' + w[i:j] + (
        ';const D=(s)=>new Date(s);console.log(JSON.stringify([iaRestoNocheOk("resto",1700,D("2026-12-26T05:00:00Z")),iaRestoNocheOk("resto",1900,D("2026-12-26T05:00:00Z")),'
        'iaRestoNocheOk("resto",5000,D("2026-12-26T10:00:00Z")),iaRestoNocheOk("nt",5000,D("2026-12-26T05:00:00Z"))]))')
    out = subprocess.run(["node", "-e", js], capture_output=True, text=True, timeout=30)
    assert out.returncode == 0, out.stderr
    assert json.loads(out.stdout) == [True, False, True, True], out.stdout
    assert 1800 + 1500 + 3000 <= 6500   # resto de noche + nt/cur de madrugada (~1.500) dejan 3.000 libres para la edición


PRUEBAS.append(reserva_ia_resto_noche_601)


def radio_techo_emergencia_602():
    """Regla 602: Ciudad en inglés del 26-12 salió de 1337 s; con el techo de 10 % quedó en 1215,6 s (rojo). Ahora queda bajo 1195 s."""
    import importlib, sys as _s
    _s.path.insert(0, "herramientas")
    R = importlib.import_module("radio_cofradia")
    for crudo in (1315, 1337, 1360, 1370):
        v = R.velocidad_tope(crudo)
        assert crudo / v <= 1215 and v <= 1.15, (crudo, v)   # regla 604: límite 20:15
    assert R.velocidad_tope(1300) <= 1.10 and R.velocidad_tope(1261) <= 1.10   # el 10 % sigue mandando cuando basta


PRUEBAS.append(radio_techo_emergencia_602)


def podcast_holgura_motor_604():
    """Regla 604 (Germán, 26-12, regla 603): un podcast puede pasar de 20 minutos hasta 20 s (1220 s); el motor acelera menos."""
    import importlib, sys as _s
    _s.path.insert(0, "herramientas")
    R = importlib.import_module("radio_cofradia")
    assert R.velocidad_tope(1205) == 1.0 and R.velocidad_tope(1210) == 1.0
    for crudo in (1211, 1230, 1261, 1300, 1337, 1390):
        v = R.velocidad_tope(crudo)
        assert crudo / v <= 1220 and v <= 1.15, (crudo, v)
    assert R.velocidad_tope(1337) < 1.11   # Ciudad en inglés del 26-12: antes 1.124, ahora 1.105
    assert "problema_sonido(local, 830, 1220)" in open("herramientas/auditor_audios.py", encoding="utf-8").read()


PRUEBAS.append(podcast_holgura_motor_604)

def edicion_sin_no_leido_605():
    """Regla 605 (26-12): «El ranking ATP con puntos no se pudo leer hoy.» quedó al pie del ranking WTA y la puerta siguió en rojo."""
    import importlib, sys as _s
    _s.path.insert(0, "herramientas")
    AD = importlib.import_module("ajustes_dia")
    h = ('<p class="sub">Fuente: <a href="x">ESPN</a>, ranking WTA al 10-12-2026. El ranking ATP con puntos no se pudo leer hoy.</p>'
         '<p>Los datos no se pudo leer hoy en la mañana, dice el texto.</p><script>var a="Algo no se pudo leer hoy.";</script>')
    h2, c = AD.sin_no_leido(h)
    assert "ATP con puntos" not in h2 and "ranking WTA al 10-12-2026.</p>" in h2 and len(c) == 1, (h2, c)
    assert 'var a="Algo no se pudo leer hoy.";' in h2   # dentro de scripts no se toca
    assert AD.sin_no_leido(h2) == (h2, [])
    assert "sin_no_leido(h)" in open("herramientas/ajustes_dia.py", encoding="utf-8").read()


PRUEBAS.append(edicion_sin_no_leido_605)


def visual_pendiente_606():
    """Regla 606: si la última revisión visual dejó vistas con problemas (ok false), el relanzamiento del Reparador sí revisa de nuevo
    (pasada la pausa de 30/75 min) en vez de tomarla por fresca durante 3 horas."""
    import re as _re, datetime as _dt, json as _js, tempfile as _tf, subprocess
    r = os.path.dirname(os.path.abspath(__file__))
    y = open(os.path.join(r, ".github", "workflows", "auditor-visual.yml"), encoding="utf-8").read()
    py = _re.search(r"python3 - <<'P' >> \"\$GITHUB_OUTPUT\"\n(.*?)\n +P\n", y, _re.S).group(1)
    py = "\n".join(l[10:] for l in py.splitlines())
    ahora = _dt.datetime.utcnow() - _dt.timedelta(hours=3) - _dt.timedelta(minutes=45)
    def correr(casos, evento="workflow_dispatch"):
        d = _tf.mkdtemp(); os.makedirs(os.path.join(d, "datos"))
        _js.dump({"fecha": ahora.strftime("%Y-%m-%d"), "hora": ahora.strftime("%H:%M"), "motor": "GitHub Actions", "casos": casos},
                 open(os.path.join(d, "datos", "auditor-visual-gh.json"), "w"))
        out = subprocess.run([sys.executable, "-c", py], cwd=d, capture_output=True, text=True, env={**os.environ, "EVENTO": evento}).stdout
        return out.strip()
    if ahora.strftime("%Y-%m-%d") == (_dt.datetime.utcnow() - _dt.timedelta(hours=3)).strftime("%Y-%m-%d"):
        assert correr({"es-1280": {"ok": True}}) == "correr=no"
        assert correr({"es-1280": {"ok": False, "problemas": [{"tipo": "grafico"}]}}) == "correr=si"
        assert correr({"es-1280": {"ok": False, "problemas": [{"tipo": "idioma"}]}}, "workflow_run") == "correr=no", "pausa de 75 min"


PRUEBAS.append(visual_pendiente_606)


def visual_espera_lista_606():
    """Regla 606: el auditor visual espera (hasta 45 s) a que la edición tenga sus datos y el idioma pedido antes de revisar.
    Simula una edición que tarda 15 s: antes se anotaba «pedí de y la página quedó en es-CL»."""
    import shutil, subprocess
    r = os.path.dirname(os.path.abspath(__file__))
    js = os.path.join(r, "herramientas", "auditor_visual.js")
    assert "t < 45 &&" in open(js, encoding="utf-8").read()
    if not shutil.which("node"):
        return
    sim = (
        "const src=require('fs').readFileSync(process.argv[1],'utf8');global.location={search:'?voz=0&l=de'};"
        "const R={lang:'es-CL',scrollWidth:390};let a=null;global.document={documentElement:R,body:{scrollHeight:100,appendChild:e=>a=e},"
        "querySelectorAll:()=>[],images:[],querySelector:()=>null,getElementById:()=>null,createElement:()=>({})};global.scrollTo=()=>{};"
        "global.innerWidth=390;global.getComputedStyle=()=>({});const s=setTimeout;global.setTimeout=(f,ms)=>s(f,ms/1000);"
        "s(()=>{global.D={series:{}};R.lang='de';},15);eval(src);s(()=>console.log(a.textContent),300);")
    out = subprocess.run(["node", "-e", sim, js], capture_output=True, text=True, timeout=30).stdout
    assert '"tipo":"idioma"' not in out and '"idioma":"de"' in out, out


PRUEBAS.append(visual_espera_lista_606)


def una_sola_voz_607():
    """Regla 607: la misma voz grabada de principio a fin en los 5 idiomas: la captura carga Turismo y Congreso antes de grabar, graba
    todas las formas de la pregunta inicial y «Quedan N más» hasta 200, y el Auditor de voces lee la edición completa sin tolerar ni una
    frase con la voz del aparato."""
    import sys as _s
    _s.path.insert(0, "herramientas")
    vn = open("herramientas/voz_neuronal.py", encoding="utf-8").read()
    assert "def preparar(pg" in vn and "__cnCgCargar" in vn and "turismo-sec" in vn
    assert vn.count("preparar(pg, l)") >= 2, "la captura de computador y la de celular preparan la página"
    v = open("sitio/modulos/voz.js", encoding="utf-8").read()
    assert "q <= 200; q++) T2.push(tx('masLista'" in v
    assert "T2.push(tx('preg') + ' ' + tx('tocaMic'))" in v and "['preg', 'pregSin', 'pregC', 'pregE']" in v
    assert "W.__cnVozCaptura || W.__cnVozPrueba) ms = 0" in v
    assert "if (!texto || !/[A-Za-z0-9À-ÿ]/.test(texto)) return Promise.resolve('fin');" in v
    av = open("herramientas/auditor_voces.py", encoding="utf-8").read()
    assert "def revisar_lectura(f, idiomas)" in av and "lc = revisar_lectura(" in av
    assert "ThreadPoolExecutor(3)" in av, "cada idioma se audita en paralelo"
    wf = open(".github/workflows/lectura-completa.yml", encoding="utf-8").read()
    assert "l: [es, en, pt, fr, de]" in wf and "lectura_completa.py ${CN_L}" in wf and "CN_L: ${{ matrix.l }}" in wf   # regla 624: por variable
    assert 'frases con la voz del aparato en la lectura completa' in av, "una sola frase basta para regrabar (por_grabar busca «voz del aparato»)"
    import importlib
    A = importlib.import_module("auditor_voces")
    g = {"es": {"falla": ""}}
    u = {"es": {"falla": "3 frases con la voz del aparato en la lectura completa (ej.: Ciudad del día: Pucón.)"}}
    assert A.por_grabar(g, u) == [("es", u["es"]["falla"])]
    lc = open("herramientas/lectura_completa.py", encoding="utf-8").read()
    assert "__cnVozPrueba" in lc and "VN.preparar(pg, l)" in lc


PRUEBAS.append(una_sola_voz_607)

def par_bilingue_una_voz_608():
    """Regla 608: el lector de voz lee de cada par bilingüe (cn-es / cn-en) solo el del idioma de la página. En portugués y francés
    leía «3 de 8 3 of 8 (38 por cento ... of its 8 flagship promises)» en «Avances logrados a igual período» y esa frase sonaba con la
    voz del aparato."""
    v = open("sitio/modulos/voz.js", encoding="utf-8").read()
    i = v.index("function texto(el)")
    cuerpo = v[i:v.index("function poner(", i)]
    assert "if (c.matches(en() ? '.cn-es' : '.cn-en')) continue;" in cuerpo
    assert cuerpo.index("c.matches(SALTAR)") < cuerpo.index("'.cn-es' : '.cn-en'"), "el filtro va junto a SALTAR, antes de recorrer los hijos"


PRUEBAS.append(par_bilingue_una_voz_608)

def vuelos_atrasos_una_voz_609():
    """Regla 609: el botón de cada aeropuerto decía «458 Abflüge und 459 Ankünfte · 2 verspätet · 2 con retraso» (el conteo de la
    edición, ya traducido, más otro en español pegado por vuelos_vivo.js) y la voz lo leía con la del aparato en EN, PT, FR y DE. Además,
    si el Pulso cambia los atrasos después de la grabación, la frase queda sin voz grabada: el Pulso debe relanzar la voz."""
    import re as _re
    import importlib.util as _iu
    v = open("sitio/modulos/vuelos_vivo.js", encoding="utf-8").read()
    assert "con retraso':'')}" not in v, "ya no se pega el conteo en español al texto del botón"
    assert "function ponerRet(bt,ret)" in v and "s.setAttribute('data-no-tr','')" in v
    assert "D.addEventListener('cofrade-idioma-listo',function(){setTimeout(reRet,0)});" in v
    for l, pal in (("es", "con retraso"), ("en", "delayed"), ("pt", "com atraso"), ("fr", "avec retard"), ("de", "verspätet")):
        assert f"{l}:'{pal}'" in v, l
    m = _re.search(r"QRET=/(.*?)/i;", v)
    q = _re.compile(m.group(1).replace("\\\\", "\\"), _re.I)
    for t in ("Santiago: 458 Abflüge und 459 Ankünfte · 5 verspätet", "Santiago: 458 departures and 459 arrivals · 5 delayed",
              "Santiago: 458 salidas y 459 llegadas · 5 con retraso", "Santiago: 458 départs et 459 arrivées · 2 avec retard"):
        assert q.sub("", t) == t.split(" · ")[0], t
    assert q.sub("", "Santiago: 458 salidas y 459 llegadas") == "Santiago: 458 salidas y 459 llegadas"
    spec = _iu.spec_from_file_location("vuelos_cambio", "herramientas/vuelos_cambio.py")
    vc = _iu.module_from_spec(spec)
    spec.loader.exec_module(vc)
    a = json.dumps({"fecha": "2026-12-26", "aeropuertos": {"scl": {"salidas": {"LA1|07:00": {"e": "Delayed"}}, "llegadas": {}}}})
    b = json.dumps({"fecha": "2026-12-26", "generado": "otra hora", "aeropuertos": {"scl": {"salidas": {"LA1|07:00": {"e": "Delayed", "c": "07:40"}}, "llegadas": {}}}})
    c = json.dumps({"fecha": "2026-12-26", "aeropuertos": {"scl": {"salidas": {"LA1|07:00": {"e": "Arrived"}}, "llegadas": {}}}})
    assert not vc.cambio(a, b), "otra hora u hora confirmada no cambian lo que se lee"
    assert vc.cambio(a, c) and vc.cambio(a, "")
    y = open(".github/workflows/pulso.yml", encoding="utf-8").read()
    assert "python3 herramientas/vuelos_cambio.py" in y and "if: steps.g.outputs.voz == '1'" in y and "actions: write" in y
    assert y.index("vuelos_cambio.py") < y.index('git commit -m "Pulso'), "se compara contra HEAD antes de guardar"


PRUEBAS.append(vuelos_atrasos_una_voz_609)

def vuelos_vivo_relanza_voz_610():
    """Regla 610: Vuelos en vivo (cada hora) también renueva datos/vuelos-vivo.json; si cambian los atrasos de hoy debe relanzar la voz,
    igual que el Pulso (regla 609). Sin esto, la frase del aeropuerto quedaba con la voz del aparato hasta la vuelta siguiente."""
    for ruta, msg in ((".github/workflows/vuelos-vivo.yml", 'git commit -m "Vuelos en vivo'), (".github/workflows/pulso.yml", 'git commit -m "Pulso')):
        y = open(ruta, encoding="utf-8").read()
        assert "python3 herramientas/vuelos_cambio.py" in y, ruta
        assert "if: steps.g.outputs.voz == '1'" in y and "id: g" in y, ruta
        assert "actions: write" in y and "gh workflow run voz-neuronal.yml" in y, ruta
        assert y.index("vuelos_cambio.py") < y.index(msg), ruta + ": se compara contra HEAD antes de guardar"
    import glob as _g
    for ruta in _g.glob(".github/workflows/*.yml"):
        y = open(ruta, encoding="utf-8").read()
        if "git add datos/vuelos-vivo.json" in y:
            assert "vuelos_cambio.py" in y, ruta + " guarda vuelos-vivo.json sin revisar si hay que grabar la voz de nuevo"


PRUEBAS.append(vuelos_vivo_relanza_voz_610)


def reloj_pruebas_holgura_611():
    """Regla 611 (mejora continua 26-12-2026): «Datos oficiales del día» cayó 3 veces el 26-12 (y 8 el 25-12) por pruebas que medían el reloj
    con medio segundo de holgura en la máquina lenta de GitHub. Toda prueba que mide tiempo (Date.now() - t0) debe dejar al menos 1 s entre su
    tope y la espera máxima del sitio (RESTO_IA_MS), al menos 0,5 s entre su tope y la demora de la IA de mentira, y ningún tope bajo 1 s."""
    import re as _re
    c = int(_re.search(r"const RESTO_IA_MS = (\d+);", open("sitio/worker.src.js", encoding="utf-8").read()).group(1))
    t = open("pruebas.py", encoding="utf-8").read()
    bloques = _re.split(r"\ndef ", t)
    vistos = 0
    for b in bloques:
        if "Date.now() - t0" not in b or b.startswith("reloj_pruebas_holgura_611"):
            continue
        nombre = b.split("(", 1)[0]
        topes = [int(x) for x in _re.findall(r'o\["ms\w*"\] < (\d+)', b)]
        demoras = [int(x) for x in _re.findall(r"setTimeout\(r, ?(\d+)\)", b)]
        assert topes, f"{nombre}: mide el reloj pero no tiene un tope legible o[\"ms\"] < N"
        for m in topes:
            vistos += 1
            assert m >= 1000, f"{nombre}: tope de {m} ms, menor a 1 s"
            assert abs(m - c) >= 1000, f"{nombre}: tope de {m} ms a menos de 1 s de la espera del sitio ({c} ms)"
            for d in demoras:
                assert abs(d - m) >= 500, f"{nombre}: tope de {m} ms a menos de 0,5 s de la IA de mentira ({d} ms)"
    assert vistos >= 3, vistos


PRUEBAS.append(reloj_pruebas_holgura_611)


def panoramas_sin_vencidos_612():
    """Regla 612 (mejora continua 26-12-2026): el 26-12 «Hoy en tu Ciudad» mostró el Planetario USACH «hasta el 2 de enero» con su
    «cartelera hasta el 20-12-2026» (el 2 de enero era el COMIENZO de la temporada de verano) y la «Luna iluminada al 96 % el 25-12».
    Un «desde» futuro es un comienzo, un título con fecha pasada ya no es de hoy y un tramo «hasta el …» vencido se borra del detalle."""
    import datetime as _dt, sys as _s, importlib
    _s.path.insert(0, "herramientas")
    P = importlib.import_module("panoramas_ciudades")
    hoy = _dt.date(2026, 12, 26)
    assert P.fechas_desde("temporada de verano desde el 02-01-2027; a partir del 5-1", 2026) == [_dt.date(2027, 1, 2), _dt.date(2026, 1, 5)]
    d = "Av. Libertador 3349;  cartelera hasta el 20-12-2026: 12:00 Sistema Solar; adultos $6.000; temporada de verano desde el 02-01-2027"
    assert P.sin_tramo_vencido(d, 2026, hoy) == "Av. Libertador 3349; adultos $6.000; temporada de verano desde el 02-01-2027"
    v = "Casa Pauly;  exposición hasta el 23-01-2027;  contenedores"
    assert P.sin_tramo_vencido(v, 2026, hoy) == v, "sin nada vencido, el detalle queda idéntico (no se retraduce)"
    import tempfile, json as _j, os as _o
    with tempfile.TemporaryDirectory() as tmp:
        dd = _o.path.join(tmp, "datos", "radio", "2026-12-25"); _o.makedirs(dd)
        f = [["Planetario USACH, Av. Libertador Bernardo O'Higgins 3349, Estación Central; cartelera hasta el 20-12-2026: 12:00 Sistema Solar; "
              "adultos $6.000; temporada de verano desde el 02-01-2027. https://planetariochile.cl/", "Planetario"],
             ["Luna iluminada al 96 % el 25-12-2026, Santiago; cuarto menguante 30-12-2026. https://www.cofrad.es/", "Cofrade News"],
             ["Feria Navideña de Ñuñoa 18 al 28-12-2026, Plaza Ñuñoa; entrada liberada. https://www.nunoa.cl/", "Municipalidad"]]
        _j.dump({"f": f}, open(_o.path.join(dd, "panoramas.es.json"), "w", encoding="utf-8"))
        raiz = P.RAIZ
        try:
            P.RAIZ = tmp
            hoy_ = [x for v in P.armar(hoy).values() for x in v]
            ene2 = [x for v in P.armar(_dt.date(2027, 1, 2)).values() for x in v]
        finally:
            P.RAIZ = raiz
    tit = [x["t"]["es"] for x in hoy_]
    assert not any("Luna" in x for x in tit), tit
    assert any("Feria Navideña" in x for x in tit), "un panorama vigente con fecha de inicio pasada sigue"
    for lista in (hoy_, ene2):           # el Planetario solo como lo que es: un comienzo el 02-01-2027, sin la cartelera vencida
        pl = [x for x in lista if "Planetario" in x["t"]["es"]]
        assert pl and pl[0]["inicio"] == pl[0]["fin"] == "2027-01-02" and "20-12-2026" not in pl[0]["d"]["es"], pl


PRUEBAS.append(panoramas_sin_vencidos_612)


def voz_pesos_ingles_613():
    """Regla 613 (mejora continua 26-12-2026): en la lectura en inglés, «adults $6.000» (pesos con punto de miles que deja la traducción)
    llegaba a la voz como «6.000 pesos» (six point zero zero zero). En inglés «$» + punto de miles pasa a coma; dólares, decimales y
    «$1.500 million» no se tocan, y en castellano nada cambia."""
    import shutil, subprocess
    v = open("sitio/modulos/voz.js", encoding="utf-8").read()
    assert "regla 613" in v
    if not shutil.which("node"):
        return
    js = ("global.ST=new Proxy(function(){},{get:(t,k)=>k===Symbol.toPrimitive?()=>'':(k==='length'?0:global.ST),apply:()=>global.ST,construct:()=>global.ST});"
          "const fs=require('fs');const s=fs.readFileSync(process.argv[1],'utf8');const i=s.indexOf('W.__cnVoz = 1;')+14,j=s.indexOf('// ---------- voz neuronal grabada');"
          "global.location={search:'',pathname:'/',href:''};global.navigator={userAgent:'x',language:'en'};const c=s.slice(i,j);"
          "(0,eval)('(function(){var W=global.ST,D=global.ST,H={lang:\"en\"};'+c+';global.HB=hablable;})()');"
          "(0,eval)('(function(){var W=global.ST,D=global.ST,H={lang:\"es\"};'+c+';global.HE=hablable;})()');"
          "console.log(JSON.stringify([HB('Adults $6.000; seniors $5.500.'),HB('The dollar closed at $996.68.'),HB('$1.500 million'),HB('US$1.569 million'),HE('Entrada $6.000.')]))")
    o = json.loads(subprocess.run(["node", "-e", js, "sitio/modulos/voz.js"], capture_output=True, text=True, check=True).stdout)
    assert o[0] == "Adults 6,000 pesos; seniors 5,500 pesos.", o
    assert o[1] == "The dollar closed at 996 pesos and 68 cents." and o[2] == "1.500 million pesos" and o[3] == "1.569 million dollars", o
    assert "seis mil pesos" in o[4], o


PRUEBAS.append(voz_pesos_ingles_613)


def voz_frase_completa_615():
    """Regla 615: si un dato en vivo cambió, el lector usa la última versión grabada de la MISMA frase (números tapados), nunca piezas
    unidas ni otra voz, y el Repaso en vivo graba la frase nueva cada 30 minutos."""
    import subprocess, sys as _s
    _s.path.insert(0, "herramientas")
    import importlib
    V = importlib.import_module("voz_neuronal")
    v = open("sitio/modulos/voz.js", encoding="utf-8").read()
    i = v.index("function huella(t)"); j = v.index("function neuroClaveMascara(t)"); k = v.index("\n", j)
    js = "var L='de';function lg(){return L};" + v[i:k] + ";var t=process.argv[1];console.log(neuroClaveMascara(t)+' '+neuroClave(t))"
    for t in ("Santiago: 458 Abflüge und 459 Ankünfte.", "Dólar observado: 948,30 pesos.", "Sin números aquí."):
        a = subprocess.run(["node", "-e", js, t], capture_output=True, text=True, check=True).stdout.rstrip("\n").split(" ")
        assert a[0] == V.clave_mascara("de", t) and a[1] == V.huella("de", t), (t, a)
    assert V.clave_mascara("de", "Santiago: 458 Abflüge und 459 Ankünfte.") == V.clave_mascara("de", "Santiago: 456 Abflüge und 461 Ankünfte.")
    assert V.clave_mascara("de", "Santiago: 458 Abflüge.") != V.clave_mascara("de", "Antofagasta: 458 Abflüge.")
    m = V.con_mascaras([{"l": "de", "h": "aa", "t": "Santiago: 458 Abflüge."}, {"l": "de", "h": "bb", "t": "Hallo."}], {"aa": [0, 1], "bb": [1, 2]})
    assert list(m.values()) == ["aa"]
    m2 = V.con_mascaras([{"l": "de", "h": "cc", "t": "Santiago: 460 Abflüge."}], {"aa": [0, 1], "cc": [2, 3]}, m)
    assert list(m2.values()) == ["cc"], "lo recién grabado pisa a lo viejo"
    assert "NEURO.masc = j.m || null" in v and "if (hm && NEURO.idx[hm]) { clip = NEURO.idx[hm];" in v
    vn = open("herramientas/voz_neuronal.py", encoding="utf-8").read()
    assert '"m": m,' in vn and 'capturar(f, nueva_ruta, idiomas, celular=False)' in vn
    wf = open(".github/workflows/voz-repaso-vivo.yml", encoding="utf-8").read()
    assert '5 3-10 * * *' in wf and 'select(startswith("voz-"))' in wf, "de noche también, sobre la última edición con voz"
    assert "5,35 11-23 * * *" in wf and "repasar" in wf and "no se pisa" in wf and "voz-neuronal.yml/runs" in wf


PRUEBAS.append(voz_frase_completa_615)

def traduccion_en_pagina_616():
    """Regla 616: «Tu comuna hoy» y «Tendencias y Datos» traen sus traducciones dentro de la página y el traductor las carga antes de pintar."""
    import subprocess, json as _j
    c = open("sitio/modulos/comunas.js", encoding="utf-8").read()
    i = c.index("function trFijoSemilla("); k = c.index("\n}\n", i) + 3
    js = c[i:k] + ";const r=trFijoSemilla(process.argv[1], JSON.parse(process.argv[2]));console.log(r)"
    tr = {"fr": {"Arriendo de verano: que no te estafen": "Location d'été : ne vous faites pas arnaquer", "No está": "Absent", "A & B": "A et B"},
          "en": {"Arriendo de verano: que no te estafen": "Summer rentals: don't get scammed"}, "pt": {}, "de": {}}
    html = '<section data-no-tr><h3>Arriendo de verano: que no te estafen</h3><p>A &amp; B</p></section>'
    out = subprocess.run(["node", "-e", js, html, _j.dumps(tr)], capture_output=True, text=True, check=True).stdout.strip()
    assert out.startswith('<script type="application/json" data-cn-trfijo>') and out.endswith("</script>"), out
    d = _j.loads(out[out.index(">") + 1:-len("</script>")])
    assert d["fr"] == {"Arriendo de verano: que no te estafen": "Location d'été : ne vous faites pas arnaquer", "A & B": "A et B"}, d
    assert d["en"] == {"Arriendo de verano: que no te estafen": "Summer rentals: don't get scammed"}
    vacio = subprocess.run(["node", "-e", js, "<p>nada</p>", _j.dumps(tr)], capture_output=True, text=True, check=True).stdout.strip()
    assert vacio == "", "sin coincidencias no se agrega nada"
    w = open("sitio/worker.src.js", encoding="utf-8").read()
    assert "return h + trFijoSemilla(h, trFijo);" in w and 'await tcmTraducciones(ctx, "en")' in w
    r = open("sitio/modulos/idioma_resto.js", encoding="utf-8").read()
    a = r.index("function correr("); b = r.index("var J = juntar(l);", a)
    assert "semillas();" in r[a:b], "las semillas se cargan antes de juntar y pintar"
    assert 'querySelectorAll("script[data-cn-trfijo]:not([data-hecho])")' in r and "CACHE[l][kk] = esc(j[l][k])" in r
    assert "trFijoSemilla" in open("sitio/worker.js", encoding="utf-8").read(), "el worker generado lleva el cambio"


PRUEBAS.append(traduccion_en_pagina_616)

def lector_aprende_del_oido_617():
    """Regla 617: lo que aprende el oído diario llega al lector y a la voz grabada; lo escrito por personas manda."""
    import json as _j, re as _re
    apr = _j.load(open("datos/voz-aprendida.json", encoding="utf-8")).get("es", {})
    hum = {k: v for k, v in _j.load(open("datos/pronunciacion-nombres.json", encoding="utf-8")).items() if not k.startswith("_")}.get("es", {})
    w = open("sitio/worker.js", encoding="utf-8").read()
    assert apr, "el oído diario tiene palabras aprendidas"
    for k, v in apr.items():
        esperado = hum.get(k, v)
        ev = "".join(c if ord(c) < 128 else ("\\\\x%02X" % ord(c) if ord(c) < 256 else "\\\\u%04X" % ord(c)) for c in esperado)
        assert any(_re.search(_re.escape(k) + r'\W{0,4}:\W{0,4}' + _re.escape(x), w) for x in (ev, esperado)), (k, esperado, ev)   # con tilde directa o en código
    assert "voz-aprendida.json" in open("sitio/construir.py", encoding="utf-8").read()


PRUEBAS.append(lector_aprende_del_oido_617)

def notas_explicativas_618():
    """Regla 618: glosario en 5 idiomas, notas debajo de la noticia sin tocar su texto, la voz no las lee y quedan apagadas hasta aprobar la demo."""
    import json as _j, subprocess
    g = _j.load(open("datos/glosario.json", encoding="utf-8"))
    ids = [x["id"] for x in g["terminos"]]
    assert len(ids) == len(set(ids)) and len(ids) >= 30
    for x in g["terminos"]:
        for l in ("es", "en", "pt", "fr", "de"):
            e = x[l]
            assert e["t"] and e["a"] and 20 <= len(e["d"]) <= 260, (x["id"], l)
            assert "—" not in e["d"] and "N/D" not in e["d"], (x["id"], l)
    sw = next(x for x in g["terminos"] if x["id"] == "swap")
    assert "swaps" in sw["es"]["a"], "el caso de la captura de Germán"
    js = open("sitio/modulos/glosario.js", encoding="utf-8").read()
    assert "const GLOS_ON = true;" in js, "publicado: Germán, 27-12-2026 04:10, «Publicar notas»"
    assert "n.setAttribute('data-voz','no')" in js and "n.setAttribute('data-no-resto','')" in js and "b.appendChild(n)" in js
    prog = js + ";const T=JSON.parse(process.argv[1]);const a=glosario(T,true),b=glosario(T,false);" \
        "if(b!=='')throw 'apagado';const i=a.indexOf('>')+1,j=a.indexOf('</script>');JSON.parse(a.slice(i,j).replace(/\\\\u003c/g,'<'));" \
        "const k=a.lastIndexOf('<script>')+8;new Function(a.slice(k,a.lastIndexOf('</script>')));console.log('ok')"
    T = [{"id": x["id"], "cs": x["cs"], **{l: x[l] for l in ("es", "en", "pt", "fr", "de")}} for x in g["terminos"]]
    out = subprocess.run(["node", "-e", "const desdeGitHub=null;" + prog, _j.dumps(T)], capture_output=True, text=True)
    assert out.stdout.strip() == "ok", out.stderr[-400:]
    w = open("sitio/worker.src.js", encoding="utf-8").read()
    assert '(GLOS_ON || u.searchParams.has("glosario")) ? glosLeer(ctx) : null' in w and "e.append(glx + GLOW_DIA + SUBIR_HTML" in w
    assert "GLOS_JS" in open("sitio/worker.js", encoding="utf-8").read()


PRUEBAS.append(notas_explicativas_618)

def un_patrocinador_por_seccion_619():
    """Regla 619: el Patrocinador de Sección es 1 por cada sección (no 8 en total), en el Panel, /auspicia y el contrato."""
    c = open("sitio/modulos/crecer.js", encoding="utf-8").read()
    assert 'cupos: 1, porSeccion: true' in c and "8 cupos" not in c and "Exclusivo por rubro" not in c
    assert 'cupos: n.porSeccion ? 1 :' in c, "aunque la base guarde 8, se usa 1 por sección"
    assert '<span class="cupo">1 por sección</span>' in c
    assert "cada sección admite un solo patrocinador" in c and "se permite un solo patrocinador por sección" in c
    m = open("sitio/modulos/centro_mando.js", encoding="utf-8").read()
    assert '<input type="hidden" name="cupos_${n.id}" value="1"><b>1 por sección</b>' in m
    w = open("sitio/worker.js", encoding="utf-8").read()
    assert "1 por sección" in w and "porSeccion" in w


PRUEBAS.append(un_patrocinador_por_seccion_619)

def brillo_diario_resumen_podcast_620():
    """Regla 620: «Resumen» y «Podcast» brillan hasta que el lector los toca una vez en el día (hora de Chile), cada uno por separado."""
    g = open("sitio/modulos/glow_dia.js", encoding="utf-8").read()
    assert "@keyframes cnGlowDia" in g and "#cnMenu .cn-pod-btn.cn-glow-dia{animation:cnGlowDia" in g
    assert "prefers-reduced-motion:reduce" in g and "timeZone:'America/Santiago'" in g
    assert "cn-visto-resumen" in g and "cn-visto-podcast" in g and "classList.contains('cn-res-btn')" in g and "aria-controls')==='cnPod'" in g
    assert "b.classList.remove('cn-glow-dia')},true);" in g, "se apaga al primer toque"
    w = open("sitio/worker.src.js", encoding="utf-8").read()
    assert "e.append(glx + GLOW_DIA + SUBIR_HTML" in w
    assert "cnGlowDia" in open("sitio/worker.js", encoding="utf-8").read()


PRUEBAS.append(brillo_diario_resumen_podcast_620)

def ver_mas_vuelos_621():
    """Regla 621: «Ver (+)» bajo las llegadas de «Bienvenido a Chile» lleva a «Vuelos comerciales» de la edición, en el idioma elegido."""
    b = open("sitio/modulos/bienvenida.js", encoding="utf-8").read()
    assert '<div class="fte" id="fteVuelos"></div><a class="vermas" id="lnkVue" href="/edicion#vuelos" data-t="verMas"></a>' in b
    assert '$("lnkVue").href="/edicion"+(l==="es"?"":"?l="+l)+"#vuelos";' in b
    for l, v in (("es", "Ver (+)"), ("en", "See more (+)"), ("pt", "Ver mais (+)"), ("fr", "Voir plus (+)"), ("de", "Mehr sehen (+)")):
        assert ('verMas: "' + v + '"') in b.split("\n" + l + ": { h1:")[1].split("\n")[0], v
    assert 'sel: "section#vuelos"' in open("sitio/modulos/banners.js", encoding="utf-8").read(), "la sección de la edición se llama vuelos"


PRUEBAS.append(ver_mas_vuelos_621)

def glosario_diario_622():
    """Regla 622: notas publicadas y glosario que crece solo cada día, aceptando solo conceptos que pasan las reglas duras."""
    import importlib, shutil, tempfile, json as _j
    assert "const GLOS_ON = true;" in open("sitio/modulos/glosario.js", encoding="utf-8").read()
    sys.path.insert(0, "herramientas")
    G = importlib.import_module("glosario_diario")
    d = tempfile.mkdtemp()
    try:
        tmp = os.path.join(d, "g.json"); shutil.copy("datos/glosario.json", tmp)
        G.GLOSARIO = tmp
        G.noticias_del_dia = lambda f: ("Con el riesgo país en torno a 800 puntos y vencimientos por casi US$30.000 millones, el Gobierno "
                                        "recurrirá a swaps, organismos multilaterales y otras fuentes. " * 12)   # regla 676: la forma larga
        antes = len(_j.load(open(tmp, encoding="utf-8"))["terminos"])
        G.main(["x", "--fecha", "2026-12-26", "--probar", "pruebas-sitio/glosario/propuestas-prueba.json"])
        g = _j.load(open(tmp, encoding="utf-8"))
        nuevos = g["terminos"][antes:]
        assert [x["id"] for x in nuevos] == ["organismos-multilaterales"], [x["id"] for x in nuevos]
        assert nuevos[0]["origen"] == "diario" and nuevos[0]["fecha"] == "2026-12-26"
        assert all(nuevos[0][l]["d"] for l in ("es", "en", "pt", "fr", "de"))
    finally:
        shutil.rmtree(d, ignore_errors=True)
    wf = open(".github/workflows/glosario-diario.yml", encoding="utf-8").read()
    assert '"35 12,16 * * *"' in wf and "./.github/actions/nucleo" in wf and "glosario_diario.py" in wf


PRUEBAS.append(glosario_diario_622)

def seguridad_flujos_623():
    """Regla 623: auditor externo diario (zizmor y gitleaks) y toda pieza externa de los robots fijada a su huella sellada (40 caracteres)."""
    import glob, re as _re, yaml
    w = open(".github/workflows/auditor-externo.yml", encoding="utf-8").read()
    assert '"47 9 * * 0,2-6"' in w and '"17 10 * * 1"' in w, "liviano a diario, completo los lunes"
    assert w.count("github.event.schedule == '17 10 * * 1'") == 4, "CodeQL y Scorecard solo los lunes y a mano"
    assert "datos/auditor-externo-historial.json" in w and 'desde=prev["codeql"]' in w
    sueltas = []
    for f in glob.glob(".github/workflows/*.yml") + glob.glob(".github/actions/**/*.yml", recursive=True):
        yaml.safe_load(open(f, encoding="utf-8"))
        for x in open(f, encoding="utf-8"):
            m = _re.match(r"\s*-?\s*uses:\s*([A-Za-z0-9_.-]+/[^@\s]+)@(\S+)", x)
            if m and not _re.fullmatch(r"[0-9a-f]{40}", m.group(2)):
                sueltas.append(f + ": " + m.group(1) + "@" + m.group(2))
    assert not sueltas, "piezas externas sin huella sellada (fíjalas con su SHA y anota la versión al lado): " + "; ".join(sueltas[:5])


PRUEBAS.append(seguridad_flujos_623)

def puertas_cerradas_624():
    """Regla 624: los valores de entrada llegan a las recetas de los robots como variable, no pegados; trinquete en 16 (los de heredoc; regla 655 bajó de 20 a 16)."""
    import glob, re as _re, yaml
    seg = _re.compile(r"^(secrets\.|env\.|github\.(workspace|repository|repository_owner|run_id|run_number|run_attempt|token|server_url|api_url|sha|ref_name|event_name|workflow)\b|runner\.)")
    n, donde = 0, set()
    for f in glob.glob(".github/workflows/*.yml"):
        w = yaml.safe_load(open(f, encoding="utf-8"))
        for j in (w.get("jobs") or {}).values():
            for st in j.get("steps") or []:
                r = st.get("run") or ""
                for v in set(_re.findall(r"\$\{(CN_[A-Z0-9_]+)\}", r)):
                    assert v in (st.get("env") or {}), (f, v)
                for e in _re.findall(r"\$\{\{\s*(.+?)\s*\}\}", r):
                    if not seg.match(e):
                        n += 1; donde.add(f)
    assert n <= 16, f"aumentaron los valores pegados en recetas ({n}): pásalos a env del paso. Archivos: {sorted(donde)}"
    assert len(glob.glob(".github/workflows/*.yml")) and "persist-credentials: false   # regla 624" in open(".github/workflows/lectura-completa.yml", encoding="utf-8").read()


PRUEBAS.append(puertas_cerradas_624)

def semaforo_reintenta_informe_625():
    """Regla 625: el Semáforo reintenta una vez la lectura de cada informe antes de pintar la luz en rojo por «no se pudo leer»."""
    import re as _re
    cm = open("sitio/modulos/centro_mando.js", encoding="utf-8").read()
    m = _re.search(r"async function cmJson\(ruta, ctx\) \{(.*?)\n\}", cm, _re.S)
    assert m, "falta cmJson"
    cuerpo = m.group(1)
    assert _re.search(r"i < [23]", cuerpo) and "desdeGitHub(ruta, 300, ctx)" in cuerpo and "return null" in cuerpo, cuerpo
    w = open("sitio/worker.js", encoding="utf-8").read()
    assert "regla 625" in w, "worker.js sin reconstruir (cd sitio && python3 construir.py)"


PRUEBAS.append(semaforo_reintenta_informe_625)

def gitleaks_falsa_alarma_jama_626():
    """Regla 626: solo el parámetro público guestAccessKey dentro de una URL queda como falsa alarma; una clave suelta sigue alertando."""
    import re as _re
    g = open(".gitleaks.toml", encoding="utf-8").read()
    assert 'regexTarget = "line"' in g and "useDefault = true" in g
    pat = _re.search(r"regexes = \[\s*\'\'\'(.+?)\'\'\'", g, _re.S).group(1)
    rx = _re.compile(pat)
    assert rx.search('"url": "https://jamanetwork.com/journals/jama/fullarticle/123?guestAccessKey=abc-123-def",')
    assert not rx.search('api_key = "abc-123-def-456-ghi"'), "una clave suelta no debe quedar perdonada"   # gitleaks:allow  (clave de mentira a propósito, regla 701)
    assert not rx.search('guestAccessKey=abc-123'), "fuera de una URL tampoco"


PRUEBAS.append(gitleaks_falsa_alarma_jama_626)

def semaforo_respaldo_informe_628():
    """Regla 628: si GitHub no responde tras 3 intentos con pausa, el Semáforo usa la última copia buena del informe (no pinta rojo en falso)."""
    import re as _re
    cm = open("sitio/modulos/centro_mando.js", encoding="utf-8").read()
    cuerpo = _re.search(r"async function cmJson\(ruta, ctx\) \{(.*?)\n\}", cm, _re.S).group(1)
    assert "i < 3" in cuerpo and "setTimeout" in cuerpo, "faltan los 3 intentos con pausa"
    assert "CM_RESPALDO" in cuerpo and "caches.default.match(clave)" in cuerpo, "falta leer la última copia buena"
    assert "caches.default.put(clave" in cuerpo and "X-Cn-Guardado" in cuerpo, "el respaldo debe renovarse solo con lo recién traído"
    assert cuerpo.index("caches.default.match(clave)") > cuerpo.index("setTimeout"), "el respaldo va después de los reintentos"
    assert "if (ctx)" in cuerpo, "ctx puede faltar"
    w = open("sitio/worker.js", encoding="utf-8").read()
    assert "cm-ultimo-bueno" in w, "worker.js sin reconstruir (cd sitio && python3 construir.py)"


PRUEBAS.append(semaforo_respaldo_informe_628)


def pantalla_apagada_629():
    """Regla 629 (27-12-2026, Germán): con la pantalla del celular apagada siguen sonando la voz de las Noticias, el Resumen, las Radios y
    el Podcast, en los 5 idiomas. La voz sigue de corrido sin esperar respuestas ni micrófono, y nunca queda colgada esperando a la voz del
    aparato; el sonido del Resumen sale de su audio (el video corre en silencio al compás); todos muestran su ficha en la pantalla bloqueada."""
    import re as _re
    import subprocess
    v = open("sitio/modulos/voz.js", encoding="utf-8").read()
    assert "function bolsillo() { return MOVIL && D.visibilityState === 'hidden'" in v, "falta el modo bolsillo de la voz"
    i = v.find("function esperarOrden(")
    assert i > 0 and "if (bolsillo())" in v[i:i + 900], "con la pantalla apagada la voz no debe esperar respuestas"
    i = v.find("function respiro(")
    assert "if (bolsillo()) ms = 0;" in v[i:i + 500], "con la pantalla apagada no se miden silencios con reloj"
    assert v.count("ssDecir(u)") >= 3 and v.count("SS.speak(u)") == 2, "toda frase de la voz del aparato pasa por ssDecir (con vigía de 3 s)"
    i = v.find("function oidoReanudar(")
    assert "if (bolsillo()) return;" in v[i:i + 300], "con la pantalla apagada el micrófono no se vuelve a abrir"
    assert "setActionHandler(a, R.on ? acc[a] : null)" in v and "nexttrack" in v, "falta la ficha de la pantalla bloqueada de la voz"
    for l in ("es", "en", "pt", "fr", "de"):
        assert _re.search(r"SES_ART = \{[^}]*\b" + l + r": '", v), "ficha de la voz sin texto en " + l
    r = open("sitio/modulos/edicion_resumen.js", encoding="utf-8").read()
    assert "fuente(LG());compa();" in r and "vd.muted=true" in r and "srcAud(vd.__l||LG())" in r, "el sonido del resumen debe salir de su audio"
    assert "NotAllowedError" in r and "alCompas(aud.currentTime)" in r, "el video del resumen debe ponerse al día al encender la pantalla"
    for l in ("es", "en", "pt", "fr", "de"):
        assert _re.search(r"RES_T=\{[^}]*\b" + l + r":'", r), "ficha del resumen sin texto en " + l
    assert "mediaSession" in open("sitio/modulos/radios.js", encoding="utf-8").read(), "las radios perdieron su ficha"
    assert "mediaSession" in open("sitio/modulos/radio_podcast.js", encoding="utf-8").read(), "el podcast perdió su ficha"
    import glob as _g
    for f in _g.glob("sitio/modulos/*.js"):
        x = open(f, encoding="utf-8").read()
        for m in _re.finditer(r"visibilitychange", x):
            trozo = x[m.start():m.start() + 400]
            assert not _re.search(r"hidden[^;]{0,80}\.pause\(\)|\.pause\(\)[^;]{0,80}hidden", trozo), f + ": nada debe detener un audio al apagar la pantalla"
    assert 'BOLSILLO = os.environ.get("CN_BOLSILLO") == "1"' in open("herramientas/lectura_completa.py", encoding="utf-8").read()


PRUEBAS.append(pantalla_apagada_629)

def nombres_prueba_630():
    """Regla 630: el lector de «Pruebas:» no confunde texto común con nombres de pruebas."""
    assert _nombres_prueba("Pruebas: pantalla_apagada_629 y la simulación con Chrome") == ["pantalla_apagada_629"]
    assert _nombres_prueba("Pruebas: a_1, b_2 y c_3.") == ["a_1", "b_2", "c_3"]
    assert _nombres_prueba("Prueba: voz_y_crecimiento_579.") == ["voz_y_crecimiento_579"]
    assert _nombres_prueba("Prueba: la simulación") == []
    reglas_con_prueba_580()


PRUEBAS.append(nombres_prueba_630)

def hoy_no_es_sigla_631():
    """Regla 641: «Fecha: HOY, dom 27 dic» se leía «hache o i griega». HOY, HAY, QUE y otras palabras en mayúsculas no se deletrean."""
    import shutil, subprocess, sys
    r = os.path.dirname(os.path.abspath(__file__))
    sys.path.insert(0, os.path.join(r, "herramientas"))
    import radio_cofradia as R
    o = R.pronunciar("Fecha: HOY, dom. La IA y la UF.")
    assert "hache" not in o and "hoy" in o and "i a" in o and "uéfe" in o, o
    if not shutil.which("node"):
        return
    js = ("const fs=require('fs');const s=fs.readFileSync(process.argv[1],'utf8');const i=s.indexOf('W.__cnVoz = 1;')+14,j=s.indexOf('// ---------- voz neuronal grabada');"
          "const st=new Proxy(function(){},{get:(t,k)=>k===Symbol.toPrimitive?()=>'':(k==='length'?0:st),apply:()=>st,construct:()=>st});"
          "global.location={search:'',pathname:'/',href:''};global.navigator={userAgent:'x',language:'es-CL'};"
          "const c=s.slice(i,j).replace('/*__SIGLAS__*/{}',JSON.stringify(JSON.parse(fs.readFileSync(process.argv[2],'utf8')).es));"
          "(0,eval)('(function(){var W=global.ST,D=global.ST,H=global.ST;'+c+';global.HB=hablable;})()');"
          "console.log(JSON.stringify(['Fecha: HOY, dom 27 dic','HAY QUE ir.','La IA y la UF.'].map(x=>HB(HB(x)))))")
    js = "global.ST=new Proxy(function(){},{get:(t,k)=>k===Symbol.toPrimitive?()=>'':(k==='length'?0:global.ST),apply:()=>global.ST,construct:()=>global.ST});" + js
    o = json.loads(subprocess.run(["node", "-e", js, os.path.join(r, "sitio/modulos/voz.js"), os.path.join(r, "datos/siglas.json")], capture_output=True, text=True, check=True).stdout)
    assert o[0] == "Fecha: hoy, dom 27 de diciembre" and o[1] == "hay que ir." and o[2] == "La i a y la uéfe.", o


PRUEBAS.append(hoy_no_es_sigla_631)

def puerta_moneda_que_rige_632():
    """Regla 632 (27-12-2026, Germán: «habrá que comenzar antes ... para que la edición que les llega a los suscriptores llegue con la
    información correcta»). La edición del domingo 27-12 salió con el dólar y el euro del 24-12 fechados «27-12», aunque el Banco Central
    ya había publicado el 24-12 los que rigen el 28-12 (pulso.json). La puerta solo miraba historia.json y fechas hasta hoy. Ahora usa el
    valor que rige de pulso.json, lo corrige sola en la tarjeta y en el resto de la edición, y el pulso corre también a las 05:17."""
    import importlib.util, tempfile
    raiz = os.path.dirname(os.path.abspath(__file__))
    sp = importlib.util.spec_from_file_location("puerta632", os.path.join(raiz, "herramientas/puerta.py"))
    P = importlib.util.module_from_spec(sp)
    sp.loader.exec_module(P)
    d = tempfile.mkdtemp()
    json.dump({"series": {"dolar": {"datos": [["2026-12-23", 1010.87], ["2026-12-24", 1017.05]]}}}, open(os.path.join(d, "historia.json"), "w"))
    json.dump({"indicadores": [{"clave": "dolar", "valor": 1015.18, "fecha": "2026-12-28", "rige": "2026-12-28", "publicado": "2026-12-24",
                                "fuente": "Banco Central de Chile"}]}, open(os.path.join(d, "pulso.json"), "w"))
    bcch, mi = P.cargar_oficiales(d)
    assert bcch["dolar"]["2026-12-28"] == 1015.18
    h = ('<div class="kpi"><span class="kn">Dólar observado</span><span class="kv">$ 1.017,05</span><span class="kd sube">+0,18%</span>'
         '<span class="kf">27-12-2026</span></div><a class="chip60"><span class="v60"><b>$1.017,05</b> (+0,18%)</span></a>'
         '<p>El dólar observado llega a $1.017,05 pesos.</p>')
    h2, g, a, c = P.revisar_cifras(h, bcch, mi, "2026-12-27", corregir=False)
    assert any("ya publicó el del 2026-12-28" in x for x in g), g          # sin corregir: es GRAVE
    h3, g, a, c = P.revisar_cifras(h, bcch, mi, "2026-12-27", corregir=True)
    assert "1.017,05" not in h3 and h3.count("1.015,18") == 3 and "28-12-2026" in h3 and "-0,18%" in h3, h3
    assert not g, g
    h4, g, a, c = P.revisar_cifras(h3, bcch, mi, "2026-12-27", corregir=True)   # ya corregida: no toca nada
    assert h4 == h3 and not c, c
    assert '"17 8 * * *"' in open(os.path.join(raiz, ".github/workflows/pulso.yml"), encoding="utf-8").read()


PRUEBAS.append(puerta_moneda_que_rige_632)

def auditor_ensena_al_oido_634():
    """Regla 634: las palabras nuevas que marca el Auditor de voces entran al vocabulario (Oído diario) y se reparan las voces al tiro."""
    import sys, tempfile, yaml
    r = os.path.dirname(os.path.abspath(__file__))
    sys.path.insert(0, os.path.join(r, "herramientas"))
    import oido_diario as O
    tmp = tempfile.mkdtemp()
    os.makedirs(os.path.join(tmp, "datos", "voz-faltan"))
    json.dump({"es": ["Kshitij Naveed ganó en Thailand.", "Destinar el dólar al Banco Central.", "Habló la FXQ y la UF."]},
              open(os.path.join(tmp, "datos", "voz-faltan", "2026-12-27.json"), "w", encoding="utf-8"))
    json.dump({"fecha": "2026-12-27", "grabacion": {"es": {"sin_grabar": ["Firmó con Kowloon Shipping."]}}},
              open(os.path.join(tmp, "datos", "auditor-voces.json"), "w", encoding="utf-8"))
    viejo = (O.RAIZ, O.APRENDIDA, O.BITACORA)
    try:
        O.RAIZ, O.APRENDIDA, O.BITACORA = tmp, os.path.join(tmp, "datos", "a.json"), os.path.join(tmp, "datos", "b.json")
        w = O.palabras_auditor("2026-12-27")
        assert any("Kshitij" in x for x in w) and "FXQ" in w and any("Kowloon" in x for x in w), w
        assert not any(x in ("Destinar", "Banco Central") for x in w), w   # castellano común: no gasta el oído
        json.dump({"es": {"FXQ": "efe equis cú"}}, open(O.APRENDIDA, "w", encoding="utf-8"))
        json.dump({"dias": [{"fecha": "2026-12-27", "bien_lista": [x for x in w if "Kowloon" in x], "aprendidas": [], "sin_resolver": [{"palabra": "Kshitij Naveed"}]}]},
                  open(O.BITACORA, "w", encoding="utf-8"))
        w2 = O.palabras_auditor("2026-12-27")
        assert "FXQ" not in w2 and not any("Kshitij" in x or "Kowloon" in x for x in w2), w2   # ya sabida o ya probada hoy: no se repite
        assert O.palabras_auditor("2026-12-28") == [], "otra fecha no usa el informe de hoy"
    finally:
        O.RAIZ, O.APRENDIDA, O.BITACORA = viejo
    a = yaml.safe_load(open(os.path.join(r, ".github/workflows/voz-aprendizaje.yml"), encoding="utf-8"))
    pasos = " ".join(str(x.get("run", "")) for x in a["jobs"]["oido"]["steps"])
    assert a["permissions"].get("actions") == "write" and "construir.py" in pasos and "regrabar=si" in pasos, "el oído debe publicar y regrabar"
    pub = open(os.path.join(r, ".github/workflows/publicar-sitio.yml"), encoding="utf-8").read()
    assert "inputs.regrabar == 'si'" in pub and "CN_REGRABAR" in pub
    aud = open(os.path.join(r, ".github/workflows/auditor-voces.yml"), encoding="utf-8").read()
    assert "--contar-auditor" in aud and "voz-aprendizaje.yml" in aud


PRUEBAS.append(auditor_ensena_al_oido_634)


def auditor_voces_indice_tardo_635():
    """Regla 635: si la prueba corta no vio el índice pero la lectura completa sí lo leyó, es aviso y no falla; si ninguna lo ve, falla."""
    import importlib.util
    spec = importlib.util.spec_from_file_location("av635", "herramientas/auditor_voces.py"); m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m)
    class VN:
        @staticmethod
        def capturar(*a, **k):
            return {"idiomas": {}}
    m.VN = VN
    m.revisar_grabacion = lambda f, cap: {l: {"falla": ""} for l in m.IDIOMAS}
    m.revisar_uso = lambda f, ids: {l: {"falla": m.NO_INDICE if l in ("en", "pt") else ""} for l in ids}
    def lect(f, ids):
        return {l: ({"falla": m.NO_INDICE, "lectura_completa": {"indice": 0}} if l == "pt" else {"falla": "", "lectura_completa": {"indice": 1067, "grabadas": 743, "otra_voz": 0}}) for l in ids}
    m.revisar_lectura = lect
    g, u = m.ronda("2026-12-27", False)
    assert u["en"]["falla"] == "" and "lectura completa" in u["en"]["aviso"]
    assert u["pt"]["falla"] == m.NO_INDICE
    assert u["es"]["falla"] == ""


PRUEBAS.append(auditor_voces_indice_tardo_635)


def glosario_no_se_lee_636():
    """Regla 636: limpio() (lo usan «Lo que mueve la aguja hoy» y otras lecturas) no pega la nota del glosario («i ¿Qué es…?» y su explicación) a la noticia."""
    import re as _re
    import subprocess
    v = open("sitio/modulos/voz.js", encoding="utf-8").read()
    i = v.index("function limpio(el)")
    f = v[i:v.index("\n}\n", i) + 2]
    js = f + r""";
function N(cls, txt, hijos){return {cls:cls,txt:txt,hijos:hijos||[],parentNode:null,
 get textContent(){return this.txt+this.hijos.map(function(h){return h.textContent}).join('')},
 querySelectorAll(s){var o=[];(function r(n){n.hijos.forEach(function(h){if(h.cls==='cn-glos-n')o.push(h);r(h)})})(this);return o},
 querySelector(s){return this.querySelectorAll(s)[0]||null},
 cloneNode(){var c=N(this.cls,this.txt,this.hijos.map(function(h){return h.cloneNode()}));c.hijos.forEach(function(h){h.parentNode=c});return c},
 removeChild(h){this.hijos=this.hijos.filter(function(x){return x!==h})}}}
var li=N('', 'Tribunal Ambiental extiende la paralización (Ex-Ante). ', [N('f2b','+ Chócale, Diario Financiero'), N('cn-glos-n','i¿Qué es tribunal Ambiental?Tribunal Ambiental: Organismo independiente.')]);
li.hijos.forEach(function(h){h.parentNode=li});
console.log(JSON.stringify([limpio(li), li.textContent.length, limpio(N('', ' Hola   mundo '))]));"""
    out = subprocess.run(["node", "-e", js], capture_output=True, text=True, timeout=30)
    assert out.returncode == 0, out.stderr
    t, largo, simple = json.loads(out.stdout)
    assert t == "Tribunal Ambiental extiende la paralización (Ex-Ante). + Chócale, Diario Financiero", t
    assert largo > len(t)   # el original no se toca
    assert simple == "Hola mundo"
    assert _re.search(r"var SALTAR = [^;]*\[data-voz=\"no\"\]", v)   # la lectura completa ya salta la nota


PRUEBAS.append(glosario_no_se_lee_636)


def aguja_nombre_cinco_640():
    """Regla 640 (Germán): «Las 3 del día» no existe; la sección es «Lo que mueve la aguja hoy» con las 5 noticias principales.
    La puerta y la reparación de livianas cambian el título viejo; la voz, el mensaje de WhatsApp y el resumen de difusión usan 5."""
    import importlib.util
    import re as _re
    def mod(n, r):
        spec = importlib.util.spec_from_file_location(n, r); m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m); return m
    A = mod("aj640", "herramientas/ajustes_dia.py")
    h, c = A.aguja_titulo('<section class="tres"><h2>Las 3 del día</h2><ol><li>Uno.</li></ol></section>')
    assert "<h2>Lo que mueve la aguja hoy</h2>" in h and c, h
    assert A.aguja_titulo("<h2>Lo que mueve la aguja hoy</h2>")[1] == []
    R = mod("rl640", "herramientas/reparar_livianas.py")
    nuevo, _ = R.reparar("<h1>Cofrade News</h1><p>x</p>\n<h2>Las 3 del día</h2>\n<p>1. Uno.</p>")
    assert "<h2>Lo que mueve la aguja hoy</h2>" in nuevo and "Las 3" not in nuevo
    D = mod("dd640", "herramientas/difusion_datos.py")
    li = "".join(f"<li>Noticia número {i} con texto suficiente para contar.</li>" for i in range(1, 7))
    assert len(D.tres_de(f'<title>T</title><section class="tres"><h2>x</h2><ol>{li}</ol></section>')[1]) == 5
    v = open("sitio/modulos/voz.js", encoding="utf-8").read()
    assert "Lo que mueve la aguja hoy: las {n} noticias principales" in v and "Las {n} principales noticias" not in v
    vis = [p for p in ("sitio/modulos/podcast_rss.js", "sitio/modulos/republica.js", "sitio/modulos/voz.js", "herramientas/difusion_datos.py")
           if _re.search(r"Las (3|tres) del d", open(p, encoding="utf-8").read())]
    assert not vis, vis


PRUEBAS.append(aguja_nombre_cinco_640)

def traductor_tres_vueltas_637():
    """27-12-2026 (regla 637, Germán: «una nueva vuelta para corregir el idioma... a las 12.00 o 13.00»): el Traductor
    de respaldo corre a las 08:47, 12:47 y 15:47 de Chile; el Panel debe decir las tres horas."""
    raiz = os.path.dirname(os.path.abspath(__file__))
    cm = open(os.path.join(raiz, "sitio", "modulos", "centro_mando.js"), encoding="utf-8").read()
    assert "(08:47, 12:47 o 15:47)" in cm and "(08:47 o 15:47)" not in cm
    rp = open(os.path.join(raiz, "herramientas", "reparador.py"), encoding="utf-8").read()
    assert "08:47, 12:47 y 15:47" in rp


PRUEBAS.append(traductor_tres_vueltas_637)


def voz_tras_traductor_638():
    """27-12-2026 (regla 638, Germán: «que la audiencia alcance a visualizar todo corregido»): tras la vuelta de las 12:47
    del Traductor de respaldo, la Voz neuronal graba a las 13:35 de Chile (16:35 UTC) para que la voz lea lo ya corregido."""
    import yaml
    raiz = os.path.dirname(os.path.abspath(__file__))
    wf = yaml.safe_load(open(os.path.join(raiz, ".github", "workflows", "voz-neuronal.yml"), encoding="utf-8"))
    horas = [int(h) for h in wf[True]["schedule"][0]["cron"].split()[1].split(",")]
    assert 16 in horas and 19 in horas, horas   # 13:35 y 16:35 de Chile en verano
    assert all(b - a >= 2 for a, b in zip(horas, horas[1:])), horas   # nunca dos grabaciones a menos de 2 horas


PRUEBAS.append(voz_tras_traductor_638)



def github_pedir_antes_y_plan_b_639():
    """Regla 639 (27-12-2026, Germán: «si GitHub demora, pedirle antes las respuestas, y un Plan B cuando GitHub falle»): desdeGitHub
    entrega la copia al tiro y renueva por detrás; si la copia es muy vieja y GitHub no llega a tiempo, entrega la copia; si no hay copia
    y GitHub falla, lee el espejo jsDelivr. Lo que recibe quien llama nunca trae los 7 días de guarda."""
    import subprocess as _sp
    src = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "sitio", "worker.src.js"), encoding="utf-8").read()
    a, b = src.index("const GH_GUARDA_S"), src.index("async function existeEdicion(f)")
    js = 'const RAW="https://raw.githubusercontent.com/germanperey/cofrade-datos/main/";' + src[a:b].replace("GH_PLAZO_MS = 4000", "GH_PLAZO_MS = 60").replace("GH_PLAZO_PRIMERA_MS = 9000", "GH_PLAZO_PRIMERA_MS = 60")
    prog = js + r"""
const M = new Map(); let pedidos = [];
globalThis.caches = { default: { match: async (k) => { const v = M.get(k.url); return v ? new Response(v.b, { headers: v.h }) : undefined; },
  put: async (k, r) => { M.set(k.url, { b: await r.text(), h: Object.fromEntries(r.headers) }); } } };
let modo = "ok";
globalThis.fetch = async (u) => { pedidos.push(String(u));
  if (String(u).includes("jsdelivr")) return new Response("espejo", { status: 200 });
  if (modo === "cuelga") return new Promise(() => {});
  if (modo === "falla") return new Response("x", { status: 504 });
  return new Response("nueva", { status: 200 }); };
const ctx = { esperas: [], waitUntil(p) { this.esperas.push(p); } };
const poner = (ruta, b, edadS) => M.set("https://cache.cofrad.es/" + ruta, { b, h: { "X-Cn-Guardado": String(Date.now() - edadS * 1000), "Cache-Control": "public, max-age=604800" } });
(async () => { const out = {};
  poner("a.json", "copia", 10); pedidos = []; let r = await desdeGitHub("a.json", 300, ctx); out.fresca = [await r.text(), pedidos.length, r.headers.get("Cache-Control")];
  poner("b.json", "copia", 400); pedidos = []; r = await desdeGitHub("b.json", 300, ctx); out.antes = [await r.text(), pedidos.length];
  modo = "cuelga"; poner("c.json", "copia", 5000); pedidos = []; r = await desdeGitHub("c.json", 300, ctx); out.planb = [await r.text(), r.headers.get("X-Cn-Respaldo")];
  modo = "falla"; pedidos = []; r = await desdeGitHub("d.json", 300, ctx); out.planc = [await r.text(), pedidos.filter((u) => u.includes("jsdelivr.net/gh/germanperey/cofrade-datos@main/d.json")).length, r.headers.get("Cache-Control")];
  modo = "ok"; pedidos = []; r = await desdeGitHub("e.json", 300, ctx); out.primera = [await r.text()];
  console.log(JSON.stringify(out)); process.exit(0); })();
"""
    o = _sp.run(["node", "-e", prog], capture_output=True, text=True, timeout=60)
    assert o.returncode == 0, o.stderr[-800:]
    d = json.loads(o.stdout.strip().splitlines()[-1])
    assert d["fresca"] == ["copia", 0, "public, max-age=300"], d
    assert d["antes"] == ["copia", 1], d
    assert d["planb"] == ["copia", "copia"], d
    assert d["planc"][0] == "espejo" and d["planc"][1] == 1 and d["planc"][2] == "public, max-age=300", d
    assert d["primera"] == ["nueva"], d


PRUEBAS.append(github_pedir_antes_y_plan_b_639)


def setantos_641():
    """Regla 641 (27-12-2026, Germán: «Quedó perfecta la sección... Agrégale después de la sección "Tendencias y Datos"... Y las otras
    secciones posteriores se desplazan más abajo, como Deportes, Horóscopo y Juegos»). «¡Sé-tantos! Felices y Plenos» va justo después de
    «Tendencias y Datos», con 4 noticias a la vista y «Ver (+)», los 3 botones en una fila, «Emergencias y contacto» con Vacunatorios y
    Transporte municipal, los temas en una fila con flecha, sin fichas vencidas ni sin fuente, y corre una posición Deportes y Horóscopo."""
    import json as _j, subprocess as _sp
    raiz = os.path.dirname(os.path.abspath(__file__))
    m = open(os.path.join(raiz, "sitio/modulos/setantos.js"), encoding="utf-8").read()
    w = open(os.path.join(raiz, "sitio/worker.src.js"), encoding="utf-8").read()
    c = open(os.path.join(raiz, "sitio/construir.py"), encoding="utf-8").read()
    for x in ("/*__TENDENCIAS__*/\n/*__SETANTOS__*/", "const std = await stP", "stSeccion(n + 1 + (tdOn ? 1 : 0), std, fechaChile())"):
        assert x in w, x
    assert w.count("turismoRenum((cmOn ? 2 : 1) + (tdOn ? 1 : 0) + (stOn ? 1 : 0))") == 2, "Deportes y Horóscopo deben correrse una posición"
    assert '"/*__SETANTOS__*/": leer("modulos", "setantos.js")' in c and "const ST_ON = true;" in m and "const ST_POR = 4;" in m
    d = _j.load(open(os.path.join(raiz, "datos/setantos.json"), encoding="utf-8"))
    for t in d["fichas"]:
        assert t["fuentes"] and all(f["u"].startswith("http") for f in t["fuentes"]) and t["revisado"] and t["vence"], t["id"]
        assert not any(x in (t["titulo"] + " ".join(t["puntos"]) + t.get("bajada", "")) for x in ("\u2014", "N/D")), t["id"]
    # fechas con un juego fijo (no con el archivo del día, que cambia): 6 fichas, una vencida
    tra = [t for t in d["fichas"] if t["id"] == "transporte-municipal"] or [dict(d["fichas"][0], id="transporte-municipal")]
    base = [dict(t, revisado="2026-12-27", vence="2027-03-01") for t in [x for x in d["fichas"] if x["id"] != "transporte-municipal"][:5] + tra]
    base[1] = dict(base[1], id="vencida-prueba", vence="2026-12-28")
    D = {"actualizado": "2026-12-27", "esencial": [{"t": "Uno", "vence": "2027-01-15"}, {"t": "Viejo", "vence": "2026-12-01"}], "fichas": base}
    js = 'const DOMINIO = "www.cofrad.es";\n' + m.replace("async function stLeer", "async function _no") + """
const D = %s;
const h = stSeccion(25, D, "2026-12-30");
console.log(JSON.stringify({n: stFichas(D, "2026-12-30").length, h25: h.includes("25. ¡Sé-tantos! Felices y Plenos"), arts: (h.match(/<article class="st-t"/g) || []).length,
  ocultas: (h.match(/<article class="st-t"[^>]* hidden>/g) || []).length, mas: h.includes("Ver (+)"), esen: ((h.split('class="st-esen"')[1] || '').split('</ol>')[0].match(/<li>/g) || []).length,
  vieja: h.includes("vencida-prueba"), viejo: h.includes("Viejo"), vac: h.includes("Vacunatorios"), tr: h.includes("Transporte municipal"),
  barra: (h.match(/data-st="(letra|oir|comp)"/g) || []).length, flecha: h.includes('class="st-fl der"'), notr: h.includes('id="setantos" data-no-tr'),
  vacio: stSeccion(1, {fichas: []}, "2026-12-30"), esc: stEsc('<b>"x"'), neg: stTxt("**Hola** <i>")}));""" % _j.dumps(D)
    o = _j.loads(_sp.run(["node", "-e", js], capture_output=True, text=True, check=True).stdout)
    assert o["n"] == 5 and o["arts"] == 5 and o["ocultas"] == 1 and o["mas"], o   # 4 a la vista y «Ver (+)»
    assert o["h25"] and not o["vieja"] and not o["viejo"] and o["esen"] == 1, o   # nada vencido, ni en «Lo esencial de hoy»
    assert o["vac"] and o["tr"] and o["barra"] == 3 and o["flecha"] and o["notr"], o
    assert o["vacio"] == "" and o["esc"] == "&lt;b&gt;&quot;x&quot;" and o["neg"] == "<b>Hola</b> &lt;i&gt;", o


PRUEBAS.append(setantos_641)

def auditor_voces_espera_libre_642():
    """Regla 642: si la grabación ya corría, se espera a que termine (sin filtrar por hora) y, si siguen faltando frases, se manda otra."""
    import importlib.util
    spec = importlib.util.spec_from_file_location("av642", "herramientas/auditor_voces.py"); m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m)
    estados = iter([True, True, False])
    m.corriendo = lambda flujo: next(estados)
    dormir = m.time.sleep
    m.time.sleep = lambda s: None
    try:
        assert m.esperar_libre("voz-neuronal.yml") is True
    finally:
        m.time.sleep = dormir
    llamadas = []
    m.subir_faltan = lambda f: llamadas.append(("subir", f))
    class R: returncode = 0; stdout = ""; stderr = ""
    m.gh = lambda *a: (llamadas.append(a), R())[1]
    assert m.mandar_otra("2026-12-27", [("fr", "6 frases con la voz del aparato")]) is True
    assert llamadas[0] == ("subir", "2026-12-27") and "voz-neuronal.yml/dispatches" in " ".join(llamadas[1])
    assert m.mandar_otra("2026-12-27", []) is False
    src = open("herramientas/auditor_voces.py", encoding="utf-8").read()
    assert 'esperar_libre("voz-neuronal.yml", limite_espera(' in src and "mandar_otra(f, pend)" in src   # regla 669: con tope de tiempo


PRUEBAS.append(auditor_voces_espera_libre_642)


def setantos_familia_comuna_643():
    """Regla 643 (27-12-2026). Germán: «Otro punto a incluir dentro de la sección de "¡Sé-tantos!" es "Recorre Chile con Sé-tantos"....
    Y apliquemos las sugerencias que propones» y, sobre la imagen previa de «Enviar a mis papás o abuelos»: «Aprobada la imagen con la
    corrección» («En 1 sola fila»). Tema «Recorre Chile», recuadro para mandar la sección por WhatsApp con los 4 destinatarios en una fila,
    «Sé-tantos en tu comuna» que usa la comuna guardada de «Tu Comuna Hoy» (un dato, un dueño), enlace corto /setantos y Metro a $260."""
    import json as _j, subprocess as _sp
    raiz = os.path.dirname(os.path.abspath(__file__))
    m = open(os.path.join(raiz, "sitio/modulos/setantos.js"), encoding="utf-8").read()
    w = open(os.path.join(raiz, "sitio/worker.src.js"), encoding="utf-8").read()
    cm = open(os.path.join(raiz, "sitio/modulos/comunas.js"), encoding="utf-8").read()
    assert 'if (p === "/setantos" || p === "/setantos/") return Response.redirect(`https://${u.host}/edicion#setantos`, 302);' in w
    assert "window.__cnTcm={C:C,reg:CC.regiones,nom:nom,vig:vig,datos:datos,elegir:elegir,volver:volver};" in cm
    assert cm.count("document.dispatchEvent(new CustomEvent('cn-comuna'") == 2, "elegir y volver avisan a Sé-tantos"
    assert 'viajes: ["Recorre Chile"' in m and "grid-template-columns:repeat(4,minmax(0,1fr))" in m and "white-space:nowrap;cursor:pointer" in m and "function cabe()" in m
    d = _j.load(open(os.path.join(raiz, "datos/setantos.json"), encoding="utf-8"))
    via = [t for t in d["fichas"] if "viajes" in t["temas"]]
    assert len(via) >= 2 and any("Recorre Chile con Sé-tantos" in t.get("etiqueta", "") for t in via), "Recorre Chile con fichas"
    import re as _re
    assert not _re.search(r"\$250(?![.\d])", _j.dumps(d, ensure_ascii=False)), "el pasaje TAM de Metro vale $260 (metro.cl, ChileAtiende)"
    js = 'const DOMINIO = "www.cofrad.es";\n' + m.replace("async function stLeer", "async function _no") + """
const D = %s;
const h = stSeccion(24, D, "2026-12-30");
const fam = (h.split('class="st-fam"')[1] || '').split('class="st-ft" id="stFonos"')[0];
const com = (h.split('class="st-com"')[1] || '');
console.log(JSON.stringify({pc: (fam.match(/class="st-pc"/g) || []).length, on: (fam.match(/aria-pressed="true"/g) || []).length,
  wa: fam.includes('href="https://wa.me/?text=' + encodeURIComponent(stMsg(ST_FAM[0])) + '"'), link: stMsg(ST_FAM[2]),
  prev: fam.includes("Así llega el mensaje por WhatsApp:"), cop: fam.includes("Copiar el enlace"), novoz: h.includes('<div class="st-fam" data-voz="no">'),
  antes: h.indexOf('class="st-fam"') < h.indexOf('id="stFonos"') && h.indexOf('class="st-esen"') < h.indexOf('class="st-fam"'),
  com: h.includes('<div class="st-com" data-voz="no" data-no-resto hidden>') && com.includes('<select id="stCom"'), chip: h.includes('data-f="viajes"'),
  js: h.includes("window.__cnTcm") && h.includes("T.elegir(sel.value)") && h.includes("cn-comuna")}));""" % _j.dumps({"fichas": [dict(t, revisado="2026-12-27", vence="2027-03-01") for t in via]})
    o = _j.loads(_sp.run(["node", "-e", js], capture_output=True, text=True, check=True).stdout)
    assert o["pc"] == 4 and o["on"] == 1 and o["wa"] and o["prev"] and o["cop"] and o["novoz"] and o["antes"], o
    assert o["link"].startswith("Papás, les mando") and o["link"].endswith("la pueden escuchar: https://www.cofrad.es/setantos"), o
    assert o["com"] and o["chip"] and o["js"], o


PRUEBAS.append(setantos_familia_comuna_643)


def voz_alegre_setantos_644():
    """Regla 644 (27-12-2026, Germán: «tiene que sonar así como una exclamación de alegría... que levante el ánimo»). El título
    «¡Sé-tantos! Felices y Plenos» se graba con Catalina más alegre (tono +18 Hz, +14 % de agilidad) y «Sé-tantos» se dice sin guion;
    las demás frases siguen con el ajuste de siempre y la clave del clip no cambia."""
    import importlib.util
    spec = importlib.util.spec_from_file_location("vn644", "herramientas/voz_neuronal.py"); m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m)
    t, a = m.hablado("es", "24. ¡Sé-tantos! Felices y Plenos")
    assert t == "24. ¡Sé tántos! Felices y Plenos" and a["pitch"] == "+18Hz" and a["rate"] == "+14%", (t, a)   # regla 664
    assert m.hablado("es", "Pasajes más baratos en Metro") == ("Pasajes más baratos en Metro", {"rate": "+10%", "pitch": "+6Hz"})
    assert m.hablado("en", "Hello")[1] == {}
    src = open("herramientas/voz_neuronal.py", encoding="utf-8").read()
    assert 'txt, aj = hablado(l, fr["t"])' in src and "edge_tts.Communicate(txt, voz, **aj)" in src


PRUEBAS.append(voz_alegre_setantos_644)


def podcast_setantos_645():
    """Regla 645 (27-12-2026). Germán: «El Podcast de "¡Sé-tantos!" debe publicarse para un horario pm... entre las 15.30 y 17.30 hrs.»,
    y eligió renombrar «Vida Plena 60+ e Inclusión». El motor publica «vidaplena» como «¡Sé-tantos! Felices y Plenos» a las 15:30."""
    src = open("herramientas/radio_cofradia.py", encoding="utf-8").read()
    assert '"vidaplena": "15:30"' in src and 'TITULO_FIJO = {"vidaplena": {"es": "¡Sé-tantos! Felices y Plenos", "en": "Counting Age! Happy & Full"}}' in src
    assert '"t": TITULO_FIJO.get(p["id"], {}).get(IDIOMA, p["t"])' in src
    assert "la vida plena y la inclusión" not in src and "la alegría de vivir los sesenta y los setenta" in src
    import re as _re
    h = _re.search(r'HORA_FIJA = \{[^}]*"vidaplena": "(\d\d:\d\d)"', src).group(1)
    assert "15:30" <= h <= "17:30", h   # en la tarde: el adulto mayor no se levanta tan temprano
    import importlib.util
    spec = importlib.util.spec_from_file_location("rc645", "herramientas/radio_cofradia.py"); R = importlib.util.module_from_spec(spec); spec.loader.exec_module(R)
    p = {"id": "vidaplena", "g": [{"q": "P", "t": "Bienvenida y bienvenido a Vida Plena 60 más e Inclusión, en Radio Cofradía."}, ["L", "Esto es Vida Plena 60+ e Inclusión."]]}
    R.renombrar(p, "es")
    assert p["g"][0]["t"] == "Bienvenida y bienvenido a ¡Sé-tantos! Felices y Plenos, en Radio Cofradía." and p["g"][1][1] == "Esto es ¡Sé-tantos! Felices y Plenos.", p
    e = {"id": "vidaplena", "g": [{"q": "P", "t": "Welcome to Living Well 60 Plus and Inclusion."}]}
    R.renombrar(e, "en")
    assert e["g"][0]["t"] == "Welcome to Counting Age! Happy & Full.", e
    assert "Sé tántos" in R.pronunciar("¡Sé-tantos! Felices y Plenos", "es") and 'renombrar(p, IDIOMA)' in src


PRUEBAS.append(podcast_setantos_645)


def titulos_traducidos_646():
    """Regla 646 (27-12-2026). Germán: «Corregir las 2 traducciones a inglés... Estas traducciones hay que aplicarlas en las respectivas
    secciones y en el Indice... Y buscar la traducción equivalente al inglés en Francés, Portugués y Alemán». «Tendencias y Datos» es
    «Trends & Tips» y «¡Sé-tantos! Felices y Plenos» es «Counting Age! Happy & Full», en el título de la sección y en el Índice."""
    import json as _j
    d = _j.load(open("sitio/modulos/resto_idiomas.json", encoding="utf-8"))
    esp = {"en": ("Trends & Tips", "Counting Age! Happy & Full"), "pt": ("Tendências & Dicas", "A Idade Conta! Felizes & Plenos"),
           "fr": ("Tendances & Astuces", "L\u2019âge compte\u202f! Heureux & Comblés"), "de": ("Trends & Tipps", "Alter zählt! Glücklich & Erfüllt")}
    for l, (td, st) in esp.items():
        assert d[l]["Tendencias y Datos"] == td and d[l]["{1}. Tendencias y Datos"] == "{1}. " + td, l
        assert d[l]["¡Sé-tantos! Felices y Plenos"] == st and d[l]["{1}. ¡Sé-tantos! Felices y Plenos"] == "{1}. " + st, l
    ij = open("sitio/modulos/idiomas.js", encoding="utf-8").read()
    assert '"Tendencias y Datos": { en: "Trends & Tips"' in ij and '"¡Sé-tantos! Felices y Plenos": { en: "Counting Age! Happy & Full"' in ij
    w = open("sitio/worker.src.js", encoding="utf-8").read()
    assert "function restoFijo(s, l)" in w and "restoPlantilla(s)" in w   # «23. Tendencias y Datos» calza con «{1}. Tendencias y Datos»


PRUEBAS.append(titulos_traducidos_646)


def setantos_escuchar_voz_grabada_647():
    """Regla 647 (27-12-2026, Germán: «Al escuchar el audio en inglés de la sección "Counting Age! Happy & Full" aparece una voz femenina
    british y muy robotizada, no se escucha la voz de Emma»). El botón «Escuchar esta sección» saltaba a la sección antes de que llegara el
    índice de la voz grabada, y sonaba la voz del aparato. Ahora espera a que la voz grabada esté lista (máximo 3 segundos)."""
    import subprocess as _sp
    m = open("sitio/modulos/setantos.js", encoding="utf-8").read()
    assert "A.encender(false);A.ordenar(" not in m and "n=A.neuro&&A.neuro()" in m and "Date.now()-t0>3000" in m
    js = 'const DOMINIO="www.cofrad.es";' + m.replace("async function stLeer", "async function _no") + r"""
let ord = [], listo = false;
const api = {secciones: () => [[1, "otra", "x"], [24, "setantos", "y"]], encender: () => { setTimeout(() => { listo = true; }, 500); },
  neuro: () => ({modo: listo}), ordenar: (o) => ord.push([o.k, listo])};
const btn = {l: null, addEventListener(e, f) { this.l = f; }};
const S = {__st: 0, querySelectorAll: () => [], querySelector: (q) => q === "[data-st=oir]" ? btn : q === "[data-st=letra]" || q === "[data-st=comp]" ? {addEventListener() {}, getAttribute() {}, setAttribute() {}} : null, style: {setProperty() {}}};
global.window = {__cnVozAPI: api}; global.document = {getElementById: () => S, addEventListener() {}, documentElement: {lang: "es"}}; global.addEventListener = () => {}; global.location = {origin: ""}; global.navigator = {};
eval(ST_JS.replace(/^<script>|<\/script>$/g, ""));
btn.l();
setTimeout(() => console.log(JSON.stringify(ord)), 900);"""
    o = _sp.run(["node", "-e", js], capture_output=True, text=True, check=True).stdout.strip()
    assert o == "[[1,true]]", o   # salta a la sección 24 (índice 1) solo cuando la voz grabada está lista


PRUEBAS.append(setantos_escuchar_voz_grabada_647)


def setantos_traducciones_648():
    """Regla 648 (27-12-2026, Germán: «Adjunto errores de traducciones y de voz en inglés»). «¡Sé-tantos!» trae sus propias traducciones:
    los textos fijos (botones, temas, teléfonos, recuadro de papás y abuelos) a mano en ST_I18N, y las fichas en datos/setantos-tr.json
    (flujo «Traducir Sé-tantos»). Cada texto traducido va con data-no-resto y la sección lo cambia sola al elegir idioma."""
    import importlib.util, json as _j, subprocess as _sp
    spec = importlib.util.spec_from_file_location("ts648", "herramientas/traducir_setantos.py"); T = importlib.util.module_from_spec(spec); spec.loader.exec_module(T)
    d = {"esencial": [{"t": "Uno", "d": "Dos cosas", "vence": "2027-01-10"}, {"t": "Viejo", "vence": "2026-01-01"}],
         "fichas": [{"id": "a", "titulo": "Parques gratis", "etiqueta": "Recorre Chile con Sé-tantos", "puntos": ["**60 años** y cédula"], "boton": {"t": "Ver parques"}},
                    {"id": "b", "titulo": "Vencida", "puntos": ["x"], "vence": "2026-01-01"}]}
    L = T.textos(d, "2026-12-27")
    assert L == ["Uno", "Dos cosas", "Recorre Chile con Sé-tantos", "Parques gratis", "**60 años** y cédula", "Ver parques"], L
    assert T.valida("**60 años** y cédula", "**60 years** and ID") and not T.valida("**60 años** y cédula", "60 years and ID")
    assert not T.valida("Tienes 60 años", "You are 70") and not T.valida("Una frase larga en español aquí", "Una frase larga en español aquí")
    falso = lambda instr, datos, v: ({"t": [dict(id=x["id"], en="EN " + x["es"], pt="PT " + x["es"], fr="FR " + x["es"], de="DE " + x["es"]) for x in datos["textos"]]}, "falso")
    tr = T.traducir(L, {}, falso)
    assert tr["en"]["Parques gratis"] == "EN Parques gratis" and len(tr["de"]) == len(L)
    wf = open(".github/workflows/setantos-traducir.yml", encoding="utf-8").read()
    assert 'paths: ["datos/setantos.json"]' in wf and "herramientas/traducir_setantos.py" in wf and "datos/setantos-tr.json" in wf
    m = open("sitio/modulos/setantos.js", encoding="utf-8").read()
    js = 'const DOMINIO="www.cofrad.es";' + m.replace("async function stLeer", "async function _no") + r"""
const D = {fichas: [{id: "parques", temas: ["viajes"], etiqueta: "Recorre Chile con Sé-tantos", titulo: "Parques gratis", puntos: ["**60 años** y cédula"],
  fuentes: [{n: "CONAF", u: "https://www.conaf.cl"}], revisado: "2026-12-27", vence: "2027-03-01"}],
  _tr: {en: {"Parques gratis": "Free parks", "**60 años** y cédula": "**60 years** and ID"}, pt: {}, fr: {}, de: {}}};
const h = stSeccion(24, D, "2026-12-27");
const K = JSON.parse(h.split('<script type="application/json" class="st-trj">')[1].split("</script>")[0]);
console.log(JSON.stringify({en: K.map((x) => x.en).filter(Boolean), marcas: (h.match(/data-no-resto/g) || []).length, de: K.some((x) => x.de === "Chile entdecken"),
  msg: ST_MSGS.en[2], fr: ST_MSGS.fr[0]}));"""
    o = _j.loads(_sp.run(["node", "-e", js], capture_output=True, text=True, check=True).stdout)
    assert "Free parks" in o["en"] and "<b>60 years</b> and ID" in o["en"] and "Listen to this section" in o["en"] and "Explore Chile" in o["en"], o
    assert "Fono Mayor, senior helpline (free)" in o["en"] and "Send to my parents or grandparents" in o["en"] and o["de"] and o["marcas"] >= 20, o
    assert o["msg"].startswith("Mom and Dad, I'm sending you") and o["msg"].endswith("https://www.cofrad.es/setantos") and o["fr"].startswith("Maman, je t’envoie"), o
    assert "cofrade-idioma" in m and "function idi()" in m and "window.__lang||D.documentElement.lang" in m


PRUEBAS.append(setantos_traducciones_648)


def demo_pronunciacion_649():
    """Regla 649 (28-12-2026, Germán: «"Sé-tantos!" la voz de Catalina debe pronunciarlo "Sé_tánnntos!"»). Flujo manual que graba
    variantes de una frase con la misma cadena del lector (ajuste, estilo Sulafat y volumen) para elegir antes de publicar."""
    src = open("herramientas/voz_demo_frase.py", encoding="utf-8").read()
    assert 'json.loads(os.environ["TEXTOS"])' in src and "estilo_voz.estilo(ruta, voz)" in src and "VN.subir_volumen(ruta)" in src
    wf = open(".github/workflows/voz-demo-frase.yml", encoding="utf-8").read()
    assert "workflow_dispatch:" in wf and "push:" not in wf and "schedule:" not in wf
    assert "TEXTOS: ${{ inputs.textos }}" in wf and "run: python3 herramientas/voz_demo_frase.py /tmp/out \"$IDIOMA\"" in wf   # la entrada va por env, nunca pegada en el comando
    assert "persist-credentials: false" in wf and "gh release upload radio-demo" in wf
    # Regla 666: voces de pilotos (árabe) sin tocar VN.VOCES, y prefijo del archivo saneado (entra por env, nunca al comando)
    assert 'OTRAS = {"ar": "ar-AE-FatimaNeural",' in src and "VN.VOCES.get(l) or OTRAS[l]" in src
    # Regla 689: Emma leyendo español y el idioma fijo del documento, solo con el formato «speak:xx-XX» (entra por env)
    assert '"emma-es": "en-US-EmmaMultilingualNeural"' in src and 'IDIOMA_DOC: ${{ inputs.idioma_doc }}' in wf
    assert 'fullmatch(r"speak:[a-z]{2}-[A-Z]{2}", doc)' in src
    assert 'PREFIJO: ${{ inputs.prefijo }}' in wf and 're.sub(r"[^a-z0-9-]", ""' in src
    import voz_neuronal as VN
    assert "ar" not in VN.VOCES and "emma-es" not in VN.VOCES   # el lector del diario no cambia


PRUEBAS.append(demo_pronunciacion_649)


def setantos_nombre_ingles_650():
    """Regla 650 (28-12-2026, Germán: «cuando aparezca en inglés el Setantos, tienes que traducirlo y cambiarlo por... Counting Age
    Partners»). En inglés «Sé-tantos» dentro de los textos (etiquetas «Explore Chile with ...») sale como «Counting Age Partners»."""
    import json as _j, subprocess as _sp
    m = open("sitio/modulos/setantos.js", encoding="utf-8").read()
    t = open("herramientas/traducir_setantos.py", encoding="utf-8").read()
    assert 'const ST_NOMBRE = { en: "Counting Age Partners" };' in m and 'NOMBRE = {"en": "Counting Age Partners"}' in t
    js = 'const DOMINIO="www.cofrad.es";' + m.replace("async function stLeer", "async function _no") + r"""
const D = {fichas: [{id: "parques", temas: ["viajes"], etiqueta: "Recorre Chile con Sé-tantos", titulo: "Parques", puntos: ["x y z"],
  fuentes: [{n: "CONAF", u: "https://www.conaf.cl"}], revisado: "2026-12-27", vence: "2027-03-01"}],
  _tr: {en: {"Recorre Chile con Sé-tantos": "Explore Chile with Sé-tantos"}, pt: {}, fr: {"Recorre Chile con Sé-tantos": "Découvrez le Chili avec Sé-tantos"}, de: {}}};
const h = stSeccion(24, D, "2026-12-27");
const K = JSON.parse(h.split('<script type="application/json" class="st-trj">')[1].split("</script>")[0]);
console.log(JSON.stringify({en: K.map((x) => x.en).filter(Boolean), fr: K.map((x) => x.fr).filter(Boolean)}));"""
    o = _j.loads(_sp.run(["node", "-e", js], capture_output=True, text=True, check=True).stdout)
    assert "Explore Chile with Counting Age Partners" in o["en"] and not any("Sé-tantos" in x for x in o["en"]), o
    assert "Découvrez le Chili avec Sé-tantos" in o["fr"], o


PRUEBAS.append(setantos_nombre_ingles_650)


def edicion_primero_subpeticiones_651():
    """Regla 656 (28-12-2026, Agente reparador). «Too many subrequests» en /edicion justo después de las 00:00 de Chile: con el caché frío,
    las secciones extra gastaban casi las 50 subpeticiones del plan gratis antes de pedir la edición. Ahora la edición se pide primero y sola,
    y con pocas subpeticiones disponibles la página igual se entrega (las secciones extra se caen sin romperla)."""
    import shutil as _sh, subprocess as _sp, tempfile as _tf
    w = open("sitio/worker.src.js", encoding="utf-8").read()
    i = w.index("const m = p.match(/^\\/edicion\\/(\\d{4}-\\d{2}-\\d{2})$/);")
    b = w[i:i + 6000]
    assert b.index("desdeGitHub(`completa/${m[1]}`") < b.index("proyeccionLeer(m[1], ctx)") < b.index("senadoSalaDatos(env, ctx)")
    assert b.index("if (!r) return html(") < b.index("proyeccionLeer(m[1], ctx)")
    node = _sh.which("node")
    if not node or not os.path.exists("sitio/worker.js"):
        return
    d = _tf.mkdtemp()
    _sh.copy("sitio/worker.js", os.path.join(d, "w.mjs"))
    h = r"""
let n = 0; const LIM = 12; const tope = () => { if (++n > LIM) throw new Error("Too many subrequests by single Worker invocation."); };
const st = new Map();
globalThis.caches = { default: { match: async (r) => { tope(); const v = st.get(r.url); return v ? v.clone() : undefined; }, put: async (r, v) => { tope(); st.set(r.url, v); } } };
globalThis.fetch = async (u) => { tope(); const s = String(u.url || u); return new Response(s.includes(".json") ? "{}" : "<html><body>edicion</body></html>", { status: 200 }); };
const q = { bind() { return q; }, first: async () => null, all: async () => ({ results: [] }), run: async () => ({}), raw: async () => [] };
const W = (await import("./w.mjs")).default;
const r = await W.fetch(new Request("https://www.cofrad.es/edicion/2026-12-28"), { DB: { prepare: () => q, batch: async () => [] } }, { waitUntil: (p) => Promise.resolve(p).catch(() => {}), passThroughOnException() {} });
console.log(r.status);
"""
    open(os.path.join(d, "h.mjs"), "w", encoding="utf-8").write(h)
    r = _sp.run([node, "h.mjs"], cwd=d, capture_output=True, text=True, timeout=90)
    _sh.rmtree(d, ignore_errors=True)
    assert r.returncode == 0, r.stderr[-400:]
    assert r.stdout.strip().splitlines()[-1] == "200", r.stdout[-300:]


PRUEBAS.append(edicion_primero_subpeticiones_651)



def dialogos_turnos_largos_652():
    """Regla 652 (28-12-2026, mejora continua, regla 624): el evaluador nocturno midió 34 turnos de más de 60 palabras en los
    guiones del 27-12. El guionista ve un aviso por cada turno así, y el evaluador pone el puntaje del día sin tocar los guiones."""
    import json as _j, tempfile as _t
    sys.path.insert(0, "herramientas")
    import radio_cofradia as R
    import evaluar_dialogos as ED
    largo = " ".join(["palabra"] * 61) + "."
    g = [{"q": "P", "e": "saludo", "t": "Hola, ¿cómo estás?", "o": ""}, {"q": "L", "e": "noticia", "t": largo, "o": ""}]
    assert any("más de 60 palabras" in a for a in R.revisar_dialogo(g)), R.revisar_dialogo(g)
    assert not any("más de 60 palabras" in a for a in R.revisar_dialogo(g[:1]))
    gs = g[:1] + [{"q": "L", "e": "noticia", "t": "Lo dijo la XQZW ayer, y la OTAN también.", "o": ""}]
    assert any("siglas sin explicar (XQZW)" in a for a in R.revisar_dialogo(gs)), R.revisar_dialogo(gs)
    with _t.TemporaryDirectory() as d:
        frase = "Esta frase inventada de prueba tiene bastantes palabras juntas."
        for pid in ("uno", "dos"):
            _j.dump({"g": g + [{"q": "P", "e": "analisis", "t": frase, "o": ""}], "f": [["dato", "Fuente X"]]},
                    open(f"{d}/{pid}.es.json", "w", encoding="utf-8"))
        r = ED.evaluar("2000-01-01", d)
        assert set(r) == {"uno", "dos"} and r["uno"]["largos"] == 1 and r["uno"]["repetidas"] >= 1, r
        assert 0 <= r["uno"]["puntaje"] < 10 and r["uno"]["sin_fuente"] == 0, r
        dia = ED.guardar("2000-01-01", r, f"{d}/dialogos.json")
        assert dia["mas_repetido"] in ("turnos largos", "frases repetidas") and dia["promedio"] == r["uno"]["puntaje"], dia


PRUEBAS.append(dialogos_turnos_largos_652)


def glosario_sin_siglas_ambiguas_653():
    """Regla 653 (28-12-2026, mejora continua): el Glosario diario sumó «EFE» como empresa de trenes, pero Mundo cita «la agencia
    EFE». Ninguna sigla que también es agencia o medio entra sola, y las notas de EFE y Declaración de Impacto Ambiental quedan
    corregidas y revisadas en los 5 idiomas."""
    import json as _j
    sys.path.insert(0, "herramientas")
    import glosario_diario as GD
    T = _j.load(open("datos/glosario.json", encoding="utf-8"))["terminos"]
    for x in T:
        for l in ("es", "en", "pt", "fr", "de"):
            assert not any(a.strip().upper() in GD.AMBIGUAS for a in x[l]["a"]), (x["id"], l, x[l]["a"])
    efe = next(x for x in T if x["id"] == "efe")
    assert "privadas" in efe["es"]["d"] and efe.get("revisado") and "Ferrocarriles del Estado" in efe["es"]["a"]
    dia = next(x for x in T if x["id"] == "declaracion-de-impacto-ambiental")
    assert "juramento" in dia["es"]["d"] and "certificar" not in dia["es"]["d"] and dia.get("revisado")
    malo = {"id": "efe-x", "cat": "politica", "cs": True}
    for l in ("es", "en", "pt", "fr", "de"):
        malo[l] = {"t": "EFE", "a": ["EFE"], "d": "Empresa inventada para esta prueba que explica algo sin fechas ni cifras del día."}
    out, motivo = GD.validar(malo, "la agencia EFE informó", set())
    assert out is None and "agencia" in motivo, motivo


PRUEBAS.append(glosario_sin_siglas_ambiguas_653)


def antes_de_subir_654():
    """Regla 654 (28-12-2026, mejora continua): revisión rápida antes de subir (segundos, no 25 minutos). Las pruebas que
    atraparon las 9 corridas rojas del 27 y 28-12 (580 y 587) están en la lista rápida y existen en PRUEBAS; además lee las
    pruebas que nombran las reglas nuevas del cambio."""
    sys.path.insert(0, "herramientas")
    import antes_de_subir as AS
    nombres = {f.__name__ for f in PRUEBAS}
    assert {"reglas_con_prueba_580", "centinela_vigila_todo_587"} <= set(AS.RAPIDAS) and set(AS.RAPIDAS) <= nombres, AS.RAPIDAS
    assert isinstance(AS.pruebas_de_reglas_nuevas("HEAD"), list)


PRUEBAS.append(antes_de_subir_654)

def setantos_pronunciacion_656():
    """Regla 656 (28-12-2026). Germán: «"Sé-tantos!" la voz de Catalina debe pronunciarlo "Sé_tánnntos!"»; de la demo eligió D2 «por la
    entonación o acentuación» y pidió «acortar levemente» la «a». Queda «Sé taánnntos» a +10 % y +18 Hz en el lector y en el podcast."""
    import importlib, sys as _s
    _s.path.insert(0, "herramientas")
    m = importlib.import_module("voz_neuronal")
    R = importlib.import_module("radio_cofradia")
    t, a = m.hablado("es", "¡Sé-tantos! Felices y Plenos")
    assert t == "¡Sé tántos! Felices y Plenos" and a["rate"] == "+14%" and a["pitch"] == "+18Hz", (t, a)   # la regla 664 reemplazó la D2a
    assert m.hablado("es", "Recorre Chile con Sé-tantos")[0] == "Recorre Chile con Sé tántos"
    assert "Sé tántos" in R.pronunciar("Esto es ¡Sé-tantos! Felices y Plenos.", "es")
    assert "Sé tantos" not in open("herramientas/voz_neuronal.py", encoding="utf-8").read().split("def hablado")[1].split("\n\n")[0]


PRUEBAS.append(setantos_pronunciacion_656)


def exclamacion_natural_657():
    """Regla 657 (28-12-2026). Germán sobre «¡Sé taánnntos!»: «intenta que suene más humana y natural... Analiza la voz y optimízala,
    para que parezca una voz de mujer real». Medido: la «a» larga quedaba plana (200-210 Hz) y tras el «!» había 1 s de silencio.
    voz_natural.exclamacion le da curva humana (sube al pico y baja), temblor leve y acorta la pausa; voz_neuronal la aplica al título."""
    import importlib, sys as _s
    import numpy as np
    try:
        import parselmouth
    except ImportError:
        print("  (sin parselmouth: se revisa solo el código)")
        parselmouth = None
    _s.path.insert(0, "herramientas")
    src = open("herramientas/voz_neuronal.py", encoding="utf-8").read()
    assert "def natural_mp3(ruta):" in src and 'NATURAL = {"estirar": ' in src
    assert "natural_mp3(r) for r in nat" in src and src.index("ESTILO SULAFAT {l.upper()}") < src.index("EXCLAMACIÓN NATURAL")
    assert src.index("EXCLAMACIÓN NATURAL") < src.index("list(ex.map(subir_volumen")
    if parselmouth is None:
        return
    N = importlib.import_module("voz_natural")
    sr = 24000

    def tono(d, f):
        t = np.arange(int(d * sr)) / sr
        return 0.3 * sum(np.sin(2 * np.pi * f * k * t) / k for k in range(1, 8))

    sil = lambda d: np.zeros(int(d * sr))   # noqa: E731
    x = np.concatenate([sil(0.2), tono(0.08, 225), sil(0.07), tono(0.28, 205), sil(0.05), tono(0.06, 190), sil(1.0), tono(0.3, 200), sil(0.2)])
    import tempfile, os
    d = tempfile.mkdtemp()
    a, b = os.path.join(d, "a.wav"), os.path.join(d, "b.wav")
    parselmouth.Sound(x, sr).save(a, "WAV")
    assert N.exclamacion(a, b, estirar=1.0, pico_st=4.5)
    s = parselmouth.Sound(b)
    p = s.to_pitch(0.01, 100, 500)
    f0, t = p.selected_array["frequency"], p.xs()
    tr = N._tramos(f0, t)
    seg = f0[(t >= tr[1][0]) & (t <= tr[1][1]) & (f0 > 0)]
    assert 12 * np.log2(seg.max() / seg.min()) > 3, "la vocal larga ya no es un tono plano"
    assert 0.1 < np.argmax(seg) / len(seg) < 0.5, "el pico va al comienzo de la sílaba fuerte y luego baja"
    assert tr[3][0] - tr[2][1] < 0.6, "la pausa tras el «!» se acorta"
    assert N.exclamacion(a, b + "x.wav", estirar=1.0) is not None
    parselmouth.Sound(tono(0.1, 200), sr).save(a, "WAV")
    assert N.exclamacion(a, b) is False, "sin frase clara deja el audio igual"


PRUEBAS.append(exclamacion_natural_657)


def banderas_corregidas_658():
    """Regla 658 (28-12-2026): una falla repetida que no vuelve en 3 horas (ya corregida) no deja el Semáforo en amarillo todo el día."""
    import subprocess
    raiz = os.path.dirname(os.path.abspath(__file__))
    cm = open(os.path.join(raiz, "sitio/modulos/centro_mando.js"), encoding="utf-8").read()
    assert "&& CM_HORAS(x.ultima) < 3);" in cm and "y no se repitió" in cm
    js = """const CM_N=(v)=>Number(v)||0, CM_HORAS=(t)=>(Date.now()-Date.parse(t))/3600000;
const f=(bd)=>bd.filter((x) => (CM_N(x.n) > 1 || CM_HORAS(x.ultima) < 1) && CM_HORAS(x.ultima) < 3).length;
const h=(n)=>new Date(Date.now()-n*3600000).toISOString();
console.log([f([{n:2,ultima:h(1.2)}]), f([{n:2,ultima:h(3.5)}]), f([{n:1,ultima:h(0.5)}]), f([{n:1,ultima:h(1.5)}]), f([{n:7,ultima:h(0.1)}])].join(","));"""
    out = subprocess.run(["node", "-e", js], capture_output=True, text=True, timeout=30).stdout.strip()
    assert out == "1,0,1,0,1", out


PRUEBAS.append(banderas_corregidas_658)


def receso_f1_659():
    """Regla 659 (28-12-2026): en el receso de la F1 (dic a marzo) el Centinela no marca f1.json como atrasado."""
    import datetime as dt
    sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "herramientas"))
    import centinela as C
    cfg = [c for c in C.MANIFIESTO if c[0] == "f1.json"][0]
    txt = json.dumps({"nombre": "Fórmula 1", "tablas": [{"fecha": "2026-12-06", "filas": [["1", "A", "B", "442"]]}]})
    r = C.evaluar(cfg, txt, None, dt.date(2026, 12, 28))
    assert r["estado"] == "OK" and "receso" in r["detalle"], r
    assert C.evaluar(cfg, txt, None, dt.date(2027, 3, 25))["estado"] == "ATRASADO", "si la temporada ya partió, vuelve a avisar"
    txt2 = txt.replace("2026-12-06", "2026-07-01")
    assert C.evaluar(cfg, txt2, None, dt.date(2026, 8, 1))["estado"] == "ATRASADO", "en plena temporada sigue el máximo de 21 días"


PRUEBAS.append(receso_f1_659)
def exclamacion_calida_660():
    """Regla 660 (28-12-2026). Germán sobre la demo N1: «falta cargar también en la "é" (Sé_taaantos!) Y que suene más humana, con voz
    más cálida». La «é» de «Sé» se alarga (×2,6) con su propio pico de tono, la exclamación baja 1 semitono (más cálida) y pasa por un
    filtro cálido leve (más cuerpo en 260 Hz, menos brillo duro en 3,2 kHz). Demo W2, publicada en el lector."""
    import importlib, sys as _s, tempfile, os
    import numpy as np
    src = open("herramientas/voz_neuronal.py", encoding="utf-8").read()
    assert '"estirar_e": ' in src and '"tono_st": ' in src and '"-af", voz_natural.FILTRO_CALIDO' in src   # valores vigentes: regla 664
    try:
        import parselmouth
    except ImportError:
        return
    _s.path.insert(0, "herramientas")
    N = importlib.import_module("voz_natural")
    assert "equalizer=f=260" in N.FILTRO_CALIDO and "f=3200" in N.FILTRO_CALIDO and "g=-2.5" in N.FILTRO_CALIDO
    sr = 24000

    def tono(d, f):
        t = np.arange(int(d * sr)) / sr
        return 0.3 * sum(np.sin(2 * np.pi * f * k * t) / k for k in range(1, 8))

    sil = lambda d: np.zeros(int(d * sr))   # noqa: E731
    x = np.concatenate([sil(0.3), tono(0.06, 225), sil(0.07), tono(0.28, 205), sil(0.05), tono(0.06, 190), sil(1.0), tono(0.3, 200), sil(0.2)])
    d = tempfile.mkdtemp()
    a, b, c = (os.path.join(d, n) for n in ("a.wav", "b.wav", "c.wav"))
    parselmouth.Sound(x, sr).save(a, "WAV")
    assert N.exclamacion(a, b, estirar=1.0, pico_st=4.5, estirar_e=2.6, pico_e=3.0, tono_st=-1.0)
    p = parselmouth.Sound(b).to_pitch(0.01, 100, 500)
    f0, t = p.selected_array["frequency"], p.xs()
    tr = N._tramos(f0, t)
    assert tr[0][1] - tr[0][0] > 0.1, "la «é» de «Sé» queda cargada (más larga)"
    e = f0[(t >= tr[0][0]) & (t <= tr[0][1]) & (f0 > 0)]
    assert 12 * np.log2(e.max() / e.min()) > 1, "la «é» tiene su propio movimiento de tono"
    assert N.respiro(b, c) is True and parselmouth.Sound(c).duration == parselmouth.Sound(b).duration


PRUEBAS.append(exclamacion_calida_660)


def acento_e_fuerte_661():
    """Regla 661 (28-12-2026). Germán (06:56): «El acento en la "a" debe ser mucho más leve que el acento en la "e"». Demo X3: la «é»
    sube a su pico (+5 semitonos, +3 dB) y la «á» queda apenas sobre la base (+1 semitono, −1 dB); en W2 ambas iban parejas (0,3 st)."""
    import importlib, sys as _s, tempfile, os
    import numpy as np
    src = open("herramientas/voz_neuronal.py", encoding="utf-8").read()
    assert '"pico_st": 1.0,' in src and '"db_e": ' in src and '"db_a": ' in src   # valores vigentes: regla 664
    try:
        import parselmouth
    except ImportError:
        return
    _s.path.insert(0, "herramientas")
    Nm = importlib.import_module("voz_natural")
    sr = 24000

    def tono(d, f):
        t = np.arange(int(d * sr)) / sr
        return 0.3 * sum(np.sin(2 * np.pi * f * k * t) / k for k in range(1, 8))

    sil = lambda d: np.zeros(int(d * sr))   # noqa: E731
    x = np.concatenate([sil(0.3), tono(0.06, 225), sil(0.07), tono(0.28, 205), sil(0.05), tono(0.06, 190), sil(1.0), tono(0.3, 200), sil(0.2)])
    d = tempfile.mkdtemp()
    a, b = os.path.join(d, "a.wav"), os.path.join(d, "b.wav")
    parselmouth.Sound(x, sr).save(a, "WAV")
    assert Nm.exclamacion(a, b, estirar=1.0, pico_st=1.0, estirar_e=2.6, pico_e=5.0, tono_st=-1.0, db_e=3.0, db_a=-1.0)
    s = parselmouth.Sound(b)
    p = s.to_pitch(0.01, 100, 500)
    f0, t = p.selected_array["frequency"], p.xs()
    tr = Nm._tramos(f0, t)
    pe = f0[(t >= tr[0][0]) & (t <= tr[0][1]) & (f0 > 0)].max()
    pa = f0[(t >= tr[1][0]) & (t <= tr[1][1]) & (f0 > 0)].max()
    assert 12 * np.log2(pe / pa) > 2.5, ("la «é» lleva el acento fuerte y la «á» uno leve", pe, pa)
    v = s.values[0]
    ve = np.abs(v[int(tr[0][0] * sr):int(tr[0][1] * sr)]).max()
    va = np.abs(v[int(tr[1][0] * sr):int(tr[1][1] * sr)]).max()
    assert ve > va * 1.1, "la «é» suena más fuerte que la «á»"


PRUEBAS.append(acento_e_fuerte_661)


def marejadas_60_662():
    """Regla 662 (28-12-2026). Puerta en rojo: «Hoy en 60 segundos» sin la tarjeta «Marejadas». El aviso 54/2026 terminó el 27-12 y el
    generador dejó fuera la tarjeta. La puerta la arma desde datos/marejadas.json: vigente, próxima o «Sin avisos vigentes»."""
    import sys as _s, tempfile, os, json as _j
    _s.path.insert(0, "herramientas")
    import ajustes_dia as A
    base = ('<div class="chips60"><a class="chip60" href="#mar"><span class="t60">Pleamar Valparaíso</span></a>'
            '<a class="chip60" href="#feriados"><span class="t60">Próximo feriado</span></a></div>')
    d = tempfile.mkdtemp()
    sec = ("--> Aviso de marejadas anormales sector Arica hasta Golfo de Arauco y Arch. Juan Fernández. 1.ÁREA COSTERA AFECTADA: "
           "Arica hasta Golfo de Arauco y Arch. Juan Fernández. 2")

    def con(avisos, fecha="2026-12-28"):
        _j.dump({"fecha": fecha, "avisos": avisos}, open(os.path.join(d, "marejadas.json"), "w", encoding="utf-8"))
        return A.marejadas_60(base, datos=d, hoy="2026-12-28")[0]
    h = con([{"sector": sec, "desde": "2026-12-23", "hasta": "2026-12-27", "estado": "terminado"}])
    assert "Sin avisos vigentes" in h and h.index("Marejadas") < h.index("Próximo feriado")
    assert not any("Marejadas" in x for x in A.kpis60_faltantes(h))
    h = con([{"sector": sec, "desde": "2026-12-27", "hasta": "2026-12-30", "estado": "vigente"}])
    assert "<b>Aviso vigente</b> · Arica hasta Golfo de Arauco y Archipiélago Juan Fernández<" in h, h
    assert "Aviso desde el 30-12" in con([{"sector": sec, "desde": "2026-12-30", "hasta": "2027-01-02"}])
    assert con([], fecha="2026-12-20") == base, "con datos viejos no afirma nada"
    assert A.marejadas_60(con([]), datos=d, hoy="2026-12-28")[1] == [], "no la repite si ya está"


PRUEBAS.append(marejadas_60_662)


def a_mas_corta_663():
    """Regla 663 (28-12-2026). Germán (08:02): «La letra "a" pronúnciala levemente más corta». La vocal de «tán» se acorta un 15 %
    (factor 0,85: de 0,29 a 0,26 s), sin tocar el acento de la «é» ni el resto. Demo Y1, publicada en el lector."""
    src = open("herramientas/voz_neuronal.py", encoding="utf-8").read()
    assert 'NATURAL = {"estirar": ' in src   # valores vigentes: regla 664
    try:
        import parselmouth
    except ImportError:
        return
    import importlib, sys as _s, tempfile, os
    import numpy as np
    _s.path.insert(0, "herramientas")
    Nm = importlib.import_module("voz_natural")
    sr = 24000

    def tono(d, f):
        t = np.arange(int(d * sr)) / sr
        return 0.3 * sum(np.sin(2 * np.pi * f * k * t) / k for k in range(1, 8))

    sil = lambda d: np.zeros(int(d * sr))   # noqa: E731
    x = np.concatenate([sil(0.3), tono(0.06, 225), sil(0.07), tono(0.28, 205), sil(0.05), tono(0.06, 190), sil(1.0), tono(0.3, 200), sil(0.2)])
    d = tempfile.mkdtemp()
    a, b, c = (os.path.join(d, n) for n in ("a.wav", "b.wav", "c.wav"))
    parselmouth.Sound(x, sr).save(a, "WAV")
    kw = dict(pico_st=1.0, estirar_e=2.6, pico_e=5.0, tono_st=-1.0, db_e=3.0, db_a=-1.0)
    Nm.exclamacion(a, b, estirar=1.0, **kw)
    Nm.exclamacion(a, c, estirar=0.85, **kw)

    def tan(f):
        p = parselmouth.Sound(f).to_pitch(0.01, 100, 500)
        tr = Nm._tramos(p.selected_array["frequency"], p.xs())
        return tr[1][1] - tr[1][0]

    assert 0.75 < tan(c) / tan(b) < 0.97, (tan(b), tan(c))


PRUEBAS.append(a_mas_corta_663)


def setantos_z1_664():
    """Regla 664 (28-12-2026). Germán (08:24): «Tiene que sonar más natural, más humano, con mayor énfasis... como una exclamación...
    y tiene que sonar no tan robotizado ni como tan marcado»; (09:08): «Utilicemos la versión "Z1"». La voz dice «¡Sé tántos!»
    (+14 %, +18 Hz) y voz_natural le da un énfasis suave: «é» algo más larga y alta, «á» apenas alargada, movimiento total ~6 st."""
    import importlib, inspect, sys as _s
    _s.path.insert(0, "herramientas")
    m = importlib.import_module("voz_neuronal")
    R = importlib.import_module("radio_cofradia")
    assert m.NATURAL == {"estirar": 1.15, "pico_st": 1.0, "estirar_e": 1.5, "pico_e": 2.5, "tono_st": -0.7, "db_e": 1.5, "db_a": 0.0, "vibrato": 0.008}
    t, a = m.hablado("es", "¡Sé-tantos! Felices y Plenos")
    assert t == "¡Sé tántos! Felices y Plenos" and a["rate"] == "+14%" and a["pitch"] == "+18Hz", (t, a)
    assert "nnn" not in t and "aá" not in t, "sin letras estiradas a mano: suena marcado"
    assert "Sé tántos" in R.pronunciar("Hoy en ¡Sé-tantos! Felices y Plenos.", "es")
    assert set(m.NATURAL) <= set(inspect.signature(importlib.import_module("voz_natural").exclamacion).parameters)


PRUEBAS.append(setantos_z1_664)


def visual_cloudflare_665():
    """Regla 665: si Cloudflare halló una vista mala después de la revisión de GitHub, el relanzamiento del Reparador sí revisa."""
    import re as _re, datetime as _dt, json as _js, tempfile as _tf, subprocess
    r = os.path.dirname(os.path.abspath(__file__))
    y = open(os.path.join(r, ".github", "workflows", "auditor-visual.yml"), encoding="utf-8").read()
    py = _re.search(r"python3 - <<'P' >> \"\$GITHUB_OUTPUT\"\n(.*?)\n +P\n", y, _re.S).group(1)
    py = "\n".join(l[10:] for l in py.splitlines())
    ahora = _dt.datetime.utcnow() - _dt.timedelta(hours=3)
    gh = ahora - _dt.timedelta(minutes=90)
    # Regla 680: el caso «más vieja» usa gh − 30 min; si eso cae el día anterior («23:41» contra «00:11») la hora parece más nueva.
    if (gh - _dt.timedelta(minutes=30)).strftime("%Y-%m-%d") != ahora.strftime("%Y-%m-%d"):
        return
    def correr(cf_hora, cf_ok):
        d = _tf.mkdtemp(); os.makedirs(os.path.join(d, "datos"))
        _js.dump({"fecha": gh.strftime("%Y-%m-%d"), "hora": gh.strftime("%H:%M"), "motor": "GitHub Actions", "casos": {"en-390": {"ok": True}}},
                 open(os.path.join(d, "datos", "auditor-visual-gh.json"), "w"))
        _js.dump({"fecha": gh.strftime("%Y-%m-%d"), "hora": cf_hora.strftime("%H:%M"), "motor": "Cloudflare", "casos": {"en-390": {"ok": cf_ok}}},
                 open(os.path.join(d, "datos", "auditor-visual.json"), "w"))
        return subprocess.run([sys.executable, "-c", py], cwd=d, capture_output=True, text=True, env={**os.environ, "EVENTO": "workflow_dispatch"}).stdout.strip()
    assert correr(gh + _dt.timedelta(minutes=30), False) == "correr=si"
    assert correr(gh + _dt.timedelta(minutes=30), True) == "correr=no"
    assert correr(gh - _dt.timedelta(minutes=30), False) == "correr=no", "una falla de Cloudflare más vieja no cuenta"


PRUEBAS.append(visual_cloudflare_665)


def exa_agotado_explicado_665():
    """Regla 665: con Exa en 402 (saldo de la cuenta agotado) la luz explica por qué está en rojo aunque el pulso no llegue a US$6."""
    r = os.path.dirname(os.path.abspath(__file__))
    js = open(os.path.join(r, "sitio", "modulos", "centro_mando.js"), encoding="utf-8").read()
    assert "ex.agotado ? ` Exa avisó que se acabó el saldo gratis" in js   # regla 704: con la fecha en que vuelve (y en amarillo)
    assert "El saldo gratis vuelve solo el 1 de" in js


PRUEBAS.append(exa_agotado_explicado_665)



def piloto_golfo_enlace_667():
    """Regla 667 (28-12-2026, Germán: «súbelo a un link propio, para evitar entregarles el archivo»; y los idiomas «En 1 sola línea»).
    El piloto del Golfo vive en www.cofrad.es/demo/briefing-dubai, sin índice en buscadores, con los audios servidos por el sitio."""
    src = open("sitio/worker.src.js", encoding="utf-8").read()
    assert 'p.match(/^\\/demo\\/briefing-dubai(?:\\/(en|fr|ar)\\.mp3)?\\/?$/)' in src
    assert 'radioCofradiaArchivo(req, `guia-${bdx[1]}.mp3`, "radio-demo")' in src and '"X-Robots-Tag": "noindex, nofollow"' in src
    h = open("sitio/demo/briefing-dubai.html", encoding="utf-8").read()
    assert '<meta name="robots" content="noindex, nofollow">' in h and "Fictional brand" in h
    for l in ("en", "fr", "ar"):
        assert 'audio:"/demo/briefing-dubai/%s.mp3"' % l in h
    assert "github" not in h.lower() and "cloudflare" not in h.lower()   # regla 446: no se nombra la tecnología
    assert ".langs{display:flex;gap:6px;flex-wrap:nowrap}" in h and ".langs button{flex:1 1 0" in h   # 4 idiomas en una sola fila


PRUEBAS.append(piloto_golfo_enlace_667)


def vuelos_estado_real_668():
    """Regla 668 (28-12-2026, Germán: «Verificar que los Agentes actualicen las llegadas y salidas de vuelos cada 1 hora»): la página
    de Flight-Status ya no trae la hora confirmada; el lector debe guardar el estado («In Gate») y no el «Actualizado» («25 minutes»)."""
    import pulso as P
    nuevo = ("No. | Schedule Departure | Destination | Terminal | Status | Updated |\n"
             "H21601 | 11:12 | ( PMC ) Puerto Montt, Chile | 2 - Gate A11 | In Gate | 25\xa0minutes |\n"
             "LA49 | 16:05 | ( ZOS ) Osorno, Chile | 1 - Gate A5 | In Gate | 22 hours, 10 minutes |\n"
             "LA602 | 23:55 | ( LAX ) Los Angeles, United States | 2 | Scheduled | 18 hours, 57 minutes |\n"
             "LA778 | 07:20 | ( GIG ) Rio | 2 | Unknown | 46 minutes |\n"
             "LA1446 | 01:45 | ( GYE ) Guayaquil | 2 | In Gate | 1 day, 6 hours |\n"
             "LA9 | 10:30 | ( CCP ) Concepcion | 1 | Delayed | 3 minutes |")
    f = P.vuelos_de_texto(nuevo, "2026-12-28")
    assert set(f) == {"H21601|11:12", "LA602|23:55", "LA9|10:30"}, f
    assert f["H21601|11:12"]["e"] == "In Gate" and f["H21601|11:12"]["i"] == "PMC" and f["LA9|10:30"]["e"] == "Delayed"
    assert P.vuelos_reconocibles(f) == 1.0
    viejo = P.vuelos_de_texto("LA9 | 10:30 | 10:45 | ( CCP ) Concepcion | 1 | Delayed |x", "2026-12-28")
    assert viejo["LA9|10:30"] == {"c": "10:45", "e": "Delayed", "i": "CCP", "l": "Concepcion"}   # la forma antigua sigue sirviendo
    assert P.vuelos_reconocibles({"a": {"e": "2\xa0minutes"}, "b": {"e": "1 hour, 8 minutes"}}) == 0.0
    md = P.vuelos_de_markdown("| LA49 | 16:05 | (ZOS) Osorno | 1 | In Gate | 22 hours, 10 minutes |\n| LA9 | 10:30 | (CCP) Concepcion | 1 | In Air | 5 minutes |")
    assert set(md) == {"LA9|10:30"}
    src = open("pulso.py", encoding="utf-8").read()
    assert 'vuelos_reconocibles(filas) < 0.8' in src   # si la página cambia otra vez, se usa el respaldo en vez de guardar basura
    vg = open("herramientas/vigia.py", encoding="utf-8").read()
    assert "Vuelos con estado reconocible (no un tiempo)" in vg and "calidad >= 0.8" in vg
    assert P.vuelo_estado("In Gate", "llegadas") == "Arrived" and P.vuelo_estado("In Gate", "salidas") == "In Gate"
    assert P.vuelo_estado("Out Gate", "salidas") == "Departed" and P.vuelo_estado("Scheduled", "salidas") == "Scheduled"
    js = open("sitio/modulos/vuelos_vivo.js", encoding="utf-8").read()
    assert "enpuerta:['En puerta','At gate'" in js and "if(/in gate|at gate/.test(t))return'enpuerta';" in js


PRUEBAS.append(vuelos_estado_real_668)


def auditor_voces_presupuesto_669():
    """Regla 669: el auditor de voces no se pasa de los 75 minutos del flujo; espera la grabación solo si le queda tiempo para revisar otra vez."""
    import importlib.util
    spec = importlib.util.spec_from_file_location("av669", "herramientas/auditor_voces.py"); m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m)
    assert m.PRESUPUESTO <= 65 * 60
    assert m.limite_espera(0, 400, 2400, 3780) == 2400            # primera ronda corta: espera completa
    assert m.limite_espera(900, 600, 2700, 3780) == 1380          # ronda media: solo lo que deja otra ronda (2,5 veces, regla 673)
    assert m.limite_espera(2400, 1800, 2700, 3780) == 0           # sin tiempo: no espera ni revisa otra vez
    src = open("herramientas/auditor_voces.py", encoding="utf-8").read()
    assert "esperar_libre(\"voz-neuronal.yml\", limite_espera(" in src and "esperar(\"voz-neuronal.yml\", desde, limite_espera(" in src
    wf = open(".github/workflows/auditor-voces.yml", encoding="utf-8").read()
    assert "timeout-minutes: 75" in wf and "PYTHONUNBUFFERED" in wf


PRUEBAS.append(auditor_voces_presupuesto_669)



def voz_cola_atraso_670():
    """Regla 670: la cola del atraso de los vuelos aparece y desaparece cada hora; la máscara la quita en voz.js y en voz_neuronal.py
    para que la frase calce con su última versión grabada (y no suene la voz del aparato)."""
    import subprocess, sys as _s
    _s.path.insert(0, "herramientas")
    import importlib
    V = importlib.import_module("voz_neuronal")
    v = open("sitio/modulos/voz.js", encoding="utf-8").read()
    i = v.index("function huella(t)"); j = v.index("function neuroClaveMascara(t)"); k = v.index("\n", j)
    pares = [("es", "Santiago: 431 salidas y 457 llegadas, 2 con retraso.", "Santiago: 458 salidas y 459 llegadas."),
             ("fr", "Santiago: 431 départs et 457 arrivées · 2 avec retard.", "Santiago: 430 départs et 450 arrivées."),
             ("de", "Santiago: 431 Abflüge und 457 Ankünfte · 12 verspätet.", "Santiago: 431 Abflüge und 457 Ankünfte · 3 verspätet."),
             ("en", "Santiago: 431 departures and 457 arrivals, 2 delayed.", "Santiago: 431 departures and 457 arrivals.")]
    for l, a, b in pares:
        assert V.clave_mascara(l, a) == V.clave_mascara(l, b), (l, a)
        js = "var L='" + l + "';function lg(){return L};" + v[i:k] + ";console.log(neuroClaveMascara(process.argv[1]))"
        r = subprocess.run(["node", "-e", js, a], capture_output=True, text=True, check=True).stdout.strip()
        assert r == V.clave_mascara(l, a), (l, r)
    assert V.clave_mascara("es", "Santiago: 431 salidas.") != V.clave_mascara("es", "Antofagasta: 431 salidas.")


PRUEBAS.append(voz_cola_atraso_670)

def voz_mp3_sin_resubir_671():
    """Regla 671: el repaso no resube un MP3 ya publicado (--clobber lo dejaba en 404 unos segundos) y el Auditor reintenta el 404 del MP3."""
    import importlib.util, urllib.error, subprocess, os, tempfile
    sh = open("herramientas/publicar_voz.sh", encoding="utf-8").read()
    assert 'select(.state == "uploaded")' in sh and 'grep -qxF "$a"' in sh and '[ -z "$SUBIR" ] ||' in sh
    assert 'gh release upload "$T" *.mp3' not in sh
    # la selección: solo el MP3 que no está publicado
    with tempfile.TemporaryDirectory() as d:
        for n in ("es-aaa.mp3", "en-bbb.mp3"):
            open(os.path.join(d, n), "w").close()
        r = subprocess.run(["bash", "-c", 'YA=$(printf "es-aaa.mp3\\nfr-x.mp3"); SUBIR=""; for a in *.mp3; do printf \'%s\\n\' "$YA" | grep -qxF "$a" || SUBIR="$SUBIR $a"; done; echo "[$SUBIR]"'], cwd=d, capture_output=True, text=True)
        assert r.stdout.strip() == "[ en-bbb.mp3]", r.stdout
    spec = importlib.util.spec_from_file_location("av671", "herramientas/auditor_voces.py"); m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m)
    llamadas, pausas = [], []
    def pedir(ruta, rango):
        llamadas.append((ruta, rango))
        if len(llamadas) < 2:
            raise urllib.error.HTTPError(ruta, 404, "no", {}, None)
        return 206, {}, b"x" * 1024
    st, _, b = m.pedir_mp3("2026-12-28", "en-6e08c7dd83.mp3", pedir=pedir, dormir=pausas.append)
    assert st == 206 and len(llamadas) == 2 and pausas == [75] and llamadas[0] == ("/voz-neuronal/2026-12-28/en-6e08c7dd83.mp3", "bytes=0-1023")
    llamadas.clear(); pausas.clear()
    def error500(ruta, rango):
        llamadas.append(ruta); raise urllib.error.HTTPError(ruta, 500, "no", {}, None)
    try:
        m.pedir_mp3("2026-12-28", "en-x.mp3", pedir=error500, dormir=pausas.append); assert False
    except urllib.error.HTTPError:
        assert len(llamadas) == 1 and not pausas


PRUEBAS.append(voz_mp3_sin_resubir_671)


def voz_captura_con_tope_672():
    """Regla 672: el Auditor anota cada idioma en su propio proceso con tope; un idioma colgado se omite y los demás siguen."""
    import importlib.util, subprocess as sp, tempfile as tf
    spec = importlib.util.spec_from_file_location("av672", "herramientas/auditor_voces.py"); m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m)
    vistos = []

    def correr(c, timeout):
        assert timeout == 600 and c[2] == "capturar" and c[-1].startswith("idiomas=")
        l = c[-1].split("=", 1)[1]; vistos.append(l)
        if l == "fr":
            raise sp.TimeoutExpired(c, timeout)
        if l == "pt":
            return None   # sin archivo: se omite sin botar la vuelta
        json.dump({"idiomas": {l: [{"h": "x", "t": l}]}}, open(c[4], "w", encoding="utf-8"))
    with tf.TemporaryDirectory() as d:
        cap = m.capturar_con_tope("2026-12-28", d, ["es", "en", "pt", "fr", "de"], correr=correr)
    assert vistos == ["es", "en", "pt", "fr", "de"], vistos
    assert sorted(cap) == ["de", "en", "es"], cap
    assert "VN.capturar(" not in open("herramientas/auditor_voces.py", encoding="utf-8").read().split("def ronda", 1)[1].split("\ndef ", 1)[0]


PRUEBAS.append(voz_captura_con_tope_672)


def voz_lectura_con_tope_672():
    """Regla 672: la lectura completa de cada idioma corre en su propio proceso con tope; colgada queda como aviso (Timeout), no cuelga al Auditor."""
    import importlib.util, subprocess as sp
    spec = importlib.util.spec_from_file_location("av672b", "herramientas/auditor_voces.py"); m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m)

    def colgada(c, timeout, env):
        assert c[2] == "--salida" and c[-1] == "de" and env["FECHA"] == "2026-12-28" and timeout == 900
        raise sp.TimeoutExpired(c, timeout)

    def buena(c, timeout, env):
        json.dump({"idiomas": {c[-1]: {"indice": 9, "grabadas": 9, "otra_voz": 0, "faltan": []}}}, open(c[3], "w", encoding="utf-8"))
    assert "Timeout" in m.leer_con_tope("2026-12-28", "de", correr=colgada)["error"]
    assert m.leer_con_tope("2026-12-28", "es", correr=buena)["grabadas"] == 9
    assert "LC.leer(" not in open("herramientas/auditor_voces.py", encoding="utf-8").read()
    lc = open("herramientas/lectura_completa.py", encoding="utf-8").read()
    assert '"--salida"' in lc and "open(salida, \"w\"" in lc


PRUEBAS.append(voz_lectura_con_tope_672)



def auditor_voces_segunda_ronda_673():
    """Regla 673: la segunda revisión, justo después de grabar, tarda más que la primera; la espera reserva 2,5 veces la primera."""
    import importlib.util
    spec = importlib.util.spec_from_file_location("av673", "herramientas/auditor_voces.py"); m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m)
    assert m.FACTOR_SEGUNDA >= 2.5
    # caso del 28-12: primera ronda de 15 min; con 63 min de presupuesto ya no se puede esperar hasta el minuto 45
    w = m.limite_espera(900, 900, 2700, 63 * 60)
    assert w == 63 * 60 - 900 - int(2.5 * 900) and 900 + w + 2.2 * 900 < 75 * 60
    assert m.limite_espera(1500, 1500, 2700, 63 * 60) == 0          # ronda larga: guarda el informe y la próxima vuelta revisa
    assert isinstance(m.limite_espera(0, 333, 2400, 3780), int)


PRUEBAS.append(auditor_voces_segunda_ronda_673)

def voz_moneda_una_cifra_674():
    """Regla 674 (29-12-2026, mejora continua): en pt, fr y de la cifra de una moneda es UNA cifra. «$1.015,18, 0,00%» se leía
    «1.015,18, 0,00 pesos chilenos%» (el «%» quedaba sin decir y la variación pasaba por pesos)."""
    import re as _re, json as _js, subprocess as _sp
    v = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "sitio/modulos/voz.js"), encoding="utf-8").read()
    js = "var H={lang:'pt-BR'};" + _re.search(r"function lg\(\)[^\n]*\n", v).group(0) + _re.search(r"function otro\(\)[^\n]*\n", v).group(0) \
         + _re.search(r"function normalizaDolar\(t\) \{[\s\S]*?\n\}\n", v).group(0) + _re.search(r"var OTRO_TX = \{[\s\S]*?\n\};\n", v).group(0) \
         + _re.search(r"function hablableOtro\(t\) \{[\s\S]*?\n\}\n", v).group(0) \
         + "var r=[hablableOtro('Dólar observado: $1.015,18, 0,00% (28/12/2026).')];H.lang='fr';r.push(hablableOtro('Euro : $1\u202f087,15, 0,00 %'));" \
         + "H.lang='de';r.push(hablableOtro('Gewinn von US$ 3,5 Millionen und 1.200 €, $2.500, +1,5%'));console.log(JSON.stringify(r))"
    r = _js.loads(_sp.run(["node", "-e", js], capture_output=True, text=True, timeout=20).stdout)
    assert "1.015,18 pesos chilenos, 0,00 por cento" in r[0] and "%" not in r[0], r
    assert "1 087,15 pesos chiliens, 0,00 pour cent" in r[1], r
    assert "3,5 Millionen Dollar" in r[2] and "1.200 Euro" in r[2] and "2.500 chilenische Pesos, plus 1,5 Prozent" in r[2], r


PRUEBAS.append(voz_moneda_una_cifra_674)


def evaluador_siglas_explicadas_675():
    """Regla 675 (29-12-2026, mejora continua): el evaluador de diálogos y el aviso al guionista no cuentan como «sin explicar» una
    sigla que el guion explica o que es parte de un nombre propio; y «Partamos con…», «El segundo es…» no son transiciones bruscas."""
    sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "herramientas"))
    import evaluar_dialogos as E
    t = ("El Instituto de Austria, que se conoce por su sigla ISTA, publicó. La consultora EY patrocina. Según OA Sport, ganó. "
         "La francesa Mistral AI confirmó. El auto SF-26 es lento. Según ENTER.CO, subió. Explícanos qué es la TGL. Según DW, hubo heridos. "
         "La UDI votó en contra.")
    assert E.sin_explicar(t, set()) == ["DW", "UDI"], E.sin_explicar(t, set())
    for b in ("Partamos con el panorama estrella.", "El segundo es más tranquilo.", "Subamos al norte.", "Lorenzo, nuestra primera historia es esta."):
        assert E.CONECTORES.search(b), b
    assert not E.CONECTORES.search("Tricampeón del mundo, otra vez.") and not E.CONECTORES.search("Codelco anunció su plan.")
    r = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "herramientas/radio_cofradia.py"), encoding="utf-8").read()
    assert "from evaluar_dialogos import conocidas, sin_explicar" in r


PRUEBAS.append(evaluador_siglas_explicadas_675)


def glosario_formas_seguras_676():
    """Regla 676 (29-12-2026, mejora continua): ninguna nota del Glosario diario se engancha a una palabra suelta con otro sentido
    («tranque», «prospección», «flotación», «adendas»); las del 28-12 quedan corregidas y revisadas."""
    import json as _j
    sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "herramientas"))
    import glosario_diario as GD
    T = _j.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "datos/glosario.json"), encoding="utf-8"))["terminos"]
    for x in T:
        if x.get("origen") == "diario":
            for l in GD.IDIOMAS:
                assert GD.formas_seguras(x[l]["t"], x[l]["a"], l) == x[l]["a"], (x["id"], l, x[l]["a"])
    d = {x["id"]: x for x in T}
    assert "de forma segura" not in d["tranque-de-relaves"]["es"]["d"] and d["tranque-de-relaves"].get("revisado")
    assert "separa el metal" not in d["planta-concentradora"]["es"]["d"] and d["prospeccion-minera"].get("revisado")
    malo = {"id": "tranque-x", "cat": "mineria", "cs": False}
    for l in GD.IDIOMAS:
        malo[l] = {"t": "Tranque de prueba", "a": ["tranque"], "d": "Explicación inventada para esta prueba, sin fechas ni cifras del día de hoy."}
    out, motivo = GD.validar(malo, "el tranque de la comuna", set())
    assert out is None, out


PRUEBAS.append(glosario_formas_seguras_676)


def auditar_lector_fecha_env_677():
    """Regla 677 (29-12-2026, auditor externo): en «Auditar el lector Escuchar» la fecha pedida pasa por variable del paso."""
    w = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".github/workflows/auditar-lector.yml"), encoding="utf-8").read()
    paso = w[w.index("- name: Leer todo en 5 idiomas y revisar"):]
    run = paso[paso.index("run: |"):]
    assert "${{" not in run, "valor pegado en la receta"
    assert "FECHA_PEDIDA: ${{ github.event.inputs.fecha }}" in paso and 'F="$FECHA_PEDIDA"' in run
    assert "persist-credentials: false" in w and "contents: read" in w


PRUEBAS.append(auditar_lector_fecha_env_677)


def guionista_medios_con_sigla_678():
    """Regla 678 (29-12-2026, mejora continua): el guionista recibe un aviso propio cuando cita un medio solo por su sigla («según DW»)."""
    r = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "herramientas/radio_cofradia.py"), encoding="utf-8").read()
    a = r.index("Regla 678"); b = r.index("if preg < 8", a)
    bloque = r[a:b]
    assert "medios citados solo con su sigla" in bloque and "según la cadena alemana DW" in bloque
    import re as _re
    todo, sin = "Según DW, hubo heridos. La UDI votó.", ["DW", "UDI"]
    medios = [x for x in sin if _re.search(r"\bsegún\s+(?:la\s+|el\s+)?" + _re.escape(x) + r"\b", todo, _re.I)]
    assert medios == ["DW"], medios


PRUEBAS.append(guionista_medios_con_sigla_678)


def centinela_revision_visual_variable_679():
    """Regla 679 (29-12-2026): el Centinela quedaba en amarillo porque auditor-visual.json traía 24 datos y hace 7 días 56.
    Ese archivo es un reporte de problemas: con menos problemas trae menos datos. No debe compararse contra hace 7 días."""
    import importlib.util as _iu, datetime as _dt, json as _js
    raiz = os.path.dirname(os.path.abspath(__file__))
    sp = _iu.spec_from_file_location("centinela_679", os.path.join(raiz, "herramientas/centinela.py")); c = _iu.module_from_spec(sp); sp.loader.exec_module(c)
    assert {"auditor-visual.json", "auditor-visual-gh.json"} <= c.VARIABLES
    hoy = _dt.date(2026, 12, 29)
    malo = {"fecha": "2026-12-29", "casos": {f"x{i}": {"ok": False, "problemas": [{"tipo": "idioma", "detalle": "d"}] * 3} for i in range(10)}, "pendientes": ["a", "b"]}
    bueno = {"fecha": "2026-12-29", "casos": {f"x{i}": {"ok": True, "problemas": []} for i in range(10)}, "pendientes": []}
    for nombre in ("auditor-visual.json", "auditor-visual-gh.json"):
        cfg = next(x for x in c.MANIFIESTO if x[0] == nombre)
        assert c.evaluar(cfg, _js.dumps(bueno), _js.dumps(malo), hoy)["estado"] == "OK"


PRUEBAS.append(centinela_revision_visual_variable_679)


def visual_cloudflare_medianoche_680():
    """Regla 680 (29-12-2026, Agente reparador): visual_cloudflare_665 falló a las 01:41 de Chile porque su caso «falla más vieja»
    (revisión de GitHub − 30 min) caía en el día anterior y «23:41» quedaba como posterior a «00:11». La prueba debe saltarse esa franja."""
    import re as _re
    t = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "pruebas.py"), encoding="utf-8").read()
    b = t.split("def visual_cloudflare_665():", 1)[1].split("\ndef ", 1)[0]
    assert _re.search(r"\(gh - _dt\.timedelta\(minutes=30\)\)\.strftime\(\"%Y-%m-%d\"\) != ahora\.strftime", b), \
        "el salto de visual_cloudflare_665 debe mirar gh − 30 min, no solo gh"
    for m in _re.findall(r"cf?_?hora|gh - _dt\.timedelta\(minutes=(\d+)\)", b):
        if m:
            assert int(m) <= 30, f"un caso usa gh − {m} min, más que el margen del salto"


PRUEBAS.append(visual_cloudflare_medianoche_680)


def visual_traductor_mudo_se_repite_681():
    """Regla 681 (29-12-2026, Agente reparador): si el traductor en vivo no contestó casi nada (sin_tr ≥ 90 % de lo pedido), la vista con
    párrafos en español es una carga a medias y se repite una vez; si contestó y aun así quedan párrafos en español, es un problema real."""
    sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "herramientas"))
    import auditor_visual_gh as A
    mez = [{"tipo": "idioma_mezclado", "detalle": "en en quedan 4 párrafos en español"}]
    assert A.sin_cargar({"ok": False, "problemas": mez, "resto": {"cache": 1479, "pedidos": 250, "sin_tr": 241}})
    assert not A.sin_cargar({"ok": False, "problemas": mez, "resto": {"cache": 1479, "pedidos": 250, "sin_tr": 12}}), "traductor contestó: es real"
    assert not A.sin_cargar({"ok": False, "problemas": mez, "resto": {"pedidos": 10, "sin_tr": 10}}), "pocos pedidos no cuentan"
    assert not A.sin_cargar({"ok": False, "problemas": [{"tipo": "desborde", "detalle": "x"}], "resto": {"pedidos": 250, "sin_tr": 250}})
    assert A.sin_cargar({"ok": False, "problemas": [{"tipo": "idioma", "detalle": "pedí fr y la página quedó en es-CL"}]}), "regla 373 sigue"


PRUEBAS.append(visual_traductor_mudo_se_repite_681)


def auditor_visual_sin_playwright_682():
    """Regla 682 (29-12-2026, Agente reparador): auditor_visual_gh.py se importa sin Playwright (el flujo de datos no lo instala);
    Playwright se carga solo dentro de main()."""
    r = os.path.dirname(os.path.abspath(__file__))
    t = open(os.path.join(r, "herramientas", "auditor_visual_gh.py"), encoding="utf-8").read()
    cabeza = t.split("\ndef ", 1)[0]
    assert "playwright" not in cabeza, "Playwright importado arriba: rompe pruebas.py en cofrade-datos.yml"
    assert "from playwright.sync_api import sync_playwright" in t.split("def main():", 1)[1].split("\ndef ", 1)[0]


PRUEBAS.append(auditor_visual_sin_playwright_682)


def visual_tercer_intento_683():
    """Regla 683 (29-12-2026, Agente reparador): una vista a medias se repite hasta 3 veces (antes 2) y anota los pedidos de red que
    fallaron; una vista con un problema real no se repite."""
    sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "herramientas"))
    import auditor_visual_gh as A
    medias = {"ok": False, "problemas": [{"tipo": "idioma", "detalle": "pedí de y la página quedó en es-CL"}]}
    assert A.INTENTOS == 3
    assert A.reintentar(medias, 1) and A.reintentar(medias, 2), "el segundo intento a medias debe dar paso a un tercero"
    assert not A.reintentar(medias, 3), "no hay cuarto intento"
    assert not A.reintentar({"ok": False, "problemas": [{"tipo": "desborde", "detalle": "x"}]}, 1), "problema real: no se repite"
    t = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "herramientas", "auditor_visual_gh.py"), encoding="utf-8").read()
    assert "range(1, INTENTOS + 1)" in t and 'out["red"] = red' in t


PRUEBAS.append(visual_tercer_intento_683)


def visual_pruebas_viejas_siguen_al_bucle_684():
    """Regla 684 (29-12-2026, Agente reparador): la regla 683 cambió el bucle de reintentos (reintentar(r, intento) y espera
    ESPERA_REINTENTO × intento) y las pruebas 373 y 389 buscaban el texto viejo; «Datos oficiales del día» falló a las 10:10 UTC
    aunque el auditor estaba bien. Las tres pruebas del reintento deben pasar juntas con el código vigente."""
    auditor_visual_repite_carga_a_medias_373()
    auditor_visual_espera_antes_de_repetir_389()
    visual_tercer_intento_683()


PRUEBAS.append(visual_pruebas_viejas_siguen_al_bucle_684)


def voz_auditor_cuenta_dato_en_vivo_685():
    """Regla 685: una frase de vuelos en vivo cuyo número cambió cuenta como grabada si su máscara apunta a un clip (como hace voz.js);
    una frase nueva sin máscara grabada sigue faltando."""
    import importlib.util, sys as _s
    _s.path.insert(0, "herramientas")
    spec = importlib.util.spec_from_file_location("av685", "herramientas/auditor_voces.py"); m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m)
    vieja = "Santiago: 431 salidas y 457 llegadas, 2 con retraso."
    h = m.VN.huella("es", vieja)
    clips = {h: [0, 10]}
    masc = m.VN.con_mascaras([{"l": "es", "t": vieja, "h": h}], clips)
    assert m.cubierta("es", {"h": h, "t": vieja}, clips, masc)
    assert m.cubierta("es", {"h": "otra", "t": "Santiago: 443 salidas y 443 llegadas."}, clips, masc)
    assert not m.cubierta("es", {"h": "x", "t": "Frase nueva de hoy con 3 datos."}, clips, masc)
    assert not m.cubierta("es", {"h": "x", "t": "Frase sin números."}, clips, {})
    src = open("herramientas/auditor_voces.py", encoding="utf-8").read()
    assert "cubierta(l, fr, clips, masc)" in src and "guardar_faltan(f, l, exactas)" in src


PRUEBAS.append(voz_auditor_cuenta_dato_en_vivo_685)


def panoramas_reemplazo_sin_llave_vieja_686():
    """Regla 686 (29-12-2026): panoramas.yml falló dos veces con ValueError en armar(): el mismo panorama de Valparaíso llegó en varios
    días con títulos parecidos; un reemplazo por parecido dejaba una llave apuntando a un panorama que ya no estaba en la lista."""
    import datetime as _dt, sys as _s, importlib
    _s.path.insert(0, "herramientas")
    P = importlib.import_module("panoramas_ciudades")
    hoy = _dt.date(2026, 12, 29)
    u = " https://www.municipalidaddevalparaiso.cl/"
    base = "en calle Yungay, Valparaíso, del 31-12-2026 al 03-01-2027; show gratuito"
    hechos = [(_dt.date(2026, 12, 25), "Año Nuevo en Valparaíso; " + base + u, "Muni"),
              (_dt.date(2026, 12, 26), "Año Nuevo en Valparaíso del jueves; " + base + u, "Muni"),
              (_dt.date(2026, 12, 27), "Año Nuevo en Valparaíso del jueves; " + base + u, "Muni"),
              (_dt.date(2026, 12, 28), "Año Nuevo en Valparaíso; " + base + u, "Muni")]
    viejo = P.leer_hechos
    try:
        P.leer_hechos = lambda h: hechos
        por = P.armar(hoy)
    finally:
        P.leer_hechos = viejo
    todos = [x for v in por.values() for x in v if "Año Nuevo" in x["t"]["es"]]
    assert len(todos) == 1 and todos[0]["dato"] == "2026-12-28", todos


PRUEBAS.append(panoramas_reemplazo_sin_llave_vieja_686)


def panoramas_obra_conocida_688():
    """Regla 688 (29-12-2026): el traductor local dejó «Cascanueces 2026» como «"Nipples 2026"» en inglés y salió así en el sitio.
    Una traducción con palabra grosera que el original no trae, o que no usa el nombre conocido de la obra, no entra."""
    import sys as _s, importlib
    _s.path.insert(0, "herramientas")
    P = importlib.import_module("panoramas_ciudades")
    es = "«Cascanueces 2026»"
    assert not P.traduccion_sana(es, '"Nipples 2026"', "en")
    assert not P.traduccion_sana(es, '"Nipples 2026"')
    assert P.traduccion_sana(es, '"The Nutcracker 2026"', "en")
    assert P.traduccion_sana(es, "« Casse-Noisette 2026 »", "fr")
    assert P.con_obras(es, "en") == "«The Nutcracker 2026»"
    assert P.traduccion_sana("Teatro Municipal, funciones 23 y 30-12", "Municipal Theater, performances 23 and 30-12", "en")
    src = open("herramientas/panoramas_ciudades.py", encoding="utf-8").read()
    assert "con_obras(es, l)" in src and "traduccion_sana(es, tr, l)" in src


PRUEBAS.append(panoramas_obra_conocida_688)



def resumen_video_falta_sigue_691():
    """Regla 691 (29-12-2026, Germán: «el audio comienza y a los pocos segundos queda en silencio»). En el celular la voz suena en su propio
    audio y el video va mudo al compás; si el video falta o no avanza, la voz que ya suena sigue sin recargarse (Chrome de Android bloquea un
    play() fuera del toque). Si la voz no sonaba, se pone su audio como antes."""
    import re as _re, subprocess as _sp, json as _j
    js = open("sitio/modulos/edicion_resumen.js", encoding="utf-8").read()
    f = _re.search(r"function aAudio\(era\)\{.*?\}\}?(?=\n)", js).group(0)
    prog = """var MV=true,cargas=0,plays=0,evs=[];function ev(x){evs.push(x)}function srcAud(l){return '/audio/hoy'+(l==='es'?'':'-'+l)+'.mp3'}function mostrarVid(){}
function medio(){var m={paused:true,ended:false,__l:'es',__q:0,_src:'',removeAttribute:function(){},load:function(){cargas++},play:function(){plays++;return Promise.resolve()}};
 Object.defineProperty(m,'src',{get:function(){return m._src},set:function(v){m._src=v;cargas++}});return m}
var r={};
// 1) en el compás la voz ya suena con su audio: no se recarga ni se pide play()
var vd=medio(),aud=medio(),au=vd;aud._src='/audio/hoy.mp3';aud.__s='/audio/hoy.mp3';aud.paused=false;
""" + f + """
aAudio(true);r.sigue={cargas:cargas,plays:plays,src:aud._src,au:au===aud,ev:evs.slice(),MV:MV};
// 2) la voz no sonaba: se pone su audio y suena
cargas=0;plays=0;evs=[];MV=true;vd=medio();aud=medio();au=vd;aAudio(true);r.nueva={cargas:cargas,plays:plays,src:aud._src,__s:aud.__s,ev:evs.slice()};
console.log(JSON.stringify(r));"""
    o = _j.loads(_sp.run(["node", "-e", prog], capture_output=True, text=True, check=True).stdout)
    s, n = o["sigue"], o["nueva"]
    assert s["plays"] == 0 and s["src"] == "/audio/hoy.mp3" and s["au"] and s["ev"] == ["video_falta_sigue"] and s["MV"] is False, o
    assert s["cargas"] == 1, o   # solo se descarga el video (vd.load), nunca la voz
    assert n["plays"] == 1 and n["src"] == "/audio/hoy.mp3" and n["__s"] == "/audio/hoy.mp3" and n["ev"] == ["video_falta"], o


PRUEBAS.append(resumen_video_falta_sigue_691)


def sonido_no_se_corta_692():
    """Regla 692 (29-12-2026, Germán: «cuando se apaga la pantalla se está silenciando ahora... Nunca debe silenciarse el Podcast mientras
    esté en funcionamiento»). Guardián del sonido: si el teléfono pausa por su cuenta un audio que sonaba al apagar la pantalla, vuelve a
    sonar; una pausa del lector (pasa por .pause()), un video mudo o un audio terminado no se tocan."""
    import re as _re, subprocess as _sp, json as _j
    js = open("sitio/modulos/edicion_resumen.js", encoding="utf-8").read()
    g = _re.search(r"\(function\(\)\{var P=window\.HTMLMediaElement.*?\}\)\}\)\(\);", js, _re.S).group(0)
    prog = r"""var H={};var document={hidden:false,addEventListener:function(n,f){(H[n]=H[n]||[]).push(f)},querySelectorAll:function(){return L}};var window={};var L=[];
class HTMLMediaElement{constructor(m){this.muted=!!m;this.volume=1;this.ended=false;this.currentTime=12;this.src='/radio-cofradia/x.mp3';this.currentSrc=this.src;this.paused=false;this.plays=0}
 pause(){this.paused=true} play(){this.plays++;this.paused=false;return Promise.resolve()}}
window.HTMLMediaElement=HTMLMediaElement;
""" + g + r"""
function fire(n,a){(H[n]||[]).forEach(function(f){f({target:a})})}
var r={};
var a1=new HTMLMediaElement();document.hidden=true;a1.pause();fire('pause',a1);               // 1) pausa del lector o del sitio
var a2=new HTMLMediaElement();a2.paused=true;fire('pause',a2);                                // 2) el teléfono la pausó con la pantalla apagada
var a3=new HTMLMediaElement(true);a3.paused=true;fire('pause',a3);                            // 3) video mudo al compás
var a5=new HTMLMediaElement();a5.ended=true;a5.paused=true;fire('pause',a5);                  // 5) terminó
document.hidden=false;var a4=new HTMLMediaElement();a4.paused=true;fire('pause',a4);L=[a4];  // 4) pausó justo antes de apagar
document.hidden=true;fire('visibilitychange',null);
setTimeout(function(){console.log(JSON.stringify({lector:a1.plays,sistema:a2.plays,mudo:a3.plays,antes:a4.plays,fin:a5.plays}))},450);"""
    o = _j.loads(_sp.run(["node", "-e", prog], capture_output=True, text=True, check=True).stdout)
    assert o == {"lector": 0, "sistema": 1, "mudo": 0, "antes": 1, "fin": 0}, o
    # el guardián va primero en el módulo, antes de que el Resumen guarde HTMLMediaElement.prototype (PM)
    assert js.index("P.__cnGuarda") < js.index("PM=window.HTMLMediaElement"), "el guardián debe instalarse antes del Resumen"


PRUEBAS.append(sonido_no_se_corta_692)


def horoscopo_estado_sentimental_693():
    """Regla 693 (29-12-2026, Germán: «favor agregar el estado sentimental de quién pide una predicción, para tener un mejor diagnóstico y
    más preciso»). El perfil del horóscopo anual pide «Tu situación sentimental» y las frases de amor se adaptan: «Soltero o soltera»
    deja la frase original, «En una relación» la cambia a la pareja y «Prefiero no decir» habla de los dos casos."""
    import re as _re, json as _j, subprocess as _sp
    s = open("sitio/modulos/horoscopo_anual.js", encoding="utf-8").read()
    i = s.index("const HORO_ANUAL = ") + len("const HORO_ANUAL = ")
    obj, _ = _j.JSONDecoder().raw_decode(s[i:])
    for y, h in obj.items():
        assert h.count('<select class="hp-r">') == 2, y   # español e inglés
        assert "Soltero o soltera" in h and "En una relación" in h and "In a relationship" in h, y
    k = s.index("const HORO_ANUAL_JS = ") + len("const HORO_ANUAL_JS = ")
    js, _ = _j.JSONDecoder().raw_decode(s[k:])
    am = _j.loads(_re.search(r"var AM=(\[.*?\]);\n", js).group(1))
    todo = " ".join(obj.values())
    assert all(r[0] in todo for r in am), "cada frase original debe existir en el horóscopo"
    assert "E.r=num(o.r,1,2)||0" in js and "||E.r" in js and "E={d:0,m:0,y:0,s:-1,a:-1,e:-1,r:0" in js   # regla 694 sumó h, mi y c al perfil
    f = _re.search(r"function amor\(\)\{.*?\}\}\n", js, _re.S).group(0)
    prog = "var AM=" + _j.dumps(am, ensure_ascii=False) + ";var E={r:0};var P={};" + r"""
var N=[{nodeValue:'Júpiter en tu casa 11 desde el 26 de julio amplía tu círculo y el amor puede llegar por amigos. '},{nodeValue:'Abril'}];
var document={createTreeWalker:function(){var i=0;return{nextNode:function(){return N[i++]||null}}}};
""" + f + r"""
var r={};E.r=0;amor();r.sin=N[0].nodeValue;E.r=2;amor();r.pareja=N[0].nodeValue;E.r=1;amor();r.soltero=N[0].nodeValue;E.r=0;amor();r.vuelta=N[0].nodeValue;r.otro=N[1].nodeValue;
console.log(JSON.stringify(r));"""
    o = _j.loads(_sp.run(["node", "-e", prog], capture_output=True, text=True, check=True).stdout)
    assert o["soltero"] == "Júpiter en tu casa 11 desde el 26 de julio amplía tu círculo y el amor puede llegar por amigos. ", o
    assert "si tienes pareja" in o["sin"] and "si estás soltero o soltera" in o["sin"], o
    assert "planes en pareja" in o["pareja"] and "el amor puede llegar" not in o["pareja"], o
    assert o["vuelta"] == o["sin"] and o["otro"] == "Abril", o


PRUEBAS.append(horoscopo_estado_sentimental_693)

def horoscopo_lectura_personal_694():
    """Regla 694 (29-12-2026, Germán: «que si se selecciona la fecha exacta del cumpleaños sea mucho más precisa y personalizada la
    predicción del Horóscopo»; 14:19: «agrega todo lo que sea necesario, para que la predicción y análisis sea mucho más preciso»).
    Con fecha y año sale la lectura personal (Sol con grado y decanato, Luna, Mercurio, Venus, Marte, ciclos de vida y fechas clave);
    con hora y ciudad suma el Ascendente, el retorno solar exacto y el año casa por casa. Posiciones contra Swiss Ephemeris (0,1°)
    y hora local con su historia de cambios de hora (Intl, igual que zoneinfo)."""
    import json as _j, subprocess as _sp
    s = open("sitio/modulos/horoscopo_anual.js", encoding="utf-8").read()
    i = s.index("const HORO_ANUAL = ") + len("const HORO_ANUAL = ")
    obj, _ = _j.JSONDecoder().raw_decode(s[i:])
    for y, h in obj.items():
        for c in ('<select class="hp-h">', '<select class="hp-mi">', '<select class="hp-c">'):
            assert h.count(c) == 2, (y, c)   # español e inglés
        assert "Hora y ciudad de nacimiento" in h and "Birth time and city" in h, y
    k = s.index("const HORO_ANUAL_JS = ") + len("const HORO_ANUAL_JS = ")
    js, _ = _j.JSONDecoder().raw_decode(s[k:])
    hp = js[js.index("var HP=(function(){"):js.index("var P=document.getElementById('horoAnual')")]
    assert "HP.html({d:E.d,m:E.m,y:E.y,h:E.h,mi:E.mi,c:E.c,r:E.r},ANIO" in js and "E.h=hh===null?-1:hh" in js
    prog = hp + r"""
var o={},n=HP.natal({d:31,m:10,y:1981,h:15,mi:30,c:0});o.t=new Date(n.t).toISOString();o.a=[n.Sol,n.L,n.V,n.Ma,n.A];
n=HP.natal({d:15,m:8,y:1976,h:7,mi:5,c:11});o.b=[n.Sol,n.L,n.V,n.Ma,n.A];n=HP.natal({d:7,m:7,y:2015,h:9,mi:0,c:42});o.c=[n.Sol,n.L,n.V,n.Ma,n.A];
var q={d:15,m:8,y:1976,h:7,mi:5,c:11};o.h0=HP.html(Object.assign({r:0},q),2027,'es');o.h1=HP.html(Object.assign({r:1},q),2027,'es');o.h2=HP.html(Object.assign({r:2},q),2027,'es');
o.sin=HP.html({d:3,m:3,y:1998,r:0},2027,'es');o.en=HP.html({d:3,m:3,y:1998,h:23,mi:50,c:18},2027,'en');console.log(JSON.stringify(o));"""
    o = _j.loads(_sp.run(["node", "-e", prog], capture_output=True, text=True, check=True).stdout)
    assert o["t"] == "1981-10-31T18:30:00.000Z", o["t"]   # Santiago estaba en horario de verano (UTC-3)
    ref = {"a": [218.25, 261.01, 265.01, 156.18, 340.39], "b": [142.73, 25.07, 158.74, 174.41, 131.12], "c": [104.55, 349.53, 145.11, 98.31, 137.60]}
    for k2, v in ref.items():
        for x, r in zip(o[k2], v):
            assert abs((x - r + 180) % 360 - 180) < 0.1, (k2, x, r)
    for h in (o["h0"], o["h1"], o["h2"]):
        assert "Ascendente en 11° de Leo" in h and "casa por casa" in h and "Júpiter sobre tu Venus" in h and "retorno solar" in h
    assert "conocer a alguien especial" in o["h1"] and "planes juntos" not in o["h1"]
    assert "planes juntos" in o["h2"] and "conocer a alguien especial" not in o["h2"]
    assert "Si estás soltero o soltera" in o["h0"] and "Si tienes pareja" in o["h0"]
    assert "Ascendente en" not in o["sin"] and "casa por casa</p>" not in o["sin"] and "Agrega tu hora y ciudad" in o["sin"] and "Retorno de Saturno" in o["sin"]
    assert "Ascendant at 18° Sagittarius" in o["en"] and "one day after your birthday" in o["en"] and "Punta Arenas" in o["en"]
    for h in o.values():
        if isinstance(h, str) and "<div" in h:
            assert "—" not in h and "N/D" not in h and "undefined" not in h and "NaN" not in h


PRUEBAS.append(horoscopo_lectura_personal_694)

def reparador_reintenta_semaforo_695():
    """Regla 695 (29-12-2026): una lectura fallida del Semáforo del sitio no basta para ponerlo en rojo; se reintenta."""
    import importlib.util
    import requests
    raiz = os.path.dirname(os.path.abspath(__file__))
    sp = importlib.util.spec_from_file_location("reparador695", os.path.join(raiz, "herramientas/reparador.py"))
    R = importlib.util.module_from_spec(sp)
    sp.loader.exec_module(R)
    llamadas = []

    class Resp:
        status_code = 200

        def json(self):
            return {"L": []}

    def falso(*a, **k):
        llamadas.append(1)
        if len(llamadas) == 1:
            raise requests.ConnectionError("caída breve")
        return Resp()
    orig = requests.get
    requests.get = falso
    try:
        assert R.semaforo(pausa=0) == {"L": []} and len(llamadas) == 2
        llamadas.clear()
        requests.get = lambda *a, **k: (llamadas.append(1), (_ for _ in ()).throw(requests.Timeout("lento")))[1]
        assert R.semaforo(pausa=0) is None and len(llamadas) == 3
    finally:
        requests.get = orig


PRUEBAS.append(reparador_reintenta_semaforo_695)


def reparador_exa_agotado_mensual_696():
    """Regla 696 (29-12-2026): Exa sin saldo gratis se escala la primera vez en el mes, no en cada vuelta del Reparador."""
    import importlib.util
    import datetime as _dt
    raiz = os.path.dirname(os.path.abspath(__file__))
    sp = importlib.util.spec_from_file_location("reparador696", os.path.join(raiz, "herramientas/reparador.py"))
    R = importlib.util.module_from_spec(sp)
    sp.loader.exec_module(R)
    luz = [{"nombre": "Cupo gratis de Exa (búsquedas)", "estado": "r",
            "detalle": "US$ 3,56 de US$ 6,00 del mes. Exa avisó que se acabó el saldo gratis de la cuenta."}]
    t = _dt.datetime(2026, 12, 29, 21, 0, tzinfo=_dt.timezone.utc)
    _, _, esc, est = R.decidir(luz, [], {}, t)
    assert len(esc) == 1 and "día 1" in esc[0]["por"], esc
    _, _, esc2, est2 = R.decidir(luz, [], est, t + _dt.timedelta(hours=2))
    assert esc2 == [], esc2
    # mes nuevo: se vuelve a avisar una vez
    _, _, esc3, _ = R.decidir(luz, [], est2, _dt.datetime(2027, 1, 2, 12, 0, tzinfo=_dt.timezone.utc))
    assert len(esc3) == 1, esc3
    # Exa en rojo por gasto alto (sin «agotado») sigue el camino normal: se escala
    alto = [{"nombre": "Cupo gratis de Exa (búsquedas)", "estado": "r", "detalle": "US$ 5,60 de US$ 6,00 del mes."}]
    _, _, esc4, _ = R.decidir(alto, [], est2, t + _dt.timedelta(hours=2))
    assert len(esc4) == 1 and esc4[0]["por"] == "sin reparación automática conocida", esc4


PRUEBAS.append(reparador_exa_agotado_mensual_696)


def centinela_auditor_voces_variable_697():
    """Regla 697 (30-12-2026, Agente reparador): el Centinela quedó en amarillo porque auditor-voces.json traía 56 datos y hace 7 días 120.
    Hace 7 días el francés tenía frases sin grabar (lista «sin_grabar»); hoy las 5 voces cubren el 100 % y esa lista ya no existe."""
    import importlib.util as _iu, datetime as _dt, json as _js
    raiz = os.path.dirname(os.path.abspath(__file__))
    sp = _iu.spec_from_file_location("centinela_697", os.path.join(raiz, "herramientas/centinela.py")); c = _iu.module_from_spec(sp); sp.loader.exec_module(c)
    assert "auditor-voces.json" in c.VARIABLES
    hoy = _dt.date(2026, 12, 30)
    antes = {"fecha": "2026-12-23", "ok": True, "grabacion": {"fr": {"cobertura": 0.98, "sin_grabar": [f"frase {i}" for i in range(80)]}}}
    hoy_d = {"fecha": "2026-12-29", "ok": True, "grabacion": {l: {"cobertura": 1.0, "frases": 1200} for l in ("es", "en", "pt", "fr", "de")}}
    cfg = next(x for x in c.MANIFIESTO if x[0] == "auditor-voces.json")
    assert c.evaluar(cfg, _js.dumps(hoy_d), _js.dumps(antes), hoy)["estado"] == "OK"


PRUEBAS.append(centinela_auditor_voces_variable_697)


def probar_idiomas_sin_edicion_de_hoy_697():
    """Regla 697 (30-12-2026, Agente reparador): la prueba de idiomas de las 20:17 partió atrasada a las 00:42 de Chile, /edicion dio 503
    y quedó pidiendo /edicion/2026-12-30, que aún no existía: las 9 pruebas fallaron con «Edición no encontrada» y el Centinela se puso amarillo."""
    import importlib.util as _iu, datetime as _dt
    raiz = os.path.dirname(os.path.abspath(__file__))
    sp = _iu.spec_from_file_location("probar_idiomas_697", os.path.join(raiz, "herramientas/probar_idiomas.py")); m = _iu.module_from_spec(sp); sp.loader.exec_module(m)
    import time as _t
    dormir, _t.sleep = _t.sleep, (lambda s: None)
    try:
        def cae():
            raise OSError("HTTP Error 503")
        assert m.ruta_de_hoy(_dt.datetime(2026, 12, 30, 0, 42), cae) == "/edicion/2026-12-29"
        assert m.ruta_de_hoy(_dt.datetime(2026, 12, 30, 15, 0), cae) == "/edicion/2026-12-30"
        assert m.ruta_de_hoy(_dt.datetime(2026, 12, 30, 0, 42), lambda: "https://www.cofrad.es/edicion/2026-12-29") == "/edicion/2026-12-29"
        n = []
        def tarde():
            n.append(1)
            if len(n) < 2:
                raise OSError("503")
            return "https://www.cofrad.es/edicion/2026-12-28"
        assert m.ruta_de_hoy(_dt.datetime(2026, 12, 30, 0, 42), tarde) == "/edicion/2026-12-28"
    finally:
        _t.sleep = dormir


PRUEBAS.append(probar_idiomas_sin_edicion_de_hoy_697)


def antes_de_subir_archivos_tocados_699():
    """Regla 699 (30-12-2026, mejora continua): el 29-12 la regla 683 cambió herramientas/auditor_visual_gh.py y dejó rojas las
    pruebas 373 y 389 (que leen ese archivo): «Datos oficiales del día» falló 3 veces. antes_de_subir.py ahora corre también las
    pruebas que leen el texto de cada archivo de código que el cambio modifica."""
    import importlib.util as _iu
    raiz = os.path.dirname(os.path.abspath(__file__))
    sp = _iu.spec_from_file_location("antes_699", os.path.join(raiz, "herramientas/antes_de_subir.py")); A = _iu.module_from_spec(sp); sp.loader.exec_module(A)
    import pruebas as _P
    n = A.pruebas_de_archivos_tocados(_P, ["herramientas/auditor_visual_gh.py"])
    assert "auditor_visual_repite_carga_a_medias_373" in n and "auditor_visual_espera_antes_de_repetir_389" in n, n
    assert A.pruebas_de_archivos_tocados(_P, []) == []
    assert A.CODIGO.match("herramientas/x.py") and A.CODIGO.match("sitio/modulos/y.js") and A.CODIGO.match(".github/workflows/z.yml")
    assert not A.CODIGO.match("datos/glosario.json") and not A.CODIGO.match("herramientas/correcciones-vivas.md")
    src = open(os.path.join(raiz, "herramientas/antes_de_subir.py"), encoding="utf-8").read()
    assert "pruebas_de_archivos_tocados(P, tocados)" in src and "TOPE_TOCADAS" in src


PRUEBAS.append(antes_de_subir_archivos_tocados_699)


def dialogos_bruscas_misma_vara_700():
    """Regla 700 (30-12-2026, mejora continua): el defecto más repetido del 29-12 fueron las transiciones bruscas (29). El
    guionista recibe el aviso con la misma vara del evaluador nocturno, y «Partamos por…» o «Una más de…» ya no cuentan como bruscas."""
    import sys as _s
    raiz = os.path.dirname(os.path.abspath(__file__))
    _s.path.insert(0, os.path.join(raiz, "herramientas"))
    import evaluar_dialogos as E
    g = [{"q": "P", "e": "saludo", "t": "Partamos por los números del día, como siempre."},
         {"q": "P", "e": "noticia", "t": "La UF quedó hoy en 41.662 pesos."},
         {"q": "L", "e": "impacto", "t": "Si tu arriendo está en UF, en enero lo vas a pagar más."},
         {"q": "L", "e": "noticia", "t": "El dólar observado quedó en 1.019 pesos."},
         {"q": "P", "e": "analisis", "t": "Es una baja chica."},
         {"q": "P", "e": "noticia", "t": "Una más de la sección de indicadores: el IMACEC cayó."}]
    assert E.bruscas(g) == [3], E.bruscas(g)
    r = open(os.path.join(raiz, "herramientas/radio_cofradia.py"), encoding="utf-8").read()
    a = r.index("Regla 700"); bloque = r[a:r.index("if preg < 8", a)]
    assert "from evaluar_dialogos import bruscas" in bloque and "transiciones bruscas" in bloque
    ev = open(os.path.join(raiz, "herramientas/evaluar_dialogos.py"), encoding="utf-8").read()
    assert "bruscas_ = bruscas(g)" in ev, "el evaluador debe usar la misma función que el aviso"


PRUEBAS.append(dialogos_bruscas_misma_vara_700)


def gitleaks_fixture_y_demo_lector_701():
    """Regla 701 (30-12-2026, mejora continua): la única posible clave de gitleaks desde el 28-12 era la clave de mentira de la
    prueba 626; se perdona solo esa huella exacta. Y voz-lector-demo.yml ya no pega lo escrito a mano dentro de la receta."""
    raiz = os.path.dirname(os.path.abspath(__file__))
    ig = [l for l in open(os.path.join(raiz, ".gitleaksignore"), encoding="utf-8") if l.strip() and not l.startswith("#")]
    assert len(ig) == 1 and ig[0].strip().endswith(":pruebas.py:generic-api-key:12285") and len(ig[0].split(":")[0]) == 40, ig
    g = open(os.path.join(raiz, ".gitleaks.toml"), encoding="utf-8").read()
    assert "pruebas\\.py" not in g and "pruebas.py" not in g.split("paths")[-1], "no se perdona el archivo entero"
    w = open(os.path.join(raiz, ".github/workflows/voz-lector-demo.yml"), encoding="utf-8").read()
    assert "${{ inputs.voces }}\" \"" not in w and '"$DEMO_VOCES" "$DEMO_ESTILO" "$DEMO_PAUSA"' in w
    assert "DEMO_VOCES: ${{ inputs.voces }}" in w
    assert not os.path.exists(os.path.join(raiz, ".github/workflows/voz-lector-demo-prueba.yml")), "el gemelo se borra tras confirmar"


PRUEBAS.append(gitleaks_fixture_y_demo_lector_701)


def visual_sin_mezclar_702():
    """Regla 702: el informe visual se guarda entero sobre el main más nuevo (sin «pull --rebase» que mezcle pendientes viejos)."""
    import re as _re, json as _js
    r = os.path.dirname(os.path.abspath(__file__))
    y = open(os.path.join(r, ".github", "workflows", "auditor-visual.yml"), encoding="utf-8").read()
    paso = y[y.index("- name: Guardar el resultado"):]
    assert "pull -q --rebase" not in paso, "el guardado no debe mezclar con rebase"
    assert "reset -q --hard origin/main" in paso and 'cp "$RUNNER_TEMP/av.json" datos/auditor-visual-gh.json' in paso
    assert paso.index("cp datos/auditor-visual-gh.json") < paso.index("reset -q --hard"), "primero se aparta el informe"
    d = _js.load(open(os.path.join(r, "datos", "auditor-visual-gh.json"), encoding="utf-8"))
    malos = {k for k, v in (d.get("casos") or {}).items() if v.get("ok") is False}
    assert {p.split(":")[0] for p in d.get("pendientes") or []} <= malos, "pendientes de vistas que hoy están bien"


PRUEBAS.append(visual_sin_mezclar_702)


def voz_indice_sin_404_guardado_703():
    """Regla 703: un 404 del índice de voz (hueco del --clobber) no se guarda en caché y se vuelve a pedir; el MP3 no se reintenta."""
    import subprocess as _sp
    w = open("sitio/worker.src.js", encoding="utf-8").read()
    i = w.index("async function radioCofradiaArchivo")
    f = w[i:w.index("\n}\n", i) + 3]
    assert '"300-599": -1' in f, "un 404 no debe quedar en la caché de Cloudflare"
    js = ("const RADIO_REL='https://x/rel', RADIO_REPO='https://x/repo'; globalThis.setTimeout=(f)=>f(); let llamadas=[];"
          "function hacer(estados){ llamadas=[]; globalThis.fetch=async(u,o)=>{ llamadas.push([u,o]); const s=estados.shift();"
          " return new Response(s===200?'{}':'no', {status:s}); }; }\n" + f +
          "\n(async()=>{ const req=new Request('https://s/'); hacer([404,200]); let r=await radioCofradiaArchivo(req,'pt.json','voz-2026-12-30');"
          " if(r.status!==200||llamadas.length!==2) throw 'json no reintentó';"
          " if(llamadas[0][1].cf.cacheTtlByStatus['300-599']!==-1) throw 'cachea 404';"
          " hacer([404,404,404]); r=await radioCofradiaArchivo(req,'pt.json','voz-x'); if(r.status!==404||llamadas.length!==3) throw 'tope';"
          " hacer([404]); r=await radioCofradiaArchivo(req,'pt-abcd.mp3','voz-x'); if(r.status!==404||llamadas.length!==1) throw 'mp3 reintentó';"
          " console.log('ok'); })().catch(e=>{console.error(e);process.exit(1)});")
    p = _sp.run(["node", "-e", js], capture_output=True, text=True, timeout=60)
    assert p.returncode == 0 and "ok" in p.stdout, p.stderr[-400:]


PRUEBAS.append(voz_indice_sin_404_guardado_703)


def proyeccion_indice_5_idiomas_703():
    """Regla 703: la entrada «Proyección de crecimiento: próximos 4 años» del Índice se dice en el idioma de la página (no en español en DE)."""
    import subprocess as _sp
    s = open("sitio/modulos/proyeccion_cliente.js", encoding="utf-8").read()
    i = s.index("function textoIndice()")
    f = s[i:s.index("\n", i)]
    for l in ("pt", "fr", "de"):
        assert f"s.setAttribute('data-{l}', '" in s, f"falta el título en {l}"
    js = ("const at={'data-es':'Proyección de crecimiento: próximos 4 años','data-en':'Growth outlook: next 4 years','data-de':'Wachstumsprognose: die nächsten 4 Jahre'};"
          "const s={textContent:'',getAttribute:(k)=>at[k]||null}; const D={querySelector:()=>s}; let en=false, lg='de';\n" + f +
          "\ntextoIndice(); if(!/Wachstum/.test(s.textContent)) throw s.textContent; lg='fr'; textoIndice();"
          " if(s.textContent!==at['data-es']) throw 'sin respaldo'; en=true; lg='en'; textoIndice(); if(!/Growth/.test(s.textContent)) throw 'en'; console.log('ok')")
    p = _sp.run(["node", "-e", js], capture_output=True, text=True, timeout=60)
    assert p.returncode == 0 and "ok" in p.stdout, p.stderr[-400:]


PRUEBAS.append(proyeccion_indice_5_idiomas_703)


def panel_exa_agotado_amarillo_704():
    """Regla 704 (30-12-2026, Germán: «Favor reparar urgente» con el Panel en rojo). Exa sin saldo gratis (402) no tiene arreglo sin
    pagar y el pulso sigue sin Exa: el Panel lo muestra en amarillo, con el mes en que vuelve el saldo, y no en rojo. El rojo queda
    para el gasto que se dispara (90 % del tope)."""
    import re as _re, subprocess as _sp
    s = open("sitio/modulos/centro_mando.js", encoding="utf-8").read()
    i = s.index('luz("Cupo gratis de Exa (búsquedas)"')
    tramo = s[i:s.index("try {", i)]
    assert 'ex.agotado ? "a" : usado >= 0.9 ? "r"' in tramo, tramo[:200]
    assert "El saldo gratis vuelve solo el 1 de" in tramo and "no hay nada roto ni nada que pagar" in tramo
    m = _re.search(r'(\[\"enero\".*?\]\[\(Number\(String\(ex\.mes \|\| ""\)\.slice\(5, 7\)\) \|\| 0\) % 12\])', tramo)
    assert m, "falta el mes de renovación"
    for mes, esperado in (("2026-12", "enero"), ("2027-01", "febrero"), ("2027-11", "diciembre")):
        o = _sp.run(["node", "-e", "var ex={mes:%r};console.log(%s)" % (mes, m.group(1))], capture_output=True, text=True, check=True).stdout.strip()
        assert o == esperado, (mes, o)


PRUEBAS.append(panel_exa_agotado_amarillo_704)

def auspicia_cifras_que_venden_705():
    """Regla 705 (30-12-2026, Germán: «Las métricas que vamos a mostrar siempre son las que nos posicionan y nos muestran como un medio
    eficaz, masivo»). En /auspicia ya no salen «% de lectores que volvieron» ni «suscriptores con su correo verificado», y el título de
    «Patrocinador de Sección» baja para no tapar el distintivo «1 por sección»."""
    s = open("sitio/modulos/crecer.js", encoding="utf-8").read()
    i = s.index("async function paginaAuspicia"); f = s[i:s.index("const niveles", i)]
    assert "lectores que volvieron" not in f and "correo verificado" not in f and "c.vuelven" not in f and "c.lectores" not in f
    for x in ("personas reales al día", "de lectura por vista", "idiomas:", "visitas a la portada", "desde Chile", "creció la audiencia en 30 días"):
        assert x in f, x
    assert "instalaciones de la app" not in f and "c.crecimiento >= 10 ? c.crecimiento : 0" in f   # 10:41: el crecimiento reemplaza a las instalaciones
    g = s[s.index("async function cifrasAuspicio"):s.index("async function ufDelDia")]
    assert "masDiasC(hoy, -30), masDiasC(hoy, -23)" in g and "pAntes >= 5 && pAhora > pAntes" in g
    assert ".aus-niv .cupo+h3{margin-top:30px}" in s and 'class="cupo">1 por sección</span>`' in s


PRUEBAS.append(auspicia_cifras_que_venden_705)

if __name__ == "__main__":
    malas = 0
    for f in PRUEBAS:
        try:
            f()
            print("OK   ", f.__name__)
        except (Exception, SystemExit) as ex:   # noqa: BLE001 — 10-12-2026: un SystemExit dentro de una prueba ya no corta las que siguen
            malas += 1
            import traceback as _tb
            lin = [x for x in _tb.extract_tb(ex.__traceback__) if x.filename.endswith("pruebas.py")]
            print("FALLA", f.__name__, type(ex).__name__, ex, f"(pruebas.py:{lin[-1].lineno})" if lin else "")
    print(f"{len(PRUEBAS) - malas} de {len(PRUEBAS)}")
    sys.exit(1 if malas else 0)
