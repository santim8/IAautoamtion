"""Prevalidacion en QA (dev.colsubsidio.com, back platform-test-*) de cedulas
para un E2E de Cupo o de Consumo. Solo lee: no crea casos.

  python prevalidar_qa.py 123 CC:456 CE:789 [--producto cupo|consumo]

Por cedula: SAP v2, ASCARD v2 y SIIF como los llama el front (con
grupoProducto), la SAP interna que corre Bizagi, el numero de tarjeta
multiservicio (sin el, Bizagi falla el caso de Cupo y el de Consumo: 27/11, caso
334851 "Solicitud fallida por servicios de validacion"), la novedad de ASCARD y
los casos en curso en el Bizagi de QA (/request/check da 404 en QA y no sirve
para eso). La ultima columna dice APTA o por que no.

Antes de las cedulas revisa el servicio de tasas de Apigee que consulta Bizagi en
"Tasas por Empleador": si no da 200, avisa que los casos de Consumo se van a caer.

En Consumo, ASCARD también descarta: el 3/12 el front de QA ya lo llama y, con
INVALID_REQUIREMENTS "Afiliado con cupo activo" (tarjeta en estado restringido,
la letra va en la descripción), corta en validaciones con "¡Lo sentimos! No podemos
continuar" (E2E de 52970147). Bizagi, en cambio, deja pasar esos casos.
"""
import argparse
import json
import re
import sys

import bizagi_api
import validaciones_api as va

ELIG = va.BASE_EXT + "/loans/eligibility/external"
TIPOS = {"CC": "CO1C", "CE": "CO1E"}
NOVEDAD = {1: "originacion", 2: "aumento", 3: "reactivacion"}


def documento(texto):
    m = re.match(r"^(CC|CE)?[:\s]*(\d+)$", texto.strip(), re.I)
    if not m:
        raise SystemExit("Documento no valido: %s" % texto)
    return (m.group(1) or "CC").upper(), m.group(2)


def resultado(status, cuerpo):
    res = cuerpo.get("resultadoValidacion") if isinstance(cuerpo, dict) else None
    if status == 200 and isinstance(res, dict):
        error = res.get("datosError") or {}
        motivo = error.get("reglaErrorValidacion") or error.get("descripcionErrorValidacion") \
            or error.get("codigoErrorValidacion") or ""
        return res.get("estado"), motivo, res
    texto = cuerpo if isinstance(cuerpo, str) else json.dumps(cuerpo, ensure_ascii=False)
    return "HTTP %s" % status, texto[:100], None


def revisar(bz, tipo, numero, producto, detalle=None):
    """(motivos, partes). Con `detalle` (un dict) deja ahi lo que sirve para
    elegir la cedula de un escenario: novedad = tipoSolicitud de ASCARD (1, 2
    o 3) cuando ASCARD da OK."""
    detalle = {} if detalle is None else detalle
    doc = {"tipo": TIPOS[tipo], "numero": numero}
    body = {"documento": doc, "grupoProducto": "CUPO" if producto == "cupo" else "CONSUMO"}
    if producto == "consumo":
        body["idProducto"] = "1"
    auth = {"Authorization": va.token_ciam()}
    partes, motivos = [], []
    for nombre, ruta in (("SAP", "/v2/affiliation-validations"),
                         ("ASCARD", "/v2/card-validations"),
                         ("SIIF", "/v1/product-validations")):
        estado, motivo, res = resultado(*va._curl("POST", ELIG + ruta, headers=auth,
                                                   body=body, timeout=60))
        extra = ""
        if nombre == "SAP" and res:
            extra = " %s" % ((res.get("datosAdicionales") or {}).get("tipoAfiliacion") or "")
        if nombre == "ASCARD" and res and estado == "OK":
            extra = " %s" % NOVEDAD.get(res.get("tipoSolicitud"), res.get("tipoSolicitud"))
            try:
                detalle["novedad"] = int(res.get("tipoSolicitud"))
            except (TypeError, ValueError):
                detalle["novedad"] = None
        partes.append("%s=%s%s%s" % (nombre, estado, extra, " (%s)" % motivo if motivo else ""))
        if estado != "OK":
            motivos.append("%s %s" % (nombre, motivo or estado))

    estado, motivo, res = resultado(*va._curl(
        "POST", va.BASE_INT + "/loans/eligibility/internal/v1/affiliation-validations",
        headers={"x-api-key": va._secreto("api_key_card_validations")},
        body={"idCaso": "564789", "documento": doc}, timeout=60))
    partes.append("SAPint=%s%s" % (estado, " (%s)" % motivo if motivo else ""))
    if estado != "OK":
        motivos.append("SAP interna %s" % (motivo or estado))
    tms = re.sub(r"\D", "", str(((res or {}).get("datosAdicionales") or {})
                                .get("numeroTarjetaMultiservicio") or ""))
    partes.append("TMS=%s" % (tms or "sin numero"))
    if res and not tms:
        motivos.append("sin tarjeta multiservicio en SAP")

    abiertos = ["%s %s (%s)" % (c["caso"], c["estado"], c["motivo"])
                for c in bz.casos_que_bloquean(tipo, numero)]
    partes.append("Bizagi=%s" % (", ".join(abiertos) or "sin casos en curso"))
    if abiertos:
        motivos.append("caso en curso " + ", ".join(abiertos))
    return motivos, partes


def main():
    try:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    except AttributeError:
        pass
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("documentos", nargs="+", help="123, CC:123, CE:456")
    ap.add_argument("--producto", choices=("cupo", "consumo"), default="cupo")
    a = ap.parse_args()
    # Antes de las cedulas: el servicio de tasas que consulta Bizagi en "Tasas por Empleador".
    # Si falla, Bizagi cierra el caso de Consumo aunque la cedula este APTA (27/11, caso 335050).
    tasas_ok, st, texto = va.tasas_producto("1" if a.producto == "consumo" else "2")
    print("Servicio de tasas (Apigee tasas/numero/productos/%s): %s" % (
        "1" if a.producto == "consumo" else "2",
        "OK" if tasas_ok else "FALLA %s %s" % (st, texto)), flush=True)
    if not tasas_ok and a.producto == "consumo":
        print("  -> Con las tasas caidas Bizagi termina Tasas por Empleador en 'Fin por reintentos'"
              " y cierra el caso: no crear casos hasta que responda 200.\n", flush=True)
    bz = bizagi_api.Bizagi()
    bz.asegurar()
    aptas = []
    for texto in a.documentos:
        tipo, numero = documento(texto)
        try:
            motivos, partes = revisar(bz, tipo, numero, a.producto)
        except Exception as e:
            print("%s %-11s ERROR %s" % (tipo, numero, str(e).strip().split("\n")[0]), flush=True)
            continue
        veredicto = "APTA" if not motivos else "NO: " + "; ".join(motivos)
        if not motivos:
            aptas.append("%s:%s" % (tipo, numero))
        print("%s %-11s %s\n               %s" % (tipo, numero, veredicto, " | ".join(partes)),
              flush=True)
    print("\nAptas para %s (%d de %d): %s" % (a.producto, len(aptas), len(a.documentos),
                                             " ".join(aptas) or "ninguna"))
    if not tasas_ok and a.producto == "consumo":
        print("OJO: el servicio de tasas falla; las aptas no van a pasar de politicas hasta que responda.")


if __name__ == "__main__":
    main()
