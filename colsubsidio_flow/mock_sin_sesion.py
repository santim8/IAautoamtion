"""Pruebas del modo mock del front que no necesitan login.

  python -m colsubsidio_flow.mock_sin_sesion [--headless] [--base URL] [--sin-qa]

Abre la home de dev, activa el mock y, sin iniciar sesion, prueba lo que el
mock responde: llamando sus servicios con fetch desde la pagina y abriendo
su WebSocket (MSW lo simula dentro de la pagina). Cubre lo del reporte del
6/11 (evidences/modo-mock_dev_2026-11-06/reporte.md): presets, respuestas,
501 de lo que no tiene mock, cobertura de rutas de la app, cadenas del
WebSocket, variantes, modo Manual, retoma, Consumo, cambio de producto por
URL, pestanas, apagado y que QA no tenga el mock.

Los hallazgos ya reportados (M1, M2, M3) salen como CONOCIDO mientras sigan;
si una prueba CONOCIDO pasa, lo avisa para quitarla de la lista.

Evidencia: evidences/mock-sin-sesion_<fecha>/resultado.md y resultado.json.
Codigo de salida 0 si no hay FAIL nuevos.
"""
import argparse
import json
import os
import sys
import time
import urllib.request
from datetime import datetime

from . import _rutas  # noqa: F401
from . import mock
from .core.driver import Driver

import rutas  # noqa: E402  (raiz del repo, via _rutas)

QA = "https://dev.colsubsidio.com/creditos/solicitud"
RAPIDO = "100,150,400"          # delays http, ws, biometria para las pruebas
# Hallazgo -> lo que se espera cuando este corregido.
CONOCIDOS = {
    "M1": "un rechazo en VALIDATION no debe dejar el caso en curso",
    "M2": "otra pestana no debe cambiar el producto de esta",
    "M3": "pensionado: validadores y WebSocket con el mismo tipoAfiliacion",
}
# Rutas del API que la app arma con NEXT_PUBLIC_API_URL y el mock simula,
# y las que solo usa el servidor (sin mock en el navegador a proposito).
CON_MOCK = (
    "/eligibility/external/v2/affiliation-validations", "/eligibility/external/v2/card-validations",
    "/eligibility/external/v1/product-validations", "/eligibility/external/v1/blacklist-validations",
    "/eligibility/external/v1/campaigns/", "/eligibility/external/v1/debt-consolidation-entities",
    "/req-mgr/external/v1/quota-simulation", "/req-mgr/external/v1/product/",
    "/loan-offer/external/v1/product/", "/loan-util/external/modification-quota-amount",
)
SOLO_SERVIDOR = ("/clients/external/v1/validate-holder", "/loan-util/external/habeas-data")
SUFIJOS_CON_MOCK = ("validate", "request-data", "cancel-request", "biometry/process",
                    "decision-engine/start", "offer-config", "billing-data", "pep-data", "offer/")
SUFIJOS_SOLO_SERVIDOR = ("check",)

JS_LLAMAR = """async ([acciones, entreMs, finalMs, wsUrl]) => {
  const dormir = ms => new Promise(r => setTimeout(r, ms));
  const msgs = [];
  let ws = null;
  if (wsUrl) {
    ws = new WebSocket(wsUrl);
    ws.addEventListener('message', e => { try { msgs.push(JSON.parse(e.data)); } catch (_) {} });
    await new Promise(r => { ws.onopen = r; setTimeout(r, 3000); });
  }
  const res = [];
  for (const [metodo, url] of acciones) {
    const r = await fetch(url, {method: metodo, headers: {'Content-Type': 'application/json'},
      body: metodo === 'GET' ? undefined : '{}'});
    const texto = await r.text();
    let cuerpo = null; try { cuerpo = JSON.parse(texto); } catch (_) { cuerpo = texto.slice(0, 200); }
    res.push({url, status: r.status, cuerpo});
    await dormir(entreMs);
  }
  await dormir(finalMs);
  if (ws) ws.close();
  const esc = JSON.parse(localStorage.getItem('cre_mock_scenario') || 'null');
  return {res, caso: esc && esc.case, msgs: msgs.map(m => ({step: m.step, st: m.stepStatus,
    idCase: m.idCase, idProduct: m.idProduct, nov: m.noveltyType,
    aff: m.additionalData && m.additionalData.affiliationType,
    urlBio: m.additionalData && m.additionalData.urlBiometry}))};
}"""

JS_RUTAS_APP = """async () => {
  const urls = [...new Set(performance.getEntriesByType('resource').map(e => e.name)
    .filter(n => n.includes('/_next/static/chunks/')))];
  const rutas = new Set(), sufijos = new Set();
  for (const u of urls) {
    const t = await (await fetch(u)).text();
    if (t.includes('wsStepStatuses')) continue;       // el chunk del propio mock
    for (const m of t.matchAll(/"(\\/[a-z-]+\\/(?:external|internal)\\/[^"]{0,80})"/g)) rutas.add(m[1]);
    for (const m of t.matchAll(/"\\/request\\/([a-z/-]+)"/g)) sufijos.add(m[1]);
  }
  return {rutas: [...rutas], sufijos: [...sufijos]};
}"""


class Resultados:
    def __init__(self):
        self.filas = []

    def anotar(self, nombre, ok, detalle="", hallazgo=None):
        if hallazgo:
            marca = "CONOCIDO" if not ok else "YA NO SALE"
        else:
            marca = "PASS" if ok else ("FAIL" if ok is False else "INFO")
        self.filas.append({"marca": marca, "prueba": nombre, "detalle": detalle,
                           "hallazgo": hallazgo})
        print("  [%-10s] %s%s" % (marca, nombre, " -- " + detalle if detalle else ""), flush=True)
        return ok


def api(ruta):
    return mock.API_DEV + ruta


def req(sufijo, producto=2):
    return api("/req-mgr/external/v1/product/%d/request/%s" % (producto, sufijo))


def llamar(page, acciones, entre=600, final=800, ws=True):
    return page.evaluate(JS_LLAMAR, [acciones, entre, final, mock.WS_DEV if ws else None])


def con_escenario(page, cambio):
    """Aplica cambio(escenario) como lo guarda la home, y recarga."""
    esc = mock.escenario(page)
    cambio(esc)
    mock.guardar(page, esc)
    page.reload(wait_until="domcontentloaded", timeout=60000)
    mock.esperar_worker(page)
    return mock.escenario(page)


def happy(page, producto, delays=RAPIDO):
    page.locator("input[name=mockProduct][value='%s']" % producto).check(force=True)
    page.wait_for_timeout(300)
    page.get_by_role("button", name="Restaurar happy path").first.click()
    page.wait_for_timeout(300)
    http, ws, bio = [int(x) for x in delays.split(",")]
    return con_escenario(page, lambda e: e.update(delays={"httpMs": http, "wsMs": ws,
                                                          "biometryMs": bio}))


def pasos(r):
    return ["%s:%s" % (m["step"], m["st"]) for m in r["msgs"]]


def probar(page, base, res, qa=True):
    print("\n== Home y activacion")
    page.goto(base, wait_until="domcontentloaded", timeout=60000)
    try:
        page.get_by_text("Modo mock", exact=True).first.wait_for(timeout=30000)
        disponible = True
    except Exception:
        disponible = False
    res.anotar("La home muestra 'Modo mock'", disponible, page.url)
    if not disponible:
        return
    ok, detalle = mock.activar(page, base, "CUPO")
    res.anotar("Activar: banda, service worker y happy path de Cupo", ok, detalle)
    if not ok:
        return
    esc = mock.escenario(page)
    cookie = page.evaluate("() => document.cookie.split('; ').some(c => c.startsWith('cre_mock='))")
    res.anotar("Preset de Cupo (D, B, creacion, 3.000.000, sin campana, 800/1500/5000)",
               esc["affiliate"] == {"workerType": "D", "categoria": "B", "noveltyType": "1"}
               and esc["offer"]["montoAprobado"] == 3000000
               and esc["endpoints"]["campaigns"]["variant"] == "sinCampana"
               and esc["delays"] == {"httpMs": 800, "wsMs": 1500, "biometryMs": 5000} and cookie,
               json.dumps({"afiliado": esc["affiliate"], "delays": esc["delays"], "cookie": cookie}))
    happy(page, "CUPO")

    print("\n== Respuestas del mock")
    r = llamar(page, [["POST", api("/eligibility/external/v2/affiliation-validations")],
                      ["POST", api("/eligibility/external/v2/card-validations")],
                      ["POST", api("/eligibility/external/v1/product-validations")],
                      ["GET", api("/eligibility/external/v1/campaigns/CO1C/1")],
                      ["POST", api("/req-mgr/external/v1/quota-simulation")],
                      ["GET", api("/loan-offer/external/v1/product/2/request/offer/123")],
                      ["GET", api("/foo/bar")]], entre=0, final=0, ws=False)["res"]
    for fila, validacion in zip(r[:3], ("VALIDACION_DERECHOS", "VALIDACION_ASCARD", "VALIDACION_SIIF")):
        rv = (fila["cuerpo"] or {}).get("resultadoValidacion") or {}
        res.anotar("%s responde 200 OK" % validacion, fila["status"] == 200 and rv.get("validacion")
                   == validacion and rv.get("estado") == "OK", "%s %s" % (fila["status"], rv.get("estado")))
    res.anotar("Campanas: sin campana", r[3]["status"] == 200 and r[3]["cuerpo"].get("campanas") == [],
               json.dumps(r[3]["cuerpo"])[:120])
    oferta = (r[5]["cuerpo"] or {}).get("obtenerOfertaCredito") or {}
    res.anotar("Oferta de Cupo: 3.000.000, manejo 18.000, seguros 4.500, 2 opciones de pago",
               oferta.get("montoAprobado") == 3000000 and oferta.get("cuotaManejo") == 18000
               and oferta.get("seguros") == 4500 and len(oferta.get("opcionesPago") or []) == 2,
               json.dumps({k: oferta.get(k) for k in ("montoAprobado", "cuotaManejo", "seguros")}))
    res.anotar("Ruta del API sin mock: 501 'endpoint sin mock'", r[6]["status"] == 501
               and (r[6]["cuerpo"] or {}).get("mock") == "endpoint sin mock", str(r[6]["status"]))
    q = page.evaluate("""async (u) => (await fetch(u, {method: 'POST', headers: {'Content-Type':
        'application/json'}, body: JSON.stringify({valorSolicitado: 10000000, plazoSolicitado: 36})})).json()""",
                      api("/req-mgr/external/v1/quota-simulation"))
    res.anotar("Simulacion de cuota: 10.000.000 a 36 meses al 1,5 % = 361.524",
               q.get("cuota") == 361524, json.dumps(q))

    print("\n== Cobertura: rutas de la app vs rutas con mock")
    app = page.evaluate(JS_RUTAS_APP)
    nuevas = [r for r in app["rutas"] if not r.startswith(CON_MOCK + SOLO_SERVIDOR)]
    sufijos = [s for s in app["sufijos"] if not s.startswith(SUFIJOS_CON_MOCK + SUFIJOS_SOLO_SERVIDOR)]
    res.anotar("Toda ruta del API que usa la app tiene mock o es solo del servidor",
               not nuevas and not sufijos, "nuevas: %s" % (nuevas + ["/request/" + s for s in sufijos])
               if nuevas or sufijos else "%d rutas, %d sufijos de req-mgr" % (len(app["rutas"]),
                                                                              len(app["sufijos"])))

    print("\n== Cadena completa de Cupo por WebSocket")
    r = llamar(page, [["POST", req("validate")], ["POST", req("request-data")],
                      ["POST", req("decision-engine/start")], ["POST", req("offer-config")]],
               entre=700, final=1500)
    esperado = ["VALIDATION:OK", "REQUEST_DATA:OK", "OFFER_RESULT:OK", "OFFER_CONFIG_RESULT:OK",
                "BIOMETRY_START:OK", "BIOMETRY_RESULT:OK"]
    res.anotar("VALIDATION -> ... -> BIOMETRY_RESULT, todo OK", pasos(r) == esperado, " ".join(pasos(r)))
    res.anotar("El caso termina en WAITING_FOR_ACTIVATION", (r["caso"] or {}).get("pasoPendiente")
               == "WAITING_FOR_ACTIVATION", json.dumps(r["caso"]))
    bio = [m for m in r["msgs"] if m["step"] == "BIOMETRY_START"]
    res.anotar("BIOMETRY_START trae urlBiometry", bool(bio and bio[0]["urlBio"]),
               bio[0]["urlBio"] if bio else "sin BIOMETRY_START")
    res.anotar("Mensajes de Cupo con idProduct 2 y noveltyType 1",
               all(m["idProduct"] == "2" and m["nov"] == "1" for m in r["msgs"]) and bool(r["msgs"]))
    r = llamar(page, [["POST", req("cancel-request")]], entre=300, final=0, ws=False)
    res.anotar("cancel-request deja el caso en NONE", (r["caso"] or {}).get("estado") == "NONE",
               json.dumps(r["caso"]))

    print("\n== Variantes y stepStatus")
    con_escenario(page, lambda e: (e["endpoints"]["ascard"].update(variant="VALIDATION_ERROR:CARD_STATUS"),
                                   e["endpoints"]["requestData"].update(variant="http500")))
    r = llamar(page, [["POST", api("/eligibility/external/v2/card-validations")],
                      ["POST", req("request-data")]], entre=300, final=600)
    rv = r["res"][0]["cuerpo"]["resultadoValidacion"]
    res.anotar("Ascard 'Rechazo CARD_STATUS' -> VALIDATION_ERROR con el codigo",
               rv["estado"] == "VALIDATION_ERROR" and rv["datosError"]["codigoErrorValidacion"]
               == "CARD_STATUS", json.dumps(rv["datosError"]))
    res.anotar("request-data HTTP 500 -> 500 y sin mensaje por WebSocket",
               r["res"][1]["status"] == 500 and not r["msgs"], "%s %s" % (r["res"][1]["status"], pasos(r)))
    happy(page, "CUPO")
    con_escenario(page, lambda e: e["endpoints"]["validate"].update(wsStepStatus="AGE_OUT_OF_RANGE"))
    r = llamar(page, [["POST", req("validate")]], entre=0, final=600)
    caso = r["caso"] or {}
    res.anotar("Rechazo en VALIDATION llega por WebSocket", pasos(r) == ["VALIDATION:AGE_OUT_OF_RANGE"],
               " ".join(pasos(r)))
    res.anotar("Tras el rechazo en VALIDATION el caso no queda en curso", caso.get("estado") !=
               "IN_PROGRESS", json.dumps(caso), hallazgo="M1")
    llamar(page, [["POST", req("cancel-request")]], entre=200, final=0, ws=False)
    happy(page, "CUPO")
    con_escenario(page, lambda e: e["endpoints"]["biometryStart"].update(wsStepStatus="RETRY"))
    r = llamar(page, [["POST", req("validate")], ["POST", req("offer-config")]], entre=700, final=1200)
    res.anotar("Biometria RETRY: BIOMETRY_RESULT RETRY y el caso sigue en BIOMETRY_START",
               pasos(r)[-1:] == ["BIOMETRY_RESULT:RETRY"] and (r["caso"] or {}).get("pasoPendiente")
               == "BIOMETRY_START", "%s | %s" % (" ".join(pasos(r)), json.dumps(r["caso"])))
    llamar(page, [["POST", req("cancel-request")]], entre=200, final=0, ws=False)

    print("\n== Modo Manual y retoma")
    happy(page, "CUPO")
    con_escenario(page, lambda e: e.update(ws={"mode": "manual"}))
    r = llamar(page, [["POST", req("validate")]], entre=0, final=1000)
    res.anotar("Modo Manual: el mensaje no se entrega solo", not r["msgs"], " ".join(pasos(r)))
    pendientes = page.evaluate("() => [...document.querySelectorAll('[id$=pending-header]')]"
                               ".map(e => e.textContent)")
    if pendientes:
        res.anotar("Modo Manual: el panel cuenta el pendiente", any("(1)" in t for t in pendientes),
                   " | ".join(pendientes))
    llamar(page, [["POST", req("cancel-request")]], entre=200, final=0, ws=False)
    happy(page, "CUPO")
    con_escenario(page, lambda e: (e.update(case={"estado": "IN_PROGRESS", "pasoPendiente":
                                                  "LOADING_OFFER", "idCaso": "77700001"}),
                                   e["endpoints"]["decisionEngineStart"].update(wsStepStatus="MANUAL")))
    r1 = llamar(page, [], entre=0, final=1200)
    r2 = llamar(page, [], entre=0, final=1200)
    res.anotar("Retoma en LOADING_OFFER: al conectar llega OFFER_RESULT del caso, una sola vez",
               pasos(r1) == ["OFFER_RESULT:MANUAL"] and r1["msgs"][0]["idCase"] == "77700001"
               and not r2["msgs"], "1a: %s / 2a: %s" % (pasos(r1), pasos(r2)))
    llamar(page, [["POST", req("cancel-request")]], entre=200, final=0, ws=False)

    print("\n== Consumo")
    for producto, id_producto, limites, entidades in (
            ("libre-inversion", 1, [1000000, 80000000, 12, 84], 12),
            ("mujeres", 72, [1000000, 30000000, 12, 60], 12),
            ("compra-de-cartera", 2, [1000000, 100000000, 12, 84], 3)):
        esc = happy(page, producto)
        lim = esc["consumer"]["limits"]
        r = llamar(page, [["POST", api("/eligibility/external/v2/card-validations")],
                          ["POST", req("validate", 1)],
                          ["GET", api("/eligibility/external/v1/debt-consolidation-entities")]],
                   entre=500, final=400)
        ascard = r["res"][0]["cuerpo"]["resultadoValidacion"]
        res.anotar("%s: limites, idProducto %d, %d entidades, sin novedad en Ascard ni en el WS"
                   % (producto, id_producto, entidades),
                   [lim["valorMinimo"], lim["valorMaximo"], lim["plazoMinimo"], lim["plazoMaximo"]] == limites
                   and r["res"][1]["cuerpo"]["crearCaso"]["idProducto"] == id_producto
                   and len(r["res"][2]["cuerpo"]) == entidades and "tipoSolicitud" not in ascard
                   and r["msgs"] and r["msgs"][0]["idProduct"] == "1" and not r["msgs"][0]["nov"],
                   json.dumps({"lim": lim, "idProducto": r["res"][1]["cuerpo"]["crearCaso"]["idProducto"],
                               "entidades": len(r["res"][2]["cuerpo"]), "ws": pasos(r)}))
        llamar(page, [["POST", req("cancel-request", 1)]], entre=200, final=0, ws=False)
    con_escenario(page, lambda e: e["affiliate"].update(workerType="P"))
    r = llamar(page, [["POST", api("/eligibility/external/v2/affiliation-validations")],
                      ["POST", req("validate", 1)]], entre=500, final=400)
    tipo = r["res"][0]["cuerpo"]["resultadoValidacion"]["datosAdicionales"]["tipoAfiliacion"]
    aff = r["msgs"][0]["aff"] if r["msgs"] else None
    res.anotar("Pensionado: validadores y WebSocket con el mismo tipoAfiliacion", tipo == aff,
               "validadores %s, WebSocket %s (el back real dice I en los validadores)" % (tipo, aff),
               hallazgo="M3")
    llamar(page, [["POST", req("cancel-request", 1)]], entre=200, final=0, ws=False)

    print("\n== Cambio de producto por URL y pestanas")
    happy(page, "libre-inversion")
    page.goto(base + "/consumo/mujeres/onboarding", wait_until="domcontentloaded", timeout=60000)
    page.wait_for_timeout(2500)
    esc = mock.escenario(page)
    res.anotar("Entrar por la URL de Mujeres carga su happy path", esc["product"] == "mujeres",
               esc["product"])
    otra = page.context.new_page()
    otra.goto(base + "/cupo-de-credito/onboarding", wait_until="domcontentloaded", timeout=60000)
    otra.wait_for_timeout(2500)
    r = llamar(page, [["POST", req("validate", 1)]], entre=0, final=0, ws=False)
    id_producto = r["res"][0]["cuerpo"]["crearCaso"]["idProducto"]
    res.anotar("Otra pestana en Cupo no cambia el producto de la de Mujeres", id_producto == 72,
               "la pestana de Mujeres responde idProducto %s" % id_producto, hallazgo="M2")
    llamar(page, [["POST", req("cancel-request", 1)]], entre=200, final=0, ws=False)

    print("\n== Apagar")
    page.evaluate("() => { window.__marca = 'sin recargar'; }")
    otra.goto(base, wait_until="domcontentloaded", timeout=60000)
    otra.get_by_role("button", name="Apagado", exact=True).click()
    otra.wait_for_timeout(3000)
    estado = otra.evaluate("""async () => ({ls: localStorage.getItem('cre_mock_scenario'),
      cookies: document.cookie.split('; ').filter(c => c.startsWith('cre_')),
      sw: (await navigator.serviceWorker.getRegistrations()).length})""")
    res.anotar("Apagar borra escenario, cookies cre_* y service worker",
               not estado["ls"] and not estado["cookies"] and estado["sw"] == 0, json.dumps(estado))
    page.wait_for_timeout(2000)
    marca = page.evaluate("() => window.__marca || 'recargada'")
    res.anotar("La otra pestana se recarga sola", marca == "recargada", marca)
    r = otra.evaluate("async (u) => { const r = await fetch(u); return [r.status, "
                      "(await r.text()).slice(0, 60)]; }", api("/foo/bar"))
    res.anotar("Con el mock apagado las llamadas van al back real", "endpoint sin mock" not in r[1],
               "%s %s" % (r[0], r[1].replace("\n", " ")))
    otra.close()

    if qa:
        print("\n== QA")
        for archivo in ("mockServiceWorker.js", "mock-biometria.html"):
            try:
                status = urllib.request.urlopen(QA + "/" + archivo, timeout=20).status
            except urllib.error.HTTPError as e:
                status = e.code
            except Exception as e:
                status = str(e)[:60]
            res.anotar("QA no tiene %s" % archivo, status == 404, str(status))


def escribir(res, base, directorio):
    os.makedirs(directorio, exist_ok=True)
    conteo = {}
    for f in res.filas:
        conteo[f["marca"]] = conteo.get(f["marca"], 0) + 1
    with open(os.path.join(directorio, "resultado.json"), "w", encoding="utf-8") as fh:
        json.dump({"base": base, "fecha": datetime.now().isoformat(timespec="seconds"),
                   "conteo": conteo, "filas": res.filas}, fh, ensure_ascii=False, indent=2)
    lineas = ["# Modo mock sin sesion: %s" % datetime.now().strftime("%Y-%m-%d %H:%M"), "",
              "- Ambiente: %s" % base, "- Conteo: %s" % ", ".join("%s %d" % kv for kv in conteo.items()),
              "", "| Resultado | Prueba | Detalle |", "|---|---|---|"]
    for f in res.filas:
        marca = f["marca"] + (" (%s)" % f["hallazgo"] if f["hallazgo"] else "")
        lineas.append("| %s | %s | %s |" % (marca, f["prueba"], (f["detalle"] or "").replace("|", "/")))
    if any(f["marca"] == "YA NO SALE" for f in res.filas):
        lineas += ["", "Algun hallazgo CONOCIDO ya no sale: confirmarlo y quitarlo de CONOCIDOS."]
    with open(os.path.join(directorio, "resultado.md"), "w", encoding="utf-8") as fh:
        fh.write("\n".join(lineas) + "\n")
    return conteo


def main(argv=None):
    ap = argparse.ArgumentParser(prog="python -m colsubsidio_flow.mock_sin_sesion",
                                 description=__doc__.split("\n")[0])
    ap.add_argument("--base", default=mock.BASE_DEV)
    ap.add_argument("--headless", action="store_true")
    ap.add_argument("--sin-qa", action="store_true", help="no revisar que QA no tenga el mock")
    args = ap.parse_args(argv)
    sys.stdout.reconfigure(encoding="utf-8")
    directorio = rutas.dato("evidences", "mock-sin-sesion_%s" % datetime.now().strftime("%Y-%m-%d_%H%M%S"))
    res = Resultados()
    driver = Driver(headless=args.headless)
    inicio = time.time()
    try:
        driver.init_driver("about:blank")
        probar(driver.page, args.base.rstrip("/"), res, qa=not args.sin_qa)
    except Exception as e:
        res.anotar("Excepcion", False, str(e).strip().split("\n")[0])
    finally:
        try:
            os.makedirs(directorio, exist_ok=True)
            driver.page.screenshot(path=os.path.join(directorio, "final.png"))
        except Exception:
            pass
        driver.quit_driver()
    conteo = escribir(res, args.base, directorio)
    print("\n=== %s en %d s" % (", ".join("%s %d" % kv for kv in conteo.items()), time.time() - inicio))
    print("Reporte: %s" % os.path.join(directorio, "resultado.md"))
    return 1 if conteo.get("FAIL") else 0


if __name__ == "__main__":
    sys.exit(main())
