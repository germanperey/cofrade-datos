# © 2026 Cofrade News. Software propietario: todos los derechos reservados (Ley 17.336, Chile). Prohibida su copia, adaptación o recreación, total o parcial, con o sin IA, sin autorización escrita del titular (Germán, dueño de Cofrade News, y quienes él autorice pueden modificarlo). Ver LICENSE.md.
"""Cofrade News · efemérides astronómicas sin internet (para el Horóscopo).

Posiciones geocéntricas eclípticas (zodíaco tropical, equinoccio de la fecha) del Sol, la Luna,
Mercurio, Venus, Marte, Júpiter y Saturno con el método de Paul Schlyter ("How to compute
planetary positions"), incluidas las perturbaciones principales de la Luna, Júpiter y Saturno.
Precisión típica: 1-2 minutos de arco (sobra para saber en qué signo está cada astro).
Se valida contra PyEphem en las pruebas (diferencias < 0,1° en 2026-2030).
"""
import datetime as dt
import math

R = math.radians
D = math.degrees


def _rev(x):
    return x % 360.0


def _dia(t):
    """Días desde 2000-01-00 0h TU (época de Schlyter)."""
    if not isinstance(t, dt.datetime):
        raise TypeError("se espera un datetime")
    t = t.astimezone(dt.timezone.utc) if t.tzinfo else t
    y, m, d = t.year, t.month, t.day
    ut = t.hour + t.minute / 60 + t.second / 3600
    return 367 * y - (7 * (y + (m + 9) // 12)) // 4 + (275 * m) // 9 + d - 730530 + ut / 24.0


def _kepler(M, e):
    E = M + D(e * math.sin(R(M)) * (1 + e * math.cos(R(M))))
    for _ in range(12):
        E1 = E - (E - D(e * math.sin(R(E))) - M) / (1 - e * math.cos(R(E)))
        if abs(E1 - E) < 1e-6:
            E = E1
            break
        E = E1
    return E


def _elementos(d):
    return {
        "Mercurio": (48.3313 + 3.24587e-5 * d, 7.0047 + 5.00e-8 * d, 29.1241 + 1.01444e-5 * d, 0.387098, 0.205635 + 5.59e-10 * d, 168.6562 + 4.0923344368 * d),
        "Venus": (76.6799 + 2.46590e-5 * d, 3.3946 + 2.75e-8 * d, 54.8910 + 1.38374e-5 * d, 0.723330, 0.006773 - 1.302e-9 * d, 48.0052 + 1.6021302244 * d),
        "Marte": (49.5574 + 2.11081e-5 * d, 1.8497 - 1.78e-8 * d, 286.5016 + 2.92961e-5 * d, 1.523688, 0.093405 + 2.516e-9 * d, 18.6021 + 0.5240207766 * d),
        "Júpiter": (100.4542 + 2.76854e-5 * d, 1.3030 - 1.557e-7 * d, 273.8777 + 1.64505e-5 * d, 5.20256, 0.048498 + 4.469e-9 * d, 19.8950 + 0.0830853001 * d),
        "Saturno": (113.6634 + 2.38980e-5 * d, 2.4886 - 1.081e-7 * d, 339.3939 + 2.97661e-5 * d, 9.55475, 0.055546 - 9.499e-9 * d, 316.9670 + 0.0334442282 * d),
    }


def _sol(d):
    w = 282.9404 + 4.70935e-5 * d
    e = 0.016709 - 1.151e-9 * d
    M = _rev(356.0470 + 0.9856002585 * d)
    E = _kepler(M, e)
    x = math.cos(R(E)) - e
    y = math.sin(R(E)) * math.sqrt(1 - e * e)
    v = D(math.atan2(y, x))
    r = math.hypot(x, y)
    lon = _rev(v + w)
    return lon, r, M, w


def _luna(d, Ms, ws):
    N = 125.1228 - 0.0529538083 * d
    i = 5.1454
    w = 318.0634 + 0.1643573223 * d
    e = 0.054900
    M = _rev(115.3654 + 13.0649929509 * d)
    E = _kepler(M, e)
    x = 60.2666 * (math.cos(R(E)) - e)
    y = 60.2666 * math.sqrt(1 - e * e) * math.sin(R(E))
    v = D(math.atan2(y, x))
    r = math.hypot(x, y)
    xe = r * (math.cos(R(N)) * math.cos(R(v + w)) - math.sin(R(N)) * math.sin(R(v + w)) * math.cos(R(i)))
    ye = r * (math.sin(R(N)) * math.cos(R(v + w)) + math.cos(R(N)) * math.sin(R(v + w)) * math.cos(R(i)))
    lon = D(math.atan2(ye, xe))
    Ls = Ms + ws
    Lm = M + w + N
    Dm = Lm - Ls
    F = Lm - N
    lon += (-1.274 * math.sin(R(M - 2 * Dm)) + 0.658 * math.sin(R(2 * Dm)) - 0.186 * math.sin(R(Ms))
            - 0.059 * math.sin(R(2 * M - 2 * Dm)) - 0.057 * math.sin(R(M - 2 * Dm + Ms)) + 0.053 * math.sin(R(M + 2 * Dm))
            + 0.046 * math.sin(R(2 * Dm - Ms)) + 0.041 * math.sin(R(M - Ms)) - 0.035 * math.sin(R(Dm))
            - 0.031 * math.sin(R(M + Ms)) - 0.015 * math.sin(R(2 * F - 2 * Dm)) + 0.011 * math.sin(R(M - 4 * Dm)))
    return _rev(lon)


def longitudes(t):
    """Longitud eclíptica geocéntrica (grados, 0 = 0° Aries) de cada astro en el instante t (datetime con zona)."""
    d = _dia(t)
    ls, rs, Ms, ws = _sol(d)
    xs, ys = rs * math.cos(R(ls)), rs * math.sin(R(ls))
    out = {"Sol": ls, "Luna": _luna(d, Ms, ws)}
    el = _elementos(d)
    Mj, Msat = _rev(el["Júpiter"][5]), _rev(el["Saturno"][5])
    for nombre, (N, i, w, a, e, M) in el.items():
        M = _rev(M)
        E = _kepler(M, e)
        x = a * (math.cos(R(E)) - e)
        y = a * math.sqrt(1 - e * e) * math.sin(R(E))
        v = D(math.atan2(y, x))
        r = math.hypot(x, y)
        xh = r * (math.cos(R(N)) * math.cos(R(v + w)) - math.sin(R(N)) * math.sin(R(v + w)) * math.cos(R(i)))
        yh = r * (math.sin(R(N)) * math.cos(R(v + w)) + math.cos(R(N)) * math.sin(R(v + w)) * math.cos(R(i)))
        zh = r * math.sin(R(v + w)) * math.sin(R(i))
        lonh = D(math.atan2(yh, xh))
        lath = D(math.atan2(zh, math.hypot(xh, yh)))
        if nombre == "Júpiter":
            lonh += (-0.332 * math.sin(R(2 * Mj - 5 * Msat - 67.6)) - 0.056 * math.sin(R(2 * Mj - 2 * Msat + 21))
                     + 0.042 * math.sin(R(3 * Mj - 5 * Msat + 21)) - 0.036 * math.sin(R(Mj - 2 * Msat))
                     + 0.022 * math.cos(R(Mj - Msat)) + 0.023 * math.sin(R(2 * Mj - 3 * Msat + 52))
                     - 0.016 * math.sin(R(Mj - 5 * Msat - 69)))
        elif nombre == "Saturno":
            lonh += (0.812 * math.sin(R(2 * Mj - 5 * Msat - 67.6)) - 0.229 * math.cos(R(2 * Mj - 4 * Msat - 2))
                     + 0.119 * math.sin(R(Mj - 2 * Msat - 3)) + 0.046 * math.sin(R(2 * Mj - 6 * Msat - 69))
                     + 0.014 * math.sin(R(Mj - 3 * Msat + 32)))
        xh = r * math.cos(R(lonh)) * math.cos(R(lath))
        yh = r * math.sin(R(lonh)) * math.cos(R(lath))
        out[nombre] = _rev(D(math.atan2(yh + ys, xh + xs)))
    return out


SIGNOS_ORDEN = ["Aries", "Tauro", "Géminis", "Cáncer", "Leo", "Virgo", "Libra", "Escorpio", "Sagitario", "Capricornio", "Acuario", "Piscis"]


def signo_de(lon):
    return int(_rev(lon) // 30)


def estado(t):
    """Posiciones, signo, grado dentro del signo y retrogradación de cada astro; fase de la Luna."""
    if not isinstance(t, dt.datetime) or t.year >= 9999:
        raise ValueError("se espera un datetime anterior al año 9999")
    a = longitudes(t)
    b = longitudes(t + dt.timedelta(days=1))
    astros = {}
    for k, lon in a.items():
        mov = ((b[k] - lon + 540) % 360) - 180
        astros[k] = {"lon": round(lon, 3), "signo": signo_de(lon), "grado": round(lon % 30, 1),
                     "retro": k not in ("Sol", "Luna") and mov < 0}
    elong = _rev(a["Luna"] - a["Sol"])
    return {"astros": astros, "elong": elong, "fase": fase_nombre(elong), "creciente": elong < 180}


def fase_nombre(el):
    if el < 12 or el >= 348:
        return "Luna nueva"
    if el < 80:
        return "Luna creciente"
    if el < 100:
        return "Cuarto creciente"
    if el < 168:
        return "Gibosa creciente"
    if el < 192:
        return "Luna llena"
    if el < 260:
        return "Gibosa menguante"
    if el < 280:
        return "Cuarto menguante"
    return "Luna menguante"


def _elong(t):
    a = longitudes(t)
    return _rev(a["Luna"] - a["Sol"])


FASES_PRINCIPALES = ((0.0, "Luna nueva"), (90.0, "Cuarto creciente"), (180.0, "Luna llena"), (270.0, "Cuarto menguante"))


def lunaciones(anio, mes, tz, objetivos=((0.0, "Luna nueva"), (180.0, "Luna llena"))):
    """Lunas nuevas y llenas del mes (fecha local y signo). Busca el cruce de la elongación cada 3 h
    (con margen antes y después del mes) y lo afina por bisección al minuto. Con objetivos=FASES_PRINCIPALES entrega
    también los cuartos (sección Astronomía, 17-10-2026)."""
    if not (isinstance(anio, int) and isinstance(mes, int) and 1 <= anio <= 9998 and 1 <= mes <= 12):
        raise ValueError("año 1-9998 y mes 1-12")
    if not isinstance(tz, dt.tzinfo):
        raise TypeError("tz debe ser una zona horaria")
    utc = dt.timezone.utc
    ini = dt.datetime(anio, mes, 1, tzinfo=tz).astimezone(utc) - dt.timedelta(hours=6)
    sig = dt.datetime(anio + (mes == 12), mes % 12 + 1, 1, tzinfo=tz).astimezone(utc)
    fin = sig + dt.timedelta(hours=6)
    out, vistos = [], set()
    t, prev = ini, _elong(ini)
    while t < fin:
        t2 = t + dt.timedelta(hours=3)
        el = _elong(t2)
        for objetivo, nombre in objetivos:
            p = (prev - objetivo + 540) % 360 - 180
            q = (el - objetivo + 540) % 360 - 180
            if p < 0 <= q and abs(p - q) < 90:
                a, b = t, t2
                while (b - a) > dt.timedelta(minutes=1):
                    m = a + (b - a) / 2
                    if ((_elong(m) - objetivo + 540) % 360 - 180) < 0:
                        a = m
                    else:
                        b = m
                loc = b.astimezone(tz)
                if loc.year == anio and loc.month == mes and (nombre, loc.date()) not in vistos:
                    vistos.add((nombre, loc.date()))
                    out.append({"tipo": nombre, "fecha": loc.date().isoformat(), "hora": loc.strftime("%H:%M"),
                                "signo": signo_de(longitudes(b)["Luna"])})
        prev, t = el, t2
    return sorted(out, key=lambda x: x["fecha"])


def iluminacion(t):
    """Fracción iluminada del disco lunar (0 a 1) y si está creciendo."""
    el = _elong(t)
    return round((1 - math.cos(math.radians(el))) / 2, 3), el < 180
