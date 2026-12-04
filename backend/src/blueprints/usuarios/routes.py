from flask import Blueprint, jsonify, request
from werkzeug.security import generate_password_hash
from database import mysql

usuarios_bp = Blueprint(
    'usuarios',
    __name__,
    url_prefix='/api/usuarios'
)

SQL_LISTA = """
    SELECT u.id, u.nombre, u.apellidos, u.email, u.telefono, u.activo, u.creado_en,
           u.rol_id, r.nombre AS rol, u.sucursal_id, s.nombre AS sucursal
    FROM usuarios u
    JOIN roles r ON r.id = u.rol_id
    LEFT JOIN sucursales s ON s.id = u.sucursal_id
"""


def validar(datos):
    """Regresa un mensaje de error o None si todo está bien."""
    campos = ['rol_id', 'nombre', 'apellidos', 'email']
    if not isinstance(datos, dict) or any(not str(datos.get(c, '')).strip() for c in campos):
        return 'Faltan campos obligatorios'
    # Gerente (2) y Barista (3) deben tener sucursal
    if int(datos['rol_id']) in (2, 3) and not datos.get('sucursal_id'):
        return 'Gerente y Barista deben tener una sucursal asignada'
    return None


@usuarios_bp.route('/', methods=['GET'])
def lista_usuarios():
    cursor = None
    try:
        cursor = mysql.connection.cursor()
        cursor.execute(SQL_LISTA + " ORDER BY u.rol_id, u.nombre")
        return jsonify({'usuarios': cursor.fetchall(), 'mensaje': 'Lista de usuarios', 'exito': True}), 200
    except Exception as ex:
        print('An exception occurred:', ex)
        return jsonify({'mensaje': 'Error al obtener usuarios', 'exito': False}), 500
    finally:
        if cursor is not None:
            cursor.close()


@usuarios_bp.route('/roles', methods=['GET'])
def lista_roles():
    cursor = None
    try:
        cursor = mysql.connection.cursor()
        cursor.execute("SELECT * FROM roles ORDER BY id")
        return jsonify({'roles': cursor.fetchall(), 'exito': True}), 200
    except Exception as ex:
        print('An exception occurred:', ex)
        return jsonify({'mensaje': 'Error al obtener roles', 'exito': False}), 500
    finally:
        if cursor is not None:
            cursor.close()


@usuarios_bp.route('/<int:id>', methods=['GET'])
def leer_usuario(id):
    cursor = None
    try:
        cursor = mysql.connection.cursor()
        cursor.execute(SQL_LISTA + " WHERE u.id = %s", (id,))
        usuario = cursor.fetchone()
        if usuario is None:
            return jsonify({'mensaje': 'Usuario no encontrado', 'exito': False}), 404
        return jsonify({'usuario': usuario, 'exito': True}), 200
    except Exception as ex:
        print('An exception occurred:', ex)
        return jsonify({'mensaje': 'Error al consultar el usuario', 'exito': False}), 500
    finally:
        if cursor is not None:
            cursor.close()


@usuarios_bp.route('/', methods=['POST'])
def registrar_usuario():
    datos = request.get_json(silent=True)
    error = validar(datos)
    if error:
        return jsonify({'mensaje': error, 'exito': False}), 400
    if len(str(datos.get('password', ''))) < 8:
        return jsonify({'mensaje': 'La contraseña debe tener al menos 8 caracteres', 'exito': False}), 400

    cursor = None
    try:
        cursor = mysql.connection.cursor()
        cursor.execute("SELECT id FROM usuarios WHERE email = %s", (datos['email'].strip().lower(),))
        if cursor.fetchone() is not None:
            return jsonify({'mensaje': 'Ese correo ya está registrado', 'exito': False}), 409

        sucursal = datos.get('sucursal_id') if int(datos['rol_id']) in (2, 3) else None
        cursor.execute("""
            INSERT INTO usuarios (rol_id, sucursal_id, nombre, apellidos, email, telefono, password_hash)
            VALUES (%s, %s, %s, %s, %s, %s, %s)
        """, (datos['rol_id'], sucursal, datos['nombre'].strip(), datos['apellidos'].strip(),
              datos['email'].strip().lower(), datos.get('telefono'), generate_password_hash(datos['password'])))
        mysql.connection.commit()
        return jsonify({'mensaje': 'Usuario registrado correctamente', 'id': cursor.lastrowid, 'exito': True}), 201

    except Exception as ex:
        print('An exception occurred:', ex)
        mysql.connection.rollback()
        return jsonify({'mensaje': 'Error al registrar el usuario', 'exito': False}), 500
    finally:
        if cursor is not None:
            cursor.close()


@usuarios_bp.route('/<int:id>', methods=['PUT'])
def modificar_usuario(id):
    datos = request.get_json(silent=True)
    error = validar(datos)
    if error:
        return jsonify({'mensaje': error, 'exito': False}), 400

    cursor = None
    try:
        cursor = mysql.connection.cursor()
        cursor.execute("SELECT id FROM usuarios WHERE id = %s", (id,))
        if cursor.fetchone() is None:
            return jsonify({'mensaje': 'Usuario no encontrado', 'exito': False}), 404

        sucursal = datos.get('sucursal_id') if int(datos['rol_id']) in (2, 3) else None
        cursor.execute("""
            UPDATE usuarios
            SET rol_id = %s, sucursal_id = %s, nombre = %s, apellidos = %s, email = %s, telefono = %s,
                activo = %s
            WHERE id = %s
        """, (datos['rol_id'], sucursal, datos['nombre'].strip(), datos['apellidos'].strip(),
              datos['email'].strip().lower(), datos.get('telefono'), datos.get('activo', 1), id))

        if datos.get('password'):        # la contraseña solo cambia si la mandan
            cursor.execute("UPDATE usuarios SET password_hash = %s WHERE id = %s",
                           (generate_password_hash(datos['password']), id))
        mysql.connection.commit()
        return jsonify({'mensaje': 'Usuario modificado correctamente', 'exito': True}), 200

    except Exception as ex:
        print('An exception occurred:', ex)
        mysql.connection.rollback()
        return jsonify({'mensaje': 'Error al modificar el usuario', 'exito': False}), 500
    finally:
        if cursor is not None:
            cursor.close()


@usuarios_bp.route('/<int:id>', methods=['DELETE'])
def eliminar_usuario(id):
    """Baja lógica: se desactiva, no se borra (conserva su historial)."""
    cursor = None
    try:
        cursor = mysql.connection.cursor()
        cursor.execute("SELECT id FROM usuarios WHERE id = %s", (id,))
        if cursor.fetchone() is None:
            return jsonify({'mensaje': 'Usuario no encontrado', 'exito': False}), 404
        cursor.execute("UPDATE usuarios SET activo = 0 WHERE id = %s", (id,))
        mysql.connection.commit()
        return jsonify({'mensaje': 'Usuario desactivado correctamente', 'exito': True}), 200
    except Exception as ex:
        print('An exception occurred:', ex)
        mysql.connection.rollback()
        return jsonify({'mensaje': 'Error al desactivar el usuario', 'exito': False}), 500
    finally:
        if cursor is not None:
            cursor.close()
