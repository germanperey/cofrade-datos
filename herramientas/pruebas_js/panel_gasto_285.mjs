// Prueba de la regla 285 (tope de gasto del Panel, días cerrados 24 h e índices). Uso: node panel_gasto_285.mjs sitio/modulos/tablero.js
import fs from "node:fs";
const src = fs.readFileSync(process.argv[2], "utf8");
const ini = src.indexOf("const PANEL_MEMO_TABLAS"), fin = src.indexOf("\nasync function panel(req, env, ctx)");
const almacen = new Map(), edad = new Map();
globalThis.caches = { default: {
  async match(req) { const v = almacen.get(req.url); return v ? new Response(v) : undefined; },
  async put(req, res) { if (!req.url.endsWith("-r")) edad.set(req.url, res.headers.get("Cache-Control")); /* regla 289: el respaldo de 3 días no cuenta */ almacen.set(req.url, await res.text()); } } };
const M = new Function(src.slice(ini, fin) + "\nreturn { envPanel, PANEL_MEMO_RAM, PANEL_GASTO, panelSoloPasado, panelMemoSeg, panelIndices, panelHoyChile };")();
const tablaMemo = new Map(), creados = [];
let lecturas = 0;
const st = (sql, b = []) => ({ bind: (...x) => st(sql, x),
  async first() { if (/panel_memo/.test(sql)) { const f = tablaMemo.get(b[0]); return f ? { vence: f[0], valor: f[1] } : null; } lecturas++; return { n: 1 }; },
  async run() { if (/^CREATE INDEX/.test(sql)) creados.push(sql);
    if (/^INSERT INTO panel_memo/.test(sql)) { const prev = tablaMemo.get(b[0]); tablaMemo.set(b[0], [b[1], /gasto:/.test(b[0]) && prev ? String(Number(prev[1]) + b[3]) : b[2]]); }
    return { meta: {} }; },
  async all() { lecturas++; return { results: [{ n: lecturas }], meta: { rows_read: 400000 } }; } });
const DB = { prepare: (sql) => st(sql), async batch(l) { return Promise.all(l.map((x) => x.all())); } };
const E = M.envPanel({ DB }, null, false);
const hoy = M.panelHoyChile();
// días cerrados: 24 horas; con hoy o sin fechas: no
if (!M.panelSoloPasado(["2020-01-01", "2020-01-31"]) || M.panelSoloPasado(["2020-01-01", hoy]) || M.panelSoloPasado([]) || M.panelSoloPasado([5])) throw new Error("días cerrados mal detectados");
if (await M.panelMemoSeg(["2020-01-01"], null) !== 86400) throw new Error("un período cerrado no quedó 24 horas");
// el gasto se anota en panel_memo y sube la duración de la caché: 1 h, luego 3 h (sobre 1 millón), luego 6 h (sobre 1,8 millones)
const q = "SELECT fecha, COUNT(DISTINCT visitante) AS u FROM visitas WHERE fecha >= ? GROUP BY fecha";
const dur = [];
for (let i = 0; i < 6; i++) { M.PANEL_GASTO.visto = 0; await E.DB.prepare(q).bind("x" + i).all(); dur.push([...edad.values()].pop()); }
const g = [...tablaMemo.entries()].find(([k]) => k.startsWith("gasto:"));
if (!g || Number(g[1][1]) !== 2400000) throw new Error("el gasto del día no se anotó bien: " + JSON.stringify(g));
if (dur[0] !== "public, max-age=3600" || dur[3] !== "public, max-age=10800" || dur[5] !== "public, max-age=21600") throw new Error("duraciones: " + dur.join(" | "));
// los lotes también suman gasto
const antes = M.PANEL_GASTO.n;
await E.DB.batch([E.DB.prepare(q).bind("lote1")]);
if (M.PANEL_GASTO.n !== antes + 400000) throw new Error("el lote no sumó su gasto");
// índices: una vez por proceso, sin tocar ninguna tabla
await M.panelIndices(DB); await M.panelIndices(DB);
if (creados.length !== 2 || !creados.some((x) => /lectores_origen ON lectores \(origen\)/.test(x)) || !creados.some((x) => /visitas_cubre ON visitas \(fecha, pais, visitante, ruta\)/.test(x))) throw new Error("índices: " + creados.join(" | "));
console.log("OK 285");
