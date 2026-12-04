import json
import time
import uuid

from flask import Blueprint, Response, current_app, jsonify, request, stream_with_context
from database import mysql
from helpers.envio import cotizar_envio
from helpers.inventario import mover, descontar_producto, StockInsuficiente

pedidos_bp = Blueprint(
    'pedidos',
    __name__,
    url_prefix='/api/pedidos'
)

# Orden en que avanza un pedido en la barra
FLUJO = {
    'PICKUP': ['PENDIENTE', 'EN_PREPARACION', 'LISTO', 'ENTREGADO'],
    'DOMICILIO': ['PENDIENTE', 'EN_PREPARACION', 'LISTO', 'EN_CAMINO', 'ENTREGADO'],
}

SQL_PEDIDO = """
    SELECT p.*, s.nombre AS sucursal, CONCAT(u.nombre, ' ', u.apellidos) AS cliente, u.telefono AS telefono_cliente,
           CONCAT(d.calle, ', ', d.colonia, ', CP ', d.codigo_postal) AS direccion,
           TIMESTAMPDIFF(MINUTE, p.creado_en, NOW()) AS minutos
    FROM pedidos p
    JOIN sucursales s ON s.id = p.sucursal_id
    JOIN usuarios u ON u.id = p.cliente_id
    LEFT JOIN direcciones d ON d.id = p.direccion_id
"""


def detalle_pedido(cursor, pedido_id):
    cursor.execute("""SELECT d.producto_id, d.nombre_producto, d.cantidad, d.precio_unitario, d.subtotal,
                             pr.tipo, pr.preparacion, pr.imagen_url
                      FROM pedido_detalle d JOIN productos pr ON pr.id = d.producto_id
                      WHERE d.pedido_id = %s""", (pedido_id,))
    return cursor.fetchall()


@pedidos_bp.route('/', methods=['GET'])
def lista_pedidos():
    """Admin: ?sucursal_id=&estado=   ·   Mi cuenta del cliente: ?cliente_id="""
    cursor = None
    try:
        cursor = mysql.connection.cursor()
        sql, params = SQL_PEDIDO + " WHERE 1 = 1", []
        for campo in ('sucursal_id', 'estado', 'cliente_id'):
            if request.args.get(campo):
                sql += f" AND p.{campo} = %s"
                params.append(request.args[campo])
        cursor.execute(sql + " ORDER BY p.creado_en DESC LIMIT 200", params)
        pedidos = cursor.fetchall()
        if request.args.get('cliente_id'):          # el historial del cliente incluye sus productos
            for p in pedidos:
                p['detalle'] = detalle_pedido(cursor, p['id'])
        return jsonify({'pedidos': pedidos, 'exito': True}), 200
    except Exception as ex:
        print('An exception occurred:', ex)
        return jsonify({'mensaje': 'Error al obtener pedidos', 'exito': False}), 500
    finally:
        if cursor is not None:
            cursor.close()


@pedidos_bp.route('/barra', methods=['GET'])
def barra():
    """Tablero de la barra: pedidos activos de una sucursal, agrupados por estado. ?sucursal_id="""
    cursor = None
    try:
        cursor = mysql.connection.cursor()
        sql = SQL_PEDIDO + " WHERE p.estado IN ('PENDIENTE','EN_PREPARACION','LISTO','EN_CAMINO')"
        params = []
        if request.args.get('sucursal_id'):
            sql += " AND p.sucursal_id = %s"
            params.append(request.args['sucursal_id'])
        cursor.execute(sql + " ORDER BY p.creado_en", params)
        pedidos = cursor.fetchall()
        columnas = {'PENDIENTE': [], 'EN_PREPARACION': [], 'LISTO': [], 'EN_CAMINO': []}
        for p in pedidos:
            p['detalle'] = detalle_pedido(cursor, p['id'])
            flujo = FLUJO[p['tipo_entrega']]
            p['siguiente_estado'] = flujo[flujo.index(p['estado']) + 1]
            columnas[p['estado']].append(p)
        return jsonify({'columnas': columnas, 'total': len(pedidos), 'exito': True}), 200
    except Exception as ex:
        print('An exception occurred:', ex)
        return jsonify({'mensaje': 'Error al obtener la barra', 'exito': False}), 500
    finally:
        if cursor is not None:
            cursor.close()


@pedidos_bp.route('/eventos', methods=['GET'])
def eventos():
    """Tiempo real (Server-Sent Events): avisa en cuanto cambia un pedido, sin recargar con F5.
    Cliente: ?cliente_id=   ·   Barra: ?sucursal_id=   (sin filtro: todas las sucursales)
    El navegador se conecta con EventSource y esta función le va mandando mensajes.
    Cada 2 s revisa si algún pedido cambió (estado o fecha de actualización); si sí, manda la lista."""
    filtro, params = '', []
    for campo in ('cliente_id', 'sucursal_id'):
        if request.args.get(campo):
            filtro += f" AND {campo} = %s"
            params.append(request.args[campo])

    def generar():
        ultima_firma = None
        inicio = time.time()
        yield 'retry: 3000\n\n'                        # si se corta, el navegador reconecta en 3 s
        while time.time() - inicio < 300:              # cada 5 min se renueva la conexión
            cursor = mysql.connection.cursor()
            try:
                cursor.execute("""SELECT id, folio, estado, DATE_FORMAT(actualizado_en, '%%Y-%%m-%%dT%%H:%%i:%%s') AS actualizado_en
                                  FROM pedidos WHERE creado_en >= NOW() - INTERVAL 30 DAY""" + filtro +
                               " ORDER BY id DESC LIMIT 100", params)
                pedidos = cursor.fetchall()
            finally:
                cursor.close()
            mysql.connection.commit()                  # suelta la "foto" de la consulta para ver cambios nuevos
            firma = json.dumps(pedidos, default=str)
            if firma != ultima_firma:
                yield f"event: pedidos\ndata: {json.dumps({'pedidos': pedidos}, default=str)}\n\n"
                ultima_firma = firma
            else:
                yield ': latido\n\n'                    # mantiene viva la conexión
            time.sleep(2)

    return Response(stream_with_context(generar()), mimetype='text/event-stream',
                    headers={'Cache-Control': 'no-cache', 'X-Accel-Buffering': 'no'})


@pedidos_bp.route('/<int:id>', methods=['GET'])
def leer_pedido(id):
    """Ticket completo."""
    cursor = None
    try:
        cursor = mysql.connection.cursor()
        cursor.execute(SQL_PEDIDO + " WHERE p.id = %s", (id,))
        pedido = cursor.fetchone()
        if pedido is None:
            return jsonify({'mensaje': 'Pedido no encontrado', 'exito': False}), 404
        pedido['detalle'] = detalle_pedido(cursor, id)
        pedido['pasos'] = FLUJO[pedido['tipo_entrega']]
        # qué productos ya reseñó el cliente (para el botón "Calificar" en Mi cuenta)
        cursor.execute("SELECT producto_id FROM resenas WHERE pedido_id = %s", (id,))
        ya = [r['producto_id'] for r in cursor.fetchall()]
        for d in pedido['detalle']:
            d['puede_resenar'] = pedido['estado'] == 'ENTREGADO' and d['producto_id'] not in ya
        return jsonify({'pedido': pedido, 'exito': True}), 200
    except Exception as ex:
        print('An exception occurred:', ex)
        return jsonify({'mensaje': 'Error al consultar el pedido', 'exito': False}), 500
    finally:
        if cursor is not None:
            cursor.close()


@pedidos_bp.route('/', methods=['POST'])
def registrar_pedido():
    """CHECKOUT. Crea el pedido, simula el pago y descuenta el inventario, todo junto.
    PICKUP: el cliente elige la sucursal. DOMICILIO: el servidor asigna la sucursal más cercana
    con cobertura y calcula el envío por distancia (helpers/envio.py).
    { cliente_id, sucursal_id (solo pickup), tipo_entrega: PICKUP|DOMICILIO, direccion_id?,
      metodo_pago: TARJETA_SIMULADA|PAGO_EN_SUCURSAL, tarjeta?: {numero, vencimiento, cvv},
      notas?, clave_idempotencia?, items: [ {producto_id, cantidad} ] }"""
    datos = request.get_json(silent=True)
    if not isinstance(datos, dict) or any(not datos.get(c) for c in ['cliente_id', 'tipo_entrega', 'metodo_pago']):
        return jsonify({'mensaje': 'Faltan campos obligatorios', 'exito': False}), 400
    if not datos.get('items'):
        return jsonify({'mensaje': 'El carrito está vacío', 'exito': False}), 400
    if datos['tipo_entrega'] not in FLUJO:
        return jsonify({'mensaje': 'Tipo de entrega inválido', 'exito': False}), 400
    if datos['tipo_entrega'] == 'DOMICILIO' and not datos.get('direccion_id'):
        return jsonify({'mensaje': 'Elige una dirección de entrega', 'exito': False}), 400
    if datos['tipo_entrega'] == 'PICKUP' and not datos.get('sucursal_id'):
        return jsonify({'mensaje': 'Elige la sucursal donde recoges', 'exito': False}), 400
    if datos['metodo_pago'] == 'PAGO_EN_SUCURSAL' and datos['tipo_entrega'] != 'PICKUP':
        return jsonify({'mensaje': 'El pago en sucursal solo aplica para recoger en tienda', 'exito': False}), 400

    # ---- Pago simulado (no se guarda la tarjeta, solo una referencia) ----
    referencia = None
    if datos['metodo_pago'] == 'TARJETA_SIMULADA':
        t = datos.get('tarjeta') or {}
        numero = str(t.get('numero', '')).replace(' ', '')
        if not (numero.isdigit() and len(numero) == 16) or len(str(t.get('cvv', ''))) != 3 or not t.get('vencimiento'):
            return jsonify({'mensaje': 'Datos de la tarjeta inválidos', 'exito': False}), 400
        if numero.endswith('0002'):
            return jsonify({'mensaje': 'Pago rechazado por el banco (simulación)', 'exito': False}), 402
        referencia = 'SIM-' + uuid.uuid4().hex[:6].upper()

    cursor = None
    try:
        cursor = mysql.connection.cursor()

        # PWA: si la app reintenta el mismo pago, se regresa el pedido que ya existe
        if datos.get('clave_idempotencia'):
            cursor.execute("SELECT id, folio FROM pedidos WHERE clave_idempotencia = %s", (datos['clave_idempotencia'],))
            previo = cursor.fetchone()
            if previo:
                return jsonify({'mensaje': 'Este pedido ya se había registrado', 'id': previo['id'],
                                'folio': previo['folio'], 'exito': True}), 200

        envio, distancia = 0, None
        if datos['tipo_entrega'] == 'DOMICILIO':
            cursor.execute("""SELECT latitud, longitud FROM direcciones
                              WHERE id = %s AND usuario_id = %s AND activo = 1""",
                           (datos['direccion_id'], datos['cliente_id']))
            direccion = cursor.fetchone()
            if direccion is None:
                return jsonify({'mensaje': 'Dirección de entrega inválida', 'exito': False}), 400
            _, elegida = cotizar_envio(cursor, direccion['latitud'], direccion['longitud'])
            if elegida is None:
                return jsonify({'mensaje': 'Tu dirección está fuera de la zona de entrega o no hay sucursal abierta que llegue',
                                'exito': False}), 409
            datos['sucursal_id'] = elegida['sucursal_id']      # el servidor decide, no la app
            envio, distancia = elegida['costo_envio'], elegida['distancia_km']

        cursor.execute("""SELECT nombre, activo, CURTIME() BETWEEN hora_apertura AND hora_cierre AS abierta
                          FROM sucursales WHERE id = %s""", (datos['sucursal_id'],))
        sucursal = cursor.fetchone()
        if sucursal is None or not sucursal['activo']:
            return jsonify({'mensaje': 'Sucursal no disponible', 'exito': False}), 400
        if current_app.config['VALIDAR_HORARIO'] and not sucursal['abierta']:
            return jsonify({'mensaje': f"{sucursal['nombre']} está cerrada en este momento", 'exito': False}), 409

        # El precio SIEMPRE lo pone el servidor (con la promoción vigente), nunca la app
        lineas = []
        for item in datos['items']:
            cursor.execute("SELECT id, nombre, precio_vigente FROM vw_catalogo WHERE id = %s", (item['producto_id'],))
            producto = cursor.fetchone()
            if producto is None:
                return jsonify({'mensaje': 'Un producto del carrito ya no está disponible', 'exito': False}), 409
            lineas.append((producto, int(item['cantidad'])))
        subtotal = sum(p['precio_vigente'] * c for p, c in lineas)

        cursor.execute("""
            INSERT INTO pedidos (folio, clave_idempotencia, cliente_id, sucursal_id, tipo_entrega, direccion_id, distancia_km,
                                 subtotal, costo_envio, total, metodo_pago, estado_pago, referencia_pago, notas)
            VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
        """, ('T' + uuid.uuid4().hex[:16], datos.get('clave_idempotencia'), datos['cliente_id'], datos['sucursal_id'],
              datos['tipo_entrega'], datos.get('direccion_id') if datos['tipo_entrega'] == 'DOMICILIO' else None, distancia,
              subtotal, envio, subtotal + envio, datos['metodo_pago'],
              'PAGADO' if referencia else 'PENDIENTE', referencia, datos.get('notas')))
        pedido_id = cursor.lastrowid
        folio = f'ICH-{pedido_id:04d}'
        cursor.execute("UPDATE pedidos SET folio = %s WHERE id = %s", (folio, pedido_id))

        for producto, cantidad in lineas:
            cursor.execute("""INSERT INTO pedido_detalle (pedido_id, producto_id, nombre_producto, cantidad, precio_unitario)
                              VALUES (%s, %s, %s, %s, %s)""",
                           (pedido_id, producto['id'], producto['nombre'], cantidad, producto['precio_vigente']))
            # Descuenta receta (preparado) o piezas (reventa) y lo registra en el Kardex
            descontar_producto(cursor, datos['sucursal_id'], producto['id'], cantidad,
                               pedido_id, datos['cliente_id'], folio)

        mysql.connection.commit()
        return jsonify({'mensaje': f'Pedido {folio} confirmado', 'id': pedido_id, 'folio': folio,
                        'sucursal': sucursal['nombre'], 'total': subtotal + envio, 'referencia_pago': referencia, 'exito': True}), 201

    except StockInsuficiente as ex:
        mysql.connection.rollback()          # no se guarda nada: ni pedido ni descuentos
        return jsonify({'mensaje': str(ex), 'exito': False}), 409
    except Exception as ex:
        print('An exception occurred:', ex)
        mysql.connection.rollback()
        return jsonify({'mensaje': 'Error al registrar el pedido', 'exito': False}), 500
    finally:
        if cursor is not None:
            cursor.close()


@pedidos_bp.route('/<int:id>/avanzar', methods=['PUT'])
def avanzar_pedido(id):
    """Barra: pasa el pedido al siguiente estado. { usuario_id }"""
    datos = request.get_json(silent=True) or {}
    cursor = None
    try:
        cursor = mysql.connection.cursor()
        cursor.execute("SELECT * FROM pedidos WHERE id = %s FOR UPDATE", (id,))
        pedido = cursor.fetchone()
        if pedido is None:
            return jsonify({'mensaje': 'Pedido no encontrado', 'exito': False}), 404

        # Gerente y Barista solo mueven pedidos de su sucursal
        cursor.execute("SELECT rol_id, sucursal_id FROM usuarios WHERE id = %s", (datos.get('usuario_id'),))
        usuario = cursor.fetchone()
        if usuario is None or usuario['rol_id'] == 4 or \
                (usuario['rol_id'] in (2, 3) and usuario['sucursal_id'] != pedido['sucursal_id']):
            return jsonify({'mensaje': 'No puedes mover pedidos de esta sucursal', 'exito': False}), 403

        flujo = FLUJO[pedido['tipo_entrega']]
        if pedido['estado'] not in flujo or pedido['estado'] == flujo[-1]:
            return jsonify({'mensaje': f"El pedido ya está {pedido['estado']}", 'exito': False}), 409
        nuevo = flujo[flujo.index(pedido['estado']) + 1]

        # Si pagará en sucursal, al entregarlo queda pagado
        pago = 'PAGADO' if nuevo == 'ENTREGADO' and pedido['metodo_pago'] == 'PAGO_EN_SUCURSAL' else pedido['estado_pago']
        cursor.execute("UPDATE pedidos SET estado = %s, estado_pago = %s WHERE id = %s", (nuevo, pago, id))
        mysql.connection.commit()
        return jsonify({'mensaje': f'Pedido {nuevo}', 'estado': nuevo, 'exito': True}), 200
    except Exception as ex:
        print('An exception occurred:', ex)
        mysql.connection.rollback()
        return jsonify({'mensaje': 'Error al avanzar el pedido', 'exito': False}), 500
    finally:
        if cursor is not None:
            cursor.close()


@pedidos_bp.route('/<int:id>/cancelar', methods=['PUT'])
def cancelar_pedido(id):
    """Solo el CLIENTE (mientras está PENDIENTE) o un ADMIN. { usuario_id, motivo }
    - PENDIENTE: todo regresa al inventario.
    - Ya en preparación: regresa, pero los insumos se registran como MERMA (la bebida ya se hizo)."""
    datos = request.get_json(silent=True) or {}
    cursor = None
    try:
        cursor = mysql.connection.cursor()
        cursor.execute("SELECT * FROM pedidos WHERE id = %s FOR UPDATE", (id,))
        pedido = cursor.fetchone()
        if pedido is None:
            return jsonify({'mensaje': 'Pedido no encontrado', 'exito': False}), 404

        cursor.execute("SELECT rol_id FROM usuarios WHERE id = %s", (datos.get('usuario_id'),))
        usuario = cursor.fetchone()
        es_admin = usuario is not None and usuario['rol_id'] == 1
        es_su_cliente = usuario is not None and usuario['rol_id'] == 4 and pedido['cliente_id'] == datos.get('usuario_id')
        if not (es_admin or es_su_cliente):
            return jsonify({'mensaje': 'Solo el cliente o un administrador pueden cancelar', 'exito': False}), 403
        if es_su_cliente and pedido['estado'] != 'PENDIENTE':
            return jsonify({'mensaje': 'Tu pedido ya se está preparando; ya no se puede cancelar', 'exito': False}), 409
        if pedido['estado'] in ('ENTREGADO', 'CANCELADO'):
            return jsonify({'mensaje': f"El pedido ya está {pedido['estado']}", 'exito': False}), 409

        ya_preparado = pedido['estado'] != 'PENDIENTE'
        # Se revierte exactamente lo que se descontó (lo dice el Kardex)
        cursor.execute("""SELECT insumo_id, producto_id, SUM(cantidad) AS cantidad FROM movimientos
                          WHERE pedido_id = %s AND tipo = 'VENTA' GROUP BY insumo_id, producto_id""", (id,))
        for m in cursor.fetchall():
            mover(cursor, pedido['sucursal_id'], m['insumo_id'], m['producto_id'], 'CANCELACION', -m['cantidad'],
                  usuario_id=datos['usuario_id'], pedido_id=id, motivo=f"Reintegro por cancelación {pedido['folio']}")
            if ya_preparado and m['insumo_id']:
                mover(cursor, pedido['sucursal_id'], m['insumo_id'], None, 'MERMA', m['cantidad'],
                      usuario_id=datos['usuario_id'], pedido_id=id, motivo=f"Bebida preparada y cancelada {pedido['folio']}")

        pago = 'REEMBOLSADO' if pedido['estado_pago'] == 'PAGADO' else pedido['estado_pago']
        cursor.execute("""UPDATE pedidos SET estado = 'CANCELADO', estado_pago = %s, cancelado_por = %s,
                          motivo_cancelacion = %s WHERE id = %s""",
                       (pago, datos['usuario_id'], datos.get('motivo') or 'Sin motivo', id))
        mysql.connection.commit()
        return jsonify({'mensaje': 'Pedido cancelado' + ('; los insumos quedaron como merma' if ya_preparado else ''),
                        'merma': ya_preparado, 'exito': True}), 200
    except Exception as ex:
        print('An exception occurred:', ex)
        mysql.connection.rollback()
        return jsonify({'mensaje': 'Error al cancelar el pedido', 'exito': False}), 500
    finally:
        if cursor is not None:
            cursor.close()
