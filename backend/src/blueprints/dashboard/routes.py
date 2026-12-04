from datetime import date, timedelta

from flask import Blueprint, jsonify, request, send_file
from database import mysql
from helpers.reporte_excel import generar_excel
from helpers.reporte_pdf import generar_pdf
from helpers.reportes import obtener_datos

dashboard_bp = Blueprint(
    'dashboard',
    __name__,
    url_prefix='/api/dashboard'
)


def filtro_sucursal(alias):
    """Si mandan ?sucursal_id=, filtra por esa sucursal (Gerente); si no, todas (Admin)."""
    sucursal_id = request.args.get('sucursal_id')
    if sucursal_id:
        return f" AND {alias}.sucursal_id = %s", [sucursal_id]
    return "", []


@dashboard_bp.route('/', methods=['GET'])
def resumen():
    cursor = None
    try:
        cursor = mysql.connection.cursor()
        f, p = filtro_sucursal('p')

        cursor.execute(f"""
            SELECT COALESCE(SUM(total), 0) AS ventas_hoy, COUNT(*) AS pedidos_hoy,
                   COALESCE(ROUND(AVG(total), 2), 0) AS ticket_promedio
            FROM pedidos p WHERE DATE(creado_en) = CURDATE() AND estado <> 'CANCELADO' {f}
        """, p)
        kpis = cursor.fetchone()

        cursor.execute(f"""SELECT COUNT(*) AS n FROM pedidos p
                           WHERE estado IN ('PENDIENTE','EN_PREPARACION','LISTO','EN_CAMINO') {f}""", p)
        kpis['pedidos_activos'] = cursor.fetchone()['n']

        fs, ps = filtro_sucursal('v')
        cursor.execute(f"SELECT * FROM vw_stock v WHERE en_alerta = 1 {fs} ORDER BY clase_abc", ps)
        alertas = cursor.fetchall()
        kpis['alertas_stock'] = len(alertas)

        cursor.execute(f"""
            SELECT DATE(creado_en) AS fecha, SUM(total) AS ventas
            FROM pedidos p WHERE estado <> 'CANCELADO' AND creado_en >= CURDATE() - INTERVAL 6 DAY {f}
            GROUP BY DATE(creado_en) ORDER BY fecha
        """, p)
        semana = cursor.fetchall()

        cursor.execute(f"""
            SELECT c.nombre AS categoria, SUM(d.subtotal) AS ventas
            FROM pedido_detalle d
            JOIN pedidos p ON p.id = d.pedido_id
            JOIN productos pr ON pr.id = d.producto_id
            JOIN categorias c ON c.id = pr.categoria_id
            WHERE p.estado <> 'CANCELADO' {f}
            GROUP BY c.nombre ORDER BY ventas DESC
        """, p)
        categorias = cursor.fetchall()

        cursor.execute(f"""
            SELECT p.id, p.folio, CONCAT(u.nombre, ' ', u.apellidos) AS cliente, s.nombre AS sucursal,
                   p.total, p.estado, p.creado_en
            FROM pedidos p JOIN usuarios u ON u.id = p.cliente_id JOIN sucursales s ON s.id = p.sucursal_id
            WHERE 1 = 1 {f} ORDER BY p.creado_en DESC LIMIT 5
        """, p)
        ultimos = cursor.fetchall()

        return jsonify({'kpis': kpis, 'ventas_semana': semana, 'ventas_categoria': categorias,
                        'alertas': alertas, 'ultimos_pedidos': ultimos, 'exito': True}), 200

    except Exception as ex:
        print('An exception occurred:', ex)
        return jsonify({'mensaje': 'Error al obtener el dashboard', 'exito': False}), 500
    finally:
        if cursor is not None:
            cursor.close()


@dashboard_bp.route('/reportes', methods=['GET'])
def reportes():
    """?desde=AAAA-MM-DD&hasta=AAAA-MM-DD&sucursal_id="""
    desde = request.args.get('desde') or '2000-01-01'
    hasta = request.args.get('hasta') or '2100-01-01'
    cursor = None
    try:
        cursor = mysql.connection.cursor()
        f, p = filtro_sucursal('p')

        cursor.execute(f"""
            SELECT tipo_entrega AS canal, COUNT(*) AS pedidos, SUM(total) AS ingresos
            FROM pedidos p WHERE estado <> 'CANCELADO' AND DATE(creado_en) BETWEEN %s AND %s {f}
            GROUP BY tipo_entrega
        """, [desde, hasta] + p)
        canales = cursor.fetchall()

        cursor.execute(f"""
            SELECT d.nombre_producto AS producto, SUM(d.cantidad) AS unidades, SUM(d.subtotal) AS ingresos
            FROM pedido_detalle d JOIN pedidos p ON p.id = d.pedido_id
            WHERE p.estado <> 'CANCELADO' AND DATE(p.creado_en) BETWEEN %s AND %s {f}
            GROUP BY d.nombre_producto ORDER BY unidades DESC LIMIT 10
        """, [desde, hasta] + p)
        top = cursor.fetchall()

        fm, pm = filtro_sucursal('m')
        cursor.execute(f"""
            SELECT i.nombre AS insumo, i.unidad, -SUM(m.cantidad) AS consumido
            FROM movimientos m JOIN insumos i ON i.id = m.insumo_id
            WHERE m.tipo IN ('VENTA', 'CANCELACION') AND DATE(m.creado_en) BETWEEN %s AND %s {fm}
            GROUP BY i.nombre, i.unidad ORDER BY consumido DESC
        """, [desde, hasta] + pm)
        consumo = cursor.fetchall()

        cursor.execute(f"""
            SELECT m.creado_en, s.nombre AS sucursal, COALESCE(i.nombre, pr.nombre) AS articulo,
                   -m.cantidad AS cantidad, ROUND(-m.cantidad * m.costo_unitario, 2) AS costo, m.motivo
            FROM movimientos m JOIN sucursales s ON s.id = m.sucursal_id
            LEFT JOIN insumos i ON i.id = m.insumo_id LEFT JOIN productos pr ON pr.id = m.producto_id
            WHERE m.tipo = 'MERMA' AND DATE(m.creado_en) BETWEEN %s AND %s {fm}
            ORDER BY m.creado_en DESC
        """, [desde, hasta] + pm)
        mermas = cursor.fetchall()

        return jsonify({'por_canal': canales, 'top_productos': top, 'consumo_insumos': consumo,
                        'mermas': mermas, 'exito': True}), 200

    except Exception as ex:
        print('An exception occurred:', ex)
        return jsonify({'mensaje': 'Error al generar los reportes', 'exito': False}), 500
    finally:
        if cursor is not None:
            cursor.close()


def _periodo():
    """Por defecto: los últimos 30 días."""
    hoy = date.today()
    hasta = request.args.get('hasta') or hoy.isoformat()
    desde = request.args.get('desde') or (hoy - timedelta(days=29)).isoformat()
    if desde > hasta:
        desde, hasta = hasta, desde
    return desde, hasta


def _descargar(formato):
    desde, hasta = _periodo()
    cursor = None
    try:
        cursor = mysql.connection.cursor()
        datos = obtener_datos(cursor, desde, hasta, request.args.get('sucursal_id') or None)
        nombre = f"Ichi-Coffee_reporte_{desde}_a_{hasta}"
        if formato == 'excel':
            return send_file(generar_excel(datos), as_attachment=True, download_name=nombre + '.xlsx',
                             mimetype='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet')
        return send_file(generar_pdf(datos), as_attachment=True, download_name=nombre + '.pdf', mimetype='application/pdf')
    except Exception as ex:
        print('An exception occurred:', ex)
        return jsonify({'mensaje': 'No se pudo generar el reporte', 'exito': False}), 500
    finally:
        if cursor is not None:
            cursor.close()


@dashboard_bp.route('/reportes/excel', methods=['GET'])
def reporte_excel():
    """Excel con resumen, gráficas y hojas de detalle. ?desde=&hasta=&sucursal_id="""
    return _descargar('excel')


@dashboard_bp.route('/reportes/pdf', methods=['GET'])
def reporte_pdf():
    """PDF ejecutivo. ?desde=&hasta=&sucursal_id="""
    return _descargar('pdf')
