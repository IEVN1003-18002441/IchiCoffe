from datetime import date, datetime, timedelta
from decimal import Decimal

import mimetypes
import os

from flask import Flask, jsonify, send_from_directory
from flask.json.provider import DefaultJSONProvider
from flask_cors import CORS

import config as ajustes
import red
from config import config
from database import mysql  # Importa la instancia centralizada
from blueprints.auth.routes import auth_bp
from blueprints.dashboard.routes import dashboard_bp
from blueprints.usuarios.routes import usuarios_bp
from blueprints.sucursales.routes import sucursales_bp
from blueprints.categorias.routes import categorias_bp
from blueprints.productos.routes import productos_bp
from blueprints.recetas.routes import recetas_bp
from blueprints.insumos.routes import insumos_bp
from blueprints.inventario.routes import inventario_bp
from blueprints.proveedores.routes import proveedores_bp
from blueprints.compras.routes import compras_bp
from blueprints.pedidos.routes import pedidos_bp
from blueprints.direcciones.routes import direcciones_bp
from blueprints.resenas.routes import resenas_bp


class JSONIchi(DefaultJSONProvider):
    """MySQL regresa precios como Decimal, fechas como datetime y horas como timedelta.
    Aquí los convertimos a algo que Angular entienda."""
    def default(self, o):
        if isinstance(o, Decimal):
            return float(o)
        if isinstance(o, datetime):
            return o.strftime('%Y-%m-%dT%H:%M:%S')   # formato ISO: Angular lo lee con el pipe date
        if isinstance(o, date):
            return o.strftime('%Y-%m-%d')
        if isinstance(o, timedelta):          # columnas TIME (horarios)
            minutos = int(o.total_seconds()) // 60
            return f'{minutos // 60:02d}:{minutos % 60:02d}'
        return super().default(o)


app = Flask(__name__)
app.json = JSONIchi(app)

# 1. Cargamos la configuración de la base de datos primero
app.config.from_object(config['development'])
app.config['MAX_CONTENT_LENGTH'] = 10 * 1024 * 1024   # fotos de hasta 10 MB

CORS(app)

# 2. Inicializamos la extensión con la app ya configurada
mysql.init_app(app)

# Registramos los blueprints (uno por módulo)
for bp in (auth_bp, dashboard_bp, usuarios_bp, sucursales_bp, categorias_bp, productos_bp, recetas_bp,
           insumos_bp, inventario_bp, proveedores_bp, compras_bp, pedidos_bp, direcciones_bp, resenas_bp):
    app.register_blueprint(bp)


@app.route('/uploads/<path:archivo>')
def archivos_subidos(archivo):
    """Fotos de productos subidas desde el admin (ya convertidas a .webp)."""
    return send_from_directory(os.path.join(app.root_path, 'uploads'), archivo)


# Windows a veces registra .js como text/plain y el navegador se niega a ejecutarlo: lo fijamos aquí.
for _tipo, _ext in (('application/javascript', '.js'), ('application/javascript', '.mjs'), ('text/css', '.css'),
                    ('application/manifest+json', '.webmanifest'), ('application/json', '.json'),
                    ('image/svg+xml', '.svg'), ('image/webp', '.webp'), ('font/woff2', '.woff2')):
    mimetypes.add_type(_tipo, _ext)


@app.route('/api/salud')
def salud():
    """La PWA lo usa para saber si hay conexión con el servidor."""
    return jsonify({'mensaje': 'Ichi Coffee API funcionando', 'exito': True})


def pagina_no_encontrada(error):
    return jsonify({'mensaje': 'Ruta no encontrada', 'exito': False}), 404


app.register_error_handler(404, pagina_no_encontrada)


# ---------------------------------------------------------------- la app de Angular (PWA)
SIN_CACHE = {'index.html', 'ngsw.json', 'ngsw-worker.js', 'safety-worker.js', 'worker-basic.min.js',
             'manifest.webmanifest'}


@app.route('/', defaults={'ruta': ''})
@app.route('/<path:ruta>')
def app_angular(ruta):
    """Archivos del build de Angular. Cualquier otra ruta (/catalogo, /admin/barra…) regresa index.html."""
    if ruta.startswith(('api/', 'uploads/')):
        return pagina_no_encontrada(None)
    carpeta = ajustes.CARPETA_FRONTEND
    if not os.path.isfile(os.path.join(carpeta, 'index.html')):
        return ('<h1 style="font-family:sans-serif">Falta compilar la app</h1><p style="font-family:sans-serif">'
                'Ejecuta <b>4-compilar-cambios.bat</b> (o <code>npx ng build</code> dentro de frontend) '
                'y recarga esta página.</p>'), 503
    archivo = ruta if ruta and os.path.isfile(os.path.join(carpeta, ruta)) else 'index.html'
    respuesta = send_from_directory(carpeta, archivo)
    nombre = os.path.basename(archivo)
    if nombre in SIN_CACHE:
        respuesta.headers['Cache-Control'] = 'no-cache'
    elif '-' in nombre and nombre.rsplit('.', 1)[-1] in ('js', 'css'):
        respuesta.headers['Cache-Control'] = 'public, max-age=31536000, immutable'   # llevan hash en el nombre
    return respuesta


def arrancar():
    en_red = ajustes.EN_RED and os.getenv('EN_RED', '1') == '1'
    ips = red.ips_locales() if en_red else []
    certificado = red.asegurar_certificados(ips) if ajustes.HTTPS else None
    esquema = 'https' if certificado else 'http'

    print('\n  ===============================================================')
    print('   ICHI COFFEE funcionando. No cierres esta ventana.')
    print('  ===============================================================')
    print(f'   En esta computadora:   {esquema}://localhost:{ajustes.PUERTO}')
    for ip in ips:
        print(f'   En la red (wifi):      {esquema}://{ip}:{ajustes.PUERTO}')
    if certificado and ips:
        if red.iniciar_pagina_instalacion(ajustes.PUERTO, ajustes.PUERTO_INSTALACION):
            print(f'   Instalar en celulares: http://{ips[0]}:{ajustes.PUERTO_INSTALACION}  (certificado y pasos)')
    if not os.path.isfile(os.path.join(ajustes.CARPETA_FRONTEND, 'index.html')):
        print('   [aviso] Falta compilar la app: ejecuta 4-compilar-cambios.bat')
    print('  ===============================================================\n')

    # Sin modo debug: con el sistema abierto a la red, el depurador permitiría ejecutar código desde el navegador.
    app.run(host='0.0.0.0' if en_red else '127.0.0.1', port=ajustes.PUERTO, debug=False, use_reloader=False,
            threaded=True, ssl_context=certificado)


if __name__ == "__main__":
    arrancar()
