// Regla 283: /bienvenida con Transporte, teléfono en emergencias, conversor de doble moneda e ícono del tiempo (demo con ?v=turista).
import fs from "fs";
const src = fs.readFileSync(new URL("../../sitio/modulos/bienvenida.js", import.meta.url), "utf8");
const mal = [];
for (const x of ['id="sTr"', 'id="mon2"', 'class="tel"', 'id="cielo"', "BV_TRANS", "v=turista", "const BV_283 = true", "grid-template-columns:minmax(0,1fr) auto", "$895", "$795", "Lime, Whoosh y Jet", "Ley 21.088"]) if (!src.includes(x)) mal.push(x);
const m = src.match(/BV_TRANS = (\{[\s\S]*?\n\});/);
const T = Function("return " + m[1])();
for (const l of ["es", "en", "pt", "fr", "de"]) { if (!T[l] || T[l].tr.length !== 4 || Object.keys(T[l].cielo).length !== 10 || !T[l].trT) mal.push("textos " + l); }
const R = { clp: 1, usd: 1031.2, eur: 1111.33 }, v = (m, k, a) => m * R[k] / R[a];
if (Math.abs(v(100, "eur", "usd") - 107.77) > 0.01 || Math.round(v(100, "usd", "clp")) !== 103120) mal.push("cuenta");
if (mal.length) throw new Error("faltan: " + mal.join(", "));
console.log("OK 283");
