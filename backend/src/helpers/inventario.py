"""Funciones de inventario que usan varios módulos (pedidos, compras e inventario).

Regla: cada vez que cambia el stock se hacen DOS cosas con el mismo cursor:
  1. se actualiza existencias.stock_actual
  2. se guarda el movimiento en el Kardex (tabla movimientos)
El commit lo hace la ruta que llama, así se guarda todo junto o nada.
"""


class StockInsuficiente(Exception):
    """Se lanza cuando no alcanza el inventario."""
    pass


def mover(cursor, sucursal_id, insumo_id, producto_id, tipo, cantidad,
          usuario_id=None, pedido_id=None, compra_id=None, referencia=None, motivo=None):
    """cantidad positiva = entra, negativa = sale. Regresa el nuevo saldo."""
    columna = 'insumo_id' if insumo_id else 'producto_id'
    articulo_id = insumo_id or producto_id

    # Si la sucursal aún no tiene renglón para ese artículo, se crea en 0
    cursor.execute(f"INSERT IGNORE INTO existencias (sucursal_id, {columna}) VALUES (%s, %s)",
                   (sucursal_id, articulo_id))

    # FOR UPDATE bloquea el renglón: dos pedidos al mismo tiempo no venden el mismo último pastel
    cursor.execute(f"SELECT stock_actual FROM existencias WHERE sucursal_id = %s AND {columna} = %s FOR UPDATE",
                   (sucursal_id, articulo_id))
    actual = float(cursor.fetchone()['stock_actual'])
    nuevo = actual + float(cantidad)

    if nuevo < 0:
        if insumo_id:
            cursor.execute("SELECT nombre FROM insumos WHERE id = %s", (insumo_id,))
        else:
            cursor.execute("SELECT nombre FROM productos WHERE id = %s", (producto_id,))
        raise StockInsuficiente(f"No hay suficiente {cursor.fetchone()['nombre']} (hay {actual:g})")

    cursor.execute(f"UPDATE existencias SET stock_actual = %s WHERE sucursal_id = %s AND {columna} = %s",
                   (nuevo, sucursal_id, articulo_id))

    if insumo_id:
        cursor.execute("SELECT costo_unitario AS costo FROM insumos WHERE id = %s", (insumo_id,))
    else:
        cursor.execute("SELECT COALESCE(costo, 0) AS costo FROM productos WHERE id = %s", (producto_id,))
    costo = cursor.fetchone()['costo']

    cursor.execute("""
        INSERT INTO movimientos (sucursal_id, insumo_id, producto_id, tipo, cantidad, saldo_resultante,
                                 costo_unitario, pedido_id, compra_id, usuario_id, referencia, motivo)
        VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
    """, (sucursal_id, insumo_id, producto_id, tipo, cantidad, nuevo, costo,
          pedido_id, compra_id, usuario_id, referencia, motivo))
    return nuevo


def descontar_producto(cursor, sucursal_id, producto_id, cantidad, pedido_id, usuario_id, folio):
    """PREPARADO: descuenta cada insumo de su receta × cantidad.
    REVENTA: descuenta piezas del producto."""
    cursor.execute("SELECT nombre, tipo FROM productos WHERE id = %s", (producto_id,))
    producto = cursor.fetchone()

    if producto['tipo'] == 'REVENTA':
        mover(cursor, sucursal_id, None, producto_id, 'VENTA', -cantidad,
              usuario_id=usuario_id, pedido_id=pedido_id, motivo=f'Venta {folio}')
        return

    cursor.execute("SELECT insumo_id, cantidad FROM recetas WHERE producto_id = %s", (producto_id,))
    receta = cursor.fetchall()
    if not receta:
        raise StockInsuficiente(f"{producto['nombre']} no tiene receta registrada")
    for r in receta:
        mover(cursor, sucursal_id, r['insumo_id'], None, 'VENTA', -float(r['cantidad']) * cantidad,
              usuario_id=usuario_id, pedido_id=pedido_id, motivo=f'Venta {folio}')
