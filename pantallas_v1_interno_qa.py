"""Pantallas del front de Consumo en QA para los codigos del SAP v1 interno,
el que llama Bizagi despues de politicas (matriz "Validaciones de caja v2").

    python pantallas_v1_interno_qa.py [--solo CODIGO|CEDULA ...] [--slug libre-inversion]

Por cedula (QA = dev.colsubsidio.com/creditos/solicitud, headless):
  1. entra por token (token/ciam -> /api/auth/session, como hasta-politicas)
     y deja que validaciones llame SAP v2, ASCARD y SIIF reales;
  2. si llega a politicas, marca las casillas y pulsa Continuar;
  3. validate se responde en el navegador con un 202 de mentira: NO crea caso
     en Bizagi (en QA el caso se traba en "Validacion de afiliacion en SAP" y
     nunca manda VALIDATION por el socket: caso 327406 del 18/11);
  4. pide por API el SAP v1 interno de QA con el body de Consumo y mete en el
     socket real el mensaje que Bizagi deberia mandar
     ({"step": "VALIDATION", "stepStatus": <codigo>}, formato del mock de dev);
  5. retrata la pantalla que pinta el front.
Si el front corta antes en validaciones (SAP v2), retrata ese mensaje.

Evidencia: evidences/pantallas-v1-interno_qa_<fecha>_<hora>/ (un PNG por
cedula, resultado.json y reporte.md).
"""
import argparse
import base64
import json
import os
import re
import sys
import time
from datetime import datetime

from playwright.sync_api import sync_playwright

import validaciones_api as va

BASE = "https://dev.colsubsidio.com/creditos/solicitud"
WS = re.compile(r"execute-api\.[^/]+\.amazonaws\.com")
VALIDATE = re.compile(r"/request/validate(\?.*)?$")
MENSAJE = '[data-source="modal"], [data-source="page"]'
CASILLAS = "#root-content input[type='checkbox']"
CONTINUAR = "//button[normalize-space(.)='Continuar']"
ID_PRODUCTO = {"libre-inversion": 1, "compra-de-cartera": 2, "mujeres": 72}

# (codigo esperado, cedula, regla de la matriz). Cedulas del 18/11: pasan SAP
# v2, ASCARD y SIIF del front y el v1 interno las rechaza con ese codigo.
CASOS = [
    ("REQUIRED_WORK_TIME_DEP", "41336668", "Antiguedad laboral del dependiente (2 meses)"),
    ("INVALID_REQUIREMENTS", "79152092", "Porcentaje de aporte del dependiente (4 %)"),
    ("REQUIRED_WORK_TIME_IND", "79212416", "Antiguedad de afiliacion del independiente (12 meses)"),
    ("REQUIRED_WORK_TIME_RETIRED", "1144154258",
     "Antiguedad de afiliacion del pensionado (6 meses); el v2 la corta antes (S1)"),
    ("INVALID_REQUIREMENTS", "52818069", "Porcentaje de aporte no dependiente (2 %), pensionada"),
    ("INVALID_REQUIREMENTS_SALARY_DEP", "1143235673", "Ingresos del dependiente (1 SMMLV)"),
    ("INVALID_REQUIREMENTS_SALARY_IND", "52152956", "Ingresos del no dependiente (1 SMMLV), pensionada"),
]
# Cedulas que el SAP v2 del front corta por S1 (INVALID_USER "Estado empresa
# dependiente" a un pensionado o independiente). Con --forzar-v2 se corren otra
# vez con la respuesta del v2 cambiada a OK en el navegador, para ver la
# pantalla del v1 que saldria cuando se corrija S1.
FORZAR_V2 = {"1144154258"}
SAP_V2 = re.compile(r"/eligibility/external/v2/affiliation-validations")


def jwt_cliente(jwt):
    parte = jwt.split(".")[1]
    parte += "=" * (-len(parte) % 4)
    return (json.loads(base64.urlsafe_b64decode(parte)) or {}).get("customer") or {}


def v1_interno(numero, id_producto):
    body = {"documento": {"tipo": "CO1C", "numero": numero}, "grupoProducto": "CONSUMO",
            "idProducto": id_producto, "idCaso": "564789"}
    for _ in range(4):
        status, cuerpo = va._curl(
            "POST", va.BASE_INT + "/loans/eligibility/internal/v1/affiliation-validations",
            headers={"x-api-key": va._secreto("api_key_card_validations")}, body=body, timeout=60)
        if status == 200 and isinstance(cuerpo, dict):
            break
        time.sleep(3)
    res = (cuerpo or {}).get("resultadoValidacion") if isinstance(cuerpo, dict) else None
    if status != 200 or not isinstance(res, dict):
        return {"http": status, "codigo": None, "crudo": str(cuerpo)[:300]}
    err = res.get("datosError") or {}
    adic = res.get("datosAdicionales") or {}
    return {"http": status, "estado": res.get("estado"),
            "codigo": err.get("codigoErrorValidacion") or ("OK" if res.get("estado") == "OK" else None),
            "regla": err.get("reglaErrorValidacion"),
            "tipoAfiliacion": adic.get("tipoAfiliacion")}


def texto(page):
    try:
        return re.sub(r"\s+", " ", page.inner_text("body")).strip()
    except Exception:
        return ""


def esperar_estable(page, ms=1500, maximo=15):
    """El mensaje monta vacio y el texto/imagen llegan despues de Drupal."""
    previo, fin = None, time.time() + maximo
    while time.time() < fin:
        actual = texto(page)
        if actual and actual == previo:
            break
        previo = actual
        page.wait_for_timeout(ms)
    try:
        page.wait_for_load_state("networkidle", timeout=8000)
    except Exception:
        pass


def correr(browser, codigo_esperado, numero, regla, slug, salida, forzar_v2=False):
    ruta = "%s/consumo/%s" % (BASE, slug)
    r = {"cedula": numero, "codigo_esperado": codigo_esperado, "regla": regla, "slug": slug,
         "validate": [], "socket_abierto": False, "inyectado": None, "v2_forzado": forzar_v2}
    sufijo = "-v2-forzado" if forzar_v2 else ""
    ctx = browser.new_context(viewport={"width": 1366, "height": 900}, locale="es-CO")
    page = ctx.new_page()
    sockets = []

    def al_socket(ws):
        ws.connect_to_server()
        sockets.append(ws)
        r["socket_abierto"] = True
        r["socket_url"] = ws.url

    def al_validate(route):
        req = route.request
        r["validate"].append({"url": req.url, "body": req.post_data})
        route.fulfill(status=202, content_type="application/json", body=json.dumps(
            {"resultado": [{"codigo": 202, "descripcion": "ACCEPTED"}],
             "crearCaso": {"idCaso": "0", "idProducto": str(ID_PRODUCTO[slug]),
                           "documento": {"tipo": "CO1C", "numero": numero}}}))

    def al_sap_v2(route):
        resp = route.fetch()
        try:
            cuerpo = resp.json()
            res = cuerpo.get("resultadoValidacion") or {}
            r["v2_real"] = {"estado": res.get("estado"), "datosError": res.get("datosError")}
            res["estado"] = "OK"
            res.pop("datosError", None)
            route.fulfill(response=resp, body=json.dumps(cuerpo))
        except Exception:
            route.fulfill(response=resp)

    page.route_web_socket(WS, al_socket)
    page.route(VALIDATE, al_validate)
    if forzar_v2:
        page.route(SAP_V2, al_sap_v2)
    try:
        page.goto(ruta + "/onboarding", wait_until="domcontentloaded", timeout=60000)
        page.wait_for_timeout(2000)
        jwt = va.token_ciam_usuario("CC", numero)
        status, cuerpo = page.evaluate(
            """async ([jwt, ruta]) => {
                 const r = await fetch(ruta, {method: 'POST', cache: 'no-cache',
                   headers: {'Content-Type': 'application/json'}, body: JSON.stringify({jwt})});
                 return [r.status, await r.text()]; }""",
            [jwt, "/creditos/solicitud/api/auth/session"])
        if status != 200:
            r["resultado"] = "sin sesion (HTTP %s)" % status
            return r
        cli = jwt_cliente(jwt)
        page.evaluate("(d) => { for (const [k, v] of Object.entries(d)) if (v) sessionStorage.setItem(k, v); }",
                      {"documentType": "CO1C", "documentNumber": str(cli.get("documentNumber") or numero),
                       "userName": cli.get("firstName"), "lastName": cli.get("lastName"),
                       "cellPhone": cli.get("telephoneNumber"), "email": cli.get("mail")})
        page.goto(ruta + "/validaciones", wait_until="domcontentloaded", timeout=60000)

        # validaciones -> politicas, o un mensaje del SAP v2 / ASCARD / SIIF del front
        fin = time.time() + 90
        donde = None
        while time.time() < fin:
            page.wait_for_timeout(500)
            if page.url.split("?")[0].rstrip("/").endswith("/politicas"):
                donde = "politicas"
                break
            if page.locator(MENSAJE).count():
                donde = "mensaje en validaciones"
                break
        r["antes_de_politicas"] = donde or "tiempo agotado en %s" % page.url
        if donde != "politicas":
            esperar_estable(page)
            r["resultado"] = "cortado antes de politicas" if donde else "no llego a politicas"
            r["pantalla"] = page.url
            r["texto"] = texto(page)[:600]
            r["png"] = guardar(page, salida, numero, "validaciones" + sufijo)
            return r

        page.locator(CASILLAS).first.wait_for(state="attached", timeout=30000)
        page.wait_for_timeout(1500)
        casillas = page.locator(CASILLAS)
        for i in range(casillas.count()):
            if not casillas.nth(i).is_checked():
                casillas.nth(i).check(force=True)
        botones = page.locator(CONTINUAR)
        boton = next((botones.nth(i) for i in range(botones.count()) if botones.nth(i).is_visible()), None)
        if boton is None or not boton.is_enabled():
            r["resultado"] = "Continuar no disponible"
            r["png"] = guardar(page, salida, numero, "politicas")
            return r
        boton.click()
        fin = time.time() + 40
        while time.time() < fin and not r["validate"]:
            page.wait_for_timeout(300)
        if not r["validate"]:
            r["resultado"] = "Continuar no llamo validate"
            r["texto"] = texto(page)[:600]
            r["png"] = guardar(page, salida, numero, "politicas")
            return r

        v1 = v1_interno(numero, ID_PRODUCTO[slug])
        r["v1_interno"] = v1
        if not v1.get("codigo"):
            r["resultado"] = "sin respuesta del v1 interno"
            return r
        if not sockets:
            r["resultado"] = "el front no abrio el socket"
            r["png"] = guardar(page, salida, numero, "politicas")
            return r
        mensaje = {"idCase": "0", "idProduct": str(ID_PRODUCTO[slug]), "documentType": "CO1C",
                   "documentNumber": numero, "step": "VALIDATION", "stepStatus": v1["codigo"],
                   "additionalData": {"affiliationType": v1.get("tipoAfiliacion") or "D"}}
        page.wait_for_timeout(1500)
        for ws in sockets:
            ws.send(json.dumps(mensaje))
        r["inyectado"] = mensaje
        fin = time.time() + 40
        while time.time() < fin:
            page.wait_for_timeout(500)
            if page.locator(MENSAJE).count() or not page.url.split("?")[0].rstrip("/").endswith("/politicas"):
                break
        esperar_estable(page)
        r["pantalla"] = page.url
        r["texto"] = texto(page)[:600]
        r["resultado"] = ("mensaje tras politicas" if page.locator(MENSAJE).count()
                          else "sin mensaje (%s)" % page.url.rsplit("/", 1)[-1])
        r["png"] = guardar(page, salida, numero, "tras-politicas" + sufijo)
        return r
    except Exception as e:
        r["resultado"] = "error: %s" % str(e).split("\n")[0][:200]
        try:
            r["png"] = guardar(page, salida, numero, "error")
        except Exception:
            pass
        return r
    finally:
        ctx.close()


def guardar(page, salida, numero, etapa):
    nombre = "%s_%s.png" % (numero, etapa)
    page.screenshot(path=os.path.join(salida, nombre), full_page=True)
    return nombre


def reporte(resultados, salida):
    lineas = ["# Pantallas del v1 interno en QA (%s)" % datetime.now().strftime("%d/%m/%Y %H:%M"), "",
              "QA = %s. validate se respondio en el navegador (sin caso) y el mensaje VALIDATION" % BASE,
              "se inyecto en el socket real con el codigo que dio el SAP v1 interno de QA.", "",
              "| Cedula | Regla | Esperado | v1 interno | Resultado | Texto | Pantalla |",
              "|---|---|---|---|---|---|---|"]
    for r in resultados:
        v1 = r.get("v1_interno") or {}
        lineas.append("| %s | %s | %s | %s | %s | %s | %s |" % (
            r["cedula"] + (" (v2 forzado a OK)" if r.get("v2_forzado") else ""),
            r["regla"], r["codigo_esperado"],
            ("%s (%s)" % (v1.get("codigo"), v1.get("regla"))) if v1 else "-",
            r.get("resultado"), (r.get("texto") or "")[:160].replace("|", "/"), r.get("png") or "-"))
    with open(os.path.join(salida, "reporte.md"), "w", encoding="utf-8") as f:
        f.write("\n".join(lineas) + "\n")


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--solo", nargs="*", help="codigos o cedulas a correr")
    ap.add_argument("--slug", default="libre-inversion", choices=sorted(ID_PRODUCTO))
    ap.add_argument("--salida", help="carpeta; si ya tiene resultado.json, se suma a lo que hay")
    ap.add_argument("--forzar-v2", action="store_true",
                    help="correr tambien las cedulas de FORZAR_V2 con el SAP v2 cambiado a OK")
    a = ap.parse_args()
    casos = [(c[0], c[1], c[2], False) for c in CASOS
             if not a.solo or c[0] in a.solo or c[1] in a.solo]
    if a.forzar_v2:
        casos += [(c[0], c[1], c[2], True) for c in CASOS
                  if c[1] in FORZAR_V2 and (not a.solo or c[0] in a.solo or c[1] in a.solo)]
    salida = a.salida or os.path.join(os.path.dirname(os.path.abspath(__file__)), "evidences",
                                      "pantallas-v1-interno_qa_%s" % datetime.now().strftime("%Y-%m-%d_%H%M%S"))
    os.makedirs(salida, exist_ok=True)
    previos = []
    if os.path.exists(os.path.join(salida, "resultado.json")):
        with open(os.path.join(salida, "resultado.json"), encoding="utf-8") as f:
            previos = json.load(f)
    resultados = []
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True, channel="chromium")
        for codigo, numero, regla, forzar in casos:
            print("== %s %s (%s)%s" % (numero, codigo, regla, " [v2 forzado a OK]" if forzar else ""),
                  flush=True)
            r = correr(browser, codigo, numero, regla, a.slug, salida, forzar)
            v1 = (r.get("v1_interno") or {}).get("codigo")
            print("   %s | v1=%s | %s" % (r.get("resultado"), v1, (r.get("texto") or "")[:140]), flush=True)
            resultados.append(r)
        browser.close()
    nuevas = {(r["cedula"], bool(r.get("v2_forzado"))) for r in resultados}
    resultados = [r for r in previos if (r["cedula"], bool(r.get("v2_forzado"))) not in nuevas] + resultados
    with open(os.path.join(salida, "resultado.json"), "w", encoding="utf-8") as f:
        json.dump(resultados, f, ensure_ascii=False, indent=2)
    reporte(resultados, salida)
    print("\nEvidencia: %s" % salida)


if __name__ == "__main__":
    sys.exit(main())
