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
    return encJson({ token: await encFirmar(env, { c: fila.id, t: Date.now(), e: String(g.email || "").toLowerCase().slice(0, 120) }), creado: fila.creado, nombre: String(g.given_name || "").slice(0, 40) });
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

// ---------- Recepción de cartas (regla 449, 20-12-2026 07:54: «algo falta para que quede inmediatamente operativo») ----------
// Germán: nombre y dos apellidos, comuna, RUT con dígito verificador (no se publica, se guarda solo su huella), LinkedIn obligatorio (se publica)
// y su nombre debe coincidir (05:35, 06:02); máximo 200 caracteres y sin garabatos, calificativos ni denostación (04:33); una por persona a la semana.
// Se publican los lunes las destacadas de la semana anterior (estado «publicada»); hasta entonces quedan «recibida».
const CARTA_TABLA = "CREATE TABLE IF NOT EXISTS enc_cartas (id INTEGER PRIMARY KEY AUTOINCREMENT, semana TEXT NOT NULL, cuenta TEXT NOT NULL, nombres TEXT NOT NULL, ap1 TEXT NOT NULL, ap2 TEXT NOT NULL, comuna TEXT NOT NULL, linkedin TEXT NOT NULL, li_ok INTEGER NOT NULL, rut TEXT NOT NULL, texto TEXT NOT NULL, tipo TEXT, correo TEXT, tipo_ok TEXT, obs TEXT, obs_nota TEXT, revisado TEXT, estado TEXT NOT NULL, creado TEXT NOT NULL, UNIQUE (semana, cuenta))";
const CARTA_MAL = /\b(weon|weona|huevon|hueon|ctm|conchetumare|conchatumadre|mierda|imbecil|idiota|estupido|ladron|corrupto|payaso|inutil|asesino|traidor|tarado|basura|maricon|puta|puto|csm|qliao|culiao|aweonao|ql)\b/;
const CARTA_COMUNAS = new Set(__ENC_COMUNAS__);
const cartaSin = (x) => String(x || "").toLowerCase().normalize("NFD").replace(/[\u0300-\u036f]/g, "");
function cartaSemana(fecha) { const d = new Date(fecha + "T12:00:00Z"); return new Date(d.getTime() - ((d.getUTCDay() + 6) % 7) * 86400000).toISOString().slice(0, 10); }
function cartaRutOk(r) {
  const c = String(r || "").toUpperCase().replace(/[^0-9K]/g, "");
  if (c.length < 8 || c.length > 9) return false;
  const n = c.slice(0, -1);
  if (!/^\d+$/.test(n)) return false;
  let s = 0, m = 2;
  for (let i = n.length - 1; i >= 0; i--) { s += +n[i] * m; m = m === 7 ? 2 : m + 1; }
  const r2 = 11 - (s % 11), d = r2 === 11 ? "0" : r2 === 10 ? "K" : String(r2);
  return d === c.slice(-1);
}
const cartaMsg = (msg, st = 400) => encJson({ ok: false, msg }, st);
// Germán, 20-12-2026 10:14: la persona elige si su carta es «sugerencia, reclamo, comentario o felicitación», para no analizar con IA la intención.
const CARTA_TIPOS = ["sugerencia", "reclamo", "comentario", "felicitacion"];
const CARTA_TIPN = { sugerencia: "Sugerencia", reclamo: "Reclamo", comentario: "Comentario", felicitacion: "Felicitación" };
let cartaColsOk = false;
async function cartaCols(env) {   // tabla y columnas de la Carta (una vez por proceso)
  if (cartaColsOk) return;
  await env.DB.prepare(CARTA_TABLA).run();
  for (const c of ["tipo TEXT", "correo TEXT", "tipo_ok TEXT", "obs TEXT", "obs_nota TEXT", "revisado TEXT"]) { try { await env.DB.prepare("ALTER TABLE enc_cartas ADD COLUMN " + c).run(); } catch { /* ya existe */ } }
  for (const c of ["validada TEXT", "pago_cod TEXT"]) { try { await env.DB.prepare("ALTER TABLE enc_cuentas ADD COLUMN " + c).run(); } catch { /* ya existe */ } }
  cartaColsOk = true;
}
const CARTA_COBRO_DESDE = "2026-12-21T03:00:00.000Z";   // lunes 21-12-2026, 00:00 de Chile
const CARTA_COBRO_TXT = "Tu carta quedó guardada. Como tu cuenta es nueva, falta un pago único de $50 para validarla: sirve solo para confirmar que detrás de la cuenta hay una persona real y no un robot. Se paga una sola vez y no se vuelve a cobrar.";
async function apiCartas(req, env, p, ctx) {
  if (!env.DB) return encJson({ error: "sin base" }, 503);
  const hoy = fechaChile();
  if (p === "/api/cartas" && req.method === "GET") {
    const prev = cartaSemana(new Date(Date.parse(hoy + "T12:00:00Z") - 7 * 86400000).toISOString().slice(0, 10));
    let cartas = [];
    try {
      const r = await env.DB.prepare("SELECT * FROM enc_cartas WHERE estado = 'publicada' AND semana = ? ORDER BY id LIMIT 30").bind(prev).all();
      cartas = (r.results || []).map((c) => ({ texto: c.texto, tipo: CARTA_TIPOS.includes(c.tipo) ? c.tipo : "", nombre: `${c.nombres} ${c.ap1} ${c.ap2}`, comuna: c.comuna, linkedin: c.linkedin }));
    } catch { /* sin tabla aún */ }
    // Germán, 12:51: «desde el momento que se recepcione la primera carta, colocar esa glosa toda la semana [...] hasta este instante se han
    // recepcionado X cartas para la próxima publicación». Cuenta todas las cartas recibidas esta semana; con 0 no se muestra nada.
    let recibidas = 0;
    try { recibidas = ((await env.DB.prepare("SELECT COUNT(*) AS n FROM enc_cartas WHERE semana = ?").bind(cartaSemana(hoy)).first()) || {}).n || 0; } catch { /* sin tabla aún */ }
    return encJson({ semana: prev, cartas, recibidas }, 200, "public, max-age=120");
  }
  if (p !== "/api/cartas/enviar" || req.method !== "POST") return encJson({ error: "ruta" }, 404);
  const ip = req.headers.get("CF-Connecting-IP") || "";
  if (env.LIMITE && typeof env.LIMITE.limit === "function") { try { if (!(await env.LIMITE.limit({ key: "carta:" + ip })).success) return cartaMsg("Demasiados intentos. Espera un minuto.", 429); } catch { /* sin freno */ } }
  let b = {};
  try { b = await req.json(); } catch { return cartaMsg("Datos incompletos."); }
  await encTablas(env);
  await cartaCols(env);
  const s = await encLeerFirma(env, b.token);
  if (!s || !s.e) return encJson({ ok: false, error: "sesion" }, 401);   // sin correo en la sesión (tokens antiguos): vuelve a entrar con Google
  if (!(await turnstileOk(b.ts, req, env))) return cartaMsg("No pudimos confirmar que no eres un robot. Intenta de nuevo.", 403);
  if (ENC_NUBE.test(String((req.cf && req.cf.asOrganization) || ""))) return cartaMsg("Desde esta red no se pueden enviar cartas.", 403);
  const limpio = (x, n) => String(x || "").replace(/\s+/g, " ").trim().slice(0, n);
  const texto = limpio(b.texto, 200), nombres = limpio(b.nombres, 60), ap1 = limpio(b.ap1, 40), ap2 = limpio(b.ap2, 40), comuna = limpio(b.comuna, 60);
  let li = limpio(b.linkedin, 200);
  const nombreOk = (x) => /^[A-Za-zÁÉÍÓÚÜÑáéíóúüñ' -]{2,}$/.test(x);
  const tipo = String(b.tipo || "");
  if (!CARTA_TIPOS.includes(tipo)) return cartaMsg("Elige si tu carta es una sugerencia, un reclamo, un comentario o una felicitación.");
  if (texto.length < 30) return cartaMsg("La carta debe tener al menos 30 caracteres.");
  if (CARTA_MAL.test(cartaSin(texto).replace(/[^a-z0-9ñ ]/g, " "))) return cartaMsg("La carta tiene una palabra ofensiva o un calificativo. Cámbiala para que podamos considerarla.");
  if (/https?:|www\.|\.(cl|com|net|org)\b/i.test(texto)) return cartaMsg("Las cartas no llevan enlaces.");
  if (!nombreOk(nombres) || !nombreOk(ap1) || !nombreOk(ap2)) return cartaMsg("Escribe tu nombre y tus dos apellidos.");
  if (!CARTA_COMUNAS.has(comuna)) return cartaMsg("Elige tu comuna de la lista.");
  if (!cartaRutOk(b.rut)) return cartaMsg("El RUT no es válido: revisa el dígito verificador.");
  if (!/^(https?:\/\/)?([a-z]{2,3}\.)?linkedin\.com\/in\/[A-Za-z0-9\-_%]{3,100}\/?(\?.*)?$/.test(li)) return cartaMsg("Escribe tu perfil de LinkedIn así: linkedin.com/in/tu-perfil");
  if (b.acepto !== true) return cartaMsg("Debes aceptar que se publiquen tu nombre, tu comuna y tu LinkedIn.");
  li = "https://www.linkedin.com/in/" + li.replace(/^.*\/in\//, "").replace(/[/?#].*$/, "");
  const slug = cartaSin(li.replace(/^.*\/in\//, "")).replace(/[^a-z0-9]/g, "");
  const n1 = cartaSin(nombres.split(" ")[0]).replace(/[^a-z]/g, ""), p1 = cartaSin(ap1).replace(/[^a-z]/g, "");
  const liOk = n1 && p1 && slug.includes(n1) && slug.includes(p1) ? 1 : 0;
  const rut = await encSha("rut:" + String(b.rut).toUpperCase().replace(/[^0-9K]/g, ""));
  const semana = cartaSemana(hoy);
  // Germán, 20-12-2026 09:56: «sólo por hoy sin cobro... y a partir de mañana lunes (para las cuentas nuevas) un cobro único de $50 [...] para
  // validar que detrás de la cuenta hay una cuenta real de una persona y no un BOT». Las cuentas que entraron hasta el domingo 20 quedan validadas.
  const cta = await env.DB.prepare("SELECT creado, validada FROM enc_cuentas WHERE id = ?").bind(s.c).first();
  const debePagar = !!cta && !cta.validada && String(cta.creado) >= CARTA_COBRO_DESDE;
  const r = await env.DB.prepare("INSERT OR IGNORE INTO enc_cartas (semana, cuenta, nombres, ap1, ap2, comuna, linkedin, li_ok, rut, texto, tipo, correo, estado, creado) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)")
    .bind(semana, s.c, nombres, ap1, ap2, comuna, li, liOk, rut, texto, tipo, s.e, debePagar ? "falta_validacion" : "recibida", new Date().toISOString()).run();
  if (!(r.meta && r.meta.changes)) {
    // Germán, 10:49: si le marcamos algo y le avisamos, la persona puede corregir su carta y volver a enviarla esa misma semana
    const u = await env.DB.prepare("UPDATE enc_cartas SET nombres = ?, ap1 = ?, ap2 = ?, comuna = ?, linkedin = ?, li_ok = ?, rut = ?, texto = ?, tipo = ?, correo = ?, tipo_ok = NULL, obs = NULL, obs_nota = NULL, estado = ?, creado = ? WHERE semana = ? AND cuenta = ? AND estado = 'observada'")
      .bind(nombres, ap1, ap2, comuna, li, liOk, rut, texto, tipo, s.e, debePagar ? "falta_validacion" : "recibida", new Date().toISOString(), semana, s.c).run();
    if (!(u.meta && u.meta.changes)) return cartaMsg("Ya enviaste tu carta de esta semana. Podrás escribir otra desde el lunes.", 409);
  }
  if (debePagar) {
    // Código único por cuenta para reconocer la transferencia en la cartola (Germán eligió la cuenta de Destak, 20-12-2026 10:16).
    const cod = "CN" + (await encSha("pago:" + s.c)).replace(/[^0-9a-f]/gi, "").slice(0, 6).toUpperCase();
    await env.DB.prepare("UPDATE enc_cuentas SET pago_cod = ? WHERE id = ?").bind(cod, s.c).run();
    const como = await encConfig(env, "carta_pago");
    return encJson({ ok: true, pago: true, codigo: cod, msg: CARTA_COBRO_TXT + " " + (como ? como.split("{codigo}").join(cod) : "En unos minutos aparecerán aquí los datos para pagar; tu carta queda guardada mientras tanto.") });
  }
  return encJson({ ok: true, msg: "La revisamos con las 6 verificaciones y las más destacadas de la semana se publican el lunes a las 07:00, con tu nombre, tu comuna y tu LinkedIn." });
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
/* Regla 721 (30-12-2026, Germán: «Aplica la opción "C" en ambas encuestas del Diario (en "Política" y en "Turismo")»): tarjetas
   celestes transparentes y barra de resultado celeste, en modo claro y oscuro. Demo aprobada: «Encuestas con fondo celeste · demo». */
.encuestas{--cel:56,152,214}
:root[data-theme=dark] .encuestas{--cel:110,190,245}
@media (prefers-color-scheme:dark){:root:not([data-theme=light]) .encuestas{--cel:110,190,245}}
.encuestas .enc-c{background:rgba(var(--cel),.16);border-color:rgba(var(--cel),.45)}
.encuestas .enc-op{border-color:rgba(var(--cel),.50);background:rgba(255,255,255,.45)}
:root[data-theme=dark] .encuestas .enc-op{background:rgba(255,255,255,.04)}
@media (prefers-color-scheme:dark){:root:not([data-theme=light]) .encuestas .enc-op{background:rgba(255,255,255,.04)}}
.encuestas .enc-op .f{background:rgba(var(--cel),.34)}
.encuestas .enc-op.mio{border-color:rgb(var(--cel))}
.encuestas .enc-op:focus-visible,.enc-btn:focus-visible{outline:3px solid #D9AE52;outline-offset:2px}
.encuestas .enc-n{margin-top:auto;padding-top:10px;font-size:14px;color:var(--gris,#5b6678)}
.enc-btn{min-height:44px;padding:0 18px;border-radius:22px;border:1.5px solid #B8892B;background:transparent;color:inherit;font-family:inherit;font-weight:700;font-size:15px;line-height:1;cursor:pointer;margin-top:10px}
.enc-btn.lleno{background:#B8892B;color:#0B1F3A}
.cp-cuenta[hidden]{display:none!important}
#politica{overflow-clip-margin:48px}
section.sec:has(.cp-b){overflow-clip-margin:48px}
.enc-btn.cp-b,.enc-btn.cp-e{position:relative;overflow:hidden;border-color:#B8892B;background:linear-gradient(180deg,#F2D68C 0%,#DDB459 48%,#B8892B 100%);color:#0B1F3A;box-shadow:0 0 0 3px rgba(226,190,106,.30),0 8px 20px -8px rgba(140,100,20,.75),0 0 18px 2px rgba(242,200,100,.45);animation:cpGlow 2.4s ease-in-out infinite;transition:transform .16s}
.enc-btn.cp-b:hover,.enc-btn.cp-e:not(:disabled):hover{transform:translateY(-1px) scale(1.03)}
.enc-btn.cp-e:disabled{opacity:.5;cursor:not-allowed;animation:none;box-shadow:0 4px 12px -8px rgba(140,100,20,.6)}
.enc-btn.cp-e:disabled::after{display:none}
.enc-btn.cp-b::after,.enc-btn.cp-e::after{content:"";position:absolute;top:0;left:-60%;width:40%;height:100%;background:linear-gradient(100deg,transparent,rgba(255,255,255,.6),transparent);transform:skewX(-20deg);animation:cpBrillo 3.2s ease-in-out infinite;pointer-events:none}
@keyframes cpGlow{0%,100%{box-shadow:0 0 0 3px rgba(226,190,106,.30),0 8px 20px -8px rgba(140,100,20,.75),0 0 18px 2px rgba(242,200,100,.45)}50%{box-shadow:0 0 0 7px rgba(226,190,106,.40),0 8px 20px -8px rgba(140,100,20,.75),0 0 32px 10px rgba(242,200,100,.85)}}
@keyframes cpBrillo{0%,55%{left:-60%}100%{left:130%}}
@media (prefers-reduced-motion:reduce){.enc-btn.cp-b,.enc-btn.cp-b::after,.enc-btn.cp-e,.enc-btn.cp-e::after{animation:none}}
.enc-m{position:fixed;inset:0;z-index:1200;background:rgba(5,14,30,.6);display:flex;align-items:center;justify-content:center;padding:16px}
.enc-m[hidden]{display:none}
.enc-mod{background:var(--fondo,#FBF8F1);color:var(--tinta,#0B1F3A);border-radius:20px;max-width:430px;width:100%;padding:20px}
.enc-mod h4{font-family:var(--serif,Georgia,serif);font-size:24px;margin:0 0 8px}
.enc-mod p{margin:6px 0}
.enc-mod .enc-g,.enc-mod .enc-ts{margin:14px 0 4px;min-height:44px}
@media (prefers-reduced-motion:reduce){.encuestas .enc-op .f{transition:none}}
</style>`;

const ENC_JS = `<script>(function(){"use strict";var D=document,BL=[].slice.call(D.querySelectorAll('div.encuestas[data-grupo]')),CB=D.getElementById('cartaw');if(!BL.length&&!CB)return;
var T={es:{sub:'Tres preguntas abiertas hasta el {f} a las 23:59. Todas las ediciones de la semana muestran el mismo conteo.',cerrada:'Encuesta cerrada: resultado final de la semana.',
votos:' votos de lectores verificados',pie:'Sondeo entre lectores verificados de Cofrade News; no es una muestra representativa de Chile. Votos válidos: {v} · descartados: {d}.',entrar:'Entrar con Google para votar',
tit:'Para votar',exp:'Entra con tu cuenta de Google. Un voto por persona en cada encuesta; tu correo nunca se publica ni se guarda junto a tu voto.',pronto:'La votación con Google se activa en los próximos días. Mientras tanto, puedes ver los resultados.',
ts:'Un momento: confirma que no eres un robot.',env:'Registrando tu voto…',nueva:'Tu cuenta podrá votar desde el {f}: las cuentas nuevas esperan 1 semana, para que nadie fabrique tendencias.',rep:'Ya votaste en esta encuesta. Gracias.',
ok:'¡Gracias! Tu voto quedó registrado.',err:'No pudimos registrar tu voto. Intenta de nuevo en unos minutos.',cerrar:'Cerrar',comp:'Compartir mi voto',tu:' · tu voto',yo:'Voté en la Encuesta Cofrade de la semana: «{p}» Yo: {o}. Vota tú también: {u}'},
en:{sub:'Three questions open until {f} at 23:59. Every edition of the week shows the same count.',cerrada:'Poll closed: final result of the week.',votos:' votes from verified readers',
pie:'Survey of verified Cofrade News readers; not a representative sample of Chile. Valid votes: {v} · discarded: {d}.',entrar:'Sign in with Google to vote',tit:'To vote',exp:'Sign in with your Google account. One vote per person in each poll; your email is never published or stored with your vote.',
pronto:'Voting with Google opens in the next few days. Meanwhile, you can see the results.',ts:'One moment: confirm you are not a robot.',env:'Recording your vote…',nueva:'Your account can vote from {f}: new accounts wait 1 week so nobody can fake trends.',
rep:'You already voted in this poll. Thank you.',ok:'Thank you! Your vote was recorded.',err:'We could not record your vote. Please try again in a few minutes.',cerrar:'Close',comp:'Share my vote',tu:' · your vote',yo:'I voted in the Cofrade weekly poll: "{p}" Me: {o}. Vote too: {u}'},
pt:{sub:'Três perguntas abertas até {f} às 23:59. Todas as edições da semana mostram a mesma contagem.',cerrada:'Enquete encerrada: resultado final da semana.',votos:' votos de leitores verificados',
pie:'Sondagem entre leitores verificados do Cofrade News; não é uma amostra representativa do Chile. Votos válidos: {v} · descartados: {d}.',entrar:'Entrar com o Google para votar',tit:'Para votar',exp:'Entre com sua conta Google. Um voto por pessoa em cada enquete; seu e-mail nunca é publicado nem guardado com seu voto.',
pronto:'A votação com o Google abre nos próximos dias. Enquanto isso, veja os resultados.',ts:'Um momento: confirme que não é um robô.',env:'Registrando seu voto…',nueva:'Sua conta poderá votar a partir de {f}: contas novas esperam 1 semana para que ninguém fabrique tendências.',
rep:'Você já votou nesta enquete. Obrigado.',ok:'Obrigado! Seu voto foi registrado.',err:'Não conseguimos registrar seu voto. Tente de novo em alguns minutos.',cerrar:'Fechar',comp:'Compartilhar meu voto',tu:' · seu voto',yo:'Votei na enquete semanal do Cofrade: «{p}» Eu: {o}. Vote também: {u}'},
fr:{sub:'Trois questions ouvertes jusqu\\'au {f} à 23 h 59. Toutes les éditions de la semaine affichent le même décompte.',cerrada:'Sondage clos : résultat final de la semaine.',votos:' votes de lecteurs vérifiés',
pie:'Sondage auprès de lecteurs vérifiés de Cofrade News ; pas un échantillon représentatif du Chili. Votes valides : {v} · écartés : {d}.',entrar:'Se connecter avec Google pour voter',tit:'Pour voter',exp:'Connectez-vous avec votre compte Google. Un vote par personne et par sondage ; votre e-mail n\\'est jamais publié ni enregistré avec votre vote.',
pronto:'Le vote avec Google ouvre dans les prochains jours. En attendant, consultez les résultats.',ts:'Un instant : confirmez que vous n\\'êtes pas un robot.',env:'Enregistrement de votre vote…',nueva:'Votre compte pourra voter à partir du {f} : les nouveaux comptes attendent 1 semaine pour que personne ne fabrique de tendances.',
rep:'Vous avez déjà voté à ce sondage. Merci.',ok:'Merci ! Votre vote a été enregistré.',err:'Nous n\\'avons pas pu enregistrer votre vote. Réessayez dans quelques minutes.',cerrar:'Fermer',comp:'Partager mon vote',tu:' · votre vote',yo:'J\\'ai voté au sondage hebdomadaire Cofrade : « {p} » Moi : {o}. Votez aussi : {u}'},
de:{sub:'Drei Fragen, offen bis {f} um 23:59. Alle Ausgaben der Woche zeigen dieselbe Zählung.',cerrada:'Umfrage geschlossen: Endergebnis der Woche.',votos:' Stimmen verifizierter Leser',
pie:'Umfrage unter verifizierten Lesern von Cofrade News; keine repräsentative Stichprobe Chiles. Gültige Stimmen: {v} · verworfen: {d}.',entrar:'Mit Google anmelden und abstimmen',tit:'Zum Abstimmen',exp:'Melden Sie sich mit Ihrem Google-Konto an. Eine Stimme pro Person und Umfrage; Ihre E-Mail wird nie veröffentlicht oder mit Ihrer Stimme gespeichert.',
pronto:'Die Abstimmung mit Google startet in den nächsten Tagen. Bis dahin sehen Sie die Ergebnisse.',ts:'Einen Moment: Bestätigen Sie, dass Sie kein Roboter sind.',env:'Ihre Stimme wird gezählt…',nueva:'Ihr Konto kann ab {f} abstimmen: neue Konten warten 1 Woche, damit niemand Trends fälscht.',
rep:'Sie haben in dieser Umfrage bereits abgestimmt. Danke.',ok:'Danke! Ihre Stimme wurde gezählt.',err:'Ihre Stimme konnte nicht gespeichert werden. Bitte versuchen Sie es in einigen Minuten erneut.',cerrar:'Schließen',comp:'Meine Stimme teilen',tu:' · Ihre Stimme',yo:'Ich habe an der Cofrade-Wochenumfrage teilgenommen: „{p}“ Ich: {o}. Stimmen Sie auch ab: {u}'}};
var TIT={politica:{es:'Encuestas de la semana',en:'Polls of the week',pt:'Enquetes da semana',fr:'Sondages de la semaine',de:'Umfragen der Woche'},
turismo:{es:'Encuestas de turismo',en:'Tourism polls',pt:'Enquetes de turismo',fr:'Sondages tourisme',de:'Tourismus-Umfragen'}};
var tk='',pend=null,tsTok='',tsW=null,tsCola=[],tsModal=false,gIni=false,G0='__GOOGLE__';try{tk=localStorage.getItem('cn-enc-tk')||''}catch(e){}
function l(){var x=String((D.documentElement.lang||'es')).slice(0,2);return T[x]?x:'es'}
function t(k){return (T[l()]||T.es)[k]}
function esc(s){return String(s==null?'':s).replace(/[&<>"']/g,function(c){return{'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]})}
function pct(v,i){var s=v.reduce(function(a,b){return a+b},0);return s?Math.round(1000*v[i]/s)/10:0}
function fmt(n){var L=l();try{return n.toLocaleString(L==='en'?'en-US':L+'-CL')}catch(e){return String(n)}}
var M=D.createElement('div');M.className='enc-m';M.hidden=true;M.setAttribute('data-voz','no');M.setAttribute('data-no-tr','');M.innerHTML='<div class="enc-mod" role="dialog" aria-modal="true"><h4></h4><p class="enc-x"></p><div class="enc-g"></div><p class="enc-st" role="status"></p><button type="button" class="enc-btn">x</button></div>';D.body.appendChild(M);
var TSC=D.createElement('div');TSC.className='enc-tsw';TSC.setAttribute('data-voz','no');D.body.appendChild(TSC);
function modal(msg,tit){M.querySelector('h4').textContent=tit||t('tit');M.querySelector('.enc-x').textContent=msg||t('exp');M.querySelector('.enc-st').textContent='';M.querySelector('.enc-g').innerHTML='';M.querySelector('.enc-btn').textContent=t('cerrar');M.hidden=false}
function cerrar(){M.hidden=true;TSC.classList.remove('ver')}
M.querySelector('.enc-btn').addEventListener('click',cerrar);M.addEventListener('click',function(e){if(e.target===M)cerrar()});D.addEventListener('keydown',function(e){if(e.key==='Escape')cerrar()});
function script(src,cb){if(D.querySelector('script[src="'+src+'"]')){var n=0,i=setInterval(function(){if(src.indexOf('turnstile')>0?window.turnstile:window.google&&window.google.accounts){clearInterval(i);cb()}else if(++n>80)clearInterval(i)},100);return}var s=D.createElement('script');s.src=src;s.async=true;s.onload=cb;D.head.appendChild(s)}
function guardarTk(){try{localStorage.setItem('cn-enc-tk',tk)}catch(e){}}
// Control anti-robots: trabaja escondido y deja listo un pase antes de que la persona toque; solo se muestra si pide interacción.
function ts(cb){if(tsTok){var x=tsTok;tsTok='';cb(x);return}tsCola.push(cb);if(tsW!==null)return;
script('https://challenges.cloudflare.com/turnstile/v0/api.js?render=explicit',function(){if(tsW!==null||!window.turnstile)return;
tsW=window.turnstile.render(TSC,{sitekey:'__TS_SITEKEY__',language:l(),appearance:'interaction-only','refresh-expired':'auto',
'before-interactive-callback':function(){TSC.classList.add('ver');tsModal=true;modal(t('ts'))},
callback:function(x){TSC.classList.remove('ver');if(tsModal){tsModal=false;M.hidden=true}var c=tsCola.shift();if(c)c(x);else tsTok=x},
'error-callback':function(){var c=tsCola.shift();if(c)c('')}})})}
function nuevoPase(){if(tsW!==null&&window.turnstile){try{window.turnstile.reset(tsW)}catch(e){}}}
function entrar(){if(!G0){modal(t('pronto'));return}modal();script('https://accounts.google.com/gsi/client',function(){var n=0,i=setInterval(function(){if(window.google&&window.google.accounts&&window.google.accounts.id){clearInterval(i);var G=window.google.accounts.id;
if(!gIni){gIni=true;G.initialize({client_id:G0,auto_select:true,callback:function(r){M.querySelector('.enc-st').textContent=t('env');fetch('/api/encuestas/entrar',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({credential:r.credential})}).then(function(x){return x.json()}).then(function(j){if(j.token){tk=j.token;guardarTk();M.hidden=true;var p=pend;pend=null;if(p)p()}else M.querySelector('.enc-st').textContent=t('err')}).catch(function(){M.querySelector('.enc-st').textContent=t('err')})}})}
var g=M.querySelector('.enc-g');g.innerHTML='';G.renderButton(g,{theme:'outline',size:'large',shape:'pill',text:'continue_with',locale:l()})}else if(++n>60)clearInterval(i)},150)})}
// con sesión guardada, el pase anti-robots se pide apenas se ve el bloque: al tocar, el voto sale de inmediato
if(tk){var vis=new IntersectionObserver(function(es){es.forEach(function(e){if(e.isIntersecting){vis.disconnect();ts(function(x){tsTok=x})}})},{rootMargin:'400px'});BL.concat(CB?[CB]:[]).forEach(function(b){vis.observe(b)})}
function Bloque(B){var grupo=B.dataset.grupo,S=null,mios={},yo=this;try{mios=JSON.parse(localStorage.getItem('cn-enc-'+grupo+'-'+B.dataset.semana)||'{}')}catch(e){}
function guardar(){try{localStorage.setItem('cn-enc-'+grupo+'-'+B.dataset.semana,JSON.stringify(mios))}catch(e){}}
this.pintar=function(){var L=l();var h=B.querySelector('h3 .enc-tt');if(h)h.textContent=TIT[grupo][L];if(!S)return;var fc='';try{fc=new Date(S.cierra+'T12:00:00Z').toLocaleDateString(L==='en'?'en-US':L+'-CL',{weekday:'long',day:'numeric',month:'long',timeZone:'UTC'})}catch(e){fc=S.cierra}
B.querySelector('.enc-sub').textContent=S.abierta?t('sub').replace('{f}',fc):t('cerrada');
var tot=0;B.querySelector('.enc-grid').innerHTML=S.encuestas.map(function(e){var v=e.votos,s=v.reduce(function(a,b){return a+b},0),m=mios[e.id],ops=e.ops[L]||e.ops.es;tot+=s;
return '<article class="enc-c" data-id="'+esc(e.id)+'"><h4>'+esc(e.p[L]||e.p.es)+'</h4>'+ops.map(function(o,i){return '<button type="button" class="enc-op'+(m===i?' mio':'')+'" data-e="'+esc(e.id)+'" data-o="'+i+'"'+(m!==undefined||!S.abierta?' disabled':'')+'><span class="f" style="width:'+pct(v,i)+'%"></span><span class="t"><span>'+esc(o)+(m===i?esc(t('tu')):'')+'</span><b>'+pct(v,i)+' %</b></span></button>'}).join('')
+'<div class="enc-n">'+fmt(s)+esc(t('votos'))+'</div><p class="enc-ok" role="status"></p>'+(m!==undefined?'<button type="button" class="enc-btn" data-c="'+esc(e.id)+'">'+esc(t('comp'))+'</button>':'')+'</article>'}).join('');
var d=0;for(var k in (S.descartes||{}))d+=S.descartes[k];B.querySelector('.enc-pie').textContent=t('pie').replace('{v}',fmt(tot)).replace('{d}',fmt(d))};
function aviso(e,msg){var c=B.querySelector('.enc-c[data-id="'+e+'"] .enc-ok');if(c)c.textContent=msg||''}
this.votar=function(e,o){if(!tk){pend=function(){yo.votar(e,o)};entrar();return}
var c=B.querySelector('.enc-c[data-id="'+e+'"]');if(c){[].forEach.call(c.querySelectorAll('.enc-op'),function(x){x.disabled=true});var bt=c.querySelector('.enc-op[data-o="'+o+'"]');if(bt)bt.classList.add('mio')}aviso(e,t('env'));
ts(function(pase){fetch('/api/encuestas/votar',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({token:tk,ts:pase,grupo:grupo,encuesta:e,opcion:o})}).then(function(r){return r.json().then(function(j){return[r.status,j]})}).then(function(a){var st=a[0],j=a[1];nuevoPase();
if(st===401&&j.error==='sesion'){tk='';guardarTk();yo.pintar();pend=function(){yo.votar(e,o)};entrar();return}
if(j.error==='nueva'){var L=l(),f=new Date(j.desde);yo.pintar();modal(t('nueva').replace('{f}',f.toLocaleDateString(L==='en'?'en-US':L+'-CL',{day:'numeric',month:'long'})));return}
if(j.encuestas){S.encuestas=j.encuestas;S.descartes=j.descartes;mios[e]=j.repetido&&mios[e]!==undefined?mios[e]:o;guardar();yo.pintar();aviso(e,j.repetido?t('rep'):t('ok'));return}
yo.pintar();aviso(e,t('err'))}).catch(function(){nuevoPase();yo.pintar();aviso(e,t('err'))})})};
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
// ---------- Carta al Presidente (regla 449) ----------
var CT=__CARTA_TX__,COM=__ENC_COMUNAS__,CF=null;
function sin(x){return String(x||'').toLowerCase().normalize('NFD').replace(/[\\u0300-\\u036f]/g,'')}
function dv(n){var s=0,m=2;for(var i=n.length-1;i>=0;i--){s+=+n[i]*m;m=m===7?2:m+1}var r=11-(s%11);return r===11?'0':r===10?'K':String(r)}
function rutOk(r){var c=String(r||'').toUpperCase().replace(/[^0-9K]/g,'');if(c.length<8||c.length>9)return false;var n=c.slice(0,-1);return /^\\d+$/.test(n)&&dv(n)===c.slice(-1)}
function liOk(u){return /^(https?:\\/\\/)?([a-z]{2,3}\\.)?linkedin\\.com\\/in\\/[A-Za-z0-9\\-_%]{3,100}\\/?(\\?.*)?$/.test(String(u||'').trim())}
var TIPOS=[['sugerencia','Sugerencia','Presidente: le propongo que…'],['reclamo','Reclamo','Presidente: no estoy de acuerdo con… y le pido que…'],['comentario','Comentario','Presidente: le escribo desde… para contarle que…'],['felicitacion','Felicitación','Presidente: quiero felicitarlo por…']],TIPN={};TIPOS.forEach(function(x){TIPN[x[0]]=x[1]});
var MAL=['weon','weona','huevon','hueon','ctm','conchetumare','conchatumadre','mierda','imbecil','idiota','estupido','ladron','corrupto','payaso','inutil','asesino','traidor','tarado','basura','maricon','puta','puto','csm','qliao','culiao','aweonao','ql'];
var NREC=0;function carta(){if(!CB)return;var t=CT[l()]||CT.es;var cu=CB.querySelector('.cp-cuenta');if(cu&&NREC>0){cu.hidden=false;cu.textContent=NREC===1?t.c1:t.cn.replace('{n}',NREC)}CB.querySelector('.cp-t').textContent=t.t;CB.querySelector('.cp-a').textContent=t.a;CB.querySelector('.cp-b').textContent=t.b;CB.querySelector('.cp-n').textContent=t.n;var s=D.querySelector('#cnIdx .cp-ix');if(s)s.textContent=t.t}
function formCarta(){if(CF)return;CF=CB.querySelector('.cp-f');CF.hidden=false;
CF.innerHTML='<fieldset class="cp-tp"><legend>¿Qué quieres expresar? Elige una opción</legend><div class="cp-tps">'+TIPOS.map(function(x){return '<label class="cp-tpo"><input type="radio" name="cpTp" value="'+x[0]+'"><span>'+x[1]+'</span></label>'}).join('')+'</div></fieldset>'
+'<label for="cpTx">Tu carta al Presidente (máximo 200 caracteres)</label><textarea id="cpTx" maxlength="200" rows="4" placeholder="Presidente: le escribo desde… para pedirle que…"></textarea><div class="cp-cn"><span class="cp-rev"></span><b class="cp-c">0 / 200</b></div>'
+'<div class="cp-ejs"><b>Ejemplos de cómo escribir</b><p><span>Sugerencia</span>«Mi propuesta: que los trámites de pymes se hagan en un solo sitio web. Ahorraría horas a miles de emprendedores.»</p><p><span>Reclamo</span>«No estoy de acuerdo con el último anuncio sobre el presupuesto educacional. Le pido escuchar a los profesores rurales antes de decidir.»</p><p><span>Comentario</span>«En mi comuna el bus pasa cada 40 minutos y muchos llegamos tarde al trabajo. Me gustaría saber qué se planea para el transporte en regiones.»</p><p><span>Felicitación</span>«Lo felicito por el avance en las listas de espera de mi hospital. Siga así y que llegue a todas las regiones.»</p></div>'
+'<div class="cp-g3"><div><label for="cpNo">Nombre(s)</label><input id="cpNo" autocomplete="given-name"></div><div><label for="cpA1">Apellido paterno</label><input id="cpA1" autocomplete="family-name"></div><div><label for="cpA2">Apellido materno</label><input id="cpA2"></div></div>'
+'<label for="cpCo">Comuna donde vives</label><div class="cp-combo"><input id="cpCo" autocomplete="off" placeholder="Escribe o elige tu comuna" role="combobox" aria-expanded="false" aria-controls="cpLc"><ul id="cpLc" role="listbox" hidden></ul></div>'
+'<label for="cpRu">RUT (solo para validar, no se publica)</label><input id="cpRu" autocomplete="off" placeholder="12.345.678-5"><div class="cp-cn"><span class="cp-rm"></span></div>'
+'<label for="cpLi">Perfil de LinkedIn (obligatorio, se publica)</label><input id="cpLi" autocomplete="off" placeholder="linkedin.com/in/tu-perfil"><div class="cp-cn"><span class="cp-lm">Tu nombre y apellido paterno deben coincidir con los de tu LinkedIn.</span></div>'
+'<label class="cp-chk"><input type="checkbox" id="cpAc"> Acepto que se publiquen mi nombre completo, mi comuna y mi perfil de LinkedIn junto a mi carta. Mi RUT y mi correo no se publican: el correo solo se usa para avisarme si mi carta necesita una corrección.</label>'
+'<p class="cp-val"><b>Cuentas nuevas:</b> desde el lunes 21 de diciembre, quien escribe por primera vez paga una sola vez $50. Ese pago sirve solo para validar que detrás de la cuenta hay una persona real y no un robot.</p>'+'<button type="button" class="enc-btn lleno cp-e" disabled>Enviar mi carta</button><p class="cp-st" role="status"></p>';
var $=function(i){return D.getElementById(i)},comOk='',sel=-1;
function lista(){var q=sin($('cpCo').value.trim()),L=$('cpLc');var r=COM.filter(function(c){return !q||sin(c).indexOf(q)>=0}).sort(function(a,b){return (sin(a).indexOf(q)===0?0:1)-(sin(b).indexOf(q)===0?0:1)}).slice(0,40);
L.innerHTML=r.length?r.map(function(c,k){return '<li role="option" data-c="'+esc(c)+'" aria-selected="'+(k===sel)+'">'+esc(c)+'</li>'}).join(''):'<li aria-disabled="true">Sin coincidencias</li>';L.hidden=false}
function elegir(c){$('cpCo').value=c;comOk=c;$('cpLc').hidden=true;rev()}
$('cpCo').addEventListener('focus',function(){sel=-1;lista()});$('cpCo').addEventListener('input',function(){comOk='';sel=-1;lista();rev()});
$('cpLc').addEventListener('mousedown',function(e){var li=e.target.closest('li[data-c]');if(li){e.preventDefault();elegir(li.dataset.c)}});
$('cpCo').addEventListener('blur',function(){setTimeout(function(){$('cpLc').hidden=true;var m=COM.filter(function(c){return sin(c)===sin($('cpCo').value.trim())})[0];if(m)elegir(m)},150)});
function rev(){var tx=$('cpTx').value,n=tx.length,w=sin(tx).replace(/[^a-z0-9ñ ]/g,' ').split(/\\s+/),malo=MAL.some(function(m){return w.indexOf(m)>=0}),link=/https?:|www\\.|\\.(cl|com|net|org)\\b/i.test(tx);
CF.querySelector('.cp-c').textContent=n+' / 200';var rv=CF.querySelector('.cp-rev');rv.textContent=!n?'':malo?'Tiene una palabra ofensiva o un calificativo: cámbiala.':link?'Las cartas no llevan enlaces.':n<30?'Al menos 30 caracteres.':'Se ve respetuosa ✓';
var tp=CF.querySelector('input[name=cpTp]:checked');tp=tp?tp.value:'';
var nom=$('cpNo').value.trim(),a1=$('cpA1').value.trim(),a2=$('cpA2').value.trim(),ru=$('cpRu').value,li=$('cpLi').value.trim();
CF.querySelector('.cp-rm').textContent=!ru?'':rutOk(ru)?'RUT válido ✓':'RUT no válido';
var slug=sin(li.replace(/^.*\\/in\\//,'').replace(/[\\/?#].*$/,'')).replace(/[^a-z0-9]/g,''),n1=sin(nom.split(/\\s+/)[0]).replace(/[^a-z]/g,''),p1=sin(a1).replace(/[^a-z]/g,'');
CF.querySelector('.cp-lm').textContent=!li?'Tu nombre y apellido paterno deben coincidir con los de tu LinkedIn.':!liOk(li)?'Escribe tu enlace así: linkedin.com/in/tu-perfil':(n1&&p1&&slug.indexOf(n1)>=0&&slug.indexOf(p1)>=0)?'Coincide con tu nombre ✓':'El enlace no muestra tu nombre: lo revisaremos antes de publicar.';
var ok=!!tp&&n>=30&&!malo&&!link&&nom.length>=2&&a1.length>=2&&a2.length>=2&&comOk&&rutOk(ru)&&liOk(li)&&$('cpAc').checked;CF.querySelector('.cp-e').disabled=!ok;return ok}
['cpTx','cpNo','cpA1','cpA2','cpRu','cpLi'].forEach(function(i){$(i).addEventListener('input',rev)});$('cpAc').addEventListener('change',rev);
[].forEach.call(CF.querySelectorAll('input[name=cpTp]'),function(r){r.addEventListener('change',function(){TIPOS.forEach(function(x){if(x[0]===r.value)$('cpTx').placeholder=x[2]});rev()})});
CF.querySelector('.cp-e').addEventListener('click',function enviar(){if(!rev())return;if(!tk){pend=enviar;entrar();return}var st=CF.querySelector('.cp-st'),bt=CF.querySelector('.cp-e');bt.disabled=true;st.textContent='Enviando tu carta…';
ts(function(pase){fetch('/api/cartas/enviar',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({token:tk,ts:pase,tipo:(CF.querySelector('input[name=cpTp]:checked')||{}).value||'',texto:$('cpTx').value,nombres:$('cpNo').value,ap1:$('cpA1').value,ap2:$('cpA2').value,comuna:comOk,rut:$('cpRu').value,linkedin:$('cpLi').value,acepto:$('cpAc').checked})})
.then(function(r){return r.json().then(function(j){return[r.status,j]})}).then(function(a){var s0=a[0],j=a[1];nuevoPase();if(s0===401&&j.error==='sesion'){tk='';guardarTk();pend=enviar;entrar();return}
if(j.ok){CF.innerHTML='<p class="cp-fin"><b>'+(j.pago?'Falta un paso':'¡Tu carta quedó recibida!')+'</b> '+esc(j.msg||'')+'</p>';return}st.textContent=j.msg||t('err');bt.disabled=false}).catch(function(){nuevoPase();st.textContent=t('err');bt.disabled=false})})});
rev()}
if(CB){CB.querySelector('.cp-b').addEventListener('click',function(){formCarta();var x=D.getElementById('cpTx');if(x)x.focus()});
fetch('/api/encuestas?g=politica').then(function(r){return r.json()}).then(function(j){if(j&&j.google)G0=j.google}).catch(function(){});
fetch('/api/cartas').then(function(r){return r.json()}).then(function(j){if(j&&j.recibidas>0){NREC=j.recibidas;carta()}if(!j||!j.cartas||!j.cartas.length)return;var mu=CB.querySelector('.cp-mu');mu.hidden=false;
mu.innerHTML=j.cartas.map(function(c){return '<article class="cp-c1">'+(TIPN[c.tipo]?'<span class="cp-tg">'+TIPN[c.tipo]+'</span>':'')+'<p>«'+esc(c.texto)+'»</p><div><b>'+esc(c.nombre)+'</b> · '+esc(c.comuna)+(c.linkedin?' · <a href="'+esc(c.linkedin)+'" target="_blank" rel="noopener nofollow">Perfil LinkedIn</a>':'')+'</div></article>'}).join('')}).catch(function(){})}
function indCarta(){if(!CB)return true;var I=D.getElementById('cnIdx');if(!I)return false;if(I.querySelector('a[data-id="cartaw"]'))return true;var pol=I.querySelector('a[data-id="politica"]');pol=pol&&pol.closest('li');if(!pol)return false;
var ult=pol,n=pol.nextElementSibling;while(n&&n.classList.contains('cn-sub')){ult=n;n=n.nextElementSibling}var li=D.createElement('li'),a=D.createElement('a'),s=D.createElement('span');li.className='cn-sub';li.setAttribute('data-no-tr','');
a.href='#cartaw';a.setAttribute('data-id','cartaw');s.className='cp-ix';s.textContent=(CT[l()]||CT.es).t;a.insertAdjacentHTML('beforeend',MANO);a.appendChild(s);li.appendChild(a);ult.parentNode.insertBefore(li,ult.nextSibling);return true}
function indices(){var ok=true;OB.forEach(function(o){if(!o.indice())ok=false});if(!indCarta())ok=false;return ok}
D.addEventListener('cofrade-idioma',function(){setTimeout(function(){[].forEach.call(D.querySelectorAll('#cnIdx .enc-ix'),function(s){s.textContent=TIT[s.getAttribute('data-g')][l()]});OB.forEach(function(o){o.pintar()});carta()},0)});
carta();if(!indices()){D.addEventListener('DOMContentLoaded',indices);addEventListener('load',function(){indices();setTimeout(indices,1500)});setTimeout(indices,4000)}else setTimeout(indices,1500)})();</script>`;


// ---------- Regla 449 (20-12-2026): «Carta al Presidente», al final de Política, con su manito en el Índice ----------
// Germán, 05:26: «mientras no haya ninguna carta publicada, saldrá alguna glosa explicativa [...] justo al final de que concluye la sección de
// política»; 05:28: «también va a haber que agregarlo en el índice»; 05:54: eligió el texto A. Fase 1: la sección y su explicación; la
// recepción de cartas (Google, control anti-robots, RUT con dígito verificador, LinkedIn obligatorio, transferencia única de $100) se abre
// cuando estén el ID de cliente de Google y los datos de la cuenta de validación.
const CARTA_TX = {
  es: { t: "Carta al Presidente", a: "¿Qué te gustaría decirle al Presidente? Toca «Escribir mi carta» y envíale, en 200 caracteres, una sugerencia, un reclamo, un comentario o una felicitación sobre lo que más te afecta en tu día a día: tu salud, tu trabajo, el transporte o tu barrio. Cada lunes publicamos las cartas más destacadas, con el nombre de quien las escribe.", b: "Escribir mi carta", p: "La recepción de cartas abre muy pronto. Cada carta pasa 5 verificaciones para asegurar que la escribió una persona real.", n: "Cofrade News no es un canal oficial de la Presidencia de la República.", c1: "Hasta este instante se ha recepcionado 1 carta para la próxima publicación.", cn: "Hasta este instante se han recepcionado {n} cartas para la próxima publicación." },
  en: { t: "Letter to the President", a: "What would you like to tell the President? Tap «Write my letter» and send, in 200 characters, a suggestion, a complaint, a comment or congratulations about what affects you most in your daily life: your health, your job, transport or your neighbourhood. Every Monday we publish the most outstanding letters, with the name of who wrote them.", b: "Write my letter", p: "Letters open very soon. Every letter passes 5 checks to make sure a real person wrote it.", n: "Cofrade News is not an official channel of the Presidency of the Republic.", c1: "So far, 1 letter has been received for the next publication.", cn: "So far, {n} letters have been received for the next publication." },
  pt: { t: "Carta ao Presidente", a: "O que você gostaria de dizer ao Presidente? Toque em «Escrever minha carta» e envie, em 200 caracteres, uma sugestão, uma reclamação, um comentário ou uma felicitação sobre o que mais afeta o seu dia a dia: sua saúde, seu trabalho, o transporte ou o seu bairro. Toda segunda-feira publicamos as cartas mais destacadas, com o nome de quem as escreveu.", b: "Escrever minha carta", p: "O envio de cartas abre muito em breve. Cada carta passa por 5 verificações para garantir que foi escrita por uma pessoa real.", n: "O Cofrade News não é um canal oficial da Presidência da República.", c1: "Até este momento foi recebida 1 carta para a próxima publicação.", cn: "Até este momento foram recebidas {n} cartas para a próxima publicação." },
  fr: { t: "Lettre au Président", a: "Que voudriez-vous dire au Président ? Touchez « Écrire ma lettre » et envoyez-lui, en 200 caractères, une suggestion, une réclamation, un commentaire ou des félicitations sur ce qui vous touche le plus au quotidien : votre santé, votre travail, les transports ou votre quartier. Chaque lundi, nous publions les lettres les plus remarquables, avec le nom de leur auteur.", b: "Écrire ma lettre", p: "L'envoi des lettres ouvre très bientôt. Chaque lettre passe 5 vérifications pour garantir qu'une vraie personne l'a écrite.", n: "Cofrade News n'est pas un canal officiel de la Présidence de la République.", c1: "À cet instant, 1 lettre a été reçue pour la prochaine publication.", cn: "À cet instant, {n} lettres ont été reçues pour la prochaine publication." },
  de: { t: "Brief an den Präsidenten", a: "Was möchten Sie dem Präsidenten sagen? Tippen Sie auf «Meinen Brief schreiben» und senden Sie ihm in 200 Zeichen einen Vorschlag, eine Beschwerde, einen Kommentar oder einen Glückwunsch zu dem, was Sie im Alltag am meisten betrifft: Ihre Gesundheit, Ihre Arbeit, der Verkehr oder Ihr Viertel. Jeden Montag veröffentlichen wir die bemerkenswertesten Briefe mit dem Namen der Verfasser.", b: "Meinen Brief schreiben", p: "Der Briefeingang öffnet sehr bald. Jeder Brief durchläuft 5 Prüfungen, damit sicher ist, dass ein echter Mensch ihn geschrieben hat.", n: "Cofrade News ist kein offizieller Kanal der Präsidentschaft der Republik.", c1: "Bis jetzt ist 1 Brief für die nächste Veröffentlichung eingegangen.", cn: "Bis jetzt sind {n} Briefe für die nächste Veröffentlichung eingegangen." },
};
function cartaHtml() {
  const t = CARTA_TX.es;
  return `<div id="cartaw" class="carta-pres" data-voz="no" data-no-tr translate="no"><h3 class="enc-tit">${MANO_SVG}<span class="cp-t">${t.t}</span></h3>`
    + `<p class="cp-a">${t.a}</p><p class="cp-cuenta" hidden></p><div class="cp-mu" hidden></div><button type="button" class="enc-btn lleno cp-b">${t.b}</button><div class="cp-f" hidden></div><p class="cp-n">${t.n}</p></div>`;
}
const CARTA_CSS = `<style>div.carta-pres{padding-top:36px;padding-bottom:12px}.carta-pres>h3{display:flex;align-items:center;gap:8px;font-family:var(--serif,Georgia,serif);font-size:clamp(20px,2.6vw,24px);line-height:1.2;color:var(--tinta);margin:6px 0 10px;padding-bottom:5px}
.carta-pres>h3 .mano{color:#B8892B;flex:none}.carta-pres .cp-a{font-size:17px;line-height:1.55;margin:8px 0 14px}.carta-pres .cp-p{border:1.5px solid #B8892B;border-radius:12px;padding:10px 12px;margin:12px 0 0}
.carta-pres .cp-n{color:var(--gris,#5b6678);font-size:14px;margin:12px 0 0}.carta-pres .cp-cuenta{display:inline-block;font-weight:700;color:#0B1F3A;background:rgba(184,137,43,.16);border-left:4px solid #B8892B;border-radius:10px;padding:10px 14px;margin:0 0 14px}html[data-theme=dark] .carta-pres .cp-cuenta{color:#F3EBDD}
.carta-pres .cp-f{margin-top:14px;border:1px solid var(--linea,#e6dfcf);border-radius:16px;padding:16px}
.carta-pres label{display:block;font-weight:700;margin:12px 0 6px}.carta-pres textarea,.carta-pres input:not([type=checkbox]){width:100%;min-height:46px;font:inherit;font-size:16px;border-radius:12px;border:1.5px solid var(--linea,#e6dfcf);padding:10px 12px;background:transparent;color:inherit;box-sizing:border-box}
.carta-pres .cp-cn{display:flex;justify-content:space-between;gap:10px;font-size:14px;color:var(--gris,#5b6678);margin-top:6px}
.carta-pres .cp-g3{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,150px),1fr));gap:0 10px}
.carta-pres .cp-combo{position:relative}.carta-pres .cp-combo ul{position:absolute;z-index:20;left:0;right:0;top:100%;margin:4px 0 0;padding:4px;list-style:none;max-height:240px;overflow:auto;background:var(--fondo,#FBF8F1);border:1.5px solid #B8892B;border-radius:12px}
.carta-pres .cp-combo li{padding:10px;border-radius:8px;cursor:pointer}.carta-pres .cp-combo li:hover,.carta-pres .cp-combo li[aria-selected=true]{background:rgba(184,137,43,.18)}
.carta-pres .cp-chk{display:flex;gap:10px;align-items:flex-start;font-weight:500}.carta-pres .cp-chk input{width:22px;height:22px;flex:none;margin-top:2px;accent-color:#B8892B}
.carta-pres .cp-ejs{margin-top:12px;border:1px dashed #B8892B;border-radius:12px;padding:10px 12px}.carta-pres .cp-ejs p{font-family:var(--serif,Georgia,serif);margin:8px 0}
.carta-pres .cp-ejs span{display:inline-block;font:700 11px/1 sans-serif;color:#0B1F3A;background:#D8B565;border-radius:10px;padding:4px 8px;margin-right:8px}
.carta-pres .cp-tp{border:0;margin:0;padding:0}.carta-pres .cp-tp legend{font-weight:700;margin:4px 0 8px;padding:0}
.carta-pres .cp-tps{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,130px),1fr));gap:8px}
.carta-pres label.cp-tpo{margin:0;position:relative}.carta-pres .cp-tpo input{position:absolute;opacity:0;width:1px;height:1px}
.carta-pres .cp-tpo span{display:flex;align-items:center;justify-content:center;min-height:48px;border:1.5px solid #B8892B;border-radius:999px;padding:8px 18px;font-weight:600;cursor:pointer;text-align:center}
.carta-pres .cp-tpo input:checked+span{background:#B8892B;color:#fff}
.cp-tpo span{transition:background-color .15s,border-color .15s}
.cp-tpo:hover input:not(:checked)+span{background:rgba(201,161,74,.18)}
.cp-tpo:active input:not(:checked)+span{background:rgba(201,161,74,.34)}
.cp-tpo:hover input:checked+span,.cp-tpo:active input:checked+span{background:#A47A23}.carta-pres .cp-tpo input:focus-visible+span{outline:3px solid #0B1F3A;outline-offset:2px}
.carta-pres .cp-tg{display:inline-block;font:700 12px/1 sans-serif;color:#0B1F3A;background:#D8B565;border-radius:10px;padding:5px 9px;margin-bottom:8px}
.carta-pres .cp-st{margin:10px 0 0;font-weight:600}.carta-pres .cp-val{font-size:15px;background:rgba(184,137,43,.12);border-radius:12px;padding:10px 12px;margin:12px 0 0}.carta-pres .cp-fin{border:1.5px solid #B8892B;border-radius:12px;padding:12px;margin:0}
.carta-pres .cp-c1{border:1px solid var(--linea,#e6dfcf);border-left:4px solid #B8892B;border-radius:14px;padding:14px;margin:10px 0}.carta-pres .cp-c1 p{font-family:var(--serif,Georgia,serif);font-size:19px;margin:0 0 8px}
.enc-tsw{position:fixed;z-index:1300;left:50%;top:50%;transform:translate(-50%,40px);display:none}.enc-tsw.ver{display:block}
.encuestas .enc-ok{margin:8px 0 0;font-weight:600;color:#8a6418;min-height:1px}</style>`;


function encuestasRew(fecha) {
  let puesto = false;
  const html = encuestasHtml(fecha, "politica");
  return {
    cabeza: { element(e) { e.append(ENC_CSS + CARTA_CSS, { html: true }); } },
    antes: { element(e) { if (puesto) return; puesto = true; e.before(html, { html: true }); } },
    // regla 449: «Carta al Presidente» al cerrar la sección Política
    politica: { element(e) { e.onEndTag((t) => { t.before(cartaHtml(), { html: true }); }); } },
    // el script atiende a todos los bloques (Política y Turismo, que va dentro de la sección que agrega turismoRew)
    cuerpo: { element(e) { e.append(ENC_JS.replace("__TS_SITEKEY__", TURNSTILE_SITEKEY).replace("__MANO__", MANO_SVG).replace("__GOOGLE__", ENC_GOOGLE_ID)
      .replace("__CARTA_TX__", JSON.stringify(CARTA_TX).replace(/</g, "\\u003c"))
      , { html: true }); } },
  };
}


// ---------- Regla 449, 10:49 (Germán): las cartas en el Panel, con marcas para corregir el rótulo o retener el contenido ----------
// «me pones la fecha, quién es el usuario [...] el tipo de carta [...] el contenido, y [...] poder yo marcar un ticket y al lado yo te coloco el
// rotulado correcto [...] y si [...] el contenido me parece agresivo [...] otro ticket [...] tú le mandas una notificación a ese usuario [...] para
// que lo pueda editar, corregir, si es que desea que sea publicado».
const CARTA_ESTADOS = { recibida: "Recibida", falta_validacion: "Falta el pago de validación", publicada: "Publicada", observada: "Observada: esperando corrección", rechazada: "No se publica" };
function correoCarta({ nombre, elegido, correcto, inapropiado, nota, texto }) {
  const motivos = [];
  if (correcto) motivos.push(`La marcaste como «${CARTA_TIPN[elegido] || elegido}», pero por lo que escribes corresponde a «${CARTA_TIPN[correcto]}».`);
  if (inapropiado) motivos.push("Tiene expresiones que no podemos publicar, como calificativos o ataques personales. Te pedimos escribirla con un tono respetuoso.");
  if (nota) motivos.push(nota);
  const pasos = ["Entra a www.cofrad.es/edicion.", "Baja hasta «Carta al Presidente», al final de la sección Política, y toca «Escribir mi carta».",
    correcto ? `Elige «${CARTA_TIPN[correcto]}» y vuelve a escribir tu carta.` : "Escribe tu carta de nuevo con los cambios.", "Toca «Enviar mi carta». Reemplaza a la anterior y entra a la revisión de la semana."];
  const subject = "Tu carta al Presidente necesita un ajuste";
  const text = `Hola ${nombre}:\n\nGracias por escribir tu carta al Presidente. Antes de considerarla para publicación, revisa esto:\n\n${motivos.map((m) => "- " + m).join("\n")}\n\nTu carta:\n«${texto}»\n\nSi quieres que se considere, corrígela así:\n${pasos.map((x, i) => `${i + 1}. ${x}`).join("\n")}\n\nSi prefieres no cambiarla, no tienes que hacer nada.\n\nUn cordial saludo,\nEquipo Cofrade News\nwww.cofrad.es · ${CORREO_HOLA}`;
  const pp = (t) => `<p style="margin:0 0 14px">${t}</p>`;
  const html = `<div style="font:16px/1.6 Georgia,'Times New Roman',serif;color:#0B1F3A;max-width:560px;margin:0 auto;padding:8px 4px">`
    + `<p style="margin:0 0 18px;font:700 13px/1 Arial,sans-serif;letter-spacing:.14em;text-transform:uppercase;color:#9A7B2F">Cofrade News · Carta al Presidente</p>`
    + pp(`Hola ${esc(nombre)}:`) + pp("Gracias por escribir tu carta al Presidente. Antes de considerarla para publicación, revisa esto:")
    + `<ul style="margin:0 0 14px;padding-left:20px">${motivos.map((m) => `<li style="margin:0 0 6px">${esc(m)}</li>`).join("")}</ul>`
    + `<p style="margin:0 0 14px;padding:12px 14px;border-left:4px solid #C9A227;background:#FBF8F1">«${esc(texto)}»</p>`
    + pp("Si quieres que se considere, corrígela así:") + `<ol style="margin:0 0 14px;padding-left:20px">${pasos.map((x) => `<li style="margin:0 0 6px">${esc(x)}</li>`).join("")}</ol>`
    + `<p style="margin:0 0 18px"><a href="https://${DOMINIO}/edicion#cartaw" style="display:inline-block;background:#C9A227;color:#0B1F3A;font:700 16px/1 Arial,sans-serif;text-decoration:none;padding:14px 26px;border-radius:999px">Corregir mi carta</a></p>`
    + pp("Si prefieres no cambiarla, no tienes que hacer nada.")
    + `<p style="margin:22px 0 0">Un cordial saludo,<br><b>Equipo Cofrade News</b><br><a href="https://${DOMINIO}/" style="color:#0B1F3A">www.cofrad.es</a> · <a href="mailto:${CORREO_HOLA}" style="color:#0B1F3A">${CORREO_HOLA}</a></p></div>`;
  return { subject, text, html };
}
const CARTA_AVISOS = { marcada: "Marca guardada. La carta queda retenida.", avisada: "Marca guardada y correo enviado al lector para que la corrija.", corregida: "Rótulo corregido sin avisar al lector.",
  rechazada: "La carta quedó marcada como no publicable, sin avisar al lector.", "sin-correo": "Marca guardada, pero el correo no salió. Revisa el servicio de correo del sitio.",
  quitada: "Marcas quitadas: la carta vuelve a «Recibida».", pago: "Pago confirmado: la cuenta quedó validada y su carta entra a la revisión.", publicada: "Carta publicada: se ve en la edición.",
  retirada: "Carta retirada de la edición.", "error:nada": "No marcaste ninguna opción.", "error:tipo": "Elige el rótulo correcto en la lista.", "error:no-existe": "No encontré esa carta." };
async function seccionCartas(env, u) {
  const c = u.searchParams.get("ct"), aviso = c && CARTA_AVISOS[c] ? `<p class="aviso" role="status" style="color:${c.startsWith("error") || c === "sin-correo" ? "var(--rojo)" : "var(--verde)"};font-weight:600">${esc(CARTA_AVISOS[c])}</p>` : "";
  let filas = [];
  try {
    await cartaCols(env);
    filas = (await env.DB.prepare("SELECT k.*, a.pago_cod AS pago_cod FROM enc_cartas k LEFT JOIN enc_cuentas a ON a.id = k.cuenta ORDER BY k.creado DESC LIMIT 150").all()).results || [];
  } catch { /* sin tablas aún */ }
  const cuenta = (f) => filas.filter(f).length;
  const resumen = filas.length ? `<p class="sub">${filas.length} carta${filas.length === 1 ? "" : "s"} · ${CARTA_TIPOS.map((t) => `${CARTA_TIPN[t]}: ${cuenta((x) => (x.tipo_ok || x.tipo) === t)}`).join(" · ")} · Observadas: ${cuenta((x) => x.estado === "observada")} · Falta pago: ${cuenta((x) => x.estado === "falta_validacion")}</p>` : "";
  const opc = (sel) => CARTA_TIPOS.map((t) => `<option value="${t}"${t === sel ? " selected" : ""}>${CARTA_TIPN[t]}</option>`).join("");
  const boton = (id, acc, txt, extra = "") => `<form method="post" action="/panel/cartas" style="display:inline"><input type="hidden" name="id" value="${id}"><input type="hidden" name="accion" value="${acc}">${extra}<button class="btn linea" style="min-height:44px">${txt}</button></form>`;
  const item = (x) => {
    const marcas = [x.tipo_ok ? `Rótulo correcto: <b>${esc(CARTA_TIPN[x.tipo_ok] || x.tipo_ok)}</b>` : "", x.obs === "inapropiado" ? "<b>Contenido no apropiado</b>" : "", x.obs_nota ? `Nota: ${esc(x.obs_nota)}` : "", x.revisado ? `marcada el ${esc(horaCL(x.revisado))}` : ""].filter(Boolean);
    return `<article class="tarjeta carta-adm" style="margin:0 0 12px"><p class="m" style="margin:0 0 6px">${esc(horaCL(x.creado))} · <b>${esc(`${x.nombres} ${x.ap1} ${x.ap2}`)}</b> · ${esc(x.comuna)} · <a href="${esc(x.linkedin)}" target="_blank" rel="noopener nofollow">LinkedIn</a> ${x.li_ok ? "(coincide con el nombre ✓)" : "(<b>no coincide</b> con el nombre)"}${x.correo ? ` · ${esc(x.correo)}` : ""} · Estado: <b>${esc(CARTA_ESTADOS[x.estado] || x.estado)}</b></p>
<p style="margin:0 0 8px"><span class="ct-chip">${esc(CARTA_TIPN[x.tipo] || "Sin tipo")}</span> <span style="font-family:var(--serif,Georgia,serif);font-size:18px">«${esc(x.texto)}»</span></p>
${marcas.length ? `<p class="m" style="margin:0 0 8px;color:var(--rojo,#b3261e)">${marcas.join(" · ")}</p>` : ""}
<details><summary style="cursor:pointer;min-height:44px;display:flex;align-items:center;font-weight:700">Marcar una observación</summary>
<form method="post" action="/panel/cartas" class="ct-form"><input type="hidden" name="id" value="${x.id}"><input type="hidden" name="accion" value="marcar">
<label class="ct-l"><input type="checkbox" name="rotulo" value="si"> Rótulo incorrecto. El correcto es: <select name="tipo_ok"><option value="">Elige…</option>${opc(x.tipo_ok)}</select></label>
<label class="ct-l"><input type="checkbox" name="inapropiado" value="si"> Contenido agresivo o no apropiado para publicar</label>
<label class="ct-l" style="display:block">Nota para el lector (opcional, máximo 200 caracteres)<input name="nota" maxlength="200" style="width:100%;min-height:44px;margin-top:4px" placeholder="Ej.: evita nombrar a personas con apodos"></label>
<label class="ct-l"><input type="checkbox" name="avisar" value="si" checked> Avisar al lector por correo para que la corrija y la vuelva a enviar</label>
<button class="btn oro" style="min-height:48px">Guardar marca</button></form></details>
<p style="margin:8px 0 0;display:flex;gap:8px;flex-wrap:wrap">${x.estado !== "publicada" && x.estado !== "falta_validacion" ? boton(x.id, "publicar", "Publicar ahora") : ""}${x.estado === "publicada" ? boton(x.id, "retirar", "Retirar de la edición") : ""}${x.obs || x.tipo_ok || x.estado === "rechazada" ? boton(x.id, "quitar", "Quitar marcas") : ""}${x.estado === "falta_validacion" ? boton(x.id, "pago", `Pago recibido (código ${esc(x.pago_cod || "?")})`) : ""}</p></article>`;
  };
  return `<section id="cartas"><h3>Cartas al Presidente</h3>${aviso}
<p class="sub">Todas las cartas que llegan, la más nueva primero. Si el rótulo no calza con lo que dice la carta, o el contenido no es apropiado, abre «Marcar una observación». Con «Avisar al lector» marcado, la carta queda retenida y la persona recibe un correo para corregirla y reenviarla. Sin avisar: el rótulo se corrige solo y la carta sigue en carrera, o queda como «No se publica» si es inapropiada.</p>${resumen}
<style>.ct-chip{display:inline-block;font:700 12px/1 sans-serif;color:#0B1F3A;background:#D8B565;border-radius:10px;padding:5px 9px}.ct-form{display:grid;gap:10px;margin:8px 0 0}.ct-l{display:flex;gap:10px;align-items:center;flex-wrap:wrap;min-height:44px}.ct-l input[type=checkbox]{width:22px;height:22px;accent-color:#B8892B}.ct-l select{min-height:44px}</style>
${filas.length ? filas.map(item).join("") : `<p class="aviso">Todavía no llegan cartas.</p>`}</section>`;
}
async function accionCartas(req, env) {
  if (!ORIGEN_OK(req) || !(await esAdmin(req, env))) return new Response("No autorizado.", { status: 403 });
  const volver = (cod) => new Response(null, { status: 303, headers: { Location: `/panel?ct=${encodeURIComponent(cod)}#cartas`, "Cache-Control": "no-store" } });
  if (!env.DB) return volver("error:no-existe");
  const cuerpo = await leerCuerpo(req, 4000);
  if (cuerpo === null) return volver("error:nada");
  await cartaCols(env);
  const f = new URLSearchParams(cuerpo), acc = String(f.get("accion") || ""), id = Math.floor(Number(f.get("id") || 0)), ahora = new Date().toISOString();
  const k = await env.DB.prepare("SELECT * FROM enc_cartas WHERE id = ?").bind(id).first();
  if (!k) return volver("error:no-existe");
  const upd = (sql, ...b) => env.DB.prepare(sql).bind(...b).run();
  if (acc === "publicar") { await upd("UPDATE enc_cartas SET estado = 'publicada', revisado = ? WHERE id = ?", ahora, id); return volver("publicada"); }
  if (acc === "retirar") { await upd("UPDATE enc_cartas SET estado = 'recibida', revisado = ? WHERE id = ?", ahora, id); return volver("retirada"); }
  if (acc === "quitar") { await upd("UPDATE enc_cartas SET tipo_ok = NULL, obs = NULL, obs_nota = NULL, estado = 'recibida', revisado = ? WHERE id = ?", ahora, id); return volver("quitada"); }
  if (acc === "pago") {
    await upd("UPDATE enc_cuentas SET validada = ? WHERE id = ?", ahora, k.cuenta);
    await upd("UPDATE enc_cartas SET estado = 'recibida' WHERE cuenta = ? AND estado = 'falta_validacion'", k.cuenta);
    return volver("pago");
  }
  if (acc !== "marcar") return volver("error:nada");
  const rotulo = f.get("rotulo") === "si", inap = f.get("inapropiado") === "si", avisar = f.get("avisar") === "si";
  const nota = String(f.get("nota") || "").replace(/\s+/g, " ").trim().slice(0, 200), tipoOk = String(f.get("tipo_ok") || "");
  if (!rotulo && !inap) return volver("error:nada");
  if (rotulo && !CARTA_TIPOS.includes(tipoOk)) return volver("error:tipo");
  const correcto = rotulo && tipoOk !== k.tipo ? tipoOk : "";
  if (!avisar) {
    // Sin aviso: el rótulo se corrige y la carta sigue en carrera; si es inapropiada, no se publica.
    await upd("UPDATE enc_cartas SET tipo = COALESCE(?, tipo), tipo_ok = ?, obs = ?, obs_nota = ?, estado = ?, revisado = ? WHERE id = ?",
      correcto || null, correcto || null, inap ? "inapropiado" : null, nota || null, inap ? "rechazada" : (k.estado === "observada" ? "recibida" : k.estado), ahora, id);
    return volver(inap ? "rechazada" : "corregida");
  }
  await upd("UPDATE enc_cartas SET tipo_ok = ?, obs = ?, obs_nota = ?, estado = 'observada', revisado = ? WHERE id = ?", correcto || null, inap ? "inapropiado" : null, nota || null, ahora, id);
  if (!k.correo) return volver("sin-correo");
  let ok = false;
  try { ok = await enviarCorreo(env, { to: k.correo, ...correoCarta({ nombre: String(k.nombres).split(" ")[0], elegido: k.tipo, correcto, inapropiado: inap, nota, texto: k.texto }) }); } catch { ok = false; }
  return volver(ok ? "avisada" : "sin-correo");
}


// ---------- 20-12-2026 12:51 (Germán): la misma carta de invitación a cada suscriptor nuevo ----------
// «tenla siempre estandarizada para enviársela a todos los nuevos usuarios [...] una vez que se incorpore [...] deja una cantidad de horas de
// holgura [...] 4 horas o 6 horas [...] personalizando el nombre del usuario [...] y [...] las encuestas, lo que va a ir cambiando semana a semana».
// Sale 5 horas después de que la persona confirma su correo, entre 9:00 y 21:00 de Chile (si confirmó de noche, le llega a la mañana siguiente).
// Los 95 suscriptores de antes del 20-12-2026 12:50 ya la recibieron por Kit y no se repite. Una sola vez por persona (lectores.invitado).
const INVITA_DESDE = "2026-12-20T15:50:00.000Z", INVITA_HORAS = 5;
const INVITA_COMPARTIR = "Los cambios llegan cuando la gente habla. En Cofrade News puedes votar gratis en las encuestas de la semana y escribirle una carta al Presidente. "
  + "Una voz sola se pierde; miles de voces juntas se escuchan, y las autoridades las acogen. Participa, vota y compártelo tú también: https://www.cofrad.es/edicion";
let INVITA_HECHO = "";
function correoInvitacion(nombre, fechaHoy) {
  const sem = encSemana(fechaHoy), pol = encJuego(sem, "politica"), tur = encJuego(sem, "turismo");
  const cierre = new Date(Date.parse(sem + "T12:00:00Z") + 6 * 86400000);
  const MES = ["enero", "febrero", "marzo", "abril", "mayo", "junio", "julio", "agosto", "septiembre", "octubre", "noviembre", "diciembre"];
  const cierreTx = `domingo ${cierre.getUTCDate()} de ${MES[cierre.getUTCMonth()]} a las 23:59`;
  const preg = (j) => j.map((q) => (q.p && (q.p.es || q.p)) || "").filter(Boolean);
  const wa = "https://wa.me/?text=" + encodeURIComponent(INVITA_COMPARTIR);
  const mail = "mailto:?subject=" + encodeURIComponent("Tu voz cuenta: vota y escríbele al Presidente") + "&body=" + encodeURIComponent(INVITA_COMPARTIR);
  const hola = nombre ? `Hola ${nombre}:` : "Hola:";
  const subject = "Tu voz cuenta: vota en las encuestas y escríbele al Presidente";
  const P = (t) => `<p style="margin:0 0 16px">${t}</p>`;
  const B = (url, t, fondo = "#C9A227") => `<a href="${esc(url)}" style="display:inline-block;box-sizing:border-box;width:230px;max-width:100%;text-align:center;background:${fondo};color:#0B1F3A;font:700 16px/1 Arial,sans-serif;text-decoration:none;padding:15px 10px;border-radius:999px;margin:0 8px 10px 0">${t}</a>`;
  const item = (n, tit, txt, lista, url, cta) => `<div style="border:1px solid #E6DFCF;border-left:4px solid #C9A227;border-radius:14px;padding:16px 18px;margin:0 0 14px">`
    + `<p style="margin:0 0 6px;font:700 12px/1 Arial,sans-serif;letter-spacing:.12em;color:#9A7B2F">${n}</p><p style="margin:0 0 8px;font:700 20px/1.3 Georgia,serif;color:#0B1F3A">${tit}</p><p style="margin:0 0 10px">${txt}</p>`
    + (lista.length ? `<ul style="margin:0 0 12px;padding-left:20px">${lista.map((x) => `<li style="margin:0 0 6px">${esc(x)}</li>`).join("")}</ul>` : "")
    + `<a href="${url}" style="font:700 15px Arial,sans-serif;color:#0B1F3A">${cta} →</a></div>`;
  const html = `<div style="font:17px/1.6 Georgia,'Times New Roman',serif;color:#0B1F3A;max-width:580px;margin:0 auto;padding:8px 4px">`
    + `<p style="margin:0 0 18px;font:700 13px/1 Arial,sans-serif;letter-spacing:.14em;text-transform:uppercase;color:#9A7B2F">Cofrade News · Bienvenida</p>`
    + P(esc(hola)) + P("Gracias por sumarte a Cofrade News. Además del resumen de cada mañana, tienes tres espacios para que tu opinión no se quede en la sobremesa: llegue lejos y se cuente.")
    + item("1 · EN POLÍTICA", "Encuestas de la semana", "Las preguntas de esta semana:", preg(pol), `https://${DOMINIO}/edicion#encw`, "Votar ahora")
    + item("2 · EN TURISMO", "Encuestas de turismo", "Las preguntas de esta semana:", preg(tur), `https://${DOMINIO}/edicion#enctur`, "Votar en turismo")
    + item("3 · AL FINAL DE POLÍTICA", "Carta al Presidente", "En 200 caracteres le dices directamente lo que piensas: una sugerencia, un reclamo, un comentario o una felicitación. Cada lunes publicamos las cartas más destacadas, con el nombre, la comuna y el perfil de LinkedIn de quien la escribe.", [], `https://${DOMINIO}/edicion#cartaw`, "Escribir mi carta")
    + P(`Las encuestas de esta semana están abiertas hasta el <b>${cierreTx}</b>, y cada lunes cambian las preguntas. Para que cada persona vote una sola vez, entras con tu cuenta de Google. Usa la misma cuenta de Google del correo donde recibes Cofrade News.`)
    + `<div style="background:#0B1F3A;color:#F3EBDD;border-radius:16px;padding:22px 22px 12px;margin:22px 0"><p style="margin:0 0 12px;font:700 22px/1.3 Georgia,serif;color:#E2BE6A">Los cambios llegan cuando la gente habla</p>`
    + `<p style="margin:0 0 14px;color:#FFFFFF">Un país no mejora solo. Mejora cuando sus personas opinan, votan y lo dicen en voz alta. Una opinión aislada se pierde en el ruido; miles de opiniones juntas se notan, y las autoridades las escuchan.</p>`
    + `<p style="margin:0 0 14px;color:#FFFFFF">Por eso te pedimos dos cosas: <b style="color:#FFFFFF">participa</b>, y <b style="color:#FFFFFF">comparte este correo</b> con tu familia, tus amigos y tus grupos de WhatsApp. Cada persona que se suma hace más fuerte la voz de todos, y así las mejoras para la sociedad llegan más temprano que tarde.</p>`
    + `<p style="margin:0 0 10px">${B(wa, "Compartir por WhatsApp")}${B(mail, "Compartir por correo", "#F3EBDD")}</p>`
    + `<p style="margin:0 0 12px;font:14px/1.5 Arial,sans-serif;color:#C9D3E3">El mensaje que se comparte dice: «${esc(INVITA_COMPARTIR.replace("https://www.cofrad.es/edicion", "www.cofrad.es/edicion"))}»</p></div>`
    + P("Gracias por ser parte de Cofrade News.")
    + `<p style="margin:22px 0 0">Un cordial saludo,<br><b>Equipo Cofrade News</b><br><a href="https://${DOMINIO}/" style="color:#0B1F3A">www.cofrad.es</a> · <a href="mailto:${CORREO_HOLA}" style="color:#0B1F3A">${CORREO_HOLA}</a></p>`
    + `<p style="margin:18px 0 0;font:13px/1.5 Arial,sans-serif;color:#5A6577">Es un correo único de bienvenida. Cofrade News no es un canal oficial de la Presidencia de la República.</p></div>`;
  const text = `${hola}\n\nGracias por sumarte a Cofrade News. Tienes tres espacios para que tu opinión se cuente:\n\n1. Encuestas de la semana (Política):\n${preg(pol).map((x) => "- " + x).join("\n")}\n\n2. Encuestas de turismo:\n${preg(tur).map((x) => "- " + x).join("\n")}\n\n3. Carta al Presidente: 200 caracteres, sugerencia, reclamo, comentario o felicitación. Cada lunes publicamos las más destacadas, con el nombre, la comuna y el perfil de LinkedIn de quien la escribe.\n\nAbiertas hasta el ${cierreTx}: https://${DOMINIO}/edicion\n\nLos cambios llegan cuando la gente habla. Participa y comparte: ${wa}\n\nUn cordial saludo,\nEquipo Cofrade News\nwww.cofrad.es · ${CORREO_HOLA}`;
  return { subject, text, html };
}
async function nombreKit(env, email) {   // el nombre que la persona dejó en Kit, si lo dejó
  if (!env.KIT_API_KEY) return "";
  try {
    const r = await fetch("https://api.kit.com/v4/subscribers?email_address=" + encodeURIComponent(email), { headers: { "X-Kit-Api-Key": env.KIT_API_KEY, Accept: "application/json" } });
    if (!r.ok) return "";
    const n = String((((await r.json()).subscribers || [])[0] || {}).first_name || "").trim().split(/\s+/)[0] || "";
    return /^[A-Za-zÁÉÍÓÚÜÑáéíóúüñ'-]{2,30}$/.test(n) ? n[0].toUpperCase() + n.slice(1).toLowerCase() : "";
  } catch { return ""; }
}
async function lectInvitar(env, ctx, ahora = Date.now()) {
  try {
    if (!env.DB || !hayCorreo(env)) return "sin correo";
    const h = horaDeChile(ahora);
    if (h < 9 || h > 21) return "fuera de horario";
    const clave = fechaChile(new Date(ahora)) + "T" + String(h).padStart(2, "0") + ":" + String(Math.floor(new Date(ahora).getUTCMinutes() / 20));
    if (INVITA_HECHO === clave) return "ya revisado";
    INVITA_HECHO = clave;
    const r = await env.DB.prepare("INSERT INTO config (clave, valor) VALUES ('lect_invitar', ?1) ON CONFLICT(clave) DO UPDATE SET valor = excluded.valor WHERE config.valor < ?1").bind(clave).run();
    if (!r || !r.meta || r.meta.changes !== 1) return "ya revisado";
    await lectTabla(env);
    try { await env.DB.prepare("ALTER TABLE lectores ADD COLUMN invitado TEXT").run(); } catch { /* ya existe */ }
    const lim = new Date(ahora - INVITA_HORAS * 3600000).toISOString();
    const L = (await env.DB.prepare("SELECT email FROM lectores WHERE confirmado IS NOT NULL AND invitado IS NULL AND confirmado > ? AND confirmado <= ? ORDER BY confirmado LIMIT 10").bind(INVITA_DESDE, lim).all()).results || [];
    let n = 0;
    for (const x of L) {
      const t = await env.DB.prepare("UPDATE lectores SET invitado = ? WHERE email = ? AND invitado IS NULL").bind("enviando:" + new Date().toISOString(), x.email).run();
      if (!t || !t.meta || t.meta.changes !== 1) continue;
      const ok = await enviarCorreo(env, { to: x.email, ...correoInvitacion(await nombreKit(env, x.email), fechaChile(new Date(ahora))) }).catch(() => false);
      await env.DB.prepare("UPDATE lectores SET invitado = ? WHERE email = ?").bind((ok ? "" : "falló:") + new Date().toISOString(), x.email).run();
      if (ok) n++;
    }
    return n;
  } catch { return "error"; }
}
