// Buscador y probador de radios de noticias (01-12-2026, Germán: «Verifica si de los países que ya tenemos incluidos en las Radios
// encuentras más Diales de radios para incorporar en cada país (y en especial todos aquellos países que son de gran tamaño, para
// cubrir la totalidad del territorio)»). Corre en GitHub (conexión normal y Google Chrome real): no cambia el sitio.
// 1) Candidatas: directorio público Radio Browser (api.radio-browser.info), solo radios con etiqueta de noticias o conversación.
// 2) Oficial: la señal sale de un proveedor que las radios contratan (lista PROV) o su dirección aparece en el HTML del sitio oficial
//    de la radio (respetando su robots.txt). Nada de agregadores ni retransmisiones de terceros.
// 3) Suena: Chrome la reproduce (silenciada) dos veces por separado. Resultado en sonda-radios/resultado.json (rama «sonda-radios»).
import { readFileSync, writeFileSync, mkdirSync } from "node:fs";
import { chromium } from "playwright";

const UA = "CofradeNews/1.0 (boletin gratuito; github.com/germanperey/cofrade-datos)";
const src = readFileSync(new URL("../sitio/modulos/radios.js", import.meta.url), "utf8");
const { RADIOS, RADIOS_MUNDO } = new Function("esc", src + ";return { RADIOS, RADIOS_MUNDO };")((x) => String(x));
const ya = new Set([...RADIOS.map((r) => r.stream), ...RADIOS_MUNDO.flatMap(([, , rs]) => rs.map((r) => r[2]))].filter(Boolean).map((u) => u.replace(/^https?:\/\//, "").replace(/\/$/, "").toLowerCase()));
const PAISES = { CL: "Chile", AR: "Argentina", BR: "Brasil", CO: "Colombia", MX: "México", PY: "Paraguay", PE: "Perú", UY: "Uruguay", ES: "España", US: "Estados Unidos", CA: "Canadá", GB: "Reino Unido", FR: "Francia", DE: "Alemania" };
const TAGS = ["news", "noticias", "talk", "news talk", "informacion", "información", "noticias y deportes", "jornalismo", "noticias e esportes", "notícias", "nachrichten", "information", "info", "public radio", "npr", "talk radio", "actualidad", "periodismo"];
const PROV = /(^|\.)(streamtheworld\.com|revma\.ihrhls\.com|amperwave\.net|streamguys1\.com|dps\.live|leanstream\.co|mdstrm\.com|radiofrance\.fr|bbcmedia\.co\.uk|rndfnk\.com|infomaniak\.ch|sslstream\.dlf\.de|akacast\.akamaistream\.net|cdnstream1\.com|publicradio\.org|audiocdn\.com|tritondigital\.com|abacast\.net|ice\.audionow\.com)$/i;
const API = "https://de1.api.radio-browser.info/json/stations/search";
const espera = (ms) => new Promise((r) => setTimeout(r, ms));
async function get(u, ms = 20000) {
  const r = await fetch(u, { headers: { "User-Agent": UA }, signal: AbortSignal.timeout(ms) });
  return { ok: r.ok, status: r.status, text: await r.text() };
}
const robots = {};
async function permite(u) {
  const { origin, pathname } = new URL(u);
  if (!(origin in robots)) {
    try { const r = await get(origin + "/robots.txt", 12000); robots[origin] = r.status === 200 ? r.text : (r.status >= 500 ? null : ""); } catch { robots[origin] = null; }
  }
  const t = robots[origin];
  if (t === null) return false;
  let aplica = false, dis = [], al = [];
  for (const l of t.split(/\r?\n/)) {
    const m = l.match(/^\s*(user-agent|disallow|allow)\s*:\s*(.*?)\s*$/i); if (!m) continue;
    const k = m[1].toLowerCase(), v = m[2];
    if (k === "user-agent") aplica = v === "*" || /cofrade/i.test(v); else if (aplica && v) (k === "disallow" ? dis : al).push(v);
  }
  const larga = (L) => Math.max(-1, ...L.filter((p) => pathname.startsWith(p.replace(/\*.*$/, ""))).map((p) => p.length));
  return larga(al) >= larga(dis);
}
async function oficialEnSitio(c) {
  if (!/^https?:\/\//.test(c.homepage || "")) return "";
  const claves = [c.url, c.url_resolved].filter(Boolean).map((u) => u.replace(/^https?:\/\//, "").replace(/[?#].*$/, "").replace(/\/$/, ""));
  const host = new URL(c.url_resolved).host;
  const pags = [c.homepage];
  try {
    if (!(await permite(c.homepage))) return "";
    const h = (await get(c.homepage)).text;
    for (const m of h.matchAll(/href="([^"#]+)"/g)) {
      try { const u = new URL(m[1], c.homepage); if (u.host === new URL(c.homepage).host && /vivo|live|player|escuch|ao-vivo|listen|direct|stream|radio/i.test(u.pathname) && pags.length < 4 && !pags.includes(u.href)) pags.push(u.href); } catch {}
    }
    for (const p of pags) {
      if (p !== c.homepage && !(await permite(p))) continue;
      const t = p === c.homepage ? h : (await get(p).catch(() => ({ text: "" }))).text;
      if (claves.some((k) => t.includes(k)) || (t.includes(host) && !/radio-browser|zeno\.fm|onlineradiobox|tunein|radio\.garden/i.test(host))) return p;
    }
  } catch {}
  return "";
}
mkdirSync("sonda-radios", { recursive: true });
// 01-12-2026: modo «probar»: si existe herramientas/radios_probar.json (lista [{id, url}]), solo prueba esas señales (dos veces, por
// separado) y deja sonda-radios/probar.json. Sirve para confirmar la lista exacta antes de sumarla al sitio.
let PROBAR = null;
try { PROBAR = JSON.parse(readFileSync(new URL("./radios_probar.json", import.meta.url), "utf8")); } catch {}
if (PROBAR) {
  const nav0 = await chromium.launch({ channel: "chrome", args: ["--autoplay-policy=no-user-gesture-required"] });
  const una = async (us) => { const out = {}; for (let i = 0; i < us.length; i += 25) { const pg = await nav0.newPage(); await pg.setContent("<html><body></body></html>");
    Object.assign(out, await pg.evaluate(async (L) => { const res = {}; await Promise.all(L.map((u) => new Promise((ok) => { const a = new Audio(); a.muted = true; let fin = false;
      const t = setTimeout(() => { if (!fin) { fin = true; res[u] = "sin respuesta"; a.src = ""; ok(); } }, 24000);
      a.addEventListener("playing", () => { if (!fin) { fin = true; res[u] = "SUENA"; clearTimeout(t); a.pause(); a.src = ""; ok(); } });
      a.addEventListener("error", () => { if (!fin) { fin = true; res[u] = "error " + (a.error && a.error.code); clearTimeout(t); ok(); } });
      a.src = u; a.play().catch(() => {}); }))); return res; }, us.slice(i, i + 25))); await pg.close(); } return out; };
  const us = PROBAR.map((x) => x.url), a1 = await una(us); await espera(8000); const a2 = await una(us); await nav0.close();
  const r = PROBAR.map((x) => ({ ...x, prueba1: a1[x.url], prueba2: a2[x.url], suena: a1[x.url] === "SUENA" && a2[x.url] === "SUENA" }));
  writeFileSync("sonda-radios/probar.json", JSON.stringify({ fecha: new Date().toISOString(), suenan: r.filter((x) => x.suena).length, total: r.length, radios: r }, null, 1));
  for (const x of r) console.log(x.suena ? "SUENA " : "FALLA ", x.id, x.prueba1, x.prueba2);
  process.exit(0);
}
const cand = [];
for (const [cc, pais] of Object.entries(PAISES)) {
  const vistos = new Set();
  for (const tag of TAGS) {
    try {
      const j = JSON.parse((await get(`${API}?countrycode=${cc}&tag=${encodeURIComponent(tag)}&hidebroken=true&order=clickcount&reverse=true&limit=60`)).text);
      for (const s of j) {
        const u = String(s.url_resolved || "");
        const k = u.replace(/^https?:\/\//, "").replace(/\/$/, "").toLowerCase();
        if (!u.startsWith("https://") || s.hls || /\.m3u8|\.pls|\.m3u(\?|$)/i.test(u) || vistos.has(k) || ya.has(k)) continue;
        vistos.add(k);
        cand.push({ pais, cc, nombre: s.name.trim(), url: s.url, url_resolved: u, homepage: s.homepage, estado: s.state, tags: s.tags, codec: s.codec, bitrate: s.bitrate, votos: s.votes, clics: s.clickcount, uuid: s.stationuuid });
      }
    } catch (e) { console.log("búsqueda", cc, tag, String(e).slice(0, 80)); }
    await espera(250);
  }
  console.log(pais, "candidatas", cand.filter((c) => c.cc === cc).length);
  const mias = cand.filter((c) => c.cc === cc).sort((a, b) => b.clics - a.clics), otras = cand.filter((c) => c.cc !== cc);
  cand.length = 0; cand.push(...otras, ...mias);
}
// 01-12-2026: la primera corrida revisó cientos de sitios uno por uno y no alcanzó en 45 minutos. Ahora: las 40 más escuchadas de cada
// país y 12 sitios revisados a la vez (cada sitio con su propio tiempo máximo).
const porPais = {};
const top = cand.filter((c) => (porPais[c.cc] = (porPais[c.cc] || 0) + 1) <= 40 || PROV.test(new URL(c.url_resolved).host));
cand.length = 0; cand.push(...top);
async function revisar(c) {
  const h = new URL(c.url_resolved).host;
  c.oficial = PROV.test(h) ? "proveedor " + h.split(".").slice(-2).join(".") : "";
  if (!c.oficial) { const p = await Promise.race([oficialEnSitio(c), espera(45000).then(() => "")]); if (p) c.oficial = "sitio " + p; }
}
for (let i = 0; i < cand.length; i += 12) await Promise.all(cand.slice(i, i + 12).map(revisar));
const ofi = cand.filter((c) => c.oficial);
console.log("candidatas", cand.length, "oficiales", ofi.length);
const nav = await chromium.launch({ channel: "chrome", args: ["--autoplay-policy=no-user-gesture-required"] });
async function probar(lista) {
  const out = {};
  for (let i = 0; i < lista.length; i += 25) {
    const lote = lista.slice(i, i + 25), pg = await nav.newPage();
    await pg.setContent("<html><body></body></html>");
    const r = await pg.evaluate(async (us) => {
      const res = {};
      await Promise.all(us.map((u) => new Promise((ok) => {
        const a = new Audio(); a.muted = true; a.preload = "auto"; let fin = false;
        const t = setTimeout(() => { if (!fin) { fin = true; res[u] = "sin respuesta"; a.src = ""; ok(); } }, 24000);
        a.addEventListener("playing", () => { if (!fin) { fin = true; res[u] = "SUENA"; clearTimeout(t); a.pause(); a.src = ""; ok(); } });
        a.addEventListener("error", () => { if (!fin) { fin = true; res[u] = "error " + (a.error && a.error.code); clearTimeout(t); ok(); } });
        a.src = u; a.play().catch(() => {});
      })));
      return res;
    }, lote.map((c) => c.url_resolved));
    Object.assign(out, r); await pg.close();
  }
  return out;
}
const r1 = await probar(ofi);
const fallas = ofi.filter((c) => r1[c.url_resolved] !== "SUENA");
await espera(5000);
const r2 = await probar(ofi.filter((c) => r1[c.url_resolved] === "SUENA").concat(fallas));
await nav.close();
for (const c of ofi) { c.prueba1 = r1[c.url_resolved]; c.prueba2 = r2[c.url_resolved]; c.suena = c.prueba1 === "SUENA" && c.prueba2 === "SUENA"; }
const ok = ofi.filter((c) => c.suena).sort((a, b) => a.pais.localeCompare(b.pais) || String(a.estado).localeCompare(String(b.estado)) || b.clics - a.clics);
writeFileSync("sonda-radios/resultado.json", JSON.stringify({ fecha: new Date().toISOString(), candidatas: cand.length, oficiales: ofi.length, suenan: ok.length, radios: ok, no_suenan: ofi.filter((c) => !c.suena), no_oficiales: cand.filter((c) => !c.oficial).map(({ pais, nombre, url_resolved, homepage, estado }) => ({ pais, nombre, url_resolved, homepage, estado })) }, null, 1));
for (const p of Object.values(PAISES)) console.log(p, "suenan:", ok.filter((c) => c.pais === p).map((c) => `${c.nombre} [${c.estado || "-"}]`).join(" | "));
