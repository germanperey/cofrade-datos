"""Paisaje grande bajo cada atracción (en su posición real): volcanes, lagos, bosques, desiertos, playas, glaciares..."""
import math, random


def volcan(x, y, R, uid, activo=False):
    w, h = R.uniform(120, 150), R.uniform(80, 100)
    return (f'<g class="es-volcan"><path d="M{x - w / 2:.0f} {y + h * .45:.0f}L{x - w * .09:.0f} {y - h * .55:.0f}h{w * .18:.0f}L{x + w / 2:.0f} {y + h * .45:.0f}Z" fill="url(#esV-{uid})"/>'
            f'<path d="M{x - w * .09:.0f} {y - h * .55:.0f}h{w * .18:.0f}l{w * .1:.0f} {h * .22:.0f}c-{w * .06:.0f} {h * .06:.0f}-{w * .1:.0f}-{h * .04:.0f}-{w * .15:.0f} {h * .03:.0f}s-{w * .1:.0f}-{h * .06:.0f}-{w * .14:.0f} {h * .02:.0f}c-{w * .04:.0f}-{h * .05:.0f}-{w * .06:.0f}-{h * .05:.0f}-{w * .09:.0f}-{h * .05:.0f}Z" fill="#FFF"/>'
            + (f'<g class="es-humo"><circle cx="{x:.0f}" cy="{y - h * .66:.0f}" r="7" fill="#DADFE6"/><circle cx="{x + 9:.0f}" cy="{y - h * .8:.0f}" r="9" fill="#E6E9EE"/><circle cx="{x + 21:.0f}" cy="{y - h * .92:.0f}" r="11" fill="#EEF0F3"/></g>' if activo else '') + '</g>')


def lago(x, y, R, uid):
    rx, ry = R.uniform(62, 80), R.uniform(30, 40)
    pts = []
    for k in range(10):
        a = 2 * math.pi * k / 10
        f = R.uniform(.82, 1.12)
        pts.append((x + math.cos(a) * rx * f, y + math.sin(a) * ry * f))
    d = "M" + " ".join(f"{px:.0f} {py:.0f}" for px, py in pts[:1]) + "".join(f"Q{pts[k][0]:.0f} {pts[k][1]:.0f} {(pts[k][0] + pts[(k + 1) % 10][0]) / 2:.0f} {(pts[k][1] + pts[(k + 1) % 10][1]) / 2:.0f}" for k in range(10)) + "Z"
    return (f'<g class="es-lago"><path d="{d}" fill="url(#esL-{uid})" stroke="#FFF" stroke-width="3" stroke-opacity=".7"/>'
            f'<path d="M{x - rx * .4:.0f} {y - 4:.0f}q8-5 16 0t16 0M{x - rx * .1:.0f} {y + 9:.0f}q7-4 14 0t14 0" class="tm-ola" stroke="#E6F4FB"/></g>')


def bosque(x, y, R, uid):
    o = []
    for _ in range(9):
        tx, ty = x + R.uniform(-60, 60), y + R.uniform(-30, 30)
        s = R.uniform(.8, 1.3); c = R.choice(["#2F6B3E", "#3E8E5A", "#2F7A4B", "#4E8F5A"])
        o.append(f'<path d="M{tx:.0f} {ty - 22 * s:.0f}l{9 * s:.0f} {20 * s:.0f}h-{18 * s:.0f}z" fill="{c}"/><path d="M{tx:.0f} {ty - 2:.0f}v{6 * s:.0f}" stroke="#6B4A2E" stroke-width="2"/>')
    return '<g class="es-bosque">' + "".join(sorted(o, key=lambda t: t)) + "</g>"


def desierto(x, y, R, uid):
    o = []
    for k in range(3):
        dx, dy = x + R.uniform(-60, 40), y + R.uniform(-20, 30)
        w = R.uniform(70, 110)
        o.append(f'<path d="M{dx:.0f} {dy:.0f}q{w * .35:.0f}-{w * .3:.0f} {w * .6:.0f}-{w * .05:.0f}t{w * .4:.0f} {w * .04:.0f}v8h-{w:.0f}z" fill="#E7B877" opacity=".85"/><path d="M{dx + w * .1:.0f} {dy - 3:.0f}q{w * .25:.0f}-{w * .2:.0f} {w * .45:.0f}-{w * .05:.0f}" stroke="#F3D3A4" stroke-width="1.6" fill="none"/>')
    return '<g class="es-desierto">' + "".join(o) + "</g>"


def playa(x, y, R, uid):
    return (f'<g class="es-playa"><path d="M{x - 70:.0f} {y + 10:.0f}q70-30 140 0v14q-70-22-140 0z" fill="#F1DCA7"/>'
            f'<path d="M{x - 70:.0f} {y + 24:.0f}q70-22 140 0" stroke="#FFF" stroke-width="2.4" fill="none" opacity=".8"/></g>')


def glaciar(x, y, R, uid):
    return (f'<g class="es-glaciar"><path d="M{x - 80:.0f} {y + 30:.0f}l30-60 18 26 22-46 22 40 14-18 34 58z" fill="#CFE8F6"/>'
            f'<path d="M{x - 50:.0f} {y - 30:.0f}l10 40M{x - 10:.0f} {y - 50:.0f}l8 70M{x + 34:.0f} {y - 10:.0f}l12 40" stroke="#9CCBE6" stroke-width="2"/></g>')


def cerro(x, y, R, uid):
    w = R.uniform(110, 140)
    return (f'<g class="es-cerro"><path d="M{x - w / 2:.0f} {y + 26:.0f}C{x - w / 4:.0f} {y - 36:.0f} {x + w / 4:.0f} {y - 36:.0f} {x + w / 2:.0f} {y + 26:.0f}Z" fill="#9BC47A"/>'
            f'<path d="M{x - w / 4:.0f} {y + 2:.0f}C{x - w / 10:.0f} {y - 18:.0f} {x + w / 10:.0f} {y - 18:.0f} {x + w / 4:.0f} {y + 2:.0f}" stroke="#B8D69B" stroke-width="3" fill="none"/></g>')


def moais(x, y, R, uid):
    o = []
    for k in range(5):
        mx = x - 44 + k * 22
        o.append(f'<path d="M{mx - 6} {y + 24}v-22c0-8 3-12 6-12s6 4 6 12v8l-3 4v10z" fill="#7D756C"/><path d="M{mx - 4} {y}h8" stroke="#4F4A44" stroke-width="1.6"/>')
    return f'<g class="es-moai"><rect x="{x - 58}" y="{y + 22}" width="116" height="7" rx="3" fill="#A89F93"/>' + "".join(o) + "</g>"


def termas(x, y, R, uid):
    return (f'<g class="es-termas"><ellipse cx="{x:.0f}" cy="{y + 12:.0f}" rx="44" ry="16" fill="#7FD3E3"/>' +
            "".join(f'<path class="es-vapor" d="M{x + d_:.0f} {y + 2:.0f}c-6-8 6-12 0-20" stroke="#E6E9EE" stroke-width="4" fill="none" stroke-linecap="round"/>' for d_ in (-20, 0, 20)) + "</g>")


ESCENA = {"volcan": volcan, "lago": lago, "bosque": bosque, "parque": bosque, "desierto": desierto, "playa": playa,
          "glaciar": glaciar, "cerro": cerro, "mirador": cerro, "moai": moais, "termas": termas}

DEFS = ('<linearGradient id="esV-{u}" x1="0" y1="0" x2="1" y2="0"><stop offset="0" stop-color="#9C7A55"/><stop offset=".55" stop-color="#7A5C40"/><stop offset="1" stop-color="#5E4631"/></linearGradient>'
        '<radialGradient id="esL-{u}" cx=".45" cy=".4" r=".7"><stop offset="0" stop-color="#8FD0EE"/><stop offset="1" stop-color="#2F7DB4"/></radialGradient>')

TIERRA = {"Norte Grande": ("#F7E7C6", "#E9C98F"), "Norte Chico": ("#F6E9CD", "#E5CFA0"), "Centro": ("#F7F1DC", "#E3D8AE"),
          "Sur": ("#EEF3DC", "#C9DBA6"), "Austral": ("#ECF0E2", "#C4D0B4"), "Insular": ("#EEF4DE", "#CDE0B0")}

CSS = """
.es-humo{transform-box:fill-box;transform-origin:0 100%}.tur-mapa.ver .es-humo{animation:esHumo 4s ease-in-out infinite}
@keyframes esHumo{0%{opacity:.4;transform:translateY(4px) scale(.85)}50%{opacity:1}100%{opacity:0;transform:translate(10px,-10px) scale(1.25)}}
.tur-mapa.ver .es-vapor{animation:esVapor 2.6s ease-in-out infinite}@keyframes esVapor{0%{opacity:0;transform:translateY(4px)}50%{opacity:1}100%{opacity:0;transform:translateY(-8px)}}
.es-ruta{fill:none;stroke:#B69466;stroke-width:6;stroke-linecap:round}.es-ruta-c{fill:none;stroke:#FFF;stroke-width:1.4;stroke-dasharray:6 6}
.es-ruta-t{font:600 10.5px var(--sans);fill:#6B4A2E;paint-order:stroke;stroke:#FBF6E9;stroke-width:3px}
.tm-gav{animation:none}.tur-mapa.ver .tm-gav{animation:tmVuela 16s linear infinite}
.tm-gav path{transform-box:fill-box;transform-origin:center}.tur-mapa.ver .tm-gav path{animation:esAleteo .6s ease-in-out infinite alternate}@keyframes esAleteo{to{transform:scaleY(.4)}}
:root[data-theme=dark] .es-ruta-t{stroke:#1A2638;fill:#E6D3B3}
"""
