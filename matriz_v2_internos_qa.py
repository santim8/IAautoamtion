"""Matriz "Validaciones de caja v2.xlsx" contra los servicios INTERNOS de QA.

QA = dev.colsubsidio.com (rama qa). Los internos son los que llama Bizagi:
platform-test-internal.colsubsidio.com/loans/eligibility/internal/...
  SAP     /v1/affiliation-validations   (x-api-key + idCaso)
  ASCARD  /v2/card-validations
  SIIF    /v1/product-validations
Las filas de "Autogestionado" se miden ademas con el externo v2 del front
(platform-test-external, token CIAM generico), que es el que pinta /validaciones.

Por cada fila de la matriz (y los extras de Consumo: Mujeres y retanqueo):
  - llama el servicio con las cedulas candidatas, en orden, hasta que una da
    el codigo esperado (si la data cambio, lo dice: "X ya no sirve, da Y")
  - guarda request y respuesta completas
  - busca en Drupal (/api_creditos/parametros/casuisticas) el mensaje que el
    front muestra para ese codigo (el front elige el texto solo por codigo)

  python matriz_v2_internos_qa.py [--solo consumo|cupo] [--salida DIR]

Deja evidences/matriz-v2-internos_qa_<fecha>_<hora>/ con resultado.json,
reporte.html y reporte.md. Solo lee: no crea casos.
"""
import argparse
import html
import json
import os
import re
import sys
import time
from datetime import datetime

import validaciones_api as va

INT = va.BASE_INT + "/loans/eligibility/internal"
EXT = va.BASE_EXT + "/loans/eligibility/external"
DRUPAL = (va.BASE_EXT + "/loans-cert-admin-solicitud/api_creditos/parametros/casuisticas")
DOC = {"CC": "CO1C", "CE": "CO1E"}
RUTA = {"SAP": "/v1/affiliation-validations", "ASCARD": "/v2/card-validations",
        "SIIF": "/v1/product-validations"}
RUTA_EXT = {"SAP": "/v2/affiliation-validations", "ASCARD": "/v2/card-validations",
            "SIIF": "/v1/product-validations"}

# Codigo "OK" = el flujo sigue. CFA = SIIF pide retanqueo: el front redirige
# al CFA y no pinta mensaje de Drupal.
OK = "OK"

# Cada caso: id, hoja, aplicada (Asistido/Autogestionado), validacion,
# descripcion de negocio, esperado (codigo), regla (texto que debe traer
# reglaErrorValidacion, opcional), servicio, grupo, idProducto, candidatas
# (en orden) y nota.
CASOS = [
    # ---------------- SAP - Afiliaciones - Consumo ------------------------
    dict(id="SAP-C01", hoja="SAP Consumo", aplicada="Asistido y Autogestionado",
         validacion="Afiliado no encontrado", negocio="El usuario no tiene una afiliacion valida",
         esperado="AFFILIATE_STATUS", regla="Usuario no afiliado", servicio="SAP",
         grupo="CONSUMO", idp=1, externo=True, candidatas=["CC:937774"]),
    dict(id="SAP-C02", hoja="SAP Consumo", aplicada="Asistido y Autogestionado",
         validacion="Estado de afiliacion", negocio="La afiliacion debe estar en estado VIGEN",
         esperado="INVALID_USER", regla="vigente", servicio="SAP", grupo="CONSUMO", idp=1,
         externo=True, candidatas=["CC:1023876310", "CE:338886", "CC:80833648"]),
    dict(id="SAP-C03", hoja="SAP Consumo", aplicada="Asistido y Autogestionado",
         validacion="Titularidad", negocio="El documento debe pertenecer al titular y no a un beneficiario",
         esperado="INVALID_USER", regla="beneficiario", servicio="SAP", grupo="CONSUMO", idp=1,
         externo=True, candidatas=["CC:29125192", "CC:1069644601"]),
    dict(id="SAP-C04", hoja="SAP Consumo", aplicada="Asistido y Autogestionado",
         validacion="Rango de edad (18 a 69)", negocio="La edad debe estar entre 18 y 69 anos",
         esperado="AGE_OUT_OF_RANGE", servicio="SAP", grupo="CONSUMO", idp=1, externo=True,
         candidatas=["CC:19246507", "CC:79148716", "CC:41454221"]),
    dict(id="SAP-C05", hoja="SAP Consumo", aplicada="Asistido",
         validacion="Grupo de afiliacion", negocio="El grupo debe tener reglas de negocio configuradas",
         esperado="INVALID_REQUIREMENTS", regla="grupo", servicio="SAP", grupo="CONSUMO", idp=1,
         candidatas=[], nota="Hace falta un afiliado de un grupo sin reglas (ZGCO, ZGFO u otro distinto de ZGRP, ZGRI, ZGRA, ZGRE y ZGEN)."),
    dict(id="SAP-C06", hoja="SAP Consumo", aplicada="Asistido",
         validacion="Antiguedad laboral (dependiente, 2 meses)",
         negocio="La antiguedad laboral del dependiente debe ser de 2 meses minimo",
         esperado="REQUIRED_WORK_TIME_DEP", servicio="SAP", grupo="CONSUMO", idp=1,
         candidatas=["CC:41336668"]),
    dict(id="SAP-C07", hoja="SAP Consumo", aplicada="Asistido",
         validacion="Porcentaje de aporte dependiente (4 %)",
         negocio="El aporte debe corresponder al porcentaje configurado actualmente 4%",
         esperado="INVALID_REQUIREMENTS", regla="Porcentaje de aporte (Dependiente)", servicio="SAP",
         grupo="CONSUMO", idp=1, candidatas=["CC:79152092"]),
    dict(id="SAP-C08a", hoja="SAP Consumo", aplicada="Asistido",
         validacion="Antiguedad de afiliacion: independiente (12 meses)",
         negocio="Independiente: minimo 1 ano de afiliacion",
         esperado="REQUIRED_WORK_TIME_IND", servicio="SAP", grupo="CONSUMO", idp=1,
         candidatas=["CC:79212416", "CC:1053340816"]),
    dict(id="SAP-C08b", hoja="SAP Consumo", aplicada="Asistido",
         validacion="Antiguedad de afiliacion: pensionado (6 meses)",
         negocio="Pensionado: antiguedad de afiliacion mayor a 6 meses",
         esperado="REQUIRED_WORK_TIME_RETIRED", servicio="SAP", grupo="CONSUMO", idp=1,
         candidatas=["CC:1144154258"]),
    dict(id="SAP-C09a", hoja="SAP Consumo", aplicada="Asistido",
         validacion="Porcentaje de aporte no dependiente (2 %): independiente",
         negocio="El aporte debe corresponder al porcentaje configurado actualmente 2%",
         esperado="INVALID_REQUIREMENTS", regla="Independiente, Pensionados o Facultativo",
         tipo_afiliacion="I", servicio="SAP", grupo="CONSUMO", idp=1,
         candidatas=["CC:1032359749", "CC:1010179176"]),
    dict(id="SAP-C09b", hoja="SAP Consumo", aplicada="Asistido",
         validacion="Porcentaje de aporte no dependiente (2 %): pensionado",
         negocio="El aporte debe corresponder al porcentaje configurado actualmente 2%",
         esperado="INVALID_REQUIREMENTS", regla="Independiente, Pensionados o Facultativo",
         tipo_afiliacion="P", servicio="SAP", grupo="CONSUMO", idp=1,
         candidatas=["CC:19431979", "CC:51556734"]),
    dict(id="SAP-C10", hoja="SAP Consumo", aplicada="Asistido y Autogestionado",
         validacion="Estado del empleador (todas VIGEN)",
         negocio="Las empresas del afiliado deben estar en estado VIGEN",
         esperado="INVALID_USER", regla="Estado empresa dependiente", servicio="SAP",
         grupo="CONSUMO", idp=1, externo=True,
         candidatas=["CC:51707847", "CC:28733489", "CC:35468327", "CC:80057089"],
         nota="Dependientes cuya unica empresa no esta VIGEN (RETIR). En Consumo la antiguedad laboral se revisa antes que el empleador y, sin empresa VIGEN, da 0 meses: el interno responde REQUIRED_WORK_TIME_DEP (hallazgo V12). No hay en el pool un dependiente con empresa RADIC y antiguedad suficiente."),
    dict(id="SAP-C11", hoja="SAP Consumo", aplicada="Asistido",
         validacion="Ingresos del dependiente (1 SMMLV)",
         negocio="El salario debe ser igual o superior a un SMMLV",
         esperado="INVALID_REQUIREMENTS_SALARY_DEP", servicio="SAP", grupo="CONSUMO", idp=1,
         candidatas=["CC:1069734918", "CC:52634111", "CC:93129379"]),
    dict(id="SAP-C12", hoja="SAP Consumo", aplicada="Asistido",
         validacion="Ingresos del no dependiente (1 SMMLV)",
         negocio="El salario registrado del independiente o pensionado debe ser igual o superior a un SMMLV",
         esperado="INVALID_REQUIREMENTS_SALARY_IND", servicio="SAP", grupo="CONSUMO", idp=1,
         candidatas=["CC:52152956", "CC:35532371"],
         nota="En el pool (286 cedulas) solo hay una pensionada (P) con ingresos bajo el minimo; no hay un independiente (I). El codigo es el mismo para los dos."),
    dict(id="SAP-C13", hoja="SAP Consumo", aplicada="Asistido y Autogestionado",
         validacion="Camino feliz (control)", negocio="Afiliado que cumple todo",
         esperado=OK, servicio="SAP", grupo="CONSUMO", idp=1, externo=True,
         candidatas=["CC:52335676", "CC:41777418"]),

    # ---------------- Extras de Consumo (no estan en la matriz) -----------
    dict(id="MUJ-01", hoja="Extra Consumo (Mujeres)", aplicada="Asistido y Autogestionado",
         validacion="Mujeres: solicitante hombre", negocio="Credito exclusivo para mujeres (idProducto 72)",
         esperado="INVALID_GENDER_REQUIREMENT_WOMEN", servicio="SAP", grupo="CONSUMO", idp=72,
         externo=True, candidatas=["CC:79885456", "CC:80426317"]),
    dict(id="MUJ-02", hoja="Extra Consumo (Mujeres)", aplicada="Asistido y Autogestionado",
         validacion="Mujeres: maximo de creditos vigentes (3)",
         negocio="Con 3 o mas creditos de Mujeres (657, 699, 710) con saldo no puede pedir otro",
         esperado="MAX_CURRENT_WOMEN_LOANS", servicio="SIIF", grupo="CONSUMO", idp=72,
         externo=True, candidatas=["CC:52839032"]),
    dict(id="RET-01", hoja="Extra Consumo (retanqueo)", aplicada="Asistido y Autogestionado",
         validacion="Libre Inversion con saldo (retanqueo)",
         negocio="Con un credito de Libre Inversion con saldo, el front redirige al CFA",
         esperado="MANDATORY_REFINANCE", servicio="SIIF", grupo="CONSUMO", idp=1, externo=True,
         candidatas=["CC:1122651592", "CC:74188681"]),
    dict(id="RET-02", hoja="Extra Consumo (retanqueo)", aplicada="Asistido y Autogestionado",
         validacion="Compra de Cartera con saldo (retanqueo)",
         negocio="Con una Compra de Cartera con saldo, el front redirige al CFA",
         esperado="MANDATORY_REFINANCE", servicio="SIIF", grupo="CONSUMO", idp=2, externo=True,
         candidatas=["CC:1019055558", "CE:673434"]),

    # ---------------- ASCARD - Consumo -------------------------------------
    # Estados del bolsillo 31 que deben bloquear: K D C Y A J M L Z R B F.
    # Se agregan en tiempo de ejecucion desde ASCARD_ESTADOS.

    # ---------------- SIIF - Obligaciones - Consumo -----------------------
    dict(id="SIIF-C01a", hoja="SIIF Consumo", aplicada="Asistido y Autogestionado",
         validacion="Estado de obligaciones (mora) - Libre Inversion",
         negocio="No debe existir una obligacion vencida, base cero, dudoso recaudo o castigada",
         esperado="INVALID_REQUIREMENTS", regla="mora", servicio="SIIF", grupo="CONSUMO", idp=1,
         externo=True, candidatas=["CC:1069734918", "CC:937774", "CC:1018475123"]),
    dict(id="SIIF-C01b", hoja="SIIF Consumo", aplicada="Asistido y Autogestionado",
         validacion="Estado de obligaciones (mora) - Compra de Cartera",
         negocio="No debe existir una obligacion vencida, base cero, dudoso recaudo o castigada",
         esperado="INVALID_REQUIREMENTS", regla="mora", servicio="SIIF", grupo="CONSUMO", idp=2,
         candidatas=["CC:1069734918", "CC:937774", "CC:1122651592"]),
    dict(id="SIIF-C01c", hoja="SIIF Consumo", aplicada="Asistido y Autogestionado",
         validacion="Estado de obligaciones (mora) - Mujeres",
         negocio="No debe existir una obligacion vencida, base cero, dudoso recaudo o castigada",
         esperado="INVALID_REQUIREMENTS", regla="mora", servicio="SIIF", grupo="CONSUMO", idp=72,
         candidatas=["CC:1069734918", "CC:1122651592"]),
    dict(id="SIIF-C02", hoja="SIIF Consumo", aplicada="Asistido y Autogestionado",
         validacion="Sin obligaciones (SIIF DMB1001, sin registros)",
         negocio="Cuando no hay registros de obligaciones el flujo continua",
         esperado=OK, siif_coderror="DMB1001", servicio="SIIF", grupo="CONSUMO", idp=1,
         candidatas=["CC:41336668", "CC:79152092", "CC:19431979"],
         nota="La columna 'Codigo de sistema' dice INVALID_REQUIREMENTS, pero la descripcion dice que el flujo continua: se mide que pase."),
    dict(id="SIIF-C03", hoja="SIIF Consumo", aplicada="Asistido y Autogestionado",
         validacion="Cliente sin obligaciones registradas (SIIF SBI4629, cliente no existe)",
         negocio="Cuando el cliente no tiene registros reconocidos el flujo continua",
         esperado=OK, siif_coderror="SBI4629", servicio="SIIF", grupo="CONSUMO", idp=1,
         candidatas=["CC:52335676", "CC:35532371"],
         nota="La columna 'Codigo de sistema' dice INVALID_REQUIREMENTS, pero la descripcion dice que el flujo continua: se mide que pase."),
    dict(id="SIIF-C04", hoja="SIIF Consumo", aplicada="Asistido y Autogestionado",
         validacion="Numeral 7.1 (insolvencia, cobro juridico, bloqueo definitivo, moras 30/60/90, alivio)",
         negocio="Validaciones pendientes, 'no incluidas en la estructura actual' (servicio de moras de GyG)",
         esperado="NO_APLICA", servicio="SIIF", grupo="CONSUMO", idp=1, candidatas=[],
         nota="La matriz las marca como pendientes y sin servicio: no se pueden probar."),

    # ---------------- SAP - Afiliacion - Cupo de Credito -------------------
    dict(id="SAP-K01", hoja="SAP Cupo", aplicada="Asistido y Autogestionado",
         validacion="Afiliado no encontrado", negocio="El usuario no tiene una afiliacion valida",
         esperado="AFFILIATE_STATUS", servicio="SAP", grupo="CUPO", candidatas=["CC:937774"]),
    dict(id="SAP-K02", hoja="SAP Cupo", aplicada="Asistido y Autogestionado",
         validacion="Estado de afiliacion", negocio="La afiliacion debe estar en estado VIGEN",
         esperado="AFFILIATE_STATUS", servicio="SAP", grupo="CUPO", candidatas=["CC:1023876310"],
         por_confirmar=True,
         nota="La hoja de Cupo dice AFFILIATE_STATUS; la hoja de Consumo, en su columna 'Codigo de sistema CUPO CREDITO', dice INVALID_USER."),
    dict(id="SAP-K03", hoja="SAP Cupo", aplicada="Asistido y Autogestionado",
         validacion="Titularidad", negocio="El documento debe pertenecer al titular",
         esperado="AFFILIATE_STATUS", servicio="SAP", grupo="CUPO", candidatas=["CC:29125192"],
         por_confirmar=True,
         nota="La hoja de Cupo dice AFFILIATE_STATUS; la hoja de Consumo, en su columna 'Codigo de sistema CUPO CREDITO', dice INVALID_USER."),
    dict(id="SAP-K04", hoja="SAP Cupo", aplicada="Asistido y Autogestionado",
         validacion="Rango de edad (18 a 69)", negocio="La edad debe estar entre 18 y 69 anos",
         esperado="AGE_OUT_OF_RANGE", servicio="SAP", grupo="CUPO", candidatas=["CC:19246507"]),
    dict(id="SAP-K05", hoja="SAP Cupo", aplicada="Asistido",
         validacion="Antiguedad laboral (Cupo no tiene minimo)",
         negocio="Dependiente: 2 meses, con excepcion de Cupo, que no tiene antiguedad laboral minima",
         esperado=OK, servicio="SAP", grupo="CUPO", candidatas=["CC:41336668"],
         nota="Dependiente con 1 mes en la empresa: en Cupo debe pasar."),
    dict(id="SAP-K06", hoja="SAP Cupo", aplicada="Asistido",
         validacion="Porcentaje de aporte dependiente (4 %)", negocio="Aporte del 4 %",
         esperado="INVALID_REQUIREMENTS", regla="Porcentaje de aporte (Dependiente)", servicio="SAP",
         grupo="CUPO", candidatas=["CC:79152092"]),
    dict(id="SAP-K07a", hoja="SAP Cupo", aplicada="Asistido",
         validacion="Antiguedad de afiliacion: independiente (12 meses)",
         negocio="'Se ajusta': independiente, minimo 1 ano de afiliacion para todos los productos",
         esperado="REQUIRED_WORK_TIME_IND", servicio="SAP", grupo="CUPO",
         candidatas=["CC:1053340816"], por_confirmar=True,
         nota="Independiente con 6 meses (en Consumo da REQUIRED_WORK_TIME_IND). Las dos hojas piden el codigo tambien para Cupo; en Cupo el back no valida la antiguedad de afiliacion (parametro de Cupo, inferencia)."),
    dict(id="SAP-K07b", hoja="SAP Cupo", aplicada="Asistido",
         validacion="Antiguedad de afiliacion: pensionado (6 meses)",
         negocio="'Se ajusta': pensionado, mas de 6 meses de afiliacion para todos los productos",
         esperado="REQUIRED_WORK_TIME_IND", servicio="SAP", grupo="CUPO", candidatas=["CC:1144154258"],
         por_confirmar=True,
         nota="Pensionada con menos de 6 meses (en Consumo da RETIRED). La hoja de Cupo pone un solo codigo (IND) para los dos; se acepta tambien RETIRED.",
         alternativos=["REQUIRED_WORK_TIME_RETIRED"]),
    dict(id="SAP-K08", hoja="SAP Cupo", aplicada="Asistido",
         validacion="Porcentaje de aporte no dependiente (2 %)", negocio="Aporte del 2 %",
         esperado="INVALID_REQUIREMENTS", regla="Independiente, Pensionados o Facultativo",
         servicio="SAP", grupo="CUPO", candidatas=["CC:1032359749", "CC:19431979"]),
    dict(id="SAP-K09", hoja="SAP Cupo", aplicada="Asistido y Autogestionado",
         validacion="Estado del empleador (el mas reciente VIGEN o RADIC)",
         negocio="El empleador mas reciente debe estar en estado VIGEN o RADIC para Cupo",
         esperado="INVALID_REQUIREMENTS", servicio="SAP", grupo="CUPO",
         candidatas=["CC:51707847", "CC:28733489"], por_confirmar=True,
         nota="La hoja de Cupo dice INVALID_REQUIREMENTS; la hoja de Consumo, en su columna 'Codigo de sistema CUPO CREDITO', dice INVALID_USER."),
    dict(id="SAP-K10", hoja="SAP Cupo", aplicada="Asistido",
         validacion="Ingresos del dependiente (1 SMMLV)", negocio="Salario igual o superior a 1 SMMLV",
         esperado="INVALID_REQUIREMENTS", regla="Ingresos", servicio="SAP", grupo="CUPO",
         candidatas=["CC:1069734918", "CC:80057089"]),
    dict(id="SAP-K11", hoja="SAP Cupo", aplicada="Asistido",
         validacion="Ingresos del no dependiente (1 SMMLV)", negocio="Salario igual o superior a 1 SMMLV",
         esperado="INVALID_REQUIREMENTS", regla="Ingresos", servicio="SAP", grupo="CUPO",
         candidatas=["CC:52152956"]),

    # ---------------- ASCARD - Tarjetas - Cupo de Credito -----------------
    dict(id="ASC-K01a", hoja="ASCARD Cupo", aplicada="Asistido y Autogestionado",
         validacion="Estado de tarjeta valido: afiliado sin tarjeta",
         negocio="La tarjeta debe estar habilitada para continuar con la solicitud",
         esperado="CARD_STATUS", tarjeta_re=r"^sin tarjeta$", servicio="ASCARD", grupo="CUPO",
         candidatas=["CC:52839032", "CC:1019055558", "CC:53072541"]),
    dict(id="ASC-K01b", hoja="ASCARD Cupo", aplicada="Asistido y Autogestionado",
         validacion="Tipo de tarjeta aceptado: solo tarjeta tipo 1 (subtipo)",
         negocio="La tarjeta debe pertenecer a los tipos permitidos para el producto",
         esperado="CARD_STATUS", tarjeta_re=r"tipo 1, bolsillo", servicio="ASCARD", grupo="CUPO",
         candidatas=["CC:79136758", "CC:35468327"]),
    dict(id="ASC-K02", hoja="ASCARD Cupo", aplicada="Asistido y Autogestionado",
         validacion="Cupo activo (bolsillo 31 en 1 NORMAL)",
         negocio="El afiliado no debe tener un cupo activo en la tarjeta multiservicios",
         esperado="INVALID_REQUIREMENTS", regla="cupo activo", tarjeta_re=r"bolsillo 31 1$",
         servicio="ASCARD", grupo="CUPO", candidatas=["CC:52167144", "CC:1140814422", "CC:51760693"],
         nota="La fila 'Tipo de solicitud' dice que N, S y 1 son incremento (tipoSolicitud 2). En QA el 31 en 1 se rechaza como cupo activo: el flag de aumento esta apagado (inferencia), asi que el incremento no se puede ver."),
    dict(id="ASC-K03", hoja="ASCARD Cupo", aplicada="Asistido y Autogestionado",
         validacion="Tarjeta tipo 6 (amparada)",
         negocio="La tarjeta amparada o de usuario autorizado no es elegible",
         esperado="INVALID_REQUIREMENTS", tarjeta_re=r"tipo [0-9,]*6", servicio="ASCARD", grupo="CUPO",
         candidatas=["CC:1013595547"]),
    dict(id="ASC-K04", hoja="ASCARD Cupo", aplicada="Asistido y Autogestionado",
         validacion="Tipo de solicitud: sin bolsillo 31 = originacion (1)",
         negocio="Sin cupo activo corresponde activacion normal",
         esperado=OK, tipo_solicitud=1, servicio="ASCARD", grupo="CUPO",
         candidatas=["CC:52335676", "CC:80057089"]),
    dict(id="ASC-K05a", hoja="ASCARD Cupo", aplicada="Asistido y Autogestionado",
         validacion="Tipo de solicitud: bolsillo 31 en I = reactivacion (3)",
         negocio="Los estados O, V, I, W corresponden a reactivacion",
         esperado=OK, tipo_solicitud=3, tarjeta_re=r"bolsillo 31 I$", servicio="ASCARD", grupo="CUPO",
         candidatas=["CC:79152092", "CC:79386136"]),
    dict(id="ASC-K05b", hoja="ASCARD Cupo", aplicada="Asistido y Autogestionado",
         validacion="Tipo de solicitud: bolsillo 31 en V = reactivacion (3)",
         negocio="Los estados O, V, I, W corresponden a reactivacion",
         esperado=OK, tipo_solicitud=3, tarjeta_re=r"bolsillo 31 V$", servicio="ASCARD", grupo="CUPO",
         candidatas=["CC:41336668", "CC:80007426"]),

    # ---------------- SIIF - Obligaciones - Cupo de Credito ---------------
    dict(id="SIIF-K01", hoja="SIIF Cupo", aplicada="Asistido y Autogestionado",
         validacion="Estado de obligaciones (mora)",
         negocio="No debe existir una obligacion vencida, base cero, dudoso recaudo o castigada",
         esperado="INVALID_REQUIREMENTS", regla="mora", servicio="SIIF", grupo="CUPO",
         candidatas=["CC:1069734918", "CC:937774"]),
    dict(id="SIIF-K02", hoja="SIIF Cupo", aplicada="Asistido y Autogestionado",
         validacion="Sin obligaciones (SIIF DMB1001, sin registros)",
         negocio="Cuando no hay registros de obligaciones el flujo continua",
         esperado=OK, siif_coderror="DMB1001", servicio="SIIF", grupo="CUPO",
         candidatas=["CC:41336668", "CC:79152092"]),
    dict(id="SIIF-K03", hoja="SIIF Cupo", aplicada="Asistido y Autogestionado",
         validacion="Cliente sin obligaciones registradas (SIIF SBI4629, cliente no existe)",
         negocio="Cuando el cliente no tiene registros reconocidos el flujo continua",
         esperado=OK, siif_coderror="SBI4629", servicio="SIIF", grupo="CUPO",
         candidatas=["CC:52335676", "CC:35532371"]),

    # ---------------- Listas restrictivas (Cupo) --------------------------
    dict(id="LIS-01", hoja="Listas restrictivas", aplicada="Asistido y Autogestionado",
         validacion="Afiliado / empresa en listas restrictivas",
         negocio="El afiliado o la empresa no deben estar en listas restrictivas",
         esperado="NO_APLICA", servicio="-", grupo="CUPO", candidatas=[],
         nota="Eligibility no tiene un servicio interno de listas; Santiago confirmo el 15/10 que esa validacion ya no esta vigente en el flujo."),
]

# ASCARD Consumo: estado del bolsillo 31 -> cedulas candidatas. Bloquean
# K D C Y A J M L Z R B F (INVALID_REQUIREMENTS); lo de la hoja de Cupo que
# "No aplica para consumo" (amparada, cupo activo, tarjeta no activa, X y W)
# debe dejar pasar.
ASCARD_BLOQUEAN = {
    "K": ["CC:19184974"],
    "D": ["CC:19246507"],
    "C": ["CC:79960519"],
    "Y": ["CC:1023944601"],
    "A": ["CC:52634111", "CC:13617086", "CC:79856987"],
    "J": ["CC:11259747", "CC:39553533", "CC:80810798"],
    "M": ["CC:932905500", "CC:41478750", "CC:28733489"],
    "L": [],
    "Z": [],
    "R": ["CC:79584194"],
    "B": ["CC:547911", "CC:52970147"],
    "F": [],
}
# id, validacion, candidatas, regex sobre el detalle de la tarjeta, nota
ASCARD_PASAN = [
    ("ASC-C-SIN31", "Tarjeta sin bolsillo 31 (originacion)", ["CC:52335676", "CC:80057089"],
     r"bolsillo 31 no tiene", "Sin cupo: debe pasar."),
    ("ASC-C-31EN1", "Bolsillo 31 en 1 NORMAL (cupo activo)", ["CC:52167144", "CC:1140814422"],
     r"bolsillo 31 1$", "'Cupo activo: No aplica para consumo': debe pasar."),
    ("ASC-C-31ENI", "Bolsillo 31 en I", ["CC:79152092", "CC:79386136"], r"bolsillo 31 I$",
     "No esta en la lista de estados que bloquean: debe pasar."),
    ("ASC-C-31ENV", "Bolsillo 31 en V", ["CC:41336668", "CC:80007426"], r"bolsillo 31 V$",
     "No esta en la lista de estados que bloquean: debe pasar."),
    ("ASC-C-AMPARADA", "Tarjeta amparada (tipo 6)", ["CC:1013595547"], r"tipo [0-9,]*6",
     "'Tarjeta tipo 6: No aplica para consumo': debe pasar."),
    ("ASC-C-TIPO1", "Solo tarjeta tipo 1 (tipo no aceptado en Cupo)", ["CC:79136758", "CC:35468327"],
     r"tipo 1, bolsillo", "'Tipo de tarjeta aceptado / estado de tarjeta: No aplica para consumo': debe pasar."),
    ("ASC-C-SINTARJETA", "Afiliado sin tarjeta en ASCARD", ["CC:52839032", "CC:53072541"],
     r"^sin tarjeta$", "No hay estado que bloquear: debe pasar (acuerdo del bug 235155)."),
    ("ASC-C-XW", "Bolsillo 31 en X (robada) o W (desafiliado)", [], None,
     "La matriz pide que X y W dejen avanzar. No hay cedula con X ni W en el pool."),
]


def documento(texto):
    m = re.match(r"^(CC|CE)?[:\s]*(\d+)$", texto.strip(), re.I)
    return (m.group(1) or "CC").upper(), m.group(2)


def _utf8(x):
    """validaciones_api._curl lee la salida de curl con la codificacion de
    Windows (cp1252) y el back responde UTF-8: "antigÃ¼edad". Se repara aqui
    sin tocar el helper compartido."""
    if isinstance(x, str):
        try:
            return x.encode("cp1252").decode("utf-8")
        except (UnicodeEncodeError, UnicodeDecodeError):
            return x
    if isinstance(x, list):
        return [_utf8(v) for v in x]
    if isinstance(x, dict):
        return {k: _utf8(v) for k, v in x.items()}
    return x


def llamar(servicio, tipo, numero, grupo, idp, externo=False):
    body = {"documento": {"tipo": DOC[tipo], "numero": numero}, "grupoProducto": grupo}
    if idp is not None:
        body["idProducto"] = idp
    if externo:
        url = EXT + RUTA_EXT[servicio]
    else:
        body["idCaso"] = "564789"
        url = INT + RUTA[servicio]
    status, cuerpo = None, None
    for intento in range(6):
        headers = ({"Authorization": va.token_ciam()} if externo
                   else {"x-api-key": va._secreto("api_key_card_validations")})
        status, cuerpo = va._curl("POST", url, headers=headers, body=body, timeout=60)
        if status in (None, 401, 403, 429, 502, 503, 504):
            time.sleep(2 * (intento + 1))
            continue
        break
    return url, body, status, _utf8(cuerpo)


def resumir(status, cuerpo):
    if not isinstance(cuerpo, dict):
        return {"codigo": "HTTP %s" % status, "estado": "HTTP %s" % status}
    rv = cuerpo.get("resultadoValidacion") or {}
    if not rv:
        err = (cuerpo.get("errores") or [{}])[0]
        return {"codigo": ("HTTP %s %s" % (status, err.get("codigoError", ""))).strip(),
                "estado": "HTTP %s" % status, "regla": err.get("mensajeError")}
    err = rv.get("datosError") or {}
    out = {"estado": rv.get("estado"),
           "codigo": OK if rv.get("estado") == "OK" else (err.get("codigoErrorValidacion") or rv.get("estado")),
           "regla": err.get("reglaErrorValidacion"),
           "descripcion": err.get("descripcionErrorValidacion"),
           "tipoSolicitud": rv.get("tipoSolicitud")}
    da = rv.get("datosAdicionales") or {}
    for k in ("tipoAfiliacion", "salario"):
        if k in da:
            out[k] = da[k]
    if rv.get("validacion") == "SIIF-OBLIGACIONES":
        crudo = str(rv.get("datosSinProcesar") or "")
        out["siif_coderror"] = sorted(set(re.findall(r'"CodError":"([^"]*)"', crudo)))
        out["obligaciones"] = [
            "%s %s saldo %s estado %s" % (m[0], m[1], m[2], m[3]) for m in re.findall(
                r'"CodProducto":(\d+),"DesProducto":"([^"]*)","Saldo":(-?\d+)[^}]*?"Estado":(\d+)', crudo)]
    return out


def ascard_detalle(cuerpo):
    crudo = ""
    if isinstance(cuerpo, dict):
        crudo = str((cuerpo.get("resultadoValidacion") or {}).get("datosSinProcesar") or "")
    b31 = re.findall(r"'bolsillo':\{'codigo':'31','estado':\{'codigo':'([^']*)'", crudo)
    tipos = sorted(set(re.findall(r"'tipo':'(\d+)'", crudo)))
    sin = "'dataTarjeta':'[]'" in crudo
    return ("sin tarjeta" if sin else
            "tarjeta tipo %s, bolsillo 31 %s" % (",".join(tipos) or "?", ",".join(b31) or "no tiene"))


_DRUPAL = {}


def drupal(codigo):
    if not _DRUPAL:
        status, cuerpo = va._curl("GET", DRUPAL, timeout=30)
        for c in (cuerpo if isinstance(cuerpo, list) else []):
            if c.get("code"):
                _DRUPAL.setdefault(c["code"], c)
    c = _DRUPAL.get(codigo)
    if not c:
        return None

    def limpio(t):
        return re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", str(t or "")))).strip()
    return {"id": c.get("id"), "titulo": limpio(c.get("titulo")),
            "descripcion": " ".join(x for x in (limpio(c.get("descripcion")),
                                                limpio(c.get("descripcionDos"))) if x),
            "boton": limpio(c.get("textoBoton")), "link": limpio(c.get("textoLink"))}


def mensaje_front(codigo):
    if codigo == OK:
        return {"titulo": "(sin mensaje: el flujo sigue)", "descripcion": ""}
    if codigo == "MANDATORY_REFINANCE":
        return {"titulo": "(sin mensaje: el front redirige al CFA de retanqueo)", "descripcion": ""}
    return drupal(codigo) or {"titulo": "NO HAY CASUISTICA EN DRUPAL PARA %s" % codigo,
                              "descripcion": "", "falta": True}


def cumple(caso, r):
    esperados = [caso["esperado"]] + caso.get("alternativos", [])
    if r["codigo"] not in esperados:
        return False
    if caso.get("regla") and caso["esperado"] != OK:
        texto = "%s %s" % (r.get("regla") or "", r.get("descripcion") or "")
        if caso["regla"].lower() not in texto.lower():
            return False
    if caso.get("tipo_solicitud") is not None and r.get("tipoSolicitud") != caso["tipo_solicitud"]:
        return False
    if caso.get("siif_coderror") and caso["siif_coderror"] not in (r.get("siif_coderror") or []):
        return False
    if caso.get("tarjeta_re") and not re.search(caso["tarjeta_re"], r.get("tarjeta") or ""):
        return False
    if caso.get("tipo_afiliacion") and r.get("tipoAfiliacion") != caso["tipo_afiliacion"]:
        return False
    return True


def correr(caso, por_servicio):
    out = dict(caso)
    out["intentos"] = []
    if caso["esperado"] == "NO_APLICA":
        out["resultado"] = "NO APLICA"
        return out
    if not caso["candidatas"]:
        out["resultado"] = "SIN DATA"
        out["mensaje"] = mensaje_front(caso["esperado"])
        return out
    for cand in caso["candidatas"]:
        tipo, numero = documento(cand)
        url, body, status, cuerpo = llamar(caso["servicio"], tipo, numero, caso["grupo"], caso.get("idp"))
        r = resumir(status, cuerpo)
        if caso["servicio"] == "ASCARD":
            r["tarjeta"] = ascard_detalle(cuerpo)
        intento = {"cedula": cand, "url": url, "request": body, "http": status,
                   "respuesta": cuerpo, "resumen": r, "cumple": cumple(caso, r)}
        out["intentos"].append(intento)
        if intento["cumple"]:
            break
        time.sleep(0.3)
    bueno = next((i for i in out["intentos"] if i["cumple"]), None)
    if bueno:
        out["resultado"] = "CUMPLE"
    else:
        out["resultado"] = "POR CONFIRMAR" if caso.get("por_confirmar") else "NO CUMPLE"
    usado = bueno or out["intentos"][0]
    out["cedula"] = usado["cedula"]
    out["obtenido"] = usado["resumen"]
    out["mensaje"] = mensaje_front(usado["resumen"]["codigo"])
    if bueno and out["mensaje"].get("falta"):
        out["resultado"] = "CUMPLE (sin mensaje en Drupal)"
    # Autogestionado: misma cedula por el externo v2 (lo que llama el front).
    if caso.get("externo"):
        tipo, numero = documento(usado["cedula"])
        url, body, status, cuerpo = llamar(caso["servicio"], tipo, numero, caso["grupo"],
                                           caso.get("idp"), externo=True)
        r = resumir(status, cuerpo)
        out["externo_v2"] = {"url": url, "request": body, "http": status, "respuesta": cuerpo,
                             "resumen": r, "igual": r["codigo"] == usado["resumen"]["codigo"],
                             "cumple_matriz": r["codigo"] == caso["esperado"],
                             "mensaje": mensaje_front(r["codigo"])}
    return out


def casos_ascard(grupo):
    """ASCARD por estado del bolsillo 31. En Consumo, ademas, lo que la hoja de
    Cupo marca "No aplica para consumo" (debe dejar pasar)."""
    hoja = "ASCARD Consumo" if grupo == "CONSUMO" else "ASCARD Cupo"
    pre = "ASC-C" if grupo == "CONSUMO" else "ASC-K"
    idp = 1 if grupo == "CONSUMO" else None
    casos = []
    for estado, cands in ASCARD_BLOQUEAN.items():
        casos.append(dict(id="%s-%s" % (pre, estado), hoja=hoja, aplicada="Asistido y Autogestionado",
                          validacion="Bolsillo 31 en estado %s" % estado,
                          negocio="Se impide avanzar en los estados K, D, C, Y, A, J, M, L, Z, R, B, F",
                          esperado="INVALID_REQUIREMENTS", tarjeta_re=r"bolsillo 31 %s$" % estado,
                          servicio="ASCARD", grupo=grupo, idp=idp,
                          externo=grupo == "CONSUMO", candidatas=cands,
                          nota=None if cands else "No hay cedula con el bolsillo 31 en %s en el pool." % estado))
    if grupo == "CONSUMO":
        for id_, nombre, cands, patron, nota in ASCARD_PASAN:
            casos.append(dict(id=id_, hoja=hoja, aplicada="Asistido y Autogestionado",
                              validacion=nombre, negocio=nota, esperado=OK, tarjeta_re=patron,
                              servicio="ASCARD", grupo=grupo, idp=idp, externo=True,
                              candidatas=cands, nota=nota))
    return casos


def reporte_html(res, ruta, inicio):
    def e(x):
        return html.escape(str(x if x is not None else ""))
    cuenta = {}
    for r in res:
        cuenta[r["resultado"]] = cuenta.get(r["resultado"], 0) + 1
    filas = []
    hoja_actual = None
    for r in res:
        if r["hoja"] != hoja_actual:
            hoja_actual = r["hoja"]
            filas.append('<tr class="hoja"><td colspan="7">%s</td></tr>' % e(hoja_actual))
        ob = r.get("obtenido") or {}
        detalle = []
        if ob:
            detalle.append("<b>%s</b>" % e(ob.get("codigo")))
            if ob.get("regla"):
                detalle.append("regla: %s" % e(ob.get("regla")))
            if ob.get("descripcion"):
                detalle.append("descripcion: %s" % e(ob.get("descripcion")))
            if ob.get("tarjeta"):
                detalle.append("ASCARD: %s" % e(ob.get("tarjeta")))
            if ob.get("tipoSolicitud") is not None:
                detalle.append("tipoSolicitud: %s" % e(ob.get("tipoSolicitud")))
            if ob.get("tipoAfiliacion"):
                detalle.append("tipoAfiliacion %s, salario %s" % (e(ob.get("tipoAfiliacion")), e(ob.get("salario"))))
            if ob.get("obligaciones"):
                detalle.append("SIIF: %s" % e("; ".join(ob["obligaciones"][:4])))
            elif ob.get("siif_coderror"):
                detalle.append("SIIF CodError: %s" % e(", ".join(ob["siif_coderror"])))
        otros = [i for i in r.get("intentos", []) if not i["cumple"]]
        if otros and r["resultado"].startswith("CUMPLE"):
            detalle.append('<span class="nota">ya no sirven: %s</span>' % e(", ".join(
                "%s (da %s)" % (i["cedula"], i["resumen"]["codigo"]) for i in otros)))
        ext = r.get("externo_v2")
        if ext:
            detalle.append("externo v2 (front, autogestionado): <b>%s</b> %s" % (
                e(ext["resumen"]["codigo"]),
                "igual al interno" if ext["igual"] else
                ('<span class="ok">distinto del interno; cumple la matriz</span>' if ext["cumple_matriz"]
                 else '<span class="mal">distinto del interno</span>')))
        if r.get("nota"):
            detalle.append('<span class="nota">%s</span>' % e(r["nota"]))
        msg = r.get("mensaje") or {}
        texto_msg = ""
        if msg:
            texto_msg = "<b>%s</b><br>%s" % (e(msg.get("titulo")), e(msg.get("descripcion")))
            if msg.get("id"):
                texto_msg += '<br><span class="nota">Drupal %s%s</span>' % (
                    e(msg["id"]), (" &middot; boton: " + e(msg["boton"])) if msg.get("boton") else "")
        clase = {"CUMPLE": "ok", "NO CUMPLE": "mal", "SIN DATA": "sin", "NO APLICA": "na",
                 "POR CONFIRMAR": "sin"}.get(
            r["resultado"], "sin")
        filas.append(
            "<tr><td>%s</td><td>%s<br><span class='nota'>%s &middot; %s</span></td>"
            "<td><code>%s</code></td><td>%s</td><td>%s</td><td>%s</td>"
            "<td class='%s'>%s</td></tr>" % (
                e(r["id"]), e(r["validacion"]), e(r["aplicada"]), e(r["negocio"]),
                e(r["esperado"]), e(r.get("cedula", "")),
                "<br>".join(detalle), texto_msg, clase, e(r["resultado"])))
    resumen = " &middot; ".join("%s: %d" % (e(k), v) for k, v in sorted(cuenta.items()))
    doc = """<!doctype html><html lang="es"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Matriz v2 en QA</title>
<style>
:root{--bg:#fff;--fg:#1d1d1f;--mut:#6b6b70;--line:#e3e3e6;--ok:#1a7f37;--mal:#c62828;--sin:#9a6700;--hoja:#f3f4f6}
@media (prefers-color-scheme:dark){:root{--bg:#141416;--fg:#ececf1;--mut:#a0a0a8;--line:#2c2c31;--ok:#4ac26b;--mal:#ff6b6b;--sin:#e3b341;--hoja:#1f1f23}}
body{background:var(--bg);color:var(--fg);font:14px/1.45 system-ui,Segoe UI,sans-serif;margin:0;padding:16px}
h1{font-size:20px;margin:0 0 4px}.sub{color:var(--mut);margin:0 0 16px}
.tabla{overflow-x:auto}table{border-collapse:collapse;width:100%%;min-width:1100px}
th,td{border-bottom:1px solid var(--line);padding:8px;vertical-align:top;text-align:left}
th{font-size:12px;color:var(--mut);text-transform:uppercase;letter-spacing:.03em}
tr.hoja td{background:var(--hoja);font-weight:600}
.ok{color:var(--ok);font-weight:600}.mal{color:var(--mal);font-weight:600}.sin{color:var(--sin);font-weight:600}.na{color:var(--mut)}
.nota{color:var(--mut);font-size:12px}code{font-size:12px}
</style></head><body>
<h1>Matriz "Validaciones de caja v2" en QA (servicios internos)</h1>
<p class="sub">%s &middot; platform-test-internal (Bizagi) y, en las filas de autogestionado, externo v2 del front &middot; %s</p>
<div class="tabla"><table><thead><tr><th>ID</th><th>Validacion (matriz)</th><th>Esperado</th>
<th>Cedula</th><th>Respuesta del servicio</th><th>Mensaje que ve el usuario (Drupal)</th><th>Resultado</th></tr></thead>
<tbody>%s</tbody></table></div></body></html>""" % (e(inicio), resumen, "\n".join(filas))
    with open(ruta, "w", encoding="utf-8") as f:
        f.write(doc)


def reporte_md(res, ruta, inicio):
    lineas = ["# Matriz v2 en QA (servicios internos), %s" % inicio, "",
              "| ID | Validacion | Esperado | Cedula | Obtenido | Externo v2 | Mensaje (Drupal) | Resultado |",
              "|---|---|---|---|---|---|---|---|"]
    for r in res:
        ob = r.get("obtenido") or {}
        ext = r.get("externo_v2")
        msg = r.get("mensaje") or {}
        lineas.append("| %s | %s | %s | %s | %s %s | %s | %s | %s |" % (
            r["id"], r["validacion"], r["esperado"], r.get("cedula", ""),
            ob.get("codigo", ""), ("(" + (ob.get("regla") or "") + ")") if ob.get("regla") else "",
            (ext["resumen"]["codigo"] if ext else ""), msg.get("titulo", ""), r["resultado"]))
    with open(ruta, "w", encoding="utf-8") as f:
        f.write("\n".join(lineas) + "\n")


def main():
    try:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    except AttributeError:
        pass
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--solo", choices=("consumo", "cupo"))
    ap.add_argument("--salida")
    a = ap.parse_args()
    inicio = datetime.now()
    salida = a.salida or os.path.join(os.path.dirname(os.path.abspath(__file__)), "evidences",
                                      "matriz-v2-internos_qa_%s" % inicio.strftime("%Y-%m-%d_%H%M%S"))
    os.makedirs(salida, exist_ok=True)
    casos = CASOS[:]
    # ASCARD de Consumo va despues de SAP y extras, antes de SIIF; el de Cupo,
    # despues de los casos fijos de ASCARD Cupo.
    pos = next(i for i, c in enumerate(casos) if c["id"].startswith("SIIF-C"))
    casos[pos:pos] = casos_ascard("CONSUMO")
    pos = next(i for i, c in enumerate(casos) if c["id"].startswith("SIIF-K"))
    casos[pos:pos] = casos_ascard("CUPO")
    if a.solo == "consumo":
        casos = [c for c in casos if "Cupo" not in c["hoja"] and "Listas" not in c["hoja"]]
    elif a.solo == "cupo":
        casos = [c for c in casos if "Cupo" in c["hoja"] or "Listas" in c["hoja"]]
    res = []
    for caso in casos:
        r = correr(caso, None)
        res.append(r)
        ob = r.get("obtenido") or {}
        ext = r.get("externo_v2")
        print("%-10s %-11s %-34s esperado %-34s obtuvo %-34s%s %s" % (
            r["id"], r.get("cedula", "-"), r["validacion"][:34], r["esperado"],
            ob.get("codigo", "-"), (" ext=" + ext["resumen"]["codigo"]) if ext else "",
            r["resultado"]), flush=True)
    with open(os.path.join(salida, "resultado.json"), "w", encoding="utf-8") as f:
        json.dump({"inicio": inicio.isoformat(), "casos": res}, f, ensure_ascii=False, indent=1)
    marca = inicio.strftime("%d/%m/%Y %H:%M")
    reporte_html(res, os.path.join(salida, "reporte.html"), marca)
    reporte_md(res, os.path.join(salida, "reporte.md"), marca)
    cuenta = {}
    for r in res:
        cuenta[r["resultado"]] = cuenta.get(r["resultado"], 0) + 1
    print("\n%s" % ", ".join("%s: %d" % kv for kv in sorted(cuenta.items())))
    print("Reporte: %s" % os.path.join(salida, "reporte.html"))


if __name__ == "__main__":
    main()
