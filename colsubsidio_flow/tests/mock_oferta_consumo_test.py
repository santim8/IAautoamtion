"""Personalizacion de la oferta de Libre Inversion (HU 227147) con el modo mock
del front de dev: recorre la oferta, sus modales, el ajuste de valor y plazo,
la informacion para desembolso, el abandono y los resultados del motor, y los
compara con el Figma y con la respuesta del GET de oferta.

  python -m colsubsidio_flow mock-oferta-consumo --documento CC:91156652 --headless
  python -m colsubsidio_flow mock-oferta-consumo ... --capturas evidences/<carpeta>
  python -m colsubsidio_flow mock-oferta-consumo ... --escenarios base,extraprima

Escenarios (todos por defecto, en este orden):
  base         preset sin extraprima, libranza: oferta, modales, ajuste con los 3
               intentos, recarga, desembolso en libranza y modal de abandono
  extraprima   preset con extraprima: fila Extraprima y sin link de ajuste
  nolibranza   modalidad No libranza: debito automatico y abandono confirmado
  errores      GET de oferta en 404 y 500, y offer-adjustment en 500
  motor        retoma en LOADING_OFFER con el motor en OK, FAIL, MANUAL y
               CASE_FOR_REVIEW

Cada escenario activa el mock (home de dev), arma el escenario, retoma el caso
y entra con el login por token. La cedula no importa: valida el mock.
Las diferencias de texto con Figma van como WARN; las de comportamiento o de
valores frente al GET, como FAIL. Pantallazos solo con --capturas.
"""
import contextlib
import json
import os
import re
import time
import unicodedata

from .. import mock
from ..core import reporte as log
from . import hasta_politicas_test as hp

NOMBRE = "Oferta Libre Inversion con mock"
TEST_ID = "227147"
AUTORES = "Santiago Correa"
CATEGORIAS = ("MOCK",)
DATA_PROVIDER = "e2e"
URL = mock.BASE_DEV
MANEJA_HASTA_LOGIN = True
MANEJA_DEJAR_ABIERTO = True

ESCENARIOS = ("base", "extraprima", "nolibranza", "errores", "motor")
SLUG = "libre-inversion"
ESPERA_OFERTA_S = 90

# Figma de Consumo (colsubsidio_flow/data/contenido/mujeres.md, secciones 10 a 12)
# con los reemplazos de Libre Inversion (libre-inversion.md).
FIGMA = {
    "saludo": "¡Felicidades {nombre}, este es el valor aprobado para tu solicitud!",
    "etiqueta_valor": "Valor aprobado + FGA",
    "producto": "Crédito de Libre Inversión",
    "filas": {"cuota": "Cuota mensual", "seguros": "Seguros mensuales", "extraprima": "Extraprima",
              "nmv": "Tasa N.M.V.", "ea": "Tasa E.A.", "fga": "Comisión FGA",
              "desembolsar": "Valor a desembolsar", "modalidad": "Modalidad"},
    "alerta_titulo": "Antes del desembolso, validaremos nuevamente tu solicitud",
    "alerta_texto": "Aceptar tu crédito no implica un desembolso inmediato. Haremos unas validaciones "
                    "adicionales; si hay ajustes en las condiciones, te informaremos a través de tu "
                    "canal de notificaciones.",
    "toast_aprobado": "Tienes un valor aprobado.",
    "modales": {
        "cuota": ("¿Qué es la cuota mensual?",
                  "Es el valor que pagas cada mes e incluye el pago de tu crédito y los seguros "
                  "asociados. Ten en cuenta que el valor de la cuota puede variar con el tiempo."),
        "seguros": ("Seguros de tu crédito",
                    "Tu crédito incluye un seguro de vida que paga el saldo de tu deuda en caso de "
                    "fallecimiento o incapacidad total y permanente. Si eres dependiente, también "
                    "incluye un seguro de desempleo que cubre tus cuotas hasta por 9 meses. El valor "
                    "de los seguros puede variar con el tiempo."),
        "extraprima": ("¿Qué es la extraprima?",
                       "Es un valor adicional al costo de tu seguro de vida. Aplica cuando la "
                       "aseguradora valora de manera especial las condiciones de salud que "
                       "declaraste. Este valor se incluye en tu cuota mensual."),
        "nmv": ("Tasa nominal mes vencido",
                "Es la tasa de interés que se aplica al saldo restante al final de cada mes. La tasa "
                "presentada es representativa y varia mes a mes."),
        "ea": ("Tasa efectiva anual",
               "Es el costo total de un crédito expresado como porcentaje anual. La tasa presentada "
               "es representativa y varia mes a mes."),
        "fga": ("Comisión FGA Fondo de Garantías",
                "Es el valor que se cobra por el respaldo del FGA (Fondo de Garantías), que actúa "
                "como fiador de tu crédito y facilita su aprobación. Su valor se suma al monto que "
                "solicitaste."),
        "desembolsar": ("¿Qué es el valor a desembolsar?",
                        "Es el dinero que te consignaremos en tu cuenta bancaria una vez se apruebe "
                        "tu solicitud. Este valor no incluye la comisión del FGA (Fondo de Garantías)."),
        "libranza": ("Modalidad libranza",
                     "Es el pago de tus cuotas mediante descuento directo de tu salario. Por el "
                     "convenio de tu empresa con Colsubsidio, tu crédito cuenta con una tasa "
                     "preferencial."),
        "no_libranza": ("Modalidad no libranza",
                        "Es el pago de tus cuotas directamente por tu cuenta, a través de los canales "
                        "habilitados por Colsubsidio. Tú eliges el canal que más te convenga cada mes."),
    },
    "ajuste_azul": "Tienes {n} intentos para ajustar el valor y el plazo. Al modificarlos, los valores "
                   "de tu crédito pueden cambiar.",
    "ajuste_amarilla": "Te queda un intento para ajustar el valor y el plazo. Al modificarlo, los "
                       "valores de tu crédito pueden cambiar.",
    "ajuste_roja": "Ya no tienes intentos para ajustar el valor y el plazo. Puedes seleccionar "
                   "nuevamente el valor aprobado o alguna de las opciones que has calculado.",
    "fuera_rango": "Ingresa un valor dentro del rango establecido",
    "toast_ok": "Actualizaste el valor y el plazo exitosamente.",
    "toast_error": "Hubo un inconveniente al actualizar tu crédito. Intenta nuevamente.",
    "selector": "¿Qué valor y plazo deseas usar?",
    "desembolso_titulo": "Información para desembolso",
    "titularidad": "Declaro que soy titular de la cuenta registrada y autorizo libre, expresa e "
                   "irrevocablemente a Colsubsidio para consignar en ella, el valor del desembolso "
                   "del crédito en caso de ser aprobado.",
    "debito_pregunta": "¿Deseas débito automático para pagar tus cuotas mensuales?",
    "debito_cuenta": "Cuenta para generar débito automático",
    "debito_casilla": "Declaro que soy titular de la cuenta registrada y autorizo libre, expresa e "
                      "irrevocablemente a Colsubsidio para debitar automáticamente de ella, el valor "
                      "de la cuota mensual del crédito en caso de ser aprobado.",
    "debito_alerta": "Esta autorización no libera al deudor para que en caso de no generarse el débito "
                     "de la cuenta, cumpla con el pago de las cuotas en las fechas fijadas en el plan "
                     "de pagos, haciendo uso de la red dispuesta por Colsubsidio para este fin.",
    "debito_otra": "Ingresa los datos de tu cuenta bancaria, para el débito automático de tus cuotas "
                   "mensuales:",
    "negada": ("Lo sentimos, no fue posible aprobar tu solicitud",
               "Te invitamos a explorar otros productos y servicios que te ofrece Colsubsidio. "
               "Agradecemos tu interés y esperamos poder servirte en el futuro.",
               "Ir a otros servicios Colsubsidio"),
    "gestion": ("Un asesor continuará atendiendo tu solicitud",
                "Recibirás atención personalizada para indicarte los pasos a seguir. Si lo prefieres, "
                "puedes comunicarte al número celular 3134249704.",
                "Ir a Colsubsidio.com"),
    "carga": "Estamos revisando tu solicitud. Solo tomará unos segundos",
}
ACCIONES = {"Abandonar solicitud", "Ajustar valor y plazo", "Aceptar crédito", "Panel del mock",
            "Continuar", "Volver"}
RED = []            # [{url, metodo, status, body, post}] del escenario en curso
HALLAZGOS = []      # (escenario, tipo, mensaje) para el resumen


# ---------------------------------------------------------------- utilidades
def necesita_clave(_opciones):
    return False


def url_inicial(_opciones):
    return mock.BASE_DEV


def norm(texto):
    texto = unicodedata.normalize("NFC", texto or "").replace("​", "")
    return re.sub(r"\s+", " ", texto).strip()


def digitos(texto):
    return re.sub(r"\D", "", str(texto or ""))


def anotar(tipo, mensaje):
    HALLAZGOS.append((log.actual().seccion, tipo, mensaje))
    {"PASS": log.pass_, "FAIL": log.fail, "WARN": log.warning, "INFO": log.info}[tipo](mensaje)


def check(ok, nombre, detalle=""):
    anotar("PASS" if ok else "FAIL", nombre + ("" if ok or not detalle else " -- " + detalle))
    return ok


def texto_figma(clave_figma, real, esperado):
    """Diferencia de contenido con Figma: WARN, no FAIL."""
    if norm(real) == norm(esperado):
        anotar("PASS", "%s igual a Figma: «%s»" % (clave_figma, norm(real)[:120]))
        return True
    anotar("WARN", "%s distinto de Figma -- front: «%s» | Figma: «%s»"
           % (clave_figma, norm(real)[:240], norm(esperado)[:240]))
    return False


def captura(drv, nombre):
    if not drv.capturas:
        return
    with contextlib.suppress(Exception):
        drv.page.screenshot(path=os.path.join(drv.capturas, "%02d_%s.png"
                                              % (len(os.listdir(drv.capturas)) + 1, nombre)),
                            full_page=True)


@contextlib.contextmanager
def paso(drv, nombre):
    try:
        yield
    except Exception as e:
        anotar("FAIL", "%s: excepcion %s" % (nombre, str(e).strip().split("\n")[0][:300]))
        captura(drv, "error_" + re.sub(r"\W+", "_", nombre)[:40])


def escuchar_red(page):
    def on_resp(r):
        u = r.url
        if not any(k in u for k in ("/request/offer", "offer-adjustment", "debt-consolidation",
                                    "cancel-request", "check-status", "decision-engine")):
            return
        try:
            cuerpo = r.text()
        except Exception:
            cuerpo = ""
        try:
            post = r.request.post_data
        except Exception:
            post = None
        RED.append({"url": u, "metodo": r.request.method, "status": r.status, "body": cuerpo,
                    "post": post, "ts": time.time()})
    page.on("response", on_resp)


def llamadas(fragmento, metodo=None):
    return [r for r in RED if fragmento in r["url"] and (metodo is None or r["metodo"] == metodo)]


def oferta_get():
    gets = llamadas("/request/offer/", "GET")
    if not gets:
        return None
    try:
        return json.loads(gets[-1]["body"]).get("obtenerOfertaCredito")
    except Exception:
        return None


def body(page):
    try:
        return page.inner_text("body")
    except Exception:
        return ""


def dialogo(page):
    return page.locator("[role=dialog]").last


def hay_dialogo(page):
    return page.locator("[role=dialog]:visible").count() > 0


def esperar_texto(page, patron, segundos=10):
    fin = time.time() + segundos
    while time.time() < fin:
        if re.search(patron, body(page)):
            return True
        page.wait_for_timeout(250)
    return False


# ---------------------------------------------------------------- preparar escenario
def preparar(drv, usuario, nombre, preset="libre-inversion-sin-extraprima", modalidad="LIBRANZA",
             retoma="OFFER_CONFIG_RESULT", variantes=None):
    log.seccion(nombre)
    del RED[:]
    page = drv.page
    ok, detalle = mock.activar(page, mock.BASE_DEV, SLUG)
    if not check(ok, "Mock activo con el happy path de Libre Inversion", detalle):
        return False
    esc = mock.escenario(page)
    esc["consumer"]["offerPreset"] = preset
    esc["consumer"]["modalidad"] = modalidad
    mock.guardar(page, esc)
    cambios = mock.aplicar(page, {"mock_retoma": retoma, "mock_variante": variantes or []})
    page.evaluate("() => { sessionStorage.removeItem('cre_mock_offer_adjustment'); }")
    anotar("INFO", "Escenario: preset %s, %s, %s" % (preset, modalidad, "; ".join(cambios)))
    return hp.iniciar_sesion_token(drv, usuario, {"entrada": "consumo", "slug": SLUG})


def esperar_oferta(drv):
    """Espera la oferta y anota si se vio el toast de valor aprobado."""
    page = drv.page
    fin = time.time() + ESPERA_OFERTA_S
    toast = ""
    patron = re.compile(r"Tienes un valor aprobado\.?")

    def ver():
        m = patron.search(body(page))
        return m.group(0) if m else ""
    while time.time() < fin:
        toast = toast or ver()
        if page.get_by_role("button", name="Aceptar crédito").count():
            break
        page.wait_for_timeout(300)
    else:
        return None
    for _ in range(10):
        toast = toast or ver()
        page.wait_for_timeout(200)
    return toast


# ---------------------------------------------------------------- lectura de la oferta
def leer_oferta(page):
    """{'etiqueta','valor','plazo','producto','filas': [(etiqueta, valor)], 'alerta'}"""
    lineas = [norm(x) for x in body(page).split("\n") if norm(x)]
    res = {"filas": []}
    try:
        i = lineas.index("Plazo")
        res["etiqueta"], res["valor"], res["plazo"] = lineas[i - 2], lineas[i - 1], lineas[i + 1]
    except ValueError:
        try:
            j = next(k for k, l in enumerate(lineas) if l.startswith("Valor aprobado"))
            res["etiqueta"], res["valor"] = lineas[j], lineas[j + 1]
            res["plazo"] = lineas[j + 3] if lineas[j + 2] == "Plazo" else ""
        except StopIteration:
            return res
    try:
        p = next(k for k, l in enumerate(lineas) if l.startswith("Crédito"))
        a = next(k for k, l in enumerate(lineas) if l.startswith("Antes del desembolso"))
    except StopIteration:
        return res
    res["producto"] = lineas[p]
    filas = lineas[p + 1:a]
    res["filas"] = [(filas[k], filas[k + 1]) for k in range(0, len(filas) - 1, 2)]
    res["alerta"] = (lineas[a], lineas[a + 1] if a + 1 < len(lineas) else "")
    return res


def clave_fila(etiqueta, valor=""):
    e = etiqueta.lower()
    if "cuota" in e:
        return "cuota"
    if "extraprima" in e:
        return "extraprima"
    if "seguro" in e:
        return "seguros"
    if "n.m.v" in e or "nominal" in e:
        return "nmv"
    if "e.a" in e or "efectiva" in e:
        return "ea"
    if "fga" in e:
        return "fga"
    if "desembolsar" in e:
        return "desembolsar"
    if "modalidad" in e:
        return "no_libranza" if "no" in valor.lower() else "libranza"
    return None


def tasa(valor):
    return ("%.2f" % valor).replace(".", ",") + "%"


def esperados_de_get(o):
    op = o["opcionesPago"][0]
    return {"cuota": op["monto"], "seguros": o["seguros"], "extraprima": o.get("valorExtraPrima"),
            "nmv": tasa(op["tasaNMV"]), "ea": tasa(op["tasaEA"]),
            "fga": o.get("comisionFGA", o.get("cargoFijoFGAMujeres")),
            "desembolsar": o.get("valorADesembolsar", o["montoAprobado"]),
            "libranza": "Libranza", "no_libranza": "No libranza"}


def validar_oferta(drv, o, titulo="Oferta", esperar_extraprima=False):
    """Encabezado, filas y alerta frente al GET y al Figma."""
    page = drv.page
    v = leer_oferta(page)
    if not check(bool(v.get("filas")), "%s: se leyeron las condiciones" % titulo,
                 norm(body(page))[:300]):
        return v
    op = o["opcionesPago"][0]
    texto_figma("%s: etiqueta del valor" % titulo, v.get("etiqueta", ""), FIGMA["etiqueta_valor"])
    check(digitos(v.get("valor")) == digitos(int(o["valorAprobadoConFGA"])),
          "%s: el valor del encabezado es valorAprobadoConFGA (%s)" % (titulo, v.get("valor")),
          "GET %s" % o["valorAprobadoConFGA"])
    check(digitos(v.get("plazo")) == str(op["cantidadCuotas"]),
          "%s: el plazo es cantidadCuotas (%s)" % (titulo, v.get("plazo")), "GET %s" % op["cantidadCuotas"])
    texto_figma("%s: título del producto" % titulo, v.get("producto", ""), FIGMA["producto"])
    esperados = esperados_de_get(o)
    vistas = set()
    for etiqueta, valor in v["filas"]:
        clave = clave_fila(etiqueta, valor)
        vistas.add(clave if clave not in ("libranza", "no_libranza") else "modalidad")
        figma = FIGMA["filas"].get(clave if clave not in ("libranza", "no_libranza") else "modalidad")
        if figma:
            texto_figma("%s: etiqueta de la fila %s" % (titulo, clave), etiqueta, figma)
        esp = esperados.get(clave)
        if clave in ("nmv", "ea", "libranza", "no_libranza"):
            check(norm(valor) == esp, "%s: fila %s = %s" % (titulo, clave, valor), "esperado %s" % esp)
        elif esp is not None:
            check(digitos(valor) == digitos(int(esp)), "%s: fila %s = %s, igual al GET" % (titulo, clave, valor),
                  "GET %s" % esp)
    check(("extraprima" in vistas) == esperar_extraprima,
          "%s: la fila Extraprima %s" % (titulo, "aparece" if esperar_extraprima else "no aparece"),
          "valorExtraPrima = %s" % o.get("valorExtraPrima"))
    orden = [clave_fila(e, val) for e, val in v["filas"]]
    anotar("INFO", "%s: orden de filas %s" % (titulo, orden))
    if v.get("alerta"):
        texto_figma("%s: título de la alerta" % titulo, v["alerta"][0], FIGMA["alerta_titulo"])
        texto_figma("%s: texto de la alerta" % titulo, v["alerta"][1], FIGMA["alerta_texto"])
    return v


def validar_modales(drv, titulo="Oferta"):
    page = drv.page
    v = leer_oferta(page)
    for etiqueta, valor in v.get("filas", []):
        clave = clave_fila(etiqueta, valor)
        with paso(drv, "modal %s" % clave):
            page.get_by_role("button", name=etiqueta, exact=True).first.click()
            dialogo(page).wait_for(state="visible", timeout=10000)
            page.wait_for_timeout(500)
            lineas = [norm(x) for x in dialogo(page).inner_text().split("\n") if norm(x)]
            esperado = FIGMA["modales"].get(clave)
            if esperado and lineas:
                texto_figma("%s: título del modal %s" % (titulo, clave), lineas[0], esperado[0])
                cuerpo = " ".join(l for l in lineas[1:] if l not in ("Entendido",)
                                  and not l.startswith(("Conoce más", "Consultar tasas")))
                texto_figma("%s: texto del modal %s" % (titulo, clave), cuerpo, esperado[1])
            links = [l for l in lineas if l.startswith(("Conoce más", "Consultar tasas"))]
            if links:
                anotar("INFO", "Modal %s trae el link %s" % (clave, links))
            boton = dialogo(page).get_by_role("button", name="Entendido")
            check(boton.count() > 0, "Modal %s tiene el botón «Entendido»" % clave)
            if boton.count():
                boton.first.click()
            else:
                page.keyboard.press("Escape")
            page.wait_for_timeout(600)
            check(not hay_dialogo(page), "Modal %s se cierra" % clave)


# ---------------------------------------------------------------- ajuste
def abrir_ajuste(page):
    page.get_by_role("button", name="Ajustar valor y plazo").first.click()
    dialogo(page).wait_for(state="visible", timeout=10000)
    page.wait_for_timeout(600)
    return dialogo(page)


def cerrar_dialogo(page):
    if hay_dialogo(page):
        cerrar = dialogo(page).get_by_role("button", name="Cerrar")
        if cerrar.count():
            cerrar.first.click()
        else:
            page.keyboard.press("Escape")
        page.wait_for_timeout(600)


def texto_dialogo(page):
    return norm(dialogo(page).inner_text()) if hay_dialogo(page) else ""


def escribir(campo, valor):
    campo.click()
    campo.press("Control+A")
    campo.press("Backspace")
    campo.type(str(valor), delay=20)


def ajustar(drv, valor, plazo, nombre):
    """Abre el modal, escribe valor y plazo y actualiza. Devuelve (llamo_servicio, texto_toast)."""
    page = drv.page
    antes = len(llamadas("offer-adjustment"))
    d = abrir_ajuste(page)
    campos = d.locator("input")
    escribir(campos.nth(0), valor)
    escribir(campos.nth(1), plazo)
    page.wait_for_timeout(400)
    actualizar = d.get_by_role("button", name=re.compile("Actualizar solicitud"))
    if not actualizar.is_enabled():
        anotar("FAIL", "%s: «Actualizar solicitud» deshabilitado con %s y %s meses -- %s"
               % (nombre, valor, plazo, texto_dialogo(page)[:200]))
        cerrar_dialogo(page)
        return False, ""
    actualizar.click()
    cargando = False
    toast = ""
    fin = time.time() + 15
    while time.time() < fin:
        txt = body(page)
        cargando = cargando or "Cargando" in txt
        for t in (FIGMA["toast_ok"], FIGMA["toast_error"]):
            if t in txt:
                toast = t
        if toast and not hay_dialogo(page):
            break
        page.wait_for_timeout(150)
    llamo = len(llamadas("offer-adjustment")) > antes
    anotar("INFO", "%s: %s y %s meses; servicio %s; toast «%s»; «Cargando» visto: %s"
           % (nombre, valor, plazo, "llamado" if llamo else "no llamado", toast, cargando))
    captura(drv, "ajuste_" + re.sub(r"\W+", "_", nombre))
    return llamo, toast


def alerta_intentos(page):
    d = abrir_ajuste(page)
    txt = texto_dialogo(page)
    return d, txt


def escenario_ajuste(drv, o):
    page = drv.page
    aprobado, plazo = int(o["montoAprobado"]), int(o["opcionesPago"][0]["cantidadCuotas"])
    with paso(drv, "modal de ajuste inicial"):
        d = abrir_ajuste(page)
        txt = texto_dialogo(page)
        captura(drv, "ajuste_inicial")
        campos = d.locator("input")
        check(digitos(campos.nth(0).input_value()) == str(aprobado),
              "Ajuste: el valor arranca en el monto aprobado sin FGA (%s)" % campos.nth(0).input_value(),
              "esperado %s" % aprobado)
        check(campos.nth(1).input_value() == str(plazo), "Ajuste: el plazo arranca en el aprobado (%s)"
              % campos.nth(1).input_value())
        m = re.search(r"Mínimo \$?([\d'.’]+) - Máximo aprobado \$?([\d'.’]+)", txt)
        anotar("INFO", "Ajuste: ayuda del valor «%s»" % (m.group(0) if m else "no encontrada"))
        if m:
            check(digitos(m.group(2)) == str(aprobado), "Ajuste: el máximo del valor es el monto sin FGA "
                  "(%s), no el del encabezado (%s)" % (m.group(2), o["valorAprobadoConFGA"]))
        mp = re.search(r"Mínimo (\d+) meses - Máximo (\d+) meses", txt)
        anotar("INFO", "Ajuste: ayuda del plazo «%s»" % (mp.group(0) if mp else "no encontrada"))
        if mp:
            check(mp.group(1) == str(plazo), "Ajuste: el plazo mínimo es el aprobado (%s)" % mp.group(1))
        texto_figma("Ajuste: alerta inicial", re.search(r"Tienes \d+ intentos[^.]*\.[^.]*\.", txt).group(0)
                    if re.search(r"Tienes \d+ intentos", txt) else txt[:200],
                    FIGMA["ajuste_azul"].format(n=o.get("ajustarCupo", {}).get("intentosPermitidos", 3)))
        check(not d.get_by_role("button", name=re.compile("Actualizar solicitud")).is_enabled(),
              "Ajuste: «Actualizar solicitud» deshabilitado sin cambios")
        # fuera de rango
        escribir(campos.nth(0), aprobado + 2000000)
        escribir(campos.nth(1), plazo - 6)
        page.wait_for_timeout(500)
        txt = texto_dialogo(page)
        check(txt.count(FIGMA["fuera_rango"]) == 2, "Ajuste: valor mayor al aprobado y plazo menor al "
              "aprobado muestran «%s» en los dos campos" % FIGMA["fuera_rango"], txt[:200])
        check(not d.get_by_role("button", name=re.compile("Actualizar solicitud")).is_enabled(),
              "Ajuste: fuera de rango no deja actualizar")
        captura(drv, "ajuste_fuera_rango")
        escribir(campos.nth(0), 500000)
        page.wait_for_timeout(400)
        check(FIGMA["fuera_rango"] in texto_dialogo(page), "Ajuste: valor menor al mínimo muestra el error")
        restablecer = d.get_by_role("button", name="Restablecer")
        anotar("INFO", "Ajuste: botones «Restablecer» visibles: %d" % restablecer.count())
        if restablecer.count():
            restablecer.first.click()
            page.wait_for_timeout(300)
            check(digitos(campos.nth(0).input_value()) == str(aprobado),
                  "Ajuste: «Restablecer» devuelve el valor al aprobado (%s)" % campos.nth(0).input_value())
        if d.get_by_role("button", name="Restablecer").count():
            d.get_by_role("button", name="Restablecer").first.click()
            page.wait_for_timeout(300)
        check(campos.nth(1).input_value() == str(plazo), "Ajuste: «Restablecer» devuelve el plazo (%s)"
              % campos.nth(1).input_value())
        check(not d.get_by_role("button", name=re.compile("Actualizar solicitud")).is_enabled(),
              "Ajuste: tras restablecer, «Actualizar solicitud» vuelve a deshabilitarse")
    with paso(drv, "cerrar el modal sin ajustar"):
        antes = len(llamadas("offer-adjustment"))
        cerrar_dialogo(page)
        check(not hay_dialogo(page), "Ajuste: la X cierra el modal")
        abrir_ajuste(page)
        dialogo(page).get_by_role("button", name="Salir sin ajustar").click()
        page.wait_for_timeout(600)
        check(not hay_dialogo(page), "Ajuste: «Salir sin ajustar» cierra el modal")
        abrir_ajuste(page)
        page.mouse.click(30, 300)
        page.wait_for_timeout(700)
        check(not hay_dialogo(page), "Ajuste: clic afuera cierra el modal")
        cerrar_dialogo(page)
        check(len(llamadas("offer-adjustment")) == antes, "Ajuste: cerrar sin ajustar no llama al servicio")
    opciones = [(aprobado - 2000000, plazo + 12), (aprobado - 3000000, plazo + 24)]
    with paso(drv, "primer ajuste"):
        llamo, toast = ajustar(drv, *opciones[0], "ajuste 1")
        check(llamo, "Ajuste 1: llama a offer-adjustment")
        req = llamadas("offer-adjustment")
        if req:
            anotar("INFO", "Ajuste 1: request %s" % (req[-1]["post"] or "")[:200])
            check(req[-1]["status"] == 200, "Ajuste 1: offer-adjustment responde 200", str(req[-1]["status"]))
        texto_figma("Ajuste 1: toast", toast, FIGMA["toast_ok"])
        try:
            resultado = json.loads(req[-1]["body"])
            resultado = (resultado.get("ajusteOferta") or resultado.get("ajustarCupo") or resultado)
            r = resultado["resultadosAjustes"][-1]
            v = leer_oferta(page)
            check(digitos(v.get("valor")) == digitos(int(r["valorConFga"])),
                  "Ajuste 1: el encabezado muestra valorConFga del ajuste (%s)" % v.get("valor"))
            check(digitos(v.get("plazo")) == str(r["plazo"]), "Ajuste 1: el plazo es el del ajuste (%s)"
                  % v.get("plazo"))
            filas = {clave_fila(e, x): x for e, x in v["filas"]}
            check(digitos(filas.get("cuota")) == digitos(int(r["cuota"])), "Ajuste 1: cuota del ajuste (%s)"
                  % filas.get("cuota"))
            check(digitos(filas.get("desembolsar")) == digitos(int(r["valorADesembolsar"])),
                  "Ajuste 1: valor a desembolsar = valorADesembolsar (%s)" % filas.get("desembolsar"))
            check(digitos(filas.get("fga")) == digitos(int(r["comisionFga"])),
                  "Ajuste 1: comisión FGA del ajuste (%s)" % filas.get("fga"))
        except Exception as e:
            anotar("FAIL", "Ajuste 1: no se pudo comparar con la respuesta del servicio (%s)" % e)
    with paso(drv, "alertas de intentos"):
        _, txt = alerta_intentos(page)
        texto_figma("Ajuste: alerta con 2 intentos", (re.search(r"Tienes \d+ intentos[^.]*\.[^.]*\.", txt)
                    or re.search(r".{0,140}", txt)).group(0), FIGMA["ajuste_azul"].format(n=2))
        campos = dialogo(page).locator("input")
        anotar("INFO", "Ajuste: al reabrir el modal los campos traen %s y %s"
               % (campos.nth(0).input_value(), campos.nth(1).input_value()))
        cerrar_dialogo(page)
        llamo, toast = ajustar(drv, *opciones[1], "ajuste 2")
        check(llamo, "Ajuste 2: llama a offer-adjustment")
        _, txt = alerta_intentos(page)
        m = re.search(r"Te queda un intento[^.]*\.[^.]*\.", txt)
        texto_figma("Ajuste: alerta con 1 intento", m.group(0) if m else txt[:200], FIGMA["ajuste_amarilla"])
        captura(drv, "ajuste_ultimo_intento")
        cerrar_dialogo(page)
    with paso(drv, "repetir una opción calculada"):
        llamo, toast = ajustar(drv, *opciones[0], "repetir ajuste 1")
        check(not llamo, "Repetir una opción ya calculada no llama al servicio")
        _, txt = alerta_intentos(page)
        check("Te queda un intento" in txt, "Repetir una opción no gasta intento (sigue «Te queda un intento»)",
              txt[:200])
        cerrar_dialogo(page)
    with paso(drv, "intentos agotados"):
        tercero = (aprobado - 4000000, plazo + 36)
        llamo, _ = ajustar(drv, *tercero, "ajuste 3")
        check(llamo, "Ajuste 3: llama a offer-adjustment")
        d, txt = alerta_intentos(page)
        captura(drv, "ajuste_agotado")
        m = re.search(r"Ya no tienes intentos[^.]*\.[^.]*\.", txt) or re.search(r"No es posible[^.]*\.[^.]*\.", txt)
        texto_figma("Ajuste: alerta sin intentos", m.group(0) if m else txt[:200], FIGMA["ajuste_roja"])
        check(FIGMA["selector"] in txt, "Ajuste agotado: aparece «%s»" % FIGMA["selector"], txt[:200])
        combo = d.locator("[role=combobox]")
        if combo.count():
            combo.first.click()
            page.wait_for_timeout(500)
            opciones_vistas = [norm(x) for x in page.get_by_role("option").all_inner_texts()]
            anotar("INFO", "Ajuste agotado: opciones %s" % opciones_vistas)
            esperadas = sorted([(aprobado, plazo)] + [opciones[0], opciones[1], tercero])
            esperadas_txt = [digitos(a) + "|" + str(p) for a, p in esperadas]
            vistas_txt = []
            for x in opciones_vistas:
                partes = x.split(",")
                vistas_txt.append(digitos(partes[0]) + "|" + digitos(partes[-1]) if len(partes) > 1 else x)
            check(vistas_txt == esperadas_txt, "Ajuste agotado: valor aprobado y opciones calculadas, "
                  "ordenadas por valor y plazo", "vistas %s, esperadas %s" % (vistas_txt, esperadas_txt))
            aprobada = page.get_by_role("option").filter(has_text=re.compile(r"%s" % plazo))
            antes = len(llamadas("offer-adjustment"))
            objetivo = [o_ for o_ in page.get_by_role("option").all() if digitos(o_.inner_text()).startswith(
                digitos(aprobado))]
            if objetivo:
                objetivo[0].click()
                page.wait_for_timeout(400)
                d.get_by_role("button", name=re.compile("Actualizar solicitud")).click()
                page.wait_for_timeout(1500)
                v = leer_oferta(page)
                check(digitos(v.get("valor")) == digitos(int(o["valorAprobadoConFGA"])),
                      "Ajuste agotado: elegir el valor aprobado vuelve a la oferta inicial (%s)" % v.get("valor"))
                check(len(llamadas("offer-adjustment")) == antes, "Ajuste agotado: elegir una opción no llama "
                      "al servicio")
            del aprobada
        else:
            anotar("FAIL", "Ajuste agotado: no aparece el selector de opciones")
        cerrar_dialogo(page)
    with paso(drv, "recarga después de ajustar"):
        page.reload(wait_until="domcontentloaded", timeout=60000)
        esperar_oferta(drv)
        o2 = oferta_get()
        intentos = (o2 or {}).get("ajustarCupo") or {}
        check(intentos.get("intentosEjecutados") == 3, "Recarga: el GET trae los 3 intentos gastados",
              json.dumps(intentos)[:200])
        v = leer_oferta(page)
        anotar("INFO", "Recarga: la oferta muestra %s y %s" % (v.get("valor"), v.get("plazo")))
        _, txt = alerta_intentos(page)
        check(FIGMA["selector"] in txt, "Recarga: el modal abre directo en el selector (sin intentos)", txt[:160])
        cerrar_dialogo(page)


# ---------------------------------------------------------------- desembolso
def campo_de(page, etiqueta, selector):
    contenedor = page.locator("div").filter(has=page.get_by_text(etiqueta, exact=True)).filter(
        has=page.locator(selector)).last
    return contenedor.locator(selector).first


def elegir(page, etiqueta, opcion=None):
    combo = campo_de(page, etiqueta, "[role=combobox]")
    combo.click()
    page.wait_for_timeout(500)
    opciones = [norm(x) for x in page.get_by_role("option").all_inner_texts()]
    elegida = opcion or next((x for x in opciones if x and not x.startswith("Selecciona")), None)
    if elegida:
        page.get_by_role("option", name=elegida, exact=True).first.click()
        page.wait_for_timeout(400)
    else:
        page.keyboard.press("Escape")
    return opciones, elegida


def continuar_habilitado(page):
    b = page.get_by_role("button", name="Continuar", exact=True)
    return b.count() > 0 and b.first.is_enabled()


def escenario_desembolso(drv, o, libranza=True):
    page = drv.page
    with paso(drv, "pantalla de desembolso"):
        page.get_by_role("button", name="Aceptar crédito").first.click()
        esperar_texto(page, FIGMA["desembolso_titulo"], 20)
        page.wait_for_timeout(1500)
        captura(drv, "desembolso_inicial" + ("" if libranza else "_nolibranza"))
        txt = norm(body(page))
        check(FIGMA["desembolso_titulo"] in txt, "Aceptar crédito lleva a «%s»" % FIGMA["desembolso_titulo"])
        for etiqueta in ("Entidad financiera", "Tipo de cuenta", "Número de cuenta", "Valor a desembolsar"):
            check(etiqueta in txt, "Desembolso: campo «%s»" % etiqueta)
        valor = campo_de(page, "Valor a desembolsar", "input")
        check(digitos(valor.input_value()) == digitos(int(o.get("valorADesembolsar", o["montoAprobado"]))),
              "Desembolso: valor a desembolsar = el de la oferta (%s)" % valor.input_value())
        check(not valor.is_editable(), "Desembolso: el valor a desembolsar no se puede editar")
        texto_figma("Desembolso: casilla de titularidad", FIGMA["titularidad"] if FIGMA["titularidad"] in txt
                    else (re.search(r"Declaro que soy titular[^.]*\.", txt) or re.search("", txt)).group(0),
                    FIGMA["titularidad"])
        casilla = page.locator("#aceptacion_desembolso-input")
        check(casilla.count() and not casilla.is_checked(), "Desembolso: la casilla de titularidad empieza "
              "sin marcar")
        check((FIGMA["debito_pregunta"] in txt) == (not libranza), "Desembolso: la pregunta de débito "
              "automático %s" % ("no aparece (libranza)" if libranza else "aparece (no libranza)"))
        check(not continuar_habilitado(page), "Desembolso: «Continuar» deshabilitado al inicio")
    with paso(drv, "listas del desembolso"):
        entidades, _ = elegir(page, "Entidad financiera")
        entidades = [x for x in entidades if x and not x.startswith("Selecciona")]
        get = llamadas("debt-consolidation-entities")
        check(bool(get) and get[-1]["url"].endswith("/disbursement"), "Desembolso: entidades de "
              "debt-consolidation-entities/disbursement", get[-1]["url"] if get else "sin llamada")
        anotar("INFO", "Desembolso: %d entidades; primeras %s" % (len(entidades), entidades[:4]))
        if entidades == sorted(entidades, key=lambda x: norm(x).lower()):
            anotar("PASS", "Desembolso: la lista de entidades está en orden alfabético")
        else:
            # el back (227182) las ordena; el mock no, y el front respeta el orden que recibe
            anotar("WARN", "Desembolso: la lista no está en orden alfabético: el front usa el orden del "
                   "servicio y el mock no las ordena (el back de 227182 sí)")
        tipos, _ = elegir(page, "Tipo de cuenta", "Ahorros")
        check([x for x in tipos if x and not x.startswith("Selecciona")] == ["Ahorros", "Corriente"],
              "Desembolso: tipos de cuenta Ahorros y Corriente", str(tipos))
    with paso(drv, "número de cuenta"):
        cuenta = campo_de(page, "Número de cuenta", "input")
        for valor in ("12ab", "1234567", "123456789012345678"):
            escribir(cuenta, valor)
            cuenta.blur()
            page.wait_for_timeout(500)
            msgs = re.findall(r"(Ingresa solo números|El número de cuenta debe tener (?:mínimo|máximo) \d+ dígitos"
                              r"|Este campo es obligatorio)", body(page))
            anotar("INFO", "Número de cuenta «%s»: queda «%s»; mensajes %s"
                   % (valor, cuenta.input_value(), sorted(set(msgs))))
        escribir(cuenta, "12345678")
        cuenta.blur()
        page.wait_for_timeout(400)
        check(not continuar_habilitado(page), "Desembolso: sin la casilla «Continuar» sigue deshabilitado")
        page.locator("#aceptacion_desembolso-input").check(force=True)
        page.wait_for_timeout(400)
        if libranza:
            check(continuar_habilitado(page), "Desembolso (libranza): con entidad, tipo, cuenta de 8 dígitos "
                  "y casilla, «Continuar» se habilita")
        captura(drv, "desembolso_completo")


def escenario_debito(drv):
    page = drv.page
    with paso(drv, "débito automático"):
        check(not continuar_habilitado(page), "No libranza: sin responder la pregunta de débito «Continuar» "
              "sigue deshabilitado")
        opciones_si_no = page.get_by_text(re.compile(r"^(Sí|No)$"))
        anotar("INFO", "No libranza: opciones de la pregunta %s" % opciones_si_no.all_inner_texts())
        page.get_by_text("No", exact=True).last.click()
        page.wait_for_timeout(500)
        check(continuar_habilitado(page), "No libranza: con «No» al débito, «Continuar» se habilita")
        page.get_by_text("Sí", exact=True).last.click()
        page.wait_for_timeout(600)
        txt = norm(body(page))
        check(FIGMA["debito_cuenta"] in txt, "Débito «Sí»: aparece «%s»" % FIGMA["debito_cuenta"])
        check(not continuar_habilitado(page), "Débito «Sí»: sin elegir la cuenta «Continuar» se deshabilita")
        cuentas, _ = elegir(page, FIGMA["debito_cuenta"], "Misma cuenta del desembolso")
        anotar("INFO", "Débito: opciones de cuenta %s" % cuentas)
        txt = norm(body(page))
        captura(drv, "debito_misma_cuenta")
        texto_figma("Débito misma cuenta: casilla", (re.search(r"Declaro que soy titular de la cuenta registrada y "
                    r"autorizo libre, expresa e irrevocablemente a Colsubsidio para debitar[^.]*\.", txt)
                    or re.search("", txt)).group(0), FIGMA["debito_casilla"])
        texto_figma("Débito misma cuenta: alerta", (re.search(r"Esta autorización no libera[^.]*\.", txt)
                    or re.search("", txt)).group(0), FIGMA["debito_alerta"])
        check(not continuar_habilitado(page), "Débito misma cuenta: sin la segunda casilla «Continuar» sigue "
              "deshabilitado")
        casillas = page.locator("input[type=checkbox]:visible")
        for k in range(casillas.count()):
            if not casillas.nth(k).is_checked():
                casillas.nth(k).check(force=True)
        page.wait_for_timeout(400)
        check(continuar_habilitado(page), "Débito misma cuenta: con las dos casillas «Continuar» se habilita")
        elegir(page, FIGMA["debito_cuenta"], "Otra cuenta bancaria")
        page.wait_for_timeout(600)
        txt = norm(body(page))
        captura(drv, "debito_otra_cuenta")
        texto_figma("Débito otra cuenta: subtítulo", FIGMA["debito_otra"] if FIGMA["debito_otra"] in txt
                    else (re.search(r"Ingresa los datos de tu cuenta[^:]*:", txt) or re.search("", txt)).group(0),
                    FIGMA["debito_otra"])
        check(not continuar_habilitado(page), "Débito otra cuenta: sin los datos de la otra cuenta «Continuar» "
              "se deshabilita")


def escenario_volver(drv):
    page = drv.page
    with paso(drv, "volver a la oferta"):
        page.get_by_role("button", name="Volver", exact=True).first.click()
        page.wait_for_timeout(1500)
        check(page.get_by_role("button", name="Aceptar crédito").count() > 0, "«Volver» regresa a la oferta")
        page.get_by_role("button", name="Aceptar crédito").first.click()
        esperar_texto(page, FIGMA["desembolso_titulo"], 10)
        page.wait_for_timeout(800)
        cuenta = campo_de(page, "Número de cuenta", "input")
        anotar("INFO", "Al volver a aceptar, el número de cuenta queda «%s» y la casilla %s"
               % (cuenta.input_value(), "marcada" if page.locator("#aceptacion_desembolso-input").is_checked()
                  else "sin marcar"))


def escenario_abandono(drv, confirmar=False):
    page = drv.page
    with paso(drv, "abandonar solicitud"):
        page.get_by_role("button", name="Abandonar solicitud").first.click()
        dialogo(page).wait_for(state="visible", timeout=10000)
        page.wait_for_timeout(500)
        txt = texto_dialogo(page)
        captura(drv, "abandono_modal")
        anotar("INFO", "Abandono: modal «%s»" % txt[:300])
        check("¿En verdad quieres abandonar tu solicitud?" in txt, "Abandono: pide confirmación")
        check("causal" not in txt.lower() and not dialogo(page).locator("[role=combobox], input[type=radio]").count(),
              "Abandono: el modal no pide una causal (la HU CA4 la pide)", "trae un selector de causal")
        if not confirmar:
            dialogo(page).get_by_role("button", name=re.compile("Continuar [Ss]olicitud")).click()
            page.wait_for_timeout(600)
            check(not hay_dialogo(page), "Abandono: «Continuar Solicitud» cierra el modal y deja la oferta")
            return
        antes = len(llamadas("cancel-request"))
        try:
            with drv.context.expect_page(timeout=15000) as nueva:
                dialogo(page).get_by_role("button", name="Abandonar solicitud").click()
            pestaña = nueva.value
            pestaña.wait_for_load_state("domcontentloaded", timeout=30000)
            check("qualtrics" in pestaña.url, "Abandono: abre la encuesta de motivo en una pestaña nueva",
                  pestaña.url)
            anotar("INFO", "Abandono: encuesta %s" % pestaña.url)
            pestaña.close()
        except Exception as e:
            anotar("FAIL", "Abandono: no se abrió la pestaña de la encuesta (%s)" % str(e).split("\n")[0])
        page.wait_for_timeout(3000)
        check(len(llamadas("cancel-request")) > antes, "Abandono: llama a cancel-request",
              "sin llamada en la red")
        anotar("INFO", "Abandono: después queda en %s" % page.url)
        captura(drv, "abandono_despues")


# ---------------------------------------------------------------- escenarios
def esc_base(drv, usuario):
    if not preparar(drv, usuario, "base"):
        return
    page = drv.page
    toast = esperar_oferta(drv)
    if not check(toast is not None, "Retoma en «Oferta lista» muestra la oferta", page.url):
        return
    captura(drv, "oferta_base")
    texto_figma("Toast al cargar la oferta", toast or "(no se vio)", FIGMA["toast_aprobado"])
    o = oferta_get()
    if not check(o is not None, "GET de oferta product/1 respondido por el mock"):
        return
    check("/product/1/" in llamadas("/request/offer/", "GET")[-1]["url"], "La oferta se pide con product/1")
    saludo = re.search(r"¡Felicidades ([^,]*), este es el valor aprobado para tu solicitud!", body(page))
    check(bool(saludo), "Saludo con el nombre del afiliado", "no se encontró el saludo de Figma")
    if saludo:
        check("[User name]" not in saludo.group(0), "El saludo reemplaza [User name]: «%s»" % saludo.group(1))
    validar_oferta(drv, o)
    check(not re.search(r"cuota de manejo|ciclo de facturaci|fecha de pago", body(page), re.I),
          "La oferta de consumo no muestra cuota de manejo, ciclo ni fecha de pago de Cupo")
    validar_modales(drv)
    escenario_ajuste(drv, o)
    escenario_desembolso(drv, oferta_get() or o, libranza=True)
    escenario_volver(drv)
    escenario_abandono(drv, confirmar=False)


def esc_extraprima(drv, usuario):
    if not preparar(drv, usuario, "extraprima", preset="libre-inversion"):
        return
    if not check(esperar_oferta(drv) is not None, "Oferta con extraprima cargada"):
        return
    captura(drv, "oferta_extraprima")
    o = oferta_get()
    validar_oferta(drv, o, "Oferta con extraprima", esperar_extraprima=True)
    check(drv.page.get_by_role("button", name="Ajustar valor y plazo").count() == 0,
          "Con extraprima no aparece «Ajustar valor y plazo»")
    with paso(drv, "modal de extraprima"):
        v = leer_oferta(drv.page)
        fila = next((e for e, x in v["filas"] if clave_fila(e) == "extraprima"), None)
        if fila:
            drv.page.get_by_role("button", name=fila, exact=True).first.click()
            dialogo(drv.page).wait_for(state="visible", timeout=10000)
            drv.page.wait_for_timeout(400)
            lineas = [norm(x) for x in dialogo(drv.page).inner_text().split("\n") if norm(x)]
            texto_figma("Modal extraprima: título", lineas[0], FIGMA["modales"]["extraprima"][0])
            texto_figma("Modal extraprima: texto", " ".join(lineas[1:-1]), FIGMA["modales"]["extraprima"][1])
            cerrar_dialogo(drv.page)


def esc_nolibranza(drv, usuario):
    if not preparar(drv, usuario, "nolibranza", modalidad="NO_LIBRANZA"):
        return
    if not check(esperar_oferta(drv) is not None, "Oferta No libranza cargada"):
        return
    captura(drv, "oferta_nolibranza")
    o = oferta_get()
    validar_oferta(drv, o, "Oferta No libranza")
    with paso(drv, "modal no libranza"):
        v = leer_oferta(drv.page)
        fila = next((e for e, x in v["filas"] if clave_fila(e, x) == "no_libranza"), None)
        check(fila is not None, "No libranza: la fila de modalidad dice «No libranza»", str(v["filas"][-1:]))
        if fila:
            drv.page.get_by_role("button", name=fila, exact=True).first.click()
            dialogo(drv.page).wait_for(state="visible", timeout=10000)
            drv.page.wait_for_timeout(400)
            lineas = [norm(x) for x in dialogo(drv.page).inner_text().split("\n") if norm(x)]
            texto_figma("Modal no libranza: título", lineas[0], FIGMA["modales"]["no_libranza"][0])
            texto_figma("Modal no libranza: texto", " ".join(lineas[1:-1]), FIGMA["modales"]["no_libranza"][1])
            cerrar_dialogo(drv.page)
    escenario_desembolso(drv, o, libranza=False)
    escenario_debito(drv)
    escenario_abandono(drv, confirmar=True)


def esc_errores(drv, usuario):
    for variante, nombre in (("getOffer=http404", "GET de oferta 404"), ("getOffer=http500", "GET de oferta 500")):
        if not preparar(drv, usuario, "errores", variantes=[variante]):
            continue
        page = drv.page
        with paso(drv, nombre):
            fin = time.time() + 60
            while time.time() < fin and not llamadas("/request/offer/", "GET"):
                page.wait_for_timeout(500)
            page.wait_for_timeout(4000)
            txt = norm(body(page))
            captura(drv, "error_" + variante.split("=")[1])
            anotar("INFO", "%s: pantalla «%s»" % (nombre, txt[:300]))
            check(not page.get_by_role("button", name="Aceptar crédito").count(),
                  "%s: no se muestra una oferta que se pueda aceptar" % nombre)
            reintento = page.get_by_role("button", name=re.compile(r"Volver|Reintentar|Intentar", re.I))
            n = len(llamadas("/request/offer/", "GET"))
            if check(reintento.count() > 0, "%s: hay un botón para reintentar" % nombre):
                reintento.first.click()
                page.wait_for_timeout(4000)
                check(len(llamadas("/request/offer/", "GET")) > n, "%s: el reintento vuelve a pedir la oferta"
                      % nombre)
    if preparar(drv, usuario, "errores", variantes=["offerAdjustment=http500"]):
        if esperar_oferta(drv) is not None:
            with paso(drv, "error del recálculo"):
                o = oferta_get()
                antes = leer_oferta(drv.page)
                llamo, toast = ajustar(drv, int(o["montoAprobado"]) - 1000000, int(o["opcionesPago"][0]
                                       ["cantidadCuotas"]) + 12, "ajuste con error")
                texto_figma("Error del recálculo: toast", toast or "(sin toast)", FIGMA["toast_error"])
                despues = leer_oferta(drv.page)
                check((antes.get("valor"), antes.get("plazo")) == (despues.get("valor"), despues.get("plazo")),
                      "Error del recálculo: se conserva la última oferta válida",
                      "antes %s/%s, después %s/%s" % (antes.get("valor"), antes.get("plazo"),
                                                      despues.get("valor"), despues.get("plazo")))
                _, txt = alerta_intentos(drv.page)
                anotar("INFO", "Error del recálculo: alerta de intentos después «%s»"
                       % (re.search(r"(Tienes|Te queda|Ya no)[^.]*\.", txt) or re.search(".{0,80}", txt)).group(0))
                cerrar_dialogo(drv.page)


def esc_motor(drv, usuario):
    """Retoma con el motor corriendo (LOADING_OFFER). El 17/11 el front se queda en
    «Estamos revisando» aunque el mock entrega OFFER_RESULT: useOfferConfigResult solo
    escucha el WebSocket en initOfferRequest (paso REQUEST_DATA); Cupo hace lo mismo.
    Los resultados FAIL, MANUAL y CASE_FOR_REVIEW se prueban por el flujo completo:
      python -m colsubsidio_flow mock-e2e-consumo --documento CC:91156652 --headless
             --hasta personalizacion-oferta --mock-variante decisionEngineStart.ws=FAIL
    """
    for estado in ("OK",):
        variantes = ["decisionEngineStart.ws=%s" % estado, "decisionEngineStart.delay=3000"]
        if not preparar(drv, usuario, "motor", retoma="LOADING_OFFER", variantes=variantes):
            continue
        page = drv.page
        with paso(drv, "motor %s" % estado):
            vio_carga = False
            fin = time.time() + 60
            final = ""
            while time.time() < fin:
                txt = norm(body(page))
                vio_carga = vio_carga or "Estamos revisando tu solicitud" in txt
                if page.get_by_role("button", name="Aceptar crédito").count():
                    final = "oferta"
                    break
                if estado != "OK" and re.search(r"Lo sentimos|asesor|estudio|revisi|revisando tu solicitud y",
                                                txt) and not re.search("Estamos revisando tu solicitud. Solo", txt):
                    page.wait_for_timeout(3000)
                    final = "mensaje"
                    break
                page.wait_for_timeout(300)
            txt = norm(body(page))
            captura(drv, "motor_" + estado)
            anotar("INFO", "Motor %s: pantalla de carga vista: %s; termina en %s; texto «%s»"
                   % (estado, vio_carga, final or page.url, txt[:400]))
            if estado == "OK":
                texto_figma("Motor OK: pantalla de carga", FIGMA["carga"] if FIGMA["carga"] in txt or vio_carga
                            else "(no se vio)", FIGMA["carga"])
                ws = page.evaluate("() => localStorage.getItem('__mock_ws_q') || ''")
                check(final == "oferta", "Retoma en LOADING_OFFER con el motor en OK: termina en la oferta",
                      "se queda en «Estamos revisando» aunque el mock envió OFFER_RESULT %s por el WebSocket; "
                      "el front no escucha el WebSocket al retomar (useOfferConfigResult)"
                      % ("OK" if '\\"stepStatus\\":\\"OK\\"' in ws or '"stepStatus":"OK"' in ws else "(no capturado)"))
                continue
            check(final != "oferta", "Motor %s: no muestra una oferta" % estado)
            esperado = {"FAIL": FIGMA["negada"], "CASE_FOR_REVIEW": FIGMA["gestion"]}.get(estado)
            if esperado:
                texto_figma("Motor %s: título" % estado, esperado[0] if esperado[0] in txt else txt[:120],
                            esperado[0])
                texto_figma("Motor %s: descripción" % estado, esperado[1] if esperado[1] in txt else txt[:300],
                            esperado[1])
            links = page.evaluate("""() => [...document.querySelectorAll('a, button')].filter(e => e.offsetParent)
                .map(e => [(e.innerText || '').trim(), e.getAttribute('href') || '', e.getAttribute('target') || ''])
                .filter(x => x[0] && !/Panel del mock|Abandonar/.test(x[0]))""")
            anotar("INFO", "Motor %s: botones y links %s" % (estado, links))
            if esperado:
                check(any(esperado[2] == norm(t) for t, _h, _t in links), "Motor %s: botón o link «%s» (Figma)"
                      % (estado, esperado[2]), "front: %s" % [t for t, _h, _t in links])


FUNCIONES = {"base": esc_base, "extraprima": esc_extraprima, "nolibranza": esc_nolibranza,
             "errores": esc_errores, "motor": esc_motor}


def run(driver, usuario, opciones):
    del HALLAZGOS[:]
    escuchar_red(driver.page)
    mock.enganchar_ws(driver.page)
    elegidos = [e.strip() for e in (opciones.get("escenarios") or ",".join(ESCENARIOS)).split(",") if e.strip()]
    for nombre in elegidos:
        if nombre not in FUNCIONES:
            log.fail("Escenario desconocido %r (%s)" % (nombre, ", ".join(ESCENARIOS)))
            continue
        try:
            FUNCIONES[nombre](driver, usuario)
        except Exception as e:
            anotar("FAIL", "Escenario %s: excepcion %s" % (nombre, str(e).strip().split("\n")[0][:300]))
            captura(driver, "excepcion_" + nombre)


def al_terminar(_opciones):
    print("\n=== Resumen por escenario")
    for esc in dict.fromkeys(s for s, _t, _m in HALLAZGOS):
        cuenta = {t: sum(1 for s, tt, _m in HALLAZGOS if s == esc and tt == t) for t in ("PASS", "FAIL", "WARN")}
        print("  %-11s PASS %3d  FAIL %3d  WARN %3d" % (esc, cuenta["PASS"], cuenta["FAIL"], cuenta["WARN"]))
