// Prueba de la regla 277 (caché de 30 minutos para las estadísticas del Panel). Uso: node panel_memo_277.mjs sitio/modulos/tablero.js
import fs from "node:fs";
const src = fs.readFileSync(process.argv[2], "utf8");
const ini = src.indexOf("const PANEL_MEMO_TABLAS"), fin = src.indexOf("\nasync function panel(req, env, ctx)");
const almacen = new Map();
globalThis.caches = { default: {
  async match(req) { const v = almacen.get(req.url); return v ? new Response(v) : undefined; },
  async put(req, res) { almacen.set(req.url, await res.text()); } } };
const { envPanel, PANEL_MEMO_RAM } = new Function(src.slice(ini, fin) + "\nreturn { envPanel, PANEL_MEMO_RAM };")();
let lecturas = 0, escrituras = 0, lotes = 0;
const tablaMemo = new Map();
const st = (sql, b = []) => /panel_memo/.test(sql) ? { bind: (...x) => st(sql, x),
  async first() { const f = tablaMemo.get(b[0]); return f ? { vence: f[0], valor: f[1] } : null; },
  async run() { if (/^INSERT/.test(sql)) tablaMemo.set(b[0], [b[1], b[2]]); return { meta: {} }; }, async all() { return { results: [] }; } } : ({ bind: (...x) => st(sql, x),
  async all() { lecturas++; return { results: [{ sql, b, n: lecturas }] }; },
  async first() { lecturas++; return { n: lecturas }; },
  async run() { escrituras++; return { meta: { changes: 1 } }; } });
const DB = { prepare: (sql) => st(sql), async batch(l) { lotes++; return Promise.all(l.map((x) => x.all())); }, exec: async () => "exec" };
const env = { DB, OTRO: 1 };
const E = envPanel(env, null, false);
const q = "SELECT fecha, COUNT(DISTINCT visitante) AS u FROM visitas WHERE fecha >= ? GROUP BY fecha";
const a1 = await E.DB.prepare(q).bind("2026-12-01").all();
const a2 = await E.DB.prepare(q).bind("2026-12-01").all();
if (lecturas !== 1 || a2.results[0].n !== 1) throw new Error("la segunda lectura igual no salió de la caché: " + lecturas);
await E.DB.prepare(q).bind("2026-11-01").all();                       // otro parámetro: otra clave
if (lecturas !== 2) throw new Error("parámetros distintos compartieron la caché");
await E.DB.prepare("SELECT clave, valor FROM config WHERE clave = ?").bind("x").all();
await E.DB.prepare("SELECT clave, valor FROM config WHERE clave = ?").bind("x").all();
if (lecturas !== 4) throw new Error("una tabla que no es de estadísticas quedó en caché");
await E.DB.prepare("INSERT INTO eventos (fecha, nombre, n) VALUES (?, ?, 1)").bind("a", "b").run();
if (escrituras !== 1) throw new Error("la escritura no pasó directo");
const f1 = await E.DB.prepare("SELECT COUNT(*) AS n FROM visitas WHERE fecha >= ?").bind("z").first("n");
const f2 = await E.DB.prepare("SELECT COUNT(*) AS n FROM visitas WHERE fecha >= ?").bind("z").first("n");
if (f1 !== f2 || lecturas !== 5) throw new Error("first() no usó la caché");
const l1 = await E.DB.batch([E.DB.prepare(q).bind("2026-12-01"), E.DB.prepare("SELECT 1 FROM config")]);
if (lotes !== 1 || l1[0].results[0].n !== 1 || l1.length !== 2) throw new Error("el lote no combinó caché y base");
const l2 = await E.DB.batch([E.DB.prepare(q).bind("2026-12-09"), E.DB.prepare(q).bind("2026-12-09")]);
if (await E.DB.exec() !== "exec" || E.OTRO !== 1) throw new Error("el resto del entorno se perdió");
const F = envPanel(env, null, true);
if (F !== env) throw new Error("?fresco=1 no salta la caché");
console.log("OK 277");
// pestañas que se recargan juntas: 5 pedidos simultáneos de la misma consulta leen la base una sola vez
almacen.clear(); lecturas = 0;
await Promise.all([1, 2, 3, 4, 5].map(() => E.DB.prepare(q).bind("2026-12-05").all()));
if (lecturas !== 1) throw new Error("5 pestañas a la vez leyeron la base " + lecturas + " veces");
console.log("OK 277 vuelo");
// lo mismo por lotes (el Panel pide sus cifras en lote): 4 lotes simultáneos = 1 solo lote a la base
almacen.clear(); lotes = 0; lecturas = 0;
const lt = await Promise.all([1, 2, 3, 4].map(() => E.DB.batch([E.DB.prepare(q).bind("2026-12-07"), E.DB.prepare(q).bind("2026-12-08")])));
if (lotes !== 1 || lt.some((r) => r.length !== 2 || !r[0].results || !r[1].results)) throw new Error("lotes simultáneos: " + lotes);
console.log("OK 277 lotes");
// la caché del borde no sirve (13-12-2026): con la memoria del proceso vacía, la tabla panel_memo de D1 responde (1 fila por clave)
globalThis.caches = { default: { async match() { return undefined; }, async put() {} } };
PANEL_MEMO_RAM.clear(); tablaMemo.clear(); lecturas = 0;
await E.DB.prepare(q).bind("2026-12-10").all();
PANEL_MEMO_RAM.clear();
const d2 = await E.DB.prepare(q).bind("2026-12-10").all();
if (lecturas !== 1 || !d2.meta || !d2.meta.memo) throw new Error("sin caché del borde, la tabla panel_memo no respondió: " + lecturas);
console.log("OK 277 tabla");
