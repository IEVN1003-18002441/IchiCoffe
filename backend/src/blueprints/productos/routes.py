import os
import uuid

from flask import Blueprint, jsonify, request
from PIL import Image, ImageOps, UnidentifiedImageError

from database import mysql

productos_bp = Blueprint(
    'productos',
    __name__,
    url_prefix='/api/productos'
)

CAMPOS = ['categoria_id', 'nombre', 'descripcion', 'tipo', 'precio', 'precio_promo', 'promo_fin', 'costo', 'imagen_url']


def validar(datos):
    if not isinstance(datos, dict) or any(str(datos.get(c, '')).strip() == '' for c in ['categoria_id', 'nombre', 'tipo', 'precio']):
        return 'Faltan campos obligatorios'
    if datos['tipo'] not in ('PREPARADO', 'REVENTA'):
        return 'El tipo debe ser PREPARADO o REVENTA'
    if float(datos['precio']) <= 0:
        return 'El precio debe ser mayor a 0'
    if datos.get('precio_promo') and (float(datos['precio_promo']) >= float(datos['precio']) or not datos.get('promo_fin')):
        return 'La promoción debe ser menor al precio y tener fecha de fin'
    return None


def valores(datos):
    """Convierte vacíos en NULL para MySQL."""
    return tuple(datos.get(c) if datos.get(c) not in ('', None) else None for c in CAMPOS)


@productos_bp.route('/', methods=['GET'])
def lista_productos():
    """Tienda: ?tienda=1&sucursal_id=&categoria_id=&q=&promo=1  (solo activos, con precio vigente y estrellas).
    Con sucursal_id agrega 'disponibles': cuántas piezas o bebidas alcanzan HOY en esa sucursal.
    Admin: sin parámetros, todos los productos."""
    cursor = None
    try:
        cursor = mysql.connection.cursor()
        if request.args.get('tienda') == '1':
            sql = """SELECT v.*, COALESCE(d.porciones, 0) AS disponibles
                     FROM vw_catalogo v
                     LEFT JOIN vw_disponibilidad d ON d.producto_id = v.id AND d.sucursal_id = %s
                     WHERE 1 = 1"""
            params = [request.args.get('sucursal_id', 1)]
            if request.args.get('categoria_id'):
                sql += " AND categoria_id = %s"
                params.append(request.args['categoria_id'])
            if request.args.get('q'):
                sql += " AND nombre LIKE %s"
                params.append(f"%{request.args['q']}%")
            if request.args.get('promo') == '1':
                sql += " AND en_promocion = 1"
            cursor.execute(sql + " ORDER BY categoria_id, nombre", params)
        else:
            cursor.execute("""SELECT p.*, c.nombre AS categoria FROM productos p
                              JOIN categorias c ON c.id = p.categoria_id ORDER BY c.orden, p.nombre""")
        return jsonify({'productos': cursor.fetchall(), 'mensaje': 'Lista de productos', 'exito': True}), 200
    except Exception as ex:
        print('An exception occurred:', ex)
        return jsonify({'mensaje': 'Error al obtener productos', 'exito': False}), 500
    finally:
        if cursor is not None:
            cursor.close()


@productos_bp.route('/<int:id>', methods=['GET'])
def leer_producto(id):
    """Detalle para la tienda: datos + reseñas visibles."""
    cursor = None
    try:
        cursor = mysql.connection.cursor()
        cursor.execute("""SELECT p.*, c.nombre AS categoria, v.precio_vigente, v.en_promocion, v.calificacion
                          FROM productos p JOIN categorias c ON c.id = p.categoria_id
                          LEFT JOIN vw_catalogo v ON v.id = p.id WHERE p.id = %s""", (id,))
        producto = cursor.fetchone()
        if producto is None:
            return jsonify({'mensaje': 'Producto no encontrado', 'exito': False}), 404

        cursor.execute("""SELECT r.calificacion, r.comentario, r.respuesta, r.creado_en,
                                 CONCAT(u.nombre, ' ', LEFT(u.apellidos, 1), '.') AS cliente
                          FROM resenas r JOIN usuarios u ON u.id = r.cliente_id
                          WHERE r.producto_id = %s AND r.visible = 1 ORDER BY r.creado_en DESC""", (id,))
        producto['resenas'] = cursor.fetchall()

        # Lo que lleva (solo nombres y sin vasos ni tapas; las cantidades son secreto de la receta)
        cursor.execute("""SELECT i.nombre FROM recetas r JOIN insumos i ON i.id = r.insumo_id
                          WHERE r.producto_id = %s AND i.unidad <> 'pza' ORDER BY r.cantidad DESC""", (id,))
        producto['ingredientes'] = [f['nombre'] for f in cursor.fetchall()]

        if request.args.get('sucursal_id'):
            cursor.execute("SELECT porciones FROM vw_disponibilidad WHERE producto_id = %s AND sucursal_id = %s",
                           (id, request.args['sucursal_id']))
            fila = cursor.fetchone()
            producto['disponibles'] = int(fila['porciones']) if fila else 0
        return jsonify({'producto': producto, 'exito': True}), 200
    except Exception as ex:
        print('An exception occurred:', ex)
        return jsonify({'mensaje': 'Error al consultar el producto', 'exito': False}), 500
    finally:
        if cursor is not None:
            cursor.close()


@productos_bp.route('/', methods=['POST'])
def registrar_producto():
    datos = request.get_json(silent=True)
    error = validar(datos)
    if error:
        return jsonify({'mensaje': error, 'exito': False}), 400

    cursor = None
    try:
        cursor = mysql.connection.cursor()
        cursor.execute(f"INSERT INTO productos ({', '.join(CAMPOS)}) VALUES ({', '.join(['%s'] * len(CAMPOS))})",
                       valores(datos))
        nuevo = cursor.lastrowid
        if datos['tipo'] == 'REVENTA':
            # Los de reventa llevan existencias por sucursal (empiezan en 0)
            cursor.execute("""INSERT INTO existencias (sucursal_id, producto_id, stock_minimo)
                              SELECT id, %s, %s FROM sucursales""", (nuevo, datos.get('stock_minimo', 0)))
        mysql.connection.commit()
        return jsonify({'mensaje': 'Producto registrado correctamente', 'id': nuevo, 'exito': True}), 201
    except Exception as ex:
        print('An exception occurred:', ex)
        mysql.connection.rollback()
        return jsonify({'mensaje': 'Error al registrar el producto', 'exito': False}), 500
    finally:
        if cursor is not None:
            cursor.close()


@productos_bp.route('/<int:id>', methods=['PUT'])
def modificar_producto(id):
    datos = request.get_json(silent=True)
    error = validar(datos)
    if error:
        return jsonify({'mensaje': error, 'exito': False}), 400

    cursor = None
    try:
        cursor = mysql.connection.cursor()
        cursor.execute("SELECT tipo FROM productos WHERE id = %s", (id,))
        actual = cursor.fetchone()
        if actual is None:
            return jsonify({'mensaje': 'Producto no encontrado', 'exito': False}), 404
        if actual['tipo'] != datos['tipo']:
            return jsonify({'mensaje': 'El tipo de un producto no se puede cambiar', 'exito': False}), 400
        cursor.execute(f"UPDATE productos SET {', '.join(c + ' = %s' for c in CAMPOS)}, activo = %s WHERE id = %s",
                       valores(datos) + (datos.get('activo', 1), id))
        mysql.connection.commit()
        return jsonify({'mensaje': 'Producto modificado correctamente', 'exito': True}), 200
    except Exception as ex:
        print('An exception occurred:', ex)
        mysql.connection.rollback()
        return jsonify({'mensaje': 'Error al modificar el producto', 'exito': False}), 500
    finally:
        if cursor is not None:
            cursor.close()


@productos_bp.route('/<int:id>', methods=['DELETE'])
def eliminar_producto(id):
    """Baja lógica: deja de venderse pero sigue en los tickets viejos."""
    cursor = None
    try:
        cursor = mysql.connection.cursor()
        cursor.execute("UPDATE productos SET activo = 0 WHERE id = %s", (id,))
        if cursor.rowcount == 0:
            return jsonify({'mensaje': 'Producto no encontrado', 'exito': False}), 404
        mysql.connection.commit()
        return jsonify({'mensaje': 'Producto desactivado correctamente', 'exito': True}), 200
    except Exception as ex:
        print('An exception occurred:', ex)
        mysql.connection.rollback()
        return jsonify({'mensaje': 'Error al desactivar el producto', 'exito': False}), 500
    finally:
        if cursor is not None:
            cursor.close()


CARPETA_FOTOS = os.path.join(os.path.dirname(__file__), '..', '..', 'uploads', 'productos')


@productos_bp.route('/<int:id>/imagen', methods=['POST'])
def subir_imagen(id):
    """Recibe una foto en cualquier formato (jpg, png, gif, bmp, tiff, webp, avif...)
    y la guarda SIEMPRE como .webp de máximo 800 px: pesa mucho menos y carga rápido en la PWA."""
    archivo = request.files.get('imagen')
    if archivo is None or archivo.filename == '':
        return jsonify({'mensaje': 'Selecciona una imagen', 'exito': False}), 400
    try:
        foto = Image.open(archivo.stream)
        foto = ImageOps.exif_transpose(foto)                 # respeta la rotación de las fotos del celular
        foto = foto.convert('RGBA' if foto.mode in ('RGBA', 'LA', 'P') else 'RGB')
        foto.thumbnail((800, 800))
    except (UnidentifiedImageError, OSError):
        return jsonify({'mensaje': 'El archivo no es una imagen válida', 'exito': False}), 400

    cursor = None
    try:
        cursor = mysql.connection.cursor()
        cursor.execute("SELECT imagen_url FROM productos WHERE id = %s", (id,))
        producto = cursor.fetchone()
        if producto is None:
            return jsonify({'mensaje': 'Producto no encontrado', 'exito': False}), 404

        os.makedirs(CARPETA_FOTOS, exist_ok=True)
        nombre = f"{id}-{uuid.uuid4().hex[:8]}.webp"       # nombre nuevo = el navegador no usa la foto vieja en caché
        foto.save(os.path.join(CARPETA_FOTOS, nombre), 'WEBP', quality=82, method=6)
        url = f"/uploads/productos/{nombre}"
        cursor.execute("UPDATE productos SET imagen_url = %s WHERE id = %s", (url, id))
        mysql.connection.commit()

        anterior = producto['imagen_url'] or ''
        if anterior.startswith('/uploads/productos/'):        # borra la foto anterior que ya no se usa
            ruta = os.path.join(CARPETA_FOTOS, os.path.basename(anterior))
            if os.path.exists(ruta):
                os.remove(ruta)
        return jsonify({'mensaje': 'Foto guardada en formato WebP', 'imagen_url': url, 'exito': True}), 200
    except Exception as ex:
        print('An exception occurred:', ex)
        mysql.connection.rollback()
        return jsonify({'mensaje': 'Error al guardar la foto', 'exito': False}), 500
    finally:
        if cursor is not None:
            cursor.close()
