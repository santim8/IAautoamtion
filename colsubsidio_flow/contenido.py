"""Contenido esperado de cada producto (los textos de Figma, pantalla por
pantalla) y su comparacion con lo que muestra el front en el E2E.

El contenido vive en data/contenido/<producto>.json (se versiona) y se lee de
Figma con data/contenido/leer_figma.js (MCP de Figma). Hoy esta Mujeres: pagina
"flujo mujeres" (31:5631), leida el 10/11/2026.

  python -m colsubsidio_flow.contenido md [--producto mujeres]
      escribe data/contenido/<producto>.md: los textos por pantalla, las notas
      del UI y lo que cambia entre desktop y mobile
  python -m colsubsidio_flow.contenido comparar [CORRIDA] [--vista mobile]
      compara una corrida del E2E (su carpeta o su validador.json; sin nada, la
      ultima e2e/mock-e2e del producto en evidences/) y deja contenido.md y
      contenido.json en la carpeta de la corrida

El E2E (python -m colsubsidio_flow e2e --slug mujeres, y mock-e2e-consumo)
compara solo al cerrar: seccion "contenido" del reporte y contenido.md en la
evidencia.

Cada tramo que anota el E2E (lo que se veia en una pantalla) se compara asi:
  1. entre las pantallas de Figma de la etapa de esa ruta se elige la que mas
     se parece (mas textos encontrados, menos faltantes)
  2. cada texto de esa pantalla queda:
       igual     esta tal cual (sin contar espacios, nbsp ni comillas tipograficas)
       variable  coincide salvo los [corchetes] de Figma o un monto en $; se
                 anota que mostro el front
       difiere   no esta, pero hay uno parecido (>= 75 %): se muestran los dos
       falta     no esta y nada se le parece
       dato      numeros, montos, correos y nombres de ejemplo: no se comparan
  3. sobra: lo que muestra el front y no esta en ninguna pantalla de Figma de
     esa vista (p. ej. textos de Cupo en Consumo)
Las diferencias son WARN: Figma no siempre es la ultima palabra (el texto sale
de Drupal), asi que no tumban el veredicto. Lo que el front muestra solo al
interactuar (modales, errores) se compara si el E2E llego a verlo.
"""
import argparse
import difflib
import glob
import json
import os
import re
import sys
import time
import unicodedata

AQUI = os.path.dirname(os.path.abspath(__file__))
CARPETA = os.path.join(AQUI, "data", "contenido")
EVIDENCIAS = os.path.join(os.path.dirname(AQUI), "evidences")

# Nombre de la instancia de Figma que contiene el texto -> tipo de texto.
TIPOS = [
    (r"^Header", "encabezado"),
    (r"^footer|^Footer", "pie"),
    (r"^Button|^Link$|^Navigation", "boton"),
    (r"^Input", "campo"),
    (r"^Helper", "ayuda"),
    (r"^Alert", "alerta"),
    (r"^MenuItem", "opcion"),
    (r"^Checkbox", "casilla"),
    (r"^Selector Singular", "si/no"),
    (r"^Modal|^_Coberturas|^Description_", "modal"),
    (r"^stepper", "paso"),
    (r"^Item", "fila"),
    (r"^Frame \d+", "cargando"),
    (r"^Bullets", "vineta"),
]
SIN_COMPARAR = ("vineta",)
UMBRAL_PARECIDO = 0.75
PARECIDO_MINIMO = 0.5       # menos que esto: el tramo no se parece a la pantalla de Figma
MAX_AVISOS = 8              # WARN por tramo en el reporte; el resto queda en contenido.md
# Lo que el front pinta y no es contenido del flujo.
IGNORAR = re.compile(r"^(Modo mock activo|meses|SMMLV|[^\w]*)$", re.I)
# Para casar textos con [variables] o montos: [6 meses], [0,5 SMMLV] o un
# monto en $, [3] y el nombre del usuario ([User name]).
MESES = r"\d+\s*meses"
MONTO = r"\$?\s?\d[\d'.,]*(?:\s*SMMLV)?"
ENTERO = r"\d+"
NOMBRE = r"[^,.!¡?¿:;\n]{1,60}?"
MIN_PALABRAS_PARECIDO = 4   # con menos, el parecido engana ("Numero de cuenta" ~ "Numero de cuotas")
MARCO = ("Abandonar solicitud", "Volver", "Continuar", "Siguiente")
# Los nombres y correos de ejemplo van en "datos_ejemplo" del JSON (el
# placeholder correo@ejemplo.com si es contenido).
DATO = [re.compile(p) for p in (
    r"^\$?\s?[\d'.,]+\s*(%|meses)?$",       # 24, 1,62%, $280.534, 24 meses, 3001234567
    r"^\$[\d'.,]+,\s*\d+\s*meses$",         # $4'500.000, 36 meses
)]
COMILLAS = str.maketrans({"’": "'", "‘": "'", "“": '"', "”": '"'})
INVISIBLES = re.compile(r"[​‌‍⁠﻿]")
ESPACIOS = re.compile(r"\s+")


# -- texto
def normal(texto):
    """Sin espacios de mas, nbsp, invisibles ni comillas tipograficas."""
    texto = unicodedata.normalize("NFC", str(texto or ""))
    texto = INVISIBLES.sub("", texto).translate(COMILLAS).replace(" ", " ")
    return ESPACIOS.sub(" ", texto).strip()


def suelto(texto):
    """Para medir parecido: minusculas, sin tildes ni puntuacion."""
    texto = unicodedata.normalize("NFKD", normal(texto).lower())
    texto = "".join(c for c in texto if not unicodedata.combining(c))
    return ESPACIOS.sub(" ", re.sub(r"[^\w\s]", " ", texto)).strip()


def tipo_de(instancia):
    return next((t for p, t in TIPOS if instancia and re.search(p, instancia)), None)


def es_dato(texto, ejemplos=()):
    return texto in ejemplos or any(p.match(texto) for p in DATO)


def literal(texto):
    """El texto como palabra completa: 'No' no casa con 'Notificaciones'."""
    return re.compile(r"(?<!\w)%s(?!\w)" % re.escape(texto))


def patron(texto):
    """Regex de un texto con [variables] o montos en $; None si no tiene."""
    if "[" not in texto and "$" not in texto:
        return None
    partes, pos = [], 0
    for m in re.finditer(r"\$?\[([^\]]*)\]|\$\s?\d[\d'.,]*", texto):
        partes.append(re.escape(texto[pos:m.start()]))
        dentro = m.group(1)
        if dentro is None or re.search(r"SMMLV|\$", m.group(0)):
            variable = MONTO
        elif re.search(r"meses", dentro, re.I):
            variable = MESES
        elif re.match(r"^\s*(\d+|n)\s*$", dentro):
            variable = ENTERO
        else:
            variable = NOMBRE
        partes.append("(%s)" % variable)
        pos = m.end()
    if not pos:
        return None
    partes.append(re.escape(texto[pos:]))
    return re.compile(r"(?<!\w)%s(?!\w)" % "".join(partes))


# -- el contenido de Figma
_CACHE = {}


def archivo(producto):
    return os.path.join(CARPETA, "%s.json" % producto)


def cargar(producto):
    """El contenido del producto, o None si no hay archivo para el."""
    if producto not in _CACHE:
        ruta = archivo(producto)
        if not os.path.exists(ruta):
            _CACHE[producto] = None
        else:
            with open(ruta, encoding="utf-8") as f:
                _CACHE[producto] = preparar(json.load(f))
    return _CACHE[producto]


def numero(nombre):
    """'11.10 Oferta · ...' -> (11, 10); lo que no tiene numero va al final."""
    m = re.match(r"^(\d+)\.(\d+)", nombre or "")
    return (int(m.group(1)), int(m.group(2))) if m else (999, 0)


def lineas_de(texto):
    """Las lineas de un texto de Figma: una lista ("Si tu afiliacion...\\n
    Desembolsaremos...") se parte, un titulo partido a mano ("¿Cuales son
    tus\\ningresos mensuales?") no."""
    salida = []
    for linea in texto.split("\n"):
        previa = salida[-1].rstrip() if salida else ""
        if previa and linea.strip() and not re.search(r"[.:;?!»)]$", previa) \
                and linea.strip()[0].islower():
            salida[-1] = previa + " " + linea.strip()
        else:
            salida.append(linea)
    return salida


def preparar(datos):
    """Resuelve los indices a textos: cada pantalla queda con sus unidades
    (una por linea de texto de Figma, sin repetir) y su etapa."""
    textos = datos["textos"]
    ejemplos = {normal(t) for t in datos.get("datos_ejemplo") or ()}
    datos["_ejemplos"] = ejemplos
    for item in datos["pantallas"] + datos["notas"]:
        unidades, vistas = [], set()
        for t in item["textos"]:
            i, j = (t[0], t[1]) if isinstance(t, list) else (t, None)
            tipo = tipo_de(textos[j]) if j is not None else None
            for linea in lineas_de(textos[i]):
                n = normal(linea)
                if not n or n in vistas:
                    continue
                vistas.add(n)
                unidades.append({"texto": n, "tipo": tipo, "dato": es_dato(n, ejemplos),
                                 "lit": literal(n), "patron": patron(n)})
        item["unidades"] = unidades
        item["num"] = numero(item["nombre"])
        item["etapa"] = item["num"][0] if item["num"][0] != 999 else None
    datos["pantallas"].sort(key=lambda p: (p["vista"], p["num"]))
    return datos


def pantallas(datos, vista="desktop", etapas=None):
    return [p for p in datos["pantallas"] if p["vista"] == vista
            and (etapas is None or p["etapa"] in etapas)]


def etapas_de_ruta(datos, ruta):
    return {e["num"] for e in datos["etapas"] if ruta in (e.get("rutas") or ())}


def etapa(datos, num):
    return next((e for e in datos["etapas"] if e["num"] == num), {})


def comparables(pantalla):
    return [u for u in pantalla["unidades"] if not u["dato"] and u["tipo"] not in SIN_COMPARAR]


# -- comparar un tramo
def pagina_de(tramo):
    """Lineas normalizadas de lo que se veia: el texto de la pantalla (por
    lineas si el E2E las guardo) y lo que no sale en el texto: etiquetas,
    placeholders, opciones de las listas, botones y enlaces."""
    lineas = tramo.get("lineas") or [tramo.get("texto") or ""]
    vista = tramo.get("vista") or {}
    # valores: lo que ya traian los campos al anotar (Tipo de solicitud,
    # Modalidad): no sale en el texto de la pagina
    extra = list(tramo.get("valores") or [])
    extra += list(vista.get("titulos") or []) + list(vista.get("botones") or [])
    for campo in vista.get("campos") or []:
        extra += [campo.get("etiqueta"), campo.get("placeholder")] + list(campo.get("opciones") or [])
    extra += [e.get("texto") for e in vista.get("enlaces") or []]
    vistas, salida = set(), []
    for linea in lineas + extra:
        n = normal(linea)
        if n and n not in vistas:
            vistas.add(n)
            salida.append(n)
    return salida


def buscar(unidad, texto):
    """("igual" | "variable", lo que mostro el front) o (None, None)."""
    if unidad["lit"].search(texto):
        return "igual", unidad["texto"]
    if unidad["patron"]:
        m = unidad["patron"].search(texto)
        if m:
            return "variable", normal(m.group(0))
    return None, None


def mas_parecido(unidad, lineas):
    """(parecido, texto del front) de lo que mas se parece a la unidad."""
    objetivo = suelto(unidad["texto"])
    n = len(objetivo.split())
    mejor = (0.0, "")
    for linea in lineas:
        palabras = linea.split()
        if len(palabras) <= n + 3:
            candidatos = [linea]
        else:
            candidatos = [" ".join(palabras[i:i + k]) for k in (n - 1, n, n + 1) if k > 0
                          for i in range(len(palabras) - k + 1)]
        for c in candidatos:
            sc = suelto(c)
            # uno dentro del otro (el front sin la cola nueva de Figma): difiere
            if len(sc.split()) >= MIN_PALABRAS_PARECIDO and (sc in objetivo or objetivo in sc) \
                    and UMBRAL_PARECIDO > mejor[0]:
                mejor = (UMBRAL_PARECIDO, c)
            sm = difflib.SequenceMatcher(None, objetivo, sc)
            if sm.real_quick_ratio() <= mejor[0] or sm.quick_ratio() <= mejor[0]:
                continue
            r = sm.ratio()
            if r > mejor[0]:
                mejor = (r, c)
    return mejor


def es_marco(u):
    """Encabezado, pie, stepper y botones de navegacion: estan en casi todas."""
    return u["tipo"] in ("encabezado", "pie", "paso") or u["texto"] in MARCO


def puntaje(pantalla, texto):
    """(encontrados - faltantes, proporcion encontrada, -total): gana la que
    mas se parece; a igualdad, la que tiene menos que no se vio (7.2
    'Calculando' y no 7.0 'Inicial' si el boton dice Calculando). Una
    pantalla de la que solo se ve el marco no compite (9.0 'Cargando' contra
    una oferta que no es la de Figma)."""
    unidades = comparables(pantalla)
    halladas = [u for u in unidades if buscar(u, texto)[0]]
    total = len(unidades)
    compite = any(not es_marco(u) for u in halladas)
    clave = (compite, len(halladas) - (total - len(halladas)),
             len(halladas) / total if total else 0.0, -total)
    return clave, len(halladas), total


def sobrantes(lineas, todas, ejemplos):
    """Lo del front que no esta en ninguna pantalla de Figma de la vista."""
    resto = []
    for linea in lineas:
        for u in todas:
            if u["texto"] in linea or (u["patron"] and u["patron"].search(linea)):
                linea = u["lit"].sub("\x00", linea)
                if u["patron"]:
                    linea = u["patron"].sub("\x00", linea)
        for pedazo in linea.split("\x00"):
            palabras = pedazo.split()
            # sin los montos y porcentajes de las puntas ("$4.500 Recuerda que...")
            while palabras and es_dato(palabras[0].strip(".,:;"), ejemplos):
                palabras.pop(0)
            while palabras and es_dato(palabras[-1].strip(".,:;"), ejemplos):
                palabras.pop()
            p = " ".join(palabras).strip(" .,:;·•|-–—")
            if len(p) > 1 and not IGNORAR.match(p) and not es_dato(p, ejemplos) and p not in resto:
                resto.append(p)
    return resto


def comparar_tramo(datos, ruta, indice, tramo, vista, todas):
    etapas = etapas_de_ruta(datos, ruta)
    candidatas = pantallas(datos, vista, etapas or None) if etapas else \
        [p for p in pantallas(datos, vista) if p["etapa"]]
    lineas = pagina_de(tramo)
    # en una sola cadena: un texto que el front parte en dos lineas (un <br>)
    # sigue casando entero
    texto = " ".join(lineas)
    mejor, clave = None, None
    for p in candidatas:
        k = puntaje(p, texto)
        if clave is None or k[0] > clave[0]:
            mejor, clave = p, k
    r = {"pantalla": ruta, "tramo": indice, "ruta": tramo.get("ruta"), "vista": vista,
         "figma": {"id": mejor["id"], "nombre": mejor["nombre"]} if mejor else None,
         "parecido": round(clave[1] / clave[2], 2) if mejor and clave[2] else 0.0,
         "iguales": [], "variables": [], "difieren": [], "faltan": [], "datos": [], "sobran": []}
    if mejor:
        for u in mejor["unidades"]:
            if u["tipo"] in SIN_COMPARAR:
                continue
            if u["dato"]:
                r["datos"].append(u["texto"])
                continue
            estado, visto = buscar(u, texto)
            if estado == "igual":
                r["iguales"].append(u["texto"])
            elif estado == "variable":
                r["variables"].append({"figma": u["texto"], "front": visto, "tipo": u["tipo"]})
            else:
                parecido, front = (mas_parecido(u, lineas)
                                   if len(u["texto"].split()) >= MIN_PALABRAS_PARECIDO else (0.0, ""))
                if parecido >= UMBRAL_PARECIDO:
                    r["difieren"].append({"figma": u["texto"], "front": front, "tipo": u["tipo"],
                                          "parecido": round(parecido, 2)})
                else:
                    r["faltan"].append({"figma": u["texto"], "tipo": u["tipo"]})
    sobran = sobrantes(tramo.get("lineas") or [normal(tramo.get("texto"))], todas,
                       datos["_ejemplos"])
    # lo que ya salio como la otra mitad de un "difiere" no se repite
    pares = [suelto(d["front"]) for d in r["difieren"]]
    r["sobran"] = [s for s in sobran if not any(suelto(s) and (suelto(s) in p or p in suelto(s))
                                                for p in pares)]
    return r


def comparar(datos, tramos_por_pantalla, vista="desktop"):
    """Una entrada por tramo anotado, en el orden del flujo."""
    unicas = {}
    for p in pantallas(datos, vista):
        for u in p["unidades"]:
            if not u["dato"]:       # un "36" de Figma no debe partir lo que sobra
                unicas.setdefault(u["texto"], u)
    for nota in datos["notas"]:         # opciones de las listas documentadas aparte
        for u in nota["unidades"]:
            if u["tipo"] == "opcion":
                unicas.setdefault(u["texto"], u)
    todas = sorted(unicas.values(), key=lambda u: -len(u["texto"]))
    resultados = []
    for ruta, tramos in (tramos_por_pantalla or {}).items():
        for i, tramo in enumerate(tramos):
            resultados.append(comparar_tramo(datos, ruta, i, tramo, vista, todas))
    return resultados


def limpio(resultado):
    return not (resultado["difieren"] or resultado["faltan"] or resultado["sobran"])


def resumen(resultados):
    return {k: sum(len(r[k]) for r in resultados)
            for k in ("iguales", "variables", "difieren", "faltan", "sobran", "datos")}


def avisos(r):
    """Las diferencias de un tramo, una por linea, para el reporte."""
    salida = ["difiere: Figma «%s» / front «%s»" % (d["figma"], d["front"]) for d in r["difieren"]]
    salida += ["falta: «%s»%s" % (f["figma"], " (%s)" % f["tipo"] if f["tipo"] else "")
               for f in r["faltan"]]
    salida += ["sobra (no esta en Figma): «%s»" % corto(s, 200) for s in r["sobran"]]
    return salida


def corto(texto, n=160):
    texto = normal(texto)
    return texto if len(texto) <= n else texto[:n - 1] + "…"


def titulo(r):
    return "%s (%d) ~ Figma %s" % (r["pantalla"], r["tramo"] + 1,
                                   r["figma"]["nombre"] if r["figma"] else "sin pantalla")


# -- salidas
def md_resultados(resultados, datos, encabezado):
    fuente = datos["fuente"]
    tot = resumen(resultados)
    filas = ["# Contenido vs Figma", "", encabezado, "",
             "Figma: [%s](%s), leido el %s." % (fuente["pagina"]["nombre"], fuente["figma"], fuente["leido"]),
             "", "| | textos |", "|---|---|"]
    filas += ["| %s | %d |" % (k, v) for k, v in tot.items()]
    for r in resultados:
        filas += ["", "## %s" % titulo(r), "",
                  "Ruta `%s`, parecido %d %%%s." % (r["ruta"], r["parecido"] * 100,
                                                    "" if r["parecido"] >= PARECIDO_MINIMO else
                                                    " (no se parece a ninguna pantalla de Figma de la etapa)")]
        if limpio(r):
            filas += ["", "Todo igual (%d textos)." % len(r["iguales"])]
        if r["difieren"]:
            filas += ["", "| Figma | Front | parecido |", "|---|---|---|"]
            filas += ["| %s | %s | %d %% |" % (celda(d["figma"]), celda(d["front"]), d["parecido"] * 100)
                      for d in r["difieren"]]
        if r["faltan"]:
            filas += ["", "**Faltan:**"] + ["- %s%s" % (f["figma"], " `%s`" % f["tipo"] if f["tipo"] else "")
                                            for f in r["faltan"]]
        if r["sobran"]:
            filas += ["", "**Sobran (no estan en Figma):**"] + ["- %s" % corto(s, 300) for s in r["sobran"]]
        if r["variables"]:
            filas += ["", "**Con valores variables:**"] + ["- %s → %s" % (v["figma"], v["front"])
                                                            for v in r["variables"]]
        if r["iguales"]:
            filas += ["", "<details><summary>Iguales (%d)</summary>" % len(r["iguales"]), ""]
            filas += ["- %s" % t for t in r["iguales"]] + ["", "</details>"]
    return "\n".join(filas) + "\n"


def celda(texto):
    return normal(texto).replace("|", "\\|")


def escribir(directorio, resultados, datos, encabezado):
    with open(os.path.join(directorio, "contenido.json"), "w", encoding="utf-8") as f:
        json.dump({"figma": datos["fuente"], "resumen": resumen(resultados), "tramos": resultados},
                  f, ensure_ascii=False, indent=1)
    ruta = os.path.join(directorio, "contenido.md")
    with open(ruta, "w", encoding="utf-8") as f:
        f.write(md_resultados(resultados, datos, encabezado))
    return ruta


def vista_de(opciones):
    return "mobile" if (opciones or {}).get("dispositivo") else "desktop"


def validar(estado, opciones, directorio, producto):
    """Lo que corre el E2E al cerrar: compara lo anotado, deja la seccion
    "contenido" del reporte y contenido.md en la evidencia. Devuelve el resumen
    o None si el producto no tiene contenido guardado."""
    from .core import reporte as log
    datos = cargar(producto)
    if not datos or not estado.get("pantallas"):
        return None
    vista = vista_de(opciones)
    log.seccion("contenido")
    resultados = comparar(datos, estado["pantallas"], vista)
    ruta = escribir(directorio, resultados, datos,
                    "Corrida E2E de %s (%s)." % (producto, vista))
    log.info("Textos de Figma (%s, %s, leido %s) contra %d pantalla(s) vistas: %s"
             % (datos["fuente"]["pagina"]["nombre"], vista, datos["fuente"]["leido"],
                len(resultados), ruta))
    for r in resultados:
        if r["parecido"] < PARECIDO_MINIMO:
            log.warning("%s: no se parece a ninguna pantalla de Figma de la etapa (%d %% de los "
                        "textos de la mas cercana)" % (titulo(r), r["parecido"] * 100))
        if limpio(r):
            log.pass_("%s: %d textos iguales%s" % (titulo(r), len(r["iguales"]),
                                                   ", %d con valores variables" % len(r["variables"])
                                                   if r["variables"] else ""))
            continue
        lista = avisos(r)
        log.warning("%s: %d iguales, %d difieren, %d faltan, %d sobran"
                    % (titulo(r), len(r["iguales"]), len(r["difieren"]), len(r["faltan"]),
                       len(r["sobran"])))
        for a in lista[:MAX_AVISOS]:
            log.warning("  " + a)
        if len(lista) > MAX_AVISOS:
            log.warning("  ... y %d mas en contenido.md" % (len(lista) - MAX_AVISOS))
    return dict(resumen(resultados), vista=vista, reporte=ruta)


# -- el .md del contenido de Figma
def notas_de(datos):
    """{id de pantalla: [notas]} con las notas del UI que estan debajo de
    cada pantalla en el lienzo, y las que no son de ninguna (generales)."""
    por_pantalla, generales = {}, []
    for nota in datos["notas"]:
        if nota["nombre"] in ("Headings", "Titles"):
            continue
        nx, ny = nota["pos"][0], nota["pos"][1]
        debajo = [p for p in pantallas(datos, nota["vista"]) if p["pos"][1] < ny
                  and p["pos"][0] - 60 <= nx <= p["pos"][0] + p["pos"][2]]
        if nota["vista"] not in ("desktop", "mobile") or not debajo:
            generales.append(nota)
        else:
            dueno = max(debajo, key=lambda p: p["pos"][1])
            por_pantalla.setdefault(dueno["id"], []).append(nota)
    return por_pantalla, generales


def encabezados(datos, vista="desktop"):
    """{etapa: [textos de los Headings que estan sobre sus pantallas]}."""
    salida = {}
    for nota in datos["notas"]:
        if nota["nombre"] not in ("Headings", "Titles") or nota["vista"] != vista:
            continue
        nx, ny, nw = nota["pos"][0], nota["pos"][1], nota["pos"][2]
        abajo = [p for p in pantallas(datos, vista) if p["pos"][1] > ny
                 and nx - 60 <= p["pos"][0] <= nx + nw]
        if not abajo:
            continue
        num = min(abajo, key=lambda p: p["pos"][1])["etapa"]
        textos = [u["texto"] for u in nota["unidades"] if not u["texto"].startswith("Status")]
        lista = salida.setdefault(num, [])
        lista += [t for t in textos if t not in lista]
    return salida


def linea_md(u):
    marca = "`%s` " % u["tipo"] if u["tipo"] else ""
    return "- %s%s%s" % (marca, u["texto"], " *(dato de ejemplo)*" if u["dato"] else "")


def nota_md(nota):
    textos = [u["texto"] for u in nota["unidades"]]
    if not textos:
        return []
    if nota["nombre"] == "Menu or Dropdown":
        return ["> **Opciones:** " + " / ".join(textos)]
    if len(textos) == 1:
        return ["> " + textos[0]]
    return ["> **%s** %s" % (textos[0].rstrip(":") + ":", " / ".join(textos[1:]))]


def diferencias_vistas(datos):
    """[(nombre, solo desktop, solo mobile, cambios)] de cada pantalla."""
    mobile = {p["num"]: p for p in pantallas(datos, "mobile")}
    salida = []
    for d in pantallas(datos, "desktop"):
        m = mobile.get(d["num"])
        if not m:
            continue
        td = [u["texto"] for u in d["unidades"] if u["tipo"] not in ("encabezado", "pie")]
        tm = [u["texto"] for u in m["unidades"] if u["tipo"] not in ("encabezado", "pie")]
        solo_d = [t for t in td if t not in tm]
        solo_m = [t for t in tm if t not in td]
        cambios = []
        for t in list(solo_d):
            par = difflib.get_close_matches(t, solo_m, n=1, cutoff=0.8)
            if par:
                cambios.append((t, par[0]))
                solo_d.remove(t)
                solo_m.remove(par[0])
        if solo_d or solo_m or cambios:
            salida.append((d["nombre"], solo_d, solo_m, cambios))
    return salida


def md_contenido(datos):
    fuente = datos["fuente"]
    por_pantalla, generales = notas_de(datos)
    heads = encabezados(datos)
    filas = ["# Contenido de Figma: %s" % datos["producto"].replace("-", " ").title(), "",
             "Generado por `python -m colsubsidio_flow.contenido md` desde `%s.json`; no editar a mano."
             % datos["producto"], "",
             "- Figma: [%s](%s) (archivo `%s`, pagina `%s`)" % (fuente["pagina"]["nombre"], fuente["figma"],
                                                              fuente["archivo"], fuente["pagina"]["id"]),
             "- Feature %s" % fuente["feature"],
             "- Leido el %s. %s" % (fuente["leido"], fuente["como"]),
             "- %d pantallas desktop, %d mobile, %d textos distintos." % (
                 len(pantallas(datos, "desktop")), len(pantallas(datos, "mobile")), len(datos["textos"])),
             "",
             "El E2E compara contra esto al cerrar (seccion *contenido* del reporte). Los tipos entre "
             "comillas invertidas salen del componente de Figma que contiene el texto. *Dato de ejemplo* "
             "son valores que el front cambia (montos, correos, nombres): no se comparan.", ""]
    for e in datos["etapas"]:
        lista = pantallas(datos, "desktop", {e["num"]})
        if not lista:
            continue
        filas += ["## %d. %s%s" % (e["num"], e["nombre"], " (HU %s)" % e["hu"] if e["hu"] else ""), ""]
        if e.get("rutas"):
            filas += ["Rutas del front: %s." % ", ".join("`%s`" % r for r in e["rutas"]), ""]
        if e.get("nota"):
            filas += [e["nota"] + ".", ""]
        if heads.get(e["num"]):
            filas += ["Encabezados en Figma: %s." % " · ".join(heads[e["num"]]), ""]
        previa = None
        for p in lista:
            filas += ["### %s (`%s`)" % (p["nombre"], p["id"]), ""]
            us = [u for u in p["unidades"] if u["tipo"] not in SIN_COMPARAR]
            if not us:
                filas += ["Sin textos (imagen o componente de otro equipo).", ""]
            elif previa:
                antes = [u["texto"] for u in previa["unidades"]]
                ahora = [u["texto"] for u in us]
                mas = [u for u in us if u["texto"] not in antes]
                menos = [t for t in antes if t not in ahora]
                if len(mas) < len(us) and len(mas) + len(menos) <= max(3, len(us) // 2):
                    filas += ["Igual a %s%s" % (previa["nombre"].split(" ")[0],
                                                ":" if mas or menos else ".")]
                    filas += ["- **+** %s" % linea_md(u)[2:] for u in mas]
                    filas += ["- **−** %s" % t for t in menos]
                else:
                    filas += [linea_md(u) for u in us]
                filas.append("")
            else:
                filas += [linea_md(u) for u in us] + [""]
            for nota in por_pantalla.get(p["id"], []):
                filas += nota_md(nota) + [""]
            previa = p if us else previa
    difs = diferencias_vistas(datos)
    filas += ["## Desktop vs mobile", "",
              "Lo que cambia entre las dos versiones de cada pantalla (sin contar encabezado y pie; "
              "espacios dobles o al final no cuentan).", ""]
    for nombre, solo_d, solo_m, cambios in difs:
        filas += ["### %s" % nombre, ""]
        filas += ["- cambia: desktop «%s» → mobile «%s»" % c for c in cambios]
        filas += ["- solo desktop: %s" % t for t in solo_d]
        filas += ["- solo mobile: %s" % t for t in solo_m]
        filas.append("")
    filas += ["## Notas generales del UI", ""]
    for nota in generales:
        filas += ["### %s (`%s`)" % (nota["nombre"], nota["id"]), ""]
        filas += ["- %s" % u["texto"] for u in nota["unidades"]] + [""]
    return "\n".join(filas)


# -- linea de comandos
def ultima_corrida(producto):
    candidatas = [d for d in glob.glob(os.path.join(EVIDENCIAS, "*e2e*_%s_*" % producto))
                  if os.path.exists(os.path.join(d, "validador.json"))]
    return max(candidatas, key=os.path.getmtime) if candidatas else None


def cmd_comparar(args):
    corrida = args.corrida or ultima_corrida(args.producto or "mujeres")
    if not corrida:
        print("No hay corridas e2e de %s con validador.json en %s" % (args.producto, EVIDENCIAS))
        return 1
    ruta_v = corrida if corrida.endswith(".json") else os.path.join(corrida, "validador.json")
    with open(ruta_v, encoding="utf-8") as f:
        v = json.load(f)
    producto = args.producto or v.get("producto") or "mujeres"
    datos = cargar(producto)
    if not datos:
        print("No hay contenido de Figma para %s (%s)" % (producto, archivo(producto)))
        return 1
    if not v.get("pantallas"):
        print("La corrida no anoto pantallas (el inventario existe desde el 29/10)")
        return 1
    vista = args.vista or ("mobile" if v.get("dispositivo") else "desktop")
    resultados = comparar(datos, v["pantallas"], vista)
    ruta = escribir(os.path.dirname(ruta_v), resultados, datos,
                    "Corrida `%s` (%s, %s, %s)." % (os.path.basename(os.path.dirname(ruta_v)),
                                                    v.get("documento"), vista, v.get("inicio")))
    for r in resultados:
        print("%-70s parecido %3d%%  %s" % (titulo(r)[:70], r["parecido"] * 100,
                                           "igual" if limpio(r) else "%d difieren, %d faltan, %d sobran"
                                           % (len(r["difieren"]), len(r["faltan"]), len(r["sobran"]))))
    print("Total: %s" % ", ".join("%s %d" % kv for kv in resumen(resultados).items()))
    print("Reporte: %s" % ruta)
    return 0


def cmd_md(args):
    producto = args.producto or "mujeres"
    datos = cargar(producto)
    if not datos:
        print("No hay %s" % archivo(producto))
        return 1
    ruta = os.path.join(CARPETA, "%s.md" % producto)
    with open(ruta, "w", encoding="utf-8") as f:
        f.write(md_contenido(datos))
    print(ruta)
    return 0


def main(argv=None):
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser(prog="python -m colsubsidio_flow.contenido",
                                 description=__doc__.split("\n\n")[0])
    sub = ap.add_subparsers(dest="comando", required=True)
    md = sub.add_parser("md", help="escribe data/contenido/<producto>.md")
    md.add_argument("--producto", default="mujeres")
    co = sub.add_parser("comparar", help="compara una corrida del E2E contra Figma")
    co.add_argument("corrida", nargs="?", help="carpeta de la corrida o su validador.json")
    co.add_argument("--producto", help="default: el de la corrida")
    co.add_argument("--vista", choices=("desktop", "mobile"))
    args = ap.parse_args(argv)
    inicio = time.time()
    codigo = cmd_md(args) if args.comando == "md" else cmd_comparar(args)
    if args.comando == "comparar":
        print("(%.1f s)" % (time.time() - inicio))
    return codigo


if __name__ == "__main__":
    sys.exit(main())
