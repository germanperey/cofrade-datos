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
function lmHtml(clave, notas) {
  const li = notas.map((x) => {
    const fe = /^\d{4}-(\d{2})-(\d{2})/.exec(String(x.fecha || ""));
    const otras = (Array.isArray(x.otras_fuentes) ? x.otras_fuentes : []).filter((o) => o && o.fuente && lmUrl(o.url)).slice(0, 3);
    return `<li><strong>${esc(x.titulo)}</strong> <span>${esc(x.texto)}</span> <em class="fuente">${fe ? `<time class="fnota">${fe[2]}-${fe[1]}</time> ` : ""}`
      + `<a href="${esc(lmUrl(x.url))}" target="_blank" rel="noopener">${esc(x.fuente)}</a></em>`
      + (otras.length ? ` <span class="tambien">También en: ${otras.map((o) => `<a href="${esc(lmUrl(o.url))}" target="_blank" rel="noopener">${esc(o.fuente)}</a>`).join(" · ")}</span>` : "")
      + "</li>";
  }).join("");
  const n = notas.length, que = `${n} ${n === 1 ? "noticia más" : "noticias más"} ${LM_NOMBRE[clave] || ""}`.trim();
  return `<details class="cn-mas" data-mas="${esc(clave)}"><summary aria-label="Leer más: ${esc(que)}"><span class="cn-mas-s" aria-hidden="true">+</span>`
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
</style>`;

function leerMas(lm) {   // manejadores para HTMLRewriter; sin datos válidos no cambia nada
  const H = {};
  if (lm && lm.d) for (const k of LM_LISTAS) { const n = lmNotas(lm.d.listas[k]); if (n.length) H[k] = lmHtml(k, n); }
  const hay = Object.keys(H).length > 0, puesto = {};
  let sec = "", h3 = "", tras = "";
  const poner = (e, k) => { if (k && H[k] && !puesto[k]) { puesto[k] = true; e.after(H[k], { html: true }); } };
  return {
    cabeza: { element(e) { if (hay) e.append(LM_CSS, { html: true }); } },
    seccion: { element(e) { sec = e.getAttribute("id") || ""; h3 = ""; tras = ""; } },
    h3: { element() { h3 = ""; tras = ""; }, text(t) { h3 += t.text; if (t.lastInTextNode) { const x = h3.trim().toLowerCase(); tras = /^chile$/.test(x) ? "chile" : /^(mundo|world)$/.test(x) ? "mundo" : ""; } } },
    lista: { element(e) {   // la primera lista de noticias que sigue a «Chile» o «Mundo» (Economía, Política) o la de la sección (Emprendimiento, Tecnología)
      if (!hay) return;
      if (sec === "economia" || sec === "politica") { if (tras) { poner(e, `${sec}/${tras}`); tras = ""; } }
      else if (sec === "emprendimiento" || sec === "tecnologia") poner(e, sec);
    } },
  };
}
