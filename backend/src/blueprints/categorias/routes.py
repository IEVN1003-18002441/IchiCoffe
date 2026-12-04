from flask import Blueprint, jsonify, request
from database import mysql

categorias_bp = Blueprint(
    'categorias',
    __name__,
    url_prefix='/api/categorias'
)


@categorias_bp.route('/', methods=['GET'])
def lista_categorias():
    """?activas=1 para la tienda."""
    cursor = None
    try:
        cursor = mysql.connection.cursor()
        sql = """SELECT c.*, (SELECT COUNT(*) FROM productos p WHERE p.categoria_id = c.id) AS productos
                 FROM categorias c"""
        if request.args.get('activas') == '1':
            sql += " WHERE c.activo = 1"
        cursor.execute(sql + " ORDER BY c.orden")
        return jsonify({'categorias': cursor.fetchall(), 'mensaje': 'Lista de categorías', 'exito': True}), 200
    except Exception as ex:
        print('An exception occurred:', ex)
        return jsonify({'mensaje': 'Error al obtener categorías', 'exito': False}), 500
    finally:
        if cursor is not None:
            cursor.close()


@categorias_bp.route('/', methods=['POST'])
def registrar_categoria():
    datos = request.get_json(silent=True)
    if not isinstance(datos, dict) or not str(datos.get('nombre', '')).strip():
        return jsonify({'mensaje': 'El nombre es obligatorio', 'exito': False}), 400

    cursor = None
    try:
        cursor = mysql.connection.cursor()
        cursor.execute("SELECT id FROM categorias WHERE nombre = %s", (datos['nombre'].strip(),))
        if cursor.fetchone() is not None:
            return jsonify({'mensaje': 'Ya existe una categoría con ese nombre', 'exito': False}), 409
        cursor.execute("INSERT INTO categorias (nombre, descripcion, orden) VALUES (%s, %s, %s)",
                       (datos['nombre'].strip(), datos.get('descripcion'), datos.get('orden', 0)))
        mysql.connection.commit()
        return jsonify({'mensaje': 'Categoría registrada correctamente', 'id': cursor.lastrowid, 'exito': True}), 201
    except Exception as ex:
        print('An exception occurred:', ex)
        mysql.connection.rollback()
        return jsonify({'mensaje': 'Error al registrar la categoría', 'exito': False}), 500
    finally:
        if cursor is not None:
            cursor.close()


@categorias_bp.route('/<int:id>', methods=['PUT'])
def modificar_categoria(id):
    datos = request.get_json(silent=True)
    if not isinstance(datos, dict) or not str(datos.get('nombre', '')).strip():
        return jsonify({'mensaje': 'El nombre es obligatorio', 'exito': False}), 400

    cursor = None
    try:
        cursor = mysql.connection.cursor()
        cursor.execute("SELECT id FROM categorias WHERE id = %s", (id,))
        if cursor.fetchone() is None:
            return jsonify({'mensaje': 'Categoría no encontrada', 'exito': False}), 404
        cursor.execute("UPDATE categorias SET nombre = %s, descripcion = %s, orden = %s, activo = %s WHERE id = %s",
                       (datos['nombre'].strip(), datos.get('descripcion'), datos.get('orden', 0),
                        datos.get('activo', 1), id))
        mysql.connection.commit()
        return jsonify({'mensaje': 'Categoría modificada correctamente', 'exito': True}), 200
    except Exception as ex:
        print('An exception occurred:', ex)
        mysql.connection.rollback()
        return jsonify({'mensaje': 'Error al modificar la categoría', 'exito': False}), 500
    finally:
        if cursor is not None:
            cursor.close()


@categorias_bp.route('/<int:id>', methods=['DELETE'])
def eliminar_categoria(id):
    """Baja lógica: sus productos dejan de verse en la tienda."""
    cursor = None
    try:
        cursor = mysql.connection.cursor()
        cursor.execute("UPDATE categorias SET activo = 0 WHERE id = %s", (id,))
        if cursor.rowcount == 0:
            return jsonify({'mensaje': 'Categoría no encontrada', 'exito': False}), 404
        mysql.connection.commit()
        return jsonify({'mensaje': 'Categoría desactivada correctamente', 'exito': True}), 200
    except Exception as ex:
        print('An exception occurred:', ex)
        mysql.connection.rollback()
        return jsonify({'mensaje': 'Error al desactivar la categoría', 'exito': False}), 500
    finally:
        if cursor is not None:
            cursor.close()
