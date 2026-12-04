from flask import Blueprint, jsonify, request
from database import mysql

recetas_bp = Blueprint(
    'recetas',
    __name__,
    url_prefix='/api/recetas'
)


@recetas_bp.route('/', methods=['GET'])
def lista_recetas():
    """Productos preparados con su costo de insumos y margen de ganancia."""
    cursor = None
    try:
        cursor = mysql.connection.cursor()
        cursor.execute("""
            SELECT p.id, p.nombre, c.nombre AS categoria, p.precio, p.imagen_url, p.activo,
                   COUNT(r.id) AS num_insumos,
                   COALESCE(ROUND(SUM(r.cantidad * i.costo_unitario), 2), 0) AS costo
            FROM productos p
            JOIN categorias c ON c.id = p.categoria_id
            LEFT JOIN recetas r ON r.producto_id = p.id
            LEFT JOIN insumos i ON i.id = r.insumo_id
            WHERE p.tipo = 'PREPARADO'
            GROUP BY p.id, p.nombre, c.nombre, p.precio, p.imagen_url, p.activo
            ORDER BY c.nombre, p.nombre
        """)
        recetas = cursor.fetchall()
        for r in recetas:
            r['margen'] = round((float(r['precio']) - float(r['costo'])) / float(r['precio']) * 100, 1)
        return jsonify({'recetas': recetas, 'mensaje': 'Lista de recetas', 'exito': True}), 200
    except Exception as ex:
        print('An exception occurred:', ex)
        return jsonify({'mensaje': 'Error al obtener recetas', 'exito': False}), 500
    finally:
        if cursor is not None:
            cursor.close()


@recetas_bp.route('/<int:producto_id>', methods=['GET'])
def leer_receta(producto_id):
    """Receta de una bebida: insumos con cantidad, unidad y costo + pasos de preparación."""
    cursor = None
    try:
        cursor = mysql.connection.cursor()
        cursor.execute("SELECT id, nombre, precio, tipo, preparacion, imagen_url FROM productos WHERE id = %s",
                       (producto_id,))
        producto = cursor.fetchone()
        if producto is None:
            return jsonify({'mensaje': 'Producto no encontrado', 'exito': False}), 404

        cursor.execute("""
            SELECT r.insumo_id, i.nombre AS insumo, r.cantidad, i.unidad,
                   ROUND(r.cantidad * i.costo_unitario, 2) AS costo
            FROM recetas r JOIN insumos i ON i.id = r.insumo_id
            WHERE r.producto_id = %s ORDER BY costo DESC
        """, (producto_id,))
        producto['insumos'] = cursor.fetchall()
        producto['costo'] = round(sum(float(i['costo']) for i in producto['insumos']), 2)
        producto['margen'] = round((float(producto['precio']) - producto['costo']) / float(producto['precio']) * 100, 1)
        return jsonify({'receta': producto, 'exito': True}), 200
    except Exception as ex:
        print('An exception occurred:', ex)
        return jsonify({'mensaje': 'Error al consultar la receta', 'exito': False}), 500
    finally:
        if cursor is not None:
            cursor.close()


@recetas_bp.route('/<int:producto_id>', methods=['PUT'])
def guardar_receta(producto_id):
    """Reemplaza la receta completa.
    { "preparacion": "1. ...\\n2. ...", "insumos": [ {"insumo_id": 1, "cantidad": 18}, ... ] }"""
    datos = request.get_json(silent=True)
    if not isinstance(datos, dict) or not datos.get('insumos'):
        return jsonify({'mensaje': 'La receta debe tener al menos un insumo', 'exito': False}), 400
    ids = [i.get('insumo_id') for i in datos['insumos']]
    if len(ids) != len(set(ids)):
        return jsonify({'mensaje': 'Un insumo aparece dos veces en la receta', 'exito': False}), 400
    if any(float(i.get('cantidad') or 0) <= 0 for i in datos['insumos']):
        return jsonify({'mensaje': 'Todas las cantidades deben ser mayores a 0', 'exito': False}), 400

    cursor = None
    try:
        cursor = mysql.connection.cursor()
        cursor.execute("SELECT tipo FROM productos WHERE id = %s", (producto_id,))
        producto = cursor.fetchone()
        if producto is None:
            return jsonify({'mensaje': 'Producto no encontrado', 'exito': False}), 404
        if producto['tipo'] != 'PREPARADO':
            return jsonify({'mensaje': 'Solo los productos preparados llevan receta', 'exito': False}), 400

        cursor.execute("UPDATE productos SET preparacion = %s WHERE id = %s", (datos.get('preparacion'), producto_id))
        cursor.execute("DELETE FROM recetas WHERE producto_id = %s", (producto_id,))
        for i in datos['insumos']:
            cursor.execute("INSERT INTO recetas (producto_id, insumo_id, cantidad) VALUES (%s, %s, %s)",
                           (producto_id, i['insumo_id'], i['cantidad']))
        mysql.connection.commit()
        return jsonify({'mensaje': 'Receta guardada correctamente', 'exito': True}), 200
    except Exception as ex:
        print('An exception occurred:', ex)
        mysql.connection.rollback()
        return jsonify({'mensaje': 'Error al guardar la receta', 'exito': False}), 500
    finally:
        if cursor is not None:
            cursor.close()
