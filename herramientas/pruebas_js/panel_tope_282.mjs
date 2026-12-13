// Regla 282: si D1 rechaza las consultas por el tope diario, el Panel lo dice en vez de mostrar gráficos vacíos sin explicación.
import fs from "fs";
const src = fs.readFileSync(new URL("../../sitio/modulos/tablero.js", import.meta.url), "utf8");
if (!src.includes("R.tope =") || !src.includes("aviso-tope") || !src.includes("vuelven solas a las 21:00")) throw new Error("falta el aviso de tope");
const w = fs.readFileSync(new URL("../../sitio/worker.js", import.meta.url), "utf8");
if (!w.includes("aviso-tope")) throw new Error("el sitio no se reconstruyó");
console.log("OK 282");
