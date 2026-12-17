# Contenido de Figma: Mujeres

Generado por `python -m colsubsidio_flow.contenido md` desde `mujeres.json`; no editar a mano.

- Figma: [flujo mujeres](https://www.figma.com/design/bq20S56P25lccKWwLBinTu/Colsubdio?node-id=31-5631) (archivo `bq20S56P25lccKWwLBinTu`, pagina `31:5631`)
- Feature 230332 - Mujeres Radicación I (Puntos de entrada, Onboarding, Validaciones de Caja)
- Leido el 2026-11-10. MCP de Figma (use_figma) con colsubsidio_flow/data/contenido/leer_figma.js, en 3 partes de menos de 48 KB. Textos visibles de cada frame, en orden de lectura (arriba-abajo, izquierda-derecha), con el nombre de la instancia que los contiene.
- 97 pantallas desktop, 97 mobile, 455 textos distintos.

El E2E compara contra esto al cerrar (seccion *contenido* del reporte). Los tipos entre comillas invertidas salen del componente de Figma que contiene el texto. *Dato de ejemplo* son valores que el front cambia (montos, correos, nombres): no se comparan.

## 0. Puntos de entrada

Fuera del alcance del POD (micrositio, Billetera, Portal Personas).

Encabezados en Figma: Puntos de entrada · Fuera de alcance de este POD, este es un mapeo referencial.

### 0.0 Entrada · Micrositio de crédito (`31:7572`)

Sin textos (imagen o componente de otro equipo).

### 0.1 Entrada · Billetera (`31:7575`)

- Billetera
- Placeholder

### 0.2 Entrada · Portal Personas (`31:7582`)

Igual a 0.1:
- **+** Portal Personas
- **−** Billetera

## 1. Onboarding (HU 230636)

Rutas del front: `onboarding`.

Encabezados en Figma: Onboarding · 230636 - [HU] Onboarding - Producto Mujeres Flujo Autogestionado.

### 1.0 Onboarding · Bienvenida (`31:7508`)

- `encabezado` Solicitud de crédito
- ¡Comienza tu solicitud digital!
- Un proceso simple, sin filas ni trámites extensos, exclusivamente para nuestras afiliadas.
- Respaldo financiero, con tasas preferenciales, para impulsar tus iniciativas si eres emprendedora o cabeza de familia.
- Seguros y más de 15 asistencias a tu alcance.
- `boton` Siguiente
- `pie` Todos los derechos reservados © Colsubsidio 2026

> **A11y - Accesibilidad:** Se espera que los elementos interactivos reciban foco y sean operables con el teclado a lo largo del flujo

### 1.1 Onboarding · Requisitos (`31:7531`)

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

### 1.2 Onboarding · Ten en cuenta (`31:7476`)

- `encabezado` Solicitud de crédito
- Ten en cuenta lo siguiente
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

### 2.0 Login · CIAM (`31:7565`)

Sin textos (imagen o componente de otro equipo).

## 3. Validaciones de caja (HU 230637)

Rutas del front: `validaciones`.

Encabezados en Figma: Validaciones de caja, Listas Restric., SIIF, ASCARD y Libranza. · 230637 - [HU] Validaciones de Caja - Producto Mujeres Flujo Autogestionado.

### 3.0 Validaciones · Cargando (`31:7601`)

- `encabezado` Solicitud de crédito
- `cargando` Cargando...

### 3.1 Validaciones · No cumple (`31:7579`)

- Ver mensajes de validaciones
- Validaciones de caja, Listas Restric., SIIF, ASCARD y Libranza.

> **No aplica: Redirección de Retanqueo []:** Para esta línea de crédito no aplica la validación de retanqueo.

## 4. Políticas, asegurabilidad y Validaciones Bizagi (HU 230638)

Rutas del front: `politicas`.

Encabezados en Figma: Aceptación de políticas + Declaración de asegurabilidad · 230638 - [HU] Aceptación de Políticas - Producto Mujeres Flujo Autogestionado · Validaciones Bizagi.

### 4.0 Políticas · Inicial (`31:7607`)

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

### 4.1 Políticas · Condición médica Sí (`31:7660`)

Igual a 4.0:
- **+** `casilla` Declaro que presento una condición médica o preexistencia, que debe ser considerada en la verificación de mi asegurabilidad para el seguro asociado a esta solicitud de crédito.
- **−** Declaro que mi estado de salud es normal, sin condiciones médicas que incidan en la verificación de mi asegurabilidad para el seguro asociado a esta solicitud de crédito.

> **Pregunta [¿Presentas alguna condición médica relevante?]:** Comportamiento por defecto: Siempre irá marcada el 'no' por defecto / Si el usuario cambia la elección, se debe actualizar la declaración debajo de las opciones 'Si/No' / El input del usuario en la respuesta y los dos checkboxes es obligatorio para habilitar el 'continuar' / A11y: Elementos interactivos deben tener foco visible y ser operativo con teclado

### 4.2 Políticas · Completo (`31:7713`)

Igual a 4.1.

### 4.3 Validaciones Bizagi · Cargando (`31:8406`)

- `encabezado` Solicitud de crédito
- `cargando` Cargando...

### 4.4 Validaciones · No cumple (`31:8418`)

- Ver mensajes de validaciones
- Validaciones de caja, Listas Restric., SIIF, ASCARD y Libranza.

## 5. Información personal: contacto (HU 230639)

Rutas del front: `informacion-personal`.

Encabezados en Figma: Formulario de Información Personal: Datos de contacto · 230639 - [HU] Formulario Información Personal Flujo Estandar - Producto Mujeres Autogestionado.

### 5.0 Contacto · Inicial (`31:7809`)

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

> **Accesibilidad en el paso: Formulario de información Personal:** Asegurarse de: / Todos los elementos interactivos son manejables con el teclado / Todos los elementos interactivos reciben foco de forma secuencial y es visible (heredado de componente, no esperamos crear algo nuevo acá) / Cada vez que hay un calculo nuevo, y el usuario usa lector de pantalla, éste puede escuchar cual es el valor de ese resultado. / Al abrir un modal el foco entra en él y no sale mientras está abierto. Al cerrarlo, vuelve al elemento que lo abrió. / Las pantallas de carga («Cargando…», «Calculando…») se anuncian al lector. / Cada campo tiene una etiqueta visible asociada. Las ayudas y los mensajes de error quedan ligados al campo y el lector los anuncia al aparecer.

### 5.1 Contacto · Completo (`31:7838`)

Igual a 5.0:
- **+** `campo` 3001234567 *(dato de ejemplo)*
- **+** `campo` laura.gomez@correo.com *(dato de ejemplo)*
- **−** Ej.: 3152320336
- **−** Confirma tu número
- **−** correo@ejemplo.com
- **−** Confirma tu correo
- **−** Selecciona una opción

## 6. Información personal: radicación (HU 230639)

Rutas del front: `informacion-personal`.

Encabezados en Figma: Formulario de Información Personal: Dependiente, 1+ Empresa, Libranza · 230639 - [HU] Formulario Información Personal Flujo Estandar - Producto Mujeres Autogestionado · Formulario de Información Personal: Dependiente, 1 Empresa, Libranza · Formulario de Información Personal: Dependiente, 1+ Empresa, No Libranza · Formulario de Información Personal: Dependiente, 1 Empresa, No Libranza · Formulario de Información Personal: Independiente o pensionado, No Libranza.

### 6.1 Afiliación · Dependiente 1+ empresas · Libranza · Inicial (`31:7868`)

- `encabezado` Solicitud de crédito
- `boton` Abandonar solicitud
- `paso` Paso 1 de 4:
- `paso` Información personal
- ¿Cómo deseas radicar tu solicitud?
- `campo` Tipo de solicitud
- `campo` Crédito Mujeres
- `campo` Destino del crédito
- `campo` Selecciona una opción
- `campo` Empresa para demostrar tus ingresos salariales
- `campo` Modalidad del crédito
- `campo` Libranza
- `alerta` Modalidad libranza
- `alerta` Tus cuotas se descontarán directamente de tu salario y podrás acceder a tasas preferenciales.
- `boton` Volver
- `boton` Continuar
- `pie` Todos los derechos reservados © Colsubsidio 2026

### 6.2 Afiliación · Dependiente 1+ empresas · Libranza · Destino abierto (`31:7914`)

Igual a 6.1:
- **+** `opcion` Vivienda y Hogar
- **+** `opcion` Movilidad y Vehículos
- **+** `opcion` Educación y Desarrollo
- **+** `opcion` Salud y Bienestar
- **+** `opcion` Consumo, Viajes y Ocio
- **+** `opcion` Emprendimiento e Inversión

### 6.3 Afiliación · Dependiente 1+ empresas · Libranza · Completo (`31:8358`)

Igual a 6.2:
- **+** `campo` Globant *(dato de ejemplo)*
- **−** Selecciona una opción
- **−** Vivienda y Hogar
- **−** Movilidad y Vehículos
- **−** Salud y Bienestar
- **−** Consumo, Viajes y Ocio
- **−** Emprendimiento e Inversión

### 6.4 Afiliación · Dependiente 1 empresa · Libranza · Inicial (`31:8034`)

Igual a 6.3:
- **+** `campo` Selecciona una opción
- **−** Educación y Desarrollo

### 6.5 Afiliación · Dependiente 1 empresa · Libranza · Completo (`31:8058`)

Igual a 6.4:
- **+** `campo` Educación y Desarrollo
- **−** Selecciona una opción

### 6.6 Afiliación · Dependiente 1+ empresas · No libranza · Inicial (`31:7891`)

- `encabezado` Solicitud de crédito
- `boton` Abandonar solicitud
- `paso` Paso 1 de 4:
- `paso` Información personal
- ¿Cómo deseas radicar tu solicitud?
- `campo` Tipo de solicitud
- `campo` Crédito Mujeres
- `campo` Destino del crédito
- `campo` Selecciona una opción
- `campo` Empresa para demostrar tus ingresos salariales
- `campo` Modalidad del crédito
- `campo` No libranza
- `alerta` Modalidad no libranza
- `alerta` Realizarás el pago de tus cuotas a través de los canales habilitados por Colsubsidio.
- `boton` Volver
- `boton` Continuar
- `pie` Todos los derechos reservados © Colsubsidio 2026

### 6.7 Afiliación · Dependiente 1+ empresas · No libranza · Completo (`31:8009`)

Igual a 6.6:
- **+** `campo` Educación y Desarrollo
- **+** `campo` Globant *(dato de ejemplo)*
- **−** Selecciona una opción

### 6.8 Afiliación · Dependiente 1 empresa · No libranza · Inicial (`31:7938`)

Igual a 6.7:
- **+** `campo` Selecciona una opción
- **−** Educación y Desarrollo

### 6.9 Afiliación · Dependiente 1 empresa · No libranza · Completo (`31:7961`)

Igual a 6.8:
- **+** `campo` Educación y Desarrollo
- **−** Selecciona una opción

### 6.10 Afiliación · Independiente o pensionado · No libranza · Inicial (`31:7985`)

Igual a 6.9:
- **+** `campo` Selecciona una opción
- **−** Educación y Desarrollo
- **−** Empresa para demostrar tus ingresos salariales
- **−** Globant

### 6.11 Afiliación · Independiente o pensionado · No libranza · Completo (`31:8381`)

Igual a 6.10:
- **+** `campo` Educación y Desarrollo
- **−** Selecciona una opción

## 7. Información personal: valor a financiar (HU 230639)

Rutas del front: `informacion-personal`.

Encabezados en Figma: Formulario de Información Personal: Valor a financiar · 230639 - [HU] Formulario Información Personal Flujo Estandar - Producto Mujeres Autogestionado.

### 7.0 Valor a financiar · Inicial (`31:8422`)

- `encabezado` Solicitud de crédito
- `boton` Abandonar solicitud
- `paso` Paso 1 de 4:
- `paso` Información personal
- ¿Cuánto necesitas y en cuántas cuotas?
- `campo` Valor solicitado
- `campo` Ingresa el valor que necesitas
- `ayuda` Mínimo [0,5 SMMLV] - Máximo [3,5 SMMLV]
- `campo` Plazo para pagar (meses)
- `campo` Ej: 36
- `ayuda` Mínimo [6 meses] - Máximo [36 meses]
- `boton` Calcular crédito
- `boton` Volver
- `boton` Continuar
- `pie` Todos los derechos reservados © Colsubsidio 2026

> **Límites de valor y plazo:** Valor: los límites se expresan en salarios mínimos (variables): mínimo [0,5 SMMLV] y máximo [3,5 SMMLV]. Con el SMMLV 2026 ($1'750.905) equivalen a $875.453 y $6'128.168. / Plazo: de [6] a [36] meses, sin importar la modalidad. / FGA de Mujeres: se cobra mes a mes dentro de la cuota (0,26656 % del valor inicial, fijo, sin IVA); no se suma al valor solicitado. / Todos los límites son parametrizables; los corchetes indican variable. / Formato de moneda: apóstrofe para los millones y punto para los miles.

### 7.1 Valor a financiar · Listo para calcular (`31:8648`)

Igual a 7.0:
- **+** `campo` 5'000.000 *(dato de ejemplo)*
- **+** `campo` 24 *(dato de ejemplo)*
- **−** Ingresa el valor que necesitas
- **−** Ej: 36

### 7.2 Valor a financiar · Cargando (`31:8449`)

Igual a 7.1:
- **+** `boton` Calculando…
- **−** Calcular crédito

### 7.3 Valor a financiar · Completo (`31:8471`)

Igual a 7.2:
- **+** `boton` Calcular crédito
- **+** `fila` Cuota mensual aproximada + FGA:
- **+** `fila` $280.534 *(dato de ejemplo)*
- **+** `fila` Tasa N.M.V. desde:
- **+** `fila` 1,62% *(dato de ejemplo)*
- **+** `alerta` El valor solicitado y el plazo para pagar, pueden cambiar en el proceso de aprobación.
- **+** `casilla` He leído y entiendo el cobro de FGA Fondo de Garantías y los seguros asociados al crédito.
- **−** Calculando…

> **Comportamiento del botón «Calcular crédito»:** Solo se habilita si se cambia el valor o el plazo. Si se tienen los mismos datos del último cálculo, permanece deshabilitado.

### 7.4 Valor a financiar · Error (`31:8498`)

- `encabezado` Solicitud de crédito
- `boton` Abandonar solicitud
- `paso` Paso 1 de 4:
- `paso` Información personal
- ¿Cuánto necesitas y en cuántas cuotas?
- `campo` Valor solicitado
- `campo` 7'000.000 *(dato de ejemplo)*
- `ayuda` Ingresa un valor dentro del rango establecido
- `campo` Plazo para pagar (meses)
- `campo` 48 *(dato de ejemplo)*
- `boton` Calcular crédito
- `boton` Volver
- `boton` Continuar
- `pie` Todos los derechos reservados © Colsubsidio 2026

### 7.5 Valor a financiar · Modal FGA (`31:8545`)

- `encabezado` Solicitud de crédito
- `boton` Abandonar solicitud
- `paso` Paso 1 de 4:
- `paso` Información personal
- ¿Cuánto necesitas y en cuántas cuotas?
- `campo` Valor solicitado
- `campo` 5'000.000 *(dato de ejemplo)*
- `ayuda` Mínimo [0,5 SMMLV] - Máximo [3,5 SMMLV]
- `campo` Plazo para pagar (meses)
- `campo` 24 *(dato de ejemplo)*
- `ayuda` Mínimo [6 meses] - Máximo [36 meses]
- `modal` ¿Qué es el FGA?
- `modal` El FGA Fondo de Garantías respalda tu crédito como fiador y facilita su aprobación. Lo pagas mes a mes, como parte de tu cuota mensual.
- `boton` Calcular crédito
- `fila` Cuota mensual aproximada + FGA:
- `fila` $280.534 *(dato de ejemplo)*
- `fila` Tasa N.M.V. desde:
- `fila` 1,62% *(dato de ejemplo)*
- `boton` Entendido
- `alerta` El valor solicitado y el plazo para pagar, pueden cambiar en el proceso de aprobación.
- `casilla` He leído y entiendo el cobro de FGA Fondo de Garantías y los seguros asociados al crédito.
- `boton` Volver
- `boton` Continuar
- `pie` Todos los derechos reservados © Colsubsidio 2026

### 7.6 Valor a financiar · Modal Seguros de tu crédito (`31:8571`)

Igual a 7.5:
- **+** `modal` Seguros de tu crédito
- **+** `modal` Tu crédito incluye un seguro de vida que paga el saldo de tu deuda en caso de fallecimiento o incapacidad total y permanente. Si eres dependiente, también incluye un seguro de desempleo que cubre tus cuotas hasta por 9 meses. El valor de los seguros puede variar con el tiempo.
- **+** `modal` Conoce más sobre los seguros
- **−** ¿Qué es el FGA?
- **−** El FGA Fondo de Garantías respalda tu crédito como fiador y facilita su aprobación. Lo pagas mes a mes, como parte de tu cuota mensual.

### 7.7 Valor a financiar · Error al calcular (`31:8521`)

- `encabezado` Solicitud de crédito
- `boton` Abandonar solicitud
- `paso` Paso 1 de 4:
- `paso` Información personal
- ¿Cuánto necesitas y en cuántas cuotas?
- `campo` Valor solicitado
- `campo` 5'000.000 *(dato de ejemplo)*
- `ayuda` Mínimo [0,5 SMMLV] - Máximo [3,5 SMMLV]
- `campo` Plazo para pagar (meses)
- `campo` 24 *(dato de ejemplo)*
- `ayuda` Mínimo [6 meses] - Máximo [36 meses]
- `boton` Calcular crédito
- `alerta` Volvamos a calcular tu crédito
- `alerta` Tardamos más de lo esperado en calcular las condiciones de tu crédito. Intenta de nuevo la consulta; si no funciona, te recomendamos regresar luego para continuar con tu solicitud.
- `boton` Volver
- `boton` Continuar
- `pie` Todos los derechos reservados © Colsubsidio 2026

### 7.9 Valor a financiar · Modal Cuota mensual (`31:8596`)

Igual a 7.7:
- **+** `modal` ¿Qué incluye tu cuota?
- **+** `modal` El valor de la cuota mensual aproximada incluye los seguros asociados y el servicio de fianza que respalda tu crédito.
- **+** `fila` Cuota mensual aproximada + FGA:
- **+** `fila` $280.534 *(dato de ejemplo)*
- **+** `fila` Tasa N.M.V. desde:
- **+** `fila` 1,62% *(dato de ejemplo)*
- **+** `boton` Entendido
- **+** `alerta` El valor solicitado y el plazo para pagar, pueden cambiar en el proceso de aprobación.
- **+** `casilla` He leído y entiendo el cobro de FGA Fondo de Garantías y los seguros asociados al crédito.
- **−** Volvamos a calcular tu crédito
- **−** Tardamos más de lo esperado en calcular las condiciones de tu crédito. Intenta de nuevo la consulta; si no funciona, te recomendamos regresar luego para continuar con tu solicitud.

### 7.10 Valor a financiar · Modal Tasa N.M.V. (`31:8621`)

Igual a 7.9:
- **+** `modal` ¿Qué es la tasa N.M.V.?
- **+** `modal` La tasa N.M.V. (nominal mes vencido) es el interés aplicado al saldo restante al final de cada mes.
- **−** ¿Qué incluye tu cuota?
- **−** El valor de la cuota mensual aproximada incluye los seguros asociados y el servicio de fianza que respalda tu crédito.

## 8. Información personal: ingresos (HU 230639)

Rutas del front: `informacion-personal`.

Encabezados en Figma: Datos Ingresos Dependientes · Importante: Esta bifurcación y ajustes a formulario aplican para todos los flujos de solicitud de crédito (cuando corresponda) · Datos Ingresos Independientes · Datos Ingresos Pensionados.

### 8.1 Ingresos · Dependiente · Inicial (`31:8257`)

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

### 8.2 Ingresos · Dependiente · Adicionales Sí (`31:8234`)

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

### 8.3 Ingresos · Dependiente · Adicionales No (`31:8277`)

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

### 8.4 Ingresos · Dependiente · Adicionales Sí completo (`31:8297`)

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

### 8.5 Ingresos · Independiente · Inicial (`31:8186`)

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

### 8.6 Ingresos · Independiente · Adicionales Sí (`31:8161`)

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

### 8.7 Ingresos · Independiente · Adicionales Sí completo (`31:8208`)

Igual a 8.6:
- **+** `campo` 2'000.000 *(dato de ejemplo)*
- **+** `campo` Rentas de capital
- **+** `campo` Arriendo de inmuebles
- **−** Ingresa un monto
- **−** Selecciona una opción

> **Opciones:** Rentas de capital / Servicios independientes

> **Opciones:** Arriendo de inmuebles / Dividendos / Rendimientos financieros

> **Opciones:** Prestación de servicios / Negocio con local comercial / Actividad sin local comercial / Ventas por internet / Transporte por plataformas

### 8.8 Ingresos · Pensionado · Inicial (`31:8119`)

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

### 8.9 Ingresos · Pensionado · Adicionales Sí (`31:8097`)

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

### 8.10 Ingresos · Pensionado · Adicionales Sí completo (`31:8138`)

Igual a 8.9:
- **+** `campo` 2'500.000 *(dato de ejemplo)*
- **+** `campo` Rentas de capital
- **+** `campo` Arriendo de inmuebles
- **−** Ingresa un monto
- **−** Selecciona una opción

## 9. Validación del motor (HU 230642)

Rutas del front: `personalizacion-oferta`.

Encabezados en Figma: Validación del motor · 230642 - [HU] Personalización de la Oferta - Producto Mujeres Flujo Autogestionado.

### 9.0 Validación del motor · Cargando (`31:8678`)

- `encabezado` Solicitud de crédito
- Estamos revisando tu solicitud. Solo tomará unos segundos

## 10. Resultado del motor (HU 230642)

Rutas del front: `personalizacion-oferta`.

Encabezados en Figma: Resultado del motor · 230642 - [HU] Personalización de la Oferta - Producto Mujeres Flujo Autogestionado.

### 10.0 Resultado del motor · Aprobada (`31:8706`)

- `encabezado` Solicitud de crédito
- `boton` Abandonar solicitud
- `paso` Paso 2 de 4:
- `paso` Personalización de la solicitud
- `alerta` Tienes un valor aprobado.
- ¡Felicidades [User name], este es el valor aprobado para tu solicitud!
- Valor aprobado
- Plazo
- $5'000.000 *(dato de ejemplo)*
- 24 meses *(dato de ejemplo)*
- `boton` Ajustar valor y plazo
- Crédito Mujeres
- `fila` Cuota mensual
- `fila` $280.534 *(dato de ejemplo)*
- `fila` Seguros mensuales
- `fila` $14.081 *(dato de ejemplo)*
- `fila` Tasa N.M.V.
- `fila` 1,62% *(dato de ejemplo)*
- `fila` Tasa E.A.
- `fila` 21,27% *(dato de ejemplo)*
- `fila` Comisión FGA
- `fila` $13.328 *(dato de ejemplo)*
- `fila` Valor a desembolsar
- `fila` $5'000.000 *(dato de ejemplo)*
- `fila` Modalidad
- `fila` Libranza
- `alerta` Antes del desembolso, validaremos nuevamente tu solicitud
- `alerta` Aceptar tu crédito no implica un desembolso inmediato. Haremos unas validaciones adicionales; si hay ajustes en las condiciones, te informaremos a través de tu canal de notificaciones.
- `boton` Aceptar crédito
- `pie` Todos los derechos reservados © Colsubsidio 2026

### 10.1 Resultado del motor · Gestión documental (`31:8682`)

- `encabezado` Solicitud de crédito
- Un asesor continuará atendiendo tu solicitud
- Recibirás atención personalizada para indicarte los pasos a seguir. Si lo prefieres, puedes comunicarte al número celular 3134249704.
- `boton` Ir a Colsubsidio.com
- `pie` Todos los derechos reservados © Colsubsidio 2026

> **Link [Ir a Colsubsidio.com]:** URL de destino: https://www.colsubsidio.com/ / Comportamiento al abrir vínculo: [_blank] Se abre en una nueva pestaña / A11y: Debe tener foco visible y ser operativo con teclado

### 10.2 Resultado del motor · Negada (`31:8694`)

- `encabezado` Solicitud de crédito
- Lo sentimos, no fue posible aprobar tu solicitud
- Te invitamos a explorar otros productos y servicios que te ofrece Colsubsidio. Agradecemos tu interés y esperamos poder servirte en el futuro.
- `boton` Ir a otros servicios Colsubsidio
- `pie` Todos los derechos reservados © Colsubsidio 2026

> **Link [Ir a otros servicios Colsubsidio]:** URL de destino: https://www.colsubsidio.com/ / Comportamiento al abrir vínculo: [_blank] Se abre en una nueva pestaña / A11y: Debe tener foco visible y ser operativo con teclado

## 11. Personalización de la oferta (HU 230642)

Rutas del front: `personalizacion-oferta`.

Encabezados en Figma: Personalización de la oferta · 230642 - [HU] Personalización de la Oferta - Producto Mujeres Flujo Autogestionado · Ajustar valor y plazo · Modales informativos.

### 11.0 Oferta · Aprobada (`31:9682`)

- `encabezado` Solicitud de crédito
- `boton` Abandonar solicitud
- `paso` Paso 2 de 4:
- `paso` Personalización de la solicitud
- ¡Felicidades [User name], este es el valor aprobado para tu solicitud!
- Valor aprobado
- Plazo
- $5'000.000 *(dato de ejemplo)*
- 24 meses *(dato de ejemplo)*
- `boton` Ajustar valor y plazo
- Crédito Mujeres
- `fila` Cuota mensual
- `fila` $280.534 *(dato de ejemplo)*
- `fila` Seguros mensuales
- `fila` $14.081 *(dato de ejemplo)*
- `fila` Tasa N.M.V.
- `fila` 1,62% *(dato de ejemplo)*
- `fila` Tasa E.A.
- `fila` 21,27% *(dato de ejemplo)*
- `fila` Comisión FGA
- `fila` $13.328 *(dato de ejemplo)*
- `fila` Valor a desembolsar
- `fila` $5'000.000 *(dato de ejemplo)*
- `fila` Modalidad
- `fila` Libranza
- `alerta` Antes del desembolso, validaremos nuevamente tu solicitud
- `alerta` Aceptar tu crédito no implica un desembolso inmediato. Haremos unas validaciones adicionales; si hay ajustes en las condiciones, te informaremos a través de tu canal de notificaciones.
- `boton` Aceptar crédito
- `pie` Todos los derechos reservados © Colsubsidio 2026

### 11.1 Oferta · Aprobada con extraprima (`31:8749`)

Igual a 11.0:
- **+** `fila` $287.575 *(dato de ejemplo)*
- **+** `fila` Extraprima
- **+** `fila` $7.041 *(dato de ejemplo)*
- **−** Ajustar valor y plazo
- **−** $280.534

> **Extraprima:** Se muestra cuando el afiliado respondió Sí a la condición médica en Políticas. / El valor de la extraprima se suma a la cuota mensual. / Sin condición médica la fila no aparece, como en 11.0. / Sin ajuste de valor ni plazo (alcance del MVP).

> **Diferencia con Libre Inversión:** Aquí la etiqueta es «Valor aprobado» y el producto «Crédito Mujeres». En Libre Inversión son «Valor aprobado + FGA» y «Crédito de Libre Inversión». Igual en Acepta y firma.

### 11.2 Oferta · Ajustar valor y plazo · Inicial (`31:8791`)

Igual a 11.1:
- **+** Ajustar valor y plazo
- **+** `campo` 5'000.000 *(dato de ejemplo)*
- **+** `ayuda` Mínimo $[0,5 SMMLV] - Máximo aprobado $5'000.000
- **+** `boton` Ajustar valor y plazo
- **+** `campo` Plazo para pagar (meses)
- **+** `campo` 24 *(dato de ejemplo)*
- **+** `ayuda` Mínimo [24] meses - Máximo [36] meses
- **+** `alerta` Tienes [3] intentos para ajustar el valor y el plazo. Al modificarlos, los valores de tu crédito pueden cambiar.
- **+** `fila` $280.534 *(dato de ejemplo)*
- **+** `boton` Salir sin ajustar
- **+** `boton` Actualizar solicitud
- **−** $287.575
- **−** Extraprima
- **−** $7.041

### 11.3 Oferta · Ajustar valor y plazo · Valor fuera de rango (`31:8849`)

Igual a 11.2:
- **+** `campo` 6'000.000 *(dato de ejemplo)*
- **+** `campo` Restablecer
- **+** `ayuda` Ingresa un valor dentro del rango establecido
- **+** `campo` 40 *(dato de ejemplo)*
- **−** 5'000.000
- **−** Mínimo $[0,5 SMMLV] - Máximo aprobado $5'000.000
- **−** 24
- **−** Mínimo [24] meses - Máximo [36] meses

> **Intentos de ajuste:** El número de intentos es paramétrico [n]. El ejemplo usa 3. / Nota para Dev: Azul, mientras queden intentos: «Tienes [n] intentos…». Si [n] es 1, va en singular: «Tienes 1 intento…». / Amarilla, cuando queda uno: «Te queda un intento…». Sirve para cualquier [n]. / Roja, al agotarlos: «Ya no tienes intentos…». Sirve para cualquier [n]. / Cada Actualizar solicitud con valores nuevos gasta un intento. Repetir una opción ya calculada no gasta intento. / Al agotarlos solo puede elegir el valor aprobado o las opciones ya calculadas. / El valor solo puede bajar y el plazo solo puede subir, dentro de los límites aprobados. / El modal se cierra con la X, con Salir sin ajustar o con clic afuera. Restablecer vuelve al valor aprobado.

### 11.4 Oferta · Ajustar valor y plazo · Valor y plazo modificados (`31:8907`)

Igual a 11.3:
- **+** `campo` 4'000.000 *(dato de ejemplo)*
- **+** `ayuda` Mínimo $[0,5 SMMLV] - Máximo aprobado $5'000.000
- **+** `campo` 30 *(dato de ejemplo)*
- **+** `ayuda` Mínimo [24] meses - Máximo [36] meses
- **−** 6'000.000
- **−** Ingresa un valor dentro del rango establecido
- **−** 40

> **Plazo y FGA en Mujeres:** Plazo de [6] a [36] meses, sin importar la modalidad. / En el ajuste solo se amplía el plazo: el mínimo es el plazo aprobado y el máximo es [36]. El ejemplo: de [24] a [36] meses. / Valor de [0,5] a [3,5] SMMLV; en el ajuste solo puede bajar. / El FGA se cobra mes a mes dentro de la cuota (0,26656 % del valor inicial); no se suma al valor aprobado. / Todos los límites son parametrizables; los corchetes indican variable.

### 11.5 Oferta · Ajustar valor y plazo · Cargando (`31:8965`)

Igual a 11.4:
- **+** `boton` Cargando...
- **−** Actualizar solicitud

### 11.6 Oferta · Actualizada (`31:9023`)

- `encabezado` Solicitud de crédito
- `boton` Abandonar solicitud
- `paso` Paso 2 de 4:
- `paso` Personalización de la solicitud
- `alerta` Actualizaste el valor y el plazo exitosamente.
- ¡Felicidades [User name], este es el valor aprobado para tu solicitud!
- Valor aprobado
- Plazo
- $4'000.000 *(dato de ejemplo)*
- 30 meses *(dato de ejemplo)*
- `boton` Ajustar valor y plazo
- Crédito Mujeres
- `fila` Cuota mensual
- `fila` $191.325 *(dato de ejemplo)*
- `fila` Seguros mensuales
- `fila` $11.265 *(dato de ejemplo)*
- `fila` Tasa N.M.V.
- `fila` 1,62% *(dato de ejemplo)*
- `fila` Tasa E.A.
- `fila` 21,27% *(dato de ejemplo)*
- `fila` Comisión FGA
- `fila` $10.662 *(dato de ejemplo)*
- `fila` Valor a desembolsar
- `fila` $4'000.000 *(dato de ejemplo)*
- `fila` Modalidad
- `fila` Libranza
- `alerta` Antes del desembolso, validaremos nuevamente tu solicitud
- `alerta` Aceptar tu crédito no implica un desembolso inmediato. Haremos unas validaciones adicionales; si hay ajustes en las condiciones, te informaremos a través de tu canal de notificaciones.
- `boton` Aceptar crédito
- `pie` Todos los derechos reservados © Colsubsidio 2026

### 11.7 Oferta · Error al actualizar (`31:9066`)

Igual a 11.6:
- **+** `alerta` Hubo un inconveniente al actualizar tu crédito. Intenta nuevamente.
- **+** $5'000.000 *(dato de ejemplo)*
- **+** 24 meses *(dato de ejemplo)*
- **+** `fila` $280.534 *(dato de ejemplo)*
- **+** `fila` $14.081 *(dato de ejemplo)*
- **+** `fila` $13.328 *(dato de ejemplo)*
- **+** `fila` $5'000.000 *(dato de ejemplo)*
- **−** Actualizaste el valor y el plazo exitosamente.
- **−** $4'000.000
- **−** 30 meses
- **−** $191.325
- **−** $11.265
- **−** $10.662
- **−** $4'000.000

> **Error al actualizar:** Si el recálculo falla, se conserva la última oferta válida y se informa con un mensaje en rojo. / Los mensajes emergentes duran 3 segundos en pantalla, igual que en Cupo.

### 11.8 Oferta · Ajustar valor y plazo · Último intento (`31:9109`)

- `encabezado` Solicitud de crédito
- `boton` Abandonar solicitud
- `paso` Paso 2 de 4:
- `paso` Personalización de la solicitud
- ¡Felicidades [User name], este es el valor aprobado para tu solicitud!
- Ajustar valor y plazo
- `campo` Valor aprobado
- Valor aprobado
- Plazo
- `campo` 4'500.000 *(dato de ejemplo)*
- $4'000.000 *(dato de ejemplo)*
- 30 meses *(dato de ejemplo)*
- `campo` Restablecer
- `ayuda` Mínimo $[0,5 SMMLV] - Máximo aprobado $5'000.000
- `boton` Ajustar valor y plazo
- `campo` Plazo para pagar (meses)
- `campo` 36 *(dato de ejemplo)*
- Crédito Mujeres
- `ayuda` Mínimo [24] meses - Máximo [36] meses
- `fila` Cuota mensual
- `alerta` Te queda un intento para ajustar el valor y el plazo. Al modificarlo, los valores de tu crédito pueden cambiar.
- `fila` $191.325 *(dato de ejemplo)*
- `fila` Seguros mensuales
- `fila` $11.265 *(dato de ejemplo)*
- `fila` Tasa N.M.V.
- `fila` 1,62% *(dato de ejemplo)*
- `boton` Salir sin ajustar
- `boton` Actualizar solicitud
- `fila` Tasa E.A.
- `fila` 21,27% *(dato de ejemplo)*
- `fila` Comisión FGA
- `fila` $10.662 *(dato de ejemplo)*
- `fila` Valor a desembolsar
- `fila` $4'000.000 *(dato de ejemplo)*
- `fila` Modalidad
- `fila` Libranza
- `alerta` Antes del desembolso, validaremos nuevamente tu solicitud
- `alerta` Aceptar tu crédito no implica un desembolso inmediato. Haremos unas validaciones adicionales; si hay ajustes en las condiciones, te informaremos a través de tu canal de notificaciones.
- `boton` Aceptar crédito
- `pie` Todos los derechos reservados © Colsubsidio 2026

### 11.9 Oferta · Ajustar valor y plazo · Intentos agotados (`31:9167`)

- `encabezado` Solicitud de crédito
- `boton` Abandonar solicitud
- `paso` Paso 2 de 4:
- `paso` Personalización de la solicitud
- ¡Felicidades [User name], este es el valor aprobado para tu solicitud!
- Ajustar valor y plazo
- Valor aprobado
- Plazo
- $4'500.000 *(dato de ejemplo)*
- 36 meses *(dato de ejemplo)*
- `campo` ¿Qué valor y plazo deseas usar?
- `campo` $4'500.000, 36 meses *(dato de ejemplo)*
- `boton` Ajustar valor y plazo
- `ayuda` Valor aprobado $5'000.000, 24 meses
- Crédito Mujeres
- `alerta` Ya no tienes intentos para ajustar el valor y el plazo. Puedes seleccionar nuevamente el valor aprobado o alguna de las opciones que has calculado.
- `fila` Cuota mensual
- `fila` $190.623 *(dato de ejemplo)*
- `fila` Seguros mensuales
- `boton` Salir sin ajustar
- `boton` Actualizar solicitud
- `fila` $12.673 *(dato de ejemplo)*
- `fila` Tasa N.M.V.
- `fila` 1,62% *(dato de ejemplo)*
- `fila` Tasa E.A.
- `fila` 21,27% *(dato de ejemplo)*
- `fila` Comisión FGA
- `fila` $11.995 *(dato de ejemplo)*
- `fila` Valor a desembolsar
- `fila` $4'500.000 *(dato de ejemplo)*
- `fila` Modalidad
- `fila` Libranza
- `alerta` Antes del desembolso, validaremos nuevamente tu solicitud
- `alerta` Aceptar tu crédito no implica un desembolso inmediato. Haremos unas validaciones adicionales; si hay ajustes en las condiciones, te informaremos a través de tu canal de notificaciones.
- `boton` Aceptar crédito
- `pie` Todos los derechos reservados © Colsubsidio 2026

### 11.10 Oferta · Ajustar valor y plazo · Intentos agotados · Opciones (`31:9224`)

Igual a 11.9:
- **+** `opcion` $5'000.000, 24 meses *(dato de ejemplo)*
- **+** `alerta` No es posible realizar más ajustes al valor y al plazo. Puedes seleccionar el valor aprobado o alguna de las opciones que has calculado.
- **+** `opcion` $4'000.000, 30 meses *(dato de ejemplo)*
- **−** Valor aprobado $5'000.000, 24 meses
- **−** Ya no tienes intentos para ajustar el valor y el plazo. Puedes seleccionar nuevamente el valor aprobado o alguna de las opciones que has calculado.

### 11.11 Oferta · Modal Cuota mensual (`31:9283`)

- `encabezado` Solicitud de crédito
- `boton` Abandonar solicitud
- `paso` Paso 2 de 4:
- `paso` Personalización de la solicitud
- ¡Felicidades [User name], este es el valor aprobado para tu solicitud!
- Valor aprobado
- Plazo
- `modal` ¿Qué es la cuota mensual?
- $5'000.000 *(dato de ejemplo)*
- 24 meses *(dato de ejemplo)*
- `modal` Es el valor que pagas cada mes e incluye el pago de tu crédito y los seguros asociados. Ten en cuenta que el valor de la cuota puede variar con el tiempo.
- `boton` Ajustar valor y plazo
- Crédito Mujeres
- `boton` Entendido
- `fila` Cuota mensual
- `fila` $280.534 *(dato de ejemplo)*
- `fila` Seguros mensuales
- `fila` $14.081 *(dato de ejemplo)*
- `fila` Tasa N.M.V.
- `fila` 1,62% *(dato de ejemplo)*
- `fila` Tasa E.A.
- `fila` 21,27% *(dato de ejemplo)*
- `fila` Comisión FGA
- `fila` $13.328 *(dato de ejemplo)*
- `fila` Valor a desembolsar
- `fila` $5'000.000 *(dato de ejemplo)*
- `fila` Modalidad
- `fila` Libranza
- `alerta` Antes del desembolso, validaremos nuevamente tu solicitud
- `alerta` Aceptar tu crédito no implica un desembolso inmediato. Haremos unas validaciones adicionales; si hay ajustes en las condiciones, te informaremos a través de tu canal de notificaciones.
- `boton` Aceptar crédito
- `pie` Todos los derechos reservados © Colsubsidio 2026

### 11.12 Oferta · Modal Seguros de tu crédito (`31:9327`)

Igual a 11.11:
- **+** `modal` Seguros de tu crédito
- **+** `modal` Tu crédito incluye un seguro de vida que paga el saldo de tu deuda en caso de fallecimiento o incapacidad total y permanente. Si eres dependiente, también incluye un seguro de desempleo que cubre tus cuotas hasta por 9 meses. El valor de los seguros puede variar con el tiempo.
- **+** `modal` Conoce más sobre los seguros
- **−** ¿Qué es la cuota mensual?
- **−** Es el valor que pagas cada mes e incluye el pago de tu crédito y los seguros asociados. Ten en cuenta que el valor de la cuota puede variar con el tiempo.

### 11.13 Oferta · Modal Extraprima (`31:9371`)

Igual a 11.12:
- **+** `modal` ¿Qué es la extraprima?
- **+** `modal` Es un valor adicional al costo de tu seguro de vida. Aplica cuando la aseguradora valora de manera especial las condiciones de salud que declaraste. Este valor se incluye en tu cuota mensual.
- **+** `fila` $287.575 *(dato de ejemplo)*
- **+** `fila` Extraprima
- **+** `fila` $7.041 *(dato de ejemplo)*
- **−** Seguros de tu crédito
- **−** Tu crédito incluye un seguro de vida que paga el saldo de tu deuda en caso de fallecimiento o incapacidad total y permanente. Si eres dependiente, también incluye un seguro de desempleo que cubre tus cuotas hasta por 9 meses. El valor de los seguros puede variar con el tiempo.
- **−** Ajustar valor y plazo
- **−** Conoce más sobre los seguros
- **−** $280.534

### 11.14 Oferta · Modal Tasa N.M.V. (`31:9415`)

Igual a 11.13:
- **+** `modal` Tasa nominal mes vencido
- **+** `modal` Es la tasa de interés que se aplica al saldo restante al final de cada mes. La tasa presentada es representativa y varia mes a mes.
- **+** `boton` Ajustar valor y plazo
- **+** `modal` Consultar tasas actualizadas
- **+** `fila` $280.534 *(dato de ejemplo)*
- **−** ¿Qué es la extraprima?
- **−** Es un valor adicional al costo de tu seguro de vida. Aplica cuando la aseguradora valora de manera especial las condiciones de salud que declaraste. Este valor se incluye en tu cuota mensual.
- **−** $287.575
- **−** Extraprima
- **−** $7.041

### 11.15 Oferta · Modal Tasa E.A. (`31:9459`)

Igual a 11.14:
- **+** `modal` Tasa efectiva anual
- **+** `modal` Es el costo total de un crédito expresado como porcentaje anual. La tasa presentada es representativa y varia mes a mes.
- **−** Tasa nominal mes vencido
- **−** Es la tasa de interés que se aplica al saldo restante al final de cada mes. La tasa presentada es representativa y varia mes a mes.

### 11.16 Oferta · Modal Comisión FGA (`31:9503`)

Igual a 11.15:
- **+** `modal` Comisión FGA Fondo de Garantías
- **+** `modal` Es el valor que se cobra por el respaldo del FGA (Fondo de Garantías), que actúa como fiador de tu crédito y facilita su aprobación. Lo pagas mes a mes, como parte de tu cuota mensual.
- **−** Tasa efectiva anual
- **−** Es el costo total de un crédito expresado como porcentaje anual. La tasa presentada es representativa y varia mes a mes.
- **−** Consultar tasas actualizadas

### 11.17 Oferta · Modal Valor a desembolsar (`31:9547`)

Igual a 11.16:
- **+** `modal` ¿Qué es el valor a desembolsar?
- **+** `modal` Es el dinero que te consignaremos en tu cuenta bancaria una vez se apruebe tu solicitud. Este valor no incluye la comisión del FGA (Fondo de Garantías).
- **−** Comisión FGA Fondo de Garantías
- **−** Es el valor que se cobra por el respaldo del FGA (Fondo de Garantías), que actúa como fiador de tu crédito y facilita su aprobación. Lo pagas mes a mes, como parte de tu cuota mensual.

### 11.18 Oferta · Modal Modalidad libranza (`31:9591`)

Igual a 11.17:
- **+** `modal` Modalidad libranza
- **+** `modal` Es el pago de tus cuotas mediante descuento directo de tu salario. Por el convenio de tu empresa con Colsubsidio, tu crédito cuenta con una tasa preferencial.
- **−** ¿Qué es el valor a desembolsar?
- **−** Es el dinero que te consignaremos en tu cuenta bancaria una vez se apruebe tu solicitud. Este valor no incluye la comisión del FGA (Fondo de Garantías).

### 11.19 Oferta · Modal Modalidad no libranza (`31:9635`)

Igual a 11.18:
- **+** `modal` Modalidad no libranza
- **+** `modal` Es el pago de tus cuotas directamente por tu cuenta, a través de los canales habilitados por Colsubsidio. Tú eliges el canal que más te convenga cada mes.
- **+** `fila` No libranza
- **−** Modalidad libranza
- **−** Es el pago de tus cuotas mediante descuento directo de tu salario. Por el convenio de tu empresa con Colsubsidio, tu crédito cuenta con una tasa preferencial.
- **−** Libranza

> **Diferencia con Libre Inversión:** Cambia la última frase. Aquí: «Lo pagas mes a mes, como parte de tu cuota mensual.» En Libre Inversión: «Su valor se suma al monto que solicitaste».

## 12. Información para desembolso (HU 230642)

Rutas del front: `personalizacion-oferta`, `datos-adicionales`.

Encabezados en Figma: Información para desembolso · Libranza · 230642 - [HU] Parte 2 - Personalización de la Oferta - Producto Mujeres Flujo Autogestionado · Información para desembolso · No libranza.

### 12.0 Información para desembolso · Libranza · Inicial (`31:9768`)

- `encabezado` Solicitud de crédito
- `boton` Abandonar solicitud
- `paso` Paso 2 de 4:
- `paso` Personalización de la solicitud
- Información para desembolso
- `campo` Entidad financiera
- `campo` Selecciona una opción
- `campo` Tipo de cuenta
- `campo` Número de cuenta
- `campo` Ingresa número de cuenta
- `campo` Valor a desembolsar
- `campo` $5'000.000 *(dato de ejemplo)*
- `casilla` Declaro que soy titular de la cuenta registrada y autorizo libre, expresa e irrevocablemente a Colsubsidio para consignar en ella, el valor del desembolso del crédito en caso de ser aprobado.
- `boton` Volver
- `boton` Continuar
- `pie` Todos los derechos reservados © Colsubsidio 2026

### 12.1 Información para desembolso · Libranza · Completo (`31:9800`)

Igual a 12.0:
- **+** `campo` Banco Av Villas *(dato de ejemplo)*
- **+** `campo` Ahorros
- **+** `campo` 1111111111 *(dato de ejemplo)*
- **−** Selecciona una opción
- **−** Ingresa número de cuenta

### 12.2 Información para desembolso · No libranza · Inicial (`31:9827`)

Igual a 12.1:
- **+** `campo` Selecciona una opción
- **+** `campo` Ingresa número de cuenta
- **+** ¿Deseas débito automático para pagar tus cuotas mensuales?
- **+** `si/no` Sí
- **+** `si/no` No
- **−** Banco Av Villas
- **−** Ahorros
- **−** 1111111111

### 12.3 Información para desembolso · No libranza · Sin débito automático · Completo (`31:9859`)

Igual a 12.2:
- **+** `campo` Banco Av Villas *(dato de ejemplo)*
- **+** `campo` Ahorros
- **+** `campo` 1111111111 *(dato de ejemplo)*
- **−** Selecciona una opción
- **−** Ingresa número de cuenta

### 12.4 Información para desembolso · Débito automático · Cuenta sin elegir (`31:9891`)

Igual a 12.3:
- **+** `campo` Cuenta para generar débito automático
- **+** `campo` Selecciona una opción

> **Débito automático:** Solo aplica sin libranza: con libranza la cuota se descuenta por nómina. / La pregunta «¿Deseas débito automático…?» empieza sin respuesta. / Con Sí aparece «Cuenta para generar débito automático»: Misma cuenta del desembolso u Otra cuenta bancaria. Con Otra cuenta se piden sus datos y una segunda autorización.

> **Cuándo se habilita Continuar:** Entidad, tipo y número de cuenta completos y la casilla de titularidad marcada. Sin libranza, además, una respuesta a la pregunta del débito. Con Sí, la cuenta elegida y la casilla de autorización del débito marcada; si es otra cuenta, también sus datos.

> **Datos de la cuenta:** La cuenta debe estar a nombre del afiliado (casilla de declaración, obligatoria y sin marcar al inicio). / Tipo de cuenta: Ahorros o Corriente. / Valor a desembolsar: bloqueado, viene de la oferta. / Lista de entidades financieras: por definir.

> **Registro de declaraciones:** Se guarda la marcación de las casillas de declaración para la reportería al final del flujo. / Casillas: titularidad de la cuenta del desembolso (todas las pantallas) y autorización de la otra cuenta para el débito automático (12.7 y 12.8).

### 12.5 Información para desembolso · Débito automático · Desplegable abierto (`31:9924`)

Igual a 12.4:
- **+** `opcion` Misma cuenta del desembolso
- **+** `opcion` Otra cuenta bancaria

### 12.6 Información para desembolso · Débito automático · Misma cuenta · Inicial (`31:9958`)

Igual a 12.5:
- **+** `casilla` Declaro que soy titular de la cuenta registrada y autorizo libre, expresa e irrevocablemente a Colsubsidio para debitar automáticamente de ella, el valor de la cuota mensual del crédito en caso de ser aprobado.
- **+** `alerta` Esta autorización no libera al deudor para que en caso de no generarse el débito de la cuenta, cumpla con el pago de las cuotas en las fechas fijadas en el plan de pagos, haciendo uso de la red dispuesta por Colsubsidio para este fin.
- **−** Selecciona una opción
- **−** Otra cuenta bancaria

### 12.7 Información para desembolso · Débito automático · Misma cuenta · Completo (`31:10807`)

Igual a 12.6.

### 12.8 Información para desembolso · Débito automático · Otra cuenta · Inicial (`31:9993`)

Igual a 12.7:
- **+** `campo` Otra cuenta bancaria
- **+** Ingresa los datos de tu cuenta bancaria, para el débito automático de tus cuotas mensuales:
- **+** `campo` Selecciona una opción
- **+** `campo` Ingresa número de cuenta
- **−** Misma cuenta del desembolso

### 12.9 Información para desembolso · Débito automático · Otra cuenta · Completo (`31:10031`)

Igual a 12.8:
- **+** `campo` Corriente
- **+** `campo` 2222222222 *(dato de ejemplo)*
- **−** Selecciona una opción
- **−** Ingresa número de cuenta

## 13. Formalización (HU 230644)

Rutas del front: `datos-adicionales`, `biometria`, `fin`.

Encabezados en Figma: Formalización · Datos finales · 230644 - [HU] Formalización y Legalización - Producto Mujeres Flujo Autogestionado · Formalización · Libranza · Formalización · No libranza.

### 13.0 Formalización · Datos finales · PEP · Inicial (`31:10094`)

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

### 13.1 Formalización · Datos finales · PEP · Completo (`31:10591`)

Igual a 13.0.

### 13.2 Formalización · Acepta y firma · Libranza · Inicial (`31:10124`)

- `encabezado` Solicitud de crédito
- `boton` Abandonar solicitud
- `paso` Paso 3 de 4:
- `paso` Datos finales
- Acepta y firma las condiciones del crédito
- $5'000.000 *(dato de ejemplo)*
- Valor aprobado
- Plazo
- 24 meses *(dato de ejemplo)*
- Cuota mensual
- $287.575 *(dato de ejemplo)*
- Seguros mensuales
- $14.081 *(dato de ejemplo)*
- Extraprima
- $7.041 *(dato de ejemplo)*
- Tasa N.M.V.
- 1,62% *(dato de ejemplo)*
- Tasa E.A.
- 21,27% *(dato de ejemplo)*
- Comisión FGA
- $13.328 *(dato de ejemplo)*
- Valor a desembolsar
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

### 13.3 Formalización · Acepta y firma · Libranza · Completo (`31:10623`)

Igual a 13.2.

### 13.4 Formalización · Verifica tu identidad · Libranza (`31:10213`)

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

> **Ajuste transversal de texto:** El texto que empieza por «Para verificar tu identidad debes escanear…» se ajusta en todos los flujos, incluido Cupo, en Desktop y Mobile.

### 13.5 Formalización · Verifica tu identidad · Código QR · Libranza (`31:10253`)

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

### 13.6 Formalización · Validación · Cargando · Libranza (`31:10281`)

- `encabezado` Solicitud de crédito
- `cargando` Cargando...

### 13.7 Formalización · Pantalla final · Toast message · Libranza (`31:10285`)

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
- Los seguros de tu crédito y la comisión del FGA están incluidos en la cuota.
- `boton` Carta de aprobación
- Conoce seguros Colsubsidio
- ¿Tienes más preguntas?
- `boton` Ir a centro de ayuda
- `pie` Todos los derechos reservados © Colsubsidio 2026

### 13.8 Formalización · Pantalla final · Libranza (`31:10504`)

Igual a 13.7:
- **−** Tu solicitud finalizó exitosamente.

### 13.9 Formalización · Acepta y firma · No libranza · Inicial (`31:10314`)

- `encabezado` Solicitud de crédito
- `boton` Abandonar solicitud
- `paso` Paso 3 de 4:
- `paso` Datos finales
- Acepta y firma las condiciones del crédito
- $5'000.000 *(dato de ejemplo)*
- Valor aprobado
- Plazo
- 24 meses *(dato de ejemplo)*
- Cuota mensual
- $287.575 *(dato de ejemplo)*
- Seguros mensuales
- $14.081 *(dato de ejemplo)*
- Extraprima
- $7.041 *(dato de ejemplo)*
- Tasa N.M.V.
- 1,62% *(dato de ejemplo)*
- Tasa E.A.
- 21,27% *(dato de ejemplo)*
- Comisión FGA
- $13.328 *(dato de ejemplo)*
- Valor a desembolsar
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

> **Extraprima:** La fila solo aparece si al afiliado se le cargó extraprima.

### 13.10 Formalización · Acepta y firma · No libranza · Completo (`31:10713`)

Igual a 13.9.

### 13.11 Formalización · Verifica tu identidad · No libranza (`31:10403`)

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

### 13.12 Formalización · Verifica tu identidad · Código QR · No libranza (`31:10443`)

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

### 13.13 Formalización · Validación · Cargando · No libranza (`31:10471`)

- `encabezado` Solicitud de crédito
- `cargando` Cargando...

### 13.14 Formalización · Pantalla final · Toast message · No libranza (`31:10475`)

- `encabezado` Solicitud de crédito
- `alerta` Tu solicitud finalizó exitosamente.
- [UserName], pronto recibirás un correo con los pasos a seguir
- En él encontrarás los documentos legales para consultarlos. También haremos unas validaciones adicionales; si hay ajustes en las condiciones, te informaremos a través de tu canal de notificaciones.
- Ten en cuenta
- Si tu afiliación a Colsubsidio no se encuentra activa en el momento del desembolso, este no se realizará.
- Desembolsaremos el dinero a la cuenta bancaria que indicaste.
- Pagarás tus cuotas en los canales habilitados por Colsubsidio.
- Los seguros de tu crédito y la comisión del FGA están incluidos en la cuota.
- `boton` Carta de aprobación
- Conoce seguros Colsubsidio
- ¿Tienes más preguntas?
- `boton` Ir a centro de ayuda
- `pie` Todos los derechos reservados © Colsubsidio 2026

### 13.15 Formalización · Pantalla final · No libranza (`31:10532`)

Igual a 13.14:
- **−** Tu solicitud finalizó exitosamente.

> **Diferencias en el texto:** El texto cambia según la modalidad (libranza o no libranza) y el producto. En Mujeres el cierre suma «y la comisión del FGA».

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

### Contenido Parametrizable (`31:14218`)

- Oct 2026
- Documentación
- Feature 230332 - Mujeres Radicación I (Puntos de entrada, Onboarding, Validaciones de Caja)

### Contenido Parametrizable (`31:14348`)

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

### Contenido Parametrizable (`31:14381`)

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

### Documentación (`31:14420`)

- Ajustes realizados
- Valor a desembolsar: se quitó «girar»; ahora dice «consignaremos en tu cuenta».
- Modal de seguros: se unificó el mensaje en Valor a financiar y en la Oferta, «Seguros de tu crédito».
- Imágenes: Gestión documental y Negada pasaron de hombres a mujeres.
