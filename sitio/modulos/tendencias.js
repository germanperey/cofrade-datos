// ---------- «Tendencias y Datos» (piloto, 24-12-2026) ----------
// Germán (24-12 17:50): «trabajaremos en un piloto para una nueva sección del Newsletter que llamaremos "Tendencias y Datos"» (moda,
// salud, viajes, cómo evitar robos, ahorro y presupuesto, a quién recurrir ante cada emergencia, trámites, clases y competencias
// deportivas gratuitas, clases de baile gratuitas, paisajismo). Sus respuestas: va después de «Tu Comuna Hoy», 3 temas que rotan y
// la voz y el podcast la leen en los 5 idiomas.
// Reglas: cada tema con fuente oficial o reconocida y su fecha de revisión; nada vencido (regla 432, se filtra también aquí); salud
// solo de fuentes oficiales y con «consulta a tu médico»; robos solo como prevención, nunca crónica policial (regla 174); sin marcas.
// Datos: datos/tendencias.json. Aprobada el 24-12 18:06 con dos mejoras (regla 566): la fecha de vigencia a la vista y un botón que abre
// en otra ventana la fuente de cada tema, donde el lector puede inscribirse o hacer el trámite.
// Regla 569 (24-12-2026, Agente reparador): la sección entra al sitio después del diccionario del día, así que en EN, PT, FR y DE quedaba
// en español (la Revisión visual en amarillo). Lleva data-no-tr: el traductor en vivo (idioma_resto.js, /i18n/resto) la traduce entera.
const TDD_ON = true;   // 24-12-2026 18:06, Germán: «publica tendencias»
const TDD_CAT = {   // orden de rotación: un tema por categoría distinta cada día
  tramites: ["Trámites paso a paso", "M7 3h7l4 4v14H7zM14 3v4h4M10 12h5M10 16h5"],
  ahorro: ["Ahorro y presupuesto", "M4 7h16v12H4zM4 11h16M8 15h3"],
  "deporte-gratis": ["Deporte y clases gratis", "M12 3a9 9 0 1 0 0 18 9 9 0 0 0 0-18zM3.5 9.5c3 1 6 1 8.5-1.5M20.5 14.5c-3-1-6-1-8.5 1.5"],
  salud: ["Cuidados de la salud", "M12 20s-7-4.5-7-10a4 4 0 0 1 7-2.6A4 4 0 0 1 19 10c0 5.5-7 10-7 10z"],
  viajes: ["Viajes", "M3 13l18-7-7 18-2-8z"],
  emergencias: ["A quién recurrir", "M12 3l9 16H3zM12 10v4M12 17h.01"],
  seguridad: ["Cómo evitar robos", "M12 3l8 3v6c0 5-3.5 8-8 9-4.5-1-8-4-8-9V6z"],
  baile: ["Clases de baile gratis", "M9 18V6l10-2v12M9 18a2 2 0 1 1-4 0 2 2 0 0 1 4 0zM19 16a2 2 0 1 1-4 0 2 2 0 0 1 4 0z"],
  moda: ["Moda", "M8 4l4 3 4-3 4 4-3 3v9H7v-9L4 8z"],
  paisajismo: ["Paisajismo", "M12 21V11M12 11c0-4 3-7 7-7 0 4-3 7-7 7zM12 14c0-3-2.5-5.5-6-5.5 0 3 2.5 5.5 6 5.5z"],
};
const TDD_MES = ["enero", "febrero", "marzo", "abril", "mayo", "junio", "julio", "agosto", "septiembre", "octubre", "noviembre", "diciembre"];

async function tddLeer(ctx) {
  try {
    const r = await desdeGitHub("datos/tendencias.json", 900, ctx, null, 600);
    if (!r) return null;
    const d = await r.json();
    return d && Array.isArray(d.temas) ? d : null;
  } catch (e) { return null; }
}
function tddEsc(s) { return String(s == null ? "" : s).replace(/[&<>"]/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c])); }
function tddFecha(f) { const m = /^(\d{4})-(\d{2})-(\d{2})$/.exec(f || ""); return m ? `${+m[3]} de ${TDD_MES[+m[2] - 1]} de ${m[1]}` : ""; }
// Regla 567 (24-12-2026 18:19, Germán): «todos los días publiques 3 noticias nuevas en esta sección, y las que sigan estando vigentes queden en
// las siguientes hojas o páginas [...] una fila horizontal con botones que dicen la fecha». Cada tema trae "pub" (día en que se publicó);
// Regla 568 (18:25): «agrega otras 3 noticias adicionales ocultas, con un botón bajo las 3 noticias anteriores que diga "Ver +"»: cada día
// lleva 6 temas, 3 a la vista y 3 tras «Ver +» (servirán también para un podcast nuevo). La sección arma una página por día con temas aún vigentes (máximo 7 días, del más nuevo al más antiguo) y arriba los botones de fecha.
const TDD_SEM = ["Dom", "Lun", "Mar", "Mié", "Jue", "Vie", "Sáb"];
function tddValido(t, hoy) {
  return t && TDD_CAT[t.cat] && t.titulo && Array.isArray(t.puntos) && t.puntos.length && Array.isArray(t.fuentes)
    && t.fuentes.some((f) => /^https?:\/\//.test(f.u || "")) && t.revisado && t.revisado <= hoy && (!t.vence || t.vence >= hoy)
    && /^\d{4}-\d{2}-\d{2}$/.test(t.pub || t.revisado) && (t.pub || t.revisado) <= hoy;
}
function tddDias(d, hoy, max = 7) {   // [[fecha, [temas]], ...] del día más nuevo al más antiguo
  const g = {};
  for (const t of ((d && d.temas) || [])) if (tddValido(t, hoy)) (g[t.pub || t.revisado] = g[t.pub || t.revisado] || []).push(t);
  return Object.keys(g).sort().reverse().slice(0, max).map((f) => [f, g[f]]);
}
function tddDelDia(d, hoy) { const D = tddDias(d, hoy); return D.length ? D[0][1] : []; }
function tddEtq(f, hoy) { if (f === hoy) return "Hoy"; const x = new Date(f + "T12:00:00Z"); return `${TDD_SEM[x.getUTCDay()]} ${f.slice(8, 10)}-${f.slice(5, 7)}`; }
const TDD_CSS = `<style id="tddCss">#tendencias .td-lema{margin:4px 0 14px;color:var(--gris,#5b6678)}
#tendencias .td-g{display:grid;gap:16px}@media(min-width:900px){#tendencias .td-g{grid-template-columns:repeat(3,1fr)}}
#tendencias article.td-t{border:1px solid var(--linea,#e6dfcf);border-radius:16px;padding:18px 18px 14px;background:var(--papel,#fff);display:flex;flex-direction:column}
#tendencias .td-cat{display:inline-flex;align-items:center;gap:7px;font-weight:800;font-size:13px;letter-spacing:.02em;color:#8a6418;margin-bottom:8px}
#tendencias .td-cat svg{flex:none;color:#B8892B}
#tendencias article.td-t h3{font:700 clamp(18px,1.5vw,20px)/1.28 "Iowan Old Style","Palatino Linotype","Book Antiqua",Palatino,Georgia,serif;margin:0 0 6px;color:#0B1F3A}
#tendencias .td-baj{margin:0 0 10px;color:var(--gris,#5b6678);font-size:15px}
#tendencias ul.td-p{margin:0 0 10px;padding-left:20px}#tendencias ul.td-p li{margin:7px 0;line-height:1.5}
#tendencias details.td-mas>summary{cursor:pointer;font-weight:700;color:#8a6418;min-height:44px;display:flex;align-items:center;list-style:none}
#tendencias details.td-mas>summary::-webkit-details-marker{display:none}#tendencias details.td-mas>summary::before{content:"+ ";white-space:pre}
#tendencias a.td-ir{white-space:nowrap;max-width:100%}
#tendencias details.td-mas[open]>summary::before{content:"− "}
#tendencias .td-pie{margin-top:auto;padding-top:10px;border-top:1px solid var(--linea,#e6dfcf);font-size:13px;color:var(--gris,#5b6678)}
#tendencias .td-pie a{color:inherit;font-weight:700;text-decoration:underline;text-underline-offset:2px;display:inline-block;padding:3px 0}
#tendencias .td-rev{display:block;margin-top:4px}
#tendencias .td-pags{display:flex;flex-wrap:wrap;gap:8px;margin:0 0 16px}
#tendencias .td-pags button{min-height:44px;padding:0 16px;border-radius:22px;border:1.5px solid #B8892B;background:transparent;color:inherit;font-weight:700;font-family:inherit;font-size:15px;cursor:pointer}
#tendencias .td-pags button:hover{background:rgba(184,137,43,.14)}#tendencias .td-pags button[aria-pressed=true]{background:#0B1F3A;border-color:#0B1F3A;color:#F4EEDF}
#tendencias .td-pags button:focus-visible{outline:3px solid #B8892B;outline-offset:2px}
#tendencias .td-masw{display:flex;justify-content:center;margin:16px 0 4px}
#tendencias .td-vermas{min-height:44px;padding:0 22px;border-radius:22px;border:1.5px solid #B8892B;background:transparent;color:inherit;font-weight:700;font-family:inherit;font-size:15px;cursor:pointer}
#tendencias .td-vermas:hover{background:rgba(184,137,43,.14)}#tendencias .td-vermas:focus-visible{outline:3px solid #B8892B;outline-offset:2px}
#tendencias .td-extra{margin-top:16px}
#tendencias .td-dia{margin:0 0 10px;font-size:14px;color:var(--gris,#5b6678);font-weight:700}
#tendencias .td-vig{display:inline-block;font-weight:700;font-size:12.5px;padding:2px 9px;border-radius:10px;background:#E4F3EA;color:#1E6B45;margin:0 0 10px;align-self:flex-start}
#tendencias a.td-ir{display:inline-flex;align-items:center;justify-content:center;gap:8px;min-height:44px;padding:0 18px;border-radius:22px;border:1.5px solid #B8892B;color:inherit;font-weight:700;text-decoration:none;margin:4px 0 12px;align-self:flex-start;transition:background-color .15s ease}
#tendencias a.td-ir:hover,#tendencias a.td-ir:active{background:rgba(184,137,43,.14)}#tendencias a.td-ir:focus-visible{outline:3px solid #B8892B;outline-offset:2px}
html.oscuro #tendencias article.td-t h3,html[data-theme=dark] #tendencias article.td-t h3{color:inherit}
html.oscuro #tendencias article.td-t,html[data-theme=dark] #tendencias article.td-t{background:transparent}</style>`;
function tddBoton(t) {   // regla 566: lleva a la fuente del tema en otra ventana (inscripción, trámite o requisitos)
  const b = t.boton && /^https?:\/\//.test(t.boton.u || "") ? t.boton : (t.fuentes || []).find((f) => /^https?:\/\//.test(f.u || "")) && { t: "Ir a la fuente", u: t.fuentes.find((f) => /^https?:\/\//.test(f.u || "")).u };
  return b ? `<a class="td-ir" data-voz="no" href="${tddEsc(b.u)}" target="_blank" rel="noopener">${tddEsc(b.t || "Ir a la fuente")}<svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M14 4h6v6M20 4l-9 9M18 14v5a1 1 0 0 1-1 1H5a1 1 0 0 1-1-1V7a1 1 0 0 1 1-1h5"/></svg><span class="cn-sr" style="position:absolute;width:1px;height:1px;overflow:hidden;clip:rect(0 0 0 0)">(se abre en otra ventana)</span></a>` : "";
}
function tddTema(t) {
  const [cn, ic] = TDD_CAT[t.cat], vis = t.puntos.slice(0, 3), resto = t.puntos.slice(3);
  const li = (p) => `<li>${tddEsc(p)}</li>`;
  const fu = t.fuentes.filter((f) => /^https?:\/\//.test(f.u || "")).map((f) => `<a href="${tddEsc(f.u)}" target="_blank" rel="noopener">${tddEsc(f.n)}</a>`).join(" · ");
  return `<article class="td-t"><div class="td-cat"><svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="${ic}"/></svg>${tddEsc(cn)}</div>
<h3>${tddEsc(t.titulo)}</h3>${t.vence ? `<span class="td-vig">Vigente hasta el ${tddFecha(t.vence)}</span>` : ""}${t.bajada ? `<p class="td-baj">${tddEsc(t.bajada)}</p>` : ""}<ul class="td-p">${vis.map(li).join("")}</ul>
${tddBoton(t)}${resto.length ? `<details class="td-mas"><summary>Ver ${resto.length} dato${resto.length > 1 ? "s" : ""} más</summary><ul class="td-p">${resto.map(li).join("")}</ul></details>` : ""}
<div class="td-pie" data-voz="no">Fuente: ${fu}<span class="td-rev">Revisado el ${tddFecha(t.revisado)}</span></div></article>`;
}
function tddSeccion(n, d, hoy) {
  const D = tddDias(d, hoy);
  if (!D.length) return "";   // sin temas vigentes no se muestra la sección (nunca una caja vacía)
  const varios = D.length > 1;
  const bot = varios ? `<div class="td-pags" role="group" aria-label="Días publicados" data-voz="no">${D.map(([f], k) => `<button type="button" data-p="${k}" aria-pressed="${k === 0}">${tddEtq(f, hoy)}</button>`).join("")}</div>` : "";
  const pags = D.map(([f, L], k) => `<div class="td-pagina" data-p="${k}"${k ? " hidden" : ""}>${varios && k ? `<p class="td-dia">Publicado el ${tddFecha(f)}, aún vigente</p>` : ""}<div class="td-g">${L.slice(0, 3).map(tddTema).join("")}</div>${L.length > 3 ? `<div class="td-g td-extra" hidden>${L.slice(3).map(tddTema).join("")}</div><div class="td-masw" data-voz="no"><button type="button" class="td-vermas" aria-expanded="false">Ver +</button></div>` : ""}</div>`).join("");
  const extra = D.some(([, L]) => L.length > 3);
  const js = varios || extra ? `<script>(function(){var S=document.getElementById('tendencias');if(!S||S.__td)return;S.__td=1;S.addEventListener('click',function(e){var v=e.target.closest('.td-vermas');if(v){var x=v.parentNode.previousElementSibling,ab=x.hidden;x.hidden=!ab;v.setAttribute('aria-expanded',ab);v.textContent=ab?'Ver menos':'Ver +';if(!ab)v.parentNode.parentNode.scrollIntoView({block:'nearest'});return}var b=e.target.closest('.td-pags button');if(!b)return;var k=b.getAttribute('data-p');[].forEach.call(S.querySelectorAll('.td-pags button'),function(x){x.setAttribute('aria-pressed',x.getAttribute('data-p')===k)});[].forEach.call(S.querySelectorAll('.td-pagina'),function(g){g.hidden=g.getAttribute('data-p')!==k})})})()</script>` : "";
  return `${TDD_CSS}<section class="sec" id="tendencias" data-no-tr><h2>${n ? n + ". " : ""}Tendencias y Datos</h2>
<p class="td-lema" data-voz="no">Seis temas nuevos cada día, explicados simple y con su fuente oficial.${varios ? " Los de días anteriores que siguen vigentes están en los botones de fecha." : ""}</p>
${bot}${pags}${js}</section>`;
}
