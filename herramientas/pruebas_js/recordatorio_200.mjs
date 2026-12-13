// Prueba de la regla 200 (recordatorio de verificación). Uso: node recordatorio_200.mjs sitio/modulos/lectores.js (necesita Node 22.5+ por node:sqlite)
import { DatabaseSync } from "node:sqlite";
import fs from "node:fs";
const src = fs.readFileSync(process.argv[2], "utf8");
const ini = src.indexOf("let LECT_REC_HECHO"), fin = src.indexOf("// Para /panel: cuántos lectores hay");
const tablaIni = src.indexOf("const LECTORES_TABLA"), tablaFin = src.indexOf("\n", tablaIni);
const lt = src.slice(src.indexOf("let _lectCols"), src.indexOf("function lectCodigo"));
const db = new DatabaseSync(":memory:");
const D1 = { prepare(q) { const st = { a: [], bind(...a) { st.a = a; return st; },
  async run() { const r = db.prepare(q).run(...st.a); return { meta: { changes: r.changes } }; },
  async first() { return db.prepare(q).get(...st.a) || null; }, async all() { return { results: db.prepare(q).all(...st.a) }; } }; return st; } };
db.exec("CREATE TABLE config (clave TEXT PRIMARY KEY, valor TEXT)");
const enviados = [];
const ctxt = { lectEsc: (s) => String(s).replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;").replace(/"/g, "&quot;"), DOMINIO: "www.cofrad.es", hayCorreo: () => true, horaDeChile: (ms) => Number(new Intl.DateTimeFormat("en-GB", { timeZone: "America/Santiago", hour: "2-digit", hourCycle: "h23" }).format(new Date(ms))),
  fechaChile: (d) => new Intl.DateTimeFormat("en-CA", { timeZone: "America/Santiago" }).format(d), enviarCorreo: async (env, m) => { enviados.push(m); return !m.to.startsWith("malo"); } };
const f = new Function(...Object.keys(ctxt), src.slice(tablaIni, tablaFin) + "\n" + lt + "\n" + src.slice(ini, fin) + "\nreturn { lectRecordar, lectTabla };");
const { lectRecordar, lectTabla } = f(...Object.values(ctxt));
const env = { DB: D1 };
await lectTabla(env);
const T = Date.parse("2026-12-11T15:00:00Z");   // 12:00 de Chile
const dias = (n) => new Date(T - n * 86400000).toISOString();
const ins = (e, creado, conf, enviado, rec) => db.prepare("INSERT INTO lectores (email, token, creado, confirmado, enviado, recordado) VALUES (?,?,?,?,?,?)").run(e, "tk-" + e, creado, conf, enviado, rec);
ins("viejo@a.cl", dias(5), null, dias(5), null);          // sí
ins("justo@a.cl", dias(2.01), null, dias(2.01), null);    // sí (2 días)
ins("nuevo@a.cl", dias(1), null, dias(1), null);          // no: menos de 2 días
ins("ok@a.cl", dias(9), dias(8), dias(9), null);          // no: verificado
ins("ya@a.cl", dias(9), null, dias(9), dias(3));          // no: ya tuvo su recordatorio
ins("reenvio@a.cl", dias(6), null, dias(0.5), null);      // no: se le reenvió el primero hace medio día
ins("malo@a.cl", dias(4), null, dias(4), null);           // falla el envío: queda marcado
const r1 = await lectRecordar(env, {}, T);
console.log("vuelta 1 →", r1, enviados.map((m) => m.to).sort().join(","));
console.log("asunto:", enviados[0].subject, "· enlace:", /\/suscribir\/confirmar\?t=tk-/.test(enviados[0].text));
const r2 = await lectRecordar(env, {}, T + 60000);
console.log("misma hora →", r2);
const r3 = await lectRecordar(env, {}, T + 3600000);
console.log("hora siguiente →", r3, "· total enviados:", enviados.length);
console.log("de noche →", await lectRecordar(env, {}, Date.parse("2026-12-11T06:00:00Z")));
console.log(db.prepare("SELECT email, substr(recordado,1,8) r FROM lectores ORDER BY email").all().map((x) => x.email + "=" + x.r).join(" "));
