class DevelopmentConfig():
    DEBUG = True
    MYSQL_HOST = 'localhost'
    MYSQL_USER = 'alejandro'          # XAMPP y Laragon: root sin contraseña
    MYSQL_PASSWORD = 'root'
    MYSQL_DB = 'ichi_coffee'
    MYSQL_CHARSET = 'utf8mb4'    # para acentos y ñ
    MYSQL_CURSORCLASS = 'DictCursor'   # cada fila llega como diccionario {'columna': valor}

    # True = no se aceptan pedidos fuera del horario de la sucursal.
    # Ponlo en False si pruebas de noche.
    VALIDAR_HORARIO = True


# ---- Red local y app instalable (PWA) ----
import os as _os
PUERTO = 5000                # https://IP-DE-LA-PC:5000  -> tienda, panel y API
PUERTO_INSTALACION = 5001    # http://IP-DE-LA-PC:5001   -> certificado y pasos para instalar la app
HTTPS = True                 # False = solo HTTP (la app ya no se podrá instalar)
EN_RED = True                # True = celulares y otras PCs de la misma red pueden entrar
CARPETA_FRONTEND = _os.path.normpath(_os.path.join(_os.path.dirname(_os.path.abspath(__file__)),
                                                   '..', '..', 'frontend', 'dist', 'frontend', 'browser'))


config = {
    'development': DevelopmentConfig
}
