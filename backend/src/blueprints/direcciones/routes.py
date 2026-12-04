from flask import Blueprint, jsonify, request
from database import mysql
from helpers.envio import cotizar_envio

direcciones_bp = Blueprint(
    'direcciones',
    __name__,
    url_prefix='/api/direcciones'
)

CAMPOS = ['alias', 'calle', 'colonia', 'codigo_postal', 'latitud', 'longitud']   # lat/lng: punto marcado en el mapa


@direcciones_bp.route('/', methods=['GET'])
def lista_direcciones():
    """Libreta de un cliente: ?usuario_id="""
    usuario_id = request.args.get('usuario_id')
    if not usuario_id:
        return jsonify({'mensaje': 'Falta el usuario_id', 'exito': False}), 400
    cursor = None
    try:
        cursor = mysql.connection.cursor()
        cursor.execute("""SELECT * FROM direcciones WHERE usuario_id = %s AND activo = 1
                          ORDER BY es_principal DESC, id""", (usuario_id,))
        return jsonify({'direcciones': cursor.fetchall(), 'exito': True}), 200
    except Exception as ex:
        print('An exception occurred:', ex)
        return jsonify({'mensaje': 'Error al obtener direcciones', 'exito': False}), 500
    finally:
        if cursor is not None:
            cursor.close()


@direcciones_bp.route('/<int:id>/envio', methods=['GET'])
def cotizar_direccion(id):
    """Checkout: qué sucursal envía a esta dirección, a cuántos km y cuánto cuesta."""
    cursor = None
    try:
        cursor = mysql.connection.cursor()
        cursor.execute("SELECT latitud, longitud FROM direcciones WHERE id = %s AND activo = 1", (id,))
        direccion = cursor.fetchone()
        if direccion is None:
            return jsonify({'mensaje': 'Dirección no encontrada', 'exito': False}), 404
        opciones, elegida = cotizar_envio(cursor, direccion['latitud'], direccion['longitud'])
        if elegida is None:
            cerca = opciones[0] if opciones else None
            mensaje = ('Las sucursales que llegan a tu dirección están cerradas ahora'
                       if any(o['en_cobertura'] for o in opciones)
                       else f"Tu dirección está fuera de la zona de entrega (la más cercana está a {cerca['distancia_km']} km)")
            return jsonify({'mensaje': mensaje, 'envio': None, 'opciones': opciones, 'exito': False}), 200
        return jsonify({'envio': elegida, 'opciones': opciones, 'exito': True}), 200
    except Exception as ex:
        print('An exception occurred:', ex)
        return jsonify({'mensaje': 'Error al calcular el envío', 'exito': False}), 500
    finally:
        if cursor is not None:
            cursor.close()


@direcciones_bp.route('/', methods=['POST'])
def registrar_direccion():
    datos = request.get_json(silent=True)
    if not isinstance(datos, dict) or any(not str(datos.get(c, '')).strip() for c in CAMPOS + ['usuario_id']):
        return jsonify({'mensaje': 'Faltan campos obligatorios', 'exito': False}), 400
    cursor = None
    try:
        cursor = mysql.connection.cursor()
        if datos.get('es_principal'):   # solo puede haber una principal
            cursor.execute("UPDATE direcciones SET es_principal = 0 WHERE usuario_id = %s", (datos['usuario_id'],))
        cursor.execute("""INSERT INTO direcciones (usuario_id, alias, calle, colonia, codigo_postal, referencias,
                                                  latitud, longitud, es_principal)
                          VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s)""",
                       (datos['usuario_id'], datos['alias'], datos['calle'], datos['colonia'], datos['codigo_postal'],
                        datos.get('referencias'), datos['latitud'], datos['longitud'], 1 if datos.get('es_principal') else 0))
        mysql.connection.commit()
        return jsonify({'mensaje': 'Dirección guardada correctamente', 'id': cursor.lastrowid, 'exito': True}), 201
    except Exception as ex:
        print('An exception occurred:', ex)
        mysql.connection.rollback()
        return jsonify({'mensaje': 'Error al guardar la dirección', 'exito': False}), 500
    finally:
        if cursor is not None:
            cursor.close()


@direcciones_bp.route('/<int:id>', methods=['PUT'])
def modificar_direccion(id):
    datos = request.get_json(silent=True)
    if not isinstance(datos, dict) or any(not str(datos.get(c, '')).strip() for c in CAMPOS):
        return jsonify({'mensaje': 'Faltan campos obligatorios', 'exito': False}), 400
    cursor = None
    try:
        cursor = mysql.connection.cursor()
        cursor.execute("SELECT usuario_id FROM direcciones WHERE id = %s", (id,))
        fila = cursor.fetchone()
        if fila is None:
            return jsonify({'mensaje': 'Dirección no encontrada', 'exito': False}), 404
        if datos.get('es_principal'):
            cursor.execute("UPDATE direcciones SET es_principal = 0 WHERE usuario_id = %s", (fila['usuario_id'],))
        cursor.execute("""UPDATE direcciones SET alias = %s, calle = %s, colonia = %s, codigo_postal = %s,
                          referencias = %s, latitud = %s, longitud = %s, es_principal = %s WHERE id = %s""",
                       (datos['alias'], datos['calle'], datos['colonia'], datos['codigo_postal'], datos.get('referencias'),
                        datos['latitud'], datos['longitud'], 1 if datos.get('es_principal') else 0, id))
        mysql.connection.commit()
        return jsonify({'mensaje': 'Dirección modificada correctamente', 'exito': True}), 200
    except Exception as ex:
        print('An exception occurred:', ex)
        mysql.connection.rollback()
        return jsonify({'mensaje': 'Error al modificar la dirección', 'exito': False}), 500
    finally:
        if cursor is not None:
            cursor.close()


@direcciones_bp.route('/<int:id>', methods=['DELETE'])
def eliminar_direccion(id):
    """Baja lógica: los pedidos que ya la usaron no se rompen."""
    cursor = None
    try:
        cursor = mysql.connection.cursor()
        cursor.execute("UPDATE direcciones SET activo = 0, es_principal = 0 WHERE id = %s", (id,))
        if cursor.rowcount == 0:
            return jsonify({'mensaje': 'Dirección no encontrada', 'exito': False}), 404
        mysql.connection.commit()
        return jsonify({'mensaje': 'Dirección eliminada correctamente', 'exito': True}), 200
    except Exception as ex:
        print('An exception occurred:', ex)
        mysql.connection.rollback()
        return jsonify({'mensaje': 'Error al eliminar la dirección', 'exito': False}), 500
    finally:
        if cursor is not None:
            cursor.close()
