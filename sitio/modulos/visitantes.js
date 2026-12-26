// ---------- 25-12-2026 (regla 588): «Chile hoy para visitantes», páginas por idioma y por ciudad ----------
// Germán: «posicionarnos en los buscadores web, en los LLM y en Redes Sociales, para que los huéspedes de los hoteles, los pasajeros
// de avión, bus y tren, y la tripulación de los cruceros encuentren fácilmente cofrad.es como un medio que ayuda a los turistas de
// cualquier país a informarse de lo que tiene para ofrecer Chile». Por qué así (evidencia, 25-12-2026):
// · Google no garantiza leer idiomas que cambian con un botón (JavaScript): pide una dirección por idioma con hreflang.
// · Las IA citan páginas que responden UNA pregunta concreta (qué hacer hoy, clima, eventos), casi nunca la portada (Drifter, 14.865
//   respuestas de IA, oct-2026), y citan casi el doble a quien cubre el tema en el idioma de la pregunta (Weglot, nov-2026).
// Cada página se arma en el servidor con los datos verificados del día (panoramas por ciudad, Open-Meteo, Banco Central, naves del
// Estrecho, feriados), cada dato con su fuente y fecha. VIS_ACTIVO = false hasta que Germán apruebe la demo (regla 90): mientras tanto
// solo responde con ?v=cofrade, con noindex y sin entrar al mapa del sitio.
const VIS_ACTIVO = true;   // 26-12-2026 02:50, Germán: «Publicar visitantes» (regla 600)
const VIS_LANGS = ["es", "en", "pt", "fr", "de"];
const VIS_Y = { es: " y ", en: " and ", pt: " e ", fr: " et ", de: " und " };
const VIS_BASE = { es: "chile-hoy", en: "chile-today", pt: "chile-hoje", fr: "chili-aujourdhui", de: "chile-heute" };
const VIS_CIU = [   // regla 594: 14 ciudades (Germán: «más ciudades»); primero las más visitadas y luego de norte a sur
  { id: "santiago", n: "Santiago", pan: "santiago", cl: "santiago" },
  { id: "valparaiso-vina-del-mar", n: "Valparaíso y Viña del Mar", pan: "valparaiso-y-vina-del-mar", cl: "valparaiso-y-vina-del-mar", marea: true, puerto: true },
  { id: "arica", n: "Arica", pan: "", cl: "arica", puerto: true },
  { id: "iquique", n: "Iquique", pan: "", cl: "iquique", puerto: true },
  { id: "antofagasta", n: "Antofagasta", pan: "antofagasta", cl: "antofagasta", puerto: true },
  { id: "calama", n: "Calama", pan: "", cl: "calama" },
  { id: "la-serena-coquimbo", n: "La Serena y Coquimbo", pan: "la-serena-y-coquimbo", cl: "la-serena", puerto: true },
  { id: "rancagua", n: "Rancagua", pan: "", cl: "rancagua" },
  { id: "chillan", n: "Chillán", pan: "", cl: "chillan" },
  { id: "concepcion", n: "Concepción", pan: "concepcion", cl: "concepcion" },
  { id: "temuco", n: "Temuco", pan: "temuco", cl: "temuco" },
  { id: "valdivia", n: "Valdivia", pan: "", cl: "valdivia" },
  { id: "puerto-montt", n: "Puerto Montt", pan: "puerto-montt", cl: "puerto-montt", puerto: true },
  { id: "punta-arenas", n: "Punta Arenas", pan: "", cl: "punta-arenas", cruceros: true, puerto: true },
];
const VIS_T = {
  es: { ciudades: "Ciudades", hub: "Chile hoy para visitantes", hubD: "Qué hacer hoy en Chile, clima, eventos, cruceros, dinero y feriados, ciudad por ciudad. Datos verificados del día con su fuente.", ciu: "{c} hoy: qué hacer, clima y datos para visitantes", ciuD: "Eventos y panoramas de hoy en {c}, clima, dinero y datos útiles para turistas, con fuente y fecha.", act: "Actualizado el {f}", clima: "Clima de hoy", max: "máx", min: "mín", uv: "Índice UV en Chile", ev: "Qué hacer hoy y los próximos días", sinEv: "Por ahora no tenemos eventos verificados para esta ciudad. Mira la guía de turismo.", gratis: "Gratis", hasta: "hasta el {f}", del: "del {a} al {b}", fte: "Fuente", cru: "Cruceros en el Estrecho de Magallanes", cruHoy: "Hoy", cruSin: "Sin cruceros confirmados hoy.", cruProx: "Próximos días", marea: "Pleamar en Valparaíso", din: "Dinero", dol: "Dólar observado", eur: "Euro", fteDin: "Banco Central de Chile, rige el {f}", fer: "Próximo feriado", urg: "Emergencias", u: "131 ambulancia · 132 bomberos · 133 Carabineros (policía)", otras: "Otras ciudades", mas: "Más para visitantes", bv: "Bienvenido a Chile: datos útiles sin señal", tur: "Guía de turismo de Chile", ed: "Leer Cofrade News de hoy", sus: "Recíbelo gratis cada mañana", fteCl: "Open-Meteo (CC BY 4.0)", hoyEv: "{n} eventos", puerto: "Ciudad puerto", ver: "Ver" },
  en: { ciudades: "Cities", hub: "Chile today for visitors", hubD: "What to do in Chile today, weather, events, cruise ships, money and public holidays, city by city. Verified daily data with sources.", ciu: "{c} today: things to do, weather and visitor info", ciuD: "Events and things to do today in {c}, weather, money and practical tips for tourists, with source and date.", act: "Updated on {f}", clima: "Today's weather", max: "high", min: "low", uv: "UV index in Chile", ev: "Things to do today and in the coming days", sinEv: "We have no verified events for this city right now. See the travel guide.", gratis: "Free", hasta: "until {f}", del: "from {a} to {b}", fte: "Source", cru: "Cruise ships in the Strait of Magellan", cruHoy: "Today", cruSin: "No confirmed cruise ships today.", cruProx: "Coming days", marea: "High tide in Valparaíso", din: "Money", dol: "Official US dollar rate", eur: "Euro", fteDin: "Central Bank of Chile, valid on {f}", fer: "Next public holiday", urg: "Emergencies", u: "131 ambulance · 132 fire brigade · 133 Carabineros (police)", otras: "Other cities", mas: "More for visitors", bv: "Welcome to Chile: useful info that works offline", tur: "Chile travel guide", ed: "Read today's Cofrade News", sus: "Get it free every morning", fteCl: "Open-Meteo (CC BY 4.0)", hoyEv: "{n} events", puerto: "Port city", ver: "See" },
  pt: { ciudades: "Cidades", hub: "Chile hoje para visitantes", hubD: "O que fazer hoje no Chile, clima, eventos, cruzeiros, dinheiro e feriados, cidade por cidade. Dados verificados do dia com fonte.", ciu: "{c} hoje: o que fazer, clima e dicas para visitantes", ciuD: "Eventos e passeios de hoje em {c}, clima, dinheiro e dicas práticas para turistas, com fonte e data.", act: "Atualizado em {f}", clima: "Clima de hoje", max: "máx", min: "mín", uv: "Índice UV no Chile", ev: "O que fazer hoje e nos próximos dias", sinEv: "Ainda não temos eventos verificados para esta cidade. Veja o guia de turismo.", gratis: "Grátis", hasta: "até {f}", del: "de {a} a {b}", fte: "Fonte", cru: "Cruzeiros no Estreito de Magalhães", cruHoy: "Hoje", cruSin: "Sem cruzeiros confirmados hoje.", cruProx: "Próximos dias", marea: "Maré alta em Valparaíso", din: "Dinheiro", dol: "Dólar observado", eur: "Euro", fteDin: "Banco Central do Chile, vigente em {f}", fer: "Próximo feriado", urg: "Emergências", u: "131 ambulância · 132 bombeiros · 133 Carabineros (polícia)", otras: "Outras cidades", mas: "Mais para visitantes", bv: "Bem-vindo ao Chile: dados úteis sem sinal", tur: "Guia de turismo do Chile", ed: "Ler o Cofrade News de hoje", sus: "Receba grátis toda manhã", fteCl: "Open-Meteo (CC BY 4.0)", hoyEv: "{n} eventos", puerto: "Cidade portuária", ver: "Ver" },
  fr: { ciudades: "Villes", hub: "Le Chili aujourd'hui pour les visiteurs", hubD: "Que faire au Chili aujourd'hui, météo, événements, croisières, argent et jours fériés, ville par ville. Données vérifiées du jour avec leur source.", ciu: "{c} aujourd'hui : que faire, météo et infos pratiques", ciuD: "Événements et sorties du jour à {c}, météo, argent et conseils pratiques pour les touristes, avec source et date.", act: "Mis à jour le {f}", clima: "Météo du jour", max: "max", min: "min", uv: "Indice UV au Chili", ev: "Que faire aujourd'hui et les prochains jours", sinEv: "Pas encore d'événements vérifiés pour cette ville. Consultez le guide touristique.", gratis: "Gratuit", hasta: "jusqu'au {f}", del: "du {a} au {b}", fte: "Source", cru: "Croisières dans le détroit de Magellan", cruHoy: "Aujourd'hui", cruSin: "Aucune croisière confirmée aujourd'hui.", cruProx: "Prochains jours", marea: "Pleine mer à Valparaíso", din: "Argent", dol: "Dollar officiel", eur: "Euro", fteDin: "Banque centrale du Chili, en vigueur le {f}", fer: "Prochain jour férié", urg: "Urgences", u: "131 ambulance · 132 pompiers · 133 Carabineros (police)", otras: "Autres villes", mas: "Plus pour les visiteurs", bv: "Bienvenue au Chili : infos utiles hors ligne", tur: "Guide touristique du Chili", ed: "Lire le Cofrade News du jour", sus: "Recevez-le gratuitement chaque matin", fteCl: "Open-Meteo (CC BY 4.0)", hoyEv: "{n} événements", puerto: "Ville portuaire", ver: "Voir" },
  de: { ciudades: "Städte", hub: "Chile heute für Besucher", hubD: "Was man heute in Chile unternehmen kann, Wetter, Veranstaltungen, Kreuzfahrtschiffe, Geld und Feiertage, Stadt für Stadt. Geprüfte Tagesdaten mit Quelle.", ciu: "{c} heute: Unternehmungen, Wetter und Infos für Besucher", ciuD: "Veranstaltungen und Unternehmungen heute in {c}, Wetter, Geld und praktische Tipps für Touristen, mit Quelle und Datum.", act: "Aktualisiert am {f}", clima: "Wetter heute", max: "max", min: "min", uv: "UV-Index in Chile", ev: "Heute und in den nächsten Tagen", sinEv: "Für diese Stadt haben wir noch keine geprüften Veranstaltungen. Siehe den Reiseführer.", gratis: "Kostenlos", hasta: "bis {f}", del: "vom {a} bis {b}", fte: "Quelle", cru: "Kreuzfahrtschiffe in der Magellanstraße", cruHoy: "Heute", cruSin: "Heute keine bestätigten Kreuzfahrtschiffe.", cruProx: "Nächste Tage", marea: "Hochwasser in Valparaíso", din: "Geld", dol: "Offizieller Dollarkurs", eur: "Euro", fteDin: "Zentralbank von Chile, gültig am {f}", fer: "Nächster Feiertag", urg: "Notrufe", u: "131 Rettungsdienst · 132 Feuerwehr · 133 Carabineros (Polizei)", otras: "Andere Städte", mas: "Mehr für Besucher", bv: "Willkommen in Chile: nützliche Infos auch offline", tur: "Reiseführer Chile", ed: "Das heutige Cofrade News lesen", sus: "Jeden Morgen kostenlos erhalten", fteCl: "Open-Meteo (CC BY 4.0)", hoyEv: "{n} Veranstaltungen", puerto: "Hafenstadt", ver: "Ansehen" },
};
const VIS_TUR = { es: "Qué hacer hoy en 14 ciudades de Chile, en 5 idiomas", en: "Things to do today in 14 Chilean cities, in 5 languages", pt: "O que fazer hoje em 14 cidades do Chile, em 5 idiomas", fr: "Que faire aujourd'hui dans 14 villes du Chili, en 5 langues", de: "Heute in 14 Städten Chiles, in 5 Sprachen" };
const VIS_HOYCIU = { es: "Hoy en tu Ciudad", en: "Today in your City", pt: "Hoje na sua Cidade", fr: "Aujourd'hui dans votre Ville", de: "Heute in Ihrer Stadt" };
const VIS_JS = () => ({ on: VIS_ACTIVO, base: VIS_BASE, ciu: VIS_CIU.map((c) => [c.id, c.n]), y: VIS_Y, tur: VIS_TUR, hoy: VIS_HOYCIU });
// Regla 594: bloque «Hoy en tu Ciudad» al final de Turismo, ya presente al cargar (el índice puede llevar a él antes de que cargue Turismo)
const VIS_TUR_CSS = "#hoy-ciudad{margin:22px 0 6px;padding:16px 18px;border:1.5px solid #B8892B;border-radius:16px;background:var(--card,#fff)}#hoy-ciudad h3{margin:0 0 6px;font-size:1.15rem}#hoy-ciudad a{font-weight:700;color:#0B1F3A;text-decoration:underline;text-decoration-color:#B8892B;text-underline-offset:3px}";
function visTxt(e, k, l) {   // regla 588: el traductor local (Argos) traduce nombres propios; en ese idioma se usa el inglés o el original
  const loc = Array.isArray(e.local) ? e.local : [], o = e[k] || {};
  if (o[l] && !loc.includes(l)) return o[l];
  if (l !== "es" && o.en && !loc.includes("en")) return o.en;
  return o.es || "";
}
const VIS_UV = { es: ["Bajo", "Moderado", "Alto", "Muy alto", "Extremo"], en: ["Low", "Moderate", "High", "Very high", "Extreme"], pt: ["Baixo", "Moderado", "Alto", "Muito alto", "Extremo"], fr: ["Faible", "Modéré", "Élevé", "Très élevé", "Extrême"], de: ["Niedrig", "Mäßig", "Hoch", "Sehr hoch", "Extrem"] };
const VIS_UV_ES = ["bajo", "moderado", "alto", "muy alto", "extremo"];

const visN = (c, l) => c.n.replace(" y ", VIS_Y[l]);
function visRuta(p) {   // /en/chile-today o /en/chile-today/punta-arenas
  const m = p.match(/^\/(es|en|pt|fr|de)\/([a-z-]+)(?:\/([a-z-]+))?\/?$/);
  if (!m || VIS_BASE[m[1]] !== m[2]) return null;
  if (m[3] && !VIS_CIU.some((c) => c.id === m[3])) return null;
  return { l: m[1], c: m[3] || "" };
}
const visUrl = (l, c) => `/${l}/${VIS_BASE[l]}${c ? "/" + c : ""}`;
const visF = (s, o) => String(s).replace(/\{(\w+)\}/g, (_, k) => (o[k] == null ? "" : o[k]));
function visFecha(f, l) {
  try { return new Date(f + "T12:00:00Z").toLocaleDateString({ es: "es-CL", en: "en-GB", pt: "pt-BR", fr: "fr-FR", de: "de-DE" }[l], { day: "numeric", month: "long", year: "numeric", timeZone: "UTC" }); } catch (e) { return f; }
}
const visNum = (n, l, d = 2) => Number(n).toLocaleString({ es: "es-CL", en: "en-US", pt: "pt-BR", fr: "fr-FR", de: "de-DE" }[l], { minimumFractionDigits: d, maximumFractionDigits: d });
function visDiaChile(iso) { try { return new Date(new Date(iso).getTime() - 3 * 3600 * 1000).toISOString().slice(0, 10); } catch (e) { return ""; } }
function visMasDias(f, n) { const d = new Date(f + "T12:00:00Z"); d.setUTCDate(d.getUTCDate() + n); return d.toISOString().slice(0, 10); }
async function visJson(ruta, seg, ctx) {
  try { const r = await desdeGitHub(ruta, seg, ctx); return r ? await r.clone().json() : null; } catch (e) { return null; }
}

async function visDatos(ctx) {
  const [pan, cl, pu, th, nav] = await Promise.all([visJson("datos/panoramas-ciudades.json", 900, ctx), visJson("datos/clima-openmeteo.json", 900, ctx),
    visJson("datos/pulso.json", 300, ctx), visJson("datos/turistas-hoy.json", 900, ctx), visJson("datos/estrecho-naves.json", 1800, ctx)]);
  return { pan, cl, pu, th, nav, hoy: fechaChile() };
}
function visClima(D, c) {   // máxima y mínima del día en hora de Chile
  const h = ((D.cl && D.cl.ciudades && D.cl.ciudades[c.cl]) || []).filter((x) => visDiaChile(x.time) === D.hoy && typeof x.temp === "number").map((x) => x.temp);
  return h.length >= 6 ? { max: Math.round(Math.max(...h)), min: Math.round(Math.min(...h)) } : null;
}
const VIS_MES = { enero: 1, febrero: 2, marzo: 3, abril: 4, mayo: 5, junio: 6, julio: 7, agosto: 8, septiembre: 9, setiembre: 9, octubre: 10, noviembre: 11, diciembre: 12 };
function visUltimaFechaTexto(txt, hoy) {   // regla 600: la fecha más tardía escrita en el texto («21 al 25-12-2026», «hasta el 20 de diciembre»)
  const t = String(txt || "").toLowerCase(), y0 = +hoy.slice(0, 4), m0 = +hoy.slice(5, 7), f = [];
  const iso = (y, m, d) => (m >= 1 && m <= 12 && d >= 1 && d <= 31) ? `${y}-${String(m).padStart(2, "0")}-${String(d).padStart(2, "0")}` : "";
  for (const m of t.matchAll(/\b(\d{1,2})[-\/.](\d{1,2})[-\/.](20\d\d)\b/g)) f.push(iso(+m[3], +m[2], +m[1]));
  for (const m of t.matchAll(/\b(\d{1,2})(?:º|°)? de (enero|febrero|marzo|abril|mayo|junio|julio|agosto|septiembre|setiembre|octubre|noviembre|diciembre)(?: (?:de|del) (20\d\d))?/g)) {
    const mm = VIS_MES[m[2]]; let y = m[3] ? +m[3] : y0; if (!m[3] && mm < m0 - 6) y = y0 + 1;   // «5 de enero» escrito en diciembre es del año siguiente
    f.push(iso(y, mm, +m[1]));
  }
  return f.filter(Boolean).sort().pop() || "";
}
function visEventos(D, c) {   // vigentes hoy o que empiezan en los próximos 7 días; nunca uno cuyo propio texto dice que ya terminó (regla 600)
  const lim = visMasDias(D.hoy, 7);
  return ((D.pan && D.pan.ciudades && c.pan && D.pan.ciudades[c.pan]) || [])
    .filter((e) => e && e.t && (e.fin || e.inicio || "") >= D.hoy && (e.inicio || D.hoy) <= lim)
    .filter((e) => { const u = visUltimaFechaTexto(((e.t && e.t.es) || "") + " " + ((e.d && e.d.es) || ""), D.hoy); return !u || u >= D.hoy; })
    .sort((a, b) => String(a.inicio).localeCompare(String(b.inicio))).slice(0, 12);
}
function visCruceros(D) {
  const dias = (D.nav && D.nav.dias) || {}, out = [];
  for (let i = 0; i < 14; i++) {
    const f = visMasDias(D.hoy, i), cr = ((dias[f] && dias[f].cruceros) || []).map((x) => x && x.nombre).filter(Boolean);
    if (i === 0 || cr.length) out.push({ f, cr });
  }
  return out;
}
function visUv(D, l) {   // regla 600: el índice UV es del día; si el dato no es de hoy, no se muestra
  const u = D.th && D.th.fecha === D.hoy && D.th.uv; if (!u || !u.valor) return "";
  const i = VIS_UV_ES.indexOf(String(u.nivel || "").toLowerCase());
  return `${esc(u.valor)} · ${esc(i >= 0 ? VIS_UV[l][i] : u.nivel)}`;
}
function visFeriado(D, l) {
  const f = D.th && D.th.feriado; if (!f || !f.nombre || !(String(f.fecha || "") >= D.hoy)) return "";   // regla 600: nunca un feriado ya pasado
  const tr = (typeof BIENVENIDA_T !== "undefined" && BIENVENIDA_T[l] && BIENVENIDA_T[l].fer && BIENVENIDA_T[l].fer[f.nombre]) || f.nombre;
  return `${esc(tr)} · ${esc(visFecha(f.fecha, l))}`;
}
function visDinero(D, l) {
  const ind = {}; for (const x of (D.pu && D.pu.indicadores) || []) if (x && x.clave) ind[x.clave] = x;
  if (!ind.dolar || !(ind.dolar.valor > 0)) return null;
  const rg = String(ind.dolar.rige || ind.dolar.fecha || ""); if (rg && rg.slice(0, 10) < visMasDias(D.hoy, -5)) return null;   // regla 600: dólar de hace más de 5 días, no
  return { usd: visNum(ind.dolar.valor, l), eur: ind.euro && ind.euro.valor > 0 ? visNum(ind.euro.valor, l) : "", rige: ind.dolar.rige || ind.dolar.fecha || D.hoy };
}
function visCab(l, c, D) {
  const alt = VIS_LANGS.map((x) => `<link rel="alternate" hreflang="${x}" href="https://${DOMINIO}${visUrl(x, c)}">`).join("")
    + `<link rel="alternate" hreflang="x-default" href="https://${DOMINIO}${visUrl("en", c)}">`;
  return alt + (VIS_ACTIVO ? "" : '<meta name="robots" content="noindex">') + `<meta property="og:locale" content="${{ es: "es_CL", en: "en_US", pt: "pt_BR", fr: "fr_FR", de: "de_DE" }[l]}">`;
}
const VIS_CSS = `<style>.vis h1{margin-bottom:4px}.vis .act{color:var(--suave,#5b6577);font-size:.9rem;margin:0 0 14px}.vis-g{display:grid;grid-template-columns:repeat(auto-fit,minmax(210px,1fr));gap:12px;margin:14px 0}.vis-g>div,.vis-ev li,.vis-c a{border:1px solid var(--linea,#dfe3ea);border-radius:14px;background:var(--card,#fff);padding:14px 16px}.vis-g b{display:block;font-size:1.35rem}.vis-g small,.vis-ev small{color:var(--suave,#5b6577)}.vis-ev{list-style:none;padding:0;display:grid;gap:10px}.vis-ev .gr{display:inline-block;margin-left:6px;padding:1px 8px;border-radius:999px;background:#E6F4EA;color:#1E6B34;font-size:.78rem;font-weight:700}.vis-c{display:grid;grid-template-columns:repeat(auto-fit,minmax(200px,1fr));gap:10px;margin:10px 0}.vis-c a{text-decoration:none;color:inherit;display:block}.vis-c a:hover{border-color:#B8892B}.vis-cr li{margin:4px 0}.vis-idi{display:flex;flex-wrap:wrap;gap:8px;margin:0 0 10px}.vis-idi a{font-size:.85rem;padding:3px 10px;border:1px solid var(--linea,#dfe3ea);border-radius:999px;text-decoration:none}.vis-idi a[aria-current]{background:#0B1F3A;color:#fff;border-color:#0B1F3A}</style>`;

function visIdiomas(l, c) {
  return `<nav class="vis-idi" aria-label="Language">${VIS_LANGS.map((x) => `<a href="${visUrl(x, c)}" hreflang="${x}" lang="${x}"${x === l ? ' aria-current="page"' : ""}>${x.toUpperCase()}</a>`).join("")}</nav>`;
}
function visPractico(D, l) {
  const T = VIS_T[l], din = visDinero(D, l), uv = visUv(D, l), fer = visFeriado(D, l), o = [];
  if (din) o.push(`<div><small>${T.din}</small><b>US$ 1 = $${din.usd}</b>${din.eur ? `<small>€ 1 = $${din.eur}</small><br>` : ""}<small>${T.fte}: ${visF(T.fteDin, { f: esc(visFecha(din.rige, l)) })}</small></div>`);
  if (uv) o.push(`<div><small>${T.uv}</small><b>${uv}</b><small>${T.fte}: Cofrade News, ${esc(visFecha(D.th.fecha || D.hoy, l))}</small></div>`);
  if (fer) o.push(`<div><small>${T.fer}</small><b style="font-size:1.05rem">${fer}</b></div>`);
  o.push(`<div><small>${T.urg}</small><b style="font-size:1rem">${T.u}</b></div>`);
  return `<div class="vis-g">${o.join("")}</div>`;
}
function visMas(l) {
  const T = VIS_T[l];
  return `<h2>${T.mas}</h2><ul><li><a href="/bienvenida">${T.bv}</a></li><li><a href="/edicion">${T.ed}</a></li><li><a href="/#puente">${T.sus}</a></li></ul>`;
}
function visLd(l, c, D, titulo, desc, eventos) {
  const url = `https://${DOMINIO}${visUrl(l, c ? c.id : "")}`;
  const g = [{ "@type": "WebPage", "@id": url, url, name: titulo, description: desc, inLanguage: l, dateModified: D.hoy, isPartOf: { "@type": "WebSite", name: "Cofrade News", url: `https://${DOMINIO}/` },
    publisher: { "@type": "NewsMediaOrganization", name: "Cofrade News", url: `https://${DOMINIO}/`, logo: `https://${DOMINIO}/icono-512.png` },
    about: c ? { "@type": "City", name: c.n, containedInPlace: { "@type": "Country", name: "Chile" } } : { "@type": "Country", name: "Chile" } }];
  if (eventos && eventos.length) g.push({ "@type": "ItemList", itemListElement: eventos.map((e, i) => ({ "@type": "ListItem", position: i + 1, item: {
    "@type": "Event", name: visTxt(e, "t", l), startDate: e.inicio || D.hoy, endDate: e.fin || e.inicio || D.hoy, eventStatus: "https://schema.org/EventScheduled",
    eventAttendanceMode: "https://schema.org/OfflineEventAttendanceMode", isAccessibleForFree: !!e.gratis, url: e.url || undefined,
    location: { "@type": "Place", name: c.n, address: { "@type": "PostalAddress", addressLocality: c.n, addressCountry: "CL" } } } })) });
  return `<script type="application/ld+json">${JSON.stringify({ "@context": "https://schema.org", "@graph": g }).replace(/</g, "\\u003c")}</script>`;
}

function visHub(l, D) {
  const T = VIS_T[l];
  const tarj = VIS_CIU.map((c) => {
    const k = visClima(D, c), n = visEventos(D, c).length;
    return `<a href="${visUrl(l, c.id)}"><b>${esc(visN(c, l))}</b><br><small>${k ? `${k.max}° ${T.max} · ${k.min}° ${T.min}` : ""}${n ? ` · ${visF(T.hoyEv, { n })}` : ""}${c.puerto ? ` · ${T.puerto}` : ""}</small></a>`;
  }).join("");
  return `<section class="vis" style="border:0">${visIdiomas(l, "")}<h1>${T.hub}</h1><p class="act">${visF(T.act, { f: esc(visFecha(D.hoy, l)) })}</p><p class="lede">${T.hubD}</p>
${visPractico(D, l)}<h2>${T.ciudades}</h2><div class="vis-c">${tarj}</div>${visMas(l)}</section>`;
}
function visCiudad(l, c, D, ev) {
  const T = VIS_T[l], k = visClima(D, c), o = [];
  o.push(`<section class="vis" style="border:0">${visIdiomas(l, c.id)}<h1>${esc(visF(T.ciu, { c: visN(c, l) }))}</h1><p class="act">${visF(T.act, { f: esc(visFecha(D.hoy, l)) })} · <a href="${visUrl(l, "")}">${T.hub}</a></p>`);
  const g = [];
  if (k) g.push(`<div><small>${T.clima}</small><b>${k.max}° / ${k.min}°</b><small>${T.max} / ${T.min} · ${T.fte}: ${T.fteCl}</small></div>`);
  if (c.marea && D.th && D.th.fecha === D.hoy && (D.th.pleamar || []).length) g.push(`<div><small>${T.marea}</small><b>${D.th.pleamar.map((p) => `${esc(p.hora)} (${esc(p.m)} m)`).join(" · ")}</b><small>${T.fte}: SHOA vía Cofrade News</small></div>`);
  if (g.length) o.push(`<div class="vis-g">${g.join("")}</div>`);
  if (c.cruceros) {
    const cr = visCruceros(D), hoy = cr[0] || { cr: [] }, prox = cr.slice(1, 8);
    o.push(`<h2>${T.cru}</h2><ul class="vis-cr"><li><b>${T.cruHoy}:</b> ${hoy.cr.length ? hoy.cr.map(esc).join(", ") : T.cruSin}</li>${prox.length ? `<li><b>${T.cruProx}:</b><ul>${prox.map((d) => `<li>${esc(visFecha(d.f, l))}: ${d.cr.map(esc).join(", ")}</li>`).join("")}</ul></li>` : ""}</ul>
<p><small>${T.fte}: ${Object.keys((D.nav && D.nav.fuentes) || {}).map(esc).join(", ")}</small></p>`);
  }
  o.push(`<h2>${T.ev}</h2>`);
  o.push(ev.length ? `<ul class="vis-ev">${ev.map((e) => {
    const t = visTxt(e, "t", l), d = visTxt(e, "d", l);
    const cuando = e.inicio && e.fin && e.inicio !== e.fin ? visF(T.del, { a: esc(visFecha(e.inicio, l)), b: esc(visFecha(e.fin, l)) }) : esc(visFecha(e.inicio || e.fin || D.hoy, l));
    return `<li><b>${esc(t)}</b>${e.gratis ? `<span class="gr">${T.gratis}</span>` : ""}<br><small>${cuando}</small>${d ? `<br>${esc(d)}` : ""}${e.url ? `<br><small>${T.fte}: <a href="${esc(e.url)}" rel="noopener" target="_blank">${esc(e.fuente || e.url)}</a></small>` : ""}</li>`;
  }).join("")}</ul>` : `<p>${T.sinEv}</p>`);
  o.push(visPractico(D, l));
  o.push(`<h2>${T.otras}</h2><div class="vis-c">${VIS_CIU.filter((x) => x.id !== c.id).map((x) => `<a href="${visUrl(l, x.id)}"><b>${esc(visN(x, l))}</b></a>`).join("")}</div>`);
  o.push(visMas(l) + "</section>");
  return o.join("");
}

async function paginaVisitantes(ctx, l, cid) {
  const D = await visDatos(ctx), T = VIS_T[l], c = VIS_CIU.find((x) => x.id === cid) || null;
  const ev = c ? visEventos(D, c) : [];
  const titulo = c ? visF(T.ciu, { c: visN(c, l) }) : T.hub, desc = c ? visF(T.ciuD, { c: visN(c, l) }) : T.hubD;
  const cuerpo = VIS_CSS + (c ? visCiudad(l, c, D, ev) : visHub(l, D)) + visLd(l, c, D, titulo, desc, ev);
  const h = marco({ titulo: `${titulo} · Cofrade News`, descripcion: desc, cuerpo, canonica: visUrl(l, cid), cab: visCab(l, cid, D) }).replace('<html lang="es-CL">', `<html lang="${l}">`);
  return new Response(h, { headers: { "Content-Type": "text/html; charset=utf-8", "Cache-Control": "public, max-age=900", ...SEGURIDAD } });
}
function visSitemap() {   // solo cuando Germán apruebe (VIS_ACTIVO)
  if (!VIS_ACTIVO) return [];
  const hoy = fechaChile(), x = [];
  for (const l of VIS_LANGS) { x.push([`https://${DOMINIO}${visUrl(l, "")}`, hoy]); for (const c of VIS_CIU) x.push([`https://${DOMINIO}${visUrl(l, c.id)}`, hoy]); }
  return x;
}
