// 11-12-2026 · Regla 240 · «+ Leer más» en los 4 temas principales (Germán, 22:04: «tener guardadito otros quizás 5 temas más en cada
// tópico, que pueden ser secundarios... y después de esos 5 tener ahí en el newsletter... el signo más y al lado diga leer más... si la
// persona opta por escuchar con el audio las noticias, esas noticias que están ocultas en el newsletter sí se escuchen... y que también
// sirvan para nutrir mejor el podcast»). Eligió: un editor con IA nuevo (tarea programada «Editor de Leer más», 06:47) y solo
// Economía, Política (Chile y Mundo), Emprendimiento y Tecnología.
// Cómo funciona, en peras y manzanas:
//  · El editor deja cada mañana datos/extras/AAAA-MM-DD.json con hasta 5 noticias secundarias verificadas por lista.
//  · Al servir la edición, el sitio pone un desplegable cerrado «+ Leer más» justo después de las 5 noticias de cada lista.
//  · La voz del boletín las lee igual (modulos/voz.js, masNotas), el PDF a la medida no las imprime si siguen cerradas (regla 187) y
//    los otros idiomas las traducen como todo lo que agrega el sitio (modulos/idioma_resto.js).
//  · Sin archivo del día, la edición queda tal cual (nada se rompe).
const LM_LISTAS = ["economia/chile", "economia/mundo", "politica/chile", "politica/mundo", "emprendimiento", "tecnologia"];
const LM_NOMBRE = { "economia/chile": "de Chile", "economia/mundo": "del mundo", "politica/chile": "de Chile", "politica/mundo": "del mundo",
  emprendimiento: "de emprendimiento", tecnologia: "de tecnología" };
const LM_DESDE = "2026-12-11";

async function leerMasLeer(fecha, ctx) {
  if (!fecha || fecha < LM_DESDE) return null;
  try {
    const hoy = fechaChile(), neg = new Request("https://cache.cofrad.es/neg/extras/" + fecha);
    if (await caches.default.match(neg)) return null;
    const r = await desdeGitHub(`datos/extras/${fecha}.json`, fecha < hoy ? 86400 : 600, ctx);
    if (!r) { ctx.waitUntil(caches.default.put(neg, new Response("0", { headers: { "Cache-Control": "public, max-age=120" } })).catch(() => {})); return null; }
    const ver = String(r.headers.get("X-Cn-Fuente") || r.headers.get("X-Cn-Guardado") || "").replace(/[^\w.-]/g, "").slice(0, 40);
    const d = await r.json();
    return d && d.fecha === fecha && d.listas && typeof d.listas === "object" ? { d, ver } : null;
  } catch (e) {
    return null;
  }
}

function lmUrl(u) { return typeof u === "string" && /^https?:\/\/[^\s"'<>]+$/.test(u) ? u : ""; }
function lmNotas(v) {
  return (Array.isArray(v) ? v : []).filter((x) => x && typeof x === "object" && x.titulo && x.texto && x.fuente && lmUrl(x.url)).slice(0, 5);
}
// 12-12-2026 (regla 254): la revisión visual halló en portugués «5 párrafos en español» (las notas del «+ Leer más»). Dependían del
// traductor en vivo del sitio, que tiene tope diario. Ahora el editor escribe cada nota también en en/pt/fr/de («tr») y la página las
// cambia sola al elegir idioma (LM_JS), sin gastar cupo. Si una nota no trae las 4 traducciones, sigue el traductor de siempre.
const LM_LENG = ["en", "pt", "fr", "de"];
function lmTr(x) {
  const t = x && x.tr && typeof x.tr === "object" ? x.tr : null;
  if (!t) return null;
  const o = {};
  for (const l of LM_LENG) {
    const v = t[l];
    if (!v || typeof v.titulo !== "string" || typeof v.texto !== "string" || !v.titulo.trim() || !v.texto.trim()) return null;
    o[l] = [v.titulo.trim().slice(0, 200), v.texto.trim().slice(0, 600)];
  }
  return o;
}
const lmAttr = (s) => String(s).replace(/&/g, "&amp;").replace(/"/g, "&quot;").replace(/</g, "&lt;").replace(/>/g, "&gt;");
function lmLi(notas) {
  return notas.map((x) => {
    const fe = /^\d{4}-(\d{2})-(\d{2})/.exec(String(x.fecha || ""));
    const otras = (Array.isArray(x.otras_fuentes) ? x.otras_fuentes : []).filter((o) => o && o.fuente && lmUrl(o.url)).slice(0, 3);
    const tr = lmTr(x);
    return `<li${tr ? ` data-no-resto data-lm-tr="${lmAttr(JSON.stringify(tr))}"` : ""}><strong class="lm-ti">${esc(x.titulo)}</strong> <span class="lm-tx">${esc(x.texto)}</span> <em class="fuente">${fe ? `<time class="fnota">${fe[2]}-${fe[1]}</time> ` : ""}`
      + `<a href="${esc(lmUrl(x.url))}" target="_blank" rel="noopener">${esc(x.fuente)}</a></em>`
      + (otras.length ? ` <span class="tambien"><span class="lm-tb">También en:</span> ${otras.map((o) => `<a href="${esc(lmUrl(o.url))}" target="_blank" rel="noopener">${esc(o.fuente)}</a>`).join(" · ")}</span>` : "")
      + "</li>";
  }).join("");
}
// Regla 529 (22-12-2026, Germán 08:37: «En política: no vi la noticia que la Cámara de Diputados aprobó un IFE... y tampoco encontré
// cuál será la reacción del Gobierno»). La edición del día no traía el giro del lunes (la Cámara repuso el IFE y pasó a comisión
// mixta). Ahora datos/extras/F.json puede traer «destacadas»: hasta 2 notas por lista que se ven abiertas, bajo «Actualización de
// hoy», justo después de las noticias de la edición y antes de «+ Leer más». Las lee la voz y se traducen igual que las otras.
function lmDest(notas) {
  if (!notas.length) return "";
  return `<div class="cn-ult" data-n="${notas.length}"><p class="cn-ult-t" data-no-resto><span class="cn-ult-p" aria-hidden="true"></span><span class="cn-ult-x">Actualización de hoy</span></p>`
    + `<ul class="notas cn-ult-l">${lmLi(notas)}</ul></div>`;
}
function lmHtml(clave, notas) {
  if (!notas.length) return "";
  const li = lmLi(notas);
  const n = notas.length, que = `${n} ${n === 1 ? "noticia más" : "noticias más"} ${LM_NOMBRE[clave] || ""}`.trim();
  return `<details class="cn-mas" data-mas="${esc(clave)}" data-n="${n}"><summary data-no-resto aria-label="Leer más: ${esc(que)}"><span class="cn-mas-s" aria-hidden="true">+</span>`
    + `<span class="cn-mas-t"><span class="cn-mas-a">Leer más</span><span class="cn-mas-c">Leer menos</span></span><span class="cn-mas-n">${esc(que)}</span></summary>`
    + `<ul class="notas cn-mas-l">${li}</ul></details>`;
}

const LM_CSS = `<style id="cnLeerMas">
.cn-mas{margin:4px 0 18px;border-top:1px dashed rgba(184,137,43,.45)}
.cn-mas>summary{list-style:none;cursor:pointer;display:flex;align-items:center;gap:10px;padding:12px 2px 6px;min-height:44px;color:#8A6417;font:600 15px/1.25 var(--sans,system-ui,sans-serif);-webkit-tap-highlight-color:transparent}
.cn-mas>summary::-webkit-details-marker{display:none}
.cn-mas>summary:focus-visible{outline:3px solid var(--oro,#B8892B);outline-offset:3px;border-radius:8px}
.cn-mas-s{flex:none;display:inline-grid;place-items:center;width:28px;height:28px;border-radius:50%;border:1.5px solid #B8892B;color:#B8892B;font:700 19px/1 system-ui,sans-serif;transition:transform .2s ease,background-color .2s ease}
.cn-mas>summary:hover .cn-mas-s{background:rgba(184,137,43,.12)}
.cn-mas[open] .cn-mas-s{transform:rotate(45deg)}
.cn-mas-c,.cn-mas[open] .cn-mas-a{display:none}.cn-mas[open] .cn-mas-c{display:inline}
.cn-mas-n{margin-left:auto;font-weight:400;font-size:13px;color:var(--tinta2,#5a6b85);text-align:right}
.cn-mas-l{margin-top:4px}
html[data-theme=dark] .cn-mas>summary{color:#E2C27A}
html[data-theme=dark] .cn-mas-s{border-color:#E2C27A;color:#E2C27A}
@media (prefers-reduced-motion:reduce){.cn-mas-s{transition:none}}
@media print{.cn-mas:not([open]){display:none}}
.cn-ult{margin:6px 0 14px;padding:12px 14px 4px;border-left:3px solid #B8892B;background:rgba(184,137,43,.07);border-radius:0 10px 10px 0}
.cn-ult-t{display:flex;align-items:center;gap:8px;margin:0 0 6px;color:#8A6417;font:700 13px/1.2 var(--sans,system-ui,sans-serif);letter-spacing:.06em;text-transform:uppercase}
.cn-ult-p{width:8px;height:8px;border-radius:50%;background:#B3261E;box-shadow:0 0 0 3px rgba(179,38,30,.18)}
.cn-ult-l{margin:0}
html[data-theme=dark] .cn-ult{background:rgba(226,194,122,.08);border-left-color:#E2C27A}
html[data-theme=dark] .cn-ult-t{color:#E2C27A}
</style>`;

const LM_JS = `<script>(function(){if(window.__cnLm)return;window.__cnLm=1;var D=document;
var R={en:{u:"Today’s update",a:"Read more",c:"Read less",t:"Also in:",n:function(k,n){return n+" more "+(n===1?"story":"stories")+" "+{chile:"from Chile",mundo:"from the world",emprendimiento:"on entrepreneurship",tecnologia:"on technology"}[k]}},
pt:{u:"Atualização de hoje",a:"Leia mais",c:"Leia menos",t:"Também em:",n:function(k,n){return "mais "+n+" "+(n===1?"notícia":"notícias")+" "+{chile:"do Chile",mundo:"do mundo",emprendimiento:"de empreendedorismo",tecnologia:"de tecnologia"}[k]}},
fr:{u:"Mise à jour du jour",a:"Lire plus",c:"Lire moins",t:"Aussi dans :",n:function(k,n){return n+" "+(n===1?"autre actualité":"autres actualités")+" "+{chile:"du Chili",mundo:"du monde",emprendimiento:"sur l’entrepreneuriat",tecnologia:"sur la technologie"}[k]}},
de:{u:"Heute aktualisiert",a:"Mehr lesen",c:"Weniger lesen",t:"Auch in:",n:function(k,n){return n+" "+(n===1?"weitere Nachricht":"weitere Nachrichten")+" "+{chile:"aus Chile",mundo:"aus der Welt",emprendimiento:"zu Unternehmertum",tecnologia:"zu Technologie"}[k]}}};
function cl(m){return /mundo$/.test(m)?"mundo":/chile$/.test(m)?"chile":m}
function poner(e,v){if(!e)return;if(e.getAttribute("data-lm-es")===null)e.setAttribute("data-lm-es",e.textContent);var x=v==null?e.getAttribute("data-lm-es"):v;if(e.textContent===x)return;var k=e.querySelector(".cn-amp");e.textContent=x;if(k)e.appendChild(k)}
function aplicar(l){l=String(l||"es").slice(0,2);var r=R[l];
[].forEach.call(D.querySelectorAll("li.cn-cmp"),function(li){var t=null;try{t=JSON.parse(li.getAttribute("data-lm-tr")||"null")}catch(e){}
 if(t||!r){var v=r&&t?t[l]:null;poner(li.querySelector(".lm-ti"),v?v[0]:null);poner(li.querySelector(".lm-tx"),v?v[1]:null)}poner(li.querySelector(".lm-tb"),r&&t?r.t:null)});
[].forEach.call(D.querySelectorAll(".cn-ult"),function(d){poner(d.querySelector(".cn-ult-x"),r?r.u:null);[].forEach.call(d.querySelectorAll("li"),function(li){var t=null;try{t=JSON.parse(li.getAttribute("data-lm-tr")||"null")}catch(e){}
 if(t||!r){var v=r&&t?t[l]:null;poner(li.querySelector(".lm-ti"),v?v[0]:null);poner(li.querySelector(".lm-tx"),v?v[1]:null)}poner(li.querySelector(".lm-tb"),r&&t?r.t:null)})});
[].forEach.call(D.querySelectorAll("details.cn-mas"),function(d){var s=d.querySelector("summary"),k=cl(d.getAttribute("data-mas")||""),n=+d.getAttribute("data-n")||0;
 poner(d.querySelector(".cn-mas-a"),r?r.a:null);poner(d.querySelector(".cn-mas-c"),r?r.c:null);poner(d.querySelector(".cn-mas-n"),r?r.n(k,n):null);
 if(s){if(s.getAttribute("data-lm-al")===null)s.setAttribute("data-lm-al",s.getAttribute("aria-label")||"");s.setAttribute("aria-label",r?r.a+": "+r.n(k,n):s.getAttribute("data-lm-al"))}
 [].forEach.call(d.querySelectorAll("li"),function(li){var t=null;try{t=JSON.parse(li.getAttribute("data-lm-tr")||"null")}catch(e){}
  if(t||!r){var v=r&&t?t[l]:null;poner(li.querySelector(".lm-ti"),v?v[0]:null);poner(li.querySelector(".lm-tx"),v?v[1]:null)}
  poner(li.querySelector(".lm-tb"),r&&t?r.t:null)})})}
function actual(){var h=(D.documentElement.getAttribute("lang")||"es").slice(0,2);return h}
D.addEventListener("cofrade-idioma",function(e){aplicar(e&&e.detail)});
if(D.readyState==="loading")D.addEventListener("DOMContentLoaded",function(){aplicar(actual())});else aplicar(actual());
try{new MutationObserver(function(){aplicar(actual())}).observe(D.documentElement,{attributes:true,attributeFilter:["lang"]})}catch(e){}})()</script>`;

// Regla 542 (23-12-2026, Germán: «Falta agregar más noticias en la sección de "Política y Actualidad"»): «completar» trae las notas que
// llenan una lista de la edición con menos de 5. Van dentro de la misma lista, abiertas y con el mismo aspecto que las demás.
function leerMas(lm) {   // manejadores para HTMLRewriter; sin datos válidos no cambia nada
  const H = {}, C = {};
  const DS = lm && lm.d && lm.d.destacadas && typeof lm.d.destacadas === "object" ? lm.d.destacadas : {};
  const CM = lm && lm.d && lm.d.completar && typeof lm.d.completar === "object" ? lm.d.completar : {};
  if (lm && lm.d) for (const k of LM_LISTAS) {
    const n = lmNotas(lm.d.listas[k]), dz = lmNotas(DS[k]).slice(0, 2), cz = lmNotas(CM[k]), h = lmDest(dz) + lmHtml(k, n);
    if (h) H[k] = h;
    if (cz.length) C[k] = lmLi(cz).replace(/<li(?=[ >])/g, '<li class="cn-cmp"');
  }
  const hay = Object.keys(H).length > 0 || Object.keys(C).length > 0, puesto = {};
  let sec = "", h3 = "", tras = "";
  const poner = (e, k) => { if (k && !puesto[k] && (H[k] || C[k])) { puesto[k] = true; if (C[k]) e.append(C[k], { html: true }); if (H[k]) e.after(H[k], { html: true }); } };
  return {
    cabeza: { element(e) { if (hay) e.append(LM_CSS + LM_JS, { html: true }); } },
    seccion: { element(e) { sec = e.getAttribute("id") || ""; h3 = ""; tras = ""; } },
    h3: { element() { h3 = ""; tras = ""; }, text(t) { h3 += t.text; if (t.lastInTextNode) { const x = h3.trim().toLowerCase(); tras = /^chile$/.test(x) ? "chile" : /^(mundo|world)$/.test(x) ? "mundo" : ""; } } },
    lista: { element(e) {   // la primera lista de noticias que sigue a «Chile» o «Mundo» (Economía, Política) o la de la sección (Emprendimiento, Tecnología)
      if (!hay) return;
      if (sec === "economia" || sec === "politica") { if (tras) { poner(e, `${sec}/${tras}`); tras = ""; } }
      else if (sec === "emprendimiento" || sec === "tecnologia") poner(e, sec);
    } },
  };
}
