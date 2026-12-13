// Regla 284: apps con Google Play y App Store en cada transporte, ventana del Metro (7 líneas, 143 estaciones) y agua de la llave verificada.
import fs from "fs";
const src = fs.readFileSync(new URL("../../sitio/modulos/bienvenida.js", import.meta.url), "utf8");
const M = Function("return " + src.match(/const BV_METRO = (\[[\s\S]*?\n\]);/)[1])();
const A = Function("return " + src.match(/const BV_APPS = (\{[\s\S]*?\n\});/)[1])();
const mal = [];
if (M.length !== 7 || M.reduce((s, m) => s + m[2].length, 0) !== 143) mal.push("estaciones");
const ids = { "com.sonda.wiu": "1467398521", "cl.metro.mobile": "719638629", "com.punicapp.whoosh": "1418412616", "com.jetscooters": "1546127285", "com.didiglobal.passenger": "1362398401", "com.limebike": "1199780189" };
for (const g of Object.values(A)) for (const [n, p, i] of g) if (ids[p] && ids[p] !== i) mal.push("id " + n);
if (Object.keys(A).length !== 4) mal.push("grupos de apps");
if (!src.includes("const BV_284 = true")) mal.push("BV_284 publicado");
for (const x of ["dMetro", "metroMapa", "Metro-Santiago-Cofrade-News.png", "v=metro", "único país de Sudamérica", "índice EPI de Yale"]) if (!src.includes(x)) mal.push(x);
if (/uno de los 3 países|uno de los tres países/i.test(src)) mal.push("dato no verificado del agua");
if (mal.length) throw new Error("faltan: " + mal.join(", "));
console.log("OK 284");
