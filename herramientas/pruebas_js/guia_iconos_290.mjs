import fs from "fs";
const src = fs.readFileSync("sitio/modulos/bienvenida.js", "utf8"), mal = [];
if (!src.includes("const BV_290 = true")) mal.push("BV_290 publicado");
for (const x of ["BV_290", "v=guia", "gh t2", "#0F5E63", "avion:", "sirena:", "enchufe:", "propina:", "sol:"]) if (!src.includes(x)) mal.push(x);
if (mal.length) { console.log("MAL", mal.join(" | ")); process.exit(1); } else console.log("OK 290");
