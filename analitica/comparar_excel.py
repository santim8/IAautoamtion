#!/usr/bin/env python3
"""
Compara los eventos que capturo un E2E (analitica.json de la evidencia) con el
Excel de analitica ("Modelo de datos Consolidado - Ecosistema de Creditos").

  python analitica/comparar_excel.py <evidencia>/analitica.json "<ruta al .xlsx>" [--md salida.md]

El Excel manda sobre los modelo_de_datos[*].json del repo (que van detras): por
cada evento capturado busca la fila del Excel que mejor le casa (eventName y
literales como seccion) y lista lo que falta, lo que sobra y los valores que no
cumplen. Al final, las filas del Excel que no salieron en la corrida.

Convenciones del Excel (hoja "Modelo de Datos", encabezados en la fila 5):
  {{x}}                       dinamico: tiene que venir y no vacio
  texto{{[a|b]}} / {{x}}      plantilla: prefijo fijo + enum o cualquier cosa
  [a | b] / [a || b]          enum; se puede anidar: [cupo_credito| credito_[mujeres|...]]
  lo demas                    constante
Reglas de las observaciones: numero_documento, nit, email y celular en Base64;
error_message/cod_error/regla_error en NA si la validacion no fallo; timestamp
DD-MM-YYYY HH:MM:SS.
"""
import argparse
import base64
import json
import re
import sys

SENSIBLES = ("numero_documento", "nit", "email", "celular")
ERRORES = ("error_message", "cod_error", "regla_error")
UTM = ("utm_source", "utm_medium", "utm_campaign")
TIMESTAMP = re.compile(r"^\d{2}-\d{2}-\d{4} \d{2}:\d{2}:\d{2}$")


# ----------------------------- Excel ---------------------------------------
def leer_excel(ruta):
    import openpyxl
    from openpyxl.utils import column_index_from_string as ci
    ws = openpyxl.load_workbook(ruta, data_only=True)["Modelo de Datos"]
    cols = {c.column: c.value for c in ws[5] if c.value}
    filas, seccion = [], None
    for r in range(6, ws.max_row + 1):
        celda = lambda col: ws.cell(r, ci(col)).value  # noqa: E731
        seccion = celda("B") or seccion
        if celda("D") in (None, ""):
            continue
        params, c = [], ci("E")
        while c < ci("BG"):
            p, v = ws.cell(r, c).value, ws.cell(r, c + 1).value
            if cols.get(c) == "Parámetro" and p not in (None, ""):
                params.append((str(p).strip(), "" if v is None else str(v).strip()))
            c += 2
        extra = {cols[c]: str(ws.cell(r, c).value) for c in range(ci("BG"), ws.max_column + 1)
                 if cols.get(c) and ws.cell(r, c).value not in (None, "")}
        filas.append({"fila": r, "seccion": str(seccion or "").strip(), "num": str(celda("C") or ""),
                      "evento": str(celda("D")).strip(), "params": params,
                      "estado_qa": extra.get("Estado QA"), "fecha_qa": extra.get("Fecha QA")})
    return filas


def etiqueta(fila):
    return "%s %s" % (fila["seccion"], fila["num"])


# ----------------------------- patrones -------------------------------------
def a_regex(patron):
    """[a|b], anidados y {{x}} / {{[a|b]}} a una regex de coincidencia total."""
    out, i, n = "", 0, len(patron)
    while i < n:
        if patron.startswith("{{", i):
            fin = patron.find("}}", i)
            dentro = patron[i + 2:fin].strip()
            out += a_regex(dentro)[1:-1] if dentro.startswith("[") else ".+"
            i = fin + 2
        elif patron[i] == "[":
            out += "(?:"
            i += 1
        elif patron[i] == "]":
            out += ")"
            i += 1
        elif patron[i] == "|":
            while i < n and patron[i] in "| ":
                i += 1
            out = out.rstrip() + "|"
        elif patron[i] == " " and (i + 1 < n and patron[i + 1] in "|]" or out.endswith(("|", "(?:"))):
            i += 1                      # espacios alrededor de | y [ ]
        else:
            out += re.escape(patron[i])
            i += 1
    return "^" + out + "$"


def tipo(valor):
    if re.fullmatch(r"\{\{[^\[\]{}]*\}\}", valor) or valor == "":
        return "dinamico"
    if "{{" in valor or "[" in valor:
        return "patron"
    return "constante"


def cumple(valor_spec, valor):
    t = tipo(valor_spec)
    if t == "dinamico":
        return valor not in (None, "")
    if t == "patron":
        return re.match(a_regex(valor_spec), str(valor)) is not None
    return str(valor) == valor_spec


def es_b64(v):
    try:
        d = base64.b64decode(str(v), validate=True).decode("utf-8")
        return base64.b64encode(d.encode()).decode() == str(v)
    except Exception:
        return False


# ----------------------------- cruce ----------------------------------------
def puntaje(p, fila):
    """None si contradice un literal; si no, cuantos literales casan."""
    nombre = p.get("eventName") or p.get("event")
    if not cumple(fila["evento"], nombre):
        return None
    pts = 1
    for k, v in fila["params"]:
        if tipo(v) == "constante" and k in p:
            if str(p[k]) != v:
                return None
            pts += 1
        elif tipo(v) == "patron" and k in ("seccion", "title") and k in p:
            if not cumple(v, p[k]):
                return None
            pts += 1
    return pts


def mejor_fila(p, filas):
    puntos = [(puntaje(p, f), f) for f in filas]
    puntos = [(s, f) for s, f in puntos if s is not None]
    if not puntos:
        return []
    tope = max(s for s, _ in puntos)
    empatadas = [f for s, f in puntos if s == tope]
    # 2A/2B/2C/4A y Politicas 1A/1B solo se distinguen por los campos que
    # traen: gana la fila con menos faltantes + sobrantes
    def distancia(f):
        faltan, _utm, sobran, _malos = diferencias(p, f)
        return len(faltan) + len(sobran)
    minimo = min(distancia(f) for f in empatadas)
    return [f for f in empatadas if distancia(f) == minimo]


def diferencias(p, fila):
    esperados = dict(fila["params"])
    faltan = [k for k in esperados if k not in p and k not in UTM]
    faltan_utm = [k for k in esperados if k not in p and k in UTM]
    sobran = [k for k in p if k not in esperados and k not in ("event", "eventName")]
    malos = []
    for k, v in fila["params"]:
        if k in p and not cumple(v, p[k]):
            malos.append("%s=%r (Excel: %s)" % (k, p[k], v))
    for k in SENSIBLES:
        if k in p and p[k] not in ("", "NA") and not es_b64(p[k]):
            malos.append("%s sin Base64 (%r)" % (k, p[k]))
    if "timestamp" in p and not TIMESTAMP.match(str(p["timestamp"])):
        malos.append("timestamp %r no es DD-MM-YYYY HH:MM:SS" % p["timestamp"])
    if str(p.get("label", "")).lower() == "exitoso":
        con_error = [k for k in ERRORES if k in p and str(p[k]) not in ("NA", "")]
        if con_error:
            malos.append("label exitoso con %s distinto de NA" % ", ".join(con_error))
    if str(p.get("label", "")).lower() == "fallido":
        vacios = [k for k in ERRORES if str(p.get(k, "NA")) in ("NA", "")]
        if vacios:
            malos.append("label fallido sin detalle en %s" % ", ".join(vacios))
    return faltan, faltan_utm, sobran, malos


def comparar(eventos, filas):
    salida, vistas = [], set()
    for ev in eventos:
        if ev.get("duplicado"):
            continue
        p = ev["payload"]
        candidatas = mejor_fila(p, filas)
        fila = candidatas[0] if candidatas else None
        r = {"n": ev["n"], "pantalla": ev.get("pantalla"), "payload": p,
             "excel": " / ".join(etiqueta(f) for f in candidatas) or None,
             "estado_qa": fila and fila["estado_qa"], "spec_repo": ev.get("spec"),
             "errores_repo": ev.get("errores") or []}
        if fila:
            vistas.update(f["fila"] for f in candidatas)
            r["faltan"], r["faltan_utm"], r["sobran"], r["malos"] = diferencias(p, fila)
        salida.append(r)
    no_vistas = [f for f in filas if f["fila"] not in vistas]
    return salida, no_vistas


# ----------------------------- salida ---------------------------------------
def describir(p):
    return "%s / %s" % (p.get("eventName") or p.get("event"), p.get("seccion") or p.get("title") or "-")


def markdown(salida, no_vistas, origen, excel):
    out = ["# Eventos capturados contra el Excel de analítica", "",
           "- Corrida: `%s`" % origen, "- Excel: `%s`" % excel, ""]
    out += ["| # | Pantalla | Evento | producto | Fila del Excel | Diferencias con el Excel | JSON del repo |",
            "|---|---|---|---|---|---|---|"]
    for r in salida:
        p = r["payload"]
        if r["excel"] is None:
            dif = "**no está en el Excel**"
        else:
            partes = []
            if r["faltan"]:
                partes.append("faltan: " + ", ".join(r["faltan"]))
            if r["malos"]:
                partes.append("; ".join(r["malos"]))
            if r["sobran"]:
                partes.append("sobran: " + ", ".join(r["sobran"]))
            if r["faltan_utm"]:
                partes.append("sin utm_*")
            dif = "<br>".join(partes) or "OK"
        repo = "sin spec" if r["spec_repo"] is None else (
            "; ".join(r["errores_repo"]) if r["errores_repo"] else "OK (%s)" % r["spec_repo"])
        out.append("| %d | %s | `%s` | %s | %s | %s | %s |" % (
            r["n"], r["pantalla"] or "-", describir(p), p.get("producto", "-"),
            r["excel"] or "-", dif.replace("|", "\\|"), repo.replace("|", "\\|")))
    out += ["", "## Filas del Excel que no salieron en esta corrida", ""]
    out += ["- %s `%s` (fila %d, QA: %s)" % (etiqueta(f), f["evento"], f["fila"], f["estado_qa"] or "sin probar")
            for f in no_vistas]
    return "\n".join(out) + "\n"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("analitica", help="analitica.json de una evidencia del E2E")
    ap.add_argument("excel", help="Modelo de datos Consolidado - Ecosistema de Creditos (N).xlsx")
    ap.add_argument("--md", help="escribe la tabla en este archivo")
    args = ap.parse_args()
    eventos = json.load(open(args.analitica, encoding="utf-8"))
    salida, no_vistas = comparar(eventos, leer_excel(args.excel))
    texto = markdown(salida, no_vistas, args.analitica, args.excel)
    if args.md:
        open(args.md, "w", encoding="utf-8").write(texto)
        print("Escrito %s" % args.md)
    else:
        sys.stdout.write(texto)


if __name__ == "__main__":
    main()
