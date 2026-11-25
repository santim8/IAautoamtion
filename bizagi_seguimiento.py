#!/usr/bin/env python3
"""Pestaña "Seguimiento" de un caso de Bizagi, sin navegador.

    python bizagi_seguimiento.py 332265 [332263 ...] [--json] [--md DIR]

Es lo que muestra el portal en el resumen del caso, pestaña Seguimiento:
  Encabezado                         numero, creador, fecha de creacion, estado
  Trazabilidad                       actividad/evento, usuario, fecha inicio, fecha final, duracion
  Historial Observaciones
  Historico Resultado Integraciones  nombre de la integracion, resultado (HTTP), detalle
Todo sale del formulario global del caso: POST /Rest/Handlers/Render con
h_action=LOADFORM&h_idCase=<caso> (la misma llamada que hace el portal).
Solo lectura. --md deja seguimiento_<caso>.md en DIR; --json imprime el JSON.
"""
import argparse
import json
import os
import sys
from datetime import datetime

import bizagi_api as bapi

PESTANA = "Seguimiento"
ENCABEZADO = "Encabezado"


def _fecha(v):
    """'11/24/2026 19:30:47' -> '24/11/2026 19:30:47' (lo demas igual)."""
    if isinstance(v, str):
        for fmt in ("%m/%d/%Y %H:%M:%S", "%m/%d/%Y %H:%M", "%m/%d/%Y"):
            try:
                return datetime.strptime(v, fmt).strftime(fmt.replace("%m/%d", "%d/%m"))
            except ValueError:
                pass
    return v


def _valor(v):
    """Valores de Bizagi a texto: combos llegan como [[id, texto]]."""
    if isinstance(v, list):
        partes = [str(x[1]) if isinstance(x, list) and len(x) > 1 else _valor(x) for x in v]
        return ", ".join(p.strip() for p in partes)
    if isinstance(v, dict):
        return str(v.get("label") or v.get("value") or v.get("displayValue") or "")
    if isinstance(v, bool):
        return "Sí" if v else "No"
    if v is None:
        return ""
    return str(_fecha(v)).strip()


def _buscar(nodo, cond, acc):
    if isinstance(nodo, dict):
        if cond(nodo):
            acc.append(nodo)
        for v in nodo.values():
            _buscar(v, cond, acc)
    elif isinstance(nodo, list):
        for v in nodo:
            _buscar(v, cond, acc)
    return acc


def _props(n):
    return n.get("properties") or {}


def _tabla(grid):
    """grid = nodo {"properties": {type: grid, data}, "elements": [columnas]}."""
    p = _props(grid)
    columnas = [_props(e.get("render") or {}).get("displayName", "")
                for e in grid.get("elements") or []]
    filas = []
    for r in (p.get("data") or {}).get("rows") or []:
        vals = [_valor(x) for x in r[1:]]
        filas.append(dict(zip(columnas or ["col%d" % i for i in range(len(vals))], vals)))
    return {"nombre": p.get("displayName", ""), "xpath": p.get("xpath"), "columnas": columnas,
            "filas": filas}


def leer(bz, id_caso):
    forma = bz.pedir("POST", "/Rest/Handlers/Render", datos={
        "h_action": "LOADFORM", "h_devicetype": "0", "h_devicecode": "1920x1080",
        "h_idCase": str(id_caso)})
    # encabezado: los controles del grupo "Encabezado"
    encabezado = {}
    for g in _buscar(forma, lambda n: _props(n).get("type") == "group"
                     and _props(n).get("displayName") == ENCABEZADO, []):
        for c in _buscar(g.get("elements") or [], lambda n: "properties" in n
                         and "value" in _props(n) and _props(n).get("displayName"), []):
            encabezado[_props(c)["displayName"]] = _valor(_props(c).get("value"))
    # tablas de la pestaña Seguimiento (si no esta, todas las tablas con datos)
    pestanas = _buscar(forma, lambda n: _props(n).get("type") == "tabItem"
                       and _props(n).get("displayName") == PESTANA, [])
    raiz = pestanas[0] if pestanas else forma
    tablas = [_tabla(g) for g in _buscar(raiz, lambda n: _props(n).get("type") == "grid", [])]
    return {"caso": str(id_caso), "encabezado": encabezado, "tablas": tablas,
            "pestana_encontrada": bool(pestanas)}


def _anchos(t):
    cols = t["columnas"] or (list(t["filas"][0]) if t["filas"] else [])
    return cols, [max([len(c)] + [len(f.get(c, "")) for f in t["filas"]]) for c in cols]


def texto(s):
    out = ["=== Caso %s ===" % s["caso"]]
    for k, v in s["encabezado"].items():
        out.append("  %s: %s" % (k, v))
    for t in s["tablas"]:
        out.append("\n  %s (%d)" % (t["nombre"], len(t["filas"])))
        if not t["filas"]:
            out.append("    No hay registros")
            continue
        cols, anchos = _anchos(t)
        out.append("    " + "  ".join(c.ljust(a) for c, a in zip(cols, anchos)))
        for f in t["filas"]:
            out.append("    " + "  ".join(f.get(c, "").ljust(a) for c, a in zip(cols, anchos)))
    return "\n".join(out)


def markdown(s):
    out = ["# Seguimiento del caso %s" % s["caso"], ""]
    if s["encabezado"]:
        out += ["| Dato | Valor |", "|---|---|"] + ["| %s | %s |" % (k, v) for k, v in s["encabezado"].items()]
    for t in s["tablas"]:
        out += ["", "## %s" % t["nombre"], ""]
        if not t["filas"]:
            out.append("No hay registros.")
            continue
        cols, _ = _anchos(t)
        out += ["| " + " | ".join(cols) + " |", "|" + "---|" * len(cols)]
        out += ["| " + " | ".join(f.get(c, "").replace("|", "/") for c in cols) + " |" for f in t["filas"]]
    return "\n".join(out) + "\n"


def main(argv=None):
    try:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    except AttributeError:
        pass
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("casos", nargs="+")
    ap.add_argument("--json", action="store_true", help="imprime el JSON en vez de las tablas")
    ap.add_argument("--md", metavar="DIR", help="deja seguimiento_<caso>.md en DIR")
    a = ap.parse_args(argv)
    bz = bapi.Bizagi()
    bz.asegurar()
    todos = [leer(bz, c) for c in a.casos]
    if a.json:
        print(json.dumps(todos, ensure_ascii=False, indent=1))
    else:
        print("\n\n".join(texto(s) for s in todos))
    if a.md:
        os.makedirs(a.md, exist_ok=True)
        for s in todos:
            ruta = os.path.join(a.md, "seguimiento_%s.md" % s["caso"])
            with open(ruta, "w", encoding="utf-8") as f:
                f.write(markdown(s))
            print("Markdown: %s" % os.path.abspath(ruta))
    return todos


if __name__ == "__main__":
    main()
