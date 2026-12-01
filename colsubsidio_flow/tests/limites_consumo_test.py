"""Limites de valor y plazo del simulador de Consumo en el ambiente real (CON-05).

La misma sonda de mock-limites-consumo, pero sin mock: el E2E de --slug llega
a "¿Cuánto necesitas y en cuántas cuotas?" y ahi, antes del calculo normal,
prueba los limites contra la nota del Figma (Compra de Cartera: valor no
editable, plazo 6-72 con libranza y 6-60 sin libranza; Mujeres y Libre
Inversion: 6-36). Anota lo que trajo /request/check (modalidad y
parametrosCalculo, de donde el front saca los limites), toma limites_NN_*.png
y limites.json, y sigue hasta personalizacion-oferta. Al cerrar cancela el
caso que creo esta corrida (salvo --dejar-caso); un caso retomado no se toca.

  python -m colsubsidio_flow limites-consumo --documento CC:79909545 --slug compra-de-cartera --ambiente cert --rapido --headless
"""
import contextlib
import re

from .. import escenarios_cupo as esc
from ..core import reporte as log
from . import e2e_test as e2e
from . import mock_limites_consumo_test as sonda_limites

NOMBRE = "Limites del simulador de Consumo"
TEST_ID = "limites-consumo"
AUTORES = "Santiago Correa"
CATEGORIAS = ("E2E",)
DATA_PROVIDER = "e2e"
URL = e2e.URL
MANEJA_HASTA_LOGIN = True
MANEJA_DEJAR_ABIERTO = True

# Campos de Compra de Cartera que el llenador del E2E no conoce
DATOS = [
    (r"saldo", "5000000"),
    (r"d[ií]gitos", "1234"),
]


def necesita_clave(opciones):
    return e2e.necesita_clave(opciones)


def url_inicial(opciones):
    return e2e.url_inicial(opciones)


@contextlib.contextmanager
def parches(opciones):
    originales = {"dato_para": e2e.dato_para, "validar_servicios": e2e.validar_servicios}

    def dato_para(etiqueta, usr):
        for patron, valor in DATOS:
            if re.search(patron, etiqueta, re.I):
                return valor
        return originales["dato_para"](etiqueta, usr)

    def validar_servicios(obs, estado):
        # corre dentro del cierre del E2E (antes de escribir el reporte)
        originales["validar_servicios"](obs, estado)
        creo = any("/request/validate" in r["url"] for p in obs.pasos for r in p["requests"])
        caso = e2e.id_caso(obs) if creo else None
        if opciones.get("dejar_caso") or not caso:
            log.seccion("cierre")
            log.info("Caso %s: %s" % (caso or "-", "queda abierto (--dejar-caso)" if caso else
                                      "esta corrida no creo caso (retoma o sin validate)"))
            return
        esc.cerrar_caso(caso)

    e2e.dato_para = dato_para
    e2e.validar_servicios = validar_servicios
    try:
        yield
    finally:
        for nombre, valor in originales.items():
            setattr(e2e, nombre, valor)


def run(driver, usuario, opciones):
    opciones = dict(opciones, entrada="consumo", slug=opciones.get("slug") or "compra-de-cartera",
                    hasta=opciones.get("hasta") or "personalizacion-oferta")
    with parches(opciones), sonda_limites.sonda(opciones):
        e2e.run(driver, usuario, opciones)


def al_terminar(opciones):
    e2e.al_terminar(opciones)
