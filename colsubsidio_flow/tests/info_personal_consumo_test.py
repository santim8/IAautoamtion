"""Ejecuta los casos de Información personal de Consumo en el ambiente real (HU 225431,
230639, 231934) y deja evidencia por caso.

Recorre el E2E de --slug hasta personalizacion-oferta (crea el caso en Bizagi y lo
cancela al cerrar, como limites-consumo). En cada pantalla de informacion-personal,
antes de que el llenador del E2E la complete, corre las comprobaciones de los casos
de `casos_prueba/info_personal_consumo/gen_casos.py` (mismos números de TC), toma
tcNNN_*.png y escribe casos.json y casos.md en la carpeta de evidencia.

  python -m colsubsidio_flow info-personal-consumo --documento CC:1123533538 --slug libre-inversion --ambiente cert --rapido --headless --espera 1500
"""
import contextlib
import importlib.util
import json
import math
import os
import re
import time

from ..core import reporte as log
from . import e2e_test as e2e
from . import hasta_politicas_test as hp
from . import limites_consumo_test as limites
from . import mock_limites_consumo_test as sonda

NOMBRE = "Casos de Información personal de Consumo"
TEST_ID = "info-personal-consumo"
AUTORES = "Santiago Correa"
CATEGORIAS = ("E2E",)
DATA_PROVIDER = "e2e"
URL = e2e.URL
MANEJA_HASTA_LOGIN = True
MANEJA_DEJAR_ABIERTO = True

RAIZ = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
GEN = os.path.join(RAIZ, "casos_prueba", "info_personal_consumo", "gen_casos.py")
PRODUCTO_GEN = {"libre-inversion": "libre_inversion", "mujeres": "mujeres",
                "compra-de-cartera": "compra_de_cartera"}

PASA, FALLA, BLOQ, NOEJ = "PASA", "FALLA", "BLOQUEADO", "NO EJECUTADO"

# Tipo de vinculación de las cédulas de la data de Consumo (validada el 17-18/11): SAP de
# validaciones dice I también para pensionados, y /request/check no se ve desde el navegador.
PERFILES = {
    "35532371": "P", "2944013": "P", "51850731": "P", "19353949": "P", "20621925": "P", "41676768": "P",
    "41546878": "P", "79286505": "P", "3181716": "P", "41793135": "P",
    "52493445": "F", "80123947": "F", "52859844": "F", "41683039": "F", "55115401": "F", "1090398747": "F",
    "1020811869": "F", "79880970": "F", "1069872061": "I", "52043425": "I",
}

# clave del resultado -> patrón del título del TC en gen_casos.py
TITULOS = [
    ("contacto_precarga", r"Autopoblado"), ("contacto_nuevo", r"Captura de datos de contacto"),
    ("contacto_vacios", r"campos obligatorios vac"), ("contacto_formato", r"Errores de formato"),
    ("contacto_canal", r"WhatsApp"), ("destino", r"Destino del cr"),
    ("rad_d_multi_lib", r"al menos una con convenio"), ("rad_d_uno_lib", r"1 empresa con convenio"),
    ("rad_d_multi_nolib", r"2 o m[aá]s empresas sin convenio"),
    ("rad_d_uno_nolib", r"1 empresa sin convenio"), ("rad_ind", r"^Independiente"),
    ("rad_pen", r"^Pensionad"), ("rad_d_sin", r"sin empresas en"),
    ("obl_inicial", r"Carga inicial"), ("obl_registro", r"Registro de un cr"),
    ("obl_cambio_nit", r"Cambio de entidad"), ("obl_4dig", r"[UÚ]ltimos 4 d"),
    ("obl_saldo0", r"Saldo vac"), ("obl_max15", r"m[aá]ximo de 15"),
    ("obl_eliminar", r"Visibilidad de"), ("obl_renum", r"Renumeraci"),
    ("obl_alerta", r"Alerta por total"), ("obl_alerta_quita", r"La alerta desaparece"),
    ("obl_error_serv", r"Error del servicio de entidades"), ("obl_volver", r"conserva los cr"),
    ("sim_ayudas", r"Ayudas de rango|Valor solicitado precargado"),
    ("sim_calcular", r"Habilitaci[oó]n del bot"), ("sim_calculando", r"Calculando"),
    ("sim_resultado", r"Resultado del c[aá]lculo"), ("sim_desempleo_d", r"incluido para dependientes"),
    ("sim_desempleo_ip", r"excluido para"), ("sim_valor_rango", r"Valor fuera del rango"),
    ("sim_plazo_rango", r"Plazo fuera del rango"), ("sim_casilla", r"Casilla de aceptaci"),
    ("sim_error", r"Alerta de reintento"), ("sim_modales", r"Modales informativos"),
    ("sim_avance", r"Avance a ingresos"), ("ing_form", r"Formulario de ingresos"),
    ("ing_adic", r"Ingresos adicionales"), ("envio", r"Env[ií]o consolidado"),
    ("rechazo400", r"Rechazo del back"), ("firme", r"Oferta en firme"),
    ("nav", r"Encabezado, Volver"), ("retoma", r"Recarga \(F5\)"),
]

T_CONTACTO = re.compile(r"C[oó]mo podemos contactarte", re.I)
T_RADICACION = re.compile(r"C[oó]mo deseas radicar tu solicitud", re.I)
T_OBLIGACIONES = re.compile(r"D[oó]nde tienes tus cr[eé]ditos", re.I)
T_SIMULADOR = sonda.SIMULADOR
T_INGRESOS = re.compile(r"Cu[aá]les son tus ingresos mensuales", re.I)
VOLVER = re.compile(r"^\s*Volver\s*$")
CONTINUAR = re.compile(r"^\s*Continuar\s*$")
ALERTA_7_7 = ("Tardamos más de lo esperado en calcular las condiciones de tu crédito. Intenta de "
              "nuevo la consulta; si no funciona, te recomendamos regresar luego para continuar con "
              "tu solicitud.")
MODAL_FIGMA = {
    "fga": r"¿Qué es el FGA\?",
    "seguros": r"Seguros de tu crédito",
    "valor_fga": r"¿Qué es el Valor solicitado con FGA\?",
    "cuota": r"¿Qué incluye tu cuota\?",
    "nmv": r"¿Qué es la tasa N\.M\.V\.\?",
}


def necesita_clave(opciones):
    return e2e.necesita_clave(opciones)


def url_inicial(opciones):
    return e2e.url_inicial(opciones)


# -- registro de resultados
class Registro:
    def __init__(self, slug):
        self.slug, self.res, self.fotos, self.n = slug, {}, {}, 0
        self.carpeta = None

    def foto(self, page, clave, nombre):
        self.n += 1
        archivo = "tc_%02d_%s_%s.png" % (self.n, clave, re.sub(r"[^a-z0-9]+", "_", nombre.lower())[:40])
        try:
            page.screenshot(path=os.path.join(self.carpeta, archivo), full_page=True)
            self.fotos.setdefault(clave, []).append(archivo)
        except Exception as e:
            log.warning("No se pudo tomar %s: %s" % (archivo, e))
        return archivo

    def poner(self, clave, estado, obtenido):
        previo = self.res.get(clave)
        # una falla no se pisa con un pasa posterior
        if previo and previo["estado"] == FALLA and estado == PASA:
            previo["obtenido"] += " | " + obtenido
            return
        self.res[clave] = {"estado": estado, "obtenido": obtenido}
        nivel = {PASA: log.pass_, FALLA: log.fail}.get(estado, log.warning)
        nivel("[%s] %s: %s" % (estado, clave, obtenido[:400]))

    def comprobar(self, clave, condiciones, obtenido):
        """condiciones: [(ok, descripcion)]"""
        malas = [d for ok, d in condiciones if not ok]
        self.poner(clave, FALLA if malas else PASA,
                   (("No cumple: " + "; ".join(malas) + ". ") if malas else "") + obtenido)


REG = {"r": None}


def R():
    return REG["r"]


# -- utilidades de página
def texto(driver):
    return hp.texto_pantalla(driver)


def boton(page, patron):
    loc = page.locator("button:visible", has_text=patron)
    return loc.first if loc.count() else None


def habilitado(btn):
    try:
        return bool(btn) and btn.is_enabled()
    except Exception:
        return False


def continuar(page):
    b, _ = e2e.boton_avanzar(page)
    return b


def campos(page):
    try:
        return sonda.campos(page)
    except Exception:
        return []


def campo(page, patron):
    return sonda.campo(page, patron)


def escribir(page, patron, valor):
    i, _ = campo(page, patron)
    if i is None:
        return False
    loc = page.locator('[data-sonda="%d"]' % i)
    try:
        if loc.is_disabled():
            return False
        loc.fill(str(valor), timeout=5000)
    except Exception:
        loc.evaluate(e2e.JS_VALOR_NATIVO, str(valor))
    loc.press("Tab")
    page.wait_for_timeout(400)
    return True


def opciones_combo(page, patron):
    """Abre el combobox cuya etiqueta cumple el patrón y devuelve sus opciones (cierra con Escape)."""
    for lista in page.locator("[role=combobox]").all():
        try:
            if not lista.is_visible():
                continue
            etiqueta = lista.evaluate(e2e.JS_ETIQUETA_CAMPO) or ""
            if not re.search(patron, etiqueta, re.I):
                continue
            lista.click(timeout=5000)
            page.locator("[role=option]").first.wait_for(timeout=8000)
            ops = [o.replace("​", "").strip() for o in page.locator("[role=option]").all_inner_texts()]
            return lista, ops
        except Exception:
            page.keyboard.press("Escape")
    return None, None


def elegir_opcion(page, patron, indice=0):
    lista, ops = opciones_combo(page, patron)
    if lista is None:
        return None
    reales = page.locator("[role=option]:not([aria-disabled=true])").filter(
        has_not_text=re.compile(r"Selecciona"))
    try:
        op = reales.nth(indice)
        t = op.inner_text().replace("​", "").strip()
        op.click(timeout=5000)
        page.wait_for_timeout(400)
        return t
    except Exception:
        page.keyboard.press("Escape")
        return None


def cerrar_combo(page):
    if page.locator("[role=option]:visible").count():
        page.keyboard.press("Escape")
        page.wait_for_timeout(200)


def modal(page):
    m = page.locator("[role='dialog']:visible")
    return m.last if m.count() else None


def cerrar_modal(page):
    m = modal(page)
    if not m:
        return
    b = m.locator("button", has_text=re.compile(r"Entendido|Continuar con|Seguir|Volver|No,", re.I))
    try:
        if b.count():
            b.first.click(timeout=3000)
        else:
            page.keyboard.press("Escape")
    except Exception:
        page.keyboard.press("Escape")
    page.wait_for_timeout(500)


def cabecera(driver, clave_pantalla):
    t = texto(driver)
    return [("Paso 1 de 4" in t, "encabezado 'Paso 1 de 4' (%s)" % clave_pantalla),
            ("Información personal" in t, "'Información personal' en el encabezado (%s)" % clave_pantalla),
            ("Abandonar solicitud" in t, "'Abandonar solicitud' (%s)" % clave_pantalla)]


def datos_check(obs, page=None):
    """Lo que trajo /request/check. Lo llama el middleware (servidor), así que el
    navegador no lo ve: se lee de las cookies que arma (consumerRequestData,
    userAffiliationType, loanCalculationParams) y, si faltan, del SAP de validaciones."""
    out = sonda.datos_check(obs)
    da = dict(out.get("datosAdicionales") or {})
    cookies = {}
    if page is not None:
        try:
            cookies = {c["name"]: c["value"] for c in page.context.cookies()}
        except Exception:
            pass
    import urllib.parse

    def cookie_json(nombre):
        v = cookies.get(nombre)
        if not v:
            return None
        try:
            return json.loads(urllib.parse.unquote(v))
        except Exception:
            return None

    crd = cookie_json("consumerRequestData") or {}
    if crd.get("empresas") is not None:
        da["empresas"] = crd.get("empresas")
    if crd.get("modalidad"):
        out["modalidad"] = crd["modalidad"]
    tipo = cookies.get("userAffiliationType") or da.get("tipoAfiliacion") or e2e.afiliacion_sap(obs)
    da["tipoAfiliacion"] = tipo
    pc = cookie_json("loanCalculationParams")
    if pc:
        out["parametrosCalculo"] = pc
    out["datosAdicionales"] = da
    out["cookies"] = sorted(cookies)
    return out


def limites_de_ayuda(ayuda):
    """(min, max) en números a partir de «Mínimo $1.000.000 - Máximo $150.000.000» o «Mínimo 6 meses - Máximo 60 meses»."""
    m = re.search(r"M[ií]nimo\s*\$?\s*([\d.’']+).*M[aá]ximo\s*\$?\s*([\d.’']+)", ayuda or "")
    if not m:
        return None, None
    return tuple(int(re.sub(r"\D", "", g)) for g in m.groups())


# -- pantallas
def probar_contacto(driver, obs, estado):
    page, r = driver.page, R()
    r.foto(page, "contacto", "inicial")
    lista = campos(page)
    cel = next((c for c in lista if re.search(r"^N[uú]mero de celular", c["etiqueta"])), None)
    mail = next((c for c in lista if re.search(r"^Correo electr", c["etiqueta"])), None)
    vacios = bool(cel) and not cel["valor"] and bool(mail) and not mail["valor"]
    r.poner("contacto_precarga", FALLA if vacios else PASA,
            "Al entrar: celular «%s», correo «%s» (la cédula ya tuvo solicitudes)."
            % (cel and cel["valor"], mail and mail["valor"]))
    # canal
    _, ops = opciones_combo(page, r"Canal preferido")
    cerrar_combo(page)
    r.foto(page, "contacto_canal", "opciones")
    reales = [o for o in (ops or []) if not re.search(r"Selecciona", o)]
    r.comprobar("contacto_canal", [
        (ops is not None, "se abre la lista de canal"),
        (not any(re.search("whatsapp", o, re.I) for o in reales), "sin WhatsApp"),
        (sorted(reales) == sorted(["Mensaje de texto", "Correo electrónico"]), "opciones exactas"),
        ("En este canal recibirás mensajes sobre el estado de tu solicitud" in texto(driver), "ayuda del canal"),
    ], "Opciones: %s" % ops)
    # vacíos
    conf = [c for c in campos(page) if re.search(r"^Confirma", c["etiqueta"])]
    cont = continuar(page)
    i, _ = campo(page, r"^N[uú]mero de celular")
    if i is not None:
        loc = page.locator('[data-sonda="%d"]' % i)
        loc.click()
        loc.press("Tab")
        page.wait_for_timeout(400)
        _, celc = campo(page, r"^N[uú]mero de celular")
        if "obligatorio" not in (celc or {}).get("ayuda", ""):
            # el formulario valida al cambiar: se escribe y se borra
            loc.fill("3")
            loc.fill("")
            loc.press("Tab")
            page.wait_for_timeout(400)
    _, celc = campo(page, r"^N[uú]mero de celular")
    r.foto(page, "contacto_vacios", "obligatorio")
    r.comprobar("contacto_vacios", [
        (not habilitado(cont), "Continuar deshabilitado con campos vacíos"),
        (all(c["deshabilitado"] for c in conf) and len(conf) == 2, "confirmaciones deshabilitadas"),
        ("Este campo es obligatorio." in (celc or {}).get("ayuda", ""), "mensaje 'Este campo es obligatorio.'"),
    ], "Confirmaciones: %s; ayuda del celular «%s»" % ([(c["etiqueta"], c["deshabilitado"]) for c in conf],
                                                        (celc or {}).get("ayuda")))
    # formatos
    obt, conds = [], []

    def ayuda_de(patron, valor):
        escribir(page, patron, valor)
        _, c = campo(page, patron)
        a = (c or {}).get("ayuda") or ""
        obt.append("%s=%s → «%s»" % (patron.strip("^"), valor, a))
        return a

    conds.append(("10 dígitos" in ayuda_de(r"^N[uú]mero de celular", "300123"), "celular corto"))
    conds.append(("empezar con 3" in ayuda_de(r"^N[uú]mero de celular", "4001234567"), "celular sin 3"))
    conds.append(("email válido" in ayuda_de(r"^Correo electr", "correo.com"), "correo sin @"))
    escribir(page, r"^N[uú]mero de celular", "3001234567")
    conds.append(("no coincide" in ayuda_de(r"^Confirma tu n", "3001234568"), "celular no coincide"))
    escribir(page, r"^Correo electr", "qa.consumo@example.com")
    conds.append(("no coincide" in ayuda_de(r"^Confirma tu correo", "qa.otro@example.com"), "correo no coincide"))
    i, _ = campo(page, r"^Confirma tu n")
    if i is not None:
        loc = page.locator('[data-sonda="%d"]' % i)
        loc.fill("")
        loc.evaluate("""el => { el.focus(); const dt = new DataTransfer();
            dt.setData('text/plain', '3001234567');
            el.dispatchEvent(new ClipboardEvent('paste', {clipboardData: dt, bubbles: true, cancelable: true})); }""")
        page.wait_for_timeout(400)
        _, c = campo(page, r"^Confirma tu n")
        obt.append("pegar → valor «%s», «%s»" % ((c or {}).get("valor"), (c or {}).get("ayuda")))
        conds.append(("manualmente" in (c or {}).get("ayuda", "") and not (c or {}).get("valor"), "bloqueo de pegado"))
    conds.append((not habilitado(continuar(page)), "Continuar deshabilitado con errores"))
    r.foto(page, "contacto_formato", "errores")
    r.comprobar("contacto_formato", conds, "; ".join(obt))
    # deja todo vacío para que lo llene el E2E
    for patron in (r"^Confirma tu correo", r"^Correo electr", r"^Confirma tu n", r"^N[uú]mero de celular"):
        escribir(page, patron, "")
    estado.setdefault("ip", {})["cabecera_contacto"] = cabecera(driver, "contacto")
    estado["ip"]["contacto_sin_volver"] = not boton(page, VOLVER)


def perfil_radicacion(check, slug):
    da = check.get("datosAdicionales") or {}
    tipo = da.get("tipoAfiliacion")
    emp = da.get("empresas") or []
    mod = re.sub(r"[\s_-]+", "_", str(check.get("modalidad") or "").upper())
    if tipo in ("I", "F"):
        return "rad_ind"
    if tipo == "P":
        return "rad_pen"
    if not emp:
        return "rad_d_sin"
    lib = mod == "LIBRANZA"
    return ("rad_d_multi_lib" if lib else "rad_d_multi_nolib") if len(emp) > 1 else \
        ("rad_d_uno_lib" if lib else "rad_d_uno_nolib")


def probar_radicacion(driver, obs, estado, p):
    page, r = driver.page, R()
    hp.esperar(driver, obs, 1.5)
    r.foto(page, "radicacion", "inicial")
    check = datos_check(obs, page)
    clave = perfil_radicacion(check, p["slug"])
    da = check.get("datosAdicionales") or {}
    empresas = [e.get("nombreEmpresa") for e in (da.get("empresas") or [])]
    t = texto(driver)
    lista = campos(page)
    tipo = next((c for c in lista if re.search(r"Tipo de solicitud", c["etiqueta"])), None)
    mod = next((c for c in lista if re.search(r"Modalidad del cr", c["etiqueta"])), None)
    emp_lect = next((c for c in lista if re.search(r"Empresa para demostrar", c["etiqueta"])), None)
    _, ops_emp = opciones_combo(page, r"Empresa para demostrar")
    cerrar_combo(page)
    hay_empresa = bool(emp_lect) or ops_emp is not None
    if not da.get("empresas") and hay_empresa:
        # sin la cookie: las empresas que muestra la pantalla
        nombres = [o for o in (ops_emp or []) if not re.search(r"Selecciona", o)] or [emp_lect["valor"]]
        empresas = nombres
        da["empresas"] = [{"nombreEmpresa": n} for n in nombres]
        da["tipoAfiliacion"] = da.get("tipoAfiliacion") or "D"
        clave = perfil_radicacion(dict(check, datosAdicionales=da), p["slug"])
    modalidad = check.get("modalidad") or (mod and mod["valor"]) or ""
    estado.setdefault("ip", {})["modalidad"] = modalidad
    if p.get("perfil") == "P" and clave == "rad_ind":
        clave = "rad_pen"
    lib = re.search(r"^LIBRANZA$", re.sub(r"[\s_-]+", "_", str(modalidad).upper()))
    if clave == "rad_d_sin" and not hay_empresa and da.get("tipoAfiliacion") in (None, "I"):
        # SAP de validaciones dice I también para pensionados: sin empresa = independiente o pensionado
        clave = "rad_ind" if p.get("perfil") != "P" else "rad_pen"
    alerta = ("Modalidad libranza" in t and "Tus cuotas se descontarán directamente de tu salario" in t) if lib \
        else ("Modalidad no libranza" in t and "canales habilitados por Colsubsidio" in t)
    conds = [
        (tipo and tipo["valor"] == p["tipo"], "Tipo de solicitud «%s» (Figma: «%s»)" % (tipo and tipo["valor"], p["tipo"])),
        (mod and mod["valor"] == ("Libranza" if lib else "No libranza"), "Modalidad no editable acorde a /request/check"),
        (mod and (mod["soloLectura"] or mod["deshabilitado"]), "Modalidad en solo lectura"),
        (alerta, "alerta de la modalidad con su texto"),
        ("credito-de-consumo.php" not in page.content(), "sin enlace/redirección al CFA"),
    ]
    if p["cc"]:
        conds.append(("Destino del crédito" not in t, "Compra de Cartera sin 'Destino del crédito'"))
    if clave in ("rad_ind", "rad_pen"):
        conds.append((not hay_empresa, "sin campo de empresa"))
    elif clave in ("rad_d_multi_lib", "rad_d_multi_nolib"):
        reales = [o for o in (ops_emp or []) if not re.search(r"Selecciona", o)]
        conds.append((sorted(reales) == sorted(empresas), "lista de empresas = /request/check"))
    elif clave in ("rad_d_uno_lib", "rad_d_uno_nolib"):
        conds.append((emp_lect and emp_lect["valor"] == (empresas or [""])[0] and emp_lect["soloLectura"],
                      "empresa en solo lectura"))
    r.foto(page, clave, "perfil")
    r.comprobar(clave, conds, "request/check: tipoAfiliacion %s, modalidad %s, empresas %s. Pantalla: tipo «%s», "
                "modalidad «%s», empresa %s; opciones de empresa %s (sin NIT visible: %s)"
                % (da.get("tipoAfiliacion"), check.get("modalidad"), empresas, tipo and tipo["valor"],
                   mod and mod["valor"], emp_lect and emp_lect["valor"], ops_emp,
                   not any(re.search(r"\d{6,}", o or "") for o in (ops_emp or []))))
    # destino
    if not p["cc"]:
        if ops_emp is not None:
            elegir_opcion(page, r"Empresa para demostrar")
        _, ops = opciones_combo(page, r"Destino del cr")
        r.foto(page, "destino", "opciones")
        cerrar_combo(page)
        reales = [o for o in (ops or []) if not re.search(r"Selecciona", o)]
        esperadas = ["Vivienda y Hogar", "Movilidad y Vehículos", "Educación y Desarrollo", "Salud y Bienestar",
                     "Consumo, Viajes y Ocio", "Emprendimiento e Inversión"]
        r.comprobar("destino", [(reales == esperadas, "6 opciones del catálogo"),
                                (not habilitado(continuar(page)), "Continuar deshabilitado sin destino")],
                    "Opciones: %s" % reales)
    # Volver -> contacto conserva
    vb = boton(page, VOLVER)
    if vb:
        vb.click()
        hp.esperar(driver, obs, 2)
        lista = campos(page)
        valores = {c["etiqueta"]: c["valor"] for c in lista}
        r.foto(page, "contacto_nuevo", "volver_conserva")
        ok = T_CONTACTO.search(texto(driver)) and any(v == "3001234567" for v in valores.values())
        r.comprobar("contacto_nuevo", [
            (estado.get("ip", {}).get("contacto_sin_volver"), "contacto sin botón Volver"),
            (bool(ok), "Volver regresa a contacto con los datos digitados"),
        ], "Tras Volver: %s" % valores)
        cb = continuar(page)
        if habilitado(cb):
            cb.click()
            hp.esperar(driver, obs, 2)
    # F5
    if T_RADICACION.search(texto(driver)):
        page.reload()
        hp.esperar(driver, obs, 4)
        t2 = texto(driver)
        lista = campos(page)
        tipo2 = next((c for c in lista if re.search(r"Tipo de solicitud", c["etiqueta"])), None)
        mod2 = next((c for c in lista if re.search(r"Modalidad del cr", c["etiqueta"])), None)
        r.foto(page, "retoma", "f5_radicacion")
        r.comprobar("retoma", [
            (bool(T_RADICACION.search(t2) or T_CONTACTO.search(t2)), "sigue en información personal"),
            (bool(tipo2 and tipo2["valor"]) and bool(mod2 and mod2["valor"]), "tipo y modalidad no vacíos tras F5"),
            ("Cód. error" not in t2, "sin pantalla de error"),
        ], "Tras F5: pantalla «%s», tipo «%s», modalidad «%s»"
           % (e2e.corto(t2, 120), tipo2 and tipo2["valor"], mod2 and mod2["valor"]))
    estado["ip"]["cabecera_radicacion"] = cabecera(driver, "radicación")


def probar_obligaciones(driver, obs, estado):
    page, r = driver.page, R()
    hp.esperar(driver, obs, 2)
    t = texto(driver)
    r.foto(page, "obl_inicial", "inicial")
    if "Cód. error" in t or "Lo sentimos" in t:
        ent = [x for p_ in obs.pasos for x in p_["requests"] if "debt-consolidation" in x["url"]]
        detalle = "; ".join("%s %s" % (x.get("status") or x.get("fallo"), e2e.corto(x.get("response_body"), 160))
                            for x in ent[-2:])
        r.poner("obl_error_serv", PASA, "Con el servicio caído se ve la pantalla de error: %s" % detalle)
        for k in ("obl_inicial", "obl_registro", "obl_cambio_nit", "obl_4dig", "obl_saldo0", "obl_max15",
                  "obl_eliminar", "obl_renum", "obl_alerta", "obl_alerta_quita", "obl_volver"):
            r.poner(k, BLOQ, "debt-consolidation-entities no responde: %s" % detalle)
        return False
    r.poner("obl_error_serv", NOEJ, "El servicio respondió bien en esta corrida")
    r.comprobar("obl_inicial", [
        ("Agrega los datos de los créditos que quieres incluir en tu compra de cartera." in t, "subtítulo completo"),
        ("No se permiten compras parciales ni la compra de créditos con personas naturales." in t, "alerta"),
        ("Crédito 1" in t and "Eliminar crédito" not in t, "Crédito 1 sin Eliminar"),
        (re.search(r"Total compra de cartera\s*\$\s*0", t) is not None, "total en $0"),
        (not habilitado(continuar(page)), "Continuar deshabilitado"),
    ], e2e.corto(t, 500))
    _, ops = opciones_combo(page, r"Entidad donde tienes")
    r.foto(page, "obl_registro", "entidades")
    cerrar_combo(page)
    reales = [o for o in (ops or []) if not re.search(r"Selecciona", o)]
    e1 = elegir_opcion(page, r"Entidad donde tienes", 0)
    _, nit1 = campo(page, r"^NIT")
    e2_ = elegir_opcion(page, r"Entidad donde tienes", 1)
    _, nit2 = campo(page, r"^NIT")
    r.foto(page, "obl_cambio_nit", "nit")
    r.comprobar("obl_cambio_nit", [
        (bool(nit1 and nit1["valor"]) and bool(nit2 and nit2["valor"]) and nit1["valor"] != nit2["valor"],
         "el NIT cambia con la entidad"),
        (bool(nit2) and (nit2["soloLectura"] or nit2["deshabilitado"]), "NIT no editable"),
    ], "%s → %s; %s → %s" % (e1, nit1 and nit1["valor"], e2_, nit2 and nit2["valor"]))
    lista = campos(page)
    dig = next((c for c in lista if re.search(r"d[ií]gitos", c["etiqueta"], re.I)), None)
    saldo_ayuda = next((c["ayuda"] for c in lista if re.search(r"Saldo actual", c["etiqueta"])), "")
    if dig:
        escribir(page, r"d[ií]gitos", "302")
        _, d = campo(page, r"d[ií]gitos")
        r.comprobar("obl_4dig", [("4 dígitos" in (d or {}).get("ayuda", ""), "mensaje de 4 dígitos")],
                    "ayuda «%s»" % (d or {}).get("ayuda"))
        escribir(page, r"d[ií]gitos", "")
    else:
        r.poner("obl_4dig", FALLA, "No existe el campo «Últimos 4 dígitos del número de tu crédito» (Figma 6.9/6.13)")
    escribir(page, r"Saldo actual", "0")
    _, s = campo(page, r"Saldo actual")
    r.foto(page, "obl_saldo0", "saldo_cero")
    r.comprobar("obl_saldo0", [("mayor a $0" in (s or {}).get("ayuda", "") or "obligatorio" in (s or {}).get("ayuda", ""),
                                "mensaje de saldo"), (not habilitado(continuar(page)), "Continuar deshabilitado")],
                "ayuda «%s»" % (s or {}).get("ayuda"))
    escribir(page, r"Saldo actual", "5000000")
    t = texto(driver)
    m = re.search(r"Total compra de cartera\s*(\$[\d’'.\s]+)", t)
    r.comprobar("obl_registro", [
        (len(reales) > 0, "lista de entidades con opciones"),
        (reales == sorted(reales, key=lambda x: x.lower()), "orden alfabético"),
        ("Solo encontrarás entidades autorizadas para compra de cartera con Colsubsidio." in texto(driver), "ayuda de entidad"),
        ("Máximo" not in (saldo_ayuda or ""), "ayuda del saldo sin 'Máximo' (Figma)"),
        (bool(dig), "campo 'Últimos 4 dígitos'"),
        (bool(m) and re.sub(r"\D", "", m.group(1)) == "5000000", "total = saldo"),
    ], "%d entidades (%s…); ayuda del saldo «%s»; total «%s»"
       % (len(reales), ", ".join(reales[:5]), saldo_ayuda, m and m.group(1).strip()))
    # tope
    escribir(page, r"Saldo actual", "999999999999")
    t = texto(driver)
    r.foto(page, "obl_alerta", "supera_maximo")
    alerta = "supera el monto permitido" in t
    r.comprobar("obl_alerta", [(alerta, "alerta de monto máximo"),
                               ("[150 SMMLV]" not in t, "sin '[150 SMMLV]' literal"),
                               (not habilitado(continuar(page)), "Continuar deshabilitado")],
                e2e.corto(re.search(r"(El saldo total.{0,200})", t, re.S).group(1) if re.search(r"El saldo total", t)
                          else "Sin alerta de tope", 300))
    escribir(page, r"Saldo actual", "5000000")
    t = texto(driver)
    r.foto(page, "obl_alerta_quita", "corregido")
    if alerta:
        r.comprobar("obl_alerta_quita", [("supera el monto permitido" not in t, "la alerta desaparece")], "Con saldo 5.000.000")
    else:
        r.poner("obl_alerta_quita", BLOQ, "No apareció la alerta de tope")
    # agregar / eliminar (solo el crédito abierto muestra su Eliminar)
    cabeceras = page.locator("[id^='obligacion-'][id$='-header']")

    def n_creditos():
        return cabeceras.count()

    def eliminar_visible():
        return page.locator("button:visible", has_text="Eliminar crédito")

    agregar = boton(page, re.compile(r"Agregar cr[eé]dito"))
    eliminar_con_dos = None
    guarda = 0
    while agregar and habilitado(agregar) and guarda < 20:
        agregar.click()
        page.wait_for_timeout(300)
        guarda += 1
        if n_creditos() == 2 and eliminar_con_dos is None:
            eliminar_con_dos = eliminar_visible().count() > 0
    n = n_creditos()
    r.foto(page, "obl_max15", "quince")
    r.comprobar("obl_max15", [(n == 15, "llega a 15 créditos"), (not habilitado(agregar), "Agregar deshabilitado en 15"),
                              ("Crédito 15" in texto(driver), "título Crédito 15")], "Créditos: %d" % n)
    while n_creditos() > 2:
        b = eliminar_visible()
        if not b.count():
            break
        b.first.click()
        page.wait_for_timeout(300)
    # Crédito 1 abierto: también debe tener Eliminar
    try:
        cabeceras.first.click()
        page.wait_for_timeout(400)
    except Exception:
        pass
    t = texto(driver)
    eliminar_en_1 = eliminar_visible().count() > 0
    r.foto(page, "obl_eliminar", "dos_creditos")
    r.comprobar("obl_eliminar", [(n_creditos() == 2, "hay 2 créditos"),
                                 (bool(eliminar_con_dos), "al agregar el Crédito 2 aparece Eliminar"),
                                 (eliminar_en_1, "Eliminar también en el Crédito 1")], e2e.corto(t, 300))
    try:
        eliminar_visible().first.click()
        page.wait_for_timeout(600)
    except Exception as e:
        log.warning("No se pudo eliminar el Crédito 1: %s" % e)
    t = texto(driver)
    r.foto(page, "obl_renum", "renumerado")
    r.comprobar("obl_renum", [(n_creditos() == 1 and "Crédito 1" in t and "Crédito 2" not in t, "queda un solo 'Crédito 1'"),
                              (eliminar_visible().count() == 0, "sin Eliminar con un solo crédito")], e2e.corto(t, 300))
    estado["ip"]["cabecera_obligaciones"] = cabecera(driver, "obligaciones")
    return True


def esperar_calculo(driver, obs, segundos=40):
    fin = time.time() + segundos
    hp.esperar(driver, obs, 1)
    while time.time() < fin and e2e.CALCULANDO.search(texto(driver)):
        hp.esperar(driver, obs, 0.5)
    hp.esperar(driver, obs, 1)


def numero(s):
    s = (s or "").replace("’", "").replace("'", "").replace(".", "").replace(",", ".")
    m = re.search(r"[\d.]+", s)
    return float(m.group(0)) if m else None


def pmt(tasa, n, valor):
    return valor * tasa / (1 - (1 + tasa) ** -n)


def probar_simulador(driver, obs, estado, p, usuario):
    page, r = driver.page, R()
    hp.esperar(driver, obs, 1.5)
    r.foto(page, "sim_ayudas", "inicial")
    lista = campos(page)
    valor = next((c for c in lista if re.search(r"Valor solicitado", c["etiqueta"])), None)
    plazo = next((c for c in lista if re.search(r"Plazo", c["etiqueta"])), None)
    check = datos_check(obs, page)
    pc = check.get("parametrosCalculo") or {}
    obt = "parametrosCalculo %s; ayuda valor «%s»; ayuda plazo «%s»; valor «%s»" % (
        pc, valor and valor["ayuda"], plazo and plazo["ayuda"], valor and valor["valor"])
    if p["cc"]:
        r.comprobar("sim_ayudas", [
            (bool(valor) and (valor["soloLectura"] or valor["deshabilitado"]), "valor no editable"),
            (bool(valor) and re.sub(r"\D", "", valor["valor"]) == "5000000", "valor = total de obligaciones"),
            ("Corresponde al valor total de los créditos." in (valor or {}).get("ayuda", ""), "ayuda del valor (Figma)"),
            (bool(re.search(r"M[ií]nimo.*M[aá]ximo", (plazo or {}).get("ayuda", ""))), "ayuda de plazo"),
        ], obt)
    else:
        r.comprobar("sim_ayudas", [
            (bool(re.search(r"M[ií]nimo.*M[aá]ximo", (valor or {}).get("ayuda", ""))), "ayuda de valor"),
            (bool(re.search(r"M[ií]nimo.*meses.*M[aá]ximo.*meses", (plazo or {}).get("ayuda", ""))), "ayuda de plazo"),
        ], obt)
    calc = boton(page, e2e.CALCULAR)
    r.estado_calc_inicial = habilitado(calc)
    # respuestas de quota-simulation (el observador solo guarda las que fallan)
    respuestas = []

    def oyente(resp):
        if "quota-simulation" in resp.url:
            try:
                cuerpo = resp.text()
            except Exception:
                cuerpo = ""
            respuestas.append({"status": resp.status, "body": cuerpo, "req": resp.request.post_data})

    page.on("response", oyente)
    # límites: los del front (ayuda) y los del Figma
    smmlv = 1750905
    vmin_f, vmax_f = limites_de_ayuda((valor or {}).get("ayuda"))
    pmin_f, pmax_f = limites_de_ayuda((plazo or {}).get("ayuda"))
    mod_txt = re.sub(r"[\s_-]+", "_", str(check.get("modalidad") or estado.get("ip", {}).get("modalidad") or "").upper())
    figma = {"libre-inversion": (smmlv, 150 * smmlv, 6, 72 if mod_txt == "LIBRANZA" else 60),
             "mujeres": (round(0.5 * smmlv), round(3.5 * smmlv), 6, 36),
             "compra-de-cartera": (None, None, 6, 72 if mod_txt == "LIBRANZA" else 60)}[p["slug"]]

    def probar_valor(patron, v):
        escribir(page, patron, v)
        page.wait_for_timeout(500)
        _, c = campo(page, patron)
        b = boton(page, e2e.CALCULAR)
        marcado = bool(c) and (c["invalido"] or "rango" in (c["ayuda"] or ""))
        return {"valor": v, "ayuda": (c or {}).get("ayuda"), "marcado": marcado, "calcular": habilitado(b)}

    for clave, patron, fmin, fmax, gmin, gmax in (
            ("sim_plazo_rango", r"Plazo", pmin_f, pmax_f, figma[2], figma[3]),
            ("sim_valor_rango", r"Valor solicitado", vmin_f, vmax_f, figma[0], figma[1])):
        if clave == "sim_valor_rango" and p["cc"]:
            continue
        pruebas, conds = [], []
        for v, nota in ((gmin - 1, "Figma mín − 1"), (gmax + 1, "Figma máx + 1")):
            res_ = probar_valor(patron, v)
            pruebas.append("%s=%s (%s): ayuda «%s», Calcular %s" % (patron, v, nota, res_["ayuda"],
                                                                   "hab." if res_["calcular"] else "deshab."))
            conds.append((res_["marcado"] and not res_["calcular"], "%s (%s) marcado fuera de rango y sin calcular" % (v, nota)))
            r.foto(page, clave, "%s_%s" % (patron, v))
        conds.append((fmin == gmin and fmax == gmax, "rango del front %s–%s = Figma %s–%s" % (fmin, fmax, gmin, gmax)))
        r.comprobar(clave, conds, "; ".join(pruebas))
    # valores válidos
    if not p["cc"]:
        escribir(page, r"Valor solicitado", "5000000" if not p["mujeres"] else "2000000")
    escribir(page, r"Plazo", "24")
    calc = boton(page, e2e.CALCULAR)
    hab_valido = habilitado(calc)
    casilla_antes = page.locator("input[type=checkbox]:visible").count()
    vio_calculando = False
    if hab_valido:
        calc.click()
        for _ in range(20):
            if e2e.CALCULANDO.search(texto(driver)):
                vio_calculando = True
                r.foto(page, "sim_calculando", "calculando")
                break
            page.wait_for_timeout(100)
        esperar_calculo(driver, obs)
    t = texto(driver)
    hp.esperar(driver, obs, 2)
    ult = respuestas[-1] if respuestas else {}
    ult = {"status": ult.get("status"), "response_body": "%s | body %s" % (ult.get("body"), ult.get("req"))} if ult else {}
    if not ult:
        # el observador sí guarda las que fallan (status y body enviado)
        sims = [x for p_ in obs.pasos for x in p_["requests"] if "quota-simulation" in x["url"]]
        if sims:
            x = sims[-1]
            ult = {"status": x.get("status"), "fallo": x.get("fallo"),
                   "response_body": "%s | body %s" % (x.get("response_body") or x.get("nota") or "", x.get("request_body"))}
    estado_sim = ult.get("status")
    try:
        page.remove_listener("response", oyente)
    except Exception:
        pass
    r.poner("sim_calculando", PASA if vio_calculando else FALLA,
            "Se vio 'Calculando…' tras el clic" if vio_calculando else "No se vio 'Calculando…'")
    error_visible = "Volvamos a calcular tu crédito" in t
    r.foto(page, "sim_resultado" if not error_visible else "sim_error", "tras_calcular")
    resultado = re.search(r"Cuota mensual aproximada", t) and "NaN" not in t and not error_visible
    detalle_sim = "quota-simulation %s → %s" % (estado_sim or ult.get("fallo") or "sin llamada",
                                                 e2e.corto(ult.get("response_body"), 220))
    if error_visible or (estado_sim and estado_sim != 200):
        r.comprobar("sim_error", [(error_visible, "alerta 'Volvamos a calcular tu crédito'"),
                                  (ALERTA_7_7 in t, "descripción completa (Figma 7.7)"),
                                  ("NaN" not in t, "sin $NaN"),
                                  (habilitado(boton(page, e2e.CALCULAR)), "Calcular habilitado para reintentar")],
                    detalle_sim)
        for k in ("sim_resultado", "sim_desempleo_d", "sim_desempleo_ip", "sim_casilla", "sim_modales", "sim_avance"):
            r.poner(k, BLOQ, "El cálculo no respondió: %s" % detalle_sim)
        r.comprobar("sim_calcular", [(not r.estado_calc_inicial, "Calcular deshabilitado sin datos" if not p["cc"] else "Calcular deshabilitado sin plazo"),
                                     (hab_valido, "Calcular habilitado con datos válidos")],
                    "Inicial %s, con datos válidos %s" % (r.estado_calc_inicial, hab_valido))
        return
    r.poner("sim_error", NOEJ, "El cálculo respondió bien: %s" % detalle_sim)
    # resultado
    filas = {}
    for etq in ("Valor solicitado + FGA:", "Cuota mensual aproximada + FGA:", "Cuota mensual aproximada:", "Tasa N.M.V. desde:"):
        m = re.search(re.escape(etq) + r"\s*([\$\d’'.,%\s]+)", t)
        if m:
            filas[etq] = m.group(1).strip()
    vs = numero(filas.get("Valor solicitado + FGA:"))
    cuota = numero(filas.get("Cuota mensual aproximada + FGA:") or filas.get("Cuota mensual aproximada:"))
    tasa = numero(filas.get("Tasa N.M.V. desde:"))
    base_valor = 5000000 if (p["cc"] or not p["mujeres"]) else 2000000
    # valores exactos de la respuesta (la pantalla redondea la tasa)
    m = re.search(r'"resultadoCalculo"\s*:\s*(\{[^}]*\})', ult.get("response_body") or "")
    rc = json.loads(m.group(1)) if m else {}
    deuda_resp = rc.get("valorDeuda")
    cuota = rc.get("cuota") or cuota
    tasa = rc.get("tasaNMV") or tasa
    conds = [(bool(resultado), "resultado visible sin NaN"),
             ("El valor solicitado y el plazo para pagar, pueden cambiar en el proceso de aprobación." in t, "alerta informativa"),
             (page.locator("input[type=checkbox]").count() > 0, "casilla de aceptación")]
    if p["mujeres"]:
        conds += [("Cuota mensual aproximada + FGA:" in filas, "rótulo 'Cuota mensual aproximada + FGA:'"),
                  ("Valor solicitado + FGA:" not in t, "sin 'Valor solicitado + FGA'"),
                  (deuda_resp is None or abs(deuda_resp - base_valor) <= 2,
                   "el FGA no se suma al valor (valorDeuda %s; con FGA anticipado sería %s)" % (deuda_resp, round(base_valor * 1.0238)))]
    else:
        conds += [("Cuota mensual aproximada:" in filas, "rótulo 'Cuota mensual aproximada:'"),
                  (vs is not None and abs(vs - base_valor * 1.0238) <= 2, "valor + FGA = valor × 1,0238")]
    r.comprobar("sim_resultado", conds, "Filas %s; %s" % (filas, detalle_sim))
    # seguros por fórmula del simulador v12
    tipo = (check.get("datosAdicionales") or {}).get("tipoAfiliacion")
    if cuota and tasa:
        i = tasa / 100.0
        if p["mujeres"]:
            # se compara con el modelo que usa el back: deuda = valorDeuda de la respuesta
            # (hoy con FGA anticipado) y, si no, el de la HU (FGA mensual 0,26656 %)
            deuda = deuda_resp or base_valor
            fin_ = pmt(i, 24, deuda)
            vida = deuda * 0.0003 + 1000
            extra = 0 if deuda > base_valor + 2 else base_valor * 0.0026656
            con_des, sin_des = fin_ * 1.03 + vida + extra, fin_ + vida + extra
        else:
            deuda = deuda_resp or vs or base_valor * 1.0238
            fin_ = pmt(i, 24, deuda)
            vida = deuda * 0.0003 + 4000
            con_des, sin_des = fin_ * 1.03 + vida, fin_ + vida
        cerca = lambda a, b: abs(a - b) / b < 0.01
        txt = "cuota %s, tasa %s%%; esperado con desempleo %.0f, sin desempleo %.0f (tipo %s)" % (
            cuota, tasa, con_des, sin_des, tipo)
        if tipo == "D":
            r.comprobar("sim_desempleo_d", [(cerca(cuota, con_des), "cuota incluye desempleo")], txt)
            r.poner("sim_desempleo_ip", NOEJ, "La cédula es Dependiente")
        else:
            r.comprobar("sim_desempleo_ip", [(cerca(cuota, sin_des), "cuota sin desempleo")], txt)
            r.poner("sim_desempleo_d", NOEJ, "La cédula no es Dependiente")
    calc = boton(page, e2e.CALCULAR)
    r.comprobar("sim_calcular", [
        (not r.estado_calc_inicial, "deshabilitado al entrar sin datos" if not p["cc"] else "deshabilitado sin plazo"),
        (hab_valido, "habilitado con datos válidos"),
        (not habilitado(calc), "deshabilitado tras calcular sin cambios"),
    ], "Inicial %s; con datos %s; tras calcular %s" % (r.estado_calc_inicial, hab_valido, habilitado(calc)))
    # modales
    obt, conds = [], []
    for etq, clave in (("Valor solicitado + FGA", "valor_fga"), ("Cuota mensual aproximada", "cuota"),
                       ("Tasa N.M.V.", "nmv"), ("FGA Fondo de Garantías", "fga"), ("seguros asociados al crédito", "seguros")):
        if p["mujeres"] and clave == "valor_fga":
            continue
        loc = page.locator("button:visible", has_text=re.compile(re.escape(etq)))
        if not loc.count():
            conds.append((False, "enlace «%s»" % etq))
            continue
        try:
            loc.first.click()
            page.wait_for_timeout(1200)
            m = modal(page)
            mt = m.inner_text() if m else ""
            r.foto(page, "sim_modales", clave)
            conds.append((bool(re.search(MODAL_FIGMA[clave], mt)), "modal «%s» con título del Figma" % etq))
            conds.append(("Entendido" in mt, "botón Entendido en «%s»" % etq))
            obt.append("%s → «%s»" % (etq, e2e.corto(mt, 260)))
            cerrar_modal(page)
        except Exception as e:
            conds.append((False, "abrir «%s»: %s" % (etq, e)))
    chk = page.locator("input[type=checkbox]")
    conds.append((chk.count() and not chk.first.is_checked(), "los enlaces de la casilla no la marcan"))
    r.comprobar("sim_modales", conds, " | ".join(obt))
    # casilla
    cont_sin = habilitado(continuar(page))
    escribir(page, r"Plazo", "25")
    t3 = texto(driver)
    oculto = "Cuota mensual aproximada" not in re.sub(r"\s+", " ", t3.split("Calcular crédito")[-1])[:400]
    casilla_oculta = page.locator("input[type=checkbox]:visible").count() == 0
    r.foto(page, "sim_casilla", "tras_cambiar_plazo")
    escribir(page, r"Plazo", "24")
    r.comprobar("sim_casilla", [(not cont_sin, "Continuar deshabilitado con la casilla sin marcar"),
                                (casilla_antes == 0, "sin casilla antes de calcular"),
                                (oculto or casilla_oculta, "al cambiar el plazo se oculta el resultado/casilla")],
                "Continuar con casilla vacía %s; casilla antes %s; tras cambiar plazo: resultado oculto %s, casilla oculta %s"
                % (cont_sin, casilla_antes, oculto, casilla_oculta))
    estado["ip"]["cabecera_simulador"] = cabecera(driver, "simulador")
    estado["ip"]["sim_ok"] = True
    if p["cc"]:
        vb = boton(page, VOLVER)
        if vb:
            vb.click()
            hp.esperar(driver, obs, 2)
            t4 = texto(driver)
            r.foto(page, "obl_volver", "volver")
            r.comprobar("obl_volver", [(bool(T_OBLIGACIONES.search(t4)), "vuelve a Obligaciones"),
                                       (re.search(r"Total compra de cartera\s*\$\s*5", t4) is not None, "conserva el total")],
                        e2e.corto(t4, 300))
            cb = continuar(page)
            if habilitado(cb):
                cb.click()
                hp.esperar(driver, obs, 2)


def probar_ingresos(driver, obs, estado):
    page, r = driver.page, R()
    hp.esperar(driver, obs, 1.5)
    t = texto(driver)
    r.foto(page, "ing_form", "inicial")
    tipo = (datos_check(obs, page).get("datosAdicionales") or {}).get("tipoAfiliacion")
    esperado = {"D": r"Salario b[aá]sico mensual", "P": r"Ingreso mensual por pensi[oó]n"}.get(tipo, r"Actividad principal|Ingreso")
    r.comprobar("ing_form", [(bool(re.search(esperado, t)), "formulario de %s" % tipo),
                             ("¿Tienes ingresos adicionales por otras actividades?" in t, "pregunta de adicionales"),
                             (not habilitado(continuar(page)), "Continuar deshabilitado sin obligatorios")],
                "tipoAfiliacion %s; campos %s" % (tipo, [c["etiqueta"] for c in campos(page)]))
    si = page.locator("button:visible", has_text=re.compile(r"^\s*S[ií]\s*$"))
    if si.count():
        si.first.click()
        page.wait_for_timeout(800)
        t2 = texto(driver)
        r.foto(page, "ing_adic", "si")
        r.comprobar("ing_adic", [("Ten a la mano los documentos de soporte" in t2, "alerta de soportes"),
                                 ("Ingresos mensuales adicionales" in t2, "campo de ingresos adicionales"),
                                 ("Tipo de actividad" in t2, "tipo de actividad"),
                                 ("Origen específico del ingreso" in t2, "origen del ingreso")], e2e.corto(t2, 400))
        no = page.locator("button:visible", has_text=re.compile(r"^\s*No\s*$"))
        if no.count():
            no.first.click()
            page.wait_for_timeout(500)
    else:
        r.poner("ing_adic", FALLA, "No se encontró el botón 'Sí' de ingresos adicionales")
    # Volver al simulador conserva
    vb = boton(page, VOLVER)
    if vb:
        vb.click()
        hp.esperar(driver, obs, 2)
        t3 = texto(driver)
        r.foto(page, "sim_avance", "volver_desde_ingresos")
        conserva = bool(T_SIMULADOR.search(t3)) and "Cuota mensual aproximada" in t3
        r.comprobar("sim_avance", [(estado["ip"].get("sim_ok"), "avanzó a ingresos con cálculo vigente"),
                                   (conserva, "Volver conserva el resultado")], e2e.corto(t3, 300))
        cb = continuar(page)
        if habilitado(cb):
            cb.click()
            hp.esperar(driver, obs, 2)
    estado["ip"]["cabecera_ingresos"] = cabecera(driver, "ingresos")


# -- enganche con el E2E
@contextlib.contextmanager
def enganche(opciones, usuario):
    slug = opciones.get("slug")
    p = cargar_gen().PRODUCTOS[PRODUCTO_GEN[slug]]
    p = dict(p, perfil=PERFILES.get(str(usuario.numero)))
    original = e2e.anotar_pantalla
    hechos = set()

    def anotar(driver, estado, pantalla):
        original(driver, estado, pantalla)
        if pantalla != "informacion-personal":
            return
        obs = estado.get("obs") or OBS.get("obs")
        t = texto(driver)
        estado.setdefault("ip", {})
        for clave, patron, fn in (("contacto", T_CONTACTO, lambda: probar_contacto(driver, obs, estado)),
                                  ("radicacion", T_RADICACION, lambda: probar_radicacion(driver, obs, estado, p)),
                                  ("obligaciones", T_OBLIGACIONES, lambda: probar_obligaciones(driver, obs, estado)),
                                  ("simulador", T_SIMULADOR, lambda: probar_simulador(driver, obs, estado, p, usuario)),
                                  ("ingresos", T_INGRESOS, lambda: probar_ingresos(driver, obs, estado))):
            if clave in hechos or not patron.search(t):
                continue
            hechos.add(clave)
            # modal de campaña u otro abierto: se anota y se cierra antes de probar
            if modal(driver.page):
                R().foto(driver.page, clave, "modal_abierto")
                log.info("Modal abierto al entrar a %s: %s" % (clave, e2e.corto(modal(driver.page).inner_text(timeout=5000), 300)))
                e2e.cerrar_modal_campana(driver, obs, estado, pantalla) or cerrar_modal(driver.page)
            log.seccion("casos: %s" % clave)
            try:
                fn()
            except Exception as e:
                log.fail("Excepción probando %s: %s" % (clave, str(e).strip().split("\n")[0]))
                R().foto(driver.page, clave, "excepcion")
            return

    e2e.anotar_pantalla = anotar
    try:
        yield
    finally:
        e2e.anotar_pantalla = original


OBS = {}


def cargar_gen():
    spec = importlib.util.spec_from_file_location("gen_casos", GEN)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def evaluar_envio(obs, estado):
    r = R()
    reqs = [x for p_ in obs.pasos for x in p_["requests"] if "request-data" in x["url"] and x.get("request_body")]
    if not reqs:
        r.poner("envio", BLOQ if not estado.get("ip", {}).get("sim_ok") else FALLA,
                "No se envió request-data (la corrida no pasó de ingresos)")
        return
    x = reqs[-1]
    try:
        body = json.loads(x["request_body"])
    except Exception:
        body = {}
    d = body.get("datosSolicitudConsumo") or {}
    slug = r.slug
    tipo = body.get("tipoAfiliacion")
    conds = [(x.get("status") in (200, 202), "responde 202"),
             (str(body.get("idProducto")) == {"libre-inversion": "1", "mujeres": "72", "compra-de-cartera": "2"}[slug], "idProducto"),
             (d.get("aceptacionPreCalculo") is True, "aceptacionPreCalculo true"),
             (bool(d.get("valorSolicitado")) and bool(d.get("plazoSolicitado")), "valor y plazo"),
             ((bool(d.get("empresa")) if tipo == "D" else not d.get("empresa")), "empresa según tipo de afiliación")]
    if slug == "compra-de-cartera":
        ob = d.get("obligaciones") or []
        conds += [(bool(ob), "obligaciones"), (not d.get("destinoCredito"), "sin destino"),
                  (sum(o.get("saldoActualCredito") or 0 for o in ob) == d.get("valorSolicitado"), "valor = suma de saldos")]
    else:
        conds += [(bool(d.get("destinoCredito")), "destinoCredito"), (not d.get("obligaciones"), "sin obligaciones")]
    r.comprobar("envio", conds, "%s → %s; datosSolicitudConsumo %s" % (
        x.get("status"), e2e.corto(x.get("response_body"), 160), json.dumps(d, ensure_ascii=False)[:500]))


def escribir_resultados(estado):
    r = R()
    ip = estado.get("ip", {})
    cab = [c for k, v in ip.items() if k.startswith("cabecera_") for c in v]
    if cab:
        r.comprobar("nav", cab + [(ip.get("contacto_sin_volver"), "contacto sin Volver")],
                    "Revisado en %s; 'Abandonar solicitud' no se pulsó para no cancelar el caso"
                    % ", ".join(k[9:] for k in ip if k.startswith("cabecera_")))
    for k, motivo in (("rechazo400", "Se prueba por API (Bruno), no desde la pantalla"),
                      ("firme", "La cédula no tiene campaña en firme")):
        r.res.setdefault(k, {"estado": NOEJ, "obtenido": motivo})
    gen = cargar_gen()
    p = gen.PRODUCTOS[PRODUCTO_GEN[r.slug]]
    filas = []
    for i, (titulo, pasos) in enumerate(gen.casos(p), 1):
        clave = next((k for k, pat in TITULOS if re.search(pat, titulo)), None)
        res = r.res.get(clave) or {"estado": NOEJ, "obtenido": "El perfil de la cédula no aplica a este caso"
                                   if clave and clave.startswith("rad_") else "No se llegó a esta pantalla"}
        filas.append({"tc": "TC%03d" % i, "titulo": titulo, "clave": clave, "estado": res["estado"],
                      "obtenido": res["obtenido"], "evidencias": r.fotos.get(clave, [])})
    with open(os.path.join(r.carpeta, "casos.json"), "w", encoding="utf-8") as f:
        json.dump(filas, f, ensure_ascii=False, indent=2)
    conteo = {}
    for f_ in filas:
        conteo[f_["estado"]] = conteo.get(f_["estado"], 0) + 1
    lineas = ["# Casos de Información personal · %s" % p["nombre"], "",
              "Ambiente: QA (dev.colsubsidio.com) · cédula %s · caso %s" % (estado.get("documento", ""), estado.get("caso", "")),
              "", "Resumen: " + ", ".join("%s %d" % kv for kv in sorted(conteo.items())), "",
              "| TC | Caso | Resultado | Obtenido | Evidencias |", "|---|---|---|---|---|"]
    for f_ in filas:
        lineas.append("| %s | %s | **%s** | %s | %s |" % (
            f_["tc"], f_["titulo"], f_["estado"], f_["obtenido"].replace("|", "/").replace("\n", " "),
            " ".join("[%s](%s)" % (e, e) for e in f_["evidencias"])))
    with open(os.path.join(r.carpeta, "casos.md"), "w", encoding="utf-8") as f:
        f.write("\n".join(lineas) + "\n")
    log.info("Casos: %s (%s)" % (os.path.join(r.carpeta, "casos.md"), conteo))


def run(driver, usuario, opciones):
    opciones = dict(opciones, entrada="consumo", slug=opciones.get("slug") or "libre-inversion",
                    hasta=opciones.get("hasta") or "personalizacion-oferta",
                    espera=opciones.get("espera") or 1500)
    REG["r"] = Registro(opciones["slug"])
    original_vs = None
    with limites.parches(opciones), enganche(opciones, usuario):
        original_vs = e2e.validar_servicios

        def validar_servicios(obs, estado):
            R().carpeta = obs.dir
            try:
                evaluar_envio(obs, estado)
                estado["documento"] = usuario.numero
                estado["caso"] = e2e.id_caso(obs)
                escribir_resultados(estado)
            except Exception as e:
                log.fail("Excepción al escribir los casos: %s" % e)
            original_vs(obs, estado)

        e2e.validar_servicios = validar_servicios
        original_cp, original_max = e2e.completar, e2e.MAX_CLICS

        def completar(driver, obs, usuario_, opciones_, pantalla, estado):
            # el observador (y su carpeta) para las comprobaciones y las fotos
            OBS["obs"] = obs
            R().carpeta = obs.dir
            return original_cp(driver, obs, usuario_, opciones_, pantalla, estado)

        e2e.completar, e2e.MAX_CLICS = completar, 12
        try:
            e2e.run(driver, usuario, opciones)
        finally:
            e2e.validar_servicios = original_vs
            e2e.completar, e2e.MAX_CLICS = original_cp, original_max


def al_terminar(opciones):
    e2e.al_terminar(opciones)
