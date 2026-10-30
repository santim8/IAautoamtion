"""Compara dos corridas del E2E (una por ambiente, p. ej. QA y CERT) pantalla
por pantalla: lo que se ve (titulos, campos, opciones, botones, enlaces), los
servicios que llama el front (y las llaves de lo que manda y recibe), el
contenido de Drupal y los mensajes del socket de Bizagi.

Sirve para saber que le falta a CERT de lo que ya esta en QA y, cuando se
despliegue, confirmar que quedo igual (la diferencia desaparece).

    python comparar_ambientes.py                      # ultima corrida de cada ambiente
    python comparar_ambientes.py --qa DIR --cert DIR  # corridas puntuales
    python comparar_ambientes.py --producto cupo

Las corridas salen de `python -m colsubsidio_flow e2e --ambiente qa|cert ...`
(el inventario de pantallas existe desde el 29/10; con corridas anteriores solo
se comparan servicios y socket). Deja comparativo.html y comparativo.json en
evidences/comparativo_<a>_vs_<b>_<fecha>.
"""
import argparse
import difflib
import glob
import html
import json
import os
import re
import sys
import time
import unicodedata
from urllib.error import HTTPError, URLError
from urllib.parse import parse_qsl, urlsplit
from urllib.request import Request, urlopen

REPO = os.path.dirname(os.path.abspath(__file__))
EVIDENCIAS = os.path.join(REPO, "evidences")
PANTALLAS = ("onboarding", "validaciones", "politicas", "informacion-personal",
             "personalizacion-oferta", "datos-adicionales", "biometria", "fin")
# Hosts del flujo (los mismos que rastrea el observador); lo demas es analitica.
HOSTS = ("colsubsidio-test.apigee.net", "platform-test-external.colsubsidio.com",
         "platform-test-internal.colsubsidio.com", "dev.colsubsidio.com",
         "d2b80yrnend1dj.cloudfront.net")
# Rutas del front que se prueban en cada ambiente (Consumo aun no esta en CERT).
RUTAS = ("cupo-de-credito/onboarding", "consumo/libre-inversion/onboarding",
         "consumo/compra-de-cartera/onboarding", "consumo/mujeres/onboarding", "login")
# Los prefijos del front de cada ambiente, para que sus rutas se puedan casar.
PREFIJOS_FRONT = ("/loans-dev-solicitud", "/creditos/solicitud")


# -- leer una corrida
def sin_tildes(texto):
    texto = unicodedata.normalize("NFKD", str(texto or ""))
    return "".join(c for c in texto if not unicodedata.combining(c)).lower().strip()


def cargar_json(ruta, defecto=None):
    try:
        with open(ruta, encoding="utf-8") as f:
            return json.load(f)
    except (OSError, ValueError):
        return defecto


def leer_jsonl(ruta):
    filas = []
    try:
        with open(ruta, encoding="utf-8") as f:
            for linea in f:
                try:
                    filas.append(json.loads(linea))
                except ValueError:
                    pass
    except OSError:
        pass
    return filas


def como_json(valor):
    if isinstance(valor, (dict, list)):
        return valor
    if not isinstance(valor, str) or not valor.strip() or valor == "None":
        return None
    try:
        return json.loads(valor)
    except ValueError:
        return None


def pantalla_de(url):
    ruta = urlsplit(url).path.rstrip("/")
    ultimo = ruta.rsplit("/", 1)[-1]
    return ultimo if ultimo in PANTALLAS else (ultimo or "inicio")


def normalizar(metodo, url):
    """(clase, llave) de un request, igual en los dos ambientes."""
    partes = urlsplit(url)
    ruta = partes.path
    if "-admin-solicitud/" in ruta:
        clase, ruta = "drupal", "/" + ruta.split("-admin-solicitud/", 1)[1]
    elif "apigee" in partes.netloc:
        clase = "apigee"
    elif any(ruta.startswith(p + "/") for p in PREFIJOS_FRONT):
        clase = "front"
        ruta = "/" + ruta.split("/", 2)[2] if ruta.startswith("/loans-") \
            else ruta[len("/creditos/solicitud"):]
    else:
        clase = "back"
    ruta = re.sub(r"/\d{4,}(?=/|$)", "/{n}", ruta)
    if partes.query:
        ruta += "?" + "&".join(sorted(k for k, _v in parse_qsl(partes.query)))
    return clase, "%s %s" % (metodo, ruta)


def llaves(dato, prefijo=""):
    """Las rutas de llaves de un JSON (a.b[].c), para comparar formas."""
    salida = set()
    if isinstance(dato, dict):
        for k, v in dato.items():
            ruta = "%s.%s" % (prefijo, k) if prefijo else k
            salida.add(ruta)
            salida |= llaves(v, ruta)
    elif isinstance(dato, list):
        for v in dato[:20]:
            salida |= llaves(v, prefijo + "[]")
    return salida


def leer_corrida(directorio):
    v = cargar_json(os.path.join(directorio, "validador.json"), {})
    resumen = cargar_json(os.path.join(directorio, "resumen.json"), {})
    url_paso = {p["idx"]: p["url"] for p in resumen.get("pasos", [])}
    servicios, socket = {}, {}
    for carpeta in sorted(glob.glob(os.path.join(directorio, "[0-9][0-9]_*"))):
        idx = int(os.path.basename(carpeta)[:2])
        pantalla = pantalla_de(url_paso.get(idx, "")) if idx in url_paso \
            else os.path.basename(carpeta).rsplit("-", 1)[-1]
        for r in leer_jsonl(os.path.join(carpeta, "requests.jsonl")):
            if urlsplit(r.get("url", "")).netloc not in HOSTS:
                continue
            clase, llave = normalizar(r.get("metodo", "?"), r["url"])
            if clase == "front" and not re.search(r"/api/", llave):
                continue        # html, chunks y estaticos del front
            s = servicios.setdefault(pantalla, {}).setdefault(llave, {
                "clase": clase, "status": [], "request": set(), "response": set(),
                "cuerpo": None, "url": r["url"]})
            s["status"].append(str(r.get("status") or r.get("fallo") or "?"))
            pedido, respuesta = como_json(r.get("request_body")), como_json(r.get("response_body"))
            s["request"] |= llaves(pedido)
            s["response"] |= llaves(respuesta)
            if clase == "drupal" and respuesta is not None:
                s["cuerpo"] = respuesta
        for fr in leer_jsonl(os.path.join(carpeta, "websocket.jsonl")):
            datos = como_json(fr.get("payload"))
            if isinstance(datos, dict) and datos.get("step"):
                socket.setdefault(pantalla, []).append({
                    "step": datos["step"], "estado": str(datos.get("stepStatus")),
                    "llaves": sorted(llaves(datos))})
    return {"dir": directorio, "meta": v, "pantallas": v.get("pantallas") or {},
            "servicios": servicios, "socket": socket}


def buscar_ultima(ambiente, producto):
    """La corrida mas reciente del E2E en ese ambiente (por validador.json)."""
    por_fecha = lambda d: re.findall(r"\d{4}-\d{2}-\d{2}_\d{6}$", d)   # noqa: E731
    for d in sorted(glob.glob(os.path.join(EVIDENCIAS, "e2e_%s_*" % producto)), key=por_fecha,
                    reverse=True):
        v = cargar_json(os.path.join(d, "validador.json"), {})
        amb = v.get("ambiente") or ("cert" if "dev.colsubsidio.com" in (v.get("base") or "")
                                    else "qa" if "cloudfront" in (v.get("base") or "") else None)
        if amb == ambiente:
            return d
    return None


def probar_rutas(base):
    """{ruta: status} de las paginas del front en ese ambiente."""
    salida = {}
    for ruta in RUTAS:
        try:
            with urlopen(Request("%s/%s" % (base.rstrip("/"), ruta),
                                 headers={"User-Agent": "Mozilla/5.0"}), timeout=30) as r:
                salida[ruta] = r.status
        except HTTPError as err:
            salida[ruta] = err.code
        except (URLError, OSError) as err:
            salida[ruta] = "sin respuesta (%s)" % err
    return salida


# -- comparar
def comparar_listas(a, b):
    sa, sb = list(dict.fromkeys(a or [])), list(dict.fromkeys(b or []))
    return {"solo_a": [x for x in sa if x not in sb], "solo_b": [x for x in sb if x not in sa],
            "iguales": [x for x in sa if x in sb]}


ATRIBUTOS = ("tipo", "requerido", "opciones", "maxlength", "inputmode", "placeholder")


def comparar_campos(a, b):
    ia = {sin_tildes(c["etiqueta"]): c for c in a or []}
    ib = {sin_tildes(c["etiqueta"]): c for c in b or []}
    filas = []
    for k in list(dict.fromkeys(list(ia) + list(ib))):
        ca, cb = ia.get(k), ib.get(k)
        if ca and cb:
            cambios = {at: (ca.get(at), cb.get(at)) for at in ATRIBUTOS
                       if (ca.get(at) or None) != (cb.get(at) or None)}
            filas.append({"etiqueta": ca["etiqueta"], "estado": "distinto" if cambios else "igual",
                          "a": ca, "b": cb, "cambios": cambios})
        else:
            filas.append({"etiqueta": (ca or cb)["etiqueta"], "estado": "solo_a" if ca else "solo_b",
                          "a": ca, "b": cb, "cambios": {}})
    return filas


def frases(texto):
    return [f for f in re.split(r"(?<=[.:?!])\s+", texto or "") if f]


def diferencias_texto(a, b):
    """Las frases que cambian entre los dos textos de la pantalla."""
    if a == b or a is None or b is None:
        return []
    return [l for l in difflib.unified_diff(frases(a), frases(b), lineterm="", n=0)
            if l[:1] in "+-" and l[:3] not in ("---", "+++")]


def comparar_vistas(ta, tb):
    """Tramo a tramo (informacion-personal tiene contacto y luego ingresos)."""
    tramos = []
    for i in range(max(len(ta), len(tb))):
        a = ta[i] if i < len(ta) else None
        b = tb[i] if i < len(tb) else None
        va, vb = (a or {}).get("vista") or {}, (b or {}).get("vista") or {}
        enl_a = {e["texto"]: e["href"] for e in va.get("enlaces", [])}
        enl_b = {e["texto"]: e["href"] for e in vb.get("enlaces", [])}
        enlaces = [{"texto": t, "a": enl_a.get(t), "b": enl_b.get(t)}
                   for t in dict.fromkeys(list(enl_a) + list(enl_b))]
        tramos.append({
            "n": i + 1, "falta": "b" if b is None else "a" if a is None else None,
            "ruta": ((a or {}).get("ruta"), (b or {}).get("ruta")),
            "titulos": comparar_listas(va.get("titulos"), vb.get("titulos")),
            "campos": comparar_campos(va.get("campos"), vb.get("campos")),
            "botones": comparar_listas(va.get("botones"), vb.get("botones")),
            "enlaces": enlaces,
            "texto": ((a or {}).get("texto"), (b or {}).get("texto")),
            "texto_dif": diferencias_texto((a or {}).get("texto"), (b or {}).get("texto")),
        })
    return tramos


def comparar_servicios(sa, sb):
    filas = []
    for llave in list(dict.fromkeys(list(sa or {}) + list(sb or {}))):
        a, b = (sa or {}).get(llave), (sb or {}).get(llave)
        fila = {"llave": llave, "clase": (a or b)["clase"],
                "estado": "ambos" if a and b else "solo_a" if a else "solo_b",
                "status": ((a or {}).get("status"), (b or {}).get("status"))}
        if a and b:
            fila["request"] = comparar_listas(sorted(a["request"]), sorted(b["request"]))
            fila["response"] = comparar_listas(sorted(a["response"]), sorted(b["response"]))
            if a["clase"] == "drupal":
                fila["contenido_igual"] = a["cuerpo"] == b["cuerpo"]
        filas.append(fila)
    return filas


def comparar(ca, cb):
    nombres = [p for p in PANTALLAS if p in set(ca["pantallas"]) | set(cb["pantallas"])
               | set(ca["servicios"]) | set(cb["servicios"]) | set(ca["socket"]) | set(cb["socket"])]
    pantallas = []
    for p in nombres:
        sock_a = [(f["step"], f["estado"]) for f in ca["socket"].get(p, [])]
        sock_b = [(f["step"], f["estado"]) for f in cb["socket"].get(p, [])]
        # las llaves solo se comparan si los dos recibieron algo en esa pantalla
        ambos = bool(sock_a and sock_b)
        llaves_a = sorted({k for f in ca["socket"].get(p, []) for k in f["llaves"]}) if ambos else []
        llaves_b = sorted({k for f in cb["socket"].get(p, []) for k in f["llaves"]}) if ambos else []
        pantallas.append({
            "pantalla": p,
            "vista": comparar_vistas(ca["pantallas"].get(p, []), cb["pantallas"].get(p, [])),
            "servicios": comparar_servicios(ca["servicios"].get(p), cb["servicios"].get(p)),
            "socket": {"a": sock_a, "b": sock_b, "llaves": comparar_listas(llaves_a, llaves_b)},
        })
    return pantallas


def contar(pantallas):
    """Cuantas diferencias hay, para el resumen."""
    n = {"vista": 0, "servicios": 0, "llaves": 0, "socket": 0}
    for p in pantallas:
        for t in p["vista"]:
            n["vista"] += bool(t["falta"]) + sum(c["estado"] != "igual" for c in t["campos"]) \
                + len(t["titulos"]["solo_a"]) + len(t["titulos"]["solo_b"]) \
                + len(t["botones"]["solo_a"]) + len(t["botones"]["solo_b"]) \
                + sum(e["a"] != e["b"] for e in t["enlaces"]) + bool(t["texto_dif"])
        for s in p["servicios"]:
            if s["estado"] != "ambos":
                n["servicios"] += 1
            else:
                n["llaves"] += sum(len(s[k]["solo_a"]) + len(s[k]["solo_b"])
                                   for k in ("request", "response"))
                n["llaves"] += s.get("contenido_igual") is False
        n["socket"] += (p["socket"]["a"] != p["socket"]["b"]) + len(p["socket"]["llaves"]["solo_a"]) \
            + len(p["socket"]["llaves"]["solo_b"])
    return n


# -- html
CSS = """
:root{--bg:#f6f7f9;--card:#fff;--tx:#1d2330;--mu:#5d6675;--li:#dfe3ea;--a:#0b5cad;--a-bg:#e3effb;
--b:#8a4b00;--b-bg:#fbefe0;--ok:#1d7a3e;--ok-bg:#e3f4e9;--dif:#a1261d;--dif-bg:#fbe6e4}
@media (prefers-color-scheme:dark){:root{--bg:#14171d;--card:#1c2028;--tx:#e6e9ef;--mu:#9aa3b2;
--li:#2e3440;--a:#7fb6f0;--a-bg:#1b2c40;--b:#f0b46e;--b-bg:#3a2a17;--ok:#6fd194;--ok-bg:#183323;
--dif:#f19288;--dif-bg:#3d1d1a}}
*{box-sizing:border-box}body{margin:0;background:var(--bg);color:var(--tx);
font:14px/1.45 system-ui,-apple-system,Segoe UI,sans-serif}main{max-width:1200px;margin:0 auto;padding:24px 16px}
h1{font-size:22px;margin:0 0 4px}h2{font-size:18px;margin:28px 0 8px}h3{font-size:15px;margin:16px 0 6px}
.mu{color:var(--mu)}.card{background:var(--card);border:1px solid var(--li);border-radius:10px;padding:14px 16px;margin:10px 0}
table{border-collapse:collapse;width:100%;font-size:13px}th,td{border-bottom:1px solid var(--li);padding:6px 8px;
text-align:left;vertical-align:top}th{color:var(--mu);font-weight:600}
code{font:12px ui-monospace,Consolas,monospace;word-break:break-all}
.tag{display:inline-block;padding:1px 8px;border-radius:99px;font-size:12px;font-weight:600;white-space:nowrap}
.a{background:var(--a-bg);color:var(--a)}.b{background:var(--b-bg);color:var(--b)}
.ok{background:var(--ok-bg);color:var(--ok)}.dif{background:var(--dif-bg);color:var(--dif)}
.grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(180px,1fr));gap:10px}
.n{font-size:26px;font-weight:700}details summary{cursor:pointer;color:var(--mu)}
pre{white-space:pre-wrap;font:12px ui-monospace,Consolas,monospace;margin:6px 0;max-height:320px;overflow:auto}
.dos{display:grid;grid-template-columns:1fr 1fr;gap:10px}@media(max-width:700px){.dos{grid-template-columns:1fr}}
ul{margin:4px 0;padding-left:18px}
"""


def e(texto):
    return html.escape(str(texto if texto is not None else ""))


def tag(texto, clase):
    return '<span class="tag %s">%s</span>' % (clase, e(texto))


def lista_html(items, vacio="—"):
    return "<ul>%s</ul>" % "".join("<li><code>%s</code></li>" % e(x) for x in items) if items else vacio


def lista_corrida(items):
    return ", ".join("<code>%s</code>" % e(x) for x in items) if items else "—"


def campo_txt(c):
    if not c:
        return "—"
    extra = [c.get("tipo") or ""]
    if c.get("requerido"):
        extra.append("requerido")
    if c.get("maxlength"):
        extra.append("max %s" % c["maxlength"])
    if c.get("opciones"):
        extra.append("opciones: " + " / ".join(c["opciones"]))
    return "%s<br><span class='mu'>%s</span>" % (e(c["etiqueta"]), e(" · ".join(x for x in extra if x)))


def html_rutas(ra, rb, na, nb):
    filas = "".join("<tr><td><code>%s</code></td><td>%s</td><td>%s</td></tr>" % (
        e(r), tag(ra.get(r), "ok" if ra.get(r) == 200 else "dif"),
        tag(rb.get(r), "ok" if rb.get(r) == 200 else "dif")) for r in RUTAS)
    return ("<h2>Rutas del front</h2><div class='card'><table><tr><th>Ruta</th><th>%s</th><th>%s</th>"
            "</tr>%s</table></div>" % (e(na.upper()), e(nb.upper()), filas))


def html_reporte(ca, cb, na, nb, pantallas, n, rutas=None):
    ma, mb = ca["meta"], cb["meta"]
    out = ["<!doctype html><html lang='es'><head><meta charset='utf-8'>",
           "<meta name='viewport' content='width=device-width,initial-scale=1'>",
           "<title>Comparativo %s vs %s</title><style>%s</style></head><body><main>" % (e(na), e(nb), CSS),
           "<h1>Comparativo de ambientes: %s vs %s</h1>" % (tag(na.upper(), "a"), tag(nb.upper(), "b")),
           "<p class='mu'>Generado %s. Una diferencia que existe hoy y desaparece en la proxima "
           "corrida es lo que se desplego.</p>" % e(time.strftime("%Y-%m-%d %H:%M"))]
    out.append("<div class='dos'>")
    for nombre, c, cls in ((na, ca, "a"), (nb, cb, "b")):
        m = c["meta"]
        out.append("<div class='card'>%s<table>" % tag(nombre.upper(), cls))
        for k, val in (("Front", m.get("base")), ("Back", m.get("back")), ("Cedula", m.get("documento")),
                       ("Inicio", m.get("inicio")), ("Llego a", m.get("llego_a")), ("Caso", m.get("caso")),
                       ("Veredicto", m.get("veredicto")),
                       ("Camino", " > ".join(m.get("camino") or [])),
                       ("Evidencia", c["dir"])):
            out.append("<tr><th>%s</th><td><code>%s</code></td></tr>" % (k, e(val)))
        out.append("</table></div>")
    out.append("</div>")
    out.append("<div class='grid'>%s</div>" % "".join(
        "<div class='card'><div class='n'>%d</div><div class='mu'>%s</div></div>" % (v, t) for v, t in (
            (n["vista"], "diferencias en lo que se ve"), (n["servicios"], "servicios solo en un ambiente"),
            (n["llaves"], "llaves o contenido distintos en servicios comunes"),
            (n["socket"], "diferencias en el socket"))))
    if rutas:
        out.append(html_rutas(rutas[0], rutas[1], na, nb))
    if not ma.get("pantallas") or not mb.get("pantallas"):
        out.append("<div class='card'>%s Una de las corridas no trae inventario de pantallas (es "
                   "anterior al 29/10): solo se comparan servicios y socket.</div>" % tag("Ojo", "dif"))

    for p in pantallas:
        out.append("<h2>%s</h2>" % e(p["pantalla"]))
        for t in p["vista"]:
            out.append("<div class='card'><h3>Lo que se ve%s</h3>" % (" — tramo %d" % t["n"]
                                                                      if len(p["vista"]) > 1 else ""))
            if t["falta"]:
                out.append("<p>%s Este tramo solo aparece en %s.</p>" % (
                    tag("Distinto", "dif"), (nb if t["falta"] == "a" else na).upper()))
            for titulo, comp in (("Titulos", t["titulos"]), ("Botones", t["botones"])):
                if comp["solo_a"] or comp["solo_b"]:
                    out.append("<p><b>%s</b>: solo %s %s · solo %s %s</p>" % (
                        titulo, tag(na.upper(), "a"), lista_html(comp["solo_a"]),
                        tag(nb.upper(), "b"), lista_html(comp["solo_b"])))
            if t["campos"]:
                out.append("<table><tr><th>Campo</th><th>%s</th><th>%s</th><th></th></tr>" % (
                    e(na.upper()), e(nb.upper())))
                for c in t["campos"]:
                    estado = {"igual": tag("Igual", "ok"), "distinto": tag("Distinto", "dif"),
                              "solo_a": tag("Solo " + na.upper(), "a"),
                              "solo_b": tag("Solo " + nb.upper(), "b")}[c["estado"]]
                    out.append("<tr><td>%s</td><td>%s</td><td>%s</td><td>%s</td></tr>" % (
                        e(c["etiqueta"]), campo_txt(c["a"]), campo_txt(c["b"]), estado))
                out.append("</table>")
            distintos = [x for x in t["enlaces"] if x["a"] != x["b"]]
            if distintos:
                out.append("<h3>Enlaces distintos</h3><table><tr><th>Texto</th><th>%s</th><th>%s</th></tr>%s"
                           "</table>" % (e(na.upper()), e(nb.upper()), "".join(
                               "<tr><td>%s</td><td><code>%s</code></td><td><code>%s</code></td></tr>"
                               % (e(x["texto"]), e(x["a"] or "—"), e(x["b"] or "—")) for x in distintos)))
            if t["texto_dif"]:
                out.append("<h3>Texto que cambia</h3><pre>%s</pre>" % "\n".join(
                    ("%s: " % (na.upper() if l[0] == "-" else nb.upper())) + e(l[1:])
                    for l in t["texto_dif"]))
            ta, tb = t["texto"]
            out.append("<details><summary>Texto completo de la pantalla</summary><div class='dos'>"
                       "<pre>%s</pre><pre>%s</pre></div></details></div>" % (e(ta or "—"), e(tb or "—")))
        if p["servicios"]:
            out.append("<div class='card'><h3>Servicios</h3><table><tr><th>Servicio</th><th>Donde</th>"
                       "<th>Status %s / %s</th><th>Diferencias</th></tr>" % (e(na.upper()), e(nb.upper())))
            for s in p["servicios"]:
                donde = {"ambos": tag("Ambos", "ok"), "solo_a": tag("Solo " + na.upper(), "a"),
                         "solo_b": tag("Solo " + nb.upper(), "b")}[s["estado"]]
                difs = []
                for k, nombre in (("request", "manda"), ("response", "recibe")):
                    comp = s.get(k)
                    if comp and (comp["solo_a"] or comp["solo_b"]):
                        difs.append("<div><b>%s</b> · solo %s: %s · solo %s: %s</div>" % (
                            nombre, e(na.upper()), lista_corrida(comp["solo_a"]), e(nb.upper()),
                            lista_corrida(comp["solo_b"])))
                if s.get("contenido_igual") is False:
                    difs.append("contenido de Drupal distinto")
                sa, sb = s["status"]
                out.append("<tr><td><code>%s</code><br><span class='mu'>%s</span></td><td>%s</td>"
                           "<td><code>%s</code> / <code>%s</code></td><td>%s</td></tr>" % (
                               e(s["llave"]), e(s["clase"]), donde, e(",".join(sa or []) or "—"),
                               e(",".join(sb or []) or "—"), "".join(difs) or "—"))
            out.append("</table></div>")
        sk = p["socket"]
        if sk["a"] or sk["b"]:
            igual = sk["a"] == sk["b"] and not (sk["llaves"]["solo_a"] or sk["llaves"]["solo_b"])
            out.append("<div class='card'><h3>Socket de Bizagi %s</h3><p>%s: <code>%s</code><br>%s: "
                       "<code>%s</code></p>%s</div>" % (
                           tag("Igual", "ok") if igual else tag("Distinto", "dif"), e(na.upper()),
                           e(", ".join("%s %s" % x for x in sk["a"]) or "—"), e(nb.upper()),
                           e(", ".join("%s %s" % x for x in sk["b"]) or "—"),
                           "<p>Llaves solo %s: %s Llaves solo %s: %s</p>" % (
                               e(na.upper()), lista_html(sk["llaves"]["solo_a"]), e(nb.upper()),
                               lista_html(sk["llaves"]["solo_b"]))
                           if sk["llaves"]["solo_a"] or sk["llaves"]["solo_b"] else ""))

    out.append("<h2>Fallas del validador</h2><div class='dos'>")
    for nombre, c, cls in ((na, ca, "a"), (nb, cb, "b")):
        malas = [l for l in c["meta"].get("lineas", []) if l["marca"] in ("FAIL", "CONOCIDO")]
        out.append("<div class='card'>%s<ul>%s</ul></div>" % (tag(nombre.upper(), cls), "".join(
            "<li>%s <b>%s</b>: %s%s</li>" % (tag(l["marca"], "dif" if l["marca"] == "FAIL" else "b"),
                                             e(l["seccion"]), e(l["mensaje"][:300]),
                                             " <span class='mu'>(%s)</span>" % e(l["conocido"])
                                             if l.get("conocido") else "") for l in malas) or "<li>—</li>"))
    out.append("</div></main></body></html>")
    return "".join(out)


def imprimir(na, nb, pantallas, n):
    print("Diferencias %s vs %s: %d en lo que se ve, %d servicios en un solo ambiente, "
          "%d llaves/contenido, %d en el socket" % (na, nb, n["vista"], n["servicios"], n["llaves"],
                                                   n["socket"]))
    for p in pantallas:
        lineas = []
        for t in p["vista"]:
            if t["falta"]:
                lineas.append("tramo %d solo en %s" % (t["n"], nb if t["falta"] == "a" else na))
            for c in t["campos"]:
                if c["estado"] == "solo_a":
                    lineas.append("campo solo en %s: %s" % (na, c["etiqueta"]))
                elif c["estado"] == "solo_b":
                    lineas.append("campo solo en %s: %s" % (nb, c["etiqueta"]))
                elif c["estado"] == "distinto":
                    lineas.append("campo %s: %s" % (c["etiqueta"], "; ".join(
                        "%s %s -> %s" % (k, a, b) for k, (a, b) in c["cambios"].items())))
            for k, nombre in (("titulos", "titulo"), ("botones", "boton")):
                for x in t[k]["solo_a"]:
                    lineas.append("%s solo en %s: %s" % (nombre, na, x))
                for x in t[k]["solo_b"]:
                    lineas.append("%s solo en %s: %s" % (nombre, nb, x))
            for l in t["texto_dif"]:
                lineas.append("texto %s: %s" % (na if l[0] == "-" else nb, l[1:][:200]))
        for s in p["servicios"]:
            if s["estado"] == "solo_a":
                lineas.append("servicio solo en %s: %s" % (na, s["llave"]))
            elif s["estado"] == "solo_b":
                lineas.append("servicio solo en %s: %s" % (nb, s["llave"]))
            else:
                for k, nombre in (("request", "manda"), ("response", "recibe")):
                    if s[k]["solo_a"] or s[k]["solo_b"]:
                        lineas.append("%s %s: solo %s %s / solo %s %s" % (
                            s["llave"], nombre, na, s[k]["solo_a"], nb, s[k]["solo_b"]))
        if p["socket"]["a"] != p["socket"]["b"]:
            lineas.append("socket %s: %s / %s: %s" % (na, p["socket"]["a"], nb, p["socket"]["b"]))
        if lineas:
            print("\n[%s]" % p["pantalla"])
            for linea in lineas:
                print("  - " + linea)


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0],
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--qa", metavar="DIR", help="corrida del primer ambiente (default: la ultima de QA)")
    ap.add_argument("--cert", metavar="DIR", help="corrida del segundo (default: la ultima de CERT)")
    ap.add_argument("--nombres", default="qa,cert", help="como llamar a cada lado (default qa,cert)")
    ap.add_argument("--producto", default="cupo", help="cupo o el slug de consumo (default cupo)")
    ap.add_argument("--salida", metavar="DIR", help="donde dejar el comparativo")
    args = ap.parse_args(argv)
    na, nb = args.nombres.split(",")
    da = args.qa or buscar_ultima(na, args.producto)
    db = args.cert or buscar_ultima(nb, args.producto)
    if not (da and db):
        print("Falta una corrida: %s=%s, %s=%s. Corre `python -m colsubsidio_flow e2e --ambiente "
              "%s ...` o pasa --qa/--cert." % (na, da, nb, db, na if not da else nb))
        return 2
    ca, cb = leer_corrida(da), leer_corrida(db)
    pantallas = comparar(ca, cb)
    n = contar(pantallas)
    rutas = (probar_rutas(ca["meta"].get("base") or ""), probar_rutas(cb["meta"].get("base") or ""))
    salida = args.salida or os.path.join(EVIDENCIAS, "comparativo_%s_vs_%s_%s" % (
        na, nb, time.strftime("%Y-%m-%d_%H%M%S")))
    os.makedirs(salida, exist_ok=True)
    with open(os.path.join(salida, "comparativo.html"), "w", encoding="utf-8") as f:
        f.write(html_reporte(ca, cb, na, nb, pantallas, n, rutas))
    with open(os.path.join(salida, "comparativo.json"), "w", encoding="utf-8") as f:
        json.dump({"a": {"nombre": na, "dir": da}, "b": {"nombre": nb, "dir": db}, "conteo": n,
                   "rutas": {na: rutas[0], nb: rutas[1]}, "pantallas": pantallas}, f, ensure_ascii=False, indent=1, default=list)
    print("%s: %s\n%s: %s" % (na, da, nb, db))
    for ruta in RUTAS:
        if rutas[0].get(ruta) != rutas[1].get(ruta):
            print("ruta %s: %s %s / %s %s" % (ruta, na, rutas[0].get(ruta), nb, rutas[1].get(ruta)))
    imprimir(na, nb, pantallas, n)
    print("\nComparativo: %s" % os.path.join(salida, "comparativo.html"))
    return 0


if __name__ == "__main__":
    sys.exit(main())
