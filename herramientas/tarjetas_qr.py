#!/usr/bin/env python3
"""Tarjetas QR de Cofrade News para hoteles (12-12-2026, regla 257).

Germán, 12-12-2026: «Prepara la tarjeta QR para agregarla» a los correos a Conserjería y Recepción de los hoteles 4 y 5 estrellas.
Eligió un enlace personalizado por hotel (no un adjunto: en correos en frío un adjunto sube el riesgo de spam) y quitar «Cortesía de».
Cada hotel tiene su página www.cofrad.es/tarjeta/<código> con su propio QR, que lleva utm_source=hotel&utm_medium=qr&utm_campaign=<código>;
así el Panel sabe cuántos lectores trae cada hotel (por el correo y por la tarjeta en el mesón).

Uso: python3 herramientas/tarjetas_qr.py   → reescribe sitio/modulos/tarjetas.json (se arma dentro del worker con construir.py)
Antes de sumar un hotel, confirmar que sigue abierto con ese nombre y que el correo figura en el registro de Sernatur, en la lista municipal o en su sitio oficial vigente (12-12-2026: rebotaron 4 de 54 correos por hoteles cerrados, cambiados de marca o casillas dadas de baja).
Para sumar un hotel: agregar una línea a HOTELES (código de 3 a 18 letras minúsculas, números o guiones) y volver a correr.
"""
import json, os, re, segno

HOTELES = [
    ("plaza-sanfrancisco", "Hotel Plaza San Francisco", "Santiago"),
    ("ismael", "Ismael Hotel", "Santiago"),
    ("le-reve", "Le Rêve Boutique Hotel", "Santiago"),
    ("regal-pacific", "Hotel Regal Pacific", "Santiago"),
    ("renaissance-scl", "Renaissance Santiago Hotel", "Santiago"),
    ("mandarin-oriental", "Mandarin Oriental, Santiago", "Santiago"),
    ("intercontinental", "InterContinental Santiago", "Santiago"),
    ("almasur", "Hotel Almasur Providencia", "Santiago"),
    ("nh-plaza-santiago", "NH Collection Plaza Santiago", "Santiago"),
    ("fundador", "Hotel Fundador", "Santiago"),
    ("noi-vitacura", "NOI Vitacura", "Santiago"),
    ("w-santiago", "W Santiago", "Santiago"),
    ("cumbres-vitacura", "Hotel Cumbres Vitacura", "Santiago"),
    ("pullman-vitacura", "Pullman Santiago Vitacura", "Santiago"),
    ("ritz-carlton-scl", "The Ritz-Carlton, Santiago", "Santiago"),
    ("cumbres-lastarria", "Hotel Cumbres Lastarria", "Santiago"),
    ("the-singular", "The Singular Santiago", "Santiago"),
    ("bidasoa", "Hotel Bidasoa", "Santiago"),
    ("magnolia", "Hotel Magnolia", "Santiago"),
    ("gervasoni", "Gran Hotel Gervasoni", "Valparaíso"),
    ("palacio-astoreca", "Hotel Palacio Astoreca", "Valparaíso"),
    ("casa-higueras", "Hotel Casa Higueras", "Valparaíso"),
    ("veranda-vina", "Veranda Hotel", "Viña del Mar"),   # 12-12-2026: el ex Novotel Viña del Mar (6 Norte 745) ahora es Veranda Hotel (Sernatur y lista municipal 03-11-2026)
    ("sheraton-miramar", "Sheraton Miramar", "Viña del Mar"),
    ("cumbres-atacama", "Hotel Cumbres San Pedro de Atacama", "San Pedro de Atacama"),
    ("awasi", "Awasi Atacama y Awasi Patagonia", "San Pedro de Atacama y Torres del Paine"),
    ("nayara", "Nayara Alto Atacama y Nayara Hangaroa", "San Pedro de Atacama y Rapa Nui"),
    ("tierra", "Tierra Atacama, Tierra Patagonia y Tierra Chiloé", "San Pedro de Atacama, Torres del Paine y Chiloé"),
    ("altiplanico", "Altiplánico San Pedro de Atacama", "San Pedro de Atacama"),
    ("explora", "Explora en Chile", "Atacama, Rapa Nui y Patagonia"),
    ("dda-sanpedro", "Hotel Diego de Almagro San Pedro de Atacama", "San Pedro de Atacama"),
    ("las-torres", "Hotel Las Torres Patagonia", "Torres del Paine"),
    ("remota", "Remota Patagonia Lodge", "Puerto Natales"),
    ("jose-nogueira", "Hotel José Nogueira", "Punta Arenas"),
    ("dreams-estrecho", "Hotel Dreams del Estrecho", "Punta Arenas"),
    ("rey-don-felipe", "Hotel Rey Don Felipe", "Punta Arenas"),
    ("cabo-de-hornos", "Hotel Cabo de Hornos", "Punta Arenas"),
    ("dda-punta-arenas", "Hotel Diego de Almagro Punta Arenas", "Punta Arenas"),
    ("patagonico-pvaras", "Hotel Patagónico Puerto Varas", "Puerto Varas"),
    ("cabana-del-lago", "Hotel Cabaña del Lago", "Puerto Varas"),
    ("dreams-volcanes", "Hotel Dreams de los Volcanes", "Puerto Varas"),
    ("radisson-pvaras", "Radisson Hotel Puerto Varas", "Puerto Varas"),
    ("wyndham-pettra", "Wyndham Puerto Varas Pettra", "Puerto Varas"),   # 12-12-2026: el ex Cumbres Puerto Varas es Wyndham Pettra desde enero de 2025
    ("awa", "AWA Hotel", "Puerto Varas"),
    ("antumalal", "Hotel Antumalal", "Pucón"),
    ("dda-arica", "Hotel Diego de Almagro Arica", "Arica"),
    ("dda-iquique", "Hotel Diego de Almagro Iquique", "Iquique"),
    ("dda-calama", "Hotel Diego de Almagro Calama", "Calama"),
    ("dda-costanera", "Hotel Diego de Almagro Costanera", "Antofagasta"),
    ("hotel-antofagasta", "Hotel Antofagasta", "Antofagasta"),
    ("dda-la-serena", "Hotel Diego de Almagro La Serena", "La Serena"),
    ("dda-chacabuco", "Hotel Diego de Almagro Chacabuco", "Concepción"),
    ("dda-coyhaique", "Hotel Diego de Almagro Coyhaique", "Coyhaique"),
]
CODIGO = re.compile(r"^[a-z0-9-]{3,18}$")
GENERICA = "generica"


def enlace(codigo, medio="qr"):
    return f"https://www.cofrad.es/?utm_source=hotel&utm_medium={medio}&utm_campaign={codigo}"


def qr(codigo):
    q = segno.make(enlace(codigo), error="m")   # corrección M: aguanta manchas y pliegues del papel
    svg = q.svg_inline(scale=1, border=0)
    d = re.search(r' d="([^"]+)"', svg).group(1)
    return {"t": q.symbol_size(scale=1, border=0)[0], "d": d}


def armar():
    vistos = set()
    out = {"hoteles": {}, "generica": {"n": "", "c": "", **qr(GENERICA)}}
    for cod, nombre, ciudad in HOTELES:
        assert CODIGO.match(cod) and cod not in vistos and cod != GENERICA, cod
        vistos.add(cod)
        out["hoteles"][cod] = {"n": nombre, "c": ciudad, **qr(cod)}
    return out


if __name__ == "__main__":
    ruta = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "sitio", "modulos", "tarjetas.json")
    data = armar()
    with open(ruta, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, separators=(",", ":"))
    print(len(data["hoteles"]), "hoteles ·", os.path.getsize(ruta), "bytes →", ruta)
