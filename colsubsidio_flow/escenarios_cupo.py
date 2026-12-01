"""Escenarios del E2E de Cupo de Credito en QA (dev.colsubsidio.com, back
platform-test-*): originacion, preaprobado, en firme, aumento y reactivacion.

  python -m colsubsidio_flow e2e --escenario preaprobado --rapido --headless
  python -m colsubsidio_flow e2e --escenario todos --rapido --headless
  python -m colsubsidio_flow e2e --escenario en-firme --documento CC:123 --rapido --headless

Todos usan el mismo recorrido de tests/e2e_test.py (sesion por token,
observador, llenador, socket, biometria por API, reporte). Con --escenario el
E2E entra por Cupo, en QA (--ambiente cert) y hasta fin, salvo que se diga otra
cosa. El escenario agrega:

  cedula      con --documento, esa. Si no, la primera que cumpla en vivo: SAP,
              ASCARD con la novedad del escenario, SIIF, SAP interna con
              tarjeta multiservicio y sin casos que bloqueen (prevalidar_qa),
              y una campana que sirva al escenario. Se prueban primero las del
              grupo e2e_cupo de cedulas.json (esperado.escenario) y luego las
              del banco (usuarios.py). Novedades: solo las cedulas autorizadas
              (etiqueta novedades-autorizada del banco).
  preparacion preaprobado y en firme crean la campana de Cupo si la cedula no
              tiene ninguna (internal v1, subproducto 54, vigente al 31/12,
              2.200.000) y la anotan en el grupo e2e_cupo para reusarla.
  revisiones  seccion "escenario" del reporte, sobre lo capturado: novedad de
              ASCARD, validate (tipoSolicitud, informacionCampanas), modales,
              request-data (codigoCampana, si pidio ingresos) y la oferta
              (novedad, vigencia y monto frente a la campana).
  cierre      cancela el caso al terminar (cancel-request y, si no se puede,
              abortar en Admin de Bizagi) para que la cedula se pueda volver a
              usar; --dejar-caso lo deja abierto.

Sin cedula que cumpla, el escenario sale SIN DATA en el resumen y no corre.
"""
import json
import re

from . import _rutas  # noqa: F401
from .core import reporte as log
from .data import data_provider as dp

GRUPO = "e2e_cupo"
MAX_CANDIDATAS = 8          # por escenario, para acotar el tiempo de busqueda

ESCENARIOS = {
    "originacion": {"novedad": 1, "gestion": None,
                    "texto": "Cupo nuevo sin campana: pide ingresos y la oferta viene sin vigencia"},
    "preaprobado": {"novedad": 1, "gestion": 1,
                    "texto": "Cupo nuevo con campana preaprobada (gestion documental 1)"},
    "en-firme": {"novedad": 1, "gestion": 2,
                 "texto": "Cupo nuevo con oferta en firme (gestion documental 2): no pide ingresos"},
    "aumento": {"novedad": 2, "gestion": None,
                "texto": "Novedad de aumento (ASCARD tipoSolicitud 2)"},
    "reactivacion": {"novedad": 3, "gestion": None,
                     "texto": "Novedad de reactivacion (ASCARD tipoSolicitud 3): no pide ingresos"},
}
ORDEN = tuple(ESCENARIOS)
NOVEDAD_TEXTO = {1: "originacion", 2: "aumento", 3: "reactivacion"}
SIN_DATA = []               # (escenario, motivo) de esta corrida, para el resumen

CAMPANA_BASE = {"SUBPRODUCTO": 54, "TIPO_CAMPANA": 2, "VERSION": 1,
                "FECHA_VIGENCIA": "20261231", "LIBRANZA_SN": "N", "MONTO": 2200000,
                "CUOTA": 0, "PLAZO": 0, "PLAN_DE_INTERES": 0, "TASA": 0,
                "CODIGO_DE_GARANTIA": 0, "ESTADO_DE_CAMPANA": 1}
NOMBRE_CAMPANA = {1: "Preaprobado cupo prueba QA", 2: "En firme cupo prueba QA"}
# El back NO clasifica por GESTION_DOCUMENTAL sino por CODIGO_CAMPANA
# (CampaignOfferPolicy.classify: codigo >= approvedMinCampaignCode de Param
# Store -> en firme; si no, preaprobado) y el GET solo devuelve las en firme si
# hay alguna. El front lee la gestion. Por eso codigo y gestion tienen que
# cuadrar: 409 es el de "Estrategia cupo 202609 Preaprobado"; 790/797 son los
# de en firme de la data de Consumo. El umbral real no se ve en el repo: 700 es
# una cota que separa los codigos conocidos.
CODIGO_CAMPANA = {1: 409, 2: 790}
UMBRAL_FIRME = 700


# -- utilidades
def _json(texto):
    if isinstance(texto, (dict, list)):
        return texto
    try:
        return json.loads(texto or "")
    except (TypeError, ValueError):
        return None


def _check(ok, nombre, detalle=""):
    (log.pass_ if ok else log.fail)(nombre + (" -- " + detalle if detalle else ""))
    return ok


def _requests(obs, fragmento, metodo=None):
    return [r for p in obs.pasos for r in p["requests"]
            if fragmento in r["url"] and r.get("status")
            and (metodo is None or r.get("metodo") == metodo)]


def _ultimo(obs, fragmento, campo, metodo=None):
    """El campo ('request_body' o 'response_body') del ultimo request a ese
    endpoint, como dict; None si no hubo."""
    regs = _requests(obs, fragmento, metodo)
    return _json(regs[-1].get(campo)) if regs else None


def _va():
    import usuarios
    return usuarios, usuarios.preparar()


# -- campanas (servicio internal v1 de QA)
def campanas(tipo, numero):
    usuarios, va = _va()
    doc = {"CC": "1", "CE": "2"}[tipo]
    status, cuerpo = usuarios._pedir(
        va, "GET", va.BASE_INT + "/loans/eligibility/internal/v1/campaigns/%s/%s" % (doc, numero),
        headers={"x-api-key": va.API_KEY_ELIGIBILITY})
    if status == 404:
        return []
    if status != 200:
        raise RuntimeError("GET campaigns %s: %s" % (status, str(cuerpo)[:150]))
    return (cuerpo or {}).get("campanas") or []


def crear_campana(tipo, numero, gestion):
    usuarios, va = _va()
    body = {"CAMPANAS": [dict(CAMPANA_BASE, TIPO_ID={"CC": 1, "CE": 2}[tipo], DOCUMENTO=numero,
                              CODIGO_CAMPANA=CODIGO_CAMPANA[gestion],
                              NOMBRE_CAMPANA=NOMBRE_CAMPANA[gestion], GESTION_DOCUMENTAL=gestion)]}
    status, cuerpo = usuarios._pedir(
        va, "POST", va.BASE_INT + "/loans/eligibility/internal/v1/campaigns",
        headers={"x-api-key": va.API_KEY_ELIGIBILITY}, body=body)
    return status, cuerpo


def gestion_por_codigo(campana):
    """La gestion que le da el back a la campana segun su codigo."""
    try:
        return 2 if int(campana.get("CODIGO_CAMPANA")) >= UMBRAL_FIRME else 1
    except (TypeError, ValueError):
        return None


def campana_sirve(nombre, lista):
    """(sirve, crear, motivo). El front toma campanas[0] sin mirar el tipo,
    asi que la primera es la que cuenta."""
    gestion = ESCENARIOS[nombre]["gestion"]
    if not lista:
        return True, bool(gestion), ""
    primera = lista[0]
    if not gestion:
        return False, False, "tiene campana (%s, gestion %s): el front la usaria" % (
            primera.get("NOMBRE_CAMPANA"), primera.get("GESTION_DOCUMENTAL"))
    if primera.get("TIPO_CAMPANA") != 2:
        return False, False, "su primera campana es de Consumo (%s)" % primera.get("NOMBRE_CAMPANA")
    if primera.get("GESTION_DOCUMENTAL") == gestion and gestion_por_codigo(primera) == gestion:
        return True, False, ""
    if gestion == 2 and gestion_por_codigo(primera) == 1:
        # solo hay preaprobadas: una en firme (codigo >= umbral) pasa adelante en el GET
        return True, True, ""
    return False, False, "su campana de Cupo (codigo %s, gestion %s) no es de %s" % (
        primera.get("CODIGO_CAMPANA"), primera.get("GESTION_DOCUMENTAL"), nombre)


# -- eleccion de la cedula
def candidatas(nombre, excluir=()):
    """(tipo, numero) en orden: grupo e2e_cupo, luego el banco."""
    vistas, salida = set(excluir), []

    def sumar(tipo, numero):
        clave = (tipo, str(numero))
        if clave not in vistas:
            vistas.add(clave)
            salida.append(clave)

    try:
        for u in dp.grupo(GRUPO):
            if (u.esperado or {}).get("escenario") == nombre:
                sumar(u.tipo, u.numero)
    except KeyError:
        pass
    import usuarios
    banco = usuarios.leer()
    if ESCENARIOS[nombre]["novedad"] == 1:
        for u in banco:
            etiquetas = {usuarios._norm(t) for t in u.get("etiquetas") or []}
            if "novedades-autorizada" in etiquetas:
                continue
            if usuarios.coincide(u, pasa_todas=usuarios.VALIDACIONES_BASE,
                                 novedad="originacion", libres=True):
                sumar(u.get("tipo") or "CC", str(u.get("usuario")).strip())
    else:
        for u in banco:
            if usuarios.coincide(u, etiqueta="novedades-autorizada"):
                sumar(u.get("tipo") or "CC", str(u.get("usuario")).strip())
    return salida


def revisar_cedula(bz, nombre, tipo, numero):
    """(sirve, motivo, crear_campana) en vivo."""
    import prevalidar_qa
    esc = ESCENARIOS[nombre]
    detalle = {}
    motivos, _partes = prevalidar_qa.revisar(bz, tipo, numero, "cupo", detalle)
    if motivos:
        return False, "; ".join(motivos), False
    if detalle.get("novedad") != esc["novedad"]:
        return False, "ASCARD da %s, no %s" % (
            NOVEDAD_TEXTO.get(detalle.get("novedad"), detalle.get("novedad")),
            NOVEDAD_TEXTO[esc["novedad"]]), False
    sirve, crear, motivo = campana_sirve(nombre, campanas(tipo, numero))
    return sirve, motivo, crear


def elegir(nombre, excluir=()):
    """La primera cedula que sirve al escenario, o None (queda en SIN_DATA)."""
    import bizagi_api
    bz = bizagi_api.Bizagi()
    bz.asegurar()
    lista = candidatas(nombre, excluir)[:MAX_CANDIDATAS]
    print("\n[escenario %s] %d candidata(s)" % (nombre, len(lista)), flush=True)
    for tipo, numero in lista:
        try:
            sirve, motivo, crear = revisar_cedula(bz, nombre, tipo, numero)
        except Exception as e:
            sirve, motivo, crear = False, "error: %s" % str(e).strip().split("\n")[0], False
        print("  %s %-11s %s" % (tipo, numero, "SIRVE" + (" (se le crea la campana)" if crear else "")
                                 if sirve else "no: " + motivo), flush=True)
        if sirve:
            u = dp.Usuario(tipo, numero, "escenario %s" % nombre)
            u.escenario = nombre
            return u
    SIN_DATA.append((nombre, "ninguna de %d candidata(s) cumple" % len(lista) if lista
                     else "sin candidatas en el banco"))
    print("  -> SIN DATA", flush=True)
    return None


def usuarios_para(nombres):
    """Una cedula por escenario, sin repetir; los que no tienen, a SIN_DATA."""
    usados, salida = [], []
    for nombre in nombres:
        u = elegir(nombre, usados)
        if u:
            usados.append((u.tipo, u.numero))
            salida.append(u)
    return salida


# -- dentro del reporte
def preparar(nombre, usuario, estado):
    """Seccion 'escenario' al inicio: comprueba la campana y, si hace falta,
    la crea. False si la cedula no sirve al escenario."""
    esc = ESCENARIOS[nombre]
    log.seccion("escenario")
    log.info("Escenario %s: %s" % (nombre, esc["texto"]))
    try:
        lista = campanas(usuario.tipo, usuario.numero)
    except Exception as e:
        log.fail("No se pudo consultar la campana: %s" % e)
        return False
    sirve, crear, motivo = campana_sirve(nombre, lista)
    if not sirve:
        log.fail("La cedula no sirve al escenario %s: %s" % (nombre, motivo))
        return False
    if crear:
        status, cuerpo = crear_campana(usuario.tipo, usuario.numero, esc["gestion"])
        if not _check(status == 201, "Campana de Cupo creada (gestion %s, codigo %s)" % (
                esc["gestion"], CODIGO_CAMPANA[esc["gestion"]]),
                "%s %s" % (status, json.dumps(cuerpo, ensure_ascii=False)[:200])):
            return False
        grupo = "APROBADOS_EN_FIRME" if esc["gestion"] == 2 else "PREAPROBADOS"
        _check(((cuerpo or {}).get(grupo) or {}).get("CUPO_CREDITO") == 1,
               "El servicio la clasifica como %s" % grupo, json.dumps(cuerpo, ensure_ascii=False))
        lista = campanas(usuario.tipo, usuario.numero)
        if not lista or not campana_sirve(nombre, lista)[0] or campana_sirve(nombre, lista)[1]:
            log.fail("Tras crearla, el GET no devuelve primero una campana de %s: %s" % (
                nombre, json.dumps(lista[:1], ensure_ascii=False)[:300]))
            return False
        try:
            dp.agregar(GRUPO, usuario.tipo, usuario.numero,
                       "campana de Cupo gestion %s creada por el E2E de escenarios" % esc["gestion"],
                       {"escenario": nombre})
        except Exception:
            pass
    estado["campana"] = lista[0] if lista else None
    if estado["campana"]:
        c = estado["campana"]
        log.info("Campana: %s, gestion %s, monto %s, vigente hasta %s" % (
            c.get("NOMBRE_CAMPANA"), c.get("GESTION_DOCUMENTAL"), c.get("MONTO"),
            c.get("FECHA_VIGENCIA")))
    return True


def revisar(nombre, obs, estado):
    """Lo propio del escenario, sobre lo capturado. Lo que no se alcanzo a
    capturar (el flujo se detuvo antes) se anota como INFO, no como FAIL: ese
    FAIL ya lo puso el recorrido."""
    esc = ESCENARIOS[nombre]
    novedad, gestion = esc["novedad"], esc["gestion"]
    campana = estado.get("campana") or {}
    log.seccion("escenario")

    ascard = _ultimo(obs, "/card-validations", "response_body") or {}
    ts = ((ascard.get("resultadoValidacion") or {}).get("tipoSolicitud"))
    _check(str(ts) == str(novedad), "ASCARD da la novedad del escenario (%s)" % NOVEDAD_TEXTO[novedad],
           "tipoSolicitud %s" % ts)

    validate = _ultimo(obs, "/request/validate", "request_body", "POST")
    if validate is None:
        log.info("No se llego a validate: no se revisan validate, modales, request-data ni oferta")
        return
    _check(str(validate.get("tipoSolicitud")) == str(novedad),
           "validate manda tipoSolicitud %s" % novedad, "manda %s" % validate.get("tipoSolicitud"))
    info = validate.get("informacionCampanas") or {}
    if gestion:
        _check(str(info.get("gestionDocumental")) == str(gestion),
               "validate manda la campana con gestionDocumental %s" % gestion, json.dumps(info))
        if campana.get("MONTO"):
            _check(str(info.get("monto")) == str(int(campana["MONTO"])),
                   "validate manda el monto de la campana", "%s vs %s" % (info.get("monto"),
                                                                          campana["MONTO"]))
    else:
        _check(not info, "validate sin informacionCampanas", json.dumps(info) if info else "")

    modal_campana, modal_novedad = estado.get("modal_campana"), estado.get("modal_novedad")
    if gestion:
        _check(bool(modal_campana), "El front muestra el modal de la campana",
               (modal_campana or "")[:160])
    else:
        _check(not modal_campana, "Sin modal de campana", (modal_campana or "")[:160])
    if novedad in (2, 3):
        _check(bool(modal_novedad), "El front muestra el modal de la novedad en politicas",
               (modal_novedad or "")[:160])
    else:
        _check(not modal_novedad, "Sin modal de novedad", (modal_novedad or "")[:160])

    datos = _ultimo(obs, "/request/request-data", "request_body", "POST")
    if datos is None:
        log.info("No se llego a request-data: no se revisan codigoCampana ni ingresos")
    else:
        codigo = datos.get("codigoCampana")
        if gestion:
            _check(str(codigo) == str(gestion), "request-data manda codigoCampana %s" % gestion,
                   "manda %s" % codigo)
        else:
            _check(codigo in (None, ""), "request-data sin codigoCampana", "manda %s" % codigo)
        salario = ((datos.get("datosPersona") or {}).get("datosFinancieros") or {}).get("salario")
        if gestion == 2 or novedad == 3:
            _check(not salario, "No pide ingresos (regla de request-data)",
                   "manda salario %s" % salario if salario else "")
        elif novedad == 2:
            log.info("Aumento: ingresos %s (regla por confirmar)" % ("pedidos" if salario
                                                                     else "no pedidos"))
        else:
            _check(bool(salario), "Pide ingresos (regla de request-data)",
                   "sin salario" if not salario else "")

    oferta = _ultimo(obs, "/request/offer/", "response_body", "GET")
    oferta = (oferta or {}).get("obtenerOfertaCredito")
    if not oferta:
        log.info("Rechazo del motor: el escenario no llega a la oferta con esta cedula"
                 if estado.get("rechazo_motor") else
                 "No se llego a la oferta: no se revisan novedad, vigencia ni monto")
        return
    nov = oferta.get("novedad") or {}
    _check(str(nov.get("codigo")) == str(novedad), "La oferta trae la novedad %s" % NOVEDAD_TEXTO[novedad],
           json.dumps(nov, ensure_ascii=False))
    monto = oferta.get("montoAprobado")
    vigencia = str(oferta.get("fechaVigencia") or "")
    log.info("Oferta: monto aprobado %s, vigencia '%s'" % (monto, vigencia))
    if gestion and campana:
        fecha = str(campana.get("FECHA_VIGENCIA") or "")
        esperada = "%s-%s-%s" % (fecha[:4], fecha[4:6], fecha[6:8]) if len(fecha) == 8 else fecha
        _check(vigencia.startswith(esperada), "La oferta trae la vigencia de la campana",
               "'%s' vs %s" % (vigencia, esperada))
        tope = campana.get("MONTO")
        if tope and monto is not None:
            if gestion == 1:
                _check(float(monto) <= float(tope), "La oferta no supera el cupo maximo preaprobado",
                       "%s vs %s" % (monto, tope))
            elif float(monto) != float(tope):
                log.warning("La oferta en firme aprueba %s y la campana dice %s (por confirmar "
                            "con el PO si debe ser el mismo)" % (monto, tope))
            else:
                log.pass_("La oferta en firme aprueba el monto de la campana (%s)" % tope)


def cerrar_caso(id_caso):
    """cancel-request (producto 2) y, si no se puede (p. ej. el caso ya esta en
    Activacion del producto: 500 LRM0002), abortar en Admin de Bizagi."""
    log.seccion("cierre")
    if not id_caso:
        log.info("Sin caso que cerrar")
        return
    try:
        # donde quedo el caso antes de cancelarlo: si el flujo se trabo, aqui
        # se ve en que actividad (p. ej. BIOMETRY_START que no llega)
        import bizagi_api
        bz = bizagi_api.Bizagi()
        bz.asegurar()
        for f in bz.casos_admin(id_caso):
            log.info("Bizagi antes de cancelar: %s -> %s" % (f.get("proceso"), ", ".join(
                a["actividad"] for a in f.get("actividades") or []) or "(sin actividades)"))
    except Exception as e:
        log.info("No se pudo leer el caso en Bizagi antes de cancelar: %s" % str(e).split("\n")[0])
    import bizagi_cancel_case
    if bizagi_cancel_case.cancelar_request(str(id_caso)):
        log.pass_("Caso %s cancelado con cancel-request" % id_caso)
        return
    try:
        import bizagi_api
        bz = bizagi_api.Bizagi()
        bz.asegurar()
        principal = next((f for f in bz.casos_admin(id_caso) if not f["subproceso"]), None)
        if principal is None:
            fila = bz.registro(id_caso) or {}
            fin = fila.get("dFechaFinalizacion")
            estado = fila.get("kpEstado.sDescripcion") or fila.get("sDescripcion")
            if fin:
                log.info("Caso %s ya estaba cerrado (%s, %s): nada que cancelar" % (id_caso, estado, fin))
            else:
                log.warning("Caso %s: cancel-request no lo cancelo, no esta en curso en Admin y no "
                            "tiene fecha de finalizacion (%s): puede bloquear la cedula" % (id_caso, estado))
            return
        bz.cancelar(principal["idCase"], "E2E de escenarios: limpieza")
        _check(not bz.casos_admin(id_caso), "Caso %s abortado en Admin de Bizagi" % id_caso)
    except Exception as e:
        log.warning("No se pudo cerrar el caso %s: %s (cerrarlo a mano)" % (
            id_caso, str(e).strip().split("\n")[0]))
