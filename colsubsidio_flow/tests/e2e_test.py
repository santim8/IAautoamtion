"""E2E con validador: recorre la solicitud como un afiliado, valida cada
pantalla y sus servicios, y deja el reporte del observador con el veredicto
arriba. Es el que corre Claude cuando le piden validar un despliegue o una
cedula de punta a punta.

  python -m colsubsidio_flow e2e --documento CC:52335676 [--slug mujeres | --entrada cupo]
                                 [--hasta politicas] [--rapido] [--headless]

El front decide a donde va y el validador reacciona a la ruta en que cae:
  onboarding -> sesion -> validaciones -> politicas -> informacion-personal
  -> personalizacion-oferta -> datos-adicionales -> biometria -> fin
Asi una retoma (caso en curso) sigue desde la pantalla a la que lleve.

--hasta PANTALLA: se detiene al llegar a ella, sin tocar nada ahi. Default
politicas: el ambiente no pasa de ahi (28/10) y su "Continuar" crea el caso en
Bizagi. Mas alla de politicas pulsa Continuar (CREA EL CASO) y sigue; en
biometria la completa por API (biometria_api) salvo --sin-biometria.

--dejar-abierto: al detenerse deja la ventana en esa pantalla con el
observador grabando; lo que el QA haga a mano entra al reporte, que se
escribe al cerrar la ventana (o con Enter en la consola).

Que valida, por seccion del reporte:
  validaciones  lo de validaciones-225425: request, contrato, orden y corte
                SAP -> ASCARD -> SIIF, pantalla y el esperado de la cedula
  politicas     lo de politicas-225427: contenido igual a Drupal, enlaces,
                diseno, accesibilidad y reglas de las casillas. Con --rapido
                solo que cargue y que Continuar se habilite con todo marcado
  las demas     que se pueda llenar y avanzar, que llame su servicio con el
                status esperado y que Bizagi confirme su paso por el socket
  servicios     al cerrar: ningun servicio con 5xx, CORS o sin respuesta y
                ningun stepStatus FAIL en el socket
  contenido     al cerrar, si el producto tiene sus textos de Figma guardados
                (data/contenido/<producto>.json, hoy Mujeres): cada pantalla
                vista contra la de Figma que mas se le parece. Las diferencias
                son WARN y el detalle queda en contenido.md (ver contenido.py)
Antes de iniciar sesion recorre el Onboarding con Siguiente para anotar sus
pasos (no pulsa Comenzar solicitud).
Los FAIL que ya son defectos reportados (CONOCIDOS) quedan como CONOCIDO y no
tumban el veredicto: PASA, PASA CON CONOCIDOS o FALLA.

Evidencia: evidences/e2e_<producto>_<numero>_<fecha>/ con el reporte.html del
observador (el validador va arriba), validador.json, final.png (donde se
detuvo) y lo de siempre (servicios.json, requests.jsonl, pantallazos).

Las pantallas despues de politicas se armaron con la corrida de Cupo del 15/10
en qa (evidences/login-credito_2026-10-15_120527) y los locators de Java: no se
han podido correr con este script porque el ambiente no pasa de politicas.

No esta en Java: es nuevo.
"""
import json
import os
import re
import sys
import threading
import time
from collections import Counter
from urllib.parse import urlsplit

from .. import _rutas  # noqa: F401
from .. import contenido
from .. import escenarios_cupo as esc
from ..core import datalayer
from ..core import reporte as log
from ..pages import OnboardingPage, PoliciesPage
from . import hasta_politicas_test as hp
from . import politicas_225427_test as p27
from . import validaciones_225425_test as v25

import validaciones_api as va  # noqa: E402  (raiz del repo, via _rutas)
from observador.config import SELECTOR_MENSAJE  # noqa: E402
from observador_analitica import es_ruido, momento  # noqa: E402

NOMBRE = "E2E"
TEST_ID = "e2e"
AUTORES = "Santiago Correa"
CATEGORIAS = ("E2E",)
DATA_PROVIDER = "e2e"
URL = hp.URL
MANEJA_HASTA_LOGIN = True
MANEJA_DEJAR_ABIERTO = True

# El ultimo tramo de la ruta de cada pantalla, en el orden del flujo.
PANTALLAS = ("validaciones", "politicas", "informacion-personal", "personalizacion-oferta",
             "datos-adicionales", "biometria", "fin")
# Lo que cada pantalla llama al avanzar: (metodo, fragmento de URL, status
# buenos). politicas no esta: su validate lo revisa politicas-225427.
SERVICIOS = {
    "informacion-personal": [("POST", "/request/request-data", (202,))],
    "personalizacion-oferta": [("POST", "/decision-engine/start", (202,)),
                               ("GET", "/request/offer/", (200,))],
    "datos-adicionales": [("POST", "/request/offer-config", (202,))],
}
# El paso que Bizagi confirma por socket antes de que el front avance.
SOCKET = {
    "politicas": ("VALIDATION",),
    "informacion-personal": ("REQUEST_DATA",),
    "personalizacion-oferta": ("OFFER_RESULT",),
    "datos-adicionales": ("OFFER_CONFIG_RESULT", "BIOMETRY_START"),
    "biometria": ("BIOMETRY_RESULT",),
}
VALIDACIONES = tuple(ruta for _clave, ruta, _nombre in v25.SERVICIOS)
# 4xx que el front tolera: sin campana vigente, y la oferta que se consulta
# hasta que el motor la deja lista.
TOLERADOS_4XX = ("/campaigns/", "/request/offer/")

# FAIL que ya son defectos reportados: (patron sobre el mensaje, referencia
# [, ambientes]). Quedan CONOCIDO y no tumban el veredicto. Quitar la fila
# cuando se corrija. Con ambientes solo cuenta ahi: lo que QA ya tiene y CERT
# aun no (pendiente de despliegue); cuando deja de salir, el reporte lo avisa.
CONOCIDOS = [
    (r"^Casilla \d+ tiene nombre accesible", "225427: casillas sin label ni aria-label (24/10)"),
    (r"^Si/No exponen cual esta elegida", "225427: Si/No sin aria-pressed ni radio (24/10)"),
    (r"el texto de la declaracion marca la casilla", "225427: el texto no marca la casilla (24/10)"),
    (r"Reglamento del producto' sin enlace", "234206: Reglamento del producto sin enlace"),
    (r"grupoProducto(=| )None", "CERT aun sin el codigo de Consumo: el front no manda "
     "grupoProducto (pendiente de despliegue)", ("cert",)),
    (r"^ASCARD-TMS-CUPO se llama porque SAP-AFILIACIONES paso", "ASCARD desactivado en el "
     "front (10/11): con SAP OK ya no se llama. En Cupo de QA volvio el 13/11 ~18:00; "
     "en Consumo sigue sin llamarse. Quitar la fila cuando Consumo lo llame"),
]

# Datos con que se llena un formulario: (patron sobre la etiqueta, dato). Los
# opcionales se dejan vacios sin avisar.
CAMPOS = [
    (r"secundario|opcional", "opcional"),
    (r"correo|e-?mail", "correo"),
    # Compra de Cartera: "Ultimos 4 digitos del numero de tu credito" (antes caia en celular)
    (r"[uú]ltimos 4 d[ií]gitos", "4digitos"),
    (r"celular|tel[eé]fono|m[oó]vil|n[uú]mero", "celular"),
    # Simulador de Consumo (13/11): 24 meses cabe en LI/CC (6-72) y Mujeres (6-36)
    (r"plazo|meses|cuotas", "plazo"),
    (r"ingreso|salario", "ingreso"),
    (r"valor|monto|\$", "valor"),
]
# --salario / --valor / --plazo del CLI (rechazo del motor por capacidad, 3/12)
DATOS = {}
# --principal / --adicional "Actividad/Origen" del CLI, con el texto que ve el
# usuario: que elegir en las listas de ingresos (17/12). Con "adicional" se
# responde Si a los ingresos adicionales.
INGRESOS = {}
# Simulador de informacion-personal de Consumo: con valor y plazo puestos se
# pulsa antes de Continuar (llama quota-simulation y pinta la cuota).
CALCULAR = re.compile(r"^\s*Calcular cr[eé]dito\s*$", re.I)
CALCULANDO = re.compile(r"Calculando", re.I)
ESPERA_CALCULO_S = 30
# Botones con que se avanza, y los que nunca se tocan (salen del flujo o
# cambian la oferta).
AVANZAR = re.compile(r"^\s*(Continuar|Aceptar\b.*|Entendido)\s*$", re.I)
NUNCA = re.compile(r"Abandonar|Volver|Ajustar|Salir|Cancelar", re.I)
ESPERA_PANTALLA_S = 120     # el motor de decision tarda en dejar la oferta
ESPERA_MOTOR_S = 300        # en CERT responde en segundos; en dev puede no responder
REVISANDO = re.compile(r"Cargando|Estamos revisando", re.I)
MAX_CLICS = 8   # Compra de Cartera pide 5 en informacion-personal y el 5.o lleva al motor (3/12)
# Bizagi a veces tarda >1 min en mandar REQUEST_DATA (29/11): E2E_DESHABILITADO_S=150 para esperar mas
DESHABILITADO_S = int(os.environ.get("E2E_DESHABILITADO_S", "15"))
RECARGAS = 2                # ante "¡Lo sentimos!" despues de politicas el QA recarga
ESPERA_MODAL_S = 10         # el modal de aumento/reactivacion sale tras cargar Drupal
# el boton de los modales de campana y de novedad: "Continuar solicitud" hasta
# el 23/11; el 27/11 el de preaprobado dice "Iniciar solicitud"
CONTINUAR_SOLICITUD = re.compile(r"^\s*(Continuar|Iniciar) solicitud\s*$", re.I)
# Mensajes de error tecnico (los unicos ante los que se recarga); un rechazo
# de negocio no se recarga.
TECNICO = re.compile(r"C[oó]d\.?\s*error|inconvenientes t[eé]cnicos", re.I)

JS_ETIQUETA = """e => {
  const partes = [e.getAttribute('aria-label'), e.placeholder, e.name, e.id];
  for (const l of (e.labels || [])) partes.push(l.innerText);
  for (let n = e, i = 0; n && i < 4; n = n.parentElement, i++) {
    const previo = n.previousElementSibling;
    if (previo && previo.innerText) { partes.push(previo.innerText); break; }
  }
  return partes.filter(Boolean).join(' | ');
}"""
# La etiqueta visible de un campo, como la ve el usuario (para el inventario).
JS_ETIQUETA_CAMPO = """e => {
  const limpio = t => (t || '').replace(/[\\u200b\\s]+/g, ' ').trim();
  const ids = e.getAttribute('aria-labelledby');
  const l = ids && document.getElementById(ids.split(' ')[0]);
  if (l && l.innerText) return limpio(l.innerText);
  if (e.labels && e.labels.length) return limpio(e.labels[0].innerText);
  if (e.getAttribute('aria-label')) return limpio(e.getAttribute('aria-label'));
  const fc = e.closest('.MuiFormControl-root');
  const lf = fc && fc.querySelector('label');
  if (lf && lf.innerText) return limpio(lf.innerText);
  for (let n = e, i = 0; n && i < 4; n = n.parentElement, i++) {
    const p = n.previousElementSibling;
    if (p && p.innerText) return limpio(p.innerText).slice(0, 120);
  }
  return e.name || e.id || '';
}"""
# Lo que muestra la pantalla, para comparar ambientes (comparar_ambientes.py).
JS_INVENTARIO = """() => {
  const etiqueta = %s;
  const limpio = t => (t || '').replace(/[\\u200b\\s]+/g, ' ').trim();
  const vis = e => !!(e.offsetWidth || e.offsetHeight || e.getClientRects().length);
  const campos = [], radios = {};
  for (const e of document.querySelectorAll('input, textarea, [role=combobox]')) {
    if (e.matches('[type=hidden], [aria-hidden=true], .MuiSelect-nativeInput') || !vis(e)) continue;
    if (e.type === 'radio') {
      const g = radios[e.name || '?'] = radios[e.name || '?'] || [];
      g.push(limpio((e.labels && e.labels[0] && e.labels[0].innerText) || e.value));
      continue;
    }
    const lista = e.getAttribute('role') === 'combobox';
    // casilla sin label (225427): el texto del contenedor mas cercano que tenga
    let texto_casilla = (e.labels && e.labels[0] && e.labels[0].innerText) || '';
    for (let n = e.parentElement, i = 0; !limpio(texto_casilla) && n && i < 4; n = n.parentElement, i++)
      texto_casilla = n.innerText;
    campos.push({etiqueta: lista || e.type !== 'checkbox' ? etiqueta(e)
                   : limpio(texto_casilla || e.name).slice(0, 160),
                 tipo: lista ? 'lista' : (e.type || e.tagName.toLowerCase()),
                 nombre: e.name || (lista ? '' : e.id) || '',
                 requerido: !!(e.required || e.getAttribute('aria-required') === 'true'),
                 placeholder: e.placeholder || '', inputmode: e.inputMode || '',
                 maxlength: e.maxLength > 0 ? e.maxLength : null});
  }
  for (const [nombre, ops] of Object.entries(radios))
    campos.push({etiqueta: nombre, tipo: 'radio', nombre, opciones: ops});
  const sino = {};
  for (const b of document.querySelectorAll('button[data-name]'))
    if (vis(b)) (sino[b.dataset.name] = sino[b.dataset.name] || []).push(limpio(b.innerText));
  for (const [nombre, ops] of Object.entries(sino))
    campos.push({etiqueta: nombre, tipo: 'si/no', nombre, opciones: ops});
  const textos = sel => [...document.querySelectorAll(sel)].filter(vis)
    .map(x => limpio(x.innerText)).filter(Boolean);
  return {titulos: textos('h1, h2, h3, h4'), campos,
          botones: [...new Set(textos('button, a[role=button]'))],
          enlaces: [...document.querySelectorAll('a[href]')].filter(vis)
            .map(a => ({texto: limpio(a.innerText), href: a.getAttribute('href')}))
            .filter(a => a.texto)};
}""" % JS_ETIQUETA_CAMPO
# Lo que ya traen los campos visibles (Tipo de solicitud, Modalidad, la
# empresa si es una): no sale en el innerText y es contenido que se compara.
JS_VALORES = """() => [...document.querySelectorAll('input, textarea')]
  .filter(e => (e.offsetWidth || e.offsetHeight) && e.value && e.value.trim()
          && !['hidden', 'password', 'checkbox', 'radio'].includes(e.type))
  .map(e => e.value.trim())"""
# Campo controlado por React que no tomo el fill (feedback_react_selenium).
JS_VALOR_NATIVO = """(e, v) => {
  Object.getOwnPropertyDescriptor(Object.getPrototypeOf(e), 'value').set.call(e, v);
  e.dispatchEvent(new Event('input', {bubbles: true}));
  e.dispatchEvent(new Event('change', {bubbles: true}));
}"""

FILAS = []          # una por cedula, para al_terminar


def necesita_clave(opciones):
    return hp.necesita_clave(opciones)


def url_inicial(opciones):
    return hp.url_inicial(opciones)


def check(ok, nombre, detalle=""):
    (log.pass_ if ok else log.fail)(nombre + (" -- " + detalle if detalle else ""))
    return ok


def meta(opciones):
    return opciones.get("hasta") or "politicas"


def pantalla_de(url, opciones):
    """Ultimo tramo de la ruta (politicas, fin...), o None fuera del front."""
    limpia = url.split("?")[0].split("#")[0].rstrip("/")
    base = hp.base_de(opciones)
    return limpia.rsplit("/", 1)[-1] if limpia.startswith(base) else None


def conocido(mensaje, ambiente=None):
    return next((fila[1] for fila in CONOCIDOS
                 if (len(fila) < 3 or ambiente in fila[2]) and re.search(fila[0], mensaje)), None)


# -- lo capturado
def frames(obs):
    """(step, stepStatus) de lo que mando Bizagi por el socket, en orden."""
    vistos = []
    for paso in obs.pasos:
        for fr in paso.get("sockets") or []:
            datos = v25.leer(fr.get("payload")) or {}
            if isinstance(datos, dict) and datos.get("step"):
                vistos.append((datos["step"], str(datos.get("stepStatus") or "")))
    return vistos


def id_caso(obs):
    for paso in obs.pasos:
        for r in paso["requests"]:
            if "/request/validate" in r["url"]:
                m = re.search(r'"idCaso"\s*:\s*"?(\d+)', r.get("response_body") or "")
                if m:
                    return m.group(1)
        for fr in paso.get("sockets") or []:
            m = re.search(r'"idCase"\s*:\s*"?(\d+)', fr.get("payload") or "")
            if m:
                return m.group(1)
    return None


def tipo_solicitud(obs):
    """tipoSolicitud que dejo ASCARD (1 originacion, 2 aumento, 3
    reactivacion), o None si no se capturo."""
    for paso in obs.pasos:
        for r in paso["requests"]:
            if "/card-validations" in r["url"]:
                m = re.search(r'"tipoSolicitud"\s*:\s*"?(\d+)', r.get("response_body") or "")
                if m:
                    return int(m.group(1))
    return None


def afiliacion_sap(obs):
    """tipoAfiliacion (D/I/P/F) que devolvio SAP en validaciones, o None."""
    for paso in obs.pasos:
        for r in paso["requests"]:
            if "/affiliation-validations" in r["url"]:
                m = re.search(r'"tipoAfiliacion"\s*:\s*"(\w+)"', r.get("response_body") or "")
                if m:
                    return m.group(1)
    return None


def suplir_check(driver, obs):
    """--suplir-check: el middleware del front pone dos cookies con lo que
    responde /request/check (onRequestInProgress), y en QA (5/11) esa ruta da
    404 en HTML:
      userAffiliationType (datosAdicionales.tipoAfiliacion): el workerType de
        request-data; sin ella sale tipoAfiliacion "" y salario null -> 400
      quotaUpdateVariant (noveltyType): el contenido de personalizacion-oferta;
        sin ella la pagina no encuentra su Drupal y muestra "¡Lo sentimos!"
    Se ponen a mano antes de Continuar en politicas, con lo de SAP y ASCARD.
    Con ellas se pasa informacion-personal, pero la oferta sigue en "Estamos
    revisando": solo llama decision-engine/start si arranca en REQUEST_DATA
    (cookie currentStepOfRequestRecovery, del mismo /request/check), y ponerla
    a mano no basto (5/11)."""
    cookies = {"userAffiliationType": afiliacion_sap(obs),
               "quotaUpdateVariant": tipo_solicitud(obs)}
    for nombre, valor in cookies.items():
        if valor is None:
            log.warning("--suplir-check: validaciones no dejaron dato para %s; no se puso" % nombre)
            continue
        driver.page.evaluate("([n, v]) => { document.cookie = n + '=' + v + '; path=/'; }",
                             [nombre, str(valor)])
    log.warning("--suplir-check: cookies puestas a mano (%s); las pone el middleware con "
                "/request/check, que en QA da 404" % ", ".join(
                    "%s=%s" % c for c in cookies.items() if c[1] is not None))


SUPLIR_MOTOR_S = 20         # --suplir-check: segundos en "Estamos revisando" sin start


def suplir_motor(driver, obs, opciones, estado, desde):
    """--suplir-check en la oferta: el front solo llama decision-engine/start
    con la cookie currentStepOfRequestRecovery de /request/check (404 en QA),
    y Bizagi se queda en "Espera inicio motor de decision" (caso 327219,
    13/11). Si tras SUPLIR_MOTOR_S el front no lo llamo, se llama por API con
    el idCaso; el resultado le llega al front por el socket (OFFER_RESULT)."""
    if not opciones.get("suplir_check") or estado.get("motor_suplido") \
            or time.time() - desde < SUPLIR_MOTOR_S \
            or not REVISANDO.search(hp.texto_pantalla(driver)):
        return
    if any("/decision-engine/start" in r["url"] for p in obs.pasos for r in p["requests"]):
        return
    estado["motor_suplido"] = True
    caso = id_caso(obs)
    if not caso:
        log.warning("--suplir-check: no hay idCaso para llamar decision-engine/start")
        return
    producto = 2 if "/cupo-de-credito/" in driver.page.url else 1
    status, cuerpo = va._curl(
        "POST", va.BASE_EXT + "/loans/req-mgr/external/v1/product/%d/request/"
        "decision-engine/start" % producto,
        headers={"Authorization": va.token_ciam()}, body={"idCaso": caso}, timeout=60)
    log.warning("--suplir-check: el front no llamo decision-engine/start en %d s; llamado por "
                "API con el caso %s -> %s %s" % (SUPLIR_MOTOR_S, caso, status,
                                                 corto(str(cuerpo), 200)))


def corto(texto, n=160):
    return re.sub(r"\s+", " ", texto or "").strip()[:n]


# -- la pagina
def mensaje_visible(driver):
    try:
        return driver.page.locator(SELECTOR_MENSAJE).count() > 0
    except Exception:
        return False


def cerrar_modal_novedad(driver, obs):
    """Aumento y reactivacion de Cupo abren un modal encima de politicas
    ("¡Hola ..., reactiva tu Cupo de Credito!") que tapa las casillas hasta
    pulsar 'Continuar solicitud'. Solo se le espera si ASCARD dejo novedad.
    Devuelve el texto del modal, o None si no salio."""
    boton = driver.page.get_by_role("button", name=CONTINUAR_SOLICITUD).first
    fin = time.time() + (ESPERA_MODAL_S if tipo_solicitud(obs) in (2, 3) else 0)
    while not boton.is_visible() and time.time() < fin:
        hp.esperar(driver, obs, 0.5)
    if not boton.is_visible():
        return None
    # el texto del modal: el primer contenedor del boton que tenga parrafos
    texto = boton.locator("xpath=ancestor::div[.//p][1]").inner_text()
    log.info("Modal de novedad: %s" % corto(texto, 300))
    boton.click()
    hp.esperar(driver, obs, 1)
    check(not boton.is_visible(), "'Continuar solicitud' cierra el modal de novedad")
    return texto


def monto_campana(obs):
    """MONTO de la primera campaña que devolvio GET eligibility .../campaigns
    (el front toma campanas[0]); None si no hubo campaña."""
    for p in obs.pasos:
        for r in p["requests"]:
            if "/campaigns/" not in r["url"] or r.get("status") != 200:
                continue
            cuerpo = r.get("response_body")
            try:
                cuerpo = json.loads(cuerpo) if isinstance(cuerpo, str) else cuerpo
                return (cuerpo.get("campanas") or [{}])[0].get("MONTO")
            except Exception:
                return None
    return None


def cerrar_modal_campana(driver, obs, estado, pantalla):
    """Con campaña (preaprobado u oferta en firme) el front abre en
    informacion-personal un modal ("¡Hola ..., tienes un preaprobado!", cupo
    maximo, vigencia) cuyo unico boton es 'Continuar solicitud' y que tapa el
    formulario (79301399, 23/11). Lo anota, revisa el monto y lo cierra.
    True si habia modal."""
    modal = driver.page.locator("[role='dialog']")
    if not (modal.count() and modal.last.is_visible()):
        return False
    boton = modal.last.get_by_role("button", name=CONTINUAR_SOLICITUD)
    if not (boton.count() and boton.first.is_visible()):
        return False
    anotar_pantalla(driver, estado, pantalla)
    texto = modal.last.inner_text()
    estado["modal_campana"] = texto
    log.info("Modal de campaña: %s" % corto(texto, 400))
    try:  # evidencia visual del modal antes de cerrarlo
        driver.page.screenshot(path=os.path.join(obs.dir, "modal_campana.png"))
        log.info("Captura del modal: %s" % os.path.join(obs.dir, "modal_campana.png"))
    except Exception as e:  # noqa: BLE001
        log.info("No se pudo capturar el modal: %s" % e)
    monto = monto_campana(obs)
    if monto:
        cifras = re.sub(r"\D", "", texto)
        check(str(int(monto)) in cifras, "El modal muestra el monto de la campaña",
              "MONTO %s" % monto)
    boton.first.click()
    hp.esperar(driver, obs, 1)
    check(not boton.first.is_visible(), "'Continuar solicitud' cierra el modal de campaña")
    return True


def esperar_cambio(driver, obs, opciones, desde, segundos, texto_antes=None):
    """Hasta que la ruta deje de ser `desde`, salga un mensaje o (con
    texto_antes) cambie lo que se ve: "ruta", "mensaje", "contenido" o None."""
    fin = time.time() + segundos
    while time.time() < fin:
        hp.esperar(driver, obs, 0.5)
        if pantalla_de(driver.page.url, opciones) != desde:
            return "ruta"
        if mensaje_visible(driver):
            hp.esperar(driver, obs, 4)    # el texto llega despues de Drupal
            return "mensaje"
        if texto_antes is not None and hp.texto_pantalla(driver) != texto_antes:
            return "contenido"
    return None


def boton_avanzar(page):
    """(boton, texto) del boton visible con que se avanza; dentro del modal si
    hay uno abierto."""
    modal = page.locator("[role='dialog']")
    ambito = modal.last if modal.count() and modal.last.is_visible() else page
    for boton in ambito.locator("button").all():
        try:
            if not boton.is_visible():
                continue
            texto = re.sub(r"\s+", " ", boton.inner_text()).strip()
        except Exception:
            continue
        if AVANZAR.match(texto) and not NUNCA.search(texto):
            return boton, texto
    return None, None


def dato_para(etiqueta, usuario):
    """El dato para ese campo, "" si es opcional o None si no se sabe."""
    valores = {"celular": "3001234567", "correo": "test%s@example.com" % usuario.numero[-4:],
               "ingreso": "3000000", "valor": "3000000", "plazo": "24", "opcional": "",
               "4digitos": "1234"}
    valores.update({k: str(v) for k, v in DATOS.items() if v})
    for patron, clave in CAMPOS:
        if re.search(patron, etiqueta, re.I):
            return valores[clave]
    return None


def llenar_campos(page, usuario):
    """Los campos de texto visibles y vacios, en orden. La confirmacion se
    habilita con el blur del anterior: por eso Tab y otra vuelta."""
    llenos, sin_dato = [], []
    for _vuelta in range(3):
        nuevos = 0
        for campo in page.locator("input:not([type=checkbox]):not([type=radio])"
                                  ":not([type=hidden]):not([aria-hidden=true])"
                                  ":not(.MuiSelect-nativeInput), textarea").all():
            try:
                if not (campo.is_visible() and campo.is_editable()) or campo.input_value():
                    continue
                etiqueta = corto(campo.evaluate(JS_ETIQUETA), 80)
            except Exception:
                continue
            valor = dato_para(etiqueta, usuario)
            if valor == "":
                continue
            if valor is None:
                if etiqueta not in sin_dato:
                    sin_dato.append(etiqueta)
                continue
            try:
                campo.fill(valor, timeout=5000)
            except Exception:
                pass
            if re.sub(r"\D", "", campo.input_value()) != re.sub(r"\D", "", valor) \
                    and campo.input_value() != valor:
                campo.evaluate(JS_VALOR_NATIVO, valor)
            campo.press("Tab")
            page.wait_for_timeout(300)
            llenos.append("%s=%s" % (etiqueta, valor))
            nuevos += 1
        if not nuevos:
            break
    return llenos, sin_dato


def responder_no(page):
    """Preguntas Si/No sin respuesta (las PEP de datos adicionales): 'No'; los
    ingresos adicionales, 'Si' cuando se pidio --adicional."""
    hechas = []
    nombres = page.locator("button[data-name]").evaluate_all(
        "els => [...new Set(els.filter(b => b.offsetWidth || b.offsetHeight)"
        ".map(b => b.dataset.name))]")
    for nombre in nombres:
        grupo = page.locator("button[data-name=%s]" % json.dumps(nombre))
        if grupo.evaluate_all("els => els.some(b => b.classList.contains('selected'))"):
            continue
        if INGRESOS.get("adicional") and re.search(r"ingresos_adicionales", nombre):
            si = grupo.filter(has_text=re.compile(r"^\s*S[ií]\s*$"))
            if si.count():
                si.first.click()
                log.info("'Si' en %s" % nombre)
                continue
        no = grupo.filter(has_text=re.compile(r"^\s*No\s*$"))
        if no.count():
            no.first.click()
            hechas.append(nombre)
    return hechas


def elegir_radios(page):
    """En cada grupo de radios sin elegir: la cuota fija si esta, si no el primero."""
    elegidos = []
    for nombre in page.locator("input[type=radio]").evaluate_all(
            "els => [...new Set(els.map(e => e.name || ''))]"):
        radios = page.locator("input[type=radio][name=%s]" % json.dumps(nombre) if nombre
                              else "input[type=radio]:not([name]), input[type=radio][name='']")
        if not radios.count() or radios.evaluate_all("els => els.some(e => e.checked)"):
            continue
        fija = radios.evaluate_all(
            "els => els.findIndex(e => /fija/i.test(e.id + ' ' + [...(e.labels || [])]"
            ".map(l => l.innerText).join(' ')))")
        radio = radios.nth(max(fija, 0))
        try:
            radio.check(force=True, timeout=5000)
        except Exception:
            radio.evaluate("e => e.click()")
        elegidos.append(radio.get_attribute("id") or nombre or "radio")
    return elegidos


def opcion_de_ingresos(page, lista, etiqueta):
    """(rotulo para el inventario, opcion pedida o None). Los dos 'Origen
    especifico del ingreso' se llaman igual: el adicional es el que va despues
    de 'Tipo de actividad'."""
    if not INGRESOS:
        return etiqueta, None
    principal, adicional = (INGRESOS.get(k) or (None, None) for k in ("principal", "adicional"))
    if re.search(r"Actividad principal", etiqueta, re.I):
        return etiqueta, principal[0]
    if re.search(r"Tipo de actividad", etiqueta, re.I):
        return etiqueta, adicional[0]
    if re.search(r"Origen espec", etiqueta, re.I):
        es_adicional = lista.evaluate(
            "(e, js) => { const f = eval(js); const l = [...document.querySelectorAll('[role=combobox]')];"
            " return l.slice(0, l.indexOf(e)).some(x => /Tipo de actividad/i.test(f(x))); }",
            JS_ETIQUETA_CAMPO)
        return (etiqueta + (" (adicional)" if es_adicional else " (principal)"),
                (adicional if es_adicional else principal)[1])
    return etiqueta, None


def elegir_listas(page, vistas=None, carpeta=None):
    """Selects de MUI sin elegir (canal preferido de informacion-personal):
    la primera opcion que no sea el placeholder (que tambien viene como opcion).
    En vistas deja {etiqueta: opciones} para el inventario."""
    elegidas = []
    for lista in page.locator("[role=combobox]").all():
        try:
            if not lista.is_visible() or not re.search(r"Selecciona", lista.inner_text()):
                continue
            etiqueta, pedida = opcion_de_ingresos(page, lista, lista.evaluate(JS_ETIQUETA_CAMPO))
            if pedida and "%s=SIN %s" % (etiqueta, pedida) in (vistas or {}):
                continue                # ya se vio que no la trae
            lista.click(timeout=5000)
            if vistas is not None:
                page.locator("[role=option]").first.wait_for(timeout=5000)
                vistas[etiqueta] = [corto(t.replace("​", ""), 80)
                                    for t in page.locator("[role=option]").all_inner_texts()]
            opcion = page.locator("[role=option]:not([aria-disabled=true])").filter(
                has_not_text=re.compile(r"Selecciona")).first
            if pedida:
                if carpeta:
                    page.wait_for_timeout(400)
                    page.screenshot(path=os.path.join(carpeta, "lista_%s.png" % re.sub(
                        r"\W+", "_", etiqueta.lower()).strip("_")))
                opcion = page.locator("[role=option]").filter(
                    has_text=re.compile(r"^[\s\u200b]*%s[\s\u200b]*$" % re.escape(pedida), re.I)).first
                try:
                    opcion.wait_for(timeout=5000)
                except Exception:
                    log.fail("La lista '%s' no ofrece '%s': %s" % (
                        etiqueta, pedida, [t.replace("\u200b", "").strip() for t in
                                           page.locator("[role=option]").all_inner_texts()]))
                    if vistas is not None:
                        vistas["%s=SIN %s" % (etiqueta, pedida)] = []
                    page.keyboard.press("Escape")
                    continue
            opcion.wait_for(timeout=5000)
            texto = opcion.inner_text().replace("​", "").strip()
            opcion.click(timeout=5000)
            page.wait_for_timeout(300)
            elegidas.append("%s=%s" % (etiqueta, texto))
        except Exception:
            page.keyboard.press("Escape")
    return elegidas


def anotar_pantalla(driver, estado, pantalla):
    """Inventario de lo que muestra la pantalla (titulos, campos, botones,
    enlaces): un tramo nuevo cada vez que cambia (informacion-personal tiene
    contacto y luego ingresos). Lo usan comparar_ambientes.py y contenido.py;
    este ultimo, con las lineas completas y los valores de los campos."""
    try:
        foto = driver.page.evaluate(JS_INVENTARIO)
        crudo = driver.page.inner_text("body")
        valores = driver.page.evaluate(JS_VALORES)
    except Exception:
        return
    tramos = estado.setdefault("pantallas", {}).setdefault(pantalla, [])
    if tramos and tramos[-1]["vista"] == foto:
        return
    lineas = list(dict.fromkeys(lin.strip() for lin in crudo.split("\n") if lin.strip()))
    tramos.append({"ruta": hp.ruta(driver.page.url, estado["opciones"]), "vista": foto,
                   "texto": corto(crudo, 2000), "lineas": lineas[:600],
                   "valores": list(dict.fromkeys(valores))[:60]})


def recorrer_onboarding(driver, obs, estado):
    """Los pasos del Onboarding con Siguiente, anotando cada uno (para
    comparar su contenido); no pulsa Comenzar solicitud, el inicio de sesion
    sigue igual."""
    pagina = OnboardingPage(driver)
    try:
        pagina.wait_loaded(20)
    except Exception:
        log.warning("El Onboarding no cargo: no se anotan sus pasos")
        return
    for _ in range(4):
        hp.esperar(driver, obs, 1)          # que pinte lo de Drupal
        anotar_pantalla(driver, estado, "onboarding")
        if pagina.is_last_step() or not driver.page.locator(
                "button:visible", has_text=re.compile(r"^\s*Siguiente\s*$")).count():
            break
        pagina.click_next()
    log.info("Onboarding: %d paso(s) anotados" % len(estado.get("pantallas", {}).get("onboarding", [])))


def calcular_credito(driver, obs, estado):
    """Si la pantalla tiene 'Calcular credito' habilitado y no se ha calculado
    con los valores de ahora: clic, espera a que se vaya 'Calculando' y revisa
    la respuesta de quota-simulation. True si hizo el calculo."""
    page = driver.page
    boton = page.locator("button:visible", has_text=CALCULAR)
    if not boton.count() or not boton.first.is_enabled():
        return False
    try:
        clave = tuple(page.evaluate(JS_VALORES))
    except Exception:
        clave = ()
    hechos = estado.setdefault("calculos", set())
    if clave in hechos:
        return False
    hechos.add(clave)
    def simulaciones():
        return [r for p in obs.pasos for r in p["requests"]
                if "quota-simulation" in r["url"] and (r.get("status") or r.get("fallo"))]

    def foto(nombre):        # solo con --capturas
        if driver.capturas:
            try:
                page.screenshot(path=os.path.join(driver.capturas, "simulador_%02d_%s.png"
                                                  % (len(hechos), nombre)), full_page=True)
            except Exception:
                pass

    previos = len(simulaciones())
    foto("antes")
    log.info("Clic en 'Calcular credito'")
    boton.first.click()
    # El observador registra la respuesta cuando llega; el front corta antes
    # (~10 s, "Volvamos a calcular") y el 500 llega despues: se espera a los dos.
    # No usar page.expect_response: se bloquea con el hilo del observador (13/11).
    fin = time.time() + ESPERA_CALCULO_S
    hp.esperar(driver, obs, 1)
    while time.time() < fin and (CALCULANDO.search(hp.texto_pantalla(driver))
                                 or len(simulaciones()) <= previos):
        hp.esperar(driver, obs, 1)
    regs = simulaciones()
    if len(regs) <= previos:
        log.fail("'Calcular credito' no llamo POST quota-simulation (o no respondio en %d s)"
                 % ESPERA_CALCULO_S)
    else:
        r = regs[-1]
        check(r.get("status") == 200, "quota-simulation responde 200", "%s %s -> %s" % (
            r.get("status") or r.get("fallo"), corto(r.get("request_body"), 200),
            corto(r.get("response_body") or r.get("nota"), 300)))
    foto("resultado")
    texto = hp.texto_pantalla(driver)
    m = re.search(r"(Cuota mensual.{0,200})", texto, re.S)
    log.info("Resultado del simulador: %s" % corto(m.group(1) if m else texto, 300))
    return True


# Libre Inversion y Mujeres: "Ajustar valor y plazo"; Compra de Cartera (HU 231935):
# solo "Ajustar plazo" (el valor no se toca y el plazo solo sube)
AJUSTAR = re.compile(r"Ajustar (valor y )?plazo", re.I)
SOLO_PLAZO = re.compile(r"^\s*Ajustar plazo\s*$", re.I)
ESPERA_AJUSTE_S = 60
# nombres de los campos del modal (OfferAdjustmentFieldsNames del front, develop 1/12)
CAMPO_VALOR, CAMPO_PLAZO = "valor_aprobado", "plazo"
NO_ENVIAR = re.compile(r"Cancelar|Cerrar|Volver|Restablecer|Usar|Salir", re.I)
ENVIAR_AJUSTE = re.compile(r"Actualizar solicitud", re.I)


def ajustar_oferta(driver, obs, opciones, estado):
    """--ajustar VALOR:PLAZO: en la oferta abre 'Ajustar valor y plazo', escribe
    valor y plazo, envia y espera offer-adjustment. Una sola vez por corrida.
    True si lo intento (para volver a leer la pantalla)."""
    pedido = opciones.get("ajustar")
    if not pedido or estado.get("ajuste_hecho"):
        return False
    page = driver.page
    enlace = page.locator("a:visible, button:visible", has_text=AJUSTAR)
    if not enlace.count():
        return False
    estado["ajuste_hecho"] = True
    valor, plazo = (int(x) for x in pedido.split(":"))
    solo_plazo = bool(SOLO_PLAZO.search(enlace.first.inner_text() or ""))
    if solo_plazo:
        log.info("Compra de Cartera: el modal solo ajusta el plazo; se ignora el valor %s" % valor)
    log.seccion("ajuste de oferta")
    log.info("Oferta antes del ajuste: %s" % corto(hp.texto_pantalla(driver), 400))
    respuestas = []

    def oyente(resp):   # listener simple: page.expect_response se cuelga con el observador
        if "offer-adjustment" in resp.url:
            try:
                cuerpo = resp.text()
            except Exception:
                cuerpo = ""
            respuestas.append({"status": resp.status, "body": cuerpo,
                               "req": resp.request.post_data})

    page.on("response", oyente)
    try:
        log.info("Clic en 'Ajustar valor y plazo'")
        enlace.first.click()
        dialogo = page.locator("[role=dialog]:visible").last
        try:
            dialogo.wait_for(timeout=10000)
        except Exception:
            log.fail("'Ajustar valor y plazo' no abrio el modal")
            return True
        # en QA (1/12) los inputs no llevan el name de develop: se busca por name,
        # luego por etiqueta y si no por orden (valor primero, plazo despues)
        visibles = dialogo.locator("input:visible")
        campos = ((CAMPO_VALOR, re.compile(r"Valor aprobado", re.I), valor),
                  (CAMPO_PLAZO, re.compile(r"Plazo", re.I), plazo))
        for i, (nombre, etiqueta, dato) in enumerate(campos[1:] if solo_plazo else campos):
            campo = dialogo.locator("input[name='%s']" % nombre)
            if not campo.count():
                campo = dialogo.get_by_label(etiqueta)
            if not campo.count() and visibles.count() > i:
                campo = visibles.nth(i)
            if not campo.count():
                log.warning("El modal no tiene el campo %s" % nombre)
                continue
            campo.first.click()
            campo.first.press("Control+A")
            campo.first.press("Backspace")
            campo.first.press_sequentially(str(dato), delay=30)
        hp.esperar(driver, obs, 0.5)
        log.info("Modal de ajuste: %s" % corto(dialogo.inner_text(), 400))
        botones = [b for b in dialogo.locator("button:visible").all()
                   if (b.inner_text() or "").strip() and not NO_ENVIAR.search(b.inner_text())]
        botones.sort(key=lambda b: not ENVIAR_AJUSTE.search(b.inner_text()))
        enviar = next((b for b in botones if b.is_enabled()), None)
        if enviar is None:
            log.fail("El boton de enviar del modal de ajuste sigue deshabilitado (%s:%s)"
                     % (valor, plazo))
            return True
        log.info("Clic en '%s' (valor %s, plazo %s)" % (enviar.inner_text().strip(), valor, plazo))
        enviar.click()
        if solo_plazo:
            # Compra de Cartera: el modal solo cambia el plazo en pantalla; el front llama
            # offer-adjustment al pulsar "Continuar" en "Creditos incluidos" (usePortfolioAdjustment)
            fin = time.time() + 15
            while time.time() < fin and page.locator("[role=dialog]:visible").count():
                hp.esperar(driver, obs, 1)
            log.info("Pantalla tras el modal: %s" % corto(hp.texto_pantalla(driver), 300))
            continuar = page.get_by_role("button", name=re.compile(r"^\s*Continuar\s*$", re.I))
            if continuar.count() and continuar.first.is_enabled():
                log.info("Clic en 'Continuar' (el front envia el ajuste de plazo)")
                continuar.first.click()
            else:
                log.fail("Tras ajustar el plazo, 'Continuar' no esta disponible")
                return True
        fin = time.time() + ESPERA_AJUSTE_S
        while time.time() < fin and not respuestas:
            hp.esperar(driver, obs, 1)
        if not respuestas:
            log.fail("El modal no llamo offer-adjustment (o no respondio en %d s)" % ESPERA_AJUSTE_S)
            return True
        r = respuestas[-1]
        estado["ajuste"] = r
        check(r["status"] == 200, "offer-adjustment responde 200",
              "%s %s -> %s" % (r["status"], corto(r["req"], 200), corto(r["body"], 600)))
        # el modal se cierra y la oferta se repinta con el valor ajustado
        fin = time.time() + 20
        while time.time() < fin and page.locator("[role=dialog]:visible").count():
            hp.esperar(driver, obs, 1)
        if page.locator("[role=dialog]:visible").count():
            log.warning("El modal de ajuste sigue abierto tras responder: %s"
                        % corto(page.locator("[role=dialog]:visible").last.inner_text(), 300))
        hp.esperar(driver, obs, 2)
        texto = hp.texto_pantalla(driver)
        log.info("Oferta despues del ajuste: %s" % corto(texto, 500))
        try:
            page.screenshot(path=os.path.join(obs.dir, "oferta_ajustada.png"), full_page=True)
        except Exception as e:
            log.warning("No se pudo guardar oferta_ajustada.png: %s" % e)
        cifra = "{:,}".format(valor).replace(",", ".")
        check(solo_plazo or cifra in texto or "{:,}".format(valor).replace(",", "'") in texto
              or "%s'%s" % (cifra.split(".")[0], ".".join(cifra.split(".")[1:])) in texto,
              "La oferta muestra el valor ajustado (%s)" % cifra, "")
        check(re.search(r"\b%d meses\b" % plazo, texto) is not None,
              "La oferta muestra el plazo ajustado (%d meses)" % plazo, "")
        anotar_pantalla(driver, estado, "personalizacion-oferta")
    finally:
        try:
            page.remove_listener("response", oyente)
        except Exception:
            pass
        log.seccion("personalizacion-oferta")
    return True


def marcar_casillas(page):
    marcadas = 0
    for casilla in page.locator("input[type=checkbox]").all():
        try:
            if casilla.is_visible() and not casilla.is_checked():
                casilla.check(force=True, timeout=5000)
                marcadas += 1
        except Exception:
            pass
    return marcadas


# -- pantallas
def completar(driver, obs, usuario, opciones, pantalla, estado):
    """Llena lo que pida la pantalla y pulsa avanzar hasta que cambie de ruta.
    Una ruta puede tener varios tramos (las preguntas y luego los terminos):
    cada vez que cambia lo que se ve se vuelve a llenar. Devuelve "ruta",
    "mensaje" o None (se quedo)."""
    page = driver.page
    inicio = time.time()
    fin = inicio + (opciones.get("espera") or ESPERA_PANTALLA_S)
    clics, deshabilitado = 0, None
    while time.time() < fin and clics < MAX_CLICS:
        if pantalla_de(page.url, opciones) != pantalla:
            return "ruta"
        if mensaje_visible(driver):
            return "mensaje"
        if cerrar_modal_campana(driver, obs, estado, pantalla):
            continue
        boton, texto = boton_avanzar(page)
        if boton is None:
            if pantalla == "personalizacion-oferta":
                suplir_motor(driver, obs, opciones, estado, inicio)
            hp.esperar(driver, obs, 1)      # cargando (la oferta tarda)
            continue
        anotar_pantalla(driver, estado, pantalla)
        if pantalla == "personalizacion-oferta" and ajustar_oferta(driver, obs, opciones, estado):
            continue
        llenos, sin_dato = llenar_campos(page, usuario)
        llenos += elegir_listas(page, estado.setdefault("listas", {}), obs.dir if INGRESOS else None)
        respondidas = responder_no(page)
        radios = elegir_radios(page)
        casillas = marcar_casillas(page)
        if llenos or respondidas or radios or casillas:
            log.info("Llena: %s" % "; ".join(
                llenos + ["'No' en %s" % ", ".join(respondidas)] * bool(respondidas)
                + ["radio %s" % ", ".join(radios)] * bool(radios)
                + ["%d casilla(s)" % casillas] * bool(casillas)))
        if sin_dato:
            log.warning("Campos sin dato conocido (quedan vacios): %s" % " / ".join(sin_dato))
        if calcular_credito(driver, obs, estado):
            anotar_pantalla(driver, estado, pantalla)
        hp.esperar(driver, obs, 0.3)
        # el boton es un nth() de la lista de botones: al elegir un radio la
        # pantalla se redibuja y el indice puede quedar vacio (is_enabled se
        # colgaba 30 s en la oferta preaprobada, 79301399 23/11): se busca otra vez
        boton, texto = boton_avanzar(page)
        if boton is None:
            continue
        if not boton.is_enabled():
            deshabilitado = deshabilitado or time.time()
            if time.time() - deshabilitado > DESHABILITADO_S:
                log.fail("'%s' sigue deshabilitado tras llenar la pantalla%s"
                         % (texto, "; campos vacios: " + " / ".join(sin_dato) if sin_dato else ""))
                return None
            hp.esperar(driver, obs, 1)
            continue
        deshabilitado = None
        antes = hp.texto_pantalla(driver)
        if INGRESOS and pantalla == "informacion-personal":
            page.screenshot(path=os.path.join(obs.dir, "ingresos_%d.png" % clics), full_page=True)
        log.info("Clic en '%s'" % texto)
        boton.click()
        clics += 1
        cambio = esperar_cambio(driver, obs, opciones, pantalla, max(5, fin - time.time()), antes)
        if cambio != "contenido":
            return cambio
    return None


def politicas(driver, obs, usuario, opciones, seguir, estado=None):
    """Lo de politicas-225427 (o lo minimo con --rapido); con seguir pulsa
    Continuar, que crea el caso. En Cupo, antes cierra el modal de novedad."""
    producto = "cupo" if "/cupo-de-credito/" in driver.page.url else "consumo"
    if producto == "cupo":
        texto = cerrar_modal_novedad(driver, obs)
        if texto and estado is not None:
            estado["modal_novedad"] = texto
    if not opciones.get("rapido"):
        p27.probar_politicas(driver, obs, dict(opciones, continuar=seguir))
        return
    pagina = PoliciesPage(driver).wait_loaded()
    respuesta_si = producto == "consumo" and opciones.get("respuesta") == "si"
    if respuesta_si:
        pagina.select_option(pagina.get_options()[0][0])     # Si va a la izquierda
    for i in range(len(pagina.get_checkboxes())):
        pagina.set_checkbox(i, True)
    check(pagina.continue_enabled(), "Con todo marcado Continuar se habilita")
    if seguir:
        p27.continuar(pagina, driver, obs, producto, respuesta_si)


def biometria(driver, obs, usuario, opciones):
    """Pasa las instrucciones y completa la biometria por API con el caso
    real (como LoginCreditoTest); el front se entera por el socket."""
    check("Verifica tu identidad" in hp.texto_pantalla(driver), "Pantalla de verificacion de "
          "identidad", corto(hp.texto_pantalla(driver)))
    boton, texto = boton_avanzar(driver.page)
    if boton is not None and boton.is_enabled():
        log.info("Clic en '%s'" % texto)
        boton.click()
        hp.esperar(driver, obs, 3)
    caso = id_caso(obs)
    if opciones.get("sin_biometria") or not caso:
        log.warning("Biometria por API omitida (%s)" % ("--sin-biometria" if caso else "sin idCaso"))
        return esperar_cambio(driver, obs, opciones, "biometria", 30)
    import biometria_api
    resultado = {}
    hilo = threading.Thread(target=lambda: resultado.update(
        r=biometria_api.biometry_flow(caso, usuario.numero)))
    hilo.start()
    while hilo.is_alive():
        hp.esperar(driver, obs, 0.5)
    ok, paso, detalle = resultado.get("r") or (False, None, "sin respuesta")
    check(ok, "Biometria por API del caso %s" % caso, "fallo el paso %s: %s" % (paso, detalle)
          if not ok else "")
    return esperar_cambio(driver, obs, opciones, "biometria",
                          opciones.get("espera") or ESPERA_PANTALLA_S)


def fin(driver, obs):
    hp.esperar(driver, obs, 3)
    texto = hp.texto_pantalla(driver)
    check("Application error" not in texto, "La Thank You Page carga sin error del cliente",
          corto(texto))
    log.info("Pantalla: %s" % corto(texto, 400))


def en_vuelo(obs, metodo, fragmento):
    """Status de los que salieron pero el observador aun no registra (un 500
    cuyo cuerpo sigue llegando): None si todavia no hay respuesta."""
    respondidos = {resp.request: resp.status for resp in getattr(obs.red, "cola_resp", [])}
    return [respondidos.get(req) for req in list(getattr(obs.red, "pend_req", {}))
            if fragmento in req.url and req.method == metodo]


def esperar_motor(driver, obs):
    """En la oferta, sin tocar nada, hasta que el motor responda (la oferta o
    un mensaje, p. ej. Zona Gris = CASE_FOR_REVIEW), para que el observador
    y final.png retraten el resultado y no el 'Estamos revisando'."""
    fin = time.time() + ESPERA_MOTOR_S
    while time.time() < fin and REVISANDO.search(hp.texto_pantalla(driver)):
        hp.esperar(driver, obs, 1)
    hp.esperar(driver, obs, 4)          # que pinte y el observador alcance
    esperar_contenido(driver, obs)      # el texto de Drupal llega despues del socket
    texto = hp.texto_pantalla(driver)
    if REVISANDO.search(texto):
        log.fail("El motor no respondio en %d s: la oferta sigue en '%s'"
                 % (ESPERA_MOTOR_S, corto(texto, 120)))
        return
    socket = [st for s, st in frames(obs) if s == "OFFER_RESULT"]
    log.info("Resultado del motor%s: %s" % (" (socket OFFER_RESULT %s)" % socket[-1]
                                            if socket else "", corto(texto, 300)))


# Lo que el front pinta siempre, haya o no contenido en la pantalla.
CROMO = ("Solicitud de crédito", "Abandonar solicitud", "Vigilado Supersubsidio",
         "Todos los derechos reservados © Colsubsidio 2026")
JS_CONTENIDO = """(cromo) => {
  let t = document.body.innerText;
  for (const c of cromo) t = t.split(c).join(' ');
  const imgs = [...document.images].filter(i => i.offsetWidth > 40 && i.offsetHeight > 40);
  return {texto: t.replace(/\\s+/g, ' ').trim(), imgs: imgs.length,
          rotas: imgs.filter(i => !(i.complete && i.naturalWidth > 0)).length};
}"""
ESPERA_CONTENIDO_S = 60


def esperar_contenido(driver, obs, segundos=ESPERA_CONTENIDO_S):
    """Hasta que la pantalla muestre algo mas que encabezado y pie y sus
    imagenes carguen. El resultado del motor (Zona Gris, rechazo) llega de
    Drupal despues del socket: sin esperar, el pantallazo salia vacio y con la
    imagen rota (30/11, Zona Gris de 52852731; lo corrigio Santiago con su
    captura del caso 336612). Devuelve los segundos que tardo, o None si se
    agoto el tiempo (ahi si la pantalla quedo vacia)."""
    inicio = time.time()
    estado = {}
    while time.time() - inicio < segundos:
        try:
            estado = driver.page.evaluate(JS_CONTENIDO, list(CROMO))
        except Exception:
            estado = {}
        if len(estado.get("texto", "")) > 20 and not estado.get("rotas"):
            return round(time.time() - inicio, 1)
        hp.esperar(driver, obs, 1)
    log.warning("La pantalla siguio sin contenido %d s (texto: '%s', %s imagen(es) sin cargar)"
                % (segundos, corto(estado.get("texto"), 80), estado.get("rotas", "?")))
    return None


ESTATICOS = (".png", ".svg", ".jpg", ".jpeg", ".webp", ".gif", ".woff", ".woff2", ".css", ".ico")


def grabar_red_completa(driver, registro):
    """Lo que el observador no guarda: peticiones al propio front (rutas de
    Next, _rsc, acciones de servidor), fallas de red, consola y errores de la
    pagina. Solo metadatos: leer cuerpos desde el handler puede colgar el hilo
    del observador (ver expect_response, 13/11). Se escribe en red_completa.jsonl."""
    page = driver.page

    def ahora():
        return time.strftime("%H:%M:%S") + ".%03d" % (int(time.time() * 1000) % 1000)

    def respuesta(resp):
        try:
            req = resp.request
            if req.url.split("?")[0].lower().endswith(ESTATICOS) or "google" in req.url:
                return
            registro.append({"ts": ahora(), "metodo": req.method, "status": resp.status,
                             "tipo": req.resource_type, "url": req.url[:400],
                             "next_action": (req.headers or {}).get("next-action"),
                             "ruta_pagina": page.url[-80:]})
        except Exception:
            pass

    page.on("response", respuesta)
    page.on("requestfailed", lambda r: registro.append(
        {"ts": ahora(), "metodo": r.method, "fallo": str(r.failure), "tipo": r.resource_type,
         "url": r.url[:400]}))
    page.on("console", lambda m: registro.append(
        {"ts": ahora(), "consola": m.type, "texto": m.text[:1500], "ruta_pagina": page.url[-80:]})
        if m.type in ("error", "warning") else None)
    page.on("pageerror", lambda e: registro.append(
        {"ts": ahora(), "pageerror": str(e)[:1500], "ruta_pagina": page.url[-80:]}))
    page.on("framenavigated", lambda f: registro.append(
        {"ts": ahora(), "navega": f.url[:300]}) if f == page.main_frame else None)

    # E2E_CAPTURAR="biometria,/api/auth/session": guarda tambien el cuerpo de
    # esas respuestas (route.fetch + fulfill: la respuesta llega igual al front)
    patrones = [p.strip() for p in os.environ.get("E2E_CAPTURAR", "").split(",") if p.strip()]
    if patrones:
        def capturar(route):
            try:
                resp = route.fetch()
                try:
                    cuerpo = resp.text()
                except Exception:
                    cuerpo = None
                registro.append({"ts": ahora(), "captura": route.request.url[:300],
                                 "metodo": route.request.method, "status": resp.status,
                                 "cuerpo": (cuerpo or "")[:30000]})
                route.fulfill(response=resp)
            except Exception as e:
                registro.append({"ts": ahora(), "captura_fallo": str(e)[:300]})
                route.continue_()
        driver.context.route(lambda url: any(p in url for p in patrones)
                             and not url.split("?")[0].endswith(ESTATICOS + (".js",)), capturar)


def resultado_motor(obs):
    """El ultimo OFFER_RESULT del socket (OK, FAIL, CASE_FOR_REVIEW...)."""
    estados = [st for s, st in frames(obs) if s == "OFFER_RESULT"]
    return estados[-1].upper() if estados else None


def rechazo_de_negocio(driver, obs):
    """El texto del mensaje si es un desenlace del motor que no es oferta:
    rechazo (OFFER_RESULT FAIL, p. ej. "No puedes reactivar tu Cupo de
    Credito", 41336668 23/11) o Zona Gris (CASE_FOR_REVIEW, "Un asesor
    continuara atendiendo tu solicitud"). None si es un error tecnico o no hay
    desenlace del motor."""
    texto = hp.texto_pantalla(driver)
    if TECNICO.search(texto):
        return None
    if resultado_motor(obs) in ("FAIL", "CASE_FOR_REVIEW"):
        return texto
    return None


def validar_pantalla(obs, pantalla, driver=None, estado=None):
    """Los servicios de la pantalla y su paso en el socket. Con driver espera
    hasta 20 s lo que sigue en vuelo. Con rechazo del motor no se espera la
    oferta (ni su GET ni OFFER_RESULT OK)."""
    rechazo = (estado or {}).get("rechazo_motor")
    for metodo, fragmento, buenos in SERVICIOS.get(pantalla, ()):
        if rechazo and fragmento == "/request/offer/":
            log.info("Sin GET %s: el motor rechazo la solicitud" % fragmento)
            continue
        regs = [r for p in obs.pasos for r in p["requests"]
                if fragmento in r["url"] and r["metodo"] == metodo]
        fin = time.time() + 20
        while not regs and driver is not None and en_vuelo(obs, metodo, fragmento) \
                and time.time() < fin:
            hp.esperar(driver, obs, 1)
            regs = [r for p in obs.pasos for r in p["requests"]
                    if fragmento in r["url"] and r["metodo"] == metodo]
        if not regs:
            pendientes = en_vuelo(obs, metodo, fragmento)
            if not pendientes:
                log.fail("No se llamo %s %s" % (metodo, fragmento))
            else:
                check(any(s in buenos for s in pendientes),
                      "%s %s responde %s" % (metodo, fragmento, "/".join(map(str, buenos))),
                      "%s (el cuerpo seguia llegando)" % pendientes)
            continue
        statuses = [r.get("status") or r.get("fallo") for r in regs]
        ultimo = regs[-1]
        check(any(r.get("status") in buenos for r in regs),
              "%s %s responde %s" % (metodo, fragmento, "/".join(map(str, buenos))),
              "%s %s" % (statuses, corto(ultimo.get("response_body") or ultimo.get("nota"))))
    vistos = frames(obs)
    for step in SOCKET.get(pantalla, ()):
        estados = [st for s, st in vistos if s == step]
        if rechazo and step == "OFFER_RESULT":
            log.info("Socket OFFER_RESULT %s: rechazo del motor" % "/".join(estados))
            continue
        if not estados:
            log.fail("Bizagi no confirmo %s por el socket (el front espera ese mensaje para "
                     "avanzar)" % step)
        else:
            check(all(st.upper() == "OK" for st in estados), "Socket %s %s" % (step, "/".join(estados)))


def url_check(opciones):
    """/request/check del back que usa el front: el de dev esta detras del
    mismo cloudfront; qa (dev.colsubsidio.com) usa el de CERT."""
    partes = urlsplit(hp.base_de(opciones))
    back = ("%s://%s" % (partes.scheme, partes.netloc) if "cloudfront.net" in partes.netloc
            else va.BASE_EXT)
    return back + "/loans/req-mgr/external/v1/product/%d/request/check" % (
        2 if opciones.get("entrada") == "cupo" else 1)


def caso_en_curso(usuario, opciones, estado, tras_validate=False):
    """/request/check apenas inicia sesion: con un caso abierto el front hace
    retoma y no pasa por validaciones ni politicas, y no se vuelve a llamar.
    Sin caso (404) se llama otra vez tras /request/validate, que lo crea."""
    try:
        status, cuerpo = va._curl("POST", url_check(opciones),
                                  headers={"Authorization": va.token_ciam()},
                                  body={"tipo": v25.TIPO_FRONT[usuario.tipo],
                                        "numero": usuario.numero},
                                  timeout=45)    # en dev tarda ~17 s
    except Exception as e:
        log.warning("/request/check no respondio: %s" % e)
        return
    if status == 404 and not isinstance(cuerpo, dict):
        # 404 en HTML: la ruta no existe en ese back (QA, 5/11), no es "sin caso"
        log.warning("/request/check no esta disponible en %s (404 en HTML): no se sabe si hay "
                    "caso en curso" % url_check(opciones).split("/loans/")[0])
        return
    caso = cuerpo.get("consultarCaso") if isinstance(cuerpo, dict) else None
    if tras_validate:
        if status == 200 and caso:
            estado["caso_check"] = caso
            log.pass_("/request/check tras validate devuelve el caso %s (%s / %s)"
                      % (caso.get("idCaso"), caso.get("estado"), caso.get("pasoPendiente")))
        else:
            log.fail("/request/check tras validate no devuelve el caso creado: %s %s"
                     % (status, corto(str(cuerpo))))
        return
    if status == 200 and caso:
        estado["caso_previo"] = estado["caso_check"] = caso
        log.warning("Caso en curso %s (%s / %s): el front va a retomar en vez de pasar por "
                    "validaciones" % (caso.get("idCaso"), caso.get("estado"),
                                      caso.get("pasoPendiente")))
    elif status == 404:
        log.pass_("Sin caso en curso (/request/check 404)")
    else:
        log.warning("/request/check respondio %s: %s" % (status, corto(str(cuerpo))))


ID_PRODUCTO_CONSUMO = {"libre-inversion": "1", "mujeres": "72", "compra-de-cartera": "2"}


def _validaciones_consumo(usuario, opciones):
    """SAP, SIIF y ASCARD como los llama el front de Consumo (grupoProducto
    CONSUMO e idProducto del subproducto). Devuelve los motivos de rechazo."""
    slug = opciones.get("slug") or "libre-inversion"
    body = {"documento": {"tipo": v25.TIPO_FRONT[usuario.tipo], "numero": usuario.numero},
            "grupoProducto": "CONSUMO", "idProducto": ID_PRODUCTO_CONSUMO.get(slug, "1")}
    elig = va.BASE_EXT + "/loans/eligibility/external"
    auth = {"Authorization": va.token_ciam()}
    malas = []
    for nombre, ruta in (("SAP", "/v2/affiliation-validations"),
                         ("SIIF", "/v1/product-validations"),
                         ("ASCARD", "/v2/card-validations")):
        status, cuerpo = va._curl("POST", elig + ruta, headers=auth, body=body, timeout=60)
        res = cuerpo.get("resultadoValidacion") if isinstance(cuerpo, dict) else None
        if status == 200 and isinstance(res, dict) and res.get("estado") == "OK":
            continue
        error = (res or {}).get("datosError") or {}
        malas.append("%s %s %s" % (nombre, error.get("codigoErrorValidacion") or (res or {}).get("estado")
                                   or "HTTP %s" % status,
                                   error.get("descripcionErrorValidacion") or ("" if res else corto(str(cuerpo), 80))))
    if malas:
        return ["validaciones del front (Consumo %s): %s" % (body["idProducto"], "; ".join(malas))]
    log.pass_("Front: pasa SAP, SIIF y ASCARD de Consumo (idProducto %s)" % body["idProducto"])
    return []


def prevalidar(usuario, opciones):
    """Antes del E2E (pedido de Santiago, 5/11) la cedula tiene que poder
    llegar; si no, se gasta la corrida y quedan casos creados:
      - SAP, ASCARD y SIIF como los ve el front (usuarios.consultar)
      - la SAP interna que corre Bizagi tras politicas: rechaza por ingresos
        aunque el front pase (80057089 -> VALIDATION INVALID_REQUIREMENTS)
      - ningun caso en curso en Bizagi: validate da 409 CASE_IN_PROGRESS y el
        front se queda en politicas sin mensaje; /request/check no los ve
        (52852731, caso en 'Activacion del producto')
    Solo contra el back de QA (platform-test-*), el que miden estos servicios.
    Devuelve los motivos por los que no sirve ([] = apta)."""
    import bizagi_api
    import usuarios
    motivos = []
    if opciones.get("entrada") != "cupo":
        # usuarios.consultar mide Cupo (ASCARD pide la tarjeta multiservicio
        # activa); Consumo se valida con su grupoProducto e idProducto (18/11).
        motivos += _validaciones_consumo(usuario, opciones)
        estado = None
    else:
        estado = usuarios.consultar(usuario.tipo, usuario.numero)
    u = {"tipo": usuario.tipo, "numero": usuario.numero, "estado": estado or {}}
    v = usuarios.validaciones(u) if estado is not None else {}
    if estado is None:
        pass
    elif usuarios.pasa(u):
        log.pass_("Front: pasa SAP, ASCARD y SIIF (%s)" % usuarios.nota_corta(u))
    else:
        detalle = [usuarios.texto_validaciones(u) or "sin dato"]
        if v.get("sap") is False:
            detalle.append("SAP %s" % usuarios._motivo(estado.get("sap") or {}))
        if v.get("ascard") is False:
            detalle.append("ASCARD %s" % usuarios.novedad(u))
        if estado.get("errores"):
            detalle.append("sin respuesta de %s" % ", ".join(estado["errores"]))
        motivos.append("validaciones del front: %s" % "; ".join(detalle))

    interna = {"idCaso": "564789", "documento": {"tipo": v25.TIPO_FRONT[usuario.tipo],
                                                 "numero": usuario.numero}}
    if opciones.get("entrada") != "cupo":
        # Sin grupoProducto el v1 no aplica las reglas de Consumo (antiguedad,
        # aporte): 41336668 da OK y Bizagi la rechaza (18/11).
        interna.update(grupoProducto="CONSUMO", idProducto=ID_PRODUCTO_CONSUMO.get(
            opciones.get("slug") or "libre-inversion", "1"))
    status, cuerpo = va._curl(
        "POST", va.BASE_INT + "/loans/eligibility/internal/v1/affiliation-validations",
        headers={"x-api-key": va._secreto("api_key_card_validations")}, timeout=40,
        body=interna)
    res = cuerpo.get("resultadoValidacion") if isinstance(cuerpo, dict) else None
    if status == 200 and isinstance(res, dict) and res.get("estado") == "OK":
        log.pass_("SAP interna (la que corre Bizagi): OK")
        # Cupo se carga en la tarjeta multiservicio: sin numero en SAP, Bizagi
        # falla el caso ("numero tarjeta multiservicio ... no se encuentra
        # registrado en SAP" -> Solicitud fallida por servicios, 1004921429 13/11).
        tms = re.sub(r"\D", "", str((res.get("datosAdicionales") or {})
                                    .get("numeroTarjetaMultiservicio") or ""))
        if opciones.get("entrada") != "cupo":
            pass
        elif tms:
            log.pass_("Cupo: tarjeta multiservicio en SAP (%s)" % tms)
        else:
            motivos.append("Cupo: SAP interna sin numeroTarjetaMultiservicio; Bizagi falla el caso")
    else:
        error = (res or {}).get("datosError") or {}
        motivos.append("SAP interna (la que corre Bizagi): %s %s %s" % (
            status, error.get("codigoErrorValidacion") or (res or {}).get("estado") or "",
            error.get("descripcionErrorValidacion") or corto(str(cuerpo), 120)))

    try:
        bz = bizagi_api.Bizagi()
        bz.asegurar()
        abiertos = bz.casos_que_bloquean(usuario.tipo, usuario.numero)
        for c in abiertos:
            motivos.append("caso %s en Bizagi (%s, creado %s; %s): validate daria 409 "
                           "CASE_IN_PROGRESS" % (c["caso"], c["estado"], c["creado"], c["motivo"]))
        if not abiertos:
            log.pass_("Sin casos en curso en Bizagi")
    except Exception as e:
        log.warning("No se pudo consultar Bizagi: %s" % str(e).strip().split("\n")[0])
    return motivos


def validar_validaciones(driver, obs, usuario, opciones, desenlace, estado):
    """Lo de validaciones-225425. True si el flujo sigue."""
    if opciones.get("directo"):
        log.warning("--directo: se salto validaciones, no hay servicios que revisar")
        return desenlace == "politicas"
    regs = {clave: v25.llamada(obs, ruta) for clave, ruta, _ in v25.SERVICIOS}
    res = {clave: v25.resultado(reg) for clave, reg in regs.items()}
    pantalla = pantalla_de(driver.page.url, opciones)
    if all(r == v25.NO_LLAMADO for r in res.values()) and pantalla in PANTALLAS[1:]:
        caso = estado.get("caso_previo") or {}
        log.warning("Retoma%s: el front llevo a %s sin pasar por validaciones"
                    % (" del caso %s" % caso["idCaso"] if caso.get("idCaso") else "", pantalla))
        estado["retoma"] = pantalla
        return True
    estado["revisados"].update(VALIDACIONES)
    log.info("SAP=%s | ASCARD=%s | SIIF=%s | pantalla=%s"
             % (res["sap"], res["ascard"], res["siif"], desenlace))
    v25.probar_requests(regs, usuario, opciones)
    v25.probar_respuestas(regs, res)
    v25.probar_orden(regs, res)
    if desenlace != "otra pantalla":
        v25.probar_pantalla(driver, res, desenlace, hp.texto_pantalla(driver), opciones)
    v25.probar_esperado(usuario, res, desenlace)
    if desenlace in ("politicas", "otra pantalla"):
        return True
    if (usuario.esperado or {}).get("pantalla") == desenlace:
        log.pass_("Se detiene en validaciones como se esperaba (%s)" % desenlace)
        estado["cumplido"] = True
    else:
        log.fail("No llega a %s: se detuvo en validaciones (%s)" % (meta(opciones), desenlace))
    return False


def anotar_rechazo(driver, obs, estado, pantalla):
    """Si el mensaje es un rechazo del motor lo deja como desenlace (WARN, no
    FAIL): el front hizo lo que debia y la cedula no aprobo. True si lo era."""
    tardo = esperar_contenido(driver, obs)
    texto = rechazo_de_negocio(driver, obs)
    if not texto:
        return False
    estado["rechazo_motor"] = texto
    resultado = resultado_motor(obs)
    if resultado == "CASE_FOR_REVIEW":
        estado["zona_gris"] = True
    que = ("mando el caso a Zona Gris (OFFER_RESULT CASE_FOR_REVIEW)" if resultado == "CASE_FOR_REVIEW"
           else "rechazo la solicitud (OFFER_RESULT %s)" % resultado)
    log.warning("El motor %s y el front lo muestra en %s%s: %s"
                % (que, pantalla, " (contenido a los %s s)" % tardo if tardo is not None else
                   " SIN CONTENIDO", corto(texto, 300)))
    anotar_pantalla(driver, estado, pantalla)
    try:
        driver.page.screenshot(path=os.path.join(obs.dir, "resultado_motor.png"), full_page=True)
    except Exception:
        pass
    return True


def recargar(driver, obs, opciones, pantalla, estado):
    """Lo que hace el QA ante "¡Lo sentimos!" despues de politicas: recargar,
    y el front retoma el caso. Deja en WARN el mensaje y lo que fallo de la
    pantalla. False si ya no quedan recargas (o es politicas: alli no aplica)."""
    hechas = estado.setdefault("recargas", Counter())
    if pantalla == "politicas" or hechas[pantalla] >= RECARGAS:
        return False
    if not TECNICO.search(hp.texto_pantalla(driver)):
        return False        # mensaje de negocio (rechazo): recargar no cambia nada
    hechas[pantalla] += 1
    anotar_pantalla(driver, estado, pantalla)
    log.warning("Mensaje en %s: %s -- se recarga la pagina (%d/%d)"
                % (pantalla, corto(hp.texto_pantalla(driver), 200), hechas[pantalla], RECARGAS))
    for metodo, fragmento, buenos in SERVICIOS.get(pantalla, ()):
        malos = [r for p in obs.pasos for r in p["requests"]
                 if fragmento in r["url"] and r["metodo"] == metodo and r.get("status") not in buenos]
        if malos:
            log.warning("  %s %s respondio %s con %s" % (metodo, fragmento, malos[-1].get("status")
                        or malos[-1].get("fallo"), corto(malos[-1].get("request_body"), 400)))
    try:
        driver.page.reload(wait_until="domcontentloaded", timeout=60000)
    except Exception as e:
        log.warning("La recarga no termino: %s" % str(e).strip().split("\n")[0])
    hp.esperar(driver, obs, 5)
    return True


def recorrer(driver, obs, usuario, opciones, estado):
    objetivo = meta(opciones)
    esperado = (usuario.esperado or {}).get("pantalla")
    if opciones.get("escenario") and not esc.preparar(opciones["escenario"], usuario, estado):
        return
    if opciones.get("sin_prevalidar"):
        log.warning("--sin-prevalidar: no se reviso que la cedula cumpla antes del E2E")
    elif esperado not in (None, "politicas"):
        log.info("Sin prevalidacion: la cedula se espera rechazada en %s" % esperado)
    elif "cloudfront.net" in hp.base_de(opciones):
        log.warning("Sin prevalidacion: solo esta hecha para el back de QA (--ambiente cert)")
    else:
        log.seccion("prevalidacion")
        motivos = prevalidar(usuario, opciones)
        for motivo in motivos:
            log.fail("La cedula no cumple: %s" % motivo)
        if motivos:
            log.info("No se corre el E2E con esta cedula (--sin-prevalidar para forzarlo)")
            return
    log.seccion("sesion")
    desenlace = hp.llegar_a_politicas(
        driver, obs, usuario, opciones,
        al_entrar=lambda: caso_en_curso(usuario, opciones, estado),
        en_onboarding=lambda: recorrer_onboarding(driver, obs, estado))
    if desenlace is None:
        log.fail("No se inicio sesion")
        return
    estado["camino"].append("validaciones")
    log.seccion("validaciones")
    if not validar_validaciones(driver, obs, usuario, opciones, desenlace, estado):
        return
    while True:
        juntar_eventos(driver, estado)
        pantalla = pantalla_de(driver.page.url, opciones)
        if pantalla is None:
            log.seccion("fuera del front")
            log.fail("El front llevo a otro sitio: %s" % driver.page.url)
            return
        log.seccion(pantalla)
        if pantalla not in PANTALLAS:
            log.fail("Pantalla que el validador no conoce: %s" % hp.ruta(driver.page.url, opciones))
            return
        if pantalla in estado["camino"]:
            log.fail("Volvio a %s: el flujo no avanza" % pantalla)
            return
        estado["camino"].append(pantalla)
        de_largo = PANTALLAS.index(pantalla) > PANTALLAS.index(objetivo)
        if de_largo:
            log.fail("No llega a %s: el front llevo a %s%s"
                     % (objetivo, pantalla, " (retoma del caso en curso)"
                        if estado.get("retoma") == pantalla else ""))
        if mensaje_visible(driver):
            if not de_largo and recargar(driver, obs, opciones, pantalla, estado):
                estado["camino"].pop()      # se mira de nuevo donde la deje la recarga
                continue
            anotar_pantalla(driver, estado, pantalla)
            if not anotar_rechazo(driver, obs, estado, pantalla):
                log.fail("Mensaje en %s: %s" % (pantalla, corto(hp.texto_pantalla(driver), 300)))
            return
        if de_largo:
            return
        seguir = pantalla != objetivo
        if pantalla == "politicas":
            hp.esperar(driver, obs, 2)          # que carguen las politicas de Drupal
            anotar_pantalla(driver, estado, pantalla)
            if seguir and opciones.get("suplir_check"):
                suplir_check(driver, obs)
            politicas(driver, obs, usuario, opciones, seguir, estado)
            estado["revisados"].add("/request/validate")
        elif pantalla == "fin":
            fin(driver, obs)
        if not seguir:
            estado["cumplido"] = check(True, "Llega a %s" % objetivo)
            if pantalla == "personalizacion-oferta":
                esperar_motor(driver, obs)
                # con --ajustar el ajuste se hace aqui y la corrida se detiene en la
                # oferta ya ajustada, sin "Aceptar credito" (no llama offer-config)
                if opciones.get("ajustar"):
                    fin_espera = time.time() + (opciones.get("espera") or ESPERA_PANTALLA_S)
                    while (time.time() < fin_espera and not estado.get("ajuste_hecho")
                           and not ajustar_oferta(driver, obs, opciones, estado)):
                        hp.esperar(driver, obs, 1)
            anotar_pantalla(driver, estado, pantalla)
            return
        if pantalla == "politicas":
            cambio = esperar_cambio(driver, obs, opciones, pantalla,
                                    opciones.get("espera") or ESPERA_PANTALLA_S)
            if not estado.get("caso_check") and id_caso(obs):
                caso_en_curso(usuario, opciones, estado, tras_validate=True)
        elif pantalla == "biometria":
            cambio = biometria(driver, obs, usuario, opciones)
        else:
            cambio = completar(driver, obs, usuario, opciones, pantalla, estado)
        if cambio == "mensaje" and recargar(driver, obs, opciones, pantalla, estado):
            estado["camino"].pop()
            continue
        if cambio == "mensaje":
            anotar_pantalla(driver, estado, pantalla)
            rechazo = anotar_rechazo(driver, obs, estado, pantalla)
        estado["revisados"].update(f for _m, f, _b in SERVICIOS.get(pantalla, ()))
        validar_pantalla(obs, pantalla, driver, estado)
        if cambio == "mensaje":
            if not rechazo:
                log.fail("Mensaje en %s: %s" % (pantalla, corto(hp.texto_pantalla(driver), 300)))
            return
        if cambio != "ruta":
            log.fail("Se quedo en %s: %s" % (pantalla, corto(hp.texto_pantalla(driver), 200)))
            return


def mantener_abierto(driver, obs, opciones):
    """La ventana se queda donde se detuvo, con el observador grabando, hasta
    que el QA la cierre o de Enter en la consola."""
    log.seccion("a mano")
    log.info("Pantalla abierta en %s: sigue en el navegador si quieres, el observador sigue "
             "grabando. Cierra la ventana (o Enter en la consola) para terminar y escribir el "
             "reporte." % hp.ruta(driver.page.url, opciones))
    print("\n>>> Pantalla abierta. Cierra la ventana o da Enter para terminar.", flush=True)
    enter = threading.Event()

    def leer():
        try:
            input()
            enter.set()
        except (EOFError, OSError):
            pass        # sin consola: se termina cerrando la ventana

    threading.Thread(target=leer, daemon=True).start()
    inicio, desde = time.time(), len(obs.pasos)
    while not enter.is_set():
        try:
            if driver.page.is_closed():
                break
            hp.esperar(driver, obs, 0.5)
        except Exception:
            break       # se cerro el navegador
    a_mano = [pantalla_de(p["url"], opciones) or p["url"] for p in obs.pasos[desde:]]
    log.info("Fin de la parte a mano tras %d s (%s)%s"
             % (time.time() - inicio, "Enter" if enter.is_set() else "ventana cerrada",
                "; paso por " + " -> ".join(a_mano) if a_mano else "; sin cambiar de pantalla"))
    if enter.is_set():
        try:
            driver.page.screenshot(path=os.path.join(obs.dir, "final_a_mano.png"), full_page=True)
        except Exception:
            pass


# -- al cerrar
def validar_servicios(obs, estado):
    """Lo que no reviso ninguna pantalla: 5xx, CORS y sin respuesta, y los
    FAIL del socket."""
    log.seccion("servicios")
    malos = 0
    for paso in obs.pasos:
        for r in paso["requests"]:
            if not r.get("rastreados") or r.get("sonda") \
                    or any(f in r["url"] for f in estado["revisados"]):
                continue
            status = r.get("status") or 0
            etiqueta = "%s %s (paso %02d)" % (r["metodo"], r["url"].split("?")[0], paso["idx"])
            if r.get("fallo") or status >= 500:
                log.fail("%s -> %s %s" % (etiqueta, status or r.get("fallo"),
                                         corto(r.get("response_body") or r.get("nota"), 200)))
                malos += 1
            elif status >= 400 and not any(t in r["url"] for t in TOLERADOS_4XX):
                log.warning("%s -> %s" % (etiqueta, status))
    for step, st in frames(obs):
        if st.upper() in ("FAIL", "ERROR"):
            if step == "OFFER_RESULT" and estado.get("rechazo_motor"):
                continue        # el rechazo del motor ya quedo como desenlace
            log.fail("Socket %s %s" % (step, st))
            malos += 1
    if not malos:
        log.pass_("Ningun otro servicio con 5xx, CORS o sin respuesta, ni FAIL en el socket")


def comparar_contenido(obs, opciones, estado):
    """Los textos de cada pantalla vista contra los de Figma del producto
    (contenido.py); sin contenido guardado para el producto no hace nada."""
    completar_listas(estado)
    try:
        estado["contenido"] = contenido.validar(estado, opciones, obs.dir, hp.producto(opciones))
    except Exception as e:
        log.warning("No se pudo comparar el contenido con Figma: %s" % str(e).strip().split("\n")[0])


# --- analitica: el dataLayer de todo el recorrido ---------------------------
DIR_SPECS = os.path.join(_rutas._RAIZ, "analitica")
# Como observador_analitica: GTM reencola la cola al inicializar y el mismo
# push queda dos veces con milisegundos de diferencia.
VENTANA_DUPLICADO_S = 2.0


def juntar_eventos(driver, estado):
    """Suma lo que hay en el dataLayer a estado["datalayer"], sin repetir. Se
    llama en cada pantalla: el monitor guarda en sessionStorage, que es por
    origen, y lo que quede en una pagina de otro origen se pierde al volver."""
    vistos = estado.setdefault("datalayer", [])
    claves = estado.setdefault("claves_datalayer", set())
    for ev in datalayer.get_events(driver):
        clave = (ev.get("timestamp"), json.dumps(ev.get("payload"), sort_keys=True))
        if clave in claves:
            continue
        claves.add(clave)
        vistos.append(dict(ev, pantalla=pantalla_de(ev.get("url") or "", estado["opciones"])))


def _describir(p):
    return "%s / %s  producto=%s label=%s" % (
        p.get("eventName") or p.get("event"), p.get("seccion") or p.get("title") or "-",
        p.get("producto", "-"), p.get("label", "-"))


def revisar_analitica(obs, estado):
    """Cada evento del dataLayer contra los modelo_de_datos del repo. Las
    diferencias son WARN y no tocan el veredicto: los JSON van detras del Excel
    de analitica. Todo queda en analitica.json de la evidencia."""
    log.seccion("analitica")
    if DIR_SPECS not in sys.path:
        sys.path.insert(0, DIR_SPECS)
    import validar_eventos as ve
    specs = ve.cargar_specs(DIR_SPECS)
    filas, ultimo = [], {}
    for ev in estado.get("datalayer") or []:
        p = ev.get("payload")
        if es_ruido(p):
            continue
        texto, t = json.dumps(p, sort_keys=True), momento(ev.get("timestamp"))
        antes = ultimo.get(texto)
        ultimo[texto] = t
        fila = {"n": len(filas) + 1, "timestamp": ev.get("timestamp"), "pantalla": ev["pantalla"],
                "url": ev.get("url"), "payload": p,
                "duplicado": None not in (antes, t) and t - antes < VENTANA_DUPLICADO_S}
        if p.get("event") == "interactivo" and p.get("eventName"):
            nombre, entrada = ve.enrutar(p, specs)
            fila["spec"] = "%s :: %s" % (nombre, entrada.get("evento")) if entrada else None
            fila["errores"], fila["avisos"] = ve.validar(p, entrada) if entrada else ([], [])
        filas.append(fila)
    unicos = [f for f in filas if not f["duplicado"]]
    for f in unicos:
        desc = "#%d %s: %s" % (f["n"], f["pantalla"] or "-", _describir(f["payload"]))
        if "spec" not in f:
            log.info(desc + "  (no es event=interactivo)")
        elif f["spec"] is None:
            log.warning(desc + " -- sin spec en analitica/")
        elif f["errores"]:
            log.warning("%s -- %s  [%s]" % (desc, "; ".join(f["errores"]), f["spec"]))
        else:
            log.info("%s  [%s]" % (desc, f["spec"]))
    ruta = os.path.join(obs.dir, "analitica.json")
    with open(ruta, "w", encoding="utf-8") as fh:
        json.dump(filas, fh, ensure_ascii=False, indent=2)
    estado["analitica"] = {
        "eventos": len(unicos), "duplicados": len(filas) - len(unicos),
        "sin_spec": sum(1 for f in unicos if f.get("spec", "") is None),
        "con_diferencias": sum(1 for f in unicos if f.get("errores")), "archivo": ruta}
    log.info("%(eventos)d eventos (%(duplicados)d duplicados aparte), %(con_diferencias)d con "
             "diferencias contra los JSON y %(sin_spec)d sin spec -> %(archivo)s"
             % estado["analitica"])


def completar_listas(estado):
    """Las opciones de cada lista (solo se ven al abrirla) en su campo."""
    pantallas = estado.get("pantallas") or {}
    for tramos in pantallas.values():
        for tramo in tramos:
            for campo in tramo["vista"]["campos"]:
                if campo["tipo"] == "lista" and campo["etiqueta"] in estado.get("listas", {}):
                    campo["opciones"] = estado["listas"][campo["etiqueta"]]
    return pantallas


def armar_validador(obs, usuario, opciones, estado):
    rep = log.actual()
    ambiente = hp.ambiente_de(opciones)
    lineas, usados = [], set()
    for linea in rep.lineas:
        linea = dict(linea)
        ref = conocido(linea["mensaje"], ambiente) if linea["marca"] == "FAIL" else None
        if ref:
            linea.update(marca="CONOCIDO", conocido=ref)
            usados.add(ref)
        lineas.append(linea)
    # lo pendiente de despliegue en este ambiente que ya no salio
    for fila in CONOCIDOS:
        if len(fila) > 2 and ambiente in fila[2] and fila[1] not in usados:
            lineas.append({"marca": "INFO", "seccion": "conocidos", "ts": time.strftime(
                "%Y-%m-%dT%H:%M:%S"), "mensaje": "Ya no salio en %s (si llego a esa pantalla, "
                "quiza ya se desplego: quitar de CONOCIDOS): %s" % (ambiente, fila[1])})
    # las conocidas no cuentan como fallas del test
    rep.fallas = [f for f in rep.fallas if not conocido(f, ambiente)]
    conteo = Counter(linea["marca"] for linea in lineas)
    if estado.get("rechazo_motor") and not conteo["FAIL"]:
        # el front bien; la cedula no aprobo o quedo a revision de un asesor
        veredicto = "ZONA GRIS" if estado.get("zona_gris") else "RECHAZO DEL MOTOR"
    elif conteo["FAIL"] or not estado["cumplido"]:
        veredicto = "FALLA"
    else:
        veredicto = "PASA CON CONOCIDOS" if conteo["CONOCIDO"] else "PASA"
    fotos = sorted((f for f in os.listdir(obs.dir) if f.endswith(".png")),
                   key=lambda f: (f != "final.png", f))
    obs.validador = {
        "test": "e2e", "documento": usuario.documento, "nota": usuario.nota,
        "producto": hp.producto(opciones), "base": hp.base_de(opciones),
        "ambiente": ambiente, "back": url_check(opciones).split("/loans/")[0],
        "sesion": opciones.get("sesion") or "token", "hasta": meta(opciones),
        "llego_a": estado["camino"][-1] if estado["camino"] else None,
        "camino": estado["camino"], "caso": id_caso(obs),
        "caso_previo": (estado.get("caso_previo") or {}).get("idCaso"), "veredicto": veredicto,
        "conteo": dict(conteo), "duracion_s": round(rep.duracion()),
        "inicio": rep.lineas[0]["ts"] if rep.lineas else None, "fotos": fotos,
        "dispositivo": opciones.get("dispositivo"), "contenido": estado.get("contenido"),
        "escenario": opciones.get("escenario"), "campana": estado.get("campana"),
        "analitica": estado.get("analitica"),
        "lineas": lineas, "pantallas": completar_listas(estado),
    }


def imprimir_veredicto(v, directorio):
    print("\n=== Validador: %s  (%s%s %s, hasta %s, llego a %s%s)"
          % (v["veredicto"], v["producto"],
             " escenario %s" % v["escenario"] if v.get("escenario") else "", v["documento"],
             v["hasta"], v["llego_a"], ", caso %s" % v["caso"] if v["caso"] else ""))
    print("  %s" % "  ".join("%s %d" % (m, v["conteo"].get(m, 0))
                             for m in ("PASS", "FAIL", "CONOCIDO", "WARN")))
    for linea in v["lineas"]:
        if linea["marca"] in ("FAIL", "CONOCIDO"):
            print("  [%s] %s: %s%s" % (linea["marca"], linea["seccion"], linea["mensaje"],
                                       "  <- %s" % linea["conocido"] if linea.get("conocido") else ""))
    c = v.get("contenido")
    if c:
        print("  Contenido vs Figma (%s): %d iguales, %d variables, %d difieren, %d faltan, "
              "%d sobran -> %s" % (c["vista"], c["iguales"], c["variables"], c["difieren"],
                                   c["faltan"], c["sobran"], c["reporte"]))
    print("  Reporte: %s" % os.path.join(directorio, "reporte.html"))


def usuarios_para(opciones):
    """--escenario sin --documento: una cedula por escenario (escenarios_cupo)."""
    nombre = opciones.get("escenario")
    if not nombre:
        return None
    return esc.usuarios_para(esc.ORDEN if nombre == "todos" else (nombre,))


def run(driver, usuario, opciones):
    # el telefono emulado va en el Driver, no en las opciones: contenido.py lo
    # necesita para comparar contra el Figma mobile
    opciones = dict(opciones, dispositivo=getattr(driver, "dispositivo", None) or opciones.get("dispositivo"),
                    escenario=getattr(usuario, "escenario", None) or opciones.get("escenario"))
    if opciones["escenario"] == "todos":
        opciones["escenario"] = None
    estado = {"camino": [], "cumplido": False, "revisados": set(), "opciones": opciones}
    DATOS.clear()
    INGRESOS.update({k: tuple(opciones[k].split("/", 1)) for k in ("principal", "adicional")
                     if opciones.get(k)})
    DATOS.update(ingreso=opciones.get("salario"), valor=opciones.get("valor"),
                 plazo=opciones.get("plazo"))
    capturado = {}

    def pasos(obs):
        capturado["obs"] = obs
        try:
            recorrer(driver, obs, usuario, opciones, estado)
        except Exception as e:
            log.fail("Excepcion en %s: %s" % (log.actual().seccion or "inicio",
                                              str(e).strip().split("\n")[0]))
        finally:
            juntar_eventos(driver, estado)
            try:
                driver.page.screenshot(path=os.path.join(obs.dir, "final.png"), full_page=True)
            except Exception:
                pass
        if opciones.get("dejar_abierto"):
            mantener_abierto(driver, obs, opciones)
            juntar_eventos(driver, estado)

    def al_parar(obs):
        try:
            with open(os.path.join(obs.dir, "red_completa.jsonl"), "w", encoding="utf-8") as fh:
                for item in red:
                    fh.write(json.dumps(item, ensure_ascii=False) + "\n")
        except Exception as e:
            log.warning("No se pudo escribir red_completa.jsonl: %s" % e)
        validar_servicios(obs, estado)
        try:
            revisar_analitica(obs, estado)
        except Exception as e:
            log.warning("No se pudo revisar la analitica: %s" % str(e).strip().split("\n")[0])
        escenario = opciones.get("escenario")
        if escenario:
            try:
                esc.revisar(escenario, obs, estado)
            except Exception as e:
                log.fail("Excepcion al revisar el escenario: %s" % str(e).strip().split("\n")[0])
            # solo el caso que creo esta corrida (validate), nunca uno previo
            creado = id_caso(obs) if any(
                "/request/validate" in r["url"] for p in obs.pasos for r in p["requests"]) else None
            if opciones.get("dejar_caso"):
                log.seccion("cierre")
                log.info("--dejar-caso: el caso %s queda abierto" % (creado or "-"))
            else:
                esc.cerrar_caso(creado)
        comparar_contenido(obs, opciones, estado)
        armar_validador(obs, usuario, opciones, estado)

    datalayer.install(driver)       # antes del Onboarding: todo el dataLayer del recorrido
    red = []
    grabar_red_completa(driver, red)
    hp.capturar(driver, usuario, opciones, "e2e", pasos, al_parar)
    obs = capturado.get("obs")
    v = getattr(obs, "validador", None)
    if v:
        imprimir_veredicto(v, obs.dir)
        FILAS.append(dict({k: v[k] for k in ("documento", "veredicto", "llego_a", "caso", "conteo",
                                             "escenario")},
                          reporte=os.path.join(obs.dir, "reporte.html")))


def al_terminar(_opciones):
    if len(FILAS) < 2 and not esc.SIN_DATA and not any(f.get("escenario") for f in FILAS):
        return
    print("\n=== Validador por %s" % ("escenario" if any(f.get("escenario") for f in FILAS)
                                     or esc.SIN_DATA else "cedula"))
    for f in FILAS:
        print("  %-13s %-14s %-20s llego a %-24s %s  %s"
              % (f.get("escenario") or "-", f["documento"], f["veredicto"], f["llego_a"],
                 f["caso"] or "-", f["reporte"]))
    for nombre, motivo in esc.SIN_DATA:
        print("  %-13s %-14s %-20s %s" % (nombre, "-", "SIN DATA", motivo))
