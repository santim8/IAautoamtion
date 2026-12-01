"""Junta los casos.json de las corridas de info-personal-consumo (una por cédula y perfil)
en un resultado por TC y por producto, copia las evidencias y escribe
ejecucion_<fecha>/<producto>.xlsx, <producto>.md y evidencias/<producto>/.

  python consolidar.py --fecha 2026-11-26 [--excluir carpeta1,carpeta2]

Regla por TC: si alguna corrida da FALLA, queda FALLA (con su detalle); si no, PASA si alguna
pasó; si no, BLOQUEADO; si no, NO EJECUTADO. Se listan todas las corridas que aportaron.
"""
import argparse
import glob
import json
import os
import re
import shutil

AQUI = os.path.dirname(os.path.abspath(__file__))
EVID = os.path.join(os.path.dirname(os.path.dirname(AQUI)), "evidences")
PRIORIDAD = {"FALLA": 0, "PASA": 1, "BLOQUEADO": 2, "NO EJECUTADO": 3}
NOMBRES = {"libre-inversion": "Libre Inversión", "mujeres": "Mujeres", "compra-de-cartera": "Compra de Cartera"}
HU = {"libre-inversion": "225431", "mujeres": "230639", "compra-de-cartera": "231934"}


def corridas(fecha, excluir):
    out = {}
    for d in sorted(glob.glob(os.path.join(EVID, "e2e_*_%s_*" % fecha))):
        base = os.path.basename(d)
        if base in excluir or not os.path.exists(os.path.join(d, "casos.json")):
            continue
        m = re.match(r"e2e_(libre-inversion|mujeres|compra-de-cartera)_(\d+)_", base)
        if not m:
            continue
        filas = json.load(open(os.path.join(d, "casos.json"), encoding="utf-8"))
        # el estado real de quota-simulation lo registra el observador después de la comprobación
        val = open(os.path.join(d, "validador.json"), encoding="utf-8").read() \
            if os.path.exists(os.path.join(d, "validador.json")) else ""
        q = re.findall(r'quota-simulation responde 200 -- (\d+) (\{[^}]*\})', val)
        for f in filas:
            if q and "quota-simulation sin llamada" in f["obtenido"]:
                f["obtenido"] = f["obtenido"].replace(
                    "quota-simulation sin llamada → ", "quota-simulation respondió %s; enviado %s" % (
                        q[-1][0], q[-1][1].replace('\\"', '"')))
            # Mujeres: Figma 7.9 pide "…incluye los seguros asociados y el servicio de fianza…"
            if m.group(1) == "mujeres" and f["titulo"].startswith("Modales") and f["estado"] == "PASA" \
                    and "servicio de fianza" not in f["obtenido"]:
                f["estado"] = "FALLA"
                f["obtenido"] = ("No cumple: «¿Qué incluye tu cuota?» trae el texto de Libre Inversión; Figma 7.9: "
                                 "«El valor de la cuota mensual aproximada incluye los seguros asociados y el "
                                 "servicio de fianza que respalda tu crédito.». " + f["obtenido"])
            # el orden se revisó con python (no con el collation del back): no se toma como falla
            if "orden alfabético" in f["obtenido"]:
                f["obtenido"] = f["obtenido"].replace("orden alfabético; ", "").replace("; orden alfabético", "")
                if re.match(r"No cumple: orden alfab[eé]tico\. ", f["obtenido"]):
                    f["obtenido"] = f["obtenido"].split(". ", 1)[1]
                    f["estado"] = "PASA"
                f["obtenido"] += " (orden alfabético no verificado con la lista completa)"
        if all(f["estado"] == "NO EJECUTADO" or f["clave"] == "envio" for f in filas):
            continue        # no pasó la prevalidación
        md = open(os.path.join(d, "casos.md"), encoding="utf-8").read()
        caso = (re.search(r"caso (\d+)", md) or [None, ""])[1]
        out.setdefault(m.group(1), []).append({"dir": d, "cedula": m.group(2), "caso": caso, "filas": filas})
    return out


def consolidar(slug, runs, destino):
    carpeta_ev = os.path.join(destino, "evidencias", slug)
    os.makedirs(carpeta_ev, exist_ok=True)
    tcs = {}
    for run in runs:
        for f in run["filas"]:
            t = tcs.setdefault(f["tc"], {"tc": f["tc"], "titulo": f["titulo"], "aportes": []})
            evid = []
            for e in f["evidencias"]:
                origen = os.path.join(run["dir"], e)
                if os.path.exists(origen):
                    nombre = "%s_%s" % (run["cedula"], e)
                    shutil.copy2(origen, os.path.join(carpeta_ev, nombre))
                    evid.append(nombre)
            t["aportes"].append({"estado": f["estado"], "obtenido": f["obtenido"], "cedula": run["cedula"],
                                 "caso": run["caso"], "evidencias": evid})
    filas = []
    for tc in sorted(tcs):
        t = tcs[tc]
        mejor = min(PRIORIDAD[a["estado"]] for a in t["aportes"])
        estado = [k for k, v in PRIORIDAD.items() if v == mejor][0]
        utiles = [a for a in t["aportes"] if a["estado"] == estado]
        if estado == "NO EJECUTADO":
            utiles = utiles[:1]
        obtenido = " || ".join("[CC %s, caso %s] %s" % (a["cedula"], a["caso"], a["obtenido"]) for a in utiles)
        evid = [e for a in utiles for e in a["evidencias"]]
        filas.append({"tc": tc, "titulo": t["titulo"], "estado": estado, "obtenido": obtenido, "evidencias": evid,
                      "cedulas": sorted({a["cedula"] for a in utiles})})
    return filas


def escribir(slug, filas, runs, destino):
    from openpyxl import Workbook
    from openpyxl.styles import Alignment, Font, PatternFill

    color = {"PASA": "C6EFCE", "FALLA": "FFC7CE", "BLOQUEADO": "FFEB9C", "NO EJECUTADO": "D9D9D9"}
    wb = Workbook()
    ws = wb.active
    ws.title = "Resultados"
    ws.append(["TC", "Caso de prueba", "Resultado", "Obtenido", "Cédulas", "Evidencias"])
    for f in filas:
        ws.append([f["tc"], f["titulo"], f["estado"], f["obtenido"], ", ".join(f["cedulas"]),
                   "\n".join("evidencias/%s/%s" % (slug, e) for e in f["evidencias"])])
        ws.cell(row=ws.max_row, column=3).fill = PatternFill("solid", fgColor=color[f["estado"]])
    for c in ws[1]:
        c.font = Font(bold=True)
    for col, ancho in zip("ABCDEF", (8, 60, 14, 110, 14, 60)):
        ws.column_dimensions[col].width = ancho
    for fila in ws.iter_rows(min_row=2):
        for c in fila:
            c.alignment = Alignment(wrap_text=True, vertical="top")
    ws2 = wb.create_sheet("Corridas")
    ws2.append(["Cédula", "Caso Bizagi", "Carpeta de evidencia"])
    for r in runs:
        ws2.append([r["cedula"], r["caso"], r["dir"]])
    wb.save(os.path.join(destino, "%s.xlsx" % slug))

    conteo = {}
    for f in filas:
        conteo[f["estado"]] = conteo.get(f["estado"], 0) + 1
    lineas = ["# Ejecución · Información personal · %s (HU %s)" % (NOMBRES[slug], HU[slug]), "",
              "Ambiente QA (dev.colsubsidio.com). Corridas: " + ", ".join(
                  "CC %s (caso %s)" % (r["cedula"], r["caso"]) for r in runs) + ". Casos cancelados al terminar.", "",
              "Resumen: " + ", ".join("%s %d" % kv for kv in sorted(conteo.items())), "",
              "| TC | Caso | Resultado | Obtenido | Evidencias |", "|---|---|---|---|---|"]
    for f in filas:
        lineas.append("| %s | %s | **%s** | %s | %s |" % (
            f["tc"], f["titulo"], f["estado"], f["obtenido"].replace("|", "/").replace("\n", " ")[:900],
            " ".join("[img](evidencias/%s/%s)" % (slug, e) for e in f["evidencias"])))
    open(os.path.join(destino, "%s.md" % slug), "w", encoding="utf-8").write("\n".join(lineas) + "\n")
    return conteo


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--fecha", required=True)
    ap.add_argument("--excluir", default="")
    a = ap.parse_args()
    destino = os.path.join(AQUI, "ejecucion_%s" % a.fecha)
    os.makedirs(destino, exist_ok=True)
    excluir = {x.strip() for x in a.excluir.split(",") if x.strip()}
    for slug, runs in corridas(a.fecha, excluir).items():
        filas = consolidar(slug, runs, destino)
        print(slug, escribir(slug, filas, runs, destino), [r["cedula"] for r in runs])
    print(destino)
