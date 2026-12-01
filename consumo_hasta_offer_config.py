"""Consumo en QA por API, desde cero hasta offer-config, con ajuste de oferta en el medio.

    python consumo_hasta_offer_config.py CC:1020766803 [--slug libre-inversion]
        [--valor 2000000 --plazo 36] [--sin-ajuste] [--sin-offer-config]

Pasos:
 1. validate -> REQUEST_DATA -> quota-simulation -> request-data -> motor -> oferta
    (colsubsidio_flow.diagnostico con --hasta oferta, sin cancelar el caso).
 2. Lee en Bizagi lo que usa offer-adjustment: idWorkItemRecalculo y sJsonSolicitud
    (limiteReintentos, recalculos).
 3. POST /req-mgr/external/v1/offer-adjustment {idCaso, valor, plazo}, como el modal "Ajustar"
    del front. Por defecto baja el valor 1.000.000 y sube el plazo 12 meses, dentro de los limites
    del front (valor entre el minimo del simulador y el aprobado; plazo entre el aprobado y el maximo).
 4. POST /req-mgr/external/v1/product/1/request/offer-config con el body que arma el front
    (consumerOfferConfigUtils.ts): si el ajuste respondio, con el resultado elegido e idAjusteOferta;
    si no, con la oferta aprobada. Desembolso a la primera entidad de
    /debt-consolidation-entities/disbursement, cuenta de ahorros de prueba, sin debito automatico,
    PEP en false y aceptacion en true. CAMBIA EL CASO.
 5. Retoma y Bizagi despues de cada paso, diagrama del caso y reporte en
    evidences\\consumo_offer_config_<fecha>\\resumen.md.

No cancela el caso (queda abierto para Bizagi).
"""
import argparse
import json
import os
import subprocess
import sys
import time
from datetime import datetime

RAIZ = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, RAIZ)
from colsubsidio_flow import diagnostico as dg  # noqa: E402
from colsubsidio_flow import request_data_bizagi as rb  # noqa: E402

va = dg.va
P = "kmInformacionTramite.kmGestionCreditos.M_InfoSolicitudAfiliado."
XP_BIZAGI = [P + "idWorkItemRecalculo", P + "sJsonSolicitud", "kmInformacionGeneral.kpActividadActual"]
CUENTA_PRUEBA = "3001234567"   # numero ficticio de QA (el mismo que escribe el E2E)


def ahora():
    return time.strftime("%H:%M:%S")


def leer_bizagi(caso):
    try:
        d = rb.leer(int(caso), XP_BIZAGI)
    except Exception as e:  # noqa: BLE001
        return {"error": str(e)}
    out = {"idWorkItemRecalculo": d.get(XP_BIZAGI[0]), "actividad": d.get(XP_BIZAGI[2])}
    try:
        js = json.loads(d.get(XP_BIZAGI[1]) or "{}")
        out["limiteReintentos"] = js.get("limiteReintentos")
        out["recalculos"] = js.get("recalculos")
        out["calculoCredito"] = js.get("calculoCredito")
    except ValueError:
        out["sJsonSolicitud"] = d.get(XP_BIZAGI[1])
    return out


def ultima_respuesta(d, paso):
    for p in reversed(d.pasos):
        if p["paso"] == paso:
            return p["status"], p["response"]
    return None, None


def aplicar_ajuste(oferta, r):
    """applyAdjustmentResult del front (offerAdjustmentUtils.ts)."""
    o = dict(oferta)
    op = dict(oferta["opcionesPago"][0])
    o.update({"idAjusteOferta": r.get("id"), "montoAprobado": r.get("valorSolicitado"),
              "valorAprobadoConFGA": r.get("valorConFga"), "seguros": r.get("seguros"),
              "valorADesembolsar": r.get("valorADesembolsar")})
    if oferta.get("comisionFGA") is not None:
        o["comisionFGA"] = r.get("comisionFga")
    if oferta.get("cargoFijoFGAMujeres") is not None and r.get("fgaDiferido") is not None:
        o["cargoFijoFGAMujeres"] = r.get("fgaDiferido")
    op.update({"cantidadCuotas": r.get("plazo"), "monto": r.get("cuota"),
               "tasaNMV": r.get("tasaNMV"), "tasaEA": r.get("tasaEA")})
    o["opcionesPago"] = [op]
    return o


def body_offer_config(caso, oferta, entidad):
    """getConsumerOfferConfigRequestData del front (consumerOfferConfigUtils.ts), Libre
    Inversion / Mujeres: sin obligaciones ni remanente."""
    op = oferta["opcionesPago"][0]
    return {
        "idCaso": str(caso),
        "producto": {"idProducto": op["idProducto"], "nombreProducto": op["nombreProducto"],
                     "idAjusteOferta": oferta.get("idAjusteOferta")},
        "oferta": {"cuotaFija": True, "valorCuota": op["monto"], "montoOferta": oferta["montoAprobado"],
                   "plazoMeses": op["cantidadCuotas"], "valorFGA": oferta.get("comisionFGA") or 0,
                   "valorFGADiferido": oferta.get("cargoFijoFGAMujeres") or 0,
                   "valorDesembolso": oferta.get("valorADesembolsar") or oferta["montoAprobado"],
                   "valorDeuda": oferta["valorAprobadoConFGA"], "valorSeguros": oferta["seguros"],
                   "tasaNMV": op["tasaNMV"], "tasaEA": op["tasaEA"]},
        "obligacionesFinancieras": [],
        "remanente": None,
        # Igual que el front del 30/11 (202 en 336995): codigoEntidad = identificacionEmpresa de
        # disbursement (800037800 para Banco Agrario), no codigoEntidad (ECC399) ni id (UUID), y
        # tipoCuenta en minuscula. Con ECC399/"Ahorros" el back responde 500 LRM0002.
        "desembolso": {"codigoEntidad": entidad.get("identificacionEmpresa") or entidad.get("codigoEntidad")
                                        or entidad["id"],
                       "nombreEntidad": entidad["nombreEmpresa"],
                       "tipoCuenta": "ahorros", "numeroCuenta": CUENTA_PRUEBA, "titularidad": True},
        "debitoAutomatico": {"autorizaDebito": False, "cuentaDebito": None, "codigoEntidad": None,
                             "nombreEntidad": None, "tipoCuenta": None, "numeroCuenta": None,
                             "titularidad": None},
        "datosPep": {"manejaRecursosPublicos": False, "ejercePoderPolitico": False,
                     "reconocimientoPublico": False},
        "aceptacion": {"autorizaFirmaDocumentos": True},
    }


def checks(d, etiqueta, n=3, pausa=10):
    out = []
    for i in range(n):
        st, cu, c = d._check()
        det = "" if st == 200 else dg._texto(cu, 300)
        d.log("check (%s) -> %s %s %s" % (etiqueta, st, c.get("pasoPendiente"), det))
        out.append({"hora": ahora(), "status": st, "paso": c.get("pasoPendiente"), "detalle": det})
        d.pasos.append({"paso": "check (%s)" % etiqueta, "hora": ahora(), "status": st,
                        "segundos": None, "request": None, "response": cu})
        if i < n - 1:
            time.sleep(pausa)
    return out


def fmt(x, n=4000):
    s = x if isinstance(x, str) else json.dumps(x, ensure_ascii=False, indent=1)
    return s if len(s) <= n else s[:n] + "\n..."


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("documento")
    ap.add_argument("--slug", default="libre-inversion")
    ap.add_argument("--valor", type=int)
    ap.add_argument("--plazo", type=int)
    ap.add_argument("--sin-ajuste", action="store_true")
    ap.add_argument("--sin-offer-config", action="store_true")
    ap.add_argument("--caso", help="seguir un caso que ya existe desde su paso (DECISION_ENGINE_START, "
                                   "LOADING_OFFER u OFFER_CONFIG_RESULT) en vez de crear uno")
    ap.add_argument("--nit", help="NIT de la empresa si el check no lo trae (solo dependiente)")
    ap.add_argument("--ignorar-tasas", action="store_true",
                    help="crear el caso aunque el servicio de tasas de Apigee falle")
    a = ap.parse_args()
    tipo, numero = dg._doc(a.documento)
    if not dg.revisar_tasas(a.ignorar_tasas):
        sys.exit(2)

    carpeta = os.path.join(RAIZ, "evidences", "consumo_offer_config_%s" % datetime.now().strftime("%Y-%m-%d_%H%M%S"))
    os.makedirs(carpeta, exist_ok=True)
    d = dg.Diagnostico("consumo", tipo, numero, nit=a.nit, slug=a.slug, dejar_caso=True, hasta="oferta",
                       log=lambda t: print(t, flush=True))
    r = {"documento": a.documento, "slug": a.slug, "inicio": ahora()}

    # 1. hasta la oferta (o seguir un caso que ya existe con --caso)
    if a.caso:
        d.caso = str(a.caso)
        st_c, cu_c, c = d._check()
        d.check = c
        paso = c.get("pasoPendiente")
        d.log("caso %s existente: check %s %s" % (d.caso, st_c, paso))
        if paso == "DECISION_ENGINE_START":
            d.veredicto, d.detalle = d.motor_y_oferta()
        elif paso in ("LOADING_OFFER", "OFFER_CONFIG_RESULT"):
            d.veredicto, d.detalle = d.esperar_oferta()
        else:
            d.veredicto, d.detalle = "PASO NO SOPORTADO", "check %s %s" % (st_c, paso)
    else:
        d.correr()
    r.update({"caso": d.caso, "veredicto_oferta": d.veredicto, "detalle_oferta": d.detalle})
    st_o, oferta = ultima_respuesta(d, "offer")
    oferta = (oferta or {}).get("obtenerOfertaCredito") if st_o == 200 and isinstance(oferta, dict) else None
    r["oferta"] = oferta
    if not oferta:
        print("No hay oferta: %s %s" % (d.veredicto, d.detalle))
    else:
        # 2. Bizagi antes del ajuste
        r["bizagi_antes"] = leer_bizagi(d.caso)
        d.log("Bizagi antes del ajuste: idWorkItemRecalculo=%s, limiteReintentos=%s, recalculos=%s" % (
            r["bizagi_antes"].get("idWorkItemRecalculo"), r["bizagi_antes"].get("limiteReintentos"),
            json.dumps(r["bizagi_antes"].get("recalculos"), ensure_ascii=False)))
        r["checks_oferta"] = checks(d, "con oferta", n=1)

        # 3. ajuste de oferta
        aprobado, cuotas = oferta["montoAprobado"], oferta["opcionesPago"][0]["cantidadCuotas"]
        lim = ((d.check or {}).get("datosAdicionales") or {}).get("parametrosCalculo") or {}
        valor = a.valor or int(max(lim.get("valorMinimo") or 1000000, aprobado - 1000000))
        plazo = a.plazo or int(min(lim.get("plazoMaximo") or 60, cuotas + 12))
        oferta_final = oferta
        if not a.sin_ajuste:
            body = {"idCaso": str(d.caso), "valor": valor, "plazo": plazo}
            t = time.time()
            st, cu = d.llamar("offer-adjustment", "POST", va.BASE_EXT + "/loans/req-mgr/external/v1/offer-adjustment",
                              body, timeout=120, reintentos=1)
            d.log("offer-adjustment %s -> %s en %.1f s %s" % (body, st, time.time() - t, dg._texto(cu, 500)))
            r["ajuste"] = {"request": body, "status": st, "response": cu}
            res = (((cu or {}).get("ajusteOferta") or {}).get("resultadosAjustes") or []) \
                if st == 200 and isinstance(cu, dict) else []
            elegido = next((x for x in reversed(res) if x.get("valorSolicitado") == valor
                            and x.get("plazo") == plazo), res[-1] if res else None)
            if elegido and elegido.get("cuota") is not None:
                oferta_final = aplicar_ajuste(oferta, elegido)
                r["ajuste"]["elegido"] = elegido
            r["bizagi_despues_ajuste"] = leer_bizagi(d.caso)
            r["checks_ajuste"] = checks(d, "tras ajuste", n=2)

        # 4. offer-config
        if not a.sin_offer_config:
            st_e, ents = d.llamar("disbursement", "GET",
                                  va.BASE_EXT + "/loans/eligibility/external/v1/debt-consolidation-entities/disbursement",
                                  reintentos=2)
            entidad = ents[0] if st_e == 200 and isinstance(ents, list) and ents else \
                {"id": "sin-entidad", "nombreEmpresa": "SIN ENTIDAD"}
            body = body_offer_config(d.caso, oferta_final, entidad)
            t = time.time()
            st, cu = d.llamar("offer-config", "POST", d.base + "/offer-config", body, timeout=120, reintentos=1)
            d.log("offer-config -> %s en %.1f s %s" % (st, time.time() - t, dg._texto(cu, 500)))
            r["offer_config"] = {"request": body, "status": st, "response": cu,
                                 "con_ajuste": oferta_final is not oferta}
            r["checks_offer_config"] = checks(d, "tras offer-config", n=4, pausa=15)
            r["bizagi_final"] = leer_bizagi(d.caso)

    # 5. Bizagi y reporte
    try:
        sal = subprocess.run([sys.executable, os.path.join(RAIZ, "bizagi_diagrama.py"), str(d.caso)],
                             capture_output=True, text=True, encoding="utf-8", timeout=300, cwd=RAIZ,
                             env=dict(os.environ, PYTHONIOENCODING="utf-8", PYTHONUTF8="1"))
        r["diagrama"] = sal.stdout.strip().splitlines()[-6:]
        seg = subprocess.run([sys.executable, os.path.join(RAIZ, "bizagi_seguimiento.py"), str(d.caso)],
                             capture_output=True, text=True, encoding="utf-8", timeout=300, cwd=RAIZ,
                             env=dict(os.environ, PYTHONIOENCODING="utf-8", PYTHONUTF8="1"))
        r["seguimiento"] = seg.stdout
    except Exception as e:  # noqa: BLE001
        r["diagrama"] = ["error: %s" % e]
    r["fin"] = ahora()
    json.dump({"resumen": r, "pasos": d.pasos}, open(os.path.join(carpeta, "resultado.json"), "w", encoding="utf-8"),
              ensure_ascii=False, indent=1, default=str)
    escribir_md(carpeta, r, d)
    print("\nReporte: %s" % os.path.join(carpeta, "resumen.md"))


def escribir_md(carpeta, r, d):
    L = ["# Consumo hasta offer-config en QA — %s" % datetime.now().strftime("%d/%m/%Y %H:%M"), "",
         "Back `platform-test-external` (front `dev.colsubsidio.com/creditos/solicitud`). "
         "Cédula %s, %s, caso **%s** (queda abierto)." % (r["documento"], r["slug"], r.get("caso")), "",
         "| Paso | Resultado |", "|---|---|",
         "| Hasta la oferta | %s |" % (r.get("veredicto_oferta") or "")]
    if r.get("ajuste"):
        aj = r["ajuste"]
        L.append("| offer-adjustment %s | %s %s |" % (json.dumps(aj["request"]), aj["status"],
                                                      dg._texto(aj["response"], 250).replace("|", "/")))
    if r.get("offer_config"):
        oc = r["offer_config"]
        L.append("| offer-config (%s) | %s %s |" % ("con el ajuste" if oc["con_ajuste"] else "con la oferta aprobada",
                                                    oc["status"], dg._texto(oc["response"], 250).replace("|", "/")))
        L.append("| Retoma después | %s |" % ", ".join("%s %s %s" % (c["hora"], c["status"], c["paso"] or c["detalle"][:80])
                                                    for c in r.get("checks_offer_config", [])))
    L += ["", "## Oferta", "```json", fmt(r.get("oferta")), "```"]
    for k, t in (("bizagi_antes", "Bizagi antes del ajuste"), ("bizagi_despues_ajuste", "Bizagi después del ajuste"),
                 ("bizagi_final", "Bizagi después de offer-config")):
        if r.get(k):
            L += ["", "## %s" % t, "```json", fmt(r[k]), "```"]
    if r.get("ajuste"):
        L += ["", "## offer-adjustment", "Request:", "```json", fmt(r["ajuste"]["request"]), "```",
              "Response (%s):" % r["ajuste"]["status"], "```json", fmt(r["ajuste"]["response"]), "```"]
    if r.get("offer_config"):
        L += ["", "## offer-config", "Request:", "```json", fmt(r["offer_config"]["request"]), "```",
              "Response (%s):" % r["offer_config"]["status"], "```json", fmt(r["offer_config"]["response"]), "```"]
    L += ["", "## Bizagi", "```", "\n".join(r.get("diagrama") or []), "", (r.get("seguimiento") or "")[:6000], "```",
          "", "## Todos los pasos", ""]
    for p in d.pasos:
        L.append("- %s %s → %s%s" % (p["hora"], p["paso"], p["status"],
                                    " (%.1f s)" % p["segundos"] if p.get("segundos") else ""))
    open(os.path.join(carpeta, "resumen.md"), "w", encoding="utf-8").write("\n".join(L) + "\n")


if __name__ == "__main__":
    main()
