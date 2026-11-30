#!/usr/bin/env python3
# © 2026 Cofrade News. Software propietario: todos los derechos reservados (Ley 17.336, Chile).
"""Horóscopo · 14 tradiciones (30-11-2026, Germán: «las predicciones del Horóscopo Diario y Mensual sean muy precisas y bien
elaboradas... Trabaja con todas y combínalas... Debes mantener la estructura actual y el diseño en el Newsletter, por lo tanto,
todas las mejoras son complementarias»; eligió «Ambas» (panel arriba + desplegable por signo) y «Agregar consenso» (las estrellas
del diario no cambian; se agrega cuántas tradiciones están a favor, neutras o en contra).

Todo se CALCULA (nada se inventa ni se copia de terceros), para Santiago a las 08:00:
  · astronomía: Sol, Luna y planetas con el mismo código del diario (horoscopo_skill/astros.py); Ascendente con el tiempo sidéreo;
    nodo lunar medio (Meeus); ayanamsa de Lahiri; día lunar (tithi) por la elongación Sol-Luna.
  · calendarios: maya Tzolk'in con la correlación GMT 584283 (13.0.0.0.0 = 4 Ajaw = 21-12-2012) y azteca con la de Caso
    (1 Cóatl = 13-08-1521 juliano; ambas cuentas quedan sincronizadas), pilar chino del día (1900-01-31 = 甲辰), mes hebreo
    (convertdate) y mes inca según Guaman Poma (1615). 30-11-2026: Germán pidió quitar la celta (árboles): «no dice mucho».
Cada tradición vota por área (Salud, Amor, Dinero): +1 a favor, 0 neutra, -1 en contra, con reglas clásicas simplificadas de esa
tradición y escritas aquí a la vista. Es una sección de entretenimiento: ninguna tradición ha demostrado poder predecir.

Uso como módulo: aplicar(html, fecha) → (html, cambios, avisos). Lo llama puerta.py --corregir cada mañana."""
import datetime as dt
import html as H
import math
import os
import re
import sys

AQUI = os.path.dirname(os.path.abspath(__file__))
for _p in (AQUI, os.path.join(AQUI, "horoscopo_skill")):
    if _p not in sys.path:
        sys.path.insert(0, _p)
import astros  # noqa: E402
import horoscopo as HZ  # noqa: E402
from horoscopo_mes import NUMEROS as NUM_EN, CASAS as CASAS_EN  # noqa: E402

try:
    from convertdate import hebrew as _hebreo
except ImportError:   # sin la librería, la lectura cabalística usa solo los datos del signo
    _hebreo = None

LAT, LON = -33.45, -70.67
AREAS = ("Salud", "Amor", "Dinero")
AREA_EN = {"Salud": "Health", "Amor": "Love", "Dinero": "Money"}
SIG = astros.SIGNOS_ORDEN
SIG_EN = ["Aries", "Taurus", "Gemini", "Cancer", "Leo", "Virgo", "Libra", "Scorpio", "Sagittarius", "Capricorn", "Aquarius", "Pisces"]
PL_EN = {"Sol": "the Sun", "Luna": "the Moon", "Mercurio": "Mercury", "Venus": "Venus", "Marte": "Mars", "Júpiter": "Jupiter", "Saturno": "Saturn"}
MARCA = "tr15"
VERSION = "4"   # 2: sin la celta y con «En simple» por signo · 3: frase y foco propios del mes · 4: solo la mayoría y estrellas


def esc(x):
    return H.escape(str(x), quote=True)


def bil(es, en):
    return f'<span class="cn-es" lang="es">{es}</span><span class="cn-en" lang="en">{en}</span>'


def voto(**k):
    return {a: int(k.get(a, 0)) for a in AREAS}


# ------------------------------------------------------------------ astronomía
def jd_de(t):
    return t.astimezone(dt.timezone.utc).timestamp() / 86400.0 + 2440587.5


def oblicuidad(jd):
    T = (jd - 2451545.0) / 36525
    return 23.439291 - 0.0130042 * T


def ascendente(t, lat=LAT, lon=LON):
    """Longitud eclíptica del Ascendente (grados) en el instante t, lugar lat/lon (este +)."""
    jd = jd_de(t)
    T = (jd - 2451545.0) / 36525
    gmst = 280.46061837 + 360.98564736629 * (jd - 2451545.0) + 0.000387933 * T * T
    ramc = math.radians((gmst + lon) % 360)
    e, f = math.radians(oblicuidad(jd)), math.radians(lat)
    return math.degrees(math.atan2(math.cos(ramc), -(math.sin(e) * math.tan(f) + math.cos(e) * math.sin(ramc)))) % 360


def nodo_norte(t):
    """Nodo lunar medio (Meeus, cap. 47)."""
    T = (jd_de(t) - 2451545.0) / 36525
    return (125.0445479 - 1934.1362891 * T + 0.0020754 * T * T) % 360


def ayanamsa(t):
    """Lahiri aproximada: 23°51'11" el 1-1-2000 y 50,2771" por año (error menor a 0,02° en este siglo)."""
    anios = (jd_de(t) - 2451545.0) / 365.25
    return 23.853 + anios * 50.2771 / 3600


NAKSHATRAS = [("Ashwini", "inicio veloz"), ("Bharani", "carga y renovación"), ("Krittika", "corte y claridad"), ("Rohini", "crecimiento y belleza"),
              ("Mrigashira", "búsqueda"), ("Ardra", "tormenta que limpia"), ("Punarvasu", "regreso y renovación"), ("Pushya", "nutrición y apoyo"),
              ("Ashlesha", "lazos e intuición"), ("Magha", "linaje y honor"), ("Purva Phalguni", "placer y descanso"), ("Uttara Phalguni", "alianzas y acuerdos"),
              ("Hasta", "habilidad de las manos"), ("Chitra", "creación brillante"), ("Swati", "independencia"), ("Vishakha", "meta y determinación"),
              ("Anuradha", "amistad y devoción"), ("Jyeshtha", "responsabilidad del mayor"), ("Mula", "raíces"), ("Purva Ashadha", "victoria temprana"),
              ("Uttara Ashadha", "victoria duradera"), ("Shravana", "escuchar y aprender"), ("Dhanishta", "ritmo y prosperidad"), ("Shatabhisha", "sanación"),
              ("Purva Bhadrapada", "intensidad y fuego interior"), ("Uttara Bhadrapada", "profundidad y calma"), ("Revati", "viaje seguro y cierre")]
NAKSHATRAS_EN = ["swift beginnings", "burden and renewal", "cutting and clarity", "growth and beauty", "searching", "a cleansing storm", "return and renewal",
                 "nourishment and support", "bonds and intuition", "lineage and honor", "pleasure and rest", "alliances and agreements", "skill of the hands",
                 "brilliant creation", "independence", "goal and determination", "friendship and devotion", "the elder's responsibility", "roots",
                 "early victory", "lasting victory", "listening and learning", "rhythm and prosperity", "healing", "intensity and inner fire",
                 "depth and calm", "safe journey and closure"]


def aspecto_luna_vacia(t0):
    """¿La Luna queda «vacía de curso» (sin aspecto mayor exacto a Sol o planetas antes de cambiar de signo) desde t0? → (bool, hora de cambio)."""
    L0 = astros.longitudes(t0)
    sg = int(L0["Luna"] // 30)
    asp = (0, 60, 90, 120, 180)
    prev = None
    for h in range(0, 72):
        t = t0 + dt.timedelta(hours=h)
        L = astros.longitudes(t)
        if int(L["Luna"] // 30) != sg:
            return True, t
        dif = {p: [((L["Luna"] - L[p] - a + 540) % 360) - 180 for a in asp] + [((L["Luna"] - L[p] + a + 540) % 360) - 180 for a in asp]
               for p in ("Sol", "Mercurio", "Venus", "Marte", "Júpiter", "Saturno")}
        if prev:
            for p in dif:
                for x, y in zip(prev[p], dif[p]):
                    if abs(x) < 20 and abs(y) < 20 and (x < 0) != (y < 0):
                        return False, None
        prev = dif
    return False, None


# ------------------------------------------------------------------ calendarios
def jdn(f):
    """Número de día juliano (al mediodía) de una fecha gregoriana."""
    return f.toordinal() + 1721425


TZOLKIN = [("Imix", "Cipactli", "lagarto, origen", "crocodile, origin", voto(Salud=1)), ("Ik'", "Ehécatl", "viento, aliento", "wind, breath", voto(Amor=1)),
           ("Ak'b'al", "Calli", "casa, noche", "house, night", voto(Amor=1)), ("K'an", "Cuetzpalin", "semilla, maíz", "seed, maize", voto(Dinero=1)),
           ("Chikchan", "Cóatl", "serpiente, fuerza vital", "serpent, life force", voto(Salud=1)), ("Kimi", "Miquiztli", "muerte, transformación", "death, transformation", voto(Salud=-1)),
           ("Manik'", "Mázatl", "venado, la mano que ayuda", "deer, the helping hand", voto(Dinero=1)), ("Lamat", "Tochtli", "estrella, abundancia", "star, abundance", voto(Dinero=1)),
           ("Muluk", "Atl", "agua, ofrenda", "water, offering", voto(Amor=1)), ("Ok", "Itzcuintli", "perro, lealtad", "dog, loyalty", voto(Amor=1)),
           ("Chuwen", "Ozomatli", "mono, juego y arte", "monkey, play and art", voto(Amor=1)), ("Eb'", "Malinalli", "camino, hierba", "road, grass", voto()),
           ("B'en", "Ácatl", "caña, autoridad", "reed, authority", voto(Dinero=1)), ("Ix", "Océlotl", "jaguar, intuición", "jaguar, intuition", voto()),
           ("Men", "Cuauhtli", "águila, visión", "eagle, vision", voto(Dinero=1)), ("Kib'", "Cozcacuauhtli", "búho y zopilote, sabiduría", "owl and vulture, wisdom", voto(Salud=1)),
           ("Kab'an", "Ollin", "tierra, movimiento", "earth, movement", voto()), ("Etz'nab'", "Técpatl", "pedernal, verdad que corta", "flint, cutting truth", voto(Amor=-1)),
           ("Kawak", "Quiáhuitl", "tormenta, lluvia", "storm, rain", voto(Dinero=-1)), ("Ajaw", "Xóchitl", "señor sol, flor", "lord sun, flower", voto(Amor=1, Salud=1))]
NAHUATL_NUM = ["Ce", "Ome", "Yei", "Nahui", "Macuilli", "Chicuace", "Chicome", "Chicuei", "Chiconahui", "Mahtlactli", "Mahtlactli once", "Mahtlactli omome", "Mahtlactli omei"]


def tzolkin(f):
    """(número 1-13, índice del signo 0-19) del día; GMT 584283 (equivale a la correlación azteca de Caso)."""
    d = jdn(f) - 584283
    return (d + 3) % 13 + 1, (d + 19) % 20


TALLOS = [("甲", "Madera yang", "Yang Wood"), ("乙", "Madera yin", "Yin Wood"), ("丙", "Fuego yang", "Yang Fire"), ("丁", "Fuego yin", "Yin Fire"),
          ("戊", "Tierra yang", "Yang Earth"), ("己", "Tierra yin", "Yin Earth"), ("庚", "Metal yang", "Yang Metal"), ("辛", "Metal yin", "Yin Metal"),
          ("壬", "Agua yang", "Yang Water"), ("癸", "Agua yin", "Yin Water")]
RAMAS = [("子", "Rata", "Rat"), ("丑", "Buey", "Ox"), ("寅", "Tigre", "Tiger"), ("卯", "Conejo", "Rabbit"), ("辰", "Dragón", "Dragon"), ("巳", "Serpiente", "Snake"),
         ("午", "Caballo", "Horse"), ("未", "Cabra", "Goat"), ("申", "Mono", "Monkey"), ("酉", "Gallo", "Rooster"), ("戌", "Perro", "Dog"), ("亥", "Cerdo", "Pig")]
# los 12 «oficiales» del almanaque chino (建除十二神): índice = (rama del día - rama del mes) mod 12
OFICIALES = [("建", "Establecer", "Establish", voto(Dinero=1)), ("除", "Quitar", "Remove", voto(Salud=1)), ("满", "Llenar", "Full", voto(Dinero=1, Amor=1)),
             ("平", "Equilibrar", "Balance", voto()), ("定", "Estabilizar", "Stable", voto(Amor=1)), ("执", "Sostener", "Hold", voto()),
             ("破", "Romper", "Break", voto(Amor=-1, Dinero=-1)), ("危", "Peligro", "Danger", voto(Salud=-1)), ("成", "Lograr", "Success", voto(Dinero=1, Amor=1)),
             ("收", "Cosechar", "Receive", voto(Dinero=1)), ("开", "Abrir", "Open", voto(Dinero=1, Salud=1)), ("闭", "Cerrar", "Close", voto(Dinero=-1))]


def pilar_dia(f):
    """(tallo 0-9, rama 0-11) del día: 1900-01-31 fue 甲辰 (fórmula verificada con dos referencias independientes)."""
    n = (f - dt.date(1900, 1, 31)).days
    return n % 10, (n + 4) % 12


def rama_mes(lon_sol):
    """Mes solar chino (por los 12 «jie»): 寅 empieza con el Sol en 315°, 卯 en 345°, … cada 30°."""
    return (int(((lon_sol - 315) % 360) // 30) + 2) % 12


# meses hebreos y signos (tradición del Sefer Yetzirá): mes, letra
CABALA = [("Nisán", "He (ה)"), ("Iyar", "Vav (ו)"), ("Siván", "Zayin (ז)"), ("Tamuz", "Jet (ח)"), ("Av", "Tet (ט)"), ("Elul", "Yod (י)"),
          ("Tishrei", "Lamed (ל)"), ("Jeshván", "Nun (נ)"), ("Kislev", "Sámej (ס)"), ("Tevet", "Ayin (ע)"), ("Shevat", "Tsadi (צ)"), ("Adar", "Kuf (ק)")]


def mes_hebreo(f):
    if not _hebreo:
        return None
    y, m, d = _hebreo.from_gregorian(f.year, f.month, f.day)
    return (11 if m == 13 else m - 1), d   # índice 0 = Nisán (Aries) … Adar y Adar II = Piscis


# Guaman Poma de Ayala, Nueva corónica y buen gobierno (1615): meses del calendario inca
INCA = [("Qhapaq Raymi, Camay Killa", "la gran fiesta y el mes del descanso", "the great feast and month of rest"),
        ("Paucar Waray, Hatun Pucuy", "la gran maduración", "the great ripening"), ("Pacha Pucuy", "la tierra madura", "the ripening earth"),
        ("Inca Raymi", "la fiesta del Inca", "the Inca's feast"), ("Aymoray Killa", "el mes de la cosecha", "the harvest month"),
        ("Haucai Cusqui (Inti Raymi)", "la fiesta del Sol", "the Sun's feast"), ("Chacra Conacuy", "el reparto de las chacras", "sharing out the fields"),
        ("Chacra Yapuy Killa", "el mes de arar", "the ploughing month"), ("Coya Raymi", "la fiesta de la Luna y la reina", "the feast of the Moon and the queen"),
        ("Uma Raymi Killa", "la fiesta del agua", "the water feast"), ("Aya Marcay Killa", "el mes de los difuntos", "the month of the dead"),
        ("Qhapaq Inti Raymi", "la festividad del señor Sol; tiempo de sembrar papas y ocas", "the festival of the lord Sun; time to plant potatoes and oca")]
# semana birmana de ocho días (Mahabote): planeta, animal, dirección favorable
BIRMANA = {0: ("Luna", "tigre", "tiger", "este", "east", voto(Amor=1)), 1: ("Marte", "león", "lion", "sudeste", "southeast", voto(Salud=-1)),
           2: ("Mercurio", "elefante con colmillos", "tusked elephant", "sur", "south", voto(Dinero=1)), 3: ("Júpiter", "rata", "rat", "oeste", "west", voto(Dinero=1)),
           4: ("Venus", "cobayo", "guinea pig", "norte", "north", voto(Amor=1)), 5: ("Saturno", "naga", "naga", "sudoeste", "southwest", voto(Salud=-1)),
           6: ("Sol", "garuda", "garuda", "nordeste", "northeast", voto(Salud=1))}
TIBET = {8: ("Medicina (Sangye Menla)", "Medicine Buddha", voto(Salud=1)), 10: ("Gurú Rinpoche", "Guru Rinpoche", voto(Amor=1)),
         15: ("Luna llena", "full moon", voto(Salud=1, Amor=1, Dinero=1)), 25: ("Dakini", "Dakini", voto(Amor=1)),
         30: ("Luna nueva", "new moon", voto(Salud=1))}
AMIGOS, ENEMIGOS, REG = HZ.AMIGOS, HZ.ENEMIGOS, HZ.REGENTE_TRAD


# ------------------------------------------------------------------ cálculo
def casa(desde, lon):
    return (int((lon % 360) // 30) - desde) % 12 + 1


def calcular(fecha, mes_mostrado=None):
    """→ {"panel": {...}, "signos": [12 × {"dia": [...], "mes": [...], "consenso_dia", "consenso_mes"}]}.
    mes_mostrado = (año, mes) del horóscopo mensual que muestra la edición (el último día del mes, el siguiente)."""
    tz = HZ._zona()
    t = dt.datetime(fecha.year, fecha.month, fecha.day, 8, 0, tzinfo=tz)
    L = astros.longitudes(t)
    est = astros.estado(t)
    sid = lambda lon: (lon - ayanamsa(t)) % 360
    luna_sid = sid(L["Luna"])
    nak = int(luna_sid // (360 / 27))
    asc = ascendente(t)
    oo = HZ._orto_ocaso(fecha, tz)
    de_dia = oo[0] <= t.astimezone(dt.timezone.utc) <= oo[1]
    fortuna = (asc + L["Luna"] - L["Sol"]) % 360 if de_dia else (asc + L["Sol"] - L["Luna"]) % 360
    nn = nodo_norte(t)
    elong = (L["Luna"] - L["Sol"]) % 360
    tithi = int(elong // 12) + 1
    vacia, fin_vacia = aspecto_luna_vacia(t)
    num, sg = tzolkin(fecha)
    tallo, rama = pilar_dia(fecha)
    rm = rama_mes(L["Sol"])
    of = (rama - rm) % 12
    choque = (rama + 6) % 12
    wd = fecha.weekday()
    bir = BIRMANA[wd]
    mh = mes_hebreo(fecha)
    inca = INCA[fecha.month - 1]
    creciente = elong < 180
    reg_dia = HZ.REGENTE_DIA[wd]

    # ---------- panel común (lo mismo para los 12 signos)
    panel = [
        ("Védica", "Vedic", f"Luna sideral en {esc(NAKSHATRAS[nak][0])} ({esc(NAKSHATRAS[nak][1])}), {esc(SIG[int(luna_sid // 30)])} védico; ayanamsa de Lahiri {ayanamsa(t):.2f}°.".replace(f"{ayanamsa(t):.2f}", f"{ayanamsa(t):.2f}".replace(".", ",")),
         f"Sidereal Moon in {esc(NAKSHATRAS[nak][0])} ({NAKSHATRAS_EN[nak]}), Vedic {SIG_EN[int(luna_sid // 30)]}; Lahiri ayanamsa {ayanamsa(t):.2f}°."),
        ("China (BaZi y almanaque)", "Chinese (BaZi and almanac)",
         f"Pilar del día {TALLOS[tallo][0]}{RAMAS[rama][0]}: {TALLOS[tallo][1]} sobre {RAMAS[rama][1]}. Oficial del día {OFICIALES[of][0]} «{OFICIALES[of][1]}». Choca con el {RAMAS[choque][1]}.",
         f"Day pillar {TALLOS[tallo][0]}{RAMAS[rama][0]}: {TALLOS[tallo][2]} over {RAMAS[rama][2]}. Day officer {OFICIALES[of][0]} “{OFICIALES[of][2]}”. Clashes with the {RAMAS[choque][2]}."),
        ("Maya (Tzolk'in)", "Maya (Tzolk'in)", f"{num} {esc(TZOLKIN[sg][0])}: {TZOLKIN[sg][2]}.", f"{num} {esc(TZOLKIN[sg][0])}: {TZOLKIN[sg][3]}."),
        ("Azteca (tonalpohualli)", "Aztec (tonalpohualli)", f"{NAHUATL_NUM[num - 1]} {TZOLKIN[sg][1]} ({num} {TZOLKIN[sg][2].split(',')[0]}).",
         f"{NAHUATL_NUM[num - 1]} {TZOLKIN[sg][1]} ({num} {TZOLKIN[sg][3].split(',')[0]})."),
        ("Birmana (Mahabote)", "Burmese (Mahabote)", f"Día de {bir[0]}, su animal es el {bir[1]}; dirección favorable: {bir[3]}.",
         f"Day of {PL_EN[bir[0]].replace('the ', '')}, its animal is the {bir[2]}; favorable direction: {bir[4]}."),
        ("Tibetana", "Tibetan", (f"Día lunar {tithi}: día de {TIBET[tithi][0]}, de mérito multiplicado." if tithi in TIBET else f"Día lunar {tithi} de 30.")
         + " Puede diferir en un día del almanaque Phugpa.", (f"Lunar day {tithi}: {TIBET[tithi][1]} day, of multiplied merit." if tithi in TIBET else f"Lunar day {tithi} of 30.")
         + " It may differ by one day from the Phugpa almanac."),
        ("Cosmovisión inca", "Inca worldview", f"Mes de {inca[0]}: {inca[1]} (Guaman Poma, 1615). Mama Killa {'crece' if creciente else 'mengua'}.",
         f"Month of {inca[0]}: {inca[2]} (Guaman Poma, 1615). Mama Killa is {'waxing' if creciente else 'waning'}."),
        ("Horaria y electiva", "Horary and electional", (f"Luna vacía de curso hasta las {fin_vacia.astimezone(tz).strftime('%H:%M')} del {fin_vacia.astimezone(tz).day}: mejor no firmar ni comprar algo grande." if vacia else "La Luna no está vacía de curso: buen día para decidir.")
         + f" Rige el día {HZ._art(reg_dia)}.", ("Void-of-course Moon until " + fin_vacia.astimezone(tz).strftime('%H:%M') + f" on day {fin_vacia.astimezone(tz).day}: better not to sign or make a big purchase." if vacia else "The Moon is not void of course: a good day to decide.")
         + f" The day is ruled by {PL_EN[reg_dia]}."),
    ]
    if mh:
        panel.append(("Cabalística", "Kabbalistic", f"Mes hebreo de {CABALA[mh[0]][0]} (día {mh[1]}), letra {CABALA[mh[0]][1]}: el mes de {SIG[mh[0]]}.",
                      f"Hebrew month of {CABALA[mh[0]][0]} (day {mh[1]}), letter {CABALA[mh[0]][1]}: the month of {SIG_EN[mh[0]]}."))

    horas = [(a, HZ._hora_planetaria(fecha, p, tz)) for a, p in (("Salud", "Sol"), ("Amor", "Venus"), ("Dinero", "Júpiter"))]
    horas = [(a, x) for a, x in horas if x]
    hv = fin_vacia.astimezone(tz) if vacia else None
    cuando = (f"las {hv.strftime('%H:%M')}" + ("" if hv.date() == fecha else f" del {hv.day}")) if vacia else ""
    panel[7] = ("Horaria y electiva", "Horary and electional",
                (f"Luna vacía de curso hasta {cuando}: mejor no firmar ni hacer compras grandes antes. " if vacia else "La Luna no está vacía de curso: buen día para decidir. ")
                + "Mejores horas: " + (", ".join(f"{a.lower()} {x[0]}–{x[1]}" for a, x in horas) or "sin horas completas hoy") + ".",
                (f"Void-of-course Moon until {hv.strftime('%H:%M')}" + ("" if hv.date() == fecha else f" on day {hv.day}") + ": better not to sign or make big purchases before then. " if vacia else "The Moon is not void of course: a good day to decide. ")
                + "Best hours: " + (", ".join(f"{AREA_EN[a].lower()} {x[0]}–{x[1]}" for a, x in horas) or "no full hours today") + ".")
    universal = {
        "China": OFICIALES[of][3], "Maya": TZOLKIN[sg][4], "Azteca": TZOLKIN[sg][4], "Birmana": bir[5],
        "Tibetana": TIBET[tithi][2] if tithi in TIBET else voto(),
        "Inca": voto(Dinero=1) if creciente and elong > 15 else voto(Salud=1) if not creciente and elong < 345 else voto(),
        "Electiva": voto(Dinero=-1) if vacia else voto(Dinero=1),
    }
    # ---------- mes mostrado (para el consenso mensual)
    am, mm = mes_mostrado or (fecha.year, fecha.month)
    tm = dt.datetime(am, mm, 15, 12, 0, tzinfo=tz)
    Lm = astros.longitudes(tm)
    jup_s, sat_s = (Lm["Júpiter"] - ayanamsa(tm)) % 360, (Lm["Saturno"] - ayanamsa(tm)) % 360
    nn_m = nodo_norte(tm)
    mh_m = mes_hebreo(dt.date(am, mm, 15))
    inca_m = INCA[mm - 1]
    hz_m = HZ.calcular(dt.date(am, mm, 1))
    hz_d = HZ.calcular(fecha)

    signos = []
    for s in range(12):
        dia, mes = [], []

        def add(lista, nombre, nombre_en, es, en, v):
            lista.append({"t": nombre, "t_en": nombre_en, "es": es, "en": en, "v": v})
        # 1 occidental / helénica: las estrellas del propio diario
        estr = {a: hz_d["signos"][s]["dia"][a]["estrellas"] for a in AREAS}
        add(dia, "Occidental y helénica", "Western and Hellenistic", "Las estrellas del día que calcula Cofrade News (tránsitos, aspectos de la Luna y regente).",
            "The day's stars computed by Cofrade News (transits, Moon aspects and ruler).", {a: (1 if estr[a] >= 4 else -1 if estr[a] <= 2 else 0) for a in AREAS})
        # 2 numerología
        nd = hz_d["signos"][s]["num_dia"]
        vn = voto()
        for a, x in HZ._numero_aporte(nd):
            vn[a] = 1
        add(dia, "Numerología", "Numerology", f"Número personal del día {nd}: {esc(HZ.NUMEROS[nd])}.", f"Personal number of the day {nd}: {esc(NUM_EN.get(HZ.NUMEROS[nd], ''))}.", vn)
        # 3 védica: tránsito de la Luna desde el signo (gochara)
        hl = casa(s, luna_sid)
        # gochara clásico de la Luna: buena en las casas 1, 3, 6, 7, 10 y 11 desde el signo; difícil en 2, 4, 5, 8, 9 y 12
        buena = hl in (1, 3, 6, 7, 10, 11)
        vv = voto(Salud=1 if buena else -1 if hl in (8, 12) else 0, Amor=1 if hl in (1, 7) else -1 if hl in (4, 5) else 0,
                  Dinero=1 if hl in (3, 6, 10, 11) else -1 if hl in (2, 9, 12) else 0)
        nota_v = {8: "Chandrashtama, día de cautela", 12: "gastos y cansancio", 7: "encuentros", 11: "ganancias", 10: "trabajo", 1: "ánimo propio",
                  3: "iniciativa", 6: "vencer obstáculos", 2: "gastos en la familia", 4: "inquietud en casa", 5: "preocupaciones", 9: "trámites lentos"}[hl]
        nota_e = {8: "Chandrashtama, a day for caution", 12: "expenses and fatigue", 7: "encounters", 11: "gains", 10: "work", 1: "your own spirits",
                  3: "initiative", 6: "overcoming obstacles", 2: "family expenses", 4: "unrest at home", 5: "worries", 9: "slow paperwork"}[hl]
        add(dia, "Védica", "Vedic", f"Luna sideral en tu casa {hl}: {'tránsito favorable' if buena else 'tránsito difícil'} ({nota_v}).",
            f"Sidereal Moon in your house {hl}: {'favorable' if buena else 'difficult'} transit ({nota_e}).", vv)
        # 4 caldea: el regente del día frente al regente de tu signo (amistades planetarias)
        rs = REG[s]
        rel = 1 if reg_dia == rs or reg_dia in AMIGOS.get(rs, ()) else -1 if reg_dia in ENEMIGOS.get(rs, ()) else 0
        vc = voto(**{HZ.AREA_DIA[reg_dia]: rel})
        add(dia, "Babilónica y caldea", "Babylonian and Chaldean", f"El día lo rige {HZ._art(reg_dia)}" + (", que también es tu regente." if reg_dia == rs else f", {'en amistad' if rel > 0 else 'en enemistad' if rel < 0 else 'neutral'} con {HZ._art(rs)}, tu regente."),
            f"The day is ruled by {PL_EN[reg_dia]}, {'your own ruler' if reg_dia == rs else 'a friend of' if rel > 0 else 'an enemy of' if rel < 0 else 'neutral to'}{'' if reg_dia == rs else ' ' + PL_EN[rs] + ', your ruler'}.", vc)
        # 5 árabe: la Parte de la Fortuna desde tu signo
        hf = casa(s, fortuna)
        va = voto(Dinero=1 if hf in (1, 2, 10, 11) else -1 if hf in (6, 8, 12) else 0, Amor=1 if hf in (5, 7) else 0)
        add(dia, "Árabe e islámica", "Arabic and Islamic", f"La Parte de la Fortuna cae en tu casa {hf} ({esc(HZ.CASA_CORTA[hf])}).",
            f"The Lot of Fortune falls in your house {hf}.", va)
        # 6 dracónica y kármica: el Nodo Norte desde tu signo
        hn = casa(s, nn)
        vd = voto(Dinero=1 if hn in (2, 10, 11) else -1 if hn in (4, 5, 8) else 0, Amor=1 if hn in (5, 7) else -1 if hn in (1, 11) else 0,
                  Salud=1 if hn in (1, 6) else -1 if hn in (7, 12) else 0)
        add(dia, "Dracónica y kármica", "Draconic and karmic", f"Nodo Norte en {SIG[int(nn // 30)]}, tu casa {hn}: allí está tu aprendizaje; el Nodo Sur, en tu casa {(hn + 5) % 12 + 1}.",
            f"North Node in {SIG_EN[int(nn // 30)]}, your house {hn}: your lesson lies there; the South Node is in your house {(hn + 5) % 12 + 1}.", vd)
        # 7 cabalística: tu mes hebreo
        if mh:
            vk = voto(Salud=1, Amor=1) if mh[0] == s else voto(Amor=-1) if mh[0] == (s + 6) % 12 else voto()
            add(dia, "Cabalística", "Kabbalistic", f"Tu mes es {CABALA[s][0]}, letra {CABALA[s][1]}" + (": hoy es tu mes." if mh[0] == s else "."),
                f"Your month is {CABALA[s][0]}, letter {CABALA[s][1]}" + (": today is your month." if mh[0] == s else "."), vk)
        # 9 horaria y electiva: la mejor hora de cada área
        add(dia, "Horaria y electiva", "Horary and electional", "", "", universal["Electiva"])
        # 10-14 tradiciones del día comunes (su texto está en el panel)
        for k, (n_es, n_en) in (("China", ("China y BaZi", "Chinese and BaZi")), ("Maya", ("Maya", "Maya")), ("Azteca", ("Azteca", "Aztec")),
                                ("Birmana", ("Birmana", "Burmese")), ("Tibetana", ("Tibetana", "Tibetan")), ("Inca", ("Cosmovisión inca", "Inca worldview"))):
            add(dia, n_es, n_en, "", "", universal[k])

        # ---------- el mes
        estr_m = {a: hz_m["signos"][s]["mes"][a]["estrellas"] for a in AREAS}
        add(mes, "Occidental y helénica", "Western and Hellenistic", "Las estrellas del mes de Cofrade News.", "Cofrade News' stars for the month.",
            {a: (1 if estr_m[a] >= 4 else -1 if estr_m[a] <= 2 else 0) for a in AREAS})
        nm = hz_m["signos"][s]["num_mes"]
        vnm = voto()
        for a, x in HZ._numero_aporte(nm):
            vnm[a] = 1
        add(mes, "Numerología", "Numerology", f"Número del mes {nm}: {esc(HZ.NUMEROS[nm])}.", f"Month number {nm}: {esc(NUM_EN.get(HZ.NUMEROS[nm], ''))}.", vnm)
        hj, hs = casa(s, jup_s), casa(s, sat_s)
        vvm = voto(Dinero=1 if hj in (2, 9, 11) else 0, Amor=1 if hj in (5, 7) else 0,
                   Salud=1 if hs in (3, 6, 11) else -1 if hs in (1, 2, 12, 8) else 0)
        sade = " Sade Sati (Saturno cerca de tu signo): paciencia." if hs in (12, 1, 2) else ""
        add(mes, "Védica", "Vedic", f"Júpiter sideral en tu casa {hj}{' (favorable)' if hj in (2, 5, 7, 9, 11) else ''}; Saturno en tu casa {hs}{' (favorable)' if hs in (3, 6, 11) else ''}.{sade}",
            f"Sidereal Jupiter in your house {hj}{' (favorable)' if hj in (2, 5, 7, 9, 11) else ''}; Saturn in your house {hs}{' (favorable)' if hs in (3, 6, 11) else ''}."
            + (" Sade Sati (Saturn near your sign): patience." if sade else ""), vvm)
        hnm = casa(s, nn_m)
        add(mes, "Dracónica y kármica", "Draconic and karmic", f"Nodo Norte en tu casa {hnm}.", f"North Node in your house {hnm}.",
            voto(Dinero=1 if hnm in (2, 10, 11) else -1 if hnm in (4, 5, 8) else 0, Amor=1 if hnm in (5, 7) else -1 if hnm in (1, 11) else 0,
                 Salud=1 if hnm in (1, 6) else -1 if hnm in (7, 12) else 0))
        if mh_m:
            add(mes, "Cabalística", "Kabbalistic", f"Mes hebreo de {CABALA[mh_m[0]][0]}" + (": es tu mes." if mh_m[0] == s else "."),
                f"Hebrew month of {CABALA[mh_m[0]][0]}" + (": it is your month." if mh_m[0] == s else "."),
                voto(Salud=1, Amor=1) if mh_m[0] == s else voto(Amor=-1) if mh_m[0] == (s + 6) % 12 else voto())
        add(mes, "Cosmovisión inca", "Inca worldview", f"{inca_m[0]}: {inca_m[1]}.", f"{inca_m[0]}: {inca_m[2]}.",
            voto(Dinero=1) if mm in (5, 4) else voto(Salud=1) if mm in (1, 12) else voto())
        signos.append({"dia": dia, "mes": mes})
    return {"panel": panel, "signos": signos, "mes": (am, mm), "hz_mes": hz_m}


def consenso(lista):
    out = {}
    for a in AREAS:
        v = [x["v"][a] for x in lista]
        out[a] = (sum(1 for x in v if x > 0), sum(1 for x in v if x == 0), sum(1 for x in v if x < 0))
    return out


# ------------------------------------------------------------------ dibujo
CSS = (f'<style id="{MARCA}-css">.{MARCA}p{{margin:14px 0 4px;padding:14px 16px;border:1px solid var(--linea,#e5dfd3);border-radius:14px;background:var(--card,#fff)}}'
       f'.{MARCA}p summary,.{MARCA} summary{{cursor:pointer;font-weight:600;color:var(--tinta,#0B1F3A);list-style-position:outside}}'
       f'.{MARCA}p ul,.{MARCA} ul{{margin:8px 0 0;padding-left:18px}}.{MARCA}p li,.{MARCA} li{{margin:3px 0;font-size:13.5px;line-height:1.45}}'
       f'.{MARCA}{{margin:10px 0 6px;padding:10px 12px;border:1px dashed var(--oro,#B8892B);border-radius:12px}}'
       f'.{MARCA}r{{border-style:solid;background:var(--card,#fff)}}.{MARCA}r .tr-con{{line-height:1.5}}.{MARCA}r div.cn-en{{display:none}}html[lang^="en"] .{MARCA}r div.cn-en{{display:block}}'
       f'.{MARCA} .tr-con{{margin:6px 0 2px;font-size:13.5px}}.{MARCA} .estr{{white-space:nowrap}}.{MARCA} .tr-v{{font-size:12px;color:var(--gris,#6b6b6b)}}'
       f'.{MARCA} .tr-con b{{font-weight:600}}.{MARCA} .tr-v{{font-variant-numeric:tabular-nums;white-space:nowrap}}'
       f'.{MARCA} .tr-pie,.{MARCA}p .tr-pie{{margin:8px 0 0;font-size:12px;color:var(--gris,#6b6b6b)}}'
       f'.horo[data-vista=hoy] .{MARCA} .tr-mes,.horo[data-vista=mes] .{MARCA} .tr-hoy,.horo[data-vista=hoy] .{MARCA}p .tr-mes,.horo[data-vista=mes] .{MARCA}p .tr-hoy{{display:none}}'
       f'.horo:not([data-vista=hoy]):not([data-vista=mes]) .{MARCA}p{{display:none}}'
       f'.horo[data-vista=hoy] .{MARCA}m,.horo[data-vista=mes] .signo>p.destacada:not(.{MARCA}m),.horo[data-vista=mes] .signo>p.foco:not(.{MARCA}m){{display:none}}'
       f'.{MARCA} .cn-en,.{MARCA}p .cn-en{{display:none}}html[lang^="en"] .{MARCA} .cn-en,html[lang^="en"] .{MARCA}p .cn-en{{display:inline}}'
       f'html[lang^="en"] .{MARCA} .cn-es,html[lang^="en"] .{MARCA}p .cn-es{{display:none}}'
       f'@media print{{.{MARCA}p,.{MARCA}{{break-inside:avoid}}.{MARCA} .tr-hoy,.{MARCA} .tr-mes{{display:block!important}}}}</style>')

PIE = bil("Cada tradición se calcula para Santiago a las 08:00 con reglas clásicas simplificadas, y vota a favor, neutra o en contra en cada área. "
          "Las estrellas del diario no cambian. Sección de entretenimiento: ninguna tradición ha demostrado poder predecir.",
          "Each tradition is computed for Santiago at 08:00 with simplified classical rules and votes for, neutral or against in each area. "
          "The newsletter's stars do not change. Entertainment section: no tradition has been shown to predict events.")


def estrellas(f, n, e):
    """Estrellas de 0 a 5 del consenso de un área: 2,5 es neutro; cada voto a favor suma y cada voto en contra resta, en proporción a
    las tradiciones que opinan (mínimo tres cuartos del total, para que pocas voces no den 5 estrellas)."""
    total = f + n + e
    if not total:
        return 3
    x = 2.5 + 2.5 * (f - e) / max(f + e, total * 0.75)
    return max(0, min(5, int(math.floor(x + 0.5))))


def estr_html(k):
    return f'<span class="estr" aria-label="{k} de 5">{"★" * k}<span class="apag">{"★" * (5 - k)}</span></span>'


def _con_html(c, titulo_es, titulo_en):
    """Consenso por área con estrellas (lo que más se votó) y, chico, el detalle de los votos."""
    filas = "".join(f'<p class="tr-con"><b>{bil(a, AREA_EN[a])}</b> {estr_html(estrellas(f, n, e))} '
                    f'<span class="tr-v">{bil(f"{f} a favor · {n} neutras · {e} en contra", f"{f} for · {n} neutral · {e} against")}</span></p>'
                    for a, (f, n, e) in c.items())
    return f'<p class="tr-con"><b>{bil(titulo_es, titulo_en)}</b></p>{filas}'


def _lista(items):
    return "<ul>" + "".join(f'<li><b>{bil(esc(x["t"]), esc(x["t_en"]))}</b> · {bil(x["es"], x["en"])}</li>' for x in items if x["es"]) + "</ul>"


def html_panel(d):
    meses = HZ.MESES[d["mes"][1] - 1]
    lis = "".join(f'<li><b>{bil(esc(a), esc(b))}</b> · {bil(c, e)}</li>' for a, b, c, e in d["panel"])
    return (f'<details class="{MARCA}p" data-no-tr translate="no"><summary>{bil("El cielo de hoy en 14 tradiciones", "Today\'s sky in 14 traditions")}</summary>'
            f'<div class="tr-hoy"><ul>{lis}</ul></div>'
            f'<div class="tr-mes"><p class="tr-pie">{bil(f"El consenso de {meses} está en cada signo, dentro de «Qué dicen otras cosmovisiones».", "Each sign has the month consensus inside «What other worldviews say».")}</p></div>'
            f'<p class="tr-pie">{PIE}</p></details>')


def html_signo(sd, mes_es, mes_en):
    n_d = len(sd["dia"])
    hoy = _con_html(consenso(sd["dia"]), f"Consenso de {n_d} tradiciones hoy", f"Consensus of {n_d} traditions today")
    n_m = len(sd["mes"])
    mes = _con_html(consenso(sd["mes"]), f"Consenso de {n_m} tradiciones en {mes_es}", f"Consensus of {n_m} traditions in {mes_en}")
    return (f'<details class="{MARCA}" data-no-tr translate="no"><summary>{bil("Qué dicen otras cosmovisiones", "What other worldviews say")}</summary>'
            f'<div class="tr-hoy">{hoy}{_lista(sd["dia"])}<p class="tr-pie">{bil("China, maya, azteca, birmana, tibetana, inca y horaria: su lectura de hoy está en el panel «El cielo de hoy en 14 tradiciones».", "Chinese, Maya, Aztec, Burmese, Tibetan, Inca and horary: their reading for today is in the «Today\'s sky in 14 traditions» panel.")}</p></div>'
            f'<div class="tr-mes">{mes}{_lista(sd["mes"])}</div></details>')


# ------------------------------------------------------------------ resumen en simple (30-11-2026, Germán: «agrega un breve resumen
# (que sea desplegable) por cada Signo, indicando cómo estas otras Astrologías impactan en cada Signo y cómo coinciden o se
# complementan todas estas visiones o ciencias, explicado en un lenguaje muy fácil de entender, para que sea realmente útil»)
NOMBRE_SIMPLE = {"Occidental y helénica": ("la astrología occidental", "Western astrology"), "Numerología": ("la numerología", "numerology"),
                 "Védica": ("la astrología védica", "Vedic astrology"), "Babilónica y caldea": ("la astrología caldea", "Chaldean astrology"),
                 "Árabe e islámica": ("la astrología árabe", "Arabic astrology"), "Dracónica y kármica": ("la astrología kármica", "karmic astrology"),
                 "Cabalística": ("la cábala", "the Kabbalah"), "Horaria y electiva": ("la astrología horaria", "horary astrology"),
                 "China y BaZi": ("el almanaque chino", "the Chinese almanac"), "Maya": ("el calendario maya", "the Maya calendar"),
                 "Azteca": ("el calendario azteca", "the Aztec calendar"), "Birmana": ("la astrología birmana", "Burmese astrology"),
                 "Tibetana": ("el calendario tibetano", "the Tibetan calendar"), "Cosmovisión inca": ("la cosmovisión inca", "the Inca worldview")}
CONSEJO = {"Salud": {1: ("buen momento para moverte, retomar hábitos y cuidarte", "a good time to get moving, restart habits and look after yourself"),
                     0: ("mantén tu rutina y duerme bien", "keep your routine and sleep well"),
                     -1: ("baja el ritmo, descansa y no te exijas de más", "slow down, rest and don't push yourself too hard")},
           "Amor": {1: ("buen momento para conversar, reconciliarte o hacer un gesto cariñoso", "a good time to talk, make up or make a loving gesture"),
                    0: ("los pequeños gestos bastan", "small gestures are enough"),
                    -1: ("elige bien las palabras y evita discutir por detalles", "choose your words well and avoid arguing over details")},
           "Dinero": {1: ("buen momento para avanzar trámites, cobrar o negociar", "a good time to move paperwork forward, collect or negotiate"),
                      0: ("sigue tu presupuesto, sin apuestas", "stick to your budget, no gambles"),
                      -1: ("evita compras grandes y revisa todo antes de firmar", "avoid big purchases and check everything before signing")}}
AREA_SIMPLE = {"Salud": ("tu salud y energía", "your health and energy"), "Amor": ("el amor y la familia", "love and family"), "Dinero": ("el dinero y el trabajo", "money and work")}


def _y(lista, conj="y"):
    return lista[0] if len(lista) == 1 else ", ".join(lista[:-1]) + f" {conj} " + lista[-1]


def _quienes(items, en=False):
    """Junta los nombres sin repetir «astrología»: «las astrologías occidental y caldea, y el almanaque chino»."""
    if en:
        astro = [x[1].replace(" astrology", "") for x in items if x[1].endswith(" astrology")]
        otros = [x[1] for x in items if not x[1].endswith(" astrology")]
        partes = ([f"{_y(astro, 'and')} astrology"] if astro else []) + otros
        return _y(partes, "and")
    astro = [x[0].replace("la astrología ", "") for x in items if x[0].startswith("la astrología ")]
    otros = [x[0] for x in items if not x[0].startswith("la astrología ")]
    partes = ([f"las astrologías {_y(astro)}" if len(astro) > 1 else f"la astrología {astro[0]}"] if astro else []) + otros
    return _y(partes)


CORTO = {"Occidental y helénica": ("occidental", "Western"), "Numerología": ("numerología", "numerology"), "Védica": ("védica", "Vedic"),
         "Babilónica y caldea": ("caldea", "Chaldean"), "Árabe e islámica": ("árabe", "Arabic"), "Dracónica y kármica": ("kármica", "karmic"),
         "Cabalística": ("cábala", "Kabbalah"), "Horaria y electiva": ("horaria", "horary"), "China y BaZi": ("china", "Chinese"), "Maya": ("maya", "Maya"),
         "Azteca": ("azteca", "Aztec"), "Birmana": ("birmana", "Burmese"), "Tibetana": ("tibetana", "Tibetan"), "Cosmovisión inca": ("inca", "Inca")}


def resumen(lista, signo, cuando_es, cuando_en):
    """30-11-2026 (Germán: «coloca como respuesta sólo donde exista más consenso... si 4 están a favor, 3 son neutras y 2 en contra,
    destaca la opinión de las 4 a favor y, como hubo 3 neutras, matiza indicando que igual debe moderar un poco la expectativa... no
    nombrar a todas diciendo que las opiniones están divididas»). Por área: manda el lado con más votos (a favor o en contra) y sus
    estrellas; las neutras solo moderan; nunca «divididas». → (html_es, html_en)"""
    c = consenso(lista)
    k = {a: estrellas(*c[a]) for a in AREAS}
    es, en = [], []
    for a in AREAS:
        f, n, e = c[a]
        lado = [x for x in lista if x["v"][a] > 0] if f > e else [x for x in lista if x["v"][a] < 0] if e > f else []
        nombres = [CORTO[x["t"]] for x in lado][:3]
        if len(lado) > 3:
            cuales_es = f" ({', '.join(x[0] for x in nombres)} y otras)"
            cuales_en = f" ({', '.join(x[1] for x in nombres)} and others)"
        else:
            cuales_es = f" ({_y([x[0] for x in nombres])})" if nombres else ""
            cuales_en = f" ({_y([x[1] for x in nombres], 'and')})" if nombres else ""
        if f > e:
            t_es = f"{f} tradiciones lo ven a favor{cuales_es}" if f > 1 else f"una tradición lo ve a favor{cuales_es}"
            t_en = f"{f} traditions see it favorably{cuales_en}" if f > 1 else f"one tradition sees it favorably{cuales_en}"
            if 2 * n >= f and k[a] < 5:
                t_es += "; como varias no marcan nada especial, modera un poco la expectativa"
                t_en += "; since several mark nothing special, keep expectations a little modest"
        elif e > f:
            t_es = f"{e} tradiciones piden cuidado{cuales_es}" if e > 1 else f"una tradición pide cuidado{cuales_es}"
            t_en = f"{e} traditions ask for care{cuales_en}" if e > 1 else f"one tradition asks for care{cuales_en}"
            if 2 * n >= e and k[a] > 0:
                t_es += "; la mayoría no ve nada grave, así que basta con prudencia"
                t_en += "; most see nothing serious, so prudence is enough"
        else:
            t_es = "ninguna tendencia se impone: es un " + ("día" if cuando_es == "hoy" else "mes") + " normal"
            t_en = "no trend prevails: a normal " + ("day" if cuando_es == "hoy" else "month")
        tono = 1 if k[a] >= 4 else -1 if k[a] <= 2 else 0
        es.append(f"<b>{a}</b> {estr_html(k[a])} {t_es[0].upper() + t_es[1:]}. {CONSEJO[a][tono][0][0].upper() + CONSEJO[a][tono][0][1:]}.")
        en.append(f"<b>{AREA_EN[a]}</b> {estr_html(k[a])} {t_en[0].upper() + t_en[1:]}. {CONSEJO[a][tono][1][0].upper() + CONSEJO[a][tono][1][1:]}.")
    mejor = max(AREAS, key=lambda a: (k[a], c[a][0]))
    peor = min(AREAS, key=lambda a: (k[a], -c[a][2]))
    if k[mejor] == 3 and k[peor] == 3:
        leve = [a for a in AREAS if c[a][0] > c[a][2]]
        if len(leve) == len(AREAS):
            cierre_es = f"<b>En resumen:</b> para {signo[0]}, {cuando_es} viene tranquilo, con leve viento a favor en todo."
            cierre_en = f"<b>In short:</b> for {signo[1]}, {cuando_en} looks calm, with a light tailwind across the board."
        elif leve:
            cierre_es = f"<b>En resumen:</b> para {signo[0]}, {cuando_es} viene tranquilo, con leve viento a favor en {_y([AREA_SIMPLE[a][0] for a in leve])}."
            cierre_en = f"<b>In short:</b> for {signo[1]}, {cuando_en} looks calm, with a light tailwind in {_y([AREA_SIMPLE[a][1] for a in leve], 'and')}."
        else:
            cierre_es = f"<b>En resumen:</b> para {signo[0]}, {cuando_es} viene tranquilo; aprovecha para la rutina."
            cierre_en = f"<b>In short:</b> for {signo[1]}, {cuando_en} looks calm; make the most of your routine."
    else:
        cierre_es = f"<b>En resumen:</b> para {signo[0]}, {cuando_es} lo mejor está en {AREA_SIMPLE[mejor][0]}" + (
            f"; ve con calma en {AREA_SIMPLE[peor][0]}." if k[peor] <= 2 else ".")
        cierre_en = f"<b>In short:</b> for {signo[1]}, the best {cuando_en} is in {AREA_SIMPLE[mejor][1]}" + (
            f"; take it easy with {AREA_SIMPLE[peor][1]}." if k[peor] <= 2 else ".")
    total = len(lista)
    nota_es = f"Las estrellas resumen el voto de {total} tradiciones que miran cosas distintas (planetas, Luna, calendarios y números). Tres estrellas es un día normal; más estrellas, más tradiciones coinciden a favor; menos, más piden cuidado."
    nota_en = f"The stars summarize the vote of {total} traditions that look at different things (planets, the Moon, calendars and numbers). Three stars is a normal day; more stars, more traditions agree it is favorable; fewer, more ask for care."
    p_es = "".join(f'<p class="tr-con">{x}</p>' for x in es) + f'<p class="tr-con">{cierre_es}</p><p class="tr-pie">{nota_es}</p>'
    p_en = "".join(f'<p class="tr-con">{x}</p>' for x in en) + f'<p class="tr-con">{cierre_en}</p><p class="tr-pie">{nota_en}</p>'
    return p_es, p_en


def html_resumen(sd, s, mes_es, mes_en):
    sig = (SIG[s], SIG_EN[s])
    d_es, d_en = resumen(sd["dia"], sig, "hoy", "today")
    m_es, m_en = resumen(sd["mes"], sig, f"en {mes_es}", f"in {mes_en}")
    return (f'<details class="{MARCA} {MARCA}r" data-no-tr translate="no"><summary>{bil("Qué dicen otras tradiciones", "What other traditions say")}</summary>'
            f'<div class="tr-hoy"><div class="cn-es" lang="es">{d_es}</div><div class="cn-en" lang="en">{d_en}</div></div>'
            f'<div class="tr-mes"><div class="cn-es" lang="es">{m_es}</div><div class="cn-en" lang="en">{m_en}</div></div></details>')


# ------------------------------------------------------------------ encabezado del mes (30-11-2026, Germán: «No puede ser que la frase
# (o el consejo) para el Horóscopo de Hoy y el Horóscopo del próximo mes sea exactamente la misma frase..... Algo no funciona bien»).
# La frase destacada y la línea del foco de cada signo son del DÍA (las calcula el diario con la Luna de hoy) y se veían también en la
# vista del mes. Ahora la vista del mes muestra su propia frase y su propio foco, calculados con el cielo del mes que se muestra.
FRASE_MES = {
    ("Salud", 1): [("Este mes tu energía es tu mejor aliada: úsala.", "This month your energy is your best ally: use it."),
                   ("Un mes para ponerte en forma y sentirte bien.", "A month to get in shape and feel good."),
                   ("Cuerpo y ánimo en alza: empieza ese buen hábito.", "Body and mood on the rise: start that good habit.")],
    ("Salud", 0): [("Un mes parejo: la constancia hace la diferencia.", "An even month: consistency makes the difference."),
                   ("Cuida tus rutinas y el mes te devolverá el favor.", "Look after your routines and the month will return the favor."),
                   ("Ritmo tranquilo: duerme bien y muévete a diario.", "A calm pace: sleep well and move every day.")],
    ("Salud", -1): [("Este mes, el descanso también es productividad.", "This month, rest is also productivity."),
                    ("Baja una marcha: tu cuerpo te lo agradecerá.", "Shift down a gear: your body will thank you."),
                    ("Un mes para cuidarte más que para exigirte.", "A month to look after yourself rather than push yourself.")],
    ("Amor", 1): [("Un mes para acercarte y querer sin apuro.", "A month to draw closer and love without hurry."),
                  ("Los afectos florecen este mes: abre el corazón.", "Affection blossoms this month: open your heart."),
                  ("Este mes, un gesto sincero vale oro.", "This month, a sincere gesture is worth gold.")],
    ("Amor", 0): [("En el amor, los detalles de cada día sostienen el mes.", "In love, everyday details hold the month together."),
                  ("Un mes tranquilo para cuidar lo que ya tienes.", "A calm month to care for what you already have."),
                  ("Escuchar más y suponer menos: esa es la clave del mes.", "Listen more and assume less: that is the key this month.")],
    ("Amor", -1): [("Este mes, la paciencia evita muchos malentendidos.", "This month, patience prevents many misunderstandings."),
                   ("Palabras con calma: el mes premia la serenidad.", "Calm words: the month rewards serenity."),
                   ("Un mes para sanar más que para discutir.", "A month to heal rather than to argue.")],
    ("Dinero", 1): [("Un mes para sembrar y cobrar lo que es tuyo.", "A month to sow and collect what is yours."),
                    ("Tu trabajo se hace ver este mes: muéstralo.", "Your work stands out this month: show it."),
                    ("Buen mes para negociar con números claros.", "A good month to negotiate with clear numbers.")],
    ("Dinero", 0): [("Orden y presupuesto: tu mejor inversión del mes.", "Order and budget: your best investment this month."),
                    ("Un mes de rutina que construye a largo plazo.", "A month of routine that builds for the long run."),
                    ("Sin apuro con el dinero: paso firme, sin apuestas.", "No rush with money: steady steps, no gambles.")],
    ("Dinero", -1): [("Este mes, cuida tu caja y lee antes de firmar.", "This month, protect your cash and read before signing."),
                     ("Un mes para ajustar gastos y evitar deudas.", "A month to trim expenses and avoid debt."),
                     ("Prudencia con el dinero: lo urgente primero.", "Caution with money: urgent things first.")],
}


def encabezado_mes(s, sd, hz_mes, am, mm, usados):
    """Frase destacada y foco del mes para el signo s → (frase_es, frase_en, foco_es, foco_en)."""
    c = consenso(sd["mes"])
    neto = {a: f - e for a, (f, n, e) in c.items()}
    # el área con la señal más clara del mes manda la frase; si sus frases ya las usó otro signo, la siguiente área (nunca dos iguales)
    orden = sorted(AREAS, key=lambda a: (-abs(neto[a]), -neto[a], -c[a][0]))
    frase = None
    for area in orden:
        lista = FRASE_MES[(area, 1 if neto[area] > 0 else -1 if neto[area] < 0 else 0)]
        i0 = (s * 7 + am * 12 + mm) % len(lista)
        frase = next((lista[(i0 + k) % len(lista)] for k in range(len(lista)) if lista[(i0 + k) % len(lista)][0] not in usados), None)
        if frase:
            break
    if not frase:
        frase = next(x for v in FRASE_MES.values() for x in v if x[0] not in usados)
    usados.add(frase[0])
    tz = HZ._zona()
    sol = astros.longitudes(dt.datetime(am, mm, 15, 12, 0, tzinfo=tz))["Sol"]
    hs = casa(s, sol)
    mes_es, mes_en = HZ.MESES[mm - 1], ["January", "February", "March", "April", "May", "June", "July", "August", "September", "October", "November", "December"][mm - 1]
    foco_es = f"En {mes_es}, el Sol recorre tu casa {hs}: {HZ.CASAS[hs]}"
    foco_en = f"In {mes_en}, the Sun crosses your house {hs}: {CASAS_EN[HZ.CASAS[hs]]}"
    for lu in hz_mes.get("lunaciones") or []:
        h = (lu["signo"] - s) % 12 + 1
        d = int(lu["fecha"][8:10])
        foco_es += f" · {lu['tipo']} del {d}, tu casa {h}"
        foco_en += f" · {'New' if lu['tipo'] == 'Luna nueva' else 'Full'} Moon on day {d}, your house {h}"
    return frase[0], frase[1], foco_es, foco_en


def aplicar(h, fecha):
    """Agrega el panel y el desplegable de cada signo a la sección del horóscopo. Idempotente. → (html, cambios, avisos)."""
    a = h.find('<section class="sec" id="horoscopo">')
    b = h.find("</section>", a) if a >= 0 else -1
    if a < 0 or b < 0:
        return h, [], ["la edición no trae la sección del horóscopo: no se agregan las tradiciones"]
    sec = h[a:b]
    if f'data-{MARCA}="{VERSION}"' in sec:
        return h, [], []
    if f'class="{MARCA}p"' in sec or f'id="{MARCA}-css"' in h or f'{MARCA}m"' in sec:   # versión anterior (con la celta): se quita para poner la nueva
        h = re.sub(r'<style id="tr15-css">.*?</style>', "", h, count=1, flags=re.S)
        a = h.find('<section class="sec" id="horoscopo">')
        b = h.find("</section>", a)
        sec = re.sub(r'<details class="tr15[^"]*".*?</details>|<p class="(?:destacada|foco) tr15m"[^>]*>.*?</p>', "", h[a:b], flags=re.S)
    m = re.search(r'<span class="mn">Horóscopo de (' + "|".join(HZ.MESES) + r')</span>', sec)
    mes_n = (HZ.MESES.index(m.group(1)) + 1) if m else fecha.month
    anio = fecha.year + (1 if mes_n < fecha.month else 0)
    d = calcular(fecha, (anio, mes_n))
    mes_es, mes_en = HZ.MESES[mes_n - 1], ["January", "February", "March", "April", "May", "June", "July", "August", "September", "October", "November", "December"][mes_n - 1]
    n = [0]

    usados = set()
    cab = [encabezado_mes(i, d["signos"][i], d["hz_mes"], d["mes"][0], d["mes"][1], usados) for i in range(12)]

    def poner(mm):
        i = int(mm.group(1))
        n[0] += 1
        fe, fn, oe, on = cab[i]
        bloque = mm.group(0)
        # la frase y el foco del mes van justo después de los del día; cada vista muestra solo los suyos
        bloque = re.sub(r'(<p class="foco">.*?</p>)', lambda x: x.group(1) + f'<p class="destacada {MARCA}m" data-no-tr translate="no">«{bil(esc(fe), esc(fn))}»</p>'
                        f'<p class="foco {MARCA}m" data-no-tr translate="no">{bil(esc(oe), esc(on))}</p>', bloque, count=1, flags=re.S)
        return bloque + html_resumen(d["signos"][i], i, mes_es, mes_en) + html_signo(d["signos"][i], mes_es, mes_en)
    # el desplegable va al final de cada signo, justo antes de la estrofa (no cambia nada de lo que ya está)
    sec2 = re.sub(r'(?s)<article class="signo" id="signo-(\d+)">.*?(?=<blockquote class="estrofa">)', poner, sec)
    if n[0] != 12 or '<div class="signos">' not in sec2:
        return h, [], [f"no agregué las 14 tradiciones: la sección no tiene la forma esperada ({n[0]} de 12 signos)"]
    sec2 = sec2.replace('<div class="signos">', html_panel(d).replace(f'<details class="{MARCA}p"', f'<details class="{MARCA}p" data-{MARCA}="{VERSION}"', 1) + '<div class="signos">', 1)
    h = h[:a] + CSS + sec2 + h[b:]
    return h, [f"horóscopo: 14 tradiciones y su consenso agregados a los 12 signos ({fecha.isoformat()})"], []


if __name__ == "__main__":
    f = dt.date.fromisoformat(sys.argv[1]) if len(sys.argv) > 1 else dt.date.today()
    d = calcular(f)
    for a, b, c, e in d["panel"]:
        print(f"[{a}] {re.sub('<[^>]+>', '', c)}")
    for s in (0, 6):
        print("\n", SIG[s], consenso(d["signos"][s]["dia"]), consenso(d["signos"][s]["mes"]))
        for x in d["signos"][s]["dia"]:
            if x["es"]:
                print("  ", x["t"], "·", re.sub("<[^>]+>", "", x["es"]), x["v"])
