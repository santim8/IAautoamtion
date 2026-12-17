"""Diagnostico rapido de Consumo y Cupo en QA, solo por API (sin navegador).

  python -m colsubsidio_flow diagnostico consumo --documento CC:79909545 --nit 8001162172
  python -m colsubsidio_flow diagnostico consumo --documento CC:52536887 --slug mujeres
  python -m colsubsidio_flow diagnostico cupo --documento CC:52705624
  python -m colsubsidio_flow diagnostico consumo --lote 79909545:8001162172 22737625:8001069629
  python -m colsubsidio_flow diagnostico consumo --archivo nits.csv     (columnas cedula,nit)

Por cada cedula:
  1. Bizagi: casos abiertos que harian dar 409 (no se tocan: no son nuestros).
  2. validate (reintenta los 403/503 del gateway de QA).
  3. /request/check cada --intervalo s hasta REQUEST_DATA o --espera s.
  4. Si no llega: en que actividad de Bizagi se quedo el caso (Red = vencida).
  5. Consumo: quota-simulation (si llego) y request-data con el body del front.
     Cupo: request-data con el body del front (si llego).
  6. Cancela el caso creado (cancel-request; si falla, abort por Admin de
     Bizagi), tambien con Ctrl+C. --dejar-caso lo deja abierto.

Deja resumen.md y resultado.json en evidences/diagnostico_<producto>_<fecha>/
e imprime un veredicto por cedula. Ambiente: QA = back platform-test-external
(el del front dev.colsubsidio.com).
"""
import argparse
import contextlib
import csv
import io
import json
import os
import sys
import threading
import time
from datetime import datetime

from . import _rutas  # noqa: F401  (raiz del repo en sys.path)
import validaciones_api as va  # noqa: E402

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BASE = va.BASE_EXT + "/loans/req-mgr/external/v1"
ID_PRODUCTO = {"libre-inversion": "1", "mujeres": "72", "compra-de-cartera": "2"}
TIPO_BIZAGI = {"CO1C": "CC", "CO1E": "CE"}
_bizagi_lock = threading.Lock()
_bizagi = None


def _hora():
    return time.strftime("%H:%M:%S")


def _texto(cuerpo, n=None):
    t = cuerpo if isinstance(cuerpo, str) else json.dumps(cuerpo, ensure_ascii=False)
    return t if n is None else t[:n]


def _doc(texto):
    """CC:123, CE:123 o 123 (CC)."""
    tipo, _, num = texto.partition(":") if ":" in texto else ("CC", "", texto)
    tipo = {"CC": "CO1C", "CE": "CO1E"}.get(tipo.strip().upper(), tipo.strip().upper())
    if tipo not in TIPO_BIZAGI or not num.strip().isdigit():
        raise argparse.ArgumentTypeError("se espera CC:NUMERO o CE:NUMERO, llego %r" % texto)
    return tipo, num.strip()


def bizagi():
    """Sesion de Bizagi compartida entre hilos (o None si no hay sesion)."""
    global _bizagi
    with _bizagi_lock:
        if _bizagi is None:
            try:
                import bizagi_api
                bz = bizagi_api.Bizagi()
                with contextlib.redirect_stdout(io.StringIO()):
                    bz.asegurar()
                _bizagi = bz
            except Exception as e:  # sin sesion: el diagnostico sigue sin Bizagi
                _bizagi = False
                print("  (Bizagi no disponible: %s)" % str(e).split("\n")[0])
        return _bizagi or None


def _con_bizagi(fn, *a):
    bz = bizagi()
    if not bz:
        return None
    try:
        with _bizagi_lock, contextlib.redirect_stdout(io.StringIO()):
            return fn(bz, *a)
    except Exception as e:
        return {"error": str(e).split("\n")[0]}


class Diagnostico:
    def __init__(self, producto, tipo, numero, nit=None, slug="libre-inversion",
                 espera=300, intervalo=20, dejar_caso=False, monto=3000000, plazo=24,
                 auth=None, log=print, hasta="request-data", campana=False,
                 condicion_medica=False, salario=None):
        self.hasta = hasta
        self.salario = salario      # None: 3.000.000 (+3.000.000 de otros ingresos si es D)
        self.campana, self.condicion_medica = campana, condicion_medica
        self.campana_enviada = None
        self.producto, self.tipo, self.numero, self.nit = producto, tipo, numero, nit
        self.slug, self.espera, self.intervalo = slug, espera, intervalo
        self.dejar_caso, self.monto, self.plazo = dejar_caso, monto, plazo
        self.id_producto_api = "1" if producto == "consumo" else "2"
        self.base = BASE + "/product/%s/request" % self.id_producto_api
        self.auth = auth or {"Authorization": va.token_ciam()}
        self.caso, self.check = None, None
        self.pasos = []          # (paso, status, segundos, request, response)
        self.bizagi = None
        self.veredicto, self.detalle = None, ""
        self._log = log

    @property
    def documento(self):
        return "%s:%s" % (TIPO_BIZAGI[self.tipo], self.numero)

    def log(self, texto):
        self._log("%s [%s] %s" % (_hora(), self.documento, texto))

    def llamar(self, paso, metodo, url, body=None, timeout=90, reintentos=1, guardar=True):
        for i in range(reintentos):
            t = time.time()
            try:
                st, cu = va._curl(metodo, url, headers=self.auth, body=body, timeout=timeout)
            except Exception as e:
                st, cu = None, "sin respuesta: %s" % e
            seg = time.time() - t
            if st not in (403, 503) or i == reintentos - 1:
                break
            time.sleep(3)
        if guardar:
            self.pasos.append({"paso": paso, "hora": _hora(), "status": st,
                               "segundos": round(seg, 1), "request": body, "response": cu})
        return st, cu

    # --- pasos ---------------------------------------------------------

    def casos_abiertos(self):
        tipo = TIPO_BIZAGI[self.tipo]
        r = _con_bizagi(lambda bz: bz.casos_que_bloquean(tipo, self.numero))
        return r if isinstance(r, list) else []

    def campana_del_flujo(self):
        """La campaña que el front manda en validate (useCheckCampaign): GET externo de
        campañas, solo las del subproducto del flujo y vigentes, la primera, en el formato
        de toCampaignData."""
        sub = ID_PRODUCTO[self.slug] if self.producto == "consumo" else "54"
        url = va.BASE_EXT + "/loans/eligibility/external/v1/campaigns/%s/%s" % (
            "1" if self.tipo == "CO1C" else "2", self.numero)
        st, cu = self.llamar("campaigns", "GET", url, reintentos=2)
        hoy = time.strftime("%Y%m%d")
        lista = (cu.get("campanas") or []) if st == 200 and isinstance(cu, dict) else []
        for c in lista:
            vig = str(c.get("FECHA_VIGENCIA") or "")
            if str(c.get("SUBPRODUCTO")) == sub and len(vig) == 8 and vig >= hoy:
                return {"gestionDocumental": str(c.get("GESTION_DOCUMENTAL")),
                        "fechaVigencia": "%s-%s-%s" % (vig[:4], vig[4:6], vig[6:]),
                        "monto": str(c.get("MONTO")), "nombreProducto": c.get("PRODUCTO")}, c
        self.log("campaigns -> %s: sin campaña vigente del subproducto %s" % (st, sub))
        return None, None

    def validate(self):
        body = {"canalOrigen": "WEB", "documento": {"tipo": self.tipo, "numero": self.numero}}
        if self.producto == "consumo":
            # el front manda el subproducto del slug (getConsumoProductIdBySlug): Mujeres = 72
            body.update({"grupoProducto": "CONSUMO", "idProducto": ID_PRODUCTO.get(self.slug, "1"),
                         "politicasConsumo": {
                "preguntaDeclaracionAsegurabilidad": bool(self.condicion_medica),
                "aceptacionDeclaracionAsegurabilidad": True, "aceptacionPoliticas": True}})
        else:
            body.update({"grupoProducto": "CUPO", "tipoSolicitud": "1"})
        if self.campana:
            info, cruda = self.campana_del_flujo()
            if info:
                body["informacionCampanas"] = info
                self.campana_enviada = cruda
                self.log("campaña enviada: GD %s, libranza %s, monto %s, vigencia %s" % (
                    info["gestionDocumental"], cruda.get("LIBRANZA_SN"), info["monto"],
                    info["fechaVigencia"]))
        st, cu = self.llamar("validate", "POST", self.base + "/validate", body, reintentos=3)
        self.log("validate -> %s %s" % (st, _texto(cu, 200)))
        if st == 202 and isinstance(cu, dict):
            self.caso = str((cu.get("crearCaso") or {}).get("idCaso") or "") or None
        return st, cu

    def esperar_request_data(self):
        body = {"tipo": self.tipo, "numero": self.numero}
        if self.producto == "consumo":
            body["idProducto"] = ID_PRODUCTO.get(self.slug, "1")
        fin = time.time() + self.espera
        ultimo = None
        while time.time() < fin:
            time.sleep(self.intervalo)
            st, cu = self.llamar("check", "POST", self.base + "/check", body, timeout=60,
                                 reintentos=2, guardar=False)
            paso = ((cu.get("consultarCaso") or {}).get("pasoPendiente")
                    if st == 200 and isinstance(cu, dict) else None)
            if (st, paso) != ultimo:
                self.log("check -> %s %s" % (st, paso or ("" if st == 404 else _texto(cu, 150))))
                ultimo = (st, paso)
            if paso:
                self.pasos.append({"paso": "check", "hora": _hora(), "status": st,
                                   "segundos": None, "request": body, "response": cu})
                self.check = cu["consultarCaso"]
                if paso not in ("LOADING", "VALIDATION"):
                    da = self.check.get("datosAdicionales") or {}
                    self.log("datosAdicionales: tipoAfiliacion %s, modalidad %s, empresas %s, "
                             "campaña %s, parametrosCalculo %s" % (
                                 da.get("tipoAfiliacion"), da.get("modalidad"),
                                 [(e.get("identificacionEmpresa"), e.get("nombreEmpresa"))
                                  for e in da.get("empresas") or []],
                                 da.get("informacionCampanas"), da.get("parametrosCalculo")))
                if paso == "REQUEST_DATA":
                    return True
                if paso not in ("LOADING", "VALIDATION"):
                    return False
        self.pasos.append({"paso": "check", "hora": _hora(), "status": ultimo and ultimo[0],
                           "segundos": None, "request": body,
                           "response": "%s durante %ss" % (ultimo and ultimo[0], self.espera)})
        return False

    def leer_bizagi(self):
        filas = _con_bizagi(lambda bz: bz.caso(self.caso)) or []
        if isinstance(filas, dict):
            self.bizagi = filas
            return
        self.bizagi = [{"estado": f.get("taskState"), "proceso": (f.get("Proceso") or "").strip(),
                        "actividades": f.get("Actividad")} for f in filas]
        for f in self.bizagi:
            self.log("Bizagi %-5s %s -> %s" % (f["estado"], f["proceso"], f["actividades"]))

    def actividad_trabada(self):
        """La actividad mas adentro en rojo (la del ultimo subproceso)."""
        if not isinstance(self.bizagi, list):
            return None
        rojas = [f for f in self.bizagi if (f["estado"] or "").lower() == "red"]
        f = (rojas or self.bizagi or [None])[-1]
        if not f:
            return None
        act = f["actividades"]
        act = ", ".join(act) if isinstance(act, list) else act
        return "%s / %s (%s)" % (f["proceso"], act, f["estado"])

    def _afiliacion(self):
        return ((self.check or {}).get("datosAdicionales") or {}).get("tipoAfiliacion") or "D"

    def _empresa(self):
        """NIT como lo manda el front (getCompanyNit): solo el dependiente elige empresa.
        A I, P y F el front les oculta el campo y manda "" al simulador; el back de
        request-data rechaza `empresa` para ellos (ConsumerRequestDataValidator)."""
        if self._afiliacion() != "D":
            return ""
        da = (self.check or {}).get("datosAdicionales") or {}
        emp = (da.get("empresas") or [{}])[0].get("identificacionEmpresa")
        return emp or self.nit

    def quota_simulation(self):
        body = {"idCaso": int(self.caso), "valorSolicitado": self.monto,
                "nitEmpresa": self._empresa(), "plazoSolicitado": self.plazo}
        st, cu = self.llamar("quota-simulation", "POST", BASE + "/quota-simulation", body,
                             reintentos=2)
        self.log("quota-simulation -> %s %s" % (st, _texto(cu, 200)))
        return st, cu

    def _obligaciones_compra_cartera(self):
        """Dos obligaciones que suman self.monto, con el NIT (identificacionEmpresa) de
        entidades del servicio debt-consolidation-entities, como las arma el front."""
        from colsubsidio_flow import request_data_bizagi as rb   # importa este modulo
        st, lista = rb.entidades_compra_cartera(self.auth)
        self.log("debt-consolidation-entities/obligations -> %s (%d entidades)" % (st, len(lista)))
        nits = [e["identificacionEmpresa"] for e in lista
                if e["nombreEmpresa"] in ("BANCOLOMBIA SA", "BANCO DAVIVIENDA SA")]
        nits = (nits + [e["identificacionEmpresa"] for e in lista])[:2] if lista \
            else ["890903938", "860034313"]
        primera = self.monto * 2 // 3
        return [{"identificacionEntidad": nits[0], "saldoActualCredito": primera,
                 "ultimosDigitosObligacion": "1234", "esCreditoLibranza": False,
                 "motivoInicialCredito": "vivienda"},
                {"identificacionEntidad": nits[-1], "saldoActualCredito": self.monto - primera,
                 "ultimosDigitosObligacion": "0987", "esCreditoLibranza": False,
                 "motivoInicialCredito": "educacion"}]

    def request_data(self):
        afil = self._afiliacion()
        contacto = {"correo": "test%s@example.com" % self.numero[-4:], "telefono": "3001234567"}
        if self.producto == "consumo":
            contacto["canalNotificaciones"] = "mensaje_texto"
            # RequestDataValidator del back: otrosIngresosLaborales solo se acepta con D
            # (P, I y F dan LRMGR0019/0005/0020 "Campo no aceptable").
            # I y F exigen actividad y origen del ingreso principal (INDEPENDENT_ACTIVITY_FIELDS;
            # sin ellos F da 500 LRM0001 "Campo obligatorio cuando affiliationType es F: ").
            financieros = {"salario": str(self.salario or 3000000),
                           "preguntaIngresosAdicionales": False}
            if afil == "D" and not self.salario:
                financieros["otrosIngresosLaborales"] = "3000000"
            elif afil in ("I", "F"):
                financieros["actividadPrincipalIndependiente"] = "rentas_capital"
                financieros["origenEspecificoIndependiente"] = "arriendo_inmuebles"
            if self.slug == "compra-de-cartera":
                # Como el front: sin destinoCredito (desde el 3/12 el back responde 400
                # LRMGR0001 "destinoCredito no debe enviarse cuando idProducto es 2") y con
                # las obligaciones a comprar, que suman el valor solicitado.
                consumo = {"valorSolicitado": self.monto, "plazoSolicitado": self.plazo,
                           "aceptacionPreCalculo": True,
                           "obligaciones": self._obligaciones_compra_cartera()}
            else:
                consumo = {"destinoCredito": "vivienda", "valorSolicitado": self.monto,
                           "plazoSolicitado": self.plazo, "aceptacionPreCalculo": True}
            if self._empresa():
                consumo = dict({"empresa": self._empresa()}, **consumo)
            body = {"idCaso": self.caso, "idProducto": ID_PRODUCTO.get(self.slug, "1"),
                    "documento": {"tipo": self.tipo, "numero": self.numero},
                    "tipoAfiliacion": afil,
                    "datosPersona": {"contacto": contacto, "datosFinancieros": financieros},
                    "datosSolicitudConsumo": consumo}
        else:
            body = {"idCaso": self.caso, "tipoSolicitud": "1",
                    "documento": {"tipo": self.tipo, "numero": self.numero},
                    "tipoAfiliacion": afil,
                    "datosPersona": {"contacto": contacto,
                                     "datosPersonales": {"estadoCivil": {
                                         "codigo": "C02", "descripcion": "Casado(a)"}},
                                     "datosFinancieros": {"salario": "3000000",
                                                          "otrosIngresosLaborales": None,
                                                          "ingresosAdicionales": None}}}
        st, cu = self.llamar("request-data", "POST", self.base + "/request-data", body,
                             timeout=120, reintentos=2)
        self.log("request-data -> %s %s" % (st, _texto(cu, 200)))
        return st, cu

    def _check(self):
        body = {"tipo": self.tipo, "numero": self.numero}
        if self.producto == "consumo":
            body["idProducto"] = ID_PRODUCTO.get(self.slug, "1")
        st, cu = self.llamar("check", "POST", self.base + "/check", body, timeout=60,
                             reintentos=2, guardar=False)
        caso = (cu.get("consultarCaso") or {}) if st == 200 and isinstance(cu, dict) else {}
        return st, cu, caso

    def motor_y_oferta(self, espera=240):
        """Lo que hace el front despues de request-data: decision-engine/start,
        esperar el paso de la oferta y pedirla. Devuelve (veredicto, detalle)."""
        # el front espera a que Bizagi procese los datos antes de arrancar el motor
        fin = time.time() + 60
        paso = None
        while time.time() < fin:
            st, cu, caso = self._check()
            paso = caso.get("pasoPendiente")
            if paso != "REQUEST_DATA":
                break
            time.sleep(5)
        self.log("check tras request-data -> %s" % paso)
        st, cu = self.llamar("decision-engine/start", "POST", self.base + "/decision-engine/start",
                             {"idCaso": self.caso}, reintentos=2)
        self.log("decision-engine/start -> %s %s" % (st, _texto(cu, 300)))
        motor_ok = st in (200, 202)
        fin = time.time() + espera
        ultimo = None
        while time.time() < fin:
            time.sleep(self.intervalo)
            st_c, cu_c, caso = self._check()
            paso = caso.get("pasoPendiente") if caso else ("404" if st_c == 404 else st_c)
            if paso != ultimo:
                self.log("check -> %s %s" % (st_c, paso))
                self.pasos.append({"paso": "check", "hora": _hora(), "status": st_c,
                                   "segundos": None, "request": None, "response": cu_c})
                ultimo = paso
            # LOADING_OFFER = Bizagi espera la oferta de UFlow: se sigue esperando
            if (caso and paso not in ("DECISION_ENGINE_START", "LOADING_OFFER", "LOADING")) or \
                    (caso.get("estado") not in (None, "IN_PROGRESS")):
                break
        url_oferta = va.BASE_EXT + "/loans/loan-offer/external/v1/product/%s/request/offer/%s" % (
            self.id_producto_api, self.caso)
        st_o, cu_o = self.llamar("offer", "GET", url_oferta, reintentos=2)
        self.log("offer -> %s %s" % (st_o, _texto(cu_o, 300)))
        self.leer_bizagi()
        donde = self.actividad_trabada() or ""
        if not motor_ok:
            return "MOTOR NO ARRANCA", "decision-engine/start %s %s; check %s; %s" % (
                st, _texto(cu, 250), ultimo, donde)
        if ultimo == "LOADING_OFFER" and st_o != 200:
            return "MOTOR SIN RESPUESTA", "motor %s; check sigue en LOADING_OFFER tras %ss; %s" % (
                st, espera, donde)
        if st_o == 200:
            return "OK HASTA OFERTA", "check %s; oferta %s" % (ultimo, _texto(cu_o, 250))
        return "SIN OFERTA", "motor %s; check %s; offer %s %s; %s" % (
            st, ultimo, st_o, _texto(cu_o, 200), donde)

    def esperar_oferta(self, espera=240):
        """Sin arrancar el motor (ya lo arrancó Bizagi): espera que salga de LOADING_OFFER
        y pide la oferta."""
        fin, ultimo = time.time() + espera, None
        while time.time() < fin:
            st_c, cu_c, caso = self._check()
            paso = caso.get("pasoPendiente") if caso else ("404" if st_c == 404 else st_c)
            if paso != ultimo:
                self.log("check -> %s %s" % (st_c, paso))
                ultimo = paso
            if paso not in ("DECISION_ENGINE_START", "LOADING_OFFER", "LOADING"):
                break
            time.sleep(self.intervalo)
        url_oferta = va.BASE_EXT + "/loans/loan-offer/external/v1/product/%s/request/offer/%s" % (
            self.id_producto_api, self.caso)
        st_o, cu_o = self.llamar("offer", "GET", url_oferta, reintentos=2)
        self.log("offer -> %s %s" % (st_o, _texto(cu_o, 300)))
        self.leer_bizagi()
        if st_o == 200:
            return "OK HASTA OFERTA", "check %s; oferta %s" % (ultimo, _texto(cu_o, 250))
        return ("MOTOR SIN RESPUESTA" if ultimo == "LOADING_OFFER" else "SIN OFERTA",
                "check %s; offer %s %s; %s" % (ultimo, st_o, _texto(cu_o, 200),
                                               self.actividad_trabada() or ""))

    def cancelar(self):
        if not self.caso or self.dejar_caso:
            return None
        import bizagi_cancel_case as bc
        # redirect_stdout cambia sys.stdout para todos los hilos: con el lock
        # los demas no imprimen mientras tanto... ni se pierde lo suyo
        with _bizagi_lock, contextlib.redirect_stdout(io.StringIO()):
            ok = bc.cancelar_request(int(self.caso))
        como = "cancel-request"
        if not ok:   # p. ej. caso ya en Activacion: abortar por Admin de Bizagi
            def abortar(bz):
                filas = bz.casos_admin(self.caso)
                for f in filas:
                    bz.cancelar(f["idCase"], "Diagnostico QA")
                return bool(filas)
            ok = _con_bizagi(abortar) is True
            como = "Admin de Bizagi"
        self.log("caso %s cancelado: %s (%s)" % (self.caso, ok, como))
        self.pasos.append({"paso": "cancelar", "hora": _hora(), "status": ok,
                           "segundos": None, "request": {"idCaso": self.caso}, "response": como})
        return ok

    # --- flujo ---------------------------------------------------------

    def correr(self):
        self.inicio = datetime.now()
        try:
            abiertos = [c for c in self.casos_abiertos() if c.get("motivo")]
            if abiertos:
                self.veredicto = "CASO ABIERTO"
                self.detalle = "; ".join("%s %s (%s)" % (c["caso"], c["estado"], c["motivo"])
                                         for c in abiertos)
                self.log("tiene caso abierto, no se crea otro: %s" % self.detalle)
                return self
            st, cu = self.validate()
            if not self.caso:
                self.veredicto = "VALIDATE FALLA"
                self.detalle = "%s %s" % (st, _texto(cu, 300))
                return self
            llego = self.esperar_request_data()
            paso = (self.check or {}).get("pasoPendiente")
            if not llego and paso in ("DECISION_ENGINE_START", "LOADING_OFFER",
                                      "OFFER_CONFIG_RESULT"):
                # Oferta en firme: Bizagi se salta información personal y va al motor.
                self.veredicto = "SALTA A %s" % paso
                self.detalle = "sin pasar por REQUEST_DATA"
                if self.hasta == "oferta":
                    v, d = self.esperar_oferta()
                    self.veredicto, self.detalle = "%s; %s" % (self.veredicto, v), d
                return self
            if not llego:
                self.leer_bizagi()
                paso = (self.check or {}).get("pasoPendiente")
                reg = _con_bizagi(lambda bz: bz.registro(self.caso)) or {}
                estado = reg.get("kpEstado.sDescripcion") if isinstance(reg, dict) else None
                if reg.get("dFechaFinalizacion") if isinstance(reg, dict) else None:
                    self.veredicto = "CERRADO EN BIZAGI"
                    self.detalle = "%s (%s a %s); check %s" % (
                        estado, reg.get("dFechaCreacion"), reg.get("dFechaFinalizacion"),
                        paso or "404")
                    self.dejar_caso = True          # ya esta cerrado: nada que cancelar
                    return self
                self.veredicto = "TRABADO EN BIZAGI"
                self.detalle = ("check en %s; " % paso if paso else "check 404; ") + \
                    (self.actividad_trabada() or "sin datos de Bizagi")
                st, cu = self.request_data()       # para dejar la respuesta en el reporte
                return self
            sim = None
            if self.producto == "consumo":
                sim = self.quota_simulation()
            st, cu = self.request_data()
            if st not in (200, 202):
                self.veredicto = "REQUEST-DATA FALLA"
                self.detalle = "%s %s" % (st, _texto(cu, 300))
            elif sim and sim[0] != 200 and self.hasta != "oferta":
                self.veredicto = "SIMULADOR FALLA"
                self.detalle = "quota-simulation %s %s; request-data %s" % (
                    sim[0], _texto(sim[1], 250), st)
            elif self.hasta == "oferta":
                # Con --hasta oferta sigue al motor aunque falle el simulador (request-data
                # ya lo acepto): asi se sabe si el motor responde. El front si se queda ahi.
                self.veredicto, self.detalle = self.motor_y_oferta()
                if sim and sim[0] != 200:
                    self.veredicto += " (SIMULADOR FALLA)"
                    self.detalle = "quota-simulation %s %s; %s" % (
                        sim[0], _texto(sim[1], 200), self.detalle)
            else:
                self.veredicto = "OK"
                self.detalle = "llego a REQUEST_DATA y request-data respondio %s" % st
        except KeyboardInterrupt:
            self.veredicto, self.detalle = "INTERRUMPIDO", "Ctrl+C"
            raise
        except Exception as e:
            self.veredicto = self.veredicto or "ERROR DEL SCRIPT"
            self.detalle = self.detalle or repr(e)
        finally:
            self.cancelar()
            self.fin = datetime.now()
        return self

    def a_dict(self):
        return {"documento": self.documento, "producto": self.producto, "slug": self.slug,
                "nit": self.nit, "caso": self.caso, "veredicto": self.veredicto,
                "detalle": self.detalle, "bizagi": self.bizagi, "pasos": self.pasos}


# --- reporte -------------------------------------------------------------

def escribir_reporte(producto, diags, carpeta):
    os.makedirs(carpeta, exist_ok=True)
    with open(os.path.join(carpeta, "resultado.json"), "w", encoding="utf-8") as f:
        json.dump([d.a_dict() for d in diags], f, ensure_ascii=False, indent=1)
    l = ["# Diagnóstico de %s en QA — %s" % (producto.capitalize(),
                                              datetime.now().strftime("%d/%m/%Y %H:%M")),
         "", "Back `platform-test-external` (front `dev.colsubsidio.com/creditos/solicitud`).",
         "", "| Cédula | NIT | Caso | Veredicto | Detalle |", "|---|---|---|---|---|"]
    for d in diags:
        l.append("| %s | %s | %s | **%s** | %s |" % (d.documento, d.nit or "", d.caso or "",
                                                     d.veredicto, (d.detalle or "").replace("|", "/")))
    for d in diags:
        l += ["", "## %s — caso %s — %s" % (d.documento, d.caso or "(sin caso)", d.veredicto)]
        if isinstance(d.bizagi, list) and d.bizagi:
            l += ["", "Bizagi:", "", "| Subproceso | Actividades | Estado |", "|---|---|---|"]
            for b in d.bizagi:
                act = b["actividades"]
                l.append("| %s | %s | %s |" % (b["proceso"], ", ".join(act)
                                               if isinstance(act, list) else act, b["estado"]))
        for p in d.pasos:
            if p["paso"] == "cancelar":
                l += ["", "**Cancelación** %s: %s (%s)" % (p["hora"], p["status"], p["response"])]
                continue
            seg = " en %s s" % p["segundos"] if p["segundos"] is not None else ""
            l += ["", "### %s → %s (%s%s)" % (p["paso"], p["status"], p["hora"], seg)]
            if p["request"] is not None and p["paso"] != "check":
                l += ["", "Request:", "```json", json.dumps(p["request"], ensure_ascii=False,
                                                            indent=1), "```"]
            l += ["", "Response:", "```json" if not isinstance(p["response"], str) else "```",
                  _texto(p["response"], 3000) if isinstance(p["response"], str)
                  else json.dumps(p["response"], ensure_ascii=False, indent=1)[:3000], "```"]
    ruta = os.path.join(carpeta, "resumen.md")
    with open(ruta, "w", encoding="utf-8") as f:
        f.write("\n".join(l) + "\n")
    return ruta


def leer_archivo(ruta):
    """CSV/TXT con cedula y nit (con o sin encabezado, separado por coma, ; o tab)."""
    pares = []
    with open(ruta, encoding="utf-8-sig") as f:
        texto = f.read()
    dialecto = csv.Sniffer().sniff(texto[:2000], delimiters=",;\t") if texto.strip() else None
    for fila in csv.reader(io.StringIO(texto), dialecto) if dialecto else []:
        celdas = [c.strip() for c in fila if c.strip()]
        nums = [c for c in celdas if c.replace("CC:", "").replace("CE:", "").isdigit()]
        if not nums:
            continue          # encabezado
        ced, nit = nums[0], (nums[1] if len(nums) > 1 else None)
        pares.append((ced, nit))
    return pares


def revisar_tasas(ignorar=False, log=print):
    """Antes de crear casos de Consumo: el servicio de tasas que consulta Bizagi en
    "Tasas por Empleador". Si falla, Bizagi termina Tasas en "Fin por reintentos" y
    cierra el caso (27/11, caso 335050). Devuelve True si se puede seguir."""
    ok, st, texto = va.tasas_producto("1")
    log("Servicio de tasas (Apigee tasas/numero/productos/1): %s" % (
        "OK" if ok else "FALLA %s %s" % (st, texto)))
    if ok:
        return True
    if ignorar:
        log("  -> sigo igual (--ignorar-tasas): Bizagi va a terminar Tasas en 'Fin por reintentos'.")
        return True
    log("  -> No creo casos: con las tasas caidas Bizagi cierra el caso de Consumo. "
        "Usa --ignorar-tasas para crearlos igual.")
    return False


def main(argv=None):
    try:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass
    ap = argparse.ArgumentParser(prog="python -m colsubsidio_flow diagnostico",
                                 description=__doc__.split("\n\n")[0])
    ap.add_argument("producto", choices=("consumo", "cupo"))
    ap.add_argument("--documento", action="append", default=[],
                    help="CC:NUMERO; se puede repetir")
    ap.add_argument("--nit", help="NIT de la empresa (Consumo), si el check no lo trae")
    ap.add_argument("--lote", nargs="+", default=[], metavar="CEDULA[:NIT]",
                    help="varias cedulas en paralelo, p. ej. 79909545:8001162172")
    ap.add_argument("--archivo", help="CSV/TXT con columnas cedula,nit")
    ap.add_argument("--slug", choices=tuple(ID_PRODUCTO), default="libre-inversion",
                    help="Consumo: idProducto del request-data (1 o 72)")
    ap.add_argument("--espera", type=int, help="segundos esperando REQUEST_DATA "
                                               "(default 300 Consumo, 180 Cupo)")
    ap.add_argument("--intervalo", type=int, default=20, help="segundos entre checks")
    ap.add_argument("--monto", type=int, default=3000000)
    ap.add_argument("--plazo", type=int, default=24)
    ap.add_argument("--salario", type=int, help="Consumo: salario real (sin otros ingresos); "
                    "con --monto alto sirve para el rechazo del motor por capacidad")
    ap.add_argument("--dejar-caso", action="store_true", help="no cancelar el caso creado")
    ap.add_argument("--hasta", choices=("request-data", "oferta"), default="request-data",
                    help="oferta: despues de request-data arranca el motor "
                         "(decision-engine/start), espera el paso y pide la oferta")
    ap.add_argument("--campana", action="store_true",
                    help="manda en validate la campaña vigente del subproducto, como el front")
    ap.add_argument("--condicion-medica", action="store_true",
                    help="politicas: responde Si a la condicion medica (asegurabilidad)")
    ap.add_argument("--ignorar-tasas", action="store_true",
                    help="Consumo: crear los casos aunque el servicio de tasas de Apigee falle")
    args = ap.parse_args(argv)
    if args.producto == "consumo" and not revisar_tasas(args.ignorar_tasas):
        return 2

    trabajos = [(_doc(d), args.nit) for d in args.documento]
    for item in args.lote:          # 123, 123:NIT, CC:123 o CC:123:NIT
        partes = item.split(":")
        if partes[0].upper() in ("CC", "CE"):
            ced, nit = ":".join(partes[:2]), (partes[2] if len(partes) > 2 else None)
        else:
            ced, nit = partes[0], (partes[1] if len(partes) > 1 else None)
        trabajos.append((_doc(ced), nit or args.nit))
    if args.archivo:
        trabajos += [(_doc(c), n or args.nit) for c, n in leer_archivo(args.archivo)]
    if not trabajos:
        ap.error("falta --documento, --lote o --archivo")

    espera = args.espera or (300 if args.producto == "consumo" else 180)
    auth = {"Authorization": va.token_ciam()}
    diags = [Diagnostico(args.producto, t, n, nit=nit, slug=args.slug, espera=espera,
                         intervalo=args.intervalo, dejar_caso=args.dejar_caso,
                         monto=args.monto, plazo=args.plazo, auth=auth, hasta=args.hasta,
                         campana=args.campana, condicion_medica=args.condicion_medica,
                         salario=args.salario)
             for (t, n), nit in trabajos]
    print("Diagnostico de %s en QA: %d cedula(s), espera %ss" % (args.producto, len(diags), espera))
    bizagi()     # abre la sesion antes de los hilos

    hilos = []
    try:
        if len(diags) == 1:
            diags[0].correr()
        else:
            for d in diags:
                h = threading.Thread(target=d.correr, daemon=True)
                h.start()
                hilos.append(h)
                time.sleep(2)
            for h in hilos:
                while h.is_alive():
                    h.join(1)
    except KeyboardInterrupt:
        print("\nInterrumpido: cancelando los casos creados...")
        for d in diags:
            if d.caso and not d.dejar_caso and not any(p["paso"] == "cancelar" for p in d.pasos):
                d.veredicto = d.veredicto or "INTERRUMPIDO"
                d.cancelar()

    # Con el slug en el nombre y un sufijo si ya existe: dos corridas en paralelo que
    # terminan en el mismo segundo se pisaban el resumen.md (2/12 y 3/12).
    producto = "%s-%s" % (args.producto, args.slug) if args.producto == "consumo" else args.producto
    base = os.path.join(RAIZ, "evidences", "diagnostico_%s_%s" % (
        producto, datetime.now().strftime("%Y-%m-%d_%H%M%S")))
    carpeta, n = base, 2
    while os.path.exists(carpeta):
        carpeta, n = "%s_%d" % (base, n), n + 1
    os.makedirs(carpeta)
    ruta = escribir_reporte(args.producto, diags, carpeta)
    print("\n=== Diagnostico de %s" % args.producto)
    for d in diags:
        print("  %-14s caso %-7s %-18s %s" % (d.documento, d.caso or "-", d.veredicto,
                                             (d.detalle or "")[:160]))
    print("  Reporte: %s" % ruta)
    return 0 if all(d.veredicto == "OK" for d in diags) else 1


if __name__ == "__main__":
    sys.exit(main())
