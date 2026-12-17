"""Smoke de credito en QA (dev.colsubsidio.com): los 3 subproductos de Consumo y
Cupo de credito, un caso feliz por cada uno, sobre el E2E de tests/e2e_test.py.

  python -m colsubsidio_flow smoke                      los 4 flujos, headless
  python -m colsubsidio_flow smoke --solo LI,CUPO       solo esos
  python -m colsubsidio_flow smoke --en-vivo            ventana visible, uno tras otro
  python -m colsubsidio_flow smoke --prevalidar         solo elige cedulas, no crea casos
  python -m colsubsidio_flow smoke --documento LI=CC:123   fuerza la cedula de un flujo

  python -m colsubsidio_flow smoke --sin-cuenta         LI y MU paran en la oferta

  LI    Libre Inversion     CDC   Compra de Cartera
  MU    Mujeres             CUPO  Cupo de credito (escenario originacion)

Los 4 van hasta la pantalla final. LI y MU pasan por Informacion para
desembolso, donde el E2E llena un numero de cuenta ficticio (CAMPOS de
tests/e2e_test.py). Con --sin-cuenta esos dos paran antes, en la oferta; CDC sin
excedente y CUPO no piden cuenta.

Por cada flujo se toma la primera cedula de FLUJOS que cumpla todo en vivo
(prevalidar_qa; Cupo, ademas, sin campana), sin repetirla entre flujos: el
socket del front se identifica por documento. Al terminar se cancela el caso
que creo la corrida y se comprueba que la cedula quede libre.

Resultado de cada flujo:
  PASA        llego a la meta sin fallas (en la oferta: OFFER_RESULT OK y el GET
              de la oferta en 200)
  FALLA       algo del flujo fallo
  DATA        el flujo respondio, pero el motor rechazo o mando a Zona Gris esa
              cedula: repetir con otra antes de reportar. Si el front dice Zona
              Gris pero en Bizagi UFlow respondio OK, es FALLA (Cupo, 17/12)
  SIN DATA    ninguna cedula cumple: no se corrio
Sale con codigo 0 solo si todos PASAN.
"""
import argparse
import datetime as dt
import glob
import json
import os
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor

from . import _rutas

RAIZ = _rutas._RAIZ
EVID = os.path.join(RAIZ, "evidences")
OFERTA = "personalizacion-oferta"
TOPE_S = 25 * 60            # por flujo; lo normal son 3 a 5 min

# id -> producto del E2E, hasta donde llega y cedulas en orden de preferencia
FLUJOS = {
    "LI": {"nombre": "Libre Inversion", "slug": "libre-inversion",
           "hasta": "fin", "pide_cuenta": True,
           "cedulas": ("CC:1020766803", "CC:31954943", "CC:79909545")},
    "MU": {"nombre": "Mujeres", "slug": "mujeres", "hasta": "fin", "pide_cuenta": True,
           "cedulas": ("CC:52536887", "CC:52383555", "CC:1014195847")},
    "CDC": {"nombre": "Compra de Cartera", "slug": "compra-de-cartera", "hasta": "fin",
            "cedulas": ("CC:52812754", "CC:1014195847", "CC:31954943")},
    "CUPO": {"nombre": "Cupo de credito", "slug": None, "hasta": "fin",
             "cedulas": ("CC:1000000015", "CC:52335676", "CC:1000000008")},
}


def meta(fid, sin_cuenta):
    """Hasta donde va el flujo (el --hasta del E2E)."""
    flujo = FLUJOS[fid]
    return OFERTA if sin_cuenta and flujo.get("pide_cuenta") else flujo["hasta"]


def _hora():
    return dt.datetime.now().strftime("%H:%M:%S")


# -- cedulas
def elegir(bz, fid, usadas, forzada=None):
    """(documento o None, motivos de las descartadas)."""
    import prevalidar_qa
    from . import escenarios_cupo as esc
    descartes = []
    for doc in ([forzada] if forzada else FLUJOS[fid]["cedulas"]):
        if doc in usadas:
            continue
        tipo, numero = doc.split(":")
        try:
            if fid == "CUPO":
                sirve, motivo, _crear = esc.revisar_cedula(bz, "originacion", tipo, numero)
            else:
                motivos, _partes = prevalidar_qa.revisar(bz, tipo, numero, "consumo")
                sirve, motivo = not motivos, "; ".join(motivos)
        except Exception as e:
            sirve, motivo = False, "error: %s" % str(e).strip().split("\n")[0]
        print("  %-5s %-14s %s" % (fid, doc, "APTA" if sirve else "no: " + motivo), flush=True)
        if sirve:
            return doc, descartes
        descartes.append("%s: %s" % (doc, motivo))
    return None, descartes


# -- corrida
def comando(fid, documento, en_vivo, hasta):
    flujo = FLUJOS[fid]
    cmd = [sys.executable, "-m", "colsubsidio_flow", "e2e", "--documento", documento,
           "--ambiente", "cert", "--rapido", "--hasta", hasta]
    cmd += ["--lento", "500"] if en_vivo else ["--headless"]
    if flujo["slug"]:
        return cmd + ["--entrada", "consumo", "--slug", flujo["slug"]]
    # el cierre lo hace el smoke, igual para los cuatro flujos
    return cmd + ["--escenario", "originacion", "--dejar-caso"]


def _evidencias(fid, documento):
    patron = "e2e_%s_%s_*" % (FLUJOS[fid]["slug"] or "cupo", documento.split(":")[1])
    return set(glob.glob(os.path.join(EVID, patron)))


def _red(carpeta):
    try:
        with open(os.path.join(carpeta, "red_completa.jsonl"), encoding="utf-8") as f:
            return [json.loads(linea) for linea in f if linea.strip()]
    except (OSError, ValueError):
        return []


def _hubo(red, metodo, fragmento, status):
    return any(r.get("metodo") == metodo and fragmento in (r.get("url") or "")
               and r.get("status") == status for r in red)


def evaluar(hasta, carpeta):
    """El resultado del smoke a partir de validador.json y red_completa.jsonl."""
    r = {"resultado": "FALLA", "fallas": [], "carpeta": carpeta}
    try:
        with open(os.path.join(carpeta or "", "validador.json"), encoding="utf-8") as f:
            v = json.load(f)
    except (OSError, ValueError):
        r["fallas"].append("El E2E no dejo validador.json (ver el log)")
        return r
    red = _red(carpeta)
    r.update(veredicto=v.get("veredicto"), caso=v.get("caso"), caso_previo=v.get("caso_previo"),
             llego_a=v.get("llego_a"), duracion_s=v.get("duracion_s"),
             reporte=os.path.join(carpeta, "reporte.html"))
    r["creo_caso"] = bool(v.get("caso") and not v.get("caso_previo") and any(
        x.get("metodo") == "POST" and "/request/validate" in (x.get("url") or "")
        and str(x.get("status")).startswith("2") for x in red))
    r["fallas"] = ["[%s] %s" % (x.get("seccion"), x.get("mensaje"))
                   for x in v.get("lineas") or [] if x.get("marca") == "FAIL"]
    if v.get("veredicto") in ("RECHAZO DEL MOTOR", "ZONA GRIS"):
        r["resultado"] = "DATA"
        return r
    if hasta == OFERTA and r["llego_a"] == OFERTA:
        # el E2E se detiene al llegar a la oferta y no revisa sus servicios: aqui si
        oferta = [x.get("mensaje") or "" for x in v.get("lineas") or []
                  if x.get("seccion") == OFERTA
                  and (x.get("mensaje") or "").startswith("Resultado del motor")]
        estado = oferta[-1].split("OFFER_RESULT ")[-1].split(")")[0] \
            if oferta and "OFFER_RESULT " in oferta[-1] else None
        if estado in ("FAIL", "CASE_FOR_REVIEW"):
            # el OFFER_RESULT que no es OK es la respuesta del motor, no una falla del flujo
            r["fallas"] = [f for f in r["fallas"] if "Socket OFFER_RESULT" not in f]
        if estado in ("FAIL", "CASE_FOR_REVIEW") and not r["fallas"]:
            r["resultado"] = "DATA"
            r["veredicto"] = "OFFER_RESULT %s" % estado
            return r
        if estado != "OK":
            r["fallas"].append("El socket no entrego OFFER_RESULT OK (%s)" % estado)
        if not _hubo(red, "GET", "/request/offer/", 200):
            r["fallas"].append("GET /request/offer/ no respondio 200")
    if not r["fallas"] and v.get("veredicto") in ("PASA", "PASA CON CONOCIDOS"):
        r["resultado"] = "PASA"
    return r


def correr(fid, documento, salida, en_vivo, hasta):
    log = os.path.join(salida, "%s_%s.log" % (fid, documento.split(":")[1]))
    cmd = comando(fid, documento, en_vivo, hasta)
    antes = _evidencias(fid, documento)
    print("[%s] %-5s empieza con %s" % (_hora(), fid, documento), flush=True)
    vencio = False
    with open(log, "w", encoding="utf-8") as f:
        f.write("$ %s\n" % " ".join(cmd))
        f.flush()
        try:
            subprocess.call(cmd, cwd=RAIZ, stdout=f, stderr=subprocess.STDOUT, timeout=TOPE_S,
                            env=dict(os.environ, PYTHONIOENCODING="utf-8", PYTHONUTF8="1"))
        except subprocess.TimeoutExpired:
            vencio = True
    nuevas = sorted(_evidencias(fid, documento) - antes)
    r = evaluar(hasta, nuevas[-1] if nuevas else None)
    if vencio:
        r["resultado"] = "FALLA"
        r["fallas"].append("El E2E paso de %d min y se corto" % (TOPE_S // 60))
    r["log"] = log
    print("[%s] %-5s %s (llego a %s, caso %s)" % (_hora(), fid, r["resultado"], r.get("llego_a"),
                                                   r.get("caso")), flush=True)
    return r


# -- cierre
def respuesta_uflow(bz, caso):
    """Lo que UFlow le respondio a Bizagi (OK, ZONA_GRIS, MANUAL...), o None."""
    import bizagi_seguimiento
    for tabla in bizagi_seguimiento.leer(bz, caso)["tablas"]:
        for fila in tabla["filas"]:
            valores = [str(v or "").strip() for v in fila.values()]
            if any("resultado de oferta desde uflow" in v.lower() for v in valores) \
                    and "Integraciones" in tabla["nombre"]:
                return next((v for v in valores[1:] if v), None)
    return None


def contrastar_motor(bz, r):
    """Un DATA con UFlow en OK no es la cedula: Bizagi no siguio a la oferta."""
    if r["resultado"] != "DATA" or not r.get("caso"):
        return
    try:
        r["uflow"] = respuesta_uflow(bz, r["caso"])
    except Exception as e:
        r["uflow"] = "no se pudo leer: %s" % str(e).strip().split("\n")[0]
    if r["uflow"] == "OK":
        r["resultado"] = "FALLA"
        r["fallas"].append("UFlow respondio OK, pero el caso no siguio a la oferta (front: %s)"
                           % r.get("veredicto"))


def cerrar(bz, r):
    """Cancela en Bizagi solo el caso que creo esta corrida y mira que la cedula
    quede libre. Devuelve el texto para el resumen."""
    tipo, numero = r["documento"].split(":")
    texto = "sin caso propio"
    try:
        if r.get("creo_caso"):
            principal = next((f for f in bz.casos_admin(r["caso"]) if not f["subproceso"]), None)
            if principal is None:
                texto = "caso %s ya no estaba en curso" % r["caso"]
            else:
                bz.cancelar(principal["idCase"], "Smoke: limpieza")
                texto = "caso %s %s" % (r["caso"], "SIGUE EN CURSO" if bz.casos_admin(r["caso"])
                                        else "cancelado")
        abiertos = bz.casos_que_bloquean(tipo, numero)
        if abiertos:
            texto += "; la cedula queda con caso en curso: " + ", ".join(
                "%s (%s)" % (c["caso"], c["estado"]) for c in abiertos)
        else:
            texto += "; cedula libre"
    except Exception as e:
        texto += "; no se pudo comprobar en Bizagi: %s" % str(e).strip().split("\n")[0]
    return texto


def resumen(resultados, salida):
    pasan = sum(r["resultado"] == "PASA" for r in resultados)
    filas = ["# Smoke de credito en QA (%s)" % dt.datetime.now().strftime("%Y-%m-%d %H:%M"), "",
             "%d de %d flujos pasan." % (pasan, len(resultados)), "",
             "| Flujo | Resultado | Cedula | Caso | Meta | Llego a | Tiempo | Cierre |",
             "|---|---|---|---|---|---|---|---|"]
    for r in resultados:
        filas.append("| %s | %s | %s | %s | %s | %s | %s | %s |" % (
            r["nombre"], r["resultado"], r.get("documento") or "-", r.get("caso") or "-", r["hasta"],
            r.get("llego_a") or "-", "%s s" % r["duracion_s"] if r.get("duracion_s") else "-",
            r.get("cierre") or "-"))
    for r in resultados:
        filas += ["", "## %s: %s" % (r["nombre"], r["resultado"])]
        if r.get("veredicto"):
            filas.append("- Veredicto del E2E: %s" % r["veredicto"])
        if r.get("uflow"):
            filas.append("- UFlow respondio a Bizagi: %s" % r["uflow"])
        filas += ["- FALLA: %s" % f for f in r.get("fallas") or []]
        filas += ["- Cedula descartada: %s" % d for d in r.get("descartes") or []]
        if r.get("reporte"):
            filas.append("- Reporte: %s" % r["reporte"])
        if r.get("log"):
            filas.append("- Log: %s" % r["log"])
    with open(os.path.join(salida, "resumen.md"), "w", encoding="utf-8") as f:
        f.write("\n".join(filas) + "\n")
    with open(os.path.join(salida, "resultado.json"), "w", encoding="utf-8") as f:
        json.dump(resultados, f, ensure_ascii=False, indent=2)
    return pasan == len(resultados)


def _forzadas(textos, ap):
    salida = {}
    for texto in textos or []:
        fid, _, doc = texto.partition("=")
        tipo, _, numero = doc.upper().partition(":")
        if fid.upper() not in FLUJOS or tipo not in ("CC", "CE") or not numero.isdigit():
            ap.error("--documento espera FLUJO=CC:NUMERO, llego %r" % texto)
        salida[fid.upper()] = "%s:%s" % (tipo, numero)
    return salida


def main(argv=None):
    ap = argparse.ArgumentParser(prog="python -m colsubsidio_flow smoke", description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--solo", metavar="IDS", help="flujos separados por coma: %s" % ",".join(FLUJOS))
    ap.add_argument("--documento", action="append", metavar="FLUJO=CC:N",
                    help="cedula para ese flujo, en vez de las de FLUJOS; se puede repetir")
    ap.add_argument("--paralelo", type=int, default=4)
    ap.add_argument("--en-vivo", action="store_true", help="ventana visible, un flujo tras otro")
    ap.add_argument("--prevalidar", action="store_true", help="solo elige cedulas; no crea casos")
    ap.add_argument("--sin-cuenta", action="store_true",
                    help="LI y MU paran en la oferta, antes de la pantalla que pide la cuenta bancaria")
    a = ap.parse_args(argv)
    try:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    except AttributeError:
        pass
    ids = [i.strip().upper() for i in a.solo.split(",")] if a.solo else list(FLUJOS)
    if any(i not in FLUJOS for i in ids):
        ap.error("--solo acepta %s" % ",".join(FLUJOS))
    forzadas = _forzadas(a.documento, ap)

    import bizagi_api
    import validaciones_api as va
    for producto, nombre in (("1", "Consumo"), ("2", "Cupo")):
        ok, status, texto = va.tasas_producto(producto)
        if not ok:
            print("AVISO: el servicio de tasas de %s falla (%s %s)" % (nombre, status, texto))
    bz = bizagi_api.Bizagi()
    bz.asegurar()
    print("Cedulas:", flush=True)
    usadas, resultados = set(forzadas.values()), []
    for fid in ids:
        doc, descartes = elegir(bz, fid, usadas - {forzadas.get(fid)}, forzadas.get(fid))
        if doc:
            usadas.add(doc)
        resultados.append({"id": fid, "nombre": FLUJOS[fid]["nombre"], "hasta": meta(fid, a.sin_cuenta),
                           "documento": doc, "descartes": descartes, "resultado": "SIN DATA"})
    if a.prevalidar:
        return 0 if all(r["documento"] for r in resultados) else 1

    salida = os.path.join(EVID, "smoke_%s" % dt.datetime.now().strftime("%Y-%m-%d_%H%M%S"))
    os.makedirs(salida)
    print("\nSalida: %s" % salida, flush=True)
    por_correr = [r for r in resultados if r["documento"]]
    with ThreadPoolExecutor(max_workers=1 if a.en_vivo else max(1, a.paralelo)) as ex:
        for r, nuevo in zip(por_correr, ex.map(
                lambda x: correr(x["id"], x["documento"], salida, a.en_vivo, x["hasta"]), por_correr)):
            r.update(nuevo)
    bz.asegurar()
    for r in por_correr:
        contrastar_motor(bz, r)
        r["cierre"] = cerrar(bz, r)
    ok = resumen(resultados, salida)

    print("\n=== Smoke: %s" % ("PASA" if ok else "NO PASA"))
    for r in resultados:
        print("  %-18s %-9s %-14s caso %-7s llego a %-23s %s" % (
            r["nombre"], r["resultado"], r["documento"] or "-", r.get("caso") or "-",
            r.get("llego_a") or "-", r.get("cierre") or ""))
        for f in r.get("fallas") or []:
            print("      - %s" % f[:300])
    print("  Resumen: %s" % os.path.join(salida, "resumen.md"))
    return 0 if ok else 1
