// Lee los textos de una pagina de Figma para data/contenido/<producto>.json.
//
// Se corre con la MCP de Figma (use_figma, solo lectura) sobre el archivo
// bq20S56P25lccKWwLBinTu. La respuesta de use_figma no puede pasar de 48 KB,
// asi que el resultado se parte: correr este mismo script 3 veces en paralelo
// con PART = 0, 1 y 2 (y otra si nParts dice mas). Cada parte trae registros:
//   ["X", id, tipo, nombre, ruta, x, y, ancho, alto]          seccion o grupo
//   ["F", id, tipo, nombre, ruta, x, y, ancho, alto, textos]  frame o instancia
//   ["L", id, ruta, x, y, i]                                   texto suelto
//   ["S", i, cadena]                                           tabla de textos
// En textos, un entero es un indice a la tabla y [i, j] es el texto i dentro
// de una instancia llamada como la cadena j.
//
// Para pasarlo al JSON del repo: los "F" cuyo nombre empieza por numero
// ("1.0 Onboarding · Bienvenida") van a "pantallas" y los demas a "notas"
// (Headings, Documentación, Notas, Titles, Menu or Dropdown); vista = desktop,
// mobile o doc segun la seccion de la ruta. Se dejan por fuera Bullets,
// Punto, Slider y las plantillas Title/Description. Ver
// colsubsidio_flow/contenido.py para el formato.
//
// Ultima lectura: 10/11/2026, pagina "flujo mujeres" (31:5631).
const PART = 0;
const PAGE_ID = '31:5631';

const page = await figma.getNodeByIdAsync(PAGE_ID);
await figma.setCurrentPageAsync(page);
const strings = []; const sidx = new Map();
const S = s => { if (s == null) return -1; if (!sidx.has(s)) { sidx.set(s, strings.length); strings.push(s); } return sidx.get(s); };
const pos = n => { const m = n.absoluteTransform; return [Math.round(m[0][2]), Math.round(m[1][2])]; };
function visibleWithin(n, root) { for (let p = n; p && p !== root; p = p.parent) { if (p.visible === false) return false; if ('opacity' in p && p.opacity === 0) return false; } return true; }
function instName(n, root) { for (let p = n.parent; p && p !== root; p = p.parent) if (p.type === 'INSTANCE') return p.name; return null; }
function textsOf(frame) {
  const ts = frame.findAllWithCriteria({ types: ['TEXT'] }).filter(t => visibleWithin(t, frame) && t.characters.trim());
  const rows = ts.map(t => { const [x, y] = pos(t); return { t, x, y }; });
  rows.sort((a, b) => (Math.abs(a.y - b.y) < 4 ? a.x - b.x : a.y - b.y));
  return rows.map(r => { const i = instName(r.t, frame); return i ? [S(r.t.characters), S(i)] : S(r.t.characters); });
}
function isContainer(c) {
  if (c.type !== 'FRAME' || c.width <= 1700) return false;
  const big = (c.children || []).filter(k => (k.type === 'FRAME' || k.type === 'INSTANCE' || k.type === 'SECTION' || k.type === 'GROUP') && k.width >= 280);
  return big.length >= 2;
}
const recs = [];
function walk(n, path) {
  for (const c of n.children || []) {
    if (c.visible === false) continue;
    const [x, y] = pos(c);
    if (c.type === 'SECTION' || c.type === 'GROUP' || isContainer(c)) {
      recs.push(['X', c.id, c.type, c.name, path.join(' / '), x, y, Math.round(c.width), Math.round(c.height)]);
      walk(c, path.concat(c.name));
    } else if (c.type === 'FRAME' || c.type === 'INSTANCE' || c.type === 'COMPONENT' || c.type === 'COMPONENT_SET') {
      recs.push(['F', c.id, c.type[0], c.name, path.join(' / '), x, y, Math.round(c.width), Math.round(c.height), textsOf(c)]);
    } else if (c.type === 'TEXT' && c.characters.trim()) {
      recs.push(['L', c.id, path.join(' / '), x, y, S(c.characters)]);
    }
  }
}
walk(page, []);
strings.forEach((s, i) => recs.push(['S', i, s]));
function bytes(s) { let b = 0; for (let i = 0; i < s.length; i++) { const c = s.charCodeAt(i); if (c < 0x80) b += 1; else if (c < 0x800) b += 2; else if (c >= 0xD800 && c <= 0xDBFF) { b += 4; i++; } else b += 3; } return b; }
const parts = [[]]; let size = 0; const BUDGET = 42000;
for (const r of recs) {
  const b = bytes(JSON.stringify(r)) + 1;
  if (size + b > BUDGET && parts[parts.length - 1].length) { parts.push([]); size = 0; }
  parts[parts.length - 1].push(r); size += b;
}
return { part: PART, nParts: parts.length, nRecs: recs.length, nStrings: strings.length, recs: parts[PART] };
