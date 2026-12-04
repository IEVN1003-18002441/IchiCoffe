"""Costo de envío a domicilio según la distancia.

Regla de negocio:
  1. Se mide la distancia de cada sucursal activa a la dirección del cliente (fórmula de Haversine).
     Se multiplica por 1.3 porque las calles no van en línea recta.
  2. Costo = tarifa base de la sucursal + costo por km × distancia (redondeado hacia arriba).
  3. Se elige la sucursal MÁS CERCANA que esté abierta y cuya cobertura (radio_km) alcance la dirección.
  4. Si ninguna alcanza, la dirección está fuera de zona: solo se puede recoger en sucursal.
"""
from math import asin, ceil, cos, radians, sin, sqrt

from flask import current_app

FACTOR_CALLES = 1.3
MINUTOS_BASE = 20      # preparar y salir
MINUTOS_POR_KM = 4     # en moto dentro de León


def distancia_km(lat1, lon1, lat2, lon2):
    lat1, lon1, lat2, lon2 = map(lambda v: radians(float(v)), (lat1, lon1, lat2, lon2))
    h = sin((lat2 - lat1) / 2) ** 2 + cos(lat1) * cos(lat2) * sin((lon2 - lon1) / 2) ** 2
    return round(2 * 6371 * asin(sqrt(h)) * FACTOR_CALLES, 1)


def cotizar_envio(cursor, latitud, longitud):
    """Regresa (opciones, elegida). elegida es None si la dirección está fuera de zona."""
    cursor.execute("""SELECT id, nombre, latitud, longitud, costo_envio, costo_km, radio_km,
                             CURTIME() BETWEEN hora_apertura AND hora_cierre AS abierta
                      FROM sucursales WHERE activo = 1""")
    opciones = []
    for s in cursor.fetchall():
        km = distancia_km(s['latitud'], s['longitud'], latitud, longitud)
        opciones.append({
            'sucursal_id': s['id'],
            'sucursal': s['nombre'],
            'distancia_km': km,
            'costo_envio': ceil(float(s['costo_envio']) + float(s['costo_km']) * km),
            'minutos': MINUTOS_BASE + ceil(km * MINUTOS_POR_KM),
            'en_cobertura': km <= float(s['radio_km']),
            'abierta': bool(s['abierta']) or not current_app.config['VALIDAR_HORARIO'],
        })
    opciones.sort(key=lambda o: o['distancia_km'])
    elegida = next((o for o in opciones if o['en_cobertura'] and o['abierta']), None)
    return opciones, elegida
