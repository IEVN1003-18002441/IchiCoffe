from flask import Blueprint, jsonify, request
from database import mysql

resenas_bp = Blueprint(
    'resenas',
    __name__,
    url_prefix='/api/resenas'
)


@resenas_bp.route('/', methods=['GET'])
def lista_resenas():
    """Panel de moderación (todas, incluso las ocultas)."""
    cursor = None
    try:
        cursor = mysql.connection.cursor()
        cursor.execute("""SELECT r.*, p.nombre AS producto, CONCAT(u.nombre, ' ', u.apellidos) AS cliente, pe.folio
                          FROM resenas r
                          JOIN productos p ON p.id = r.producto_id
                          JOIN usuarios u ON u.id = r.cliente_id
                          JOIN pedidos pe ON pe.id = r.pedido_id
                          ORDER BY r.creado_en DESC""")
        return jsonify({'resenas': cursor.fetchall(), 'exito': True}), 200
    except Exception as ex:
        print('An exception occurred:', ex)
        return jsonify({'mensaje': 'Error al obtener reseñas', 'exito': False}), 500
    finally:
        if cursor is not None:
            cursor.close()


@resenas_bp.route('/', methods=['POST'])
def registrar_resena():
    """Solo se reseña lo que el cliente compró en un pedido ENTREGADO.
    { cliente_id, pedido_id, producto_id, calificacion (1-5), comentario }"""
    datos = request.get_json(silent=True)
    campos = ['cliente_id', 'pedido_id', 'producto_id', 'calificacion']
    if not isinstance(datos, dict) or any(not str(datos.get(c, '')).strip() for c in campos):
        return jsonify({'mensaje': 'Faltan campos obligatorios', 'exito': False}), 400
    if not 1 <= int(datos['calificacion']) <= 5:
        return jsonify({'mensaje': 'La calificación va de 1 a 5', 'exito': False}), 400

    cursor = None
    try:
        cursor = mysql.connection.cursor()
        cursor.execute("""SELECT p.id FROM pedidos p JOIN pedido_detalle d ON d.pedido_id = p.id
                          WHERE p.id = %s AND p.cliente_id = %s AND p.estado = 'ENTREGADO' AND d.producto_id = %s""",
                       (datos['pedido_id'], datos['cliente_id'], datos['producto_id']))
        if cursor.fetchone() is None:
            return jsonify({'mensaje': 'Solo puedes reseñar productos de pedidos que ya recibiste', 'exito': False}), 403

        cursor.execute("SELECT id FROM resenas WHERE cliente_id = %s AND pedido_id = %s AND producto_id = %s",
                       (datos['cliente_id'], datos['pedido_id'], datos['producto_id']))
        if cursor.fetchone() is not None:
            return jsonify({'mensaje': 'Ya reseñaste este producto', 'exito': False}), 409

        cursor.execute("""INSERT INTO resenas (producto_id, cliente_id, pedido_id, calificacion, comentario)
                          VALUES (%s, %s, %s, %s, %s)""",
                       (datos['producto_id'], datos['cliente_id'], datos['pedido_id'], datos['calificacion'],
                        datos.get('comentario')))
        mysql.connection.commit()
        return jsonify({'mensaje': '¡Gracias por tu reseña!', 'exito': True}), 201
    except Exception as ex:
        print('An exception occurred:', ex)
        mysql.connection.rollback()
        return jsonify({'mensaje': 'Error al guardar la reseña', 'exito': False}), 500
    finally:
        if cursor is not None:
            cursor.close()


@resenas_bp.route('/<int:id>', methods=['PUT'])
def moderar_resena(id):
    """Moderación: { visible: 0/1 } y/o { respuesta: "texto" }"""
    datos = request.get_json(silent=True)
    if not isinstance(datos, dict):
        return jsonify({'mensaje': 'Se requiere un objeto JSON válido', 'exito': False}), 400
    cursor = None
    try:
        cursor = mysql.connection.cursor()
        cursor.execute("SELECT visible, respuesta FROM resenas WHERE id = %s", (id,))
        actual = cursor.fetchone()
        if actual is None:
            return jsonify({'mensaje': 'Reseña no encontrada', 'exito': False}), 404
        cursor.execute("UPDATE resenas SET visible = %s, respuesta = %s WHERE id = %s",
                       (datos.get('visible', actual['visible']), datos.get('respuesta', actual['respuesta']), id))
        mysql.connection.commit()
        return jsonify({'mensaje': 'Reseña actualizada', 'exito': True}), 200
    except Exception as ex:
        print('An exception occurred:', ex)
        mysql.connection.rollback()
        return jsonify({'mensaje': 'Error al actualizar la reseña', 'exito': False}), 500
    finally:
        if cursor is not None:
            cursor.close()
