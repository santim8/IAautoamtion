# Eventos de analítica de Cupo en QA: lo que manda el front hoy

Bitácora de lo que el front de Cupo de crédito empuja al dataLayer en QA (dev.colsubsidio.com/creditos/solicitud), comparado con el Excel de analítica (5) del 26/11, con la captura de Cupo del 1-2/9 (`evidencias_analitica/login-credito_*`) y con los `modelo_de_datos[*].json` del repo.

**Cómo se captura:** el E2E graba todo el dataLayer desde el Onboarding y lo deja en `analitica.json` de la evidencia.

```
python -m colsubsidio_flow e2e --escenario <originacion|preaprobado|en-firme|aumento|reactivacion> --headless
python analitica/comparar_excel.py <evidencia>/analitica.json "<Excel (5).xlsx>" --md <evidencia>/analitica_vs_excel.md
```

**Sobre los números de evento:** el número `#n` es el orden en `analitica.json`. Cada push queda registrado varias veces (5 o 6 al final del flujo) porque el monitor se apila en cada navegación de la SPA. Es un artefacto de la captura: se cuentan como duplicados y no salen en las tablas.

**Lo que la captura no cubre:**
- Login 1A no sale: el E2E inicia sesión por token, sin pasar por Gigya.
- Los eventos de las pestañas que abren los PDF de Políticas no se leen.

---

## 27/11: corridas

| Escenario | Cédula | Caso | Hasta dónde llegó | Evidencia |
|---|---|---|---|---|
| Originación | 52705624 | 334889 (cancelado) | Biometría: la biometría por API dio **HTTP 500 en el paso 2** (documentos a firmar) | `evidences/e2e_cupo_52705624_2026-11-27_130640/` |
| Preaprobado | 52852731 (campaña 409, monto 2.200.000) | 334902 (cancelado) | Biometría: el mismo 500 en el paso 2 | `evidences/e2e_cupo_52852731_2026-11-27_133423/` |
| En firme | 79978859 (campaña 790) | 334896 (cancelado) | Contacto: el E2E no reconocía el botón nuevo del modal (ver cambio 1). No se pudo repetir: a las 13:40-13:47 SIIF de QA respondió `Endpoint request timed out` a las 8 cédulas candidatas | `evidences/e2e_cupo_79978859_2026-11-27_132243/` |
| Reactivación | 41336668 | 334899 (lo cerró Bizagi como "Solicitud rechazada") | Oferta: rechazo del motor (`OFFER_RESULT FAIL`) | `evidences/e2e_cupo_41336668_2026-11-27_132947/` |
| Aumento | - | - | **Sin data:** de las 8 cédulas autorizadas para novedades, 7 tienen cupo activo en ASCARD y la 41336668 es de reactivación | - |

Como la biometría falló, ninguna corrida llegó a fin: no hay 4A, 4B ni 5A.

## Eventos por pantalla

Fila del Excel (5) que corresponde a cada evento y lo que no cuadra:

| Pantalla | Evento (eventName / seccion) | Fila del Excel (5) | Contra el Excel |
|---|---|---|---|
| Onboarding | `virtual_page` / onboarding (pasos 1, 2 y 3) | Onboarding 1A | `url` llega completa con dominio (`https://dev.colsubsidio.com/.../onboarding/paso1`) y el Excel pide la ruta `/creditos/solicitud/cupo-de-credito/onboarding/{{paso#}}`. `page_referrer` llega `""` o `direct`, cuando el Excel pide la URL anterior |
| Onboarding | `onboarding` / onboarding, Siguiente | Onboarding 1B | OK |
| Validaciones | `validaciones_caja` / Sap-Afiliaciones, Ascard-Tms-Cupo, Siif-Obligaciones | Validación de derechos, Asgard y SIIF 1A | OK cuando la validación pasa: `label=exitoso`, errores en `NA`, timestamp `DD-MM-YYYY HH:MM:SS`, Base64. Trae `utm_*` que el Excel no lista. `celular=NA` (ver cambio 6) |
| Políticas (reactivación) | `virtual_page` / modal_reactivacion | Solicitud Cupo 1D | `url=/creditos/solicitud/cupo-de-credito/politicas/modal_reactivacion`. El Excel pide `.../informacion-personal/modal_{{[ofertaFirme\|preaprobado]}}`, que parece copiado de la 1B: el modal de novedad sale en Políticas |
| Políticas (reactivación) | `cupo_credito` / modal_reactivacion, "Continuar solicitud" | Solicitud Cupo 1C | Igual que el 1/9. El Excel pide `seccion=modal_{{[ofertaFirme\|preaprobado]}}` para un modal de novedad (otro copiado de la 1A) |
| Políticas | `cupo_credito` / Politicas, un evento por cada uno de los 6 documentos | Políticas 1A | OK. `link_url` trae el `?_gl=` de Google |
| Políticas | `cupo_credito` / Politicas, Continuar | Políticas 1B | OK, salvo `celular=NA` |
| Contacto (campaña) | `virtual_page` / modal_preaprobado o modal_ofertaFirme | Solicitud Cupo 1B | `tipo_campana` llega `preaprobado` u `ofertaFirme`. El Excel (5) pide `modal_{{[ofertaFirme\|preaprobado]}}`, y el JSON del repo acepta lo que llega |
| Contacto (preaprobado) | `cupo_credito` / modal_preaprobado, **"Iniciar solicitud"** | Solicitud Cupo 1A | Falta `tipo_novedad`, que el Excel pide. `celular` llega vacío (`""`), no `NA` ni Base64 |
| Información personal | `cupo_credito` / Informacion personal, paso 1 "¿Cómo podemos contactarte?" | Solicitud Cupo 2A | OK. `tipo_campana`: `normal`, `preaprobado` u `ofertaFirme` según el escenario |
| Información personal | `cupo_credito_activado` / **carga_gestion documental** | Gestión Documental 1A | Sale al pulsar Continuar en ingresos, sin cargar documentos (en originación y en preaprobado). Trae `tipo_trabajador=NA`, que no está en el Excel |
| Información personal | `cupo_credito` / Informacion personal, paso 2 "¿Cuáles son tus ingresos mensuales?" | Solicitud Cupo 2A | OK. En reactivación no sale, porque ese flujo no pide ingresos |
| Información personal | `cupo_credito_activado` / **resultado_gestion documental** | Gestión Documental 1B | Sale en los tres escenarios que pasaron de contacto, también en reactivación sin la 1A. Trae `label=exitoso`, que el Excel no pide |
| Oferta | `validaciones_caja` / **offerConfig** | **no está en el Excel** | Con oferta: `label=exitoso`, errores en `NA`. Con rechazo del motor: `label=fallido`, `cod_error=FAIL`, `error_message="Offer result error \"FAIL\"."` y `regla_error=NA` |
| Oferta | `cupo_credito` / **enlaces oferta**, "Aceptar el Cupo de Crédito" y Continuar del día de pago | Solicitud Cupo 2A, 2B, 2C o 4A (misma forma) | `numero_paso` y `nombre_paso` siguen en "2 / ¿Cuáles son tus ingresos mensuales?". `link_url` en Aceptar es `/cupo-de-credito/informacion-personal` |
| Oferta | `cupo_credito` / **offerConfig**, 2 veces (Aceptar y día de pago) | 2A, 2B, 2C o 4A | Campos nuevos que no están en el Excel: `modalidad_credito=NA` y `tipo_trabajador=NA` |
| Datos adicionales | `cupo_credito` / enlaces oferta, Continuar | 2A, 2B, 2C o 4A | `link_url` es la misma página (`/cupo-de-credito/datos-adicionales`) y el paso sigue en "2 / ingresos" |
| Biometría | `cupo_credito` / enlaces oferta, Continuar | 2A, 2B, 2C o 4A | `link_url=/cupo-de-credito/biometria` y el paso sigue en "2 / ingresos" |
| Todas | `click` con `nd1`–`nd4` (esquema viejo) | no está en el Excel | Ya salían el 1/9. En Políticas, los `click` que siguen a Declaración de asegurabilidad y a Derecho a la intimidad dicen `nd3="Aviso de privacidad"` |

## Lo que cambió

Comparado con el 1-2/9 y con lo que validan los JSON del repo:

1. **El botón del modal de campaña ahora dice "Iniciar solicitud".** El 23/11 decía "Continuar solicitud", y así lo trae el `link_text` del 1A. El de novedad (reactivación) sigue en "Continuar solicitud". El E2E ya acepta los dos.
2. **Eventos nuevos en la oferta (`offerConfig`).**
   - **`validaciones_caja` / `offerConfig`:** sale al cargar la oferta, con `exitoso` o `fallido`. Por forma y por momento parece la **3A** del Excel ("se deberá activar con respuesta de Bizagi"), pero el Excel pide `eventName=cupo_credito` y `seccion=validación_motor | validacion_biometria`. Con el rechazo `regla_error` queda en `NA`. Preguntar a analítica si es la 3A.
   - **`cupo_credito` / `offerConfig`:** trae dos campos nuevos, `modalidad_credito` y `tipo_trabajador`.
3. **Gestión Documental 1A y 1B salen sin carga de documentos**, al pulsar Continuar en ingresos. En reactivación sale la 1B sola. En el Excel son eventos de la carga documental. Confirmar si deben salir aquí.
4. **`seccion=enlaces oferta`** es el valor que usan los botones de oferta, datos adicionales y biometría.
   - `numero_paso` y `nombre_paso` quedan pegados en "2 / ¿Cuáles son tus ingresos mensuales?" desde Información personal hasta biometría.
   - `link_url` no apunta al destino del botón.
5. **Al 1A del modal preaprobado le falta `tipo_novedad`** y trae `celular=""`.
6. **`celular` llega `NA`** en todos los eventos con datos del afiliado. El 1/9 venía en Base64. Puede deberse al login por token, que no pasa por Gigya. Hay que confirmarlo con login por clave antes de reportarlo.
7. **Sin cambios:**
   - `producto=cupo_credito` y `eventName=cupo_credito`, como pide el Excel (5) para Cupo.
   - Los modales de reactivación (1C y 1D) tienen la misma forma que el 1/9.
   - `utm_*` en `NA`.
   - Lista Restrictivas (Blacklist) no se envía; esa validación ya no existe.
   - Los `click` con `nd1`–`nd4` siguen.

## Brechas del repo que muestran las corridas

- No hay spec para Onboarding, Gestión Documental ni `offerConfig`.
- El router de `validar_eventos.py` manda a Solicitud Cupo 2A todo `cupo_credito` que traiga `numero_paso`, incluidos `enlaces oferta` y `offerConfig`.
- Todos los JSON validan `celular` como Base64, así que los `NA` y el `""` dan error en el repo.

## Reporte de bugs con evidencia (27/11)

- Archivo: `evidences/reporte_bugs_cupo_2026-11-27/index.html`. Se genera desde los `analitica.json` de cada corrida.
- Página publicada: https://claude.ai/artifact/WufTiUnMt6gNW21fsk8yDy
- Bugs:
  - ~~**CUPO-01 (funcional, alta):** tras el rechazo del motor en reactivación, la pantalla queda en blanco con una imagen rota (23/11 y 27/11).~~ **Retirado el 30/11:** era el pantallazo tomado mientras cargaba (ver la sección del 30/11).
  - **CUPO-02 a CUPO-07:** los de analítica de arriba.

---

## 30/11: re-prueba

### Corridas

Todos los casos quedaron cancelados.

- **Originación (CE 360750, caso 336326):** pasó la oferta, la configuración de oferta y `BIOMETRY_START`, pero la pantalla de biometría mostró "¡Lo sentimos! Cód. error 500" sin ninguna petición con error en el navegador. Después mandó un `logout` y volvió al Onboarding.
- **Preaprobado (52852731, caso 336316):** la campaña se recargó con $1.875.000 y vence el 06/12. El motor mandó el caso a Zona Gris (`CASE_FOR_REVIEW`).
- **En firme (36496078, caso 336301):** tiene una campaña nueva, "Aprobado en firme cupo 2026 pruebas", con gestión 2. `request-data` dio 400 y la oferta se quedó en "Estamos revisando"; ya pasaba el 23/11.
- **Reactivación y aumento:** sin data.
- **Ambiente:**
  - Bizagi dio 503 entre las 11:34 y las 11:36.
  - La CC 39712148 se trabó dos veces en "Validación Listas, Cartera y ASCARD" (casos 336314 y 336324).
  - Hay campañas de Cupo recargadas en 52705624, 79978859 y 86041270, así que ya no sirven para originación.

### Estado de los bugs

Verificado con `evidences/reporte_bugs_cupo_2026-11-27/verificar_bugs.py <evidencia>`.

- **CUPO-01 (retirado):** no era un bug. El E2E tomaba el pantallazo apenas la oferta dejaba de decir "Estamos revisando", antes de que llegara el contenido de Drupal; el recuadro roto es la imagen del asesor cargando.
  - Santiago lo vio a mano: Zona Gris carga "Un asesor continuará atendiendo tu solicitud" (52852731, caso 336612).
  - Se corrigió el E2E con `esperar_contenido`, que espera hasta 60 s texto e imágenes, deja `resultado_motor.png` y da el veredicto ZONA GRIS. Con el arreglo, Zona Gris se retrata completa (52705624, caso 336618, cancelado).
  - Los pantallazos del rechazo del 23/11 y el 27/11 son idénticos al de Zona Gris cargando. Falta ver el rechazo ya cargado, porque no hay cédula de reactivación libre.
- **CUPO-02 (cambió):** ya no salen `cupo_credito_activado` / `*_gestion documental`. Pero el Continuar de ingresos sigue disparando 3 eventos `cupo_credito` / `informacion_personal`:
  - uno con `tipo_trabajador`;
  - uno normal;
  - uno con `link_text=NA` y `label=exitoso`.
  Hay que preguntar si son la 2B y la 2C del Excel.
- **CUPO-03 (parcial):** `numero_paso` y `nombre_paso` ya corresponden a la pantalla (oferta "1 / ¡Felicidades…", día de pago "2 / Elige cuándo quieres pagar tu cuota", datos adicionales "2 / Acepta y firma…"). `link_url` sigue mal: Aceptar apunta a `/informacion-personal` y datos adicionales a sí mismo.
- **CUPO-04 (corregido):** sale la 3A `cupo_credito` / `validacion_motor`, con `exitoso` o `fallido` y los campos de error (`cod_error=CASE_FOR_REVIEW` en Zona Gris). `offerConfig` ya no sale. Preguntas que quedan:
  - El Excel escribe `validación_motor` con tilde.
  - ¿Zona Gris cuenta como `fallido`?
  - En Zona Gris, `nombre_paso` dice "¡Felicidades…".
- **CUPO-05, CUPO-06, CUPO-07 y `celular=NA`:** siguen. CUPO-05 también en el modal `modal_ofertaFirme`.
- **CUPO-08 (nuevo):** en firme, los eventos de información personal no traen `tipo_novedad`.
- **CUPO-09 (nuevo, funcional, alta):** al entrar a `/biometria` después de `BIOMETRY_START OK`, el front manda `logout`, muestra "¡Lo sentimos! Cód. error 500" y vuelve al Onboarding. No hay ninguna petición con error en el navegador. Pasó en 2 de 2 corridas:
  - CE 360750, caso 336326, 11:58;
  - CC 52335676, caso 336344, 12:14.
  Evidencia: `evidences/e2e_cupo_52335676_2026-11-30_121102`. El 27/11 la pantalla cargaba.

### Cambio general

Los valores de `seccion` van ahora en snake_case y minúscula:
- `politicas`
- `informacion_personal`
- `personalizacion_oferta`
- `datos_adicionales`
- `validacion_motor`

`enlaces oferta` y `offerConfig` desaparecieron.

## Pendiente por cubrir

- **Aumento (1C y 1D con `modal_aumento`):** falta una cédula autorizada con aumento en ASCARD.
- **4A, 4B y 5A (fin):** hace falta que la biometría por API pase el paso 2.
- **Ajustar Cupo 7A:** el E2E nunca pulsa Ajustar.
- **Desbordes 1B y 1C y `validaciones_caja` fallido:** hace falta una cédula que falle SAP, ASCARD o SIIF. Es la fila que analítica marcó "Fallido" el 3/8.
- **Gestión Documental 2A y 3A.**

### CUPO-09: causa (30/11, 14:30–14:50)

E2E de originación con `--dejar-caso` (CC 52335676, caso 336630).

**Qué pasa al entrar a `/biometria`:**
1. El servidor del front consulta `/request/check`.
2. Con el caso en "Validación biométrica", la consulta responde **500 `LRM0002` "Error consumiendo recurso externo"**. Por API da lo mismo.
3. El front guarda la cookie `checkError=EXECUTION_ERROR`. El `AppProvider` del layout la lee y pinta el `ErrorMessage` de `RECOVER_REQUEST` ("¡Lo sentimos! Cód. error 500").
4. Después borra la sesión (`DELETE /api/auth/session`, evento `logout`).
5. La retoma choca con el mismo 500, ya en Validaciones.

**Qué no es:**
- El contenido de la página carga bien: el servidor la entrega con `hasError: false`.
- **El caso no se cancela**: el 336630 siguió activo en "Validación biométrica" en Bizagi, con todas las integraciones en OK. Antes parecía cancelado porque el E2E lo cancelaba al final.

**`/request/check` en otros estados:** con el caso en REQUEST_DATA responde bien; en Backoffice da 404.

**Evidencia:**
- `evidences/e2e_cupo_52335676_2026-11-30_143034/red_completa.jsonl`: red completa, consola y sesión.
- `evidences/e2e_cupo_52335676_2026-11-30_143729`: la retoma con 500.

### CUPO-09: ¿se llega al final? (30/11, 15:57–16:02)

Prueba con CC 79978859, caso 336962, retomado desde la oferta.

- **Por el front, no.** La retoma llega bien a la oferta y pasa datos adicionales; llega `BIOMETRY_START OK`, pero biometría da CUPO-09. Después del cierre de sesión, `/cupo-de-credito/fin` y la retoma muestran el mismo "¡Lo sentimos!" con `checkError=EXECUTION_ERROR`.
- **Por el back, sí.** La biometría por API pasa los tres pasos (`biometria_api.biometry_flow`): documentos para firmar 200, con 2 documentos. En Bizagi el caso queda en "Cupo aceptado digitalmente": resultado de biometría 14, pagaré firmado, estado definitivo en DECEVAL y consecutivo A02 51301.
- **`/request/check` sigue dando 500** también en "Cupo aceptado digitalmente".
