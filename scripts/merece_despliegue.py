# -*- coding: utf-8 -*-
"""
¿MERECE UN DESPLIEGUE LO QUE HA DEJADO EL SINCRONIZADOR? (Carlos, 01/12/2026)

Cada commit a `main` es un despliegue de producción en Netlify, y cada despliegue cuesta
créditos. El sincronizador de Qwantic pasa cada hora y antes hacía commit con cualquier
diferencia en las fichas, también con dos que no cambian nada de lo que ve el público:

  1. Que desaparezcan funciones que YA HAN EMPEZADO. Qwantic deja de venderlas y el
     sincronizador las quita de `dates` (y su marca de `ventaQwantic`). La web ya las
     esconde sola: al compilar (`isArchived` y el filtro de `summarize`) y, desde hoy, en
     el navegador (src/lib/funciones-pasadas.ts), con la hora de Madrid.
  2. Formato: comillas (`date: 2026-12-04` del gestor frente a `date: "2026-12-04"` del
     sincronizador), orden de las claves o de las fechas, y `sourceHash` (la huella del
     catalán en la web del Muntaner).

Este guion compara cada ficha tal como está en HEAD con como la ha dejado el sincronizador,
y solo da el visto bueno al commit si hay algo más. Lo que no se sube no se pierde: el runner
de GitHub empieza cada pasada desde `main`, el sincronizador lo vuelve a calcular entero desde
Qwantic y sale en el primer commit con un cambio de verdad (una función nueva, un agotado, un
cambio de hora, una ficha nueva, un cartel).

COMO MUCHO DOS DÍAS SIN PUBLICAR. Hay cosas que la web calcula al compilar con la fecha de ese
día y que el navegador no rehace: el texto de fechas de las tarjetas de la cartelera («Viernes 4
y sábado 5 de diciembre»), el filtro «Esta semana», los datos para Google y funciones.json (lo
leen las pantallas y madteatro: «Próxima función», cartelera, vigía). Para que eso no envejezca
días enteros, si el último commit de la rama tiene más de MAX_HORAS_SIN_PUBLICAR, lo pendiente
se publica aunque sea solo ruido. Con lo de noviembre de 2026, 3 despliegues de más en cada web
(la del Muntaner pasó del 21 al 27 sin ningún cambio de verdad).

ANTE LA DUDA, SE PUBLICA. Todo lo que no sabe leer (una ficha sin cabecera, un YAML raro, un
archivo que no es .md, una ficha nueva o borrada) cuenta como cambio real. Y si el guion falla
por lo que sea, el código de salida no es el de «solo ruido» y el workflow hace commit.

Uso:
    python scripts/merece_despliegue.py <ruta> [<ruta>...]
Salida: 0 = hay cambio real, o solo ruido pero más de dos días sin publicar (commit) ·
3 = solo ruido (no commit) · otro = fallo (commit).
Variable AHORA_MADRID=AAAA-MM-DDTHH:MM para probar con otra hora.
"""
import os
import sys

# En scripts/ hay guiones que se llaman como módulos de Python (inspect.py, que además llama a
# Qwantic al importarse). Sin esto, `python scripts/merece_despliegue.py` los ejecutaría al
# cargar yaml o subprocess. Fuera esta carpeta del camino de importación, como en las pruebas.
_AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path[:] = [p for p in sys.path if os.path.abspath(p or ".") != _AQUI]

import datetime     # noqa: E402
import json         # noqa: E402
import re           # noqa: E402
import subprocess   # noqa: E402
import time         # noqa: E402

try:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
except Exception:
    pass

SOLO_RUIDO = 3

# Con solo ruido pendiente, se publica igual si hace más de esto que no se publica nada (ver
# arriba, «Como mucho dos días»).
MAX_HORAS_SIN_PUBLICAR = 48

# Claves que ninguna página lee, así que cambiarlas no cambia la web (comprobado el 01/12/2026
# buscando cada una en src/):
#  - `sourceHash`: la huella del castellano del que sale el catalán (scripts/translate_ca.py,
#    en el Muntaner). Si cambia la huella y no la traducción, no hay nada que publicar.
#  - `estado`: activo / borrador / terminado, solo para el filtro del listado del gestor
#    (content.config.ts: «La web no lo usa»). Casi siempre cambia porque ha pasado la última
#    función. El filtro del gestor lo verá con el siguiente commit real, no al momento.
#  - `priceFrom`: el precio mínimo de Qwantic. Ninguna página lo pinta ni lo pone en el
#    JSON-LD (a propósito: mezcla 2x1 y promociones), y Qwantic lo manda unas veces como 16 y
#    otras como 16.0.
#  - `saleStart` (aparte, ver `SALE_START`): el inicio de venta más antiguo de las funciones
#    que Qwantic sigue listando. Solo va al JSON-LD para Google (`validFrom`), no se ve en la
#    página, y cambia justo cuando desaparece la función más antigua: es la otra cara de quitar
#    funciones pasadas.
# En noviembre de 2026, solo estas claves hicieron 16 commits (y despliegues) en el Sofía y 7
# en el Muntaner, además de los de funciones pasadas y comillas.
CLAVES_SIN_EFECTO = {"sourceHash", "estado", "priceFrom"}

# `saleStart` es ruido solo si la fecha vieja y la nueva ya han pasado: las dos dicen lo mismo,
# que la venta está abierta desde antes de ahora. Si la nueva es futura (Qwantic retrasa la
# apertura), aparece donde no había o no se entiende, se publica (Codex, 01/12/2026). El
# sincronizador no la borra nunca; si la quitara alguien, se trata como pasada.
SALE_START = "saleStart"
# Formatos que se aceptan para `saleStart`, enteros (Qwantic manda AAAA-MM-DDTHH:MM). Lo que no
# case con ninguno, o sea una fecha imposible (31 de noviembre, 25:90), se publica.
FORMATOS_INICIO = ("%Y-%m-%dT%H:%M:%S", "%Y-%m-%dT%H:%M", "%Y-%m-%d %H:%M:%S", "%Y-%m-%d %H:%M", "%Y-%m-%d")

# Listas de funciones: de ellas se puede quitar lo que ya ha empezado sin publicar.
LISTAS_DE_FUNCIONES = ("dates", "ventaQwantic")

FECHA = re.compile(r"^(\d{4}-\d{2}-\d{2})")
HORA = re.compile(r"^(\d{1,2}):(\d{2})")
CABECERA = re.compile(r"^---[ \t]*\n(.*?)\n---[ \t]*(?:\n|$)(.*)$", re.S)


def hora_de_madrid(utc, con_zoneinfo=True):
    """'AAAA-MM-DDTHH:MM' en Madrid para un instante UTC. Con zoneinfo si el sistema trae la base
    de husos (el runner de GitHub la trae); si no, el horario de verano europeo a mano: del
    último domingo de marzo al último de octubre, a la 01:00 UTC."""
    if con_zoneinfo:
        try:
            from zoneinfo import ZoneInfo
            return utc.astimezone(ZoneInfo("Europe/Madrid")).strftime("%Y-%m-%dT%H:%M")
        except Exception:
            pass
    def ultimo_domingo(a, m):
        d = datetime.datetime(a, m, 31, 1, tzinfo=datetime.timezone.utc)
        return d - datetime.timedelta(days=(d.weekday() + 1) % 7)
    verano = ultimo_domingo(utc.year, 3) <= utc < ultimo_domingo(utc.year, 10)
    return (utc + datetime.timedelta(hours=2 if verano else 1)).strftime("%Y-%m-%dT%H:%M")


def ahora_en_madrid():
    """La hora de Madrid de ahora, o la de la variable AHORA_MADRID si se ha puesto (pruebas)."""
    fijo = os.environ.get("AHORA_MADRID", "").strip()
    if fijo:
        return fijo[:16]
    return hora_de_madrid(datetime.datetime.now(datetime.timezone.utc))


def ya_empezada(funcion, ahora):
    """¿Ha empezado ya esta función (un elemento de `dates` o de `ventaQwantic`)?
    Con hora: si su fecha y hora de Madrid son anteriores o iguales a `ahora`. Sin hora: si su
    día ya ha terminado (como hace la web al compilar, que compara por fecha). Una fecha que no
    se entiende no ha empezado: así su desaparición se publica."""
    if not isinstance(funcion, dict):
        return False
    m = FECHA.match(str(funcion.get("date") or ""))
    if not m:
        return False
    dia = m.group(1)
    h = HORA.match(str(funcion.get("time") or "").strip())
    if h:
        return f"{dia}T{int(h.group(1)):02d}:{h.group(2)}" <= ahora
    return dia < ahora[:10]


def _cabecera(texto):
    """(dict de la cabecera YAML, cuerpo) o None si no se puede leer. Todo como texto
    (BaseLoader): así `2026-12-04`, "2026-12-04" y '2026-12-04' son lo mismo, y `20:30` no se
    convierte en un número sexagesimal."""
    import yaml  # en el runner lo instala el workflow; sin él, todo cuenta como real
    m = CABECERA.match(texto)
    if not m:
        return None
    try:
        datos = yaml.load(m.group(1), Loader=yaml.BaseLoader)
    except Exception:
        return None
    if datos is None:
        datos = {}
    if not isinstance(datos, dict):
        return None
    return datos, m.group(2)


def _lista(valor):
    """Una lista de funciones; vacía si la clave falta o está en blanco. None si no es una
    lista de mapas (entonces se compara tal cual)."""
    if valor in (None, "", []):
        return []
    if not isinstance(valor, list) or not all(isinstance(x, dict) for x in valor):
        return None
    return valor


def comparar_ficha(viejo, nuevo, ahora):
    """None si entre `viejo` y `nuevo` solo hay ruido; si no, el motivo (texto corto)."""
    viejo = viejo.replace("\r\n", "\n")
    nuevo = nuevo.replace("\r\n", "\n")
    if viejo == nuevo:
        return None
    try:
        a, b = _cabecera(viejo), _cabecera(nuevo)
    except ImportError:
        return "falta PyYAML: no se puede comparar"
    if a is None or b is None:
        return "no se puede leer la cabecera"
    (fa, cuerpo_a), (fb, cuerpo_b) = a, b
    if cuerpo_a.strip("\n") != cuerpo_b.strip("\n"):
        return "cambia el texto de la ficha"
    for clave in sorted(set(fa) | set(fb)):
        if clave in CLAVES_SIN_EFECTO:
            continue
        if clave == SALE_START:
            va, vb = fa.get(clave), fb.get(clave)
            if va != vb and not (_inicio_pasado(va, ahora) and (vb is None or _inicio_pasado(vb, ahora))):
                return f"{clave}: cambia y la venta no estaba ya abierta con las dos fechas"
            continue
        va, vb = fa.get(clave), fb.get(clave)
        if clave in LISTAS_DE_FUNCIONES:
            la, lb = _lista(va), _lista(vb)
            if la is None or lb is None:
                if va != vb:
                    return f"{clave}: cambia"
                continue
            motivo = _comparar_funciones(clave, la, lb, ahora)
            if motivo:
                return motivo
            continue
        if va != vb:
            return f"{clave}: cambia"
    return None


def _leer_fecha(texto, formatos):
    """El datetime de `texto` con el primero de `formatos` que case entero; None si ninguno."""
    for formato in formatos:
        try:
            return datetime.datetime.strptime(str(texto or "").strip(), formato)
        except ValueError:
            continue
    return None


def _inicio_pasado(valor, ahora):
    """¿Es `valor` un inicio de venta (fecha, con hora o sin ella) que ya ha pasado en Madrid?
    Con segundos: 18:00:59 todavía no ha pasado a las 18:00 (`ahora` va al minuto, así que en
    la duda se publica). Si no se puede leer el valor o la hora de ahora, no ha pasado."""
    inicio = _leer_fecha(valor, FORMATOS_INICIO)
    momento = _leer_fecha(ahora, ("%Y-%m-%dT%H:%M:%S", "%Y-%m-%dT%H:%M"))
    return inicio is not None and momento is not None and inicio <= momento


def _comparar_funciones(clave, viejas, nuevas, ahora):
    """Cada función nueva tiene que estar ya en la lista vieja (en el orden que sea: la web
    las ordena), y cada una que desaparece tiene que haber empezado ya."""
    clave_de = lambda f: json.dumps(f, sort_keys=True, ensure_ascii=False)
    quedan = [clave_de(f) for f in viejas]
    for f in nuevas:
        k = clave_de(f)
        if k in quedan:
            quedan.remove(k)
        else:
            return f"{clave}: función nueva o cambiada ({f.get('date', '?')} {f.get('time', '')})"
    for k in quedan:
        f = json.loads(k)
        if not ya_empezada(f, ahora):
            return f"{clave}: desaparece una función que aún no ha empezado ({f.get('date', '?')} {f.get('time', '')})"
    return None


def _git(*args):
    return subprocess.run(["git", *args], capture_output=True, check=True).stdout


def cambios(rutas):
    """[(estado XY, ruta)] de `git status` en esas rutas, con los archivos nuevos uno a uno."""
    salida = _git("status", "--porcelain=v1", "-z", "--untracked-files=all", "--", *rutas).decode("utf-8")
    partes = salida.split("\0")
    out, i = [], 0
    while i < len(partes):
        p = partes[i]
        i += 1
        if not p:
            continue
        xy, ruta = p[:2], p[3:]
        if xy[0] in "RC":   # renombrado o copiado: detrás viene la ruta de origen
            i += 1
        out.append((xy, ruta))
    return out


def decidir(rutas, ahora=None):
    """(hay_cambio_real, [(ruta, motivo)]) para lo que hay sin commitear en `rutas`."""
    ahora = ahora or ahora_en_madrid()
    reales, ruido = [], []
    for xy, ruta in cambios(rutas):
        if xy.strip() != "M":
            reales.append((ruta, f"archivo nuevo, borrado o movido ({xy.strip()})"))
            continue
        if not ruta.endswith(".md"):
            reales.append((ruta, "no es una ficha .md"))
            continue
        try:
            viejo = _git("show", f"HEAD:{ruta}").decode("utf-8")
            nuevo = open(ruta, encoding="utf-8").read()
        except Exception as e:
            reales.append((ruta, f"no se puede leer ({type(e).__name__})"))
            continue
        motivo = comparar_ficha(viejo, nuevo, ahora)
        if motivo:
            reales.append((ruta, motivo))
        else:
            ruido.append((ruta, "solo funciones ya empezadas o formato"))
    return bool(reales), reales + ruido


def horas_sin_publicar():
    """Horas desde el último commit de la rama (el último despliegue). None si no se sabe."""
    try:
        return (time.time() - int(_git("log", "-1", "--format=%ct", "HEAD").strip())) / 3600
    except Exception:
        return None


def main(argv):
    rutas = argv or ["src/content/espectaculos"]
    ahora = ahora_en_madrid()
    real, detalle = decidir(rutas, ahora)
    print(f"Hora de Madrid: {ahora}")
    for ruta, motivo in detalle:
        print(f"  {ruta}: {motivo}")
    if not detalle:
        print("Sin cambios: no hay nada que publicar.")
        return SOLO_RUIDO
    if real:
        print("Hay cambios reales: se publica.")
        return 0
    horas = horas_sin_publicar()
    if horas is None or horas >= MAX_HORAS_SIN_PUBLICAR:
        print("Solo ruido, pero hace " + (f"{horas:.0f} horas" if horas is not None else "no se sabe cuánto") +
              " que no se publica nada: se publica para que lo que se calcula al compilar no envejezca.")
        return 0
    print("Solo ruido (funciones ya empezadas, comillas, orden o sourceHash): no se publica. "
          "Saldrá con el siguiente cambio real.")
    return SOLO_RUIDO


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
