from flask import Blueprint, jsonify, request
from database import mysql

insumos_bp = Blueprint(
    'insumos',
    __name__,
    url_prefix='/api/insumos'
)


def validar(datos):
    campos = ['nombre', 'unidad', 'clase_abc', 'costo_unitario']
    if not isinstance(datos, dict) or any(str(datos.get(c, '')).strip() == '' for c in campos):
        return 'Faltan campos obligatorios'
    if datos['unidad'] not in ('g', 'ml', 'pza'):
        return 'La unidad debe ser g, ml o pza'
    if datos['clase_abc'] not in ('A', 'B', 'C'):
        return 'La clase ABC debe ser A, B o C'
    return None


@insumos_bp.route('/', methods=['GET'])
def lista_insumos():
    cursor = None
    try:
        cursor = mysql.connection.cursor()
        cursor.execute("""SELECT i.*, (SELECT COALESCE(SUM(e.stock_actual), 0) FROM existencias e
                                        WHERE e.insumo_id = i.id) AS stock_total
                          FROM insumos i ORDER BY i.clase_abc, i.nombre""")
        return jsonify({'insumos': cursor.fetchall(), 'mensaje': 'Lista de insumos', 'exito': True}), 200
    except Exception as ex:
        print('An exception occurred:', ex)
        return jsonify({'mensaje': 'Error al obtener insumos', 'exito': False}), 500
    finally:
        if cursor is not None:
            cursor.close()


@insumos_bp.route('/', methods=['POST'])
def registrar_insumo():
    datos = request.get_json(silent=True)
    error = validar(datos)
    if error:
        return jsonify({'mensaje': error, 'exito': False}), 400

    cursor = None
    try:
        cursor = mysql.connection.cursor()
        cursor.execute("INSERT INTO insumos (nombre, unidad, clase_abc, costo_unitario) VALUES (%s, %s, %s, %s)",
                       (datos['nombre'].strip(), datos['unidad'], datos['clase_abc'], datos['costo_unitario']))
        nuevo = cursor.lastrowid
        # Cada sucursal arranca con este insumo en 0 y el mínimo indicado
        cursor.execute("""INSERT INTO existencias (sucursal_id, insumo_id, stock_minimo)
                          SELECT id, %s, %s FROM sucursales""", (nuevo, datos.get('stock_minimo', 0)))
        mysql.connection.commit()
        return jsonify({'mensaje': 'Insumo registrado correctamente', 'id': nuevo, 'exito': True}), 201
    except Exception as ex:
        print('An exception occurred:', ex)
        mysql.connection.rollback()
        return jsonify({'mensaje': 'Error al registrar el insumo', 'exito': False}), 500
    finally:
        if cursor is not None:
            cursor.close()


@insumos_bp.route('/<int:id>', methods=['PUT'])
def modificar_insumo(id):
    datos = request.get_json(silent=True)
    error = validar(datos)
    if error:
        return jsonify({'mensaje': error, 'exito': False}), 400

    cursor = None
    try:
        cursor = mysql.connection.cursor()
        cursor.execute("SELECT id FROM insumos WHERE id = %s", (id,))
        if cursor.fetchone() is None:
            return jsonify({'mensaje': 'Insumo no encontrado', 'exito': False}), 404
        cursor.execute("""UPDATE insumos SET nombre = %s, unidad = %s, clase_abc = %s, costo_unitario = %s,
                          activo = %s WHERE id = %s""",
                       (datos['nombre'].strip(), datos['unidad'], datos['clase_abc'], datos['costo_unitario'],
                        datos.get('activo', 1), id))
        mysql.connection.commit()
        return jsonify({'mensaje': 'Insumo modificado correctamente', 'exito': True}), 200
    except Exception as ex:
        print('An exception occurred:', ex)
        mysql.connection.rollback()
        return jsonify({'mensaje': 'Error al modificar el insumo', 'exito': False}), 500
    finally:
        if cursor is not None:
            cursor.close()


@insumos_bp.route('/<int:id>', methods=['DELETE'])
def eliminar_insumo(id):
    """Baja lógica."""
    cursor = None
    try:
        cursor = mysql.connection.cursor()
        cursor.execute("UPDATE insumos SET activo = 0 WHERE id = %s", (id,))
        if cursor.rowcount == 0:
            return jsonify({'mensaje': 'Insumo no encontrado', 'exito': False}), 404
        mysql.connection.commit()
        return jsonify({'mensaje': 'Insumo desactivado correctamente', 'exito': True}), 200
    except Exception as ex:
        print('An exception occurred:', ex)
        mysql.connection.rollback()
        return jsonify({'mensaje': 'Error al desactivar el insumo', 'exito': False}), 500
    finally:
        if cursor is not None:
            cursor.close()
