"""Reporte ejecutivo en PDF con ReportLab: portada con KPIs, hallazgos,
gráficas (ventas por día, canal, sucursal, productos, categorías) y tablas."""
import os
from io import BytesIO

from reportlab.graphics.charts.barcharts import HorizontalBarChart, VerticalBarChart
from reportlab.graphics.charts.linecharts import HorizontalLineChart
from reportlab.graphics.charts.piecharts import Pie
from reportlab.graphics.shapes import Circle, Drawing, Rect, String
from reportlab.lib import colors
from reportlab.lib.enums import TA_LEFT
from reportlab.lib.pagesizes import letter
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import mm
from reportlab.platypus import (Image, KeepTogether, PageBreak, Paragraph, SimpleDocTemplate, Spacer, Table,
                                TableStyle)

from helpers.reportes import MESES, dinero, fecha_corta

# Paleta neutra de reporte: tinta casi negra, grises para ejes y tablas y un solo azul para los datos
# (colores categóricos validados para daltonismo; el bermellón de la marca solo como acento fino).
TINTA = colors.HexColor('#191919')
TINTA2 = colors.HexColor('#666666')
EJE = colors.HexColor('#C2C2C2')
REJILLA = colors.HexColor('#E6E6E6')
FONDO_TH = colors.HexColor('#F3F4F6')
ZEBRA = colors.HexColor('#FAFAFA')
SUAVE = colors.HexColor('#F7F7F7')
AZUL = colors.HexColor('#257DE0')      # serie 1
NARANJA = colors.HexColor('#F47230')   # serie 2
SUBE = '#006C10'                       # texto de variación positiva
BAJA = '#DC3C3D'                       # texto de variación negativa
ACENTO = colors.HexColor('#D9381E')    # bermellón de la marca (solo líneas finas)
# nombres que usa el resto del archivo
CAFE = TINTA
CAFE_CLARO = AZUL
CREMA = ZEBRA
KRAFT = AZUL
MATCHA = AZUL
SHU = ACENTO
GRIS = TINTA2
TEXTO = TINTA
LINEA = REJILLA
SERIES = [AZUL, NARANJA]
LOGO = os.path.join(os.path.dirname(__file__), 'logo.png')

ANCHO, ALTO = letter
MARGEN = 16 * mm
UTIL = ANCHO - 2 * MARGEN

st_h1 = ParagraphStyle('h1', fontName='Helvetica-Bold', fontSize=13, textColor=CAFE, spaceBefore=4, spaceAfter=6)
st_txt = ParagraphStyle('txt', fontName='Helvetica', fontSize=9.5, leading=14, textColor=TEXTO)
st_bullet = ParagraphStyle('bul', parent=st_txt, leftIndent=12, bulletIndent=2, spaceAfter=3)
st_nota = ParagraphStyle('nota', fontName='Helvetica-Oblique', fontSize=7.5, textColor=GRIS, leading=10)
st_celda = ParagraphStyle('celda', fontName='Helvetica', fontSize=8.5, leading=10.5, textColor=TEXTO, alignment=TA_LEFT)


def _miles(v):
    return f"{v:,.0f}"


def _corto_dinero(v):
    return f"${v/1000:,.1f}k" if v >= 10000 else f"${v:,.0f}"


# ---------------------------------------------------------------- páginas
def _pie_pagina(c, doc, datos):
    c.saveState()
    c.setStrokeColor(LINEA)
    c.line(MARGEN, 12 * mm, ANCHO - MARGEN, 12 * mm)
    c.setFont('Helvetica', 7.5)
    c.setFillColor(GRIS)
    c.drawString(MARGEN, 8 * mm, f"Ichi Coffee · Reporte ejecutivo · {fecha_corta(datos['desde'])} – {fecha_corta(datos['hasta'])}")
    c.drawRightString(ANCHO - MARGEN, 8 * mm, f"Página {doc.page}")
    c.restoreState()


def _primera(c, doc, datos):
    """Encabezado claro: logo, título, periodo y una línea fina de la marca."""
    c.saveState()
    top = ALTO - MARGEN
    if os.path.exists(LOGO):
        c.drawImage(LOGO, MARGEN, top - 24 * mm, 24 * mm, 24 * mm, mask='auto', preserveAspectRatio=True)
    x = MARGEN + 30 * mm
    c.setFillColor(TINTA2)
    c.setFont('Helvetica-Bold', 8)
    c.drawString(x, top - 5 * mm, 'ICHI COFFEE  ·  LEÓN, GTO.')
    c.setFillColor(TINTA)
    c.setFont('Helvetica-Bold', 21)
    c.drawString(x, top - 13.5 * mm, 'Reporte ejecutivo de ventas')
    c.setFont('Helvetica', 10)
    c.drawString(x, top - 19.5 * mm, f"{fecha_corta(datos['desde'])} – {fecha_corta(datos['hasta'])}  ({datos['dias']} días)  ·  {datos['sucursal']}")
    c.setFillColor(TINTA2)
    c.setFont('Helvetica', 7.5)
    c.drawString(x, top - 24.5 * mm, f"Generado el {datos['generado'].strftime('%d/%m/%Y a las %H:%M')}  ·  "
                                     f"Comparado con {fecha_corta(datos['previo_desde'])} – {fecha_corta(datos['previo_hasta'])}")
    c.setStrokeColor(ACENTO)
    c.setLineWidth(1.2)
    c.line(MARGEN, top - 29 * mm, MARGEN + 22 * mm, top - 29 * mm)
    c.setStrokeColor(REJILLA)
    c.setLineWidth(0.6)
    c.line(MARGEN + 22 * mm, top - 29 * mm, ANCHO - MARGEN, top - 29 * mm)
    c.restoreState()
    _pie_pagina(c, doc, datos)


# ---------------------------------------------------------------- piezas
def _tarjetas(datos):
    k, cam = datos['kpis'], datos['cambios']
    items = [
        ('VENTAS TOTALES', dinero(k['ventas']), cam['ventas'], True),
        ('PEDIDOS', _miles(k['pedidos']), cam['pedidos'], False),
        ('TICKET PROMEDIO', dinero(k['ticket_promedio']), cam['ticket_promedio'], False),
        ('MARGEN BRUTO', f"{k['margen_pct']:.1f}%", cam['margen_bruto'], False),
    ]
    celdas = []
    for etiqueta, valor, cambio, principal in items:
        if cambio is None:
            txt, col = 'sin periodo previo', '#666666'
        elif cambio >= 0:
            txt, col = f"+{cambio:.1f}% vs. periodo anterior", SUBE
        else:
            txt, col = f"−{abs(cambio):.1f}% vs. periodo anterior", BAJA
        celdas.append([
            Paragraph(f"<b>{etiqueta}</b>", ParagraphStyle('k1', fontName='Helvetica', fontSize=7, leading=9, textColor=GRIS)),
            Spacer(1, 4),
            Paragraph(valor, ParagraphStyle('k2', fontName='Helvetica-Bold', fontSize=17, leading=20,
                                            textColor=TINTA)),
            Spacer(1, 3),
            Paragraph(txt, ParagraphStyle('k3', fontName='Helvetica', fontSize=7.5, leading=9, textColor=colors.HexColor(col))),
        ])
    t = Table([celdas], colWidths=[UTIL / 4] * 4)
    t.setStyle(TableStyle([
        ('BOX', (0, 0), (0, 0), 0.6, LINEA), ('BOX', (1, 0), (1, 0), 0.6, LINEA),
        ('BOX', (2, 0), (2, 0), 0.6, LINEA), ('BOX', (3, 0), (3, 0), 0.6, LINEA),
        ('BACKGROUND', (0, 0), (-1, -1), colors.white), ('VALIGN', (0, 0), (-1, -1), 'TOP'),
        ('LEFTPADDING', (0, 0), (-1, -1), 9), ('TOPPADDING', (0, 0), (-1, -1), 8), ('BOTTOMPADDING', (0, 0), (-1, -1), 8),
    ]))
    return t


def _mini_kpis(datos):
    k = datos['kpis']
    items = [('Unidades vendidas', _miles(k['unidades'])), ('Ingresos por envío', dinero(k['envios'])),
             ('Cancelación', f"{k['tasa_cancelacion']:.1f}%"), ('Costo de mermas', dinero(k['costo_mermas']))]
    fila = [Paragraph(f"<font size=7 color='#666666'>{a}</font><br/><font name='Helvetica-Bold' size=11 color='#191919'>{b}</font>", st_txt)
            for a, b in items]
    t = Table([fila], colWidths=[UTIL / 4] * 4)
    t.setStyle(TableStyle([('BACKGROUND', (0, 0), (-1, -1), SUAVE), ('LEFTPADDING', (0, 0), (-1, -1), 8),
                           ('TOPPADDING', (0, 0), (-1, -1), 6), ('BOTTOMPADDING', (0, 0), (-1, -1), 6),
                           ('LINEAFTER', (0, 0), (-2, -1), 0.6, colors.white)]))
    return t


def _titulo_grafica(d, texto, y):
    d.add(String(0, y, texto, fontName='Helvetica-Bold', fontSize=9.5, fillColor=CAFE))


def _grafica_linea(datos, ancho, alto=62 * mm):
    serie = datos['ventas_diarias']
    d = Drawing(ancho, alto)
    _titulo_grafica(d, 'Ventas por día', alto - 10)
    if not serie:
        return d
    g = HorizontalLineChart()
    g.x, g.y, g.width, g.height = 34, 22, ancho - 44, alto - 44
    g.data = [[x['ventas'] for x in serie]]
    salto = max(1, len(serie) // 8)
    g.categoryAxis.categoryNames = [f"{x['fecha'].day} {MESES[x['fecha'].month - 1]}" if i % salto == 0 else '' for i, x in enumerate(serie)]
    g.categoryAxis.labels.fontSize = 6.5
    g.categoryAxis.labels.fontName = 'Helvetica'
    g.categoryAxis.labels.fillColor = GRIS
    g.categoryAxis.strokeColor = EJE
    g.categoryAxis.tickDown = 0
    maximo = max(x['ventas'] for x in serie) or 1
    g.valueAxis.valueMin = 0
    g.valueAxis.valueMax = maximo * 1.15
    g.valueAxis.valueStep = _paso(maximo * 1.15)
    g.valueAxis.labels.fontSize = 6.5
    g.valueAxis.labels.fontName = 'Helvetica'
    g.valueAxis.labels.fillColor = GRIS
    g.valueAxis.labelTextFormat = lambda v: _corto_dinero(v)
    g.valueAxis.strokeColor = colors.white
    g.valueAxis.visibleGrid = True
    g.valueAxis.gridStrokeColor = LINEA
    g.valueAxis.gridStrokeWidth = 0.4
    g.lines[0].strokeColor = AZUL
    g.lines[0].strokeWidth = 2
    d.add(g)
    # promedio diario
    prom = sum(x['ventas'] for x in serie) / len(serie)
    y = g.y + g.height * prom / g.valueAxis.valueMax
    from reportlab.graphics.shapes import Line
    d.add(Line(g.x, y, g.x + g.width, y, strokeColor=TINTA2, strokeWidth=0.7, strokeDashArray=[3, 2]))
    d.add(String(g.x + g.width - 2, y + 3, f"promedio {_corto_dinero(prom)}/día", fontName='Helvetica', fontSize=6.5,
                 fillColor=TINTA2, textAnchor='end'))
    return d


def _paso(maximo):
    for p in (50, 100, 200, 250, 500, 1000, 2000, 2500, 5000, 10000, 20000, 50000):
        if maximo / p <= 6:
            return p
    return maximo / 5


def _grafica_dona(datos, ancho, alto=62 * mm):
    d = Drawing(ancho, alto)
    _titulo_grafica(d, 'Ventas por canal', alto - 10)
    canales = datos['por_canal']
    if not canales:
        return d
    total = sum(c['ventas'] for c in canales) or 1
    p = Pie()
    tam = min(ancho * 0.48, alto - 30)
    p.x, p.y, p.width, p.height = 4, (alto - 14 - tam) / 2, tam, tam
    p.data = [c['ventas'] for c in canales]
    p.labels = None
    p.innerRadiusFraction = 0.58
    p.slices.strokeColor = colors.white
    p.slices.strokeWidth = 1.5
    for i in range(len(canales)):
        p.slices[i].fillColor = SERIES[i % len(SERIES)]
    d.add(p)
    cx, cy = p.x + tam / 2, p.y + tam / 2
    d.add(String(cx, cy - 2, _corto_dinero(total), fontName='Helvetica-Bold', fontSize=9, fillColor=TINTA, textAnchor='middle'))
    d.add(String(cx, cy - 11, 'total', fontName='Helvetica', fontSize=6.5, fillColor=GRIS, textAnchor='middle'))
    y = p.y + tam - 8
    for i, c in enumerate(canales):
        color = SERIES[i % len(SERIES)]
        x0 = tam + 14
        d.add(Circle(x0 + 3, y + 3, 3, fillColor=color, strokeColor=None))
        d.add(String(x0 + 10, y, c['canal'], fontName='Helvetica-Bold', fontSize=7.5, fillColor=TEXTO))
        d.add(String(x0 + 10, y - 10, f"{c['ventas'] / total * 100:.0f}%  ·  {dinero(c['ventas'])}", fontName='Helvetica',
                     fontSize=7, fillColor=GRIS))
        d.add(String(x0 + 10, y - 19, f"{c['pedidos']} pedidos", fontName='Helvetica', fontSize=7, fillColor=GRIS))
        y -= 34
    return d


def _grafica_barras_h(titulo, etiquetas, valores, ancho, color, formato, alto=None):
    n = max(len(etiquetas), 1)
    alto = alto or (22 + n * 12.5)
    d = Drawing(ancho, alto)
    _titulo_grafica(d, titulo, alto - 10)
    if not valores:
        return d
    g = HorizontalBarChart()
    g.x, g.y, g.width, g.height = 112, 4, ancho - 150, alto - 22
    g.data = [list(reversed(valores))]
    g.categoryAxis.categoryNames = [e if len(e) <= 26 else e[:25] + '…' for e in reversed(etiquetas)]
    g.categoryAxis.labels.fontSize = 7
    g.categoryAxis.labels.fontName = 'Helvetica'
    g.categoryAxis.labels.fillColor = TEXTO
    g.categoryAxis.labels.dx = -4
    g.categoryAxis.strokeColor = EJE
    g.categoryAxis.tickLeft = 0
    g.valueAxis.visible = False
    g.valueAxis.valueMin = 0
    g.valueAxis.valueMax = max(valores) * 1.05 or 1
    g.bars[0].fillColor = color
    g.bars[0].strokeColor = None
    g.barWidth = 8
    g.groupSpacing = 3
    g.barLabelFormat = formato
    g.barLabels.fontSize = 7
    g.barLabels.fontName = 'Helvetica'
    g.barLabels.fillColor = TEXTO
    g.barLabels.boxAnchor = 'w'
    g.barLabels.dx = 3
    d.add(g)
    return d


def _grafica_columnas(titulo, etiquetas, valores, ancho, color, alto=62 * mm):
    d = Drawing(ancho, alto)
    _titulo_grafica(d, titulo, alto - 10)
    if not valores:
        return d
    g = VerticalBarChart()
    g.x, g.y, g.width, g.height = 34, 20, ancho - 44, alto - 46
    g.data = [valores]
    g.categoryAxis.categoryNames = etiquetas
    g.categoryAxis.labels.fontSize = 7
    g.categoryAxis.labels.fontName = 'Helvetica'
    g.categoryAxis.labels.fillColor = TEXTO
    g.categoryAxis.strokeColor = EJE
    maximo = max(valores) * 1.18 or 1
    g.valueAxis.valueMin = 0
    g.valueAxis.valueMax = maximo
    g.valueAxis.valueStep = _paso(maximo)
    g.valueAxis.labels.fontSize = 6.5
    g.valueAxis.labels.fontName = 'Helvetica'
    g.valueAxis.labels.fillColor = GRIS
    g.valueAxis.labelTextFormat = lambda v: _corto_dinero(v)
    g.valueAxis.strokeColor = colors.white
    g.valueAxis.visibleGrid = True
    g.valueAxis.gridStrokeColor = LINEA
    g.valueAxis.gridStrokeWidth = 0.4
    g.bars[0].fillColor = color
    g.bars[0].strokeColor = None
    g.barWidth = 10
    g.barLabelFormat = lambda v: _corto_dinero(v)
    g.barLabels.fontSize = 7
    g.barLabels.fontName = 'Helvetica'
    g.barLabels.nudge = 7
    d.add(g)
    return d


def _tabla(encabezados, filas, anchos, alinear_derecha=(), totales=None):
    datos = [[Paragraph(f"<b>{h}</b>", ParagraphStyle('th', parent=st_celda, textColor=TINTA,
                                                        alignment=2 if i in alinear_derecha else 0)) for i, h in enumerate(encabezados)]]
    for f in filas:
        datos.append([Paragraph(str(v), ParagraphStyle('td', parent=st_celda, alignment=2 if i in alinear_derecha else 0))
                      for i, v in enumerate(f)])
    if totales:
        datos.append([Paragraph(f"<b>{v}</b>", ParagraphStyle('tt', parent=st_celda, alignment=2 if i in alinear_derecha else 0))
                      for i, v in enumerate(totales)])
    t = Table(datos, colWidths=anchos, repeatRows=1)
    estilo = [
        ('BACKGROUND', (0, 0), (-1, 0), FONDO_TH),
        ('LINEBELOW', (0, 0), (-1, 0), 0.8, EJE),
        ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
        ('TOPPADDING', (0, 0), (-1, -1), 3), ('BOTTOMPADDING', (0, 0), (-1, -1), 3),
        ('LINEBELOW', (0, 1), (-1, -1), 0.4, LINEA),
    ]
    for r in range(1, len(filas) + 1):
        if r % 2 == 0:
            estilo.append(('BACKGROUND', (0, r), (-1, r), CREMA))
    if totales:
        estilo.append(('LINEABOVE', (0, -1), (-1, -1), 0.9, TINTA))
    t.setStyle(TableStyle(estilo))
    return t


def _seccion(titulo, *contenido):
    return KeepTogether([Paragraph(titulo, st_h1), *contenido, Spacer(1, 8)])


# ---------------------------------------------------------------- documento
def generar_pdf(datos):
    salida = BytesIO()
    doc = SimpleDocTemplate(salida, pagesize=letter, leftMargin=MARGEN, rightMargin=MARGEN,
                            topMargin=MARGEN, bottomMargin=18 * mm,
                            title='Ichi Coffee · Reporte ejecutivo', author='Ichi Coffee')
    k = datos['kpis']
    h = []
    h.append(Spacer(1, 32 * mm))
    h.append(_tarjetas(datos))
    h.append(Spacer(1, 6))
    h.append(_mini_kpis(datos))
    h.append(Spacer(1, 10))

    h.append(Paragraph('Resumen ejecutivo', st_h1))
    for frase in datos['hallazgos']:
        h.append(Paragraph(frase, st_bullet, bulletText='•'))
    h.append(Spacer(1, 8))

    mitad = (UTIL - 8) / 2
    fila = Table([[_grafica_linea(datos, UTIL * 0.6 - 4), _grafica_dona(datos, UTIL * 0.4 - 4)]],
                 colWidths=[UTIL * 0.6, UTIL * 0.4])
    fila.setStyle(TableStyle([('LEFTPADDING', (0, 0), (-1, -1), 0), ('RIGHTPADDING', (0, 0), (-1, -1), 0),
                              ('VALIGN', (0, 0), (-1, -1), 'TOP')]))
    h.append(fila)

    # ---- Página 2: sucursales, categorías y productos
    h.append(PageBreak())
    suc = datos['por_sucursal']
    cat = datos['por_categoria']
    fila = Table([[_grafica_columnas('Ventas por sucursal', [s['sucursal'] for s in suc], [s['ventas'] for s in suc], mitad, AZUL),
                   _grafica_columnas('Ventas por categoría', [c['categoria'] for c in cat], [c['ventas'] for c in cat], mitad, AZUL)]],
                 colWidths=[mitad + 4, mitad + 4])
    fila.setStyle(TableStyle([('LEFTPADDING', (0, 0), (-1, -1), 0), ('RIGHTPADDING', (0, 0), (-1, -1), 0)]))
    h.append(_seccion('Desempeño por sucursal y categoría', fila))

    if suc:
        total = sum(s['ventas'] for s in suc) or 1
        filas = [[s['sucursal'], _miles(s['pedidos']), dinero(s['ventas']),
                  dinero(s['ventas'] / s['pedidos']) if s['pedidos'] else '—', f"{s['ventas'] / total * 100:.1f}%"] for s in suc]
        h.append(_tabla(['Sucursal', 'Pedidos', 'Ventas', 'Ticket promedio', 'Participación'], filas,
                        [UTIL * 0.32, UTIL * 0.14, UTIL * 0.18, UTIL * 0.18, UTIL * 0.18], (1, 2, 3, 4),
                        ['Total', _miles(sum(s['pedidos'] for s in suc)), dinero(sum(s['ventas'] for s in suc)), '', '100%']))
        h.append(Spacer(1, 12))

    top = datos['top_productos']
    if top:
        graf = _grafica_barras_h('Top 10 productos (unidades)', [p['producto'] for p in top], [p['unidades'] for p in top],
                                 UTIL, MATCHA, '%d')
        filas = [[str(i + 1), p['producto'], _miles(p['unidades']), dinero(p['ventas'])] for i, p in enumerate(top)]
        h.append(KeepTogether([Paragraph('Productos más vendidos', st_h1), graf]))
        h.append(Spacer(1, 4))
        h.append(_tabla(['#', 'Producto', 'Unidades', 'Ventas'], filas,
                        [UTIL * 0.07, UTIL * 0.53, UTIL * 0.18, UTIL * 0.22], (0, 2, 3)))
        h.append(Spacer(1, 8))

    # ---- Operación (insumos, mermas, stock)
    consumo = datos['consumo'][:10]
    if consumo:
        graf = _grafica_barras_h('Insumos con mayor costo consumido', [c['insumo'] for c in consumo], [c['costo'] for c in consumo],
                                 UTIL, CAFE_CLARO, lambda v: dinero(v))
        filas = [[c['insumo'], c['clase'], f"{c['consumido']:,.0f} {c['unidad']}", dinero(c['costo'])] for c in consumo]
        h.append(_seccion('Consumo de insumos (clasificación ABC)', graf, Spacer(1, 4),
                          _tabla(['Insumo', 'Clase', 'Consumido', 'Costo'], filas,
                                 [UTIL * 0.45, UTIL * 0.12, UTIL * 0.2, UTIL * 0.23], (1, 2, 3),
                                 ['Total (top 10)', '', '', dinero(sum(c['costo'] for c in consumo))])))

    mermas = datos['mermas']
    if mermas:
        filas = [[m['fecha'].strftime('%d/%m/%Y'), m['sucursal'], m['articulo'], f"{m['cantidad']:,.0f} {m['unidad']}",
                  dinero(m['costo']), m['motivo']] for m in mermas]
        tabla = _tabla(['Fecha', 'Sucursal', 'Artículo', 'Cantidad', 'Costo', 'Motivo'], filas,
                       [UTIL * 0.12, UTIL * 0.14, UTIL * 0.2, UTIL * 0.12, UTIL * 0.12, UTIL * 0.3], (3, 4),
                       ['Total', '', '', '', dinero(sum(m['costo'] for m in mermas)), ''])
    else:
        tabla = Paragraph('Sin mermas registradas en el periodo.', st_txt)
    h.append(_seccion('Mermas', tabla))

    alertas = datos['alertas']
    if alertas:
        filas = [[a['sucursal'], a['articulo'], a['clase'], f"{a['stock']:,.0f} {a['unidad']}", f"{a['minimo']:,.0f} {a['unidad']}",
                  f"<b>{max(a['minimo'] - a['stock'], 0):,.0f} {a['unidad']}</b>"] for a in alertas]
        tabla = _tabla(['Sucursal', 'Artículo', 'Clase', 'Stock', 'Mínimo', 'Faltante'], filas,
                       [UTIL * 0.17, UTIL * 0.33, UTIL * 0.1, UTIL * 0.13, UTIL * 0.13, UTIL * 0.14], (2, 3, 4, 5))
    else:
        tabla = Paragraph('Todo el inventario está arriba del stock mínimo.', st_txt)
    nota = Paragraph('Notas: las ventas incluyen el costo de envío y excluyen pedidos cancelados. El margen bruto se estima como '
                       'ventas de productos menos el costo de insumos y piezas vendidas, tomado del Kardex. Las variaciones se '
                       f"comparan con el periodo anterior de la misma duración ({fecha_corta(datos['previo_desde'])} – "
                       f"{fecha_corta(datos['previo_hasta'])}).", st_nota)
    h.append(_seccion('Alertas de inventario (al día de hoy)', tabla, Spacer(1, 10), nota))

    doc.build(h, onFirstPage=lambda c, d: _primera(c, d, datos), onLaterPages=lambda c, d: _pie_pagina(c, d, datos))
    salida.seek(0)
    return salida
