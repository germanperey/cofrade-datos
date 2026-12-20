"""Memoria de errores de Cofrade News (regla 440, 20-12-2026).

Germán, 02:32: «es muy importante que tengas una memoria de todos los errores que se van generando para que eso sea un aprendizaje y no
vuelva a ocurrir. Esa memoria tiene que quedar disponible para los agentes revisores o auditores y el centinela, y también para este
agente que hace la auditoría de cierre final».

La memoria vive en datos/aprendizaje/lecciones.json (la escribe el Auditor de cierre y solo crece). Cada auditor llama a
imprimir("<su tema>") al empezar: lee las lecciones que le tocan y las muestra en su registro, para revisarlas antes que nada.
"""
import json
import os

RUTA = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "datos", "aprendizaje", "lecciones.json")

# palabras que reparten las lecciones entre los auditores
TEMAS = {
    "voz": ("voz", "voces", "catalina", "emma", "paloma", "lorenzo", "pronunci", "audio", "sigla", "acento", "grab"),
    "audio": ("audio", "resumen", "podcast", "radio", "velocidad", "pitido", "ffmpeg", "voz"),
    "idiomas": ("idioma", "traduc", "francés", "alemán", "portugués", "inglés", "bucle", "español"),
    "contenido": ("noticia", "vencid", "vigente", "fuente", "cifra", "congreso", "senado", "aguja", "comuna", "horóscopo", "panorama",
                  "efeméride", "policial", "imagen", "dato", "indicador", "feria", "convocatoria"),
    "robots": ("github", "prueba", "ffmpeg", "git", "flujo", "reloj", "apt", "memoria", "reparador", "tiempo"),
    "diseño": ("aire", "botón", "botones", "título", "mayúscula", "kpi", "índice", "aviso", "diseño"),
}


def leer():
    try:
        L = json.load(open(RUTA, encoding="utf-8"))
        return [x for x in L if isinstance(x, dict) and x.get("leccion")]
    except Exception:  # noqa: BLE001
        return []


def para(tema=None, maximo=25):
    """Lecciones del tema (todas si tema es None); primero las fijas y las reincidentes."""
    L = leer()
    if tema:
        claves = TEMAS.get(tema, (tema,))
        L = [x for x in L if any(k in (x.get("auditor", "") + " " + x["leccion"]).lower() for k in claves)]
    L.sort(key=lambda x: (bool(x.get("fija")), x.get("veces", 1) > 1 or bool(x.get("reincide_de"))), reverse=True)
    return L[:maximo]


def imprimir(tema=None, maximo=25):
    L = para(tema, maximo)
    print(f"MEMORIA DE ERRORES ({tema or 'todo'}): {len(L)} lecciones que no se pueden repetir (datos/aprendizaje/lecciones.md)")
    for x in L:
        marca = "REINCIDENCIA" if x.get("veces", 1) > 1 or x.get("reincide_de") else "LECCIÓN"
        print(f"  {marca} {x['leccion'][:220]}")
    return L
