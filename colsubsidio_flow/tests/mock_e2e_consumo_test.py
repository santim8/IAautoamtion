"""E2E de Consumo con el modo mock del front: lo mismo que `mock-e2e` (mock
activo antes del login, WebSocket capturado, login por token, validador
`e2e`), pero por el Onboarding de Consumo del subproducto de --slug.

  python -m colsubsidio_flow mock-e2e-consumo --documento CC:91156652
  python -m colsubsidio_flow mock-e2e-consumo ... --slug mujeres
  python -m colsubsidio_flow mock-e2e-consumo ... --slug compra-de-cartera
  python -m colsubsidio_flow mock-e2e-consumo ... --mock-afiliado I     (independiente)

Escenario: el happy path del subproducto en el mock (modalidad Libranza, una
empresa, limites del preset), mas --mock-variante, --mock-delays,
--mock-afiliado y --mock-retoma como en `mock-e2e`.
Evidencia: evidences/mock-e2e_<subproducto>_<numero>_<fecha>/.
"""
from . import hasta_politicas_test as hp
from . import mock_e2e_test as base

NOMBRE = "E2E Consumo con mock"
TEST_ID = "mock-e2e-consumo"
AUTORES = "Santiago Correa"
CATEGORIAS = ("E2E", "MOCK")
DATA_PROVIDER = "e2e"
URL = hp.URL
MANEJA_HASTA_LOGIN = True
MANEJA_DEJAR_ABIERTO = True


def necesita_clave(opciones):
    return base.necesita_clave(opciones)


def url_inicial(opciones):
    return base.url_inicial(opciones)


def run(driver, usuario, opciones):
    base.correr(driver, usuario, opciones, consumo=True)


def al_terminar(opciones):
    base.al_terminar(opciones)
