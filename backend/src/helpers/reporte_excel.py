"""Reporte en Excel (.xlsx) con openpyxl: hoja de resumen con KPIs y gráficas,
y una hoja por tabla con formato, filtros y totales con fórmulas."""
import os
from io import BytesIO

from openpyxl import Workbook
from openpyxl.chart import BarChart, DoughnutChart, LineChart, Reference
from openpyxl.chart.label import DataLabelList
from openpyxl.chart.series import SeriesLabel
from openpyxl.drawing.image import Image as XLImage
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter

from helpers.reportes import MESES, fecha_corta

# Paleta neutra de reporte (misma que el PDF): tinta oscura, grises y un azul para los datos
TINTA = '191919'
CAFE = TINTA           # títulos
CAFE_CLARO = 'F3F4F6'  # fondo de encabezados de tabla
CREMA = 'FAFAFA'       # renglones alternos
KRAFT = '666666'       # texto secundario
MATCHA = '006C10'      # variación positiva
SHU = 'DC3C3D'         # variación negativa / faltantes
GRIS = '666666'
AZUL = '257DE0'
NARANJA = 'F47230'
SERIES = [AZUL, NARANJA]

FUENTE = 'Arial'
DINERO = '"$"#,##0.00'
DINERO0 = '"$"#,##0'
ENTERO = '#,##0'
DECIMAL = '#,##0.0'
PCT = '0.0%'
borde_fino = Border(bottom=Side(style='thin', color='E5DED3'))
LOGO = os.path.join(os.path.dirname(__file__), 'logo.png')


def _encabezado_hoja(ws, titulo, datos, columnas):
    """Banda café con el título de la hoja y el periodo."""
    ultima = get_column_letter(columnas + 1)
    for fila in (1, 2, 3):
        for col in range(1, columnas + 2):
            ws.cell(fila, col).fill = PatternFill('solid', fgColor='FFFFFF')
    for col in range(2, columnas + 2):
        ws.cell(3, col).border = Border(bottom=Side(style='thin', color='C2C2C2'))
    ws['B2'] = titulo
    ws['B2'].font = Font(name=FUENTE, size=16, bold=True, color=TINTA)
    ws['B3'] = f"{fecha_corta(datos['desde'])} – {fecha_corta(datos['hasta'])}  ·  {datos['sucursal']}"
    ws['B3'].font = Font(name=FUENTE, size=10, color=KRAFT)
    ws.row_dimensions[2].height = 26
    ws.column_dimensions['A'].width = 2
    ws.sheet_view.showGridLines = False
    return ultima


def _tabla(ws, fila, encabezados, filas, formatos, anchos, totales=None):
    """Escribe una tabla con encabezado, renglones alternados, filtro y fila de totales.
    totales: dict {índice_columna: 'SUM' | texto}."""
    for j, (texto, ancho) in enumerate(zip(encabezados, anchos)):
        c = ws.cell(fila, j + 2, texto)
        c.font = Font(name=FUENTE, bold=True, color=TINTA, size=10)
        c.fill = PatternFill('solid', fgColor=CAFE_CLARO)
        c.border = Border(bottom=Side(style='thin', color='C2C2C2'))
        c.alignment = Alignment(horizontal='center' if j else 'left', vertical='center', wrap_text=True)
        ws.column_dimensions[get_column_letter(j + 2)].width = ancho
    ws.row_dimensions[fila].height = 22
    for i, valores in enumerate(filas):
        r = fila + 1 + i
        for j, v in enumerate(valores):
            c = ws.cell(r, j + 2, v)
            c.font = Font(name=FUENTE, size=10)
            c.border = borde_fino
            if formatos[j]:
                c.number_format = formatos[j]
            if i % 2:
                c.fill = PatternFill('solid', fgColor=CREMA)
    primera, ultima_fila = fila + 1, fila + len(filas)
    if filas:
        ws.auto_filter.ref = f"B{fila}:{get_column_letter(len(encabezados) + 1)}{ultima_fila}"
    ws.freeze_panes = ws.cell(fila + 1, 2)
    if totales and filas:
        r = ultima_fila + 1
        for j in range(len(encabezados)):
            c = ws.cell(r, j + 2)
            c.font = Font(name=FUENTE, bold=True, size=10)
            c.border = Border(top=Side(style='medium', color=CAFE))
            regla = totales.get(j)
            if regla == 'SUM':
                col = get_column_letter(j + 2)
                c.value = f"=SUM({col}{primera}:{col}{ultima_fila})"
                c.number_format = formatos[j]
            elif regla:
                c.value = regla
    return primera, ultima_fila


def _estilo_grafica(ch, titulo, alto=7.5, ancho=15):
    ch.title = titulo
    ch.height, ch.width = alto, ancho
    ch.roundedCorners = False
    if ch.legend is not None:
        ch.legend.position = 'b'
        ch.legend.overlay = False
    return ch


def generar_excel(datos):
    wb = Workbook()
    k = datos['kpis']

    # ---------------- Hojas de datos ----------------
    ws_d = wb.active
    ws_d.title = 'Ventas diarias'
    _encabezado_hoja(ws_d, 'Ventas por día', datos, 4)
    filas = [[d['fecha'], f"{d['fecha'].day} {MESES[d['fecha'].month - 1]}", d['pedidos'], d['ventas']] for d in datos['ventas_diarias']]
    d_ini, d_fin = _tabla(ws_d, 5, ['Fecha', 'Día', 'Pedidos', 'Ventas'], filas,
                          ['d mmm yyyy', None, ENTERO, DINERO], [16, 10, 12, 16], {0: 'Total', 2: 'SUM', 3: 'SUM'})

    ws_c = wb.create_sheet('Canal y sucursal')
    _encabezado_hoja(ws_c, 'Ventas por canal y por sucursal', datos, 4)
    c_ini, c_fin = _tabla(ws_c, 5, ['Canal', 'Pedidos', 'Ventas', '% de ventas'],
                          [[x['canal'], x['pedidos'], x['ventas'], None] for x in datos['por_canal']],
                          [None, ENTERO, DINERO, PCT], [26, 12, 16, 14], {0: 'Total', 1: 'SUM', 2: 'SUM'})
    for r in range(c_ini, c_fin + 1):
        ws_c.cell(r, 5, f"=IFERROR(D{r}/SUM($D${c_ini}:$D${c_fin}),0)").number_format = PCT
    fila_s = c_fin + 4
    ws_c.cell(fila_s - 1, 2, 'Por sucursal').font = Font(name=FUENTE, bold=True, size=12, color=CAFE)
    s_ini, s_fin = _tabla(ws_c, fila_s, ['Sucursal', 'Pedidos', 'Ventas', 'Ticket promedio'],
                          [[x['sucursal'], x['pedidos'], x['ventas'], None] for x in datos['por_sucursal']],
                          [None, ENTERO, DINERO, DINERO], [26, 12, 16, 16], {0: 'Total', 1: 'SUM', 2: 'SUM'})
    for r in range(s_ini, s_fin + 1):
        ws_c.cell(r, 5, f"=IFERROR(D{r}/C{r},0)").number_format = DINERO
    ws_c.freeze_panes = None

    ws_p = wb.create_sheet('Productos')
    _encabezado_hoja(ws_p, 'Productos y categorías', datos, 4)
    p_ini, p_fin = _tabla(ws_p, 5, ['Producto (top 10)', 'Unidades', 'Ventas', 'Precio promedio'],
                          [[x['producto'], x['unidades'], x['ventas'], None] for x in datos['top_productos']],
                          [None, ENTERO, DINERO, DINERO], [34, 12, 16, 16], {0: 'Total top 10', 1: 'SUM', 2: 'SUM'})
    for r in range(p_ini, p_fin + 1):
        ws_p.cell(r, 5, f"=IFERROR(D{r}/C{r},0)").number_format = DINERO
    fila_cat = p_fin + 4
    ws_p.cell(fila_cat - 1, 2, 'Por categoría').font = Font(name=FUENTE, bold=True, size=12, color=CAFE)
    g_ini, g_fin = _tabla(ws_p, fila_cat, ['Categoría', 'Unidades', 'Ventas', '% de ventas'],
                          [[x['categoria'], x['unidades'], x['ventas'], None] for x in datos['por_categoria']],
                          [None, ENTERO, DINERO, PCT], [34, 12, 16, 16], {0: 'Total', 1: 'SUM', 2: 'SUM'})
    for r in range(g_ini, g_fin + 1):
        ws_p.cell(r, 5, f"=IFERROR(D{r}/SUM($D${g_ini}:$D${g_fin}),0)").number_format = PCT
    ws_p.freeze_panes = None

    ws_i = wb.create_sheet('Insumos')
    _encabezado_hoja(ws_i, 'Consumo de insumos (por ventas)', datos, 5)
    i_ini, i_fin = _tabla(ws_i, 5, ['Insumo', 'Clase ABC', 'Unidad', 'Consumido', 'Costo'],
                          [[x['insumo'], x['clase'], x['unidad'], x['consumido'], x['costo']] for x in datos['consumo']],
                          [None, None, None, DECIMAL, DINERO], [30, 11, 9, 14, 16], {0: 'Total', 4: 'SUM'})
    for r in range(i_ini, i_fin + 1):
        ws_i.cell(r, 3).alignment = Alignment(horizontal='center')

    ws_m = wb.create_sheet('Mermas')
    _encabezado_hoja(ws_m, 'Mermas registradas', datos, 6)
    m_ini, m_fin = _tabla(ws_m, 5, ['Fecha', 'Sucursal', 'Artículo', 'Cantidad', 'Costo', 'Motivo'],
                          [[x['fecha'], x['sucursal'], x['articulo'], f"{x['cantidad']:,.0f} {x['unidad']}", x['costo'], x['motivo']]
                           for x in datos['mermas']],
                          ['d mmm yyyy h:mm', None, None, None, DINERO, None], [18, 16, 24, 12, 13, 40], {0: 'Total', 4: 'SUM'})

    ws_a = wb.create_sheet('Alertas de stock')
    _encabezado_hoja(ws_a, 'Artículos en o bajo el mínimo (hoy)', datos, 6)
    a_ini, a_fin = _tabla(ws_a, 5, ['Sucursal', 'Artículo', 'Clase', 'Stock actual', 'Stock mínimo', 'Faltante'],
                          [[x['sucursal'], x['articulo'], x['clase'], x['stock'], x['minimo'], None] for x in datos['alertas']],
                          [None, None, None, DECIMAL, DECIMAL, DECIMAL], [16, 30, 8, 14, 14, 12])
    for r in range(a_ini, a_fin + 1):
        ws_a.cell(r, 7, f"=MAX(F{r}-E{r},0)").number_format = DECIMAL
        ws_a.cell(r, 5).font = Font(name=FUENTE, size=10, bold=True, color=SHU)
    if not datos['alertas']:
        ws_a['B6'] = 'Sin alertas: todo está arriba del mínimo.'
        ws_a['B6'].font = Font(name=FUENTE, italic=True, color=GRIS)

    # ---------------- Hoja de resumen (primera) ----------------
    ws = wb.create_sheet('Resumen', 0)
    ws.sheet_view.showGridLines = False
    ws.column_dimensions['A'].width = 2
    for col in range(2, 14):
        ws.column_dimensions[get_column_letter(col)].width = 12.5
    for fila in range(1, 6):
        ws.row_dimensions[fila].height = 18
        for col in range(1, 15):
            ws.cell(fila, col).fill = PatternFill('solid', fgColor='FFFFFF')
    for col in range(2, 14):
        ws.cell(5, col).border = Border(bottom=Side(style='medium', color='D9381E' if col < 4 else 'E6E6E6'))
    if os.path.exists(LOGO):
        img = XLImage(LOGO)
        img.width, img.height = 78, 78
        fondo = PatternFill('solid', fgColor='FFFFFF')
        for fila in range(1, 6):
            for col in (2, 3):
                ws.cell(fila, col).fill = fondo
        ws.add_image(img, 'B1')
    ws['D2'] = 'Reporte ejecutivo de ventas'
    ws['D2'].font = Font(name=FUENTE, size=20, bold=True, color=TINTA)
    ws['D4'] = (f"Periodo: {fecha_corta(datos['desde'])} – {fecha_corta(datos['hasta'])} ({datos['dias']} días)  ·  "
                f"{datos['sucursal']}  ·  Generado: {datos['generado'].strftime('%d/%m/%Y %H:%M')}")
    ws['D4'].font = Font(name=FUENTE, size=10, color=KRAFT)

    # Tarjetas de KPIs (2 columnas cada una). Los totales salen de las hojas con fórmulas.
    tot_ventas = f"'Ventas diarias'!E{d_fin + 1}"
    tot_pedidos = f"'Ventas diarias'!D{d_fin + 1}"
    tarjetas = [
        ('VENTAS TOTALES', f"={tot_ventas}" if datos['ventas_diarias'] else 0, DINERO0, datos['cambios']['ventas']),
        ('PEDIDOS', f"={tot_pedidos}" if datos['ventas_diarias'] else 0, ENTERO, datos['cambios']['pedidos']),
        ('TICKET PROMEDIO', f"=IFERROR({tot_ventas}/{tot_pedidos},0)", DINERO, datos['cambios']['ticket_promedio']),
        ('UNIDADES VENDIDAS', f"=SUM(Productos!C{g_ini}:C{g_fin})" if datos['por_categoria'] else 0, ENTERO, datos['cambios']['unidades']),
        ('MARGEN BRUTO*', k['margen_bruto'], DINERO0, datos['cambios']['margen_bruto']),
        ('COSTO DE MERMAS', f"=SUM(Mermas!F{m_ini}:F{m_fin})" if datos['mermas'] else 0, DINERO0, None),
    ]
    blanco = PatternFill('solid', fgColor='FFFFFF')
    marco = Side(style='thin', color='E5DED3')
    for n, (etiqueta, valor, formato, cambio) in enumerate(tarjetas):
        col = 2 + n * 2
        ws.merge_cells(start_row=7, start_column=col, end_row=7, end_column=col + 1)
        ws.merge_cells(start_row=8, start_column=col, end_row=8, end_column=col + 1)
        ws.merge_cells(start_row=9, start_column=col, end_row=9, end_column=col + 1)
        for r in (7, 8, 9):
            for cc in (col, col + 1):
                celda = ws.cell(r, cc)
                celda.fill = blanco
                celda.border = Border(left=marco if cc == col else None, right=marco if cc == col + 1 else None,
                                      top=marco if r == 7 else None,
                                      bottom=marco if r == 9 else None)
        ws.cell(7, col, etiqueta).font = Font(name=FUENTE, size=8, bold=True, color=GRIS)
        v = ws.cell(8, col, valor)
        v.font = Font(name=FUENTE, size=17, bold=True, color=CAFE)
        v.number_format = formato
        if cambio is None:
            texto, color = 'Periodo anterior sin datos' if etiqueta != 'COSTO DE MERMAS' else 'Pérdidas registradas', GRIS
        else:
            texto, color = (f"▲ +{cambio:.1f}% vs. periodo anterior", MATCHA) if cambio >= 0 else (f"▼ −{abs(cambio):.1f}% vs. periodo anterior", SHU)
        ws.cell(9, col, texto).font = Font(name=FUENTE, size=8, color=color)
        for r in (7, 8, 9):
            ws.cell(r, col).alignment = Alignment(horizontal='left', vertical='center', indent=1)
    ws.row_dimensions[8].height = 30

    ws['B11'] = 'Hallazgos clave'
    ws['B11'].font = Font(name=FUENTE, size=13, bold=True, color=CAFE)
    for i, frase in enumerate(datos['hallazgos']):
        c = ws.cell(12 + i, 2, f"•  {frase}")
        c.font = Font(name=FUENTE, size=10, color='374151')
    fila_graf = 13 + len(datos['hallazgos']) + 1
    ws.cell(fila_graf - 1, 2, 'Gráficas').font = Font(name=FUENTE, size=13, bold=True, color=CAFE)

    # ---------------- Gráficas ----------------
    if datos['ventas_diarias']:
        g = LineChart()
        _estilo_grafica(g, 'Ventas por día', 8, 24)
        g.add_data(Reference(ws_d, min_col=5, min_row=d_ini - 1, max_row=d_fin), titles_from_data=True)
        g.set_categories(Reference(ws_d, min_col=3, min_row=d_ini, max_row=d_fin))
        s = g.series[0]
        s.graphicalProperties.line.solidFill = AZUL
        s.graphicalProperties.line.width = 28000
        s.smooth = False
        g.y_axis.number_format = '"$"#,##0'
        g.y_axis.majorGridlines.spPr = None
        g.x_axis.delete = False
        g.y_axis.delete = False
        g.x_axis.tickLblSkip = max(1, len(datos['ventas_diarias']) // 10)
        g.legend = None
        ws.add_chart(g, f"B{fila_graf}")

    fila2 = fila_graf + 17
    if datos['por_canal']:
        g = DoughnutChart(holeSize=55)
        _estilo_grafica(g, 'Ventas por canal', 8, 11.5)
        g.add_data(Reference(ws_c, min_col=4, min_row=c_ini - 1, max_row=c_fin), titles_from_data=True)
        g.set_categories(Reference(ws_c, min_col=2, min_row=c_ini, max_row=c_fin))
        from openpyxl.chart.series import DataPoint
        for idx in range(c_fin - c_ini + 1):
            pt = DataPoint(idx=idx)
            pt.graphicalProperties.solidFill = SERIES[idx % len(SERIES)]
            g.series[0].dPt.append(pt)
        g.dataLabels = DataLabelList()
        g.dataLabels.showPercent = True
        g.dataLabels.showVal = False
        g.dataLabels.showCatName = False
        g.dataLabels.showSerName = False
        g.dataLabels.showLegendKey = False
        ws.add_chart(g, f"B{fila2}")

    if datos['por_sucursal']:
        g = BarChart()
        g.type = 'col'
        _estilo_grafica(g, 'Ventas por sucursal', 8, 12)
        g.add_data(Reference(ws_c, min_col=4, min_row=s_ini - 1, max_row=s_fin), titles_from_data=True)
        g.set_categories(Reference(ws_c, min_col=2, min_row=s_ini, max_row=s_fin))
        g.series[0].graphicalProperties.solidFill = AZUL
        g.y_axis.number_format = '"$"#,##0'
        g.x_axis.delete = False
        g.y_axis.delete = False
        g.legend = None
        ws.add_chart(g, f"H{fila2}")

    fila3 = fila2 + 17
    if datos['top_productos']:
        g = BarChart()
        g.type = 'bar'
        _estilo_grafica(g, 'Top 10 productos (unidades)', 11, 12)
        g.y_axis.majorGridlines = None
        g.add_data(Reference(ws_p, min_col=3, min_row=p_ini - 1, max_row=p_fin), titles_from_data=True)
        g.set_categories(Reference(ws_p, min_col=2, min_row=p_ini, max_row=p_fin))
        g.series[0].graphicalProperties.solidFill = AZUL
        g.x_axis.scaling.orientation = 'maxMin'     # el más vendido arriba
        g.x_axis.delete = False
        g.y_axis.delete = False
        g.legend = None
        ws.add_chart(g, f"B{fila3}")

    if datos['por_categoria']:
        g = BarChart()
        g.type = 'col'
        _estilo_grafica(g, 'Ventas por categoría', 10, 12)
        g.add_data(Reference(ws_p, min_col=4, min_row=g_ini - 1, max_row=g_fin), titles_from_data=True)
        g.set_categories(Reference(ws_p, min_col=2, min_row=g_ini, max_row=g_fin))
        g.series[0].graphicalProperties.solidFill = AZUL
        g.y_axis.number_format = '"$"#,##0'
        g.x_axis.delete = False
        g.y_axis.delete = False
        g.legend = None
        ws.add_chart(g, f"H{fila3}")

    nota = fila3 + 22
    ws.cell(nota, 2, '* Margen bruto estimado = ventas de productos − costo de insumos y piezas vendidas (según el Kardex).').font = \
        Font(name=FUENTE, size=8, italic=True, color=GRIS)
    ws.cell(nota + 1, 2, 'Las cifras en las tarjetas se calculan con fórmulas a partir de las hojas de detalle.').font = \
        Font(name=FUENTE, size=8, italic=True, color=GRIS)

    for hoja in wb.worksheets:
        hoja.sheet_properties.tabColor = 'D9381E' if hoja.title == 'Resumen' else 'C2C2C2'
        hoja.page_setup.orientation = 'landscape'
        hoja.page_setup.fitToWidth = 1
        hoja.sheet_properties.pageSetUpPr.fitToPage = True
        hoja.page_setup.fitToHeight = 0

    salida = BytesIO()
    wb.save(salida)
    salida.seek(0)
    return salida
