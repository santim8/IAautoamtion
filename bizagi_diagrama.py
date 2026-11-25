#!/usr/bin/env python3
"""Diagrama de procesos de Bizagi de un caso, con el recorrido marcado.

    python bizagi_diagrama.py 332265 [332263 ...] [--bloqueo "Nombre actividad"] [--salida DIR]

Lee lo mismo que la "Consulta Grafica" del portal (sin navegador):
  /Rest/Cases/WorkitemsGuid?idCase=&idWorkFlow=      actividades del caso (cerradas / abiertas)
  /Rest/Reports/Components/ProcessDefinition         elementos del proceso (nombre, tipo)
  /Rest/Reports/Components/ProcessGraphicInfo        posiciones y flechas (BPMN DI)
y baja por los subprocesos (CallActivity) del caso. Agrega las tablas de la
pestana Seguimiento del caso (trazabilidad e integraciones, ver
bizagi_seguimiento.py). Deja en --salida:
  diagrama_<casos>.html  pagina con un SVG por proceso (verde = recorrido,
                         ambar = abierta/en espera, rojo = --bloqueo)
  diagrama_<casos>.json  los datos crudos
Solo lectura: no cambia nada en Bizagi.
"""
import argparse
import html
import json
import os
import sys
from datetime import datetime

import bizagi_api as bapi
import bizagi_seguimiento as bseg

RAIZ = os.path.dirname(os.path.abspath(__file__))
TAREAS = {"NoneTask", "ServiceTask", "ScriptTask", "UserTask", "ManualTask", "SendTask",
          "ReceiveTask", "BusinessRuleTask", "CallActivity", "SubProcess", "Task"}
# eventos que quedan abiertos todo el caso: escuchan, no bloquean
OYENTES = ("Recibir cancelación de la solicitud", "Actualizar tiempo máximo gestión",
           "Tiempo máximo de gestión", "Desactivar tiempo máximo gestión",
           "Desactivar tiempo recuperación", "Calculo Crédito")


class Lector:
    def __init__(self):
        self.bz = bapi.Bizagi()
        self.bz.asegurar()
        self._defs, self._gis = {}, {}

    def definicion(self, wf):
        if wf not in self._defs:
            self._defs[wf] = self.bz.pedir("GET", "/Rest/Reports/Components/ProcessDefinition",
                                           params={"processId": wf})
            self._gis[wf] = self.bz.pedir("GET", "/Rest/Reports/Components/ProcessGraphicInfo",
                                          params={"processId": wf})
        return self._defs[wf], self._gis[wf]

    def workflow_principal(self, id_caso):
        """idWorkFlow del proceso principal del caso (lo da el buscador)."""
        r = self.bz.pedir("GET", "/Rest/Cases/%s/SummaryGuid" % id_caso,
                          params={"eventAsTasks": "true", "onlyUserWorkItems": "false",
                                  "mobileDevice": "false"})
        for k in ("idWorkflow", "idWorkFlow", "idProcess"):
            if r.get(k):
                return int(r[k])
        raise RuntimeError("no encontre el idWorkflow del caso %s: %s" % (id_caso, list(r)))

    def recorrer(self, id_caso, wf, nivel=0):
        wi = self.bz.pedir("GET", "/Rest/Cases/WorkitemsGuid",
                           params={"idCase": id_caso, "idWorkFlow": wf})
        d, g = self.definicion(wf)
        nodo = {"idCase": id_caso, "idWorkFlow": wf, "nombre": (wi.get("nameProcess") or "").strip(),
                "nivel": nivel, "path": wi.get("pathWorkItems") or [], "hijos": [],
                "def": d, "gi": g}
        # un evento de fin "abierto" es un proceso que ya llego al final
        tipos = {e["id"]: e.get("elementType", "") for e in d.get("flowElements") or []}
        for w in nodo["path"]:
            if w.get("wiClosed") != 1 and tipos.get(w.get("guidTask"), "").endswith("End"):
                w["wiClosed"] = 1
        for w in nodo["path"]:
            for it in ((w.get("subProcess") or {}).get("items") or []):
                nodo["hijos"].append(self.recorrer(it["idCase"], it["idWorkflow"], nivel + 1))
        return nodo


# --- SVG ---------------------------------------------------------------------

def _e(t):
    return html.escape(t or "", quote=True)


def _lineas(texto, ancho, px=6.1):
    maxc = max(6, int(ancho / px))
    out, cur = [], ""
    for p in (texto or "").split():
        if cur and len(cur) + 1 + len(p) > maxc:
            out.append(cur)
            cur = p
        else:
            cur = (cur + " " + p).strip()
    if cur:
        out.append(cur)
    return out[:5]


def _texto(x, y, lineas, cls="lbl", alto=13, arriba=False):
    y0 = y if arriba else y - (len(lineas) - 1) * alto / 2
    spans = "".join('<tspan x="%.1f" y="%.1f">%s</tspan>' % (x, y0 + i * alto, _e(l))
                    for i, l in enumerate(lineas))
    return '<text class="%s" text-anchor="middle" dominant-baseline="middle">%s</text>' % (cls, spans)


def svg_proceso(nodo, bloqueo=()):
    d, g = nodo["def"], nodo["gi"]
    elems = {e["id"]: e for e in d.get("flowElements") or []}
    estado = {}
    for w in nodo["path"]:
        nombre = (w.get("nameTask") or "").strip()
        if w.get("wiClosed") == 1:
            estado[w["guidTask"]] = "v"
        elif nombre in bloqueo:
            estado[w["guidTask"]] = "b"
        elif nombre in OYENTES:
            estado[w["guidTask"]] = "l"
        else:
            estado[w["guidTask"]] = "o"
    de = g["bpmnPlane"]["diagramElements"]
    W = max([x["bounds"]["x"] + x["bounds"]["width"] for x in de] +
            [p["x"] for x in de for p in x.get("waypoints") or []] + [100]) + 20
    H = max([x["bounds"]["y"] + x["bounds"]["height"] for x in de] +
            [p["y"] for x in de for p in x.get("waypoints") or []] + [100]) + 20
    hitos = {m["id"]: m.get("displayName") for m in d.get("milestones") or []}
    fondo, flechas, nodos, textos = [], [], [], []
    for x in de:
        ref, b = x["bpmnElementRef"], x["bounds"]
        if ref in hitos:
            fondo.append('<rect class="hito" x="%s" y="%s" width="%s" height="%s"/>'
                         % (b["x"], b["y"], b["width"], b["height"]))
            fondo.append('<text class="hito-t" x="%.1f" y="%.1f" text-anchor="end">%s</text>'
                         % (b["x"] + b["width"] - 12, b["y"] + 22, _e(hitos[ref])))
            continue
        e = elems.get(ref)
        if not e:
            continue
        t = e.get("elementType", "")
        nombre = (e.get("displayName") or "").strip()
        if t == "SequenceFlow":
            pts = x.get("waypoints") or []
            if len(pts) < 2:
                continue
            src = ((e.get("sourceRef") or {}).get("baref") or {}).get("ref")
            dst = ((e.get("targetRef") or {}).get("baref") or {}).get("ref")
            v = estado.get(src) == "v" and estado.get(dst) in ("v", "o", "b", "l")
            flechas.append('<polyline class="f%s" points="%s" marker-end="url(#%s)"/>' % (
                " v" if v else "", " ".join("%.1f,%.1f" % (p["x"], p["y"]) for p in pts),
                "fv" if v else "fa"))
            if nombre and x.get("labelBounds"):
                lb = x["labelBounds"]
                textos.append(_texto(lb["x"] + lb["width"] / 2, lb["y"] + lb["height"] / 2,
                                     _lineas(nombre, max(lb["width"], 90)), "flbl"))
            continue
        cls = "n " + estado.get(ref, "")
        cx, cy = b["x"] + b["width"] / 2, b["y"] + b["height"] / 2
        tip = '<title>%s%s</title>' % (_e(nombre or t), {
            "v": " · recorrida", "o": " · abierta", "b": " · BLOQUEO", "l": " · en espera (oyente)"}.get(estado.get(ref), ""))
        if t in TAREAS or t.endswith("Task"):
            sub = t in ("CallActivity", "SubProcess")
            nodos.append('<g class="%s" data-n="%s">%s<rect x="%s" y="%s" width="%s" height="%s" rx="9"%s/>'
                         % (cls, _e(nombre), tip, b["x"], b["y"], b["width"], b["height"],
                            ' stroke-width="3"' if sub else ""))
            if sub:
                nodos.append('<rect class="mk" x="%.1f" y="%.1f" width="12" height="12"/>'
                             '<path class="mkl" d="M%.1f %.1fh8M%.1f %.1fv8"/>'
                             % (cx - 6, b["y"] + b["height"] - 15, cx - 4, b["y"] + b["height"] - 9,
                                cx, b["y"] + b["height"] - 13))
            if t == "ServiceTask":
                nodos.append('<circle class="mk" cx="%.1f" cy="%.1f" r="5"/><circle class="mk" cx="%.1f" cy="%.1f" r="2"/>'
                             % (b["x"] + 10, b["y"] + 10, b["x"] + 10, b["y"] + 10))
            nodos.append(_texto(cx, cy, _lineas(nombre, b["width"] - 8)) + "</g>")
        elif "Gateway" in t:
            r = min(b["width"], b["height"]) / 2
            mk = {"ExclusiveGateway": '<path class="mkl" d="M%.1f %.1fl10 10M%.1f %.1fl-10 10"/>'
                  % (cx - 5, cy - 5, cx + 5, cy - 5),
                  "ParallelGateway": '<path class="mkl" d="M%.1f %.1fh14M%.1f %.1fv14"/>'
                  % (cx - 7, cy, cx, cy - 7),
                  "InclusiveGateway": '<circle class="mkc" cx="%.1f" cy="%.1f" r="7"/>' % (cx, cy),
                  "EventBasedGateway": '<circle class="mkc" cx="%.1f" cy="%.1f" r="8"/><circle class="mkc" cx="%.1f" cy="%.1f" r="5"/>'
                  % (cx, cy, cx, cy)}.get(t, "")
            nodos.append('<g class="%s" data-n="%s">%s<polygon points="%.1f,%.1f %.1f,%.1f %.1f,%.1f %.1f,%.1f"/>%s</g>'
                         % (cls, _e(nombre), tip, cx, cy - r, cx + r, cy, cx, cy + r, cx - r, cy, mk))
            if nombre:
                lb = x.get("labelBounds") or {"x": cx - 50, "y": cy + r + 4, "width": 100, "height": 30}
                textos.append(_texto(lb["x"] + lb["width"] / 2, max(lb["y"], cy + r) + 10, _lineas(nombre, max(lb["width"], 100)), "elbl", 12, True))
        else:  # eventos
            r = min(b["width"], b["height"]) / 2
            fin = t.endswith("End")
            extra = ""
            if "Intermediate" in t:
                extra += '<circle class="mkc" cx="%.1f" cy="%.1f" r="%.1f"/>' % (cx, cy, r - 3)
            if t.startswith("Timer"):
                extra += '<path class="mkl" d="M%.1f %.1fv-6M%.1f %.1fh5"/>' % (cx, cy, cx, cy)
            if t.startswith("Link"):
                extra += '<path class="mkl" d="M%.1f %.1fh8l-3 -3M%.1f %.1fl-3 3"/>' % (cx - 5, cy, cx + 3, cy)
            if t.startswith("Terminate"):
                extra += '<circle class="mkf" cx="%.1f" cy="%.1f" r="%.1f"/>' % (cx, cy, r - 5)
            nodos.append('<g class="%s ev%s" data-n="%s">%s<circle cx="%.1f" cy="%.1f" r="%.1f"%s/>%s</g>'
                         % (cls, " fin" if fin else "", _e(nombre), tip, cx, cy, r,
                            ' stroke-width="3"' if fin else "", extra))
            if nombre:
                lb = x.get("labelBounds") or {"x": cx - 50, "y": cy + r + 4, "width": 100, "height": 30}
                textos.append(_texto(lb["x"] + lb["width"] / 2, max(lb["y"], cy + r) + 10, _lineas(nombre, max(lb["width"], 100)), "elbl", 12, True))
    defs = ('<defs><marker id="fa" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" orient="auto-start-reverse">'
            '<path class="fa" d="M0 0L10 5L0 10z"/></marker>'
            '<marker id="fv" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" orient="auto-start-reverse">'
            '<path class="fv" d="M0 0L10 5L0 10z"/></marker></defs>')
    return ('<svg class="bpmn" viewBox="0 0 %d %d" data-w="%d" role="img" aria-label="Diagrama del proceso %s">%s%s%s%s%s</svg>'
            % (W, H, W, _e(nodo["nombre"]), defs, "".join(fondo), "".join(flechas), "".join(nodos), "".join(textos)))


# --- pagina ------------------------------------------------------------------

CSS = """
:root {
  --bg: #f4f6f8; --surface: #ffffff; --ink: #17212b; --muted: #5b6875; --line: #d6dde4;
  --grid: #eef2f5; --node: #ffffff; --node-line: #8a97a5;
  --done: #1c7c54; --done-soft: #dff2e8; --open: #b86e00; --open-soft: #fdf0d8;
  --wait: #6d7f91; --wait-soft: #e8eef4; --block: #c0262d; --block-soft: #fbe3e3; --accent: #23577a;
  --f-display: "Space Grotesk", "Segoe UI", system-ui, sans-serif;
  --f-body: "IBM Plex Sans", "Segoe UI", system-ui, sans-serif;
  --f-mono: "IBM Plex Mono", ui-monospace, Consolas, monospace;
}
@media (prefers-color-scheme: dark) { :root:not([data-theme="light"]) {
  --bg: #0f1419; --surface: #161d24; --ink: #e2e8ee; --muted: #93a1ae; --line: #2a3540;
  --grid: #1b242d; --node: #1d2630; --node-line: #6f7f8f;
  --done: #4cc38a; --done-soft: #143326; --open: #f2a93b; --open-soft: #3a2a10;
  --wait: #9fb0c0; --wait-soft: #222d38; --block: #ff6b6b; --block-soft: #3d1618; --accent: #7db7e0; color-scheme: dark; } }
:root[data-theme="dark"] {
  --bg: #0f1419; --surface: #161d24; --ink: #e2e8ee; --muted: #93a1ae; --line: #2a3540;
  --grid: #1b242d; --node: #1d2630; --node-line: #6f7f8f;
  --done: #4cc38a; --done-soft: #143326; --open: #f2a93b; --open-soft: #3a2a10;
  --wait: #9fb0c0; --wait-soft: #222d38; --block: #ff6b6b; --block-soft: #3d1618; --accent: #7db7e0; color-scheme: dark; }
* { box-sizing: border-box; }
body { background: var(--bg); color: var(--ink); font: 15px/1.55 var(--f-body);
  padding-left: max(16px, env(safe-area-inset-left, 0px)); padding-right: max(16px, env(safe-area-inset-right, 0px)); padding-block: 28px 60px; }
.wrap { max-width: 1240px; margin: 0 auto; display: flex; flex-direction: column; gap: 34px; }
h1, h2, h3 { font-family: var(--f-display); margin: 0; text-wrap: balance; }
h1 { font-size: clamp(1.8rem, 3.6vw, 2.4rem); line-height: 1.1; }
h2 { font-size: 1.35rem; } h3 { font-size: 1.05rem; }
p { margin: 0; max-width: 72ch; }
code { font-family: var(--f-mono); font-size: .85em; background: var(--grid); padding: 1px 5px; border-radius: 4px; }
.eyebrow { font: 500 .74rem/1 var(--f-mono); letter-spacing: .08em; text-transform: uppercase; color: var(--muted); }
section, header { display: flex; flex-direction: column; gap: 14px; }
.legend { display: flex; flex-wrap: wrap; gap: 8px 18px; font-size: .85rem; color: var(--muted); }
.sw { display: inline-block; width: 14px; height: 14px; border-radius: 4px; vertical-align: -2px; margin-right: 6px; border: 2px solid; }
.sw.v { border-color: var(--done); background: var(--done-soft); } .sw.o { border-color: var(--open); background: var(--open-soft); }
.sw.l { border-color: var(--wait); background: var(--wait-soft); border-style: dashed; } .sw.b { border-color: var(--block); background: var(--block-soft); }
.sw.n { border-color: var(--node-line); background: var(--node); }
.caso { background: var(--surface); border: 1px solid var(--line); border-radius: 12px; padding: 18px; display: flex; flex-direction: column; gap: 16px; }
.caso-top { display: flex; flex-wrap: wrap; gap: 6px 18px; align-items: baseline; }
.dx { display: flex; flex-direction: column; gap: 10px; border-top: 1px solid var(--line); padding-top: 14px; }
.dx-top { display: flex; flex-wrap: wrap; gap: 8px 14px; align-items: center; justify-content: space-between; }
.tools { display: flex; flex-wrap: wrap; gap: 8px; align-items: center; font-size: .85rem; color: var(--muted); }
.tools input[type=range] { width: 140px; }
button { font: 500 .82rem/1 var(--f-body); color: var(--accent); background: var(--surface); border: 1px solid var(--line); border-radius: 8px; padding: 7px 11px; cursor: pointer; }
button:focus-visible, input:focus-visible { outline: 2px solid var(--accent); outline-offset: 2px; }
.lienzo { overflow: auto; max-height: 72vh; border: 1px solid var(--line); border-radius: 10px; background: var(--grid); }
svg.bpmn { display: block; height: auto; }
.hito { fill: var(--surface); stroke: var(--line); stroke-width: 2; }
.hito-t { fill: var(--muted); font: 600 15px var(--f-display); }
.f { fill: none; stroke: var(--node-line); stroke-width: 1.4; opacity: .7; }
.f.v { stroke: var(--done); stroke-width: 3; opacity: 1; }
.fa { fill: var(--node-line); } .fv { fill: var(--done); }
.n rect, .n polygon, .n > circle { fill: var(--node); stroke: var(--node-line); stroke-width: 1.5; }
.n.v rect, .n.v polygon, .n.v > circle { fill: var(--done-soft); stroke: var(--done); stroke-width: 2.5; }
.n.o rect, .n.o polygon, .n.o > circle { fill: var(--open-soft); stroke: var(--open); stroke-width: 3.5; }
.n.l rect, .n.l polygon, .n.l > circle { fill: var(--wait-soft); stroke: var(--wait); stroke-width: 2; stroke-dasharray: 5 3; }
.n.b rect, .n.b polygon, .n.b > circle { fill: var(--block-soft); stroke: var(--block); stroke-width: 5; }
.n.b { animation: pulso 1.6s ease-in-out infinite; }
@keyframes pulso { 50% { opacity: .55; } }
@media (prefers-reduced-motion: reduce) { .n.b { animation: none; } }
.mk, .mkc { fill: none; stroke: var(--node-line); stroke-width: 1.3; } .mkl { stroke: var(--ink); stroke-width: 2; fill: none; }
.mkf { fill: var(--node-line); }
.lbl { fill: var(--ink); font: 500 11px var(--f-body); }
.elbl { fill: var(--muted); font: 10.5px var(--f-body); }
.flbl { fill: var(--accent); font: italic 10px var(--f-body); }
.tabla { overflow-x: auto; }
table { border-collapse: collapse; width: 100%; font-size: .86rem; font-variant-numeric: tabular-nums; }
th, td { text-align: left; padding: 7px 10px; border-bottom: 1px solid var(--line); white-space: nowrap; }
th { font: 500 .7rem/1.2 var(--f-mono); text-transform: uppercase; letter-spacing: .06em; color: var(--muted); }
.pill { display: inline-block; font: 500 .7rem/1 var(--f-mono); padding: 4px 8px; border-radius: 999px; text-transform: uppercase; letter-spacing: .04em; }
.pill.v { color: var(--done); background: var(--done-soft); } .pill.o { color: var(--open); background: var(--open-soft); }
.pill.l { color: var(--wait); background: var(--wait-soft); } .pill.b { color: var(--block); background: var(--block-soft); }
details > summary { cursor: pointer; color: var(--accent); font-size: .9rem; }
.nota { background: var(--surface); border: 1px solid var(--line); border-left: 5px solid var(--block); border-radius: 10px; padding: 14px 18px; display: flex; flex-direction: column; gap: 6px; }
footer { color: var(--muted); font-size: .84rem; }
"""

JS = """
document.querySelectorAll('.dx').forEach(function (dx) {
  var svg = dx.querySelector('svg.bpmn'), lz = dx.querySelector('.lienzo'), r = dx.querySelector('input[type=range]');
  var base = +svg.getAttribute('data-w');
  function escala(v) { svg.style.width = Math.round(base * v / 100) + 'px'; }
  var tocado = false;
  function ajustar() {
    var ancho = lz.clientWidth || dx.clientWidth; if (!ancho) return;
    var v = Math.max(5, Math.min(100, Math.floor((ancho - 4) / base * 100))); r.value = v; escala(v);
  }
  r.addEventListener('input', function () { tocado = true; escala(+r.value); });
  if (window.ResizeObserver) new ResizeObserver(function () { if (!tocado) ajustar(); }).observe(lz);
  window.addEventListener('load', function () { if (!tocado) ajustar(); });
  dx.querySelector('.ajustar').addEventListener('click', function () { tocado = false; ajustar(); });
  var ir = dx.querySelector('.ir');
  if (ir) ir.addEventListener('click', function () {
    tocado = true; r.value = 100; escala(100);
    var g = svg.querySelector('.n.b') || svg.querySelector('.n.o'); if (!g) return;
    var bb = g.getBBox(), k = svg.getBoundingClientRect().width / base;
    lz.scrollTo({ left: bb.x * k - lz.clientWidth / 2 + bb.width * k / 2, top: bb.y * k - lz.clientHeight / 2, behavior: 'smooth' });
  });
  ajustar();
});
"""

ESTADO_TXT = {"v": "Recorrida", "o": "Abierta", "l": "En espera (oyente)", "b": "Bloqueo"}


def _estado(w, bloqueo):
    n = (w.get("nameTask") or "").strip()
    if w.get("wiClosed") == 1:
        return "v"
    return "b" if n in bloqueo else "l" if n in OYENTES else "o"


def _seguimiento_html(s):
    """Tablas de la pestana Seguimiento (bizagi_seguimiento.leer)."""
    if not s:
        return ""
    partes = ['<div class="dx"><h3>Pestaña Seguimiento</h3>']
    if s.get("encabezado"):
        partes.append('<p class="eyebrow">%s</p>' % _e(" · ".join(
            "%s: %s" % (k, v) for k, v in s["encabezado"].items())))
    for t in s.get("tablas") or []:
        cols = t["columnas"] or (list(t["filas"][0]) if t["filas"] else [])
        partes.append('<p><b>%s</b> (%d)</p>' % (_e(t["nombre"]), len(t["filas"])))
        if not t["filas"]:
            partes.append('<p class="eyebrow">No hay registros</p>')
            continue
        partes.append('<div class="tabla"><table><thead><tr>%s</tr></thead><tbody>%s</tbody></table></div>' % (
            "".join("<th>%s</th>" % _e(c) for c in cols),
            "".join("<tr>%s</tr>" % "".join("<td>%s</td>" % _e(f.get(c, "")) for c in cols)
                    for f in t["filas"])))
    partes.append("</div>")
    return "".join(partes)


def _procesos(nodo):
    yield nodo
    for h in nodo["hijos"]:
        yield from _procesos(h)


def pagina(casos, bloqueo, titulo, intro):
    partes = ['<title>%s</title>' % _e(titulo),
              '<meta name="claude:viewport-fit-sides" content="cover">',
              '<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=IBM+Plex+Mono:wght@400;500&family=IBM+Plex+Sans:ital,wght@0,400;0,500;0,600;1,400&family=Space+Grotesk:wght@500;600;700&display=swap">',
              '<style>%s</style>' % CSS, '<div class="wrap">',
              '<header><span class="eyebrow">Bizagi · test-procesosdigitales · consulta gráfica</span>'
              '<h1>%s</h1>%s<div class="legend"><span><i class="sw v"></i>Recorrida</span>'
              '<span><i class="sw o"></i>Abierta</span><span><i class="sw b"></i>Bloqueo</span>'
              '<span><i class="sw l"></i>En espera, escucha todo el caso</span><span><i class="sw n"></i>No pasó</span></div></header>'
              % (_e(titulo), intro)]
    for c in casos:
        raiz = c["arbol"]
        partes.append('<section class="caso"><div class="caso-top"><h2>Caso %s</h2><span class="eyebrow">%s</span></div>%s'
                      % (_e(str(raiz["idCase"])), _e(c.get("etiqueta", "")), c.get("resumen", "")))
        partes.append(_seguimiento_html(c.get("seguimiento")))
        for p in _procesos(raiz):
            estados = [_estado(w, bloqueo) for w in p["path"]]
            abiertas = [w["nameTask"].strip() for w, s in zip(p["path"], estados) if s in ("o", "b")]
            tabla = "".join('<tr><td>%s</td><td><span class="pill %s">%s</span></td><td>%s</td></tr>'
                            % (_e(w["nameTask"].strip()), s, ESTADO_TXT[s], _e(w.get("wiEntryDate") or ""))
                            for w, s in zip(p["path"], estados))
            cuerpo = ('<div class="dx"><div class="dx-top"><h3>%s%s</h3><div class="tools">'
                      '<label for="z%s">Zoom</label><input id="z%s" type="range" min="5" max="150" value="40">'
                      '<button type="button" class="ajustar">Ajustar al ancho</button>%s</div></div>'
                      '<p class="eyebrow">Subproceso nivel %d · caso interno %s · flujo %s%s</p>'
                      '<div class="lienzo">%s</div>'
                      '<details><summary>Actividades del caso en este proceso (%d)</summary><div class="tabla"><table>'
                      '<thead><tr><th>Actividad</th><th>Estado</th><th>Entrada</th></tr></thead><tbody>%s</tbody></table></div></details></div>'
                      % (_e(p["nombre"]), "" if p["nivel"] == 0 else "", p["idCase"], p["idCase"],
                         '<button type="button" class="ir">Ir a lo abierto</button>' if abiertas else "",
                         p["nivel"], p["idCase"], p["idWorkFlow"],
                         (" · abiertas: " + _e(", ".join(abiertas))) if abiertas else " · terminado",
                         svg_proceso(p, bloqueo), len(p["path"]), tabla))
            partes.append(cuerpo)
        partes.append('</section>')
    partes.append('<footer>Generado el %s con <code>python bizagi_diagrama.py</code> (solo lectura de la API de Bizagi: '
                  'WorkitemsGuid, ProcessDefinition, ProcessGraphicInfo). Las flechas verdes son aproximadas: '
                  'unen actividades recorridas.</footer></div><script>%s</script>'
                  % (datetime.now().strftime("%d/%m/%Y %H:%M"), JS))
    return "\n".join(partes)


def main(argv=None):
    try:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    except AttributeError:
        pass
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("casos", nargs="+", help="numeros de caso (el que se ve en el portal)")
    ap.add_argument("--bloqueo", action="append", default=[],
                    help="nombre de actividad a marcar en rojo; se puede repetir")
    ap.add_argument("--titulo", default="Recorrido en Bizagi")
    ap.add_argument("--salida", help="carpeta (default evidences/bizagi_diagrama_<fecha>)")
    ap.add_argument("--desde-json", metavar="ARCHIVO",
                    help="dibuja desde un diagrama_*.json guardado (p. ej. antes de cancelar "
                         "el caso: al cancelar, Bizagi cierra todo y ya no se ve el bloqueo)")
    a = ap.parse_args(argv)
    lector = Lector()
    guardados = {}
    if a.desde_json:
        with open(a.desde_json, encoding="utf-8") as f:
            guardados = {str(x["idCase"]): x for x in json.load(f)}
    casos = []
    for c in a.casos:
        if str(c) in guardados:
            arbol = guardados[str(c)]
        else:
            arbol = lector.recorrer(int(c), lector.workflow_principal(c))
        try:
            seg = bseg.leer(lector.bz, c)
        except Exception as e:  # el diagrama sale igual sin la pestana
            seg = None
            print("  (sin pestaña Seguimiento: %s)" % str(e).split("\n")[0])
        casos.append({"arbol": arbol, "seguimiento": seg})
        for p in _procesos(arbol):
            abiertas = [w["nameTask"].strip() for w in p["path"] if w.get("wiClosed") != 1
                        and w["nameTask"].strip() not in OYENTES]
            print("%s%s (caso %s, flujo %s): %d actividades, abiertas: %s" % (
                "  " * p["nivel"], p["nombre"], p["idCase"], p["idWorkFlow"], len(p["path"]),
                ", ".join(abiertas) or "-"))
    salida = a.salida or os.path.join(RAIZ, "evidences", "bizagi_diagrama_%s" % datetime.now().strftime("%Y-%m-%d_%H%M%S"))
    os.makedirs(salida, exist_ok=True)
    nombre = "diagrama_%s" % "_".join(a.casos)
    with open(os.path.join(salida, nombre + ".json"), "w", encoding="utf-8") as f:
        json.dump([{k: v for k, v in c["arbol"].items()} for c in casos], f, ensure_ascii=False, indent=1,
                  default=str)
    ruta = os.path.join(salida, nombre + ".html")
    with open(ruta, "w", encoding="utf-8") as f:
        f.write(pagina(casos, set(a.bloqueo), a.titulo, ""))
    print("Pagina: %s" % ruta)
    return casos, ruta


if __name__ == "__main__":
    main()
