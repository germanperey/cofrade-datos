// Lista todas las señales de radio del reproductor (Chile, Bío Bío por ciudad y el resto de países) en JSON, para la revisión
// semanal automática. Uso: node herramientas/radios_lista.mjs > /tmp/radios.json
// Cada fila: { id, nombre, pais, url, ciudad (solo Bío Bío), baja (si está en RADIOS_BAJA) }
import { readFileSync } from "node:fs";
const src = readFileSync(new URL("../sitio/modulos/radios.js", import.meta.url), "utf8");
const { RADIOS, RADIOS_MUNDO, RADIOS_BAJA } = new Function("esc", src + ";return { RADIOS, RADIOS_MUNDO, RADIOS_BAJA };")((x) => String(x));
const filas = [];
for (const r of RADIOS) {
  if (!r.stream) continue;
  filas.push({ id: r.id, nombre: r.nombre, pais: "Chile", url: r.stream, baja: RADIOS_BAJA[r.id] || null });
  for (const [c, u] of Object.entries(r.streamCiudad || {})) if (u !== r.stream) filas.push({ id: r.id, nombre: r.nombre, pais: "Chile", ciudad: c, url: u, baja: RADIOS_BAJA[r.id] || null });
}
for (const [pais, , rs] of RADIOS_MUNDO) for (const [id, nombre, url] of rs) filas.push({ id, nombre, pais, url, baja: RADIOS_BAJA[id] || null });
console.log(JSON.stringify(filas, null, 1));
