"""Genera los casos de Información personal de Consumo (HU 225431, 230639, 231934) en el formato
de importación de Azure que usa el equipo (una fila por caso y una por paso, todo en Step Action).

Uso: python gen_casos.py  -> escribe libre_inversion, mujeres y compra_de_cartera en .csv y .xlsx
Fuentes: Figma en colsubsidio_flow/data/contenido, Drupal CERT, front feat/consumer-loans y lo
medido en QA hasta el 25/11 (hallazgos CON-01 y CON-05).
"""
import csv
import os

AREA = 'Ecosistema Digital Crédito y Seguros'
HEADER = ['ID', 'Work Item Type', 'Title', 'Test Step', 'Step Action', 'Step Expected',
          'Area Path', 'Assigned To', 'State']

PRODUCTOS = {
    'libre_inversion': {
        'nombre': 'Libre Inversión', 'slug': 'libre-inversion', 'u': 'el usuario', 'U': 'El usuario',
        'tipo': 'Crédito de Libre Inversión', 'id': '1', 'ind': 'Independiente', 'pen': 'Pensionado',
        'valor': ('1 SMMLV', '150 SMMLV'), 'plazo_nl': 60, 'plazo_l': 72, 'mujeres': False, 'cc': False,
    },
    'mujeres': {
        'nombre': 'Crédito Mujeres', 'slug': 'mujeres', 'u': 'la usuaria', 'U': 'La usuaria',
        'tipo': 'Crédito Mujeres', 'id': '72', 'ind': 'Independiente', 'pen': 'Pensionada',
        'valor': ('0,5 SMMLV', '3,5 SMMLV'), 'plazo_nl': 36, 'plazo_l': 36, 'mujeres': True, 'cc': False,
    },
    'compra_de_cartera': {
        'nombre': 'Compra de Cartera', 'slug': 'compra-de-cartera', 'u': 'el usuario', 'U': 'El usuario',
        'tipo': 'Compra de cartera', 'id': '2', 'ind': 'Independiente', 'pen': 'Pensionado',
        'valor': ('1 SMMLV', '150 SMMLV'), 'plazo_nl': 60, 'plazo_l': 72, 'mujeres': False, 'cc': True,
    },
}

AMB = '-Ambiente QA (dev.colsubsidio.com) o dev (d2b80) accesible'


def pre(*lineas, estado=None):
    texto = 'Precondiciones:\n' + '\n'.join(f'-{l}' for l in lineas) + f'\n{AMB}'
    if estado:
        texto += f'\nEstado QA: {estado}'
    return texto


def casos(p):
    u, U, cc, muj = p['u'], p['U'], p['cc'], p['mujeres']
    sig_radicacion = 'la pantalla de Obligaciones "¿Dónde tienes tus créditos?"' if cc \
        else 'la pantalla "¿Cuánto necesitas y en cuántas cuotas?"'
    flujo = f'el flujo autogestionado de {p["nombre"]} (/consumo/{p["slug"]}/informacion-personal)'
    out = []

    def tc(titulo, *pasos):
        out.append((titulo, list(pasos)))

    # ---------------- Contacto ----------------
    tc('Autopoblado y confirmación de datos de contacto para ' + ('usuaria' if muj else 'usuario') + ' recurrente',
       pre(f'{U} tiene una solicitud previa (de Cupo o de Consumo) radicada por el ecosistema digital',
           f'{U} inicia una solicitud en {flujo}',
           estado='Sin desarrollo: el formulario solo recuerda lo digitado en la misma sesión; no hay tarea que precargue datos de solicitudes previas [por confirmar con PO]'),
       f'Given {u} ingresa a la pantalla "¿Cómo podemos contactarte?" (encabezado "Paso 1 de 4: Información personal")',
       'When el sistema carga el formulario',
       'Then "Número de celular" y "Correo electrónico" vienen precargados con los datos de la solicitud previa',
       f'And {u} puede actualizarlos, confirma el celular y el correo, elige el canal y pulsa "Continuar"',
       'And avanza a la pantalla "¿Cómo deseas radicar tu solicitud?"')

    tc('Captura de datos de contacto para ' + ('usuaria nueva' if muj else 'usuario nuevo') + ' y conservación al volver',
       pre(f'{U} no tiene solicitudes previas', f'{U} superó validaciones y políticas en {flujo}'),
       f'Given {u} está en "¿Cómo podemos contactarte?" con todos los campos vacíos y sin botón "Volver" (es el primer paso)',
       f'When digita un celular válido de 10 dígitos que empieza por 3, lo repite en "Confirma tu número de celular", digita un correo válido, lo repite en "Confirma tu correo electrónico" y elige un "Canal preferido para notificaciones"',
       'Then se habilita "Continuar"',
       'And al pulsarlo avanza a "¿Cómo deseas radicar tu solicitud?"',
       'And al pulsar "Volver" en la pantalla siguiente regresa a contacto con los datos digitados')

    tc('Bloqueo de avance por campos obligatorios vacíos en contacto',
       pre(f'{U} está en "¿Cómo podemos contactarte?"'),
       f'Given {u} está en "¿Cómo podemos contactarte?"',
       'When deja vacío uno o más campos ("Número de celular", "Confirma tu número de celular", "Correo electrónico", "Confirma tu correo electrónico" o "Canal preferido para notificaciones") y sale del campo',
       'Then el campo muestra "Este campo es obligatorio."',
       'And "Confirma tu número de celular" y "Confirma tu correo electrónico" permanecen deshabilitados mientras el campo principal no sea válido',
       'And el botón "Continuar" permanece deshabilitado')

    tc('Errores de formato y de coincidencia en celular y correo',
       pre(f'{U} está diligenciando "¿Cómo podemos contactarte?"'),
       f'Given {u} está en "¿Cómo podemos contactarte?"',
       'When digita un celular con menos de 10 dígitos o que no empieza por 3',
       'Then se muestra "El número de celular debe tener 10 dígitos." o "El número de celular debe empezar con 3."',
       'When digita un correo sin formato válido (ej.: "correo.com")',
       'Then se muestra "Ingresa un email válido."',
       'When la confirmación no coincide con el dato principal',
       'Then se muestra "El número de celular no coincide. Por favor, reingrésalo." o "El correo electrónico ingresado no coincide. Por favor, reingrésalo."',
       'When intenta pegar un valor en un campo de confirmación',
       'Then no se pega y se muestra "Este campo solo permite ingresar datos manualmente."',
       'And en todos los casos "Continuar" permanece deshabilitado')

    tc('Canal preferido para notificaciones sin la opción WhatsApp',
       pre(f'{U} está en "¿Cómo podemos contactarte?"', estado='Contenido igual a Figma en dev (10/11)'),
       f'Given {u} está en "¿Cómo podemos contactarte?"',
       'When abre la lista "Canal preferido para notificaciones"',
       'Then solo ve "Selecciona una opción", "Mensaje de texto" y "Correo electrónico"',
       'And la opción "WhatsApp" no aparece',
       'And debajo se lee "En este canal recibirás mensajes sobre el estado de tu solicitud"')

    # ---------------- Radicación ----------------
    if not cc:
        tc('Catálogo y obligatoriedad de "Destino del crédito"',
           pre(f'{U} está en "¿Cómo deseas radicar tu solicitud?" (cualquier tipo de vinculación)'),
           f'Given {u} está en "¿Cómo deseas radicar tu solicitud?"',
           'When abre la lista "Destino del crédito"',
           'Then ve únicamente: "Vivienda y Hogar", "Movilidad y Vehículos", "Educación y Desarrollo", "Salud y Bienestar", "Consumo, Viajes y Ocio" y "Emprendimiento e Inversión"',
           'When no elige ninguna opción',
           'Then "Continuar" permanece deshabilitado y el campo indica "Este campo es obligatorio."')

    tipo = f'"Tipo de solicitud" = "{p["tipo"]}" (no editable)'
    destino = '' if cc else ', elige un "Destino del crédito"'
    sin_destino = ' y no se muestra "Destino del crédito"' if cc else ''
    est_tipo = 'Figma dice "Crédito de Libre Inversión"; el front muestra "Crédito Libre Inversión" (dev 10/11)' if p['slug'] == 'libre-inversion' else None
    check = '/request/check (datosAdicionales) devuelve'

    tc('Dependiente con 2 o más empresas y al menos una con convenio: solo se listan las de convenio y modalidad Libranza',
       pre(f'SAP identifica a {u} como Dependiente con 2 o más empresas vigentes y SIIC10 confirma convenio de libranza en al menos una',
           f'{check} modalidad LIBRANZA y en "empresas" solo las que tienen convenio', estado=est_tipo),
       f'Given {u} ingresa a "¿Cómo deseas radicar tu solicitud?"',
       f'Then ve {tipo}{sin_destino}',
       'And "Empresa para demostrar tus ingresos salariales" es una lista con únicamente las empresas que trae /request/check (las que no tienen convenio no aparecen)',
       'And "Modalidad del crédito" = "Libranza" (no editable)',
       'And se muestra la alerta "Modalidad libranza: Tus cuotas se descontarán directamente de tu salario y podrás acceder a tasas preferenciales."',
       'And no hay redirección al CFA',
       f'When elige su empresa{destino} y pulsa "Continuar"',
       f'Then avanza a {sig_radicacion}')

    tc('Dependiente con 1 empresa con convenio: empresa precargada y modalidad Libranza',
       pre(f'SAP identifica a {u} como Dependiente con 1 sola empresa vigente con convenio de libranza activo en SIIC10',
           f'{check} modalidad LIBRANZA y una empresa'),
       f'Given {u} ingresa a "¿Cómo deseas radicar tu solicitud?"',
       f'Then ve {tipo}{sin_destino}',
       'And "Empresa para demostrar tus ingresos salariales" muestra el nombre de su empresa en solo lectura',
       'And "Modalidad del crédito" = "Libranza" (no editable) con la alerta "Modalidad libranza"',
       'And no hay redirección al CFA',
       f'When {"pulsa" if cc else "elige un destino y pulsa"} "Continuar"',
       f'Then avanza a {sig_radicacion}')

    tc('Dependiente con 2 o más empresas sin convenio: lista completa y modalidad No libranza',
       pre(f'SAP identifica a {u} como Dependiente con 2 o más empresas vigentes, ninguna con convenio en SIIC10',
           f'{check} modalidad NO LIBRANZA y todas las empresas vigentes',
           estado='El E5 de la HU pide nombre y NIT de cada empresa; el front y el Figma muestran solo el nombre [por confirmar con PO]'),
       f'Given {u} ingresa a "¿Cómo deseas radicar tu solicitud?"',
       f'Then ve {tipo}{sin_destino}',
       'And "Empresa para demostrar tus ingresos salariales" lista todas sus empresas vigentes',
       'And "Modalidad del crédito" = "No libranza" (no editable)',
       'And se muestra la alerta "Modalidad no libranza: Realizarás el pago de tus cuotas a través de los canales habilitados por Colsubsidio."',
       f'When elige una empresa{destino} y pulsa "Continuar"',
       f'Then avanza a {sig_radicacion}')

    tc('Dependiente con 1 empresa sin convenio: empresa precargada y modalidad No libranza',
       pre(f'SAP identifica a {u} como Dependiente con 1 sola empresa vigente sin convenio',
           f'{check} modalidad NO LIBRANZA y una empresa'),
       f'Given {u} ingresa a "¿Cómo deseas radicar tu solicitud?"',
       f'Then ve {tipo}{sin_destino}, la empresa en solo lectura y "Modalidad del crédito" = "No libranza" con su alerta',
       f'When {"pulsa" if cc else "elige un destino y pulsa"} "Continuar"',
       f'Then avanza a {sig_radicacion}')

    for vinc in (p['ind'], p['pen']):
        tc(f'{vinc}: sin campo de empresa y modalidad No libranza',
           pre(f'SAP identifica a {u} como {vinc}', f'{check} tipoAfiliacion {"I" if vinc == p["ind"] else "P"} y modalidad NO LIBRANZA',
               estado='El E1 de la HU pide mostrar la condición como empresa; el Figma (6.10/6.8) y el front ocultan el campo: se sigue el Figma'),
           f'Given {u} ingresa a "¿Cómo deseas radicar tu solicitud?"',
           f'Then ve {tipo}{sin_destino}',
           'And no se muestra "Empresa para demostrar tus ingresos salariales" ni NIT',
           'And "Modalidad del crédito" = "No libranza" (no editable) con la alerta "Modalidad no libranza"',
           f'When {"pulsa" if cc else "elige un destino y pulsa"} "Continuar"',
           f'Then avanza a {sig_radicacion}')

    tc('Dependiente sin empresas en /request/check',
       pre(f'SAP identifica a {u} como Dependiente', f'{check} "empresas" vacío',
           estado='IP-09: el front oculta el campo y deja avanzar; el back responde 400 al final (empresa obligatoria para D) [por confirmar con PO el mensaje]'),
       f'Given {u} ingresa a "¿Cómo deseas radicar tu solicitud?"',
       'When no hay empresas para mostrar',
       'Then el sistema no permite continuar y muestra un mensaje funcional (no avanza hasta el envío final para fallar)')

    # ---------------- Obligaciones (CC) ----------------
    if cc:
        est_ent = 'QA 24/11: debt-consolidation-entities responde 500/400 y la pantalla muestra "Cód. error 500"; dev 200'
        tc('Carga inicial de "¿Dónde tienes tus créditos?"',
           pre('El usuario completó la radicación', estado=est_ent),
           'Given el usuario avanza a Obligaciones',
           'Then ve el título "¿Dónde tienes tus créditos?" y "Agrega los datos de los créditos que quieres incluir en tu compra de cartera."',
           'And la alerta "No se permiten compras parciales ni la compra de créditos con personas naturales."',
           'And "Crédito 1" abierto sin "Eliminar crédito" y "Total compra de cartera" en $0',
           'And "Continuar" deshabilitado')

        tc('Registro de un crédito: NIT automático y total en línea',
           pre('El usuario está en Obligaciones con "Crédito 1" abierto',
               estado='Front en dev sin "Últimos 4 dígitos del número de tu crédito" (Figma 6.9) y con la ayuda del saldo "Máximo $…" que el Figma no tiene'),
           'Given el usuario está en "Crédito 1"',
           'When abre "Entidad donde tienes tu crédito"',
           'Then ve solo entidades habilitadas para compra de cartera (estado Actualizado), en orden alfabético, con la ayuda "Solo encontrarás entidades autorizadas para compra de cartera con Colsubsidio."',
           'When elige una entidad',
           'Then "NIT" se llena con el NIT de esa entidad y no es editable',
           'When ingresa "Saldo actual de tu crédito" (ayuda "Es el valor total que te falta por pagar"), los "Últimos 4 dígitos del número de tu crédito", responde "¿Pagas este crédito con descuento por nómina?" (Sí/No) y elige "Motivo inicial del crédito"',
           'Then "Total compra de cartera" muestra el saldo con formato $X\'XXX.XXX y se habilita "Continuar"')

        tc('Cambio de entidad reemplaza el NIT',
           pre('El usuario eligió una entidad en un crédito'),
           'Given el NIT de la entidad elegida está visible',
           'When cambia la entidad por otra',
           'Then el NIT se reemplaza por el de la nueva entidad sin edición manual')

        tc('Últimos 4 dígitos incompletos',
           pre('El usuario está registrando un crédito', estado='Campo del Figma 6.13 no implementado en el front [por confirmar]'),
           'When digita menos de 4 dígitos en "Últimos 4 dígitos del número de tu crédito"',
           'Then se muestra "Ingresa los 4 dígitos del número de tu crédito." y "Continuar" queda deshabilitado')

        tc('Saldo vacío o en cero bloquea el avance',
           pre('El usuario está registrando un crédito'),
           'When deja "Saldo actual de tu crédito" vacío o en $0 (en un crédito abierto o colapsado)',
           'Then se muestra "Ingresa un valor mayor a $0." (o "Este campo es obligatorio.") y "Continuar" queda deshabilitado')

        tc('Adición de créditos hasta el máximo de 15',
           pre('El usuario completó "Crédito 1"'),
           'When pulsa "Agregar crédito" repetidamente',
           'Then se agregan "Crédito 2", "Crédito 3"… abiertos y los anteriores se colapsan',
           'And al llegar a "Crédito 15" el botón "Agregar crédito" queda deshabilitado')

        tc('Visibilidad de "Eliminar crédito" según la cantidad de créditos',
           pre('El usuario está en Obligaciones'),
           'When solo existe "Crédito 1"',
           'Then "Eliminar crédito" no aparece',
           'When agrega "Crédito 2"',
           'Then "Eliminar crédito" aparece en todos los créditos (también en "Crédito 1")')

        tc('Renumeración al eliminar un crédito',
           pre('El usuario tiene "Crédito 1" y "Crédito 2"'),
           'When elimina "Crédito 1"',
           'Then el antiguo "Crédito 2" pasa a llamarse "Crédito 1", sin "Eliminar crédito"',
           'And "Total compra de cartera" se recalcula')

        tc('Alerta por total superior al monto máximo',
           pre('El usuario registra créditos', '/request/check trae parametrosCalculo.valorMaximo',
               estado='Figma: la alerta dice [150 SMMLV] y la nota 7.0 dice máximo 15 SMMLV [por confirmar con PO]; Drupal trae el texto con "[150 SMMLV]" literal'),
           'When la suma de saldos supera el máximo',
           'Then se muestra la alerta "El saldo total de tus créditos supera el monto permitido" / "El monto máximo para compra de cartera es [máximo]. Ajusta tu solicitud para continuar." con el valor en pesos',
           'And "Continuar" queda deshabilitado',
           'And el campo de saldo no muestra error propio (no tiene mínimo ni máximo)')

        tc('La alerta desaparece al corregir el total',
           pre('Se muestra la alerta de monto máximo'),
           'When el usuario reduce o elimina saldos hasta quedar igual o por debajo del máximo',
           'Then la alerta desaparece y se habilita "Continuar"',
           'And al continuar avanza a "¿Cuánto necesitas y en cuántas cuotas?"')

        tc('Error del servicio de entidades',
           pre('debt-consolidation-entities no responde o responde error', estado=est_ent),
           'When el usuario llega a Obligaciones',
           'Then ve la pantalla de error con reintento (no una lista ficticia)',
           'When pulsa el botón de reintento y el servicio ya responde',
           'Then carga la pantalla de Obligaciones')

        tc('Volver conserva los créditos registrados',
           pre('El usuario registró 2 créditos y avanzó a la simulación'),
           'When pulsa "Volver"',
           'Then regresa a Obligaciones con los 2 créditos, sus NIT y el total')

    # ---------------- Simulación ----------------
    vmin, vmax = p['valor']
    est_lim = {
        'libre-inversion': 'QA 25/11: ayudas y rango salen de parametrosCalculo ($1M–$150M, 6–60 meses) (CON-05)',
        'mujeres': 'QA 25/11: el rango sale $500.000–$3.500.000 y no 0,5–3,5 SMMLV como pide el Figma (CON-05)',
        'compra-de-cartera': 'QA 25/11: quota-simulation de Compra de Cartera responde 500 con cualquier plazo (CON-05)',
    }[p['slug']]

    if cc:
        tc('Valor solicitado precargado con el total y no editable',
           pre('El usuario completó Obligaciones con un total válido'),
           'Given el usuario avanza a "¿Cuánto necesitas y en cuántas cuotas?"',
           'Then "Valor solicitado" muestra exactamente el "Total compra de cartera" y no es editable',
           'And la ayuda dice "Corresponde al valor total de los créditos."',
           'And "Plazo para pagar (meses)" muestra la ayuda "Mínimo [6 meses] - Máximo [72 meses]" (con libranza) o "Máximo [60 meses]" (sin libranza)')
    else:
        tc('Ayudas de rango del valor y el plazo',
           pre(f'{U} está en "¿Cuánto necesitas y en cuántas cuotas?"', '/request/check trae parametrosCalculo', estado=est_lim),
           f'Given {u} ve "Valor solicitado" y "Plazo para pagar (meses)"',
           f'Then la ayuda del valor dice "Mínimo [{vmin}] - Máximo [{vmax}]" expresado en pesos con apóstrofe para millones y punto para miles',
           f'And la ayuda del plazo dice "Mínimo [6 meses] - Máximo [{p["plazo_l"] if muj else "60 o 72"} meses]"' + ('' if muj else ' según la modalidad'))

    tc('Habilitación del botón "Calcular crédito"',
       pre(f'{U} está en la simulación'),
       f'Given {u} ve el formulario sin calcular',
       'When ' + ('el plazo está vacío o fuera de rango' if cc else 'el valor o el plazo están vacíos o fuera de rango'),
       'Then "Calcular crédito" está deshabilitado',
       'When ingresa datos válidos y calcula',
       'Then el botón vuelve a quedar deshabilitado mientras no cambie ' + ('el plazo' if cc else 'el valor o el plazo'),
       'And se habilita solo al modificar ' + ('el plazo' if cc else 'alguno de los dos'))

    tc('Estado de carga "Calculando…"',
       pre(f'{U} ingresó datos válidos'),
       'When pulsa "Calcular crédito"',
       'Then el botón cambia a "Calculando…" con ícono de carga y no admite nuevos clics',
       'And el lector de pantalla anuncia el estado de carga')

    if muj:
        tc('Resultado del cálculo de Mujeres: cuota con FGA mensual',
           pre('La usuaria ingresó un valor entre 0,5 y 3,5 SMMLV y un plazo entre 6 y 36 meses'),
           'When calcula y termina la carga',
           'Then se muestra "Cuota mensual aproximada + FGA:" y "Tasa N.M.V. desde:" (en %)',
           'And no se muestra "Valor solicitado + FGA:"',
           'And la cuota incluye la cuota financiera, el Seguro de vida (cargo 110), el Seguro de asistencias (cargo 113, $1.000) y el FGA mensual (cargo 114: 0,26656 % del valor inicial, fijo, sin sumar IVA adicional)',
           'And el FGA no se suma al valor solicitado',
           'And se muestra la alerta "El valor solicitado y el plazo para pagar, pueden cambiar en el proceso de aprobación." y la casilla de aceptación')
    else:
        tc('Resultado del cálculo: valor con FGA, cuota y tasa',
           pre(f'{U} ingresó datos válidos', estado=est_lim if cc else 'QA 25/11: CON-01 corregido (ya no muestra $NaN)'),
           'When calcula y termina la carga',
           'Then se muestra "Valor solicitado + FGA:" = valor × 1,0238 (FGA 2 % + IVA, cargo 118, una sola vez)',
           'And "Cuota mensual aproximada:" (sin "+ FGA") y "Tasa N.M.V. desde:" (en %)',
           'And la tasa es la menor entre la de portafolio (modalidad y categoría) y la de la empresa',
           'And se muestra la alerta "El valor solicitado y el plazo para pagar, pueden cambiar en el proceso de aprobación." y la casilla de aceptación')

    vida = 'cargo 110' if muj else 'cargo 107'
    desem = 'cargo 101' if muj else 'cargo 58'
    tc('Seguro de desempleo incluido para dependientes',
       pre(f'{U} es Dependiente'),
       'When calcula el crédito',
       f'Then la cuota mostrada coincide con: cuota financiera + Seguro de vida ({vida}) + Seguro de desempleo ({desem}, 3 % de la cuota financiera)' + (' + FGA mensual + asistencias' if muj else ''),
       'And se verifica recalculando con la tasa y el plazo mostrados (simulador v12)')

    tc(f'Seguro de desempleo excluido para {p["ind"].lower()}s y {p["pen"].lower()}s',
       pre(f'{U} es {p["ind"]} o {p["pen"]}'),
       'When calcula el crédito',
       f'Then la cuota no incluye el Seguro de desempleo ({desem}): solo cuota financiera + Seguro de vida ({vida})' + (' + FGA mensual + asistencias' if muj else ''))

    if not cc:
        tc('Valor fuera del rango permitido',
           pre(f'{U} está en la simulación', estado=est_lim),
           f'When ingresa un valor menor a {vmin} o mayor a {vmax}' + ('' if muj else ' (o mayor a 15 veces su ingreso, que ya viene en el máximo de parametrosCalculo) [por confirmar con PO qué ingreso usa]'),
           'Then el campo se marca en rojo con "Ingresa un valor dentro del rango establecido"',
           'And "Calcular crédito" y "Continuar" quedan deshabilitados')

    plazo_txt = ('menor a 6 o mayor a 36 meses' if muj else
                 'menor a 6 meses, o mayor a 72 meses con Libranza o a 60 meses sin libranza')
    tc('Plazo fuera del rango permitido',
       pre(f'{U} está en la simulación', 'Se conoce la modalidad del caso',
           estado='QA 25/11: Compra de Cartera sin libranza permite 72 meses (CON-05)' if cc else None),
       f'When ingresa un plazo {plazo_txt}',
       'Then el campo se marca en rojo con "Ingresa un valor dentro del rango establecido"',
       'And no puede calcular ni continuar')

    tc('Casilla de aceptación obligatoria y recálculo al cambiar datos',
       pre('La cuota ya fue calculada'),
       'When la casilla "He leído y entiendo el cobro de FGA Fondo de Garantías y los seguros asociados al crédito." está desmarcada',
       'Then "Continuar" está deshabilitado',
       'When cambia ' + ('el plazo' if cc else 'el valor o el plazo') + ' después de calcular',
       'Then se oculta el resultado, se desmarca la casilla y debe volver a calcular')

    tc('Alerta de reintento cuando el cálculo falla o tarda',
       pre('El servicio quota-simulation falla o tarda más de 30 segundos',
           estado='QA 25/11: la alerta 7.7 ya se muestra (CON-01 corregido); Drupal tenía la descripción cortada ("…te recomendamos regresa")'),
       'When pulsa "Calcular crédito"',
       'Then se muestra la alerta amarilla "Volvamos a calcular tu crédito" / "Tardamos más de lo esperado en calcular las condiciones de tu crédito. Intenta de nuevo la consulta; si no funciona, te recomendamos regresar luego para continuar con tu solicitud."',
       'And no se muestran valores ($NaN ni vacíos)',
       'And "Calcular crédito" queda habilitado para reintentar')

    fga_txt = ('Lo pagas mes a mes, como parte de tu cuota mensual.' if muj
               else 'Su valor se suma al monto que solicitaste.')
    cuota_txt = ('El valor de la cuota mensual aproximada incluye los seguros asociados y el servicio de fianza que respalda tu crédito.'
                 if muj else 'El valor de la cuota mensual aproximada incluye los seguros asociados al crédito.')
    modales = ['"¿Qué es el FGA?": "El FGA Fondo de Garantías respalda tu crédito como fiador y facilita su aprobación. ' + fga_txt + '"',
               '"Seguros de tu crédito": "Tu crédito incluye un seguro de vida que paga el saldo de tu deuda en caso de fallecimiento o incapacidad total y permanente. Si eres dependiente, también incluye un seguro de desempleo que cubre tus cuotas hasta por 9 meses. El valor de los seguros puede variar con el tiempo." y el enlace "Conoce más sobre los seguros"',
               '"¿Qué incluye tu cuota?": "' + cuota_txt + '"',
               '"¿Qué es la tasa N.M.V.?": "La tasa N.M.V. (nominal mes vencido) es el interés aplicado al saldo restante al final de cada mes."']
    if not muj:
        modales.insert(2, '"¿Qué es el Valor solicitado con FGA?": "Al valor solicitado se le suma el servicio de fianza para respaldar tu crédito."')
    enlaces = ('"Cuota mensual aproximada + FGA", "Tasa N.M.V. desde", "FGA Fondo de Garantías" y "seguros asociados al crédito"' if muj
               else '"Valor solicitado + FGA", "Cuota mensual aproximada", "Tasa N.M.V. desde", "FGA Fondo de Garantías" y "seguros asociados al crédito"')
    tc('Modales informativos de la simulación',
       pre('La cuota ya fue calculada',
           estado='Drupal CERT tenía "Seguros asociados al crédito" con desempleo "hasta por 6 meses" y para todos; Figma pide "Seguros de tu crédito", 9 meses y desempleo solo si es dependiente' + ('; en mobile el modal de cuota mostró el texto de Libre Inversión (10/11)' if muj else '')),
       f'When pulsa cada enlace: {enlaces}',
       'Then se abre el modal correspondiente con botón "Entendido":\n' + '\n'.join(f'- {m}' for m in modales),
       'And pulsar los enlaces de la casilla abre el modal sin marcarla',
       'And el foco queda dentro del modal y al cerrarlo (Entendido o X) vuelve al enlace que lo abrió')

    tc('Avance a ingresos con cálculo vigente y casilla marcada',
       pre('La simulación se calculó y la casilla está marcada'),
       'When pulsa "Continuar"',
       'Then avanza a "¿Cuáles son tus ingresos mensuales?"',
       'And al pulsar "Volver" en ingresos regresa con el valor, el plazo, el resultado y la casilla conservados')

    # ---------------- Ingresos y envío ----------------
    tc('Formulario de ingresos según el tipo de vinculación',
       pre(f'{U} llegó a "¿Cuáles son tus ingresos mensuales?" desde la simulación'),
       f'When {u} es Dependiente',
       'Then ve "Salario básico mensual", "Ingresos adicionales en tu trabajo" (Opcional, "Ej.: Comisiones, bonos, etc.") y "¿Tienes ingresos adicionales por otras actividades?" Sí/No',
       f'When es {p["ind"]} (o facultativo)',
       'Then ve el formulario de independiente (Ingreso, Actividad principal y Origen específico del ingreso obligatorios)',
       f'When es {p["pen"]}',
       'Then ve "Ingreso mensual por pensión" como único obligatorio',
       'And en los tres casos "Continuar" solo se habilita con los obligatorios diligenciados')

    tc('Ingresos adicionales: Sí muestra la alerta y los campos',
       pre(f'{U} está en ingresos'),
       'When responde "Sí" a "¿Tienes ingresos adicionales por otras actividades?"',
       'Then aparece la alerta "Ten a la mano los documentos de soporte" / "Durante esta solicitud, algunos documentos de soporte serían necesarios para demostrar tus ingresos adicionales."',
       'And los campos "Ingresos mensuales adicionales", "Tipo de actividad" y "Origen específico del ingreso", todos obligatorios',
       'When responde "No"',
       'Then puede continuar sin esos campos')

    oblig = ('obligaciones con identificacionEntidad, saldoActualCredito, esCreditoLibranza y motivoInicialCredito, sin destino, y valorSolicitado = suma de saldos'
             if cc else 'destinoCredito, sin obligaciones')
    tc('Envío consolidado de la información personal',
       pre(f'{U} completó todos los pasos'),
       'When pulsa "Continuar" en ingresos',
       f'Then el front envía un único request-data con idProducto {p["id"]}, contacto, datos financieros y datosSolicitudConsumo: empresa (NIT, solo para Dependiente), valorSolicitado, plazoSolicitado, aceptacionPreCalculo = true y {oblig}',
       'And responde 202 y pasa a personalización de la oferta ("Estamos revisando tu solicitud")',
       'And en Bizagi el caso guarda la empresa, el valor, el plazo' + (' y las obligaciones' if cc else ' y el destino'))

    tc('Rechazo del back cuando el envío no cumple las reglas de Consumo',
       pre('Se envía request-data por API (Bruno) con datos inválidos'),
       'When se envía empresa para un Independiente/Pensionado, o sin empresa para un Dependiente',
       'Then responde 400',
       'When ' + ('se envía destino, ninguna obligación o un valor distinto a la suma de saldos' if cc else 'se envía sin destino o con obligaciones'),
       'Then responde 400',
       'When aceptacionPreCalculo es false',
       'Then responde 400')

    tc('Oferta en firme salta el paso de ingresos',
       pre(f'{U} tiene una campaña de {p["nombre"]} en firme (gestionDocumental 2)',
           estado='Por medir: el request-data de Consumo no manda codigoCampana; confirmar que el back no exige ingresos'),
       'When continúa desde la simulación',
       'Then no se muestra "¿Cuáles son tus ingresos mensuales?" y se envía el request-data',
       'And el back responde 202')

    # ---------------- Navegación ----------------
    pasos = 'contacto, radicación, obligaciones, simulación e ingresos' if cc else 'contacto, radicación, simulación e ingresos'
    tc('Encabezado, Volver y Abandonar solicitud',
       pre(f'{U} recorre {pasos}'),
       'Then cada pantalla muestra "Solicitud de crédito", "Paso 1 de 4: Información personal" y "Abandonar solicitud"',
       'And todas menos contacto tienen "Volver", que regresa al paso anterior con los datos conservados',
       'When pulsa "Abandonar solicitud"',
       'Then se abre el modal de cancelación')

    tc('Recarga (F5) y retoma en información personal',
       pre(f'{U} tiene un caso de {p["nombre"]} en REQUEST_DATA'),
       'When recarga la página en radicación o vuelve a iniciar sesión',
       f'Then /product/1/request/check con idProducto {p["id"]} retoma el caso en información personal',
       'And radicación muestra de nuevo empresas, modalidad y tipo de solicitud (no vacíos)',
       'And no se mezcla con un caso de Cupo abierto de la misma cédula')
    return out


def filas(p):
    out = [HEADER]
    for i, (titulo, pasos) in enumerate(casos(p), 1):
        out.append(['', 'Test Case', f'TC{i:03d} - {titulo}', '', '', '', AREA, '', 'Design'])
        for n, paso in enumerate(pasos, 1):
            out.append(['', '', '', n, paso, '', '', '', ''])
    return out


def escribir(nombre, p, carpeta):
    """Escribe el .csv (importación de Azure) y el .xlsx con las mismas filas."""
    from openpyxl import Workbook
    from openpyxl.styles import Alignment, Font

    datos = filas(p)
    ruta_csv = os.path.join(carpeta, f'{nombre}.csv')
    with open(ruta_csv, 'w', encoding='utf-8-sig', newline='') as f:
        csv.writer(f, quoting=csv.QUOTE_MINIMAL).writerows(datos)

    wb = Workbook()
    ws = wb.active
    ws.title = 'Test Cases'
    for fila in datos:
        ws.append(fila)
    for celda in ws[1]:
        celda.font = Font(bold=True)
    for col, ancho in zip('ABCDEFGHI', (6, 14, 70, 9, 110, 20, 34, 14, 10)):
        ws.column_dimensions[col].width = ancho
    for fila in ws.iter_rows(min_row=2):
        for celda in fila:
            celda.alignment = Alignment(wrap_text=True, vertical='top')
    ruta_xlsx = os.path.join(carpeta, f'{nombre}.xlsx')
    wb.save(ruta_xlsx)
    return ruta_csv, ruta_xlsx, len(casos(p))


if __name__ == '__main__':
    carpeta = os.path.dirname(os.path.abspath(__file__))
    for nombre, p in PRODUCTOS.items():
        print(*escribir(nombre, p, carpeta))
