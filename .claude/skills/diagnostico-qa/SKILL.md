---
name: diagnostico-qa
description: Diagnóstico rápido por API (sin navegador) de Consumo o Cupo de crédito Colsubsidio en QA con `python -m colsubsidio_flow diagnostico`. Úsala cuando pregunten si ya funciona Consumo o Cupo ("¿ya funciona consumo?", "prueba nuevamente", "verifica si ya pasa de políticas", "¿dónde se queda Bizagi?", "reintenta una vez"), si funciona request-data, quota-simulation o la retoma (/request/check), qué responde un servicio cuando falla, o cuando pasen una lista de cédulas/NIT para comprobar que la data sirve. No es para el E2E con navegador (eso es `python -m colsubsidio_flow e2e`) ni para buscar cédulas (skill usuarios).
allowed-tools: Bash(python -m colsubsidio_flow diagnostico:*)
---

# Diagnóstico de QA por API

Corre desde la raíz del repo, siempre con UTF-8 (si no, la consola de Windows
se cae con caracteres raros):

```bash
PYTHONIOENCODING=utf-8 PYTHONUTF8=1 python -m colsubsidio_flow diagnostico consumo --documento CC:79909545 --nit 8001162172
PYTHONIOENCODING=utf-8 PYTHONUTF8=1 python -m colsubsidio_flow diagnostico consumo --documento CC:52536887 --slug mujeres
PYTHONIOENCODING=utf-8 PYTHONUTF8=1 python -m colsubsidio_flow diagnostico cupo --documento CC:52705624
PYTHONIOENCODING=utf-8 PYTHONUTF8=1 python -m colsubsidio_flow diagnostico consumo --lote 79909545:8001162172 22737625:8001069629
PYTHONIOENCODING=utf-8 PYTHONUTF8=1 python -m colsubsidio_flow diagnostico consumo --archivo nits.csv
```

Por cédula hace: casos abiertos en Bizagi (si hay, no crea otro) → validate →
`/request/check` cada 20 s hasta REQUEST_DATA (5 min Consumo, 3 min Cupo) → si
no llega, en qué actividad de Bizagi se quedó → quota-simulation (Consumo) y
request-data con el body del front → **cancela el caso** (también con Ctrl+C).

Tarda 1-2 min si funciona y ~5 min si Bizagi está trabado: córrelo con
`timeout` de 600000 ms o en segundo plano. Un lote corre en paralelo.

## Veredictos

| Veredicto | Qué significa |
|---|---|
| OK | llegó a REQUEST_DATA y request-data respondió 200/202 |
| CERRADO EN BIZAGI | Bizagi cerró el caso solo (p. ej. "Solicitud rechazada" por las validaciones de SAP interna/Listas/Cartera); no hay nada que cancelar |
| TRABADO EN BIZAGI | el caso no llegó a REQUEST_DATA; el detalle trae la actividad en rojo |
| SIMULADOR FALLA | llegó, pero quota-simulation no da 200 |
| REQUEST-DATA FALLA | llegó, pero request-data no da 200/202 |
| VALIDATE FALLA | validate no dio 202 (409 = caso abierto, 500, 400...) |
| CASO ABIERTO | la cédula ya tiene un caso que no es nuestro; no se toca |

Con `--hasta oferta` sigue después de request-data: llama `decision-engine/start`, espera mientras el caso esté en `LOADING_OFFER` y pide la oferta. Veredictos: OK HASTA OFERTA, MOTOR NO ARRANCA (el back rechaza el arranque; el 24/11 Consumo da 400 "Producto no soportado" por `@Min(2)`), MOTOR SIN RESPUESTA (sigue en LOADING_OFFER: UFlow no devolvió la oferta) y SIN OFERTA. Úsalo cuando pregunten si se pasa del motor o si ya hay oferta.

## Ver en Bizagi dónde se queda un caso

Cuando pregunten "¿en qué se queda Bizagi?", por el diagrama del proceso o por la tabla de Seguimiento (los dos son solo lectura):

```bash
PYTHONIOENCODING=utf-8 PYTHONUTF8=1 python bizagi_seguimiento.py 332265 [--md DIR]
PYTHONIOENCODING=utf-8 PYTHONUTF8=1 python bizagi_diagrama.py 332265 --bloqueo "Recibir resultado de oferta desde UFlow"
```

- **`bizagi_seguimiento.py`** imprime la pestaña Seguimiento del caso:
  - encabezado y estado;
  - Trazabilidad (actividad, fechas);
  - Historial Observaciones;
  - Histórico Resultado Integraciones (SAP, SIIF, ASCARD, UFlow… con su HTTP).
- **`bizagi_diagrama.py`** dibuja el BPMN de cada proceso y subproceso con el recorrido marcado (verde recorrido, rojo `--bloqueo`) y agrega el Seguimiento. Deja un HTML en `evidences\`.
- **Antes de cancelar:** genera el diagrama mientras el caso está abierto. Al cancelar, Bizagi cierra todas las actividades y el bloqueo deja de verse. Si ya se canceló, redibuja con `--desde-json` a partir del `diagrama_*.json` guardado antes.
- **Para dejar un caso abierto a propósito:** `diagnostico ... --dejar-caso`. Cancélalo al terminar.

## Reglas

- **Ambiente:** "QA" es el front dev.colsubsidio.com con el back `platform-test-external`, que es lo que usa el comando.
- **Casos:** se cancelan solo los que crea el comando. Un caso abierto ajeno se reporta y no se cancela sin el OK explícito del usuario. Usa `--dejar-caso` solo si lo piden.
- **Respuesta al usuario:** veredicto por cédula, la actividad de Bizagi donde se quedó y la respuesta de request-data si la pidieron. Da siempre la **ruta absoluta completa** del `resumen.md` que imprime el comando, en `evidences\diagnostico_<producto>_<fecha>\`. En Consumo la carpeta es `diagnostico_consumo-<slug>_<fecha>\`; si dos corridas terminan en el mismo segundo, la segunda lleva `_2`.
- **Usuario de prueba:**
  - Para elegir la cédula, usa la skill `usuarios`. No inventes cédulas.
  - Si el usuario no da NIT para Consumo, corre sin `--nit`: el NIT sale del check cuando llega a REQUEST_DATA.
- **Antes de declarar un bug:**
  - Si el detalle dice 403/503 en validate, es el gateway de QA, que falla de forma intermitente. Reintenta una vez antes de reportar.
  - Al reportar, compara contra lo ya conocido: está en la memoria `project_diferencias_qa_cert` (por ejemplo "Consultar Tasas Empleador" trabado desde el 23/11 a las 14:12, o quota-simulation sin desplegar por el PR 25765).
