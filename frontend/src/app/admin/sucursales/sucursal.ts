export interface SucursalAdmin {
  id?: number;
  nombre: string;
  direccion: string;
  codigo_postal: string;
  ciudad?: string;
  telefono: string;
  hora_apertura: string;
  hora_cierre: string;
  latitud: number;
  longitud: number;
  costo_envio: number;   // tarifa base
  costo_km: number;
  radio_km: number;
  activo?: number;
  abierta_ahora?: number;
  gerente?: string | null;
  alertas?: number;
}
