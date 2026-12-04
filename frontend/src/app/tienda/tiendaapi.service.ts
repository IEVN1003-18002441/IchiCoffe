import { HttpClient } from '@angular/common/http';
import { Injectable } from '@angular/core';
import { Observable } from 'rxjs';
import { environment } from '../../environments/environment';
import { Direccion } from './modelos';

/** Todas las llamadas de la tienda a Flask (catálogo, checkout y Mi cuenta). */
@Injectable({
  providedIn: 'root',
})
export class TiendaapiService {
  private api = environment.apiUrl;

  constructor(private http: HttpClient) {}

  // ---------- Login y registro ----------
  login(email: string, password: string): Observable<any> {
    return this.http.post<any>(`${this.api}/auth/login`, { email, password });
  }

  registro(datos: any): Observable<any> {
    return this.http.post<any>(`${this.api}/auth/registro`, datos);
  }

  // ---------- Catálogo ----------
  /** Con la sucursal, cada producto trae 'disponibles' (lo que alcanza hoy en esa sucursal) */
  getProductos(sucursalId: number): Observable<any> {
    return this.http.get<any>(`${this.api}/productos/?tienda=1&sucursal_id=${sucursalId}`);
  }

  getProducto(id: number, sucursalId: number): Observable<any> {
    return this.http.get<any>(`${this.api}/productos/${id}?sucursal_id=${sucursalId}`);
  }

  getCategorias(): Observable<any> {
    return this.http.get<any>(`${this.api}/categorias/?activas=1`);
  }

  getSucursales(): Observable<any> {
    return this.http.get<any>(`${this.api}/sucursales/?activas=1`);
  }

  /** Página de inicio: reseñas visibles (las mejores se eligen en el componente) */
  getResenas(): Observable<any> {
    return this.http.get<any>(`${this.api}/resenas/`);
  }

  // ---------- Checkout ----------
  /** Qué sucursal envía a esa dirección, a cuántos km y cuánto cuesta */
  cotizarEnvio(direccionId: number): Observable<any> {
    return this.http.get<any>(`${this.api}/direcciones/${direccionId}/envio`);
  }

  crearPedido(datos: any): Observable<any> {
    return this.http.post<any>(`${this.api}/pedidos/`, datos);
  }

  // ---------- Mi cuenta ----------
  getMisPedidos(clienteId: number): Observable<any> {
    return this.http.get<any>(`${this.api}/pedidos/?cliente_id=${clienteId}`);
  }

  getPedido(id: number): Observable<any> {
    return this.http.get<any>(`${this.api}/pedidos/${id}`);
  }

  cancelarPedido(id: number, usuarioId: number): Observable<any> {
    return this.http.put<any>(`${this.api}/pedidos/${id}/cancelar`, { usuario_id: usuarioId, motivo: 'Cancelado por el cliente' });
  }

  getDirecciones(usuarioId: number): Observable<any> {
    return this.http.get<any>(`${this.api}/direcciones/?usuario_id=${usuarioId}`);
  }

  agregarDireccion(datos: Direccion): Observable<any> {
    return this.http.post<any>(`${this.api}/direcciones/`, datos);
  }

  modificarDireccion(id: number, datos: Direccion): Observable<any> {
    return this.http.put<any>(`${this.api}/direcciones/${id}`, datos);
  }

  eliminarDireccion(id: number): Observable<any> {
    return this.http.delete<any>(`${this.api}/direcciones/${id}`);
  }

  agregarResena(datos: any): Observable<any> {
    return this.http.post<any>(`${this.api}/resenas/`, datos);
  }
}
