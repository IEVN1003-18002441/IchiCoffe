# Ichi Coffee · Frontend Angular (PWA)

Angular 22 (componentes standalone), Tailwind 4 con **Flowbite 4** y `@angular/pwa`. Mapas con Leaflet + OpenStreetMap. Se conecta a la API de Flask en `http://127.0.0.1:5000/api`. Esa dirección se cambia en `src/environments/environment.ts`.

## Cómo correrlo

```bash
npm install
ng serve          # o: npx ng serve
```

Abre http://localhost:4200. Antes, la API de Flask tiene que estar corriendo (ver `backend/README.md`).

## Probar la PWA (instalar y modo sin conexión)

El service worker **solo funciona en el build de producción**; con `ng serve` está apagado.

```bash
ng build
npx http-server dist/frontend/browser -p 8080 -c-1 --proxy http://localhost:8080?
```

1. Abre http://localhost:8080, espera unos 30 segundos y recarga. A partir de ahí el service worker controla la página.
2. Aparece el botón **Instalar app** en el encabezado (Chrome y Edge).
3. En DevTools → Application → Service Workers, marca **Offline** y recarga. El catálogo, las imágenes y tus pedidos se ven desde la caché, con el aviso "Sin conexión". Pagar y guardar cambios se bloquean hasta que vuelva la red.
4. Si haces un nuevo `ng build`, la app muestra el aviso "Hay una nueva versión" con el botón **Actualizar**.

La configuración está en `ngsw-config.json`: el catálogo se guarda 7 días y las demás consultas 1 día. Siempre se intenta primero la red (*freshness*) y, si tarda más de 3 o 5 segundos, se usa la caché.

## Estructura

```
src/app/
  compartido/       sesion, carrito, red, aviso, rol.guard, modal (ventana flotante)
  layout/           tienda-layout (clientes) y admin-layout (personal, menú por rol)
  login/            1  Login y registro
  tienda/
    catalogo/       10 Catálogo y detalle del producto
    carrito/        11 Carrito y checkout en 4 pasos (pago simulado)
    mi-cuenta/      12 Pedidos en curso, historial, reseñas y direcciones
  admin/
    dashboard/      2  KPIs y reportes
    usuarios/       3  Usuarios y roles
    sucursales/     4  Sucursales
    productos/      5  Productos, categorías y moderación de reseñas
    recetas/        6  Recetas con costo, margen y pasos
    inventario/     7  Existencias ABC, insumos, Kardex, mermas, ajustes y traspasos
    compras/        8  Órdenes de compra y proveedores
    barra/          9  Tablero de pedidos de la barra
  sin-conexion/     Pantalla cuando no hay red
```

Cada módulo sigue el patrón de clase: un `xxxapi.service.ts` con `HttpClient`, el componente con formularios reactivos y una ventana flotante (`<app-modal>`) para agregar y editar.

## Accesos por rol

| Rol | Entra a |
|---|---|
| Cliente | Catálogo, carrito y Mis pedidos |
| Barista | Pedidos / Barra (solo de su sucursal) |
| Gerente | Dashboard, Recetas (solo lectura), Inventario, Compras y Barra de su sucursal |
| Admin | Todo, con todas las sucursales |

En la pantalla de login hay botones de acceso rápido para cada rol (contraseña `Ichi2026!`).

## Diseño (tema japonés con Flowbite)

- Paleta en `src/styles.css`: washi `#F7F5F0`, sumi `#1C1C1E`, kraft `#D4B895`, matcha `#6B8E55` y bermellón (shu) `#D9381E`.
- Los componentes son los de flowbite.com (navbar, modal, drawer, tabs, badges, toggle, stepper, toast, bottom navigation…). En `@theme` se cambian las variables de Flowbite (`--color-brand`, `--color-heading`, etc.), así **todos** los componentes toman la paleta.
- Tienda: el color de marca es el bermellón (botones de compra). Panel: la clase `.tema-admin` cambia la marca a sumi y deja el bermellón solo para alertas.
- Títulos en Shippori Mincho y texto en Inter, instaladas con npm para que funcionen sin internet.
- Motivos: sello hanko con 一 (ichi = uno), olas seigaiha (`.seigaiha`), ensō (círculo zen) y el lema 一杯ずつ ("una taza a la vez").

El mapa necesita internet para cargar las calles (OpenStreetMap). Sin internet se ve gris, pero igual se puede marcar el punto.

## Ilustraciones

Todas las imágenes son originales del proyecto, hechas con código (SVG) y exportadas a **WebP** con fondo transparente:
- `public/assets/productos/*.webp`: los 12 productos (800 × 800).
- `public/assets/marca/hero.webp` (portada con noren, farol 珈琲 y barra) y `oficio.webp` (tetera de cuello de cisne y dripper).
- El generador está en `assets/ilustraciones-fuente/` (`generar.py` crea los SVG y `render.py` los convierte con Chrome).

Si quieres fotos reales, súbelas desde Admin → Productos y se convierten solas a WebP.

## Páginas de la tienda

`/` inicio de la marca · `/catalogo` menú · `/carrito` checkout · `/mi-cuenta` pedidos y direcciones · `/login`.
