#!/usr/bin/env python3
"""Publica el sitio cofrad.es desde GitHub Actions (regla 172, 08-12-2026).

Antes se publicaba desde la sesión de Claude a través del navegador remoto de Cloudflare, que tiene
cupo diario y dejaba las publicaciones atascadas hasta 18 horas. Ahora GitHub lo hace directo con la
llave CLOUDFLARE_API_TOKEN (permisos mínimos: Workers Scripts Edit, D1 Read y Cache Purge en cofrad.es).

Pasos: revisa el archivo, anota la versión vigente y cuántos secretos tiene el Worker, sube la versión
nueva conservando los secretos, comprueba que los secretos sigan iguales, limpia la caché y prueba el
sitio en vivo. Si algo falla después de subir, vuelve a la versión anterior y termina con error.
Deja el informe en datos/despliegue.json.

Uso: CLOUDFLARE_API_TOKEN=... python3 herramientas/publicar_sitio.py [--archivo sitio/worker.min.js]
"""
import argparse, hashlib, json, os, sys, time, urllib.error, urllib.request, uuid

CUENTA = "f6ade56b386eccc0e9eadd8e27852a0d"
ZONA = "92a70fb36ef9a40fa01d8bd7d08a02d7"  # cofrad.es
SCRIPT = "cofrade-news-web"
METADATA = {
    "main_module": "worker.js",
    "compatibility_date": "2026-11-01",
    "keep_bindings": ["secret_text"],
    "bindings": [
        {"type": "ai", "name": "AI"},
        {"type": "d1", "name": "DB", "id": "4a9e614e-391b-4cf7-9f26-ebc73a3aeddc"},
        {"type": "ratelimit", "name": "LIMITE", "namespace_id": "2611131", "simple": {"limit": 30, "period": 60}},
    ],
}
PRUEBAS_EN_VIVO = [("/", "Cofrade"), ("/?l=en", "Cofrade"), ("/bienvenida", "Bienvenido a Chile")]   # 08-12-2026: también Datos para Turistas
TAM_MINIMO = 1_000_000


class Fallo(Exception):
    pass


def api(base, token, metodo, ruta, cuerpo=None, tipo="application/json"):
    datos = cuerpo if isinstance(cuerpo, (bytes, type(None))) else json.dumps(cuerpo).encode()
    req = urllib.request.Request(base + ruta, data=datos, method=metodo)
    req.add_header("Authorization", "Bearer " + token)
    if datos is not None:
        req.add_header("Content-Type", tipo)
    try:
        with urllib.request.urlopen(req, timeout=120) as r:
            j = json.loads(r.read() or b"{}")
    except urllib.error.HTTPError as e:
        detalle = e.read().decode("utf-8", "replace")[:500]
        raise Fallo(f"{metodo} {ruta} respondió {e.code}: {detalle}")
    if not j.get("success", False):
        raise Fallo(f"{metodo} {ruta} sin éxito: {j.get('errors')}")
    return j["result"]


def multipart(codigo):
    borde = "----cofrade" + uuid.uuid4().hex
    partes = [
        (f'--{borde}\r\nContent-Disposition: form-data; name="metadata"; filename="metadata.json"\r\n'
         'Content-Type: application/json\r\n\r\n').encode() + json.dumps(METADATA).encode() + b"\r\n",
        (f'--{borde}\r\nContent-Disposition: form-data; name="worker.js"; filename="worker.js"\r\n'
         'Content-Type: application/javascript+module\r\n\r\n').encode() + codigo + b"\r\n",
        f"--{borde}--\r\n".encode(),
    ]
    return b"".join(partes), "multipart/form-data; boundary=" + borde


def version_vigente(base, token):
    r = api(base, token, "GET", f"/accounts/{CUENTA}/workers/scripts/{SCRIPT}/deployments")
    deps = r.get("deployments") or []
    if not deps:
        return None
    vs = sorted(deps[0].get("versions") or [], key=lambda v: -v.get("percentage", 0))
    return vs[0]["version_id"] if vs else None


def contar_secretos(base, token):
    return len(api(base, token, "GET", f"/accounts/{CUENTA}/workers/scripts/{SCRIPT}/secrets") or [])


def limpiar_cache(base, token):
    api(base, token, "POST", f"/zones/{ZONA}/purge_cache", {"purge_everything": True})


def probar_en_vivo(sitio, intentos=4, espera=15):
    ultimo = ""
    for i in range(intentos):
        ok = True
        for ruta, marca in PRUEBAS_EN_VIVO:
            try:
                req = urllib.request.Request(sitio + ruta + ("&" if "?" in ruta else "?") + "v=" + uuid.uuid4().hex[:8],
                                             headers={"User-Agent": "cofrade-publicador/1.0"})
                with urllib.request.urlopen(req, timeout=30) as r:
                    cuerpo = r.read().decode("utf-8", "replace")
                    if r.status != 200 or marca not in cuerpo:
                        ok, ultimo = False, f"{ruta}: estado {r.status}, marca '{marca}' {'presente' if marca in cuerpo else 'ausente'}"
            except Exception as e:  # noqa: BLE001 (cualquier falla de red cuenta como sitio caído)
                ok, ultimo = False, f"{ruta}: {e}"
        if ok:
            return True, "sitio responde 200 con su contenido"
        if i < intentos - 1:
            time.sleep(espera)
    return False, ultimo


def publicar(archivo, token, base="https://api.cloudflare.com/client/v4", sitio="https://cofrad.es", espera=15):
    inf = {"fecha": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()), "commit": os.environ.get("GITHUB_SHA", "")[:12],
           "resultado": "FALLA"}
    codigo = open(archivo, "rb").read()
    inf["bytes"] = len(codigo)
    inf["sha"] = hashlib.sha256(codigo).hexdigest()[:16]
    if len(codigo) < TAM_MINIMO:
        raise Fallo(f"el archivo pesa {len(codigo)} bytes; se esperaba más de {TAM_MINIMO}. No se publica.")
    if b"export default" not in codigo[-20000:] and b"export{" not in codigo[-20000:]:
        raise Fallo("el archivo no termina con una exportación de módulo. No se publica.")

    previa = version_vigente(base, token)
    secretos_antes = contar_secretos(base, token)
    inf.update(version_anterior=previa, secretos_antes=secretos_antes)

    cuerpo, tipo = multipart(codigo)
    api(base, token, "PUT", f"/accounts/{CUENTA}/workers/scripts/{SCRIPT}", cuerpo, tipo)
    inf["version_nueva"] = version_vigente(base, token)

    problemas = []
    try:
        inf["secretos_despues"] = contar_secretos(base, token)
        for _ in range(3):   # 14-12-2026 (regla 342): la API a veces responde 0 secretos un instante después de publicar; se vuelve a contar
            if inf["secretos_despues"] == secretos_antes:
                break
            time.sleep(5)
            inf["secretos_despues"] = contar_secretos(base, token)
        if inf["secretos_despues"] != secretos_antes:
            problemas.append(f"secretos: había {secretos_antes} y quedaron {inf['secretos_despues']}")
        limpiar_cache(base, token)
        ok, motivo = probar_en_vivo(sitio, espera=espera)
        inf["prueba_en_vivo"] = motivo
        if not ok:
            problemas.append("prueba en vivo: " + motivo)
    except Fallo as e:
        problemas.append(str(e))

    if problemas:
        inf["problemas"] = problemas
        if previa:
            try:
                api(base, token, "POST", f"/accounts/{CUENTA}/workers/scripts/{SCRIPT}/deployments",
                    {"strategy": "percentage", "versions": [{"version_id": previa, "percentage": 100}]})
                limpiar_cache(base, token)
                inf["resultado"] = "REVERTIDO a la versión anterior"
            except Fallo as e:
                inf["resultado"] = "FALLA Y NO SE PUDO REVERTIR: " + str(e)
        return inf, 1
    inf["resultado"] = "PUBLICADO"
    return inf, 0


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--archivo", default="sitio/worker.min.js")
    p.add_argument("--informe", default="datos/despliegue.json")
    a = p.parse_args()
    token = os.environ.get("CLOUDFLARE_API_TOKEN", "").strip()
    if not token:
        print("::error::Falta el secreto CLOUDFLARE_API_TOKEN en GitHub."); return 2
    try:
        inf, cod = publicar(a.archivo, token)
    except Fallo as e:
        inf, cod = {"fecha": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()), "resultado": "NO PUBLICADO", "problemas": [str(e)]}, 1
    os.makedirs(os.path.dirname(a.informe) or ".", exist_ok=True)
    with open(a.informe, "w", encoding="utf-8") as f:
        json.dump(inf, f, ensure_ascii=False, indent=1)
    print(json.dumps(inf, ensure_ascii=False, indent=1))
    if cod:
        print("::error::Publicación de cofrad.es: " + inf["resultado"] + " · " + " | ".join(inf.get("problemas", [])))
    return cod


if __name__ == "__main__":
    sys.exit(main())
