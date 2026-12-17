"""Limites de valor y plazo del simulador de Consumo con el modo mock (CON-05).

Lleva el subproducto de --slug por el E2E con mock (mock-e2e-consumo) hasta
"¿Cuánto necesitas y en cuántas cuotas?" y ahi, antes del calculo normal,
prueba los limites:
  - si el Valor solicitado se deja editar (en Compra de Cartera no deberia:
    es la suma de las obligaciones);
  - plazos fuera de rango: el minimo - 1 y el maximo + 1 del escenario del
    mock, y los del Figma del producto;
  - valores fuera de rango, si el campo se deja editar.
Por cada caso anota la ayuda o el error bajo el campo, si "Calcular credito"
queda habilitado, si llama quota-simulation y si pinta el resultado; deja un
pantallazo limites_NN_*.png y limites.json en la carpeta de evidencia.

  python -m colsubsidio_flow mock-limites-consumo --documento CC:91156652 --slug compra-de-cartera --headless
  ... --mock-limites 1750905,26263575,6,72     (limites del Figma de Compra de Cartera con libranza)

Los limites del front salen del escenario del mock (consumer.limits); sin
--mock-limites son los del preset (Compra de Cartera: 1.000.000 a
100.000.000 y 12 a 84 meses). Despues de la sonda deja el plazo valido y
sigue hasta personalizacion-oferta.
"""
import contextlib
import json
import os
import re
import time

from .. import mock
from ..core import reporte as log
from . import e2e_test as e2e
from . import hasta_politicas_test as hp
from . import mock_e2e_test as base

NOMBRE = "Limites del simulador de Consumo con mock"
TEST_ID = "mock-limites-consumo"
AUTORES = "Santiago Correa"
CATEGORIAS = ("MOCK",)
DATA_PROVIDER = "e2e"
URL = hp.URL
MANEJA_HASTA_LOGIN = True
MANEJA_DEJAR_ABIERTO = True

SIMULADOR = re.compile(r"Cu[aá]nto necesitas y en cu[aá]ntas cuotas", re.I)
FUERA_DE_RANGO = re.compile(r"dentro del rango|fuera de(l)? rango|no (es|est[aá]) permitido|"
                            r"m[ií]nimo.*m[aá]ximo.*(debe|ingresa)", re.I)
RESULTADO = re.compile(r"Cuota mensual aproximada", re.I)
PLAZO_VALIDO = "36"
ESPERA_CALCULO_S = 15
SMMLV_2026 = 1750905
# Lo que dice la nota "Limites de valor y plazo" del Figma de cada producto.
FIGMA = {
    "compra-de-cartera": {
        "plazos": [(5, "Figma: menos de 6"), (61, "Figma: mas de 60 sin libranza"),
                   (73, "Figma: mas de 72 con libranza")],
        "valores": [(SMMLV_2026 - 1, "Figma: menos de 1 SMMLV"),
                    (15 * SMMLV_2026 + 1, "Figma: mas de 15 SMMLV")],
        "valor_editable": False,
        # sin mock (QA) son la referencia; sin libranza el plazo maximo es 60
        "limites": {"valorMinimo": SMMLV_2026, "valorMaximo": 15 * SMMLV_2026,
                    "plazoMinimo": 6, "plazoMaximo": 72},
        "plazo_sin_libranza": 60,
    },
    "mujeres": {
        "plazos": [(5, "Figma: menos de 6"), (37, "Figma: mas de 36")],
        "valores": [(round(0.5 * SMMLV_2026) - 1, "Figma: menos de 0,5 SMMLV"),
                    (round(3.5 * SMMLV_2026) + 1, "Figma: mas de 3,5 SMMLV")],
        "valor_editable": True,
        "limites": {"valorMinimo": round(0.5 * SMMLV_2026), "valorMaximo": round(3.5 * SMMLV_2026),
                    "plazoMinimo": 6, "plazoMaximo": 36},
    },
}
# Figma 7.0: bajo el plazo, «Minimo [6 meses] - Maximo [72 meses]»
AYUDA_PLAZO = re.compile(r"M[ií]nimo.*M[aá]ximo", re.I)
FIGMA["libre-inversion"] = FIGMA["mujeres"]       # hereda los limites de Mujeres

# Campos visibles con su etiqueta, ayuda y estado; marca cada input con
# data-sonda para ubicarlo despues desde Playwright.
JS_CAMPOS = """() => {
  const out = [];
  const visibles = [...document.querySelectorAll('input')].filter(i => i.offsetParent
    && !['checkbox', 'radio', 'hidden'].includes(i.type));
  for (const i of visibles) {
    let etiqueta = '', caja = i.closest('.MuiFormControl-root') || i.parentElement;
    if (i.id) {
      const l = document.querySelector('label[for="' + CSS.escape(i.id) + '"]');
      if (l) etiqueta = l.innerText;
    }
    for (let n = 0, el = i.parentElement; !etiqueta && el && n < 5; n++, el = el.parentElement) {
      const l = el.querySelector('label');
      if (l) { etiqueta = l.innerText; caja = el; }
    }
    const desc = (i.getAttribute('aria-describedby') || '').split(/\\s+/).filter(Boolean)
      .map(id => document.getElementById(id)).filter(Boolean).map(e => e.innerText.trim());
    const ayudas = desc.length ? desc
      : [...(caja ? caja.querySelectorAll('p') : [])].map(p => p.innerText.trim()).filter(Boolean);
    out.push({etiqueta: etiqueta.trim(), valor: i.value, soloLectura: i.readOnly,
              deshabilitado: i.disabled, invalido: i.getAttribute('aria-invalid') === 'true',
              ayuda: ayudas.join(' | ')});
    i.setAttribute('data-sonda', String(out.length - 1));
  }
  return out;
}"""


def necesita_clave(opciones):
    return base.necesita_clave(opciones)


def url_inicial(opciones):
    return base.url_inicial(opciones)


def campos(page):
    return page.evaluate(JS_CAMPOS)


def indice(lista, patron):
    for i, c in enumerate(lista):
        if re.search(patron, c["etiqueta"], re.I):
            return i
    return None


def campo(page, patron):
    """(indice, datos) del campo cuya etiqueta cumple el patron, recien leido."""
    lista = campos(page)
    i = indice(lista, patron)
    return (i, lista[i]) if i is not None else (None, None)


def foto(page, carpeta, n, nombre):
    ruta = os.path.join(carpeta, "limites_%02d_%s.png" % (n, re.sub(r"[^a-z0-9]+", "_", nombre.lower())))
    try:
        page.screenshot(path=ruta, full_page=True)
        return os.path.basename(ruta)
    except Exception as e:
        log.warning("No se pudo tomar el pantallazo %s: %s" % (ruta, e))
        return None


def poner(page, patron, valor):
    i, _ = campo(page, patron)
    if i is None:
        raise RuntimeError("no se encontro el campo /%s/" % patron)
    loc = page.locator('[data-sonda="%d"]' % i)
    loc.fill(str(valor), timeout=5000)
    loc.press("Tab")


def probar(driver, obs, carpeta, n, patron, nombre_campo, valor, nota, fuera, llamadas):
    """Pone el valor, intenta calcular y anota lo que hace el front."""
    page = driver.page
    caso = {"n": n, "campo": nombre_campo, "valor": valor, "nota": nota, "fuera_de_limites": fuera}
    try:
        poner(page, patron, valor)
    except Exception as e:
        caso["error"] = "no se pudo escribir: %s" % str(e).strip().split("\n")[0]
        log.warning("%s %s (%s): %s" % (nombre_campo, valor, nota, caso["error"]))
        return caso
    hp.esperar(driver, obs, 0.8)
    _, antes = campo(page, patron)
    boton = page.locator("button:visible", has_text=e2e.CALCULAR)
    habilitado = bool(boton.count()) and boton.first.is_enabled()
    previas = len(llamadas)
    if habilitado:
        boton.first.click()
        hp.esperar(driver, obs, 1)
        fin = time.time() + ESPERA_CALCULO_S
        while time.time() < fin and e2e.CALCULANDO.search(hp.texto_pantalla(driver)):
            hp.esperar(driver, obs, 0.5)
        hp.esperar(driver, obs, 0.8)
    _, despues = campo(page, patron)
    despues = despues or antes or {}
    texto = hp.texto_pantalla(driver)
    llamo = len(llamadas) > previas
    marcado = bool(despues.get("invalido")) or bool(FUERA_DE_RANGO.search(despues.get("ayuda") or ""))
    caso.update(valor_en_campo=despues.get("valor"), ayuda=despues.get("ayuda"),
                marcado_invalido=bool(despues.get("invalido")), calcular_habilitado=habilitado,
                llamo_quota_simulation=llamo, resultado_visible=bool(RESULTADO.search(texto)),
                foto=foto(page, carpeta, n, "%s_%s" % (nombre_campo, valor)))
    detalle = ("campo «%s», ayuda «%s», Calcular %s, quota-simulation %s"
               % (despues.get("valor"), despues.get("ayuda") or "-",
                  "habilitado" if habilitado else "deshabilitado", "llamado" if llamo else "no llamado"))
    if fuera:
        e2e.check(marcado and not llamo, "%s %s (%s): el front lo marca fuera de rango y no calcula"
                  % (nombre_campo, valor, nota), detalle)
    else:
        log.info("%s %s (%s) esta dentro de los limites del escenario: %s"
                 % (nombre_campo, valor, nota, detalle))
    return caso


def buscar(obj, clave):
    """Primer valor de la clave en un JSON anidado."""
    if isinstance(obj, dict):
        if clave in obj:
            return obj[clave]
        obj = list(obj.values())
    if isinstance(obj, list):
        for v in obj:
            r = buscar(v, clave)
            if r is not None:
                return r
    return None


def datos_check(obs):
    """Lo que trajo la ultima respuesta de /request/check: de ahi saca el
    front la modalidad, las empresas y los limites (parametrosCalculo)."""
    out = {}
    for paso in list(obs.pasos):
        for r in paso.get("requests") or []:
            if "/request/check" not in (r.get("url") or "") or not r.get("response_body"):
                continue
            try:
                cuerpo = json.loads(r["response_body"])
            except Exception:
                continue
            out = {"status": r.get("status"), "pasoPendiente": buscar(cuerpo, "pasoPendiente"),
                   "modalidad": buscar(cuerpo, "modalidad"),
                   "parametrosCalculo": buscar(cuerpo, "parametrosCalculo"),
                   "datosAdicionales": buscar(cuerpo, "datosAdicionales")}
    return out


def sondear(driver, obs, opciones):
    page = driver.page
    carpeta = obs.dir
    slug = opciones.get("slug")
    figma = FIGMA.get(slug, {})
    log.seccion("limites")
    esc = mock.escenario(page) or {}
    consumo = esc.get("consumer") or {}
    lim = consumo.get("limits") or {}
    check = datos_check(obs)
    modalidad = consumo.get("modalidad") or check.get("modalidad")
    cookies = {c["name"]: c["value"][:600] for c in page.context.cookies()
               if re.search(r"calc|param|limit|consumer", c["name"], re.I)}
    if lim:
        origen = "escenario del mock"
    else:
        # sin mock (QA): la referencia es la nota del Figma
        origen = "Figma (sin mock)"
        lim = dict(figma.get("limites") or {})
        if figma.get("plazo_sin_libranza") and re.search(r"\bNO\b", str(modalidad or ""), re.I):
            lim["plazoMaximo"] = figma["plazo_sin_libranza"]
        pc = check.get("parametrosCalculo")
        if pc:
            log.info("/request/check trae parametrosCalculo: %s" % json.dumps(pc, ensure_ascii=False))
        else:
            log.warning("/request/check no trae parametrosCalculo (los limites del simulador); "
                        "datosAdicionales: %s" % json.dumps(check.get("datosAdicionales"),
                                                            ensure_ascii=False)[:400])
        log.info("Cookies del front con limites o datos de Consumo: %s" % (", ".join(cookies) or "ninguna"))
    log.info("Limites de referencia (%s): valor %s a %s, plazo %s a %s meses; modalidad %s"
             % (origen, lim.get("valorMinimo"), lim.get("valorMaximo"), lim.get("plazoMinimo"),
                lim.get("plazoMaximo"), modalidad))
    resultado = {"producto": slug, "origen_limites": origen, "limites_referencia": lim,
                 "modalidad": modalidad, "request_check": check, "cookies": cookies,
                 "campos_iniciales": campos(page), "casos": [],
                 "foto_inicial": foto(page, carpeta, 0, "inicial")}
    llamadas = []

    def oyente(req):
        if "quota-simulation" in req.url:
            llamadas.append(req.url)

    page.on("request", oyente)
    try:
        iv, valor = campo(page, r"valor solicitado")
        ip, plazo = campo(page, r"plazo")
        if valor is None or plazo is None:
            log.fail("No se encontraron los campos del simulador: %s"
                     % [c["etiqueta"] for c in resultado["campos_iniciales"]])
            return resultado
        editable = not valor["soloLectura"] and not valor["deshabilitado"]
        resultado["valor_editable"] = editable
        log.info("Ayudas: valor «%s»; plazo «%s»" % (valor["ayuda"] or "-", plazo["ayuda"] or "-"))
        if figma:
            e2e.check(bool(AYUDA_PLAZO.search(plazo["ayuda"] or "")),
                      "%s: la ayuda del plazo muestra el minimo y el maximo (Figma 7.0: «Minimo "
                      "[6 meses] - Maximo [%s meses]»)" % (slug, lim.get("plazoMaximo")),
                      "ayuda «%s»" % (plazo["ayuda"] or "-"))
        if figma and not figma["valor_editable"]:
            e2e.check(not editable, "%s: el Valor solicitado no se deja editar (es la suma de las "
                      "obligaciones)" % slug, "valor «%s», readOnly %s, disabled %s"
                      % (valor["valor"], valor["soloLectura"], valor["deshabilitado"]))
        n = 1
        pmin, pmax = lim.get("plazoMinimo"), lim.get("plazoMaximo")
        plazos = []
        if pmin:
            plazos.append((pmin - 1, "minimo del escenario - 1"))
        if pmax:
            plazos.append((pmax + 1, "maximo del escenario + 1"))
        plazos += [p for p in figma.get("plazos", []) if p[0] not in [x[0] for x in plazos]]
        for v, nota in plazos:
            fuera = bool((pmin and v < pmin) or (pmax and v > pmax))
            resultado["casos"].append(probar(driver, obs, carpeta, n, r"plazo", "plazo", v, nota,
                                             fuera, llamadas))
            n += 1
        poner(page, r"plazo", PLAZO_VALIDO)
        hp.esperar(driver, obs, 0.5)
        if editable:
            vmin, vmax = lim.get("valorMinimo"), lim.get("valorMaximo")
            valores = []
            if vmin:
                valores.append((vmin - 1, "minimo del escenario - 1"))
            if vmax:
                valores.append((vmax + 1, "maximo del escenario + 1"))
            valores += [x for x in figma.get("valores", []) if x[0] not in [y[0] for y in valores]]
            for v, nota in valores:
                fuera = bool((vmin and v < vmin) or (vmax and v > vmax))
                resultado["casos"].append(probar(driver, obs, carpeta, n, r"valor solicitado",
                                                 "valor", v, nota, fuera, llamadas))
                n += 1
            poner(page, r"valor solicitado", re.sub(r"\D", "", valor["valor"]) or "5000000")
        else:
            # aunque el campo diga solo lectura, se intenta escribir: si cambia es un hallazgo
            caso = probar(driver, obs, carpeta, n, r"valor solicitado", "valor", 99999999999,
                          "intento de editar un campo de solo lectura", False, llamadas)
            resultado["casos"].append(caso)
            cambio = re.sub(r"\D", "", caso.get("valor_en_campo") or "") not in (
                "", re.sub(r"\D", "", valor["valor"]))
            e2e.check(not cambio, "%s: el Valor solicitado no cambia al intentar escribir" % slug,
                      "quedo «%s»" % caso.get("valor_en_campo"))
        poner(page, r"plazo", PLAZO_VALIDO)
        hp.esperar(driver, obs, 0.5)
    finally:
        try:
            page.remove_listener("request", oyente)
        except Exception:
            pass
        with open(os.path.join(carpeta, "limites.json"), "w", encoding="utf-8") as f:
            json.dump(resultado, f, ensure_ascii=False, indent=2)
        log.info("Resultado de la sonda: %s" % os.path.join(carpeta, "limites.json"))
    return resultado


@contextlib.contextmanager
def sonda(opciones):
    """Antes del primer 'Calcular credito' en el simulador, corre la sonda."""
    original = e2e.calcular_credito
    hecho = {"listo": False}

    def calcular_credito(drv, obs, estado):
        if not hecho["listo"] and SIMULADOR.search(hp.texto_pantalla(drv)):
            hecho["listo"] = True
            try:
                sondear(drv, obs, opciones)
            except Exception as e:
                log.fail("Excepcion en la sonda de limites: %s" % str(e).strip().split("\n")[0])
        return original(drv, obs, estado)

    e2e.calcular_credito = calcular_credito
    try:
        yield hecho
    finally:
        e2e.calcular_credito = original
        if not hecho["listo"]:
            log.fail("No se llego al simulador (¿Cuánto necesitas y en cuántas cuotas?)")


def run(driver, usuario, opciones):
    opciones = dict(opciones, hasta=opciones.get("hasta") or "personalizacion-oferta")
    base.correr(driver, usuario, opciones, consumo=True, parches_extra=lambda: sonda(opciones))


def al_terminar(opciones):
    base.al_terminar(opciones)
