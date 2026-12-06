"""Mapa ilustrado y animado de cada ciudad (SVG propio, posiciones con coordenadas reales)."""
import html, json, math, os

E = lambda s: html.escape(str(s), quote=True)

# Dibujos propios en 32x32, trazo simple (se colorean con currentColor y el oro del boletín)
from dibujos import DIB, marino, FAUNA, DECOR
import escena as ES
from simbolos import S as SIMB, SIMBOLO

CSS = """
.tur-mapa{position:relative;border:1px solid var(--linea);border-radius:14px;overflow:hidden;background:var(--papel);margin:0 0 14px}
.tur-mapa svg{display:block;width:100%;height:auto}.tm-lienzo{overflow-x:auto;scrollbar-width:none}.tm-lienzo::-webkit-scrollbar{display:none}.tm-desliza{display:none}
/* 05-12-2026: en el teléfono el mapa entero, sin deslizar (Germán vio cortado el mar y los dibujos) */
.tm-grid{stroke:var(--linea);stroke-width:.6;opacity:.7}
.tm-agua{fill:#5FA8D3}
.tm-ola{fill:none;stroke:#fff;stroke-width:1.2;opacity:.6}
.tm-agua-n{font:italic 13px var(--serif);fill:#23526E}:root[data-theme=dark] .tm-agua-n{fill:#9CC3D9}
.tm-ruta{fill:none;stroke:var(--oro);stroke-width:2.2;stroke-dasharray:6 6;stroke-linecap:round}
.tm-pin{cursor:pointer;outline:none}
.tm-disco{fill:var(--card);stroke:var(--oro);stroke-width:2}
.tm-disco{fill:#FFFDF8;stroke:var(--oro);stroke-width:2;filter:drop-shadow(0 3px 4px rgba(11,31,58,.25))}
.tm-pin.imp .tm-disco{stroke-width:3.4;stroke:#D9AE52}.tm-pin.imp .tm-halo{fill:#D9AE52;opacity:.25;transform-box:fill-box;transform-origin:center;animation:tmHalo 2.4s ease-in-out infinite}
@keyframes tmHalo{0%,100%{transform:scale(1);opacity:.28}50%{transform:scale(1.22);opacity:.08}}
.tm-pin .tm-ico{transition:transform .25s cubic-bezier(.2,.9,.3,1.4);transform-box:fill-box;transform-origin:center}.tm-pin:hover .tm-ico,.tm-pin:focus .tm-ico{transform:scale(1.18)}
.tm-pin:focus-visible .tm-disco{stroke:#1E7B4F}
.tm-et{font:600 11.5px var(--sans);fill:var(--tinta);paint-order:stroke;stroke:var(--papel);stroke-width:3.5px;stroke-linejoin:round}
.tm-num{font:700 12px var(--sans);fill:var(--papel);pointer-events:none}
.tm-rosa{fill:none;stroke:var(--tinta2);stroke-width:1;opacity:.75}.tm-rosa text{font:700 11px var(--sans);fill:var(--tinta2);stroke:none}
.tm-escala{font:11px var(--sans);fill:var(--gris)}
.tm-lejos{font:italic 11px var(--sans);fill:var(--gris)}.tm-rot circle{fill:#0B1F3A;stroke:#FFF;stroke-width:2}.tm-rot text{font:700 13px var(--sans);fill:#0B1F3A;paint-order:stroke;stroke:#FFFDF6;stroke-width:4px;stroke-linejoin:round;letter-spacing:.02em}
.tur-mapa .tm-info{position:absolute;left:12px;right:12px;bottom:12px;background:var(--card);border:1px solid var(--oro);border-radius:10px;padding:10px 12px;font:14px/1.45 var(--sans);color:var(--tinta2);box-shadow:0 6px 18px rgba(0,0,0,.15)}
.tur-mapa .tm-info b{color:var(--tinta)}.tur-mapa .tm-info{max-height:78%;overflow:auto}.tm-x{float:right;margin:-4px -4px 0 8px;width:30px;height:30px;border:0;border-radius:50%;background:transparent;color:var(--tinta);font-size:20px;line-height:1;cursor:pointer}.tm-x:hover{background:rgba(184,137,43,.15)}.tm-fx{margin-top:6px;display:grid;gap:3px}.tm-bt{margin-top:8px;display:flex;flex-wrap:wrap;gap:8px}.tm-ir{display:inline-block;padding:6px 12px;border:1px solid var(--oro);border-radius:999px;font-weight:600;font-size:13px;color:var(--tinta);text-decoration:none;background:rgba(184,137,43,.08)}.tm-ir:hover{background:rgba(184,137,43,.2)}.tur-mapa .tm-info[hidden]{display:none}
.tm-ley{list-style:none;margin:0;padding:8px 12px 0;display:grid;grid-template-columns:repeat(auto-fill,minmax(190px,1fr));gap:4px 12px;font:13.5px var(--sans);color:var(--tinta2)}
.tm-ley b{display:inline-grid;place-items:center;width:20px;height:20px;border-radius:50%;background:var(--tinta);color:var(--papel);font-size:11px;margin-right:4px}
.tm-ley li.imp{font-weight:600;color:var(--tinta)}.tm-ley li.imp b{background:var(--oro);color:#0B1F3A}
.tm-cap{font:12.5px var(--sans);color:var(--gris);margin:18px 12px 12px;padding-top:12px;border-top:1px solid rgba(184,137,43,.25)}
.tm-fondo{pointer-events:none}:root[data-theme=dark] .tm-fondo{filter:brightness(.72) saturate(.9)}.tm-tierra{fill:url(#tmTi)}.tm-andes{opacity:.75}.tm-relieve{fill:none;stroke:#C8B98F;stroke-width:1;opacity:.55}
:root[data-theme=dark] .tm-tierra{fill:#1A2638!important}:root[data-theme=dark] .tm-agua{fill:#24496B!important}:root[data-theme=dark] .tm-relieve{stroke:#33445E}
.tm-cart rect{fill:#0B1F3A}.tm-cart text{fill:#F4EFE3;font:700 15px var(--serif);letter-spacing:.02em}.tm-cart .tm-cart-s{font:600 9.5px var(--sans);letter-spacing:.14em;fill:#D9AE52}
.tm-gav{fill:none;stroke:#2B3A4E;stroke-width:1.5;stroke-linecap:round}.tm-bote{transform-box:fill-box}
.tm-fauna{opacity:0;transition:opacity .8s}.tur-mapa.ver .tm-fauna{opacity:1;transition-delay:.4s}
.dc-vuela,.dc-flota,.dc-mece{transform-box:fill-box;transform-origin:50% 100%}
.tur-mapa.ver .dc-vuela{animation:dcVuela 7s ease-in-out infinite alternate}@keyframes dcVuela{from{transform:translate(-18px,4px) rotate(-4deg)}to{transform:translate(18px,-6px) rotate(4deg)}}
.tur-mapa.ver .dc-flota{animation:dcFlota 3.2s ease-in-out infinite alternate}@keyframes dcFlota{from{transform:translateY(-2px) rotate(-3deg)}to{transform:translateY(3px) rotate(3deg)}}
.tur-mapa.ver .dc-mece{animation:dcMece 2.6s ease-in-out infinite alternate}@keyframes dcMece{from{transform:rotate(-3deg)}to{transform:rotate(3deg)}}
.tur-mapa.ver .dc-chorro{animation:dcChorro 2.8s ease-out infinite;transform-box:fill-box;transform-origin:50% 100%}@keyframes dcChorro{0%,60%{opacity:0;transform:scaleY(.3)}75%{opacity:1;transform:none}100%{opacity:0}}
.tm-nube{fill:#fff;opacity:.85}:root[data-theme=dark] .tm-nube{opacity:.12}
.tm-globo rect{fill:#fff;stroke:#111;stroke-width:1.6}.tm-globo text{font:700 12.5px var(--sans);fill:#111}
.tur-mapa .tm-globo{opacity:0}.tur-mapa.ver .tm-globo{animation:tmGlobo 5s ease .6s forwards}
@keyframes tmGlobo{0%{opacity:0;transform:translateY(6px)}12%,80%{opacity:1;transform:none}100%{opacity:0}}
.tur-mapa.ver .mar-pd,.tur-mapa.ver .mar-pi,.tur-mapa.ver .mar-bd,.tur-mapa.ver .mar-bi{animation:marPaso .5s ease-in-out infinite alternate}
.tur-mapa.ver .mar-pi,.tur-mapa.ver .mar-bd{animation-direction:alternate-reverse}
.tur-mapa.quieto .mar-pd,.tur-mapa.quieto .mar-pi,.tur-mapa.quieto .mar-bd{animation:none}
.tur-mapa.quieto .mar-bi{animation:marSaluda .45s ease-in-out infinite alternate}
@keyframes marPaso{from{transform:rotate(-16deg)}to{transform:rotate(16deg)}}
@keyframes marSaluda{from{transform:rotate(-150deg)}to{transform:rotate(-115deg)}}
.tur-mapa.ver .tm-gav{animation:tmVuela 14s linear infinite}@keyframes tmVuela{from{transform:translateX(-60px)}to{transform:translateX(700px)}}
.tur-mapa.ver .tm-bote{animation:tmBote 9s ease-in-out infinite alternate}@keyframes tmBote{from{transform:translate(0,0) rotate(-3deg)}to{transform:translate(26px,8px) rotate(3deg)}}
.tur-mapa.ver .tm-nube{animation:tmNube 40s linear infinite alternate}@keyframes tmNube{to{transform:translateX(60px)}}
/* animación: entran al verse */
.tur-mapa .tm-pin{opacity:0;transform-box:fill-box;transform-origin:50% 100%}
.tur-mapa.ver .tm-pin{animation:tmCae .6s cubic-bezier(.2,.9,.3,1.3) forwards;animation-delay:calc(var(--i) * 120ms + 150ms)}
@keyframes tmCae{0%{opacity:0;transform:translateY(-22px) scale(.6)}100%{opacity:1;transform:none}}
.tur-mapa .tm-ruta{stroke-dashoffset:600;opacity:0}
.tur-mapa.ver .tm-ruta{animation:tmRuta 2.6s ease-in-out 1s forwards}
@keyframes tmRuta{0%{opacity:1;stroke-dashoffset:600}100%{opacity:1;stroke-dashoffset:0}}
.tur-mapa.ver .tm-ola{animation:tmOla 6s ease-in-out infinite alternate}
@keyframes tmOla{to{transform:translateY(6px)}}
@media (prefers-reduced-motion:reduce){.tur-mapa .tm-globo{opacity:1}.tur-mapa *{animation:none!important}.tur-mapa .tm-pin,.tur-mapa .tm-ruta{opacity:1;animation:none!important;stroke-dashoffset:0}.tur-mapa.ver .tm-ola{animation:none}}
@media print{.tur-mapa .tm-pin,.tur-mapa .tm-ruta{opacity:1;animation:none}}
"""

JS = r"""(function(){var M=[].slice.call(document.querySelectorAll('.tur-mapa'));if(!M.length)return;
function cinta(m){[].forEach.call(m.querySelectorAll('.tm-cinta'),function(g){var t=g.querySelector('text'),r=g.querySelectorAll('rect'),w;if(!t||r.length<2)return;try{w=t.getComputedTextLength()}catch(x){return}if(!w)return;w+=30;r[0].setAttribute('x',-w/2);r[0].setAttribute('width',w);r[1].setAttribute('x',-w/2+2);r[1].setAttribute('width',w-4)})}
var io='IntersectionObserver' in window?new IntersectionObserver(function(es){es.forEach(function(e){if(e.isIntersecting){cinta(e.target);e.target.classList.add('ver');andar(e.target);io.unobserve(e.target)}})},{threshold:.25}):null;
function centrar(m){var l=m.querySelector('.tm-lienzo');if(l&&l.scrollWidth>l.clientWidth)l.scrollLeft=Math.max(0,(+m.getAttribute('data-mx')||.5)*l.scrollWidth-l.clientWidth/2)}
function andar(m){cinta(m);centrar(m);var a=m.querySelector('.tm-anim');m.classList.remove('quieto');if(!a||matchMedia('(prefers-reduced-motion: reduce)').matches){m.classList.add('quieto');return}
try{a.beginElement()}catch(e){}if(!a.__fin){a.__fin=1;a.addEventListener('endEvent',function(){m.classList.add('quieto')})}}
M.forEach(function(m){if(io)io.observe(m);else{m.classList.add('ver');andar(m)}var inf=m.querySelector('.tm-info');
function esc(t){return String(t).replace(/[&<>"]/g,function(c){return{'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[c]})}
function abrir(p){var g=function(k){return p.getAttribute(k)||''},h='<b>'+esc(g('data-n'))+'</b>'+(g('data-t')?'<br>'+esc(g('data-t')):''),fx='';
if(g('data-d'))fx+='<span><b>'+'Dirección: '+'</b>'+esc(g('data-d'))+'</span>';
if(g('data-h'))fx+='<span><b>'+'Horario: '+'</b>'+esc(g('data-h'))+(g('data-hf')?' <a href="'+esc(g('data-hf'))+'" target="_blank" rel="noopener">('+'fuente'+')</a>':'')+'</span>';
var bt='';if(g('data-ll'))bt+='<a class="tm-ir" href="https://www.google.com/maps/dir/?api=1&amp;destination='+encodeURIComponent(g('data-ll'))+'" target="_blank" rel="noopener">'+'Cómo llegar'+' ↗</a>';
if(g('data-w'))bt+='<a class="tm-ir" href="'+esc(g('data-w'))+'" target="_blank" rel="noopener">'+'Sitio oficial'+' ↗</a>';
inf.innerHTML='<button type="button" class="tm-x" aria-label="'+'Cerrar'+'">×</button>'+h+(fx?'<div class="tm-fx">'+fx+'</div>':'')+(bt?'<div class="tm-bt">'+bt+'</div>':'');inf.hidden=false;
inf.querySelector('.tm-x').onclick=function(){inf.hidden=true};
var rc=inf.getBoundingClientRect(),lim=innerHeight-96;if(rc.bottom>lim&&rc.top>0)scrollBy({top:Math.min(rc.bottom-lim,rc.top-12),behavior:'smooth'})}
inf.addEventListener('click',function(e){e.stopPropagation()});
[].forEach.call(m.querySelectorAll('.tm-pin'),function(p){p.addEventListener('click',function(e){e.stopPropagation();abrir(p)});p.addEventListener('keydown',function(e){if(e.key==='Enter'||e.key===' '){e.preventDefault();abrir(p)}});p.addEventListener('focus',function(){abrir(p)})});
m.addEventListener('click',function(){inf.hidden=true})});
document.addEventListener('click',function(e){var b=e.target.closest&&e.target.closest('.tur-b');if(b)setTimeout(function(){var f=document.querySelector('.tur-ficha.activa .tur-mapa');if(f){f.classList.remove('ver');void f.offsetWidth;f.classList.add('ver');andar(f)}},30)})})();"""


def _km(a, b):
    R = 6371.0
    la1, la2 = math.radians(a["lat"]), math.radians(b["lat"])
    dla, dlo = la2 - la1, math.radians(b["lon"] - a["lon"])
    h = math.sin(dla / 2) ** 2 + math.cos(la1) * math.cos(la2) * math.sin(dlo / 2) ** 2
    return 2 * R * math.asin(math.sqrt(h))


GENERICAS = set("museo museos cerro palacio iglesia parque plaza mercado barrio teatro casa fuerte catedral castillo nacional "
                "municipal regional chile chileno chilena puerto playa paseo mirador jardin botanico lago monumento historico arte "
                "artes santa santo calle reserva isla punta centro cultural volcan metropolitana modelo".split())


def _desc(nombre, textos, ciudad=""):
    """Busca en las atracciones e imperdibles de la ciudad la frase que menciona el lugar.
    05-12-2026: una palabra genérica («museo», «arte») ya no basta; si el nombre tiene una palabra propia
    («Precolombino», «Nercón»), la frase debe contenerla, o no se muestra (antes el Precolombino salía con
    la frase del Museo de Bellas Artes)."""
    import unicodedata
    n = lambda s: unicodedata.normalize("NFD", s).encode("ascii", "ignore").decode().lower()
    gen = GENERICAS | set(n(ciudad).split())
    clave = [w.strip("()") for w in n(nombre).replace(",", " ").split() if len(w.strip("()")) > 3]
    propias = [w for w in clave if w not in gen]
    mejor, pm = "", 0
    for t in textos:
        tn = n(t)
        if propias:
            k = sum(1 for w in propias if w in tn)
            if 2 * k < len(propias):   # «Gabriel» solo no basta para «Gabriel González Videla»
                continue
            p = 10 * k + ("balneario" in tn and "playa" in clave)
            p += sum(1 for w in clave if w in tn)
        else:
            p = sum(1 for w in clave if w in tn)
            if p < len(clave):
                continue
        if p > pm:
            mejor, pm = t, p
    return mejor if pm else ""


def _slug(s):
    import unicodedata
    s = unicodedata.normalize("NFD", s).encode("ascii", "ignore").decode().lower()
    return "".join(c if c.isalnum() else "-" for c in s).strip("-").replace("--", "-")


try:   # 05-12-2026: ficha de cada lugar (dirección, horario con fuente, sitio oficial)
    FICHAS = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "fichas.json"), encoding="utf-8"))["lugares"]
except (OSError, ValueError, KeyError):
    FICHAS = {}


try:
    FONDOS_IA = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "fondos", "ia.json"), encoding="utf-8"))
except (OSError, ValueError):
    FONDOS_IA = {}


def _ficha(ciudad, l):
    """05-12-2026 (Germán: «cuando uno cliquea encima de los círculos con números debería mostrarme el Nombre, Dirección (para saber cómo
    llegar), horarios, y una breve descripción del lugar»). Atributos con la ficha; lo que no está verificado no se pone."""
    f = FICHAS.get(f"{ciudad}|{l['nombre']}") or {}
    o = f' data-ll="{l["lat"]:.5f},{l["lon"]:.5f}"'
    if f.get("direccion"):
        o += f' data-d="{E(f["direccion"])}"'
    if f.get("horario"):
        o += f' data-h="{E(f["horario"])}" data-hf="{E(f.get("fuente_horario", ""))}"'
    if f.get("web"):
        o += f' data-w="{E(f["web"])}"'
    return o


def svg_mapa(ciudad, datos, textos_imp, textos_atr, zona="Centro"):
    if not datos or not datos.get("lugares"):
        return ""
    W, H, P = 640, 400, 60
    cen = datos.get("centro") or datos["lugares"][0]
    cerca = [l for l in datos["lugares"] if not l.get("lejos")]
    lejos = [l for l in datos["lugares"] if l.get("lejos")]
    pts = cerca + [cen]
    lat0 = sum(p["lat"] for p in pts) / len(pts)
    k = math.cos(math.radians(lat0))
    xs = [p["lon"] * k for p in pts]; ys = [p["lat"] for p in pts]
    minx, maxx, miny, maxy = min(xs), max(xs), min(ys), max(ys)
    mg = datos.get("margen") or {}; ms, mn = mg.get("sur", 0), mg.get("norte", 0)   # 05-12-2026: espacio para los lejanos (Concepción: Lota al sur)
    sx = (W - 2 * P) / max(maxx - minx, 1e-4); sy = (H - 2 * P - 20 - ms - mn) / max(maxy - miny, 1e-4)
    s = min(sx, sy)
    ox = (W - (maxx - minx) * s) / 2; oy = mn + (H - 20 - ms - mn - (maxy - miny) * s) / 2
    pos = lambda p: (ox + (p["lon"] * k - minx) * s, oy + (maxy - p["lat"]) * s)
    agua = datos.get("agua") or {}
    o = [f'<svg viewBox="0 0 {W} {H}" role="img" aria-labelledby="tmt-{id(datos)}"><title id="tmt-{id(datos)}">Mapa ilustrado de {E(ciudad)} con sus principales atracciones</title>']
    import random as _rnd
    R = _rnd.Random(ciudad)
    uid = "".join(ch for ch in ciudad.lower() if ch.isalnum())
    o.append(f'<defs><linearGradient id="tmAg-{uid}" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#9FD3EE"/><stop offset="1" stop-color="#3E8EC4"/></linearGradient>'
             f'<radialGradient id="tmTi-{uid}" cx=".5" cy=".45" r=".8"><stop offset="0" stop-color="{ES.TIERRA.get(zona, ES.TIERRA["Centro"])[0]}"/><stop offset="1" stop-color="{ES.TIERRA.get(zona, ES.TIERRA["Centro"])[1]}"/></radialGradient>{ES.DEFS.format(u=uid)}<radialGradient id="tmSim-{uid}"><stop offset="0" stop-color="#FFF6D8" stop-opacity=".95"/><stop offset=".7" stop-color="#F6DFA0" stop-opacity=".45"/><stop offset="1" stop-color="#F6DFA0" stop-opacity="0"/></radialGradient></defs>')
    o.append(f'<rect class="tm-tierra" width="{W}" height="{H}" style="fill:url(#tmTi-{uid})"/>')
    # 05-12-2026 (Germán: «mejora la calidad gráfica de todos los mapas (ya tenemos habilitado Higgsfield)»): si la ciudad tiene su fondo
    # pintado (Higgsfield, GPT Image 2.6, repintado de esta misma capa base: mar, tierra, cordillera y paisajes en su lugar), va debajo y se
    # quitan esas capas planas; pines, nombres, caminos, animales y la ruta siguen dibujados encima con coordenadas reales. Se carga al
    # mostrar la ciudad (data-src), no las 23 de una vez.
    fondo_v = FONDOS_IA.get(_slug(ciudad))
    if fondo_v:
        o.append(f'<image class="tm-fondo" data-src="/turismo/fondo/{_slug(ciudad)}.webp?v={fondo_v}" width="{W}" height="{H}" preserveAspectRatio="none"/>')
    for gx in range(0, W + 1, 40):
        o.append(f'<path class="tm-grid" d="M{gx} 0V{H}"/>')
    for gy in range(0, H + 1, 40):
        o.append(f'<path class="tm-grid" d="M0 {gy}H{W}"/>')
    lado0 = (datos.get("agua") or {}).get("lado")
    if lado0 != "este" and "Rapa" not in ciudad and "Hanga" not in ciudad:   # la cordillera de los Andes, siempre al este
        y = 6
        while y < H - 10:
            for xx in (W - 46 + R.uniform(-6, 6), W - 18 + R.uniform(-5, 5)):
                h_ = R.uniform(18, 28); w_ = h_ * 1.25
                o.append(f'<path d="M{xx - w_ / 2:.1f} {y + h_:.1f}L{xx:.1f} {y:.1f}L{xx + w_ / 2:.1f} {y + h_:.1f}Z" fill="#A8977A"/>'
                         f'<path d="M{xx - w_ * .17:.1f} {y + h_ * .34:.1f}L{xx:.1f} {y:.1f}L{xx + w_ * .17:.1f} {y + h_ * .34:.1f}L{xx + w_ * .05:.1f} {y + h_ * .28:.1f}L{xx - w_ * .05:.1f} {y + h_ * .38:.1f}Z" fill="#FFF"/>')
            y += R.uniform(20, 26)
        o.append('</g>')
    for j in range(2):   # nubes
        nx_, ny_ = R.uniform(120, W - 200), R.uniform(20, 70)
        o.append(f'<g class="tm-nube"><ellipse cx="{nx_:.0f}" cy="{ny_:.0f}" rx="26" ry="9"/><ellipse cx="{nx_ + 14:.0f}" cy="{ny_ - 6:.0f}" rx="16" ry="9"/><ellipse cx="{nx_ - 12:.0f}" cy="{ny_ - 3:.0f}" rx="12" ry="7"/></g>')
    # agua grande del lado correcto
    lado = agua.get("lado")
    lado2 = agua.get("lado2")   # 05-12-2026: un segundo lado con mar (Valparaíso: bahía al norte y océano al oeste)
    lados = [l_ for l_ in (lado, lado2) if l_ in ("oeste", "este", "norte", "sur")] if agua.get("tipo") else []
    for n_, lado in enumerate(lados):
        ancho = 92
        if lado == "oeste":
            d = f"M0 0H{ancho}" + "".join(f"Q{ancho + 14 if i % 2 else ancho - 10} {y + 21} {ancho} {y + 42}" for i, y in enumerate(range(0, H, 42))) + f"V{H}H0Z"; tx, ty = 18, H / 2
        elif lado == "este":
            d = f"M{W} 0H{W - ancho}" + "".join(f"Q{W - ancho - 14 if i % 2 else W - ancho + 10} {y + 21} {W - ancho} {y + 42}" for i, y in enumerate(range(0, H, 42))) + f"V{H}H{W}Z"; tx, ty = W - ancho + 18, H / 2
        elif lado == "norte":
            d = f"M0 0V{ancho}" + "".join(f"Q{x + 21} {ancho + 14 if i % 2 else ancho - 10} {x + 42} {ancho}" for i, x in enumerate(range(0, W, 42))) + f"H{W}V0Z"; tx, ty = 16, 26
        else:
            d = f"M0 {H}V{H - ancho}" + "".join(f"Q{x + 21} {H - ancho - 14 if i % 2 else H - ancho + 10} {x + 42} {H - ancho}" for i, x in enumerate(range(0, W, 42))) + f"H{W}V{H}Z"; tx, ty = W - 190, H - 14
        o.append(f'<path class="tm-agua" d="{d}" style="fill:url(#tmAg-{uid})"/>')
        for j in range(4):
            if lado in ("oeste", "este"):
                bx = 22 if lado == "oeste" else W - 70
                o.append(f'<path class="tm-ola" d="M{bx} {60 + j * 90}q8-6 16 0t16 0"/>')
            else:
                by = 50 if lado == "norte" else H - 60
                o.append(f'<path class="tm-ola" d="M{80 + j * 140} {by}q8-6 16 0t16 0"/>')
        bx_, by_ = {"oeste": (30, H * .3), "este": (W - 70, H * .62), "norte": (W * .62, 30), "sur": (W * .3, H - 70)}[lado]
        o.append(f'<g transform="translate({bx_:.0f} {by_:.0f})"><g class="tm-bote"><path d="M0 14h30l-5 7H5z" fill="#B5543A"/><path d="M14 13V-6l12 18z" fill="#FFF" stroke="#0B1F3A" stroke-width=".8"/><path d="M13 13V-2L4 12z" fill="#F4EFE3" stroke="#0B1F3A" stroke-width=".8"/></g></g>')
        if lado in ("oeste", "este") and n_ == 1 and lado2 and lado == "oeste" and agua.get("lado") == "norte":
            ty = H * .62
        if lado == "norte" and n_ == 0 and lado2 == "oeste":
            tx = ancho + 24
        rot = ' transform="rotate(-90 %d %d)"' % (tx + 10, ty) if lado in ("oeste", "este") else ""
        o.append(f'<text class="tm-agua-n" x="{tx}" y="{ty}"{rot}>{E(agua.get("nombre" if n_ == 0 else "nombre2") or "")}</text>')
        if n_ == 0:
            tx0, ty0 = tx, ty
        else:
            tx2, ty2 = tx, ty
    lado = agua.get("lado")
    if lados:
        tx, ty = tx0, ty0
    for r_ in datos.get("rotulos") or []:   # 05-12-2026: ciudades vecinas que ayudan a ubicarse (Concepción: Talcahuano, Penco)
        rx_, ry_ = pos(r_)
        an_ = r_.get("ancla", "end"); dx_ = r_.get("dx", -8 if an_ == "end" else 8); rx_ += r_.get("mx", 0); ry_ += r_.get("my", 0)
        o.append(f'<g class="tm-rot"><circle cx="{rx_:.0f}" cy="{ry_:.0f}" r="4"/><text x="{rx_ + dx_:.0f}" y="{ry_ + 4:.0f}" text-anchor="{an_}">{E(r_["nombre"])}</text></g>')
    for j in range(6):   # gaviotas que aletean
        o.append(f'<g class="tm-gav" style="animation-delay:{-j * 2.7:.1f}s;animation-duration:{14 + j * 2}s"><path d="M{-20 - j * 34} {34 + (j * 37) % 120}q6-7 12 0q6-7 12 0"/></g>')
    # cartucho con el nombre, como en las cartas náuticas
    cxx = 104 if "oeste" in lados else 14
    cyy = H - 96 if "norte" in lados else 14
    ancho_c = max(150, len(ciudad) * 9.5 + 40)
    o.append(f'<g class="tm-cart" transform="translate({cxx} {cyy})"><rect width="{ancho_c:.0f}" height="42" rx="6"/><rect x="3" y="3" width="{ancho_c - 6:.0f}" height="36" rx="4" fill="none" stroke="#D9AE52" stroke-width="1"/>'
             f'<text class="tm-cart-s" x="12" y="17">CARTA TURÍSTICA</text><text x="12" y="34">{E(ciudad)}</text></g>')
    # rosa de los vientos
    o.append(f'<g class="tm-rosa" transform="translate({W - 36} {H - 52})"><circle r="16"/><path d="M0-22L4 0 0 22-4 0Z"/><text x="-4" y="-25">N</text></g>')
    # escala
    km_px = s * (1 / 111.32)  # px por km en latitud
    for km in (0.5, 1, 2, 5, 10, 20, 50):
        if km * (1 / km_px if km_px else 1) and 40 <= km / (1 / km_px) <= 140:
            L = km / (1 / km_px); o.append(f'<g transform="translate(18 {H - 18})"><path d="M0 0h{L:.0f}" stroke="currentColor" stroke-width="2" style="color:var(--tinta2)"/><text class="tm-escala" x="0" y="-6">{str(km).replace(".", ",")} km</text></g>'); break
    sim = SIMBOLO.get(ciudad)
    sim_l = None
    if sim:
        sim_l = next((l for l in datos["lugares"] + [cen] if l["nombre"] == sim[1]), None)
    # paisaje grande en la posición real de cada atracción (volcanes, lagos, bosques, desiertos...)
    for l in [l for l in cerca] + ([cen] if cen.get("icono") else []):
        f_ = None if l is sim_l else ES.ESCENA.get(l.get("icono"))
        if f_:
            x_, y_ = pos(l)
            o.append(f_(x_, y_, R, uid, activo=("Villarrica" in l["nombre"])) if f_ is ES.volcan else f_(x_, y_, R, uid))
    # ruta sugerida entre imperdibles (vecino más cercano desde el centro)
    imp_n = {l["nombre"] for l in cerca if _desc(l["nombre"], textos_imp, ciudad)}
    orden, act = [], cen
    resto = [l for l in cerca]
    while resto:
        nx = min(resto, key=lambda l: _km(act, l)); orden.append(nx); resto.remove(nx); act = nx
    if len(orden) >= 2:
        pp = [pos(cen)] + [pos(l) for l in orden]
        d = "M" + " ".join(f"{x:.1f} {y:.1f}" if i == 0 else f"Q{(pp[i-1][0] + x) / 2 + 18:.1f} {(pp[i-1][1] + y) / 2 - 18:.1f} {x:.1f} {y:.1f}" for i, (x, y) in enumerate(pp))
        o.append(f'<path class="tm-ruta" d="{d}"/>')
    # centro (punto real)
    cx, cy = pos(cen)
    cen_es_lugar = cen.get("icono") not in (None, "plaza", "centro")
    items_lejos = []
    # lugares lejanos: van en el borde, en su dirección real, con la distancia
    for l in lejos:
        dx = (l["lon"] - cen["lon"]) * math.cos(math.radians(cen["lat"])); dy = -(l["lat"] - cen["lat"])
        d = math.hypot(dx, dy) or 1
        ux, uy = dx / d, dy / d
        cx0, cy0 = pos(cen)
        tmax = min(((W - 34 - cx0) / ux) if ux > 0 else ((34 - cx0) / ux) if ux < 0 else 1e9,
                   ((H - 64 - cy0) / uy) if uy > 0 else ((34 - cy0) / uy) if uy < 0 else 1e9)
        items_lejos.append({"l": l, "x": cx0 + ux * tmax, "y": cy0 + uy * tmax, "km": round(_km(cen, l))})
    for _ in range(120):   # los lejanos no se tapan entre ellos
        for i2, a2 in enumerate(items_lejos):
            for b2 in items_lejos[i2 + 1:]:
                dx2, dy2 = a2["x"] - b2["x"], a2["y"] - b2["y"]; d2 = math.hypot(dx2, dy2) or .01; m2 = 62 - d2
                if m2 > 0:
                    ux2, uy2 = dx2 / d2, dy2 / d2
                    a2["x"] += ux2 * m2 / 2; a2["y"] += uy2 * m2 / 2; b2["x"] -= ux2 * m2 / 2; b2["y"] -= uy2 * m2 / 2
            dxr, dyr = a2["x"] - (W - 36), a2["y"] - (H - 52); dr = math.hypot(dxr, dyr) or .01   # no tapar la rosa de los vientos
            if dr < 58:
                a2["x"] += dxr / dr * (58 - dr); a2["y"] += dyr / dr * (58 - dr)
            a2["x"] = min(max(a2["x"], 30), W - 30); a2["y"] = min(max(a2["y"], 30), H - 64)
    # caminos hacia los lugares lejanos: uno por dirección (los que van hacia el mismo lado comparten camino)
    x0_, y0_ = pos(cen)
    grupos = []
    for q in sorted(items_lejos, key=lambda q: q["km"]):
        ang = math.atan2(q["y"] - y0_, q["x"] - x0_)
        for g_ in grupos:
            if abs(math.atan2(math.sin(ang - g_["ang"]), math.cos(ang - g_["ang"]))) < .45:
                g_["q"].append(q); break
        else:
            grupos.append({"ang": ang, "q": [q]})
    for g_ in grupos:
        q = g_["q"][0]
        x1_, y1_ = q["x"], q["y"]
        mx_, my_ = (x0_ + x1_) / 2 + (y1_ - y0_) * .12, (y0_ + y1_) / 2 - (x1_ - x0_) * .12
        dd_ = f"M{x0_:.0f} {y0_:.0f}Q{mx_:.0f} {my_:.0f} {x1_:.0f} {y1_:.0f}"
        o.append(f'<path class="es-ruta" d="{dd_}"/><path class="es-ruta-c" d="{dd_}"/>')
        destino = q["l"]["nombre"] + ("" if len(g_["q"]) == 1 else f" y {len(g_['q']) - 1} más")
        lab = f"Camino a {destino}"
        tope_ = max(18, int((math.hypot(x1_ - x0_, y1_ - y0_) - 30) / 5.8))   # 05-12-2026: el nombre entero si cabe en el camino
        if len(lab) > tope_:
            lab = lab[:tope_ - 1].rstrip() + "…"
        rot = math.degrees(math.atan2(y1_ - y0_, x1_ - x0_))
        if rot > 90 or rot < -90:
            rot += 180
        if math.hypot(x1_ - x0_, y1_ - y0_) > 150:
            o.append(f'<text class="es-ruta-t" transform="translate({(x0_ + 2 * mx_ + x1_) / 4:.0f} {(y0_ + 2 * my_ + y1_) / 4 - 7:.0f}) rotate({rot:.0f})" text-anchor="middle">{E(lab)}</text>')
    sim_xy = None
    if sim_l is not None:
        if sim_l.get("lejos"):
            q = next(q for q in items_lejos if q["l"] is sim_l)
            sx_, sy_ = q["x"], q["y"] + 30
        else:
            sx_, sy_ = pos(sim_l); sy_ += 28
        sx_ = min(max(sx_, 72), W - 72); sy_ = min(max(sy_, 142), H - 36)
        if sim[0] == "huascar":   # 05-12-2026: el Huáscar flota en la bahía, no en tierra
            sy_ = 100
        if sx_ - 78 < cxx + ancho_c and sx_ + 78 > cxx and sy_ - 110 < cyy + 46 and sy_ + 34 > cyy:   # no tapar el cartucho
            sy_ = max(sy_, cyy + 46 + 135) if cyy < H / 2 else min(sy_, cyy - 40)
        sim_xy = (sx_, sy_ - 45)
        nom_s = {"Cerro San Cristóbal": "Virgen del Cerro San Cristóbal", "Parque Nacional Torres del Paine": "Torres del Paine"}.get(sim_l["nombre"], sim_l["nombre"])
        nom_s = nom_s if len(nom_s) < 44 else nom_s[:42] + "…"   # 05-12-2026: «Arco de la Universidad de Concepción» entero
        anchoS = len(nom_s) * 6.6 + 34
        sx_ = min(max(sx_, anchoS / 2 + 6), W - anchoS / 2 - 6)
        sim_xy = (sx_, sy_ - 45)
        o.append(f'<g class="tm-simbolo" transform="translate({sx_:.0f} {sy_:.0f})"><g class="tm-sim-in"><ellipse cx="0" cy="-40" rx="78" ry="62" fill="url(#tmSim-{uid})"/>{SIMB[sim[0]]}'
                 f'<g class="tm-cinta" transform="translate(0 14)"><rect x="{-anchoS / 2:.0f}" y="0" width="{anchoS:.0f}" height="20" rx="10" fill="#0B1F3A"/><rect x="{-anchoS / 2 + 2:.0f}" y="2" width="{anchoS - 4:.0f}" height="16" rx="8" fill="none" stroke="#D9AE52"/>'
                 f'<text x="0" y="14" text-anchor="middle" class="tm-sim-t">★ {E(nom_s)}</text></g></g></g>')
        if sim_l.get("lejos"):
            for q in items_lejos:
                if q["l"] is sim_l:
                    q["x"], q["y"] = sx_ + 52, sy_ - 92
    # cada lugar: un dibujo con su número; si dos se pisan se separan un poco y una línea fina marca su punto real
    items = []
    if cen_es_lugar:
        x, y = pos(cen); imp = bool(_desc(cen["nombre"], textos_imp, ciudad))
        items.append({"l": cen, "x0": x, "y0": y, "x": x, "y": y, "r": 24 if imp else 21, "imp": imp})
    else:
        o.append(f'<g class="tm-pin" style="--i:0" tabindex="0" role="button" data-n="{E(cen.get("nombre", "Centro"))}" data-t="Centro de {E(ciudad)}"{_ficha(ciudad, cen)}><g transform="translate({cx - 10:.1f} {cy - 10:.1f}) scale(.62)">{DIB["centro"]}</g></g>')
    for l in orden:
        x, y = pos(l)
        imp = l["nombre"] in imp_n
        items.append({"l": l, "x0": x, "y0": y, "x": x, "y": y, "r": 24 if imp else 21, "imp": imp})
    for a in items:
        if sim_l is not None and a["l"] is sim_l and sim_xy:
            a["x"], a["y"], a["fijo"] = sim_xy[0] + 58, sim_xy[1] - 52, True
    for _ in range(300):
        mov = False
        for i, a in enumerate(items):
            for bb in items[i + 1:]:
                dx, dy = a["x"] - bb["x"], a["y"] - bb["y"]
                d = math.hypot(dx, dy) or 0.01
                m = a["r"] + bb["r"] + 5 - d
                if m > 0:
                    mov = True
                    ux, uy = (dx / d, dy / d) if d > 0.02 else (1.0, 0.0)
                    a["x"] += ux * m / 2; a["y"] += uy * m / 2; bb["x"] -= ux * m / 2; bb["y"] -= uy * m / 2
        for a in items:
            for q in items_lejos + [{"x": W - 36, "y": H - 52}] + ([{"x": sim_xy[0], "y": sim_xy[1], "rad": 64}, {"x": sim_xy[0] - 40, "y": sim_xy[1] + 70, "rad": 34}, {"x": sim_xy[0] + 40, "y": sim_xy[1] + 70, "rad": 34}] if sim_xy else []) + [{"x": cxx + i_ * 30 + 15, "y": cyy + 21, "rad": 34} for i_ in range(int(ancho_c // 30) + 1)]:
                dq = math.hypot(a["x"] - q["x"], a["y"] - q["y"]) or .01; mq = a["r"] + (q["rad"] if "rad" in q else 44 if q.get("km") else 26) - dq
                if mq > 0:
                    mov = True; a["x"] += (a["x"] - q["x"]) / dq * mq; a["y"] += (a["y"] - q["y"]) / dq * mq
            a["x"] = min(max(a["x"], a["r"] + 6), W - a["r"] - 6); a["y"] = min(max(a["y"], a["r"] + 6), H - a["r"] - 30)
        if not mov:
            break
    for i, a in enumerate(items, 1):
        l, x, y, r = a["l"], a["x"], a["y"], a["r"]
        t = _desc(l["nombre"], textos_imp + textos_atr, ciudad)
        t = t or (FICHAS.get(f"{ciudad}|{l['nombre']}") or {}).get("descripcion", "")
        guia = ""
        if math.hypot(x - a["x0"], y - a["y0"]) > r * .7:
            guia = f'<path d="M{a["x0"]:.1f} {a["y0"]:.1f}L{x:.1f} {y:.1f}" stroke="var(--oro)" stroke-width="1.2" fill="none"/><circle cx="{a["x0"]:.1f}" cy="{a["y0"]:.1f}" r="2.6" fill="var(--oro)"/>'
        a["n"] = i
        o.append(f'<g class="tm-pin{" imp" if a["imp"] else ""}" style="--i:{i}" tabindex="0" role="button" aria-label="{i}. {E(l["nombre"])}" data-n="{i}. {E(l["nombre"])}" data-t="{E(t)}"{_ficha(ciudad, l)}>{guia}'
                 f'{f"<circle class=tm-halo cx={x:.1f} cy={y:.1f} r={r + 7}></circle>" if a["imp"] else ""}<g class="tm-ico"><circle class="tm-disco" cx="{x:.1f}" cy="{y:.1f}" r="{r}"/>'
                 f'<g transform="translate({x - r * .74:.1f} {y - r * .74:.1f}) scale({r * 1.48 / 32:.3f})">{DIB.get(l.get("icono"), DIB["monumento"])}</g></g>'
                 f'<circle cx="{x + r * .78:.1f}" cy="{y - r * .78:.1f}" r="10" fill="var(--tinta)"/><text class="tm-num" x="{x + r * .78:.1f}" y="{y - r * .78 + 4.2:.1f}" text-anchor="middle">{i}</text></g>')
    for j, a in enumerate(items_lejos, len(items) + 1):
        l, x, y = a["l"], a["x"], a["y"]
        imp = l["nombre"] in {x2["nombre"] for x2 in datos["lugares"]} and bool(_desc(l["nombre"], textos_imp, ciudad))
        t = _desc(l["nombre"], textos_imp + textos_atr, ciudad)
        t = t or (FICHAS.get(f"{ciudad}|{l['nombre']}") or {}).get("descripcion", "")
        a["n"] = j; a["imp"] = imp
        o.append(f'<g class="tm-pin tm-lejos-p{" imp" if imp else ""}" style="--i:{j}" tabindex="0" role="button" aria-label="{j}. {E(l["nombre"])}, a unos {a["km"]} km" data-n="{j}. {E(l["nombre"])} (a unos {a["km"]} km)" data-t="{E(t)}"{_ficha(ciudad, l)}>'
                 f'<circle class="tm-disco" cx="{x:.1f}" cy="{y:.1f}" r="22" stroke-dasharray="4 3"/>'
                 f'<g transform="translate({x - 16:.1f} {y - 16:.1f})">{DIB.get(l.get("icono"), DIB["monumento"])}</g>'
                 f'<circle cx="{x + 17:.1f}" cy="{y - 17:.1f}" r="10" fill="var(--tinta)"/><text class="tm-num" x="{x + 17:.1f}" y="{y - 12.8:.1f}" text-anchor="middle">{j}</text>'
                 f'<text class="tm-et" x="{x:.1f}" y="{y + 36:.1f}" text-anchor="middle">{a["km"]} km</text></g>')
    items = items + items_lejos
    leyenda = "".join(f'<li class="{"imp" if a["imp"] else ""}"><b>{a["n"]}</b> {E(a["l"]["nombre"])}{f" · a {a[chr(107)+chr(109)]} km" if a.get("km") else ""}</li>' for a in items)
    # fauna y flora típicas de la zona, en los espacios libres (decorativas)
    ocup = [(q["x"], q["y"], q.get("r", 22) + 30) for q in items] + [(q["x"], q["y"] + 10, 52) for q in items_lejos] + [(W - 36, H - 52, 44), (cx, cy, 60)]
    ocup += [(cxx + i_ * 40, cyy + 21, 40) for i_ in range(int(ancho_c // 40) + 1)] + [(60, H - 18, 50)]
    if len(lados) > 1:
        ocup += [(tx2 + 8, ty2 + d_, 26) for d_ in range(-90, 91, 30)]
    if agua.get("tipo") and lado in ("oeste", "este"):
        ocup += [(tx + 8, ty + d_, 26) for d_ in range(-90, 91, 30)]
    elif agua.get("tipo") and lado in ("norte", "sur"):
        ocup += [(tx + d_, ty - 6, 26) for d_ in range(0, 200, 30)]
    if sim_xy:
        ocup += [(sim_xy[0], sim_xy[1] - 10, 80), (sim_xy[0] - 50, sim_xy[1] + 70, 40), (sim_xy[0] + 50, sim_xy[1] + 70, 40)]
    andes = lado0 != "este" and "Rapa" not in ciudad and "Hanga" not in ciudad
    def en_agua(x, y):
        return any((l_ == "oeste" and x < 80) or (l_ == "este" and x > W - 80) or (l_ == "norte" and y < 80) or (l_ == "sur" and y > H - 80) for l_ in lados)
    puestos = 0
    for nombre_d in DECOR.get(ciudad, []):
        if nombre_d not in FAUNA:
            continue
        dib, tipo, etiqueta = FAUNA[nombre_d]
        mejor, dm = None, 0
        for gx_ in range(40, W - 30, 22):
            for gy_ in range(36, H - 40, 22):
                agua_ = en_agua(gx_, gy_)
                if tipo == "mar" and not agua_:
                    continue
                if tipo != "mar" and (agua_ or (andes and gx_ > W - 90)):
                    continue
                if tipo == "cielo" and gy_ > H * .45:
                    continue
                dmin = min([math.hypot(gx_ - ox_, gy_ - oy_) - rr for ox_, oy_, rr in ocup] or [999])
                if dmin > dm:
                    mejor, dm = (gx_, gy_), dmin
        if not mejor or dm < 14:
            continue
        gx_, gy_ = mejor
        ocup.append((gx_, gy_, 46))
        clase = {"cielo": "dc-vuela", "mar": "dc-flota", "tierra": "dc-mece"}[tipo]
        o.append(f'<g class="tm-fauna" transform="translate({gx_ - 29:.0f} {gy_ - 29:.0f}) scale(1.45)"><title>{E(etiqueta)}</title><g class="{clase}" style="animation-delay:{-puestos * 1.3:.1f}s">{dib}</g></g>')
        puestos += 1
    # Marino, el personaje del boletín, recorre los imperdibles
    mx, my = pos(cen)
    ruta_rel = ""
    if len(orden) >= 1:
        pp = [pos(cen)] + [(a["x"], a["y"] + a["r"] - 2) for a in sorted([i for i in items if not i.get("km")], key=lambda q: q["n"])]
        ruta_rel = "M" + " ".join(f"{x - mx:.1f} {y - my:.1f}" if i == 0 else f"L{x - mx:.1f} {y - my:.1f}" for i, (x, y) in enumerate(pp))
    dur = max(6, 1.7 * (len(pp) - 1)) if ruta_rel else 0
    o.append(f'<g class="tm-marino" transform="translate({mx:.1f} {my:.1f})">' + (f'<animateMotion class="tm-anim" dur="{dur:.1f}s" begin="indefinite" fill="freeze" path="{ruta_rel}" calcMode="paced"/>' if ruta_rel else "")
             + f'<g transform="scale(.56)">{marino()}</g></g>')
    gx_ = min(max(mx - 20, 8), W - 210); gy_ = max(my - 108, 6)
    abajo = gx_ < cxx + ancho_c + 4 and gx_ + 200 > cxx and gy_ < cyy + 46 and gy_ + 40 > cyy   # 05-12-2026: el globo no tapa el cartucho
    if abajo:
        gy_ = my + 12
    cola = (f'<path d="M{mx - gx_ - 4:.1f} 1l6 -10 6 10" fill="#fff" stroke="#111" stroke-width="1.6"/><path d="M{mx - gx_ - 4.5:.1f} 2h13" stroke="#fff" stroke-width="3"/>' if abajo else
            f'<path d="M{mx - gx_ - 4:.1f} 29l6 10 6-10" fill="#fff" stroke="#111" stroke-width="1.6"/><path d="M{mx - gx_ - 4.5:.1f} 28h13" stroke="#fff" stroke-width="3"/>')
    o.append(f'<g transform="translate({gx_:.1f} {gy_:.1f})"><g class="tm-globo"><rect width="200" height="30" rx="15"/>{cola}'
             f'<text x="100" y="19.5" text-anchor="middle">¡Vamos a recorrer {E(ciudad if len(ciudad) < 15 else "la ciudad")}!</text></g></g>')
    if fondo_v:   # lo que ya viene pintado en el fondo
        plano = lambda t: (t.startswith(('<path class="tm-grid"', '<path class="tm-ola"', '<path class="tm-agua"'))
                           or (t.startswith('<path d="M') and 'fill="#A8977A"' in t)
                           or (t.startswith('<g class="es-') and not t.startswith('<g class="es-ruta')))
        o = [t for t in o if not plano(t)]
    o.append("</svg>")
    lj = " Los dibujos con borde punteado están fuera del mapa: se muestran en el borde, en su dirección real, con la distancia desde el centro." if lejos else ""
    return (f'<figure class="tur-mapa" aria-label="Mapa de {E(ciudad)}" data-mx="{((min([mx] + [q["x"] for q in items]) + max([mx] + [q["x"] for q in items])) / 2) / W:.3f}"><div class="tm-lienzo">{"".join(o)}</div><p class="tm-desliza">Desliza el mapa hacia los lados</p><div class="tm-info" hidden></div><ol class="tm-ley">{leyenda}</ol>'
            f'<figcaption class="tm-cap">Toca un dibujo para ver qué es. En dorado, los imperdibles; el punto dorado chico marca la ubicación exacta cuando el dibujo se corrió para no tapar a otro; la línea punteada es un recorrido sugerido.{lj} Ubicaciones según Wikipedia; mapa ilustrativo, no a escala exacta. Los animales y plantas son dibujos decorativos de la fauna y flora típicas de la zona.</figcaption></figure>')

CSS += ES.CSS

CSS += """
.tm-sim-t{font:700 11.5px var(--sans);fill:#F4EFE3;letter-spacing:.02em}
.tm-sim-in{transform-box:fill-box;transform-origin:50% 100%}.tur-mapa .tm-sim-in{opacity:0}
.tur-mapa.ver .tm-sim-in{animation:tmSim .9s cubic-bezier(.2,.9,.3,1.3) .3s forwards}
@keyframes tmSim{from{opacity:0;transform:scale(.6) translateY(20px)}to{opacity:1;transform:none}}
@media (prefers-reduced-motion:reduce){.tur-mapa .tm-sim-in{opacity:1}}
"""
