"""Valida por servicios (QA, solo lectura) la data de Consumo pedida por perfil.

  python validar_data_consumo.py "RUTA.xlsx" [--hilos 4] [--sin-ciam] [--sin-bizagi] [--solo LI-01,MU-03]

Columnas esperadas del Excel (primera hoja): # | Producto | Perfil | Tipo Documento |
Número documento | Nombre | Estado afiliación | NIT EMPRESA | NOMBRE EMPRESA.

Por fila consulta, en QA (dev.colsubsidio.com, back platform-test-*):
- SAP crudo (Apigee validador v2): estado, tipo de trabajador, género, edad,
  empresas VIGEN con NIT e ingreso (afiliacion.salario).
- Las validaciones del front para el producto de la fila (grupoProducto CONSUMO,
  idProducto 1 Libre Inversión, 72 Mujeres, 2 Compra de Cartera): SAP v2, SIIF
  y ASCARD (este último solo informa: el front de Consumo no lo llama).
- SAP interna v1 (la que corre Bizagi después de políticas).
- Campañas (internal v1): solo las vigentes; el subproducto debe ser el de la fila.
- Casos en curso en el Bizagi de QA y cuenta CIAM (Gigya).
Cruza todo con lo que pide el perfil y deja informe.md e informe.json en
evidences/data-consumo_<fecha>/. No crea casos ni cambia nada.

El convenio de libranza no tiene servicio propio en QA (convenios-libranza da 404
en Apigee): lo resuelve Bizagi al crear el caso, así que aquí sale "no verificable".
"""
import argparse
import json
import os
import re
import sys
import threading
import time
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime

REPO = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, REPO)

import openpyxl  # noqa: E402

import bizagi_api  # noqa: E402
import usuarios as u  # noqa: E402

SMMLV = 1750905  # 2026, decretos 1469 de 2025 y 159 de 2026
ID_PRODUCTO = {"Libre Inversión": "1", "Mujeres": "72", "Compra de Cartera": "2"}
TIPO_DOC = {"CC": "CO1C", "CE": "CO1E"}
TIPO_CAMP = {"CC": "1", "CE": "2"}
TRABAJADOR = {"D": ("ZTRA", "Dependiente"), "I": ("ZAIN", "Independiente"),
              "P": ("ZAPE", "Pensionado"), "F": ("ZAFA", "Facultativo")}
GENERO = {"1": "mujer", "2": "hombre"}
_print = threading.Lock()


def log(*a):
    with _print:
        print(*a, flush=True)


# ----------------------------------------------------------------- perfil
def esperado(producto, perfil):
    p = perfil.lower()
    exp = {}
    for clave, patron in (("I", r"independiente"), ("P", r"pensionad"),
                          ("F", r"facultativ"), ("D", r"dependiente")):
        if re.search(patron, p):
            exp["tipo"] = clave
            break
    if producto == "Mujeres" or "mujer" in p:
        exp["genero"] = "1"
    elif "hombre" in p:
        exp["genero"] = "2"
    m = re.search(r"(\d+) empresas?", p)
    if m:
        exp["empresas"] = (int(m.group(1)), "o más" in p)
    if "1 a 2 smmlv" in p:
        exp["ingreso"] = (1, 2)
    elif "10 smmlv o más" in p:
        exp["ingreso"] = (10, None)
    elif "mesada de 1 smmlv" in p:
        exp["ingreso"] = (1, 1.5)
    if "preaprobada" in p:
        exp["campana"] = "1"
    elif "en firme" in p:
        exp["campana"] = "2"
    if re.search(r"libranza s\b", p):
        exp["campana_libranza"] = "S"
    if "convenio" in p:
        exp["convenio"] = True
    if "empresa registrada en sap" in p:
        exp["empresa_sap"] = True
    return exp


def leer_excel(ruta):
    wb = openpyxl.load_workbook(ruta, data_only=True, read_only=True)
    ws = wb.worksheets[0]
    filas = []
    for row in ws.iter_rows(min_row=2, values_only=True):
        if not row or not row[0]:
            continue
        cel = ["" if v is None else str(v).strip() for v in row[:9]]
        nits = [re.sub(r"\D", "", n) for n in cel[7].split("/") if re.sub(r"\D", "", n)]
        filas.append({"id": cel[0], "producto": cel[1], "perfil": cel[2].rstrip("-").strip(),
                      "tipo": cel[3].upper(), "numero": re.sub(r"\D", "", cel[4]),
                      "nombre": cel[5], "estado_excel": cel[6], "nits_excel": nits,
                      "empresas_excel": cel[8]})
    return filas


# --------------------------------------------------------------- servicios
def validacion(va, url, headers, body):
    """(estado, motivo, resultadoValidacion) o ("SIN DATO", detalle, None)."""
    try:
        status, cuerpo = u._pedir(va, "POST", url, timeout=60, headers=headers, body=body)
    except u.Fallo as e:
        return "SIN DATO", str(e), None
    res = cuerpo.get("resultadoValidacion") if isinstance(cuerpo, dict) else None
    if status == 200 and isinstance(res, dict):
        err = res.get("datosError") or {}
        motivo = " / ".join(x for x in (err.get("codigoErrorValidacion"),
                                        err.get("reglaErrorValidacion")
                                        or err.get("descripcionErrorValidacion")) if x)
        return res.get("estado") or "?", motivo, res
    texto = cuerpo if isinstance(cuerpo, str) else json.dumps(cuerpo, ensure_ascii=False)
    if "<html" in texto.lower():
        texto = "pagina HTML"
    return "SIN DATO", "HTTP %s %s" % (status, texto[:120]), None


def sap_crudo(va, doc, numero):
    try:
        status, cuerpo = u._pedir(va, "GET", va.BASE_APIGEE + "/api/v2/afiliacion/validador",
                                  timeout=40, headers={"Authorization": "Bearer %s" % va.token_apigee()},
                                  params={"numeroId": numero, "tipoId": doc})
    except u.Fallo as e:
        return {"error": str(e)}
    datos = cuerpo.get("data") if isinstance(cuerpo, dict) else None
    if status != 200 or not isinstance(datos, list):
        return {"error": "HTTP %s" % status}
    if not datos:
        return {"no_existe": True}
    d = datos[0]
    af = d.get("afiliado") or {}
    afi = af.get("afiliacion") or {}
    comp = ((d.get("empleadores") or {}).get("companias")) or []
    empresas = [{"nit": re.sub(r"\D", "", str(c.get("numberoDocumento") or c.get("numeroDocumento") or "")),
                 "nombre": (c.get("nombre") or "").strip(), "estado": c.get("estado"),
                 "principal": bool(c.get("empresaPrincipal")), "salario": c.get("salario")}
                for c in comp if isinstance(c, dict)]
    try:
        ingreso = float(afi.get("salario") or 0)
    except ValueError:
        ingreso = 0.0
    return {"estado": af.get("estado"), "tipoTrabajador": afi.get("tipoTrabajador"),
            "grupo": afi.get("grupo"), "categoria": afi.get("categoria"),
            "genero": af.get("genero"), "edad": af.get("edad"), "ingreso": ingreso,
            "empresas": empresas}


def campanas(va, tipo, numero):
    try:
        status, cuerpo = u._pedir(
            va, "GET", va.BASE_INT + "/loans/eligibility/internal/v1/campaigns/%s/%s"
            % (TIPO_CAMP[tipo], numero), timeout=40,
            headers={"x-api-key": va._secreto("api_key_card_validations")})
    except u.Fallo as e:
        return {"error": str(e)}
    if status == 404:
        return {"campanas": []}
    if status != 200 or not isinstance(cuerpo, dict):
        texto = cuerpo if isinstance(cuerpo, str) else json.dumps(cuerpo, ensure_ascii=False)
        return {"error": "HTTP %s %s" % (status, "pagina HTML" if "<html" in texto.lower() else texto[:120])}
    lista = cuerpo.get("campanas") or cuerpo.get("CAMPANAS") or []
    out = []
    for c in lista if isinstance(lista, list) else []:
        k = {re.sub(r"[^a-z]", "", key.lower()): v for key, v in c.items()}
        out.append({"tipo": str(k.get("tipocampana", "")), "gestion": str(k.get("gestiondocumental", "")),
                    "vigencia": str(k.get("fechavigencia", "")), "nit": str(k.get("nit") or ""),
                    "libranza": str(k.get("libranzasn", "")), "subproducto": str(k.get("subproducto", "")),
                    "producto": str(k.get("tipoproducto") or k.get("producto") or ""),
                    "nombre": str(k.get("nombrecampana", "")), "monto": k.get("monto"),
                    "estado": str(k.get("estadodecampana", k.get("estadocampana", "")))})
    return {"campanas": out}


def consultar(va, fila):
    doc = {"tipo": TIPO_DOC[fila["tipo"]], "numero": fila["numero"]}
    idp = ID_PRODUCTO[fila["producto"]]
    body = {"documento": doc, "grupoProducto": "CONSUMO", "idProducto": idp}
    auth = {"Authorization": va.token_ciam()}
    elig = va.BASE_EXT + "/loans/eligibility/external"
    r = {"sap": sap_crudo(va, doc["tipo"], fila["numero"])}
    for nombre, ruta in (("sap_v2", "/v2/affiliation-validations"),
                         ("siif", "/v1/product-validations"),
                         ("ascard", "/v2/card-validations")):
        estado, motivo, res = validacion(va, elig + ruta, auth, body)
        r[nombre] = {"estado": estado, "motivo": motivo}
        if nombre == "sap_v2" and res:
            r[nombre]["tipoAfiliacion"] = (res.get("datosAdicionales") or {}).get("tipoAfiliacion")
    interna = va.BASE_INT + "/loans/eligibility/internal/v1/affiliation-validations"
    key = {"x-api-key": va._secreto("api_key_card_validations")}
    estado, motivo, _ = validacion(va, interna, key, dict(body, idCaso="564789"))
    if estado == "SIN DATO" and "HTTP 4" in motivo:
        estado, motivo, _ = validacion(va, interna, key, {"idCaso": "564789", "documento": doc})
    r["sap_interna"] = {"estado": estado, "motivo": motivo}
    r["campanas"] = campanas(va, fila["tipo"], fila["numero"])
    return r


def bizagi_abiertos(bz, tipo, numero):
    return ["%s %s (%s)" % (c["caso"], c["estado"], c["motivo"])
            for c in bz.casos_que_bloquean(tipo, numero)]


# ------------------------------------------------------------------ cruce
def cruzar(fila, r):
    exp = esperado(fila["producto"], fila["perfil"])
    falla, aviso, ok, bloqueo = [], [], [], []
    sap = r["sap"]
    sin_empresa = not any(e["estado"] == "VIGEN" for e in sap.get("empresas") or [])
    if sap.get("error"):
        aviso.append("SAP crudo sin dato (%s)" % sap["error"])
    elif sap.get("no_existe"):
        falla.append("no existe en SAP")
    else:
        if sap["estado"] != "VIGEN":
            falla.append("afiliación %s" % sap["estado"])
        if "tipo" in exp:
            cod, nombre = TRABAJADOR[exp["tipo"]]
            if sap["tipoTrabajador"] == cod:
                ok.append(nombre)
            else:
                falla.append("es %s (%s), se pidió %s" % (sap["tipoTrabajador"], sap["grupo"], nombre))
        if "genero" in exp:
            if sap["genero"] != exp["genero"]:
                falla.append("es %s, se pidió %s" % (GENERO.get(sap["genero"], sap["genero"]),
                                                     GENERO[exp["genero"]]))
        vigentes = [e for e in sap["empresas"] if e["estado"] == "VIGEN"]
        nits_vig = {e["nit"] for e in vigentes}
        if "empresas" in exp:
            n, o_mas = exp["empresas"]
            if (len(vigentes) == n) or (o_mas and len(vigentes) >= n):
                ok.append("%d empresas VIGEN" % len(vigentes))
            else:
                falla.append("tiene %d empresas VIGEN, se pidieron %s%s" % (len(vigentes), n, " o más" if o_mas else ""))
        for nit in fila["nits_excel"]:
            if nit not in nits_vig:
                otra = next((e for e in sap["empresas"] if e["nit"] == nit), None)
                falla.append("NIT %s del Excel %s" % (nit, "está en SAP con estado %s" % (
                    otra["estado"] or "vacío") if otra else "no está en SAP"))
        if exp.get("empresa_sap") and not vigentes:
            falla.append("no tiene empresa VIGEN en SAP")
        if exp.get("tipo") == "I" and vigentes:
            aviso.append("independiente con empresa en SAP: %s" % ", ".join(e["nombre"] for e in vigentes))
        if "ingreso" in exp:
            lo, hi = exp["ingreso"]
            x = sap["ingreso"] / SMMLV
            texto = "ingreso $%s = %.2f SMMLV" % (format(int(sap["ingreso"]), ",").replace(",", "."), x)
            if x >= lo and (hi is None or x <= hi):
                ok.append(texto)
            else:
                falla.append(texto + ", se pidió %s" % ("%s a %s SMMLV" % (lo, hi) if hi else "%s o más SMMLV" % lo))
    if exp.get("convenio"):
        aviso.append("convenio de libranza no verificable por servicio (lo define Bizagi al crear el caso)")

    for nombre, etiqueta in (("sap_v2", "SAP del front"), ("siif", "SIIF"), ("sap_interna", "SAP de Bizagi")):
        v = r[nombre]
        if v["estado"] == "OK":
            continue
        if v["estado"] == "SIN DATO":
            aviso.append("%s sin dato (%s)" % (etiqueta, v["motivo"]))
        elif (nombre == "sap_v2" and "Estado empresa dependiente" in v["motivo"]
              and exp.get("tipo") in ("I", "P", "F") and sin_empresa):
            bloqueo.append("SAP del front la rechaza por el defecto S1 (no dependiente sin empresa → "
                           "INVALID_USER \"Estado empresa dependiente\"); la data está bien")
        else:
            falla.append("%s rechaza: %s" % (etiqueta, v["motivo"] or v["estado"]))
    tip = r["sap_v2"].get("tipoAfiliacion")
    if tip and exp.get("tipo") and tip != exp["tipo"]:
        aviso.append("SAP del front devuelve tipoAfiliacion %s" % tip)
    if r["ascard"]["estado"] not in ("OK",):
        aviso.append("ASCARD %s %s (Bizagi lo corre en su subproceso)" % (r["ascard"]["estado"], r["ascard"]["motivo"]))

    camp = r["campanas"]
    if camp.get("error"):
        aviso.append("campañas sin dato (%s)" % camp["error"])
    else:
        consumo = [c for c in camp["campanas"] if c["tipo"] == "1"]
        cupo = [c for c in camp["campanas"] if c["tipo"] != "1"]
        if "campana" in exp:
            buenas = [c for c in consumo if c["gestion"] == exp["campana"]]
            if buenas:
                c = buenas[0]
                if c["subproducto"] and c["subproducto"] != ID_PRODUCTO[fila["producto"]]:
                    falla.append("la campaña es del subproducto %s, la fila es de %s (%s)" % (
                        c["subproducto"], fila["producto"], ID_PRODUCTO[fila["producto"]]))
                ok.append("campaña Consumo %s (vigencia %s, NIT %s, libranza %s)" % (
                    "preaprobada" if c["gestion"] == "1" else "oferta en firme", c["vigencia"] or "?",
                    c["nit"] or "sin NIT", c["libranza"] or "?"))
                if exp.get("campana_libranza") and c["libranza"].upper() != exp["campana_libranza"]:
                    falla.append("la campaña trae libranza %s, se pidió libranza %s" % (
                        c["libranza"] or "vacío", exp["campana_libranza"]))
            elif consumo:
                falla.append("su campaña de Consumo es %s, se pidió %s" % (
                    "/".join("GD %s" % c["gestion"] for c in consumo),
                    "preaprobada (GD 1)" if exp["campana"] == "1" else "oferta en firme (GD 2)"))
            else:
                falla.append("sin campaña de Consumo vigente%s" % (
                    " (tiene campaña de Cupo)" if cupo else " (no tiene ninguna campaña en QA)"))
        elif consumo:
            aviso.append("tiene campaña de Consumo GD %s que el perfil no pide (cambia el flujo)" %
                         "/".join(c["gestion"] for c in consumo))
        if cupo:
            # El front (useCheckCampaign) toma la primera campaña sin mirar el tipo.
            aviso.append("tiene campaña de Cupo GD %s: el front podría aplicarla en Consumo" %
                         "/".join(c["gestion"] for c in cupo))

    if r.get("bizagi") is None:
        pass
    elif isinstance(r["bizagi"], str):
        aviso.append("Bizagi sin dato (%s)" % r["bizagi"])
    elif r["bizagi"]:
        falla.append("caso en curso en Bizagi: %s" % ", ".join(r["bizagi"]))
    if r.get("ciam") is not None:
        if isinstance(r["ciam"], str):
            aviso.append("CIAM sin dato (%s)" % r["ciam"])
        elif not r["ciam"]:
            aviso.append("sin cuenta CIAM (hay que crearla)")
    veredicto = ("NO CUMPLE" if falla else "BLOQUEADA POR S1" if bloqueo
                 else "CUMPLE CON AVISOS" if aviso else "CUMPLE")
    return {"veredicto": veredicto, "falla": falla + bloqueo, "aviso": aviso, "ok": ok}


# ---------------------------------------------------------------- informe
def escribir(salida, filas, ruta_excel):
    os.makedirs(salida, exist_ok=True)
    with open(os.path.join(salida, "informe.json"), "w", encoding="utf-8") as f:
        json.dump(filas, f, ensure_ascii=False, indent=1)
    cuenta = {}
    for f in filas:
        cuenta.setdefault(f["producto"], {"CUMPLE": 0, "CUMPLE CON AVISOS": 0,
                                          "BLOQUEADA POR S1": 0, "NO CUMPLE": 0})
        cuenta[f["producto"]][f["cruce"]["veredicto"]] += 1
    lineas = ["# Validación por servicios de la data de Consumo", "",
              "Excel: `%s`. QA (back platform-test-*), %s. Solo lectura: no se crearon casos." % (
                  ruta_excel, datetime.now().strftime("%d/%m/%Y %H:%M")),
              "SMMLV 2026 = $1.750.905. El convenio de libranza no se puede validar por servicio.", "",
              "| Producto | Cumple | Cumple con avisos | Bloqueada por S1 | No cumple |", "|---|---|---|---|---|"]
    for p, c in cuenta.items():
        lineas.append("| %s | %d | %d | %d | %d |" % (p, c["CUMPLE"], c["CUMPLE CON AVISOS"],
                                                     c["BLOQUEADA POR S1"], c["NO CUMPLE"]))
    lineas += ["", "| # | Documento | Perfil | Veredicto | Qué falla | Avisos |", "|---|---|---|---|---|---|"]
    for f in filas:
        c = f["cruce"]
        lineas.append("| %s | %s %s | %s | %s | %s | %s |" % (
            f["id"], f["tipo"], f["numero"], f["perfil"], c["veredicto"],
            "<br>".join(c["falla"]) or "-", "<br>".join(c["aviso"]) or "-"))
    lineas += ["", "## Datos por cédula", ""]
    for f in filas:
        r, s = f["servicios"], f["servicios"]["sap"]
        emp = "; ".join("%s %s %s%s $%s" % (e["nit"], e["nombre"][:30], e["estado"],
                                            " (principal)" if e["principal"] else "", e["salario"])
                        for e in s.get("empresas", [])) or "ninguna"
        camp = r["campanas"].get("campanas") or []
        lineas.append("- **%s %s %s** (%s): SAP %s %s/%s, %s, %s años, ingreso $%s; empresas: %s. "
                      "SAP front %s %s; SIIF %s %s; ASCARD %s %s; SAP Bizagi %s %s; campañas: %s; "
                      "Bizagi: %s; CIAM: %s." % (
                          f["id"], f["tipo"], f["numero"], f["nombre"], s.get("estado", "?"),
                          s.get("tipoTrabajador", "?"), s.get("grupo", "?"),
                          GENERO.get(s.get("genero"), s.get("genero", "?")), s.get("edad", "?"),
                          format(int(s.get("ingreso") or 0), ",").replace(",", "."), emp,
                          r["sap_v2"]["estado"], r["sap_v2"]["motivo"], r["siif"]["estado"], r["siif"]["motivo"],
                          r["ascard"]["estado"], r["ascard"]["motivo"], r["sap_interna"]["estado"],
                          r["sap_interna"]["motivo"],
                          "; ".join("tipo %s GD %s vig %s NIT %s lib %s sub %s" % (
                              c["tipo"], c["gestion"], c["vigencia"], c["nit"] or "-", c["libranza"],
                              c["subproducto"]) for c in camp) or r["campanas"].get("error", "ninguna"),
                          r.get("bizagi") if r.get("bizagi") is not None else "no consultado",
                          {True: "existe", False: "no existe", None: "no consultado"}.get(r.get("ciam"), r.get("ciam"))))
    with open(os.path.join(salida, "informe.md"), "w", encoding="utf-8") as f:
        f.write("\n".join(lineas) + "\n")
    escribir_html(salida, filas)
    return cuenta


def escribir_html(salida, filas):
    """La tabla con estilos en línea, para copiarla desde el navegador y pegarla en un correo."""
    import html
    color = {"CUMPLE": "#e6f4ea", "CUMPLE CON AVISOS": "#fff8e1",
             "BLOQUEADA POR S1": "#e8eaf6", "NO CUMPLE": "#fdecea"}
    celda = 'style="border:1px solid #9aa5b1;padding:6px 8px;font-family:Arial,sans-serif;font-size:13px;vertical-align:top;"'
    cab = celda.replace('vertical-align:top;"', 'background:#1f3a5f;color:#ffffff;text-align:left;"')
    out = ['<table style="border-collapse:collapse;" cellpadding="0" cellspacing="0"><tr>' +
           "".join("<th %s>%s</th>" % (cab, t) for t in
                   ("#", "Producto", "Documento", "Perfil", "Veredicto", "Qué falla", "Avisos")) + "</tr>"]
    for f in filas:
        c = f["cruce"]
        vals = (f["id"], f["producto"], "%s %s" % (f["tipo"], f["numero"]), f["perfil"], c["veredicto"],
                "<br>".join(html.escape(x) for x in c["falla"]) or "-",
                "<br>".join(html.escape(x) for x in c["aviso"]) or "-")
        out.append('<tr style="background:%s;">' % color[c["veredicto"]] + "".join(
            "<td %s>%s</td>" % (celda, v if i >= 5 else html.escape(v)) for i, v in enumerate(vals)) + "</tr>")
    out.append("</table>")
    with open(os.path.join(salida, "informe.html"), "w", encoding="utf-8") as fh:
        fh.write('<!doctype html><html lang="es"><head><meta charset="utf-8"><title>Data de Consumo</title>'
                 '</head><body style="background:#ffffff;margin:16px;">\n' + "\n".join(out) + "\n</body></html>")


def main():
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("excel")
    ap.add_argument("--hilos", type=int, default=4)
    ap.add_argument("--sin-ciam", action="store_true")
    ap.add_argument("--sin-bizagi", action="store_true")
    ap.add_argument("--solo", default="", help="ids separados por coma")
    ap.add_argument("--desde-json", action="store_true",
                    help="no consulta servicios: rehace el cruce y el informe desde SALIDA/informe.json")
    ap.add_argument("--salida", default=os.path.join(
        REPO, "evidences", "data-consumo_%s" % datetime.now().strftime("%Y-%m-%d")))
    a = ap.parse_args()
    if a.desde_json:
        with open(os.path.join(a.salida, "informe.json"), encoding="utf-8") as fh:
            filas = json.load(fh)
        for f in filas:
            f["cruce"] = cruzar(f, f["servicios"])
        for p, c in escribir(a.salida, filas, a.excel).items():
            log("%s: %s" % (p, c))
        return
    filas = leer_excel(a.excel)
    if a.solo:
        quiero = {x.strip() for x in a.solo.split(",")}
        filas = [f for f in filas if f["id"] in quiero]
    va = u.preparar()
    log("%d filas; servicios con %d hilos" % (len(filas), a.hilos))

    def uno(f):
        t = time.time()
        f["servicios"] = consultar(va, f)
        log("  %s %s %s: SAP %s, front %s, SIIF %s, Bizagi-SAP %s (%.0f s)" % (
            f["id"], f["tipo"], f["numero"], f["servicios"]["sap"].get("tipoTrabajador", "?"),
            f["servicios"]["sap_v2"]["estado"], f["servicios"]["siif"]["estado"],
            f["servicios"]["sap_interna"]["estado"], time.time() - t))

    with ThreadPoolExecutor(a.hilos) as ex:
        list(ex.map(uno, filas))

    if not a.sin_bizagi:
        log("Bizagi: casos en curso")
        try:
            bz = bizagi_api.Bizagi()
            bz.asegurar()
        except Exception as e:
            bz, error = None, str(e).split("\n")[0]
        for f in filas:
            if bz is None:
                f["servicios"]["bizagi"] = "sin sesión: %s" % error
                continue
            try:
                f["servicios"]["bizagi"] = bizagi_abiertos(bz, f["tipo"], f["numero"])
            except Exception as e:
                f["servicios"]["bizagi"] = str(e).split("\n")[0][:120]
    if not a.sin_ciam:
        log("CIAM: cuentas (una consulta cada %.1f s)" % u.GIGYA_ESPACIO)
        for f in filas:
            try:
                f["servicios"]["ciam"] = u._ciam(va, f["tipo"], f["numero"])["ciam"]["existe"]
            except u.Fallo as e:
                f["servicios"]["ciam"] = str(e)[:100]
    for f in filas:
        f["cruce"] = cruzar(f, f["servicios"])
    cuenta = escribir(a.salida, filas, a.excel)
    for p, c in cuenta.items():
        log("%s: %s" % (p, c))
    log("Informe: %s" % os.path.join(a.salida, "informe.md"))


if __name__ == "__main__":
    main()
