// ---------- 08-12-2026: «Datos para Turistas» (/bienvenida). Germán: «para que los extranjeros que arriban a Chile, con Roaming o
// mal internet tengan acceso a los principales datos que necesitan». Nace del piloto del 06-12 (Edición Bienvenida). Una página
// chica (sin imágenes, sin fuentes externas, sin gráficos), en 5 idiomas, que el aparato guarda para abrirla sin señal (sw.js).
// Datos reales del repositorio, cada uno con su fuente y fecha: dólar y euro (pulso), clima y aire de Santiago, próximas llegadas
// internacionales a SCL y lo que más recomiendan los viajeros (Turismo, sin empresas ni temas políticos, regla 169).
const BV_NAC = new Set(["ANF", "PMC", "CCP", "PUQ", "CJC", "IQQ", "ARI", "LSC", "ZCO", "ZAL", "CPO", "BBA", "PNT", "ZOS", "MHC", "IPC", "WCA",
  "ZPC", "PZS", "ESR", "CCH", "LGR"]);   // aeropuertos chilenos: sus vuelos no son llegadas internacionales

function bvAhoraChile() {
  const f = new Intl.DateTimeFormat("en-CA", { timeZone: "America/Santiago", year: "numeric", month: "2-digit", day: "2-digit", hour: "2-digit", minute: "2-digit", hourCycle: "h23" })
    .formatToParts(new Date()).reduce((a, x) => (a[x.type] = x.value, a), {});
  return { fecha: `${f.year}-${f.month}-${f.day}`, hora: `${f.hour}:${f.minute}` };
}
const BV_UV = ["Bajo", "Moderado", "Alto", "Muy alto", "Extremo"];
function bvMenosDias(f, n) { const d = new Date(f + "T12:00:00Z"); d.setUTCDate(d.getUTCDate() - n); return d.toISOString().slice(0, 10); }
function bvMenos(hhmm, min) { const [h, m] = hhmm.split(":").map(Number), t = Math.max(0, h * 60 + m - min); return String(Math.floor(t / 60)).padStart(2, "0") + ":" + String(t % 60).padStart(2, "0"); }
async function bvJson(ruta, seg, ctx) {
  try { const r = await desdeGitHub(ruta, seg, ctx); return r ? await r.clone().json() : null; } catch (e) { return null; }
}

async function datosBienvenida(ctx) {
  const [p, clima, aire, vuelos, reco, th] = await Promise.all([bvJson("datos/pulso.json", 300, ctx), bvJson("datos/clima-openmeteo.json", 900, ctx),
    bvJson("datos/aire.json", 900, ctx), bvJson("datos/vuelos-hoy.json", 300, ctx), bvJson("herramientas/turismo/recomendados.json", 3600, ctx), bvJson("datos/turistas-hoy.json", 900, ctx)]);
  const ahora = bvAhoraChile(), D = { hoy: ahora.fecha };
  const ind = {}; for (const x of (p && p.indicadores) || []) if (x && x.clave) ind[x.clave] = x;
  if (ind.dolar && ind.dolar.valor > 0) { D.usd = ind.dolar.valor; D.rige = ind.dolar.rige || ind.dolar.fecha || ""; }
  if (ind.euro && ind.euro.valor > 0) D.eur = ind.euro.valor;
  // 12-12-2026 (regla 258): «Tu día en 10 segundos» para turistas, sin repetir lo que la página ya muestra (dólar, euro y clima):
  // UF (pulso) e índice UV, pleamar de Valparaíso y próximo feriado de la edición del día (herramientas/turistas_hoy.py).
  if (ind.uf && ind.uf.valor > 0) { D.uf = ind.uf.valor; D.fuf = ind.uf.rige || ind.uf.fecha || ahora.fecha; }
  if (th && /^\d{4}-\d{2}-\d{2}$/.test(th.fecha || "") && th.fecha >= bvMenosDias(ahora.fecha, 1)) {
    if (th.uv && /^\d{1,2}(\.\d)?$/.test(th.uv.valor) && BV_UV.includes(th.uv.nivel)) D.uv = { v: th.uv.valor, n: BV_UV.indexOf(th.uv.nivel) };
    if (Array.isArray(th.pleamar) && th.pleamar.length) D.plea = th.pleamar.filter((x) => x && /^\d{2}:\d{2}$/.test(x.hora)).slice(0, 2).map((x) => [x.hora, String(x.m).slice(0, 4)]);
    if (th.feriado && /^\d{4}-\d{2}-\d{2}$/.test(th.feriado.fecha) && th.feriado.fecha >= ahora.fecha) D.fer = { n: String(th.feriado.nombre || "").slice(0, 60), f: th.feriado.fecha };
    D.fth = th.fecha;
  }
  // Clima: máxima y mínima de HOY en Santiago (horas de Open-Meteo pasadas a hora de Chile)
  const horas = (clima && clima.ciudades && clima.ciudades.santiago) || [];
  const fmt = new Intl.DateTimeFormat("en-CA", { timeZone: "America/Santiago", year: "numeric", month: "2-digit", day: "2-digit" });
  const tHoy = horas.filter((h) => h && typeof h.temp === "number" && fmt.format(new Date(h.time)) === ahora.fecha).map((h) => h.temp);
  if (tHoy.length >= 6) { D.tmax = Math.round(Math.max(...tHoy)); D.tmin = Math.round(Math.min(...tHoy)); D.fclima = ahora.fecha; }
  const a = ((aire && aire.ciudades) || []).find((x) => x && x.nombre === "Santiago");
  if (a && typeof a.aqi_us === "number" && String(a.medido || "").slice(0, 10) === ahora.fecha) D.aqi = a.aqi_us;
  // Próximas llegadas internacionales a Santiago (desde 20 minutos atrás), sin vuelos de carga (5Y) ni códigos compartidos repetidos
  const scl = vuelos && vuelos.fecha === ahora.fecha && vuelos.aeropuertos && vuelos.aeropuertos.SCL;
  if (scl) {
    const desde = bvMenos(ahora.hora, 20), vis = new Set(), lleg = [];
    for (const x of [...(scl.llegadas || [])].sort((u, v) => (u.hora_programada || "").localeCompare(v.hora_programada || ""))) {
      if (!x || !x.hora_programada || x.fecha && x.fecha !== ahora.fecha || BV_NAC.has(x.iata) || /^5Y/.test(x.vuelo || "")) continue;
      if ((x.hora_estimada || x.hora_programada) < desde) continue;
      const k = x.hora_programada + x.iata; if (vis.has(k)) continue; vis.add(k);
      lleg.push({ h: x.hora_programada, e: x.hora_estimada || "", v: String(x.vuelo || "").slice(0, 10), c: String(x.lugar || "").slice(0, 40), i: String(x.iata || "").slice(0, 4) });
      if (lleg.length >= 8) break;
    }
    if (lleg.length) { D.lleg = lleg; D.fvuelos = ahora.fecha; }
  }
  const stgo = reco && reco.ciudades && reco.ciudades.Santiago;
  if (stgo && Array.isArray(stgo.lugares) && stgo.lugares.length) { D.lug = stgo.lugares.slice(0, 6).map((n) => String(n).slice(0, 60)); D.freco = reco.consultado || ""; }
  D.nciud = reco && reco.ciudades ? Object.keys(reco.ciudades).length : 0;
  return D;
}

const BIENVENIDA_T = {
es: { h1: "Bienvenido a Chile", sub: "Lo que necesitas en tus primeros minutos en Santiago: al día, verificado y en tu idioma. Esta página queda guardada en tu teléfono para abrirla sin señal.", hora: "hora de Santiago", dinero: "Dinero", clima: "Santiago hoy", fteClima: "Fuente: Open-Meteo y aqicn.org, {f}.", lleg: "Próximas llegadas internacionales", thH: "Hora", thV: "Vuelo", thD: "Desde", fteVuelos: "Fuente: AeroDataBox, aeropuerto de Santiago (SCL), {f}. Hora estimada en verde.", util: "Útil al llegar", u131: "Ambulancia (SAMU)", u133: "Carabineros (policía)", u132: "Bomberos", uEnch: "50 Hz · enchufes tipo C y L", uMon: "Peso chileno", uProp: "Propina sugerida en restaurantes", reco: "Santiago: lo que más recomiendan los viajeros", fteReco: "Según las opiniones de viajeros en Tripadvisor, consultado el {f}.", leer: "Leer Cofrade News completo", turismo: "Guía de Turismo: {n} ciudades de Chile", pie: "Cofrade News · www.cofrad.es · Cada dato con su fuente y su fecha.", aq: ["Aire: bueno", "Aire: moderado", "Aire: dañino para grupos sensibles", "Aire: dañino"], max: "máx", min: "mín", fteDin: "Dólar observado del Banco Central de Chile, rige el {f}.", est: "estimada", sinDato: "Dato no disponible en este momento.", guardada: "Guardada para abrir sin señal", hoyT: "Tu día en 10 segundos", hUf: "UF de hoy", hUfS: "Unidad de Fomento: arriendos y precios grandes", hUv: "Índice UV", uvN: ["Bajo", "Moderado", "Alto", "Muy alto", "Extremo"], hPlea: "Pleamar en Valparaíso", hPleaS: "marea alta: {m}", hFer: "Próximo feriado", hHoy: "hoy", hMan: "mañana", hEn: "en {n} días", fteHoy: "Fuente: Banco Central (UF) y la edición de Cofrade News del {f}.", fer: {} },
en: { h1: "Welcome to Chile", sub: "What you need in your first minutes in Santiago: up to date, verified and in your language. This page stays saved on your phone so you can open it without signal.", hora: "Santiago time", dinero: "Money", clima: "Santiago today", fteClima: "Source: Open-Meteo and aqicn.org, {f}.", lleg: "Next international arrivals", thH: "Time", thV: "Flight", thD: "From", fteVuelos: "Source: AeroDataBox, Santiago airport (SCL), {f}. Estimated time in green.", util: "Useful on arrival", u131: "Ambulance (SAMU)", u133: "Carabineros (police)", u132: "Fire brigade", uEnch: "50 Hz · type C and L plugs", uMon: "Chilean peso", uProp: "Suggested tip at restaurants", reco: "Santiago: what travellers recommend most", fteReco: "Based on traveller reviews on Tripadvisor, checked on {f}.", leer: "Read the full Cofrade News", turismo: "Travel guide: {n} Chilean cities", pie: "Cofrade News · www.cofrad.es · Every figure with its source and date.", aq: ["Air: good", "Air: moderate", "Air: unhealthy for sensitive groups", "Air: unhealthy"], max: "high", min: "low", fteDin: "Central Bank of Chile official dollar rate, valid on {f}.", est: "estimated", sinDato: "Not available right now.", guardada: "Saved to open without signal", hoyT: "Your day in 10 seconds", hUf: "UF today", hUfS: "Chile's inflation-linked unit: rents and big prices", hUv: "UV index", uvN: ["Low", "Moderate", "High", "Very high", "Extreme"], hPlea: "High tide in Valparaíso", hPleaS: "high tide: {m}", hFer: "Next public holiday", hHoy: "today", hMan: "tomorrow", hEn: "in {n} days", fteHoy: "Source: Central Bank of Chile (UF) and the Cofrade News edition of {f}.", fer: {"Año Nuevo": "New Year's Day", "Viernes Santo": "Good Friday", "Sábado Santo": "Holy Saturday", "Día del Trabajo": "Labour Day", "Día Nacional del Trabajo": "Labour Day", "Glorias Navales": "Navy Day", "Día de las Glorias Navales": "Navy Day", "Pueblos Indígenas": "Indigenous Peoples' Day", "Día Nacional de los Pueblos Indígenas": "Indigenous Peoples' Day", "San Pedro y San Pablo": "Saint Peter and Saint Paul", "Virgen del Carmen": "Our Lady of Mount Carmel", "Día de la Virgen del Carmen": "Our Lady of Mount Carmel", "Asunción de la Virgen": "Assumption of Mary", "Independencia Nacional": "Independence Day", "Fiestas Patrias": "Independence Day", "Glorias del Ejército": "Army Day", "Día de las Glorias del Ejército": "Army Day", "Encuentro de Dos Mundos": "Meeting of Two Worlds (Columbus Day)", "Día del Encuentro de Dos Mundos": "Meeting of Two Worlds (Columbus Day)", "Iglesias Evangélicas": "Evangelical Churches Day", "Día de las Iglesias Evangélicas y Protestantes": "Evangelical Churches Day", "Todos los Santos": "All Saints' Day", "Día de Todos los Santos": "All Saints' Day", "Inmaculada Concepción": "Immaculate Conception", "Navidad": "Christmas"} },
pt: { h1: "Bem-vindo ao Chile", sub: "O que você precisa nos primeiros minutos em Santiago: atualizado, verificado e no seu idioma. Esta página fica salva no seu celular para abrir sem sinal.", hora: "hora de Santiago", dinero: "Dinheiro", clima: "Santiago hoje", fteClima: "Fonte: Open-Meteo e aqicn.org, {f}.", lleg: "Próximas chegadas internacionais", thH: "Hora", thV: "Voo", thD: "De", fteVuelos: "Fonte: AeroDataBox, aeroporto de Santiago (SCL), {f}. Hora estimada em verde.", util: "Útil na chegada", u131: "Ambulância (SAMU)", u133: "Carabineros (polícia)", u132: "Bombeiros", uEnch: "50 Hz · tomadas tipo C e L", uMon: "Peso chileno", uProp: "Gorjeta sugerida em restaurantes", reco: "Santiago: o que os viajantes mais recomendam", fteReco: "Segundo as opiniões de viajantes no Tripadvisor, consultado em {f}.", leer: "Ler o Cofrade News completo", turismo: "Guia de turismo: {n} cidades do Chile", pie: "Cofrade News · www.cofrad.es · Cada dado com sua fonte e data.", aq: ["Ar: bom", "Ar: moderado", "Ar: prejudicial para grupos sensíveis", "Ar: prejudicial"], max: "máx", min: "mín", fteDin: "Dólar observado do Banco Central do Chile, vigente em {f}.", est: "estimada", sinDato: "Dado indisponível no momento.", guardada: "Salva para abrir sem sinal", hoyT: "Seu dia em 10 segundos", hUf: "UF de hoje", hUfS: "Unidade chilena ligada à inflação: aluguéis e preços altos", hUv: "Índice UV", uvN: ["Baixo", "Moderado", "Alto", "Muito alto", "Extremo"], hPlea: "Maré alta em Valparaíso", hPleaS: "maré alta: {m}", hFer: "Próximo feriado", hHoy: "hoje", hMan: "amanhã", hEn: "em {n} dias", fteHoy: "Fonte: Banco Central do Chile (UF) e a edição do Cofrade News de {f}.", fer: {"Año Nuevo": "Ano-Novo", "Viernes Santo": "Sexta-feira Santa", "Sábado Santo": "Sábado Santo", "Día del Trabajo": "Dia do Trabalho", "Día Nacional del Trabajo": "Dia do Trabalho", "Glorias Navales": "Dia da Marinha", "Día de las Glorias Navales": "Dia da Marinha", "Pueblos Indígenas": "Dia dos Povos Indígenas", "Día Nacional de los Pueblos Indígenas": "Dia dos Povos Indígenas", "San Pedro y San Pablo": "São Pedro e São Paulo", "Virgen del Carmen": "Nossa Senhora do Carmo", "Día de la Virgen del Carmen": "Nossa Senhora do Carmo", "Asunción de la Virgen": "Assunção de Maria", "Independencia Nacional": "Independência do Chile", "Fiestas Patrias": "Independência do Chile", "Glorias del Ejército": "Dia do Exército", "Día de las Glorias del Ejército": "Dia do Exército", "Encuentro de Dos Mundos": "Encontro de Dois Mundos", "Día del Encuentro de Dos Mundos": "Encontro de Dois Mundos", "Iglesias Evangélicas": "Dia das Igrejas Evangélicas", "Día de las Iglesias Evangélicas y Protestantes": "Dia das Igrejas Evangélicas", "Todos los Santos": "Dia de Todos os Santos", "Día de Todos los Santos": "Dia de Todos os Santos", "Inmaculada Concepción": "Imaculada Conceição", "Navidad": "Natal"} },
fr: { h1: "Bienvenue au Chili", sub: "Ce qu’il vous faut dans vos premières minutes à Santiago : à jour, vérifié et dans votre langue. Cette page reste enregistrée sur votre téléphone pour l’ouvrir sans réseau.", hora: "heure de Santiago", dinero: "Argent", clima: "Santiago aujourd’hui", fteClima: "Source : Open-Meteo et aqicn.org, {f}.", lleg: "Prochaines arrivées internationales", thH: "Heure", thV: "Vol", thD: "Provenance", fteVuelos: "Source : AeroDataBox, aéroport de Santiago (SCL), {f}. Heure estimée en vert.", util: "Utile à l’arrivée", u131: "Ambulance (SAMU)", u133: "Carabineros (police)", u132: "Pompiers", uEnch: "50 Hz · prises de type C et L", uMon: "Peso chilien", uProp: "Pourboire suggéré au restaurant", reco: "Santiago : ce que les voyageurs recommandent le plus", fteReco: "D’après les avis de voyageurs sur Tripadvisor, consulté le {f}.", leer: "Lire Cofrade News en entier", turismo: "Guide touristique : {n} villes du Chili", pie: "Cofrade News · www.cofrad.es · Chaque donnée avec sa source et sa date.", aq: ["Air : bon", "Air : modéré", "Air : mauvais pour les personnes sensibles", "Air : mauvais"], max: "max", min: "min", fteDin: "Dollar officiel de la Banque centrale du Chili, en vigueur le {f}.", est: "estimée", sinDato: "Donnée indisponible pour le moment.", guardada: "Enregistrée pour l’ouvrir sans réseau", hoyT: "Votre journée en 10 secondes", hUf: "UF du jour", hUfS: "Unité chilienne indexée sur l’inflation : loyers et gros prix", hUv: "Indice UV", uvN: ["Faible", "Modéré", "Élevé", "Très élevé", "Extrême"], hPlea: "Marée haute à Valparaíso", hPleaS: "marée haute : {m}", hFer: "Prochain jour férié", hHoy: "aujourd’hui", hMan: "demain", hEn: "dans {n} jours", fteHoy: "Source : Banque centrale du Chili (UF) et l’édition Cofrade News du {f}.", fer: {"Año Nuevo": "Jour de l’An", "Viernes Santo": "Vendredi saint", "Sábado Santo": "Samedi saint", "Día del Trabajo": "Fête du Travail", "Día Nacional del Trabajo": "Fête du Travail", "Glorias Navales": "Jour de la Marine", "Día de las Glorias Navales": "Jour de la Marine", "Pueblos Indígenas": "Journée des peuples autochtones", "Día Nacional de los Pueblos Indígenas": "Journée des peuples autochtones", "San Pedro y San Pablo": "Saint Pierre et saint Paul", "Virgen del Carmen": "Notre-Dame du Mont-Carmel", "Día de la Virgen del Carmen": "Notre-Dame du Mont-Carmel", "Asunción de la Virgen": "Assomption", "Independencia Nacional": "Fête de l’Indépendance", "Fiestas Patrias": "Fête de l’Indépendance", "Glorias del Ejército": "Jour de l’Armée", "Día de las Glorias del Ejército": "Jour de l’Armée", "Encuentro de Dos Mundos": "Rencontre de deux mondes", "Día del Encuentro de Dos Mundos": "Rencontre de deux mondes", "Iglesias Evangélicas": "Journée des Églises évangéliques", "Día de las Iglesias Evangélicas y Protestantes": "Journée des Églises évangéliques", "Todos los Santos": "Toussaint", "Día de Todos los Santos": "Toussaint", "Inmaculada Concepción": "Immaculée Conception", "Navidad": "Noël"} },
de: { h1: "Willkommen in Chile", sub: "Was Sie in Ihren ersten Minuten in Santiago brauchen: aktuell, geprüft und in Ihrer Sprache. Diese Seite bleibt auf Ihrem Handy gespeichert und öffnet sich auch ohne Empfang.", hora: "Ortszeit Santiago", dinero: "Geld", clima: "Santiago heute", fteClima: "Quelle: Open-Meteo und aqicn.org, {f}.", lleg: "Nächste internationale Ankünfte", thH: "Zeit", thV: "Flug", thD: "Aus", fteVuelos: "Quelle: AeroDataBox, Flughafen Santiago (SCL), {f}. Voraussichtliche Zeit in Grün.", util: "Nützlich bei der Ankunft", u131: "Rettungsdienst (SAMU)", u133: "Carabineros (Polizei)", u132: "Feuerwehr", uEnch: "50 Hz · Stecker Typ C und L", uMon: "Chilenischer Peso", uProp: "Empfohlenes Trinkgeld im Restaurant", reco: "Santiago: was Reisende am meisten empfehlen", fteReco: "Nach Bewertungen von Reisenden auf Tripadvisor, abgerufen am {f}.", leer: "Cofrade News vollständig lesen", turismo: "Reiseführer: {n} Städte Chiles", pie: "Cofrade News · www.cofrad.es · Jede Zahl mit Quelle und Datum.", aq: ["Luft: gut", "Luft: mäßig", "Luft: ungesund für empfindliche Gruppen", "Luft: ungesund"], max: "max", min: "min", fteDin: "Offizieller Dollarkurs der Zentralbank Chiles, gültig am {f}.", est: "voraussichtlich", sinDato: "Derzeit nicht verfügbar.", guardada: "Gespeichert, öffnet ohne Empfang", hoyT: "Ihr Tag in 10 Sekunden", hUf: "UF heute", hUfS: "Chilenische inflationsgebundene Einheit: Mieten und große Preise", hUv: "UV-Index", uvN: ["Niedrig", "Mäßig", "Hoch", "Sehr hoch", "Extrem"], hPlea: "Flut in Valparaíso", hPleaS: "Hochwasser: {m}", hFer: "Nächster Feiertag", hHoy: "heute", hMan: "morgen", hEn: "in {n} Tagen", fteHoy: "Quelle: Zentralbank Chiles (UF) und die Cofrade-News-Ausgabe vom {f}.", fer: {"Año Nuevo": "Neujahr", "Viernes Santo": "Karfreitag", "Sábado Santo": "Karsamstag", "Día del Trabajo": "Tag der Arbeit", "Día Nacional del Trabajo": "Tag der Arbeit", "Glorias Navales": "Tag der Marine", "Día de las Glorias Navales": "Tag der Marine", "Pueblos Indígenas": "Tag der indigenen Völker", "Día Nacional de los Pueblos Indígenas": "Tag der indigenen Völker", "San Pedro y San Pablo": "Peter und Paul", "Virgen del Carmen": "Unsere Liebe Frau vom Berge Karmel", "Día de la Virgen del Carmen": "Unsere Liebe Frau vom Berge Karmel", "Asunción de la Virgen": "Mariä Himmelfahrt", "Independencia Nacional": "Unabhängigkeitstag", "Fiestas Patrias": "Unabhängigkeitstag", "Glorias del Ejército": "Tag des Heeres", "Día de las Glorias del Ejército": "Tag des Heeres", "Encuentro de Dos Mundos": "Begegnung zweier Welten", "Día del Encuentro de Dos Mundos": "Begegnung zweier Welten", "Iglesias Evangélicas": "Tag der evangelischen Kirchen", "Día de las Iglesias Evangélicas y Protestantes": "Tag der evangelischen Kirchen", "Todos los Santos": "Allerheiligen", "Día de Todos los Santos": "Allerheiligen", "Inmaculada Concepción": "Mariä Empfängnis", "Navidad": "Weihnachten"} },
};

const BIENVENIDA_CSS = `@media (max-width:899px){body:has(a.cn-volverm) .hero{padding-top:58px}}:root{--navy:#0B1F3A;--oro:#C9A14A;--oro2:#B8892B;--papel:#FAF7F0;--tinta:#1B2333;--gris:#5B6475;--linea:rgba(11,31,58,.12);--ok:#1E7A4C;
--serif:Georgia,"Times New Roman",serif;--sans:system-ui,-apple-system,"Segoe UI",Roboto,sans-serif;--r:16px}
*{box-sizing:border-box}html{-webkit-text-size-adjust:100%}body{margin:0;background:var(--papel);color:var(--tinta);font:16px/1.5 var(--sans)}a{color:inherit}
header{background:radial-gradient(120% 90% at 85% 0%,#1d4378 0%,var(--navy) 60%);color:#fff;padding:20px 18px 26px}
.top{display:flex;align-items:center;justify-content:space-between;gap:12px;max-width:760px;margin:0 auto}
.marca{font:700 18px/1 var(--serif);white-space:nowrap;text-decoration:none}.marca span{color:var(--oro)}
.idiomas{display:flex;gap:4px;justify-content:flex-end}
.idiomas button{min-width:38px;height:36px;padding:0 6px;border-radius:18px;border:1.5px solid rgba(201,161,74,.7);background:transparent;color:#fff;font:800 12.5px/1 var(--sans);letter-spacing:.5px;cursor:pointer}
.idiomas button[aria-pressed=true]{background:var(--oro);border-color:var(--oro);color:var(--navy)}.idiomas button:focus-visible{outline:3px solid #fff;outline-offset:2px}
.hero{max-width:760px;margin:22px auto 0}.hero h1{font:700 clamp(30px,8vw,46px)/1.05 var(--serif);margin:0 0 10px}.hero p{margin:0;color:#D6DEEA;font-size:16.5px;max-width:36em}
.reloj{margin-top:18px;display:inline-flex;align-items:baseline;gap:10px;background:rgba(255,255,255,.08);border:1px solid rgba(255,255,255,.16);border-radius:14px;padding:10px 14px}
.reloj b{font:700 28px/1 var(--sans);font-variant-numeric:tabular-nums}.reloj small{color:#C9D3E2;font-size:13px}
.guard{display:none;margin:12px 0 0 10px;font-size:12.5px;color:#C9D3E2}.guard.si{display:inline-block}
main{max-width:760px;margin:0 auto;padding:18px 16px 40px}.grid{display:grid;grid-template-columns:1fr;gap:12px}@media (min-width:640px){.grid{grid-template-columns:1fr 1fr}}
.card{background:#fff;border:1px solid var(--linea);border-radius:var(--r);padding:16px}
.card h2{font:700 13px/1.2 var(--sans);letter-spacing:.8px;text-transform:uppercase;color:var(--oro2);margin:0 0 10px}
.dato{font:700 30px/1.1 var(--sans);font-variant-numeric:tabular-nums;color:var(--navy)}.dato small{font-size:15px;font-weight:600;color:var(--gris)}
.fila{display:flex;justify-content:space-between;gap:10px;align-items:baseline;padding:4px 0}.fte{font-size:12.5px;color:var(--gris);margin-top:10px}
.conv{display:flex;gap:8px;margin-top:12px;align-items:center;flex-wrap:wrap}
.conv input,.conv select{height:44px;border:1.5px solid var(--linea);border-radius:12px;padding:0 12px;font:600 16px var(--sans);color:var(--tinta);background:#fff}
.conv input{width:110px}.conv output{font:700 18px var(--sans);color:var(--navy)}
.aire{display:inline-flex;align-items:center;gap:6px;background:#E7F4EC;color:var(--ok);font:700 13px var(--sans);border-radius:999px;padding:5px 10px;margin-top:8px}
.aire.a1{background:#FFF4D6;color:#8A5A00}.aire.a2,.aire.a3{background:#FDE7E4;color:#A1261A}
section{margin-top:22px}section>h2{font:700 22px/1.2 var(--serif);color:var(--navy);margin:0 0 10px}
table{width:100%;border-collapse:collapse;background:#fff;border:1px solid var(--linea);border-radius:var(--r);overflow:hidden;font-size:15px}
th,td{text-align:left;padding:10px 12px;border-bottom:1px solid var(--linea)}th{font:700 12px var(--sans);letter-spacing:.6px;text-transform:uppercase;color:var(--gris);background:#F4F0E6}
td.h{font-variant-numeric:tabular-nums;font-weight:700;white-space:nowrap}td .e{display:block;font-size:12.5px;color:var(--ok);font-weight:600}tr:last-child td{border-bottom:0}
.util{display:grid;grid-template-columns:1fr 1fr;gap:10px}@media (min-width:640px){.util{grid-template-columns:repeat(3,1fr)}}
.util .card{padding:14px}.util b{display:block;font:700 22px/1.1 var(--sans);color:var(--navy)}.util a{text-decoration:none}.util span{font-size:13.5px;color:var(--gris)}
ol.reco{margin:0;padding:0;list-style:none;counter-reset:n;display:grid;gap:8px}
ol.reco li{counter-increment:n;background:#fff;border:1px solid var(--linea);border-radius:12px;padding:12px 14px 12px 48px;position:relative;font-weight:600}
ol.reco li::before{content:counter(n);position:absolute;left:12px;top:50%;transform:translateY(-50%);width:26px;height:26px;border-radius:50%;background:var(--navy);color:var(--oro);font:800 13px/26px var(--sans);text-align:center}
.cta{display:grid;gap:10px;margin-top:22px}
.btn{display:flex;align-items:center;justify-content:center;min-height:52px;border-radius:14px;font:800 16px var(--sans);text-decoration:none;border:2px solid var(--navy);color:var(--navy);background:#fff;text-align:center;padding:0 12px}
.btn.p{background:var(--navy);color:#fff}.btn:focus-visible{outline:3px solid var(--oro);outline-offset:2px}
.hoy{margin:4px 0 18px}.hoy>h2{font:700 13px/1.2 var(--sans);letter-spacing:.8px;text-transform:uppercase;color:var(--oro2);margin:0 0 10px}.hoyg{display:grid;grid-template-columns:1fr 1fr;gap:10px}@media (min-width:640px){.hoyg{grid-template-columns:repeat(4,1fr)}}
.ficha{background:#fff;border:1px solid var(--linea);border-radius:14px;padding:12px 14px;min-width:0}.ficha.oculto{display:none}.ficha small{display:block;font-size:12.5px;color:var(--gris)}.ficha b{display:block;font:700 21px/1.2 var(--sans);color:var(--navy);font-variant-numeric:tabular-nums;margin-top:2px}.ficha span{display:block;font-size:12.5px;color:var(--gris);margin-top:2px}
.oculto{display:none}footer{max-width:760px;margin:0 auto;padding:0 16px 40px;font-size:12.5px;color:var(--gris)}`;

function paginaBienvenidaHtml(D) {
  const datos = JSON.stringify(D).replace(/</g, "\\u003c"), textos = JSON.stringify(BIENVENIDA_T).replace(/</g, "\\u003c");
  return `<!DOCTYPE html><html lang="es"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">
<title>Bienvenido a Chile · Welcome to Chile · Cofrade News</title>
<meta name="description" content="Datos para turistas en Chile: dólar y euro en pesos, clima y aire de Santiago, próximas llegadas internacionales, teléfonos de emergencia y lo que más recomiendan los viajeros. En 5 idiomas, también sin señal.">
<link rel="canonical" href="https://${DOMINIO}/bienvenida"><meta name="theme-color" content="#0B1F3A"><link rel="icon" href="/icono-192.png">
<style>${BIENVENIDA_CSS}</style></head><body>
<header><div class="top" data-cn-cab><a class="marca" href="/">Cofrade <span>News</span></a>
<div class="idiomas" role="group" aria-label="Idioma / Language"><button type="button" data-l="es">ES</button><button type="button" data-l="en">EN</button><button type="button" data-l="pt">PT</button><button type="button" data-l="fr">FR</button><button type="button" data-l="de">DE</button></div></div>
<div class="hero"><h1 data-t="h1"></h1><p data-t="sub"></p><div class="reloj"><b id="hora">--:--</b><small data-t="hora"></small></div><span class="guard" id="guard" data-t="guardada"></span></div></header>
<main><section class="hoy oculto" id="sHoy"><h2 data-t="hoyT"></h2><div class="hoyg"><div class="ficha" id="fUf"><small data-t="hUf"></small><b></b><span></span></div><div class="ficha" id="fUv"><small data-t="hUv"></small><b></b><span></span></div><div class="ficha" id="fPlea"><small data-t="hPlea"></small><b></b><span></span></div><div class="ficha" id="fFer"><small data-t="hFer"></small><b></b><span></span></div></div><div class="fte" id="fteHoy"></div></section>
<div class="grid">
<div class="card" id="cDin"><h2 data-t="dinero"></h2><div class="fila"><span>1 USD</span><span class="dato" id="usd"></span></div><div class="fila"><span>1 EUR</span><span class="dato" id="eur"></span></div>
<div class="conv"><input id="monto" type="number" inputmode="decimal" min="0" value="100" aria-label="Monto / Amount"><select id="mon" aria-label="Moneda / Currency"><option value="usd">USD</option><option value="eur">EUR</option></select><span>=</span><output id="res"></output></div>
<div class="fte" id="fteDin"></div></div>
<div class="card" id="cClima"><h2 data-t="clima"></h2><div class="dato" id="temp"></div><div class="aire" id="aire"></div><div class="fte" id="fteClima"></div></div></div>
<section id="sLleg"><h2 data-t="lleg"></h2><table><thead><tr><th data-t="thH"></th><th data-t="thV"></th><th data-t="thD"></th></tr></thead><tbody id="tLleg"></tbody></table><div class="fte" id="fteVuelos"></div></section>
<section><h2 data-t="util"></h2><div class="util">
<a class="card" href="tel:131"><b>131</b><span data-t="u131"></span></a><a class="card" href="tel:133"><b>133</b><span data-t="u133"></span></a><a class="card" href="tel:132"><b>132</b><span data-t="u132"></span></a>
<div class="card"><b>220 V</b><span data-t="uEnch"></span></div><div class="card"><b>CLP $</b><span data-t="uMon"></span></div><div class="card"><b>10 %</b><span data-t="uProp"></span></div></div></section>
<section id="sReco"><h2 data-t="reco"></h2><ol class="reco" id="reco"></ol><div class="fte" id="fteReco"></div></section>
<div class="cta"><a class="btn p" id="lnkEd" href="/edicion" data-t="leer"></a><a class="btn" id="lnkTur" href="/edicion#turismo-sec"></a></div></main>
<footer data-t="pie"></footer>
<script>(function(){var D=${datos},T=${textos},LOC={es:"es-CL",en:"en-GB",pt:"pt-BR",fr:"fr-FR",de:"de-DE"},l="es",$=function(i){return document.getElementById(i)};
function clp(n){return "$"+n.toLocaleString("es-CL",{minimumFractionDigits:2,maximumFractionDigits:2})}
function fe(iso){var p=String(iso||"").split("-");return p.length===3?p[2]+"-"+p[1]+"-"+p[0]:""}
function r(s,f){return s.replace("{f}",fe(f)).replace("{n}",D.nciud||23)}
function esc(s){return String(s).replace(/[<>&"]/g,"")}
function conv(){if(!D.usd)return;var m=parseFloat($("monto").value)||0,k=$("mon").value;$("res").textContent="$"+Math.round(m*(D[k]||0)).toLocaleString("es-CL")+" CLP"}
function reloj(){try{$("hora").textContent=new Intl.DateTimeFormat(LOC[l],{timeZone:"America/Santiago",hour:"2-digit",minute:"2-digit"}).format(new Date())}catch(e){}}
function pintar(){var t=T[l];document.documentElement.lang=l;try{document.dispatchEvent(new CustomEvent("cofrade-idioma",{detail:l}))}catch(e){}
[].forEach.call(document.querySelectorAll("[data-t]"),function(e){var k=e.getAttribute("data-t");if(typeof t[k]==="string")e.textContent=t[k]});
[].forEach.call(document.querySelectorAll(".idiomas button"),function(b){b.setAttribute("aria-pressed",b.getAttribute("data-l")===l)});
if(D.usd){$("usd").innerHTML=clp(D.usd)+" <small>CLP</small>";$("eur").innerHTML=D.eur?clp(D.eur)+" <small>CLP</small>":"";$("fteDin").textContent=r(t.fteDin,D.rige)}else{$("cDin").querySelector(".conv").className="oculto";$("fteDin").textContent=t.sinDato}
if(D.tmax!=null){$("temp").innerHTML=t.max+" "+D.tmax+"° <small>· "+t.min+" "+D.tmin+"°</small>";$("fteClima").textContent=r(t.fteClima,D.fclima)}else{$("temp").innerHTML="";$("fteClima").textContent=t.sinDato}
var hay=0;function fi(id,v,sub){var e=$(id);if(v==null||v===""){e.className="ficha oculto";return}hay++;e.className="ficha";e.querySelector("b").textContent=v;e.querySelector("span").textContent=sub||""}
fi("fUf",D.uf?clp(D.uf):null,t.hUfS);fi("fUv",D.uv?D.uv.v:null,D.uv?t.uvN[D.uv.n]:"");fi("fPlea",D.plea?D.plea.map(function(x){return x[0]}).join(" · "):null,D.plea?t.hPleaS.replace("{m}",D.plea.map(function(x){return x[1].replace(".",l==="en"?".":",")+" m"}).join(" · ")):"");
if(D.fer){var hoyF=new Intl.DateTimeFormat("en-CA",{timeZone:"America/Santiago"}).format(new Date()),dd=Math.round((Date.parse(D.fer.f)-Date.parse(hoyF))/864e5);
 if(dd>=0){var nom=(t.fer[D.fer.n]||D.fer.n),fd=new Date(D.fer.f+"T12:00:00Z").toLocaleDateString(LOC[l],{day:"numeric",month:"short",timeZone:"UTC"});fi("fFer",nom,fd+" · "+(dd===0?t.hHoy:dd===1?t.hMan:t.hEn.replace("{n}",dd)))}else fi("fFer",null)}else fi("fFer",null);
$("sHoy").className=hay?"hoy":"hoy oculto";$("fteHoy").textContent=hay?r(t.fteHoy,D.fth||D.fuf):"";
if(D.aqi!=null){var c=D.aqi<=50?0:D.aqi<=100?1:D.aqi<=150?2:3;$("aire").className="aire a"+c;$("aire").textContent=t.aq[c]+" (AQI "+D.aqi+")"}else $("aire").className="oculto";
if(D.lleg){$("tLleg").innerHTML=D.lleg.map(function(x){return "<tr><td class='h'>"+esc(x.h)+(x.e&&x.e!==x.h?"<span class='e'>"+t.est+" "+esc(x.e)+"</span>":"")+"</td><td>"+esc(x.v)+"</td><td>"+esc(x.c)+(x.i?" ("+esc(x.i)+")":"")+"</td></tr>"}).join("");$("fteVuelos").textContent=r(t.fteVuelos,D.fvuelos)}else $("sLleg").className="oculto";
if(D.lug){$("reco").innerHTML=D.lug.map(function(n){return "<li>"+esc(n)+"</li>"}).join("");$("fteReco").textContent=r(t.fteReco,D.freco)}else $("sReco").className="oculto";
$("lnkEd").href="/edicion"+(l==="es"?"":"?l="+l);$("lnkTur").href="/edicion"+(l==="es"?"":"?l="+l)+"#turismo-sec";$("lnkTur").textContent=r(t.turismo);
conv();reloj()}
[].forEach.call(document.querySelectorAll(".idiomas button"),function(b){b.addEventListener("click",function(){l=b.getAttribute("data-l");try{localStorage.setItem("cofrade-idioma",l)}catch(e){}pintar()})});
$("monto").addEventListener("input",conv);$("mon").addEventListener("change",conv);
var q=(location.search.match(/[?&]l=(es|en|pt|fr|de)/)||[])[1],g=null;try{g=localStorage.getItem("cofrade-idioma")}catch(e){}
var nav=(navigator.language||"es").slice(0,2).toLowerCase();l=q||(T[g]?g:"")||(T[nav]?nav:"es");
pintar();setInterval(reloj,15000);
if("serviceWorker" in navigator)window.addEventListener("load",function(){navigator.serviceWorker.register("/sw.js",{scope:"/",updateViaCache:"none"}).then(function(){$("guard").className="guard si"}).catch(function(){})});
})();</script>${VOLVER_MARCO}${SUBIR_PORTADA}</body></html>`;   // 11-12-2026 (regla 213): flecha para volver y «Subir», como el resto del sitio
}
async function paginaBienvenida(ctx) {
  const D = await datosBienvenida(ctx);
  return html(paginaBienvenidaHtml(D), 200, { "Cache-Control": "public, max-age=300" });
}
