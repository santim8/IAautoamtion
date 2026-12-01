"""E2E de Cupo de Credito normal (sin novedad) con el modo mock del front: el
mismo validador de `e2e`, pero con el back simulado por el mock (MSW) de dev.
Sirve cuando QA o dev estan caidos (p. ej. request-data) o para forzar
rechazos, retomas y errores sin data.

Solo Cupo normal sin novedad (creacion). Aumento y reactivacion no funcionan
hoy (6/11: M16 del mock, M17 del front) y Consumo tiene otras pantallas: se
automatizan aparte (--slug / --entrada se ignoran).

  python -m colsubsidio_flow mock-e2e --documento CC:91156652
  python -m colsubsidio_flow mock-e2e ... --mock-monto 5000000       (otro monto aprobado)
  python -m colsubsidio_flow mock-e2e ... --mock-variante validate.ws=AGE_OUT_OF_RANGE
  python -m colsubsidio_flow mock-e2e ... --mock-retoma LOADING_OFFER   (retoma)
  python -m colsubsidio_flow mock-e2e ... --mock-delays 200,300,1000    (rapido)

Que hace distinto de `e2e`:
  - Antes del login abre la home de dev, activa el mock y deja el happy path
    de Cupo (creacion), mas lo de --mock-monto, --mock-variante,
    --mock-delays, --mock-afiliado (D/I/F/P) y --mock-retoma (paso o promotor).
  - Llega hasta `fin` por defecto (--hasta para parar antes), sin
    prevalidacion (la cedula no importa: valida el mock), con politicas en
    modo --rapido y sin /request/check por API (lo simula el middleware).
  - Biometria: no la hace por API; el BIOMETRY_RESULT lo manda el mock solo.
  - El WebSocket del mock no es real: se captura en la pagina y se le pasa al
    observador, asi el reporte y las validaciones de socket siguen igual.
  - El mock responde 200 donde el back real da 202 (validate, request-data,
    motor, offer-config): queda como CONOCIDO, no como FAIL.
  - Con un rechazo en validate (--mock-variante validate.ws=...) revisa M1: el
    front no debe seguir a informacion-personal despues del rechazo, ni al
    recargar ni al volver a iniciar sesion.

La sesion es la de siempre: --sesion token por defecto (JWT de token/ciam por
API, sin clave), --sesion clave o --conectar PUERTO. Claude lo corre solo.
El mock solo existe en dev (d2b80); con --ambiente cert falla al activarlo.
Primera corrida (6/11, creacion): PASA CON CONOCIDOS, 35 PASS, 7 CONOCIDO.
Evidencia: evidences/mock-e2e_<producto>_<numero>_<fecha>/.
"""
import contextlib
import re
import time

from .. import mock
from ..core import reporte as log
from . import e2e_test as e2e
from . import hasta_politicas_test as hp

from observador.alcance import patron_endpoint  # noqa: E402  (raiz del repo, via _rutas)

NOMBRE = "E2E Cupo con mock"
TEST_ID = "mock-e2e"
AUTORES = "Santiago Correa"
CATEGORIAS = ("E2E", "MOCK")
DATA_PROVIDER = "e2e"
URL = hp.URL
MANEJA_HASTA_LOGIN = True
MANEJA_DEJAR_ABIERTO = True

# Diferencias de contrato del mock que no son defectos de la app.
CONOCIDOS_MOCK = [
    (r"responde 202", "mock: responde 200 donde el back real da 202 (reporte modo mock, M13)"),
    (r"^Se creo el caso", "mock: el idCaso es simulado, no hay caso en Bizagi"),
    (r"contrato de la respuesta -- validacion=VALIDACION_", "mock: resultadoValidacion.validacion "
     "distinto del back real (SAP-AFILIACIONES, ASCARD-TMS-CUPO, SIIF-OBLIGACIONES) (M15)"),
]
# Con un rechazo pedido en validate el mensaje en politicas es lo esperado.
CONOCIDOS_RECHAZO = [
    (r"^Mensaje en politicas", "esperado: el escenario pide un rechazo en validate"),
    (r"^Socket VALIDATION", "esperado: el escenario pide un rechazo en validate"),
    (r"no confirmo VALIDATION", "esperado: el escenario pide un rechazo en validate"),
]
INTERVALO_DRENAJE_S = 1.0
# Campos de Consumo que el llenador de e2e no conoce: (patron de la etiqueta, dato).
# Plazo dentro de los limites de los tres presets del mock (12 a 60/84 meses).
DATOS_CONSUMO = [
    (r"plazo", "36"),
    (r"saldo", "5000000"),          # compra de cartera: saldo del credito a comprar
]
# Consumo: la simulacion de cuota habilita Continuar en informacion personal.
CALCULAR = re.compile(r"^\s*Calcular cr[eé]dito\s*$", re.I)
# Informacion personal de Consumo tiene mas tramos que la de Cupo (contacto,
# destino, valor y plazo con su calculo, ingresos...).
MAX_CLICS_CONSUMO = 12
# Endpoints de Consumo que el observador no rastrea (los suyos son de Cupo).
ENDPOINTS_EXTRA = ["/request/offer-config", "/request/pep-data", "/request/billing-data",
                   "/quota-simulation", "/debt-consolidation-entities", "/request/biometry/process"]


def necesita_clave(opciones):
    return e2e.necesita_clave(opciones)


def url_inicial(opciones):
    return e2e.url_inicial(opciones)


def opciones_mock(opciones, consumo=False):
    o = dict(opciones)
    if consumo:                     # mock-e2e-consumo: el subproducto sale de --slug
        o["entrada"] = "consumo"
        o["slug"] = opciones.get("slug") or "libre-inversion"
    else:                           # mock-e2e: solo Cupo de Credito
        o["entrada"] = "cupo"
        o["slug"] = None
    o["hasta"] = opciones.get("hasta") or "fin"
    o["sin_prevalidar"] = True
    o["sin_biometria"] = True
    o["rapido"] = True
    return o


@contextlib.contextmanager
def parches(driver, opciones, usuario):
    """Cambia lo de e2e/hasta-politicas que el mock no necesita o hace distinto,
    y lo deja como estaba al salir."""
    originales = {
        (hp, "armar_observador"): hp.armar_observador,
        (e2e, "caso_en_curso"): e2e.caso_en_curso,
        (e2e, "biometria"): e2e.biometria,
        (e2e, "validar_servicios"): e2e.validar_servicios,
        (e2e, "recargar"): e2e.recargar,
        (e2e, "frames"): e2e.frames,
        (e2e, "dato_para"): e2e.dato_para,
        (e2e, "boton_avanzar"): e2e.boton_avanzar,
        (e2e, "MAX_CLICS"): e2e.MAX_CLICS,
        (e2e, "CONOCIDOS"): e2e.CONOCIDOS,
    }
    calculado = {"url": None, "valores": None}
    rechazo = mock.rechaza_en_validate(opciones)

    def armar_observador(usuario, opc, nombre="hasta-politicas"):
        obs, flujo = originales[(hp, "armar_observador")](usuario, opc, "mock-" + nombre)
        # el observador rastrea offer-config solo con la ruta de Cupo (product/2)
        for e in ENDPOINTS_EXTRA:
            if e not in obs.alcance.endpoints:
                obs.alcance.endpoints.append(e)
                obs.alcance.endpoints_rx.append((e, patron_endpoint(e)))
        tick, parar, ultimo = obs.tick, obs.parar, [0.0]

        def tick_con_ws():
            tick()
            if time.time() - ultimo[0] >= INTERVALO_DRENAJE_S:
                ultimo[0] = time.time()
                mock.drenar(driver.page, obs)

        def parar_con_ws(*a, **k):
            mock.drenar(driver.page, obs)
            return parar(*a, **k)

        obs.tick, obs.parar = tick_con_ws, parar_con_ws
        return obs, flujo

    def caso_en_curso(*_a, **_k):
        return None     # el check-status lo simula el middleware con la cookie cre_mock

    def biometria(drv, obs, _usuario, opc):
        e2e.check("Verifica tu identidad" in hp.texto_pantalla(drv), "Pantalla de verificacion "
                  "de identidad", e2e.corto(hp.texto_pantalla(drv)))
        boton, texto = e2e.boton_avanzar(drv.page)
        if boton is not None and boton.is_enabled():
            log.info("Clic en '%s' (abre la pagina 'Biometria simulada')" % texto)
            boton.click()
        log.info("mock: el BIOMETRY_RESULT lo manda el mock tras el delay de biometria")
        return e2e.esperar_cambio(drv, obs, opc, "biometria", 90)

    def validar_servicios(obs, estado):
        originales[(e2e, "validar_servicios")](obs, estado)
        revisar_mock(obs, estado)

    def recargar(drv, obs, opc, pantalla, estado):
        """Con rechazo en validate: el mensaje es lo esperado; se recarga una
        vez para ver M1 (el front no debe seguir a informacion-personal)."""
        if not rechazo:
            return originales[(e2e, "recargar")](drv, obs, opc, pantalla, estado)
        if estado.get("m1_revisado"):
            return False
        estado["m1_revisado"] = estado["cumplido"] = True
        log.pass_("Con el rechazo en validate el front muestra el mensaje en %s: %s"
                  % (pantalla, e2e.corto(hp.texto_pantalla(drv), 200)))
        drv.page.reload(wait_until="domcontentloaded", timeout=60000)
        hp.esperar(drv, obs, 8)
        despues = e2e.pantalla_de(drv.page.url, opc)
        e2e.check(despues not in e2e.PANTALLAS[2:], "M1: al recargar tras el rechazo el front no "
                  "sigue el flujo", "fue a %s (el mock dejo el caso en curso en REQUEST_DATA)"
                  % despues)
        if despues not in e2e.PANTALLAS[2:] and opc.get("sesion") != "clave":
            # el front cerro la sesion: se vuelve a entrar para ver si retoma
            log.info("Tras el rechazo quedo en %s: se vuelve a iniciar sesion para ver si el "
                     "front retoma un caso que no deberia existir" % despues)
            hp.iniciar_sesion_token(drv, usuario, opc)
            hp.esperar(drv, obs, 10)
            reentra = e2e.pantalla_de(drv.page.url, opc)
            e2e.check(reentra not in e2e.PANTALLAS[2:], "M1: al volver a entrar tras el rechazo el "
                      "front no retoma el caso", "retoma en %s: el mock dejo el caso en curso en "
                      "REQUEST_DATA" % reentra)
        return False

    def frames(obs):
        # lo que el mock ya entrego y sigue en la cola de la pagina
        mock.drenar(driver.page, obs)
        return originales[(e2e, "frames")](obs)

    def dato_para(etiqueta, usr):
        # campos de Consumo que el llenador de e2e no conoce
        for patron, valor in DATOS_CONSUMO:
            if re.search(patron, etiqueta, re.I):
                return valor
        return originales[(e2e, "dato_para")](etiqueta, usr)

    def boton_avanzar(page):
        """Consumo: con Continuar deshabilitado, primero 'Calcular credito'
        (quota-simulation), una vez por cada valor y plazo."""
        boton, texto = originales[(e2e, "boton_avanzar")](page)
        if boton is not None and boton.is_enabled():
            return boton, texto
        calcular = page.get_by_role("button", name=CALCULAR)
        if not (calcular.count() and calcular.first.is_visible() and calcular.first.is_enabled()):
            return boton, texto
        valores = page.evaluate("() => [...document.querySelectorAll('input')]"
                                ".filter(i => i.offsetParent).map(i => i.value).join('|')")
        if calculado["url"] == page.url and calculado["valores"] == valores:
            return boton, texto
        calculado.update(url=page.url, valores=valores)
        return calcular.first, calcular.first.inner_text().strip()

    hp.armar_observador = armar_observador
    e2e.frames = frames
    e2e.dato_para = dato_para
    e2e.boton_avanzar = boton_avanzar
    e2e.MAX_CLICS = MAX_CLICS_CONSUMO
    e2e.caso_en_curso = caso_en_curso
    e2e.biometria = biometria
    e2e.validar_servicios = validar_servicios
    e2e.recargar = recargar
    e2e.CONOCIDOS = (list(originales[(e2e, "CONOCIDOS")]) + CONOCIDOS_MOCK
                     + (CONOCIDOS_RECHAZO if rechazo else []))
    try:
        yield
    finally:
        for (modulo, nombre), valor in originales.items():
            setattr(modulo, nombre, valor)


CONSOLA = []        # errores de la pagina (console.error y excepciones sin atrapar)


def escuchar_consola(page):
    def guardar(texto):
        if len(CONSOLA) < 40 and texto not in CONSOLA:
            CONSOLA.append(texto)
    page.on("console", lambda m: m.type == "error" and guardar("console.error: %s" % m.text[:300]))
    page.on("pageerror", lambda e: guardar("excepcion: %s" % str(e)[:300]))


def revisar_mock(obs, estado):
    """Al cerrar: errores de consola y que el WebSocket del mock haya llegado."""
    log.seccion("mock")
    ruido = ("Failed to load resource", "favicon", "gigya", "clarity", "tiktok", "facebook")
    errores = [c for c in CONSOLA if not any(r.lower() in c.lower() for r in ruido)]
    for c in errores[:15]:
        log.warning("Consola: %s" % c)
    if not errores:
        log.info("Sin errores de consola de la app")
    vistos = e2e.frames(obs)
    if not estado["camino"]:
        log.info("Sin sesion no hay WebSocket que revisar")
    elif vistos:
        log.pass_("Mensajes del WebSocket del mock capturados: %s"
                  % ", ".join("%s %s" % par for par in vistos))
    else:
        log.fail("No se capturo ningun mensaje del WebSocket del mock")


def preparar(driver, usuario, opciones):
    """Activa el mock y arma el escenario. True si quedo listo."""
    log.seccion("mock")
    producto = mock.producto_de(opciones)
    base = hp.base_de(opciones)
    mock.enganchar_ws(driver.page)
    del CONSOLA[:]
    escuchar_consola(driver.page)
    ok, detalle = mock.activar(driver.page, base, producto)
    if not e2e.check(ok, "Mock activo con el happy path de %s" % producto, detalle):
        return False
    try:
        cambios = mock.aplicar(driver.page, opciones)
    except ValueError as e:
        log.fail(str(e))
        return False
    driver.page.evaluate("() => localStorage.removeItem('__mock_ws_q')")
    log.info("Escenario: %s" % ("; ".join(cambios) if cambios else "happy path"))
    # la cedula no importa: valida el mock. Un rechazo en SAP/ASCARD/SIIF se
    # espera como mensaje en validaciones (el de validate lo maneja recargar)
    usuario.esperado = {"pantalla": "mensaje"} if mock.rechaza_validaciones(opciones) else None
    return True


def correr(driver, usuario, opciones, consumo=False, parches_extra=None):
    opc = opciones_mock(opciones, consumo)
    if not preparar(driver, usuario, opc):
        return
    with parches(driver, opc, usuario), (parches_extra or contextlib.nullcontext)():
        e2e.run(driver, usuario, opc)


def run(driver, usuario, opciones):
    correr(driver, usuario, opciones)


def al_terminar(opciones):
    e2e.al_terminar(opciones)
