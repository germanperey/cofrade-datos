// 13-12-2026 · Punto 4 (Germán, 02:55: «Implementa los puntos pendientes 4...»): widget gratis para la web de los hoteles.
// El hotel pega una línea:  <script src="https://www.cofrad.es/widget-hotel.js" data-hotel="bidasoa" async></script>
// y sus huéspedes ven «Chile hoy»: dólar, euro y UF del día (Banco Central, vía Pulso), máxima y mínima de hoy en Santiago (Open-Meteo)
// y el próximo feriado (edición del día), en el idioma del visitante (es, en, pt, fr, de; data-idioma lo fija). Trae el enlace a cofrad.es
// con utm_source=hotel&utm_medium=widget&utm_campaign=<hotel>, así el Panel cuenta las visitas que llegan por cada widget («web-<hotel>»)
// y cuántas veces se mostró. Los datos son los mismos de «Datos para Turistas» (datosBienvenida), con su fecha.
const WH_FER = {"en": {"Año Nuevo": "New Year's Day", "Viernes Santo": "Good Friday", "Sábado Santo": "Holy Saturday", "Día del Trabajo": "Labour Day", "Día Nacional del Trabajo": "Labour Day", "Glorias Navales": "Navy Day", "Día de las Glorias Navales": "Navy Day", "Pueblos Indígenas": "Indigenous Peoples' Day", "Día Nacional de los Pueblos Indígenas": "Indigenous Peoples' Day", "San Pedro y San Pablo": "Saint Peter and Saint Paul", "Virgen del Carmen": "Our Lady of Mount Carmel", "Día de la Virgen del Carmen": "Our Lady of Mount Carmel", "Asunción de la Virgen": "Assumption of Mary", "Independencia Nacional": "Independence Day", "Fiestas Patrias": "Independence Day", "Glorias del Ejército": "Army Day", "Día de las Glorias del Ejército": "Army Day", "Encuentro de Dos Mundos": "Meeting of Two Worlds (Columbus Day)", "Día del Encuentro de Dos Mundos": "Meeting of Two Worlds (Columbus Day)", "Iglesias Evangélicas": "Evangelical Churches Day", "Día de las Iglesias Evangélicas y Protestantes": "Evangelical Churches Day", "Todos los Santos": "All Saints' Day", "Día de Todos los Santos": "All Saints' Day", "Inmaculada Concepción": "Immaculate Conception", "Navidad": "Christmas"}, "pt": {"Año Nuevo": "Ano-Novo", "Viernes Santo": "Sexta-feira Santa", "Sábado Santo": "Sábado Santo", "Día del Trabajo": "Dia do Trabalho", "Día Nacional del Trabajo": "Dia do Trabalho", "Glorias Navales": "Dia da Marinha", "Día de las Glorias Navales": "Dia da Marinha", "Pueblos Indígenas": "Dia dos Povos Indígenas", "Día Nacional de los Pueblos Indígenas": "Dia dos Povos Indígenas", "San Pedro y San Pablo": "São Pedro e São Paulo", "Virgen del Carmen": "Nossa Senhora do Carmo", "Día de la Virgen del Carmen": "Nossa Senhora do Carmo", "Asunción de la Virgen": "Assunção de Maria", "Independencia Nacional": "Independência do Chile", "Fiestas Patrias": "Independência do Chile", "Glorias del Ejército": "Dia do Exército", "Día de las Glorias del Ejército": "Dia do Exército", "Encuentro de Dos Mundos": "Encontro de Dois Mundos", "Día del Encuentro de Dos Mundos": "Encontro de Dois Mundos", "Iglesias Evangélicas": "Dia das Igrejas Evangélicas", "Día de las Iglesias Evangélicas y Protestantes": "Dia das Igrejas Evangélicas", "Todos los Santos": "Dia de Todos os Santos", "Día de Todos los Santos": "Dia de Todos os Santos", "Inmaculada Concepción": "Imaculada Conceição", "Navidad": "Natal"}, "fr": {"Año Nuevo": "Jour de l’An", "Viernes Santo": "Vendredi saint", "Sábado Santo": "Samedi saint", "Día del Trabajo": "Fête du Travail", "Día Nacional del Trabajo": "Fête du Travail", "Glorias Navales": "Jour de la Marine", "Día de las Glorias Navales": "Jour de la Marine", "Pueblos Indígenas": "Journée des peuples autochtones", "Día Nacional de los Pueblos Indígenas": "Journée des peuples autochtones", "San Pedro y San Pablo": "Saint Pierre et saint Paul", "Virgen del Carmen": "Notre-Dame du Mont-Carmel", "Día de la Virgen del Carmen": "Notre-Dame du Mont-Carmel", "Asunción de la Virgen": "Assomption", "Independencia Nacional": "Fête de l’Indépendance", "Fiestas Patrias": "Fête de l’Indépendance", "Glorias del Ejército": "Jour de l’Armée", "Día de las Glorias del Ejército": "Jour de l’Armée", "Encuentro de Dos Mundos": "Rencontre de deux mondes", "Día del Encuentro de Dos Mundos": "Rencontre de deux mondes", "Iglesias Evangélicas": "Journée des Églises évangéliques", "Día de las Iglesias Evangélicas y Protestantes": "Journée des Églises évangéliques", "Todos los Santos": "Toussaint", "Día de Todos los Santos": "Toussaint", "Inmaculada Concepción": "Immaculée Conception", "Navidad": "Noël"}, "de": {"Año Nuevo": "Neujahr", "Viernes Santo": "Karfreitag", "Sábado Santo": "Karsamstag", "Día del Trabajo": "Tag der Arbeit", "Día Nacional del Trabajo": "Tag der Arbeit", "Glorias Navales": "Tag der Marine", "Día de las Glorias Navales": "Tag der Marine", "Pueblos Indígenas": "Tag der indigenen Völker", "Día Nacional de los Pueblos Indígenas": "Tag der indigenen Völker", "San Pedro y San Pablo": "Peter und Paul", "Virgen del Carmen": "Unsere Liebe Frau vom Berge Karmel", "Día de la Virgen del Carmen": "Unsere Liebe Frau vom Berge Karmel", "Asunción de la Virgen": "Mariä Himmelfahrt", "Independencia Nacional": "Unabhängigkeitstag", "Fiestas Patrias": "Unabhängigkeitstag", "Glorias del Ejército": "Tag des Heeres", "Día de las Glorias del Ejército": "Tag des Heeres", "Encuentro de Dos Mundos": "Begegnung zweier Welten", "Día del Encuentro de Dos Mundos": "Begegnung zweier Welten", "Iglesias Evangélicas": "Tag der evangelischen Kirchen", "Día de las Iglesias Evangélicas y Protestantes": "Tag der evangelischen Kirchen", "Todos los Santos": "Allerheiligen", "Día de Todos los Santos": "Allerheiligen", "Inmaculada Concepción": "Mariä Empfängnis", "Navidad": "Weihnachten"}};
const WH_TX = {
  es: { t: "Chile hoy", usd: "Dólar", eur: "Euro", uf: "UF", stgo: "Santiago hoy", fer: "Próximo feriado", ir: "Noticias de Chile en 5 idiomas · cofrad.es →", fte: "Fuentes: Banco Central de Chile, Open-Meteo y Cofrade News", sin: "sin dato" },
  en: { t: "Chile today", usd: "US dollar", eur: "Euro", uf: "UF (Chilean unit)", stgo: "Santiago today", fer: "Next public holiday", ir: "Chile news in 5 languages · cofrad.es →", fte: "Sources: Central Bank of Chile, Open-Meteo and Cofrade News", sin: "no data" },
  pt: { t: "Chile hoje", usd: "Dólar", eur: "Euro", uf: "UF (unidade chilena)", stgo: "Santiago hoje", fer: "Próximo feriado", ir: "Notícias do Chile em 5 idiomas · cofrad.es →", fte: "Fontes: Banco Central do Chile, Open-Meteo e Cofrade News", sin: "sem dado" },
  fr: { t: "Le Chili aujourd’hui", usd: "Dollar US", eur: "Euro", uf: "UF (unité chilienne)", stgo: "Santiago aujourd’hui", fer: "Prochain jour férié", ir: "L’actualité du Chili en 5 langues · cofrad.es →", fte: "Sources : Banque centrale du Chili, Open-Meteo et Cofrade News", sin: "pas de donnée" },
  de: { t: "Chile heute", usd: "US-Dollar", eur: "Euro", uf: "UF (chilenische Einheit)", stgo: "Santiago heute", fer: "Nächster Feiertag", ir: "Nachrichten aus Chile in 5 Sprachen · cofrad.es →", fte: "Quellen: Zentralbank von Chile, Open-Meteo und Cofrade News", sin: "keine Angabe" },
};
const WH_LOC = { es: "es-CL", en: "en-US", pt: "pt-BR", fr: "fr-FR", de: "de-DE" };
function whIdioma(u, req) {
  const q = (u.searchParams.get("l") || "").slice(0, 2).toLowerCase();
  if (WH_TX[q]) return q;
  const a = (req.headers.get("Accept-Language") || "").toLowerCase().match(/[a-z]{2}/g) || [];
  for (const x of a) if (WH_TX[x]) return x;
  return "es";
}
async function widgetHotel(req, env, ctx) {
  const u = new URL(req.url), l = whIdioma(u, req), T = WH_TX[l], loc = WH_LOC[l];
  const hotel = String(u.searchParams.get("h") || "").toLowerCase().replace(/[^a-z0-9-]/g, "").slice(0, 18);
  const oscuro = u.searchParams.get("tema") === "oscuro";
  if (hotel) ctx.waitUntil(contarRepublica(req, env, "widget-" + hotel, "vistas"));
  const D = await datosBienvenida(ctx).catch(() => ({}));
  const pesos = (v, d) => "$" + Number(v).toLocaleString("es-CL", { minimumFractionDigits: d, maximumFractionDigits: d });
  const dia = (f) => { try { return new Date(f + "T12:00:00Z").toLocaleDateString(loc, { day: "numeric", month: "short", timeZone: "UTC" }); } catch (e) { return f; } };
  const ferN = D.fer ? (l === "es" ? D.fer.n : (WH_FER[l] && WH_FER[l][D.fer.n]) || D.fer.n) : "";
  const filas = [
    [T.usd, D.usd ? pesos(D.usd, 2) : T.sin],
    [T.eur, D.eur ? pesos(D.eur, 2) : T.sin],
    [T.uf, D.uf ? pesos(D.uf, 2) : T.sin],
    [T.stgo, typeof D.tmax === "number" ? `${D.tmin}° / ${D.tmax}°` : T.sin],
    [T.fer, D.fer ? `${dia(D.fer.f)} · ${ferN}` : T.sin],
  ];
  const ir = `https://${DOMINIO}/bienvenida?utm_source=hotel&utm_medium=widget&utm_campaign=${encodeURIComponent(hotel || "directo")}${l !== "es" ? "&l=" + l : ""}`;
  const c = oscuro ? { f: "#0B1F3A", t: "#F5EFE2", s: "#C9D2E0", l: "rgba(201,161,74,.45)", c: "#0B1F3A", ct: "#F5EFE2", o: "#E0B85C", b: "rgba(255,255,255,.06)" }
    : { f: "#FFFFFF", t: "#0B1F3A", s: "#5B6678", l: "#E4D9C3", c: "#0B1F3A", ct: "#F3EBDD", o: "#8A6416", b: "#FBF8F1" };
  const html = `<!doctype html><html lang="${loc}"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><meta name="robots" content="noindex"><title>${esc(T.t)} · Cofrade News</title>
<style>*{box-sizing:border-box}html,body{margin:0;background:transparent;color:${c.t};font:14px/1.45 system-ui,-apple-system,"Segoe UI",Roboto,sans-serif}
.w{max-width:340px;border:1px solid ${c.l};border-radius:14px;overflow:hidden;background:${c.f}}.c{display:flex;justify-content:space-between;align-items:center;gap:8px;background:${c.c};color:${c.ct};padding:10px 14px}
.c b{font:700 17px Georgia,"Times New Roman",serif}.c span{font-size:10.5px;letter-spacing:.6px;color:#D9AE52;font-weight:700}
.f{display:flex;justify-content:space-between;gap:10px;padding:8px 14px;border-top:1px solid ${c.l}}.f:first-of-type{border-top:0}.f span{color:${c.s}}.f b{font-variant-numeric:tabular-nums;text-align:right}
a.ir{display:block;text-align:center;padding:9px 10px;font-weight:700;font-size:12.5px;color:${c.o};text-decoration:none;background:${c.b};border-top:1px solid ${c.l}}a.ir:focus-visible{outline:3px solid #B8892B;outline-offset:-3px}
.fte{padding:4px 14px 8px;font-size:10.5px;color:${c.s};background:${c.b}}</style></head><body>
<div class="w"><div class="c"><b>${esc(T.t)}</b><span>COFRADE NEWS</span></div>
${filas.map(([k, v]) => `<div class="f"><span>${esc(k)}</span><b>${esc(v)}</b></div>`).join("")}
<a class="ir" href="${esc(ir)}" target="_blank" rel="noopener">${esc(T.ir)}</a><div class="fte">${esc(T.fte)}</div></div>
<script>(function(){function a(){try{parent.postMessage({cn:"alto-h",h:document.documentElement.scrollHeight},"*")}catch(e){}}addEventListener("load",a);addEventListener("resize",a);setTimeout(a,400)})();</script></body></html>`;
  return new Response(html, { headers: { "Content-Type": "text/html; charset=utf-8", "Cache-Control": "public, max-age=900",
    "Content-Security-Policy": "default-src 'none'; style-src 'unsafe-inline'; script-src 'unsafe-inline'; frame-ancestors *; base-uri 'none'",
    "X-Content-Type-Options": "nosniff", "Referrer-Policy": "strict-origin-when-cross-origin", "Vary": "Accept-Language" } });
}
const WIDGET_HOTEL_JS = `(function(){var s=document.currentScript;if(!s)return;var h=(s.getAttribute("data-hotel")||"").toLowerCase().replace(/[^a-z0-9-]/g,"").slice(0,18),
l=(s.getAttribute("data-idioma")||"").slice(0,2),t=s.getAttribute("data-tema")==="oscuro"?"oscuro":"claro";
var f=document.createElement("iframe");f.src="https://${DOMINIO}/widget-hotel?h="+encodeURIComponent(h)+"&tema="+t+(l?"&l="+encodeURIComponent(l):"");f.title="Chile hoy · Cofrade News";
f.loading="lazy";f.style.cssText="width:100%;max-width:340px;height:300px;border:0;display:block;overflow:hidden";f.setAttribute("scrolling","no");
s.parentNode.insertBefore(f,s.nextSibling);addEventListener("message",function(e){if(e.origin==="https://${DOMINIO}"&&e.source===f.contentWindow&&e.data&&e.data.cn==="alto-h"&&e.data.h>80&&e.data.h<1200)f.style.height=e.data.h+"px"})})();`;
