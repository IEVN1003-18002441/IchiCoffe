"""Datos de los reportes ejecutivos (los usan el Excel y el PDF).

Junta en un diccionario todo lo del periodo: KPIs (y su cambio contra el periodo
anterior de la misma duración), ventas por día, canal, sucursal, categoría,
productos más vendidos, consumo de insumos, mermas y alertas de stock.
"""
from datetime import date, datetime, timedelta


def _num(v):
    return float(v or 0)


def _cambio(actual, anterior):
    """% de cambio contra el periodo anterior (None si antes era 0)."""
    if not anterior:
        return None
    return round((actual - anterior) / anterior * 100, 1)


def obtener_datos(cursor, desde, hasta, sucursal_id=None):
    d1 = datetime.strptime(desde, '%Y-%m-%d').date()
    d2 = datetime.strptime(hasta, '%Y-%m-%d').date()
    dias = (d2 - d1).days + 1
    previo_hasta = d1 - timedelta(days=1)
    previo_desde = previo_hasta - timedelta(days=dias - 1)

    fp, pp = (" AND p.sucursal_id = %s", [sucursal_id]) if sucursal_id else ("", [])
    fm, pm = (" AND m.sucursal_id = %s", [sucursal_id]) if sucursal_id else ("", [])

    sucursal_nombre = 'Todas las sucursales'
    if sucursal_id:
        cursor.execute("SELECT nombre FROM sucursales WHERE id = %s", [sucursal_id])
        fila = cursor.fetchone()
        sucursal_nombre = fila['nombre'] if fila else sucursal_nombre

    def kpis(a, b):
        cursor.execute(f"""
            SELECT COUNT(*) AS pedidos, COALESCE(SUM(total), 0) AS ventas,
                   COALESCE(SUM(costo_envio), 0) AS envios,
                   COALESCE(SUM(subtotal), 0) AS ventas_productos
            FROM pedidos p WHERE estado <> 'CANCELADO' AND DATE(creado_en) BETWEEN %s AND %s {fp}""", [a, b] + pp)
        k = {x: _num(y) for x, y in cursor.fetchone().items()}
        cursor.execute(f"""SELECT COUNT(*) AS n FROM pedidos p
                           WHERE estado = 'CANCELADO' AND DATE(creado_en) BETWEEN %s AND %s {fp}""", [a, b] + pp)
        k['cancelados'] = _num(cursor.fetchone()['n'])
        cursor.execute(f"""SELECT COALESCE(SUM(d.cantidad), 0) AS u FROM pedido_detalle d JOIN pedidos p ON p.id = d.pedido_id
                           WHERE p.estado <> 'CANCELADO' AND DATE(p.creado_en) BETWEEN %s AND %s {fp}""", [a, b] + pp)
        k['unidades'] = _num(cursor.fetchone()['u'])
        # Costo de lo vendido = salidas por VENTA menos reintegros por CANCELACION, a costo unitario
        cursor.execute(f"""SELECT COALESCE(SUM(-m.cantidad * m.costo_unitario), 0) AS c FROM movimientos m
                           WHERE m.tipo IN ('VENTA', 'CANCELACION') AND DATE(m.creado_en) BETWEEN %s AND %s {fm}""", [a, b] + pm)
        k['costo_ventas'] = _num(cursor.fetchone()['c'])
        cursor.execute(f"""SELECT COALESCE(SUM(-m.cantidad * m.costo_unitario), 0) AS c FROM movimientos m
                           WHERE m.tipo = 'MERMA' AND DATE(m.creado_en) BETWEEN %s AND %s {fm}""", [a, b] + pm)
        k['costo_mermas'] = _num(cursor.fetchone()['c'])
        k['ticket_promedio'] = round(k['ventas'] / k['pedidos'], 2) if k['pedidos'] else 0
        k['margen_bruto'] = k['ventas_productos'] - k['costo_ventas']
        k['margen_pct'] = round(k['margen_bruto'] / k['ventas_productos'] * 100, 1) if k['ventas_productos'] else 0
        total = k['pedidos'] + k['cancelados']
        k['tasa_cancelacion'] = round(k['cancelados'] / total * 100, 1) if total else 0
        return k

    actual = kpis(desde, hasta)
    anterior = kpis(previo_desde.isoformat(), previo_hasta.isoformat())
    cambios = {k: _cambio(actual[k], anterior[k]) for k in ('ventas', 'pedidos', 'ticket_promedio', 'unidades', 'margen_bruto')}

    # Ventas por día (incluye los días sin ventas en 0)
    cursor.execute(f"""
        SELECT DATE(creado_en) AS fecha, COUNT(*) AS pedidos, SUM(total) AS ventas
        FROM pedidos p WHERE estado <> 'CANCELADO' AND DATE(creado_en) BETWEEN %s AND %s {fp}
        GROUP BY DATE(creado_en)""", [desde, hasta] + pp)
    por_fecha = {r['fecha']: r for r in cursor.fetchall()}
    ventas_diarias = []
    for i in range(dias):
        dia = d1 + timedelta(days=i)
        r = por_fecha.get(dia)
        ventas_diarias.append({'fecha': dia, 'pedidos': int(r['pedidos']) if r else 0, 'ventas': _num(r['ventas']) if r else 0})

    cursor.execute(f"""
        SELECT tipo_entrega AS canal, COUNT(*) AS pedidos, SUM(total) AS ventas
        FROM pedidos p WHERE estado <> 'CANCELADO' AND DATE(creado_en) BETWEEN %s AND %s {fp}
        GROUP BY tipo_entrega ORDER BY ventas DESC""", [desde, hasta] + pp)
    por_canal = [{'canal': 'Recoger en sucursal' if r['canal'] == 'PICKUP' else 'Envío a domicilio',
                  'pedidos': int(r['pedidos']), 'ventas': _num(r['ventas'])} for r in cursor.fetchall()]

    cursor.execute(f"""
        SELECT s.nombre AS sucursal, COUNT(p.id) AS pedidos, COALESCE(SUM(p.total), 0) AS ventas
        FROM sucursales s LEFT JOIN pedidos p ON p.sucursal_id = s.id AND p.estado <> 'CANCELADO'
             AND DATE(p.creado_en) BETWEEN %s AND %s
        WHERE s.activo = 1 {"AND s.id = %s" if sucursal_id else ""}
        GROUP BY s.id, s.nombre ORDER BY ventas DESC""", [desde, hasta] + pp)
    por_sucursal = [{'sucursal': r['sucursal'].replace('Ichi Coffee ', ''), 'pedidos': int(r['pedidos']),
                     'ventas': _num(r['ventas'])} for r in cursor.fetchall()]

    cursor.execute(f"""
        SELECT c.nombre AS categoria, SUM(d.cantidad) AS unidades, SUM(d.subtotal) AS ventas
        FROM pedido_detalle d JOIN pedidos p ON p.id = d.pedido_id
        JOIN productos pr ON pr.id = d.producto_id JOIN categorias c ON c.id = pr.categoria_id
        WHERE p.estado <> 'CANCELADO' AND DATE(p.creado_en) BETWEEN %s AND %s {fp}
        GROUP BY c.id, c.nombre ORDER BY ventas DESC""", [desde, hasta] + pp)
    por_categoria = [{'categoria': r['categoria'], 'unidades': int(r['unidades']), 'ventas': _num(r['ventas'])}
                     for r in cursor.fetchall()]

    cursor.execute(f"""
        SELECT d.nombre_producto AS producto, SUM(d.cantidad) AS unidades, SUM(d.subtotal) AS ventas
        FROM pedido_detalle d JOIN pedidos p ON p.id = d.pedido_id
        WHERE p.estado <> 'CANCELADO' AND DATE(p.creado_en) BETWEEN %s AND %s {fp}
        GROUP BY d.nombre_producto ORDER BY unidades DESC, ventas DESC LIMIT 10""", [desde, hasta] + pp)
    top_productos = [{'producto': r['producto'], 'unidades': int(r['unidades']), 'ventas': _num(r['ventas'])}
                     for r in cursor.fetchall()]

    cursor.execute(f"""
        SELECT i.nombre AS insumo, i.unidad, i.clase_abc, -SUM(m.cantidad) AS consumido,
               -SUM(m.cantidad * m.costo_unitario) AS costo
        FROM movimientos m JOIN insumos i ON i.id = m.insumo_id
        WHERE m.tipo IN ('VENTA', 'CANCELACION') AND DATE(m.creado_en) BETWEEN %s AND %s {fm}
        GROUP BY i.id, i.nombre, i.unidad, i.clase_abc HAVING consumido > 0 ORDER BY costo DESC""", [desde, hasta] + pm)
    consumo = [{'insumo': r['insumo'], 'unidad': r['unidad'], 'clase': r['clase_abc'],
                'consumido': _num(r['consumido']), 'costo': _num(r['costo'])} for r in cursor.fetchall()]

    cursor.execute(f"""
        SELECT m.creado_en AS fecha, s.nombre AS sucursal, COALESCE(i.nombre, pr.nombre) AS articulo,
               COALESCE(i.unidad, 'pza') AS unidad, -m.cantidad AS cantidad,
               ROUND(-m.cantidad * m.costo_unitario, 2) AS costo, m.motivo
        FROM movimientos m JOIN sucursales s ON s.id = m.sucursal_id
        LEFT JOIN insumos i ON i.id = m.insumo_id LEFT JOIN productos pr ON pr.id = m.producto_id
        WHERE m.tipo = 'MERMA' AND DATE(m.creado_en) BETWEEN %s AND %s {fm}
        ORDER BY m.creado_en DESC""", [desde, hasta] + pm)
    mermas = [{'fecha': r['fecha'], 'sucursal': r['sucursal'].replace('Ichi Coffee ', ''), 'articulo': r['articulo'],
               'unidad': r['unidad'], 'cantidad': _num(r['cantidad']), 'costo': _num(r['costo']), 'motivo': r['motivo'] or ''}
              for r in cursor.fetchall()]

    fs, ps = (" AND v.sucursal_id = %s", [sucursal_id]) if sucursal_id else ("", [])
    cursor.execute(f"""SELECT sucursal, articulo, unidad, clase_abc, stock_actual, stock_minimo
                       FROM vw_stock v WHERE en_alerta = 1 {fs} ORDER BY sucursal, articulo""", ps)
    alertas = [{'sucursal': r['sucursal'].replace('Ichi Coffee ', ''), 'articulo': r['articulo'], 'unidad': r['unidad'],
                'clase': r['clase_abc'] or '—', 'stock': _num(r['stock_actual']), 'minimo': _num(r['stock_minimo'])}
               for r in cursor.fetchall()]

    return {
        'desde': d1, 'hasta': d2, 'dias': dias, 'sucursal': sucursal_nombre,
        'previo_desde': previo_desde, 'previo_hasta': previo_hasta,
        'generado': datetime.now(),
        'kpis': actual, 'kpis_anterior': anterior, 'cambios': cambios,
        'ventas_diarias': ventas_diarias, 'por_canal': por_canal, 'por_sucursal': por_sucursal,
        'por_categoria': por_categoria, 'top_productos': top_productos,
        'consumo': consumo, 'mermas': mermas, 'alertas': alertas,
        'hallazgos': hallazgos(actual, cambios, ventas_diarias, por_canal, por_sucursal, top_productos, alertas),
    }


DIAS = ['lunes', 'martes', 'miércoles', 'jueves', 'viernes', 'sábado', 'domingo']
MESES = ['ene', 'feb', 'mar', 'abr', 'may', 'jun', 'jul', 'ago', 'sep', 'oct', 'nov', 'dic']


def fecha_corta(d):
    return f"{d.day} {MESES[d.month - 1]} {d.year}"


def dinero(v):
    return f"${v:,.2f}"


def hallazgos(k, cambios, diarias, canales, sucursales, top, alertas):
    """Frases cortas para el resumen ejecutivo, calculadas con los datos."""
    h = []
    if k['pedidos'] == 0:
        return ['No hubo ventas en el periodo seleccionado.']
    c = cambios.get('ventas')
    if c is not None:
        h.append(f"Las ventas {'subieron' if c >= 0 else 'bajaron'} {abs(c):.1f}% contra el periodo anterior "
                 f"({dinero(k['ventas'])} en {int(k['pedidos'])} pedidos).")
    else:
        h.append(f"Se vendieron {dinero(k['ventas'])} en {int(k['pedidos'])} pedidos.")
    mejor = max(diarias, key=lambda d: d['ventas'])
    if mejor['ventas'] > 0:
        h.append(f"El mejor día fue el {DIAS[mejor['fecha'].weekday()]} {fecha_corta(mejor['fecha'])} con {dinero(mejor['ventas'])}.")
    if top:
        h.append(f"El producto estrella es {top[0]['producto']} ({top[0]['unidades']} unidades).")
    if canales:
        total = sum(x['ventas'] for x in canales) or 1
        h.append(f"{canales[0]['canal']} aporta el {canales[0]['ventas'] / total * 100:.0f}% de los ingresos.")
    if len(sucursales) > 1 and sucursales[0]['ventas'] > 0:
        h.append(f"{sucursales[0]['sucursal']} es la sucursal con más ventas ({dinero(sucursales[0]['ventas'])}).")
    h.append(f"Margen bruto estimado de {k['margen_pct']:.1f}% sobre productos; mermas por {dinero(k['costo_mermas'])}.")
    if alertas:
        h.append(f"Hay {len(alertas)} artículo(s) en o bajo el stock mínimo: conviene reabastecer.")
    return h
