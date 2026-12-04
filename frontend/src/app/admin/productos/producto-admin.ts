export interface ProductoAdmin {
  id?: number;
  categoria_id: number;
  categoria?: string;
  nombre: string;
  descripcion: string | null;
  preparacion?: string | null;
  tipo: 'PREPARADO' | 'REVENTA';
  precio: number;
  precio_promo: number | null;
  promo_fin: string | null;
  costo: number | null;
  imagen_url: string | null;
  activo?: number;
  stock_minimo?: number;
}

export interface CategoriaAdmin {
  id?: number;
  nombre: string;
  descripcion: string | null;
  orden: number;
  activo?: number;
  productos?: number;
}

export interface ResenaAdmin {
  id: number;
  producto: string;
  cliente: string;
  folio: string;
  calificacion: number;
  comentario: string | null;
  visible: number;
  respuesta: string | null;
  creado_en: string;
}
