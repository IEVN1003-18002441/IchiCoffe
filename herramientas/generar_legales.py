"""Genera los PDF de Términos y condiciones y Aviso de privacidad
a partir de frontend/public/assets/legal/legales.json (el mismo texto que muestra la tienda).

Uso (desde la carpeta del proyecto, con el entorno del backend activado):
    python herramientas/generar_legales.py
"""
import json
import os

from reportlab.lib import colors
from reportlab.lib.pagesizes import letter
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import mm
from reportlab.platypus import KeepTogether, Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LEGAL = os.path.join(RAIZ, 'frontend', 'public', 'assets', 'legal')
LOGO = os.path.join(RAIZ, 'frontend', 'public', 'assets', 'marca', 'logo.png')

TINTA = colors.HexColor('#191919')
TINTA2 = colors.HexColor('#666666')
REJILLA = colors.HexColor('#E6E6E6')
ACENTO = colors.HexColor('#D9381E')
ANCHO, ALTO = letter
MARGEN = 20 * mm

st_h2 = ParagraphStyle('h2', fontName='Helvetica-Bold', fontSize=11.5, leading=15, textColor=TINTA, spaceBefore=10, spaceAfter=4)
st_p = ParagraphStyle('p', fontName='Helvetica', fontSize=10, leading=15, textColor=TINTA, spaceAfter=5)
st_res = ParagraphStyle('res', fontName='Helvetica', fontSize=10.5, leading=16, textColor=TINTA2)
st_demo = ParagraphStyle('demo', fontName='Helvetica', fontSize=8.5, leading=12, textColor=TINTA2)


def generar(doc_datos, actualizado, aviso_demo, archivo):
    def encabezado(c, d):
        c.saveState()
        top = ALTO - 14 * mm
        if os.path.exists(LOGO):
            c.drawImage(LOGO, MARGEN, top - 13 * mm, 13 * mm, 13 * mm, mask='auto', preserveAspectRatio=True)
        c.setFont('Helvetica-Bold', 9)
        c.setFillColor(TINTA)
        c.drawString(MARGEN + 16 * mm, top - 5.5 * mm, 'Ichi Coffee')
        c.setFont('Helvetica', 8)
        c.setFillColor(TINTA2)
        c.drawString(MARGEN + 16 * mm, top - 10 * mm, 'Café de especialidad · León, Gto.')
        c.drawRightString(ANCHO - MARGEN, top - 7.5 * mm, doc_datos['titulo'])
        c.setStrokeColor(ACENTO)
        c.setLineWidth(1)
        c.line(MARGEN, top - 16 * mm, MARGEN + 18 * mm, top - 16 * mm)
        c.setStrokeColor(REJILLA)
        c.line(MARGEN + 18 * mm, top - 16 * mm, ANCHO - MARGEN, top - 16 * mm)
        c.setFont('Helvetica', 7.5)
        c.drawString(MARGEN, 10 * mm, f"Última actualización: {actualizado}")
        c.drawRightString(ANCHO - MARGEN, 10 * mm, f"Página {d.page}")
        c.restoreState()

    doc = SimpleDocTemplate(archivo, pagesize=letter, leftMargin=MARGEN, rightMargin=MARGEN,
                            topMargin=36 * mm, bottomMargin=20 * mm, title=f"Ichi Coffee · {doc_datos['titulo']}", author='Ichi Coffee')
    h = [Paragraph(doc_datos['titulo'], ParagraphStyle('h1', fontName='Helvetica-Bold', fontSize=20, leading=24, textColor=TINTA)),
         Spacer(1, 4),
         Paragraph(f"Última actualización: {actualizado}", st_demo),
         Spacer(1, 8),
         Paragraph(doc_datos['resumen'], st_res),
         Spacer(1, 8)]
    caja = Table([[Paragraph(f"<b>Nota:</b> {aviso_demo}", st_demo)]], colWidths=[ANCHO - 2 * MARGEN])
    caja.setStyle(TableStyle([('BACKGROUND', (0, 0), (-1, -1), colors.HexColor('#F7F7F7')),
                              ('LINEBEFORE', (0, 0), (0, -1), 2, ACENTO),
                              ('LEFTPADDING', (0, 0), (-1, -1), 8), ('TOPPADDING', (0, 0), (-1, -1), 6), ('BOTTOMPADDING', (0, 0), (-1, -1), 6)]))
    h += [caja, Spacer(1, 6)]
    for s in doc_datos['secciones']:
        h.append(KeepTogether([Paragraph(s['titulo'], st_h2), Paragraph(s['parrafos'][0], st_p)]))
        for p in s['parrafos'][1:]:
            h.append(Paragraph(p, st_p))
    doc.build(h, onFirstPage=encabezado, onLaterPages=encabezado)


if __name__ == '__main__':
    with open(os.path.join(LEGAL, 'legales.json'), encoding='utf-8') as f:
        datos = json.load(f)
    for clave in ('terminos', 'privacidad'):
        destino = os.path.join(RAIZ, 'frontend', 'public', datos[clave]['pdf'])
        generar(datos[clave], datos['actualizado'], datos['aviso_demo'], destino)
        print('Listo:', destino)
