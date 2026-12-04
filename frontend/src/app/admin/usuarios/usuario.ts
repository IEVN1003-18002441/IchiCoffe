export interface Usuario {
  id?: number;
  rol_id: number;
  rol?: string;
  sucursal_id: number | null;
  sucursal?: string | null;
  nombre: string;
  apellidos: string;
  email: string;
  telefono: string | null;
  password?: string;
  activo?: number;
  creado_en?: string;
}
