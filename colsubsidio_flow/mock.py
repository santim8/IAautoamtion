"""Modo mock del front (MSW): activarlo, armar el escenario y leer su WebSocket.

El mock vive en el navegador (localStorage cre_mock_scenario + service worker)
y el middleware lee un resumen en la cookie cre_mock. Solo existe en dev
(d2b80yrnend1dj.cloudfront.net/loans-dev-solicitud); en QA la raiz da 403.

Lo usan mock_e2e_test (E2E con sesion) y mock_sin_sesion (pruebas del mock
sin login). Manual del equipo: "Modo mock -- manual de uso y desarrollo";
hallazgos en evidences/modo-mock_dev_2026-11-06/reporte.md.

Escenario por CLI (--mock-variante, se puede repetir):
  ascard=VALIDATION_ERROR:CARD_STATUS     variante HTTP del endpoint
  validate.ws=AGE_OUT_OF_RANGE            stepStatus del WebSocket
  getOffer.delay=10000                    delay solo de ese endpoint
Ids: validate rights restrictiveLists ascard siif campaigns requestData
quotaSimulation debtEntities decisionEngineStart getOffer modifyAmount
offerConfig billingData pepData biometryStart cancelRequest habeasData
checkStatus.
"""
import json
import time
from types import SimpleNamespace

BASE_DEV = "https://d2b80yrnend1dj.cloudfront.net/loans-dev-solicitud"
API_DEV = "https://d2b80yrnend1dj.cloudfront.net/loans"
WS_DEV = "wss://966rvchw1g.execute-api.us-east-2.amazonaws.com/cert"
CLAVE_ESCENARIO = "cre_mock_scenario"
COLA_WS = "__mock_ws_q"

PRODUCTOS = ("CUPO", "libre-inversion", "mujeres", "compra-de-cartera")
PASOS_RETOMA = ("REQUEST_DATA", "LOADING", "BIOMETRY_START", "DECISION_ENGINE_START",
                "LOADING_OFFER", "OFFER_CONFIG_RESULT", "WAITING_FOR_ACTIVATION")
ENDPOINTS = ("validate", "rights", "restrictiveLists", "ascard", "siif", "campaigns",
             "requestData", "quotaSimulation", "debtEntities", "decisionEngineStart",
             "getOffer", "modifyAmount", "offerConfig", "billingData", "pepData",
             "biometryStart", "cancelRequest", "habeasData", "checkStatus")

# Copia de scenario/serialize.ts (toCookieScenario) y del escritor de js-cookie:
# el middleware solo ve esta cookie, asi que todo cambio al escenario que el
# servidor necesite (producto, afiliado, retoma, campana) tiene que ir aqui.
JS_GUARDAR = """(s) => {
  const lim = s.consumer && s.consumer.limits;
  const camp = s.endpoints.campaigns.variant;
  const cmp = camp === 'aprobada' ? '2'
    : (camp === 'sinCampana' || camp.startsWith('http')) ? undefined : '1';
  const c = {v: 1, p: s.product, wt: s.affiliate.workerType, cat: s.affiliate.categoria,
    nov: s.affiliate.noveltyType, mod: s.consumer && s.consumer.modalidad,
    emp: s.consumer && s.consumer.companiesCount,
    lim: lim ? [lim.valorMinimo, lim.valorMaximo, lim.plazoMinimo, lim.plazoMaximo] : undefined,
    cs: s.endpoints.checkStatus.variant, oa: s.offer && s.offer.montoAprobado, cmp,
    case: {e: s.case.estado, ps: s.case.pasoPendiente, id: s.case.idCaso}};
  const valor = encodeURIComponent(JSON.stringify(c))
    .replace(/%(2[346BF]|3[AC-F]|40|5[BDE]|60|7[BCD])/g, decodeURIComponent);
  const base = location.pathname.split('/').filter(Boolean)[0] || '';
  const vence = new Date(Date.now() + 864e5).toUTCString();
  localStorage.setItem('cre_mock_scenario', JSON.stringify(s));
  document.cookie = 'cre_mock=' + valor + '; path=/' + base + '; expires=' + vence
    + '; SameSite=Lax';
  return c;
}"""

# Con el mock no hay WebSocket real: MSW reemplaza la clase y entrega los
# mensajes con dispatchEvent. Se copian a localStorage (el front borra el
# sessionStorage al rechazar o cerrar sesion) y drenar() los pasa al observador.
JS_GANCHO_WS = """(() => {
  if (window.__mockWsGancho) return;
  window.__mockWsGancho = true;
  const original = EventTarget.prototype.dispatchEvent;
  EventTarget.prototype.dispatchEvent = function (ev) {
    try {
      if (ev && ev.type === 'message' && this && typeof this.url === 'string'
          && /execute-api|amazonaws/.test(this.url)) {
        const q = JSON.parse(localStorage.getItem('__mock_ws_q') || '[]');
        q.push({url: this.url, data: String(ev.data)});
        localStorage.setItem('__mock_ws_q', JSON.stringify(q));
      }
    } catch (e) {}
    return original.call(this, ev);
  };
})();"""

JS_DRENAR = """() => {
  const q = localStorage.getItem('__mock_ws_q');
  localStorage.removeItem('__mock_ws_q');
  return q ? JSON.parse(q) : [];
}"""


def producto_de(opciones):
    if opciones.get("entrada") == "cupo":
        return "CUPO"
    return opciones.get("slug") or "libre-inversion"


def escenario(page):
    texto = page.evaluate("(k) => localStorage.getItem(k)", CLAVE_ESCENARIO)
    return json.loads(texto) if texto else None


def guardar(page, esc):
    """Escribe escenario y cookie como lo haria la home. Hay que recargar
    para que el mock en memoria lo tome."""
    return page.evaluate(JS_GUARDAR, esc)


def esperar_worker(page, segundos=20):
    fin = time.time() + segundos
    while time.time() < fin:
        if page.evaluate("() => !!(navigator.serviceWorker && navigator.serviceWorker.controller)"
                         " && !!document.querySelector('[data-mock-banner]')"):
            return True
        page.wait_for_timeout(300)
    return False


def activar(page, base=BASE_DEV, producto="CUPO"):
    """Abre la home, activa el mock si hace falta y deja el happy path del
    producto. Devuelve (ok, detalle)."""
    page.goto(base, wait_until="domcontentloaded", timeout=60000)
    try:
        page.get_by_text("Modo mock", exact=True).first.wait_for(timeout=20000)
    except Exception:
        return False, "la home no muestra 'Modo mock' (%s): este ambiente no tiene el mock" % page.url
    if not page.locator("[data-mock-banner]").count():
        page.get_by_role("button", name="Activo", exact=True).click()
        page.wait_for_selector("[data-mock-banner]", timeout=30000)
    if not esperar_worker(page):
        return False, "el service worker del mock no tomo el control"
    page.locator("input[name=mockProduct][value='%s']" % producto).check(force=True)
    page.wait_for_timeout(500)
    page.get_by_role("button", name="Restaurar happy path").first.click()
    page.wait_for_timeout(500)
    esc = escenario(page)
    if not esc or esc.get("product") != producto:
        return False, "el escenario no quedo en %s: %s" % (producto, esc and esc.get("product"))
    return True, "mock activo, happy path de %s" % producto


def aplicar(page, opciones, nuevo_caso=lambda: str(int(time.time() * 1000))[-8:]):
    """Lo de --mock-variante / --mock-delays / --mock-retoma / --mock-afiliado
    sobre el escenario actual, y recarga. Devuelve la lista de cambios."""
    esc = escenario(page)
    cambios = []
    for texto in opciones.get("mock_variante") or []:
        clave, _, valor = texto.partition("=")
        endpoint, _, campo = clave.partition(".")
        if endpoint not in esc["endpoints"] or not valor:
            raise ValueError("--mock-variante %r: endpoint desconocido o sin valor (%s)"
                             % (texto, ", ".join(ENDPOINTS)))
        campo = {"": "variant", "ws": "wsStepStatus", "delay": "delayMs"}[campo]
        esc["endpoints"][endpoint][campo] = int(valor) if campo == "delayMs" else valor
        cambios.append(texto)
    if opciones.get("mock_delays"):
        http, ws, bio = [int(x) for x in opciones["mock_delays"].split(",")]
        esc["delays"] = {"httpMs": http, "wsMs": ws, "biometryMs": bio}
        cambios.append("delays %s" % opciones["mock_delays"])
    if opciones.get("mock_afiliado"):
        esc["affiliate"]["workerType"] = opciones["mock_afiliado"]
        cambios.append("afiliado %s" % opciones["mock_afiliado"])
    if opciones.get("mock_limites"):
        vmin, vmax, pmin, pmax = [int(x) for x in opciones["mock_limites"].split(",")]
        esc.setdefault("consumer", {}).setdefault("limits", {}).update(
            valorMinimo=vmin, valorMaximo=vmax, plazoMinimo=pmin, plazoMaximo=pmax)
        cambios.append("limites valor %d-%d, plazo %d-%d" % (vmin, vmax, pmin, pmax))
    if opciones.get("mock_monto"):
        esc.setdefault("offer", {})["montoAprobado"] = int(opciones["mock_monto"])
        cambios.append("monto aprobado %s" % opciones["mock_monto"])
    if opciones.get("mock_retoma"):
        paso = opciones["mock_retoma"]
        estado = "CASE_IN_PROGRESS_PROMOTER" if paso == "promotor" else "IN_PROGRESS"
        esc["case"] = {"estado": estado, "pasoPendiente": "REQUEST_DATA" if paso == "promotor"
                       else paso, "idCaso": nuevo_caso()}
        cambios.append("retoma %s (caso %s)" % (paso, esc["case"]["idCaso"]))
    if cambios:
        guardar(page, esc)
        page.reload(wait_until="domcontentloaded", timeout=60000)
        esperar_worker(page)
    return cambios


def rechaza_validaciones(opciones):
    """True si el escenario pide un rechazo antes de crear el caso."""
    for texto in opciones.get("mock_variante") or []:
        clave, _, valor = texto.partition("=")
        if clave in ("rights", "restrictiveLists", "ascard", "siif") and valor != "ok":
            return True
        if clave == "validate" and valor != "ok":
            return True
    return False


def rechaza_en_validate(opciones):
    return any(t.startswith("validate.ws=") and not t.endswith("=OK")
               for t in opciones.get("mock_variante") or [])


def enganchar_ws(page):
    page.context.add_init_script(JS_GANCHO_WS)
    try:
        page.evaluate(JS_GANCHO_WS)
    except Exception:
        pass


def drenar(page, obs):
    """Pasa al observador los mensajes que entrego el mock por el WebSocket."""
    try:
        items = page.evaluate(JS_DRENAR)
    except Exception:
        return 0
    for it in items:
        obs.sockets.guardar_frame(page, SimpleNamespace(url=it.get("url") or WS_DEV),
                                  "recibido", it.get("data") or "")
    return len(items)
