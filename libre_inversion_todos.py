"""Libre Inversion en QA: corre la matriz de casos E2E (front por token) y arma
un resumen.md con veredicto, caso, pantalla final y FAIL de cada uno.

  python libre_inversion_todos.py [--paralelo 3] [--solo D1,P1] [--listar]

Cada caso es un `python -m colsubsidio_flow e2e ... --ambiente cert --slug
libre-inversion --hasta fin --rapido --headless`. No cancela casos. Las cedulas
se cambian en MATRIZ (prevalidar antes con prevalidar_qa.py --producto consumo).
"""
import argparse
import datetime as dt
import glob
import json
import os
import subprocess
import sys
import threading
from concurrent.futures import ThreadPoolExecutor

RAIZ = os.path.dirname(os.path.abspath(__file__))
EVID = os.path.join(RAIZ, "evidences")

# id, cedula, descripcion, opciones extra
MATRIZ = [
    ("D1", "79909545", "Dependiente, 1 empresa, oferta sin ajuste", []),
    ("D2", "1020766803", "Dependiente, ajuste de valor y plazo 2.500.000 / 36", ["--ajustar", "2500000:36"]),
    ("D3", "1018497769", "Dependiente con varias empresas", []),
    ("D4", "1018481397", "Dependiente con condicion medica Si (extraprima)", ["--respuesta", "si"]),
    ("P1", "35532371", "Pensionado, sin ajuste", []),
    ("P2", "37253196", "Pensionado, ajuste 2.000.000 / 48", ["--ajustar", "2000000:48"]),
    ("F1", "52846995", "Facultativo (girador DECEVAL nuevo)", []),
    ("C1", "1024539415", "Campana preaprobada de LI (398, GD1)", []),
    ("C2", "1030691913", "Campana en firme de LI (797, GD2)", []),
    # el front de Consumo no frena por ASCARD; la prevalidacion del E2E si
    ("C3", "41478750", "Campana en firme de LI con ASCARD cupo activo", ["--sin-prevalidar"]),
    ("R1", "31954943", "Retoma: corta en informacion-personal y vuelve a entrar", ["@retoma"]),
]


def evidencias(cedula):
    return set(glob.glob(os.path.join(EVID, "e2e_libre-inversion_%s_*" % cedula)))


def correr(cedula, extra, log):
    cmd = [sys.executable, "-m", "colsubsidio_flow", "e2e", "--documento", "CC:" + cedula,
           "--ambiente", "cert", "--entrada", "consumo", "--slug", "libre-inversion",
           "--rapido", "--headless"] + extra
    if "--hasta" not in extra:
        cmd += ["--hasta", "fin"]
    env = dict(os.environ, PYTHONIOENCODING="utf-8", PYTHONUTF8="1")
    antes = evidencias(cedula)
    with open(log, "a", encoding="utf-8") as f:
        f.write("\n$ %s\n" % " ".join(cmd))
        f.flush()
        rc = subprocess.call(cmd, cwd=RAIZ, env=env, stdout=f, stderr=subprocess.STDOUT,
                             timeout=45 * 60)
    nuevas = sorted(evidencias(cedula) - antes)
    return rc, (nuevas[-1] if nuevas else None)


def leer(carpeta):
    if not carpeta:
        return {}
    try:
        with open(os.path.join(carpeta, "validador.json"), encoding="utf-8") as f:
            v = json.load(f)
    except (OSError, ValueError):
        return {"carpeta": carpeta}
    lineas = [l for l in v.get("lineas", []) if isinstance(l, dict)]
    fails = [l for l in lineas if l.get("marca") == "FAIL"]
    warns = ["[%s] %s" % (l.get("seccion"), l.get("mensaje")) for l in lineas if l.get("marca") == "WARN"]
    return {"carpeta": carpeta, "veredicto": v.get("veredicto"), "caso": v.get("caso"),
            "caso_previo": v.get("caso_previo"), "llego_a": v.get("llego_a"),
            "conteo": v.get("conteo"), "duracion_s": v.get("duracion_s"),
            "fails": ["[%s] %s" % (l.get("seccion"), l.get("mensaje")) for l in fails],
            "warns": warns}


def caso(item, salida):
    cid, cedula, desc, extra = item
    log = os.path.join(salida, "%s_%s.log" % (cid, cedula))
    if extra == ["@retoma"]:
        rc1, c1 = correr(cedula, ["--hasta", "informacion-personal"], log)
        # la segunda entrada tiene caso a proposito: la prevalidacion la frenaria
        rc, c = correr(cedula, ["--sin-prevalidar"], log)
        r = leer(c)
        r["primera"] = leer(c1)
    else:
        rc, c = correr(cedula, extra, log)
        r = leer(c)
    r.update(id=cid, cedula=cedula, descripcion=desc, rc=rc, log=log)
    print("[%s] %s %s -> %s caso %s (%s)" % (dt.datetime.now().strftime("%H:%M"), cid, cedula,
          r.get("veredicto"), r.get("caso"), r.get("llego_a")), flush=True)
    return r


def resumen(resultados, salida):
    filas = ["# Libre Inversion en QA: matriz E2E (%s)" % dt.date.today().isoformat(), "",
             "| Id | Cedula | Caso de prueba | Veredicto | Caso Bizagi | Llego a | Conteo |",
             "|---|---|---|---|---|---|---|"]
    for r in resultados:
        filas.append("| %s | %s | %s | %s | %s | %s | %s |" % (
            r["id"], r["cedula"], r["descripcion"], r.get("veredicto") or "SIN REPORTE (rc %s)" % r["rc"],
            r.get("caso") or "", r.get("llego_a") or "", json.dumps(r.get("conteo") or {}, ensure_ascii=False)))
    filas.append("")
    for r in resultados:
        filas.append("## %s %s - %s" % (r["id"], r["cedula"], r["descripcion"]))
        if r.get("primera"):
            p = r["primera"]
            filas.append("- Primera entrada: %s, caso %s, llego a %s" % (p.get("veredicto"), p.get("caso"), p.get("llego_a")))
            filas.append("- Retoma: caso previo %s" % r.get("caso_previo"))
        for f in r.get("fails") or []:
            filas.append("- FAIL: %s" % f)
        filas.append("- Evidencia: %s" % (r.get("carpeta") or "(sin carpeta)"))
        filas.append("- Log: %s" % r["log"])
        filas.append("")
    with open(os.path.join(salida, "resumen.md"), "w", encoding="utf-8") as f:
        f.write("\n".join(filas))
    with open(os.path.join(salida, "resultado.json"), "w", encoding="utf-8") as f:
        json.dump(resultados, f, ensure_ascii=False, indent=2)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--paralelo", type=int, default=3)
    ap.add_argument("--solo", help="ids separados por coma")
    ap.add_argument("--listar", action="store_true")
    a = ap.parse_args()
    matriz = [m for m in MATRIZ if not a.solo or m[0] in a.solo.split(",")]
    if a.listar:
        for m in matriz:
            print(m[0], m[1], m[2], " ".join(m[3]))
        return
    salida = os.path.join(EVID, "e2e_libre-inversion_matriz_%s" % dt.datetime.now().strftime("%Y-%m-%d_%H%M%S"))
    os.makedirs(salida, exist_ok=True)
    print("Salida:", salida, flush=True)
    with ThreadPoolExecutor(max_workers=a.paralelo) as ex:
        resultados = list(ex.map(lambda m: caso(m, salida), matriz))
    resumen(resultados, salida)
    print("Resumen:", os.path.join(salida, "resumen.md"))


if __name__ == "__main__":
    main()
