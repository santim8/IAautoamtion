"""Regresion de las listas de ingresos de Consumo: cada actividad y origen que
ofrece el front (Drupal de QA, leido en vivo) se manda en request-data y se
comprueba que el mismo codigo quede en el caso de Bizagi.

  python -m colsubsidio_flow.regresion_ingresos --listas       solo muestra las listas
  python -m colsubsidio_flow.regresion_ingresos --if CC:1,CC:2 --d CC:3 --p CC:4

  --if  independientes o facultativos: prueban actividad principal y adicional
  --d   dependientes    solo actividad adicional
  --p   pensionados     solo actividad adicional

Las cedulas de cada grupo corren en paralelo y cada una toma el caso siguiente;
todos los casos se cancelan. Con --if se cubren todos los valores; --d y --p
repiten unos pocos en los otros dos formularios y en Mujeres y Compra de Cartera.
El control manda un codigo que no existe: si tambien da 202, el status solo no
prueba nada y lo que cuenta es lo que quedo en Bizagi.
"""
import argparse
import datetime as dt
import json
import os
import queue
import sys
import threading
import urllib.request

from . import request_data_bizagi as rdb

DRUPAL = ("https://platform-test-external.colsubsidio.com/loans-cert-admin-solicitud/"
          "api_creditos/parametros/v2/listas/")
CAMPOS = ("actividadPrincipalIndependiente", "origenEspecificoIndependiente",
          "actividadPrincipalAdicionales", "origenEspecificoAdicionales")
CONTROL = ("valor_inexistente", "valor_inexistente")


def lista(nombre):
    pedido = urllib.request.Request(DRUPAL + nombre, headers={"user-agent": "insomnia/11.2.0"})
    with urllib.request.urlopen(pedido, timeout=30) as r:
        return json.loads(r.read().decode("utf-8"))


def pares(nombre):
    """[(actividad, origen, texto)] de una lista de actividades."""
    salida = []
    for a in lista(nombre):
        origenes = lista(a["code"])
        if not origenes:
            print("AVISO: %s no tiene origenes: con esa opcion el formulario no avanza" % a["code"])
        salida += [(a["code"], o["code"], "%s / %s" % (a["desc"], o["desc"])) for o in origenes]
    return salida


def matriz(principales, adicionales, hay_d, hay_p):
    """[{grupo, escenario, principal, adicional}]"""
    casos = []
    for i in range(max(len(principales), len(adicionales))):
        adicional = adicionales[i % len(adicionales)]
        # el front quita del adicional el origen que ya se eligio en el principal
        principal = next(p for k in range(len(principales))
                         for p in [principales[(i + 1 + k) % len(principales)]]
                         if p[1] != adicional[1])
        casos.append({"grupo": "if", "escenario": "libre-inversion", "principal": principal,
                      "adicional": adicional})
    # uno por actividad en los otros formularios, rotando el subproducto
    por_actividad = list({a[0]: a for a in adicionales}.values())
    rotar = ("mujeres", "compra-de-cartera", "libre-inversion")
    for grupo, hay in (("d", hay_d), ("p", hay_p)):
        if hay:
            casos += [{"grupo": grupo, "escenario": rotar[i % 3], "principal": None, "adicional": a}
                      for i, a in enumerate(por_actividad)]
    if hay_d:
        casos.append({"grupo": "d", "escenario": "libre-inversion", "principal": None,
                      "adicional": CONTROL + ("Control: codigo que no existe",), "control": True})
    return casos


def financieros(caso):
    def armar(afiliacion):
        f = {"salario": "4567890", "preguntaIngresosAdicionales": True,
             "ingresosAdicionales": "765432",
             "actividadPrincipalAdicionales": caso["adicional"][0],
             "origenEspecificoAdicionales": caso["adicional"][1]}
        if afiliacion in ("I", "F"):
            if not caso["principal"]:
                raise RuntimeError("la cedula es %s y el caso no trae actividad principal" % afiliacion)
            f["actividadPrincipalIndependiente"], f["origenEspecificoIndependiente"] = caso["principal"][:2]
        elif afiliacion == "D":
            f["otrosIngresosLaborales"] = "1234567"
        return f
    return armar


def correr_caso(caso, documento):
    tipo, numero = rdb._doc(documento)      # CC -> CO1C
    r = dict(caso, documento=documento)
    try:
        x = rdb.correr_escenario(caso["escenario"], tipo, numero, log=lambda _t: None,
                                 financieros_de=financieros(caso))
    except Exception as e:
        x = {"veredicto": "ERROR", "detalle": str(e)[:300]}
    r.update({k: x.get(k) for k in ("veredicto", "detalle", "caso", "body", "request_data",
                                    "check_despues", "cancelado", "filas")})
    r["afiliacion"] = (x.get("body") or {}).get("tipoAfiliacion")
    r["listas"] = [f for f in x.get("filas") or [] if f["campo"].split(".")[-1] in CAMPOS]
    r["status"] = (x.get("request_data") or {}).get("status")
    r["otras"] = ["%s: %s -> %s" % (f["campo"].split(".")[-1], f["enviado"], f["bizagi"])
                  for f in x.get("filas") or [] if f not in r["listas"]
                  and not f["resultado"].startswith("OK") and f["resultado"] != "EL BACK NO LO RECIBE"]
    if r["status"] is None:
        r["resultado"] = "NO SE PROBO"
    elif r["status"] not in (200, 202):
        r["resultado"] = "FALLA"
    else:
        r["resultado"] = "OK" if all(f["resultado"] == "OK" for f in r["listas"]) else "NO QUEDA EN BIZAGI"
    return r


def correr(casos, cedulas):
    resultados, candado, hilos = [], threading.Lock(), []
    for grupo, docs in cedulas.items():
        cola = queue.Queue()
        for c in casos:
            if c["grupo"] == grupo:
                cola.put(c)

        def trabajar(doc, cola=cola):
            while True:
                try:
                    caso = cola.get_nowait()
                except queue.Empty:
                    return
                r = correr_caso(caso, doc)
                with candado:
                    resultados.append(r)
                    print("[%s] %-11s %-17s %s %-60s -> %s %s %s" % (
                        dt.datetime.now().strftime("%H:%M:%S"), doc, caso["escenario"],
                        r["afiliacion"] or "-", " + ".join(x[1] for x in (caso["principal"], caso["adicional"]) if x),
                        r["status"], r["resultado"], "" if r["resultado"] == "OK" else r["detalle"]), flush=True)
                if r["resultado"] == "NO SE PROBO":
                    # la cedula no sirve: el caso vuelve a la cola y ella sale
                    with candado:
                        resultados.remove(r)
                    caso = dict(caso, intentos=caso.get("intentos", 0) + 1)
                    if caso["intentos"] < 3:
                        cola.put(caso)
                    else:
                        with candado:
                            resultados.append(r)
                    return
        for doc in docs:
            h = threading.Thread(target=trabajar, args=(doc,))
            h.start()
            hilos.append(h)
    for h in hilos:
        h.join()
    return resultados


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--listas", action="store_true")
    for g in ("if", "d", "p"):
        ap.add_argument("--" + g, dest="g_" + g, default="", metavar="CC:N,...")
    a = ap.parse_args(argv)
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    principales, adicionales = pares("principal_activities"), pares("additional_activities")
    for titulo, ps in (("Actividad principal", principales), ("Ingresos adicionales", adicionales)):
        print("%s (%d):" % (titulo, len(ps)))
        for act, ori, texto in ps:
            print("  %-25s %-30s %s" % (act, ori, texto))
    cedulas = {g: [x.strip().upper() for x in getattr(a, "g_" + g).split(",") if x.strip()]
               for g in ("if", "d", "p")}
    casos = [c for c in matriz(principales, adicionales, cedulas["d"], cedulas["p"])
             if cedulas[c["grupo"]]]
    print("\nCasos por correr: %d" % len(casos), flush=True)
    if a.listas or not casos:
        return 0
    resultados = correr(casos, cedulas)
    carpeta = os.path.join(rdb.RAIZ, "evidences",
                           "regresion_ingresos_%s" % dt.datetime.now().strftime("%Y-%m-%d_%H%M%S"))
    os.makedirs(carpeta)
    with open(os.path.join(carpeta, "resultado.json"), "w", encoding="utf-8") as f:
        json.dump({"principales": principales, "adicionales": adicionales, "casos": resultados},
                  f, ensure_ascii=False, indent=2, default=str)
    print("\nResultado: %s" % os.path.join(carpeta, "resultado.json"))
    corridos = {(c["grupo"], c["principal"], c["adicional"]) for c in resultados}
    faltan = [c for c in casos if (c["grupo"], c["principal"], c["adicional"]) not in corridos]
    print("Sin correr: %d" % len(faltan))
    malos = [r for r in resultados if r["resultado"] != "OK" and not r.get("control")]
    return 1 if malos or faltan else 0


if __name__ == "__main__":
    sys.exit(main())
