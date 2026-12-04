import uuid

from flask import Blueprint, jsonify, request
from database import mysql
from helpers.inventario import mover

compras_bp = Blueprint(
    'compras',
    __name__,
    url_prefix='/api/compras'
)

SQL_LISTA = """
    SELECT c.*, pr.nombre AS proveedor, s.nombre AS sucursal, CONCAT(u.nombre, ' ', u.apellidos) AS usuario
    FROM compras c
    JOIN proveedores pr ON pr.id = c.proveedor_id
    JOIN sucursales s ON s.id = c.sucursal_id
    JOIN usuarios u ON u.id = c.usuario_id
"""


@compras_bp.route('/', methods=['GET'])
def lista_compras():
    """?sucursal_id=&estado="""
    cursor = None
    try:
        cursor = mysql.connection.cursor()
        sql, params = SQL_LISTA + " WHERE 1 = 1", []
        if request.args.get('sucursal_id'):
            sql += " AND c.sucursal_id = %s"
            params.append(request.args['sucursal_id'])
        if request.args.get('estado'):
            sql += " AND c.estado = %s"
            params.append(request.args['estado'])
        cursor.execute(sql + " ORDER BY c.fecha DESC", params)
        return jsonify({'compras': cursor.fetchall(), 'exito': True}), 200
    except Exception as ex:
        print('An exception occurred:', ex)
        return jsonify({'mensaje': 'Error al obtener compras', 'exito': False}), 500
    finally:
        if cursor is not None:
            cursor.close()


@compras_bp.route('/<int:id>', methods=['GET'])
def leer_compra(id):
    cursor = None
    try:
        cursor = mysql.connection.cursor()
        cursor.execute(SQL_LISTA + " WHERE c.id = %s", (id,))
        compra = cursor.fetchone()
        if compra is None:
            return jsonify({'mensaje': 'Compra no encontrada', 'exito': False}), 404
        cursor.execute("""SELECT d.*, COALESCE(i.nombre, p.nombre) AS articulo, COALESCE(i.unidad, 'pza') AS unidad
                          FROM compra_detalle d
                          LEFT JOIN insumos i ON i.id = d.insumo_id
                          LEFT JOIN productos p ON p.id = d.producto_id
                          WHERE d.compra_id = %s""", (id,))
        compra['detalle'] = cursor.fetchall()
        return jsonify({'compra': compra, 'exito': True}), 200
    except Exception as ex:
        print('An exception occurred:', ex)
        return jsonify({'mensaje': 'Error al consultar la compra', 'exito': False}), 500
    finally:
        if cursor is not None:
            cursor.close()


@compras_bp.route('/', methods=['POST'])
def registrar_compra():
    """{ proveedor_id, sucursal_id, usuario_id,
         detalle: [ { insumo_id | producto_id, presentacion, cantidad, factor_conversion, costo_presentacion } ] }"""
    datos = request.get_json(silent=True)
    if not isinstance(datos, dict) or any(not datos.get(c) for c in ['proveedor_id', 'sucursal_id', 'usuario_id']):
        return jsonify({'mensaje': 'Faltan campos obligatorios', 'exito': False}), 400
    if not datos.get('detalle'):
        return jsonify({'mensaje': 'La compra debe tener al menos un artículo', 'exito': False}), 400

    cursor = None
    try:
        cursor = mysql.connection.cursor()
        # Folio temporal; abajo se cambia por OC-0000 con el id
        cursor.execute("INSERT INTO compras (folio, proveedor_id, sucursal_id, usuario_id) VALUES (%s, %s, %s, %s)",
                       ('T' + uuid.uuid4().hex[:16], datos['proveedor_id'], datos['sucursal_id'], datos['usuario_id']))
        compra_id = cursor.lastrowid
        cursor.execute("UPDATE compras SET folio = %s WHERE id = %s", (f'OC-{compra_id:04d}', compra_id))

        for d in datos['detalle']:
            cursor.execute("""INSERT INTO compra_detalle (compra_id, insumo_id, producto_id, presentacion, cantidad,
                                                          factor_conversion, costo_presentacion)
                              VALUES (%s, %s, %s, %s, %s, %s, %s)""",
                           (compra_id, d.get('insumo_id'), d.get('producto_id'), d.get('presentacion') or 'Pieza',
                            d['cantidad'], d.get('factor_conversion') or 1, d['costo_presentacion']))

        cursor.execute("UPDATE compras SET total = (SELECT SUM(subtotal) FROM compra_detalle WHERE compra_id = %s) WHERE id = %s",
                       (compra_id, compra_id))
        mysql.connection.commit()
        return jsonify({'mensaje': f'Compra OC-{compra_id:04d} registrada', 'id': compra_id, 'exito': True}), 201
    except Exception as ex:
        print('An exception occurred:', ex)
        mysql.connection.rollback()
        return jsonify({'mensaje': 'Error al registrar la compra', 'exito': False}), 500
    finally:
        if cursor is not None:
            cursor.close()


@compras_bp.route('/<int:id>/recibir', methods=['PUT'])
def recibir_compra(id):
    """La mercancía llegó: suma al inventario de la sucursal y lo registra en el Kardex. { usuario_id }"""
    datos = request.get_json(silent=True) or {}
    cursor = None
    try:
        cursor = mysql.connection.cursor()
        cursor.execute("SELECT * FROM compras WHERE id = %s FOR UPDATE", (id,))
        compra = cursor.fetchone()
        if compra is None:
            return jsonify({'mensaje': 'Compra no encontrada', 'exito': False}), 404
        if compra['estado'] != 'PENDIENTE':
            return jsonify({'mensaje': f"La compra ya está {compra['estado']}", 'exito': False}), 409

        cursor.execute("SELECT * FROM compra_detalle WHERE compra_id = %s", (id,))
        for d in cursor.fetchall():
            # cantidad_base = presentaciones × factor (ej. 3 bolsas × 1000 g = 3000 g)
            mover(cursor, compra['sucursal_id'], d['insumo_id'], d['producto_id'], 'COMPRA', d['cantidad_base'],
                  usuario_id=datos.get('usuario_id'), compra_id=id, motivo=f"Recepción {compra['folio']}")

        cursor.execute("UPDATE compras SET estado = 'RECIBIDA', fecha_recepcion = NOW() WHERE id = %s", (id,))
        mysql.connection.commit()
        return jsonify({'mensaje': 'Compra recibida; el inventario se actualizó', 'exito': True}), 200
    except Exception as ex:
        print('An exception occurred:', ex)
        mysql.connection.rollback()
        return jsonify({'mensaje': 'Error al recibir la compra', 'exito': False}), 500
    finally:
        if cursor is not None:
            cursor.close()


@compras_bp.route('/<int:id>/cancelar', methods=['PUT'])
def cancelar_compra(id):
    cursor = None
    try:
        cursor = mysql.connection.cursor()
        cursor.execute("UPDATE compras SET estado = 'CANCELADA' WHERE id = %s AND estado = 'PENDIENTE'", (id,))
        if cursor.rowcount == 0:
            return jsonify({'mensaje': 'Solo se cancelan compras pendientes', 'exito': False}), 409
        mysql.connection.commit()
        return jsonify({'mensaje': 'Compra cancelada', 'exito': True}), 200
    except Exception as ex:
        print('An exception occurred:', ex)
        mysql.connection.rollback()
        return jsonify({'mensaje': 'Error al cancelar la compra', 'exito': False}), 500
    finally:
        if cursor is not None:
            cursor.close()
