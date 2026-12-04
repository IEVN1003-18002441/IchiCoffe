from flask import Blueprint, jsonify, request
from database import mysql

sucursales_bp = Blueprint(
    'sucursales',
    __name__,
    url_prefix='/api/sucursales'
)

SQL_LISTA = """
    SELECT s.*,
           CURTIME() BETWEEN s.hora_apertura AND s.hora_cierre AS abierta_ahora,
           (SELECT GROUP_CONCAT(CONCAT(u.nombre, ' ', u.apellidos)) FROM usuarios u
             WHERE u.sucursal_id = s.id AND u.rol_id = 2 AND u.activo = 1) AS gerente,
           (SELECT COUNT(*) FROM vw_stock v WHERE v.sucursal_id = s.id AND v.en_alerta = 1) AS alertas
    FROM sucursales s
"""
CAMPOS = ['nombre', 'direccion', 'codigo_postal', 'telefono', 'hora_apertura', 'hora_cierre',
          'latitud', 'longitud', 'costo_envio', 'costo_km', 'radio_km']   # envío = base + km × distancia, hasta radio_km


@sucursales_bp.route('/', methods=['GET'])
def lista_sucursales():
    """?activas=1 para la tienda (solo las que están abiertas al público)."""
    cursor = None
    try:
        cursor = mysql.connection.cursor()
        sql = SQL_LISTA + (" WHERE s.activo = 1" if request.args.get('activas') == '1' else "")
        cursor.execute(sql + " ORDER BY s.id")
        return jsonify({'sucursales': cursor.fetchall(), 'mensaje': 'Lista de sucursales', 'exito': True}), 200
    except Exception as ex:
        print('An exception occurred:', ex)
        return jsonify({'mensaje': 'Error al obtener sucursales', 'exito': False}), 500
    finally:
        if cursor is not None:
            cursor.close()


@sucursales_bp.route('/<int:id>', methods=['GET'])
def leer_sucursal(id):
    cursor = None
    try:
        cursor = mysql.connection.cursor()
        cursor.execute(SQL_LISTA + " WHERE s.id = %s", (id,))
        sucursal = cursor.fetchone()
        if sucursal is None:
            return jsonify({'mensaje': 'Sucursal no encontrada', 'exito': False}), 404
        return jsonify({'sucursal': sucursal, 'exito': True}), 200
    except Exception as ex:
        print('An exception occurred:', ex)
        return jsonify({'mensaje': 'Error al consultar la sucursal', 'exito': False}), 500
    finally:
        if cursor is not None:
            cursor.close()


@sucursales_bp.route('/', methods=['POST'])
def registrar_sucursal():
    datos = request.get_json(silent=True)
    if not isinstance(datos, dict) or any(str(datos.get(c, '')).strip() == '' for c in CAMPOS):
        return jsonify({'mensaje': 'Faltan campos obligatorios', 'exito': False}), 400

    cursor = None
    try:
        cursor = mysql.connection.cursor()
        cursor.execute(f"INSERT INTO sucursales ({', '.join(CAMPOS)}) VALUES ({', '.join(['%s'] * len(CAMPOS))})",
                       tuple(datos[c] for c in CAMPOS))
        nueva = cursor.lastrowid
        # La sucursal nueva arranca con inventario en 0 de todos los insumos y productos de reventa
        cursor.execute("INSERT INTO existencias (sucursal_id, insumo_id) SELECT %s, id FROM insumos", (nueva,))
        cursor.execute("""INSERT INTO existencias (sucursal_id, producto_id)
                          SELECT %s, id FROM productos WHERE tipo = 'REVENTA'""", (nueva,))
        mysql.connection.commit()
        return jsonify({'mensaje': 'Sucursal registrada correctamente', 'id': nueva, 'exito': True}), 201
    except Exception as ex:
        print('An exception occurred:', ex)
        mysql.connection.rollback()
        return jsonify({'mensaje': 'Error al registrar la sucursal', 'exito': False}), 500
    finally:
        if cursor is not None:
            cursor.close()


@sucursales_bp.route('/<int:id>', methods=['PUT'])
def modificar_sucursal(id):
    datos = request.get_json(silent=True)
    if not isinstance(datos, dict) or any(str(datos.get(c, '')).strip() == '' for c in CAMPOS):
        return jsonify({'mensaje': 'Faltan campos obligatorios', 'exito': False}), 400

    cursor = None
    try:
        cursor = mysql.connection.cursor()
        cursor.execute("SELECT id FROM sucursales WHERE id = %s", (id,))
        if cursor.fetchone() is None:
            return jsonify({'mensaje': 'Sucursal no encontrada', 'exito': False}), 404
        cursor.execute(f"UPDATE sucursales SET {', '.join(c + ' = %s' for c in CAMPOS)}, activo = %s WHERE id = %s",
                       tuple(datos[c] for c in CAMPOS) + (datos.get('activo', 1), id))
        mysql.connection.commit()
        return jsonify({'mensaje': 'Sucursal modificada correctamente', 'exito': True}), 200
    except Exception as ex:
        print('An exception occurred:', ex)
        mysql.connection.rollback()
        return jsonify({'mensaje': 'Error al modificar la sucursal', 'exito': False}), 500
    finally:
        if cursor is not None:
            cursor.close()


@sucursales_bp.route('/<int:id>', methods=['DELETE'])
def eliminar_sucursal(id):
    """Baja lógica: deja de aparecer en la tienda, pero se conserva su historial."""
    cursor = None
    try:
        cursor = mysql.connection.cursor()
        cursor.execute("UPDATE sucursales SET activo = 0 WHERE id = %s", (id,))
        if cursor.rowcount == 0:
            return jsonify({'mensaje': 'Sucursal no encontrada', 'exito': False}), 404
        mysql.connection.commit()
        return jsonify({'mensaje': 'Sucursal desactivada correctamente', 'exito': True}), 200
    except Exception as ex:
        print('An exception occurred:', ex)
        mysql.connection.rollback()
        return jsonify({'mensaje': 'Error al desactivar la sucursal', 'exito': False}), 500
    finally:
        if cursor is not None:
            cursor.close()
