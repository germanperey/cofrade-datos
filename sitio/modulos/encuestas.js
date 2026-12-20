// ---------- Regla 448 (20-12-2026): «Encuestas de la semana» en Política, antes de «Congreso: leyes votadas en el Mes» ----------
// Germán, 04:29: tres encuestas semanales; la misma encuesta en todas las ediciones de lunes a domingo, con un solo conteo compartido.
// 05:08: antigüedad mínima de la cuenta de 1 semana. 05:22: «ahí donde están las líneas rojas vamos a agregar las 3 encuestas [...] el título
// [...] con el mismo formato que tienen las otras secciones de la política [...] y también [...] dentro del índice».
// Votar: entrar con Google (Google Identity Services; el sitio solo recibe una prueba firmada por Google y guarda una huella cifrada de la
// cuenta, nunca el correo junto al voto, Ley 21.719) + control anti-robots del Buzón (Turnstile) + un voto por cuenta y encuesta + cuenta con
// 7 días de antigüedad + freno por conexión + fuera las redes de servidores en la nube. Los votos descartados se cuentan y se muestran.
// Mientras no exista el ID de cliente de Google (config google_client_id), las encuestas se ven con sus resultados y el botón avisa.
const ENC_TABLAS = [
  "CREATE TABLE IF NOT EXISTS enc_cuentas (id TEXT PRIMARY KEY, correo TEXT NOT NULL UNIQUE, creado TEXT NOT NULL)",
  "CREATE TABLE IF NOT EXISTS enc_votos (semana TEXT NOT NULL, encuesta TEXT NOT NULL, cuenta TEXT NOT NULL, opcion INTEGER NOT NULL, creado TEXT NOT NULL, PRIMARY KEY (semana, encuesta, cuenta))",
  "CREATE TABLE IF NOT EXISTS enc_descartes (semana TEXT NOT NULL, motivo TEXT NOT NULL, n INTEGER NOT NULL, PRIMARY KEY (semana, motivo))",
];
// ID de cliente de Google (público, no es secreto), creado por Germán el 20-12-2026 07:30. La fila config.google_client_id lo puede reemplazar.
const ENC_GOOGLE_ID = "673038891695-5juse6nv1j7e332iu2dehf6uic1tghrv.apps.googleusercontent.com";
const ENC_DIAS_MIN = 7;
const ENC_LANZAMIENTO = "2026-12-21";   // Germán, 05:08: «una antigüedad mínima de 1 semana»
const ENC_NUBE = /amazon|aws|google cloud|google llc|microsoft|azure|digitalocean|ovh|hetzner|linode|akamai|oracle|alibaba|tencent|vultr|contabo|scaleway|leaseweb|choopa|m247|datacamp|cloudflare/i;
const ENC_DESECHABLE = /@(mailinator|guerrillamail|10minutemail|tempmail|temp-mail|yopmail|sharklasers|trashmail|getnada|maildrop|dispostable|fakeinbox)\./i;
const ENC_OPS4 = { es: ["Bueno", "Regular", "Malo", "No sabe"], en: ["Good", "Fair", "Poor", "Don't know"], pt: ["Bom", "Regular", "Ruim", "Não sabe"],
  fr: ["Bon", "Moyen", "Mauvais", "Ne sait pas"], de: ["Gut", "Mittel", "Schlecht", "Weiß nicht"] };
// Dos juegos que se turnan cada semana (Germán, 04:29: «una semana el Presidente, el gabinete y el Parlamento; otra semana el Poder Judicial,
// Carabineros, PDI»). Preguntas neutras, iguales para todos los sectores.
const ENC_JUEGOS = [
  [
    { id: "presidente", ops: { es: ["Aprueba", "Desaprueba", "No sabe"], en: ["Approve", "Disapprove", "Don't know"], pt: ["Aprova", "Desaprova", "Não sabe"], fr: ["Approuve", "Désapprouve", "Ne sait pas"], de: ["Stimme zu", "Lehne ab", "Weiß nicht"] },
      p: { es: "¿Aprueba o desaprueba la forma en que el Presidente de la República está conduciendo su gobierno?", en: "Do you approve or disapprove of the way the President of the Republic is running the government?",
        pt: "Você aprova ou desaprova a forma como o Presidente da República está conduzindo o governo?", fr: "Approuvez-vous ou désapprouvez-vous la manière dont le président de la République dirige le gouvernement ?",
        de: "Stimmen Sie der Art zu, wie der Präsident der Republik die Regierung führt, oder lehnen Sie sie ab?" } },
    { id: "gabinete", p: { es: "¿Cómo evalúa el trabajo del gabinete de ministros?", en: "How do you rate the work of the cabinet of ministers?", pt: "Como você avalia o trabalho do gabinete de ministros?",
      fr: "Comment évaluez-vous le travail du gouvernement (les ministres) ?", de: "Wie bewerten Sie die Arbeit des Kabinetts?" } },
    { id: "congreso", p: { es: "¿Cómo evalúa el trabajo del Congreso (diputados y senadores)?", en: "How do you rate the work of Congress (deputies and senators)?", pt: "Como você avalia o trabalho do Congresso (deputados e senadores)?",
      fr: "Comment évaluez-vous le travail du Congrès (députés et sénateurs) ?", de: "Wie bewerten Sie die Arbeit des Kongresses (Abgeordnete und Senatoren)?" } },
  ],
  [
    { id: "judicial", p: { es: "¿Cómo evalúa el trabajo del Poder Judicial?", en: "How do you rate the work of the Judiciary?", pt: "Como você avalia o trabalho do Poder Judiciário?",
      fr: "Comment évaluez-vous le travail du pouvoir judiciaire ?", de: "Wie bewerten Sie die Arbeit der Justiz?" } },
    { id: "carabineros", p: { es: "¿Cómo evalúa el trabajo de Carabineros?", en: "How do you rate the work of Carabineros (national police)?", pt: "Como você avalia o trabalho dos Carabineros (polícia nacional)?",
      fr: "Comment évaluez-vous le travail des Carabineros (police nationale) ?", de: "Wie bewerten Sie die Arbeit der Carabineros (Nationalpolizei)?" } },
    { id: "pdi", p: { es: "¿Cómo evalúa el trabajo de la Policía de Investigaciones (PDI)?", en: "How do you rate the work of the Investigations Police (PDI)?", pt: "Como você avalia o trabalho da Polícia de Investigações (PDI)?",
      fr: "Comment évaluez-vous le travail de la police d'investigation (PDI) ?", de: "Wie bewerten Sie die Arbeit der Kriminalpolizei (PDI)?" } },
  ],
];

// Regla 448 (Germán, 05:30): «en la sección de turismo, al finalizar esa sección [...] 3 encuestas de turismo [...] van a ir modificándose
// semana a semana [...] qué es lo que las personas más desean visitar, consumir, comprar, vacacionar». Cuatro juegos que se turnan.
const T5 = (es, en, pt, fr, de) => ({ es, en, pt, fr, de });
const ENC_TURISMO = [
  [
    { id: "tur-destino", p: T5("¿Qué destino de Chile te gustaría visitar este verano?", "Which destination in Chile would you like to visit this summer?", "Qual destino do Chile você gostaria de visitar neste verão?", "Quelle destination du Chili aimeriez-vous visiter cet été ?", "Welches Reiseziel in Chile möchten Sie diesen Sommer besuchen?"),
      ops: { es: ["Torres del Paine", "San Pedro de Atacama", "Rapa Nui (Isla de Pascua)", "Chiloé", "Valle del Elqui", "Pucón y Villarrica"], en: ["Torres del Paine", "San Pedro de Atacama", "Rapa Nui (Easter Island)", "Chiloé", "Elqui Valley", "Pucón and Villarrica"] } },
    { id: "tur-tipo", p: T5("¿Qué tipo de vacaciones prefieres?", "What kind of holiday do you prefer?", "Que tipo de férias você prefere?", "Quel type de vacances préférez-vous ?", "Welche Art von Urlaub bevorzugen Sie?"),
      ops: T5(["Playa", "Montaña y naturaleza", "Ciudad y cultura", "Gastronomía y vinos", "Aventura"], ["Beach", "Mountains and nature", "City and culture", "Food and wine", "Adventure"], ["Praia", "Montanha e natureza", "Cidade e cultura", "Gastronomia e vinhos", "Aventura"], ["Plage", "Montagne et nature", "Ville et culture", "Gastronomie et vins", "Aventure"], ["Strand", "Berge und Natur", "Stadt und Kultur", "Essen und Wein", "Abenteuer"]) },
    { id: "tur-gasto", p: T5("¿Cuánto piensas gastar por persona en tus vacaciones?", "How much do you plan to spend per person on your holiday?", "Quanto você pretende gastar por pessoa nas férias?", "Combien pensez-vous dépenser par personne pour vos vacances ?", "Wie viel möchten Sie pro Person im Urlaub ausgeben?"),
      ops: T5(["Menos de $300 mil", "$300 a $600 mil", "$600 mil a $1 millón", "Más de $1 millón", "No saldré de vacaciones"], ["Under CLP 300k", "CLP 300k to 600k", "CLP 600k to 1M", "Over CLP 1M", "No holiday this year"], ["Menos de CLP 300 mil", "CLP 300 a 600 mil", "CLP 600 mil a 1 milhão", "Mais de CLP 1 milhão", "Não sairei de férias"], ["Moins de 300 000 CLP", "300 000 à 600 000 CLP", "600 000 à 1 million CLP", "Plus de 1 million CLP", "Pas de vacances"], ["Unter 300.000 CLP", "300.000 bis 600.000 CLP", "600.000 bis 1 Mio. CLP", "Über 1 Mio. CLP", "Kein Urlaub"]) },
  ],
  [
    { id: "tur-playa", p: T5("¿Cuál es la mejor playa de Chile?", "What is the best beach in Chile?", "Qual é a melhor praia do Chile?", "Quelle est la meilleure plage du Chili ?", "Welcher ist der schönste Strand Chiles?"),
      ops: { es: ["La Serena y Coquimbo", "Viña del Mar", "Pichilemu", "Bahía Inglesa", "Zapallar y Maitencillo", "Arica"] } },
    { id: "tur-viaje", p: T5("¿Cómo prefieres viajar dentro de Chile?", "How do you prefer to travel within Chile?", "Como você prefere viajar pelo Chile?", "Comment préférez-vous voyager au Chili ?", "Wie reisen Sie am liebsten innerhalb Chiles?"),
      ops: T5(["Auto propio", "Avión", "Bus", "Tren", "Crucero"], ["Own car", "Plane", "Bus", "Train", "Cruise"], ["Carro próprio", "Avião", "Ônibus", "Trem", "Cruzeiro"], ["Voiture", "Avion", "Car", "Train", "Croisière"], ["Eigenes Auto", "Flugzeug", "Bus", "Zug", "Kreuzfahrt"]) },
    { id: "tur-aloja", p: T5("¿Dónde prefieres alojar?", "Where do you prefer to stay?", "Onde você prefere se hospedar?", "Où préférez-vous loger ?", "Wo übernachten Sie am liebsten?"),
      ops: T5(["Hotel", "Arriendo por aplicación", "Cabaña", "Camping", "Casa de familia o amigos"], ["Hotel", "Rental app", "Cabin", "Camping", "Family or friends"], ["Hotel", "Aluguel por aplicativo", "Chalé", "Camping", "Casa de família ou amigos"], ["Hôtel", "Location via appli", "Chalet", "Camping", "Chez la famille ou des amis"], ["Hotel", "Ferienwohnung per App", "Hütte", "Camping", "Bei Familie oder Freunden"]) },
  ],
  [
    { id: "tur-vino", p: T5("¿Qué ruta del vino recomiendas?", "Which wine route do you recommend?", "Qual rota do vinho você recomenda?", "Quelle route des vins recommandez-vous ?", "Welche Weinroute empfehlen Sie?"),
      ops: { es: ["Colchagua", "Casablanca", "Maipo", "Limarí", "Itata", "Maule"] } },
    { id: "tur-plato", p: T5("¿Qué plato chileno no puede faltar en un viaje?", "Which Chilean dish is a must on a trip?", "Qual prato chileno não pode faltar numa viagem?", "Quel plat chilien est incontournable en voyage ?", "Welches chilenische Gericht darf auf einer Reise nicht fehlen?"),
      ops: { es: ["Curanto", "Pastel de choclo", "Empanada de pino", "Caldillo de congrio", "Chorrillana", "Completo"] } },
    { id: "tur-cuando", p: T5("¿Cuándo prefieres viajar?", "When do you prefer to travel?", "Quando você prefere viajar?", "Quand préférez-vous voyager ?", "Wann reisen Sie am liebsten?"),
      ops: T5(["Enero", "Febrero", "Fiestas Patrias", "Fines de semana largos", "Invierno"], ["January", "February", "National holidays (September)", "Long weekends", "Winter"], ["Janeiro", "Fevereiro", "Festas Pátrias (setembro)", "Feriados prolongados", "Inverno"], ["Janvier", "Février", "Fête nationale (septembre)", "Week-ends prolongés", "Hiver"], ["Januar", "Februar", "Nationalfeiertage (September)", "Lange Wochenenden", "Winter"]) },
  ],
  [
    { id: "tur-parque", p: T5("¿Qué parque nacional es tu favorito?", "Which national park is your favourite?", "Qual parque nacional é o seu favorito?", "Quel parc national préférez-vous ?", "Welcher Nationalpark ist Ihr Favorit?"),
      ops: { es: ["Torres del Paine", "Conguillío", "Lauca", "Vicente Pérez Rosales", "Pan de Azúcar", "Queulat"] } },
    { id: "tur-norte-sur", p: T5("Para tus próximas vacaciones, ¿norte, centro o sur?", "For your next holiday: north, centre or south?", "Nas próximas férias: norte, centro ou sul?", "Pour vos prochaines vacances : nord, centre ou sud ?", "Nächster Urlaub: Norden, Zentrum oder Süden?"),
      ops: T5(["Norte", "Centro", "Sur", "Patagonia", "Islas (Rapa Nui, Juan Fernández, Chiloé)"], ["North", "Centre", "South", "Patagonia", "Islands (Rapa Nui, Juan Fernández, Chiloé)"], ["Norte", "Centro", "Sul", "Patagônia", "Ilhas (Rapa Nui, Juan Fernández, Chiloé)"], ["Nord", "Centre", "Sud", "Patagonie", "Îles (Rapa Nui, Juan Fernández, Chiloé)"], ["Norden", "Zentrum", "Süden", "Patagonien", "Inseln (Rapa Nui, Juan Fernández, Chiloé)"]) },
    { id: "tur-freno", p: T5("¿Qué es lo que más te impide viajar más seguido?", "What stops you most from travelling more often?", "O que mais impede você de viajar com mais frequência?", "Qu'est-ce qui vous empêche le plus de voyager plus souvent ?", "Was hindert Sie am meisten daran, öfter zu reisen?"),
      ops: T5(["El precio", "El tiempo", "La distancia", "El clima", "La seguridad"], ["Price", "Time", "Distance", "Weather", "Safety"], ["O preço", "O tempo", "A distância", "O clima", "A segurança"], ["Le prix", "Le temps", "La distance", "La météo", "La sécurité"], ["Der Preis", "Die Zeit", "Die Entfernung", "Das Wetter", "Die Sicherheit"]) },
  ],
];
const ENC_GRUPOS = {
  politica: { juegos: ENC_JUEGOS, desde: "2026-12-21", id: "encw" },
  turismo: { juegos: ENC_TURISMO, desde: "2026-12-21", id: "enctur" },
};

// Semana de Chile: lunes a domingo. La «semana» de una fecha es el lunes de esa semana (AAAA-MM-DD).
function encSemana(fecha) {
  // Germán, 05:58: «excepcionalmente [...] que la encuesta quede habilitada a partir de mañana domingo [...] se cierra el próximo domingo a
  // las 23:59». Solo el lanzamiento: el domingo 20-12-2026 ya pertenece a la semana del lunes 21 (cierra el domingo 27).
  if (fecha === "2026-12-20") return "2026-12-21";
  const d = new Date(fecha + "T12:00:00Z"), dow = (d.getUTCDay() + 6) % 7;
  return new Date(d.getTime() - dow * 86400000).toISOString().slice(0, 10);
}
function encJuego(semana, grupo = "politica") {
  const g = ENC_GRUPOS[grupo] || ENC_GRUPOS.politica;
  const n = Math.round((Date.parse(semana + "T12:00:00Z") - Date.parse(g.desde + "T12:00:00Z")) / (7 * 86400000));
  return g.juegos[((n % g.juegos.length) + g.juegos.length) % g.juegos.length];
}
const encOps = (e) => e.ops || ENC_OPS4;
const encCierre = (semana) => new Date(Date.parse(semana + "T12:00:00Z") + 6 * 86400000).toISOString().slice(0, 10);

async function encTablas(env) { for (const q of ENC_TABLAS) await env.DB.prepare(q).run(); }
async function encConfig(env, clave) {
  try { const r = await env.DB.prepare("SELECT valor FROM config WHERE clave = ?").bind(clave).first(); return r ? String(r.valor) : ""; } catch { return ""; }
}
const encB64u = (b) => btoa(String.fromCharCode(...new Uint8Array(b))).replace(/\+/g, "-").replace(/\//g, "_").replace(/=+$/, "");
const encDeB64u = (s) => Uint8Array.from(atob(s.replace(/-/g, "+").replace(/_/g, "/") + "===".slice((s.length + 3) % 4)), (c) => c.charCodeAt(0));
async function encSha(t) { return encB64u(await crypto.subtle.digest("SHA-256", new TextEncoder().encode(t))); }
async function encClave(env) {
  let k = await encConfig(env, "encuestas_clave");
  if (!k) {
    k = encB64u(crypto.getRandomValues(new Uint8Array(32)));
    await env.DB.prepare("INSERT OR IGNORE INTO config (clave, valor) VALUES ('encuestas_clave', ?)").bind(k).run();
    k = await encConfig(env, "encuestas_clave");
  }
  return crypto.subtle.importKey("raw", new TextEncoder().encode(k), { name: "HMAC", hash: "SHA-256" }, false, ["sign", "verify"]);
}
async function encFirmar(env, datos) {
  const p = encB64u(new TextEncoder().encode(JSON.stringify(datos)));
  return p + "." + encB64u(await crypto.subtle.sign("HMAC", await encClave(env), new TextEncoder().encode(p)));
}
async function encLeerFirma(env, tk) {
  const [p, f] = String(tk || "").split(".");
  if (!p || !f || tk.length > 600) return null;
  try {
    if (!(await crypto.subtle.verify("HMAC", await encClave(env), encDeB64u(f), new TextEncoder().encode(p)))) return null;
    const d = JSON.parse(new TextDecoder().decode(encDeB64u(p)));
    return d && d.c && Date.now() - d.t < 180 * 86400000 ? d : null;
  } catch { return null; }
}
// Prueba de Google: token firmado (RS256) por Google para el ID de cliente del sitio, con correo verificado.
async function encGoogle(idt, aud) {
  const [h, p, s] = String(idt || "").split(".");
  if (!h || !p || !s || idt.length > 4096) return null;
  try {
    const H = JSON.parse(new TextDecoder().decode(encDeB64u(h))), P = JSON.parse(new TextDecoder().decode(encDeB64u(p)));
    if (H.alg !== "RS256" || !["accounts.google.com", "https://accounts.google.com"].includes(P.iss) || P.aud !== aud || P.exp * 1000 < Date.now() || P.email_verified !== true) return null;
    const jw = await (await fetch("https://www.googleapis.com/oauth2/v3/certs", { cf: { cacheTtl: 3600, cacheEverything: true } })).json();
    const k = (jw.keys || []).find((x) => x.kid === H.kid);
    if (!k) return null;
    const key = await crypto.subtle.importKey("jwk", k, { name: "RSASSA-PKCS1-v1_5", hash: "SHA-256" }, false, ["verify"]);
    return (await crypto.subtle.verify("RSASSA-PKCS1-v1_5", key, encDeB64u(s), new TextEncoder().encode(h + "." + p))) ? P : null;
  } catch { return null; }
}
function encCorreo(c) {   // juan.perez+algo@gmail.com y juanperez@gmail.com son la misma persona
  let [u, d] = String(c || "").toLowerCase().trim().split("@");
  if (!u || !d) return "";
  u = u.split("+")[0];
  if (d === "gmail.com" || d === "googlemail.com") { u = u.replace(/\./g, ""); d = "gmail.com"; }
  return u + "@" + d;
}
async function encDescartar(env, semana, motivo) {
  try { await env.DB.prepare("INSERT INTO enc_descartes (semana, motivo, n) VALUES (?, ?, 1) ON CONFLICT(semana, motivo) DO UPDATE SET n = n + 1").bind(semana, motivo).run(); } catch { /* sin tabla aún */ }
}
async function encResultados(env, semana, grupo) {
  const juego = encJuego(semana, grupo);
  const votos = Object.fromEntries(juego.map((e) => [e.id, new Array(encOps(e).es.length).fill(0)]));
  let descartes = {};
  try {
    const r = await env.DB.prepare("SELECT encuesta, opcion, COUNT(*) AS n FROM enc_votos WHERE semana = ? GROUP BY encuesta, opcion").bind(semana).all();
    for (const x of r.results || []) if (votos[x.encuesta] && votos[x.encuesta][x.opcion] !== undefined) votos[x.encuesta][x.opcion] = x.n;
    const d = await env.DB.prepare("SELECT motivo, n FROM enc_descartes WHERE semana = ?").bind(semana).all();
    descartes = Object.fromEntries((d.results || []).map((x) => [x.motivo, x.n]));
  } catch { /* tablas aún no creadas: todo en cero */ }
  return { semana, grupo, cierra: encCierre(semana), encuestas: juego.map((e) => ({ id: e.id, p: e.p, ops: encOps(e), votos: votos[e.id] })), descartes };
}
const encJson = (d, st = 200, cache = "no-store") => new Response(JSON.stringify(d), { status: st, headers: { "Content-Type": "application/json; charset=utf-8", "Cache-Control": cache, "X-Robots-Tag": "noindex" } });

async function apiEncuestas(req, env, p, ctx) {
  if (!env.DB) return encJson({ error: "sin base" }, 503);
  const hoy = fechaChile();
  if (p === "/api/encuestas" && req.method === "GET") {
    const u = new URL(req.url), f = /^\d{4}-\d{2}-\d{2}$/.test(u.searchParams.get("f") || "") ? u.searchParams.get("f") : hoy;
    const grupo = ENC_GRUPOS[u.searchParams.get("g")] ? u.searchParams.get("g") : "politica";
    const semana = encSemana(f), clave = new Request(`https://cache.cofrad.es/encuestas/${grupo}/${semana}`);
    const c = await caches.default.match(clave);
    if (c) return c;
    const d = await encResultados(env, semana, grupo);
    d.abierta = semana === encSemana(hoy);
    d.google = ((await encConfig(env, "google_client_id")) || ENC_GOOGLE_ID);
    d.dias = ENC_DIAS_MIN;
    const r = encJson(d, 200, "public, max-age=20");
    ctx.waitUntil(caches.default.put(clave, r.clone()));
    return r;
  }
  if (req.method !== "POST") return encJson({ error: "método" }, 405);
  const ip = req.headers.get("CF-Connecting-IP") || "";
  const semana = encSemana(hoy);
  let b = {};
  try { b = await req.json(); } catch { return encJson({ error: "datos" }, 400); }
  if (env.LIMITE && typeof env.LIMITE.limit === "function") {
    try { if (!(await env.LIMITE.limit({ key: "enc:" + ip })).success) { await encDescartar(env, semana, "freno"); return encJson({ error: "freno" }, 429); } } catch { /* sin freno */ }
  }
  await encTablas(env);
  if (p === "/api/encuestas/entrar") {
    const aud = ((await encConfig(env, "google_client_id")) || ENC_GOOGLE_ID);
    if (!aud) return encJson({ error: "sin-google" }, 503);
    const g = await encGoogle(b.credential, aud);
    if (!g) return encJson({ error: "google" }, 401);
    const correo = encCorreo(g.email);
    if (ENC_DESECHABLE.test("@" + correo.split("@")[1] + ".")) { await encDescartar(env, semana, "correo desechable"); return encJson({ error: "correo" }, 403); }
    const id = await encSha("g:" + g.sub), ch = await encSha("c:" + correo);
    // Germán, 05:54 («sí, pueden votar desde el lunes»): un suscriptor que ya confirmó su correo cuenta su antigüedad desde esa confirmación
    let creado = new Date().toISOString();
    try {
      const lr = await env.DB.prepare("SELECT MIN(confirmado) AS c FROM lectores WHERE (lower(email) = ? OR lower(email) = ?) AND confirmado IS NOT NULL").bind(String(g.email || "").toLowerCase(), correo).first();
      if (lr && lr.c && lr.c < creado) creado = lr.c;
    } catch { /* sin tabla de lectores */ }
    await env.DB.prepare("INSERT OR IGNORE INTO enc_cuentas (id, correo, creado) VALUES (?, ?, ?)").bind(id, ch, creado).run();
    await env.DB.prepare("UPDATE enc_cuentas SET creado = ? WHERE id = ? AND creado > ?").bind(creado, id, creado).run();
    const fila = await env.DB.prepare("SELECT id, creado FROM enc_cuentas WHERE id = ? OR correo = ? ORDER BY creado LIMIT 1").bind(id, ch).first();
    return encJson({ token: await encFirmar(env, { c: fila.id, t: Date.now() }), creado: fila.creado, nombre: String(g.given_name || "").slice(0, 40) });
  }
  if (p === "/api/encuestas/votar") {
    const s = await encLeerFirma(env, b.token);
    if (!s) return encJson({ error: "sesion" }, 401);
    if (!(await turnstileOk(b.ts, req, env))) { await encDescartar(env, semana, "control anti-robots"); return encJson({ error: "robot" }, 403); }
    if (ENC_NUBE.test(String((req.cf && req.cf.asOrganization) || ""))) { await encDescartar(env, semana, "red de servidores"); return encJson({ error: "red" }, 403); }
    const grupo = ENC_GRUPOS[b.grupo] ? b.grupo : "politica";
    const e = encJuego(semana, grupo).find((x) => x.id === b.encuesta), op = Number(b.opcion);
    if (!e || !Number.isInteger(op) || op < 0 || op >= encOps(e).es.length) return encJson({ error: "opcion" }, 400);
    const cta = await env.DB.prepare("SELECT creado FROM enc_cuentas WHERE id = ?").bind(s.c).first();
    if (!cta) return encJson({ error: "sesion" }, 401);
    const desde = Date.parse(cta.creado) + ENC_DIAS_MIN * 86400000;
    // Semana de lanzamiento (20 al 27-12-2026): Google no informa la antigüedad de una cuenta de Gmail, así que toda cuenta es «nueva» para
    // Cofrade el primer día. Germán, 07:40: su Gmail antiguo no podía votar. En esa semana votan todas las cuentas (las demás capas siguen);
    // desde el lunes 28 rige la espera de 1 semana para quien se registre por primera vez.
    if (semana !== ENC_LANZAMIENTO && Date.now() < desde) { await encDescartar(env, semana, "cuenta con menos de 1 semana"); return encJson({ error: "nueva", desde: new Date(desde).toISOString() }, 403); }
    const r = await env.DB.prepare("INSERT OR IGNORE INTO enc_votos (semana, encuesta, cuenta, opcion, creado) VALUES (?, ?, ?, ?, ?)").bind(semana, e.id, s.c, op, new Date().toISOString()).run();
    if (!(r.meta && r.meta.changes)) { await encDescartar(env, semana, "voto repetido"); }
    ctx.waitUntil(caches.default.delete(new Request(`https://cache.cofrad.es/encuestas/${grupo}/${semana}`)));
    const d = await encResultados(env, semana, grupo);
    return encJson({ ...d, repetido: !(r.meta && r.meta.changes) });
  }
  return encJson({ error: "ruta" }, 404);
}

// Bloque que va antes de #cgw en cada edición (la semana de la edición; las de semanas pasadas muestran su resultado final)
function encuestasHtml(fecha, grupo = "politica") {
  const semana = encSemana(fecha), g = ENC_GRUPOS[grupo];
  return `<div id="${g.id}" class="encuestas" data-grupo="${grupo}" data-voz="no" data-no-tr translate="no" data-semana="${semana}" data-fecha="${fecha}"><h3 class="enc-tit">${MANO_SVG}<span class="enc-tt">${grupo === "turismo" ? "Encuestas de turismo" : "Encuestas de la semana"}</span></h3>`
    + `<p class="enc-sub"></p><div class="enc-grid"></div><p class="enc-pie"></p></div>`;
}
// Germán, 05:32: una manito con el índice hacia arriba («como quien levanta la mano para opinar») al lado de cada título donde el lector
// participa (encuestas y Carta al Presidente), en el bloque y en el Índice. Dibujo «pointer» de Lucide (licencia ISC).
const MANO_SVG = '<svg class="mano" viewBox="0 0 24 24" width="22" height="22" aria-hidden="true" focusable="false" fill="none" stroke="currentColor" stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round"><path d="M22 14a8 8 0 0 1-8 8"/><path d="M18 11v-1a2 2 0 0 0-2-2a2 2 0 0 0-2 2"/><path d="M14 10V9a2 2 0 0 0-2-2a2 2 0 0 0-2 2v1"/><path d="M10 9.5V4a2 2 0 0 0-2-2a2 2 0 0 0-2 2v10"/><path d="M18 11a2 2 0 1 1 4 0v3a8 8 0 0 1-8 8h-2c-2.8 0-4.5-.86-5.99-2.34l-3.6-3.6a2 2 0 0 1 2.83-2.82L7 15"/></svg>';
const ENC_CSS = `<style>
div.encuestas{padding-top:36px}
.encuestas>h3 .mano,#cnIdx .mano{color:#B8892B;flex:none;width:18px;height:18px;margin-right:6px;vertical-align:-3px}.encuestas>h3 .mano{color:#B8892B;flex:none}.encuestas>h3{display:flex;align-items:center;gap:8px;font-family:var(--serif,Georgia,serif);font-size:clamp(20px,2.6vw,24px);line-height:1.2;color:var(--tinta);margin:6px 0 10px;padding-bottom:5px}
.encuestas .enc-sub,.encuestas .enc-pie{color:var(--gris,#5b6678);font-size:15px;margin:6px 0 14px}
.encuestas .enc-grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,280px),1fr));gap:14px}
.encuestas .enc-c{border:1px solid var(--linea,#e6dfcf);border-radius:16px;padding:16px;display:flex;flex-direction:column;background:var(--papel,transparent)}
.encuestas .enc-c h4{font-family:var(--serif,Georgia,serif);font-size:20px;line-height:1.25;margin:0 0 10px}
.encuestas .enc-op{display:block;width:100%;text-align:left;border:1.5px solid var(--linea,#e6dfcf);background:transparent;color:inherit;border-radius:12px;padding:10px 12px;margin-top:8px;position:relative;overflow:hidden;min-height:46px;font:inherit;cursor:pointer}
.encuestas .enc-op .f{position:absolute;inset:0 auto 0 0;width:0;background:rgba(184,137,43,.22);transition:width .6s}
.encuestas .enc-op .t{position:relative;display:flex;justify-content:space-between;gap:10px;font-weight:600}
.encuestas .enc-op.mio{border-color:#B8892B}.encuestas .enc-op:disabled{cursor:default}
.encuestas .enc-op:focus-visible,.enc-btn:focus-visible{outline:3px solid #D9AE52;outline-offset:2px}
.encuestas .enc-n{margin-top:auto;padding-top:10px;font-size:14px;color:var(--gris,#5b6678)}
.enc-btn{min-height:44px;padding:0 18px;border-radius:22px;border:1.5px solid #B8892B;background:transparent;color:inherit;font:700 15px/1 inherit;cursor:pointer;margin-top:10px}
.enc-btn.lleno{background:#B8892B;color:#0B1F3A}
.enc-m{position:fixed;inset:0;z-index:1200;background:rgba(5,14,30,.6);display:flex;align-items:center;justify-content:center;padding:16px}
.enc-m[hidden]{display:none}
.enc-mod{background:var(--fondo,#FBF8F1);color:var(--tinta,#0B1F3A);border-radius:20px;max-width:430px;width:100%;padding:20px}
.enc-mod h4{font-family:var(--serif,Georgia,serif);font-size:24px;margin:0 0 8px}
.enc-mod p{margin:6px 0}
.enc-mod .enc-g,.enc-mod .enc-ts{margin:14px 0 4px;min-height:44px}
@media (prefers-reduced-motion:reduce){.encuestas .enc-op .f{transition:none}}
</style>`;

const ENC_JS = `<script>(function(){"use strict";var D=document,BL=[].slice.call(D.querySelectorAll('div.encuestas[data-grupo]'));if(!BL.length)return;
var T={es:{sub:'Tres preguntas abiertas hasta el {f} a las 23:59. Todas las ediciones de la semana muestran el mismo conteo.',cerrada:'Encuesta cerrada: resultado final de la semana.',
votos:' votos de lectores verificados',pie:'Sondeo entre lectores verificados de Cofrade News; no es una muestra representativa de Chile. Votos válidos: {v} · descartados: {d}.',entrar:'Entrar con Google para votar',
tit:'Para votar',exp:'Entra con tu cuenta de Google. Un voto por persona en cada encuesta; tu correo nunca se publica ni se guarda junto a tu voto.',pronto:'La votación con Google se activa en los próximos días. Mientras tanto, puedes ver los resultados.',
ts:'Confirma que no eres un robot y toca tu alternativa de nuevo.',nueva:'Tu cuenta podrá votar desde el {f}: las cuentas nuevas esperan 1 semana, para que nadie fabrique tendencias.',rep:'Ya votaste en esta encuesta. Gracias.',
ok:'¡Gracias! Tu voto quedó registrado.',err:'No pudimos registrar tu voto. Intenta de nuevo en unos minutos.',cerrar:'Cerrar',comp:'Compartir mi voto',tu:' · tu voto',yo:'Voté en la Encuesta Cofrade de la semana: «{p}» Yo: {o}. Vota tú también: {u}'},
en:{sub:'Three questions open until {f} at 23:59. Every edition of the week shows the same count.',cerrada:'Poll closed: final result of the week.',votos:' votes from verified readers',
pie:'Survey of verified Cofrade News readers; not a representative sample of Chile. Valid votes: {v} · discarded: {d}.',entrar:'Sign in with Google to vote',tit:'To vote',exp:'Sign in with your Google account. One vote per person in each poll; your email is never published or stored with your vote.',
pronto:'Voting with Google opens in the next few days. Meanwhile, you can see the results.',ts:'Confirm you are not a robot and tap your option again.',nueva:'Your account can vote from {f}: new accounts wait 1 week so nobody can fake trends.',
rep:'You already voted in this poll. Thank you.',ok:'Thank you! Your vote was recorded.',err:'We could not record your vote. Please try again in a few minutes.',cerrar:'Close',comp:'Share my vote',tu:' · your vote',yo:'I voted in the Cofrade weekly poll: "{p}" Me: {o}. Vote too: {u}'},
pt:{sub:'Três perguntas abertas até {f} às 23:59. Todas as edições da semana mostram a mesma contagem.',cerrada:'Enquete encerrada: resultado final da semana.',votos:' votos de leitores verificados',
pie:'Sondagem entre leitores verificados do Cofrade News; não é uma amostra representativa do Chile. Votos válidos: {v} · descartados: {d}.',entrar:'Entrar com o Google para votar',tit:'Para votar',exp:'Entre com sua conta Google. Um voto por pessoa em cada enquete; seu e-mail nunca é publicado nem guardado com seu voto.',
pronto:'A votação com o Google abre nos próximos dias. Enquanto isso, veja os resultados.',ts:'Confirme que não é um robô e toque de novo na sua opção.',nueva:'Sua conta poderá votar a partir de {f}: contas novas esperam 1 semana para que ninguém fabrique tendências.',
rep:'Você já votou nesta enquete. Obrigado.',ok:'Obrigado! Seu voto foi registrado.',err:'Não conseguimos registrar seu voto. Tente de novo em alguns minutos.',cerrar:'Fechar',comp:'Compartilhar meu voto',tu:' · seu voto',yo:'Votei na enquete semanal do Cofrade: «{p}» Eu: {o}. Vote também: {u}'},
fr:{sub:'Trois questions ouvertes jusqu\\'au {f} à 23 h 59. Toutes les éditions de la semaine affichent le même décompte.',cerrada:'Sondage clos : résultat final de la semaine.',votos:' votes de lecteurs vérifiés',
pie:'Sondage auprès de lecteurs vérifiés de Cofrade News ; pas un échantillon représentatif du Chili. Votes valides : {v} · écartés : {d}.',entrar:'Se connecter avec Google pour voter',tit:'Pour voter',exp:'Connectez-vous avec votre compte Google. Un vote par personne et par sondage ; votre e-mail n\\'est jamais publié ni enregistré avec votre vote.',
pronto:'Le vote avec Google ouvre dans les prochains jours. En attendant, consultez les résultats.',ts:'Confirmez que vous n\\'êtes pas un robot et touchez à nouveau votre option.',nueva:'Votre compte pourra voter à partir du {f} : les nouveaux comptes attendent 1 semaine pour que personne ne fabrique de tendances.',
rep:'Vous avez déjà voté à ce sondage. Merci.',ok:'Merci ! Votre vote a été enregistré.',err:'Nous n\\'avons pas pu enregistrer votre vote. Réessayez dans quelques minutes.',cerrar:'Fermer',comp:'Partager mon vote',tu:' · votre vote',yo:'J\\'ai voté au sondage hebdomadaire Cofrade : « {p} » Moi : {o}. Votez aussi : {u}'},
de:{sub:'Drei Fragen, offen bis {f} um 23:59. Alle Ausgaben der Woche zeigen dieselbe Zählung.',cerrada:'Umfrage geschlossen: Endergebnis der Woche.',votos:' Stimmen verifizierter Leser',
pie:'Umfrage unter verifizierten Lesern von Cofrade News; keine repräsentative Stichprobe Chiles. Gültige Stimmen: {v} · verworfen: {d}.',entrar:'Mit Google anmelden und abstimmen',tit:'Zum Abstimmen',exp:'Melden Sie sich mit Ihrem Google-Konto an. Eine Stimme pro Person und Umfrage; Ihre E-Mail wird nie veröffentlicht oder mit Ihrer Stimme gespeichert.',
pronto:'Die Abstimmung mit Google startet in den nächsten Tagen. Bis dahin sehen Sie die Ergebnisse.',ts:'Bestätigen Sie, dass Sie kein Roboter sind, und tippen Sie erneut auf Ihre Option.',nueva:'Ihr Konto kann ab {f} abstimmen: neue Konten warten 1 Woche, damit niemand Trends fälscht.',
rep:'Sie haben in dieser Umfrage bereits abgestimmt. Danke.',ok:'Danke! Ihre Stimme wurde gezählt.',err:'Ihre Stimme konnte nicht gespeichert werden. Bitte versuchen Sie es in einigen Minuten erneut.',cerrar:'Schließen',comp:'Meine Stimme teilen',tu:' · Ihre Stimme',yo:'Ich habe an der Cofrade-Wochenumfrage teilgenommen: „{p}“ Ich: {o}. Stimmen Sie auch ab: {u}'}};
var TIT={politica:{es:'Encuestas de la semana',en:'Polls of the week',pt:'Enquetes da semana',fr:'Sondages de la semaine',de:'Umfragen der Woche'},
turismo:{es:'Encuestas de turismo',en:'Tourism polls',pt:'Enquetes de turismo',fr:'Sondages tourisme',de:'Tourismus-Umfragen'}};
var tk='',pend=null,tsTok='',gIni=false,G0='';try{tk=localStorage.getItem('cn-enc-tk')||''}catch(e){}
function l(){var x=String((D.documentElement.lang||'es')).slice(0,2);return T[x]?x:'es'}
function t(k){return (T[l()]||T.es)[k]}
function esc(s){return String(s==null?'':s).replace(/[&<>"']/g,function(c){return{'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]})}
function pct(v,i){var s=v.reduce(function(a,b){return a+b},0);return s?Math.round(1000*v[i]/s)/10:0}
function fmt(n){var L=l();try{return n.toLocaleString(L==='en'?'en-US':L+'-CL')}catch(e){return String(n)}}
var M=D.createElement('div');M.className='enc-m';M.hidden=true;M.setAttribute('data-voz','no');M.setAttribute('data-no-tr','');M.innerHTML='<div class="enc-mod" role="dialog" aria-modal="true"><h4></h4><p class="enc-x"></p><div class="enc-g"></div><div class="enc-ts"></div><p class="enc-st" role="status"></p><button type="button" class="enc-btn">x</button></div>';D.body.appendChild(M);
function modal(msg){M.querySelector('h4').textContent=t('tit');M.querySelector('.enc-x').textContent=msg||t('exp');M.querySelector('.enc-st').textContent='';M.querySelector('.enc-btn').textContent=t('cerrar');M.hidden=false}
M.querySelector('.enc-btn').addEventListener('click',function(){M.hidden=true});M.addEventListener('click',function(e){if(e.target===M)M.hidden=true});D.addEventListener('keydown',function(e){if(e.key==='Escape')M.hidden=true});
function script(src,cb){if(D.querySelector('script[src="'+src+'"]')){cb();return}var s=D.createElement('script');s.src=src;s.async=true;s.onload=cb;D.head.appendChild(s)}
function guardarTk(){try{localStorage.setItem('cn-enc-tk',tk)}catch(e){}}
function entrar(){if(!G0){modal(t('pronto'));return}modal();script('https://accounts.google.com/gsi/client',function(){var n=0,i=setInterval(function(){if(window.google&&window.google.accounts&&window.google.accounts.id){clearInterval(i);var G=window.google.accounts.id;
if(!gIni){gIni=true;G.initialize({client_id:G0,callback:function(r){fetch('/api/encuestas/entrar',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({credential:r.credential})}).then(function(x){return x.json()}).then(function(j){if(j.token){tk=j.token;guardarTk();if(pend)pend.b.votar(pend.e,pend.o);else M.hidden=true}else M.querySelector('.enc-st').textContent=t('err')}).catch(function(){M.querySelector('.enc-st').textContent=t('err')})}})}
var g=M.querySelector('.enc-g');g.innerHTML='';G.renderButton(g,{theme:'outline',size:'large',shape:'pill',text:'continue_with',locale:l()})}else if(++n>60)clearInterval(i)},150)})}
function robot(cb){script('https://challenges.cloudflare.com/turnstile/v0/api.js?render=explicit',function(){var n=0,i=setInterval(function(){if(window.turnstile){clearInterval(i);modal(t('ts'));M.querySelector('.enc-g').innerHTML='';var c=M.querySelector('.enc-ts');c.innerHTML='';
window.turnstile.render(c,{sitekey:'__TS_SITEKEY__',language:l(),appearance:'interaction-only',callback:function(x){tsTok=x;cb()}})}else if(++n>60)clearInterval(i)},150)})}
function Bloque(B){var grupo=B.dataset.grupo,S=null,mios={},yo=this;try{mios=JSON.parse(localStorage.getItem('cn-enc-'+grupo+'-'+B.dataset.semana)||'{}')}catch(e){}
function guardar(){try{localStorage.setItem('cn-enc-'+grupo+'-'+B.dataset.semana,JSON.stringify(mios))}catch(e){}}
this.pintar=function(){var L=l();var h=B.querySelector('h3 .enc-tt');if(h)h.textContent=TIT[grupo][L];if(!S)return;
var fc='';try{fc=new Date(S.cierra+'T12:00:00Z').toLocaleDateString(L==='en'?'en-US':L+'-CL',{weekday:'long',day:'numeric',month:'long',timeZone:'UTC'})}catch(e){fc=S.cierra}B.querySelector('.enc-sub').textContent=S.abierta?t('sub').replace('{f}',fc):t('cerrada');
var tot=0;B.querySelector('.enc-grid').innerHTML=S.encuestas.map(function(e){var v=e.votos,s=v.reduce(function(a,b){return a+b},0),m=mios[e.id],ops=e.ops[L]||e.ops.es;tot+=s;
return '<article class="enc-c"><h4>'+esc(e.p[L]||e.p.es)+'</h4>'+ops.map(function(o,i){return '<button type="button" class="enc-op'+(m===i?' mio':'')+'" data-e="'+esc(e.id)+'" data-o="'+i+'"'+(m!==undefined||!S.abierta?' disabled':'')+'><span class="f" style="width:'+pct(v,i)+'%"></span><span class="t"><span>'+esc(o)+(m===i?esc(t('tu')):'')+'</span><b>'+pct(v,i)+' %</b></span></button>'}).join('')
+'<div class="enc-n">'+fmt(s)+esc(t('votos'))+'</div>'+(m!==undefined?'<button type="button" class="enc-btn" data-c="'+esc(e.id)+'">'+esc(t('comp'))+'</button>':'')+'</article>'}).join('');
var d=0;for(var k in (S.descartes||{}))d+=S.descartes[k];B.querySelector('.enc-pie').textContent=t('pie').replace('{v}',fmt(tot)).replace('{d}',fmt(d))};
this.votar=function(e,o){pend={b:yo,e:e,o:o};if(!tk){entrar();return}if(!tsTok){robot(function(){yo.votar(e,o)});return}var ts=tsTok;tsTok='';
fetch('/api/encuestas/votar',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({token:tk,ts:ts,grupo:grupo,encuesta:e,opcion:o})}).then(function(r){return r.json().then(function(j){return[r.status,j]})}).then(function(a){var st=a[0],j=a[1];
if(st===401&&j.error==='sesion'){tk='';guardarTk();entrar();return}pend=null;
if(j.error==='nueva'){var L=l(),f=new Date(j.desde);modal(t('nueva').replace('{f}',f.toLocaleDateString(L==='en'?'en-US':L+'-CL',{day:'numeric',month:'long'})));return}
if(j.encuestas){S.encuestas=j.encuestas;S.descartes=j.descartes;mios[e]=o;guardar();yo.pintar();modal(j.repetido?t('rep'):t('ok'));return}
modal(t('err'))}).catch(function(){modal(t('err'))})};
B.addEventListener('click',function(ev){var b=ev.target.closest('.enc-op');if(b&&!b.disabled){yo.votar(b.dataset.e,+b.dataset.o);return}
var c=ev.target.closest('[data-c]');if(c&&S){var L=l(),e=S.encuestas.filter(function(x){return x.id===c.dataset.c})[0];if(!e)return;var ops=e.ops[L]||e.ops.es,u='https://www.cofrad.es/#'+B.id;
var txt=t('yo').replace('{p}',e.p[L]||e.p.es).replace('{o}',ops[mios[e.id]]).replace('{u}',u);
if(navigator.share){navigator.share({text:txt}).catch(function(){})}else if(navigator.clipboard){navigator.clipboard.writeText(txt).then(function(){modal(txt)},function(){modal(txt)})}else modal(txt)}});
fetch('/api/encuestas?g='+encodeURIComponent(grupo)+'&f='+encodeURIComponent(B.dataset.fecha)).then(function(r){return r.json()}).then(function(j){if(j&&j.encuestas){S=j;if(j.google)G0=j.google;yo.pintar()}}).catch(function(){});
this.indice=function(){var I=D.getElementById('cnIdx');if(!I)return false;if(I.querySelector('a[data-id="'+B.id+'"]'))return true;var ref,desp;
if(grupo==='turismo'){desp=I.querySelector('a[data-id="turismo-sec"]')}else{ref=I.querySelector('a[data-id="cgw"]')||I.querySelector('a[data-id="gobiernos"]');if(!ref)desp=I.querySelector('a[data-id="politica"]')}
ref=ref&&ref.closest('li');desp=desp&&desp.closest('li');if(!ref&&!desp)return false;var li=D.createElement('li'),a=D.createElement('a'),s=D.createElement('span');li.className='cn-sub';li.setAttribute('data-no-tr','');
a.href='#'+B.id;a.setAttribute('data-id',B.id);s.className='enc-ix';s.setAttribute('data-g',grupo);s.textContent=TIT[grupo][l()];a.insertAdjacentHTML('beforeend',MANO);a.appendChild(s);li.appendChild(a);if(ref)ref.parentNode.insertBefore(li,ref);else desp.parentNode.insertBefore(li,desp.nextSibling);return true}}
var MANO='__MANO__';var OB=BL.map(function(B){return new Bloque(B)});
function indices(){var ok=true;OB.forEach(function(o){if(!o.indice())ok=false});return ok}
D.addEventListener('cofrade-idioma',function(){setTimeout(function(){[].forEach.call(D.querySelectorAll('#cnIdx .enc-ix'),function(s){s.textContent=TIT[s.getAttribute('data-g')][l()]});OB.forEach(function(o){o.pintar()})},0)});
if(!indices()){D.addEventListener('DOMContentLoaded',indices);addEventListener('load',indices);setTimeout(indices,4000)}})();</script>`;


// ---------- Regla 449 (20-12-2026): «Carta al Presidente», al final de Política, con su manito en el Índice ----------
// Germán, 05:26: «mientras no haya ninguna carta publicada, saldrá alguna glosa explicativa [...] justo al final de que concluye la sección de
// política»; 05:28: «también va a haber que agregarlo en el índice»; 05:54: eligió el texto A. Fase 1: la sección y su explicación; la
// recepción de cartas (Google, control anti-robots, RUT con dígito verificador, LinkedIn obligatorio, transferencia única de $100) se abre
// cuando estén el ID de cliente de Google y los datos de la cuenta de validación.
const CARTA_TX = {
  es: { t: "Carta al Presidente", a: "¿Qué te gustaría decirle al Presidente? Toca «Escribir mi carta» y envíale, en 200 caracteres, una sugerencia, un reclamo o un comentario sobre lo que más te afecta en tu día a día: tu salud, tu trabajo, el transporte o tu barrio. Cada lunes publicamos las cartas más destacadas, con el nombre de quien las escribe.", b: "Escribir mi carta", p: "La recepción de cartas abre muy pronto. Cada carta pasa 5 verificaciones para asegurar que la escribió una persona real.", n: "Cofrade News no es un canal oficial de la Presidencia de la República." },
  en: { t: "Letter to the President", a: "What would you like to tell the President? Tap «Write my letter» and send, in 200 characters, a suggestion, a complaint or a comment about what affects you most in your daily life: your health, your job, transport or your neighbourhood. Every Monday we publish the most outstanding letters, with the name of who wrote them.", b: "Write my letter", p: "Letters open very soon. Every letter passes 5 checks to make sure a real person wrote it.", n: "Cofrade News is not an official channel of the Presidency of the Republic." },
  pt: { t: "Carta ao Presidente", a: "O que você gostaria de dizer ao Presidente? Toque em «Escrever minha carta» e envie, em 200 caracteres, uma sugestão, uma reclamação ou um comentário sobre o que mais afeta o seu dia a dia: sua saúde, seu trabalho, o transporte ou o seu bairro. Toda segunda-feira publicamos as cartas mais destacadas, com o nome de quem as escreveu.", b: "Escrever minha carta", p: "O envio de cartas abre muito em breve. Cada carta passa por 5 verificações para garantir que foi escrita por uma pessoa real.", n: "O Cofrade News não é um canal oficial da Presidência da República." },
  fr: { t: "Lettre au Président", a: "Que voudriez-vous dire au Président ? Touchez « Écrire ma lettre » et envoyez-lui, en 200 caractères, une suggestion, une réclamation ou un commentaire sur ce qui vous touche le plus au quotidien : votre santé, votre travail, les transports ou votre quartier. Chaque lundi, nous publions les lettres les plus remarquables, avec le nom de leur auteur.", b: "Écrire ma lettre", p: "L'envoi des lettres ouvre très bientôt. Chaque lettre passe 5 vérifications pour garantir qu'une vraie personne l'a écrite.", n: "Cofrade News n'est pas un canal officiel de la Présidence de la République." },
  de: { t: "Brief an den Präsidenten", a: "Was möchten Sie dem Präsidenten sagen? Tippen Sie auf «Meinen Brief schreiben» und senden Sie ihm in 200 Zeichen einen Vorschlag, eine Beschwerde oder einen Kommentar zu dem, was Sie im Alltag am meisten betrifft: Ihre Gesundheit, Ihre Arbeit, der Verkehr oder Ihr Viertel. Jeden Montag veröffentlichen wir die bemerkenswertesten Briefe mit dem Namen der Verfasser.", b: "Meinen Brief schreiben", p: "Der Briefeingang öffnet sehr bald. Jeder Brief durchläuft 5 Prüfungen, damit sicher ist, dass ein echter Mensch ihn geschrieben hat.", n: "Cofrade News ist kein offizieller Kanal der Präsidentschaft der Republik." },
};
function cartaHtml() {
  const t = CARTA_TX.es;
  return `<div id="cartaw" class="carta-pres" data-voz="no" data-no-tr translate="no"><h3 class="enc-tit">${MANO_SVG}<span class="cp-t">${t.t}</span></h3>`
    + `<p class="cp-a">${t.a}</p><button type="button" class="enc-btn lleno cp-b">${t.b}</button><p class="cp-p" role="status" hidden>${t.p}</p><p class="cp-n">${t.n}</p></div>`;
}
const CARTA_CSS = `<style>div.carta-pres{padding-top:36px;padding-bottom:12px}.carta-pres>h3{display:flex;align-items:center;gap:8px;font-family:var(--serif,Georgia,serif);font-size:clamp(20px,2.6vw,24px);line-height:1.2;color:var(--tinta);margin:6px 0 10px;padding-bottom:5px}
.carta-pres>h3 .mano{color:#B8892B;flex:none}.carta-pres .cp-a{font-size:17px;line-height:1.55;margin:8px 0 14px}.carta-pres .cp-p{border:1.5px solid #B8892B;border-radius:12px;padding:10px 12px;margin:12px 0 0}
.carta-pres .cp-n{color:var(--gris,#5b6678);font-size:14px;margin:12px 0 0}</style>`;
const CARTA_JS = `<script>(function(){"use strict";var D=document,B=D.getElementById('cartaw');if(!B)return;var T=__CARTA_TX__,MANO='__MANO__';
function l(){var x=String(D.documentElement.lang||'es').slice(0,2);return T[x]?x:'es'}
function pintar(){var t=T[l()];B.querySelector('.cp-t').textContent=t.t;B.querySelector('.cp-a').textContent=t.a;B.querySelector('.cp-b').textContent=t.b;B.querySelector('.cp-p').textContent=t.p;B.querySelector('.cp-n').textContent=t.n;var s=D.querySelector('#cnIdx .cp-ix');if(s)s.textContent=t.t}
B.querySelector('.cp-b').addEventListener('click',function(){B.querySelector('.cp-p').hidden=false});
function indice(){var I=D.getElementById('cnIdx');if(!I)return false;if(I.querySelector('a[data-id="cartaw"]'))return true;
var pol=I.querySelector('a[data-id="politica"]');pol=pol&&pol.closest('li');if(!pol)return false;var ult=pol,n=pol.nextElementSibling;while(n&&n.classList.contains('cn-sub')){ult=n;n=n.nextElementSibling}
var li=D.createElement('li'),a=D.createElement('a'),s=D.createElement('span');li.className='cn-sub';li.setAttribute('data-no-tr','');a.href='#cartaw';a.setAttribute('data-id','cartaw');s.className='cp-ix';s.textContent=T[l()].t;
a.insertAdjacentHTML('beforeend',MANO);a.appendChild(s);li.appendChild(a);ult.parentNode.insertBefore(li,ult.nextSibling);return true}
D.addEventListener('cofrade-idioma',function(){setTimeout(pintar,0)});pintar();
function todo(){return indice()}if(!todo()){D.addEventListener('DOMContentLoaded',todo);addEventListener('load',function(){todo();setTimeout(todo,1500)})}else setTimeout(todo,1500)})();</script>`;

function encuestasRew(fecha) {
  let puesto = false;
  const html = encuestasHtml(fecha, "politica");
  return {
    cabeza: { element(e) { e.append(ENC_CSS + CARTA_CSS, { html: true }); } },
    antes: { element(e) { if (puesto) return; puesto = true; e.before(html, { html: true }); } },
    // regla 449: «Carta al Presidente» al cerrar la sección Política
    politica: { element(e) { e.onEndTag((t) => { t.before(cartaHtml(), { html: true }); }); } },
    // el script atiende a todos los bloques (Política y Turismo, que va dentro de la sección que agrega turismoRew)
    cuerpo: { element(e) { e.append(ENC_JS.replace("__TS_SITEKEY__", TURNSTILE_SITEKEY).replace("__MANO__", MANO_SVG)
      + CARTA_JS.replace("__CARTA_TX__", JSON.stringify(CARTA_TX).replace(/</g, "\\u003c")).replace("__MANO__", MANO_SVG), { html: true }); } },
  };
}
