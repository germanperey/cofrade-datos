// ---------- «¡Sé-tantos! Felices y Plenos» (27-12-2026) ----------
// Germán (27-12 18:11): «una nueva sección denominada "Sé-tantos! Felices y Plenos" (consistente en todo lo que buscan y necesitan
// personas de la tercera edad... "Sé-tantos!" alude a personas de sesenta y setenta años)... Panoramas; Cuidados médicos; Alimentación;
// Vida Social; Deporte; Desarrollo de habilidades; etc.». Piloto aprobado el 27-12 19:16 («Quedó perfecta la sección... Agrégale después
// de la sección "Tendencias y Datos"») con sus observaciones: los 3 botones en una fila, «Emergencias y contacto» con Vacunatorios y
// Transporte municipal, los temas en una sola fila con flecha «›», y solo 4 noticias con el botón «Ver (+)» (regla 641).
// Datos: datos/setantos.json (lo renueva cada mañana la tarea «¡Sé-tantos! · Cofrade News»). Cada ficha con fuente oficial o reconocida
// y su fecha de revisión; nada vencido (regla 432); salud solo de fuentes oficiales; seguridad solo como prevención (regla 174).
// Lleva data-no-tr como «Tendencias y Datos» (regla 569): el traductor en vivo la traduce entera a los otros 4 idiomas.
const ST_ON = true;   // 27-12-2026 19:16, Germán: «Agrégale después de la sección "Tendencias y Datos"»
const ST_POR = 4;   // noticias a la vista; «Ver (+)» suma 4 más
const ST_TEMAS = {
  panoramas: ["Panoramas", "M3 21h18M5 21V10l7-5 7 5v11M9 21v-6h6v6"],
  viajes: ["Recorre Chile", "M9 4 3 6v14l6-2 6 2 6-2V4l-6 2zM9 4v14M15 6v14"],   // 27-12 22:15, Germán: «"Recorre Chile con Sé-tantos"» (regla 643)
  salud: ["Cuidados médicos", "M19 14c1.5-1.5 3-3.2 3-5.5A5.5 5.5 0 0 0 16.5 3c-1.8 0-3 .5-4.5 2-1.5-1.5-2.7-2-4.5-2A5.5 5.5 0 0 0 2 8.5c0 2.3 1.5 4 3 5.5l7 7z"],
  comida: ["Alimentación", "M3 11h18a9 9 0 0 1-18 0zM7 7c0-2 2-2 2-4M12 7c0-2 2-2 2-4M17 7c0-2 2-2 2-4"],
  social: ["Vida social", "M9 4.5a3.5 3.5 0 1 1 0 7 3.5 3.5 0 0 1 0-7zM2 21c0-3.9 3.1-7 7-7s7 3.1 7 7M16 4.5a3.5 3.5 0 0 1 0 7M19 14.5c1.8 1.1 3 3.4 3 6.5"],
  deporte: ["Deporte", "M13 2a2 2 0 1 1 0 4 2 2 0 0 1 0-4zM7 21l3-6 3 2v4M9 11l2-4 4 3 3 1M11 7l-4 2-2 3"],
  aprender: ["Aprender", "M2 8l10-5 10 5-10 5zM6 10v5c3 2.5 9 2.5 12 0v-5"],
  beneficios: ["Beneficios y trámites", "M3 6h18v13H3zM3 10h18M7 15h4"],
  seguridad: ["Seguridad", "M12 22s8-4 8-10V5l-8-3-8 3v7c0 6 8 10 8 10z"],
};
// «Enviar a mis papás o abuelos» (regla 643): imagen previa aprobada el 27-12 22:19 con una corrección, «En 1 sola fila» los 4 destinatarios.
// Pensado para los hijos de 35 a 55 años que leen el boletín: con un toque le mandan la sección a sus papás por WhatsApp.
const ST_LINK = "https://" + DOMINIO + "/setantos";   // ruta corta que lleva a /edicion#setantos
const ST_FAM = [["Mamá", "Mamá, te mando", "la puedes"], ["Papá", "Papá, te mando", "la puedes"], ["Mis papás", "Papás, les mando", "la pueden"], ["Abuelos", "Abuelos, les mando", "la pueden"]];
function stMsg(f) { return `${f[1]} esta sección de Cofrade News con panoramas, salud y beneficios para personas de 60 y 70 años. Es gratis y ${f[2]} escuchar: ${ST_LINK}`; }
const ST_MES = ["enero", "febrero", "marzo", "abril", "mayo", "junio", "julio", "agosto", "septiembre", "octubre", "noviembre", "diciembre"];
// «Emergencias y contacto» (verificado el 27-12-2026: Fono Mayor en Ventanilla Única Social, actualizado el 19-11-2026; Salud Responde 24 horas
// en Minsal; buscador de vacunatorios del Minsal). La tarea diaria los revisa; si un número cambia, se corrige aquí.
const ST_FONOS = [
  ["tel:800400035", "Fono Mayor (gratis)", "800 400 035", "Orientación y buen trato · lunes a viernes, 9:00 a 18:00", "M22 16.9v3a2 2 0 0 1-2.2 2 19.8 19.8 0 0 1-8.6-3.1 19.5 19.5 0 0 1-6-6A19.8 19.8 0 0 1 2.1 4.2 2 2 0 0 1 4.1 2h3a2 2 0 0 1 2 1.7c.1.9.4 1.8.7 2.7a2 2 0 0 1-.5 2.1L8 9.8a16 16 0 0 0 6 6l1.3-1.3a2 2 0 0 1 2.1-.4c.9.3 1.8.6 2.7.7a2 2 0 0 1 1.7 2z", ""],
  ["tel:6003607777", "Salud Responde", "600 360 7777", "Dudas de salud, las 24 horas", "M19 14c1.5-1.5 3-3.2 3-5.5A5.5 5.5 0 0 0 16.5 3c-1.8 0-3 .5-4.5 2-1.5-1.5-2.7-2-4.5-2A5.5 5.5 0 0 0 2 8.5c0 2.3 1.5 4 3 5.5l7 7z", ""],
  ["tel:131", "Ambulancia SAMU", "131", "Emergencias médicas", "M12 5v14M5 12h14", ""],
  ["https://diprece.minsal.cl/wp-content/uploads/2026/02/puntosvacunacion.html", "Vacunatorios", "Buscar el más cercano", "Por región y comuna, con horarios · buscador del Minsal", "m18 2 4 4M17 7l3-3M19 9 8.7 19.3a2.4 2.4 0 0 1-3.4 0l-.6-.6a2.4 2.4 0 0 1 0-3.4L15 5M9 11l4 4M5 19l-3 3M14 4l6 6", "az"],
  ["#st-transporte-municipal", "Transporte municipal", "Buses y traslados gratis", "Ejemplos y cómo pedirlo en tu municipio", "M7 3h10a3 3 0 0 1 3 3v11H4V6a3 3 0 0 1 3-3zM4 11h16M8 21v-4M16 21v-4M8 14h.01M16 14h.01", "az"],
];

async function stLeer(ctx) {
  try {
    const r = await desdeGitHub("datos/setantos.json", 900, ctx, null, 600);
    if (!r) return null;
    const d = await r.json();
    return d && Array.isArray(d.fichas) ? d : null;
  } catch (e) { return null; }
}
function stEsc(s) { return String(s == null ? "" : s).replace(/[&<>"]/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c])); }
function stTxt(s) { return stEsc(s).replace(/\*\*([^*]{1,120})\*\*/g, "<b>$1</b>"); }   // «**Museo Histórico Nacional**» → negrita
function stFecha(f) { const m = /^(\d{4})-(\d{2})-(\d{2})$/.exec(f || ""); return m ? `${+m[3]} de ${ST_MES[+m[2] - 1]} de ${m[1]}` : ""; }
function stCorta(f) { const m = /^(\d{4})-(\d{2})-(\d{2})$/.exec(f || ""); return m ? `${m[3]}-${m[2]}-${m[1]}` : ""; }
function stUrl(u) { return /^https?:\/\//.test(u || ""); }
function stValida(t, hoy) {
  return t && t.id && /^[a-z0-9-]{3,60}$/.test(t.id) && Array.isArray(t.temas) && t.temas.length && t.temas.every((k) => ST_TEMAS[k]) && t.titulo
    && Array.isArray(t.puntos) && t.puntos.length && Array.isArray(t.fuentes) && t.fuentes.some((f) => stUrl(f.u))
    && /^\d{4}-\d{2}-\d{2}$/.test(t.revisado || "") && t.revisado <= hoy && (!t.vence || t.vence >= hoy);
}
function stFichas(d, hoy) { return ((d && d.fichas) || []).filter((t) => stValida(t, hoy)); }
function stEsencial(d, hoy) { return ((d && d.esencial) || []).filter((e) => e && e.t && (!e.vence || e.vence >= hoy)).slice(0, 3); }
const ST_SVG = (p, w = 18) => `<svg width="${w}" height="${w}" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="${p}"/></svg>`;
const ST_CSS = `<style id="stCss">#setantos{--st-esc:1}
#setantos .st-cuerpo{font-size:calc(1em * var(--st-esc))}
#setantos .st-lema{margin:4px 0 16px;color:var(--gris,#5b6678);max-width:62ch}
#setantos .st-barra{display:grid;grid-template-columns:repeat(3,1fr);gap:8px;margin:0 0 20px}
#setantos .st-btn{min-height:44px;border-radius:22px;border:1.5px solid #B8892B;background:transparent;color:inherit;font-weight:700;font-family:inherit;font-size:15px;cursor:pointer;display:inline-flex;align-items:center;justify-content:center;gap:8px;text-decoration:none;padding:0 18px;transition:background-color .15s ease}
#setantos .st-btn:hover,#setantos .st-chip:hover{background:rgba(184,137,43,.14)}
#setantos .st-btn:focus-visible,#setantos .st-chip:focus-visible,#setantos a:focus-visible,#setantos .st-fl:focus-visible{outline:3px solid #B8892B;outline-offset:2px}
#setantos .st-btn[aria-pressed=true],#setantos .st-chip[aria-pressed=true]{background:#0B1F3A;border-color:#0B1F3A;color:#F4EEDF}
#setantos .st-barra .st-btn{flex-direction:column;gap:4px;min-height:64px;padding:0 6px;font-size:13px;border-radius:18px;text-align:center}
#setantos .st-lg{display:none}
@media(min-width:620px){#setantos .st-barra{display:flex}#setantos .st-barra .st-btn{flex-direction:row;min-height:46px;padding:0 18px;font-size:15px;border-radius:23px;gap:8px}#setantos .st-lg{display:inline}#setantos .st-ct{display:none}}
#setantos .st-esen{border:1px solid var(--linea,#e6dfcf);background:rgba(184,137,43,.08);border-radius:16px;padding:16px 18px 6px;margin:0 0 22px}
#setantos .st-esen h3,#setantos .st-ft{font:700 clamp(18px,1.6vw,20px)/1.3 "Iowan Old Style","Palatino Linotype","Book Antiqua",Palatino,Georgia,serif;margin:0 0 10px;color:#0B1F3A}
#setantos .st-esen ol{margin:0;padding-left:1.3em}#setantos .st-esen li{margin:0 0 12px;line-height:1.5}#setantos .st-esen li b{display:block}
#setantos .st-vig{display:inline-block;white-space:nowrap;font-weight:700;font-size:12.5px;padding:2px 9px;border-radius:10px;background:#E4F3EA;color:#1E6B45;margin-top:4px}
#setantos .st-fonos{display:grid;gap:10px;margin:0 0 24px;grid-template-columns:repeat(auto-fit,minmax(270px,1fr))}
#setantos a.st-fono{display:flex;gap:14px;align-items:center;border:1px solid var(--linea,#e6dfcf);background:var(--papel,#fff);border-radius:16px;padding:12px 16px;text-decoration:none;color:inherit;min-height:72px}
#setantos a.st-fono:hover{border-color:#B8892B}
#setantos .st-ic{flex:none;width:44px;height:44px;border-radius:50%;background:#B8892B;color:#fff;display:grid;place-items:center}#setantos .st-ic.az{background:#0B1F3A}
#setantos .st-fono small{display:block;color:var(--gris,#5b6678);font-size:13px;line-height:1.35}#setantos .st-fono b{display:block;font-size:21px;letter-spacing:.02em;line-height:1.25}#setantos .st-fono b.st-x{font-size:17px;letter-spacing:0}
#setantos .st-chw{position:relative;margin:0 0 18px}
#setantos .st-chips{display:flex;flex-wrap:nowrap;gap:10px;overflow-x:auto;scroll-behavior:smooth;scrollbar-width:none;padding:2px 2px 4px}#setantos .st-chips::-webkit-scrollbar{display:none}
#setantos .st-chip{flex:none;white-space:nowrap;min-height:44px;padding:0 16px;border-radius:22px;border:1.5px solid #B8892B;background:transparent;color:inherit;font-weight:700;font-family:inherit;font-size:15px;cursor:pointer;display:inline-flex;align-items:center;gap:7px}
#setantos .st-chip svg{color:#B8892B}#setantos .st-chip[aria-pressed=true] svg{color:inherit}
#setantos .st-fl{position:absolute;top:0;bottom:4px;width:60px;border:0;cursor:pointer;display:flex;align-items:center;padding:0;color:#0B1F3A}
#setantos .st-fl span{width:44px;height:44px;border-radius:50%;background:var(--papel,#fff);border:1.5px solid #B8892B;display:grid;place-items:center;box-shadow:0 1px 4px rgba(0,0,0,.12)}
#setantos .st-fl.der{right:0;justify-content:flex-end;background:linear-gradient(90deg,transparent,var(--papel,#fbf8f1) 45%)}
#setantos .st-fl.izq{left:0;justify-content:flex-start;background:linear-gradient(270deg,transparent,var(--papel,#fbf8f1) 45%)}#setantos .st-fl[hidden]{display:none}
#setantos .st-g{display:grid;gap:16px}@media(min-width:900px){#setantos .st-g{grid-template-columns:repeat(2,1fr)}}
#setantos article.st-t{border:1px solid var(--linea,#e6dfcf);border-radius:16px;padding:18px 18px 14px;background:var(--papel,#fff);display:flex;flex-direction:column}#setantos article.st-t[hidden]{display:none}
#setantos .st-cat{display:inline-flex;align-items:center;gap:7px;font-weight:800;font-size:13px;letter-spacing:.02em;color:#8a6418;margin-bottom:8px}#setantos .st-cat svg{flex:none;color:#B8892B}
#setantos article.st-t h3{font:700 clamp(18px,1.5vw,20px)/1.28 "Iowan Old Style","Palatino Linotype","Book Antiqua",Palatino,Georgia,serif;margin:0 0 6px;color:#0B1F3A}
#setantos .st-baj{margin:0 0 10px;color:var(--gris,#5b6678)}
#setantos ul.st-p{margin:0 0 10px;padding-left:20px}#setantos ul.st-p li{margin:7px 0;line-height:1.5}
#setantos a.st-ir{align-self:flex-start;margin:4px 0 12px}
#setantos .st-pie{margin-top:auto;padding-top:10px;border-top:1px solid var(--linea,#e6dfcf);font-size:13px;color:var(--gris,#5b6678)}
#setantos .st-pie a{color:inherit;font-weight:700;text-decoration:underline;text-underline-offset:2px;display:inline-block;padding:3px 0}#setantos .st-rev{display:block;margin-top:4px}
#setantos .st-masw{display:flex;justify-content:center;margin:16px 0 4px}#setantos .st-masw[hidden]{display:none}#setantos .st-vermas{min-width:170px}
#setantos .st-fam{border:2px solid #1F7A4D;background:#EEF7F1;border-radius:18px;padding:18px 16px 12px;margin:0 0 24px}
#setantos .st-fam h3{font:700 clamp(19px,1.7vw,22px)/1.25 "Iowan Old Style","Palatino Linotype","Book Antiqua",Palatino,Georgia,serif;margin:0 0 6px;color:#0B1F3A}
#setantos .st-fam>p{margin:0 0 14px;color:#3d4757;line-height:1.5}
#setantos .st-para{display:grid;grid-template-columns:repeat(4,minmax(0,1fr));gap:6px;margin:0 0 12px}
#setantos .st-pc{min-height:44px;min-width:0;border-radius:22px;border:1.5px solid #1F7A4D;background:#fff;color:#1F7A4D;font-family:inherit;font-weight:700;font-size:15px;line-height:1.1;padding:0 4px;white-space:nowrap;cursor:pointer}
@media(max-width:420px){#setantos .st-pc{font-size:13.5px;padding:0 2px}}
@media(max-width:380px){#setantos .st-fam{padding:16px 12px 10px}#setantos .st-para{gap:5px}#setantos .st-pc{font-size:13px;padding:0 1px;letter-spacing:-.01em}}
#setantos .st-pc[aria-pressed=true]{background:#1F7A4D;color:#fff}
#setantos .st-pc:focus-visible,#setantos .st-wa:focus-visible,#setantos .st-cop:focus-visible,#setantos .st-sel:focus-visible{outline:3px solid #B8892B;outline-offset:2px}
#setantos a.st-wa{display:flex;align-items:center;justify-content:center;gap:10px;min-height:56px;border-radius:28px;background:#1F7A4D;color:#fff;font-weight:800;font-size:17px;text-decoration:none;padding:0 14px;text-align:center}
#setantos a.st-wa:hover{background:#185f3c}
#setantos .st-prev{background:#fff;border:1px solid #cfe3d6;border-radius:14px;padding:12px 14px;margin:12px 0 4px;font-size:15px;line-height:1.45;overflow-wrap:anywhere}
#setantos .st-prev small{display:block;color:#5b6678;font-size:13px;margin-bottom:4px}
#setantos .st-cop{display:block;margin:0 auto;background:none;border:0;color:#1F7A4D;font-family:inherit;font-weight:700;font-size:15px;text-decoration:underline;text-underline-offset:3px;min-height:44px;padding:0 12px;cursor:pointer}
#setantos .st-com{border:1px solid var(--linea,#e6dfcf);border-radius:16px;padding:16px 16px 6px;margin:22px 0 0}#setantos .st-com[hidden]{display:none}
#setantos .st-com>p{margin:0 0 12px;color:var(--gris,#5b6678)}
#setantos .st-sel{width:100%;max-width:420px;min-height:48px;border-radius:12px;border:1.5px solid #B8892B;background:var(--papel,#fff);color:inherit;font-family:inherit;font-size:17px;padding:0 12px;margin:0 0 12px}
#setantos ul.st-cl{margin:0 0 12px;padding-left:20px}#setantos ul.st-cl li{margin:0 0 10px;line-height:1.5}#setantos ul.st-cl li b{display:block}
#setantos ul.st-cl a,#setantos .st-tip a{color:inherit;font-weight:700;text-decoration:underline;text-underline-offset:2px}
#setantos .st-tip{background:rgba(184,137,43,.08);border-radius:12px;padding:12px 14px;margin:0 0 12px;line-height:1.5}
#setantos .st-com .st-btn{margin:0 0 12px}
html.oscuro #setantos .st-fam,html[data-theme=dark] #setantos .st-fam{background:transparent}
html.oscuro #setantos .st-fam h3,html[data-theme=dark] #setantos .st-fam h3,html.oscuro #setantos .st-fam>p,html[data-theme=dark] #setantos .st-fam>p{color:inherit}
html.oscuro #setantos .st-pc,html[data-theme=dark] #setantos .st-pc,html.oscuro #setantos .st-prev,html[data-theme=dark] #setantos .st-prev{background:transparent;color:inherit}
html.oscuro #setantos .st-pc[aria-pressed=true],html[data-theme=dark] #setantos .st-pc[aria-pressed=true]{background:#1F7A4D;color:#fff}
html.oscuro #setantos .st-cop,html[data-theme=dark] #setantos .st-cop{color:#7fd1a5}
#setantos .st-nota{margin:18px 0 0;font-size:14px;color:var(--gris,#5b6678)}
html.oscuro #setantos article.st-t h3,html[data-theme=dark] #setantos article.st-t h3,html.oscuro #setantos .st-esen h3,html[data-theme=dark] #setantos .st-esen h3,html.oscuro #setantos .st-ft,html[data-theme=dark] #setantos .st-ft{color:inherit}
html.oscuro #setantos article.st-t,html[data-theme=dark] #setantos article.st-t,html.oscuro #setantos a.st-fono,html[data-theme=dark] #setantos a.st-fono{background:transparent}
html.oscuro #setantos .st-ic.az,html[data-theme=dark] #setantos .st-ic.az{background:#33476A}
html.oscuro #setantos .st-fl,html[data-theme=dark] #setantos .st-fl{color:inherit}
html.oscuro #setantos .st-fl span,html[data-theme=dark] #setantos .st-fl span{background:#152033}
html.oscuro #setantos .st-fl.der,html[data-theme=dark] #setantos .st-fl.der{background:linear-gradient(90deg,transparent,#0E1522 45%)}
html.oscuro #setantos .st-fl.izq,html[data-theme=dark] #setantos .st-fl.izq{background:linear-gradient(270deg,transparent,#0E1522 45%)}
@media print{#setantos .st-barra,#setantos .st-chw,#setantos .st-masw,#setantos .st-fam,#setantos .st-com{display:none}}</style>`;
function stFicha(t, k) {
  const [cn, ic] = ST_TEMAS[t.temas[0]];
  const fu = t.fuentes.filter((f) => stUrl(f.u)).map((f) => `<a href="${stEsc(f.u)}" target="_blank" rel="noopener">${stEsc(f.n)}</a>`).join(" · ");
  const b = t.boton && stUrl(t.boton.u) ? `<a class="st-btn st-ir" data-voz="no" href="${stEsc(t.boton.u)}" target="_blank" rel="noopener">${stEsc(t.boton.t || "Ir a la fuente")}</a>`
    : t.boton && /^tel:\d{3,12}$/.test(t.boton.u || "") ? `<a class="st-btn st-ir" data-voz="no" href="${stEsc(t.boton.u)}">${stEsc(t.boton.t)}</a>` : "";
  return `<article class="st-t" id="st-${stEsc(t.id)}" data-t="${stEsc(t.temas.join(" "))}"${k >= ST_POR ? " hidden" : ""}><div class="st-cat">${ST_SVG(ic)}${stEsc(t.etiqueta || cn)}</div>
<h3>${stEsc(t.titulo)}</h3>${t.bajada ? `<p class="st-baj">${stTxt(t.bajada)}</p>` : ""}<ul class="st-p">${t.puntos.map((p) => `<li>${stTxt(p)}</li>`).join("")}</ul>${b}
<div class="st-pie" data-voz="no">${t.plazo && t.vence ? `<span class="st-vig">Hasta el ${stCorta(t.vence)}</span><br>` : ""}Fuente: ${fu}<span class="st-rev">Revisado el ${stFecha(t.revisado)}</span></div></article>`;
}
// Regla 647: «Escuchar esta sección» espera a que llegue el índice de la voz grabada (Catalina, Emma…) antes de saltar a la sección;
// si saltaba de inmediato, las primeras frases salían con la voz del aparato (robótica, británica en inglés).
const ST_JS = `<script>(function(){var S=document.getElementById('setantos');if(!S||S.__st)return;S.__st=1;var D=document,POR=${ST_POR},lim=POR,filtro='todo';
var arts=[].slice.call(S.querySelectorAll('article.st-t')),chips=[].slice.call(S.querySelectorAll('.st-chip')),masW=S.querySelector('.st-masw');
function pinta(){var ok=arts.filter(function(a){return filtro==='todo'||(' '+a.getAttribute('data-t')+' ').indexOf(' '+filtro+' ')>=0});arts.forEach(function(a){a.hidden=true});ok.forEach(function(a,i){a.hidden=i>=lim});if(masW)masW.hidden=ok.length<=lim}
chips.forEach(function(c){c.addEventListener('click',function(){filtro=c.getAttribute('data-f');lim=POR;chips.forEach(function(x){x.setAttribute('aria-pressed',x===c?'true':'false')});pinta()})});
if(masW)masW.querySelector('button').addEventListener('click',function(){var p=lim;lim+=POR;pinta();var v=arts.filter(function(a){return!a.hidden});if(v[p]){var h=v[p].querySelector('h3');h.setAttribute('tabindex','-1');try{h.focus({preventScroll:true})}catch(e){}}});
var fila=S.querySelector('.st-chips'),fd=S.querySelector('.st-fl.der'),fi=S.querySelector('.st-fl.izq');
function fl(){if(!fila)return;var m=fila.scrollWidth-fila.clientWidth;fi.hidden=fila.scrollLeft<8;fd.hidden=m<=8||fila.scrollLeft>=m-8}
if(fila){fd.addEventListener('click',function(){fila.scrollBy({left:fila.clientWidth*.7})});fi.addEventListener('click',function(){fila.scrollBy({left:-fila.clientWidth*.7})});fila.addEventListener('scroll',fl,{passive:true});addEventListener('resize',fl);fl()}
[].forEach.call(S.querySelectorAll('a.st-fono[href^="#st-"]'),function(a){a.addEventListener('click',function(){var t=D.getElementById(a.getAttribute('href').slice(1));if(!t)return;var c=S.querySelector('.st-chip[data-f=todo]');if(c)c.click();var k=arts.indexOf(t);if(k>=lim){lim=Math.ceil((k+1)/POR)*POR;pinta()}})});
var big=S.querySelector('[data-st=letra]');big.addEventListener('click',function(){var on=big.getAttribute('aria-pressed')!=='true';big.setAttribute('aria-pressed',on?'true':'false');S.style.setProperty('--st-esc',on?'1.2':'1')});
S.querySelector('[data-st=oir]').addEventListener('click',function(){var A=window.__cnVozAPI;if(A&&A.secciones){var k=-1;A.secciones().forEach(function(s,i){if(s[1]==='setantos')k=i});if(k>=0){A.encender(false);var t0=Date.now();(function va(){var n=null;try{n=A.neuro&&A.neuro()}catch(e){}if((n&&n.modo)||Date.now()-t0>3000){A.ordenar({tipo:'sec',k:k});return}setTimeout(va,120)})();return}}var B=D.getElementById('cnVozMenu');if(B)B.click()});
S.querySelector('[data-st=comp]').addEventListener('click',function(){var d={title:'¡Sé-tantos! Felices y Plenos · Cofrade News',text:'Panoramas, salud, deporte y beneficios para personas de 60 y 70 años, gratis cada día en Cofrade News.',url:location.origin+'/edicion#setantos'};if(navigator.share){navigator.share(d).catch(function(){})}else{window.open('https://wa.me/?text='+encodeURIComponent(d.text+' '+d.url),'_blank','noopener')}});
var fam=S.querySelector('.st-fam');if(fam){var M=${JSON.stringify(ST_FAM.map(stMsg)).replace(/</g, "\\u003c")},pcs=[].slice.call(fam.querySelectorAll('.st-pc')),wa=fam.querySelector('.st-wa'),pv=fam.querySelector('.st-prev span');
function msg(i){pcs.forEach(function(b,j){b.setAttribute('aria-pressed',j===i?'true':'false')});pv.textContent=M[i];wa.href='https://wa.me/?text='+encodeURIComponent(M[i])}
pcs.forEach(function(b,i){b.addEventListener('click',function(){msg(i)})});
var cop=fam.querySelector('.st-cop');cop.addEventListener('click',function(){var u=${JSON.stringify(ST_LINK)},t0=cop.textContent;function ok(){cop.textContent='¡Enlace copiado!';setTimeout(function(){cop.textContent=t0},2200)}
if(navigator.clipboard&&navigator.clipboard.writeText){navigator.clipboard.writeText(u).then(ok,function(){window.prompt('Copia este enlace:',u)})}else{window.prompt('Copia este enlace:',u)}})}
function stCom(){var T=window.__cnTcm,cw=S.querySelector('.st-com');if(!T||!cw||cw.__ok)return;cw.__ok=1;var sel=D.getElementById('stCom'),R=D.getElementById('stComR'),G={};
function e(s){return String(s==null?'':s).replace(/[&<>"']/g,function(c){return{'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]})}
T.C.forEach(function(c){(G[c[2]]=G[c[2]]||[]).push(c)});T.reg.forEach(function(r){if(!G[r])return;var og=D.createElement('optgroup');og.label=r==='Metropolitana'?'Región Metropolitana':'Región de '+r;G[r].forEach(function(c){og.appendChild(new Option(c[1],c[0]))});sel.appendChild(og)});
function ver(id){if(!id){sel.value='';R.innerHTML='';return}sel.value=id;var n=T.nom(id);R.innerHTML='<p>Buscando las noticias de '+e(n)+'…</p>';
T.datos().then(function(d){if(sel.value!==id)return;var ns=((d&&d.noticias||{})[id]||[]).filter(T.vig).slice(0,3);
R.innerHTML=(ns.length?'<ul class="st-cl">'+ns.map(function(x){return '<li><b>'+e(x.h)+'</b>'+e(x.p||'')+(x.vt?' <span class="st-vig">'+e(x.vt)+'</span>':'')+(/^https?:\\/\\//.test(x.u||'')?' <a href="'+e(x.u)+'" target="_blank" rel="noopener">Ver la fuente</a>':'')+'</li>'}).join('')+'</ul>':'<p>Hoy no hay noticias vigentes de la Municipalidad de '+e(n)+'. Cada mañana revisamos su página oficial.</p>')
+'<p class="st-tip"><b>Un consejo:</b> en la Municipalidad de '+e(n)+' pregunta por la oficina o el programa de personas mayores. Ahí te cuentan de talleres, clubes, paseos y ayudas, y del transporte gratis si tu comuna lo tiene.</p><a class="st-btn" href="/comuna/'+e(id)+'">Ver todas las noticias de '+e(n)+'</a>'})}
sel.addEventListener('change',function(){if(sel.value)T.elegir(sel.value);else T.volver()});D.addEventListener('cn-comuna',function(ev){ver(ev.detail||'')});
var g=null;try{g=localStorage.getItem('cn-comuna')}catch(er){}if(g&&T.nom(g)!==g)ver(g);cw.hidden=false}
if(window.__cnTcm)stCom();else D.addEventListener('DOMContentLoaded',stCom);
pinta()})()</script>`;
function stSeccion(n, d, hoy) {
  const F = stFichas(d, hoy);
  if (!F.length) return "";   // sin fichas vigentes no se muestra la sección (nunca una caja vacía)
  const E = stEsencial(d, hoy), usados = Object.keys(ST_TEMAS).filter((k) => F.some((t) => t.temas.includes(k)));
  const esen = E.length ? `<div class="st-esen"><h3>Lo esencial de hoy</h3><ol>${E.map((e) => `<li><b>${stEsc(e.t)}</b>${e.d ? stEsc(e.d) : ""}${e.etq ? ` <span class="st-vig" data-voz="no">${stEsc(e.etq)}</span>` : ""}</li>`).join("")}</ol></div>` : "";
  const fonos = `<h3 class="st-ft" id="stFonos">Emergencias y contacto</h3><div class="st-fonos" aria-labelledby="stFonos">${ST_FONOS.filter((f) => !/^#st-/.test(f[0]) || F.some((t) => "#st-" + t.id === f[0])).map((f) => `<a class="st-fono" href="${stEsc(f[0])}"${stUrl(f[0]) ? ' target="_blank" rel="noopener"' : ""}><span class="st-ic${f[5] ? " " + f[5] : ""}">${ST_SVG(f[4], 22)}</span><span><small>${stEsc(f[1])}</small><b${/\d/.test(f[2]) ? "" : ' class="st-x"'}>${stEsc(f[2])}</b><small>${stEsc(f[3])}</small></span></a>`).join("")}</div>`;
  const chips = `<div class="st-chw" data-voz="no"><button class="st-fl izq" type="button" aria-label="Ver temas anteriores" hidden><span>${ST_SVG("m15 18-6-6 6-6", 20)}</span></button><div class="st-chips" role="group" aria-label="Elige un tema"><button class="st-chip" type="button" data-f="todo" aria-pressed="true">Todos</button>${usados.map((k) => `<button class="st-chip" type="button" data-f="${k}" aria-pressed="false">${ST_SVG(ST_TEMAS[k][1])}${ST_TEMAS[k][0]}</button>`).join("")}</div><button class="st-fl der" type="button" aria-label="Ver más temas"><span>${ST_SVG("m9 18 6-6-6-6", 20)}</span></button></div>`;
  const fam = `<div class="st-fam" data-voz="no"><h3>¿Tienes papás o abuelos de 60 o 70 años?</h3><p>Mándales esta sección: panoramas, salud y beneficios para ellos, gratis cada mañana y con voz para escucharla.</p>
<div class="st-para" role="group" aria-label="¿A quién se lo mandas?">${ST_FAM.map((f, i) => `<button class="st-pc" type="button" aria-pressed="${i ? "false" : "true"}">${f[0]}</button>`).join("")}</div>
<a class="st-wa" href="https://wa.me/?text=${encodeURIComponent(stMsg(ST_FAM[0]))}" target="_blank" rel="noopener">${ST_SVG("M7.9 20A9 9 0 1 0 4 16.1L2 22z", 22)}Enviar a mis papás o abuelos</a>
<div class="st-prev"><small>Así llega el mensaje por WhatsApp:</small><span aria-live="polite">${stEsc(stMsg(ST_FAM[0]))}</span></div><button class="st-cop" type="button">Copiar el enlace</button></div>`;
  const com = `<div class="st-com" data-voz="no" hidden><h3 class="st-ft">Sé-tantos en tu comuna</h3><p>Elige tu comuna y te mostramos lo que informa hoy tu municipalidad.</p>
<label class="st-ft" for="stCom" style="font-size:16px;display:block;margin:0 0 6px">Tu comuna</label><select id="stCom" class="st-sel"><option value="">Elige tu comuna</option></select><div id="stComR" aria-live="polite"></div></div>`;
  const barra = `<div class="st-barra" data-voz="no"><button class="st-btn" type="button" data-st="letra" aria-pressed="false">${ST_SVG("M4 19 9.5 5h1L16 19M6.3 14h7.4M17 10h5M19.5 7.5v5", 20)}<span class="st-lg">Letra más grande</span><span class="st-ct">Letra grande</span></button><button class="st-btn" type="button" data-st="oir">${ST_SVG("M11 5 6 9H3v6h3l5 4zM15.5 8.5a5 5 0 0 1 0 7M18.5 5.5a9 9 0 0 1 0 13", 20)}<span class="st-lg">Escuchar esta sección</span><span class="st-ct">Escuchar</span></button><button class="st-btn" type="button" data-st="comp">${ST_SVG("M18 2a3 3 0 1 1 0 6 3 3 0 0 1 0-6zM6 9a3 3 0 1 1 0 6 3 3 0 0 1 0-6zM18 16a3 3 0 1 1 0 6 3 3 0 0 1 0-6zM8.6 13.5l6.8 4M15.4 6.5l-6.8 4", 20)}<span class="st-lg">Compartir con mi familia</span><span class="st-ct">Compartir</span></button></div>`;
  return `${ST_CSS}<section class="sec" id="setantos" data-no-tr><h2>${n ? n + ". " : ""}¡Sé-tantos! Felices y Plenos</h2><div class="st-cuerpo">
<p class="st-lema">Para vivir los 60 y los 70 con salud, alegría y compañía: panoramas, cuidados, comida rica y sana, amigos, deporte y cosas nuevas que aprender.</p>
${barra}${esen}${fam}${fonos}${chips}<div class="st-g">${F.map(stFicha).join("")}</div>${F.length > ST_POR ? `<div class="st-masw" data-voz="no"><button class="st-btn st-vermas" type="button">Ver (+)</button></div>` : ""}${com}
<p class="st-nota" data-voz="no">Cofrade News revisa cada dato a diario y lo quita cuando vence. ¿Conoces un panorama o un taller para personas mayores en tu comuna? Escríbenos y lo revisamos para publicarlo.</p></div>${ST_JS}</section>`;
}
