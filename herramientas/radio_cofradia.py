#!/usr/bin/env python3
"""Radio Cofradía, motor v3 (11-12-2026): guiones de conversación (Paloma y Lorenzo) → un MP3 por programa,
con las voces neuronales gratuitas de Microsoft (edge-tts). Reemplaza el paso manual de NotebookLM.

Germán (11-12): «acorta el espacio entre una voz y otra, y en ocasiones que una de estas interrumpa sutilmente, para que se vea
como un diálogo natural». Por eso el audio no se pega turno tras turno: se mezcla en una línea de tiempo.
  · Se recorta el silencio que trae cada frase; entre turnos quedan 60 a 200 ms (como en una conversación real).
  · "i" = interrumpe, pero solo al cierre de la frase del otro (pisa la última sílaba, nunca la mitad).
  · "b" = reacción corta («ajá», «uf») en la pausa entre dos frases del otro, más bajita.
  · "j" = juntos: los dos dicen lo mismo a la vez (la despedida).
  · Entonación según la frase (preguntas, exclamaciones, cierre) y cortina alegre propia al inicio y al final.

Uso: python3 herramientas/radio_cofradia.py datos/radio/guiones-AAAA-MM-DD.json --salida /tmp/radio [--solo eco,pulso]
Turno: {"q": "P"|"L", "e": "etiqueta", "t": "texto", "o": ""|"i"|"b"}  (también acepta el formato viejo ["P", "texto"])
Sale: <salida>/<id>.mp3 y <salida>/indice.json (duración y segundo en que empieza cada turno).
"""
import argparse, asyncio, json, os, random, re, subprocess, sys, tempfile

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from audio_dia import hablar  # cifras en palabras, siglas, sin símbolos

SR = 24000
# Regla 224 (11-12-2026): el podcast va en español y en inglés. Germán: «si se selecciona un idioma distinto al español, queda
# disponible los podcasts en inglés». En inglés hablan las voces multilingües de Microsoft, las más conversacionales y gratuitas.
VOCES_POR = {"es": {"P": "es-US-PalomaNeural", "L": "es-CL-LorenzoNeural"},
             "en": {"P": "en-US-AvaMultilingualNeural", "L": "en-US-AndrewMultilingualNeural"}}
RITMO_POR = {"es": {"P": 9, "L": 7}, "en": {"P": 9, "L": 8}}
if os.environ.get("RADIO_ACENTO", "1") != "0":   # regla 309: menos prisa, sílabas completas
    RITMO_POR = {"es": {"P": 6, "L": 5}, "en": {"P": 6, "L": 6}}
if os.environ.get("RADIO_PROSODIA", "1") != "0":   # regla 395: un punto menos de prisa, para que el tono alcance a moverse
    RITMO_POR = {k: {q: v - 1 for q, v in d.items()} for k, d in RITMO_POR.items()}
# 12-12-2026 (regla 252, Germán: «De todas las voces femeninas la que más me gustó es la voz de Emma... en algunos Podcast la Host sea
# Paloma y en otros sea Emma (para que se vea más variado)»). La conductora cambia según el programa; Lorenzo acompaña en todos.
# Emma es la voz C de la demo (en-US-EmmaMultilingualNeural), multilingüe: habla español e inglés con la misma voz.
EMMA = {"es": "en-US-EmmaMultilingualNeural", "en": "en-US-EmmaMultilingualNeural"}
# 13-12-2026 (regla 279, Germán, 13:05): de la demo le sonaron mejor «Natural 6 Paloma» y «Natural 7 Catalina»; Catalina (es-CL, la voz
# chilena del sitio) entra como tercera conductora en español. En inglés, sus programas los conduce la voz inglesa de Paloma (Ava).
CONDUCTORA = {"pulso": "Paloma", "eco": "Emma", "politica": "Catalina", "emprende": "Emma", "tecno": "Emma",
              "mundo": "Paloma", "ciencia": "Catalina", "deportes": "Catalina", "naval": "Paloma",
              "panoramas": "Emma",   # 13-12-2026 (regla 270): Panoramas, lúdico y liviano, con Emma
              # 14-12-2026 (regla 335): seis programas nuevos que pidió Germán para «Escuchar en vivo»
              "vidaplena": "Catalina", "bolsillo": "Paloma", "historias": "Emma", "ciudad": "Paloma", "mineria": "Catalina",
              "marchile": "Paloma",
              "comunidad": "Catalina"}   # 21-12-2026 (regla 471): Vida en Comunidad, 16:30, con Catalina
CATALINA = "es-CL-CatalinaNeural"
# Regla 405 (18-12-2026, Germán 08:25: «Las voces de Catalina (B) y Emma (D) quedaron perfectas, para que las implementen»): tono
# un poco más alto (voz sonriente, como Google Sulafat, que habla unos 2 semitonos más arriba). Emma D: +3 Hz; Catalina B: +6 Hz.
# Su ritmo en el Podcast ya es ágil (RITMO de la conductora, +7 a +9 %). Paloma queda igual hasta que Germán apruebe su demo nueva.
TONO_VOZ = {"en-US-EmmaMultilingualNeural": 3, "es-CL-CatalinaNeural": 6}
# Regla 408 (18-12-2026, Germán 10:26: Emma a veces «se escucha con un tono medio portugués»). Medido con Whisper en 30 frases cortas
# de sus programas: «Dos miradas.» salía 90 % portugués; con una frase ancla en español antes (que después se corta) bajó a 10 %, y el
# promedio de portugués de 3,6 % a 0,7 %, sin cambiar la voz ni dejar restos del ancla (mismo tiempo de habla: 46,1 s contra 46,5 s).
ANCLA_EMMA = os.environ.get("RADIO_ANCLA_EMMA", "1") != "0"
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import edge_idioma as _EI  # noqa: E402


# Regla 474 (21-12-2026 07:44, Germán: «no publiques en el Podcast que se inicia a las 7.00 am... un incumplimiento nuestro falta a la
# confianza y la credibilidad por parte de nuestra audiencia»; eligió «Pulso 08:00, Economía 08:30»). El guion del Pulso llega entre 07:24 y
# 07:43 y se graba en 10 minutos: a las 07:00 nunca estuvo listo. La hora publicada la fija el motor, diga lo que diga el guion.
HORA_FIJA = {"pulso": "08:00", "eco": "08:30", "vidaplena": "15:30"}
# Regla 645 (27-12-2026, Germán 22:17: «El Podcast de "¡Sé-tantos!" debe publicarse para un horario pm, porque el adulto Mayor no se
# levanta tan temprano (puede ser entre las 15.30 y 17.30 hrs.)»; luego eligió renombrar «Vida Plena 60+ e Inclusión»). El programa
# «vidaplena» (mismo id, cortina y conductora) pasa a llamarse «¡Sé-tantos! Felices y Plenos» y sale a las 15:30. El motor fija el título.
TITULO_FIJO = {"vidaplena": {"es": "¡Sé-tantos! Felices y Plenos", "en": "Counting Age! Happy & Full"}}
# El guionista puede seguir diciendo el nombre antiguo: el motor lo cambia en lo que se dice (mismo programa, nombre nuevo).
RENOMBRE = {"vidaplena": {"es": (r"Vida Plena,?\s*60\s*(?:\+|más|mas)?\s*(?:e|y)\s*Inclusión", "¡Sé-tantos! Felices y Plenos"),
                          "en": (r"Living Well,?\s*60\s*(?:\+|Plus)?\s*and Inclusion", "Counting Age! Happy & Full")}}


def renombrar(p, idioma):
    """Regla 645: cambia el nombre antiguo del programa por el nuevo en cada turno del guion."""
    import re
    r = RENOMBRE.get(p.get("id"), {}).get(idioma)
    if not r:
        return p
    rx = re.compile(r[0], re.I)
    for x in p.get("g", []):
        if isinstance(x, dict):
            x["t"] = rx.sub(r[1], x.get("t", ""))
        elif isinstance(x, list) and x:
            k = len(x) - 1 if len(x) == 2 else 2
            x[k] = rx.sub(r[1], x[k])
    return p


def conductora(prog_id):
    return CONDUCTORA.get(str(prog_id or ""), "Paloma")


def con_conductora(g, nombre):
    """Los guiones nombran a «Paloma»; si conduce Emma, se cambia el nombre en todo el guion (también cuando Lorenzo la nombra)."""
    if nombre == "Paloma":
        return g
    cambia = lambda t: re.sub(r"\bPaloma\b", nombre, str(t))
    return [dict(x, t=cambia(x["t"])) if isinstance(x, dict) else [*x[:-1], cambia(x[-1])] for x in g]   # regla 228: el inglés un poco más ágil para acercarse a 15 minutos
IDIOMA = "es"
VOCES, RITMO = VOCES_POR["es"], RITMO_POR["es"]


conductora_actual = "Paloma"


def fijar_idioma(idioma):
    global IDIOMA, VOCES, RITMO
    IDIOMA, VOCES, RITMO = idioma, VOCES_POR[idioma], RITMO_POR[idioma]
    # 12-12-2026 (regla 247, Germán: «quiero que la voz de Paloma suene más natural, más suelta... más humana»): solo para la demo de
    # voces (.github/workflows/radio-demo-voz.yml) se puede probar otra voz para Paloma sin tocar la radio. Sin la variable, nada cambia.
    vp = os.environ.get(f"RADIO_VOZ_P_{idioma.upper()}")
    if vp:
        VOCES = dict(VOCES, P=vp)
    elif conductora_actual == "Emma":   # regla 252
        VOCES = dict(VOCES, P=EMMA[idioma])
    elif conductora_actual == "Catalina" and idioma == "es":   # regla 279
        VOCES = dict(VOCES, P=CATALINA)
    vl = os.environ.get(f"RADIO_VOZ_L_{idioma.upper()}")   # regla 279: solo para la demo de voces de Lorenzo
    if vl:
        VOCES = dict(VOCES, L=vl)
GANANCIA_REACCION = 0.5              # las reacciones van más bajitas
# ---------- Regla 279 (13-12-2026). Germán, 12:16: «que al finalizar una palabra el corte no sea tan brusco o marcado (salvo una
# exclamación)», voces «más fluidas, mejor entonadas», «cálidas», «100% humanas». Dos interruptores:
#  RADIO_COLA (encendido por defecto): cada frase conserva la caída natural de su última sílaba (antes se cortaba a 30 ms del último
#   sonido fuerte, y la «s» o la vocal final quedaban mochas) y entra y sale con un fundido muy corto, sin chasquidos.
#  RADIO_POST (encendido desde el 13-12-2026, Germán aprobó la demo «natural-3 estudio»): sonido de estudio. Respiraciones suaves antes de hablar (Székely y otros,
#   ICASSP 2020; Elmers y otros 2021: la respiración sube la naturalidad y el recuerdo), réplicas «Ajá» bajitas y de tono plano como
#   las describe Ward (UTEP), silencios entre turnos con la forma de una charla real (Stivers y otros, PNAS 2009: casi siempre cortos,
#   a veces un respiro para pensar), el que suelta el turno baja la voz cuando lo pisan, voz sonriente en las bromas (tono y formantes
#   un poco más altos), una sala pequeña común a los dos, ruido de ambiente casi inaudible en vez de silencio digital, y cada locutor
#   un poco a su lado en estéreo, como dos personas en una mesa.
COLA = os.environ.get("RADIO_COLA", "1") != "0"
POST = os.environ.get("RADIO_POST", "1") != "0"   # 13-12-2026 13:05: Germán aprobó la demo (natural-3 estudio)
# ---------- Regla 303 (13-12-2026, 22:01). Germán: «suavizar la voz de las mujeres del Podcast (pero suavizar no significa que
# hablen más bajo, sino que tengan una entonación más dulce, fraterna, cariñosa, con una entonación más humana)». RADIO_DULCE
# (encendido por defecto) cambia solo a la conductora (Paloma, Emma o Catalina), nunca a Lorenzo:
#  1. Ritmo 2 puntos más calmo: la prisa suena a locución comercial; la calidez se oye en una voz que no corre.
#  2. Exclamaciones y preguntas con menos golpe (menos alza de tono y de fuerza) en el saludo: alegría sin gritar.
#  3. Sonrisa leve y constante (+1 % de tono y formantes, Tartter 1980): la voz cariñosa se dice sonriendo.
#  4. Timbre: más cuerpo en 230 Hz, menos filo en 3,1 kHz (donde la voz sintética suena metálica y nasal), sibilantes más
#     suaves en 7 kHz y un poco de aire arriba; compresión lenta que redondea los picos de las exclamaciones.
#  5. Mismo volumen: cada frase vuelve a su energía original (RMS) después del filtro. Más dulce, no más bajo.
DULCE = os.environ.get("RADIO_DULCE", "1") != "0"
FILTRO_DULCE = ("equalizer=f=230:t=q:w=1.0:g=1.5,equalizer=f=3100:t=q:w=1.4:g=-2.5,equalizer=f=7000:t=q:w=1.0:g=-1.5,"
                "highshelf=f=11000:g=1,acompressor=threshold=-24dB:ratio=1.8:attack=25:release=250")
# ---------- Regla 304 (13-12-2026, 22:13). Germán: tras la 303, junto a las voces dulces, Lorenzo suena «más tosco al hablar y más
# robotizado»; pidió mejorar su voz, entonación, acentuación, exclamación, pausas y puntuación. RADIO_LORENZO (encendido) solo
# toca a Lorenzo:
#  1. Turnos enteros siempre: el saludo y las exclamaciones ya no se graban frase por frase (cada frase suelta arranca y cierra
#     como si fuera la única, y eso es lo que suena a robot). Dicho de corrido, la voz enlaza las frases con su propia melodía.
#  2. Énfasis más fino: un punto más de ritmo en las exclamaciones, sin subir tono ni fuerza a saltos.
#  3. Ritmo 1 punto más calmo y pausas entre frases un poco más parejas: se oye pensado, no apurado.
#  4. Timbre: algo más de pecho (140 Hz), menos «caja» (420 Hz), menos filo metálico (2,8 kHz) y «s» más suaves, compresión
#     lenta, y una sonrisa mínima (+0,6 %). Cada frase vuelve a su misma energía: igual de presente, menos áspero.
LORENZO_FLUIDO = os.environ.get("RADIO_LORENZO", "1") != "0"
FILTRO_LORENZO = ("equalizer=f=140:t=q:w=1.0:g=1.0,equalizer=f=420:t=q:w=1.2:g=-1.2,equalizer=f=2800:t=q:w=1.3:g=-2.0,"
                  "equalizer=f=6500:t=q:w=1.0:g=-1.0,acompressor=threshold=-24dB:ratio=1.6:attack=30:release=300")
# ---------- Regla 307 (13-12-2026, 22:31). Germán, sobre Lorenzo con Paloma y Catalina: «Claro, Paloma» sale con una pausa larga en
# medio y debe sonar de corrido («bueno, Paloma»); «al retomar luego de una pausa, partes lento, gradual, no partes hablando a 100
# km por hora... tomando la velocidad poco a poco»; y que cada frase «tenga que notarse más continuada». RADIO_FLUIDEZ (encendido):
#  1. Cortes en su lugar: el turno se graba entero y se corta en frases por los silencios. Antes se tomaban los silencios más
#     LARGOS, y a veces uno era la coma de «Claro, Paloma»: ahí se metía la pausa entre frases, y además se cortaba mal el resto.
#     Ahora cada corte se busca donde el texto dice que termina la frase (por la proporción de letras) y se prefiere el silencio
#     largo solo entre los cercanos a ese punto.
#  2. Vocativo pegado: «Claro, Paloma.» o «Mucho, Paloma.» al inicio de la frase se dice de un tirón, sin la coma (el texto escrito
#     no cambia).
#  3. Arranque gradual (solo Lorenzo): tras cada silencio, la primera parte de la frase va un poco más lenta y acelera hasta su
#     ritmo (0,18 s al 90 % y 0,18 s al 96 %, con fundidos cortos), como alguien que retoma la idea.
FLUIDEZ = os.environ.get("RADIO_FLUIDEZ", "1") != "0"
# ---------- Regla 309 (13-12-2026, 22:45). Germán: «suaviza más la pronunciación al terminar cada palabra (para que no suene como un
# corte brusco... como un robot), y mejora la acentuación y entonación de cada palabra». RADIO_ACENTO (encendido):
#  1. Menos velocidad: las voces neuronales de Microsoft, cuando se aceleran, acortan las vocales y la última sílaba de cada palabra,
#     y aplanan el acento. Base de la conductora de +9 % a +6 % y de Lorenzo de +7 % a +5 %; los empujones de las frases cortas
#     (+6 → +3), del saludo (tope +8 → +5) y de las réplicas (+10 → +7) también bajan. Cada palabra alcanza a decir su sílaba
#     tónica y a apagarse sola.
#  2. Final de palabra natural: la sala común sube de 8,5 % a 11 % (una cola de reverberación muy corta, como un estudio real,
#     que deja que cada palabra se apague en vez de cortarse en seco) y la compresión final es más lenta y suave (ataque 25 ms,
#     liberación 320 ms, razón 1,9), para que no levante ni corte las colas de las palabras.
ACENTO = os.environ.get("RADIO_ACENTO", "1") != "0"
# ---------- Regla 310 (13-12-2026, 22:46). Germán: «recuerda algunas interrupciones ocasionales, cuando la otra voz concluye una frase».
# Los guiones de hoy no traían ninguna («o»: «i») y la regla 278 solo las ponía si el turno empezaba con «¡Claro!» o parecido.
# RADIO_INTERRUPCIONES (encendido): si quedan menos de 3, se marcan entre 3 y 5 turnos que siguen a una afirmación del otro (nunca
# a una pregunta, al saludo, a la despedida ni pegadas entre sí). El que entra pisa solo la última sílaba y el otro baja la voz.
INTERRUPCIONES = os.environ.get("RADIO_INTERRUPCIONES", "1") != "0"
# ---------- Regla 311 (13-12-2026, 23:00). Germán: «Quedó muchísimo mejor... falta suavizar la voz de Lorenzo cuando termina de
# pronunciar una palabra suelta o aislada, y cuando termina de expresar una frase». RADIO_CIERRE (encendido), solo Lorenzo: al final
# de cada frase y de cada palabra suelta («Claro.», «Ajá.») la voz se apaga como en una persona. En los últimos 0,22 s pierde brillo
# de a poco (se mezcla con una versión sin agudos), baja hasta un 35 % de nivel con curva suave y termina con un fundido de 0,12 s en
# vez de 0,07 s. Así la última sílaba no se corta en seco: se deja caer.
CIERRE = os.environ.get("RADIO_CIERRE", "1") != "0"
# ---------- Regla 312 (13-12-2026, 23:11). Germán: «Aplica todas las mejoras implementadas en cada una de las voces». RADIO_TODAS
# (encendido): lo que se hizo para Lorenzo pasa también a Paloma, Emma y Catalina: el saludo y las exclamaciones dichos de corrido
# (304), pausas parejas entre frases (304), arranque gradual tras cada pausa (307) y final suave de cada frase y de cada palabra
# suelta (311). Lo de ellas ya era común (velocidad, acento, sala, fluidez de cortes, interrupciones) o quedó en Lorenzo a su medida
# (timbre y sonrisa de la 304, como la dulzura de la 303 en ellas). La velocidad de cada una no se toca: siguen más calmadas.
TODAS = os.environ.get("RADIO_TODAS", "1") != "0"
# ---------- Regla 344 (14-12-2026, 19:01). Germán: «en los "Podcast" Lorenzo interrumpe demasiadas veces a sus Host, sin esperar a que
# terminen de hablar..... Recuerda que las interrupciones son ocasionales y solo cuando la otra voz está terminando la frase que está
# diciendo, para que suene natural, pero a la vez, que se entienda lo que dice cada uno». Medido en los 16 guiones del 14-12: entre 5 y
# 14 interrupciones por programa (minería 14, 11 de Lorenzo) más 11 a 22 «ajá» que pisaban la frase siguiente del otro. Se sumaban tres
# fuentes: el guionista (le pedíamos 3 a 8), la regla 278 (45 % de los turnos que empiezan con «¡Claro!») y la 310 (rellenar hasta 3-5).
# RADIO_TURNOS_LIMPIOS (encendido):
#  1. Tope por programa: 1 interrupción cada 40 turnos, entre 2 y 4, separadas al menos 15 turnos, y Lorenzo hace a lo más la mitad.
#     Las que sobran (del guion o de las reglas) pasan a turno normal, con su pausa natural.
#  2. Solo tras una afirmación completa del otro (termina en punto, tiene 2 frases o más y la última de 6 palabras o más). Nunca tras
#     una pregunta, una exclamación corta, el saludo ni la despedida.
#  3. Se pisa solo la cola que se apaga (0,04 a 0,09 s además de los 0,11 de cola), nunca una palabra entera.
#  4. Los «ajá» caben en la pausa entre dos frases: el que habla espera a que termine y nadie habla encima del otro.
#     A lo más 1 cada 12 turnos (tope 10) y nunca dos del mismo oyente seguidos dentro del mismo turno.
LIMPIOS = os.environ.get("RADIO_TURNOS_LIMPIOS", "1") != "0"
# ---------- Regla 395 (17-12-2026, 17:46). Germán: «la forma de hablar de una persona humana... tiene ciertas pausas, pero son pausas
# suaves, no son bruscas... ir jugando con la entonación... cuándo recalcar una palabra... hacer énfasis en las exclamaciones. En forma
# ocasional, algunas pausas, pensando que las personas también tienen que respirar... no es el tipo de voz... es cómo mejorar y
# perfeccionar la fluidez». No quiere otras voces. Causa medida: el turno se graba entero (la voz entona bien), pero después se corta
# en frases y entre ellas se ponían pausas inventadas de 0,05 a 0,13 s, todas casi iguales: la voz hablaba sin respirar, de corrido y
# a la misma velocidad, y eso es lo que suena a máquina. RADIO_PROSODIA (encendido desde el 17-12-2026, Germán aprobó la demo):
#  1. Pausas de persona: cada pausa entre frases parte de la que hizo la propia voz al grabar el turno entero y se ajusta a su signo
#     (punto, pregunta, exclamación, dos puntos, puntos suspensivos), con algo de variación. Ya no son todas iguales ni mínimas.
#  2. Respirar: cada 2 a 4 frases, o antes de una frase larga, una pausa un poco más larga con una respiración suave y bajita.
#  3. Énfasis: las exclamaciones salen un poco más presentes (+1,4 dB) y la frase que sigue a una exclamación parte apenas más
#     suave, para que se note el contraste. Las preguntas dejan un respiro un poco mayor para «escuchar la respuesta».
#  4. Un punto menos de prisa en las dos voces: con menos apuro la voz alcanza a subir y bajar el tono en las palabras importantes.
PROSODIA = os.environ.get("RADIO_PROSODIA", "1") != "0"   # Germán aprobó la demo el 17-12-2026 18:14
_HUECOS = []   # silencios naturales (s) que dejó la voz entre las frases del último turno cortado por partir()
_RANGO_PAUSA = {".": (0.30, 0.50), "?": (0.38, 0.58), "!": (0.28, 0.44), ":": (0.24, 0.36), ";": (0.24, 0.36), "…": (0.46, 0.70)}


def pausa_humana(f_prev, natural, rnd):
    """Regla 395: la pausa que sigue a una frase, según cómo termina y según la que hizo la propia voz."""
    f = f_prev.rstrip().rstrip("»\"')")
    fin = "…" if f.endswith("...") or f.endswith("…") else (f[-1:] if f[-1:] in _RANGO_PAUSA else ".")
    lo, hi = _RANGO_PAUSA[fin]
    base = min(hi, max(lo, (natural or (lo + hi) / 2) * 0.85))
    return base * rnd.uniform(0.9, 1.1)


def respira_aqui(i, fs, desde_ultimo, rnd):
    """Regla 395: ¿respira antes de la frase i+1? Cada 2 a 4 frases o antes de una frase larga, nunca dos veces seguidas."""
    if desde_ultimo < 2:
        return False
    sig = fs[i + 1] if i + 1 < len(fs) else ""
    return len(sig) > 70 or desde_ultimo >= 4 or rnd.random() < 0.35


def _mejora(quien):
    """Regla 312: las mejoras de voz que eran solo de Lorenzo valen para todas las voces."""
    return quien == "L" or TODAS
COLA_S, CABEZA_S = 0.15, 0.05          # segundos de caída que se conservan al final y de aire al inicio de cada frase


# Reglas 220 y 223: cómo se dicen las siglas y los nombres. El diccionario vive en datos/radio/pronuncia.json para que crezca
# sin tocar el código; las siglas que no estén ahí se deletrean letra por letra (en español), con comas cortas para que no se
# junten (Germán oyó «SJM» en vez de «ese, cú, eme»).
LETRA = {"A": "a", "B": "be", "C": "ce", "D": "de", "E": "e", "F": "efe", "G": "ge", "H": "hache", "I": "i", "J": "jota", "K": "ka",
         "L": "ele", "M": "eme", "N": "ene", "O": "o", "P": "pe", "Q": "cú", "R": "erre", "S": "ese", "T": "te", "U": "u", "V": "ve",
         "W": "doble ve", "X": "equis", "Y": "i griega", "Z": "zeta"}
_PR = {}
# Regla 631 (27-12-2026): «HOY» en mayúsculas se deletreaba «hache o i griega». Estas palabras nunca son siglas (igual que voz.js).
NUNCA_SIGLA = {"HOY", "HAY", "QUE", "FUE", "VEZ", "SIN", "CON", "POR", "DEL", "LOS", "LAS", "UNA", "SUS", "YA"}


def _resp_voz():
    """12-12-2026 (regla 255, Germán: «Lorenzo y Emma deben pronunciar mejor los nombres de empresas, marcas y personas en inglés, para
    que al oírlas se entienda a qué o a quién se refieren»). La voz «Escuchar la edición» ya trae un diccionario revisado de cómo se dicen
    en Chile cerca de 400 marcas, empresas, lugares y personas en inglés (sitio/modulos/voz.js, RESP). La radio lo usa también, solo
    para nombres completos de esa lista (no nombres de pila sueltos como «Venus» o «Joan», que en español significan otra cosa)."""
    try:
        v = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "sitio", "modulos", "voz.js"), encoding="utf-8").read()
        lx = json.loads(re.search(r"var LX = (\{.*?\});", v).group(1)).get("en", "")
        resp = json.loads(re.search(r"var RESP = (\{.*?\});", v).group(1))
    except (OSError, AttributeError, ValueError):
        return {}
    claves = {x.lstrip("^").split("=")[0] for x in lx.split("|")}
    return {k: w for k, w in resp.items() if k in claves}


def _dicc():
    if not _PR:
        ruta = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "datos", "radio", "pronuncia.json")
        try:
            _PR.update(json.load(open(ruta, encoding="utf-8")))
        except OSError:
            _PR.update({"es": {}, "en": {}, "palabra_es": []})
        try:   # regla 267: vocabulario común de nombres de personas, marcas y empresas (lo de pronuncia.json manda)
            sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
            import pronunciacion as _PRN
            nom = _PRN.vocabulario()
        except ImportError:
            nom = {}
        try:   # regla 414: el diccionario común de siglas (el mismo del lector «Escuchar»); lo de pronuncia.json manda
            sig = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "datos", "siglas.json"), encoding="utf-8")).get("es", {})
        except (OSError, ValueError):
            sig = {}
        try:   # regla 459: lo que el oído diario aprendió solo (pesa menos que lo escrito por personas)
            apr = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "datos", "voz-aprendida.json"), encoding="utf-8")).get("es", {})
        except (OSError, ValueError):
            apr = {}
        _PR["es"] = {**sig, **_resp_voz(), **apr, **nom.get("es", {}), **_PR.get("es", {})}   # lo de pronuncia.json (guionistas) manda
        _PR["en"] = {**nom.get("en", {}), **_PR.get("en", {})}
    return _PR


# Regla 478 (21-12-2026 09:56, Germán: «Emma, cuando dice UF... como una exclamación... dice UF, como que se lo estuviera diciendo en
# inglés y deletreando... solamente cuando hay una U y una F a continuación, y a continuación viene un número, eso está representando un
# valor en la unidad de fomento»). «UF» es la Unidad de Fomento solo pegada a una cifra o como sustantivo («la UF», «en UF», «de UF»);
# «Uf», «¡UF!», «Uff», «Ufff» son la exclamación y se dicen «uf». Lo mismo con otras interjecciones que la voz inglesa de Emma deletrea.
# La escritura de cada una para cada voz la elige el oído diario (datos/voz-aprendida.json → "interjecciones"); estas son las de partida.
INTERJ = {"uf": "uf", "uy": "uy", "ay": "ay", "eh": "eh", "oh": "oh", "ah": "ah", "bah": "bah", "guau": "guau", "mmm": "mmm"}
_UF_SIGLA = re.compile(r"(?:\d[\d.,]*\s*(?:mil\s+|millones\s+de\s+)?UF\b|\bUF\s*\$?\s*\d|\b(?:la|las|una|en|de|del|por|cada|mil|millones|su|una)\s+UF\b)", re.I)


def _interj_apr():
    try:
        return json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "datos", "voz-aprendida.json"), encoding="utf-8")).get("interjecciones", {})
    except (OSError, ValueError):
        return {}


def interjecciones(t, voz="es"):
    """Exclamaciones escritas a la chilena («¡Uf!», «Uff», «¡UF!», «Uyyy», «Mmm») → como se dicen. «voz» = 'emma' o 'es'."""
    apr = _interj_apr()
    def esc(base):
        x = apr.get(base) or {}
        return x.get(voz) or x.get("es") or INTERJ[base]
    sigla = [m.span() for m in _UF_SIGLA.finditer(t)]
    def uf(m):
        # «UF» exacto es la Unidad de Fomento (lo resuelve el diccionario de siglas, «uéfe»), salvo que abra una exclamación
        # («¡UF!», «¡UF, qué caro!») sin una cifra pegada. «Uf», «uf» o letras repetidas («UFF», «Ufff») son siempre la exclamación.
        if m.group(0) == "UF" and (any(a <= m.start() < b for a, b in sigla) or not re.search(r"¡\s*$", t[:m.start()])):
            return m.group(0)
        return esc("uf")
    t = re.sub(r"(?<![\w&])[Uu]+[Ff]+(?![\w&])", uf, t)
    for base, rx in (("uy", r"[Uu]+[Yy]+"), ("ay", r"[Aa][Yy]+"), ("mmm", r"[Mm]{2,}"), ("guau", r"[Gg]uau+")):
        t = re.sub(r"(?<![\w&])" + rx + r"(?![\w&])", lambda m: esc(base) if m.group(0) not in ("AY",) else m.group(0), t)
    return t


_ANG = {}


def anglicismos(t):
    """Regla 479: términos de negocios en inglés escritos como suenan en inglés, sin distinguir mayúsculas. Lo aprendido por el oído
    (voz-aprendida.json → "anglicismos") pesa más que la lista de partida (datos/radio/anglicismos.json)."""
    if "t" not in _ANG:
        base = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "datos")
        try:
            tabla = json.load(open(os.path.join(base, "radio", "anglicismos.json"), encoding="utf-8")).get("es", {})
        except (OSError, ValueError):
            tabla = {}
        try:
            tabla = {**tabla, **json.load(open(os.path.join(base, "voz-aprendida.json"), encoding="utf-8")).get("anglicismos", {})}
        except (OSError, ValueError):
            pass
        claves = sorted(tabla, key=len, reverse=True)
        _ANG["t"] = (tabla, re.compile(r"(?<![\w&-])(" + "|".join(re.escape(k) for k in claves) + r")(?![\w&-])", re.I) if claves else None)
    tabla, rx = _ANG["t"]
    if not rx:
        return t
    low = {k.lower(): v for k, v in tabla.items()}
    def cambia(m):
        k = m.group(1)
        if k.isupper() and len(k) <= 4 and k not in tabla:   # una sigla en mayúsculas solo se cambia si está escrita así en la lista
            return k
        if k.lower() in ("ceo", "cfo", "cto") and not k.isupper():
            return k
        return tabla.get(k) or low[k.lower()]
    return rx.sub(cambia, t)


def pronunciar(t, idioma="es", nombres=True):
    """nombres=False (Emma en español, regla 255): Emma es una voz nativa en inglés y dice bien los nombres en inglés tal cual; si se
    los escribe «como suenan en español» los deforma. A ella solo se le aplican las siglas."""
    import re
    t = t.replace("Sé-tantos", "Sé tántos")   # reglas 645 y 664: sin pausa en el guion, natural (demo Z1)
    if idioma == "es":
        t = interjecciones(t, "es" if nombres else "emma")   # regla 478: antes de las siglas, para que «¡UF!» no se lea «u efe»
        if nombres:
            t = anglicismos(t)   # regla 479: «venture capital» se dice en inglés también en español (Emma, nativa, lo dice tal cual)
    d = _dicc()
    tabla = d.get(idioma, {})
    if not nombres:
        tabla = {k: v for k, v in tabla.items() if re.fullmatch(r"[A-ZÑ0-9&.\-]{2,8}", k)}
    for k in sorted(tabla, key=len, reverse=True):
        t = re.sub(r"(?<![\w&])" + re.escape(k) + r"(?![\w&])", tabla[k], t)
    if idioma == "es" and nombres:   # regla 429: Sh y Sch iniciales suenan «Ch» (Schalper → Chalper)
        t = re.sub(r"(?<![\w&])(?:Sch|Sh)(?!oa\b)(?=[a-záéíóúüäö])", "Ch", t)
    if idioma == "es":
        palabra = set(d.get("palabra_es", []))
        t = re.sub(r"\b([A-ZÑ]{2,5})\b(?!\$)", lambda m: m.group(1).lower() if m.group(1) in NUNCA_SIGLA else m.group(1) if m.group(1) in palabra or re.fullmatch(r"[IVX]+", m.group(1)) else " ".join(LETRA.get(c, c) for c in m.group(1)), t)   # regla 414: «Felipe II», «siglo XIX» no se deletrean   # regla 229: seguidas, sin pausas
    else:   # regla 229 en inglés: letras sueltas separadas («S Q M», «A, F, P») → con guion, la voz las deletrea seguidas
        t = re.sub(r"\b[A-Z](?:(?:, | )[A-Z]\b){1,}", lambda m: "-".join(re.findall(r"[A-Z]", m.group(0))), t)
    return t


def revisar_pronunciacion(texto, idioma="es"):
    """Lista lo que conviene revisar antes de grabar: siglas sin entrada (se deletrearán) y nombres con letras o grupos que
    Microsoft suele leer mal en español (w, k, sh, ck, th, ee, oo, y final, apóstrofo)."""
    import re
    d = _dicc()
    tabla, palabra = d.get(idioma, {}), set(d.get("palabra_es", []))
    dudas = set()
    for m in re.finditer(r"\b[A-ZÑ]{2,5}\b", texto):
        if m.group(0) not in tabla and m.group(0) not in palabra:
            dudas.add(m.group(0))
    if idioma == "es":
        for m in re.finditer(r"\b[A-ZÁÉÍÓÚ][\w'’]+(?:\s[A-Z][\w'’]+)*", texto):
            w = m.group(0)
            if w in tabla or any(w in k or k in w for k in tabla):
                continue
            if re.search(r"w|k|sh|ck|th|ee|oo|ou|ea|gh|ai|ay|oa|ie|['’]|y$|[^aeiouns]$", w.lower()):   # regla 255: más señales de inglés
                dudas.add(w)
    return sorted(dudas)


def turno(x):
    if isinstance(x, dict):
        return x["q"], x["t"], x.get("o", "")
    return x[0], x[-1] if len(x) == 2 else x[2], (x[3] if len(x) > 3 else "")


RESPALDO = {"en-US-AvaMultilingualNeural": "en-US-AvaNeural", "en-US-AndrewMultilingualNeural": "en-US-AndrewNeural",
            "en-US-EmmaMultilingualNeural": "en-US-EmmaNeural",
            "es-US-PalomaNeural": "es-MX-DaliaNeural", "es-CL-LorenzoNeural": "es-MX-JorgeNeural"}


async def _voz(texto, quien, ritmo, ruta, tono=0, vol=0):
    meta = ruta + ".pal"   # regla 233: tiempos de cada palabra (WordBoundary) para marcar el texto en el sitio
    """Microsoft a veces corta cuando se le piden muchas frases seguidas: se reintenta con pausas crecientes y, si aun así no
    responde, esa frase la dice la voz hermana más parecida (mejor una frase con otra voz que un programa sin grabar)."""
    import edge_tts
    ultimo = None
    for k in range(9):
        voz = VOCES[quien] if k < 7 else ("es-MX-DaliaNeural" if IDIOMA == "es" and VOCES[quien] == EMMA["es"] else RESPALDO.get(VOCES[quien], VOCES[quien]))
        try:
            if ANCLA_EMMA and IDIOMA == "es" and voz == EMMA["es"] and len(texto) < _EI.CORTA and k < 4:
                # regla 408: frase corta de Emma con ancla en español (sin ella, a veces suena a portugués)
                if await _EI.con_ancla(texto, voz, ruta, meta, rate=f"{ritmo:+d}%", pitch=f"{tono:+d}Hz", volume=f"{vol:+d}%"):
                    ESTAD["ancla"] = ESTAD.get("ancla", 0) + 1
                    return
            await edge_tts.Communicate(texto, voz, rate=f"{ritmo:+d}%", pitch=f"{tono:+d}Hz", volume=f"{vol:+d}%",
                                      boundary="WordBoundary").save(ruta, meta)
            if os.path.getsize(ruta) > 1500:
                if k >= 7:
                    print(f"aviso: frase con voz de respaldo {voz}: {texto[:60]}")
                return
            ultimo = "audio vacío"
        except Exception as ex:  # noqa: BLE001 — se reintenta
            ultimo = f"{type(ex).__name__}: {ex}"
        await asyncio.sleep(min(60, 2 + 4 * k * k))
    raise RuntimeError(f"Sin audio para {quien}: {texto[:60]} ({ultimo})")


def leer(ruta):
    r = subprocess.run(["ffmpeg", "-v", "error", "-i", ruta, "-f", "f32le", "-ac", "1", "-ar", str(SR), "-"],
                       capture_output=True, check=True)
    return np.frombuffer(r.stdout, dtype=np.float32).copy()


def suavizar(a, ent=0.008, sal=0.07):
    """Regla 279: entrada y salida con fundido coseno muy corto. Sin esto el borde de cada frase suena a corte de tijera."""
    a = np.asarray(a, dtype=np.float32).copy()
    n = len(a)
    if n < int(0.05 * SR):
        return a
    ne, ns = int(ent * SR), min(int(sal * SR), n // 4)
    if ne:
        a[:ne] *= (0.5 - 0.5 * np.cos(np.linspace(0, np.pi, ne))).astype(np.float32)
    if ns:
        a[-ns:] *= (0.5 + 0.5 * np.cos(np.linspace(0, np.pi, ns))).astype(np.float32)
    return a


def recortar(a, umbral=0.012, margen=0.03, con_ini=False):
    """Quita el silencio del principio y del final (edge-tts deja hasta medio segundo). Regla 279: con COLA, el final se busca
    con un umbral más fino y se guardan 150 ms de caída, para que la última sílaba se apague como en la voz de una persona."""
    fuerte = np.where(np.abs(a) > umbral)[0]
    if not len(fuerte):
        return (a, 0) if con_ini else a
    if COLA:
        fino = np.where(np.abs(a) > umbral / 3)[0]
        i = max(0, fuerte[0] - int(CABEZA_S * SR))
        j = min(len(a), max(fuerte[-1], fino[-1]) + int(COLA_S * SR))
        r = suavizar(a[i:j])
        return (r, i) if con_ini else r
    m = int(margen * SR)
    i = max(0, fuerte[0] - m)
    return (a[i: min(len(a), fuerte[-1] + m)], i) if con_ini else a[i: min(len(a), fuerte[-1] + m)]


def bordes(ruta):
    """Regla 233: [(segundo, palabra)] que Microsoft informa al hablar (WordBoundary). Vacío si no hay datos."""
    out = []
    try:
        for linea in open(ruta + ".pal", encoding="utf-8"):
            linea = linea.strip()
            if linea:
                d = json.loads(linea)
                if d.get("type") == "WordBoundary":
                    out.append((d["offset"] / 1e7, d.get("text", "")))
    except (OSError, ValueError):
        pass
    return out


def _por_frase(rutas_o_turno, recortes, inicios=None):
    """Reparte las palabras en sus frases, con el tiempo medido desde el inicio (ya recortado) de cada frase."""
    if inicios is None:                                   # una grabación por frase
        return [[(round(max(0.0, t - recortes[j] / SR), 3), w) for t, w in bordes(r)] for j, r in enumerate(rutas_o_turno)]
    W = bordes(rutas_o_turno)
    res = [[] for _ in inicios]
    for t, w in W:
        j = max([k for k, s0 in enumerate(inicios) if s0 / SR <= t + 0.02] or [0])
        res[j].append((round(max(0.0, t - (inicios[j] + recortes[j]) / SR), 3), w))
    return res


def frases(t):
    """Parte un turno en frases. Microsoft deja casi un segundo de silencio después de cada punto; dichas por separado y
    unidas con pausas cortas, la conversación fluye como habla una persona."""
    import re
    # Solo se corta donde el punto va seguido de espacio o del final: «0.6 percent», «4.25» o «U.F.» no se parten.
    return [f.strip() for f in re.findall(r".+?(?:[.!?…]+(?=\s|$)|$)", t, re.S) if f.strip() and re.search(r"\w", f)]


def entonacion(f, ultima, rnd):
    """Regla 219, suavizada por la regla 228: solo se usa si un turno no se pudo grabar entero. Germán (11-12, 16:29): las
    exclamaciones y preguntas «no se notan de forma natural o humana». Subir el tono de toda la frase no es como habla una
    persona: la voz neuronal ya entona ¿…? y ¡…! por sí sola. Aquí solo quedan matices mínimos de velocidad."""
    if f.endswith("?"):
        return 2, 0
    if f.endswith("!"):
        return 3, 0
    if ultima:
        return -2, 0
    return rnd.randint(-1, 1), 0


# Regla 228: risas escritas («Jaja», «(risas)») suenan robóticas leídas por una voz sintética: se quitan del habla.
RISAS = re.compile(r"\(?\b(?:ja|je|ji|ha|he|hi)(?:[\s,]*(?:ja|je|ji|ha|he|hi)){1,}\b\)?[!¡.,…]*\s*"
                   r"|[(\[*](?:risas?|se r[íi]e[n]?|laughs?|laughing|chuckles?)[)\]*]\s*", re.I)


_CONS = "be|ce|de|efe|ge|hache|jota|ka|ele|eme|ene|pe|cú|erre|ese|te|ve|equis|zeta"
_LET = _CONS + "|a|e|i|o|u"


def natural(t, idioma="es"):
    """Texto → habla natural (regla 228): sin risas escritas ni asteriscos, y en español con los signos de apertura ¿ y ¡,
    que son los que le dicen a la voz dónde empieza a preguntar o a exclamar."""
    t = re.sub(r"(?<![jJhH][aeiAEI]),\s*(?:ja|je|ha|he)(?:[\s,]*(?:ja|je|ha|he))+\s*([.!?])", r"\1", t, flags=re.I)   # «No, jaja. Son» → «No. Son»
    t = RISAS.sub("", t).replace("*", "")
    if idioma == "es":   # regla 734 (31-12-2026, Germán: «nadie dice "sí, sí"»): un solo «sí» y lo que sigue
        t = re.sub(r"\b([Ss]í)(?:\s*[,.]\s*[Ss]í\b)+(\s*[.!?…]*)\s*$", r"\1, claro\2", t)
        t = re.sub(r"\b([Ss]í)(?:\s*,\s*[Ss]í\b)+", r"\1", t)
    if idioma == "es":   # regla 229: siglas ya deletreadas con comas en el guion («a, efe, pe») → seguidas, sin pausas
        t = re.sub(r"\b(?:%s)(?:, (?:%s)){2,}\b" % (_LET, _LET), lambda m: m.group(0).replace(", ", " "), t)
        t = re.sub(r"\b(?:%s), (?:%s)\b" % (_CONS, _CONS), lambda m: m.group(0).replace(", ", " "), t)
    t = re.sub(r"^[\s,;:.]+", "", t).strip()
    t = re.sub(r"\s+([,.!?])", r"\1", t)
    if not re.search(r"\w", t):
        return "¡Qué bueno!" if idioma == "es" else "Love it!"
    t = t[0].upper() + t[1:]
    if idioma == "es":
        sal = []
        for f in frases(t):
            if f.endswith("?") and "¿" not in f:
                f = "¿" + f
            if f.endswith("!") and "¡" not in f:
                f = "¡" + f
            sal.append(f)
        t = " ".join(sal)
    return t


def partir(a, fs, minimo=0.22, con_ini=False):
    """Regla 228: el turno se graba entero (la voz entona el párrafo completo, como una persona que piensa la idea de
    principio a fin) y después se corta en sus frases por los silencios más largos, para acortarlos y para que las
    reacciones del otro caigan al cierre de una frase. Si los cortes no calzan con el texto, devuelve None."""
    n = len(fs)
    fr = int(0.01 * SR)
    m = len(a) // fr
    if m < 10:
        return None
    e = np.sqrt((a[: m * fr].reshape(m, fr) ** 2).mean(1))
    sil = e < max(0.004, 0.05 * float(np.percentile(e, 95)))
    runs, i = [], 0
    while i < m:
        if sil[i]:
            j = i
            while j < m and sil[j]:
                j += 1
            if i > 0 and j < m and (j - i) * 0.01 >= minimo:
                runs.append((i, j))
            i = j
        else:
            i += 1
    if len(runs) < n - 1:
        return None
    if FLUIDEZ and n > 1:   # regla 307: cada corte cerca de donde termina su frase según el texto
        peso = [len(f) + 4 * f.count(",") + 6 for f in fs]   # las comas y los puntos también duran
        tot = sum(peso)
        acum, cortes, desde = 0, [], 0
        for k in range(n - 1):
            acum += peso[k]
            esperado = m * acum / tot
            quedan = n - 2 - k                               # cortes que aún faltan después de este
            cand = runs[desde: len(runs) - quedan]
            if not cand:
                return None
            mejor = min(range(len(cand)), key=lambda c: abs((cand[c][0] + cand[c][1]) / 2 - esperado) * 0.01
                        - 0.3 * (cand[c][1] - cand[c][0]) * 0.01)
            cortes.append(cand[mejor])
            desde += mejor + 1
    else:
        cortes = sorted(sorted(runs, key=lambda r: r[0] - r[1])[: n - 1])
    _HUECOS[:] = [(j - i) * 0.01 for (i, j) in cortes]   # regla 395
    segs, ini, inis = [], 0, []
    for (i, j) in cortes:
        cola = min(int(COLA_S * SR), (j - i) * fr // 2) if COLA else 0      # regla 279: la caída de la sílaba queda en su frase
        segs.append(a[ini: i * fr + cola])
        inis.append(ini)
        ini = j * fr - (min(int(CABEZA_S * SR), (j - i) * fr // 2) if COLA else 0)
    segs.append(a[ini:])
    inis.append(ini)
    r = [max(1e-6, len(sg) / SR - (0.2 if COLA else 0)) / (len(f) + 8) for sg, f in zip(segs, fs)]     # segundos por letra, parejos entre frases
    if min(r) <= 0 or max(r) / min(r) > 3.5:
        return None
    return (segs, inis) if con_ini else segs


# ---------- Diálogo vivo (regla 278, 13-12-2026). Germán, 11:47: «entonación natural, mejorar la acentuación, puntuación, exclamación
# y pausas en las palabras, con algunas interrupciones ocasionales al final, para que suene como un diálogo más natural y humano, con
# sonrisas, frases que sean amenas y divertidas... que parezca un diálogo entre dos personas que conectan perfectamente».
# Bandera RADIO_DIALOGO: "1" = encendido (por defecto), "0" = como antes (para comparar en la demo o volver atrás al instante).
DIALOGO = os.environ.get("RADIO_DIALOGO", "1") != "0"
_NOMBRES = r"(?:Paloma|Emma|Lorenzo)"
_MARCAS_ES = r"(?:Bueno|Mira|Oye|Ojo|Ahora|Claro|O sea|Fíjate|Imagínate|Ya|Pues|Entonces|Y bueno|Además|Por cierto|Ojo con esto|Sabes qué|Ah|Oh|Uf|Vaya)"
_MARCAS_EN = r"(?:Well|So|Look|Now|Honestly|Right|Okay|OK|Oh|Wow|Actually|By the way|You know what|Listen)"
_REACCION_ES = re.compile(r"^[¡¿]?(?:claro|exacto|sí|obvio|totalmente|eso|justo|ajá|ah|oh|wow|uf|tal cual|así es|ya|bien dicho|de acuerdo|"
                         r"me encanta|qué bueno|buenísimo|increíble|buena|ojo|espera|pero ojo|ay|mira|fíjate|y ojo)\b", re.I)
_REACCION_EN = re.compile(r"^(?:right|exactly|yes|yeah|totally|absolutely|oh|wow|true|sure|love it|so true|good point|no way|wait|"
                         r"but here's the thing|look|hold on|ooh)\b", re.I)
REACCIONES = {"es": ["Ajá.", "Claro.", "Sí, claro.", "Exacto.", "¡Qué bueno!", "Ya veo.", "¡Ah, mira!", "Tal cual."],
              "en": ["Uh-huh.", "Right.", "Yeah.", "Exactly.", "Oh, nice!", "I see.", "Oh, wow.", "So true."]}


def pulir_puntuacion(t, idioma="es"):
    """Regla 278: la voz respira donde hay comas. Coma antes y después del nombre del otro cuando se le habla («Sí Lorenzo
    mira» → «Sí, Lorenzo, mira»), coma tras las muletillas al empezar una frase («Bueno vamos» → «Bueno, vamos»), las rayas y
    guiones largos pasan a coma (la voz los lee mal) y los tres puntos quedan como pausa de duda («…»)."""
    t = t.replace("...", "…").replace(" — ", ", ").replace(" – ", ", ").replace("—", ", ").replace("–", ", ")
    t = re.sub(r"(\w)\s+(" + _NOMBRES + r")([.!?…])", r"\1, \2\3", t)                    # «Gracias Lorenzo.» → «Gracias, Lorenzo.»
    t = re.sub(r"(\w)\s+(" + _NOMBRES + r")\s+(?=[a-záéíóúñ])", r"\1, \2, ", t)            # «Sí Lorenzo mira» → «Sí, Lorenzo, mira»
    marcas = _MARCAS_ES if idioma == "es" else _MARCAS_EN
    t = re.sub(r"(^|[.!?…]\s+|[¡¿])(" + marcas + r")\s+(?=[a-záéíóúñA-ZÁÉÍÓÚÑ])", r"\1\2, ", t)
    t = re.sub(r",\s*,", ",", t)
    t = re.sub(r"\s+,", ",", t)
    if FLUIDEZ:   # regla 307: «Claro, Paloma.» al inicio de frase se dice de corrido
        t = re.sub(r"(^|[.!?…]\s+|[¡¿])([A-Za-zÁÉÍÓÚÑáéíóúñ]+), (" + _NOMBRES[3:-1] + r"|Catalina)(?=[.!?…,])", r"\1\2 \3", t)
    return t


PUENTES_ES = ("Pasemos a otra noticia.", "Vamos con otra noticia.", "Y ahora, otro tema.", "Ahora, otra noticia.",
              "Pasemos a otro tema.", "Vamos con lo siguiente.")


def puentes_suaves(g, idioma, semilla):
    """Regla 730 (31-12-2026): el evaluador nocturno marcaba como defecto número uno las «transiciones bruscas» (sobre todo en
    la ronda de indicadores de Tu Bolsillo): una noticia nueva que parte sin pregunta, sin conector y sin anuncio. Germán pidió
    voces que cueste distinguir de personas, y dos conductores reales siempre avisan el cambio de tema. Antes de grabar, a cada
    turno brusco se le antepone un puente corto que va rotando («Pasemos a otra noticia.»). Usa la misma vara que el evaluador
    (evaluar_dialogos.bruscas) y no cambia el contenido de la noticia. Solo en español, donde existe esa vara."""
    if idioma != "es":
        return g
    try:
        from evaluar_dialogos import bruscas
    except ImportError:
        return g
    g = [dict(x) if isinstance(x, dict) else x for x in g]
    malos = bruscas(g)
    if not malos:
        return g
    rnd = random.Random(f"puentes-{semilla}")
    orden = list(PUENTES_ES)
    rnd.shuffle(orden)
    for i, k in enumerate(malos):
        g[k]["t"] = orden[i % len(orden)] + " " + g[k]["t"].lstrip()
    ESTAD["puentes"] = ESTAD.get("puentes", 0) + len(malos)
    return g


def dialogo_vivo(g, idioma, semilla):
    """Regla 278: más vida entre los dos sin tocar el contenido. (1) Una reacción que empieza con «¡Claro!», «¡Exacto!» o
    parecida, después de una afirmación del otro, a veces entra pisando la última sílaba (interrupción al cierre de frase).
    (2) En las explicaciones largas, el que escucha a veces asiente bajito («Ajá», «Claro») en una pausa entre frases, como
    hacen dos personas que se escuchan de verdad. Nunca en el saludo, en la despedida ni sobre una pregunta."""
    rnd = random.Random(f"dialogo-{semilla}")
    patron = _REACCION_ES if idioma == "es" else _REACCION_EN
    out, ult_b, previa = [], -99, None
    lista = REACCIONES[idioma]
    n = len(g)
    for k, x in enumerate(g):
        x = dict(x) if isinstance(x, dict) else {"q": x[0], "t": x[-1] if len(x) == 2 else x[2], "o": x[3] if len(x) > 3 else "", "e": ""}
        cola = k >= n - 6
        if (previa and not x.get("o") and x.get("e") != "saludo" and not cola and patron.match(x["t"].strip())
                and not previa["t"].rstrip().endswith("?") and previa.get("q") != x.get("q") and rnd.random() < (0.0 if LIMPIOS else 0.45)):
            x["o"] = "i"
        out.append(x)
        largas = len(frases(x["t"])) >= 4
        if (largas and not x.get("o") and x.get("e") not in ("saludo",) and not cola and k >= 6 and k - ult_b >= (12 if LIMPIOS else 6)
                and not any(isinstance(y, dict) and y.get("o") == "b" for y in g[k + 1:k + 2]) and rnd.random() < 0.4):
            otro = "L" if x["q"] == "P" else "P"
            r = rnd.choice([z for z in lista if not out or z != out[-1].get("t")])
            out.append({"q": otro, "e": "reaccion", "t": r, "o": "b"})
            ult_b = k
        previa = x
    if INTERRUPCIONES:   # regla 310: siempre algunas interrupciones al cierre de frase (3 a 5 por programa)
        meta = rnd.randint(2, 3) if LIMPIOS else rnd.randint(3, 5)
        hay = sum(1 for y in out if y.get("o") == "i")
        cands = [k for k in range(4, len(out) - 6)
                 if not out[k].get("o") and out[k].get("e") not in ("saludo", "reaccion") and not out[k - 1].get("o") == "b"
                 and out[k - 1].get("q") != out[k].get("q") and out[k - 1]["t"].rstrip()[-1:] in ".!"
                 and len(frases(out[k - 1]["t"])) >= 2]
        rnd.shuffle(cands)
        for k in cands:
            if hay >= meta:
                break
            if any(out[j].get("o") == "i" for j in range(max(0, k - 3), min(len(out), k + 4))):
                continue
            out[k]["o"] = "i"
            hay += 1
    if LIMPIOS:
        out = turnos_limpios(out, rnd)
    return out


def _interrupcion_valida(out, k):
    """Regla 344: solo se entra pisando tras una afirmación completa y larga del otro."""
    if k < 4 or k >= len(out) - 6:
        return False
    a, b = out[k - 1], out[k]
    if a.get("q") == b.get("q") or a.get("o") == "b" or b.get("e") in ("saludo", "reaccion"):
        return False
    fs = frases(a["t"])
    return a["t"].rstrip()[-1:] == "." and len(fs) >= 2 and len(fs[-1].split()) >= 6


def turnos_limpios(out, rnd):
    """Regla 344: interrupciones ocasionales (2 a 4 por programa, separadas, Lorenzo a lo más la mitad) y «ajá» medidos."""
    tope_b = max(4, min(10, len(out) // 12))
    vistos, ult_b, limpio = 0, -99, []
    for k, x in enumerate(out):   # primero los «ajá», para que la separación de las interrupciones se mida en el guion final
        if x.get("o") == "b":
            if vistos >= tope_b or k - ult_b < 6 or (limpio and limpio[-1].get("o") == "b"):
                continue
            vistos += 1; ult_b = k
        limpio.append(x)
    out, n = limpio, len(limpio)
    tope = max(2, min(4, round(n / 40)))
    elegidas = []
    def cabe(k):   # Lorenzo nunca interrumpe más veces que la conductora (a lo más 1 si ella no interrumpe)
        nl = sum(out[j].get("q") == "L" for j in elegidas)
        return (_interrupcion_valida(out, k) and len(elegidas) < tope and all(abs(k - j) >= 15 for j in elegidas)
                and (out[k].get("q") != "L" or nl < max(1, len(elegidas) - nl)))
    marcadas = [k for k, x in enumerate(out) if x.get("o") == "i"]
    for k in sorted(marcadas, key=lambda k: (out[k].get("q") == "L", k)):   # primero las de la conductora
        if cabe(k):
            elegidas.append(k)
    for k in marcadas:
        if k not in elegidas:
            out[k]["o"] = ""
    if len(elegidas) < 2:   # ocasionales, pero que existan: al menos 2 donde corresponde
        cands = [k for k in range(n) if not out[k].get("o")]
        rnd.shuffle(cands)
        cands.sort(key=lambda k: out[k].get("q") == "L")
        for k in cands:
            if len(elegidas) >= 2:
                break
            if cabe(k):
                out[k]["o"] = "i"; elegidas.append(k)
    return out


# ---------- Regla 734 (31-12-2026). Germán, tras el piloto de complicidad: «Donde sí vi una mejora sustancial fue la interacción
# con Lorenzo»; y de las voces: «hacían cambios de ritmo, que de repente hablaban más rápido, más lento». Medido en los guiones del
# 31-12: la misma voz iba de -2 % a +12 % según el turno, y hasta 1 de cada 3 turnos saltaba 6 puntos o más. RADIO_PAREJO (encendido).
PAREJO = os.environ.get("RADIO_PAREJO", "1") != "0"


def ritmo_parejo(r, previo, base, paso=2, bajo=3, alto=4):
    """La velocidad de cada turno queda cerca de la base de esa voz y cambia a lo más `paso` puntos desde su turno anterior."""
    r = max(base - bajo, min(base + alto, r))
    return r if previo is None else max(previo - paso, min(previo + paso, r))


DELICADO = re.compile(r"\b(?:muert\w*|murió|murieron|fallec\w*|víctima\w*|asesin\w*|homicid\w*|abus\w*|guerra\w*|ataque\w*|bombarde\w*|misil\w*|"
                      r"terremoto\w*|tragedia\w*|accidente\w*|incendio\w*|cáncer|alzheimer|parkinson|suicid\w*|enfermedad\w*|despid\w*|despedid[oa]s|"
                      r"cesant\w*|desemple\w*|herid[oa]s|desaparecid\w*|luto|condena\w*|damnificad\w*)\b", re.I)


def sin_risas(x):
    limpia = lambda t: re.sub(r"\s*[(\[]risas?[)\]]\s*", " ", str(t), flags=re.I).strip()
    if isinstance(x, dict):
        return dict(x, t=limpia(x["t"]))
    k = 1 if len(x) == 2 else 2
    return [*x[:k], limpia(x[k]), *x[k + 1:]]


def revisar_complicidad(T):
    """Regla 734: avisos de complicidad. Sonrisas («(risas)» en el guion: la voz sonríe y no se lee), nombre del otro y nada de
    bromas junto a un tema delicado."""
    n, avisos = len(T), []
    if n < 40:
        return avisos
    ris = [k for k, x in enumerate(T) if RISAS.search(x["t"])]
    malas = [k for k in ris if any(DELICADO.search(T[j]["t"]) for j in range(max(0, k - 2), min(n, k + 2)))]
    if malas:
        avisos.append(f"sonrisa junto a un tema delicado (turnos {malas[:6]}): quita la broma ahí; el humor va solo en noticias livianas")
    if len(ris) < 3:
        avisos.append(f"solo {len(ris)} sonrisas («(risas)» al inicio del turno); pon 3 a 6 en noticias livianas: se molestan con cariño y uno retoma al final una broma del otro. Si todo el programa es delicado, deja 0")
    elif len(ris) > 8:
        avisos.append(f"{len(ris)} sonrisas: son demasiadas, deja 3 a 6 para que no suene forzado")
    if any(re.search(r"\b[Ss]í\s*,\s*[Ss]í\b", x["t"]) for x in T):
        avisos.append("«sí, sí» no suena humano: di «sí, claro», «sí, me encanta» o «sí, por supuesto»")
    return avisos


def revisar_dialogo(g):
    """Regla 278: avisos para el guionista antes de subir (no bloquea). Mide si el guion suena a conversación y no a lectura."""
    T = [x if isinstance(x, dict) else {"q": x[0], "t": x[-1], "o": ""} for x in g]
    b = sum(1 for x in T if x.get("o") == "b")
    i = sum(1 for x in T if x.get("o") == "i")
    largos = [k for k, x in enumerate(T) if len(frases(x["t"])) > 6]
    preg = sum(1 for k in range(1, len(T)) if T[k - 1]["t"].rstrip().endswith("?") and T[k]["q"] != T[k - 1]["q"])
    avisos = []
    if b < 4:
        avisos.append(f"solo {b} reacciones cortas («o»: «b»); pon entre 4 y 10 («Ajá», «¡No te creo!», «Claro»)")
    if LIMPIOS and i > 4:   # regla 344
        avisos.append(f"{i} interrupciones («o»: «i»): son demasiadas; pon 2 a 4 por programa, solo tras una afirmación larga del otro")
    elif not LIMPIOS and i < 3:
        avisos.append(f"solo {i} interrupciones al cierre de frase («o»: «i»); pon entre 3 y 8, siempre al final de una frase")
    if largos:
        avisos.append(f"{len(largos)} turnos de más de 6 frases (turnos {largos[:6]}): pártelos con una pregunta o reacción del otro")
    # Regla 652 (28-12-2026, mejora continua): el evaluador nocturno de diálogos midió 34 turnos de más de 60 palabras el 27-12
    # (Eco 6, Mundo 5, Política 4). Un turno así se oye como lectura y el oyente pierde el hilo: el guionista lo parte antes de subir.
    sobre60 = [k for k, x in enumerate(T) if len(x["t"].split()) > 60]
    if sobre60:
        avisos.append(f"{len(sobre60)} turnos de más de 60 palabras (turnos {sobre60[:6]}): pártelos en dos con una pregunta o reacción del otro")
    # Regla 652: el defecto más repetido del 27-12 fueron las siglas sin explicar (44 en 17 programas: ACERA, CNR, SENAMA, CSIRT...).
    # La primera vez que aparece una sigla que no está en el glosario ni en datos/siglas.json, se dice qué significa.
    try:
        from evaluar_dialogos import conocidas, sin_explicar   # regla 675: la misma vara que el evaluador nocturno
        todo = " ".join(x["t"] for x in T)
        sin = sin_explicar(todo, conocidas())
        if sin:
            avisos.append(f"siglas sin explicar ({', '.join(sin[:8])}): la primera vez di qué significan («la Sociedad Nacional de Agricultura, la SNA»)")
        # Regla 678 (29-12-2026, mejora continua): el 28-12 más de un cuarto de las siglas sin explicar (6 de 22) eran medios citados como fuente
        # («según DW», «según KOLD», «CNBC», «RFI»). El oyente no sabe qué es: la primera vez se dice qué medio es y de dónde.
        medios = [x for x in sin if re.search(r"\bsegún\s+(?:la\s+|el\s+)?" + re.escape(x) + r"\b", todo, re.I)]
        if medios:
            avisos.append(f"medios citados solo con su sigla ({', '.join(medios[:6])}): la primera vez di qué medio es («según la cadena alemana DW»)")
    except Exception:   # noqa: BLE001 — el aviso nunca impide subir el guion
        pass
    # Regla 700 (30-12-2026, mejora continua): el 29-12 el defecto más repetido de los diálogos fueron las transiciones bruscas
    # (29 en 15 programas; Tu Bolsillo 10, casi todas en la ronda de indicadores: «…lo vas a pagar más. El dólar observado quedó…»).
    # Cada noticia nueva entra con un puente: una pregunta del otro, un conector («Y el dólar…», «Pasemos al dólar») o un anuncio.
    try:
        from evaluar_dialogos import bruscas
        br = bruscas(T)
        if br:
            avisos.append(f"{len(br)} transiciones bruscas (turnos {br[:6]}): cada noticia nueva entra con un puente, "
                          f"una pregunta del otro, un conector («Y el dólar…») o un anuncio («Pasemos al dólar»)")
    except Exception:   # noqa: BLE001 — el aviso nunca impide subir el guion
        pass
    avisos += revisar_complicidad(T)
    if preg < 8:
        avisos.append(f"solo {preg} preguntas entre ellos; una charla real tiene al menos 8")
    return avisos


def pausa_entre(previo_fs, e_prev, e_act, rnd):
    """Regla 278: el silencio entre turnos cambia según lo que pasa, como en una charla real: respuesta rápida tras una
    exclamación, un respiro para pensar tras una pregunta, y un aire más largo cuando cambian de tema."""
    ult = previo_fs[-1] if previo_fs else ""
    if POST:   # regla 279: casi siempre corto y a veces un respiro para pensar (forma de campana con cola, no un rango parejo)
        if e_prev and e_act and e_act != e_prev and e_act in ("noticia", "otra") and e_prev != "saludo":
            return rnd.uniform(0.45, 0.70)
        base, lo, hi = (0.20, 0.06, 0.60) if ult.endswith("?") else (0.05, 0.0, 0.20) if ult.endswith("!") else (0.13, 0.03, 0.50)
        if rnd.random() < 0.07:
            return rnd.uniform(0.40, 0.65)
        return float(min(hi, max(lo, base * float(np.exp(rnd.gauss(0, 0.45))))))
    if e_prev and e_act and e_act != e_prev and e_act in ("noticia", "otra") and e_prev != "saludo":
        return rnd.uniform(0.38, 0.62)
    if ult.endswith("?"):
        return rnd.uniform(0.16, 0.32)
    if ult.endswith("!"):
        return rnd.uniform(0.03, 0.12)
    return rnd.uniform(0.06, 0.18)


ESTAD = {"entero": 0, "frases": 0}


# ---------- Motor B (prueba, 11-12-2026): Chatterbox Multilingual de Resemble AI (código abierto, MIT). Copia el timbre de
# Paloma y Lorenzo desde una muestra de Microsoft y le pone entonación humana. Corre en la CPU de GitHub, sin costo.
MOTOR = os.environ.get("RADIO_MOTOR", "edge")
_CB = {}


def _cb_modelo():
    if "m" not in _CB:
        from chatterbox.mtl_tts import ChatterboxMultilingualTTS
        try:
            _CB["m"] = ChatterboxMultilingualTTS.from_pretrained(device="cpu", t3_model="v3")
        except TypeError:   # versión publicada en PyPI, anterior a la v3
            _CB["m"] = ChatterboxMultilingualTTS.from_pretrained(device="cpu")
    return _CB["m"]


def _cb_referencia(quien, tmp):
    ruta = os.path.join(tmp, f"ref-{IDIOMA}-{quien}.mp3")
    if not os.path.exists(ruta):
        # Germán (11-12): «que se note que ambos lo están pasando bien en el programa, y están muy alegres, felices». La muestra de voz
        # que Chatterbox imita va dicha con alegría (más viva y un poco más aguda), y la expresividad sube.
        texto = {"P": "¡Hola, hola! ¡Qué alegría estar aquí otra vez! Me encanta conversar contigo de todo lo que pasa en Chile y en el mundo. ¡Partamos!",
                 "L": "¡Buenísimo! A mí me fascina explicar las cifras en simple, con ejemplos de la vida diaria. ¡Lo vamos a pasar increíble hoy!"}[quien]
        if IDIOMA == "en":
            texto = {"P": "Hi there! It's so great to be back! I love chatting with you about everything going on in Chile and around the world. Let's go!",
                     "L": "Awesome! I really love explaining the numbers in plain words, with everyday examples. We're going to have a great time today!"}[quien]
        asyncio.run(_voz(texto, quien, RITMO[quien] + 6, ruta, 4))
    return ruta


def _cb_voz(f, quien, ruta, tmp):
    import soundfile as sf
    exag = 0.9 if f.endswith("!") else 0.8 if f.endswith("?") else 0.72   # regla 222: alegres y entretenidos
    w = _cb_modelo().generate(f, language_id=IDIOMA, audio_prompt_path=_cb_referencia(quien, tmp), exaggeration=exag, cfg_weight=0.35)
    sf.write(ruta, w.squeeze(0).numpy(), _cb_modelo().sr)


MULETILLAS = os.environ.get("RADIO_MULETILLAS", "0") == "1"   # regla 395: solo en la demo hasta que Germán la apruebe
# ---------- Regla 396 (17-12-2026, 18:06). Germán: «Yo soy Catalina... el acento debería ir cargado en la I y alargar un poco la
# pronunciación de esa vocal... no tan cortante y no como una exclamación». Lo mismo con Lorenzo (la E) y Paloma (la O). Va con
# RADIO_PROSODIA:
#  1. La frase en que alguien dice su nombre («Yo soy Paloma», «Y yo soy Lorenzo») se dice como afirmación tranquila, no como
#     exclamación (solo en lo que se habla; el texto escrito no cambia).
#  2. El nombre lleva la tilde de su sílaba fuerte para la voz (Palóma, Lorénzo, Catalína), así la carga cae donde corresponde.
#  3. El nombre se alarga un 12 % (sin cambiar el tono), para que la vocal fuerte se estire un poquito y no suene cortante.
NOMBRES_FUERTE = {"Paloma": "Palóma", "Lorenzo": "Lorénzo", "Catalina": "Catalína"}
_RE_NOMBRE = re.compile(r"\b(Paloma|Lorenzo|Catalina|Emma)\b")


def nombres_al_hablar(t):
    """Regla 396: lo que la voz dice cuando un locutor dice su nombre o nombra al otro."""
    def frase(m):
        f = m.group(0)
        if re.search(r"\bsoy (?:Paloma|Lorenzo|Catalina|Emma)\b", f):
            f = f.replace("¡", "")
            f = re.sub(r"!+(\s*)$", r".\1", f)
        return f
    t = re.sub(r"[^.!?]+[.!?]*", frase, t)
    return _RE_NOMBRE.sub(lambda m: NOMBRES_FUERTE.get(m.group(1), m.group(1)), t)


def alargar_nombres(a, ruta, factor=1.12):
    """Regla 396: estira un 12 % el tramo de cada nombre (según los tiempos de palabra de Microsoft), sin cambiar el tono."""
    W = bordes(ruta)
    if not W:
        return a
    tramos = []
    for k, (t, w) in enumerate(W):
        if re.sub(r"\W", "", w).lower() in ("paloma", "palóma", "lorenzo", "lorénzo", "catalina", "catalína", "emma"):
            fin = W[k + 1][0] if k + 1 < len(W) else len(a) / SR
            i, j = int(t * SR), int(min(len(a) / SR, fin, t + 0.9) * SR)
            if j - i > int(0.12 * SR):
                tramos.append((i, j))
    if not tramos:
        return a
    out, prev, x = [], 0, int(0.01 * SR)
    for i, j in tramos:
        out.append(a[prev:i])
        largo = _filtro_libre(a[i:j], f"atempo={1 / factor:.4f}")
        if len(largo) > 2 * x:   # fundidos de 10 ms en las uniones, sin chasquidos
            largo[:x] *= np.linspace(0.6, 1, x, dtype=np.float32)
            largo[-x:] *= np.linspace(1, 0.6, x, dtype=np.float32)
        out.append(largo)
        prev = j
    out.append(a[prev:])
    ESTAD["nombres"] = ESTAD.get("nombres", 0) + len(tramos)
    return np.concatenate(out).astype(np.float32)


# Regla 418 (18-12-2026, Germán 22:35: «la voz de Emma, cuando dice la palabra "exacto", lo dice con un tono como de gringa que está
# aprendiendo a hablar español»). Medido con Whisper (herramientas/prueba_palabras_emma.py): Emma es una voz inglesa multilingüe y una
# palabra parecida al inglés dicha SOLA le sale en inglés (Exacto, Perfecto, Correcto, Impecable, Totalmente, Increíble: 95 a 99 % de
# inglés, «Impeacable», «Increable»), aunque vaya con el ancla en español o con el documento en es-MX. Catalina, nativa, dice lo mismo en
# español. Dentro de una frase de dos o más palabras Emma suena nativa (92 a 100 % de español). Por eso, cuando Emma dice una de esas
# palabras sola, la dice acompañada: «¡Exacto, tal cual!», «Totalmente de acuerdo». Todas las frases de abajo se midieron así.
EMMA_SOLA = {"exacto": "Exacto, tal cual", "correcto": "Así es, correcto", "perfecto": "Qué bien, perfecto", "impecable": "Impecable, qué bien",
             "totalmente": "Totalmente de acuerdo", "clarisimo": "Así es, clarísimo", "precioso": "Qué precioso", "increible": "Qué increíble",
             "buenisimo": "Qué buenísimo", "clarito": "Así es, clarito", "me encanta": "Me encanta, de verdad"}


def emma_natural(f):
    """Frase de Emma en español → la misma, o la versión acompañada si es una palabra parecida al inglés dicha sola."""
    import unicodedata
    k = "".join(c for c in unicodedata.normalize("NFD", re.sub(r"[¡!¿?.,…\s]+", " ", f).strip().lower()) if unicodedata.category(c) != "Mn")
    r = EMMA_SOLA.get(k)
    if not r:
        return f
    ESTAD["emma_sola"] = ESTAD.get("emma_sola", 0) + 1
    return f"¡{r}!" if "!" in f else f"{r}."


def hablar_turno(texto, quien, ritmo, base, rnd, animo=False, tono=0):
    """→ (lista de frases en audio, lista de pausas entre ellas, frases en texto)."""
    fs = frases(texto) or [texto]
    if IDIOMA == "es" and VOCES.get(quien) == EMMA["es"]:   # regla 418
        fs = [emma_natural(f) for f in fs]
    if PROSODIA and MOTOR != "chatterbox":
        # Regla 395: el ritmo cambia como en una persona. Con cifras se habla un poco más lento (para que se entiendan); las
        # reacciones cortas, un poco más rápido; y cada turno lleva una variación mínima, para que no suene a metrónomo.
        ritmo += (-2 if re.search(r"\d", texto) else 0) + (2 if len(texto) < 40 else 0) + rnd.choice((-1, 0, 0, 1))
    if MULETILLAS and len(fs) > 1:
        # Regla 395 (lo que hace NotebookLM): de vez en cuando una duda breve al empezar una idea larga, como quien piensa en voz alta.
        mul = ("Eh, ", "Mmm, ya, ", "A ver, ") if IDIOMA == "es" else ("Um, ", "Well, ", "So, ")
        fs = [(rnd.choice(mul) + (f[0].lower() if f[1:2].islower() else f[0]) + f[1:]) if i and len(f) > 90 and rnd.random() < 0.12 and not f[0].isdigit() else f
              for i, f in enumerate(fs)]
    elif PROSODIA and IDIOMA == "es" and len(texto) > 140 and rnd.random() < 0.07 and not re.match(r"\W*" + _MARCAS_ES + r"\b", fs[0]):
        # Regla 397 (investigación sobre NotebookLM, 17-12-2026): las muletillas de los podcasts de IA sirven sobre todo para tomar la
        # palabra. Muy de vez en cuando, un turno largo parte con una entrada natural («Mira,», «Fíjate que», «A ver,»), solo en la voz.
        ini = rnd.choice(("Mira, ", "A ver, ", "Fíjate que "))
        f0 = fs[0].lstrip("¡¿")
        if f0 == fs[0] and f0[:1].isupper() and f0[1:2].islower():
            fs = [ini + f0[0].lower() + f0[1:]] + fs[1:]
            ESTAD["entradas"] = ESTAD.get("entradas", 0) + 1
    if MOTOR == "chatterbox":
        for i, f in enumerate(fs):
            _cb_voz(f, quien, f"{base}-{i:02d}.wav", os.path.dirname(base))
        audios = [recortar(leer(f"{base}-{i:02d}.wav")) for i in range(len(fs))]
        pausas = [rnd.uniform(0.22, 0.34) if fs[i - 1].endswith("?") else rnd.uniform(0.12, 0.26) for i in range(1, len(fs))]
        return audios, pausas, fs, [[] for _ in fs]
    pausas = [rnd.uniform(0.22, 0.34) if fs[i - 1].endswith("?") else rnd.uniform(0.12, 0.26) for i in range(1, len(fs))]
    if animo and LORENZO_FLUIDO and _mejora(quien):   # regla 304: Lorenzo dice el saludo de corrido, con un poco más de ritmo
        animo, ritmo = False, ritmo + (1 if "!" in texto else 0)
    if LORENZO_FLUIDO and _mejora(quien) and len(fs) > 1:   # regla 304: pausas más parejas entre frases
        pausas = [rnd.uniform(0.24, 0.32) if fs[i - 1].endswith("?") else rnd.uniform(0.16, 0.24) for i in range(1, len(fs))]
    if animo and MOTOR != "chatterbox" and len(fs) > 1:
        # Regla 231 (Germán, 11-12, 18:05): en la introducción «frases pronunciadas lentas no suena natural y humano»; pidió
        # «mejor entonación, mejor acentuación y un leve énfasis para resaltar sus expresiones y emociones». En el saludo y en
        # las reacciones cortas cada frase se dice aparte: la exclamación un poco más rápida, apenas más aguda y más fuerte;
        # la pregunta con un leve alza; el resto con buen ritmo.
        def enfasis(f):
            if DULCE and quien == "P":   # regla 303: alegría sin golpe
                return (4, 2, 3) if f.endswith("!") else (3, 1, 2) if f.endswith("?") else (2, 0, 0)
            if f.endswith("!"):
                return 6, 3, 8
            if f.endswith("?"):
                return 4, 2, 4
            return 3, 0, 0
        aj = [enfasis(f) for f in fs]

        async def todas_animo():
            sem = asyncio.Semaphore(3)

            async def una(i, f):
                async with sem:
                    await _voz(f, quien, ritmo + aj[i][0], f"{base}-{i:02d}.mp3", aj[i][1], aj[i][2])
            await asyncio.gather(*(una(i, f) for i, f in enumerate(fs)))
        asyncio.run(todas_animo())
        ESTAD["animo"] = ESTAD.get("animo", 0) + 1
        pausas = [rnd.uniform(0.16, 0.26) if fs[i - 1].endswith("?") else rnd.uniform(0.08, 0.18) for i in range(1, len(fs))]
        if COLA:
            pausas = [max(0.02, x - 0.10) for x in pausas]
        rr = [recortar(leer(f"{base}-{i:02d}.mp3"), con_ini=True) for i in range(len(fs))]
        return [x[0] for x in rr], pausas, fs, _por_frase([f"{base}-{i:02d}.mp3" for i in range(len(fs))], [x[1] for x in rr])
    ruta = f"{base}-t.mp3"
    asyncio.run(_voz(nombres_al_hablar(" ".join(fs)) if PROSODIA and IDIOMA == "es" else " ".join(fs), quien, ritmo, ruta, tono))
    if COLA:   # regla 279: la caída que ahora conserva cada frase ya es parte del silencio entre ellas
        pausas = [max(0.03, x - 0.11) for x in pausas]
    todo = leer(ruta)
    if PROSODIA and IDIOMA == "es" and _RE_NOMBRE.search(texto):   # regla 396
        todo = alargar_nombres(todo, ruta)
    pr = ([todo], [0]) if len(fs) == 1 else partir(todo, fs, con_ini=True)
    if pr:
        ESTAD["entero"] += 1
        rr = [recortar(sg, con_ini=True) for sg in pr[0]]
        segs = [x[0] for x in rr]
        if PROSODIA and len(fs) > 1:   # regla 395: pausas de persona, respiros y énfasis
            nat = list(_HUECOS) + [None] * len(fs)
            pausas, desde = [], 0
            for i in range(len(fs) - 1):
                p = pausa_humana(fs[i], nat[i], rnd)
                desde += 1
                if respira_aqui(i, fs, desde, rnd):
                    p, desde = p + rnd.uniform(0.14, 0.22), 0
                    ESTAD["respiros"] = ESTAD.get("respiros", 0) + 1
                pausas.append(max(0.06, p - (0.12 if COLA else 0)))
            for i, f in enumerate(fs):
                if f.rstrip().endswith("!"):
                    segs[i] = (segs[i] * 1.17).astype(np.float32)
                elif i and fs[i - 1].rstrip().endswith("!"):
                    segs[i] = (segs[i] * 0.95).astype(np.float32)
        return segs, pausas, fs, _por_frase(ruta, [x[1] for x in rr], pr[1])
    ESTAD["frases"] += 1                                     # respaldo: frase por frase (como antes)
    ajustes = [entonacion(f, i == len(fs) - 1 and len(fs) > 1, rnd) for i, f in enumerate(fs)]

    async def todas():
        sem = asyncio.Semaphore(3)

        async def una(i, f):
            async with sem:
                await _voz(f, quien, ritmo + ajustes[i][0], f"{base}-{i:02d}.mp3", ajustes[i][1])
        await asyncio.gather(*(una(i, f) for i, f in enumerate(fs)))
    asyncio.run(todas())
    rr = [recortar(leer(f"{base}-{i:02d}.mp3"), con_ini=True) for i in range(len(fs))]
    return [x[0] for x in rr], pausas, fs, _por_frase([f"{base}-{i:02d}.mp3" for i in range(len(fs))], [x[1] for x in rr])


def alinear(habladas, texto):
    """Regla 233: a cada palabra dicha le asigna la palabra del texto que ve el lector (texto.split()), aunque la voz diga
    «i pe ce» donde el texto dice «IPC» o lea cifras en palabras. Las que calzan se unen directo; las demás se interpolan."""
    import difflib, unicodedata

    def nz(w):
        w = unicodedata.normalize("NFD", w.lower())
        return "".join(c for c in w if c.isalnum())
    D = texto.split()
    if not D or not habladas:
        return [0] * len(habladas)
    sn, dn = [nz(w) for w in habladas], [nz(w) for w in D]
    par = {}
    for b in difflib.SequenceMatcher(None, sn, dn, autojunk=False).get_matching_blocks():
        for k in range(b.size):
            par[b.a + k] = b.b + k
    claves = sorted(par)
    out = []
    for i in range(len(habladas)):
        if i in par:
            out.append(par[i]); continue
        a = max([k for k in claves if k < i], default=None)
        b = min([k for k in claves if k > i], default=None)
        lo = par[a] + 1 if a is not None else 0                 # palabras del texto que quedan entre dos que calzan
        hi = par[b] if b is not None else len(D)
        hueco = list(range(lo, hi))
        n0 = (a + 1) if a is not None else 0
        n1 = b if b is not None else len(habladas)
        if hueco:
            out.append(hueco[min(len(hueco) - 1, (i - n0) * len(hueco) // max(1, n1 - n0))])
        else:
            out.append(par[a] if a is not None else 0)
    for i in range(1, len(out)):                           # nunca retrocede
        out[i] = max(out[i], out[i - 1])
    return [min(len(D) - 1, v) for v in out]


def unir(audios, pausas):
    partes = []
    for i, a in enumerate(audios):
        if i:
            partes.append(np.zeros(int(pausas[i - 1] * SR), dtype=np.float32))
        partes.append(a)
    return np.concatenate(partes)


def largo(audios, pausas):
    return (sum(len(a) for a in audios) + sum(int(x * SR) for x in pausas)) / SR


# ---------- Cortinas musicales propias (reglas 219 y 221): alegres, sintetizadas aquí, sin derechos de terceros. Germán (11-12):
# «cada uno de los podcasts o programas tiene que tener una cortina musical distinta para que se note que es un programa distinto».
# Cada programa tiene su tonalidad, tempo, acordes, figura de melodía y timbre. La de salida cierra en la tónica.
NOTA = {"C": 261.63, "C#": 277.18, "Db": 277.18, "D": 293.66, "D#": 311.13, "Eb": 311.13, "E": 329.63, "F": 349.23, "F#": 369.99,
        "Gb": 369.99, "G": 392.0, "G#": 415.3, "Ab": 415.3, "A": 440.0, "A#": 466.16, "Bb": 466.16, "B": 493.88}


def acorde(nombre):
    menor = nombre.endswith("m")
    f = NOTA[nombre[:-1] if menor else nombre] / 2
    return [f, f * (2 ** ((3 if menor else 4) / 12)), f * 1.5]


CORTINAS = {   # tempo, acordes, figura (índices sobre el acorde en dos octavas), timbre, golpes
    "pulso":    (132, ["C", "G", "Am", "F"],   [0, 1, 2, 3, 4, 3, 2, 1], (1, .5, .25, .12), "pop"),
    "eco":      (120, ["D", "A", "Bm", "G"],   [0, 2, 4, 2, 3, 5, 4, 2], (1, .45, .2, .1), "pop"),
    "politica": (108, ["Am", "F", "C", "G"],   [0, 2, 1, 3, 2, 4, 3, 2], (1, .3, .12), "marcha"),
    "emprende": (138, ["E", "B", "C#m", "A"],  [0, 1, 2, 4, 5, 4, 2, 1], (1, .6, .3, .15), "pop"),
    "tecno":    (126, ["F", "C", "Dm", "Bb"],  [3, 0, 4, 1, 5, 2, 4, 0], (1, .7, .5, .35, .2), "electro"),
    "mundo":    (116, ["G", "D", "Em", "C"],   [0, 2, 3, 2, 1, 3, 4, 3], (1, .4, .2, .1), "pop"),
    "ciencia":  (100, ["C", "Em", "F", "G"],   [4, 2, 0, 2, 5, 3, 1, 3], (1, .25, .1), "suave"),
    "deportes": (146, ["A", "E", "F#m", "D"],  [0, 2, 4, 5, 4, 2, 3, 1], (1, .55, .3, .15), "fuerte"),
    "naval":    (112, ["Bb", "F", "Gm", "Eb"], [0, 1, 2, 1, 3, 2, 4, 2], (1, .35, .15), "marcha"),
    "panoramas": (104, ["D", "G", "A", "D"],   [0, 2, 3, 4, 3, 2, 1, 2], (1, .5, .25, .12), "pop"),
    "vidaplena": (92, ["G", "Em", "C", "D"],   [0, 2, 3, 4, 3, 2, 1, 0], (1, .3, .12), "suave"),
    "bolsillo": (118, ["F", "Dm", "Bb", "C"],  [0, 2, 4, 2, 3, 1, 2, 0], (1, .5, .25, .12), "pop"),
    "historias": (84, ["Eb", "Bb", "Cm", "Ab"], [0, 2, 3, 4, 5, 4, 3, 2], (1, .3, .12), "suave"),
    "ciudad":   (100, ["Am", "F", "C", "G"],   [0, 2, 1, 3, 2, 4, 3, 1], (1, .45, .2, .1), "pop"),
    "mineria":  (122, ["Dm", "Bb", "F", "C"],  [0, 0, 2, 0, 3, 0, 2, 0], (1, .6, .3, .15), "fuerte"),
    "marchile": (96, ["C", "F", "Am", "G"],    [0, 2, 4, 2, 3, 1, 2, 0], (1, .25, .1), "suave"),
    "comunidad": (132, ["D", "A", "Bm", "G"],  [0, 2, 4, 3, 2, 4, 5, 4], (1, .5, .25, .12), "pop"),   # respaldo; la real es comunidad-*.mp3
}


def nota(f, d, amp=1.0, decay=3.5, brill=(1, .5, .25, .12)):
    t = np.arange(int(d * SR)) / SR
    s = sum(b * np.sin(2 * np.pi * f * (k + 1) * t) * np.exp(-t * decay * (1 + k * 0.6)) for k, b in enumerate(brill))
    return (s * np.minimum(t / 0.004, 1) * amp).astype(np.float32)


def kick(d=0.35):
    t = np.arange(int(d * SR)) / SR
    f = 55 + 90 * np.exp(-t * 25)
    return (np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t * 9)).astype(np.float32)


def ruido(d, decay, semilla):
    t = np.arange(int(d * SR)) / SR
    n = np.random.default_rng(semilla).standard_normal(len(t))
    return (np.diff(n, prepend=0) * np.exp(-t * decay)).astype(np.float32)


def _put(buf, s, x, g=1.0):
    i = int(s * SR)
    e = min(len(buf), i + len(x))
    if e > i:
        buf[i:e] += x[:e - i] * g


def cortina_v1(final=False, prog_id="pulso"):
    bpm, nombres, figura, timbre, golpes = CORTINAS.get(prog_id, CORTINAS["pulso"])
    b = 60 / bpm
    e = b / 2
    acs = [acorde(n) for n in nombres]
    if final:
        acs = [acs[3], acs[1], acs[0], acs[0]]
    buf = np.zeros(int((len(acs) * 4 * b + 2.4) * SR), np.float32)
    for k, ac in enumerate(acs):
        t0 = k * 4 * b
        escala = [x * 2 for x in ac] + [x * 4 for x in ac]
        for q in range(4):
            if golpes != "suave" or q % 2 == 0:
                _put(buf, t0 + q * b, kick(), 0.55 if q % 2 == 0 else (0.45 if golpes == "fuerte" else 0.3))
            _put(buf, t0 + q * b, nota(ac[0] / 2, b * 0.9, 0.45, 4, (1, .3, .1)))
            if q % 2 == 1 and golpes != "suave":
                _put(buf, t0 + q * b, ruido(0.15, 25, 5), 0.3 if golpes == "fuerte" else 0.2)
            if golpes == "marcha" and q % 2 == 0:
                _put(buf, t0 + q * b + e, ruido(0.08, 40, 7), 0.12)
        for q in range(8):
            if golpes != "suave":
                _put(buf, t0 + q * e + e / 2, ruido(0.06, 60, 3), 0.18 if golpes == "electro" else 0.12)
            _put(buf, t0 + q * e, nota(escala[figura[q] % len(escala)], e * (2.4 if golpes == "suave" else 1.6), 0.3, 6, timbre))
        for f in ac:
            _put(buf, t0, nota(f * 2, 4 * b, 0.11, 1.2, (1, .4, .2)))
    tf = len(acs) * 4 * b
    for f in acs[0] + [acs[0][0] * 2, acs[0][1] * 2]:
        _put(buf, tf, nota(f * 2, 2.3, 0.2, 1.3))
    _put(buf, tf, kick(), 0.6)
    return (buf / (np.max(np.abs(buf)) * 1.12)).astype(np.float32)


def cortina(final=False, prog_id="pulso"):
    """Regla 225: cortinas v2, con instrumentos, ritmo y motivo propios por programa (herramientas/cortinas_radio.py)."""
    archivo = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "datos", "radio", "cortinas",
                           f"{prog_id}-{'salida' if final else 'entrada'}.mp3")
    if os.path.exists(archivo):            # regla 228: instrumentos reales (herramientas/cortinas_orquesta.py)
        return leer(archivo)
    from cortinas_radio import cortina as c2
    return c2(final, prog_id)


# Despedida obligatoria (regla 219): si un guion no la trae, se agrega con el núcleo del programa.
NUCLEO = {"pulso": "las noticias que mueven el día", "eco": "la economía", "politica": "la política chilena",
          "emprende": "el emprendimiento", "tecno": "la tecnología", "mundo": "lo que pasa en el mundo",
          "ciencia": "la ciencia y el cosmos", "deportes": "el deporte", "naval": "la historia naval de Chile",
          "panoramas": "los panoramas de Chile", "vidaplena": "la alegría de vivir los sesenta y los setenta", "bolsillo": "tu bolsillo",
          "historias": "las historias que inspiran", "ciudad": "la casa y la ciudad", "mineria": "la minería y la energía",
          "marchile": "el mar de Chile", "comunidad": "la vida en comunidad"}


NUCLEO_EN = {"pulso": "the news that moves the day", "eco": "the economy", "politica": "Chilean politics", "emprende": "entrepreneurship",
             "tecno": "technology", "mundo": "the world", "ciencia": "science and the cosmos", "deportes": "sports",
             "naval": "Chile's naval history", "panoramas": "Chile's events and getaways",
             "vidaplena": "the joy of living your sixties and seventies", "bolsillo": "your money", "historias": "inspiring stories",
             "ciudad": "home and the city", "mineria": "mining and energy", "marchile": "Chile's sea",
             "comunidad": "life in community"}


_MES_ES = ["enero", "febrero", "marzo", "abril", "mayo", "junio", "julio", "agosto", "septiembre", "octubre", "noviembre", "diciembre"]
_MES_EN = ["january", "february", "march", "april", "may", "june", "july", "august", "september", "october", "november", "december"]


def revisar_hilos(g, idioma="es", ruta=None):
    """Regla 520 (Germán, 22-12-2026 03:04): si el guion toca una noticia que lleva tiempo en desarrollo (datos/hilos.json, que arma
    memoria.yml cada día), debe contarla como seguimiento, con al menos dos hitos anteriores y su fecha. Devuelve los avisos."""
    import datetime as _dt, unicodedata
    ruta = ruta or os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "datos", "hilos.json")
    try:
        H = json.load(open(ruta, encoding="utf-8")).get("hilos") or []
    except (OSError, ValueError):
        return []
    llano = lambda t: "".join(c for c in unicodedata.normalize("NFD", t.lower()) if unicodedata.category(c) != "Mn")
    texto = llano(" ".join(turno(x)[1] for x in g))
    palabras = {w[:7] for w in re.findall(r"[a-z0-9ñ]{4,}", texto)}
    avisos = []
    tocados = []
    for h in H:
        cl = set(h.get("claves") or [])
        if len(cl) >= 2 and len(cl & palabras) >= min(3, len(cl)):
            tocados.append((len(cl & palabras), len(h.get("hitos") or []), h))
    # máximo 3 por programa (los que el guion más trata), para no pasarse de los 14 a 20 minutos
    for _, _, h in sorted(tocados, key=lambda t: (-t[0], -t[1]))[:3]:
        cl = set(h.get("claves") or [])
        anteriores = h["hitos"][:-1]
        dichas = 0
        for y in anteriores:
            d = _dt.date.fromisoformat(y["fecha"])
            f = f"{_MES_EN[d.month - 1]} {d.day}" if idioma == "en" else f"{d.day} de {_MES_ES[d.month - 1]}"
            dichas += f in texto
        if dichas >= 2:
            continue
        lista = "; ".join(f"{y['fecha']}: {y['titular'][:90]} ({y.get('medio') or 'Cofrade News'})" for y in h["hitos"])
        avisos.append(f"«{h['tema'][:90]}» es una noticia en desarrollo desde el {h['desde']} ({len(h['hitos'])} hitos). Cuéntala como "
                      f"seguimiento: dónde partió, los hitos principales con su fecha dicha en palabras, dónde está hoy y qué viene. "
                      f"Hitos: {lista}. Más detalle: python3 herramientas/memoria.py cronologia \"{' '.join(sorted(cl))}\"")
    return avisos


def con_despedida(p, idioma=None):
    idioma = idioma or p.get("idioma") or IDIOMA
    g = list(p["g"])
    for a in revisar_dialogo(g):   # regla 278: el guionista ve estos avisos en su validación y los corrige antes de subir
        print(f"AVISO DIÁLOGO (regla 278) {p.get('id', '')}.{idioma}: {a}")
    try:   # regla 520: las noticias en desarrollo se cuentan con su cronología
        for a in revisar_hilos(g, idioma):
            print(f"AVISO DIÁLOGO (regla 520) {p.get('id', '')}.{idioma}: {a}")
    except Exception:  # noqa: BLE001
        pass
    if idioma == "en":
        if any("next edition" in turno(x)[1] for x in g[-6:]):
            return g
        while g and len(g) > 4 and re.search(r"see you|goodbye|this was ", turno(g[-1])[1], re.I):
            g.pop()
        nucleo = p.get("nucleo") or NUCLEO_EN.get(p["id"], "current affairs")
        return g + [
            {"q": "P", "e": "saludo", "t": "Thank you so much for joining us.", "o": ""},
            {"q": "L", "e": "saludo", "t": "Thank you! See you in our next edition!", "o": ""},
            {"q": "P", "e": "saludo", "t": f"This was {p['t']}, bringing you everything happening in {nucleo}.", "o": ""},
            {"q": "L", "e": "saludo", "t": "See you next time!", "o": ""},
            {"q": "P", "e": "saludo", "t": "See you next time!", "o": "j"}]
    if any("próxima edición" in turno(x)[1] for x in g[-6:]):
        return g
    while g and len(g) > 4 and re.search(r"hasta la próxima|nos vemos|esto fue ", turno(g[-1])[1], re.I):
        g.pop()
    nucleo = p.get("nucleo") or NUCLEO.get(p["id"], "la actualidad")
    return g + [
        {"q": "P", "e": "saludo", "t": "Muchas gracias por acompañarnos.", "o": ""},
        {"q": "L", "e": "saludo", "t": "Gracias a ti. ¡Nos vemos en una próxima edición!", "o": ""},
        {"q": "P", "e": "saludo", "t": f"Esto fue {p['t']}, para comentarte todo el acontecer {('del ' + nucleo[3:]) if nucleo.startswith('el ') else 'de ' + nucleo}.", "o": ""},
        {"q": "L", "e": "saludo", "t": "¡Hasta la próxima!", "o": ""},
        {"q": "P", "e": "saludo", "t": "¡Hasta la próxima!", "o": "j"}]


# ---------- Regla 279: sonido de estudio (solo con RADIO_POST=1)
def _filtro(a, filtro):
    """Pasa un trozo de audio por un filtro de ffmpeg y lo devuelve del mismo largo."""
    r = subprocess.run(["ffmpeg", "-v", "error", "-f", "f32le", "-ar", str(SR), "-ac", "1", "-i", "-", "-af", filtro,
                        "-f", "f32le", "-ar", str(SR), "-ac", "1", "-"], input=np.asarray(a, np.float32).tobytes(),
                       capture_output=True, check=True)
    b = np.frombuffer(r.stdout, dtype=np.float32).copy()
    return np.pad(b, (0, max(0, len(a) - len(b))))[:len(a)]


def sonrisa(a):
    """Voz sonriente: al sonreír los labios se estiran y suben un poco el tono y los formantes (Tartter 1980; Lasarcyk y
    Trouvain 2008). Se sube todo un 2 % y se devuelve la duración: la frase dura lo mismo, pero suena con la sonrisa puesta."""
    if len(a) < int(0.1 * SR):
        return a
    return _filtro(a, f"asetrate={int(SR * 1.02)},aresample={SR},atempo={1 / 1.02:.5f}")


def dulce(a, sonreir=True, filtro=None, sube=1.01):
    """Regla 303: timbre dulce y sonrisa leve para la conductora, devolviendo la frase a su misma energía (no más bajo).
    Regla 304: con filtro=FILTRO_LORENZO y sube=1.006 pule a Lorenzo con el mismo método."""
    if len(a) < int(0.1 * SR):
        return a
    f = (f"asetrate={int(SR * sube)},aresample={SR},atempo={1 / sube:.5f}," if sonreir else "") + (filtro or FILTRO_DULCE)
    b = _filtro(a, f)
    ra, rb = float(np.sqrt(np.mean(np.square(a)))), float(np.sqrt(np.mean(np.square(b))))
    return (b * (ra / rb)).astype(np.float32) if rb > 1e-6 else a


def _filtro_libre(a, filtro):
    r = subprocess.run(["ffmpeg", "-v", "error", "-f", "f32le", "-ar", str(SR), "-ac", "1", "-i", "-", "-af", filtro,
                        "-f", "f32le", "-ar", str(SR), "-ac", "1", "-"], input=np.asarray(a, np.float32).tobytes(),
                       capture_output=True, check=True)
    return np.frombuffer(r.stdout, dtype=np.float32).copy()


def _cruzar(x, y, n):
    n = min(n, len(x), len(y))
    if n <= 0:
        return np.concatenate([x, y])
    w = np.linspace(0, 1, n, dtype=np.float32)
    return np.concatenate([x[:-n], x[-n:] * (1 - w) + y[:n] * w, y[n:]]).astype(np.float32)


def cierre_suave(a, dur=0.22):
    """Regla 311: la última sílaba se deja caer (menos brillo y menos nivel de a poco, y un fundido más largo)."""
    a = np.asarray(a, dtype=np.float32).copy()
    n = min(int(dur * SR), len(a) // 3)
    if n < int(0.04 * SR):
        return a
    cola = a[-n:]
    lp, y, k = np.empty(n, np.float32), 0.0, 0.25   # filtro de un polo (~1,4 kHz a 24 kHz): la versión sin agudos
    for i in range(n):
        y += k * (float(cola[i]) - y)
        lp[i] = y
    w = (0.5 - 0.5 * np.cos(np.linspace(0, np.pi, n))).astype(np.float32)
    a[-n:] = ((1 - 0.7 * w) * cola + 0.7 * w * lp) * (1 - 0.35 * w)
    return suavizar(a, ent=0, sal=0.12)


def arranque(a):
    """Regla 307: tras una pausa se retoma de a poco (0,18 s al 90 % y 0,18 s al 96 % de velocidad, luego normal)."""
    n1, n2, x = int(0.18 * SR), int(0.36 * SR), int(0.008 * SR)
    if len(a) < int(0.9 * SR):
        return a
    try:
        h1 = _filtro_libre(a[:n1 + x], "atempo=0.90")
        h2 = _filtro_libre(a[n1:n2 + x], "atempo=0.96")
    except Exception:  # noqa: BLE001 — si ffmpeg falla, la frase queda como estaba
        return a
    return _cruzar(_cruzar(h1, h2, x), a[n2:], x)


def aliento(rnd, dur=None):
    """Una inspiración corta y suave por la boca, antes de hablar: ruido con la forma del tracto abierto (energía entre 500 y
    3.000 Hz), que sube rápido y se apaga. Bajito, como en un podcast bien editado: se siente, no se escucha."""
    dur = dur or rnd.uniform(0.20, 0.30)
    n = int(dur * SR)
    x = np.random.default_rng(rnd.randint(0, 2 ** 31)).standard_normal(n)
    f = np.fft.rfftfreq(n, 1 / SR)
    forma = (np.exp(-((f - 1500) / 850) ** 2) + 0.6 * np.exp(-((f - 2700) / 1000) ** 2) + 0.3 * np.exp(-((f - 700) / 350) ** 2)) * (f > 250)
    x = np.fft.irfft(np.fft.rfft(x) * forma, n)
    t = np.linspace(0, 1, n)
    x *= np.where(t < 0.55, np.sin(np.pi / 2 * t / 0.55) ** 2, np.clip(np.cos(np.pi / 2 * (t - 0.55) / 0.45), 0, 1) ** 1.6)
    return (x / (np.max(np.abs(x)) or 1.0) * rnd.uniform(0.022, 0.034)).astype(np.float32)


def _convolver(a, ir, bloque=1 << 16):
    """Convolución por bloques (FFT, suma con traslape) para no gastar memoria en programas de 15 minutos."""
    n = bloque + len(ir) - 1
    N = 1 << (n - 1).bit_length()
    H = np.fft.rfft(ir, N)
    out = np.zeros(len(a) + len(ir) - 1, dtype=np.float32)
    for i in range(0, len(a), bloque):
        y = np.fft.irfft(np.fft.rfft(a[i:i + bloque], N) * H, N)[: min(bloque, len(a) - i) + len(ir) - 1]
        out[i:i + len(y)] += y.astype(np.float32)
    return out[:len(a)]


def sala(semilla):
    """Respuesta de una sala chica y tratada (estudio de radio): 4 ms de retardo y una cola de unos 0,3 s que se apaga
    oscureciéndose. Cada canal con su propia semilla, para que el estéreo respire."""
    rng = np.random.default_rng(semilla)
    n = int(0.32 * SR)
    t = np.arange(n) / SR
    ir = rng.standard_normal(n) * np.exp(-t / 0.045)
    ir[: int(0.004 * SR)] = 0
    for k in range(1, n):            # se va oscureciendo: paso bajo de un polo que se cierra con el tiempo
        c = 0.25 + 0.6 * t[k] / t[-1]
        ir[k] = (1 - c) * ir[k] + c * ir[k - 1]
    return (ir / np.sqrt((ir ** 2).sum())).astype(np.float32)


def ambiente(n, semilla, nivel=0.0005):
    """Ruido de sala casi inaudible (pardo, grave): entre frases nunca hay silencio digital absoluto, que es lo que más
    delata a una voz sintética pegada a otra."""
    x = np.cumsum(np.random.default_rng(semilla).standard_normal(n)).astype(np.float32)
    x -= np.convolve(x, np.ones(2400, dtype=np.float32) / 2400, mode="same")
    return x / (np.std(x) or 1.0) * nivel


PANEO = {"P": (1.0, 0.78), "L": (0.78, 1.0)}    # conductora un poco a la izquierda, Lorenzo un poco a la derecha


def programa(p, salida, tmp, semilla=7, idioma=None):
    global conductora_actual, RITMO
    conductora_actual = conductora(p.get("id"))   # regla 252: Paloma o Emma según el programa
    fijar_idioma(idioma or p.get("idioma", "es"))
    renombrar(p, IDIOMA)   # regla 645: «Vida Plena 60+» ahora es «¡Sé-tantos! Felices y Plenos»
    rnd = random.Random(f"{p['id']}-{IDIOMA}-{semilla}")
    p["g"] = con_conductora(con_despedida(p, IDIOMA), conductora_actual)
    p["g"] = puentes_suaves(p["g"], IDIOMA, f"{p['id']}-{IDIOMA}-{semilla}")
    if DIALOGO:   # regla 278: reacciones e interrupciones al cierre de frase, sin tocar el contenido
        p["g"] = dialogo_vivo(p["g"], IDIOMA, f"{p['id']}-{IDIOMA}-{semilla}")
    if PROSODIA:
        # Regla 397: el punto menos de prisa de la regla 395 se devuelve en los guiones más largos (sobre unas 3.350 palabras en
        # español o 3.100 en inglés), porque con él pasaban de 20 minutos (Vida Plena del 17-12: 20:07 aun con las pausas al 40 %).
        palabras = sum(len(str(turno(x)[1]).split()) for x in p["g"])
        if palabras > (3350 if IDIOMA == "es" else 3100):
            RITMO = {q: v + 1 for q, v in RITMO.items()}
            print(f"regla 397: {palabras} palabras; ritmo +1 para no pasar de 20 minutos")
    previo_r = {}   # regla 734: velocidad del turno anterior de cada voz
    T = []   # turnos: dict(q, op, audios, pausas, fs)
    for k, x in enumerate(p["g"]):
        quien, texto, op = turno(x)
        if quien not in VOCES:
            raise ValueError(f"{p['id']}: locutor desconocido {quien!r}")
        emma_es = IDIOMA == "es" and quien == "P" and conductora_actual == "Emma"   # regla 255
        rie = bool(RISAS.search(texto))   # regla 279: donde el guion se ríe, la voz sonríe (la risa escrita no se lee)
        cifras = len(re.findall(r"\d+(?:[.,]\d+)?", texto)) >= 2 and len(texto) > 90
        if DIALOGO:
            texto = pulir_puntuacion(texto, IDIOMA)   # regla 278: comas donde la voz debe respirar
        texto = natural(hablar(pronunciar(texto, "es", nombres=not emma_es)), "es") if IDIOMA == "es" else natural(pronunciar(texto, "en"), "en")
        ritmo = RITMO[quien] + rnd.randint(-2, 2) + ((3 if ACENTO else 6) if op == "b" or len(texto) < 30 else 0)
        animo = k < 6 or (x.get("e") if isinstance(x, dict) else "") == "saludo" or ("!" in texto and len(frases(texto)) <= 2)
        if animo:
            ritmo = min(ritmo + 5, RITMO[quien] + (5 if ACENTO else 8))     # regla 231: la introducción con más vida, no lenta (con tope)
        if DULCE and quien == "P":
            ritmo -= 2                                   # regla 303: la conductora sin prisa
        if LORENZO_FLUIDO and quien == "L" and op != "b":
            ritmo += 1                                   # regla 304 y 409: Lorenzo con su entonación, 2 puntos más ágil (antes -1)
        tono = TONO_VOZ.get(VOCES.get(quien), 0) if quien == "P" else 0   # regla 405: Emma +3 Hz, Catalina +6 Hz
        if PAREJO and op != "b":   # regla 734: la misma voz no salta de velocidad entre un turno y el siguiente (las cifras siguen más lentas y los «ajá» rápidos, regla 279)
            ritmo = ritmo_parejo(ritmo, previo_r.get(quien), RITMO[quien])
            previo_r[quien] = ritmo
        if POST:   # regla 279: las cifras se dicen un poco más lento; las réplicas, rápidas y de tono plano (Ward)
            if cifras and op != "b":
                ritmo -= 3
            if op == "b":
                ritmo, tono, animo = RITMO[quien] + (7 if ACENTO else 10), tono - 3, False
            elif rie:
                tono += 3
        au, pa, fs, pal = hablar_turno(texto, quien, ritmo, os.path.join(tmp, f"{p['id']}-{k:03d}"), rnd, animo, tono)
        if POST and rie:
            au = [sonrisa(a) for a in au]
        if DULCE and quien == "P":
            au = [dulce(a, sonreir=not (POST and rie)) for a in au]   # regla 303
        if LORENZO_FLUIDO and quien == "L":
            au = [dulce(a, sonreir=not (POST and rie), filtro=FILTRO_LORENZO, sube=1.006) for a in au]   # regla 304
        if FLUIDEZ and _mejora(quien) and op != "b":
            au = [arranque(a) for a in au]   # regla 307
        if CIERRE and _mejora(quien):
            au = [cierre_suave(a) for a in au]   # regla 311: cada frase y cada palabra suelta se apagan suave
        T.append({"q": quien, "op": op, "a": au, "p": pa, "fs": fs, "ini": 0.0, "dentro": None, "pal": pal,
                  "e": (x.get("e", "") if isinstance(x, dict) else "")})

    if PROSODIA and T:
        # Regla 395: las pausas de persona alargan el programa cerca de 6 %. Germán fijó un máximo de 20 minutos (regla 262): si el
        # programa completo iría a pasar de 19:30, las pausas entre frases se acortan en la misma proporción (nunca bajo 0,06 s ni a
        # menos de la mitad), sin tocar la voz ni los respiros de inicio. Así se ajusta solo, sin pedir guiones más cortos.
        voz_s = sum(len(a) / SR for t in T for a in t["a"])
        pz = sum(sum(t["p"]) for t in T)
        estimado = voz_s + pz + 0.35 * len(T) + 30
        if pz > 0 and estimado > 1080:   # la estimación queda unos 70 s bajo el largo real (entrada, salida y cortinas): 1080 ≈ 19:10
            f = max(0.4, (1080 - (estimado - pz)) / pz)
            for t in T:
                t["p"] = [max(0.06, x * f) for x in t["p"]]
            ESTAD["pausas_ajustadas"] = round(f, 2)
            print(f"regla 395: programa estimado en {estimado:.0f} s; pausas entre frases al {f:.0%} para no pasar de 20 minutos")

    # Reacciones cortas («b»): Germán (11-12): «las interrupciones siempre deben aplicarse al final de una frase y no en la
    # mitad». Por eso la reacción cae en la pausa entre dos frases del otro, que se alarga lo justo para que quepa.
    for k, t in enumerate(T):
        if t["op"] != "b":
            continue
        dueno = next((j for j in range(k - 1, -1, -1) if T[j]["op"] != "b"), None)
        if dueno is None or len(T[dueno]["fs"]) < 3:
            t["op"] = "r"          # turno corto: la reacción llega justo cuando el otro cierra su frase
            continue
        d = T[dueno]
        usados = {T[j]["dentro"] for j in range(len(T)) if T[j]["dentro"] is not None and j != k}
        libres = [i for i in range(len(d["p"])) if i not in usados and not d["fs"][i].endswith("?")] or list(range(len(d["p"])))
        i = min(libres, key=lambda i: abs(i - (len(d["p"]) - 1) / 2))
        lb = len(unir(t["a"], t["p"])) / SR
        # Regla 279 (Ward): el que habla no se detiene a esperar el «ajá»; sigue y lo pisa apenas, como en una charla real.
        d["p"][i] = max(d["p"][i], (lb + 0.22) if LIMPIOS else (0.10 + 0.55 * lb) if POST else lb + 0.16)   # regla 344: cabe entero en la pausa
        t["dentro"], t["dueno"] = i, dueno

    intro = cortina(False, p["id"])
    fin_prev, ult = len(intro) / SR - 1.7, None    # la primera voz entra con el acorde final de la cortina
    for k, t in enumerate(T):
        if t["op"] == "b":
            continue
        d = largo(t["a"], t["p"])
        if t["op"] == "j" and ult is not None:          # juntos: los dos dicen lo mismo a la vez (despedida)
            ini = T[ult]["ini"]
        elif t["op"] == "r" and ult is not None:
            ini = fin_prev + rnd.uniform(0.02, 0.07) - (0.11 if COLA else 0)
        elif t["op"] == "i" and ult is not None:        # interrumpe solo al cierre de la frase: pisa la última sílaba
            ini = fin_prev - (rnd.uniform(0.04, 0.09) if LIMPIOS else rnd.uniform(0.10, 0.22) if DIALOGO else 0.14) - (0.11 if COLA else 0)
        elif DIALOGO and ult is not None:               # regla 278: silencios que cambian según la charla
            ini = fin_prev + pausa_entre(T[ult]["fs"], T[ult].get("e"), t.get("e"), rnd) - (0.11 if COLA else 0)
        else:
            ini = fin_prev + (rnd.uniform(0.12, 0.24) if T[ult]["fs"][-1].endswith("?") else rnd.uniform(0.05, 0.16)) if ult is not None else fin_prev
        t["ini"] = max(0.0, ini)
        fin_prev, ult = max(fin_prev, t["ini"] + d), k
    for t in T:
        if t["op"] == "b":
            d = T[t["dueno"]]
            antes = sum(len(a) for a in d["a"][:t["dentro"] + 1]) / SR + sum(d["p"][:t["dentro"]])
            t["ini"] = d["ini"] + antes + (rnd.uniform(0.04, 0.09) if LIMPIOS else rnd.uniform(0.05, 0.12) - (0.12 if COLA else 0) if POST else 0.06)

    salida_c = cortina(True, p["id"])
    # Regla 232 (Germán, 11-12, 18:39): la cortina de cierre no puede entrar «muy fuerte de golpe encima de la voz»; debe
    # empezar «suavemente, sutilmente, de menos a más» mientras se despiden, «como quien va avisando que el programa se
    # está terminando», y subir cuando terminan. Entra bajo la despedida (desde «Muchas gracias por acompañarnos»), muy
    # baja y creciendo poco a poco; al callar las voces sube en 2 segundos a su volumen pleno.
    k_desp = next((k for k in range(len(T) - 1, max(-1, len(T) - 9), -1)
                   if re.search(r"gracias por acompañarnos|thank you so much for joining", " ".join(T[k]["fs"]), re.I)), max(0, len(T) - 5))
    lsal = len(salida_c) / SR
    ini_sal = max(T[k_desp]["ini"], fin_prev + 5.0 - lsal)      # al menos 5 s de música plena al final
    ini_sal = min(ini_sal, fin_prev + 0.35)
    tt = np.arange(len(salida_c)) / SR + ini_sal
    bajo = 0.05 + 0.10 * np.clip((tt - ini_sal) / max(0.5, fin_prev - ini_sal), 0, 1)       # 0,05 → 0,15 bajo la voz
    sube = np.clip((tt - fin_prev) / 2.0, 0, 1)                                              # y luego a 0,6 en 2 s
    gan_sal = (bajo + (0.6 - bajo) * (sube * sube * (3 - 2 * sube))).astype(np.float32)
    total = ini_sal + lsal + 0.3
    n_tot = int(total * SR) + SR
    A = []
    for k, t in enumerate(T):
        a = unir(t["a"], t["p"])
        if t["op"] == "b":
            a = a * (GANANCIA_REACCION * 0.75 if POST else GANANCIA_REACCION)   # regla 279: el «ajá» va más bajito
        A.append(a)
    if POST:   # regla 279: quien suelta el turno baja la voz mientras lo pisan (nadie sigue a todo volumen encima del otro)
        prev = None
        for k, t in enumerate(T):
            if t["op"] == "b":
                continue
            if t["op"] == "i" and prev is not None:
                fin_p = T[prev]["ini"] + len(A[prev]) / SR
                sol = fin_p - t["ini"]
                if sol > 0.02:
                    m = min(len(A[prev]), int(sol * SR))
                    rampa = np.minimum(1.0, np.arange(m) / max(1, int(0.06 * SR)))
                    A[prev] = A[prev].copy()
                    A[prev][-m:] *= (1 - 0.45 * rampa).astype(np.float32)
            prev = k
    voz = {q: np.zeros(n_tot, dtype=np.float32) for q in ("P", "L")}
    for k, t in enumerate(T):
        s = int(t["ini"] * SR)
        voz[t["q"]][s:s + len(A[k])] += A[k][: max(0, n_tot - s)]
    if POST:   # regla 279: una respiración suave antes de los turnos largos, a veces antes de una frase larga
        for k, t in enumerate(T):
            if t["op"] in ("b", "j") or k < 2:
                continue
            if len(t["fs"]) >= 2 and rnd.random() < 0.55:
                b = aliento(rnd)
                s = int((t["ini"] + (CABEZA_S if COLA else 0) - 0.03) * SR) - len(b)
                if s > 0:
                    voz[t["q"]][s:s + len(b)] += b
            pos = t["ini"]
            for i, (a, f) in enumerate(zip(t["a"][:-1], t["fs"][:-1])):
                pos += len(a) / SR + t["p"][i]
                if (len(t["fs"][i + 1]) > 90 and t["p"][i] >= 0.12 and rnd.random() < 0.3) or (PROSODIA and t["p"][i] >= 0.36):   # regla 395
                    b = aliento(rnd, rnd.uniform(0.16, 0.22))
                    s = int((pos + (CABEZA_S if COLA else 0) - 0.02) * SR) - len(b)
                    if s > 0:
                        voz[t["q"]][s:s + len(b)] += b * 0.8
    canales = 2 if POST else 1
    if POST:
        ini_v = int(max(0.0, (T[0]["ini"] if T else 0.0) - 0.5) * SR)
        fin_v = int(min(total, fin_prev + 0.5) * SR)
        mezcla = np.zeros((2, n_tot), dtype=np.float32)
        for c in range(2):
            seca = voz["P"] * PANEO["P"][c] + voz["L"] * PANEO["L"][c]
            mojada = _convolver(seca, sala(11 + c))
            mezcla[c] = seca + (0.11 if ACENTO else 0.085) * mojada   # regla 309: colas naturales
            mezcla[c, ini_v:fin_v] += ambiente(fin_v - ini_v, 70 + c)
            mezcla[c, :len(intro)] += intro * 0.6
            s = int(ini_sal * SR)
            mezcla[c, s:s + len(salida_c)] += salida_c * gan_sal
        mezcla = mezcla.T.reshape(-1)          # intercalado L, R para ffmpeg
        filtro = ("highpass=f=70,deesser=i=0.35," + ("acompressor=threshold=-22dB:ratio=1.9:attack=25:release=320:makeup=1.4,"
                  if ACENTO else "acompressor=threshold=-22dB:ratio=2.2:attack=12:release=200:makeup=1.5,") +
                  "equalizer=f=3200:t=q:w=1.3:g=1.2,loudnorm=I=-16:TP=-1.5:LRA=11")
        bitrate = "112k"
    else:
        mezcla = voz["P"] + voz["L"]
        mezcla[:len(intro)] += intro * 0.6
        s = int(ini_sal * SR)
        mezcla[s:s + len(salida_c)] += salida_c * gan_sal
        filtro, bitrate = "loudnorm=I=-16:TP=-1.5:LRA=11", "96k"
    pico = float(np.max(np.abs(mezcla))) or 1.0
    mezcla = (mezcla / max(pico, 1.0)).astype(np.float32)
    crudo = os.path.join(tmp, f"{p['id']}.f32")
    mezcla.tofile(crudo)
    nombre = f"{p['id']}.{IDIOMA}" if p.get("idioma") else p["id"]
    final = os.path.join(salida, f"{nombre}.mp3")
    parcial = final + ".parcial.mp3"
    # Regla 406: red final del tope de 20 minutos (regla 262). Si aun con las pausas al mínimo (regla 395) el programa pasa de
    # 19:50 (Ciudad en inglés del 18-12: 1217 s), se acelera todo parejo lo justo (máximo 5 %, inaudible) para quedar en 19:45.
    vel = velocidad_tope(len(mezcla) / SR / canales)
    if vel > 1:
        filtro = f"atempo={vel:.4f}," + filtro
        ESTAD["acelerado"] = round(vel, 4)
        print(f"regla 406: {len(mezcla) / SR / canales:.0f} s; se acelera {vel:.3f} para no pasar de 20 minutos")
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "f32le", "-ar", str(SR), "-ac", str(canales), "-i", crudo,
                    "-af", filtro, "-ar", "44100", "-ac", str(canales), "-b:a", bitrate, parcial], check=True)
    os.replace(parcial, final)
    p = dict(p, g=[sin_risas(x) for x in p["g"]])   # regla 734: «(risas)» hace sonreír a la voz, pero no se muestra
    return {"id": p["id"], "idioma": IDIOMA, "voces": VOCES, "conductora": conductora_actual, "t": TITULO_FIJO.get(p["id"], {}).get(IDIOMA, p["t"]), "k": p.get("k", ""), "h": HORA_FIJA.get(p["id"], p.get("h", "")), "b": p.get("b", ""),
            "seg": round(len(mezcla) / SR / canales / vel, 2), "turnos": len(T), "marcas": [round(t["ini"] / vel, 2) for t in T],
            "g": [{"q": t["q"], "e": (x.get("e", "") if isinstance(x, dict) else ""), "t": turno(x)[1], "o": t["op"]}
                  for t, x in zip(T, p["g"])], "f": p.get("f", []),
            "w": [palabras_turno(t, turno(x)[1], vel) for t, x in zip(T, p["g"])]}


def velocidad_tope(seg, tope=1210.0, meta=1205.0, maximo=1.05, techo=1.10, limite=1215.0, emergencia=1.15):
    """Regla 406: 1 si el programa cabe en 19:50; si no, cuánto acelerarlo (atempo) para dejarlo en 19:45, con tope de 5 %.
    Regla 424: si aun con 5 % pasaría de 19:55 (guion muy largo, p. ej. 1261 s → 1201 s), se acelera lo justo para quedar en 19:50,
    hasta un techo de 10 %, porque pasar de 20 minutos deja el Auditor de audios en rojo todo el día.
    Regla 602: si aun con el 10 % pasaría de 19:55 (Ciudad en inglés del 26-12: 1337 s → 1215,6 s, rojo), se acelera lo justo para
    quedar en 19:50 hasta un techo de emergencia de 15 % (atempo sigue sonando natural a ese ritmo).
    Regla 604 (Germán, 26-12, regla 603): un podcast puede pasar de 20 minutos con holgura máxima de 20 s (tope 20:20 = 1220 s), para no
    acelerar tanto la voz. Por eso los umbrales son 20:10 sin acelerar, meta 20:05 y límite 20:15 (5 s de resguardo bajo 20:20)."""
    if seg <= tope:
        return 1.0
    v = min(maximo, seg / meta)
    if seg / v <= limite:
        return v
    v = min(techo, seg / tope)
    return v if seg / v <= limite else min(emergencia, seg / tope)


def palabras_turno(t, texto, vel=1.0):
    """Regla 233 (Germán, 11-12, 18:42): para ir marcando en pantalla, con fondo dorado transparente, la palabra que el
    locutor va diciendo. → [[segundo desde el inicio del turno, índice de la palabra en texto.split()], ...]"""
    lista, pos = [], 0.0
    for j, a in enumerate(t["a"]):
        if j:
            pos += t["p"][j - 1]
        pal = t.get("pal") or []
        for s, w in (pal[j] if j < len(pal) else []):
            lista.append((pos + s, w))
        pos += len(a) / SR
    if not lista:
        return []
    idx = alinear([w for _, w in lista], texto)
    out = []
    for (s, _), i in zip(lista, idx):
        if not out or out[-1][1] != i:
            out.append([round(s / vel, 2), i])   # regla 406: si el programa se aceleró, las marcas también
    return out


def repetidas_entre_programas(progs):
    """Regla 749 (02-01-2027, mejora continua): el 30-12, 31-12 y 01-01 el defecto más repetido de los diálogos fueron las
    frases iguales en dos o más programas del mismo día (66 en tres días: «Hoy es viernes 1 de enero de 2027» en 4 programas,
    «Esa cuenta la hicimos en Cofrade News» en 3). El oyente que escucha varios programas oye el mismo molde. Se mide con la
    vara del evaluador nocturno (frases de 7 palabras o más) y se avisa al guionista por programa. Solo avisa."""
    try:
        from evaluar_dialogos import frases_largas
    except Exception:   # noqa: BLE001 — el aviso nunca impide grabar
        return {}
    donde = {}
    for p in progs:
        if p.get("idioma", "es") != "es":
            continue
        for x in p.get("g") or []:
            if isinstance(x, dict):
                for fr in frases_largas(x.get("t", "")):
                    donde.setdefault(fr, set()).add(p.get("id"))
    salida = {}
    for fr, ids in donde.items():
        if len(ids) > 1:
            for i in ids:
                salida.setdefault(i, []).append(fr)
    return {i: sorted(v) for i, v in salida.items()}


def main():
    a = argparse.ArgumentParser()
    a.add_argument("guion", help="archivo de guiones (lista) o carpeta datos/radio/AAAA-MM-DD con <id>.<idioma>.json")
    a.add_argument("--salida", required=True)
    a.add_argument("--solo", help="ids separados por coma")
    a.add_argument("--hasta", type=int, help="solo los primeros N turnos (muestras)")
    a.add_argument("--idioma", choices=["es", "en"], help="solo ese idioma")
    o = a.parse_args()
    if os.path.isdir(o.guion):          # regla 224: un archivo por programa e idioma
        progs = []
        for n in sorted(os.listdir(o.guion)):
            if n.endswith(".json") and n.count(".") == 2:
                p = json.load(open(os.path.join(o.guion, n), encoding="utf-8"))
                p["id"], p["idioma"] = n.split(".")[0], n.split(".")[1]
                progs.append(p)
    else:
        progs = json.load(open(o.guion, encoding="utf-8"))
    for pid, frs in sorted(repetidas_entre_programas(progs).items()):   # regla 749
        print(f"AVISO DIÁLOGO (regla 749) {pid}.es: {len(frs)} frases iguales a las de otro programa de hoy (ej.: «{frs[0][:70]}»); "
              f"dilo con otras palabras o deja la fecha y el cierre para el Pulso")
    if o.idioma:
        progs = [p for p in progs if p.get("idioma", "es") == o.idioma]
    if o.hasta:
        for p in progs:
            p["g"] = p["g"][:o.hasta]
    if o.solo:
        progs = [p for p in progs if p["id"] in o.solo.split(",")]
    os.makedirs(o.salida, exist_ok=True)
    hechos, fallas = [], []
    with tempfile.TemporaryDirectory() as tmp:
        for p in progs:
            try:
                hechos.append(programa(p, o.salida, tmp))
                if p.get("idioma"):   # ficha del episodio para el sitio (marcas, guion, fuentes)
                    if os.path.isdir(o.guion):
                        hechos[-1]["fecha"] = os.path.basename(o.guion.rstrip("/"))
                    json.dump(hechos[-1], open(os.path.join(o.salida, f"{p['id']}.{p['idioma']}.json"), "w", encoding="utf-8"), ensure_ascii=False)
                print(f"OK {p['id']}.{p.get('idioma', 'es')}: {hechos[-1]['seg']} s · turnos enteros {ESTAD['entero']}, frase a frase {ESTAD['frases']}, con ánimo {ESTAD.get('animo', 0)}, frases cortas de Emma con ancla {ESTAD.get('ancla', 0)}, palabras sueltas de Emma acompañadas {ESTAD.get('emma_sola', 0)}")
            except Exception as ex:  # noqa: BLE001 — un programa caído no bota a los demás
                fallas.append(p["id"])
                print(f"FALLÓ {p['id']}: {ex}")
    fecha = os.path.basename(o.guion.rstrip("/")).replace("guiones-", "").replace(".json", "")
    json.dump({"fecha": fecha, "voces": VOCES, "motor": MOTOR, "programas": hechos, "fallas": fallas},
              open(os.path.join(o.salida, "indice.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    return 1 if not hechos else 0


if __name__ == "__main__":
    sys.exit(main())
