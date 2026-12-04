-- =====================================================================
--  ICHI COFFEE · Esquema de base de datos (16 tablas)
--  MySQL 8 / MariaDB 10.4+ (XAMPP)
--  Venta 100% en línea · pago simulado · sin facturación · León, Gto. · MXN
-- =====================================================================
SET NAMES utf8mb4;
DROP DATABASE IF EXISTS ichi_coffee;
CREATE DATABASE ichi_coffee CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
USE ichi_coffee;

-- ---------------------------------------------------------------------
-- 1. ADMINISTRACIÓN Y SEGURIDAD
-- ---------------------------------------------------------------------
CREATE TABLE roles (                                  -- Admin, Gerente, Barista, Cliente
  id          TINYINT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
  nombre      VARCHAR(30)  NOT NULL UNIQUE,
  descripcion VARCHAR(150)
);

CREATE TABLE sucursales (
  id            INT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
  nombre        VARCHAR(80)   NOT NULL UNIQUE,
  direccion     VARCHAR(200)  NOT NULL,
  codigo_postal CHAR(5)       NOT NULL,
  ciudad        VARCHAR(60)   NOT NULL DEFAULT 'León, Gto.',
  telefono      VARCHAR(15)   NOT NULL,
  hora_apertura TIME          NOT NULL,
  hora_cierre   TIME          NOT NULL,
  latitud       DECIMAL(9,6)  NOT NULL,                 -- ubicación en el mapa
  longitud      DECIMAL(9,6)  NOT NULL,
  costo_envio   DECIMAL(10,2) NOT NULL DEFAULT 25.00,   -- tarifa base a domicilio
  costo_km      DECIMAL(10,2) NOT NULL DEFAULT 7.00,    -- + costo por km recorrido
  radio_km      DECIMAL(4,1)  NOT NULL DEFAULT 27.0,    -- cobertura máxima de envío
  activo        TINYINT(1)    NOT NULL DEFAULT 1,       -- baja lógica
  CHECK (hora_cierre > hora_apertura),
  CHECK (costo_envio >= 0 AND costo_km >= 0 AND radio_km > 0)
);

CREATE TABLE usuarios (                               -- personal y clientes
  id            INT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
  rol_id        TINYINT UNSIGNED NOT NULL,
  sucursal_id   INT UNSIGNED NULL,                    -- obligatorio para Gerente/Barista
  nombre        VARCHAR(60)  NOT NULL,
  apellidos     VARCHAR(80)  NOT NULL,
  email         VARCHAR(120) NOT NULL UNIQUE,
  telefono      VARCHAR(15),
  password_hash VARCHAR(255) NOT NULL,
  activo        TINYINT(1)   NOT NULL DEFAULT 1,
  acepto_terminos_en DATETIME NULL,                   -- cuándo aceptó Términos y Aviso de privacidad (clientes)
  creado_en     DATETIME     NOT NULL DEFAULT CURRENT_TIMESTAMP,
  FOREIGN KEY (rol_id)      REFERENCES roles(id),
  FOREIGN KEY (sucursal_id) REFERENCES sucursales(id)
);

CREATE TABLE direcciones (                            -- libreta del cliente
  id            INT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
  usuario_id    INT UNSIGNED NOT NULL,
  alias         VARCHAR(40)  NOT NULL,                -- "Casa", "Oficina"
  calle         VARCHAR(150) NOT NULL,
  colonia       VARCHAR(80)  NOT NULL,
  codigo_postal CHAR(5)      NOT NULL,
  referencias   VARCHAR(200),
  latitud       DECIMAL(9,6) NOT NULL,                -- el cliente marca el punto en el mapa;
  longitud      DECIMAL(9,6) NOT NULL,                -- con esto se calcula la distancia y el envío
  es_principal  TINYINT(1)   NOT NULL DEFAULT 0,
  activo        TINYINT(1)   NOT NULL DEFAULT 1,
  FOREIGN KEY (usuario_id) REFERENCES usuarios(id)
);

-- ---------------------------------------------------------------------
-- 2. PRODUCTOS Y CATÁLOGO
-- ---------------------------------------------------------------------
CREATE TABLE categorias (                             -- Café, Pasteles, Té, Malteadas, Termos
  id          INT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
  nombre      VARCHAR(60)  NOT NULL UNIQUE,
  descripcion VARCHAR(200),
  orden       SMALLINT UNSIGNED NOT NULL DEFAULT 0,  -- posición en la tienda
  activo      TINYINT(1)   NOT NULL DEFAULT 1
);

-- PREPARADO: descuenta insumos según su receta.
-- REVENTA:   se compra hecho y descuenta piezas (pasteles, termos).
CREATE TABLE productos (
  id           INT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
  categoria_id INT UNSIGNED  NOT NULL,
  nombre       VARCHAR(80)   NOT NULL UNIQUE,
  descripcion  VARCHAR(300),
  preparacion  TEXT,                                  -- pasos numerados para el barista (solo PREPARADO)
  tipo         ENUM('PREPARADO','REVENTA') NOT NULL,
  precio       DECIMAL(10,2) NOT NULL,
  precio_promo DECIMAL(10,2) NULL,                    -- etiqueta "Promo" en la tienda
  promo_fin    DATETIME      NULL,                    -- la promo vale hasta esta fecha
  costo        DECIMAL(10,2) NULL,                    -- solo REVENTA (costo de compra)
  imagen_url   VARCHAR(255),
  activo       TINYINT(1)    NOT NULL DEFAULT 1,
  FOREIGN KEY (categoria_id) REFERENCES categorias(id),
  CHECK (precio > 0),
  CHECK (precio_promo IS NULL OR (precio_promo < precio AND promo_fin IS NOT NULL))
);

-- ---------------------------------------------------------------------
-- 3. INVENTARIO Y ABASTECIMIENTO
-- ---------------------------------------------------------------------
CREATE TABLE insumos (                                -- materia prima
  id             INT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
  nombre         VARCHAR(80)   NOT NULL UNIQUE,
  unidad         ENUM('g','ml','pza') NOT NULL,
  clase_abc      ENUM('A','B','C')    NOT NULL,       -- A = alto costo/impacto
  costo_unitario DECIMAL(10,4) NOT NULL,              -- costo por g, ml o pieza
  activo         TINYINT(1)    NOT NULL DEFAULT 1
);

CREATE TABLE recetas (                                -- insumos de UNA bebida
  id          INT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
  producto_id INT UNSIGNED  NOT NULL,
  insumo_id   INT UNSIGNED  NOT NULL,
  cantidad    DECIMAL(10,2) NOT NULL,
  UNIQUE (producto_id, insumo_id),
  FOREIGN KEY (producto_id) REFERENCES productos(id) ON DELETE CASCADE,
  FOREIGN KEY (insumo_id)   REFERENCES insumos(id),
  CHECK (cantidad > 0)
);

-- Saldo actual por sucursal: cada renglón es un insumo O un producto de reventa.
CREATE TABLE existencias (
  id           INT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
  sucursal_id  INT UNSIGNED  NOT NULL,
  insumo_id    INT UNSIGNED  NULL,
  producto_id  INT UNSIGNED  NULL,
  stock_actual DECIMAL(12,2) NOT NULL DEFAULT 0,
  stock_minimo DECIMAL(12,2) NOT NULL DEFAULT 0,      -- debajo de esto = alerta
  UNIQUE (sucursal_id, insumo_id),
  UNIQUE (sucursal_id, producto_id),
  FOREIGN KEY (sucursal_id) REFERENCES sucursales(id),
  FOREIGN KEY (insumo_id)   REFERENCES insumos(id),
  FOREIGN KEY (producto_id) REFERENCES productos(id),
  CHECK ((insumo_id IS NULL) <> (producto_id IS NULL)),
  CHECK (stock_actual >= 0 AND stock_minimo >= 0)
);

CREATE TABLE proveedores (
  id              INT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
  nombre          VARCHAR(100) NOT NULL UNIQUE,
  contacto        VARCHAR(100),
  telefono        VARCHAR(15),
  email           VARCHAR(120),
  tipo_suministro ENUM('CAFE','LACTEOS','SABORIZANTES','REPOSTERIA','DESECHABLES','ACCESORIOS') NOT NULL,
  activo          TINYINT(1)   NOT NULL DEFAULT 1
);

-- Al pasar a RECIBIDA, el backend suma a existencias y escribe el Kardex.
CREATE TABLE compras (
  id              INT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
  folio           VARCHAR(20)  NOT NULL UNIQUE,       -- OC-0001
  proveedor_id    INT UNSIGNED NOT NULL,
  sucursal_id     INT UNSIGNED NOT NULL,              -- a dónde llega
  usuario_id      INT UNSIGNED NOT NULL,              -- quién la registró
  estado          ENUM('PENDIENTE','RECIBIDA','CANCELADA') NOT NULL DEFAULT 'PENDIENTE',
  total           DECIMAL(12,2) NOT NULL DEFAULT 0,
  fecha           DATETIME     NOT NULL DEFAULT CURRENT_TIMESTAMP,
  fecha_recepcion DATETIME     NULL,
  FOREIGN KEY (proveedor_id) REFERENCES proveedores(id),
  FOREIGN KEY (sucursal_id)  REFERENCES sucursales(id),
  FOREIGN KEY (usuario_id)   REFERENCES usuarios(id)
);

-- Se compra por presentación (Bolsa 1 kg) y se convierte a unidad base (1000 g).
CREATE TABLE compra_detalle (
  id                 INT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
  compra_id          INT UNSIGNED  NOT NULL,
  insumo_id          INT UNSIGNED  NULL,
  producto_id        INT UNSIGNED  NULL,
  presentacion       VARCHAR(40)   NOT NULL,
  cantidad           DECIMAL(10,2) NOT NULL,            -- presentaciones
  factor_conversion  DECIMAL(10,2) NOT NULL DEFAULT 1,  -- unidades base por presentación
  costo_presentacion DECIMAL(10,2) NOT NULL,
  cantidad_base      DECIMAL(12,2) AS (cantidad * factor_conversion) STORED,
  subtotal           DECIMAL(12,2) AS (cantidad * costo_presentacion) STORED,
  FOREIGN KEY (compra_id)   REFERENCES compras(id) ON DELETE CASCADE,
  FOREIGN KEY (insumo_id)   REFERENCES insumos(id),
  FOREIGN KEY (producto_id) REFERENCES productos(id),
  CHECK ((insumo_id IS NULL) <> (producto_id IS NULL)),
  CHECK (cantidad > 0 AND factor_conversion > 0)
);

-- ---------------------------------------------------------------------
-- 4 y 5. PEDIDOS EN LÍNEA, BARRA Y RESEÑAS
-- ---------------------------------------------------------------------
-- Flujo: PENDIENTE -> EN_PREPARACION -> LISTO -> (EN_CAMINO) -> ENTREGADO | CANCELADO
CREATE TABLE pedidos (
  id                 INT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
  folio              VARCHAR(20)  NOT NULL UNIQUE,     -- ICH-0001
  clave_idempotencia VARCHAR(64)  NULL UNIQUE,         -- PWA: evita pedidos duplicados al reintentar
  cliente_id         INT UNSIGNED NOT NULL,
  sucursal_id        INT UNSIGNED NOT NULL,            -- prepara y descuenta inventario
  tipo_entrega       ENUM('PICKUP','DOMICILIO') NOT NULL,
  direccion_id       INT UNSIGNED NULL,                -- solo DOMICILIO
  distancia_km       DECIMAL(5,2) NULL,                -- solo DOMICILIO: sucursal → domicilio
  estado             ENUM('PENDIENTE','EN_PREPARACION','LISTO','EN_CAMINO','ENTREGADO','CANCELADO')
                     NOT NULL DEFAULT 'PENDIENTE',
  subtotal           DECIMAL(10,2) NOT NULL DEFAULT 0,
  costo_envio        DECIMAL(10,2) NOT NULL DEFAULT 0,
  total              DECIMAL(10,2) NOT NULL DEFAULT 0,
  metodo_pago        ENUM('TARJETA_SIMULADA','PAGO_EN_SUCURSAL') NOT NULL,
  estado_pago        ENUM('PENDIENTE','PAGADO','REEMBOLSADO') NOT NULL DEFAULT 'PENDIENTE',
  referencia_pago    VARCHAR(30),                      -- comprobante simulado
  notas              VARCHAR(200),
  cancelado_por      INT UNSIGNED NULL,                -- solo el cliente (si está PENDIENTE) o un Admin
  motivo_cancelacion VARCHAR(200),
  creado_en          DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
  actualizado_en     DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
  FOREIGN KEY (cliente_id)   REFERENCES usuarios(id),
  FOREIGN KEY (sucursal_id)  REFERENCES sucursales(id),
  FOREIGN KEY (direccion_id) REFERENCES direcciones(id),
  FOREIGN KEY (cancelado_por) REFERENCES usuarios(id),
  CHECK ((tipo_entrega = 'PICKUP' AND direccion_id IS NULL) OR (tipo_entrega = 'DOMICILIO' AND direccion_id IS NOT NULL)),
  CHECK (total = subtotal + costo_envio)
);

-- Nombre y precio se copian al vender: el ticket no cambia si después se edita el producto.
CREATE TABLE pedido_detalle (
  id              INT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
  pedido_id       INT UNSIGNED  NOT NULL,
  producto_id     INT UNSIGNED  NOT NULL,
  nombre_producto VARCHAR(80)   NOT NULL,
  cantidad        SMALLINT UNSIGNED NOT NULL,
  precio_unitario DECIMAL(10,2) NOT NULL,
  subtotal        DECIMAL(10,2) AS (cantidad * precio_unitario) STORED,
  FOREIGN KEY (pedido_id)   REFERENCES pedidos(id) ON DELETE CASCADE,
  FOREIGN KEY (producto_id) REFERENCES productos(id),
  CHECK (cantidad > 0)
);

-- KARDEX: toda entrada (+) o salida (-) del inventario. Nunca se edita ni se borra.
-- saldo_resultante = existencia que quedó después del movimiento.
CREATE TABLE movimientos (
  id               INT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
  sucursal_id      INT UNSIGNED  NOT NULL,
  insumo_id        INT UNSIGNED  NULL,
  producto_id      INT UNSIGNED  NULL,
  tipo             ENUM('INVENTARIO_INICIAL','COMPRA','VENTA','CANCELACION','MERMA','AJUSTE',
                        'TRASPASO_SALIDA','TRASPASO_ENTRADA') NOT NULL,
  cantidad         DECIMAL(12,2) NOT NULL,
  saldo_resultante DECIMAL(12,2) NOT NULL DEFAULT 0,
  costo_unitario   DECIMAL(10,4) NOT NULL DEFAULT 0,
  pedido_id        INT UNSIGNED  NULL,
  compra_id        INT UNSIGNED  NULL,
  usuario_id       INT UNSIGNED  NULL,                  -- NULL = sistema
  referencia       VARCHAR(20)   NULL,                  -- folio del traspaso (TR-0001): une la salida con la entrada
  motivo           VARCHAR(200),
  creado_en        DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
  FOREIGN KEY (sucursal_id) REFERENCES sucursales(id),
  FOREIGN KEY (insumo_id)   REFERENCES insumos(id),
  FOREIGN KEY (producto_id) REFERENCES productos(id),
  FOREIGN KEY (pedido_id)   REFERENCES pedidos(id),
  FOREIGN KEY (compra_id)   REFERENCES compras(id),
  FOREIGN KEY (usuario_id)  REFERENCES usuarios(id),
  CHECK ((insumo_id IS NULL) <> (producto_id IS NULL)),
  CHECK (saldo_resultante >= 0),
  CHECK ((tipo IN ('INVENTARIO_INICIAL','COMPRA','CANCELACION','TRASPASO_ENTRADA') AND cantidad > 0)
      OR (tipo IN ('VENTA','MERMA','TRASPASO_SALIDA') AND cantidad < 0)
      OR (tipo = 'AJUSTE' AND cantidad <> 0)),
  INDEX (sucursal_id, creado_en),
  INDEX (referencia)
);

-- Solo se reseña lo comprado en un pedido ENTREGADO (lo valida el backend).
CREATE TABLE resenas (
  id           INT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
  producto_id  INT UNSIGNED NOT NULL,
  cliente_id   INT UNSIGNED NOT NULL,
  pedido_id    INT UNSIGNED NOT NULL,
  calificacion TINYINT UNSIGNED NOT NULL,
  comentario   VARCHAR(500),
  visible      TINYINT(1)   NOT NULL DEFAULT 1,       -- moderación del admin
  respuesta    VARCHAR(500),                          -- respuesta oficial de Ichi Coffee
  creado_en    DATETIME     NOT NULL DEFAULT CURRENT_TIMESTAMP,
  UNIQUE (cliente_id, producto_id, pedido_id),
  FOREIGN KEY (producto_id) REFERENCES productos(id),
  FOREIGN KEY (cliente_id)  REFERENCES usuarios(id),
  FOREIGN KEY (pedido_id)   REFERENCES pedidos(id),
  CHECK (calificacion BETWEEN 1 AND 5)
);

-- ---------------------------------------------------------------------
-- VISTAS (consultas listas para el backend)
-- ---------------------------------------------------------------------
CREATE VIEW vw_stock AS                               -- Inventario y alertas del Dashboard
SELECT e.id, e.sucursal_id, s.nombre AS sucursal, e.insumo_id, e.producto_id,
       IF(e.insumo_id IS NULL, 'PRODUCTO', 'INSUMO')  AS tipo_articulo,
       COALESCE(i.nombre, p.nombre)                   AS articulo,
       COALESCE(i.unidad, 'pza')                      AS unidad,
       i.clase_abc, e.stock_actual, e.stock_minimo,
       (e.stock_actual <= e.stock_minimo)             AS en_alerta
FROM existencias e
JOIN sucursales s     ON s.id = e.sucursal_id
LEFT JOIN insumos i   ON i.id = e.insumo_id
LEFT JOIN productos p ON p.id = e.producto_id;

CREATE VIEW vw_catalogo AS                            -- Tienda: precio vigente y estrellas
SELECT p.id, p.nombre, p.descripcion, p.tipo, p.imagen_url, p.precio,
       c.id AS categoria_id, c.nombre AS categoria,
       IF(p.precio_promo IS NOT NULL AND p.promo_fin > NOW(), p.precio_promo, p.precio) AS precio_vigente,
       (p.precio_promo IS NOT NULL AND p.promo_fin > NOW())                          AS en_promocion,
       (SELECT ROUND(AVG(r.calificacion),1) FROM resenas r WHERE r.producto_id = p.id AND r.visible = 1) AS calificacion,
       (SELECT COUNT(*) FROM resenas r WHERE r.producto_id = p.id AND r.visible = 1)                    AS num_resenas,
       (SELECT COALESCE(SUM(d.cantidad),0) FROM pedido_detalle d JOIN pedidos x ON x.id = d.pedido_id
         WHERE d.producto_id = p.id AND x.estado <> 'CANCELADO')                                       AS vendidos
FROM productos p JOIN categorias c ON c.id = p.categoria_id
WHERE p.activo = 1 AND c.activo = 1;

-- Cuántas piezas se pueden vender HOY en cada sucursal.
-- Reventa: las piezas en existencia. Preparado: el insumo que alcance para menos bebidas (receta).
CREATE VIEW vw_disponibilidad AS                       -- Tienda: "Agotado" / "Quedan 3"
SELECT e.sucursal_id, e.producto_id, FLOOR(e.stock_actual) AS porciones
FROM existencias e
WHERE e.producto_id IS NOT NULL
UNION ALL
SELECT e.sucursal_id, r.producto_id, FLOOR(MIN(e.stock_actual / r.cantidad)) AS porciones
FROM recetas r
JOIN existencias e ON e.insumo_id = r.insumo_id
GROUP BY e.sucursal_id, r.producto_id;

CREATE VIEW vw_ventas_diarias AS                      -- KPIs y reportes (sin cancelados)
SELECT DATE(p.creado_en) AS fecha, p.sucursal_id, s.nombre AS sucursal, p.tipo_entrega,
       COUNT(*) AS pedidos, SUM(p.total) AS ingresos, ROUND(AVG(p.total),2) AS ticket_promedio
FROM pedidos p JOIN sucursales s ON s.id = p.sucursal_id
WHERE p.estado <> 'CANCELADO'
GROUP BY DATE(p.creado_en), p.sucursal_id, s.nombre, p.tipo_entrega;
