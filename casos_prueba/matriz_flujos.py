"""Matriz simple de los flujos que se prueban de Consumo y Cupo de crédito (estado en QA).

Uso: python matriz_flujos.py  -> matriz_flujos.xlsx en esta carpeta.
Las filas salen de las corridas registradas en evidences/ (E2E e info-personal-consumo).
"""
import os

from openpyxl import Workbook
from openpyxl.styles import Alignment, Font, PatternFill

COLUMNAS = ["Producto", "Flujo", "Perfil / condición", "Cédula de prueba", "Hasta dónde llega",
            "Estado", "Bloqueo o hallazgo", "Última prueba"]

FILAS = [
    # Cupo de crédito
    ("Cupo de Crédito", "Originación", "Sin campaña", "52705624", "Fin (Thank You Page)", "Pasa",
     "Biometría: documents-to-sign da 500 IDEN0001 (25/11)", "25/11"),
    ("Cupo de Crédito", "Preaprobado", "Campaña preaprobada", "79301399", "Fin (Thank You Page)", "Pasa",
     "", "23/11"),
    ("Cupo de Crédito", "Oferta en firme", "Campaña en firme", "1000000001", "Personalización de oferta", "Bloqueado",
     "LOADING_OFFER sin REQUEST_DATA: request-data 400, la oferta no carga", "23/11"),
    ("Cupo de Crédito", "Aumento de cupo", "Cupo activo", "-", "-", "Sin data",
     "No hay cédula autorizada para aumento", "23/11"),
    ("Cupo de Crédito", "Reactivación", "Cupo inactivo", "41336668", "Personalización de oferta", "Rechazo",
     "El motor la rechaza", "23/11"),
    # Libre Inversión
    ("Libre Inversión", "Originación", "Dependiente, sin libranza", "80041502", "-", "Sin data",
     "Las cédulas dependientes tienen casos abiertos del 25/11 (333531, 333521, 333620, 330691)", "26/11"),
    ("Libre Inversión", "Originación", "Independiente / Facultativo", "52493445", "Simulador", "Bloqueado",
     "quota-simulation 400: el front envía nitEmpresa vacío", "26/11"),
    ("Libre Inversión", "Originación", "Pensionado", "35532371", "Simulador", "Bloqueado",
     "quota-simulation 400: el front envía nitEmpresa vacío", "26/11"),
    ("Libre Inversión", "Originación", "Dependiente con libranza", "-", "-", "Sin data",
     "Convenio de libranza no verificable por servicio; falta cédula", "26/11"),
    ("Libre Inversión", "Oferta en firme", "Campaña en firme", "28741560", "Información personal", "Parcial",
     "Bizagi pasa a LOADING_OFFER tras validar; por confirmar si se salta información personal", "26/11"),
    ("Libre Inversión", "Retanqueo", "Crédito de LI con saldo", "1122651592", "Validaciones", "Pasa",
     "MANDATORY_REFINANCE redirige al CFA (HU 225425)", "19/10"),
    # Mujeres
    ("Mujeres", "Originación", "Dependiente, sin libranza", "1018497769", "Personalización de oferta", "Parcial",
     "request-data 202. Hallazgos: FGA sumado al valor (debe ser mensual), modal de cuota con texto de LI", "26/11"),
    ("Mujeres", "Originación", "Independiente", "1069872061", "Simulador", "Bloqueado",
     "quota-simulation 400: el front envía nitEmpresa vacío", "26/11"),
    ("Mujeres", "Originación", "Pensionada", "20621925", "Simulador", "Bloqueado",
     "quota-simulation 400: el front envía nitEmpresa vacío", "26/11"),
    ("Mujeres", "Validaciones", "Hombre (rechazo por género)", "80057089", "Validaciones", "Pasa",
     "INVALID_GENDER_REQUIREMENT_WOMEN", "19/10"),
    # Compra de Cartera
    ("Compra de Cartera", "Originación", "Dependiente, sin libranza", "1013590653", "Simulador", "Bloqueado",
     "Obligaciones OK; quota-simulation 500 aun con NIT", "26/11"),
    ("Compra de Cartera", "Originación", "Pensionado", "41546878", "Simulador", "Bloqueado",
     "quota-simulation 400: el front envía nitEmpresa vacío", "26/11"),
    ("Compra de Cartera", "Originación", "Facultativo", "55115401", "Simulador", "Bloqueado",
     "quota-simulation 400: el front envía nitEmpresa vacío", "26/11"),
]

COLOR = {"Pasa": "C6EFCE", "Parcial": "FFEB9C", "Bloqueado": "FFC7CE", "Rechazo": "FCE4D6", "Sin data": "D9D9D9"}

if __name__ == "__main__":
    wb = Workbook()
    ws = wb.active
    ws.title = "Matriz"
    ws.append(COLUMNAS)
    for fila in FILAS:
        ws.append(list(fila))
        ws.cell(row=ws.max_row, column=6).fill = PatternFill("solid", fgColor=COLOR[fila[5]])
    for c in ws[1]:
        c.font = Font(bold=True, color="FFFFFF")
        c.fill = PatternFill("solid", fgColor="1F4E78")
    for col, ancho in zip("ABCDEFGH", (18, 16, 28, 16, 26, 12, 70, 13)):
        ws.column_dimensions[col].width = ancho
    for fila in ws.iter_rows():
        for c in fila:
            c.alignment = Alignment(wrap_text=True, vertical="top")
    ws.freeze_panes = "A2"
    ws.auto_filter.ref = ws.dimensions
    ruta = os.path.join(os.path.dirname(os.path.abspath(__file__)), "matriz_flujos.xlsx")
    wb.save(ruta)
    print(ruta)
