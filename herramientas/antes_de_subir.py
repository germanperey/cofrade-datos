"""Revisión rápida antes de subir (regla 654, mejora continua del 28-12-2026).

El 27-12 «Datos oficiales del día» falló 8 veces y el 28-12 a las 00:10 otra vez por cambios que se subieron sin correr las
pruebas que los vigilan: la regla 629 se escribió sin «Prueba:» que el lector entendiera (580) y la regla 648 creó
datos/setantos-tr.json sin ponerlo bajo el Centinela (587). La suite completa tarda hasta 25 minutos; estas pruebas de
estructura tardan segundos y atrapan justo ese tipo de olvido. Además corre las pruebas que nombran las reglas nuevas del cambio
y (regla 699) las pruebas que leen el texto de los archivos de código que el cambio modifica.

Uso (antes de git push):  python3 herramientas/antes_de_subir.py      → termina en «N de N» o sale con 1
"""
import os
import re
import subprocess
import sys
import time

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RAPIDAS = ["reglas_con_prueba_580", "centinela_vigila_todo_587", "centinela_vigila_siglas_415",
           "centinela_vigila_mapa_conflictos_489"]


def pruebas_de_reglas_nuevas(base="origin/main"):
    """Nombres en «Prueba: …» de las líneas que este cambio agrega a correcciones-vivas.md."""
    try:
        d = subprocess.run(["git", "diff", base, "--", "herramientas/correcciones-vivas.md"], cwd=RAIZ,
                           capture_output=True, text=True, timeout=30).stdout
    except (OSError, subprocess.SubprocessError):
        return []
    nombres = []
    for lin in d.splitlines():
        if lin.startswith("+") and not lin.startswith("+++"):
            for m in re.finditer(r"Pruebas?:\s*([^.\n]+)", lin):
                nombres += re.findall(r"\b[a-z][a-z0-9]*(?:_[a-z0-9]+)+\b", m.group(1))
    return list(dict.fromkeys(nombres))


CODIGO = re.compile(r"^(herramientas/.+\.py|sitio/(modulos/.+|worker\.src\.js|construir\.py)|\.github/workflows/.+\.ya?ml|[^/]+\.py)$")
TOPE_TOCADAS = 60


def archivos_tocados(base="origin/main"):
    """Archivos de código que este cambio modifica: lo ya confirmado respecto de origin/main y lo aún sin confirmar."""
    vistos = []
    for args in (["git", "diff", "--name-only", base], ["git", "diff", "--name-only", "HEAD"]):
        try:
            vistos += subprocess.run(args, cwd=RAIZ, capture_output=True, text=True, timeout=30).stdout.split()
        except (OSError, subprocess.SubprocessError):
            pass
    return [a for a in dict.fromkeys(vistos) if CODIGO.match(a) and a != "pruebas.py"]


def pruebas_de_archivos_tocados(P, tocados):
    """Regla 699: las pruebas que leen el texto de un archivo que este cambio modifica. El 29-12 la regla 683 cambió
    herramientas/auditor_visual_gh.py y dejó rojas las pruebas 373 y 389, que leían ese archivo; nadie las corrió antes de subir."""
    import inspect
    nombres = []
    # Mejora continua 01-01-2027 (regla 739): la regla 734 cambió herramientas/radio_cofradia.py y dejó roja la prueba 279, que
    # carga el módulo con import_module("radio_cofradia") sin nombrar el archivo .py; antes de subir nadie la corrió y «Datos
    # oficiales del día» falló 6 veces el 31-12. Ahora también cuenta la prueba que importa el módulo por su nombre.
    def _importa(a, src):
        if not a.endswith(".py"):
            return False
        m = re.escape(os.path.splitext(os.path.basename(a))[0])
        return bool(re.search(r"""(?:["']%s["']|\bimport\s+%s\b|\bfrom\s+%s\s+import\b)""" % (m, m, m), src))
    for f in P.PRUEBAS:
        try:
            src = inspect.getsource(f)
        except (OSError, TypeError):
            continue
        if any(a in src or os.path.basename(a) in src or _importa(a, src) for a in tocados):
            nombres.append(f.__name__)
    return list(dict.fromkeys(nombres))


def main():
    sys.path.insert(0, RAIZ)
    os.chdir(RAIZ)
    import pruebas as P
    nombres = RAPIDAS + [n for n in pruebas_de_reglas_nuevas() if n not in RAPIDAS]
    tocados = archivos_tocados()
    extra = [n for n in pruebas_de_archivos_tocados(P, tocados) if n not in nombres]
    if len(extra) > TOPE_TOCADAS:
        print(f"aviso: {len(extra)} pruebas leen los archivos tocados; corro las primeras {TOPE_TOCADAS} (la suite completa corre el resto)")
        extra = extra[:TOPE_TOCADAS]
    if extra:
        print(f"regla 699: {len(extra)} pruebas leen {', '.join(tocados[:6])}")
    nombres += extra
    malas = 0
    for n in nombres:
        f = getattr(P, n, None)
        if f is None or f not in P.PRUEBAS:
            malas += 1
            print("FALLA", n, "no existe en pruebas.py o no está en PRUEBAS")
            continue
        t = time.time()
        try:
            f()
            print("OK   ", n, f"({time.time() - t:.1f} s)")
        except (Exception, SystemExit) as ex:   # noqa: BLE001
            malas += 1
            print("FALLA", n, type(ex).__name__, str(ex)[:300])
    print(f"{len(nombres) - malas} de {len(nombres)}")
    return 1 if malas else 0


if __name__ == "__main__":
    sys.exit(main())
