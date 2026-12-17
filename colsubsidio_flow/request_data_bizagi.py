"""Compara lo que se envia en request-data con lo que queda en el caso de Bizagi.

  python -m colsubsidio_flow request-data-bizagi --caso 333180 --body body.json
      revisa un caso que ya paso por request-data (body = lo que mando el front,
      p. ej. sacado del servicios.json de un E2E)
  python -m colsubsidio_flow request-data-bizagi --escenario libre-inversion --documento CC:1123533538
      crea el caso (validate), espera REQUEST_DATA, lee Bizagi, manda request-data
      con valores distintos a los de siempre, vuelve a leer Bizagi, compara y
      cancela el caso. Escenarios: libre-inversion, mujeres, compra-de-cartera, cupo.

De donde sale cada campo (app-cre-loans-request-manager-api, develop,
RequestDataEventConsumerBizagi + BizagiStartParameterPaths): el back arma
startParameters con XPaths y los manda a Bizagi con "next" sobre la actividad
"Recibir informacion adicional". Aqui se leen esos mismos XPaths con la
consulta "GCR_Solicitudes - Analista operativo", que acepta columnas extra.

Solo lee Bizagi; lo unico que escribe es el caso que crea el escenario (y lo
cancela al final, salvo --dejar-caso).
"""
import argparse
import json
import os
import sys
import time
import uuid
from datetime import datetime

from . import _rutas  # noqa: F401
from .diagnostico import BASE, Diagnostico, _doc, _hora, _texto, bizagi, _bizagi_lock

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CONSULTA = "GCR_Solicitudes - Analista operativo"

G = "kmInformacionTramite.kmGestionCreditos."
P = G + "M_InfoSolicitudAfiliado."
F = G + "kmBackoffice.kmInformacionFinanciera."
C = P + "kmCreditoSolicitado."
O = P + "xObligacionesFinancieras."

ID_SUBPRODUCTO = {"libre-inversion": "1", "mujeres": "72", "compra-de-cartera": "2"}

# (campo del body, xpath donde lo escribe el back, tipo)
MAPA_CONTACTO = [
    ("datosPersona.contacto.correo", P + "sCorreoElectronico", "texto"),
    ("datosPersona.contacto.telefono", P + "sNumeroCelular", "texto"),
    ("datosPersona.contacto.canalNotificaciones", P + "kpCanalPreferidoNotificaci.sCodigo", "texto"),
]
MAPA_FINANCIERO = [
    ("datosPersona.datosFinancieros.salario", F + "cSalarioMensual", "dinero"),
    ("datosPersona.datosFinancieros.preguntaIngresosAdicionales", F + "bIngresosAdicionales", "bool"),
    ("datosPersona.datosFinancieros.otrosIngresosLaborales", F + "cIngresosAdicionalesTrab", "dinero"),
    ("datosPersona.datosFinancieros.ingresosAdicionales", F + "cIngresosAdicionales", "dinero"),
    ("datosPersona.datosFinancieros.actividadPrincipalIndependiente", F + "kpActividadPrincipal.sCodigo", "texto"),
    ("datosPersona.datosFinancieros.origenEspecificoIndependiente", F + "kpOrigenIngresoPrincipal.sCodigo", "texto"),
    ("datosPersona.datosFinancieros.actividadPrincipalAdicionales", F + "kpActividadAdicional.sCodigo", "texto"),
    ("datosPersona.datosFinancieros.origenEspecificoAdicionales", F + "kpOrigenIngresoAdicional.sCodigo", "texto"),
]
MAPA_CONSUMO = [
    ("datosSolicitudConsumo.valorSolicitado", C + "cValorSolicitado", "dinero"),
    ("datosSolicitudConsumo.plazoSolicitado", C + "iPlazo", "entero"),
    ("datosSolicitudConsumo.empresa", C + "sNit", "texto"),
    ("datosSolicitudConsumo.aceptacionPreCalculo", P + "bAceptaCondicionesC", "bool"),
    ("datosSolicitudConsumo.destinoCredito", P + "kpDestinoCredito.sCodigo", "texto"),
]
MAPA_OBLIGACION = [
    # el id es el GUID de la entidad en Bizagi; la consulta muestra su nombre
    ("identificacionEntidad", "kpEntidad", "entidad"),
    ("saldoActualCredito", "cSaldo", "dinero"),
    ("ultimosDigitosObligacion", "iUltimos4DigitosCredito", "texto"),
    ("esCreditoLibranza", "bDescuentoNomina", "bool"),
    ("motivoInicialCredito", "kpDestinoCredito.sCodigo", "texto"),
]
# Lo que ve el analista en la consulta y el formulario del caso: no lo escribe
# request-data, se muestra para saber si el dato nuevo llega a la pantalla.
INFORMATIVOS = [
    ("correo que ve el analista", G + "sCorreoElectronico"),
    ("celular que ve el analista", G + "sNumeroCelular"),
    ("correo de contacto del afiliado", G + "kmAfiliado.kmI_Contacto.sCorreoElectronico"),
    ("celular de contacto del afiliado", G + "kmAfiliado.kmI_Contacto.sNumeroCelular"),
    ("destino (texto)", P + "kpDestinoCredito"),
    ("canal (texto)", P + "kpCanalPreferidoNotificaci"),
    ("total ingresos (lo calcula Bizagi)", P + "cTotalIngresos"),
    ("tipo de producto", G + "kpTipoProducto"),
    ("estado", G + "kpEstado"),
    ("actividad actual", "kmInformacionGeneral.kpActividadActual"),
]


# --- lectura de Bizagi ------------------------------------------------------

def _buscar(bz, caso, xpaths):
    consulta = bz.consultas()[CONSULTA]
    params = [bz._parametro(c, {"sNumeroCaso": str(caso)}) for c in bz._controles(consulta["form"])]
    for x in xpaths:
        params.append({"value": None, "included": True, "xpath": x, "searchType": "NONE",
                       "orderType": "NONE", "renderId": str(uuid.uuid4()), "displayHeader": None})
    r = bz.pedir("POST", "/Rest/Queries/Search", datos={
        "queryFormGuid": consulta["form"], "numberOfRows": 50, "pageNumber": 1,
        "entityGuid": consulta["entidad"], "type": "ENTITIES", "includeAllUsers": "false",
        "onlyLocalResults": "true", "parameters": json.dumps(params, ensure_ascii=False)})
    if not isinstance(r, dict):
        raise RuntimeError("Bizagi respondio: %s" % str(r)[:300])
    hdr = [(h.get("xpath") or h.get("fieldName")) for h in r.get("header", [])]
    filas = [dict(zip(hdr, f)) for f in r.get("rows", [])]
    return [f for f in filas if str(f.get("kmInformacionGeneral.sNumeroCaso")) == str(caso)]


def _celda(fila, x):
    """Un combo que ya es columna de la consulta vuelve con su atributo
    (kpEstado -> kpEstado.sDescripcion)."""
    if x in fila:
        return fila[x]
    return next((v for k, v in fila.items() if k and k.startswith(x + ".")), None)


def leer(caso, xpaths):
    """{xpath: valor} del caso. Si el caso tiene varias obligaciones, Bizagi
    devuelve una fila por obligacion: los campos de la coleccion quedan como
    lista (una entrada por fila) y el resto con el valor de la primera fila.
    Un xpath que no existe deja la consulta sin filas: entonces se prueban de
    a uno y los que no existen quedan marcados."""
    bz = bizagi()
    if not bz:
        raise SystemExit("Sin sesion de Bizagi: python bizagi_api.py login")
    malos = []
    with _bizagi_lock:
        filas = _buscar(bz, caso, xpaths)
        if not filas:
            if not _buscar(bz, caso, []):
                return {}
            malos = [x for x in xpaths if not _buscar(bz, caso, [x])]
            filas = _buscar(bz, caso, [x for x in xpaths if x not in malos])
    datos = {x: _celda(filas[0], x) for x in xpaths}
    for x in xpaths:
        if x.startswith(O):
            datos[x] = [_celda(f, x) for f in filas]
    for x in malos:
        datos[x] = "(xpath no existe en Bizagi)"
    return datos


# --- comparacion ------------------------------------------------------------

def _valor(body, ruta):
    v = body
    for parte in ruta.split("."):
        if not isinstance(v, dict) or parte not in v:
            return None, False
        v = v[parte]
    return v, True


def _normalizar(v, tipo):
    if v is None or v == "":
        return None
    try:
        if tipo == "dinero":
            return round(float(v), 2)
        if tipo == "entero":
            return int(float(v))
        if tipo == "bool":
            return v if isinstance(v, bool) else str(v).lower() == "true"
    except (TypeError, ValueError):
        return v
    return str(v).strip()


def _esperado_vacio(tipo):
    """Lo que el back manda a Bizagi cuando el campo no viene en el body
    (formatAmount(null) = "0", textOrEmpty(null) = "")."""
    return 0.0 if tipo == "dinero" else None


def mapa_para(body):
    consumo = "datosSolicitudConsumo" in body
    filas = list(MAPA_CONTACTO) + list(MAPA_FINANCIERO)
    if consumo:
        filas += MAPA_CONSUMO
    return filas


def xpaths_para(body):
    xs = [x for _, x, _ in mapa_para(body)]
    if (body.get("datosSolicitudConsumo") or {}).get("obligaciones"):
        xs += [O + x for _, x, _ in MAPA_OBLIGACION]
    xs += [x for _, x in INFORMATIVOS]
    return list(dict.fromkeys(xs))


def comparar(body, despues, antes=None):
    """Lista de filas {campo, enviado, bizagi, antes, resultado}."""
    filas = []
    for campo, xpath, tipo in mapa_para(body):
        enviado, viene = _valor(body, campo)
        esperado = _normalizar(enviado, tipo) if viene else _esperado_vacio(tipo)
        en_bizagi = _normalizar(despues.get(xpath), tipo)
        if tipo == "bool" and esperado is None:
            esperado = None
        ok = en_bizagi == esperado
        if not viene and tipo == "texto" and en_bizagi is None:
            ok = True
        resultado = "OK" if ok else "DIFERENTE"
        valor_bizagi = despues.get(xpath)
        # El back lo escribe en M_InfoSolicitudAfiliado.sNumeroCelular ("celular
        # adicional" en la consulta), pero en el caso queda en el celular
        # principal (kmGestionCreditos.sNumeroCelular) y ese campo queda vacio.
        if campo.endswith("contacto.telefono") and not ok and \
                _normalizar(despues.get(G + "sNumeroCelular"), tipo) == esperado:
            resultado = "OK EN OTRO CAMPO"
            valor_bizagi = "%s (en kmGestionCreditos.sNumeroCelular; %s vacio)" % (
                despues.get(G + "sNumeroCelular"), "M_InfoSolicitudAfiliado.sNumeroCelular")
        filas.append({"campo": campo, "xpath": xpath, "enviado": enviado if viene else "(no se envia)",
                      "bizagi": valor_bizagi,
                      "antes": None if antes is None else antes.get(xpath),
                      "resultado": resultado})
    obligaciones = (body.get("datosSolicitudConsumo") or {}).get("obligaciones") or []
    for i, ob in enumerate(obligaciones):
        for campo, sub, tipo in MAPA_OBLIGACION:
            xpath = O + sub
            lista = despues.get(xpath) or []
            lista = lista if isinstance(lista, list) else [lista]
            normal = [_normalizar(v, tipo) for v in lista]
            esperado = _normalizar(ob.get(campo), tipo)
            if tipo == "entidad":
                esperado = _normalizar(NOMBRES_ENTIDAD.get(ob.get(campo), ob.get(campo)), tipo)
            # Bizagi no garantiza el orden de la coleccion: se busca en cualquier fila
            ok = esperado in normal
            filas.append({"campo": "datosSolicitudConsumo.obligaciones[%d].%s" % (i, campo),
                          "xpath": xpath, "enviado": ob.get(campo), "bizagi": lista,
                          "antes": None if antes is None else antes.get(xpath),
                          "resultado": "OK" if ok else "DIFERENTE"})
        if len(obligaciones) and filas:
            pass
    sin_destino = [k for k in (body.get("datosSolicitudConsumo") or {})
                   if k not in {c.split(".")[-1] for c, _, _ in MAPA_CONSUMO} | {"obligaciones"}]
    for k in sin_destino:
        filas.append({"campo": "datosSolicitudConsumo." + k, "xpath": None,
                      "enviado": body["datosSolicitudConsumo"][k], "bizagi": None, "antes": None,
                      "resultado": "EL BACK NO LO RECIBE"})
    return filas


def informativos(despues):
    return [(nombre, despues.get(x)) for nombre, x in INFORMATIVOS]


# --- escenario: crear caso, mandar request-data y comparar -------------------

def body_escenario(escenario, diag, sello, financieros_de=None):
    da = (diag.check or {}).get("datosAdicionales") or {}
    afil = da.get("tipoAfiliacion") or "D"
    contacto = {"correo": "rd.%s.%s@example.com" % (escenario[:3], sello),
                "telefono": {"libre-inversion": "3104567821", "mujeres": "3157654321",
                             "compra-de-cartera": "3189012345", "cupo": "3112223344"}[escenario],
                "canalNotificaciones": "mensaje_texto" if escenario == "mujeres" else "email"}
    if escenario == "mujeres":
        financieros = {"salario": "2876543", "preguntaIngresosAdicionales": False,
                       "otrosIngresosLaborales": "345678"}
    else:
        financieros = {"salario": "4567890", "preguntaIngresosAdicionales": True,
                       "otrosIngresosLaborales": "1234567", "ingresosAdicionales": "765432",
                       "actividadPrincipalAdicionales": "servicios_independientes",
                       "origenEspecificoAdicionales": "negocio_local_comercial"}
    if financieros_de:                 # regresion_ingresos: otros valores de las listas
        financieros = financieros_de(afil)
    body = {"idCaso": diag.caso, "documento": {"tipo": diag.tipo, "numero": diag.numero},
            "tipoAfiliacion": afil, "datosPersona": {"contacto": contacto,
                                                     "datosFinancieros": financieros}}
    if escenario == "cupo":
        body["tipoSolicitud"] = "1"
        body["codigoCampana"] = None
        return body
    body["idProducto"] = ID_SUBPRODUCTO[escenario]
    consumo = {"empresa": diag._empresa()} if afil == "D" else {}
    if escenario == "compra-de-cartera":
        # El front manda el NIT de la entidad (identificacionEmpresa del servicio de
        # entidades), no su "id" (UUID): con el UUID request-data da 500 LRM0002 (3/12)
        st, lista = entidades_compra_cartera(diag.auth)
        diag.log("debt-consolidation-entities/obligations -> %s (%d entidades)" % (st, len(lista)))
        ids = [e["identificacionEmpresa"] for e in lista
               if e["nombreEmpresa"] in ("BANCOLOMBIA SA", "BANCO DAVIVIENDA SA")]
        ids = (ids + [e["identificacionEmpresa"] for e in lista])[:2] if lista else ["890903938", "860034313"]
        obligaciones = [
            {"identificacionEntidad": ids[0], "saldoActualCredito": 3500000,
             "ultimosDigitosObligacion": "1234", "esCreditoLibranza": True,
             "motivoInicialCredito": "vivienda"},
            {"identificacionEntidad": ids[1], "saldoActualCredito": 1750000,
             "ultimosDigitosObligacion": "0987", "esCreditoLibranza": False,
             "motivoInicialCredito": "educacion"}]
        consumo.update({"valorSolicitado": 5250000, "plazoSolicitado": 48,
                        "aceptacionPreCalculo": True, "obligaciones": obligaciones})
    elif escenario == "mujeres":
        consumo.update({"destinoCredito": "emprendimiento", "valorSolicitado": 2500000,
                        "plazoSolicitado": 18, "aceptacionPreCalculo": True})
    else:
        consumo.update({"destinoCredito": "educacion", "valorSolicitado": 12345000,
                        "plazoSolicitado": 37, "aceptacionPreCalculo": True,
                        "aceptacionCampana": True})
    body["datosSolicitudConsumo"] = consumo
    return body


NOMBRES_ENTIDAD = {}   # id o NIT -> nombreEmpresa, del servicio de entidades


def entidades_compra_cartera(auth):
    """GET debt-consolidation-entities/obligations: [{id, nombreEmpresa,
    identificacionEmpresa}]. Va con curl y UTF-8 (va._curl decodifica en
    cp1252 y se rompe con las tildes de esta respuesta)."""
    import subprocess
    url = BASE.replace("/req-mgr/external/v1", "/eligibility/external/v1") + \
        "/debt-consolidation-entities/obligations"
    for _ in range(3):
        r = subprocess.run(["curl", "--silent", "--write-out", "\n%{http_code}", url,
                            "--header", "accept: application/json",
                            "--header", "user-agent: insomnia/11.2.0",
                            "--header", "Authorization: %s" % auth["Authorization"]],
                           capture_output=True, encoding="utf-8", errors="replace", timeout=60)
        cuerpo, _, st = (r.stdout or "").rpartition("\n")
        if st not in ("403", "503"):
            break
        time.sleep(3)
    try:
        lista = json.loads(cuerpo) if st == "200" else []
    except ValueError:
        lista = []
    for e in lista:
        NOMBRES_ENTIDAD[e["id"]] = NOMBRES_ENTIDAD[e["identificacionEmpresa"]] = e["nombreEmpresa"]
    return st, lista


def _paso(d, id_producto):
    body = {"tipo": d.tipo, "numero": d.numero}
    if id_producto:
        body["idProducto"] = id_producto
    st, cu = d.llamar("check", "POST", d.base + "/check", body, timeout=60, reintentos=2,
                      guardar=False)
    caso = (cu.get("consultarCaso") or {}) if st == 200 and isinstance(cu, dict) else {}
    return st, caso.get("pasoPendiente"), caso


def esperar_request_data(d, id_producto, espera=300, intervalo=15):
    fin, ultimo = time.time() + espera, None
    while time.time() < fin:
        time.sleep(intervalo)
        st, paso, caso = _paso(d, id_producto)
        if (st, paso) != ultimo:
            d.log("check (idProducto %s) -> %s %s" % (id_producto or "-", st, paso or ""))
            ultimo = (st, paso)
        if paso:
            d.check = caso
            if paso == "REQUEST_DATA":
                return True
            if paso not in ("LOADING", "VALIDATION"):
                return False
    return False


def correr_escenario(escenario, tipo, numero, dejar_caso=False, log=print, financieros_de=None):
    producto = "cupo" if escenario == "cupo" else "consumo"
    d = Diagnostico(producto, tipo, numero, slug=escenario, dejar_caso=True, log=log)
    res = {"escenario": escenario, "documento": d.documento, "caso": None}
    try:
        abiertos = [c for c in d.casos_abiertos() if c.get("motivo")]
        if abiertos:
            res["veredicto"] = "CASO ABIERTO"
            res["detalle"] = "; ".join("%s %s" % (c["caso"], c["motivo"]) for c in abiertos)
            return res
        if producto == "consumo":
            vbody = {"canalOrigen": "WEB", "grupoProducto": "CONSUMO",
                     "documento": {"tipo": tipo, "numero": numero},
                     "idProducto": ID_SUBPRODUCTO[escenario], "politicasConsumo": {
                         "preguntaDeclaracionAsegurabilidad": False,
                         "aceptacionDeclaracionAsegurabilidad": True, "aceptacionPoliticas": True}}
            st, cu = d.llamar("validate", "POST", d.base + "/validate", vbody, reintentos=3)
            d.log("validate -> %s %s" % (st, _texto(cu, 200)))
            if st == 202 and isinstance(cu, dict):
                d.caso = str((cu.get("crearCaso") or {}).get("idCaso") or "") or None
        else:
            d.validate()
        res["caso"] = d.caso
        if not d.caso:
            res["veredicto"], res["detalle"] = "VALIDATE FALLA", _texto(d.pasos[-1]["response"], 300)
            return res
        # el check lleva el mismo idProducto del validate (con "1" un caso de
        # Mujeres o Compra de Cartera da 404)
        idp = ID_SUBPRODUCTO.get(escenario)
        if not esperar_request_data(d, idp):
            d.leer_bizagi()
            res["veredicto"] = "NO LLEGA A REQUEST_DATA"
            res["detalle"] = "check %s; Bizagi: %s" % (
                (d.check or {}).get("pasoPendiente") or "404", d.actividad_trabada())
            return res
        body = body_escenario(escenario, d, time.strftime("%H%M%S"), financieros_de)
        xs = xpaths_para(body)
        antes = leer(d.caso, xs)
        d.log("Bizagi antes de request-data: leido (%d campos)" % len(antes))
        st, cu = d.llamar("request-data", "POST", d.base + "/request-data", body,
                          timeout=120, reintentos=2)
        d.log("request-data -> %s %s" % (st, _texto(cu, 200)))
        res.update({"body": body, "request_data": {"status": st, "respuesta": cu}})
        if st not in (200, 202):
            res["veredicto"], res["detalle"] = "REQUEST-DATA FALLA", "%s %s" % (st, _texto(cu, 300))
            res["antes"] = antes
            return res
        despues, fin = antes, time.time() + 60
        while time.time() < fin:       # Bizagi guarda al avanzar la actividad
            time.sleep(8)
            despues = leer(d.caso, xs)
            if despues != antes:
                time.sleep(5)
                despues = leer(d.caso, xs)
                break
        res.update({"antes": antes, "despues": despues,
                    "check_despues": _paso(d, idp)[1],
                    "filas": comparar(body, despues, antes)})
        malas = [f for f in res["filas"] if not f["resultado"].startswith("OK")]
        res["veredicto"] = "OK" if not malas else "DIFERENCIAS"
        res["detalle"] = "%d de %d campos iguales" % (len(res["filas"]) - len(malas), len(res["filas"]))
        return res
    finally:
        if not dejar_caso and d.caso:
            d.dejar_caso = False
            d.cancelar()
            res["cancelado"] = True


# --- reporte ----------------------------------------------------------------

def _fmt(v):
    if isinstance(v, list):
        return ", ".join(_fmt(x) for x in v) or "(vacio)"
    if v is None:
        return "(vacio)"
    return str(v).replace("|", "/")


def resumen_md(resultados):
    lin = ["# request-data vs Bizagi (%s)" % datetime.now().strftime("%d/%m/%Y %H:%M"), ""]
    lin.append("Cada fila: lo que va en el body de request-data, el campo de Bizagi donde lo "
               "escribe el back (RequestDataEventConsumerBizagi, develop) y lo que tiene el caso.")
    lin.append("")
    for r in resultados:
        lin.append("## %s · %s · caso %s: %s" % (r.get("escenario"), r.get("documento"),
                                                  r.get("caso"), r.get("veredicto")))
        lin.append("")
        if r.get("detalle"):
            lin.append(r["detalle"])
            lin.append("")
        if r.get("filas"):
            con_antes = any(f.get("antes") is not None for f in r["filas"]) or "antes" in r
            lin.append("| Campo del body | Enviado | Bizagi%s | Resultado |" % (
                " antes | Bizagi despues" if con_antes else ""))
            lin.append("|---|---|---|%s---|" % ("---|" if con_antes else ""))
            for f in r["filas"]:
                celdas = [f["campo"].replace("datosPersona.", "").replace("datosSolicitudConsumo.", "consumo."),
                          _fmt(f["enviado"])]
                if con_antes:
                    celdas.append(_fmt(f["antes"]))
                celdas += [_fmt(f["bizagi"]), f["resultado"]]
                lin.append("| " + " | ".join(celdas) + " |")
            lin.append("")
        if r.get("despues") or r.get("bizagi"):
            lin.append("Otros campos del caso (informativos):")
            lin.append("")
            for nombre, v in informativos(r.get("despues") or r.get("bizagi")):
                lin.append("- %s: %s" % (nombre, _fmt(v)))
            fin = ((r.get("body") or {}).get("datosPersona") or {}).get("datosFinancieros") or {}
            partes = [float(fin.get(k) or 0) for k in
                      ("salario", "otrosIngresosLaborales", "ingresosAdicionales")]
            lin.append("- suma de lo enviado (salario + otrosIngresosLaborales + "
                       "ingresosAdicionales): %.1f; sin otrosIngresosLaborales: %.1f" % (
                           sum(partes), partes[0] + partes[2]))
            lin.append("")
        if r.get("check_despues"):
            lin.append("Retoma despues de request-data: `%s`." % r["check_despues"])
            lin.append("")
    return "\n".join(lin)


def main(argv=None):
    try:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    except AttributeError:
        pass
    ap = argparse.ArgumentParser(prog="python -m colsubsidio_flow request-data-bizagi",
                                 description=__doc__.split("\n\n")[0])
    ap.add_argument("--caso", help="caso que ya paso por request-data")
    ap.add_argument("--body", help="JSON con el body de request-data que se mando (con --caso)")
    ap.add_argument("--escenario", nargs="+",
                    help="libre-inversion|mujeres|compra-de-cartera|cupo, cada uno como "
                         "escenario:CC:NUMERO o con --documento si es uno solo")
    ap.add_argument("--documento", type=_doc)
    ap.add_argument("--dejar-caso", action="store_true")
    ap.add_argument("--salida", default=os.path.join(RAIZ, "evidences"))
    a = ap.parse_args(argv)

    resultados = []
    if a.caso:
        if not a.body:
            ap.error("--caso necesita --body")
        with open(a.body, encoding="utf-8") as f:
            body = json.load(f)
        datos = leer(a.caso, xpaths_para(body))
        filas = comparar(body, datos)
        malas = [x for x in filas if not x["resultado"].startswith("OK")]
        resultados.append({"escenario": "caso existente", "documento": "%s:%s" % (
            body["documento"]["tipo"], body["documento"]["numero"]), "caso": a.caso,
            "body": body, "bizagi": datos, "filas": filas,
            "veredicto": "OK" if not malas else "DIFERENCIAS",
            "detalle": "%d de %d campos iguales" % (len(filas) - len(malas), len(filas))})
    elif a.escenario:
        for e in a.escenario:
            nombre, _, doc = e.partition(":")
            tipo, numero = _doc(doc) if doc else a.documento
            if nombre not in ("libre-inversion", "mujeres", "compra-de-cartera", "cupo"):
                ap.error("escenario desconocido: %s" % nombre)
            print("\n=== %s %s:%s ===" % (nombre, tipo, numero))
            resultados.append(correr_escenario(nombre, tipo, numero, a.dejar_caso))
    else:
        ap.error("usa --caso con --body, o --escenario")

    carpeta = os.path.join(a.salida, "request_data_bizagi_%s" % datetime.now().strftime("%Y-%m-%d_%H%M%S"))
    os.makedirs(carpeta, exist_ok=True)
    with open(os.path.join(carpeta, "resultado.json"), "w", encoding="utf-8") as f:
        json.dump(resultados, f, ensure_ascii=False, indent=2, default=str)
    md = resumen_md(resultados)
    with open(os.path.join(carpeta, "resumen.md"), "w", encoding="utf-8") as f:
        f.write(md)
    print("\n" + md)
    print("\nReporte: %s" % os.path.join(carpeta, "resumen.md"))


if __name__ == "__main__":
    main()
