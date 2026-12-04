"""Ajusta backend/src/config.py y revisa la conexión con MySQL. Lo usa 2-instalar-todo.bat.

  python herramientas/configurar.py --password "miClave"     guarda la contraseña de root
  python herramientas/configurar.py                          solo revisa la conexión
"""
import os
import re
import sys

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CONFIG = os.path.join(RAIZ, 'backend', 'src', 'config.py')


def guardar_password(clave):
    with open(CONFIG, encoding='utf-8') as f:
        texto = f.read()
    clave_py = clave.replace('\\', '\\\\').replace("'", "\\'")
    texto = re.sub(r"MYSQL_PASSWORD = '.*?'", lambda _m: f"MYSQL_PASSWORD = '{clave_py}'", texto, count=1)
    with open(CONFIG, 'w', encoding='utf-8') as f:
        f.write(texto)
    print('  Contraseña de MySQL guardada en backend\\src\\config.py')


def revisar_mysql():
    sys.path.insert(0, os.path.join(RAIZ, 'backend', 'src'))
    from config import DevelopmentConfig as c
    try:
        import MySQLdb
        conexion = MySQLdb.connect(host=c.MYSQL_HOST, user=c.MYSQL_USER, passwd=c.MYSQL_PASSWORD, charset='utf8mb4')
        cursor = conexion.cursor()
        cursor.execute("SELECT COUNT(*) FROM information_schema.tables WHERE table_schema = %s", (c.MYSQL_DB,))
        tablas = cursor.fetchone()[0]
        conexion.close()
    except Exception as e:                                   # MySQL apagado o contraseña incorrecta
        print(f'  [aviso] No pude conectarme a MySQL: {e}')
        print('          Enciende MySQL en XAMPP y revisa la contraseña. La instalación sigue igual.')
        return
    if tablas:
        print(f'  [OK] MySQL conectado: la base {c.MYSQL_DB} tiene {tablas} tablas.')
    else:
        print(f'  [aviso] MySQL conectado, pero la base {c.MYSQL_DB} no existe o está vacía.')
        print('          Impórtala en phpMyAdmin (01_esquema.sql y luego 02_datos.sql) o con 1-importar-base-de-datos.bat')


if __name__ == '__main__':
    if '--password' in sys.argv:
        i = sys.argv.index('--password')
        if i + 1 < len(sys.argv) and sys.argv[i + 1]:
            guardar_password(sys.argv[i + 1])
    revisar_mysql()
