"""Regla 592 (25-12-2026, Germán mandó las alertas de Cloudflare «Workers daily request usage 75 %, 90 %, 91 %»).

El cupo gratis es de 100.000 pedidos al día al Worker, y ese día se usaron ~108.000. Casi todos eran nuestros propios robots con
navegador (Revisión visual ~43.600, grabación de voces ~42.000, Probar idiomas ~3.400): cada vez que abren la edición, el navegador
pide también ~45 imágenes, croquis, fuentes y la medición de Cloudflare, y cada una cuenta como un pedido. Los lectores reales fueron
unos pocos miles. Para revisar textos, idiomas y voces esas piezas no hacen falta: se sirven desde aquí mismo sin tocar el sitio.
- Imágenes: un PNG de 1x1 (la imagen «carga» y la revisión visual no la marca rota).
- Audio, video y la medición /cdn-cgi/rum: se cortan.
- Fuentes: se cortan, salvo con fuentes=True (la Revisión visual mide si «Cofrade News» cabe en una línea con la letra real).
"""
import base64

PNG_1X1 = base64.b64decode("iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mNkYAAAAAYAAjCB0C8AAAAASUVORK5CYII=")


def decidir(tipo, url, fuentes=False):
    """Qué hacer con un pedido del navegador: 'png', 'cortar' o 'seguir'."""
    if "/cdn-cgi/rum" in url or tipo == "media":
        return "cortar"
    if tipo == "image":
        return "png"
    if tipo == "font" and not fuentes:
        return "cortar"
    return "seguir"


def aligerar(contexto, fuentes=False):
    """Aplica la regla 592 a un contexto (o página) de Playwright, síncrono o asíncrono."""
    import inspect

    def accion(route):
        r = route.request
        d = decidir(r.resource_type, r.url, fuentes)
        if d == "png":
            return route.fulfill(status=200, content_type="image/png", body=PNG_1X1)
        if d == "cortar":
            return route.abort()
        return route.continue_()

    ruta = getattr(contexto, "route", None)
    if ruta is None:   # contextos de prueba sin red (pruebas.py): nada que aligerar
        return None
    res = ruta("**/*", accion)
    return res if inspect.isawaitable(res) else None
