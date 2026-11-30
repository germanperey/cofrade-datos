#!/usr/bin/env python3
# © 2026 Cofrade News. Software propietario: todos los derechos reservados (Ley 17.336, Chile).
"""Horóscopo del mes siguiente, el último día de cada mes (30-11-2026, Germán: «el horóscopo del mes siempre deberá actualizarse
el último día del mes en curso... hoy es 30 de Noviembre y me debería mostrar el Horóscopo de Diciembre»).

El diario calcula el horóscopo mensual con el cielo del mes de la edición, así que el último día seguía mostrando el mes que termina.
Este programa, solo el último día del mes (hora de Santiago), cambia en la edición los 12 bloques «Tu <mes>» y el botón
«Horóscopo de <mes>» por los del mes siguiente, calculados con el MISMO código del diario (copia en herramientas/horoscopo_skill:
posiciones reales de los astros, sin internet). Cada frase nueva lleva su inglés para el botón EN/ES: primero la traducción que ya
tenga la edición; si no, una traducción por reglas de las frases del horóscopo (frases fijas del banco del diario más astros, signos,
casas y días). Si alguna frase no se puede traducir con seguridad, NO cambia nada y lo avisa (mejor el mes que termina completo que
un mes nuevo a medias en inglés). Se puede correr las veces que se quiera: lo ya adelantado no cambia.

Uso:  python3 herramientas/horoscopo_mes.py <edicion.html> [--hoy AAAA-MM-DD] [--forzar] [--seco]
Sale 0 (escribe el archivo si cambió e imprime qué hizo) · 3 error de uso."""
import datetime as dt
import json
import os
import re
import sys

AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, AQUI)
sys.path.insert(0, os.path.join(AQUI, "horoscopo_skill"))
import horoscopo as HZ  # noqa: E402
import limpiar_edicion as L  # noqa: E402

MESES_EN = ["January", "February", "March", "April", "May", "June", "July", "August", "September", "October", "November", "December"]
AREA = {"Salud": "Health", "Amor": "Love", "Dinero": "Money"}
PLANETA = {"Sol": "the Sun", "Luna": "the Moon", "Mercurio": "Mercury", "Venus": "Venus", "Marte": "Mars", "Júpiter": "Jupiter", "Saturno": "Saturn"}
SIGNO = {"Aries": "Aries", "Tauro": "Taurus", "Géminis": "Gemini", "Cáncer": "Cancer", "Leo": "Leo", "Virgo": "Virgo", "Libra": "Libra",
         "Escorpio": "Scorpio", "Sagitario": "Sagittarius", "Capricornio": "Capricorn", "Acuario": "Aquarius", "Piscis": "Pisces"}
ASPECTO = {"trígono": "trine", "cuadratura": "square", "sextil": "sextile", "oposición": "in opposition", "conjunción": "in conjunction"}
CASA_CORTA = {"identidad": "identity", "dinero propio": "own money", "comunicación": "communication", "hogar": "home", "romance": "romance",
              "rutinas": "routines", "pareja": "partnership", "finanzas compartidas": "shared finances", "horizontes": "horizons",
              "carrera": "career", "amistades": "friendships", "descanso": "rest"}
CASAS = {"identidad e iniciativa personal": "identity and personal initiative", "dinero propio y recursos": "own money and resources",
         "comunicación, trámites y entorno cercano": "communication, paperwork and close surroundings", "hogar y familia": "home and family",
         "romance, creatividad y disfrute": "romance, creativity and enjoyment", "trabajo diario y salud": "daily work and health",
         "pareja y socios": "partner and associates", "finanzas compartidas y transformación": "shared finances and transformation",
         "viajes, estudios y visión": "travel, studies and vision", "carrera y reconocimiento": "career and recognition",
         "amistades y proyectos en grupo": "friendships and group projects", "descanso, introspección y cierre de ciclos": "rest, introspection and closing cycles"}
NUMEROS = {"inicio, liderazgo e iniciativa": "beginnings, leadership and initiative", "cooperación, diplomacia y sensibilidad": "cooperation, diplomacy and sensitivity",
           "expresión, creatividad y vida social": "expression, creativity and social life", "orden, trabajo constante y bases firmes": "order, steady work and firm foundations",
           "cambio, movimiento y libertad": "change, movement and freedom", "armonía, hogar y afectos": "harmony, home and affection",
           "reflexión, estudio y vida interior": "reflection, study and inner life", "logros materiales, gestión y autoridad": "material achievements, management and authority",
           "cierre de ciclos, generosidad y visión amplia": "closing cycles, generosity and broad vision",
           "intuición e inspiración (número maestro)": "intuition and inspiration (master number)", "grandes proyectos y concreción (número maestro)": "big projects and results (master number)"}
# las frases fijas del horóscopo mensual del diario (horoscopo.MES), en el mismo orden
BANCO = {
    "Salud": {5: ["a month of great vitality: ideal to start an exercise plan and keep it up.", "high energy almost all month; use it to sort out schedules and improve habits.",
                  "body and mood in excellent shape; a good period for sports goals.", "a month of recovery and strength; what you start now will last.",
                  "a month to move more: walks, cycling or swimming will do you a lot of good.", "vitality stays with you all month; a good period to leave a bad habit behind."],
              4: ["a favorable month to organize sleep and eating routines.", "good overall balance; keep up regular physical activity.",
                  "stable health trending upward; listen to your body's signals.", "a good period to go back to walks or gentle exercise.",
                  "a month that is kind to the body: consistency and good sleep will be your allies.", "the weeks flow with good energy; don't skip your breaks."],
              3: ["an even month; the key will be not to let stress build up.", "a normal pace: combine work with breaks and time outdoors.",
                  "no warnings, but your habits need consistency.", "a month to keep what works and correct small excesses.",
                  "a month of steady energy: keep your routines and avoid weekend excesses.", "no big ups and downs; the key will be sleeping well and moving every day."],
              2: ["some demanding weeks; pace your energy and don't put off rest.", "possible tiredness mid-month; organize your schedule better.",
                  "watch your stress and your hours of sleep.", "a month that calls for moderation in food, alcohol and schedules.",
                  "a month to slow down: a schedule with free time and no late nights.", "energy runs out fast; spread your tasks well across the month."],
              1: ["a month to take special care: a light schedule and no overexertion.", "energy comes with ups and downs; put rest and prevention first.",
                  "avoid unnecessary physical risks and respect your hours of rest.", "a period of low energy: fewer commitments and more self-care.",
                  "a period to take it easy: fewer commitments and more time to recover your strength.", "a month that asks for a pause: listen to your body and don't push yourself too hard."]},
    "Amor": {5: ["a bright month for love: encounters, reconciliations and plans as a couple.", "romance and closeness mark the month; a good period to take an important step.",
                 "your charm will be on the rise: new relationships or renewed bonds.", "a month of affection and family celebrations.",
                 "a month of closeness and tenderness; ideal to celebrate with the one you love.", "your magnetism grows week by week: warmer bonds and pleasant encounters."],
             4: ["a good month to strengthen bonds and spend more time with your loved ones.", "harmony with your partner and friends; conversations that bring you closer.",
                 "the emotional climate improves week by week.", "a pleasant period for short trips or outings as a couple.",
                 "a good month for family reunions and pending conversations.", "the relationship grows stronger with small gestures and time together."],
             3: ["a stable month in love; everyday details will make the difference.", "no big changes: time to consolidate and care for what you have built.",
                 "a good period to listen and understand the other person's needs.", "affairs of the heart take their course; patience pays off.",
                 "a calm month in love: a good time to care for what you already have.", "relationships move forward unhurried; small gestures keep affection alive."],
             2: ["some emotional tension; honest dialogue will be key.", "a month of adjustments as a couple: avoid arguments over minor issues.",
                 "sensitivity is high; choose the right moment to talk.", "possible distance that is resolved with concrete gestures.",
                 "some friction from different rhythms; patience will avoid arguments.", "a month to review agreements as a couple calmly and without reproach."],
             1: ["a month to choose your words very carefully: misunderstandings can escalate.", "a period of emotional tests; don't make final decisions in the heat of the moment.",
                 "review expectations and give wounds time to heal.", "a delicate month emotionally: lean on your family and friends.",
                 "a sensitive period: avoid important decisions in love until the end of the month.", "emotions weigh more than usual; lean on those who truly care for you."]},
    "Dinero": {5: ["a month of economic opportunities: negotiations, promotions or new clients.", "an excellent period to complete projects and close deals.",
                   "your income and your professional reputation are favored.", "a month to sow and reap: your efforts are recognized.",
                   "a good month to collect what you're owed, negotiate fees or launch an idea.", "the stars favor your finances: aim high, but with clear numbers."],
               4: ["a good month to organize your finances and move ahead on savings goals.", "work flows with good results; stay focused.",
                   "a favorable period to train and improve your position at work.", "paperwork and procedures move forward without major obstacles.",
                   "a productive month: your consistency turns into concrete results.", "a favorable period to sort out debts and plan the coming months."],
               3: ["a stable month financially; stick to your budget and avoid impulsive luxuries.", "a work routine without surprises; consistency will be rewarded.",
                   "a good time to review debts and renegotiate terms.", "plan calmly: this is not a month for risky bets.",
                   "a month of financial routine: order and budgeting will be your best investment.", "no big moves; a good time to adjust fixed expenses."],
               2: ["some unexpected expenses; keep an emergency fund.", "possible delays in payments or projects; patience and order.",
                   "read contracts carefully and avoid long-term commitments.", "a month of adjustment: cut the superfluous and prioritize the essential.",
                   "a month of tight finances: put off whatever is not urgent.", "paperwork can get tangled; be patient and keep everything in writing."],
               1: ["a month to be very careful with money: no risks.", "tension at work or with money; put everything in writing and seek advice.",
                   "put off big purchases and investments until next month.", "a demanding period: protect your cash and avoid going into debt.",
                   "a month to protect what you have: no loans or guarantees.", "your finances call for caution; review every commitment before signing."]},
}
BANCO_ES_EN = {es: en for area in HZ.MES for n in HZ.MES[area] for es, en in zip(HZ.MES[area][n], BANCO[area][n])}
P = "|".join(map(re.escape, PLANETA))
SG = "|".join(map(re.escape, SIGNO))


def _tramo(t):
    """' hasta el 3 y desde el 20' · ' del 3 al 20' · ' a partir del 3' · ' hasta el 3' · '' → inglés, o None."""
    if not t:
        return ""
    for rx, f in ((r" hasta el (\d+) y desde el (\d+)", lambda m: f" until day {m[1]} and from day {m[2]}"),
                  (r" del (\d+) al (\d+)", lambda m: f" from day {m[1]} to day {m[2]}"),
                  (r" a partir del (\d+)", lambda m: f" from day {m[1]} on"), (r" hasta el (\d+)", lambda m: f" until day {m[1]}")):
        m = re.fullmatch(rx, t)
        if m:
            return f(m)
    return None


def causa_en(c):
    """Una causa de _factores_mes (con o sin « este mes») → inglés, o None si no calza con ninguna forma conocida."""
    sufijo = ""
    if c.endswith(" este mes"):
        c, sufijo = c[:-len(" este mes")], " this month"
    m = re.fullmatch(rf"(el Sol|{P}) en tu signo(.*)", c)
    if m and _tramo(m[2]) is not None:
        return f"{PLANETA[m[1].replace('el ', '')]} in your sign{_tramo(m[2])}{sufijo}"
    m = re.fullmatch(rf"({P}) en ({'|'.join(ASPECTO)}) desde ({SG})(.*)", c)
    if m and _tramo(m[4]) is not None:
        return f"{PLANETA[m[1]]} {ASPECTO[m[2]]} from {SIGNO[m[3]]}{_tramo(m[4])}{sufijo}"
    m = re.fullmatch(rf"(el Sol|{P}) en tu casa (\d+) \(([^)]+)\)(.*)", c)
    if m and m[3] in CASA_CORTA and _tramo(m[4]) is not None:
        return f"{PLANETA[m[1].replace('el ', '')]} in your house {m[2]} ({CASA_CORTA[m[3]]}){_tramo(m[4])}{sufijo}"
    m = re.fullmatch(rf"({P}) retrógrado en tu casa (\d+) (todo el mes|desde el (\d+)|hasta el (\d+)|del (\d+) al (\d+))", c)
    if m:
        cuando = ("all month" if m[3] == "todo el mes" else f"from day {m[4]}" if m[4] else f"until day {m[5]}" if m[5] else f"from day {m[6]} to day {m[7]}")
        return f"{PLANETA[m[1]]} retrograde in your house {m[2]} {cuando}{sufijo}"
    m = re.fullmatch(r"la (Luna nueva|Luna llena) del (\d+) en tu casa (\d+)", c)
    if m:
        return f"the {'New' if m[1] == 'Luna nueva' else 'Full'} Moon on day {m[2]} in your house {m[3]}{sufijo}"
    return None


def area_en(area, texto):
    """«Con <causa>, <frase del banco>» → inglés, o None."""
    if texto.startswith("Con el cielo en calma para tu signo, "):
        resto, causa = texto[len("Con el cielo en calma para tu signo, "):], "a calm sky for your sign"
    else:
        for frase in sorted((f for f in BANCO_ES_EN if texto.endswith(", " + f)), key=len, reverse=True):
            c = texto[len("Con "):-len(", " + frase)] if texto.startswith("Con ") else None
            ce = causa_en(c[0].lower() + c[1:] if c and c[:2] in ("El", "La") else c) if c else None
            if ce:
                return f"With {ce}, {BANCO_ES_EN[frase]}"
        return None
    return f"With {causa}, {BANCO_ES_EN[resto]}" if resto in BANCO_ES_EN else None


def clave_en(t):
    """Una línea de lunaciones e hitos del mes (_claves_mes) → inglés, o None."""
    m = re.fullmatch(r"(.+), tu casa (\d+): (.+)\.", t)
    if not m or m[3] not in CASAS:
        return None
    cab, casa = m[1], f", your house {m[2]}: {CASAS[m[3]]}."
    for rx, f in ((rf"(Luna nueva|Luna llena) del (\d+) en ({SG})", lambda x: f"{'New' if x[1] == 'Luna nueva' else 'Full'} Moon on day {x[2]} in {SIGNO[x[3]]}"),
                  (rf"({P}) retrógrado vuelve a ({SG}) el (\d+)", lambda x: f"{PLANETA[x[1]]} retrograde returns to {SIGNO[x[2]]} on day {x[3]}"),
                  (rf"(El Sol|La Luna|{P}) entra en ({SG}) el (\d+)", lambda x: f"{PLANETA[x[1].replace('El ', '').replace('La ', '')]} enters {SIGNO[x[2]]} on day {x[3]}"),
                  (rf"({P}) comienza su retrogradación el (\d+) en ({SG})", lambda x: f"{PLANETA[x[1]]} turns retrograde on day {x[2]} in {SIGNO[x[3]]}"),
                  (rf"({P}) retoma la marcha directa el (\d+) en ({SG})", lambda x: f"{PLANETA[x[1]]} turns direct on day {x[2]} in {SIGNO[x[3]]}")):
        x = re.fullmatch(rx, cab)
        if x:
            en = f(x) + casa
            return en[0].upper() + en[1:]
    return None


def traducir_unidad(inner):
    """HTML de un párrafo del bloque mensual → (clave plantilla en español, inglés con {n}) o None."""
    k = L.clave(inner)
    t = L.plantilla(k)
    m = re.fullmatch(r"(<0>)(Salud|Amor|Dinero)(</0> <1>.*?</1><3/>)(.+)", k)
    if m:
        en = area_en(m[2], H_unesc(m[4]))
        en = en and f"{m[1]}{AREA[m[2]]}{m[3]}{esc(en)}"
    else:
        m = re.fullmatch(r"<0>Número del mes: (\d+)</0> · (.+)", k)
        if m:
            en = f"<0>Month number: {m[1]}</0> · {NUMEROS[H_unesc(m[2])]}" if H_unesc(m[2]) in NUMEROS else None
        else:
            en = clave_en(H_unesc(k)) if "<" not in k else None
            en = en and esc(en)
    if not en:
        return None
    en_t = L.plantilla(en)
    if re.findall(r"\{\d+\}", t) != re.findall(r"\{\d+\}", en_t) or sorted(re.findall(r"</?\d+/?>", t)) != sorted(re.findall(r"</?\d+/?>", en_t)):
        return None   # los números deben ir en el mismo orden en los dos idiomas (el botón los rellena por posición)
    return t, en_t


def H_unesc(s):
    return s.replace("&lt;", "<").replace("&gt;", ">").replace("&amp;", "&")


def esc(s):
    return s.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


def ultimo_dia(f):
    return (f + dt.timedelta(days=1)).month != f.month


def adelantar(h, hoy, forzar=False):
    """→ (html, cambios, avisos). Solo el último día del mes (o con forzar)."""
    if not (forzar or ultimo_dia(hoy)):
        return h, [], []
    sig = hoy + dt.timedelta(days=1) if ultimo_dia(hoy) else dt.date(hoy.year + hoy.month // 12, hoy.month % 12 + 1, 1)
    mes_es, mes_en, mes_viejo = HZ.MESES[sig.month - 1], MESES_EN[sig.month - 1], HZ.MESES[hoy.month - 1]
    a, b = h.find('<section class="sec" id="horoscopo">'), -1
    b = h.find("</section>", a) if a >= 0 else -1
    if a < 0 or b < 0:
        return h, [], ["la edición no trae la sección del horóscopo"]
    sec = h[a:b]
    boton_nuevo = f'<span class="mn">Horóscopo de {mes_es}</span>'
    if boton_nuevo in sec:
        return h, [], []   # ya adelantado
    nuevo = HZ.html_seccion(HZ.calcular(sig))
    bloques = dict(re.findall(r'<article class="signo" id="signo-(\d+)">.*?<p class="etq h-mes">[^<]*</p><div class="h-mes">(.*?)</div>', nuevo, re.S))
    etq_n = f"Tu {mes_es} · cielo del 1 de {mes_es}"
    en, ini, fin = L.leer_mapa(h)
    if en is None:
        return h, [], ["la edición no trae el diccionario en inglés: no se adelanta el horóscopo"]
    faltan, agregar = [], {}
    for inner in [x for bl in bloques.values() for x in re.findall(r'<p class="(?:area|numero|clave)">(.*?)</p>', bl)]:
        t = L.plantilla(L.clave(inner))
        if L.cyrb53(t) in en or L.cyrb53(L.clave(inner)) in en:
            continue
        r = traducir_unidad(inner)
        if r:
            agregar[L.cyrb53(r[0])] = r[1]
        else:
            faltan.append(L.clave(inner)[:90])
    for es_k, en_v in ((f"Horóscopo de {mes_es}", f"{mes_en} Horoscope"),
                       (L.plantilla(etq_n), L.plantilla(f"Your {mes_en} · sky of {mes_en} 1"))):
        agregar.setdefault(L.cyrb53(es_k), en_v)
    if len(bloques) != 12 or faltan:
        return h, [], [f"no adelanté el horóscopo de {mes_es}: " + (f"se calcularon {len(bloques)} de 12 signos" if len(bloques) != 12 else
                                                                   f"{len(faltan)} frase(s) sin inglés seguro, por ejemplo «{faltan[0]}»")]
    n = [0]

    def poner(m):
        i = m.group(1)
        if i not in bloques:
            return m.group(0)
        n[0] += 1
        return f'{m.group(2)}<p class="etq h-mes">{etq_n}</p><div class="h-mes">{bloques[i]}</div>'
    sec2 = re.sub(r'(?s)(?<=<article class="signo" id="signo-)(\d+)(">.*?)<p class="etq h-mes">[^<]*</p><div class="h-mes">.*?</div>',
                  lambda m: m.group(1) + poner(m), sec)
    sec2 = re.sub(rf'<span class="mn">Horóscopo de {re.escape(mes_viejo)}</span>', boton_nuevo, sec2)
    if n[0] != 12 or boton_nuevo not in sec2:
        return h, [], [f"no adelanté el horóscopo de {mes_es}: la sección no tiene la forma esperada ({n[0]} de 12 signos)"]
    h = h[:a] + sec2 + h[b:]
    en.update(agregar)
    _, i2, f2 = L.leer_mapa(h)
    h = h[:i2] + json.dumps(en, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/") + h[f2:]
    return h, [f"horóscopo de {mes_es} adelantado al último día de {mes_viejo}: 12 signos y {len(agregar)} frase(s) nuevas con su inglés"], []


def main(argv):
    if not argv or argv[0].startswith("-"):
        print(__doc__)
        return 3
    op = lambda k: argv[argv.index(k) + 1] if k in argv else None
    try:
        from zoneinfo import ZoneInfo
        hoy = dt.date.fromisoformat(op("--hoy")) if op("--hoy") else dt.datetime.now(ZoneInfo("America/Santiago")).date()
    except ValueError:
        print("fecha inválida (AAAA-MM-DD)")
        return 3
    h = open(argv[0], encoding="utf-8").read()
    nuevo, cambios, avisos = adelantar(h, hoy, "--forzar" in argv)
    for c in cambios:
        print("CAMBIO", c)
    for x in avisos:
        print("AVISO ", x)
    if not cambios and not avisos:
        print("HORÓSCOPO: nada que adelantar hoy" if not ultimo_dia(hoy) else "HORÓSCOPO: ya está el del mes siguiente")
    if cambios and "--seco" not in argv:
        open(argv[0], "w", encoding="utf-8").write(nuevo)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
