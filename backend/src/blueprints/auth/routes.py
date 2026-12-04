from flask import Blueprint, jsonify, request
from werkzeug.security import check_password_hash, generate_password_hash
from database import mysql

auth_bp = Blueprint(
    'auth',
    __name__,
    url_prefix='/api/auth'
)

SQL_USUARIO = """
    SELECT u.id, u.nombre, u.apellidos, u.email, u.telefono, u.rol_id, r.nombre AS rol,
           u.sucursal_id, s.nombre AS sucursal
    FROM usuarios u
    JOIN roles r ON r.id = u.rol_id
    LEFT JOIN sucursales s ON s.id = u.sucursal_id
"""


@auth_bp.route('/login', methods=['POST'])
def login():
    datos = request.get_json(silent=True)
    if not isinstance(datos, dict) or not datos.get('email') or not datos.get('password'):
        return jsonify({'mensaje': 'Correo y contraseña son obligatorios', 'exito': False}), 400

    cursor = None
    try:
        cursor = mysql.connection.cursor()
        cursor.execute("SELECT id, password_hash, activo FROM usuarios WHERE email = %s",
                       (datos['email'].strip().lower(),))
        fila = cursor.fetchone()

        if fila is None or not check_password_hash(fila['password_hash'], datos['password']):
            return jsonify({'mensaje': 'Correo o contraseña incorrectos', 'exito': False}), 401
        if not fila['activo']:
            return jsonify({'mensaje': 'Tu cuenta está desactivada', 'exito': False}), 403

        cursor.execute(SQL_USUARIO + " WHERE u.id = %s", (fila['id'],))
        return jsonify({'usuario': cursor.fetchone(), 'mensaje': 'Bienvenido', 'exito': True}), 200

    except Exception as ex:
        print('An exception occurred:', ex)
        return jsonify({'mensaje': 'Error al iniciar sesión', 'exito': False}), 500
    finally:
        if cursor is not None:
            cursor.close()


@auth_bp.route('/registro', methods=['POST'])
def registro():
    """Solo clientes. El personal lo da de alta un Admin en Usuarios."""
    datos = request.get_json(silent=True)
    campos = ['nombre', 'apellidos', 'email', 'password']
    if not isinstance(datos, dict) or any(not str(datos.get(c, '')).strip() for c in campos):
        return jsonify({'mensaje': 'Faltan campos obligatorios', 'exito': False}), 400
    if len(datos['password']) < 8:
        return jsonify({'mensaje': 'La contraseña debe tener al menos 8 caracteres', 'exito': False}), 400
    if datos.get('acepta_terminos') is not True:
        return jsonify({'mensaje': 'Debes aceptar los Términos y condiciones y el Aviso de privacidad', 'exito': False}), 400

    cursor = None
    try:
        cursor = mysql.connection.cursor()
        email = datos['email'].strip().lower()
        cursor.execute("SELECT id FROM usuarios WHERE email = %s", (email,))
        if cursor.fetchone() is not None:
            return jsonify({'mensaje': 'Ya existe una cuenta con ese correo', 'exito': False}), 409

        cursor.execute("""
            INSERT INTO usuarios (rol_id, nombre, apellidos, email, telefono, password_hash, acepto_terminos_en)
            VALUES (4, %s, %s, %s, %s, %s, NOW())
        """, (datos['nombre'].strip(), datos['apellidos'].strip(), email,
              datos.get('telefono'), generate_password_hash(datos['password'])))
        mysql.connection.commit()

        cursor.execute(SQL_USUARIO + " WHERE u.id = %s", (cursor.lastrowid,))
        return jsonify({'usuario': cursor.fetchone(), 'mensaje': 'Cuenta creada correctamente', 'exito': True}), 201

    except Exception as ex:
        print('An exception occurred:', ex)
        mysql.connection.rollback()
        return jsonify({'mensaje': 'Error al registrar la cuenta', 'exito': False}), 500
    finally:
        if cursor is not None:
            cursor.close()
