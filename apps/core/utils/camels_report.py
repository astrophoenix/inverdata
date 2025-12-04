from reportlab.lib.pagesizes import LETTER
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib import colors
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle
from django.conf import settings
import os
from datetime import datetime

def generar_pdf_camels(entidad, mes, anio):
    #from .analisis import generar_analisis_camels  # Supuesto: análisis ya implementado

    # analisis = generar_analisis_camels(entidad, mes, anio)
    analisis = {
            "C": {
                "titulo": "Suficiencia de Capital",
                "descripcion": (
                    "La entidad cuenta con un nivel de capital sólido. Su patrimonio cubre ampliamente sus activos inmovilizados, "
                    "lo que le da estabilidad y capacidad para enfrentar pérdidas en caso de contingencias."
                ),
                "indicadores": [
                    {
                        "nombre": "(Patrimonio + Resultados) / Activos Inmovilizados",
                        "valor": 307.12,
                        "interpretacion": "Excelente cobertura patrimonial. Muy por encima del mínimo aceptable."
                    }
                ]
            },
            "A": {
                "titulo": "Calidad de los Activos",
                "descripcion": (
                    "La mayoría de los activos están generando ingresos, lo cual es positivo. "
                    "Sin embargo, el 11,14% corresponde a activos improductivos, lo que debe ser monitoreado."
                ),
                "indicadores": [
                    {
                        "nombre": "Activos Improductivos Netos / Total Activos",
                        "valor": 11.14,
                        "interpretacion": "Moderado. Debería mantenerse por debajo del 10% idealmente."
                    },
                    {
                        "nombre": "Activos Productivos / Total Activos",
                        "valor": 88.86,
                        "interpretacion": "Buena eficiencia en uso de activos."
                    },
                    {
                        "nombre": "Activos Productivos / Pasivos con Costo",
                        "valor": 135.01,
                        "interpretacion": "Excelente capacidad de los activos para cubrir obligaciones financieras."
                    }
                ]
            },
            "M": {
                "titulo": "Calidad de la Gestión",
                "descripcion": (
                    "Los gastos operativos están controlados, aunque el 96% del margen financiero se destina a cubrirlos. "
                    "La entidad debe buscar eficiencia operativa a largo plazo."
                ),
                "indicadores": [
                    {
                        "nombre": "Gastos Operación / Margen Financiero",
                        "valor": 96.08,
                        "interpretacion": "Muy alto. Podría estar limitando la rentabilidad."
                    },
                    {
                        "nombre": "Gastos de Personal / Activo Promedio",
                        "valor": 2.24,
                        "interpretacion": "Razonable y dentro de niveles normales."
                    }
                ]
            },
            "E": {
                "titulo": "Rentabilidad",
                "descripcion": (
                    "La entidad genera utilidades, pero con márgenes bajos. La rentabilidad sobre activos y patrimonio es modesta, "
                    "aunque positiva, lo que indica una operación estable pero no altamente lucrativa."
                ),
                "indicadores": [
                    {
                        "nombre": "Resultados del Ejercicio / Patrimonio Promedio",
                        "valor": 3.37,
                        "interpretacion": "Rentabilidad baja, pero positiva."
                    },
                    {
                        "nombre": "Resultados del Ejercicio / Activo Promedio",
                        "valor": 1.12,
                        "interpretacion": "Margen ajustado, indica prudencia en gestión de activos."
                    }
                ]
            },
            "L": {
                "titulo": "Liquidez",
                "descripcion": (
                    "La entidad dispone de fondos líquidos suficientes para enfrentar retiros o emergencias financieras a corto plazo. "
                    "Su cobertura de depósitos a corto plazo es adecuada."
                ),
                "indicadores": [
                    {
                        "nombre": "Fondos Disponibles / Total Depósitos a Corto Plazo",
                        "valor": 33.87,
                        "interpretacion": "Adecuado. Por encima del mínimo recomendado del 25%."
                    }
                ]
            },
            "S": {
                "titulo": "Sensibilidad al Riesgo",
                "descripcion": (
                    "La entidad muestra una vulnerabilidad moderada respecto al deterioro de cartera. "
                    "Sin embargo, tiene cobertura suficiente para la mayoría de riesgos crediticios."
                ),
                "indicadores": [
                    {
                        "nombre": "Cartera Improductiva / Patrimonio",
                        "valor": 30.83,
                        "interpretacion": "Relativamente alto. Requiere seguimiento para evitar deterioro."
                    },
                    {
                        "nombre": "Cobertura de Cartera Problemática",
                        "valor": 93.44,
                        "interpretacion": "Alta cobertura, lo cual es positivo."
                    }
                ]
            },
            "conclusion": (
                "La entidad financiera presenta un perfil de riesgo **moderado**. Tiene buen capital y liquidez, pero ciertos indicadores de gestión "
                "y morosidad requieren seguimiento. Es una opción **viable para invertir a plazo fijo**, especialmente si se busca estabilidad más que alta rentabilidad. "
                "Se recomienda monitorear periódicamente los niveles de morosidad y eficiencia operativa."
            )
        }

    nombre_entidad = entidad.nombre
    nombre_archivo = f"camels_{entidad.id}_{mes}_{anio}.pdf"

    # Ruta donde se guardará
    ruta_pdf = os.path.join(settings.MEDIA_ROOT, "pdf", nombre_archivo)
    os.makedirs(os.path.dirname(ruta_pdf), exist_ok=True)

    # Crear documento PDF
    doc = SimpleDocTemplate(ruta_pdf, pagesize=LETTER)
    story = []
    styles = getSampleStyleSheet()
    styles.add(ParagraphStyle(name="Titulo", fontSize=16, spaceAfter=10, alignment=1, textColor=colors.darkblue))
    styles.add(ParagraphStyle(name="Seccion", fontSize=13, spaceAfter=8, textColor=colors.HexColor("#2c3e50")))
    styles.add(ParagraphStyle(name="NormalJustify", fontSize=11, spaceAfter=6, leading=16, alignment=4))

    # Portada simple
    story.append(Paragraph("Informe de Análisis Financiero CAMELS", styles["Titulo"]))
    story.append(Paragraph(f"<b>Entidad:</b> {nombre_entidad}", styles["Normal"]))
    story.append(Paragraph(f"<b>Fecha de análisis:</b> {mes:02d}/{anio}", styles["Normal"]))
    story.append(Spacer(1, 12))

    # Explicación para principiantes
    story.append(Paragraph("Este informe evalúa la solidez financiera de la entidad usando la metodología CAMELS. "
                           "Cada letra representa un área clave de evaluación:", styles["NormalJustify"]))
    story.append(Paragraph("<b>C</b>: Capital - <b>A</b>: Activos - <b>M</b>: Gestión - <b>E</b>: Rentabilidad - <b>L</b>: Liquidez - <b>S</b>: Sensibilidad al riesgo", styles["Normal"]))
    story.append(Spacer(1, 10))

    # Secciones del análisis CAMELS
    for letra in ["C", "A", "M", "E", "L", "S"]:
        titulo = analisis[letra]["titulo"]
        resumen = analisis[letra]["descripcion"]
        indicadores = analisis[letra]["indicadores"]  # Lista de dicts: {"nombre":..., "valor":..., "interpretacion":...}

        story.append(Paragraph(f"{letra} - {titulo}", styles["Seccion"]))
        story.append(Paragraph(resumen, styles["NormalJustify"]))

        # Tabla de indicadores
        if indicadores:
            data = [["Indicador", "Valor", "Interpretación"]]
            for ind in indicadores:
                data.append([ind["nombre"], f'{ind["valor"]}%', ind["interpretacion"]])

            table = Table(data, colWidths=[180, 80, 260])
            table.setStyle(TableStyle([
                ("BACKGROUND", (0, 0), (-1, 0), colors.lightblue),
                ("TEXTCOLOR", (0, 0), (-1, 0), colors.whitesmoke),
                ("ALIGN", (1, 1), (-1, -1), "CENTER"),
                ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                ("FONTSIZE", (0, 0), (-1, -1), 9),
                ("BOTTOMPADDING", (0, 0), (-1, 0), 8),
                ("BACKGROUND", (0, 1), (-1, -1), colors.beige),
                ("GRID", (0, 0), (-1, -1), 0.5, colors.grey),
            ]))
            story.append(table)
            story.append(Spacer(1, 12))

    # Conclusión general
    story.append(Paragraph("Conclusión General", styles["Seccion"]))
    story.append(Paragraph("La entidad presenta un nivel de riesgo moderado. Es confiable para inversiones a corto plazo, aunque se recomienda monitorear la morosidad.", styles["NormalJustify"]))
    #story.append(Paragraph(analisis["conclusion"], styles["NormalJustify"]))

    # Footer
    story.append(Spacer(1, 18))
    story.append(Paragraph("Este documento tiene fines informativos y no constituye una recomendación directa de inversión.", styles["Normal"]))

    doc.build(story)
    return nombre_archivo
