// Regla 289: si D1 rechaza (tope diario), el Panel usa la copia de respaldo en vez de quedar en blanco.
import fs from "fs";
const src = fs.readFileSync("sitio/modulos/tablero.js", "utf8");
const mal = [];
for (const x of ["panelRespaldoGuardar", "panelRespaldoLeer", "max-age=259200", "R.respaldo", "última copia guardada"]) if (!src.includes(x)) mal.push(x);
// prueba funcional: se extraen las funciones de memoria y se corre envPanel con una base falsa que primero responde y después rechaza
const tomar = (ini, fin) => { const i = src.indexOf(ini); const j = src.indexOf(fin, i); return src.slice(i, j); };
const store = new Map();
globalThis.caches = { default: { async match(r) { const v = store.get(r.url); return v ? new Response(v) : undefined; }, async put(r, res) { store.set(r.url, await res.text()); } } };
const codigo = tomar("const PANEL_MEMO_TABLAS", "\n// Regla 285: dos índices");
let falla = false;
const st = (sql) => { const o = { bind: () => o, all: async () => { if (falla) throw new Error("D1_ERROR: exceeded D1's free tier daily row read limit (7500)"); return { results: [{ fecha: "2026-12-13", u: 42 }], meta: { rows_read: 10 } }; }, run: async () => ({}) }; return o; };
const DB = { prepare: st, batch: async (l) => Promise.all(l.map((x) => x.all())) };
let env;
try {
  const f = new Function("env", "ctx", codigo + "\nreturn { envPanel, get usado() { return PANEL_RESPALDO_USADO; }, RAM: PANEL_MEMO_RAM };");
  const m = f();
  const prom = []; const ctx = { waitUntil(p) { prom.push(p); } };
  env = m.envPanel({ DB }, ctx, false);
  const q = "SELECT fecha, COUNT(DISTINCT visitante) AS u FROM visitas WHERE fecha >= ? GROUP BY fecha";
  const r1 = await env.DB.prepare(q).bind("2026-12-01").all();
  await Promise.all(prom); await new Promise((r) => setTimeout(r, 20)); await Promise.all(prom);
  falla = true; m.RAM.clear(); for (const k of [...store.keys()]) if (!k.endsWith("-r")) store.delete(k);
  const r2 = await env.DB.prepare(q).bind("2026-12-01").all();
  if (!(r2.results && r2.results[0] && r2.results[0].u === 42 && r2.meta.respaldo)) mal.push("sin respaldo con D1 caída");
  if (!m.usado) mal.push("no marca la hora del respaldo");
  let tiro = false; try { await env.DB.prepare(q).bind("2027-01-01").all(); } catch { tiro = true; }
  if (!tiro) mal.push("sin respaldo debe seguir fallando");
} catch (e) { mal.push("funcional: " + e.message); }
if (mal.length) { console.log("MAL", mal.join(" | ")); process.exit(1); } else console.log("OK 289");
