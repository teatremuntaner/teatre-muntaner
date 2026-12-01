# -*- coding: utf-8 -*-
"""Prueba de scripts/merece_despliegue.py: ¿se publica o no lo que deja el sincronizador?

    python scripts/prueba_merece_despliegue.py

Sin red. Dos partes: la comparación de fichas, caso a caso, y una pasada de verdad sobre un
repositorio git temporal, con el código de salida que lee el workflow (0 publica, 3 no).
"""
import os
import sys

_AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path[:] = [p for p in sys.path if os.path.abspath(p or ".") != _AQUI]   # ver prueba_kit_cartel.py

import importlib.util   # noqa: E402
import shutil           # noqa: E402
import subprocess       # noqa: E402
import tempfile         # noqa: E402
import time             # noqa: E402

_spec = importlib.util.spec_from_file_location("merece_despliegue", os.path.join(_AQUI, "merece_despliegue.py"))
md = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(md)

fallos = 0
def ok(cond, txt):
    global fallos
    print(("  ok   " if cond else "  FALLA ") + txt)
    if not cond:
        fallos += 1

AHORA = "2026-12-01T21:10"   # martes 1 de diciembre, 21:10 en Madrid

def ficha(fechas, venta="ventaQwantic: []\n", extra="", cuerpo="Sinopsis.\n"):
    return ("---\ntitle: \"Prueba\"\ngenres:\n  - Humor\nposter: ./prueba.jpg\n" + fechas + venta +
            "ticketUrl: \"https://sofiateatro.entradas.plus/entradas/comprarEvento?idEvento=1\"\n"
            "qwanticEventId: \"1\"\n" + extra + "---\n\n" + cuerpo)

def fechas(*pares):
    out = "dates:\n"
    for f, h in pares:
        out += f'  - date: "{f}"\n'
        if h:
            out += f'    time: "{h}"\n'
    return out

HOY_19 = ("2026-12-01", "19:00")    # ya empezada a las 21:10
HOY_2130 = ("2026-12-01", "21:30")  # todavía no
AYER = ("2026-11-30", "20:00")
MANANA = ("2026-12-02", "20:00")
SABADO = ("2026-12-05", "21:00")

print("Comparación de fichas")
base = ficha(fechas(HOY_19, HOY_2130, MANANA, SABADO))

# 1. Solo desaparecen funciones ya empezadas: no se publica.
ok(md.comparar_ficha(ficha(fechas(AYER, HOY_19, HOY_2130, MANANA, SABADO)), ficha(fechas(HOY_2130, MANANA, SABADO)), AHORA) is None,
   "quitar la de ayer y la de hoy a las 19:00 (ya empezada) no se publica")
ok(md.comparar_ficha(ficha(fechas(HOY_19, MANANA)), ficha(fechas(MANANA)), "2026-12-01T19:00") is None,
   "a la hora en punto la función ya ha empezado")
ok(md.comparar_ficha(ficha(fechas(HOY_19, MANANA)), ficha(fechas(MANANA)), "2026-12-01T18:59") is not None,
   "un minuto antes, quitarla SÍ se publica (venta cerrada antes de tiempo)")

# 2. Cambios reales: se publican.
ok(md.comparar_ficha(base, ficha(fechas(HOY_19, HOY_2130, SABADO)), AHORA) is not None,
   "desaparece la de mañana (cancelada): se publica")
ok(md.comparar_ficha(base, ficha(fechas(HOY_2130, MANANA, SABADO)), AHORA) is None,
   "desaparece solo la de hoy a las 19:00: no se publica")
ok(md.comparar_ficha(base, ficha(fechas(HOY_19, HOY_2130, MANANA, SABADO, ("2026-12-12", "21:00"))), AHORA) is not None,
   "función nueva: se publica")
ok(md.comparar_ficha(base, ficha(fechas(HOY_19, HOY_2130, ("2026-12-02", "21:00"), SABADO)), AHORA) is not None,
   "cambio de hora de mañana: se publica")
agotada = 'ventaQwantic:\n  - date: "2026-12-05"\n    time: "21:00"\n    estado: "agotada"\n'
ok(md.comparar_ficha(base, ficha(fechas(HOY_19, HOY_2130, MANANA, SABADO), agotada), AHORA) is not None,
   "el sábado se agota: se publica")
ok(md.comparar_ficha(ficha(fechas(HOY_19, HOY_2130, MANANA, SABADO), agotada), base, AHORA) is not None,
   "el sábado vuelve a tener entradas: se publica")
ultimas_hoy = 'ventaQwantic:\n  - date: "2026-12-01"\n    time: "19:00"\n    estado: "ultimas"\n'
ok(md.comparar_ficha(ficha(fechas(HOY_19, MANANA), ultimas_hoy), ficha(fechas(MANANA)), AHORA) is None,
   "se va la marca de «últimas» de una función ya empezada: no se publica")
ok(md.comparar_ficha(base, ficha(fechas(HOY_19, HOY_2130, MANANA, SABADO), cuerpo="Otra sinopsis.\n"), AHORA) is not None,
   "cambia la sinopsis: se publica")
ok(md.comparar_ficha(base, base.replace("Humor", "Música"), AHORA) is not None,
   "cambia un género: se publica")
con_sesion = base.replace('    time: "20:00"\n', '    time: "20:00"\n    session: "458000"\n')
ok(md.comparar_ficha(base, con_sesion, AHORA) is not None,
   "llega el número de función de Qwantic (enlace de compra): se publica")

# 3. Formato, orden y claves que la web no lee: no se publica.
gestor = ("---\ntitle: Prueba\ngenres:\n- Humor\nposter: ./prueba.jpg\ndates:\n"
          "  - date: 2026-12-01\n    time: 19:00\n  - date: 2026-12-01\n    time: 21:30\n"
          "  - date: 2026-12-02\n    time: 20:00\n  - date: 2026-12-05\n    time: 21:00\n"
          "ventaQwantic: []\nticketUrl: https://sofiateatro.entradas.plus/entradas/comprarEvento?idEvento=1\n"
          "qwanticEventId: '1'\n---\n\nSinopsis.\n")
ok(md.comparar_ficha(gestor, base, AHORA) is None, "solo comillas (como guarda el gestor): no se publica")
desordenada = ficha(fechas(SABADO, MANANA, HOY_2130, HOY_19))
ok(md.comparar_ficha(desordenada, base, AHORA) is None, "solo el orden de las fechas: no se publica")
reordenada = base.replace('poster: ./prueba.jpg\n', '').replace('qwanticEventId: "1"\n', 'qwanticEventId: "1"\nposter: ./prueba.jpg\n')
ok(md.comparar_ficha(reordenada, base, AHORA) is None, "solo el orden de las claves: no se publica")
ok(md.comparar_ficha(base.replace("ventaQwantic: []\n", ""), base, AHORA) is None, "`ventaQwantic: []` donde no había: no se publica")
ok(md.comparar_ficha(base, base.replace("\n", "\r\n"), AHORA) is None, "saltos de línea de Windows: no se publica")
ca_a = "---\n# ARCHIVO GENERADO\ntagline: Hola\nsourceHash: 1eed1ecf11d62047\ngenerated: true\n---\n\nText.\n"
ca_b = ca_a.replace("1eed1ecf11d62047", "d84c6ad39a5b4a9d")
ok(md.comparar_ficha(ca_a, ca_b, AHORA) is None, "solo `sourceHash` (catalán del Muntaner): no se publica")
ok(md.comparar_ficha(ca_a, ca_b.replace("Text.", "Text nou."), AHORA) is not None, "cambia la traducción: se publica")
ok(md.comparar_ficha(base.replace("qwanticEventId", 'estado: "borrador"\nqwanticEventId'),
                     base.replace("qwanticEventId", 'estado: "activo"\nqwanticEventId'), AHORA) is None,
   "solo `estado` (filtro del gestor): no se publica")
ok(md.comparar_ficha(base.replace("qwanticEventId", "priceFrom: 16\nqwanticEventId"),
                     base.replace("qwanticEventId", 'priceFrom: 16.0\nqwanticEventId'), AHORA) is None,
   "solo `priceFrom` (ninguna página lo enseña): no se publica")
# `saleStart` solo es ruido si la fecha vieja y la nueva ya han pasado.
con_inicio = lambda f, s: ficha(f, extra=f"saleStart: {s}\n")
ok(md.comparar_ficha(con_inicio(fechas(HOY_19, MANANA), "2026-02-26T12:03"),
                     con_inicio(fechas(MANANA), '"2026-10-28T07:07"'), AHORA) is None,
   "se va la de las 19:00 y `saleStart` pasa al de la siguiente: no se publica")
ok(md.comparar_ficha(con_inicio(fechas(HOY_2130, MANANA), "2026-02-26T12:03"),
                     con_inicio(fechas(HOY_2130, MANANA), "2026-10-28T07:07"), AHORA) is None,
   "`saleStart` cambia entre dos fechas pasadas (la venta sigue abierta): no se publica")
ok(md.comparar_ficha(con_inicio(fechas(HOY_19, MANANA), "2026-02-26T12:03"),
                     con_inicio(fechas(MANANA), "2026-12-05T10:00"), AHORA) is not None,
   "`saleStart` pasa a una fecha futura (Qwantic retrasa la apertura): se publica")
ok(md.comparar_ficha(con_inicio(fechas(MANANA), "2026-12-01T21:00"),
                     con_inicio(fechas(MANANA), "2026-12-01T21:30"), AHORA) is not None,
   "`saleStart` pasa a dentro de veinte minutos: se publica")
ok(md.comparar_ficha(con_inicio(fechas(MANANA), "2026-02-26T12:03"),
                     con_inicio(fechas(MANANA), "pronto"), AHORA) is not None,
   "`saleStart` que no se entiende: se publica")
ok(md.comparar_ficha(con_inicio(fechas(MANANA), "2026-02-26T12:03"),
                     con_inicio(fechas(MANANA), "2026-12-01T22:XX"), AHORA) is not None,
   "`saleStart` con la hora mal escrita: se publica")
ok(md.comparar_ficha(con_inicio(fechas(MANANA), "2026-02-26T12:03"),
                     con_inicio(fechas(MANANA), "2026-10-28T07:07:00"), AHORA) is None,
   "`saleStart` pasada con segundos: no se publica")
ok(md.comparar_ficha(con_inicio(fechas(MANANA), "2026-02-26T12:03"),
                     con_inicio(fechas(MANANA), "2026-11-31T12:00"), AHORA) is not None,
   "`saleStart` en un día que no existe (31 de noviembre): se publica")
ok(md.comparar_ficha(con_inicio(fechas(MANANA), "2026-02-26T12:03"),
                     con_inicio(fechas(MANANA), "2026-11-30T25:90"), AHORA) is not None,
   "`saleStart` a una hora que no existe (25:90): se publica")
ok(md.comparar_ficha(con_inicio(fechas(MANANA), "2026-02-26T12:03"),
                     con_inicio(fechas(MANANA), "2026-12-01T21:10:59"), AHORA) is not None,
   "`saleStart` a las 21:10:59 cuando son las 21:10: todavía no ha pasado, se publica")
ok(md.comparar_ficha(ficha(fechas(HOY_19, MANANA)), con_inicio(fechas(MANANA), "2026-10-28T07:07"), AHORA) is not None,
   "`saleStart` aparece donde no había: se publica")

# 4. Ante la duda, se publica.
ok(md.comparar_ficha("sin cabecera", "sin cabecera.", AHORA) is not None, "ficha sin cabecera: se publica")
ok(md.comparar_ficha(base, base.replace("genres:\n  - Humor", "genres: [Humor"), AHORA) is not None, "YAML roto: se publica")
ok(md.comparar_ficha(ficha(fechas(("2026-12-0x", "19:00"), MANANA)), ficha(fechas(MANANA)), AHORA) is not None,
   "desaparece una fecha que no se entiende: se publica")
sin_hora = ficha('dates:\n  - date: "2026-12-01"\n  - date: "2026-12-02"\n')
ok(md.comparar_ficha(sin_hora, ficha('dates:\n  - date: "2026-12-02"\n'), AHORA) is not None,
   "una función de hoy sin hora no ha terminado hasta mañana: se publica")
ok(md.comparar_ficha(sin_hora, ficha('dates:\n  - date: "2026-12-02"\n'), "2026-12-02T08:23") is None,
   "...y al día siguiente ya no se publica")

print("\nHora de Madrid y cambio de hora")
ok(md.ya_empezada({"date": "2026-03-29", "time": "02:30"}, "2026-03-29T03:00"), "madrugada del cambio de marzo")
ok(not md.ya_empezada({"date": "2026-10-25", "time": "20:00"}, "2026-10-25T19:59"), "domingo del cambio de octubre, un minuto antes")
ok(md.ya_empezada({"date": "2026-12-01", "time": "9:05"}, "2026-12-01T09:05"), "hora con una cifra (9:05)")
import datetime  # noqa: E402
# El cron va en UTC (06-21): en invierno la última pasada es a las 22:23 de Madrid y en verano
# a las 23:23. Los dos caminos (zoneinfo y el cálculo a mano) tienen que dar lo mismo.
for utc, esperado in (("2026-12-01T21:23", "2026-12-01T22:23"), ("2026-07-01T21:23", "2026-07-01T23:23"),
                      ("2026-12-31T23:30", "2027-01-01T00:30"),
                      ("2026-03-29T00:59", "2026-03-29T01:59"), ("2026-03-29T01:00", "2026-03-29T03:00"),
                      ("2026-10-25T00:59", "2026-10-25T02:59"), ("2026-10-25T01:00", "2026-10-25T02:00")):
    t = datetime.datetime.fromisoformat(utc + "+00:00")
    ok(md.hora_de_madrid(t, con_zoneinfo=False) == esperado, f"{utc} UTC es {esperado} en Madrid (a mano)")
    try:
        from zoneinfo import ZoneInfo  # noqa: E402,F401
        ZoneInfo("Europe/Madrid")
        ok(md.hora_de_madrid(t) == esperado, f"{utc} UTC es {esperado} en Madrid (zoneinfo)")
    except Exception as e:  # sin base de husos en este equipo
        print(f"  (sin zoneinfo: {type(e).__name__})")
os.environ["AHORA_MADRID"] = "2026-12-01T23:23"
ok(md.ahora_en_madrid() == "2026-12-01T23:23", "AHORA_MADRID fija la hora para las pruebas")
del os.environ["AHORA_MADRID"]

print("\nPasada sobre un repositorio git, como en el workflow")
tmp = tempfile.mkdtemp(prefix="merece-")
try:
    def git(*a):
        return subprocess.run(["git", *a], cwd=tmp, capture_output=True, check=True, text=True).stdout
    def pasada():
        r = subprocess.run([sys.executable, os.path.join(_AQUI, "merece_despliegue.py"), "src/content/espectaculos"],
                           cwd=tmp, capture_output=True, text=True, env={**os.environ, "AHORA_MADRID": AHORA})
        return r.returncode, r.stdout
    git("init", "-q")
    git("config", "user.email", "prueba@example.invalid")
    git("config", "user.name", "Prueba")
    git("config", "core.autocrlf", "false")
    dst = os.path.join(tmp, "src", "content", "espectaculos")
    os.makedirs(dst)
    p = os.path.join(dst, "prueba.md")
    open(p, "w", encoding="utf-8", newline="\n").write(ficha(fechas(AYER, HOY_19, HOY_2130, MANANA)))
    git("add", "-A")
    git("commit", "-qm", "inicio")

    open(p, "w", encoding="utf-8", newline="\n").write(ficha(fechas(HOY_2130, MANANA)))
    rc, out = pasada()
    ok(rc == md.SOLO_RUIDO, f"solo funciones pasadas -> código {rc} (3 = no se publica)")
    open(p, "w", encoding="utf-8", newline="\n").write(ficha(fechas(HOY_2130, MANANA, SABADO)))
    rc, out = pasada()
    ok(rc == 0, f"pasadas + una nueva -> código {rc} (0 = se publica, y lleva las dos cosas)")
    open(p, "w", encoding="utf-8", newline="\n").write(ficha(fechas(AYER, HOY_19, HOY_2130, MANANA)))
    open(os.path.join(dst, "prueba.jpg"), "wb").write(b"\xff\xd8cartel")
    rc, out = pasada()
    ok(rc == 0, f"cartel nuevo -> código {rc}")
    os.remove(os.path.join(dst, "prueba.jpg"))
    open(os.path.join(dst, "alta.md"), "w", encoding="utf-8").write(ficha(fechas(SABADO), extra="draft: true\n"))
    rc, out = pasada()
    ok(rc == 0, f"ficha nueva (alta) -> código {rc}")
    os.remove(os.path.join(dst, "alta.md"))
    os.remove(p)
    rc, out = pasada()
    ok(rc == 0, f"ficha borrada -> código {rc}")
    git("checkout", "--", ".")
    rc, out = pasada()
    ok(rc == md.SOLO_RUIDO and "Sin cambios" in out, f"sin cambios no hay nada que publicar -> código {rc}")
    # Como mucho dos días sin publicar: con solo ruido, se publica igual si el último commit
    # tiene más de 48 horas.
    open(p, "w", encoding="utf-8", newline="\n").write(ficha(fechas(HOY_2130, MANANA)))
    for horas, esperado in ((47, md.SOLO_RUIDO), (49, 0)):
        subprocess.run(["git", "commit", "-q", "--amend", "--no-edit"], cwd=tmp, check=True, capture_output=True,
                       env={**os.environ, "GIT_COMMITTER_DATE": f"@{int(time.time()) - horas * 3600} +0000"})
        rc, out = pasada()
        ok(rc == esperado, f"solo ruido y el último commit de hace {horas} horas -> código {rc}")
    git("checkout", "--", ".")
    # Un fallo del guion (aquí, una ruta de git imposible) no puede dar el código de «solo
    # ruido»: el workflow publicaría como antes.
    open(p, "w", encoding="utf-8", newline="\n").write(ficha(fechas(HOY_2130, MANANA)))
    r = subprocess.run([sys.executable, os.path.join(_AQUI, "merece_despliegue.py"), "src/content/espectaculos"],
                       cwd=tempfile.gettempdir(), capture_output=True, text=True)
    ok(r.returncode not in (0, md.SOLO_RUIDO) or "Hay cambios reales" in r.stdout,
       f"fuera de un repositorio el guion falla con código {r.returncode}, que el workflow trata como publicar")
finally:
    shutil.rmtree(tmp, ignore_errors=True)

print("\n" + ("TODO BIEN" if not fallos else f"{fallos} FALLOS"))
sys.exit(1 if fallos else 0)
