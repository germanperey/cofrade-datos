// Regla 413 (18-12-2026, Germán: «El reloj de Github ya ha fallado varias veces sin iniciarse, favor corregir urgente»).
// El reloj de GitHub corre los horarios cuando puede: el 18-12 hubo 19 partidas por horario en todo el día, de cientos previstas.
// El reloj de Cloudflare del Worker (cron */5, regla 330) sí es puntual. Ahora ese mismo reloj es el reloj principal de todos los
// flujos con horario: cada 5 minutos mira qué flujo debió partir hace entre 3 y 8 minutos y, si GitHub no lo partió, lo pide él.
// Los horarios salen de los «cron:» de cada .github/workflows/*.yml al construir el sitio (construir.py), así nunca quedan desfasados.
// El reloj de GitHub queda de respaldo, y el reloj de respaldo del Agente reparador (20 minutos) también.
const HORARIOS_GH = __HORARIOS_GH__;   // { "archivo.yml": ["m h dom mes dow", ...] }
const RELOJ_GH_FUERA = new Set(["alertas.yml"]);   // alertas ya lo pide el mismo reloj cada 5 minutos

function _relojCampo(txt, lo, hi) {
  const vals = new Set();
  for (let parte of String(txt).split(",")) {
    let paso = 1;
    if (parte.includes("/")) { const [a, p] = parte.split("/"); parte = a; paso = Number(p) || 1; }
    let a, b;
    if (parte === "*") { a = lo; b = hi; }
    else if (parte.includes("-")) { [a, b] = parte.split("-").map(Number); }
    else { a = b = Number(parte); }
    if (!Number.isFinite(a) || !Number.isFinite(b)) continue;
    for (let v = a; v <= b; v += paso) vals.add(v);
  }
  return vals;
}

// Pasa el cron por el minuto t (Date UTC, segundos en 0)
function relojCronCalza(cron, t) {
  const f = String(cron).trim().split(/\s+/);
  if (f.length !== 5 || f[2] !== "*" || f[3] !== "*") return false;
  return _relojCampo(f[0], 0, 59).has(t.getUTCMinutes()) && _relojCampo(f[1], 0, 23).has(t.getUTCHours())
    && (f[4] === "*" || _relojCampo(f[4], 0, 6).has(t.getUTCDay()));
}

// Flujos que debieron partir en la ventana (ahora-8 min, ahora-3 min] → [{archivo, previsto(Date)}]
function relojPendientes(ahoraMs, horarios = HORARIOS_GH) {
  const base = Math.floor(ahoraMs / 60000) * 60000, res = [];
  for (const [archivo, crons] of Object.entries(horarios || {})) {
    if (RELOJ_GH_FUERA.has(archivo)) continue;
    for (let k = 3; k < 8; k++) {
      const t = new Date(base - k * 60000);
      if ((crons || []).some((c) => relojCronCalza(c, t))) { res.push({ archivo, previsto: t }); break; }
    }
  }
  return res;
}

async function relojGitHub(env, ahoraMs = Date.now()) {
  const pend = relojPendientes(ahoraMs);
  if (!pend.length || !env.GITHUB_DISPATCH) return [];
  const desde = new Date(Math.min(...pend.map((p) => p.previsto.getTime())) - 2 * 60000).toISOString().slice(0, 19) + "Z";
  let runs = null;
  try {
    const r = await fetch(`https://api.github.com/repos/germanperey/cofrade-datos/actions/runs?per_page=100&created=%3E%3D${desde}`, {
      headers: { Authorization: `Bearer ${env.GITHUB_DISPATCH}`, Accept: "application/vnd.github+json", "X-GitHub-Api-Version": "2022-11-28", "User-Agent": "cofrade-news-web" } });
    if (r.ok) runs = ((await r.json()) || {}).workflow_runs || [];
  } catch (e) { runs = null; }
  const hechos = [];
  for (const p of pend) {
    // Si GitHub (o un push, o el reparador) ya lo partió desde 2 minutos antes de su hora, no se pide otra vez. Una corrida «skipped»
    // (un workflow_run que no hizo nada, como las del reparador cada vez que termina otro flujo sin falla) no cuenta como partida.
    const ya = runs && runs.some((c) => String(c.path || "").endsWith("/" + p.archivo) && c.conclusion !== "skipped" && Date.parse(c.created_at) >= p.previsto.getTime() - 2 * 60000);
    if (ya) continue;
    const r = await pedirFlujo(env, p.archivo).catch((e) => "error " + (e && e.message));
    if (r !== "204") await banderaMarcar(env, "Reloj: horarios de GitHub", `${p.archivo}: GitHub respondió ${r}`);
    hechos.push(p.archivo + ":" + r);
  }
  return hechos;
}
