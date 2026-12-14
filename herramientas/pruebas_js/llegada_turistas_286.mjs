// Regla 286: aeropuerto seguro, calculadora de taxi y billetes (demo ?v=llegada)
import fs from "fs";
const src = fs.readFileSync("sitio/modulos/bienvenida.js", "utf8");
const mal = [];
for (const x of ["BV_286", "v=llegada", "sAero", "sTaxi", "sCambio", "+56942732887", "Vía Controlada", "4076/2026", "billetesymonedas.cl/Billetes/BilleteActual/", "bajada: 500, min: 170, max: 220, tramo: 200", "BV_ICO", "BV_287", "blFoto", "/images/billetes/Dimensionados/", "-anverso.jpg", "Stations and lines", "BV_288", "dProp", "prFSi", "prFNo", "Taxis y apps de transporte", "Guías de city tours"]) if (!src.includes(x)) mal.push(x);
for (const l of ["es", "en", "pt", "fr", "de"]) { const m = src.match(new RegExp("\\n  " + l + ": \\{[^\\n]*blFotoB: ")); if (!m) mal.push("idioma " + l); }
for (const [v, p] of [[1000, "Ignacio Carrera Pinto"], [2000, "Manuel Rodríguez"], [5000, "Gabriela Mistral"], [10000, "Arturo Prat"], [20000, "Andrés Bello"]]) if (!src.includes(`[${v}, "${p}"`)) mal.push("billete " + v);
// cálculo: 17,6 km = 88 tramos → $15.460 y $19.860, redondeado a $15.500 y $19.900
const n = Math.floor(17.6 * 1000 / 200), lo = Math.round((500 + n * 170) / 100) * 100, hi = Math.round((500 + n * 220) / 100) * 100;
if (lo !== 15500 || hi !== 19900) mal.push("cálculo " + lo + " " + hi);
if (src.includes("Stations & lines")) mal.push("& en mBtn");
for (const n of [286, 287, 288]) if (!src.includes("const BV_" + n + " = true")) mal.push("BV_" + n + " publicado");
for (const l of ["es","en","pt","fr","de"]) if (!new RegExp("\\n  " + l + ": \\{[^\\n]*blFotoB: ").test(src)) mal.push("foto " + l);
if (!src.includes(".bl-den{display:grid;grid-template-columns:repeat(5,minmax(0,1fr))")) mal.push("299: billetes en una línea");
if (!src.includes(".blfoto{position:static")) mal.push("299: foto real bajo el dibujo");
if (!src.includes("margin:34px 0 12px")) mal.push("300: aire antes de los billetes");
if (!src.includes('$("blInfo").innerHTML="<b>$"') || !src.includes("background:linear-gradient(135deg,#E2BE6A,#C9A14A)")) mal.push("300: negrita y foto dorada");
if (mal.length) { console.log("MAL", mal.join(" | ")); process.exit(1); } else console.log("OK 286");
