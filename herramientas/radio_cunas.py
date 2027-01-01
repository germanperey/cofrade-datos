#!/usr/bin/env python3
"""Regla 323 (14-12-2026): cuñas de Radio Cofradía 24 horas (los avisos de nuestras marcas entre un programa y el siguiente).

Graba cada cuña de datos/radio/cunas.json con las mismas voces y el mismo tratamiento de los programas (motor de
herramientas/radio_cofradia.py): una entrada corta de la cortina, las voces encima de una base musical muy baja y un final
suave. Deja <id>.<idioma>.mp3 y cunas.json (índice con duración y texto) en --salida. Lo corre GitHub
(.github/workflows/radio-cunas.yml), que publica todo en la publicación «radio-cunas».

Uso: python3 herramientas/radio_cunas.py --salida /tmp/cunas [--solo caddie,libro] [--idioma es]
"""
import argparse, json, os, random, re, subprocess, sys, tempfile

import numpy as np

AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, AQUI)
import radio_cofradia as rc  # noqa: E402

# Regla 746 (01-01-2027, Germán: «la publicidad de Inbestu debe indicar que el correo de contacto es contacto@inbestu.com»):
# el correo va primero, para que «inbestu.com» no se lea a medias.
DOMINIOS = {"es": [("contacto@inbestu.com", "contacto arroba inbestu punto com"), ("cofrad.es", "cofrad punto es"),
                   ("caddiegolf.cl", "caddie golf punto ce ele")],
            "en": [("contacto@inbestu.com", "contacto at inbestu dot com"), ("cofrad.es", "cofrad dot es"),
                   ("caddiegolf.cl", "caddie golf dot C L")]}


def para_voz(texto, idioma):
    """Lo que se lee en pantalla (cofrad.es) se dice como se pronuncia (cofrad punto es)."""
    for d, v in DOMINIOS[idioma]:
        texto = texto.replace(d, v)
    texto = texto.replace("Lex & Co.", "Lex and Co." if idioma == "en" else "Lex and Co.")
    texto = re.sub(r"[«»]", "", texto)
    return rc.pronunciar(texto, idioma)


def linea(texto, quien, base, rnd):
    au, pa, _, _ = rc.hablar_turno(texto, quien, rc.RITMO[quien], base, rnd, "!" in texto or "?" in texto)
    if quien == "P" and rc.DULCE:
        au = [rc.dulce(a) for a in au]
    if quien == "L" and rc.LORENZO_FLUIDO:
        au = [rc.dulce(a, filtro=rc.FILTRO_LORENZO, sube=1.006) for a in au]
    if rc.FLUIDEZ:
        au = [rc.arranque(a) for a in au]
    if rc.CIERRE:
        au = [rc.cierre_suave(a) for a in au]
    return rc.unir(au, pa)


def rampa(n, subir=True):
    x = np.linspace(0, 1, max(1, n), dtype=np.float32)
    x = x * x * (3 - 2 * x)
    return x if subir else x[::-1]


def cuna(c, idioma, salida, tmp):
    rc.fijar_idioma(idioma)
    rnd = random.Random(f"{c['id']}-{idioma}")
    SR = rc.SR
    voces = [linea(para_voz(t, idioma), q, os.path.join(tmp, f"{c['id']}-{idioma}-{k}"), rnd) for k, (q, t) in enumerate(c[idioma])]
    if c.get("tipo") == "estacion":
        musica, entra, alto = rc.cortina(False, "pulso"), 1.6, 0.55
    else:   # regla 326: base propia de la pausa comercial (herramientas/cortina_publicidad.py), liviana y alegre
        musica, entra, alto = rc.leer(os.path.join(AQUI, "..", "datos", "radio", "cortinas", "publicidad-fondo.mp3")), 0.7, 0.30
    pos, ini = entra, []
    for k, v in enumerate(voces):
        ini.append(pos)
        pos += len(v) / SR + (rnd.uniform(0.18, 0.28) if k < len(voces) - 1 else 0)
    total = pos + 1.4                                      # cola musical
    n = int(total * SR)
    voz = np.zeros(n, np.float32)
    for s, v in zip(ini, voces):
        i = int(s * SR)
        voz[i:i + len(v)] += v[: max(0, n - i)]
    base = np.resize(musica, n).astype(np.float32)        # la cortina en bucle, como base
    g = np.full(n, 0.07, np.float32)                       # base muy baja bajo la voz
    a0, a1 = int(0.0 * SR), int(entra * SR)
    g[:a1] = alto - (alto - 0.07) * rampa(a1 - a0, True)   # entrada musical que baja cuando empieza la voz
    g[:int(0.15 * SR)] *= rampa(int(0.15 * SR), True)      # sin golpe al empezar
    f0 = int((pos + 0.1) * SR)
    if f0 < n:
        g[f0:] = 0.07 + 0.25 * rampa(n - f0, True)          # al callar sube un poco
        g[f0:] *= rampa(n - f0, False) * 0.9 + 0.1
    g[-int(0.5 * SR):] *= rampa(int(0.5 * SR), False)       # y se apaga
    mezcla = voz + base * g
    pico = float(np.max(np.abs(mezcla))) or 1.0
    mezcla = (mezcla / max(pico, 1.0)).astype(np.float32)
    crudo = os.path.join(tmp, f"{c['id']}.{idioma}.f32")
    mezcla.tofile(crudo)
    final = os.path.join(salida, f"{c['id']}.{idioma}.mp3")
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "f32le", "-ar", str(SR), "-ac", "1", "-i", crudo,
                    "-af", "highpass=f=70,loudnorm=I=-16:TP=-1.5:LRA=11", "-ar", "44100", "-ac", "1", "-b:a", "96k",
                    final + ".parcial.mp3"], check=True)
    os.replace(final + ".parcial.mp3", final)
    return {"id": c["id"], "idioma": idioma, "marca": c["marca"], "tipo": c.get("tipo", "aviso"), "peso": c.get("peso", 0), "seg": round(total, 2),
            "g": [{"q": q, "t": t} for q, t in c[idioma]], "marcas": [round(s, 2) for s in ini]}


def main():
    a = argparse.ArgumentParser()
    a.add_argument("--salida", required=True)
    a.add_argument("--solo")
    a.add_argument("--idioma", choices=["es", "en"])
    o = a.parse_args()
    datos = json.load(open(os.path.join(AQUI, "..", "datos", "radio", "cunas.json"), encoding="utf-8"))["cunas"]
    if o.solo:
        datos = [c for c in datos if c["id"] in o.solo.split(",")]
    os.makedirs(o.salida, exist_ok=True)
    hechas, fallas = [], []
    o_args_idioma, o_salida = o.idioma, o.salida
    with tempfile.TemporaryDirectory() as tmp:
        for c in datos:
            for idioma in ([o.idioma] if o.idioma else ["es", "en"]):
                try:
                    hechas.append(cuna(c, idioma, o.salida, tmp))
                    print(f"OK {c['id']}.{idioma}: {hechas[-1]['seg']} s")
                except Exception as ex:  # noqa: BLE001 — una cuña caída no bota a las demás
                    fallas.append(f"{c['id']}.{idioma}")
                    print(f"FALLÓ {c['id']}.{idioma}: {ex}")
    # Regla 326: la cortina que abre y la que cierra cada pausa comercial (la misma música en los dos idiomas)
    import shutil
    for t in ("abre", "cierra"):
        orig = os.path.join(AQUI, "..", "datos", "radio", "cortinas", f"publicidad-{t}.mp3")
        if not os.path.exists(orig):
            continue
        seg = round(len(rc.leer(orig)) / rc.SR, 2)
        for idioma in ([o_args_idioma] if o_args_idioma else ["es", "en"]):
            shutil.copyfile(orig, os.path.join(o_salida, f"tanda{t}.{idioma}.mp3"))
            hechas.append({"id": f"tanda{t}", "idioma": idioma, "marca": "Pausa comercial", "tipo": t, "seg": seg, "g": [], "marcas": []})
    json.dump({"cunas": hechas, "fallas": fallas}, open(os.path.join(o.salida, "cunas.json"), "w", encoding="utf-8"),
              ensure_ascii=False, indent=1)
    return 1 if fallas or not hechas else 0


if __name__ == "__main__":
    sys.exit(main())
