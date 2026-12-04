# Ichi Coffee · API Flask

Misma estructura que usamos en clase: `config.py`, `database/__init__.py` con `mysql = MySQL()`, un blueprint por módulo con su `routes.py`, y respuestas `{'mensaje': ..., 'exito': True/False}`.

## Cómo correrlo

1. Enciende MySQL en XAMPP o Laragon y ejecuta `database/01_esquema.sql` y luego `database/02_datos.sql`.
2. Instala y arranca:
   ```bash
   python -m venv env
   env\Scripts\activate
   pip install -r requirements.txt
   cd src
   python app.py
   ```
3. Abre https://localhost:5000/api/salud (la primera vez acepta o instala el certificado; ver GUIA-DE-INSTALACION.pdf).

Si ya tenías el entorno `env` de una versión anterior, vuelve a correr `pip install -r requirements.txt`: ahora incluye **openpyxl** (Excel) y **reportlab** (PDF).

Si tu MySQL tiene contraseña, cámbiala en `src/config.py`. Si pruebas de noche, pon `VALIDAR_HORARIO = False`.

**Usuarios de prueba** (contraseña `Ichi2026!`):

| Usuario | Rol |
|---|---|
| admin@ichicoffee.mx | Admin |
| gerente.centro@ichicoffee.mx | Gerente |
| barista.centro@ichicoffee.mx | Barista |
| ana.lopez@correo.com | Cliente |

**Tarjeta de prueba:** `4242 4242 4242 4242`. Cualquier tarjeta que termine en `0002` simula un pago rechazado.

## Estructura

```
src/
  app.py                  registra los blueprints
  config.py               datos de conexión
  database/__init__.py    mysql = MySQL()
  helpers/inventario.py   descontar inventario + Kardex (lo usan pedidos, compras e inventario)
  helpers/reportes.py     datos del reporte ejecutivo (KPIs vs. periodo anterior, gráficas, tablas)
  helpers/reporte_excel.py  Excel con hoja Resumen, gráficas y hojas de detalle (openpyxl)
  helpers/reporte_pdf.py  PDF ejecutivo de 3 páginas (reportlab)
  helpers/envio.py        envío por distancia (Haversine): base + costo por km, sucursal más cercana con cobertura
  uploads/productos/      fotos subidas desde el admin, ya convertidas a .webp (Pillow)
  blueprints/
    auth/ dashboard/ usuarios/ sucursales/ categorias/ productos/ recetas/
    insumos/ inventario/ proveedores/ compras/ pedidos/ direcciones/ resenas/
```

## Rutas

Todas terminan en `/`, igual que en el proyecto de alumnos. Por ejemplo: `/api/usuarios/`.

| Blueprint | GET | POST | PUT | DELETE |
|---|---|---|---|---|
| auth | | `/login` `/registro` | | |
| dashboard | `/` `/reportes?desde&hasta` (con `?sucursal_id=` para Gerente) | | | |
| usuarios | `/` `/<id>` `/roles` | `/` | `/<id>` | `/<id>` (baja lógica) |
| sucursales | `/` (`?activas=1` para la tienda) `/<id>` | `/` | `/<id>` | `/<id>` |
| categorias | `/` (`?activas=1`) | `/` | `/<id>` | `/<id>` |
| productos | `/` (`?tienda=1&sucursal_id=` trae `disponibles`) `/<id>?sucursal_id=` con reseñas e ingredientes | `/` y `/<id>/imagen` (foto → WebP) | `/<id>` | `/<id>` |
| recetas | `/` con costo y margen, `/<producto_id>` | | `/<producto_id>` (guarda insumos y pasos) | |
| insumos | `/` | `/` | `/<id>` | `/<id>` |
| inventario | `/` (`?sucursal_id&alerta=1`) `/kardex` | `/merma` `/ajuste` `/traspaso` | `/<id>` (stock mínimo) | |
| proveedores | `/` | `/` | `/<id>` | `/<id>` |
| compras | `/` `/<id>` | `/` | `/<id>/recibir` `/<id>/cancelar` | |
| pedidos | `/` (`?sucursal_id&estado` o `?cliente_id`) `/barra?sucursal_id` `/<id>` | `/` (checkout) | `/<id>/avanzar` `/<id>/cancelar` | |
| direcciones | `/?usuario_id=` y `/<id>/envio` (sucursal más cercana y costo) | `/` (con `latitud`, `longitud`) | `/<id>` | `/<id>` |
| resenas | `/` (moderación) | `/` | `/<id>` (ocultar o responder) | |

## Reglas importantes

- **Checkout:** el precio lo pone el servidor, incluida la promoción. Si falta stock, no se guarda nada (`rollback`).
- **Cancelar:** solo el cliente (si está Pendiente) o un Admin. Si ya se estaba preparando, los insumos quedan como merma.
- **Avanzar en barra:** Gerente y Barista solo pueden mover pedidos de su sucursal.
- **Quién hace la acción:** las acciones que lo necesitan reciben `usuario_id` en el JSON. Angular lo toma del usuario que inició sesión.

## Reglas nuevas (20-nov)

- **Envío por distancia:** cada dirección y cada sucursal tienen latitud y longitud (se marcan en un mapa). Al pedir a domicilio, el servidor elige la sucursal **más cercana que esté abierta y cuya cobertura alcance** y cobra `tarifa base + costo por km × distancia`. Fuera de zona, el pedido se rechaza (409) y el cliente puede recoger.
- **Disponibilidad real:** la vista `vw_disponibilidad` calcula cuántas bebidas alcanzan con los insumos de la receta (o cuántas piezas hay) en cada sucursal. La tienda la usa para mostrar "Agotado" o "Quedan 3".
- **Fotos:** `POST /api/productos/<id>/imagen` (multipart, campo `imagen`) acepta JPG, PNG, GIF, BMP, TIFF, WEBP o AVIF. La guarda como `.webp` de máximo 800 px en `src/uploads/productos/` y Flask la sirve en `/uploads/...`.
