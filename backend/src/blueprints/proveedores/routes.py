from flask import Blueprint, jsonify, request
from database import mysql

proveedores_bp = Blueprint(
    'proveedores',
    __name__,
    url_prefix='/api/proveedores'
)

TIPOS = ['CAFE', 'LACTEOS', 'SABORIZANTES', 'REPOSTERIA', 'DESECHABLES', 'ACCESORIOS']


def validar(datos):
    if not isinstance(datos, dict) or not str(datos.get('nombre', '')).strip():
        return 'El nombre es obligatorio'
    if datos.get('tipo_suministro') not in TIPOS:
        return 'Tipo de suministro inválido'
    return None


@proveedores_bp.route('/', methods=['GET'])
def lista_proveedores():
    cursor = None
    try:
        cursor = mysql.connection.cursor()
        cursor.execute("""SELECT p.*, (SELECT COUNT(*) FROM compras c WHERE c.proveedor_id = p.id) AS compras
                          FROM proveedores p ORDER BY p.nombre""")
        return jsonify({'proveedores': cursor.fetchall(), 'mensaje': 'Lista de proveedores', 'exito': True}), 200
    except Exception as ex:
        print('An exception occurred:', ex)
        return jsonify({'mensaje': 'Error al obtener proveedores', 'exito': False}), 500
    finally:
        if cursor is not None:
            cursor.close()


@proveedores_bp.route('/', methods=['POST'])
def registrar_proveedor():
    datos = request.get_json(silent=True)
    error = validar(datos)
    if error:
        return jsonify({'mensaje': error, 'exito': False}), 400

    cursor = None
    try:
        cursor = mysql.connection.cursor()
        cursor.execute("""INSERT INTO proveedores (nombre, contacto, telefono, email, tipo_suministro)
                          VALUES (%s, %s, %s, %s, %s)""",
                       (datos['nombre'].strip(), datos.get('contacto'), datos.get('telefono'),
                        datos.get('email'), datos['tipo_suministro']))
        mysql.connection.commit()
        return jsonify({'mensaje': 'Proveedor registrado correctamente', 'id': cursor.lastrowid, 'exito': True}), 201
    except Exception as ex:
        print('An exception occurred:', ex)
        mysql.connection.rollback()
        return jsonify({'mensaje': 'Error al registrar el proveedor', 'exito': False}), 500
    finally:
        if cursor is not None:
            cursor.close()


@proveedores_bp.route('/<int:id>', methods=['PUT'])
def modificar_proveedor(id):
    datos = request.get_json(silent=True)
    error = validar(datos)
    if error:
        return jsonify({'mensaje': error, 'exito': False}), 400

    cursor = None
    try:
        cursor = mysql.connection.cursor()
        cursor.execute("SELECT id FROM proveedores WHERE id = %s", (id,))
        if cursor.fetchone() is None:
            return jsonify({'mensaje': 'Proveedor no encontrado', 'exito': False}), 404
        cursor.execute("""UPDATE proveedores SET nombre = %s, contacto = %s, telefono = %s, email = %s,
                          tipo_suministro = %s, activo = %s WHERE id = %s""",
                       (datos['nombre'].strip(), datos.get('contacto'), datos.get('telefono'), datos.get('email'),
                        datos['tipo_suministro'], datos.get('activo', 1), id))
        mysql.connection.commit()
        return jsonify({'mensaje': 'Proveedor modificado correctamente', 'exito': True}), 200
    except Exception as ex:
        print('An exception occurred:', ex)
        mysql.connection.rollback()
        return jsonify({'mensaje': 'Error al modificar el proveedor', 'exito': False}), 500
    finally:
        if cursor is not None:
            cursor.close()


@proveedores_bp.route('/<int:id>', methods=['DELETE'])
def eliminar_proveedor(id):
    """Baja lógica."""
    cursor = None
    try:
        cursor = mysql.connection.cursor()
        cursor.execute("UPDATE proveedores SET activo = 0 WHERE id = %s", (id,))
        if cursor.rowcount == 0:
            return jsonify({'mensaje': 'Proveedor no encontrado', 'exito': False}), 404
        mysql.connection.commit()
        return jsonify({'mensaje': 'Proveedor desactivado correctamente', 'exito': True}), 200
    except Exception as ex:
        print('An exception occurred:', ex)
        mysql.connection.rollback()
        return jsonify({'mensaje': 'Error al desactivar el proveedor', 'exito': False}), 500
    finally:
        if cursor is not None:
            cursor.close()
