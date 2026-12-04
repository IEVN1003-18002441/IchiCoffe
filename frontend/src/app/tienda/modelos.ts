// Interfaces de la tienda (lo que regresa la API de Flask)

export interface Producto {
  id: number;
  nombre: string;
  descripcion: string | null;
  tipo: 'PREPARADO' | 'REVENTA';
  imagen_url: string | null;
  precio: number;
  precio_vigente: number;
  en_promocion: number;
  categoria_id: number;
  categoria: string;
  calificacion: number | null;
  num_resenas: number;
  vendidos: number;
  disponibles: number;          // lo que alcanza hoy en la sucursal elegida
  ingredientes?: string[];
  resenas?: Resena[];
}

export interface Resena {
  calificacion: number;
  comentario: string | null;
  respuesta: string | null;
  creado_en: string;
  cliente: string;
}

export interface Categoria {
  id: number;
  nombre: string;
  descripcion: string | null;
}

export interface Sucursal {
  id: number;
  nombre: string;
  direccion: string;
  telefono: string;
  hora_apertura: string;
  hora_cierre: string;
  latitud: number;
  longitud: number;
  costo_envio: number;          // tarifa base
  costo_km: number;
  radio_km: number;
  abierta_ahora: number;
}

export interface CotizacionEnvio {
  sucursal_id: number;
  sucursal: string;
  distancia_km: number;
  costo_envio: number;
  minutos: number;
}

export interface Direccion {
  id?: number;
  usuario_id?: number;
  alias: string;
  calle: string;
  colonia: string;
  codigo_postal: string;
  referencias: string | null;
  latitud: number | null;
  longitud: number | null;
  es_principal: number | boolean;
}

export interface DetallePedido {
  producto_id: number;
  nombre_producto: string;
  cantidad: number;
  precio_unitario: number;
  subtotal: number;
  imagen_url?: string | null;
  puede_resenar?: boolean;
}

export interface Pedido {
  id: number;
  folio: string;
  estado: 'PENDIENTE' | 'EN_PREPARACION' | 'LISTO' | 'EN_CAMINO' | 'ENTREGADO' | 'CANCELADO';
  tipo_entrega: 'PICKUP' | 'DOMICILIO';
  sucursal: string;
  direccion: string | null;
  subtotal: number;
  costo_envio: number;
  distancia_km?: number | null;
  total: number;
  metodo_pago: string;
  estado_pago: string;
  referencia_pago: string | null;
  motivo_cancelacion: string | null;
  creado_en: string;
  detalle: DetallePedido[];
  pasos?: string[];
}

// Textos bonitos para los estados
export const ESTADOS: Record<string, string> = {
  PENDIENTE: 'Recibido',
  EN_PREPARACION: 'En preparación',
  LISTO: 'Listo',
  EN_CAMINO: 'En camino',
  ENTREGADO: 'Entregado',
  CANCELADO: 'Cancelado',
};
