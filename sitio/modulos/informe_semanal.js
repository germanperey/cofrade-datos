// 13-12-2026 · Punto 11 (Germán, 02:55: «Implementa los puntos pendientes... 11»): informe semanal de «Puente de Mando» para los socios.
// Cada sábado la tarea «Editor del Informe semanal» lo escribe con la semana de ediciones verificadas y lo guarda en la base privada del
// sitio (D1, tabla informes; el repositorio es público, por eso no va ahí). Se lee solo dentro del área de socios: /socios muestra el
// último y la lista; /socios/informe/AAAA-MM-DD, cada uno. Información general: no es asesoría de inversión.
const INF_TABLA = "CREATE TABLE IF NOT EXISTS informes (fecha TEXT PRIMARY KEY, datos TEXT NOT NULL, creado TEXT NOT NULL)";
async function informesLista(env) {
  try { await env.DB.prepare(INF_TABLA).run(); return ((await env.DB.prepare("SELECT fecha FROM informes ORDER BY fecha DESC LIMIT 52").all()).results || []).map((x) => x.fecha); }
  catch (e) { return []; }
}
async function informeLeer(env, fecha) {
  try {
    await env.DB.prepare(INF_TABLA).run();
    const r = fecha ? await env.DB.prepare("SELECT datos FROM informes WHERE fecha = ?").bind(fecha).first() : await env.DB.prepare("SELECT datos FROM informes ORDER BY fecha DESC LIMIT 1").first();
    return r ? JSON.parse(r.datos) : null;
  } catch (e) { return null; }
}
function infUrl(u) { return typeof u === "string" && /^https?:\/\/[^\s"'<>]+$/.test(u) ? u : ""; }
function informeHtml(d, lista) {
  const notas = (L) => (Array.isArray(L) ? L : []).map((n) => `<li><b>${esc(n.titulo || "")}</b> ${esc(n.texto || "")} <em class="fuente">${infUrl(n.url) ? `<a href="${esc(infUrl(n.url))}" target="_blank" rel="noopener">${esc(n.fuente || "")}</a>` : esc(n.fuente || "")}</em></li>`).join("");
  const mer = (Array.isArray(d.mercados) ? d.mercados : []).map((m) => { const v = String(m.semana || ""), c = /^\s*[+]/.test(v) ? "up" : /^\s*[-−–]/.test(v) ? "dn" : "";
    return `<tr><td>${esc(m.indicador || "")}</td><td class="n">${esc(m.cierre || "")}</td><td class="n ${c}">${esc(v)}</td><td class="f">${esc(m.fuente || "")}</td></tr>`; }).join("");
  const viene = (Array.isArray(d.viene) ? d.viene : []).map((x) => `<li><b>${esc(String(x.fecha || "").split("-").reverse().join("-"))}</b> · ${esc(x.evento || "")}</li>`).join("");
  const otros = (lista || []).filter((f) => f !== d.fecha).slice(0, 12).map((f) => `<a href="/socios/informe/${f}">Semana del ${esc(f.split("-").reverse().join("-"))}</a>`).join(" · ");
  return `<style>.inf{max-width:820px}.inf h2{font:700 24px var(--serif,Georgia,serif);margin:28px 0 8px}.inf ol,.inf ul{padding-left:20px}.inf li{margin:0 0 10px;line-height:1.55}
.inf table{width:100%;border-collapse:collapse;font-size:15px}.inf td,.inf th{padding:8px 10px;border-bottom:1px solid var(--linea,#E3DCCD);text-align:left;vertical-align:top}.inf td.n{text-align:right;font-variant-numeric:tabular-nums;white-space:nowrap}
.inf td.f{font-size:12.5px;color:var(--gris,#5B6678)}.inf .up{color:#1E7B4F;font-weight:700}.inf .dn{color:#B3261E;font-weight:700}.inf .fuente{font-size:13px;color:var(--gris,#5B6678);font-style:normal}
.inf .tres{border-left:4px solid var(--oro,#B8892B);padding:6px 0 6px 16px;margin:10px 0}.inf .legal{font-size:13px;color:var(--gris,#5B6678);margin-top:26px}.inf .otros a{white-space:nowrap}
@media (max-width:600px){.inf td.f,.inf th.f{display:none}}@media print{.inf .otros,.inf .imp{display:none}}</style>
<article class="inf"><span class="kicker">Puente de Mando · Informe semanal</span><h1>La semana del ${esc(d.semana || d.fecha)}</h1>
<p class="imp"><button type="button" class="btn linea" onclick="window.print()">Guardar en PDF</button></p>
<h2>La semana en 3 líneas</h2><ol class="tres">${(d.resumen || []).map((x) => `<li>${esc(x)}</li>`).join("")}</ol>
<h2>Mercados de la semana</h2><table><thead><tr><th>Indicador</th><th class="n">Cierre</th><th class="n">Semana</th><th class="f">Fuente</th></tr></thead><tbody>${mer}</tbody></table>
<h2>Chile</h2><ul>${notas(d.chile)}</ul><h2>El mundo</h2><ul>${notas(d.mundo)}</ul>
<h2>Radar político y regulatorio</h2><ul>${notas(d.radar)}</ul><h2>Qué viene</h2><ul>${viene}</ul>
<p class="legal">Información general y educativa preparada por Cofrade News con fuentes públicas verificadas. No constituye asesoría de inversión ni recomendación de compra o venta.</p>
${otros ? `<p class="otros"><b>Informes anteriores:</b> ${otros}</p>` : ""}</article>`;
}
