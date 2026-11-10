# Contenido de Figma: Compra de Cartera

Generado por `python -m colsubsidio_flow.contenido md` desde `compra-de-cartera.json`; no editar a mano.

- Figma: [flujo compra de cartera](https://www.figma.com/design/bq20S56P25lccKWwLBinTu/Colsubdio?node-id=31-42282) (archivo `bq20S56P25lccKWwLBinTu`, pagina `31:42282`)
- Feature 231485 - Compra de Cartera: Radicación I (Puntos de Entrada, Onboarding, Validaciones de Caja)
- Leido el 2026-11-10. MCP de Figma (use_figma) con leer_figma.js sobre la pagina 'flujo compra de cartera' (31:42282), subida el 10/11 (antes estaba vacia): flujo completo propio de Compra de Cartera, desktop y mobile. Los registros van tal como los devuelve el script (contenido.desde_registros los convierte). Reemplaza a la lectura de la pagina vieja 'compra cartera' (6:6951), que solo llegaba a politicas.
- 118 pantallas desktop, 118 mobile, 538 textos distintos.

El E2E compara contra esto al cerrar (seccion *contenido* del reporte). Los tipos entre comillas invertidas salen del componente de Figma que contiene el texto. *Dato de ejemplo* son valores que el front cambia (montos, correos, nombres): no se comparan.

## 0. Puntos de entrada

Fuera del alcance del POD.

Encabezados en Figma: Puntos de entrada · Fuera de alcance de este POD, este es un mapeo referencial.

### 0.0 Entrada · Micrositio de crédito (`54:57950`)

Sin textos (imagen o componente de otro equipo).

### 0.1 Entrada · Billetera (`54:57953`)

- Billetera
- Placeholder

### 0.2 Entrada · Portal Personas (`54:57963`)

Igual a 0.1:
- **+** Portal Personas
- **−** Billetera

## 1. Onboarding (HU 231505)

Rutas del front: `onboarding`.

Encabezados en Figma: Onboarding · 231505 - [HU] Onboarding - Producto Compra de Cartera Flujo Autogestionado.

### 1.0 Onboarding · Bienvenida (`54:57887`)

- `encabezado` Solicitud de crédito
- ¡Comienza tu solicitud digital!
- Un proceso simple, sin filas ni trámites extensos.
- Unifica tus deudas en una sola cuota mensual con tasas preferenciales para recuperar la tranquilidad de tu bolsillo.
- Seguros y asistencias a tu alcance mientras ahorras pagando menos intereses.
- `boton` Siguiente
- `pie` Todos los derechos reservados © Colsubsidio 2026

> **A11y - Accesibilidad:** Se espera que los elementos interactivos reciban foco y sean operables con el teclado a lo largo del flujo

### 1.1 Onboarding · Requisitos (`54:57910`)

- `encabezado` Solicitud de crédito
- Conoce los requisitos
- Afiliación vigente en Colsubsidio como tu caja de compensación.
- Edad entre 18 y 69 años.
- Ingresos superiores a un salario mínimo mensual.
- Empleados, antigüedad mínima de dos meses con contrato laboral vigente.
- Pensionados, seis meses de afiliación.
- Independientes, un año de afiliación.
- `boton` Siguiente
- `boton` Volver
- `pie` Todos los derechos reservados © Colsubsidio 2026

### 1.2 Onboarding · Ten en cuenta (`54:57852`)

- `encabezado` Solicitud de crédito
- Ten en cuenta lo siguiente
- No se permiten compras parciales ni la compra de obligaciones con personas naturales.
- Tu crédito puede ser descontado por nómina, si tu empresa tiene convenio de libranza con Colsubsidio.
- Ten a la mano tu documento de identidad, más adelante lo necesitarás. No aplica contraseñas.
- Conéctate a una red móvil o Wi-Fi con señal estable, para que avances con tu solicitud de manera segura y ágil.
- Al comenzar tu solicitud deberás iniciar sesión o registrarte en el portal transaccional de Colsubsidio.
- `boton` Comenzar solicitud
- `boton` Volver
- `pie` Todos los derechos reservados © Colsubsidio 2026

> **Comportamiento general:** A11y: Debe tener foco visible y ser operativo con teclado

## 2. Login CIAM

Rutas del front: `login`.

Componente transversal.

Encabezados en Figma: CIAM Login · Componente transversal en la caja, validaciones y experiencia definida en otra cédula.

### 2.0 Login · CIAM (`54:57944`)

Sin textos (imagen o componente de otro equipo).

## 3. Validaciones de caja (HU 231932)

Rutas del front: `validaciones`.

Encabezados en Figma: Validaciones de caja, Listas Restric., SIIF, ASCARD, Retanqueo y Libranza. · 231932 - [HU] Validaciones de Caja - Producto Compra de Cartera Flujo Autogestionado.

### 3.0 Validaciones · Cargando (`54:57982`)

- `encabezado` Solicitud de crédito
- `cargando` Cargando...

### 3.1 Validaciones · No cumple (`54:57957`)

- Ver mensajes de validaciones
- Validaciones de caja, Listas Restric., SIIF, ASCARD, Retanqueo y Libranza. (Mismas que el libre inversión)

## 4. Políticas, asegurabilidad y Validaciones Bizagi (HU 231933)

Rutas del front: `politicas`.

Encabezados en Figma: Aceptación de políticas + Declaración de asegurabilidad · 231933 - [HU] Aceptación de Políticas - Producto Compra de Cartera Flujo Autogestionado · Validaciones Bizagi.

### 4.0 Políticas · Inicial (`54:57988`)

- `encabezado` Solicitud de crédito
- Conoce y acepta las políticas de tu solicitud
- Aviso de privacidad
- Autorización para la utilización de datos personales
- Autorización para reporte y consulta en bases de datos internas y externas
- Política de tratamiento de datos
- Declaración de asegurabilidad
- Derecho a la intimidad
- Reglamento del producto
- ¿Presentas alguna condición médica relevante?
- `si/no` Sí
- `si/no` No
- `casilla` Declaro que mi estado de salud es normal, sin condiciones médicas que incidan en la verificación de mi asegurabilidad para el seguro asociado a esta solicitud de crédito.
- `casilla` He leído y acepto las Políticas de Solicitud de Crédito
- `boton` Continuar
- `pie` Todos los derechos reservados © Colsubsidio 2026

### 4.1 Políticas · Condición médica Sí (`54:58042`)

Igual a 4.0:
- **+** `casilla` Declaro que presento una condición médica o preexistencia, que debe ser considerada en la verificación de mi asegurabilidad para el seguro asociado a esta solicitud de crédito.
- **−** Declaro que mi estado de salud es normal, sin condiciones médicas que incidan en la verificación de mi asegurabilidad para el seguro asociado a esta solicitud de crédito.

> **Pregunta [¿Presentas alguna condición médica relevante?]:** Comportamiento por defecto: Siempre irá marcada el 'no' por defecto / Si el usuario cambia la elección, se debe actualizar la declaración debajo de las opciones 'Si/No' / El input del usuario en la respuesta y los dos checkboxes es obligatorio para habilitar el 'continuar' / A11y: Elementos interactivos deben tener foco visible y ser operativo con teclado

### 4.2 Políticas · Completo (`54:58096`)

Igual a 4.1.

### 4.3 Validaciones Bizagi · Cargando (`54:58815`)

- `encabezado` Solicitud de crédito
- `cargando` Cargando...

### 4.4 Validaciones · No cumple (`54:57960`)

- Ver mensajes de validaciones
- Validaciones de caja, Listas Restric., SIIF, ASCARD, Retanqueo y Libranza. (Mismas que el libre inversión)

## 5. Información personal: contacto (HU 231934)

Rutas del front: `informacion-personal`.

Encabezados en Figma: Formulario de Información Personal: Datos de contacto · 231934 - [HU] Formulario Información Personal Flujo Estandar - Producto Compra de Cartera Autogestionado.

### 5.0 Contacto · Inicial (`54:58254`)

- `encabezado` Solicitud de crédito
- `boton` Abandonar solicitud
- `paso` Paso 1 de 4:
- `paso` Información personal
- ¿Cómo podemos contactarte?
- `campo` Número de celular
- `campo` Ej.: 3152320336
- `campo` Confirma tu número de celular
- `campo` Confirma tu número
- `campo` Correo electrónico
- `campo` correo@ejemplo.com
- `campo` Confirma tu correo electrónico
- `campo` Confirma tu correo
- `campo` Canal preferido para notificaciones
- `campo` Selecciona una opción
- `ayuda` En este canal recibirás mensajes sobre el estado de tu solicitud
- `boton` Continuar
- `pie` Todos los derechos reservados © Colsubsidio 2026

### 5.1 Contacto · Completo (`54:58283`)

Igual a 5.0:
- **+** `campo` 3001234567 *(dato de ejemplo)*
- **+** `campo` laura.gomez@correo.com *(dato de ejemplo)*
- **−** Ej.: 3152320336
- **−** Confirma tu número
- **−** correo@ejemplo.com
- **−** Confirma tu correo
- **−** Selecciona una opción

## 6. Información personal: radicación y obligaciones (HU 231934)

Rutas del front: `informacion-personal`.

Encabezados en Figma: Formulario de Información Personal: Obligaciones · 231934 - [HU] Formulario Información Personal Flujo Estandar - Producto Compra de Cartera Autogestionado · Formulario de Información Personal: Dependiente, 1+ Empresa, Libranza · Formulario de Información Personal: Dependiente, 1 Empresa, Libranza · Formulario de Información Personal: Dependiente, 1+ Empresa, No Libranza · Formulario de Información Personal: Dependiente, 1 Empresa, No Libranza · Formulario de Información Personal: Independiente o pensionado, No Libranza.

### 6.1 Afiliación · Dependiente 1+ empresas · Libranza · Inicial (`54:58313`)

- `encabezado` Solicitud de crédito
- `boton` Abandonar solicitud
- `paso` Paso 1 de 4:
- `paso` Información personal
- ¿Cómo deseas radicar tu solicitud?
- `campo` Tipo de solicitud
- `campo` Compra de cartera
- `campo` Empresa para demostrar tus ingresos salariales
- `campo` Selecciona una opción
- `campo` Modalidad del crédito
- `campo` Libranza
- `alerta` Modalidad libranza
- `alerta` Tus cuotas se descontarán directamente de tu salario y podrás acceder a tasas preferenciales.
- `boton` Volver
- `boton` Continuar
- `pie` Todos los derechos reservados © Colsubsidio 2026

### 6.2 Afiliación · Dependiente 1+ empresas · Libranza · Empresa abierta (`54:58828`)

Igual a 6.1:
- **+** `opcion` Globant *(dato de ejemplo)*
- **+** `opcion` Grupo Nutresa *(dato de ejemplo)*
- **+** `opcion` Ecopetrol *(dato de ejemplo)*

### 6.3 Afiliación · Dependiente 1+ empresas · Libranza · Completo (`54:58711`)

Igual a 6.2:
- **−** Selecciona una opción
- **−** Grupo Nutresa
- **−** Ecopetrol

### 6.4 Afiliación · Dependiente 1 empresa · Libranza · Completo (`54:58410`)

Igual a 6.3.

### 6.5 Afiliación · Dependiente 1+ empresas · No libranza · Inicial (`54:58336`)

Igual a 6.4:
- **+** `campo` Selecciona una opción
- **+** `campo` No libranza
- **+** `alerta` Modalidad no libranza
- **+** `alerta` Realizarás el pago de tus cuotas a través de los canales habilitados por Colsubsidio.
- **−** Globant
- **−** Libranza
- **−** Modalidad libranza
- **−** Tus cuotas se descontarán directamente de tu salario y podrás acceder a tasas preferenciales.

### 6.6 Afiliación · Dependiente 1+ empresas · No libranza · Completo (`54:58384`)

Igual a 6.5:
- **+** `campo` Globant *(dato de ejemplo)*
- **−** Selecciona una opción

### 6.7 Afiliación · Dependiente 1 empresa · No libranza · Completo (`54:58359`)

Igual a 6.6.

### 6.8 Afiliación · Independiente o pensionado · No libranza · Completo (`54:58734`)

Igual a 6.7:
- **−** Empresa para demostrar tus ingresos salariales
- **−** Globant

### 6.9 Obligaciones · Inicial (`54:58157`)

- `encabezado` Solicitud de crédito
- `boton` Abandonar solicitud
- `paso` Paso 1 de 4:
- `paso` Información personal
- ¿Dónde tienes tus créditos?
- Agrega los datos de los créditos que quieres incluir en tu compra de cartera.
- `alerta` No se permiten compras parciales ni la compra de créditos con personas naturales.
- Crédito 1
- `campo` Entidad donde tienes tu crédito
- `campo` Selecciona una opción
- `ayuda` Solo encontrarás entidades autorizadas para compra de cartera con Colsubsidio.
- `campo` NIT
- `campo` Se muestra al elegir la entidad
- `campo` Saldo actual de tu crédito
- `campo` Ingresa el valor
- `ayuda` Es el valor total que te falta por pagar
- `campo` Últimos 4 dígitos del número de tu crédito
- `campo` Ej: 1234
- `ayuda` Los encuentras en tu extracto bancario. Confirma que estén bien escritos.
- ¿Pagas este crédito con descuento por nómina?
- `si/no` Sí
- `si/no` No
- `ayuda` Eligiendo Sí, confirmas que la cuota se descuenta directamente de tu salario.
- `campo` Motivo inicial del crédito
- `boton` Agregar crédito
- Total compra de cartera
- $0 *(dato de ejemplo)*
- `boton` Volver
- `boton` Continuar
- `pie` Todos los derechos reservados © Colsubsidio 2026

> **Límite de créditos permitidos por agregar:** Máximo 15 créditos. / Comportamiento: Cuando se llega al límite, el usuario debe ver el botón 'agregar crédito' deshabilitado

> **Botón Eliminar crédito:** No está presente cuando solo hay un crédito agregado / Cuando se suma el segundo crédito, éste botón se disponibiliza en todos los créditos

> **Nomenclatura del heading del colapsable:** Ejemplo: Si borro el crédito 1 y tengo dos, el crédito 2 pasaría a ser el crédito 1. (sin el botón de eliminar)

### 6.10 Obligaciones · Entidad abierta (`54:58852`)

Igual a 6.9:
- **+** `opcion` Bancolombia *(dato de ejemplo)*
- **+** `opcion` Davivienda *(dato de ejemplo)*
- **+** `opcion` Banco de Bogotá
- **+** `opcion` BBVA Colombia
- **+** `opcion` Banco de Occidente
- **+** `opcion` Banco Popular
- **+** `opcion` Banco AV Villas
- **+** `opcion` Scotiabank Colpatria

> **Accesibilidad en el paso: Formulario de información Personal:** Asegurarse de: / Todos los elementos interactivos son manejables con el teclado / Todos los elementos interactivos reciben foco de forma secuencial y es visible (heredado de componente, no esperamos crear algo nuevo acá) / Al abrir un modal el foco entra en él y no sale mientras está abierto. Al cerrarlo, vuelve al elemento que lo abrió. / Cada vez que hay un calculo nuevo, y el usuario usa lector de pantalla, éste puede escuchar cual es el valor de ese resultado. / Las pantallas de carga («Cargando…», «Calculando…») se anuncian al lector. / Cada campo tiene una etiqueta visible asociada. Las ayudas y los mensajes de error quedan ligados al campo y el lector los anuncia al aparecer.

### 6.11 Obligaciones · Completo (`54:58760`)

- `encabezado` Solicitud de crédito
- `boton` Abandonar solicitud
- `paso` Paso 1 de 4:
- `paso` Información personal
- ¿Dónde tienes tus créditos?
- Agrega los datos de los créditos que quieres incluir en tu compra de cartera.
- `alerta` No se permiten compras parciales ni la compra de créditos con personas naturales.
- Crédito 1
- Crédito 2
- Eliminar crédito
- `campo` Entidad donde tienes tu crédito
- `campo` Davivienda *(dato de ejemplo)*
- `ayuda` Solo encontrarás entidades autorizadas para compra de cartera con Colsubsidio.
- `campo` NIT
- `campo` 860.034.313-7 *(dato de ejemplo)*
- `campo` Saldo actual de tu crédito
- `campo` 4'000.000 *(dato de ejemplo)*
- `ayuda` Es el valor total que te falta por pagar
- `campo` Últimos 4 dígitos del número de tu crédito
- `campo` 3021 *(dato de ejemplo)*
- `ayuda` Los encuentras en tu extracto bancario. Confirma que estén bien escritos.
- ¿Pagas este crédito con descuento por nómina?
- `si/no` Sí
- `si/no` No
- `ayuda` Eligiendo Sí, confirmas que la cuota se descuenta directamente de tu salario.
- `campo` Motivo inicial del crédito
- `campo` Educación *(dato de ejemplo)*
- `boton` Agregar crédito
- Total compra de cartera
- $10'000.000 *(dato de ejemplo)*
- `boton` Volver
- `boton` Continuar
- `pie` Todos los derechos reservados © Colsubsidio 2026

### 6.12 Obligaciones · Supera el máximo (`54:58910`)

Igual a 6.11:
- **+** `campo` 264'000.000 *(dato de ejemplo)*
- **+** $270'000.000 *(dato de ejemplo)*
- **+** `alerta` El saldo total de tus créditos supera el monto permitido
- **+** `alerta` El monto máximo para compra de cartera es [150 SMMLV]. Ajusta tu solicitud para continuar.
- **−** 4'000.000
- **−** $10'000.000

> **Nota del UI:** Error con texto propuesto cuando el afiliado ingresa menos de 4 dígitos del crédito

> **Alerta de 'Saldo Total':** Se muestra siempre y cuando el valor sea mayor, cuando se corrige, debería desaparecer.

> **Campo 'Saldo actual de tu crédito':** Campo no tiene validaciones de mínimo y máximo - Si el valor ingresado supera el máximo, se muestra la alerta en la parte infeior.

### 6.13 Obligaciones · Últimos 4 dígitos incompletos (`54:60958`)

Igual a 6.12:
- **+** `campo` 4'000.000 *(dato de ejemplo)*
- **+** `campo` 302 *(dato de ejemplo)*
- **+** `ayuda` Ingresa los 4 dígitos del número de tu crédito.
- **+** $10'000.000 *(dato de ejemplo)*
- **−** 264'000.000
- **−** 3021
- **−** Los encuentras en tu extracto bancario. Confirma que estén bien escritos.
- **−** $270'000.000
- **−** El saldo total de tus créditos supera el monto permitido
- **−** El monto máximo para compra de cartera es [150 SMMLV]. Ajusta tu solicitud para continuar.

## 7. Información personal: valor a financiar (HU 231934)

Rutas del front: `informacion-personal`.

Encabezados en Figma: Formulario de Información Personal: Valor a financiar · 231934 - [HU] Formulario Información Personal Flujo Estandar - Producto Compra de Cartera Autogestionado.

### 7.0 Valor a financiar · Inicial (`54:58972`)

- `encabezado` Solicitud de crédito
- `boton` Abandonar solicitud
- `paso` Paso 1 de 4:
- `paso` Información personal
- ¿Cuánto necesitas y en cuántas cuotas?
- `campo` Valor solicitado
- `campo` 10'000.000 *(dato de ejemplo)*
- `ayuda` Corresponde al valor total de los créditos.
- `campo` Plazo para pagar (meses)
- `campo` Ej: 36
- `ayuda` Mínimo [6 meses] - Máximo [72 meses]
- `boton` Calcular crédito
- `boton` Volver
- `boton` Continuar
- `pie` Todos los derechos reservados © Colsubsidio 2026

> **Límites de valor y plazo:** Valor: es la suma de los saldos de las obligaciones registradas (no se edita). / Los límites se expresan en salarios mínimos (variables): mínimo [1 SMMLV] y máximo [15 SMMLV], y se validan en Obligaciones con alertas en línea. / Plazo: de [6] a [72] meses con libranza y de [6] a [60] meses sin libranza. / Todos los límites son parametrizables; los corchetes indican variable.

### 7.1 Valor a financiar · Listo para calcular (`54:58995`)

Igual a 7.0:
- **+** `campo` 36 *(dato de ejemplo)*
- **−** Ej: 36

### 7.2 Valor a financiar · Cargando (`54:59018`)

Igual a 7.1:
- **+** `boton` Calculando…
- **−** Calcular crédito

### 7.3 Valor a financiar · Completo (`54:59041`)

Igual a 7.2:
- **+** `boton` Calcular crédito
- **+** `fila` Valor solicitado + FGA:
- **+** `fila` $10'238.000 *(dato de ejemplo)*
- **+** `fila` Cuota mensual aproximada:
- **+** `fila` $395.893 *(dato de ejemplo)*
- **+** `fila` Tasa N.M.V. desde:
- **+** `fila` 1,62% *(dato de ejemplo)*
- **+** `alerta` El valor solicitado y el plazo para pagar, pueden cambiar en el proceso de aprobación.
- **+** `casilla` He leído y entiendo el cobro de FGA Fondo de Garantías y los seguros asociados al crédito.
- **−** Calculando…

> **Comportamiento del botón «Calcular crédito»:** Solo se habilita si se cambia el valor o el plazo. Si se tienen los mismos datos del último cálculo, permanece deshabilitado.

### 7.4 Valor a financiar · Error (`54:59068`)

- `encabezado` Solicitud de crédito
- `boton` Abandonar solicitud
- `paso` Paso 1 de 4:
- `paso` Información personal
- ¿Cuánto necesitas y en cuántas cuotas?
- `campo` Valor solicitado
- `campo` 10'000.000 *(dato de ejemplo)*
- `ayuda` Corresponde al valor total de los créditos.
- `campo` Plazo para pagar (meses)
- `campo` 80 *(dato de ejemplo)*
- `ayuda` Ingresa un valor dentro del rango establecido
- `boton` Calcular crédito
- `boton` Volver
- `boton` Continuar
- `pie` Todos los derechos reservados © Colsubsidio 2026

### 7.5 Valor a financiar · Modal FGA (`54:59091`)

- `encabezado` Solicitud de crédito
- `boton` Abandonar solicitud
- `paso` Paso 1 de 4:
- `paso` Información personal
- ¿Cuánto necesitas y en cuántas cuotas?
- `campo` Valor solicitado
- `campo` 10'000.000 *(dato de ejemplo)*
- `ayuda` Corresponde al valor total de los créditos.
- `campo` Plazo para pagar (meses)
- `campo` 36 *(dato de ejemplo)*
- `ayuda` Mínimo [6 meses] - Máximo [72 meses]
- `modal` ¿Qué es el FGA?
- `modal` El FGA Fondo de Garantías respalda tu crédito como fiador y facilita su aprobación. Su valor se suma al monto que solicitaste.
- `boton` Calcular crédito
- `fila` Valor solicitado + FGA:
- `fila` $10'238.000 *(dato de ejemplo)*
- `fila` Cuota mensual aproximada:
- `fila` $395.893 *(dato de ejemplo)*
- `boton` Entendido
- `fila` Tasa N.M.V. desde:
- `fila` 1,62% *(dato de ejemplo)*
- `alerta` El valor solicitado y el plazo para pagar, pueden cambiar en el proceso de aprobación.
- `casilla` He leído y entiendo el cobro de FGA Fondo de Garantías y los seguros asociados al crédito.
- `boton` Volver
- `boton` Continuar
- `pie` Todos los derechos reservados © Colsubsidio 2026

### 7.6 Valor a financiar · Modal Seguros de tu crédito (`54:59117`)

Igual a 7.5:
- **+** `modal` Seguros de tu crédito
- **+** `modal` Tu crédito incluye un seguro de vida que paga el saldo de tu deuda en caso de fallecimiento o incapacidad total y permanente. Si eres dependiente, también incluye un seguro de desempleo que cubre tus cuotas hasta por 9 meses. El valor de los seguros puede variar con el tiempo.
- **+** `modal` Conoce más sobre los seguros
- **−** ¿Qué es el FGA?
- **−** El FGA Fondo de Garantías respalda tu crédito como fiador y facilita su aprobación. Su valor se suma al monto que solicitaste.

### 7.7 Valor a financiar · Error al calcular (`54:59142`)

- `encabezado` Solicitud de crédito
- `boton` Abandonar solicitud
- `paso` Paso 1 de 4:
- `paso` Información personal
- ¿Cuánto necesitas y en cuántas cuotas?
- `campo` Valor solicitado
- `campo` 10'000.000 *(dato de ejemplo)*
- `ayuda` Corresponde al valor total de los créditos.
- `campo` Plazo para pagar (meses)
- `campo` 36 *(dato de ejemplo)*
- `ayuda` Mínimo [6 meses] - Máximo [72 meses]
- `boton` Calcular crédito
- `alerta` Volvamos a calcular tu crédito
- `alerta` Tardamos más de lo esperado en calcular las condiciones de tu crédito. Intenta de nuevo la consulta; si no funciona, te recomendamos regresar luego para continuar con tu solicitud.
- `boton` Volver
- `boton` Continuar
- `pie` Todos los derechos reservados © Colsubsidio 2026

> **Nuevo Calculo:** Siempre que se cambian lo valores y se hace un nuevo cálculo, se limpia el form - carga - y genera el nuevo resultado

### 7.8 Valor a financiar · Modal Valor solicitado con FGA (`54:59166`)

Igual a 7.7:
- **+** `modal` ¿Qué es el Valor solicitado con FGA?
- **+** `modal` Al valor solicitado se le suma el servicio de fianza para respaldar tu crédito.
- **+** `fila` Valor solicitado + FGA:
- **+** `fila` $10'238.000 *(dato de ejemplo)*
- **+** `fila` Cuota mensual aproximada:
- **+** `fila` $395.893 *(dato de ejemplo)*
- **+** `fila` Tasa N.M.V. desde:
- **+** `fila` 1,62% *(dato de ejemplo)*
- **+** `boton` Entendido
- **+** `alerta` El valor solicitado y el plazo para pagar, pueden cambiar en el proceso de aprobación.
- **+** `casilla` He leído y entiendo el cobro de FGA Fondo de Garantías y los seguros asociados al crédito.
- **−** Volvamos a calcular tu crédito
- **−** Tardamos más de lo esperado en calcular las condiciones de tu crédito. Intenta de nuevo la consulta; si no funciona, te recomendamos regresar luego para continuar con tu solicitud.

### 7.9 Valor a financiar · Modal Cuota mensual (`54:59191`)

Igual a 7.8:
- **+** `modal` ¿Qué incluye tu cuota?
- **+** `modal` El valor de la cuota mensual aproximada incluye los seguros asociados al crédito.
- **−** ¿Qué es el Valor solicitado con FGA?
- **−** Al valor solicitado se le suma el servicio de fianza para respaldar tu crédito.

### 7.10 Valor a financiar · Modal Tasa N.M.V. (`54:59217`)

Igual a 7.9:
- **+** `modal` ¿Qué es la tasa N.M.V.?
- **+** `modal` La tasa N.M.V. (nominal mes vencido) es el interés aplicado al saldo restante al final de cada mes.
- **−** ¿Qué incluye tu cuota?
- **−** El valor de la cuota mensual aproximada incluye los seguros asociados al crédito.

## 8. Información personal: ingresos (HU 231934)

Rutas del front: `informacion-personal`.

Encabezados en Figma: Datos Ingresos Dependientes · Importante: Esta bifurcación y ajustes a formulario aplican para todos los flujos de solicitud de crédito (cuando corresponda) · Datos Ingresos Independientes · Datos Ingresos Pensionados.

### 8.1 Ingresos · Dependiente · Inicial (`54:58610`)

- `encabezado` Solicitud de crédito
- `boton` Abandonar solicitud
- `paso` Paso 1 de 4:
- `paso` Información personal
- ¿Cuáles son tus ingresos mensuales?
- `campo` Salario básico mensual
- `campo` Ingresa un monto
- `campo` Ingresos adicionales en tu trabajo
- `campo` Ej.: Comisiones, bonos, etc.
- `ayuda` Opcional
- ¿Tienes ingresos adicionales por otras actividades?
- `si/no` Sí
- `si/no` No
- `boton` Volver
- `boton` Continuar
- `pie` Todos los derechos reservados © Colsubsidio 2026

> **Reglas de formulario:** Campos obligatorios para avanzar: / Salario / ¿Tienes ingresos adicionales por otras actividades? / Nota: '¿Tienes ingresos adicionales por otras actividades?' puede ser 'no' y el usuario aún así podría avanzar / Accesibilidad: / El formulario (y todos lo de la bifurcación) debe ser navegable usando teclado indicando al usuario donde está el foco de los elementos interactivos del mismo, de izquierda a derecha

### 8.2 Ingresos · Dependiente · Adicionales Sí (`54:58587`)

Igual a 8.1:
- **+** `campo` 12'000.000 *(dato de ejemplo)*
- **+** `alerta` Ten a la mano los documentos de soporte
- **+** `alerta` Durante esta solicitud, algunos documentos de soporte serían necesarios para demostrar tus ingresos adicionales.
- **+** `campo` Ingresos mensuales adicionales
- **+** `ayuda` Valor mensual promedio por otras actividades
- **+** `campo` Tipo de actividad
- **+** `campo` Selecciona una opción
- **+** `ayuda` Elige la actividad que te genera más ingresos adicionales
- **+** `campo` Origen específico del ingreso

> **Reglas de formulario:** Sección ¿tienes ingresos adicionales? Todos los campos son necesarios para avanzar excepto el declarado como 'opcional'

### 8.3 Ingresos · Dependiente · Adicionales No (`54:58630`)

- `encabezado` Solicitud de crédito
- `boton` Abandonar solicitud
- `paso` Paso 1 de 4:
- `paso` Información personal
- ¿Cuáles son tus ingresos mensuales?
- `campo` Salario básico mensual
- `campo` 12'000.000 *(dato de ejemplo)*
- `campo` Ingresos adicionales en tu trabajo
- `campo` Ej.: Comisiones, bonos, etc.
- `ayuda` Opcional
- ¿Tienes ingresos adicionales por otras actividades?
- `si/no` Sí
- `si/no` No
- `boton` Volver
- `boton` Continuar
- `pie` Todos los derechos reservados © Colsubsidio 2026

### 8.4 Ingresos · Dependiente · Adicionales Sí completo (`54:58650`)

Igual a 8.3:
- **+** `alerta` Ten a la mano los documentos de soporte
- **+** `alerta` Durante esta solicitud, algunos documentos de soporte serían necesarios para demostrar tus ingresos adicionales.
- **+** `campo` Ingresos mensuales adicionales
- **+** `campo` 4'000.000 *(dato de ejemplo)*
- **+** `ayuda` Valor mensual promedio por otras actividades
- **+** `campo` Tipo de actividad
- **+** `campo` Pagos adicionales
- **+** `ayuda` Elige la actividad que te genera más ingresos adicionales
- **+** `campo` Origen específico del ingreso
- **+** `campo` Horas extras

> **Opciones de dropdown 'Tipo de actividad':** Pagos adicionales / Opciones de dropdown 'Origen específico del ingreso' / Horas extras / Comisiones / Bonificaciones

### 8.5 Ingresos · Independiente · Inicial (`54:58539`)

- `encabezado` Solicitud de crédito
- `boton` Abandonar solicitud
- `paso` Paso 1 de 4:
- `paso` Información personal
- ¿Cuáles son tus ingresos mensuales?
- `campo` Ingreso mensual de tu actividad principal
- `campo` Ingresa un monto
- `ayuda` Valor promedio que recibes como independiente.
- `campo` Actividad principal
- `campo` Selecciona una opción
- `campo` Origen específico del ingreso
- ¿Tienes ingresos adicionales por otras actividades?
- `si/no` Sí
- `si/no` No
- `boton` Volver
- `boton` Continuar
- `pie` Todos los derechos reservados © Colsubsidio 2026

> **Reglas de formulario:** Campos obligatorios para avanzar: / Ingreso / Actividad principal / Origen específico del ingreso / Nota: '¿Tienes ingresos adicionales por otras actividades?' puede ser 'no' y el usuario aún así podría avanzar

> Regla de negocio para independientes: Se espera que el usuario no pueda ingresar como actividad adicional la misma actividad primaria ya que de estas actividades se derivan los documentos que se van a solicitar.

### 8.6 Ingresos · Independiente · Adicionales Sí (`54:58514`)

Igual a 8.5:
- **+** `campo` 3'000.000 *(dato de ejemplo)*
- **+** `campo` Servicios independientes
- **+** `campo` Prestación de servicios
- **+** `alerta` Ten a la mano los documentos de soporte
- **+** `alerta` Durante esta solicitud, algunos documentos de soporte serían necesarios para demostrar tus ingresos adicionales.
- **+** `campo` Ingresos mensuales adicionales
- **+** `ayuda` Valor mensual promedio por otras actividades
- **+** `campo` Tipo de actividad
- **+** `ayuda` Elige la actividad que te genera más ingresos adicionales

> **Pendiente:** Confirmar de donde se cada dato de pensionado / Alinearse con Gattaca respecto a la parametrización de actividades: si se hace por drupal vs bizzagi.

### 8.7 Ingresos · Independiente · Adicionales Sí completo (`54:58561`)

Igual a 8.6:
- **+** `campo` 2'000.000 *(dato de ejemplo)*
- **+** `campo` Rentas de capital
- **+** `campo` Arriendo de inmuebles
- **−** Ingresa un monto
- **−** Selecciona una opción

> **Opciones:** Arriendo de inmuebles / Dividendos / Rendimientos financieros

> **Opciones:** Rentas de capital / Servicios independientes

> **Opciones:** Prestación de servicios / Negocio con local comercial / Actividad sin local comercial / Ventas por internet / Transporte por plataformas

### 8.8 Ingresos · Pensionado · Inicial (`54:58472`)

- `encabezado` Solicitud de crédito
- `boton` Abandonar solicitud
- `paso` Paso 1 de 4:
- `paso` Información personal
- ¿Cuáles son tus ingresos mensuales?
- `campo` Ingreso mensual por pensión
- `campo` Ingresa un monto
- `ayuda` Valor de tu mesada pensional
- ¿Tienes ingresos adicionales por otras actividades?
- `si/no` Sí
- `si/no` No
- `boton` Volver
- `boton` Continuar
- `pie` Todos los derechos reservados © Colsubsidio 2026

> **Reglas de formulario:** Campos obligatorios para avanzar: / Ingreso mensual por pensión / Nota: '¿Tienes ingresos adicionales por otras actividades?' puede ser 'no' y el usuario aún así podría avanzar

### 8.9 Ingresos · Pensionado · Adicionales Sí (`54:58450`)

Igual a 8.8:
- **+** `campo` 3'800.000 *(dato de ejemplo)*
- **+** `alerta` Ten a la mano los documentos de soporte
- **+** `alerta` Durante esta solicitud, algunos documentos de soporte serían necesarios para demostrar tus ingresos adicionales.
- **+** `campo` Ingresos mensuales adicionales
- **+** `ayuda` Valor mensual promedio por otras actividades
- **+** `campo` Tipo de actividad
- **+** `campo` Selecciona una opción
- **+** `ayuda` Elige la actividad que te genera más ingresos adicionales
- **+** `campo` Origen específico del ingreso

> **Opciones de dropdown 'Tipo de actividad':** Pensión / Opciones de dropdown 'Origen específico del ingreso' / Mesada Pensional

### 8.10 Ingresos · Pensionado · Adicionales Sí completo (`54:58491`)

Igual a 8.9:
- **+** `campo` 2'500.000 *(dato de ejemplo)*
- **+** `campo` Rentas de capital
- **+** `campo` Arriendo de inmuebles
- **−** Ingresa un monto
- **−** Selecciona una opción

## 9. Validación del motor (HU 231935)

Rutas del front: `personalizacion-oferta`.

Encabezados en Figma: Validación del motor · 231935 - [HU] Personalización de la Oferta - Producto Compra de Cartera Flujo Autogestionado.

### 9.0 Validación del motor · Cargando (`54:59246`)

- `encabezado` Solicitud de crédito
- Estamos revisando tu solicitud. Solo tomará unos segundos

## 10. Respuesta del motor (HU 231935)

Rutas del front: `personalizacion-oferta`.

Encabezados en Figma: 1. Aprobado, sin extraprima · 231935 - [HU] Personalización de la Oferta - Producto Compra de Cartera Flujo Autogestionado · 2. Gestión documental · 3. Negado · Aprobado, con extraprima, sin ajustar plazo · Respuesta del motor.

### 10.0 Resultado del motor · Aprobada · Valor igual al solicitado (`54:59642`)

- `encabezado` Solicitud de crédito
- `boton` Abandonar solicitud
- `paso` Paso 2 de 4:
- `paso` Personalización de la solicitud
- `alerta` Tienes un valor aprobado.
- ¡Felicidades [User name], este es el valor aprobado para tu solicitud!
- Valor aprobado + FGA
- Plazo
- $10'238.000 *(dato de ejemplo)*
- 36 meses *(dato de ejemplo)*
- `boton` Ajustar plazo
- Crédito de Compra de Cartera
- Créditos incluidos en la solicitud
- Revisa tu último extracto bancario y confirma cuánto debes en cada crédito. Si el saldo actual es diferente, actualízalo según corresponda.
- Crédito con [Bancolombia]
- `campo` Saldo actual de tu crédito
- `campo` 6'000.000 *(dato de ejemplo)*
- `ayuda` Ingresa un valor entre $[5'400.000] y $[6'000.000].
- `campo` Últimos 4 dígitos del número de tu crédito
- `campo` 2465 *(dato de ejemplo)*
- `ayuda` Los encuentras en tu extracto bancario. Confirma que estén bien escritos.
- Crédito con [Davivienda]
- `campo` 4'000.000 *(dato de ejemplo)*
- `ayuda` Ingresa un valor entre $[3'600.000] y $[4'000.000].
- `campo` 3021 *(dato de ejemplo)*
- `boton` Actualizar saldo
- Total compra de cartera
- $10'000.000 *(dato de ejemplo)*
- `boton` Continuar
- `pie` Todos los derechos reservados © Colsubsidio 2026

> **Nota del UI:** Con extraprima no se muestra Ajustar plazo y el flujo se dibuja sin extraprima

### 10.1 Resultado del motor · Gestión documental (`54:59250`)

- `encabezado` Solicitud de crédito
- Un asesor continuará atendiendo tu solicitud
- Recibirás atención personalizada para indicarte los pasos a seguir. Si lo prefieres, puedes comunicarte al número celular 3134249704.
- `boton` Ir a Colsubsidio.com
- `pie` Todos los derechos reservados © Colsubsidio 2026

> **Link [Ir a Colsubsidio.com]:** URL de destino: https://www.colsubsidio.com/ / Comportamiento al abrir vínculo: [_blank] Se abre en una nueva pestaña / A11y: Debe tener foco visible y ser operativo con teclado

### 10.2 Resultado del motor · Negada (`54:59262`)

- `encabezado` Solicitud de crédito
- Lo sentimos, no fue posible aprobar tu solicitud
- Te invitamos a explorar otros productos y servicios que te ofrece Colsubsidio. Agradecemos tu interés y esperamos poder servirte en el futuro.
- `boton` Ir a otros servicios Colsubsidio
- `pie` Todos los derechos reservados © Colsubsidio 2026

> **Link [Ir a otros servicios Colsubsidio]:** URL de destino: https://www.colsubsidio.com/ / Comportamiento al abrir vínculo: [_blank] Se abre en una nueva pestaña / A11y: Debe tener foco visible y ser operativo con teclado

### 10.3 Oferta · Con extraprima · Sin ajustar plazo (`54:62262`)

- `encabezado` Solicitud de crédito
- `boton` Abandonar solicitud
- `paso` Paso 2 de 4:
- `paso` Personalización de la solicitud
- `alerta` Tienes un valor aprobado.
- ¡Felicidades [User name], este es el valor aprobado para tu solicitud!
- Valor aprobado + FGA
- Plazo
- $10'238.000 *(dato de ejemplo)*
- 36 meses *(dato de ejemplo)*
- Crédito de Compra de Cartera
- Créditos incluidos en la solicitud
- Revisa tu último extracto bancario y confirma cuánto debes en cada crédito. Si el saldo actual es diferente, actualízalo según corresponda.
- Crédito con [Bancolombia]
- `campo` Saldo actual de tu crédito
- `campo` 6'000.000 *(dato de ejemplo)*
- `ayuda` Ingresa un valor entre $[5'400.000] y $[6'000.000].
- `campo` Últimos 4 dígitos del número de tu crédito
- `campo` 2465 *(dato de ejemplo)*
- `ayuda` Los encuentras en tu extracto bancario. Confirma que estén bien escritos.
- Crédito con [Davivienda]
- `campo` 4'000.000 *(dato de ejemplo)*
- `ayuda` Ingresa un valor entre $[3'600.000] y $[4'000.000].
- `campo` 3021 *(dato de ejemplo)*
- `boton` Actualizar saldo
- Total compra de cartera
- $10'000.000 *(dato de ejemplo)*
- `boton` Continuar
- `pie` Todos los derechos reservados © Colsubsidio 2026

> **Extraprima:** Funciona igual que en Libre Inversión y Mujeres: si el afiliado respondió Sí a la condición médica en Políticas, los resúmenes y Acepta y firma muestran la fila Extraprima y su valor se suma a la cuota mensual. / Si respondió No, la fila no aparece. / Con extraprima no se muestra 'Ajustar plazo'

## 11. Oferta: actualizar saldo, resúmenes y ajustar plazo (HU 231935)

Rutas del front: `personalizacion-oferta`.

Encabezados en Figma: Escenario C: sin excedente y con libranza · 231935 - [HU] Personalización de la Oferta - Producto Compra de Cartera Flujo Autogestionado · Escenario B: con excedente y con libranza · Modales informativos · Ajustar plazo · Escenario B: con excedente y sin libranza · Escenario A: sin cambios y sin libranza · Escenario A: sin cambios y con libranza · Escenario C: sin excedente y sin libranza · Actualizar saldo · Respuesta del excedente · Resúmenes.

### 11.0 Oferta · Valor igual · Resumen (`54:59693`)

- `encabezado` Solicitud de crédito
- `boton` Abandonar solicitud
- `paso` Paso 2 de 4:
- `paso` Personalización de la solicitud
- ¡Felicidades [User name], este es el valor aprobado para tu solicitud!
- Valor aprobado + FGA
- Plazo
- $10'238.000 *(dato de ejemplo)*
- 36 meses *(dato de ejemplo)*
- Crédito de Compra de Cartera
- Créditos incluidos en la solicitud
- Cuota mensual
- $395.893 *(dato de ejemplo)*
- Seguros mensuales
- $18.347 *(dato de ejemplo)*
- Tasa N.M.V.
- 1,62% *(dato de ejemplo)*
- Tasa E.A.
- 21,27% *(dato de ejemplo)*
- Comisión FGA
- $238.000 *(dato de ejemplo)*
- Valor compra de cartera
- $10'000.000 *(dato de ejemplo)*
- Modalidad
- Libranza
- `alerta` Antes del desembolso, validaremos nuevamente tu solicitud
- `alerta` Aceptar tu crédito no implica un desembolso inmediato. Haremos unas validaciones adicionales; si hay ajustes en las condiciones, te informaremos a través de tu canal de notificaciones.
- `boton` Volver
- `boton` Aceptar crédito
- `pie` Todos los derechos reservados © Colsubsidio 2026

### 11.0.1 Oferta · Valor igual · Resumen · No libranza (`54:62528`)

Igual a 11.0:
- **+** No libranza
- **−** Libranza

### 11.1 Oferta · Valor igual · Resumen · Créditos abiertos (`54:59280`)

Igual a 11.0.1:
- **+** Crédito con [Bancolombia]
- **+** `campo` Saldo actual de tu crédito
- **+** `campo` 6'000.000 *(dato de ejemplo)*
- **+** `campo` Últimos 4 dígitos del número de tu crédito
- **+** `campo` 2465 *(dato de ejemplo)*
- **+** `ayuda` Los encuentras en tu extracto bancario. Confirma que estén bien escritos.
- **+** Crédito con [Davivienda]
- **+** `campo` 4'000.000 *(dato de ejemplo)*
- **+** `campo` 3021 *(dato de ejemplo)*
- **+** Total compra de cartera
- **+** Libranza
- **−** No libranza

### 11.2 Oferta · Actualizar saldo · Inicial (`54:59773`)

- `encabezado` Solicitud de crédito
- `boton` Abandonar solicitud
- `paso` Paso 2 de 4:
- `paso` Personalización de la solicitud
- ¡Felicidades [User name], este es el valor aprobado para tu solicitud!
- Valor aprobado + FGA
- Plazo
- $10'238.000 *(dato de ejemplo)*
- 36 meses *(dato de ejemplo)*
- `boton` Ajustar plazo
- Crédito de Compra de Cartera
- Créditos incluidos en la solicitud
- Revisa tu último extracto bancario y confirma cuánto debes en cada crédito. Si el saldo actual es diferente, actualízalo según corresponda.
- Crédito con [Bancolombia]
- `campo` Saldo actual de tu crédito
- `campo` 6'000.000 *(dato de ejemplo)*
- `ayuda` Ingresa un valor entre $[5'400.000] y $[6'000.000].
- `campo` Últimos 4 dígitos del número de tu crédito
- `campo` 2465 *(dato de ejemplo)*
- `ayuda` Los encuentras en tu extracto bancario. Confirma que estén bien escritos.
- Crédito con [Davivienda]
- `campo` 4'000.000 *(dato de ejemplo)*
- `ayuda` Ingresa un valor entre $[3'600.000] y $[4'000.000].
- `campo` 3021 *(dato de ejemplo)*
- `boton` Actualizar saldo
- Total compra de cartera
- $10'000.000 *(dato de ejemplo)*
- `boton` Continuar
- `pie` Todos los derechos reservados © Colsubsidio 2026

> **Saldo actual de tu crédito:** Mínimo paramétrico: un porcentaje del saldo registrado en Obligaciones (ejemplo [90] %). / Máximo: el saldo que el afiliado registró en Obligaciones; no se puede poner un valor mayor. / La ayuda muestra el rango en pesos y, fuera de él, el campo pasa a error (11.4).

### 11.3 Oferta · Actualizar saldo · Saldo editado (`54:60859`)

Igual a 11.2:
- **+** `campo` 3'600.000 *(dato de ejemplo)*
- **−** 4'000.000

> **Nota del UI:** El saldo va de un mínimo paramétrico al saldo registrado, con ayuda y error de texto propuesto

### 11.4 Oferta · Actualizar saldo · Saldo fuera de rango (`54:60909`)

Igual a 11.3:
- **+** `campo` 3'000.000 *(dato de ejemplo)*
- **+** `ayuda` El saldo debe estar entre $[3'600.000] y $[4'000.000].
- **−** 3'600.000
- **−** Ingresa un valor entre $[3'600.000] y $[4'000.000].

### 11.5 Oferta · Actualizar saldo · Saldo actualizado (`54:59822`)

Igual a 11.4:
- **+** `alerta` El saldo de tu compra de cartera fue actualizado.
- **+** `campo` 3'600.000 *(dato de ejemplo)*
- **+** `ayuda` Ingresa un valor entre $[3'600.000] y $[4'000.000].
- **+** $9'600.000 *(dato de ejemplo)*
- **+** ¿Quieres recibir en tu cuenta el excedente del valor aprobado?
- **+** `si/no` Sí
- **+** `si/no` No
- **−** 3'000.000
- **−** El saldo debe estar entre $[3'600.000] y $[4'000.000].
- **−** $10'000.000

> **Regla del 80 %:** El excedente solo se ofrece si al menos el 80 % del valor final del crédito va a compra de cartera (HU 231935). / El escenario se cubre con la validación de cada campo de saldo, con el valor paramétrico que defina negocio: la ayuda muestra el rango permitido y, si se ingresa un valor fuera de él, el campo pasa a error y no deja continuar (11.4). / Por eso no hay un caso en que se oculte la pregunta del excedente.

### 11.6 Oferta · Actualizar saldo · Excedente Sí (`54:60272`)

Igual a 11.5:
- **−** El saldo de tu compra de cartera fue actualizado.

### 11.7 Oferta · Actualizar saldo · Excedente No (`54:60326`)

Igual a 11.6.

### 11.8 Oferta · Actualizar saldo · Resumen con excedente · Libranza (`54:60380`)

- `encabezado` Solicitud de crédito
- `boton` Abandonar solicitud
- `paso` Paso 2 de 4:
- `paso` Personalización de la solicitud
- ¡Felicidades [User name], este es el valor aprobado para tu solicitud!
- Valor aprobado + FGA
- Plazo
- $10'238.000 *(dato de ejemplo)*
- 36 meses *(dato de ejemplo)*
- Crédito de Compra de Cartera
- Créditos incluidos en la solicitud
- Cuota mensual
- $395.893 *(dato de ejemplo)*
- Seguros mensuales
- $18.347 *(dato de ejemplo)*
- Tasa N.M.V.
- 1,62% *(dato de ejemplo)*
- Tasa E.A.
- 21,27% *(dato de ejemplo)*
- Comisión FGA
- $238.000 *(dato de ejemplo)*
- Valor compra de cartera
- $9'600.000 *(dato de ejemplo)*
- Valor del excedente
- $400.000 *(dato de ejemplo)*
- Modalidad
- Libranza
- `alerta` Antes del desembolso, validaremos nuevamente tu solicitud
- `alerta` Aceptar tu crédito no implica un desembolso inmediato. Haremos unas validaciones adicionales; si hay ajustes en las condiciones, te informaremos a través de tu canal de notificaciones.
- `boton` Volver
- `boton` Aceptar crédito
- `pie` Todos los derechos reservados © Colsubsidio 2026

> **Tasa con excedente:** La tasa es la misma de compra de cartera, aunque el afiliado elija recibir el excedente en su cuenta.

### 11.9 Oferta · Actualizar saldo · Resumen con excedente · No libranza (`54:60613`)

Igual a 11.8:
- **+** No libranza
- **−** Libranza

> **Nota del UI:** Propuesta para preguntar el débito automático sin libranza cuando no hay excedente

### 11.10 Oferta · Actualizar saldo · Resumen sin excedente (`54:60466`)

Igual a 11.9:
- **+** $9'828.000 *(dato de ejemplo)*
- **+** $380.040 *(dato de ejemplo)*
- **+** $17.613 *(dato de ejemplo)*
- **+** $228.000 *(dato de ejemplo)*
- **+** Libranza
- **−** $10'238.000
- **−** $395.893
- **−** $18.347
- **−** $238.000
- **−** Valor del excedente
- **−** $400.000
- **−** No libranza

> **Nota del UI:** Propuesta para preguntar el débito automático sin libranza cuando no hay excedente

### 11.10.1 Oferta · Actualizar saldo · Resumen sin excedente · No libranza (`54:62608`)

Igual a 11.10:
- **+** No libranza
- **−** Libranza

### 11.11 Oferta · Ajustar plazo · Inicial (`54:60700`)

- `encabezado` Solicitud de crédito
- `boton` Abandonar solicitud
- `paso` Paso 2 de 4:
- `paso` Personalización de la solicitud
- ¡Felicidades [User name], este es el valor aprobado para tu solicitud!
- Ajustar plazo
- Valor aprobado + FGA
- Plazo
- $10'238.000 *(dato de ejemplo)*
- 36 meses *(dato de ejemplo)*
- `campo` Plazo para pagar (meses)
- `boton` Ajustar plazo
- `campo` 36 *(dato de ejemplo)*
- `ayuda` Mínimo [36] meses - Máximo [72] meses
- Crédito de Compra de Cartera
- `alerta` Tienes [2] intentos para ajustar el plazo. Al modificarlo, los valores de tu crédito pueden cambiar.
- Créditos incluidos en la solicitud
- `boton` Salir sin ajustar
- `boton` Actualizar solicitud
- Revisa tu último extracto bancario y confirma cuánto debes en cada crédito. Si el saldo actual es diferente, actualízalo según corresponda.
- Crédito con [Bancolombia]
- `campo` Saldo actual de tu crédito
- `campo` 6'000.000 *(dato de ejemplo)*
- `ayuda` Ingresa un valor entre $[5'400.000] y $[6'000.000].
- `campo` Últimos 4 dígitos del número de tu crédito
- `campo` 2465 *(dato de ejemplo)*
- `ayuda` Los encuentras en tu extracto bancario. Confirma que estén bien escritos.
- Crédito con [Davivienda]
- `campo` 4'000.000 *(dato de ejemplo)*
- `ayuda` Ingresa un valor entre $[3'600.000] y $[4'000.000].
- `campo` 3021 *(dato de ejemplo)*
- `boton` Actualizar saldo
- Total compra de cartera
- $10'000.000 *(dato de ejemplo)*
- `boton` Continuar
- `pie` Todos los derechos reservados © Colsubsidio 2026

### 11.12 Oferta · Ajustar plazo · Plazo fuera de rango (`54:61022`)

Igual a 11.11:
- **+** `campo` 80 *(dato de ejemplo)*
- **+** `ayuda` Ingresa un valor dentro del rango establecido
- **−** 36
- **−** Mínimo [36] meses - Máximo [72] meses

### 11.13 Oferta · Ajustar plazo · Plazo modificado (`54:61087`)

Igual a 11.12:
- **+** `campo` 48 *(dato de ejemplo)*
- **+** `ayuda` Mínimo [36] meses - Máximo [72] meses
- **−** 80
- **−** Ingresa un valor dentro del rango establecido

> **Intentos de ajuste:** El número de intentos es paramétrico [n]. El ejemplo usa 2: el primer ajuste (48 meses) y el último intento (60 meses). / Azul, mientras queden intentos: Tienes [n] intentos…. Si [n] es 1, va en singular: Tienes 1 intento…. / Amarilla, cuando queda uno: Te queda un intento…. Roja, al agotarlos: Ya no tienes intentos…. / Cada Actualizar solicitud con un plazo nuevo gasta un intento. Repetir una opción ya calculada no gasta intento. / Al agotarlos solo puede elegir el plazo aprobado o los ya calculados (36, 48 y 60 meses). / En Compra de Cartera solo se ajusta el plazo, y solo puede subir dentro de los límites aprobados. / El modal se cierra con la X, con Salir sin ajustar o con clic afuera.

### 11.14 Oferta · Ajustar plazo · Cargando (`54:61152`)

Igual a 11.13:
- **+** `boton` Cargando...
- **−** Actualizar solicitud

### 11.15 Oferta · Ajustar plazo · Plazo actualizado (`54:61412`)

Igual a 11.14:
- **+** `alerta` Tienes un valor aprobado.
- **+** `alerta` Actualizaste el plazo exitosamente.
- **+** 48 meses *(dato de ejemplo)*
- **−** 36 meses
- **−** Plazo para pagar (meses)
- **−** 48
- **−** Mínimo [36] meses - Máximo [72] meses
- **−** Tienes [2] intentos para ajustar el plazo. Al modificarlo, los valores de tu crédito pueden cambiar.
- **−** Salir sin ajustar
- **−** Cargando...

### 11.16 Oferta · Ajustar plazo · Error al actualizar (`54:61463`)

Igual a 11.15:
- **+** `alerta` Hubo un inconveniente al actualizar tu crédito. Intenta nuevamente.
- **+** 36 meses *(dato de ejemplo)*
- **−** Actualizaste el plazo exitosamente.
- **−** 48 meses

### 11.17 Oferta · Ajustar plazo · Último intento (`54:61217`)

Igual a 11.16:
- **+** 48 meses *(dato de ejemplo)*
- **+** `campo` Plazo para pagar (meses)
- **+** `campo` 60 *(dato de ejemplo)*
- **+** `ayuda` Mínimo [36] meses - Máximo [72] meses
- **+** `alerta` Te queda un intento para ajustar el plazo. Al modificarlo, los valores de tu crédito pueden cambiar.
- **+** `boton` Salir sin ajustar
- **+** `boton` Actualizar solicitud
- **−** Hubo un inconveniente al actualizar tu crédito. Intenta nuevamente.
- **−** Tienes un valor aprobado.
- **−** 36 meses

### 11.18 Oferta · Ajustar plazo · Intentos agotados (`54:61282`)

Igual a 11.17:
- **+** 60 meses *(dato de ejemplo)*
- **+** `campo` ¿Qué plazo deseas usar?
- **+** `campo` 60 meses *(dato de ejemplo)*
- **+** `ayuda` Plazo aprobado: 36 meses
- **+** `alerta` Ya no tienes intentos para ajustar el plazo. Puedes seleccionar nuevamente el plazo aprobado o alguna de las opciones que has calculado.
- **−** 48 meses
- **−** Plazo para pagar (meses)
- **−** 60
- **−** Mínimo [36] meses - Máximo [72] meses
- **−** Te queda un intento para ajustar el plazo. Al modificarlo, los valores de tu crédito pueden cambiar.

### 11.19 Oferta · Ajustar plazo · Intentos agotados · Opciones (`54:61346`)

Igual a 11.18:
- **+** `opcion` 36 meses *(dato de ejemplo)*
- **+** `alerta` No es posible realizar más ajustes al plazo. Puedes seleccionar el plazo aprobado o alguna de las opciones que has calculado.
- **+** `opcion` 48 meses *(dato de ejemplo)*
- **−** Plazo aprobado: 36 meses
- **−** Ya no tienes intentos para ajustar el plazo. Puedes seleccionar nuevamente el plazo aprobado o alguna de las opciones que has calculado.

### 11.20 Oferta · Modal Cuota mensual (`54:59908`)

- `encabezado` Solicitud de crédito
- `boton` Abandonar solicitud
- `paso` Paso 2 de 4:
- `paso` Personalización de la solicitud
- ¡Felicidades [User name], este es el valor aprobado para tu solicitud!
- Valor aprobado + FGA
- Plazo
- `modal` ¿Qué es la cuota mensual?
- $10'238.000 *(dato de ejemplo)*
- 36 meses *(dato de ejemplo)*
- `modal` Es el valor que pagas cada mes e incluye el pago de tu crédito y los seguros asociados. Ten en cuenta que el valor de la cuota puede variar con el tiempo.
- `boton` Ajustar plazo
- Crédito de Compra de Cartera
- `boton` Entendido
- `fila` Cuota mensual
- `fila` $395.893 *(dato de ejemplo)*
- `fila` Seguros mensuales
- `fila` $18.347 *(dato de ejemplo)*
- `fila` Tasa N.M.V.
- `fila` 1,62% *(dato de ejemplo)*
- `fila` Tasa E.A.
- `fila` 21,27% *(dato de ejemplo)*
- `fila` Comisión FGA
- `fila` $238.000 *(dato de ejemplo)*
- `fila` Valor a desembolsar
- `fila` $10'000.000 *(dato de ejemplo)*
- `fila` Modalidad
- `fila` Libranza
- `alerta` Antes del desembolso, validaremos nuevamente tu solicitud
- `alerta` Aceptar tu crédito no implica un desembolso inmediato. Haremos unas validaciones adicionales; si hay ajustes en las condiciones, te informaremos a través de tu canal de notificaciones.
- `boton` Aceptar crédito
- `pie` Todos los derechos reservados © Colsubsidio 2026

### 11.21 Oferta · Modal Seguros de tu crédito (`54:59952`)

Igual a 11.20:
- **+** `modal` Seguros de tu crédito
- **+** `modal` Tu crédito incluye un seguro de vida que paga el saldo de tu deuda en caso de fallecimiento o incapacidad total y permanente. Si eres dependiente, también incluye un seguro de desempleo que cubre tus cuotas hasta por 9 meses. El valor de los seguros puede variar con el tiempo.
- **+** `modal` Conoce más sobre los seguros
- **−** ¿Qué es la cuota mensual?
- **−** Es el valor que pagas cada mes e incluye el pago de tu crédito y los seguros asociados. Ten en cuenta que el valor de la cuota puede variar con el tiempo.

### 11.22 Oferta · Modal Extraprima (`54:59996`)

Igual a 11.21:
- **+** `modal` ¿Qué es la extraprima?
- **+** `modal` Es un valor adicional al costo de tu seguro de vida. Aplica cuando la aseguradora valora de manera especial las condiciones de salud que declaraste. Este valor se incluye en tu cuota mensual.
- **+** `fila` $405.067 *(dato de ejemplo)*
- **+** `fila` Extraprima
- **+** `fila` $9.174 *(dato de ejemplo)*
- **−** Seguros de tu crédito
- **−** Tu crédito incluye un seguro de vida que paga el saldo de tu deuda en caso de fallecimiento o incapacidad total y permanente. Si eres dependiente, también incluye un seguro de desempleo que cubre tus cuotas hasta por 9 meses. El valor de los seguros puede variar con el tiempo.
- **−** Ajustar plazo
- **−** Conoce más sobre los seguros
- **−** $395.893

### 11.23 Oferta · Modal Tasa N.M.V. (`54:60040`)

Igual a 11.22:
- **+** `modal` Tasa nominal mes vencido
- **+** `modal` Es la tasa de interés que se aplica al saldo restante al final de cada mes. La tasa presentada es representativa y varia mes a mes.
- **+** `boton` Ajustar plazo
- **+** `modal` Consultar tasas actualizadas
- **+** `fila` $395.893 *(dato de ejemplo)*
- **−** ¿Qué es la extraprima?
- **−** Es un valor adicional al costo de tu seguro de vida. Aplica cuando la aseguradora valora de manera especial las condiciones de salud que declaraste. Este valor se incluye en tu cuota mensual.
- **−** $405.067
- **−** Extraprima
- **−** $9.174

> **Nota del UI:** El modal del valor del excedente reemplaza al del valor a desembolsar y su texto es propuesto

### 11.24 Oferta · Modal Tasa E.A. (`54:60084`)

Igual a 11.23:
- **+** `modal` Tasa efectiva anual
- **+** `modal` Es el costo total de un crédito expresado como porcentaje anual. La tasa presentada es representativa y varia mes a mes.
- **−** Tasa nominal mes vencido
- **−** Es la tasa de interés que se aplica al saldo restante al final de cada mes. La tasa presentada es representativa y varia mes a mes.

### 11.25 Oferta · Modal Comisión FGA (`54:60128`)

Igual a 11.24:
- **+** `modal` Comisión FGA Fondo de Garantías
- **+** `modal` Es el valor que se cobra por el respaldo del FGA (Fondo de Garantías), que actúa como fiador de tu crédito y facilita su aprobación. Su valor se suma al monto que solicitaste
- **−** Tasa efectiva anual
- **−** Es el costo total de un crédito expresado como porcentaje anual. La tasa presentada es representativa y varia mes a mes.
- **−** Consultar tasas actualizadas

### 11.26 Oferta · Modal Valor compra de cartera (`54:59361`)

Igual a 11.25:
- **+** `modal` ¿Qué es el valor de compra de cartera?
- **+** `modal` Es el valor que Colsubsidio pagará a las entidades donde tienes tus créditos, para cubrir el saldo de cada uno. Corresponde a la suma de los saldos que ingresaste.
- **+** Créditos incluidos en la solicitud
- **+** Valor compra de cartera
- **+** `boton` Volver
- **−** Comisión FGA Fondo de Garantías
- **−** Es el valor que se cobra por el respaldo del FGA (Fondo de Garantías), que actúa como fiador de tu crédito y facilita su aprobación. Su valor se suma al monto que solicitaste
- **−** Ajustar plazo
- **−** Valor a desembolsar

### 11.27 Oferta · Modal Modalidad libranza (`54:60172`)

Igual a 11.26:
- **+** `modal` Modalidad libranza
- **+** `modal` Es el pago de tus cuotas mediante descuento directo de tu salario. Por el convenio de tu empresa con Colsubsidio, tu crédito cuenta con una tasa preferencial.
- **+** `boton` Ajustar plazo
- **+** `fila` Valor a desembolsar
- **−** ¿Qué es el valor de compra de cartera?
- **−** Es el valor que Colsubsidio pagará a las entidades donde tienes tus créditos, para cubrir el saldo de cada uno. Corresponde a la suma de los saldos que ingresaste.
- **−** Créditos incluidos en la solicitud
- **−** Valor compra de cartera
- **−** Volver

### 11.28 Oferta · Modal Modalidad no libranza (`54:60216`)

Igual a 11.27:
- **+** `modal` Modalidad no libranza
- **+** `modal` Es el pago de tus cuotas directamente por tu cuenta, a través de los canales habilitados por Colsubsidio. Tú eliges el canal que más te convenga cada mes.
- **+** `fila` No libranza
- **−** Modalidad libranza
- **−** Es el pago de tus cuotas mediante descuento directo de tu salario. Por el convenio de tu empresa con Colsubsidio, tu crédito cuenta con una tasa preferencial.
- **−** Libranza

### 11.29 Oferta · Modal Valor del excedente (`54:60765`)

Igual a 11.28:
- **+** `modal` ¿Qué es el valor del excedente?
- **+** `modal` Es la diferencia entre el valor aprobado y el valor de compra de cartera. Lo consignaremos en la cuenta bancaria que registres, una vez se realice la compra de cartera.
- **+** Créditos incluidos en la solicitud
- **+** Valor compra de cartera
- **+** $9'600.000 *(dato de ejemplo)*
- **+** Valor del excedente
- **+** $400.000 *(dato de ejemplo)*
- **+** Libranza
- **+** `boton` Volver
- **−** Modalidad no libranza
- **−** Es el pago de tus cuotas directamente por tu cuenta, a través de los canales habilitados por Colsubsidio. Tú eliges el canal que más te convenga cada mes.
- **−** Ajustar plazo
- **−** Valor a desembolsar
- **−** $10'000.000
- **−** No libranza

## 12. Excedente y débito automático (HU 231935)

Rutas del front: `personalizacion-oferta`, `datos-adicionales`.

Encabezados en Figma: Escenario B: débito automático · 231935 - [HU] Personalización de la Oferta - Producto Compra de Cartera Flujo Autogestionado · Escenario B: débito automático en otra cuenta · Desembolso.

### 12.0 Excedente · Libranza · Inicial (`54:60547`)

- `encabezado` Solicitud de crédito
- `boton` Abandonar solicitud
- `paso` Paso 2 de 4:
- `paso` Personalización de la solicitud
- ¿Dónde recibirás el excedente del valor aprobado?
- Ingresa los datos de tu cuenta bancaria para recibir el desembolso del excedente, una vez sea realizada la compra de cartera.
- `campo` Entidad financiera
- `campo` Selecciona una opción
- `campo` Tipo de cuenta
- `campo` Número de cuenta
- `campo` Ingresa número de cuenta
- `campo` Valor del excedente
- `campo` $400.000 *(dato de ejemplo)*
- `casilla` Declaro que soy titular de la cuenta registrada y autorizo libre, expresa e irrevocablemente a Colsubsidio para consignar en ella, el valor del excedente del crédito en caso de ser aprobado.
- `boton` Volver
- `boton` Continuar
- `pie` Todos los derechos reservados © Colsubsidio 2026

> **Número de cuenta:** El campo solo acepta valores numéricos (no admite letras, espacios ni símbolos). / Aplica a la cuenta del excedente y a la cuenta para el débito automático.

### 12.1 Excedente · Libranza · Completo (`54:60580`)

Igual a 12.0:
- **+** `campo` Banco Av Villas *(dato de ejemplo)*
- **+** `campo` Ahorros
- **+** `campo` 1111111111 *(dato de ejemplo)*
- **−** Selecciona una opción
- **−** Ingresa número de cuenta

### 12.2 Excedente · No libranza · Inicial (`54:59439`)

Igual a 12.1:
- **+** `campo` Selecciona una opción
- **+** `campo` Ingresa número de cuenta
- **+** ¿Deseas débito automático para pagar tus cuotas mensuales?
- **+** `si/no` Sí
- **+** `si/no` No
- **−** Banco Av Villas
- **−** Ahorros
- **−** 1111111111

### 12.3 Excedente · No libranza · Sin débito automático · Completo (`54:59471`)

Igual a 12.2:
- **+** `campo` Banco Av Villas *(dato de ejemplo)*
- **+** `campo` Ahorros
- **+** `campo` 1111111111 *(dato de ejemplo)*
- **−** Selecciona una opción
- **−** Ingresa número de cuenta

### 12.4 Excedente · Débito automático · Cuenta sin elegir (`54:59503`)

Igual a 12.3:
- **+** `campo` Banco Av villas *(dato de ejemplo)*
- **+** `campo` Cuenta para generar débito automático
- **+** `campo` Selecciona una opción
- **−** Banco Av Villas

### 12.5 Excedente · Débito automático · Misma cuenta (`54:59536`)

Igual a 12.4:
- **+** `campo` Banco Av Villas *(dato de ejemplo)*
- **+** `campo` Misma cuenta del desembolso
- **+** `casilla` Declaro que soy titular de la cuenta registrada y autorizo libre, expresa e irrevocablemente a Colsubsidio para debitar automáticamente de ella, el valor de la cuota mensual del crédito en caso de ser aprobado.
- **+** `alerta` Esta autorización no libera al deudor para que en caso de no generarse el débito de la cuenta, cumpla con el pago de las cuotas en las fechas fijadas en el plan de pagos, haciendo uso de la red dispuesta por Colsubsidio para este fin.
- **−** Banco Av villas
- **−** Selecciona una opción

### 12.6 Excedente · Débito automático · Otra cuenta · Inicial (`54:59571`)

Igual a 12.5:
- **+** `campo` Banco Av villas *(dato de ejemplo)*
- **+** `campo` Otra cuenta bancaria
- **−** Banco Av Villas
- **−** Misma cuenta del desembolso
- **−** Declaro que soy titular de la cuenta registrada y autorizo libre, expresa e irrevocablemente a Colsubsidio para debitar automáticamente de ella, el valor de la cuota mensual del crédito en caso de ser aprobado.
- **−** Esta autorización no libera al deudor para que en caso de no generarse el débito de la cuenta, cumpla con el pago de las cuotas en las fechas fijadas en el plan de pagos, haciendo uso de la red dispuesta por Colsubsidio para este fin.

### 12.7 Excedente · Débito automático · Otra cuenta · Datos (`54:59603`)

Igual a 12.6:
- **+** `campo` Banco Av Villas *(dato de ejemplo)*
- **+** Ingresa los datos de tu cuenta bancaria, para el débito automático de tus cuotas mensuales:
- **+** `campo` Corriente
- **+** `campo` 2222222222 *(dato de ejemplo)*
- **+** `casilla` Declaro que soy titular de la cuenta registrada y autorizo libre, expresa e irrevocablemente a Colsubsidio para debitar automáticamente de ella, el valor de la cuota mensual del crédito en caso de ser aprobado.
- **+** `alerta` Esta autorización no libera al deudor para que en caso de no generarse el débito de la cuenta, cumpla con el pago de las cuotas en las fechas fijadas en el plan de pagos, haciendo uso de la red dispuesta por Colsubsidio para este fin.
- **−** Banco Av villas

### 12.8 Débito automático sin excedente · Inicial (`54:62425`)

- `encabezado` Solicitud de crédito
- `boton` Abandonar solicitud
- `paso` Paso 2 de 4:
- `paso` Personalización de la solicitud
- ¿Deseas débito automático para pagar tus cuotas mensuales?
- Con el débito automático, tus cuotas mensuales se descuentan de tu cuenta bancaria en cada fecha de pago.
- `si/no` Sí
- `si/no` No
- `boton` Volver
- `boton` Continuar
- `pie` Todos los derechos reservados © Colsubsidio 2026

### 12.9 Débito automático sin excedente · No (`54:62457`)

Igual a 12.8.

### 12.10 Débito automático sin excedente · Sí · Inicial (`54:62688`)

Igual a 12.9:
- **+** Ingresa los datos de tu cuenta bancaria, para el débito automático de tus cuotas mensuales:
- **+** `campo` Entidad financiera
- **+** `campo` Selecciona una opción
- **+** `campo` Tipo de cuenta
- **+** `campo` Número de cuenta
- **+** `campo` Ingresa número de cuenta
- **+** `casilla` Declaro que soy titular de la cuenta registrada y autorizo libre, expresa e irrevocablemente a Colsubsidio para debitar automáticamente de ella, el valor de la cuota mensual del crédito en caso de ser aprobado.
- **+** `alerta` Esta autorización no libera al deudor para que en caso de no generarse el débito de la cuenta, cumpla con el pago de las cuotas en las fechas fijadas en el plan de pagos, haciendo uso de la red dispuesta por Colsubsidio para este fin.

### 12.11 Débito automático sin excedente · Sí · Completo (`54:62489`)

Igual a 12.10:
- **+** `campo` Banco Av Villas *(dato de ejemplo)*
- **+** `campo` Ahorros
- **+** `campo` 1111111111 *(dato de ejemplo)*
- **−** Selecciona una opción
- **−** Ingresa número de cuenta

## 13. Formalización (HU 231936)

Rutas del front: `datos-adicionales`, `biometria`, `fin`.

Encabezados en Figma: Datos finales · 231936 - [HU] Formalización y Legalización - Producto Compra de cartera Flujo Autogestionado · Libranza · No libranza · Con extraprima (ejemplo) · Formalización y Legalización.

### 13.0 Formalización · Datos finales · PEP · Inicial · Libranza (`54:61535`)

- `encabezado` Solicitud de crédito
- `boton` Abandonar solicitud
- `paso` Paso 3 de 4:
- `paso` Datos finales
- Cuéntanos si aplicas para alguno de estos casos
- ¿Manejas recursos públicos?
- `si/no` Sí
- `si/no` No
- ¿Ejerces poder político?
- ¿Gozas de reconocimiento público?
- `boton` Continuar
- `pie` Todos los derechos reservados © Colsubsidio 2026

### 13.0.1 Formalización · Datos finales · PEP · Inicial · No libranza (`54:62795`)

Igual a 13.0.

### 13.1 Formalización · Datos finales · PEP · Completo · Libranza (`54:61565`)

Igual a 13.0.1.

### 13.1.1 Formalización · Datos finales · PEP · Completo · No libranza (`54:62830`)

Igual a 13.1.

### 13.2 Formalización · Acepta y firma · Libranza · Inicial (`54:61595`)

- `encabezado` Solicitud de crédito
- `boton` Abandonar solicitud
- `paso` Paso 3 de 4:
- `paso` Datos finales
- Acepta y firma las condiciones del crédito
- $10'238.000 *(dato de ejemplo)*
- Valor aprobado + FGA
- Plazo
- 36 meses *(dato de ejemplo)*
- Cuota mensual
- $395.893 *(dato de ejemplo)*
- Seguros mensuales
- $18.347 *(dato de ejemplo)*
- Tasa N.M.V.
- 1,62% *(dato de ejemplo)*
- Tasa E.A.
- 21,27% *(dato de ejemplo)*
- Comisión FGA
- $238.000 *(dato de ejemplo)*
- Valor compra de cartera
- $9'600.000 *(dato de ejemplo)*
- Valor del excedente
- $400.000 *(dato de ejemplo)*
- Modalidad
- Libranza
- Pagaré y carta de instrucciones
- Seguros y asistencias
- Reglamento del producto
- Documento de Fondo de Garantías (FGA)
- Autorización de pago de obligación con subsidio familiar
- Documento de libranza
- `alerta` La firma de documentos se realiza gracias a la validación de identidad que harás a continuación
- `casilla` Autorizo el uso de mi firma para aceptar las condiciones anteriores.
- `boton` Continuar
- `pie` Todos los derechos reservados © Colsubsidio 2026

### 13.3 Formalización · Acepta y firma · Libranza · Completo (`54:61688`)

Igual a 13.2.

> **Nota del UI:** Con extraprima no se muestra Ajustar plazo y el flujo se dibuja sin extraprima

### 13.4 Formalización · Verifica tu identidad · Libranza (`54:61781`)

- `encabezado` Solicitud de crédito
- `boton` Abandonar solicitud
- `paso` Paso 4 de 4:
- `paso` Validación de identidad
- Verifica tu identidad
- Para verificar tu identidad debes escanear un código QR con tu celular; conéctate a una red móvil o Wi-Fi con señal estable. Primero tomaremos una foto de tu rostro y luego de tu documento.
- Para las fotos ten en cuenta:
- ¡No cierres esta pestaña! Una vez terminado el proceso, podrás retomar tu solicitud aquí.
- Asegúrate de tener buena iluminación.
- Despeja tu cara y evita accesorios que la oculten.
- Ten a mano tu documento físico.
- Ubica tu documento sobre una superficie plana y clara.
- `alerta` La validación de identidad será usada para firmar los documentos legales sobre tu crédito vistos previamente.
- `boton` Continuar
- `pie` Todos los derechos reservados © Colsubsidio 2026

> **Ajuste transversal de texto:** El texto que empieza por «Para verificar tu identidad debes escanear…» se ajusta en todos los flujos, incluido Cupo, en Desktop y Mobile. / Texto no queda parametrizado en esta oportunidad para agilizar desarrollo

### 13.5 Formalización · Verifica tu identidad · Código QR · Libranza (`54:61821`)

- `encabezado` Solicitud de crédito
- `boton` Abandonar solicitud
- `paso` Paso 4 de 4:
- `paso` Validación de identidad
- `alerta` ¡Enlace copiado!
- Verifica tu identidad desde el celular
- Abre la cámara de tu celular.
- Escanea el código QR o copia el enlace para reenviarlo y luego abrirlo desde otro dispositivo.
- Sigue las instrucciones y completa el proceso de verificación.
- `boton` Copiar enlace
- `alerta` Mientras realices la verificación, no cierres esta pestaña. Una vez terminado el proceso, podrás retomar tu solicitud aquí.
- `pie` Todos los derechos reservados © Colsubsidio 2026

### 13.6 Formalización · Validación · Cargando · Libranza (`54:61849`)

- `encabezado` Solicitud de crédito
- `cargando` Cargando...

### 13.7 Formalización · Pantalla final · Toast message · Libranza (`54:61853`)

- `encabezado` Solicitud de crédito
- `alerta` Tu solicitud finalizó exitosamente.
- [UserName], pronto recibirás un correo con los pasos a seguir
- En él encontrarás los documentos legales para consultarlos. También haremos unas validaciones adicionales; si hay ajustes en las condiciones, te informaremos a través de tu canal de notificaciones.
- Ten en cuenta:
- Tu empresa debe autorizar la libranza para avanzar en la solicitud.
- Si tu afiliación a Colsubsidio no se encuentra activa en el momento del desembolso, este no se realizará.
- Desembolsaremos el dinero a la cuenta bancaria que indicaste.
- La cuota para el pago del crédito se descontará de tu nómina.
- Si tu empresa no descuenta la cuota, deberás pagarla en los canales habilitados por Colsubsidio.
- Los seguros de tu crédito están incluidos en la cuota.
- `boton` Carta de aprobación
- Conoce seguros Colsubsidio
- ¿Tienes más preguntas?
- `boton` Ir a centro de ayuda
- `pie` Todos los derechos reservados © Colsubsidio 2026

> **Nota del UI:** El texto de la pantalla final debe considerar si hay excedente y débito automático, no solo la modalidad

### 13.8 Formalización · Pantalla final · Libranza (`54:61882`)

Igual a 13.7:
- **−** Tu solicitud finalizó exitosamente.

### 13.9 Formalización · Acepta y firma · No libranza · Inicial (`54:61910`)

- `encabezado` Solicitud de crédito
- `boton` Abandonar solicitud
- `paso` Paso 3 de 4:
- `paso` Datos finales
- Acepta y firma las condiciones del crédito
- $10'238.000 *(dato de ejemplo)*
- Valor aprobado + FGA
- Plazo
- 36 meses *(dato de ejemplo)*
- Cuota mensual
- $395.893 *(dato de ejemplo)*
- Seguros mensuales
- $18.347 *(dato de ejemplo)*
- Tasa N.M.V.
- 1,62% *(dato de ejemplo)*
- Tasa E.A.
- 21,27% *(dato de ejemplo)*
- Comisión FGA
- $238.000 *(dato de ejemplo)*
- Valor compra de cartera
- $9'600.000 *(dato de ejemplo)*
- Valor del excedente
- $400.000 *(dato de ejemplo)*
- Modalidad
- No libranza
- Pagaré y carta de instrucciones
- Seguros y asistencias
- Reglamento del producto
- Documento de Fondo de Garantías (FGA)
- Autorización de pago de obligación con subsidio familiar
- `alerta` La firma de documentos se realiza gracias a la validación de identidad que harás a continuación
- `casilla` Autorizo el uso de mi firma para aceptar las condiciones anteriores.
- `boton` Continuar
- `pie` Todos los derechos reservados © Colsubsidio 2026

### 13.10 Formalización · Acepta y firma · No libranza · Completo (`54:62003`)

Igual a 13.9.

### 13.11 Formalización · Verifica tu identidad · No libranza (`54:62096`)

- `encabezado` Solicitud de crédito
- `boton` Abandonar solicitud
- `paso` Paso 4 de 4:
- `paso` Validación de identidad
- Verifica tu identidad
- Para verificar tu identidad debes escanear un código QR con tu celular; conéctate a una red móvil o Wi-Fi con señal estable. Primero tomaremos una foto de tu rostro y luego de tu documento.
- Para las fotos ten en cuenta:
- ¡No cierres esta pestaña! Una vez terminado el proceso, podrás retomar tu solicitud aquí.
- Asegúrate de tener buena iluminación.
- Despeja tu cara y evita accesorios que la oculten.
- Ten a mano tu documento físico.
- Ubica tu documento sobre una superficie plana y clara.
- `alerta` La validación de identidad será usada para firmar los documentos legales sobre tu crédito vistos previamente.
- `boton` Continuar
- `pie` Todos los derechos reservados © Colsubsidio 2026

### 13.12 Formalización · Verifica tu identidad · Código QR · No libranza (`54:62136`)

- `encabezado` Solicitud de crédito
- `boton` Abandonar solicitud
- `paso` Paso 4 de 4:
- `paso` Validación de identidad
- `alerta` ¡Enlace copiado!
- Verifica tu identidad desde el celular
- Abre la cámara de tu celular.
- Escanea el código QR o copia el enlace para reenviarlo y luego abrirlo desde otro dispositivo.
- Sigue las instrucciones y completa el proceso de verificación.
- `boton` Copiar enlace
- `alerta` Mientras realices la verificación, no cierres esta pestaña. Una vez terminado el proceso, podrás retomar tu solicitud aquí.
- `pie` Todos los derechos reservados © Colsubsidio 2026

### 13.13 Formalización · Validación · Cargando · No libranza (`54:62164`)

- `encabezado` Solicitud de crédito
- `cargando` Cargando...

### 13.14 Formalización · Pantalla final · Toast message · No libranza (`54:62168`)

- `encabezado` Solicitud de crédito
- `alerta` Tu solicitud finalizó exitosamente.
- [UserName], pronto recibirás un correo con los pasos a seguir
- En él encontrarás los documentos legales para consultarlos. También haremos unas validaciones adicionales; si hay ajustes en las condiciones, te informaremos a través de tu canal de notificaciones.
- Ten en cuenta
- Si tu afiliación a Colsubsidio no se encuentra activa en el momento del desembolso, este no se realizará.
- Desembolsaremos el dinero a la cuenta bancaria que indicaste.
- Pagarás tus cuotas en los canales habilitados por Colsubsidio.
- Los seguros de tu crédito están incluidos en la cuota.
- `boton` Carta de aprobación
- Conoce seguros Colsubsidio
- ¿Tienes más preguntas?
- `boton` Ir a centro de ayuda
- `pie` Todos los derechos reservados © Colsubsidio 2026

### 13.15 Formalización · Pantalla final · No libranza (`54:62197`)

Igual a 13.14:
- **−** Tu solicitud finalizó exitosamente.

> **Diferencias en el texto:** El texto cambia según la modalidad (libranza o no libranza).

### 13.16 Formalización · Acepta y firma · Con extraprima · Ejemplo (`54:62322`)

- `encabezado` Solicitud de crédito
- `boton` Abandonar solicitud
- `paso` Paso 3 de 4:
- `paso` Datos finales
- Acepta y firma las condiciones del crédito
- $10'238.000 *(dato de ejemplo)*
- Valor aprobado + FGA
- Plazo
- 36 meses *(dato de ejemplo)*
- Cuota mensual
- $405.067 *(dato de ejemplo)*
- Seguros mensuales
- $18.347 *(dato de ejemplo)*
- Extraprima
- $9.174 *(dato de ejemplo)*
- Tasa N.M.V.
- 1,62% *(dato de ejemplo)*
- Tasa E.A.
- 21,27% *(dato de ejemplo)*
- Comisión FGA
- $238.000 *(dato de ejemplo)*
- Valor compra de cartera
- $9'600.000 *(dato de ejemplo)*
- Valor del excedente
- $400.000 *(dato de ejemplo)*
- Modalidad
- Libranza
- Pagaré y carta de instrucciones
- Seguros y asistencias
- Reglamento del producto
- Documento de Fondo de Garantías (FGA)
- Autorización de pago de obligación con subsidio familiar
- Documento de libranza
- `alerta` La firma de documentos se realiza gracias a la validación de identidad que harás a continuación
- `casilla` Autorizo el uso de mi firma para aceptar las condiciones anteriores.
- `boton` Continuar
- `pie` Todos los derechos reservados © Colsubsidio 2026

> **Extraprima en Acepta y firma:** Si al afiliado se le cargó extraprima, la fila aparece con su valor y la cuota mensual la incluye, como en este ejemplo. / Igual que en Libre Inversión y Mujeres, con libranza y sin libranza.

## Desktop vs mobile

Lo que cambia entre las dos versiones de cada pantalla (sin contar encabezado y pie; espacios dobles o al final no cuentan).

### 0.2 Entrada · Portal Personas

- solo desktop: Portal Personas
- solo mobile: Portal
- solo mobile: Personas

### 3.0 Validaciones · Cargando

- solo mobile: Se desembolsa directamente a tu tarjeta de afiliado

### 4.3 Validaciones Bizagi · Cargando

- solo mobile: Se desembolsa directamente a tu tarjeta de afiliado

### 10.3 Oferta · Con extraprima · Sin ajustar plazo

- solo desktop: Tienes un valor aprobado.

### 11.0 Oferta · Valor igual · Resumen

- cambia: desktop «Tasa N.M.V.» → mobile «Tasa N.M.V»
- cambia: desktop «Tasa E.A.» → mobile «Tasa E.A»

### 11.0.1 Oferta · Valor igual · Resumen · No libranza

- cambia: desktop «Tasa N.M.V.» → mobile «Tasa N.M.V»
- cambia: desktop «Tasa E.A.» → mobile «Tasa E.A»

### 11.1 Oferta · Valor igual · Resumen · Créditos abiertos

- cambia: desktop «Tasa N.M.V.» → mobile «Tasa N.M.V»
- cambia: desktop «Tasa E.A.» → mobile «Tasa E.A»
- solo desktop: Crédito con [Bancolombia]
- solo desktop: Saldo actual de tu crédito
- solo desktop: Últimos 4 dígitos del número de tu crédito
- solo desktop: Los encuentras en tu extracto bancario. Confirma que estén bien escritos.
- solo desktop: Crédito con [Davivienda]
- solo desktop: Total compra de cartera

### 11.8 Oferta · Actualizar saldo · Resumen con excedente · Libranza

- cambia: desktop «Tasa N.M.V.» → mobile «Tasa N.M.V»
- cambia: desktop «Tasa E.A.» → mobile «Tasa E.A»

### 11.9 Oferta · Actualizar saldo · Resumen con excedente · No libranza

- cambia: desktop «Tasa N.M.V.» → mobile «Tasa N.M.V»
- cambia: desktop «Tasa E.A.» → mobile «Tasa E.A»

### 11.10 Oferta · Actualizar saldo · Resumen sin excedente

- cambia: desktop «Tasa N.M.V.» → mobile «Tasa N.M.V»
- cambia: desktop «Tasa E.A.» → mobile «Tasa E.A»

### 11.10.1 Oferta · Actualizar saldo · Resumen sin excedente · No libranza

- cambia: desktop «Tasa N.M.V.» → mobile «Tasa N.M.V»
- cambia: desktop «Tasa E.A.» → mobile «Tasa E.A»

### 11.11 Oferta · Ajustar plazo · Inicial

- solo desktop: Créditos incluidos en la solicitud
- solo desktop: Revisa tu último extracto bancario y confirma cuánto debes en cada crédito. Si el saldo actual es diferente, actualízalo según corresponda.
- solo desktop: Crédito con [Bancolombia]
- solo desktop: Saldo actual de tu crédito
- solo desktop: Ingresa un valor entre $[5'400.000] y $[6'000.000].
- solo desktop: Últimos 4 dígitos del número de tu crédito
- solo desktop: Los encuentras en tu extracto bancario. Confirma que estén bien escritos.
- solo desktop: Crédito con [Davivienda]
- solo desktop: Ingresa un valor entre $[3'600.000] y $[4'000.000].
- solo desktop: Actualizar saldo
- solo desktop: Total compra de cartera
- solo desktop: Continuar
- solo mobile: Cuota mensual
- solo mobile: Seguros mensuales
- solo mobile: Tasa N.M.V.
- solo mobile: Tasa E.A.
- solo mobile: Comisión FGA
- solo mobile: Valor a desembolsar
- solo mobile: Modalidad
- solo mobile: Libranza
- solo mobile: Antes del desembolso, validaremos nuevamente tu solicitud
- solo mobile: Aceptar tu crédito no implica un desembolso inmediato. Haremos unas validaciones adicionales; si hay ajustes en las condiciones, te informaremos a través de tu canal de notificaciones.
- solo mobile: Aceptar crédito

### 11.12 Oferta · Ajustar plazo · Plazo fuera de rango

- solo desktop: Créditos incluidos en la solicitud
- solo desktop: Revisa tu último extracto bancario y confirma cuánto debes en cada crédito. Si el saldo actual es diferente, actualízalo según corresponda.
- solo desktop: Crédito con [Bancolombia]
- solo desktop: Saldo actual de tu crédito
- solo desktop: Ingresa un valor entre $[5'400.000] y $[6'000.000].
- solo desktop: Últimos 4 dígitos del número de tu crédito
- solo desktop: Los encuentras en tu extracto bancario. Confirma que estén bien escritos.
- solo desktop: Crédito con [Davivienda]
- solo desktop: Ingresa un valor entre $[3'600.000] y $[4'000.000].
- solo desktop: Actualizar saldo
- solo desktop: Total compra de cartera
- solo desktop: Continuar
- solo mobile: Cuota mensual
- solo mobile: Seguros mensuales
- solo mobile: Tasa N.M.V.
- solo mobile: Tasa E.A.
- solo mobile: Comisión FGA
- solo mobile: Valor a desembolsar
- solo mobile: Modalidad
- solo mobile: Libranza
- solo mobile: Antes del desembolso, validaremos nuevamente tu solicitud
- solo mobile: Aceptar tu crédito no implica un desembolso inmediato. Haremos unas validaciones adicionales; si hay ajustes en las condiciones, te informaremos a través de tu canal de notificaciones.
- solo mobile: Aceptar crédito

### 11.13 Oferta · Ajustar plazo · Plazo modificado

- solo desktop: Créditos incluidos en la solicitud
- solo desktop: Revisa tu último extracto bancario y confirma cuánto debes en cada crédito. Si el saldo actual es diferente, actualízalo según corresponda.
- solo desktop: Crédito con [Bancolombia]
- solo desktop: Saldo actual de tu crédito
- solo desktop: Ingresa un valor entre $[5'400.000] y $[6'000.000].
- solo desktop: Últimos 4 dígitos del número de tu crédito
- solo desktop: Los encuentras en tu extracto bancario. Confirma que estén bien escritos.
- solo desktop: Crédito con [Davivienda]
- solo desktop: Ingresa un valor entre $[3'600.000] y $[4'000.000].
- solo desktop: Actualizar saldo
- solo desktop: Total compra de cartera
- solo desktop: Continuar
- solo mobile: Cuota mensual
- solo mobile: Seguros mensuales
- solo mobile: Tasa N.M.V.
- solo mobile: Tasa E.A.
- solo mobile: Comisión FGA
- solo mobile: Valor a desembolsar
- solo mobile: Modalidad
- solo mobile: Libranza
- solo mobile: Antes del desembolso, validaremos nuevamente tu solicitud
- solo mobile: Aceptar tu crédito no implica un desembolso inmediato. Haremos unas validaciones adicionales; si hay ajustes en las condiciones, te informaremos a través de tu canal de notificaciones.
- solo mobile: Aceptar crédito

### 11.14 Oferta · Ajustar plazo · Cargando

- solo desktop: Créditos incluidos en la solicitud
- solo desktop: Revisa tu último extracto bancario y confirma cuánto debes en cada crédito. Si el saldo actual es diferente, actualízalo según corresponda.
- solo desktop: Crédito con [Bancolombia]
- solo desktop: Saldo actual de tu crédito
- solo desktop: Ingresa un valor entre $[5'400.000] y $[6'000.000].
- solo desktop: Últimos 4 dígitos del número de tu crédito
- solo desktop: Los encuentras en tu extracto bancario. Confirma que estén bien escritos.
- solo desktop: Crédito con [Davivienda]
- solo desktop: Ingresa un valor entre $[3'600.000] y $[4'000.000].
- solo desktop: Actualizar saldo
- solo desktop: Total compra de cartera
- solo desktop: Continuar
- solo mobile: Cuota mensual
- solo mobile: Seguros mensuales
- solo mobile: Tasa N.M.V.
- solo mobile: Tasa E.A.
- solo mobile: Comisión FGA
- solo mobile: Valor a desembolsar
- solo mobile: Modalidad
- solo mobile: Libranza
- solo mobile: Antes del desembolso, validaremos nuevamente tu solicitud
- solo mobile: Aceptar tu crédito no implica un desembolso inmediato. Haremos unas validaciones adicionales; si hay ajustes en las condiciones, te informaremos a través de tu canal de notificaciones.
- solo mobile: Aceptar crédito

### 11.15 Oferta · Ajustar plazo · Plazo actualizado

- solo desktop: Actualizaste el plazo exitosamente.

### 11.16 Oferta · Ajustar plazo · Error al actualizar

- solo desktop: Hubo un inconveniente al actualizar tu crédito. Intenta nuevamente.

### 11.17 Oferta · Ajustar plazo · Último intento

- solo desktop: Créditos incluidos en la solicitud
- solo desktop: Revisa tu último extracto bancario y confirma cuánto debes en cada crédito. Si el saldo actual es diferente, actualízalo según corresponda.
- solo desktop: Crédito con [Bancolombia]
- solo desktop: Saldo actual de tu crédito
- solo desktop: Ingresa un valor entre $[5'400.000] y $[6'000.000].
- solo desktop: Últimos 4 dígitos del número de tu crédito
- solo desktop: Los encuentras en tu extracto bancario. Confirma que estén bien escritos.
- solo desktop: Crédito con [Davivienda]
- solo desktop: Ingresa un valor entre $[3'600.000] y $[4'000.000].
- solo desktop: Actualizar saldo
- solo desktop: Total compra de cartera
- solo desktop: Continuar
- solo mobile: Cuota mensual
- solo mobile: Seguros mensuales
- solo mobile: Tasa N.M.V.
- solo mobile: Tasa E.A.
- solo mobile: Comisión FGA
- solo mobile: Valor a desembolsar
- solo mobile: Modalidad
- solo mobile: Libranza
- solo mobile: Antes del desembolso, validaremos nuevamente tu solicitud
- solo mobile: Aceptar tu crédito no implica un desembolso inmediato. Haremos unas validaciones adicionales; si hay ajustes en las condiciones, te informaremos a través de tu canal de notificaciones.
- solo mobile: Aceptar crédito

### 11.18 Oferta · Ajustar plazo · Intentos agotados

- cambia: desktop «Plazo aprobado: 36 meses» → mobile «Plazo aprobado 36 meses»
- cambia: desktop «Ya no tienes intentos para ajustar el plazo. Puedes seleccionar nuevamente el plazo aprobado o alguna de las opciones que has calculado.» → mobile «Ya no tienes intentos para ajustar el plazo. Puedes seleccionar nuevamente el plazo aprobado o alguno de los que has calculado.»
- solo desktop: Créditos incluidos en la solicitud
- solo desktop: Revisa tu último extracto bancario y confirma cuánto debes en cada crédito. Si el saldo actual es diferente, actualízalo según corresponda.
- solo desktop: Crédito con [Bancolombia]
- solo desktop: Saldo actual de tu crédito
- solo desktop: Ingresa un valor entre $[5'400.000] y $[6'000.000].
- solo desktop: Últimos 4 dígitos del número de tu crédito
- solo desktop: Los encuentras en tu extracto bancario. Confirma que estén bien escritos.
- solo desktop: Crédito con [Davivienda]
- solo desktop: Ingresa un valor entre $[3'600.000] y $[4'000.000].
- solo desktop: Actualizar saldo
- solo desktop: Total compra de cartera
- solo desktop: Continuar
- solo mobile: Cuota mensual
- solo mobile: Seguros mensuales
- solo mobile: Tasa N.M.V.
- solo mobile: Tasa E.A.
- solo mobile: Comisión FGA
- solo mobile: Valor a desembolsar
- solo mobile: Modalidad
- solo mobile: Libranza
- solo mobile: Antes del desembolso, validaremos nuevamente tu solicitud
- solo mobile: Aceptar tu crédito no implica un desembolso inmediato. Haremos unas validaciones adicionales; si hay ajustes en las condiciones, te informaremos a través de tu canal de notificaciones.
- solo mobile: Aceptar crédito

### 11.19 Oferta · Ajustar plazo · Intentos agotados · Opciones

- cambia: desktop «No es posible realizar más ajustes al plazo. Puedes seleccionar el plazo aprobado o alguna de las opciones que has calculado.» → mobile «No es posible realizar más ajustes al plazo. Puedes seleccionar el plazo aprobado o alguno de los que has calculado.»
- solo desktop: Créditos incluidos en la solicitud
- solo desktop: Revisa tu último extracto bancario y confirma cuánto debes en cada crédito. Si el saldo actual es diferente, actualízalo según corresponda.
- solo desktop: Crédito con [Bancolombia]
- solo desktop: Saldo actual de tu crédito
- solo desktop: Ingresa un valor entre $[5'400.000] y $[6'000.000].
- solo desktop: Últimos 4 dígitos del número de tu crédito
- solo desktop: Los encuentras en tu extracto bancario. Confirma que estén bien escritos.
- solo desktop: Crédito con [Davivienda]
- solo desktop: Ingresa un valor entre $[3'600.000] y $[4'000.000].
- solo desktop: Actualizar saldo
- solo desktop: Total compra de cartera
- solo desktop: Continuar
- solo mobile: Cuota mensual
- solo mobile: Seguros mensuales
- solo mobile: Tasa N.M.V.
- solo mobile: Tasa E.A.
- solo mobile: Comisión FGA
- solo mobile: Valor a desembolsar
- solo mobile: Modalidad
- solo mobile: Libranza
- solo mobile: Antes del desembolso, validaremos nuevamente tu solicitud
- solo mobile: Aceptar tu crédito no implica un desembolso inmediato. Haremos unas validaciones adicionales; si hay ajustes en las condiciones, te informaremos a través de tu canal de notificaciones.
- solo mobile: Aceptar crédito

### 11.26 Oferta · Modal Valor compra de cartera

- solo desktop: ¿Qué es el valor de compra de cartera?
- solo desktop: Es el valor que Colsubsidio pagará a las entidades donde tienes tus créditos, para cubrir el saldo de cada uno. Corresponde a la suma de los saldos que ingresaste.
- solo desktop: Créditos incluidos en la solicitud
- solo desktop: Valor compra de cartera
- solo desktop: Volver
- solo mobile: ¿Qué es el valor del excedente?
- solo mobile: Ajustar plazo
- solo mobile: Es la diferencia entre el valor aprobado y el valor de compra de cartera. Lo consignaremos en la cuenta bancaria que registres, una vez se realice la compra de cartera.
- solo mobile: Valor a desembolsar

### 11.29 Oferta · Modal Valor del excedente

- solo desktop: Créditos incluidos en la solicitud
- solo desktop: Valor compra de cartera
- solo desktop: Valor del excedente
- solo desktop: Volver
- solo mobile: Ajustar plazo
- solo mobile: Valor a desembolsar

### 13.4 Formalización · Verifica tu identidad · Libranza

- solo desktop: Para verificar tu identidad debes escanear un código QR con tu celular; conéctate a una red móvil o Wi-Fi con señal estable. Primero tomaremos una foto de tu rostro y luego de tu documento.
- solo mobile: Para verificar tu identidad debes conectarte a una red móvil o Wi-Fi con señal estable para escanear el código QR con tu celular. Primero tomaremos una foto de tu rostro y luego de tu documento.

### 13.5 Formalización · Verifica tu identidad · Código QR · Libranza

- cambia: desktop «Verifica tu identidad desde el celular» → mobile «Verificación de identidad desde el celular.»
- solo desktop: Abandonar solicitud
- solo desktop: Paso 4 de 4:
- solo desktop: Validación de identidad
- solo desktop: ¡Enlace copiado!
- solo desktop: Abre la cámara de tu celular.
- solo desktop: Escanea el código QR o copia el enlace para reenviarlo y luego abrirlo desde otro dispositivo.
- solo desktop: Sigue las instrucciones y completa el proceso de verificación.
- solo desktop: Copiar enlace
- solo desktop: Mientras realices la verificación, no cierres esta pestaña. Una vez terminado el proceso, podrás retomar tu solicitud aquí.
- solo mobile: Ver código QR

### 13.11 Formalización · Verifica tu identidad · No libranza

- solo desktop: Para verificar tu identidad debes escanear un código QR con tu celular; conéctate a una red móvil o Wi-Fi con señal estable. Primero tomaremos una foto de tu rostro y luego de tu documento.
- solo mobile: Para verificar tu identidad debes conectarte a una red móvil o Wi-Fi con señal estable para escanear el código QR con tu celular. Primero tomaremos una foto de tu rostro y luego de tu documento.

### 13.12 Formalización · Verifica tu identidad · Código QR · No libranza

- cambia: desktop «Verifica tu identidad desde el celular» → mobile «Verificación de identidad desde el celular.»
- solo desktop: Abandonar solicitud
- solo desktop: Paso 4 de 4:
- solo desktop: Validación de identidad
- solo desktop: ¡Enlace copiado!
- solo desktop: Abre la cámara de tu celular.
- solo desktop: Escanea el código QR o copia el enlace para reenviarlo y luego abrirlo desde otro dispositivo.
- solo desktop: Sigue las instrucciones y completa el proceso de verificación.
- solo desktop: Copiar enlace
- solo desktop: Mientras realices la verificación, no cierres esta pestaña. Una vez terminado el proceso, podrás retomar tu solicitud aquí.
- solo mobile: Ver código QR

### 13.14 Formalización · Pantalla final · Toast message · No libranza

- cambia: desktop «Ten en cuenta» → mobile «Ten en cuenta:»

### 13.15 Formalización · Pantalla final · No libranza

- cambia: desktop «Ten en cuenta» → mobile «Ten en cuenta:»

## Notas generales del UI

### Textos unificados frente al wireframe: título, pregunta del débito, año, dato del excedente y nombre del acordeón (`54:57760`)


### Aviso de saldo actualizado que el wireframe nuevo ya no muestra (`54:57761`)


### El texto de la pantalla final debe considerar si hay excedente y débito automático, no solo la modalidad (`54:57763`)


### Los últimos 4 dígitos del crédito se muestran deshabilitados en la oferta (`54:57766`)


### Últimos 4 dígitos del crédito en Obligaciones y qué pasa si no coinciden (`54:57768`)


### En Compra de Cartera solo se ajusta el plazo, con 2 intentos (`54:57770`)


### La regla del 80 % queda cubierta con la validación de cada saldo (`54:57771`)


### El saldo va de un mínimo paramétrico al saldo registrado, con ayuda y error de texto propuesto (`54:57773`)


### Contenido Parametrizable (`54:68681`)

- Oct 2026
- Documentación
- 231485 - Compra de Cartera: Radicación I (Puntos de Entrada, Onboarding, Validaciones de Caja)

### Contenido Parametrizable (`54:68811`)

- Gestión de contenido
- Campos (sample)
- Origen
- Comentarios
- Onboarding - Pantalla 1, 2 y 3
- Drupal
- Límite de caracteres: 88 caracteres [Restringido]
- Helper: Si, se muestra sugerencia
- 1
- Títulos en Onboarding
- Límite de caracteres: 140 caracteres [Restringido]
- Helper: Si, se muestra sugerencia al editor para cuidar la cantidad de texto cuando se superan 6 items por pantalla
- Límite de items (bullets) por pantalla: 8
- 2
- Ítems (bullets) en Onboarding
- Límite de caracteres: 32 caracteres [Restringido]
- 3
- Botón en Onboarding
- Límite de caracteres: 16 caracteres [Restringido]
- 4
- Link 'Volver' en Onboarding
- Validaciones
- Ver parametrización de casuísticas
- Aceptación de Políticas + Asegurabilidad
- En aceptación de políticas, se maneja sólo una parametrización para los 3 productos de consumo. Consultar definición de parámetros de libre inversión
- 5
- Sección Título
- 6
- Lista de documentos

### Contenido Parametrizable (`54:68844`)

- Gestión de contenido
- Campos (sample)
- Origen
- Comentarios
- Aceptación de Políticas + Asegurabilidad
- ¿Presentas alguna condición médica relevante?
- Drupal
- En aceptación de políticas, se maneja sólo una parametrización para los 3 productos de consumo. Consultar definición de parámetros de libre inversión
- 7
- Declaro que presento una condición médica o preexistencia, que debe ser considerada en la verificación...
- 8
- 'Continuar'
- 9

### Documentación (`54:68925`)

- Ajustes realizados
- Valor a desembolsar: se quitó «girar»; ahora dice «te entregaremos en cheque».
- Nota que deja en TBD el ajuste de valor y plazo.
- Modal de seguros: se unificó el mensaje en Valor a financiar y en la Oferta, «Seguros de tu crédito».
