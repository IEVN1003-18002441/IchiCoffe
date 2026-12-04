from flask import Blueprint, jsonify, request
from database import mysql
from helpers.inventario import mover, StockInsuficiente

inventario_bp = Blueprint(
    'inventario',
    __name__,
    url_prefix='/api/inventario'
)


@inventario_bp.route('/', methods=['GET'])
def lista_existencias():
    """Stock por sucursal (usa la vista vw_stock). ?sucursal_id=&alerta=1"""
    cursor = None
    try:
        cursor = mysql.connection.cursor()
        sql, params = "SELECT * FROM vw_stock WHERE 1 = 1", []
        if request.args.get('sucursal_id'):
            sql += " AND sucursal_id = %s"
            params.append(request.args['sucursal_id'])
        if request.args.get('alerta') == '1':
            sql += " AND en_alerta = 1"
        cursor.execute(sql + " ORDER BY sucursal_id, tipo_articulo, clase_abc, articulo", params)
        return jsonify({'existencias': cursor.fetchall(), 'exito': True}), 200
    except Exception as ex:
        print('An exception occurred:', ex)
        return jsonify({'mensaje': 'Error al obtener el inventario', 'exito': False}), 500
    finally:
        if cursor is not None:
            cursor.close()


@inventario_bp.route('/<int:id>', methods=['PUT'])
def modificar_minimo(id):
    """Cambia el stock mínimo (el que dispara la alerta). { stock_minimo }"""
    datos = request.get_json(silent=True)
    if not isinstance(datos, dict) or datos.get('stock_minimo') in (None, '') or float(datos['stock_minimo']) < 0:
        return jsonify({'mensaje': 'Stock mínimo inválido', 'exito': False}), 400
    cursor = None
    try:
        cursor = mysql.connection.cursor()
        cursor.execute("UPDATE existencias SET stock_minimo = %s WHERE id = %s", (datos['stock_minimo'], id))
        if cursor.rowcount == 0:
            return jsonify({'mensaje': 'Registro no encontrado o sin cambios', 'exito': False}), 404
        mysql.connection.commit()
        return jsonify({'mensaje': 'Stock mínimo actualizado', 'exito': True}), 200
    except Exception as ex:
        print('An exception occurred:', ex)
        mysql.connection.rollback()
        return jsonify({'mensaje': 'Error al actualizar el mínimo', 'exito': False}), 500
    finally:
        if cursor is not None:
            cursor.close()


@inventario_bp.route('/merma', methods=['POST'])
def registrar_merma():
    """{ sucursal_id, insumo_id | producto_id, cantidad (lo que se perdió), motivo, usuario_id }"""
    datos = request.get_json(silent=True)
    if not isinstance(datos, dict) or not datos.get('sucursal_id') or not datos.get('motivo') \
            or not (datos.get('insumo_id') or datos.get('producto_id')) or float(datos.get('cantidad') or 0) <= 0:
        return jsonify({'mensaje': 'Datos de la merma incompletos', 'exito': False}), 400
    cursor = None
    try:
        cursor = mysql.connection.cursor()
        saldo = mover(cursor, datos['sucursal_id'], datos.get('insumo_id'), datos.get('producto_id'), 'MERMA',
                      -float(datos['cantidad']), usuario_id=datos.get('usuario_id'), motivo=datos['motivo'])
        mysql.connection.commit()
        return jsonify({'mensaje': 'Merma registrada', 'saldo': saldo, 'exito': True}), 201
    except StockInsuficiente as ex:
        mysql.connection.rollback()
        return jsonify({'mensaje': str(ex), 'exito': False}), 409
    except Exception as ex:
        print('An exception occurred:', ex)
        mysql.connection.rollback()
        return jsonify({'mensaje': 'Error al registrar la merma', 'exito': False}), 500
    finally:
        if cursor is not None:
            cursor.close()


@inventario_bp.route('/ajuste', methods=['POST'])
def registrar_ajuste():
    """Conteo físico: { sucursal_id, insumo_id | producto_id, conteo (lo que hay de verdad), motivo, usuario_id }
    Se registra la DIFERENCIA entre el sistema y el conteo."""
    datos = request.get_json(silent=True)
    if not isinstance(datos, dict) or not datos.get('sucursal_id') or datos.get('conteo') in (None, '') \
            or not (datos.get('insumo_id') or datos.get('producto_id')) or float(datos['conteo']) < 0:
        return jsonify({'mensaje': 'Datos del ajuste incompletos', 'exito': False}), 400
    cursor = None
    try:
        cursor = mysql.connection.cursor()
        columna = 'insumo_id' if datos.get('insumo_id') else 'producto_id'
        cursor.execute(f"SELECT stock_actual FROM existencias WHERE sucursal_id = %s AND {columna} = %s FOR UPDATE",
                       (datos['sucursal_id'], datos.get(columna)))
        fila = cursor.fetchone()
        actual = float(fila['stock_actual']) if fila else 0
        diferencia = float(datos['conteo']) - actual
        if diferencia == 0:
            return jsonify({'mensaje': 'El conteo coincide con el sistema; no hay nada que ajustar', 'exito': False}), 400
        saldo = mover(cursor, datos['sucursal_id'], datos.get('insumo_id'), datos.get('producto_id'), 'AJUSTE',
                      diferencia, usuario_id=datos.get('usuario_id'),
                      motivo=f"Conteo físico: {datos['conteo']}. {datos.get('motivo') or ''}".strip())
        mysql.connection.commit()
        return jsonify({'mensaje': 'Ajuste registrado', 'diferencia': diferencia, 'saldo': saldo, 'exito': True}), 201
    except Exception as ex:
        print('An exception occurred:', ex)
        mysql.connection.rollback()
        return jsonify({'mensaje': 'Error al registrar el ajuste', 'exito': False}), 500
    finally:
        if cursor is not None:
            cursor.close()


@inventario_bp.route('/traspaso', methods=['POST'])
def registrar_traspaso():
    """{ sucursal_origen_id, sucursal_destino_id, insumo_id | producto_id, cantidad, usuario_id }
    Genera un folio TR-0000 que une la salida de una sucursal con la entrada en la otra."""
    datos = request.get_json(silent=True)
    if not isinstance(datos, dict) or not datos.get('sucursal_origen_id') or not datos.get('sucursal_destino_id') \
            or not (datos.get('insumo_id') or datos.get('producto_id')) or float(datos.get('cantidad') or 0) <= 0:
        return jsonify({'mensaje': 'Datos del traspaso incompletos', 'exito': False}), 400
    if int(datos['sucursal_origen_id']) == int(datos['sucursal_destino_id']):
        return jsonify({'mensaje': 'El origen y el destino deben ser distintos', 'exito': False}), 400

    cursor = None
    try:
        cursor = mysql.connection.cursor()
        cursor.execute("SELECT COUNT(DISTINCT referencia) + 1 AS n FROM movimientos WHERE referencia LIKE %s", ('TR-%',))
        folio = f"TR-{int(cursor.fetchone()['n']):04d}"
        cantidad = float(datos['cantidad'])
        mover(cursor, datos['sucursal_origen_id'], datos.get('insumo_id'), datos.get('producto_id'),
              'TRASPASO_SALIDA', -cantidad, usuario_id=datos.get('usuario_id'), referencia=folio,
              motivo='Traspaso enviado')
        mover(cursor, datos['sucursal_destino_id'], datos.get('insumo_id'), datos.get('producto_id'),
              'TRASPASO_ENTRADA', cantidad, usuario_id=datos.get('usuario_id'), referencia=folio,
              motivo='Traspaso recibido')
        mysql.connection.commit()
        return jsonify({'mensaje': f'Traspaso {folio} registrado', 'folio': folio, 'exito': True}), 201
    except StockInsuficiente as ex:
        mysql.connection.rollback()
        return jsonify({'mensaje': str(ex), 'exito': False}), 409
    except Exception as ex:
        print('An exception occurred:', ex)
        mysql.connection.rollback()
        return jsonify({'mensaje': 'Error al registrar el traspaso', 'exito': False}), 500
    finally:
        if cursor is not None:
            cursor.close()


@inventario_bp.route('/kardex', methods=['GET'])
def kardex():
    """Bitácora de movimientos. ?sucursal_id=&tipo=&desde=AAAA-MM-DD&hasta=AAAA-MM-DD"""
    cursor = None
    try:
        cursor = mysql.connection.cursor()
        sql = """
            SELECT m.id, m.creado_en, m.tipo, s.nombre AS sucursal, COALESCE(i.nombre, p.nombre) AS articulo,
                   COALESCE(i.unidad, 'pza') AS unidad, m.cantidad, m.saldo_resultante, m.referencia, m.motivo,
                   pe.folio AS pedido, c.folio AS compra, CONCAT(u.nombre, ' ', u.apellidos) AS usuario
            FROM movimientos m
            JOIN sucursales s ON s.id = m.sucursal_id
            LEFT JOIN insumos i ON i.id = m.insumo_id
            LEFT JOIN productos p ON p.id = m.producto_id
            LEFT JOIN pedidos pe ON pe.id = m.pedido_id
            LEFT JOIN compras c ON c.id = m.compra_id
            LEFT JOIN usuarios u ON u.id = m.usuario_id
            WHERE 1 = 1
        """
        params = []
        if request.args.get('sucursal_id'):
            sql += " AND m.sucursal_id = %s"
            params.append(request.args['sucursal_id'])
        if request.args.get('tipo'):
            sql += " AND m.tipo = %s"
            params.append(request.args['tipo'])
        if request.args.get('desde'):
            sql += " AND DATE(m.creado_en) >= %s"
            params.append(request.args['desde'])
        if request.args.get('hasta'):
            sql += " AND DATE(m.creado_en) <= %s"
            params.append(request.args['hasta'])
        cursor.execute(sql + " ORDER BY m.creado_en DESC, m.id DESC LIMIT 300", params)
        return jsonify({'movimientos': cursor.fetchall(), 'exito': True}), 200
    except Exception as ex:
        print('An exception occurred:', ex)
        return jsonify({'mensaje': 'Error al obtener el kardex', 'exito': False}), 500
    finally:
        if cursor is not None:
            cursor.close()
