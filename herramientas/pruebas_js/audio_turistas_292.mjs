import fs from "fs";
const b = fs.readFileSync("sitio/modulos/bienvenida.js", "utf8"), w = fs.readFileSync("sitio/worker.src.js", "utf8"), mal = [];
for (const x of ["BV_292", "v=audio", 'id="oir"', "/bienvenida/audio-", "oirTocar", "oirT:", "minmax(0,1fr)"]) if (!b.includes(x)) mal.push(x);
if (!/bienvenida\\\/audio-\(es\|en\|pt\|fr\|de\)/.test(w) || !w.includes('"turistas-audio"')) mal.push("ruta del audio");
for (const l of ["es", "en", "pt", "fr", "de"]) { const t = fs.readFileSync(`datos/turistas-audio/${l}.txt`, "utf8"); const n = t.split(/\s+/).length; if (n < 250 || n > 420) mal.push(`guion ${l}: ${n} palabras`); if (!/Vía Controlada/.test(t)) mal.push(`guion ${l} sin Vía Controlada`); }
if (!b.includes('id="prM" type="text" inputmode="numeric"') || !b.includes('toLocaleString("es-CL"):"";prCalc()')) mal.push("punto de miles 293");
if (!b.includes("const BV_292 = true")) mal.push("BV_292 publicado");
for (const x of [".guard{display:block", "dbAmp", "bAmpl", "bilAmpliar", "orientation.lock", "blAmpT"]) if (!b.includes(x)) mal.push("294: " + x);
if (!b.includes("const BV_295 = true")) mal.push("BV_295 publicado");
for (const x of ["BV_295", "v=bandera", "hoypais", "#0039A6", "idOf:"]) if (!b.includes(x)) mal.push("295: " + x);
if (!b.includes("const BV_297 = true")) mal.push("BV_297 publicado");
for (const x of ["BV_297", "v=compartir", "shBtn", "navigator.share", "utm_source=compartir", "\"shX\""]) if (!b.includes(x)) mal.push("297: " + x);
if (!b.includes('t.shX+"\\\\n\\\\n"+u')) mal.push("297: salto de línea del correo");
if (mal.length) { console.log("MAL", mal.join(" | ")); process.exit(1); } else console.log("OK 292");
